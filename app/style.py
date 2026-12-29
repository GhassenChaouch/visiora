"""Does a poster look modern? Compares it with the owner's two example folders.

ml/train_style.py learns from ml/data/human (the style to aim for) and ml/data/ai (the style to avoid)
and writes style_model.json. That file holds a few averages, never the posters themselves.
What it learns is measurable: amount of text, empty space, small details, mix of colours. It does not see beauty.
"""
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

MODEL = Path(__file__).with_name("style_model.json")
FEATURES = ("lines", "text_area", "busy", "calm", "colors")


def measure(picture: bytes, lines: list) -> dict:
    """The five numbers the comparison uses, from the clean copy of a poster and its lines of text."""
    image = Image.open(io.BytesIO(picture)).convert("RGB")
    area = sum(l["box"][2] * l["box"][3] for l in lines) / (image.width * image.height)
    image.thumbnail((400, 400))
    rgb = np.asarray(image, dtype=float)
    gray = rgb @ [0.299, 0.587, 0.114]
    edges = np.maximum(np.abs(np.diff(gray, axis=1))[:-1], np.abs(np.diff(gray, axis=0))[:, :-1]) > 12
    tiles = [t.mean() for row in np.array_split(edges, 16) for t in np.array_split(row, 12, axis=1)]
    hue, vivid, light = np.moveaxis(np.asarray(image.convert("HSV")), 2, 0)
    hues = np.bincount(hue[(vivid > 90) & (light > 60)] // 16, minlength=16).astype(float)
    shares = hues[hues > 0] / max(1, hues.sum())
    return {
        "lines": len(lines),
        "text_area": round(min(1.0, area), 3),
        "busy": round(float(edges.mean()), 3),
        "calm": round(float(np.mean(np.array(tiles) < 0.04)), 3),  # share of the poster with almost nothing in it
        "colors": round(float(np.exp(-(shares * np.log(shares)).sum())) if len(shares) else 1.0, 2),  # how many hues share the poster
    }


def vector(values: dict) -> np.ndarray:
    return np.array([np.log1p(values["lines"]), values["text_area"], values["busy"], values["calm"], values["colors"]])


def load():
    return json.loads(MODEL.read_text(encoding="utf-8")) if MODEL.is_file() else None


def percent(values: dict, model: dict) -> int:
    """0: like the posters to avoid. 100: like the modern ones."""
    x = np.clip((vector(values) - model["mean"]) / model["spread"], -2.5, 2.5)
    return round(100 / (1 + float(np.exp(-(x @ model["weights"] + model["bias"])))))


def compare(values: dict, model: dict) -> list:
    """Checks that say where the poster is far from the modern examples."""
    checks = []
    for id, name, more_is_worse, weight in (("style_text", "lines", True, 9), ("style_space", "calm", False, 8),
                                            ("style_details", "busy", True, 7), ("style_colors", "colors", True, 5)):
        mine, good, limit, bad = values[name], *(model["examples"][name][k] for k in ("good", "limit", "bad"))
        side = 1 if more_is_worse else -1
        status = "pass" if side * (mine - limit) <= 0 else "fail" if side * (mine - bad) >= 0 else "warn"
        shown = (lambda v: round(100 * v)) if name in ("calm", "busy") else round
        checks.append({"id": id, "category": "modern", "status": status, "weight": weight, "data": {"mine": shown(mine), "good": shown(good)}})
    return checks
