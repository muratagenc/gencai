#!/usr/bin/env python3
# Copyright 2026 Murat A. Genc. Apache-2.0.
"""CI-only strict YAML check; local stdlib tests use structural checks instead (D-017)."""
from pathlib import Path
import sys

try:
    import yaml  # CI installs PyYAML explicitly; never an gencai runtime dependency.
except ImportError:
    print("PyYAML unavailable: strict YAML validation skipped locally, required in CI")
    raise SystemExit(0)

root = Path(sys.argv[1] if len(sys.argv) > 1 else "rendered")
count = 0
for path in sorted(root.rglob("*.yaml")) + sorted(root.rglob("*.yml")):
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise SystemExit(f"{path}: expected a YAML mapping")
    count += 1
print(f"strict YAML parser validated {count} manifests")
