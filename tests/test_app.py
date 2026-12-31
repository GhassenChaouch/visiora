import base64

import pytest
from fastapi.testclient import TestClient

from app import analyzer, fetcher, fixes, main
from app.fetcher import FetchError, Page, is_public_ip, make_client, normalize_url
from app.locales import LANGUAGES, fr

GOOD = """<html lang="fr"><head><title>Clinique dentaire à Sousse | Exemple</title>
<meta name="viewport" content="width=device-width"><script type="application/ld+json">{"@type":"Dentist"}</script>
</head><body><h1>Dentiste</h1><a href="tel:+21620123456">Appeler</a>
<h2>Combien coûte un détartrage ?</h2>""" + "<p>mot</p>" * 350 + "</body></html>"
BAD = "<html><head><meta name='robots' content='noindex'></head><body>Lorem ipsum <img src=a></body></html>"


def run(html, robots=None):
    return analyzer.analyze(Page("https://exemple.tn/", 200, html), robots and Page("https://exemple.tn/robots.txt", 200, robots))


def status(result, id):
    return next(c["status"] for c in result["checks"] if c["id"] == id)


@pytest.fixture(autouse=True)
def no_browser(monkeypatch):
    monkeypatch.setattr(analyzer, "look", lambda url: None)
    monkeypatch.setattr(analyzer, "probe", lambda client, page: None)
    monkeypatch.setattr(main, "SHOW_ALL", False)


@pytest.fixture
def no_reader(monkeypatch):
    from app import reader
    monkeypatch.setattr(reader, "read", lambda jpeg: None)


SCREEN = {"chars": 1000, "small": 0, "judged": 1000, "faint": 0, "long": 0, "paragraphs": 1, "taps": 10, "tiny": 0, "crowd": 9, "images": 3,
          "stretched": 0, "blurry": 0, "dated": [], "generic": [], "smallText": [], "faintText": [], "overflow": 0, "fonts": ["a"], "hues": 1, "shot": "/9j/"}
UGLY = SCREEN | {"small": 900, "faint": 500, "long": 9, "tiny": 9, "crowd": 200, "stretched": 5, "blurry": 5, "overflow": 300, "hues": 9,
                 "dated": ["a", "b", "c"], "generic": ["a", "b"], "fonts": list("abcdefg"), "smallText": ["<b>petit</b>"]}


SAFE = {"missing_headers": [], "session_cookies": 1, "weak_cookies": [], "versions": [], "php": None, "https": True,
        "forces_https": True, "certificate_days": 60, "email": "good"}
UNSAFE = SAFE | {"missing_headers": list("abcd"), "weak_cookies": ["PHPSESSID"], "versions": ["PHP/5.6"], "php": [5, 6],
                 "forces_https": False, "certificate_days": 1, "email": "none"}


def seen(screen, html=""):
    return {"mobile": screen, "desktop": screen, "html": html}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "t.db")
    monkeypatch.setenv("VISIOORA_PASSWORD", "test-only")
    monkeypatch.setattr(analyzer, "audit", lambda url: run(BAD))
    main.recent.clear()
    return TestClient(main.app)


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.1", "192.168.1.1", "169.254.169.254", "::1", "::ffff:127.0.0.1", "0.0.0.0", "64:ff9b::7f00:1", "fd00::1", "100.64.0.1"])
def test_private_ips_blocked(ip):
    assert not is_public_ip(ip)


def test_public_ip_allowed():
    assert is_public_ip("8.8.8.8")


def test_hostname_pointing_to_private_ip_is_blocked(monkeypatch):
    monkeypatch.setattr(fetcher.socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("127.0.0.1", 80))])
    with make_client() as c, pytest.raises(FetchError) as e:
        fetcher.fetch(c, "http://evil.example/")
    assert e.value.code == "blocked"


@pytest.mark.parametrize("url", ["", "localhost", "ftp://a.tn", "http://a.tn:8080", "http://u:p@a.tn", "a b.tn", "http://[bad", "http://a.tn:99999"])
def test_bad_urls(url):
    with pytest.raises(FetchError):
        normalize_url(url)


def test_good_beats_bad():
    good, bad = run(GOOD), run(BAD)
    assert good["total"] > bad["total"]
    assert status(good, "schema") == "pass" and status(good, "contact") == "pass"
    assert status(bad, "indexable") == "fail" and status(bad, "placeholder") == "fail"
    assert analyzer.problems(bad)[0]["id"] == "indexable"


def test_blocked_ai_bot():
    assert status(run(GOOD, "User-agent: PerplexityBot\nDisallow: /"), "ai_bots") == "fail"
    assert status(run(GOOD, "User-agent: *\nDisallow: /admin"), "ai_bots") == "pass"


def test_every_check_has_wording_and_a_fix():
    result = analyzer.combine(run(BAD.replace("noindex", "all")), [run(BAD.replace("noindex", "all"))], [{"url": "https://exemple.tn/x", "source": "https://exemple.tn/"}], seen(UGLY), UNSAFE)
    assert {c["id"] for c in result["checks"]} == set(fr.CHECKS)
    for c in result["checks"]:
        c["status"] = "fail"
        assert "{" not in fr.describe(c)["impact"]
    assert len(fixes.prepare(result)) == len(fr.CHECKS)


def test_page_content_cannot_escape_schema():
    result = run('<meta property="og:site_name" content="</script><script>x">' + BAD)
    assert fixes.schema(result, result["facts"]["site_name"]).count("</script>") == 1


def test_report_gate_and_dashboard(client):
    page = client.post("/analyse", data={"url": "exemple.tn"})
    path = page.url.path
    assert page.text.count("<article") == 3 and "À COMPLÉTER" not in page.text
    assert client.post(path, data={"whatsapp": "12", "consent": "1"}).status_code == 422
    assert client.post(path, data={"whatsapp": "20 123 456"}).status_code == 422
    full = client.post(path, data={"whatsapp": "20 123 456", "consent": "1"})
    assert full.text.count("<article") > 3 and "À COMPLÉTER" not in full.text
    assert client.get("/atelier").status_code == 401
    assert client.get("/atelier" + path.removeprefix("/rapport")).status_code == 401
    auth = {"Authorization": "Basic " + base64.b64encode(b"x:test-only").decode()}
    assert "wa.me/21620123456" in client.get("/atelier", headers=auth).text
    assert "À COMPLÉTER" in client.get("/atelier" + path.removeprefix("/rapport"), headers=auth).text
    client.post("/atelier/lead/1", data={"status": "delete"}, headers=auth)
    assert "wa.me" not in client.get("/atelier", headers=auth).text


