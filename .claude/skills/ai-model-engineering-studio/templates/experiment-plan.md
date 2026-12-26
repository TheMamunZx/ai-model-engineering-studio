# Experiment Plan

## Hypothesis
- **Problem / task:**
- **Hypothesis:** (what change is expected to improve the primary metric and why)
- **Primary metric & direction:**
- **Secondary / guardrail metrics:** (slice floor, latency, VRAM, calibration, cost)

## Data Split & Leakage Audit (Gate 1)
- **Dataset source / manifest hash:**
- **License & privacy status:**
- **Split strategy:** (`StratifiedKFold` | `GroupKFold` | `TimeSeriesSplit` | group-aware chronological | video/session-grouped)
- **Checks:**
  - [ ] No target proxies or post-outcome features (`feature_ts <= prediction_ts`).
  - [ ] Exact and near-duplicate records removed across splits.
  - [ ] Group / entity / video-session IDs do not overlap across splits.
  - [ ] Preprocessing / encoders / resamplers fit on training folds only.
  - [ ] Held-out test set frozen and untouched during tuning.

## Runs Table (Baseline vs Candidates)
| Run ID | Model / Variant | Key Change | Seed | Config / Git SHA | Primary Metric (Val) | Slice Floor | Peak VRAM / Time | Status |
|---|---|---|---|---|---|---|---|---|
| `baseline-0` | | | | | | | | |
| `cand-1` | | | | | | | | |

## Seed, Environment & Config Tracking
- **Seeds pinned:** (`random`, `numpy`, `torch`, DataLoader workers)
- **Config path(s):**
- **Environment check (`scripts/check_env.py`):**
- **VRAM estimate (`scripts/estimate_vram.py`):**
- **Gate 2 cost approval (if paid compute/APIs):**

## Stop Criteria & Rollback
- **Early-stop / abort condition:** (e.g., NaN loss, plateau after N epochs, VRAM > limit, budget cap hit)
- **Promotion criterion:** (improvement over baseline beyond CI/noise without regressing critical slices or SLA)
