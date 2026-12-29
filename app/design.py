"""Score the measurements from render.py. Facts only: taste still needs a person."""

PASS, WARN, FAIL = "pass", "warn", "fail"


def level(value, warn, fail):
    return FAIL if value >= fail else WARN if value >= warn else PASS


def design_checks(seen) -> list:
    """(id, status, weight, data) for each design check. Empty when the page could not be opened."""
    if not seen:
        return []
    phone, desk = seen["mobile"], seen["desktop"]
    checks = []

    def percent(part, whole):
        return round(100 * part / whole) if whole else 0

    if phone["chars"] >= 100:
        small = percent(phone["small"], phone["chars"])
        checks.append(("small_text", level(small, 15, 40), 8, {"percent": small, "examples": phone["smallText"]}))
    worst = max(phone, desk, key=lambda s: percent(s["faint"], s["judged"]))
    if worst["judged"] >= 200:
        faint = percent(worst["faint"], worst["judged"])
        checks.append(("contrast", level(faint, 10, 30), 7, {"percent": faint, "examples": worst["faintText"]}))
    checks.append(("overflow", level(phone["overflow"], 9, 40), 8, {"pixels": phone["overflow"]}))
    if phone["taps"] >= 5:
        tiny = percent(phone["tiny"], phone["taps"])
        checks.append(("tap_size", level(tiny, 30, 60), 5, {"percent": tiny}))
    checks.append(("crowded", level(desk["crowd"], 50, 85), 7, {"count": desk["crowd"]}))
    checks.append(("fonts", level(len(desk["fonts"]), 4, 6), 4, {"count": len(desk["fonts"]), "names": ", ".join(desk["fonts"][:8])}))
    checks.append(("colors", level(desk["hues"], 5, 7), 3, {"count": desk["hues"]}))
    if desk["images"]:
        checks.append(("stretched", level(desk["stretched"], 1, 4), 4, {"count": desk["stretched"], "total": desk["images"]}))
        checks.append(("blurry", level(desk["blurry"], 1, 4), 3, {"count": desk["blurry"], "total": desk["images"]}))
    if desk["paragraphs"]:
        checks.append(("long_lines", level(desk["long"], 1, 5), 3, {"count": desk["long"]}))
    checks.append(("dated", level(len(desk["dated"]), 1, 3), 8, {"signs": ", ".join(desk["dated"])}))
    checks.append(("generic", level(len(desk["generic"]), 2, 99), 4, {"signs": ", ".join(desk["generic"])}))
    return checks
