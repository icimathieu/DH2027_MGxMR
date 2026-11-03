"""Boucle commune des workers lancés après PERO sur rog (dfine_worker, kraken_worker, htrflow_worker).

Entrée : images de ROOTS. Sortie brute par page : <ROOT>/<nom>_out/<nom>_data/<famille>/<dataset>/<annee>/<doc>/<uuid>_<nom>…
Arrêt : touch <ROOT>/STOP_<NOM>. DH_ROOT=… pour travailler ailleurs (tests).

python <nom>_worker.py [--part i/n]     boucle (--part : seulement les images dont crc32(uuid) % n == i)
python <nom>_worker.py --test img…      traite ces images, affiche durée et VRAM
python <nom>_worker.py --compte         nombre d'images retenues par le filtre
"""
import argparse
import os
import sys
import time
import xml.etree.ElementTree as ET
import zlib
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from plan import NON_IMPRIME  # noqa: E402

ROOT = Path(os.environ.get("DH_ROOT", "/data/dh2027"))
ROOTS = [ROOT / "raw_data", ROOT / "hf" / "raw_data"]   # scrapé sur rog | téléchargé de HF par pero_sync.py
PERO = ROOT / "pero_out" / "pero_data"
SEUIL_PERO = 0.8


def rel(img):
    for r in ROOTS:
        if img.is_relative_to(r):
            return img.relative_to(r).with_suffix("")


_tsv = {}


def conf_pero(img):
    """Confiance moyenne des lignes PERO de la page (None tant que PERO ne l'a pas traitée).
    Sans sorties PERO locales (chauffage) : <ROOT>/conf_pero.tsv, produit sur rog par `post_pero.py --export-conf`."""
    f = PERO / f"{rel(img)}_pero.xml"
    if not f.exists():
        if not _tsv and (ROOT / "conf_pero.tsv").exists():
            _tsv.update(l.split("\t") for l in (ROOT / "conf_pero.tsv").read_text().split("\n") if l)
        c = _tsv.get(str(rel(img)))
        return float(c) if c is not None else None
    c = [float(e.get("conf")) for l in ET.parse(f).iter() if l.tag.endswith("TextLine")
         for e in l if e.tag.endswith("TextEquiv") and e.get("conf")]
    return sum(c) / len(c) if c else 0.0


_choix = {}


def manuscrite(img):
    """Dataset non « imprimé » dans le xlsx, ou confiance PERO < 0,8 (page imprimée mal lue : manuscrit ajouté, formulaire…)."""
    if img not in _choix:
        if rel(img).parts[1] in NON_IMPRIME:
            _choix[img] = True
        else:
            c = conf_pero(img)
            if c is None:
                return False   # on repassera quand PERO l'aura traitée
            _choix[img] = c < SEUIL_PERO
    return _choix[img]


def images():
    return sorted(p for r in ROOTS if r.exists() for p in r.rglob("*.jpg"))


if __name__ == "__main__" and sys.argv[1:] == ["--export-conf"]:
    # rog -> chauffage : confiance PERO de chaque page imprimée, pour que manuscrite() y marche sans les XML
    with open(ROOT / "conf_pero.tsv", "w") as f:
        for p in images():
            if rel(p).parts[1] not in NON_IMPRIME and (c := conf_pero(p)) is not None:
                f.write(f"{rel(p)}\t{c:.4f}\n")
    sys.exit()


def main(nom, charger, fin, filtre=None, lot=500):
    """charger() -> run(img, stem) qui écrit f"{stem}_{nom}…" ; fin = suffixe du dernier fichier écrit (page faite)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="0/1")
    ap.add_argument("--test", nargs="+")
    ap.add_argument("--compte", action="store_true")
    a = ap.parse_args()
    out = ROOT / f"{nom}_out" / f"{nom}_data"
    stem = lambda p: out / rel(p)
    done = lambda p: Path(f"{stem(p)}{fin}").exists() or Path(f"{stem(p)}_{nom}.fail").exists()
    if a.compte:
        imgs = images()
        print(f"{sum(1 for p in imgs if filtre is None or filtre(p))} / {len(imgs)} images retenues")
        return
    run = charger()
    if a.test:
        import torch
        t00 = time.time()
        for p in map(Path, a.test):
            t0 = time.time()
            stem(p).parent.mkdir(parents=True, exist_ok=True)
            print(f"{rel(p)} | {run(p, stem(p))} | {time.time() - t0:.1f} s", flush=True)
        vram = torch.cuda.max_memory_allocated() / 2**30 if torch.cuda.is_available() else 0
        print(f"TOTAL {len(a.test)} pages, {(time.time() - t00) / len(a.test):.1f} s/page, VRAM pic {vram:.2f} Go")
        return
    k, nk = map(int, a.part.split("/"))
    log = lambda *m: print(datetime.now().strftime("%m-%d %H:%M"), f"[{nom} {a.part}]", *m, flush=True)
    while not (ROOT / f"STOP_{nom.upper()}").exists():
        todo = [p for p in images() if zlib.crc32(p.stem.encode()) % nk == k and not done(p) and (filtre is None or filtre(p))]
        if not todo:
            log("rien à faire ; pause 10 min")
            time.sleep(600)
            continue
        log(f"{len(todo)} images à traiter")
        t0, n = time.time(), 0
        for p in todo[:lot]:
            if (ROOT / f"STOP_{nom.upper()}").exists():
                break
            stem(p).parent.mkdir(parents=True, exist_ok=True)
            try:
                run(p, stem(p))
                n += 1
            except Exception as e:  # page illisible ou plantage : on la marque et on continue
                log(f"ÉCHEC {p} : {e!r}")
                Path(f"{stem(p)}_{nom}.fail").write_text(repr(e))
        log(f"lot fini : {n} pages, {n / max(1, time.time() - t0) * 3600:.0f} pages/h")
