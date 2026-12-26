# Internal module: evaluation-and-benchmarking

> Internal reference playbook for `ai-model-engineering-studio`. Not a separately discoverable skill.

# evaluation-and-benchmarking

## Purpose
Design rigorous, reproducible offline/online evaluations, slice error analyses, LLM eval harnesses, regression gates, and hardware-grounded latency/throughput/memory benchmarks.

## Use this module when
The task involves defining eval suites, golden datasets, statistical confidence checks, subgroup/slice audits, LLM judge calibration, hallucination/refusal measurement, CI/release regression gates, or performance/latency/memory benchmarking.

## Scope
Offline vs online eval design, frozen golden sets, subgroup/slice error analysis, confidence intervals & significance tests, LLM-specific evaluations, regression gates, and standardized latency/throughput/memory benchmarking.

## Out of scope
Do not report benchmark claims without hardware/config context or use held-out evaluation sets for prompt/hyperparameter tuning.

## Required inputs
Task definition, primary/secondary metrics, baseline artifact, protected/critical slices, latency/throughput/memory SLAs, target hardware, and acceptable regression tolerances.

## Workflow
1. Freeze the evaluation dataset, hash its manifest, and check for contamination/leakage against training data.
2. Pair every headline metric with slice metrics, worst-case failure examples, and uncertainty bounds.
3. For LLM/generative tasks, build a curated golden set covering happy path, edge cases, adversarial/prompt-injection, refusal, and format-compliance cases; calibrate any LLM-as-a-judge against human labels.
4. Benchmark latency, throughput, and peak memory on target hardware using warmup + steady-state runs (never single cold-start timing).
5. Enforce explicit regression gates comparing candidate vs baseline before Gate 3 approval.
6. Design lightweight online shadow/telemetry metrics to detect divergence between offline eval and production traffic.

## Decision rules & technical checklist
### Offline vs online evaluation design
| Layer | Measures | Typical cadence | Watch-out |
|---|---|---|---|
| **Offline unit / smoke eval** | Format validity, schema compliance, invariants on tiny deterministic subset | Every PR / commit | Fast guardrail only; never substitutes for quality eval |
| **Offline full eval** | Accuracy/mAP/PR-AUC/pass-rate, calibration, slices on frozen held-out set | Candidate milestones & Gate 3 | Vulnerable to overfitting if iterated on repeatedly |
| **Online shadow / canary** | Real-world latency, error rates, abstention/fallback rates, drift, business KPIs | Controlled rollout | Requires privacy guardrails, rollback trigger, and logging |

### Subgroup & slice error analysis checklist
- [ ] Slice by **business-critical segments**, **rare classes**, **input length/resolution/difficulty**, **domain/source/device**, and relevant **fairness attributes** (where lawfully collected/permitted).
- [ ] Report **sample count `n`** alongside every slice metric — never treat `n=8` as statistically conclusive.
- [ ] Inspect at least 10–20 concrete failure cases per top error mode (categorize: label noise vs data gap vs model capacity vs post-processing/threshold bug).
- [ ] Verify worst-group metric does not regress silently even when macro/average improves.

### Statistical confidence & comparison checks
- Report **bootstrap 95% confidence intervals** (e.g., 1,000+ resamples) for key metrics, especially when eval sets have `< 2,000` samples or differences are small.
- Use **paired** comparisons (same exact eval examples) when comparing candidate vs baseline: McNemar's test (binary classification), paired bootstrap (arbitrary metrics/F1/BLEU/mAP), or Wilcoxon/paired t-test (continuous errors).
- Check multi-seed variance (`mean ± std` across ≥3 seeds) before claiming a hyperparameter or architecture improvement over noise.

### LLM evaluation checklist (golden sets, judge calibration, hallucination/refusal)
- [ ] **Golden set composition:** representative real queries + boundary/ambiguous inputs + unanswerable questions (hallucination traps) + policy/safety refusal cases + structured-output stress tests.
- [ ] **Deterministic checks first:** exact/normalized match, schema validation, tool-call argument verification, citation existence, and regex/code-execution verifiers before invoking a judge model.
- [ ] **LLM-as-a-judge calibration:**
  - Label a human reference subset (e.g., 50–150 stratified items) and measure judge agreement (Cohen's kappa / Spearman / macro F1).
  - Use explicit rubrics, binary/low-granularity scores (1–3 or pass/fail), and mitigate position bias by swapping A/B order on pairwise evals.
  - Prefer a judge from a different family/tier than the generator to reduce self-preference bias when feasible.
- [ ] **Track core failure rates explicitly:** groundedness/hallucination rate, **unnecessary refusal** (false positive refusal) rate, **missed refusal** (unsafe compliance) rate, and schema/JSON parse failure rate.

### Regression gates checklist
- [ ] Primary metric >= baseline (or within pre-agreed tolerance with documented latency/cost win).
- [ ] Critical safety/schema/format compliance tests pass 100% (or meet hard floor).
- [ ] No critical slice regresses past defined delta threshold (e.g., `-1%` to `-2%` depending on variance).
- [ ] `p95`/`p99` latency and peak memory stay within hardware SLA.

### Latency, throughput & memory benchmarking protocol
- Record: exact hardware (GPU/CPU model, VRAM/RAM), driver/CUDA/runtime versions, precision/quantization, batch size, sequence length / image resolution, concurrency level, and software version.
- Run **warmup iterations** (discarded, e.g., 10–20 iterations) before timing to avoid lazy init / kernel compilation / cache-cold skew.
- Synchronize device timers (e.g., `torch.cuda.synchronize()` before/after timed region on GPU).
- Report:
  - Latency percentiles: **`p50`, `p95`, `p99`** (for LLMs also **TTFT** — time to first token, and **TPOT** — time per output token / inter-token latency).
  - Throughput: `samples/s`, `images/s`, or `tokens/s` at declared concurrency.
  - Memory: peak host RSS and peak GPU VRAM (`max_memory_allocated` + driver-reported total).

## Failure-mode checks
- **Eval leakage / contamination:** Golden set accidentally included in fine-tuning/RAG index or iterated on so heavily it becomes a training set.
- **Mean latency hides tail spikes:** `p50` looks fast while `p99` breaks SLA due to GC pauses, dynamic shapes, or long prompts.
- **Missing warmup or async GPU timing:** GPU timings reported as <1 ms because kernels were queued asynchronously without `synchronize()`.
- **Uncalibrated judge drift:** Switching judge model version silently shifts scores without baseline re-scoring.

## Expected outputs
Frozen eval manifest (with hash), overall + slice evaluation table with confidence intervals, categorized failure-case log, LLM judge calibration note (if applicable), regression-gate verdict, and hardware-grounded latency/throughput/memory report.

## Quality gates
- Candidate and baseline evaluated on identical frozen eval splits under identical hardware/protocol.
- Slice sample counts, uncertainty bounds, and concrete failure examples documented.
- Regression gate verdicts recorded transparently before Gate 3 release approval.

## Handoffs and collaboration
Coordinate only with the relevant internal modules:
- `references/machine-learning-engineer.md` — owns split design, leakage audits, and tabular/classical metrics.
- `references/llm-engineer.md` — owns prompt/adapter changes, golden-set domain criteria, and refusal/fallback policy.
- `references/computer-vision-engineer.md` — owns vision task metrics and spatial/environmental slice definitions.
- `references/model-training-engineer.md` — owns multi-seed training reruns and checkpoint selection feeding evaluation.
- `references/inference-optimization-and-serving.md` — consumes latency/memory bottleneck profiles and re-runs quality parity gates post-optimization.
