"""
video_demo.py
End-to-end demo: real video transmission over Uplink CR-RSMA.

Each user transmits their own source video uplink to the BS.
  SU-1 -> blackbox_0.mp4
  SU-2 -> blackbox_1.mp4

Pipeline per user:
  1. Encode source into BL (CRF=40) and EL (CRF=20) with ffmpeg
  2. CR-RSMA max-min fair resource allocation optimises alpha for all users
  3. Achievable rate determines which layer the BS recovers for each user
  4. Real PSNR is computed on Y-channel of actual decoded vs original frames
  5. Figures: per-frame PSNR timeline + side-by-side frame quality comparison

Usage:
  python3 video_demo.py                    # uses blackbox_0.mp4 / blackbox_1.mp4
  python3 video_demo.py --snr 15           # different SNR point
"""

import os
import sys
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import cv2

sys.path.insert(0, os.path.dirname(__file__))

from config import Config
from functions import (
    channel_generate,
    qoe_mmf_low_complexity,
    prepare_video,
    decode_received,
    compute_video_psnr,
    psnr_to_mos_video,
)

# ---- Argument parsing ----
parser = argparse.ArgumentParser()
parser.add_argument("--snr", type=float, default=20.0, help="SNR in dB (default 20)")
args = parser.parse_args()

VIDEO_DIR = "results/video"
os.makedirs(VIDEO_DIR, exist_ok=True)

# Source videos for each user (must exist in VIDEO_DIR)
SOURCE_VIDEOS = [
    os.path.join(VIDEO_DIR, "blackbox_0.mp4"),
    os.path.join(VIDEO_DIR, "blackbox_1.mp4"),
]

# ---- System parameters ----
cfg = Config()
cfg.K_su = len(SOURCE_VIDEOS)   # K_su = 2
snrdB = args.snr
Pt    = 10.0 ** (snrdB / 10.0)
P_SU  = np.full(cfg.K_su, Pt / cfg.K_su)

print("=" * 65)
print("  Uplink CR-RSMA Video Transmission Demo")
print(f"  K_su={cfg.K_su} users | N_t={cfg.N_t} BS antennas | SNR={snrdB} dB")
print("=" * 65)

# ---- Step 1: Encode each user's video into BL and EL ----
print("\n[1] Encoding each user's video into BL and EL layers...")
user_video_paths = []
for k, src in enumerate(SOURCE_VIDEOS):
    out_dir = os.path.join(VIDEO_DIR, f"user_{k}")
    print(f"    SU-{k+1}: {src}")
    vp = prepare_video(source_path=src, output_dir=out_dir, n_frames=90)
    user_video_paths.append(vp)

# ---- Step 2: Generate uplink channel realisations ----
print("\n[2] Generating uplink channels (users -> BS)...")
rng = np.random.default_rng(cfg.seed)
H_SU_all, h_PU_all = channel_generate(
    cfg.N_t, cfg.K_su, 1, cfg.sigma_SU[:cfg.K_su], cfg.sigma_PU, rng,
    use_path_loss=cfg.use_path_loss,
    d_su_bs=cfg.d_su_bs,
    d_pu_bs=cfg.d_pu_bs,
    ref_loss_dB=cfg.ref_loss_dB,
    path_loss_exp=cfg.path_loss_exp,
)
H_SU = H_SU_all[:, :, 0]   # N_t x K_su
h_PU = h_PU_all[:, :, 0].ravel()

gains = [f"{np.linalg.norm(H_SU[:, k]):.3f}" for k in range(cfg.K_su)]
print(f"    H_SU shape: {H_SU.shape}   |   Channel gains: {gains}")

# ---- Step 3: CR-RSMA Max-Min Fair resource allocation ----
print("\n[3] Running CR-RSMA Max-Min Fair QoE optimisation...")
alpha_opt, qoe_vals, mmf_qoe, R_SU1, R_SU2, R_PU = qoe_mmf_low_complexity(
    H_SU, h_PU, P_SU, cfg.Pt_PU, cfg.R_PU_req, cfg.RD, cfg.QoE, cfg.N_alpha
)
R_total = R_SU1 + R_SU2

print(f"\n    Optimal power split (alpha):")
for k in range(cfg.K_su):
    print(f"      SU-{k+1}: alpha={alpha_opt[k]:.3f}  "
          f"({alpha_opt[k]*100:.0f}% to stream-1/BL, "
          f"{(1-alpha_opt[k])*100:.0f}% to stream-2/EL)")

print(f"\n    Achievable rates decoded at BS:")
for k in range(cfg.K_su):
    print(f"      SU-{k+1}: R_s1={R_SU1[k]:.3f}  R_s2={R_SU2[k]:.3f}  "
          f"R_total={R_total[k]:.3f} bps/Hz")
print(f"      PU  : R_PU={R_PU:.3f} bps/Hz  (required >= {cfg.R_PU_req})")

# ---- Step 4: Recover video at BS per user ----
print("\n[4] Recovering video at BS (layer selection + real PSNR)...")
from functions.video_svc import R_BL_THRESHOLD, R_EL_THRESHOLD
print(f"    Thresholds: BL >= {R_BL_THRESHOLD} bps/Hz | EL >= {R_EL_THRESHOLD} bps/Hz\n")

LAYER_LABEL = {"el": "EL — high quality", "bl": "BL — low quality", "none": "LOST (below threshold)"}

