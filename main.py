"""
CR-RSMA Uplink SVC — Max-Min Fairness simulation (updated_setup v2).

Usage:
    python main.py              # full run, 400 MC realizations
    python main.py --quick      # 60 realizations for smoke-test
"""
from __future__ import annotations
import argparse
import os
from dataclasses import replace

import numpy as np

from src.config import SimConfig, dbm_to_watt
from src.simulate import sweep, single_shot_layers, SCHEMES
from src.visualize import (plot_sweep, plot_per_user_bar, plot_rate_region_2d,
                           plot_pu_guarantee, plot_outage_per_layer)
from src.channel import sample_channels, normalized_gains


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", default="results")
    args = parser.parse_args()

    cfg = SimConfig()
    if args.quick:
        cfg = replace(cfg, n_realizations=60)
    os.makedirs(args.out, exist_ok=True)

    print("=" * 70)
    print("CR-RSMA Uplink SVC — Max-Min Fairness Simulation  (updated_setup v2)")
    print("=" * 70)
    print(f"K={cfg.K} SUs | L={cfg.L} SVC layers | n_MC={cfg.n_realizations}")
    print(f"PSNR_svc={cfg.PSNR_svc} | MOS_svc={cfg.MOS_svc}")
    print(f"P_max={cfg.P_max_dBm} dBm | P_PU={cfg.P_pu_dBm} dBm | "
          f"R_PU*={cfg.R_pu_target} bps/Hz | I_th={cfg.I_th_dBm} dBm | R_svc={cfg.R_svc}")
    print()

    # ------------------------------------------------------------------
    # Figure 0: 2-user MAC rate region (pedagogical)
    # ------------------------------------------------------------------
    print("[FIG 0] 2-user MAC rate region ...")
    cfg2 = replace(cfg, K=2, n_realizations=1)
    h, _, _, N0 = sample_channels(cfg2)
    gamma2 = normalized_gains(h, N0)[0]
    plot_rate_region_2d(gamma2,
                        os.path.join(args.out, "fig0_mac_region.png"),
                        P=dbm_to_watt(cfg.P_max_dBm) * np.ones(2))

    # ------------------------------------------------------------------
    # Sweep 1: P_max — all schemes
    # ------------------------------------------------------------------
    print("\n[FIG 1] Sweep P_max (dBm) ...")
    p_vals = [10, 15, 20, 25, 30, 35]
    res1 = sweep(cfg, "P_max_dBm", p_vals)
    plot_sweep(p_vals, "SU power budget  P_max (dBm)", res1,
               "min_mos", "Min-user MOS",
               "Max-Min QoE (MOS) vs SU power budget",
               os.path.join(args.out, "fig1_minmos_vs_Pmax.png"))
    plot_sweep(p_vals, "SU power budget  P_max (dBm)", res1,
               "avg_mos", "Average MOS",
               "Average QoE (MOS) vs SU power budget",
               os.path.join(args.out, "fig1b_avgmos_vs_Pmax.png"))
    plot_sweep(p_vals, "SU power budget  P_max (dBm)", res1,
               "jain", "Jain's fairness index",
               "Fairness vs SU power budget",
               os.path.join(args.out, "fig1c_jain_vs_Pmax.png"))

    # ------------------------------------------------------------------
    # Sweep 2: I_th — all schemes (legacy CR constraint, baselines)
    # ------------------------------------------------------------------
    print("\n[FIG 2] Sweep I_th (dBm) ...")
    i_vals = [-95, -90, -85, -80, -75, -70, -65, -60]
    res2 = sweep(cfg, "I_th_dBm", i_vals)
    plot_sweep(i_vals, "CR interference threshold  I_th (dBm)", res2,
               "min_mos", "Min-user MOS",
               "Max-Min QoE vs CR interference threshold",
               os.path.join(args.out, "fig2_minmos_vs_Ith.png"))
    plot_sweep(i_vals, "CR interference threshold  I_th (dBm)", res2,
               "outage", "Outage probability",
               "SU outage vs CR interference threshold",
               os.path.join(args.out, "fig2b_outage_vs_Ith.png"))

    # ------------------------------------------------------------------
    # Sweep 3: R_pu_target — proposed scheme + PU guarantee
    # ------------------------------------------------------------------
    print("\n[FIG 3] Sweep R_pu_target (bps/Hz) ...")
    r_vals = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0]
    res3 = sweep(cfg, "R_pu_target", r_vals)
    plot_pu_guarantee(r_vals, "PU rate target  R_K* (bps/Hz)", res3,
                      "Min SU MOS vs PU rate target (proposed)",
                      os.path.join(args.out, "fig3_pu_guarantee.png"))
    plot_outage_per_layer(r_vals, "PU rate target  R_K* (bps/Hz)", res3,
                          "SVC layer outage vs PU rate target (proposed)",
                          os.path.join(args.out, "fig3b_outage_per_layer.png"))
    plot_sweep(r_vals, "PU rate target  R_K* (bps/Hz)", res3,
               "min_mos", "Min-user MOS",
               "Max-Min QoE vs PU rate target",
               os.path.join(args.out, "fig3c_minmos_vs_Rpustar.png"))

    # ------------------------------------------------------------------
    # Sweep 4: K — all schemes
    # ------------------------------------------------------------------
    print("\n[FIG 4] Sweep K (#SUs) ...")
    k_vals = [2, 3, 4, 5, 6]
    res4 = sweep(cfg, "K", k_vals)
    plot_sweep(k_vals, "Number of secondary users  K", res4,
               "min_mos", "Min-user MOS",
               "Max-Min QoE vs network size",
               os.path.join(args.out, "fig4_minmos_vs_K.png"))
    plot_sweep(k_vals, "Number of secondary users  K", res4,
               "avg_mos", "Average MOS",
               "Average QoE (MOS) vs network size",
               os.path.join(args.out, "fig4b_avgmos_vs_K.png"))

    # ------------------------------------------------------------------
    # Single-realization bar chart
    # ------------------------------------------------------------------
    print("\n[FIG 5] Single-realization per-user decoded layers ...")
    layers_dict, _, _ = single_shot_layers(cfg)
    plot_per_user_bar(layers_dict, cfg,
                      os.path.join(args.out, "fig5_layers_per_user.png"))

    # ------------------------------------------------------------------
    # Summary text
    # ------------------------------------------------------------------
    summary_path = os.path.join(args.out, "summary.txt")
    with open(summary_path, "w", encoding="utf-8") as fh:
        fh.write("CR-RSMA Uplink SVC — simulation summary (updated_setup v2)\n")
        fh.write("=" * 60 + "\n\n")
        fh.write(f"K={cfg.K} SUs | L={cfg.L} layers | n_MC={cfg.n_realizations}\n")
        fh.write(f"PSNR_svc={cfg.PSNR_svc}  MOS_svc={cfg.MOS_svc}\n")
        fh.write(f"P_max={cfg.P_max_dBm} dBm | P_PU={cfg.P_pu_dBm} dBm | "
                 f"R_PU*={cfg.R_pu_target} | I_th={cfg.I_th_dBm} dBm\n\n")

        for sweep_name, sweep_vals, res, label in [
            ("Sweep P_max (dBm)", p_vals, res1, "P_max(dBm)"),
            ("Sweep I_th (dBm)",  i_vals, res2, "I_th(dBm) "),
            ("Sweep R_K* (bps/Hz)", r_vals, res3, "R_K*      "),
            ("Sweep K",           k_vals, res4, "K         "),
        ]:
            fh.write(f"[{sweep_name}] min-MOS\n")
            fh.write(label + "  " + "  ".join(f"{s:>22}" for s in SCHEMES) + "\n")
            for i, v in enumerate(sweep_vals):
                fh.write(f"{str(v):>10}  "
                         + "  ".join(f"{res[s]['min_mos'][i]:>22.3f}" for s in SCHEMES)
                         + "\n")
            fh.write("\n")

    print(f"\n  -> saved {summary_path}")
    print("\nAll figures written to:", os.path.abspath(args.out))


if __name__ == "__main__":
    main()
