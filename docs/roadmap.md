# What is left of this project, and what comes after it (the owner, 2026-12-19)

S5.4 was on the board on 2026-12-19 (`docs/s5_plan.md`, section 20). The same day the owner set the order of what is left.
**This file is that order, and no more.** It is no go-ahead for any step: each step still has its own proposal, the owner's
decision on each point of it, and the owner's word before anything of it goes on a board. Where a line below is a proposal of
the author's and not a decision, it says so.

**2026-12-21**: steps 1 and 2 are done, and the owner closed S5 the same day (`docs/s5_plan.md`, section 27). Step 5 was
made for that close. Step 3, block RAM, is next. The owner named it "BRAM" the same day, and agreed its plan as proposed (`docs/bram_plan.md`, section 10);
its host side, BRAM.0, is built (section 11 there), and its bitstream is on the card (section 14). BRAM.1's first run was made on 2026-12-22 and the chain halted on it (section 15); the owner decided on it the same day and the host side is built for it (section 16); BRAM.1 as it is made again passed in its four runs on 2026-12-23 and its chain is complete (section 17); BRAM.2 passed in its twenty runs the same day and gave one place for every cell (section 19); BRAM.3 passed in its three runs and confirmed the table at every cell (section 20); BRAM.4 passed in its two runs (section 21): a design reading meanwhile is given wrong words now and then, the cells whole. The four steps are stored. The owner's order for the rest (2026-12-23; `docs/bram_plan.md`, section 22): the two halves of a site and other widths; then the grader and one grading; then the write side — with a list of seven things to do before the grading. For the first of these a proposal was agreed on 2026-12-23 (sections 23 and 24) and its host side, BRAM.5, is built (section 25): a second design, `bram_b`, and the plans of BRAM.6 to BRAM.10. Its bitstream went to the card and its 24 runs were made on 2026-12-24, all passing (sections 27 and 28): one place for each cell of the 120 halves, a site of 36 Kb two halves, the other side of bit 5 as the map of S5 says. Three runs more, BRAM.9e, were made on 2026-12-25 (sections 30 to 33): a read moves the outputs of the memories with a cell in the frame after its last. Both tables were graded against prjxray-db the same day (sections 34 to 38): nothing differs. The write side was proposed and agreed that day (sections 39 and 40); its host side, BRAM.11, is built and was reviewed before it was committed (sections 41 and 42). BRAM.12 was made on 2026-12-26, two runs, both passing: five frames sent back as read were as before. BRAM.13's first run halted its chain the same day: a cell did not keep its write (section 44); a run with the clock of the memories stopped, made alone, found the same of a second cell (sections 45 to 47). An experiment outside the plan, on a branch, then found that the same cell keeps its write when one bit that is no cell — the place that reads one, between the cells of two memories — is sent as zero (section 47). The write side made again with that was proposed and agreed on 2026-12-26 (sections 48 and 49); where it stands is in row 3 of the table below.

**2026-12-28**: step 3 is done. The write side made again was built and run (BRAM.15 to BRAM.18, then BRAM.17 and BRAM.14;
`docs/bram_plan.md`, sections 48 to 71), and **the owner closed the stage on block RAM the same day** (section 72 there). Step 5
was made for that close. The same day the owner called for one comparison of step 6 ahead of it: the rule of S5 held to the
database at the SLICEL sites that were not measured (`docs/s5_plan.md`, section 28). It was made that day (sections 29 and 30
there; `evidence/s5_rule_grade_2026-12-28/`) and **nothing differs**: at the 2,172 sites in the 23 columns of sites the rule names,
556,032 of 556,032 cells lie where the database puts them; at the 600 sites of the six columns it does not name, where it gives
no place, every part of it that needs no column holds. Steps 4 and 6 are left.

