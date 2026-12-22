# Audit NER SUBJ / DESC / ADDR

Généré par `soduco audit ner` le 2026-12-22 10:15 : gold `data/ner/gold.ls.json`, split **dev**, 159 entrées relues (0 non relues ignorées) sur 119 pages, 1000 rééchantillonnages bootstrap par page. Métriques pondérées par le plan de sondage (représentatives du corpus entier). Conventions : `docs/guide_annotation_ner.md`.

## Résumé

Exactitude = part des entrées sans aucune correction à faire (métrique principale).

| système | exactitude | F1 SUBJ | F1 DESC | F1 ADDR | F1 micro | exactitude tokens | sans prédiction |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| ner.gliner-model | 0.974 [0.958 ; 0.985] | 0.983 [0.971 ; 0.991] | 0.931 [0.863 ; 0.964] | 0.993 [0.983 ; 0.999] | 0.982 [0.971 ; 0.990] | 0.981 [0.960 ; 0.994] | 0 |
| ner-2026-12-22.gliner-model | 0.990 [0.980 ; 0.997] | 0.994 [0.985 ; 0.998] | 0.981 [0.957 ; 0.996] | 0.995 [0.985 ; 1.000] | 0.993 [0.985 ; 0.998] | 0.996 [0.992 ; 0.999] | 0 |

## Comparaison appariée avec `ner.gliner-model`

| système | Δ exactitude | Δ F1 SUBJ | Δ F1 DESC | Δ F1 ADDR | Δ F1 micro | Δ exactitude tokens |
| :-- | --: | --: | --: | --: | --: | --: |
| ner-2026-12-22.gliner-model | +0.016 [+0.008 ; +0.026] ▲ | +0.011 [+0.004 ; +0.020] ▲ | +0.050 [+0.026 ; +0.096] ▲ | +0.002 [-0.001 ; +0.007] | +0.011 [+0.005 ; +0.018] ▲ | +0.015 [+0.005 ; +0.032] ▲ |

## Types d'erreurs

Part pondérée des entrées. *Signature* : segment manquant, en trop ou mal classé ; *frontière* : mêmes classes, bornes différentes.

| système | correct | signature | frontière |
| :-- | --: | --: | --: |
| ner.gliner-model | 0.974 | 0.023 | 0.003 |
| ner-2026-12-22.gliner-model | 0.990 | 0.007 | 0.003 |

## Exactitude par volume

| volume | n | ner.gliner-model | ner-2026-12-22.gliner-model |
| :-- | --: | --: | --: |
| `1804-1805_BNF_bpt6k62915570_LaTynnaAnXI…` | 48 | 0.974 | 0.985 |
| `1803-1804_BNF-bpt6k124554j-LaTynnaAnXII` | 44 | 0.956 | 1.000 |
| `1808_AD75-PER292` | 39 | 0.994 | 0.993 |
| `1807_AD75-PER292` | 28 | 0.969 | 0.978 |

## Exactitude par strate du tirage

Au sein d'une strate, toutes les entrées ont le même poids.

| stratum | n | ner.gliner-model | ner-2026-12-22.gliner-model |
| :-- | --: | --: | --: |
| `courant` | 60 | 1.000 | 1.000 |
| `forme rare` | 37 | 0.919 | 0.946 |
| `signature rare` | 31 | 0.839 | 0.968 |
| `désaccord` | 31 | 0.387 | 0.806 |

## Exactitude par profil typographique (15 plus fréquents)

| profile | n | ner.gliner-model | ner-2026-12-22.gliner-model |
| :-- | --: | --: | --: |
| `2virg` | 23 | 1.000 | 1.000 |
| `paren·2virg` | 16 | 0.956 | 0.991 |
| `paren·tiret·2virg` | 16 | 0.928 | 0.992 |
| `tiret·2virg` | 16 | 0.989 | 0.989 |
| `et·4+virg` | 7 | 0.753 | 0.753 |
| `3virg` | 6 | 1.000 | 1.000 |
| `paren·3virg` | 5 | 0.891 | 0.891 |
| `sans-num·1virg` | 5 | 1.000 | 0.949 |
| `paren·sans-num·0virg` | 5 | 1.000 | 1.000 |
| `et·2virg` | 5 | 1.000 | 1.000 |
| `sans-num·2virg` | 5 | 1.000 | 1.000 |
| `renvoi·sans-num·0virg` | 4 | 1.000 | 1.000 |
| `paren·et·2virg` | 4 | 0.956 | 1.000 |
| `et·renvoi·sans-num·0virg` | 3 | 1.000 | 1.000 |
| `sans-num·0virg` | 3 | 0.667 | 1.000 |

## Score de confiance comme outil de relecture

