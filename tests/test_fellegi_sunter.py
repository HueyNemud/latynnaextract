import math
import unittest

import duckdb
import pandas as pd

from soduco.alignment.affinity import rubric_affinity
from soduco.alignment.fellegi_sunter import (
    ADDRESS_LEVELS,
    NAME_LEVELS,
    UNRELATED_NAME_M,
    coincidence_risk,
    fields,
    name_core,
    name_level,
    name_m,
    prior,
    rescue_unlinked,
    street_key,
    tied_entries,
    with_competition,
    with_prior,
)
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


class AddressLevelTest(unittest.TestCase):
    def level(self, left, right, number_l="12", number_r="12"):
        """Libellé du premier niveau d'adresse satisfait (« aucun » sinon)."""
        for sql, label in ADDRESS_LEVELS:
            query = (
                f"SELECT {sql} FROM (SELECT ?::VARCHAR[] AS street_l, ?::VARCHAR[] AS street_r, "
                "?::VARCHAR AS number_l, ?::VARCHAR AS number_r)"
            )
            if duckdb.execute(query, [left, right, number_l, number_r]).fetchone()[0]:
                return label
        return "aucun"

    def test_short_address_found_whole_in_a_longer_one(self):
        self.assertEqual(self.level(["vivienne"], ["bacq", "vivienne"]), "voie complète, même numéro")
        self.assertEqual(self.level(["vivienne"], ["bacq", "vivienne"], "12", "4"), "voie complète, numéro autre ou absent")

    def test_same_number_ranks_before_street_alone(self):
        self.assertEqual(self.level(["lille", "ste"], ["lille", "bacq"]), "voie partielle, même numéro")
        self.assertEqual(self.level(["lille"], ["bacq"]), "même numéro, voie autre")

    def test_noisy_addresses_fall_back_to_common_words(self):
        noisy = (["celle", "elys", "faub", "honore", "marigny"], ["departement", "faub", "haute", "honore"])
        self.assertEqual(self.level(*noisy, "3", None), "2 mots communs ou plus")
        self.assertEqual(self.level(["lille", "ste"], ["lille", "bacq"], "3", "4"), "1 mot commun")
        self.assertEqual(self.level(["lille"], ["bacq"], "3", "4"), "aucun")


class NameWeightTest(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(name_level("dupont", "dupont"), "identique")
        self.assertEqual(name_level("dupont", "dupond"), "≥ 0,92")
        self.assertEqual(name_level("girardin", "bernard"), "autre")

    def test_m_is_smoothed_share_of_true_matches(self):
        pairs = [(entry("g1", "Dupont", "vins"), entry("d1", "Dupont", "vins"))] * 3
        pairs += [(entry("g2", "Dupont", "vins"), entry("d2", "Dupond", "vins")), (entry("g3", "Tripier", "vins"), entry("d3", "", "vins"))]
        m, counts = name_m(pairs)
        self.assertEqual(counts, {"identique": 3, "≥ 0,92": 1})  # paire sans nom ignorée
        self.assertAlmostEqual(m["identique"], (1 - UNRELATED_NAME_M) * 4 / 8)
        self.assertAlmostEqual(sum(m.values()), 1)
        self.assertEqual(list(m), list(NAME_LEVELS))

    def test_share_of_unrelated_names_does_not_depend_on_the_number_of_labels(self):
        pair = (entry("g1", "Dupont", "vins"), entry("d1", "Dupont", "vins"))
        self.assertEqual({name_m([pair] * n)[0]["autre"] for n in (1, 50)}, {UNRELATED_NAME_M})

    def test_no_named_pair_is_an_error(self):
        with self.assertRaises(ValueError):
            name_m([])


class PriorTest(unittest.TestCase):
    def test_rescaling_changes_only_the_prior_term(self):
        base, new = prior(0.6, 100, 200), prior(0.9, 100, 200)
        table = pd.DataFrame({"match_weight": [0.0, 3.0]})
        rescaled = with_prior(table, base, new)
        shift = math.log2(new / (1 - new)) - math.log2(base / (1 - base))
        self.assertAlmostEqual(rescaled["match_weight"][1] - 3.0, shift)
        self.assertAlmostEqual(rescaled["match_probability"][0], 1 / (1 + 2.0**-shift))


class CompetitionTest(unittest.TestCase):
    @staticmethod
    def table(*pairs):
        rows = [{"unique_id_l": a, "unique_id_r": b, "match_weight": w, "match_probability": 1 / (1 + 2.0**-w)} for a, b, w in pairs]
        return pd.DataFrame(rows)

    def test_single_candidate_keeps_its_probability(self):
        table = with_competition(self.table(("g1", "d1", 3.0), ("g2", "d2", 1.0)))
        self.assertAlmostEqual(table["competition"][0], table["match_probability"][0])

    def test_tied_candidates_fall_below_one_half_and_are_counted(self):
        table = with_competition(self.table(("g1", "d1", 12.0), ("g1", "d2", 12.0), ("g2", "d3", 12.0)))
        self.assertGreater(table["match_probability"][0], 0.99)
        self.assertLess(table["competition"][0], 0.5)
        self.assertEqual(tied_entries(table, {"g1", "g2"}, 0.5), 1)

    def test_a_much_weaker_rival_changes_little(self):
        table = with_competition(self.table(("g1", "d1", 12.0), ("g2", "d1", 0.0)))
        self.assertGreater(table["competition"][0], 0.99)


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
