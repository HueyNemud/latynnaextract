"""Contenu de la présentation de la chaîne. `python3 docs/presentations/source/deck.py` écrit `docs/presentations/chaine.html`
(demande `node` pour les formules) ; `voir.py` rend les diapos en images et signale celles qui débordent.
Plan : contexte, enjeux, problème posé sur un exemple, état de l'art, proposition générale, puis chaque étape en deux
diapos au plus (`pourquoi` : motivation, difficulté, exemple, positionnement ; `comment` : proposition, évaluation,
limites), discussion, annexes. Les nombres viennent des audits, de `docs/` et des volumes traités au 22 décembre 2026."""

import math

from outils import BLEU, ENCRE, GRIS, ICI, ORANGE, VERT, addr, barres, cascade, cols, d, desc, fiche, img, page, subj, svg, table, texte

CLAIR = "#9aa3b0"


def pourquoi(etape: str, titre: str, motivation: str, difficulte: str, exemple: str, position: str, notes: str, source: str = "") -> None:
    corps = cols("1fr 1.15fr", f"<h3>Motivation</h3>{motivation}<h3>Difficulté</h3>{difficulte}", f"<h3>Exemple</h3>{exemple}")
    d(4, titre, corps + f'<div class="pos"><h3>Positionnement</h3>{position}</div>', notes, sorte="pourquoi", etape=etape, source=source)


def comment(etape: str, titre: str, proposition: str, evaluation: str, limites: str, notes: str, source: str = "", cle: str = "", largeurs: str = "1fr 1.05fr") -> None:
    corps = cols(largeurs, f"<h3>Proposition</h3>{proposition}<h3>Limites</h3>{limites}", f"<h3>Évaluation</h3>{evaluation}")
    d(4, titre, corps, notes, sorte="comment", etape=etape, source=source, cle=cle)


# ================================================================ Contexte, enjeux
d(0, "", '<div class="titre"><h1>Des annuaires imprimés aux personnes suivies d’une édition à l’autre</h1><p>La chaîne de traitement <b>soduco</b> : annuaires du commerce de Paris, de l’an XII à 1808.</p><p class="petit">État au 22 décembre 2026<br>Touche <b>T</b> : notes · <b>S</b> : fenêtre de l’orateur · <b>O</b> : vue d’ensemble</p></div><div class="hero">' + img("page55.jpg", 380, "Page 55 du volume 1807, chaque ligne encadrée selon sa classe") + "</div>",
  "Page 55 de l’annuaire de 1807, telle que la chaîne la voit. Bleu : entrée ; orange : titre ; gris : hors champ. Un même exemple sert de fil conducteur : la veuve Nadermann, luthière, qui figure sur cette page.")

d(0, "Contexte : chaque année, une liste de Paris au travail",
  cols("1fr 1fr", """<p>Les annuaires du commerce donnent, presque chaque année, le nom, le métier et l’adresse de dizaines de milliers de Parisiens. Peu de sources décrivent une ville avec cette finesse et cette régularité.</p>
<p>Ils sont numérisés, mais ce sont des <b>images</b> : on peut les feuilleter, pas les interroger.</p>
<h3>Le corpus</h3><p>Douze volumes, de l’an VI (1797) à 1824. Quatre sont entièrement traités et relus ; huit attendent.</p>""",
  table("volume traité | pages | entrées", """an XII (1803-1804) | 417 | 17 459
an XIII (1804-1805) | 369 | 20 898
1807 | 248 | 20 709
1808 | 275 | 19 712
<b>total</b> | <b>1 309</b> | <b>78 778</b>""", num=True, largeurs="50% 22% 28%") + '<p class="petit">Une <b>entrée</b> : une personne ou une maison de commerce, à une place de l’annuaire.</p>'),
  "Pages communes à deux plages comptées deux fois. Volumes en attente : ans VI à X, 1809, 1816, 1824. Détail du corpus en annexe.")

d(0, "Enjeux et objectif",
  cols("1fr 1fr", """<h3>Ce que l’on veut savoir</h3><ul><li>Qui exerce quel métier, où, et quand ?</li><li>Qui reste, déménage, change d’activité, disparaît ?</li><li>Comment les métiers se répartissent-ils dans la ville ?</li></ul>
<h3>Ce que cela demande</h3><p>Des entrées structurées, reliées d’une édition à l’autre et situées sur un plan.</p>""",
  """<h3>L’objectif</h3><p>Un traitement <b>aussi automatique que possible</b>, à trois conditions :</p>
<div class="idee"><b>Contrôler.</b> Toute information renvoie à sa ligne et à sa place sur la page.</div>
<div class="idee"><b>Corriger.</b> Un humain peut corriger chaque étape, et sa correction n’est jamais perdue.</div>
<div class="idee"><b>Cumuler.</b> Les corrections d’un volume rendent le suivant plus facile.</div>"""),
  "Le troisième point est le plus exigeant : il ne suffit pas de garder les corrections, il faut qu’elles servent à apprendre.",
  cle="Extraire ne suffit pas : il faut des données vérifiables, et un effort humain qui diminue de volume en volume.")

# ================================================================ Problème
d(1, "Le problème sur un exemple : quatre éditions, quatre écritures",
  cols("1fr 1fr", img("an12.jpg", 560, "Extrait de l’an XII") + "<p><b>An XII</b>, p. 246</p>" + img("a1807.jpg", 480, "Extrait de 1807") + "<p><b>1807</b>, p. 55</p>",
       img("an13.jpg", 464, "Extrait de l’an XIII") + "<p><b>An XIII</b>, p. 215</p>" + img("a1808.jpg", 432, "Extrait de 1808") + "<p><b>1808</b>, p. 59</p>"),
  "Nadermann perd un n. « Veuve » s’écrit de trois façons. Le 180 devient 46 : les rues de Paris sont renumérotées en 1805. La rue de la Loi redevient rue de Richelieu. La rubrique « Luthiers » devient « Facteurs d’instrumens et luthiers ».",
  cle="Le nom, le numéro, la rue et la rubrique changent. Pour un lecteur, c’est la même veuve.")

d(1, "Ce que l’exemple révèle",
  table("ce que l’on voit | la difficulté | ce qu’elle impose", """<q>Naderman</q>, <q>Nadermann</q> | une lettre compte, et l’OCR en confond (u et n) | lire juste, et savoir où l’on doute
le métier est dans le titre <q>LUTHIERS</q> | l’information est portée par la mise en page | reconstituer entrées et titres
<q>(Ve.)</q> est au nom, <q>luthière</q> à l’activité | la ponctuation ne suffit pas à découper | reconnaître qui, quoi, où
180, puis 46 ; Loi, puis Richelieu | aucun champ n’est stable d’une édition à l’autre | combiner des indices incertains
deux entrées par édition (luthiers, musique) | une entrée n’est pas une personne | ne pas compter l’une pour l’autre""", largeurs="33% 36% 31%")
  + """<div class="idee"><b>La question.</b> Comment obtenir, avec le moins de travail humain possible, des données où chaque erreur peut être repérée, corrigée une seule fois, et servir à éviter les suivantes ?</div>""",
  "Cinq difficultés, qui correspondent aux grandes étapes de la chaîne : lire, structurer, découper, relier, et la question de ce que l’on relie.")

# ================================================================ État de l'art
d(2, "État de l’art : trois familles de réponses",
  table("famille | travaux | acquis | ce qui manque ici", """<b>Chaînes dédiées aux annuaires</b> | Abadie et al. 2022, Duménieu et al. 2023, Tual et al. 2023 : annuaires parisiens du XIX<sup>e</sup> siècle | séparer les entrées et reconnaître les entités, même dans un texte bruité | relier les éditions ; réutiliser les corrections
<b>Grands modèles de bout en bout</b> | Greif et al. 2025 : annuaires allemands ; Yi 2026 : annuaires médicaux français ; Matei et Fink 2026 : fiches d’archives | lecture très bonne (1,3 % de caractères faux), presque sans code ; l’accord entre modèles signale les erreurs | la place sur la page ; des erreurs vraisemblables, donc difficiles à voir
<b>Liaison d’enregistrements</b> | Fellegi et Sunter 1969, Sadinle 2017, Splink 2022 ; recensements anglais 1851-1921 (Proffit et al. 2025) | des millions de fiches reliées sans étiquettes | des adresses et des rubriques qui changent toutes à la fois""", largeurs="18% 32% 26% 24%"),
  "Greif et al. : 30 pages d’annuaires de villes allemandes, 1754-1870 ; Gemini 2.0 Flash 1,27 % de caractères faux, 0,84 % après correction d’un premier OCR. Yi : deux modèles indépendants d’accord sur plus de 85 % des 13 595 champs, acceptés sans relecture. Matei et Fink : le vote de cinq modèles réentraînés sur quelques centaines de documents est la meilleure option. Vesalainen et al. 2026 montrent qu’un modèle vision-langue modernise parfois l’orthographe sans le dire.",
  cle="Aucune de ces familles ne couvre à elle seule la lecture, la structure, le suivi et la correction.")

