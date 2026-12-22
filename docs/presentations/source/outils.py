"""Mise en page de `chaine.html` : une fonction par sorte de diapo, de tableau et de figure, puis l'assemblage en une
seule page autonome (reveal.js, KaTeX et polices de `lib/`, images de `img/` : tout est inclus, rien n'est téléchargé)."""

import base64
import json
import re
import subprocess
from pathlib import Path

ICI = Path(__file__).resolve().parent
BLEU, ORANGE, VERT, ENCRE, GRIS = "#1f5fbf", "#c96f00", "#007a5e", "#17294d", "#5b6472"  # SUBJ, DESC, ADDR, encre, gris
PARTIES = ["Contexte et enjeux", "Problème", "État de l’art", "Proposition", "Étape par étape", "Discussion", "Annexes"]
TAILLES = json.loads((ICI / "tailles.json").read_text()) if (ICI / "tailles.json").exists() else {}  # calculées par `voir.py ajuster`
D: list[str] = []


def d(partie: int, titre: str, corps: str, notes: str, sorte: str = "", cle: str = "", source: str = "", taille: float = 0, etape: str = "") -> None:
    """Ajoute une diapo. `sorte` : étiquette en haut à droite ; `cle` : phrase à retenir, en bas ; `etape` : numéro d'étape ;
    `taille` : celle du texte, par défaut la plus grande qui tient (`tailles.json`)."""
    taille = taille or TAILLES.get(titre, 21)
    pied = "".join(f'<span{" class=ici" if i == partie else ""}>{p}</span>' for i, p in enumerate(PARTIES))
    classe = {"pourquoi": "in", "comment": "ca", "mesures": "me"}.get(sorte.split(" ")[0], "")
    D.append(
        f'<section style="font-size:{taille}px"><header><h2>{f"<b class=et>{etape}</b>" if etape else ""}{titre}</h2>'
        + (f'<span class="tag {classe}">{sorte}</span>' if sorte else "")
        + f"</header>{corps}"
        + (f'<p class="cle">{cle}</p>' if cle else "")
        + f'<div class="pied">{pied}</div>'
        + (f'<p class="source">{source}</p>' if source else "")
        + f'<aside class="notes">{notes}</aside></section>'
    )


def cols(largeurs: str, *blocs: str) -> str:
    return f'<div class="cols" style="grid-template-columns:{largeurs}">' + "".join(f"<div>{b}</div>" for b in blocs) + "</div>"


def table(entete: str, lignes: str, num: bool = False, largeurs: str = "") -> str:
    """`entete` et chaque ligne : cellules séparées par « | »."""
    c = "".join(f'<col style="width:{x}">' for x in largeurs.split()) if largeurs else ""
    tr = lambda t, l: "<tr>" + "".join(f"<{t}>{x.strip()}</{t}>" for x in l.split("|")) + "</tr>"
    corps = "".join(tr("td", l) for l in lignes.strip().splitlines())
    return f'<table{" class=num" if num else ""}>{c}<thead>{tr("th", entete)}</thead><tbody>{corps}</tbody></table>'


def fiche(question: str, entree: str, sortie: str) -> str:
    return f'<dl class="fiche"><div><dt>Question</dt><dd>{question}</dd></div><div><dt>Entrée</dt><dd>{entree}</dd></div><div><dt>Sortie</dt><dd>{sortie}</dd></div></dl>'


def img(nom: str, largeur: int, alt: str) -> str:
    f = ICI / "img" / nom
    b = base64.b64encode(f.read_bytes()).decode()
    return f'<img src="data:image/{"png" if f.suffix == ".png" else "jpeg"};base64,{b}" style="width:{largeur / 21:.2f}em" alt="{alt}">'


def subj(t: str) -> str:
    return f'<span class="s">{t}</span>'


def desc(t: str) -> str:
    return f'<span class="e">{t}</span>'


def addr(t: str) -> str:
    return f'<span class="a">{t}</span>'


def texte(x: float, y: float, t: str, taille: int = 17, ancre: str = "start", gras: bool = False, coul: str = "#222") -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{taille}" text-anchor="{ancre}" fill="{coul}"{" font-weight=700" if gras else ""} stroke="#fff" stroke-width="4" paint-order="stroke" stroke-linejoin="round">{t}</text>'


