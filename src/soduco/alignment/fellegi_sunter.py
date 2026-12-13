"""Appariement probabiliste de deux éditions (`soduco align splink`) :
modèle de Fellegi-Sunter, estimé sans étiquettes par Splink. Prototype, à
comparer à l'alignement ordonné (`nw.py`) sur un échantillon de référence.

Deux entrées sont comparées champ par champ ; chaque niveau d'accord d'un
champ apporte un poids, log₂ P(niveau | même entrée) / P(niveau | entrées
différentes), et les poids s'additionnent. Les champs ne se valent donc pas :
le modèle apprend lesquels départagent.

| champ    | niveaux                                                                  |
|----------|--------------------------------------------------------------------------|
| nom      | identique (pondéré par la fréquence du nom), Jaro-Winkler ≥ 0,92, ≥ 0,88, ≥ 0,7, autre |
| rubrique | titres Jaro-Winkler ≥ 0,9 ou non (rubrique `##`, à défaut `#`) ; 2e passe : voir plus bas |
| activité | 2 mots communs ou plus de la description (DESC), 1, aucun ; absente d'un côté → sans effet |
| voie     | mots de l'adresse hors chiffres : tous ceux de l'adresse la plus courte retrouvés dans l'autre, 2 communs ou plus, 1, aucun |
| numéro   | premier numéro de l'adresse identique ou non                             |

Voie : la part retrouvée tolère une adresse qui s'allonge d'une année à
l'autre (deux adresses au lieu d'une) et donne tout son poids à une adresse
courte (« rue Vivienne » : un seul mot, retrouvé en entier) ; le compte des
mots communs prend le relais quand l'adresse est bruitée (fonction ou
département mêlés à l'adresse, accolades).

Aucun réglage ne dépend de la paire d'éditions : quand la numérotation
change (an XIII → 1807), l'estimation apprend seule que le numéro ne départage
plus (poids voisin de 0).

Un **renvoi** (« Decaix ; *voyez* Hennecart, Neveu et Decaix », « Verdiez.
V. Husson et Verdiez ») n'est jamais comparé qu'à un renvoi : il nomme une
personne pour renvoyer à sa maison, ce n'est pas l'entrée de cette personne.
Toutes les règles de blocage l'imposent (`reference` identique), le
rattrapage aussi.

L'ordre des entrées n'est pas utilisé : essayé comme position attendue
d'après les liens voisins, il appariait autant d'homonymes voisins à une
autre adresse (« pas la même entrée » au gold) que de vrais déménagés.

Deux passes (`Params.affinity`). La première ne compare les rubriques que par
leurs titres. Ses liens apprennent quelles rubriques se correspondent : deux
rubriques sont **liées** si au moins `AFFINITY_MIN_LINKS` liens vont de l'une
à l'autre et que ces liens font au moins `AFFINITY_MIN_SHARE` des liens de la
plus petite des deux (Négocians ↔ Brodeurs : des personnes inscrites dans les
deux). La seconde reprend le modèle avec, pour la rubrique, les niveaux :
liées, titres Jaro-Winkler ≥ 0,9, autre. Elle rapproche des rubriques de sens
voisin aux titres différents (Directeurs d'écoles secondaires ↔ Instituteurs)
ou qu'aucune ressemblance des titres ne relie (Adresses particulières de
non-commerçans ↔ Liste de non-commerçans, an XIII → 1807). La part minimale
écarte les liens isolés d'une homonymie ; il n'y a pas de seuil de
probabilité propre aux liens de 1re passe (0,8, 0,99 ou le seuil des liens
donnent les mêmes résultats sur les golds).

Une paire n'est comparée que si elle passe
l'une des règles de **blocage** (`BLOCKING`), qui ne servent qu'à ne pas
comparer 400 millions de paires ; chacune vise un type de bruit :

- un 3-gramme commun parmi les 6 premières lettres du nom : le début du nom
  est stable (la fin reçoit des ajouts), une lettre mal lue n'y casse
  qu'une partie des 3-grammes ;
- même mot le plus long de l'adresse et même numéro : nom très abîmé mais
  adresse stable (les abréviations, courtes, sont ainsi écartées) ;
- même premier mot de rubrique (au singulier) et même initiale.

Les clés de nom prennent le nom sans les titres et qualificatifs usuels à
ses bouts (`name_core`) ; une fonction collée devant le nom (« Concierge
Lemoine ») n'est pas retirée. Choix mesurés sur trois paires d'éditions (golds et liens
décidés par le contexte dans `align nw`, indépendants de la ressemblance des
noms) : la clé phonétique Double Metaphone, conçue pour l'anglais,
n'ajoutait rien aux 3-grammes. Deux entrées de rubriques
différentes peuvent donc être appariées.

Estimation : probabilité a priori d'une paire fixée (`MATCH_SHARE` des
entrées de la plus petite édition ont un correspondant), u par tirage
aléatoire de paires, m par EM sur deux blocages successifs (`TRAINING` ; le
champ qui bloque n'est pas estimé dans sa propre session). Liens : un-à-un, chaque
entrée gardant sa meilleure correspondante mutuelle de probabilité ≥ seuil
(`cluster_using_single_best_links`).

**Rattrapage des entrées restées sans lien** (`Params.rescue`, `rescue_unlinked`). Le modèle juge chaque paire
isolément : un déménagé (même nom, même rubrique, autre adresse) reste sous
le seuil, même quand personne d'autre ne peut lui correspondre. Une passe
finale lie donc deux entrées restées libres si :

- leurs noms sans qualificatifs (`name_core`) sont identiques : « Béliard
  fils » et « Béliard », « Rose » et « Rose (V.e) » peuvent être liés ;
- leurs rubriques ont le même titre ou sont liées (1re passe) ; une ressemblance des titres ne suffit pas (Toiles et Bois
  ont la même fin « (marchands de) ») ;
- toutes deux renvois, ou aucune ;
- **aucune ambiguïté** : chacune est la seule candidate de l'autre, en
  comptant aussi les entrées déjà liées, sauf celles liées à une entrée de
  nom identique, qualificatifs compris (« Niodot père » ↔ « Niodot père » est
  réglé ; « Niodot » ↔ « Niodot fils aîné » ne l'est pas, et « Niodot fils
  jeune » ne sera pas rattrapé) ;
- le **risque de coïncidence** est faible : probabilité qu'une autre
  personne de ce nom figure par hasard dans une rubrique de cette taille,
  1 − (1 − f)ⁿ, avec f la fréquence du nom calculée par Splink (celle de
  l'ajustement du poids du nom, qui compte la paire elle-même) et n la plus
  grande des deux rubriques ; au plus `RESCUE_RISK` (seuil conventionnel,
  fixé a priori). Un nom courant dans une grande rubrique (Julien chez les
  marchands de vin) est ainsi écarté, un nom rare gardé.

Ces liens ont la source `splink-rattrapage` et pour score 1 − risque.
"""

