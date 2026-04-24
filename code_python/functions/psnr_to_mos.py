"""psnr_to_mos.py  —  PSNR → MOS mapping (Zinner et al. 2010)."""
import numpy as np
from config import QoEParams


def psnr_to_mos(psnr: np.ndarray, qoe: QoEParams) -> np.ndarray:
    """
    Piece-wise mapping:
      PSNR > 45    -> MOS 5
      33..44.9     -> MOS 4
      27.4..32.9   -> MOS 3
      18.7..27.3   -> MOS 2
      0..18.6      -> MOS 1
      <= 0         -> MOS 0  (no base layer)
    """
    psnr = np.asarray(psnr, dtype=float)
    mos = np.zeros_like(psnr)
    thresholds = np.asarray(qoe.psnr_thresholds)
    values = np.asarray(qoe.mos_values)

    for i in np.ndindex(psnr.shape):
        p = psnr[i]
        if p <= 0:
            mos[i] = 0
        else:
            idx = np.searchsorted(thresholds, p, side='left')
            idx = min(idx, len(values) - 1)
            mos[i] = values[idx]
    return mos