d(2, "Un grand modèle peut-il tout faire ? Essai sur quatre pages",
  cols("1fr 1.05fr", """<p>Une page tirée au sort par volume, lue directement sur l’image par un grand modèle (Claude Opus 5.6), sans voir la sortie de la chaîne.</p>"""
  + table("324 entrées | nombre", """manquées, inventées | <b>0</b> et <b>0</b>
identiques à la chaîne corrigée | <b>301</b>
découpées autrement | 3
lues autrement | 20""", num=True, largeurs="72% 28%")
  + """<p><b>Les 20 lectures différentes, revues sur l’image :</b> la lecture directe a raison 16 fois ; 3 cas sont indécidables ; une fois, elle a « corrigé » <q>Cbs.</q> en <q>Obs.</q> sans le signaler.</p>""",
  table("chaîne | lecture directe", """R. <b>Galaade</b>, 43 | R. <b>Galande</b>, 43
Louyer-<b>Villeray</b> | Louyer-<b>Villermay</b>
Coq-Héron, 5—<b>42</b> | Coq-Héron, 5—<b>424</b>
<b>Bigny</b> | <b>Bligny</b>""", largeurs="50% 50%")
  + """<h3>Ce que l’on en conclut</h3><ul><li>Le grand modèle lit mieux les noms que notre OCR.</li><li>Il ne donne ni place sur la page, ni score, ni identifiant stable.</li></ul><h3>Deux lectures indépendantes se contrôlent</h3>""" + table("signal | à revoir | erreurs trouvées", """notre score de confiance | 49 | 11 sur 16
Gemma 4 (ouvert, sur place) | 56 | <b>16 sur 16</b>
Qwen 3.8 (ouvert, sur place) | 69 | <b>16 sur 16</b>
Gemma et Qwen à la fois | <b>29</b> | <b>16 sur 16</b>""", num=True, largeurs="54% 18% 28%")),
  "Pages 181 (an XII), 804 (an XIII), 172 (1807) et 64 (1808). Casse, accents et ponctuation ignorés dans la comparaison. Le modèle qui lit est aussi celui qui a tranché les désaccords : résultat à valider par un humain (data/lines/lecture_directe.machine.csv). Signaux comptés en entrées. Gemma 4 12B et Qwen 3.8 27B lisent moins bien que notre OCR, mais se trompent ailleurs : leur désaccord suffit à signaler ; 40 secondes par page. Une erreur commune à toutes les lectures reste invisible. Les 20 désaccords sont en annexe.",
  sorte="mesures", source="essai du 22 déc. 2026", cle="Un grand modèle est un excellent second lecteur ; il ne remplace pas la chaîne qui trace et corrige.")

# ================================================================ Proposition générale
d(3, "Proposition : dix petites étapes, chacune vérifiable",
  '<div class="chaine">' + "".join(f"<div{' class=h' if h else ''}><b>{a}</b>{b}<i>{c}</i></div>" for a, b, c, h in [
      ("0 · ocr", "Qu’est-ce qui est écrit ?", "modèle de lecture réentraîné", 0), ("1 · extract", "Où commence chaque ligne ?", "règles", 0),
      ("2 · label", "Quel est le rôle de la ligne ?", "modèle CRF et réponses humaines", 1), ("3 · tabulate", "Que faut-il corriger ?", "table relue à la main", 1), ("4 · assemble", "Quelles lignes vont ensemble ?", "règles", 0),
      ("5 · tag", "Qui, quoi, où ?", "modèle GLiNER réentraîné, relecture", 1), ("6 · export", "Comment livrer le volume ?", "règles, deux fichiers liés", 0), ("7 · align", "Est-ce la même entrée ?", "modèle probabiliste, relecture", 1),
      ("8 · join", "Comment lire deux éditions ?", "règles, table jointe", 0), ("9 · locate", "Où est-ce dans Paris ?", "géocodeur probabiliste", 0)]) + "</div>"
  + cols("1fr 1fr 1fr", "<h3>Modèle ou règle</h3><p>Un modèle statistique là où la source varie ; une règle fixe partout où elle suffit.</p>",
         "<h3>L’humain décide</h3><p>En orange : les étapes où l’on répond, corrige ou valide. Chaque modèle signale ses doutes.</p>",
         "<h3>Rien n’est caché</h3><p>Chaque étape lit un fichier, en écrit un autre à côté, et peut être évaluée seule.</p>"),
  "Étapes 0 à 5 : par plage de pages. Étape 6 : par volume. Étapes 7 et 8 : par paire de volumes. Étape 9 : facultative. Le trajet complet de l’entrée Nadermann est en annexe.",
  cle="Le découpage a un coût, les erreurs se transmettent ; il permet de les localiser et de les corriger.")

d(3, "Une correction sert trois fois",
  cols("1fr 1fr 1fr", """<h3>1. Elle est réappliquée</h3><p>Chaque correction est rangée dans un fichier versionné et rattachée à sa ligne par une clé tirée du texte lu. Quand un modèle change, on relance : la correction l’emporte.</p><p>Si elle ne retrouve plus sa ligne, la commande <b>s’arrête</b> et le dit.</p>""",
  """<h3>2. Elle apprend aux modèles</h3><ul><li>Étape 2 : le classement des lignes part des volumes déjà corrigés.</li><li>Étape 5 : le découpage est réentraîné sur les quatre volumes corrigés.</li><li>Étape 7 : le poids du nom vient des paires déjà étiquetées.</li></ul>""",
  """<h3>3. Elle sert à mesurer</h3><p>Les volumes corrigés servent de référence, à deux conditions :</p><ul><li>ne jamais évaluer un modèle sur ce qui l’a entraîné ;</li><li>se souvenir qu’une erreur non vue y compte comme juste.</li></ul>""")
  + table("lignes corrigées à la main | an XII | an XIII | 1807 | 1808 | total", "nombre | 1 517 | 1 210 | 1 065 | 1 481 | 5 273", num=True, largeurs="35% 13% 13% 13% 13% 13%"),
  "Le mécanisme de réapplication s’applique aux lignes (étape 3), au découpage (étape 5) et aux liens entre éditions (étape 7). Le deuxième point est nouveau pour les étapes 2 et 5 : c’est l’apport principal de la révision de décembre 2026.",
  source="docs/guide_curation.md", cle="C’est ce retour des corrections vers les modèles qui rend la chaîne cumulative.")

# ================================================================ 0 et 1
pourquoi("0", "Lire : tout dépend de cette étape",
  "<p>Une lettre fausse dans un nom peut faire perdre une personne ; un chiffre faux la déplace dans la rue. Aucune étape suivante ne peut le deviner.</p>",
  "<p>Pour <q>rue</q> ou <q>boulanger</q>, la langue aide à lire. Pour un nom propre ou un numéro, seule l’image décide. En plomb usé, <b>u</b> et <b>n</b> ont le même dessin.</p>",
  table("imprimé | lu | confiance", """Mont<b>h</b>olon (de), R. Bergère, 1018 | Mo<b>u</b>tholon | 0,49
R. de la Grande <b>F</b>riperie | Grande <b>r</b>iperie | 0,32
place Maube<b>rt</b> | Place Maube<b>rr</b> | 0,78
Do<b>u</b>et, R. N. S. Marc | Do<b>n</b>et | <b>0,91</b>""", largeurs="50% 28% 22%") + '<p class="petit">Relu sur l’image par un modèle de langue, à valider.</p>',
  "<p>Les modèles généralistes lisent bien l’imprimé ancien, mais peuvent moderniser l’orthographe sans le dire (Vesalainen et al. 2026), et corriger un OCR après coup avec un modèle de langue dégrade souvent des lectures justes (Gómez Rey et al. 2026). On préfère donc <b>réentraîner un modèle ouvert</b> qui donne un score par mot et la place des lignes, et ne rien corriger automatiquement.</p>",
  "La dernière ligne du tableau montre le cas dangereux : une erreur faite avec confiance. C’est là qu’un second lecteur est utile.", source="data/lines/ocr.machine.csv")