def test_dashboard_closed_without_password(client, monkeypatch):
    monkeypatch.delenv("VISIOORA_PASSWORD")
    assert client.get("/atelier", auth=("x", "")).status_code == 401


def test_cross_site_post_refused(client):
    assert client.post("/analyse", data={"url": "a.tn"}, headers={"Origin": "https://evil.example"}).status_code == 403


def test_rate_limit(client):
    codes = [client.post("/analyse", data={"url": "a.tn"}, follow_redirects=False).status_code for _ in range(main.AUDITS_PER_HOUR + 1)]
    assert codes[-1] == 429 and set(codes[:-1]) == {303}


def test_logo_heading_counts():
    assert status(run('<h1><img src="l.png" alt="Ma marque"></h1>'), "h1") == "pass"
    assert status(run('<h1><img src="l.png"></h1>'), "h1") == "fail"


def test_images_inside_noscript():
    result = run('<img src="a.png" alt="x"><noscript><img src="a.png"></noscript>')
    assert status(result, "image_alt") == "pass"


def test_crash_shows_a_friendly_message(client, monkeypatch):
    def crash(url):
        raise AttributeError("boom")
    monkeypatch.setattr(analyzer, "audit", crash)
    page = client.post("/analyse", data={"url": "a.tn"})
    assert page.status_code == 500 and "notre outil" in page.text and "boom" not in page.text


def fake_site(monkeypatch, pages, robots=""):
    """Serve pages from a dict and record what the crawler asked for."""
    asked = []

    def fetch(client, url, max_seconds=0):
        asked.append(url)
        if url.endswith("/robots.txt"):
            return Page(url, 200, robots, {"content-type": "text/plain"})
        html = pages.get(url)
        return Page(url, 200 if html else 404, html or "", {"content-type": "text/html"})
    monkeypatch.setattr(analyzer, "fetch", fetch)
    monkeypatch.setattr(fetcher, "fetch", fetch)
    return asked


def test_whole_site(monkeypatch):
    home = """<title>Accueil</title><a href="/services">S</a><a href="/contact#x">C</a><a href="/vieux">V</a>
        <a href="/?add-to-cart=3">+</a><a href="/logout">x</a><a href="/prive/a">p</a><a href="/cv.pdf">f</a>
        <a href="https://autre.tn/">a</a><a href="mailto:a@b.tn">m</a>"""
    asked = fake_site(monkeypatch, {
        "https://a.tn/": home,
        "https://a.tn/services": "<title>Accueil</title><h2>Quel prix ?</h2><h2>Quels délais ?</h2><h2>Où êtes-vous ?</h2>",
        "https://a.tn/contact": "<title>Contact</title>Tél 20 123 456, moi@a.tn",
    }, "User-agent: *\nDisallow: /prive")
    r = analyzer.audit("a.tn")
    assert set(asked) == {"https://a.tn" + p for p in ("/", "/robots.txt", "/sitemap.xml", "/services", "/contact", "/vieux")}
    assert len(r["site"]["pages"]) == 3
    assert r["site"]["broken"] == [{"url": "https://a.tn/vieux", "source": "https://a.tn/"}]
    assert sorted(r["site"]["bad_titles"]) == ["https://a.tn/", "https://a.tn/services"]
    assert status(r, "questions") == "pass" and status(r, "identity") == "pass"


def test_crawl_stops_at_limit(monkeypatch):
    links = "".join(f'<a href="/p{i}">x</a>' for i in range(100))
    asked = fake_site(monkeypatch, {"https://a.tn/": links, **{f"https://a.tn/p{i}": links for i in range(100)}})
    assert len(analyzer.audit("a.tn")["site"]["pages"]) == 20
    assert len(asked) == 22  # 20 pages, robots.txt, sitemap.xml


def test_canonical_copies_are_not_duplicates(monkeypatch):
    fake_site(monkeypatch, {"https://a.tn/": '<title>A</title><a href="/copie">x</a>',
                            "https://a.tn/copie": '<title>A</title><link rel="canonical" href="https://a.tn/">'})
    assert analyzer.audit("a.tn")["site"]["bad_titles"] == []


def test_competitors(monkeypatch):
    fake_site(monkeypatch, {"https://a.tn/": BAD, "https://b.tn/": GOOD})
    rivals = analyzer.clean_competitors("a.tn", ["b.tn", "", "https://www.b.tn/x", "a.tn", "mort.tn"])
    assert rivals == ["b.tn", "mort.tn"]
    r = analyzer.audit_with_competitors("a.tn", rivals)
    assert r["competitors"][0]["total"] > r["total"]
    assert r["competitors"][1]["error"] == "http_error"
    assert {"id", "hosts"} <= set(analyzer.gaps(r)[0]) and analyzer.gaps(r)[0]["hosts"] == ["b.tn"]


def test_comparison_report(client, monkeypatch):
    full = {"exemple.tn": analyzer.combine(run(BAD), [], []), "b.tn": analyzer.combine(run(GOOD), [], [])}
    full["b.tn"]["host"] = "b.tn"
    monkeypatch.setattr(analyzer, "audit", lambda url: full[url])
    page = client.post("/analyse", data={"url": "exemple.tn", "competitor": ["b.tn", "", ""]})
    assert "Vous et vos concurrents" in page.text and "Ce qu'ils font déjà" not in page.text
    page = client.post(page.url.path, data={"email": "a@b.tn", "consent": "1"})
    assert "Ce qu'ils font déjà" in page.text


def test_bad_competitor_address(client):
    page = client.post("/analyse", data={"url": "a.tn", "competitor": ["b.tn", "pas une adresse"]})
    assert page.status_code == 422 and "concurrent" in page.text and 'value="b.tn"' in page.text


