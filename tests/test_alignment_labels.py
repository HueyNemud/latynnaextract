import tempfile
import unittest
from pathlib import Path

from soduco.alignment.labels import labelled_pairs, true_matches
from soduco.paths import Pair

HEADER = "n,strate,poids,origine,role,uuid,choix,certitude,texte,note\n"


def gold_rows(*rows: str) -> str:
    return HEADER + "".join(row + "\n" for row in rows)


class LabelledPairsTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "a__b.gold-entrees.csv").write_text(
            gold_rows(
                "1,s1,10,strates,gauche,g1,,sur,Dupont,",
                "1,s1,10,strates,candidate,d1,x,,Dupont,",
                "1,s1,10,strates,candidate,d2,,,Dupond,",
                "2,s1,10,strates,gauche,g2,aucun,,Martin,",
                "2,s1,10,strates,candidate,d3,,,Morin,",
            ),
            encoding="utf-8",
        )
        (self.dir / "a__b.silver-entrees.csv").write_text(
            gold_rows("1,s1,10,strates,gauche,g5,,incertain,Leroy,", "1,s1,10,strates,candidate,d5,x,,Leroy,"), encoding="utf-8"
        )
        (self.dir / "b__c.silver-entrees.csv").write_text(gold_rows(), encoding="utf-8")
        (self.dir / "b__c.patch.csv").write_text("", encoding="utf-8")

    def test_pairs_with_labels_except_the_excluded_one(self):
        self.assertEqual([p.name for p in labelled_pairs(data_dir=self.dir)], ["a__b", "b__c"])
        self.assertEqual([p.name for p in labelled_pairs(Pair("a", "b"), self.dir)], ["b__c"])

    def test_true_matches_of_gold_and_silver(self):
        self.assertEqual(true_matches(Pair("a", "b"), self.dir), [("g1", "d1"), ("g5", "d5")])


if __name__ == "__main__":
    unittest.main()
