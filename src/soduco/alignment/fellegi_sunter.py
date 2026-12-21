"""Appariement probabiliste de deux éditions (`soduco align splink`) :
modèle de Fellegi-Sunter, estimé par Splink. Diagnostic et choix du modèle :
`docs/alignement_probabiliste.md`.

Deux entrées sont comparées champ par champ ; chaque niveau d'accord d'un
champ apporte un poids, log₂ m/u, avec m = P(niveau | même entrée) et
u = P(niveau | entrées différentes), et les poids s'additionnent. Le modèle
suppose les champs indépendants : des champs qui vont ensemble parmi les
entrées différentes (voie et numéro chez des voisins ; rubrique et activité
chez des gens du même métier) sont donc réunis en une seule comparaison.

- **nom** : identique (pondéré par la fréquence du nom), Jaro-Winkler ≥ 0,92,
  ≥ 0,88, ≥ 0,7, autre ;
- **rubrique + activité** : rubrique (2ᵉ passe : liées ; titres Jaro-Winkler
  ≥ 0,9 ; autre) × activité (mots communs de DESC : 2 ou plus, 1, aucun ;
  absente d'un côté) ;
- **adresse** : voie complète et même numéro, voie partielle et même numéro,
  même numéro seul, voie complète, 2 mots communs ou plus, 1, aucun.

Voie : mots de l'adresse hors chiffres ; « complète » quand tous ceux de
l'adresse la plus courte sont retrouvés dans l'autre (une adresse qui
s'allonge d'une année à l'autre, « rue Vivienne » réduite à un mot). Numéro :
premier nombre de l'adresse.

**Estimation.** u : paires tirées au hasard. m :

- **nom** : fixé d'après les vraies correspondances étiquetées des *autres*
  paires d'éditions (`labels.labelled_names`, `name_m`), sauf la part des noms
  sans rapport, jamais observée, qui est un choix (`UNRELATED_NAME_M`).
  L'EM ne sait pas l'estimer sans étiquettes : chaque session d'EM ne voit
  que des paires qui partagent d'autres champs, et y prend pour vraies des
  voisins, des gens du même métier ou des noms ressemblants. Cette
  répartition est stable d'une paire à l'autre (≈ 72 % identiques) ;
- **adresse, rubrique + activité** : EM sur chaque paire (`TRAINING`, paires
  de même nom), car ils dépendent de la paire (renumérotation de 1805,
  rubriques renommées) ;
- **probabilité a priori** (part des entrées de la plus petite édition qui
  ont une correspondante) : estimée sur chaque paire, sans étiquettes
  (`estimate_match_share`) : point fixe de « somme des probabilités des
  meilleures correspondantes mutuelles, sans seuil / entrées de la plus
  petite édition », à partir de `MATCH_SHARE`. Les m étant fixés ou estimés
  à part, elle est identifiable.

Liens : un-à-un, chaque entrée gardant sa meilleure correspondante mutuelle
de probabilité ≥ seuil (`cluster_using_single_best_links`). Entre deux
candidates ex æquo, Splink garde le plus petit identifiant : un choix
arbitraire, compté dans `Result.ties` et signalé à la relecture.

**Concurrence.** Splink juge chaque paire isolément : deux homonymes peuvent
avoir chacun 0,99 pour la même entrée, alors qu'une seule est la bonne.
`with_competition` ajoute à chaque lien sa probabilité compte tenu des autres
candidates de ses deux entrées. Elle ne change ni les liens ni leur score ;
sous 0,5, la relecture affiche `candidates concurrentes`
(`soduco/alignment/review.py`).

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
Lemoine ») n'est pas retirée. Choix mesurés sur les golds et silvers :
la clé phonétique Double Metaphone, conçue pour l'anglais, n'ajoutait rien
aux 3-grammes ; aucune des vraies correspondances étiquetées n'échappe au
blocage. Deux entrées de rubriques
différentes peuvent donc être appariées.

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
import math
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass

import duckdb
import pandas as pd
import splink.comparison_level_library as cll
import splink.comparison_library as cl
from splink import DuckDBAPI, Linker, SettingsCreator, block_on

from soduco.alignment.affinity import LEFT_KEY, RIGHT_KEY, rubric_affinity
from soduco.alignment.records import SOURCE_SPLINK, SOURCE_SPLINK_RESCUE, Link, Record
from soduco.ner.spans import label_texts

MATCH_SHARE = 0.6  # départ de l'estimation de la part des entrées de la plus petite édition qui ont une correspondante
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
# Session d'EM : paires de même nom, pour estimer l'adresse et rubrique +
# activité. Le nom n'est pas estimé par l'EM (m fixé d'après les étiquettes) :
# toute session qui l'estime rassemble des voisins, des gens du même métier ou
# des noms ressemblants, qu'elle prend pour de vraies paires.
TRAINING = [block_on("subj")]
# Estimation de la part des entrées qui ont une correspondante : arrêt quand
# elle varie de moins de SHARE_TOLERANCE, au plus SHARE_ITERATIONS tours.
# Les paires de probabilité < PREDICT_FLOOR (avec la part de départ) sont ignorées.
MAX_WEIGHT, TIE_TOLERANCE = 100.0, 1e-9  # poids au-delà duquel deux paires sont aussi certaines l'une que l'autre ; écart nul
SHARE_TOLERANCE, SHARE_ITERATIONS, PREDICT_FLOOR = 0.001, 50, 0.001


# Rattrapage : seuils fixés a priori (ne pas les régler sur les golds).
RESCUE_RISK = 0.05  # risque de coïncidence maximal
RESCUE_MIN_NAME = 3  # nom sans qualificatifs d'au moins 3 lettres (« M. » seul n'est pas un nom)


@dataclass(frozen=True)
class Params:
    threshold: float = 0.5  # probabilité minimale d'un lien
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


NAME_THRESHOLDS = (0.92, 0.88, 0.7)  # Jaro-Winkler du nom, du plus fort au plus faible
NAME_LEVELS = ("identique", "≥ 0,92", "≥ 0,88", "≥ 0,7", "autre")
# Part des vraies correspondances dont les noms sont sans rapport (niveau « autre »). Choix, pas mesure : aucune
# des 393 vraies correspondances étiquetées n'est à ce niveau, ce qui dit seulement que sa part est < 0,8 % (à 95 %).
# 2⁻⁸ : poids d'environ −8, qui ne dépend pas du nombre d'étiquettes (sensibilité : docs/alignement_probabiliste.md, § 9).
UNRELATED_NAME_M = 2.0**-8


def name_level(subj_l: str, subj_r: str) -> str:
    """Niveau d'accord de deux noms (champ `subj`), calculé comme dans Splink (Jaro-Winkler de DuckDB)."""
    if subj_l == subj_r:
        return NAME_LEVELS[0]
    similarity = duckdb.execute("SELECT jaro_winkler_similarity(?, ?)", [subj_l, subj_r]).fetchone()[0]
    for threshold, level in zip(NAME_THRESHOLDS, NAME_LEVELS[1:]):
        if similarity >= threshold:
            return level
    return NAME_LEVELS[-1]


