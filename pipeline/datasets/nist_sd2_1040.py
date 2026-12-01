"""NIST SD2 : on lit le ZIP S3 par requêtes Range (central directory + membres tirés), sans tout télécharger."""
import zipfile
from pathlib import PurePosixPath

import common
from plan import P

DATASET = "nist_sd2_1040"
FAMILLE = P[DATASET]["famille"]
ZIP = "https://s3.amazonaws.com/nist-srd/SD2/sd02.zip"
INFO = "https://www.nist.gov/srd/nist-special-database-2"


class _Remote:
    """Fichier distant en lecture seule pour zipfile (Range HTTP, lecture anticipée de 1 Mo)."""

    def __init__(self, url):
        self.url, self.pos, self.buf, self.at = url, 0, b"", 0
        self.size = int(common.S.head(url, timeout=60).headers["Content-Length"])

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = (off, self.pos + off, self.size + off)[whence]
        return self.pos

    def read(self, k=-1):
        k = self.size - self.pos if k is None or k < 0 else min(k, self.size - self.pos)
        if not (self.at <= self.pos and self.pos + k <= self.at + len(self.buf)):
            end = min(self.size, self.pos + max(k, 1 << 20)) - 1
            self.buf = common.get(self.url, headers={"Range": f"bytes={self.pos}-{end}"}).content
            self.at = self.pos
        out = self.buf[self.pos - self.at: self.pos - self.at + k]
        self.pos += len(out)
        return out


def plan(rng):
    p = P[DATASET]
    src = common.ROOT / "_src" / DATASET
    z = zipfile.ZipFile(_Remote(ZIP))
    subs = {}
    for n in sorted(z.namelist()):
        if n.endswith(".png"):
            subs.setdefault(PurePosixPath(n).parent, []).append(n)
    docs = []
    for sub in sorted(rng.sample(sorted(subs), p["k"])):
        pages = []
        for n in subs[sub]:
            f = src / n
            if not f.exists():
                f.parent.mkdir(parents=True, exist_ok=True)
                f.with_suffix(".part").write_bytes(z.read(n))
                f.with_suffix(".part").rename(f)
            pages.append({"file": str(f), "key": n})
        docs.append({"annee": p["debut"], "doc_id": sub.name, "cote": f"SD2 {sub.parent.name}/{sub.name}",
                     "source_url": INFO, "pages": pages})
    return docs
