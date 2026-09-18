#!/usr/bin/env python3
"""Standalone entry point for the launcher technology-tree page."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from launcher_lib.ui.tech_tree_viewer import main


if __name__ == '__main__':
    raise SystemExit(main())