comment("0", "Lire : un modèle ouvert, réentraîné sur 223 pages",
  """<p><b>latynna-v4</b> : le modèle Chandra 2, réentraîné légèrement (LoRA) pour apprendre les particularités des annuaires : une entrée par ligne logique, accolades, orthographe d’époque.</p>
<div class="eq">\\[W' = W + \\tfrac{\\alpha}{r}\\,B A\\]</div><p>Le modèle \\(W\\) ne change pas ; on n’apprend que deux petites matrices, \\(A\\) et \\(B\\).</p>
<p>Chaque ligne lue reçoit ensuite une <b>clé</b> tirée de son texte (étape 1) : c’est elle qui rattache les corrections.</p>""",
  "<p>57 pages jamais vues, 181 382 caractères :</p>" + table("| Chandra 2 | latynna-v4", """caractères faux | 1,09 % | <b>0,58 %</b>
numéros faux ou manquants | 266 | <b>53</b>
groupes à accolade justes | 6 à 7 sur 38 | <b>27 sur 38</b>""", num=True, largeurs="44% 28% 28%")
  + "<p><b>Repérer les erreurs.</b> Sous une confiance de 0,7, une ligne est dite <b>douteuse</b> : 18 % des lignes, environ 70 % des erreurs.</p>",
  """<ul><li>Une page de test, lue dans le désordre, n’est pas comptée ; avec elle, le modèle réentraîné ferait plus d’erreurs (2 317) que le modèle de départ (1 975).</li><li>Environ 7 % des lignes gardent une erreur.</li></ul>""",
  "Seuil de 0,7 : fixé sur 240 lignes relues à l’aveugle par un modèle de langue. Un seuil de 0,9 ferait relire 38 % des lignes pour trouver 81 % des erreurs. La comparaison avec les 1,27 % de Greif et al. n’est pas directe : ce ne sont pas les mêmes annuaires.",
  source="docs/pipeline.md")

# ================================================================ 2
pourquoi("2", "Classer les lignes : retrouver la structure de la page",
  "<p>L’OCR donne des lignes. Il faut savoir laquelle commence une entrée, laquelle la continue, laquelle est un titre, laquelle ignorer.</p>",
  "<p>88 % des lignes commencent une entrée ; les autres classes sont rares, mais une seule erreur fabrique une fausse personne ou coupe une vraie. Et la mise en page change d’une rubrique à l’autre.</p>",
  table("p. | ligne lue (1808) | rôle", """66 | <q>Rose, (Ant.) <i>culott. (de la maison de</i></q> | début
67 | <q><i>Gaze, (F. de) Glaces, … - PARIS. 173</i></q> | hors champ
67 | <q><i>l’Empereur</i>, rue de Malte-Saint-Honoré, 11.</q> | <b>suite</b>
67 | <q>Ruby fils, rue de Bussy, 38.</q> | début""", largeurs="8% 70% 22%") + "<p>Lue seule, la troisième ligne ressemble à une entrée. La première dit que non.</p>",
  "<p>Duménieu et al. (2023) séparent les entrées avec un modèle de langue auquel on donne des marques de mise en page. On garde l’idée, les indices visuels et le contexte, avec un modèle bien plus léger, un <b>champ aléatoire conditionnel</b> (CRF), qui réapprend en quelques secondes pendant que l’on annote.</p>",
  "Classes : B-ENTRY, I-ENTRY, SUB-ENTRY (ligne rattachée par une accolade), B-TITLE, I-TITLE, OUT OF SCOPE.", source="1808, p. 66-67")

COURBES = [("4 grandes listes (61 000 lignes)", [(20, 1579), (40, 617), (60, 328), (100, 88), (200, 33)], [(0, 126), (20, 69), (40, 44), (60, 31), (100, 15), (200, 12)]),
           ("19 autres plages (28 000 lignes)", [(20, 10214), (40, 7379), (60, 3818), (100, 2579), (200, 1595)], [(0, 2615), (20, 2224), (40, 1973), (60, 1415), (100, 1290), (200, 981)])]


def _courbes() -> str:
    """Deux panneaux, axe vertical logarithmique : fautes restantes en partant de zéro et en partant des autres volumes."""
    nombre = lambda n: f"{n:,}".replace(",", " ")
    o = ""
    for k, (nom, froid, chaud) in enumerate(COURBES):
        x = lambda n: 62 + k * 345 + n / 200 * 255
        y = lambda n: 330 - (math.log10(n) - 1) / 3.1 * 270
        o += texte(x(0) - 12, 18, nom, 16, gras=True, coul=ENCRE)
        for g in (10, 100, 1000, 10000):
            o += f'<line x1="{x(0):.0f}" x2="{x(200):.0f}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="#e3e7ed"/>'
            if k == 0:
                o += texte(x(0) - 14, y(g) + 5, nombre(g), 13, "end", coul=GRIS)
        for g in (0, 20, 40, 100, 200):
            o += texte(x(g), 352, str(g), 13, "middle", coul=GRIS)
        for serie, points, coul, dy in (("de zéro", froid, BLEU, -11), ("avec les autres volumes", chaud, ORANGE, 21)):
            o += f'<polyline points="{" ".join(f"{x(a):.1f},{y(b):.1f}" for a, b in points)}" fill="none" stroke="{coul}" stroke-width="2.5"/>'
            for a, b in points:
                o += f'<circle cx="{x(a):.1f}" cy="{y(b):.1f}" r="5" fill="{coul}" stroke="#fff" stroke-width="2"><title>{nom}, {serie}, {a} lignes annotées : {nombre(b)} fautes</title></circle>'
                if a in (0, 20, 100, 200) and not (a == 20 and coul == ORANGE):
                    o += texte(x(a) + (7 if a == 20 else 0), y(b) + (dy if b > 20 else -11), nombre(b), 14, "start" if a == 20 else "middle")
    o += texte(x(200) - 345, 372, "lignes annotées par plage", 13, "end", coul=GRIS) + texte(x(200), 372, "lignes annotées par plage", 13, "end", coul=GRIS)
    for a, coul, t in ((62, BLEU, "de zéro"), (180, ORANGE, "en partant des volumes corrigés")):
        o += f'<circle cx="{a}" cy="396" r="6" fill="{coul}"/>' + texte(a + 12, 401, t, 15)
    return svg(680, 408, o, "Lignes mal classées selon le nombre de lignes annotées, avec et sans apprentissage sur les autres volumes")


comment("2", "Classer : partir de ce que l’on a déjà corrigé",
  """<div class="eq">\\[p(y\\mid x)\\propto\\exp\\sum_{t}\\Big(\\sum_k \\lambda_k f_k(x,t,y_t)+\\mu_{y_{t-1},y_t}\\Big)\\]</div>
<p>Des indices sur chaque ligne et sa voisine (\\(f_k\\) : forme, italique, bloc), et l’enchaînement des classes (\\(\\mu\\)).</p>
<p>L’outil propose la ligne où il hésite le plus ; on répond ; il réapprend.</p>
<p><b>Nouveau :</b> il ne part plus de zéro, mais des plages déjà corrigées. Chaque indice existe en deux exemplaires, l’un commun, l’autre propre à la plage en cours (Daumé 2007).</p>""",
  "<p>Lignes encore mal classées selon le nombre de lignes annotées par plage. Le volume testé n’a jamais servi à apprendre.</p>" + _courbes()
  + "<p>Sessions réelles, parties de zéro : <b>5 047</b> lignes annotées, 1 735 fautes restantes. En partant des autres volumes et sans <b>aucune</b> réponse : 2 781.</p>",
  "<ul><li>Réponses simulées d’après les classes corrigées, elles-mêmes issues du modèle : scores un peu optimistes.</li><li>Sur les pages institutionnelles, très diverses, une centaine de réponses reste utile.</li></ul>",
  "De zéro, avant toute réponse, il n’y a pas de modèle. Avec toutes les plages, l’apprentissage dure 2 à 3 secondes par réponse. Sur quelques plages atypiques, les fautes remontent un peu après les toutes premières réponses, avant de baisser. F1 des entrées d’un volume jamais vu : 0,985.",
  source="simulation du 22 déc. 2026, 23 plages", largeurs="1fr 1.25fr")

# ================================================================ 3 et 4
d(4, "Corriger, puis assembler",
  cols("1fr 1fr", """<h3>Motivation</h3><p>Une entrée peut tenir sur trois lignes et deux pages, et son métier n’est souvent que dans le titre. Il faut des entrées entières, sous le bon titre, et un endroit simple pour corriger.</p>
<h3>Exemple</h3><p>Lu : <q>Bocquer, R. de la Grande riperie, 418.</q><br>confiance 0,32, donc ligne douteuse<br>Corrigé : <q>Bocquet, R. de la Grande Friperie, 418.</q></p>
<h3>Positionnement</h3><p>Relire l’extraction finale oblige à recommencer après chaque changement de modèle. Ici, on corrige <b>la ligne</b>, au plus près de la source.</p>""",
  """<h3>Proposition</h3><p><b>Corriger dans un tableur</b> : une rangée par ligne lue, les douteuses signalées ; on note <code>corrige = oui</code>. Une modification sans cette marque arrête la commande.</p>
<p><b>Assembler par des règles</b>, avec deux signets : l’entrée en cours et le titre en cours. Un titre courant n’en déplace aucun. L’identifiant d’une entrée vient de la clé de sa première ligne : corriger le texte ne le change pas.</p>
<h3>Évaluation</h3><p>3 032 titres et 78 778 entrées. L’étape ne fait pas d’erreur propre : une entrée mal assemblée vient d’une ligne mal classée.</p>
<h3>Limites</h3><p>Une plage qui commence au milieu d’une rubrique n’a pas de titre ; la chaîne le signale et ne le devine pas : on le rétablit à la main.</p>"""),
  "L’étape 3 écrit une table qui contient à la fois la sortie de la machine et les corrections ; une empreinte par ligne permet de savoir qui a écrit quoi. Un contrôle de l’ordre alphabétique signale les ruptures, souvent dues à une erreur de lecture ou de classe.",
  etape="3 · 4", source="docs/guide_curation.md", cle="Une erreur se corrige une fois, là où elle naît, et la suite se recalcule.")

