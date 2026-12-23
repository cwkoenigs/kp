# Decisions about kp-from-scratch

Read this only when kp-from-scratch has failed, or let something through.

## 1. The trial of kp is a saved command

- **When:** 2026-12-23
- **What happened:** kp was reported ready after one trial by hand in a temporary folder. It did one type, once, with the home folder of the Mac it was built on. The owner asked whether derp had been used. It had not.
- **Why it got through:** The suite tested the parts, so a trial of the whole looked like an extra, and nobody saw that it was lost with the chat.
- **Decision:** One command does the whole trial for every type in a space of its own, twice, and compares.
- **Caught by:** test: `test_with_no_options_it_sends_nothing`, `test_an_unchecked_push_that_goes_through_is_caught` and `test_a_file_written_again_with_the_same_words_is_caught`
