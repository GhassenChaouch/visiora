"""Visioora web app. Run: python run.py"""
import base64
import json
import logging
import os
import re
import secrets
import sqlite3
import time
from collections import defaultdict, deque
from contextlib import closing
from pathlib import Path
from threading import BoundedSemaphore, Lock
from typing import Literal
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import pass_context
from markupsafe import Markup, escape

from . import analyzer, fixes, poster, project, quiz, vision
from .fetcher import FetchError
from .locales import LANGUAGES, fr

BASE = Path(__file__).parent
DB = Path(os.environ.get("VISIOORA_DB", BASE.parent / "data" / "visioora.db"))
AUDITS_PER_HOUR = int(os.environ.get("VISIOORA_AUDITS_PER_HOUR", "10"))
FREE_PROBLEMS = 3
# For building and testing only: every report shows all its problems. Never set this online.
SHOW_ALL = os.environ.get("VISIOORA_SHOW_ALL") == "1"
# Public portfolio demo: full reports straight away, and no contact is asked for or stored.
DEMO = os.environ.get("VISIOORA_DEMO") == "1"
# Set to 1 only behind a host that adds the visitor's address at the end of X-Forwarded-For (Azure Container Apps does).
BEHIND_PROXY = os.environ.get("VISIOORA_BEHIND_PROXY") == "1"
AI_PER_DAY = int(os.environ.get("VISIOORA_AI_PER_DAY", "20"))
STATUSES = {"new": "Nouveau", "contacted": "Contacté", "won": "Client", "lost": "Perdu"}

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


def language(request: Request) -> dict:
    """What every page needs to speak the visitor's language."""
    L, path = request.state.L, request.url.path
    # A form that failed is shown at an address that cannot be opened again, so the switch leads to its page.
    return {"theme": request.state.theme, "L": L, "t": L.say, "n": L.count, "here": "/site" if path == "/analyse" else path,
            "languages": [("fr", "Français", "fr", "FR"), ("en", "English", "en", "EN"), ("tn", "تونسي", "ar-TN", "تونسي")]}


def waiting(L) -> dict:
    """What to read while a check runs: what we look at, and advice taken from the visibility test."""
    return {"poster": [L.tidy(q) for k, (_, q) in L.POSTER_CATEGORIES.items() if k in ("modern", "message", "read", "image")],
            "site": [L.tidy(q) for _, q in L.CATEGORIES.values()],
            "advice": [L.tidy(L.QUIZ[k]["step"]) for k in ("posters", "reviews", "maps", "reply", "contact", "social", "brand", "info")]}


templates = Jinja2Templates(directory=BASE / "templates", context_processors=[language])


@pass_context
def tidy_filter(context, text: str) -> str:
    return context["L"].tidy(text)


def hue(text) -> Markup:
    """Colour the end of a title: the last word, or the last two when it is very short."""
    start, _, word = re.sub(r" (?=[?!:]$)", "\u00a0", str(escape(text))).rpartition(" ")
    if len(re.sub(r"\W", "", word)) < 4 and " " in start:
        start, _, before = start.rpartition(" ")
        word = f"{before} {word}"
    return Markup(f'{start} <span class="hue">{word}</span>')


templates.env.filters["tidy"] = tidy_filter
templates.env.filters["hue"] = hue
templates.env.globals["designer"] = project.DESIGNER
templates.env.globals["demo"] = lambda: DEMO
basic = HTTPBasic()
running = BoundedSemaphore(int(os.environ.get("VISIOORA_PARALLEL_AUDITS", "3")))
recent, recent_lock = defaultdict(deque), Lock()


def shots_dir() -> Path:
    return DB.parent / "shots"


