#!/usr/bin/env python3
"""Validate single-master-skill package structure, parity, manifest, links, and handoffs."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
MASTER = "ai-model-engineering-studio"
EXPECTED = [
    "llm-engineer.md",
    "neural-network-engineer.md",
    "machine-learning-engineer.md",
    "model-training-engineer.md",
    "computer-vision-engineer.md",
    "evaluation-and-benchmarking.md",
    "inference-optimization-and-serving.md",
]
ROOT_MD_FILES = [
    "README.md",
    "README_BN.md",
    "AGENTS.md",
    "CONSOLIDATION_MAP.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "SECURITY.md",
]

SECRET_PATTERNS = [
    r"(?i)sk-[A-Za-z0-9]{20,}",
    r"(?i)gh[pousr]_[A-Za-z0-9]{20,}",
    r"(?i)AKIA[0-9A-Z]{16}",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _tree_hashes(base: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for p in sorted(base.rglob("*")):
        if p.is_file():
            rel = p.relative_to(base).as_posix()
            result[rel] = _sha256(p)
    return result


def _strip_fenced_code(text: str) -> str:
    out_lines: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        m = re.match(r"^\s*([`~]{3,})", line)
        if m:
            marker = m.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
            continue
        if not in_fence:
            out_lines.append(line)
    return "\n".join(out_lines)


def _slugify_heading(raw: str) -> str:
    # Strip markdown links [text](url) -> text
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", raw)
    # Strip inline code backticks and HTML tags
    s = s.replace("`", "")
    s = re.sub(r"<[^>]+>", "", s)
    # Strip emphasis markers (*, ~) while keeping word chars (including Unicode) and hyphens/spaces
    s = s.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"\s", "-", s)
    return s


def _collect_heading_slugs(md_path: Path, cache: dict[Path, set[str]]) -> set[str]:
    resolved = md_path.resolve()
    if resolved in cache:
        return cache[resolved]
    slugs: set[str] = set()
    counts: dict[str, int] = {}
    text = _strip_fenced_code(resolved.read_text(encoding="utf-8"))
    for line in text.splitlines():
        m = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if not m:
            continue
        base_slug = _slugify_heading(m.group(1))
        if not base_slug:
            continue
        n = counts.get(base_slug, 0)
        counts[base_slug] = n + 1
        slug = base_slug if n == 0 else f"{base_slug}-{n}"
        slugs.add(slug)
    cache[resolved] = slugs
    return slugs


def _check_markdown_links(errors: list[str], base: Path) -> None:
    targets: list[Path] = []
    for name in ROOT_MD_FILES:
        p = ROOT / name
        if p.is_file():
            targets.append(p)
        else:
            errors.append(f"Missing root markdown file: {name}")
    for p in sorted(base.rglob("*.md")):
        targets.append(p)

    slug_cache: dict[Path, set[str]] = {}
    link_re = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")

    for md_file in targets:
        rel_src = md_file.relative_to(ROOT).as_posix()
        text = _strip_fenced_code(md_file.read_text(encoding="utf-8"))
        # Strip inline code spans so bracket/paren syntax in code is ignored
        text_no_inline = re.sub(r"`[^`]*`", "", text)
        for match in link_re.finditer(text_no_inline):
            raw_target = match.group(1).strip()
            # Drop optional link title: path "title" or path 'title'
            if raw_target.startswith("<") and ">" in raw_target:
                target = raw_target[1 : raw_target.index(">")].strip()
            else:
                target = raw_target.split()[0].strip()

            lower = target.lower()
            if lower.startswith(("http://", "https://", "mailto:", "tel:")):
                continue

            if "#" in target:
                path_part, anchor_part = target.split("#", 1)
                anchor_part = unquote(anchor_part).lower()
            else:
                path_part, anchor_part = target, None

            path_part = unquote(path_part)
            dest = (md_file.parent / path_part).resolve() if path_part else md_file.resolve()

            if path_part and not dest.exists():
                errors.append(f"Broken link in {rel_src}: {raw_target}")
                continue

            if anchor_part is not None:
                if not anchor_part:
                    errors.append(f"Empty anchor link in {rel_src}: {raw_target}")
                    continue
                if dest.is_file() and dest.suffix.lower() == ".md":
                    slugs = _collect_heading_slugs(dest, slug_cache)
                    if anchor_part not in slugs:
                        errors.append(
                            f"Broken anchor in {rel_src}: {raw_target} (slug '{anchor_part}' not found in {dest.relative_to(ROOT).as_posix()})"
                        )


def _check_handoffs(errors: list[str], refs_dir: Path) -> None:
    actual_md = {p.name for p in refs_dir.glob("*.md")}
    section_re = re.compile(r"^##\s+Handoffs and collaboration\s*$", re.IGNORECASE | re.MULTILINE)
    next_heading_re = re.compile(r"^##\s+", re.MULTILINE)
    md_ref_re = re.compile(r"(?:references/)?([A-Za-z0-9_.-]+\.md)\b")

    for ref_file in sorted(refs_dir.glob("*.md")):
        if ref_file.name == "INDEX.md":
            continue
        text = ref_file.read_text(encoding="utf-8")
        m = section_re.search(text)
        if not m:
            continue
        rest = text[m.end() :]
        end_m = next_heading_re.search(rest)
        section_body = rest[: end_m.start()] if end_m else rest
        for ref_match in md_ref_re.finditer(section_body):
            target_name = ref_match.group(1)
            if target_name not in actual_md:
                errors.append(
                    f"Phantom handoff reference in {ref_file.name}: {target_name} does not exist in references/"
                )


def main() -> int:
    claude_skills = ROOT / ".claude" / "skills"
    agents_skills = ROOT / ".agents" / "skills"
    base = claude_skills / MASTER
    agents_base = agents_skills / MASTER
    errors: list[str] = []

    # 1. Core structure and SKILL.md frontmatter
    if not (base / "SKILL.md").is_file():
        errors.append("Missing master SKILL.md")
    text = (base / "SKILL.md").read_text(encoding="utf-8") if (base / "SKILL.md").exists() else ""
    if not text.startswith("---\n") or f"name: {MASTER}" not in text[:500]:
        errors.append("Invalid or mismatched SKILL.md frontmatter")

    refs_dir = base / "references"
    for rel in EXPECTED:
        if not (refs_dir / rel).is_file():
            errors.append(f"Missing reference: {rel}")

    for d in ["scripts", "templates", "assets"]:
        if not (base / d).is_dir():
            errors.append(f"Missing directory: {d}")

    # 2. Single discoverable skill entry in both .claude/skills and .agents/skills
    claude_direct = sorted(p.name for p in claude_skills.iterdir() if p.is_dir()) if claude_skills.exists() else []
    agents_direct = sorted(p.name for p in agents_skills.iterdir() if p.is_dir()) if agents_skills.exists() else []
    if claude_direct != [MASTER]:
        errors.append(f"Expected exactly one discoverable skill in .claude/skills ({MASTER}), found {claude_direct}")
    if agents_direct != [MASTER]:
        errors.append(f"Expected exactly one discoverable skill in .agents/skills ({MASTER}), found {agents_direct}")

    # 3. Exact file-list and SHA-256 parity between .claude/ and .agents/
    if base.is_dir() and agents_base.is_dir():
        claude_hashes = _tree_hashes(base)
        agents_hashes = _tree_hashes(agents_base)
        if claude_hashes.keys() != agents_hashes.keys():
            only_claude = sorted(claude_hashes.keys() - agents_hashes.keys())
            only_agents = sorted(agents_hashes.keys() - claude_hashes.keys())
            if only_claude:
                errors.append(f"Files only in .claude mirror: {only_claude}")
            if only_agents:
                errors.append(f"Files only in .agents mirror: {only_agents}")
        for rel in sorted(claude_hashes.keys() & agents_hashes.keys()):
            if claude_hashes[rel] != agents_hashes[rel]:
                errors.append(f"SHA-256 mismatch between .claude and .agents for: {rel}")
    else:
        errors.append("Missing .claude or .agents skill mirror directory")

    # 4. skill-manifest.json consistency
    manifest_path = ROOT / "skill-manifest.json"
    if not manifest_path.is_file():
        errors.append("Missing skill-manifest.json")
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("master_skill") != MASTER:
            errors.append(f"Manifest master_skill mismatch: {manifest.get('master_skill')}")
        if manifest.get("discoverable_skills") != 1:
            errors.append(f"Manifest discoverable_skills must be 1, found {manifest.get('discoverable_skills')}")
        if manifest.get("module_count") != len(EXPECTED):
            errors.append(f"Manifest module_count must be {len(EXPECTED)}, found {manifest.get('module_count')}")
        actual_refs = sorted(p.name for p in refs_dir.glob("*.md")) if refs_dir.is_dir() else []
        manifest_refs = sorted(manifest.get("internal_modules", []))
        if manifest_refs != actual_refs:
            errors.append(
                f"Manifest internal_modules mismatch: manifest={manifest_refs}, actual={actual_refs}"
            )

    # 5. Markdown link & anchor integrity
    _check_markdown_links(errors, base)

    # 6. Phantom handoff checks
    if refs_dir.is_dir():
        _check_handoffs(errors, refs_dir)

    # 7. Basic secret heuristic
    for p in ROOT.rglob("*"):
        if p.is_file() and ".git" not in p.parts and p.suffix.lower() in {
            ".md",
            ".json",
            ".yaml",
            ".yml",
            ".py",
            ".sh",
            ".ps1",
            ".toml",
        }:
            try:
                data = p.read_text(encoding="utf-8")
            except Exception:
                continue
            for pat in SECRET_PATTERNS:
                if re.search(pat, data):
                    errors.append(f"Possible credential pattern in {p.relative_to(ROOT).as_posix()}")

    if errors:
        print("VALIDATION FAILED")
        for e in errors:
            print("-", e)
        return 1

    print("VALIDATION PASSED")
    print("Master skill:", MASTER)
    print("Internal references:", len(EXPECTED))
    print("Discoverable skill entries:", len(claude_direct))
    print("Mirror parity files:", len(_tree_hashes(base)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
