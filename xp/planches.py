"""Planche d'exemples par famille : pour chaque dataset, 2 documents tirés au hasard × 4 pages consécutives.

Sur le Mac : python planches.py choisir            -> data/planches.json (d'après data/manifests)
Sur rog    : python planches.py dessiner <json> <racine_images>... <dossier_sortie>
"""
import json
import random
import sys
from pathlib import Path

if sys.argv[1] == "choisir":
    import glob
    import pandas as pd
    ici = Path(__file__).parent
    m = pd.concat([pd.read_csv(f, dtype={"annee": str}) for f in glob.glob(str(ici / "data/manifests/**/manifest.csv"), recursive=True)])
    m["page"] = pd.to_numeric(m.page, errors="coerce")
    random.seed(2027)
    sel = {}
    for (fam, ds), g in m.groupby(["famille", "dataset"]):
        docs = [k for k, h in g.groupby(["annee", "doc"]) if len(h) >= 4] or [k for k, h in g.groupby(["annee", "doc"]) if len(h) >= 2]
        lignes = []
        for an, doc in sorted(random.sample(docs, min(2, len(docs)))):
            h = g[(g.annee == an) & (g.doc == doc)].sort_values("page")
            start = random.randint(0, len(h) - min(4, len(h)))
            lignes.append({"titre": f"{an} {doc}", "pages": [f"{fam}/{ds}/{an}/{doc}/{u}.jpg" for u in h.uuid.iloc[start:start + 4]]})
        sel.setdefault(fam, []).append({"dataset": ds, "docs": lignes})
    (ici / "data/planches.json").write_text(json.dumps(sel, ensure_ascii=False, indent=1))
    print({f: len(v) for f, v in sel.items()})
else:
    from PIL import Image, ImageDraw, ImageFont
    sel = json.loads(Path(sys.argv[2]).read_text())
    racines, out = [Path(r) for r in sys.argv[3:-1]], Path(sys.argv[-1])
    out.mkdir(parents=True, exist_ok=True)
    Hv, marge, gauche, ecart = 260, 8, 210, 26
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    for fam, dss in sel.items():
        rangs = []
        for d in dss:
            vignettes = []
            for doc in d["docs"]:
                ims = []
                for rel in doc["pages"]:
                    p = next((r / rel for r in racines if (r / rel).exists()), None)
                    im = Image.open(p).convert("RGB") if p else Image.new("RGB", (180, 260), "#dddddd")
                    im.thumbnail((int(Hv * 0.9), Hv))
                    ims.append(im)
                vignettes.append((doc["titre"], ims))
            rangs.append((d["dataset"], vignettes))
        W = gauche + max(sum(sum(i.width + marge for i in ims) + ecart for _, ims in v) for _, v in rangs)
        H = len(rangs) * (Hv + 2 * marge + 22)
        sheet = Image.new("RGB", (W, H), "#fcfcfb")
        dr = ImageDraw.Draw(sheet)
        y = marge
        for ds, v in rangs:
            dr.text((marge, y + Hv // 2), ds, fill="#0b0b0b", font=font)
            x = gauche
            for titre, ims in v:
                dr.text((x, y), titre, fill="#52514e", font=font)
                for im in ims:
                    sheet.paste(im, (x, y + 20))
                    x += im.width + marge
                x += ecart
            y += Hv + 2 * marge + 22
        sheet.save(out / f"{fam}.jpg", quality=82)
        print(fam, sheet.size)
