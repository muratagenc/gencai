# Copyright 2026 Murat A. Genc. Apache-2.0.
# gencai 0.1 installer for Windows 10/11 (x64 and ARM64, no admin rights needed).
#
# Run from a clone:
#   powershell -ExecutionPolicy Bypass -File .\install.ps1
# Or directly over HTTPS:
#   irm https://raw.githubusercontent.com/muratagenc/gencai/main/install.ps1 | iex

param(
    [string]$Repo = "muratagenc/gencai",
    [string]$Ref = "main",
    [string]$SourceDir = "",
    [switch]$NoPath,
    [switch]$Force,
    [switch]$Uninstall,
    [switch]$Purge,
    [switch]$Yes,
    [switch]$No
)

$ErrorActionPreference = "Stop"

$InstallRoot = if ($env:GENCAI_DATA_DIR) { $env:GENCAI_DATA_DIR } elseif ($env:EXCESSION_DATA_DIR) { $env:EXCESSION_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "gencai" }  # rename-compat (D-048)
$BinDir = if ($env:GENCAI_BIN_DIR) { $env:GENCAI_BIN_DIR } elseif ($env:EXCESSION_BIN_DIR) { $env:EXCESSION_BIN_DIR } else { Join-Path $InstallRoot "bin" }  # rename-compat (D-048)
$ConfigDir = if ($env:GENCAI_CONFIG_DIR) { $env:GENCAI_CONFIG_DIR } elseif ($env:EXCESSION_CONFIG_DIR) { $env:EXCESSION_CONFIG_DIR } else { Join-Path $env:APPDATA "gencai" }  # rename-compat (D-048)

function Test-ManagedLauncher {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    if ($item -and ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) { return $false }
    $text = Get-Content -LiteralPath $Path -Raw -ErrorAction SilentlyContinue
    return [bool]($text -and ($text -match "Managed by (gencai|Excession) install\.ps1"))  # rename-compat (D-048)
}

if ($Uninstall) {
    foreach ($launcher in @("gencai.cmd", "gencai.ps1")) {
        $lPath = Join-Path $BinDir $launcher
        if (Test-Path -LiteralPath $lPath) {
            if (Test-ManagedLauncher -Path $lPath) {
                Remove-Item -LiteralPath $lPath -Force
                Write-Host "Removed $lPath"
            } else {
                Write-Host "Kept $lPath (not managed by gencai install.ps1)."
            }
        }
    }
    if (Test-Path -LiteralPath $InstallRoot) {
        Remove-Item -LiteralPath $InstallRoot -Recurse -Force
        Write-Host "Removed $InstallRoot"
    }
    if ($Purge -and (Test-Path -LiteralPath $ConfigDir)) {
        Remove-Item -LiteralPath $ConfigDir -Recurse -Force
        Write-Host "Removed $ConfigDir"
    } elseif (Test-Path -LiteralPath $ConfigDir) {
        Write-Host "Kept config/hardware profile in $ConfigDir (re-run with -Uninstall -Purge to remove)."
    }
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($userPath) {
        $parts = $userPath -split ";" | Where-Object { $_ -and ($_ -ne $BinDir) }
        [Environment]::SetEnvironmentVariable("Path", ($parts -join ";"), "User")
    }
    Write-Host "gencai uninstalled."
    exit 0
}

function Find-Python310 {
    $candidates = @(
        @{ Exe = "py"; Args = @("-3") },
        @{ Exe = "python"; Args = @() },
        @{ Exe = "python3"; Args = @() }
    )
    foreach ($cand in $candidates) {
        $cmd = Get-Command $cand.Exe -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        try {
            $checkArgs = @() + $cand.Args + @("-c", "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)")
            & $cmd.Source @checkArgs *> $null
            if ($LASTEXITCODE -eq 0) {
                $verArgs = @() + $cand.Args + @("-c", "import platform, sys; print(platform.python_version()); print(sys.executable)")
                $out = & $cmd.Source @verArgs
                if ($out.Count -ge 2) {
                    return @{ Version = $out[0].Trim(); Exe = $out[1].Trim() }
                }
            }
        } catch {
            continue
        }
    }
    return $null
}

$py = Find-Python310
if (-not $py) {
    Write-Error "Python 3.10 or newer is required. Install Python 3.10+ from https://www.python.org/downloads/ or download a standalone Windows binary from https://github.com/$Repo/releases"
    exit 1
}

Write-Host "gencai installer - using Python $($py.Version) ($($py.Exe))"

