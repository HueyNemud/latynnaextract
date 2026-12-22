import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from soduco.crf.active_learning import ActiveCRF, SourceLine, load_json_lines
from soduco.crf.features import extract_features, get_heuristic_label, normalize_ocr_label
from soduco.crf.labels import CLASSES, AnnotationLabel
from soduco.crf.model import learned_segments, with_own_features
from soduco.pipeline import label as label_step
from soduco.pipeline.label import LABEL_KEYS, annotate_interactively, load_session_state, save_session


def make_line(uid: str, line_index: int, markdown: str) -> dict:
    return {"uid": uid, "line_index": line_index, "markdown": markdown}


def make_document() -> list[dict]:
    """Build a tabulate_chandra_output-shaped document for the four test records."""
    return [
        {
            "page_index": 0,
            "data_blocks": [
                {
                    "index": 1,
                    "bbox": [0, 0, 1, 1],
                    "label": "Section-Header",
                    "chunk_index": 0,
                    "lines": [make_line("0.1.0", 0, "## AGENS D'AFFAIRES")],
                },
                {
                    "index": 2,
                    "bbox": [0, 0, 1, 1],
                    "label": "Text",
                    "chunk_index": 1,
                    "lines": [make_line("0.2.5", 5, "Dupont, rue A, 1.")],
                },
                {
                    "index": 3,
                    "bbox": [0, 0, 1, 1],
                    "label": "Text",
                    "chunk_index": 2,
                    "lines": [make_line("0.3.6", 6, "continuation de l'entrée")],
                },
            ],
        },
        {
            "page_index": 1,
            "data_blocks": [
                {
                    "index": 1,
                    "bbox": [0, 0, 1, 1],
                    "label": "Text",
                    "chunk_index": 0,
                    "lines": [make_line("1.1.0", 0, "{12}----------------")],
                },
            ],
        },
    ]


