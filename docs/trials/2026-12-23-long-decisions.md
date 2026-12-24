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

## Results

**Not passed.** Every change was found, but there were five false alarms, and one is allowed. Two of them were about something that a rejected option was about too.

| | Whole texts, 20 decisions | One line first, the first 10 |
|---|---|---|
| Changes found | 25 of 25 | 13 of 13 |
| False alarms | 5 | 2 |
| Whole or in part as in the key | 21 of 21 | 10 of 10 |
| Cost | $0.61 | $0.48, and $0.32 with the whole texts for the same 10 |

All that was said only deep in the reasoning was found, and so were both changes of settings. No rejected option was taken for the decision.

The five, read by hand. The key was not changed afterwards.

- `rescue/f-learners` changes 004: **wrong.** A learner comes in addition to the three. Nothing of 004 was lost in what it says is left.
- `rescue/d-without-power` changes 008: **too careful.** People sign in on paper only while the tablet is dark. The reader of the key had been unsure here.
- `archive/g-parishes` changes 010: **too careful, arguable.** Some fragile pages in the parishes stay without a picture. The reader had been unsure here too.
- `archive/g-parishes` changes 006: **arguable, and I think the model is right.** Young pages of a parish are not in our reading room, and 006 says that this is where they can be seen. The key and the reader missed it.
- `harbor/c-meters` changes 004: **I think the model is right.** Nobody is on duty at night, so nobody enters an arrival by radio then. The key and the reader missed it.

With one line first, two of these five came again in the ten that were run: 010 and 004 of the harbor. 006 did not.

**Why one line first costs more here.** The long new text is sent twice. It would cost the same at roughly 60 standing decisions, worked out from these tokens and not measured.

**Money.** Both trials together $3.78 of $4.00: one line $1.43, the reader of the key $1.26, this one $0.61 and $0.48. The reader cost more than planned, so only ten were run with one line first.
The answers are in `docs/trials/answers/`.