Incertitude d'une entrée = 1 − score minimal de ses empans. AUC : probabilité qu'une entrée erronée soit plus incertaine qu'une entrée correcte. Colonnes suivantes : part des erreurs trouvées en relisant les k % d'entrées les plus incertaines (non pondéré, sur l'échantillon gold).

| système | AUC | relire 5% | relire 10% | relire 20% | relire 30% |
| :-- | --: | --: | --: | --: | --: |
| ner.gliner-model | 0.493 | 0.074 | 0.148 | 0.259 | 0.333 |
| ner-2026-12-22.gliner-model | 0.919 | 0.333 | 0.556 | 0.889 | 0.889 |

## Entrées suspectes (`ner_suspect`, `--min-score` 0.9)

Drapeau de `soduco tag` (`soduco/ner/suspicion.py`). *Signalées* : part des entrées signalées ; *erreurs attrapées* : part des entrées erronées qui sont signalées ; *précision* : part des signalées qui sont erronées. Valeurs pondérées (corpus entier), puis nombres bruts sur l'échantillon gold. Une ligne par motif, puis le seuil de score balayé pour le drapeau complet.

### `ner.gliner-model`

|  | signalées | erreurs attrapées | précision | brut : signalées | brut : erreurs attrapées |
| :-- | --: | --: | --: | --: | --: |
| **drapeau (≥ 1 motif)** | 0.018 | 0.376 | 0.556 | 17 / 159 | 10 / 27 |
| aucun empan | 0.000 | 0.000 | – | 0 / 159 | 0 / 27 |
| score bas | 0.009 | 0.067 | 0.194 | 8 / 159 | 2 / 27 |
| texte non couvert | 0.008 | 0.321 | 1.000 | 8 / 159 | 8 / 27 |
| SUBJ absent en tête | 0.002 | 0.085 | 1.000 | 1 / 159 | 1 / 27 |
| signature inhabituelle | 0.001 | 0.021 | 0.500 | 2 / 159 | 1 / 27 |
| drapeau, `--min-score` 0.5 | 0.009 | 0.342 | 0.942 | 10 / 159 | 9 / 27 |
| drapeau, `--min-score` 0.7 | 0.013 | 0.342 | 0.681 | 13 / 159 | 9 / 27 |
| drapeau, `--min-score` 0.8 | 0.014 | 0.376 | 0.701 | 14 / 159 | 10 / 27 |
| drapeau, `--min-score` 0.9 | 0.018 | 0.376 | 0.556 | 17 / 159 | 10 / 27 |
| drapeau, `--min-score` 0.95 | 0.020 | 0.376 | 0.486 | 21 / 159 | 10 / 27 |
| drapeau, `--min-score` 0.99 | 0.022 | 0.376 | 0.438 | 22 / 159 | 10 / 27 |

### `ner-2026-12-22.gliner-model`

|  | signalées | erreurs attrapées | précision | brut : signalées | brut : erreurs attrapées |
| :-- | --: | --: | --: | --: | --: |
| **drapeau (≥ 1 motif)** | 0.007 | 0.527 | 0.732 | 8 / 159 | 5 / 9 |
| aucun empan | 0.000 | 0.000 | – | 0 / 159 | 0 / 9 |
| score bas | 0.005 | 0.302 | 0.684 | 4 / 159 | 2 / 9 |
| texte non couvert | 0.002 | 0.171 | 1.000 | 2 / 159 | 2 / 9 |
| SUBJ absent en tête | 0.001 | 0.086 | 1.000 | 1 / 159 | 1 / 9 |
| signature inhabituelle | 0.001 | 0.053 | 0.500 | 2 / 159 | 1 / 9 |
| drapeau, `--min-score` 0.5 | 0.003 | 0.225 | 0.808 | 4 / 159 | 3 / 9 |
| drapeau, `--min-score` 0.7 | 0.003 | 0.225 | 0.678 | 5 / 159 | 3 / 9 |
| drapeau, `--min-score` 0.8 | 0.003 | 0.225 | 0.678 | 5 / 159 | 3 / 9 |
| drapeau, `--min-score` 0.9 | 0.007 | 0.527 | 0.732 | 8 / 159 | 5 / 9 |
| drapeau, `--min-score` 0.95 | 0.008 | 0.527 | 0.654 | 9 / 159 | 5 / 9 |
| drapeau, `--min-score` 0.99 | 0.014 | 0.743 | 0.553 | 13 / 159 | 6 / 9 |

## Exemples d'erreurs

Liste complète : `erreurs.csv`. Ci-dessous, jusqu'à 15 erreurs de `ner.gliner-model`.

| type | gold | prédit |
| :-- | :-- | :-- |
| signature | `<SUBJ>Mongollier</SUBJ> <DESC>(mach. conservateur du Conserv. des Arts</DESC>, <ADDR>à S. Martin des Ch.</ADDR>` | `<SUBJ>Mongollier</SUBJ> <DESC>(mach. conservateur du Conserv. des Arts</DESC>, à S. Martin des Ch.` |
| signature | `<SUBJ>Lemoce, (mad.)</SUBJ>, <ADDR>rue de l'Arcade, 11.</ADDR>` | `<SUBJ>Lemoce</SUBJ><DESC>, (mad.)</DESC>, <ADDR>rue de l'Arcade, 11.</ADDR>` |
| signature | `<SUBJ>Garidesini (de)</SUBJ>, <ADDR>Q. Malaquais, 1913.</ADDR>` | `<SUBJ>Garidesini</SUBJ> <DESC>(de)</DESC>, <ADDR>Q. Malaquais, 1913.</ADDR>` |
| signature | `<SUBJ>Verduc (veuve)</SUBJ>, <ADDR>R. d'Anjou, 969. — Roule.</ADDR>` | `<SUBJ>Verduc</SUBJ> <DESC>(veuve)</DESC>, <ADDR>R. d'Anjou, 969. — Roule.</ADDR>` |
| frontière | `<SUBJ>Noleau ( veuve ) et fils</SUBJ> <DESC>( flaconn. )</DESC> , <ADDR>R. Bourg l'Abbé , 17.</ADDR>` | `<SUBJ>Noleau</SUBJ> <DESC>( veuve ) et fils ( flaconn. )</DESC> , <ADDR>R. Bourg l'Abbé , 17.</ADDR>` |
| signature | `<SUBJ>Ferriot (veuve)</SUBJ>, <ADDR>R. de la Réunion, 204.</ADDR>` | `<SUBJ>Ferriot</SUBJ> <DESC>(veuve)</DESC>, <ADDR>R. de la Réunion, 204.</ADDR>` |
| signature | `<SUBJ>Berthé (aîné)</SUBJ>, <ADDR>R. Vivienne, 44. — Mail.</ADDR>` | `<SUBJ>Berthé</SUBJ> <DESC>(aîné)</DESC>, <ADDR>R. Vivienne, 44. — Mail.</ADDR>` |
| signature | `<SUBJ>Luxembourg (de)</SUBJ>, <ADDR>rue de Grenelle-Saint-Honoré, 55.</ADDR>` | `<SUBJ>Luxembourg</SUBJ> <DESC>(de)</DESC>, <ADDR>rue de Grenelle-Saint-Honoré, 55.</ADDR>` |
| signature | `<SUBJ>Stueker ( dame )</SUBJ>, <ADDR>R. de Sèvres, 1263.—Ouest</ADDR>` | `<SUBJ>Stueker</SUBJ> <DESC>( dame )</DESC>, <ADDR>R. de Sèvres, 1263.—Ouest</ADDR>` |
| frontière | `<SUBJ>Papenueim (le baron de)</SUBJ> <DESC>(envoyé de Hesse Darmstadt)</DESC>, <ADDR>R. de Clichy, 27.</ADDR>` | `<SUBJ>Papenueim</SUBJ> <DESC>(le baron de) (envoyé de Hesse Darmstadt)</DESC>, <ADDR>R. de Clichy, 27.</ADDR>` |
| signature | `<SUBJ>Gins</SUBJ>, <DESC>joaill. Voyez Polak, (Manus) Gins et comp.</DESC>` | `<SUBJ>Gins</SUBJ>, joaill. Voyez Polak, (Manus) Gins et comp.` |
| signature | `<SUBJ>S. Chamant (de)</SUBJ>, <ADDR>Q. de l'Unité, 1874.</ADDR>` | `<SUBJ>S. Chamant</SUBJ> <DESC>(de)</DESC>, <ADDR>Q. de l'Unité, 1874.</ADDR>` |
| signature | `<SUBJ>Lepaire</SUBJ>, <ADDR>Marché Boulainvilliers, R. du Bacq, 1-740. — Grenelle.</ADDR>` | `<SUBJ>Lepaire</SUBJ>, <DESC>Marché Boulainvilliers</DESC>, <ADDR>R. du Bacq, 1-740. — Grenelle.</ADDR>` |
| signature | `<SUBJ>Lebon</SUBJ>, <DESC>eau de Mélisse, dite des Carmes; voyez Mira et Lebon.</DESC>` | `<SUBJ>Lebon</SUBJ>, eau de Mélisse, dite des Carmes; voyez Mira et Lebon.` |
| signature | `<SUBJ>Cabasson (jeune)</SUBJ>, <ADDR>Palais du Tribunal, 86. — Butte des Moul.</ADDR>` | `<SUBJ>Cabasson</SUBJ> <DESC>(jeune)</DESC>, <ADDR>Palais du Tribunal, 86. — Butte des Moul.</ADDR>` |
