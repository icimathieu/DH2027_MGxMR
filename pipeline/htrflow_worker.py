"""HTRflow « Swedish Lion » du Riksarkivet, rog, venv ~/dh2027/.venv_htrflow. Pages : post_pero.manuscrite, datasets suédois seulement.
Régions YOLO26 -> lignes YOLO26 dans les régions -> TrOCR suédois manuscrit -> ordre des lignes (seuils par défaut).

Sortie brute par page : htrflow_out/htrflow_data/<famille>/<dataset>/<annee>/<doc>/<uuid>_htrflow.xml (PAGE XML)
+ <uuid>_htrflow.alto.xml (ALTO), tels que les écrit l'étape Export d'HTRflow.
Arrêt : touch /data/dh2027/STOP_HTRFLOW. Options : voir post_pero.py.
"""
import os
from pathlib import Path

from post_pero import main, manuscrite


def yolo(model):
    return {"step": "Segmentation", "settings": {"model": "yolo", "model_settings": {"model": model, "device": DEVICE}}}


DEVICE = "cpu" if os.environ.get("CPU") else None
CONFIG = {"steps": [
    yolo("Riksarkivet/yolo26s-handwritten-regions-2"),
    yolo("Riksarkivet/yolo26s-handwritten-lines_within_regions-2"),
    {"step": "TextRecognition", "settings": {"model": "TrOCR", "model_settings": {
        "model": "Riksarkivet/trocr-base-handwritten-hist-swe-2", "device": DEVICE},
        "generation_settings": {"batch_size": int(os.environ.get("BATCH", 16))}}},
    {"step": "OrderLines"},
]}


def charger():
    from htrflow.pipeline.pipeline import Pipeline
    from htrflow.serialization import get_serializer
    from htrflow.volume.volume import Collection

    if frac := os.environ.get("CUDA_FRAC"):   # plusieurs processus sur un GPU : plafonner le cache de chacun (sinon OOM)
        import torch
        torch.cuda.set_per_process_memory_fraction(float(frac))
    pipe = Pipeline.from_config(CONFIG)
    sers = [("_htrflow.xml", get_serializer("page")), ("_htrflow.alto.xml", get_serializer("alto"))]   # ALTO = fichier de fin

    def run(img, stem):
        col = pipe.run(Collection([str(img)]))
        for suffixe, ser in sers:
            (doc, _), = ser.serialize_collection(col, processing_steps=pipe.metadata())
            Path(f"{stem}{suffixe}").write_text(doc)
        page = col.pages[0]
        return f"{len(page.traverse(lambda n: n.is_line()))} lignes"

    return run


# modèle suédois : seulement les datasets suédois (décision du 06/11)
SUEDOIS = {"se_mantalslangder", "se_taxeringslangder", "se_bouppteckningar", "kalix_bouppteckningar"}

if __name__ == "__main__":
    main("htrflow", charger, "_htrflow.alto.xml", filtre=lambda p: p.parent.parent.parent.name in SUEDOIS and manuscrite(p))
