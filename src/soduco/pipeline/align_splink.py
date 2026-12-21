"""Étape 7 (prototype) · appariement probabiliste de deux annuaires complets,
modèle de Fellegi-Sunter estimé par Splink (méthode :
`soduco/alignment/fellegi_sunter.py`, `docs/alignement_probabiliste.md`).

    uv run soduco align splink annuaires/1807_AD75-PER292 annuaires/1808_AD75-PER292 --apply

Sortie : `annuaires/alignments/<gauche>__<droite>.splink.csv`, au format de
`soduco align nw`. Ni l'ordre des entrées ni la correspondance des rubriques
établie pour nw (ni son patch) ne sont utilisés : la proximité des rubriques
est apprise sur les liens d'une première passe. Aucun réglage propre à une
paire d'éditions : le poids de l'adresse et de la rubrique et la part des entrées
qui ont une correspondante sont estimés sur la paire, sans étiquettes ; le
poids du nom est appris sur les golds et silvers d'entrées des **autres**
paires (`data/alignment/*-entrees.csv`), dont les volumes doivent être
présents ; ceux de la paire alignée ne servent jamais. Une passe finale rattrape
les entrées restées sans lien de même nom, seules de ce nom dans des rubriques
qui se correspondent (déménagés ; source `splink-rattrapage`, `--no-rescue-unlinked`
pour s'en passer). Si la sortie de `soduco align nw` existe, la console affiche
l'accord des deux méthodes.
"""

import argparse
import math
from pathlib import Path

from rich.table import Table

from soduco.alignment.fellegi_sunter import NAME_LEVELS, RESCUE_RISK, Params, Result, link, name_m
from soduco.alignment.labels import labelled_names
from soduco.alignment.pair import pair_of_dirs, print_matched, print_scores
from soduco.alignment.records import Link, load_volume, read_links, write_links
from soduco.alignment.review import COMPETITION_REVIEW, REASON_COMPETITION
from soduco.command import CommandError, Writes, add_apply_argument, console, fine_tuning
from soduco.paths import NW_SUFFIX, SPLINK_SUFFIX, Pair

DESCRIPTION = (
    "Met en correspondance (un-à-un) les ENTRY de deux annuaires complets par un modèle de Fellegi-Sunter "
    "(nom, rubrique et activité, adresse ; Splink), le poids du nom étant appris sur les golds et silvers des autres paires ; "
    "sans l'ordre des entrées."
)
SCORE_BOUNDS = (0.5, 0.75, 0.9, 0.95, 0.99)


def add_arguments(parser: argparse.ArgumentParser) -> None:
    defaults = Params()
    parser.add_argument("left", type=Path, help="Dossier de l'annuaire de gauche (ex. annuaires/1807_AD75-PER292).")
    parser.add_argument("right", type=Path, help="Dossier de l'annuaire de droite (ex. annuaires/1808_AD75-PER292).")
    fine = fine_tuning(parser)
    fine.add_argument(
        "--threshold", type=float, default=defaults.threshold, help=f"Probabilité minimale d'un lien (défaut : {defaults.threshold})."
    )
    fine.add_argument(
        "--no-affinity",
        action="store_true",
        help="Une seule passe : rubriques comparées par leurs titres seulement, sans leur proximité apprise sur une 1re passe.",
    )
    fine.add_argument(
        "--no-rescue-unlinked",
        action="store_true",
        help=(
            "Sans le rattrapage des entrées restées sans lien : passe finale qui lie deux entrées libres de même nom, "
            "dans la même rubrique (ou une rubrique liée), seules candidates l'une de l'autre, "
            "quand le nom est assez rare pour exclure une coïncidence (déménagés)."
        ),
    )
    add_apply_argument(parser)


