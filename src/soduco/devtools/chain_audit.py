"""Contrôle, sans étiquettes, de la cohérence des alignements de trois éditions
A, B et C : le lien A → C trouvé directement est-il celui qu'on obtient en
passant par B ?

    uv run soduco audit chain annuaires/<A> annuaires/<B> annuaires/<C>

Il faut les trois sorties de la même méthode (`--method`, `splink` par
défaut) : A–B, B–C et A–C. Chaque entrée de A qui a un lien vers C, direct ou
par B, est rangée dans un cas :

- **confirmée** : les deux chemins mènent à la même entrée de C ;
- **contredite** : ils mènent à deux entrées différentes. Si une personne n'a
  qu'une entrée par édition, l'un des trois liens au moins est faux ; une
  personne inscrite dans plusieurs rubriques donne aussi ce cas, sans erreur ;
- **par B seulement** : pas de lien direct ;
- **directe seulement** : l'entrée n'a pas de lien vers B, ou son entrée de B
  n'en a pas vers C (absente de B, ou lien manqué).

Ce n'est pas une mesure de la précision : trois liens peuvent être faux et
cohérents, puisque la même méthode se trompe de la même façon. Le taux de
contradiction compare des méthodes et désigne des liens à relire.

Rapport : `reports/alignment/<A>__<B>__<C>.<méthode>.chaine.md`.
"""

import argparse
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

from soduco.alignment.pair import pair_of_dirs
from soduco.alignment.records import Record, load_volume, read_links
from soduco.command import CommandError, console, fine_tuning
from soduco.paths import DEDUPE_SUFFIX, NW_SUFFIX, REPORTS_DIR, SPLINK_SUFFIX
from soduco.reporting import md_code, md_table

DESCRIPTION = (
    "Compare, pour trois éditions A, B et C, les liens directs de A à C à ceux obtenus en passant par B, "
    "et liste les liens qui se contredisent (à relire). Sans étiquettes."
)
REPORT_DIR = REPORTS_DIR / "alignment"
METHODS = {"splink": SPLINK_SUFFIX, "nw": NW_SUFFIX, "dedupe": DEDUPE_SUFFIX}
CONFIRMED, CONTRADICTED, THROUGH_ONLY, DIRECT_ONLY = "confirmée", "contredite", "par B seulement", "directe seulement"
CASES = (CONFIRMED, CONTRADICTED, THROUGH_ONLY, DIRECT_ONLY)


def chain_cases(first: Mapping[str, str], second: Mapping[str, str], direct: Mapping[str, str]) -> dict[str, str]:
    """Cas de chaque entrée de A qui a un lien vers C. Liens uuid → uuid : `first` A → B, `second` B → C, `direct` A → C."""
    cases = {}
    for entry in {**first, **direct}:
        through, straight = second.get(first.get(entry, "")), direct.get(entry)
        if through and straight:
            cases[entry] = CONFIRMED if through == straight else CONTRADICTED
        elif through or straight:
            cases[entry] = THROUGH_ONLY if through else DIRECT_ONLY
    return cases


def add_arguments(parser: argparse.ArgumentParser) -> None:
    for name, label in (("first", "première"), ("middle", "deuxième"), ("last", "troisième")):
        parser.add_argument(name, type=Path, help=f"Dossier de la {label} édition.")
    parser.add_argument("--method", choices=METHODS, default="splink", help="Méthode d'alignement contrôlée (défaut : splink).")
    parser.add_argument("-o", "--output", type=Path, default=None, help=f"Rapport (défaut : dans {REPORT_DIR}).")
    fine = fine_tuning(parser)
    fine.add_argument("--examples", type=int, default=100, help="Contradictions listées dans le rapport (défaut : 100).")


def load_links(left_dir: Path, right_dir: Path, method: str) -> dict[str, str]:
    path = pair_of_dirs(left_dir, right_dir).output(METHODS[method])
    if not path.exists():
        raise CommandError(f"{path} introuvable : uv run soduco align {method} {left_dir} {right_dir} --apply")
    return {link.left_uuid: link.right_uuid for link in read_links(path)}


def contradiction_table(entries: list[str], links: tuple[dict[str, str], ...], volumes: tuple[dict[str, Record], ...]) -> str:
    first, second, direct = links
    left, middle, right = volumes

    def text(volume: dict[str, Record], uuid: str) -> str:
        return md_code(volume[uuid].text, 70) if uuid in volume else "(entrée disparue)"

    rows = [[text(left, e), text(middle, first[e]), text(right, second[first[e]]), text(right, direct[e])] for e in entries]
    return md_table(["A", "B", "C, par B", "C, direct"], rows, align="llll")


def run(args: argparse.Namespace) -> None:
    folders = (args.first, args.middle, args.last)
    first = load_links(args.first, args.middle, args.method)
    second = load_links(args.middle, args.last, args.method)
    direct = load_links(args.first, args.last, args.method)
    volumes = tuple({record.uuid: record for record in load_volume(folder)} for folder in folders)
    cases = chain_cases(first, second, direct)
    counts = Counter(cases.values())
    both = counts[CONFIRMED] + counts[CONTRADICTED]
    share = f"{counts[CONTRADICTED] / both:.1%}" if both else "–"
    order = {uuid: record.order for uuid, record in volumes[0].items()}
    contradicted = sorted((e for e, case in cases.items() if case == CONTRADICTED), key=lambda e: order.get(e, -1))

    names = [folder.name for folder in folders]
    report = [
        f"# Cohérence de trois éditions — {' → '.join(names)}",
        "",
        f"Méthode : {args.method}. A : {names[0]} ({len(volumes[0])} entrées) ; B : {names[1]} ({len(volumes[1])}) ; "
        f"C : {names[2]} ({len(volumes[2])}). Liens A–B : {len(first)} ; B–C : {len(second)} ; A–C directs : {len(direct)}.",
        "",
        md_table(["entrées de A liées à C", "nombre"], [[case, counts[case]] for case in CASES]),
        "",
        f"Part contredite, quand les deux chemins existent : **{share}** ({counts[CONTRADICTED]} sur {both}).",
        "",
        "Une contradiction signale un lien faux parmi trois, ou une personne inscrite dans plusieurs rubriques. "
        "La cohérence ne prouve pas la justesse : la même méthode peut se tromper trois fois de la même façon.",
        "",
        f"## Contradictions ({min(len(contradicted), args.examples)} sur {len(contradicted)})",
        "",
        contradiction_table(contradicted[: args.examples], (first, second, direct), volumes) if contradicted else "Aucune.",
        "",
    ]
    output = args.output or REPORT_DIR / f"{'__'.join(names)}.{args.method}.chaine.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(report), encoding="utf-8")
    console.print(", ".join(f"{counts[case]} {case}" for case in CASES) + f" ; part contredite : {share}")
    console.print(f"[bold green]✅ Rapport :[/bold green] [yellow]{output}[/yellow]")
