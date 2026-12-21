"""Liens d'alignement : type de score, probabilité avec concurrentes, lecture du CSV."""

import tempfile
import unittest
from pathlib import Path

from soduco.alignment.patch import PatchEntry, apply_patch
from soduco.alignment.records import (
    LINK_SOURCES,
    SCORE_PROBABILITY,
    SCORE_SIMILARITY,
    SCORE_TYPES,
    SOURCE_MANUAL,
    SOURCE_NW,
    SOURCE_SPLINK,
    Link,
    Record,
    read_links,
    write_links,
)
from soduco.command import CommandError


def record(uuid: str) -> Record:
    return Record("doc.ner.csv", uuid, 0, "1", "vins", "VINS", "Dupont", "Dupont", "Dupont", "<SUBJ>Dupont</SUBJ>")


class LinkTest(unittest.TestCase):
    def test_score_type_follows_the_source(self):
        self.assertEqual(Link("g", "d", 0.9, SOURCE_NW).score_type, SCORE_SIMILARITY)
        self.assertEqual(Link("g", "d", None, SOURCE_MANUAL).score_type, "")
        self.assertEqual({source for source in LINK_SOURCES if source not in SCORE_TYPES}, {SOURCE_MANUAL, "manuel-incertain"})

    def test_validated_pair_keeps_the_machine_score_and_its_type(self):
        links = [Link("g", "d", 0.9, SOURCE_SPLINK, competition=0.4)]
        patched, _ = apply_patch(links, [PatchEntry(left_uuid="g", right_uuid="d")])
        self.assertEqual(patched, [Link("g", "d", 0.9, SOURCE_MANUAL, SCORE_PROBABILITY, 0.4)])

    def test_round_trip_and_refusal_of_a_missing_column(self):
        links = [Link("g", "d", 0.9, SOURCE_SPLINK, competition=0.4)]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "A__B.splink.csv"
            write_links(path, links, {"g": record("g")}, {"d": record("d")})
            self.assertEqual(read_links(path), links)
            path.write_text("left_uuid,right_uuid,score,source\ng,d,0.9,splink\n", encoding="utf-8")
            with self.assertRaisesRegex(CommandError, "score_type"):
                read_links(path)


if __name__ == "__main__":
    unittest.main()
