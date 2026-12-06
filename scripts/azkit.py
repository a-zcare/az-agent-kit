#!/usr/bin/env python3
"""Run the AZ Agent Kit engine from a checkout: python3 scripts/azkit.py --help"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from azkit.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
