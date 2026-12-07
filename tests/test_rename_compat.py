# Copyright 2026 Murat A. Genc. Apache-2.0.
"""D-048 compatibility: the pre-rename `excession` package, `exc` command, `.exc` files and config folder."""
from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

import gencai
import gencai.diagnostics
import gencai.parser
from gencai.hwprofile import default_hw_path

ROOT = Path(__file__).resolve().parents[1]
HELLO = "Hello from gencai 0.1!\n"  # body of examples/hello.expected.txt


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")


class ShimTests(unittest.TestCase):
    def test_import_warns_and_aliases_submodules(self):
        sys.modules.pop("excession", None)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            shim = importlib.import_module("excession")
        self.assertTrue(any(issubclass(w.category, DeprecationWarning) for w in caught))
        import excession.parser as old_parser  # noqa: E402
        self.assertIs(old_parser, gencai.parser)
        self.assertIs(shim.diagnostics, gencai.diagnostics)
        from excession.diagnostics import ExcessionError  # noqa: E402
        self.assertIs(ExcessionError, gencai.diagnostics.GencaiError)

    def test_credit_survives_the_shim(self):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            import excession  # noqa: E402
        self.assertEqual(excession.__author__, gencai.__author__)
        self.assertIn("Murat A. Genc", excession.__author__)


class CommandAndExtensionTests(unittest.TestCase):
    def test_gencai_runs_gai_without_note(self):
        proc = _run([sys.executable, str(ROOT / "bin" / "gencai"), "examples/hello.gai"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, HELLO)
        self.assertEqual(proc.stderr, "")

    def test_exc_alias_and_exc_extension_still_work_with_notes(self):
        proc = _run([sys.executable, str(ROOT / "exc"), "run", "examples/hello.exc"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, HELLO)
        self.assertIn("`exc` command is deprecated", proc.stderr)
        self.assertIn("`.exc` extension is deprecated", proc.stderr)

    def test_json_mode_has_no_notes(self):
        proc = _run([sys.executable, str(ROOT / "exc"), "check", "--format=json", "examples/hello.exc"])
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stderr, "")
        bad = _run([sys.executable, str(ROOT / "exc"), "check", "--format=json", "examples/money.gai"])
        self.assertEqual(bad.returncode, 1)
        self.assertEqual(bad.stderr, "")
        for line in bad.stdout.splitlines():
            json.loads(line)

    def test_python_m_excession_still_runs(self):
        proc = _run([sys.executable, "-m", "excession", "run", "examples/hello.gai"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, HELLO)


class ConfigFolderTests(unittest.TestCase):
    def test_legacy_folder_is_read_until_new_one_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {"XDG_CONFIG_HOME": tmp}
            self.assertEqual(default_hw_path(env, "Linux"), Path(tmp) / "gencai" / "hw.json")
            legacy = Path(tmp) / "excession" / "hw.json"
            legacy.parent.mkdir()
            legacy.write_text("{}", encoding="utf-8")
            self.assertEqual(default_hw_path(env, "Linux"), legacy)
            new = Path(tmp) / "gencai" / "hw.json"
            new.parent.mkdir()
            new.write_text("{}", encoding="utf-8")
            self.assertEqual(default_hw_path(env, "Linux"), new)

    def test_env_override_order(self):
        self.assertEqual(default_hw_path({"EXCESSION_CONFIG_DIR": "/o"}, "Linux"), Path("/o/hw.json"))
        self.assertEqual(
            default_hw_path({"EXCESSION_CONFIG_DIR": "/o", "GENCAI_CONFIG_DIR": "/n"}, "Linux"),
            Path("/n/hw.json"),
        )


@unittest.skipUnless(os.name == "posix", "install.sh runs on POSIX")
class InstallerUpgradeTests(unittest.TestCase):
    def test_upgrade_replaces_old_managed_exc_and_uninstall_cleans_all(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = {"HOME": tmp, "PATH": os.environ.get("PATH", ""), "GENCAI_PYTHON": sys.executable,
                   "XDG_DATA_HOME": str(home / "data"), "XDG_CONFIG_HOME": str(home / "cfg")}
            bin_dir = home / ".local" / "bin"
            bin_dir.mkdir(parents=True)
            # A pre-rename install: managed `exc` launcher + old data folder + old config.
            (bin_dir / "exc").write_text("#!/bin/sh\n# Managed by Excession install.sh\nEXC_DATA_DIR=x\n")
            old_data = home / "data" / "excession" / "excession"
            old_data.mkdir(parents=True)
            (old_data / "__main__.py").write_text("")
            (home / "cfg" / "excession").mkdir(parents=True)
            (home / "cfg" / "excession" / "hw.json").write_text("{}")

            inst = subprocess.run(["sh", str(ROOT / "install.sh")], cwd=ROOT, env=env, start_new_session=True,
                                  capture_output=True, text=True)
            self.assertEqual(inst.returncode, 0, inst.stderr)
            self.assertFalse((home / "data" / "excession").exists())
            for cmd, note in (("gencai", False), ("exc", True)):
                proc = subprocess.run([str(bin_dir / cmd), "run", str(ROOT / "examples" / "hello.gai")],
                                      env=env, capture_output=True, text=True)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertEqual(proc.stdout, HELLO)
                self.assertEqual("deprecated" in proc.stderr, note, proc.stderr)

            uni = subprocess.run(["sh", str(home / "data" / "gencai" / "uninstall.sh"), "--purge"],
                                 env=env, capture_output=True, text=True)
            self.assertEqual(uni.returncode, 0, uni.stderr)
            for gone in (bin_dir / "gencai", bin_dir / "exc", home / "data" / "gencai",
                         home / "cfg" / "gencai", home / "cfg" / "excession"):
                self.assertFalse(gone.exists(), gone)

    def test_foreign_exc_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = {"HOME": tmp, "PATH": os.environ.get("PATH", ""), "GENCAI_PYTHON": sys.executable,
                   "XDG_DATA_HOME": str(home / "data"), "XDG_CONFIG_HOME": str(home / "cfg")}
            bin_dir = home / ".local" / "bin"
            bin_dir.mkdir(parents=True)
            foreign = bin_dir / "exc"
            foreign.write_text("#!/bin/sh\necho someone-else\n")
            inst = subprocess.run(["sh", str(ROOT / "install.sh")], cwd=ROOT, env=env, start_new_session=True,
                                  capture_output=True, text=True)
            self.assertEqual(inst.returncode, 0, inst.stderr)
            self.assertIn("someone-else", foreign.read_text())


if __name__ == "__main__":
    unittest.main()
