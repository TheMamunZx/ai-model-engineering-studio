# Security Policy

## Reporting a Vulnerability

Do **not** disclose security issues, leaked credentials, or exploitable vulnerabilities in public GitHub issues.

Please report vulnerabilities privately via GitHub **Security Advisories** (Security tab → *Report a vulnerability* on this repository) with:
- A clear description of the issue and affected file(s)
- Minimal reproduction steps or proof of concept
- Potential impact and any suggested remediation

We will acknowledge reports as soon as practical and coordinate a fix before public disclosure.

## ML, Dataset & Credential Hygiene

- Never commit API keys, access tokens, cloud credentials, or private keys (`validate_pack.py` runs basic secret-pattern heuristics, which do not replace dedicated secret scanners).
- Never commit datasets containing PII, PHI, or unauthorized copyrighted/licensed data.
- Verify licenses and provenance before using third-party weights, datasets, or code in training pipelines.
- Treat untrusted model checkpoints (e.g., unsafe `pickle` deserialization) and external prompts as untrusted inputs; prefer safe formats (e.g., `safetensors`) and strict schema validation for LLM outputs.
- Require explicit approval before paid GPU/API spend, destructive operations, or production deployments.
