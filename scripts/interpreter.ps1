param([ValidateSet("arm64","x64")][string]$Cpu, [switch]$ProbeOnly)
$ErrorActionPreference = "Stop"
if ($env:RUNNER_ARCH -ne $Cpu -or [Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString() -ne $Cpu) {
    throw "Hosted OS architecture mismatch"
}
$expectedShell = if ($Cpu -eq "arm64") { "7.6.11" } else { "7.6.10" }
if ($PSVersionTable.PSVersion.ToString() -ne $expectedShell) { throw "Unreviewed PowerShell" }
# Reserve five minutes for checkout and job setup. The workflow timeout is authoritative.
$seconds = if ($Cpu -eq "arm64") { 1800 } else { 900 }
if ($ProbeOnly -or $Cpu -eq "arm64") {
    $env:QUALIFICATION_DEADLINE = [string]([DateTimeOffset]::UtcNow.ToUnixTimeSeconds() + $seconds)
    "QUALIFICATION_DEADLINE=$env:QUALIFICATION_DEADLINE" | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
}
$python = & python3 -I -S -B scripts/preflight.py $Cpu select
if ($LASTEXITCODE -or !$python -or $python -is [array]) { throw "No reviewed tool-cache interpreter" }
& $python -I -B scripts/preflight.py $Cpu host
if ($LASTEXITCODE) { throw "Incompatible runner" }
if ($ProbeOnly) { exit 0 }
if ((Test-Path .venv) -or (Test-Path .audit)) { throw "Expected clean environments" }
& $python -I -B -m venv --without-pip .venv
if ($LASTEXITCODE) { throw "Environment creation failed" }
& ./.venv/bin/python -I -B scripts/preflight.py $Cpu build
if ($LASTEXITCODE) { throw "Incompatible build environment" }
"BOOTSTRAP_PY=$python" | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
"PY=.venv/bin/python" | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
