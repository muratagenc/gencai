# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Release-metadata rendering and native-package helpers (D-046, D-047).

Python 3.10+ standard library only. This module never publishes anything and
never handles credentials; publication is performed by explicit CI jobs.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from gencai import __version__

ROOT = Path(__file__).resolve().parents[1]
MAINTAINER_NAME = "Murat A. Genc"
MAINTAINER_EMAIL = "11024858+muratagenc@users.noreply.github.com"
MAINTAINER = f"{MAINTAINER_NAME} <{MAINTAINER_EMAIL}>"
VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
TEMPLATE_FILES = (
    "homebrew/gencai.rb",
    "rpm/gencai.spec",
    "aur/PKGBUILD",
    "alpine/APKBUILD",
    "snap/snapcraft.yaml",
    "flatpak/io.github.muratagenc.gencai.json",
    "winget/MuratAGenc.gencai.yaml",
    "winget/MuratAGenc.gencai.installer.yaml",
    "winget/MuratAGenc.gencai.locale.en-US.yaml",
    "scoop/gencai.json",
    "chocolatey/gencai.nuspec",
    "chocolatey/tools/chocolateyinstall.ps1",
    "windows/gencai.wxs",
    "nix/flake.nix",
    "debian/exc.1",
    "debian/copyright",
    "launchpad/debian/changelog",
    "launchpad/debian/control",
)


def validate_version(version: str) -> str:
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"version must be numeric X.Y.Z, got {version!r}")
    return version


def read_version(root: Path = ROOT) -> str:
    text = (root / "gencai" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__ = "([^"]+)"$', text, re.MULTILINE)
    if not match:
        raise ValueError("gencai/__init__.py has no __version__")
    return validate_version(match.group(1))


def replacements(version: str, hashes: dict[str, str] | None = None, date: str = "Thu, 01 Jan 2026 00:00:00 +0000") -> dict[str, str]:
    validate_version(version)
    values = {
        "VERSION": version,
        "TAG": f"v{version}",
        "MAINTAINER_NAME": MAINTAINER_NAME,
        "MAINTAINER_EMAIL": MAINTAINER_EMAIL,
        "MAINTAINER": MAINTAINER,
        "DATE_RFC2822": date,
        "DEB_REVISION": "1",
    }
    for key in (
        "SOURCE_SHA256",
        "LINUX_X86_64_SHA256",
        "LINUX_ARM64_SHA256",
        "MACOS_X86_64_SHA256",
        "MACOS_ARM64_SHA256",
        "WINDOWS_X64_SHA256",
        "WINDOWS_ARM64_SHA256",
    ):
        values[key] = (hashes or {}).get(key, "0" * 64)
    return {f"@{key}@": value for key, value in values.items()}


def render_text(text: str, version: str, hashes: dict[str, str] | None = None, date: str = "Thu, 01 Jan 2026 00:00:00 +0000") -> str:
    for key, value in replacements(version, hashes, date).items():
        text = text.replace(key, value)
    unresolved = sorted(set(re.findall(r"@[A-Z][A-Z0-9_]*@", text)))
    if unresolved:
        raise ValueError(f"unresolved packaging placeholders: {unresolved}")
    return text


def render_manifests(output: Path, version: str | None = None, hashes: dict[str, str] | None = None, root: Path = ROOT) -> list[Path]:
    """Render versioned manifests; zero hashes are test placeholders, never publishable."""
    version = version or read_version(root)
    written: list[Path] = []
    for rel in TEMPLATE_FILES:
        source = root / "packaging" / rel
        target = output / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_text(source.read_text(encoding="utf-8"), version, hashes), encoding="utf-8", newline="\n")
        written.append(target)
    return written


