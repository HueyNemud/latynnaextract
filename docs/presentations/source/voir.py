"""Rend `chaine.html` en images (dossier donné en argument) et signale les diapos qui débordent :
`python3 docs/presentations/source/voir.py /tmp/apercu [numéros de diapos]`. Demande `chromium`.
`voir.py ajuster` calcule la plus grande taille de texte qui tient sur chaque diapo (`tailles.json`), que `deck.py` relit.
Chromium (paquet snap) n'écrit que sous le dossier personnel : on passe par un dossier temporaire, supprimé à la fin."""

import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ICI = Path(__file__).resolve().parent
HTML = (ICI.parent / "chaine.html").read_text(encoding="utf-8")
MESURE = """<script>Reveal.on('ready',()=>Promise.all([...document.fonts].map(f=>f.load())).then(()=>{const o=[],T={};for(let i=0;i<Reveal.getTotalSlides();i++){Reveal.slide(i);
const s=Reveal.getCurrentSlide(),k=Reveal.getScale(),r=s.getBoundingClientRect(),c=s.querySelector('.cle');const lim=c?(c.getBoundingClientRect().top-r.top)/k-4:684;let b,w,l;const mes=()=>{const r=s.getBoundingClientRect();b=0;w=0;l='';
s.querySelectorAll('h1,h2,h3,p,li,table,pre,svg,img,.eq,dl,.idee,.chaine').forEach(e=>{if(e.closest('aside,.cle,.pied,.source,.hero'))return;const q=e.getBoundingClientRect();b=Math.max(b,(q.bottom-r.top)/k);w=Math.max(w,(q.right-r.left)/k)});
s.querySelectorAll('td,th,pre').forEach(e=>{if(e.scrollWidth>e.clientWidth+2)l+=' LARGE:'+e.textContent.slice(0,25)});
s.querySelectorAll('.eq .katex-html .base').forEach(e=>{if(e.getBoundingClientRect().right>e.closest('.eq').getBoundingClientRect().right+2)l+=' FORMULE'});
s.querySelectorAll('svg text').forEach(e=>{const q=e.getBoundingClientRect(),S=e.closest('svg').getBoundingClientRect();if(q.right>S.right+2||q.left<S.left-2||q.bottom>S.bottom+3)l+=' TEXTE:'+e.textContent.slice(0,25)});
const so=s.querySelector('.source'),p=s.querySelector('.pied span:last-child');if(so&&so.getBoundingClientRect().left<p.getBoundingClientRect().right)l+=' SOURCE LONGUE';return b<=lim&&w<=1282&&!l};
let f=parseFloat(s.style.fontSize);if(AJUSTER&&s.querySelector('h2').textContent){for(f=26;f>16;f-=.5){s.style.fontSize=f+'px';if(mes()&&b<=lim-8)break}T[i]=f}mes();
if(b>lim||w>1282||l)o.push((i+1)+' : bas '+Math.round(b)+' (limite '+Math.round(lim)+'), largeur '+Math.round(w)+l)}
document.body.innerHTML='<pre id="R"></pre><pre id="T"></pre>';document.getElementById('T').textContent=JSON.stringify(T);document.getElementById('R').textContent=o.join('\\n')||'aucun débordement'}))</script></body>"""


def titres() -> list[str]:
    import deck  # noqa: F401  (remplit outils.D)
    from outils import D

    return [re.sub(r"<b class=et>.*?</b>", "", re.search(r"<h2>(.*?)</h2>", x, re.S)[1]) for x in D]


def main() -> None:
    ajuster = "ajuster" in sys.argv
    if ajuster:
        sys.argv = [sys.argv[0], tempfile.gettempdir()]
    sortie = Path(sys.argv[1])
    sortie.mkdir(parents=True, exist_ok=True)
    quoi = [int(a) for a in sys.argv[2:]] or list(range(1, HTML.count("<section") + 1))
    with tempfile.TemporaryDirectory(prefix="apercu_soduco_", dir=Path.home()) as dossier:
        tmp = Path(dossier)
        (tmp / "p.html").write_text(HTML, encoding="utf-8")
        avant, _, apres = HTML.rpartition("</body>")
        (tmp / "m.html").write_text(avant + MESURE.replace("AJUSTER", "true" if ajuster else "false") + apres, encoding="utf-8")

        def chromium(i: int, *a: str) -> str:
            base = ["chromium", "--headless", "--disable-gpu", f"--user-data-dir={tmp}/u{i}", "--window-size=1280,720", "--virtual-time-budget=6000"]
            return subprocess.run([*base, *a], capture_output=True, text=True, timeout=60).stdout

        def photo(i: int) -> None:
            for _ in range(3):  # une capture manque parfois
                chromium(i, f"--screenshot={tmp}/{i}.png", f"file://{tmp}/p.html#/{i - 1}")
                if (tmp / f"{i}.png").exists():
                    (sortie / f"{i:02}.png").write_bytes((tmp / f"{i}.png").read_bytes())
                    return
            print("pas d'image pour la diapo", i)

        if ajuster:
            t = json.loads(re.search(r'<pre id="T">(.*?)</pre>', chromium(0, "--dump-dom", f"file://{tmp}/m.html"), re.S)[1])
            noms = titres()
            (ICI / "tailles.json").write_text(json.dumps({noms[int(i)]: v for i, v in t.items()}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
            print(f"{len(t)} tailles, de {min(t.values())} à {max(t.values())} px ; relancer deck.py")
            return
        with ThreadPoolExecutor(4) as pool:
            mesure = pool.submit(chromium, 0, "--dump-dom", f"file://{tmp}/m.html")
            list(pool.map(photo, quoi))
            r = re.search(r'<pre id="R">(.*?)</pre>', mesure.result(), re.S)
        print(r[1] if r else "mesure impossible")


if __name__ == "__main__":
    main()
