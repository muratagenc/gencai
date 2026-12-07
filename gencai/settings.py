# Copyright 2026 Murat A. Genc. Apache-2.0.
"""gencai's own settings (D-049): read-only loader used by the runtime and by `gencai tune`.

Files live in the gencai config folder (same folder as hw.json):
  settings.json      written by the USER by hand; gencai never creates or changes it.
  tune-NNNN.json     written ONLY by `gencai tune`, each one created new (never edited); the
                     newest valid one counts. `gencai tune --undo` removes the newest one.
Precedence (highest first): GENCAI_* environment variables > settings.json > newest tune file
> built-in defaults. A bad value is ignored with one warning and the default is used; a bad
setting never stops a program.

Keys (schema_version 1):
  workers    int 1..1024 or null  worker count for `par` (used from 0.1.1; no effect in 0.1)
  gpu        "auto" | "off"       GPU offload switch (used from 0.5; no effect before)
  cache_dir  absolute path or null  where compile caches go (used once a cache exists)
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
from pathlib import Path
from typing import Any, Mapping

SETTINGS_SCHEMA = 1
USER_FILE = "settings.json"
TUNE_RE = re.compile(r"^tune-(\d{4})\.json$")
CREATED_BY = "gencai tune"
DEFAULTS: dict[str, Any] = {"workers": None, "gpu": "auto", "cache_dir": None}
ENV_KEYS = {"workers": "GENCAI_WORKERS", "gpu": "GENCAI_GPU", "cache_dir": "GENCAI_CACHE_DIR"}
MAX_WORKERS = 1024


def config_dir(env_vars: Mapping[str, str] | None = None, system: str | None = None) -> Path:
    """The gencai config folder. Unlike `default_hw_path`, never the pre-rename legacy folder."""
    vars_map = os.environ if env_vars is None else env_vars
    override = vars_map.get("GENCAI_CONFIG_DIR") or vars_map.get("EXCESSION_CONFIG_DIR")  # rename-compat
    if override:
        return Path(override)
    if (system or platform.system()).lower() == "windows":
        appdata = vars_map.get("APPDATA") or vars_map.get("LOCALAPPDATA")
        base = Path(appdata) if appdata else Path.home() / ".config"
    else:
        xdg = vars_map.get("XDG_CONFIG_HOME")
        base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "gencai"


def validate(key: str, value: Any) -> tuple[bool, Any]:
    """Return (ok, normalised value). Rejects bools posing as ints and out-of-range values."""
    if value is None:
        return True, None
    if key == "workers":
        if isinstance(value, str) and value.strip().isdigit():
            value = int(value.strip())
        if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= MAX_WORKERS:
            return True, value
        return False, None
    if key == "gpu":
        if isinstance(value, str) and value.strip().lower() in ("auto", "off"):
            return True, value.strip().lower()
        return False, None
    if key == "cache_dir":
        if isinstance(value, str) and value.strip() and os.path.isabs(value.strip()):
            return True, value.strip()
        return False, None
    return False, None


def checksum(body: dict[str, Any]) -> str:
    """SHA-256 of a tune file's content without its own `checksum` key (canonical JSON)."""
    clean = {k: v for k, v in body.items() if k != "checksum"}
    return hashlib.sha256(json.dumps(clean, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def tune_files(folder: Path) -> list[tuple[int, Path]]:
    """Tune-created settings files, newest (highest number) first."""
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    found = [(int(m.group(1)), folder / n) for n in names if (m := TUNE_RE.match(n))]
    return sorted(found, reverse=True)


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ValueError


def _apply_layer(
    merged: dict[str, Any], source: dict[str, str], values: Mapping[str, Any], label: str, warnings: list[str]
) -> None:
    for key in DEFAULTS:
        if key not in values:
            continue
        ok, norm = validate(key, values[key])
        if ok:
            merged[key] = norm
            source[key] = label
        else:
            warnings.append(f"ignored {key}={values[key]!r} from {label} (bad value; using the default)")


def load_settings(
    env_vars: Mapping[str, str] | None = None, folder: Path | None = None
) -> tuple[dict[str, Any], dict[str, str], list[str]]:
    """Return (settings, source-of-each-key, warnings). Never raises, never writes."""
    vars_map = os.environ if env_vars is None else env_vars
    folder = folder or config_dir(vars_map)
    merged = dict(DEFAULTS)
    source = {k: "default" for k in DEFAULTS}
    warnings: list[str] = []

    for _num, path in tune_files(folder):
        data = _read_json(path)
        if (
            isinstance(data, dict)
            and data.get("schema_version") == SETTINGS_SCHEMA
            and isinstance(data.get("settings"), dict)
        ):
            _apply_layer(merged, source, data["settings"], path.name, warnings)
            break
        warnings.append(f"ignored {path.name} (unreadable or unknown schema_version)")

    user = folder / USER_FILE
    if user.exists():
        data = _read_json(user)
        if isinstance(data, dict) and data.get("schema_version", SETTINGS_SCHEMA) == SETTINGS_SCHEMA:
            _apply_layer(merged, source, data, USER_FILE, warnings)
        else:
            warnings.append(f"ignored {USER_FILE} (unreadable or unknown schema_version)")

    env_layer = {k: vars_map[e] for k, e in ENV_KEYS.items() if vars_map.get(e)}
    _apply_layer(merged, source, env_layer, "environment", warnings)
    return merged, source, warnings


def user_keys(folder: Path) -> set[str]:
    """Keys the user set by hand in settings.json (tune never offers to change those)."""
    data = _read_json(folder / USER_FILE)
    return {k for k in DEFAULTS if isinstance(data, dict) and k in data}
