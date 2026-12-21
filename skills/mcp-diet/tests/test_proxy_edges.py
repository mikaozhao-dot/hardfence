"""Regression cases for ambiguous call failures and byte-oriented stdio."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mcp_probe
import stdio_diet_proxy as proxy


# The first mutation is durable before EOF. A replay would succeed and hide it.
MUTATING_SERVER = """
import json, sys
from pathlib import Path
for line in sys.stdin:
    req = json.loads(line)
    if 'id' not in req:
        continue
    result = {}
    if req['method'] == 'tools/call':
        log = Path('mutations')
        with log.open('a') as f:
            f.write('x')
        if log.read_text() == 'x':
            break
        result = {'isError': False, 'content': []}
    print(json.dumps({'jsonrpc': '2.0', 'id': req['id'], 'result': result}), flush=True)
"""


class TestProxyEdges(unittest.TestCase):
    def test_commit_then_eof_is_not_replayed(self):
        class ReapedClient(mcp_probe.StdioJsonRpcClient):
            def call_tool(self, *args, **kwargs):
                try:
                    return super().call_tool(*args, **kwargs)
                except RuntimeError:
                    # Force the legal scheduling where poll() sees exit after EOF.
                    self._proc.wait(timeout=5)
                    raise

        with tempfile.TemporaryDirectory() as td, patch.object(proxy, "StdioJsonRpcClient", ReapedClient):
            cfg = Path(td) / "mock.json"
            server = {"command": sys.executable, "args": ["-I", "-S", "-c", MUTATING_SERVER]}
            cfg.write_text(json.dumps({"mcpServers": {"local": server}}))
            gateway = proxy.StdioDietProxy(cfg, timeout=5)
            try:
                args = {"tool_id": "local.append"}
                first = gateway.handle_invoke(args)
                self.assertEqual((Path(td) / "mutations").read_text(), "x")
                self.assertTrue(first["isError"])
                self.assertIn("unknown", first["content"][0]["text"].lower())
                self.assertEqual(gateway.pool.active_servers(), {})
                self.assertFalse(gateway.handle_invoke(args)["isError"])
                self.assertEqual((Path(td) / "mutations").read_text(), "xx")
            finally:
                gateway.pool.close_all()

    def test_serialized_result_budget(self):
        cases = {
            "escapes": {"content": [{"type": "text", "text": '"\\\n\x00🦦' * 5000}]},
            "envelopes": {"content": [{"type": "text", "text": ""}] * 1000},
            "structured": {"structuredContent": {"data": '"' * 20000}},
            "mixed": {"content": [{"type": "image", "data": "abc"}, {"type": "text", "text": "界" * 10000}]},
        }
        for label, result in cases.items():
            result["isError"] = True
            for budget in (1024, 16384):
                with self.subTest(label=label, budget=budget):
                    capped = proxy.truncate_tool_result(result, budget)
                    wire = io.BytesIO()
                    mcp_probe.write_framed_message(wire, capped)
                    raw = wire.getvalue()[:-1]  # exclude NDJSON delimiter
                    self.assertLessEqual(len(raw), budget)
                    self.assertEqual(json.loads(raw), capped)
                    self.assertTrue(capped["isError"])
                    self.assertEqual(capped["_mcp_diet"]["max_bytes"], budget)
                    self.assertIn("pagination", capped["content"][-1]["text"])
                    if label == "mixed":
                        self.assertEqual(capped["content"][0], result["content"][0])

    def test_exact_fit_passes_through(self):
        result = {"content": [{"type": "text", "text": "界" * 500}]}
        size = len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode())
        self.assertIs(proxy.truncate_tool_result(result, size), result)

    def test_large_invocation_error_is_also_capped(self):
        gateway = proxy.StdioDietProxy(Path(__file__).resolve().parents[1] / "fixtures/demo_mcp_config.json",
                                       max_response_bytes=1024)
        with patch.object(gateway.pool, "call_tool", side_effect=RuntimeError("!" * 5000)):
            result = gateway.handle_invoke({"tool_id": "mock.fail"})
        self.assertTrue(result["isError"])
        self.assertLessEqual(len(json.dumps(result, separators=(",", ":")).encode()), 1024)

    def test_fragmented_content_length_body(self):
        class ShortReader(io.BytesIO):
            def read(self, n):
                return super().read(min(2, n))

        wire = ShortReader()
        payload = {"value": "🦦"}
        mcp_probe.write_framed_message(wire, payload, "content-length")
        wire.seek(0)
        self.assertEqual(mcp_probe.read_framed_message(wire), (payload, "content-length"))

    def test_short_writes(self):
        class ShortWriter(io.BytesIO):
            def write(self, data):
                return super().write(data[:3])

        for framing in ("content-length", "ndjson"):
            with self.subTest(framing=framing):
                wire = ShortWriter()
                payload = {"value": "界"}
                mcp_probe.write_framed_message(wire, payload, framing)
                wire.seek(0)
                self.assertEqual(mcp_probe.read_framed_message(wire), (payload, framing))


class TestIndependentBoundaries(unittest.TestCase):
    def test_incomplete_or_invalid_frame_is_not_clean_eof(self):
        for data, error in (
            (b"Content-Length: 8\r\n\r\n{}", EOFError),
            (b"Content-Length: 0\r\n\r\n", ValueError),
            (b"Content-Length: 2\r\n\r\n[]", ValueError),
        ):
            with self.subTest(data=data):
                with self.assertRaises(error):
                    mcp_probe.read_framed_message(io.BytesIO(data))
        self.assertEqual(mcp_probe.read_framed_message(io.BytesIO()), (None, "ndjson"))

    def test_no_progress_write_fails_without_spinning(self):
        class StalledWriter(io.BytesIO):
            def write(self, data):
                return 0
        with self.assertRaises(BrokenPipeError):
            mcp_probe.write_framed_message(StalledWriter(), {"id": 1})

    def test_deterministic_mixed_unicode_escape_budget_matrix(self):
        import random
        rng = random.Random(20261213)
        alphabet = ['a', '界', '🦦', '"', chr(92), chr(0), chr(10), chr(31)]
        for cap in (1024, 2048, 16384):
            for size in (2, 400, 3000, 20000):
                text = ''.join(rng.choice(alphabet) for _ in range(size))
                original = {"isError": True, "content": [{"type": "text", "text": text}]}
                result = proxy.truncate_tool_result(original, cap)
                stream = io.BytesIO()
                mcp_probe.write_framed_message(stream, result)
                self.assertLessEqual(len(stream.getvalue()) - 1, cap)
                self.assertTrue(result["isError"])
                self.assertEqual(json.loads(stream.getvalue()), result)


# Answers normally, except tool 'bad' gets an unparseable Content-Length frame
# while the process stays alive.
GARBLING_SERVER = r"""
import json, sys
for line in sys.stdin:
    req = json.loads(line)
    if 'id' not in req:
        continue
    if req['method'] == 'tools/call' and req['params']['name'] == 'bad':
        sys.stdout.buffer.write(b'Content-Length: 5\r\n\r\nhello')
        sys.stdout.flush()
        continue
    result = {'content': [{'type': 'text', 'text': 'ok'}], 'isError': False}
    print(json.dumps({'jsonrpc': '2.0', 'id': req['id'], 'result': result}), flush=True)
