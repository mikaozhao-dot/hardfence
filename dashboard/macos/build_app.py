#!/usr/bin/env python3
"""Build "Hardfence.app" (a double-clickable macOS app) from a clean checkout.

Standard library only; runs on macOS or Linux (the bundle is plain files plus a
shell launcher, so it is architecture-independent: Apple Silicon and Intel).

    python3 dashboard/macos/build_app.py                 # -> dist/Hardfence.app
    python3 dashboard/macos/build_app.py --install       # also copy to ~/Applications
    python3 dashboard/macos/build_app.py --zip           # also write dist/Hardfence-mac.zip

The bundle embeds a copy of ``core/`` and ``dashboard/`` (no tests), so it keeps
working after you move it. It reads the same ledger the guardrails write.
"""

from __future__ import annotations

import argparse
import os
import plistlib
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parents[2]
APP_NAME = "Hardfence"
EXECUTABLE = "Hardfence"
BUNDLE_ID = "dev.hardfence.dashboard"
PACKAGES = ("core", "dashboard")
_SKIP_DIRS = {"__pycache__", "tests", "macos"}


def _version() -> str:
    sys.path.insert(0, str(ROOT))
    try:
        from dashboard import __version__

        return __version__
    finally:
        sys.path.pop(0)


def info_plist(version: str) -> dict:
    return {
        "CFBundleName": APP_NAME,
        "CFBundleDisplayName": APP_NAME,
        "CFBundleIdentifier": BUNDLE_ID,
        "CFBundleVersion": version,
        "CFBundleShortVersionString": version,
        "CFBundleExecutable": EXECUTABLE,
        "CFBundlePackageType": "APPL",
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleIconFile": "AppIcon",
        "LSMinimumSystemVersion": "11.0",
        # Background helper: no Dock icon; the UI is the browser page.
        "LSUIElement": True,
        "NSHighResolutionCapable": True,
        "LSApplicationCategoryType": "public.app-category.developer-tools",
        "NSHumanReadableCopyright": "MIT License. Runs locally; sends nothing anywhere.",
    }


def _copy_tree(src: Path, dst: Path) -> None:
    def _ignore(directory: str, names: List[str]) -> List[str]:
        del directory
        return [n for n in names if n in _SKIP_DIRS or n.endswith((".pyc", ".pyo"))]

    shutil.copytree(src, dst, ignore=_ignore)


def _write_icns(path: Path) -> bool:
    """Best effort: render icon.svg to .icns with macOS tools (qlmanage/sips/iconutil). Optional."""
    if sys.platform != "darwin":
        return False
    svg = ROOT / "dashboard" / "static" / "icon.svg"
    work = path.parent / "AppIcon.iconset"
    try:
        work.mkdir(exist_ok=True)
        tmp_png = path.parent / "icon_1024.png"
        subprocess.run(["/usr/bin/qlmanage", "-t", "-s", "1024", "-o", str(path.parent), str(svg)],
                       check=True, capture_output=True, timeout=60)
        rendered = path.parent / (svg.name + ".png")
        rendered.rename(tmp_png)
        for size in (16, 32, 128, 256, 512):
            for scale in (1, 2):
                px = size * scale
                name = f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"
                subprocess.run(["/usr/bin/sips", "-z", str(px), str(px), str(tmp_png), "--out", str(work / name)],
                               check=True, capture_output=True, timeout=60)
        subprocess.run(["/usr/bin/iconutil", "-c", "icns", str(work), "-o", str(path)], check=True, capture_output=True, timeout=60)
        tmp_png.unlink()
        return True
    except Exception:
        return False
    finally:
        shutil.rmtree(work, ignore_errors=True)


def build(out_dir: Path, *, sign: bool = True) -> Path:
    app = out_dir / f"{APP_NAME}.app"
    if app.exists():
        shutil.rmtree(app)
    contents = app / "Contents"
    macos = contents / "MacOS"
    resources = contents / "Resources"
    macos.mkdir(parents=True)
    (resources / "app").mkdir(parents=True)

    with open(contents / "Info.plist", "wb") as fh:
        plistlib.dump(info_plist(_version()), fh)
    (contents / "PkgInfo").write_text("APPL????", encoding="ascii")

    launcher = macos / EXECUTABLE
    shutil.copyfile(Path(__file__).with_name("launcher.sh"), launcher)
    launcher.chmod(launcher.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH | stat.S_IRGRP | stat.S_IROTH)

    for pkg in PACKAGES:
        _copy_tree(ROOT / pkg, resources / "app" / pkg)
    shutil.copyfile(ROOT / "LICENSE", resources / "LICENSE")
    _write_icns(resources / "AppIcon.icns")

    if sign and sys.platform == "darwin" and Path("/usr/bin/codesign").exists():
        # Ad-hoc signature: not notarized, but gives the bundle a stable identity.
        subprocess.run(["/usr/bin/codesign", "--force", "--deep", "--sign", "-", str(app)], capture_output=True, check=False)
    return app


def make_zip(app: Path, dest: Path) -> Path:
    """Zip the bundle preserving the executable bit (use `ditto` on macOS when present)."""
    if dest.exists():
        dest.unlink()
    if sys.platform == "darwin" and Path("/usr/bin/ditto").exists():
        subprocess.run(["/usr/bin/ditto", "-c", "-k", "--keepParent", str(app), str(dest)], check=True)
        return dest
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(app.rglob("*")):
            arc = str(path.relative_to(app.parent))
            info = zipfile.ZipInfo.from_file(path, arc)
            if path.is_file():
                with open(path, "rb") as fh:
                    zf.writestr(info, fh.read())
            else:
                zf.writestr(info, b"")
    return dest


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Build the Hardfence macOS app bundle")
    parser.add_argument("--out", default=str(ROOT / "dist"), help="Output folder (default: ./dist)")
    parser.add_argument("--install", action="store_true", help="Copy the app to ~/Applications")
    parser.add_argument("--zip", action="store_true", help="Also produce a zip for sharing")
    parser.add_argument("--no-sign", action="store_true", help="Skip the ad-hoc codesign step on macOS")
    ns = parser.parse_args(argv)

    out = Path(ns.out).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    app = build(out, sign=not ns.no_sign)
    print(f"Built {app}")
    if ns.zip:
        print(f"Zipped {make_zip(app, out / 'Hardfence-mac.zip')}")
    if ns.install:
        target_dir = Path.home() / "Applications"
        target_dir.mkdir(exist_ok=True)
        target = target_dir / app.name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(app, target, symlinks=True)
        print(f"Installed {target}")
        if sys.platform == "darwin":
            print(f'Open it from Finder > Applications, or run: open "{target}"')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
