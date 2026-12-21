import argparse
import json
import os
import unittest
from types import SimpleNamespace
from unittest import mock

import jsonschema
from tests.test_export import SCHEMAS, ExportTestCase, complete_chain

from soduco.command import CommandError
from soduco.devtools.status import DONE, MISSING, STALE, locations_state
from soduco.export.locations import address_feature, locations_layer
from soduco.paths import LOCATIONS, STRUCTURE_JSON, volume_file
from soduco.pipeline import export, locate


def answer(statut: str = "placée", **fields) -> SimpleNamespace:
    """Réponse du géocodeur (`latynnalocate.Reponse`), placée à la maison par défaut."""
    values = dict(
        statut=statut,
        echelle="maison" if statut == "placée" else "",
        adresse="rue de la Paix › n° 12",
        point=(651_000.0, 6_862_000.0) if statut in ("placée", "ambiguë") else None,
        taille=12.4,
        probabilite=0.9876,
        voie="RUE DE LA PAIX",
        numero="12",
        numero_releve=True,
        reperes=[],
        voies_possibles=[("RUE DE LA PAIX", 0.99)],
        alertes=[],
    )
    return SimpleNamespace(**(values | fields))


def to_lonlat(x: float, y: float) -> tuple[float, float]:
    return 2.0 + x / 1e7, 48.0 + y / 1e7


SPAN, ENTRY = "11111111-1111-5111-8111-111111111111", "22222222-2222-5222-8222-222222222222"


class AddressFeatureTests(unittest.TestCase):
    def test_a_placed_address_has_a_point_in_longitude_latitude(self):
        feature = address_feature(SPAN, ENTRY, "rue de la Paix, 12.", 1, answer(), to_lonlat)

        self.assertEqual(feature["id"], f"{SPAN}/1")
        self.assertEqual(feature["geometry"], {"type": "Point", "coordinates": [2.0651, 48.6862]})
        properties = feature["properties"]
        self.assertEqual((properties["status"], properties["scale"]), ("placed", "building"))
        self.assertEqual((properties["extent"], properties["probability"], properties["street"]), (12, 0.988, "RUE DE LA PAIX"))

    def test_an_ambiguous_address_has_no_point_but_its_possible_streets(self):
        ambiguous = answer("ambiguë", voies_possibles=[("RUE FONTAINE", 0.4), ("RUE DES FONTAINES", 0.1)])

        feature = address_feature(SPAN, ENTRY, "rue Fontaine, 12.", 1, ambiguous, to_lonlat)

        self.assertIsNone(feature["geometry"])
        properties = feature["properties"]
        self.assertEqual(properties["status"], "ambiguous")
        self.assertEqual([properties[k] for k in ("scale", "extent", "probability", "street", "number_surveyed")], [None] * 5)
        self.assertEqual(properties["number"], "12")
        self.assertEqual([s["name"] for s in properties["streets"]], ["RUE FONTAINE", "RUE DES FONTAINES"])

    def test_an_unknown_status_is_refused(self):
        with self.assertRaisesRegex(ValueError, f"empan {SPAN} : statut du géocodeur inconnu « perdue »"):
            address_feature(SPAN, ENTRY, "x", 1, answer("perdue"), to_lonlat)


class LocationsLayerTests(unittest.TestCase):
    def test_one_feature_per_address_read_ranked_within_its_span(self):
        structure = {
            "entries": [
                {"id": ENTRY, "spans": [{"id": SPAN, "label": "ADDR", "normalized": "quai A, 1, et rue B, 2."}]},
                {"id": ENTRY.replace("2", "3"), "spans": [{"id": SPAN.replace("1", "4"), "label": "SUBJ", "normalized": "Durand"}]},
            ]
        }
        answers = {"quai A, 1, et rue B, 2.": [answer(), answer("ambiguë")]}

        layer, counts = locations_layer({"volume": "V"}, structure, answers, to_lonlat)

        self.assertEqual((layer["type"], layer["schema"], layer["volume"]), ("FeatureCollection", "numrev-locations/1", "V"))
        self.assertEqual([f["id"] for f in layer["features"]], [f"{SPAN}/1", f"{SPAN}/2"])
        self.assertEqual(counts, {"placed": 1, "placed/building": 1, "ambiguous": 1})


class LocateCommandTests(ExportTestCase):
    """`soduco locate` sur le volume de `test_export`, géocodeur simulé."""

    def setUp(self) -> None:
        super().setUp()
        complete_chain(self.range_dir)

    def run_locate(self, apply: bool = True) -> None:
        with (
            mock.patch.object(locate, "geocode_texts", lambda texts, date: {text: [answer()] for text in texts}),
            mock.patch.object(
                locate, "geocoder_provenance", lambda: {"commit": "c" * 40, "uncommitted_changes": False, "fingerprint": "f" * 64}
            ),
            mock.patch.object(locate, "lambert93_to_lonlat", lambda: to_lonlat),
            mock.patch.object(locate.importlib.util, "find_spec", lambda name: object()),
        ):
            locate.run(argparse.Namespace(folder=self.volume_dir, date=1807, apply=apply))

    def test_writes_the_layer_after_the_export(self):
        with self.assertRaisesRegex(CommandError, "lancez d'abord soduco export"):
            self.run_locate()
        export.run(argparse.Namespace(folder=self.volume_dir, apply=True))
        self.run_locate(apply=False)
        self.assertEqual(locations_state(self.volume_dir), (MISSING, None))

        self.run_locate()

        layer = json.loads(volume_file(self.volume_dir, LOCATIONS).read_text(encoding="utf-8"))
        schema = json.loads((SCHEMAS / "locations.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.validate(layer, schema, cls=jsonschema.Draft202012Validator)
        self.assertEqual(layer["date"], 1807)
        self.assertEqual([f["properties"]["text"] for f in layer["features"]], ["rue de la Paix, 12.", "rue Neuve, 3.", "rue A, 1."])
        self.assertEqual(list(layer["provenance"]["inputs"]), [volume_file(self.volume_dir, STRUCTURE_JSON).as_posix()])
        self.assertEqual(locations_state(self.volume_dir), (DONE, 1807))

        os.utime(volume_file(self.volume_dir, STRUCTURE_JSON), (4e9, 4e9))
        self.assertEqual(locations_state(self.volume_dir), (STALE, 1807))

    def test_a_stale_export_is_refused(self):
        export.run(argparse.Namespace(folder=self.volume_dir, apply=True))
        os.utime(self.range_dir / "V.7-8.ner.csv", (4e9, 4e9))

        with self.assertRaisesRegex(CommandError, "livrable périmé"):
            self.run_locate()


class LocationsSchemaTests(unittest.TestCase):
    def test_header_definitions_are_those_of_the_other_layers(self):
        locations, structure = (json.loads((SCHEMAS / f"{n}.schema.json").read_text(encoding="utf-8")) for n in ("locations", "structure"))
        for name in ("source", "range", "uuid"):
            self.assertEqual(locations["$defs"][name], structure["$defs"][name], name)
        provenance = dict(locations["$defs"]["provenance"]["properties"])
        del provenance["latynnalocate"]
        self.assertEqual(provenance, structure["$defs"]["provenance"]["properties"])


if __name__ == "__main__":
    unittest.main()
