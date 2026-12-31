# Online version of Visioora. Settings are explained in README.md, "Put it online".
FROM python:3.10-slim-bookworm

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PLAYWRIGHT_BROWSERS_PATH=/opt/browsers
WORKDIR /srv

# libgl1 and libglib2.0-0 are for the poster reader, libatomic1 for Playwright, tini cleans up after the browser.
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 libgl1 libglib2.0-0 tini && rm -rf /var/lib/apt/lists/*

COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt -c constraints.txt
RUN playwright install --with-deps --only-shell chromium && rm -rf /var/lib/apt/lists/*

COPY app ./app

# The site never runs as root. Reports live in /srv/data and are lost when the container is replaced.
RUN useradd --create-home visioora && mkdir data && chown visioora data
USER visioora

EXPOSE 8000
ENTRYPOINT ["tini", "--"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-server-header"]
