"""2 objets, 1 image chacun (wmZoom). Le robots.txt de stadtmuseum.leipzig.de interdit tout robot
(sauf Googlebot) : pas de téléchargement par script. Enregistrer à la main, depuis un navigateur,
les 2 JPEG dans <DH_ROOT>/_manuel/leipzig_steuererklarung/D0010310.jpg et D0010822.jpg."""
from common import ROOT
from plan import P

DATASET = "leipzig_steuererklarung"
FAMILLE = P[DATASET]["famille"]
OBJETS = {"D0010310": 1848, "D0010822": 1849}
DOSSIER = ROOT / "_manuel" / DATASET


def plan(rng):
    docs = []
    for obj, annee in OBJETS.items():
        f = DOSSIER / f"{obj}.jpg"
        if not f.exists():
            print(f"[{DATASET}] manquant : {f} (https://www.stadtmuseum.leipzig.de/DE-MUS-853418/medien/wmZoom={obj})")
            continue
        docs.append({"annee": annee, "doc_id": obj, "cote": f"Stadtgeschichtliches Museum Leipzig {obj}",
                     "source_url": f"https://www.europeana.eu/item/08547/Museu_ProvidedCHO_Stadtgeschichtliches_Museum_Leipzig_{obj}",
                     "pages": [{"file": str(f), "key": f"{DATASET}/{obj}"}]})
    return docs
