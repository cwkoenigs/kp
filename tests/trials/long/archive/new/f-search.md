---
status: accepted
kind: architecture
date: 2026-03-02
---

# 13. A search that knows how people used to write

## Context

Who looks for "Neustadt" on our website finds 212 documents. There are at least 700 in which the town is written "Newstadt", "Neüstatt" or "Neustat". The same is true for nearly every name and half of the nouns before 1901. Experienced readers know it and search five times. The others think that we have nothing, and we get a message about once a week in which somebody is sad about it.

The search that we have looks for letters. It is one file that the browser downloads and looks through, and it was the right choice when we had 3,000 texts. Now there are 26,000, and the file has 140 megabytes. On a phone in the train it is not used at all.

## Options considered

### Option 1: a list of other spellings

Volunteers would write down which words belong together, and the search would look for all of them. We have done this for the 40 most frequent names, and it works for these. There are several thousand.

### Option 2: rules for the file that we have

SQLite can be taught to treat some letters alike. We tried this for a month. "Th" and "t" are easy. "Neüstatt" needs three rules at the same time, and then "Rat" and "Rad" are the same word as well. The file would also remain as large as it is.

### Option 3: a service on the web

Several companies offer a search box that one puts on the page. They read all texts of the website for it, which are public anyway. They also see what each visitor looks for. People look for their own families here, and that is nobody's business.

### Option 4: a search program of our own

OpenSearch is a program that is made for this. It knows how to compare words by their sound and by their distance, there are ready rules for our language, and it answers in less than a tenth of a second. It has to run somewhere day and night.

### Option 5: change the texts

We could write the modern form in the texts. Then they would no longer say what is on the page. No.

## Decision

We take option 4. OpenSearch runs on a small rented server and answers the questions of the search page. The file for the browser is no longer made.

The rest of the website stays as it is: finished pages, made anew each night, which need nothing to run. If the search program is down, everything can still be read and leafed through, and the search page says when to try again. This was important to us, because nobody is here at night.

The program gets the texts each night, only those that are shown. It keeps no record of what was asked, and no address of who asked.

Exact matches come first, then other spellings, with the word as it is written on the page. A box "only exactly this" switches the rest off.

## Consequences

We have a server that has to be kept up to date. The county's computer centre does it for us for 25 euros a month.

The search page is the first one on our website that talks to a program, and with this a second thing became possible that we had wanted for long. Corrections are often about a single word, and in a letter to us people describe where it is: "in the fourth line from below, the name after the comma". We need five minutes to find it, and sometimes ask back. On each page there is now a link "Something is wrong here". It opens a form with the line already in it, the reader changes the word and sends it, and it arrives in a list in the catalogue program. We close the address for corrections on 1 May; mails that still come get a friendly line that leads to the form. We answer within ten working days, as we always have.

A correction is still looked at by a person before anything changes.

The rules for spelling are ours to change. A volunteer who taught German for 40 years has taken it on, and enjoys it.

## Validation

- A list of 60 searches, made by three readers, with the documents that should be found. At least 50 have to be among the first ten results.
- "Rat" may not find "Rad" among the first ten.
- Switch the search program off for an hour in the daytime. All other pages have to work.
- Look in the files of the server after a week. There may be no question of a visitor in them.
