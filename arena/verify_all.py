#!/usr/bin/env python3
"""hardfence Deterministic Benchmark Arena & Zero-Network Self-Audit."""

from __future__ import annotations

import ast
import os
import platform
import subprocess
import sys
import time
import unittest
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FORBIDDEN_NET_MODULES = {
    "urllib",
    "socket",
    "http",
    "ftplib",
    "smtplib",
    "ssl",
    "xmlrpc",
    "requests",
    "httpx",
    "aiohttp",
    "websockets",
}

SKILLS = [
    ("token-autopsy", "skills/token-autopsy/tests", ["skills/token-autopsy/scripts/autopsy_cli.py", "--demo", "--json"]),
    ("mcp-diet", "skills/mcp-diet/tests", ["skills/mcp-diet/scripts/mcp_diet_cli.py", "demo", "--json"]),
    ("egress-shield", "skills/egress-shield/tests", ["skills/egress-shield/scripts/egress_cli.py", "demo", "--json"]),
    ("atomic-edit-guard", "skills/atomic-edit-guard/tests", ["skills/atomic-edit-guard/scripts/atomic_cli.py", "demo", "--json"]),
    ("slop-gate", "skills/slop-gate/tests", ["skills/slop-gate/scripts/slop_gate_cli.py", "demo", "--json"]),
]


def audit_zero_network_imports() -> List[str]:
    """AST-verify that NO Python file in the repository imports any network library."""
    violations: List[str] = []
    for py_file in sorted(ROOT.rglob("*.py")):
        if ".hardfence" in py_file.parts or "__pycache__" in py_file.parts:
            continue
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in FORBIDDEN_NET_MODULES:
                        violations.append(f"{py_file.relative_to(ROOT)}:{node.lineno} imports '{alias.name}'")
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                if top in FORBIDDEN_NET_MODULES:
                    violations.append(f"{py_file.relative_to(ROOT)}:{node.lineno} imports from '{node.module}'")
    return violations


def run_unittest_dir(test_dir: Path) -> Tuple[int, int, float]:
    t0 = time.perf_counter()
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(test_dir), pattern="test_*.py", top_level_dir=str(test_dir))
    stream = open(os.devnull, "w", encoding="utf-8")
    try:
        runner = unittest.TextTestRunner(stream=stream, verbosity=0)
        result = runner.run(suite)
    finally:
        stream.close()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    failed = len(result.failures) + len(result.errors)
    if failed > 0:
        for test, tb in result.failures + result.errors:
            sys.stderr.write(f"\n--- FAILURE: {test} ---\n{tb}\n")
    return result.testsRun, failed, elapsed_ms


def run_demo_timing(cmd_rel: List[str]) -> Tuple[int, float]:
    env = os.environ.copy()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{ROOT}{os.pathsep}{existing}" if existing else str(ROOT)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["HARDFENCE_NO_LEDGER"] = "1"
    env["HARDFENCE_DEMO_MODE"] = "1"
    cmd = [sys.executable, str(ROOT / cmd_rel[0]), *cmd_rel[1:]]
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if proc.returncode != 0:
        sys.stderr.write(f"\n--- DEMO FAILED: {' '.join(cmd_rel)} ---\n{proc.stderr}\n{proc.stdout}\n")
    return proc.returncode, elapsed_ms


def main() -> int:
    os.environ["HARDFENCE_NO_LEDGER"] = "1"
    print("=" * 76)
    print(f"HARDFENCE DETERMINISTIC BENCHMARK ARENA (Python {platform.python_version()} | 0 External Deps)")
    print("=" * 76)

    total_run = 0
    total_fail = 0
    demo_failures = 0

    # 1. Core & installer tests
    core_run, core_fail, core_ms = run_unittest_dir(ROOT / "arena")
    total_run += core_run
    total_fail += core_fail
    core_status = "PASS" if core_fail == 0 else "FAIL"
    print(f"[{core_status}] {'core + installer':<19} | {core_run - core_fail:>2}/{core_run:<2} tests | Suite: {core_ms:6.1f} ms")

    # 2. All 5 skills tests + live demo replay
    for slug, rel_tests, demo_cmd in SKILLS:
        test_path = ROOT / rel_tests
        if not test_path.exists():
            print(f"[FAIL] {slug:<19} | missing test directory {rel_tests}")
            total_fail += 1
            continue
        run_cnt, fail_cnt, suite_ms = run_unittest_dir(test_path)
        demo_rc, demo_ms = run_demo_timing(demo_cmd)
        total_run += run_cnt
        total_fail += fail_cnt
        if demo_rc != 0:
            demo_failures += 1
        status = "PASS" if (fail_cnt == 0 and demo_rc == 0 and run_cnt > 0) else "FAIL"
        print(
            f"[{status}] {slug:<19} | {run_cnt - fail_cnt:>2}/{run_cnt:<2} tests | "
            f"Demo: {'OK' if demo_rc == 0 else 'ERR'} ({demo_ms:6.1f} ms)"
        )

    # 3. Zero-network AST audit
    net_violations = audit_zero_network_imports()
    net_status = "PASS" if not net_violations else "FAIL"
    print("-" * 76)
    print(f"[{net_status}] Zero-Network AST Audit: {len(net_violations)} forbidden network import(s)")
    for v in net_violations:
        print(f"       VIOLATION: {v}")

    print("-" * 76)
    passed = total_run - total_fail
    print(
        f"TOTAL: {passed}/{total_run} TESTS PASSED | "
        f"Demos OK: {len(SKILLS) - demo_failures}/{len(SKILLS)} | "
        f"Runtime network / provider usage: not measured"
    )
    print("=" * 76)

    if total_fail > 0 or demo_failures > 0 or net_violations:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
