"""Tire un échantillon d'entrées de gauche à étiqueter à la main, pour mesurer
la précision et le rappel des alignements (`numrev align nw`, `numrev align
splink`) et les comparer.

    uv run numrev gold entries annuaires/<an XIII> annuaires/1807_AD75-PER292 --apply

On part des entrées de **gauche** (et non des paires proposées) : on demande
où est l'entrée dans l'autre édition, ce qui mesure aussi le rappel. Les deux
sorties d'alignement de la paire doivent exister (`<A>__<B>.nw.csv` et
`<A>__<B>.splink.csv`).

Strates, d'après la sortie de `nw` (disjointes, les homonymes d'abord) :

| strate        | tirées | quoi                                                       |
|---------------|--------|------------------------------------------------------------|
| homonyme      | 10     | lien dont le nom figure plus de deux fois dans le segment  |
| ancre         | 15     | lien Needleman-Wunsch (similarité ≥ 0,9)                   |
| contexte      | 20     | lien du pair-HMM, probabilité ≥ 0,8                        |
| contexte-bas  | 10     | lien du pair-HMM, probabilité < 0,8                        |
| residuel      | 10     | lien de la passe résiduelle (inversion)                    |
| seule         | 25     | sans lien, dans une rubrique appariée                      |
| hors-rubrique | 10     | sans lien, dans une rubrique sans correspondante           |
| desaccord     | 35     | entrée où `nw` et `splink` ne donnent pas la même réponse  |

`--scale` multiplie ces tailles (0,6 : 60 entrées).
`poids` = entrées de la strate / entrées tirées. `origine` : `strates` ou
`desaccord splink-nw` (la dernière strate, tirée parmi les entrées restantes,
sert à comparer les deux méthodes).

Une ligne par candidat, groupées par entrée (`n`) : l'entrée de gauche
(`role` = gauche), le lien de `nw` (`nw`), les 3 entrées les plus semblables
du segment (`segment`), les 2 noms les plus proches dans toute l'édition de
droite (`nom`), et le lien de `splink` s'il n'est pas déjà parmi eux
(`splink`). À compléter : `x` dans `choix` sur la bonne ligne, ou `aucun` sur
la ligne `gauche` ; `incertain` dans `certitude` s'il y a lieu ; une autre
entrée trouvée à la main : son texte dans `note`. Critère : « même entrée de
l'annuaire » (docs/guide_relecture_alignement.md). Plusieurs `x` : la
personne figure dans plusieurs rubriques de l'autre édition (un lien vers
l'une d'elles est juste). `exclue` sur la ligne `gauche` écarte une entrée
qui n'en est pas une (ligne mal classée). Évaluation : `numrev audit entries`.

Sortie : `data/alignment/<gauche>__<droite>.gold-entrees.csv` (versionnée).
Simulation par défaut, `--apply` écrit ; un fichier existant n'est jamais
écrasé sans `--force`, puisqu'il contient des étiquettes.
"""

import argparse
import random
from collections import Counter
from pathlib import Path

import numpy as np
from rapidfuzz.distance import JaroWinkler
from rapidfuzz.process import cdist
from rich.table import Table

from numrev.alignment.nw import Params
from numrev.alignment.pair import load_pair, pair_of_dirs
from numrev.alignment.records import SOURCE_NW, SOURCE_NW_CONTEXT, SOURCE_NW_RESIDUAL, Link, read_links, similarity_matrix
from numrev.alignment.sections import segment_entries
from numrev.command import CommandError, Writes, add_apply_argument, add_force_argument, console, fine_tuning, require_file
from numrev.curation import read_csv, write_csv
from numrev.paths import NER, NW_SUFFIX, SPLINK_SUFFIX, range_dirs, range_document

DESCRIPTION = (
    "Tire un échantillon stratifié d'entrées de gauche, avec leurs candidates à droite, à étiqueter à la main "
    "pour mesurer la précision et le rappel des alignements nw et splink."
)
STRATA = {
    "homonyme": 10,
    "ancre": 15,
    "contexte": 20,
    "contexte-bas": 10,
    "residuel": 10,
    "seule": 25,
    "hors-rubrique": 10,
}
DISAGREEMENT = "desaccord"
LOW_POSTERIOR = 0.8
SEGMENT_CANDIDATES, NAME_CANDIDATES = 3, 2
FIELDS = [
    "n",
    "origine",
    "strate",
    "poids",
    "role",
    "texte",
    "rubrique",
    "vue",
    "similarite",
    "source",
    "uuid",
    "choix",
    "certitude",
    "note",
]


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("left", type=Path, help="Dossier de l'annuaire de gauche.")
    parser.add_argument("right", type=Path, help="Dossier de l'annuaire de droite.")
    add_force_argument(parser, "Écraser un gold existant (et ses étiquettes).")
    fine = fine_tuning(parser)
    fine.add_argument("--disagreements", type=int, default=35, help="Entrées tirées parmi les désaccords nw / splink (défaut : 35).")
    fine.add_argument(
        "--scale", type=float, default=1.0, help="Facteur appliqué aux tailles des strates (0,6 : 60 entrées au lieu de 100 ; défaut : 1)."
    )
    fine.add_argument("--seed", type=int, default=1805, help="Graine du tirage (défaut : 1805).")
    add_apply_argument(parser)


def views(volume_dir: Path) -> dict[str, str]:
    """Vue PDF (à partir de 1) de chaque entrée d'un annuaire."""
    return {
        row["uuid"]: row.get("page_index", "").split(",")[0]
        for range_dir in range_dirs(volume_dir)
        for row in read_csv(range_document(range_dir, NER))[1]
    }


