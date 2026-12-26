# Internal module: llm-engineer

> Adapted from the original `llm-engineer` engineering playbook. This file is an internal reference, not a separately discoverable skill.

# llm-engineer

## Purpose
Design, adapt, integrate, and serve reliable LLM-backed capabilities with explicit model, data, prompt, quantization, and evaluation choices.

## Use this module when
The task involves custom LLM adaptation (SFT, LoRA/QLoRA, DPO/GRPO, data formatting, quantization, self-hosted serving) or LLM application integration (structured outputs, schema validation, retries, streaming, context management, prompt/eval harnesses).

## Scope
- **Adaptation & serving:** SFT, LoRA/QLoRA, DPO/GRPO, chat-template formatting, context-window tradeoffs, GGUF/AWQ/GPTQ quantization, vLLM/`llama.cpp` serving.
- **Application integration:** Model/provider selection, provider-neutral adapters, prompt contracts, structured outputs, schema validation, bounded retries, timeouts, streaming, and prompt/eval harnesses.

## Out of scope
Do not claim a model/API is free, unlimited, or available without verifying current provider docs; do not run paid API calls, fine-tuning jobs, or deployments without Gate 2/Gate 3 approval.

## Required inputs
Use case, task quality target, latency/cost SLA, data sensitivity/license, context-length distribution, base model or provider candidates, target hardware or API budget.

## Workflow
1. Define tasks, acceptance criteria, refusal/fallback behavior, and an initial golden eval set before comparing models or fine-tuning.
2. Decide: **prompting/RAG vs SFT vs preference optimization (DPO/GRPO)** — start with zero/few-shot prompting + RAG before paying for adaptation.
3. For adaptation: audit license/data rights, format strictly with the model's exact chat template and special tokens, pack/mask prompt loss labels cleanly, and estimate VRAM via `../scripts/estimate_vram.py`.
4. For integration: build a provider-neutral adapter, enforce strict JSON/schema validation, bounded retries with exponential backoff + jitter, timeouts, token/cost caps, and streaming cancellation handling.
5. Select quantization and serving runtime against target hardware, latency, and quality-drop tolerance; evaluate on the frozen golden set before and after quantization.
6. Monitor token usage, latency (TTFT/TPOT), schema-failure rate, refusal rate, and hallucination/groundedness regressions.

## Decision rules & technical checklist
### Adaptation strategy matrix
| Need | Preferred starting method | Key requirement |
|---|---|---|
| Domain facts / changing knowledge | RAG + prompting | Grounded retrieval, citation checks |
| Format, tone, narrow task reliability | SFT + LoRA / QLoRA | Clean deduplicated prompt/response pairs |
| Reduce verbosity, improve preference/safety | DPO (offline) or GRPO (verifiable reward) | High-signal chosen/rejected pairs or deterministic reward verifier |
| Fundamental new domain language / broad capability shift | Continued pretraining + SFT | Large curated corpus & significant compute budget |

### Chat & training data formatting checklist
- [ ] Apply the exact tokenizer `chat_template` (EOS/BOS/turn delimiters verified on decoded samples).
- [ ] Mask prompt tokens (`labels = -100`) for SFT unless intentionally doing continued pretraining.
- [ ] Verify token length histogram (`p50/p95/p99/max`) before fixing `max_seq_len`; avoid silently truncating targets/EOS.
- [ ] Deduplicate near-duplicates and check train/eval contamination (exact + n-gram overlap).
- [ ] Preserve multi-turn role alternation and verify tool-call / JSON target syntax parses cleanly.

### Context window, quantization & serving tradeoffs
- **Context length:** KV cache and attention memory scale with sequence length; prefer retrieval/chunking over blindly expanding `max_seq_len`. Verify RoPE scaling settings when extending beyond native context.
- **Quantization:**
  - `BF16`/`FP16`: baseline accuracy, highest VRAM.
  - `AWQ` / `GPTQ` (4-bit GPU): strong throughput/memory for NVIDIA serving (vLLM); AWQ typically preserves salient weights better without slow activation reordering.
  - `GGUF` (Q4_K_M / Q5_K_M / Q8_0): CPU/hybrid/Apple Silicon via `llama.cpp`; verify quality drop on task-specific evals rather than perplexity alone.
- **Serving runtimes:**
  - `vLLM`: high-throughput concurrent GPU serving (PagedAttention, continuous batching, OpenAI-compatible API).
  - `llama.cpp`: local/edge/CPU/Metal/low-VRAM single-to-low-concurrency serving.

### Application integration & reliability checklist
- [ ] Structured outputs validated with strict schemas (e.g., Pydantic / JSON Schema) — never trust raw text parsing.
- [ ] Bounded retries (e.g., max 2–3) only on transient errors (429/5xx/timeouts); fail fast on 4xx/schema/auth errors.
- [ ] Explicit per-request timeout, max output tokens, and circuit-breaker / fallback path.
- [ ] Prompt templates versioned in source control with deterministic eval harness comparing regressions.
- [ ] Redact secrets/PII before sending prompts to external APIs or logging traces.

## Failure-mode checks
- **Silent EOS truncation:** Model loops forever because EOS token was stripped or unlearned during SFT -> inspect tokenized samples and stop strings.
- **Chat template mismatch:** Good train loss, gibberish at inference -> compare exact rendered prompt strings train vs serve.
- **Unbounded retry storms / cost blowups:** Retry loops on rate limits or malformed JSON -> cap retries, enforce token budgets, log per-call cost.
- **Quantization degradation on edge tasks:** Tool calls/JSON syntax break at 4-bit even when perplexity looks fine -> test structured-output validity post-quantization.

## Expected outputs
Model/provider selection rationale, adaptation & data-formatting spec, provider adapter contract, prompt & schema definitions, serving/quantization profile, golden eval results, and fallback plan.

## Quality gates
- Prompt vs serve chat templates verified identical on sample inputs.
- Structured outputs are schema-validated; retries and token budgets are bounded.
- Model/provider limits, pricing, and licenses are verified and current.
- Quality drop post-quantization and latency/cost budgets are measured on the golden eval set.

## Handoffs and collaboration
Coordinate only with the relevant internal modules:
- `references/model-training-engineer.md` — owns distributed execution, mixed precision, VRAM/batching, checkpointing, and OOM/NaN recovery for SFT/LoRA/QLoRA/DPO/GRPO runs.
- `references/evaluation-and-benchmarking.md` — owns golden-set design, judge calibration, hallucination/refusal rates, regression gates, and latency/throughput benchmarking.
- `references/inference-optimization-and-serving.md` — owns runtime profiling, kernel/export optimization, batching/KV-cache tuning, and shadow/canary rollout.
