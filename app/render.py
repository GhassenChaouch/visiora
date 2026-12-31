"""Open a page in a real browser and measure what visitors see.

look() starts this file as a separate process, so a hostile or broken page
can be stopped at any time without touching the web server.
"""
import base64
import json
import logging
import os
import subprocess
import sys
from pathlib import Path
from threading import BoundedSemaphore

MAX_SECONDS = 45
SCREENS = {
    "mobile": {"viewport": {"width": 390, "height": 780}, "is_mobile": True, "has_touch": True, "device_scale_factor": 1.5},
    "desktop": {"viewport": {"width": 1366, "height": 800}},
}
browsers = BoundedSemaphore(2)
log = logging.getLogger("uvicorn.error")


def look(url: str):
    """Measurements and screenshots, or None when the page cannot be opened."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("VISIOORA_", "ANTHROPIC_"))}
    env["PYTHONIOENCODING"] = "utf-8"
    with browsers:
        process = subprocess.Popen([sys.executable, "-m", "app.render", url], cwd=Path(__file__).parent.parent, env=env,
                                   stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            out, err = process.communicate(timeout=MAX_SECONDS)
        except subprocess.TimeoutExpired:
            stop(process)
            log.warning("Design check timed out")
            return None
    if process.returncode:
        log.warning("Design check failed: %s", err.decode("utf-8", "replace").strip()[-300:])
        return None
    try:
        return json.loads(out)
    except ValueError:
        return None


def stop(process):
    """End the process and the browser it started."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True)
    else:
        process.kill()
    process.communicate()


def open_browser(p, proxy):
    options = {"proxy": {"server": proxy}, "chromium_sandbox": True, "args": ["--proxy-bypass-list=<-loopback>", "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"]}
    for channel in ("chrome", "msedge", None):
        try:
            return p.chromium.launch(channel=channel, **options)
        except Exception as exc:
            error = exc
    raise error


def main(url: str):
    from playwright.sync_api import Error, sync_playwright

    from . import safeproxy

    script = Path(__file__).with_name("measure.js").read_text(encoding="utf-8")
    result = {}
    with sync_playwright() as p:
        browser = open_browser(p, safeproxy.start())
        for name, screen in SCREENS.items():
            context = browser.new_context(**screen, locale="fr-FR", accept_downloads=False, service_workers="block")
            page = context.new_page()
            response = page.goto(url, wait_until="domcontentloaded", timeout=15000)
            if not response or response.status >= 400:
                raise SystemExit("page refused")
            for state, wait in (("load", 6000), ("networkidle", 2000)):
                try:
                    page.wait_for_load_state(state, timeout=wait)
                except Error:
                    pass
            shot = page.screenshot(type="jpeg", quality=70)
            # Scroll down once so lazy images and sections appear.
            page.evaluate("""async () => { for (let i = 1; i <= 8; i++) { scrollTo({ top: i * innerHeight, behavior: "instant" }); await new Promise(r => setTimeout(r, 120)); }
                scrollTo({ top: 0, behavior: "instant" }); await new Promise(r => setTimeout(r, 400)); }""")
            result[name] = page.evaluate(script)
            result[name]["shot"] = base64.b64encode(shot).decode()
            context.close()
        browser.close()
    result["html"] = result["mobile"].pop("html")
    result["desktop"].pop("html")
    print(json.dumps(result))


if __name__ == "__main__":
    main(sys.argv[1])