def release_hashes(directory: Path, version: str) -> dict[str, str]:
    """Hash release archives by their canonical names; missing hashes remain zero and fail publish gates."""
    names = {
        "SOURCE_SHA256": f"source-v{version}.tar.gz",
        "LINUX_X86_64_SHA256": f"exc-v{version}-linux-x86_64.tar.gz",
        "LINUX_ARM64_SHA256": f"exc-v{version}-linux-arm64.tar.gz",
        "MACOS_X86_64_SHA256": f"exc-v{version}-macos-x86_64.tar.gz",
        "MACOS_ARM64_SHA256": f"exc-v{version}-macos-arm64.tar.gz",
        "WINDOWS_X64_SHA256": f"exc-v{version}-windows-x64.zip",
        "WINDOWS_ARM64_SHA256": f"exc-v{version}-windows-arm64.zip",
    }
    result: dict[str, str] = {}
    for key, name in names.items():
        matches = list(directory.rglob(name))
        if len(matches) == 1:
            result[key] = hashlib.sha256(matches[0].read_bytes()).hexdigest()
    return result


def bump_version(version: str, root: Path = ROOT) -> None:
    """Bump the two executable version sources; manifests are rendered from them."""
    validate_version(version)
    init = root / "gencai" / "__init__.py"
    pyproject = root / "pyproject.toml"
    init_text = init.read_text(encoding="utf-8")
    new_init, n1 = re.subn(r'(?m)^__version__ = "[^"]+"$', f'__version__ = "{version}"', init_text)
    project_text = pyproject.read_text(encoding="utf-8")
    new_project, n2 = re.subn(r'(?m)^version = "[^"]+"$', f'version = "{version}"', project_text)
    if n1 != 1 or n2 != 1:
        raise ValueError("expected exactly one version in __init__.py and pyproject.toml")
    init.write_text(new_init, encoding="utf-8", newline="\n")
    pyproject.write_text(new_project, encoding="utf-8", newline="\n")


def _install_common_docs(stage: Path, package: str, root: Path = ROOT) -> None:
    version = read_version(root)
    share = stage / "usr" / "share"
    man = share / "man" / "man1"
    man.mkdir(parents=True, exist_ok=True)
    raw = render_text((root / "packaging" / "debian" / "exc.1").read_text(encoding="utf-8"), version)
    with (man / "exc.1.gz").open("wb") as raw_file:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_file, mtime=0) as gz:
            gz.write(raw.encode("utf-8"))
    completion_map = {
        "debian/exc.bash": "bash-completion/completions/exc",
        "debian/exc.zsh": "zsh/vendor-completions/_exc",
        "debian/exc.fish": "fish/vendor_completions/exc.fish",
    }
    for source, destination in completion_map.items():
        target = share / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / "packaging" / source, target)
    doc = share / "doc" / package
    doc.mkdir(parents=True, exist_ok=True)
    copyright_text = render_text((root / "packaging" / "debian" / "copyright").read_text(encoding="utf-8"), version)
    (doc / "copyright").write_text(copyright_text, encoding="utf-8", newline="\n")
    shutil.copyfile(root / "NOTICE", doc / "NOTICE")