# ================================================================ 5
pourquoi("5", "Découper une entrée : qui, quoi, où",
  "<p>Pour chercher un métier, suivre un nom ou placer une adresse, il faut les séparer.</p>",
  "<p>Couper aux virgules marche souvent, mais pas pour deux adresses, un renvoi, une raison sociale, ou un métier qui contient un lieu. Et <q>veuve</q> ou <q>aîné</q> disent <b>qui</b>, non <b>quoi</b>.</p>",
  f"""<p>{subj("Naderman (V.<sup>e</sup>)")}, {desc("<i>luthière</i>")}, {addr("rue de la Loi, 46.")}</p>
<p>{subj("Paignon et comp.")}, {desc("<i>manufact. de draps à Sedan</i> ; bureau de comptabilité à Paris")}, {addr("rue du Mail, 1.")}</p>
<p>{subj("Joubert fils et Ch. Bance")}, {addr("rue J. J. Rousseau, 10")}, {desc("<i>tiennent un atelier de gravures…</i>")}, {addr("rue Portefoin, 15.")}</p>
<p>{desc("Commissaire de police.")} {subj("Renouf")}, {addr("R. Pavée, 7.")}</p>""",
  "<p>Sur ces mêmes imprimés, un modèle de langue réentraîné sur quelques milliers d’entrées reste solide malgré le bruit de l’OCR (Abadie et al. 2022). Un grand modèle y arrive aussi : dans notre essai, il découpe comme la chaîne 321 entrées sur 324. On garde pourtant un modèle compact, <b>GLiNER</b>, qui compare chaque groupe de mots à la description d’une classe : il tourne sur place, donne un score et la position exacte de chaque morceau, et apprend de nos corrections.</p>",
  "SUBJ : nom, prénoms, état civil, qualificatifs. DESC : profession, spécialité, fonction, renvoi. ADDR : adresse, division, repères.", source="1807 et an XII, entrées réelles")

comment("5", "Découper : réentraîner sur des annotations enfin cohérentes",
  """<p>Les anciennes annotations contredisaient parfois nos règles : <q>(veuve)</q> tantôt dans le nom, tantôt dans l’activité. Le modèle avait appris l’incohérence.</p>
<ul><li><b>14 998 entrées</b> des quatre volumes corrigés, en variant les formes. Celles corrigées à la main sont toutes éligibles, même si l’activité vient avant le nom.</li><li><b>5 694 anciennes entrées</b> de volumes encore à traiter (an VI, 1809, 1824), triées. Sans elles, le modèle ne sait plus lire <q>nég., et 35, 75, 167, S.-Denis, 160</q>.</li><li>Aucune entrée proche de l’échantillon d’évaluation.</li></ul>""",
  "<p><b>Échantillon de test</b>, étiqueté à la main (441 entrées). Part des entrées sans aucune correction à faire :</p>" + table("| ancien | nouveau", """toutes | 0,980 [0,965 ; 0,990] | <b>0,986</b> [0,972 ; 0,996]
déjà corrigées à la main (75) | 0,573 | <b>0,787</b>""", num=True, largeurs="32% 34% 34%")
  + "<p><b>Volume jamais vu.</b> Le modèle apprend sur trois volumes ; on compte ses entrées identiques à la table corrigée du quatrième (3 000 tirées au sort) :</p>"
  + table("| an XII | an XIII | 1807 | 1808", """ancien modèle | 0,917 | 0,946 | 0,956 | 0,962
sans ce volume | <b>0,956</b> | <b>0,965</b> | <b>0,982</b> | 0,959""", num=True, largeurs="32% 17% 17% 17% 17%")
  + "<p><b>Volumes à venir</b> (an VI, 1809, 1824). Là où les deux modèles divergent, jugé à l’aveugle* : 14 pour le nouveau, 4 pour l’ancien, 5 égalités.</p><p class=petit>* Par un modèle de langue, à valider.</p>",
  "<ul><li>Les tables corrigées partent des sorties de l’ancien modèle : la seconde mesure l’avantage plutôt.</li><li>Aucune étiquette humaine pour les volumes à venir.</li></ul>",
  "Écart sur le test : +0,6 point [+0,3 ; +1,0], calculé sur les mêmes entrées ; 41 entrées fautives avant, 22 après. Sur l’échantillon de réglage (159 entrées), 0,974 → 0,990. Le test a été lu pour trois versions du jeu d’entraînement ; le choix s’est fait sur le réglage et sur les volumes à venir. Les 75 entrées « déjà corrigées » ont été retenues parce qu’une version précédente s’y était trompée : l’écart y est grossi. Il reste des « (de) » classés en activité : 55 entrées de l’an XIII sont encore mal corrigées. Volumes à venir : on a jugé à l’aveugle les désaccords entre les deux modèles ; an VI, 1809 et 1824 : 14 pour le nouveau, 4 pour l’ancien, 5 égalités ; an X : 20 sur 20 pour le nouveau. Jugement d’un modèle de langue, à valider. Entraînement : 6 minutes sur une carte graphique ; découpage de 600 entrées en 2 secondes.",
  source="soduco audit ner, 22 déc. 2026", largeurs="1fr 1.2fr")

# ================================================================ 6
d(4, "Livrer : garder le lien entre l’information et la page",
  cols("1fr 1.08fr", """<h3>Motivation</h3><p>Une recherche interroge des entrées ; une vérification regarde des lignes sur une page. Il faut les deux, reliées.</p>
<h3>Difficulté</h3><p>Une accolade donne une seule mention à plusieurs personnes : <q>Leroux, Guyot, Houard… } <i>adjoints</i></q>.</p>
<h3>Positionnement</h3><p>On suit le principe de l’annotation déportée (Thompson et McKelvie 1997) : ne pas recopier le texte, <b>renvoyer</b> à sa source.</p>
<h3>Proposition</h3><p>Deux fichiers JSON : la page (lignes, boîtes, texte lu et retenu) et la structure (titres, entrées, empans). Les accolades sont dépliées : chaque membre hérite de la mention.</p>""",
  """<h3>Exemple</h3><pre>{ "id": "406d3f84…",  "pages": [55],
  "text": "Naderman (V.e), *luthière*, rue de la Loi, 46.",
  "spans": [
    {"label": "SUBJ", "normalized": "Naderman (V.e)",
     "pieces": [{"line": "7-177:095d1306523b",
                 "start": 0, "end": 14}]}, … ] }</pre>
<h3>Évaluation</h3><p>Format vérifié par un schéma et des tests. En 1807 : 55 groupes à accolade, 189 membres ; 4 groupes à reprendre à la main.</p>
<h3>Limites</h3><p>Le nom des modèles OCR et de découpage n’est pas encore inscrit dans les fichiers ; un groupe à accolade reste une seule entrée pour la suite.</p>"""),
  "Aucune correction ne se fait ici : les livrables se recalculent à l’identique. L’étape refuse une plage incomplète ou périmée. Les fichiers portent la version de soduco, la date et l’empreinte de leurs sources.",
  etape="6", source="docs/format_export.md", cle="De l’adresse, on remonte à l’entrée, de l’entrée à la ligne, de la ligne au scan.")