def db() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript("""
        CREATE TABLE IF NOT EXISTS audits (
            id TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
            host TEXT NOT NULL, total INTEGER NOT NULL, result TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
            audit_id TEXT NOT NULL REFERENCES audits(id),
            whatsapp TEXT NOT NULL, email TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'new');
        CREATE TABLE IF NOT EXISTS ai_calls (created TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    if "wants" not in [c["name"] for c in con.execute("PRAGMA table_info(leads)")]:
        con.execute("ALTER TABLE leads ADD COLUMN wants TEXT NOT NULL DEFAULT ''")
    return con


@app.middleware("http")
async def protect(request: Request, call_next):
    # ?lang= comes from the switch and is remembered. The private pages stay in French.
    asked = request.query_params.get("lang", "")
    tone = request.query_params.get("theme", "")
    request.state.theme = next((x for x in (tone, request.cookies.get("theme")) if x in ("dark", "light")), "dark")
    private = request.url.path.startswith("/atelier")
    request.state.L = L = fr if private else LANGUAGES.get(asked) or LANGUAGES.get(request.cookies.get("langue", "")) or fr
    origin = request.headers.get("origin")
    if request.method == "POST" and origin and urlsplit(origin).netloc != request.headers.get("host"):
        return HTMLResponse("Requête refusée", 403)
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > poster.MAX_BYTES + 100_000:
            return HTMLResponse(L.say("Fichier trop lourd. La limite est de 10 Mo."), 413)
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
    response.headers["X-Content-Type-Options"] = "nosniff"
    if not request.url.path.startswith("/static"):
        response.headers["Vary"] = "Cookie"
        if tone in ("dark", "light"):  # app.js also writes this cookie, so it is not httponly
            response.set_cookie("theme", tone, max_age=365 * 24 * 3600, samesite="lax")
        if asked in LANGUAGES:
            response.set_cookie("langue", asked, max_age=365 * 24 * 3600, samesite="lax")  # app.js writes it too
    # same-origin, not no-referrer: the latter makes browsers send "Origin: null" on forms.
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith(("/rapport", "/atelier")):
        response.headers["X-Robots-Tag"] = "noindex"
        response.headers["Cache-Control"] = "no-store"
    return response


def owner(credentials: HTTPBasicCredentials = Depends(basic)):
    password = os.environ.get("VISIOORA_PASSWORD", "")
    if not password or not secrets.compare_digest(credentials.password.encode(), password.encode()):
        raise HTTPException(401, headers={"WWW-Authenticate": "Basic"})


def visitor(request: Request) -> str:
    """Address used for the hourly limit. Only the last forwarded one is written by the host, the others can be faked."""
    if BEHIND_PROXY and (last := ",".join(request.headers.getlist("x-forwarded-for")).rpartition(",")[2].strip()):
        return last
    return request.client.host if request.client else "?"


def show_all() -> bool:
    return SHOW_ALL or DEMO


def allow_audit(ip: str) -> bool:
    now = time.monotonic()
    with recent_lock:
        for key in [k for k, q in recent.items() if not q or now - q[-1] > 3600]:
            del recent[key]
        queue = recent[ip]
        while queue and now - queue[0] > 3600:
            queue.popleft()
        if len(queue) >= AUDITS_PER_HOUR:
            return False
        queue.append(now)
        return True


def load_audit(con, audit_id: str) -> dict:
    row = con.execute("SELECT * FROM audits WHERE id = ?", (audit_id,)).fetchone()
    if not row:
        raise HTTPException(404)
    return json.loads(row["result"])


def clean_whatsapp(raw: str) -> str:
    """Return digits with country code, or '' if invalid. 8 digits means Tunisia."""
    digits = re.sub(r"\D", "", raw).removeprefix("00")
    if len(digits) == 8:
        digits = "216" + digits
    return digits if 10 <= len(digits) <= 15 else ""


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    L = request.state.L
    tips = [(L.POSTER_CHECKS["reach"][0], L.POSTER_CHECKS["reach"][3]), (L.QUIZ["reviews"]["options"]["few"][1], L.QUIZ["reviews"]["step"]),
            (L.POSTER_CHECKS["style_text"][0], L.POSTER_CHECKS["style_text"][3])]
    return templates.TemplateResponse(request, "home.html", {"question": L.QUIZ["maps"], "tips": tips, "waiting": waiting(L), "ai_on": vision.enabled()})


@app.get("/projet", response_class=HTMLResponse)
def project_page(request: Request):
    """For recruiters, in French and English. A visitor who reads darja sees French here, and darja again elsewhere."""
    if request.state.L.code not in project.WORDS:
        request.state.L = fr
    model = project.numbers(request.state.L.code)
    if not model:
        raise HTTPException(404)
    return templates.TemplateResponse(request, "project.html", {
        "w": project.WORDS[request.state.L.code], "m": model, "github": project.GITHUB, "linkedin": project.LINKEDIN, "emails": project.EMAILS})


@app.get("/site", response_class=HTMLResponse)
def site_page(request: Request):
    L = request.state.L
    return templates.TemplateResponse(request, "site.html", {"waiting": waiting(L), "categories": L.CATEGORIES})


@app.post("/analyse")
def run_audit(request: Request, url: str = Form("", max_length=2000), competitor: list[str] = Form([], max_length=3)):
    L = request.state.L

    def fail(code, status=422):
        return templates.TemplateResponse(
            request, "site.html", {"waiting": waiting(L), "categories": L.CATEGORIES, "error": L.ERRORS[code], "url": url, "competitors": competitor}, status_code=status)

    try:
        analyzer.normalize_url(url)
    except FetchError as exc:
        return fail(exc.code)
    try:
        rivals = analyzer.clean_competitors(url, competitor)
    except FetchError:
        return fail("competitor")
    if not running.acquire(blocking=False):
        return fail("overloaded", 503)
    try:
        if not allow_audit(visitor(request)):
            return fail("busy", 429)
        result = analyzer.audit_with_competitors(url, rivals)
    except FetchError as exc:
        return fail(exc.code)
    except Exception:
        logging.getLogger("uvicorn.error").exception("Audit crashed")
        return fail("internal", 500)
    finally:
        running.release()
    audit_id = secrets.token_urlsafe(16)
    shots = result.pop("shots", {})
    result["has_shots"] = bool(shots)
    for name, data in shots.items():
        shots_dir().mkdir(parents=True, exist_ok=True)
        (shots_dir() / f"{audit_id}-{name}.jpg").write_bytes(base64.b64decode(data))
    with closing(db()) as con, con:
        con.execute("INSERT INTO audits (id, host, total, result) VALUES (?, ?, ?, ?)",
                    (audit_id, result["host"], result["total"], json.dumps(result)))
    return RedirectResponse(f"/rapport/{audit_id}?lang={request.state.L.code}", 303)


def ai_opinion(picture: bytes):
    """Ask the image AI, unless it is off or today's budget is used."""
    if not vision.enabled():
        return None
    with closing(db()) as con, con:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT count(*) FROM ai_calls WHERE created >= date('now')").fetchone()[0] >= AI_PER_DAY:
            logging.getLogger("uvicorn.error").warning("Poster AI: daily limit reached")
            return None
        con.execute("INSERT INTO ai_calls DEFAULT VALUES")
    return vision.opinion(picture)


@app.get("/affiche", response_class=HTMLResponse)
def poster_page(request: Request):
    L = request.state.L
    return templates.TemplateResponse(request, "poster.html", {"waiting": waiting(L), "categories": L.POSTER_CATEGORIES, "uses": L.POSTER_USES, "ai_on": vision.enabled()})


@app.post("/affiche")
def run_poster(request: Request, image: UploadFile = File(None), use: Literal["social", "print"] = Form("social")):
    L = request.state.L

    def fail(code, status=422):
        return templates.TemplateResponse(request, "poster.html", {
            "waiting": waiting(L), "categories": L.POSTER_CATEGORIES, "uses": L.POSTER_USES, "use": use, "ai_on": vision.enabled(), "error": L.ERRORS[code]}, status_code=status)

    if not running.acquire(blocking=False):
        return fail("overloaded", 503)
    try:
        if not allow_audit(visitor(request)):
            return fail("busy", 429)
        data = image.file.read(poster.MAX_BYTES + 1) if image else b""
        result, picture = poster.analyze(data, ai_opinion, use)
    except FetchError as exc:
        return fail(exc.code)
    except Exception:
        logging.getLogger("uvicorn.error").exception("Poster check crashed")
        return fail("internal", 500)
    finally:
        running.release()
    audit_id = secrets.token_urlsafe(16)
    result["host"] = "Affiche : " + ((image.filename or "").replace("\\", "/").split("/")[-1][:60] or "sans nom")
    shots_dir().mkdir(parents=True, exist_ok=True)
    (shots_dir() / f"{audit_id}-poster.jpg").write_bytes(picture)
    with closing(db()) as con, con:
        con.execute("INSERT INTO audits (id, host, total, result) VALUES (?, ?, ?, ?)",
                    (audit_id, result["host"], result["total"], json.dumps(result)))
    return RedirectResponse(f"/rapport/{audit_id}?lang={request.state.L.code}", 303)


def quiz_page(request, answers=None, error="", status=200):
    L = request.state.L
    return templates.TemplateResponse(request, "quiz.html", {
        "questions": L.QUIZ, "categories": L.QUIZ_CATEGORIES, "layout": quiz.QUESTIONS,
        "answers": answers or {}, "error": error}, status_code=status)


@app.get("/visibilite", response_class=HTMLResponse)
def quiz_start(request: Request):
    # The home page asks the first question, so its answer arrives in the address.
    return quiz_page(request, {k: v for k, v in request.query_params.items() if k in fr.QUIZ and v in fr.QUIZ[k]["options"]})


async def quiz_form(request: Request) -> dict:
    return {k: v for k, v in (await request.form()).items() if isinstance(v, str)}


@app.post("/visibilite")
def run_quiz(request: Request, answers: dict = Depends(quiz_form)):
    name, activity = (" ".join(answers.get(k, "").split())[:80] for k in ("name", "activity"))
    result = quiz.grade(answers)
    if not result or not name:
        return quiz_page(request, answers, request.state.L.ERRORS["quiz_missing"], 422)
    if not allow_audit(visitor(request)):
        return quiz_page(request, answers, request.state.L.ERRORS["busy"], 429)
    audit_id = secrets.token_urlsafe(16)
    result |= {"host": f"Visibilité : {name}", "name": name, "activity": activity}
    with closing(db()) as con, con:
        con.execute("INSERT INTO audits (id, host, total, result) VALUES (?, ?, ?, ?)",
                    (audit_id, result["host"], result["total"], json.dumps(result)))
    return RedirectResponse(f"/rapport/{audit_id}?lang={request.state.L.code}", 303)


def render_quiz(request, audit_id, result, unlocked, error, form, status):
    L = request.state.L
    found, everything = [L.describe_quiz(c) for c in analyzer.problems(result)], unlocked or show_all()
    return templates.TemplateResponse(request, "quiz_report.html", {
        "audit_id": audit_id, "r": result, "categories": L.QUIZ_CATEGORIES, "test_mode": show_all(),
        "verdict": L.quiz_verdict(result["total"]),
        "problems": found if everything else found[:FREE_PROBLEMS], "hidden": 0 if everything else max(0, len(found) - FREE_PROBLEMS),
        "passed": [L.describe_quiz(c) for c in result["checks"] if c["status"] == "pass"],
        "unlocked": unlocked, "everything": everything, "error": error, "form": form or {},
    }, status_code=status)


def poster_problems(result: dict, L=fr) -> list:
    """AI remarks first, since they are about the message, then measured defects. Serious ones on top."""
    found = [{"category": "style", "status": "fail" if p["severity"] == "high" else "warn", "title": p["title"], "impact": p["impact"]}
             for p in (result["ai"] or {}).get("problems", [])]
    found += [L.describe_poster(c) for c in analyzer.problems(result)]
    return sorted(found, key=lambda p: p["status"] != "fail")


def render_poster(request, audit_id, result, unlocked, error, form, status, wants, hired):
    L = request.state.L
    found, everything = poster_problems(result, L), unlocked or show_all()
    return templates.TemplateResponse(request, "poster_report.html", {
        "audit_id": audit_id, "r": result, "categories": L.POSTER_CATEGORIES, "test_mode": show_all(),
        "verdict": L.poster_verdict(result), "looks": L.AI_LOOK,
        "wants": wants, "hired": hired,
        "problems": found if everything else found[:FREE_PROBLEMS], "hidden": 0 if everything else max(0, len(found) - FREE_PROBLEMS),
        "passed": [L.describe_poster(c) for c in result["checks"] if c["status"] == "pass"],
        "unlocked": unlocked, "everything": everything, "error": error, "form": form or {},
    }, status_code=status)


def compared(result: dict, L=fr) -> list:
    return [{"title": L.CHECKS[g["id"]][2], "hosts": g["hosts"]} for g in analyzer.gaps(result)]


def render_report(request, audit_id, error="", form=None, status=200, wants=""):
    L = request.state.L
    with closing(db()) as con:
        result = load_audit(con, audit_id)
        asked = [row["wants"] for row in con.execute("SELECT wants FROM leads WHERE audit_id = ?", (audit_id,))]
    unlocked = bool(asked)
    if result.get("kind") == "poster":
        return render_poster(request, audit_id, result, unlocked, error, form, status, wants, "designer" in asked)
    if result.get("kind") == "quiz":
        return render_quiz(request, audit_id, result, unlocked, error, form, status)
    found = [L.describe(c) for c in analyzer.problems(result)]
    passed = [L.describe(c) for c in result["checks"] if c["status"] == "pass"]
    return templates.TemplateResponse(request, "report.html", {
        "audit_id": audit_id, "r": result, "verdict": L.verdict(result["total"]), "categories": L.CATEGORIES,
        "test_mode": show_all(),
        "problems": found if unlocked or show_all() else found[:FREE_PROBLEMS], "hidden": 0 if unlocked or show_all() else max(0, len(found) - FREE_PROBLEMS),
        "contacts": [(label, result["contacts"][kind]) for kind, label in L.CONTACTS.items()] if "contacts" in result else [],
        "gaps": compared(result, L), "failures": L.ERRORS,
        "passed": passed, "unlocked": unlocked, "error": error, "form": form or {},
    }, status_code=status)


@app.get("/rapport/{audit_id}", response_class=HTMLResponse)
def report(request: Request, audit_id: str):
    return render_report(request, audit_id)


@app.get("/rapport/{audit_id}/{name}.jpg")
def screenshot(audit_id: str, name: Literal["mobile", "desktop", "poster"]):
    with closing(db()) as con:
        load_audit(con, audit_id)  # 404 unless this is a real report, so no other file can be reached
    path = shots_dir() / f"{audit_id}-{name}.jpg"
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, media_type="image/jpeg")


