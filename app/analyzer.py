"""Turn a website into a list of checks. No AI and no paid API.

Checks carry only an id, a result and numbers. All wording lives in
app/locales, so adding English or derja means adding one file.
"""
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

from .contacts import find_contacts, merge
from .crawler import crawl, key, site_of
from .fetcher import FetchError, Page, fetch, make_client, normalize_url
from .design import design_checks
from .render import look
from .security import page_risks, probe, security_checks

PASS, WARN, FAIL = "pass", "warn", "fail"
POINTS = {PASS: 1.0, WARN: 0.5, FAIL: 0.0}

# Crawlers that feed AI answers and search. Training-only bots are left out:
# blocking those is a legitimate choice, not a visibility problem.
AI_SEARCH_BOTS = ["OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot"]
SOCIAL = ("facebook.com", "instagram.com", "linkedin.com", "tiktok.com", "youtube.com", "x.com", "twitter.com")
ORG_WORDS = ("Organization", "Business", "Store", "Restaurant", "Dentist", "Physician", "Hotel",
             "MedicalClinic", "Attorney", "Corporation", "School", "Agency")
QUESTION_START = re.compile(r"^(comment|pourquoi|quel|quelle|combien|où|quand|qui|est-ce|how|what|why|كيف|لماذا|ما|هل|شنو|وين|قداش)\b", re.I)


@dataclass
class Check:
    id: str
    category: str  # seo | geo | ux | design | security
    status: str
    weight: int
    data: dict = field(default_factory=dict)


ROBOT_CHECK = re.compile(
    r"captcha|user validation|are (you )?(a )?human|not a robot|checking your browser|just a moment|access denied|attention required"
    r"|security check|don.t have permission|request (was |has been )?blocked|unusual traffic|vérif\w+ que vous êtes (un )?humain", re.I)
PARKED = re.compile(r"domain (name )?(is |may be )?(for sale|parked)|buy this domain|domaine (est )?(à vendre|en vente)", re.I)


