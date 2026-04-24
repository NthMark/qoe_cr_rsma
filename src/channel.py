"""Channel model: large-scale path loss + Rayleigh small-scale fading."""
from __future__ import annotations
import numpy as np
from .config import SimConfig, dbm_to_watt


def _path_loss_linear(distance: np.ndarray, cfg: SimConfig) -> np.ndarray:
    pl_dB = cfg.ref_loss_dB + 10.0 * cfg.path_loss_exp * np.log10(np.maximum(distance, 1.0))
    return 10.0 ** (-pl_dB / 10.0)


def _rayleigh_power(shape, rng: np.random.Generator) -> np.ndarray:
    return rng.exponential(scale=1.0, size=shape)


def sample_channels(cfg: SimConfig):
    """
    Sample Monte-Carlo channels.

    Returns:
        h_sb:  (n_real, K) — |h_k|^2, SU k → BS
        h_pu:  (n_real,)   — |h_K|^2, PU → BS  [NEW]
        g_sp:  (n_real, K) — |g_k|^2, SU k → PU  [kept for legacy baselines]
        N0:    noise power (linear, Watt)
    """
    rng = np.random.default_rng(cfg.seed)
    n = cfg.n_realizations

    # SU → BS and SU → PU channels
    d_sb = cfg.d_su_bs * (0.7 + 0.6 * rng.random((n, cfg.K)))
    d_sp = cfg.d_su_pu * (0.7 + 0.6 * rng.random((n, cfg.K)))
    # PU → BS channel
    d_pu = cfg.d_pu_bs * (0.7 + 0.6 * rng.random(n))

    pl_sb = _path_loss_linear(d_sb, cfg)
    pl_sp = _path_loss_linear(d_sp, cfg)
    pl_pu = _path_loss_linear(d_pu, cfg)

    fade_sb = _rayleigh_power((n, cfg.K), rng)
    fade_sp = _rayleigh_power((n, cfg.K), rng)
    fade_pu = _rayleigh_power(n, rng)

    h_sb = pl_sb * fade_sb
    g_sp = pl_sp * fade_sp
    h_pu = pl_pu * fade_pu

    N0 = dbm_to_watt(cfg.N0_dBm)
    return h_sb, h_pu, g_sp, N0


def normalized_gains(h_sb: np.ndarray, N0: float) -> np.ndarray:
    """gamma_k = |h_k|^2 / N0 — per-unit-power SNR for SUs."""
    return h_sb / N0


def normalized_gain_pu(h_pu: np.ndarray, N0: float) -> np.ndarray:
    """gamma_K = |h_K|^2 / N0 — per-unit-power SNR for PU."""
    return h_pu / N0