def test_old_reports_still_open(client):
    path = client.post("/analyse", data={"url": "a.tn"}).url.path
    assert "d&#39;une seule page" in client.get(path).text or "d'une seule page" in client.get(path).text


def test_sample_covers_every_section():
    from collections import Counter
    from app.crawler import spread
    urls = [f"https://a.tn/produits/p{i}" for i in range(50)] + ["https://a.tn/blog/x", "https://a.tn/equipe", "https://a.tn/livraison"]
    first = [u for u, _ in spread([(u, "") for u in urls], Counter())[:6]]
    assert {"https://a.tn/blog/x", "https://a.tn/equipe", "https://a.tn/livraison"} <= set(first)


def test_questions_in_faq_data_count_once():
    faq = """<script type="application/ld+json">{"@type":"FAQPage","mainEntity":[
        {"@type":"Question","name":"Quel prix ?"},{"@type":"Question","name":"Quels délais ?"},{"@type":"Question","name":"Livrez-vous ?"}]}</script>
        <h3>Quel prix ?</h3>"""
    result = analyzer.combine(run(faq), [run(faq)], [])
    check = next(c for c in result["checks"] if c["id"] == "questions")
    assert check["data"]["count"] == 3 and check["status"] == "pass"


def test_design_score():
    nice, ugly = analyzer.combine(run(GOOD), [], [], seen(SCREEN)), analyzer.combine(run(GOOD), [], [], seen(UGLY))
    assert nice["scores"]["design"] == 10 and ugly["scores"]["design"] <= 1 and ugly["total"] < nice["total"]
    assert analyzer.combine(run(GOOD), [], [])["scores"]["design"] is None


def test_contacts():
    from app.contacts import find_contacts
    page = """<a href="tel:+21671000000">x</a><a href="https://wa.me/21620000000">w</a><a href="mailto:a@b.tn?subject=x">m</a>
        12 rue de Marseille, Tunis. Lundi 8h30 - 17h <iframe src="https://www.google.com/maps/embed?x"></iframe>
        <form><textarea></textarea></form><a href="https://www.facebook.com/sharer.php?u=x">s</a><a href="https://instagram.com/moi">i</a>"""
    found = find_contacts(page)
    assert [k for k, v in found.items() if not v] == ["facebook"]
    assert found["email"] == "a@b.tn" and found["phone"] == "+21671000000"
    assert not any(find_contacts("<p>Prix : 12 345 DT, en 2024-2025</p>").values())


def test_contacts_loaded_by_javascript_count():
    empty = run("<div id=root></div>")
    r = analyzer.combine(empty, [], [], seen(SCREEN, '<a href="tel:71000000">x</a> a@b.tn'))
    assert r["contacts"]["phone"] == "71000000" and status(r, "identity") == "pass"


def test_report_shows_design_and_contacts(client, monkeypatch):
    monkeypatch.setattr(analyzer, "audit", lambda url: analyzer.combine(run(GOOD), [], [], seen(UGLY)))
    page = client.post("/analyse", data={"url": "a.tn"})
    assert "Ce que voient vos visiteurs" in page.text and "Manquant" in page.text
    path = page.url.path
    assert client.get(path + "/mobile.jpg").headers["content-type"] == "image/jpeg"
    assert client.get(path + "/other.jpg").status_code == 422
    assert client.get("/rapport/nope/mobile.jpg").status_code == 404
    private = client.get("/atelier" + path.removeprefix("/rapport"), auth=("x", "test-only")).text
    assert "Contacts manquants" in private and "&lt;b&gt;petit" in private


def test_browser_proxy_blocks_private_addresses():
    import socket
    from app import safeproxy
    port = int(safeproxy.start().rsplit(":", 1)[1])
    for request in (b"CONNECT 127.0.0.1:443 HTTP/1.1", b"GET http://localhost/ HTTP/1.1", b"CONNECT 8.8.8.8:22 HTTP/1.1", b"GET http://169.254.169.254/ HTTP/1.1"):
        with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
            s.sendall(request + b"\r\nHost: x\r\n\r\n")
            assert b"403" in s.recv(100)


@pytest.mark.parametrize("html,code", [
    ("<title>Validation request</title><h3>User validation required to continue..</h3>", "refused"),
    ("<p>You don't have permission to access this page</p>", "refused"), ("<p>This domain is for sale</p>", "parked")])
def test_robot_checks_are_never_graded(monkeypatch, html, code):
    fake_site(monkeypatch, {"https://a.tn/": html})
    with pytest.raises(FetchError) as e:
        analyzer.audit("a.tn")
    assert e.value.code == code


def test_normal_pages_are_not_mistaken_for_robot_checks():
    assert analyzer.not_the_site(GOOD + "captcha") == "" and analyzer.not_the_site("<h1>Dentiste</h1>") == ""


def test_delivery_time_is_not_opening_hours():
    from app.contacts import find_contacts
    assert find_contacts("Livraison 24h - 48h")["hours"] == ""
    assert find_contacts("Ouvert 9h à 18h30")["hours"] == "9h à 18h30"
    assert find_contacts("120 kg av. Den klarer")["address"] == ""
    assert find_contacts("15, av. Habib Bourguiba")["address"]


def test_security_score():
    safe, unsafe = analyzer.combine(run(GOOD), [], [], None, SAFE), analyzer.combine(run(GOOD), [], [], None, UNSAFE)
    assert safe["scores"]["security"] == 10 and unsafe["scores"]["security"] <= 4
    assert analyzer.combine(run(GOOD), [], [])["scores"]["security"] is None


def test_page_risks():
    r = run("""<script src="/js/jquery-1.12.4.min.js"></script><script src="/js/jquery-ui-1.12.1.min.js"></script>
        <script src="https://cdn.x/npm/bootstrap@5.3.0/dist/js/bootstrap.min.js"></script><img src="http://a.tn/x.png">
        <form action="http://a.tn/send"><input name="tel"></form>""")["facts"]["risks"]
    assert r["old"] == ["jQuery 1.12.4"] and r["mixed"] == ["http://a.tn/x.png"] and r["forms"] == ["http://a.tn/send"]
    assert run('<script src="/wp-includes/js/jquery/jquery.min.js?ver=3.7.1"></script>')["facts"]["risks"]["old"] == []


