---
status: accepted
kind: architecture
date: 2026-03-02
---

# 14. What we know about people, and for how long

## Context

A skipper asked us in the autumn what we have stored about them. It took two people an afternoon to find out, and the answer was longer than anybody expected: every visit since the program was started, with a phone number that belonged to someone else by now. The skipper was friendly about it. The data protection officer of the district, whom we asked afterwards, was friendly too, but gave us until the summer to write down what we keep and why.

The officer's rule is simple. For each thing that we store about a person there has to be a purpose, and when the purpose is over the thing goes. "It might be useful one day" is not a purpose.

So we went through everything that the program stores and asked for each what it is for.

## Options considered

### Option 1: keep everything and write a better notice

A longer text on the wall is what most harbors have. It would be legal for some of it, and it is no work. It does not answer the officer's question, and it would not have helped us in that afternoon.

### Option 2: keep nothing after the boat has left

This is the cleanest. A visit would be deleted as soon as it is paid. We asked the insurer. Damage to the quay or to another boat is often noticed months later, sometimes years, and claims can be made for ten years. In 2021 we could show that a boat had been here on the night in question, and that saved the harbor 14,000 euros. Without names and dates we would have had nothing.

### Option 3: replace names by numbers

The program would store a number for each skipper and keep the key to it in the safe. It sounds modern. For 40 visits a day and one computer it is a lock with the key beside it.

### Option 4: a time for each thing

Each thing gets its own time, which follows from what it is for. The program deletes what is over by itself, each night, and writes down that it did so, without the name.

### Option 5: take the names off the screen in the office

It was suggested that the names of the boats on the wall are personal data too. The officer thinks that the name of a boat is painted on its stern for everybody to read and that a screen inside the office adds nothing to that. We leave the screen alone.

## Decision

We take option 4.

What the insurer needs is who was here and when. The name of the boat, the name of the skipper and the dates stay for the ten years for which a claim can be made, counted from the day of leaving.

Payments follow the tax law and are not part of this. They hold an amount and a number, no name.

A page in the program shows all that we have about one person, with a button to print it. Whoever asks gets the page the same day.

## Consequences

Going through the list, one thing had no purpose that lasts. We ask for the phone number so that we can reach somebody when their boat moves, sinks or blocks the ferry. That is over when the boat is gone. The insurer was clear that they write letters through the owner's own insurer and have never asked us for a number. Numbers are also what goes out of date first, as we saw. The program removes the phone number 30 days after the boat has left. The 30 days are for things that people forget on the quay; in most weeks somebody calls about a jacket.

We can no longer call a skipper of last year to invite them to the harbor festival. We did this once, in 2022.

The nightly deletion has to be right. A mistake in it cannot be taken back, except from the copy in the safe, and that is overwritten after some weeks. It is therefore the only part of the program that needs two people to agree before it is changed.

The copies in the safe hold deleted numbers for a few weeks longer. The officer knows this and accepts it, because nobody searches in them.

## Validation

- Enter a visit that ended 31 days ago in a copy of the database, let the night pass, and look: the number has to be gone, and the rest has to be there.
- Do the same with a visit that ended ten years and a day ago. Nothing may be left.
- Ask the program for all it has on one person. It may take one minute, not an afternoon.
