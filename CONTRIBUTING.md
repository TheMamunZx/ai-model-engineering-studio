# Contributing to AI Model Engineering Studio

Contributions are welcome. Keep changes minimal, accurate, stdlib-only (no external pip dependencies for repository scripts), and consistent with the single-master-skill architecture.

## Architecture Rules

- Expose **one** discoverable master skill: `ai-model-engineering-studio`.
- Place specialist playbooks strictly inside `.claude/skills/ai-model-engineering-studio/references/` and keep `.claude/skills/ai-model-engineering-studio/` and `.agents/skills/ai-model-engineering-studio/` at **100% file and SHA-256 parity**.
- Update `references/INDEX.md`, `CONSOLIDATION_MAP.md`, and `skill-manifest.json` whenever internal modules are added or removed.
- Never commit secrets, private credentials, licensed datasets, or personal data.

## Workflow & Verification

1. Edit source files under `.claude/skills/ai-model-engineering-studio/` (or root scripts/docs).
2. Mirror any skill changes identically to `.agents/skills/ai-model-engineering-studio/`.
3. Run both checks before opening a pull request:
   ```bash
   python scripts/validate_pack.py
   python -m unittest discover -s tests -v
   ```
4. Ensure all relative markdown links and `#anchor` slugs resolve cleanly.
5. Open a pull request describing the motivation, exact changes, and verification output.