def name_m(pairs: list[tuple[Record, Record]], unrelated: float = UNRELATED_NAME_M) -> tuple[dict[str, float], Counter]:
    """m du nom, et effectifs par niveau. `autre` (noms sans rapport) : `unrelated`,
    fixé et non estimé. Niveaux ressemblants : leur part parmi les vraies
    correspondances (lissage de Laplace), ramenée à 1 − `unrelated`.
    ValueError sans aucune paire nommée des deux côtés."""
    counts = Counter()
    for left, right in pairs:
        subj_l, subj_r = fields(left)["subj"], fields(right)["subj"]
        if subj_l and subj_r:
            counts[name_level(subj_l, subj_r)] += 1
    total = sum(counts.values())
    if not total:
        raise ValueError("aucune vraie correspondance étiquetée dont les deux entrées ont un nom")
    alike = NAME_LEVELS[:-1]
    smoothed = sum(counts[level] for level in alike) + len(alike)
    return {level: (1 - unrelated) * (counts[level] + 1) / smoothed for level in alike} | {NAME_LEVELS[-1]: unrelated}, counts


def name_comparison(m: dict[str, float]) -> cl.CustomComparison:
    """Nom : m fixé (`name_m`), u estimé ; un nom identique compte aussi selon sa rareté."""
    levels = [
        cll.ExactMatchLevel("subj", term_frequency_adjustments=True),
        *(cll.JaroWinklerLevel("subj", threshold) for threshold in NAME_THRESHOLDS),
        cll.ElseLevel(),
    ]
    fixed = [level.configure(m_probability=m[name], fix_m_probability=True) for level, name in zip(levels, NAME_LEVELS)]
    return cl.CustomComparison(output_column_name="subj", comparison_levels=[cll.NullLevel("subj"), *fixed])


