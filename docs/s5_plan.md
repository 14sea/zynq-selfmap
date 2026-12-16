# S5 — ordinary LUTs: plan (agreed 2026-12-15; **S5.1 to S5.3, the steps that only read, done on the board on 2026-12-16; the steps that write are not built**)

Section 1 is a tool made before the stage. Sections 2 to 10 are the proposal as it was put to the owner, left as it was;
section 11 has the decision, **a correction to the number of runs in section 5**, and S5.0 as built. Section 12 is a
review of it, sections 13 to 15 the runs of S5.1 to S5.3. The plan of S4 (`docs/s4_plan.md`) is closed; what it handed on is taken up in section 6.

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
