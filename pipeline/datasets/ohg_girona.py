"""Oficio de Hipotecas de Girona (Zenodo 1322666, CC BY-NC), registre de 1769 : tout.
L'archive OHG.tar.gz (15,5 Go, TIFF ≈ 32 Mo) est lue une fois en flux ; seuls les TIFF sont gardés dans _src.
Doc = 1 dossier bNNN de l'archive."""
import tarfile

from common import ROOT, get
from plan import P

DATASET = "ohg_girona"
FAMILLE = P[DATASET]["famille"]
URL = "https://zenodo.org/api/records/1322666/files/OHG.tar.gz/content"


def plan(rng):
    src = ROOT / "_src" / DATASET
    fait = src / ".extrait"
    if not fait.exists():
        src.mkdir(parents=True, exist_ok=True)
        r = get(URL, stream=True, timeout=600)
        with tarfile.open(fileobj=r.raw, mode="r|gz") as t:
            for m in t:
                if m.isfile() and m.name.lower().endswith((".tif", ".tiff", ".jpg", ".png")):
                    dest = src / m.name
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(t.extractfile(m).read())
        fait.touch()
    docs = {}
    for f in sorted(p for p in src.rglob("*") if p.is_file() and not p.name.startswith(".")):
        d = f.relative_to(src).parts[0]
        docs.setdefault(d, []).append({"file": str(f), "key": str(f.relative_to(src))})
    return [{"annee": P[DATASET]["debut"], "doc_id": d, "cote": f"OHG {d}", "source_url": "https://zenodo.org/records/1322666",
             "pages": pages} for d, pages in docs.items()]
