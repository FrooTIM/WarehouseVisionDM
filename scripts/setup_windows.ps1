# Windows setup without WSL: MSYS2 UCRT64 (gcc, cmake, boost, pybind11) builds the Start-Kit
# natively, and a Windows Python venv runs the experiments.
#   powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1
# Afterwards:  .venv\Scripts\python -m experiments.e05_strong_rules.run smoke
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Msys = if ($env:WVDM_MSYS2_ROOT) { $env:WVDM_MSYS2_ROOT } else { "C:\msys64" }

if (-not (Test-Path "$Msys\usr\bin\bash.exe")) {
    winget install --id MSYS2.MSYS2 -e --silent --accept-source-agreements --accept-package-agreements
}
$env:MSYSTEM = "UCRT64"; $env:CHERE_INVOKING = "1"; $env:MSYS2_PATH_TYPE = "inherit"
$bash = "$Msys\usr\bin\bash.exe"
# First run of pacman may update the core and exit; run it twice.
& $bash -lc "pacman -Syu --noconfirm" ; & $bash -lc "pacman -Syu --noconfirm"
& $bash -lc "pacman -S --needed --noconfirm make mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-cmake mingw-w64-ucrt-x86_64-boost mingw-w64-ucrt-x86_64-pybind11 mingw-w64-ucrt-x86_64-python"
if ($LASTEXITCODE -ne 0) { throw "pacman failed" }

# Build the Start-Kit with our event layer, and fetch the LoRR 2023 small warehouse.
Push-Location $Root
try {
    $env:CMAKE_GENERATOR = "MSYS Makefiles"
    & $bash -lc "./scripts/setup_startkit.sh"
    if ($LASTEXITCODE -ne 0) { throw "Start-Kit build failed" }
    & $bash -lc "PYTHON=python3 ./scripts/fetch_warehouse_small.sh"
    if ($LASTEXITCODE -ne 0) { throw "warehouse fetch failed" }

    if (-not (Test-Path ".venv\Scripts\python.exe")) { py -3 -m venv .venv }
    & .venv\Scripts\python.exe -m pip install --upgrade pip
    & .venv\Scripts\python.exe -m pip install numpy pillow psutil
    & .venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
    Write-Host "Done. Smoke test: .venv\Scripts\python -m experiments.e05_strong_rules.run smoke"
} finally { Pop-Location }