def not_the_site(html: str) -> str:
    """Error code when a short page is a robot check or a domain for sale, which must never be graded."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "template"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    if len(text.split()) > 200:
        return ""
    return "refused" if ROBOT_CHECK.search(text) else "parked" if PARKED.search(text) else ""


def audit(raw_url: str) -> dict:
    url = normalize_url(raw_url)
    with make_client() as client:
        try:
            page = fetch(client, url)
        except FetchError as exc:
            # Many small sites still have no HTTPS. Report it instead of giving up.
            if "://" in raw_url or exc.code not in ("ssl", "unreachable", "timeout"):
                raise
            page = fetch(client, url.replace("https://", "http://", 1))
        if page.status >= 400:
            raise FetchError("refused" if page.status in (401, 403, 429, 503) else "http_error")
        if "html" not in page.headers.get("content-type", "text/html"):
            raise FetchError("not_html")
        if problem := not_the_site(page.text):
            raise FetchError(problem)

        def optional(path):
            try:
                return fetch(client, urljoin(page.url, path))
            except FetchError:
                return None

        with ThreadPoolExecutor(4) as pool:
            seeing = pool.submit(look, page.url)
            probing = pool.submit(probe, client, page)
            robots, sitemap = pool.map(optional, ["/robots.txt", "/sitemap.xml"])
            others, broken = crawl(client, page, robots, sitemap)
            results = [analyze(page, robots, sitemap)] + [analyze(p, robots) for p in others if not not_the_site(p.text)]
            seen = seeing.result()
            if seen and not_the_site(seen["html"]):
                seen = None
            safety = probing.result()
    return combine(results[0], results[1:], broken, seen, safety)


def schema_items(soup: BeautifulSoup) -> list:
    found = []

    def walk(node):
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            if "@type" in node:
                found.append(node)
            for value in node.values():
                walk(value)

    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            walk(json.loads(tag.string or ""))
        except (ValueError, RecursionError):
            continue
    return found


def types_of(item: dict) -> list:
    value = item.get("@type")
    return [str(v) for v in (value if isinstance(value, list) else [value])]


def analyze(page: Page, robots: Page = None, sitemap: Page = None) -> dict:
    soup = BeautifulSoup(page.text, "html.parser")
    schemas = schema_items(soup)
    schema_types = sorted({t for item in schemas for t in types_of(item)})
    links = [a["href"].strip() for a in soup.find_all("a", href=True)]

    contacts = find_contacts(page.text, schemas)
    risks = page_risks(soup, page.url)
    title = soup.title.get_text(" ", strip=True) if soup.title else ""

    def meta(name, attr="name"):
        tag = soup.find("meta", attrs={attr: re.compile(f"^{re.escape(name)}$", re.I)})
        return (tag.get("content") or "").strip() if tag else ""

    description = meta("description")
    viewport, robots_meta = meta("viewport"), meta("robots").lower()
    og_image, site_name = meta("og:image", "property"), meta("og:site_name", "property")
    canonical = soup.find("link", rel="canonical", href=True)
    icon = soup.find("link", rel=lambda v: v and "icon" in v)
    lang = (soup.html.get("lang") or "").strip() if soup.html else ""

    for tag in soup(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()
    # After the cleanup: images inside <noscript> are lazy-loading duplicates.
    images = soup.find_all("img")
    text = (soup.body or soup).get_text(" ", strip=True)
    words = len(text.split())
    # A logo used as the main heading counts through its alt text.
    h1s = [t for t in ((h.get_text(" ", strip=True) or " ".join(i.get("alt") or "" for i in h.find_all("img")).strip())
                       for h in soup.find_all("h1")) if t]
    headings = [h.get_text(" ", strip=True) for h in soup.find_all(["h2", "h3", "h4", "summary", "dt"])]

    checks = []

    def add(id, category, status, weight, **data):
        checks.append(Check(id, category, status, weight, data))

    def ok(condition, otherwise=FAIL):
        return PASS if condition else otherwise

    # Google
    header_noindex = "noindex" in page.headers.get("x-robots-tag", "").lower()
    add("indexable", "seo", ok("noindex" not in robots_meta and not header_noindex), 12)
    add("https", "seo", ok(page.url.startswith("https://")), 8)
    add("title", "seo", FAIL if not title else ok(15 <= len(title) <= 65, WARN), 10, length=len(title))
    add("description", "seo", FAIL if not description else ok(70 <= len(description) <= 170, WARN), 7, length=len(description))
    add("h1", "seo", FAIL if not h1s else ok(len(h1s) == 1, WARN), 7, count=len(h1s))
    add("content", "seo", PASS if words >= 300 else WARN if words >= 120 else FAIL, 9, count=words)
    add("speed", "seo", PASS if page.seconds < 1 else WARN if page.seconds < 2.5 else FAIL, 5, seconds=round(page.seconds, 1))
    robots_ok = robots is not None and robots.status == 200 and "<html" not in robots.text[:500].lower()
    has_sitemap = (robots_ok and "sitemap:" in robots.text.lower()) or (
        sitemap is not None and sitemap.status == 200 and re.search(r"<(\w+:)?(urlset|sitemapindex)", sitemap.text[:3000])
    )
    add("sitemap", "seo", ok(has_sitemap, WARN), 4)
    add("canonical", "seo", ok(canonical, WARN), 3)
    if images:
        missing = sum(1 for img in images if img.get("alt") is None)
        share = missing / len(images)
        add("image_alt", "seo", PASS if share <= 0.1 else WARN if share <= 0.5 else FAIL, 4, missing=missing, total=len(images))

    # AI answers
    blocked = []
    if robots_ok:
        parser = RobotFileParser()
        parser.parse(robots.text.lstrip("\ufeff").splitlines())
        blocked = [bot for bot in AI_SEARCH_BOTS if not parser.can_fetch(bot, page.url)]
    add("ai_bots", "geo", ok(not blocked), 10, bots=", ".join(blocked))
    add("readable", "geo", PASS if words >= 150 else WARN if words >= 50 else FAIL, 10, count=words)
    is_org = any(word in t for t in schema_types for word in ORG_WORDS)
    add("schema", "geo", PASS if is_org else WARN if schemas else FAIL, 9)
    questions = [h for h in headings if h.endswith(("?", "؟")) or QUESTION_START.match(h)]
    questions += [str(i.get("name") or "") for i in schemas if "Question" in types_of(i)]
    # Same question shown on screen and in the FAQ data counts once.
    questions = list({re.sub(r"\W+", " ", q).strip().lower(): q[:200] for q in questions if q.strip()}.values())
    add("questions", "geo", PASS if len(questions) >= 3 else WARN if questions else FAIL, 7, count=len(questions))
    socials = sorted({s for s in SOCIAL for l in links if re.search(rf"(^|//|\.){re.escape(s)}/", l)})
    add("social_links", "geo", ok(socials, WARN), 4)
    add("identity", "geo", identity(contacts), 6)
    add("lang", "geo", ok(lang, WARN), 3)

    # Visitor experience: only what HTML can prove. Taste needs a person or a vision model.
    add("mobile", "ux", ok("width" in viewport.lower()), 10)
    direct = any(l.lower().startswith(("tel:", "mailto:")) or re.search(r"wa\.me|api\.whatsapp\.com|m\.me/", l) for l in links)
    contact_page = any(re.search(r"contact|rendez|reserv|devis|book", l, re.I) for l in links)
    add("contact", "ux", PASS if direct else WARN if contact_page else FAIL, 9)
    add("share_image", "ux", ok(og_image, WARN), 4)
    add("favicon", "ux", ok(icon, WARN), 2)
    add("placeholder", "ux", ok(not re.search(r"lorem ipsum|your text here|votre texte ici", text, re.I)), 7)
    if images:
        unsized = sum(1 for i in images if not (i.get("width") and i.get("height")) and "aspect-ratio" not in (i.get("style") or ""))
        add("image_size", "ux", ok(unsized / len(images) <= 0.3, WARN), 3, missing=unsized, total=len(images))

    result = [asdict(c) for c in checks]
    return {
        "url": page.url,
        "host": urlsplit(page.url).hostname,
        "scores": {c: score([x for x in checks if x.category == c]) for c in ("seo", "geo", "ux")},
        "total": score(checks),
        "checks": result,
        "facts": {
            "title": title[:300], "description": description[:500], "h1": h1s[0][:300] if h1s else "",
            "site_name": site_name[:120], "lang": lang[:20], "words": words,
            "socials": [l for l in dict.fromkeys(links) if any(s in l for s in socials)][:8],
            "blocked_bots": blocked, "og_image": og_image[:500],
            "canonical": urljoin(page.url, canonical["href"].strip()) if canonical else "",
            "questions": questions[:100], "contacts": contacts, "risks": risks,
            "indexable": "noindex" not in robots_meta and not header_noindex,
        },
    }


def identity(contacts: dict) -> str:
    return [FAIL, WARN, PASS][bool(contacts["phone"]) + bool(contacts["email"])]


BEST_OF_SITE = ("schema", "social_links")
NATURALLY_SHORT = re.compile(r"contact|merci|thank|galerie|gallery|portfolio", re.I)


def combine(home: dict, others: list, broken: list, seen: dict = None, safety: dict = None) -> dict:
    """Add what only shows up across pages, and give credit for good content outside the home page."""
    pages = [home] + others
    checks = {c["id"]: c for c in home["checks"]}

    def in_page(result, id):
        return next(c for c in result["checks"] if c["id"] == id)

    for id in BEST_OF_SITE:
        checks[id].update(max((in_page(p, id) for p in pages), key=lambda c: POINTS[c["status"]]))
    # The browser also sees contacts that the site loads with JavaScript.
    contacts = merge([p["facts"]["contacts"] for p in pages] + ([find_contacts(seen["html"])] if seen else []))
    checks["identity"]["status"] = identity(contacts)
    asked = [in_page(p, "questions") for p in pages]
    # A FAQ repeated in every footer counts once.
    count = len({re.sub(r"\W+", " ", q).strip().lower() for p in pages for q in p["facts"]["questions"]})
    best = max((c["status"] for c in asked), key=POINTS.get)
    checks["questions"].update(status=PASS if count >= 3 else best, data={"count": count})
    home["facts"]["socials"] = home["facts"]["socials"] or next((p["facts"]["socials"] for p in others if p["facts"]["socials"]), [])

    # Pages hidden from Google, or declared as copies of another page, cannot compete in results.
    def counts(page):
        canonical = page["facts"]["canonical"]
        return page["facts"]["indexable"] and (not canonical or key(canonical) == key(page["url"]))

    visible = [p for p in pages if counts(p)]
    titles, descriptions = {}, {}
    for p in visible:
        titles.setdefault(p["facts"]["title"].lower(), []).append(p["url"])
        descriptions.setdefault(p["facts"]["description"].lower(), []).append(p["url"])
    bad_titles = [u for t, urls in titles.items() if not t or len(urls) > 1 for u in urls]
    bad_descriptions = [u for d, urls in descriptions.items() if not d or len(urls) > 1 for u in urls]
    thin = [p["url"] for p in visible if p["facts"]["words"] < 80 and not NATURALLY_SHORT.search(p["url"])]

    def share(id, urls, weight):
        part = len(urls) / len(visible)
        status = PASS if not urls else WARN if part <= 0.3 else FAIL
        return asdict(Check(id, "seo", status, weight, {"count": len(urls), "total": len(visible)}))

    extra = []
    if len(visible) > 1:
        extra = [share("site_titles", bad_titles, 7), share("site_descriptions", bad_descriptions, 4), share("thin_pages", thin, 4)]
    if len(pages) > 1 or broken:
        status = PASS if not broken else WARN if len(broken) < 3 else FAIL
        extra.append(asdict(Check("broken_links", "seo", status, 6, {"count": len(broken)})))
    design = [asdict(Check(id, "design", status, weight, data)) for id, status, weight, data in design_checks(seen)]
    security = [asdict(Check(id, "security", status, weight, data))
                for id, status, weight, data in security_checks([p["facts"]["risks"] for p in pages], safety)]
    all_checks = list(checks.values()) + extra + design + security
    objects = [Check(**c) for c in all_checks]
    return {**home, "checks": all_checks, "total": score(objects),
            "scores": {c: score([x for x in objects if x.category == c]) for c in ("seo", "geo", "ux", "design", "security")},
            "contacts": contacts,
            "shots": {name: seen[name]["shot"] for name in ("mobile", "desktop")} if seen else {},
            "site": {"pages": [{"url": p["url"], "title": p["facts"]["title"], "words": p["facts"]["words"]} for p in pages],
                     "bad_titles": bad_titles, "bad_descriptions": bad_descriptions, "thin": thin, "broken": broken}}


MAX_COMPETITORS = 3


def clean_competitors(raw_url: str, raw_competitors: list) -> list:
    """Normalize, and drop blanks, repeats and the client's own site."""
    kept, sites = [], {site_of(normalize_url(raw_url))}
    for raw in raw_competitors:
        if raw.strip():
            site = site_of(normalize_url(raw))
            if site not in sites:
                sites.add(site)
                kept.append(raw.strip())
    return kept[:MAX_COMPETITORS]


