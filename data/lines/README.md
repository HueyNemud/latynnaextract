# Lignes relues à l'aveugle

**Étiquettes posées par un modèle de langue (Claude) le 2026-12-21, en attente
de validation humaine.** Ce n'est pas un gold.

- `ocr.machine.csv` : texte de l'OCR comparé au scan (`lu`, `verdict`).
- `classes.machine.csv` : classe de la ligne (`classe_lue`).
- `lecture_directe.machine.csv` (2026-12-22) : quatre pages tirées au sort, une
  par volume, lues directement sur l'image par Claude Opus 5.6 sans voir la
  sortie de la chaîne (324 entrées). Seuls les 20 désaccords de lecture sont
  listés ; `verdict` = la lecture qui a raison, jugée sur l'image agrandie par
  le même modèle (`directe`, `chaîne` ou `indécidable`).

Tirage, colonnes et résultats : `docs/pipeline.md`, « Contrôle par relecture à
l'aveugle ». Un fichier `*.machine-entrees.csv` de `data/alignment/` a le même
statut.
