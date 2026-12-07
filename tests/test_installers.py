# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Packaging, installer, release-workflow, and metadata tests (Step 1b, D-044)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import venv
import zipfile
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # Python 3.10
    tomllib = None  # type: ignore[assignment]

ROOT = Path(__file__).resolve().parents[1]


class InstallerAndPackagingTests(unittest.TestCase):
    def test_pyproject_metadata_is_correct(self):
        pyproject = ROOT / "pyproject.toml"
        self.assertTrue(pyproject.exists(), "pyproject.toml missing")
        raw = pyproject.read_text(encoding="utf-8")

        if tomllib is not None:
            data = tomllib.loads(raw)
            self.assertEqual(data["build-system"]["build-backend"], "setuptools.build_meta")
            self.assertEqual(len(data["build-system"]["requires"]), 1)
            self.assertTrue(data["build-system"]["requires"][0].startswith("setuptools"))
            proj = data["project"]
            self.assertEqual(proj["name"], "gencai")
            self.assertEqual(proj["requires-python"], ">=3.10")
            self.assertEqual(proj["license"], "Apache-2.0")
            self.assertEqual(proj["license-files"], ["LICENSE", "NOTICE", "AUTHORS.md"])
            self.assertEqual(proj["authors"], [{"name": "Murat A. Genc"}])
            self.assertEqual(proj["dependencies"], [])
            self.assertEqual(proj["scripts"]["gencai"], "gencai.__main__:main")
        else:
            # Python 3.10 fallback checks (no pip/tomli dependency, D-017).
            self.assertIn('build-backend = "setuptools.build_meta"', raw)
            self.assertIn('name = "gencai"', raw)
            self.assertIn('requires-python = ">=3.10"', raw)
            self.assertIn('license = "Apache-2.0"', raw)
            self.assertIn('license-files = ["LICENSE", "NOTICE", "AUTHORS.md"]', raw)
            self.assertIn('name = "Murat A. Genc"', raw)
            self.assertIn("dependencies = []", raw)
            self.assertIn('gencai = "gencai.__main__:main"', raw)
            self.assertIn('exc = "gencai.__main__:main_exc"', raw)

    def test_install_artifacts_docs_and_workflows_exist(self):
        required = [
            ".gitattributes",
            "install.sh",
            "uninstall.sh",
            "install.ps1",
            "bin/gencai.cmd",
            "exc.cmd",
            "INSTALL.md",
            ".github/workflows/tests.yml",
            ".github/workflows/release.yml",
        ]
        for rel in required:
            self.assertTrue((ROOT / rel).exists(), f"missing required Step 1b file: {rel}")

        install_md = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
        for needle in ("Murat A. Genc", "SHA256SUMS.txt", "SmartScreen", "Gatekeeper", "gencai hw", "uninstall"):
            self.assertIn(needle, install_md, f"INSTALL.md must document {needle}")

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("INSTALL.md", readme)

        release_yml = ROOT / ".github" / "workflows" / "release.yml"
        rel_txt = release_yml.read_text(encoding="utf-8")
        self.assertNotIn("macos-13", rel_txt, "must not use retired macos-13 runner")
        for needle in (
            "macos-15-intel",
            "ubuntu-24.04-arm",
            "build-windows-arm64",
            "SHA256SUMS.txt",
            "PyInstaller",
            "gencai/__main__.py",
            "py3-none-any",
            "explain E040",
            "check --format=json",
        ):
            self.assertIn(needle, rel_txt, f"release.yml missing {needle}")

        tests_yml = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
        self.assertIn("macos-15-intel", tests_yml)
        self.assertIn("ünicöde", tests_yml)
        self.assertNotIn("exc.ps1\" run", tests_yml)

        ps1_raw = (ROOT / "install.ps1").read_bytes()
        self.assertIn(b"\r\n", ps1_raw, "install.ps1 must use CRLF line endings")
        self.assertNotIn(b"\n", ps1_raw.replace(b"\r\n", b""), "install.ps1 must not contain bare LF line endings")
        ps1_txt = ps1_raw.decode("utf-8")
        self.assertNotIn("-Encoding Ascii", ps1_txt, "install.ps1 must not truncate Unicode paths to ASCII")
        for needle in (
            "Managed by gencai install.ps1",
            "UTF8Encoding($false)",
            "chcp 65001",
            "Ship gencai.cmd only",
            "if exist \"$cmdPyExe\"",
            "finally {",
            "Remove-Item -LiteralPath $lPath",
        ):
            self.assertIn(needle, ps1_txt, f"install.ps1 missing {needle}")
        self.assertNotIn("WriteAllText($excPs1Path", ps1_txt, "install.ps1 must not write exc.ps1")

        gitattr = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("*.sh text eol=lf", gitattr)
        self.assertIn("*.ps1 text eol=crlf", gitattr)
        self.assertIn("*.cmd text eol=crlf", gitattr)

        # Ensure POSIX scripts do not contain CRLF.
        for posix_script in ("install.sh", "uninstall.sh", "bin/gencai", "exc"):
            raw = (ROOT / posix_script).read_bytes()
            self.assertNotIn(b"\r\n", raw, f"{posix_script} must use LF line endings")

    @unittest.skipUnless(os.name == "posix", "install.sh runs on POSIX (Linux/macOS)")
    def test_install_sh_and_uninstall_sh_in_temp_home(self):
        with tempfile.TemporaryDirectory(prefix="exc-home ") as tmp:
            tmp_home = Path(tmp)
            env = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": str(tmp_home),
                "GENCAI_PYTHON": sys.executable,
            }
            proc = subprocess.run(
                ["sh", str(ROOT / "install.sh")],
                start_new_session=True,  # no /dev/tty: tune must not prompt (D-049)
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertEqual(proc.returncode, 0, f"install.sh failed:\n{proc.stdout}\n{proc.stderr}")

            exc_bin = tmp_home / ".local" / "bin" / "gencai"
            data_dir = tmp_home / ".local" / "share" / "gencai"
            hw_json = tmp_home / ".config" / "gencai" / "hw.json"
            self.assertTrue(exc_bin.exists(), "installed exc launcher missing")
            self.assertTrue(os.access(exc_bin, os.X_OK), "installed exc launcher not executable")
            self.assertTrue((data_dir / "gencai" / "__main__.py").exists())
            self.assertTrue((data_dir / "uninstall.sh").exists(), "install.sh should install local uninstall.sh copy")
            self.assertTrue(hw_json.exists(), "install.sh must run gencai hw and create hw.json")

            hw_data = json.loads(hw_json.read_text(encoding="utf-8"))
            self.assertEqual(hw_data["schema_version"], 1)
            self.assertIn("unified_memory", hw_data)

            run_proc = subprocess.run(
                [str(exc_bin), "run", str(ROOT / "examples" / "hello.gai")],
                cwd=str(tmp_home),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(run_proc.returncode, 0, run_proc.stderr)
            self.assertEqual(run_proc.stdout.strip(), "Hello from gencai 0.1!")

            # Verify launcher prints a clear error if the recorded Python interpreter moved/was removed.
            broken_shim = tmp_home / "broken-exc"
            broken_shim.write_text(
                exc_bin.read_text(encoding="utf-8").replace(sys.executable, str(tmp_home / "missing-python")),
                encoding="utf-8",
            )
            broken_shim.chmod(0o755)
            broken_proc = subprocess.run(
                [str(broken_shim), "--version"],
                cwd=str(tmp_home),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertNotEqual(broken_proc.returncode, 0)
            self.assertIn("Re-run install.sh", broken_proc.stderr)

            # Verify installed uninstall.sh removes installation and --purge removes config.
            un_proc = subprocess.run(
                ["sh", str(data_dir / "uninstall.sh")],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(un_proc.returncode, 0, un_proc.stderr)
            self.assertFalse(exc_bin.exists())
            self.assertFalse(data_dir.exists())
            self.assertTrue(hw_json.exists(), "default uninstall keeps hw.json")

            purge_proc = subprocess.run(
                ["sh", str(ROOT / "uninstall.sh"), "--purge"],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(purge_proc.returncode, 0, purge_proc.stderr)
            self.assertFalse(hw_json.exists(), "--purge should remove hw.json")

    @unittest.skipUnless(os.name == "posix", "install.sh runs on POSIX (Linux/macOS)")
    def test_install_sh_and_uninstall_sh_protect_foreign_launcher_and_unicode_home(self):
        with tempfile.TemporaryDirectory(prefix="exc-hôme-ğ ") as tmp:
            tmp_home = Path(tmp)
            bin_dir = tmp_home / ".local" / "bin"
            bin_dir.mkdir(parents=True)
            decoy = bin_dir / "gencai"
            decoy.write_text("#!/bin/sh\necho pipx-owned\n", encoding="utf-8")
            decoy.chmod(0o755)
            env = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": str(tmp_home),
                "GENCAI_PYTHON": sys.executable,
            }

            # install.sh refuses to clobber a foreign launcher without --force.
            refused = subprocess.run(
                ["sh", str(ROOT / "install.sh")],
                start_new_session=True,  # no /dev/tty: tune must not prompt (D-049)
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertNotEqual(refused.returncode, 0)
            self.assertIn("Refusing to overwrite", refused.stderr)
            self.assertIn("pipx-owned", decoy.read_text(encoding="utf-8"))

            # uninstall.sh also leaves a foreign launcher untouched.
            un_decoy = subprocess.run(
                ["sh", str(ROOT / "uninstall.sh")],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(un_decoy.returncode, 0, un_decoy.stderr)
            self.assertTrue(decoy.exists())
            self.assertIn("pipx-owned", decoy.read_text(encoding="utf-8"))

            # --force installs cleanly even into a Unicode HOME directory.
            forced = subprocess.run(
                ["sh", str(ROOT / "install.sh"), "--force"],
                start_new_session=True,  # no /dev/tty: tune must not prompt (D-049)
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertEqual(forced.returncode, 0, f"{forced.stdout}\n{forced.stderr}")
            run_proc = subprocess.run(
                [str(decoy), "run", str(ROOT / "examples" / "hello.gai")],
                cwd=str(tmp_home),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(run_proc.returncode, 0, run_proc.stderr)
            self.assertEqual(run_proc.stdout.strip(), "Hello from gencai 0.1!")

            # Now uninstall.sh removes the managed launcher cleanly.
            un_managed = subprocess.run(
                ["sh", str(ROOT / "uninstall.sh"), "--purge"],
                cwd=str(ROOT),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(un_managed.returncode, 0, un_managed.stderr)
            self.assertFalse(decoy.exists())

    def test_wheel_builds_and_installs_into_temp_venv(self):
        with tempfile.TemporaryDirectory(prefix="exc-wheel-") as tmp:
            tmp_path = Path(tmp)
            venv_dir = tmp_path / "venv"
            wheel_dir = tmp_path / "wheelhouse"
            wheel_dir.mkdir()
            try:
                venv.create(str(venv_dir), with_pip=True)
            except Exception as exc:
                self.skipTest(f"venv/ensurepip unavailable in this Python: {exc}")

            bin_dir = venv_dir / ("Scripts" if os.name == "nt" else "bin")
            pip_exe = bin_dir / ("pip.exe" if os.name == "nt" else "pip")
            exc_exe = bin_dir / ("gencai.exe" if os.name == "nt" else "gencai")

            src_copy = tmp_path / "src"
            src_copy.mkdir()
            for fname in ("pyproject.toml", "README.md", "LICENSE", "NOTICE", "AUTHORS.md"):
                if (ROOT / fname).exists():
                    shutil.copy2(ROOT / fname, src_copy / fname)
            for pkg in ("gencai", "excession"):  # rename-compat
                shutil.copytree(
                    ROOT / pkg,
                    src_copy / pkg,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )

            build_proc = subprocess.run(
                [str(pip_exe), "wheel", str(src_copy), "--wheel-dir", str(wheel_dir)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=90,
            )
            if build_proc.returncode != 0:
                combined = f"{build_proc.stdout}\n{build_proc.stderr}"
                offline_re = r"(Temporary failure in name resolution|NewConnectionError|No matching distribution found for setuptools|Cannot fetch index)"
                if re.search(offline_re, combined):
                    # Retry without build isolation in case setuptools is already available locally.
                    fallback = subprocess.run(
                        [str(pip_exe), "wheel", "--no-build-isolation", str(src_copy), "--wheel-dir", str(wheel_dir)],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        timeout=90,
                    )
                    if fallback.returncode == 0:
                        build_proc = fallback
                    elif os.environ.get("CI"):
                        self.fail(f"pip wheel must run in CI without skipping:\n{combined}\n{fallback.stderr}")
                    else:
                        self.skipTest("offline environment without cached setuptools wheel")
                else:
                    self.fail(f"pip wheel failed:\n{combined}")

            wheels = sorted(wheel_dir.glob("gencai-*-py3-none-any.whl"))
            self.assertEqual(len(wheels), 1, f"expected one py3-none-any wheel, found: {list(wheel_dir.iterdir())}")
            with zipfile.ZipFile(wheels[0]) as zf:
                names = zf.namelist()
                for lic in ("LICENSE", "NOTICE", "AUTHORS.md"):
                    self.assertTrue(
                        any(n.endswith(f"/{lic}") for n in names),
                        f"wheel missing {lic} in dist-info licenses: {names}",
                    )

            inst_proc = subprocess.run(
                [str(pip_exe), "install", "--no-deps", str(wheels[0])],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
            )
            self.assertEqual(inst_proc.returncode, 0, inst_proc.stderr)
            self.assertTrue(exc_exe.exists(), "console script `gencai` missing from venv")

            run_proc = subprocess.run(
                [str(exc_exe), "run", str(ROOT / "examples" / "hello.gai")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(run_proc.returncode, 0, run_proc.stderr)
            self.assertEqual(run_proc.stdout.strip(), "Hello from gencai 0.1!")

            explain_proc = subprocess.run(
                [str(exc_exe), "explain", "E040"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(explain_proc.returncode, 0, explain_proc.stderr)
            self.assertIn("E040", explain_proc.stdout)

            check_proc = subprocess.run(
                [str(exc_exe), "check", "--format=json", str(ROOT / "examples" / "money.gai")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertNotEqual(check_proc.returncode, 0)
            diag = json.loads(check_proc.stdout.splitlines()[0])
            self.assertEqual(diag["code"], "E040")

            hw_proc = subprocess.run(
                [str(exc_exe), "hw", "--no-save", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            self.assertEqual(hw_proc.returncode, 0, hw_proc.stderr)
            hw_obj = json.loads(hw_proc.stdout)
            self.assertEqual(hw_obj["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
