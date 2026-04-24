"""Scalable Video Coding (SVC) layer model and QoE mapping."""
from __future__ import annotations
import numpy as np
from .config import SimConfig


def rate_to_layers(rate: float, cfg: SimConfig) -> int:
    """Map achieved rate (bps/Hz) to #successfully decoded SVC layers.

    SVC decoding is sequential: layer L requires all lower layers.
    Returns an integer in [0, cfg.L].
    """
    count = 0
    for threshold in cfg.R_svc:
        if rate + 1e-9 >= threshold:
            count += 1
        else:
            break
    return count


def layers_to_psnr(layers: int, cfg: SimConfig) -> float:
    return cfg.PSNR_svc[int(layers)]


def layers_to_mos(layers: int, cfg: SimConfig) -> float:
    return cfg.MOS_svc[int(layers)]


def rates_to_layers_vec(rates: np.ndarray, cfg: SimConfig) -> np.ndarray:
    """Vectorized rate -> number of layers."""
    thresholds = np.array(cfg.R_svc)                    # (L,)
    # broadcast: (K,1) >= (L,) -> (K,L)
    ge = rates[:, None] + 1e-9 >= thresholds[None, :]
    # require all prior layers -> cumulative AND
    cum = np.cumprod(ge.astype(int), axis=1)
    return cum.sum(axis=1)
