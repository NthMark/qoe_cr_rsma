Below is a detailed explanation of the provided HTMLJavaScript code, which simulates additive spatial SVC layers (5×, 2.5×, 2× downscaling) with residual coding using sparsity and quantisation steps.

---

## 📄 Overall Purpose

The page does the following

1. Captures your camera at 1280×720 resolution.
2. Displays the original video on the left.
3. On the right canvas, it simulates decoding of different SVC layer combinations
   - No Base Layer → Black screen.
   - BL only (5×) → very blocky image (nearest‑neighbour downupscale).
   - BL + EL1 (2.5×) → base layer + first enhancement adding detail up to 512×288.
   - BL + EL1 + EL2 (2×) → base + EL1 + second enhancement reaching 640×360.
4. Computes PSNR every second between the source and the decoded canvas.
5. Estimates bitrate (kbps) for each mode based on resolution, frame rate, bits per pixel, and sparsity.
6. Logs events and PSNR values to a scrollable panel.

---

## 🧩 Key Global Constants & Variables

 Variable  Value  Explanation 
------------------------------
 `W`, `H`  1280, 720  Full output canvas dimensions (matches camera). 
 `FRAME_RATE`  30  Assumed frame rate for bitrate estimation (not used in rendering). 
 `BITS_PER_PIXEL`  0.1  Average bits per pixel – increased from 0.07 to model slightly higher quality. 
 `currentMode`  `'bl+el2'` (initial)  Controls which decoding path is active. 
 `RESOLUTIONS`  `{ bl 256×144, bl+el1 512×288, bl+el2 640×360 }`  Resolution before final upscaling to full screen. 
 `SPARSITY_EL1`  0.45 (45%)  Fraction of residual pixels kept (non‑zero) for the first enhancement layer. 
 `SPARSITY_EL2`  0.75 (75%)  Fraction of residual pixels kept for the second enhancement layer. 
 `STEP_EL1`  4  Quantisation step for EL1 residuals. Smaller = finer quality. 
 `STEP_EL2`  2  Quantisation step for EL2 residuals. 

---

## 🔧 Helper Functions

### `addLog(msg, isError)`
- Appends a timestamped message to the log panel and console.

### `resizeImage(sourceCanvas, targetW, targetH, method)`
- Creates an offscreen canvas, draws the source into it at the target size.
- Method can be `'nearest'`, `'bilinear'`, or `'bicubic'`, affecting image smoothing.

### `computePSNR(imgDataRef, imgDataTest)`
- Calculates PSNR (dB) between two `ImageData` objects of same dimensions.
- Formula `10  log10(255²  MSE)`, with MSE = mean squared error over RGB channels.

### `captureSourceFrame()`  `captureDecodedFrame()`
- Capture current source video frame (full 1280×720) or decoded canvas frame as `ImageData`.

---

## 📊 Bitrate Estimation (`estimateBitrate`)

The current version contains a bug – `stepFactorEL1` and `stepFactorEL2` are defined but not used in the calculation.  
Only sparsity and resolution affect the bitrate, not step size.

```javascript
const stepFactorEL1 = referenceStep  STEP_EL1;  defined, but never multiplied
const el1Bitrate = (512288FRAME_RATEBITS_PER_PIXELSPARSITY_EL1)  1000;
```

- `referenceStep = 1` is used, but the factor is ignored.  
- Base layer bitrate  
  `(256 × 144 × 30 × 0.1)  1000 = 110.6 kbps` ≈ 111 kbps.
- EL1 bitrate (ignoring step)  
  `(512 × 288 × 30 × 0.1 × 0.45)  1000 = 199 kbps`.
- EL2 bitrate (ignoring step)  
  `(640 × 360 × 30 × 0.1 × 0.75)  1000 = 518 kbps`.

Because step factors are not applied, the reported bitrate does not reflect that `STEP_EL1=4` (coarser) should reduce bitrate, and `STEP_EL2=2` (finer) should increase it compared to a reference.

To fix, the code should multiply `el1Bitrate` by `referenceStep  STEP_EL1` and `el2Bitrate` by `referenceStep  STEP_EL2`.

---

## 🎨 Rendering Loop (`renderResidualMode`)

This function is called continuously via `requestAnimationFrame`. It processes the current source frame and draws the decoded result.

### Step 1 – Capture source frame
```javascript
const sourceCanvas = ...  draws sourceVideo onto an offscreen canvas (full 1280×720)
```