def test_headers_and_php():
    from datetime import date
    from app.security import php_unsupported, read_headers
    page = Page("https://a.tn/", 200, "", {"X-Powered-By": "PHP/7.4.33", "Content-Security-Policy": "frame-ancestors 'none'"},
                cookies=["PHPSESSID=x; path=/", "XSRF-TOKEN=y", "sid=z; Secure; HttpOnly"])
    found = read_headers(page)
    assert found["php"] == [7, 4] and found["weak_cookies"] == ["PHPSESSID"] and len(found["missing_headers"]) == 2
    assert php_unsupported((7, 4)) and not php_unsupported((8, 2), date(2026, 12, 25)) and php_unsupported((8, 2), date(2027, 1, 1))


def test_show_all_only_in_test_mode(client, monkeypatch):
    path = client.post("/analyse", data={"url": "a.tn"}).url.path
    normal = client.get(path).text
    monkeypatch.setattr(main, "SHOW_ALL", True)
    everything = client.get(path).text
    assert normal.count("<article") == 3 and "Mode test" not in normal
    assert everything.count("<article") > 3 and "Mode test" in everything and "À COMPLÉTER" not in everything


def test_demo_shows_full_report_and_stores_no_contact(client, monkeypatch):
    monkeypatch.setattr(main, "DEMO", True)
    path = client.post("/analyse", data={"url": "a.tn"}).url.path
    page = client.get(path).text
    assert page.count("<article") > 3 and "Démo" in page and "Mode test" not in page and 'name="whatsapp"' not in page
    assert client.post(path, data={"whatsapp": "20123456", "consent": "1"}).status_code == 200
    assert "20123456" not in client.get("/atelier", auth=("x", "test-only")).text
    assert "Démo" in client.get("/").text and "Demo" in client.get("/?lang=en").text


def test_hourly_limit_behind_a_proxy(client, monkeypatch):
    def check(forwarded):
        return client.post("/analyse", data={"url": "a.tn"}, headers={"X-Forwarded-For": forwarded}, follow_redirects=False).status_code
    monkeypatch.setattr(main, "AUDITS_PER_HOUR", 1)
    monkeypatch.setattr(main, "BEHIND_PROXY", True)
    assert check("1.1.1.1") == 303 and check("2.2.2.2") == 303  # two visitors do not block each other
    assert check("9.9.9.9, 1.1.1.1") == 429  # a made-up first address does not reset the limit
    main.recent.clear()
    monkeypatch.setattr(main, "BEHIND_PROXY", False)
    assert check("1.1.1.1") == 303 and check("2.2.2.2") == 429  # the header is ignored on a normal server


def test_only_real_site_software_counts_as_exposed():
    from app.security import security_checks
    def names(generator):
        risks = run(f'<meta name="generator" content="{generator}">')["facts"]["risks"]
        return next(data["names"] for id, _, _, data in security_checks([risks], SAFE) if id == "versions")
    assert names("WordPress 6.4.2") == "WordPress 6.4.2" and names("Adobe PageMill 2.0 Win") == ""


@pytest.mark.parametrize("url,code,expected", [("https://a.tn/", 200, True), ("http://a.tn/", 200, False), ("http://a.tn/", 403, None)])
def test_forces_https(monkeypatch, url, code, expected):
    from app import security
    monkeypatch.setattr(security, "fetch", lambda *a: Page(url, code, ""))
    monkeypatch.setattr(security, "certificate_days", lambda host: 60)
    monkeypatch.setattr(security, "email_protection", lambda host: None)
    assert security.probe(None, Page("https://a.tn/", 200, ""))["forces_https"] is expected


def picture(size=(1080, 1350), kind="PNG", **save):
    import io
    from PIL import Image, ImageDraw
    image = Image.new("RGB", size, "white")
    ImageDraw.Draw(image).rectangle((100, 100, size[0] - 60, 400), fill="black")
    out = io.BytesIO()
    image.save(out, kind, **save)
    return out.getvalue()


OPINION = {"message_score": 14, "style_score": 3, "ai_look": "high", "ai_evidence": ["Main à six doigts"],
           "problems": [{"title": f"Souci {i} <b>", "impact": "Impact", "severity": "high" if i else "medium"} for i in range(5)],
           "text_errors": ["Quallité -> Qualité"], "missing": ["Téléphone"], "strengths": ["Couleur"], "brief": ["Refaire le titre"]}


@pytest.mark.parametrize("data,code", [(b"", "no_image"), (b"<svg/>", "bad_image"), (b"\x89PNG\r\n\x1a\nxx", "bad_image"), (b"x" * 10_000_001, "image_too_big")], ids=["empty", "svg", "broken", "heavy"])
def test_bad_uploads(data, code):
    from app import poster
    with pytest.raises(FetchError) as e:
        poster.open_image(data)
    assert e.value.code == code


def test_ai_traces():
    from PIL.PngImagePlugin import PngInfo
    from app import poster
    def trace(data):
        return poster.ai_trace(poster.open_image(data), data)["level"]
    info = PngInfo()
    info.add_text("parameters", "a poster\nSteps: 20, Sampler: Euler")
    assert trace(picture()) == ""
    assert trace(picture(pnginfo=info)) == "full"
    assert trace(picture(kind="JPEG", comment=b"compositeWithTrainedAlgorithmicMedia")) == "part"


def test_stored_copy_has_no_metadata():
    import io
    from PIL import Image
    from app import poster
    exif = Image.Exif()
    exif[315] = "Nom du client"
    data = picture(kind="JPEG", exif=exif)
    assert b"Nom du client" in data
    copy = poster.clean_copy(poster.open_image(data))
    assert b"Nom du client" not in copy and not Image.open(io.BytesIO(copy)).getexif()


