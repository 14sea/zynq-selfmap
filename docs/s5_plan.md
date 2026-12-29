# S5 — ordinary LUTs: plan (agreed 2026-12-15; **S5.1 to S5.3, the steps that only read, done on the board on 2026-12-16; S5.5, the first that writes, on 2026-12-17; S5.4 on 2026-12-19; the pins, S5.6, were agreed on 2026-12-20 as section 21 proposes them, and section 22 has the design and the host side as built, what a review found, and how much of the checking is done from here on, the card, a halt at the first load, and part 1 on the board (six of six, 2026-12-21), part 2 (twenty-four of twenty-four, 768 writes, the same day), and the graph held to the design's nets: all 384 inputs alike, none missed, none that is not there; S5 was graded the same day, sections 23 to 26: nothing differs at the 32,768 cells measured; the owner closed S5 on 2026-12-21, section 27**; after the close, on 2026-12-28, the owner called for the rule to be held to the database at the sites that were not measured, ahead of S6: section 28 has what is compared, set down before the program for it is in the tree and before the database is opened for it, section 29 the program as built, the database not opened, section 30 the grade: nothing differs at the 2,772 sites, and section 31 why the suite in one process was not run again after it)

Section 1 is a tool made before the stage. Sections 2 to 10 are the proposal as it was put to the owner, left as it was;
section 11 has the decision, **a correction to the number of runs in section 5**, and S5.0 as built. Section 12 is a
review of it, sections 13 to 15 the runs of S5.1 to S5.3, section 16 the host side of S5.5 as built, section 17 its runs,
section 18 the rule for bit 5, section 19 the host side of S5.4 as built, section 20 its runs, section 21 the proposal for
the pins (S5.6), as it was put to the owner, section 22 the decision, S5.6.0 as built and its runs, section 23 the proposal for the grading, section 24 what the owner decided of it, section 25 the grader as built, section 26 the grade, and section 27 the close. Sections 28 to 30 are of 2026-12-28, after the close: the rule held to the database at the sites that were not measured, as the owner called for it — what is compared, the program for it as built, the grade, and what was run of the tests afterwards (section 31). The plan of S4 (`docs/s4_plan.md`) is closed; what it handed on is taken up in section 6.

## 1. Before the stage: the whole suite shared out over copies of the tree (2026-12-15)

The whole suite takes 40 minutes as one run, and the rule is to run it after every change of a program. The owner asked
for a tool that shares it out (2026-12-15); a first measurement had been made with a script outside the repository.

`tests/suite_in_copies.py` makes eight copies of the working tree as the mutant tool makes its own, and gives each
the next test file when it is done with one, each file in a process of its own and in a copy brought back to what it
was. It passes only if every file was run, each ran tests and passed, and together they ran as many tests as
unittest finds when it looks for all of them. The slowest files of the last run that passed go first.

**First run of the tool** (2026-12-15T20:26:00Z to 20:40:09Z, on `c70b011` with this change in the tree, exit 0):
**2,269 tests in 73 files, all passed, 5 skipped, 802 s** by its own clock — the 2,252 of the close of S4 and the 17 of
the tool itself. (Five are skipped in a copy and two in the tree: a copy is no git checkout and has no database
beside it.) The longest file alone, `test_s1a_run.py`, took 574 s, and no number of copies goes below that; what would is
to part that file, which is not proposed.

**What it is for, and what not.**

- After a change, while the work goes on: this tool, with the mutants of what changed, as before.
- **The one run of the whole suite stays**: before a push, before programs that were changed go on the board, and
  before a stage is closed. It alone shows a file that spoils the next one, since it alone has them in one process
  and one tree.
  (Narrowed on 2026-12-20 to once for a state of the programs: section 22, "Decided on 2026-12-20, after the review".)
- For evidence, counts and documents alone: as the owner said on 2026-12-14, the three files that read every stored
  run, or nothing where no test reads the document.
- Not while a board is in use, and not beside the mutant tool: it takes eight cores and 10 GB of disk while it runs.

Tests: `tests/test_suite_in_copies.py`, 17, on made-up trees. Mutants: 28 (`copies:`), each killed by those tests in a
quick screen of mine, which is no verdict of the mutant tool; one test was changed for it, since a signal ended the
test's own process where an assertion should have failed. `tests/mutants.py` has one change: a run of the suite can
hand back what it printed. The tool has not judged the 28.

## 2. What S5 is to deliver

The proposal, section 7: "Ordinary LUTs (SLICEL): known INIT values with locked pins in our design, searched for in
readback; then pin-connectivity probing"; it writes; its output a "bit table for SLICEL LUTs (half-open); a
connectivity graph". So three questions, in this order:

1. **Where is each of the 64 cells of an ordinary LUT** at a SLICEL site, and how does that carry from site to site?
2. **Is that bit the cell from the write side**: turned over through PCAP, does the design read it turned, there and
   nowhere else?
3. What a located LUT can say about **which net reaches which pin**.

And one thing handed on by S4 (its section 71): **a sample of SLICEM sites written from the write side, one site of
each column of sites at least, the columns X10 and X12 among them.**

## 3. What is known going in, and what is not

| fact | source |
|---|---|
| The part has 4,400 slices in 44 columns of 100; 1,500 in 15 columns are SLICEM, so 2,900 in 29 columns are SLICEL | `pl/s2a/slicem_sites.txt`; the rest is counting |
| Of the 29 columns, 15 stand beside a column of SLICEM sites (the numbers 2n and 2n + 1 taken as a pair), and 14 make seven pairs of two SLICEL columns | the same |
| A memory of 64 cells at a SLICEM site is a half word in each of four frames next to each other, by the six moves, at 110 sites of 110 | S2.5; `evidence/s2_5b_17A6/rule.json` |
| The flip-flops of a SLICEL site beside a SLICEM site lie in the same words, the same column of the census and the same frame of it as those of the SLICEM site, at other bits | S3.4; `evidence/s3_4_part2_17A6/rule.json` |
| **The rule of S3.4 was named by the kind of site, and the grading found it wrong at 700 sites**: what decides is which of the two sites of its pair a site is, not whether it is SLICEL or SLICEM. S3 had measured no SLICEL site with an even number | `docs/s3_plan.md`, section 54 |
| A located bit of LUT RAM takes a write of one bit and the design reads it; the second frame of a stream is not written, at the one place asked | S4 |
| A frame with erroneous bits read back raises `ECCERROR` of `FRAME_ECCE2`: a frame carries check bits of its own content | UG470, readback CRC |

Not known:

- **Anything of the content of a LUT used as logic.** Every LUT this project has located was a memory or a shift
  register.
- Which frames of its column a SLICEL site's LUTs lie in. S3 says where their neighbours, the flip-flops, lie; that
  the LUTs of both sites of a pair cannot lie at the same bits is all that follows.
- Whether bit 5 of the status shows after reads of these frames.

**What cannot be had from S2's method.** There the design changed the cells while it ran. The content of an ordinary
LUT is fixed by the bitstream: user logic can read it, address by address, and cannot change it. So the states of
S2 become *designs*.

## 4. The method

### The design

One design, `s5a`, with ordinary LUTs at many SLICEL sites: each a `LUT6` on a named site and position, its six
inputs on the six bits of one address register, its output read through a data register. So **the design itself reads
out every cell of every LUT**: address a set, the output is the cell of a. It is `s2b` without the writing, at the
same eight register offsets, so that the image of S4 runs it (to be confirmed in building; if a new image is needed,
the owner hears of it first).

- The inputs are locked to the pins (`LOCK_PINS`, I0 to A1 … I5 to A6): otherwise Vivado may exchange them and
  rewrite the content to match. The build script refuses a LUT whose site, position or pins are not as named.
- **The family**: one placed and routed design; then only the contents of the probe LUTs are changed and a bitstream
  is written, once for each member. The build script holds that site, position, pins and the route of every net are
  the same in every member. All members are the same circuit with other words in the LUTs.
- A member needs no number of its own: which one is loaded is what its LUTs read, and the judge holds all of it.

No host program compares bitstreams or reads one. What is compared is what the device reads back, as in every stage.

### The sites

128 sites, 512 LUTs, **32,768 cells = 2^15**. The rule, written here before anything is placed: the SLICEL columns
numbered 10 or above in order — 11, 13, 14, 15, 17, 18, 19, 21, 22, 23, 25, 26, 27, 29, 31, 33, 35, 36, 37, 39, 40,
41, 43 —; site i lies in the (i mod 23)-th of them, in row (7 + 37 i) mod 100. That gives

- each of the 23 columns five or six sites, at least two in each half of the device;
- every row from 0 to 99 at least once;
- **the three situations apart**: 60 sites of odd number beside a SLICEM site, 34 of even number and 34 of odd number
  in pairs of two SLICEL sites. This is the lesson of S3: a rule may be named only by what the sample can tell
  apart.

The six SLICEL columns numbered below 10 stay out, as in S2.5 and for the same reason.

### Finding the cells: a number for each cell, one digit a design

Cell n (n = 256 × site + 64 × LUT + address) has the fifteen binary digits of n.

| members | content | what they tell |
|---|---|---|
| `zero`, `one` | every cell 0; every cell 1 | which bits of block type 0 follow the content at all: the candidates; and which read inverted |
| `d0` … `d14` | in member k every cell holds digit k of its number | a candidate read in the fifteen spells the number of its cell |
| `w1` … `w16` | in each member a word of its own in every LUT, by a fixed arithmetic in which no digit of a member follows from others by addition | which of the claimants of a number is the cell; and, with the last, that the table is right |

Thirty-three members. **Nothing of S2's layout goes into finding** — not the six moves, not the half words, not that
the cells of a LUT lie together.

**Why fifteen digits are not enough.** Frames carry check bits (section 3), so in the frames that hold cells other
bits change from member to member too. A check bit is a sum, without carry, over many cells — and so is each digit
of a number: what such a bit reads in `d0` to `d14` is the sum of the numbers of its cells, which is itself a number
of fifteen digits, and here every one of those is some cell's. If its cells are odd in number it also follows `zero`
and `one`. **It looks exactly like a cell, and the digits can never tell.** (My first draft had one member of words
after the digits; that leaves half of them.) The words break the sum: a false claimant agrees with the cell it
claims in each `w` member with even odds. With some 190 frames and a dozen check bits a frame (general knowledge, for
this count only) that is about 1,200 false claimants; after fifteen members of words the expectation is 0.04 of one.
A scratch run with 2,400 made-up sets of cells behaved so: 1,188 spelled a number, 591 were left after one member of
words, none after ten.

What holds the result up:

1. after the digits every one of the 32,768 numbers has at least one claimant; after `w1` to `w15` exactly one;
2. the table is then committed, and `w16`, all of block type 0 read, is what the table says at every one of the
   32,768 bits;
3. in every run the design reads all its cells itself, before and after the frames are read.

A candidate that is no cell is listed with what it read in each member, and is in no table. A cell with two claimants
left, or none, is in no table either; more members of words can be made without touching the design.

### A prediction beforehand

Committed before the first run; it decides nothing. From S2.5 and S3.4, for each LUT: the column of the census, by
the pair it is in where S2.5 or S3.4 measured the pair, and otherwise **none is given** (the six pairs of two SLICEL
columns were measured by neither, and S2.5 found that the columns lie on no line); the two words of its row; its
half word by its position A to D; the six moves within four frames next to each other. Which four frames of the
column is left open, with one thing said: not the four of the SLICEM neighbour.

**On what the author knows.** The database's lines on LUTs of SLICEL sites were before the eyes of an earlier session
when S2 was graded, and the layout of this family is general knowledge. No claim of ignorance is made. The rule
stands as before: none of it is in a program or in the prediction, and the method would find the cells wherever they
lay.

### Writing

As in S4: the frame as read a moment before, one located bit turned over, the next address as read; readings A, B
and C; the design read between. Only bits that S5.2 located and S5.3 confirmed are written (for the SLICEM sample,
bits S2.5 located), in a run under the member `w16`, whose cells hold both values.

