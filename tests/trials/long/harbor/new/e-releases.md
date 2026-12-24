---
status: accepted
kind: architecture
date: 2026-03-02
---

# 14. How a change to the program gets into the office

## Context

Until now a change was made on the computer in the office, by hand, usually on a Monday morning. It went well for a long time. On 9 June a change to the list of departures had a typing mistake in it. The program did not start, and for two hours the counter worked with paper. It was put right quickly once it was found, but nobody could simply go back, because nobody had kept what was there before.

The person who looks after the program is here one day a week. On the other six days, whoever is at the counter has to be able to get back to something that works, without knowing how the program is made.

There are three things we want: a change is tried somewhere else first, the office can return to the version before, and it is always clear which version is running.

## Options considered

### Option 1: go on as before, but more carefully

This is what we said after the last time too.

### Option 2: move the program to a rented server

Many small companies do this. A provider runs the program, keeps older versions, and switches between them with one click. The office would open it in a browser. For the question of versions it would be the best answer, and it would spare us the computer under the counter. But the program would be on the mainland and the counter on the island, and when the line is down there would be no program at all. No comfort with versions is worth that, and we did not look at prices.

### Option 3: a server database with a copy for testing

Part of the trouble with trying things out is the data. With a database server such as PostgreSQL one can make a test copy with a single command while the office works. We looked at it seriously. Then we noticed that our database is one file, that a copy of a file is also a single command, and that SQLite has its own command that does it safely while the program runs. We stay with the file.

### Option 4: containers

The program and all it needs are packed together, and a version is one package. It solves the question of what is installed. It also brings a piece of software that nobody at the harbor has seen, and which wants updates of its own.

### Option 5: folders with versions

Each version is a folder of its own on the computer in the office. A link points to the one that runs. Going back means pointing the link to the folder before.

## Decision

We take option 5.

A change is made on another computer and tried there with a copy of the database from the evening before. When the tests pass, a script puts the new version in a folder with its date, copies the database file beside it as it is at that moment, and moves the link. It then opens the first page. If this fails, it moves the link back by itself and says so.

The last five versions stay. Older ones are deleted by the script.

On the desktop in the office there is a button "Back to the version before". It asks once and then does it. It never touches the data: a change that needs another form of the data has to be able to read the old one for at least one version. This makes some changes slower to write, and it is what makes the button safe.

The version is shown at the bottom of each page, as its date.

New versions go in on Tuesdays between nine and ten, when there are the fewest boats. Not in July and August, unless something is broken.

## Consequences

The first page of the program has to be a real check. It reads one boat, one berth and one payment. If one of them cannot be read, the page fails, and so does the change.

Five versions with a copy of the data each need about two gigabytes. There are 400 free.

The person at the counter can go back alone. They cannot go forward again alone, on purpose.

Nothing changes for the skippers, for the evening routine or for the way the work is done at the counter. The program is still written in the same language and with the same framework, and it still lives on the computer in the office.

## Validation

- Put a version with a deliberate mistake in on a Tuesday in March. The script has to go back by itself.
- Let somebody from the counter press the button without help. It may take a minute.
- Look after three months whether anybody has changed something by hand in the running folder. The script compares it and says so.
