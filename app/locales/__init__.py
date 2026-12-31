"""Visioora's three languages.

fr.py is the reference. en.py and tn.py (Tunisian darja, Arabic letters) hold the same names and keys.
pages.py translates the sentences written in the templates.
"""
import re

from markupsafe import Markup

from . import en as _en, fr as _fr, pages, tn as _tn



def tidy(text: str) -> str:
    """French spacing: keep « : ? ! ; % » and « allégez-la » from being split at the end of a line."""
    text = re.sub(r" ([:;?!%»])", "\u00a0\\1", text).replace("« ", "«\u00a0")
    text = re.sub(r"-t-(?=ils?\b|elles?\b|on\b)", "-\u2060t-\u2060", text)
    return re.sub(r"-(la|le|les|ils|elle|il|on|vous)\b", "-\u2060\\1", text)


class Language:
    """The wording of one language, plus the sentences built from a result."""

    def __init__(self, code, name, html, module, sentences):
        self.code, self.name, self.html, self.module, self.sentences = code, name, html, module, sentences
        self.dir = "rtl" if html.startswith("ar") else "ltr"

    def __getattr__(self, name):
        return getattr(self.module, name)

    def tidy(self, text: str) -> str:
        return tidy(text) if self.code == "fr" else text

    def say(self, french: str, **values) -> Markup:
        """A sentence of a template, written there in French. The values are escaped, the sentence is ours."""
        return Markup(self.tidy(self.sentences.get(french, french))).format(**values)

    def count(self, n: int, one: str, many: str) -> Markup:
        """A counted sentence, such as « 3 problèmes ». Arabic also has a form for two, and for eleven and more."""
        forms = self.sentences.get(many, (one, many))
        kind = min(n, 3) - 1 if n <= 10 else 3
        if n == 0:
            kind = -1
        return Markup(self.tidy(forms[min(kind, len(forms) - 1)])).format(n=n)

    def value(self, text):
        """Translate the French words a check puts inside a sentence, such as « texte défilant »."""
        if not isinstance(text, str):
            return text
        text = ", ".join(self.VALUES.get(part, part) for part in text.split(", "))
        # Latin names inside an Arabic sentence keep their own direction.
        return f"\u2068{text}\u2069" if self.dir == "rtl" else text

    def _describe(self, check, texts):
        problem, impact, good, *fix = texts[check["id"]]
        passed = check["status"] == "pass"
        data = {k: self.value(v) for k, v in check["data"].items()}
        return {**check, "title": good if passed else problem, "impact": "" if passed else impact.format(**data)} | ({"fix": fix[0]} if fix else {})

    def describe(self, check: dict) -> dict:
        return self._describe(check, self.CHECKS)

    def describe_poster(self, check: dict) -> dict:
        return self._describe(check, self.POSTER_CHECKS)

    def describe_quiz(self, check: dict) -> dict:
        text = self.QUIZ[check["id"]]
        said, title = text["options"][check["answer"]]
        return {**check, "said": said, "title": title, "impact": text["impact"], "step": text["step"]}

    def verdict(self, total: int) -> str:
        return next(text for least, text in self.SITE_VERDICTS if total >= least)

    def quiz_verdict(self, total: int) -> str:
        return next(text for least, text in self.QUIZ_VERDICTS if total >= least)

    def poster_verdict(self, result: dict) -> str:
        modern, serious = result.get("modern"), any(c["status"] == "fail" for c in result["checks"])
        if modern is not None and modern < 35:
            kind = "crowded"
        elif result["total"] >= 8 and not serious:
            kind = "unread" if result["scores"]["message"] is None else "ready"
        else:
            kind = "fix" if result["total"] >= 5 else "wait"
        texts = self.POSTER_VERDICTS
        return texts[kind].format(before=texts["before"][result.get("use") or "social"])


LANGUAGES = {
    "fr": Language("fr", "Français", "fr", _fr, {}),
    "en": Language("en", "English", "en", _en, pages.EN),
    "tn": Language("tn", "تونسي", "ar-TN", _tn, pages.TN),
}
fr = LANGUAGES["fr"]
