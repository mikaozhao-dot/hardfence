"""Dashboard tests: view model, privacy masking, loopback-only server, single instance, packaging."""

from __future__ import annotations

import http.client
import json
import os
import plistlib
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.savings_ledger import iter_ledger_events, normalize_event  # noqa: E402
from dashboard.data import ENGINES, build_view_model, build_view_model_from_ledger, mask_text  # noqa: E402
from dashboard.instance import InstanceLock  # noqa: E402
from dashboard.sample_data import generate_events, write_sample_ledger  # noqa: E402
from dashboard.server import CSP, DashboardServer  # noqa: E402

NOW = datetime(2026, 12, 21, 12, 0, 0, tzinfo=timezone.utc).timestamp()


def _ev(skill: str, ts: float, tokens: int = 0, action: str = "hook_block", note: str = "") -> dict:
    return normalize_event({"ts": ts, "skill": skill, "action": action, "tokens_saved": tokens, "note": note})


class TestViewModel(unittest.TestCase):
    def test_empty_state_when_ledger_missing(self):
        with tempfile.TemporaryDirectory() as td:
            vm = build_view_model_from_ledger(Path(td) / "nope.jsonl", now=NOW)
        self.assertTrue(vm["empty"])
        self.assertFalse(vm["ledger"]["exists"])
        self.assertEqual(vm["totals"]["tokens_saved"], 0)
        self.assertEqual([e["slug"] for e in vm["engines"]], [e["slug"] for e in ENGINES])
        self.assertEqual(len(vm["trend"]["days"]), 30)
        self.assertIn("Nothing is uploaded", vm["privacy"]["statement"])

    def test_totals_engines_trend_and_recent(self):
        day = 86400.0
        events = [
            _ev("token-autopsy", NOW - 3600, 1000, note="Blocked full read of pnpm-lock.yaml"),
            _ev("token-autopsy", NOW - 2 * day, 500),
            _ev("mcp-diet", NOW - 2 * day, 3000, action="schema_fold"),
            _ev("egress-shield", NOW - 40 * day, 0),  # outside the 30-day chart, still in totals
            _ev("mystery-engine", NOW - 10, 7),
        ]
        vm = build_view_model(events, now=NOW, usd_per_1m=2.0, tz=timezone.utc, recent_limit=3)
        self.assertFalse(vm["empty"])
        self.assertEqual(vm["totals"]["tokens_saved"], 4507)
        self.assertEqual(vm["totals"]["events"], 5)
        self.assertAlmostEqual(vm["totals"]["est_usd_saved"], 4507 / 1e6 * 2.0, places=6)
        self.assertEqual(vm["pricing"]["usd_per_million_tokens"], 2.0)
        self.assertIn("$2.00 per 1 million", vm["pricing"]["assumption"])
        engines = {e["slug"]: e for e in vm["engines"]}
        self.assertEqual(engines["token-autopsy"]["events"], 2)
        self.assertEqual(engines["token-autopsy"]["tokens_saved"], 1500)
        self.assertEqual(engines["token-autopsy"]["last_event"]["detail"], "Blocked full read of pnpm-lock.yaml")
        self.assertEqual(engines["other"]["events"], 1)
        self.assertAlmostEqual(sum(e["share_of_tokens"] for e in vm["engines"]), 1.0, places=6)
        trend = vm["trend"]["days"]
        self.assertEqual(trend[-1]["date"], "2026-12-21")
        self.assertEqual(trend[-1]["tokens_saved"], 1007)
        self.assertEqual(trend[-3]["tokens_saved"], 3500)
        self.assertEqual(sum(d["events"] for d in trend), 4)
        # Same timestamp: the event written later is listed first.
        self.assertEqual([r["engine"] for r in vm["recent"]], ["other", "token-autopsy", "mcp-diet"])
        self.assertEqual(vm["recent"][1]["what"], "Blocked")

    def test_paths_and_emails_masked_by_default(self):
        note = "Blocked read of /Users/alice/secret-project/src/app.py for bob.smith@example.com"
        masked = mask_text(note)
        self.assertNotIn("secret-project", masked)
        self.assertNotIn("bob.smith", masked)
        self.assertIn("app.py", masked)
        self.assertEqual(mask_text(note, full_paths=True), note)
        vm = build_view_model([_ev("token-autopsy", NOW, 5, note=note)], now=NOW)
        self.assertNotIn("secret-project", json.dumps(vm))
        vm_full = build_view_model([_ev("token-autopsy", NOW, 5, note=note)], now=NOW, full_paths=True)
        self.assertIn("secret-project", json.dumps(vm_full))

    def test_env_rate_override_and_bad_values(self):
        with patch.dict(os.environ, {"HARDFENCE_USD_PER_1M": "15"}):
            vm = build_view_model([_ev("token-autopsy", NOW, 1_000_000)], now=NOW)
            self.assertEqual(vm["totals"]["est_usd_saved"], 15.0)
            self.assertEqual(vm["pricing"]["source"], "environment")
        with patch.dict(os.environ, {"HARDFENCE_USD_PER_1M": "nan"}):
            vm = build_view_model([_ev("token-autopsy", NOW, 1_000_000)], now=NOW)
            self.assertEqual(vm["totals"]["est_usd_saved"], 3.0)

    def test_corrupt_ledger_lines_never_break_the_dashboard(self):
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "ledger.jsonl"
            good = json.dumps({"ts": NOW, "skill": "token-autopsy", "action": "hook_block", "tokens_saved": 10})
            lp.write_bytes(
                b"not json\n"
                + b'{"ts": "abc", "skill": ["x"], "tokens_saved": "12k", "note": {"a": 1}}\n'
                + b"\xff\xfe garbage bytes\n"
                + b"[" * 5000 + b"\n"
                + b'{"ts": 1, "skill": "usage-a'  # torn line, next event glued on
                + good.encode() + b"\n"
            )
            vm = build_view_model_from_ledger(lp, now=NOW)
        self.assertEqual(vm["totals"]["events"], 2)
        self.assertEqual(vm["totals"]["tokens_saved"], 10)

    def test_sample_data_is_deterministic_and_realistic(self):
        a = generate_events(now=NOW)
        b = generate_events(now=NOW)
        self.assertEqual(a, b)
        self.assertGreater(len(a), 50)
        self.assertEqual({e["skill"] for e in a}, {e["slug"] for e in ENGINES})
        with tempfile.TemporaryDirectory() as td:
            lp = Path(td) / "s.jsonl"
            n = write_sample_ledger(lp, now=NOW)
            self.assertEqual(len(list(iter_ledger_events(ledger_path=lp))), n)


