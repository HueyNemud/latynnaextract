"""Appariement probabiliste de deux éditions (`numrev align splink`) :
modèle de Fellegi-Sunter, estimé sans étiquettes par Splink. Prototype, à
comparer à l'alignement ordonné (`nw.py`) sur un échantillon de référence.

Deux entrées sont comparées champ par champ ; chaque niveau d'accord d'un
champ apporte un poids, log₂ P(niveau | même entrée) / P(niveau | entrées
différentes), et les poids s'additionnent. Les champs ne se valent donc pas :
le modèle apprend lesquels départagent.

| champ    | niveaux                                                                  |
|----------|--------------------------------------------------------------------------|
| nom      | identique (pondéré par la fréquence du nom), Jaro-Winkler ≥ 0,92, ≥ 0,88, ≥ 0,7, autre |
| rubrique | Jaro-Winkler ≥ 0,9, ≥ 0,75, autre (rubrique `##`, à défaut `#`) ; 2e passe : voir plus bas |
| activité | 2 mots communs ou plus de la description (DESC), 1, aucun ; absente d'un côté → sans effet |
| voie     | idem, sur les mots de l'adresse hors chiffres                            |
| numéro   | premier numéro de l'adresse identique ou non (`numbers=False` : ignoré)  |

L'ordre des entrées n'est pas utilisé : essayé comme position attendue
d'après les liens voisins, il appariait autant d'homonymes voisins à une
autre adresse (« pas la même entrée » au gold) que de vrais déménagés.

Deux passes (`Params.affinity`). La première ne compare les rubriques que par
leurs titres. Ses liens **sûrs** (probabilité ≥ `ANCHOR_PROBABILITY`)
servent d'ancres à la seconde, qui reprend le modèle en changeant la
comparaison des rubriques : en plus de la ressemblance des titres, la **proximité des
  rubriques** apprise sur les ancres. Deux rubriques sont *liées* si au moins
  `AFFINITY_MIN_LINKS` ancres vont de l'une à l'autre, *fortement liées* si
  en plus elles en reçoivent au moins `AFFINITY_STRONG_LINKS` et que ces
  ancres font au moins `AFFINITY_STRONG_SHARE` des ancres de la plus petite
  des deux (Négocians ↔ Brodeurs : des personnes inscrites dans les deux).
  Niveaux : fortement liées, titres Jaro-Winkler ≥ 0,9, liées, ≥ 0,75,
  autre. Elle rapproche des rubriques de sens voisin aux titres
  différents (Directeurs d'écoles secondaires ↔ Instituteurs).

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

from numrev.alignment.records import SOURCE_SPLINK, Link, Record
from numrev.ner.spans import label_texts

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
    *("v", "e", "ve", "veuve", "et", "comp", "cie", "fils", "pere", "aine", "jeune", "freres", "soeurs"),
}
BLOCKING = [
    block_on("name_ngrams", arrays_to_explode=["name_ngrams"]),
    block_on("street_key"),
    block_on("section_head", "subj_initial"),
]
# Sessions d'EM : le nom bloque (on estime les autres champs), puis la voie et
# le début de rubrique bloquent (on estime le nom). Un blocage par rubrique et
# initiale seules laisse l'EM prendre « même rubrique, même profession » pour
# « même entrée » (m du nom identique ≈ 0,1).
TRAINING = [block_on("subj"), block_on("section", "street", "activity")]


# Seconde passe : seuils fixés a priori (ne pas les régler sur les golds).
ANCHOR_PROBABILITY = 0.99  # lien de 1re passe retenu comme ancre
AFFINITY_MIN_LINKS = 2  # ancres entre deux rubriques pour les dire liées
AFFINITY_STRONG_LINKS, AFFINITY_STRONG_SHARE = 3, 0.2  # … fortement liées
LEFT_KEY, RIGHT_KEY = "g:", "d:"  # préfixes des clés de rubrique (un même titre existe des deux côtés)


@dataclass(frozen=True)
class Params:
    threshold: float = 0.5  # probabilité minimale d'un lien
    numbers: bool = True  # False : numéros ignorés (deux numérotations différentes)
    match_share: float = MATCH_SHARE
    affinity: bool = True  # 2e passe : proximité des rubriques apprise sur les ancres


def plain(text: str) -> str:
    """Minuscules, sans accents ni ponctuation, blancs réduits."""
    unaccented = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    return " ".join(NON_WORD.sub(" ", unaccented).split())


def words(text: str) -> list[str]:
    """Mots significatifs (3 lettres ou plus, hors mots vides et chiffres), sans doublon."""
    return sorted({word for word in plain(DIGITS.sub(" ", text)).split() if len(word) >= 3 and word not in STOPWORDS})


def name_core(name: str) -> str:
    """Nom sans espaces ni titres et qualificatifs à ses deux bouts (`NAME_QUALIFIERS`) : « S. Ex. M. Monge » → monge,
    « Dautras (V.e) » → dautras. Le nom entier s'il ne reste rien."""
    tokens = plain(name).split()
    start, end = 0, len(tokens)
    while start < end and tokens[start] in NAME_QUALIFIERS:
        start += 1
    while end > start and tokens[end - 1] in NAME_QUALIFIERS:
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
    }


