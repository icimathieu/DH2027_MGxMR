"""D-FINE LADaS (régions SegmOnto, 37 classes) sur toutes les pages, rog GPU, venv ~/dh2027/.venv_kraken.
Modèle : ~/dh2027/models/ladas_l.safetensors (D-FINE-L, Zenodo 18715364), chargé par kraken + dfine_kraken.

Sortie brute par page : dfine_out/dfine_data/<famille>/<dataset>/<annee>/<doc>/<uuid>_dfine.json
= toutes les boîtes de score ≥ 0,05 (dfine_kraken coupe à 0,5 dans predict : on refait la même sortie sans ce seuil),
label SegmOnto, niveau (region/line), score, boîte xyxy en pixels de l'image d'origine. Pas de NMS ni de fusion.
Arrêt : touch /data/dh2027/STOP_DFINE. Options : voir post_pero.py.
"""
import hashlib
import json
import os
import time
from pathlib import Path

from post_pero import main

MODEL = Path.home() / "dh2027" / "models" / "ladas_l.safetensors"
SEUIL = 0.05


def charger():
    import torch
    from PIL import Image
    from torchvision.ops import box_convert
    from kraken.configs import SegmentationInferenceConfig
    from kraken.models import load_models

    Image.MAX_IMAGE_PIXELS = None
    net = next(m for m in load_models(MODEL) if "segmentation" in m.model_type)
    net.prepare_for_inference(SegmentationInferenceConfig(accelerator="cpu" if os.environ.get("CPU") else "auto"))
    names = {**{i: ("line", c) for i, c in net.line_map.items()}, **{i: ("region", c) for i, c in net.region_map.items()}}
    sha = hashlib.sha256(MODEL.read_bytes()).hexdigest()

    @torch.inference_mode()
    def run(img, stem):
        t0 = time.time()
        im = Image.open(img).convert("RGB")
        out = net(net._fabric.to_device(net.transforms(im).unsqueeze(0)))
        boxes = box_convert(out["pred_boxes"], in_fmt="cxcywh", out_fmt="xyxy") * net._fabric.to_device(torch.tensor(im.size * 2))
        scores, index = torch.topk(out["pred_logits"].sigmoid().flatten(1), net.user_metadata["num_top_queries"], dim=-1)
        labels, index = index % net.num_classes, index // net.num_classes
        boxes = boxes.gather(1, index.unsqueeze(-1).repeat(1, 1, 4))[0]
        res = [{"label": names.get(l, ("?", str(l)))[1], "niveau": names.get(l, ("?",))[0], "score": round(s, 4),
                "bbox": [round(v, 1) for v in b]}
               for s, l, b in zip(scores[0].tolist(), labels[0].tolist(), boxes.tolist()) if s >= SEUIL]
        Path(f"{stem}_dfine.json").write_text(json.dumps({
            "uuid": img.stem, "model": "D-FINE-L LADaS (Zenodo 18715364)", "sha256": sha,
            "input_size": net.user_metadata["image_size"], "image_size": list(im.size), "seuil": SEUIL,
            "secondes": round(time.time() - t0, 2), "boxes": res}, ensure_ascii=False))
        return f"{len(res)} boîtes, {sum(r['score'] >= 0.5 for r in res)} ≥ 0,5"

    return run


if __name__ == "__main__":
    main("dfine", charger, "_dfine.json")
