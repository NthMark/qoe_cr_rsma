# Pre-allocate Result Arrays — Explanation

## The code

```python
# ---- Pre-allocate ----
n_snr = len(cfg.snrdB_list)
mmf_rsma_lc  = np.zeros(n_snr)
mmf_rsma_sca = np.zeros(n_snr)
fair_rsma    = np.zeros(n_snr)
pu_rate_rsma = np.zeros(n_snr)
```

---

## Why pre-allocate?

Before running the simulation loop, we create **empty result arrays** — one slot per SNR value.  
This is faster and cleaner than appending to a list inside the loop.

`cfg.snrdB_list = [5, 10, 15, 20, 25, 30]` → 6 SNR points → `n_snr = 6`

Each array has shape `(6,)` — one number per SNR point, all starting at 0.

---

## What each array stores

| Variable | What it collects | Unit |
|---|---|---|
| `mmf_rsma_lc` | Max-Min QoE (MOS) averaged over channels — **Low-Complexity** optimizer | MOS (1–5) |
| `mmf_rsma_sca` | Max-Min QoE (MOS) averaged over channels — **SCA** optimizer | MOS (1–5) |
| `fair_rsma` | Jain's Fairness Index averaged over channels | 0–1 |
| `pu_rate_rsma` | Primary User (PU) average achievable rate | bps/Hz |

---

## How they get filled

Inside the simulation loop, for each SNR point `is_`:

```python
for is_, snrdB in enumerate(cfg.snrdB_list):
    ...
    # average over N_channel = 200 Monte Carlo trials
    mmf_rsma_lc[is_]  = acc["rsma_lc"]  / cfg.N_channel
    mmf_rsma_sca[is_] = acc["rsma_sca"] / cfg.N_channel
    fair_rsma[is_]    = acc["fair_r"]   / cfg.N_channel
    pu_rate_rsma[is_] = acc["pu_r"]     / cfg.N_channel
```

`is_` is the index (0, 1, 2, ...) and `snrdB` is the actual value (5, 10, 15, ...).  
After the loop, each array holds one **averaged** result per SNR point.

---

## Visual example

```
snrdB_list:   [ 5,    10,   15,   20,   25,   30  ]
               index:  0     1     2     3     4     5

mmf_rsma_lc: [ 0,    0,    0,    0,    0,    0  ]  ← before loop
mmf_rsma_lc: [ 3.73, 4.43, 4.55, 4.51, 4.26, 4.10]  ← after loop
```

---

## How they are used after the loop

1. **Saved to disk** — `np.savez("results/simulation_results.npz", ...)`
2. **Plotted** — each array becomes one curve or bar on the result figures:
   - `mmf_rsma_lc` / `mmf_rsma_sca` → Fig 1 (MOS vs SNR)
   - `fair_rsma` → Fig 2 (Fairness vs SNR)
   - `pu_rate_rsma` → Fig 3 (PU Rate vs SNR)