def rubric_affinity(anchors: list[tuple[str, str]]) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Rubriques liées et fortement liées, d'après les rubriques (gauche,
    droite) des ancres ; clés préfixées (`LEFT_KEY`, `RIGHT_KEY`), dans les
    deux sens. Une rubrique fortement liée est aussi liée."""
    pairs = Counter((a, b) for a, b in anchors if a and b)
    per_left = Counter(a for (a, _), k in pairs.items() for _ in range(k))
    per_right = Counter(b for (_, b), k in pairs.items() for _ in range(k))
    strong: dict[str, set[str]] = defaultdict(set)
    linked: dict[str, set[str]] = defaultdict(set)
    for (a, b), k in pairs.items():
        if k < AFFINITY_MIN_LINKS:
            continue
        ka, kb = LEFT_KEY + a, RIGHT_KEY + b
        linked[ka].add(kb)
        linked[kb].add(ka)
        if k >= AFFINITY_STRONG_LINKS and k / min(per_left[a], per_right[b]) >= AFFINITY_STRONG_SHARE:
            strong[ka].add(kb)
            strong[kb].add(ka)
    return strong, linked


def section_comparison(second_pass: bool) -> cl.CustomComparison | cl.JaroWinklerAtThresholds:
    if not second_pass:
        return cl.JaroWinklerAtThresholds("section", [0.9, 0.75])

    def related(column: str, label: str) -> cll.CustomLevel:
        sql = f"(list_contains({column}_l, section_key_r) OR list_contains({column}_r, section_key_l))"
        return cll.CustomLevel(sql, label_for_charts=label)

    return cl.CustomComparison(
        output_column_name="section",
        comparison_levels=[
            cll.NullLevel("section"),
            related("section_strong", "rubriques fortement liées"),
            cll.JaroWinklerLevel("section", 0.9),
            related("section_linked", "rubriques liées"),
            cll.JaroWinklerLevel("section", 0.75),
            cll.ElseLevel(),
        ],
    )


def settings(params: Params, n_left: int, n_right: int, second_pass: bool = False) -> SettingsCreator:
    comparisons = [
        cl.NameComparison("subj", jaro_winkler_thresholds=[0.92, 0.88, 0.7]),
        section_comparison(second_pass),
        cl.ArrayIntersectAtSizes("activity", [2, 1]),
        cl.ArrayIntersectAtSizes("street", [2, 1]),
    ]
    if params.numbers:
        comparisons.append(
            cl.CustomComparison(
                output_column_name="number",
                comparison_levels=[cll.NullLevel("number"), cll.ExactMatchLevel("number"), cll.ElseLevel()],
            )
        )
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
    anchors: int = 0  # ancres de la 1re passe (0 : une seule passe)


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


def second_pass_fields(left_records: list[Record], right_records: list[Record], anchors: list[Link]) -> tuple[list[dict], list[dict]]:
    """Colonnes de la 2e passe : clé de rubrique préfixée, rubriques liées et
    fortement liées de l'autre édition."""
    left, right = {r.uuid: r for r in left_records}, {r.uuid: r for r in right_records}
    strong, linked = rubric_affinity([(left[a.left_uuid].section, right[a.right_uuid].section) for a in anchors])

    def extra(record: Record, prefix: str) -> dict:
        key = prefix + record.section if record.section else None
        return {
            "section_key": key,
            "section_strong": sorted(strong.get(key, ())) if key else [],
            "section_linked": sorted(linked.get(key, ())) if key else [],
        }

    return (
        [fields(r) | extra(r, LEFT_KEY) for r in left_records],
        [fields(r) | extra(r, RIGHT_KEY) for r in right_records],
    )


def link(left_records: list[Record], right_records: list[Record], params: Params = Params()) -> Result:
    logging.getLogger("splink").setLevel(logging.WARNING)
    first = fit([fields(r) for r in left_records], [fields(r) for r in right_records], params, second_pass=False)
    if not params.affinity:
        return first
    anchors = [link for link in first.links if link.score is not None and link.score >= ANCHOR_PROBABILITY]
    left_rows, right_rows = second_pass_fields(left_records, right_records, anchors)
    result = fit(left_rows, right_rows, params, second_pass=True)
    result.anchors = len(anchors)
    return result