**2026-12-29**: the runs of step 4 are made. The owner agreed its plan on 2026-12-28 (`docs/second_board_plan.md`, section 11)
and gave the word for the board the same day (section 13 there). Fifty runs on the second die, `F8B3`, in three parts on
2026-12-28 (sections 14 to 16 there): **each holds to its run of `17A6` in all seven points** of what "it holds" means, and
what the chains wrote is what the chains of `17A6` wrote. The comparison over all of them is stored
(`evidence/b2_compare_F8B3_2026-12-29/`), and the close is section 17 there. Step 5 was made for it. **The owner closed the
step the same day** (section 18 there). Step 6 is left.

**2026-12-29, later**: step 6 is made, without a board, and **the owner closed S6 the same day, and with it this project**
(`docs/s6_plan.md`, section 21). Nothing in this file is left to do. What was not done is part 8 of `docs/report.md`.

## The order

| | step | what it is for | state |
|---|---|---|---|
| 1 | S5.6, the pins | the connections between LUTs, seen through their pins; the instrument for the later work on routing | agreed on 2026-12-20 as proposed (`docs/s5_plan.md`, section 21); the design and the host side are built (section 22); both parts on the board on 2026-12-21 (6 and 24 runs, all passing, 768 writes); the graph found is the design's: 384 of 384 inputs alike, no edge missed, none that is not there; one net costs twelve writes, 92 seconds of board time; its records are closed (`evidence/s5_6a_17A6/RESULT.md`, `evidence/s5_6b_17A6/RESULT.md`) |
| 2 | Grading of S5 | the table and the rule of S5 against prjxray-db | done on 2026-12-21 (`docs/s5_plan.md`, sections 23 to 26; `evidence/s5_grade_2026-12-21/`): nothing differs at the 32,768 cells measured; the rule at the sites not measured was left to S6 by the owner that day, and was held to the database ahead of it on 2026-12-28 (sections 28 to 30 there; `evidence/s5_rule_grade_2026-12-28/`): nothing differs at the 2,772 sites; 0.38 % of the bits of block types 0 and 1 are located by measurement. The owner closed S5 on 2026-12-21 (section 27 there) |
| 3 | Block RAM ("BRAM") | the last of the memory-like bits of the proposal, section 2 | the plan agreed by the owner on 2026-12-21, all points as recommended (`docs/bram_plan.md`, section 10); BRAM.0, the host side, is built (section 11); the bitstream is on the card (section 14); BRAM.1, run 0, on the board on 2026-12-22: the chain halted — an output moved while the frames were read, the cells held (section 15); decided and built on the host: such an output is told, and BRAM.1 is made again with a fourth state (section 16); its four runs passed on 2026-12-23: 2,211,840 candidates in 768 frames (section 17); BRAM.2, twenty runs: one place for every cell (section 19); BRAM.3, three runs: the table confirmed (section 20); BRAM.4, two runs: the memories in use while the frames are read (section 21) — the reading part is done and stored, ungraded. Left, in the owner's order (section 22): the two halves of a site and other widths — agreed (sections 23 and 24), its host side BRAM.5 built (section 25) and reviewed (section 26), on the card (section 27), and BRAM.6 to BRAM.10 on the board on 2026-12-24, 24 runs, all passed (section 28), with three runs more on 2026-12-25, BRAM.9e, which say why outputs moved of memories whose frames were not read (sections 30 to 33) — done and stored; the grading agreed (sections 34 and 35), the grader built and its mutants judged (section 36), the form looked at (section 37), and **graded on 2026-12-25: nothing differs** (section 38; `evidence/bram_grade_2026-12-25/`); then the write side: agreed on 2026-12-25 (sections 39 and 40), its host side BRAM.11 built and reviewed (sections 41 and 42), BRAM.12 on the board on 2026-12-26, complete (section 44), BRAM.13 halted at its first run, a cell not keeping its write, and a second cell the same in a run made alone (sections 44 to 47); an experiment outside the plan, in which the cell kept its write once a bit that is no cell was sent as zero, and a proposal for the write side made again (sections 47 and 48), agreed on 2026-12-26 (section 49) with one change of the prober's image (section 51); BRAM.15, that change and the host side of the three steps made again, built (section 53) and judged by its mutants, 927 of them, all killed (sections 54 and 55); BRAM.16 (the search for the bit a write needs) halted at the first write of its first run on 2026-12-27: a bit that is no cell, sent as one, read one in the frame after as well (section 56); two runs outside the plan the same day, on the branch `exp/bram-gap`: a cell of the memory on the other side keeps a write with the same bit sent as zero, and the bit that halted the search is one bit for the 128 frames of its column (section 56); the owner's word of 2026-12-27: the search is made again, the light way, a proposal first — section 57, agreed in all its points (section 58), built on the branch `exp/bram-gap` and run the same day, a run for a side, each on the owner's word: both complete and as said beforehand — of the 32 bits, each sent other than it reads with a cell turned over, the cell keeps the write with the one that reads one sent as zero and with no other; the 31 others keep what they are sent and show in the frame after (section 59); how that answer enters the plan: the search made again as a step of its own (BRAM.18) with its two runs taken from the experiment, proposed in section 60 and agreed on 2026-12-27 in all its points (section 62); built on the host and its mutants judged, 188 of them, all killed (sections 63 and 64); the two runs taken and the step complete on 2026-12-28 — a place for each side, the second of the 32 bits (section 65); the sets of BRAM.17 and BRAM.14 built from it, and what is said of their eighteen runs stored beforehand (section 66); none of that ran on a board; BRAM.17, run 0, on the board on 2026-12-28 on the owner's word for that run: three cells of three memories on the low side each turned over by a write and turned back, each write with the place of its memory sent as zero — six writes of six kept, everything as said beforehand, and every frame read and every stream sent as in the experiment of 2026-12-26 (section 69); runs 1 and 2 on 2026-12-28 on the owner's word: three more cells with the clock of the memories stopped for each write, all six writes kept, and one cell that was not written as the second frame of a stream and was written at its own address — everything as said beforehand; between them a run 2 whose result could not be pulled over the console: the prober's run whole, the result read back from the card afterwards and the same in its data as that of the run made again, the run set aside; BRAM.17 complete: seven cells of seven memories (section 70); BRAM.14, the sample, on the board on 2026-12-28 on the owner's word for its fifteen runs one after another, each committed as it came and held to what was said beforehand before the next: 960 writes on 480 cells — four of each of the 120 memories, sixty on each side of a stretch — each with the place of its memory sent as zero, every one kept, everything as said beforehand, no piece of a result pulled twice; BRAM.14 complete (section 71). With it the three parts of the owner's order of 2026-12-23 are done — the halves, the grading, the write side; **the owner closed the stage on 2026-12-28** (section 72): what it leaves, what it did not show and what it hands on are there |
| 4 | A second EBAZ4203 ("B2") | whether what `17A6` gave holds on another die | the plan agreed by the owner on 2026-12-28, all eighteen points as recommended (`docs/second_board_plan.md`, section 11); the board is `F8B3`, with the card of `17A6`; B2.0, the host side, is built, and the 131 mutants of its one new program were all killed (sections 12 and 13); on the board on 2026-12-28, in three parts, 50 runs (sections 14 to 16): **every run holds** — 28,975 frames, each bit for bit the frame `17A6` read; the search of S5.1 made again finds the same 32,768 candidates; 134 writes kept; and the control, a write to block RAM without the bit of BRAM.18, not kept, as on `17A6`. The comparison over all was stored on 2026-12-29 (`evidence/b2_compare_F8B3_2026-12-29/`; section 17). The result is half-open: nothing of the second die is held to the database. **The owner closed the step on 2026-12-29** (section 18) |
| 5 | The whole suite in one process | due before a stage is closed, if a program was changed since the last | passed on `a9f171a` (2026-12-21, 2,658 tests, as the first run of the mutant tool in its copy, which the owner let count; the three tests a copy skips were run in the tree); on `b15cf80` (2026-12-23, 2,754 tests) one test failed on a bound that the stored runs of BRAM had reached, and the owner let the run stand with that file run again (`docs/bram_plan.md`, section 22); passed on `1107207` (2026-12-24, 2,849 tests; section 25 there); on `60ef7b1` (2026-12-24, 2,861 tests; section 26 there); and on `37dda39` (2026-12-24, 2,865 tests; section 32 there), before the board runs of BRAM.9e; and on `ce44552` (2026-12-25, 2,925 tests; section 38 there), after the grading of block RAM; on `bf455bc` (2026-12-26, 3,027 tests; section 52 there); on `85fb5a9` (2026-12-27, 3,140 tests; section 55 there); and on `6094c51` (2026-12-27, 3,141 tests; section 61 there), before a push; and on `3105bea` (2026-12-28, 3,201 tests; section 67 there), with BRAM.18 in; and on `3e5250f` (2026-12-28, 3,208 tests; section 72 there), for the close of the stage on block RAM, though no program had changed since the run before it. One program was added later that day, `host/grade_s5_rule.py` with its tests; the suite was not run again for it, and the files that could see it were run alone (`docs/s5_plan.md`, section 31); and on `a00a7de` (2026-12-29, 3,371 tests; `docs/second_board_plan.md`, section 17), for the close of B2, with that program and `host/b2_compare.py` in; and on `6529703` (2026-12-29, 3,450 tests; `docs/s6_plan.md`, section 20), for the close of S6 |
| 6 | S6 | grading, the report, and the end of this project | one comparison of it, the rule of S5 at the sites not measured, was called for by the owner on 2026-12-28 and made that day, ahead of it: nothing differs (`docs/s5_plan.md`, sections 28 to 30); proposed on 2026-12-29 (`docs/s6_plan.md`) and agreed by the owner the same day, all sixteen points as recommended (section 14 there); made the same day, without a board: the count, the check bits and the published formula, the index of the description, and the report (sections 15 to 20 there). **The owner closed it the same day, and with it the project** (section 21 there) |