import logging
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass

import pandas as pd
import splink.comparison_level_library as cll
import splink.comparison_library as cl
from splink import DuckDBAPI, Linker, SettingsCreator, block_on

from soduco.alignment.records import SOURCE_SPLINK, SOURCE_SPLINK_RESCUE, Link, Record
from soduco.ner.spans import label_texts

MATCH_SHARE = 0.6  # part attendue des entrées de la plus petite édition qui ont un correspondant
STOPWORDS = {"de", "du", "des", "la", "le", "les", "l", "d", "au", "aux", "en", "et", "a", "rue", "r", "pres", "pl"}
NON_WORD = re.compile(r"[^a-z0-9]+")
DIGITS = re.compile(r"\d+")
# Clés de blocage : le début du nom est la partie la plus stable du nom (la fin
# reçoit des ajouts : « et comp. », prénoms, qualités), mais l'OCR y abîme
# parfois une lettre ; d'où des 3-grammes pris sur ses 6 premières lettres.
NGRAM, NAME_START = 3, 6
# Titres et qualificatifs usuels des annuaires, retirés aux deux bouts du nom
# pour les clés (pas pour la comparaison : « Poulain » et « Poulain (V.e) »
# restent différents).
NAME_QUALIFIERS = {
    *("m", "mm", "mr", "mme", "mmes", "mad", "madame", "mlle", "mlles", "s", "ex"),
    *("v", "e", "ve", "veuve", "et", "comp", "cie", "fils", "pere", "aine", "jeune", "neveu", "freres", "soeurs"),
}
ARTICLES = {"le", "la", "l"}  # « Leduc le jeune », « Dumont l'aîné » : retirés avec le qualificatif qui suit
# Renvoi : « voyez », « voy. », « *v.* », « *V. Nom », ou « V. » suivi d'un nom
# après une ponctuation (pas « V. R. du Temple », vieille rue, ni « R. V. … »).
REFERENCE = re.compile(r"\b[Vv]oy(?:ez|\.)(?!\w)|\*[Vv]\.\*?\s*[A-ZÉ]|(?<!\bR)[.,;)]\s*V\.\s+(?!R\b)\*?[A-ZÉ]")
BLOCKING = [
    block_on("name_ngrams", "reference", arrays_to_explode=["name_ngrams"]),
    block_on("street_key", "reference"),
    block_on("section_head", "subj_initial", "reference"),
]
# Sessions d'EM : le nom bloque (on estime les autres champs), puis la voie et
# le début de rubrique bloquent (on estime le nom). Un blocage par rubrique et
# initiale seules laisse l'EM prendre « même rubrique, même profession » pour
# « même entrée » (m du nom identique ≈ 0,1).
TRAINING = [block_on("subj"), block_on("section", "street", "activity")]