def svg(w: float, h: float, corps: str, label: str) -> str:
    return f'<svg viewBox="0 0 {w:.0f} {h:.0f}" style="width:{w / 21:.2f}em" role="img" aria-label="{label}">{corps}</svg>'


def barres(lignes: list, w: int = 600, gauche: int = 200, h: int = 34, maxi: float = 0, fmt=str, label: str = "", droite: int = 90) -> str:
    """lignes : (libellé, valeur, couleur[, texte de la valeur])."""
    maxi = maxi or max(l[1] for l in lignes)
    o = []
    for i, l in enumerate(lignes):
        b, y = l[1] / maxi * (w - gauche - droite), i * h
        t = l[3] if len(l) > 3 else fmt(l[1])
        o.append(texte(gauche - 10, y + h / 2 + 6, l[0], ancre="end"))
        o.append(f'<rect x="{gauche}" y="{y + 6}" width="{max(b, 1.5):.1f}" height="{h - 12}" rx="3" fill="{l[2]}"><title>{l[0]} : {t}</title></rect>')
        o.append(texte(gauche + b + 8, y + h / 2 + 6, t))
    return svg(w, len(lignes) * h, "".join(o), label)


def cascade(pas: list, w: int = 1240, h: int = 262, bas: float = -17, haut: float = 13, label: str = "") -> str:
    """Addition de poids : pas = (libellé, valeur) ; la dernière colonne montre le total."""
    n = len(pas) + 1
    l = w / n
    y = lambda v: 14 + (haut - v) / (haut - bas) * (h - 70)
    o = [f'<line x1="0" x2="{w}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="#5b6472"/>', texte(2, y(0) - 6, "0 bit", 15, coul=GRIS)]
    s = 0.0
    for i, (t, v) in enumerate([*pas, ("total", None)]):
        a, b = (s, s + v) if v is not None else (0, s)
        coul = ENCRE if v is None else (VERT if v > 0 else ORANGE)
        x = i * l + l * 0.2
        o.append(f'<rect x="{x:.1f}" y="{y(max(a, b)):.1f}" width="{l * 0.6:.1f}" height="{abs(y(a) - y(b)):.1f}" rx="3" fill="{coul}"><title>{t.replace('/', ' ')} : {f'{b - a:+.2f}'.replace('.', ',').replace('-', '−')}</title></rect>')
        o.append(texte(i * l + l / 2, y(max(a, b)) - 5, f"{b - a:+.2f}".replace(".", ",").replace("-", "−"), 18, "middle", True))
        for k, m in enumerate(t.split("/")):
            o.append(texte(i * l + l / 2, h - 34 + k * 19, m, 16, "middle"))
        if v is not None:
            o.append(f'<line x1="{x:.1f}" x2="{x + l * 1.6:.1f}" y1="{y(b):.1f}" y2="{y(b):.1f}" stroke="#9aa3b0" stroke-dasharray="3 3"/>')
        s = b if v is not None else s
    return svg(w, h, "".join(o), label)


