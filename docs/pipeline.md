# Documentation technique de la chaîne

Référence pour faire évoluer la chaîne : fichiers, étapes, règles de
conception et code. L'installation et la vue d'ensemble sont dans le
[README](../README.md) ; le pas-à-pas d'un annuaire, côté humain, dans
[`guide_traitement.md`](guide_traitement.md). Chaque commande détaille ses
options : `uv run soduco <commande> --help`.

## Sommaire

- [Fichiers et conventions](#fichiers-et-conventions)
- [Corrections humaines rejouables](#corrections-humaines-rejouables--soducocurationpy)
- [Étape 0 — OCR](#étape-0--ocr--soduco-ocr)
- [Étape 1 — Lignes](#étape-1--lignes--soduco-extract)
- [Étape 2 — Annotation des lignes](#étape-2--annotation-des-lignes--soduco-label)
- [Étape 3 — Table des lignes](#étape-3--table-des-lignes--soduco-tabulate)
- [Étape 4 — Entités et arbre des titres](#étape-4--entités-et-arbre-des-titres--soduco-assemble)
- [Étape 5 — Empans SUBJ / DESC / ADDR](#étape-5--empans-subj--desc--addr)
- [Étape 6 — Livrable du volume](#étape-6--livrable-du-volume--soduco-export)
- [Étapes 7 et 8 — Alignement de deux éditions](#étapes-7-et-8--alignement-de-deux-éditions)
- [Étape 9 — Géocodage des adresses](#étape-9--géocodage-des-adresses--soduco-locate)
- [Audit du CRF](#audit-du-crf--soduco-audit-crf)
- [Contrôle par relecture à l'aveugle](#contrôle-par-relecture-à-laveugle)
- [Organisation du code](#organisation-du-code)

## Fichiers et conventions

Un **volume** (un annuaire) a son dossier `annuaires/<volume>/` (hors git),
avec son PDF complet. Le PDF est traité par **plages de pages**, chacune
dans un sous-dossier `<première page>-<dernière page>` (pages du PDF,
comptées à partir de 1). Une plage est un **document**, `<volume>.<plage>` ;
chaque étape écrit à côté de son entrée `<document><suffixe>`. Ces noms sont
définis en un seul endroit, `src/soduco/paths.py`.

```text
annuaires/
├── 1808_AD75-PER292/
│   ├── 1808_AD75-PER292.pdf                  PDF du volume
│   ├── 7-186/                                une plage (pages 7 à 186 du PDF)
│   │   ├── 1808_AD75-PER292.7-186.ocr.json   0 · ocr
│   │   ├── ….lines.json                      1 · extract
│   │   ├── ….labeled.json                    2 · label (+ ….label-session.json)
│   │   ├── ….lines.csv                       3 · tabulate (corrigé à la main)
│   │   ├── ….entities.csv                    4 · assemble (+ ….entities.report.txt)
│   │   └── ….ner.csv                         5 · tag (corrigé à la main)
│   ├── 1808_AD75-PER292.document.json        6 · export (+ .structure.json, .export.report.txt)
│   ├── 1808_AD75-PER292.locations.geojson    9 · locate (facultatif)
└── alignments/                               7 · align, 8 · join : <A>__<B>.nw.csv, .dedupe.csv, .csv, ….join.csv
data/                                         décisions humaines, versionnées
├── curation/<document>.lines.patch.csv       3 · corrections des lignes
├── curation/<document>.ner.patch.csv         5 · corrections NER
├── alignment/<A>__<B>.sections.csv           7 · patch des rubriques
├── alignment/<A>__<B>.patch.csv              7 · patch des entrées
├── alignment/<A>__<B>.training.json          7 · paires étiquetées pour Dedupe
├── alignment/<A>__<B>.gold-inversions.csv    gold de l'alignement
├── alignment/<A>__<B>.gold-entrees.csv       gold des entrées (+ .silver-entrees.csv, .machine-entrees.csv)
├── lines/ocr.machine.csv, classes.machine.csv, lecture_directe.machine.csv  relectures à l'aveugle
└── ner/gold.ls.json, ner/train.ls.json       gold et jeu d'entraînement NER
reports/crf/, reports/ner/, reports/alignment/   rapports d'audit
models/ner-<date>.gliner-model/               modèles NER (hors git) ; celui de production : `paths.NER_MODEL`
```

**Commandes et arguments.** Tout passe par `soduco` (`uv run soduco`
liste les commandes). Les étapes 1 à 5 prennent une plage ou un volume
entier (toutes ses plages) ; `ocr` et `label`, une plage ; `export` et
`locate`, un volume ; `align`, deux volumes ; `join`, une sortie d'alignement. Chaque
étape trouve son entrée et nomme sa sortie d'après `paths.py` : pas d'option
de chemin. `uv run soduco status [dossier]` montre, par plage, les étapes
faites, absentes ou **périmées** (sortie plus ancienne que son entrée), les
lignes corrigées, les lignes douteuses à relire et les entrées NER
corrigées, la commande à lancer ensuite, puis l'état du livrable du volume
et de son géocodage.

**Simulation par défaut.** Une commande qui écrit des données calcule et
vérifie tout (conflits de curation, lignes orphelines), liste les fichiers
qu'elle écrirait, et n'écrit qu'avec `--apply`, une fois tout vérifié : une
erreur sur la dernière plage d'un volume n'en laisse aucune à moitié écrite.
`--force` passe outre un refus (conflit, orphelin, fichier existant) et
n'écrit lui aussi qu'avec `--apply`. Exceptions : `label` enregistre sa
session à chaque réponse et exporte à chaque arrêt ; `ocr` sans `--apply`
ne lance pas l'OCR ; `train` sans `--apply` convertit les données puis
s'arrête. Audits et viewers n'ont pas `--apply`.

**Messages.** Une erreur dit ce qui a été constaté (où, quoi), jamais une
cause supposée ; les numéros montrés (pages, blocs, lignes, `uid`)
commencent à 1.

## Corrections humaines rejouables : `soduco/curation.py`

Mode d'emploi, avec exemples et messages d'arrêt :
[`guide_curation.md`](guide_curation.md). Le but : pouvoir relancer la
chaîne sur le même OCR (meilleur CRF, nouveau modèle NER…) sans perdre
aucune correction faite à la main.

| Étape | Clé stable | Champs éditables | Patch versionné |
|---|---|---|---|
| 3 · lignes | `cle` | `classe`, `markdown` (+ lignes ajoutées) | `data/curation/<document>.lines.patch.csv` |
| 5 · NER | `uuid` d'entité | `tagged_text`, `parent_uuid` | `data/curation/<document>.ner.patch.csv` |
| 7 · alignement | uuid gauche / droit | paire, entrée seule, `certitude` | `data/alignment/<A>__<B>.patch.csv`, `.sections.csv` |

Aux étapes 3 et 5, le CSV de sortie est à la fois la sortie machine et le
fichier corrigé (tableur, OpenRefine). `corrige = oui` marque une ligne
corrigée ou validée ; `empreinte` est le hash des champs éditables tels que
la machine les a écrits. Chaque exécution fait trois choses, et n'écrit
rien si l'une d'elles échoue :

1. **capture** : les lignes `corrige = oui` du fichier existant réécrivent le
   patch (git en garde l'historique) ;
2. **génération** de la sortie machine ;
3. **application** du patch, qui gagne.

La commande **s'arrête sans rien écrire** et liste les lignes en cause
(`CurationConflict`) dans trois cas : une ligne modifiée sans `corrige = oui`
(son empreinte ne correspond plus), une correction qui ne s'applique plus
(clé disparue, texte d'entité changé en amont, titre parent disparu, classe
vide ou inconnue), une ligne machine effacée ou déplacée. `--force` prend la sortie
machine pour ces lignes et retire du patch les corrections inapplicables
(c'est aussi le moyen d'annuler une correction : vider `corrige`, relancer
avec `--force`) ; `--no-capture` repart du patch sans lire le fichier
existant (après un `git pull`).

Étape 3, opérations sur les lignes :

- **supprimer** : classe `SUPPRIMÉE`, que l'étape 4 ignore ;
- **ajouter** ou **dupliquer** : la ligne reçoit la clé `<clé précédente>+n`
  (`debut+n` avant la première ligne, pour restituer un titre en tête de
  plage) et le patch retient sa place (`apres`) ; elle reprend les colonnes
  de sa voisine, sauf celles que la machine calcule pour chaque ligne
  (`confiance`, `douteuse`, `provenance`, `probability`, `timestamp`) ;
- **déplacer** : `SUPPRIMÉE` sur l'originale, copie sans clé à la bonne
  place (les lignes machine gardent l'ordre de l'OCR).

La **clé** `cle` d'une ligne, calculée à l'étape 1, est le sha1 (12
caractères) de son texte OCR normalisé (NFC, espaces : normalisation figée),
suffixé `~n` à la n-ième occurrence d'un même texte. Elle ne dépend ni de la
page ni du découpage en blocs, au contraire de l'`uid` (`page.bloc.ligne`) ;
elle change quand un nouvel OCR lit la ligne autrement. L'`uuid` d'une
entité (étape 4) dérive du nom du document et de la clé de sa ligne racine :
stable dans les mêmes limites, il change aussi si les plages sont
redécoupées.

Les patchs d'alignement suivent les mêmes règles (le patch gagne ; une
ligne orpheline, dont l'uuid n'existe plus, arrête la commande, sauf
`--force` qui l'ignore). Ils ne sont pas capturés depuis un CSV : on les
écrit à la main, à l'aide du viewer. Les commits de données sont séparés de ceux du code
(préfixe `données:`) ; les commandes ne commitent jamais.

## Étape 0 — OCR : `soduco ocr`

```bash
uv sync --group ocr
uv run latynna serve --detach && uv run latynna serve --wait   # serveur vLLM (machine GPU)
uv run soduco ocr annuaires/<volume>/<plage> --apply
```

L'OCR est fait par **latynna** (Chandra 2 affiné sur ces annuaires, modèle
latynna-v4, servi par vLLM), paquet du projet voisin
`finetuning_chandra_for_directories` (son README décrit le format de
sortie). `<document>.ocr.json` est le JSON de Chandra, une entrée par page,
où **chaque ligne est un `<span>`** portant `data-word-confidence` (un score
par mot) et `data-line-bbox-estimate` (boîte estimée, repère 0–1000).
`page_index` est le numéro de la page dans le PDF, compté à partir de 1. Un
OCR existant n'est remplacé qu'avec `--force`.

`uv run soduco view ocr annuaires/<volume>/<plage>` pose l'OCR sur le scan
(`src/soduco/viewers/ocr.html`, page autonome que la commande sert en local
avec le JSON et le PDF ; on peut aussi l'ouvrir seule et y déposer les
fichiers).

## Étape 1 — Lignes : `soduco extract`

Copie du JSON OCR où chaque page reçoit `data_blocks` (un par `div` de
premier niveau du `raw`), chacun avec ses `lines`. **Un `<span>` = une
ligne** :

- `uid` (`page.bloc.ligne`, tout compté à partir de 1), `line_index`,
  `markdown` (Markdown du seul contenu du `<span>`, précédé de `#` × niveau
  dans un `<h1>`…`<h6>`), `cle`, et si latynna les donne `word_confidence`
  (`[[mot, score], …]`, abandonné plutôt que décalé si le nombre de scores
  n'est pas celui des mots) et `line_bbox_estimate` ;
- les blocs `Image` / `Figure` et les `<span>` vides ne donnent pas de ligne ;
  du texte hors de tout `<span>` arrête la commande (page, bloc, extrait) ;
- les accolades de latynna-v4 (`… }`, `{ …`) restent dans le texte : seul
  l'export (étape 6) les interprète.

Ce schéma pages → `data_blocks` → `lines` est lu et validé en un seul
endroit, `soduco/document.py` : c'est là qu'on le change.

## Étape 2 — Annotation des lignes : `soduco label`

Annotateur interactif (une plage) : un CRF (`python-crfsuite`) réentraîné à
chaque réponse propose les lignes dont il est le moins sûr, et prédit les
autres. Classes
(`soduco/crf/labels.py`) : `B-ENTRY`, `I-ENTRY`, `SUB-ENTRY`, `B-TITLE`,
`I-TITLE`, `OUT OF SCOPE`, `¯\_(ツ)_/¯` (incertain) ; conventions :
[`guide_annotation_lignes.md`](guide_annotation_lignes.md).

- Sortie : `<document>.labeled.json`, où chaque ligne porte `prediction`,
  `provenance` (`human` / `model` / `unclassified`), `probability` et
  `timestamp`, exporté à chaque arrêt.
- Session : `<document>.label-session.json`, réécrite après chaque action,
  liée au sha256 du `.lines.json` (refusée si celui-ci a changé ;
  `--reset-session` recommence).
- **Départ sur les plages déjà corrigées** : le premier modèle apprend les
  lignes et classes de toutes les autres plages qui ont une table corrigée
  (`<document>.lines.csv` et son patch de curation), de tous les volumes. Les
  réponses s'y ajoutent, avec les features en double (Daumé III 2007) : une
  copie commune à toutes les plages, une copie propre à la plage annotée
  (préfixe `ici:`, `soduco/crf/model.py`), pour qu'une plage puisse s'écarter
  des autres. Sans plage corrigée, l'annotateur commence par une graine
  diversifiée (`--seed-size`, 12). La session enregistre les documents appris
  (`learned_from`) : une session reprise garde son point de départ, et une
  session commencée sans eux continue sans eux.
- La probabilité est l'argmax des **marginales**, pas un Viterbi : elle est
  toujours celle de la classe exportée.
- Les features (`soduco/crf/features.py`, `PRODUCTION_GROUPS`) sont
  calculées sur le texte sans emphase, `#` de tête ni espaces finaux ;
  l'italique reste une feature. Les modifier change l'annotateur : pour
  essayer une feature, l'ajouter aux groupes candidats et lancer
  [l'audit du CRF](#audit-du-crf--soduco-audit-crf).

Effet du départ sur les autres plages, mesuré le 22 décembre 2026 sur 23
plages, en simulant les réponses par les classes corrigées et en n'apprenant
que sur les **autres volumes** (nombre de lignes mal classées) :

| lignes annotées par plage | 0 | 20 | 40 | 100 | 200 |
|---|---|---|---|---|---|
| 4 grandes listes (61 000 lignes), sans départ | — | 1 579 | 617 | 88 | 33 |
| avec départ | 126 | 69 | 44 | 15 | 12 |
| 19 autres plages (28 000 lignes), sans départ | — | 10 214 | 7 379 | 2 579 | 1 595 |
| avec départ | 2 615 | 2 224 | 1 973 | 1 290 | 981 |

Sur quelques plages atypiques (petites listes institutionnelles), les fautes
remontent un peu après les toutes premières réponses avant de baisser. Réduire
de moitié le poids de la copie propre à la plage n'y change rien de net (essai
sur six plages) : les deux copies ont le même poids. L'effet n'est mesuré
qu'entre quatre volumes voisins (an XII à 1808) ; sur une mise en page très
différente (1824), le point de départ peut être mauvais. Les premières lignes
proposées le montrent, et les réponses le corrigent.

## Étape 3 — Table des lignes : `soduco tabulate`

Une ligne CSV par ligne du `<document>.labeled.json`. Si ce fichier
n'existe pas encore, la commande part du `.lines.json` : les classes sont
vides et aucun patch n'est lu ni écrit (utile pour inspecter l'extraction). Colonnes (`CSV_FIELDS`) : `cle`, `uid`, `page_index`,
`chunk_index`, `data_block_index`, `line_index`, `data_block_bbox`,
`data_block_label`, `markdown`, `confiance`, `douteuse`, `classe`,
`corrige`, `provenance`, `probability`, `timestamp`, `empreinte`.

- `confiance` = plus faible score des mots de la ligne, écrit avec une
  virgule (`0,44`) ;
  `douteuse = oui` sous `OCR_DOUBTFUL_THRESHOLD` (0,7, voir
  [Contrôle par relecture à l'aveugle](#contrôle-par-relecture-à-laveugle)).
  Non éditables.
- Curation (étape `lines`) : classe et texte (dont les `#`), lignes
  supprimées, ajoutées, déplacées. Une correction dont la classe n'est ni une
  classe connue ni `SUPPRIMÉE` arrête la commande : sinon l'étape 4
  traiterait la ligne comme hors champ, sans avertissement.

## Étape 4 — Entités et arbre des titres : `soduco assemble`

Regroupe les lignes en entités (`<document>.entities.csv`) et écrit
`<document>.entities.report.txt` (comptes, arbre des titres avec ses
entrées directes et totales, cas à vérifier).

- **ENTRY** = `B-ENTRY` + ses `I-ENTRY` (jointes par une espace) et
  `SUB-ENTRY` (saut de ligne) ; **TITLE** = `B-TITLE` + ses `I-TITLE` ;
  **OUT OF SCOPE** (et toute classe inconnue, signalée) : une ligne, jamais
  fusionnée. Une entrée et un titre restent ouverts, chacun sur sa piste,
  jusqu'à la prochaine `B-ENTRY` / `B-TITLE` : une ligne hors champ ou un
  titre courant ne coupe pas une entrée. Une ligne de suite (`I-ENTRY`,
  `SUB-ENTRY`, `I-TITLE`) qui n'a rien à continuer ouvre une nouvelle
  entité, signalée dans le rapport.
- Colonnes fusionnées : valeurs jointes par des virgules (`uid`, `cle`,
  `page_index`…), sauf `confiance` (la plus faible) et `douteuse` (`oui` si
  l'une l'est). Les lignes `SUPPRIMÉE` et les colonnes `corrige` /
  `empreinte` disparaissent.
- **`uuid`** : uuid5 du nom du document et de la `cle` de la ligne racine,
  jamais du texte ni de la page. La colonne `cle` d'une entité garde la clé
  de chacune de ses lignes.
- **`parent_uuid`** : niveau d'un titre = nombre de `#` (sans `#` : niveau le
  plus profond, signalé). Parent d'un titre : le dernier titre de niveau
  strictement inférieur ; de toute autre entité : le dernier titre ; à
  défaut, la racine commune `00000000-0000-0000-0000-000000000000`.
- L'arbre est **propre à la plage** : les entrées avant son premier titre
  n'ont pas de rubrique (signalées ; l'alignement ne les apparie jamais).
  La chaîne ne les rattache jamais d'elle-même à la rubrique de la plage
  précédente, souvent non contiguë : le curateur restitue leur titre en tête
  de la table des lignes
  ([guide](guide_annotation_lignes.md#une-plage-qui-commence-au-milieu-dune-rubrique)).
- Le rapport signale aussi les ruptures de l'ordre alphabétique des entrées
  (clé des deux premiers mots, réinitialisée à chaque titre).

## Étape 5 — Empans SUBJ / DESC / ADDR

Un modèle GLiNER-bi découpe chaque ENTRY en `SUBJ` (qui ?), `DESC` (quoi ?)
et `ADDR` (où ?) ; conventions :
[`guide_annotation_ner.md`](guide_annotation_ner.md).

| | `data/ner/gold.ls.json` | `data/ner/train.ls.json` |
|---|---|---|
| Rôle | évaluer (`soduco audit ner`) | entraîner (`soduco train`) |
| Origine | tiré une fois (`soduco gold ner`), relu dans Label Studio | construit par `soduco train-set` depuis les CSV NER des volumes corrigés |
| Qualité | vérité terrain, découpage `dev` / `test` figé | sortie du modèle, corrigée là où `corrige = oui` |

Les textes du gold sont toujours exclus de l'entraînement, ainsi que ceux qui
leur ressemblent (`GOLD_SIMILARITY`, 85 sur 100, sur les mots et les nombres) :
la même ligne, relue par un autre OCR, n'a pas exactement le même texte.

### Inférence : `soduco tag`

`<document>.ner.csv` = le CSV d'entités, avec après `entity` : `tagged_text`
(texte d'origine balisé, `<SUBJ>Dupont</SUBJ>, <ADDR>rue A, 1.</ADDR>`),
`subject_count`, `description_count`, `address_count`, `ner_confidence`
(score du moins sûr des empans) et `ner_suspect`, motifs de relecture
prioritaire (`soduco/ner/suspicion.py`, structurels, sans lexique propre à
un volume) : `aucun empan`, `score bas` (sous `--min-score`, 0,9), `texte non
couvert`, `SUBJ absent en tête`, `signature inhabituelle`. Le modèle
(`--model`, défaut `paths.NER_MODEL`, libellés dans
`<modèle>/ner_config.json`) reçoit le texte sans Markdown ; ses empans sont
reportés sur le texte d'origine. Curation (étape `ner`) : `tagged_text` et
`parent_uuid`, capturés avant le chargement du modèle, réappliqués par
`uuid`.

### Entraînement

```bash
uv run soduco train-set --apply                    # en local : data/ner/train.ls.json, tiré par forme typographique
uv run soduco train data/ner/train.ls.json data/ner/train-autres-volumes.ls.json \
  -o models/ner-<date>.gliner-model --apply   # avec une carte graphique
```

`train` convertit les empans en caractères en empans de mots, calcule
`max_width`, exclut le gold, valide sur un découpage par page et écrit
`<modèle>/ner_config.json`. Base : `knowledgator/gliner-bi-base-v2.0` ; un
GLiNER-relex (`knowledgator/gliner-relex-large-v0.5`), trois fois plus
gros, essayé en octobre 2026 dans les mêmes conditions, n'a pas fait moins
d'erreurs sur `dev`. Le jeu
d'entraînement reprend le balisage des CSV NER tel quel : là où il s'écarte
du guide d'annotation, le modèle apprend ces écarts. Une entrée sans SUBJ en
tête est écartée si elle vient de la machine (c'est d'ordinaire une erreur) et
gardée si un humain l'a corrigée (« Commissaire de police. Renouf, … »).

**`data/ner/train-autres-volumes.ls.json`** : 5 694 entrées de l'an VI, de 1809
et de 1824, volumes dont la table n'est pas encore corrigée, reprises de
l'ancien jeu d'entraînement. Sans elles, le modèle ne reconnaît plus l'écriture
propre à ces volumes (« nég., et 35, 75, 167, S.-Denis, 160 » en 1824). On en a
retiré les entrées qui contredisent le guide (DESC qui commence par un
qualificatif ou des initiales du nom, comme « (ve.) lib. » : 169 entrées),
celles dont moins des trois quarts du texte sont balisés et celles qui
ressemblent au gold ; l'an X, balisé contre le guide, est laissé de côté. Fichier
figé : quand l'un de ces volumes est corrigé, en retirer ses entrées, puisque
`train-set` prend alors sa table.

Modèle du 22 décembre 2026, appris sur les deux jeux (20 692 entrées). Le
jeu a été refait depuis, après correction de 85 entrées de plus (« (de) »,
« (le baron de) »… rattachés au SUBJ) : le modèle ne les a pas encore apprises. Part des
entrées sans correction à faire (`reports/ner/` ; le modèle précédent n'est plus
conservé) :

| | modèle précédent | 2026-12-22 | écart apparié |
|---|---|---|---|
| gold `dev` (159) | 0,974 [0,958 ; 0,985] | 0,990 [0,980 ; 0,997] | +0,016 [+0,008 ; +0,026] |
| gold `test` (441) | 0,980 [0,965 ; 0,990] | 0,986 [0,972 ; 0,996] | +0,006 [+0,003 ; +0,010] |

En nombre d'entrées fautives, sans pondération : 27 → 9 sur `dev`, 41 → 22 sur
`test`. `test` a été lu pour trois versions du jeu d'entraînement ; le choix
s'est fait sur `dev` et sur les volumes non corrigés, mais la dernière version
corrige un défaut visible aussi sur `test`.

**Volumes non corrigés.** Le gold ne couvre que quatre volumes. Sur les autres,
on a comparé les deux modèles là où ils divergent, en jugeant à l'aveugle quelle
sortie suit le mieux le guide. Jugement d'un modèle de langue (Claude), à valider
(`reports/ner/2026-12-22-autres-volumes.machine.csv`) :

| | désaccords jugés | nouveau modèle meilleur | ancien meilleur | égalité |
|---|---|---|---|---|
| an VI, 1809, 1824 (389 entrées tenues à l'écart) | 23 | 14 | 4 | 5 |
| an X (99 désaccords sur 250 entrées, 20 jugés) | 20 | 20 | 0 | 0 |

L'ancien modèle avait pourtant appris ces textes. Le même jugement, fait sur un
modèle appris **sans** le complément, l'avait donné perdant : 16 désaccords sur
20 pour l'ancien modèle sur 1824, autant sur l'an VI, alors qu'il gagnait sur le
gold. Avant de changer de modèle, comparer donc aussi sur les volumes à venir.

**Volume jamais vu.** On entraîne sur les trois autres volumes corrigés (12 000
entrées, sans le complément) et
on compte les entrées identiques à la table corrigée du quatrième (3 000 tirées
au sort). Ces tables ont été corrigées à partir des sorties du modèle précédent,
que la mesure avantage donc.

| | an XII | an XIII | 1807 | 1808 |
|---|---|---|---|---|
| modèle précédent | 0,917 | 0,946 | 0,956 | 0,962 |
| sans ce volume | 0,956 | 0,965 | 0,982 | 0,959 |

### Audit : `soduco audit ner`

```bash
uv run soduco audit ner --split dev --model models/ner-<date>.gliner-model [--model …] [--predictions nom=fichier]
```

Métrique principale : exactitude par entrée (part des entrées sans
correction à faire, ponctuation de bord ignorée), pondérée par le plan de
sondage du gold, avec intervalle de confiance par bootstrap des pages et
écarts appariés contre le premier système ; aussi F1 par classe, exactitude
par mot, types d'erreurs, couverture et rappel de `ner_suspect`. Sortie :
`reports/ner/`. Sur `dev`, les entrées de la strate `courant` ont un poids
de sondage élevé : une seule erreur sur l'une d'elles déplace l'exactitude
d'environ 1,5 point. Comparer donc aussi les nombres d'erreurs bruts. Ne
jamais régler un paramètre sur `test`.

## Étape 6 — Livrable du volume : `soduco export`

```bash
uv run soduco export annuaires/<volume> --apply
```

Format champ par champ (référence, à tenir à jour avec le code, les schémas
et `viewers/directory.html`) : [`format_export.md`](format_export.md).

- **Couche documentaire** `<volume>.document.json` : pages → blocs → lignes,
  chaque ligne avec son id `<plage>:<cle>`, son origine (OCR ou ajoutée), son
  texte retenu, son texte OCR, sa boîte estimée, ses confiances, sa classe.
  Les lignes supprimées n'existent qu'ici.
- **Couche structurée** `<volume>.structure.json` : titres, entrées et
  éléments hors champ (uuid de l'étape 4, un élément hors champ par ligne
  `OUT OF SCOPE`), chacun avec ses lignes (positions dans son texte, rebâti
  comme à l'étape 4 puis vérifié contre le `.ner.csv`) ; pour une entrée,
  ses empans (identifiant stable, morceaux dans chaque ligne) et, pour un
  groupe à accolade, ses membres. Sur une page partagée par deux plages, la
  partie de l'autre plage est `SUPPRIMÉE` dans chaque copie (convention de
  curation) : rien n'est exporté deux fois.
- **Étape dérivée**, sans correction propre : elle relit `.lines.json`,
  `.lines.csv` et `.ner.csv` et se recalcule à l'identique (date mise à
  part). Elle refuse une plage dont une étape manque ou est périmée, accepte
  un volume partiellement traité (l'en-tête liste les plages).
- **Groupes à accolade** (`soduco/export/braces.py`) : règle déterministe sur
  les signes `{` / `}` ; les cas qu'elle ne résout pas vont dans
  `<volume>.export.report.txt`, à corriger dans la table des lignes ou le CSV
  NER.
- **Provenance** : commit de soduco (et modifications non commitées), date,
  sha256 du PDF et des fichiers lus. Le nom des modèles OCR et NER n'y
  figure pas : les étapes 0 et 5 ne l'enregistrent pas encore dans leurs
  sorties.

`uv run soduco view directory annuaires/<volume>` ouvre le livrable posé sur
son PDF (`src/soduco/viewers/directory.html`, page autonome servie en local,
lecture partielle du PDF par requêtes `Range`) : boîtes des lignes par
classe, entrées et empans de la page, fiche d'une entrée, filtres de
relecture, arbre des rubriques, tableau des entrées (export CSV),
statistiques et rapport d'export. La commande prévient si le livrable est
périmé ; l'export prend quelques secondes, à relancer après une correction.
`-p/--port` fixe le port (la page retient ses réglages par adresse).

## Étapes 7 et 8 — Alignement de deux éditions

Retrouver, entre deux éditions, les ENTRY qui désignent la même personne ou
le même commerce. Deux méthodes, même format de sortie, liens un-à-un :

| | `soduco align nw` | `soduco align dedupe` |
|---|---|---|
| Principe | ordre des entrées : Needleman-Wunsch par rubrique, pair-HMM entre ancres | Dedupe `RecordLink`, poids appris sur des paires étiquetées |
| Étiquetage | aucun | en console, la première fois |
| Patch des entrées | vérifié et réancré, appliqué en mémoire par le viewer et `join` | appliqué à la sortie finale |
| Sorties | `<A>__<B>.nw.csv` | `<A>__<B>.dedupe.csv` (brut), `<A>__<B>.csv` (final) |
| Durée (1807/1808) | ~12 s | quelques minutes |

Les deux méthodes restent à comparer sur des alignements vérifiés.

### Chargement des volumes et rubriques

`soduco/alignment/records.py` lit chaque volume en entier, plage par plage
dans l'ordre des pages (un `.ner.csv` manquant est une erreur). Une ENTRY
est comparée sur sa **rubrique** (titre ancêtre de niveau 2, à défaut 1,
en clé sans accents ni ponctuation), son **SUBJ** et son **texte** (sans
Markdown ; DESC et ADDR, trop variables, n'y entrent que par lui). Il n'y a
pas d'héritage de rubrique d'une plage à l'autre, sauf titre restitué à la
main (clé `debut+n`) de même clé que la rubrique qui précède : les deux
morceaux forment alors une seule rubrique (`continue_sections`).

**Correspondance des rubriques** (`soduco/alignment/sections.py`, partagée
par les deux méthodes, `join` et le viewer) : une rubrique = une suite
contiguë d'ENTRY de même rubrique, identifiée par l'uuid de son titre. Les
rubriques sont alignées par Needleman-Wunsch sur la similarité Jaro-Winkler
de leur clé (seuil 0,8). Le patch `data/alignment/<A>__<B>.sections.csv`
(`left_uuid, right_uuid, left_title, right_title, note`) gagne : une ligne à
deux uuid lie deux rubriques (les composantes connexes forment des groupes
1-1, 1-N, N-M), une ligne à un uuid déclare une rubrique seule. **Les entrées
ne sont appariées qu'entre rubriques appariées** : une rubrique seule perd
toutes ses entrées tant qu'elle n'est pas liée au patch, et tout lien qui
viole cette règle (Dedupe en produit, le patch des entrées aussi) est écarté
(`restrict_to_corresponding`). **Cette règle ne vaut pas pour `splink`** : il
découvre les rubriques liées d'après les entrées qu'il apparie, pas d'après
leurs titres, et `join` et le viewer gardent tous ses liens, paires relues
comprises (`restrict_output`). Les suites sans rubrique (`(sans rubrique :
<document>, à partir de la p. N)`) ne sont jamais appariées.

### Méthode ordonnée : `soduco align nw`

```bash
uv run soduco align nw annuaires/<A> annuaires/<B> --apply [--no-context]
```

Par segment (groupe de rubriques appariées) : Needleman-Wunsch sans
pénalité de trou (seuil τ = 0,75) dont les paires de similarité ≥ 0,9 sont
des **ancres** ; **passe résiduelle** (affectation optimale, ≥ 0,85) pour
les inversions locales ; entre deux ancres, **pair-HMM** gardant les paires
de probabilité a posteriori > 0,5. Similarité `w · JaroWinkler(SUBJ) + (1 −
w) · Indel(texte)` (`--subj-weight`, 0,5 ; texte seul sans SUBJ). Méthode,
formalisation et résultats : [`alignement_ordonne.md`](alignement_ordonne.md)
(sa § 6.1 explique pourquoi la passe résiduelle garde un seuil fixe). La
colonne `source` vaut `nw` pour une ancre, `nw-contexte` pour une paire du
pair-HMM (son score est la probabilité a posteriori), `nw-residuel` pour
une paire de la passe résiduelle. La console
affiche les transitions estimées et l'accord avec le `.dedupe.csv` s'il
existe.

### Méthode Dedupe : `soduco align dedupe`

```bash
uv run soduco align dedupe annuaires/<A> annuaires/<B> [--label] --apply
uv run soduco align dedupe annuaires/<A> annuaires/<B> --patch-only --apply   # réapplique le patch, sans Dedupe
```

Champs comparés en minuscules : rubrique (par la **clé commune de son
groupe**, aussi substituée à la lecture dans les paires d'entraînement),
SUBJ, texte. L'étiquetage en console (`y` / `n` / `u` / `f`) est enregistré
aussitôt dans `data/alignment/<A>__<B>.training.json` et réutilisé ensuite.
`--threshold` : score minimal (0,5). `prepare_training` prend quelques
minutes sur ~17 000 × 16 000 entrées ; Dedupe 3.0.3 exige `btrees<6`.

### Méthode probabiliste (prototype) : `soduco align splink`

```bash
uv run soduco align splink annuaires/<A> annuaires/<B> --apply
```

Modèle de Fellegi-Sunter estimé par Splink, sur les deux annuaires entiers
(ni l'ordre des entrées, ni la correspondance des rubriques de `align nw`).
Trois comparaisons, à peu près indépendantes : nom ; rubrique et activité
(DESC) réunies ; adresse (voie et numéro réunis). Le poids du nom est appris
sur les vraies correspondances des golds et silvers d'entrées des **autres**
paires (`data/alignment/*-entrees.csv`, leurs volumes doivent être présents ;
ceux de la paire alignée ne servent jamais) : l'EM ne sait pas l'estimer, et
cette répartition varie peu d'une paire à l'autre. L'adresse, la rubrique et
la part des entrées qui ont une correspondante sont estimées sur la paire,
sans étiquettes : quand la numérotation change, l'adresse perd seule son
poids. La part des vraies paires à noms sans rapport est posée, pas apprise
(`UNRELATED_NAME_M`, 2⁻⁸ : aucune des 393 paires étiquetées n'en a). Deux passes : les liens de la
première apprennent quelles rubriques se correspondent (au moins 3 liens,
faisant au moins 20 % de ceux de la plus petite rubrique ; `--no-affinity` :
une seule passe). Liens un-à-un de probabilité ≥ 0,5 (`--threshold`). Un **renvoi**
(« Decaix ; *voyez* Hennecart, Neveu et Decaix ») n'est comparé qu'à un
renvoi. Puis **rattrapage des entrées restées sans lien**
(`--no-rescue-unlinked` pour s'en passer) : deux entrées libres de même nom
sans titres ni qualificatifs (« Béliard fils » et « Béliard » le peuvent),
dans des rubriques de même titre ou liées, sont liées s'il n'y a
**aucune ambiguïté** (chacune seule candidate de l'autre, en comptant les
entrées déjà liées, sauf à une entrée de nom identique) et si le risque qu'un
homonyme figure par hasard dans la rubrique est ≤ 5 % (d'après la fréquence
du nom et la taille de la rubrique) ; ce sont surtout des déménagés, que le
modèle laisse sous le seuil faute d'accord sur l'adresse. Ce sont les
**règles de liage** suivies aussi pour étiqueter golds et silvers
(`docs/guide_relecture_alignement.md`).
Blocage, comparaisons, estimation et seuils : en-tête de
`alignment/fellegi_sunter.py` ; pourquoi ce modèle (champs dépendants, poids
du nom, probabilité a priori) : `docs/alignement_probabiliste.md` ; étapes et graphiques du tutoriel Splink :
`explorations/splink_tutoriel_1807_1808.ipynb`. Évaluation : `soduco audit
entries` (ci-dessous). Sortie `annuaires/alignments/<A>__<B>.splink.csv`.

### Format des correspondances

`left_file, left_uuid, right_uuid, right_file, score, score_type,
score_concurrence, source`, puis un instantané pour la relecture : `left_section, right_section,
left_tagged_text, right_tagged_text`. `source` : `dedupe`, `manuel`,
`manuel-incertain`, `nw`, `nw-contexte`, `nw-residuel`, `splink`,
`splink-rattrapage`. `score_type` dit ce que mesure `score`
(`SCORE_TYPES`, `alignment/records.py`) ; deux scores de types différents ne
se comparent pas :

| `score_type` | `source` | `score` |
|---|---|---|
| `similarité` | `nw`, `nw-residuel` | ressemblance des deux entrées, pas une probabilité |
| `probabilité a posteriori` | `nw-contexte` | probabilité de la paire d'après le pair-HMM, sachant ses voisines |
| `probabilité` | `dedupe`, `splink` | probabilité de la paire selon le modèle, **chaque paire jugée seule** |
| `1 − risque de coïncidence` | `splink-rattrapage` | un moins le risque qu'un homonyme figure par hasard dans la rubrique |

`score_concurrence` (`splink` seulement) : la même probabilité quand on tient
compte des autres candidates des deux entrées (rapport de chances de la paire
divisé par un plus la somme des rapports de chances de toutes les paires qui
touchent l'une ou l'autre). Deux candidates aussi probables donnent moins de
0,5 chacune. Elle ne change pas les liens : elle les signale à la relecture.
`score` et `score_type` sont vides pour une paire saisie à la main ; une
paire validée garde les siens. Une entrée absente du fichier n'a pas de
correspondance. Un fichier sans ces colonnes est refusé.

### Patch des entrées

`data/alignment/<A>__<B>.patch.csv` (`soduco/alignment/patch.py`) :
`left_file, left_uuid, right_uuid, right_file, left_section, right_section,
left_tagged_text, right_tagged_text, note, certitude`. Deux uuid : ces
entrées se correspondent ; un seul : cette entrée est sans correspondance.
Le patch gagne (tout lien automatique qui touche un de ses uuid est
écarté ; une paire validée garde son score). `certitude = incertaine`
(colonne facultative) donne la source `manuel-incertain`. Un uuid disparu
est **réancré** sur l'entrée unique de même texte dans la même rubrique
(réécrit par `align nw` et `align dedupe`, en mémoire seulement pour `join`
et le viewer) ; sinon la ligne est **orpheline** : conservée, non appliquée,
et les commandes s'arrêtent, sauf `--force`. Un uuid sur deux lignes, ou une
ligne sans uuid, est une erreur.

### Relecture : `soduco view alignment`

Viewer Streamlit en lecture seule
([`guide_relecture_alignement.md`](guide_relecture_alignement.md)) : on
choisit une sortie (`.nw.csv`, `.splink.csv`, `.dedupe.csv`), les deux patchs sont appliqués en
mémoire. Une table dans l'**ordre naturel** (les paires et les entrées de
gauche seules suivent l'ordre de l'édition de gauche ; une entrée de droite
seule vient juste après la paire dont l'entrée de droite la précède dans
l'édition de droite), statut de chaque
ligne, incertitude et motifs, boutons qui copient un uuid ou une ligne de
patch, encart des rubriques, export CSV des lignes affichées au format de
`join`. Pour le tester : `streamlit.testing.v1.AppTest`, ou un script qui
redéfinit `soduco.paths.ALIGNMENTS_DIR`, `ALIGNMENT_DATA_DIR` et
`ANNUAIRES_DIR` (jamais les dossiers réels).

**Motifs de relecture** (`soduco/alignment/review.py`, partagé par le
viewer, `join` et l'audit) : ils sont calculés une fois l'alignement
fait et ne le modifient pas ; ils désignent les lignes qu'un humain devrait
vérifier.

| Motif | Règle |
|---|---|
| `déduite des voisines (p < 0,9)` | paire `nw-contexte` de probabilité a posteriori < 0,9 |
| `homonyme proche` | paire `nw`, `nw-residuel` ou `dedupe` dont une concurrente du segment est à moins de 0,05 (`--margin`) |
| `candidates concurrentes` | paire `splink` dont `score_concurrence` est < 0,5 : une autre candidate, à gauche ou à droite, est presque aussi probable |
| `candidate non appariée` | deux entrées seules, chacune la plus proche de l'autre, similarité dans [τ ; 0,85[ ; jamais un uuid déclaré seul au patch ; ce n'est pas un lien. Pour `splink` : cherchée entre rubriques **liées par leurs entrées** (même règle que sa seconde passe, appliquée aux liens de la sortie, hors rattrapage ; `alignment/affinity.py`), sans similarité maximale |

Incertitude **ordinale** (pour trier, pas une probabilité) : `faible` sans
motif, `moyenne` avec un motif, `forte` pour une candidate, plusieurs motifs
ou une paire déduite des voisines de probabilité < 0,7. Sur 1807/1808 :
445 lignes à vérifier pour 14 491 paires.

### Étape 8 — Jointure : `soduco join`

```bash
uv run soduco join annuaires/alignments/<A>__<B>.nw.csv [--excel] [--candidates] --apply
```

Produit le fichier destiné aux utilisateurs des données. La commande
recharge les deux volumes, applique le patch des entrées en mémoire (sauf
`--no-patch`) et écrit une ligne par paire ou par entrée seule, dans
l'ordre naturel ; les colonnes, en français, sont décrites dans
[`donnees.md`](donnees.md). Sortie : `<entrée sans .csv>.join.csv` ;
`--excel` : séparateur `;` et UTF-8 avec BOM.

### Gold des inversions et audit

```bash
uv run soduco gold alignment annuaires/<A> annuaires/<B> --apply   # une fois par paire
uv run soduco audit alignment data/alignment/<A>__<B>.gold-inversions.csv
```

Le gold est un échantillon de paires candidates **hors de l'ordre** : deux
entrées que Needleman-Wunsch a laissées seules et qui, appariées,
croiseraient au moins une paire déjà retenue (pour chaque entrée de gauche,
on garde sa partenaire la plus semblable). Les paires sont tirées par strate
(déplacement × similarité), chacune avec son poids de sondage, et
s'étiquettent dans la colonne `meme_entree` (`OUI` / `NON` / `INCERTAIN`).
Un gold existant n'est jamais écrasé sans `--force`. L'audit
(`reports/alignment/<A>__<B>.md`) mesure la précision de la passe
résiduelle, le devenir des paires du gold selon la relecture, la charge de
relecture et les rubriques sans correspondance. **Pour une nouvelle paire**
d'annuaires : lier d'abord les rubriques seules, puis tirer un petit gold
(`--per-stratum 4`), l'étiqueter et lancer l'audit avant de se fier aux
seuils.

### Gold des entrées et comparaison nw / splink

```bash
uv run soduco gold entries annuaires/<A> annuaires/<B> --apply     # une fois par paire ; sorties nw et splink requises
uv run soduco audit entries data/alignment/<A>__<B>.gold-entrees.csv
```

Le gold part des entrées **de gauche** (ce qui mesure aussi le rappel) :
sept strates d'après la sortie de `nw` (homonyme, ancre, contexte,
contexte-bas, résiduel, seule, hors-rubrique), plus un échantillon tiré parmi
les entrées où `nw` et `splink` diffèrent. Une strate nombreuse est tirée
davantage, pour qu'aucune entrée n'en représente plus de 250
(`--max-weight`) : sinon une seule erreur décide de l'estimation. Chaque entrée vient avec ses
candidates à droite ; on met `x` sur la bonne (plusieurs `x` si la personne
figure dans plusieurs rubriques : un lien vers l'une d'elles est juste),
`aucun` ou `exclue` (pas une entrée, par exemple une ligne mal classée) sur
la ligne `gauche`, et la certitude. L'audit
(`reports/alignment/<A>__<B>.entrees.md`) estime sur tout l'annuaire de
gauche, à partir des seules strates, la précision, le rappel et l'exactitude
de chaque méthode (sortie brute, sans patch ; `dedupe` aussi si sa sortie
existe), avec l'écart apparié
splink − nw et un IC 95 % par bootstrap stratifié ; une seconde fois sans les
entrées incertaines (certitude `incertain`, `très incertain`, `probable`,
`plausible`). À côté des mesures figurent les effectifs et, entre
parenthèses, l'**effectif efficace** (Kish : (Σ poids)² / Σ poids²), plus
petit quand quelques entrées pèsent beaucoup. Quand l'échantillon ne contient
aucune erreur, le bootstrap donnerait un intervalle de largeur nulle : il est
remplacé par l'intervalle exact de Clopper-Pearson sur l'effectif efficace.
« 0 erreur sur 38 liens » veut ainsi dire « précision d'au moins 0,80 ».
Il détaille les strates, l'échantillon des désaccords et la
liste des entrées mal traitées. Un lien vers une entrée qui n'était pas
parmi les candidates (sortie modifiée depuis le tirage) est compté faux et
signalé.

**Ensemble à valider (silver).** `soduco gold silver annuaires/<A>
annuaires/<B> --apply` tire ~150 autres entrées de gauche (hors gold),
stratifiées cette fois par **l'accord des méthodes** (`accord`,
`accord-aucun`, `sans-<méthode>`, `majorite`, `<méthode>-seul`,
`desaccord`, `rattrapage` ; `dedupe` compté si sa sortie existe), réparties
selon Neyman (plus là où les méthodes divergent, au moins 8 par strate,
20 pour le rattrapage).
La réponse majoritaire y est **proposée** (candidate en premier, `role` =
`propose`, ou `proposé : aucun` sur la ligne `gauche`) mais jamais
pré-remplie : on étiquette comme le gold. Sortie
`data/alignment/<A>__<B>.silver-entrees.csv`, même format ;
`soduco audit entries` en tire des estimations indépendantes de celles du
gold (rapport `….silver-entrees.md`).

**Étiquettes posées par une machine.** Un fichier
`data/alignment/<A>__<B>.machine-entrees.csv` a le même format et s'évalue
par la même commande, mais ses étiquettes viennent d'un modèle de langue :
le rapport le rappelle, et `align splink` ne s'en sert jamais pour apprendre
le poids du nom. Une fois relu par un humain, on le renomme
`….gold-entrees.csv`. Le seul à ce jour est celui de an XII → an XIII
(148 entrées, étiquetées sans voir ni la méthode ni le score des candidates).

### Cohérence de trois éditions : `soduco audit chain`

```bash
uv run soduco audit chain annuaires/<A> annuaires/<B> annuaires/<C> [--method splink|nw|dedupe]
```

Compare deux chemins de A vers C : par B, et directement. Il faut les trois
sorties de la méthode (A–B, B–C, A–C). Aucune étiquette n'est nécessaire.
Une entrée de A est `confirmée` (même entrée de C), `contredite` (deux
entrées de C différentes), liée `par B seulement` ou `directe seulement`.
Une contradiction prouve que l'un des trois liens ne suit pas la même
**entrée** ; ce n'est pas toujours une erreur sur la **personne**, souvent
inscrite dans plusieurs rubriques. Une confirmation ne prouve pas que le lien
est juste : une même erreur peut suivre les deux chemins. Avec `splink`, la
part contredite est de 1,1 % pour an XII → an XIII → 1807 (73 sur 6 550) et
de 0,7 % pour an XIII → 1807 → 1808 (67 sur 8 939). Rapport :
`reports/alignment/<A>__<B>__<C>.<méthode>.chaine.md`.

## Étape 9 — Géocodage des adresses : `soduco locate`

```bash
uv sync --group locate
uv run soduco locate annuaires/<volume> --date <année> --apply
```

Étape **facultative**, qui enrichit le livrable : elle lit
`<volume>.structure.json` et écrit `<volume>.locations.geojson`, sans
modifier les deux autres fichiers. Format champ par champ : [Couche
géographique](format_export.md#couche-géographique--volumelocationsgeojson).

- **Géocodeur.** Celui de `../latynnalocate`, prototype en cours de
  conception, importé par son paquet `paquet/` (`latynnalocate`) :
  `charger()`, `geocoder(g, texte, date)` (une réponse par adresse lue
  dans le texte), `provenance()`. Ce paquet importe les scripts de ses
  étapes (`etapes/1-lire`, `2-proposer`, `3-superposer`) là où ils sont :
  la commande suit l'état courant du dépôt voisin. Groupe optionnel
  `locate` (source éditable, comme `ocr`), importé seulement par la
  commande : `uv sync --group ocr --group locate` pour avoir les deux.
- **Entrée.** Le texte normalisé (`normalized`) de chaque empan `ADDR`,
  chaque texte distinct géocodé une fois (1807 : 14 181 textes pour
  19 980 empans), sur 8 processus au plus, chacun limité à un fil de calcul
  numérique (environ une minute pour 1807). La commande refuse un livrable
  absent ou périmé (`export_state`).
- **Date.** `--date` (année), obligatoire et recopiée dans l'en-tête : le
  géocodeur ne lit les numéros que de 1805 à 1846 et les sections avant
  1811. Elle ne se tire pas du nom du volume : l'an XIII couvre 1804 et 1805.
- **Sortie.** GeoJSON (`soduco/export/locations.py`, fonctions pures), en
  longitude/latitude WGS84 (pyproj, depuis le Lambert-93 du géocodeur), un
  objet par adresse lue, d'identifiant `<empan>/<rang>`. Seule une adresse
  placée a un point. Les valeurs du géocodeur (statut, échelle) sont
  traduites en codes anglais ; une valeur inconnue arrête la commande.
- **Provenance.** Commit de soduco, plus commit, modifications et empreinte
  (`provenance()`) de latynnalocate, et sha256 de la couche structurée lue.
- **État.** `soduco status` compare la date du fichier à celle de la couche
  structurée et rappelle la date employée ; un changement du géocodeur ne
  s'y voit pas (comparer `provenance.latynnalocate.fingerprint`).

## Audit du CRF : `soduco audit crf`

```bash
uv run soduco audit crf [a.lines.csv …] [-o reports/mon_audit]
```

Mesure le CRF de l'étape 2 et l'apport de chaque groupe de features contre
les tables de lignes corrigées (`soduco/crf/silver.py`). Les features sont
calculées sur le texte du `.lines.json`, celui qu'a vu l'annotateur, et non
sur le texte corrigé : les `#` ajoutés à la main y révéleraient la classe
des titres. Les classes corrigées sont rattachées à ces lignes par `cle`.
Elles ne diffèrent des prédictions d'origine que sur ~0,2 % des lignes :
les scores absolus sont donc optimistes. Validation croisée
intra-document (blocs de pages contiguës) et inter-volumes, bootstrap par
page, calibration, information mutuelle, ablations comparées à des
features placebo, groupes candidats, courbe d'apprentissage, analyse
d'erreurs (`reports/crf/rapport.md`). `--no-learning-curve`,
`--no-candidates`, `--no-single-groups` accélèrent ; `--hyperparams` ajoute
une grille c1 × c2. `LEGACY_GROUPS` reproduit l'ancien jeu de features
(`production_v1`).

## Contrôle par relecture à l'aveugle

`data/lines/` (versionné) garde deux échantillons de lignes, tirés au hasard
dans des tranches de confiance, puis relus **sans voir la réponse de la
machine**. Les lignes déjà corrigées ne suffisent pas à mesurer la qualité :
on corrige surtout ce qu'on a remarqué. La colonne `poids` donne le nombre de
lignes que chaque ligne tirée représente. Ces deux relectures ont été faites
par un modèle de langue (Claude, décembre 2026), pas par un humain : elles
fixent un ordre de grandeur et restent à contrôler.

**Texte de l'OCR** (`ocr.machine.csv`, 240 lignes, 40 par tranche, lues sur
le scan). `verdict` : `erreur` (une lettre, un chiffre ou un mot faux),
`graphie` (accent, orthographe modernisée), `illisible` (le scan ne permet
pas de trancher), `juste`.

| plus faible score de la ligne | lignes | erreurs sur 40 | IC 95 % |
|---|--:|--:|---|
| < 0,5 | 4 834 | 24 | 43 – 75 % |
| 0,5 – 0,7 | 14 488 | 7 | 7 – 33 % |
| 0,7 – 0,8 | 8 335 | 2 | 1 – 17 % |
| 0,8 – 0,9 | 12 606 | 1 | 0 – 13 % |
| 0,9 – 0,97 | 19 342 | 3 | 2 – 20 % |
| ≥ 0,97 | 45 970 | 0 | 0 – 9 % |

Environ 7 % des lignes ont une erreur de lecture. Entre 0,7 et 0,9, une ligne
n'est pas plus souvent fausse (3 sur 80) qu'au-dessus de 0,9 (3 sur 80) : d'où
le seuil de 0,7. Il signale 18 % des lignes, dont environ 28 % sont fausses,
et environ 70 % des erreurs ; un seuil de 0,9 en signalait 38 % pour 81 % des
erreurs. Restent environ 2,5 % de lignes fausses parmi celles qui ne sont pas
signalées. À refaire si le modèle d'OCR change.

**Classes des lignes** (`classes.machine.csv`, 128 lignes classées par le
modèle, 32 par tranche, relues dans leur contexte).

| probabilité du modèle | lignes | désaccords avec le modèle | avec la table corrigée |
|---|--:|--:|--:|
| ≥ 0,99 | 78 423 | 0 | 0 |
| 0,95 – 0,99 | 4 113 | 3 | 1 |
| 0,8 – 0,95 | 1 332 | 4 | 1 |
| < 0,8 | 801 | 13 | 2 |

Ramené à toutes les lignes, le modèle se trompe sur environ 1 % d'entre
elles, surtout sous 0,95, et la curation a corrigé la plupart de ces erreurs.
Les quatre désaccords restants avec la table sont des cas de convention (le
nom d'un commissaire sous la ligne « Commissaire de police », une accolade).
Aucun désaccord sur 32 au-dessus de 0,99 ne garantit qu'un taux d'erreur
inférieur à 11 %.

**Lecture directe par un grand modèle** (`lecture_directe.machine.csv`,
22 décembre 2026). Quatre pages tirées au sort, une par volume, lues sur
l'image par Claude Opus 5.6 sans voir la sortie de la chaîne : 324 entrées,
aucune manquée ni inventée, 301 identiques (casse, accents et ponctuation
ignorés), 3 découpées autrement, 20 lues autrement. Sur ces 20, revues sur
l'image agrandie **par le même modèle**, la lecture directe a raison 16 fois,
la chaîne une fois (« Cbs. », abréviation abîmée rétablie en « Obs. » sans le
signaler), et 3 cas sont indécidables. La colonne `douteuse` signale 12 de ces
16 erreurs, en 53 lignes. Une lecture directe ne donne ni boîte, ni score, ni
clé stable : elle ne remplace pas l'étape 0, mais deux lectures indépendantes
se contrôlent.

**Un second lecteur local** (même jour, mêmes pages). Deux modèles ouverts,
servis par Ollama sur la carte graphique, transcrivent chaque colonne par bandes ;
une entrée est signalée si son texte (sans casse, accents ni ponctuation) ne se
retrouve pas dans leur transcription. Sur les 16 erreurs connues de la chaîne :

| signal | entrées à revoir (sur 324) | erreurs trouvées |
|---|--:|--:|
| `douteuse` (première ligne de l'entrée) | 49 | 11 |
| Gemma 4 12B en désaccord | 56 | 16 |
| Qwen 3.8 27B en désaccord | 69 | 16 |
| Gemma **et** Qwen en désaccord avec la chaîne | 29 | 16 |
| `douteuse` et Gemma en désaccord | 23 | 11 |

Compter 40 secondes par page. La taille des bandes compte : sur une demi-page
entière, Gemma lit nettement moins bien. Ces modèles lisent moins bien que
l'étape 0 ; ils servent à signaler, pas à corriger. Limites : quatre pages, et
des erreurs établies par un autre modèle, sans relecture humaine.

## Organisation du code

Paquet `src/soduco/`, installé par `uv sync` avec la commande `soduco`, lancé
depuis la racine du dépôt (chemins relatifs).

| Module | Rôle |
|---|---|
| `cli.py` | Table des commandes ; un module n'est importé que pour la commande lancée ; aide en français |
| `command.py` | Conventions : `Writes` et `--apply`, `CommandError`, options partagées, `require_input` / `require_ranges` / `require_volume` |
| `paths.py` | Noms et emplacements de tous les fichiers ; `Pair` pour une paire d'annuaires |
| `curation.py` | Corrections rejouables : clés, empreintes, capture, application, `CurationConflict`, écriture atomique des CSV |
| `document.py` | Le JSON des lignes (pages → `data_blocks` → `lines`) : lecture et parcours |
| `titles.py` | Niveau et texte des titres, racine `ROOT_UUID` |
| `pipeline/` | Une commande par étape : `ocr`, `extract`, `label`, `tabulate`, `assemble`, `tag`, `export`, `align_nw`, `align_dedupe`, `join`, `locate` |
| `crf/` | `labels`, `features`, `model` (python-crfsuite), `active_learning` (moteur de l'annotateur), `silver` et `evaluation` (audit) |
| `ner/` | `spans` (empans, `tagged_text`, Label Studio, texte sans Markdown), `gliner`, `suspicion`, `corpus`, `shapes`, `metrics`, `html` |
| `export/` | `layers` (les deux couches, fonctions pures), `braces` (groupes à accolade), `locations` (couche géographique), `schemas/` (JSON Schema) |
| `alignment/` | `records` (volumes, similarité, CSV des liens), `pair` (chargement d'une paire, bilans), `sections` (rubriques et leur patch), `patch` (patch des entrées, réancrage commun aux deux patchs), `nw`, `sequence`, `pair_hmm`, `review`, `export` (ordre naturel, CSV lisible) |
| `viewers/` | `soduco view` : `alignment.py` (Streamlit), `directory.html` et `ocr.html` (pages autonomes servies en local) |
| `devtools/` | `status`, gold (`ner_gold`, `alignment_gold`), NER (`ner_dataset` = `train-set`, `ner_train` = `train`), audits |
| `stats.py`, `reporting.py` | Bootstrap, intervalles, calibration ; mise en forme des rapports |

Chaque module de commande expose `add_arguments(parser)` et `run(args)`
(et `DESCRIPTION`, l'aide en clair). Options : l'essentiel d'abord, les
options d'expert dans le groupe « Réglages fins » (`fine_tuning`) ; mêmes
noms pour les mêmes choses partout (`--model` = un modèle entraîné,
`--force` = passer outre un refus, `--seed`, `--threshold`, `--margin`…).
Une erreur attendue lève `CommandError` (`Erreur : …`, code 1). Tests :
`uv run python -m unittest discover -s tests` ; mise en forme : `uv run
black src tests` puis `uv run ruff check src tests`.
