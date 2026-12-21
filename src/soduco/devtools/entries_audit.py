"""Mesure, sur le gold des entrées d'une paire d'annuaires, la précision et
le rappel des alignements `soduco align nw` et `soduco align splink`, et les
compare ; aussi `soduco align dedupe` si sa sortie existe.

    uv run soduco audit entries data/alignment/<gauche>__<droite>.gold-entrees.csv

Le gold vient de `soduco gold entries` : des entrées de gauche tirées par
strate, chacune avec ses candidates à droite, étiquetées à la main (`x` dans
`choix` sur la bonne candidate, `aucun` sur la ligne `gauche` si l'entrée n'a
pas de correspondante, `exclue` sur la ligne `gauche` pour écarter une entrée
qui n'en est pas une, par exemple une ligne mal classée). Plusieurs `x` : la
personne figure dans plusieurs rubriques de l'autre édition ; l'alignement
étant un-à-un, un lien vers l'une d'elles est juste.

Pour chaque méthode et chaque entrée du gold, on lit le lien proposé (sortie
brute, sans patch) :

- **lien juste** : il pointe vers une candidate marquée `x` ;
- **lien faux** : il pointe ailleurs (y compris quand l'entrée n'a pas de
  correspondante) ;
- **manquée** : l'entrée a une correspondante et le lien n'y mène pas (pas de
  lien, ou lien faux).

Précision = liens justes / liens ; rappel = liens justes / entrées qui ont une
correspondante ; exactitude = part des entrées bien traitées (lien juste, ou
pas de lien quand il n'y a pas de correspondante). Ces mesures sont
estimées sur tout l'annuaire de gauche à partir des sept strates (poids =
effectif de la strate / entrées retenues de la strate), avec un intervalle à
95 % par bootstrap stratifié. Une mesure égale à 0 ou à 1 dans l'échantillon a
un intervalle de Clopper-Pearson sur l'effectif efficace (le bootstrap
donnerait [1 ; 1]) ; le rapport donne ces effectifs. Les entrées sans rubrique ne sont dans aucune
strate, donc hors du champ. Les entrées tirées parmi les désaccords nw /
splink (origine `desaccord splink-nw`) forment un échantillon à part, qui ne
sert qu'à comparer les deux méthodes là où elles diffèrent.

Certitude : `sur`, `presque sur`, `assez sur` ou vide comptent comme sûres ;
`incertain`, `très incertain`, `probable`, `plausible` comme incertaines. Les
mesures sont données deux fois : sur tout le gold, puis sans les entrées
incertaines.

Un lien vers une entrée qui n'était pas parmi les candidates étiquetées (la
sortie a changé depuis le tirage) est compté faux mais signalé : il faut le
vérifier à la main.

Rapport `reports/alignment/<gauche>__<droite>.entrees.md` ; pour l'ensemble
à valider de `soduco gold silver` (même format), `….silver-entrees.md` ; pour
un échantillon étiqueté par une machine (`….machine-entrees.csv`, provisoire,
à valider), `….machine-entrees.md`, avec un avertissement.
"""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from soduco.alignment.labels import GoldEntry, parse_gold
from soduco.alignment.pair import pair_of_file
from soduco.alignment.records import read_links
from soduco.command import CommandError, console, fine_tuning, require_file
from soduco.curation import read_csv
from soduco.paths import DEDUPE_SUFFIX, NW_SUFFIX, REPORTS_DIR, SPLINK_SUFFIX
from soduco.reporting import fmt_ci, fmt_delta, md_code, md_table
from soduco.stats import boundary_interval, effective_size, interval

DESCRIPTION = "Précision et rappel des alignements nw, splink (et dedupe s'il existe), estimés sur un gold d'entrées étiquetées."
REPORT_DIR = REPORTS_DIR / "alignment"
METHODS = {"nw": NW_SUFFIX, "splink": SPLINK_SUFFIX}  # sorties requises (le gold en est tiré)
OPTIONAL_METHODS = {"dedupe": DEDUPE_SUFFIX}  # comparée si sa sortie existe
METRICS = ("précision", "rappel", "exactitude")


def entry_weights(entries: list[GoldEntry]) -> np.ndarray:
    """Poids de sondage : effectif de la strate / entrées de la strate présentes dans `entries`
    (les entrées écartées, exclues ou incertaines, sont ainsi compensées dans leur strate)."""
    kept = Counter(e.stratum for e in entries)
    return np.array([e.population / kept[e.stratum] for e in entries])


