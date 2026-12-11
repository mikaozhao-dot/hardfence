"""hardfence core utilities — zero external dependencies, zero network imports."""

from __future__ import annotations

import sys

__version__ = "1.1.3"

for _stream_name in ("stdout", "stderr"):
    _stream = getattr(sys, _stream_name, None)
    if _stream is not None and hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
