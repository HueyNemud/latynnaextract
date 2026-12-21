"""Couche géographique d'un volume (`soduco locate`) : les adresses de la couche
structurée placées par le géocodeur, en GeoJSON. Fonctions pures ; lecture,
géocodage et écriture dans `soduco/pipeline/locate.py`. Format :
`docs/format_export.md`, schéma `schemas/locations.schema.json`.

Un objet (`Feature`) par adresse lue : un empan `ADDR` peut en contenir
plusieurs (« quai des Orfèvres, 40, et r. de Harlay, 3 »), et en contient
au moins une, même quand le géocodeur n'y lit rien. Seule une adresse
placée a un point ; une adresse ambiguë n'en a pas, ses voies possibles
sont dans ses propriétés.
"""

from collections import Counter
from collections.abc import Callable, Iterator
from typing import Any

LOCATIONS_SCHEMA = "numrev-locations/1"

# Valeurs du géocodeur (latynnalocate) → valeurs du format. Une valeur inconnue est refusée : le géocodeur a changé.
STATUSES = {"placée": "placed", "ambiguë": "ambiguous", "inconnue": "unknown", "hors zone": "outside", "sans adresse": "no_address"}
SCALES = {"maison": "building", "abords": "vicinity", "voie": "street", "zone": "area"}
PLACED = "placed"
DEGREE_DECIMALS = 6  # environ 10 cm, bien en deçà de la précision des sources


def address_spans(structure: dict[str, Any]) -> Iterator[tuple[str, str, str]]:
    """(empan, entrée, texte normalisé) de chaque empan `ADDR`, dans l'ordre du document."""
    for entry in structure["entries"]:
        for span in entry["spans"]:
            if span["label"] == "ADDR":
                yield span["id"], entry["id"], span["normalized"]


def address_feature(
    span: str, entry: str, text: str, rank: int, answer: Any, to_lonlat: Callable[[float, float], tuple[float, float]]
) -> dict[str, Any]:
    """Objet GeoJSON d'une adresse lue. `answer` : une `latynnalocate.Reponse` ; `rank` : rang de l'adresse dans
    l'empan, à partir de 1 ; `to_lonlat` : Lambert-93 → (longitude, latitude)."""
    if answer.statut not in STATUSES:
        raise ValueError(f"empan {span} : statut du géocodeur inconnu « {answer.statut} » (attendu : {', '.join(STATUSES)})")
    status = STATUSES[answer.statut]
    placed = status == PLACED and answer.point is not None
    if placed and answer.echelle not in SCALES:
        raise ValueError(f"empan {span} : échelle du géocodeur inconnue « {answer.echelle} » (attendu : {', '.join(SCALES)})")
    geometry = None
    if placed:
        lon, lat = to_lonlat(*answer.point)
        geometry = {"type": "Point", "coordinates": [round(lon, DEGREE_DECIMALS), round(lat, DEGREE_DECIMALS)]}
    return {
        "type": "Feature",
        "id": f"{span}/{rank}",
        "geometry": geometry,
        "properties": {
            "span": span,
            "entry": entry,
            "rank": rank,
            "text": text,
            "read": answer.adresse or None,
            "status": status,
            "scale": SCALES[answer.echelle] if placed else None,
            "extent": round(answer.taille) if placed else None,
            "probability": round(answer.probabilite, 3) if placed else None,
            "street": (answer.voie or None) if placed else None,
            "number": answer.numero or None,
            "number_surveyed": answer.numero_releve if placed and answer.numero else None,
            "streets": [{"name": name, "share": round(share, 3)} for name, share in answer.voies_possibles],
            "landmarks": list(answer.reperes),
            "alerts": list(answer.alertes),
        },
    }


def locations_layer(
    header: dict[str, Any],
    structure: dict[str, Any],
    answers: dict[str, list[Any]],
    to_lonlat: Callable[[float, float], tuple[float, float]],
) -> tuple[dict[str, Any], Counter]:
    """Le GeoJSON du volume et le compte des adresses par statut (et par échelle pour les placées : `placed/building`…).
    `answers` : réponses du géocodeur par texte normalisé d'empan."""
    features, counts = [], Counter()
    for span, entry, text in address_spans(structure):
        for rank, answer in enumerate(answers[text], start=1):
            feature = address_feature(span, entry, text, rank, answer, to_lonlat)
            properties = feature["properties"]
            counts[properties["status"]] += 1
            if properties["scale"]:
                counts[f"{PLACED}/{properties['scale']}"] += 1
            features.append(feature)
    return {"type": "FeatureCollection", "schema": LOCATIONS_SCHEMA, **header, "features": features}, counts
