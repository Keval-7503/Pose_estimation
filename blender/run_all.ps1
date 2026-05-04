param(
    [ValidateSet("eevee","cycles")]
    [string] $Engine = "eevee",
    [string] $CameraPreset = "kinect",
    [int] $Seed = 7,
    [string] $BlenderPath = $env:BLENDER_PATH
)
$ErrorActionPreference = "Stop"
if (-not $BlenderPath) { $BlenderPath = "C:\\Program Files\\Blender Foundation\\Blender 3.6\\blender.exe" }
if (Test-Path $BlenderPath -PathType Container) {
    $BlenderPath = Join-Path $BlenderPath "blender.exe"
}
if (-not (Test-Path $BlenderPath -PathType Leaf)) {
    Write-Error "Blender not found at '$BlenderPath'. Pass -BlenderPath 'C:\\path\\to\\blender.exe' or its folder."
    exit 1
}

& $BlenderPath -b -P .\gen_dataset.py -- --out_root "..\dataset" --engine $Engine --camera_preset $CameraPreset --seed $Seed