### Step 2 – Handle `no_bl`
- Fill canvas black → black screen.

### Step 3 – Build base layer (5× down)
```javascript
const baseCanvas = resizeImage(sourceCanvas, 256, 144, 'nearest');
```

### Step 4 – `bl` mode
- Upscale `baseCanvas` directly to 1280×720 using `'nearest'`.  
  Result blocky, low quality.

### Step 5 – EL1 processing (used for both `bl+el1` and `bl+el2`)
- Target (ideal EL1) downscale source to 512×288 using bilinear.
- Prediction (upscaled base) upscale `baseCanvas` to 512×288 using bilinear.
- Compute residual `diff = target - prediction`.
- For each pixel (R, G, B)
  - If random number  `SPARSITY_EL1` (0.45) → keep residual, quantise to multiple of `STEP_EL1` (4), add to prediction.
  - Else → keep prediction only (residual = 0).
- Result is `enhanced512` (512×288).

### Step 6 – `bl+el1` mode
- Upscale `enhanced512` to full screen (1280×720) using bilinear → displayed.

### Step 7 – EL2 processing (only for `bl+el2`)
- Target (ideal EL2) downscale source to 640×360 using bicubic.
- Prediction upscale `enhanced512` to 640×360 using bicubic.
- Compute residual and apply sparsity (`SPARSITY_EL2 = 0.75`) and quantisation (`STEP_EL2 = 2`).
- Result is `final640Canvas` (640×360).
- Upscale to full screen using bicubic → displayed.

 Note The sparsity is applied using `Math.random()` (random keep) – not realistic but fast. In real codecs, the largest residuals are kept.

---

## ⏱️ Periodic PSNR Update (`updateMetrics`)

- Runs every 1 second via `setInterval`.
- Captures source frame and decoded canvas frame.
- Computes PSNR and updates the UI.
- Also logs to the log panel with mode name, resolution, and estimated bitrate.

---

## 🖱️ Mode Switching (`setMode`)

- Changes `currentMode`.
- Updates the active button (visual highlight).
- Logs the switch and estimated bitrate.
- Updates the source info panel.
- Triggers a PSNR update after a short delay.

---

## 📸 Camera Initialisation (`initCamera`)

- Requests a 1280×720 video track.
- On success, attaches to `sourceVideo`, starts the rendering loop and the metrics timer.
- On failure, logs error and draws a fallback grey canvas.

---

## 🔄 Summary of SVC Simulation

 Mode  Effective res. (before upscaling)  Sparsity (keep %)  Step  Visual quality 
----------------------------------------------------------------------------------
 `no_bl`  –  –  –  Black screen 
 `bl`  256×144  –  –  Very blocky (nearest neighbour) 
 `bl+el1`  512×288  45%  4  Some detail, smooth (bilinear) 
 `bl+el2`  640×360  75%  2  High detail, smoother (bicubic) 

The current `bl+el2` gives high quality because sparsity is high (75% residuals kept) and step is small (2), but it's still not lossless. To achieve “best quality”, the code would need to set `SPARSITY_EL2 = 1.0` and `STEP_EL2 = 1` (or bypass residual coding entirely).

---

## 🐞 Known Issue Bitrate calculation

- `stepFactorEL1` and `stepFactorEL2` are unused; bitrate ignores step size.
- To fix, replace
  ```javascript
  const el1Bitrate = (512288FRAME_RATEBITS_PER_PIXELSPARSITY_EL1)  1000;
  ```
  with
  ```javascript
  const el1Bitrate = (512288FRAME_RATEBITS_PER_PIXELSPARSITY_EL1  (referenceStep  STEP_EL1))  1000;
  ```
  Similarly for EL2. Then lower step → higher bitrate.

---

## 🧪 How to Test & Modify

- Open the page in a modern browser (ChromeEdge) with camera permission.
- Click the four buttons to switch between SVC layers.
- Watch the right canvas change quality.
- The PSNR and estimated bitrate update every second.
- You can tweak `SPARSITY_EL1`, `SPARSITY_EL2`, `STEP_EL1`, `STEP_EL2`, `BITS_PER_PIXEL` to see how quality and bitrate change.

If you want truly lossless `bl+el2`, replace the entire EL2 processing block with a simple draw of the original source canvas (or set `SPARSITY_EL2=1, STEP_EL2=1` and remove the random condition).

Would you like me to provide a corrected version with proper step‑dependent bitrate and optionally magnitude‑based sparsity (instead of random)