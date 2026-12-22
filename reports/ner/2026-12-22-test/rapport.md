# Audit NER SUBJ / DESC / ADDR

Généré par `soduco audit ner` le 2026-12-22 10:16 : gold `data/ner/gold.ls.json`, split **test**, 441 entrées relues (0 non relues ignorées) sur 306 pages, 1000 rééchantillonnages bootstrap par page. Métriques pondérées par le plan de sondage (représentatives du corpus entier). Conventions : `docs/guide_annotation_ner.md`.

## Résumé

Exactitude = part des entrées sans aucune correction à faire (métrique principale).

| système | exactitude | F1 SUBJ | F1 DESC | F1 ADDR | F1 micro | exactitude tokens | sans prédiction |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| ner.gliner-model | 0.980 [0.965 ; 0.990] | 0.987 [0.976 ; 0.994] | 0.956 [0.927 ; 0.978] | 0.996 [0.990 ; 0.999] | 0.988 [0.980 ; 0.994] | 0.987 [0.974 ; 0.995] | 0 |
| ner-2026-12-22.gliner-model | 0.986 [0.972 ; 0.996] | 0.992 [0.982 ; 0.998] | 0.961 [0.923 ; 0.986] | 0.997 [0.991 ; 0.999] | 0.991 [0.983 ; 0.997] | 0.989 [0.972 ; 0.998] | 0 |

## Comparaison appariée avec `ner.gliner-model`

| système | Δ exactitude | Δ F1 SUBJ | Δ F1 DESC | Δ F1 ADDR | Δ F1 micro | Δ exactitude tokens |
| :-- | --: | --: | --: | --: | --: | --: |
| ner-2026-12-22.gliner-model | +0.006 [+0.003 ; +0.010] ▲ | +0.005 [+0.003 ; +0.008] ▲ | +0.005 [-0.026 ; +0.025] | +0.001 [-0.000 ; +0.002] | +0.003 [-0.000 ; +0.006] | +0.002 [-0.004 ; +0.008] |

## Types d'erreurs

Part pondérée des entrées. *Signature* : segment manquant, en trop ou mal classé ; *frontière* : mêmes classes, bornes différentes.

| système | correct | signature | frontière |
| :-- | --: | --: | --: |
| ner.gliner-model | 0.980 | 0.018 | 0.002 |
| ner-2026-12-22.gliner-model | 0.986 | 0.013 | 0.001 |

## Exactitude par volume

| volume | n | ner.gliner-model | ner-2026-12-22.gliner-model |
| :-- | --: | --: | --: |
| `1803-1804_BNF-bpt6k124554j-LaTynnaAnXII` | 128 | 0.955 | 0.963 |
| `1807_AD75-PER292` | 111 | 0.995 | 0.997 |
| `1804-1805_BNF_bpt6k62915570_LaTynnaAnXI…` | 105 | 0.987 | 0.993 |
| `1808_AD75-PER292` | 97 | 0.989 | 0.997 |

## Exactitude par strate du tirage

Au sein d'une strate, toutes les entrées ont le même poids.

| stratum | n | ner.gliner-model | ner-2026-12-22.gliner-model |
| :-- | --: | --: | --: |
| `courant` | 212 | 0.991 | 0.991 |
| `forme rare` | 81 | 0.951 | 0.988 |
| `désaccord` | 75 | 0.573 | 0.787 |
| `signature rare` | 73 | 0.959 | 0.959 |

## Exactitude par profil typographique (15 plus fréquents)

| profile | n | ner.gliner-model | ner-2026-12-22.gliner-model |
| :-- | --: | --: | --: |
| `2virg` | 77 | 1.000 | 1.000 |
| `tiret·2virg` | 71 | 0.998 | 0.999 |
| `paren·2virg` | 42 | 0.968 | 0.985 |
| `paren·tiret·2virg` | 35 | 0.931 | 0.950 |
| `et·renvoi·sans-num·1virg` | 17 | 1.000 | 1.000 |
| `3virg` | 16 | 0.934 | 0.934 |
| `renvoi·sans-num·0virg` | 15 | 1.000 | 1.000 |
| `paren·3virg` | 13 | 0.939 | 0.956 |
| `et·4+virg` | 12 | 0.982 | 0.982 |
| `sans-num·1virg` | 10 | 1.000 | 1.000 |
| `et·renvoi·sans-num·0virg` | 8 | 1.000 | 1.000 |
| `et·3virg` | 7 | 1.000 | 1.000 |
| `paren·sans-num·0virg` | 7 | 1.000 | 1.000 |
| `paren·et·4+virg` | 7 | 0.782 | 1.000 |
| `sans-num·2virg` | 7 | 1.000 | 1.000 |

## Score de confiance comme outil de relecture

