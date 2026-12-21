"""Paires à vérifier après l'alignement : motifs de relecture et niveau
d'incertitude (`soduco view alignment`, `soduco join`, `soduco audit alignment`).

L'alignement ne change pas : on montre au relecteur, avec un motif, les
décisions qu'il peut corriger (homonymes, père / fils, rues renommées : un
savoir que les données n'ont pas). Calculés avec la similarité de `soduco
align nw`, par segment (`review_output`) : rubriques appariées par leurs
titres et leur patch pour `nw` et `dedupe`, rubriques liées par leurs entrées
pour `splink` (`soduco/alignment/affinity.py`) :

- `déduite des voisines (p < 0,9)` : paire `nw-contexte` de probabilité a
  posteriori < `CONTEXT_REVIEW` ;
- `homonyme proche` : paire décidée sur sa similarité (`nw`, `nw-residuel`,
  `dedupe`) alors qu'une autre entrée du segment est à moins de `margin` ;
- `candidates concurrentes` : paire `splink` dont la probabilité, compte tenu
  des candidates concurrentes (`score_concurrence`), est < `COMPETITION_REVIEW` ;
  c'est toujours le cas de deux candidates ex æquo. Seul motif qui vaut aussi
  hors des segments ;
- `candidate non appariée` : deux entrées sans correspondance, chacune la
  plus proche de l'autre, de similarité entre les seuils de Needleman-Wunsch
  et de la passe résiduelle (sans maximum pour `splink`, qui n'a pas cette
  passe). Ce n'est pas un lien.

Les paires du patch (relues) n'ont pas de motif. Niveau d'incertitude
(ordinal, pas une probabilité) : `faible` sans motif, `moyenne` avec un
motif, `forte` pour une candidate, plusieurs motifs ou une paire déduite des
voisines de probabilité < `CONTEXT_DOUBT`. Rien n'est appris sur un volume.
"""

import math
from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from soduco.alignment.affinity import linked_segments
from soduco.alignment.nw import Params
from soduco.alignment.records import (
    SOURCE_CANDIDATE,
    SOURCE_DEDUPE,
    SOURCE_NW,
    SOURCE_NW_CONTEXT,
    SOURCE_NW_RESIDUAL,
    SOURCE_SPLINK,
    Link,
    Record,
    similarity_matrix,
)
from soduco.alignment.sections import SectionAlignment, segment_entries
from soduco.paths import SPLINK_SUFFIX

REASON_CONTEXT = "déduite des voisines (p < 0,9)"
REASON_HOMONYM = "homonyme proche"
REASON_CANDIDATE = "candidate non appariée"
REASON_COMPETITION = "candidates concurrentes"
REASONS = (REASON_CONTEXT, REASON_HOMONYM, REASON_COMPETITION, REASON_CANDIDATE)
SEPARATOR = " | "
CONTEXT_REVIEW = 0.9  # probabilité a posteriori sous laquelle une paire du pair-HMM est à vérifier (REASON_CONTEXT)
COMPETITION_REVIEW = 0.5  # probabilité, concurrentes comprises, sous laquelle une paire `splink` est à vérifier
CONTEXT_DOUBT = 0.7  # … et sous laquelle son incertitude est forte (niveau 2)
LEVEL_LABELS = {0: "faible", 1: "moyenne", 2: "forte"}  # niveau d'incertitude
DEFAULT_MARGIN = 0.05  # écart de similarité avec la concurrente (observé sur 1807/1808)
SIMILARITY_SOURCES = {SOURCE_NW, SOURCE_NW_RESIDUAL, SOURCE_DEDUPE}  # paires décidées sur leur similarité


@dataclass(frozen=True)
class Review:
    reasons: tuple[str, ...]
    level: int  # clé de LEVEL_LABELS : 0 faible, 1 moyenne, 2 forte


@dataclass
class ReviewResult:
    reviews: dict[tuple[str, str], Review]  # (uuid gauche, uuid droit) → motifs, pour les paires qui en ont
    candidates: list[Link]  # source SOURCE_CANDIDATE, score = similarité


def level(reasons: tuple[str, ...], link: Link) -> int:
    if not reasons:
        return 0
    doubtful_context = REASON_CONTEXT in reasons and link.score is not None and link.score < CONTEXT_DOUBT
    return 2 if REASON_CANDIDATE in reasons or len(reasons) > 1 or doubtful_context else 1


