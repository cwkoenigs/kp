---
status: accepted
kind: architecture
date: 2026-03-02
---

# 14. Skippers can reserve on the web before they come

## Context

In July and August the harbor is full by four in the afternoon. Boats that come later turn round at the entrance and need two more hours to the mainland, often against the wind. Last summer the office counted 212 of them. Most said that they would have come earlier, or gone elsewhere, if they had known. The tourist board has offered to pay for a reservation page, on the condition that it is open to everybody and not only to members of a yacht club.

We have one person who looks after the program, for about a day a week. Whatever we build has to survive a season without attention. The line to the island also still fails, and nothing about that has changed.

What we want from the change, in this order: fewer boats that turn round, no extra work at the counter in the busiest two hours, and no way for a stranger on the web to disturb what happens in the office.

## Options considered

### Option 1: a phone list

The office takes reservations by phone and writes them in the program. It costs nothing. It also puts the work exactly where we have no hands: the phone would ring while the queue at the counter is longest. We tried it for one weekend in August and stopped on Sunday morning.

### Option 2: a page that also gives the berths

The page asks for length and draught, picks the best free berth and confirms its number at once. Skippers like to know the number, and two harbors on the mainland do it this way. Their harbor masters told us that they move about a third of the boats again when the wind turns. A number that is promised and then taken back makes more trouble than no number. The page would also need the full plan of the harbor, kept up to date from both sides.

### Option 3: a page that holds a place, and no berth

The page promises that there will be room for a boat of this length on this night. It does not say where. A small service outside the harbor keeps the reservations. The office fetches them whenever the line is up.

### Option 4: join the national booking site

It has many users and takes 9 percent. It wants to set the rules for cancelling, and its contract runs for three years.

## Decision

We take option 3. A small page on a rented server takes reservations up to 60 days ahead, for at most 40 of our 95 places, so that boats without a reservation keep a chance.

The program in the office fetches new reservations every ten minutes and keeps its own copy. When the line is down it goes on with what it has, and the page stops selling after six hours without contact. Giving a berth, moving a boat and closing the day need nothing from the page.

The harbor master sees the reservations of the day as a list with lengths and draughts, and gives the berths as always.

## Consequences

The page needs to know who really means to come. We looked at what the mainland harbors do about people who reserve in three places and turn up in one. A reminder did not help them. A deposit did, but giving it back made work. So whoever reserves pays the whole first night by card on the page, at the moment of reserving, and there is nothing left to settle for that night when the boat is here. Further nights, electricity and everything for boats that simply turn up are paid at the counter before leaving.

The other thing that takes time in the afternoon is the radio. On a day in August the office answers about 70 calls between two and five, and with reservations half of these would only repeat what we know already. A boat with a reservation is therefore entered as expected from the start, and its skipper no longer calls in: the harbor master marks it as arrived when it is tied up. Channel 12 stays for all others, and of course for everybody who needs help or wants to know the depth.

We have to look after a second, small program. It has no access to the office: the office asks, the page answers.

Boats that reserve and do not come keep a place empty until ten in the evening. After that it is given away.

## Validation

- Pull the network cable in the office at noon in July. Nothing at the counter may stop.
- After the first season, count the boats that turned round. We want fewer than 100.
- Try to reserve place 41 on one night. The page has to refuse.
