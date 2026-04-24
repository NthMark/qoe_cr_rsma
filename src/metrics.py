"""Performance metrics for simulation."""
from __future__ import annotations
import numpy as np
from .config import SimConfig
from .svc import rates_to_layers_vec, layers_to_psnr, layers_to_mos


def per_user_layers(rates: np.ndarray, cfg: SimConfig) -> np.ndarray:
    return rates_to_layers_vec(rates, cfg)


def per_user_psnr(rates: np.ndarray, cfg: SimConfig) -> np.ndarray:
    layers = per_user_layers(rates, cfg)
    return np.array([layers_to_psnr(int(l), cfg) for l in layers])


def per_user_mos(rates: np.ndarray, cfg: SimConfig) -> np.ndarray:
    layers = per_user_layers(rates, cfg)
    return np.array([layers_to_mos(int(l), cfg) for l in layers])


def min_qoe_psnr(rates: np.ndarray, cfg: SimConfig) -> float:
    return float(per_user_psnr(rates, cfg).min())


def min_qoe_mos(rates: np.ndarray, cfg: SimConfig) -> float:
    return float(per_user_mos(rates, cfg).min())


def jains_fairness_index(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    if np.all(x == 0):
        return 1.0
    num = x.sum() ** 2
    den = len(x) * np.sum(x ** 2)
    return float(num / den)


def outage_probability(layers_mc: np.ndarray) -> float:
    """Fraction of (realization, user) pairs with 0 decoded layers."""
    return float(np.mean(layers_mc == 0))


def outage_per_layer(layers_mc: np.ndarray, threshold_layer: int) -> float:
    """Pr(decoded layers < threshold_layer) across all (realization, user) pairs."""
    return float(np.mean(layers_mc < threshold_layer))


def pu_rate_guarantee(R_pu_list: np.ndarray, R_K_star: float) -> float:
    """Fraction of realizations where PU achieves its target rate."""
    R_pu_list = np.asarray(R_pu_list, dtype=float)
    return float(np.mean(R_pu_list >= R_K_star - 1e-6))
