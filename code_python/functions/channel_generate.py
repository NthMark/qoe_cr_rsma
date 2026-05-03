"""channel_generate.py
Generate Rayleigh fading channel realizations for uplink CR-RSMA.

This function generates complex Gaussian small-scale fading and optionally
applies a local distance-based path-loss multiplier to the channels. The
default behaviour (when `use_path_loss=False`) matches the original simple
interface used elsewhere in the repository.
"""
import numpy as np


def channel_generate(
    N_t: int,
    K_su: int,
    N_channel: int,
    sigma_SU: list,
    sigma_PU: float,
    rng: np.random.Generator = None,
    *,
    use_path_loss: bool = False,
    d_su_bs=None,
    d_pu_bs=None,
    ref_loss_dB: float = 30.0,
    path_loss_exp: float = 3.5,
    debug: bool = True,
) -> tuple:
    """Generate complex channel matrices H_SU and h_PU.

    By default this produces the same outputs as the original implementation:

        H_SU[:, k, n] = sqrt(sigma_SU[k]/2) * (N_real + j N_imag)

    If `use_path_loss=True` the function expects `d_su_bs` and `d_pu_bs` and
    computes a linear path-loss factor `pl` from the reference formula

        pl_dB = ref_loss_dB + 10*path_loss_exp*log10(d)
        pl = 10^(-pl_dB/10)

    and multiplies the generated complex channels by sqrt(pl) (per-realization,
    per-user).
    """

    if rng is None:
        rng = np.random.default_rng()

    sigma_SU = np.asarray(sigma_SU, dtype=float)

    # Small-scale fading (complex Gaussian)
    H_SU = np.zeros((N_t, K_su, N_channel), dtype=complex)
    for k in range(K_su):
        H_SU[:, k, :] = np.sqrt(sigma_SU[k] / 2) * (
            rng.standard_normal((N_t, N_channel))
            + 1j * rng.standard_normal((N_t, N_channel))
        )
    #Check standard_normal output
    print("Standard normal output (real part):", rng.standard_normal((N_t, N_channel)))
    print("Standard normal output (imag part):", rng.standard_normal((N_t, N_channel)))

    h_PU = np.sqrt(sigma_PU / 2) * (
        rng.standard_normal((N_t, 1, N_channel))
        + 1j * rng.standard_normal((N_t, 1, N_channel))
    )

    if not use_path_loss:
        if debug:
            print("[channel_generate] use_path_loss=False")
            print(f"[channel_generate] H_SU shape: {H_SU.shape}")
            if N_channel > 0:
                print("[channel_generate] H_SU[:,:,0] =\n", H_SU[:, :, 0])
            else:
                print("[channel_generate] H_SU =\n", H_SU)
            print(f"[channel_generate] h_PU shape: {h_PU.shape}")
            if N_channel > 0:
                print("[channel_generate] h_PU[:,:,0] =\n", h_PU[:, :, 0])
            else:
                print("[channel_generate] h_PU =\n", h_PU)
        return H_SU, h_PU

    # --- Local path-loss logic (self-contained) ---
    def _prepare_dist(d, target_shape):
        arr = np.asarray(d)
        if arr.ndim == 0:
            return np.full(target_shape, float(arr))
        if arr.ndim == 1:
            if arr.shape[0] == target_shape[1]:
                # per-user distances -> tile across realizations
                return np.tile(arr.reshape(1, -1), (target_shape[0], 1))
            if arr.shape[0] == target_shape[0]:
                # per-realization distances -> tile across users
                return np.tile(arr.reshape(-1, 1), (1, target_shape[1]))
        if arr.shape == tuple(target_shape):
            return arr
        raise ValueError(f"Unsupported distance shape {arr.shape} for target {target_shape}")

    if d_su_bs is None or d_pu_bs is None:
        raise ValueError("use_path_loss=True requires d_su_bs and d_pu_bs to be provided")

    d_sb = _prepare_dist(d_su_bs, (N_channel, K_su))
    d_pu = _prepare_dist(d_pu_bs, (N_channel, 1)).ravel()

    pl_sb_dB = ref_loss_dB + 10.0 * path_loss_exp * np.log10(np.maximum(d_sb, 1.0))
    pl_sb = 10.0 ** (-pl_sb_dB / 10.0)

    pl_pu_dB = ref_loss_dB + 10.0 * path_loss_exp * np.log10(np.maximum(d_pu, 1.0))
    pl_pu = 10.0 ** (-pl_pu_dB / 10.0)

    # Apply multiplicative path-loss (sqrt of linear power factor)
    for k in range(K_su):
        scale = np.sqrt(pl_sb[:, k])  # shape (N_channel,)
        H_SU[:, k, :] *= scale[np.newaxis, :]

    h_PU *= np.sqrt(pl_pu)[np.newaxis, np.newaxis, :]

    if debug:
        print("[channel_generate] use_path_loss=True")
        print(f"[channel_generate] H_SU shape: {H_SU.shape}")
        if N_channel > 0:
            print("[channel_generate] H_SU[:,:,0] =\n", H_SU[:, :, 0])
        else:
            print("[channel_generate] H_SU =\n", H_SU)
        print(f"[channel_generate] h_PU shape: {h_PU.shape}")
        if N_channel > 0:
            print("[channel_generate] h_PU[:,:,0] =\n", h_PU[:, :, 0])
        else:
            print("[channel_generate] h_PU =\n", h_PU)

    return H_SU, h_PU
