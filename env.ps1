param(
    [string] $BlenderPath = "C:\\Program Files\\Blender Foundation\\Blender 3.6\\blender.exe",
    [string] $Python = ""  # e.g., 3.10 or 3.11
)
$ErrorActionPreference = "Stop"

# Load local defaults if present (can define $LocalPython and $LocalBlenderPath)
if (Test-Path ".\env.local.ps1") {
    try {
        . .\env.local.ps1
        if ($Python -eq "" -and $LocalPython) { $Python = $LocalPython }
        if ($BlenderPath -eq "" -and $LocalBlenderPath) { $BlenderPath = $LocalBlenderPath }
    } catch { Write-Warning "[env] Failed to import env.local.ps1: $_" }
}

if ($BlenderPath -ne "") {
    if (-not (Test-Path $BlenderPath)) {
        $exe = Join-Path $BlenderPath "blender.exe"
        if (Test-Path $exe) { $BlenderPath = $exe } else { Write-Warning "[env] Provided -BlenderPath not found: $BlenderPath" }
    }
    if (Test-Path $BlenderPath) {
        $env:BLENDER_PATH = $BlenderPath
        Write-Host "[env] BLENDER_PATH set to: $env:BLENDER_PATH" -ForegroundColor Yellow
    }
}

Write-Host "[env] Creating virtual environment in .venv" -ForegroundColor Cyan
if (!(Test-Path ".\.venv")) {
    if ($Python -ne "") {
        try {
            & py -$Python -V | Out-Null
        } catch {
            Write-Error "[env] Requested Python $Python not found by 'py'. Install Python $Python and try again."; exit 1
        }
        & py -$Python -m venv .\.venv
    } else {
        python -m venv .\.venv
    }
}

Write-Host "[env] Activating virtual environment" -ForegroundColor Cyan
. .\.venv\Scripts\Activate.ps1

# Check Python version for dependency compatibility
$pyver = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($pyver -ne "3.10" -and $pyver -ne "3.11") {
    Write-Warning "[env] Detected Python $pyver in venv. Recommended 3.10/3.11 for prebuilt wheels (NumPy/Open3D)."
}

Write-Host "[env] Upgrading pip" -ForegroundColor Cyan
python -m pip install --upgrade pip

Write-Host "[env] Installing requirements" -ForegroundColor Cyan
pip install -r requirements.txt
$code = $LASTEXITCODE
if ($code -ne 0) {
    Write-Warning "[env] pip install -r requirements.txt failed (code=$code). Attempting staged install without Jupyter extras."
    # Core scientific stack
    pip install numpy==1.26.4 opencv-python==4.10.0.84 imageio==2.34.1 pillow==10.4.0 matplotlib==3.9.0 pyyaml==6.0.2 tqdm==4.66.4 scipy==1.13.1 pandas==2.2.2
    # Open3D without heavy Jupyter deps
    pip install open3d==0.18.0 --no-deps
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "[env] Open3D installation failed. You can: (1) enable Windows long paths and retry, or (2) skip Open3D (depth ICP baseline disabled)."
        Write-Host  "    Enable long paths: run as admin 'REG ADD HKLM\\SYSTEM\\CurrentControlSet\\Control\\FileSystem /v LongPathsEnabled /t REG_DWORD /d 1 /f' then reboot." -ForegroundColor Yellow
    }
}

Write-Host "[env] Done." -ForegroundColor Green
