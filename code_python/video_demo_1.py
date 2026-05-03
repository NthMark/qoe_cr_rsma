"""
video_demo_1.py
End-to-end demo: real video transmission over Uplink CR-RSMA.

Scenario 7 — Near-far disparity
  SU-1: σ_SU = 1.0  (strong channel, close to BS)
  SU-2: σ_SU = 0.1  (weak channel, far from BS)
  N_MC independent Rayleigh realisations → box-plot of per-user PSNR
  and layer distribution (EL / BL / lost).

Scenario 8 — SU proximity sweep  (PU-RX ≡ BS)
  Both SUs share the same σ; sweep σ ∈ {0.1, 0.3, 0.5, 1.0, 2.0, 5.0}.
  Fixed CR budget τ injected via tau_override (decouples the τ-vs-channel
  confound).  Mean per-user PSNR vs σ shows the BL → EL transition.

Usage:
  python3 video_demo_1.py
  python3 video_demo_1.py --snr 15 --n_mc 30 --tau 1.5
"""

import os
import sys
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))

from config import Config
from functions import (
    channel_generate,
    qoe_mmf_sca,
    prepare_video_jsvm as prepare_video,
    decode_received_jsvm as decode_received,
    psnr_to_mos_video,
)
from functions.video_svc import compute_frame_psnr

# ---------------------------------------------------------------------------
parser = argparse.ArgumentParser()
parser.add_argument("--snr",   type=float, default=20.0,
                    help="SU SNR in dB (default 20)")
parser.add_argument("--n_mc",  type=int,   default=20,
                    help="Monte Carlo runs per operating point (default 20)")
parser.add_argument("--tau",   type=float, default=1.0,
                    help="Fixed CR budget τ for Scenario 8 (default 1.0)")
args = parser.parse_args()

VIDEO_DIR  = "results/video"
EVAL_FRAME = 25          # representative frame index for per-run PSNR
K          = 2

os.makedirs(VIDEO_DIR, exist_ok=True)

SOURCE_VIDEOS = [
    os.path.join(VIDEO_DIR, "blackbox_0.mp4"),
    os.path.join(VIDEO_DIR, "blackbox_1.mp4"),
]

cfg  = Config()
cfg.K_su = K
Pt   = 10.0 ** (args.snr / 10.0)
P_SU = np.full(K, Pt / K)
P_PU = cfg.Pt_PU

print("=" * 65)
print("  Uplink CR-RSMA Video Demo — Scenarios 7 & 8")
print(f"  K={K} SUs | SNR={args.snr} dB | N_MC={args.n_mc} | τ_sc8={args.tau}")
print("=" * 65)

# ---- Step 1: JSVM encode (once, shared by both scenarios) ----------------
print("\n[1] JSVM encoding BL / EL layers...")
user_vp = []
for k, src in enumerate(SOURCE_VIDEOS):
    out_dir = os.path.join(VIDEO_DIR, f"user_{k}")
    print(f"    SU-{k+1}: {src}")
    vp = prepare_video(source_path=src, output_dir=out_dir,
                       n_frames=50, qp_bl=40, qp_el=22)
    user_vp.append(vp)
    print(f"      R_BL_th = {vp['R_BL_th']:.3f} bps/Hz  "
          f"({vp['bl_kbps']:.0f} kbps)  |  "
          f"R_EL_th = {vp['R_EL_th']:.3f} bps/Hz  "
          f"({vp['el_kbps']:.0f} kbps)")

# ---- helper: one MC realisation ------------------------------------------
def _run_once(sigma_su, rng, tau_override=None):
    """Generate one channel, run SCA, return (psnrs, layers, R_total, R_PU)."""
    H_all, h_all = channel_generate(
        cfg.N_t, K, 1, sigma_su, cfg.sigma_PU, rng,
        use_path_loss=False,
    )
    H = H_all[:, :, 0]
    h = h_all[:, :, 0].ravel()

    kw = {} if tau_override is None else {"tau_override": tau_override}
    _, _, _, R1, R2, R_PU = qoe_mmf_sca(
        H, h, P_SU, P_PU, cfg.R_PU_req, cfg.RD, cfg.QoE,
        user_vp, index=EVAL_FRAME, N_alpha=cfg.N_alpha, **kw
    )
    R_total = R1 + R2

    psnrs, layers = [], []
    for k_u, vp in enumerate(user_vp):
        recv_path, layer = decode_received(R_total[k_u], vp)
        psnr = compute_frame_psnr(vp["original"], recv_path, EVAL_FRAME)
        psnrs.append(float(psnr))
        layers.append(layer)

    return psnrs, layers, R_total.tolist(), float(R_PU)


