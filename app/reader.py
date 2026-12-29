"""Read the text on a poster, for free and on this machine (RapidOCR).

It reads French and English letters, usually without accents. It cannot read Arabic, and decorative
fonts confuse it: such lines come back with known=False, so nobody is told their phone number is
missing because we failed to read it.
"""
import io
import logging
from threading import Lock

import numpy as np
from PIL import Image

log = logging.getLogger("uvicorn.error")
SURE = 0.6
THREADS = None  # None lets the reader use every core; training sets 1 because it runs several readers
_engine, _lock = None, Lock()


def luminance(rgb) -> float:
    c = np.asarray(rgb, dtype=float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(c @ [0.2126, 0.7152, 0.0722])


def contrast(patch: np.ndarray) -> float:
    """Contrast between letters and background (1 to 21), splitting the patch where the two groups differ most."""
    pixels = patch.reshape(-1, 3).astype(float)
    gray = pixels @ [0.299, 0.587, 0.114]
    counts = np.bincount(gray.astype(int), minlength=256).astype(float)
    below, total = np.cumsum(counts), counts.sum()
    mass = np.cumsum(counts * np.arange(256))
    with np.errstate(divide="ignore", invalid="ignore"):
        gap = (mass[-1] * below / total - mass) ** 2 / (below * (total - below))
    cut = int(np.nanargmax(np.where(np.isfinite(gap), gap, 0)))
    dark, light = pixels[gray.astype(int) <= cut], pixels[gray.astype(int) > cut]
    if not len(dark) or not len(light):
        return 1.0
    # The extreme quarter of each group skips the blurred edge of the letters.
    a = luminance(np.median(dark[np.argsort(dark.sum(axis=1))][: max(1, len(dark) // 4)], axis=0))
    b = luminance(np.median(light[np.argsort(-light.sum(axis=1))][: max(1, len(light) // 4)], axis=0))
    return round((max(a, b) + 0.05) / (min(a, b) + 0.05), 1)


def read(jpeg: bytes):
    """Lines of text with their size and contrast, or None when the reader is unavailable."""
    global _engine
    try:
        rgb = np.asarray(Image.open(io.BytesIO(jpeg)).convert("RGB"))
        with _lock:
            if _engine is None:
                from rapidocr_onnxruntime import RapidOCR
                _engine = RapidOCR(text_score=0, **({"intra_op_num_threads": THREADS, "inter_op_num_threads": THREADS} if THREADS else {}))
            found = _engine(rgb[:, :, ::-1])[0] or []
    except Exception:  # a broken reader must never cost the visitor their report
        log.exception("Text reader failed")
        return None
    lines = []
    for corners, text, score in found:
        p, text = np.array(corners, dtype=float), text.strip()
        wide, high = np.linalg.norm(p[1] - p[0]), np.linalg.norm(p[3] - p[0])
        if not text or high < 1:
            continue
        x0, y0 = np.maximum(p.min(axis=0), 0).astype(int)
        x1, y1 = np.ceil(p.max(axis=0)).astype(int)
        patch = rgb[y0:y1, x0:x1]
        if not patch.size:
            continue
        # A long line read as two letters is a script or font we cannot read.
        known = float(score) >= SURE and len(text) >= 0.8 * wide / high
        lines.append({"text": text[:120], "known": bool(known), "height": round(float(high) / rgb.shape[1], 4),
                      "contrast": contrast(patch), "box": [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]})
    return lines
