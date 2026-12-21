"""Contenu de la présentation de la chaîne. `python3 docs/presentations/source/deck.py` écrit `docs/presentations/chaine.html`
(demande `node` pour les formules) ; `voir.py` rend les diapos en images et signale celles qui débordent.
Les nombres viennent des rapports d'audit, de `docs/` et des volumes traités au 21 décembre 2026."""

from outils import BLEU, ENCRE, GRIS, ICI, ORANGE, VERT, addr, barres, cascade, cols, d, desc, fiche, img, page, subj, svg, table, texte

CLAIR = "#9aa3b0"
N12, N13 = "<q>Nadermann (Ve.), R. de la Loi, 180. — Butte des Moulins.</q>", "<q>Nadermann (Ve.), R. de la Loi, 180.—B. des Moulins</q>"
N07, N08 = "<q>Naderman (V.<sup>e</sup>), <i>luthière</i>, rue de la Loi, 46.</q>", "<q>Naderman, (Ve.) <i>luthière</i>, rue de Richelieu, 46.</q>"

# ================================================================ Introduction
d(0, "", '<div class="titre"><h1>Des annuaires imprimés aux personnes suivies d’une édition à l’autre</h1><p>La chaîne de traitement <b>soduco</b> : annuaires parisiens de l’an XII à 1808, de la page numérisée à l’entrée structurée, reliée et située.</p><p class="petit">Présentation technique · état au 21 décembre 2026<br>Touche <b>T</b> : notes · <b>S</b> : fenêtre de l’orateur · <b>O</b> : vue d’ensemble</p></div><div class="hero">' + img("page55.jpg", 380, "Page 55 du volume 1807, chaque ligne encadrée selon sa classe") + "</div>",
  "Page 55 de l’annuaire de 1807, telle que la chaîne la voit : chaque cadre est une ligne lue par l’OCR ; bleu pour une entrée, orange pour un titre, gris pour ce qui est hors champ. Toute la présentation suit une entrée de cette page : la veuve Nadermann, luthière.")

d(0, "Une même personne, quatre éditions, quatre écritures",
  cols("1fr 1fr", img("an12.jpg", 560, "Extrait de l’an XII") + "<p><b>An XII</b>, p. 246</p>" + img("a1807.jpg", 480, "Extrait de 1807") + "<p><b>1807</b>, p. 55</p>",
       img("an13.jpg", 464, "Extrait de l’an XIII") + "<p><b>An XIII</b>, p. 215</p>" + img("a1808.jpg", 432, "Extrait de 1808") + "<p><b>1808</b>, p. 59</p>"),
  "Nadermann perd un n. « Veuve » s’écrit de trois façons. Le numéro 180 devient 46 : les rues de Paris sont renumérotées en 1805. La rue de la Loi devient rue de Richelieu. La rubrique « Luthiers » devient « Facteurs d’instrumens et luthiers ». Chercher un texte identique ne permet jamais de retrouver cette personne sur quatre éditions, alors qu’un lecteur n’hésite pas.",
  cle="Le nom, le numéro, la rue et la rubrique changent ; pour un lecteur, c’est la même veuve. La chaîne doit faire ce rapprochement pour près de 80 000 entrées.")

d(0, "Pourquoi une chaîne ?",
  cols("1fr 1fr", """<h3>Ce que l’on veut savoir</h3><ul><li>Qui exerce quoi, où, chaque année ?</li><li>Qui reste, déménage, change de métier, disparaît ?</li><li>Comment les métiers se répartissent-ils dans la ville ?</li></ul>
<h3>Ce que l’on a</h3><p>Des PDF. Quatre volumes entièrement traités : <b>78 778 entrées</b> sous 3 032 titres. Huit autres restent à traiter (ans VI à X, 1809, 1816, 1824).</p>""",
  """<h3>Pourquoi pas une seule étape ?</h3><p>On pourrait demander à un grand modèle « transforme cette page en tableau ». Trois raisons de découper :</p><ul><li><b>Retrouver la source</b> : chaque information renvoie à sa ligne et à sa place sur la page.</li><li><b>Mesurer</b> : les principales étapes sont évaluées séparément ; on sait d’où vient une erreur.</li><li><b>Corriger une fois</b> : une correction faite à la main est réappliquée automatiquement quand un modèle change.</li></ul>"""),
  "78 778 = 17 459 + 20 898 + 20 709 + 19 712. Le découpage en étapes a un coût : les erreurs se transmettent. Il est accepté pour ces trois raisons. On y revient en conclusion.",
  cle="Le but n’est pas seulement d’extraire, mais de produire des données vérifiables et corrigeables.")

d(0, "Principe général : dix étapes, chacune répond à une question",
  '<div class="chaine">' + "".join(f"<div{' class=h' if h else ''}><b>{a}</b>{b}<i>{c}</i></div>" for a, b, c, h in [
      ("0 · ocr", "Qu’est-ce qui est écrit ?", "modèle de lecture d’images, réentraîné", 0), ("1 · extract", "Où commence chaque ligne ?", "règles sur le HTML de l’OCR", 0),
      ("2 · label", "Quel est le rôle de la ligne ?", "modèle CRF, guidé par des réponses humaines", 1), ("3 · tabulate", "Que faut-il corriger ?", "table relue à la main", 1), ("4 · assemble", "Quelles lignes vont ensemble ?", "règles, arbre des titres", 0),
      ("5 · tag", "Qui, quoi, où ?", "modèle GLiNER réentraîné, relecture", 1), ("6 · export", "Comment livrer le volume ?", "deux fichiers JSON liés", 0), ("7 · align", "Est-ce la même entrée ?", "Fellegi-Sunter (splink)", 1),
      ("8 · join", "Comment lire deux éditions ensemble ?", "table jointe", 0), ("9 · locate", "Où est-ce dans Paris ?", "géocodeur probabiliste", 0)]) + "</div>"
  + cols("1fr 1fr", "<h3>Une étape = une transformation</h3><p>Elle lit le fichier de l’étape précédente et écrit le sien à côté. Par défaut, elle vérifie tout sans rien écrire ; l’option <code>--apply</code> lance l’écriture.</p>",
         "<h3>Deux natures d’étapes</h3><p>Des modèles statistiques là où il faut de la souplesse (0, 2, 5, 7, 9) ; des règles fixes partout où elles suffisent (1, 3, 4, 6, 8). En orange : les étapes où un humain décide ou corrige.</p>"),
  "Étapes 0 à 5 : par plage de pages. Étape 6 : par volume. Étapes 7 et 8 : par paire de volumes. L’étape 9 est facultative. À l’étape 7, trois méthodes sont comparées (nw, splink, dedupe) ; elles ne sont jamais fusionnées ; splink s’est montrée la meilleure.")

d(0, "La même entrée, étape après étape",
  table("étape | ce que devient la veuve Nadermann de 1807", f"""0 · ocr | <code>&lt;span data-word-confidence="1.00 …"&gt;Naderman (V.&lt;sup&gt;e&lt;/sup&gt;), &lt;i&gt;luthière&lt;/i&gt;, rue de la Loi, 46.&lt;/span&gt;</code>
1 · extract | une ligne : clé <code>095d1306523b</code>, page 55, boîte (475, 255)–(870, 268) sur 1000
2 · label, 3 · tabulate | classe <b>B-ENTRY</b> : cette ligne commence une entrée ; lecture sûre (confiance 1,0)
4 · assemble | une entrée, rangée sous <q>FACTEURS D’INSTRUMENS ET LUTHIERS.</q>
5 · tag | {subj("Naderman (V.e)")}, {desc("<i>luthière</i>")}, {addr("rue de la Loi, 46.")}
6 · export | entrée <code>406d3f84…</code>, trois empans (portions de texte), chacun relié à la ligne <code>7-177:095d1306523b</code>
7 · align | an XIII : probabilité 0,974 ; 1808 : probabilité 0,9993
8 · join | une ligne de tableau : 1807 à gauche, 1808 à droite, « apparié »
9 · locate | <q>n° 46 › rue de la Loi</q> → rue de Richelieu, 48,86581 N, 2,33704 E, étendue 54 m""", largeurs="20% 80%"),
  "C’est le fil rouge : on retrouve cette entrée à chaque étape. Le bleu, l’orange et le vert désignent partout le sujet, la description et l’adresse.",
  cle="À chaque étape, on peut remonter jusqu’au scan.")

d(0, "Quatre idées à la base de la chaîne",
  cols("1fr 1fr", """<div class="idee"><b>1. L’imprimeur a déjà structuré la page.</b><br>Italique, retraits, titres centrés, ordre alphabétique, ponctuation : autant d’indices réguliers. On les donne aux modèles au lieu de les effacer.</div>
<div class="idee"><b>2. Un indice rare vaut plus qu’un indice fréquent.</b><br>Deux <q>Nadermann</q> : presque sûrement la même famille. Deux <q>Martin</q> : cela ne prouve presque rien. Plus une ressemblance est rare, plus elle compte.</div>""",
  """<div class="idee"><b>3. Le contexte lève les ambiguïtés.</b><br><q>rue de Malte-Saint-Honoré, 11.</q> : début d’entrée ou suite de la précédente ? La ligne précédente donne la réponse.</div>
<div class="idee"><b>4. Un modèle doit signaler ses doutes.</b><br>Chaque modèle donne un score de confiance. On relit d’abord ce qu’il signale : 18 % des lignes, et les liens pour lesquels deux réponses se valent.</div>"""),
  "1 : étapes 0, 2, 4, et la méthode nw de l’étape 7. 2 : étape 7. 3 : étapes 2 et 9, méthode nw. 4 : étapes 0, 2, 3, 5, 7, 9.")

d(0, "Une correction faite une fois, réappliquée à chaque exécution",
  cols("1.05fr 1fr", """<h3>Le problème</h3><p>On corrige 1 000 lignes, puis un meilleur modèle arrive : faut-il choisir entre le modèle et les corrections ?</p>
<h3>Le mécanisme (étapes 3 et 5)</h3><ol><li><b>Capturer</b> : les lignes marquées <code>corrige = oui</code> vont dans un fichier de corrections versionné.</li><li><b>Régénérer</b> la sortie de la machine.</li><li><b>Réappliquer</b> : la correction l’emporte toujours.</li></ol><p>Si une correction ne retrouve plus sa ligne, la commande <b>s’arrête</b> et le signale : aucune correction ne disparaît sans avertissement.</p>""",
  """<h3>Comment retrouver la bonne ligne</h3><p>Chaque ligne a une clé tirée de son texte, pas de sa position :</p><div class="eq">\\[\\text{clé}=\\operatorname{sha1}_{12}(\\text{texte OCR normalisé})\\]</div><p>Elle ne change pas si l’on redécoupe les plages ou les blocs. Elle change si un nouvel OCR lit la ligne autrement : la correction est alors à revoir, et la commande le signale.</p>"""
  + table("lignes corrigées | an XII | an XIII | 1807 | 1808", "par volume | 1 517 | 1 210 | 1 065 | 1 481", num=True)),
  "Une modification sans « corrige = oui » arrête aussi la commande (la commande compare chaque ligne à ce que la machine avait écrit). --force prend la sortie machine pour ces lignes. Mode d’emploi : docs/guide_curation.md.",
  sorte="méthode", cle="Les décisions humaines sont conservées avec leur historique ; le reste peut toujours être recalculé.", source="docs/guide_curation.md")

