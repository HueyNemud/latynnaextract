# Appariement probabiliste de deux éditions : diagnostic et modèle révisé

*Méthode et évaluation de `soduco align splink`. Décembre 2026.*

**Statut.** La révision est implémentée dans `soduco align splink` (`src/soduco/alignment/fellegi_sunter.py`, `src/soduco/alignment/labels.py`). Les mesures des §§ 1 à 4 ont été faites sur des prototypes ; celles du § 7 sur la commande. Usage : `docs/pipeline.md`, section « Méthode probabiliste ». Présentation : `docs/presentations/alignement_splink.html`, partie « Révision du modèle ».

---

**Résumé.** Sur la paire an XII → an XIII, la méthode lie des voisins de noms sans rapport (« Girardin, R. de Vaugirard, 1021 » ↔ « Bernard, R. de Vaugirard, 1021 ») : 423 liens de ce type sur 11 945. Deux hypothèses du modèle de Fellegi-Sunter sont en cause :

1. des **champs dépendants** comptés séparément (voie et numéro ; rubrique et activité) ;
2. un **poids du nom que l'algorithme EM ne sait pas estimer** sans étiquettes : chaque façon de l'estimer rassemble un type de fausses paires (voisins, gens du même métier, noms ressemblants) qu'il prend pour de vraies.

La révision réunit les champs dépendants, fixe le poids du nom d'après les paires étiquetées à la main (ce poids est stable d'une paire d'éditions à l'autre) et estime sur chaque paire, sans étiquettes, la part des entrées qui ont une correspondante. Les liens entre noms sans rapport disparaissent presque (423 → 5 sur an XII → an XIII, 28 → 8 sur 1807 → 1808). Sur les golds, la précision reste à 1,000 ; le rappel monte sur 1807 → 1808 et ne bouge pas sur an XIII → 1807.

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

C'est une limite de fond : une fois les champs dépendants réunis, il reste trois comparaisons à peu près indépendantes (nom, adresse, rubrique + activité), et un modèle à classes latentes n'est identifiable qu'avec au moins trois indicateurs indépendants. Une session qui en bloque un n'en laisse que deux. L'alignement par l'ordre (`docs/alignement_ordonne.md`, § 4.5.4) a rencontré le même piège et l'a levé de la même façon : en fixant les distributions sur des échantillons indépendants.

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
2. **Poids du nom fixé d'après les étiquettes** : la répartition des niveaux du nom parmi les vraies paires des golds et silvers (`data/alignment/*-entrees.csv`) des **autres** paires que celle qu'on aligne, avec un lissage de Laplace ; les volumes de ces paires doivent être présents. Elle est stable d'une paire à l'autre, et se réutilise donc telle quelle pour un nouvel annuaire :

   | étiquettes de… | identique | JW ≥ 0,92 | ≥ 0,88 | ≥ 0,7 | sans rapport |
   |---|---|---|---|---|---|
   | 1807 → 1808 | 0,73 | 0,16 | 0,05 | 0,05 | 0,004 |
   | an XIII → 1807 | 0,69 | 0,22 | 0,05 | 0,04 | 0,006 |
   | les deux | 0,72 | 0,18 | 0,05 | 0,045 | 0,003 |

   Un nom sans rapport vaut alors −7,4 à −8,6 : il pénalise sans interdire.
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
- **Validation** : un gold an XII → an XIII, la paire la plus touchée, serait la vraie vérification ; il permettrait aussi d'apprendre le poids du nom sur trois paires.
- **Part a priori un peu basse** (§ 6) : les correspondances dont la probabilité de départ est sous 0,1 % ne sont pas comptées, et une entrée dont la meilleure correspondante mutuelle est prise par une autre ne compte pas.
- **Harmonisation des abréviations (plus tard, étape à part)** : le sens d'une abréviation se lit sur la séquence entière (« R. N. St. Merry » : rue Neuve-Saint-Merry ; « R. N. D. St. Merry » : rue Notre-Dame-Saint-Merry). Une méthode générique : un répertoire des voies tiré des formes développées des annuaires eux-mêmes (ou d'un référentiel historique), et une forme abrégée lue comme une suite ordonnée de préfixes compatibles avec une voie du répertoire ; s'il reste plusieurs voies possibles, ne rien décider. Daté, ce répertoire traiterait aussi les rues renommées (rue de la Loi → rue de Richelieu). Ce serait une normalisation des adresses utile au géocodage et aux données livrées, pas seulement à l'alignement.
