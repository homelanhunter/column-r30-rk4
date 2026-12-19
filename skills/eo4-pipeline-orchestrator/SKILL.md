---
name: eo4-pipeline-orchestrator
description: >
  Clarifies axial positions (z_mm), apertures, materials (mu_r), and source
  parameters from column_spec.json before running modeling, EM/FEA,
  trajectory evaluation, dashboard rebuild, and portable ZIP packaging.
version: 1.0.0
project_root: C:\Users\User\E04 spot check\docs\column_r30_refined
triggers:
  - 跑 EO4 完整流程
  - eo4 pipeline
  - 更新鏡筒參數並重算
---

# EO4 Spot Check Pipeline Orchestrator

## Gate
先比對 `column_spec.json` 與基準（`main@c198b97`），列出變更的 `z_mm`、孔徑、`mu_r` 與發射源參數請使用者確認；`confirmed_geometry` 為 `false` 且未帶 `-SkipConfirmGate` 時不得執行求解。

## Entrypoint
```powershell
pwsh -NoProfile -File "C:\Users\User\E04 spot check\docs\column_r30_refined\scripts\Invoke-EO4Pipeline.ps1" `
  -SpecPath "C:\Users\User\E04 spot check\docs\column_r30_refined\column_spec.json"
## Release v2026.12.19-2337 (commit d447254)
- Wired CL/OL relative permeability saturation fallback in scripts/inject_eo4_wiring.py (Scheme B) while keeping Tip emission angle (inp-cone-mrad) decoupled.
- Added SVG ray zoom/pan controls (eo4-zoom-layer, wheel/drag, - / 1x / 2x / 4x / + toolbar) for inspecting narrow emission angles.
- Updated optics_config.json and results/eo4_spot_check_dashboard_latest.html, synced dist/EO4_Dashboard_Portable, and published EO4_Dashboard_Portable.zip to GitHub Release v2026.12.19-2337.
