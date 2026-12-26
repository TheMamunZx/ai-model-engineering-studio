# Internal module: inference-optimization-and-serving

> Internal reference playbook for `ai-model-engineering-studio`. Not a separately discoverable skill.

# inference-optimization-and-serving

## Purpose
Optimize verified models strictly against measured bottlenecks and serve them reliably within latency, throughput, memory, quality-parity, and rollout safety constraints.

## Use this module when
The task involves profiling inference bottlenecks, quantization, model export/compilation (ONNX, TensorRT, `torch.compile`, OpenVINO), serving architecture (vLLM, Triton, FastAPI, `llama.cpp`), dynamic batching, KV-cache tuning, latency/SLA budgets, or shadow/canary rollout and rollback.

## Scope
Profile-first bottleneck diagnosis, quantization tradeoffs, export and compiler selection, serving runtime architecture, batching & KV-cache memory planning, `p95`/`p99` latency budgets, health/readiness checks, shadow/canary rollout, and rollback plans.

## Out of scope
Do not optimize unverified models before Gate 3 quality baselines exist, or deploy to production without approval and a verified rollback path.

## Required inputs
Baseline model artifact and quality metrics, target hardware/runtime constraints, expected request/concurrency profile, input size distribution, `p95`/`p99` latency SLA, throughput target, quality-drop tolerance, and Gate 3 approval.

## Workflow
1. **Profile first** — establish baseline latency (`p50`/`p95`/`p99`), throughput, peak memory, GPU/CPU utilization, and time spent in pre/post-processing vs model forward vs I/O.
2. Identify the true bottleneck (**compute-bound** vs **memory-bandwidth-bound** vs **CPU/preprocessing-bound** vs **serialization/queueing-bound**) before changing runtimes or precision.
3. Apply one optimization at a time (e.g., export -> compile -> quantize -> batching), logging **both** speed/memory delta and **quality parity** delta against the baseline eval set.
4. Design the serving contract: input validation, max payload/token/resolution limits, timeouts, graceful backpressure (`429`), readiness/liveness probes, and structured telemetry.
5. Plan staged rollout (**shadow -> canary -> progressive ramp**) with automated alert thresholds and a tested rollback command/artifact.

## Decision rules & technical checklist
### Profile-first optimization rule
Never guess bottlenecks. Check where wall-clock time actually goes before optimizing the model:
- **Preprocessing/I/O-bound:** Move image decoding/tokenization off the hot single-thread path, batch preprocessing, cache static artifacts.
- **Memory-bandwidth-bound** (common in LLM token decode): Reduce weight/KV-cache bytes via quantization (`AWQ`/`FP8`/`INT4`), KV-cache quantization, or speculative decoding.
- **Compute-bound** (prefill, large batch vision/encoder): Use Tensor Core friendly precisions (`BF16`/`FP16`/`FP8`/`INT8`), operator fusion (`TensorRT`, `torch.compile`, FlashAttention), or dynamic batching.
- **Queueing-bound:** Fix worker concurrency, request timeout caps, or continuous batching before buying larger GPUs.

### Quantization tradeoff matrix
| Format / Precision | Best fit | Typical memory vs FP32 | Accuracy risk / watch-out |
|---|---|---|---|
| `FP16` / `BF16` | Default GPU serving baseline | ~2× smaller | Minimal; `BF16` avoids overflow on modern GPUs |
| `INT8` (PTQ / dynamic / static) | CNNs/encoders (ONNX/TensorRT/OpenVINO), CPU linear layers | ~4× smaller | Static PTQ needs a **representative calibration set**; verify outlier-sensitive layers |
| `INT4` / `AWQ` | High-throughput GPU LLM serving (vLLM) | ~6–8× smaller | Test edge/structured-output/reasoning accuracy, not just perplexity |
| `GGUF` (`Q4_K_M`, `Q5_K_M`, `Q8_0`) | CPU, Apple Silicon, edge, local `llama.cpp` | ~4–8× smaller | Verify prompt-eval speed and token-generation speed on actual target CPU/GPU |