def keep_best(best: dict[str, tuple[float, str]], uuids: Iterable[tuple[str, str]], scores: Iterable[float]) -> None:
    """Meilleure partenaire de chaque entrée, tous segments confondus ; la première en cas d'égalité."""
    for (uuid, partner), score in zip(uuids, scores):
        if uuid not in best or score > best[uuid][0]:
            best[uuid] = (float(score), partner)


def review(
    links: list[Link],
    segments: list[tuple[list[Record], list[Record]]],
    params: Params = Params(),
    margin: float = DEFAULT_MARGIN,
    declared: set[str] = frozenset(),
) -> ReviewResult:
    """Motifs des liens `links` (après patch) et candidates non appariées :
    similarité (poids du SUBJ de `params`) dans [`params.threshold` ;
    `params.residual_threshold`[. Une entrée peut figurer dans plusieurs
    `segments` (`review_output`). `declared` : uuid déclarés sans
    correspondance par le patch, jamais proposés."""
    low, high = params.threshold, params.residual_threshold
    by_left = {link.left_uuid: link for link in links}
    busy_left = {link.left_uuid for link in links} | set(declared)
    busy_right = {link.right_uuid for link in links} | set(declared)
    reasons: dict[tuple[str, str], list[str]] = {}
    for link in links:
        if link.source == SOURCE_SPLINK and link.competition is not None and link.competition < COMPETITION_REVIEW:
            reasons[link.left_uuid, link.right_uuid] = [REASON_COMPETITION]
    best_right: dict[str, tuple[float, str]] = {}
    best_left: dict[str, tuple[float, str]] = {}
    for left_records, right_records in segments:
        if not left_records or not right_records:
            continue
        similarity = similarity_matrix(left_records, right_records, params.subj_weight)
        right_index = {record.uuid: j for j, record in enumerate(right_records)}

        # Liens dont les deux entrées sont dans le segment
        for i, record in enumerate(left_records):
            link = by_left.get(record.uuid)
            if link is None or link.right_uuid not in right_index:
                continue
            found = []
            if link.source == SOURCE_NW_CONTEXT and link.score is not None and link.score < CONTEXT_REVIEW:
                found.append(REASON_CONTEXT)
            if link.source in SIMILARITY_SOURCES:
                j = right_index[link.right_uuid]
                rival = max(np.delete(similarity[i], j).max(initial=0.0), np.delete(similarity[:, j], i).max(initial=0.0))
                if similarity[i, j] - rival < margin:
                    found.append(REASON_HOMONYM)
            if found:
                reasons[link.left_uuid, link.right_uuid] = found

        to_right, to_left = similarity.argmax(axis=1), similarity.argmax(axis=0)
        keep_best(best_right, ((a.uuid, right_records[j].uuid) for a, j in zip(left_records, to_right)), similarity.max(axis=1))
        keep_best(best_left, ((b.uuid, left_records[i].uuid) for b, i in zip(right_records, to_left)), similarity.max(axis=0))

    # Candidates non appariées : meilleures partenaires mutuelles, toutes deux libres
    candidates = []
    for uuid, (score, partner) in best_right.items():
        if best_left[partner][1] == uuid and low <= score < high and uuid not in busy_left and partner not in busy_right:
            candidates.append(Link(uuid, partner, score, SOURCE_CANDIDATE))
            reasons[uuid, partner] = [REASON_CANDIDATE]
    by_pair = {(link.left_uuid, link.right_uuid): link for link in links}
    every = {**by_pair, **{(link.left_uuid, link.right_uuid): link for link in candidates}}
    reviews = {key: Review(tuple(found), level(tuple(found), every[key])) for key, found in reasons.items()}
    return ReviewResult(reviews, candidates)


def review_output(
    path: Path,
    links: list[Link],
    left: dict[str, Record],
    right: dict[str, Record],
    sections: SectionAlignment,
    params: Params = Params(),
    margin: float = DEFAULT_MARGIN,
    declared: set[str] = frozenset(),
) -> ReviewResult:
    """`review` pour la sortie `path`, de liens `links` (patch appliqué). Pour
    `splink`, les segments viennent des rubriques liées par les entrées, et les
    candidates n'ont pas de similarité maximale : aucune passe résiduelle n'a
    apparié les plus semblables."""
    if path.name.endswith(SPLINK_SUFFIX):
        return review(links, linked_segments(links, left, right), replace(params, residual_threshold=math.inf), margin, declared)
    return review(links, segment_entries(sections), params, margin, declared)
