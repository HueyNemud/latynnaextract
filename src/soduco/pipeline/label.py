"""Étape 2 · annotation interactive des lignes par apprentissage actif (CRF)
(`<document>.lines.json` → `<document>.labeled.json`).

Part d'un CRF appris sur les plages déjà corrigées, propose des lignes à
l'humain, réentraîne le CRF après chaque réponse et exporte une copie du JSON
où chaque ligne porte sa classe et sa provenance.
La session (`<document>.label-session.json`) est enregistrée après chaque
action et se reprend en relançant la commande ; le JSON annoté est exporté à
chaque arrêt (pas de `--apply` : annoter est déjà une action explicite).
Ce module ne contient que l'interface ; le moteur est dans `soduco.crf`.
"""

import argparse
import json
from collections.abc import Mapping, Sequence
from enum import Enum, auto
from pathlib import Path

from rich.markup import escape
from rich.padding import Padding
from rich.progress_bar import ProgressBar
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from soduco import paths
from soduco.command import CommandError, Writes, add_folder_argument, console, fine_tuning, require_input, require_ranges
from soduco.crf.active_learning import (
    ActiveCRF,
    AnnotationHistory,
    LabelTimestamps,
    load_json_lines,
    parse_label_timestamps,
    validate_annotation_history,
    validate_labels,
)
from soduco.crf.features import extract_features_from_context
from soduco.crf.labels import AnnotationLabel
from soduco.crf.model import LearnedSegments, learned_segments
from soduco.crf.silver import load_silver_document
from soduco.paths import (
    LABEL_SESSION,
    LABELED,
    LINES,
    LINES_CSV,
    curation_patch,
    discover,
    document_name,
    range_document,
)

# (touche, classe, sens affiché), dans l'ordre de l'écran.
LABEL_CHOICES = (
    ("1", AnnotationLabel.BENTRY.value, "début d'une entrée"),
    ("2", AnnotationLabel.IENTRY.value, "suite de l'entrée"),
    ("3", AnnotationLabel.SUBENTRY.value, "ligne rattachée à l'entrée"),
    ("4", AnnotationLabel.BTITLE.value, "début d'un titre"),
    ("5", AnnotationLabel.ITITLE.value, "suite du titre"),
    ("0", AnnotationLabel.OOS.value, "ni entrée ni titre"),
    ("6", AnnotationLabel.UNK.value, "je ne sais pas"),
)
LABEL_KEYS = {key: label for key, label, _ in LABEL_CHOICES}
LABEL_STYLES = {
    AnnotationLabel.BENTRY.value: "green",
    AnnotationLabel.IENTRY.value: "green",
    AnnotationLabel.SUBENTRY.value: "green",
    AnnotationLabel.BTITLE.value: "magenta",
    AnnotationLabel.ITITLE.value: "magenta",
    AnnotationLabel.OOS.value: "bright_black",
    AnnotationLabel.UNK.value: "yellow",
}
LABEL_WIDTH = max(len(label) for label in LABEL_STYLES)
MIN_SHOWN_PROBABILITY = 0.01
SCREEN_ROWS_OUTSIDE_CONTEXT = 18  # en-tête, choix et question : le reste de l'écran montre le contexte
SESSION_VERSION = 2


# ----------------------------------------------------------------------
# Écran
# ----------------------------------------------------------------------
def _header(crf: ActiveCRF, target_idx: int) -> Table:
    """Page courante, barre d'avancement et nombre de lignes annotées, sur une ligne."""
    annotated, total = crf.annotated_count, len(crf.lines)
    header = Table.grid(padding=(0, 2))
    header.add_row(
        Text(f"Page {crf.records[target_idx].page_index}", style="bold"),
        ProgressBar(total=total, completed=annotated, width=30),
        Text(f"{annotated} / {total} lignes annotées", style="dim"),
    )
    return header


