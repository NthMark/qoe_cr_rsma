"""
functions/video_svc_jsvm.py
True SVC video pipeline using the JSVM reference encoder/decoder.

Replaces the ffmpeg-CRF stand-in with two single-layer JSVM encodes
(BL = high QP, EL = low QP) followed by a proper JSVM decode, per the
recipe in doc/JSVM.md.  The actual .264 bitrates are returned as per-clip
thresholds (bps/Hz, scaled by a reference bandwidth) so the SCA's BL
minimum-rate constraint can be driven by real video characteristics rather
than a hand-set constant.

Pipeline per clip:
    source.mp4
        ├─ ffmpeg ──────────────────────────────→ input.yuv (raw YUV420p)
        ├─ JSVM enc (QP_BL) ─→ stream_bl.264
        │       └─ JSVM dec ──────────────────→ decoded_bl.yuv ─→ ffmpeg ─→ bl.mp4
        ├─ JSVM enc (QP_EL) ─→ stream_el.264
        │       └─ JSVM dec ──────────────────→ decoded_el.yuv ─→ ffmpeg ─→ el.mp4
        └─ original.mp4 (lossless re-mux of input.yuv) for PSNR reference

Returned dict mirrors the ffmpeg version of `prepare_video` plus two
extra entries:
    R_BL_th, R_EL_th   — per-clip bitrate thresholds (bps/Hz)

The PSNR helpers from `video_svc.py` (`compute_frame_psnr`,
`compute_video_psnr`, `psnr_to_mos_video`) operate on the resulting
.mp4 files unchanged, so the rest of the project does not have to know
which encoder produced them.
"""
from __future__ import annotations

import os
import subprocess

# ----- JSVM toolchain ------------------------------------------------------
JSVM_BIN_DIR = os.environ.get(
    "JSVM_BIN_DIR",
    os.path.join(os.path.dirname(__file__), "..", "..", "svc", "jsvm", "bin"),
)
JSVM_BIN_DIR = os.path.abspath(JSVM_BIN_DIR)
JSVM_ENCODER = os.path.join(JSVM_BIN_DIR, "H264AVCEncoderLibTestStatic")
JSVM_DECODER = os.path.join(JSVM_BIN_DIR, "H264AVCDecoderLibTestStatic")

# ----- Reference bandwidth used to convert real bitrate → bps/Hz ----------
# The simulation operates in normalised bps/Hz (typical rates 0.1-3).
# We therefore divide the encoded bitrate (bps) by REFERENCE_BANDWIDTH_HZ
# to fit the same numerical regime. Default 5 MHz lands BL-thresholds
# in the 0.4-0.6 bps/Hz window for typical 1024x576 25 fps content.
REFERENCE_BANDWIDTH_HZ = float(os.environ.get("JSVM_REF_BW_HZ", "5e6"))


# ===========================================================================
def _run(cmd, cwd=None):
    """Run a subprocess silently; raise with stderr on failure."""
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(
            f"command failed: {' '.join(cmd)}\n--- stderr ---\n{p.stderr}"
        )
    return p


def _probe_resolution(mp4_path):
    """Return (width, height, fps) parsed from ffprobe."""
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate",
        "-of", "default=noprint_wrappers=1:nokey=1", mp4_path,
    ], text=True).strip().split("\n")
    w, h, fr = int(out[0]), int(out[1]), out[2]
    num, den = fr.split("/")
    return w, h, float(num) / float(den)


def _write_layer_cfg(path, *, source, width, height, fps, qp,
                     intra_period=16):
    """Write a single-layer JSVM layer config (no ReconFile — decoder handles that)."""
    with open(path, "w") as f:
        f.write(
            f"SourceWidth   {width}\n"
            f"SourceHeight  {height}\n"
            f"FrameRateIn   {fps}\n"
            f"FrameRateOut  {fps}\n"
            f"InputFile     {source}\n"
            f"SymbolMode    0\n"
            f"IDRPeriod     {intra_period}\n"
            f"IntraPeriod   {intra_period}\n"
            f"QP            {qp}\n"
        )


