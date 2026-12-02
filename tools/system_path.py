"""Locate the PF2E system that this content is built and tested against.

Contract tests and the Operations Center builder read the system's forms,
views, types, styles and scripts. Set PF2E_SYSTEM to the system checkout;
the default is the workspace layout (modules/pf2e-content next to
systems/pf2e).
"""

from __future__ import annotations

import os
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SYSTEM = Path(
    os.environ.get("PF2E_SYSTEM") or REPO.parent.parent / "systems" / "pf2e"
).resolve()
SYSTEM_ID = "pf2e"

if not (SYSTEM / "system.json").is_file():
    raise SystemExit(
        f"PF2E system not found at {SYSTEM}; set PF2E_SYSTEM to the system checkout"
    )
