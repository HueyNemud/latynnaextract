# Appariement probabiliste de deux éditions : diagnostic et modèle révisé

*Méthode et évaluation de `soduco align splink`. Décembre 2026.*

**Statut.** La révision est implémentée dans `soduco align splink` (`src/soduco/alignment/fellegi_sunter.py`, `src/soduco/alignment/labels.py`). Les mesures des §§ 1 à 4 ont été faites sur des prototypes ; celles du § 7 sur la commande. Usage : `docs/pipeline.md`, section « Méthode probabiliste ». Présentation : `docs/presentations/alignement_splink.html`, partie « Révision du modèle ».

---

**Résumé.** Sur la paire an XII → an XIII, la méthode lie des voisins de noms sans rapport (« Girardin, R. de Vaugirard, 1021 » ↔ « Bernard, R. de Vaugirard, 1021 ») : 423 liens de ce type sur 11 945. Deux hypothèses du modèle de Fellegi-Sunter sont en cause :

1. des **champs dépendants** comptés séparément (voie et numéro ; rubrique et activité) ;
2. un **poids du nom que l'algorithme EM ne sait pas estimer** sans étiquettes : chaque façon de l'estimer rassemble un type de fausses paires (voisins, gens du même métier, noms ressemblants) qu'il prend pour de vraies.

La révision réunit les champs dépendants, fixe le poids du nom d'après les paires étiquetées à la main (ce poids varie peu d'une paire d'éditions à l'autre) et estime sur chaque paire, sans étiquettes, la part des entrées qui ont une correspondante. Les liens entre noms sans rapport disparaissent presque (423 → 5 sur an XII → an XIII, 28 → 8 sur 1807 → 1808). Sur les golds, la précision reste à 1,000 ; le rappel monte sur 1807 → 1808 et ne bouge pas sur an XIII → 1807.

---

## 1. Le symptôme

Le modèle additionne, pour chaque champ, un poids $\log_2(m/u)$ : $m$ est la part des vraies paires qui ont ce niveau d'accord, $u$ celle des paires prises au hasard. Pour Girardin ↔ Bernard (an XII → an XIII, 1ʳᵉ ligne : modèle actuel) :

| | a priori | nom | rubrique | voie | numéro | activité | total | probabilité |
|---|---|---|---|---|---|---|---|---|
| modèle actuel | −15,1 | −2,95 (différent) | +4,8 (liées) | +7,9 (tous les mots) | +7,3 (identique) | 0 (absente) | **+1,9** | **0,787** : lié |
| modèle révisé | −14,6 | −8,6 (différent) | +4,5 (liées, activité absente) | +12,7 (voie complète, même numéro) | | | **−6,0** | **0,015** |

« Desjardins ↔ Girardin », rue Neuve-Sainte-Croix, 464, a exactement le même score : c'est un motif, pas un cas isolé.

