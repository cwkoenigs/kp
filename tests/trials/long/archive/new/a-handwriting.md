---
status: accepted
kind: architecture
date: 2026-03-02
---

# 13. Reading handwriting

## Context

Our text recognition was made for print. About 70 percent of what we have is written by hand: council minutes until 1921, letters, registers. For these pages the program returns something that looks like a cat on a keyboard, and the volunteers type them from the picture, at about four pages an hour. At that speed the council minutes alone take eleven years.

In the last two years programs have appeared that read old handwriting quite well once they have seen some pages by the same writer. We tested three of them in the winter with 200 pages of the minutes, which two volunteers had typed before. This decision is about which one we use, where it runs, and what it changes in the work after it.

## Options considered

### Option 1: a service on the web

The best of the three is a service. It read 96 of 100 words correctly without any preparation. A page costs 8 cents. The pictures are sent to the company's computers, stay there for 30 days, and may be used to improve the service unless one pays for the larger contract. Among the letters are some from 1958 about people whose children live in this street. We asked the company for a promise in writing and got a link to its terms. We do not send our pages away, for this or for anything else.

### Option 2: the program that we have, with more training

Its makers say plainly that it is not meant for handwriting. We trained it for a week and got 41 of 100 words.

### Option 3: an open model on our own workstation

The model is free, can be trained with our own pages, and runs on a graphics card. Without preparation it read 81 of 100 words. After 150 pages by the same clerk it read 94. The workstation needs a new card for 1,900 euros.

### Option 4: go on typing

It gives the best text. It also gives it to our grandchildren.

## Decision

We take option 3. The workstation gets the card. For each clerk who wrote more than 300 pages we train a model of our own, with pages that volunteers have typed. For all others we use the general one.

The recognition runs at night, as it does now. It writes for each word how sure it is. The text goes in a file beside the scan, and the scan itself is only read.

## Consequences

The typing changes into correcting, which most volunteers like better. We tried it with six of them: they correct about 14 pages an hour.

Then there is the question of what happens to a text after the machine, and here the test taught us something. We had always assumed that machines and people make the same kind of mistakes. They do not. In print, the machine told us itself where it was unsure, and in the 80 printed pages where it was sure of every word, the first reader found three mistakes and the second one none at all. The evening of the second reader was spent on nothing. In handwriting it was different: the machine was sure of itself and wrong, mostly with names, and the second reader found something on every third page. We want to use people where they find something. A printed page on which the machine is at least 98 percent sure of each word is therefore read by one person before it goes on the website. Everything written by hand, and every printed page below that, is read by two, one after the other, as before.

We expect that this frees about 200 hours a year, which go to the handwriting.

The numbers for how sure the machine is mean something different after each change of the model. The limit of 98 has to be tested again each time, with the same 80 pages.

The workstation is busy for about nine hours each night. The nightly copy has to start later, at five in the morning.

Training needs typed pages, and the choice of the first clerk decides what we can read first. We start with the clerk of 1880 to 1897.

## Validation

- 100 pages by a clerk that the model has not seen in training: at least 90 of 100 words correct, or the clerk needs a model of their own.
- Once a year a second person reads 50 printed pages that only one has read. More than two mistakes in them, and we go back to two readers for all.
- Watch the network of the workstation for one night. Nothing may leave the house.
