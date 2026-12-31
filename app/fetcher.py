"""Download public web pages safely.

Visitors choose the URL, so without these guards the server could be used to
reach private machines (SSRF). Every connection, including each redirect, goes
through PublicOnlyBackend, which connects to the exact IP it has checked.
"""
import ipaddress
import socket
import time
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

import httpcore
import httpx

MAX_BYTES = 3_000_000
MAX_REDIRECTS = 5
MAX_SECONDS = 20
USER_AGENT = "Mozilla/5.0 (compatible; VisiooraAudit/1.0)"


class FetchError(Exception):
    """`code` matches a message in the locale files."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def resolve_public(host: str, port: int) -> list:
    """IPs for a host, refused if any of them is private."""
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError) as exc:
        raise FetchError("dns") from exc
    ips = list(dict.fromkeys(info[4][0] for info in infos))
    if not ips or not all(is_public_ip(ip) for ip in ips):
        raise FetchError("blocked")
    return ips


class PublicOnlyBackend(httpcore.NetworkBackend):
    def __init__(self):
        self._real = httpcore.SyncBackend()

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        ips = resolve_public(host, port)
        last_error = None
        for ip in ips:
            try:
                return self._real.connect_tcp(ip, port, timeout, local_address, socket_options)
            except (httpcore.ConnectError, httpcore.ConnectTimeout) as exc:
                last_error = exc
        raise last_error

    def connect_unix_socket(self, *args, **kwargs):
        raise FetchError("blocked")


def is_public_ip(value: str) -> bool:
    ip = ipaddress.ip_address(value.split("%")[0])
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped:
        ip = mapped
    if ip.version == 6 and (ip.sixtofour or ip.teredo or ip in ipaddress.ip_network("64:ff9b::/96")):
        return False
    return ip.is_global and not ip.is_multicast


def normalize_url(raw: str) -> str:
    raw = raw.strip()
    if not raw or len(raw) > 2000 or any(c.isspace() for c in raw):
        raise FetchError("invalid")
    if "://" not in raw:
        raw = "https://" + raw
    try:
        parts = urlsplit(raw)
        port = parts.port
    except ValueError as exc:
        raise FetchError("invalid") from exc
    host = parts.hostname or ""
    if parts.scheme not in ("http", "https") or "." not in host or parts.username:
        raise FetchError("invalid")
    if port not in (None, 80, 443):
        raise FetchError("invalid")
    return parts._replace(fragment="", path=parts.path or "/").geturl()


@dataclass
class Page:
    url: str
    status: int
    text: str
    headers: dict = field(default_factory=dict)
    seconds: float = 0.0
    cookies: list = field(default_factory=list)


def make_client() -> httpx.Client:
    transport = httpx.HTTPTransport()
    transport._pool = httpcore.ConnectionPool(
        ssl_context=httpx.create_ssl_context(), network_backend=PublicOnlyBackend()
    )
    return httpx.Client(
        transport=transport,
        trust_env=False,
        timeout=httpx.Timeout(10, connect=6),
        headers={"User-Agent": USER_AGENT, "Accept-Language": "fr,en;q=0.7,ar;q=0.5"},
    )


def fetch(client: httpx.Client, url: str, max_seconds: float = MAX_SECONDS) -> Page:
    started = time.monotonic()
    try:
        for _ in range(MAX_REDIRECTS + 1):
            url = normalize_url(url)
            hop = time.monotonic()
            with client.stream("GET", url) as response:
                seconds = time.monotonic() - hop
                location = response.headers.get("location")
                if response.is_redirect and location:
                    url = urljoin(url, location)
                    continue
                body = bytearray()
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > MAX_BYTES:
                        raise FetchError("too_big")
                    if time.monotonic() - started > max_seconds:
                        raise FetchError("timeout")
                encoding = response.charset_encoding or "utf-8"
                try:
                    text = bytes(body).decode(encoding, errors="replace")
                except LookupError:
                    text = bytes(body).decode("utf-8", errors="replace")
                return Page(url, response.status_code, text, dict(response.headers), seconds,
                            response.headers.get_list("set-cookie"))
        raise FetchError("redirects")
    except httpx.TimeoutException as exc:
        raise FetchError("timeout") from exc
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        raise FetchError("ssl" if "CERTIFICATE" in str(exc).upper() else "unreachable") from exc