| paire | liens entre noms sans rapport (JW < 0,7) | part des vraies paires à noms sans rapport, estimée par l'EM |
|---|---|---|
| an XII → an XIII | 423 sur 11 945 (dont 372 à 0,787 : même adresse, aucune activité) | 0,127 |
| an XIII → 1807 | 0 (la renumérotation empêche l'adresse de suffire) | 0,000 |
| 1807 → 1808 | 28 sur 16 293 | 0,047 |

Dans les golds et silvers, aucune des 393 vraies paires n'a des noms sans rapport. Les candidates présentées à l'annotateur comprenaient pourtant les entrées les plus semblables par le **texte entier**, donc les voisins de même adresse.

## 2. Première cause : des champs dépendants

Le modèle suppose les champs indépendants, aussi bien parmi les vraies paires que parmi les fausses. On le vérifie en comparant la fréquence d'un double accord à ce qu'elle serait sous l'indépendance : $P(x \wedge y) / P(x)P(y)$, qui vaut 1 si les champs sont indépendants.

| couple de champs | vraies paires (même nom) | fausses paires (tirées au hasard, liens exclus) |
|---|---|---|
| voie et numéro | 0,9 – 1,1 | **3,6** (an XII → XIII), 0,8 – 1,0 ailleurs |
| rubrique et activité | 1,1 | **18 à 27** |
| voie et rubrique | 1,0 | 2,1 – 3,0 |
| numéro et rubrique | — | 1,2 – 1,4 |

Parmi les vraies paires, tout est proche de l'indépendance. Parmi les fausses, deux couples ne le sont pas :

- **voie et numéro** : des voisins partagent les deux (co-résidents). Comptés séparément, ils apportent +7,9 et +7,3 ; réunis en une seule comparaison « adresse », l'accord complet vaut +12,7 ;
- **rubrique et activité** : deux marchands de bois partagent la rubrique et le mot « planches ». Le modèle compte deux fois le même indice.

Réunir ces champs est un choix de **structure** du modèle, justifié par une mesure qu'on peut refaire sur tout nouvel annuaire ; il ne dépend pas des formes propres à nos volumes.

## 3. Seconde cause : le poids du nom n'est pas identifiable par l'EM

Splink estime $u$ sur des paires tirées au hasard, et $m$ par l'algorithme EM (espérance-maximisation) sur des **sessions** : chaque session ne regarde que les paires qui partagent certains champs (le « blocage » d'entraînement) et ne peut pas estimer ces champs-là. Le poids du nom vient donc d'une session bloquée sur d'autres champs, et le choix de ce blocage décide de ce que l'EM prend pour de vraies paires :

| session qui estime le nom, bloquée sur… | ce qu'elle rassemble | part estimée des vraies paires à noms sans rapport | effet |
|---|---|---|---|
| rubrique, voie, activité (modèle actuel) | des voisins | 0,13 (an XII → XIII) | Girardin ↔ Bernard |
| la même, champs réunis | il ne reste que le nom à estimer : l'EM dégénère | 0,000 ; et « JW ≥ 0,7 » à −10,5 | perd Gaudin / Godin, Bonquet / Bouquet, Dabin / Badin |
| rubrique et activité, ou adresse | des gens du même métier, des voisins | 0,7 à 0,96 | rappel effondré |
| rubrique et initiale du nom | des noms ressemblants | 0,04 ; mais « JW ≥ 0,7 » surestimé (+5,1) | Benard ↔ Renard, Porcet ↔ Porée |
| début du nom (3 lettres) | des noms ressemblants | la classe « vraies paires » devient « noms ressemblants » | adresse et rubrique ne valent plus rien |

C'est une limite de fond. Une fois les champs dépendants réunis, il reste trois comparaisons à peu près indépendantes (nom, adresse, rubrique + activité), et une session qui en bloque une n'en laisse que deux. Quand tout est inconnu, un modèle à deux classes latentes demande au moins trois indicateurs indépendants (Allman, Matias et Rhodes 2009). Ici $u$ est connu, et deux suffiraient ; mais $u$ est estimé sur des paires tirées au **hasard**, alors que les fausses paires d'une session ne le sont pas : ce sont des voisins ou des gens du même métier. Le modèle attribue cet écart à la classe des vraies paires, et c'est ce qui fausse le poids du nom. L'alignement par l'ordre (`docs/alignement_ordonne.md`, § 4.5.4) a rencontré le même piège et l'a levé de la même façon : en fixant les distributions sur des échantillons indépendants.

## 4. Ce qui a été essayé

| piste | résultat |
|---|---|
| supprimer le blocage par adresse | 423 → 92 liens à noms sans rapport, mais perd S.-Aubin / Saint-Aubin, Dabin / Badin… : ce blocage est la seule porte pour ces bruits |
| changer la session d'EM du nom (rubrique + voie, adresse, début du nom…) | toujours pire (tableau du § 3) |
| réunir les champs dépendants, sessions inchangées | l'EM dégénère : le nom devient un filtre strict |
| comparaison souple des mots pondérée par leur fréquence (soft TF-IDF, Cohen et al. 2003) | n'améliore rien : la mesure n'est pas en cause, l'estimation si |
| prétraitements tirés de nos volumes (couper la division après « — », développer « S. », abréviations, ordre de la particule) | **écartés sans mesure** : propres aux formes de ces trois annuaires ; un autre n'aura pas de division et d'autres abréviations |
| nom sans titres ni qualificatifs ; qualificatifs comme champ à part ; mots de voie appariés par ressemblance | valeur d'information égale ou à peine supérieure (≤ 0,5 bit) : pas retenus |