# ================================================================ 7
pourquoi("7", "Relier deux éditions : est-ce la même entrée ?",
  "<p>C’est ce qui transforme des listes annuelles en trajectoires : rester, déménager, changer de métier, disparaître.</p>",
  "<p>Entre 1807 et 1808 : 408 millions de paires possibles, moins de 20 000 justes. Aucun indice ne suffit seul, et une ressemblance peut tromper : 26 entrées ont la même adresse, 11, rue de Sorbonne.</p>",
  table("ce qui change | exemple réel", """le nom | <q>Vaudervalle</q> → <q>Vandervalie</q>
le numéro, après 1805 | <q>R. de la Loi, 180</q> → <q>rue de la Loi, 46</q>
la rue | <q>rue de la Loi</q> → <q>rue de Richelieu</q>
l’adresse | <q>Pagès, r. de l’Echiquier</q> → <q>boul. Montmartre</q>
la rubrique | <q>LUTHIERS</q> → <q>FACTEURS D’INSTRUMENS ET LUTHIERS</q>""", largeurs="30% 70%"),
  "<p>Trois idées existent : suivre l’<b>ordre</b> des listes, comme on aligne deux séquences (Needleman et Wunsch 1970) ; <b>peser</b> les indices (Fellegi et Sunter 1969), ce qui relie aujourd’hui des recensements entiers ; <b>apprendre</b> sur des paires étiquetées (Bilenko et Mooney 2003). On a construit et comparé les trois, sans jamais mélanger leurs résultats.</p>",
  "nw suit l’ordre, splink pèse les indices, dedupe apprend sur des paires étiquetées. La méthode nw est décrite en annexe.", source="entrées réelles, an XII à 1808")

d(4, "Relier : plus une ressemblance est rare, plus elle compte",
  cols("1fr 1fr", """<h3>Proposition</h3><p>Chaque accord ou désaccord a un poids, comparé à ce que donnerait le hasard :</p><div class="eq">\\[w=\\log_2\\frac{m}{u},\\qquad W=\\log_2\\frac{\\lambda}{1-\\lambda}+\\sum_k w_k\\]</div>""",
  """<ul><li>\\(m\\) : fréquence de l’accord entre vraies paires ;</li><li>\\(u\\) : fréquence entre paires au hasard ;</li><li>\\(\\lambda\\) : chance qu’une paire prise au hasard soit juste ;</li><li>un poids de +1 double les chances.</li></ul><p>Deux rubriques sont liées quand <b>les mêmes personnes</b> s’y retrouvent, quel que soit leur titre.</p>""")
  + "<h3>Exemple : la veuve Nadermann, de 1807 à 1808. Probabilité 0,9993</h3>"
  + cascade([("point de départ", -14.61), ("nom identique", 11.72), ("nom rare", 2.06), ("rubrique liée,/« luthière » commun", 9.32), ("même numéro,/autre voie", 1.91)], h=250, label="Poids 1807 vers 1808"),
  "Le modèle ignore que la rue de la Loi est devenue la rue de Richelieu : le nom, la rubrique et le numéro suffisent. Seul le poids du nom est appris sur des étiquettes, celles des autres paires d’éditions ; tout le reste est estimé sur les deux éditions à relier. Tous les poids sont en annexe.",
  sorte="comment", etape="7", source="sortie de soduco align splink", cle="Un lien se lit comme une addition : on peut l’expliquer et le discuter.")

EV = [("an XIII → 1807, humain (59)", [("nw", .614, .948), ("splink", .921, 1.0)]), ("an XIII → 1807, assisté (177)", [("nw", .576, .974), ("splink", .842, .980)]),
      ("1807 → 1808, humain (60)", [("nw", .903, .970), ("dedupe", .733, .986), ("splink", .963, 1.0)]), ("1807 → 1808, assisté (197)", [("nw", .873, .989), ("dedupe", .826, .989), ("splink", .950, .994)]),
      ("an XII → an XIII, machine (113)*", [("nw", .885, .975), ("splink", .897, .992)])]
CM = {"nw": BLEU, "dedupe": VERT, "splink": ORANGE}
def _eval():
    o, y = "", 34
    x = lambda v, k: (330 if k == 0 else 830) + (v - .5) / .5 * 390
    for k, t in enumerate(("Rappel : part des vraies paires retrouvées", "Précision : part des liens qui sont justes")):
        o += texte(x(.5, k), 14, t, 17, gras=True, coul=ENCRE)
        for v in (.5, .6, .7, .8, .9, 1):
            o += f'<line x1="{x(v, k):.0f}" x2="{x(v, k):.0f}" y1="26" y2="376" stroke="#e3e7ed"/>' + texte(x(v, k), 394, str(v).replace(".", ","), 14, "middle", coul=GRIS)
    for nom, ms in EV:
        h = 20 * len(ms) + 14
        o += texte(315, y + h / 2 + 2, nom, 17, "end")
        for i, (m, r, p) in enumerate(ms):
            yy = y + 14 + i * 20
            for k, v in enumerate((r, p)):
                o += f'<circle cx="{x(v, k):.1f}" cy="{yy}" r="6" fill="{CM[m]}" stroke="#fff" stroke-width="2"><title>{nom}, {m} : {f'{v:.3f}'.replace('.', ',')}</title></circle>'
                o += texte(x(v, k) - 12, yy + 5, f"{m} {v:.3f}".replace(".", ","), 14, "end", coul="#444")
        y += h + 10
    return svg(1240, 402, o, "Rappel et précision des trois méthodes")

d(4, "Relier : résultats des trois méthodes", _eval()
  + cols("1fr 1fr", "<p>« Humain » : étiqueté sans réponse suggérée. « Assisté » : la réponse majoritaire des méthodes était proposée. Entre parenthèses, le nombre d’entrées. <b>*</b> Étiqueté par un modèle de langue, <b>à valider</b>.</p>",
         "<p><b>Contrôle sans étiquettes :</b> aller de l’an XII à 1807 directement ou par l’an XIII mène à la même entrée dans <b>98,9 %</b> des cas ; de l’an XIII à 1808 par 1807, <b>99,3 %</b>.</p>"),
  "L’écart est le plus fort quand la numérotation change (an XIII → 1807). Une précision de 1,000 sur si peu de liens peut cacher une valeur réelle de 0,80. Les étiquettes de la paire évaluée ne servent jamais à apprendre ses poids. Un accord entre deux chemins ne prouve pas que le lien est juste.",
  sorte="mesures", etape="7", source="soduco audit entries, audit chain", cle="splink retrouve plus d’entrées sans se tromper davantage ; c’est la méthode retenue.")

d(4, "Relier : ce que le modèle suppose, et ce que l’on a vérifié",
  table("hypothèse | vérification sur les données | conséquence", """Les indices sont <b>indépendants</b> | Faux pour rubrique et métier : dans les paires fausses, ils s’accordent ensemble 18 à 27 fois plus que par hasard | une seule comparaison pour les deux ; idem pour rue et numéro
Les poids s’estiment <b>sans étiquettes</b> | Faux pour le nom : le calcul prend des voisins pour de vraies paires | poids du nom appris sur d’autres éditions ; liens absurdes : <b>423 → 5</b>
Les paires de <b>même nom</b> représentent les vraies paires | En partie : elles contiennent des personnes inscrites deux fois. « Autre rubrique » y est 3 fois trop fréquent (0,125 contre 0,039) | pénalité trop faible (−2,9 bits au lieu de −4,5) ; effet limité sur les liens
Chaque paire est jugée <b>seule</b> | Faux : une entrée a au plus une correspondante. Un modèle qui l’impose retrouve 359 des 456 liens ajoutés par règle, mais fait plus de liens faux (15 au lieu de 8) | non retenu pour relier ; <b>utile pour compter</b> : il estime mieux la part des entrées qui restent""", largeurs="24% 43% 33%"),
  "Part des entrées ayant une correspondante, an XIII → 1807 : 0,54 pour le modèle actuel, 0,60 pour le modèle un-à-un, 0,59 à 0,65 sur les étiquettes ; 1807 → 1808 : 0,83, 0,88, et 0,86 à 0,90. Les liens faux sont comptés sur les deux échantillons « assistés ». Le détail du modèle un-à-un est en annexe.",
  sorte="limites", etape="7", source="docs/alignement_probabiliste.md", cle="Les probabilités classent bien les liens ; elles ne sont pas des taux de réussite exacts.")

# ================================================================ 8 et 9
d(4, "Joindre et situer",
  cols("560px 1fr", img("carte1807.png", 560, "Carte des adresses de 1807 placées") + '<p class="petit">1807, sans fond de carte : les adresses dessinent les rues. Cercle rouge : la veuve Nadermann.</p>',
  """<h3>Motivation et difficulté</h3><p>Lire deux éditions côte à côte (étape 8), puis sur le plan (étape 9). Mais <q>rue de la Loi, 46</q> n’est pas un point : le nom a changé, les numéros aussi, et trois rues s’appellent Hyacinthe.</p>
<h3>Positionnement</h3><p>Géocoder avec des sources datées et dire son imprécision (Cura et al. 2018), plutôt que confier le point à un modèle de langue (ReaGeo, 2026), dont on ne peut pas vérifier la réponse.</p>
<h3>Proposition</h3><p>Une grille de 10 m, où se multiplient les indices : nom de la voie, numéro, repères, division. Si deux lieux restent possibles, <b>on ne place pas</b>.</p>
<h3>Évaluation</h3><p>1807 : 20 156 adresses, <b>89,5 % placées</b>, étendue médiane de 22 m.</p>
<h3>Limites</h3><p>Aucune comparaison avec des adresses placées par un historien. Si la bonne voie manque dans les sources, 13 % des adresses vont dans une autre rue sans avertissement.</p>"""),
  "La jointure garde les entrées sans correspondante : arrivées, départs, ou liens manqués. 1 340 adresses ambiguës, 671 inconnues, 70 hors zone, 35 sans adresse. Avant 1805, la division réduit l’ambiguïté : 87 à 97 % de réponses justes sur 3 375 textes. Le géocodeur est un projet voisin, encore un prototype.",
  etape="8 · 9", source="soduco locate, 1807")