@app.post("/rapport/{audit_id}")
def unlock(request: Request, audit_id: str, whatsapp: str = Form("", max_length=40),
           email: str = Form("", max_length=200), consent: str = Form(""),
           wants: Literal["", "designer"] = Form("")):
    if DEMO:
        return RedirectResponse(f"/rapport/{audit_id}?lang={request.state.L.code}", 303)
    phone, mail = clean_whatsapp(whatsapp), email.strip()
    valid_mail = bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", mail))
    form = {"whatsapp": whatsapp, "email": email}
    if (whatsapp.strip() and not phone) or (mail and not valid_mail) or not (phone or mail):
        return render_report(request, audit_id, request.state.L.ERRORS["contact"], form, 422, wants)
    if not consent:
        return render_report(request, audit_id, request.state.L.ERRORS["consent"], form, 422, wants)
    with closing(db()) as con, con:
        load_audit(con, audit_id)
        if not con.execute("SELECT 1 FROM leads WHERE audit_id = ? AND whatsapp = ? AND email = ?",
                           (audit_id, phone, mail)).fetchone():
            con.execute("INSERT INTO leads (audit_id, whatsapp, email, wants) VALUES (?, ?, ?, ?)", (audit_id, phone, mail, wants))
        elif wants:
            con.execute("UPDATE leads SET wants = ? WHERE audit_id = ? AND whatsapp = ? AND email = ?", (wants, audit_id, phone, mail))
    return RedirectResponse(f"/rapport/{audit_id}?lang={request.state.L.code}#problemes", 303)