user_results = []
for k in range(cfg.K_su):
    vp = user_video_paths[k]
    recv_path, layer = decode_received(R_total[k], vp)
    avg_psnr, _, psnr_frames = compute_video_psnr(vp["original"], recv_path)
    mos = psnr_to_mos_video(avg_psnr)

    user_results.append({
        "user":        k + 1,
        "src":         SOURCE_VIDEOS[k],
        "video_paths": vp,
        "rate":        R_total[k],
        "alpha":       alpha_opt[k],
        "layer":       layer,
        "recv_path":   recv_path,
        "avg_psnr":    avg_psnr,
        "psnr_frames": psnr_frames,
        "mos":         mos,
    })
    print(f"    SU-{k+1}  rate={R_total[k]:.3f} bps/Hz  ->  {LAYER_LABEL[layer]}")
    print(f"           PSNR={avg_psnr:.1f} dB   MOS={mos}")

# ---- Step 5: Figure A — Per-frame PSNR timeline ----
print("\n[5] Saving figures...")
colors = ["tab:blue", "tab:orange", "tab:green", "tab:red"]

fig_psnr, ax = plt.subplots(figsize=(10, 5))
for res, col in zip(user_results, colors):
    if res["psnr_frames"]:
        label = (f"SU-{res['user']}  blackbox_{res['user']-1}.mp4"
                 f"  [{res['layer'].upper()}]  avg {res['avg_psnr']:.1f} dB  MOS={res['mos']}")
        ax.plot(res["psnr_frames"], lw=1.8, color=col, label=label)

ax.axhline(44.9, color="green",  ls="--", lw=1, label="MOS 5 (44.9 dB)")
ax.axhline(32.9, color="orange", ls="--", lw=1, label="MOS 4 (32.9 dB)")
ax.axhline(27.3, color="red",    ls="--", lw=1, label="MOS 3 (27.3 dB)")
ax.set_xlabel("Frame index", fontsize=12)
ax.set_ylabel("PSNR (dB)", fontsize=12)
ax.set_title(f"Per-Frame PSNR at BS — Uplink CR-RSMA  (SNR={snrdB} dB, Max-Min MOS={mmf_qoe})", fontsize=11)
ax.legend(fontsize=9)
ax.grid(True)
ax.set_ylim(0, 60)
fig_psnr.tight_layout()
fig_psnr.savefig(f"{VIDEO_DIR}/Fig_psnr_timeline.png", dpi=150)
print(f"  Saved: {VIDEO_DIR}/Fig_psnr_timeline.png")

# ---- Step 6: Figure B — Side-by-side frame comparison per user ----
frame_idx = 45   # representative frame

for res in user_results:
    k = res["user"] - 1
    vp = res["video_paths"]

    # Always show 3 panels: original | BL received | EL received
    panels = [
        ("Original", vp["original"]),
        (f"BL received\n(CRF=40, ~low quality)", vp["bl"]),
        (f"EL received\n(CRF=20, ~high quality)", vp["el"]),
    ]
    # Highlight the actually-recovered layer
    highlight = {"bl": 1, "el": 2, "none": None}[res["layer"]]

    fig_cmp, axes_cmp = plt.subplots(1, 3, figsize=(14, 4.5))
    for idx, (ax_c, (title, path)) in enumerate(zip(axes_cmp, panels)):
        cap = cv2.VideoCapture(path)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        cap.release()
        if ret:
            ax_c.imshow(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        border_color = "lime" if idx == highlight else "white"
        for spine in ax_c.spines.values():
            spine.set_edgecolor(border_color)
            spine.set_linewidth(4)
        ax_c.set_title(title + (" ◄ BS receives" if idx == highlight else ""), fontsize=10)
        ax_c.axis("off")

    fig_cmp.suptitle(
        f"SU-{res['user']}  blackbox_{k}.mp4  |  "
        f"Rate={res['rate']:.3f} bps/Hz  |  PSNR={res['avg_psnr']:.1f} dB  |  MOS={res['mos']}",
        fontsize=11
    )
    fig_cmp.tight_layout()
    out_path = f"{VIDEO_DIR}/Fig_SU{res['user']}_frame_comparison.png"
    fig_cmp.savefig(out_path, dpi=150)
    print(f"  Saved: {out_path}")

# ---- Summary ----
print("\n" + "=" * 65)
print("  SUMMARY — Max-Min Fair QoE")
print("=" * 65)
print(f"  {'User':<8} {'Video':<16} {'Rate':>8} {'Layer':>5} {'PSNR':>9} {'MOS':>5}")
print(f"  {'-'*8} {'-'*16} {'-'*8} {'-'*5} {'-'*9} {'-'*5}")
for res in user_results:
    vname = os.path.basename(res["src"])
    print(f"  SU-{res['user']:<5} {vname:<16} {res['rate']:>8.3f} "
          f"{res['layer']:>5} {res['avg_psnr']:>9.1f} {res['mos']:>5}")
print(f"  {'PU':<8} {'(protected)':<16} {R_PU:>8.3f}   N/A")
print(f"\n  CR constraint: R_PU={R_PU:.3f} >= {cfg.R_PU_req}  "
      f"{'[OK]' if R_PU >= cfg.R_PU_req else '[VIOLATED]'}")
print(f"  Max-Min fair MOS = {mmf_qoe}")
print(f"\nDone. Results saved in {VIDEO_DIR}/")
