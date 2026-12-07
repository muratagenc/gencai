# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Deprecated `python3 -m excession` (D-047): same as `python3 -m gencai -- deprecated alias`."""
import sys

from gencai.__main__ import main_exc

if __name__ == "__main__":
    sys.exit(main_exc())