def test_example_posters_are_told_apart():
    from pathlib import Path
    from app import poster
    folder = Path(__file__).parent.parent / "examples"
    good, bad = (poster.analyze((folder / n).read_bytes(), lambda jpeg: None)[0] for n in ("bonne-affiche.png", "mauvaise-affiche.jpg"))
    assert good["total"] >= 9 and bad["total"] <= 4


def test_poster_report(client, monkeypatch, no_reader):
    from app import vision
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    page = client.post("/affiche", files={"image": ("C:\\x\\promo.png", picture(), "image/png")})
    assert "relire le texte" in page.text and "Allure" not in page.text and "Message" not in page.text
    assert client.get(page.url.path + "/poster.jpg").headers["content-type"] == "image/jpeg"

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(vision, "opinion", lambda jpeg: {**OPINION, "message_score": 10})
    monkeypatch.setattr(main, "AI_PER_DAY", 1)
    page = client.post("/affiche", files={"image": ("promo.png", picture(), "image/png")})
    path = page.url.path
    assert page.text.count("<article") == 3 and "forte impression" in page.text
    assert "Refaire le titre" not in page.text and "Quallité" not in page.text and "Souci 1 &lt;b&gt;" in page.text
    full = client.post(path, data={"email": "a@b.tn", "consent": "1"}).text
    assert "Quallité" in full and "Refaire le titre" not in full
    private = client.get("/atelier" + path.removeprefix("/rapport"), auth=("x", "test-only")).text
    assert "Refaire le titre" in private
    # Second one the same day: over budget, so measurements only.
    assert "aucune trace" in client.post("/affiche", files={"image": ("p.png", picture(), "image/png")}).text
    assert client.post("/affiche").status_code == 422


def test_ai_request_and_answer(monkeypatch):
    import json
    anthropic = pytest.importorskip("anthropic", reason="anthropic is missing or blocked on this computer", exc_type=ImportError)
    import httpx2
    from app import vision
    sent = {}

    def reply(stop, text):
        def handler(request):
            sent.update(body=json.loads(request.content), beta=request.headers.get("anthropic-beta", ""))
            return httpx2.Response(200, json={"id": "msg_1", "type": "message", "role": "assistant", "model": "m", "stop_reason": stop, "stop_sequence": None,
                                              "content": [{"type": "text", "text": text}], "usage": {"input_tokens": 1, "output_tokens": 1}})
        return anthropic.Anthropic(api_key="test", http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handler)))

    monkeypatch.delenv("VISIOORA_AI_MODEL", raising=False)
    found = vision.opinion(b"jpeg", reply("end_turn", json.dumps(OPINION)))
    assert found["message_score"] == 10 and found["ai_look"] == "high"  # 14 is brought back to 10
    body = sent["body"]
    assert body["model"] == "claude-opus-5-6" and body["fallbacks"] == "default" and "server-side-fallback-2026-07-01" in sent["beta"]
    assert body["output_config"]["effort"] == "medium" and body["output_config"]["format"]["type"] == "json_schema"
    assert body["messages"][0]["content"][0]["source"]["media_type"] == "image/jpeg"
    assert vision.opinion(b"jpeg", reply("refusal", "")) is None
    assert vision.opinion(b"jpeg", reply("max_tokens", '{"message_score": 1')) is None
    monkeypatch.setenv("VISIOORA_AI_MODEL", "claude-haiku-5-5")
    vision.opinion(b"jpeg", reply("end_turn", json.dumps(OPINION)))
    assert sent["body"]["model"] == "claude-haiku-5-5" and "fallbacks" not in sent["body"]


def quiz_answers(pick):
    """Choose the first option of every question that has the wanted status."""
    from app import quiz
    return {id: next(o for o, s in q[3].items() if s == pick) for id, q in quiz.QUESTIONS.items()}


def test_quiz_wording_matches_scoring():
    from app import quiz
    assert list(quiz.QUESTIONS) == list(fr.QUIZ)
    for id, (category, _, service, options) in quiz.QUESTIONS.items():
        assert list(options) == list(fr.QUIZ[id]["options"]) and category in fr.QUIZ_CATEGORIES and service in fr.SERVICES
        for option, status_ in options.items():
            assert fr.QUIZ[id]["options"][option][0]
            assert bool(fr.QUIZ[id]["options"][option][1]) == (status_ != "skip")


def test_quiz_scores():
    from app import quiz
    assert [quiz.grade(quiz_answers(s))["total"] for s in ("pass", "warn", "fail")] == [10, 5, 0]
    skipped = quiz.grade(quiz_answers("pass") | {"maps": "online", "posters": "none"})
    assert skipped["total"] == 10 and len(skipped["checks"]) == 8
    assert quiz.grade(quiz_answers("pass") | {"maps": "invented"}) is None
    assert quiz.grade({}) is None


def test_quiz_report(client):
    page = client.post("/visibilite", data=quiz_answers("fail") | {"name": "Chez <b>Ali</b>", "activity": "Café, Sfax"})
    assert page.url.path.startswith("/rapport/") and "Encore 7 problèmes" in page.text
    assert "<b>Ali" not in page.text and page.text.count("Premier pas") == 3
    desk = "/atelier/" + page.url.path.split("/")[-1]
    assert client.get(desk).status_code == 401
    private = client.get(desk, auth=("x", "test-only")).text
    assert "Services à proposer" in private and "Plan marketing" in private and "<b>Ali" not in private
    opened = client.post(page.url.path, data={"whatsapp": "20123456", "consent": "1"})
    assert opened.text.count("Premier pas") == 10 and "Encore" not in opened.text
    assert "Visibilité : Chez" in client.get("/atelier", auth=("x", "test-only")).text


def test_perfect_quiz_has_no_problems(client):
    page = client.post("/visibilite", data=quiz_answers("pass") | {"name": "Ali"})
    assert "Aucun problème trouvé" in page.text and "Parlons de votre visibilité" in page.text
    assert client.get("/atelier/" + page.url.path.split("/")[-1], auth=("x", "test-only")).status_code == 200


