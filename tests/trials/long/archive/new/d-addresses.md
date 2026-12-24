---
status: accepted
kind: architecture
date: 2026-03-02
---

# 13. Every document has an address that stays

## Context

A doctoral thesis from 2019 names 31 of our documents with their web addresses. Nine of them still work. The others broke when we changed the website in 2022, because the address of a page was made from its place in the menu. The author wrote to us, politely. A teacher who has used our page about the flood for years simply stopped.

People quote us. That is the best thing that can happen to an archive, and it needs an address that is the same in thirty years, whatever the website looks like then and whoever runs it.

## Options considered

### Option 1: addresses from the titles

`/letters/mayor-to-the-railway-company-1887` is pleasant to read. Titles are corrected about twice a week, when somebody reads a name better than the person before. Each time the address would be wrong or no longer fit.

### Option 2: new names for the files

It was proposed to give each scan a new name, a number without meaning, and to use the same for the address. The present names have a weakness: when a page is moved to another folder, its name is no longer true. That happens about ten times a year, and then we rename the file and write it down. But the names are on 48,000 files in three places, in the notes of every volunteer, and on the pencil marks in the boxes. Whoever holds a file finds the paper, and that is worth more to us than a number that never has to be changed. The files keep their names.

### Option 3: a number from an international register

A DOI is what journals use. It costs a yearly fee and a contract, and it makes sense for things that are published once. We may do it one day for the finding aids.

### Option 4: a short number of our own

Each document gets a number when it is entered in the catalogue. The number says nothing about the document. The address is our domain, `/d/` and the number.

## Decision

We take option 4.

The numbers start at 10001 and are given in the order in which documents are entered. A number is never used twice, also not when a document was entered by mistake. The program gives it, and nobody types it.

A small table holds for each number the names of its files. When a page is moved and its file gets another name, the table is changed and the address is not.

The website is made as before, as finished pages that need no program on the server. For each number it now writes one page in the folder `d`. The old addresses, as far as we could still find them, are pages of one line that lead to the new one. There are 4,100 of them.

On each page there is a line "Quote this document as", with the title, the box, the address and the date.

A document that is no longer shown keeps its page. It says that the document exists, that it is not shown, and how to see it in the reading room. It does not say why, and it does not give the title when the title has a name in it.

## Consequences

The address has to outlive the domain. The town owns the name and has agreed in writing to renew it for as long as there is an archive.

The archivist does not have to do anything new: title, date, place and box are typed as before, and the number appears after saving.

The author of the thesis has got a list with the new addresses of all 31.

We thought about showing the number on the paper too, with a pencil on the back. The box, the folder and the page are there already. Two numbers on one sheet are one too many.

The search shows the number beside each result. Its file grows by less than a megabyte.

When we change the website the next time, the pages in the folder `d` are the first thing that has to work, before anything looks nice.

## Validation

- Once a month a program opens 500 addresses by chance and tells us which of them do not answer.
- Correct a title, move a page to another folder, and build the website again. The address may not change in either case.
- Take the list of the thesis. All 31 have to lead to the right document.