Les variantes de comparaison ont été départagées par leur **valeur d'information**, $\sum (m-u)\log_2(m/u)$, avec $m$ estimé sur les étiquettes d'une *autre* paire et $u$ sur des paires au hasard, pas par les scores des golds. Le blocage n'est pas en cause : les 394 vraies paires étiquetées passent toutes au moins une règle.

## 5. Le modèle révisé

1. **Structure** : nom ; adresse (voie et numéro réunis : voie complète et même numéro, voie partielle et même numéro, même numéro seul, voie complète, 2 mots communs, 1 mot, autre) ; rubrique et activité réunies (rubriques liées, titres proches ou autres, croisées avec l'accord de l'activité).
2. **Poids du nom fixé d'après les étiquettes** : la répartition des niveaux du nom parmi les vraies paires des golds et silvers (`data/alignment/*-entrees.csv`) des **autres** paires que celle qu'on aligne, avec un lissage de Laplace ; les volumes de ces paires doivent être présents. Elle varie peu d'une paire à l'autre, et se réutilise donc telle quelle pour un nouvel annuaire :

   | étiquettes de… | identique | JW ≥ 0,92 | ≥ 0,88 | ≥ 0,7 | sans rapport (posé) |
   |---|---|---|---|---|---|
   | 1807 → 1808 | 0,73 | 0,16 | 0,05 | 0,05 | 0,004 |
   | an XIII → 1807 | 0,69 | 0,22 | 0,05 | 0,04 | 0,004 |
   | les deux | 0,72 | 0,18 | 0,05 | 0,045 | 0,004 |

   La part « sans rapport » ne vient pas des étiquettes : aucune des 393 vraies paires n'est dans ce cas, et le lissage seul donnait 1/(n + 5), un nombre qui mesure la taille de l'échantillon et non les noms. Elle est donc **posée** à 2⁻⁸ (poids d'environ −8) : elle pénalise sans interdire (§ 9).
3. **Adresse et rubrique estimées par l'EM sur chaque paire**, en une seule session (bloquée sur le nom identique). Leurs poids ne se transportent pas d'une paire à l'autre : « voie complète et même numéro » concerne 55 % des vraies paires de 1807 → 1808, 2 % de celles de an XIII → 1807 (renumérotation de 1805).
4. **Probabilité a priori estimée sur chaque paire, sans étiquettes** (§ 6), au lieu de la constante 0,6.
5. **Blocage, deux passes et rattrapage inchangés.** L'option `--match-share` disparaît.

## 6. La probabilité a priori : une estimation par paire, sans étiquettes

La probabilité a priori $\lambda$ est la chance qu'une paire prise au hasard soit vraie. Elle dépend de la paire d'éditions : de l'intervalle entre elles, des changements de couverture de l'annuaire. Elle doit donc être réestimée pour chaque paire, comme $u$, et elle peut l'être **sans étiquettes**.

Les poids $m$ et $u$ étant fixés, chaque paire comparée a un rapport de vraisemblance $\mathrm{BF}_i = 2^{W_i}$, et sa probabilité est $P_i = \lambda\,\mathrm{BF}_i / (\lambda\,\mathrm{BF}_i + 1 - \lambda)$. L'algorithme EM réduit au seul paramètre $\lambda$ itère $\lambda \leftarrow \sum_i P_i / (n_1 n_2)$. Il est identifiable ici parce que le poids du nom est fixé : quand tout est estimé à la fois, $\lambda$ et les $m$ se compensent.

Cette somme sur toutes les paires comparées surestime pourtant $\lambda$ : une entrée n'a qu'une correspondante, mais ses homonymes et ses voisins comptent aussi (0,996 sur 1807 → 1808 dans le prototype). Sommer seulement les liens retenus au-dessus du seuil la sous-estime à l'inverse : les vraies correspondances incertaines n'y comptent pas, la part baisse, leur probabilité aussi, et ainsi de suite. La version retenue respecte la contrainte un-à-un **sans seuil** : chaque entrée compte une fois, par sa meilleure correspondante mutuelle, quelle que soit sa probabilité. On exprime $\lambda$ comme la part $s$ des entrées de la plus petite édition qui ont une correspondante ($\lambda = s \cdot \min(n_1, n_2) / n_1 n_2$) et on itère, sur ces seules paires :

$$
s \leftarrow \frac{\sum_{i \in \text{meilleures paires mutuelles}} P_i(s)}{\min(n_1, n_2)}
$$

à partir de 0,6, jusqu'à stabilité. Changer $\lambda$ ne change pas l'ordre des probabilités, donc pas ces paires : il n'y a qu'à les former une fois.

| paire | part estimée, sans étiquettes | part mesurée sur le gold | sur le silver |
|---|---|---|---|
| an XII → an XIII | 0,66 | — | — |
| an XIII → 1807 | 0,54 | 0,59 | 0,65 |
| 1807 → 1808 | 0,83 | 0,86 | 0,90 |

Part mesurée : (liens justes + correspondances manquées) estimés par `soduco audit entries`, rapportés à la plus petite édition. L'estimation est un peu basse, mais dans le bon ordre et sans étiquette ; la constante 0,6 se trompait de 0,25 sur 1807 → 1808.

En résumé, pour une nouvelle paire d'éditions : $u$, les poids de l'adresse et de la rubrique, et $\lambda$ s'estiment seuls, à chaque exécution ; seul le poids du nom vient des étiquettes déjà faites, une fois pour toutes. Un gold sur la nouvelle paire reste utile pour **vérifier**, pas pour estimer.

Un modèle qui impose « au plus une correspondante » (§ 9) estime cette part plus justement : 0,71, 0,60 et 0,88. Pour **compter** les entrées qui restent d'une édition à l'autre, c'est lui qu'il faudrait utiliser.

## 7. Résultats

Sorties de `soduco align splink`, avant et après la révision ; le poids du nom de chaque paire vient des étiquettes de l'**autre** paire étiquetée (pour an XII → an XIII, des deux). P : précision, R : rappel, estimés par `soduco audit entries` sur l'ensemble des strates ; « faux / manquées » : effectifs bruts.

| | an XII → XIII : liens à noms sans rapport | an XIII → 1807 gold P / R | silver P / R (faux / manquées) | 1807 → 1808 gold P / R | silver P / R (faux / manquées) |
|---|---|---|---|---|---|
| avant | 423 sur 12 311 | 1,000 / 0,921 | 0,979 / 0,835 (4 / 23) | 1,000 / 0,954 | 0,998 / 0,932 (3 / 21) |
| **après** (+ qualificatifs du nom corrigés en SUBJ) | **5** sur 11 931 | 1,000 / 0,921 | 0,980 / 0,842 | 1,000 / **0,963** | 0,994 / **0,950** (4 / 16) |

Les autres liens entre noms sans rapport passent de 28 à 8 sur 1807 → 1808 (des successions : « Cuchet et Ducommun » → « Duecommun », même fabrique ; mais aussi « Jallot » → « Encelin », même métier, même adresse), et de 1 à 1 sur an XIII → 1807.

- **Gagné** : sur an XII → an XIII, environ 400 liens entre voisins disparaissent (Girardin / Bernard, Delalive / Janzé, Piat / Roger…) ; sur 1807 → 1808, des déménagés de même nom que le modèle laissait sous le seuil (Alcan, Lerasle, Marcilly, Buissan, Chaillou) ; sur an XIII → 1807, Rose, Gord, Brochard.
- **Perdu** : un homonyme, lié parce que le nom pèse davantage (« Mercier (grains) » → « Mercier (M.e), à la Halle ») ; Viguier, 1807 → 1808.
- **Erreur de balisage, pas de modèle** : « Chanez (mad.), grains » était lié à « Chanez, *général* » plutôt qu'à « Chanez (Madame) », Facteurs aux Halles : le qualificatif « (mad.) » était balisé en DESC, contre le guide d'annotation NER, ce qui dégradait la ressemblance des noms. 118 qualificatifs du nom (« (mad.) », « (veuve) », « aîné »…) ont été rattachés au SUBJ dans les quatre volumes ; les chiffres « après » en tiennent compte. La cause est dans le jeu d'entraînement NER, qui étiquette ces qualificatifs tantôt SUBJ, tantôt DESC (surtout l'an X).
- Les cinq liens à noms sans rapport restants sur an XII → an XIII sont à 0,54 : même adresse, même mention (*chef de division*, *IXe. Arr.*), noms différents ; certains sont des successions (« Maugin (Café de l'Opéra) » → « Spronck (café de l'Opéra) »).

