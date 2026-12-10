"""Tire un ensemble d'entrées de gauche à valider à la main, stratifié par
l'accord des méthodes d'alignement, pour affiner l'évaluation de
`numrev audit entries` au-delà du gold d'entrées.

    uv run numrev gold silver annuaires/1807_AD75-PER292 annuaires/1808_AD75-PER292 --apply

Pour chaque entrée de gauche rangée sous une rubrique, on regarde la réponse
de chaque méthode dont la sortie existe (`nw` et `splink` requises, `dedupe`
si présente) et on la range dans une strate :

| strate           | quoi                                                                 |
|------------------|----------------------------------------------------------------------|
| rattrapage       | lien du rattrapage de `splink` (`splink-rattrapage`)                 |
| accord           | toutes les méthodes donnent le même lien                             |
| accord-aucun     | aucune méthode ne donne de lien                                      |
| sans-<méthode>   | les autres méthodes s'accordent, celle-ci ne donne pas de lien       |
| majorite         | au moins deux méthodes s'accordent, une autre donne un autre lien    |
| <méthode>-seul   | une seule méthode donne un lien                                      |
| desaccord        | liens différents, sans majorité                                      |

Les entrées déjà dans le gold d'entrées de la paire sont écartées. Taille
totale `--size` (150) répartie selon Neyman : proportionnelle à
l'effectif × √(p(1 − p)), avec p le taux d'erreur supposé a priori
(`PRIOR_ERROR`), au moins `MIN_PER_STRATUM` par strate (`STRATUM_MIN` :
davantage pour le rattrapage, passe récente à valider de plus près). On tire donc
davantage là où les méthodes divergent.

**Réponse proposée.** La réponse majoritaire (lien commun, ou « aucun »)
est indiquée mais **jamais pré-remplie** : la candidate proposée vient en
premier (`role` = propose, `source` = méthodes qui la donnent), ou la ligne
`gauche` porte `proposé : aucun` dans `source`. On met soi-même `x` sur la
bonne ligne ou `aucun` sur la ligne `gauche`, comme pour le gold : sans
quoi l'évaluation mesurerait l'accord avec la machine, pas la justesse. Suivent
les liens des autres méthodes, puis les entrées semblables du segment et les
noms proches (comme `numrev gold entries`).

Même format que le gold d'entrées (`origine` = silver) : `numrev audit
entries data/alignment/<gauche>__<droite>.silver-entrees.csv` en tire ses
propres estimations, indépendantes de celles du gold.

Sortie : `data/alignment/<gauche>__<droite>.silver-entrees.csv` (versionnée).
Simulation par défaut, `--apply` écrit ; un fichier existant n'est jamais
écrasé sans `--force`.
"""

import argparse
import math
import random
from collections import Counter
from pathlib import Path

from rich.table import Table

from numrev.alignment.pair import load_pair, pair_of_dirs
from numrev.alignment.records import SOURCE_SPLINK_RESCUE, Link, read_links
from numrev.command import CommandError, Writes, add_apply_argument, add_force_argument, console, fine_tuning, require_file
from numrev.curation import read_csv, write_csv
from numrev.devtools.entries_gold import FIELDS, Candidates, link_source, segments, views
from numrev.paths import DEDUPE_SUFFIX, NW_SUFFIX, SPLINK_SUFFIX

DESCRIPTION = (
    "Tire un ensemble d'entrées de gauche à valider à la main, stratifié par l'accord des méthodes d'alignement "
    "(nw, splink, dedupe), avec la réponse majoritaire proposée, pour affiner leur évaluation."
)
REQUIRED = {"nw": NW_SUFFIX, "splink": SPLINK_SUFFIX}
OPTIONAL = {"dedupe": DEDUPE_SUFFIX}
ORIGIN = "silver"
RESCUE, AGREEMENT, NONE, MAJORITY, DISAGREEMENT = "rattrapage", "accord", "accord-aucun", "majorite", "desaccord"
# Taux d'erreur supposés a priori, pour répartir le tirage (pas une mesure) :
# faible quand toutes les méthodes s'accordent sur un lien, inconnu ailleurs.
PRIOR_ERROR = {AGREEMENT: 0.02, NONE: 0.3}
DEFAULT_ERROR = 0.5
MIN_PER_STRATUM = 8
STRATUM_MIN = {RESCUE: 20}  # passe récente, à valider de plus près


def agreement_stratum(answers: dict[str, str | None], rescued: bool = False) -> str:
    """Strate d'une entrée d'après la réponse (uuid à droite ou None) de chaque méthode."""
    if rescued:
        return RESCUE
    linked = {method: target for method, target in answers.items() if target}
    if not linked:
        return NONE
    top, count = Counter(linked.values()).most_common(1)[0]
    if count == len(answers):
        return AGREEMENT
    if len(linked) == 1:
        return f"{next(iter(linked))}-seul"
    if count >= 2 and count == len(linked):
        missing = sorted(method for method in answers if method not in linked)
        return "sans-" + "-".join(missing)
    if count >= 2:
        return MAJORITY
    return DISAGREEMENT


