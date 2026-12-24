---
status: accepted
kind: architecture
date: 2026-03-02
---

# 13. When the program is not there

## Context

On 11 February the power was off in the whole quarter from four in the afternoon until past midnight. The truck and the radio worked, as they have their own batteries. The rota did not. Nobody at the station knew who was coming at seven, who had the phone, or whom to call when the third person did not turn up. In the end somebody found an old message with half of the names.

Our server is in the cellar of the station and is as reliable as the socket that it is plugged into. In two years it was away four times, for between one and nine hours. It is not much, but it is likely to be on the day on which everything else goes wrong too.

What do we need in such an hour? We asked the people who were there. The answer was short: who is on the next three shifts, their phone numbers, who may drive, and a way to write down who came.

## Options considered

### Option 1: move the program into a data centre

A provider runs the server, with two power lines and a generator. It would hardly ever be away. But on that evening the line of the station was dead as well, and so was the mobile mast on the roof across the street after its battery ran out. A server that nobody can reach is not much better than one that is off. It would also cost 40 euros a month, while our own was a gift and does its work. It stays in the cellar.

### Option 2: a second server

It would stand in the same cellar and be on the same socket. At another station it would need somebody there who looks after it.

### Option 3: the rota in a chat group

Each evening the program could post the next day in the group. The phone numbers of 58 people would be on the phones of 58 people for good, and the group is run by a company that we have no contract with. Several people have left it for this reason. Our messages go out as text messages, and that is how it stays.

### Option 4: batteries

A battery for the server, the tablet and the small box for the network costs 480 euros and lasts about four hours. That covers three of the four times.

### Option 5: paper

A sheet of paper has never been away.

## Decision

We do both 4 and 5.

The server, the tablet and the network box get a battery. When it is down to a quarter, the server ends its work in order and switches itself off, so that nothing is damaged.

Every evening at 18:30 the printer at the station prints one page: the crews of the next three days with their phone numbers, who may drive, and empty lines for names and times. It also prints when somebody changes one of the next three shifts, and the new page says what changed. The page hangs on a clip beside the tablet. The old one goes in the shredder.

When the tablet is dark, people write their name and the time on the page. The next day somebody types it in.

## Consequences

The printer gets a place in the cupboard and its own box of paper. Toner is on the monthly shopping list now.

There are phone numbers on a sheet of paper in a room to which only the crews have access. We think that this is right for its purpose. A page is never older than a day.

For a few hours there may be two truths, the one on the paper and the one in the program. The paper counts for as long as the program is not there, and the program again as soon as somebody has typed in what was written.

Everything else stays as it is: how people put themselves down, how they sign in on normal days, how messages and calendars are sent, and what the program does with the hours. The paper is a copy, not a second way of working.

## Validation

- Pull the plug of the cellar on a Saturday morning without telling the crew. They should find the page, and at the end of the day the program should know who was there.
- Let the battery run down once and start everything again. Nothing may be missing.
- Look at the clip once a month. The page has to be from the evening before.