def _copy_python_payload(stage: Path, package: str, root: Path = ROOT) -> None:
    lib = stage / "usr" / "lib" / "gencai"
    lib.mkdir(parents=True)
    shutil.copytree(root / "gencai", lib / "gencai", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    examples = stage / "usr" / "share" / "gencai" / "examples"
    examples.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(root / "examples", examples)
    bin_dir = stage / "usr" / "bin"
    bin_dir.mkdir(parents=True)
    launcher = bin_dir / "gencai"
    launcher.write_text(
        "#!/bin/sh\n"
        "# Copyright 2026 Murat A. Genc. Apache-2.0.\n"
        "PYTHONPATH=\"/usr/lib/gencai${PYTHONPATH:+:$PYTHONPATH}\"\n"
        "export PYTHONPATH\n"
        "exec /usr/bin/python3 -m gencai \"$@\"\n",
        encoding="utf-8", newline="\n",
    )
    launcher.chmod(0o755)
    _install_common_docs(stage, package, root)


def _deb_control(package: str, version: str, architecture: str) -> str:
    depends = "python3 (>= 3.10)" if package == "python3-gencai" else ""
    other = "gencai" if package == "python3-gencai" else "python3-gencai"
    lines = [
        f"Package: {package}", f"Version: {version}-1", "Section: interpreters",
        "Priority: optional", f"Architecture: {architecture}", f"Maintainer: {MAINTAINER}",
    ]
    if depends:
        lines.append(f"Depends: {depends}")
    lines.extend([
        f"Conflicts: {other}", f"Replaces: {LEGACY_DEBS}", f"Breaks: {LEGACY_DEBS}", "Homepage: https://github.com/muratagenc/gencai",
        "Description: gencai programming language toolchain",
        " Statically checked language with exact decimal money, friendly",
        " diagnostics, Python interop, and the exc hardware profiler.", "",
    ])
    return "\n".join(lines)


LEGACY_DEBS = "excession, python3-excession"  # rename-compat: pre-D-047 package names


def build_deb(output_dir: Path, *, package: str = "python3-gencai", architecture: str = "all", binary: Path | None = None, root: Path = ROOT) -> Path:
    """Build a .deb with dpkg-deb; no maintainer script runs exc or hw."""
    if shutil.which("dpkg-deb") is None:
        raise RuntimeError("dpkg-deb is required (Debian/Ubuntu package dpkg-dev)")
    version = read_version(root)
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="exc-deb-") as tmp:
        stage = Path(tmp) / "root"
        stage.mkdir()
        if package == "python3-gencai":
            if architecture != "all" or binary is not None:
                raise ValueError("python3-gencai is Architecture: all and takes no binary")
            _copy_python_payload(stage, package, root)
        elif package == "gencai":
            if architecture not in ("amd64", "arm64") or binary is None or not binary.is_file():
                raise ValueError("native gencai requires amd64/arm64 and a standalone binary")
            target = stage / "usr" / "bin"
            target.mkdir(parents=True)
            shutil.copyfile(binary, target / "gencai")
            (target / "gencai").chmod(0o755)
            _install_common_docs(stage, package, root)
        else:
            raise ValueError("package must be gencai or python3-gencai")
        debian = stage / "DEBIAN"
        debian.mkdir()
        (debian / "control").write_text(_deb_control(package, version, architecture), encoding="utf-8", newline="\n")
        output = output_dir / f"{package}_{version}-1_{architecture}.deb"
        env = dict(os.environ)
        env.setdefault("SOURCE_DATE_EPOCH", "0")
        # -Zxz: Python tarfile (inspect_deb) reads xz; newer dpkg-deb defaults to zstd, which it cannot read
        subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(stage), str(output)], env=env, capture_output=True, text=True, encoding="utf-8", check=True)
        return output


def _ar_members(path: Path) -> dict[str, bytes]:
    """Read the simple Unix ar container used by Debian packages (stdlib test oracle)."""
    raw = path.read_bytes()
    if not raw.startswith(b"!<arch>\n"):
        raise ValueError(f"{path} is not a Debian ar archive")
    offset = 8
    members: dict[str, bytes] = {}
    while offset < len(raw):
        header = raw[offset:offset + 60]
        if len(header) != 60 or header[58:60] != b"`\n":
            raise ValueError("invalid ar member header")
        name = header[:16].decode("ascii").strip().rstrip("/")
        size = int(header[48:58].decode("ascii").strip())
        start = offset + 60
        members[name] = raw[start:start + size]
        offset = start + size + (size % 2)
    return members


def inspect_deb(path: Path) -> tuple[dict[str, str], list[str]]:
    """Return control fields and payload paths without trusting dpkg output."""
    members = _ar_members(path)
    if members.get("debian-binary") != b"2.0\n":
        raise ValueError("invalid debian-binary member")
    control_name = next((n for n in members if n.startswith("control.tar")), None)
    data_name = next((n for n in members if n.startswith("data.tar")), None)
    if not control_name or not data_name:
        raise ValueError("deb lacks control.tar or data.tar")
    with tarfile.open(fileobj=io.BytesIO(members[control_name]), mode="r:*") as tf:
        control_file = next(m for m in tf.getmembers() if m.name.lstrip("./") == "control")
        control_raw = tf.extractfile(control_file)
        assert control_raw is not None
        control_text = control_raw.read().decode("utf-8")
        maintainer_scripts = [m.name for m in tf.getmembers() if m.name.lstrip("./") in {"postinst", "preinst", "postrm", "prerm"}]
    if maintainer_scripts:
        raise ValueError(f"maintainer scripts are intentionally absent: {maintainer_scripts}")
    with tarfile.open(fileobj=io.BytesIO(members[data_name]), mode="r:*") as tf:
        names = ["/" + m.name.lstrip("./") for m in tf.getmembers() if m.isfile()]
    fields: dict[str, str] = {}
    for line in control_text.splitlines():
        if line and not line[0].isspace() and ":" in line:
            key, value = line.split(":", 1)
            fields[key] = value.strip()
    return fields, names