Dans le prototype, la part a priori estimée sur toutes les paires (0,74 sur an XIII → 1807, au lieu de 0,54) faisait monter le rappel du gold an XIII → 1807 à 0,950 : ce gain venait d'une part surestimée et n'est pas retenu.

## 8. Limites et suites

- **Étiquettes biaisées** : les candidates des golds et silvers viennent en partie des méthodes et de la ressemblance des noms. Elles pouvaient toutefois proposer un voisin à noms sans rapport, et n'en ont jamais retenu.
- **Petits échantillons** : à une ou deux entrées près sur chaque gold, les écarts ne sont pas significatifs ; seule la disparition des liens entre voisins est nette.
- **Validation** : an XII → an XIII, la paire la plus touchée, n'a qu'un échantillon étiqueté par une machine (§ 9), à faire valider par un humain ; il permettrait alors d'apprendre le poids du nom sur trois paires.
- **Part a priori un peu basse** (§ 6) : les correspondances dont la probabilité de départ est sous 0,1 % ne sont pas comptées, et une entrée dont la meilleure correspondante mutuelle est prise par une autre ne compte pas.
- **Harmonisation des abréviations (plus tard, étape à part)** : le sens d'une abréviation se lit sur la séquence entière (« R. N. St. Merry » : rue Neuve-Saint-Merry ; « R. N. D. St. Merry » : rue Notre-Dame-Saint-Merry). Une méthode générique : un répertoire des voies tiré des formes développées des annuaires eux-mêmes (ou d'un référentiel historique), et une forme abrégée lue comme une suite ordonnée de préfixes compatibles avec une voie du répertoire ; s'il reste plusieurs voies possibles, ne rien décider. Daté, ce répertoire traiterait aussi les rues renommées (rue de la Loi → rue de Richelieu). Ce serait une normalisation des adresses utile au géocodage et aux données livrées, pas seulement à l'alignement.

