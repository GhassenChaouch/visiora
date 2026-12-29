"""Measure a poster for free: file quality, readability and AI traces left in the file."""
import io
import re
import unicodedata
import warnings

import numpy as np
from PIL import Image, ImageOps

from . import reader, style
from .fetcher import FetchError

PASS, WARN, FAIL = "pass", "warn", "fail"
MAX_BYTES = 10_000_000
MAX_PIXELS = 50_000_000
FORMATS = {"carré": 1, "portrait 4:5": 4 / 5, "portrait 3:4": 3 / 4, "story 9:16": 9 / 16, "paysage 16:9": 16 / 9,
           "lien 1,91:1": 1.91, "A4 portrait": 1 / 2 ** 0.5, "A4 paysage": 2 ** 0.5, "portrait 2:3": 2 / 3, "paysage 3:2": 3 / 2}
GENERATORS = re.compile(r"midjourney|dall[-·. ]?e|stable diffusion|comfyui|automatic1111|adobe firefly|made with google ai|imagen|chatgpt|gpt-image|openai|ideogram|leonardo\.ai|flux\.1|bing image creator", re.I)


def open_image(data: bytes) -> Image.Image:
    """Decode an untrusted upload, or raise FetchError with a message code."""
    if not data:
        raise FetchError("no_image")
    if len(data) > MAX_BYTES:
        raise FetchError("image_too_big")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP"))
            if image.width * image.height > MAX_PIXELS:
                raise FetchError("image_too_big")
            if min(image.size) < 150:
                raise FetchError("image_too_small")
            image.load()
            return image
    except FetchError:
        raise
    except Exception as exc:  # Pillow raises many different types on broken files
        raise FetchError("bad_image") from exc


def ai_trace(image: Image.Image, data: bytes) -> dict:
    """What the file itself says about AI. Finding nothing proves nothing: Facebook and WhatsApp erase it."""
    if b"compositeWithTrainedAlgorithmicMedia" in data:
        return {"level": "part", "source": "déclaration d'origine du fichier"}
    if b"trainedAlgorithmicMedia" in data:
        return {"level": "full", "source": "déclaration d'origine du fichier"}
    notes = {k: v if isinstance(v, str) else v.decode("utf-8", "ignore") for k, v in image.info.items() if isinstance(v, (str, bytes)) and k != "icc_profile"}
    if "Steps:" in notes.get("parameters", "") or ("workflow" in notes and "prompt" in notes):
        return {"level": "full", "source": "réglages d'un générateur d'images"}
    exif = " ".join(str(v) for tag, v in image.getexif().items() if tag in (270, 271, 305, 315))
    found = GENERATORS.search(exif + " " + " ".join(v[:20000] for v in notes.values()))
    return {"level": "full", "source": found.group(0)} if found else {"level": "", "source": ""}


def clean_copy(image: Image.Image, side: int = 1568) -> bytes:
    """Upright JPEG without metadata, so location and personal data are never stored or sent."""
    image = ImageOps.exif_transpose(image)
    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        image = Image.alpha_composite(Image.new("RGBA", image.size, "white"), image)
    image = image.convert("RGB")
    image.thumbnail((side, side), Image.LANCZOS)
    out = io.BytesIO()
    Image.frombytes("RGB", image.size, image.tobytes()).save(out, "JPEG", quality=88)
    return out.getvalue()


def level(value, warn, fail):
    return FAIL if value >= fail else WARN if value >= warn else PASS


