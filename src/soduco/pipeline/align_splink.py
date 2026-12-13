"""Étape 7 (prototype) · appariement probabiliste de deux annuaires complets,
modèle de Fellegi-Sunter estimé sans étiquettes par Splink (méthode :
`soduco/alignment/fellegi_sunter.py`).

    uv run soduco align splink annuaires/1807_AD75-PER292 annuaires/1808_AD75-PER292 --apply

Sortie : `annuaires/alignments/<gauche>__<droite>.splink.csv`, au format de
`soduco align nw`. Ni l'ordre des entrées ni la correspondance des rubriques
établie pour nw (ni son patch) ne sont utilisés : la proximité des rubriques
est apprise sur les liens d'une première passe. Aucun réglage propre à une
paire d'éditions (le poids du numéro, par exemple, est appris). Une passe finale rattrape
les entrées restées sans lien de même nom, seules de ce nom dans des rubriques
qui se correspondent (déménagés ; source `splink-rattrapage`, `--no-rescue-unlinked`
pour s'en passer). Si la sortie de `soduco align nw` existe, la console affiche
l'accord des deux méthodes.
"""

import argparse
import math
from pathlib import Path

from rich.table import Table

from soduco.alignment.fellegi_sunter import RESCUE_RISK, Params, Result, link
from soduco.alignment.pair import pair_of_dirs, print_matched, print_scores
from soduco.alignment.records import Link, load_volume, read_links, write_links
from soduco.command import Writes, add_apply_argument, console, fine_tuning
from soduco.paths import NW_SUFFIX, SPLINK_SUFFIX

DESCRIPTION = (
    "Met en correspondance (un-à-un) les ENTRY de deux annuaires complets par un modèle de Fellegi-Sunter "
    "(nom, rubrique, description, adresse), estimé sans étiquettes (Splink) ; sans l'ordre des entrées."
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
        "--match-share",
        type=float,
        default=defaults.match_share,
        help=f"Part attendue des entrées de la plus petite édition qui ont un correspondant (a priori ; défaut : {defaults.match_share}).",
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
    console.print("Estimation du modèle et appariement…")
    params = Params(
        threshold=args.threshold, match_share=args.match_share, affinity=not args.no_affinity, rescue=not args.no_rescue_unlinked
    )
    result = link(left_records, right_records, params)
    left, right = {r.uuid: r for r in left_records}, {r.uuid: r for r in right_records}
    writes.add(output_path, lambda: write_links(output_path, result.links, left, right))

    if result.first_links:
        console.print(f"1re passe : {result.first_links} liens, d'où la proximité des rubriques de la 2e passe.")
    if params.rescue:
        console.print(f"Rattrapage : {result.rescued} liens entre entrées restées sans lien (risque de coïncidence ≤ {RESCUE_RISK}).")
    print_matched(pair.left, pair.right, len(left_records), len(right_records), len(result.links))
    print_scores(result.links, SCORE_BOUNDS)
    print_model(result)
    nw_path = pair.output(NW_SUFFIX)
    if nw_path.exists():
        print_nw_comparison(nw_path, result.links)
    writes.finish(console)
