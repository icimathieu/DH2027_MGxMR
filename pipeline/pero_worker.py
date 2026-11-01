"""PERO-OCR brut sur raw_data (rog, GPU). Modèle public pero_eu_cz_print_newspapers_2022-09-26, config livrée NON modifiée.

Sortie par page, sans post-traitement (comme parse_folder) : pero_data/<famille>/<dataset>/<annee>/<doc>/
  <uuid>_pero.xml (PAGE XML, confiances de ligne), <uuid>_pero.logits (probas par caractère), <uuid>_pero.alto.xml (ALTO).
PAGE XML écrit AVANT l'ALTO (to_altoxml écrase la confiance de ligne). Patch shapely 2 repris du mémoire.

python pero_worker.py [--part 0/2]                  boucle : toutes les images de ROOTS sans sortie (arrêt : touch /data/dh2027/STOP_PERO)
                                                    --part i/n : seulement les images dont crc32(uuid) % n == i (plusieurs workers)
python pero_worker.py --test img1.jpg img2.jpg …   affiche lignes, confiance moyenne, temps, VRAM
Envoi HF et images scrapées ailleurs (imac) : pero_sync.py (autre venv).
"""
import argparse
import sys
import time
import zlib
from pathlib import Path

import cv2
import numpy as np

MODEL = Path.home() / "pero_models" / "pero_eu_cz_print_newspapers_2022-09-26"
ROOT = Path("/data/dh2027")
ROOTS = [ROOT / "raw_data", ROOT / "hf" / "raw_data"]   # scrapé sur rog | téléchargé de HF par pero_sync.py
OUT = ROOT / "pero_out" / "pero_data"


def patch_shapely2():
    """cnn_layout_engine itère un MultiPolygon (interdit depuis shapely 2) : on itère .geoms. Repris de lib/pero_lines.py."""
    from pero_ocr.layout_engines import cnn_layout_engine as cle
    from pero_ocr.layout_engines import layout_helpers as helpers

    def clustered_lines_to_polygons(self, t_list, clusters_array):
        regions, polys = [], []
        for i in range(np.amax(clusters_array) + 1):
            tl = [t for t, c in zip(t_list, clusters_array) if c == i]
            polys.append(helpers.region_from_textlines(tl))
            regions.append(tl)
        polys = self.filter_polygons(polys, regions)
        out = []
        for p in polys:
            if p.is_empty:
                continue
            for q in (p.geoms if p.geom_type == "MultiPolygon" else [p]):
                if not q.is_empty:
                    out.append(q.simplify(5))
        return [np.array(q.exterior.coords) for q in out]

    cle.LayoutEngine.clustered_lines_to_polygons = clustered_lines_to_polygons


def parser():
    import configparser
    from pero_ocr.document_ocr.page_parser import PageParser
    patch_shapely2()
    cfg = configparser.ConfigParser()
    cfg.read(MODEL / "config.ini")
    return PageParser(cfg, config_path=str(MODEL))


def run(pp, img, out_stem):
    from pero_ocr.core.layout import PageLayout
    image = cv2.imread(str(img), 1)
    layout = pp.process_page(image, PageLayout(id=img.stem, page_size=(image.shape[0], image.shape[1])))
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    layout.to_pagexml(f"{out_stem}_pero.xml")
    layout.save_logits(f"{out_stem}_pero.logits")
    layout.to_altoxml(f"{out_stem}_pero.alto.xml")
    return layout


def out_stem(img):
    for r in ROOTS:
        if img.is_relative_to(r):
            return OUT / img.relative_to(r).with_suffix("")


def boucle(part="0/1"):
    from datetime import datetime
    k, nk = map(int, part.split("/"))
    pp = parser()
    log = lambda *m: print(datetime.now().strftime("%m-%d %H:%M"), f"[{part}]", *m, flush=True)
    while not (ROOT / "STOP_PERO").exists():
        imgs = sorted(p for r in ROOTS if r.exists() for p in r.rglob("*.jpg"))
        todo = [p for p in imgs if zlib.crc32(p.stem.encode()) % nk == k and not Path(f"{out_stem(p)}_pero.alto.xml").exists()
                and not Path(f"{out_stem(p)}_pero.fail").exists()]
        if not todo:
            log(f"rien à faire ({len(imgs)} images) ; pause 10 min")
            time.sleep(600)
            continue
        log(f"{len(todo)} images à traiter")
        t0, n = time.time(), 0
        for p in todo[:1000]:
            if (ROOT / "STOP_PERO").exists():
                break
            try:
                run(pp, p, out_stem(p))
                n += 1
            except Exception as e:  # page illisible ou plantage PERO : on la marque et on continue
                log(f"ÉCHEC {p} : {e}")
                out_stem(p).parent.mkdir(parents=True, exist_ok=True)
                Path(f"{out_stem(p)}_pero.fail").write_text(repr(e))
        log(f"lot fini : {n} pages, {n / max(1, time.time() - t0) * 3600:.0f} pages/h")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", nargs="+")
    ap.add_argument("--out", default="/data/dh2027/pero_test")
    ap.add_argument("--part", default="0/1")
    a = ap.parse_args()
    if not a.test:
        sys.exit(boucle(a.part))
    import torch
    pp = parser()
    for f in map(Path, a.test):
        t0 = time.time()
        lay = run(pp, f, Path(a.out) / f.parent.relative_to(f.parents[3]) / f.stem)
        lines = [l for r in lay.regions for l in r.lines]
        conf = [l.transcription_confidence for l in lines if l.transcription_confidence is not None]
        print(f"{f.parents[3].name}/{f.parents[2].name} | {time.time() - t0:.1f} s | {len(lay.regions)} régions, {len(lines)} lignes | "
              f"conf moy {np.mean(conf) if conf else float('nan'):.2f} | VRAM pic {torch.cuda.max_memory_allocated() / 2**30:.1f} Go")
        for l in lines[:3]:
            print("    »", (l.transcription or "")[:90])