class _Running:
    def __init__(self, **kw):
        self.server = DashboardServer(0, **kw)
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self.server

    def __exit__(self, *exc):
        self.server.request_stop()
        self.thread.join(5)
        self.server.server_close()


def _request(server, method, path, headers=None, host=None):
    conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
    hdrs = dict(headers or {})
    if host is not None:
        conn.putrequest(method, path, skip_host=True)
        conn.putheader("Host", host)
        for k, v in hdrs.items():
            conn.putheader(k, v)
        conn.endheaders()
    else:
        conn.request(method, path, headers=hdrs)
    resp = conn.getresponse()
    body = resp.read()
    conn.close()
    return resp.status, {k.lower(): v for k, v in resp.getheaders()}, body


class TestServer(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.ledger = Path(self.td.name) / "ledger.jsonl"
        write_sample_ledger(self.ledger)

    @patch("socket.getfqdn", side_effect=AssertionError("loopback should require no DNS"))
    def test_binds_loopback_only_and_serves_page_with_csp(self, _dns):
        with _Running(ledger_path=self.ledger) as srv:
            self.assertEqual(srv.server_address[0], "127.0.0.1")
            status, headers, body = _request(srv, "GET", "/")
            self.assertEqual(status, 200)
            self.assertEqual(headers["content-security-policy"], CSP)
            self.assertIn("connect-src 'self'", CSP)
            self.assertIn(b"Hardfence", body)
            self.assertEqual(headers["cache-control"], "no-store")

    def test_data_requires_token(self):
        with _Running(ledger_path=self.ledger) as srv:
            self.assertEqual(_request(srv, "GET", "/api/summary")[0], 403)
            self.assertEqual(_request(srv, "GET", "/api/summary", {"X-Guardrail-Token": "wrong"})[0], 403)
            status, _, body = _request(srv, "GET", "/api/summary", {"X-Guardrail-Token": srv.token})
            self.assertEqual(status, 200)
            data = json.loads(body)
            self.assertFalse(data["empty"])
            self.assertTrue(data["privacy"]["paths_masked"])
            self.assertNotIn("acme-app", body.decode())

    def test_rejects_foreign_host_header_dns_rebinding(self):
        with _Running(ledger_path=self.ledger) as srv:
            status, _, _ = _request(srv, "GET", "/api/summary", {"X-Guardrail-Token": srv.token}, host=f"evil.example:{srv.port}")
            self.assertEqual(status, 403)
            status, _, _ = _request(srv, "GET", "/", host="evil.example")
            self.assertEqual(status, 403)

    def test_sample_mode_never_touches_real_ledger(self):
        empty = Path(self.td.name) / "fresh.jsonl"
        with _Running(ledger_path=empty) as srv:
            _, _, body = _request(srv, "GET", "/api/summary", {"X-Guardrail-Token": srv.token})
            self.assertTrue(json.loads(body)["empty"])
            _, _, body = _request(srv, "GET", "/api/summary?sample=1", {"X-Guardrail-Token": srv.token})
            data = json.loads(body)
            self.assertTrue(data["sample"])
            self.assertFalse(data["empty"])
        self.assertFalse(empty.exists())

    def test_quit_endpoint_stops_server(self):
        srv = DashboardServer(0, ledger_path=self.ledger)
        t = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        t.start()
        self.assertEqual(_request(srv, "POST", "/api/quit")[0], 403)
        self.assertEqual(_request(srv, "POST", "/api/quit", {"X-Guardrail-Token": srv.token})[0], 200)
        t.join(5)
        self.assertFalse(t.is_alive())
        srv.server_close()

    def test_idle_timeout_shuts_down(self):
        srv = DashboardServer(0, ledger_path=self.ledger, idle_timeout_s=0.2)
        t = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        t.start()
        srv.start_idle_watchdog(check_every_s=0.05)
        t.join(5)
        self.assertFalse(t.is_alive())
        srv.server_close()

    def test_busy_port_falls_back_to_free_port(self):
        blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        blocker.bind(("127.0.0.1", 0))
        blocker.listen(1)
        busy = blocker.getsockname()[1]
        try:
            srv = DashboardServer(busy, ledger_path=self.ledger)
            self.assertNotEqual(srv.port, busy)
            srv.server_close()
        finally:
            blocker.close()

    def test_static_assets_reference_no_remote_origin(self):
        static = ROOT / "dashboard" / "static"
        allowed = {"http://www.w3.org/2000/svg"}  # XML namespace identifier, never fetched
        for name in ("index.html", "app.js", "app.css", "icon.svg"):
            text = (static / name).read_text(encoding="utf-8")
            urls = set(re.findall(r"(?:https?:)?//[A-Za-z0-9.-]+\.[A-Za-z]{2,}[^\s\"')]*", text)) - allowed
            self.assertEqual(urls, set(), name)
            self.assertNotIn("innerHTML", text, name)
            self.assertNotIn("@import", text, name)


class TestSingleInstance(unittest.TestCase):
    def test_second_lock_fails_until_released(self):
        with tempfile.TemporaryDirectory() as td:
            first, second = InstanceLock(Path(td)), InstanceLock(Path(td))
            self.assertTrue(first.acquire())
            self.assertFalse(second.acquire())
            self.assertTrue(second.is_running_elsewhere())
            first.write_state({"pid": os.getpid(), "url": "http://127.0.0.1:1/#k=x"})
            if os.name == "posix":
                self.assertEqual(oct(first.state_path.stat().st_mode & 0o777), "0o600")
            else:
                self.assertEqual(first.read_state()["pid"], os.getpid())
            first.release()
            self.assertFalse(first.state_path.exists())
            self.assertFalse(second.is_running_elsewhere())
            self.assertTrue(second.acquire())
            second.release()

    def test_detach_returns_running_peer_when_launches_race(self):
        from dashboard import app as dash_app

        with tempfile.TemporaryDirectory() as td:
            owner = InstanceLock(Path(td))
            self.assertTrue(owner.acquire())
            owner.write_state({"pid": os.getpid(), "url": "http://127.0.0.1:9/#k=x"})
            try:
                # Our "child" stepped aside immediately because the peer holds the lock.
                child = subprocess.Popen([sys.executable, "-c", "pass"])
                child.wait(10)
                state = dash_app._wait_for_child_or_peer(InstanceLock(Path(td)), child, 5.0)
                self.assertIsNotNone(state)
                self.assertEqual(state["url"], "http://127.0.0.1:9/#k=x")
            finally:
                owner.release()

    def test_cli_start_reuse_status_and_stop(self):
        with tempfile.TemporaryDirectory() as td:
            state = Path(td) / "state"
            ledger = Path(td) / "ledger.jsonl"
            env = dict(os.environ, PYTHONPATH=str(ROOT))
            base = [sys.executable, str(ROOT / "hardfence_cli.py"), "dashboard", "--state-dir", str(state), "--no-browser"]
            proc = subprocess.Popen(base + ["--ledger", str(ledger)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            try:
                info = InstanceLock(state).wait_for_state(10.0, pid=proc.pid)
                self.assertIsNotNone(info, "dashboard did not start")
                self.assertTrue(info["url"].startswith("http://127.0.0.1:"))
                again = subprocess.run(base, env=env, capture_output=True, text=True, timeout=20)
                self.assertEqual(again.returncode, 0)
                self.assertIn("already running", again.stdout)
                status = subprocess.run(base + ["--status"], env=env, capture_output=True, text=True, timeout=20)
                self.assertIn("is running", status.stdout)
                stop = subprocess.run(base + ["--stop"], env=env, capture_output=True, text=True, timeout=20)
                self.assertEqual(stop.returncode, 0, stop.stdout)
                self.assertEqual(proc.wait(10), 0)
                self.assertFalse((state / "instance.json").exists())
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(5)
                if proc.stdout:
                    proc.stdout.close()


class TestPackaging(unittest.TestCase):
    def test_build_app_bundle_layout(self):
        sys.path.insert(0, str(ROOT / "dashboard" / "macos"))
        try:
            import build_app
        finally:
            sys.path.pop(0)
        with tempfile.TemporaryDirectory() as td:
            app = build_app.build(Path(td), sign=False)
            contents = app / "Contents"
            with open(contents / "Info.plist", "rb") as fh:
                info = plistlib.load(fh)
            exe = contents / "MacOS" / info["CFBundleExecutable"]
            self.assertTrue(exe.is_file())
            self.assertTrue(os.access(exe, os.X_OK))
            self.assertTrue(info["LSUIElement"])
            if os.name == "posix":
                self.assertEqual(subprocess.run(["bash", "-n", str(exe)]).returncode, 0)
            else:
                self.assertTrue(exe.read_bytes().startswith(b"#!/bin/bash"))
            res = contents / "Resources" / "app"
            for rel in ("dashboard/server.py", "dashboard/static/index.html", "core/savings_ledger.py", "dashboard/__main__.py"):
                self.assertTrue((res / rel).is_file(), rel)
            self.assertFalse((res / "dashboard" / "tests").exists())
            self.assertFalse(list(res.rglob("__pycache__")))
            # The bundled copy runs on its own (status check needs no server or browser).
            out = subprocess.run(
                [sys.executable, "-s", "-E", str(res / "dashboard" / "__main__.py"), "--status", "--state-dir", str(Path(td) / "s")],
                capture_output=True, text=True, timeout=30, cwd=td,
            )
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("not running", out.stdout)
            zipped = build_app.make_zip(app, Path(td) / "app.zip")
            self.assertTrue(zipped.is_file())


if __name__ == "__main__":
    unittest.main()