# ==========================================================================
# Scenario 7 — Near-far disparity
# ==========================================================================
print("\n[Sc7] Near-far disparity  (σ_SU1=1.0, σ_SU2=0.1)")
SIGMA_SC7 = np.array([1.0, 0.1])
rng7 = np.random.default_rng(cfg.seed)

sc7_psnr   = [[] for _ in range(K)]
sc7_layers = [[] for _ in range(K)]
sc7_rates  = [[] for _ in range(K)]

for n in range(args.n_mc):
    psnrs, layers, rates, _ = _run_once(SIGMA_SC7, rng7)
    for k_u in range(K):
        sc7_psnr[k_u].append(psnrs[k_u])
        sc7_layers[k_u].append(layers[k_u])
        sc7_rates[k_u].append(rates[k_u])
    if (n + 1) % 5 == 0:
        print(f"    [{n+1:3d}/{args.n_mc}]  "
              f"SU-1 last layer={layers[0]}  SU-2 last layer={layers[1]}")

# ==========================================================================
# Scenario 8 — σ sweep with fixed τ
# ==========================================================================
print(f"\n[Sc8] SU proximity sweep  (fixed τ={args.tau})")
SIGMA_GRID = [0.1, 0.3, 0.5, 1.0, 2.0, 5.0]
rng8 = np.random.default_rng(cfg.seed + 100)

sc8_mean_psnr = [[] for _ in range(K)]
sc8_std_psnr  = [[] for _ in range(K)]
sc8_el_frac   = [[] for _ in range(K)]   # fraction of runs where EL received

for sig in SIGMA_GRID:
    sigma_su = np.full(K, sig)
    run_psnr = [[] for _ in range(K)]
    run_el   = [[] for _ in range(K)]

    for n in range(args.n_mc):
        psnrs, layers, _, _ = _run_once(sigma_su, rng8, tau_override=args.tau)
        for k_u in range(K):
            run_psnr[k_u].append(psnrs[k_u])
            run_el[k_u].append(1 if layers[k_u] == "el" else 0)

    for k_u in range(K):
        sc8_mean_psnr[k_u].append(float(np.mean(run_psnr[k_u])))
        sc8_std_psnr[k_u].append(float(np.std(run_psnr[k_u])))
        sc8_el_frac[k_u].append(float(np.mean(run_el[k_u])))

    print(f"    σ={sig:.1f}  mean PSNR: "
          + "  ".join(f"SU-{k_u+1}={sc8_mean_psnr[k_u][-1]:.1f} dB"
                      for k_u in range(K)))

# ==========================================================================
# Figures
# ==========================================================================
print("\n[Figures] Saving...")
COLORS = ["tab:blue", "tab:orange"]
LABELS = [f"SU-{k+1}" for k in range(K)]

# -- Fig Sc7: box-plot (left) + layer bar chart (right) --------------------
fig7, (ax_box, ax_bar) = plt.subplots(1, 2, figsize=(12, 5))

# Reference PSNR lines derived from actual JSVM encode
bl_psnr_ref = np.mean([vp.get("bl_kbps", 0) for vp in user_vp])   # label only
ax_box.boxplot([sc7_psnr[k] for k in range(K)],
               labels=LABELS, patch_artist=True,
               boxprops=dict(facecolor="lightblue"))
for k_u in range(K):
    ax_box.scatter(np.full(args.n_mc, k_u + 1) + np.random.uniform(-0.1, 0.1, args.n_mc),
                   sc7_psnr[k_u], alpha=0.4, s=18, color=COLORS[k_u], zorder=3)
ax_box.set_ylabel("PSNR (dB)", fontsize=11)
ax_box.set_title("Per-user PSNR distribution", fontsize=11)
ax_box.axhline(44.9, color="green",  ls="--", lw=1, label="MOS 5 (44.9 dB)")
ax_box.axhline(32.9, color="orange", ls="--", lw=1, label="MOS 4 (32.9 dB)")
ax_box.axhline(27.3, color="red",    ls="--", lw=1, label="MOS 3 (27.3 dB)")
ax_box.set_ylim(-2, 55)
ax_box.legend(fontsize=8)
ax_box.grid(axis="y", alpha=0.4)

# Layer distribution bar chart
LAYER_VALS = ["el", "bl", "none"]
LAYER_COLORS = {"el": "tab:green", "bl": "tab:blue", "none": "tab:red"}
x = np.arange(K)
width = 0.5
bottoms = np.zeros(K)
for lv in LAYER_VALS:
    fracs = [sc7_layers[k_u].count(lv) / args.n_mc for k_u in range(K)]
    ax_bar.bar(x, fracs, width, bottom=bottoms,
               color=LAYER_COLORS[lv], label=lv.upper() if lv != "none" else "Lost")
    bottoms += np.array(fracs)
