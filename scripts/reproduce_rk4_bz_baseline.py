#!/usr/bin/env python3
"""Reproducible 3D Cartesian Lorentz RK4 baseline verifier (use_ez=False)."""
import csv
import json
import math
import pathlib
import sys

M_E = 9.1093837015e-31
Q_E = -1.602176634e-19
QM = Q_E / M_E
R0 = 0.002
ALPHAS_MRAD = [1.0, 3.0, 5.0]

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "results" / "v3_ibsimu_axis_grid_mag_cal.csv"
PLAN_PATH = ROOT / "results" / "ibsimu_v3_validation_plan.json"
OUT_PATH = ROOT / "results" / "rk4_bz_baseline_repro.json"

def load_axis_fields(csv_path: pathlib.Path):
    zs, bzs = [], []
    with csv_path.open(encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f):
            zs.append(float(row["z_mm"]) * 1e-3)
            bzs.append(float(row["Bz_T"]))
    dbz = [0.0] * len(zs)
    for i in range(len(zs)):
        if i == 0:
            dbz[i] = (bzs[1] - bzs[0]) / (zs[1] - zs[0])
        elif i == len(zs) - 1:
            dbz[i] = (bzs[-1] - bzs[-2]) / (zs[-1] - zs[-2])
        else:
            dbz[i] = (bzs[i + 1] - bzs[i - 1]) / (zs[i + 1] - zs[i - 1])
    return zs, bzs, dbz

def interp_1d(z_val: float, xs, ys) -> float:
    if z_val <= xs[0]:
        return ys[0]
    if z_val >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= z_val:
            lo = mid
        else:
            hi = mid
    t = (z_val - xs[lo]) / (xs[hi] - xs[lo])
    return ys[lo] + t * (ys[hi] - ys[lo])

def trace_cart_bz(v_beam: float, z_target: float, b_scale: float, zs, bzs, dbz, n_steps: int = 8000):
    v0 = math.sqrt(2.0 * abs(Q_E) * v_beam / M_E)
    rows = []
    for a_mrad in ALPHAS_MRAD:
        a = a_mrad * 1e-3
        x, y, z = R0, 0.0, 0.0
        vx, vy, vz = v0 * math.sin(a), 0.0, v0 * math.cos(a)
        dt = (z_target / max(vz, 1.0)) / n_steps
        min_rho, min_z = R0, 0.0
        cross_z = None
        prev_sign = 1.0

        def acc(x_s, y_s, z_s, vx_s, vy_s, vz_s):
            bz = b_scale * interp_1d(z_s, zs, bzs)
            d_factor = -0.5 * b_scale * interp_1d(z_s, zs, dbz)
            bx, by = d_factor * x_s, d_factor * y_s
            return (
                QM * (vy_s * bz - vz_s * by),
                QM * (vz_s * bx - vx_s * bz),
                QM * (vx_s * by - vy_s * bx),
            )

        for _ in range(n_steps):
            ax1, ay1, az1 = acc(x, y, z, vx, vy, vz)
            x2, y2, z2 = x + 0.5 * dt * vx, y + 0.5 * dt * vy, z + 0.5 * dt * vz
            vx2, vy2, vz2 = vx + 0.5 * dt * ax1, vy + 0.5 * dt * ay1, vz + 0.5 * dt * az1
            ax2, ay2, az2 = acc(x2, y2, z2, vx2, vy2, vz2)

            x3, y3, z3 = x + 0.5 * dt * vx2, y + 0.5 * dt * vy2, z + 0.5 * dt * vz2
            vx3, vy3, vz3 = vx + 0.5 * dt * ax2, vy + 0.5 * dt * ay2, vz + 0.5 * dt * az2
            ax3, ay3, az3 = acc(x3, y3, z3, vx3, vy3, vz3)

            x4, y4, z4 = x + dt * vx3, y + dt * vy3, z + dt * vz3
            vx4, vy4, vz4 = vx + dt * ax3, vy + dt * ay3, vz + dt * az3
            ax4, ay4, az4 = acc(x4, y4, z4, vx4, vy4, vz4)

            x += (dt / 6.0) * (vx + 2 * vx2 + 2 * vx3 + vx4)
            y += (dt / 6.0) * (vy + 2 * vy2 + 2 * vy3 + vy4)
            z += (dt / 6.0) * (vz + 2 * vz2 + 2 * vz3 + vz4)
            vx += (dt / 6.0) * (ax1 + 2 * ax2 + 2 * ax3 + ax4)
            vy += (dt / 6.0) * (ay1 + 2 * ay2 + 2 * ay3 + ay4)
            vz += (dt / 6.0) * (az1 + 2 * az2 + 2 * az3 + az4)

            rho = math.hypot(x, y)
            if rho < min_rho:
                min_rho, min_z = rho, z
            proj = x * R0
            if cross_z is None and prev_sign > 0 and proj <= 0:
                cross_z = round(z, 4)
            prev_sign = proj if proj != 0 else prev_sign
            if z >= z_target:
                break

        rho_end = math.hypot(x, y)
        rows.append({
            "alpha_mrad": a_mrad,
            "rho_end_m": rho_end,
            "min_z_m": round(min_z, 4),
            "cross_z_m": cross_z,
            "vz_over_v0": round(vz / v0, 4),
        })

    rms_rho = math.sqrt(sum(r["rho_end_m"] ** 2 for r in rows) / len(rows))
    return {
        "b_scale": b_scale,
        "z_target_m": z_target,
        "rms_rho_m": rms_rho,
        "cross_z_m": {str(r["alpha_mrad"]): r["cross_z_m"] for r in rows},
        "rows": rows,
    }

def main():
    zs, bzs, dbz = load_axis_fields(CSV_PATH)
    cases = [
        ("5000V_ref_z_0p29m", 5000.0, 0.290, 1.2111),
        ("2500V_ref_z_0p199m", 2500.0, 0.199, 2.0800),
    ]
    repro = {
        "solver": "3d_cartesian_lorentz_rk4",
        "source_csv": "results/v3_ibsimu_axis_grid_mag_cal.csv",
        "use_ez": False,
    }
    for key, v_beam, z_target, b_scale in cases:
        repro[key] = trace_cart_bz(v_beam, z_target, b_scale, zs, bzs, dbz)

    check_only = "--check-only" in sys.argv[1:]
    if not check_only:
        OUT_PATH.write_text(json.dumps(repro, indent=2), encoding="utf-8")

    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    locked = plan["active_rk4_baseline"]
    ok = True
    if not check_only:
        print(f"SAVED: {OUT_PATH}")
    for key, _, _, _ in cases:
        ref_rms = locked[key]["rms_rho_m"]
        got_rms = repro[key]["rms_rho_m"]
        rel_diff = abs(got_rms - ref_rms) / max(ref_rms, 1e-30)
        cross_match = repro[key]["cross_z_m"] == locked[key]["cross_z_m"]
        pass_case = rel_diff < 1e-3 and cross_match
        ok = ok and pass_case
        print(f"[{ 'PASS' if pass_case else 'FAIL' }] {key} | rms_rho={got_rms:.6e} (ref={ref_rms:.6e}, rel_diff={rel_diff:.2e}) | cross_z_match={cross_match}")
        print(f"   cross_z={repro[key]['cross_z_m']}")

    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()