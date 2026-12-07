# Copyright 2026 Murat A. Genc. Apache-2.0.
$ErrorActionPreference = 'Stop'
$toolsDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$isArm64 = $env:PROCESSOR_ARCHITECTURE -eq 'ARM64'
$archName = if ($isArm64) { 'windows-arm64' } else { 'windows-x64' }
$checksum = if ($isArm64) { '@WINDOWS_ARM64_SHA256@' } else { '@WINDOWS_X64_SHA256@' }
$folder = "exc-v@VERSION@-$archName"
$packageArgs = @{
  packageName   = 'gencai'
  unzipLocation = $toolsDir
  url64bit      = "https://github.com/muratagenc/gencai/releases/download/v@VERSION@/exc-v@VERSION@-$archName.zip"
  checksum64    = $checksum
  checksumType64 = 'sha256'
}
Install-ChocolateyZipPackage @packageArgs
Install-BinFile -Name 'gencai' -Path (Join-Path $toolsDir "$folder/gencai.exe")