# ================================================================ Discussion
d(5, "Ce qui est acquis",
  cols("1fr 1fr", """<ol><li><b>De la page à la trajectoire.</b> 78 778 entrées de quatre éditions, structurées et reliées ; 89,5 % des adresses de 1807 placées.</li><li><b>Tout se vérifie.</b> Chaque information renvoie à sa ligne et à sa place sur le scan.</li><li><b>Les corrections servent.</b> Le classement et le découpage partent maintenant des volumes corrigés ; en simulation, il reste bien moins de lignes à annoter.</li></ol>""",
  table("étape | erreurs qui restent", """lecture | ≈ 7 % des lignes ont une erreur*
classes | ≈ 1 % des lignes*
découpage | ≈ 1 % des entrées ; 3 à 5 % sur un volume jamais vu
liens 1807 → 1808 | ≈ 4 à 5 % manqués, moins de 1 % de faux""", largeurs="34% 66%") + '<p class="petit">* Relecture par un modèle de langue, à valider.</p>'),
  "Ces taux ne se multiplient pas : une lettre fausse n’empêche presque jamais un lien. Mais un numéro mal lu se retrouve tel quel sur la carte.",
  cle="Le point faible est la lecture des noms et des numéros, non plus le découpage ni les liens.")

d(5, "Limites",
  table("limite | ce qu’il faut en déduire", """<b>Une entrée n’est pas une personne</b> : la veuve Nadermann en a deux par édition | regrouper avant de compter
<b>Des échantillons petits</b> : 59 et 60 entrées étiquetées sans aide pour les liens | un écart d’un ou deux points ne prouve rien
<b>Des références corrigées par nous</b>, à partir des sorties de la machine | une erreur que personne n’a vue compte comme juste
<b>Des étiquettes provisoires</b>, posées par un modèle de langue | ne pas les citer avant validation humaine
<b>Une entrée sans lien n’a pas forcément disparu</b> | tenir compte des liens manqués pour compter les départs
<b>Quatre volumes proches</b>, sur cinq ans | en 1824, l’écriture change : un découpage appris sur eux seuls y échoue""", largeurs="55% 45%"),
  "La généralisation à un volume jamais vu est mesurée pour les étapes 2 et 5, mais parmi quatre volumes proches. L’essai fait sur 1824 montre que cela ne suffit pas : il faut étiqueter quelques dizaines d’entrées d’un nouveau volume avant de le traiter.")

d(5, "Et ensuite",
  cols("1fr 1fr 1fr", """<h3>D’abord</h3><ul><li><b>Un second lecteur.</b> Deux modèles ouverts, sur place, relisent chaque page ; l’humain ne voit que ce que les deux contestent. Sur quatre pages : 29 entrées à revoir, les 16 erreurs y sont. À confirmer sur quelques dizaines de pages relues par un humain.</li><li><b>Valider</b> les étiquettes provisoires.</li></ul>""",
  """<h3>Puis</h3><ul><li><b>Traiter les huit volumes</b>, après avoir étiqueté quelques dizaines d’entrées de chacun, et mesurer le temps humain réellement économisé.</li><li><b>Regrouper les entrées par personne</b> dans une édition, puis suivre plus de deux éditions à la fois.</li><li><b>Évaluer le géocodage</b> sur des adresses placées à la main.</li></ul>""",
  """<h3>Réutiliser les liens</h3><ul><li><b>Corriger la lecture</b> quand deux entrées reliées diffèrent d’une lettre.</li><li><b>Un répertoire daté des rues</b> : Loi → Richelieu.</li><li><b>Ancien et nouveau numéros</b> : le 180 est-il devenu le 46 ?</li></ul>"""),
  "Le second lecteur est la piste la plus prometteuse : elle s’attaque au point faible, et deux travaux de 2026 (Yi ; Matei et Fink) la confirment sur d’autres corpus.",
  cle="Le prochain gain viendra de la lecture : deux lecteurs indépendants plutôt qu’un seul meilleur modèle.")

# ================================================================ Annexes
def annexe(titre: str, corps: str, notes: str, **options: str) -> None:
    d(6, titre, corps, notes, sorte=options.pop("sorte", "annexe"), **options)


annexe("A1 · La même entrée, étape après étape",
  table("étape | ce que devient la veuve Nadermann de 1807", f"""0 · ocr | <code>&lt;span data-word-confidence="1.00 …"&gt;Naderman (V.&lt;sup&gt;e&lt;/sup&gt;), &lt;i&gt;luthière&lt;/i&gt;, rue de la Loi, 46.&lt;/span&gt;</code>
1 · extract | une ligne : clé <code>095d1306523b</code>, page 55, boîte (475, 255)–(870, 268) sur 1000
2 · label, 3 · tabulate | début d’entrée (B-ENTRY) ; lecture sûre (confiance 1,0)
4 · assemble | une entrée, sous <q>FACTEURS D’INSTRUMENS ET LUTHIERS.</q>
5 · tag | {subj("Naderman (V.e)")}, {desc("<i>luthière</i>")}, {addr("rue de la Loi, 46.")}
6 · export | entrée <code>406d3f84…</code>, trois empans, chacun relié à la ligne <code>7-177:095d1306523b</code>
7 · align | an XIII : probabilité 0,974 ; 1808 : probabilité 0,9993
8 · join | une ligne de tableau : 1807 à gauche, 1808 à droite
9 · locate | <q>n° 46 › rue de la Loi</q> → rue de Richelieu, 48,86581 N, 2,33704 E, étendue 54 m""", largeurs="20% 80%"),
  "Un empan est une portion de texte repérée par ses positions de début et de fin.", cle="À chaque étape, on peut remonter jusqu’au scan.")

annexe("A2 · Lecture directe : les 20 désaccords", cols("1fr 1fr", *[table("page | chaîne | directe | verdict", x, largeurs="13% 33% 33% 21%") for x in ("""XII, 181 | Projettés | Projettée | directe
XII, 181 | Crouelle | Croutelle | directe
XII, 181 | R. Galaade | R. Galande | directe
XII, 181 | Deffandre | Deflandre | directe
XII, 181 | Deladrene | Deladreue | indécidable
XII, 181 | Delamoy | Delanoy | directe
XIII, 804 | Fourcadele | Fourcadelle | directe
XIII, 804 | Batave, 34 | Batave, 31 | indécidable
XIII, 804 | Lévers | Leviers | directe
XIII, 804 | L.-Villeray | L.-Villermay | directe""", """XIII, 804 | Paly-Basch | Paly-Rasch | directe
XIII, 804 | 5—42 | 5—424 | directe
XIII, 804 | Lionet | Lioult | directe
XIII, 804 | Cbs. | Obs. | <b>chaîne</b>
1807, 172 | Périn | Pérint | directe
1807, 172 | Péronville | Pérouville | indécidable
1807, 172 | Pius | Piis | directe
1807, 172 | Rennemont | Rennepont | directe
1808, 64 | Bigny | Bligny | directe
1808, 64 | Latel | Catel | directe""")]),
  "Verdicts rendus sur l’image agrandie par le même modèle qui avait lu la page : à valider. « Cbs. » est bien ce qui est imprimé : une abréviation d’Observatoire au caractère abîmé ; la lecture directe l’a rétablie sans le dire. À la ligne Louyer-Villermay, elle a aussi écrit « R. » là où l’image montre plutôt « H. ».", source="data/lines/lecture_directe.machine.csv")