## 9. Ce que les étiquettes ne disent pas : hypothèses testées

**Pénalité des noms sans rapport.** Zéro cas sur 393 vraies paires n'exclut pas une part allant jusqu'à 0,76 % (borne supérieure à 95 %), soit une pénalité de −7 ; rien n'empêche qu'elle soit plus forte. La valeur est donc un choix, et on vérifie qu'il compte peu :

| pénalité | an XII → an XIII | an XIII → 1807 | 1807 → 1808 |
|---|---|---|---|
| −7 | 11 933 liens, 7 à noms sans rapport | 11 556, 1 | 16 810, 8 |
| **−8 (retenue)** | 11 931, 5 | 11 556, 1 | 16 810, 8 |
| −10 | 11 926, 0 | 11 556, 1 | 16 803, 1 |

De −7 à −10, au plus 7 liens changent sur une paire, et aucune mesure des golds ni des silvers ne bouge. Les golds ne peuvent donc pas départager ces valeurs, et n'ont pas servi à choisir. L'ancienne valeur (−7,4 à −8,6 selon la paire) était dans cet intervalle.

**Candidates concurrentes.** Le modèle juge chaque paire seule : deux homonymes aussi ressemblants l'un que l'autre reçoivent tous deux 0,99, alors qu'une entrée n'a qu'une correspondante. `score_concurrence` corrige cela après coup : si $c_i = P_i / (1 - P_i)$ est le rapport de chances de la paire $i$, elle vaut $c_i / (1 + \sum_j c_j)$, où $j$ parcourt toutes les paires qui touchent l'une des deux entrées, $i$ comprise. C'est une approximation : elle ignore les contraintes plus lointaines (la rivale a peut-être elle-même une meilleure correspondante), et sous-estime donc plutôt la paire.

