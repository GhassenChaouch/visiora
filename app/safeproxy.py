"""Small local proxy for the browser: only public addresses, only web ports."""
import select
import socket
import socketserver
import threading
import time
from urllib.parse import urlsplit

from .fetcher import FetchError, resolve_public

LIFETIME = 60


class Handler(socketserver.StreamRequestHandler):
    timeout = 15

    def handle(self):
        try:
            method, target, version = self.rfile.readline(8192).decode("latin-1").split()
            headers = []
            while (line := self.rfile.readline(65536)) not in (b"\r\n", b"\n", b""):
                headers.append(line)
            parts = urlsplit("//" + target if method == "CONNECT" else target)
            port = parts.port or 80
            if port not in (80, 443) or (method != "CONNECT" and parts.scheme != "http"):
                raise FetchError("blocked")
            upstream = self.dial(parts.hostname, port)
        except (FetchError, ValueError, OSError):
            self.reply(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            return
        with upstream:
            if method == "CONNECT":
                self.reply(b"HTTP/1.1 200 OK\r\n\r\n")
            else:
                path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
                kept = [h for h in headers if not h.lower().startswith((b"proxy-", b"connection:"))]
                upstream.sendall(f"{method} {path} {version}\r\n".encode("latin-1") + b"".join(kept) + b"Connection: close\r\n\r\n")
            self.relay(upstream)

    @staticmethod
    def dial(host, port):
        error = FetchError("dns")
        for ip in resolve_public(host or "", port):
            try:
                return socket.create_connection((ip, port), timeout=6)
            except OSError as exc:
                error = exc
        raise error

    def reply(self, data):
        try:
            self.wfile.write(data)
        except OSError:
            pass

    def relay(self, upstream):
        # Bytes the browser sent early may already sit in rfile's buffer.
        pending = self.rfile.peek() if select.select([self.connection], [], [], 0)[0] else b""
        end = time.monotonic() + LIFETIME
        try:
            if pending:
                upstream.sendall(self.rfile.read(len(pending)))
            while time.monotonic() < end:
                ready = select.select([self.connection, upstream], [], [], 5)[0]
                for source in ready:
                    data = source.recv(65536)
                    if not data:
                        return
                    (upstream if source is self.connection else self.connection).sendall(data)
        except OSError:
            return


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    request_queue_size = 128


def start() -> str:
    server = Server(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}"
