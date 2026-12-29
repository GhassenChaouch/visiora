"""Find which ways of reaching the business a page offers."""
import re

from bs4 import BeautifulSoup

KINDS = ("phone", "whatsapp", "email", "address", "hours", "map", "form", "facebook", "instagram")
PHONE = re.compile(r"(?:\+|00)216[\s.\-]?\d{2}[\s.\-]?\d{3}[\s.\-]?\d{3}\b|\b\d{2}[\s.\-]\d{3}[\s.\-]\d{3}\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.I)
ADDRESS = re.compile(r"\b(?:rue|avenue|\d{1,4}[,\s]+(?:av|bd)\.?|boulevard|immeuble|route de|cité|zone industrielle)\s+[\w'’.\- ]{3,50}|(?:شارع|نهج|طريق)\s+[\w ]{3,40}", re.I)
HOURS = re.compile(r"\b(?:[01]?\d|2[0-3])\s?[h:]\s?(?:\d{2})?\s*(?:-|–|à|a|au|to|→)\s*(?:[01]?\d|2[0-4])\s?[h:]\s?(?:\d{2})?|24\s?h?\s?/\s?(?:24|7)", re.I)
MAP = re.compile(r"google\.[a-z.]+/maps|maps\.google|goo\.gl/maps|maps\.app\.goo\.gl|openstreetmap\.org", re.I)
SHARE = re.compile(r"sharer|/share|/dialog|/plugins|intent/", re.I)


def find_contacts(html: str, schemas: list = ()) -> dict:
    """{kind: what was found, or ''}."""
    soup = BeautifulSoup(html, "html.parser")
    links = [a["href"].strip() for a in soup.find_all("a", href=True)]
    frames = [f.get("src") or f.get("data-src") or "" for f in soup.find_all("iframe")]
    address_tag = soup.find("address")
    has_form = any(form.find("textarea") for form in soup.find_all("form"))
    for tag in soup(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)

    def link(*starts):
        return next((l for l in links if l.lower().startswith(starts)), "")

    def match(pattern):
        found = pattern.search(text)
        return found.group(0).strip() if found else ""

    def social(domain):
        return next((l for l in links if re.search(rf"(//|\.){domain}\.com/[^/?#]", l, re.I) and not SHARE.search(l)), "")

    def from_schema(field):
        for item in schemas:
            value = item.get(field)
            if isinstance(value, list) and value:
                value = value[0]
            if isinstance(value, dict):
                value = value.get("streetAddress") or value.get("opens")
            if value and isinstance(value, str):
                return value
        return ""

    protected = any("/cdn-cgi/l/email-protection" in l for l in links) or bool(soup.select_one(".__cf_email__"))
    found = {
        "phone": link("tel:")[4:] or match(PHONE),
        "whatsapp": next((l for l in links if re.search(r"wa\.me/|whatsapp\.com/|^whatsapp:", l, re.I) and "?text=" not in l.split("/")[-1][:6]), ""),
        "email": link("mailto:")[7:].split("?")[0] or match(EMAIL) or ("adresse protégée" if protected else ""),
        "address": match(ADDRESS) or from_schema("address") or (address_tag.get_text(" ", strip=True) if address_tag and re.search(r"\d", address_tag.get_text()) else ""),
        "hours": match(HOURS) or from_schema("openingHours") or from_schema("openingHoursSpecification"),
        "map": "oui" if any(MAP.search(u) for u in links + frames) else "",
        "form": "oui" if has_form else "",
        "facebook": social("facebook"),
        "instagram": social("instagram"),
    }
    return {kind: found[kind][:120] for kind in KINDS}


def merge(pages: list) -> dict:
    return {kind: next((p[kind] for p in pages if p.get(kind)), "") for kind in KINDS}