# Seconde passe : seuils fixés a priori (ne pas les régler sur les golds).
AFFINITY_MIN_LINKS, AFFINITY_MIN_SHARE = 3, 0.2  # liens de 1re passe entre deux rubriques, et part des liens de la plus petite
LEFT_KEY, RIGHT_KEY = "g:", "d:"  # préfixes des clés de rubrique (un même titre existe des deux côtés)

# Rattrapage : seuils fixés a priori (ne pas les régler sur les golds).
RESCUE_RISK = 0.05  # risque de coïncidence maximal
RESCUE_MIN_NAME = 3  # nom sans qualificatifs d'au moins 3 lettres (« M. » seul n'est pas un nom)


@dataclass(frozen=True)
class Params:
    threshold: float = 0.5  # probabilité minimale d'un lien
    match_share: float = MATCH_SHARE
    affinity: bool = True  # 2e passe : proximité des rubriques apprise sur les liens de la 1re passe
    rescue: bool = True  # passe finale : rattrapage des entrées restées sans lien


def plain(text: str) -> str:
    """Minuscules, sans accents ni ponctuation, blancs réduits."""
    unaccented = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    return " ".join(NON_WORD.sub(" ", unaccented).split())


def words(text: str) -> list[str]:
    """Mots significatifs (3 lettres ou plus, hors mots vides et chiffres), sans doublon."""
    return sorted({word for word in plain(DIGITS.sub(" ", text)).split() if len(word) >= 3 and word not in STOPWORDS})


def name_core(name: str) -> str:
    """Nom sans espaces ni titres et qualificatifs à ses deux bouts (`NAME_QUALIFIERS`) : « S. Ex. M. Monge » → monge,
    « Dautras (V.e) » → dautras, « Leduc le jeune » → leduc. Le nom entier s'il ne reste rien."""
    tokens = plain(name).split()
    start, end = 0, len(tokens)
    while start < end and tokens[start] in NAME_QUALIFIERS:
        start += 1
    while end > start and (tokens[end - 1] in NAME_QUALIFIERS or (tokens[end - 1] in ARTICLES and end < len(tokens))):
        end -= 1
    return "".join(tokens[start:end]) or plain(name).replace(" ", "")