ax_bar.set_xticks(x)
ax_bar.set_xticklabels(LABELS)
ax_bar.set_ylabel("Fraction of MC runs", fontsize=11)
ax_bar.set_title("Layer distribution per user", fontsize=11)
ax_bar.set_ylim(0, 1.05)
ax_bar.legend(fontsize=9)
ax_bar.grid(axis="y", alpha=0.4)

fig7.suptitle(
    f"Sc7 — Near-far disparity  (σ_SU=[1.0, 0.1], SNR={args.snr} dB, N_MC={args.n_mc})",
    fontsize=12
)
fig7.tight_layout()
path7 = os.path.join(VIDEO_DIR, "Fig_sc7_nearfar.png")
fig7.savefig(path7, dpi=150)
print(f"  Saved: {path7}")

# -- Fig Sc8: mean PSNR ± std vs σ  +  EL fraction on twin axis -----------
fig8, ax_psnr = plt.subplots(figsize=(9, 5))
ax_el = ax_psnr.twinx()

for k_u in range(K):
    mu  = np.array(sc8_mean_psnr[k_u])
    std = np.array(sc8_std_psnr[k_u])
    ax_psnr.plot(SIGMA_GRID, mu, marker="o", color=COLORS[k_u],
                 lw=1.8, label=LABELS[k_u])
    ax_psnr.fill_between(SIGMA_GRID, mu - std, mu + std,
                         alpha=0.15, color=COLORS[k_u])
    ax_el.plot(SIGMA_GRID, sc8_el_frac[k_u], marker="s", ls="--",
               color=COLORS[k_u], lw=1.2, alpha=0.7,
               label=f"{LABELS[k_u]} EL frac")

ax_psnr.axhline(44.9, color="green",  ls=":", lw=1, label="MOS 5 (44.9 dB)")
ax_psnr.axhline(32.9, color="orange", ls=":", lw=1, label="MOS 4 (32.9 dB)")
ax_psnr.axhline(27.3, color="red",    ls=":", lw=1, label="MOS 3 (27.3 dB)")
ax_psnr.set_xlabel("Channel variance σ_SU (proxy for SU-BS proximity)", fontsize=11)
ax_psnr.set_ylabel("Mean PSNR (dB)", fontsize=11)
ax_psnr.set_ylim(-2, 55)
ax_psnr.set_xscale("log")
ax_el.set_ylabel("Fraction receiving EL", fontsize=11)
ax_el.set_ylim(-0.05, 1.1)

lines1, labs1 = ax_psnr.get_legend_handles_labels()
lines2, labs2 = ax_el.get_legend_handles_labels()
ax_psnr.legend(lines1 + lines2, labs1 + labs2, fontsize=8, loc="lower right")
ax_psnr.grid(alpha=0.3)
fig8.suptitle(
    f"Sc8 — SU proximity sweep  (fixed τ={args.tau}, SNR={args.snr} dB, N_MC={args.n_mc})",
    fontsize=12
)
fig8.tight_layout()
path8 = os.path.join(VIDEO_DIR, "Fig_sc8_proximity.png")
fig8.savefig(path8, dpi=150)
print(f"  Saved: {path8}")

# ==========================================================================
# Summary
# ==========================================================================
print("\n" + "=" * 65)
print("  SUMMARY")
print("=" * 65)
print("\n  Scenario 7 — Near-far disparity")
for k_u in range(K):
    psnrs = sc7_psnr[k_u]
    layers = sc7_layers[k_u]
    el_pct = layers.count("el") / len(layers) * 100
    bl_pct = layers.count("bl") / len(layers) * 100
    lost_pct = layers.count("none") / len(layers) * 100
    avg_psnr = float(np.mean(psnrs))
    print(f"    SU-{k_u+1} (σ={SIGMA_SC7[k_u]:.1f}):  "
          f"avg PSNR={avg_psnr:.1f} dB  MOS={psnr_to_mos_video(avg_psnr)}  "
          f"|  EL={el_pct:.0f}%  BL={bl_pct:.0f}%  Lost={lost_pct:.0f}%")

print(f"\n  Scenario 8 — Proximity sweep  (τ={args.tau})")
print(f"    {'σ':>6}  " + "  ".join(f"{'SU-'+str(k+1)+' PSNR':>12}" for k in range(K)))
for i_s, sig in enumerate(SIGMA_GRID):
    row = f"    {sig:>6.1f}  "
    row += "  ".join(
        f"{sc8_mean_psnr[k_u][i_s]:>8.1f} dB  "
        f"(EL={sc8_el_frac[k_u][i_s]*100:>4.0f}%)"
        for k_u in range(K)
    )
    print(row)

print(f"\nDone. Results saved in {VIDEO_DIR}/")