annexe("A3 · Méthode nw : suivre l’ordre des deux listes",
  cols("1fr 1.05fr", """<p>On parcourt les deux listes en parallèle, sans revenir en arrière. Si <q>Mounier</q> et <q>Péan</q> se correspondent, le <q>Pagès</q> placé entre eux est sans doute le même.</p>"""
  + table("1807 | 1808 | ressemblance", """Mounier, rue des Jeuneurs, 16 | Mounier, rue des Jeuneurs, 16 | 1,00
<b>Pagès, rue de l’Echiquier, 38</b> | <b>Pagès, boul. Montmartre, 14</b> | <b>0,742</b>
Péan de Saint-Gilles, pl. des Vosges, 6 | Péan-de-Saint-Gille, pl. des Vosges, 6 | 0,92""", largeurs="39% 39% 22%")
  + "<p>À 0,742, sous le seuil de 0,75, la paire est d’abord rejetée. Le contexte la sauve.</p>",
  """<h3>Alignement</h3><div class="eq">\\[H_{i,j}=\\max\\big(H_{i-1,j},\\,H_{i,j-1},\\,H_{i-1,j-1}+S_{ij}-0{,}75\\big)\\]</div>
<h3>Entre deux paires sûres, un modèle probabiliste (pair-HMM)</h3><p>On somme sur tous les alignements possibles. Pour Pagès :</p><div class="eq">\\[P=\\frac{T_{MM}^2\\,\\lambda}{T_{MM}^2\\,\\lambda+T_{MX}T_{XY}T_{YM}}\\approx 0{,}73\\]</div><p>La ressemblance seule est défavorable (\\(\\lambda\\approx 0{,}1\\)) ; la position est favorable à 28 contre 1. On garde les paires de probabilité supérieure à 1/2 : elles forment toujours un alignement cohérent.</p>"""),
  "T : probabilités de transition (MM 0,774, MX 0,161, MY 0,065). Calcul revérifié à la main. Force : l’ordre des listes. Faiblesse : il faut d’abord apparier les rubriques par leurs titres.", source="docs/alignement_ordonne.md")

annexe("A4 · Tous les poids de splink",
  cols("1fr 1fr", table("nom | XII → XIII | XIII → 07 | 07 → 08", """identique | 12,06 | 11,98 | 11,72
ressemblance ≥ 0,92 | 9,63 | 9,59 | 9,76
≥ 0,88 | 6,78 | 7,22 | 6,64
≥ 0,7 | 1,41 | 1,61 | 1,18
sans rapport (fixé) | −7,97 | −7,97 | −7,97""", num=True, largeurs="43% 19% 19% 19%") + table("rubrique et activité | XII → XIII | XIII → 07 | 07 → 08", """liée, 2 mots communs | 11,14 | 12,24 | 12,14
liée, 1 mot | 8,63 | 8,74 | 9,32
liée, aucun mot commun | 4,81 | 6,05 | 4,79
liée, activité absente | 4,53 | 4,31 | 4,41
autre rubrique | −3,05 | −2,86 | −3,70""", num=True, largeurs="43% 19% 19% 19%"),
  table("adresse | XII → XIII | XIII → 07 | 07 → 08", """voie complète, même numéro | 12,67 | 9,27 | 12,17
voie partielle, même numéro | 10,84 | 7,14 | 8,15
voie complète, autre numéro | 5,72 | 6,59 | 3,68
2 mots communs | 4,68 | 6,74 | 3,20
1 mot commun | 2,23 | 4,26 | −1,23
même numéro, autre voie | 2,80 | −0,79 | 1,91
autre | −3,30 | −1,71 | −3,38""", num=True, largeurs="43% 19% 19% 19%") + table("ensemble | XII → XIII | XIII → 07 | 07 → 08", """point de départ | −14,95 | −15,25 | −14,61
part des entrées ayant une correspondante | 0,66 | 0,54 | 0,83""", num=True, largeurs="43% 19% 19% 19%")),
  "Poids estimés le 21 décembre 2026. « Liée » : rubriques liées par leurs entrées. Entre an XIII et 1807, « un mot commun » pèse plus (4,26) que « même numéro » (−0,79) : la renumérotation a rendu le numéro inutile.")

annexe("A5 · Alignement : tous les résultats",
  table("échantillon | méthode | précision | rappel | exactitude par entrée", """an XIII → 1807, humain, 59 entrées | nw | 0,948 | 0,614 | 0,757
 | <b>splink</b> | 1,000 [0,802 ; 1] | <b>0,921</b> | <b>0,953</b>
an XIII → 1807, assisté, 177 | nw | 0,974 | 0,576 | 0,720
 | <b>splink</b> | 0,980 | <b>0,842</b> | <b>0,887</b>
1807 → 1808, humain, 60 | nw | 0,970 | 0,903 | 0,908
 | dedupe | 0,986 | 0,733 | 0,771
 | <b>splink</b> | 1,000 [0,795 ; 1] | <b>0,963</b> | <b>0,970</b>
1807 → 1808, assisté, 197 | nw | 0,989 | 0,873 | 0,886
 | dedupe | 0,989 | 0,826 | 0,845
 | <b>splink</b> | 0,994 | <b>0,950</b> | <b>0,956</b>
an XII → an XIII, machine, 113, provisoire | nw | 0,975 [0,949 ; 0,992] | 0,885 [0,826 ; 0,944] | 0,896 [0,840 ; 0,945]
 | splink | 0,992 [0,980 ; 1] | 0,897 [0,840 ; 0,952] | 0,917 [0,868 ; 0,960]""", num=True, largeurs="33% 11% 19% 19% 18%"),
  "Exactitude par entrée : part des entrées de gauche dont la réponse (la bonne correspondante, ou aucune) est juste. Estimations pondérées par le plan de sondage. Liens livrés : nw 11 931, 7 973 et 15 661 ; splink 11 931, 11 556 et 16 810.")

annexe("A6 · Imposer « au plus une correspondante »",
  cols("1fr 1.1fr", """<h3>Le modèle essayé</h3><p>Au lieu de juger chaque paire seule, on considère l’ensemble des liens comme un tout où chaque entrée sert au plus une fois :</p><div class="eq">\\[P(\\text{liens})\\propto\\prod_{(i,j)}\\varphi\\,\\frac{m_{ij}}{u_{ij}},\\qquad \\varphi=\\frac{k}{(n_1-k)(n_2-k)}\\]</div><p>\\(k\\), le nombre de liens attendus, s’ajuste tout seul. Une paire est retenue si sa probabilité dépasse 1/2 (Sadinle 2017).</p>
<h3>Pourquoi il lie davantage</h3><p>Quand presque toutes les entrées ont déjà leur correspondante, il reste peu de rivales : le point de départ monte de 3 à 6 bits. Les déménagés passent, mais aussi des homonymes.</p>""",
  table("deux paires d’éditions | modèle livré | un-à-un", """<b>an XIII → 1807</b> : liens | 11 556 | 11 941
assisté (177) : justes, faux | 153, 4 | 142, 7
humain (59), exactitude | 0,953 | 0,950
part qui reste (étiquettes : 0,59 à 0,65) | 0,54 | <b>0,60</b>
<b>1807 → 1808</b> : liens | 16 810 | 17 393
assisté (197) : justes, faux | 177, 4 | 177, 8
humain (60), exactitude | 0,970 | 0,922
part qui reste (étiquettes : 0,86 à 0,90) | 0,83 | <b>0,88</b>""", num=True, largeurs="54% 23% 23%")
  + "<p><b>Décision :</b> garder le modèle livré pour relier. Pour estimer combien d’entrées restent d’une année à l’autre, le modèle un-à-un est plus juste.</p>"),
  "Marginales calculées par propagation de messages, en une dizaine de secondes ; poids de l’adresse et de la rubrique réestimés sous la contrainte. Les étiquettes n’ont servi qu’à évaluer. L’hypothèse qui casse : des homonymes dans la même rubrique ne sont pas des paires « au hasard ».", source="essai du 22 déc. 2026")

annexe("A7 · Les étiquettes disponibles, et ce qu’elles valent",
  table("jeu | taille | fait par | sert à", """classes de lignes, en session | 5 047 lignes | humain | entraîner le CRF, plage par plage
corrections de lignes | 5 273 lignes | humain | corriger ; servir de référence (optimiste) pour évaluer le CRF
découpage, évaluation | 600 entrées (159 pour régler, 441 pour tester) | humain | évaluer seulement, jamais entraîner
découpage, entraînement | 14 998 entrées de quatre volumes, et 5 694 anciennes | modèle, relu et corrigé par un humain (en partie pour les anciennes) | entraîner GLiNER
liens an XIII → 1807 et 1807 → 1808 | 59 et 60 entrées | humain | évaluer ; poids du nom des autres paires
liens, mêmes paires | 177 et 197 entrées | humain, réponse proposée | idem
<b>liens an XII → an XIII</b> | 148 entrées, dont 113 tirées au sort par type de cas | <b>modèle de langue</b> | évaluer seulement, <b>à valider</b>
<b>lecture de l’OCR, à l’aveugle</b> | 240 lignes | <b>modèle de langue</b> | seuil de doute, <b>à valider</b>
<b>classes, à l’aveugle</b> | 128 lignes | <b>modèle de langue</b> | contrôle, <b>à valider</b>
<b>lecture directe</b> | 4 pages, 324 entrées | <b>modèle de langue</b> | comparer à la chaîne, <b>à valider</b>""", largeurs="30% 24% 20% 26%")
  + "<p><b>Trois règles :</b> ne jamais régler un paramètre sur le test ; ne jamais apprendre sur la paire évaluée ; ne jamais présenter comme une référence humaine ce qu’une machine a étiqueté.</p>",
  "Les fichiers « machine » portent ce mot dans leur nom (*.machine-entrees.csv, ocr.machine.csv, classes.machine.csv) pour ne pas être confondus avec les étiquettes humaines.", source="data/")