SECTION_LINKED = "(list_contains(section_linked_l, section_key_r) OR list_contains(section_linked_r, section_key_l))"
SECTION_TITLE = "jaro_winkler_similarity(section_l, section_r) >= 0.9"
ACTIVITY_COMMON = "len(list_intersect(activity_l, activity_r))"
ACTIVITY_LEVELS = [  # (condition SQL, libellé), du plus fort au plus faible
    (f"{ACTIVITY_COMMON} >= 2", "activité : 2 mots communs ou plus"),
    (f"{ACTIVITY_COMMON} >= 1", "activité : 1 mot commun"),
    ("activity_l IS NOT NULL AND activity_r IS NOT NULL", "activité : aucun mot commun"),
    ("TRUE", "activité absente"),
]


def rubric_activity_comparison(second_pass: bool) -> cl.CustomComparison:
    """Rubrique × activité, en une seule comparaison (voir l'en-tête du module)."""
    sections = [(SECTION_LINKED, "rubriques liées")] if second_pass else []
    sections += [(SECTION_TITLE, "titres proches"), ("TRUE", "rubriques autres")]
    levels = [
        cll.CustomLevel(f"({section}) AND ({activity})", label_for_charts=f"{section_label}, {activity_label}")
        for section, section_label in sections
        for activity, activity_label in ACTIVITY_LEVELS
    ]
    return cl.CustomComparison(
        output_column_name="rubric_activity", comparison_levels=[cll.NullLevel("section"), *levels[:-1], cll.ElseLevel()]
    )


STREET_COMMON = "len(list_intersect(street_l, street_r))"
STREET_ALL = f"{STREET_COMMON} = least(len(street_l), len(street_r))"
SAME_NUMBER = "number_l = number_r"
ADDRESS_LEVELS = [  # (condition SQL, libellé), du plus fort au plus faible
    (f"{STREET_ALL} AND {SAME_NUMBER}", "voie complète, même numéro"),
    (f"{STREET_COMMON} >= 1 AND {SAME_NUMBER}", "voie partielle, même numéro"),
    (SAME_NUMBER, "même numéro, voie autre"),
    (STREET_ALL, "voie complète, numéro autre ou absent"),
    (f"{STREET_COMMON} >= 2", "2 mots communs ou plus"),
    (f"{STREET_COMMON} >= 1", "1 mot commun"),
]


def address_comparison() -> cl.CustomComparison:
    """Voie × numéro, en une seule comparaison (voir l'en-tête du module)."""
    levels = [cll.CustomLevel(sql, label_for_charts=label) for sql, label in ADDRESS_LEVELS]
    return cl.CustomComparison(output_column_name="address", comparison_levels=[cll.NullLevel("street"), *levels, cll.ElseLevel()])


def prior(match_share: float, n_left: int, n_right: int) -> float:
    """Probabilité qu'une paire tirée au hasard soit une vraie correspondance."""
    return match_share * min(n_left, n_right) / (n_left * n_right)


