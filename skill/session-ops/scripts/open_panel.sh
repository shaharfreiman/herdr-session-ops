#!/usr/bin/env bash
set -euo pipefail

dry=0
if [[ "${1:-}" == "--dry" ]]; then
  dry=1
  shift
fi

if [[ $# -lt 2 || $# -gt 3 ]]; then
  echo "usage: open_panel.sh [--dry] <config path> <pane id> [right|down]" >&2
  exit 2
fi

config="$1"
pane="$2"
direction="${3:-right}"

if [[ "$direction" != "right" && "$direction" != "down" ]]; then
  echo "open_panel.sh: direction must be right or down, got $direction" >&2
  exit 2
fi

if [[ ! -f "$config" ]]; then
  echo "open_panel.sh: no config at $config" >&2
  exit 2
fi

if [[ "$config" != /* ]]; then
  config="$(cd "$(dirname "$config")" && pwd)/$(basename "$config")"
fi

payload="$(python3 -I -c 'import json, sys; print(json.dumps({"direction": sys.argv[3], "pane": sys.argv[2], "mod": "session-ops", "props": {"config": sys.argv[1]}}))' "$config" "$pane" "$direction")"

if [[ $dry -eq 1 ]]; then
  printf 'herdr-app do pane.split %q\n' "$payload"
  exit 0
fi

if ! reply="$(herdr-app do pane.split "$payload")"; then
  printf '%s\n' "$reply" >&2
  exit 1
fi
printf '%s' "$reply" | python3 -I -c 'import json, sys
r = json.load(sys.stdin)
if "pane" not in r:
    sys.stderr.write(json.dumps(r) + "\n")
    sys.exit(1)
print(r["pane"])'