def stratum(link: Link | None, homonym: bool) -> str:
    if link is None:
        return "seule"
    if homonym:
        return "homonyme"
    if link.source == SOURCE_NW_CONTEXT:
        return "contexte" if (link.score or 0) >= LOW_POSTERIOR else "contexte-bas"
    return {SOURCE_NW: "ancre", SOURCE_NW_RESIDUAL: "residuel"}.get(link.source, "ancre")


def run(args: argparse.Namespace) -> None:
    pair = pair_of_dirs(args.left, args.right)
    output = pair.gold_entries
    if output.exists() and not args.force:
        raise CommandError(f"{output} existe déjà (étiquettes ?) ; --force pour l'écraser.")
    writes = Writes(args.apply)
    loaded = load_pair(pair, refuse=False)
    left, right = loaded.left, loaded.right
    nw = {link.left_uuid: link for link in read_links(require_file(pair.output(NW_SUFFIX))) if link.left_uuid in left}
    splink = {link.left_uuid: link for link in read_links(require_file(pair.output(SPLINK_SUFFIX))) if link.left_uuid in left}

    # Segment, similarités et strate de chaque entrée de gauche (comme `numrev align nw`).
    segment_of, stratum_of = {}, {}
    for segment_left, segment_right in segment_entries(loaded.sections):
        similarity = similarity_matrix(segment_left, segment_right, Params().subj_weight)
        names = Counter(r.subj.lower() for r in segment_left) + Counter(r.subj.lower() for r in segment_right)
        for i, record in enumerate(segment_left):
            segment_of[record.uuid] = (segment_right, similarity[i])
            stratum_of[record.uuid] = stratum(nw.get(record.uuid), bool(record.subj) and names[record.subj.lower()] > 2)
    for section in loaded.sections.unmatched_left:
        for record in section.records:
            stratum_of[record.uuid] = "hors-rubrique"

    rng = random.Random(args.seed)
    population = {name: sorted(uuid for uuid, s in stratum_of.items() if s == name) for name in STRATA}
    sizes = {name: min(max(1, round(size * args.scale)), len(population[name])) for name, size in STRATA.items()}
    sample = [(name, uuid) for name, size in sizes.items() for uuid in rng.sample(population[name], size)]
    rng.shuffle(sample)  # l'annotateur ne voit pas les strates à la suite
    drawn = {uuid for _, uuid in sample}
    population[DISAGREEMENT] = sorted(
        uuid
        for uuid in left
        if uuid not in drawn and (nw[uuid].right_uuid if uuid in nw else None) != (splink[uuid].right_uuid if uuid in splink else None)
    )
    sizes[DISAGREEMENT] = min(args.disagreements, len(population[DISAGREEMENT]))
    disputed = rng.sample(population[DISAGREEMENT], sizes[DISAGREEMENT])
    sample += [(DISAGREEMENT, uuid) for uuid in disputed]

    right_records = loaded.right_records
    sampled = [left[uuid] for _, uuid in sample]
    name_similarity = cdist(
        [r.subj.lower() for r in sampled], [r.subj.lower() for r in right_records], scorer=JaroWinkler.normalized_similarity, workers=-1
    )
    left_views, right_views = views(args.left), views(args.right)

    rows: list[dict] = []
    for n, ((name, uuid), names) in enumerate(zip(sample, name_similarity), start=1):
        record = left[uuid]
        base = {
            "n": n,
            "origine": "desaccord splink-nw" if name == DISAGREEMENT else "strates",
            "strate": name,
            "poids": f"{len(population[name]) / sizes[name]:.1f}",
        }
        rows.append(
            base
            | {"role": "gauche", "texte": record.markdown, "rubrique": record.section_title, "vue": left_views.get(uuid, ""), "uuid": uuid}
        )
        listed: dict[str, int] = Counter()
        seen: set[str] = set()
        segment = segment_of.get(uuid)
        column = {r.uuid: j for j, r in enumerate(segment[0])} if segment else {}

        def candidate(role: str, other: str, source: str = "") -> None:
            if other in seen or other not in right:
                return
            seen.add(other)
            listed[role] += 1
            similarity = f"{segment[1][column[other]]:.3f}" if other in column else ""
            target = right[other]
            rows.append(
                base
                | {
                    "role": role,
                    "texte": target.markdown,
                    "rubrique": target.section_title,
                    "vue": right_views.get(other, ""),
                    "similarite": similarity,
                    "source": source,
                    "uuid": other,
                }
            )

        if uuid in nw:
            link = nw[uuid]
            candidate("nw", link.right_uuid, f"{link.source} {link.score:.3f}" if link.score is not None else link.source)
        if segment:
            for j in np.argsort(-segment[1]):
                if listed["segment"] >= SEGMENT_CANDIDATES:
                    break
                candidate("segment", segment[0][j].uuid)
        if record.subj:
            for j in np.argsort(-names):
                if listed["nom"] >= NAME_CANDIDATES:
                    break
                candidate("nom", right_records[j].uuid, f"nom {names[j]:.3f}")
        if uuid in splink:
            candidate("splink", splink[uuid].right_uuid, f"splink {splink[uuid].score:.3f}")

    writes.add(output, lambda: write_csv(output, FIELDS, rows))
    table = Table(title=f"Entrées tirées par strate — {len(sample)} entrées, {len(rows)} lignes")
    for column_name in ("strate", "population", "tirées", "poids"):
        table.add_column(column_name, justify="left" if column_name == "strate" else "right")
    for name, size in sizes.items():
        table.add_row(name, str(len(population[name])), str(size), f"{len(population[name]) / size:.1f}" if size else "")
    console.print(table)
    console.print("À étiqueter : colonne choix (x sur la bonne ligne, ou « aucun » sur la ligne gauche), certitude, note.")
    writes.finish(console)