def validate_rendered(directory: Path) -> list[str]:
    """Validate JSON/XML and structural YAML invariants without claiming a YAML parser."""
    notes: list[str] = []
    for path in sorted(directory.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(directory).as_posix()
        text = path.read_text(encoding="utf-8")
        if re.search(r"@[A-Z][A-Z0-9_]*@", text):
            raise ValueError(f"unresolved placeholder in {rel}")
        if path.suffix == ".json":
            value = json.loads(text)
            if not isinstance(value, dict):
                raise ValueError(f"JSON manifest must be an object: {rel}")
        elif path.suffix in (".nuspec", ".wxs"):
            ET.fromstring(text)
        elif path.suffix in (".yaml", ".yml"):
            if "\t" in text:
                raise ValueError(f"YAML contains a tab: {rel}")
            keys = [line.split(":", 1)[0] for line in text.splitlines() if line and not line[0].isspace() and ":" in line and not line.startswith("#")]
            if len(keys) != len(set(keys)):
                raise ValueError(f"duplicate top-level YAML key: {rel}")
            notes.append(f"{rel}: structural YAML checks only; CI runs a real YAML parser")
    return notes


def status(root: Path = ROOT) -> list[dict[str, object]]:
    data = json.loads((root / "packaging" / "channels.json").read_text(encoding="utf-8"))
    channels = data.get("channels")
    if not isinstance(channels, list):
        raise ValueError("packaging/channels.json: channels must be a list")
    return channels


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m gencai.packaging")
    sub = parser.add_subparsers(dest="command", required=True)
    p_render = sub.add_parser("render", help="render versioned packaging manifests")
    p_render.add_argument("output", type=Path)
    p_render.add_argument("--version", default=None)
    p_render.add_argument("--asset-dir", type=Path, default=None)
    p_deb = sub.add_parser("build-deb", help="build one Debian package")
    p_deb.add_argument("output", type=Path)
    p_deb.add_argument("--package", choices=("gencai", "python3-gencai"), default="python3-gencai")
    p_deb.add_argument("--architecture", choices=("all", "amd64", "arm64"), default="all")
    p_deb.add_argument("--binary", type=Path)
    p_inspect = sub.add_parser("inspect-deb", help="inspect a Debian package using stdlib")
    p_inspect.add_argument("deb", type=Path)
    p_bump = sub.add_parser("bump-version", help="update __init__.py and pyproject.toml")
    p_bump.add_argument("version")
    sub.add_parser("validate", help="validate source packaging metadata")
    sub.add_parser("status", help="print independent publishing-channel status")
    args = parser.parse_args(argv)
    if args.command == "render":
        version = args.version or read_version()
        hashes = release_hashes(args.asset_dir, version) if args.asset_dir else None
        paths = render_manifests(args.output, version, hashes)
        print(f"rendered {len(paths)} manifests into {args.output}")
    elif args.command == "build-deb":
        result = build_deb(args.output, package=args.package, architecture=args.architecture, binary=args.binary)
        print(result)
    elif args.command == "inspect-deb":
        fields, names = inspect_deb(args.deb)
        print(json.dumps({"control": fields, "files": names}, indent=2, sort_keys=True))
    elif args.command == "bump-version":
        bump_version(args.version)
        print(f"version sources set to {args.version}; run the full tests before tagging")
    elif args.command == "validate":
        with tempfile.TemporaryDirectory(prefix="exc-manifests-") as tmp:
            target = Path(tmp)
            paths = render_manifests(target)
            notes = validate_rendered(target)
            print(f"validated {len(paths)} rendered manifests")
            for note in notes:
                print(note)
    elif args.command == "status":
        for channel in status():
            print(f"{channel['id']}: {channel['initial_status']} ({channel['method']}; {channel['automation']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
