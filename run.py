"""Start Visioora on http://localhost:8000. Creates .env with a dashboard password on first run."""
import os
import secrets
import socket
import sys
from pathlib import Path

import uvicorn

env = Path(__file__).parent / ".env"
if not env.exists():
    env.write_text(f"VISIOORA_PASSWORD={secrets.token_urlsafe(12)}\n", encoding="utf-8")
    print("Dashboard password created in .env")
for line in env.read_text(encoding="utf-8").splitlines():
    key, sep, value = line.partition("=")
    if sep and not key.startswith("#"):
        os.environ.setdefault(key.strip(), value.strip())



def free_port(first: int) -> int:
    for port in range(first, first + 20):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                print(f"Port {port} is already in use (Visioora may already be open there).")
    raise SystemExit("No free port found.")


if __name__ == "__main__":
    wanted = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PORT", "8000"))
    port = free_port(wanted)
    print(f"Visioora: http://localhost:{port}  |  Dashboard: http://localhost:{port}/atelier")
    if os.environ.get("VISIOORA_SHOW_ALL") == "1":
        print("TEST MODE: reports show every problem. Remove VISIOORA_SHOW_ALL from .env before going online.")
    uvicorn.run("app.main:app", host="127.0.0.1", port=port)