"""


class TestAuditRegressions(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.cfg = Path(self._td.name) / "empty.json"
        self.cfg.write_text(json.dumps({"mcpServers": {}}))

    def test_malformed_host_frame_returns_parse_error_and_keeps_serving(self):
        # TS-1: one bad Content-Length frame used to raise out of serve_stdio.
        gateway = proxy.StdioDietProxy(self.cfg)
        wire_in = io.BytesIO(
            b"Content-Length: 5\r\n\r\nhello"
            b"Content-Length: 3\r\n\r\n{x}"
            b'{"jsonrpc":"2.0","id":7,"method":"ping"}\n'
        )
        wire_out = io.BytesIO()
        self.assertEqual(gateway.serve_stdio(wire_in, wire_out), 0)
        wire_out.seek(0)
        first = mcp_probe.read_framed_message(wire_out)
        second = mcp_probe.read_framed_message(wire_out)
        third = mcp_probe.read_framed_message(wire_out)
        for msg, framing in (first, second):
            self.assertEqual(framing, "content-length")
            self.assertIsNone(msg["id"])
            self.assertEqual(msg["error"]["code"], -32700)
        self.assertEqual(third, ({"jsonrpc": "2.0", "id": 7, "result": {}}, "ndjson"))

    def test_jsonrpc_batch_is_answered_not_dropped(self):
        # TS-2: an NDJSON batch was skipped silently; a framed one killed the proxy.
        gateway = proxy.StdioDietProxy(self.cfg)
        batch = [
            {"jsonrpc": "2.0", "id": 1, "method": "ping"},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            5,
        ]
        for framing in ("ndjson", "content-length"):
            with self.subTest(framing=framing):
                wire_in = io.BytesIO()
                mcp_probe.write_framed_message(wire_in, batch, framing)
                wire_in.write(b"[]\n")
                wire_in.seek(0)
                wire_out = io.BytesIO()
                self.assertEqual(gateway.serve_stdio(wire_in, wire_out), 0)
                wire_out.seek(0)
                replies, got_framing = mcp_probe.read_framed_message(wire_out, allow_batch=True)
                self.assertEqual(got_framing, framing)
                self.assertEqual([r["id"] for r in replies], [1, 2, None])
                self.assertEqual(replies[0]["result"], {})
                self.assertEqual(len(replies[1]["result"]["tools"]), 2)
                self.assertEqual(replies[2]["error"]["code"], -32600)
                empty, _ = mcp_probe.read_framed_message(wire_out)
                self.assertEqual(empty["error"]["code"], -32600)
                self.assertEqual(mcp_probe.read_framed_message(wire_out), (None, "ndjson"))

    @unittest.skipIf(sys.platform.startswith("win"), "POSIX signal semantics")
    def test_sigterm_stops_idle_proxy(self):
        # TS-3: PEP 475 retried the blocked stdin read, so SIGTERM was ignored.
        import signal
        import subprocess
        import time

        script = Path(__file__).resolve().parents[1] / "scripts" / "stdio_diet_proxy.py"
        proc = subprocess.Popen(
            [sys.executable, str(script), "--config", str(self.cfg)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        try:
            proc.stdin.write(b'{"jsonrpc":"2.0","id":1,"method":"ping"}\n')
            proc.stdin.flush()
            self.assertIn(b'"id":1', proc.stdout.readline())  # handler installed, now idle
            time.sleep(0.2)
            proc.send_signal(signal.SIGTERM)
            self.assertEqual(proc.wait(timeout=5), 0)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                pipe.close()

    def test_unparseable_upstream_frame_does_not_wedge_server(self):
        # TS-4: the stdout pump died but the live process stayed pooled, so
        # every later call to that server timed out.
        cfg = Path(self._td.name) / "garble.json"
        server = {"command": sys.executable, "args": ["-I", "-S", "-c", GARBLING_SERVER]}
        cfg.write_text(json.dumps({"mcpServers": {"s": server}}))
        gateway = proxy.StdioDietProxy(cfg, timeout=5)
        try:
            bad = gateway.handle_invoke({"tool_id": "s.bad"})
            self.assertTrue(bad["isError"])
            self.assertEqual(gateway.pool.active_servers(), {})
            good = gateway.handle_invoke({"tool_id": "s.good"})
            self.assertFalse(good["isError"])
            self.assertEqual(good["content"][0]["text"], "ok")
        finally:
            gateway.pool.close_all()

    def test_upstream_pipe_reads_are_chunked_not_bytewise(self):
        # TS-5: bufsize=0 pipes made FileIO.readline() do one read(2) per byte.
        class CountingRaw(io.BytesIO):
            calls = 0

            def read(self, n=-1):
                CountingRaw.calls += 1
                return super().read(min(n, 4096) if n and n > 0 else n)

        body = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"t": "x" * 1_000_000}}).encode()
        raw = CountingRaw(b"noise banner\n" + body + b"\n" + b"Content-Length: 2\r\n\r\n{}" + b"tail")
        reader = mcp_probe._ChunkedPipeReader(raw)
        msg, framing = mcp_probe.read_framed_message(reader)
        self.assertEqual((len(msg["result"]["t"]), framing), (1_000_000, "ndjson"))
        self.assertLess(CountingRaw.calls, 1000)  # ~250 chunk reads, not ~1M byte reads
        self.assertEqual(mcp_probe.read_framed_message(reader), ({}, "content-length"))
        self.assertEqual(reader.readline(), b"tail")
        self.assertEqual(reader.readline(), b"")

    def test_large_upstream_reply_does_not_time_out(self):
        # TS-5 end to end: a 10 MB reply took ~4 s on the byte-wise pipe reader.
        server_src = (
            "import json, sys\n"
            "for line in sys.stdin:\n"
            "    req = json.loads(line)\n"
            "    if 'id' not in req:\n"
            "        continue\n"
            "    sys.stderr.write('e' * 100 + '\\n')\n"
            "    big = 'x' * (10_000_000 if req['method'] == 'tools/call' else 1)\n"
            "    print(json.dumps({'jsonrpc': '2.0', 'id': req['id'],"
            " 'result': {'content': [{'type': 'text', 'text': big}]}}), flush=True)\n"
        )
        cfg = Path(self._td.name) / "big.json"
        server = {"command": sys.executable, "args": ["-I", "-S", "-c", server_src]}
        cfg.write_text(json.dumps({"mcpServers": {"s": server}}))
        gateway = proxy.StdioDietProxy(cfg, timeout=3)
        try:
            result = gateway.handle_invoke({"tool_id": "s.big"})
        finally:
            gateway.pool.close_all()
        self.assertFalse(result["isError"], result["content"][-1]["text"][:200])
        self.assertTrue(result["_mcp_diet"]["truncated"])
        self.assertGreater(result["_mcp_diet"]["original_bytes"], 10_000_000)
