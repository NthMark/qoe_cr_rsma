"""Monte-Carlo simulation sweeping design parameters."""
from __future__ import annotations
from dataclasses import replace
import numpy as np

from .config import SimConfig, dbm_to_watt
from .channel import sample_channels, normalized_gains, normalized_gain_pu
from . import solvers, metrics

# Proposed (v2) + three legacy baselines
SCHEMES = ["CR-RSMA v2 (proposed)", "CR-NOMA", "CR-OMA", "Equal-Power RSMA"]


def _run_one_realization(gamma_su, gamma_pu, g_su, P_max, I_th, P_pu, R_K_star):
    """Run all four schemes for a single channel realization.

    gamma_su  : (K,)  SU SNRs (|h_k|^2/N0)
    gamma_pu  : float PU SNR  (|h_K|^2/N0)
    g_su      : (K,)  SU→PU interference gains (|g_k|^2)  [for legacy baselines]
    """
    out = {}
    pu_rates = {}

    # ---- Proposed CR-RSMA v2 ------------------------------------------------
    _, su_r, _, R_pu = solvers.solve_crrsma_v2(gamma_su, gamma_pu, P_max, P_pu, R_K_star)
    out["CR-RSMA v2 (proposed)"] = su_r
    pu_rates["CR-RSMA v2 (proposed)"] = R_pu

    # ---- Legacy baselines (use I_th constraint) ------------------------------
    _, r_noma, _, _ = solvers.solve_noma_maxmin(gamma_su, g_su, P_max, I_th)
    out["CR-NOMA"] = r_noma
    pu_rates["CR-NOMA"] = float("nan")

    _, r_oma, _ = solvers.solve_oma_maxmin(gamma_su, g_su, P_max, I_th)
    out["CR-OMA"] = r_oma
    pu_rates["CR-OMA"] = float("nan")

    _, r_eq, _ = solvers.solve_equal_power_rsma(gamma_su, g_su, P_max, I_th)
    out["Equal-Power RSMA"] = r_eq
    pu_rates["Equal-Power RSMA"] = float("nan")

    return out, pu_rates


def sweep(cfg: SimConfig, sweep_key: str, sweep_values):
    """Monte-Carlo sweep over one configuration parameter.

    sweep_key: 'P_max_dBm' | 'I_th_dBm' | 'R_pu_target' | 'K'

    Returns dict: scheme → {metric → list over sweep_values}.
    Extra keys per realization: 'pu_rate', 'pu_guarantee'.
    """
    results = {s: {"min_psnr": [], "min_mos": [], "jain": [], "outage": [],
                   "avg_psnr": [], "avg_mos": [], "outage_l1": [], "outage_l2": []}
               for s in SCHEMES}
    results["_pu_rate"] = []         # mean PU rate (proposed) per sweep value
    results["_pu_guarantee"] = []    # fraction R_pu ≥ R_K_star

    for v in sweep_values:
        cfg_v = replace(cfg, **{sweep_key: v})
        h_sb, h_pu, g_sp, N0 = sample_channels(cfg_v)
        gamma_su = normalized_gains(h_sb, N0)         # (n, K)
        gamma_pu_mc = normalized_gain_pu(h_pu, N0)   # (n,)
        P_max = dbm_to_watt(cfg_v.P_max_dBm)
        I_th = dbm_to_watt(cfg_v.I_th_dBm)
        P_pu = dbm_to_watt(cfg_v.P_pu_dBm)
        R_K_star = cfg_v.R_pu_target

        acc = {s: {"min_psnr": [], "min_mos": [], "jain": [],
                   "layers": [], "avg_psnr": [], "avg_mos": []} for s in SCHEMES}
        acc_pu_rates = []

        for i in range(cfg_v.n_realizations):
            rates_dict, pu_dict = _run_one_realization(
                gamma_su[i], float(gamma_pu_mc[i]), g_sp[i],
                P_max, I_th, P_pu, R_K_star)
            acc_pu_rates.append(pu_dict["CR-RSMA v2 (proposed)"])

            for s, rates in rates_dict.items():
                psnr = metrics.per_user_psnr(rates, cfg_v)
                mos = metrics.per_user_mos(rates, cfg_v)
                layers = metrics.per_user_layers(rates, cfg_v)
                acc[s]["min_psnr"].append(psnr.min())
                acc[s]["min_mos"].append(mos.min())
                acc[s]["avg_psnr"].append(psnr.mean())
                acc[s]["avg_mos"].append(mos.mean())
                acc[s]["jain"].append(metrics.jains_fairness_index(psnr))
                acc[s]["layers"].append(layers)

        for s in SCHEMES:
            results[s]["min_psnr"].append(float(np.mean(acc[s]["min_psnr"])))
            results[s]["min_mos"].append(float(np.mean(acc[s]["min_mos"])))
            results[s]["avg_psnr"].append(float(np.mean(acc[s]["avg_psnr"])))
            results[s]["avg_mos"].append(float(np.mean(acc[s]["avg_mos"])))
            results[s]["jain"].append(float(np.mean(acc[s]["jain"])))
            layer_arr = np.array(acc[s]["layers"])          # (n, K)
            results[s]["outage"].append(float(np.mean(layer_arr == 0)))
            results[s]["outage_l1"].append(metrics.outage_per_layer(layer_arr, 1))
            results[s]["outage_l2"].append(metrics.outage_per_layer(layer_arr, 2))

        pu_arr = np.array(acc_pu_rates)
        results["_pu_rate"].append(float(np.mean(pu_arr)))
        results["_pu_guarantee"].append(
            metrics.pu_rate_guarantee(pu_arr, R_K_star))

        print(f"  {sweep_key}={v}: "
              + " | ".join(f"{s.split()[0]}:{results[s]['min_mos'][-1]:.2f}MOS"
                           for s in SCHEMES)
              + f" | PU_guarantee={results['_pu_guarantee'][-1]:.2f}")

    return results


def single_shot_layers(cfg: SimConfig):
    """One realization: per-user decoded layers per scheme (for bar chart)."""
    cfg1 = replace(cfg, n_realizations=1)
    h_sb, h_pu, g_sp, N0 = sample_channels(cfg1)
    gamma_su = normalized_gains(h_sb, N0)[0]
    gamma_pu = float(normalized_gain_pu(h_pu, N0)[0])
    g = g_sp[0]
    P_max = dbm_to_watt(cfg.P_max_dBm)
    I_th = dbm_to_watt(cfg.I_th_dBm)
    P_pu = dbm_to_watt(cfg.P_pu_dBm)
    rates_dict, _ = _run_one_realization(
        gamma_su, gamma_pu, g, P_max, I_th, P_pu, cfg.R_pu_target)
    layers_dict = {s: metrics.per_user_layers(r, cfg) for s, r in rates_dict.items()}
    return layers_dict, gamma_su, g
