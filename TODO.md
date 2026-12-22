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
- [ ] `data/lines/lecture_directe.machine.csv` : 20 désaccords entre la chaîne
  et une lecture directe de quatre pages (colonne `verdict`).

## Un second lecteur pour repérer les erreurs d'OCR

Sur quatre pages (324 entrées), les désaccords entre la chaîne et une lecture
directe par un grand modèle contiennent les 16 erreurs de lecture connues.
`douteuse` en signale 12, en 53 lignes. Deux modèles ouverts qui tournent sur
place, Gemma 4 12B et Qwen 3.8 27B, les signalent toutes les 16 : en 29 entrées
si l'on ne garde que celles que les deux contestent (`docs/pipeline.md`, « Un
second lecteur local »).

- [ ] Le mesurer sur quelques dizaines de pages relues par un humain, avant
  d'ajouter une colonne à la table des lignes. Une erreur commune à tous les
  lecteurs reste invisible.

## Qualificatifs du nom encore balisés en DESC

`reports/ner/qualificatifs-en-DESC.csv` : 30 entrées (27 de l'an XIII, une de
chacun des trois autres volumes) où « (le baron de) », « (de) (Ve.) »… est
balisé en DESC, contre le guide d'annotation NER. Souvent, la parenthèse suivante
est bien une fonction : il faut couper en deux.

- [ ] Les corriger dans le `.ner.csv`.
- [ ] Au prochain entraînement, refaire d'abord `data/ner/train.ls.json` : il
  contient encore l'ancien balisage de 9 des 55 entrées « (de) » / « (ve.) » de
  l'an XIII corrigées le 22 décembre 2026.

## Entraînement NER : exemples des volumes non corrigés

`data/ner/train-autres-volumes.ls.json` (an VI, 1809, 1824) vient de l'ancien
jeu, relu seulement en partie. Dès que l'un de ces volumes est corrigé, retirer
ses entrées de ce fichier et refaire le modèle (`docs/pipeline.md`, étape 5).
Aucun gold ne couvre ces volumes : en étiqueter quelques dizaines d'entrées avant
de les traiter.

## Part des entrées qui restent d'une édition à l'autre

`align splink` la sous-estime (0,54 au lieu de 0,59 à 0,65 sur an XIII →
1807). Un modèle qui impose « au plus une correspondante » l'estime mieux
(0,60) : `docs/alignement_probabiliste.md`, § 9. À reprendre le jour où l'on
publiera des taux de maintien ou de départ.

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