### 1. S5.6, the pins

The plan of S5, section 7, has the outline, and the author's reservation: in a design of our own the graph of connections is
our own netlist. The owner wants the step, because work on routing is to follow and needs an instrument that sees where a net
ends. So it is to be made as a measurement that can fail (the author's proposal, which the owner took):

- **The judge is not given the netlist.** The prober finds "the output of LUT x reaches pin k of LUT y"; what the design
  holds is committed beforehand and is opened for the comparison only.
- **Controls that must come out empty**: pairs of LUTs that are not connected; and nets of more than one load, and loads
  in other columns, so that a miss or a false edge can show.
- **What comes out** is the graph, the count of edges missed and of edges that are not there, and what one edge costs in writes
  and in board time. The last is what a plan for routing needs first.
- **The design names its die**: a register that reads `DNA_PORT`, so that every run record says on which die it was made.
  The second board (step 4) needs that; a card that is moved from board to board cannot say it.

A write here is a write of S5.4's kind: to a cell this project located, of a LUT of the probe design.

### 3. Block RAM

It is in the scope of the proposal ("Block RAM last") and in no stage of its table. The owner, 2026-12-19: it is done in
this project, before S6 and before the second board, so that one report and one replication have all of it. A note with a
date adds it to the proposal's table when its plan is agreed; the stages are not numbered again. Its name is the owner's
to give.

What is known now, for its proposal:

- Block type 1 has 1,280 frames, a quarter of the bits of block types 0 and 1. What is located so far is, by a rough count that S6 has to make properly,
  under half a percent of them. *(2026-12-29: made properly, with block RAM in it: 13.68 % by measurement — 0.504 % of block type 0
  and 53.47 % of block type 1; `docs/s6_plan.md`, section 15.)*
- The method is S2's — user logic writes known contents, readback finds them — and then S4's for the write side.
- **The risk of the proposal, section 10, stands**: reading block-RAM content may disturb its use. The design has to hold the
  memories still while they are read. If the content cannot be read cleanly, that is a result.
- **A question it can answer on the way**: bit 5 showed when S1b read columns of block type 1, and the rule for bit 5
  (`docs/s5_plan.md`, section 18) was held only to reads since S2.2. Whether the rule holds in block type 1 is not known.

*2026-12-28:* done, and closed by the owner. What is written above is as it stood before the stage. What the stage leaves — the
place of every cell, what a read does to a design that uses its memories, the rule for bit 5 in block type 1, the grade, and what
a write needs — and what it did not show are in `docs/bram_plan.md`, section 72.

### 4. A second EBAZ4203

The EBAZ4205 is not used (the owner, 2026-12-19; the proposal, section 8, said so already). Which EBAZ4203 is the owner's to say.

- **What "it holds" means is written and committed before the run**: the tables of `17A6` — LUT RAM, shift registers,
  flip-flops, the LUTs of S5, block RAM — and the map of the check bits, bit for bit on the second die.
- Most of it is a confirmation, as S5.3 was: the tables are held to what the second die reads. To the second die the tables of
  `17A6` are a database, and the result is labelled so. **A small part is found again from nothing** (the author proposes the
  two members of S5.1), to show that the search too comes out the same.
- Before it: a list of what in the host programs is of `17A6` alone — register values "as recorded on this board", the names
  of directories, the card. If no program changes, no mutant is new.

*2026-12-28, notes of the author; none of them is a decision:*

- The image a second board gets is the one the write side was made with (`docs/bram_plan.md`, section 53). The hardening
  of the image that was to come before a second board (section 26 there) is in it. What that section left besides — small
  things of the console and of the sender, a linker script, the paths of one machine — is still owed (section 72 there).
- The list of what "it holds" means was written before block RAM had a write side. **The bit a write to block RAM needs
  (section 72 there) has no line in the database**, so nothing but this device has said it, where every other place this
  project located has the database as a second witness. Another die is the one other witness it can have. A small sample —
  the three cells there and back of BRAM.17's first run, and the search's two cells — would be for this step's proposal.
- By now the author has seen the database's lines for every kind of bit this project located (the gradings of S1b, S2, S3,
  S5 and block RAM). The part that is "found again from nothing" is to say so in a note (the owner, `docs/s5_plan.md`,
  section 24, point 5).

