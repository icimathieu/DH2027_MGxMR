"""Bouppteckningar privées de la vallée du Kalix (Internet Archive, 1830-1933) : tout (8 documents, ≈ 103 images)."""
from plan import P
from datasets import _ia, _ia_pages

DATASET = "kalix_bouppteckningar"
FAMILLE = P[DATASET]["famille"]


def plan(rng):
    return _ia_pages.tout(_ia.items("collection:HistoriskSkogsexportFrnKalixlvdal AND "
                                    "title:(bouppteckning OR boupteckning OR arvskifte)"))
