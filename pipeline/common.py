"""Scraping DH2027 : échantillonnage par carottes, téléchargement, manifest, envoi sur HF.

Chaque dataset est un module de `datasets/` qui expose FAMILLE, DATASET et plan(rng) -> list[Doc].
Doc = {"annee": int|str, "doc_id": str, "cote": str, "source_url": str,
       "pages": [{"url": str} | {"pdf": str, "index": int}]}
Arborescence : raw_data/<famille>/<dataset>/<annee>/docNN/<uuid>.jpg + raw_data/<famille>/<dataset>/manifest.csv
L'envoi sur HF n'est PAS fait ici : uploader.sh pousse tout le dossier toutes les 30 min (upload-large-folder).
"""
import csv
import hashlib
import io
import os
import random
import socket
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
REPO = "brouillonbrutal/DH2027"
ROOT = Path(os.environ.get("DH_ROOT", "/data/dh2027"))
MAX_SIDE = 4000          # on réduit au-delà (Chandra plafonne de toute façon à ~6,3 Mpx)
UA = "DH2027-research-scraper/0.1 (academic research; contact: github.com/icimathieu)"
NS = uuid.UUID("6f1c3c7e-2d0e-4a51-9a39-0d2a7f0c2027")
FIELDS = ["uuid", "famille", "dataset", "annee", "doc", "page", "doc_id", "cote", "source_url",
          "page_url", "width", "height", "machine", "scraped_at"]

S = requests.Session()
S.headers["User-Agent"] = UA
_last = {}
_lock = threading.Lock()
DELAY = {}  # domaine -> secondes minimum entre deux requêtes (réglé par chaque dataset)


def get(url, **kw):
    """GET poli : délai par domaine + reprises sur 429/5xx."""
    dom = urlparse(url).netloc
    timeout = kw.pop("timeout", 120)
    for attempt in range(6):
        with _lock:
            wait = DELAY.get(dom, 0) - (time.time() - _last.get(dom, 0))
            if wait > 0:
                time.sleep(wait)
            _last[dom] = time.time()
        try:
            r = S.get(url, timeout=timeout, **kw)
            if r.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"{r.status_code}")
            r.raise_for_status()
            return r
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as e:
            code = getattr(getattr(e, "response", None), "status_code", None)
            if code is not None and 400 <= code < 500 and code != 429 or attempt == 5:
                raise  # 403/404… : inutile d'insister
            time.sleep(min(300, 10 * 2 ** attempt))


def carottes(debut, fin, pas):
    return list(range(debut, fin + 1, pas))


def nearest(rng, items, annee, k, fenetre, key=lambda x: x["annee"]):
    """k éléments tirés au hasard parmi ceux à ±fenetre ans de `annee`."""
    pool = [x for x in items if isinstance(key(x), int) and abs(key(x) - annee) <= fenetre]
    return rng.sample(pool, min(k, len(pool)))


def run_pages(rng, n, m, marge=2):
    """m pages consécutives tirées au hasard parmi n (on évite couvertures et pages de garde)."""
    if n <= m:
        return list(range(n))
    lo, hi = (marge, n - m - marge) if n - m - 2 * marge > 0 else (0, n - m)
    s = rng.randint(lo, hi)
    return list(range(s, s + m))


def _save(img_bytes, dest):
    im = Image.open(io.BytesIO(img_bytes))
    im.load()
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    if max(im.size) > MAX_SIDE:
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    im.save(tmp, "JPEG", quality=90)
    tmp.rename(dest)
    return im.size


_pdf_lock = threading.Lock()


