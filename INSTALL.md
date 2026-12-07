# Installing gencai

Created and owned by **Murat A. Genc** ([@muratagenc](https://github.com/muratagenc)).
gencai `0.1` requires only **Python 3.10+ standard library** (zero `pip` dependencies, [D-017](decisions.md)), or a standalone single-file binary from GitHub Releases (no Python needed).

---

## Choose an install method

| OS & CPU | Recommended (with Python 3.10+) | Universal Python package | Standalone binary (no Python needed) |
|---|---|---|---|
| **Linux x86_64** | `install.sh` | `pipx install` / `pip install` (`py3-none-any`) | `exc-v0.1.0-linux-x86_64.tar.gz` |
| **Linux ARM64 (aarch64)** | `install.sh` | `pipx install` / `pip install` (`py3-none-any`) | `exc-v0.1.0-linux-arm64.tar.gz` |
| **macOS Apple Silicon (ARM64)** | `install.sh` | `pipx install` / `pip install` (`py3-none-any`) | `exc-v0.1.0-macos-arm64.tar.gz` |
| **macOS Intel (x86_64)** | `install.sh` | `pipx install` / `pip install` (`py3-none-any`) | `exc-v0.1.0-macos-x86_64.tar.gz` |
| **Windows 10/11 x64** | `install.ps1` | `pipx install` / `pip install` (`py3-none-any`) | `exc-v0.1.0-windows-x64.zip` |
| **Windows 10/11 ARM64** | `install.ps1` | `pipx install` / `pip install` (`py3-none-any`) | `exc-v0.1.0-windows-arm64.zip` *(wheel fallback if absent)* |
| **Other CPUs (RISC-V, ppc64le, etc.)** | `install.sh` | `pipx install` / `pip install` (`py3-none-any`) | Use Python 3.10+ wheel |

---

## 1. Linux and macOS (x86_64, ARM64, or any CPU with Python 3.10+)

### One-line installer (no sudo required)

Installs to `~/.local/share/gencai`, places `gencai` in `~/.local/bin` (refuses to overwrite a non-gencai or `pipx`-managed `gencai` unless `--force` is passed), and runs `gencai hw`:

```sh
curl -fsSL https://raw.githubusercontent.com/muratagenc/gencai/main/install.sh | sh
```

Or from a local git clone:

```sh
git clone https://github.com/muratagenc/gencai.git
cd gencai
./install.sh
```

If `~/.local/bin` is not already in your `PATH`, add it:

```sh
# bash / sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.profile

# zsh (macOS default)
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc

# fish
fish_add_path ~/.local/bin
```

---

## 2. Windows 10/11 (x64 and ARM64, no administrator rights required)

### PowerShell installer

Installs to `%LOCALAPPDATA%\gencai`, creates `gencai.cmd` in `%LOCALAPPDATA%\gencai\bin` (no `.ps1` shim, so `gencai` works in both PowerShell and CMD under Windows' default `ExecutionPolicy Restricted`; refuses to overwrite foreign launchers unless `-Force` is passed), adds that folder to your user `PATH`, and runs `gencai hw`:

```powershell
irm https://raw.githubusercontent.com/muratagenc/gencai/main/install.ps1 | iex
```

Or from a local git clone:

```powershell
git clone https://github.com/muratagenc/gencai.git
cd gencai
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Open a new terminal window and verify:

```powershell
gencai --version
gencai hw
```

You can also run directly from a cloned repo without installing using `bin\gencai.cmd run examples\hello.gai`.

> **Note:** Both `install.sh` and `install.ps1` record the Python 3.10+ interpreter found at install time. If you later move or upgrade Python (for example after a macOS Xcode Command Line Tools update or Windows Python version change), re-run the installer to refresh the launcher.

---

## 3. Pure-Python wheel (`pipx` or `pip`, every OS and CPU)

gencai packages as a pure-Python `py3-none-any` wheel with zero third-party runtime dependencies:

```sh
# From a local checkout
pipx install .
# or with pip
python3 -m pip install --user .

# Or install a downloaded wheel from GitHub Releases
pipx install bin/gencai-0.1.0-py3-none-any.whl
```

---

## 4. Standalone binaries (no Python required)

Prebuilt single-file binaries are attached to every tagged release at:
`https://github.com/muratagenc/gencai/releases`

> **Unsigned binary notice for `0.1`:**
> In `0.1`, standalone binaries are **not** code-signed or notarized (signing hooks are planned for `0.4`).
> Always verify `SHA256SUMS.txt` first (below), and expect the following OS prompts:
>
> - **macOS Gatekeeper:** macOS will display `"gencai" cannot be opened because the developer cannot be verified` (or `Apple could not verify "gencai" is free of malware`). After verifying the SHA-256 checksum, remove the quarantine attribute on the extracted binary:
>   ```sh
>   xattr -d com.apple.quarantine bin/gencai
>   ```
>   Or open **System Settings → Privacy & Security** and click **Allow Anyway**.
> - **Windows SmartScreen:** Windows will display `Windows protected your PC`. After verifying the SHA-256 checksum, click **More info → Run anyway**, or unblock the downloaded file in PowerShell:
>   ```powershell
>   Unblock-File .\gencai.exe
>   ```

---

## 5. Verifying downloads with `SHA256SUMS.txt`

Download both the release archive and `SHA256SUMS.txt` into the same directory, then verify:

```sh
# Linux
sha256sum -c SHA256SUMS.txt --ignore-missing

# macOS
shasum -a 256 -c SHA256SUMS.txt --ignore-missing
```

```powershell
# Windows (PowerShell)
Get-FileHash .\exc-v0.1.0-windows-x64.zip -Algorithm SHA256
# Compare the printed Hash against the matching line in SHA256SUMS.txt
```

---

## 6. Hardware check (`gencai hw`)

Both `install.sh` and `install.ps1` run `gencai hw` automatically (creating hw.json only if none exists; an existing one is never changed). You can re-run it at any time:

```sh
gencai hw            # Plain-English summary + saves hw.json v1
gencai hw --explain  # Shows which device each construct uses by version
gencai hw --json     # Prints the hw.json v1 profile as JSON
```

`gencai hw` detects OS, CPU architecture/model/cores/SIMD, RAM (including `unified_memory` on Apple Silicon / ARM64), GPUs (NVIDIA CUDA, AMD ROCm, Apple Metal, Intel, Windows WMI/registry), and NPUs/TPUs (`/dev/accel/accel*`, `/dev/accel*`, Coral `/dev/apex_*`, Apple Neural Engine, Intel/Qualcomm/AMD NPU) using only the Python standard library and optional local system tools (with a 2-second timeout; missing tools never fail).

- **Config path:** `~/.config/gencai/hw.json` on Linux/macOS (`$XDG_CONFIG_HOME/gencai/hw.json` if set), or `%APPDATA%\gencai\hw.json` on Windows.
- **What `0.1` uses today:** single-core Python runtime plus this hardware report. Multi-core CPU `par` arrives in `0.1.1`, native C threads + SIMD in `0.3`, and GPU/TPU offload in `0.5` (Track A, [D-019](decisions.md)).

### Speed settings check (`gencai tune`, D-049)

Both installers then run `gencai tune`. It reads your CPU, usable cores, RAM (total and free), GPU and driver tools, NPU/TPU, free disk at the gencai folders, Python version and C compiler, and lists suggestions with what / why / effect / undo.

- It **never edits, moves or deletes an existing file** (not hw.json, not settings.json, not your shell files). The only thing it can write is a new `tune-NNNN.json` next to hw.json, and only after you answer yes (default: no; `a` = yes to all, `q` = none).
- Under `curl | sh` it asks on your terminal (`/dev/tty`), never on the piped script. With no terminal at all, in CI, or with `--no` / `GENCAI_TUNE=no` it only reports and changes nothing. `install.sh --yes` / `install.ps1 -Yes` (or `GENCAI_TUNE=yes`) applies without asking.
- Things outside gencai (newer Python, GPU drivers, a C compiler, freeing disk) are printed as commands/links for you to run; gencai never installs software or needs admin rights.
- `gencai tune --show` shows the settings in use and where each comes from; `gencai tune --undo` removes the newest tune file (only if unchanged). Your own `settings.json` and `GENCAI_WORKERS` / `GENCAI_GPU` / `GENCAI_CACHE_DIR` always win.
- In 0.1 no setting changes speed yet: `workers` is used from 0.1.1, GPU from 0.5.
- The installers stop **before copying anything** if free disk is below what the install needs (2 × the files + 1 MiB).

---

## 7. Uninstalling

- **Linux / macOS (`install.sh`):**
  ```sh
  ~/.local/share/gencai/uninstall.sh          # Removes ~/.local/bin/gencai and ~/.local/share/gencai
  ~/.local/share/gencai/uninstall.sh --purge  # Also removes ~/.config/gencai/hw.json
  # (Or run ./uninstall.sh from a local clone.)
  ```
- **Windows (`install.ps1`):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\gencai\install.ps1" -Uninstall
  powershell -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\gencai\install.ps1" -Uninstall -Purge
  # (Or run .\install.ps1 -Uninstall from a local clone.)
  ```
- **`pipx` / `pip`:**
  ```sh
  pipx uninstall gencai
  # or
  python3 -m pip uninstall gencai
  ```
- **Standalone binary:** delete the extracted `gencai` / `gencai.exe` binary and folder.
