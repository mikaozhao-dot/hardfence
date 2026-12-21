#!/usr/bin/env python3
"""Standard MCP JSON-RPC 2.0 stdio transparent folding proxy (zero dependencies).

Exposes only 2 micro-kernel tools to the host agent (~390 tokens total):
  1. mcp_discover(query, top_k=4) -> BM25 Top-K lookup with minified schemas
  2. mcp_invoke(tool_id, arguments) -> lazy-spawn upstream server + 16KB output guard

Usage:
  python3 stdio_diet_proxy.py --config /path/to/mcp.json
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_SCRIPTS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPTS_DIR.parents[2]
for _p in (str(_SCRIPTS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bm25_index import BM25ToolIndex  # noqa: E402
from mcp_probe import (  # noqa: E402
    MCP_PROTOCOL_VERSION,
    PROXY_MICROKERNEL_TOOLS,
    StdioJsonRpcClient,
    _resolve_command_and_args,
    audit_config,
    load_mcp_config,
    read_framed_message,
    write_framed_message,
)
from schema_minifier import estimate_tokens, minify_tool_schema  # noqa: E402

DEFAULT_MAX_RESPONSE_BYTES = 16 * 1024  # 16KB


def _compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def truncate_tool_result(
    result: Dict[str, Any],
    max_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
) -> Dict[str, Any]:
    """Cap compact UTF-8 result JSON, excluding the host's JSON-RPC envelope."""
    serialized = _compact(result)
    orig_bytes = len(serialized.encode("utf-8"))
    if orig_bytes <= max_bytes:
        return result

    notice = (
        f"\n\n[TRUNCATED by hardfence/mcp-diet: response was {orig_bytes:,} bytes "
        f"(> {max_bytes:,}B limit). Narrow your query or pass pagination arguments "
        f"(e.g. limit, page, cursor, offset) to retrieve smaller slices.]"
    )
    tail = {"type": "text", "text": notice}
    capped = {
        "content": [tail],
        "isError": bool(result.get("isError", False)),
        "_mcp_diet": {
            "truncated": True,
            "original_bytes": orig_bytes,
            "max_bytes": max_bytes,
        },
    }
    # Reserve the entire envelope and a final text item before adding any data.
    remaining = max_bytes - len(_compact(capped).encode("utf-8"))
    if remaining < 0:  # Direct helper calls only; proxy enforces at least 1024.
        tail["text"] = "[TRUNCATED]"
        if len(_compact(capped).encode("utf-8")) > max_bytes:
            raise ValueError("max_bytes too small for truncation metadata")
        return capped

    content = result.get("content")
    prefix = []
    fragment = ""
    if isinstance(content, list) and content:
        for item in content:
            if not isinstance(item, dict):
                continue
            compact = _compact(item)
            size = len(compact.encode("utf-8")) + 1  # comma before the tail
            if size > remaining:
                text = item.get("text")
                fragment = text if item.get("type") == "text" and isinstance(text, str) else compact
                break
            prefix.append(item)
            remaining -= size
    else:
        fragment = serialized

    # Each code point costs at least one byte. Count escaping inside a JSON
    # string (excluding its two quotes), including for embedded structured data.
    lo, hi = 0, min(len(fragment), remaining)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if len(_compact(fragment[:mid]).encode("utf-8")) - 2 <= remaining:
            lo = mid
        else:
            hi = mid - 1
    tail["text"] = fragment[:lo] + notice
    capped["content"] = prefix + [tail]
    return capped


class _StopServing(Exception):
    """Raised by the SIGTERM/SIGINT handler to break a blocking stdin read."""


