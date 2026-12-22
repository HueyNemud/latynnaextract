import unittest

from soduco.devtools.ner_dataset import Candidate, is_usable, near_gold
from soduco.ner.spans import Span


def candidate(*labels: str, curated: bool = False) -> Candidate:
    spans = [Span(start=10 * rank, end=10 * rank + 5, label=label, score=None) for rank, label in enumerate(labels)]
    return Candidate("texte", "texte", spans, "volume", "cle", "1", "w", curated)


class UsableTests(unittest.TestCase):
    def test_entry_without_leading_subject_is_kept_only_if_corrected_by_hand(self) -> None:
        self.assertTrue(is_usable(candidate("SUBJ", "ADDR")))
        self.assertFalse(is_usable(candidate("DESC", "SUBJ", "ADDR")))
        self.assertTrue(is_usable(candidate("DESC", "SUBJ", "ADDR", curated=True)))
        self.assertFalse(is_usable(candidate(curated=True)))


class NearGoldTests(unittest.TestCase):
    def test_same_line_read_by_another_ocr_is_excluded(self) -> None:
        gold = ["Darcourt, R. Galande, 43. — Panthéon."]
        texts = ["Darcourt, R. Galaade, 43. —Panthéon", "Darnaud, R. Poissonnière, 139 — Faubourg Montmartre."]
        self.assertEqual(near_gold(texts, gold), {texts[0]})
        self.assertEqual(near_gold(texts, []), set())