| | an XII → an XIII | an XIII → 1807 | 1807 → 1808 |
|---|---|---|---|
| liens sous 0,5 | 303 | 320 | 202 |
| entrées dont deux candidates sont exactement ex æquo | 70 | 99 | 67 |

Sur les 309 liens étiquetés, 18 sont sous 0,5 et contiennent 4 des 7 erreurs. Ces liens restent dans la sortie avec le motif de relecture `candidates concurrentes` : les retirer ferait perdre surtout des liens justes. Un ex æquo est tranché arbitrairement ; la console en donne le nombre.

**Rubriques liées : au moins 3 liens et 20 % de la plus petite rubrique.** Ces deux seuils ont été posés a priori. On a refait la seconde passe avec d'autres valeurs ; nombre de liens obtenus :

| règle | an XII → an XIII | an XIII → 1807 | 1807 → 1808 |
|---|---|---|---|
| aucune rubrique liée | 11 594 | 10 001 | 16 743 |
| 1 lien suffit, sans part minimale | 11 764 | 11 340 | 16 660 |
| 1 lien, 20 % | 11 949 | 11 618 | 16 830 |
| 2 liens, 20 % | 11 934 | 11 599 | 16 824 |
| **3 liens, 20 % (retenue)** | 11 931 | 11 556 | 16 810 |
| 5 liens, 20 % | 11 903 | 11 525 | 16 804 |
| 10 liens, 20 % | 11 899 | 11 402 | 16 791 |
| 3 liens, 5 % | 11 899 | 11 558 | 16 810 |
| 3 liens, 10 % | 11 938 | 11 571 | 16 810 |
| 3 liens, 30 % | 11 924 | 11 550 | 16 810 |
| 3 liens, 50 % | 11 918 | 11 531 | 16 806 |

Les deux conditions servent : sans elles, un homonyme isolé suffit à lier deux rubriques, et l'on perd 514 liens de la sortie retenue sur an XIII → 1807. La part compte peu entre 10 et 50 %. De 2 à 5 liens, au plus 67 liens changent sur une paire, et les golds ne départagent pas ces valeurs (une ou deux entrées d'écart). La règle est donc gardée. Sa limite : une rubrique de moins de 3 entrées appariées n'est jamais liée, même quand le lien est évident (Tribunal de commerce ↔ Officiers gardes du commerce, 2 liens) ; la ressemblance des titres peut encore jouer dans le modèle. « Liées » ne veut pas dire « équivalentes » : Agens de change ↔ Architectes (11 liens, 22 %) sont des personnes inscrites dans les deux listes, ou des homonymes.

**Nom et adresse ne sont pas tout à fait indépendants** parmi les fausses paires. Au sein d'une même édition, deux entrées de même nom ont la même adresse 140 à 198 fois plus souvent que le hasard ; dans plus de 90 % des cas, elles sont dans deux rubriques différentes : c'est la même personne inscrite deux fois. Entre deux éditions, le modèle voit donc deux bonnes candidates pour une personne et n'en garde qu'une, selon la rubrique. Il faudrait d'abord regrouper les entrées d'une édition par personne ; ce n'est pas fait. Voir `docs/donnees.md`, « Une entrée n'est pas une personne ».

**An XII → an XIII, étiquettes provisoires.** 148 entrées tirées par `soduco gold entries`, étiquetées par un modèle de langue (Claude) sans voir ni la méthode ni le score des candidates, en cherchant aussi hors des candidates proposées avant de répondre « aucun ». Elles n'ont servi à régler aucun paramètre et **attendent une validation humaine**. 113 entrées tirées par strates, IC 95 % :

| | précision | rappel | exactitude |
|---|---|---|---|
| `nw` | 0,975 [0,949 ; 0,992] | 0,885 [0,826 ; 0,944] | 0,896 [0,840 ; 0,945] |
| `splink` | 0,992 [0,980 ; 1,000] | 0,897 [0,840 ; 0,952] | 0,917 [0,868 ; 0,960] |