def _write_main_cfg(path, *, layer_cfg, output_264, n_frames, fps,
                    gop_size=4, intra_period=16):
    """Write a single-layer JSVM main config."""
    with open(path, "w") as f:
        f.write(
            f"OutputFile         {output_264}\n"
            f"FrameRate          {fps}\n"
            f"FramesToBeEncoded  {n_frames}\n"
            f"GOPSize            {gop_size}\n"
            f"IntraPeriod        {intra_period}\n"
            f"BaseLayerMode      2\n"
            f"SearchMode         4\n"
            f"SearchRange        32\n"
            f"NumLayers          1\n"
            f"LayerCfg           {layer_cfg}\n"
        )


def _encode_layer(work_dir, *, source_yuv, width, height, fps, n_frames, qp,
                  layer_tag):
    """Run JSVM encoder for one layer; return the absolute path to the .264 bitstream.

    JSVM resolves all paths relative to its cwd, so we (a) use bare
    basenames inside the configs, (b) cd into `work_dir` to run, and
    (c) reconstruct absolute paths for the caller.
    """
    layer_cfg_name = f"layer_{layer_tag}.cfg"
    main_cfg_name  = f"config_{layer_tag}.cfg"
    bitstream      = f"stream_{layer_tag}.264"

    layer_cfg = os.path.join(work_dir, layer_cfg_name)
    main_cfg  = os.path.join(work_dir, main_cfg_name)
    _write_layer_cfg(layer_cfg, source=source_yuv,
                     width=width, height=height, fps=fps, qp=qp)
    _write_main_cfg(main_cfg, layer_cfg=layer_cfg_name, output_264=bitstream,
                    n_frames=n_frames, fps=fps)
    # Run with cwd=work_dir so the bare basenames resolve correctly.
    _run([JSVM_ENCODER, "-pf", main_cfg_name], cwd=work_dir)
    return os.path.join(work_dir, bitstream)


def _decode_layer(work_dir, *, bitstream_name, decoded_yuv_name):
    """Decode a .264 bitstream to raw YUV using the JSVM decoder.

    Runs with cwd=work_dir so bare basenames in the argument list resolve
    to the correct files (mirrors the encoder convention).

    Returns the absolute path to the decoded YUV file.
    """
    _run([JSVM_DECODER, bitstream_name, decoded_yuv_name], cwd=work_dir)
    return os.path.join(work_dir, decoded_yuv_name)


def _yuv_to_mp4(yuv_path, mp4_path, width, height, fps):
    """Lossless rewrap of a YUV420p file to MP4 (libx264 -crf 0)."""
    _run([
        "ffmpeg", "-y", "-f", "rawvideo", "-pixel_format", "yuv420p",
        "-video_size", f"{width}x{height}", "-framerate", str(fps),
        "-i", yuv_path,
        "-c:v", "libx264", "-crf", "0", "-pix_fmt", "yuv420p",
        "-an", mp4_path,
    ])


def _bitstream_bps(stream_path, n_frames, fps):
    """Average bits/second of a .264 stream over its duration."""
    size_bits = os.path.getsize(stream_path) * 8
    duration_s = n_frames / fps
    return size_bits / duration_s