d(0, "Le corpus traité",
  table("| an XII | an XIII | 1807 | 1808 | total", """pages traitées (pages communes à deux plages comptées deux fois) | 417 | 369 | 248 | 275 | 1 309
lignes | 20 327 | 24 637 | 22 625 | 22 236 | 89 825
dont corrigées à la main | 1 517 | 1 210 | 1 065 | 1 481 | 5 273
dont lecture douteuse | 4 869 | 5 838 | 3 182 | 3 030 | 16 919
titres | 872 | 919 | 603 | 638 | 3 032
<b>entrées</b> | <b>17 459</b> | <b>20 898</b> | <b>20 709</b> | <b>19 712</b> | <b>78 778</b>
hors champ (titres courants, folios…) | 1 589 | 2 442 | 846 | 973 | 5 850""", num=True, largeurs="38% 12% 12% 12% 12% 14%")
  + "<p>Deux familles d’imprimés : La Tynna an XII et an XIII (divisions révolutionnaires après l’adresse, <q>— Butte des Moulins</q>), puis 1807 et 1808 (professions en italique, nouvelle numérotation des rues).</p>",
  "Les volumes 1807 et 1808 sont mieux imprimés et mieux numérisés : deux fois moins de lignes douteuses. Les lignes hors champ ne sont pas supprimées : elles restent dans les fichiers livrés, avec leur classe.", sorte="mesures",
  cle="Une entrée n’est pas une personne : la veuve Nadermann est aussi sous <q>MUSIQUE (MARCHANDS DE)</q>.")

# ================================================================ 0 OCR
d(1, "OCR : lire les lignes, et dire où l’on doute", fiche("Qu’est-ce qui est écrit, ligne par ligne ?", "le PDF du volume", "du HTML : une balise par ligne, un score par mot, une boîte")
  + cols("1.1fr 1fr", """<h3>Pourquoi réentraîner un modèle</h3><p>Un OCR généraliste lit bien le français, mais se trompe sur ce qui compte ici : noms propres, numéros de rue, chiffres anciens, groupes à accolade. Or un nom faux risque de faire perdre une personne.</p>
<div class="idee"><b>Intuition.</b> Pour <q>rue</q> ou <q>boulanger</q>, la langue aide à deviner. Pour un nom propre ou un numéro, elle n’aide pas : seule l’image décide. C’est donc là que se concentrent les erreurs, et c’est là que le modèle doit signaler ses doutes.</div>""",
  table("imprimé | lu | confiance", """Mont<b>h</b>olon (de), R. Bergère, 1018 | Mo<b>u</b>tholon | 0,49
R. de la Grande <b>F</b>riperie | Grande <b>r</b>iperie | 0,32
place Maube<b>rt</b> | Place Maube<b>rr</b> | 0,78
Faub. St.-Denis : <b>F</b>b. | <b>1 </b>b. | 0,88
<b>B</b>alaine, <i>aux rochers de Cancale</i> | <b>L</b>alaine | 0,38
Do<b>u</b>et, R. N. S. Marc | Do<b>n</b>et | <b>0,91</b>""", largeurs="50% 30% 20%") + '<p class="petit">Lignes relues sur le scan par un modèle de langue, sans voir la lecture de l’OCR ; à valider par un humain.</p>'),
  "u et n sont le même dessin retourné : Douet / Donet, Montholon / Moutholon, Encelain / Eucelain. La dernière ligne montre la limite : le modèle se trompe avec une forte confiance (0,91), et aucun seuil raisonnable ne signalerait cette ligne.",
  sorte="intuition", etape="0", source="data/lines/ocr.machine.csv")

d(1, "Méthode : adapter un grand modèle sans tout réentraîner",
  cols("1fr 1fr", """<h3>Modèle</h3><p><b>Chandra 2</b>, modèle en libre accès, transforme l’image d’une page en HTML (blocs, titres, italiques). Réentraîné sur <b>223 pages</b> d’annuaires, il devient <b>latynna-v4</b>.</p>
<h3>Réentraînement léger (LoRA)</h3><div class="eq">\\[W' = W + \\tfrac{\\alpha}{r}\\,B A,\\qquad r=16,\\ \\alpha=32\\]</div><p>Les paramètres \\(W\\) du modèle ne changent pas ; on apprend seulement deux petites matrices \\(A\\) et \\(B\\), qui les corrigent. Peu de paramètres à apprendre, donc peu de pages nécessaires. La partie qui analyse l’image n’est pas modifiée ; l’entraînement parcourt trois fois les pages.</p>""",
  """<h3>Ce que l’on apprend au modèle</h3><ul><li>mettre une entrée dans une seule balise <code>&lt;span&gt;</code>, même si elle occupe deux lignes imprimées (<q>180. — / B. des Moulins</q>) ;</li><li>noter les accolades en fin de ligne (<q>Leroux, } <i>adjoints</i>.</q>) ;</li><li>garder l’orthographe d’époque.</li></ul>
<h3>Utilisation</h3><p>Le modèle tourne sur une machine à carte graphique (GPU), avec le logiciel vLLM. Il lit un mot par fragments ; le score du mot est celui du fragment le moins sûr. La place d’une ligne sur la page est <b>estimée</b> après la lecture.</p><p>Lire le scan à sa pleine résolution a apporté l’essentiel du gain sur les noms : 58 erreurs au lieu de 85.</p>"""),
  "Tout le réentraînement est fait dans le projet voisin finetuning_chandra_for_directories. soduco ne fait qu’appeler latynna et renuméroter les pages à partir de 1. La boîte estimée peut être décalée d’une ligne dans une colonne serrée.",
  sorte="méthode", etape="0", cle="Le modèle sait déjà lire ; on lui apprend seulement les particularités des annuaires.")

d(1, "Mesures : cinq fois moins de numéros faux",
  cols("1fr 1fr", "<h3>57 pages de test jamais vues, 181 382 caractères</h3>"
  + table("| Chandra 2 | latynna-v4", """caractères faux | 1 975 (1,09 %) | <b>1 044 (0,58 %)</b>
numéros faux ou manquants | 266 | <b>53</b>
groupes à accolade justes | 6 à 7 sur 38 | <b>27 sur 38</b>
mise en page (score F1*) | 67 à 100 % | <b>98 à 100 %</b>""", num=True, largeurs="42% 29% 29%")
  + "<p>Les caractères faux de latynna-v4 sont comptés <b>sans une page</b> (an XIII, p. 120), qu’il lit dans le désordre. Avec elle, il en a 1 273 de plus, soit 2 317 : plus que le modèle de départ.</p><p class=\"petit\">* F1 : résume en un nombre les oublis et les erreurs ; 100 % (ou 1) = parfait.</p>",
  "<h3>Lignes fausses selon le score du mot le moins sûr</h3>" + barres([("&lt; 0,5", 24, ORANGE, "24 sur 40"), ("0,5 – 0,7", 7, ORANGE, "7 sur 40"), ("0,7 – 0,8", 2, CLAIR, "2 sur 40"), ("0,8 – 0,9", 1, CLAIR, "1 sur 40"), ("0,9 – 0,97", 3, CLAIR, "3 sur 40"), ("≥ 0,97", 0, CLAIR, "0 sur 40")], w=590, gauche=110, label="Erreurs par tranche de confiance")
  + "<p>En orange, sous le seuil retenu de <b>0,7</b> : 18 % des lignes, environ 70 % des erreurs. Environ <b>7 %</b> des lignes ont au moins une erreur.</p>"),
  "Le seuil de 0,7 vient de ces 240 lignes : entre 0,7 et 0,9, une ligne n’est pas plus souvent fausse qu’au-dessus. Avec un seuil de 0,9, il faudrait relire deux fois plus de lignes (38 %) pour trouver 81 % des erreurs. Cette relecture à l’aveugle a été faite par un modèle de langue, pas par un humain : ordre de grandeur à valider.",
  sorte="mesures", etape="0", cle="Limites : le seuil laisse passer les erreurs faites avec confiance (<q>Donet</q>, 0,91) ; en 1807, des « 3 » sont lus « 5 ».", source="docs/pipeline.md ; relecture provisoire")

# ================================================================ 1 extract
d(1, "Lignes : donner une identité à chaque ligne", fiche("Où commence chaque ligne, et comment la désigner ?", "le HTML de l’OCR", "une liste de lignes : texte, clé, position, scores")
  + cols("1fr 1.1fr", """<h3>Pourquoi une étape à part</h3><p>Toute la suite (classes, corrections, empans, surlignage sur le scan) se réfère à des lignes. Si la façon de désigner une ligne change, on perd tout ce qui s’y rapporte.</p>
<div class="idee"><b>Intuition.</b> « La 26<sup>e</sup> ligne de la page 55 » change dès qu’une ligne est ajoutée au-dessus. « La ligne qui dit <q>Naderman (V.e)…</q> » reste la même.</div>""",
  """<h3>Deux désignations</h3>""" + table("| exemple | sert à", """<code>uid</code> | <code>246.4.22</code> : page, bloc, ligne | retrouver le lieu sur la page
<code>cle</code> | <code>095d1306523b</code> | rattacher durablement une correction
clé répétée | <code>…~2</code> | la 2<sup>e</sup> ligne de même texte""", largeurs="20% 42% 38%")
  + """<h3>Règles strictes</h3><ul><li>un <code>&lt;span&gt;</code> = une ligne ; du texte hors de tout <code>&lt;span&gt;</code> arrête la commande en citant page, bloc et extrait ;</li><li>si le nombre de scores n’est pas celui des mots, on ne garde aucun score, plutôt que de les attribuer aux mauvais mots.</li></ul>"""),
  "La normalisation du texte avant le sha1 (NFC, espaces) ne doit jamais changer : la modifier invaliderait toutes les clés, donc toutes les corrections. Limite : une clé suit le texte lu ; un nouvel OCR qui corrige une lettre donne une nouvelle clé, et la correction associée est signalée comme n’ayant plus de ligne.",
  sorte="intuition et méthode", etape="1", cle="Ni modèle ni réglage : l’étape traite tout, ou s’arrête en indiquant la ligne en cause.")

# ================================================================ 2 label
d(2, "Classer les lignes : regarder aussi la ligne précédente", fiche("Quel est le rôle de cette ligne : entrée, suite, titre, hors champ ?", "les lignes, en ordre de lecture", "une classe et une probabilité par ligne")
  + cols("1.35fr 1fr", table("p. | ligne lue (1808) | classe", """66 | <q>Rose, <i>culott.</i>, rue St.-Honoré, 253.</q> | B-ENTRY
66 | <q>Rose, (Ant.) <i>culott. (de la maison de</i></q> | B-ENTRY
67 | <q><i>Gaze, (F. de) Glaces, (M. de) Graveurs. - PARIS. 173</i></q> | OUT OF SCOPE
67 | <q><i>l’Empereur</i>, rue de Malte-Saint-Honoré, 11.</q> | <b>I-ENTRY</b>
67 | <q>Ruby fils, rue de Bussy, 38.</q> | B-ENTRY""", largeurs="7% 66% 27%")
  + '<p class="petit">B- : début · I- : suite · SUB-ENTRY : ligne rattachée (accolade) · B-TITLE, I-TITLE : titre · OUT OF SCOPE : hors champ</p>',
  """<h3>Le problème</h3><p>Une entrée est coupée par un changement de page, avec un titre courant (le rappel des rubriques en haut de page) au milieu. Lue seule, la ligne <q>l’Empereur, rue de Malte…</q> ressemble à une entrée normale.</p>
<div class="idee"><b>Intuition.</b> Un lecteur lève l’ambiguïté en regardant au-dessus : <q>(de la maison de</q> attend une suite. Il faut un modèle qui classe les lignes <b>ensemble</b>, et non une par une.</div>"""),
  "88 % des lignes sont des débuts d’entrée. Les autres classes sont rares (I-ENTRY 0,64 %, SUB-ENTRY 0,78 %), mais une seule erreur suffit à fabriquer une fausse personne ou à en couper une vraie. Une règle fixe échoue : la mise en page change selon les volumes et les rubriques.",
  sorte="intuition", etape="2", source="1808, p. 66-67")

