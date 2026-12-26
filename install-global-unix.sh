#!/usr/bin/env bash
set -euo pipefail

# Global installer for AI Model Engineering Studio master skill.
# Usage: ./install-global-unix.sh [--target claude|agents|all]

TARGET="all"
SKILL_NAME="ai-model-engineering-studio"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_DIR="${SCRIPT_DIR}/.claude/skills/${SKILL_NAME}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      if [[ $# -lt 2 ]]; then
        echo "Error: --target requires one of: claude, agents, all" >&2
        exit 2
      fi
      TARGET="$2"
      shift 2
      ;;
    --target=*)
      TARGET="${1#*=}"
      shift
      ;;
    -h|--help)
      echo "Usage: $0 [--target claude|agents|all]"
      echo "Copies ${SKILL_NAME} to ~/.claude/skills/ and/or ~/.agents/skills/."
      exit 0
      ;;
    *)
      echo "Error: unknown argument '$1'. Use --target claude|agents|all." >&2
      exit 2
      ;;
  esac
done

case "${TARGET}" in
  claude|agents|all) ;;
  *)
    echo "Error: invalid --target '${TARGET}'. Expected: claude, agents, or all." >&2
    exit 2
    ;;
esac

if [[ ! -d "${SRC_DIR}" ]]; then
  echo "Error: source skill directory not found: ${SRC_DIR}" >&2
  exit 1
fi

install_to() {
  local dest_root="$1"
  local dest="${dest_root}/${SKILL_NAME}"
  mkdir -p "${dest_root}"
  rm -rf "${dest}"
  cp -R "${SRC_DIR}" "${dest}"
  echo "Installed ${SKILL_NAME} -> ${dest}"
}

if [[ "${TARGET}" == "claude" || "${TARGET}" == "all" ]]; then
  install_to "${HOME}/.claude/skills"
fi

if [[ "${TARGET}" == "agents" || "${TARGET}" == "all" ]]; then
  install_to "${HOME}/.agents/skills"
fi

echo "Done (target=${TARGET})."
