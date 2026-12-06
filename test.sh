#!/bin/sh
mod="$(cd "$(dirname "$0")" && pwd)/mods/session-ops"
cd "$mod" || exit 1
status=0
run() {
  name="$1"; shift
  if out=$("$@" 2>&1); then
    echo "PASS $name: $(printf '%s\n' "$out" | grep -v '^$' | tail -1)"
  else
    printf '%s\n' "$out"
    echo "FAIL $name"
    status=1
  fi
}
for f in tests/*.mjs; do run "$f" node "$f" "$mod"; done
run "python unittest" python3 -m unittest discover -s tests -p 'test_*.py'
run "check_panel" python3 tests/check_panel.py
exit $status