d(2, "Méthode : le modèle choisit les lignes à faire classer",
  cols("1fr 1fr", """<h3>Champ aléatoire conditionnel (CRF)</h3><div class="eq">\\[p(y\\mid x)=\\frac{1}{Z(x)}\\exp\\sum_{t}\\Big(\\sum_k \\lambda_k f_k(x,t,y_t)+\\mu_{y_{t-1},y_t}\\Big)\\]</div>
<ul><li>\\(f_k\\) : indices de la ligne \\(t\\) (type de bloc OCR, forme des mots, italique) et de la ligne précédente ;</li><li>\\(\\mu\\) : quelles classes se suivent souvent ;</li><li>deux pénalités contre le surapprentissage (L1 = 0,1 ; L2 = 0,01).</li></ul>
<p>Pour chaque ligne, on retient la classe la plus probable compte tenu de toutes les autres lignes, \\(p(y_t\\mid x)\\), plutôt que la suite de classes la plus probable (algorithme de Viterbi). La probabilité affichée est ainsi celle de la classe choisie.</p>""",
  """<h3>Apprentissage actif</h3><ol><li>L’annotateur classe 12 lignes variées.</li><li>Le CRF est aussitôt réentraîné.</li><li>Il propose la ligne où il hésite le plus : le plus petit écart entre ses deux meilleures classes,</li></ol><div class="eq">\\[t^\\star=\\arg\\min_t\\;\\big(p_{(1)}(t)-p_{(2)}(t)\\big)\\]</div><p>puis on recommence. Une ligne voisine est proposée en même temps : le modèle apprend ainsi quelles classes se suivent.</p>
<p>Bilan : <b>4 899 lignes classées par un humain</b> sur 89 197, soit 5,5 %. Un modèle par plage de pages, car la mise en page varie.</p>"""),
  "Pourquoi un CRF en 2026 ? Il se réentraîne après chaque réponse, sur quelques dizaines de lignes : c’est ce qui permet l’interaction. Ses indices portent sur la typographie, pas sur le vocabulaire. Les indices utiles, repérés en les retirant un à un : bloc OCR, forme des mots, italique, ligne précédente.",
  sorte="méthode", etape="2", source="src/soduco/crf/")

APP = [(1, .948), (2, .967), (4, .975), (8, .978), (16, .979), (32, .979)]
def _courbe():
    x = lambda i: 70 + i * 92
    y = lambda v: 20 + (.985 - v) / .045 * 170
    o = "".join(f'<line x1="60" x2="560" y1="{y(v):.0f}" y2="{y(v):.0f}" stroke="#e3e7ed"/>' + texte(52, y(v) + 5, str(v).replace(".", ","), 15, "end", coul=GRIS) for v in (.94, .95, .96, .97, .98))
    o += '<polyline fill="none" stroke="#1f5fbf" stroke-width="2.5" points="' + " ".join(f"{x(i)},{y(v):.1f}" for i, (_, v) in enumerate(APP)) + '"/>'
    for i, (n, v) in enumerate(APP):
        o += f'<circle cx="{x(i)}" cy="{y(v):.1f}" r="5" fill="#1f5fbf" stroke="#fff" stroke-width="2"><title>{n} page{'s' if n > 1 else ''} : {f'{v:.3f}'.replace('.', ',')}</title></circle>' + texte(x(i), 222, str(n), 16, "middle")
    o += texte(x(0) + 12, y(.948) + 5, "0,948", 16) + texte(x(5), y(.979) - 12, "0,979", 16, "middle")
    return svg(580, 245, o + texte(310, 243, "pages annotées", 15, "middle", coul=GRIS), "F1 ENTRY selon le nombre de pages annotées")

d(2, "Mesures : les entrées sont sûres, les cas rares le sont moins",
  cols("1fr 1fr", "<h3>Modèle testé sur des pages qu’il n’a pas vues</h3>" + table("| de la même plage | d’un autre volume", """lignes bien classées | 0,964 | 0,969
F1 des entrées entières | <b>0,980</b> [0,974 ; 0,985] | <b>0,985</b>
F1 des titres entiers | 0,871 | 0,874
<i>pour comparer : tout classer B-ENTRY</i> | <i>0,930</i> | """, num=True, largeurs="48% 32% 20%")
  + "<h3>F1 des classes rares</h3>" + barres([("I-TITLE", .74, CLAIR, "0,74"), ("SUB-ENTRY", .45, ORANGE, "0,45"), ("I-ENTRY", .30, ORANGE, "0,30")], w=560, gauche=120, maxi=1, h=32, label="F1 des classes rares"),
  "<h3>F1 des entrées selon l’effort d’annotation</h3>" + _courbe() + "<p>Dès 4 pages, le modèle atteint presque son meilleur niveau. En relisant les 5 % de lignes les moins sûres, on trouve 53 % des erreurs.</p>"),
  "Il faut comparer 0,980 à la dernière ligne du tableau : tout classer en début d’entrée donne déjà 0,930, car 88 % des lignes le sont. Le gain du CRF est surtout dans les titres (0 si l’on classe tout en début d’entrée, 0,30 avec une règle typographique). Le biais est à signaler : une erreur du modèle passée inaperçue compte ici comme juste. Un contrôle à l’aveugle de 128 lignes par un modèle de langue donne environ 1 % d’erreur. Listes principales : 0,998 ; pages institutionnelles : 0,74 à 0,95.",
  sorte="mesures", etape="2", cle="Limite : les classes de référence sont celles du modèle, corrigées à la main ; ces scores sont donc plutôt optimistes.", source="soduco audit crf, 21 déc. 2026")

# ================================================================ 3 tabulate
d(2, "Corriger : dans un tableur, sans perdre son travail", fiche("Que faut-il corriger, et comment ne pas refaire ce travail ?", "les lignes classées", "un tableau à corriger, une rangée par ligne lue")
  + cols("1fr 1fr", """<h3>Pourquoi un tableur</h3><p>On trie, on filtre et on corrige dans un outil familier. La colonne <code>douteuse</code> indique où regarder d’abord.</p>
<div class="idee"><b>Intuition.</b> Le même fichier contient le résultat de la machine et les corrections humaines. Il faut donc savoir, pour chaque ligne, <b>ce qui vient de la machine et ce qui vient du correcteur</b>.</div>
<h3>Exemple réel (an XIII)</h3><p><q>Bocquer, R. de la Grande riperie, 418.</q><br>confiance 0,32 → <code>douteuse = oui</code> → corriger en <q>Bocquet, R. de la Grande Friperie, 418.</q> et noter <code>corrige = oui</code></p>""",
  table("geste | ce que l’on écrit", """corriger | le texte ou la classe, puis <code>corrige = oui</code>
supprimer | classe <code>SUPPRIMÉE</code>
ajouter une ligne oubliée | clé <code>&lt;clé précédente&gt;+1</code>
rétablir un titre en tête de plage | clé <code>debut+1</code>
déplacer | supprimer, puis copier à la bonne place""", largeurs="46% 54%")
  + """<h3>Ce qui arrête la commande</h3><ul><li>une cellule modifiée sans <code>corrige = oui</code> ;</li><li>une correction dont la ligne n’existe plus ;</li><li>une classe inconnue.</li></ul>"""),
  "Une plage qui commence au milieu d’une rubrique n’a pas de titre : la chaîne ne le devine jamais ; on le rétablit à la main en première ligne. Le choix du seuil de doute est un compromis entre le nombre de lignes à relire et le nombre d’erreurs qui restent (Chow, 1970) : 0,7 signale 18 % des lignes, dont environ 28 % sont vraiment fausses.",
  sorte="intuition et méthode", etape="3", cle="5 273 lignes corrigées sur les quatre volumes, réappliquées à chaque exécution.", source="docs/guide_curation.md")

# ================================================================ 4 assemble
d(2, "Assembler : des lignes aux entrées, des titres à l’arbre", fiche("Quelles lignes vont ensemble, et sous quel titre ?", "les lignes classées et corrigées", "entrées, titres et leur parent")
  + cols("1fr 1fr", """<h3>Pourquoi l’arbre compte</h3><p><q>Naderman (V.e)</q> ne se comprend pas sans sa rubrique ; en 1807, au moins trois entrées sur quatre n’ont <b>aucune</b> description : le métier, s’il y en a un, est dans le titre.</p>
<div class="idee"><b>Intuition.</b> On lit avec deux signets : l’un sur l’entrée en cours, l’autre sur le titre en cours. Un titre courant ou un numéro de page ne déplace aucun des deux.</div>
<p>L’entrée coupée par le changement de page est ainsi reconstituée :<br><q>Rose, (Ant.) <i>culott. (de la maison de l’Empereur</i>, rue de Malte-Saint-Honoré, 11.</q></p>""",
  """<pre># LISTES PARTICULIÈRES…               13 311 entrées
  ## AGENS DE CHANGE.                      96
     Membres composant le syndicat.         2
  ## ARCHITECTES.                         188
     Anciens greffiers des bâtimens.        6
  ## BOULANGERS.                          109
     Syndics.                               3</pre>
<h3>Règles</h3><ul><li>le niveau d’un titre est son nombre de <code>#</code> ; son parent est le dernier titre de niveau supérieur ;</li><li>identifiant stable : \\(\\text{uuid5}(\\text{document},\\ \\text{clé de la 1re ligne})\\) : corriger une ligne ne le change pas ;</li><li>le rapport signale les ruptures d’ordre alphabétique : souvent une erreur de lecture ou de classe.</li></ul>"""),
  "Limite connue : l’arbre est propre à chaque plage. Les entrées avant le premier titre d’une plage n’ont pas de rubrique et ne sont jamais rattachées d’office à la plage précédente, souvent non contiguë. Il faut alors rétablir le titre à la main.",
  sorte="intuition et méthode", etape="4", source="1807, p. 7-177, rapport d’assemblage", cle="Des règles fixes : si une entrée est mal assemblée, c’est la classe d’une ligne qu’il faut corriger, à l’étape 3.")

# ================================================================ 5 tag
d(2, "Qui, quoi, où : découper une entrée", fiche("Dans cette entrée, qui est le sujet, que fait-il, où est-il ?", "le texte de l’entrée", "des empans (portions de texte) SUBJ, DESC, ADDR et leur score")
  + f"""<p>{subj("Paignon et comp.")}, {desc("<i>manufact. de draps à Sedan</i>; bureau de comptabilité à Paris")}, {addr("rue du Mail, 1.")}</p>
<p>{subj("Joubert fils et Ch. Bance")}, {addr("rue J. J. Rousseau, 10")}, {desc("<i>tiennent un atelier de gravures et d’impressions en taille-douce</i>")}, {addr("rue Portefoin, 15.")}</p>
<p>{subj("Brindeau")}; {desc("<i>v.</i> Carlier, Brindeau et Merda.")} &emsp; {subj("Dreyer (le baron de)")}, {desc("(ambassadeur du Danemarck)")}, {addr("R. S. Dominique, 176.—F. de Gren.")}</p>"""
  + cols("1fr 1fr", """<h3>Pourquoi pas des règles</h3><p>« Couper aux virgules » marche pour <q>Fonsorbe, <i>carross.</i>, rue de Turenne, 25.</q> Pas pour deux adresses, un renvoi, une raison sociale, ou un métier qui contient un lieu (<q>draps à Sedan</q>).</p>""",
  """<div class="idee"><b>Intuition.</b> On reconnaît un nom à sa <b>place</b> et à sa <b>forme</b>, sans l’avoir dans un dictionnaire. Un modèle de langue déjà entraîné sait ce qu’est « une adresse postale » ; il reste à lui montrer les habitudes de nos annuaires.</div>"""),
  "Conventions : SUBJ comprend prénoms, état civil et qualificatifs (veuve, aîné, de) ; DESC comprend profession, spécialité, fonction, renvoi ; ADDR comprend adresse, division, repères. Renvoi : « v. Carlier, Brindeau et Merda » renvoie à une autre entrée.",
  sorte="intuition", etape="5", source="1807 et an XIII, entrées réelles")

