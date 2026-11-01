"""Kraken 7.1 : lignes blla (modèle par défaut de kraken) + reconnaissance PP-OCRv6 medium, rog, venv ~/dh2027/.venv_kraken.
Modèle : ~/dh2027/models/ppocrv6_medium.safetensors (Zenodo 21788410). Pages : post_pero.manuscrite.

Sortie brute par page : kraken_out/kraken_data/<famille>/<dataset>/<annee>/<doc>/<uuid>_kraken.alto.xml
(ALTO de kraken : régions et lignes blla, baselines, polygones, ordre de lecture, texte, confiance par glyphe GC).
Arrêt : touch /data/dh2027/STOP_KRAKEN. Options : voir post_pero.py.
"""
import dataclasses
import os
from pathlib import Path

from post_pero import main, manuscrite

RECO = Path.home() / "dh2027" / "models" / "ppocrv6_medium.safetensors"


def charger():
    from PIL import Image
    from kraken import serialization
    from kraken.configs import RecognitionInferenceConfig, SegmentationInferenceConfig
    from kraken.tasks import RecognitionTaskModel, SegmentationTaskModel

    Image.MAX_IMAGE_PIXELS = None
    acc = "cpu" if os.environ.get("CPU") else "auto"
    seg, rec = SegmentationTaskModel.load_model(), RecognitionTaskModel.load_model(RECO)
    scfg = SegmentationInferenceConfig(accelerator=acc)
    rcfg = RecognitionInferenceConfig(accelerator=acc, batch_size=int(os.environ.get("BATCH", 16)))

    def run(img, stem):
        im = Image.open(img)
        segm = seg.predict(im, scfg)
        res = dataclasses.replace(segm, lines=list(rec.predict(im, segm, rcfg)), imagename=img.name)
        Path(f"{stem}_kraken.alto.xml").write_text(serialization.serialize(res, image_size=im.size, template="alto"))
        return f"{len(res.lines)} lignes"

    return run


if __name__ == "__main__":
    main("kraken", charger, "_kraken.alto.xml", filtre=manuscrite)
