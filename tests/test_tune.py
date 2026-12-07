# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Tests for `gencai tune` and gencai settings (D-049, brief hw-tune-1)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from gencai.hwprofile import ProbeEnv
from gencai.settings import load_settings, tune_files
from gencai.tune import TuneEnv, build_suggestions, gather_facts, run_tune

ROOT = Path(__file__).resolve().parent.parent
GIB = 1024 ** 3


def _args(**kw):
    base = dict(yes=False, no=False, undo=False, show=False, json=False)
    base.update(kw)
    return SimpleNamespace(**base)


def _probe(cfg: Path, system="linux", machine="x86_64", files=None, run=None, extra_env=None):
    env_vars = {"GENCAI_CONFIG_DIR": str(cfg), "PATH": "/usr/bin"}
    env_vars.update(extra_env or {})
    files = files or {}
    return ProbeEnv(
        system=system, release="x", version="x", machine=machine, python_version="3.12.0",
        cpu_count_logical=8, env_vars=env_vars,
        read_text=lambda p: files.get(p), path_exists=lambda p: False, glob_paths=lambda p: [],
        which=lambda n: None, run_cmd=run or (lambda c, t: None),
        windows_ram_bytes=lambda: 16 * GIB, windows_simd=lambda: [],
    )


def _tenv(cfg: Path, answers=(), tty=False, disk=50 * GIB, affinity=8, py=(3, 12), **probe_kw):
    out: list[str] = []
    it = iter(answers)

    def ask(prompt):
        out.append(prompt)
        return next(it)  # StopIteration never expected: tests give enough answers

    return TuneEnv(
        probe=_probe(cfg, **probe_kw), affinity=lambda: affinity, free_ram_windows=lambda: 8 * GIB,
        disk_free=lambda p: disk, stdin_isatty=lambda: tty, input_fn=ask, out=out.append,
        python_impl="cpython", python_info=py, data_dir=str(cfg.parent / "data"),
    ), out


def _snapshot(root: Path) -> dict[str, str]:
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*")) if p.is_file()
    }


MEM_LOW = "MemTotal:  3000000 kB\nMemAvailable:  500000 kB\n"


class TuneTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name)
        self.cfg = self.home / "cfg" / "gencai"

    def tearDown(self):
        self._tmp.cleanup()

    def _plant_user_files(self):
        self.cfg.mkdir(parents=True)
        (self.cfg / "hw.json").write_text('{"schema_version": 1, "stale": true}\n')
        (self.cfg / "settings.json").write_text('{"schema_version": 1, "gpu": "off"}\n')
        (self.cfg / "keys.txt").write_text("secret\n")

    # --- Murat decision 2: existing files are byte-identical ------------------------------
    def test_existing_files_byte_identical_with_yes_no_and_no_tty(self):
        self._plant_user_files()
        before = _snapshot(self.home)
        for args, tty, answers in ((_args(yes=True), False, ()), (_args(no=True), True, ()),
                                   (_args(), False, ()), (_args(), True, ("a",))):
            tenv, _ = _tenv(self.cfg, answers=answers, tty=tty, affinity=4)
            self.assertEqual(run_tune(args, tenv), 0)
        after = _snapshot(self.home)
        for name, digest in before.items():
            self.assertEqual(after[name], digest, name)
        new = sorted(set(after) - set(before))
        self.assertTrue(all(re.search(r"tune-\d{4}\.json$", n) for n in new), new)
        self.assertEqual(len(new), 1)  # --yes wrote workers=4; later runs had nothing new to offer

    # --- Murat decision 3: non-interactive never prompts, never writes --------------------
    def test_non_interactive_changes_nothing_and_never_prompts(self):
        cases = [(_args(), False, {}), (_args(), True, {"CI": "1"}), (_args(), True, {"GENCAI_TUNE": "no"}),
                 (_args(yes=True), True, {"GENCAI_TUNE": "no"}), (_args(json=True), True, {})]
        for args, tty, extra in cases:
            tenv, out = _tenv(self.cfg, tty=tty, affinity=4, extra_env=extra)
            run_tune(args, tenv)
            self.assertFalse(any(s.startswith("Apply ") for s in out), (args, extra))
            self.assertEqual(tune_files(self.cfg), [], (args, extra))

    def test_default_answer_is_no(self):
        for answer in ("", "x", "maybe", "N"):
            tenv, _ = _tenv(self.cfg, answers=(answer,), tty=True, affinity=4)
            run_tune(_args(), tenv)
            self.assertEqual(tune_files(self.cfg), [], answer)

    def test_eof_means_no(self):
        tenv, _ = _tenv(self.cfg, tty=True, affinity=4)
        tenv.input_fn = lambda p: (_ for _ in ()).throw(EOFError())
        run_tune(_args(), tenv)
        self.assertEqual(tune_files(self.cfg), [])

    def test_yes_then_undo_restores_previous_state(self):
        self._plant_user_files()
        before = _snapshot(self.home)
        tenv, out = _tenv(self.cfg, answers=("y",), tty=True, affinity=4)
        run_tune(_args(), tenv)
        self.assertEqual(load_settings(tenv.probe.env_vars, self.cfg)[0]["workers"], 4)
        run_tune(_args(undo=True), tenv)
        self.assertEqual(_snapshot(self.home), before)
        self.assertIsNone(load_settings(tenv.probe.env_vars, self.cfg)[0]["workers"])

    def test_undo_leaves_a_hand_edited_tune_file(self):
        tenv, out = _tenv(self.cfg, affinity=4)
        run_tune(_args(yes=True), tenv)
        path = tune_files(self.cfg)[0][1]
        path.write_text(path.read_text().replace('"workers": 4', '"workers": 2'))
        self.assertEqual(run_tune(_args(undo=True), tenv), 1)
        self.assertTrue(path.exists())

    def test_user_setting_is_never_offered(self):
        self.cfg.mkdir(parents=True)
        (self.cfg / "settings.json").write_text('{"workers": 3}')
        tenv, _ = _tenv(self.cfg, affinity=4)
        run_tune(_args(yes=True), tenv)
        self.assertEqual(tune_files(self.cfg), [])
        self.assertEqual(load_settings(tenv.probe.env_vars, self.cfg)[0]["workers"], 3)

    # --- settings validation --------------------------------------------------------------
    def test_bad_settings_warn_and_fall_back(self):
        self.cfg.mkdir(parents=True)
        (self.cfg / "settings.json").write_text('{"workers": -3, "gpu": "fast", "cache_dir": "rel"}')
        (self.cfg / "tune-0001.json").write_text('{"schema_version": 99, "settings": {"workers": 2}}')
        vals, src, warns = load_settings({"GENCAI_WORKERS": "true"}, self.cfg)
        self.assertEqual(vals, {"workers": None, "gpu": "auto", "cache_dir": None})
        self.assertGreaterEqual(len(warns), 5)
        vals, src, _ = load_settings({"GENCAI_WORKERS": "6"}, self.cfg)
        self.assertEqual((vals["workers"], src["workers"]), (6, "environment"))
        _, _, warns = load_settings({}, self.home / "nope")
        self.assertEqual(warns, [])

    def test_bool_is_not_an_int(self):
        self.cfg.mkdir(parents=True)
        (self.cfg / "settings.json").write_text('{"workers": true}')
        self.assertIsNone(load_settings({}, self.cfg)[0]["workers"])

    # --- faked hardware tables -------------------------------------------------------------
    def _ids(self, **kw):
        tenv, _ = _tenv(self.cfg, **kw)
        facts = gather_facts(tenv)
        return {i["id"] for i in build_suggestions(facts, {"workers": None}, set())}, facts

    def test_profiles(self):
        nvidia = lambda c, t: "NVIDIA RTX 4090, 550.1, 24564\n" if "nvidia-smi" in c[0] else None
        ids, _ = self._ids(files={"/proc/meminfo": MEM_LOW})
        self.assertIn("ram-low", ids)
        self.assertNotIn("gpu-later", ids)  # no GPU
        ids, _ = self._ids(disk=100 * 1024 * 1024)
        self.assertTrue({"disk-low-cache", "disk-low-config", "disk-low-install"} <= ids)
        ids, _ = self._ids(py=(3, 10))
        self.assertIn("python-upgrade", ids)
        self.assertIn("c-compiler", ids)
        ids, facts = self._ids(affinity=2)
        self.assertEqual(facts["usable_cpus"], 2)
        ids, facts = self._ids(files={"/sys/fs/cgroup/cpu.max": "150000 100000\n"})
        self.assertEqual(facts["usable_cpus"], 2)
        # NVIDIA / AMD / Apple / Windows ARM: GPU rows come from detect_hardware; check via synthetic profiles.
        base = gather_facts(_tenv(self.cfg)[0])
        for vendor, system, expect in (("NVIDIA", "linux", "gpu-nvidia-driver"), ("AMD", "linux", "gpu-amd-rocm"),
                                       ("Apple", "darwin", "gpu-later"), ("Qualcomm", "windows", "gpu-later")):
            facts = json.loads(json.dumps(base))
            facts["profile"]["os"]["system"] = system
            facts["profile"]["gpus"] = [{"vendor": vendor, "name": f"{vendor} GPU"}]
            got = {i["id"] for i in build_suggestions(facts, {"workers": None}, set())}
            self.assertIn(expect, got, vendor)
        ids, _ = self._ids(run=nvidia)
        self.assertNotIn("gpu-nvidia-driver", ids)  # driver present

    def test_windows_arm_end_to_end(self):
        tenv, out = _tenv(self.cfg, system="windows", machine="ARM64", affinity=None)
        self.assertEqual(run_tune(_args(), tenv), 0)
        self.assertTrue(any("windows" in s for s in out))

    # --- Murat decision 5: no speed numbers ------------------------------------------------
    def test_no_speed_numbers_in_messages(self):
        tenv, _ = _tenv(self.cfg, files={"/proc/meminfo": MEM_LOW}, disk=1, py=(3, 10))
        facts = gather_facts(tenv)
        facts["profile"]["gpus"] = [{"vendor": "NVIDIA", "name": "X"}]
        text = json.dumps(build_suggestions(facts, {"workers": None}, set()))
        scorecard = (ROOT / "SCORECARD.md").read_text(encoding="utf-8")
        for m in re.findall(r"\d+(?:\.\d+)?\s*(?:x|×|%)(?![a-z])", text):
            self.assertIn(m.strip(), scorecard, m)

    # --- CLI wiring: real process, no TTY -------------------------------------------------
    def test_cli_no_tty_writes_nothing(self):
        env = dict(os.environ, GENCAI_CONFIG_DIR=str(self.cfg), PYTHONPATH=str(ROOT))
        env.pop("GENCAI_TUNE", None)
        env.pop("CI", None)
        proc = subprocess.run([sys.executable, "-m", "gencai", "tune"], env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=60, start_new_session=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("gencai tune", proc.stdout)
        self.assertFalse(self.cfg.exists() and any(self.cfg.iterdir()))


class InstallerTuneTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "POSIX installer")
    def test_piped_install_and_hw_json_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            cfg = home / ".config" / "gencai"
            cfg.mkdir(parents=True)
            (cfg / "hw.json").write_text('{"doctored": true}\n')
            (home / ".bashrc").write_text("# mine\n")
            before = _snapshot(home)
            env = {"HOME": str(home), "PATH": os.environ.get("PATH", ""), "XDG_CONFIG_HOME": str(home / ".config"),
                   "XDG_DATA_HOME": str(home / ".local" / "share"), "XDG_CACHE_HOME": str(home / ".cache"),
                   "GENCAI_SOURCE_DIR": str(ROOT)}  # never download in tests
            script = (ROOT / "install.sh").read_bytes()
            # `curl | sh` shape: the script arrives on stdin; tune must not eat it.
            proc = subprocess.run(["sh", "-s"], input=script, cwd=str(ROOT), env=env,
                                  capture_output=True, timeout=180, start_new_session=True)
            self.assertEqual(proc.returncode, 0, proc.stderr.decode())
            # The lines AFTER tune in install.sh still ran, so tune consumed none of the piped script.
            self.assertIn(b"hello.gai", proc.stdout.split(b"gencai tune:")[-1])
            after = _snapshot(home)
            for name, digest in before.items():
                self.assertEqual(after[name], digest, name)
            self.assertEqual([p.name for p in cfg.glob("tune-*.json")], [])

    @unittest.skipIf(os.name == "nt", "POSIX installer")
    def test_low_disk_stops_before_copying(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = {"HOME": str(home), "PATH": os.environ.get("PATH", ""), "GENCAI_MIN_FREE_KB": str(10 ** 12),
                   "XDG_DATA_HOME": str(home / "data"), "GENCAI_BIN_DIR": str(home / "bin")}
            proc = subprocess.run(["sh", str(ROOT / "install.sh")], cwd=str(ROOT), env=env,
                                  capture_output=True, text=True, timeout=60, start_new_session=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("Not enough disk space", proc.stdout + proc.stderr)
            self.assertFalse((home / "data").exists())
            self.assertFalse((home / "bin").exists())


if __name__ == "__main__":
    unittest.main()