def test_quiz_keeps_answers_when_one_is_missing(client):
    answers = quiz_answers("fail") | {"name": "Ali"}
    del answers["reply"]
    page = client.post("/visibilite", data=answers)
    assert page.status_code == 422 and page.text.count("checked") == 9 and page.text.count('class="missing"') == 1
    assert client.post("/visibilite", data=quiz_answers("fail") | {"name": "  "}).status_code == 422
    assert client.get("/visibilite").status_code == 200


def line(text, height=0.05, contrast=9.0, known=True):
    return {"text": text, "known": known, "height": height, "contrast": contrast, "box": [10, 10, 200, 40]}


def poster_status(lines, use="social"):
    from app import poster
    checks, sure = poster.read_checks(lines, use)
    return {c["id"]: c["status"] for c in checks}, sure


@pytest.mark.parametrize("text,found", [
    ("Tel : 98.765.432", True), ("+216 20 123 456", True), ("Reservez:20000 000", True), ("22 33 44 55", True), ("+33 6 12 34 56 78", True),
    ("@boutique.sousse", True), ("www.boutique.tn", True), ("Le 25.12.2026 a 20h", False), ("Promo 25 500 DT", False), ("12/12/2026", False)])
def test_contact_on_poster(text, found):
    assert (poster_status([line(text)])[0]["reach"] == "pass") is found


@pytest.mark.parametrize("text,found", [
    ("18 DT", True), ("25,500dt", True), ("49 TND", True), ("-20%", True), ("30% de réduction", True), ("Entrée libre", True), ("100% coton", False), ("20 123 456", False)])
def test_price_on_poster(text, found):
    assert (poster_status([line(text)])[0]["price"] == "pass") is found


def test_unreadable_text_is_never_called_missing():
    status_, sure = poster_status([line("clC", known=False), line("lm", known=False), line("20 123 456")])
    assert not sure and status_["reach"] == "pass" and "price" not in status_ and "action" not in status_


def test_small_and_pale_text_on_poster():
    lines = [line("Grand titre", 0.12), line("Menu", 0.05), line("Conditions", 0.016), line("Pale", contrast=1.6)]
    assert {k: poster_status(lines)[0][k] for k in ("tiny", "faint", "focus")} == {"tiny": "warn", "faint": "warn", "focus": "pass"}
    assert [bool(l["hard"]) for l in lines] == [False, False, True, True]
    assert poster_status(lines, "print")[0]["tiny_print"] == "pass"
    assert poster_status([line("Mot")] * 4)[0]["focus"] == "warn"
    assert poster_status([])[0] == {"text": "fail"}


def test_poster_page_points_at_hard_text(client, monkeypatch):
    from app import reader
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(reader, "read", lambda jpeg: [line("<b>Conditions", 0.016), line("Pas de contact")])
    page = client.post("/affiche", data={"use": "print"}, files={"image": ("p.png", picture(), "image/png")})
    assert "Nous n'avons pas trouvé de contact" in page.text.replace("&#39;", "'") and "imprimer" in page.text and "<rect" not in page.text
    page = client.post("/affiche", files={"image": ("p.png", picture(), "image/png")})
    assert 'viewBox="0 0 1080 1350" width="368" height="460"' in page.text
    assert page.text.count("<rect") == 1 and "<b>Conditions" not in page.text
    private = client.get("/atelier" + page.url.path.removeprefix("/rapport"), auth=("x", "test-only")).text
    assert "Texte lu" in private and "&lt;b&gt;Conditions" in private and "<b>Conditions" not in private
    assert client.post("/affiche", data={"use": "x"}, files={"image": ("p.png", picture(), "image/png")}).status_code == 422


def test_reader_failure_keeps_the_report():
    from app import reader
    assert reader.read(b"not an image") is None


def test_poster_saved_before_the_new_page_still_opens(client):
    import json
    from contextlib import closing
    old = {"kind": "poster", "host": "Affiche : a", "total": 3, "ai": None, "trace": {"level": "", "source": ""}, "size": [9, 9],
           "scores": {"image": 3, "message": None, "style": None, "authentic": None},
           "checks": [{"id": "busy", "category": "image", "status": "fail", "weight": 7, "data": {"percent": 40}}]}
    with closing(main.db()) as con, con:
        con.execute("INSERT INTO audits (id, host, total, result) VALUES ('old', 'a', 3, ?)", (json.dumps(old),))
    assert client.get("/rapport/old").status_code == 200
    assert client.get("/atelier/old", auth=("x", "test-only")).status_code == 200


