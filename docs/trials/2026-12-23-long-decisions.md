# Trial: long architecture decisions, 2026-12-23

Written before anything was sent. The results are below the plan.

## Plan

**Question.** The original test had short decisions, with no options in them. Does kp find what a long architecture decision changes, and leave alone what it only considered?

**Items.** `tests/trials/long/`: three made-up projects with 12 or 13 decisions that stand, some of them settings, and 20 new architecture decisions of about 600 to 1,500 words, each with options that were rejected. Each new one is checked alone against the same standing decisions, so one wrong answer spoils no other. Among them: changes that are said only deep in the reasoning, changes to a part, knock-ons, rejected options that say the opposite of a standing decision, and four that change nothing.

**The key** is in `key.json` of each project. It is fixed before the run. A subagent that sees the texts and not the key or the reasoning works out its own first, and every difference is settled by the texts before anything is sent.

**Way.** What kp does today: the whole texts, one request for each. When money is left, the same 20 with one line for each decision first.

**Pass.** At most one change is missed, at most one false alarm, and no false alarm because of a rejected option.

**Limit.** $4.00 at list price together with the one-line trial. The subagent counts too.

**What 20 cannot show.** It finds a big fault, not a small one. I wrote the texts and the key, so they are what I think is hard.

## The key, checked before the run

A subagent read the texts without the key and found the same 25 changes, and no other. It was unsure about four more. For two of them, 004 and 006 in `harbor/g-north-pier`, the text was unclear, and it now says that radio calls and payment stay in the office. The other two are not changes, as it also thought: `archive/g-parishes` with 010, and `rescue/d-without-power` with 008.