class ActiveCRFTests(unittest.TestCase):
    def setUp(self) -> None:
        self.document = make_document()
        self.records = [
            SourceLine(
                "0.1.0",
                1,
                "## AGENS D'AFFAIRES",
                "0",
                "0",
                "1",
                "0",
                page_pos=0,
                block_pos=0,
                line_pos=0,
            ),
            SourceLine(
                "0.2.5",
                3,
                "Dupont, rue A, 1.",
                "0",
                "1",
                "2",
                "5",
                page_pos=0,
                block_pos=1,
                line_pos=0,
            ),
            SourceLine(
                "0.3.6",
                5,
                "continuation de l'entrée",
                "0",
                "2",
                "3",
                "6",
                page_pos=0,
                block_pos=2,
                line_pos=0,
            ),
            SourceLine(
                "1.1.0",
                7,
                "{12}----------------",
                "1",
                "0",
                "1",
                "0",
                page_pos=1,
                block_pos=0,
                line_pos=0,
            ),
        ]

    def test_load_json_lines_reads_chandra_provenance_and_skips_blank_markdown(self) -> None:
        document = [
            {
                "page_index": 0,
                "data_blocks": [
                    {
                        "index": 2,
                        "bbox": [1, 2, 3, 4],
                        "label": "Text",
                        "chunk_index": 1,
                        "lines": [
                            make_line("0.2.5", 5, "  Dupont, rue A.  "),
                            make_line("0.2.6", 6, ""),
                        ],
                    }
                ],
            }
        ]
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = Path(tmp_dir) / "output.json"
            source.write_text(json.dumps(document), encoding="utf-8")
            records, raw_document, document_hash = load_json_lines(source)

        self.assertEqual(len(document_hash), 64)
        self.assertEqual(raw_document, document)
        self.assertEqual(ActiveCRF(records).features[0]["ocr_data_block_label"], "text")
        self.assertEqual(
            records,
            [
                SourceLine(
                    uid="0.2.5",
                    source_row=1,
                    text="Dupont, rue A.",
                    page_index="0",
                    data_block_bbox="[1, 2, 3, 4]",
                    data_block_label="Text",
                    page_pos=0,
                    block_pos=0,
                    line_pos=0,
                )
            ],
        )

    def test_load_json_lines_rejects_an_unrelated_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = Path(tmp_dir) / "other.json"
            source.write_text(json.dumps([{"page_index": 0}]), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "data_blocks"):
                load_json_lines(source)

    def test_heuristic_only_treats_separator_lines_as_noise(self) -> None:
        self.assertEqual(get_heuristic_label("----------------"), "OUT OF SCOPE")
        self.assertEqual(get_heuristic_label("**—————**"), "OUT OF SCOPE")
        self.assertEqual(get_heuristic_label("Texte avec {une accolade}"), "B-ENTRY")

    def test_features_use_four_boundary_shapes_without_shape_ngrams(self) -> None:
        features = extract_features(["**Didier, R. du Bac, 12."])[0]

        # Les marqueurs d'emphase Markdown sont ignorés par les formes de tokens.
        self.assertEqual(features["shape_start_0"], "TITLE")
        self.assertEqual(features["shape_start_1"], "PUNCT")
        self.assertEqual(features["shape_start_2"], "UPPER")
        self.assertEqual(features["shape_start_3"], "PUNCT")
        self.assertIn("token_count", features)
        self.assertNotIn("starts_upper", features)
        self.assertNotIn("digit_count", features)
        self.assertFalse(any(key.startswith(("bg_", "tg_")) for key in features))

    def test_features_include_the_normalized_ocr_data_block_label(self) -> None:
        features = extract_features(
            ["## AGENS D'AFFAIRES", "Dupont, rue A, 1."],
            ocr_labels=["Section-Header", " Text "],
        )

        self.assertEqual(normalize_ocr_label("Section Header"), "section_header")
        self.assertEqual(normalize_ocr_label(""), "missing")
        self.assertEqual(features[0]["ocr_data_block_label"], "section_header")
        self.assertEqual(features[1]["ocr_data_block_label"], "text")

    def test_features_reject_misaligned_ocr_labels(self) -> None:
        with self.assertRaisesRegex(ValueError, "classe de bloc OCR"):
            extract_features(["Dupont"], ocr_labels=[])

    def test_features_reject_misaligned_source_line_numbers(self) -> None:
        with self.assertRaisesRegex(ValueError, "numéro de ligne source"):
            extract_features(["Dupont"], source_line_numbers=[])

    def test_annotation_labels_have_one_canonical_definition(self) -> None:
        self.assertEqual(
            CLASSES,
            tuple(label.value for label in AnnotationLabel),
        )

    def test_annotations_are_selected_and_trained_in_two_line_blocks(self) -> None:
        crf = ActiveCRF(self.records, self.document, seed_size=2)

        self.assertEqual(crf.next_block(), (1, [0, 1]))
        crf.set_labels({0: "B-TITLE", 1: "B-ENTRY"})
        self.assertIsNotNone(crf.tagger)
        self.assertEqual(set(crf.tagger.labels()), {"B-ENTRY", "B-TITLE"})
        self.assertEqual(crf.next_block(), (2, [2, 3]))

    def test_last_unannotated_line_forms_a_singleton_block(self) -> None:
        crf = ActiveCRF(self.records, self.document, seed_size=2)
        crf.set_labels({0: "B-TITLE", 1: "B-ENTRY", 2: "I-ENTRY"})

        self.assertEqual(crf.next_block(), (3, [3]))

    def test_learned_segments_classify_before_any_answer(self) -> None:
        cold = ActiveCRF(self.records, self.document, seed_size=2)
        labels = ["B-TITLE", "B-ENTRY", "I-ENTRY", "OUT OF SCOPE"]
        learned = learned_segments([(cold.features, labels)] * 5)
        crf = ActiveCRF(self.records, self.document, learned=learned)
        self.addCleanup(crf.close)

        self.assertEqual([crf._model_prediction(index)[0] for index in range(4)], labels)
        self.assertEqual(crf.annotated_count, 0)
        crf.set_labels({0: "OUT OF SCOPE"})
        self.assertEqual(crf.known_classes, set(labels))
        self.assertIsNotNone(crf.next_block())

    def test_own_features_are_a_second_copy(self) -> None:
        self.assertEqual(with_own_features([{"bloc": "Text"}]), [{"bloc": "Text", "ici:bloc": "Text"}])

    def test_undo_removes_the_latest_label_and_reoffers_its_line(self) -> None:
        crf = ActiveCRF(self.records, self.document, seed_size=2)
        crf.set_labels({0: "B-TITLE", 1: "B-ENTRY"})
        first_timestamp = crf.label_timestamps[1]

        self.assertEqual(crf.undo_last_label(), 1)
        self.assertEqual(crf.labels, ["B-TITLE", None, None, None])
        self.assertEqual(crf.annotation_history, [0])
        self.assertNotIn(1, crf.label_timestamps)
        selection = crf.next_block(preferred_index=1)

        self.assertIsNotNone(selection)
        target_index, block_indices = selection
        self.assertEqual(target_index, 1)
        # La ligne annulée est reproposée seule, sans voisine, pour ne pas
        # laisser croire que l'annulation a été ignorée.
        self.assertEqual(block_indices, [1])

        crf.set_labels({1: "B-ENTRY"})
        self.assertNotEqual(crf.label_timestamps[1], "")
        self.assertGreaterEqual(crf.label_timestamps[1], first_timestamp)

    def test_json_preserves_chandra_provenance_and_predictions(self) -> None:
        crf = ActiveCRF(self.records, self.document, seed_size=2)
        crf.set_labels({0: "B-TITLE", 1: "B-ENTRY"})

        with tempfile.TemporaryDirectory() as tmp_dir:
            output = Path(tmp_dir) / "predictions.json"
            crf.export_json(str(output))
            pages = json.loads(output.read_text(encoding="utf-8"))

        first_line = pages[0]["data_blocks"][0]["lines"][0]
        third_line = pages[0]["data_blocks"][2]["lines"][0]

        self.assertEqual(first_line["markdown"], "## AGENS D'AFFAIRES")
        self.assertEqual(first_line["prediction"], "B-TITLE")
        self.assertEqual(first_line["provenance"], "human")
        self.assertEqual(first_line["timestamp"], crf.label_timestamps[0])
        self.assertEqual(third_line["line_index"], 6)
        self.assertEqual(third_line["markdown"], "continuation de l'entrée")
        self.assertTrue(third_line["timestamp"])
        self.assertEqual(third_line["provenance"], "model")

    def test_model_confidences_are_normalized_before_json_export(self) -> None:
        crf = ActiveCRF(self.records, self.document, seed_size=2)
        crf.set_labels({0: "B-TITLE", 1: "B-ENTRY"})

        with tempfile.TemporaryDirectory() as tmp_dir:
            output = Path(tmp_dir) / "predictions.json"
            crf.export_json(str(output))
            pages = json.loads(output.read_text(encoding="utf-8"))

        model_lines = [
            line for page in pages for block in page["data_blocks"] for line in block["lines"] if line.get("provenance") == "model"
        ]
        self.assertTrue(model_lines)
        self.assertTrue(all(0.0 <= line["probability"] <= 1.0 for line in model_lines))

    def test_close_removes_the_temporary_model_file(self) -> None:
        crf = ActiveCRF(self.records, self.document, seed_size=2)
        crf.set_labels({0: "B-TITLE", 1: "B-ENTRY"})

        self.assertTrue(crf.model_path.exists())
        crf.close()
        self.assertFalse(crf.model_path.exists())

    def test_session_is_bound_to_the_exact_document_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            document = [
                {
                    "page_index": 0,
                    "data_blocks": [
                        {
                            "index": 1,
                            "bbox": [0, 0, 1, 1],
                            "label": "",
                            "chunk_index": 0,
                            "lines": [make_line("0.1.0", 0, "## TITRE")],
                        },
                        {
                            "index": 2,
                            "bbox": [0, 0, 1, 1],
                            "label": "",
                            "chunk_index": 1,
                            "lines": [make_line("0.2.1", 1, "Dupont, rue A.")],
                        },
                    ],
                }
            ]
            source = Path(tmp_dir) / "annuaire.json"
            source.write_text(json.dumps(document), encoding="utf-8")
            records, raw_document, document_hash = load_json_lines(source)
            crf = ActiveCRF(records, raw_document)
            crf.set_labels({0: "B-TITLE"})
            session = Path(tmp_dir) / "annuaire.label-session.json"
            save_session(session, document_hash, crf, ["1808_AD75-PER292.7-186"])

            self.assertEqual(
                load_session_state(session, document_hash),
                (["B-TITLE", None], [0], {0: crf.label_timestamps[0]}, ["1808_AD75-PER292.7-186"]),
            )
            with self.assertRaises(ValueError):
                load_session_state(session, "another-document")

    def test_learned_ranges_are_the_other_corrected_ones(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root, curation = Path(tmp_dir) / "annuaires", Path(tmp_dir) / "curation"
            curation.mkdir()
            for page_range in ("1-2", "3-4", "5-6"):
                (root / "vol" / page_range).mkdir(parents=True)
                (root / "vol" / page_range / f"vol.{page_range}.lines.csv").touch()
            for page_range in ("1-2", "3-4"):  # 5-6 : table écrite, jamais corrigée
                (curation / f"vol.{page_range}.lines.patch.csv").touch()
            with patch("soduco.paths.ANNUAIRES_DIR", root), patch("soduco.paths.CURATION_DIR", curation):
                self.assertEqual(label_step.corrected_ranges("vol.1-2"), ["vol.3-4"])


class InterfaceTests(unittest.TestCase):
    """Boucle d'annotation avec des réponses simulées."""

    def annotate(self, *answers: str | type[BaseException]) -> tuple[ActiveCRF, str]:
        lines = ["## AGENS D'AFFAIRES", "Dupont, rue A, 1.", "suite [/bold] de l'entrée", "Durand, rue B, 2. " + "mot " * 100]
        crf = ActiveCRF([SourceLine(uid=f"1.1.{n}", source_row=n, text=text, page_index="1") for n, text in enumerate(lines, start=1)])
        self.addCleanup(crf.close)
        with tempfile.TemporaryDirectory() as folder, patch("builtins.input", side_effect=answers):
            with label_step.console.capture() as capture:
                annotate_interactively(crf, Path(folder) / "session.json", "hash")
        return crf, capture.get()

    def test_every_class_has_one_key(self) -> None:
        self.assertEqual(sorted(LABEL_KEYS.values()), sorted(CLASSES))

    def test_undo_inside_a_block_asks_the_same_line_again(self) -> None:
        crf, _ = self.annotate("1", "u", "4", "1", "q")
        self.assertEqual(sorted(label for label in crf.labels if label), ["B-ENTRY", "B-TITLE"])

    def test_undo_of_a_saved_answer_is_reported(self) -> None:
        crf, screen = self.annotate("4", "1", "u", "q")
        self.assertEqual(crf.annotated_count, 1)
        self.assertIn("Réponse annulée", screen)

    def test_unknown_key_asks_again(self) -> None:
        crf, screen = self.annotate("[/x]", "4", "1", "q")
        self.assertEqual(crf.annotated_count, 2)
        self.assertIn("« [/x] » n'est pas une touche", screen)

    def test_page_out_of_scope_then_everything_is_annotated(self) -> None:
        crf, _ = self.annotate("p")
        self.assertEqual(set(crf.labels), {"OUT OF SCOPE"})

    def test_long_line_does_not_hide_the_marker_and_the_given_class(self) -> None:
        _, screen = self.annotate("4", "q")
        self.assertRegex(screen, r"• +1 +B-TITLE +## AGENS")
        self.assertRegex(screen, r"▶ +2 +Dupont, rue A")

    def test_interruption_stops_like_q(self) -> None:
        for interruption in (KeyboardInterrupt, EOFError):
            crf, _ = self.annotate("4", "1", interruption)
            self.assertEqual(crf.annotated_count, 2)


if __name__ == "__main__":
    unittest.main()
