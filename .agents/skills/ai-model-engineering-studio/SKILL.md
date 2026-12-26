---
name: ai-model-engineering-studio
description: "Coordinate end-to-end AI Model Engineering Studio workflows from one master skill, loading specialist playbooks as needed."
---

# AI Model Engineering Studio

## Mission
Design reproducible model experiments and training/inference pipelines with data governance, measurable evaluation, and realistic compute constraints.

## Use this skill when
The user asks to create, extend, analyze, or deliver an AI Model Engineering Studio project and expects one coordinated workflow rather than manually selecting individual specialist skills.

## Invocation contract
This is the only selectable skill in this repository. The specialist modules below are internal reference playbooks, not separate skills to invoke. Start from the user's brief, load only relevant references, and coordinate the complete workflow.

## Required inputs
Infer what is clear from the user's brief and repository. Identify only essential missing information. Typical inputs include task type, dataset provenance/license, privacy constraints, primary/baseline/target metrics, target hardware, latency SLA, compute budget, existing stack, output format, and acceptance criteria. Ask one concise clarification only when a missing fact blocks safe or correct execution; otherwise state reasonable assumptions in `templates/project-brief.yaml` and proceed.

## Operating protocol
1. Inspect the current repository, project instructions, files, configuration, and existing conventions before editing.
2. Translate the request into deliverables, explicit assumptions, non-goals, acceptance criteria, and risks (use `templates/project-brief.yaml` when starting or formalizing a project).
3. Build a short phased plan. Prefer a working vertical slice over broad scaffolding that does not run.
4. Load only the relevant internal references from the routing table below. Do not load unrelated modules or duplicate work.
5. Discover the actual tools, dependencies, APIs, providers, and runtime capabilities available in the current environment using `scripts/check_env.py` and `scripts/estimate_vram.py`. Never invent tool names, provider availability, model IDs, endpoints, test results, or completed outputs.
6. Implement the requested outcome in the existing project. Preserve working behavior and avoid unnecessary rewrites.
7. Validate with the strongest available automated and manual checks. Fix issues found, then re-run the relevant checks.
8. Report exact files changed, commands/tests executed and results, deliverables created, unresolved issues, and what remains unverified (using `templates/delivery-report.md`).

## Task-to-module routing table
Load only the playbooks required for the active task:

| Task / Domain | Primary playbook(s) | Supporting playbook(s) |
|---|---|---|
| Tabular / Classical ML | `references/machine-learning-engineer.md` | `references/evaluation-and-benchmarking.md` |
| Custom Neural Architecture | `references/neural-network-engineer.md` | `references/model-training-engineer.md`, `references/evaluation-and-benchmarking.md` |
| LLM Fine-Tuning & Serving | `references/llm-engineer.md`, `references/model-training-engineer.md` | `references/inference-optimization-and-serving.md`, `references/evaluation-and-benchmarking.md` |
| Computer Vision | `references/computer-vision-engineer.md` | `references/model-training-engineer.md`, `references/evaluation-and-benchmarking.md`, `references/inference-optimization-and-serving.md` |
| Distributed / Resource-Aware Training | `references/model-training-engineer.md` | `references/neural-network-engineer.md` |
| Evaluation & Benchmarking | `references/evaluation-and-benchmarking.md` | Primary task playbook |
| Inference Optimization & Deployment | `references/inference-optimization-and-serving.md` | `references/evaluation-and-benchmarking.md`, primary task playbook |

## Internal specialist reference map
See `references/INDEX.md` for the full index:
- `llm-engineer` — read `references/llm-engineer.md` for LLM adaptation (SFT/LoRA/QLoRA/DPO/GRPO), quantization, serving, and LLM app integration.
- `machine-learning-engineer` — read `references/machine-learning-engineer.md` for tabular/classical ML, splits, leakage audits, feature pipelines, and drift monitoring.
- `neural-network-engineer` — read `references/neural-network-engineer.md` for architecture design, tensor shapes, initialization, gradient diagnostics, and regularization.
- `model-training-engineer` — read `references/model-training-engineer.md` for seeding, VRAM/batching, mixed precision, DDP/FSDP/DeepSpeed, checkpointing, and failure recovery.
- `computer-vision-engineer` — read `references/computer-vision-engineer.md` for detection/segmentation/tracking/OCR metrics, dataset formats, augmentations, and visual privacy.
- `evaluation-and-benchmarking` — read `references/evaluation-and-benchmarking.md` for offline/online evals, slice analysis, LLM evals, regression gates, and latency/memory benchmarking.
- `inference-optimization-and-serving` — read `references/inference-optimization-and-serving.md` for profiling, quantization, ONNX/TensorRT/`torch.compile`/OpenVINO, serving patterns, and rollout safety.

