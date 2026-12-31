param([ValidateSet("arm64","x64")][string]$Cpu)
$ErrorActionPreference = "Stop"
if ($env:RUNNER_ARCH -ne $Cpu -or [Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString() -ne $Cpu) {
    throw "Hosted OS architecture mismatch"
}
$leaf = if ($IsWindows) { "python.exe" } else { "bin/python3" }
$versions = Get-ChildItem -Directory (Join-Path $env:RUNNER_TOOL_CACHE Python) |
    Where-Object { $_.Name -match '^3\.14\.\d+$' } | Sort-Object { [version]$_.Name } -Descending
foreach ($version in $versions) {
    $python = Join-Path $version.FullName "$Cpu/$leaf"
    if (!(Test-Path -LiteralPath $python -PathType Leaf)) { continue }
    & $python -I -c 'import sys, platform; sys.exit(sys.version_info[:2] != (3,14) or platform.machine().lower() not in (["amd64","x86_64"] if sys.argv[1]=="x64" else ["arm64","aarch64"]))' $Cpu
    if ($LASTEXITCODE) { throw "Python architecture mismatch" }
    if (Test-Path .venv) { throw "Expected a fresh checkout" }
    & $python -I -m venv --without-pip .venv
    if ($LASTEXITCODE) { throw "Virtual environment creation failed" }
    $exe = if ($IsWindows) { ".venv/Scripts/python.exe" } else { ".venv/bin/python" }
    "BOOTSTRAP_PY=$python" | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
    "PY=$exe" | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
    exit 0
}
throw "No matching stable CPython 3.14 in hosted tool cache"
