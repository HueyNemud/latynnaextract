# À faire

## Valider les étiquettes posées par Claude

**Faites par un modèle de langue (Claude) le 2026-12-21, en attente de
validation humaine.** D'ici là, ne pas citer les mesures qui en viennent comme
une évaluation.

- [ ] `data/alignment/1803-1804_BNF-bpt6k124554j-LaTynnaAnXII__1804-1805_BNF-bpt6k62915570-LaTynnaAnXIII.machine-entrees.csv` :
  148 entrées, en commençant par les 27 dont la certitude est `incertain`.
  Une fois validé, le renommer `….gold-entrees.csv`.
- [ ] `data/lines/ocr.machine.csv` : 240 lignes relues sur le scan (colonnes
  `lu` et `verdict`) ; elles fondent le seuil `douteuse`.
- [ ] `data/lines/classes.machine.csv` : 128 lignes (colonne `classe_lue`).

## Seuil `douteuse`

Fixé à 0,7 pour latynna-v4 (`docs/pipeline.md`, « Contrôle par relecture à
l'aveugle »). Pour relire peu de lignes, trier la table des lignes sur
`confiance` et commencer par les plus basses. À refaire à chaque nouveau
modèle d'OCR.

## Accolades : ce qui reste

Le livrable d'un volume (étape 6) déplie les groupes à accolade : chaque
personne y hérite du texte commun (`docs/format_export.md`). Restent à
traiter :

- le `.ner.csv`, l'alignement de deux éditions et la jointure, qui voient
  encore un groupe comme une seule entrée ;
- l'annotation des lignes : le modèle (CRF) ne tient pas compte des signes
  `{` et `}`, et les lignes d'un groupe se classent à la main (`B-ENTRY`
  puis `SUB-ENTRY`).

La forme des accolades écrites par l'OCR est décrite dans `docs/soduco.md`
du projet `../finetuning_chandra_for_directories`.

## Enregistrer le nom des modèles

Les sorties de l'OCR (étape 0) et du NER (étape 5) ne notent pas le modèle
qui les a produites ; la provenance du livrable ne peut donc pas le donner
(`docs/format_export.md`, « Limites connues »).
