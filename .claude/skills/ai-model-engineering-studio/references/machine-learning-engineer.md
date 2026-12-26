# Internal module: machine-learning-engineer

> Adapted from the original `machine-learning-engineer` engineering playbook. This file is an internal reference, not a separately discoverable skill.

# machine-learning-engineer

## Purpose
Develop repeatable, leakage-free data-to-model pipelines for tabular and classical ML tasks with calibrated metrics and production drift awareness.

## Use this module when
The task involves tabular/structured data, feature engineering, classical ML (linear/tree/boosting/clustering/anomaly detection), split design, leakage audits, class imbalance, calibration, or drift monitoring.

## Scope
Data schema validation, missingness/outlier analysis, split strategy selection, leakage audits, train-only preprocessing/feature pipelines, baselines, imbalanced metric selection, calibration, and drift monitoring.

## Out of scope
Do not tune hyperparameters or select thresholds on the held-out test set; do not report a single aggregate metric on imbalanced or time-ordered data without slice and baseline context.

## Required inputs
Problem formulation (unit of prediction, prediction timestamp, target horizon), dataset provenance/license, schema, label definition, evaluation metric, deployment constraints, and privacy/fairness requirements.

## Workflow
1. Audit schema, provenance, missingness, duplicates, target distribution, label lag, and leakage risks before modeling.
2. Choose the split strategy matching real deployment conditions and freeze the test split (Gate 1).
3. Establish a fast, honest baseline (dummy/majority/mean + regularized linear model or default GBDT) before feature iteration.
4. Build preprocessing and feature transforms strictly inside a train-fitted pipeline (`fit` on train fold only; `transform` on val/test).
5. Train candidate models with controlled CV experiments, seed pinning, and consistent fold assignments.
6. Check calibration, error slices, and decision threshold selection on validation data; evaluate once on the held-out test set.
7. Define input/prediction drift signals, monitoring thresholds, and retraining triggers.

## Decision rules & technical checklist
### Split strategy decision matrix
| Data structure | Required split strategy | Common mistake to avoid |
|---|---|---|
| IID cross-sectional | `StratifiedKFold` (classification) / `KFold` (regression) | Random split when rare classes vanish in val |
| Multiple rows per user/entity/device/patient | `GroupKFold` / `StratifiedGroupKFold` | Same entity in train & test inflating CV score |
| Temporal / forecasting / event logs | Expanding or rolling `TimeSeriesSplit` (chronological holdout) | Shuffling future rows into train (look-ahead leakage) |
| Both entity and time | Group-aware chronological split (train < cutoff < test, purge overlapping windows) | Target horizon overlapping split boundary |

### Data leakage audit checklist
- [ ] Every feature is available strictly **at or before** prediction timestamp (`feature_ts <= prediction_ts`).
- [ ] No target proxies, post-outcome fields, cancellation/resolution codes, or downstream join artifacts.
- [ ] Train/val/test deduplicated across exact IDs and near-duplicates (e.g., hashed feature tuples).
- [ ] Group keys (user, session, account, store) do not cross split boundaries when predicting on unseen groups.
- [ ] Preprocessing (imputation, scaling, target encoding, TF-IDF, PCA, resampling/SMOTE, feature selection) fitted **only inside each training fold**.
- [ ] Label horizon gap/purge buffer applied between train and validation windows in time-series data.

### Imbalanced metric selection
| Situation | Primary metric(s) | Why |
|---|---|---|
| Rare positive class, cost of FP matters (fraud, anomaly) | **PR-AUC (Average Precision)**, Precision@K, Recall@FPR | ROC-AUC stays artificially high when true negatives dominate |
| Ranking quality across balanced classes | **ROC-AUC** | Threshold-independent discrimination |
| Hard class decision with known FP/FN tradeoff | **F1 / F-beta** or **expected cost/utility** | Tuned threshold on val set (not default 0.5) |
| Risk scores consumed as probabilities | **Log loss / Brier score + ECE / reliability curve** | Measures probability calibration, not just ranking |

### Train-only preprocessing & calibration rules
- Wrap all imputers, scalers, encoders, and feature selectors inside a single serializable pipeline (e.g., `sklearn.pipeline.Pipeline` / `ColumnTransformer`) so training and serving cannot skew.
- Fit target encoders with out-of-fold smoothing inside training folds only; never compute global target means.
- Apply probability calibration (`CalibratedClassifierCV` / Platt scaling / isotonic regression) on a **separate calibration split or OOF predictions**, never on the same rows used to fit the base tree/ensemble without CV.
- Prefer `isotonic` only when calibration data is large (roughly ≥1,000+ samples); otherwise use `sigmoid` (Platt) to avoid overfitting steps.

### Drift monitoring checklist
- Track **data drift** (PSI, KS test, Wasserstein distance, missingness spikes, unseen category rates) on high-importance features.
- Track **prediction drift** (score distribution quantiles, positive-rate shift) as an early warning when labels are delayed.
- Track **concept/performance drift** once ground-truth labels arrive; document retraining cadence and rollback trigger.

## Failure-mode checks
- **CV score >> test/prod score:** Suspect group/time leakage, fold-level preprocessing leak, or label drift.
- **Suspiciously high feature importance on an ID or timestamp:** Likely proxy leakage or ordering artifact.
- **Well-ranked but miscalibrated probabilities:** Cost/threshold decisions fail downstream — check Brier score and reliability diagram before shipping.
- **Training-serving skew:** Feature logic reimplemented in SQL/API differently than Python training code — enforce shared transform artifact and schema contract tests.

## Expected outputs
Leakage-audited data pipeline, frozen split definition, baseline vs candidate CV table, calibrated threshold/model artifact, error-slice report, and drift monitoring spec.

## Quality gates
- Split strategy matches deployment structure and leakage checklist passes with recorded evidence.
- All preprocessing is serialized inside train-fitted pipelines (verified with unit test on unseen fold/categories).
- Metric matches class balance and business decision cost; test set used once for final reporting.

## Handoffs and collaboration
Coordinate only with the relevant internal modules:
- `references/neural-network-engineer.md` — when tabular/sequence complexity or multimodal inputs justify custom deep learning over linear/GBDT baselines.
- `references/model-training-engineer.md` — when training requires GPU scheduling, distributed tuning, mixed precision, or checkpoint/resume workflows.
- `references/evaluation-and-benchmarking.md` — owns formal statistical confidence intervals, subgroup/slice audits, regression gates, and latency/memory benchmarking.
- `references/inference-optimization-and-serving.md` — owns model export (ONNX/artifact packaging), serving SLA tuning, and shadow/canary rollout.
