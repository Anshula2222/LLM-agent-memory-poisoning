"""Access to the root-level ``memory_defense`` package (Anshula's MemRepair code).

It sits at the repo root and is not installed, so we add the repo root to
``sys.path`` once. We only import the parts we reuse (see coordination/DECISIONS.md);
nothing is copied into cs684/.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

if str(REPO_ROOT) not in sys.path:
    sys.path.append(str(REPO_ROOT))

from memory_defense.layer1_ingestion import claim_extractor as root_claims  # noqa: E402
from memory_defense.layer1_ingestion import provenance as root_provenance  # noqa: E402
from memory_defense.layer2_storage import memory_repair as root_repair  # noqa: E402
from memory_defense.layer2_storage import scanner as root_scanner  # noqa: E402
from memory_defense.layer3_runtime import authorization as root_auth  # noqa: E402

__all__ = ["REPO_ROOT", "root_auth", "root_claims", "root_provenance", "root_repair", "root_scanner"]
