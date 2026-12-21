"""Étape 9, facultative · géocodage des adresses d'un volume
(`<volume>.structure.json` → `<volume>.locations.geojson`).

Chaque empan `ADDR` de la couche structurée est confié au géocodeur de
`../latynnalocate` (groupe `locate` : `uv sync --group locate`), qui y lit
une ou plusieurs adresses et place chacune sur le Paris du cadastre. La
couche géographique (`soduco/export/locations.py`) est un GeoJSON en
longitude/latitude (WGS84), un objet par adresse lue, relié à son empan et
à son entrée par leurs identifiants : elle enrichit le livrable sans le
modifier. Étape dérivée, comme l'export : elle se recalcule à l'identique
(date mise à part) tant que le livrable et le géocodeur ne changent pas.

La date (année de l'annuaire) est donnée par `--date` : le géocodeur s'en
sert pour juger des numéros (numérotation de 1805) et des sections. Chaque
texte d'adresse distinct n'est géocodé qu'une fois, sur plusieurs processus.
"""

import argparse
import importlib.util
import json
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from multiprocessing import get_context
from typing import Any

from rich.progress import track

from soduco.command import APPLY_FLAG, CommandError, Writes, add_apply_argument, add_folder_argument, console, require_volume
from soduco.devtools.status import MISSING, STALE, export_state
from soduco.export.layers import STRUCTURE_SCHEMA
from soduco.export.locations import PLACED, SCALES, STATUSES, address_spans, locations_layer
from soduco.paths import LOCATIONS, STRUCTURE_JSON, range_dirs, volume_file
from soduco.pipeline.export import sha256, soduco_commit, write_json

LAMBERT_93, WGS84 = 2154, 4326  # repère du géocodeur, repère du GeoJSON (RFC 7946)
MAX_WORKERS = 8

DESCRIPTION = """Étape 9, facultative · géocodage des adresses d'un volume (<volume>.structure.json → <volume>.locations.geojson).

Lit chaque adresse du livrable du volume et la place sur le plan de Paris avec le géocodeur latynnalocate.
Une adresse n'a un point (longitude, latitude) que si elle est placée avec assez de certitude ; sinon, son statut
dit pourquoi (ambiguë, inconnue, hors zone) et ses voies possibles sont données. Le fichier est un GeoJSON,
qui s'ouvre tel quel dans QGIS ; chaque point renvoie à son adresse et à son entrée du livrable.
--date est l'année de l'annuaire : le géocodeur en tient compte pour les numéros et les sections.
Refuse un livrable absent ou périmé (voir soduco status). Nécessite le géocodeur : uv sync --group locate.
Format : docs/format_export.md."""


def add_arguments(parser: argparse.ArgumentParser) -> None:
    add_folder_argument(parser, "Un volume, annuaires/<volume>.")
    parser.add_argument(
        "--date",
        type=int,
        required=True,
        metavar="année",
        help="Année de l'annuaire (ex. 1807 ; pour l'an XIII, 1804 ou 1805 selon la période qu'il décrit). Recopiée dans le fichier.",
    )
    add_apply_argument(parser)


# Géocodeur chargé une fois avant de lancer les processus, qui en héritent (fork).
_geocoder: Any = None


def _geocode(request: tuple[str, int]) -> list[Any]:
    from latynnalocate import geocoder

    text, date = request
    return geocoder(_geocoder, text, date)


def geocode_texts(texts: list[str], date: int) -> dict[str, list[Any]]:
    """Réponses du géocodeur pour chaque texte, sur au plus `MAX_WORKERS` processus."""
    global _geocoder
    # Un fil de calcul par processus : sinon chacun lance ceux de numpy et de scipy sur tous les cœurs. À fixer avant
    # leur premier import, que fait le géocodeur.
    for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(variable, "1")
    with console.status("Chargement du géocodeur…"):
        from latynnalocate import charger

        _geocoder = charger()
    workers = max(1, min(MAX_WORKERS, os.cpu_count() or 1))
    requests = [(text, date) for text in texts]
    with ProcessPoolExecutor(workers, mp_context=get_context("fork")) as pool:
        answers = pool.map(_geocode, requests, chunksize=32)
        found = list(track(answers, total=len(texts), description=f"Géocodage ({workers} processus)", console=console))
    return dict(zip(texts, found, strict=True))


