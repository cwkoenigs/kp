---
status: accepted
kind: architecture
date: 2026-03-02
---

# 14. Sounders under the berths measure the water

## Context

The bottom of the harbor moves. After the storms of last winter there was a bank of sand along the inner quay that no chart showed. Two boats sat on it in March. Nobody was hurt, but one of them lost its rudder and the insurer has asked what we knew. The honest answer was that the official chart is drawn anew every six years, that ours was from the fourth year, and that the program had offered the berth because the chart said 2.6 metres when there were 1.9.

Dredging is planned, but it only moves the problem. The harbor needs to know how much water there is today.

The program already does the sum for each boat. What it lacks is a true number to put in.

## Options considered

### Option 1: a larger margin

We could ask for a full metre under the keel instead of half a metre. This needs no equipment and could be done this afternoon. It would close 14 berths for boats with a draught of 2 metres, although 11 of them have more than enough water. And on the inner quay it would still not have been enough: the chart was wrong by 70 centimetres in one winter, and it can be wrong by more.

### Option 2: measure by hand each month

Somebody rows along the quays with a lead line on the first of each month. It is cheap and has been done for centuries. It takes a day and a half, it is not done when the weather is bad, and bad weather is when the sand moves. We found the notebooks of 1998 in the cupboard. They stop in the third month.

### Option 3: a survey boat twice a year

A company offers it for 3,800 euros each time. The maps are beautiful and exact. Between two surveys we would be where we are now.

### Option 4: fixed sounders

Small sounders on the bottom of the quay wall, one for every two berths, measure the depth every quarter of an hour. They are made for fish farms and cost 140 euros each. They send their number over a cable to the office.

### Option 5: a new database for the measurements

This came up together with option 4. 48 sounders make about 4,600 numbers a day. The supplier's example uses a database server that is made for measurements. Our SQLite file takes this without noticing: it is a million and a half rows a year, and we need only the last week in detail. A server would be one more thing that has to run, and it would answer no question that we have.

## Decision

We take option 4, with 48 sounders on the quays and none on the outer mole, which has more than five metres everywhere.

The measurements go in a table of the database that we have. Details older than seven days are reduced to the lowest value of each day.

The program shows the harbor master the depth of each berth now and the lowest of the last seven days. When a sounder has been silent for more than a day, its two berths are shown in yellow and the harbor master is told to have a look.

## Consequences

The sum has to be done with something, and there are now two numbers for each berth. We thought about using the lower one, which sounds careful. But the chart gives the depth at the lowest tide of all, reduced by the surveyors' own margin, and on the west quay it is 80 centimetres lower than anything that was measured since we have been measuring. Using the lower one would bring back what we want to be rid of. What counts for offering a berth is therefore the lowest measured value of the last seven days; the chart is used for the outer mole only, where nothing measures. The half metre under the keel stays as it is. It was never the half metre that was wrong.

The sounders have to be cleaned of weed twice a year. The harbor hand does that from the boat.

A sounder can be wrong, for example with a plastic bag over it. It then shows too little water and not too much, so a mistake costs us a berth for a day and not a keel.

The office can show the insurer, for each night, what was measured and what was offered.

## Validation

- Compare each sounder with a lead line when it is put in, and again after six months. More than ten centimetres of difference is a fault.
- Ask the program for a berth for a boat with 1.5 metres of draught where the lowest measured value is 1.9. It may not offer it.
- Cut the cable of one sounder. Its berths have to be yellow after a day.
