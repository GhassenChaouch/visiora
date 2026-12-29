"""Passive security checks: only what a normal visit and public DNS reveal.

Never guess private addresses (/.env, /admin, backups), send test payloads or
try passwords here. Anyone can enter any website, so that would be probing
other people's sites without their permission.
"""
import re
import socket
import ssl
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import urljoin, urlsplit

import dns.exception
import dns.resolver
import httpx

from .fetcher import FetchError, fetch, resolve_public

PASS, WARN, FAIL = "pass", "warn", "fail"

# End of security support, from php.net/supported-versions. Older versions are all unsupported.
PHP_END = {(8, 1): date(2025, 12, 31), (8, 2): date(2026, 12, 31), (8, 3): date(2027, 12, 31), (8, 4): date(2028, 12, 31)}
SECOND_LEVEL = {"com", "org", "net", "gov", "ind", "info", "co", "ac", "edu", "gouv", "asso", "nom", "perso", "tourism"}
CMS = re.compile(r"(wordpress|joomla|drupal|prestashop|magento|typo3|woocommerce|elementor)\D*\d", re.I)
SESSION_COOKIE = re.compile(r"sess|auth|^sid$|connect\.sid|logged_in", re.I)
NUMBER = r"(\d+\.\d+(?:\.\d+)?)"


def library(name: str, src: str):
    """Version of a script such as jquery-1.12.4.min.js, jquery@3.7.1/dist/jquery.js or jquery.min.js?ver=3.7.1."""
    file = rf"{name}(?:\.slim|\.bundle)?(?:\.min)?\.js"
    for pattern in (rf"/{name}[-@.]{NUMBER}(?:\.slim|\.bundle)?(?:\.min)?\.js", rf"/{name}(?:js)?[@/]{NUMBER}/(?:[\w.-]+/)*{file}", rf"/{file}\?(?:ver|v)={NUMBER}"):
        found = re.search(pattern, src, re.I)
        if found:
            return tuple(int(n) for n in found.group(1).split("."))
    return None


def page_risks(soup, url: str) -> dict:
    """Read one page. Call before scripts are removed from the soup."""
    mixed, forms, old = [], [], []
    if url.startswith("https://"):
        for tag in soup.find_all(["script", "img", "iframe", "source", "video", "audio"], src=True):
            if tag["src"].strip().lower().startswith("http://"):
                mixed.append(tag["src"].strip()[:200])
        for tag in soup.find_all("link", href=True, rel=lambda v: v and "stylesheet" in v):
            if tag["href"].strip().lower().startswith("http://"):
                mixed.append(tag["href"].strip()[:200])
    for form in soup.find_all("form"):
        target = urljoin(url, (form.get("action") or "").strip())
        if target.startswith("http://") and form.find(["input", "textarea"]):
            forms.append(target[:200])
    for tag in soup.find_all("script", src=True):
        for name, label, risky in (
            ("jquery", "jQuery", lambda v: v < (3, 5)),
            ("bootstrap", "Bootstrap", lambda v: v < (3, 4, 1) or (4,) <= v < (4, 3, 1)),
            ("angular", "AngularJS", lambda v: v < (2,)),
        ):
            version = library(name, tag["src"])
            if version and risky(version):
                old.append(f"{label} {'.'.join(map(str, version))}")
    generator = soup.find("meta", attrs={"name": re.compile("^generator$", re.I)})
    return {"mixed": mixed[:20], "forms": forms[:20], "old": sorted(set(old)),
            "generator": (generator.get("content") or "")[:80] if generator else ""}


def read_headers(page) -> dict:
    h = {k.lower(): v for k, v in page.headers.items()}
    csp = h.get("content-security-policy", "").lower()
    missing = [name for name, there in (
        ("HTTPS imposé (HSTS)", "strict-transport-security" in h),
        ("scripts autorisés (CSP)", csp),
        ("anti-copie dans un cadre", "x-frame-options" in h or "frame-ancestors" in csp),
        ("type de fichier imposé (nosniff)", "nosniff" in h.get("x-content-type-options", "").lower()),
    ) if not there]
    php = re.search(r"PHP/(\d+)\.(\d+)[\d.]*", h.get("x-powered-by", "") + " " + h.get("server", ""))
    session, weak = [], []
    for cookie in page.cookies:
        name, _, rest = cookie.partition("=")
        flags = {part.strip().lower().split("=")[0] for part in rest.split(";")[1:]}
        if SESSION_COOKIE.search(name) and not re.search("csrf|xsrf", name, re.I):
            session.append(name)
            if "httponly" not in flags or (page.url.startswith("https://") and "secure" not in flags):
                weak.append(name[:60])
    return {
        "missing_headers": missing, "session_cookies": len(session), "weak_cookies": weak,
        "versions": [v[:80] for v in (h.get("server", ""), h.get("x-powered-by", "")) if re.search(r"\d+\.\d+", v)],
        "php": [int(php[1]), int(php[2])] if php else None,
    }


