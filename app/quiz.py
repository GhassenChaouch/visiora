"""'Can customers find you?' A short quiz for businesses, with or without a website.

Everything comes from the owner's own answers: nothing is checked online.
The wording lives in locales/fr.py (QUIZ), under the same question and option names.
"""
GOOD, PARTLY, BAD, SKIP = "pass", "warn", "fail", "skip"
POINTS = {GOOD: 1, PARTLY: .5, BAD: 0}

# id: (category, weight, service we can offer, {option: status}). SKIP leaves the question out of the score.
QUESTIONS = {
    "maps": ("find", 3, "seo", {"full": GOOD, "partial": PARTLY, "no": BAD, "unknown": PARTLY, "online": SKIP}),
    "search": ("find", 3, "seo", {"top": GOOD, "far": PARTLY, "no": BAD, "unknown": PARTLY}),
    "website": ("find", 2, "website", {"good": GOOD, "old": PARTLY, "no": BAD}),
    "contact": ("contact", 3, "plan", {"everywhere": GOOD, "some": PARTLY, "no": BAD}),
    "info": ("contact", 2, "plan", {"all": GOOD, "some": PARTLY, "no": BAD}),
    "reply": ("contact", 2, "plan", {"hour": GOOD, "day": PARTLY, "later": BAD}),
    "reviews": ("trust", 3, "seo", {"many": GOOD, "few": PARTLY, "no": BAD}),
    "social": ("trust", 1, "plan", {"week": GOOD, "month": PARTLY, "no": BAD}),
    "posters": ("trust", 2, "poster", {"always": GOOD, "sometimes": PARTLY, "rarely": BAD, "none": SKIP}),
    "brand": ("trust", 1, "poster", {"yes": GOOD, "partly": PARTLY, "no": BAD}),
}


def score(checks: list) -> int | None:
    weight = sum(c["weight"] for c in checks)
    return round(10 * sum(c["weight"] * POINTS[c["status"]] for c in checks) / weight) if weight else None


def grade(answers: dict) -> dict | None:
    """Turn {question: option} into a report, or None when an answer is missing or unknown."""
    if any(answers.get(id) not in options for id, (_, _, _, options) in QUESTIONS.items()):
        return None
    checks = [{"id": id, "category": category, "weight": weight, "service": service,
               "answer": answers[id], "status": options[answers[id]]}
              for id, (category, weight, service, options) in QUESTIONS.items()]
    checks = [c for c in checks if c["status"] != SKIP]
    return {"kind": "quiz", "checks": checks, "total": score(checks),
            "scores": {k: score([c for c in checks if c["category"] == k]) for k in ("find", "contact", "trust")},
            "answers": {id: answers[id] for id in QUESTIONS}}
