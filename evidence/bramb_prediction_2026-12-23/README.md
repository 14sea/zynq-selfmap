# BRAM.5: a prediction, made before the design bram_b was on a card — 2026-12-23

`prediction.json` is what `host/bramb_predict.py` printed, on the host alone, from stored results and records
(docs/bram_plan.md, sections 23 and 25). No serial port was opened and nothing was graded. The design it speaks of,
`bram_b`, has been on no card and on no board.

sha256 of `prediction.json`: `1aebfc7eac518c7da9117cdc8aca1fe5fea61b11f88bb8781bc76380538e2a34`

| form | what it says | what it rests on |
|---|---|---|
| the pair | the halves `RAMB18_XxY(2y)` and `RAMB18_XxY(2y + 1)` have their cells where the site `RAMB36_XxYy` has its | **nothing measured**: the tool's names, and 120 sites of the one kind for 60 of the other |
| the split | bits 0 to 15, 32 and 33 of a site's word are one half; bits 16 to 31, 34 and 35 the other | the table of BRAM.2: at every address of every site the cell of bit b + 16 lies eight bits above that of bit b in one word of one frame, and so 34 above 32 and 35 above 33 — 1,105,920 pairs, all of them |
| the order | the half with the lower number has the lower bits | their order, and nothing else |
| the bits | within a half the sixteen data bits in their order, then the two parity bits in theirs | the same order |
| the address | a word of a half at the address the site's word has | both have 1,024 words |
| the sense | as the table has each place | BRAM.2 and BRAM.3 |
| the outputs | in BRAM.9 an output of port A moves only where its half has a cell in a frame the part reads: none in the columns without a candidate, none in block type 0, and of the first column with candidates the halves 20 to 39 | BRAM.1 to BRAM.4 (sections 15 to 21) |

Not said: whether an output of port B moves; which of the halves that can move does; what the sweep finds; anything
of bit 5, which is said read by read from the table of BRAM.7 and the map of S5 before BRAM.10
(`host/bramb_q.py`).

**Guesses of the author that are in no program**, each labelled as one: a port B output moves as port A's does
when frames of its memory are read (nothing here measured a second port); and the sweep of BRAM.9s finds words
unlike as that of BRAM.4 did, some 170 in a run of this length.

The pair is the form that rests on least. If it fails, the chain of BRAM.6 says so before anything else is run: the
candidates are then not the places of the table of BRAM.2, or the chain of BRAM.8 names other halves for a site.

Its label says `closed-book in its programs`. No program that finds the cells reads this file; what is found is held
against it afterwards, form by form.
