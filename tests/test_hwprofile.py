# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Tests for cross-platform hardware detection (`gencai/hwprofile.py` and `gencai hw`, D-019)."""
from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from gencai import __main__ as app
from gencai.hwprofile import (
    NOT_DETECTED,
    SCHEMA_VERSION,
    ProbeEnv,
    default_hw_path,
    detect_hardware,
    format_explain,
    format_summary,
    load_profile,
    save_profile,
)


class HardwareProfileTests(unittest.TestCase):
    def test_linux_x86_64_nvidia_and_accel_tpu(self):
        cpuinfo = (
            "processor\t: 0\n"
            "model name\t: AMD EPYC 9654 96-Core Processor\n"
            "physical id\t: 0\n"
            "core id\t\t: 0\n"
            "flags\t\t: fpu sse4_2 avx avx2 fma avx512f\n\n"
            "processor\t: 1\n"
            "model name\t: AMD EPYC 9654 96-Core Processor\n"
            "physical id\t: 0\n"
            "core id\t\t: 0\n"
            "flags\t\t: fpu sse4_2 avx avx2 fma avx512f\n\n"
            "processor\t: 2\n"
            "model name\t: AMD EPYC 9654 96-Core Processor\n"
            "physical id\t: 0\n"
            "core id\t\t: 1\n"
            "flags\t\t: fpu sse4_2 avx avx2 fma avx512f\n"
        )
        meminfo = "MemTotal:       67108864 kB\nMemFree:        12345678 kB\n"
        files = {
            "/proc/cpuinfo": cpuinfo,
            "/proc/meminfo": meminfo,
            "/sys/class/accel/accel0/device/vendor": "0x1ae0\n",
        }

        def fake_run(cmd: list[str], timeout: float) -> str | None:
            self.assertLessEqual(timeout, 2.0)
            if "nvidia-smi" in cmd[0]:
                return "NVIDIA H100 80GB HBM3, 550.54.15, 81559\n"
            return None

        env = ProbeEnv(
            system="linux",
            release="6.8.0",
            machine="x86_64",
            python_version="3.12.3",
            cpu_count_logical=3,
            read_text=lambda p: files.get(p),
            path_exists=lambda p: p == "/usr/bin/nvidia-smi",
            glob_paths=lambda pat: ["/dev/accel0"] if pat == "/dev/accel*" else [],
            which=lambda name: None,
            run_cmd=fake_run,
        )
        prof = detect_hardware(env)
        self.assertEqual(prof["schema_version"], SCHEMA_VERSION)
        self.assertEqual(prof["os"]["system"], "linux")
        self.assertEqual(prof["cpu"]["arch"], "x86_64")
        self.assertEqual(prof["cpu"]["model"], "AMD EPYC 9654 96-Core Processor")
        self.assertEqual(prof["cpu"]["physical_cores"], 2)
        self.assertEqual(prof["cpu"]["logical_threads"], 3)
        self.assertEqual(prof["cpu"]["simd"], ["SSE4.2", "AVX", "AVX2", "FMA", "AVX-512"])
        self.assertEqual(prof["ram"]["total_gib"], 64.0)
        self.assertFalse(prof["unified_memory"])
        self.assertEqual(len(prof["gpus"]), 1)
        self.assertEqual(prof["gpus"][0]["vendor"], "NVIDIA")
        self.assertEqual(prof["gpus"][0]["backend"], "CUDA")
        self.assertEqual(prof["gpus"][0]["driver"], "550.54.15")
        self.assertEqual(prof["gpus"][0]["vram_mib"], 81559)
        self.assertEqual(len(prof["npus"]), 1)
        self.assertEqual(prof["npus"][0]["vendor"], "Google")
        self.assertEqual(prof["npus"][0]["backend"], "TPU")
        self.assertTrue(prof["fingerprint"].startswith("sha256:"))

        summary = format_summary(prof)
        self.assertIn("NVIDIA H100", summary)
        self.assertIn("0.1 (today)", summary)
        self.assertIn("0.1.1 (planned)", summary)
        self.assertIn("0.3 (planned)", summary)
        self.assertIn("0.5 (planned)", summary)

    def test_linux_arm64_rocm_and_drm_fallback(self):
        cpuinfo = (
            "processor\t: 0\n"
            "Features\t: fp asimd sve sve2 asimddp\n"
        )
        files = {
            "/proc/cpuinfo": cpuinfo,
            "/proc/device-tree/model": "Ampere Altra Dev Kit\x00",
            "/proc/meminfo": "MemTotal:       33554432 kB\n",
        }
        rocm_json = json.dumps({
            "system": {"Driver version": "6.2.0"},
            "card0": {
                "Card Series": "AMD Instinct MI300X",
                "VRAM Total Memory (B)": "206158430208",
            },
        })

        def fake_run(cmd: list[str], timeout: float) -> str | None:
            if "rocm-smi" in cmd[0]:
                self.assertIn("--showmeminfo", cmd)
                return rocm_json
            return None

        env = ProbeEnv(
            system="linux",
            release="6.8.0",
            machine="aarch64",
            python_version="3.10.14",
            cpu_count_logical=16,
            read_text=lambda p: files.get(p),
            path_exists=lambda p: p == "/opt/rocm/bin/rocm-smi",
            glob_paths=lambda pat: [],
            which=lambda name: None,
            run_cmd=fake_run,
        )
        prof = detect_hardware(env)
        self.assertEqual(prof["cpu"]["arch"], "arm64")
        self.assertEqual(prof["cpu"]["model"], "Ampere Altra Dev Kit")
        self.assertEqual(prof["cpu"]["simd"], ["NEON", "DOTPROD", "SVE", "SVE2"])
        self.assertEqual(prof["gpus"][0]["vendor"], "AMD")
        self.assertEqual(prof["gpus"][0]["name"], "AMD Instinct MI300X")
        self.assertEqual(prof["gpus"][0]["driver"], "6.2.0")
        self.assertEqual(prof["gpus"][0]["vram_mib"], 196608)

    def test_macos_apple_silicon_metal_unified_memory_and_ane(self):
        sysctls = {
            "machdep.cpu.brand_string": "Apple M3 Max",
            "hw.physicalcpu": "14",
            "hw.logicalcpu": "14",
            "hw.memsize": str(36 * 1024 ** 3),
            "hw.optional.arm.FEAT_DotProd": "1",
            "hw.optional.arm.FEAT_I8MM": "1",
        }
        sp_json = json.dumps({
            "SPDisplaysDataType": [
                {
                    "sppci_model": "Apple M3 Max",
                    "spdisplays_vendor": "sppci_vendor_Apple",
                    "spdisplays_mtlgpufamilysupport": "Metal 3",
                }
            ]
        })

        def fake_run(cmd: list[str], timeout: float) -> str | None:
            if cmd[0].endswith("sysctl") and len(cmd) == 3 and cmd[1] == "-n":
                return sysctls.get(cmd[2])
            if cmd[0].endswith("system_profiler"):
                return sp_json
            return None

        env = ProbeEnv(
            system="darwin",
            release="24.1.0",
            machine="arm64",
            python_version="3.12.3",
            cpu_count_logical=14,
            path_exists=lambda p: p in ("/usr/sbin/sysctl", "/usr/sbin/system_profiler"),
            which=lambda name: None,
            run_cmd=fake_run,
        )
        prof = detect_hardware(env)
        self.assertEqual(prof["os"]["system"], "darwin")
        self.assertEqual(prof["cpu"]["arch"], "arm64")
        self.assertEqual(prof["cpu"]["model"], "Apple M3 Max")
        self.assertEqual(prof["cpu"]["simd"], ["NEON", "DOTPROD", "I8MM"])
        self.assertEqual(prof["ram"]["total_gib"], 36.0)
        self.assertTrue(prof["unified_memory"])
        self.assertEqual(prof["gpus"][0]["vendor"], "Apple")
        self.assertEqual(prof["gpus"][0]["backend"], "Metal")
        self.assertEqual(prof["npus"][0]["vendor"], "Apple")
        self.assertIn("Neural Engine", prof["npus"][0]["name"])
        self.assertIn("unified CPU/GPU memory", format_summary(prof))

    def test_macos_intel_not_unified_and_no_ane(self):
        sysctls = {
            "machdep.cpu.brand_string": "Intel(R) Core(TM) i9-9980HK",
            "hw.physicalcpu": "8",
            "hw.logicalcpu": "16",
            "hw.memsize": str(16 * 1024 ** 3),
            "machdep.cpu.features": "SSE4.2 AVX FMA",
            "machdep.cpu.leaf7_features": "AVX2",
        }
        sp_json = json.dumps({
            "SPDisplaysDataType": [
                {
                    "sppci_model": "AMD Radeon Pro 5500M",
                    "spdisplays_vendor": "AMD",
                    "spdisplays_mtlgpufamilysupport": "Metal 2",
                    "spdisplays_vram": "4 GB",
                }
            ]
        })

        def fake_run(cmd: list[str], timeout: float) -> str | None:
            if cmd[0].endswith("sysctl") and len(cmd) == 3:
                return sysctls.get(cmd[2])
            if cmd[0].endswith("system_profiler"):
                return sp_json
            return None

        env = ProbeEnv(
            system="darwin",
            release="23.6.0",
            machine="x86_64",
            python_version="3.12.3",
            cpu_count_logical=16,
            path_exists=lambda p: p in ("/usr/sbin/sysctl", "/usr/sbin/system_profiler"),
            which=lambda name: None,
            run_cmd=fake_run,
        )
        prof = detect_hardware(env)
        self.assertFalse(prof["unified_memory"])
        self.assertEqual(prof["cpu"]["simd"], ["SSE4.2", "AVX", "AVX2", "FMA"])
        self.assertEqual(prof["gpus"][0]["vendor"], "AMD")
        self.assertEqual(prof["gpus"][0]["vram_mib"], 4096)
        self.assertEqual(prof["npus"], [])

    def test_windows_x64_and_arm64_faked_cim_outputs(self):
        ps_calls_x64: list[list[str]] = []

        def fake_run_x64(cmd: list[str], timeout: float) -> str | None:
            self.assertLessEqual(timeout, 2.0)
            if cmd[0].endswith("powershell.exe"):
                ps_calls_x64.append(cmd)
                joined = " ".join(cmd)
                self.assertIn("-Filter", joined)
                return json.dumps({
                    "cpus": [{"Name": "Intel(R) Core(TM) Ultra 7 155H", "NumberOfCores": 16, "NumberOfLogicalProcessors": 22}],
                    "videos": [
                        {"Name": "Intel(R) Arc(TM) Graphics", "AdapterCompatibility": "Intel Corporation", "DriverVersion": "31.0.101.5522", "AdapterRAM": 2147483648},
                        {"Name": "AMD Radeon RX 7900 XTX", "AdapterCompatibility": "Advanced Micro Devices, Inc.", "DriverVersion": "31.0.24002.92", "AdapterRAM": 4293918720},
                        {"Name": "Generic Big GPU", "AdapterCompatibility": "Other", "DriverVersion": "1.0", "AdapterRAM": 4293918720},
                    ],
                    "reg_vram": [
                        {"DriverDesc": "AMD Radeon RX 7900 XTX", "qwMemorySize": 24 * 1024 * 1024 * 1024},
                    ],
                    "npus": [{"Name": "Intel(R) AI Boost", "Manufacturer": "Intel Corporation"}],
                })
            return None

        env_x64 = ProbeEnv(
            system="windows",
            release="11",
            machine="AMD64",
            python_version="3.12.3",
            cpu_count_logical=22,
            env_vars={"APPDATA": r"C:\Users\murat\AppData\Roaming"},
            path_exists=lambda p: p.endswith("powershell.exe"),
            which=lambda name: None,
            run_cmd=fake_run_x64,
            windows_ram_bytes=lambda: 32 * 1024 ** 3,
            windows_simd=lambda: ["SSE4.2", "AVX", "AVX2"],
        )
        prof = detect_hardware(env_x64)
        self.assertEqual(len(ps_calls_x64), 1, "Windows CIM probe should use one batched PowerShell call")
        self.assertEqual(prof["os"]["system"], "windows")
        self.assertEqual(prof["cpu"]["arch"], "x86_64")
        self.assertEqual(prof["cpu"]["physical_cores"], 16)
        self.assertEqual(prof["cpu"]["simd"], ["SSE4.2", "AVX", "AVX2"])
        self.assertEqual(prof["ram"]["total_gib"], 32.0)
        self.assertFalse(prof["unified_memory"])
        self.assertEqual(prof["gpus"][0]["vendor"], "Intel")
        self.assertEqual(prof["gpus"][0]["vram_mib"], 2048)
        self.assertEqual(prof["gpus"][1]["vendor"], "AMD")
        self.assertEqual(prof["gpus"][1]["vram_mib"], 24576, "64-bit qwMemorySize must override 32-bit AdapterRAM cap")
        self.assertIsNone(prof["gpus"][2]["vram_mib"], "32-bit capped AdapterRAM without registry value must report None")
        self.assertEqual(prof["npus"][0]["vendor"], "Intel")
        self.assertIn("AI Boost", prof["npus"][0]["name"])

        def fake_run_arm(cmd: list[str], timeout: float) -> str | None:
            if cmd[0].endswith("powershell.exe"):
                return json.dumps({
                    "cpus": [{"Name": "Snapdragon(R) X Elite", "NumberOfCores": 12, "NumberOfLogicalProcessors": 12}],
                    "videos": [{"Name": "Qualcomm(R) Adreno(TM) X1-85 GPU", "AdapterCompatibility": "Qualcomm", "DriverVersion": "31.0.63.0"}],
                    "reg_vram": [],
                    "npus": [{"Name": "Qualcomm(R) Hexagon(TM) NPU", "Manufacturer": "Qualcomm"}],
                })
            return None

        env_arm = ProbeEnv(
            system="windows",
            release="11",
            machine="ARM64",
            python_version="3.12.3",
            cpu_count_logical=12,
            path_exists=lambda p: p.endswith("powershell.exe"),
            which=lambda name: None,
            run_cmd=fake_run_arm,
            windows_ram_bytes=lambda: 16 * 1024 ** 3,
        )
        prof_arm = detect_hardware(env_arm)
        self.assertEqual(prof_arm["cpu"]["arch"], "arm64")
        self.assertEqual(prof_arm["cpu"]["simd"], ["NEON"])
        self.assertTrue(prof_arm["unified_memory"])
        self.assertEqual(prof_arm["gpus"][0]["vendor"], "Qualcomm")
        self.assertEqual(prof_arm["npus"][0]["vendor"], "Qualcomm")

    def test_linux_drm_accel_subdir_and_no_blank_line_cpuinfo(self):
        # No blank lines between processor stanzas (e.g., stripped container/lxcfs cpuinfo)
        cpuinfo = (
            "processor\t: 0\n"
            "model name\t: Intel(R) Core(TM) Ultra 7 155H\n"
            "physical id\t: 0\n"
            "core id\t\t: 0\n"
            "flags\t\t: sse4_2 avx avx2\n"
            "processor\t: 1\n"
            "physical id\t: 0\n"
            "core id\t\t: 1\n"
            "processor\t: 2\n"
            "physical id\t: 0\n"
            "core id\t\t: 2\n"
        )
        files = {
            "/proc/cpuinfo": cpuinfo,
            "/proc/meminfo": "MemTotal:       16777216 kB\n",
            "/sys/class/accel/accel0/device/vendor": "0x8086\n",
        }

        def fake_glob(pat: str) -> list[str]:
            if pat == "/dev/accel/accel*":
                return ["/dev/accel/accel0"]
            if pat == "/dev/accel*":
                return ["/dev/accel"]  # Linux 6.2+ DRM accel directory itself
            return []

        env = ProbeEnv(
            system="linux",
            release="6.8.0",
            machine="x86_64",
            python_version="3.12.3",
            cpu_count_logical=3,
            read_text=lambda p: files.get(p),
            path_exists=lambda p: False,
            glob_paths=fake_glob,
            which=lambda name: None,
            run_cmd=lambda cmd, timeout: None,
        )
        prof = detect_hardware(env)
        self.assertEqual(prof["cpu"]["physical_cores"], 3)
        self.assertEqual(len(prof["npus"]), 1)
        self.assertEqual(prof["npus"][0]["vendor"], "Intel")
        self.assertEqual(prof["npus"][0]["device"], "/dev/accel/accel0")

    def test_missing_tools_never_fail(self):
        for sys_name in ("linux", "darwin", "windows", "freebsd"):
            with self.subTest(system=sys_name):
                env = ProbeEnv(
                    system=sys_name,
                    release="",
                    machine="x86_64",
                    python_version="3.10.0",
                    cpu_count_logical=None,
                    env_vars={},
                    read_text=lambda p: None,
                    path_exists=lambda p: False,
                    glob_paths=lambda pat: [],
                    which=lambda name: None,
                    run_cmd=lambda cmd, timeout: None,
                    windows_ram_bytes=lambda: None,
                    windows_simd=lambda: [],
                )
                prof = detect_hardware(env)
                self.assertEqual(prof["schema_version"], SCHEMA_VERSION)
                self.assertEqual(prof["cpu"]["model"], NOT_DETECTED)
                self.assertIsNone(prof["ram"]["total_gib"])
                self.assertEqual(prof["gpus"], [])
                self.assertEqual(prof["npus"], [])
                self.assertTrue(prof["fingerprint"].startswith("sha256:"))
                self.assertIn(NOT_DETECTED, format_summary(prof))
                self.assertIn("CPU fallback", format_explain(prof))

    def test_save_load_and_cli_hw_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "cfg"
            old_cfg = os.environ.get("GENCAI_CONFIG_DIR")
            os.environ["GENCAI_CONFIG_DIR"] = str(cfg)
            try:
                out_json = io.StringIO()
                with redirect_stdout(out_json):
                    rc = app.main(["hw", "--json"])
                self.assertEqual(rc, 0)
                data = json.loads(out_json.getvalue())
                self.assertEqual(data["schema_version"], 1)
                self.assertIn("unified_memory", data)
                self.assertIn("fingerprint", data)

                hw_file = default_hw_path()
                self.assertEqual(hw_file, cfg / "hw.json")
                self.assertTrue(hw_file.exists())
                loaded = load_profile(hw_file)
                self.assertIsNotNone(loaded)
                self.assertEqual(loaded["fingerprint"], data["fingerprint"])

                out_explain = io.StringIO()
                with redirect_stdout(out_explain):
                    rc2 = app.main(["hw", "--explain", "--no-save"])
                self.assertEqual(rc2, 0)
                self.assertIn("gencai hw --explain", out_explain.getvalue())

                # Verify save_profile skips rewrite when fingerprint is unchanged and updates on change.
                p2 = Path(tmp) / "nested" / "hw.json"
                first = dict(data, detected_at="2026-01-01T00:00:00Z")
                save_profile(first, p2)
                second = dict(data, detected_at="2026-12-02T00:00:00Z")
                save_profile(second, p2)
                self.assertEqual(load_profile(p2)["detected_at"], "2026-01-01T00:00:00Z")
                save_profile(second, p2, force=True)
                self.assertEqual(load_profile(p2)["detected_at"], "2026-12-02T00:00:00Z")
            finally:
                if old_cfg is None:
                    os.environ.pop("GENCAI_CONFIG_DIR", None)
                else:
                    os.environ["GENCAI_CONFIG_DIR"] = old_cfg

    def test_linux_jetson_unified_memory_and_driver_fingerprint_change(self):
        base_files = {
            "/proc/cpuinfo": "processor : 0\nFeatures : fp asimd\n",
            "/proc/device-tree/model": "NVIDIA Jetson Orin Nano Developer Kit\x00",
            "/proc/meminfo": "MemTotal: 8388608 kB\n",
        }
        p1 = detect_hardware(ProbeEnv(
            system="linux",
            release="5.15",
            machine="aarch64",
            python_version="3.12.3",
            cpu_count_logical=6,
            read_text=lambda p: base_files.get(p),
            path_exists=lambda p: p == "/usr/bin/nvidia-smi",
            glob_paths=lambda pat: [],
            which=lambda name: None,
            run_cmd=lambda cmd, t: "Orin, 540.3.0, 8192\n" if "nvidia-smi" in cmd[0] else None,
        ))
        p2 = detect_hardware(ProbeEnv(
            system="linux",
            release="5.15",
            machine="aarch64",
            python_version="3.12.3",
            cpu_count_logical=6,
            read_text=lambda p: base_files.get(p),
            path_exists=lambda p: p == "/usr/bin/nvidia-smi",
            glob_paths=lambda pat: [],
            which=lambda name: None,
            run_cmd=lambda cmd, t: "Orin, 540.4.0, 8192\n" if "nvidia-smi" in cmd[0] else None,
        ))
        self.assertTrue(p1["unified_memory"])
        self.assertNotEqual(p1["fingerprint"], p2["fingerprint"])

    def test_linux_drm_accel_subdir_and_coral_apex_devices(self):
        files = {
            "/proc/cpuinfo": "processor : 0\nmodel name : Intel Core Ultra\nflags : sse4_2 avx2\n",
            "/proc/meminfo": "MemTotal: 16777216 kB\n",
            "/sys/class/accel/accel0/device/vendor": "0x8086\n",
        }

        def fake_glob(pat: str) -> list[str]:
            if pat == "/dev/accel/accel*":
                return ["/dev/accel/accel0"]
            if pat == "/dev/accel*":
                # Simulate the /dev/accel directory existing alongside /dev/accel/accel0.
                return ["/dev/accel"]
            if pat == "/dev/apex_*":
                return ["/dev/apex_0"]
            return []

        prof = detect_hardware(ProbeEnv(
            system="linux",
            release="6.11.0",
            machine="x86_64",
            python_version="3.12.3",
            cpu_count_logical=8,
            read_text=lambda p: files.get(p),
            path_exists=lambda p: False,
            glob_paths=fake_glob,
            which=lambda name: None,
            run_cmd=lambda cmd, t: None,
        ))
        devices = [n.get("device") for n in prof["npus"]]
        self.assertEqual(devices, ["/dev/accel/accel0", "/dev/apex_0"])
        self.assertEqual(prof["npus"][0]["vendor"], "Intel")
        self.assertEqual(prof["npus"][1]["vendor"], "Google")
        self.assertEqual(prof["npus"][1]["backend"], "EdgeTPU")

    def test_windows_adapter_ram_cap_qwmemorysize_and_arm64_unified_fallback(self):
        ps_calls: list[list[str]] = []

        def fake_run_cap(cmd: list[str], timeout: float) -> str | None:
            joined = " ".join(cmd)
            if cmd[0].endswith("powershell.exe") and "Win32_VideoController" in joined and "qwMemorySize" in joined:
                ps_calls.append(cmd)
                # Provide 64-bit registry VRAM for AMD only; Intel falls back to None instead of bogus 4095 MiB.
                return json.dumps({
                    "videos": [
                        {
                            "Name": "AMD Radeon RX 7900 XTX",
                            "AdapterCompatibility": "Advanced Micro Devices, Inc.",
                            "DriverVersion": "32.0.1",
                            "AdapterRAM": 4293918720,  # uint32 cap (~4095 MiB)
                        },
                        {
                            "Name": "Intel(R) Arc(TM) A770",
                            "AdapterCompatibility": "Intel Corporation",
                            "DriverVersion": "31.0.1",
                            "AdapterRAM": 4293918720,
                        },
                    ],
                    "reg_vram": [
                        {"DriverDesc": "AMD Radeon RX 7900 XTX", "qwMemorySize": 24 * 1024 ** 3},
                    ],
                })
            return None

        prof = detect_hardware(ProbeEnv(
            system="windows",
            release="11",
            machine="AMD64",
            python_version="3.12.3",
            cpu_count_logical=16,
            path_exists=lambda p: p.endswith("powershell.exe"),
            which=lambda name: None,
            run_cmd=fake_run_cap,
            windows_ram_bytes=lambda: 64 * 1024 ** 3,
            windows_simd=lambda: ["SSE4.2", "AVX", "AVX2"],
        ))
        self.assertEqual(len(ps_calls), 1)
        self.assertEqual(prof["gpus"][0]["vram_mib"], 24576)
        self.assertIsNone(prof["gpus"][1]["vram_mib"])

        # Windows ARM64 reports unified_memory even when WMI GPU enumeration returns empty.
        prof_arm_no_wmi = detect_hardware(ProbeEnv(
            system="windows",
            release="11",
            machine="ARM64",
            python_version="3.12.3",
            cpu_count_logical=8,
            path_exists=lambda p: False,
            which=lambda name: None,
            run_cmd=lambda cmd, t: None,
            windows_ram_bytes=lambda: 16 * 1024 ** 3,
        ))
        self.assertTrue(prof_arm_no_wmi["unified_memory"])
        self.assertEqual(prof_arm_no_wmi["gpus"], [])

    def test_save_profile_rewrites_when_python_or_os_release_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "hw.json"
            base = detect_hardware(ProbeEnv(
                system="linux",
                release="6.8.0",
                machine="x86_64",
                python_version="3.10.14",
                cpu_count_logical=4,
                read_text=lambda _: None,
                path_exists=lambda _: False,
                glob_paths=lambda _: [],
                which=lambda _: None,
                run_cmd=lambda *_: None,
            ))
            upgraded = detect_hardware(ProbeEnv(
                system="linux",
                release="6.8.0",
                machine="x86_64",
                python_version="3.12.7",
                cpu_count_logical=4,
                read_text=lambda _: None,
                path_exists=lambda _: False,
                glob_paths=lambda _: [],
                which=lambda _: None,
                run_cmd=lambda *_: None,
            ))
            self.assertEqual(base["fingerprint"], upgraded["fingerprint"])
            save_profile(base, p)
            self.assertEqual(load_profile(p)["os"]["python_version"], "3.10.14")
            save_profile(upgraded, p)
            self.assertEqual(load_profile(p)["os"]["python_version"], "3.12.7")


if __name__ == "__main__":
    unittest.main()