def audit_with_competitors(raw_url: str, competitors: list) -> dict:
    """Every site gets the same analysis. A competitor that fails never blocks the client's report."""
    def summary(raw):
        try:
            r = audit(raw)
        except FetchError as exc:
            return {"host": site_of(normalize_url(raw)), "error": exc.code}
        except Exception:
            logging.getLogger("uvicorn.error").exception("Competitor audit crashed")
            return {"host": site_of(normalize_url(raw)), "error": "internal"}
        return {"host": r["host"], "total": r["total"], "scores": r["scores"], "pages": len(r["site"]["pages"]),
                "contacts": sum(map(bool, r["contacts"].values())),
                "questions": next(c["data"]["count"] for c in r["checks"] if c["id"] == "questions"),
                "passed": [c["id"] for c in r["checks"] if c["status"] == PASS]}

    with ThreadPoolExecutor(1 + MAX_COMPETITORS) as pool:
        rivals = [pool.submit(summary, c) for c in competitors]
        result = audit(raw_url)
        result["competitors"] = [r.result() for r in rivals]
    return result


def gaps(result: dict) -> list:
    """What at least one competitor already does and the client does not. Most common first."""
    found = []
    for check in problems(result):
        hosts = [c["host"] for c in result.get("competitors", []) if check["id"] in c.get("passed", [])]
        if hosts:
            found.append({**check, "hosts": hosts})
    return sorted(found, key=lambda g: -len(g["hosts"]))


def score(checks: list):
    """Score out of 10, like eyesight. 10 only when everything passes. None when nothing was measured."""
    total = sum(c.weight for c in checks)
    if not total:
        return None
    return int(10 * sum(c.weight * POINTS[c.status] for c in checks) / total)


def problems(result: dict) -> list:
    """Worst first: what is lost matters more than which category it is in."""
    found = [c for c in result["checks"] if c["status"] != PASS]
    return sorted(found, key=lambda c: -c["weight"] * (1 - POINTS[c["status"]]))