annexe("A8 · Cas d’école",
  table("cas | éditions | ce que fait la chaîne", """<b>Lettre mal lue</b> : <q>Nausouty, <i>général</i></q> → <q>Nansouty (général)</q>, rue de Verneuil, 43 | 1807 → 1808 | relié, 0,9999 : le reste de l’entrée compense une lettre
<b>Rue renommée</b> : <q>Dubasta</q>, rue de la Loi, 28 → rue de Richelieu, 28 | 1807 → 1808 | relié, 0,957, sans savoir que c’est la même rue
<b>Nom déformé et numéro changé</b> : <q>Neynens (taill.)</q>, R. de la Loi, 297 → <q>Nenainsse, <i>taill.</i></q>, rue de la Loi, 84 | an XIII → 1807 | relié à 0,763 : rubrique, métier et rue portent le lien ; plausible, à relire
<b>Succession</b> : <q>Maugin (Café de l’Opéra)</q> → <q>Spronck (café de l’Opéra)</q> | an XII → an XIII | relié à 0,649 : même café, même adresse, autre tenancier. Juste ou faux ? Cela dépend de la question
<b>Voisins</b> : Girardin et Bernard, R. de Vaugirard, 1021 | an XII → an XIII | non relié (0,019) depuis la révision du modèle
<b>Déménagé</b> : <q>Soubeiran</q>, agent de change | 1807 → 1808 | relié par le rattrapage : seul de ce nom dans sa rubrique
<b>Double inscription</b> : <q>Nadermann</q>, luthiers et musique | toutes | un lien par rubrique ; la personne n’est pas reconstituée""", largeurs="47% 16% 37%"),
  "En l’an XII, Spronck tient déjà un café au 1223 de la même rue ; en l’an XIII, il a aussi le café de l’Opéra. Le cas de la succession montre que « même entrée » est une convention : la chaîne relie des entrées, pas des personnes ni des fonds de commerce.", source="entrées réelles")

annexe("A9 · Relancer la chaîne",
  """<pre>uv run soduco status   annuaires/1807_AD75-PER292              # étapes faites ou périmées, commande suivante
uv run soduco ocr      annuaires/&lt;volume&gt;/&lt;plage&gt; --apply      # 0  machine GPU
uv run soduco extract  annuaires/&lt;volume&gt; --apply              # 1
uv run soduco label    annuaires/&lt;volume&gt;/&lt;plage&gt;              # 2  interactif
uv run soduco tabulate annuaires/&lt;volume&gt; --apply              # 3  puis corriger dans un tableur, relancer
uv run soduco assemble annuaires/&lt;volume&gt; --apply              # 4
uv run soduco tag      annuaires/&lt;volume&gt; --apply              # 5  puis corriger, relancer
uv run soduco export   annuaires/&lt;volume&gt; --apply              # 6
uv run soduco align splink annuaires/&lt;A&gt; annuaires/&lt;B&gt; --apply # 7
uv run soduco join     annuaires/alignments/&lt;A&gt;__&lt;B&gt;.splink.csv --apply   # 8
uv run soduco locate   annuaires/&lt;volume&gt; --date 1807 --apply  # 9  facultatif</pre>"""
  + cols("1fr 1fr", "<h3>Voir</h3><p><code>soduco view ocr | directory | alignment</code> : la lecture posée sur le scan, le volume livré, les paires à relire.</p>", "<h3>Mesurer</h3><p><code>soduco audit crf | ner | entries | alignment | chain</code> : les chiffres de cette présentation viennent de ces audits, de <code>docs/</code> et, pour la lecture et le géocodage, des deux projets voisins.</p>"),
  "Sans --apply, une commande calcule, vérifie tout et liste les fichiers qu’elle écrirait. Documentation de référence : docs/pipeline.md. Détail de l’alignement : docs/alignement_ordonne.md, docs/alignement_probabiliste.md, et la présentation alignement_splink.html (poids antérieurs à la révision).")

def biblio(titre, lignes, notes):
    annexe(titre, table("étape | référence | apport", lignes, largeurs="13% 55% 32%"), notes, sorte="bibliographie")


biblio("Références : positionnement, lecture, structure", """<b>général</b> | Greif G., Griesshaber N., Greif R. (2025). arXiv 2504.00414 | grands modèles sur des annuaires allemands
 | Yi R. (2026). Double Triangle Annotation. arXiv 2605.25781 | deux lecteurs indépendants, humain sur les désaccords
 | Matei A., Fink G. A. (2026). Ensembles of Vision–Language Models… arXiv 2612.16771 | l’accord entre modèles comme mesure de fiabilité
<b>0 · lire</b> | Datalab. <i>Chandra OCR 2</i> ; Hu E. J. et al. (2022). LoRA. <i>ICLR</i> | modèle de départ et réentraînement
 | Vesalainen A. et al. (2026). Error Patterns in Historical OCR. arXiv 2602.14524 | la modernisation silencieuse
 | Gómez Rey M. et al. (2026). arXiv 2608.24976 | la correction après coup dégrade souvent
<b>2 · classer</b> | Duménieu B., Carlinet E., Abadie N., Chazalon J. (2023). Entry Separation… <i>ICDAR</i>. arXiv 2302.08948 | séparer les entrées des mêmes annuaires
 | Lafferty J. et al. (2001). Conditional Random Fields. <i>ICML</i> ; Settles B., Craven M. (2008). <i>EMNLP</i> | le modèle ; choisir les lignes à annoter
 | Daumé III H. (2007). Frustratingly Easy Domain Adaptation. <i>ACL</i> | partir des volumes déjà corrigés
<b>5 · découper</b> | Abadie N. et al. (2022). A Benchmark of NER Approaches in Historical Documents. <i>DAS</i> ; Tual S. et al. (2023). <i>ICDAR</i> | la tâche, sur les mêmes imprimés
 | Zaratiana U. et al. (2024). GLiNER. <i>NAACL</i> ; Stepanov I. et al. (2026). arXiv 2602.18487 | le modèle, version à deux encodeurs""",
  "Références complètes dans docs/.")

biblio("Références : livrer, relier, situer, évaluer", """<b>6 · livrer</b> | Thompson H. S., McKelvie D. (1997). Hyperlink Semantics for Standoff Markup. <i>SGML Europe</i> | annoter par renvois
<b>7 · relier</b> | Fellegi I. P., Sunter A. B. (1969). A Theory for Record Linkage. <i>JASA</i> 64(328) | les poids
 | Linacre R. et al. (2022). Splink. <i>IJPDS</i> 7(3) ; Winkler W. E. (1990) | l’implémentation ; la ressemblance des noms
 | Sadinle M. (2017). Bayesian Estimation of Bipartite Matchings. <i>JASA</i>. arXiv 1601.06630 | au plus une correspondante
 | Allman E. S. et al. (2009). Identifiability of Parameters in Latent Structure Models. <i>Ann. Statist.</i> 37(6A) | ce que l’on peut estimer sans étiquettes
 | Proffit G., Litvine A., Diduch E. et al. (2025). A First Full-Count Linking of English and Welsh Censuses, 1851–1921. Document de travail, Cambridge | la même méthode à grande échelle
 | Needleman S. B., Wunsch C. D. (1970) ; Durbin R. et al. (1998) ; Miyazawa S. (1995) | la méthode nw
 | Bilenko M., Mooney R. J. (2003). <i>KDD</i> ; Gregg F., Eder D. (2022). <i>Dedupe</i> | la méthode dedupe
<b>9 · situer</b> | Cura R. et al. (2018). Historical Collaborative Geocoding. <i>IJGI</i> 7(7) | sources datées, imprécision
 | <i>ReaGeo</i> (2026). Findings of ACL | géocoder par un modèle de langue
<b>évaluer</b> | Efron B. (1979) ; Kish L. (1965) ; Clopper C. J., Pearson E. S. (1934) | intervalles de confiance, échantillons à poids inégaux""",
  "La méthode du géocodeur est présentée dans le projet voisin latynnalocate.")

if __name__ == "__main__":
    sortie = ICI.parent / "chaine.html"
    sortie.write_text(page("La chaîne soduco : des annuaires imprimés aux personnes suivies"), encoding="utf-8")
    print(sortie, f"{sortie.stat().st_size / 1e6:.1f} Mo")
