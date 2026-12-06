#!/bin/sh
set -e
here=$(cd "$(dirname "$0")" && pwd)
app=${HERDR_APP_HOME:-$HOME/.config/herdr-app}
skills="$HOME/.claude/skills"
mods="session-ops session-ops-ask session-ops-room"

usage() {
  cat <<USAGE
usage: ./install.sh [--link] [--force]

Installs the session-ops mods ($mods) into $app/mods
and the session-ops skill into $skills/session-ops.

  --link   symlink to this checkout instead of copying (for working on it; run npm run reload after edits)
  --force  replace an existing install that differs from this checkout
USAGE
}

link=false
force=false
for arg in "$@"; do
  case "$arg" in
    --link) link=true ;;
    --force) force=true ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
done

command -v herdr-app >/dev/null || { echo "herdr-app not found: install Herdr first" >&2; exit 1; }

same() {
  [ -L "$2" ] && [ "$(readlink "$2")" = "$1" ] && return 0
  ! $link && [ ! -L "$2" ] && diff -rq -x jsconfig.json -x gpui-kit.d.ts -x .DS_Store -x __pycache__ -x .superpowers "$1" "$2" >/dev/null 2>&1
}

place() {
  src="$1"; dst="$2"
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    if ! $force && same "$src" "$dst"; then echo "already installed: $dst"; return 0; fi
    rm -rf "$dst"
  fi
  mkdir -p "$(dirname "$dst")"
  if $link; then
    ln -s "$src" "$dst"
  else
    cp -R "$src" "$dst"
    find "$dst" \( -name __pycache__ -o -name .superpowers \) -prune -exec rm -rf {} +
  fi
  echo "installed: $dst"
}

for m in $mods; do
  dst="$app/mods/$m"
  [ -e "$dst" ] || [ -L "$dst" ] || continue
  same "$here/mods/$m" "$dst" || $force || { echo "$dst exists and differs from this checkout; rerun with --force to replace it" >&2; exit 1; }
done
dst="$skills/session-ops"
if [ -e "$dst" ] || [ -L "$dst" ]; then
  same "$here/skill/session-ops" "$dst" || $force || { echo "$dst exists and differs from this checkout; rerun with --force to replace it" >&2; exit 1; }
fi

for m in $mods; do place "$here/mods/$m" "$app/mods/$m"; done
place "$here/skill/session-ops" "$skills/session-ops"
chmod +x "$skills/session-ops/scripts/"*.sh
for m in $mods; do herdr-app check "$app/mods/$m"; done
echo "Done. In the Claude Code session you want to monitor, say: set up session-ops for this session"
