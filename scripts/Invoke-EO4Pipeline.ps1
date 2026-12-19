param(
    [Parameter(Mandatory = $true)][string]$SpecPath,
    [switch]$SkipConfirmGate
)

$ErrorActionPreference = "Stop"
$root = "C:\Users\User\E04 spot check\docs\column_r30_refined"
Set-Location $root

if (-not (Test-Path $SpecPath)) {
    throw "Spec file not found: $SpecPath"
}

$spec = Get-Content $SpecPath -Raw -Encoding UTF8 | ConvertFrom-Json
if (-not $SkipConfirmGate -and -not $spec.confirmed_geometry) {
    Write-Host "[GATE] confirmed_geometry is false. Review parameters below before running:" -ForegroundColor Yellow
    $spec.geometry_z_mm | Format-Table -AutoSize
    $spec.apertures_um | Format-Table -AutoSize
    $spec.materials | Format-Table -AutoSize
    $spec.source | Format-Table -AutoSize
    exit 2
}

$runDir = Join-Path $root ("results\runs\" + $spec.run_id)
New-Item -ItemType Directory -Path $runDir -Force | Out-Null
Copy-Item $SpecPath (Join-Path $runDir "column_spec.json") -Force

# 1. Geometry & Mesh (hook your FreeCAD / gmsh script here)
# python scripts\build_geometry_and_mesh.py --spec $SpecPath --out $runDir

# 2. EM / FEA Solve (hook your ElmerSolver / COMSOL batch command here)
# ElmerSolver (Join-Path $runDir "case.sif")

# 3. Trajectory & Spot Focus Evaluation
python "scripts\eval_spot_focus.py"

# 4. Rebuild Dashboard & Sync Portable ZIP
python "scripts\build_dashboard_html.py"
if ($spec.gates.rebuild_portable_zip) {
    $pkgDir = "dist\EO4_Dashboard_Portable"
    $zipPath = "dist\EO4_Dashboard_Portable.zip"
    New-Item -ItemType Directory -Path $pkgDir -Force | Out-Null
    Copy-Item "results\eo4_spot_check_dashboard_latest.html" "$pkgDir\EO4_Dashboard.html" -Force
    Copy-Item "optics_config.json" "$pkgDir\optics_config.json" -Force
    if (Test-Path "README.txt") { Copy-Item "README.txt" "$pkgDir\README.txt" -Force }
    if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
    Compress-Archive -Path "$pkgDir\*" -DestinationPath $zipPath -Force
}

Write-Host "[DONE] Pipeline completed -> $runDir" -ForegroundColor Green
