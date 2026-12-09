"""Privacy-safe default path & PII masking so users can share terminal screenshots safely."""

from __future__ import annotations

import os
from pathlib import Path


def mask_segment(seg: str) -> str:
    if len(seg) <= 4 or seg.startswith("."):
        return seg
    if seg in {
        "src", "lib", "app", "api", "pkg", "cmd", "tests", "test", "dist", "build",
        "node_modules", "skills", "scripts", "fixtures", "Users", "home", "work",
        "projects", "Documents", "Desktop", "Downloads", "tmp", "var",
    }:
        return seg
    return f"{seg[:2]}***{seg[-2:]}"


def mask_path(path_str: str, full_path: bool = False) -> str:
    """Mask private intermediate repo directory names by default; keep basename intact."""
    if full_path or not path_str:
        return path_str
    home = str(Path.home())
    display = path_str
    if display.startswith(home):
        display = "~" + display[len(home):]
    parts = display.replace("\\", "/").split("/")
    if len(parts) <= 2:
        return display
    masked = [parts[0]]
    for seg in parts[1:-1]:
        masked.append(mask_segment(seg))
    masked.append(parts[-1])
    return "/".join(masked)


def mask_email(email: str) -> str:
    if "@" not in email:
        return email
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        return f"{local[0]}*@{domain}"
    return f"{local[:2]}***@{domain}"


def mask_secret(secret: str) -> str:
    if len(secret) <= 8:
        return "****"
    return f"{secret[:4]}…{secret[-4:]}"
