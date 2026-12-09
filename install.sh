#!/usr/bin/env sh
# hardfence POSIX installer — zero external dependencies, non-destructive merge.
# Usage:
#   sh install.sh --skills all --client auto --scope user
#   curl -fsSL https://raw.githubusercontent.com/<owner>/hardfence/main/install.sh | sh -s -- --skills token-autopsy,slop-gate

set -eu

SKILLS="all"
CLIENT="auto"
SCOPE="user"
REPO_URL="${HARDFENCE_REPO_URL:-https://github.com/mikaozhao-dot/hardfence.git}"
INSTALL_DIR="${HARDFENCE_HOME:-$HOME/.hardfence}/repo"

while [ "$#" -gt 0 ]; do
  case "$1" in
    --skills) SKILLS="$2"; shift 2 ;;
    --client) CLIENT="$2"; shift 2 ;;
    --scope)  SCOPE="$2"; shift 2 ;;
    -h|--help)
      echo "Usage: install.sh [--skills all|slug1,slug2] [--client auto|claude,cursor,codex,antigravity] [--scope user|project]"
      exit 0
      ;;
    *) shift ;;
  esac
done

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 (>= 3.11) is required to run hardfence." >&2
  exit 1
fi

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" 2>/dev/null && pwd || true)"
if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/install.py" ]; then
  TARGET_DIR="$SCRIPT_DIR"
else
  mkdir -p "$(dirname "$INSTALL_DIR")"
  if [ -d "$INSTALL_DIR/.git" ]; then
    git -C "$INSTALL_DIR" pull --ff-only >/dev/null 2>&1 || true
  else
    git clone --depth 1 "$REPO_URL" "$INSTALL_DIR"
  fi
  TARGET_DIR="$INSTALL_DIR"
fi

exec python3 "$TARGET_DIR/install.py" add "$SKILLS" --client "$CLIENT" --scope "$SCOPE"
