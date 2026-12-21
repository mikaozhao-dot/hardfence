"""hardfence desktop dashboard (macOS first; Windows-portable by design).

Self-contained package. The guardrail engines and ``core`` never import it:
it is the only component that opens a socket, and that socket is bound to
127.0.0.1 only (see ``dashboard/server.py``). Standard library only.
Compatible with Python 3.9+ so it also runs on the python3 that ships with
Apple's Command Line Tools.
"""

from __future__ import annotations

__all__ = ["__version__"]

__version__ = "1.2.0"