def _context(crf: ActiveCRF, block_indices: list[int], current: int, answers: Mapping[int, str]) -> Table:
    """Lignes voisines avec leur classe humaine ; `▶` désigne la ligne à classer, `•` l'autre ligne proposée.
    Les lignes proposées sont montrées en entier, leurs voisines coupées à la largeur de l'écran."""
    margin = min(8, max(2, (console.height - SCREEN_ROWS_OUTSIDE_CONTEXT - len(block_indices)) // 2))
    start = max(0, block_indices[0] - margin)
    end = min(len(crf.lines), block_indices[-1] + margin + 1)

    number_width = len(str(len(crf.lines)))
    text_width = max(20, console.width - (1 + number_width + LABEL_WIDTH + 3))  # 3 : une espace entre les colonnes
    table = Table.grid(padding=(0, 1))
    table.add_column(width=1, no_wrap=True)
    table.add_column(width=number_width, justify="right", style="dim", no_wrap=True)
    table.add_column(width=LABEL_WIDTH, no_wrap=True)
    table.add_column(width=text_width)
    for index in range(start, end):
        if index > start and crf.page_positions[index] != crf.page_positions[index - 1]:
            table.add_row("", "", "", Text(f"── page {crf.records[index].page_index} ──", style="blue"))
        label = answers.get(index) or crf.labels[index] or ""
        if index == current:
            marker, style = "▶", "bold reverse"
        elif index in block_indices:
            marker, style = "•", "bold"
        else:
            marker, style = "", "dim"
        text = Text(crf.lines[index], style=style)
        if index not in block_indices:
            text.truncate(text_width, overflow="ellipsis")
        table.add_row(
            Text(marker, style="bold cyan"),
            str(crf.source_row_numbers[index]),
            Text(label, style=LABEL_STYLES.get(label, "")),
            text,
        )
    return table


def _choices(crf: ActiveCRF, current: int) -> Table:
    """Touches, classes et avis du modèle sur la ligne à classer (rien avant son premier entraînement)."""
    probabilities = crf.get_marginals(current)
    best = max(probabilities.values())
    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold cyan")
    table.add_column(no_wrap=True)
    table.add_column()
    table.add_column(justify="right", no_wrap=True)
    for key, label, meaning in LABEL_CHOICES:
        probability = probabilities[label]
        shown = f"{probability:.0%}" if probability >= MIN_SHOWN_PROBABILITY else ""
        table.add_row(key, Text(label, style=LABEL_STYLES[label]), meaning, Text(shown, style="bold" if probability == best else "dim"))
    return table


def display_screen(crf: ActiveCRF, block_indices: list[int], current: int, answers: Mapping[int, str], message: str = "") -> None:
    """Écran d'une question : avancement, contexte, choix possibles, puis le résultat de l'action précédente."""
    console.clear()
    console.print(_header(crf, current))
    console.print(Rule(style="dim"))
    console.print(_context(crf, block_indices, current, answers))
    console.print(Rule(style="dim"))
    console.print(Padding(_choices(crf, current), (0, 0, 1, 2)))
    console.print(
        "  [bold cyan]u[/bold cyan] annuler   [bold cyan]p[/bold cyan] reste de la page en OUT OF SCOPE"
        "   [bold cyan]q[/bold cyan] enregistrer et quitter"
    )
    console.print(message)


# ----------------------------------------------------------------------
# Session et commande
# ----------------------------------------------------------------------
DESCRIPTION = """Étape 2 · annotation interactive des lignes d'une plage (<document>.lines.json → <document>.labeled.json).

L'annotateur montre les lignes dans leur contexte et demande leur classe ; on répond par une touche,
puis Entrée. Les touches, leur sens et l'avis du modèle sont affichés à l'écran. Le modèle (CRF)
part de ce qu'il a appris sur les plages déjà corrigées, réapprend à mesure des réponses (2 à 3 s
chaque fois) et classe les autres lignes.
La session est enregistrée après chaque réponse et reprend où on s'est arrêté ; le fichier annoté est
écrit à chaque arrêt (pas d'option --apply). Conventions : docs/guide_annotation_lignes.md."""


def add_arguments(parser: argparse.ArgumentParser) -> None:
    add_folder_argument(
        parser, "La plage à annoter, annuaires/<volume>/<première page>-<dernière page> (ou un volume qui n'a qu'une plage)."
    )
    parser.add_argument("--reset-session", action="store_true", help="Ignore une session existante et démarre une nouvelle annotation.")
    fine_tuning(parser).add_argument(
        "--seed-size", type=int, default=12, help="Sans plage déjà corrigée : nombre de lignes variées à annoter d'abord (défaut : 12)."
    )


def corrected_ranges(document: str) -> list[str]:
    """Documents des autres plages dont la table des lignes a été corrigée à la main."""
    tables = [path for path in discover(paths.ANNUAIRES_DIR, LINES_CSV) if curation_patch(path, "lines").exists()]
    return [name for name in map(document_name, tables) if name != document]


def learn_from(documents: list[str]) -> LearnedSegments:
    """Lignes et classes corrigées de ces documents, prêtes pour le CRF ; ceux qui n'existent plus sont ignorés."""
    tables = [path for path in discover(paths.ANNUAIRES_DIR, LINES_CSV) if document_name(path) in set(documents)]
    try:
        corrected = [load_silver_document(path) for path in tables]
    except ValueError as error:
        raise CommandError(f"plage déjà corrigée, illisible : {error}") from error
    return learned_segments((extract_features_from_context(document.context), document.gold) for document in corrected)


def load_session_state(
    session_path: Path, document_hash: str
) -> tuple[list[str | None], AnnotationHistory | None, LabelTimestamps, list[str]] | None:
    """(classes, historique, horodatages, documents dont le modèle est parti) d'une session enregistrée, None sans session ;
    ValueError si elle porte sur un autre `.lines.json` ou si elle est mal formée."""
    if not session_path.exists():
        return None
    session = json.loads(session_path.read_text(encoding="utf-8"))
    if session.get("document_hash") != document_hash:
        raise ValueError(
            "elle porte sur une autre version du fichier de lignes (contenu du .lines.json modifié depuis) ; "
            "--reset-session recommence l'annotation, sans les annotations de cette session."
        )
    labels = session.get("labels")
    if not isinstance(labels, list):
        raise ValueError("La session ne contient pas de liste de labels valide.")
    annotated_indices = validate_labels(labels)
    annotation_history = session.get("annotation_history")
    if annotation_history is not None:
        if not isinstance(annotation_history, list):
            raise ValueError("La session ne contient pas d'historique d'annotation valide.")
        validate_annotation_history(annotation_history, annotated_indices)
    label_timestamps = parse_label_timestamps(session.get("label_timestamps") or {}, annotated_indices)
    return labels, annotation_history, label_timestamps, session.get("learned_from") or []


def save_session(session_path: Path, document_hash: str, crf: ActiveCRF, learned_from: Sequence[str] = ()) -> None:
    session_path.write_text(
        json.dumps(
            {
                "version": SESSION_VERSION,
                "document_hash": document_hash,
                "learned_from": list(learned_from),
                "source_rows": crf.source_row_numbers,
                "labels": crf.labels,
                "annotation_history": crf.annotation_history,
                "label_timestamps": {str(index): timestamp for index, timestamp in crf.label_timestamps.items()},
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


class _Control(Enum):
    """Touches de contrôle (arrêter, annuler, page hors champ), par opposition aux classes."""

    STOP = auto()
    UNDO = auto()
    SKIP_PAGE = auto()


CONTROL_KEYS = {"u": _Control.UNDO, "p": _Control.SKIP_PAGE, "q": _Control.STOP}


def _prompt_label(crf: ActiveCRF, index: int) -> str | _Control:
    """Classe donnée par l'humain pour une ligne, ou une touche de contrôle.
    Une touche inconnue repose la question ; Ctrl-C et Ctrl-D arrêtent comme `q`."""
    while True:
        console.print(f"[bold]Classe de la ligne {crf.source_row_numbers[index]} ?[/bold] ", end="")
        try:
            choice = input().strip().lower()
        except (EOFError, KeyboardInterrupt):
            console.print()
            return _Control.STOP
        if choice in CONTROL_KEYS:
            return CONTROL_KEYS[choice]
        if choice in LABEL_KEYS:
            return LABEL_KEYS[choice]
        console.print(f"[yellow]« {escape(choice)} » n'est pas une touche : {', '.join((*LABEL_KEYS, *CONTROL_KEYS))}.[/yellow]")


def _collect_block_labels(crf: ActiveCRF, block_indices: list[int], message: str = "") -> dict[int, str] | _Control:
    """Classes données aux lignes d'un bloc, ou une touche de contrôle.

    `u` annule la dernière saisie du bloc et la redemande ; sur un bloc encore
    vide, il est rendu à l'appelant, qui annule la dernière ligne validée.
    `p` est rendu aussitôt (la page entière passe hors champ, saisies du bloc
    comprises).
    """
    answers: dict[int, str] = {}
    while len(answers) < len(block_indices):
        index = block_indices[len(answers)]
        display_screen(crf, block_indices, index, answers, message)
        label = _prompt_label(crf, index)
        if label is _Control.UNDO and answers:
            undone_index, _ = answers.popitem()
            message = f"[green]Réponse annulée pour la ligne {crf.source_row_numbers[undone_index]}.[/green]"
        elif isinstance(label, _Control):
            return label
        else:
            answers[index] = label
            message = ""
    return answers


def annotate_interactively(crf: ActiveCRF, session_path: Path, document_hash: str, learned_from: Sequence[str] = ()) -> None:
    """Boucle d'annotation humaine jusqu'à épuisement des lignes ou arrêt manuel."""
    reoffer_index: int | None = None
    message = ""
    while True:
        selection = crf.next_block(preferred_index=reoffer_index)
        if selection is None:
            console.print("\n[bold green]Toutes les lignes sont annotées.[/bold green]")
            return
        target_idx, block_indices = selection
        outcome = _collect_block_labels(crf, block_indices, message)
        reoffer_index = None

        if outcome is _Control.STOP:
            return
        if outcome is _Control.SKIP_PAGE:
            skipped = crf.mark_page_out_of_scope(crf.records[target_idx].page_pos)
            message = f"[green]Page {crf.records[target_idx].page_index} : {len(skipped)} ligne(s) en OUT OF SCOPE.[/green]"
        elif outcome is _Control.UNDO:
            reoffer_index = crf.undo_last_label()
            if reoffer_index is None:
                message = "[yellow]Rien à annuler.[/yellow]"
                continue
            message = f"[green]Réponse annulée pour la ligne {crf.source_row_numbers[reoffer_index]}.[/green]"
        else:
            crf.set_labels(outcome)
            message = ""
        save_session(session_path, document_hash, crf, learned_from)


def run(args: argparse.Namespace) -> None:
    ranges = require_ranges(args.folder)
    if len(ranges) > 1:
        raise CommandError(f"label annote une plage à la fois ; plages de ce volume : {', '.join(r.name for r in ranges)}.")
    range_dir = ranges[0]
    input_path = require_input(range_dir, LINES, "extract")
    if args.seed_size < 1:
        raise CommandError("--seed-size doit être supérieur à zéro.")
    try:
        records, raw_document, document_hash = load_json_lines(input_path)
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as error:
        raise CommandError(f"JSON {input_path} : {error}") from error
    if not records:
        console.print("[yellow]Le JSON ne contient pas de lignes Markdown annotables.[/yellow]")
        return

    session_path = range_document(range_dir, LABEL_SESSION)
    output_path = range_document(range_dir, LABELED)
    writes = Writes(apply=True)  # export à la fin de la session, sans --apply (voir la docstring du module)
    saved_session = None
    if not args.reset_session:
        try:
            saved_session = load_session_state(session_path, document_hash)
        except (json.JSONDecodeError, ValueError) as error:
            raise CommandError(f"session {session_path} : {error}") from error
    # Une session reprise garde les plages dont son modèle est parti : une plage corrigée depuis ne déplace pas ses classes.
    learned_from = saved_session[3] if saved_session else corrected_ranges(document_name(input_path))
    if learned_from:
        console.print(f"Apprentissage sur {len(learned_from)} plage(s) déjà corrigée(s)…")
    crf = ActiveCRF(records, raw_document, seed_size=args.seed_size, learned=learn_from(learned_from))
    if saved_session:
        crf.restore_labels(*saved_session[:3])
        console.print(f"[green]Session reprise : {crf.annotated_count} annotations chargées.[/green]")

    try:
        annotate_interactively(crf, session_path, document_hash, learned_from)
        writes.add(output_path, lambda: crf.export_json(output_path))
        console.print(f"{len(crf.lines)} lignes, session : [yellow]{session_path}[/yellow]")
        writes.finish(console)
    finally:
        crf.close()
