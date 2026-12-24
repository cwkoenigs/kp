---
status: accepted
kind: architecture
date: 2026-03-02
---

# 14. A second counter on the north pier

## Context

From this summer the new north pier has 40 berths, on the other side of the ferry quay. On foot it is eleven minutes from there to the harbor office. The council has built a small hut at the head of the pier, with electricity and a network cable to the office through the harbor's own pipe. In the season somebody will be there from ten to six.

Both counters give berths. Radio calls are answered in the office alone, and that is also where all skippers pay. Both counters have to see the same harbor: a boat that was given a berth in one place may not be offered the same one in the other.

Until now the program was made for one person at one desk. The question is how two places work with the same data, and what happens to one when the other fails.

## Options considered

### Option 1: the hut calls the office

The hut has a radio and a notebook, and the office types everything in. Nothing has to be built. At the ferry's arrival both would be busy with each other instead of with the guests.

### Option 2: both use the same file over the network

The computer in the hut opens the database file of the office over a shared folder. It works in a test with two people who are careful. The makers of SQLite advise against it in plain words: the locks that keep two writers apart are not reliable over a shared folder, and a damaged file is the possible result. We believe them.

### Option 3: the hut opens the program of the office in a browser

Only one program runs, in the office, and the hut looks at it. This is less work than what we chose. When the computer in the office fails, both counters stand still. That was acceptable with one counter and a notebook. With 135 berths it no longer is.

### Option 4: a service on the mainland that both use

Rented, looked after by somebody else, and gone whenever the line is down. The harbor has to be able to work through a week without it. We did not pursue this.

### Option 5: a program in each place, and a database server that is kept twice

Each counter runs its own program. Both use one database server in the office. A second one in the hut follows it all the time and takes over when the first fails.

## Decision

We take option 5.

The data moves to PostgreSQL 17. The first server is on the computer in the office, the second on the one in the hut. Every change is written to both before the counter sees it as done. If the cable is cut, the office goes on, and the hut can look but not write until it is back; then it uses the notebook for as long as that takes.

The program runs in both places, each on its own computer, in the same version. All of it is inside the harbor. Nothing in this needs the line to the mainland, and the harbor can work without it for as long as before.

The old database file is read into the new server once, on a quiet Monday in April, and then put away.

## Consequences

Two people can now want the same berth in the same second. The server decides, and the slower one is told that the berth has just been given and by whom.

The harbor master still gives the berths on both piers. The hut asks by radio when the harbor master is not there.

We also looked at what protects us from losing the data, since a server is not a file that one can carry away. The walk to the safe with the stick was made for one computer in one building. Now there is a second full copy at any moment, 600 metres away, in another building with its own power. What it does not protect from is a mistake that is copied along with everything else, so each server also keeps the changes of the last 30 days and can go back to any minute in them. With this the USB stick and the safe are no longer used, and the round in the evening ends with locking the door.

The person who looks after the program has to learn a database server. A course is paid for, two days in March.

The computer in the hut is in a wooden building by the sea. We calculate with a new one every three years.

The screen on the wall in the office shows both piers. There is no screen in the hut.

## Validation

- Give the same berth from both counters at the same moment, twenty times. One has to win each time, and the other has to be told.
- Switch the computer in the office off in the middle of an entry. The hut has to be able to write within two minutes, and the entry is either there completely or not at all.
- Go back to the state of three days ago on a spare computer, once before the season and once in the middle of it.
