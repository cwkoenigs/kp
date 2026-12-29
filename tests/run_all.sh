#!/bin/sh
# Every test class at the same time.
cd "$(dirname "$0")" || exit 1
out=$(mktemp -d); bad=0
create="Files Rules Again.test_a_whole_project_is_left_as_it_is Again.test_a_first_run_that_was_cut_short_is_finished Again.test_what_a_person_added_to_the_environment_and_the_lock_stays Again.test_a_clone_gets_its_environment Repository Environment Install Real.test_base Real.test_analysis Real.test_ml Real.test_python_cli Real.test_python_package Real.test_streamlit_app"
for c in $create; do ( python3 test_create.py $c > "$out/$c" 2>&1; echo $? > "$out/$c.code" ) & done; wait
for c in $create; do [ "$(cat "$out/$c.code")" = 0 ] || { bad=1; cat "$out/$c"; }; echo "$c: $(grep '^Ran' "$out/$c"), $(tail -1 "$out/$c")"; done
python3 test_menu.py > "$out/menu" 2>&1 || { bad=1; cat "$out/menu"; }; echo "Menu: $(grep '^Ran' "$out/menu"), $(tail -1 "$out/menu")"
python3 test_get.py > "$out/get" 2>&1 || { bad=1; cat "$out/get"; }; echo "Get: $(grep '^Ran' "$out/get"), $(tail -1 "$out/get")"
python3 test_take_over.py > "$out/take" 2>&1 || { bad=1; cat "$out/take"; }; echo "Take over: $(grep '^Ran' "$out/take"), $(tail -1 "$out/take")"
python3 test_skills.py > "$out/skills" 2>&1 || { bad=1; cat "$out/skills"; }; echo "Skills: $(grep '^Ran' "$out/skills"), $(tail -1 "$out/skills")"
cd ../skills/kp-from-scratch/tests || exit 1           # on the last commit: a good kp passes, one broken on purpose does not
grep -o 'def test_[a-z_]*' test_from_scratch.py | cut -c5- | out="$out" xargs -P 5 -n 1 sh -c 'python3 -B -m unittest test_from_scratch.FromScratch.$0 > "$out/$0" 2>&1 || { cat "$out/$0"; exit 1; }; echo "from scratch: $0, OK"' || bad=1
exit $bad
