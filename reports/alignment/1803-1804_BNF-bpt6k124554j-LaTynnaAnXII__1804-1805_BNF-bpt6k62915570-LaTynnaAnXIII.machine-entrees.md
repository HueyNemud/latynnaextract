# Audit des alignements sur le gold des entrées — 1803-1804_BNF-bpt6k124554j-LaTynnaAnXII ⟷ 1804-1805_BNF-bpt6k62915570-LaTynnaAnXIII

Gold : `data/alignment/1803-1804_BNF-bpt6k124554j-LaTynnaAnXII__1804-1805_BNF-bpt6k62915570-LaTynnaAnXIII.machine-entrees.csv` (148 entrées étiquetées, 0 exclues). nw : `annuaires/alignments/1803-1804_BNF-bpt6k124554j-LaTynnaAnXII__1804-1805_BNF-bpt6k62915570-LaTynnaAnXIII.nw.csv` (11931 liens, sans patch) ; splink : `annuaires/alignments/1803-1804_BNF-bpt6k124554j-LaTynnaAnXII__1804-1805_BNF-bpt6k62915570-LaTynnaAnXIII.splink.csv` (11931 liens, sans patch). IC 95 % : 2000 rééchantillonnages bootstrap stratifiés (graine 0).

Lien juste : vers une candidate marquée `x` (une parmi plusieurs suffit). Précision = liens justes / liens ; rappel = liens justes / entrées avec correspondante ; exactitude = entrées bien traitées / entrées. Mesures estimées sur l'annuaire de gauche à partir des strates (les entrées sans rubrique sont hors champ).

**Étiquettes posées par une machine, pas encore validées par un humain** : estimations provisoires, à ne pas citer comme une mesure de la qualité.

## Ensemble des strates

113 entrées, représentant 17458 entrées de gauche ; dont 86 avec une correspondante.

| méthode | précision | rappel | exactitude | effectifs (efficaces) | liens (est.) | liens faux (est.) | manquées (est.) |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| nw | 0.975 [0.949 ; 0.992] | 0.885 [0.826 ; 0.944] | 0.896 [0.840 ; 0.945] | 78 (61) / 86 (67) / 113 (90) | 11931 | 304 | 1511 |
| splink | 0.992 [0.980 ; 1.000] | 0.897 [0.840 ; 0.952] | 0.917 [0.868 ; 0.960] | 74 (60) / 86 (67) / 113 (90) | 11884 | 96 | 1350 |

Effectifs : liens / entrées avec correspondante / entrées de l'échantillon, sur lesquels reposent les trois mesures ; entre parenthèses, l'effectif efficace, plus petit quand quelques entrées pèsent beaucoup.

Écart splink − nw (bootstrap ; ▲ / ▼ : intervalle qui exclut zéro ; trop étroit si une méthode est à 1.000) :

|  | précision | rappel | exactitude |
| :-- | --: | --: | --: |
| splink − nw | +0.017 [+0.000 ; +0.039] ▲ | +0.012 [-0.032 ; +0.063] | +0.021 [-0.014 ; +0.062] |

## Sans les étiquettes incertaines

94 entrées, représentant 17458 entrées de gauche ; dont 75 avec une correspondante.

| méthode | précision | rappel | exactitude | effectifs (efficaces) | liens (est.) | liens faux (est.) | manquées (est.) |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| nw | 0.991 [0.976 ; 1.000] | 0.929 [0.867 ; 1.000] | 0.942 [0.887 ; 0.994] | 74 (61) / 75 (62) / 94 (77) | 11931 | 113 | 904 |
| splink | 1.000 [0.940 ; 1.000] | 0.956 [0.899 ; 0.996] | 0.968 [0.925 ; 0.997] | 71 (59) / 75 (62) / 94 (77) | 12161 | 0 | 562 |

Effectifs : liens / entrées avec correspondante / entrées de l'échantillon, sur lesquels reposent les trois mesures ; entre parenthèses, l'effectif efficace, plus petit quand quelques entrées pèsent beaucoup.

Écart splink − nw (bootstrap ; ▲ / ▼ : intervalle qui exclut zéro ; trop étroit si une méthode est à 1.000) :

|  | précision | rappel | exactitude |
| :-- | --: | --: | --: |
| splink − nw | +0.009 [+0.000 ; +0.024] | +0.027 [-0.034 ; +0.092] | +0.026 [-0.018 ; +0.079] |

## Par strate (effectifs bruts)

