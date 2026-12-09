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
| rubrique | clé identique, Jaro-Winkler ≥ 0,9, ≥ 0,75, autre (rubrique `##`, à défaut `#`) |
| desc     | 2 mots communs ou plus, 1, aucun ; absent d'un côté → sans effet         |
| voie     | idem, sur les mots de l'adresse hors chiffres                            |
| numéro   | premier numéro de l'adresse identique ou non (`numbers=False` : ignoré)  |

Ni l'ordre des entrées ni la correspondance des rubriques ne sont utilisés
(hypothèses à tester ensuite). Une paire n'est comparée que si elle passe
l'une des règles de **blocage** (`BLOCKING`), qui ne servent qu'à ne pas
comparer 400 millions de paires : mêmes 4 premières lettres du nom, ou même
premier mot de rubrique et même initiale. Deux entrées de rubriques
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
BLOCKING = [block_on("subj_prefix"), block_on("section_head", "subj_initial")]
# Sessions d'EM : le nom bloque (on estime les autres champs), puis la voie et
# le début de rubrique bloquent (on estime le nom). Un blocage par rubrique et
# initiale seules laisse l'EM prendre « même rubrique, même profession » pour
# « même entrée » (m du nom identique ≈ 0,1).
TRAINING = [block_on("subj"), block_on("section", "street", "desc")]


@dataclass(frozen=True)
class Params:
    threshold: float = 0.5  # probabilité minimale d'un lien
    numbers: bool = True  # False : numéros ignorés (deux numérotations différentes)
    match_share: float = MATCH_SHARE


def plain(text: str) -> str:
    """Minuscules, sans accents ni ponctuation, blancs réduits."""
    unaccented = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    return " ".join(NON_WORD.sub(" ", unaccented).split())


def words(text: str) -> list[str]:
    """Mots significatifs (3 lettres ou plus, hors mots vides et chiffres), sans doublon."""
    return sorted({word for word in plain(DIGITS.sub(" ", text)).split() if len(word) >= 3 and word not in STOPWORDS})


def fields(record: Record) -> dict:
    """Champs comparés d'une entrée ; `None` pour un champ absent."""
    spans = label_texts(record.tagged_text)
    subj = plain(record.subj).replace(" ", "")
    address = " ".join(spans["ADDR"])
    number = DIGITS.search(address)
    desc_words, street_words = words(" ".join(spans["DESC"])), words(address)
    return {
        "unique_id": record.uuid,
        "subj": subj or None,
        "subj_prefix": subj[:4] or None,
        "subj_initial": subj[:1] or None,
        "section": record.section or None,
        "section_head": record.section.split()[0] if record.section else None,
        "desc": desc_words or None,
        "street": street_words or None,
        "number": number.group() if number else None,
    }


def settings(params: Params, n_left: int, n_right: int) -> SettingsCreator:
    comparisons = [
        cl.NameComparison("subj", jaro_winkler_thresholds=[0.92, 0.88, 0.7]),
        cl.JaroWinklerAtThresholds("section", [0.9, 0.75]),
        cl.ArrayIntersectAtSizes("desc", [2, 1]),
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


def link(left_records: list[Record], right_records: list[Record], params: Params = Params()) -> Result:
    logging.getLogger("splink").setLevel(logging.WARNING)
    db_api = DuckDBAPI()
    left = db_api.register(pd.DataFrame([fields(r) for r in left_records]), table_name="gauche")
    right = db_api.register(pd.DataFrame([fields(r) for r in right_records]), table_name="droite")
    linker = Linker([left, right], settings(params, len(left_records), len(right_records)))
    linker.table_management.compute_tf_table("subj")
    linker.training.estimate_u_using_random_sampling(max_pairs=1e7, seed=1805)
    for rule in TRAINING:
        linker.training.estimate_parameters_using_expectation_maximisation(rule, record_sample_proportion=1.0)

    predictions = linker.inference.predict(threshold_match_probability=0.01)
    clusters = linker.clustering.cluster_using_single_best_links(
        predictions, duplicate_free_datasets=["gauche", "droite"], threshold_match_probability=params.threshold
    ).as_pandas_dataframe()
    table = predictions.as_pandas_dataframe()
    left_ids = {record.uuid for record in left_records}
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
