"""
channel_generate.py
Generate Rayleigh fading channel realizations for uplink CR-RSMA.

Returns
-------
H_SU : ndarray, shape (N_t, K_su, N_channel), complex
    SU channel matrix per realization.
h_PU : ndarray, shape (N_t, 1, N_channel), complex
    PU channel vector per realization.
"""
import numpy as np


def channel_generate(
    N_t: int,
    K_su: int,
    N_channel: int,
    sigma_SU: list,
    sigma_PU: float,
    rng: np.random.Generator = None,
) -> tuple:
    if rng is None:
        rng = np.random.default_rng()

    sigma_SU = np.asarray(sigma_SU)  # shape (K_su,)

    H_SU = np.zeros((N_t, K_su, N_channel), dtype=complex)
    for k in range(K_su):
        H_SU[:, k, :] = np.sqrt(sigma_SU[k] / 2) * (
            rng.standard_normal((N_t, N_channel))
            + 1j * rng.standard_normal((N_t, N_channel))
        )

    h_PU = np.sqrt(sigma_PU / 2) * (
        rng.standard_normal((N_t, 1, N_channel))
        + 1j * rng.standard_normal((N_t, 1, N_channel))
    )

    return H_SU, h_PU
