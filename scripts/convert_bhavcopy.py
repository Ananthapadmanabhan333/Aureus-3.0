#!/usr/bin/env python3
"""Convert raw MCX Bhavcopy CSV into the 17-column AUREUS-RV 3.0 schema."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aureus_rv.cli import main_convert_bhavcopy

if __name__ == "__main__":
    raise SystemExit(main_convert_bhavcopy())