| strate | entrées | avec corresp. | nw justes / faux / manquées | nw exactitude | splink justes / faux / manquées | splink exactitude |
| :-- | --: | --: | --: | --: | --: | --: |
| contexte-bas | 10 | 7 | 7 / 3 / 0 | 0.70 | 5 / 1 / 2 | 0.70 |
| ancre | 28 | 28 | 28 / 0 / 0 | 1.00 | 28 / 0 / 0 | 1.00 |
| seule | 25 | 6 | 0 / 0 / 6 | 0.76 | 2 / 0 / 4 | 0.84 |
| homonyme | 10 | 9 | 9 / 1 / 0 | 0.90 | 9 / 0 / 0 | 1.00 |
| hors-rubrique | 10 | 7 | 0 / 0 / 7 | 0.30 | 0 / 0 / 7 | 0.30 |
| residuel | 10 | 9 | 9 / 1 / 0 | 0.90 | 9 / 1 / 0 | 0.90 |
| contexte | 20 | 20 | 20 / 0 / 0 | 1.00 | 19 / 0 / 1 | 0.95 |
| desaccord | 35 | 28 | 13 / 3 / 15 | 0.49 | 17 / 5 / 11 | 0.57 |

## Désaccords nw / splink

35 entrées tirées parmi celles où les deux méthodes ne donnaient pas le même lien au tirage (chacune en représente 56.5). Les deux méthodes ne peuvent être toutes deux justes que si l'entrée a plusieurs bonnes réponses.

| verdict | entrées | entrées (est.) |
| :-- | --: | --: |
| splink juste, nw faux | 18 | 1017 |
| nw juste, splink faux | 15 | 848 |
| toutes deux justes | 2 | 113 |

## Entrées mal traitées

### nw (36)