def name_ngrams(core: str) -> list[str]:
    """3-grammes des premières lettres du nom (`NAME_START`)."""
    start = core[:NAME_START]
    return sorted({start[i : i + NGRAM] for i in range(max(1, len(start) - NGRAM + 1))}) if start else []


def street_key(street_words: list[str], number: str | None) -> str | None:
    """Mot le plus long de l'adresse (les abréviations sont courtes) et premier
    numéro ; `None` sans numéro."""
    if not street_words or number is None:
        return None
    return f"{max(street_words, key=lambda word: (len(word), word))} {number}"


def singular(word: str) -> str:
    """Premier mot de rubrique au singulier, grossièrement (listes → liste)."""
    return word[:-1] if len(word) > 3 and word[-1] in "sx" else word


def is_reference(record: Record) -> bool:
    """Entrée qui renvoie à une autre (« voyez », « V. ») : voir l'en-tête du module."""
    return bool(REFERENCE.search(record.markdown))


def fields(record: Record) -> dict:
    """Champs comparés d'une entrée ; `None` pour un champ absent."""
    spans = label_texts(record.tagged_text)
    subj = plain(record.subj).replace(" ", "")
    core = name_core(record.subj)
    address = " ".join(spans["ADDR"])
    number = DIGITS.search(address)
    desc_words, street_words = words(" ".join(spans["DESC"])), words(address)
    return {
        "unique_id": record.uuid,
        "subj": subj or None,
        "name_ngrams": name_ngrams(core) or None,
        "subj_initial": core[:1] or None,
        "section": record.section or None,
        "section_head": singular(record.section.split()[0]) if record.section else None,
        "activity": desc_words or None,  # pas « desc » : mot réservé SQL, que la validation de Splink signale
        "street": street_words or None,
        "number": number.group() if number else None,
        "street_key": street_key(street_words, number.group() if number else None),
        "reference": is_reference(record),
    }


def rubric_affinity(links: list[tuple[str, str]]) -> dict[str, set[str]]:
    """Rubriques liées, d'après les rubriques (gauche, droite) des liens de 1re
    passe ; clés préfixées (`LEFT_KEY`, `RIGHT_KEY`), dans les deux sens."""
    pairs = Counter((a, b) for a, b in links if a and b)
    per_left = Counter(a for (a, _), k in pairs.items() for _ in range(k))
    per_right = Counter(b for (_, b), k in pairs.items() for _ in range(k))
    linked: dict[str, set[str]] = defaultdict(set)
    for (a, b), k in pairs.items():
        if k >= AFFINITY_MIN_LINKS and k / min(per_left[a], per_right[b]) >= AFFINITY_MIN_SHARE:
            linked[LEFT_KEY + a].add(RIGHT_KEY + b)
            linked[RIGHT_KEY + b].add(LEFT_KEY + a)
    return linked


def section_comparison(second_pass: bool) -> cl.CustomComparison:
    """Rubrique : titres proches, et en 2e passe rubriques liées (voir l'en-tête du module)."""
    levels = [cll.JaroWinklerLevel("section", 0.9), cll.ElseLevel()]
    if second_pass:
        sql = "(list_contains(section_linked_l, section_key_r) OR list_contains(section_linked_r, section_key_l))"
        levels.insert(0, cll.CustomLevel(sql, label_for_charts="rubriques liées"))
    return cl.CustomComparison(output_column_name="section", comparison_levels=[cll.NullLevel("section"), *levels])


STREET_COMMON = "len(list_intersect(street_l, street_r))"
STREET_LEVELS = [  # (condition SQL, libellé), du plus fort au plus faible
    (f"{STREET_COMMON} = least(len(street_l), len(street_r))", "tous les mots de l'adresse la plus courte"),
    (f"{STREET_COMMON} >= 2", "2 mots communs ou plus"),
    (f"{STREET_COMMON} >= 1", "1 mot commun"),
]


