# Visioora
Free audit tool for small businesses in Tunisia. It checks a poster, a website or a business's online visibility, gives a score out of 10 and shows what to fix first. In French, English and Tunisian darja.

**[Try the live demo](https://visioora.nicecoast-d4e259fe.spaincentral.azurecontainerapps.io/?lang=en)** (the first page can take a moment to open while the site wakes up)

![Home page: choose to check a poster, a website or your visibility](docs/home.webp)

**Poster check.** Reads the text, looks for a missing contact or price, and compares the style with modern posters.

![Report for a crowded test poster: 2 out of 10, with the hard-to-read text framed](docs/poster-report.webp)

**Visibility check.** Ten questions, for businesses with or without a website.

![Visibility report for a made-up pastry shop: 7 out of 10](docs/visibility-report.webp)

**On a phone, in Tunisian darja, light mode.**

<img src="docs/phone-darja.webp" width="300" alt="Poster page on a phone, in Tunisian darja, written right to left">

The business and the poster in these pictures are made up.

## Run it

Built with Python (FastAPI), Playwright and SQLite.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py
```
- Public site: http://localhost:8000
- Private dashboard: http://localhost:8000/atelier (any username, password in `.env`)
- Tests: `.venv\Scripts\python -m pytest`

`app/crawler.py` visits up to 20 pages per site, `app/analyzer.py` holds the checks and the competitor comparison, `app/locales/fr.py` their wording, `app/fixes.py` the private fixes.
Contacts are stored in `data/visioora.db`. `ml/README.md` is the plan for the poster model.

The design check opens each home page in the installed Chrome or Edge (`app/render.py`, `app/measure.js`, scored in `app/design.py`).
On a server without them, run `.venv\Scripts\python -m playwright install chromium`. Without any browser, the rest still works and Design shows "–".
`app/safeproxy.py` keeps that browser away from private addresses. Screenshots are stored in `data/shots`.

**Test mode:** `VISIOORA_SHOW_ALL=1` in `.env` shows every problem in every report. Remove that line before going online, then restart.

`app/security.py` is passive on purpose: it reads normal pages, headers, the certificate and public DNS. Do not add probing of hidden files or logins,
because visitors can enter websites they do not own.

## Put it online

`Dockerfile` packages the site with its own browser and poster reader. Each push to `main` tests and publishes it (`.github/workflows/package.yml`).
On Azure Container Apps: image `ghcr.io/ghassenchaouch/visioora:latest`, port 8000, 1 CPU, 2 GB of memory, 0 to 1 copies, and these settings:

| Setting | Value | Why |
|---|---|---|
| `VISIOORA_DEMO` | `1` | Full reports straight away, no contact asked for or stored |
| `VISIOORA_BEHIND_PROXY` | `1` | Counts the hourly limit per visitor. Only where the host adds the visitor's address at the end of `X-Forwarded-For`, as Azure does |
| `VISIOORA_PARALLEL_AUDITS` | `2` | Two tests at a time, to stay within the memory |
| `VISIOORA_AUDITS_PER_HOUR` | `30` | Tests per hour for each visitor. People in one office often share an address |
| `VISIOORA_PASSWORD` | a secret | Opens `/atelier`. Without it, the dashboard stays locked |

Reports are erased when the copy stops, so this setup is for a demo, not for real customers.

## Visibility quiz (`/visibilite`)
Ten questions for businesses with or without a website. `app/quiz.py` holds the scoring, `QUIZ` in `app/locales/fr.py` the wording.
It relies on the owner's answers only. The weights are our own judgement, to adjust after showing it to real owners.

## Posters (`/affiche`)
The owner tests a poster before posting or printing it. `app/reader.py` reads the text for free on this machine, and `app/poster.py`
looks for a missing contact or price, tiny or pale text, clutter and file defects. The limits in `poster.py` are judgement calls, to tune on real posters.
`app/style.py` compares each poster with the examples in `ml/data` (see `ml/README.md`) and gives the "style moderne" percentage.
The reader does not know Arabic. Lines it cannot read are never counted as missing information.
On a Linux server, the reader may need the system package `libgl1`.

`app/vision.py` adds an AI opinion on message, style and "looks AI-made" when `.env` contains:
```
ANTHROPIC_API_KEY=...            # from https://platform.claude.com, never commit it
VISIOORA_AI_MODEL=claude-haiku-5-5  # optional and much cheaper, default is claude-opus-5-6
VISIOORA_AI_PER_DAY=20            # optional, daily limit to control the cost
```
Test images: `python examples/make_posters.py`.

## How it works (`/projet`)

A page for recruiters, in French and English: how a poster is judged, the results of the style model and the technologies. The words are in `app/project.py`, the numbers come from `app/style_model.json` and follow each new training.

## Design

Dark mode by default, light mode with the sun/moon button (remembered in the `theme` cookie). Each kind of page has its own colour and object: home is petrol and orange with a magnifier, posters pink with a brush, websites blue with a cursor, visibility green with a map pin. The objects were drawn for Visioora. Colours are at the top of `app/static/style.css`. Font: Figtree, in `app/static/fonts` with its open licence.

`app/static/wait.js` runs the waiting screen while a poster or a website is checked. Without JavaScript the forms still work.

## Languages

French, English and Tunisian darja (Arabic letters, right to left). The switch is remembered in the `langue` cookie, and every form carries the language of its page (`?lang=`), so the report always matches.

- `app/locales/fr.py`, `en.py`, `tn.py`: checks, questions, errors. Same names and keys in the three files.
- `app/locales/pages.py`: the sentences written in the templates, keyed by their French wording.

The tests fail if a translation is missing. The private workshop and the image AI (off for now) speak French only.
