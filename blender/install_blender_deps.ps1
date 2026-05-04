param(
    [string] $BlenderPath = $env:BLENDER_PATH,
    [string[]] $Packages = @("pyyaml")
)
$ErrorActionPreference = "Stop"

if (-not $BlenderPath) { $BlenderPath = "C:\\Program Files\\Blender Foundation\\Blender 3.6\\blender.exe" }
if (Test-Path $BlenderPath -PathType Container) { $BlenderPath = Join-Path $BlenderPath "blender.exe" }
if (-not (Test-Path $BlenderPath -PathType Leaf)) { Write-Error "Blender not found at '$BlenderPath'"; exit 1 }

Write-Host "[blender-deps] Blender: $BlenderPath" -ForegroundColor Cyan

# Try to ask Blender which Python it uses
$pyLines = & $BlenderPath -b --python-expr "import sys; print(sys.executable)" 2>&1
$pyExe = ($pyLines | Where-Object { $_ -like "*python.exe*" } | Select-Object -Last 1).ToString().Trim()

if (-not $pyExe -or -not (Test-Path $pyExe)) {
    # Fallback: try common relative location: <blender_dir>\<major.minor>\python\bin\python.exe
    $bdir = Split-Path $BlenderPath -Parent
    $candidates = @()
    $candidates += Join-Path $bdir "4.6\python\bin\python.exe"
    $candidates += Join-Path $bdir "4.5\python\bin\python.exe"
    $candidates += Join-Path $bdir "4.4\python\bin\python.exe"
    $candidates += Join-Path $bdir "4.0\python\bin\python.exe"
    $candidates += Join-Path $bdir "3.6\python\bin\python.exe"
    $pyExe = ($candidates | Where-Object { Test-Path $_ } | Select-Object -First 1)
}

if (-not $pyExe -or -not (Test-Path $pyExe)) {
    Write-Error "[blender-deps] Could not locate Blender's Python interpreter."
    exit 1
}

Write-Host "[blender-deps] Blender Python: $pyExe" -ForegroundColor Yellow

& $pyExe -m ensurepip | Out-Null
& $pyExe -m pip install --upgrade pip | Out-Null

foreach ($pkg in $Packages) {
    Write-Host "[blender-deps] Installing $pkg" -ForegroundColor Cyan
    & $pyExe -m pip install $pkg
}

Write-Host "[blender-deps] Done." -ForegroundColor Green

