import unittest

from numrev.alignment.fellegi_sunter import fields
from numrev.alignment.records import Record


def record(tagged_text: str, subj: str, section: str = "papiers peints fab et mds de") -> Record:
    return Record("doc.ner.csv", "u1", 0, "1", section, section.upper(), subj, "", "", tagged_text)


class FieldsTest(unittest.TestCase):
    def test_name_and_section(self):
        values = fields(record("<SUBJ>Sevin (V.e)</SUBJ>, <ADDR>boulev. Bonne-Nouvelle, 21.</ADDR>", "Sevin (V.e)"))
        self.assertEqual(values["subj"], "sevinve")
        self.assertEqual((values["subj_prefix"], values["subj_initial"]), ("sevi", "s"))
        self.assertEqual(values["section_head"], "papiers")

    def test_address_words_and_number(self):
        values = fields(record("<SUBJ>Joulet</SUBJ>, <DESC>peintre</DESC>, <ADDR>R. Hillerin-Bertin, 448.—Ouest.</ADDR>", "Joulet"))
        self.assertEqual(values["street"], ["bertin", "hillerin", "ouest"])
        self.assertEqual(values["number"], "448")
        self.assertEqual(values["desc"], ["peintre"])

    def test_missing_fields_are_null(self):
        values = fields(record("<SUBJ>Tripier</SUBJ>.", "Tripier", section=""))
        self.assertIsNone(values["desc"])
        self.assertIsNone(values["street"])
        self.assertIsNone(values["number"])
        self.assertIsNone(values["section"])


if __name__ == "__main__":
    unittest.main()