def measure(image: Image.Image, use: str = "social") -> list:
    """Checks as dicts, same shape as the website checks."""
    width, height = ImageOps.exif_transpose(image).size
    small = Image.open(io.BytesIO(clean_copy(image, 1000)))
    rgb = np.asarray(small, dtype=np.float32)
    gray = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    checks = []

    def add(id, status, weight, category="image", **data):
        checks.append({"id": id, "category": category, "status": status, "weight": weight, "data": data})

    side = min(width, height)
    enough, least = (1000, 600) if use == "social" else (1650, 1000)  # 1650 px is A4 at 200 dpi
    add("resolution" if use == "social" else "resolution_print", PASS if side >= enough else WARN if side >= least else FAIL, 8, width=width, height=height)
    ratio = width / height
    add("format", PASS if any(abs(ratio / r - 1) < 0.03 for r in FORMATS.values()) else WARN, 4, width=width, height=height)

    tables = getattr(image, "quantization", None)
    if tables:
        add("compression", level(float(np.mean(list(tables.values())[0])), 40, 75), 5)

    # Sharpest tenth of the picture: a blurred background is a choice, a blurred everything is not.
    lap = np.abs(4 * gray[1:-1, 1:-1] - gray[:-2, 1:-1] - gray[2:, 1:-1] - gray[1:-1, :-2] - gray[1:-1, 2:])
    tiles = [t.std() for row in np.array_split(lap, 10) for t in np.array_split(row, 10, axis=1)]
    sharp = float(np.percentile(tiles, 90))
    add("sharpness", PASS if sharp >= 14 else WARN if sharp >= 7 else FAIL, 7)

    low, high = np.percentile(gray, (2, 98))
    add("tones", PASS if high - low >= 130 else WARN if high - low >= 80 else FAIL, 5, "read")

    # Per colour channel: red against green is busy even when both are equally bright.
    gx, gy = np.abs(np.diff(rgb, axis=1)).max(axis=2)[:-1], np.abs(np.diff(rgb, axis=0)).max(axis=2)[:, :-1]
    busy = round(100 * float((np.maximum(gx, gy) > 24).mean()))
    add("busy", level(busy, 22, 34), 7, "read", percent=busy)

    top, bottom = rgb.max(axis=2), rgb.min(axis=2)
    spread = top - bottom
    vivid = (spread > 0.45 * np.maximum(top, 1)) & (top > 70)
    if vivid.any():
        r, g, b = (rgb[..., i][vivid] for i in range(3))
        t, d = top[vivid], spread[vivid]
        hue = np.where(t == r, ((g - b) / d) % 6, np.where(t == g, (b - r) / d + 2, (r - g) / d + 4))
        shares = np.bincount((np.round(hue * 2) % 12).astype(int), minlength=12) / gray.size
        count = int((shares > 0.03).sum())
    else:
        count = 0
    add("palette", level(count, 5, 7), 6, "read", count=count)
    return checks


# Judgement calls, to adjust with real posters. Heights are a share of the poster's width.
SMALLEST = {"social": 0.028, "print": 0.014}  # about 10 px on a phone, 3 mm on A4
PHONE = re.compile(r"(?<!\d)(?:(?:\+|00)?216[ .-]?)?(?:[2-9]\d[ .-]?\d{3}[ .-]?\d{3}|[2-9]\d(?:[ .-]\d{2}){3})(?!\d)|\+\d[\d .-]{7,14}\d")
PRICE = re.compile(r"\d\s*(?:d\.?t\b|tnd|dinars?|€|eur|\$)|\b(?:dt|tnd)\s*\d|(?<!\d)\d{1,2}\s*%|entree\s*(?:gratuite|libre)")
ONLINE = re.compile(r"@\w{3,}|www\.|\.(?:tn|com|net|shop|store)\b|facebook|instagram|tiktok")
ACTION = re.compile(r"command|reserv|appel|contact|ecrivez|visite|venez|rejoign|profite|decouvr|inscri|whatsapp|livraison|telephon|\btel\b|\bbook|\bcall|\border|shop now|en mp\b|inbox")


def plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))


