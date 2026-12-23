#!/bin/sh
# Every test class at the same time, then the check that each fix is seen by its tests.
cd "$(dirname "$0")" || exit 1
out=$(mktemp -d); bad=0
curate="Marks Requests Proposed Late Undo Branches Command Cost Anything"
create="Files Repository Pushed Environment Install Reviewed Real.test_base Real.test_analysis Real.test_ml Real.test_python_cli Real.test_python_package Real.test_streamlit_app"
for c in $curate; do ( python3 test_curate.py $c > "$out/$c" 2>&1; echo $? > "$out/$c.code" ) & done; wait
for c in $create; do ( python3 test_create.py $c > "$out/$c" 2>&1; echo $? > "$out/$c.code" ) & done; wait
for c in $curate $create; do [ "$(cat "$out/$c.code")" = 0 ] || { bad=1; cat "$out/$c"; }; echo "$c: $(grep '^Ran' "$out/$c"), $(tail -1 "$out/$c")"; done
python3 without_the_fix.py || bad=1
cd ../skills/core-from-scratch/tests || exit 1           # on the last commit: a good core passes, one broken on purpose does not
grep -o 'def test_[a-z_]*' test_from_scratch.py | cut -c5- | xargs -P 5 -I% sh -c "python3 -B -m unittest test_from_scratch.FromScratch.% > '$out/%' 2>&1 || { cat '$out/%'; exit 1; }; echo 'from scratch: %, OK'" || bad=1
exit $bad
