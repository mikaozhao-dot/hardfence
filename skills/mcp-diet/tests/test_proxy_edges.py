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