def learn_name_m(pair: Pair) -> dict[str, float]:
    """m du nom, appris sur les vraies correspondances des autres paires étiquetées ; affiché."""
    labelled = labelled_names(pair)
    for skipped in labelled.skipped:
        console.print(f"[yellow]Étiquettes non lues[/yellow] : {skipped}")
    try:
        m, counts = name_m(labelled.pairs)
    except ValueError as error:
        raise CommandError(
            f"poids du nom : {error} (golds et silvers d'entrées d'autres paires que {pair.name} lus : "
            f"{', '.join(labelled.used) or 'aucun'})"
        ) from error
    unknown = f" ; {labelled.unknown} absentes des volumes, ignorées" if labelled.unknown else ""
    console.print(f"Poids du nom appris sur {sum(counts.values())} vraies correspondances de {', '.join(labelled.used)}{unknown}.")
    table = Table(title="m du nom (part des vraies correspondances par niveau)", show_header=True)
    for level in NAME_LEVELS:
        table.add_column(level, justify="right")
    table.add_row(*(f"{m[level]:.3f} ({counts[level]})" for level in NAME_LEVELS))
    console.print(table)
    return m


def print_model(result: Result) -> None:
    """Poids (log₂ m/u) de chaque niveau de chaque champ."""
    model = result.linker.misc.save_model_to_json()
    table = Table(title="Poids appris (log₂ m/u) par champ et niveau d'accord", show_header=True)
    for column in ("champ", "niveau", "m", "u", "poids"):
        table.add_column(column, justify="left" if column in ("champ", "niveau") else "right")
    for comparison in model["comparisons"]:
        for level in comparison["comparison_levels"]:
            if level.get("is_null_level"):
                continue
            m, u = level.get("m_probability"), level.get("u_probability")
            weight = f"{math.log2(m / u):+.1f}" if m and u else "—"
            table.add_row(comparison["output_column_name"], level["label_for_charts"], f"{m or 0:.3f}", f"{u or 0:.5f}", weight)
    console.print(table)


def print_nw_comparison(path: Path, links: list[Link]) -> None:
    theirs = {(link.left_uuid, link.right_uuid) for link in read_links(path)}
    ours = {(link.left_uuid, link.right_uuid) for link in links}
    their_left, our_left = {left for left, _ in theirs}, {left for left, _ in ours}
    console.print(
        f"\nComparaison avec [yellow]{path}[/yellow] : {len(ours & theirs)} paire(s) communes ; "
        f"{len(ours - theirs)} seulement ici (dont {sum(left not in their_left for left, _ in ours - theirs)} entrées libres chez nw) ; "
        f"{len(theirs - ours)} seulement chez nw (dont {sum(left not in our_left for left, _ in theirs - ours)} entrées libres ici)."
    )


def run(args: argparse.Namespace) -> None:
    pair = pair_of_dirs(args.left, args.right)
    output_path = pair.output(SPLINK_SUFFIX)
    writes = Writes(args.apply)
    left_records, right_records = load_volume(args.left), load_volume(args.right)
    m_name = learn_name_m(pair)
    console.print("Estimation du modèle et appariement…")
    params = Params(threshold=args.threshold, affinity=not args.no_affinity, rescue=not args.no_rescue_unlinked)
    result = link(left_records, right_records, m_name, params)
    left, right = {r.uuid: r for r in left_records}, {r.uuid: r for r in right_records}
    writes.add(output_path, lambda: write_links(output_path, result.links, left, right))

    console.print(f"Part estimée des entrées de la plus petite édition qui ont une correspondante : {result.match_share:.3f}")
    if result.first_links:
        console.print(f"1re passe : {result.first_links} liens, d'où la proximité des rubriques de la 2e passe.")
    if params.rescue:
        console.print(f"Rattrapage : {result.rescued} liens entre entrées restées sans lien (risque de coïncidence ≤ {RESCUE_RISK}).")
    competing = sum(link.competition is not None and link.competition < COMPETITION_REVIEW for link in result.links)
    console.print(
        f"À vérifier : {competing} lien(s) dont une autre candidate est presque aussi probable, dont ceux des "
        f"{result.ties} entrée(s) de gauche à candidates ex æquo (motif « {REASON_COMPETITION} » de la relecture)."
    )
    print_matched(pair.left, pair.right, len(left_records), len(right_records), len(result.links))
    print_scores(result.links, SCORE_BOUNDS)
    print_model(result)
    nw_path = pair.output(NW_SUFFIX)
    if nw_path.exists():
        print_nw_comparison(nw_path, result.links)
    writes.finish(console)
