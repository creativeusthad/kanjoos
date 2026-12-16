#!/usr/bin/env bash
# kanjoos installer: copies the skill into the skills folder of every AI agent it finds.
#
#   curl -fsSL https://raw.githubusercontent.com/creativeusthad/kanjoos/main/install.sh | bash
#   bash install.sh --agent claude --agent codex
#   bash install.sh --all --dry-run
#   bash install.sh --uninstall
set -euo pipefail

REPO="creativeusthad/kanjoos"
REF="${KANJOOS_REF:-main}"
DRY=0
ALL=0
UNINSTALL=0
WANT=()

# agent name | folder that shows the agent is installed | skills folder
TARGETS=(
  "claude|$HOME/.claude|$HOME/.claude/skills"
  "codex|$HOME/.codex|$HOME/.codex/skills"
  "gemini|$HOME/.gemini|$HOME/.gemini/skills"
  "copilot|$HOME/.copilot|$HOME/.copilot/skills"
  "cursor|$HOME/.cursor|$HOME/.cursor/skills"
  "opencode|$HOME/.config/opencode|$HOME/.config/opencode/skills"
  "agents|$HOME/.agents|$HOME/.agents/skills"
)

usage() {
  cat <<'EOF'
kanjoos installer

Options:
  --agent NAME   install for one agent (repeatable): claude codex gemini copilot cursor opencode agents
  --all          install for every agent, even ones not detected
  --dry-run      show what would happen
  --uninstall    remove kanjoos from every skills folder
  -h, --help     this help
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --agent) [ $# -ge 2 ] || { echo "--agent needs a name" >&2; exit 1; }; WANT+=("$2"); shift 2 ;;
    --all) ALL=1; shift ;;
    --dry-run) DRY=1; shift ;;
    --uninstall) UNINSTALL=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown option: $1" >&2; usage >&2; exit 1 ;;
  esac
done

run() { if [ "$DRY" = 1 ]; then echo "  would run: $*"; else "$@"; fi; }

wanted() {
  local name="$1" marker="$2" w
  if [ ${#WANT[@]} -gt 0 ]; then
    for w in "${WANT[@]}"; do [ "$w" = "$name" ] && return 0; done
    return 1
  fi
  [ "$ALL" = 1 ] && return 0
  [ -d "$marker" ]
}

if [ ${#WANT[@]} -gt 0 ]; then
  for w in "${WANT[@]}"; do
    found=0
    for t in "${TARGETS[@]}"; do [ "${t%%|*}" = "$w" ] && found=1; done
    [ "$found" = 1 ] || { echo "unknown agent: $w" >&2; exit 1; }
  done
fi

if [ "$UNINSTALL" = 1 ]; then
  for t in "${TARGETS[@]}"; do
    IFS='|' read -r name marker dir <<<"$t"
    if [ -d "$dir/kanjoos" ]; then
      echo "removing $dir/kanjoos"
      run rm -rf "$dir/kanjoos"
    fi
  done
  echo "done"
  exit 0
fi

# Find the skill: use this checkout if we're inside one, otherwise download it.
SRC=""
HERE="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [ -n "$HERE" ] && [ -f "$HERE/skills/kanjoos/SKILL.md" ]; then
  SRC="$HERE/skills/kanjoos"
else
  TMP="$(mktemp -d)"
  trap 'rm -rf "$TMP"' EXIT
  echo "downloading $REPO@$REF"
  curl -fsSL "https://codeload.github.com/$REPO/tar.gz/$REF" | tar -xz -C "$TMP"
  SRC="$(find "$TMP" -path '*/skills/kanjoos/SKILL.md' -print -quit | xargs dirname)"
  [ -n "$SRC" ] || { echo "could not find skills/kanjoos in the download" >&2; exit 1; }
fi

count=0
for t in "${TARGETS[@]}"; do
  IFS='|' read -r name marker dir <<<"$t"
  wanted "$name" "$marker" || continue
  echo "installing for $name -> $dir/kanjoos"
  run mkdir -p "$dir"
  run rm -rf "$dir/kanjoos"
  run cp -R "$SRC" "$dir/kanjoos"
  count=$((count + 1))
done

if [ "$count" = 0 ]; then
  echo "No agents detected. Use --agent NAME or --all."
  exit 1
fi

cat <<'EOF'

kanjoos is installed. Restart your agent, then try: "kanjoos audit".

Claude apps (claude.ai, Desktop): upload kanjoos.skill from the GitHub release
in Customize > Skills. Any chat app: paste adapters/chat-instructions.txt
into your custom instructions.
EOF