def settings(n_left: int, n_right: int, m_name: dict[str, float], second_pass: bool = False) -> SettingsCreator:
    return SettingsCreator(
        link_type="link_only",
        comparisons=[name_comparison(m_name), rubric_activity_comparison(second_pass), address_comparison()],
        blocking_rules_to_generate_predictions=BLOCKING,
        probability_two_random_records_match=prior(MATCH_SHARE, n_left, n_right),
        retain_intermediate_calculation_columns=True,
    )


@dataclass
class Result:
    links: list[Link]
    linker: Linker
    predictions: pd.DataFrame  # paires comparées, avec les poids par champ et la probabilité finale
    match_share: float  # part estimée des entrées de la plus petite édition qui ont une correspondante
    first_links: int = 0  # liens de la 1re passe (0 : une seule passe)
    ties: int = 0  # entrées de gauche dont deux candidates sont ex æquo
    rescued: int = 0  # liens du rattrapage (compris dans `links`)


def prior_shift(base: float, new: float) -> float:
    """Variation du poids de chaque paire quand la probabilité a priori passe de `base` à `new` (seul ce terme change)."""
    return math.log2(new / (1 - new)) - math.log2(base / (1 - base))


def with_prior(table: pd.DataFrame, base: float, new: float) -> pd.DataFrame:
    """Poids et probabilités recalculés pour une autre probabilité a priori."""
    shift = prior_shift(base, new)
    rescaled = table.copy()
    rescaled["match_weight"] = table["match_weight"] + shift
    rescaled["match_probability"] = 1 / (1 + 2.0 ** -rescaled["match_weight"])
    return rescaled


def with_competition(table: pd.DataFrame) -> pd.DataFrame:
    """Ajoute `competition` : probabilité de la paire si chacune de ses deux entrées a au plus une correspondante.
    Avec la cote c = p / (1 − p) de chaque paire : c / (1 + cotes de toutes les paires qui touchent l'une des deux
    entrées). Approximation du un-à-un, qui ignore les concurrentes des concurrentes ; une seule candidate de chaque
    côté : p inchangée ; deux ex æquo : < 0,5."""
    odds = 2.0 ** table["match_weight"].clip(upper=MAX_WEIGHT)
    around = sum(odds.groupby(table[side]).transform("sum") for side in ("unique_id_l", "unique_id_r")) - odds
    return table.assign(competition=odds / (1 + around))


def tied_entries(table: pd.DataFrame, left_ids: set[str], threshold: float) -> int:
    """Entrées de gauche dont la meilleure correspondante de probabilité ≥ seuil est à égalité avec une autre."""
    kept = table[table["match_probability"] >= threshold]
    left = kept["unique_id_l"].where(kept["unique_id_l"].isin(left_ids), kept["unique_id_r"])
    weight = kept["match_weight"].clip(upper=MAX_WEIGHT)
    at_best = weight >= weight.groupby(left).transform("max") - TIE_TOLERANCE
    return int((at_best.groupby(left).sum() > 1).sum())


def single_best_links(
    db_api: DuckDBAPI, linker: Linker, table: pd.DataFrame, left_ids: set[str], threshold: float
) -> list[tuple[str, str, float]]:
    """Liens un-à-un (gauche, droite, probabilité) : meilleures correspondantes mutuelles de probabilité ≥ seuil."""
    table = table[table["match_probability"] >= threshold]
    predictions = linker.table_management.register_table_predict(db_api.register(table))
    clusters = linker.clustering.cluster_using_single_best_links(
        predictions, duplicate_free_datasets=["gauche", "droite"], threshold_match_probability=threshold
    ).as_pandas_dataframe()
    probability = {(row.unique_id_l, row.unique_id_r): row.match_probability for row in table.itertuples()}
    links = []
    for _, group in clusters.groupby("cluster_id"):
        ids = list(group["unique_id"])
        if len(ids) == 2:
            a, b = ids if ids[0] in left_ids else ids[::-1]
            links.append((a, b, float(probability.get((a, b), probability.get((b, a))))))
    return links