STYLE = """
:root { --s:#1f5fbf; --e:#c96f00; --a:#007a5e; --encre:#17294d; --gris:#5b6472; }
html, body { background:#fff; }
.reveal { font-family:'Fira Sans',system-ui,sans-serif; color:#222; } .reveal .slides { text-align:left; }
.reveal .slides section { height:720px; box-sizing:border-box; padding:0; line-height:1.38; }
.reveal header { display:flex; justify-content:space-between; align-items:flex-start; gap:30px; margin:0 0 12px; }
.reveal h1, .reveal h2, .reveal h3 { color:var(--encre); margin:0; line-height:1.16; text-wrap:balance; }
.reveal h1 { font-size:52px; letter-spacing:-.015em; } .reveal h2 { font-size:34px; letter-spacing:-.01em; max-width:1070px; } .reveal h3 { font-size:1.08em; margin:.35em 0 .2em; }
.et { display:inline-block; background:var(--encre); color:#fff; border-radius:5px; padding:0 11px; margin-right:13px; }
.reveal p { margin:.4em 0; } .reveal ul, .reveal ol { margin:.2em 0 .4em 1.15em; padding:0; display:block; } .reveal li { margin:.24em 0; } .reveal a { color:var(--s); }
.tag { flex:none; font-size:16px; padding:4px 12px; border-radius:4px; margin-top:6px; color:#fff; background:var(--gris); } .tag.in { background:#8a4b00; } .tag.me { background:var(--a); } .tag.ca { background:var(--encre); }
.pied { position:absolute; left:0; right:0; bottom:0; display:flex; gap:22px; font-size:14px; color:#6b7480; border-top:1px solid #d9dde3; padding-top:6px; }
.pied .ici { color:var(--encre); font-weight:700; position:relative; } .pied .ici::before { content:""; position:absolute; left:0; right:0; top:-8px; height:3px; background:var(--encre); }
.reveal .source { position:absolute; right:66px; bottom:0; margin:0; padding:6px 0 0 14px; font-size:14px; line-height:1.4; color:#57606e; background:#fff; }
.reveal .cle { position:absolute; left:0; right:0; bottom:38px; margin:0; font-size:22px; font-weight:600; color:var(--encre); line-height:1.3; }
.cols { display:grid; align-items:start; gap:34px; } .reveal img { margin:0; max-width:100%; max-height:none; display:block; }
.reveal table { width:100%; border-collapse:collapse; margin:.35em 0; font-size:.88em; table-layout:fixed; }
.reveal th { text-align:left; font-weight:600; color:var(--encre); border-bottom:2px solid var(--encre); padding:.2em .6em .25em 0; vertical-align:bottom; line-height:1.22; }
.reveal td { border-bottom:1px solid #d9dde3; padding:.3em .6em .3em 0; vertical-align:top; line-height:1.3; }
.reveal table.num td:not(:first-child), .reveal table.num th:not(:first-child) { text-align:right; font-variant-numeric:tabular-nums; }
q { font-family:'Old Standard TT',Georgia,serif; font-size:1.12em; quotes:none; } q::before, q::after { content:none; }
.s, .e, .a { border-radius:3px; padding:0 .2em; box-shadow:inset 0 -.16em 0 var(--s); background:#e6eefb; } .e { background:#fdeedb; box-shadow:inset 0 -.16em 0 var(--e); } .a { background:#dff3ec; box-shadow:inset 0 -.16em 0 var(--a); }
.fiche { display:grid; grid-template-columns:1.25fr 1fr 1fr; margin:.1em 0 .7em; background:#eef1f6; font-size:.95em; } .fiche > div { padding:.45em .9em .5em; } .fiche > div + div { border-left:2px solid #fff; } .fiche dt { font-weight:700; color:var(--encre); font-size:.86em; } .fiche dd { margin:.05em 0 0; line-height:1.3; }
.reveal pre { font-family:'DejaVu Sans Mono',Menlo,Consolas,monospace; font-size:16px; line-height:1.42; background:#eef1f6; padding:.6em .8em; margin:.3em 0; width:auto; box-shadow:none; white-space:pre-wrap; box-sizing:border-box; } .reveal code { font-family:'DejaVu Sans Mono',Menlo,Consolas,monospace; font-size:.84em; }
.eq { margin:.35em 0; } .eq .katex-display { margin:.25em 0; } .petit { font-size:.84em; color:var(--gris); }
.idee { border-left:5px solid #c96f00; padding:.1em 0 .1em .8em; margin:.5em 0; } .idee b { color:#8a4b00; }
.pos { background:#eef1f6; padding:.1em .9em .35em; margin-top:.7em; } .pos p { margin:.2em 0; }
.chaine { display:grid; grid-template-columns:repeat(5,1fr); gap:12px 14px; } .chaine div { background:#eef1f6; border-top:5px solid var(--encre); padding:.45em .65em .55em; line-height:1.27; font-size:.9em; } .chaine b { display:block; font-size:1.1em; color:var(--encre); } .chaine i { font-style:normal; color:var(--gris); font-size:.9em; display:block; margin-top:.25em; } .chaine .h { border-color:#c96f00; }
svg { display:block; max-width:100%; } svg text { font-family:'Fira Sans',system-ui,sans-serif; }
.titre { position:absolute; left:0; top:96px; width:560px; font-size:23px; } .hero { position:absolute; right:0; top:28px; }
.reveal .slide-number { font-family:'Fira Sans',sans-serif; font-size:14px; color:#6b7480; background:none; right:16px; bottom:9px; } .reveal .slide-number a { text-decoration:none; color:inherit; } .reveal .progress { color:#17294d; }
.reveal .speaker-notes { font-family:'Fira Sans',system-ui,sans-serif; }
"""


