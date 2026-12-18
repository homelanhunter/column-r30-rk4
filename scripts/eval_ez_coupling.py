from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
from typing import Dict, List

ROOT = pathlib.Path(__file__).resolve().parent.parent
E_OVER_M = 1.75882001076e11


def load_grid(csv_path: pathlib.Path) -> Dict[str, List[float]]:
    with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"Empty CSV: {csv_path}")

    z_m = [float(r["z_mm"]) * 1e-3 for r in rows]
    v_interp = [float(r["V_interp"]) for r in rows]
    ez_interp = [float(r["Ez_interp"]) for r in rows]
    bz_t = [float(r["Bz_T"]) for r in rows]

    order = sorted(range(len(z_m)), key=lambda i: z_m[i])
    return {
        "z_m": [z_m[i] for i in order],
        "V": [v_interp[i] for i in order],
        "Ez": [ez_interp[i] for i in order],
        "Bz": [bz_t[i] for i in order],
    }


def interp_linear(xs: List[float], ys: List[float], x: float) -> float:
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    dx = xs[hi] - xs[lo]
    if dx == 0.0:
        return ys[lo]
    return ys[lo] + ((x - xs[lo]) / dx) * (ys[hi] - ys[lo])


def grad_central(xs: List[float], ys: List[float], x: float) -> float:
    eps = 1e-5
    x0 = max(xs[0], x - eps)
    x1 = min(xs[-1], x + eps)
    if x1 == x0:
        return 0.0
    return (interp_linear(xs, ys, x1) - interp_linear(xs, ys, x0)) / (x1 - x0)


def check_field_audit(base: Dict[str, List[float]], cand: Dict[str, List[float]]) -> Dict[str, object]:
    n = min(len(base["z_m"]), len(cand["z_m"]))
    max_bz_diff = max(abs(base["Bz"][i] - cand["Bz"][i]) for i in range(n))
    max_v_diff = max(abs(base["V"][i] - cand["V"][i]) for i in range(n))
    ez_diffs = [
        (base["z_m"][i] * 1e3, base["Ez"][i], cand["Ez"][i], cand["Ez"][i] - base["Ez"][i])
        for i in range(n)
        if abs(cand["Ez"][i] - base["Ez"][i]) > 1e-6
    ]
    return {
        "rows": n,
        "max_abs_Bz_diff_T": max_bz_diff,
        "max_abs_V_diff_V": max_v_diff,
        "ez_changed_rows": len(ez_diffs),
        "ez_changes_summary": [
            {"z_mm": z, "base_Ez": b, "cand_Ez": c, "delta": d} for z, b, c, d in ez_diffs
        ],
    }