def pdf_local(src):
    """Chemin local d'un PDF (URL téléchargée une fois dans _pdf_cache, ou chemin déjà local)."""
    if not str(src).startswith("http"):
        return Path(src)
    cache = ROOT / "_pdf_cache" / (hashlib.sha1(src.encode()).hexdigest() + ".pdf")
    with _pdf_lock:
        if not cache.exists():
            cache.parent.mkdir(parents=True, exist_ok=True)
            r = get(src, stream=True, timeout=600)
            part = cache.with_suffix(".part")
            with open(part, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
            part.rename(cache)
    return cache


def pdf_npages(src):
    import pymupdf as fitz
    with fitz.open(pdf_local(src)) as doc:
        return doc.page_count


def _pdf_page(src, index, dpi=200):
    import pymupdf as fitz
    with fitz.open(pdf_local(src)) as doc:
        return doc[index].get_pixmap(dpi=dpi).tobytes("jpeg")


def _fetch(p):
    """Une page = {"url"} (image distante) | {"pdf", "index"} (PDF distant ou local) | {"file"} (image locale)."""
    if "url" in p:
        return get(p["url"]).content
    if "pdf" in p:
        return _pdf_page(p["pdf"], p["index"], p.get("dpi", 200))
    return Path(p["file"]).read_bytes()


def page_key(p):
    return p.get("url") or p.get("key") or (f'{p["pdf"]}#{p["index"]}' if "pdf" in p else p["file"])


def deja_faits(mod):
    """uuids déjà dans le manifest + (année, doc_id) -> docNN (la numérotation survit aux passes suivantes)."""
    man = ROOT / "raw_data" / mod.FAMILLE / mod.DATASET / "manifest.csv"
    done, num = set(), {}
    if man.exists():
        with open(man) as f:
            for r in csv.DictReader(f):
                done.add(r["uuid"])
                num.setdefault((r["annee"], r["doc_id"]), r["doc"])
    return done, num


def scrape(mod, workers=4, limit=0, passe=1):
    from plan import passe as appliquer
    fam, ds = mod.FAMILLE, mod.DATASET
    rng = random.Random(appliquer(ds, passe))
    base = ROOT / "raw_data" / fam / ds
    base.mkdir(parents=True, exist_ok=True)
    man = base / "manifest.csv"
    done, num = deja_faits(mod)
    docs = mod.plan(rng)
    print(f"[{ds}] plan : {len(docs)} documents, {sum(len(d['pages']) for d in docs)} pages", flush=True)
    by_year = {}
    for d in docs:
        by_year.setdefault(str(d["annee"]), []).append(d)
    host, n_new = socket.gethostname(), 0
    for annee, ydocs in by_year.items():
        rows = []
        nxt = max((int(v[3:]) for (a, _), v in num.items() if a == annee), default=0)
        for d in ydocs:
            if (annee, d["doc_id"]) not in num:
                nxt += 1
                num[(annee, d["doc_id"])] = f"doc{nxt:02d}"
            for p_i, p in enumerate(d["pages"]):
                key = page_key(p)
                u = str(uuid.uuid5(NS, f"{ds}|{key}"))
                if u in done:
                    continue
                rows.append((u, num[(annee, d["doc_id"])], p_i, d, p, key))
        if limit:
            rows = rows[: max(0, limit - n_new)]
        if not rows:
            continue

        def job(t):
            u, doc, p_i, d, p, key = t
            dest = base / annee / doc / f"{u}.jpg"
            try:
                data = _fetch(p)
                w, h = _save(data, dest)
            except Exception as e:  # une page ratée ne bloque pas la carotte
                print(f"[{ds}] ÉCHEC {key} : {e}", flush=True)
                return None
            return {"uuid": u, "famille": fam, "dataset": ds, "annee": annee, "doc": doc, "page": p_i,
                    "doc_id": d["doc_id"], "cote": d.get("cote", ""), "source_url": d.get("source_url", ""),
                    "page_url": key, "width": w, "height": h, "machine": host,
                    "scraped_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}

        with ThreadPoolExecutor(workers) as ex:
            got = [r for r in ex.map(job, rows) if r]
        new = not man.exists()
        with open(man, "a", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            if new:
                w.writeheader()
            w.writerows(got)
        done |= {r["uuid"] for r in got}
        n_new += len(got)
        print(f"[{ds}] {annee} : +{len(got)} images (total {len(done)})", flush=True)
        if limit and n_new >= limit:
            break
    print(f"[{ds}] FINI : {len(done)} images", flush=True)


