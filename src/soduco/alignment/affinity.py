"""Rubriques liées par leurs entrées : la règle de `soduco align splink`
(`soduco/alignment/fellegi_sunter.py`), reprise à la lecture de sa sortie
pour chercher les candidates non appariées (`soduco join`, viewer).

Deux rubriques sont **liées** si au moins `AFFINITY_MIN_LINKS` liens vont de
l'une à l'autre et que ces liens font au moins `AFFINITY_MIN_SHARE` des liens
de la plus petite des deux. Les titres n'interviennent pas.
"""

from collections import Counter, defaultdict

from soduco.alignment.records import SOURCE_SPLINK_RESCUE, Link, Record

# Seuils fixés a priori (ne pas les régler sur les golds) ; sensibilité : docs/alignement_probabiliste.md, § 9.
AFFINITY_MIN_LINKS, AFFINITY_MIN_SHARE = 3, 0.2
LEFT_KEY, RIGHT_KEY = "g:", "d:"  # préfixes des clés de rubrique (un même titre existe des deux côtés)


def linked_pairs(links: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """Couples (gauche, droite) de rubriques liées, d'après les rubriques des
    deux entrées de chaque lien ; les entrées sans rubrique ne comptent pas."""
    pairs = Counter((a, b) for a, b in links if a and b)
    per_left, per_right = Counter(), Counter()
    for (a, b), k in pairs.items():
        per_left[a] += k
        per_right[b] += k
    return [(a, b) for (a, b), k in pairs.items() if k >= AFFINITY_MIN_LINKS and k / min(per_left[a], per_right[b]) >= AFFINITY_MIN_SHARE]


def rubric_affinity(links: list[tuple[str, str]]) -> dict[str, set[str]]:
    """`linked_pairs` sous forme de voisinage : clés préfixées (`LEFT_KEY`, `RIGHT_KEY`), dans les deux sens."""
    linked: dict[str, set[str]] = defaultdict(set)
    for a, b in linked_pairs(links):
        linked[LEFT_KEY + a].add(RIGHT_KEY + b)
        linked[RIGHT_KEY + b].add(LEFT_KEY + a)
    return linked


def linked_segments(links: list[Link], left: dict[str, Record], right: dict[str, Record]) -> list[tuple[list[Record], list[Record]]]:
    """Entrées des deux côtés de chaque couple de rubriques liées par `links`.
    Une rubrique liée à plusieurs autres figure dans plusieurs segments. Les
    liens du rattrapage ne comptent pas : ils supposent déjà les rubriques liées."""
    known = [k for k in links if k.source != SOURCE_SPLINK_RESCUE and k.left_uuid in left and k.right_uuid in right]
    pairs = linked_pairs([(left[k.left_uuid].section, right[k.right_uuid].section) for k in known])
    by_section: tuple[dict, dict] = (defaultdict(list), defaultdict(list))
    for records, sections in zip((left, right), by_section):
        for record in records.values():
            sections[record.section].append(record)
    return [(by_section[0][a], by_section[1][b]) for a, b in pairs]