def rk4_trace(
    grid: Dict[str, List[float]],
    energy_ev: float,
    use_ez: bool,
    ez_sign: float = -1.0,
    z_end_m: float = 0.29,
    dt: float = 5e-13,
    max_steps: int = 400000,
    r0_m: float = 2e-4,
    pitch_rad: float = 0.01,
    rho_guard_m: float = 1.0,
) -> Dict[str, object]:
    zs = grid["z_m"]
    bzs = grid["Bz"]
    ezs = grid["Ez"]

    v0 = math.sqrt(2.0 * E_OVER_M * energy_ev)
    state = [r0_m, 0.0, zs[0], 0.0, v0 * math.sin(pitch_rad), v0 * math.cos(pitch_rad)]
    rhos: List[float] = []
    vz_ratios: List[float] = []
    aborted_early = False

    def deriv(st: List[float]) -> List[float]:
        x, y, z, vx, vy, vz = st
        bz = interp_linear(zs, bzs, z)
        dbz_dz = grad_central(zs, bzs, z)
        r = math.hypot(x, y)
        if r > 1e-12:
            br = -0.5 * r * dbz_dz
            bx = br * (x / r)
            by = br * (y / r)
        else:
            bx = 0.0
            by = 0.0

        ax = -E_OVER_M * (vy * bz - vz * by)
        ay = -E_OVER_M * (vz * bx - vx * bz)
        az = -E_OVER_M * (vx * by - vy * bx)
        if use_ez:
            az += ez_sign * E_OVER_M * interp_linear(zs, ezs, z)
        return [vx, vy, vz, ax, ay, az]

    for _ in range(max_steps):
        rho_cur = math.hypot(state[0], state[1])
        if rho_cur > rho_guard_m:
            aborted_early = True
            break
        if state[2] >= z_end_m:
            break

        k1 = deriv(state)
        s2 = [state[i] + 0.5 * dt * k1[i] for i in range(6)]
        k2 = deriv(s2)
        s3 = [state[i] + 0.5 * dt * k2[i] for i in range(6)]
        k3 = deriv(s3)
        s4 = [state[i] + dt * k3[i] for i in range(6)]
        k4 = deriv(s4)

        state = [
            state[i] + (dt / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i])
            for i in range(6)
        ]
        rhos.append(math.hypot(state[0], state[1]))
        vz_ratios.append(state[5] / v0)

    rms_rho = math.sqrt(sum(r * r for r in rhos) / len(rhos)) if rhos else math.nan
    return {
        "integrator": "rk4_dt",
        "dt_s": dt,
        "steps": len(rhos),
        "aborted_early": aborted_early,
        "v0_mps": v0,
        "final_z_m": state[2],
        "final_rho_m": math.hypot(state[0], state[1]),
        "rms_rho_m": rms_rho,
        "final_vz_over_v0": state[5] / v0,
        "max_vz_over_v0": max(vz_ratios) if vz_ratios else math.nan,
        "min_vz_over_v0": min(vz_ratios) if vz_ratios else math.nan,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone Ez coupling evaluator (non-destructive).")
    parser.add_argument("--base-csv", default="results/v3_ibsimu_axis_grid_mag_cal.csv")
    parser.add_argument("--cand-csv", default="results/v3_ibsimu_axis_grid_mag_cal_ez_cand.csv")
    parser.add_argument("--out-json", default="results/ez_coupling_eval.json")
    parser.add_argument("--energies", default="5000,2500")
    parser.add_argument("--ez-sign", type=float, default=-1.0)
    parser.add_argument("--dt", type=float, default=5e-13)
    parser.add_argument("--max-steps", type=int, default=400000)
    args = parser.parse_args()

    base_grid = load_grid(ROOT / args.base_csv)
    cand_grid = load_grid(ROOT / args.cand_csv)
    audit = check_field_audit(base_grid, cand_grid)

    energies = [float(x.strip()) for x in args.energies.split(",") if x.strip()]
    report = {
        "base_csv": args.base_csv,
        "cand_csv": args.cand_csv,
        "ez_sign": args.ez_sign,
        "dt_s": args.dt,
        "audit": audit,
        "cases": {},
    }

    print(f"[AUDIT] rows={audit['rows']} | max_Bz_diff={audit['max_abs_Bz_diff_T']:.3e} | ez_changed_rows={audit['ez_changed_rows']}")
    for e_v in energies:
        z_end = 0.29 if abs(e_v - 5000.0) < 1e-6 else (0.199 if abs(e_v - 2500.0) < 1e-6 else 0.25)
        base_off = rk4_trace(base_grid, e_v, use_ez=False, ez_sign=args.ez_sign, z_end_m=z_end, dt=args.dt, max_steps=args.max_steps)
        base_on = rk4_trace(base_grid, e_v, use_ez=True, ez_sign=args.ez_sign, z_end_m=z_end, dt=args.dt, max_steps=args.max_steps)
        cand_on = rk4_trace(cand_grid, e_v, use_ez=True, ez_sign=args.ez_sign, z_end_m=z_end, dt=args.dt, max_steps=args.max_steps)

        report["cases"][str(int(e_v))] = {
            "z_end_m": z_end,
            "base_use_ez_false": base_off,
            "base_use_ez_true": base_on,
            "cand_use_ez_true": cand_on,
        }
        print(
            f"[{int(e_v)}V z={z_end:.3f}m] "
            f"base(off): rms_rho={base_off['rms_rho_m']:.3e}, vz/v0={base_off['final_vz_over_v0']:.4f} | "
            f"base(on): rms_rho={base_on['rms_rho_m']:.3e}, vz/v0={base_on['final_vz_over_v0']:.4f} | "
            f"cand(on): rms_rho={cand_on['rms_rho_m']:.3e}, vz/v0={cand_on['final_vz_over_v0']:.4f}"
        )

    out_path = ROOT / args.out_json
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("SAVED:", out_path)


if __name__ == "__main__":
    main()