def street_comparison() -> cl.CustomComparison:
    """Voie : voir le tableau de l'en-tête du module."""
    levels = [cll.CustomLevel(sql, label_for_charts=label) for sql, label in STREET_LEVELS]
    return cl.CustomComparison(output_column_name="street", comparison_levels=[cll.NullLevel("street"), *levels, cll.ElseLevel()])


def settings(params: Params, n_left: int, n_right: int, second_pass: bool = False) -> SettingsCreator:
    comparisons = [
        cl.NameComparison("subj", jaro_winkler_thresholds=[0.92, 0.88, 0.7]),
        section_comparison(second_pass),
        cl.ArrayIntersectAtSizes("activity", [2, 1]),
        street_comparison(),
        cl.CustomComparison(
            output_column_name="number", comparison_levels=[cll.NullLevel("number"), cll.ExactMatchLevel("number"), cll.ElseLevel()]
        ),
    ]
    prior = params.match_share * min(n_left, n_right) / (n_left * n_right)
    return SettingsCreator(
        link_type="link_only",
        comparisons=comparisons,
        blocking_rules_to_generate_predictions=BLOCKING,
        probability_two_random_records_match=prior,
        retain_intermediate_calculation_columns=True,
    )


@dataclass
class Result:
    links: list[Link]
    linker: Linker
    predictions: pd.DataFrame  # paires comparées (probabilité ≥ 1 %), avec les poids par champ
    first_links: int = 0  # liens de la 1re passe (0 : une seule passe)
    rescued: int = 0  # liens du rattrapage (compris dans `links`)


def fit(left_rows: list[dict], right_rows: list[dict], params: Params, second_pass: bool) -> Result:
    """Estime le modèle sur les deux tables et en tire les liens un-à-un."""
    db_api = DuckDBAPI()
    left = db_api.register(pd.DataFrame(left_rows), table_name="gauche")
    right = db_api.register(pd.DataFrame(right_rows), table_name="droite")
    linker = Linker([left, right], settings(params, len(left_rows), len(right_rows), second_pass))
    linker.table_management.compute_tf_table("subj")
    linker.training.estimate_u_using_random_sampling(max_pairs=1e7, seed=1805)
    for rule in TRAINING:
        linker.training.estimate_parameters_using_expectation_maximisation(rule, record_sample_proportion=1.0)

    predictions = linker.inference.predict(threshold_match_probability=0.01)
    clusters = linker.clustering.cluster_using_single_best_links(
        predictions, duplicate_free_datasets=["gauche", "droite"], threshold_match_probability=params.threshold
    ).as_pandas_dataframe()
    table = predictions.as_pandas_dataframe()
    left_ids = {row["unique_id"] for row in left_rows}
    probability = {(row.unique_id_l, row.unique_id_r): row.match_probability for row in table.itertuples()}
    links = []
    for _, group in clusters.groupby("cluster_id"):
        ids = list(group["unique_id"])
        if len(ids) != 2:
            continue
        a, b = ids if ids[0] in left_ids else ids[::-1]
        score = probability.get((a, b), probability.get((b, a)))
        links.append(Link(a, b, float(score) if score is not None else None, SOURCE_SPLINK))
    return Result(links, linker, table)


def section_links(left_records: list[Record], right_records: list[Record], links: list[Link]) -> dict[str, set[str]]:
    """Rubriques liées d'après des liens (`rubric_affinity`)."""
    left, right = {r.uuid: r for r in left_records}, {r.uuid: r for r in right_records}
    return rubric_affinity([(left[link.left_uuid].section, right[link.right_uuid].section) for link in links])


