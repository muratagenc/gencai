# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Cross-platform hardware profiler (`gencai hw`, D-019).

Self-contained Python 3.10+ standard-library module (D-017).
Rule 2 note (D-018): this generic hardware-detection module is copy-ready for
`~/swhouse/libs/sharedlib`; gencai never imports `sharedlib`.
"""
from __future__ import annotations

import ctypes
import datetime as _dt
import glob as _glob
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

SCHEMA_VERSION = 1
TOOL_TIMEOUT_SEC = 2.0
NOT_DETECTED = "not detected"


def normalize_arch(machine: str) -> str:
    m = (machine or "").strip().lower()
    if m in ("x86_64", "amd64", "x64"):
        return "x86_64"
    if m in ("arm64", "aarch64", "armv8l", "arm64e"):
        return "arm64"
    if m in ("i386", "i686", "x86"):
        return "x86"
    return m or NOT_DETECTED


def _default_read_text(path: str) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _default_path_exists(path: str) -> bool:
    try:
        return os.path.exists(path)
    except OSError:
        return False


def _default_glob(pattern: str) -> list[str]:
    try:
        return sorted(_glob.glob(pattern))
    except OSError:
        return []


def _default_run_cmd(cmd: list[str], timeout: float = TOOL_TIMEOUT_SEC) -> str | None:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            return None
        return proc.stdout
    except (OSError, subprocess.SubprocessError):
        return None


def _default_windows_ram_bytes() -> int | None:
    if sys.platform != "win32":
        return None
    try:
        class _MemoryStatusEx(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = _MemoryStatusEx()
        stat.dwLength = ctypes.sizeof(_MemoryStatusEx)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):  # type: ignore[attr-defined]
            return int(stat.ullTotalPhys)
    except Exception:
        return None
    return None


def _default_windows_simd() -> list[str]:
    if sys.platform != "win32":
        return []
    found: list[str] = []
    try:
        fn = ctypes.windll.kernel32.IsProcessorFeaturePresent  # type: ignore[attr-defined]
        fn.argtypes = [ctypes.c_uint]
        fn.restype = ctypes.c_int
        for code, label in (
            (38, "SSE4.2"),
            (39, "AVX"),
            (40, "AVX2"),
            (41, "AVX-512"),
        ):
            if fn(code):
                found.append(label)
    except Exception:
        return []
    return found


@dataclass
class ProbeEnv:
    """Injectable OS/tool interface so hardware detection is fully unit-testable."""

    system: str = field(default_factory=lambda: platform.system().lower())
    release: str = field(default_factory=platform.release)
    version: str = field(default_factory=platform.version)
    machine: str = field(default_factory=platform.machine)
    python_version: str = field(default_factory=platform.python_version)
    cpu_count_logical: int | None = field(default_factory=os.cpu_count)
    env_vars: dict[str, str] = field(default_factory=lambda: dict(os.environ))
    read_text: Callable[[str], str | None] = _default_read_text
    path_exists: Callable[[str], bool] = _default_path_exists
    glob_paths: Callable[[str], list[str]] = _default_glob
    which: Callable[[str], str | None] = shutil.which
    run_cmd: Callable[[list[str], float], str | None] = _default_run_cmd
    windows_ram_bytes: Callable[[], int | None] = _default_windows_ram_bytes
    windows_simd: Callable[[], list[str]] = _default_windows_simd


def _resolve_tool(env: ProbeEnv, name: str, abs_candidates: tuple[str, ...] = ()) -> str | None:
    """Resolve vendor tool by absolute path first (D-019), then PATH lookup."""
    for candidate in abs_candidates:
        if env.path_exists(candidate):
            return candidate
    found = env.which(name)
    if not found:
        return None
    # D-049: never run a tool found only in the current directory (Windows `shutil.which`
    # searches cwd first, so a downloaded folder could plant `nvidia-smi.exe`).
    if not os.path.isabs(found):
        return None
    try:
        tool_dir = os.path.normcase(os.path.dirname(os.path.abspath(found)))
        cwd = os.path.normcase(os.path.abspath(os.getcwd()))
    except OSError:
        return found
    if tool_dir == cwd:
        path_dirs = {
            os.path.normcase(os.path.abspath(p))
            for p in env.env_vars.get("PATH", "").split(os.pathsep)
            if p and os.path.isabs(p)
        }
        if cwd not in path_dirs:
            return None
    return found


def _run_tool(
    env: ProbeEnv,
    name: str,
    args: list[str],
    abs_candidates: tuple[str, ...] = (),
) -> str | None:
    exe = _resolve_tool(env, name, abs_candidates)
    if not exe:
        return None
    return env.run_cmd([exe, *args], TOOL_TIMEOUT_SEC)


def _extract_x86_simd(flags: set[str]) -> list[str]:
    found: list[str] = []
    mapping = [
        ("sse4_2", "SSE4.2"),
        ("sse4.2", "SSE4.2"),
        ("avx", "AVX"),
        ("avx2", "AVX2"),
        ("fma", "FMA"),
        ("avx512f", "AVX-512"),
        ("avx512", "AVX-512"),
    ]
    for flag, label in mapping:
        if flag in flags and label not in found:
            found.append(label)
    return found


def _extract_arm_simd(flags: set[str]) -> list[str]:
    found: list[str] = []
    mapping = [
        ("asimd", "NEON"),
        ("neon", "NEON"),
        ("asimddp", "DOTPROD"),
        ("dotprod", "DOTPROD"),
        ("i8mm", "I8MM"),
        ("sve", "SVE"),
        ("sve2", "SVE2"),
    ]
    for flag, label in mapping:
        if flag in flags and label not in found:
            found.append(label)
    return found


def _detect_linux_cpu(env: ProbeEnv, arch: str) -> dict[str, Any]:
    raw = env.read_text("/proc/cpuinfo") or ""
    model = NOT_DETECTED
    flags: set[str] = set()
    phys_pairs: set[tuple[str, str]] = set()
    cur_phys_id: str | None = None
    cur_core_id: str | None = None
    cpu_cores_field: int | None = None
    processor_blocks = 0

    for line in raw.splitlines():
        if not line.strip():
            if cur_phys_id is not None and cur_core_id is not None:
                phys_pairs.add((cur_phys_id, cur_core_id))
            cur_phys_id = None
            cur_core_id = None
            continue
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip().lower()
        val = val.strip()
        if key == "processor":
            if cur_phys_id is not None and cur_core_id is not None:
                phys_pairs.add((cur_phys_id, cur_core_id))
            cur_phys_id = None
            cur_core_id = None
            processor_blocks += 1
        elif key in ("model name", "hardware", "cpu model") and model == NOT_DETECTED and val:
            model = val
        elif key in ("flags", "features"):
            flags.update(tok.lower() for tok in val.split())
        elif key == "physical id":
            cur_phys_id = val
        elif key == "core id":
            cur_core_id = val
        elif key == "cpu cores" and cpu_cores_field is None:
            try:
                cpu_cores_field = int(val)
            except ValueError:
                pass
    if cur_phys_id is not None and cur_core_id is not None:
        phys_pairs.add((cur_phys_id, cur_core_id))

    if model == NOT_DETECTED:
        dt_model = env.read_text("/proc/device-tree/model")
        if dt_model:
            cleaned = dt_model.replace("\x00", "").strip()
            if cleaned:
                model = cleaned

    logical = env.cpu_count_logical or (processor_blocks if processor_blocks > 0 else None)
    if phys_pairs:
        physical: int | None = len(phys_pairs)
    elif cpu_cores_field is not None:
        physical = cpu_cores_field
    else:
        physical = logical

    if arch == "arm64":
        simd = _extract_arm_simd(flags)
        if not simd and (processor_blocks > 0 or logical):
            # AArch64 baseline mandates Advanced SIMD (NEON).
            simd = ["NEON"]
    else:
        simd = _extract_x86_simd(flags)

    return {
        "arch": arch,
        "model": model,
        "physical_cores": physical,
        "logical_threads": logical,
        "simd": simd,
    }


def _detect_linux_ram(env: ProbeEnv) -> int | None:
    raw = env.read_text("/proc/meminfo") or ""
    m = re.search(r"^MemTotal:\s+(\d+)\s+kB", raw, re.MULTILINE)
    if m:
        return int(m.group(1)) * 1024
    return None


def _parse_nvidia_smi(out: str | None) -> list[dict[str, Any]]:
    if not out:
        return []
    gpus: list[dict[str, Any]] = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",")]
        name = parts[0] if parts else NOT_DETECTED
        driver = parts[1] if len(parts) > 1 and parts[1] else NOT_DETECTED
        vram_mib: int | None = None
        if len(parts) > 2:
            m = re.search(r"(\d+)", parts[2])
            if m:
                vram_mib = int(m.group(1))
        gpus.append({
            "vendor": "NVIDIA",
            "name": name,
            "backend": "CUDA",
            "driver": driver,
            "vram_mib": vram_mib,
            "source": "nvidia-smi",
        })
    return gpus


def _parse_rocm_smi(out: str | None) -> list[dict[str, Any]]:
    if not out:
        return []
    gpus: list[dict[str, Any]] = []
    stripped = out.strip()
    if stripped.startswith("{"):
        try:
            data = json.loads(stripped)
            driver = NOT_DETECTED
            sys_info = data.get("system")
            if isinstance(sys_info, dict):
                driver = str(sys_info.get("Driver version") or NOT_DETECTED)
            for key, val in data.items():
                if key == "system" or not isinstance(val, dict):
                    continue
                name = (
                    val.get("Card Series")
                    or val.get("Card model")
                    or val.get("Product Name")
                    or f"AMD GPU ({key})"
                )
                vram_mib: int | None = None
                raw_vram = val.get("VRAM Total Memory (B)")
                if raw_vram is not None:
                    m_vram = re.search(r"(\d+)", str(raw_vram))
                    if m_vram:
                        vram_bytes = int(m_vram.group(1))
                        if vram_bytes > 0:
                            vram_mib = vram_bytes // (1024 * 1024)
                gpus.append({
                    "vendor": "AMD",
                    "name": str(name).strip(),
                    "backend": "ROCm",
                    "driver": driver,
                    "vram_mib": vram_mib,
                    "source": "rocm-smi",
                })
            if gpus:
                return gpus
        except ValueError:
            pass
    vram_fallback: int | None = None
    for line in stripped.splitlines():
        if "VRAM Total Memory (B)" in line:
            _, _, val = line.partition(":")
            m_vram = re.search(r"(\d+)", val)
            if m_vram and int(m_vram.group(1)) > 0:
                vram_fallback = int(m_vram.group(1)) // (1024 * 1024)
    for line in stripped.splitlines():
        if "Card Series" in line or "Card series" in line or "Product Name" in line:
            _, _, val = line.partition(":")
            name = val.strip()
            if name:
                gpus.append({
                    "vendor": "AMD",
                    "name": name,
                    "backend": "ROCm",
                    "driver": NOT_DETECTED,
                    "vram_mib": vram_fallback,
                    "source": "rocm-smi",
                })
    return gpus


_PCI_VENDOR_MAP = {
    "0x10de": ("NVIDIA", "CUDA"),
    "0x1002": ("AMD", "ROCm"),
    "0x8086": ("Intel", "oneAPI"),
    "0x1ae0": ("Google", "TPU"),
    "0x1da3": ("Habana/Intel", "Gaudi"),
    "0x1022": ("AMD", "XDNA"),
    "0x17cb": ("Qualcomm", "QNN"),
}


def _detect_linux_gpus_and_npus(env: ProbeEnv) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    gpus: list[dict[str, Any]] = []
    npus: list[dict[str, Any]] = []

    nv_out = _run_tool(
        env,
        "nvidia-smi",
        ["--query-gpu=name,driver_version,memory.total", "--format=csv,noheader,nounits"],
        ("/usr/bin/nvidia-smi", "/usr/local/bin/nvidia-smi"),
    )
    gpus.extend(_parse_nvidia_smi(nv_out))

    rocm_out = _run_tool(
        env,
        "rocm-smi",
        ["--showproductname", "--showdriverversion", "--showmeminfo", "vram", "--json"],
        ("/opt/rocm/bin/rocm-smi", "/usr/bin/rocm-smi"),
    )
    gpus.extend(_parse_rocm_smi(rocm_out))

    known_vendors = {g["vendor"] for g in gpus}

    lspci_out = _run_tool(env, "lspci", ["-nn"], ("/usr/bin/lspci", "/sbin/lspci", "/usr/sbin/lspci")) or ""
    for line in lspci_out.splitlines():
        low = line.lower()
        if any(k in low for k in ("vga compatible controller", "3d controller", "display controller")):
            _, _, desc = line.partition(": ")
            desc = desc.strip() or line.strip()
            if "nvidia" in low:
                vendor, backend = "NVIDIA", "CUDA"
            elif "amd" in low or "radeon" in low or re.search(r"\bati\b", low):
                vendor, backend = "AMD", "ROCm"
            elif "intel" in low:
                vendor, backend = "Intel", "oneAPI"
            else:
                vendor, backend = "Other", "Vulkan/OpenCL"
            if vendor not in known_vendors:
                gpus.append({
                    "vendor": vendor,
                    "name": desc,
                    "backend": backend,
                    "driver": NOT_DETECTED,
                    "vram_mib": None,
                    "source": "lspci",
                })
        elif any(k in low for k in ("processing accelerators", "neural", "npu", "tpu", "ai boost", "hexagon")):
            _, _, desc = line.partition(": ")
            desc = desc.strip() or line.strip()
            if "google" in low or "tpu" in low:
                vendor, backend = "Google", "TPU"
            elif "intel" in low:
                vendor, backend = "Intel", "OpenVINO/NPU"
            elif "amd" in low:
                vendor, backend = "AMD", "XDNA/NPU"
            elif "qualcomm" in low:
                vendor, backend = "Qualcomm", "QNN/NPU"
            else:
                vendor, backend = "Other", "NPU"
            npus.append({
                "vendor": vendor,
                "name": desc,
                "backend": backend,
                "driver": NOT_DETECTED,
                "source": "lspci",
            })

    # /sys/class/drm fallback when lspci/vendor tools were unavailable.
    drm_vendors = env.glob_paths("/sys/class/drm/card*/device/vendor")
    known_vendors = {g["vendor"] for g in gpus}
    for vpath in drm_vendors:
        vid = (env.read_text(vpath) or "").strip().lower()
        if vid in _PCI_VENDOR_MAP:
            vendor, backend = _PCI_VENDOR_MAP[vid]
            if vendor not in known_vendors and vendor in ("NVIDIA", "AMD", "Intel"):
                card = Path(vpath).parts[-3] if len(Path(vpath).parts) >= 3 else "card"
                gpus.append({
                    "vendor": vendor,
                    "name": f"{vendor} GPU ({card}, vendor {vid})",
                    "backend": backend,
                    "driver": NOT_DETECTED,
                    "vram_mib": None,
                    "source": "/sys/class/drm",
                })
                known_vendors.add(vendor)

    # Linux DRM accel (/dev/accel/accel*) and legacy Cloud TPU (/dev/accel0..N).
    accel_devs: list[str] = []
    for pat in ("/dev/accel/accel*", "/dev/accel*"):
        for dev in env.glob_paths(pat):
            # Skip the /dev/accel directory itself when DRM accel nodes live under /dev/accel/accel*.
            if dev.rstrip("/") == "/dev/accel":
                continue
            if dev not in accel_devs:
                accel_devs.append(dev)
    for dev in accel_devs:
        dev_name = os.path.basename(dev)
        vid = (env.read_text(f"/sys/class/accel/{dev_name}/device/vendor") or "").strip().lower()
        vendor, backend = _PCI_VENDOR_MAP.get(vid, ("Linux Accel", "accel"))
        already = any(n.get("device") == dev for n in npus)
        if not already:
            npus.append({
                "vendor": vendor,
                "name": f"{vendor} accelerator ({dev})",
                "backend": backend,
                "driver": NOT_DETECTED,
                "device": dev,
                "source": "/dev/accel",
            })

    # Google Coral Edge TPU (/dev/apex_*).
    for dev in env.glob_paths("/dev/apex_*"):
        if not any(n.get("device") == dev for n in npus):
            npus.append({
                "vendor": "Google",
                "name": f"Google Coral Edge TPU ({dev})",
                "backend": "EdgeTPU",
                "driver": NOT_DETECTED,
                "device": dev,
                "source": "/dev/apex",
            })

    return gpus, npus


def _sysctl(env: ProbeEnv, key: str) -> str | None:
    out = _run_tool(env, "sysctl", ["-n", key], ("/usr/sbin/sysctl", "/sbin/sysctl"))
    return out.strip() if out and out.strip() else None


def _detect_macos(env: ProbeEnv, arch: str) -> tuple[dict[str, Any], int | None, bool, list[dict[str, Any]], list[dict[str, Any]]]:
    model = _sysctl(env, "machdep.cpu.brand_string") or NOT_DETECTED
    phys_s = _sysctl(env, "hw.physicalcpu")
    log_s = _sysctl(env, "hw.logicalcpu")
    physical = int(phys_s) if phys_s and phys_s.isdigit() else env.cpu_count_logical
    logical = int(log_s) if log_s and log_s.isdigit() else env.cpu_count_logical

    if arch == "arm64":
        simd = ["NEON"]
        if _sysctl(env, "hw.optional.arm.FEAT_DotProd") == "1":
            simd.append("DOTPROD")
        if _sysctl(env, "hw.optional.arm.FEAT_I8MM") == "1":
            simd.append("I8MM")
    else:
        f1 = _sysctl(env, "machdep.cpu.features") or ""
        f2 = _sysctl(env, "machdep.cpu.leaf7_features") or ""
        flags = {tok.lower() for tok in f"{f1} {f2}".split()}
        simd = _extract_x86_simd(flags)

    mem_s = _sysctl(env, "hw.memsize")
    ram_bytes = int(mem_s) if mem_s and mem_s.isdigit() else None

    unified_memory = arch == "arm64"
    gpus: list[dict[str, Any]] = []
    npus: list[dict[str, Any]] = []

    sp_out = _run_tool(
        env,
        "system_profiler",
        ["SPDisplaysDataType", "-json"],
        ("/usr/sbin/system_profiler",),
    )
    if sp_out:
        try:
            data = json.loads(sp_out)
            for item in data.get("SPDisplaysDataType", []):
                if not isinstance(item, dict):
                    continue
                name = str(item.get("sppci_model") or item.get("_name") or NOT_DETECTED)
                metal = str(item.get("spdisplays_mtlgpufamilysupport") or item.get("spdisplays_metal") or "")
                vendor_raw = str(item.get("spdisplays_vendor") or "")
                if "apple" in name.lower() or "apple" in vendor_raw.lower():
                    vendor = "Apple"
                    unified_memory = True
                elif "amd" in name.lower() or "radeon" in name.lower() or "amd" in vendor_raw.lower():
                    vendor = "AMD"
                elif "intel" in name.lower() or "intel" in vendor_raw.lower():
                    vendor = "Intel"
                elif "nvidia" in name.lower():
                    vendor = "NVIDIA"
                else:
                    vendor = vendor_raw or "Apple"
                vram_mib: int | None = None
                vram_str = str(item.get("spdisplays_vram") or item.get("spdisplays_vram_shared") or "")
                m_gb = re.search(r"(\d+)\s*GB", vram_str, re.IGNORECASE)
                m_mb = re.search(r"(\d+)\s*MB", vram_str, re.IGNORECASE)
                if m_gb:
                    vram_mib = int(m_gb.group(1)) * 1024
                elif m_mb:
                    vram_mib = int(m_mb.group(1))
                gpus.append({
                    "vendor": vendor,
                    "name": name,
                    "backend": "Metal" if metal or vendor == "Apple" else "GPU",
                    "driver": metal or NOT_DETECTED,
                    "vram_mib": vram_mib,
                    "source": "system_profiler",
                })
        except ValueError:
            pass

    if arch == "arm64":
        npus.append({
            "vendor": "Apple",
            "name": "Apple Neural Engine (Apple Silicon)",
            "backend": "CoreML/ANE",
            "driver": env.release or NOT_DETECTED,
            "source": "apple-silicon",
        })

    cpu = {
        "arch": arch,
        "model": model,
        "physical_cores": physical,
        "logical_threads": logical,
        "simd": simd,
    }
    return cpu, ram_bytes, unified_memory, gpus, npus


def _parse_qw_memory_bytes(val: Any) -> int | None:
    if isinstance(val, int) and val > 0:
        return val
    if isinstance(val, str):
        try:
            iv = int(val)
            return iv if iv > 0 else None
        except ValueError:
            return None
    if isinstance(val, list) and val and all(isinstance(b, int) and 0 <= b <= 255 for b in val):
        iv = int.from_bytes(bytes(val), "little")
        return iv if iv > 0 else None
    return None


def _ps_windows_batch(env: ProbeEnv, *, include_cs: bool) -> dict[str, list[dict[str, Any]]]:
    """Run all Windows CIM + registry queries in a single PowerShell invocation to stay within the 2 s budget."""
    parts = [
        "cpus = try { @(Get-CimInstance Win32_Processor -ErrorAction Stop | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors) } catch { @() }",
        "videos = try { @(Get-CimInstance Win32_VideoController -ErrorAction Stop | Select-Object Name,AdapterCompatibility,DriverVersion,AdapterRAM) } catch { @() }",
        r"reg_vram = try { @(Get-ItemProperty -Path 'HKLM:\SYSTEM\ControlSet001\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}\0*' -ErrorAction SilentlyContinue | Select-Object DriverDesc,@{N='qwMemorySize';E={$_.'HardwareInformation.qwMemorySize'}}) } catch { @() }",
        "npus = try { @(Get-CimInstance Win32_PnPEntity -Filter \"Name LIKE '%NPU%' OR Name LIKE '%Neural%' OR Name LIKE '%AI Boost%' OR Name LIKE '%Hexagon%' OR Name LIKE '%Movidius%'\" -ErrorAction Stop | Select-Object Name,Manufacturer) } catch { @() }",
    ]
    if include_cs:
        parts.append(
            "cs = try { @(Get-CimInstance Win32_ComputerSystem -ErrorAction Stop | Select-Object TotalPhysicalMemory) } catch { @() }"
        )
    ps_cmd = "$r = [ordered]@{ " + "; ".join(parts) + " }; $r | ConvertTo-Json -Compress -Depth 4"
    out = _run_tool(
        env,
        "powershell",
        ["-NoProfile", "-NonInteractive", "-Command", ps_cmd],
        (
            r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
            r"C:\Program Files\PowerShell\7\pwsh.exe",
        ),
    )
    if not out or not out.strip():
        return {}
    try:
        parsed = json.loads(out)
    except ValueError:
        return {}
    if not isinstance(parsed, dict):
        return {}
    result: dict[str, list[dict[str, Any]]] = {}
    for key, val in parsed.items():
        if isinstance(val, dict):
            result[key] = [val]
        elif isinstance(val, list):
            result[key] = [x for x in val if isinstance(x, dict)]
        else:
            result[key] = []
    return result


def _detect_windows(env: ProbeEnv, arch: str) -> tuple[dict[str, Any], int | None, bool, list[dict[str, Any]], list[dict[str, Any]]]:
    model = env.env_vars.get("PROCESSOR_IDENTIFIER") or NOT_DETECTED
    physical: int | None = None
    logical: int | None = env.cpu_count_logical

    ram_bytes = env.windows_ram_bytes()
    batch = _ps_windows_batch(env, include_cs=(ram_bytes is None))

    cpus = batch.get("cpus", [])
    if cpus:
        if cpus[0].get("Name"):
            model = str(cpus[0]["Name"]).strip()
        try:
            physical = sum(int(c["NumberOfCores"]) for c in cpus if c.get("NumberOfCores") is not None) or physical
        except (TypeError, ValueError):
            pass
        try:
            logical = sum(int(c["NumberOfLogicalProcessors"]) for c in cpus if c.get("NumberOfLogicalProcessors") is not None) or logical
        except (TypeError, ValueError):
            pass

    if physical is None:
        physical = logical

    simd = ["NEON"] if arch == "arm64" else list(env.windows_simd())

    if ram_bytes is None:
        cs = batch.get("cs", [])
        if cs and cs[0].get("TotalPhysicalMemory"):
            try:
                ram_bytes = int(cs[0]["TotalPhysicalMemory"])
            except (TypeError, ValueError):
                pass

    gpus: list[dict[str, Any]] = []
    nv_out = _run_tool(
        env,
        "nvidia-smi",
        ["--query-gpu=name,driver_version,memory.total", "--format=csv,noheader,nounits"],
        (r"C:\Windows\System32\nvidia-smi.exe", r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"),
    )
    gpus.extend(_parse_nvidia_smi(nv_out))
    known_names = {g["name"].lower() for g in gpus}

    vid_rows = batch.get("videos", [])
    # 64-bit VRAM from the display class registry avoids Win32_VideoController.AdapterRAM's 32-bit 4095 MiB cap.
    reg_vram_by_name: dict[str, int] = {}
    for rrow in batch.get("reg_vram", []):
        desc = str(rrow.get("DriverDesc") or "").strip().lower()
        qw_bytes = _parse_qw_memory_bytes(rrow.get("qwMemorySize"))
        if desc and qw_bytes is not None:
            reg_vram_by_name[desc] = qw_bytes // (1024 * 1024)

    for row in vid_rows:
        name = str(row.get("Name") or "").strip()
        if not name or name.lower() in known_names:
            continue
        compat = str(row.get("AdapterCompatibility") or "").lower()
        low = f"{name} {compat}".lower()
        if "nvidia" in low:
            vendor, backend = "NVIDIA", "CUDA"
        elif "amd" in low or "radeon" in low or re.search(r"\bati\b", low):
            vendor, backend = "AMD", "ROCm/DirectML"
        elif "intel" in low:
            vendor, backend = "Intel", "oneAPI/DirectML"
        elif "qualcomm" in low or "adreno" in low:
            vendor, backend = "Qualcomm", "DirectML"
        else:
            vendor, backend = "Other", "DirectML"
        vram_mib: int | None = reg_vram_by_name.get(name.lower())
        if vram_mib is None and row.get("AdapterRAM"):
            try:
                adapter_ram = int(row["AdapterRAM"])
                # Win32_VideoController.AdapterRAM is uint32 and saturates around 4095 MiB (0xFFF00000) on >=4 GiB GPUs.
                if 0 < adapter_ram < 4293918720:
                    vram_mib = adapter_ram // (1024 * 1024)
            except (TypeError, ValueError):
                pass
        gpus.append({
            "vendor": vendor,
            "name": name,
            "backend": backend,
            "driver": str(row.get("DriverVersion") or NOT_DETECTED),
            "vram_mib": vram_mib,
            "source": "Get-CimInstance",
        })
        known_names.add(name.lower())

    npus: list[dict[str, Any]] = []
    for row in batch.get("npus", []):
        name = str(row.get("Name") or "").strip()
        if not name:
            continue
        low = f"{name} {row.get('Manufacturer') or ''}".lower()
        if "intel" in low:
            vendor, backend = "Intel", "OpenVINO/DirectML"
        elif "qualcomm" in low or "hexagon" in low:
            vendor, backend = "Qualcomm", "QNN/DirectML"
        elif "amd" in low:
            vendor, backend = "AMD", "RyzenAI/DirectML"
        else:
            vendor, backend = "Other", "NPU"
        npus.append({
            "vendor": vendor,
            "name": name,
            "backend": backend,
            "driver": NOT_DETECTED,
            "source": "Get-CimInstance",
        })

    # Shipping Windows-on-ARM SoCs use unified memory; do not require WMI GPU enumeration to succeed.
    unified_memory = arch == "arm64"

    cpu = {
        "arch": arch,
        "model": model,
        "physical_cores": physical,
        "logical_threads": logical,
        "simd": simd,
    }
    return cpu, ram_bytes, unified_memory, gpus, npus


def compute_fingerprint(profile: dict[str, Any]) -> str:
    """Stable SHA-256 fingerprint of hardware identity for change detection (D-019)."""
    key = {
        "os": profile.get("os", {}).get("system"),
        "arch": profile.get("cpu", {}).get("arch"),
        "cpu_model": profile.get("cpu", {}).get("model"),
        "physical_cores": profile.get("cpu", {}).get("physical_cores"),
        "logical_threads": profile.get("cpu", {}).get("logical_threads"),
        "simd": profile.get("cpu", {}).get("simd", []),
        "ram_bytes": profile.get("ram", {}).get("total_bytes"),
        "unified_memory": profile.get("unified_memory"),
        "gpus": [
            (g.get("vendor"), g.get("name"), g.get("backend"), g.get("driver"), g.get("vram_mib"))
            for g in profile.get("gpus", [])
        ],
        "npus": [
            (n.get("vendor"), n.get("name"), n.get("backend"), n.get("driver"), n.get("device"))
            for n in profile.get("npus", [])
        ],
    }
    blob = json.dumps(key, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(blob).hexdigest()


def detect_hardware(env: ProbeEnv | None = None) -> dict[str, Any]:
    """Detect OS, CPU, SIMD, RAM, unified_memory, GPUs, and NPUs/TPUs. Never raises."""
    env = env or ProbeEnv()
    system = (env.system or platform.system()).lower()
    arch = normalize_arch(env.machine)

    if system == "linux":
        cpu = _detect_linux_cpu(env, arch)
        ram_bytes = _detect_linux_ram(env)
        gpus, npus = _detect_linux_gpus_and_npus(env)
        dt_model = (env.read_text("/proc/device-tree/model") or "").lower()
        unified_memory = any(k in dt_model for k in ("jetson", "tegra", "raspberry pi", "apple"))
    elif system == "darwin":
        cpu, ram_bytes, unified_memory, gpus, npus = _detect_macos(env, arch)
    elif system == "windows":
        cpu, ram_bytes, unified_memory, gpus, npus = _detect_windows(env, arch)
    else:
        cpu = {
            "arch": arch,
            "model": NOT_DETECTED,
            "physical_cores": env.cpu_count_logical,
            "logical_threads": env.cpu_count_logical,
            "simd": [],
        }
        ram_bytes = None
        unified_memory = False
        gpus = []
        npus = []

    ram_gib = round(ram_bytes / (1024 ** 3), 2) if isinstance(ram_bytes, int) and ram_bytes > 0 else None

    profile: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "detected_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "os": {
            "system": system or NOT_DETECTED,
            "release": env.release or NOT_DETECTED,
            "machine": env.machine or NOT_DETECTED,
            "python_version": env.python_version or NOT_DETECTED,
        },
        "cpu": cpu,
        "ram": {
            "total_bytes": ram_bytes,
            "total_gib": ram_gib,
        },
        "unified_memory": unified_memory,
        "gpus": gpus,
        "npus": npus,
    }
    profile["fingerprint"] = compute_fingerprint(profile)
    return profile


LEGACY_NAME = "excession"  # rename-compat: pre-D-048 config folder and env prefix


def default_hw_path(env_vars: dict[str, str] | None = None, system: str | None = None) -> Path:
    """Return the user config path for `hw.json` (D-019).

    D-048 rename: `GENCAI_CONFIG_DIR` wins, then the legacy env var. Without an override, the new
    `gencai/` folder is used unless only the legacy folder holds a `hw.json`, which is then read
    (so existing users keep their saved profile).
    """
    vars_map = os.environ if env_vars is None else env_vars
    override = vars_map.get("GENCAI_CONFIG_DIR") or vars_map.get(LEGACY_NAME.upper() + "_CONFIG_DIR")
    if override:
        return Path(override) / "hw.json"
    sys_name = (system or platform.system()).lower()
    base: Path
    if sys_name == "windows":
        appdata = vars_map.get("APPDATA") or vars_map.get("LOCALAPPDATA")
        base = Path(appdata) if appdata else Path.home() / ".config"
    else:
        xdg = vars_map.get("XDG_CONFIG_HOME")
        base = Path(xdg) if xdg else Path.home() / ".config"
    new = base / "gencai" / "hw.json"
    legacy = base / LEGACY_NAME / "hw.json"
    if not new.exists() and legacy.exists():
        return legacy
    return new


def _profile_without_timestamp(profile: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in profile.items() if k != "detected_at"}


def save_profile(profile: dict[str, Any], path: Path | None = None, *, force: bool = False) -> Path:
    """Atomically write `hw.json` v1 to `path` when missing, changed, or forced (D-019)."""
    target = path or default_hw_path()
    if not force:
        existing = load_profile(target)
        if existing is not None and _profile_without_timestamp(existing) == _profile_without_timestamp(profile):
            return target
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(profile, indent=2, sort_keys=True) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".hw-", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(payload)
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return target


def load_profile(path: Path | None = None) -> dict[str, Any] | None:
    target = path or default_hw_path()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("schema_version") == SCHEMA_VERSION:
            return data
    except (OSError, ValueError):
        return None
    return None


def format_summary(profile: dict[str, Any], saved_path: Path | None = None) -> str:
    """Render a plain-English hardware report and honest per-version usage summary (D-019, D-030)."""
    os_info = profile.get("os", {})
    cpu = profile.get("cpu", {})
    ram = profile.get("ram", {})
    gpus = profile.get("gpus", [])
    npus = profile.get("npus", [])
    unified = bool(profile.get("unified_memory", False))

    cores_txt = (
        f"{cpu.get('physical_cores')} physical / {cpu.get('logical_threads')} logical"
        if cpu.get("physical_cores") is not None and cpu.get("logical_threads") is not None
        else str(cpu.get("logical_threads") or NOT_DETECTED)
    )
    simd_list = cpu.get("simd") or []
    simd_txt = ", ".join(simd_list) if simd_list else NOT_DETECTED

    ram_gib = ram.get("total_gib")
    if ram_gib is not None:
        ram_txt = f"{ram_gib:.2f} GiB" + (" (unified CPU/GPU memory)" if unified else "")
    else:
        ram_txt = NOT_DETECTED

    lines = [
        "gencai Hardware Profile (hw.json v1)",
        "=======================================",
        f"  OS:       {os_info.get('system', NOT_DETECTED)} {os_info.get('release', '')} ({cpu.get('arch', NOT_DETECTED)})".rstrip(),
        f"  Python:   {os_info.get('python_version', NOT_DETECTED)}",
        f"  CPU:      {cpu.get('model', NOT_DETECTED)}",
        f"  Cores:    {cores_txt}",
        f"  SIMD:     {simd_txt}",
        f"  RAM:      {ram_txt}",
    ]

    if gpus:
        for i, gpu in enumerate(gpus):
            prefix = "  GPU:      " if i == 0 else "            "
            extras = [gpu.get("backend") or ""]
            if gpu.get("vram_mib"):
                extras.append(f"{gpu['vram_mib']} MiB VRAM")
            if gpu.get("driver") and gpu["driver"] != NOT_DETECTED:
                extras.append(f"driver {gpu['driver']}")
            detail = f" ({', '.join(e for e in extras if e)})" if any(extras) else ""
            lines.append(f"{prefix}{gpu.get('name', NOT_DETECTED)}{detail}")
    else:
        lines.append(f"  GPU:      {NOT_DETECTED}")

    if npus:
        for i, npu in enumerate(npus):
            prefix = "  NPU/TPU:  " if i == 0 else "            "
            backend = npu.get("backend")
            suffix = f" ({backend})" if backend else ""
            lines.append(f"{prefix}{npu.get('name', NOT_DETECTED)}{suffix}")
    else:
        lines.append(f"  NPU/TPU:  {NOT_DETECTED}")

    if saved_path is not None:
        lines.append(f"  Saved to: {saved_path}")

    lines.extend([
        "",
        "What gencai uses on this machine:",
        "  - 0.1 (today):     Single-core Python runtime + this hardware profile (`hw.json`).",
        "  - 0.1.1 (planned): Multi-core CPU `par` over processes above a calibrated size (D-022, D-038).",
        "  - 0.3 (planned):   Native C thread pool + SIMD multiversioning from this profile.",
        "  - 0.5 (planned):   GPU/TPU offload for pure array functions via `jax.export` / PJRT (Track A, D-019).",
    ])
    return "\n".join(lines) + "\n"


def format_explain(profile: dict[str, Any]) -> str:
    """Show the device each gencai construct uses today vs planned releases (`gencai hw --explain`, D-019)."""
    cpu = profile.get("cpu", {})
    gpus = profile.get("gpus", [])
    npus = profile.get("npus", [])
    threads = cpu.get("logical_threads") or 1
    simd = ", ".join(cpu.get("simd") or []) or "scalar fallback"
    gpu_names = ", ".join(g.get("name", NOT_DETECTED) for g in gpus) if gpus else "none detected (CPU fallback)"
    npu_names = ", ".join(n.get("name", NOT_DETECTED) for n in npus) if npus else "none detected"

    lines = [
        "gencai Hardware Placement Plan (`gencai hw --explain`, D-019)",
        "=============================================================",
        f"  Scalar & control flow:    CPU 1 thread (0.1 Python) -> native C (0.3)",
        f"  Pure `par for/map/reduce`: CPU 1 thread in 0.1 -> up to {threads} threads via processes (0.1.1) -> C work-stealing (0.3)",
        f"  Vector / SIMD loops:      Python scalar in 0.1 -> C SIMD ({simd}) in 0.3",
        f"  Pure `Array[T]` offload:  Planned in 0.5 (Track A); candidate GPU(s): {gpu_names}",
        f"  NPU / TPU accelerators:   Planned in 0.5/1.x; detected: {npu_names}",
        "  Note: CPU fallback is always automatic and logged, never silent (D-019).",
    ]
    return "\n".join(lines) + "\n"