def geocoder_provenance() -> dict[str, Any]:
    """Commit de latynnalocate, modifications non commitées de son code, et empreinte du code et des tables lus."""
    from latynnalocate import provenance

    p = provenance()
    return {"commit": p["commit"], "uncommitted_changes": p["modifie"], "fingerprint": p["empreinte"]}


def lambert93_to_lonlat():
    """Lambert-93 (m) → (longitude, latitude) en degrés WGS84."""
    from pyproj import Transformer

    return Transformer.from_crs(LAMBERT_93, WGS84, always_xy=True).transform


def summary(counts: Counter) -> str:
    """« 19 980 adresses : 85,1 % placées (maison 60,2 %, …), … » : parts de chaque statut, et de chaque échelle des placées."""
    total = sum(counts[status] for status in STATUSES.values())

    def share(n: int) -> str:
        return f"{100 * n / total:.1f} %".replace(".", ",") if total else "—"

    names = {v: k for k, v in STATUSES.items()}
    scales = ", ".join(f"{name} {share(counts[f'{PLACED}/{scale}'])}" for name, scale in SCALES.items() if counts[f"{PLACED}/{scale}"])
    parts = [
        f"{names[status]} {share(counts[status])}" + (f" ({scales})" if status == PLACED and scales else "")
        for status in STATUSES.values()
        if counts[status]
    ]
    return f"{total} adresse(s) lue(s) : " + ", ".join(parts)


def run(args: argparse.Namespace) -> None:
    volume_dir = require_volume(args.folder, "locate")
    structure_path = volume_file(volume_dir, STRUCTURE_JSON)
    state = export_state(volume_dir, range_dirs(volume_dir))
    if state == MISSING:
        raise CommandError(f"entrée absente : {structure_path} (lancez d'abord soduco export).")
    if state == STALE:
        raise CommandError(
            f"{structure_path} : livrable périmé (une plage a changé depuis l'export). "
            f"Ensuite : uv run soduco export {volume_dir} {APPLY_FLAG}"
        )
    structure = json.loads(structure_path.read_text(encoding="utf-8"))
    if structure.get("schema") != STRUCTURE_SCHEMA:
        raise CommandError(
            f"{structure_path} : format « {structure.get('schema')} », attendu « {STRUCTURE_SCHEMA} » (relancer soduco export)."
        )
    if importlib.util.find_spec("latynnalocate") is None:  # sans l'importer : numpy ne doit pas encore être chargé
        raise CommandError("paquet latynnalocate absent : uv sync --group locate")

    texts = list(dict.fromkeys(text for _, _, text in address_spans(structure)))
    console.print(f"{volume_dir.name} : {len(texts)} texte(s) d'adresse distinct(s), date {args.date}.")
    answers = geocode_texts(texts, args.date) if texts else {}
    header = {
        "volume": structure["volume"],
        "source": structure["source"],
        "ranges": structure["ranges"],
        "date": args.date,
        "provenance": {
            "numrev": soduco_commit(),
            "latynnalocate": geocoder_provenance(),
            "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "inputs": {structure_path.as_posix(): sha256(structure_path)},
        },
    }
    try:
        layer, counts = locations_layer(header, structure, answers, lambert93_to_lonlat())
    except ValueError as error:
        raise CommandError(f"{structure_path} : {error}") from error

    console.print(summary(counts))
    output = volume_file(volume_dir, LOCATIONS)
    writes = Writes(args.apply)
    writes.add(output, lambda: write_json(output, layer))
    writes.finish(console)
