"""Testaments de Poilus (AN, AD78, AD95), 1914-1918 : tout. Doc = 1 testament, toutes ses vues (IIIF huma-num).
Liste des vues = <graphic url> des TEI de l'édition (dépôt GitHub ArchivesNationalesFR/editionTestamentsDePoilus)."""
import io
import re
import tarfile

from common import DELAY, ROOT, get
from plan import P

DATASET = "testaments_poilus"
FAMILLE = P[DATASET]["famille"]
TEI = "https://codeload.github.com/ArchivesNationalesFR/editionTestamentsDePoilus/tar.gz/HEAD"
IIIF = "https://testaments-de-poilus.huma-num.fr/iiif/2"
DELAY["testaments-de-poilus.huma-num.fr"] = 1


def plan(rng):
    cache = ROOT / "_cache" / "testaments_poilus_tei.tar.gz"
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(get(TEI).content)
    docs = []
    with tarfile.open(fileobj=io.BytesIO(cache.read_bytes())) as t:
        for m in sorted(t.getmembers(), key=lambda m: m.name):
            if not re.search(r"/will_.*\.xml$", m.name):
                continue
            x = t.extractfile(m).read().decode()
            y = re.search(r'type="willDate" when="(\d{4})', x)
            wid = m.name.rsplit("/", 1)[1][:-4]
            docs.append({"annee": int(y.group(1)) if y else "sans_date", "doc_id": wid,
                         "cote": f"Testaments de Poilus, {wid}",
                         "source_url": f"https://edition-testaments-de-poilus.huma-num.fr/",
                         "pages": [{"url": f"{IIIF}/{g}/full/full/0/default.jpg"}
                                   for g in re.findall(r'<graphic url="([^"]+)"', x)]})
    return docs