Quand la numérotation des rues ne change pas, l'ordre des listes suffit presque : l'avantage de `splink`, net sur les deux autres paires, n'est ici établi que pour la précision, et de peu (+0,017 [+0,000 ; +0,039]).

**Trois éditions.** Par an XIII ou directement, `splink` mène de l'an XII à la même entrée de 1807 dans 98,9 % des cas où les deux chemins aboutissent (99,3 % de l'an XIII à 1808 par 1807) ; détails dans `docs/pipeline.md`, `soduco audit chain`.

**Sans aucune erreur observée, la précision n'est pas 1.** Les golds des §§ 6 et 7 affichent 1,000 pour `splink` sur 35 et 38 liens, de poids très inégaux (effectif efficace 16 et 17) : l'intervalle exact descend à 0,80.

**L'EM bloqué sur le nom identique surestime les désaccords.** Les poids de l'adresse et de la rubrique viennent des paires de même nom. Parmi elles, beaucoup ne sont pas de vraies paires : homonymes, ou personne inscrite sous deux rubriques. La fréquence du niveau « autre » parmi les vraies paires ($m$) en est gonflée ; comparée à celle des paires étiquetées :

| niveau « autre » | an XIII → 1807 : EM | étiquettes | 1807 → 1808 : EM | étiquettes |
|---|---|---|---|---|
| rubrique | 0,125 | 0,039 | 0,071 | 0,020 |
| adresse | 0,300 | 0,152 | 0,092 | 0,077 |

Une rubrique différente devrait donc peser environ −4,5 au lieu de −2,9 sur an XIII → 1807. Le modèle ci-dessous corrige ce biais sans étiquettes, sans gain net sur les liens.

**Imposer « au plus une correspondante » (essai du 22 décembre 2026, non retenu).** Au lieu de juger chaque paire seule, on considère la probabilité d'un ensemble de liens où chaque entrée sert au plus une fois (Sadinle 2017) : elle est proportionnelle au produit, sur les paires liées, de $\varphi\,\mathrm{BF}_i$, avec $\varphi = k / ((n_1 - k)(n_2 - k))$ et $k$ le nombre attendu de liens. Les marginales se calculent par propagation de messages en une dizaine de secondes ; $k$, puis les poids de l'adresse et de la rubrique, sont réestimés sous la contrainte. Une paire est retenue au-dessus de 1/2. P / R / E : précision, rappel, exactitude.

| | an XIII → 1807 : modèle livré | un-à-un | 1807 → 1808 : modèle livré | un-à-un |
|---|---|---|---|---|
| liens | 11 556 | 11 941 | 16 810 | 17 393 |
| gold P / R / E | 1,000 / 0,921 / 0,953 | 0,958 / 0,958 / 0,950 | 1,000 / 0,963 / 0,970 | 0,934 / 0,974 / 0,922 |
| silver P / R / E | 0,980 / 0,842 / 0,887 | 0,970 / 0,867 / 0,897 | 0,994 / 0,950 / 0,956 | 0,978 / 0,967 / 0,957 |
| score logarithmique, gold / silver (plus bas = mieux) | 0,105 / 0,231 | 0,177 / 0,243 | 0,108 / 0,466 | 0,271 / 0,535 |
| liens de la passe de rattrapage, retrouvés sans elle | 244 | 160 | 212 | 199 |

Le point de départ monte de 3 à 6 bits, car il reste peu de rivales libres : des déménagés passent le seuil sans règle de rattrapage, mais des homonymes aussi. L'hypothèse fausse est que deux homonymes d'une même rubrique se ressemblent « par hasard ». Le modèle livré est gardé pour relier.

**`score_concurrence` n'est pas une meilleure probabilité** : sur les mêmes étiquettes, son score logarithmique est moins bon que celui de la probabilité de Splink (0,237 / 0,384 et 0,247 / 0,666). Il sert à signaler des liens à relire, pas à remplacer la probabilité.

- Allman E. S., Matias C., Rhodes J. A. (2009). Identifiability of Parameters in Latent Structure Models with Many Observed Variables. *Annals of Statistics* 37(6A).
- Sadinle M. (2017). Bayesian Estimation of Bipartite Matchings for Record Linkage. *JASA* 112(518). arXiv 1601.06630.
