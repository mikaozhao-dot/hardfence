"""Entry point: `python3 -m dashboard` or `python3 dashboard/__main__.py` (used by the Mac app)."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    # Launched as a script (e.g. from the .app bundle): make the package importable
    # and drop the package directory itself so its modules cannot shadow stdlib ones.
    _here = Path(__file__).resolve().parent
    sys.path[:] = [p for p in sys.path if p and Path(p).resolve() != _here]
    sys.path.insert(0, str(_here.parent))

from dashboard.app import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