The label of the results is **half-open** (the proposal's section 3): which site and which cell is our design's
word.

## 5. The steps

| step | what | members | writes | runs | board time, about |
|---|---|---|---|---|---|
| S5.0 | host side, design, build, prediction; the members to the card | – | no | – | the card: 69 MB, two hours and more by the serial line, or minutes in a card reader |
| S5.1 | which bits follow: all of block type 0 under `zero` and `one` | 2 | no | 6 | 45 min |
| S5.2 | which is which: the frames with candidates under `d0` to `d14`, then `w1` to `w15` | 30 | no | 30 | two and a half hours, unattended |
| S5.3 | confirmed: all of block type 0 under `w16`, held to the committed table | 1 | no | 3 | 25 min |
| S5.4 | from the write side, SLICEL: one site whole, then one cell of each LUT at one site in each of the other 22 columns | 1 | yes | 8 + 6 | two hours |
| S5.5 | from the write side, SLICEM: section 6 | `s2b` | yes | 3 | 25 min |
| S5.6 | pins: section 7 | a proposal of its own | | | |

Where the numbers come from: a result holds 546 records of a read of three frames, so one state of the 1,300 reads of
block type 0 takes three runs; a run with a full result took seven to seven and a half minutes in S4; S4.3 took
eight runs for one site of 256 cells; the image lets a run write four addresses and eight places, which is four
sites with one cell of each of their four LUTs — if those four lie in one frame, as they do at a SLICEM site; if S5.2
finds otherwise, S5.4 has more runs and says so before it begins.

**What may come out, said beforehand.**

- S5.1: (1) 32,768 bits follow as the cells would, and a number more in the same frames. (2) Fewer: a cell is not
  seen. (3) Bits in frames far from any other: listed; the chain halts before S5.2 and the owner is told. (4) A part
  of them inverted: noted cell by cell; no fault.
- S5.2: (5) One claimant for each cell, after the words. (6) None, or more than one: no table for the LUTs
  concerned; a halt.
- S5.3: (7) All 32,768 bits as the table says. Anything else is a contradiction at those cells and a halt.
- Then the rule over the sites: named by what decides it — the place in the pair and the kind of pair are asked
  apart — or, if the sites obey no one rule, that.
- S5.4: (8) The write stays, the design reads that cell turned and no other of the 32,768, and the write back undoes
  it. (9) Reading C is not what was sent: the prober stops, the board is switched off and on, and it is a finding.
- Bit 5 of the status is recorded at every read and predicted at none before S5.4. For S5.4 a rule is set down from
  what S5.1 to S5.3 stored, in a section of its own, before the first write.

## 6. The sample of SLICEM sites from the write side (S4.4f, handed on by S4)

Under `s2b` as it is — its bitstream is on the card, its 28,160 cells are located, confirmed and graded — and not at
new sites in `s5a`, which would have to be located first. Eleven sites: the one `s2b` has in each of the columns 10,
12, 20, 24, 28, 30, 32, 34, 38 and 42, and `SLICE_X16Y80` in column 16 (S4.3 wrote its site in row 30, in the other
half). At each, one cell of each of the four memories: 44 cells, 88 writes, three runs. The cell is chosen by a rule
from the stored map, so that both values and all four frames of a memory occur; the rule goes into the as-built
section before anything is sent.

**X10 and X12 go first**: there the prediction of S2.5 was six columns of frames off, and S2.5's answer rests on
reading alone.

What it will show: that at one site in each of eleven columns the bits found by reading are the cells. What it will
not: the four SLICEM columns `s2b` does not have (0, 4, 6 and 8).

## 7. Pins: outlined only

With the cells located, a LUT can be made to tell which of its pins moves: when the net at pin k changes, its output
goes from cell a to cell a + 2^k, and with suitable content the two differ for one pin only. A source whose value the
prober can turn — another probe LUT, by a write — then shows at every LUT its net reaches, and at which pin. The
result is a graph: output of LUT x to pin k of LUT y.

**My reservation, said now**: in a design of our own that graph is our own netlist, read back from the device. It
shows that the method sees connections; it locates no routing bit and says nothing of the fabric that was not put
there. That may be worth having as the instrument for a later question about routing, or may not be worth a stage's
end. I propose to decide it when S5.4 is in, on a proposal of its own.

## 8. What has to be built

1. The generator of `s5a` (sites, contents, constraints, description from one rule), the register file, its bench;
   the build script that makes the family, with the checks of section 4.
2. The twin: LUTs whose content comes with the design loaded, at places a test chooses; check bits that hang on many
   cells, so that the telling apart of section 4 is tested and not hoped for.
3. The lists and runs; the judge (what the design reads is the member's content); the decoding, with the one-to-one
   match; the description with a schema of its own, and the rule; the prediction.
4. The chains. **A chain keeps the set with the image beside its runs**, which the last chains of S4 left to the
   hand.
5. For S5.4 and S5.5: the write lists for a LUT that only reads, on S4's functions, for more than one site in a run;
   the judge on `host/s4_judge.py`.
6. Tests and mutants of all of it. The image is meant to stay.

The bitstreams are kept in git as the other designs' are: two megabytes each, of which compression leaves 56 KB of
`s2b` and 200 KB of `s3b`; so a few megabytes for all thirty-three.

## 9. What S5 will not show

- Any of the 2,772 SLICEL sites not probed, beyond what a rule says; the columns numbered below 10.
- A LUT used as two of five inputs (its second output); carry chains; flip-flops from the write side.
- What the check bits are; a routing bit; a second die.
- Every cell from the write side: of the 32,768, 256 + 88.

In numbers: block types 0 and 1 have 5,144 frames, 16,625,408 bits; 32,768 cells are 0.2 % of that, and a rule for all 2,900 SLICEL sites would speak for 742,400, about 4.5 %.

## 10. For the owner

1. **Find by digits and words, with thirty-three members of one design** — no layout assumed. *(Recommended.)* *The other way:* one
   design with a word of its own in every LUT, and a search for those words under the six moves of S2. One build,
   three runs instead of thirty-nine; but it finds only what lies as S2's memories do, and if it finds nothing it
   says nothing.
2. **128 SLICEL sites by the rule of section 4**, the three situations apart. *(Recommended.)* *The other way:* one
   whole column and one site in each other, as in S2.5: a better test of the rows, which two stages have measured,
   and a worse one of the situations, where S3 went wrong.
3. **The columns numbered below 10 stay out.** *(Recommended, as in S2.5.)*
4. **`zero`, `one` and `w16` read all of block type 0; the other thirty only the frames with candidates.**
   *(Recommended.)* *The other way:* all of them whole: ninety runs for thirty.
5. **S5.4: one site whole and one cell a LUT at 22 more**, 344 cells. *(Recommended.)* *The other way:* a cell of each
   of the 512 LUTs: 32 runs, about four hours.
6. **S5.5 under `s2b`, 44 cells at 11 sites, X10 and X12 first.** *(Recommended.)*
7. **The order**: S5.5 could be made at any time, since it needs nothing of S5.1 to S5.4. I would make it first of the
   writes: the cells are known and graded, and it tries the new host side for several sites in a run.
   *(Recommended.)*
8. **Pins: decided when S5.4 is in**, with the reservation of section 7. *(Recommended.)*
9. **Two rounds of building**: S5.0 to S5.3, which only read, built, reviewed and run; then the writes. *(Recommended.)*
10. **Words for the board, one a part**: the card; S5.1 (its first run alone, committed and read, then the rest);
    S5.2; S5.3; S5.5; S5.4. The card in a reader *(recommended)* or by the serial line.
11. **Mutants**: the new ones and every one of a changed file, judged by the tool before the part goes on the board,
    as in S4. Where, and at what cost, is put to the owner when the list is known.
12. **Grading once, at the end of S5, on the owner's word**: unlike S4, S5 finds new places.
13. **The image is not changed**; if it has to be, the owner hears of it first.

## 11. Decided, and S5.0 as built (2026-12-15)

**The owner's decision** (2026-12-15): all thirteen points of section 10 as recommended. The two commits that hold the
tool of section 1 and this plan could be pushed once the whole suite had passed in one process — it did, on
`81cb8bc`: 2,269 tests, 2 skipped, 2,293 s — and were. The 28 mutants of that tool are judged with the first batch of
this stage. Nothing here has been on a card or a board.

### A correction to section 5: how many runs

Section 5 counted 546 records to a result and so three runs for one state of all of block type 0. **That is the room of
the result; the list of reads a run is given holds 178** (`prober/sm.h`), and it was not looked at. With the image as
it is, one member read whole is the eight shares of S2.2:

| step | runs, section 5 | runs | board time, about |
|---|---|---|---|
| S5.1 | 6 | **16** | 55 min |
| S5.2 | 30 | 30 | under two hours |
| S5.3 | 3 | **8** | 30 min |

The time hardly moves, since what takes it is the result's length: a run here gives 95,062 words at most; the
stored chains have one of 76,286 words at 182 s, one of 108,894 at 235 s. A longer list would need a new image, and
point 13 says it is not changed for less.

### The design

`pl/s5a`: `make_s5a.py` writes the constraints, the record of where each LUT goes, the members' words and
`design.json` from one rule. Behind the offsets of `s2b`: 0x04 which 32 of the 512 LUTs a read answers for, 0x0c the
address of them all, 0x10 their 32 outputs, 0x18 over all 512 whether one gives a one, whether every one does, and the
parity. A run writes 0x04 and 0x0c and nothing else. `w<m>` gives LUT number l the word of the number 512 m + l, by the
arithmetic of `s2b`.

The build (Vivado 2025.2, four and a half minutes for all thirty-three): the 512 LUTs on their sites, positions and
pins; setup slack 1.851 ns, hold slack 0.091 ns at twice the board's clock; and in every member where each cell is,
what every other LUT holds and how every net is routed as in the routed design. The bitstreams are in
`evidence/s5_0_build_2026-12-15`, 2.1 MB when compressed.

### The host side

| file | what it does |
|---|---|
| `host/s5_states.py` | the runs: a run is of one member and has one state. The design reads out all 32,768 cells before the frames and again after them, each reading held to the member |
| `host/s5_judge.py` | which member is loaded is taken from those readings, not from a file's name |
| `host/s5_decode.py` | candidates, claimants, cells, and the table held to `w16`; no layout is in it |
| `host/s5_chain.py` | the three chains. Each keeps its sets and its image beside its runs; a part runs only where the part before is complete when taken again from its raw words **and is in git** — so the table is committed before `w16` is read |
| `host/s5_predict.py` | the prediction, stored in `evidence/s5_prediction_2026-12-15` |
| `host/s5_rule.py` | after S5.2: what the sites obey, the place in the pair and the kind of pair asked apart, and the prediction held to the table |

In the run script each member is a set of its own (`s5_zero` to `s5_w16`); they differ in the file alone, and from
the sets of S2.5 in the design's identification word. **The image is the one of S4** (`0276edae…`).

**What halts part 1**, made exact: a column of the census with fewer candidates than one LUT has cells (64). Section 5
had said "frames far from any other".

### What the twin showed

A made-up device in which a LUT's cells lie in an order that is **not** S2's, with thirteen made-up check bits in each of
its twelve frames, each the sum of many cells. All thirty-three members were run, judged and decoded: 32,912 candidates,
144 of them check bits; after the digits every one of the 144 stood as a second claimant of some cell; after `w1` 74
were left, after `w7` none; 32,768 places, each the one the test had chosen; `w16` confirmed them.

This shows that the method and the programs do what section 4 says **if the device is of that kind**. It shows nothing of
the device.

### The prediction

For every LUT the half, the word, the half word and the moves; the column of the census for 240 LUTs, at the eleven
columns of sites S3.4 measured, and for the other 272 none. Of the four frames only that they are not the
neighbour's. It was made and stored before any bitstream of the family was on a card.

### Tests and mutants

The whole suite has 2,335 tests with those of this stage. It passed on 2026-12-15 shared out over copies (21:58:13Z to
22:13:17Z, 5 skipped, 904 s), and then in one process on `afa0f0f` (22:15:08Z to 22:58:28Z, 2 skipped, 2,596 s).
The owner had agreed to the push (2026-12-15), and `afa0f0f` was pushed after that.

The mutant list has 4,552, of them 101 new for S5.0 to S5.3. In a quick screen of mine 98 of the 101 were killed; for
the three that lived the tests were made sharper before the commit.

**The mutant tool** judged the 101 and the 28 of section 1 on `afa0f0f`, on the owner's machine with eight jobs,
2026-12-15T22:58:48Z to 2026-12-16T01:56:58Z, exit 0: **129 judged, 129 killed**, each by its nearest tests alone; none
survived; the eight copies restored and passing. The record is `evidence/host_checks/mutants_2026-12-15_s5_0.txt`.

**Not judged again**: the 265 older mutants of the two files this stage changed (`host/s1a_run.py`,
`host/stage_designs.py`). Point 11 of section 10 has them in the range. **The owner, 2026-12-16: they can wait.** They
are judged before the first write (S5.5), as was proposed, since S5.1 to S5.3 only read.

## 12. A review of S5.0, and what was changed for it (2026-12-16)

The owner gave a review of `afa0f0f` and the commit after it. It found nothing that endangers the board, and six points.
Each was held against the source, and the two on the behaviour of a program were run. All six stand.

1. **A mutant that could no longer be made.** The run of S5.2 had been added to the line of `host/s1a_run.py` that the
   mutant "the run of the fours is one of several" replaces. Corrected; every one of the list's places is found again.
   The tool had not shown it because it looks at a mutant's place when it comes to that mutant, and this one is among
   the 265.
2. **The label.** Section 4 says half-open; the chain, the rule and the schema said closed-book. They say
   `half-open` now: the candidates, the table, the confirmation and the rule. Nothing had been written with the
   other word but the prediction, which stays as it was committed; its README says what it is.
3. **The neighbour's frames** (`host/s5_rule.py`). "Not the neighbour's four frames" was asked of the lowest frame alone,
   so a LUT over three of the four passed, and a LUT in another column could fail by its offset. Now none of the
   LUT's four frame addresses may be one of the neighbour's four, and four frames that are not in one column are no LUT
   laid out so, for the prediction as for the rule. An empty list of places is answered and no longer an error.
   The prediction itself is unchanged.
4. **`frames` of `host/s5_judge.py`** refuses a result too short to hold its parameters by its own word. The chain
   gives it only results that passed, so no run could have met this.
5. **README**: the fifth design, this plan, and that the tests of the PL designs need Vivado's simulation models. Without
   them those tests fail; they are not skipped.
6. The branch was one commit ahead of `origin/main`: so it was, and it waits for the owner's word.

One test and six mutants more: 2,336 and 4,558.

The whole suite passed on `8db0c25` in one process (2026-12-16T07:51:37Z to 08:33:30Z, 2,336 tests, 2 skipped, 2,509 s),
and that commit was pushed on the owner's word. **The mutant tool** then judged the 62 mutants of the three programs
changed here and the one made again, on `8db0c25`, eight jobs, 08:33:48Z to 11:22:09Z, exit 0: **62 judged, 62
killed**, none survived, the eight copies restored and passing
(`evidence/host_checks/mutants_2026-12-16_s5_0_review.txt`). It was the tool of the repository with its list narrowed to
the 62 from outside, since they do not stand next to each other in it.

**The card** (2026-12-16, on the owner's word, given for when that judging was without fault): the thirty-three files
were copied to the first partition of the board's card in a card reader, the card known by its `cardid`. After the
partition had been unmounted and mounted again, read only, each was read back and has the sha256 of `pl/s5a/build.json`;
the 347 files that were there before are unchanged; 251 MiB are free. The board waits for a word of its own.

## 13. S5.1 on the board: 32,768 candidates (2026-12-16)

**The owner, 2026-12-16**: the devices to be looked at, then the first run, and all of S5.1 if nothing is wrong with it;
the push after all have run and been looked at. I take "all" to be the sixteen runs of S5.1. S5.2 is put to the owner.

Sixteen runs under `zero` and `one`, every one PASS, 17:19:41Z to 18:19:35Z with the pause for the first commit: 51 minutes
of runs where section 11 said about 55. No restart, no bit 5, no piece asked for twice. `evidence/s5_1_17A6/RESULT.md`
has the details.

**32,768 bits of block type 0 differ between the two, and the design has 32,768 cells.** Each is zero with the cells
zero. They lie in frames 26 to 29 of 34 columns of the census, and in frames 32 to 35 of six of these as well. In the 22
pairs of a column and a half for which a column was predicted, the numbers are the prediction's.

So no bit beside the cells hangs on an odd number of them — if the candidates are the cells, which the number suggests
and does not prove. The made-up device of section 11 had 144 such bits. A bit that is the sum of an even number
does not show between all zero and all one; it is no candidate, and cannot be taken for a cell in S5.2.

Outcome 1 of the chain; nothing halts. The candidates can be read in one run of 92 reads, so **S5.2 is thirty runs, one
for each of `d0` to `d14` and `w1` to `w15`**, as planned.

## 14. S5.2 on the board: a place for each cell, one rule, and one form of the prediction wrong (2026-12-16)

**The owner, 2026-12-16**: S5.2 may go on the board. `8c6f68c` had been pushed after the whole suite had passed on it in one
process (18:24:12Z to 19:05:55Z, 2,337 tests, 2 skipped).

Thirty runs, every one PASS, 19:06:31Z to 20:16:25Z. `evidence/s5_2_17A6/RESULT.md` has the details; what it comes to:

1. **Each of the 32,768 cells has one place** (`table.json`). The digits alone gave it; `w1` to `w15` found nothing to
   part and agreed with every place.
2. **One rule at all 128 sites** (`rule.json`), the two kinds of pair alike. At a column of sites of even number the LUTs
   begin at frame 32 of its column of the census, at one of odd number at frame 26. Both kinds of pair had been sampled
   for themselves after what S3 taught; here they do not differ.
3. **Six forms of the prediction were right at every LUT they spoke of; the moves were wrong at all 512.** They had been
   taken over from the memories of SLICEM sites. The bit within the half word is as said; the four frames come in
   another order, which no exchange or inversion of address lines turns into the one predicted. A rule measured at one
   kind of site was again not the rule of another, as in S3. The cells were found without the prediction, so nothing
   has to be taken back.
4. **The bits that move and are no candidates**, 2,184, are bits 0 to 12 of word 50 of the 184 frames with candidates: as a
   check word would be. It answers what section 13 left open.

**What follows for S5.4**: the plan turns over bits of SLICEL LUTs by this table and not by S2's moves, as section 4
has it. Nothing in the plan changes.

**S5.3** is eight runs of `w16`, read whole, about 30 minutes: the table against a member it was not made from, and in all
of block type 0. `table.json` is in git before it, as the chain asks.

## 15. S5.3 on the board: the table holds (2026-12-16)

**The owner, 2026-12-16**: S5.3 may go on the board; S5.2 and S5.3 are pushed together.

Eight runs of `w16`, every one PASS, 20:35:00Z to 21:00:42Z. **All 32,768 cells read as the table of S5.2 says**, under
contents that had no part in making it; the table was in git before. In all 3,864 frames nothing else is other than
under `zero` or under `one` but bits 0 to 12 of word 50 of the frames that hold the cells.
`evidence/s5_3_17A6/RESULT.md` has the details.

**The round that only reads is done**: S5.1, S5.2 and S5.3, 54 runs, all PASS, two and a half hours of board time. The first
question of section 2 — where each cell of an ordinary LUT is, and how that carries from site to site — is answered
for the 128 sites measured.

**Next is the round that writes**: S5.5, then S5.4 (section 5), neither built. Before its first write the 265 older mutants
put off in section 11 are judged; building, judging and each step on the board are put to the owner as they come.

## 16. S5.5, the host side as built (2026-12-16; nothing of it on a board yet)

**The owner, 2026-12-16**: the host side of S5.5 can be built. That is this section, and no more: no write has been sent.
The files are `host/s5_5_states.py` (the rule and the lists), `host/s5_5_judge.py`, `host/s5_5_chain.py`, the three sets
`s5_5r0` to `s5_5r2` in the run script, and the twin's model of a write under `s2b`. **The image is the one that
ran in round 2 of S4.4e and in S5.1 to S5.3 (`0276edae`); it is not changed.** The bitstream is `s2b` as it is on the card.

### The rule for the cells

The eleven sites of section 6 in the order of their columns, i from 0 to 10; four to a run, the last run three. So X10
and X12 are in run 0.

At site i, for each memory k from 0 to 3, one cell:

- in the (i mod 4)-th of the four frames S2.5 found the site's cells in, the same frame for all four memories (the
  image lets a run write four addresses);
- among that memory's sixteen cells there, in the order of their RAM address, the first from the i-th on, going round,
  that `s2b` loads with the value (i + i div 4 + k) mod 2.

That gives 44 cells, 22 loaded with one and 22 with zero, and every memory in every frame with both values. The term
i div 4 is there because without it the value went with the frame: a first form of the rule had memory 0 in frame 0
always with the same value. The cells are printed by `host/s5_5_states.py`, and come from the committed map alone.

### What a run does

| run | sites | writes | reads a state | records | result, words |
|---|---|---|---|---|---|
| 0 | X10Y7, X12Y44, X16Y80, X20Y81 | 32 | 74 | 394 | 238,678 |
| 1 | X24Y18, X28Y55, X30Y92, X32Y29 | 32 | 76 | 400 | 241,558 |
| 2 | X34Y66, X38Y3, X42Y40 | 24 | 54 | 294 | 172,462 |

1. State 0, the design as loaded: the design is read, then the frames, then the design again.
2. Site after site, the cells of memories 0, 1 and 2: turned over by one write, turned back by the next. Then the cell
   of memory 3 of every site is turned over, and **stays** so while state 1's frames are read.
3. The cells of memory 3 are turned back, and state 2 is read.

After every write the design is read whole: each site of the run cell by cell, and over all 110 sites the register
`CHECK` at all 64 addresses (whether some, whether all, and whether an odd number of them give a one). So a write that
turned another cell of the run's sites shows as that cell; one that turned a cell of another site shows in `CHECK`,
unless two turned at one address of one memory. The frames of a state are every read that holds any of the 28,160 cells,
and the whole columns written, with the column of the next address where that is another one.

**User logic writes no cell.** A run may write two registers of the design, the number of the site read and the address
(`0x00001010`), and the design's own count of writes to its RAM is held to zero.

### Three things that have not been done before

- **One site read by itself.** The runs of S2.5 read `s2b` with every site selected at once and by `CHECK` alone; the
  way through `SITE` and the register of one site's outputs has been in simulation only. State 0 is its first use on
  the board, before any write: 64 addresses at each site of the run, held to the loaded words. If it reads otherwise
  there, the prober stops and nothing has been written.
- **Two of the eleven frames are the last of their column** (`0x00001323` in run 0, `0x004017a3` in run 1): the write's
  second frame, which the device is sent as it was read, is in the next column. S4.3 did such writes at its site, and
  they stayed as sent; here the columns are others.
- **Eleven columns**: every write so far was at the sites of `s2a`.

### What the judge holds a run to

- Every frame of every state, and every frame of the readings A, B and C: bit for bit to what S2.5 read with the design
  as loaded (its part 1, eight stored runs), with the bits that stand turned over at that moment.
- The design: every reading to what the loaded words and the writes before it give.
- `IDCODE`, `CTL0` as in S3.0, `COR1` as in S4.0. `STAT` and `COR0` are not held to those of S3.0, which were read under
  another design; they are recorded beside them, must read the same all through a run, and the chain halts where a later
  run reads them otherwise than run 0.
- A cell **follows** when both its writes went through whole, the bit read as it was to before and after each, and the
  design read the cell as loaded, turned over, and as loaded again, at every reading.

**Bit 5 of the status, said beforehand.** From S2.5's stored runs: 3,864 frames, as loaded; 3,816 were in a read that
left the bit quiet, 28 raised it, and of 20 the stored reads do not decide it. Nothing stored contradicts the rule of
S4, which is what is said here: a frame with an odd number of ones raises the bit. One that differs in one bit from content
that was read quiet is such a frame, since no content that was read quiet has an odd number. Where a read holds only frames known to be quiet it is said not to show; where one is
known to raise it, to show; else nothing is said, which is so of 14, 24 and 25 records of the three runs. A bit 5 other than said
is no fault of a passing run, but the chain halts at it.

### What may come out

1. All 44 cells follow, and nothing else moves: at one site in each of eleven columns the bits found by reading are
   the cells. The table is `write_table.json`, label half-open.
2. The bit stays as written and the design does not read it: S2.5's place for that cell is not the cell. The prober
   stops at the first such reading.
3. Reading C is not what was sent, or another frame moved: the prober stops, or the judge fails the run.
4. The design reads another cell turned over: S2.5's table is wrong at that site. X10 and X12 would be the first to show it.
5. Bit 5 other than said, or `STAT`/`COR0` other than in run 0: a passing run, and a halt; going on is the owner's to say.

After 2, 3 or 4 the board is switched off and on by hand, and nothing is run again.

**Run 0 is made alone**, and no other is started before it is committed as it stands.

**Board time**: by the length of the results, seven to seven and a half minutes for runs 0 and 1 and about six for
run 2; with the look at run 0 between, half an hour.

### What the twin showed

With the frames, the census and the map as the board gave them, and a write as the model has it, the three runs pass
with 16, 16 and 12 cells following and bit 5 as said. Nineteen faults of the twin were put into run 0: sixteen fail
the run, one (`wbit5`) is a passing run at which the chain halts, and two change nothing in these runs — a second frame
written as it was read (`wpad`), and a cell that takes no one from user logic (`bstuck`), which writes none here. The
model's answer to a write is ours; whether the device answers so is what the runs are for.

### Tests and mutants

Fifty-six tests of its own: `tests/test_s5_5_host.py` (the rule, the lists, the sets, the judge, the twin with and without
faults, results tampered with) and `tests/test_s5_5_chain.py` (a run through the run script on the pretend board, and the
chain). The whole suite has 2,395.

The mutant list has 4,697, of them 139 new. In a quick screen of mine 130 of the 139 were killed, one made a chain
that never ended (its test now says so at the second run), and eight lived: for
seven the tests were made sharper, and one showed a condition of the judge that could never decide anything, which
was taken out. The seven, and three written anew in place of the mutants of that condition, were then killed, and so was the one without an end.

The whole suite passed shared out over copies on 2026-12-16: 2,395 tests, 5 skipped, 1,282 s. After it one test was
changed, the one for the chain without an end; its file was run again and passed.

**The mutant tool** judged 409 on `1144a11`, on the owner's machine with eight jobs: all there are of the five files — the
139, the 265 put off in section 11, and five of `host/s1a_run.py` and `host/stage_designs.py` that had been judged with
S5.0, since the first of the two was changed here again. **409 judged, 409 killed**, each by its nearest tests alone;
none survived; the eight copies restored and passing. It ran from 2026-12-16T23:46:36Z to 2026-12-17T11:36:57Z, exit 0,
and stood still from 09:05:52Z to 09:08:11Z, at the owner's wish, between the last judgement and the check of the
copies. The record is `evidence/host_checks/mutants_2026-12-16_s5_5.txt`. Nothing is put off any more.

## 17. S5.5 on the board: 44 of 44 cells follow (2026-12-17)

**The owner, 2026-12-17**: S5.5 may go on the board; the push after it, all together. The whole suite had passed on `9610258` in one
process (11:38:34Z to 12:36:11Z, 2,395 tests, 2 skipped).

Run 0 alone, read and committed (`4b03c59`), then runs 1 and 2: every one PASS, 17:32:50Z to 17:54:40Z.
`evidence/s5_5_17A6/RESULT.md` has the details; what it comes to:

1. **Outcome 1 of section 16.** At one site in each of eleven columns the bits found by reading are the cells: each of the 44 was
   turned over by a write and back by a second, the design read it so, and nothing else moved, in the frames or in
   the design. What S4 handed on is answered, **X10 and X12 with it**.
2. **The three things that had not been done before** went as they were to: a site read by itself, a write at the last frame of two more
   columns, and writes under a design other than `s2a`.
3. **Bit 5 as said** at the 417 records it was said for. Of 63 nothing had been said, and it showed at every one of them.
   That is more than the rule of section 16 gives, and belongs in the rule S5.4 needs before its first write.

**Next is S5.4**, the same question for the SLICEL LUTs: not built. Its building, its rule for bit 5, its mutants and its runs are
put to the owner as they come.

## 18. The rule for bit 5 (2026-12-17; set down before any write of S5.4)

Section 5 asks for it before the first write, and section 17 handed it what S5.5 had left open: 63 records of which
nothing had been said, and the bit at every one.

**The rule**: after a read bit 5 shows if one of the frames read has other check bits than its content gives, and
not otherwise. This is candidate (d) of `docs/s4_plan.md`, section 43. What was stored when S4 asked did not determine the check;
the thirty-three members of `s5a` do, since S5.2 had shown which bits it is: thirteen, in word 50.

- `host/check_word.py` solves for the check from the raw words of S5.1 to S5.3 and reads nothing else. 5,640 contents, of which
  3,208 make the map; the other 2,432 had to follow from them, and did.
- Held to the status after all 60,446 stored reads since S2.2: 7,809 said to show the bit and showing it, 52,637 said not to
  and not showing it, **no exception, and none of which nothing could be said**. 53,786 of them are of runs the map was not
  made from.
- One place turned over always shows, and so do two or three in one frame: no two of the check's words are alike, and all
  are odd.

**What it says for S5.4.** Under `w16` as loaded every frame is right, so every read is quiet. The prober sends a frame back with one bit
turned over and the thirteen bits as they were, so the frame is then wrong. Bit 5 is therefore said to show after every read that delivers a
frame in which a cell stands turned over — reading C of a write over, A and B of the write back, and the reads of
the state between — and after no other. The judge works that out for each record from S5.3's frames and the map, and not from
what the run read.

**If it is wrong**, the run passes and the chain halts: the rule then fails at frames written by us, and that is a
finding. `evidence/check_word_2026-12-17/RESULT.md` has the numbers and what they do not show.

## 19. S5.4, the host side as built (2026-12-17; nothing of it on a board yet)

**The owner, 2026-12-17**: the host side of S5.4 can be built. That is this section, and no more: no write has been sent.
The files are `host/s5_4_states.py` (the rule and the lists), `host/s5_4_judge.py`, `host/s5_4_chain.py`, the fourteen sets
`s5_4r0` to `s5_4r13` in the run script, and the twin's model of a write under `s5a`. **The image is not changed** (`0276edae`).
The bitstream is the member `w16`, the file S5.3 read, which is on the card.

### The rule for the cells

- **Runs 0 to 7: site 0 whole**, `SLICE_X11Y7`, 256 cells. A run is one word of one frame: 32 cells, 64 writes. The table has the
  site's cells in four frames and two words.
- **Runs 8 to 13: sites 1 to 22**, four a run, the last run two: with site 0 one site of every column the design uses. One
  cell of each of the four LUTs. Site i: its cells are taken in the (i mod 4)-th of its four frames. LUT k of it: from the
  i-th cell of that frame on, the first that is loaded with (i + i div 4 + k) mod 2. So every LUT of a site occurs in all four
  frames with both values.

344 cells, 688 writes. The places are S5.2's, as section 14 asks, and not S2's moves.

### What a run does

As S5.5's: before; the cells, each over and back but the last of every site; those over together, and the frames read while they
stand; back, and the frames again. Never two bits of one frame.

- **The design cannot write its LUTs**, so no write by user logic has to be kept out or counted. What the list writes is the two
  registers that select what is read.
- After each write: the 32 LUTs of every word of outputs in which the run has cells, at all 64 addresses, and CHECK at
  each, whose parity runs over all 512 LUTs. **Around the frames of each state: every one of the 32,768 cells.** To read them all
  after every write would be 137,000 readings, and a list has 32,768 entries.
- The frames: the written columns whole, and a share of the 92 reads with cells, so that each part sees every frame with a
  cell in all three states. The result has no room for all of them in each run.

### What the judge holds a run to

What S5.5's does (section 16), with S5.3's frames for "as loaded", S5.2's table for the places, and the rule of
section 18 for bit 5. A record of which nothing could be said would halt the chain too; by the map there is none.

### What may come out

1. All 344 cells follow: the write stays, the design reads that cell turned over and no other, and the write back undoes it.
2. The bit stays as written and the design does not read it: the table's place for that cell is not the cell.
3. Reading C is not what was sent, or another frame moved: the prober stops, or the judge fails the run.
4. The design reads another cell turned over: the table is wrong at that site.
5. Bit 5 other than said, or `STAT`/`COR0` other than in run 0: a passing run, and a halt; going on is the owner's to say.

After 2, 3 or 4 the board is switched off and on by hand, and nothing is run again.

**Run 0 is made alone**, and no other is started before it is committed as it stands. **Board time**: by the length of the
results about an hour and forty minutes, and the look at run 0 between.

### What the twin showed

With the frames, the census and the table as the board gave them, and a write as the model has it, the fourteen runs pass, all
344 cells following and bit 5 as said. Seventeen kinds of fault
were put in: fifteen fail the run, one (`wbit5`) is a passing run at which the chain halts, and one (`wpad`, a second frame written
as it was read) shows nowhere. The model's answer to a write is ours; whether the device answers so is what
the runs are for.

### Tests and mutants

Seventy-four tests: `tests/test_check_word.py` (the map made again from the stored frames, and held to the stored reads),
`tests/test_s5_4_host.py` and `tests/test_s5_4_chain.py`. The whole suite has 2,470.

The mutant list has 4,880, of them 183 new. In a quick screen of mine, with the nearest tests only, two lived. For one a test
was missing and was written. The other changed a condition that could never decide anything, which was taken out. One was only slow and was dropped. The others were
killed, and so was the one written in place of it. This is not the tool's verdict: **the new mutants, and all those of
`host/s1a_run.py`, which was changed here again, are to be judged by the tool before the first write**, where and
when is the owner's to say.

### A review of it (2026-12-17)

The owner had `f652b04` reviewed by another reader: nothing that stands in the way of a run, three small faults and two remarks.
Each was held against the source; the three are changed.

1. **Where a write leaves nothing, the verdict said that bit 5 was not as said.** That is so, and stays: "as said" means said beforehand, and not from what the
   run read (section 18). But it does not tell a rule that fails from a write that failed. The verdict now has beside it, held to nothing, whether the bit is as the
   frames say that the run did read. The change proposed was to take a cell for turned over only where reading C is what was sent.
   That is wrong where the bit is turned over and another moves with it: C is then not what was sent, and the bit does show.
2. **Where `STAT` and `COR0` both read otherwise than in run 0, the chain halted and named only the first.** It names both. The chain of
   S5.5 does the same and is left: that step is done.
3. **A test asked of every run ever stored that bit 5 be as the map says.** A run of S5.4 in which it is not would be a finding, and would
   have failed the suite. The test now holds the map to the runs that were stored when it was made.

The remarks: the mutants that are still to be judged, now 448 with those of these changes and the next; and `docs/results.md`, which now says that S5
is not in it.

**The making of the sets was slow, and is faster (2026-12-17).** Many tests make all the sets anew, and the fourteen of S5.4 had taken that from 2.0 to 4.2
seconds each time, half of it for what `CHECK` reads at one address after the other. `checks_of` takes all 64 at once: 2.9 seconds, and the 154 sets
come out byte for byte as before.

**The mutants judged (2026-12-18 and 19).** The tool judged 448 on `de4d3f3`, on the owner's machine with eight jobs: all
there are of the five files that S5.4 added or changed (`host/check_word.py` 39, `host/s5_4_states.py` 48,
`host/s5_4_judge.py` 55, `host/s5_4_chain.py` 37, `host/s1a_run.py` 269). **448 judged, 448 killed**, each by its nearest
tests alone; none survived; the eight copies restored and passing. It ran from 2026-12-18T17:56:53Z to
2026-12-19T14:25:53Z, exit 0. The record is `evidence/host_checks/mutants_2026-12-18_s5_4.txt`. Before it, on a Colab
machine, the whole suite passed on `de4d3f3` in one process (ending 2026-12-18T00:56:01Z, 2,470 tests, 2 skipped,
7,694 s); the mutant tool there had judged none when the machine was lost.

## 20. S5.4 on the board: 344 of 344 cells follow, and bit 5 as it was said (2026-12-19)

**The owner, 2026-12-19**: S5.4 may go on the board. Of the whole suite in one process before a run on the board, the owner
said that it counts as made: it passed on `de4d3f3` on the Colab machine, and again in each of the eight copies at the close of the
mutant run; the two commits after that, `56deb10` and `ad75f15`, change records, documents and one comment.

Run 0 alone, committed as it stood (`69e64f9`) and then read; then runs 1 to 13 (`ec39ff2`): every one PASS, 15:04:50Z to
16:47:36Z. `evidence/s5_4_17A6/RESULT.md` has the details; what it comes to:

1. **Outcome 1 of section 19.** The bits S5.2 located by reading are the cells: at `SLICE_X11Y7` all 256, and at one site of each
   of the 22 other columns one cell of each of its four LUTs. Each of the 344 was turned over by a write and back by a second, 688
   writes in 26 frames; the design read it so, and nothing else moved, in the frames or in the design. One of the frames is the
   last of its column (`0x004015a3`): as everywhere.
2. **Bit 5 came as the rule of section 18 said beforehand.** It was said for 1,062 of the 5,231 records; it showed after those
   and after no other, and of no record was nothing said. Until now the rule had been held to stored runs only. What the device
   computes for the thirteen bits is still not said: the map is solved from what was read.
3. **`STAT` and `COR0`** read in all fourteen as in run 0, which is what they read under `s2a` and `s2b`. No stop, no anomaly, no
   restart; no piece of a result had to be asked for again.

A test takes the chain again from the raw words and holds every frame of every state to S5.3's frames
(`tests/test_board_evidence.py`); the whole suite has 2,471. Only the three test files that read the stored runs were run for this
record; the whole suite in one process is due before the stage is closed.

**What is left of S5**: the pins (section 7, S5.6), which are a proposal of their own and not begun; and the grading at the end of the
stage, which the owner calls for.

## 21. S5.6, the pins: the proposal (2026-12-20; left as it was put to the owner — section 22 has what was decided and built)

Section 7 has the outline and my reservation. `docs/roadmap.md`, step 1, has what the owner set on 2026-12-19: the step is
wanted as the instrument for the later work on routing, and it is to be a measurement that can fail — the judge is not given
the netlist, what the design holds is committed beforehand and opened for the comparison only, there are controls that must
come out empty, the result has the cost of an edge, and the design names its die. This section is the proposal for it, as it
is put to the owner. What is decided comes in a section after it.

### What it is to deliver

1. **A graph found by the device**: for every pin of every probe LUT, what drives it — the output of another probe LUT, or a
   bit of a register of the design.
2. **Two counts**, after the graph is committed and held to what the design holds: edges missed, and edges that are not
   there.
3. **What an edge costs**, in writes and in board time. A plan for routing needs that number first.
4. **A design that names its die**: every run record has what `DNA_PORT` read.

### The measurement

**Six members, and in each a LUT tells one of its pins.** In member `p<j>` every probe LUT holds binary digit j of the
address: its output is what stands at its pin j, whatever stands at the other five. These are the contents of `d0` to `d5`
of `s5a`.

**The base: the address register at zero.** Then every pin that hangs on the register is zero, so every LUT gives zero, so
every pin that hangs on a LUT is zero: all pins and all outputs are zero in every member, **whatever the nets are**. The same
with all six bits at one. Nothing of the netlist is needed to say it, and it is held before anything is written. What it
rests on is that every pin of a probe LUT hangs on the register or on a probe LUT, and that no net goes round; the design is
made so, and where it is not so the base readings show it.

**Turning a source.** At the base every LUT stands at address 0. The cell at address 0 of LUT x is turned over by one write:
x gives one. In member `p<j>` the LUTs that then read otherwise are those whose pin j the net of x reaches — and those whose
pin j *they* reach, and so on. A second write turns the cell back. A bit of the register is turned by a write to the
register, without a write to the device.

**Reading the graph.** For pin j of LUT y, take every source — LUT or register bit — whose turning turned y in member
`p<j>`. Each pin has one driver, so these lie in a row, each turning what the next turns and more; the last of the row is the
driver. The programs ask for exactly that: the sets one within another, and for each of the pins one driver. A pin with no
driver found, or with two, or with sets that do not lie so, is in no graph and is listed.

**The same cell in every member.** A LUT is turned at address 0 in all six, so 64 bits of the device are ever written, each
twelve times.

**Why six members and not fewer.** With one bit of output a LUT answers one question a member. Six digits read the whole
address the load goes to, so a net on two pins of one LUT reads as those two pins. Four members with a code for each pin
would save a third of the runs; a net on two pins would then read as "more than one" and not as which. One member alone
would need the load's cell found by writes, some hundreds for each load.

### The design

`s5b`: **64 probe LUTs at 16 sites of `s5a`**, the sites 5k and 5k + 46 of its rule for k from 0 to 7:

| k | sites | column |
|---|---|---|
| 0 | `SLICE_X11Y7`, `SLICE_X11Y9` | odd, beside a column of SLICEM sites |
| 1 | `SLICE_X18Y92`, `SLICE_X18Y94` | even, in a pair of SLICEL columns |
| 2 | `SLICE_X25Y77`, `SLICE_X25Y79` | odd, beside SLICEM |
| 3 | `SLICE_X33Y62`, `SLICE_X33Y64` | odd, beside SLICEM |
| 4 | `SLICE_X40Y47`, `SLICE_X40Y49` | even, in a pair of SLICEL columns |
| 5 | `SLICE_X14Y32`, `SLICE_X14Y34` | even, in a pair of SLICEL columns |
| 6 | `SLICE_X21Y17`, `SLICE_X21Y19` | odd, beside SLICEM |
| 7 | `SLICE_X27Y2`, `SLICE_X27Y4` | odd, in a pair of SLICEL columns |

- **Why sites of `s5a`**: the same sites, positions and locked pins, so the cells are the ones S5.2 located and S5.3
  confirmed. A turn that does not follow is then a fault of this step and not of a rule carried to sites it was not measured
  at. `SLICE_X11Y7` was written whole in S5.4 and four of the others at one cell a LUT; eleven have been read only.
- **Why two neighbours a column**: by the table the cells at address 0 of the four LUTs of a site lie in one frame and two
  words, and the two sites of a pair in the same frame. The image lets a run write four addresses and eight words, which is
  four sites: a run has two of the pairs. Three pairs lie in the upper half of the device and five in the lower.
- **All 64 LUTs are turned, and all 64 are read.** So every LUT is asked both ways: what it reaches, and what reaches it.

**What the nets are to have**, so that the sample can tell apart what it is asked about. The rule that makes them is in the
generator, with a seed; about a quarter of the 384 pins hang on LUTs and the others on the register.

- LUTs that feed nothing: at least one in each pair of sites.
- Nets of one load: within the site; to the neighbour site; to another column of the same half; to the other half.
- Nets of two, four and eight loads, and one of sixteen, with loads in several columns.
- A net on two pins of one LUT. A LUT with three of its pins on three LUTs.
- Rows of three LUTs, one feeding the next: through the same pin number, where the third turns with the second and the
  reading has to part them; and through different pin numbers, where it must not turn.
- Three LUTs of which the first feeds the second and the third, and the second the third.
- Pins on a bit of the register that is not of their own number.

Every pair of LUTs with no net between them is a control that must come out empty: of the 64 × 384 askings some hundred are
edges, and the others must show nothing.

**The registers**, within the eight offsets of the designs before, so that the image runs it:

| offset | | |
|---|---|---|
| 0x00 | `ID` | a word of its own |
| 0x04 | `WORD` | which 32 of the 64 outputs `LUT_DATA` answers for |
| 0x08 | `COUNT` | as before |
| 0x0c | `LUT_ADDR` | the six bits the pins hang on |
| 0x10 | `LUT_DATA` | 32 outputs |
| 0x14 | `ONE` | written: the number of a LUT; read: that LUT's output alone |
| 0x18, 0x1c | `DNA` | the 57 bits `DNA_PORT` gives, shifted out once after the design is loaded, and a bit that says it is done |

`ONE` is there for the prober's sake. What `LUT_DATA` reads after a turn cannot be said beforehand without the nets, so the
list can only have it recorded. What the turned LUT itself reads can be said: one after the write over, zero after the write
back. Through `ONE` the list holds that, and **the prober stops at the first write the design does not read**, as it did in
S5.4. `CHECK` of `s5a` is left out: two words of `LUT_DATA` are all 64.

**The family** as in `s5a`: one placed and routed design, then only the contents of the 64 LUTs are changed, once for each
member. The build script holds site, position and pins of every LUT, that no LUT was made twice, and that every net is
routed alike in all six.

**Not proposed: seeing the loads through capture.** A flip-flop behind each LUT, `CAPTUREE2` and readback would see a load
that has no register to read it, which routing may want one day. It is a step of S3's kind on top of the writes, and the
flip-flops of these sites are located at the sites of `s3b` only. It is noted for the proposal of the routing project.

### What no program of the finding is given

The nets are in one file of the design, `pl/s5b/nets.json`, written by the generator and committed with the build. It is read
by the build script, by the bench, by the twin where a test lets the twin stand for this very design, and by the program that
compares. **The lists, the judge, the program that reads the graph and the chain do not read it**: a test holds that, as tests
hold the database's names out of the programs. They are given the design's registers, its sites, the members' contents, S5.2's
table and the census.

In the tests the made-up devices have other nets than `s5b`, drawn anew, and with faults put in: an edge the device does
not have, an edge that goes elsewhere, a pin that hangs on nothing. The finding is held to each of those.

The comparison is a program of its own and the chain's last part. It runs only where the graph found is in git.

**On what the author knows**, as in section 4: the nets are the author's own, and no claim of ignorance is made. What is
kept is that no program which finds the graph has them, and that the graph is committed before it is held to them.

### The steps

| part | what | writes | runs | board time, about |
|---|---|---|---|---|
| S5.6.0 | host side, design, build, the nets committed; six bitstreams to the card | no | – | the card in a reader |
| 1 | each member as loaded: the frames of the eight columns whole, the base readings, each bit of the register turned | no | 6 | 15 min |
| 2 | every LUT turned over and back, in every member | 768 | 24 | 1 h 45 min |
| 3 | the graph held to the nets | no | – | no board |

Where the numbers come from: a write is five records of 480 words, 2,400 words of the result; the stored runs come back at
about 615 words a second with about a minute a run beside (run 13 of S5.4: 130,202 words, four and a half minutes). A run of
part 1 has 96 reads and some 52,000 words; a run of part 2 has 32 writes and 36 reads in each of two states, some 119,000
words. These are estimates made before anything is built; the as-built section has the numbers of the lists.

**Part 1** reads and writes nothing to the device. It gives: through S5.2's table, what each of the 64 LUTs holds, which must
be the member's digit — **the table held under a second design**, and which member is loaded taken from the device; that the
base readings are all zero and all one; which pins follow which bit of the register; the frames as loaded, to which part 2 is
held; `DNA`. Its first run is made alone, committed and read.

**Part 2**, a run: one member, two pairs of sites, sixteen LUTs. Before: the base readings and the frames. Then LUT after LUT:
a write over, `ONE` held to one and all 64 outputs recorded; a write back, `ONE` held to zero and all 64 recorded. After: the
base readings and the frames. Never two cells stand turned over. The frames are the two columns written, whole, and every
read that delivers a cell of the other LUTs. The judge holds every frame of both states and of the readings A, B and C to
part 1's, with the one bit that stands turned over; `IDCODE`, `CTL0`, `COR1` as before; `STAT`, `COR0` and `DNA` to run 0 of
part 1. **A verdict says nothing of edges**: a run passes when every turn was read by the design and nothing else moved in
the frames. Its first run is made alone, committed and read.

**The writes are of S5.4's kind**: to a cell this project located, of a LUT of the probe design, one bit a write, turned back
by the next. **The image is not changed** (`0276edae`).

### Bit 5

Part 1 records it. The members of `s5a` read quiet as loaded, and the rule of section 18 says the same of any frame the
device was loaded with; whether the map can speak for every frame of `s5b` is known when part 1 is in. For part 2 it is
said beforehand, in a section of its own after part 1 and before any write, as section 18 was: after every read that
delivers a frame in which a cell stands turned over, and after no other. Other than said is a passing run and a halt.

### What may come out

Part 1:

1. In each member every LUT holds the member's digit by the table, and the base readings are as said. Part 2 can be put to
   the owner.
2. A LUT holds otherwise: the table does not hold under this design, or the build is not what was asked for. A halt, and no
   write.
3. A base reading is not all zero or all one: a pin hangs on something the method does not turn. A halt, and no write.

Part 2:

4. All 384 turns are read — 64 LUTs in six members —, nothing else moves, and each of the 384 pins has one driver: the
   graph, label half-open.
5. A turned LUT does not read turned: the prober stops there.
6. Reading C is not what was sent, or another frame moved: the prober stops, or the judge fails the run.
7. The turns are read, and a pin has no driver, or two, or the sets do not lie one within another: no halt; the pin is
   listed, and the graph is without it.
8. Bit 5 other than said, or `STAT`, `COR0` or `DNA` other than in run 0 of part 1: a passing run and a halt; going on is
   the owner's to say.

After 5 or 6 the board is switched off and on by hand, and nothing is run again.

Part 3:

9. The graph is the design's: none missed, none that is not there.
10. It is not: each difference is listed with the readings it comes from. Whether the instrument or the build is at fault
    is then looked into; nothing is changed afterwards to make the two agree, and no run is made again for it.

### What it will cost, and what an edge costs

- **768 writes in 24 runs, two hours of board time with part 1**, and six bitstreams of two megabytes on the card.
- **For one net, where it ends at all 64 LUTs and all their pins: twelve writes**, two in each member, about fifty seconds of
  results. **For one net at one pin number: two writes** under one member, about eight seconds. Loading a member and the
  frames around the writes come to it, some two minutes a run.
- The result will give these as measured, for each run.

### What S5.6 will not show

- A routing bit, or anything of the fabric that the design did not put there: the graph is the netlist of our own design,
  read back from the device. My reservation of section 7 stands. What the step is for is that the instrument is tried,
  against a graph it was not given, before routing needs it.
- A load that is no probe LUT with a register behind it; the second output of a LUT; a net driven by anything but a probe
  LUT or the register.
- A pin at any state but the base: every edge is seen with all other pins at zero.
- Sites other than sixteen of those S5.2 measured; a second die.

### What has to be built

1. `pl/s5b`: the generator (sites, nets, members, constraints, description, `nets.json`), the register file with `ONE` and
   `DNA`, the bench, the build script with its checks. The bench needs Vivado's model of `DNA_PORT`, which the server and a
   Colab machine do not have yet.
2. The twin: a design of 64 LUTs whose nets a test chooses, `ONE`, `DNA`, and the faults named above.
3. `host/s5_6_states.py` (the lists of both parts), `host/s5_6_judge.py`, `host/s5_6_find.py` (the graph, from the stored
   runs alone), `host/s5_6_chain.py`, `host/s5_6_compare.py`; a schema for the graph; thirty sets in the run script.
4. Tests and mutants of all of it. The run script is changed again, so its 269 older mutants are judged again with the new
   ones: the last such batch, 448, took twenty and a half hours with eight jobs on the owner's machine.

### For the owner

1. **Six members, one pin a member; every LUT turned at address 0 by a write, every register bit by the register.**
   *(Recommended.)* *The other ways:* four members with a code for each pin — sixteen runs for twenty-four, and a net on two
   pins of one LUT is no longer read as which two; or at the base of all ones as well — twice the writes, for the other
   direction of every turn.
2. **`s5b`: 64 LUTs at sixteen sites of `s5a`, two neighbours in each of eight columns.** *(Recommended.)* *The other ways:*
   32 LUTs, an hour, and few of each kind of net; 128 LUTs, four hours; or sites `s5a` does not have, by the rule of S5.2 —
   that would try the rule where it was not measured, and a turn that does not follow would then have two causes. The rule
   is held to all sites in S6.
3. **The kinds of nets as listed**, about a quarter of the pins on LUTs, the rule and its seed in the generator, `nets.json`
   committed with the build and before any run.
4. **The loads are read through the design's registers**, and not through capture. *(Recommended; capture is noted for the
   routing project.)*
5. **`ONE`**, so that the prober itself stops at a write the design does not read. *(Recommended.)* *The other way:* the
   register file of `s5a` as it is, and the judge alone sees it after the run.
6. **`DNA_PORT` in two registers, and its 57 bits stored as read.** The repository is public, and the number is the die's
   own. *(Recommended: as read — a second board is told from this one by it, and a reader can see that.)* *The other way:*
   only a hash of it in the records.
7. **Part 1, which only reads, before any write**; the first run of each part alone, committed, then read.
8. **Words for the board, one a part**: the card (in a reader, *recommended*); part 1; part 2. The rule for bit 5 in part 2
   is set down between the two.
9. **One round of building**, both parts and the comparison together, then one review by the owner's reader if the owner
   wants one. *(Recommended: the two parts share nearly all of the host side.)*
10. **Mutants**: the new ones before part 1 goes on the board; every one of the files changed, the run script's 269 among
    them, before the first write — as in section 11. Where they run, and whether the machine will be moved meanwhile, is
    asked when the list is known; it is about a day.
11. **Nothing of S5.6 is graded against the database**: its answer is held to the design's own nets, in part 3. The grading
    of S5 is step 2 of the roadmap and waits for the owner's word as before.
12. **The image is not changed**; if it has to be, the owner hears of it first.

## 22. Decided, and S5.6.0 as built (2026-12-20; the design, its six bitstreams and the host side; nothing of it on a card or a board)

**The owner, 2026-12-20**: all twelve points of section 21 as recommended, and the proposal (`8ab127d`) pushed on the owner's
word. So: six members and a write for every LUT in each; `s5b` with 64 LUTs at sixteen sites of `s5a`; the kinds of nets as
listed; the loads read through the design's registers; `ONE`; the die's number stored as read; part 1 before any write, the
first run of each part alone; one word for the card, one for each part; one round of building; nothing graded; the image
not changed (`0276edae`).

This section is that round: `pl/s5b`, the twin's model of it, `host/s5_6_states.py`, `host/s5_6_judge.py`,
`host/s5_6_find.py`, `host/s5_6_chain.py`, `host/s5_6_compare.py`, thirty sets in the run script, and the tests. **No card
has been written and no run made.** Where what was built is other than section 21 said, it is marked **other**.

### The design

`pl/s5b/make_s5b.py` writes the sites, the nets, the members, the constraints and the design's record from one rule and one
seed. The seed is 2: the first from 1 on from which the rule can be carried out (from 1 a net of several loads comes to lie
in one column, and the generator refuses it).

- **64 LUTs at sixteen sites**: sites 5k and 5k + 46 of `s5a` for k from 0 to 7, which are two neighbours in each of eight
  columns. S5.2's table has all of them, and the address-0 cells of a pair of neighbours lie in one frame.
- **The nets**: of the 384 inputs, 92 hang on a LUT and 292 on the address register; of those, 34 on a bit that is not of
  the input's own number (eight LUTs whose inputs are turned round by one to five). No net goes round: the LUTs are put in an
  order by the seed and a LUT is fed only by LUTs before it.

  | kind | how many |
  |---|---|
  | a net of 16 loads | 1 |
  | of 8 loads | 2 |
  | of 4 loads | 3 |
  | of 2 loads | 3 |
  | three LUTs, the first feeding the second and the third, the second the third | 2 |
  | a row of three through the same input number | 3 |
  | a row of three through different input numbers | 3 |
  | three inputs of one LUT on three LUTs | 2 |
  | one net on two inputs of one LUT | 3 |
  | one load: within the site, to the neighbour site, to another column of the same half, to the other half | 3 each |
  | LUTs that feed nothing | 18, at least one in every pair of sites |

  `pl/s5b/nets.json` is the design's own word of them. It is committed with the build, in the commit that has this section,
  and so before any run. The build script is given the same nets as `pl/s5b/placed.tcl` and holds every one of the 384
  inputs to them in the routed design; a test holds the two files alike.
- **The registers**: `ID` (`0x53354231`), `WORD`, `COUNT`, `LUT_ADDR`, `LUT_DATA`, `ONE` (written with the number of a LUT;
  read: that number, and in bit 31 what that LUT gives), `DNA_LOW` and `DNA_HIGH` (the 57 bits `DNA_PORT` gave, and in bit 31
  of the high word that all are in). A run may write three of them, `WORD`, `LUT_ADDR` and `ONE`: the word of what it may
  write is `0x00101010`.
- **Other: the register file waits.** The first build stopped at the script's check of the timing: a LUT may be fed through
  several others across the device, and that way was five nanoseconds longer than the one period it had. The register file
  now answers no read before four edges have gone by since a write, and the constraints give the way from the address
  register through the LUTs two periods. The second build has 2.361 ns of setup slack and 0.176 ns of hold slack at a
  constraint of 10 ns, which is twice the board's clock. The first wrote nothing.
- **Six bitstreams** of the one placed and routed design, `s5b_p0` to `s5b_p5`, 2,083,859 bytes each, their hashes in
  `pl/s5b/build.json`, the copies in `evidence/s5_6_build_2026-12-20/`. `host/stage_designs.py` stages them as it does the
  members of `s5a`. The bench (`pl/s5b/tb_s5b.v`, with Vivado's models of the LUT and of `DNA_PORT`) passes, and ten
  versions of the design that are broken in one thing each fail it, each at a check that names the thing.

### What a run does

**Part 1, six runs** (`s5_6_p0` to `s5_6_p5`), a member each. **Other, or rather not said in section 21: it is a run of
stage 10 with no write and no write block**, and not of the stage S5.3 used. So the five registers are read before and
after as in a run that writes, `STAT` and `COR0` under `s5b` are known before the first write, and part 2 is held to what
the same stage read.

- before the frames: the die's number; the base readings (the address register at all ones, then at zero, written and read
  back, and both words of outputs held to all ones and to zero); `ONE` held at each of the 64 numbers at both bases; each
  bit of the register turned alone from zero **and, other than section 21 said, from all ones too**, both words recorded;
  the counter twice;
- the frames: the eight columns in which the table has the cells, whole — 96 reads;
- after: the base readings, the number, the counter.

361 entries, 360 accesses, 108 records, 52,640 words. The list is the same for all six members: at the two bases every
member reads the same, and what the other readings are is recorded and held to nothing.

**Part 2, twenty-four runs** (`s5_6r0` to `s5_6r23`): run r is of member `p<r div 4>` and of the sixteen LUTs from
16 x (r mod 4) on, which are two pairs of neighbouring sites, so two frames. Two states:

- *before*: the number, the base readings, the counter; the frames; the base readings;
- *the turns*: for each LUT, the register at zero: a write that turns the cell at address 0 over; `ONE` held to one; both
  words of outputs and the counter recorded; a write that turns it back; `ONE` held to zero and **both words held to zero**
  (other: section 21 had them recorded; held, the prober itself stops where a turn does not go back). Then the base
  readings and the counter; the frames; the base readings and the number.

32 writes, 300 entries, 265 accesses, 36 reads a state (the two columns written, whole, which is 24 reads; and the sixteen
reads that deliver a cell of any of the 64 LUTs, four of which are among the 24), 244 records, 117,730 words. The block names two addresses, eight words and in them just the
sixteen bits. By the arithmetic of section 21 that is about a quarter of an hour for part 1 and an hour and forty minutes
for part 2. The driver sets down how long each run took (`times.json`), for the cost of an edge.

**The lists are free of the nets.** Outside the two bases nothing of the outputs is held; what is held is the registers
read back, the two bases, `ONE` of the LUT that was turned, and zero after its write back — each true of any nets that do
not go round.

### What the judge holds a run to

What the stage holds, and of the step, from the log and the records again:

- the three lists and the block are the step's own, made again from the design's record, the census and S5.2's table;
- every register read back; both bases as said; `ONE` of the number written; a LUT that is turned over gives one, in `ONE`
  and in its word of outputs; after the write back all 64 are zero; the counter goes on; the die's number is in, has no
  bit above its 57, and reads the same every time;
- `IDCODE`, `CTL0` and `COR1` as in S3.0 and S4.0, `RBCRC_EN` not set;
- **part 1**: by S5.2's table, read out of the frames, every one of the 64 LUTs holds the member's digit — the table held
  under a second design, and which member is on the card taken from the device (a run with another member's file fails
  and names the member whose contents they are);
- **part 2**: every frame of both states is the one part 1 read with the same member; the two frames of readings A, B and
  C of each write are part 1's with the one bit that stands turned over; the bit at the place reads as the table, the
  member and the writes before say; no edge of `INIT`.

A run of part 2 is given the frames by the run script from where part 1 is stored (`evidence/s5_6a_17A6`), and **cannot be
made, not even dry, before part 1 is stored**; its chain does not begin before part 1 is complete as stored, judged again
from its raw words, and committed.

**A verdict says nothing of what hangs on what**, and a test holds that it comes out the same for another device with
other nets. The table of a run of part 1 has, for each bit of the register from each base, the 64 outputs; of part 2, for
each LUT, the 64 outputs with it turned over and whether the turn "follows" (both writes whole and the list's, the bit
read as due all four times, `ONE` one then zero, its own output turned, all zero after).

**Set beside, and a halt though the run passes**: `STAT`, `COR0` and the die's number other than in run 0 of part 1; a bit
of the status outside the error mask other than bit 5; in part 2, bit 5 other than said.

### Bit 5

Part 1 sets it down and is held to nothing: after which records it showed, and beside that what the map of section 18 says
of the frames each record read.

**Other, to be decided after part 1**: section 21 has the rule for part 2 said in a section of its own after part 1. The
judge of part 2 is built with the rule of section 18 as S5.4's was — the map applied to part 1's frames with the bit that
stands turned over — and a run in which bit 5 is not so is a passing run and a halt. That section has still to be written
before any write, from what part 1 shows: whether the map has a word for every frame of `s5b` that is read (a record of
which it can say nothing is a halt), and whether the members read quiet as loaded. If it says something else than section
18, the judge is changed before the first write, and that is a change of a program with all that follows from one.

### The graph

`host/s5_6_find.py` is given the tables and nothing else. In member `p<j>` a LUT gives what stands at its input j, so
turning a source — a LUT by its write, a bit of the register through the register — turns every LUT that is reached from
it through inputs j alone. For LUT y the sources that turn it in `p<j>` are therefore its driver at input j, the driver's
driver, and so on up to a bit of the register: sets that lie one within another. **The driver is the source whose set is
the smallest.** An input goes on a list, and has no driver in the graph, when no source turns its LUT, when the sets do not
lie one within another, or when a bit of the register turned from all ones does not turn it as from zero.

The program then makes every reading again from the graph alone and counts those that come out otherwise
(`given_back`): with nothing listed there must be none.

Two things it cannot know, found while it was built:

- **A reading that is what a net gives is read as a net.** If a LUT is read turning another when no net joins them — a
  fault of the device, or of the table — the graph has an edge there. Where that second LUT feeds others, the readings do
  not come back from the graph and it shows; where it feeds nothing, nothing here can tell, and the comparison of part 3 is
  what holds it.
- **An input that hangs on nothing** stops part 1 in its own member, since that LUT gives zero at the base of all ones;
  the other five members pass. `s5b` has none.

### Part 3, the comparison

`host/s5_6_compare.py` is the one program that reads `pl/s5b/nets.json`. It runs only where `graph.json` and the nets are
both in the last commit as they stand, and sets down the commit that last changed each and whether the nets were in git
before the graph. It gives: the nets of the design that the graph does not have (missed), the nets of the graph that the
design does not have (not there), the inputs on the register that the graph has otherwise; and **the controls**: for each
member, each source and each LUT, whether the nets say the LUT turns and whether it was read to — 26,496 askings, most of
which must read nothing. The graph is the design's only if all 384 inputs are alike and no control is otherwise.

**No program of the finding has the nets** — the lists, the judge, the graph, the chains, the run script. A test holds it
two ways: none of them names a file of `pl/s5b` that has the nets or imports the comparison; and, with every file that is
opened written down while the plans are made, a run of each part is judged, both chains are taken again and the graph is
read, the only file of `pl/s5b` that was opened is `design.json`, which has the sites and registers and no net.

### What may come out

As section 21 has it. In short: (1) the graph is the design's, nothing listed, every control as the nets say; (2) inputs
listed, or readings not given back; (3) a net missed or not there, which part 3 says and nothing before it can; (4) a turn
the design does not read, or a frame that moves otherwise: the prober stops or the judge fails the run, and after a run
that wrote the board is switched off and on by hand; (5) a passing run and a halt.

### What the twin showed

The twin has a model of `s5b` whose nets a test gives it, so the device of the tests is made up: the frames S5.3 stored
with a member in the cells of the 64 LUTs and the check bits fitted, and **nets that are drawn in the test and are not the
design's**. Whether a write turns a LUT's content is the model's; whether the device answers so is what the runs are for.

- The thirty runs pass on it, all 384 turns following and bit 5 as said; the graph read from their tables is the made-up
  device's, all 384 inputs, nothing listed, all 26,496 readings given back. The same from tables worked out for six other
  drawn devices, from none of the inputs on a LUT to nine in ten.
- With the design's own nets put into the model, the method gives back all 92 and the rest. **That is no result of the
  device**: the test that does it reads `nets.json`, which it may. It says that the reading can tell apart every kind of
  net the design was given.
- Faults put in. A run of part 2: a write the design does not read (`ONE` stops the prober at it, and no further write is
  sent), a write that changes nothing, one that moves another bit, one that moves the frame after, a cell of another LUT
  changed, `STAT` changed, an edge of `INIT`, a LUT stuck at one, a register that reads back otherwise, a LUT disturbed
  while the frames are read, a write that times out — each fails the run. Bit 5 after a record it was not said for, bit 5
  never, another die's number: passing runs at which the chain halts. A run of part 1: a LUT stuck at one, a number that
  never comes in, a LUT disturbed, a register that reads back otherwise, a counter that stands, another design — each
  fails; another member's file fails and is named; bit 5 after one record is set down and holds nothing up.

### Tests and mutants

137 tests in three new files: `tests/test_pl_s5b.py` (25: the bench, the one rule behind the seven files the generator
writes, the nets, the record of the build), `tests/test_s5_6_host.py` (64: the lists, the judge of both parts on the twin and
on results that were changed, the graph) and `tests/test_s5_6_chain.py` (48: both chains on the pretend board, what part 2
takes from the stored part 1, the comparison, and that no program of the finding has the nets). `tests/s5_6_made_up.py` is
the made-up device. The tests of the staging and of the sets were extended. The whole suite has 2,608; shared out over eight copies of this tree
they all pass (2026-12-20, 2,389 s, 5 skipped as in every copy).

The mutant list has 5,209, of them 329 new: the lists 81, the judge 105, the graph 25, the chains 75, the comparison 24,
the run script 6, the staging 2, the generator 11. The twin is not in the list, as before.

In a quick screen of mine, with the nearest tests only (99 minutes, eight copies), 319 of the 331 first written were
killed, eleven lived and one only kept its module from loading. Of the eleven:

- three asked whether a cell the table says is inverted is read so. **S5.2's table has no inverted cell at any of its 512
  LUTs**, so no test with the real table could tell; a test now makes up a table that has three;
- for seven a test was missing or too weak, and was written or made sharper: how many writes the plan says a state makes; a
  stored result of part 1 that is no whole number of words; a LUT whose bit does not read as due at its place in a write
  that is whole; the judge's command given a set that is none; the code the graph's command ends with; and the two reasons
  for which the generator refuses a seed, which the test now names;
- one changed a condition of the generator that nothing can reach from outside, and was dropped, as was the one that only
  broke the loading.

Screened again, the ten and the 25 of the file that was changed for one of them were killed. **This is not the tool's
verdict.** By section 21, point 10: the 329 new ones are to be judged by the tool before part 1 goes on the board, and
before the first write every mutant of the files changed — with the 269 older ones of `host/s1a_run.py` and the 9 of
`host/stage_designs.py` that is 607. Where and when is the owner's to say. My estimate: some six hours for the 329 with
eight jobs on the owner's machine, and about a day for the 607, of which the run script's take most (the 448 of S5.4, with
the same 269 among them, took twenty and a half hours).

**The one run of the whole suite in one process has not been made** on this tree; it is due before a push of changed
programs and before they go on the board.

### What a review of `5a715ef` found (2026-12-20)

A reviewer read the commit of this section. Four things were wrong, and all four are put right in the commit that adds
this part; the figures of "Tests and mutants" above are those of `5a715ef` and are left as they were.

- **One mutant of S5.4 had lost its place.** The thirty sets were added at the end of a dictionary of the run script, and
  the mutant "run s5.4: every run is judged as run 0" stood on the two braces that had closed it. The tool would have said
  STALE of it and the batch of the run script's mutants would not have come out clean. I had held only the mutants I wrote
  to their files, not the list. The mutant has its place again, and `tests/test_mutants_tool.py` now holds every mutant of
  the list to its file by the tool's own rule (a second); on the list as it was committed that test fails.
- **The graph's command ended with 0 on a graph that does not give the readings back**, where every input had its one
  driver. "With nothing listed there must be none", this section says above, and the code of the command did not ask.
  It asks now. `graph.json` had the readings not given back in either case, and the comparison does not go by that code.
- **The chain of part 2, asked to go on before part 1 stands, said why it is held twice.** Once now.
- **The README** had the date of the day before and the count of tests of S5.4.

Three tests are new and one was extended; the suite has 2,611, and shared out over eight copies of this tree they all
pass (2026-12-20, 2,505 s). The mutant list has 5,214: three more of the graph's
command (28 of the graph) and two more of the chain's (77 of the chains), 334 of S5.6 in all, and 612 of the files changed.
In a quick screen of mine, as before, of the 105 mutants of the two programs changed, 103 were killed and two of the
five new ones lived: the tests did not have a graph with an input listed and every reading given back, nor a chain held by
anything but part 1. Both tests were added and the five were killed. This is not the tool's verdict either, and the one
run of the whole suite in one process is still to be made.

### The counter over the frames of part 1: a margin, said beforehand

The same reviewer raised this, and it is set down here before any run.

The judge takes a step of the design's counter of more than 16,777,216 (2^24) from one reading to the next as the design
having begun again, and the run fails. In a run of part 1 the counter is read just before the frames and again just after
them, so one step spans the reading of all 288 frames (96 reads). No run so far read so many in one state: the most was
228 (S5.5, run 1), and its largest step was 10,599,965.

Over the 17 stored runs of S5.4 and S5.5 the largest step lies near a line in the frames of a state: 702,216 and 44,196 a
frame, and no run is further from it than 356,365. Carried on to 288 frames that is 13.43 million, 80% of the limit; with
the largest distance added, 13.79 million, 82%. (The reviewer, with a line through zero, had 13.1 million and 78%.) For a
run of part 2, 108 frames a state, it is about 5.5 million, a third of the limit.

**This is a line carried beyond what was measured, and not a measurement.** Nothing was changed for it, neither the list
nor the limit. Run 0 of part 1 is made alone; its verdict has the figure (`pl.counter_largest_step`), and it is to be set
beside 13.4 million before the other five are made. A step over the limit would fail that run with "the design began
again, or its clock is not the one it had" and halt the chain. That would be a false alarm of the judge and not a finding
about the device; what is done then is the owner's to say, and no run is made again without that word.

### Decided on 2026-12-20, after the review: nothing is done twice that tells nothing the second time

The owner asked whether all of this is needed, and took the five proposals below. They narrow the rule at the head of
this plan ("What it is for, and what not"), section 21, points 8 and 10, and the rule of 2026-12-05 for a step that
writes.

**What this round cost and what it gave.**

- Three runs of the whole suite in copies, 122 minutes: no failure. The first followed changes to files that other
  steps share. After it only programs and tests of S5.6 itself were changed, and three test files (six minutes) were
  all that could tell; the third was followed by the one run in one process on the same tree.
- My quick screens of the mutants, 160 minutes: thirteen places where the tests fell short, and no fault of a program.
  The tool was then to judge the same mutants by the same rule.
- The review: two faults of commands, the mutant without its place, the README, and the counter's margin — which no
  test and no mutant could have found.

**Why S5.6 can bear less than S5.4.** What the design holds is committed before any run (`pl/s5b/nets.json`), and part 3
holds the graph to it. A judge or a reading of the graph that lets too much pass gives a graph that is not the design's,
and that shows; a fault of the host side most likely costs a halt or a comparison that does not agree, not a wrong result
taken for a right one. The way of a write — the image, `host/packets.py`, the write block of the run script — is not
changed, and made 688 writes in S5.4. What the host side has to hold by itself is that no cell is written but those of the
list, that the comparison lets nothing pass, and that a halt stops the chain. The tests and the mutants of those stay.

**The five.**

1. **The whole suite** is run once after a change to a file that other steps share (the run script, the staging, the twin,
   the prober and its packets). After a change to programs and tests of the step alone, the step's own test files are
   run.
2. **The one run in one process** is made once for a state of the programs, in place of a run in copies and not after
   one. The run before a push is also the run before the board where no program was changed between; before a stage is
   closed it is made if a program was changed since the last.
3. **A mutant is judged once, by the tool.** I do not screen first. Those of S5.6 were screened already; the tool judges
   the 334 once (`SM_MUTANT_FROM=4880`), before part 1 goes on the board, and that is the record.
   **The older mutants of a file that was only added to are not judged again**: the 269 of `host/s1a_run.py` and the 9 of
   `host/stage_designs.py`. The run script has 21 lines more and one closing brace moved; its 269 were judged on
   2026-12-18 and 19, and the tests that killed them are not changed. The one way such a change undoes an older mutant
   is to take its place away, which is what happened here and what the test of the list now holds. In their place: that
   test passes, and the new mutants of those files (six and two) are among the 334. Where a line that was there before
   is changed in such a file, every mutant of the file is judged, as the rule of 2026-12-05 has it.
4. **Bit 5.** If part 1 shows what section 18 says — the map has a word for every frame of `s5b` that is read, and the
   members read quiet as loaded — a paragraph here says so, and part 2 can be asked for. A section of its own, read by
   the owner before any write, is written only if part 1 shows something else; the judge is then changed first, as said
   above under "Bit 5".
5. **Words for the board: two.** One for the card and part 1 together (part 1 writes nothing to the device); one for
   part 2. The first run of each part is still made alone and committed before the next: the chain holds that, and it
   needs no word. After run 0 of part 1 the counter's step is read as said above.

**Not changed**: the tests of S5.6; the test of the list; that a halt or a restart stops everything until the owner has
heard; the nets committed before any run; the comparison; that every push is asked, and where the tool runs.

**The one run in one process** was made on `5d43105`: 2026-12-20T19:41:27Z to 21:15:38Z, 2,611 tests, 2 skipped,
5,458 s, all passed. `5a715ef` and `5d43105` were then pushed on the owner's word. By the second of the five it is also
the run before part 1 goes on the board, as long as no program is changed until then.

**The tool**: the owner said the same evening that it is to be started at once after this is committed — on the
development machine, eight jobs, overnight.

**What the tool said (2026-12-21).** On `c9ceb3b`, nothing changed in the tree, mutants 4880 to the end of the list:
**334 judged, 334 killed**, each by its nearest tests alone; none survived, none had lost its place. The eight copies
restored, and the whole suite passing in each (2,611). It ran from 2026-12-20T21:16:20Z to 2026-12-21T06:26:15Z, exit 0:
three hours and twenty minutes for the mutants, and close to six for the whole suite in eight copies at once at the end,
which is more than I had said (four to six hours in all). The record is
`evidence/host_checks/mutants_2026-12-20_s5_6.txt`. The older mutants of the run script and of the staging were not
judged, as decided above.

### The card, and a halt at the first load (2026-12-21)

**The owner, 2026-12-21**: the card and part 1; and `c9ceb3b` and `d742687` pushed.

**The card.** The six files were copied to the first partition of the board's card in a card reader. After the partition
had been unmounted and mounted again, read only, each was read back and has the sha256 of `pl/s5b/build.json`; the 451
files that were there before are unchanged, every one read and compared with what it was before the copy; 211 MB are free.

**Run 0 of part 1 halted, 07:56Z, after 7.6 s, before anything was run.** U-Boot came up from its reset as in every run
before; the status before the load was as in the runs of S5.4 (`a802000a`); `s5b_p0.bit` came from the card whole (crc32
`2cd496a8`, the record's); and `fpga loadb` answered

    zynq_dma_xfer_init: Timeout wait for INIT to clear
    Command 'loadb' failed: Error 1

The PL was not configured, the run script stopped at its check of the status after the load, the prober was not started,
**nothing was written** and there is no result. The chain halted and nothing more was done. It is stored as it was in
`6c8da07` and set aside, moved and not changed, in `evidence/s5_6a_17A6/halted_at_run00/`, as the halted runs of S2.2
and S4.4 were; the chain lists the directory as set aside and stands at "go on", next run 0, with nothing stored.

**What was other than in the runs before.** A cable with an FT4232 (USB `0403:6011`) was attached to the host's Linux
beside the serial adapter, and Linux had made four serial ports of it. In the sessions before, the serial adapter alone was
attached. Whether that cable, so held, is what kept the PL from answering was not tried by itself.

**The check by hand**, on the owner's word, after the board had been switched off and on and with the cable no longer
attached to the host's Linux: the run script's steps up to the load, with `s5a_d0.bit` (a member that ran on 2026-12-19)
and then with `s5b_p0.bit`. Both loads configured the PL (status `50021004`, PCFG_DONE set). No prober, no write. The
console is `evidence/s5_6_load_check_2026-12-21/console.log`.

So the bitstream loads and the board is sound; what failed went away with two things changed together, and one load each
is all there is. **From here on the devices attached to the host are looked at before a run**, and a run is not begun with
anything but the serial adapter attached. The owner: part 1 is begun again, run 0 alone.

### Part 1 on the board: six of six (2026-12-21)

On the owner's word of the same day ("begun again"), with the serial adapter alone attached to the host.

**Run 0 alone**, 08:09:12Z to 08:11:26Z: the run script says PASS and the chain "go on". It was committed as stored
(`5e5112d`) before its verdict was read. **The counter's largest step is 13,199,118, which is 78.7% of the limit.** Said
beforehand: 13.43 million by my line, 13.1 million by the reviewer's, which was the nearer. Then runs 1 to 5, 08:14:36Z to
08:25:55Z, committed as stored in `f7ef7dc`. A run took 125 to 132 seconds from before its reset until its result was back.

**All six**: PASS, with no problem listed. In each, every one of the 64 LUTs holds the member's digit, read out of the
frames by S5.2's table; the twelve turns of the address register were made and read (each of the six bits alone, from zero
and from all ones); `ONE` said the LUT of its number at all 64 numbers at both bases. The die's number read
`160b5c163258854` at every reading of all six runs. In run 0, `STAT` read `0x46107ffc` and `COR0` `0x02003fe5`, and no later
run read them otherwise. The largest steps of the counter lie from 13,108,519 to 13,199,118 (78.1% to 78.7%).
`evidence/s5_6a_17A6/as_loaded.json` is what the chain wrote of the six for part 2.

**Bit 5.** It showed after no record of any run. The map of section 18, applied to the frames as each record read them,
says the same of all 96 records of a run (576 in all): none is other than the map says, and there is none of which the map
says nothing. So, by the fourth of the five decisions above, **the rule of section 18 stands for part 2 as its judge has
it**, and no section of its own is written: after every read that delivers a frame in which a cell stands turned over, and
after no other.

**What part 1 does not say**: anything of what hangs on what. Its tables are read together with part 2's.

The tests count six stored runs more, and one that has no result (the halted one). `tests/test_evidence_audit.py` and
`tests/test_status_seen.py` pass on what is stored; the tests of S5.6 itself were run with part 1 stored (114 run and
passing, 4 skipped). **Those four need a tree in which part 1 is not stored** — that a run of part 2 is refused for want of
it, by the run script and by the chain, and two of the chain's command — **and no longer run here**; the mutants that only
they kill would now live. They are to be given a directory of their own instead of the stored one. That is a change of
tests, and it is not made while the board waits.

### Part 2 on the board: twenty-four of twenty-four (2026-12-21)

On the owner's word of the same day for part 2, with the serial adapter alone attached to the host.

**Run 0 alone**, 08:40:46Z to 08:44:50Z: the run script says PASS and the chain "go on". It was committed as stored
(`575bc7a`) before its verdict was read. Then runs 1 to 23, 08:50:28Z to 10:24:53Z, with no halt; they and the graph the
chain wrote at its end were committed as stored (`2c4de1f`) when nothing of them had been read but the chain's own lines.
A run took 243 to 252 seconds from before its reset until its result was back; all 24 took 5,865 seconds.

**All 24**: PASS, with no problem listed. **768 writes; each of the 64 LUTs was turned over at address 0 and turned back
under each of the six members, 384 turns, and the design read every one of them** at the LUT that was written. Each
write's stream is the plan's, and what was read back after it is what was sent. Of the frames the runs read
— 108 a state, two states a run — no bit is other than it must be: nothing moved but the cell written. The die's
number read `160b5c163258854` at every reading, `STAT` `0x46107ffc` (and after each of the 768 writes) and `COR0` `0x02003fe5`, as in part 1
and under `s2a`. No edge of `INIT` was seen.

**Bit 5.** The rule of section 18, as the judge has it, said for each run the 48 records after which the bit would show.
It showed after those 48 and after no other, in all 24 runs: 1,152 said, 1,152 shown, none shown where it was said not to,
none missing, none of which nothing was said. It was cleared each time and never stood after the clearing. The map
applied to the frames as the records read them (168 records a run, 4,032 in all) says the same of every one.

**The counter.** Its largest step lies from 5,583,102 to 5,622,663, which is 33.5% of the limit. Said beforehand: about
5.5 million. It never stood.

### The graph, and the comparison: the graph is the design's (2026-12-21)

**What was found**, from the tables of both parts and nothing else (`evidence/s5_6b_17A6/graph.json`): the graph is whole.
All 384 inputs have a driver: **92 hang on the output of another of the LUTs and 292 on a bit of the register; none is
listed.** The program made all 26,496 readings again from the graph alone — for each member, each source and each LUT,
whether the LUT turns — and none came out otherwise; 503 of them are turns.

Of the graph as found, counted from it and from the sites of the LUTs: 46 of the 64 LUTs drive another and 18 drive
none; 32 of the 46 have one load, 8 have two, 3 have four, 2 have eight and one has sixteen. Of the 92 edges, 5 stay in
their site, 9 go to another site of the same column, and 78 go to another of the eight columns; 34 cross between the
lower and the upper half of the device (rows below 50 and from 50). An input was seen through at most three LUTs before a bit of the register (5 of
them; 17 through two, 70 through one). Of the 292 inputs on the register, 34 hang on a bit of another number than their
own.

**The comparison** (`host/s5_6_compare.py`, run once, after the graph was in git; `evidence/s5_6b_17A6/comparison.json`).
The nets were last changed in `5a715ef` (2026-12-20), the graph in `2c4de1f`; the program finds the nets in git before
the graph.

| | |
|---|---|
| inputs alike | 384 of 384 |
| nets of the design the graph does not have (missed) | 0 |
| nets of the graph the design does not have (not there) | 0 |
| inputs on the register that the graph has otherwise | 0 |
| controls: askings | 26,496 |
| of them the nets say nothing turns | 25,993, and none read anything |
| of them the nets say a turn | 503, and none read nothing |

**So the first of the five outcomes of "What may come out": the graph is the design's, nothing listed, every control as
the nets say.**

**What an edge cost, as measured.** For one net, where it ends at every input of every one of the 64 LUTs: twelve writes,
two under each member, as said. For one net at one input number: two writes. A write with everything around it — the
reset, the member loaded, the frames read before and after, the result brought back — came to 7.64 seconds, so twelve
writes to 92 seconds of board time where the runs are made as here, 32 writes to a run. Section 21 said two hours of
board time with part 1; it was 6,628 seconds, an hour and fifty minutes (763 for part 1, 5,865 for part 2).

**What this shows, and what it does not.** On this die and in this design, turning a LUT over through the configuration
port and reading the other LUTs through the design's own registers finds where its output ends, at all 64 LUTs and all
six of their inputs, with no edge missed and none that is not there, across sites, columns and the two halves of the
device. It does not show by what wires a net goes: nothing of the routing is read. It says nothing of a load that is no
probe LUT, of the second output of a LUT, or of an input at a state other than the base. The author wrote the design and
its nets, as section 21 says; what is kept is that no program of the finding has them and that the graph was committed
before it was held to them. One die, one design.

### The closing on the host (2026-12-21), and what is asked of the owner

Nothing of S5.6 remains for the board. Done on the host after the comparison, by the owner's word ("the tests are mended
afterwards"); no program was changed:

- **The four tests that did not run where part 1 is stored run again.** `tests/s5_6_made_up.py` makes, once, a tree like
  this one in which no run of S5.6 is stored — the programs copied, since each finds the repository from where it lies,
  everything else by links, the two directories of S5.6's runs left out — and what the run script, the chain and the
  program of the graph say for want of part 1 is asked there. One of the four also holds now that a run of part 2 is not
  refused here, where part 1 is stored. `tests/test_s5_6_host.py` and `tests/test_s5_6_chain.py`: 114 run, none skipped.
- **`RESULT.md`** in each of the two directories of evidence, and `status_seen.json` as the earlier steps have it (part 1:
  no bit; part 2: bit 5 in all 24 runs, and no other).
- **A test that takes the stored runs again** (`tests/test_board_evidence.py`): both chains from the raw words, and the
  graph they give is the one stored; the comparison made again is the one stored. Beside the program that reads the
  graph, by another way: from the stored graph the test works out, for each member, which LUTs must turn with each LUT
  written and with each bit of the register, and holds that to the tables of all 30 runs — 384 writes turned over, 72
  turns of a bit of the register. All are as the graph says.
- **Pieces of a result that came short over the console**, seen by their checksum and asked for again, as the run script
  does: one in run 4 and one in run 5 of part 1, two in run 6 of part 2 (one of them twice). No other run had one.

The suite has 2,612 tests. Run for this: the two files of S5.6's own tests and the three that read the stored runs
(`test_evidence_audit.py`, `test_status_seen.py`, `test_board_evidence.py`, 77 tests), all passing. **The whole suite in
one process is not due**: no program has changed since `5d43105`, on which it passed.

**The mutants.** No mutant is new and no program changed, so by the third decision of 2026-12-20 none is judged again for
the list's sake. But four tests were written anew, and the mutants that only they killed had been judged, on `c9ceb3b`,
against the tests as they were. **Thirty were judged again, on `3be995f`: all thirty killed**
(`evidence/host_checks/mutants_2026-12-21_s5_6_tests_mended.txt`, 2026-12-21T11:02:05Z to 11:21:46Z). They are the
mutants of what those tests ask: the seven of the reader of the stored part 1, the four of the graph program's command,
the six of the run script, and thirteen of the chain — whether part 1 stands, what holds part 2, the run script's refusal,
the command. Three of them were killed by one of the four tests and by no other in their file: that the command says twice
why part 2 is held, that a refusal of the run script is not seen, and (with one test more) that a graph is read though
part 1 does not stand.

**This was not a run of the tool**, and the owner said so beforehand ("the whole suite need not be run again"):
`tests/mutants.py` runs the whole suite in a copy before it begins and in every copy when it ends, whatever it is asked
to judge. A driver kept beside the record takes the tool's own functions — its copies, its way of running test files in
them, its reading of what unittest said — and does what the tool does first for a mutant: its nearest test files, without
it for their count and then with it. Killed is the tool's killed. A mutant that its nearest tests let live would have
been said to have lived, and not to have survived, since only the whole suite says that; there was none.

Asked of the owner: the push of what is committed since `c3131a4`.

## 23. The grading of S5: a proposal (2026-12-21; the owner has not called for it — nothing is built, and the database is not opened)

`docs/roadmap.md` has the grading of S5 as the step after the pins, "when the owner calls for it". This section is what
I would do when it is called for, put so that the owner can decide its points first. It is written before any grader
and before the database's lines for LUTs are looked at. What the author has seen of the database so far is in
`docs/s2_plan.md`, section 58, and `docs/s3_plan.md`, section 54: `tilegrid.json`, and the `segbits` files of the tiles
with SLICEM sites, in which lines for LUTs stand beside those that were graded; no number of them was kept. No claim of
ignorance is made. What is said below of the files is what I expect of them; where it is otherwise the results say so
and this section is not edited. The database is the checkout of S2's and S3's grading, prjxray-db at `0a0adde`.

### What is graded

Two descriptions as they are stored, and no run of the board:

- `evidence/s5_2_17A6/table.json` — the place of each of the 32,768 cells of 512 LUTs at 128 SLICEL sites (design
  `s5a`): for a site, a position (`A6LUT` to `D6LUT`) and an address, a frame, a word and a bit;
- `evidence/s5_2_17A6/rule.json` — the rule, part by part: the moves, the position, the half, the column, the word,
  and the frames by the place of a site in its pair.

Nothing in them is changed, whatever is found. The grade goes beside them in a directory of its own
(`evidence/s5_grade_<date>/`: `grade.json` as the grader writes it, and `RESULT.md`), as S2's and S3's did.

### What the database is asked, and how its numbers are read

As in S3's grading (`docs/s3_plan.md`, section 53), whose reading of tiles and lines the grader takes from
`host/grade_s2.py`: for a site the tile, its first frame address and first word; for a cell the line of the tile's type
that I expect to be named for the site, the LUT and `INIT` with the number of the cell. The frame is the tile's first
frame address plus the line's frame; the bit counts from the tile's first word, 32 to a word, bit 0 the least
significant. A comparison that differs under this reading and agrees under another is reported as that, with the counts
under each reading named. It is not taken as agreement.

**The address.** The table's address is the one the design put on the LUT's six inputs, with the pins locked. The
database numbers the cells of a LUT by its `INIT`. I expect the two to be the same number. If the places agree as a set
at a LUT and not cell by cell, the grader says by which exchange of address lines they would, if by one; that is a
difference of the numbering and is reported as one.

### The comparisons

1. **The cells** — 32,768 entries, each against the database's place for that cell. Counted: those that agree; those
   that differ, by position, by column of sites and by the kind of pair.
2. **The sense.** The table has no cell inverted: a cell that holds one reads one. Held against the sense of the
   database's lines.
3. **The rule at the sites measured**, part by part, as a check of the grader against comparison 1: the rule gives the
   table back, so the two must count alike.
4. **The rule at every SLICEL site that was not measured** — 2,772 of the 2,900. This is what `docs/roadmap.md` puts
   in S6; I propose it here, with the stage it belongs to. Counted apart: sites in the 23 columns that were sampled;
   sites in the six columns that were not, those numbered below 10, where the rule has no frame of the
   column and only the parts that need none are held (the moves, the position, the half, the word); and each kind of
   tile and each place in a pair for itself. **Three times a rule of this project was wrong where no site of a kind had
   been sampled** (S2.5, S3, S5.2). A difference here is a difference of the rule, which said more than was measured.

### What is not compared, and why

- **The 44 cells of S5.5** are cells of LUT RAM from S2.5's table, graded in S2. Listed, not counted again.
- **The 344 cells of S5.4** are entries of `table.json`: comparison 1 has them. That they take a write is the device's
  behaviour, of which the database says nothing.
- **The graph of S5.6**: the owner's decision of 2026-12-20, point 11. It was held to the design's nets.
- **The map of the check bits** (section 18) and bit 5: the device's behaviour. The database has no lines for them.
  The author expects the thirteen bits to be the frame's error-correcting code, for which published programs have a
  formula. Holding the map to such a formula would be a comparison with a source other than the database; it is not
  proposed for this grading, and whether it is made at all is the owner's (point 4 below).
- The candidates of S5.1 and the prediction of S5.2: steps on the way, already held to what the device showed.

### A figure that is not a grade: what part of the bits is located

The proposal, section 9, says this number is still missing, and the roadmap puts it in S6. It needs no database. I
propose to fix **the way of counting** now and to give the number with it, and again in S6 when block RAM is done:

- over the 16,625,408 bits of the 5,144 frames of block types 0 and 1;
- **located by measurement**: a bit this project found on the device and confirmed there — the cells of S2 and S5, the
  places of S3; each bit once;
- **said by a rule, not measured**: counted apart, and after comparison 4 parted into what the database bears out and
  what it does not;
- the check bits apart: their map is solved, and they are no bits of the design.

### What it costs

- **One program**, `host/grade_s5.py`, of the size of `host/grade_s3.py` (429 lines), its tests, and its mutants — S3's
  grader has about twenty. It names the database and is added to the tests that hold which programs may.
- **The tool for the grader's mutants** before the grade is committed. The tool runs the whole suite once before and
  in each copy after: with two copies about three hours beside the judging. By `docs/s2_plan.md`, section 55, every
  mutant never judged is run before a stage is graded: there is none now.
- **The whole suite in one process**, once, before S5 is closed: a program is new. About an hour and a half. The run
  of the tool's first copy may count as it if the owner says so; the tool's run is a run in a copy.
- No board, no card.

### What the grading ends

After it the author has seen where the database puts the cells of every LUT. **The roadmap's step 4 proposes that the
second die finds a small part again from nothing** (the two members of S5.1). That would then be done by programs that
still have no database, written by an author who has seen it; it would have to say so. It cannot be made before the grading
without the second board, so the order of the two is the owner's to decide (point 5).

With the grade committed, and the whole suite passed once in one process, S5 can be closed by the owner.

### For the owner

1. **Is the grading called for now**, before block RAM, as the roadmap has it?
2. **Comparison 4 here, or in S6** as the roadmap says? I propose here: it is the same grader and the same day's work,
   and S5's rule is then closed with its stage.
3. **The figure of what is located**: the way of counting as above, the number now and again in S6?
4. **The map of the check bits held to a published formula**: not now (proposed), in S6, or never?
5. **The second die's part "from nothing"** after the author has seen the database's lines for LUTs: accepted with a
   note saying so (proposed), or the grading of S5 put after the second die?
6. **Where the tool runs for the grader's mutants**, and whether its first copy's run of the suite counts as the one
   in one process.

## 24. The grading of S5: decided (the owner, 2026-12-21)

The owner took the six points of section 23 the same day. This section is committed before the grader is written and
before the database's lines for LUTs are looked at.

1. **The grading is called for now**, before block RAM.
2. **The rule at the SLICEL sites that were not measured is left to S6**, as the roadmap has it, and not made here
   (other than I proposed). So this grading has comparisons 1 to 3 of section 23 and not comparison 4.
3. **The figure of what is located**: the way of counting is fixed now, as section 23 has it, and the number is given
   with this grading; it is worked out again in S6 when block RAM is done. Since comparison 4 is not made, what a rule
   says of places not measured is counted apart and is not parted by what the database bears out.
4. **The map of the check bits is not held to a published formula** in this grading.
5. **The second die's part "from nothing"** (roadmap, step 4) will be made after the author has seen the database's
   lines for LUTs. That is accepted, and that step is to say so in a note.
6. **The grader's mutants are judged by the tool on the owner's own machine. The tool's first run of the whole suite,
   in its copy, counts as the run in one process before the stage is closed.** A copy is no git checkout, so the tests
   that need one are skipped there; those are run in the tree beside it, and the record says which.

**The push**: what is committed since `c3131a4` is pushed together with the grade, on the owner's word of the same
message.

So the order is: this section; the grader, its tests and its mutants, with made-up files in the database's form; the
tool; then the database is opened and the grade made, once; the results in a section of their own.

## 25. The grader and the count, as built (2026-12-21; the database not opened, nothing graded)

**`host/grade_s5.py`** makes comparisons 1 to 3 of section 23 and no other. It takes the database's reading of tiles and
lines from `host/grade_s2.py` and `host/grade_s3.py`, the site and the position of a LUT from the build's record
(`pl/s5a/build.json`) and not from the table, and says where the two name a LUT otherwise. Of a LUT whose places are the
database's as a set and not cell by cell it tries the 720 exchanges of the six address lines and names the one that
would make it agree, if there is one; that is a difference. It reads the rule in its own way and uses nothing of S5's
judges: **held to the stored table without any database, its reading of the rule gives all 32,768 places back.** It
writes nothing; the grade is what it prints.

**`host/located.py`** is the count of section 24, point 3, and needs no database. From what is stored now:

| | bits | of a million |
|---|---|---|
| the frames of block types 0 and 1: 5,144 frames of 101 words | 16,625,408 | |
| **located by measurement**, each bit once | **62,960** | **3,787** |
| cells of LUT RAM (S2.3, S2.5) | 28,160 | |
| places of the shift registers (S2.4) | 256 | |
| places of flip-flops (S3.3, S3.4) | 1,776 | |
| cells of ordinary LUTs (S5.2) | 32,768 | |
| **said by a rule and not measured** | 825,296 | 49,641 |
| LUT RAM, 11 columns of sites, 990 sites not measured | 253,440 | |
| flip-flops, 22 columns of sites, 1,978 sites not measured | 15,824 | |
| ordinary LUTs, 23 columns of sites, 2,172 sites not measured | 556,032 | |
| the check bits of the frames of block type 0, counted apart | 50,232 | |

So **0.38 % of the bits are located by measurement**, and rules speak for 4.96 % more. The one site of S2.3 and the one
of S3.3 are among the sites of S2.5 and S3.4, and their 264 places are counted once. What a rule says of a place not
measured is not said to be right by this count: S2's rule was borne out by its grading, S3's was wrong at 700 sites
that lie in columns this count does not take in, and S5's is held to the database in S6. Block RAM, a quarter of these
bits, is not begun. *(2026-12-28: S5's was held to the database ahead of S6, and nothing differs: section 30.)*
*(2026-12-29: of the 253,440 cells of LUT RAM, S2.4 had measured 256, at `SLICE_X34Y70`; so 825,040 places are said by
a rule and not measured, and not 825,296: `docs/s6_plan.md`, section 15.)*

**Tests**: `tests/test_grade_s5.py` (33) on a made-up device and a made-up database — that of `tests/test_grade_s3.py`,
with cells of LUTs put into it — and `tests/test_located.py` (13). The suite has 2,658. Two older tests list by name
the programs that may name the database (`tests/test_grade_s1b1.py`, `tests/test_s1b2.py`); the new grader is added to
both lists, and nothing else of them is changed.

**Mutants**: 56 new, 42 of the grader and 14 of the count; the list has 5,270. They are judged by the tool before the
database is opened, on the owner's machine, from 5,214 on. The tool's first run of the whole suite counts as the run in
one process (section 24, point 6).

## 26. S5 graded (2026-12-21): nothing differs

**The tool first.** `tests/mutants.py` on `a9f171a`, from 5,214, one copy, 2026-12-21T11:56:23Z to 15:19:53Z, exit 0:
**56 mutants, 56 killed by their nearest tests, none survived**
(`evidence/host_checks/mutants_2026-12-21_s5_grade.txt`). Its first run of the whole suite, in its copy and in one
process, is **2,658 tests passing, 5 skipped**, and the copy restored passes the same. By the owner's decision (section
24, point 6) that is the run in one process before the stage is closed. Of the five skipped, two are skipped in the tree
as well. The other three do not run in a copy and were run in the tree beside it: the stored grades of S2 and of S3 held
to the database, which a copy does not have beside it, and one test of `tests/test_stage_designs.py` that asks git —
the three files, 68 tests, pass with none skipped. (I had told the owner all three need git; one does, and two need the
database.)

**Then the database was opened and the grade made, once** (15:20:51Z, exit 0;
`evidence/s5_grade_2026-12-21/grade.json` as the grader printed it, and `RESULT.md`). The database is prjxray-db at
`0a0adde`, the checkout of S2's and S3's grading, with nothing changed in it.

| comparison | | |
|---|---|---|
| 1. the cells | 32,768 of 32,768 lie where the database puts that cell of that LUT | 512 LUTs at 128 sites, each at every one of its 64 places |
| 2. the sense | 32,768 of 32,768 | no cell inverted, no line of the database marked |
| 3. the rule at the sites measured | 32,768 of 32,768 | the grader's reading of the rule gives the table, and the table is the database's |

**Nothing differs**, and under no other reading of the database's numbers would any entry agree. The table names no
site or position otherwise than the build's record.

- **The numbering of the cells is the database's**: the cell of address a, with the pins locked in the order of the
  address, is its `INIT[a]`. No LUT has the places in another order.
- **Every kind of place was sampled.** The database has SLICEL sites at six places in its tiles — both sites of the two
  types of tile with two SLICEL sites, and the second site of the two types with a SLICEM — and the 128 sites take in
  all six, 4,096 to 8,192 cells each. In S3 the rule went wrong at the one kind no probe had stood at; section 4 chose
  the sites of S5 for that reason, and here no kind is left for the rule to be wrong at unseen. **That is not the
  rule graded at the sites not measured**: by the owner's decision that is S6's, and nothing here says it.
- **What was wrong in S5 was found by the device and not by the database**: the order of the four frames of a LUT,
  which the prediction of S5.2 had taken from the memories of SLICEM sites. The table was made without the prediction,
  and it is the table that agrees.

**The count of what is located** (`evidence/s5_grade_2026-12-21/located.json`; section 25 has the table): 62,960 of
16,625,408 bits by measurement, 0.38 %, and rules speak for 825,296 more. With this grading, every bit located by
measurement has been held to the database, in the gradings of S2, S3 and S5, and none differs. *(2026-12-29: 825,040, and
not 825,296: `docs/s6_plan.md`, section 15.)*

**Tests**: three more, of what is stored — the grade is what the grader says of the stored descriptions where the
database lies beside the tree, what the stored grade says, and the stored count. The suite has 2,661. No program has
changed since the tool's run.

**What the grading ends.** The author has seen where the database puts the cells of the LUTs of SLICEL sites. What is
measured of them from here on says so, the second die's part "from nothing" first (section 24, point 5).

**S5 is the owner's to close.** Its steps are all on the board and stored, its descriptions are graded, the mutants of
every program of it are judged, and the whole suite has passed in one process on its programs as they stand. What S5
did not show is in section 9, and of the pins in section 22: no site beyond the 128 but by a rule, no routing, one die.

## 27. S5 closed (the owner, 2026-12-21)

**The owner, 2026-12-21**: S5 may be closed. The documents were to be read through once more and brought up to date
before the push, and block RAM is next, in a proposal of its own.

**What S5 leaves**, each with its record:

| | | where |
|---|---|---|
| the cells of ordinary LUTs | 32,768 cells of 512 LUTs at 128 SLICEL sites, one place each | `evidence/s5_2_17A6/table.json`; sections 13 to 15 |
| the rule | one rule gives the place at all 128 sites; it speaks of 2,772 sites that were not measured, and is not graded there | `evidence/s5_2_17A6/rule.json`; section 14 |
| the cells take a write | 44 cells of LUT RAM at 11 sites and 344 cells of SLICEL LUTs at 23 sites, 776 writes, each read by the design | sections 17 and 20 |
| bit 5 of the status | shows after a read of a frame whose thirteen check bits are not what its content gives; said beforehand for the 9,263 records of S5.4 and of the writing part of S5.6, and right at each | sections 18, 20 and 22 |
| the pins | the connections of 64 LUTs of a second design, found through 768 writes: 384 of 384 inputs as the design's nets have them | `evidence/s5_6b_17A6/graph.json`, `comparison.json`; section 22 |
| the grade | nothing differs at the 32,768 cells | `evidence/s5_grade_2026-12-21/`; section 26 |
| the count | 62,960 of 16,625,408 bits located by measurement | `host/located.py`; section 25 |

**What S5 did not show** stands as sections 9 and 22 have it, and with the grading: the rule is not held to the database
at a site that was not measured (S6); the map of the check bits is not held to any published formula, and what the
device computes is not said; the graph is that of one design the author made, on one die; the wires of a net are not
found, only its ends; nothing of block type 1 is located. *(2026-12-28: the rule was held to the database at the
2,772 sites that were not measured, ahead of S6, and nothing differs: sections 28 to 30. The cells of block RAM, which
lie in block type 1, were located since: `docs/bram_plan.md`. 2026-12-29: the map was held to the formula of the tools
of Project X-Ray in S6, the same word at all 3,208 places: `docs/s6_plan.md`, section 17.)*

**Handed on.**

- To the step for block RAM: no proposal is written, and nothing of it is agreed. `proposal.md`, section 10, has the
  risk as the documents give it: reading the content of block RAM is said to disturb a design that uses it. The 1,280
  frames of block type 1 have been read whole (S1b); no design of this project has a block RAM in it. Bit 5 is known
  for block type 0 only.
- To the second board: what the author has seen of the database by now — the frame addresses, the places of LUT RAM,
  of shift registers, of flip-flops, and since this grading of the LUTs of SLICEL sites — is said where that board's
  part "from nothing" is written.
- To S6: the rule of S5 at the 2,772 sites not measured, held to the database; the count of what is located, made again.

**The documents, read through for the close.** Brought up to date: `README.md` (the row of S5, a summary of S5 like
that of S4, the six designs, how long the tests take now), `proposal.md` (where the work stands; the *Status* of S5 in
the table of stages, of the measure of coverage, and of bit 5 at the risks), `docs/results.md` (the results of S5, which
it did not have), `docs/roadmap.md`. Nothing of a program or a test was changed for the close, and the whole suite was
not run again: the tool's run of section 26 is on the programs as they stand.


## 28. The rule at the sites that were not measured: called for by the owner (2026-12-28; nothing of it is in the tree, and the database is not opened for it)

S5 is closed and stays closed. This section and what follows it change nothing that S5 stored: not the table, not
the rule, not the grade of 2026-12-21.

**The owner, 2026-12-28**, with the close of the stage on block RAM (`docs/bram_plan.md`, section 72): the rule of
S5 is to be held to the database at the 2,772 SLICEL sites that were not measured — and we talk when it is done, or
when something stands in the way. That is comparison 4 of section 23, which the owner left to S6 on 2026-12-21
(section 24, point 2) and the roadmap has in its step 6. It is made now, ahead of S6; S6 takes it as made.

This section is committed before the program for it is in the tree, and before the database is opened for it. It
and a draft of the program were written together, outside the tree, on the same afternoon: the suite of
`docs/bram_plan.md`, section 72, was running, and the tree was not to be touched meanwhile. The draft was run on the
made-up device of the tests and on nothing else. What the author has seen of the database's lines for LUTs is what
section 26 says: the grader of section 25 held the 32,768 measured cells to them on 2026-12-21, and its counts are
stored; no place of a site that was not measured was looked at or kept. No claim of ignorance is made.

### What is compared

`evidence/s5_2_17A6/rule.json`, as it is stored, against prjxray-db at `0a0adde`, the checkout of the earlier
gradings. The rule gives a place for a cell from the name of its site, the position of its LUT and the address:
the half from the row; the column of frames from the column of sites; the first of the LUT's four frames from the
site's number, even or odd; the word from the row and the position; the bit from the position and the address
(the moves). The reading of the rule is the grader's of section 25 (`by_rule` in `host/grade_s5.py`), which gave
the table back at all 32,768 cells. How the database's numbers are read is as in every grading since S2: a tile
has a first frame address and a first word; a line gives a frame of the tile and a bit counted from the tile's
first word, 32 to a word, bit 0 the least significant.

The sites are every site the database names as a SLICEL. Those of the stored table are the sites measured, by the
build's record as in section 25; the rest are the sites not measured. Section 23 has their number as 2,772 of
2,900, in 23 columns of sites that were sampled and six that were not. The grader counts them from the database;
where the counts are other than section 23 said, the result says so.

**4a. Sites not measured, in a column of sites the rule names.** For each of the four LUTs of a site and each of
the 64 addresses, the place the rule gives against the place the database gives for that cell of that LUT: frame
address, word and bit, all three. Counted: the cells that agree and that differ; the cells for which the rule
gives no place; the cells for which the database has no line; the sites at which every cell agrees. Counted apart
by the type of tile with the place of the site in its tile — the six kinds of section 26 — and by the column of
sites. The first differences are listed in full. As in the other gradings, the cells that would agree under
another reading of the database's numbers are counted under each such reading and named; none is taken as
agreement.

**4b. Sites not measured, in a column of sites the rule does not name.** The rule has no column of frames for
them, so it gives no place. Held are the parts that need no column, each for itself, from the places the
database gives for the cells of the site:

- *the half*: the half of the device in which the census has the frame of each cell, against the half the rule
  gives for the row;
- *the word*: the lowest word of the site's cells, against the word the rule gives for the row;
- *the position*: for each LUT, the word above that lowest word and the half word in which each of its cells
  lies, against what the rule gives for the position;
- *the moves*: for each LUT and each address, the frame counted from the lowest frame of the LUT's cells, and the
  bit within the half word, against the move the rule gives for the address.

Those four are the parts section 23 names. **One part more is held, and it is added here, before anything is
built** *(said exactly, 2026-12-28, with section 30: before anything of it was in the tree and before the database
was opened; the draft of the program was being written beside this section, as its third paragraph says)*: *the frames by the place in the pair* — the lowest frame of a LUT's cells, counted within the column of
frames in which the census has it, against the first frame the rule gives for a site of even or of odd number.
The census says in which column a frame lies and where; no column of the rule is needed for it. S3's grading
held the frame of the flip-flops so at the sites of columns that were not measured.

The moves are counted as the rule counts them, from the least of them: the rule's are from the first of a LUT's
four frames, and the least is that frame.

Counted for each part: the sites at which it holds at every LUT, and the sites at which it does not, with the
first of them listed; the sites at which all four parts of section 23 hold, and at which all five do; and, as in
4a, by the type of tile with the place of the site in its tile, and by the column of sites. Where the database
has not a line for every cell of a site, or puts a cell in a frame the census does not have in block type 0, the
parts cannot be read there: the site is listed and holds in none.

**The kinds of place.** Section 26 found the measured sites at all six kinds of place a SLICEL site has in a
tile. The grader lists any kind among the sites not measured that is not among those measured. Section 26 says
there is none; if there is one, the rule speaks there of a kind it never saw, which is where a rule of this
project went wrong three times.

### What is said beforehand

I expect no difference: in 4a every cell where the database puts it, in 4b all five parts at every site, and no
kind of place that was not measured. The reasons are section 26's — every kind of place was sampled, every row
of both halves, and 23 columns — and they are reasons of the same sort that were given before S2.5, S3 and S5.2
and did not hold there. It is said here so that it can be wrong. A difference is a difference of the rule, which
said more than was measured, and is reported as that; the rule is not changed.

### What is built, and how it is checked

- **A program of its own**, `host/grade_s5_rule.py`. The grader of 2026-12-21 (`host/grade_s5.py`) is not
  changed: a test holds its stored grade to what it says, and its lines have their mutants judged. The new
  program takes the reading of the rule from it and the reading of the database from `host/grade_s3.py`, and
  writes nothing; the grade is what it prints.
- **What it says in the end**: "differs" where a cell of 4a is not where the database puts it, or no cell was
  held; where the four parts of section 23 do not hold at every site of 4b; where the part added here does not;
  where a kind of place was not measured; where a site of the table is no site of the database, or the table
  names a site otherwise than the build's record. The command ends in 1 then, and in 0 where nothing differs.
- **Tests** on the made-up device and the made-up database of `tests/test_grade_s5.py`, with a column of sites
  the made-up rule does not name: the comparison has to say "agrees" and "differs" correctly whatever the
  database holds, each part of 4b for itself.
- **Mutants**: those of the new program, judged once by the tool before the database is opened
  (`docs/bram_plan.md`, section 52: a mutant that was judged is not judged again where its lines are not
  changed, so the 42 of `host/grade_s5.py` are not). The nearest tests are the new file's and take seconds, so
  the batch is a matter of minutes and is run on this machine.
- **The tests that list the graders by name** take the new one in, as section 25 has it for the last.
- **Then the database is opened and the grade made, once.** It goes in a directory of its own,
  `evidence/s5_rule_grade_2026-12-28/`: `grade.json` as the program prints it, and `RESULT.md`. A test holds the
  stored grade to what the program says where the database lies beside the tree.
- **The count of what is located** (`host/located.py`) is not changed. Section 23 has it parted, after this
  comparison, into what the database bears out and what it does not; that is made with the count again in S6,
  from this grade.
- **The suite in one process**, once, when all of it is in: a program is new.

No card and no board. Nothing here is pushed without a word of its own.

## 29. The program for section 28, as built (2026-12-28; the database not opened for it, nothing graded)

**`host/grade_s5_rule.py`** makes comparison 4 as section 28 has it, and no other. It takes the reading of the rule
from the grader of 2026-12-21 (`by_rule`; and `luts_of`, the sites of the table by the build's record), the reading
of the database's tiles and lines from `host/grade_s2.py` and `host/grade_s3.py`, and the column and the place of a
frame from the project's reading of its census (`host/s2_2_shares.py`). `host/grade_s5.py` is not changed, nor is
anything that is stored. It writes nothing; the grade is what it prints.

What it does that section 28 did not spell out:

- A column of sites for which the rule says two things is still a column it names: its sites are held cell by
  cell, the rule gives no place there, and that differs.
- A LUT whose cells the database has in two columns of frames has neither its moves nor its first frame.
- A rule whose moves did not begin at nothing would be read as what it says: the moves are held from the least of
  them, and the first frame with that least added. The stored rule's moves begin at nothing.
- The counts by column of sites are in the order in which the sites come, which is the order of their numbers.

**Tests**: `tests/test_grade_s5_rule.py` (35) on the made-up device and the made-up database of
`tests/test_grade_s5.py` — SLICEL sites in five columns of sites, of which the made-up rule names four and the
made-up S5 measured half the sites of those four — with the lines of one type of tile, of one tile or of one column
made other where a test needs it. Each part of 4b is failed for itself, from the database's side and from the
rule's. The suite has 3,243 by the loader. The three tests that list by name the programs that may name the
database take the new one in (`tests/test_grade_s5.py`, `tests/test_grade_s1b1.py`, `tests/test_s1b2.py`); nothing
else of them is changed.

**Mutants**: 73 new, all of the new program; the list has 6,868. While the tests were written each was tried
against them outside the tree, by a script of a few lines and not by the tool, and each failed a test. That is no
judging. They are judged by the tool, once, on this commit, from 6,795 on, before the database is opened
(section 30). No mutant that was judged before is judged again: of the files that have judged mutants none is
changed (`docs/bram_plan.md`, section 52).

**Checked on this tree**, each in a process of its own: the new file (35, OK); the tool's own tests
(`tests/test_mutants_tool.py`, 44, OK — every mutant has its place in its file, and every rule for the nearest
tests is the first to fit some mutant); the three files whose lists changed (36, 5 and 28, OK); and the two
that read every test file (`tests/test_scratch_dirs.py`, `tests/test_stage_designs.py`, OK). The suite in one
process is run when all of section 28 is in.

## 30. The rule held to the database at the sites that were not measured (2026-12-28): nothing differs

**The tool first.** `tests/mutants.py` on `f8ed120`, from 6,795, two copies, 2026-12-28T15:43:31Z to 15:45:36Z, exit 0:
**73 mutants, 73 killed by their nearest tests, none survived**
(`evidence/host_checks/mutants_2026-12-28_s5_rule.txt`). The nearest tests are the new file's, 35 then; the copies
restored pass them. None was judged by the whole suite, since none survived.

**Then the database was opened and the grade made, once** (15:46:00Z to 15:46:16Z, exit 0;
`evidence/s5_rule_grade_2026-12-28/grade.json` as the program printed it, sha256 `950a1ec7…4e18`, and `RESULT.md`).
The database is prjxray-db at `0a0adde`, the checkout of the earlier gradings, with nothing changed in it; the five
files read are those of 2026-12-21, each with the sha256 it had then.

| | | |
|---|---|---|
| the sites | 2,900 SLICEL sites in 29 columns of sites; 128 measured; **2,772 not measured** | as section 23 counted them |
| 4a. in a column of sites the rule names | **556,032 of 556,032 cells** lie where the database puts them | 2,172 sites in 23 columns, each at every one of its 256 cells; the rule gives a place for every cell, and the database has a line for every cell |
| 4b. in a column the rule does not name | the half, the word, the position, the moves: **600 of 600 sites** each; the frames by the place in the pair, the part section 28 added: **600 of 600** | six columns of sites, X1, X2, X3, X5, X7 and X9, 100 sites each; the parts could be read at every site |
| the kinds of place | none among the sites not measured that was not measured | six kinds: 384, 384, 282, 282, 572 and 868 sites not measured, where 16, 16, 18, 18, 28 and 32 were measured |

**Nothing differs**, and under no other reading of the database's numbers would any cell of 4a agree. Each of the six
kinds of place agrees for itself, and each column of sites: the 23 of 4a and the six of 4b. The table names no site or position otherwise
than the build's record, and every measured site is a site of the database.

- **What was said beforehand held in every point** (section 28): no difference in 4a, all five parts at every site of
  4b, no kind of place unseen. The reasons were of the sort that did not hold before S2.5, S3 and S5.2. What is other
  this time is not the reasoning: section 4 chose the sites of S5, after S3, so that every kind of place a SLICEL site
  has in a tile was among them, and they take in every row. One comparison that agrees does not make the next rule
  right.
- **4b gives the rule no place at the 600 sites.** The rule still names no column of frames for the six columns of
  sites, and this comparison supplies none: where nothing differs the program prints no place of the database, and
  none was looked at or kept. What it says is that every part of the rule that can be asked without a column holds
  there.
- **Not compared**: the sense in which a cell reads at a site that was not measured (the rule is of the place of a
  cell); that such a cell takes a write, of which the database says nothing; the sites that were measured, which the
  grade of section 26 holds.
- **One witness.** The database is one more witness, not the answer; the device has not been asked at any of the 2,772
  sites, and one die has been asked at the 128.

**Beside the grade: what a rule says, and the database.** `host/located.py` is not changed, and the count is not made
again here; that is S6's (section 23). The count has 825,296 bits as "said by a rule and not measured" (section 25),
of three kinds, and with this grade each kind has been held to the database: the 253,440 cells of LUT RAM at 990
sites by the grading of S2, the 15,824 places of flip-flops at 1,978 sites by the grading of S3, and the 556,032
cells of ordinary LUTs at 2,172 sites here. None differs. *(2026-12-29: 256 of the first had been measured, by S2.4; so
825,040: `docs/s6_plan.md`, section 15.)* The 700 sites at which S3's rule is wrong lie in columns
that count does not take in, and so do the 600 sites of 4b.

**Tests**: two more, of what is stored — the grade is what the program says of the stored rule and table where the
database lies beside the tree, byte for byte, and what the stored grade says. `tests/test_grade_s5_rule.py` has 37,
and the suite 3,245 by the loader. No program has changed since the tool's run.

**What the comparison ends.** The author has had the database's lines for the LUTs held against every SLICEL site of
the device. What is measured of them from here on says so, the second die's part "from nothing" first (section 24,
point 5), as since 2026-12-21.

**Left of section 28**: the suite in one process, on the tree with all of this in. *(Not run again, the same day: section 31.)*

**For the owner.** S5 stays closed; nothing of it is reopened by this. S6 takes comparison 4 as made, and parts the
count by it. Nothing of this is pushed without a word of its own.

## 31. The suite in one process was not run again (2026-12-28)

Section 28 put a run of the whole suite in one process at the end: "a program is new". It was begun on `12618e3` at
2026-12-28T15:58:52Z, and the author stopped it at 16:04:38Z, after 54 tests, none of them failing. Nothing is said
from it.

**Why.** The owner asked whether the suite had not just been run. It had: on `3e5250f`, 14:39:20Z to 15:37:35Z, 3,208
tests passing (`docs/bram_plan.md`, section 72). The roadmap has the suite in one process due before a stage is
closed, if a program was changed since the last; no stage is closed here. The author had put the run into section 28
unasked, and without saying what it could find that the files run alone could not.

**What has changed since that run, and what was run for it**, each in a process of its own, all passing:

| changed since `3e5250f` | run |
|---|---|
| `host/grade_s5_rule.py`, new; nothing takes it in but its tests | `tests/test_grade_s5_rule.py` (37) |
| `tests/mutants.py`: 73 entries and one rule added, no line of it changed | `tests/test_mutants_tool.py` (44); and the tool's judging of the 73 (section 30) |
| one name more in a list, in three tests | `tests/test_grade_s5.py` (36), `tests/test_grade_s1b1.py` (5), `tests/test_s1b2.py` (28) |
| stored: a directory under `evidence/` that holds no run, and a record under `evidence/host_checks/` | `tests/test_evidence_audit.py` (10) |
| a file more under `host/` and one under `tests/`, for the tests that look at every file there | `tests/test_scratch_dirs.py` (3), `tests/test_stage_designs.py` (8), and the one test that does so in each of `tests/test_bram_predict.py`, `tests/test_bramb_predict.py`, `tests/test_build_ready.py`, `tests/test_s5_6_chain.py` and `tests/test_bramw_host.py` |
| the documents | nothing: no test reads them |

The tests of the last row but one were found by looking through `tests/` for every place that lists files. What a
run of the whole suite could still find is a test that sees the new files by a way not found so. None is known.

**The suite in one process is due before the next close**, as the roadmap has it: a program has been added since its
last run.

**One sentence of the program is not exact.** The note at the head of `host/grade_s5_rule.py` says of the fifth part
of 4b that section 28 added it "before this program was written". Said exactly: before the program was in the tree
and before the database was opened; a draft of the program was being written beside the section (section 28, third
paragraph). The program is left as it is, so that it stays what the tool judged and what made the grade; the
sentence is put right when the file is next changed for a reason of its own.

With this, what section 28 set out is done but for that run. Nothing ran on a board. Nothing of sections 28 to 31 is
pushed without a word of its own.
