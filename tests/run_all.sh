#!/bin/sh
# Every test class at the same time, then the check that each fix is seen by its tests.
cd "$(dirname "$0")" || exit 1
out=$(mktemp -d); bad=0
for c in Marks Requests Proposed Late Undo Branches Command Anything; do ( python3 test_curate.py $c > "$out/$c" 2>&1; echo $? > "$out/$c.code" ) & done; wait
for c in Marks Requests Proposed Late Undo Branches Command Anything; do [ "$(cat "$out/$c.code")" = 0 ] || { bad=1; cat "$out/$c"; }; echo "$c: $(grep '^Ran' "$out/$c"), $(tail -1 "$out/$c")"; done
python3 without_the_fix.py || bad=1
exit $bad
