"""Loopback-only HTTP server for the dashboard.

This is the ONE module in hardfence that imports networking code, and it
is isolated from the guardrail engines (nothing in ``core`` or ``skills``
imports it). Justification and limits, enforced by tests:

* binds ``127.0.0.1`` only (never 0.0.0.0 / ::), default port 0 = OS-chosen free port;
* uses loopback for CLI shutdown and serves only files shipped in ``dashboard/static``;
* a Content-Security-Policy stops the page from contacting any other origin;
* the ``Host`` header must be the loopback address (blocks DNS-rebinding);
* data endpoints require a per-launch random token that only the launching
  user can read (it lives in the URL fragment and a 0600 state file).
"""

from __future__ import annotations

import errno
import hmac
import json
import os
import secrets
import threading
import time
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer
from typing import Any, Callable, Dict, Optional
from urllib.parse import parse_qs, urlsplit

from dashboard.data import build_view_model, build_view_model_from_ledger
from dashboard.sample_data import normalized_sample_events

LOOPBACK = "127.0.0.1"
STATIC_DIR = Path(__file__).resolve().parent / "static"
TOKEN_HEADER = "X-Guardrail-Token"

_STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.css": ("app.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
}

CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def stop_local_server(state: Dict[str, Any]) -> bool:
    """Use the authenticated loopback endpoint so Windows also runs shutdown cleanup."""
    port = state.get("port")
    if type(port) is not int or not 1 <= port <= 65535:
        return False
    url = str(state.get("url", ""))
    prefix = f"http://{LOOPBACK}:{port}/#k="
    if not url.startswith(prefix):
        return False
    conn = HTTPConnection(LOOPBACK, port, timeout=3)
    try:
        conn.request("POST", "/api/quit", headers={TOKEN_HEADER: url[len(prefix):]})
        return conn.getresponse().status == 200
    except (OSError, ValueError, HTTPException):
        return False
    finally:
        conn.close()


class DashboardServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def __init__(
        self,
        port: int = 0,
        *,
        ledger_path: Optional[Path] = None,
        token: Optional[str] = None,
        usd_per_1m: Optional[float] = None,
        idle_timeout_s: float = 0.0,
        log: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.ledger_path = Path(ledger_path) if ledger_path else None
        self.token = token or secrets.token_urlsafe(24)
        self.usd_per_1m = usd_per_1m
        self.idle_timeout_s = max(0.0, float(idle_timeout_s))
        self.log = log or (lambda _msg: None)
        self.last_activity = time.monotonic()
        self._stopping = threading.Event()
        try:
            super().__init__((LOOPBACK, int(port)), _Handler)
        except OSError as exc:
            if int(port) == 0 or exc.errno not in (errno.EADDRINUSE, errno.EACCES, getattr(errno, "WSAEADDRINUSE", -1)):
                raise
            self.log(f"Port {port} is busy; using a free port instead.")
            super().__init__((LOOPBACK, 0), _Handler)
        host = self.server_address[0]
        if host != LOOPBACK:  # pragma: no cover - defensive, constructor pins LOOPBACK
            self.server_close()
            raise RuntimeError(f"refusing to serve on non-loopback address {host}")

    def server_bind(self) -> None:
        # HTTPServer.server_bind performs a reverse DNS lookup for the server
        # name. The address is fixed and startup must work offline.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    # -- lifecycle ---------------------------------------------------------
    @property
    def port(self) -> int:
        return int(self.server_address[1])

    @property
    def url(self) -> str:
        return f"http://{LOOPBACK}:{self.port}/#k={self.token}"

    def touch(self) -> None:
        self.last_activity = time.monotonic()

    def request_stop(self) -> None:
        """Thread-safe, idempotent shutdown request (serve_forever returns)."""
        if self._stopping.is_set():
            return
        self._stopping.set()
        threading.Thread(target=self.shutdown, name="dashboard-shutdown", daemon=True).start()

    @property
    def stopping(self) -> bool:
        return self._stopping.is_set()

    def start_idle_watchdog(self, check_every_s: float = 5.0) -> Optional[threading.Thread]:
        if self.idle_timeout_s <= 0:
            return None

        def _watch() -> None:
            while not self._stopping.wait(check_every_s):
                if time.monotonic() - self.last_activity > self.idle_timeout_s:
                    self.log("No dashboard window has been open for a while; shutting down.")
                    self.request_stop()
                    return

        t = threading.Thread(target=_watch, name="dashboard-idle", daemon=True)
        t.start()
        return t

    # -- data --------------------------------------------------------------
    def summary(self, full_paths: bool, sample: bool) -> Dict[str, Any]:
        if sample or getattr(self, "demo", False):
            return build_view_model(
                normalized_sample_events(),
                ledger_display="Sample data (not your real ledger)",
                ledger_exists=True,
                usd_per_1m=self.usd_per_1m,
                full_paths=full_paths,
                sample=True,
            )
        result = build_view_model_from_ledger(self.ledger_path, full_paths=full_paths, usd_per_1m=self.usd_per_1m)
        if not full_paths:
            result["ledger"]["display_path"] = "Local ledger"
            for event in result["recent"] + [e["last_event"] for e in result["engines"] if e["last_event"]]:
                event["detail"] = ""
        return result


class _Handler(BaseHTTPRequestHandler):
    server: DashboardServer  # type: ignore[assignment]
    server_version = "HardfenceDashboard"
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - stdlib signature
        return  # keep the user's terminal clean; nothing is logged remotely

    # -- helpers -----------------------------------------------------------
    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").strip().lower()
        port = self.server.port
        return host in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def _token_ok(self) -> bool:
        supplied = self.headers.get(TOKEN_HEADER) or ""
        return hmac.compare_digest(supplied.encode("utf-8"), self.server.token.encode("utf-8"))

    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status: int, obj: Any) -> None:
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _guard(self, need_token: bool) -> bool:
        if not self._host_ok():
            self._json(403, {"error": "forbidden host"})
            return False
        if need_token and not self._token_ok():
            self._json(403, {"error": "missing or wrong token; reopen the dashboard from the app"})
            return False
        return True

    # -- verbs -------------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802 - stdlib naming
        parts = urlsplit(self.path)
        route = parts.path
        if route in _STATIC:
            if not self._guard(need_token=False):
                return
            name, ctype = _STATIC[route]
            try:
                body = (STATIC_DIR / name).read_bytes()
            except OSError:
                self._json(500, {"error": "dashboard files are missing; reinstall the app"})
                return
            self._send(200, body, ctype)
            return
        if route == "/healthz":
            if self._guard(need_token=False):
                self._json(200, {"ok": True, "app": "hardfence-dashboard"})
            return
        if route == "/api/summary":
            if not self._guard(need_token=True):
                return
            self.server.touch()
            qs = parse_qs(parts.query)
            full = (qs.get("full_paths") or ["0"])[0] == "1"
            sample = (qs.get("sample") or ["0"])[0] == "1"
            try:
                data = self.server.summary(full_paths=full, sample=sample)
            except Exception as exc:  # never crash the page on unexpected data
                self.server.log(f"summary failed: {type(exc).__name__}: {exc}")
                self._json(500, {"error": "could not read the savings ledger"})
                return
            self._json(200, data)
            return
        if self._guard(need_token=False):
            self._json(404, {"error": "not found"})

    do_HEAD = do_GET

    def do_POST(self) -> None:  # noqa: N802 - stdlib naming
        route = urlsplit(self.path).path
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if 0 < length <= 4096:
            self.rfile.read(length)
        elif length != 0:
            self.close_connection = True  # unread or invalid body: never reuse this connection
        if route not in ("/api/quit", "/api/ping"):
            if self._guard(need_token=False):
                self._json(404, {"error": "not found"})
            return
        if not self._guard(need_token=True):
            return
        self.server.touch()
        if route == "/api/quit":
            self._json(200, {"ok": True, "message": "Dashboard closed. You can close this tab."})
            self.server.request_stop()
            return
        self._json(200, {"ok": True})