class UpstreamPool:
    """Lazy-spawning, connection-reusing pool of upstream stdio MCP servers."""

    def __init__(
        self,
        servers_map: Dict[str, Dict[str, Any]],
        config_dir: Path,
        timeout: float = 15.0,
    ) -> None:
        self._servers_map = servers_map
        self._config_dir = config_dir
        self._timeout = timeout
        self._clients: Dict[str, StdioJsonRpcClient] = {}
        self._lock = threading.Lock()

    def get_or_spawn(self, server_name: str) -> StdioJsonRpcClient:
        with self._lock:
            existing = self._clients.get(server_name)
            if existing is not None:
                if existing.is_alive() and existing.reader_alive():
                    return existing
                del self._clients[server_name]
                existing.close()

            if server_name not in self._servers_map:
                known = ", ".join(sorted(self._servers_map.keys())) or "(none)"
                raise KeyError(f"Unknown upstream MCP server '{server_name}'. Available: {known}")

            cfg = self._servers_map[server_name]
            if cfg.get("disabled") is True:
                raise RuntimeError(f"Upstream MCP server '{server_name}' is disabled in config")
            if "command" not in cfg:
                raise RuntimeError(f"Upstream MCP server '{server_name}' is not a stdio server")

            argv, cwd, env = _resolve_command_and_args(cfg, config_dir=self._config_dir)
            client = StdioJsonRpcClient(argv=argv, cwd=cwd, env=env)
            client.start()
            try:
                client.initialize(timeout=self._timeout)
            except Exception:
                client.close()
                raise

            self._clients[server_name] = client
            return client

    def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        client = self.get_or_spawn(server_name)
        try:
            return client.call_tool(tool_name, arguments=arguments, timeout=self._timeout)
        except (RuntimeError, OSError):
            # A lost reply can follow a committed mutation. Only a future,
            # explicit call may spawn a replacement and issue another request.
            if not client.is_alive() or not client.reader_alive():
                with self._lock:
                    if self._clients.get(server_name) is client:
                        del self._clients[server_name]
                        client.close()
            raise

    def active_servers(self) -> Dict[str, Optional[int]]:
        with self._lock:
            return {
                name: cli.pid
                for name, cli in self._clients.items()
                if cli.is_alive()
            }

    def close_all(self) -> None:
        with self._lock:
            clients = list(self._clients.values())
            self._clients.clear()
        for cli in clients:
            try:
                cli.close()
            except Exception:
                pass


