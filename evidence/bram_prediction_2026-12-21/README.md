# BRAM.0: a prediction, made before the board was asked — 2026-12-21

`prediction.json` is what `host/bram_predict.py` printed, on the host alone, from stored results and records
(docs/bram_plan.md, sections 2, 4 and 11). No serial port was opened and nothing was graded. The design it speaks
of, `bram_a`, has been on no card and on no board, and no design of this project before it had a block RAM.

sha256 of `prediction.json`: `da8773f1bcfd2fdcea9e1ab779dc29733eb927756c8a5546a562be10e1765722`

| form | what it says | what it rests on |
|---|---|---|
| the half | the memories 0 to 9 of a column of sites in the half the census calls bottom, 10 to 19 in the one it calls top | S2.5, the rows of slices; twenty memories stand where a hundred slices do |
| the words | memory y of its half has the ten words 10 y to 10 y + 9 up to y = 4, and 10 y + 1 to 10 y + 10 above | S2.5, two words a row and one more after row 24; S1b.4, ten words of a hundred set in every frame of three columns |
| the frames | all 128 frames of one column of block type 1 | 128 frames of ten words are 40,960 places for 36,864 cells |
| the column | the sites' column X in the census's column 2 + X | S1b.4: columns 0 and 1 all zero, 2 to 4 not; **no stage measured a column of block type 1** |
| the sense | as it is, not inverted | S2.5 |

Not said: which cell of a memory is at which of its places, and which 4,096 of a memory's places are no cells.

That a block RAM takes the room of five rows of slices is the author's reckoning from two counts — twenty memories
and a hundred slices in a column — and from nothing else. The form that rests on least is the column: S2.5's
prediction of the columns of block type 0 was the one that failed.

Its label says `closed-book in its programs`. No program that finds the cells reads this file; what is found is held
against it afterwards, form by form.