def test_hire_a_designer(client, no_reader, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    page = client.post("/affiche", files={"image": ("p.jpg", picture((400, 500)), "image/png")})
    path = page.url.path
    assert 'id="hire"' in page.text and "data-show" not in page.text and "Pour l'améliorer" in page.text
    wrong = client.post(path, data={"wants": "designer", "whatsapp": "12", "consent": "1"})
    assert wrong.status_code == 422 and "data-show" in wrong.text and wrong.text.count('role="alert"') == 1
    # The contact form first, then the pop-up with the same number: one lead, now asking for a designer.
    client.post(path, data={"whatsapp": "20123456", "consent": "1"})
    assert "Veut un designer" not in client.get("/atelier", auth=("x", "test-only")).text
    sent = client.post(path, data={"wants": "designer", "whatsapp": "20 123 456", "consent": "1"})
    desk = client.get("/atelier", auth=("x", "test-only")).text
    assert "Demande envoyée" in sent.text and 'id="hire"' not in sent.text
    assert desk.count("Veut un designer") == 1 and desk.count("wa.me/21620123456") == 1


def test_older_contacts_survive_the_new_column(tmp_path, monkeypatch):
    import sqlite3
    from contextlib import closing
    monkeypatch.setattr(main, "DB", tmp_path / "old.db")
    with closing(sqlite3.connect(main.DB)) as con, con:
        con.execute("CREATE TABLE leads (id INTEGER PRIMARY KEY, created TEXT, audit_id TEXT, whatsapp TEXT, email TEXT, status TEXT)")
        con.execute("INSERT INTO leads VALUES (1, '', 'a', '216', '', 'new')")
    for _ in range(2):
        with closing(main.db()) as con:
            assert [r["wants"] for r in con.execute("SELECT * FROM leads")] == [""]


def test_price_read_in_two_pieces():
    assert poster_status([line("89"), line("DT")])[0]["price"] == "pass"
    assert poster_status([line("100%"), line("DT")])[0]["price"] == "warn"


STYLE = {"mean": [2.8, 0.2, 0.25, 0.2, 2.5], "spread": [0.7, 0.1, 0.1, 0.15, 1.0], "weights": [-1, -0.5, -1, 1, -0.5], "bias": 0.0,
         "examples": {"lines": {"good": 12, "limit": 20, "bad": 33}, "calm": {"good": 0.3, "limit": 0.16, "bad": 0.05},
                      "busy": {"good": 0.2, "limit": 0.28, "bad": 0.32}, "colors": {"good": 2, "limit": 2.9, "bad": 3.5}}}
CROWDED = {"lines": 50, "text_area": 0.4, "busy": 0.4, "calm": 0.01, "colors": 4.5}
MODERN = {"lines": 8, "text_area": 0.1, "busy": 0.15, "calm": 0.4, "colors": 1.5}


def test_style_score_and_criticism():
    from app import style
    assert style.percent(CROWDED, STYLE) < 15 and style.percent(MODERN, STYLE) > 85
    assert {c["status"] for c in style.compare(CROWDED, STYLE)} == {"fail"}
    assert {c["status"] for c in style.compare(MODERN, STYLE)} == {"pass"}
    assert {c["status"] for c in style.compare({"lines": 25, "text_area": 0.2, "busy": 0.3, "calm": 0.1, "colors": 3.2}, STYLE)} == {"warn"}


def test_saved_style_model_points_the_right_way():
    from app import style
    model = style.load()
    assert style.percent(MODERN, model) > 80 and style.percent(CROWDED, model) < 20
    assert all(w < 0 for w in model["weights"][:3]) and model["weights"][3] > 0


def test_crowded_poster_gets_a_bad_grade(client, monkeypatch):
    from app import reader, style
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(reader, "read", lambda jpeg: [line("Reservez 20 123 456 a 18 DT")])
    monkeypatch.setattr(style, "load", lambda: STYLE)
    def report(values):
        monkeypatch.setattr(style, "measure", lambda picture, lines: values)
        return client.post("/affiche", files={"image": ("p.png", picture(), "image/png")}).text
    bad, good = report(CROWDED), report(MODERN)
    grade = lambda page: int(page.split('class="big" dir="ltr"><strong>')[1].split("<")[0])
    assert grade(bad) <= 5 and grade(good) >= 9
    assert "50 lignes de texte" in bad and "chargée à côté" in bad and "%</b> de style moderne" in bad
    assert "style moderne" in good and "chargée à côté" not in good


def test_training_remembers_posters_already_read(tmp_path, monkeypatch, capsys):
    import importlib.util
    from pathlib import Path
    from concurrent.futures import ThreadPoolExecutor
    spec = importlib.util.spec_from_file_location("train_style", Path(__file__).parent.parent / "ml" / "train_style.py")
    train = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(train)
    reads = []
    monkeypatch.setattr(train, "read", lambda p: reads.append(p.name) or (None if p.name == "bad.png" else MODERN))
    monkeypatch.setattr(train, "ProcessPoolExecutor", lambda n, initializer: ThreadPoolExecutor(n))
    paths = [tmp_path / n for n in ("a.png", "b.png", "bad.png")]
    for p in paths:
        p.write_bytes(p.name.encode())
    memory = tmp_path / "m.json"
    assert train.read_all(paths, memory) == [MODERN, MODERN, None] and len(reads) == 3
    reads.clear()
    paths[1].write_bytes(b"changed")
    assert train.read_all(paths, memory) == [MODERN, MODERN, None]
    assert sorted(reads) == ["b.png", "bad.png"]  # unchanged ones are remembered, failures are tried again
    memory.write_text("broken", encoding="utf-8")
    assert train.read_all(paths[:1], memory) == [MODERN]
    assert "1 to read" in capsys.readouterr().out


def test_new_pages(client, monkeypatch):
    home = client.get("/").text
    assert 'action="/affiche?lang=fr"' in home and 'action="/analyse?lang=fr"' in home and "data-theme=\"dark\"" in home and "exemple" not in home.replace("exemple.tn", "")
    assert 'action="/analyse?lang=fr"' in client.get("/site").text
    first = client.get("/visibilite?maps=no&reviews=<b>&x=1").text
    assert first.count("checked") == 1 and "<b>&" not in first
    for name in ("loupe.webp", "brush.webp", "cursor.webp", "pin.webp", "map.svg", "stroke.svg", "wait.js", "fonts/figtree.woff2"):
        assert client.get(f"/static/{name}").status_code == 200


def test_visioora_works_without_the_ai_package(monkeypatch):
    import sys
    from app import vision
    monkeypatch.setitem(sys.modules, "anthropic", None)  # what a missing or blocked package looks like
    assert vision.opinion(b"jpeg") is None


def test_french_spacing():
    from app.locales import tidy
    assert tidy("Lignes : 3 ? « oui »") == "Lignes\u00a0: 3\u00a0? «\u00a0oui\u00a0»"
    assert tidy("Allégez-la <b>") == "Allégez-\u2060la <b>"


@pytest.mark.parametrize("code", ["en", "tn"])
def test_languages_are_complete(code):
    """Same keys, same options and same blanks to fill as in French."""
    import string
    other, names = LANGUAGES[code], [n for n in dir(fr.module) if n.isupper() and n != "VALUES"]

    def same(a, b, where):
        assert type(a) is type(b), where
        if isinstance(a, dict):
            assert list(a) == list(b), where
            for k in a:
                same(a[k], b[k], f"{where}.{k}")
        elif isinstance(a, tuple):
            assert len(a) == len(b), where
            for i, (x, y) in enumerate(zip(a, b)):
                same(x, y, f"{where}.{i}")
        elif isinstance(a, str):
            blanks = lambda text: {f for _, f, _, _ in string.Formatter().parse(text) if f}
            assert bool(a) == bool(b) and blanks(a) == blanks(b), where

    for name in names:
        same(getattr(fr, name), getattr(other, name), name)


def test_every_template_sentence_is_translated():
    import re
    from app.locales import pages
    used = set()
    for path in (main.BASE / "templates").glob("*.html"):
        text = path.read_text(encoding="utf-8")
        used |= set(re.findall(r'\bt\("([^"]+)"', text)) | set(re.findall(r'\bn\([^"]+"[^"]+", "([^"]+)"\)', text))
    used.add("Fichier trop lourd. La limite est de 10 Mo.")  # said by main.py
    assert len(used) > 90 and used == set(pages.EN) == set(pages.TN)


def test_words_from_the_site_checks_are_translated():
    import re
    script = (main.BASE / "measure.js").read_text(encoding="utf-8")
    words = set(re.findall(r'(?:dated|generic)\.push\("([^"]+)"\)', script))
    assert len(words) > 8 and all(words <= set(LANGUAGES[code].VALUES) for code in ("en", "tn"))


def test_language_switch(client):
    page = client.get("/?lang=en").text
    assert '<html lang="en" dir="ltr"' in page and "What do you want to check?" in page
    assert "Does your website" in client.get("/site").text  # remembered
    page = client.get("/affiche?lang=tn").text
    assert 'lang="ar-TN" dir="rtl"' in page and LANGUAGES["tn"].POSTER_USES["print"] in page
    wrong = client.post("/analyse", data={"url": "a.tn", "competitor": ["pas une adresse"]})
    assert LANGUAGES["tn"].ERRORS["competitor"] in wrong.text and 'href="/site?lang=en"' in wrong.text
    assert '<html lang="fr"' in client.get("/atelier", auth=("x", "test-only")).text
    assert '<html lang="ar-TN"' in client.get("/?lang=xx").text
    assert client.get("/?lang=fr").text.count('aria-current="true"') == 1


def test_reports_in_every_language(client, no_reader):
    opened = [client.post("/analyse", data={"url": "a.tn"}).url.path,
              client.post("/visibilite", data=quiz_answers("fail") | {"name": "Ali"}).url.path,
              client.post("/affiche", files={"image": ("p.png", picture(), "image/png")}).url.path]
    for path in opened:
        for code in ("en", "tn"):
            page = client.get(f"{path}?lang={code}")
            assert page.status_code == 200
            for left in ("corriger", "problème", "affiche ", "Voir le"):
                assert left not in page.text, (path, code, left)


def test_report_keeps_the_language_of_its_page(client, no_reader):
    """Another tab in darja must not change the report of a page used in English."""
    sent = {"/analyse": {"data": {"url": "a.tn"}}, "/visibilite": {"data": quiz_answers("fail") | {"name": "Ali"}},
            "/affiche": {"files": {"image": ("p.png", picture(), "image/png")}}}
    for path, body in sent.items():
        client.get("/?lang=tn")
        page = client.post(path + "?lang=en", **body)
        assert '<html lang="en"' in page.text and page.url.path.startswith("/rapport/"), path
        client.get("/?lang=tn")
        full = client.post(page.url.path + "?lang=en", data={"whatsapp": "20123456", "consent": "1"})
        assert '<html lang="en"' in full.text, path


def test_every_form_carries_its_language():
    import re
    for path in (main.BASE / "templates").glob("*.html"):
        for form in re.findall(r"<form.*?</form>", path.read_text(encoding="utf-8"), re.S):
            assert "?lang={{ L.code }}" in form or 'name="lang" value="{{ L.code }}"' in form or 'action="/atelier' in form or 'method="dialog"' in form, path.name


def test_titles_end_in_colour():
    from app.main import hue
    assert hue("Que regardons ?") == 'Que <span class="hue">regardons\u00a0?</span>'
    assert hue("What we look at") == 'What we <span class="hue">look at</span>'
    assert "<b>" not in hue("a <b>word</b>")


def test_project_page_tells_the_truth(client):
    """Its numbers match the saved model, in both languages, and darja comes back on the other pages."""
    from app import project, style
    trained, m = style.load()["trained_on"], project.numbers()
    assert (m["right"], m["human"], m["ai"]) == (trained["right_side_unseen"], trained["human"], trained["ai"])
    assert all(len(p["dots"]) == p["all"] and all(0 <= d["y"] <= p["height"] for d in p["dots"]) for plot in m["plots"] for p in plot.values())
    for code, title in (("fr", "Comment fonctionne Visioora"), ("en", "How Visioora works")):
        page = client.get(f"/projet?lang={code}").text
        assert f'<html lang="{code}"' in page and title in page and project.GITHUB in page and "{" not in page.split("<main")[1]
        assert page.count("<circle") - 1 == 2 * m["all"]  # two sizes of the graph, and the sun of the header
    assert project.DESIGNER in page and project.DESIGNER in client.get("/").text
    client.get("/?lang=tn")
    assert all('class="stack" href="/projet"' in client.get(p).text for p in ("/", "/affiche", "/site", "/visibilite"))
    assert '<html lang="fr"' in client.get("/projet").text and '<html lang="ar-TN"' in client.get("/").text

    def shape(x):
        return {k: shape(v) for k, v in x.items()} if isinstance(x, dict) else [shape(v) for v in x] if isinstance(x, tuple) else bool(x)
    assert shape(project.WORDS["fr"]) == shape(project.WORDS["en"])


def test_dark_is_the_default_and_light_is_remembered(client):
    assert 'data-theme="dark"' in client.get("/").text
    assert 'data-theme="light"' in client.get("/?theme=light").text
    assert 'data-theme="light"' in client.get("/site").text
    assert 'data-theme="light"' in client.get("/?theme=<b>").text


def test_counting_in_darja():
    count = lambda n: LANGUAGES["tn"].count(n, "{n} point déjà en ordre", "{n} points déjà en ordre")
    assert len({str(count(n)).replace(str(n), "#") for n in (1, 2, 5, 12)}) == 4
    assert str(LANGUAGES["en"].count(1, "", "{n} points déjà en ordre")) == "1 thing already in order"
    assert str(fr.count(3, "{n} point déjà en ordre", "{n} points déjà en ordre")) == "3 points déjà en ordre"