@dataclass(frozen=True)
class Outcome:
    predicted: str | None  # uuid à droite du lien proposé
    linked: bool
    correct_link: bool
    wrong_link: bool
    missed: bool
    correct: bool  # bien traitée
    unseen: bool  # lien vers une entrée absente des candidates étiquetées


def outcome(entry: GoldEntry, predicted: str | None) -> Outcome:
    correct_link = predicted is not None and predicted in entry.answers
    return Outcome(
        predicted=predicted,
        linked=predicted is not None,
        correct_link=correct_link,
        wrong_link=predicted is not None and not correct_link,
        missed=bool(entry.answers) and not correct_link,
        correct=correct_link or (predicted is None and not entry.answers),
        unseen=predicted is not None and predicted not in entry.texts,
    )


def indicators(entries: list[GoldEntry], outcomes: list[Outcome]) -> np.ndarray:
    """Matrice (entrées, 4) : lien, lien juste, a une correspondante, bien traitée."""
    return np.array([[o.linked, o.correct_link, bool(e.answers), o.correct] for e, o in zip(entries, outcomes)], dtype=np.float64).reshape(
        -1, 4
    )


def ratios(totals: np.ndarray, total_weight: np.ndarray) -> np.ndarray:
    """Précision, rappel, exactitude à partir des totaux pondérés (…, 4)."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.stack([totals[..., 1] / totals[..., 0], totals[..., 1] / totals[..., 2], totals[..., 3] / total_weight], axis=-1)


def stratified_bootstrap(entries: list[GoldEntry], n_samples: int, seed: int) -> np.ndarray:
    """Poids (échantillons, entrées) : rééchantillonnage avec remise dans chaque strate."""
    rng = np.random.default_rng(seed)
    weights = np.zeros((n_samples, len(entries)))
    base = entry_weights(entries)
    by_stratum: dict[str, list[int]] = defaultdict(list)
    for i, entry in enumerate(entries):
        by_stratum[entry.stratum].append(i)
    for members in by_stratum.values():
        counts = rng.multinomial(len(members), np.full(len(members), 1 / len(members)), size=n_samples)
        weights[:, members] = counts * base[members]
    return weights


@dataclass
class Estimate:
    point: np.ndarray  # (3,) précision, rappel, exactitude
    samples: np.ndarray  # (bootstrap, 3)
    links: float  # liens estimés dans l'annuaire
    wrong: float  # liens faux estimés
    missed: float  # entrées manquées estimées
    counts: tuple[int, int, int]  # effectif de chaque mesure : liens, entrées avec correspondante, entrées
    effective: tuple[float, float, float]  # idem, effectifs efficaces (poids inégaux)

    def interval(self, k: int) -> tuple[float, float]:
        """Intervalle à 95 % de la mesure `k` (ordre de `METRICS`)."""
        share = float(self.point[k])
        return boundary_interval(share, self.effective[k]) if share in (0.0, 1.0) else interval(self.samples[:, k])


def estimate(entries: list[GoldEntry], outcomes: list[Outcome], bootstrap: np.ndarray) -> Estimate:
    matrix = indicators(entries, outcomes)
    weights = entry_weights(entries)
    totals = weights @ matrix
    bases = [matrix[:, 0] > 0, matrix[:, 2] > 0, np.ones(len(entries), dtype=bool)]  # dénominateur de chaque mesure
    samples = ratios(bootstrap @ matrix, bootstrap.sum(axis=1))
    return Estimate(
        point=ratios(totals, weights.sum()),
        samples=samples,
        links=float(totals[0]),
        wrong=float(weights @ np.array([o.wrong_link for o in outcomes], dtype=np.float64)),
        missed=float(weights @ np.array([o.missed for o in outcomes], dtype=np.float64)),
        counts=tuple(int(base.sum()) for base in bases),
        effective=tuple(effective_size(weights[base]) for base in bases),
    )


def predicted_links(path: Path) -> dict[str, str]:
    return {link.left_uuid: link.right_uuid for link in read_links(path)}


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "gold",
        type=Path,
        help="Gold étiqueté (data/alignment/<gauche>__<droite>.gold-entrees.csv) ou ensemble validé (….silver-entrees.csv).",
    )
    parser.add_argument("-o", "--output", type=Path, default=None, help=f"Rapport (défaut : {REPORT_DIR}/<paire>.entrees.md).")
    fine = fine_tuning(parser)
    fine.add_argument("--bootstrap", type=int, default=2000, help="Rééchantillonnages bootstrap (défaut : 2000).")
    fine.add_argument("--seed", type=int, default=0, help="Graine du bootstrap (défaut : 0).")


def metrics_section(title: str, entries: list[GoldEntry], outcomes: dict[str, list[Outcome]], args: argparse.Namespace) -> list[str]:
    """Mesures pondérées de chaque méthode, puis écart splink − nw (apparié)."""
    bootstrap = stratified_bootstrap(entries, args.bootstrap, args.seed)
    estimates = {name: estimate(entries, outcomes[name], bootstrap) for name in outcomes}
    rows = [
        [
            name,
            *(fmt_ci(e.point[k], e.interval(k)) for k in range(3)),
            " / ".join(f"{n} ({size:.0f})" for n, size in zip(e.counts, e.effective)),
            f"{e.links:.0f}",
            f"{e.wrong:.0f}",
            f"{e.missed:.0f}",
        ]
        for name, e in estimates.items()
    ]
    lines = [
        f"## {title}",
        "",
        f"{len(entries)} entrées, représentant {entry_weights(entries).sum():.0f} entrées de gauche ; "
        f"dont {sum(1 for e in entries if e.answers)} avec une correspondante.",
        "",
        md_table(["méthode", *METRICS, "effectifs (efficaces)", "liens (est.)", "liens faux (est.)", "manquées (est.)"], rows),
        "",
        "Effectifs : liens / entrées avec correspondante / entrées de l'échantillon, sur lesquels reposent les trois mesures ; "
        "entre parenthèses, l'effectif efficace, plus petit quand quelques entrées pèsent beaucoup.",
    ]
    if {"nw", "splink"} <= estimates.keys():
        nw, splink = estimates["nw"], estimates["splink"]
        delta = splink.samples - nw.samples
        cells = [fmt_delta(splink.point[k] - nw.point[k], interval(delta[:, k])) for k in range(3)]
        lines += [
            "",
            "Écart splink − nw (bootstrap ; ▲ / ▼ : intervalle qui exclut zéro ; trop étroit si une méthode est à 1.000) :",
            "",
            md_table(["", *METRICS], [["splink − nw", *cells]]),
        ]
    return lines + [""]


def stratum_table(entries: list[GoldEntry], outcomes: dict[str, list[Outcome]]) -> str:
    """Effectifs bruts par strate : liens justes / faux et manquées de chaque méthode."""
    order = list(dict.fromkeys(e.stratum for e in sorted(entries, key=lambda e: e.disagreement)))
    rows = []
    for stratum in order:
        members = [i for i, e in enumerate(entries) if e.stratum == stratum]
        cells = [stratum, str(len(members)), str(sum(1 for i in members if entries[i].answers))]
        for name in outcomes:
            got = [outcomes[name][i] for i in members]
            cells += [
                f"{sum(o.correct_link for o in got)} / {sum(o.wrong_link for o in got)} / {sum(o.missed for o in got)}",
                f"{sum(o.correct for o in got) / len(got):.2f}",
            ]
        rows.append(cells)
    headers = ["strate", "entrées", "avec corresp."]
    for name in outcomes:
        headers += [f"{name} justes / faux / manquées", f"{name} exactitude"]
    return md_table(headers, rows)


def disagreement_lines(entries: list[GoldEntry], outcomes: dict[str, list[Outcome]]) -> list[str]:
    members = [i for i, e in enumerate(entries) if e.disagreement]
    if not members or not {"nw", "splink"} <= outcomes.keys():
        return []
    verdict = Counter()
    for i in members:
        nw, splink = outcomes["nw"][i].correct, outcomes["splink"][i].correct
        verdict["mêmes liens aujourd'hui" if outcomes["nw"][i].predicted == outcomes["splink"][i].predicted else (nw, splink)] += 1
    labels = {
        (True, False): "nw juste, splink faux",
        (False, True): "splink juste, nw faux",
        (False, False): "toutes deux fausses",
        (True, True): "toutes deux justes",
    }
    weight = entries[members[0]].population / len(members)
    rows = [[labels.get(key, key), str(count), f"{count * weight:.0f}"] for key, count in verdict.most_common()]
    return [
        "## Désaccords nw / splink",
        "",
        f"{len(members)} entrées tirées parmi celles où les deux méthodes ne donnaient pas le même lien au tirage "
        f"(chacune en représente {weight:.1f}). Les deux méthodes ne peuvent être toutes deux justes "
        "que si l'entrée a plusieurs bonnes réponses.",
        "",
        md_table(["verdict", "entrées", "entrées (est.)"], rows),
        "",
    ]


def error_lines(entries: list[GoldEntry], outcomes: dict[str, list[Outcome]]) -> list[str]:
    """Entrées mal traitées par chaque méthode, pour les relire."""
    lines = ["## Entrées mal traitées", ""]
    for name, got in outcomes.items():
        rows = []
        for entry, o in zip(entries, got):
            if o.correct:
                continue
            proposed = "—" if o.predicted is None else ("(hors des candidates)" if o.unseen else entry.texts[o.predicted])
            expected = " ‖ ".join(entry.texts[u] for u in sorted(entry.answers)) or "aucune"
            rows.append(
                [
                    entry.n,
                    entry.stratum,
                    "" if entry.certain else "incertaine",
                    md_code(entry.text, 60),
                    md_code(proposed, 60),
                    md_code(expected, 60),
                ]
            )
        lines += [
            f"### {name} ({len(rows)})",
            "",
            md_table(["n", "strate", "étiquette", "gauche", "lien proposé", "attendu"], rows, align="rlllll"),
            "",
        ]
    return lines


def run(args: argparse.Namespace) -> None:
    pair = pair_of_file(args.gold)
    entries, excluded = parse_gold(read_csv(args.gold)[1])
    if not entries:
        raise CommandError(f"aucune entrée étiquetée dans {args.gold}")
    paths = {name: require_file(pair.output(suffix)) for name, suffix in METHODS.items()}
    paths |= {name: pair.output(suffix) for name, suffix in OPTIONAL_METHODS.items() if pair.output(suffix).exists()}
    links = {name: predicted_links(path) for name, path in paths.items()}
    outcomes = {name: [outcome(e, links[name].get(e.uuid)) for e in entries] for name in paths}

    sampled = [e for e in entries if not e.disagreement]
    sampled_outcomes = {name: [o for e, o in zip(entries, got) if not e.disagreement] for name, got in outcomes.items()}
    certain = [i for i, e in enumerate(sampled) if e.certain]
    certain_outcomes = {name: [got[i] for i in certain] for name, got in sampled_outcomes.items()}
    unseen = sorted({(e.n, name) for name, got in outcomes.items() for e, o in zip(entries, got) if o.unseen}, key=lambda t: int(t[0]))

    kind = next((kind for kind in ("silver-entrees", "machine-entrees") if args.gold.name.endswith(f".{kind}.csv")), "entrees")
    report = [
        f"# Audit des alignements sur le gold des entrées — {pair.left} ⟷ {pair.right}",
        "",
        f"Gold : `{args.gold}` ({len(entries)} entrées étiquetées, {len(excluded)} exclues). "
        + " ; ".join(f"{name} : `{path}` ({len(links[name])} liens, sans patch)" for name, path in paths.items())
        + f". IC 95 % : {args.bootstrap} rééchantillonnages bootstrap stratifiés (graine {args.seed}).",
        "",
        "Lien juste : vers une candidate marquée `x` (une parmi plusieurs suffit). Précision = liens justes / liens ; "
        "rappel = liens justes / entrées avec correspondante ; exactitude = entrées bien traitées / entrées. "
        "Mesures estimées sur l'annuaire de gauche à partir des strates (les entrées sans rubrique sont hors champ).",
        "",
    ]
    if kind == "machine-entrees":
        report += [
            "**Étiquettes posées par une machine, pas encore validées par un humain** : estimations provisoires, à ne pas citer "
            "comme une mesure de la qualité.",
            "",
        ]
    if excluded:
        report += ["Exclues : " + " ; ".join(f"n {row['n']} {md_code(row['texte'], 40)}" for row in excluded) + ".", ""]
    if unseen:
        report += [
            "**À vérifier** : liens vers une entrée absente des candidates étiquetées (sortie modifiée depuis le tirage), "
            "comptés faux : " + ", ".join(f"n {n} ({name})" for n, name in unseen) + ".",
            "",
        ]
    report += metrics_section("Ensemble des strates", sampled, sampled_outcomes, args)
    report += metrics_section("Sans les étiquettes incertaines", [sampled[i] for i in certain], certain_outcomes, args)
    report += ["## Par strate (effectifs bruts)", "", stratum_table(entries, outcomes), ""]
    report += disagreement_lines(entries, outcomes)
    report += error_lines(entries, outcomes)

    output = args.output or REPORT_DIR / f"{pair.name}.{kind}.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(report), encoding="utf-8")
    console.print(f"[bold green]✅ Rapport :[/bold green] [yellow]{output}[/yellow]")