def read_checks(lines: list, use: str) -> tuple:
    """(checks, can we judge the message). Unreadable lines are never held against the poster."""
    checks = []

    def add(id, category, status, weight, **data):
        checks.append({"id": id, "category": category, "status": status, "weight": weight, "data": data})

    if not lines:
        add("text", "message", FAIL, 8)
        return checks, True
    known = [l for l in lines if l["known"]]
    sure = len(known) >= 0.7 * len(lines)
    text = plain("  ".join(l["text"] for l in known))
    # A big price is often read as two pieces, "89" and "DT".
    pieces = [plain(l["text"]).strip(" .") for l in known]
    split_price = any(p in ("dt", "tnd", "d.t") for p in pieces) and any(re.fullmatch(r"\d{1,5}([.,]\d{1,3})?", p) for p in pieces)
    # What we did find counts, even when other lines are unreadable. What we did not find counts only when we could read.
    for id, ok, status, weight in (("reach", PHONE.search(text) or ONLINE.search(text), FAIL, 10),
                                   ("price", PRICE.search(text) or split_price, WARN, 5), ("action", ACTION.search(text), WARN, 3)):
        if ok or sure:
            add(id, "message", PASS if ok else status, weight)

    def worst(faulty):
        return FAIL if len(faulty) >= 0.4 * len(lines) else WARN if faulty else PASS

    def quote(faulty):
        return next((l["text"][:40] for l in faulty if l["known"]), "")

    tiny = [l for l in lines if l["height"] < SMALLEST[use]]
    faint = [l for l in lines if l["contrast"] < 2.5]
    for l in lines:
        l["hard"] = l in tiny or l in faint
    add("tiny" if use == "social" else "tiny_print", "read", worst(tiny), 7, count=len(tiny), sample=quote(tiny))
    add("faint", "read", worst(faint), 7, count=len(faint), sample=quote(faint))
    letters = sum(len(l["text"]) for l in known)
    if sure:
        add("wordy", "read", level(letters, 300, 600), 9, words=round(letters / 6))
    if len(lines) >= 4:
        heights = sorted(l["height"] for l in lines)
        add("focus", "read", PASS if heights[-1] >= 1.5 * heights[len(heights) // 4] else WARN, 5)
    return checks, sure


def analyze(data: bytes, opinion_of, use: str = "social") -> tuple:
    """(result, clean image). `opinion_of(jpeg)` returns the image AI's opinion, or None."""
    image = open_image(data)
    picture = clean_copy(image)
    checks, lines, ai = measure(image, use), reader.read(picture), opinion_of(picture)
    sure = False
    if lines is not None:
        found, sure = read_checks(lines, use)
        # The image AI judges the message better, in Arabic too, so its remarks replace ours.
        checks += [c for c in found if not (ai and c["category"] == "message")]
    # The comparison with the example folders replaces the simpler checks on the same subjects.
    model, modern = style.load(), None
    if lines and model:
        values = style.measure(picture, lines)
        modern = style.percent(values, model)
        checks = [c for c in checks if c["id"] not in ("wordy", "busy", "palette")] + style.compare(values, model)
    points = {PASS: 1, WARN: 0.5, FAIL: 0}

    def score(category):
        mine = [c for c in checks if c["category"] == category]
        return int(10 * sum(c["weight"] * points[c["status"]] for c in mine) / sum(c["weight"] for c in mine)) if mine else None

    scores = {"modern": None if modern is None else round(modern / 10), "message": score("message") if sure else None, "read": score("read"), "image": score("image"), "style": None, "authentic": None}
    if ai:
        scores |= {"message": ai["message_score"], "style": ai["style_score"], "authentic": {"low": 10, "medium": 5, "high": 2}[ai["ai_look"]]}
    # Style decides most of the grade: that is what the example folders are for.
    weights = {"modern": 6, "message": 2, "read": 2, "image": 1, "style": 3, "authentic": 1}
    known = {k: v for k, v in scores.items() if v is not None}
    return {
        "kind": "poster", "use": use, "checks": checks, "scores": scores, "ai": ai, "trace": ai_trace(image, data),
        "total": int(sum(v * weights[k] for k, v in known.items()) / sum(weights[k] for k in known)),
        "size": list(ImageOps.exif_transpose(image).size), "shown": list(Image.open(io.BytesIO(picture)).size),
        "lines": lines, "readable": sure, "modern": modern,
    }, picture
