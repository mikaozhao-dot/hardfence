"""Record comparable unittest method outcomes inside a disposable test workspace.

This script executes Python. Use a separate sandbox per reviewed implementation.
Only compare results prepared by a trusted operator. See AGENT_EVALUATION.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

OUTCOMES = ("pass", "skip", "expected_failure", "unexpected_success", "fail", "error")


def _methods(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from _methods(test)
        else:
            yield test.id()


def record(suite: unittest.TestSuite) -> dict[str, str]:
    """Collapse subtests into their parent. Never infer success from silence."""
    methods = list(_methods(suite))
    if not methods or len(methods) != len(set(methods)):
        raise ValueError("empty suite or duplicate test IDs")
    results = {}

    class Recorder(unittest.TestResult):
        def addSuccess(self, test):
            results[test.id()] = "pass"

    outcome = Recorder()
    suite.run(outcome)
    # Later buckets take precedence when a method has multiple failing subtests.
    for status, tests in (
        ("skip", (t for t, _ in outcome.skipped)),
        ("expected_failure", (t for t, _ in outcome.expectedFailures)),
        ("unexpected_success", outcome.unexpectedSuccesses),
        ("fail", (t for t, _ in outcome.failures)),
        ("error", (t for t, _ in outcome.errors)),
    ):
        for test in tests:
            parent = getattr(test, "test_case", test)
            results[parent.id()] = status
    if set(results) != set(methods) or outcome.testsRun != len(methods):
        raise ValueError("incomplete suite or fixture error")
    return results


def suite_digest(files: dict[str, str]) -> str:
    if not files or not all(re.fullmatch("[0-9a-f]{64}", value) for value in files.values()):
        raise ValueError("empty or malformed file manifest")
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def compare(reports: list[dict]) -> list[dict[str, int]]:
    if len(reports) < 2:
        raise ValueError("supply at least two reports")
    digest = reports[0]["suite_sha256"]
    if not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("invalid suite digest")
    counts = []
    for report in reports:
        if suite_digest(report["test_files"]) != report["suite_sha256"]:
            raise ValueError("test manifest does not match digest")
        if any(report[k] != reports[0][k] for k in ("python", "system")):
            raise ValueError("different Python version or operating system")
        cases = report["cases"]
        if report["suite_sha256"] != digest or not cases or cases.keys() != reports[0]["cases"].keys():
            raise ValueError("different test sources or method IDs")
        if not set(cases.values()).issubset(OUTCOMES):
            raise ValueError("unknown outcome")
        counts.append(dict(Counter(cases.values())))
    return counts


def collect(directories: list[str]) -> dict:
    root = Path.cwd().resolve()
    sys.path.insert(0, str(root))
    files = {}
    suite = unittest.TestSuite()
    for name in sorted(directories):
        folder = (root / name).resolve()
        folder.relative_to(root)
        sources = sorted(folder.glob("test_*.py"))
        if not sources:
            raise ValueError(f"no test modules in {name}")
        sys.path.insert(0, str(folder))
        for source in sources:
            key = source.relative_to(root).as_posix()
            files[key] = hashlib.sha256(source.read_bytes()).hexdigest()
            module = source.stem
            if module in sys.modules:
                raise ValueError(f"duplicate test module: {module}")
            loader = unittest.TestLoader()
            suite.addTests(loader.loadTestsFromName(module))
            if loader.errors or Path(sys.modules[module].__file__).resolve() != source:
                raise ValueError(f"test import failed or shadowed: {key}")
    digest = suite_digest(files)
    return {"suite_sha256": digest, "test_files": files, "cases": record(suite),
            "python": platform.python_version(), "system": platform.system()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    run = commands.add_parser("record")
    run.add_argument("directories", nargs="+")
    run.add_argument("--output", type=Path, required=True)
    view = commands.add_parser("compare")
    view.add_argument("reports", type=Path, nargs="+")
    args = parser.parse_args()
    if args.action == "record":
        data = collect(args.directories)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write("\n")
        print(json.dumps(dict(Counter(data["cases"].values()))))
    else:
        reports = [json.loads(path.read_text(encoding="utf-8")) for path in args.reports]
        for path, counts in zip(args.reports, compare(reports)):
            print(path.name, json.dumps(counts))


if __name__ == "__main__":
    main()