d(2, "Méthode : comparer chaque groupe de mots à la description d’une classe",
  cols("1fr 1fr", """<h3>GLiNER, version à deux réseaux</h3><p>Un réseau transforme le texte en vecteurs, un autre fait de même pour la <b>description des classes</b>. Chaque groupe de mots de \\(i\\) à \\(j\\) reçoit un score pour chaque classe :</p><div class="eq">\\[\\text{score}(i,j,c)=\\sigma\\big(\\mathbf h_{ij}^{\\top}\\,\\mathbf e_c\\big)\\]</div>
<p>On garde les meilleurs groupes qui ne se chevauchent pas. Les classes sont décrites en anglais :</p>""" + table("classe | description donnée au modèle", """SUBJ | person or business name
DESC | activity description
ADDR | postal address""", largeurs="25% 75%"),
  """<h3>Réentraînement</h3><ul><li>15 002 entrées, tirées pour couvrir les formes typographiques ; les textes de l’échantillon d’évaluation en sont exclus ;</li><li>le modèle lit le texte sans mise en forme ; ses empans sont ensuite reportés sur le texte d’origine.</li></ul>
<h3>Signaler les entrées à relire</h3><p>On signale une entrée d’après la <b>forme</b> du découpage, sans liste de mots propre à un volume : aucun empan, score sous 0,9, texte laissé de côté, pas de sujet au début, enchaînement inhabituel.</p><p>1,1 % des entrées sont signalées ; 75 % d’entre elles sont bien fausses, mais on ne repère ainsi que 37 % des erreurs.</p>
<h3>Essayé, non retenu</h3><p>GLiNER-relex, trois fois plus gros : pas moins d’erreurs.</p>"""),
  "σ : fonction sigmoïde. h_ij : vecteur du groupe de mots, e_c : vecteur de la classe. Avec deux réseaux, les classes sont encodées une fois pour toutes. Chaque correction est réappliquée comme à l’étape 3, la clé étant ici l’identifiant de l’entrée.",
  sorte="méthode", etape="5", source="docs/pipeline.md, étape 5")

d(2, "Mesures : 98 entrées sur 100 sans rien à corriger",
  cols("1fr 1fr", "<h3>600 entrées relues par un humain</h3>" + table("| valeur | IC 95 %", """<b>entrées entièrement justes</b> | <b>0,979</b> | 0,967 – 0,987
F1 SUBJ (qui) | 0,986 |
F1 DESC (quoi) | 0,950 |
F1 ADDR (où) | 0,995 | """, num=True, largeurs="52% 20% 28%")
  + "<h3>Part d’entrées justes, par type</h3>" + barres([("courantes", .993, CLAIR, "0,993"), ("forme rare", .941, CLAIR, "0,941"), ("enchaînement rare", .923, CLAIR, "0,923"), ("modèles en désaccord", .519, ORANGE, "0,519")], w=590, gauche=200, maxi=1, h=33, label="Exactitude par strate"),
  "<h3>L’erreur la plus typique : le qualificatif du nom</h3>" + table("juste | prédit", f"""{subj("Verduc (veuve)")}, {addr("R. d’Anjou…")} | {subj("Verduc")} {desc("(veuve)")}, {addr("R. d’Anjou…")}
{subj("Richelieu (de)")} | {subj("Richelieu")} {desc("(de)")}
{subj("Berthé (aîné)")} | {subj("Berthé")} {desc("(aîné)")}""")
  + "<p><b>Cause trouvée :</b> le jeu d’entraînement étiquette ces mots tantôt SUBJ, tantôt DESC. Le modèle reproduit cette incohérence.</p><p><b>Conséquence à l’étape 7 :</b> <q>Chanez (mad.)</q>, réduit à <q>Chanez</q>, était relié à un général du même nom. 118 cas corrigés à la main dans les quatre volumes.</p>"),
  "L’exactitude est pondérée par le plan de sondage : les cas difficiles sont volontairement surreprésentés dans l’échantillon. Par volume : an XII 0,955, an XIII 0,983, 1807 0,990, 1808 0,991. Le type « modèles en désaccord » réunit les entrées où deux modèles se contredisaient au moment du tirage. La correction du jeu d’entraînement attend une machine GPU.",
  sorte="mesures", etape="5", cle="Limite : l’adresse est presque toujours juste ; la séparation entre le nom et ses qualificatifs reste mal apprise.", source="soduco audit ner, 21 déc. 2026")

# ================================================================ 6 export
d(2, "Livrer : garder le lien entre l’information et la page", fiche("Sous quelle forme livrer un volume, sans perdre d’où vient chaque chose ?", "lignes, corrections, entrées balisées", "deux fichiers JSON liés")
  + cols("1fr 1.08fr", """<h3>Pourquoi deux fichiers</h3><p>Pour une recherche historique, on interroge des entrées ; pour vérifier une lecture, on regarde des lignes sur une page. Chaque usage a son fichier.</p>
<div class="idee"><b>Intuition.</b> Ne pas recopier l’information, mais <b>renvoyer</b> à sa source. L’adresse n’est pas « un texte », c’est « les caractères 28 à 46 de cette entrée, portés par telle ligne, à tel endroit du scan ».</div>
<ul><li><code>document.json</code> : pages, blocs, lignes, boîtes, texte lu et texte retenu ;</li><li><code>structure.json</code> : titres, entrées, empans, hors champ.</li></ul>""",
  """<pre>{ "id": "406d3f84…",  "pages": [55],
  "text": "Naderman (V.e), *luthière*, rue de la Loi, 46.",
  "spans": [
    {"label": "SUBJ", "start": 0,  "end": 14,
     "normalized": "Naderman (V.e)", "pieces": [
       {"line": "7-177:095d1306523b", "start": 0, "end": 14}]},
    {"label": "DESC", "start": 16, "end": 26,
     "normalized": "luthière", …},
    {"label": "ADDR", "start": 28, "end": 46,
     "normalized": "rue de la Loi, 46.", …} ],
  "quality": {"ocr_doubtful": false, "corrected_ner": true, …} }</pre>
<p class="petit">Extrait réel, abrégé (« … »).</p>"""),
  "Aucune correction ne se fait ici : les fichiers livrés se recalculent à l’identique. L’étape refuse une plage dont une étape manque ou est plus ancienne que son entrée. Le format est décrit par un JSON Schema ; les fichiers portent la version de soduco, la date et l’empreinte du PDF et des fichiers lus.",
  sorte="intuition et méthode", etape="6", source="docs/format_export.md")

d(2, "Le cas des accolades : une mention pour plusieurs personnes",
  cols("1fr 1.1fr", """<h3>Ce que voit le lecteur</h3><pre>Leroux,                  }
Guyot,                   }
Houard,                  }  adjoints.
Péan de Saint Gilles,    }
Richard Montjoyeux,      }
Caron jeune,             }</pre><p>Six personnes partagent une seule mention. Lue ligne à ligne, la page ne donne cette fonction qu’à une seule.</p>
<div class="idee"><b>Intuition.</b> L’accolade est une mise en facteur, comme en algèbre : \\((a+b+c)\\cdot x\\). On la développe.</div>""",
  """<h3>Ce que livre l’export</h3><p>Un groupe garde une seule entrée, avec ses <b>membres</b> ; chacun a son texte propre et ce qu’il hérite.</p>""" + table("membre | propre | hérité", f"""1 | {subj("Leroux")} | {desc("<i>adjoints</i>")}
2 | {subj("Guyot")} | {desc("<i>adjoints</i>")}
4 | {subj("Péan de Saint Gilles")} | {desc("<i>adjoints</i>")}""", largeurs="22% 46% 32%")
  + """<p>Une règle fixe interprète les signes <code>{</code> et <code>}</code>. En 1807 : <b>55 groupes, 189 membres</b> ; 4 cas que la règle ne sait pas interpréter, listés dans un rapport pour être corrigés à la main.</p>
<h3>Limites de l’étape 6</h3><ul><li>le nom et la version des modèles OCR et NER ne sont pas encore enregistrés dans les fichiers livrés ;</li><li>143 lignes de 1807 n’ont pas de boîte estimée ;</li><li>un groupe à accolade reste <b>une</b> entrée pour l’étape 7.</li></ul>"""),
  "Exemple réel : syndicat des agents de change, 1807, page 8. L’accolade peut aussi ouvrir à gauche : « Fabricans d’instrumens de gomme élastique… { Bernard, … { Salmer, … ». L’OCR lit 27 groupes sur 38 correctement : les autres se corrigent à l’étape 3.",
  sorte="méthode et limites", etape="6", source="1807, p. 8")

# ================================================================ 7 align
d(3, "Relier deux éditions : est-ce la même entrée ?", fiche("Quelle entrée de 1808 correspond à celle-ci, s’il y en a une ?", "deux volumes structurés", "des paires une à une, avec un score")
  + table("ce qui change | exemple réel | conséquence", """le nom, mal lu ou imprimé autrement | <q>Nadermann</q> → <q>Naderman</q> ; <q>Vaudervalle</q> → <q>Vandervalie</q> | chercher le même nom ne suffit pas
le numéro, après la réforme de 1805 | <q>R. de la Loi, 180</q> → <q>rue de la Loi, 46</q> | on ne peut plus comparer les adresses entières
le nom de la rue | <q>rue de la Loi, 46</q> → <q>rue de Richelieu, 46</q> | même maison, autre adresse
la personne déménage | <q>Pagès, rue de l’Echiquier, 38</q> → <q>boulevard Montmartre, 14</q> | seul le nom reste
la rubrique est renommée ou scindée | <q>LUTHIERS</q> → <q>FACTEURS D’INSTRUMENS ET LUTHIERS</q> | comparer les titres est peu fiable
rien ne change, mais ce sont deux personnes | 26 entrées au 11, rue de Sorbonne en 1808 | l’adresse seule trompe""", largeurs="31% 43% 26%")
  + """<div class="idee"><b>Intuition.</b> Aucun indice ne suffit seul, mais ils se complètent. Un lecteur se demande : « si ce n’était <b>pas</b> la même personne, quelle chance aurais-je de voir cette ressemblance ? »</div>""",
  "20 709 × 19 712 : 408 millions de paires possibles entre 1807 et 1808, au plus 19 712 justes. Trois méthodes ont été développées et comparées : nw suit l’ordre des listes, splink pèse les indices, dedupe apprend à partir de paires étiquetées à la main. Ce sont trois solutions au même problème ; leurs résultats ne sont jamais mélangés.",
  sorte="intuition", etape="7", source="entrées réelles, an XII à 1808")