@app.get("/atelier", response_class=HTMLResponse, dependencies=[Depends(owner)])
def dashboard(request: Request):
    with closing(db()) as con:
        leads = con.execute("""SELECT leads.*, audits.host, audits.total FROM leads
            JOIN audits ON audits.id = leads.audit_id ORDER BY leads.id DESC LIMIT 200""").fetchall()
        audits = con.execute("SELECT id, created, host, total FROM audits ORDER BY rowid DESC LIMIT 50").fetchall()
    return templates.TemplateResponse(request, "dashboard.html", {"leads": leads, "audits": audits, "statuses": STATUSES})


@app.get("/atelier/{audit_id}", response_class=HTMLResponse, dependencies=[Depends(owner)])
def fix_pack(request: Request, audit_id: str):
    with closing(db()) as con:
        result = load_audit(con, audit_id)
    if result.get("kind") == "poster":
        return templates.TemplateResponse(request, "poster_fixes.html", {
            "r": result, "audit_id": audit_id, "uses": fr.POSTER_USES, "problems": poster_problems(result)})
    if result.get("kind") == "quiz":
        found = [fr.describe_quiz(c) for c in analyzer.problems(result)]
        # Services in the order of the problems they solve, worst first.
        offers = [(name, [p for p in found if p["service"] == key])
                  for key, name in ((k, fr.SERVICES[k]) for k in dict.fromkeys(p["service"] for p in found))]
        return templates.TemplateResponse(request, "quiz_fixes.html", {
            "r": result, "audit_id": audit_id, "problems": found, "offers": offers,
            "answers": [(fr.QUIZ[id]["ask"], fr.QUIZ[id]["options"][a][0]) for id, a in result["answers"].items()]})
    prepared = {f["id"]: f for f in fixes.prepare(result)}
    items = [{**fr.describe(c), "fix": prepared[c["id"]]} for c in analyzer.problems(result)]
    return templates.TemplateResponse(request, "fixes.html", {"r": result, "items": items, "audit_id": audit_id, "gaps": compared(result),
        "missing": [label for kind, label in fr.CONTACTS.items() if not result.get("contacts", {kind: "x"})[kind]]})


@app.post("/atelier/lead/{lead_id}", dependencies=[Depends(owner)])
def update_lead(lead_id: int, status: str = Form(...)):
    if status not in STATUSES and status != "delete":
        raise HTTPException(422)
    with closing(db()) as con, con:
        if status == "delete":
            con.execute("DELETE FROM leads WHERE id = ?", (lead_id,))
        else:
            con.execute("UPDATE leads SET status = ? WHERE id = ?", (status, lead_id))
    return RedirectResponse("/atelier", 303)
