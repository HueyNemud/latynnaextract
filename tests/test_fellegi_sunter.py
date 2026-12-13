import unittest

import duckdb

from soduco.alignment.fellegi_sunter import STREET_LEVELS, coincidence_risk, fields, name_core, rescue_unlinked, rubric_affinity, street_key
from soduco.alignment.records import SOURCE_SPLINK, SOURCE_SPLINK_RESCUE, Link, Record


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
        self.assertEqual(name_core("Leduc le jeune"), "leduc")
        self.assertEqual(name_core("Dumont l'aîné"), "dumont")
        self.assertEqual(name_core("Audebert (neveu)"), "audebert")

    def test_street_key_takes_longest_word_and_number(self):
        self.assertEqual(street_key(["verneuil"], "43"), "verneuil 43")
        self.assertEqual(street_key(["croix", "petits", "champs"], "12"), "petits 12")
        self.assertIsNone(street_key(["verneuil"], None))


class RubricAffinityTest(unittest.TestCase):
    def test_linked_rubrics(self):
        links = [("negocians", "negocians")] * 50 + [("negocians", "brodeurs")] * 3 + [("brodeurs", "brodeurs")] * 5
        links += [("epiciers", "merciers")] * 2 + [("epiciers", "epiciers")] * 40 + [("merciers", "merciers")] * 40
        links += [("vins", "orfevres")] * 3 + [("vins", "vins")] * 100 + [("orfevres", "orfevres")] * 30
        linked = rubric_affinity(links)
        # 3 liens, 3/8 des liens de Brodeurs (droite) : liées, dans les deux sens.
        self.assertIn("d:brodeurs", linked["g:negocians"])
        self.assertIn("g:negocians", linked["d:brodeurs"])
        # 2 liens seulement, ou 3 liens mais moins de 20 % de la plus petite rubrique : rien.
        self.assertNotIn("d:merciers", linked["g:epiciers"])
        self.assertNotIn("d:orfevres", linked["g:vins"])

    def test_empty_sections_ignored(self):
        self.assertEqual(dict(rubric_affinity([("", "negocians")] * 5)), {})


def entry(uuid: str, subj: str, section: str, markdown: str = "") -> Record:
    return Record("doc.ner.csv", uuid, 0, "1", section, section.upper(), subj, "", markdown or subj, f"<SUBJ>{subj}</SUBJ>")


RARE = {"soubeiran": 0.0001, "julien": 0.002}
LINKED = {"g:instituteurs particuliers": {"d:instituteurs tenant maison"}}


class StreetLevelTest(unittest.TestCase):
    def level(self, left, right):
        """Rang du premier niveau de la voie satisfait (len(STREET_LEVELS) : aucun)."""
        for rank, (sql, _) in enumerate(STREET_LEVELS):
            query = f"SELECT {sql} FROM (SELECT ?::VARCHAR[] AS street_l, ?::VARCHAR[] AS street_r)"
            if duckdb.execute(query, [left, right]).fetchone()[0]:
                return rank
        return len(STREET_LEVELS)

    def test_short_address_found_whole_in_a_longer_one(self):
        self.assertEqual(self.level(["vivienne"], ["bacq", "vivienne"]), 0)
        self.assertEqual(self.level(["faub", "honore"], ["faub", "honore"]), 0)

    def test_noisy_addresses_fall_back_to_common_words(self):
        self.assertEqual(self.level(["celle", "elys", "faub", "honore", "marigny"], ["departement", "faub", "haute", "honore"]), 1)
        self.assertEqual(self.level(["lille", "ste"], ["lille", "bacq"]), 2)
        self.assertEqual(self.level(["lille"], ["bacq"]), 3)


class RescueUnlinkedTest(unittest.TestCase):
    def links(self, left, right, linked=(), frequency=None, sections=None):
        return rescue_unlinked(left, right, list(linked), sections or {}, frequency or RARE)

    def test_rare_name_alone_in_same_rubric_is_linked(self):
        found = self.links([entry("g1", "Soubeiran", "agens de change")], [entry("d1", "Soubeiran", "agens de change")])
        self.assertEqual([(k.left_uuid, k.right_uuid, k.source) for k in found], [("g1", "d1", SOURCE_SPLINK_RESCUE)])
        self.assertAlmostEqual(found[0].score, 1 - coincidence_risk(0.0001, 1))

    def test_qualifiers_are_ignored_but_rubric_titles_must_be_the_same(self):
        found = self.links([entry("g1", "Soubeiran (V.e)", "agens de change")], [entry("d1", "Soubeiran", "agens de change")])
        self.assertEqual(len(found), 1)
        self.assertEqual(self.links([entry("g1", "Lebœuf", "toiles marchands de")], [entry("d1", "Lebœuf", "bois marchands de")]), [])

    def test_reference_entries_only_match_references(self):
        left = [entry("g1", "Decaix", "mousselines", "Decaix; *voyez* Hennecart, Neveu et Decaix.")]
        self.assertEqual(self.links(left, [entry("d1", "Decaix", "mousselines")]), [])
        right = [entry("d1", "Decaix", "mousselines", "Decaix. V. Hennecart, Neveu et Decaix.")]
        self.assertEqual(len(self.links(left, right)), 1)

    def test_common_name_in_large_rubric_is_left_free(self):
        left = [entry("g1", "Julien", "vins")] + [entry(f"g{i}", f"Nom{i}", "vins") for i in range(2, 60)]
        right = [entry("d1", "Julien", "vins")] + [entry(f"d{i}", f"Nom{i}", "vins") for i in range(2, 60)]
        frequency = RARE | {f"nom{i}": 1.0 for i in range(2, 60)}  # noms absents des deux côtés : jamais liés
        self.assertGreater(coincidence_risk(0.002, 59), 0.05)
        self.assertEqual(self.links(left, right, frequency=frequency), [])

    def test_two_candidates_is_ambiguous(self):
        right = [entry("d1", "Soubeiran", "agens de change"), entry("d2", "Soubeiran", "agens de change")]
        self.assertEqual(self.links([entry("g1", "Soubeiran", "agens de change")], right), [])

    def test_entries_settled_by_an_identical_name_are_not_candidates(self):
        left = [entry("g1", "Niodot père", "papetiers"), entry("g2", "Niodot", "papetiers")]
        right = [entry("d1", "Niodot père", "papetiers"), entry("d2", "Niodot (V.e)", "papetiers")]
        found = self.links(left, right, linked=[Link("g1", "d1", 0.99, SOURCE_SPLINK)])
        self.assertEqual([(k.left_uuid, k.right_uuid) for k in found], [("g2", "d2")])

    def test_entries_linked_to_another_name_still_make_it_ambiguous(self):
        left = [entry("g1", "Niodot fils aîné", "papetiers"), entry("g2", "Niodot fils jeune", "papetiers")]
        right = [entry("d1", "Niodot", "papetiers"), entry("d2", "Niodot (V.e)", "papetiers")]
        self.assertEqual(self.links(left, right, linked=[Link("g1", "d1", 0.99, SOURCE_SPLINK)]), [])

    def test_linked_rubrics_but_not_unrelated_ones(self):
        left = [entry("g1", "Soubeiran", "instituteurs particuliers")]
        self.assertEqual(len(self.links(left, [entry("d1", "Soubeiran", "instituteurs tenant maison")], sections=LINKED)), 1)
        self.assertEqual(self.links(left, [entry("d1", "Soubeiran", "horlogers")], sections=LINKED), [])


if __name__ == "__main__":
    unittest.main()
