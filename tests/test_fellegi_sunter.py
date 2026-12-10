import unittest

from numrev.alignment.fellegi_sunter import fields, name_core, rubric_affinity, street_key
from numrev.alignment.records import Record


def record(tagged_text: str, subj: str, section: str = "papiers peints fab et mds de") -> Record:
    return Record("doc.ner.csv", "u1", 0, "1", section, section.upper(), subj, "", "", tagged_text)


class FieldsTest(unittest.TestCase):
    def test_name_and_section(self):
        values = fields(record("<SUBJ>Sevin (V.e)</SUBJ>, <ADDR>boulev. Bonne-Nouvelle, 21.</ADDR>", "Sevin (V.e)"))
        self.assertEqual(values["subj"], "sevinve")
        self.assertEqual(values["name_ngrams"], ["evi", "sev", "vin"])
        self.assertEqual(values["subj_initial"], "s")
        self.assertEqual(values["section_head"], "papier")

    def test_address_words_and_number(self):
        values = fields(record("<SUBJ>Joulet</SUBJ>, <DESC>peintre</DESC>, <ADDR>R. Hillerin-Bertin, 448.—Ouest.</ADDR>", "Joulet"))
        self.assertEqual(values["street"], ["bertin", "hillerin", "ouest"])
        self.assertEqual(values["number"], "448")
        self.assertEqual(values["activity"], ["peintre"])

    def test_missing_fields_are_null(self):
        values = fields(record("<SUBJ>Tripier</SUBJ>.", "Tripier", section=""))
        self.assertIsNone(values["activity"])
        self.assertIsNone(values["street"])
        self.assertIsNone(values["number"])
        self.assertIsNone(values["section"])


class BlockingKeysTest(unittest.TestCase):
    def test_name_core_drops_titles_and_qualifiers(self):
        self.assertEqual(name_core("S. Ex. M. Monge"), "monge")
        self.assertEqual(name_core("Josse, (Mad. Ve.)"), "josse")
        self.assertEqual(name_core("Duhamel (Ve.) et comp."), "duhamel")
        self.assertEqual(name_core("Le Blanc"), "leblanc")
        self.assertEqual(name_core("M."), "m")

    def test_street_key_takes_longest_word_and_number(self):
        self.assertEqual(street_key(["verneuil"], "43"), "verneuil 43")
        self.assertEqual(street_key(["croix", "petits", "champs"], "12"), "petits 12")
        self.assertIsNone(street_key(["verneuil"], None))


class RubricAffinityTest(unittest.TestCase):
    def test_linked_and_strongly_linked(self):
        anchors = [("negocians", "negocians")] * 50 + [("negocians", "brodeurs")] * 3 + [("brodeurs", "brodeurs")] * 5
        anchors += [("epiciers", "merciers")] * 2 + [("epiciers", "epiciers")] * 40 + [("merciers", "merciers")] * 40
        anchors += [("orfevres", "architectes")]
        strong, linked = rubric_affinity(anchors)
        # 3 ancres, 3/8 des ancres de Brodeurs (droite) : fortement liées, dans les deux sens.
        self.assertIn("d:brodeurs", strong["g:negocians"])
        self.assertIn("g:negocians", strong["d:brodeurs"])
        # 2 ancres : liées seulement.
        self.assertIn("d:merciers", linked["g:epiciers"])
        self.assertNotIn("d:merciers", strong["g:epiciers"])
        # Une seule ancre : rien.
        self.assertNotIn("g:orfevres", linked)

    def test_empty_sections_ignored(self):
        strong, linked = rubric_affinity([("", "negocians")] * 5)
        self.assertEqual((dict(strong), dict(linked)), ({}, {}))


if __name__ == "__main__":
    unittest.main()