def estimate_match_share(
    db_api: DuckDBAPI, linker: Linker, table: pd.DataFrame, left_ids: set[str], n_left: int, n_right: int, threshold: float
) -> tuple[float, pd.DataFrame, list[tuple[str, str, float]]]:
    """Part des entrées de la plus petite édition qui ont une correspondante,
    sans étiquettes, et les paires et liens recalculés avec elle.

    Chaque entrée ne compte qu'une fois, par sa meilleure correspondante
    mutuelle **sans seuil** (un seuil écarterait les vraies correspondances
    incertaines, et la part baisserait d'itération en itération). La part a
    priori ne change pas l'ordre des probabilités, donc pas ces paires : on
    itère seulement « part ← somme de leurs probabilités / entrées de la plus
    petite édition », à partir de `MATCH_SHARE`, jusqu'à stabilité."""
    base, share = prior(MATCH_SHARE, n_left, n_right), MATCH_SHARE
    best = {(a, b) for a, b, _ in single_best_links(db_api, linker, table, left_ids, 0.0)}
    weights = table.loc[[(a, b) in best or (b, a) in best for a, b in zip(table["unique_id_l"], table["unique_id_r"])], "match_weight"]
    for _ in range(SHARE_ITERATIONS):
        shift = prior_shift(base, prior(share, n_left, n_right))
        estimate = min(1.0 - 1e-6, float((1 / (1 + 2.0 ** -(weights + shift))).sum()) / min(n_left, n_right))
        if abs(estimate - share) < SHARE_TOLERANCE:
            share = estimate
            break
        share = estimate
    rescaled = with_prior(table, base, prior(share, n_left, n_right))
    return share, rescaled, single_best_links(db_api, linker, rescaled, left_ids, threshold)


def fit(left_rows: list[dict], right_rows: list[dict], m_name: dict[str, float], params: Params, second_pass: bool) -> Result:
    """Estime le modèle sur les deux tables, puis la part des entrées qui ont une correspondante, et en tire les liens un-à-un."""
    db_api = DuckDBAPI()
    left = db_api.register(pd.DataFrame(left_rows), table_name="gauche")
    right = db_api.register(pd.DataFrame(right_rows), table_name="droite")
    linker = Linker([left, right], settings(len(left_rows), len(right_rows), m_name, second_pass), log_level=logging.WARNING)
    linker.table_management.compute_tf_table("subj")
    linker.training.estimate_u_using_random_sampling(max_pairs=1e7, seed=1805)
    for rule in TRAINING:
        linker.training.estimate_parameters_using_expectation_maximisation(rule, record_sample_proportion=1.0)
    table = linker.inference.predict(threshold_match_probability=PREDICT_FLOOR).as_pandas_dataframe()
    left_ids = {row["unique_id"] for row in left_rows}
    share, table, pairs = estimate_match_share(db_api, linker, table, left_ids, len(left_rows), len(right_rows), params.threshold)
    table = with_competition(table)
    competition = {frozenset((a, b)): value for a, b, value in zip(table["unique_id_l"], table["unique_id_r"], table["competition"])}
    links = [Link(a, b, score, SOURCE_SPLINK, competition=float(competition[frozenset((a, b))])) for a, b, score in pairs]
    return Result(links, linker, table, share, ties=tied_entries(table, left_ids, params.threshold))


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


def link(left_records: list[Record], right_records: list[Record], m_name: dict[str, float], params: Params = Params()) -> Result:
    """Liens des deux éditions ; `m_name` : m du nom (`name_m`), appris sur les autres paires étiquetées."""
    left_rows, right_rows = [fields(r) for r in left_records], [fields(r) for r in right_records]
    result = first = fit(left_rows, right_rows, m_name, params, second_pass=False)
    linked = section_links(left_records, right_records, first.links)
    if params.affinity:
        result = fit(*second_pass_fields(left_records, right_records, linked), m_name, params, second_pass=True)
        result.first_links = len(first.links)
    if params.rescue:
        extra = rescue_unlinked(left_records, right_records, result.links, linked, name_frequencies(result.linker))
        result.links += extra
        result.rescued = len(extra)
    return result