def php_unsupported(version, today=None) -> bool:
    version = tuple(version)
    return version < (8, 1) or (version in PHP_END and (today or date.today()) > PHP_END[version])


def certificate_days(host: str):
    for ip in resolve_public(host, 443)[:2]:
        try:
            with socket.create_connection((ip, 443), timeout=6) as raw, \
                    httpx.create_ssl_context().wrap_socket(raw, server_hostname=host) as tls:
                return int((ssl.cert_time_to_seconds(tls.getpeercert()["notAfter"]) - time.time()) / 86400)
        except (OSError, KeyError, ValueError):
            continue
    return None


def email_protection(host: str):
    """'none', 'partial' or 'good'. None when the domain gets no email or cannot be judged."""
    domain = host.lower().removeprefix("www.")
    labels = domain.split(".")
    size = 3 if len(labels) >= 3 and labels[-2] in SECOND_LEVEL else 2
    if len(labels) != size:
        return None  # a subdomain, often on a shared platform that is not the client's
    resolver = dns.resolver.Resolver()
    resolver.lifetime = 5

    def texts(name):
        try:
            return [b"".join(r.strings).decode("utf-8", "replace").lower() for r in resolver.resolve(name, "TXT")]
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            return []

    try:
        try:
            resolver.resolve(domain, "MX")
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            return None
        dmarc = next((t for t in texts(f"_dmarc.{domain}") if t.startswith("v=dmarc1")), "")
        if re.search(r";\s*p\s*=\s*(quarantine|reject)", dmarc):
            return "good"
        return "partial" if dmarc or any(t.startswith("v=spf1") for t in texts(domain)) else "none"
    except dns.exception.DNSException:
        return None


def probe(client, page) -> dict:
    host, https = urlsplit(page.url).hostname, page.url.startswith("https://")

    def quiet(function, *args):
        try:
            return function(*args)
        except (FetchError, OSError):
            return None

    def forced():
        reached = fetch(client, f"http://{host}/", 10)
        if reached.url.startswith("https://"):
            return True
        return False if reached.status < 400 else None  # an error page proves nothing

    with ThreadPoolExecutor(3) as pool:
        redirect = pool.submit(quiet, forced) if https else None
        days = pool.submit(quiet, certificate_days, host) if https else None
        email = pool.submit(quiet, email_protection, host)
        return {**read_headers(page), "https": https, "forces_https": redirect.result() if redirect else False,
                "certificate_days": days.result() if days else None, "email": email.result()}


def security_checks(risks: list, found) -> list:
    """(id, status, weight, data). `risks` holds page_risks() of every visited page."""
    if not found:
        return []
    checks = []
    if found["forces_https"] is not None:
        checks.append(("forces_https", PASS if found["forces_https"] else FAIL, 9, {}))
    days = found["certificate_days"]
    if days is not None:
        checks.append(("certificate", FAIL if days < 4 else WARN if days < 14 else PASS, 6, {"days": days}))

    def union(name):
        return list(dict.fromkeys(item for page in risks for item in page[name]))

    mixed, forms, old = union("mixed"), union("forms"), union("old")
    checks.append(("mixed_content", PASS if not mixed else WARN if len(mixed) < 5 else FAIL, 5, {"count": len(mixed), "examples": mixed[:8]}))
    checks.append(("safe_forms", FAIL if forms else PASS, 9, {"count": len(forms), "examples": forms[:8]}))
    if found["php"] and php_unsupported(found["php"]):
        old = ["PHP " + ".".join(map(str, found["php"]))] + old
    serious = len(old) >= 2 or any(o.startswith("PHP") for o in old)
    checks.append(("old_software", PASS if not old else FAIL if serious else WARN, 8, {"names": ", ".join(old)}))
    if found["session_cookies"]:
        checks.append(("cookies", WARN if found["weak_cookies"] else PASS, 4, {"names": ", ".join(found["weak_cookies"])}))
    missing = found["missing_headers"]
    checks.append(("protections", PASS if not missing else WARN if len(missing) < 4 else FAIL, 5, {"names": ", ".join(missing)}))
    if found["email"]:
        checks.append(("email_spoofing", {"good": PASS, "partial": WARN, "none": FAIL}[found["email"]], 6, {}))
    shown = found["versions"] + [g for g in dict.fromkeys(p["generator"] for p in risks) if CMS.search(g)]
    checks.append(("versions", WARN if shown else PASS, 2, {"names": ", ".join(shown)}))
    return checks