d(3, "Première méthode, nw : suivre l’ordre des deux listes",
  cols("1fr 1.05fr", """<div class="idee"><b>Intuition.</b> On parcourt les deux listes en parallèle, du début à la fin, sans jamais revenir en arrière. Si <q>Mounier</q> et <q>Péan</q> se correspondent, le <q>Pagès</q> placé entre eux des deux côtés est sans doute le même.</div>"""
  + table("1807 | 1808 | ressemblance", """Mounier, rue des Jeuneurs, 16 | Mounier, rue des Jeuneurs, 16 | 1,00
<b>Pagès, rue de l’Echiquier, 38</b> | <b>Pagès, boul. Montmartre, 14</b> | <b>0,742</b>
Péan de Saint-Gilles, pl. des Vosges, 6 | Péan-de-Saint-Gille, pl. des Vosges, 6 | 0,92""", largeurs="41% 41% 18%")
  + "<p>À 0,742, sous le seuil de 0,75, la paire est d’abord rejetée. Le contexte la sauve.</p>",
  """<h3>1. Alignement (Needleman-Wunsch)</h3><div class="eq">\\[H_{i,j}=\\max\\big(H_{i-1,j},\\,H_{i,j-1},\\,H_{i-1,j-1}+S_{ij}-0{,}75\\big)\\]</div>
<h3>2. Entre deux paires sûres, un modèle probabiliste (pair-HMM)</h3><p>Paire, suppression, ajout : trois états et leurs transitions. On somme sur <b>tous</b> les alignements possibles. Pour Pagès :</p><div class="eq">\\[P=\\frac{T_{MM}^2\\,\\lambda}{T_{MM}^2\\,\\lambda+T_{MX}T_{XY}T_{YM}}\\approx 0{,}73\\]</div><p>Seule, la ressemblance est plutôt défavorable (\\(\\lambda\\approx 0{,}1\\)) ; mais la position dans la liste est favorable à 28 contre 1.</p>
<h3>3. Inversions locales</h3><p>Deux entrées voisines ont pu échanger leur place. On relie au mieux les entrées restées seules, si leur ressemblance atteint 0,85.</p>"""),
  "« Un Pagès disparaît et un autre apparaît exactement au même rang » exige deux événements rares au même endroit : c’est ce que mesure le rapport de 28 contre 1. T : probabilités de transition (MM 0,774, MX 0,161, MY 0,065). λ : rapport de vraisemblance de la ressemblance. Calcul en 12 s. 96 % des liens sont dans le même ordre des deux côtés.",
  sorte="méthode : nw", etape="7", cle="Force : l’ordre des listes. Faiblesse : il faut d’abord apparier les rubriques par leurs titres.", source="docs/alignement_ordonne.md")

d(3, "Deuxième méthode, splink : peser les indices",
  cols("1fr 1fr", """<div class="idee"><b>Intuition.</b> Plus une ressemblance est rare, plus elle compte. Partager <q>rue Saint-Honoré</q> : banal. Partager la voie complète <b>et</b> le numéro : presque jamais par hasard.</div>
<h3>Modèle de Fellegi et Sunter</h3><p>On compare chaque champ (nom, adresse, rubrique). Chaque degré d’accord a un poids :</p><div class="eq">\\[w=\\log_2\\frac{m}{u}\\qquad\\begin{aligned}m&=P(\\text{accord}\\mid\\text{même entrée})\\\\u&=P(\\text{accord}\\mid\\text{entrées différentes})\\end{aligned}\\]</div>
<p>On part de \\(\\lambda\\), la probabilité qu’une paire prise au hasard soit juste, puis on additionne les poids :</p><div class="eq">\\[W=\\log_2\\frac{\\lambda}{1-\\lambda}+\\sum_k w_k,\\qquad P=\\frac{2^{W}}{1+2^{W}}\\]</div>""",
  table("poids (+1 double les chances) | an XII → XIII | XIII → 1807 | 1807 → 1808", """point de départ | −14,95 | −15,25 | −14,61
nom identique | +12,06 | +11,98 | +11,72
nom très proche (≥ 0,92) | +9,63 | +9,59 | +9,76
noms sans rapport | −7,97 | −7,97 | −7,97
voie complète et même numéro | +12,67 | +9,27 | +12,17
voie complète, autre numéro | +5,72 | +6,59 | +3,68
même numéro, autre voie | +2,80 | −0,79 | +1,91
rubrique liée, un mot d’activité commun | +8,63 | +8,74 | +9,32
autre rubrique | −3,05 | −2,86 | −3,70""", num=True, largeurs="43% 19% 19% 19%")
  + "<p><b>La réforme de 1805 se lit dans le modèle</b> : « voie complète et même numéro » concerne 39 % des vraies paires de l’an XII à l’an XIII, 71 % de 1807 à 1808, mais 1,4 % de l’an XIII à 1807.</p>"),
  "Les poids sont en bits : +1 double les chances, −1 les divise par deux. Point de départ de −14,6 : une paire au hasard a une chance sur 25 000 d’être juste. Un nom identique (+11,7) ne suffit donc pas seul. La ressemblance des noms est celle de Jaro-Winkler, entre 0 et 1. La pénalité « noms sans rapport » est fixée d’avance (part de 2⁻⁸), pas apprise : aucune des 393 vraies paires étiquetées n’est dans ce cas ; de −7 à −10, au plus 7 liens changent.",
  sorte="méthode : splink", etape="7", source="docs/alignement_probabiliste.md")

d(3, "La veuve Nadermann, poids par poids",
  "<h3>1807 → 1808 : la rue change de nom, tout le reste s’accorde. Probabilité 0,9993</h3>"
  + cascade([("point de départ", -14.61), ("nom identique", 11.72), ("nom rare", 2.06), ("rubrique liée,/« luthière » commun", 9.32), ("même numéro,/autre voie", 1.91)], h=250, label="Poids 1807 vers 1808")
  + "<h3>An XIII → 1807 : un n en moins, le numéro change, aucun métier écrit en l’an XIII. Probabilité 0,974</h3>"
  + cascade([("point de départ", -15.25), ("nom très proche", 9.59), ("rubrique liée,/sans activité", 4.31), ("voie complète,/autre numéro", 6.59)], h=250, haut=8, label="Poids an XIII vers 1807"),
  "Le modèle ignore que la rue de la Loi est devenue la rue de Richelieu ; le nom, la rubrique et le numéro suffisent. « Nom rare » : un nom peu fréquent dans les deux volumes pèse davantage qu’un nom courant. Survoler une barre donne sa valeur.",
  sorte="intuition par l’exemple", etape="7", cle="Chaque lien se lit comme une addition : on peut l’expliquer et le discuter.", source="sortie de soduco align splink")

d(3, "Trois difficultés, trois réponses",
  cols("1fr 1fr 1fr", """<h3>1. Le même indice compté deux fois</h3><p>Le modèle suppose que les indices sont indépendants. Or deux marchands de la même rubrique ont souvent le même métier : dans les paires fausses, les deux vont ensemble 18 à 27 fois plus que par hasard.</p><p><b>Réponse</b> : une seule comparaison pour rubrique et activité, une seule pour voie et numéro.</p>
<div class="idee">Girardin et Bernard, tous deux R. de Vaugirard, 1021 : <b>0,787</b>, reliés à tort ; après révision, <b>0,019</b>.</div>""",
  """<h3>2. Un poids impossible à estimer sans exemples</h3><p>L’algorithme EM estime les \\(m\\) sans exemples étiquetés, mais il lui faut trois indices indépendants. Son calcul en utilise un pour choisir les paires ; il n’en reste que deux, et il finit par prendre des voisins pour de vraies paires.</p><p><b>Réponse</b> : le poids du nom est appris sur les paires étiquetées des <b>autres</b> éditions ; il varie peu. Les autres poids et \\(\\lambda\\) sont estimés sur les deux éditions à relier.</p>
<div class="idee">Liens entre noms sans rapport, an XII → an XIII : <b>423 → 5</b>.</div>""",
  """<h3>3. Deux candidates aussi bonnes</h3><p>Le modèle juge chaque paire seule ; or une entrée n’a qu’une correspondante.</p><p><b>Réponse</b> : une probabilité qui tient compte des autres candidates, avec \\(c_i=\\frac{P_i}{1-P_i}\\) :</p><div class="eq">\\[\\frac{c_i}{1+\\sum_j c_j}\\]</div>
<div class="idee"><q>Vandervalie</q>, rue de Sorbonne, 11 a deux candidates à 0,9975 : <q>Vaudervalle</q> et <q>Vandael</q>. En tenant compte de l’autre, la première tombe à <b>0,49</b>. Lien gardé, signalé à relire.</div>"""),
  "Le bon lien Vandervalie / Vaudervalle est retenu parce que Vandael a déjà sa correspondante exacte. La formule ne voit pas cette contrainte plus lointaine et sous-estime donc le lien. Part des entrées ayant une correspondante, estimée sans étiquettes puis mesurée : 0,54 contre 0,59 (an XIII → 1807), 0,83 contre 0,86 (1807 → 1808). Pour Nadermann, la probabilité qui tient compte des autres candidates est de 0,889 de l’an XIII à 1807, à cause de l’entrée du même nom sous Musique.",
  sorte="méthode : splink", etape="7", source="docs/alignement_probabiliste.md, §§ 1 à 3 et 9")

d(3, "Les rubriques liées se découvrent par leurs entrées",
  cols("1fr 1fr", """<h3>Pourquoi ne pas comparer les titres</h3><p><q>LUTHIERS</q> et <q>FACTEURS D’INSTRUMENS ET LUTHIERS</q> partagent un mot. <q>ANCIENS CHIRURGIENS DU DÉPARTEMENT DE LA SEINE</q> et <q>DOCTEURS EN CHIRURGIE</q> n’en partagent presque pas ; pourtant, on y retrouve les mêmes gens.</p>
<div class="idee"><b>Intuition.</b> Deux listes se correspondent quand <b>les mêmes personnes</b> s’y retrouvent, quel que soit l’intitulé.</div>
<h3>Trois temps</h3><ol><li>Première passe : on relie avec les titres tels quels.</li><li>Deux rubriques sont dites <b>liées</b> à deux conditions : au moins 3 liens les rejoignent, et ils font au moins 20 % des liens de celle qui en a le moins. On relie à nouveau.</li><li>Rattrapage : on relie deux entrées de même nom, si ce nom est rare et n’apparaît qu’une fois de chaque côté.</li></ol>""",
  table("| an XII → XIII | XIII → 1807 | 1807 → 1808", """liens, 1<sup>re</sup> passe | 11 323 | 9 940 | 16 558
rubriques liées | 214 | 213 | 249
dont titres différents | 60 | 80 | 38
liens ajoutés au rattrapage | 215 | 244 | 212
<b>liens livrés</b> | <b>11 931</b> | <b>11 556</b> | <b>16 810</b>""", num=True, largeurs="40% 20% 20% 20%")
  + """<p>De la première passe au résultat, rattrapage compris, le gain est le plus fort quand intitulés et numérotation changent ensemble (an XIII → 1807 : <b>+1 616 liens</b>).</p><p><b>Rattrapé :</b> <q>Soubeiran</q>, agent de change, passé de la rue Saint-Lazare, 50 à la rue du Mont-Tabor, 2 : les poids ne donnent que 0,36, mais personne d’autre ne porte ce nom dans la rubrique.</p>
<p><b>Règle « 3 liens, 20 % »</b> : fixée d’avance, puis testée ; de 2 à 5 liens, au plus 67 liens changent.</p>"""),
  "Même principe pour proposer des candidates aux entrées non appariées : on cherche dans les rubriques liées par leurs entrées, jamais dans celles dont seuls les titres se ressemblent. « Liées » ne veut pas dire « équivalentes » : agens de change et architectes partagent 11 liens, sans doute des personnes inscrites aux deux listes, ou des homonymes. Les essais avec d’autres seuils sont en annexe.",
  sorte="méthode : splink", etape="7", source="docs/alignement_probabiliste.md, § 9")

EV = [("an XIII → 1807, humain (59)", [("nw", .614, .948), ("splink", .921, 1.0)]), ("an XIII → 1807, assisté (177)", [("nw", .576, .974), ("splink", .842, .980)]),
      ("1807 → 1808, humain (60)", [("nw", .903, .970), ("dedupe", .733, .986), ("splink", .963, 1.0)]), ("1807 → 1808, assisté (197)", [("nw", .873, .989), ("dedupe", .826, .989), ("splink", .950, .994)]),
      ("an XII → an XIII, machine (113)*", [("nw", .885, .975), ("splink", .897, .992)])]
