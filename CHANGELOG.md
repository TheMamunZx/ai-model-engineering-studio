# Changelog

## 1.0.0 - 2026-12-26

### Added
- **2 new internal specialist playbooks** (7 total):
  - `evaluation-and-benchmarking.md` (offline/online evals, slice error analysis, statistical confidence, LLM evals, regression gates, latency/throughput/memory benchmarking).
  - `inference-optimization-and-serving.md` (profile-first optimization, quantization tradeoffs, ONNX/TensorRT/`torch.compile`/OpenVINO, vLLM/Triton/FastAPI serving, SLA budgets, shadow/canary rollout).
- **2 zero-dependency stdlib helper scripts** inside the skill package:
  - `scripts/check_env.py` (OS, Python, CPU, disk, GPU/VRAM/driver hints, ML package inspection, `--json` support).
  - `scripts/estimate_vram.py` (heuristic VRAM breakdown, minimum GPU tier recommendation, input validation, `--json` support).
- **2 new ML templates** (5 total): `experiment-plan.md` and `model-card.md`.
- **Smoke test suite:** `tests/test_smoke.py` (`unittest`, stdlib only).
- **Cross-platform global installers:** `install-global-unix.sh` and `install-global-windows.ps1` (`claude|agents|all`).
- **GitHub Actions CI:** `.github/workflows/ci.yml` (Ubuntu + Windows matrix on Python 3.12).
- **License & community health files:** `LICENSE` (MIT), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue templates, and PR template.

### Changed
- Upgraded master `SKILL.md` with Task-to-Module Routing Table, explicit **3-Gate Checkpoint Contract**, script/template references, and copy fixes.
- Upgraded all 5 existing specialist playbooks with concrete technical checklists, decision matrices, and failure-mode checks; removed duplicated `## Operating rules` boilerplate and phantom collaborator references.
- Upgraded `project-brief.yaml`, `decision-log.md`, and `delivery-report.md` templates.
- Upgraded `scripts/validate_pack.py` to enforce `.claude/` ↔ `.agents/` SHA-256 parity, single-skill discovery in both roots, `skill-manifest.json` consistency, markdown link/anchor integrity, and zero phantom handoffs.
- Updated `references/INDEX.md`, `CONSOLIDATION_MAP.md`, `skill-manifest.json` (`module_count: 7`), `README.md`, and `README_BN.md`.
- Synchronized `.agents/skills/ai-model-engineering-studio/` to exact SHA-256 parity with `.claude/skills/ai-model-engineering-studio/`.

## 0.1.0
- Initial single-master-skill package.
- Added internal specialist reference playbooks.
- Added project brief, delivery report, decision log, and validator.