| n | strate | étiquette | gauche | lien proposé | attendu |
| --: | :-- | :-- | :-- | :-- | :-- |
| 10 | hors-rubrique | incertaine | `Malès, tribun.` | `—` | `Malès, R. de Tournon, 1139.` |
| 12 | contexte-bas |  | `Leblanc (Me.), Q. de Chajllor, 52.` | `Lebel (Ve.), R. et Div. Poissonnière, 3.` | `aucune` |
| 17 | seule | incertaine | `Prieur, R. S. Honoré, 103. — H. au Bled.` | `—` | `Prieur, R. S. Honoré, 103. — H. au Bl.` |
| 31 | hors-rubrique | incertaine | `Dufour, jurisconsulte.` | `—` | `Dufour, R. Pavée S. André des Arcs, 13.` |
| 32 | hors-rubrique | incertaine | `Dufriche-Foulaines, jurisconsulte.` | `—` | `Dufriche-Foulaine, R. N. S. Augustin, 738. ‖ Dufriche-Foula…` |
| 48 | seule | incertaine | `Hautot et Audenet, R. Projettée, 3. — Lepelletier.` | `—` | `Audenet (J.), et comp., R. Projettée, 3.—Lepelletier. ‖ Aud…` |
| 56 | seule |  | `Rousselet, Place Thionville, 13. — Pont Neuf.` | `—` | `Rousselet (Et. P.), Pl. Thionville, 13.` |
| 67 | seule | incertaine | `Lebrun de Rochemont (Manche), R. Egalité, 12.` | `—` | `Lebrun, R. Cassette, 28.` |
| 68 | homonyme | incertaine | `Carré, R. Faydeau, 238. — Lepelletier.` | `Carré, R. Taitbout, 18. — Mont Bl.` | `aucune` |
| 73 | seule |  | `Dubergié, R. N. du Luxembourg, 158.` | `—` | `Dubergier, R. Caumartin, 756.—P. V.` |
| 75 | contexte-bas | incertaine | `Montre, Place Vendôme, 11.` | `Moutz, Place Vendôme, 109.` | `aucune` |
| 77 | hors-rubrique | incertaine | `Brunetiere aîné, jurisconsulte.` | `—` | `Brunetière aîné, R. Hyacinthe, 675.—Th.` |
| 85 | hors-rubrique | incertaine | `Bellart, jurisconsulte.` | `—` | `Bellart.` |
| 88 | hors-rubrique | incertaine | `Boutteville, tribun.` | `—` | `Boutteville, R. S. Pierre, 8.—Mail.` |
| 89 | seule |  | `Martignon, R. de la G. Truanderie, 11. — B. Conseil.` | `—` | `Martignon (en gros et commissionn.), R. de la Grande Truand…` |
| 98 | hors-rubrique | incertaine | `Portalis, jurisconsulte, conseil. d'Etat, chargé de toutes …` | `—` | `Portalis, R. de l'Université, 278.` |
| 99 | residuel | incertaine | `Rougelot (en vins), R. et Div. de la Fraternité, 105.` | `Rouillon (en vins), R. et Div. de la Fraternité, 60.` | `aucune` |
| 111 | contexte-bas |  | `Didier (Me.), R. N. des Mathurins, 683.` | `Diere (Me.), R. N. S. Roch, 140.` | `aucune` |
| 114 | desaccord |  | `Lamarche, R. du Foin, 265.—Therm.` | `—` | `Delamarche, R. du Foin, 265. — Ther. ‖ Lamarche (en fab. de…` |
| 115 | desaccord |  | `Goard, R. de Charonne, 176. — Montreuil.` | `—` | `Gord (bois de sciage), R. Charonne, 156. — Montreuil.` |
| 116 | desaccord |  | `Avisse (grav.), R. de la Lanterne, 6. — Cité.` | `—` | `Avisse (sur bijoux), R. de la Lanterne, 6. — Cité.` |
| 117 | desaccord |  | `Raby, R. Pargevin, 219. — Mail.` | `—` | `Raby (en gros), R. Pagevin, 219. — Mail.` |
| 118 | desaccord | incertaine | `Philipon, R. du Faub. S. Martin, 2. — Bondy.` | `Papillon, R. du Faub. S. Martin, 106.—Bondy.` | `aucune` |
| 119 | desaccord |  | `Beguinot (Ardennes), R. S. Honoré, petit hôtel de Noailles.` | `—` | `Beguinot ( des Ardennes ), R. Saint-Honoré, petit hôtel de …` |
| 120 | desaccord |  | `Normand, R. de Seine, 1135. — Plantes.` | `—` | `Normand (bois carré), Chemin le long de la Rivière, 4, et R…` |
| 121 | desaccord |  | `Butillier, R. Basse Porte S. Denis, 15.` | `—` | `Boutillier, R. Basse, Porte S. Denis, 16.` |
| 122 | desaccord |  | `Guedon (Mme.), R. S. Denis, 179. — Amis de la Patrie.` | `—` | `Guesdon, R. S. Denis, 178. — A. de la P.` |
| 125 | desaccord |  | `Bertrand, R. S. Dominique, 173. — Gr.` | `Bertrand, R. de Bussy, 1048. — Unité` | `aucune` |
| 128 | desaccord |  | `GAUDIN, *ministre* (1).` | `—` | `S. Ex. M. GAUDIN, *Ministre* (1).` |
| 132 | desaccord |  | `\* Lauberdière (Maine et Loire).` | `—` | `Lauberdiere ( de Maine et Loire ), R. Jacob, 39.` |
| 134 | desaccord | incertaine | `Merlin, R. Grenéta, 5. — Amis de la Patrie.` | `Merlot, R. S. Denis, 18. — Amis de la P.` | `aucune` |
| 136 | desaccord |  | `Langlois (Mme.), R. S. Honoré, 497. — Contrat Social.` | `—` | `Langlois, R. S. Honoré, 497.—C. Soc.` |
| 139 | desaccord | incertaine | `Bonnet, jurisconsulte.` | `—` | `Bonnet, *jurisconsulte*, R. du Sentier, 34. ‖ Bonnet, R. du…` |
| 140 | desaccord |  | `\* Boulard (Seine), R. S. André des Arcs, 28.` | `—` | `Boulard ( de la Seine ), R. Saint-André-des-Arts, 28.` |
| 146 | desaccord |  | `Bellot, R. du Petit Lion, 38. — Bon Conseil.` | `—` | `Bellot et Sterlin, R. du Petit Lion, 38.` |
| 148 | desaccord | incertaine | `Sauvier (Mlle.), R. Helvétius, 679.` | `—` | `Savin, R. Helvétius, 679.—Lepel.` |

### splink (31)