$excCmdPath = Join-Path $BinDir "gencai.cmd"
$excPs1Path = Join-Path $BinDir "gencai.ps1"
if ((Test-Path -LiteralPath $excCmdPath) -and (-not (Test-ManagedLauncher -Path $excCmdPath)) -and (-not $Force)) {
    Write-Error "Refusing to overwrite existing $excCmdPath (not managed by gencai install.ps1; e.g. pipx or standalone binary). Remove it or re-run with -Force."
    exit 1
}
if ((Test-Path -LiteralPath $excPs1Path) -and (-not (Test-ManagedLauncher -Path $excPs1Path))) {
    Write-Warning "Found existing $excPs1Path (not managed by gencai install.ps1); PowerShell prefers .ps1 over .cmd on PATH."
}

$tmpDir = $null
try {
    $resolvedSrc = $null
    if ($SourceDir -and (Test-Path -LiteralPath (Join-Path $SourceDir "gencai\__main__.py"))) {
        $resolvedSrc = $SourceDir
    } elseif ($PSScriptRoot -and (Test-Path -LiteralPath (Join-Path $PSScriptRoot "gencai\__main__.py"))) {
        $resolvedSrc = $PSScriptRoot
    }

    if (-not $resolvedSrc) {
        $tmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("gencai-install-" + [System.Guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
        $zipUrl = if ($Ref.StartsWith("v")) {
            "https://github.com/$Repo/archive/refs/tags/$Ref.zip"
        } else {
            "https://github.com/$Repo/archive/refs/heads/$Ref.zip"
        }
        $zipFile = Join-Path $tmpDir "gencai.zip"
        Write-Host "Downloading gencai ($Ref) from $zipUrl ..."
        Invoke-WebRequest -UseBasicParsing -Uri $zipUrl -OutFile $zipFile
        Expand-Archive -Path $zipFile -DestinationPath $tmpDir -Force
        $found = Get-ChildItem -Directory $tmpDir | Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName "gencai\__main__.py") } | Select-Object -First 1
        if (-not $found) {
            throw "Downloaded archive did not contain gencai\__main__.py"
        }
        $resolvedSrc = $found.FullName
    }

    # Disk gate (D-049): stop BEFORE anything is removed or copied. Need = 2 x copied files + 1 MiB.
    try {
        $srcBytes = (Get-ChildItem -LiteralPath (Join-Path $resolvedSrc "gencai"), (Join-Path $resolvedSrc "examples") -Recurse -File -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum
        $needBytes = if ($env:GENCAI_MIN_FREE_KB) { [int64]$env:GENCAI_MIN_FREE_KB * 1024 } else { [int64]$srcBytes * 2 + 1MB }
        $probe = $InstallRoot
        while ($probe -and -not (Test-Path -LiteralPath $probe)) { $probe = Split-Path -Parent $probe }
        $freeBytes = ([System.IO.DriveInfo]::new([System.IO.Path]::GetPathRoot((Resolve-Path -LiteralPath $probe).Path))).AvailableFreeSpace
    } catch {
        $freeBytes = $null
        Write-Warning "Could not read free disk space for $InstallRoot; continuing."
    }
    if ($null -ne $freeBytes -and $freeBytes -lt $needBytes) {
        throw "Not enough disk space for gencai: $([int64]($freeBytes / 1KB)) KiB free, $([int64]($needBytes / 1KB)) KiB needed. Nothing was changed. Free some space or set GENCAI_DATA_DIR to another drive."
    }

    New-Item -ItemType Directory -Force -Path $InstallRoot, $BinDir | Out-Null
    foreach ($sub in @("gencai", "examples")) {
        $dst = Join-Path $InstallRoot $sub
        if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Recurse -Force }
        $srcSub = Join-Path $resolvedSrc $sub
        if (Test-Path -LiteralPath $srcSub) {
            Copy-Item -LiteralPath $srcSub -Destination $dst -Recurse -Force
        }
    }
    Get-ChildItem -LiteralPath (Join-Path $InstallRoot "gencai") -Directory -Filter "__pycache__" -Recurse -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
    foreach ($meta in @("LICENSE", "NOTICE", "AUTHORS.md", "install.ps1")) {
        $mSrc = Join-Path $resolvedSrc $meta
        if (Test-Path -LiteralPath $mSrc) {
            Copy-Item -LiteralPath $mSrc -Destination (Join-Path $InstallRoot $meta) -Force
        }
    }

    # Ship gencai.cmd only (never gencai.ps1): PowerShell prefers .ps1 over .cmd on PATH and blocks unsigned
    # .ps1 shims under default ExecutionPolicy Restricted, whereas gencai.cmd works in both PowerShell and CMD.
    if ((Test-Path -LiteralPath $excPs1Path) -and (Test-ManagedLauncher -Path $excPs1Path)) {
        Remove-Item -LiteralPath $excPs1Path -Force
    }

    $cmdInstallRoot = $InstallRoot -replace '%', '%%'
    $cmdPyExe = $py.Exe -replace '%', '%%'
    $needsUtf8Cp = ($InstallRoot -match '[^\x00-\x7F]') -or ($py.Exe -match '[^\x00-\x7F]')
    if ($needsUtf8Cp) {
        $excCmd = @"
@echo off
rem Copyright 2026 Murat A. Genc. Apache-2.0.
rem Managed by gencai install.ps1
setlocal
for /f "tokens=2 delims=:" %%A in ('chcp 2^>nul') do set "_EXC_CP=%%A"
if defined _EXC_CP set "_EXC_CP=%_EXC_CP: =%"
if defined _EXC_CP set "_EXC_CP=%_EXC_CP:.=%"
chcp 65001 >nul 2>nul
if exist "$cmdPyExe" goto :_exc_run
>&2 echo error: Python interpreter not found at "$cmdPyExe" (it may have moved or been updated). Re-run install.ps1.
if defined _EXC_CP chcp %_EXC_CP% >nul 2>nul
exit /b 1
:_exc_run
if defined PYTHONPATH goto :_exc_pp
set "PYTHONPATH=$cmdInstallRoot"
goto :_exc_go
:_exc_pp
set "PYTHONPATH=$cmdInstallRoot;%PYTHONPATH%"
:_exc_go
"$cmdPyExe" -m gencai %*
set "_EXC_RC=%errorlevel%"
if defined _EXC_CP chcp %_EXC_CP% >nul 2>nul
exit /b %_EXC_RC%
"@
    } else {
        $excCmd = @"
@echo off
rem Copyright 2026 Murat A. Genc. Apache-2.0.
rem Managed by gencai install.ps1
setlocal
if exist "$cmdPyExe" goto :_exc_run
>&2 echo error: Python interpreter not found at "$cmdPyExe" (it may have moved or been updated). Re-run install.ps1.
exit /b 1
:_exc_run
if defined PYTHONPATH goto :_exc_pp
set "PYTHONPATH=$cmdInstallRoot"
goto :_exc_go
:_exc_pp
set "PYTHONPATH=$cmdInstallRoot;%PYTHONPATH%"
:_exc_go
"$cmdPyExe" -m gencai %*
exit /b %errorlevel%
"@
    }
    $excCmd = ($excCmd -replace "`r?`n", "`r`n") + "`r`n"
    [System.IO.File]::WriteAllText($excCmdPath, $excCmd, (New-Object System.Text.UTF8Encoding($false)))

    if (-not $NoPath) {
        $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
        $parts = if ($userPath) { $userPath -split ";" | Where-Object { $_ } } else { @() }
        if ($parts -notcontains $BinDir) {
            $newPath = ($parts + $BinDir) -join ";"
            [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
            $env:Path = "$BinDir;$env:Path"
            Write-Host "Added $BinDir to your user PATH (open a new terminal if 'gencai' is not recognized immediately)."
        }
    }

    Write-Host "Installed gencai to $InstallRoot"
    Write-Host "Launcher created at $excCmdPath"
    Write-Host ""

    try {
        & $excCmdPath hw --no-overwrite
    } catch {
        Write-Warning "Hardware probe (gencai hw) did not complete: $_"
    }
    # gencai tune (D-049): asks per item in a console, changes nothing otherwise; never fails the install.
    Write-Host ""
    $tuneArgs = @("tune")
    if ($No) { $tuneArgs += "--no" } elseif ($Yes) { $tuneArgs += "--yes" }
    try {
        & $excCmdPath @tuneArgs
    } catch {
        Write-Warning "gencai tune did not complete: $_ (run 'gencai tune' later)"
    }
    Write-Host ""
    Write-Host "Ready! Try:"
    Write-Host "  gencai run `"$InstallRoot\examples\hello.gai`""
} finally {
    if ($tmpDir -and (Test-Path -LiteralPath $tmpDir)) {
        Remove-Item -LiteralPath $tmpDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