*2026-12-28, later that day:* the owner said which board it is — the EBAZ4203 `F8B3`, with the card `17A6` was used with —
and asked for the proposal. It is `docs/second_board_plan.md`. Nothing of it is agreed, and no run was made for it; the
board and the card were looked at from the prompt, with commands that read (`evidence/board_F8B3_2026-12-28/`). In one
thing the proposal is not as the note above has it: the run script refuses the sets of the search, so the search's two
cells are asked in another run, and the search itself is put to the owner as another way (section 6 there).

*2026-12-28:* the owner agreed the proposal, all eighteen points as recommended (section 11 there). The step is called
B2. Its host side is begun; each part on the board waits for a word of its own.

*2026-12-28, the host side, B2.0:* built, with no board (section 12 there). The program that holds a run of the second die
to the run of `17A6`, `host/b2_compare.py`, with its tests; the script of the series, rehearsed on made-up runs; 47 of
the 50 runs of the plan made on the twin with the lists the device is sent; the storing rehearsed. The program's 131
mutants are listed and the tool has not judged them: whether and where is the owner's to say. No run was made on `F8B3`.

*2026-12-28, later:* the owner said that the mutants are judged on the development machine, and that the board may be
used then, part after part where nothing stops a part (section 13 there). The tool judged the 131: all killed.

