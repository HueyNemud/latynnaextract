import unittest

import numpy as np

from soduco.command import CommandError
from soduco.devtools.entries_audit import entry_weights, estimate, outcome, parse_gold, stratified_bootstrap
from soduco.devtools.entries_gold import stratum_size
from soduco.stats import boundary_interval, effective_size


def row(n, role, uuid, choix="", certitude="", strate="ancre", poids="10.0", origine="strates", texte="t"):
    return {
        "n": str(n),
        "origine": origine,
        "strate": strate,
        "poids": poids,
        "role": role,
        "texte": texte,
        "uuid": uuid,
        "choix": choix,
        "certitude": certitude,
        "note": "",
    }


class ParseGoldTest(unittest.TestCase):
    def test_answers_none_and_several(self):
        rows = [
            row(1, "gauche", "g1"),
            row(1, "nw", "d1", "x", "presque sûr"),
            row(2, "gauche", "g2", "aucun", "très incertain"),
            row(2, "nw", "d2"),
            row(3, "gauche", "g3"),
            row(3, "nom", "d3", "x"),
            row(3, "nom", "d4", "X"),
        ]
        entries, excluded = parse_gold(rows)
        self.assertEqual([e.answers for e in entries], [frozenset({"d1"}), frozenset(), frozenset({"d3", "d4"})])
        self.assertEqual([e.certain for e in entries], [True, False, True])
        self.assertEqual(excluded, [])

    def test_excluded_entry_keeps_stratum_population(self):
        rows = [row(1, "gauche", "g1", "exclue"), row(2, "gauche", "g2", "aucun")]
        entries, excluded = parse_gold(rows)
        self.assertEqual(len(excluded), 1)
        self.assertEqual(entries[0].population, 20.0)
        self.assertEqual(list(entry_weights(entries)), [20.0])

    def test_refusals(self):
        cases = {
            "non étiquetée": [row(1, "gauche", "g1"), row(1, "nw", "d1")],
            "sur la ligne gauche": [row(1, "gauche", "g1", "x")],
            "« aucun » et « x »": [row(1, "gauche", "g1", "aucun"), row(1, "nw", "d1", "x")],
            "valeur de choix inconnue": [row(1, "gauche", "g1", "erreur")],
            "certitude inconnue": [row(1, "gauche", "g1", "aucun", "bof")],
        }
        for message, rows in cases.items():
            with self.subTest(message), self.assertRaisesRegex(CommandError, message):
                parse_gold(rows)


class EstimateTest(unittest.TestCase):
    def test_outcomes_and_weighted_metrics(self):
        rows = [
            row(1, "gauche", "g1"),
            row(1, "nw", "d1", "x"),
            row(1, "segment", "d2"),
            row(2, "gauche", "g2", "aucun", strate="seule", poids="30.0"),
            row(2, "segment", "d3"),
        ]
        entries, _ = parse_gold(rows)
        right = outcome(entries[0], "d1")
        wrong = outcome(entries[0], "d2")
        self.assertTrue(right.correct and right.correct_link)
        self.assertTrue(wrong.wrong_link and wrong.missed and not wrong.unseen)
        self.assertTrue(outcome(entries[0], "zz").unseen)
        self.assertTrue(outcome(entries[1], None).correct)

        # Lien juste pour g1 (poids 10), lien faux pour g2 (poids 30).
        outcomes = [right, outcome(entries[1], "d3")]
        result = estimate(entries, outcomes, stratified_bootstrap(entries, 50, 0))
        np.testing.assert_allclose(result.point, [10 / 40, 1.0, 10 / 40])
        self.assertEqual((result.links, result.wrong, result.missed), (40.0, 30.0, 0.0))


class IntervalTest(unittest.TestCase):
    def test_no_error_does_not_give_an_interval_of_zero_width(self):
        rows = [r for n in range(20) for r in (row(n, "gauche", f"g{n}"), row(n, "nw", f"d{n}", "x"))]
        entries, _ = parse_gold(rows)
        result = estimate(entries, [outcome(e, f"d{e.n}") for e in entries], stratified_bootstrap(entries, 50, 0))
        low, high = result.interval(0)
        self.assertEqual((result.counts[0], round(result.effective[0]), high), (20, 20, 1.0))
        self.assertAlmostEqual(low, 0.025 ** (1 / 20))

    def test_unequal_weights_reduce_the_effective_size(self):
        self.assertAlmostEqual(effective_size(np.array([1.0, 1.0, 1.0, 1.0])), 4)
        self.assertLess(effective_size(np.array([100.0, 1.0, 1.0, 1.0])), 1.1)
        self.assertEqual(boundary_interval(0.0, 0.0), (0.0, 1.0))


class StratumSizeTest(unittest.TestCase):
    def test_large_stratum_is_drawn_more(self):
        self.assertEqual(stratum_size(15, 7000, 1.0, 250), 28)
        self.assertEqual(stratum_size(15, 400, 1.0, 250), 15)
        self.assertEqual(stratum_size(15, 4, 1.0, 250), 4)


if __name__ == "__main__":
    unittest.main()
