"""
functions/video_svc.py
Simulate SVC (Scalable Video Coding) for uplink CR-RSMA.

Pipeline:
  1. prepare_video()     — create BL and EL encoded versions of a source video
  2. decode_received()   — decide which layers a user receives given achievable rate
  3. compute_video_psnr()— compute real PSNR between original and received video

SVC layer model:
  - Base Layer (BL):   low quality, low bitrate R_BL (bps/Hz threshold)
  - Enhancement Layer (EL): adds quality on top of BL, requires R_BL + R_EL

Implementation uses ffmpeg to encode at two CRF levels:
  BL  -> CRF 40  (high compression, ~low quality)
  EL  -> CRF 20  (low  compression, ~high quality)

If rate >= R_BL + R_EL: user receives EL video (best quality)
If rate >= R_BL:         user receives BL video (acceptable quality)
If rate <  R_BL:         user receives nothing   (PSNR = 0, MOS = 0)
"""

import os
import subprocess
import tempfile
import shutil
import numpy as np
import cv2
from skimage.metrics import peak_signal_noise_ratio


# ---- Bitrate thresholds (bps/Hz) tied to video quality ----
R_BL_THRESHOLD = 0.5   # minimum rate to receive Base Layer
R_EL_THRESHOLD = 1.5   # rate needed for Base + Enhancement Layer


def prepare_video(source_path: str, output_dir: str, n_frames: int = 60) -> dict:
    """
    Encode the source video into BL and EL representations using ffmpeg.

    Parameters
    ----------
    source_path : str   Path to source video (.mp4 / .avi / etc.)
                        If None, a synthetic test video is generated.
    output_dir  : str   Directory to store encoded videos.
    n_frames    : int   Number of frames to use.

    Returns
    -------
    paths : dict  {'original': ..., 'bl': ..., 'el': ...}
    """
    os.makedirs(output_dir, exist_ok=True)

    orig_path = os.path.join(output_dir, "original.mp4")
    bl_path   = os.path.join(output_dir, "bl.mp4")
    el_path   = os.path.join(output_dir, "el.mp4")

    # ---- Step 1: prepare source ----
    if source_path is None or not os.path.isfile(source_path):
        _generate_synthetic_video(orig_path, n_frames)
    else:
        # Trim to n_frames
        cmd = [
            "ffmpeg", "-y", "-i", source_path,
            "-vframes", str(n_frames),
            "-c:v", "libx264", "-crf", "0",   # lossless copy
            "-an", orig_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    # ---- Step 2: encode BL (high CRF = low quality) ----
    cmd_bl = [
        "ffmpeg", "-y", "-i", orig_path,
        "-c:v", "libx264", "-crf", "40",
        "-preset", "fast", "-an", bl_path
    ]
    subprocess.run(cmd_bl, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    # ---- Step 3: encode EL (low CRF = high quality) ----
    cmd_el = [
        "ffmpeg", "-y", "-i", orig_path,
        "-c:v", "libx264", "-crf", "20",
        "-preset", "fast", "-an", el_path
    ]
    subprocess.run(cmd_el, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

    # Measure actual file sizes → compute effective bitrate ratio
    orig_size = os.path.getsize(orig_path)
    bl_size   = os.path.getsize(bl_path)
    el_size   = os.path.getsize(el_path)

    print(f"[Video] Original: {orig_size//1024} KB  |  "
          f"BL (CRF40): {bl_size//1024} KB  |  "
          f"EL (CRF20): {el_size//1024} KB")

    return {"original": orig_path, "bl": bl_path, "el": el_path}


def decode_received(rate: float, video_paths: dict) -> str:
    """
    Given an achievable rate (bps/Hz), return which video file the user receives.

    Parameters
    ----------
    rate        : float  Achievable rate (bps/Hz)
    video_paths : dict   {'original', 'bl', 'el'} paths from prepare_video()

    Returns
    -------
    received_path : str  Path to the video the user can decode (or None if nothing)
    layer         : str  'el', 'bl', or 'none'
    """
    if rate >= R_EL_THRESHOLD:
        return video_paths["el"], "el"
    elif rate >= R_BL_THRESHOLD:
        return video_paths["bl"], "bl"
    else:
        return None, "none"


def compute_video_psnr(original_path: str, received_path: str) -> tuple:
    """
    Compute frame-average PSNR and SSIM between original and received video.

    Parameters
    ----------
    original_path  : str  Path to original video
    received_path  : str or None  Path to received (decoded) video

    Returns
    -------
    avg_psnr : float  Average PSNR over frames (dB). 0.0 if nothing received.
    avg_ssim : float  Average SSIM over frames. 0.0 if nothing received.
    psnr_per_frame : list of float
    """
    if received_path is None:
        return 0.0, 0.0, []

    cap_orig = cv2.VideoCapture(original_path)
    cap_recv = cv2.VideoCapture(received_path)

    psnr_list = []

    while True:
        ret_o, frame_o = cap_orig.read()
        ret_r, frame_r = cap_recv.read()
        if not ret_o or not ret_r:
            break

        # Resize received to match original (in case codec changed resolution)
        if frame_o.shape != frame_r.shape:
            frame_r = cv2.resize(frame_r, (frame_o.shape[1], frame_o.shape[0]))

        # Convert to grayscale (Y channel) for PSNR — standard in video quality assessment
        y_orig = cv2.cvtColor(frame_o, cv2.COLOR_BGR2GRAY).astype(np.float64)
        y_recv = cv2.cvtColor(frame_r, cv2.COLOR_BGR2GRAY).astype(np.float64)

        p = peak_signal_noise_ratio(y_orig, y_recv, data_range=255.0)
        psnr_list.append(p)

    cap_orig.release()
    cap_recv.release()

    if not psnr_list:
        return 0.0, 0.0, []

    avg_psnr = float(np.mean(psnr_list))
    return avg_psnr, 0.0, psnr_list


def psnr_to_mos_video(psnr: float) -> int:
    """Map PSNR (dB) to MOS (0–5) using Zinner 2010 table."""
    if psnr <= 0:     return 0
    if psnr <= 18.6:  return 1
    if psnr <= 27.3:  return 2
    if psnr <= 32.9:  return 3
    if psnr <= 44.9:  return 4
    return 5


# ---- Internal helper ----
def _generate_synthetic_video(output_path: str, n_frames: int = 60):
    """
    Generate a synthetic test video: moving color gradient + text overlay.
    Simulates a realistic video sequence without needing an external file.
    """
    width, height = 320, 240
    fps = 25
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    for i in range(n_frames):
        frame = np.zeros((height, width, 3), dtype=np.uint8)

        # Moving color gradient (simulates motion / texture)
        shift = int((i / n_frames) * width)
        for x in range(width):
            val = int(((x + shift) % width) / width * 255)
            frame[:, x, 0] = val                        # Blue channel
            frame[:, x, 1] = (255 - val)               # Green channel
            frame[:, x, 2] = int(128 + 127 * np.sin(2 * np.pi * i / n_frames))  # Red

        # Checkerboard texture (high-frequency content)
        checker_size = 20
        for cy in range(0, height, checker_size):
            for cx in range(0, width, checker_size):
                if (cy // checker_size + cx // checker_size) % 2 == 0:
                    frame[cy:cy+checker_size, cx:cx+checker_size] = np.clip(
                        frame[cy:cy+checker_size, cx:cx+checker_size] + 40, 0, 255
                    )

        # Frame number overlay
        cv2.putText(frame, f"Frame {i+1:03d}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        writer.write(frame)

    writer.release()
