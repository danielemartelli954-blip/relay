"""Loopback-only HTTP server for the dashboard.

A local web app is reachable by any page open in the browser, so: it binds 127.0.0.1, checks the Host
header (DNS rebinding), needs a per-run token kept in an HttpOnly SameSite=Strict cookie, and writes
also need a custom header and a matching Origin (CSRF). No CORS headers are ever sent.
"""
from __future__ import annotations

import hmac
import json
import secrets
import sqlite3
import sys
import traceback
import webbrowser
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .. import companion
from .api import READ_ACTIONS, Dashboard, NotFound

STATIC = Path(__file__).with_name("static")
# A fixed list: request paths are never joined to the file system.
FILES = {"/": ("index.html", "text/html"), "/tokens.css": ("tokens.css", "text/css"),
         "/app.css": ("app.css", "text/css"), "/app.js": ("app.js", "text/javascript"),
         "/ui.js": ("ui.js", "text/javascript"), "/views.js": ("views.js", "text/javascript")}
CSP = "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
MAX_BODY = 1_000_000


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows, address reuse would let a second server take a port already in use.
    allow_reuse_address = sys.platform != "win32"

    def __init__(self, port: int, dashboard: Dashboard):
        super().__init__(("127.0.0.1", port), Handler)
        self.dashboard = dashboard
        self.token = secrets.token_urlsafe(32)
        self.host = f"127.0.0.1:{self.server_address[1]}"
        self.cookie = f"relay_{self.server_address[1]}"

    @property
    def url(self) -> str:
        return f"http://{self.host}/?token={self.token}"


class Handler(BaseHTTPRequestHandler):
    server: Server
    server_version = "Relay"
    sys_version = ""
    timeout = 30

    def log_message(self, *args) -> None:
        pass  # request lines carry the token and search words

    def _send(self, status: int, body: bytes, kind: str, extra: dict | None = None) -> None:
        self.send_response(status)
        for name, value in {"Content-Type": f"{kind}; charset=utf-8", "Content-Length": str(len(body)),
                            "Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff",
                            "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
                            "Cross-Origin-Resource-Policy": "same-origin", **(extra or {})}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, status: int = HTTPStatus.OK) -> None:
        self._send(status, json.dumps(data).encode(), "application/json")

    def _error(self, status: int, message: str) -> None:
        self.close_connection = True
        self._json({"error": message}, status)

    def _signed_in(self) -> bool:
        try:
            morsel = SimpleCookie(self.headers.get("Cookie", "")).get(self.server.cookie)
        except CookieError:
            return False
        return morsel is not None and hmac.compare_digest(morsel.value.encode(), self.server.token.encode())

    def _run(self, work) -> None:
        try:
            self._json(work())
        except NotFound as error:
            self._error(404, str(error))
        except ValueError as error:
            self._error(400, str(error))
        except (OSError, sqlite3.Error) as error:
            traceback.print_exc()
            self._error(500, f"could not read or write the project: {type(error).__name__}")
        except Exception:  # the details go to the terminal, not to the page
            traceback.print_exc()
            self._error(500, "unexpected error: see the terminal running relay dashboard")

    def do_GET(self) -> None:
        if self.headers.get("Host") != self.server.host:
            return self._error(403, "wrong host")
        url = urlsplit(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/" and "token" in query:
            if not hmac.compare_digest(query["token"].encode(), self.server.token.encode()):
                return self._error(403, "wrong token: use the address printed by relay dashboard")
            cookie = f"{self.server.cookie}={self.server.token}; HttpOnly; SameSite=Strict; Path=/"
            return self._send(303, b"", "text/plain", {"Set-Cookie": cookie, "Location": "/"})
        if url.path in FILES:
            name, kind = FILES[url.path]
            return self._send(200, (STATIC / name).read_bytes(), kind)
        if url.path.startswith("/companion-viewer/") and self._signed_in():
            # Looked up in a fixed list of built files, like FILES: never joined to the file system.
            file = companion.viewer_files().get(url.path.removeprefix("/companion-viewer/"))
            if file:
                kind = {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}.get(file.suffix, "model/gltf-binary")
                return self._send(200, file.read_bytes(), kind)
        if not url.path.startswith("/api/"):
            return self._error(404, "not found")
        if not self._signed_in():
            return self._error(401, "not signed in: open the address printed by relay dashboard")
        board, pid = self.server.dashboard, query.get("id", "")

        def work():
            if url.path == "/api/companion":
                return companion.describe()
            if url.path == "/api/meta":
                return board.meta()
            if url.path == "/api/overview":
                return board.overview(query.get("range", "7d"))
            if url.path == "/api/timeline":
                return board.timeline()[:500]
            if url.path == "/api/system":
                return board.system(pid or None)
            if url.path == "/api/insights":
                return board.insights()
            if url.path == "/api/guide":
                return board.guide(pid or None)
            if url.path == "/api/radar":
                return board.radar(pid)
            if url.path == "/api/mesh":
                return board.mesh()
            if url.path == "/api/work":
                return board.work()
            if url.path == "/api/inbox":
                return board.inbox(query.get("all") == "1", query.get("scan") == "1")
            if url.path == "/api/benchmark":
                return board.benchmark(pid)
            if url.path == "/api/received":
                return board.received(pid)
            if url.path == "/api/preflight":
                return board.preflight(pid, query.get("target", "")[:500])
            if url.path == "/api/search":
                return board.search(query.get("q", "")[:200])
            if url.path == "/api/project":
                return board.project(pid)
            if url.path == "/api/check":
                return board.check(pid)
            if url.path == "/api/impact":
                return board.impact(pid, query.get("file", ""))
            if url.path == "/api/context":
                budget = query.get("budget", "")
                return board.context(pid, query.get("level", "standard"), int(budget) if budget else None)
            raise NotFound("not found")

        self._run(work)

    def do_POST(self) -> None:
        if self.headers.get("Host") != self.server.host:
            return self._error(403, "wrong host")
        if not self._signed_in():
            return self._error(401, "not signed in")
        if (self.headers.get("Origin") != f"http://{self.server.host}" or self.headers.get("X-Relay") != "1"
                or self.headers.get_content_type() != "application/json"):
            return self._error(403, "request refused: it did not come from the dashboard")
        if urlsplit(self.path).path != "/api/action":
            return self._error(404, "not found")
        try:
            size = int(self.headers.get("Content-Length", ""))
            if not 0 < size <= MAX_BODY:
                raise ValueError
            body = json.loads(self.rfile.read(size))
            project, action, args = body["project"], body["action"], body.get("args", {})
            if not all(isinstance(x, str) for x in (project, action)) or not isinstance(args, dict):
                raise ValueError
        except (ValueError, KeyError, TypeError, RecursionError):
            return self._error(400, "the request is not valid")
        if self.server.dashboard.readonly and action not in READ_ACTIONS:
            return self._error(403, "read-only mode: restart without --readonly to change things")
        self._run(lambda: self.server.dashboard.act(project, action, args))


def serve(port: int = 8787, open_browser: bool = True, readonly: bool = False, extra: list[Path] | None = None) -> None:
    try:
        server = Server(port, Dashboard(extra, readonly))
    except OSError as error:
        raise ValueError(f"cannot listen on port {port} ({error.strerror}): try relay dashboard --port 0")
    print(f"Relay dashboard{' (read-only)' if readonly else ''}: {server.url}", flush=True)
    print("This computer only. Keep the address private. Ctrl+C to stop.", flush=True)
    if open_browser:
        webbrowser.open(server.url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopped")
    finally:
        server.server_close()
