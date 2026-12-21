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
from typing import List, Tuple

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


# Reviewed lower bounds for this distribution, including platform skips.
# Keep suites separate so extra tests elsewhere cannot hide a missing suite.
TEST_BASELINES = {
    "core + installer": 38,
    "dashboard": 23,
    "token-autopsy": 35,
    "mcp-diet": 47,
    "egress-shield": 61,
    "atomic-edit-guard": 38,
    "slop-gate": 61,
}


def meets_test_baseline(suite: str, count: int) -> bool:
    minimum = TEST_BASELINES[suite]
    if count < minimum:
        print(f"[FAIL] {suite} ran {count} tests, below the reviewed baseline of {minimum}")
        return False
    return True


# The desktop dashboard is the single, isolated exception to the zero-network rule:
# it serves itself on 127.0.0.1 and never connects anywhere. Only these files may
# import networking modules; tests may use a loopback client to exercise it.
DASHBOARD_NET_ALLOWLIST = {
    "dashboard/server.py": {"http.client", "http.server", "urllib.parse"},
    "dashboard/tests/test_dashboard.py": {"http.client", "socket"},
}


def _imported_modules(py_file: Path) -> List[Tuple[int, str]]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    found: List[Tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.extend((node.lineno, node.module) for _ in [0])
    return found


def audit_dashboard_isolation() -> List[str]:
    """Networking only where allowlisted; guardrail engines and core never import the dashboard."""
    violations: List[str] = []
    dash = ROOT / "dashboard"
    if dash.is_dir():
        for py_file in sorted(dash.rglob("*.py")):
            if "__pycache__" in py_file.parts:
                continue
            rel = py_file.relative_to(ROOT).as_posix()
            allowed = DASHBOARD_NET_ALLOWLIST.get(rel, set())
            for lineno, mod in _imported_modules(py_file):
                if mod.split(".")[0] in FORBIDDEN_NET_MODULES and mod not in allowed:
                    violations.append(f"{rel}:{lineno} imports '{mod}' (not allowlisted)")
    sources = [ROOT / "install.py"]
    for folder in ("core", "skills"):
        sources.extend((ROOT / folder).rglob("*.py"))
    for py_file in sorted(p for p in sources if p.is_file() and "__pycache__" not in p.parts):
        for lineno, mod in _imported_modules(py_file):
            if mod.split(".")[0] == "dashboard":
                violations.append(f"{py_file.relative_to(ROOT).as_posix()}:{lineno} imports the dashboard")
    return violations


def audit_zero_network_imports() -> List[str]:
    """Check explicit imports in Hardfence sources only, even in site-packages."""
    violations: List[str] = []
    sources = [ROOT / "install.py", ROOT / "hardfence_cli.py"]
    for folder in ("core", "arena", "skills"):
        sources.extend((ROOT / folder).rglob("*.py"))
    for py_file in sorted(path for path in sources if path.is_file()):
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


class VerificationResult(unittest.TextTestResult):
    passed = 0

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed += 1

    def wasSuccessful(self):
        return self.testsRun > 0 and super().wasSuccessful()


def run_unittest_dir(test_dir: Path) -> Tuple[VerificationResult, float]:
    t0 = time.perf_counter()
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(test_dir), pattern="test_*.py", top_level_dir=str(test_dir))
    stream = open(os.devnull, "w", encoding="utf-8")
    try:
        runner = unittest.TextTestRunner(stream=stream, verbosity=0, resultclass=VerificationResult)
        result = runner.run(suite)
    finally:
        stream.close()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if not result.wasSuccessful():
        for test, tb in result.failures + result.errors:
            sys.stderr.write(f"\n--- FAILURE: {test} ---\n{tb}\n")
        for test in result.unexpectedSuccesses:
            sys.stderr.write(f"Unexpected success: {test}\n")
    return result, elapsed_ms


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
    passed = 0
    skipped = 0
    failed_suites = 0
    demo_failures = 0

    # 1. Core & installer tests
    core, core_ms = run_unittest_dir(ROOT / "arena")
    total_run += core.testsRun
    passed += core.passed
    skipped += len(core.skipped)
    core_ok = meets_test_baseline("core + installer", core.testsRun) and core.wasSuccessful()
    failed_suites += int(not core_ok)
    core_status = "PASS" if core_ok else "FAIL"
    print(f"[{core_status}] {'core + installer':<19} | {core.passed:>2}/{core.testsRun:<2} tests ({len(core.skipped)} skips) | Suite: {core_ms:6.1f} ms")

    # 1b. Desktop dashboard tests (loopback-only server, view model, packaging)
    dash_dir = ROOT / "dashboard" / "tests"
    if dash_dir.is_dir():
        dash, dash_ms = run_unittest_dir(dash_dir)
        total_run += dash.testsRun
        passed += dash.passed
        skipped += len(dash.skipped)
        dash_ok = meets_test_baseline("dashboard", dash.testsRun) and dash.wasSuccessful()
    else:
        dash_ok, dash_ms = False, 0.0
        print("[FAIL] dashboard           | missing test directory dashboard/tests")
    failed_suites += int(not dash_ok)
    if dash_dir.is_dir():
        print(f"[{'PASS' if dash_ok else 'FAIL'}] {'dashboard':<19} | {dash.passed:>2}/{dash.testsRun:<2} tests ({len(dash.skipped)} skips) | Suite: {dash_ms:6.1f} ms")

    # 2. All 5 skills tests + live demo replay
    for slug, rel_tests, demo_cmd in SKILLS:
        test_path = ROOT / rel_tests
        if not test_path.exists():
            print(f"[FAIL] {slug:<19} | missing test directory {rel_tests}")
            failed_suites += 1
            demo_failures += 1
            continue
        result, suite_ms = run_unittest_dir(test_path)
        demo_rc, demo_ms = run_demo_timing(demo_cmd)
        total_run += result.testsRun
        passed += result.passed
        skipped += len(result.skipped)
        suite_ok = meets_test_baseline(slug, result.testsRun) and result.wasSuccessful()
        failed_suites += int(not suite_ok)
        if demo_rc != 0:
            demo_failures += 1
        status = "PASS" if (suite_ok and demo_rc == 0) else "FAIL"
        print(
            f"[{status}] {slug:<19} | {result.passed:>2}/{result.testsRun:<2} tests ({len(result.skipped)} skips) | "
            f"Demo: {'OK' if demo_rc == 0 else 'ERR'} ({demo_ms:6.1f} ms)"
        )

    # 3. Zero-network AST audit
    net_violations = audit_zero_network_imports()
    net_status = "PASS" if not net_violations else "FAIL"
    print("-" * 76)
    print(f"[{net_status}] Explicit import audit: {len(net_violations)} forbidden network import(s)")
    for v in net_violations:
        print(f"       VIOLATION: {v}")
    iso_violations = audit_dashboard_isolation()
    iso_status = "PASS" if not iso_violations else "FAIL"
    print(f"[{iso_status}] Dashboard isolation: loopback server confined to dashboard/server.py; engines never import it")
    for v in iso_violations:
        print(f"       VIOLATION: {v}")

    print("-" * 76)
    print(
        f"TOTAL: {passed}/{total_run} TESTS PASSED | Skips: {skipped} | "
        f"Demos OK: {len(SKILLS) - demo_failures}/{len(SKILLS)} | "
        f"Runtime network / provider usage: not measured"
    )
    print("=" * 76)

    if failed_suites > 0 or demo_failures > 0 or net_violations or iso_violations:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
