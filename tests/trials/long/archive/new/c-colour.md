---
status: accepted
kind: architecture
date: 2026-03-02
---

# 13. A new scanner, colour, and a smaller format

## Context

The old scanner was repaired twice last year, and the maker has no more parts. The new one arrived in January. It is faster, it sees more colours than the old one, and its files are larger: 190 megabytes for a page of a register, where it was 95. At our speed the server in the cellar would be full in 14 months instead of five years.

At the same time we have learned that our colours are not what we thought. A visitor put one of our prints beside the original, and the blue stamp was violet. The state archive explained to us that every scanner drifts, by a little each week, and that one measures this with a card of known colours.

So there are two questions: in which form the pictures are kept, and how the colours become right and stay so.

## Options considered

### Option 1: go on with TIFF and buy more disks

Everybody can read TIFF, and it will be readable in fifty years. More disks cost about 2,400 euros now and the same again every two years, in three places. The county's tape would also need twice the time.

### Option 2: JPEG

The files are twenty times smaller. They throw away what the eye does not see, and nobody can say what a later program will want to see. The pencil notes in the margins are just the kind of thing that suffers. For what we keep for good this is no option.

### Option 3: JPEG 2000 without loss

This format makes the files a little less than half as large, and every single point can be got back exactly. National libraries have used it for many years. Fewer programs open it, but all that we use do.

### Option 4: a higher resolution

The new scanner can do 600 dpi, and it was suggested to use what we have paid for. We compared 50 pages at 400 and at 600. Nobody could name anything that was readable in one and not in the other, and the files are more than twice as large. We stay at 400.

## Decision

From 1 March every scan is written as JPEG 2000 without loss, with 400 dpi, in 24-bit colour. The names stay as they are, with the new ending.

The 48,000 TIFF files that we have are not converted. They are good, they are paid for, and nothing would be won by touching them.

## Consequences

The website makes its small pictures from both formats. That was a day's work and is done.

For the colours we have bought the card. It is scanned on the last Friday of each month, and a program calculates from it how far the scanner is from the truth. The state archive showed us two ways to use this. One is to write the correction in a small file beside the picture, and every program that shows the picture has to know about it. We tried this: two of our four programs ignored it, and the prints were violet again. The other way is the one we use. In the night after the card was scanned, the program goes through all the scans of that month and calculates the colours of each file anew, and it saves the result under the same name in the same place. The file from the scanner is then gone; what we have is the right one. The card of each month is kept, so it can be seen what was done.

The copies in the town hall and in the county archive are made after that night, so that all three are the same.

The scanner software can also straighten pages and brighten dark ones. We have switched this off. Whoever wants a straight picture for a print makes a second file, as always.

A page takes 11 seconds now instead of 25. The volunteers are no longer waiting for the scanner, the scanner is waiting for them.

## Validation

- Turn ten of the new files back into raw points and compare them with what the scanner sent, before the correction. There may be no difference.
- Scan the card a second time after the correction was calculated. No colour may be more than two steps away from the known one.
- Open one file from each month with all four programs once a year.