def typo(s: str) -> str:
    """Espaces insécables du français, hors balises, formules, code et figures."""

    def un(m: re.Match) -> str:
        x = m[0]
        if x.startswith(("<", "\\(", "\\[")):
            return x
        x = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u00a0", x)
        return re.sub(r" (?=[»?!;:%])", "\u00a0", x).replace("« ", "«\u00a0").replace("n° ", "n°\u00a0").replace("× ", "×\u00a0")

    return re.sub(r"<pre.*?</pre>|<svg.*?</svg>|<[^>]*>|\\\(.*?\\\)|\\\[.*?\\\]|[^<\\]+", un, s, flags=re.S)


def formules(s: str) -> str:
    """Formules rendues d'avance par KaTeX (demande `node`)."""
    trouvees = re.findall(r"\\\((.*?)\\\)|\\\[(.*?)\\\]", s, flags=re.S)
    js = (
        "const k=require(process.argv[1]);let e='';process.stdin.on('data',x=>e+=x).on('end',()=>console.log(JSON.stringify("
        "JSON.parse(e).map(([a,b])=>k.renderToString(b||a,{displayMode:!!b,throwOnError:true})))))"
    )
    r = subprocess.run(["node", "-e", js, str(ICI / "lib/katex.min.js")], input=json.dumps(trouvees), capture_output=True, text=True, check=True)
    rendues = iter(json.loads(r.stdout))
    return re.sub(r"\\\(.*?\\\)|\\\[.*?\\\]", lambda m: next(rendues), s, flags=re.S)


def page(titre: str) -> str:
    lib = ICI / "lib"
    f64 = lambda n: "data:font/woff2;base64," + base64.b64encode((lib / n).read_bytes()).decode()
    polices = [("Fira Sans", 400, "normal", "fira-400"), ("Fira Sans", 400, "italic", "fira-400i"), ("Fira Sans", 600, "normal", "fira-600")]
    polices += [("Fira Sans", 700, "normal", "fira-700"), ("Old Standard TT", 400, "normal", "oldstd-400"), ("Old Standard TT", 400, "italic", "oldstd-400i")]
    ff = "".join(f"@font-face{{font-family:'{a}';font-weight:{w};font-style:{s};src:url({f64(n + '.woff2')}) format('woff2')}}" for a, w, s, n in polices)

    def police_katex(m: re.Match) -> str:
        n = re.search(r"fonts/(KaTeX_[\w-]+)\.woff2", m[0])
        if not n or not (lib / f"{n[1]}.woff2").exists():
            return ""
        return re.sub(r"src:.*?(?=[;}])", lambda _: f"src:url({f64(n[1] + '.woff2')}) format('woff2')", m[0])

    kcss = re.sub(r"@font-face\{.*?\}", police_katex, (lib / "katex.min.css").read_text(), flags=re.S)
    js = lambda n: (lib / n).read_text().replace("</script", "<\\/script")
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>{titre}</title>
<meta name="claude:search" content="Présentation scientifique de la chaîne soduco : des annuaires du commerce de Paris (an XII à 1808) numérisés aux entrées structurées, reliées d’une édition à l’autre et situées sur un plan. Contexte, problème, état de l’art, proposition, puis chaque étape avec sa motivation, son évaluation et ses limites ; annexes et bibliographie. Diaporama, slides, deck.">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>{(lib / 'reveal.css').read_text()}</style>
<style>{kcss}</style>
<style>{ff}{STYLE}</style>
</head>
<body>
<div class="reveal"><div class="slides">
{formules(typo(chr(10).join(D)))}
</div></div>
<script>{js('reveal.js')}</script>
<script>{js('notes.js')}</script>
<script>Reveal.initialize({{ hash:true, keyboard:{{ 84: () => Reveal.configure({{ showNotes: !Reveal.getConfig().showNotes }}) }}, width:1280, height:720, margin:.045, center:false, controls:false, slideNumber:'c/t', transition:'none', plugins:[RevealNotes] }});</script>
</body>
</html>
"""
