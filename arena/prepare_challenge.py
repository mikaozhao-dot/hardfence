#!/usr/bin/env python3
"""Prepare identical disposable exam workspaces from a pinned Git revision.
No model calls or external network. Use a fresh, privately held exam.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tarfile
import io
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--exam", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("candidates", nargs="+")
    args = parser.parse_args()
    if len(set(args.candidates)) != len(args.candidates) or not all(
        re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", n) for n in args.candidates
    ):
        parser.error("candidate names must be unique simple directory names")
    root = Path(__file__).resolve().parents[1]
    def git(*argv: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(root), *argv])
    commit = git("rev-parse", "--verify", args.revision + "^{commit}").decode().strip()
    tree = git("rev-parse", commit + "^{tree}").decode().strip()
    exam = args.exam.read_bytes()
    archive = git("archive", "--format=tar", commit)
    output = args.output.resolve()
    if output == root or root in output.parents:
        parser.error("output must be outside the source repository")
    output.mkdir(parents=True, exist_ok=False)
    for name in args.candidates:
        dest = output / name
        dest.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            # Reject links and special files: candidate workspaces must be self-contained.
            for member in tar.getmembers():
                if not (member.isfile() or member.isdir()):
                    raise ValueError("unsupported archive entry: " + member.name)
                target = (dest / member.name).resolve()
                if not target.is_relative_to(dest):
                    raise ValueError("archive entry escapes workspace")
            tar.extractall(dest)
        (dest / "EXAM.md").write_bytes(exam)
    manifest = {"commit": commit, "tree": tree,
                "exam_sha256": hashlib.sha256(exam).hexdigest(),
                "candidates": args.candidates, "model_calls": 0,
                "note": "Source archive only; use OS isolation for candidate execution."}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
