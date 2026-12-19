from __future__ import annotations

import argparse
import json
import math
import pathlib
from typing import Dict, List, Tuple

import eval_ez_coupling as ez

ROOT = pathlib.Path(__file__).resolve().parent.parent


def linspace(start: float, stop: float, num: int) -> List[float]:
    if num <= 1:
        return [start]
    step = (stop - start) / (num - 1)
    return [start + i * step for i in range(num)]


def trace_ray_samples(
    grid: Dict[str, List[float]],
    energy_ev: float,
    use_ez: bool,
    ez_sign: float,
    z_start_m: float,
    z_end_m: float,
    dt: float,
    max_steps: int,
    r0_m: float,
    pitch_rad: float,
    azim_rad: float,
    rho_guard_m: float = 1.0,
) -> Tuple[bool, List[Tuple[float, float, float]]]:
    zs = grid["z_m"]
    bzs = grid["Bz"]
    ezs = grid["Ez"]

    v0 = math.sqrt(2.0 * ez.E_OVER_M * energy_ev)
    x = r0_m * math.cos(azim_rad)
    y = r0_m * math.sin(azim_rad)
    z = z_start_m

    v_perp = v0 * math.sin(pitch_rad)
    vz = v0 * math.cos(pitch_rad)
    vx = -v_perp * math.cos(azim_rad)
    vy = -v_perp * math.sin(azim_rad)

    state = [x, y, z, vx, vy, vz]
    samples: List[Tuple[float, float, float]] = [(state[2], state[0], state[1])]
    aborted_early = False

    def deriv(st: List[float]) -> List[float]:
        sx, sy, sz, svx, svy, svz = st
        bz = ez.interp_linear(zs, bzs, sz)
        dbz_dz = ez.grad_central(zs, bzs, sz)
        r = math.hypot(sx, sy)
        if r > 1e-12:
            br = -0.5 * r * dbz_dz
            bx = br * (sx / r)
            by = br * (sy / r)
        else:
            bx = 0.0
            by = 0.0

        ax = -ez.E_OVER_M * (svy * bz - svz * by)
        ay = -ez.E_OVER_M * (svz * bx - svx * bz)
        az = -ez.E_OVER_M * (svx * by - svy * bx)
        if use_ez:
            az += ez_sign * ez.E_OVER_M * ez.interp_linear(zs, ezs, sz)
        return [svx, svy, svz, ax, ay, az]

    for _ in range(max_steps):
        if math.hypot(state[0], state[1]) > rho_guard_m:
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
        samples.append((state[2], state[0], state[1]))

    return aborted_early, samples


def eval_ensemble_focus(
    grid: Dict[str, List[float]],
    energy_ev: float,
    use_ez: bool,
    ez_sign: float,
    z_min_m: float,
    z_max_m: float,
    dt: float,
    max_steps: int,
    r0_list_m: List[float],
    pitch_list_rad: List[float],
    azim_list_rad: List[float],
) -> Dict[str, object]:
    z_start = max(grid["z_m"][0], z_min_m)
    z_end = min(grid["z_m"][-1], z_max_m)
    planes = linspace(z_start, z_end, 121)

    rays_xy_at_plane: List[List[Tuple[float, float]]] = [[] for _ in planes]
    abort_count = 0
    total_rays = 0

    for r0 in r0_list_m:
        for pitch in pitch_list_rad:
            for azim in azim_list_rad:
                total_rays += 1
                aborted, samples = trace_ray_samples(
                    grid=grid,
                    energy_ev=energy_ev,
                    use_ez=use_ez,
                    ez_sign=ez_sign,
                    z_start_m=z_start,
                    z_end_m=z_end,
                    dt=dt,
                    max_steps=max_steps,
                    r0_m=r0,
                    pitch_rad=pitch,
                    azim_rad=azim,
                )
                if aborted:
                    abort_count += 1
                sz = [s[0] for s in samples]
                sx = [s[1] for s in samples]
                sy = [s[2] for s in samples]
                for idx, zp in enumerate(planes):
                    if zp <= sz[-1]:
                        rays_xy_at_plane[idx].append((
                            ez.interp_linear(sz, sx, zp),
                            ez.interp_linear(sz, sy, zp),
                        ))

    best = None
    profile = []
    for zp, pts in zip(planes, rays_xy_at_plane):
        if not pts:
            continue
        rms_rho = math.sqrt(sum(x * x + y * y for x, y in pts) / len(pts))
        radii = sorted(math.hypot(x, y) for x, y in pts)
        d50 = radii[len(radii) // 2]
        row = {"z_m": zp, "rms_rho_m": rms_rho, "d50_rho_m": d50, "n_rays": len(pts)}
        profile.append(row)
        if best is None or rms_rho < best["rms_rho_m"]:
            best = row

    return {
        "total_rays": total_rays,
        "aborted_rays": abort_count,
        "z_window_m": [z_start, z_end],
        "best_focus": best,
        "end_plane": profile[-1] if profile else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone RMS spot & focal plane evaluator.")
    parser.add_argument("--base-csv", default="results/v3_ibsimu_axis_grid_mag_cal.csv")
    parser.add_argument("--cand-csv", default="results/v3_ibsimu_axis_grid_mag_cal_ez_cand.csv")
    parser.add_argument("--out-json", default="results/spot_focus_eval.json")
    parser.add_argument("--ez-sign", type=float, default=-1.0)
    parser.add_argument("--dt", type=float, default=5e-13)
    parser.add_argument("--max-steps", type=int, default=400000)
    args = parser.parse_args()

    base_grid = ez.load_grid(ROOT / args.base_csv)
    cand_grid = ez.load_grid(ROOT / args.cand_csv)
    audit = ez.check_field_audit(base_grid, cand_grid)

    r0_list = [5e-5, 1e-4, 2e-4]
    pitch_list = [0.0, 0.005, 0.01]
    azim_list = [0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi]

    cases_cfg = {
        "5000": (0.05, 0.29),
        "2500": (0.05, 0.199),
    }
    report = {
        "audit": audit,
        "ez_sign": args.ez_sign,
        "dt_s": args.dt,
        "cases": {},
    }

    for energy_str, (z_min, z_max) in cases_cfg.items():
        e_v = float(energy_str)
        res = {
            "base_ez_false": eval_ensemble_focus(base_grid, e_v, False, args.ez_sign, z_min, z_max, args.dt, args.max_steps, r0_list, pitch_list, azim_list),
            "base_ez_true": eval_ensemble_focus(base_grid, e_v, True, args.ez_sign, z_min, z_max, args.dt, args.max_steps, r0_list, pitch_list, azim_list),
            "cand_ez_true": eval_ensemble_focus(cand_grid, e_v, True, args.ez_sign, z_min, z_max, args.dt, args.max_steps, r0_list, pitch_list, azim_list),
        }
        report["cases"][energy_str] = res
        for label, item in res.items():
            bf = item["best_focus"]
            print(
                f"[{energy_str}V {label:12s}] aborted={item['aborted_rays']}/{item['total_rays']} "
                f"| z*={bf['z_m']:.4f}m | rms_rho*={bf['rms_rho_m']:.3e}m | d50*={bf['d50_rho_m']:.3e}m"
            )

    out_path = ROOT / args.out_json
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("SAVED:", out_path)


if __name__ == "__main__":
    main()