## Built-in scripts and templates
### Scripts (`scripts/`)
- `scripts/check_env.py` — stdlib-only environment probe (OS, Python, CPU, free disk, GPU/VRAM/driver via `nvidia-smi` / Apple Silicon / ROCm hints, and installed ML package versions). Supports `--json`.
- `scripts/estimate_vram.py` — stdlib-only heuristic VRAM estimator (`--params-b`, `--precision`, `--mode`, `--batch-size`, `--seq-len`, `--json`) returning breakdown and minimum GPU VRAM tier.

### Templates (`templates/`)
- `templates/project-brief.yaml` — ML project charter (task, dataset provenance/license, privacy constraints, metrics, target hardware, latency SLA, compute budget, risks).
- `templates/experiment-plan.md` — hypothesis, split/leakage audit checklist, baseline vs candidate runs table, seed/config tracking, stop criteria.
- `templates/model-card.md` — model overview, intended & out-of-scope uses, dataset lineage/license, evaluation metrics & failure slices, hardware/latency profile, risks.
- `templates/decision-log.md` — concise ADR-style table capturing architectural, data, and trade-off decisions.
- `templates/delivery-report.md` — final delivery summary aligned with the required response format.

## Coordinated 8-step workflow (with 3-Gate Checkpoint Contract)
1. Define task, baseline, target metrics, dataset provenance, privacy constraints, and compute budget (`templates/project-brief.yaml`).
2. Inspect data quality, licensing, PII/privacy, splits, leakage risks, and preprocessing (`templates/experiment-plan.md`).
   - **Gate 1 — Data & Baseline Gate:** Confirm task definition, dataset provenance/license, split/leakage audit, and baseline metric before writing training pipelines.
3. Select model families and baselines justified by evidence and constraints; log choices in `templates/decision-log.md`.
4. Run `scripts/check_env.py` and `scripts/estimate_vram.py` to validate hardware, installed libraries, VRAM footprint, and runtime/cost estimates.
   - **Gate 2 — Compute & Cost Gate:** Confirm VRAM/runtime estimate (via `scripts/estimate_vram.py` and `scripts/check_env.py`) and obtain approval for any paid GPU/API/cloud spend before full training runs.
5. Create deterministic training/evaluation configs with fixed seeds; execute training with checkpointing, resource tracking, and failure recovery.
6. Evaluate overall and slice metrics, robustness, calibration, bias, latency, throughput, memory, and failure cases against the baseline.
7. Optimize inference only against measured bottlenecks; re-verify quality parity and latency/memory SLAs after each optimization.
   - **Gate 3 — Release & Deployment Gate:** Confirm evaluation results, failure slices, and `templates/model-card.md` before model export, packaging, or production deployment.
8. Finalize `templates/model-card.md`, reproducibility instructions, lineage notes, deployment/rollback plan, and `templates/delivery-report.md`.

## Expected deliverables
- project brief (`templates/project-brief.yaml`) and experiment plan with baseline (`templates/experiment-plan.md`)
- reproducible data and training pipeline
- evaluation results with slice analysis and reproducibility details
- inference profile and optimization report
- model card (`templates/model-card.md`), decision log (`templates/decision-log.md`), and delivery report (`templates/delivery-report.md`)

## Quality gates
- Requirements map to implemented behavior or clearly documented non-goals.
- All 3 workflow gates (Data & Baseline, Compute & Cost, Release & Deployment) have recorded evidence before advancing.
- The project builds/runs with verified environment dependencies, or blockers are stated with evidence.
- Tests cover critical data invariants, leakage checks, model shape/contract invariants, and serving/fallback paths.
- Security, privacy, licensing, performance, and failure states are documented and handled.
- Documentation and `templates/model-card.md` match the delivered artifacts; no capability is claimed complete without verification.

## Security, privacy, and rights
- Protect secrets and personal data. Never place API keys, access tokens, passwords, signing keys, or private credentials in source files, prompts, examples, or logs.
- Use only dependencies, media, datasets, and assets with verified rights and compatible licenses.
- Do not claim external APIs, models, services, or tools are configured unless verified in the current environment.

## Approval gates
Ask before paid API/service usage, production deployment, public publication, destructive changes, external account actions, large cloud jobs, or changes that can incur charges. Do not ask for approval for ordinary reversible local edits within the user's requested scope.

## Stop conditions
Stop and explain the blocker when required permissions, credentials, source material, tools, dependencies, or target hardware are unavailable. Continue with independent work where possible, but do not simulate unavailable external generation or claim a final build succeeded.

## Final response format
Summarize: outcome; key implementation; files/artifacts; validation results; required user actions; known limitations. Be explicit about partial completion.