### Export & compilation selection
| Backend | Choose when | Key verification |
|---|---|---|
| `torch.compile` | PyTorch-native GPU serving, flexible Python ops | Expect cold-start compile latency; check graph breaks (`TORCH_LOGS=graph_breaks`) & dynamic-shape recompiles |
| `ONNX` (+ `onnxruntime`) | Cross-platform CPU/GPU portability, decoupled from PyTorch training stack | Compare output tensor `max_abs_diff` / `allclose` on edge shapes, opset compatibility, dynamic axes |
| `TensorRT` | Maximum throughput/lowest latency on fixed NVIDIA GPU target | Engine is GPU-arch & version specific; rebuild in CI/target container; validate INT8 calibration |
| `OpenVINO` | Intel CPU / iGPU / NPU edge inference | Check supported ops & accuracy delta after IR conversion/quantization |

### Serving pattern selection
| Pattern | Best fit | Key controls |
|---|---|---|
| `FastAPI` (+ async queue / worker pool) | Lightweight REST APIs, tabular/small CV/classic models, thin orchestrator | Never block async event loop with heavy sync compute; bound queue depth & request size |
| `vLLM` | Concurrent GPU LLM serving | PagedAttention, continuous batching, `gpu_memory_utilization` headroom, `max_model_len`, structured-output decoding |
| `Triton Inference Server` | Multi-model GPU serving, dynamic batching, ONNX/TensorRT/PyTorch ensembles | Explicit `max_batch_size`, `max_queue_delay_microseconds`, model instance counts |

### `p95`/`p99` latency budget & backpressure checklist
- [ ] Decompose budget explicitly: `network + auth + preproc + queue wait + inference + postproc + serialization <= SLA`.
- [ ] Enforce hard input bounds (`max_tokens`, `max_image_pixels`, `max_batch_size`) to prevent tail-latency DoS.
- [ ] Return fast `429 Too Many Requests` / fallback when queue depth exceeds SLA headroom instead of letting queues blow up timeouts.
- [ ] Pre-warm models on startup **before** marking the readiness probe healthy (avoid cold-start spikes hitting live traffic).
- [ ] Size KV cache explicitly for target concurrency × context length (`--mode inference` check in `../scripts/estimate_vram.py`).

### Shadow, canary rollout & rollback checklist
- [ ] **Shadow mode:** Mirror non-sensitive production requests (or async copy) to candidate; compare latency, error rate, and output drift without affecting users.
- [ ] **Canary ramp:** Route small % (e.g., 1% → 5% → 25% → 100%) with automated halt criteria on error rate, schema failure, `p95`/`p99` latency, and OOM restarts.
- [ ] **Artifact versioning & rollback:** Immutable model artifact IDs/digests + pinned preprocessing config; keep previous known-good version warm or immediately deployable; document exact rollback command.
- [ ] **Observability:** Emit latency histograms, queue wait, active batch size, GPU VRAM/util, error codes, and fallback rate.

## Failure-mode checks
- **Silent export mismatch:** ONNX/TensorRT outputs differ from PyTorch due to dynamic axis bugs, precision cast, or missing eval-mode export -> always run numerical parity check (`atol`/`rtol` + task metric parity).
- **Dynamic-shape recompilation storms:** `torch.compile` / TensorRT stalls in production on unseen input lengths/resolutions -> pad/bucket shapes or declare explicit dynamic-shape profiles.
- **Event-loop blocking in FastAPI:** Concurrent health checks time out during inference -> isolate inference in dedicated thread/process pool or dedicated model server.
- **Unbounded KV cache OOM:** Serving works for 1 user, crashes under 16 concurrent long prompts -> cap `max_model_len` / concurrency and test load at target `p95` prompt length.

## Expected outputs
Baseline & post-optimization benchmark profile, bottleneck analysis, export/quantization parity report, serving architecture & SLA budget, backpressure/health-check spec, and staged rollout + rollback runbook.

## Quality gates
- Every optimization justified by a before/after measured profile on target hardware.
- Output numerical parity and frozen eval-set quality parity verified after export/quantization.
- Pre-warming, input bounds, backpressure, monitoring, and tested rollback plan exist prior to production traffic (Gate 3).

## Handoffs and collaboration
Coordinate only with the relevant internal modules:
- `references/evaluation-and-benchmarking.md` — owns formal quality-parity checks, regression gates, and standardized `p50`/`p95`/`p99` benchmarking protocol.
- `references/llm-engineer.md` — owns LLM quantization choices (AWQ/GPTQ/GGUF), prompt/serving template parity, and structured-output handling.
- `references/computer-vision-engineer.md` — owns CV preprocessing/resolution parity (RGB/BGR, letterbox, NMS) during export and edge serving.
- `references/model-training-engineer.md` — owns model checkpoint packaging, quantization-aware training (if PTQ fails parity), and artifact lineage.