def proposal(answers: dict[str, str | None]) -> tuple[str | None, list[str]]:
    """Réponse proposée (uuid, ou None pour « aucun ») et les méthodes qui la
    donnent ; (None, []) s'il n'y a pas de majorité."""
    linked = {method: target for method, target in answers.items() if target}
    if not linked:
        return None, sorted(answers)
    top, count = Counter(linked.values()).most_common(1)[0]
    if count >= 2 or len(linked) == 1:
        return top, sorted(method for method, target in linked.items() if target == top)
    return None, []


def allocate(population: dict[str, int], size: int) -> dict[str, int]:
    """Tailles par strate (Neyman, plancher `MIN_PER_STRATUM` ou `STRATUM_MIN`, plafond l'effectif)."""
    weight = {s: n * math.sqrt(PRIOR_ERROR.get(s, DEFAULT_ERROR) * (1 - PRIOR_ERROR.get(s, DEFAULT_ERROR))) for s, n in population.items()}
    total = sum(weight.values())
    return {s: min(n, max(STRATUM_MIN.get(s, MIN_PER_STRATUM), round(size * weight[s] / total))) for s, n in population.items()}


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("left", type=Path, help="Dossier de l'annuaire de gauche.")
    parser.add_argument("right", type=Path, help="Dossier de l'annuaire de droite.")
    add_force_argument(parser, "Écraser un ensemble existant (et ses étiquettes).")
    fine = fine_tuning(parser)
    fine.add_argument("--size", type=int, default=150, help="Nombre d'entrées à tirer, environ (défaut : 150).")
    fine.add_argument("--seed", type=int, default=1806, help="Graine du tirage (défaut : 1806).")
    add_apply_argument(parser)


def run(args: argparse.Namespace) -> None:
    pair = pair_of_dirs(args.left, args.right)
    output = pair.silver_entries
    if output.exists() and not args.force:
        raise CommandError(f"{output} existe déjà (étiquettes ?) ; --force pour l'écraser.")
    writes = Writes(args.apply)
    loaded = load_pair(pair, refuse=False)
    left = loaded.left
    paths = {name: require_file(pair.output(suffix)) for name, suffix in REQUIRED.items()}
    paths |= {name: pair.output(suffix) for name, suffix in OPTIONAL.items() if pair.output(suffix).exists()}
    links: dict[str, dict[str, Link]] = {
        name: {link.left_uuid: link for link in read_links(path) if link.left_uuid in left} for name, path in paths.items()
    }
    in_gold = {row["uuid"] for row in read_csv(pair.gold_entries)[1] if row["role"] == "gauche"} if pair.gold_entries.exists() else set()

    answers_of, stratum_of = {}, {}
    for record in loaded.left_records:
        if not record.section or record.uuid in in_gold:
            continue
        answers = {name: (got[record.uuid].right_uuid if record.uuid in got else None) for name, got in links.items()}
        rescued = record.uuid in links["splink"] and links["splink"][record.uuid].source == SOURCE_SPLINK_RESCUE
        answers_of[record.uuid] = answers
        stratum_of[record.uuid] = agreement_stratum(answers, rescued)

    population = {s: sorted(u for u, t in stratum_of.items() if t == s) for s in sorted(set(stratum_of.values()))}
    sizes = allocate({s: len(members) for s, members in population.items()}, args.size)
    rng = random.Random(args.seed)
    sample = [(s, uuid) for s, size in sizes.items() for uuid in rng.sample(population[s], size)]
    rng.shuffle(sample)  # l'annotateur ne voit pas les strates à la suite

    segment_of, _ = segments(loaded)
    left_views, right_views = views(args.left), views(args.right)
    candidates = Candidates(loaded, [left[uuid] for _, uuid in sample], segment_of, right_views)
    rows: list[dict] = []
    for n, (s, uuid) in enumerate(sample, start=1):
        record, answers = left[uuid], answers_of[uuid]
        base = {"n": n, "origine": ORIGIN, "strate": s, "poids": f"{len(population[s]) / sizes[s]:.1f}"}
        proposed, by = proposal(answers)
        note = "proposé : aucun (" + ", ".join(by) + ")" if proposed is None and by else ""
        rows.append(
            base
            | {
                "role": "gauche",
                "texte": record.markdown,
                "rubrique": record.section_title,
                "vue": left_views.get(uuid, ""),
                "source": note,
                "uuid": uuid,
            }
        )
        first = [("propose", proposed, "proposé : " + ", ".join(by))] if proposed else []
        first += [(name, links[name][uuid].right_uuid, link_source(links[name][uuid])) for name in links if uuid in links[name]]
        rows += [base | row for row in candidates.rows(record, first, [])]

    writes.add(output, lambda: write_csv(output, FIELDS, rows))
    table = Table(title=f"Entrées tirées par strate — {len(sample)} entrées, {len(rows)} lignes (méthodes : {', '.join(paths)})")
    for column in ("strate", "population", "tirées", "poids"):
        table.add_column(column, justify="left" if column == "strate" else "right")
    for s, size in sizes.items():
        table.add_row(s, str(len(population[s])), str(size), f"{len(population[s]) / size:.1f}")
    console.print(table)
    console.print(
        f"{len(in_gold)} entrées du gold écartées. À étiqueter comme le gold : x sur la bonne ligne (la candidate proposée vient "
        "en premier, rien n'est pré-rempli), ou « aucun » sur la ligne gauche ; certitude, note."
    )
    writes.finish(console)