def second_pass_fields(
    left_records: list[Record], right_records: list[Record], linked: dict[str, set[str]]
) -> tuple[list[dict], list[dict]]:
    """Colonnes de la 2e passe : clé de rubrique préfixée et rubriques liées de l'autre édition."""

    def extra(record: Record, prefix: str) -> dict:
        key = prefix + record.section if record.section else None
        return {"section_key": key, "section_linked": sorted(linked.get(key, ())) if key else []}

    return (
        [fields(r) | extra(r, LEFT_KEY) for r in left_records],
        [fields(r) | extra(r, RIGHT_KEY) for r in right_records],
    )


def coincidence_risk(frequency: float, size: int) -> float:
    """Probabilité qu'au moins une de `size` entrées porte par hasard un nom de fréquence `frequency`."""
    return 1 - (1 - frequency) ** size


def related_sections(left: Record, right: Record, linked: dict[str, set[str]]) -> bool:
    """Rubriques de même titre ou liées, et entrées toutes deux renvois ou aucune."""
    if not left.section or not right.section or is_reference(left) != is_reference(right):
        return False
    return left.section == right.section or RIGHT_KEY + right.section in linked.get(LEFT_KEY + left.section, ())


def rescue_unlinked(
    left_records: list[Record],
    right_records: list[Record],
    links: list[Link],
    linked: dict[str, set[str]],
    name_frequency: dict[str, float],
) -> list[Link]:
    """Liens du rattrapage entre entrées restées sans lien (voir l'en-tête du module).
    `name_frequency` : fréquence de chaque valeur du champ `subj` (table de Splink)."""
    partner = {link.left_uuid: link.right_uuid for link in links} | {link.right_uuid: link.left_uuid for link in links}
    name = {record.uuid: plain(record.subj) for record in (*left_records, *right_records)}

    def candidates(records: list[Record]) -> dict[str, list[Record]]:
        """Entrées par nom sans qualificatifs, libres ou liées à un nom différent (pas encore réglées)."""
        by_core: dict[str, list[Record]] = defaultdict(list)
        for record in records:
            core = name_core(record.subj)
            settled = record.uuid in partner and name[partner[record.uuid]] == name[record.uuid]
            if record.section and len(core) >= RESCUE_MIN_NAME and not settled:
                by_core[core].append(record)
        return by_core

    left_by_core, right_by_core = candidates(left_records), candidates(right_records)
    left_sizes, right_sizes = Counter(r.section for r in left_records), Counter(r.section for r in right_records)
    found = []
    for core, lefts in left_by_core.items():
        for left in lefts:
            if left.uuid in partner:
                continue
            rights = [right for right in right_by_core.get(core, []) if related_sections(left, right, linked)]
            if len(rights) != 1 or rights[0].uuid in partner:
                continue
            right = rights[0]
            if [other for other in lefts if related_sections(other, right, linked)] != [left]:
                continue
            frequency = max(name_frequency.get(fields(record)["subj"], 0.0) for record in (left, right))
            risk = coincidence_risk(frequency, max(left_sizes[left.section], right_sizes[right.section]))
            if risk <= RESCUE_RISK:
                found.append(Link(left.uuid, right.uuid, 1 - risk, SOURCE_SPLINK_RESCUE))
    return found


def name_frequencies(linker: Linker) -> dict[str, float]:
    """Fréquence de chaque nom (champ `subj`), telle que Splink l'utilise pour pondérer le nom."""
    table = linker.table_management.compute_tf_table("subj").as_pandas_dataframe()
    return dict(zip(table["subj"], table["tf_subj"]))


def link(left_records: list[Record], right_records: list[Record], params: Params = Params()) -> Result:
    logging.getLogger("splink").setLevel(logging.WARNING)
    result = first = fit([fields(r) for r in left_records], [fields(r) for r in right_records], params, second_pass=False)
    linked = section_links(left_records, right_records, first.links)
    if params.affinity:
        result = fit(*second_pass_fields(left_records, right_records, linked), params, second_pass=True)
        result.first_links = len(first.links)
    if params.rescue:
        extra = rescue_unlinked(left_records, right_records, result.links, linked, name_frequencies(result.linker))
        result.links += extra
        result.rescued = len(extra)
    return result