*2026-12-29:* the fifty runs are made (2026-12-28, 19:57 to 23:44 UTC), and no series stopped. Every run holds to its run
of `17A6`: the same question, verdict, records, frames, status, registers and words of the design, with nothing differing
but what the plan named beforehand — the polls of a transfer, two words of U-Boot's, the design's counter, the number of the
die, and where an output of a block RAM moved. The number of the die is `0x07c45c16325885c`, in each of the 11 runs that give
it. The second die says of the bit a write to block RAM needs what `17A6` said: kept with it sent as 0, at 35 cells of ten
memories; not kept without it, at one. The record is `docs/second_board_plan.md`, sections 14 to 17; the results are in
`docs/results.md`. What the step does not show is section 9 there, and that 39 of the 50 runs are of the second die by the
readings round them and not by a reading of their own.

*2026-12-29, later:* the owner said that the board was not exchanged between the runs, and closed the step (section 18
there). Everything since `8ef3b91` is pushed on the owner's word of that day. Step 6 is next; it has no proposal yet.

### 6. S6

Grading and the report, as the proposal has it, and with it:

- the rule of S5 held to all SLICEL sites, and not only to the 128 that were measured — three times so far a rule or a prediction
  went wrong where it spoke of sites of a kind that had not been sampled (S2.5, S3, S5.2) — *2026-12-28: called for by the owner
  ahead of S6 and made that day; nothing differs at the 2,772 sites that were not measured (`docs/s5_plan.md`, sections 28 to
  30). S6 takes it as made*;