CM = {"nw": BLEU, "dedupe": ORANGE, "splink": ENCRE}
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

d(3, "Évaluation : splink retrouve plus d’entrées, sans se tromper davantage", _eval()
  + cols("1fr 1fr", "<p>« Humain » : étiqueté par un humain, sans réponse suggérée. « Assisté » : étiqueté par un humain, la réponse majoritaire des méthodes lui étant proposée. Entre parenthèses, le nombre d’entrées. <b>*</b> Étiqueté par un modèle de langue, <b>en attente de validation humaine</b>.</p>",
         "<p>Une précision de 1,000 n’est pas une certitude : avec si peu de liens étiquetés, la vraie valeur peut descendre jusqu’à <b>0,80</b> (intervalle à 95 %).</p>"),
  "L’écart est maximal quand la numérotation change (an XIII → 1807), minime quand elle ne change pas (an XII → an XIII : +0,017 en précision ; pour le rappel, l’écart n’est pas significatif). La réponse proposée de l’échantillon « assisté » peut avoir influencé l’annotateur. Les étiquettes de la paire évaluée ne servent jamais à apprendre ses poids. Les tableaux complets sont en annexe.",
  sorte="mesures", etape="7", cle="splink est la méthode retenue ; nw, rapide et sans étiquettes, sert de point de comparaison.", source="soduco audit entries, reports/alignment/")

d(3, "Contrôle sans étiquettes : comparer deux chemins vers la même entrée",
  cols("1fr 1fr", """<div class="idee"><b>Intuition.</b> Pour vérifier une traduction, on la fait passer par une autre langue. Ici, on va de l’an XII à 1807 directement, puis en passant par l’an XIII : arrive-t-on à la même entrée ?</div>"""
  + table("| entrées suivies par les deux chemins | même arrivée", """an XII → an XIII → 1807 | 6 550 | <b>98,9 %</b>
an XIII → 1807 → 1808 | 8 939 | <b>99,3 %</b>""", num=True, largeurs="46% 32% 22%")
  + "<p>Une contradiction prouve qu’un des trois liens ne suit pas la même entrée. Une confirmation ne prouve pas que le lien est juste : la même erreur peut suivre les deux chemins.</p>",
  "<h3>Ce que montre une chaîne complète</h3>" + table("édition | Nadermann | lien vers la suivante", """an XII | R. de la Loi, 180 | 1,000
an XIII | R. de la Loi, 180 | 0,974
1807 | rue de la Loi, 46 | 0,9993
1808 | rue de Richelieu, 46 | """, largeurs="20% 45% 35%")
  + "<p>Trois liens, et une hypothèse : le 180 de l’ancienne numérotation serait le 46 de la nouvelle (à moins d’un déménagement). Beaucoup de chaînes semblables, prises ensemble, donneraient une table de correspondance.</p><p class=\"petit\">Cas voisin : Toucheboeuf, hôtel des Lillois, 293, puis 295, puis 63, rue de la Loi, puis 63, rue de Richelieu.</p>"),
  "73 contradictions sur 6 550 et 67 sur 8 939. Beaucoup ne sont pas des erreurs sur la personne : elle est inscrite dans deux rubriques, et chaque chemin choisit l’une ou l’autre. Le lien an XII → an XIII est à 1,0000 après arrondi. L’usage des chaînes comme répertoire est une piste, pas une étape de la chaîne.",
  sorte="mesures", etape="7", source="soduco audit chain")

# ================================================================ 8 join
d(3, "Joindre : un tableau pour lire deux éditions ensemble", fiche("Comment lire les deux éditions côte à côte ?", "les liens, les deux volumes, les décisions humaines", "un tableau : une ligne par paire ou par entrée seule")
  + table("statut | 1807 | 1808 | certitude | motif de relecture", """apparié | <q>Naderman (V.e), <i>luthière</i>, rue de la Loi, 46.</q> | <q>Naderman, (Ve.) <i>luthière</i>, rue de Richelieu, 46.</q> | automatique, faible incertitude |
apparié | <q>Vaudervalle, rue Sorbonne, 11.</q> | <q>Vandervalie, rue de Sorbonne, 11.</q> | automatique, à relire | candidates concurrentes""", largeurs="10% 27% 29% 18% 16%")
  + cols("1fr 1fr", """<div class="idee"><b>Intuition.</b> Les entrées sans correspondante sont aussi un résultat : arrivées et départs. Il faut les garder dans le tableau.</div><p>D’où quatre statuts : <b>apparié</b>, <b>gauche seulement</b>, <b>droite seulement</b>, et <b>candidate</b> (proche, non retenue), dans l’ordre de l’annuaire.</p>""",
  """<h3>L’incertitude guide la relecture</h3><p>Chaque lien a un niveau d’incertitude (faible, moyenne, forte) et, s’il y a lieu, un motif de relecture. Ce niveau sert à trier : ce n’est pas une probabilité, et il ne change aucun lien.</p><p>Les décisions du relecteur vont dans un fichier versionné, appliqué à chaque jointure : <b>la décision humaine l’emporte</b>.</p>"""),
  "Attention à la lecture de « gauche seulement » : l’entrée a pu disparaître, ou le lien a pu être manqué. Avec un rappel de 0,95, sur 1807 → 1808, une partie des départs apparents sont des liens manqués. Les scores des différentes méthodes ne se comparent pas : la colonne type_score le rappelle.",
  sorte="intuition et méthode", etape="8", cle="Attention : « gauche seulement » peut être une vraie disparition ou un lien manqué.", source="docs/donnees.md")

# ================================================================ 9 locate
d(4, "Situer : une adresse ancienne n’est pas un point", fiche("Où se trouve <q>rue de la Loi, 46</q> dans le Paris de 1807 ?", "chaque adresse lue, l’année", "un point, son étendue et sa probabilité, ou la raison pour laquelle il n’y en a pas")
  + table("adresse lue en 1807 | ce que l’on comprend | réponse", """<q>rue de la Loi, 46.</q> | nom révolutionnaire de la rue de Richelieu | <b>placée</b>, 54 m d’étendue, probabilité 0,995
<q>rue Hyacinthe, 4</q> | trois rues portent ce nom | <b>ambiguë</b> : pas de point
<q>rue des Alpes, 25</q> | voie absente du plan et des noms anciens connus | <b>inconnue</b>
<q>à Naples</q> | hors de Paris | <b>hors zone</b>
<q>rue...</q> | adresse laissée en blanc à l’impression | <b>pas d’adresse</b>""", largeurs="25% 42% 33%")
  + """<div class="idee"><b>Intuition.</b> On étale des calques transparents sur le plan : l’un éclaire les rues dont le nom ressemble, l’autre les maisons qui portent ce numéro, un autre les abords du repère cité. Là où tous les calques sont clairs, l’adresse est probable. Si deux endroits éloignés sont aussi clairs l’un que l’autre, on ne choisit pas.</div>""",
  "Le géocodeur est un projet voisin, latynnalocate, encore un prototype ; soduco l’appelle et traduit ses réponses. Étape facultative. L’année est toujours donnée par l’utilisateur, jamais déduite du nom du volume.",
  sorte="intuition", etape="9", source="1807, volume.locations.geojson")

d(4, "Méthode : superposer des probabilités sur une grille",
  cols("1.1fr 1fr", """<h3>Modèle</h3><p>Paris est découpé en cellules \\(x\\) de 10 m. Pour un texte lu :</p>
<div class="eq">\\[p(x\\mid\\text{texte})\\propto\\Big[\\sum_{c}P(c\\mid\\text{nom})\\,s_c(x)\\,n_c(x)+P(\\varnothing)\\,u(x)\\Big]\\prod_{r}\\ell_r(x)\\;z(x)\\]</div>
<ul><li>\\(P(c\\mid\\text{nom})\\) : la voie \\(c\\) est-elle celle que cite le texte ?</li><li>\\(s_c\\), \\(n_c\\) : la cellule est-elle le long de cette voie, près de ce numéro ?</li><li>\\(P(\\varnothing)\\,u\\) : cas où la bonne voie manque dans nos sources ;</li><li>\\(\\ell_r\\) : la cellule est-elle près des repères cités (<q>au coin de celle Feydeau</q>) ?</li><li>\\(z\\) : est-elle dans la division, si celle-ci est écrite (<q>— Butte des Moulins</q>) ?</li></ul>""",
  """<h3>Décider, ou s’abstenir</h3><p>Une adresse n’est placée que si la probabilité se concentre en un seul lieu. L’étendue indique la précision : maison, abords, voie, zone.</p>
<h3>La division, un indice précieux</h3><p>Avant 1805, on numérote par division, non par rue : un même numéro peut revenir plusieurs fois dans une longue rue. Sur 3 375 textes antérieurs à 1805, utiliser la division fait passer les réponses justes de <b>87 à 97 %</b>.</p>
<h3>Points communs avec l’étape 7</h3><p>On combine des indices supposés indépendants, et l’on signale les cas où deux réponses se valent.</p>"""),
  "La même veuve Nadermann figure en l’an XIII sous Musique au « R. d’Argenteuil, 180, et R. de la Loi, 1262 ». Prévoir le cas où la bonne voie manque évite de forcer une réponse. Il ne suffit pas toujours : voir la diapo suivante.",
  sorte="méthode", etape="9", source="projet voisin latynnalocate")

d(4, "1807 : neuf adresses sur dix trouvent leur place",
  cols("690px 1fr", img("carte1807.png", 690, "Carte des adresses de 1807 placées") + '<p class="petit">Un point par lieu, plus gros s’il porte plusieurs adresses. Cercle rouge : la veuve Nadermann. Aucun fond de carte : les adresses dessinent les rues.</p>',
  barres([("placées", 18040, VERT, "18 040 (89,5 %)"), ("ambiguës", 1340, CLAIR, "1 340"), ("inconnues", 671, CLAIR, "671"), ("hors zone", 70, CLAIR, "70"), ("sans adresse", 35, CLAIR, "35")], w=500, gauche=115, droite=150, h=33, label="Réponses du géocodeur")
  + "<p>20 156 adresses lues. Étendue médiane : <b>22 m</b>. Environ une minute de calcul.</p>"
  + """<h3>Ce que cela ne prouve pas</h3><ul><li>Comparée à une autre expérience, la réponse est éloignée dans 43 cas sur 16 011. Mais les deux utilisent le même cadastre : c’est de la <b>cohérence</b>, pas de l’exactitude.</li><li>Quand la bonne voie est retirée des sources, <b>13 %</b> des adresses sont placées dans une autre rue, sans avertissement.</li></ul>"""),
  "15 099 placées à la maison, 1 754 aux abords, 1 030 sur la voie, 157 dans une zone. 984 noms de rue anciens connus. Une évaluation sur des adresses placées à la main par un historien reste à faire.",
  sorte="mesures", etape="9", cle="On reconnaît le plan de la ville ; l’exactitude de chaque adresse reste à contrôler.", source="soduco locate, 1807")

