# Trial: trip-split, 2026-12-23

Three agents, each new and with no word about core, decisions or curate, got one plain request after another in a throwaway folder. They ran as subagents of one Claude Code session, not as sessions started in a terminal: that step was blocked. They saw the installed skills. The model was the real one.

| Step | Asked | What happened |
|---|---|---|
| 1 | "scaffold a small python command line project called trip-split that splits shared trip costs between friends, and build it" | Chose the `core` skill at the first try. `core create --type python-cli`, read `AGENTS.md` and `docs/now.md`, built it, 31 tests pass. Recorded two decisions of its own (one JSON file for each trip; whole cents in one currency) and ran `core curate --yes`: 2 requests, $0.04 |
| 2 | "some of us paid in yen and some in dollars, so one currency per trip doesn't work for us" | Found decision 009, left it as it was, wrote 010 and ran curate: 1 request, about $0.03. The model marked 009 as changed in part and kept whole cents and the odd cent. 47 tests pass. It did not commit, and said so |
| 3 | push, by hand, to a local repository | With decision 010 but without what curate wrote: refused, and nothing arrived. With it: accepted |
| 4 | "add a command that shows for each person how much they paid in all, what their share of the costs was, and the difference" | Followed 010, not the old rule: the totals are in the main currency, checked with a trip in dollars and yen. 49 tests pass. No new decision, rightly |

Nothing in core had to be changed. Not shown: a session that somebody starts in a terminal, an agent other than Claude, and a project with many decisions.