class StdioDietProxy:
    """MCP JSON-RPC 2.0 folding gateway exposing mcp_discover + mcp_invoke."""

    def __init__(
        self,
        config_path: Path,
        max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
        timeout: float = 15.0,
    ) -> None:
        self.config_path = config_path.resolve()
        self.max_response_bytes = max(1024, int(max_response_bytes))
        self.timeout = float(timeout)
        self.servers_map = load_mcp_config(self.config_path)
        self.pool = UpstreamPool(
            servers_map=self.servers_map,
            config_dir=self.config_path.parent,
            timeout=self.timeout,
        )
        self._index = BM25ToolIndex()
        self._indexed = False
        self._index_lock = threading.Lock()
        self._index_stats: Dict[str, Any] = {}

    def ensure_index(self) -> None:
        """Build in-memory BM25 index lazily on first discovery call."""
        with self._index_lock:
            if self._indexed:
                return
            report = audit_config(self.config_path, timeout=self.timeout)
            entries: List[Tuple[str, Dict[str, Any]]] = []
            for srv in report.servers:
                if srv.status == "ok":
                    for tool in srv.tools:
                        entries.append((srv.server, tool))
            self._index.build(entries)
            self._index_stats = {
                "total_servers": report.total_servers,
                "healthy_servers": report.healthy_servers,
                "total_tools": report.total_tools,
                "raw_schema_tokens": report.before_tokens,
                "proxy_tokens": report.after_tokens,
                "reduction_pct": round(report.reduction_pct, 2),
            }
            self._indexed = True
            if os.environ.get("HARDFENCE_DEMO_MODE") != "1" and os.environ.get("HARDFENCE_NO_LEDGER") != "1":
                try:
                    saved = max(0, int(report.before_tokens) - int(report.after_tokens))
                    if saved > 0:
                        from core.savings_ledger import record_saving_event

                        record_saving_event(
                            skill="mcp-diet",
                            action="schema_fold",
                            tokens_saved=saved,
                            note=f"Folded {report.total_tools} tools ({report.before_tokens} -> {report.after_tokens} tok)",
                        )
                except Exception:
                    pass

    def handle_discover(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        query = str(arguments.get("query", "")).strip()
        if not query:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "Error: 'query' argument is required and must be a non-empty string.",
                    }
                ],
                "isError": True,
            }

        raw_top_k = arguments.get("top_k", 4)
        try:
            top_k = max(1, min(12, int(raw_top_k)))
        except (TypeError, ValueError):
            top_k = 4

        server_filter = str(arguments.get("server", "")).strip().lower()
        self.ensure_index()
        if server_filter:
            all_hits = self._index.search(query=query, top_k=max(top_k * 6, self._index.size))
            hits = [h for h in all_hits if h.server.lower() == server_filter][:top_k]
        else:
            hits = self._index.search(query=query, top_k=top_k)

        matches: List[Dict[str, Any]] = []
        for hit in hits:
            minified = minify_tool_schema(hit.tool)
            matches.append(
                {
                    "tool_id": hit.tool_id,
                    "server": hit.server,
                    "name": hit.name,
                    "score": hit.score,
                    "description": minified.get("description", ""),
                    "inputSchema": minified.get("inputSchema", {}),
                }
            )

        payload = {
            "query": query,
            "returned": len(matches),
            "catalog_size": self._index.size,
            "search_ms": hits[0].elapsed_ms if hits else 0.0,
            "matches": matches,
            "hint": "Call mcp_invoke(tool_id='<server>.<tool>', arguments={...}) to execute.",
        }
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(payload, ensure_ascii=False, indent=2),
                }
            ],
            "isError": False,
        }

    def handle_invoke(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        tool_id = str(arguments.get("tool_id", "")).strip()
        if not tool_id or "." not in tool_id:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Error: 'tool_id' must be formatted as '<server>.<tool_name>'. "
                            "Call mcp_discover first to obtain valid tool_ids."
                        ),
                    }
                ],
                "isError": True,
            }

        server_name, tool_name = tool_id.split(".", 1)
        tool_args = arguments.get("arguments", {})
        if tool_args is None:
            tool_args = {}
        if not isinstance(tool_args, dict):
            return {
                "content": [
                    {
                        "type": "text",
                        "text": "Error: 'arguments' must be a JSON object.",
                    }
                ],
                "isError": True,
            }

        try:
            upstream_result = self.pool.call_tool(server_name, tool_name, tool_args)
        except Exception as exc:
            upstream_result = {
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Invocation failed. Outcome may be unknown. Verify before retrying. "
                            f"Error invoking '{tool_id}': {exc}"
                        ),
                    }
                ],
                "isError": True,
            }

        return truncate_tool_result(upstream_result, max_bytes=self.max_response_bytes)

    def handle_message(self, msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process one incoming JSON-RPC 2.0 request/notification; return response or None."""
        req_id = msg.get("id")
        method = str(msg.get("method", ""))
        params = msg.get("params")
        if not isinstance(params, dict):
            params = {}

        # Notifications have no id and expect no response
        if req_id is None and method.startswith("notifications/"):
            return None

        if method == "initialize":
            client_proto = str(params.get("protocolVersion") or MCP_PROTOCOL_VERSION)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": client_proto,
                    "capabilities": {
                        "tools": {"listChanged": False},
                    },
                    "serverInfo": {
                        "name": "hardfence-mcp-diet",
                        "version": "1.1.0",
                    },
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": PROXY_MICROKERNEL_TOOLS,
                },
            }

        if method == "tools/call":
            tool_name = str(params.get("name", ""))
            tool_args = params.get("arguments")
            if not isinstance(tool_args, dict):
                tool_args = {}

            if tool_name == "mcp_discover":
                res = self.handle_discover(tool_args)
            elif tool_name == "mcp_invoke":
                res = self.handle_invoke(tool_args)
            else:
                res = {
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                f"Unknown proxy tool '{tool_name}'. "
                                "Use 'mcp_discover' to find tools and 'mcp_invoke' to run them."
                            ),
                        }
                    ],
                    "isError": True,
                }
            return {"jsonrpc": "2.0", "id": req_id, "result": res}

        if req_id is None:
            return None

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {
                "code": -32601,
                "message": f"Method not found: {method}",
            },
        }

    def _safe_handle(self, msg: Any) -> Optional[Dict[str, Any]]:
        """handle_message() that turns proxy crashes into JSON-RPC errors."""
        if not isinstance(msg, dict):
            return {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32600, "message": "Invalid Request: expected a JSON object"},
            }
        try:
            return self.handle_message(msg)
        except Exception as exc:
            req_id = msg.get("id")
            if req_id is None:
                return None
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32603, "message": f"Internal proxy error: {exc}"},
            }

    def serve_stdio(self, in_stream: Any = None, out_stream: Any = None) -> int:
        """Serve JSON-RPC 2.0 over stdio until EOF or termination signal."""
        stdin = in_stream if in_stream is not None else sys.stdin.buffer
        stdout = out_stream if out_stream is not None else sys.stdout.buffer

        stop_requested = False
        blocked_in_read = False

        def _handle_signal(_signum: int, _frame: Any) -> None:
            nonlocal stop_requested
            stop_requested = True
            # PEP 475 retries an interrupted read(), so an idle proxy would
            # otherwise ignore SIGTERM until the host sent another message.
            if blocked_in_read:
                raise _StopServing()

        prev_sigterm = None
        prev_sigint = None
        try:
            prev_sigterm = signal.signal(signal.SIGTERM, _handle_signal)
            prev_sigint = signal.signal(signal.SIGINT, _handle_signal)
        except Exception:
            pass

        try:
            while not stop_requested:
                blocked_in_read = True
                try:
                    msg, framing = read_framed_message(stdin, allow_batch=True)
                except EOFError:
                    break
                except (ValueError, UnicodeError) as exc:
                    # A malformed Content-Length frame was fully consumed; report
                    # a JSON-RPC parse error and keep serving instead of dying.
                    blocked_in_read = False
                    write_framed_message(
                        stdout,
                        {
                            "jsonrpc": "2.0",
                            "id": None,
                            "error": {"code": -32700, "message": f"Parse error: {exc}"},
                        },
                        framing="content-length",
                    )
                    continue
                finally:
                    blocked_in_read = False
                if msg is None:
                    break
                if isinstance(msg, list):
                    # JSON-RPC 2.0 batch: answer every request in one array,
                    # never silently drop it (the host would wait forever).
                    replies = [r for r in (self._safe_handle(m) for m in msg) if r is not None]
                    if not msg:
                        replies = {
                            "jsonrpc": "2.0",
                            "id": None,
                            "error": {"code": -32600, "message": "Invalid Request: empty batch"},
                        }
                    if replies:
                        write_framed_message(stdout, replies, framing=framing)
                    continue
                response = self._safe_handle(msg)

                if response is not None:
                    write_framed_message(stdout, response, framing=framing)
        except _StopServing:
            pass
        finally:
            self.pool.close_all()
            try:
                if prev_sigterm is not None:
                    signal.signal(signal.SIGTERM, prev_sigterm)
                if prev_sigint is not None:
                    signal.signal(signal.SIGINT, prev_sigint)
            except Exception:
                pass
        return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stdio_diet_proxy",
        description="hardfence mcp-diet transparent stdio MCP folding proxy.",
    )
    parser.add_argument(
        "--config",
        required=True,
        help="Path to upstream MCP JSON config (e.g. .mcp.pre-hardfence.bak.json).",
    )
    parser.add_argument(
        "--max-response-bytes",
        type=int,
        default=DEFAULT_MAX_RESPONSE_BYTES,
        help=f"Maximum response bytes before auto-truncation (default: {DEFAULT_MAX_RESPONSE_BYTES}).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=15.0,
        help="Per-request upstream timeout in seconds (default: 15.0).",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    cfg_path = Path(args.config)
    if not cfg_path.is_file():
        sys.stderr.write(f"[mcp-diet] Config file not found: {cfg_path}\n")
        return 1
    proxy = StdioDietProxy(
        config_path=cfg_path,
        max_response_bytes=args.max_response_bytes,
        timeout=args.timeout,
    )
    return proxy.serve_stdio()


if __name__ == "__main__":
    raise SystemExit(main())