| n | strate | étiquette | gauche | lien proposé | attendu |
| --: | :-- | :-- | :-- | :-- | :-- |
| 1 | contexte-bas |  | `Pignier. Moitier-de-Beaufils.` | `—` | `Moitier-de-Beaufils.` |
| 10 | hors-rubrique | incertaine | `Malès, tribun.` | `—` | `Malès, R. de Tournon, 1139.` |
| 17 | seule | incertaine | `Prieur, R. S. Honoré, 103. — H. au Bled.` | `—` | `Prieur, R. S. Honoré, 103. — H. au Bl.` |
| 31 | hors-rubrique | incertaine | `Dufour, jurisconsulte.` | `—` | `Dufour, R. Pavée S. André des Arcs, 13.` |
| 32 | hors-rubrique | incertaine | `Dufriche-Foulaines, jurisconsulte.` | `—` | `Dufriche-Foulaine, R. N. S. Augustin, 738. ‖ Dufriche-Foula…` |
| 48 | seule | incertaine | `Hautot et Audenet, R. Projettée, 3. — Lepelletier.` | `—` | `Audenet (J.), et comp., R. Projettée, 3.—Lepelletier. ‖ Aud…` |
| 67 | seule | incertaine | `Lebrun de Rochemont (Manche), R. Egalité, 12.` | `—` | `Lebrun, R. Cassette, 28.` |
| 73 | seule |  | `Dubergié, R. N. du Luxembourg, 158.` | `—` | `Dubergier, R. Caumartin, 756.—P. V.` |
| 75 | contexte-bas | incertaine | `Montre, Place Vendôme, 11.` | `Montbarey (de), Place de la Concorde.` | `aucune` |
| 77 | hors-rubrique | incertaine | `Brunetiere aîné, jurisconsulte.` | `—` | `Brunetière aîné, R. Hyacinthe, 675.—Th.` |
| 80 | contexte-bas |  | `Martin (veuve.), R. Montdétour, 5. — Bon Conseil.` | `—` | `Martin, R. Mondétour, 5. — B. Cons.` |
| 85 | hors-rubrique | incertaine | `Bellart, jurisconsulte.` | `—` | `Bellart.` |
| 88 | hors-rubrique | incertaine | `Boutteville, tribun.` | `—` | `Boutteville, R. S. Pierre, 8.—Mail.` |
| 98 | hors-rubrique | incertaine | `Portalis, jurisconsulte, conseil. d'Etat, chargé de toutes …` | `—` | `Portalis, R. de l'Université, 278.` |
| 99 | residuel | incertaine | `Rougelot (en vins), R. et Div. de la Fraternité, 105.` | `Rouillon (en vins), R. et Div. de la Fraternité, 60.` | `aucune` |
| 113 | contexte |  | `Pralet, R. S. Honoré, 155. — Tuileries.` | `—` | `Prael et frères, R. S. Honoré, 159. — Tuil.` |
| 123 | desaccord |  | `Chartier, R. Grenier S. Lazare, 160.` | `—` | `Chartier, Pont S. Michel, 4.` |
| 124 | desaccord |  | `Nis (fait la commission), R. de la Loi, 758. — Butte des Mo…` | `—` | `Nys, R. de la Loi, 755. — Butie des M.` |
| 126 | desaccord |  | `Cardeau, R. S. Honoré, 1515. — Butte des Moul.` | `—` | `Cardot, R. S. Honoré, 1514.—B. des M.` |
| 127 | desaccord | incertaine | `Poissonnier, R. Meslée, 30. — Grav.` | `Poissonnière, 30. — Fb. Montmartre.` | `aucune` |
| 129 | desaccord |  | `Rue de la Clef.` | `—` | `13. R. de la Clef.` |
| 130 | desaccord | incertaine | `Meillan (Me.), R. de Grammont, 702.` | `Teglin (Mme.), R. de Grammont, 702.` | `Mareille (Me.), R. de Grammont, 701.` |
| 131 | desaccord |  | `Coype ( noires et blondes, en gros ), R. Bourg l'Abbé.` | `—` | `Coipel (noires et blanches, en gros, et fab. de blondes), R…` |
| 133 | desaccord | incertaine | `Menard, Boulev. S. Honoré, 308.` | `Mesnard (gén.), boulev. Poissonnière, 1044.—Fb. Montm.` | `aucune` |
| 135 | desaccord |  | `Cimetière S. Jean` | `—` | `14. Cimetière S. Jean.` |
| 137 | desaccord | incertaine | `*XIIe. Arr.* — Chopin, R. des Carmes, 26.` | `*XIIe. Arr.* — Dastier, R. des Carmes, 26.` | `aucune` |
| 141 | desaccord |  | `Martin, R. Poissonnière, 1—161. — Brutus.` | `—` | `Martin, R. Poissonnière, 161. — Brut.` |
| 142 | desaccord |  | `Vatinelle, R. Montmartre, 260. — Cont. Social.` | `Mancel, R. Montmartre, 260. — C. Soc.` | `aucune` |
| 143 | desaccord |  | `Passelin, R. Poissonnière, au Petit Carreau.` | `—` | `Passéleu, R. Poissonnière, 88. — B. Nouv.` |
| 145 | desaccord |  | `Chasset, R. S. Florentin, 675. — Tuileries.` | `—` | `Chasser, R. des Champs-Elysées, 9.` |
| 147 | desaccord |  | `Fossey, R. du Poursour, 7. — Fidélité.` | `—` | `Faussey, R. du Pourtour, 7. — Fid.` |