- the figure the proposal, section 9, says is still missing: which part of the bits this project has located — *2026-12-29:
  counted (`docs/s6_plan.md`, section 15)*;
- what of the scope was not done, said plainly.

S6 closes zynq-selfmap. The tree is tagged; what follows copies from it and does not change it.

*2026-12-29:* the owner asked for the proposal. It is `docs/s6_plan.md`. Nothing of it is agreed and nothing of it is
built. As it is proposed it uses no board: each stage was graded at its own close, so what is left is the list of
differences in one place, the count made again with block RAM, the description named in one place, the report, and
the close.

*2026-12-29, later:* the owner agreed the proposal, all sixteen points as recommended (section 14 there). With it the
map of the check bits is held to a published formula, as a comparison of its own and no grade. The mutants of the new
programs are judged on the development machine. S6.0, the count, is begun.

*2026-12-29, S6.0:* the count is made (section 15 there; `evidence/s6_count_2026-12-29/`). By measurement 2,274,800 of the
16,625,408 bits are located, 13.68 %, and rules give 825,040 places more, each borne out by the stored grades.

*2026-12-29, S6.1:* the map of the check bits is held to the formula in the tools of Project X-Ray (sections 16 and 17 there;
`evidence/check_word_formula_2026-12-29/`): the same word at all 3,208 places.

*2026-12-29, S6.2:* the index of the structure description is `description/index.json`, 24 files, with a guide beside it
(section 18 there).

*2026-12-29, S6.3:* the report is `docs/report.md`; section 19 there has the source of each number in it. What of the scope was
not done is its part 8. The suite passed the same day, and the report was read a second time against the records and corrected
(section 20 there).

*2026-12-29, the close:* the owner closed S6, and with it this project (section 21 there). The tag is `v1.0.0`, on the commit of
the close.

## Not in this project

- **Routing** is a new project, with a proposal of its own: a pilot, the proposal, reading, and only then writing. The proposal
  of this project keeps routing out of scope for two reasons — a blind write may connect two drivers, and a wire cannot be
  seen from inside — and the new one has to answer both. The author's notes for it, none of them decided:
  - first by reading only: designs whose routes are fixed by constraints, read back, and the bits that follow the route;
  - a write only between two configurations that were each seen in a design that was loaded, and on a board that may be lost;
  - whether a route named in Vivado's words is "the constraints of our own design" under the closed-book rule is the owner's
    to rule;
  - a pilot before the proposal: one net, two routes that differ in one switch, and whether the difference is a few bits;
  - a design costs a build, its way to the card, and its reading — eight runs, about an hour, if all of block type 0 is read as
    in S5.3 — so switch by switch is out of reach, and a rule that speaks for places not sampled is where this project went
    wrong before.
- **A device without a PS (XC7K70T)** is another new project, as the proposal, section 2, has it. The prober there cannot
  come in through PCAP.
- Other families are not planned.
