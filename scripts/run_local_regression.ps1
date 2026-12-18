Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Resolve-Path (Join-Path $here "..")
Set-Location $root

$planPath = Join-Path $root "results\ibsimu_v3_validation_plan.json"
$csvPath  = Join-Path $root "results\v3_ibsimu_axis_grid_mag_cal.csv"
$scriptPy = Join-Path $root "scripts\reproduce_rk4_bz_baseline.py"

foreach ($f in @($planPath, $csvPath, $scriptPy)) {
    if (-not (Test-Path $f)) { throw "Missing required artifact: $f" }
}

$plan = Get-Content -Raw -Encoding UTF8 $planPath | ConvertFrom-Json
if ($plan.status -ne "rk4_csv_bz_baseline_locked_ibsimu_cyl_bz_blocked_by_dt_stiffness") {
    throw "Unexpected baseline status: $($plan.status)"
}
if ($plan.is_placeholder_bz -ne $false -or $plan.needs_field_sign_check -ne $false) {
    throw "Baseline gate flags drifted (is_placeholder_bz=$($plan.is_placeholder_bz), needs_field_sign_check=$($plan.needs_field_sign_check))"
}

python $scriptPy --check-only
Write-Host "LOCAL_REGRESSION_OK"
