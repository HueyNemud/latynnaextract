"""Prépare les images de `chaine.html` (dossier `img/`) à partir des annuaires locaux : extraits de scan, page avec ses
lignes classées, carte des adresses. À relancer depuis la racine du dépôt si les volumes changent :
`uv run --with pillow python docs/presentations/source/images.py` (demande `pdftoppm`)."""

import csv
import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

IMG = Path(__file__).resolve().parent / "img"
A12, A13 = "1803-1804_BNF-bpt6k124554j-LaTynnaAnXII", "1804-1805_BNF-bpt6k62915570-LaTynnaAnXIII"
A07, A08 = "1807_AD75-PER292", "1808_AD75-PER292"
# volume, plage, page, clé de la ligne suivie, hauteurs (‰ de la page) de l'extrait et du surlignage, bornes gauche et droite
EXTRAITS = {
    "an12": (A12, 246, 200, (170, 395, 700, 485), (437, 456)),
    "an13": (A13, 215, 200, (455, 150, 835, 222), (163, 190)),
    "a1807": (A07, 55, 500, (465, 226, 885, 300), (253, 268)),
    "a1808": (A08, 59, 500, (48, 432, 485, 512), (461, 490)),
}
COULEURS = {"B-ENTRY": "#1f5fbf", "I-ENTRY": "#00a3c4", "SUB-ENTRY": "#00a3c4", "B-TITLE": "#c2410c", "I-TITLE": "#c2410c", "OUT OF SCOPE": "#8a93a1"}


def page(volume: str, numero: int, dpi: int) -> Image.Image:
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-f", str(numero), "-l", str(numero), "-r", str(dpi), "-png", f"annuaires/{volume}/{volume}.pdf", f"{d}/p"], check=True)
        return Image.open(next(Path(d).glob("*.png"))).convert("RGB")


def extrait(nom: str, volume: str, numero: int, dpi: int, cadre: tuple, bande: tuple) -> None:
    im = page(volume, numero, dpi)
    w, h = im.size
    jaune = Image.new("RGB", im.size, "white")
    ImageDraw.Draw(jaune).rectangle((0, bande[0] * h / 1000, w, bande[1] * h / 1000), fill="#ffe98a")
    im = ImageChops.multiply(im, jaune).crop((cadre[0] * w // 1000, cadre[1] * h // 1000, cadre[2] * w // 1000, cadre[3] * h // 1000))
    im.thumbnail((900, 900))
    im.save(IMG / f"{nom}.jpg", quality=80)


def page_classee() -> None:
    """La page 55 de 1807, chaque ligne encadrée à la couleur de sa classe."""
    base = f"annuaires/{A07}/7-177/{A07}.7-177"
    with open(base + ".lines.csv", encoding="utf-8") as f:
        classes = {r["uid"]: r["classe"] for r in csv.DictReader(f) if r["page_index"] == "55"}
    pages = json.loads(Path(base + ".lines.json").read_text())
    pages = pages if isinstance(pages, list) else pages["pages"]
    im = page(A07, 55, 300)
    w, h = im.size
    voile = im.copy()
    trace = ImageDraw.Draw(voile)
    for p in pages:
        if p["page_index"] == 55:
            for ligne in (x for b in p["data_blocks"] for x in b["lines"]):
                box = ligne.get("line_bbox_estimate")
                if box and ligne["uid"] in classes:
                    x0, y0, x1, y1 = box[0] * w / 1000, box[1] * h / 1000, box[2] * w / 1000, box[3] * h / 1000
                    trace.rectangle((x0, y0 + 1, x1, y1 - 1), outline=COULEURS.get(classes[ligne["uid"]], "#000"), width=2)
    voile.thumbnail((620, 1000))
    voile.save(IMG / "page55.jpg", quality=80)


def carte() -> None:
    """Les adresses de 1807 placées par le géocodeur, une par point ; en rouge, la veuve Nadermann."""
    traits = json.loads(Path(f"annuaires/{A07}/{A07}.locations.geojson").read_text())["features"]
    x0, x1, y0, y1 = 2.285, 2.405, 48.833, 48.888
    W = 1240
    H = int(W * (y1 - y0) / (x1 - x0) / 0.658)
    compte: dict[tuple[int, int], int] = {}
    for t in traits:
        if t["geometry"]:
            x, y = t["geometry"]["coordinates"]
            k = (int((x - x0) / (x1 - x0) * W), int((y1 - y) / (y1 - y0) * H))
            compte[k] = compte.get(k, 0) + 1
    im = Image.new("RGB", (W, H), "#f4f6fa")
    trace = ImageDraw.Draw(im)
    for (x, y), n in compte.items():
        r = 1 + min(n, 9) ** 0.5 * 0.6
        trace.ellipse((x - r, y - r, x + r, y + r), fill="#17294d")
    x, y = int((2.337036 - x0) / (x1 - x0) * W), int((y1 - 48.86581) / (y1 - y0) * H)
    trace.ellipse((x - 13, y - 13, x + 13, y + 13), outline="#d92d20", width=4)
    im.save(IMG / "carte1807.png", optimize=True)
    print("carte", W, H, "Nadermann", x, y)


if __name__ == "__main__":
    IMG.mkdir(exist_ok=True)
    for nom, reglage in EXTRAITS.items():
        extrait(nom, *reglage)
    page_classee()
    carte()
