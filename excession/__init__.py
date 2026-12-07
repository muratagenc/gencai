# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Deprecated alias for the `gencai` package (the language was renamed from Excession, D-047).

`import excession` and `from excession.parser import ...` keep working for one minor release
(removed in 0.3.0). Every `excession.X` submodule IS `gencai.X` (same module object), so
`except excession.diagnostics.ExcessionError` catches errors raised by gencai.
"""
import importlib
import sys
import warnings

import gencai
from gencai import __author__, __copyright__, __license__, __version__  # noqa: F401

warnings.warn(
    "the `excession` package is deprecated; import `gencai` instead (renamed in D-047, removed in 0.3.0)",
    DeprecationWarning,
    stacklevel=2,
)

_SUBMODULES = (
    "ast_nodes", "checker", "codegen", "compiler", "diagnostics",
    "hwprofile", "lexer", "money", "packaging", "parser", "runtime",
)
for _name in _SUBMODULES:
    _mod = importlib.import_module(f"gencai.{_name}")
    sys.modules[f"{__name__}.{_name}"] = _mod
    globals()[_name] = _mod

_diag = sys.modules["gencai.diagnostics"]
_diag.ExcessionError = _diag.GencaiError
ExcessionError = _diag.GencaiError
del _name, _mod, _diag
