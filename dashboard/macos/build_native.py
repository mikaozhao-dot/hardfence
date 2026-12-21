"""Build the bilingual, offline WebKit desktop app with the macOS Swift toolchain."""
import plistlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from build_app import ROOT, _copy_tree, _version, info_plist, make_zip

SOURCE = Path(__file__).resolve().parent


def build_native(output: Path) -> Path:
    if sys.platform != "darwin":
        raise RuntimeError("Build on macOS with the Swift toolchain installed.")
    output.mkdir(exist_ok=True, parents=True)
    app = output / "Hardfence.app"
    if app.exists():
        raise FileExistsError(f"Choose a clean output directory: {app}")
    contents = app / "Contents"
    macos = contents / "MacOS"
    resources = contents / "Resources"
    root = resources / "app"
    macos.mkdir(parents=True)
    (root / "dashboard").mkdir(parents=True)
    plist = info_plist(_version())
    plist.update(LSUIElement=False, LSMinimumSystemVersion="13.0", NSPrincipalClass="NSApplication")
    (contents / "Info.plist").write_bytes(plistlib.dumps(plist))
    shutil.copy(ROOT / "LICENSE", resources)
    shutil.copy(SOURCE / "AppIcon.icns", resources)
    _copy_tree(ROOT / "core", root / "core")
    for name in ["__init__.py", "data.py", "sample_data.py", "desktop.py"]:
        shutil.copy(ROOT / "dashboard" / name, root / "dashboard")
    static = root / "dashboard" / "static"
    shutil.copytree(SOURCE / "ui", static)
    shutil.copy(ROOT / "dashboard" / "static" / "icon.svg", static)
    with tempfile.TemporaryDirectory() as tmp:
        builds = []
        for arch in ("arm64", "x86_64"):
            binary = Path(tmp) / arch
            subprocess.run(["xcrun", "swiftc", "-O", "-module-cache-path", tmp,
                            "-target", arch + "-apple-macosx13.0", str(SOURCE / "Hardfence.swift"),
                            "-o", str(binary)], check=True)
            builds.append(str(binary))
        subprocess.run(["xcrun", "lipo", "-create", *builds, "-output", str(macos / "Hardfence")], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", str(app)], check=True)
    subprocess.run(["codesign", "--verify", "--strict", "--deep", str(app)], check=True)
    return make_zip(app, output / "Hardfence-macOS-universal.zip")


if __name__ == "__main__":
    print(build_native(Path(sys.argv[1] if len(sys.argv) > 1 else "dist").resolve()))
