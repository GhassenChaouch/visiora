"""Visit a sample of a site's own pages, politely: few at a time, robots.txt
respected, and no links that could change something (cart, logout...)."""
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

from . import fetcher

MAX_PAGES = 20
BUDGET_SECONDS = 25
WORKERS = 4
ROBOT_NAME = "VisiooraAudit"

SKIP = re.compile(
    r"\.(jpe?g|png|gif|webp|avif|svg|ico|pdf|zip|rar|docx?|xlsx?|pptx?|mp[34]|avi|mov|css|js|json|xml|txt|woff2?)$"
    r"|/(wp-admin|wp-login|wp-json|cart|panier|checkout|commande|logout|deconnexion|login|connexion|account|mon-compte|feed|cdn-cgi)(/|\.|$)"
    r"|/page/\d+", re.I)
SKIP_QUERY = re.compile(r"add|remove|delete|action|logout|token|sort|order|filter|share|print|replyto|search|(^|&)s=", re.I)
IMPORTANT = re.compile(r"contact|about|propos|service|faq|question|tarif|prix|produit|product|boutique|shop", re.I)


def site_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def key(url: str) -> tuple:
    """Same key for addresses that are almost always the same page."""
    parts = urlsplit(url)
    return site_of(url), parts.path.rstrip("/"), parts.query


def wanted(url: str, site: str) -> bool:
    try:
        parts = urlsplit(url)
        return (parts.scheme in ("http", "https") and site_of(url) == site
                and not SKIP.search(parts.path) and not SKIP_QUERY.search(parts.query))
    except ValueError:
        return False


def rank(url: str) -> tuple:
    parts = urlsplit(url)
    return not IMPORTANT.search(parts.path), bool(parts.query), parts.path.rstrip("/").count("/")


def section_of(url: str) -> str:
    parts = urlsplit(url)
    path = parts.path.strip("/")
    return f"{path}?" if parts.query else path.rpartition("/")[0]


def spread(waiting: list, taken: Counter) -> list:
    """Best pages first, alternating between sections so 200 products do not hide the rest."""
    order, counts = [], Counter(taken)
    for item in sorted(waiting, key=lambda item: rank(item[0])):
        section = section_of(item[0])
        # Filtered views ("?category=2") usually repeat a page, so they come last.
        turn = counts[section] + (1000 if section.endswith("?") else 0) if section else 0
        order.append((turn, len(order), item))
        counts[section] += 1
    return [item for _, _, item in sorted(order, key=lambda o: o[:2])]


def sitemap_urls(sitemap) -> list:
    if not sitemap or sitemap.status != 200:
        return []
    return [loc.strip() for loc in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", sitemap.text)][:500]


def page_links(page) -> list:
    soup = BeautifulSoup(page.text, "html.parser")
    base_tag = soup.find("base", href=True)
    base = urljoin(page.url, base_tag["href"]) if base_tag else page.url
    found = []
    for a in soup.find_all("a", href=True):
        try:
            found.append(urljoin(base, a["href"].strip()).split("#")[0])
        except ValueError:
            continue
    return list(dict.fromkeys(found))


def crawl(client, home, robots, sitemap, limit: int = MAX_PAGES) -> tuple:
    """Return (pages, broken). `home` is already downloaded and not repeated."""
    site, deadline = site_of(home.url), time.monotonic() + BUDGET_SECONDS
    rules = RobotFileParser()
    rules.parse(robots.text.lstrip("\ufeff").splitlines() if robots and robots.status == 200 else [])
    seen, done, waiting = {key(home.url)}, {key(home.url)}, []
    pages, broken, taken = [], [], Counter()

    def queue(urls, source):
        for url in urls:
            if wanted(url, site) and key(url) not in seen and rules.can_fetch(ROBOT_NAME, url):
                seen.add(key(url))
                waiting.append((url, source))

    def visit(item):
        if time.monotonic() > deadline:
            return item, None
        try:
            return item, fetcher.fetch(client, item[0], max_seconds=8)
        except fetcher.FetchError:
            return item, None

    queue(page_links(home), home.url)
    queue(sitemap_urls(sitemap), "sitemap.xml")
    visits = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        while waiting and visits < limit - 1 and time.monotonic() < deadline:
            waiting[:] = spread(waiting, taken)
            batch, waiting[:] = waiting[:limit - 1 - visits], waiting[limit - 1 - visits:]
            visits += len(batch)
            taken.update(section_of(url) for url, _ in batch)
            for (url, source), page in pool.map(visit, batch):
                if page is None:
                    continue
                if page.status in (404, 410):
                    broken.append({"url": url, "source": source})
                elif (page.status == 200 and site_of(page.url) == site and key(page.url) not in done
                      and "html" in page.headers.get("content-type", "text/html")):
                    done.add(key(page.url))
                    seen.add(key(page.url))
                    pages.append(page)
                    queue(page_links(page), page.url)
    return pages, broken
