# Decisions about kp

Read this only when kp has failed, or let something through. What kp is and why is in `docs/adr/`.

## 1. The push check reads the commits that go out

- **When:** 2026-12-23
- **What happened:** A reviewer moved an unchecked decision out of the folder, and the push that was refused before went through.
- **Why it got through:** The hook checked the folder as it was, and the tests only pushed what was in the folder.
- **Decision:** The hook reads from Git which commits go out, and checks each in a temporary copy.
- **Caught by:** test: `test_moving_the_file_away_does_not_help`

## 2. Ready is said when it was seen

- **When:** 2026-12-23
- **What happened:** With one of uv's variables set, the packages went to another project, and create said that `.venv` was ready.
- **Why it got through:** The exit code of uv was taken as proof.
- **Decision:** Variables that lead elsewhere are dropped, and the project's own Python has to start and find the package.
- **Caught by:** test: `test_an_environment_of_another_project_is_left_alone`

## 3. A first decision is checked when somebody read it

- **When:** 2026-12-23
- **What happened:** A template that contradicted itself gave a project that passed the check.
- **Why it got through:** The records were written with no evidence behind them.
- **Decision:** A review names the exact set that was read. After any change it no longer counts.
- **Caught by:** test: `test_a_contradiction_that_nobody_reviewed`

## 4. The cost is that of the whole run

- **When:** 2026-12-23
- **What happened:** After two requests, only the cost of the second was reported.
- **Why it got through:** The tests looked at runs of one request.
- **Decision:** Costs are added up, and what is unknown is not zero.
- **Caught by:** test: `test_two_requests_add_up`

## 5. The plain command spends nothing

- **When:** 2026-12-23
- **What happened:** `kp curate`, with no options, sent up to ten requests without asking. Held against derp, that fell short.
- **Why it got through:** kp was built before anyone read derp's rules.
- **Decision:** Whatever is sent needs a yes, typed or as `--yes`.
- **Caught by:** test: `test_with_no_options_it_sends_nothing`

## 6. The same create once more finishes the first

- **When:** 2026-12-23
- **What happened:** A create that was cut short could not be run again. It refused, and told the person to finish by hand.
- **Why it got through:** Refusing looked like the safe answer.
- **Decision:** A project notes its own type. For that very project, create does only what is missing. For any other folder it refuses.
- **Caught by:** test: `test_a_first_run_that_was_cut_short_is_finished` and `test_a_whole_project_is_left_as_it_is`

## 7. No, and could not tell, are two answers

- **When:** 2026-12-23
- **What happened:** A decision that was unchecked and a request that failed both ended with 1, so a schedule could not tell them apart. An answer that could not be used was not asked for again.
- **Why it got through:** The tests only looked for an exit code that was not 0.
- **Decision:** 1 is no and 2 is could not tell. One retry, and no more.
- **Caught by:** test: `test_one_retry_and_no_more` and `test_check_fails_on_a_merge_conflict_and_a_wrong_folder`

## 8. A refusal is told once, in plain words

- **When:** 2026-12-23
- **What happened:** On the owner's account `cortex exec` is refused. Curate would have asked twice for each decision and shown only the program's own words.
- **Why it got through:** The stand-ins only failed with made-up words.
- **Decision:** Known refusals stop the run at the first one, with what happened, what the program said and what to do.
- **Caught by:** test: `test_a_refusal_is_told_in_plain_words`

## 9. What somebody wrote by hand is shown, and what was not seen is not called checked

- **When:** 2026-12-23
- **What happened:** The owner said that agents would edit these files. Each way was tried. A fact in `docs/now.md` was gone after the next curate, an edited fingerprint counted as checked, and so did a decision in a file that was never read.
- **Why it got through:** The tests let only kp write these files, or expected its version to win.
- **Decision:** Each file has a seal. What does not fit it is shown and kept, and a record that does not fit it does not count.
- **Caught by:** test: the class `ByHand` in `tests/test_curate.py`

## 10. A conflict between two answers about the same words costs nothing

- **When:** 2026-12-23
- **What happened:** Two teammates checked the same decision on two branches. After the merge its record could not be read, and it had to be asked again.
- **Why it got through:** The tests merged branches with different decisions only.
- **Decision:** One of the answers is kept, the same one whoever merges, and curate says so.
- **Caught by:** test: `test_both_checked_the_same_words`

## 11. Setting up is no part of curate

- **When:** 2026-12-23
- **What happened:** The pointers for agents, and the notice that they differ, were built into curate. The owner said that installing and curating should be different things.
- **Why it got through:** Curate was the first place that needed them.
- **Decision:** `setup/` keeps the machine up to date, `command.py` calls it in one place, and curate has no part in it.
- **Caught by:** test: `test_curate_knows_nothing_of_the_skills`

## 12. The installer pointed to a retired command

On 2026-12-31, the installer still suggested `kp adopt` after the dispatcher removed it. The setup tests checked that kp worked but skipped the last line. Direct people to the menu on both first install and update. Restore also suggested a read-only status question to build a missing page after ds-skills #6. It now asks for setup. See `test_installer_recommends_the_menu` and `test_a_repository_made_some_other_way_takes_it_over`.

## 13. A marker could pass without a summary

On 2026-12-31 a higher number, or a marker change without a new claim, passed the hook. An edit to an existing decision also passed with the old page. The old test itself repaired a refusal by changing only the number.

Require the exact number and citations in the committed page, including all current-format decisions still in force or proposed. Compare the decisions at the last page update with the pushed tree. Have the agent check each statement against its sources. See `test_the_hook_refuses_a_page_that_is_behind`, `test_the_hook_checks_the_committed_sources_and_the_page_together` and `test_the_hook_checks_proposals_and_quoted_names`.

## 14. A push check that refused every push on a Mac

On 2026-12-31 the stronger hook passed all its tests on Linux and would have refused every push on macOS, where the whole team works: the awk of macOS takes no `/` in a character class and no line break in `-v`. Repaired, it still refused 15 of 38 real pages for their wording, though each was true.

Run the tests on macOS before a merge. Try a new check on pages that agents really wrote, not only on pages made for the test. Refuse what is wrong, never how it is worded. See `test_the_hook_refuses_no_page_for_its_words`.