# ===========================================================================
def prepare_video_jsvm(
    source_path: str,
    output_dir: str,
    n_frames: int = 50,
    qp_bl: int = 40,
    qp_el: int = 22,
    bandwidth_hz: float = REFERENCE_BANDWIDTH_HZ,
) -> dict:
    """Encode `source_path` as a true SVC two-layer pair via JSVM.

    Parameters
    ----------
    source_path : path to source .mp4 / .yuv
    output_dir  : working directory for JSVM artefacts and the resulting
                  bl.mp4 / el.mp4 / original.mp4
    n_frames    : how many frames to encode
    qp_bl       : QP for the base layer (higher = lower quality / bitrate)
    qp_el       : QP for the enhancement layer
    bandwidth_hz: reference bandwidth used to convert encoded bitrate
                  (bps) to the simulation's normalised bps/Hz unit.

    Returns
    -------
    {
        'original': path/original.mp4,
        'bl':       path/bl.mp4,
        'el':       path/el.mp4,
        'R_BL_th':  float,  # bps/Hz, derived from BL bitstream size
        'R_EL_th':  float,  # bps/Hz, derived from EL bitstream size
        'bl_kbps':  float,  # raw kbps, for logging
        'el_kbps':  float,
    }
    """
    if not os.path.isfile(JSVM_ENCODER):
        raise RuntimeError(f"JSVM encoder not found at {JSVM_ENCODER}")
    if not os.path.isfile(JSVM_DECODER):
        raise RuntimeError(f"JSVM decoder not found at {JSVM_DECODER}")
    if not os.path.isfile(source_path):
        raise FileNotFoundError(source_path)
    output_dir = os.path.abspath(output_dir)
    os.makedirs(output_dir, exist_ok=True)

    width, height, fps = _probe_resolution(source_path)

    # -- 1. Source MP4 → trimmed YUV --------------------------------------
    source_yuv = os.path.join(output_dir, "input.yuv")
    _run([
        "ffmpeg", "-y", "-i", source_path, "-vframes", str(n_frames),
        "-c:v", "rawvideo", "-pix_fmt", "yuv420p", source_yuv,
    ])

    # -- 2. Lossless re-mux of source for PSNR reference -------------------
    original_mp4 = os.path.join(output_dir, "original.mp4")
    _yuv_to_mp4(source_yuv, original_mp4, width, height, fps)

    # -- 3. Encode BL and EL with JSVM ------------------------------------
    bl_264 = _encode_layer(output_dir, source_yuv="input.yuv",
                           width=width, height=height, fps=fps,
                           n_frames=n_frames, qp=qp_bl, layer_tag="bl")
    el_264 = _encode_layer(output_dir, source_yuv="input.yuv",
                           width=width, height=height, fps=fps,
                           n_frames=n_frames, qp=qp_el, layer_tag="el")

    # -- 4. Decode bitstreams with JSVM decoder ---------------------------
    bl_yuv = _decode_layer(output_dir, bitstream_name="stream_bl.264",
                           decoded_yuv_name="decoded_bl.yuv")
    el_yuv = _decode_layer(output_dir, bitstream_name="stream_el.264",
                           decoded_yuv_name="decoded_el.yuv")

    # -- 5. Wrap decoded YUVs → MP4 so OpenCV can read for PSNR ----------
    bl_mp4 = os.path.join(output_dir, "bl.mp4")
    el_mp4 = os.path.join(output_dir, "el.mp4")
    _yuv_to_mp4(bl_yuv, bl_mp4, width, height, fps)
    _yuv_to_mp4(el_yuv, el_mp4, width, height, fps)

    # -- 6. Derive thresholds from real bitrates --------------------------
    bl_bps = _bitstream_bps(bl_264, n_frames, fps)
    el_bps = _bitstream_bps(el_264, n_frames, fps)
    R_BL_th = bl_bps / bandwidth_hz                # bps/Hz
    R_EL_th = (bl_bps + el_bps) / bandwidth_hz     # cumulative threshold

    print(f"[JSVM] {os.path.basename(source_path)}: "
          f"BL={bl_bps/1e3:.1f} kbps (QP={qp_bl}, R_th={R_BL_th:.3f} bps/Hz)  |  "
          f"EL={el_bps/1e3:.1f} kbps (QP={qp_el}, R_th={R_EL_th:.3f} bps/Hz)")

    return {
        "original": original_mp4,
        "bl":       bl_mp4,
        "el":       el_mp4,
        "R_BL_th":  R_BL_th,
        "R_EL_th":  R_EL_th,
        "bl_kbps":  bl_bps / 1e3,
        "el_kbps":  el_bps / 1e3,
    }


def decode_received_jsvm(rate: float, vp: dict):
    """Per-clip layer selector. Uses the thresholds returned by
    `prepare_video_jsvm`, falling back to the module-level constants
    in `video_svc` if the dict was produced by the ffmpeg pipeline.
    """
    from .video_svc import R_BL_THRESHOLD, R_EL_THRESHOLD
    R_BL_th = vp.get("R_BL_th", R_BL_THRESHOLD)
    R_EL_th = vp.get("R_EL_th", R_EL_THRESHOLD)
    if rate >= R_EL_th:
        return vp["el"], "el"
    if rate >= R_BL_th:
        return vp["bl"], "bl"
    return None, "none"