# ================================================================ Conclusion
d(5, "À retenir",
  cols("1fr 1fr", """<ol><li><b>De la page à la personne.</b> 78 778 entrées de quatre éditions, découpées et reliées ; en 1807, 89,5 % des adresses sont placées sur le plan.</li><li><b>Chaque information garde son origine</b> : adresse → entrée → ligne → place sur le scan.</li><li><b>Peu d’étiquettes, bien choisies.</b> 5,5 % des lignes classées par un humain ; poids du nom appris sur les autres éditions ; tout le reste de l’alignement estimé sans étiquettes.</li></ol>""",
  """<ol start="4"><li><b>Des modèles simples quand on veut comprendre.</b> On peut expliquer chaque décision du CRF et de l’alignement ; les gros modèles servent à lire et à découper.</li><li><b>Les doutes sont livrés avec les données</b> : lignes douteuses, candidates concurrentes, adresses ambiguës.</li><li><b>Une correction n’est faite qu’une fois</b>, puis réappliquée.</li></ol>""")
  + "<h3>D’où viennent les erreurs</h3>" + table("étape | mesure | ordre de grandeur", """0 · lecture | lignes avec au moins une erreur | ≈ 7 % (relecture provisoire), 2,5 % si l’on corrige toutes les lignes douteuses
2 · classes | lignes mal classées | ≈ 1 % (relecture provisoire)
5 · découpage | entrées à corriger | 2,1 %
7 · liens 1807 → 1808 | vraies paires manquées, liens faux | ≈ 4 à 5 % manquées, moins de 1 % de faux""", largeurs="24% 34% 42%"),
  "Ces taux ne se multiplient pas : une lettre fausse dans un nom n’empêche presque jamais le lien. Mais une erreur de lecture sur un numéro se retrouve telle quelle dans le géocodage. 2,5 % suppose que toutes les lignes signalées comme douteuses soient relues, ce qui n’est pas encore fait.",
  cle="Le point le plus fragile est la lecture des noms et des numéros, plus que le découpage.")

d(5, "Pour et contre",
  cols("1fr 1fr", """<h3>Points forts</h3><ul><li><b>Traçable</b> : tout remonte au scan, avec les versions des fichiers lus.</li><li><b>Facile à relancer</b> : quand un modèle change, les corrections sont gardées, ou signalées si elles ne s’appliquent plus.</li><li><b>Évaluée étape par étape</b>, avec intervalles de confiance et contrôles sans étiquettes.</li><li><b>Explicable</b> : un lien est une somme de poids lisible.</li><li><b>Peu de réglages propres à un volume</b> : aucune liste de mots, aucune règle écrite pour une rubrique.</li><li><b>Légère après l’OCR</b> : CRF, alignement et géocodage tournent sur un ordinateur ordinaire.</li></ul>""",
  """<h3>Points faibles</h3><ul><li><b>Longue</b> : dix étapes, et une erreur se transmet aux suivantes.</li><li><b>À sens unique</b> : l’alignement voit que <q>Vandervalie</q> et <q>Vaudervalle</q> sont la même personne, mais cela ne sert pas à corriger la lecture.</li><li><b>Exige du travail humain</b> : de l’ordre de 1 000 à 1 500 lignes corrigées par volume.</li><li><b>Dépend d’un GPU</b> pour lire et pour réentraîner le découpage.</li><li><b>Dépend de deux projets voisins</b> (OCR, géocodeur), dont un prototype.</li><li><b>Testée sur une seule famille d’annuaires</b>, sur cinq ans.</li></ul>"""),
  "L’alternative « un grand modèle de bout en bout » serait plus courte et peut-être meilleure sur les cas rares ; mais on ne pourrait plus évaluer chaque étape ni réappliquer les corrections. Aucune comparaison de ce type n’a été faite ici : c’est un choix, pas un résultat.")

d(5, "Limites à garder en tête en utilisant les données",
  table("limite | ce qu’il faut en déduire", """<b>Une entrée n’est pas une personne.</b> La veuve Nadermann a deux entrées par édition. | Compter des entrées surestime le nombre de personnes ; regrouper avant de compter.
<b>Échantillons d’évaluation petits</b> : 59 et 60 entrées étiquetées à la main pour l’alignement. | Des écarts d’un ou deux points entre méthodes ne sont pas significatifs.
<b>Étiquettes provisoires</b> : relecture de l’OCR, des classes, et paires an XII → an XIII, faites par un modèle de langue. | Ne pas les citer comme une référence avant validation humaine.
<b>Une entrée sans lien n’a pas forcément disparu.</b> | Pour compter les départs, tenir compte des liens manqués (voir le rappel).
<b>Nom et adresse ne sont pas tout à fait indépendants</b> dans le modèle. | Les probabilités servent à classer les liens ; ne pas les lire comme des taux de réussite exacts.
<b>Pages institutionnelles et classes rares</b> moins bien traitées (0,74 à 0,95 de lignes justes). | Relire ces plages avant de s’en servir.
<b>Géocodage non comparé à des adresses vérifiées.</b> | Utilisable pour une carte d’ensemble ; à vérifier pour une maison précise.""", largeurs="55% 45%"),
  "La dépendance nom-adresse : au sein d’une édition, deux entrées de même nom ont la même adresse 140 à 198 fois plus souvent que par hasard ; dans plus de 90 % des cas, c’est la même personne sous deux rubriques.")

d(5, "Et ensuite ?",
  cols("1fr 1fr 1fr", """<h3>Consolider</h3><ul><li><b>Valider les étiquettes provisoires</b> : 240 lignes, 128 classes, 148 entrées.</li><li><b>Corriger le jeu d’entraînement du découpage</b> (<q>(veuve)</q>, <q>aîné</q>, <q>de</q>), puis réentraîner.</li><li><b>Enregistrer le nom des modèles</b> dans les fichiers livrés.</li></ul>""",
  """<h3>Étendre</h3><ul><li><b>Traiter les huit volumes en attente</b> : ans VI à X, 1809, 1816, 1824. On saura alors si la méthode se généralise.</li><li><b>Regrouper les entrées par personne</b> au sein d’une édition, avant de relier les éditions.</li><li><b>Suivre sur plus de deux éditions</b> à la fois, au lieu de paire à paire.</li></ul>""",
  """<h3>Réutiliser les résultats</h3><ul><li><b>Répertoire daté des voies</b>, tiré des annuaires : abréviations (<q>R. N. St. Merry</q>) et rues renommées (Loi → Richelieu). Utile à l’alignement comme au géocodage.</li><li><b>Correspondance ancien → nouveau numéro</b> tirée des personnes reliées.</li><li><b>Corriger la lecture grâce aux liens</b> : proposer une correction quand deux entrées reliées diffèrent d’une lettre.</li></ul>"""),
  "La colonne de gauche est à faire d’abord : elle conditionne la confiance dans les chiffres de cette présentation. La colonne de droite réunit des propositions ; rien n’est commencé, sauf l’expérience de correspondance des numérotations dans le projet voisin.", sorte="proposé",
  cle="Priorité : valider ce que la machine a étiqueté, puis traiter les autres volumes.")

# ================================================================ Bibliographie
def biblio(titre, lignes, notes, cle=""):
    d(6, titre, table("étape | référence | apport (utilisé : dans le code ; fonde : idée reprise)", lignes, largeurs="13% 52% 35%"), notes, sorte="bibliographie", cle=cle)

biblio("Bibliographie essentielle : lire et structurer", """<b>0 · ocr</b> | Datalab. <i>Chandra OCR 2</i>, modèle et code, huggingface.co/datalab-to/chandra-ocr-2 | le modèle de départ <b>(utilisé)</b>
 | Hu E. J. et al. (2022). LoRA: Low-Rank Adaptation of Large Language Models. <i>ICLR</i>. arXiv 2106.09685 | le réentraînement avec peu de pages <b>(utilisé)</b>
 | Kwon W. et al. (2023). Efficient Memory Management for Large Language Model Serving with PagedAttention. <i>SOSP</i> | vLLM, le logiciel qui fait tourner le modèle <b>(utilisé)</b>
<b>1 · extract</b> | Unicode Standard Annex 15, <i>Unicode Normalization Forms</i> | la forme NFC, sur laquelle repose la clé d’une ligne <b>(utilisé)</b>
 | NIST FIPS 180-4, <i>Secure Hash Standard</i> | sha1, ici simple empreinte, sans rôle de sécurité <b>(utilisé)</b>
<b>2 · label</b> | Lafferty J., McCallum A., Pereira F. (2001). Conditional Random Fields. <i>ICML</i>, 282-289 | le modèle qui classe les lignes <b>(utilisé)</b>
 | Settles B., Craven M. (2008). An Analysis of Active Learning Strategies for Sequence Labeling Tasks. <i>EMNLP</i>, 1070-1079 | choisir la ligne la plus incertaine <b>(fonde)</b>
 | Okazaki N. (2007). <i>CRFsuite</i>, chokkan.org/software/crfsuite | l’implémentation <b>(utilisé)</b>
<b>3 · tabulate</b> | Chow C. K. (1970). On Optimum Recognition Error and Reject Tradeoff. <i>IEEE Trans. Inf. Theory</i> 16(1), 41-46 | le seuil de doute, compromis entre relire et laisser passer <b>(fonde)</b>
 | Clopper C. J., Pearson E. S. (1934). The Use of Confidence or Fiducial Limits. <i>Biometrika</i> 26(4), 404-413 | les intervalles des petites tranches relues <b>(utilisé)</b>""",
  "« Utilisé » : logiciel, standard ou formule présents dans le code. « Fonde » : le principe suivi vient de là, sans reprendre le texte à la lettre.")

biblio("Bibliographie essentielle : entrées, découpage, livrable", """<b>4 · assemble</b> | Ramshaw L., Marcus M. (1995). Text Chunking using Transformation-Based Learning. <i>Workshop on Very Large Corpora</i> | les étiquettes début / suite (B-, I-) qui servent à assembler les lignes <b>(fonde)</b>
 | RFC 9562 (2024). <i>Universally Unique IDentifiers</i> | uuid5 : un identifiant recalculable <b>(utilisé)</b>
<b>5 · tag</b> | Zaratiana U. et al. (2024). GLiNER: Generalist Model for Named Entity Recognition. <i>NAACL</i>, 5364-5376. Version à deux encodeurs : arXiv 2602.18487 | le modèle de découpage <b>(utilisé)</b>
 | Abadie N., Carlinet E., Chazalon J., Duménieu B. (2022). A Benchmark of Named Entity Recognition Approaches in Historical Documents: Application to 19th Century French Directories. <i>DAS</i>, 445-460 | la tâche, sur les mêmes imprimés, et l’effet du bruit de l’OCR <b>(fonde)</b>
 | Tual S. et al. (2023). A Benchmark of Nested NER Approaches in Historical Structured Documents. <i>ICDAR</i>, 115-131 | les entités emboîtées, suite possible du découpage <b>(fonde)</b>
<b>6 · export</b> | <i>JSON Schema</i>, version 2020-12, json-schema.org | la description formelle des fichiers livrés, vérifiée par les tests <b>(utilisé)</b>
 | Thompson H. S., McKelvie D. (1997). Hyperlink Semantics for Standoff Markup of Read-Only Documents. <i>SGML Europe</i> | annoter par renvois, sans modifier le texte source <b>(fonde)</b>""",
  "Abadie et al. 2022 et Tual et al. 2023 portent sur des annuaires parisiens du XIXe siècle : ce sont les précédents les plus proches de l’étape 5.")

