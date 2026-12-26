# Internal module: model-training-engineer

> Adapted from the original `model-training-engineer` engineering playbook. This file is an internal reference, not a separately discoverable skill.

# model-training-engineer

## Purpose
Make training and fine-tuning experiments deterministic, VRAM-safe, cost-aware, resumable, and reliably packaged.

## Use this module when
The task involves configuring training/fine-tuning loops, deterministic seeding, VRAM/batch-size/gradient-accumulation planning, mixed precision (`bf16`/`fp16`), distributed training (DDP/FSDP/DeepSpeed), experiment tracking, checkpointing/resume, or OOM/NaN recovery.

## Scope
Environment/hardware verification, compute/VRAM estimation, config pinning, deterministic seeding, batching & gradient accumulation, mixed precision, distributed strategy selection, checkpoint/resume hygiene, tracking, and safe failure recovery.

## Out of scope
Do not launch full training runs or paid cloud GPU jobs before Gate 2 verification (`../scripts/check_env.py` + `../scripts/estimate_vram.py` + cost approval); do not train on unlicensed datasets.

## Required inputs
Base model and license, dataset manifest and license, target hardware, compute/cost budget, framework stack, target effective batch size, and evaluation suite.

## Workflow
1. Verify environment, GPU/VRAM, driver, disk space, and package versions with `../scripts/check_env.py`.
2. Estimate VRAM footprint and minimum GPU tier with `../scripts/estimate_vram.py` before committing to hardware or cloud spend (Gate 2).
3. Pin immutable config (hyperparameters, data manifest hash, git SHA, library versions, seeds) and run a short smoke test (10–50 steps) measuring throughput (`samples/s` or `tokens/s`) and peak VRAM (`max_memory_allocated`).
4. Select mixed precision, gradient checkpointing, and distributed strategy based on measured memory and scaling needs.
5. Configure periodic atomic checkpoints (model, optimizer, scheduler, scaler, RNG states, step/epoch) and verify resume works on a test run.
6. Monitor loss, grad norm, LR, throughput, GPU utilization, and validation metrics; apply the OOM/NaN recovery runbook immediately if anomalies occur.
7. Run final checkpoint selection, clean export, and SHA/manifest recording before handing off to evaluation/release.

## Decision rules & technical checklist
### Deterministic seeding & config pinning checklist
- [ ] Seed Python `random`, `numpy.random`, `torch.manual_seed`, `torch.cuda.manual_seed_all`, and DataLoader `worker_init_fn` + `generator`.
- [ ] Document determinism flags (`cudnn.deterministic=True`, `cudnn.benchmark=False`, or `torch.use_deterministic_algorithms`) and note performance tradeoff where exact reproducibility is required.
- [ ] Record git commit SHA, dataset checksum/manifest version, tokenizer/config hash, Python & CUDA/PyTorch versions, and exact CLI command per run.
- [ ] Keep all hyperparameters in versioned config files (YAML/JSON) — never rely on ephemeral CLI overrides not saved to the run directory.

### VRAM, batch size & gradient accumulation rules
- Keep **effective batch size** invariant when fitting memory: `effective_bs = micro_bs * grad_accum_steps * world_size`.
- Verify loss reduction scaling with gradient accumulation (divide micro-batch loss by `grad_accum_steps`, and handle variable-length/token-weighted sums carefully — normalize by total non-pad tokens in the **accumulated** window, not mean-of-means).
- Memory reduction escalation order (lowest quality/speed impact first):
  1. Reduce `micro_bs` + increase `grad_accum_steps`.
  2. Switch to `bf16`/`fp16` mixed precision.
  3. Enable activation/gradient checkpointing (trades ~20–30% compute for large activation savings).
  4. Use memory-efficient optimizers (`paged_adamw_8bit`, `adamw_bnb_8bit`, or Adafactor) / LoRA/QLoRA.
  5. Shard model/optimizer states (FSDP / DeepSpeed ZeRO).
- Keep 10–15% VRAM headroom below hardware limit to absorb fragmentation and eval-pass spikes.

