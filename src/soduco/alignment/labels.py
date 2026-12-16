"""Étiquettes des entrées (golds et silvers de `soduco gold entries` /
`soduco gold silver`) : lecture et validation d'un fichier, et vraies
correspondances des paires étiquetées.

`soduco audit entries` les évalue ; `soduco align splink` y apprend le poids
du nom (`fellegi_sunter.name_m`), sur les paires étiquetées **autres** que
celle qu'il aligne : la répartition des niveaux d'accord du nom parmi les
vraies correspondances est stable d'une paire d'éditions à l'autre
(`docs/alignement_probabiliste.md`).
"""

import csv
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

from soduco.alignment.records import Record, load_volume
from soduco.command import CommandError
from soduco.curation import read_csv
from soduco.paths import ALIGNMENT_DATA_DIR, Pair

LABEL_SUFFIXES = (".gold-entrees.csv", ".silver-entrees.csv")

DISAGREEMENT_ORIGIN = "desaccord splink-nw"
CHOICE_MATCH, CHOICE_NONE, CHOICE_EXCLUDED = "x", "aucun", "exclue"
CERTAIN = {"", "sur", "presque sur", "assez sur"}
UNCERTAIN = {"incertain", "tres incertain", "probable", "plausible"}


@dataclass(frozen=True)
class GoldEntry:
    n: str
    stratum: str
    disagreement: bool  # tirée parmi les désaccords nw / splink
    population: float  # effectif de sa strate dans l'annuaire de gauche
    uuid: str
    text: str
    answers: frozenset[str]  # uuid des bonnes réponses à droite (vide : pas de correspondante)
    certain: bool
    texts: dict[str, str]  # texte de chaque candidate à droite, par uuid


def plain(value: str) -> str:
    """Minuscules sans accents ni espaces superflues."""
    decomposed = unicodedata.normalize("NFD", value.strip().lower())
    return " ".join("".join(c for c in decomposed if not unicodedata.combining(c)).split())


def parse_gold(rows: list[dict]) -> tuple[list[GoldEntry], list[dict]]:
    """Entrées étiquetées du gold et lignes `gauche` des entrées exclues.
    Effectif d'une strate = poids × entrées tirées dans la strate (exclues comprises)."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        groups[row["n"]].append(row)
    parsed, excluded = [], []
    for n, group in groups.items():
        lefts = [row for row in group if row["role"] == "gauche"]
        if len(lefts) != 1:
            raise CommandError(f"entrée n {n} : {len(lefts)} lignes « gauche » (une attendue).")
        left = lefts[0]
        choices = {row["role"] + " " + row["uuid"]: plain(row["choix"]) for row in group if row["choix"].strip()}
        unknown = sorted({c for c in choices.values() if c not in (CHOICE_MATCH, CHOICE_NONE, CHOICE_EXCLUDED)})
        if unknown:
            raise CommandError(f"entrée n {n} : valeur de choix inconnue : {', '.join(unknown)}.")
        left_choice = plain(left["choix"])
        answers = frozenset(row["uuid"] for row in group if row["role"] != "gauche" and plain(row["choix"]) == CHOICE_MATCH)
        if left_choice == CHOICE_MATCH:
            raise CommandError(f"entrée n {n} : « x » sur la ligne gauche (à mettre sur la bonne candidate).")
        if any(plain(row["choix"]) in (CHOICE_NONE, CHOICE_EXCLUDED) for row in group if row["role"] != "gauche"):
            raise CommandError(f"entrée n {n} : « aucun » ou « exclue » hors de la ligne gauche.")
        if left_choice == CHOICE_NONE and answers:
            raise CommandError(f"entrée n {n} : « aucun » et « x » à la fois.")
        if not left_choice and not answers:
            raise CommandError(f"entrée n {n} : non étiquetée (ni « x », ni « aucun », ni « exclue »).")
        certainty = {plain(row["certitude"]) for row in group if row["certitude"].strip()}
        unknown = sorted(certainty - CERTAIN - UNCERTAIN)
        if unknown:
            raise CommandError(f"entrée n {n} : certitude inconnue : {', '.join(unknown)}.")
        if left_choice == CHOICE_EXCLUDED:
            excluded.append(left)
            continue
        parsed.append(
            GoldEntry(
                n=n,
                stratum=left["strate"],
                disagreement=left["origine"] == DISAGREEMENT_ORIGIN,
                population=float(left["poids"]),  # multiplié par les tirées ci-dessous
                uuid=left["uuid"],
                text=left["texte"],
                answers=answers,
                certain=not (certainty & UNCERTAIN),
                texts={row["uuid"]: row["texte"] for row in group if row["role"] != "gauche"},
            )
        )
    drawn = Counter(row["strate"] for row in excluded) + Counter(entry.stratum for entry in parsed)
    return [replace(e, population=e.population * drawn[e.stratum]) for e in parsed], excluded


def labelled_pairs(exclude: Pair | None = None, data_dir: Path = ALIGNMENT_DATA_DIR) -> list[Pair]:
    """Paires qui ont un gold ou un silver d'entrées, sauf `exclude`, triées par nom."""
    found = {Pair.of_file(path) for suffix in LABEL_SUFFIXES for path in data_dir.glob(f"*{suffix}")}
    return sorted((pair for pair in found if exclude is None or pair.name != exclude.name), key=lambda pair: pair.name)


def true_matches(pair: Pair, data_dir: Path = ALIGNMENT_DATA_DIR) -> list[tuple[str, str]]:
    """Vraies correspondances (uuid gauche, uuid droite) du gold et du silver
    de la paire, étiquettes incertaines comprises."""
    matches = []
    for suffix in LABEL_SUFFIXES:
        path = data_dir / f"{pair.name}{suffix}"
        if path.exists():
            entries, _ = parse_gold(read_csv(path)[1])
            matches += [(entry.uuid, answer) for entry in entries for answer in sorted(entry.answers)]
    return matches


@dataclass
class LabelledNames:
    """Vraies correspondances des autres paires étiquetées, en entrées."""

    pairs: list[tuple[Record, Record]]
    used: list[str]  # paires lues
    skipped: list[str]  # paires écartées (volumes absents), avec la raison
    unknown: int  # correspondances dont une entrée n'est plus dans les volumes


def labelled_names(exclude: Pair, data_dir: Path = ALIGNMENT_DATA_DIR) -> LabelledNames:
    """Entrées des vraies correspondances de toutes les paires étiquetées sauf
    `exclude` (leurs volumes doivent être dans le dossier des volumes de `exclude`)."""
    result = LabelledNames([], [], [], 0)
    for pair in labelled_pairs(exclude, data_dir):
        left_dir, right_dir = exclude.root / pair.left, exclude.root / pair.right
        missing = [str(path) for path in (left_dir, right_dir) if not path.is_dir()]
        if missing:
            result.skipped.append(f"{pair.name} (volume absent : {', '.join(missing)})")
            continue
        try:
            records = {r.uuid: r for directory in (left_dir, right_dir) for r in load_volume(directory)}
        except (OSError, csv.Error) as error:
            raise CommandError(f"lecture des annuaires de {pair.name} : {error}") from error
        for left, right in true_matches(pair, data_dir):
            if left in records and right in records:
                result.pairs.append((records[left], records[right]))
            else:
                result.unknown += 1
        result.used.append(pair.name)
    return result