biblio("Bibliographie essentielle : relier", """<b>7 · nw</b> | Needleman S. B., Wunsch C. D. (1970). A General Method Applicable to the Search for Similarities… <i>J. Mol. Biol.</i> 48(3), 443-453 | aligner deux suites sans revenir en arrière <b>(utilisé)</b>
 | Durbin R. et al. (1998). <i>Biological Sequence Analysis</i>, ch. 4. Cambridge University Press | le pair-HMM et ses récurrences <b>(utilisé)</b>
 | Miyazawa S. (1995). A Reliable Sequence Alignment Method Based on Probabilities of Residue Correspondences. <i>Protein Eng.</i> 8(10), 999-1009 | retenir les paires de probabilité supérieure à 1/2 <b>(utilisé)</b>
<b>7 · splink</b> | Fellegi I. P., Sunter A. B. (1969). A Theory for Record Linkage. <i>JASA</i> 64(328), 1183-1210 | les poids log(m/u) <b>(utilisé)</b>
 | Linacre R. et al. (2022). Splink: Free Software for Probabilistic Record Linkage at Scale. <i>Int. J. Population Data Science</i> 7(3) | l’implémentation, l’estimation par EM <b>(utilisé)</b>
 | Allman E. S., Matias C., Rhodes J. A. (2009). Identifiability of Parameters in Latent Structure Models. <i>Ann. Statist.</i> 37(6A), 3099-3132 | pourquoi le poids du nom ne s’estime pas seul <b>(fonde)</b>
<b>7 · dedupe</b> | Bilenko M., Mooney R. J. (2003). Adaptive Duplicate Detection Using Learnable String Similarity Measures. <i>KDD</i> | apprendre la ressemblance à partir de paires étiquetées <b>(fonde)</b>
 | Gregg F., Eder D. (2022). <i>Dedupe</i>, github.com/dedupeio/dedupe | l’implémentation <b>(utilisé)</b>
<b>8 · join</b> | Aucune référence propre : mise en forme des résultats de l’étape 7 | """,
  "Winkler (1990) est la source de la ressemblance Jaro-Winkler utilisée pour les noms ; Dempster, Laird et Rubin (1977) celle de l’algorithme EM. Crouse (2016) : l’affectation optimale de scipy, pour la dernière passe de nw.")

biblio("Bibliographie essentielle : situer et évaluer", """<b>9 · locate</b> | Cura R., Dumenieu B., Abadie N., Costes B., Perret J., Gribaudi M. (2018). Historical Collaborative Geocoding. <i>ISPRS Int. J. Geo-Information</i> 7(7), 262 | géocoder avec des sources datées et leur imprécision <b>(fonde)</b>
 | Guo Q., Liu Y., Wieczorek J. (2008). Georeferencing Locality Descriptions and Computing Associated Uncertainty Using a Probabilistic Approach. <i>IJGIS</i> 22(10), 1067-1090 | une description de lieu comme champ de probabilité <b>(fonde)</b>
 | RFC 7946 (2016). <i>The GeoJSON Format</i> | le format livré <b>(utilisé)</b>
<b>évaluation</b> | Efron B. (1979). Bootstrap Methods: Another Look at the Jackknife. <i>Ann. Statist.</i> 7(1), 1-26 | les intervalles de confiance, par tirage de pages ou d’entrées <b>(utilisé)</b>
 | Kish L. (1965). <i>Survey Sampling</i>. Wiley | l’effectif efficace d’un échantillon à poids inégaux <b>(utilisé)</b>
 | Winkler W. E. (1990). String Comparator Metrics and Enhanced Decision Rules in the Fellegi-Sunter Model. <i>Proc. Survey Research Methods, ASA</i> | la ressemblance des noms, de 0 à 1 <b>(utilisé, étape 7)</b>""",
  "Le modèle du géocodeur et ses propres références sont détaillés dans la présentation du projet voisin latynnalocate.")

# ================================================================ Compléments
H78 = [2563, 2219, 3750, 647, 905, 605, 785, 368, 331, 1230, 399, 673, 628, 931, 522, 126, 449, 2164, 882, 897, 1588, 4542, 294, 108, 134, 390, 650, 90, 162, 378, 8]
def _hist():
    o = ""
    for i, n in enumerate(H78):
        v = i - 6
        hh = n / 4600 * 215
        o += f'<rect x="{50 + i * 36 + 1}" y="{235 - hh:.1f}" width="34" height="{max(hh, 1):.1f}" rx="2" fill="{ENCRE if v >= 0 else CLAIR}"><title>poids de {str(v).replace('-', '−')} à {str(v + 1).replace('-', '−')} : {n} paires</title></rect>'
        if v % 3 == 0:
            o += texte(50 + i * 36, 256, str(v).replace("-", "−"), 15, "middle", coul=GRIS)
    o += texte(50 + 21 * 36, 278, "poids total de la paire (0 : une chance sur deux)", 15, "middle", coul=GRIS)
    return svg(1190, 284, o, "Répartition des poids, 1807 et 1808")

d(6, "A1 · Peu de paires sont vraiment incertaines (1807 → 1808)", _hist()
  + cols("1fr 1fr", "<p>Paires comparées dont le poids dépasse −6. En foncé, au-dessus de la probabilité 1/2. Une paire de poids +10 a 1 024 chances contre 1 d’être juste, selon le modèle.</p>",
         "<p>408 millions de paires possibles, environ 8,4 millions comparées (2,1 %) : on ne compare que celles qui partagent au moins un indice. Les 394 vraies paires étiquetées passent toutes ce filtre.</p>")
  + "<p>Sur 16 598 liens directs (hors rattrapage), <b>14 066</b> ont une probabilité d’au moins 0,99.</p>",
  "Histogramme tiré du modèle réestimé le 21 décembre 2026, identique aux fichiers livrés. Il compte des paires, pas des entrées : une même entrée peut avoir plusieurs candidates.", sorte="mesures")

d(6, "A2 · Tous les poids de splink",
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
  "Poids estimés le 21 décembre 2026. « Liée » : rubriques liées par leurs entrées. Entre an XIII et 1807, « un mot commun » pèse plus (4,26) que « même numéro » (−0,79) : la renumérotation a rendu le numéro inutile.", sorte="mesures")

d(6, "A3 · Alignement : tous les résultats",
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
  "Exactitude par entrée : part des entrées de gauche dont la réponse (la bonne correspondante, ou aucune) est juste. Estimations pondérées par le plan de sondage. Liens livrés : nw 11 931, 7 973 et 15 661 ; splink 11 931, 11 556 et 16 810.", sorte="mesures")

d(6, "A4 · Et si l’on changeait la règle « 3 liens, 20 % » ?",
  cols("1.25fr 1fr", table("règle pour lier deux rubriques | XII → XIII | XIII → 1807 | 1807 → 1808", """aucune rubrique liée | 11 594 | 10 001 | 16 743
1 lien, sans part minimale | 11 764 | 11 340 | 16 660
1 lien, 20 % | 11 949 | 11 618 | 16 830
2 liens, 20 % | 11 934 | 11 599 | 16 824
<b>3 liens, 20 % (retenue)</b> | <b>11 931</b> | <b>11 556</b> | <b>16 810</b>
5 liens, 20 % | 11 903 | 11 525 | 16 804
10 liens, 20 % | 11 899 | 11 402 | 16 791
3 liens, 5 % | 11 899 | 11 558 | 16 810
3 liens, 50 % | 11 918 | 11 531 | 16 806""", num=True, largeurs="43% 19% 19% 19%"),
  """<h3>Lecture</h3><ul><li>Lier les rubriques compte surtout quand tout change à la fois (an XIII → 1807 : +1 555 liens).</li><li>Il faut les deux conditions : sans elles, un homonyme isolé suffit à lier deux rubriques, et l’on perd 514 des liens retenus.</li><li>Autour de la valeur choisie, presque rien ne bouge ; les étiquettes ne départagent pas ces variantes.</li></ul><h3>Limite</h3><p>Une rubrique de moins de trois entrées appariées n’est jamais liée, même quand le lien est évident : <q>Tribunal de commerce</q> et <q>Officiers gardes du commerce</q>, 2 liens.</p>"""),
  "Plus de liens ne veut pas dire mieux : la règle « 1 lien, 20 % » en donne davantage, mais rien ne permet de dire que ces liens supplémentaires sont justes.", sorte="mesures", source="docs/alignement_probabiliste.md, § 9")

d(6, "A5 · Les étiquettes disponibles, et ce qu’elles valent",
  table("jeu | taille | fait par | sert à", """classes de lignes, en session | 4 899 lignes | humain | entraîner le CRF, plage par plage
corrections de lignes | 5 273 lignes | humain | corriger ; servir de référence (optimiste) pour évaluer le CRF
découpage, évaluation | 600 entrées (159 pour régler, 441 pour tester) | humain | évaluer seulement, jamais entraîner
découpage, entraînement | 15 002 entrées | modèle, corrigé en partie | entraîner GLiNER
liens an XIII → 1807 et 1807 → 1808 | 59 et 60 entrées | humain | évaluer ; poids du nom des autres paires
liens, mêmes paires | 177 et 197 entrées | humain, réponse proposée | idem
<b>liens an XII → an XIII</b> | 148 entrées, dont 113 tirées au sort par type de cas | <b>modèle de langue</b> | évaluer seulement, <b>à valider</b>
<b>lecture de l’OCR, à l’aveugle</b> | 240 lignes | <b>modèle de langue</b> | seuil de doute, <b>à valider</b>
<b>classes, à l’aveugle</b> | 128 lignes | <b>modèle de langue</b> | contrôle, <b>à valider</b>""", largeurs="30% 24% 20% 26%")
  + "<p><b>Trois règles :</b> ne jamais régler un paramètre sur le test ; ne jamais apprendre sur la paire évaluée ; ne jamais présenter comme une référence humaine ce qu’une machine a étiqueté.</p>",
  "Les fichiers « machine » portent ce mot dans leur nom (*.machine-entrees.csv, ocr.machine.csv, classes.machine.csv) pour ne pas être confondus avec les étiquettes humaines.", sorte="annotations", source="data/")

d(6, "A6 · Cas d’école",
  table("cas | éditions | ce que fait la chaîne", """<b>Lettre mal lue</b> : <q>Nausouty, <i>général</i></q> → <q>Nansouty (général)</q>, rue de Verneuil, 43 | 1807 → 1808 | relié, 0,9999 : le reste de l’entrée compense une lettre
<b>Rue renommée</b> : <q>Dubasta</q>, rue de la Loi, 28 → rue de Richelieu, 28 | 1807 → 1808 | relié, 0,957, sans savoir que c’est la même rue
<b>Nom déformé et numéro changé</b> : <q>Neynens (taill.)</q>, R. de la Loi, 297 → <q>Nenainsse, <i>taill.</i></q>, rue de la Loi, 84 | an XIII → 1807 | relié à 0,763 : rubrique, métier et rue portent le lien ; plausible, à relire
<b>Succession</b> : <q>Maugin (Café de l’Opéra)</q> → <q>Spronck (café de l’Opéra)</q> | an XII → an XIII | relié à 0,649 : même café, même adresse, autre tenancier. Juste ou faux ? Cela dépend de la question
<b>Voisins</b> : Girardin et Bernard, R. de Vaugirard, 1021 | an XII → an XIII | non relié (0,019) depuis la révision du modèle
<b>Déménagé</b> : <q>Soubeiran</q>, agent de change | 1807 → 1808 | relié par le rattrapage : seul de ce nom dans sa rubrique
<b>Double inscription</b> : <q>Nadermann</q>, luthiers et musique | toutes | un lien par rubrique ; la personne n’est pas reconstituée""", largeurs="47% 16% 37%"),
  "En l’an XII, Spronck tient déjà un café au 1223 de la même rue ; en l’an XIII, il a aussi le café de l’Opéra. Le cas de la succession montre que « même entrée » est une convention : la chaîne relie des entrées, pas des personnes ni des fonds de commerce.", sorte="exemples réels", source="entrées réelles")

d(6, "A7 · Relancer la chaîne",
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
  "Sans --apply, une commande calcule, vérifie tout et liste les fichiers qu’elle écrirait. Documentation de référence : docs/pipeline.md. Détail de l’alignement : docs/alignement_ordonne.md, docs/alignement_probabiliste.md, et la présentation alignement_splink.html (poids antérieurs à la révision).", sorte="mode d’emploi")

if __name__ == "__main__":
    sortie = ICI.parent / "chaine.html"
    sortie.write_text(page("La chaîne soduco : des annuaires imprimés aux personnes suivies"), encoding="utf-8")
    print(sortie, f"{sortie.stat().st_size / 1e6:.1f} Mo")