### Mixed precision selection (`bf16` vs `fp16`)
| Precision | Use when | Requirements & caveats |
|---|---|---|
| `bf16` | Ampere+ NVIDIA (A10/A100/H100/RTX 30xx/40xx), TPU, modern accelerators | Same exponent range as `fp32` -> **no `GradScaler` needed**, far fewer overflow/NaN risks |
| `fp16` | Older GPUs (T4, V100) lacking native `bf16` | Narrow exponent range -> **requires `GradScaler`**; keep loss/norm reductions in `fp32` |
| `fp32` | Debugging numerical instability or tiny models with ample headroom | Baseline accuracy reference; slowest/largest memory |

### Distributed training selection (DDP / FSDP / DeepSpeed)
| Strategy | Choose when | Tradeoffs |
|---|---|---|
| Single GPU | Model + optimizer + activations fit with ≥15% headroom and ETA is acceptable | Simplest, zero comm overhead |
| `DDP` | Full replica fits on 1 GPU; need throughput scaling across N GPUs | Low overhead, linear scaling with fast interconnect |
| `FSDP` (FULL_SHARD / SHARD_GRAD_OP) / `DeepSpeed ZeRO-2` | Optimizer states & grads exceed 1 GPU, weights fit or need sharding | Native PyTorch (`FSDP`) preferred for fewer external deps; verify checkpoint consolidation |
| `DeepSpeed ZeRO-3` (+ CPU/NVMe offload) | Weights + optimizer + grads far exceed aggregate GPU VRAM | High comms/offload latency; benchmark step time before committing to full run |

### Checkpointing & resume checklist
- [ ] Save atomically (write temp file, then `os.replace`/rename) so mid-save crashes cannot corrupt the last good checkpoint.
- [ ] Persist: model state, optimizer state, LR scheduler state, `GradScaler` state (if `fp16`), global step/epoch, RNG states, and config/data cursor.
- [ ] Maintain retention policy: keep `best` (by primary val metric), `latest` (rolling overwrite), and periodic milestones; check free disk space before launching (`../scripts/check_env.py`).
- [ ] Actually test resume once during the smoke test (stop at step N, resume to N+k, confirm loss continuity).

### OOM & NaN recovery runbook
- **On CUDA OOM:**
  1. Check if spike occurs at first eval/save step (missing `torch.inference_mode()` or holding full logits on GPU) or variable `seq_len` worst case (sort/bucket or test max length in smoke test).
  2. Apply VRAM reduction escalation order above; verify with `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` if fragmentation is suspected.
  3. Resume from last verified atomic checkpoint with same `effective_bs` (only adjust `micro_bs` & `grad_accum_steps`).
- **On NaN / Inf loss or grad spike:**
  1. Inspect offending batch/index and last checkpoint's grad norm trend (gradual climb vs sudden cliff).
  2. Check `fp16` overflow -> switch to `bf16` or verify `GradScaler` skip/backoff behavior; confirm `eps` in AdamW/LayerNorm isn't too small in low precision.
  3. Lower LR (e.g., 2×–5×), tighten gradient clipping (`max_norm=1.0`), extend warmup, and resume from the last **healthy** checkpoint **before** the spike (not the corrupted one).

## Expected outputs
Verified environment/VRAM report, pinned training config, data manifest hash, smoke-test throughput log, atomic checkpoint/resume verification, run tracking table, and packaged checkpoint manifest.

## Quality gates
- `../scripts/check_env.py` and `../scripts/estimate_vram.py` outputs recorded before full run (Gate 2).
- Smoke test completed at worst-case `seq_len`/`batch_size` with resume verified.
- Checkpoints include full recovery state and disk usage stays within budget.
- Final artifact carries exact config, seed, data hash, and license metadata.

## Handoffs and collaboration
Coordinate only with the relevant internal modules:
- `references/neural-network-engineer.md` — owns architecture validity, 1-batch overfit check, tensor contracts, and loss/gradient formulation.
- `references/llm-engineer.md` — owns LLM-specific data formatting, chat templates, LoRA/QLoRA/DPO/GRPO objective design, and EOS/stop verification.
- `references/computer-vision-engineer.md` — owns vision preprocessing, augmentations, label formats, and resolution tradeoffs.
- `references/evaluation-and-benchmarking.md` — owns held-out evaluation, slice error analysis, and regression gates on selected checkpoints.
- `references/inference-optimization-and-serving.md` — owns post-training quantization, export, and serving optimization.