Incertitude d'une entrée = 1 − score minimal de ses empans. AUC : probabilité qu'une entrée erronée soit plus incertaine qu'une entrée correcte. Colonnes suivantes : part des erreurs trouvées en relisant les k % d'entrées les plus incertaines (non pondéré, sur l'échantillon gold).

| système | AUC | relire 5% | relire 10% | relire 20% | relire 30% |
| :-- | --: | --: | --: | --: | --: |
| ner.gliner-model | 0.577 | 0.220 | 0.220 | 0.317 | 0.366 |
| ner-2026-12-22.gliner-model | 0.897 | 0.455 | 0.545 | 0.727 | 0.909 |

## Entrées suspectes (`ner_suspect`, `--min-score` 0.9)

Drapeau de `soduco tag` (`soduco/ner/suspicion.py`). *Signalées* : part des entrées signalées ; *erreurs attrapées* : part des entrées erronées qui sont signalées ; *précision* : part des signalées qui sont erronées. Valeurs pondérées (corpus entier), puis nombres bruts sur l'échantillon gold. Une ligne par motif, puis le seuil de score balayé pour le drapeau complet.

### `ner.gliner-model`

|  | signalées | erreurs attrapées | précision | brut : signalées | brut : erreurs attrapées |
| :-- | --: | --: | --: | --: | --: |
| **drapeau (≥ 1 motif)** | 0.008 | 0.366 | 0.869 | 15 / 441 | 10 / 41 |
| aucun empan | 0.000 | 0.000 | – | 0 / 441 | 0 / 41 |
| score bas | 0.007 | 0.299 | 0.845 | 11 / 441 | 6 / 41 |
| texte non couvert | 0.007 | 0.327 | 1.000 | 7 / 441 | 7 / 41 |
| SUBJ absent en tête | 0.000 | 0.000 | – | 0 / 441 | 0 / 41 |
| signature inhabituelle | 0.000 | 0.000 | – | 0 / 441 | 0 / 41 |
| drapeau, `--min-score` 0.5 | 0.007 | 0.327 | 1.000 | 7 / 441 | 7 / 41 |
| drapeau, `--min-score` 0.7 | 0.007 | 0.340 | 0.963 | 9 / 441 | 8 / 41 |
| drapeau, `--min-score` 0.8 | 0.007 | 0.340 | 0.929 | 10 / 441 | 8 / 41 |
| drapeau, `--min-score` 0.9 | 0.008 | 0.366 | 0.869 | 15 / 441 | 10 / 41 |
| drapeau, `--min-score` 0.95 | 0.009 | 0.387 | 0.845 | 19 / 441 | 12 / 41 |
| drapeau, `--min-score` 0.99 | 0.010 | 0.387 | 0.781 | 23 / 441 | 12 / 41 |

### `ner-2026-12-22.gliner-model`

|  | signalées | erreurs attrapées | précision | brut : signalées | brut : erreurs attrapées |
| :-- | --: | --: | --: | --: | --: |
| **drapeau (≥ 1 motif)** | 0.012 | 0.736 | 0.892 | 13 / 441 | 9 / 22 |
| aucun empan | 0.000 | 0.000 | – | 0 / 441 | 0 / 22 |
| score bas | 0.007 | 0.396 | 0.816 | 10 / 441 | 6 / 22 |
| texte non couvert | 0.005 | 0.359 | 1.000 | 4 / 441 | 4 / 22 |
| SUBJ absent en tête | 0.000 | 0.000 | – | 0 / 441 | 0 / 22 |
| signature inhabituelle | 0.000 | 0.000 | – | 0 / 441 | 0 / 22 |
| drapeau, `--min-score` 0.5 | 0.005 | 0.359 | 1.000 | 4 / 441 | 4 / 22 |
| drapeau, `--min-score` 0.7 | 0.010 | 0.705 | 0.974 | 8 / 441 | 7 / 22 |
| drapeau, `--min-score` 0.8 | 0.010 | 0.705 | 0.944 | 10 / 441 | 7 / 22 |
| drapeau, `--min-score` 0.9 | 0.012 | 0.736 | 0.892 | 13 / 441 | 9 / 22 |
| drapeau, `--min-score` 0.95 | 0.013 | 0.754 | 0.819 | 17 / 441 | 10 / 22 |
| drapeau, `--min-score` 0.99 | 0.016 | 0.792 | 0.710 | 27 / 441 | 12 / 22 |

## Exemples d'erreurs

Liste complète : `erreurs.csv`. Ci-dessous, jusqu'à 15 erreurs de `ner.gliner-model`.

| type | gold | prédit |
| :-- | :-- | :-- |
| signature | `<SUBJ>Lachaux (de)</SUBJ>, <ADDR>rue Saint-Florentin, 11.</ADDR>` | `<SUBJ>Lachaux</SUBJ> <DESC>(de)</DESC>, <ADDR>rue Saint-Florentin, 11.</ADDR>` |
| signature | `<SUBJ>Beaubis-de-Quincy, (Madame Ve.) (de Candie),</SUBJ> <ADDR>rue des Bons-Enfans, 26.</ADDR>` | `<SUBJ>Beaubis-de-Quincy, (Madame Ve.)</SUBJ> <DESC>(de Candie)</DESC>, <ADDR>rue des Bons-Enfans, 26.</ADDR>` |
| frontière | `<SUBJ>Dreyer ( le baron de )</SUBJ>, <DESC>(ambassadeur du Danemarck)</DESC>, <ADDR>R. S. Dominique, 176.—F. de Gren.</ADDR>` | `<SUBJ>Dreyer</SUBJ> <DESC>( le baron de ), (ambassadeur du Danemarck)</DESC>, <ADDR>R. S. Dominique, 176.—F. de Gren.</ADDR>` |
| signature | `<SUBJ>Lebrun</SUBJ> <DESC>(Café du Berceau Lyrique),</DESC> <ADDR>Palais du Tribunal, gal. de pierre, 103.</ADDR>` | `<SUBJ>Lebrun (Café du Berceau Lyrique)</SUBJ>, <ADDR>Palais du Tribunal, gal. de pierre, 103.</ADDR>` |
| signature | `<SUBJ>Dehemant (ve.)</SUBJ>, <ADDR>R. de la Fraternité, 64.</ADDR>` | `<SUBJ>Dehemant</SUBJ> <DESC>(ve.)</DESC>, <ADDR>R. de la Fraternité, 64.</ADDR>` |
| frontière | `<SUBJ>Guillain (mad.)</SUBJ> <DESC>(farines)</DESC>, <ADDR>R. Mont- martre, vis-à-vis celle du Jour.</ADDR>` | `<SUBJ>Guillain</SUBJ> <DESC>(mad.) (farines)</DESC>, <ADDR>R. Mont- martre, vis-à-vis celle du Jour.</ADDR>` |
| frontière | `<SUBJ>Zurcher (J. J.) et comp.</SUBJ>, <DESC>tient entrepôt de la manuf. de toiles peintes de J. J. Zurcher et comp. à Cernéy, près Mulhausen</DESC>; <ADDR>rue…` | `<SUBJ>Zurcher (J. J.) et comp.</SUBJ>, <DESC>tient entrepôt de la manuf. de toiles peintes de J. J. Zurcher et comp</DESC>. <ADDR>à Cernéy, près Mulhausen; rue…` |
| frontière | `<SUBJ>Delaunois (veuve)</SUBJ> <DESC>et Lemoir</DESC>, <ADDR>R. des Bourdonnais, 354. — G. Françaises.</ADDR>` | `<SUBJ>Delaunois</SUBJ> <DESC>(veuve) et Lemoir</DESC>, <ADDR>R. des Bourdonnais, 354. — G. Françaises.</ADDR>` |
| signature | `<SUBJ>Bagné (veuve)</SUBJ>, <ADDR>R. de la Monnoie, 17. — Muséum.</ADDR>` | `<SUBJ>Bagné</SUBJ> <DESC>(veuve)</DESC>, <ADDR>R. de la Monnoie, 17. — Muséum.</ADDR>` |
| signature | `<SUBJ>Schey, (R)</SUBJ> <DESC>manufacture d'acier poli en tout genre, bijouterie en acier, et quincaillerie fine</DESC>, <ADDR>3, rue du Faub.-St.-Denis, 93.</…` | `<SUBJ>Schey, (R)</SUBJ> <DESC>manufacture d'acier poli en tout genre, bijouterie en acier, et quincaillerie fine</DESC>, 3, rue du Faub.-St.-Denis, 93.` |
| signature | `<SUBJ>Richelieu (de)</SUBJ>, <ADDR>R. Neuve des Mathurins, 839.—Pl. Vend.</ADDR>` | `<SUBJ>Richelieu</SUBJ> <DESC>(de)</DESC>, <ADDR>R. Neuve des Mathurins, 839.—Pl. Vend.</ADDR>` |
| signature | `<SUBJ>Bouffiers (ve. de)</SUBJ>, <ADDR>R. Ville l'Evêque, 1298.</ADDR>` | `<SUBJ>Bouffiers</SUBJ> <DESC>(ve. de)</DESC>, <ADDR>R. Ville l'Evêque, 1298.</ADDR>` |
| signature | `<SUBJ>Bibliothèque Commerciale</SUBJ>, <DESC>par J. Peuchet, ouvrage destiné à répandre les connaissances relatives au commerce, à la navigation, etc. Prix de …` | `<SUBJ>Bibliothèque Commerciale, par J. Peuchet</SUBJ>, <DESC>ouvrage destiné à répandre les connaissances relatives au commerce, à la navigation, etc. Prix de …` |
| signature | `<SUBJ>Rochard</SUBJ> <DESC>(en gros), domicilié à Mâcon,</DESC> <ADDR>pied à terre R. de Bièvre, 5. — Pl.</ADDR>` | `<SUBJ>Rochard</SUBJ> <DESC>(en gros)</DESC>, domicilié à Mâcon, pied à terre R. de Bièvre, 5. — Pl.` |
| signature | `<SUBJ>Bourgogne (de)</SUBJ>, <ADDR>R. Neuve du Luxembourg, 141. — Pl. Vend.</ADDR>` | `<SUBJ>Bourgogne</SUBJ> <DESC>(de)</DESC>, <ADDR>R. Neuve du Luxembourg, 141. — Pl. Vend.</ADDR>` |
