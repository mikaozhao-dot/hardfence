"""High-contrast, width-adaptive Unicode Box ANSI terminal renderer (zero deps)."""

from __future__ import annotations

import os
import re
import sys
from typing import Iterable, List, Optional, Tuple

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


class Colors:
    RESET = "\x1b[0m"
    BOLD = "\x1b[1m"
    DIM = "\x1b[2m"
    RED = "\x1b[31m"
    GREEN = "\x1b[32m"
    YELLOW = "\x1b[33m"
    BLUE = "\x1b[34m"
    MAGENTA = "\x1b[35m"
    CYAN = "\x1b[36m"
    WHITE = "\x1b[37m"
    BRIGHT_RED = "\x1b[91m"
    BRIGHT_GREEN = "\x1b[92m"
    BRIGHT_YELLOW = "\x1b[93m"
    BRIGHT_CYAN = "\x1b[96m"


def supports_color() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("HARDFENCE_COLOR") == "1":
        return True
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def paint(text: str, *codes: str, force_color: Optional[bool] = None) -> str:
    use = supports_color() if force_color is None else force_color
    if not use or not codes:
        return text
    return "".join(codes) + text + Colors.RESET


def visible_len(text: str) -> int:
    clean = ANSI_RE.sub("", text)
    width = 0
    for ch in clean:
        # Treat wide CJK / emoji characters as 2 columns for clean box alignment
        code = ord(ch)
        if (
            0x1100 <= code <= 0x115F
            or 0x2E80 <= code <= 0xA4CF
            or 0xAC00 <= code <= 0xD7A3
            or 0xF900 <= code <= 0xFAFF
            or 0xFE10 <= code <= 0xFE6F
            or 0xFF00 <= code <= 0xFF60
            or 0x1F300 <= code <= 0x1FAFF
        ):
            width += 2
        else:
            width += 1
    return width


def truncate_visible(text: str, max_width: int) -> str:
    if visible_len(text) <= max_width:
        return text
    plain = ANSI_RE.sub("", text)
    out: List[str] = []
    cur = 0
    for ch in plain:
        w = visible_len(ch)
        if cur + w > max_width - 1:
            out.append("…")
            break
        out.append(ch)
        cur += w
    return "".join(out)


def progress_bar(ratio: float, width: int = 30, fill: str = "█", empty: str = "░") -> str:
    clamped = max(0.0, min(1.0, ratio))
    filled = int(round(clamped * width))
    return (fill * filled) + (empty * (width - filled))


def render_box(
    title: str,
    sections: Iterable[List[str]],
    width: int = 76,
    subtitle: str = "",
) -> str:
    inner = max(56, width - 2)
    top = f"╭{'─' * inner}╮"
    sep = f"├{'─' * inner}┤"
    bot = f"╰{'─' * inner}╯"

    def fmt_line(content: str) -> str:
        text = f"  {content}"
        if visible_len(text) > inner:
            text = truncate_visible(text, inner)
        pad = inner - visible_len(text)
        return f"│{text}{' ' * max(0, pad)}│"

    header = title
    if subtitle:
        gap = inner - 4 - visible_len(title) - visible_len(subtitle)
        if gap >= 2:
            header = f"{title}{' ' * gap}{subtitle}"
        else:
            header = f"{title}  {subtitle}"

    lines = [top, fmt_line(header)]
    for sec in sections:
        if not sec:
            continue
        lines.append(sep)
        for row in sec:
            lines.append(fmt_line(row))
    lines.append(bot)
    return "\n".join(lines)


def format_kv_row(left: Tuple[str, str], right: Optional[Tuple[str, str]] = None, col_split: int = 38) -> str:
    l_txt = f"{left[0]}: {left[1]}"
    if right is None:
        return l_txt
    r_txt = f"{right[0]}: {right[1]}"
    pad = max(2, col_split - visible_len(l_txt))
    return f"{l_txt}{' ' * pad}{r_txt}"
