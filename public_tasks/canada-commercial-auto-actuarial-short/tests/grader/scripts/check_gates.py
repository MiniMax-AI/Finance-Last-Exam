"""Gate checks G1-G6: runs check_gates_core.py against the supplied input files.

- INPUT  = input (the nine supplied files; the gates do not read the three assumption tables for any threshold);
- GOLDEN = audit/golden_include_2020_terms for G1 (all claims, including the 2020-term claims), so that an
  answer that legitimately excludes the 2020-term claims is never flagged.
Refuses to overwrite an existing report.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_gates_core as base  # noqa: E402

base.INPUT = base.ROOT / "input"
base.GOLDEN = base.ROOT / "audit" / "golden_include_2020_terms"

if __name__ == "__main__":
    raise SystemExit(base.main())
