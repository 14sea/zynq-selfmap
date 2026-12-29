# Results in detail

This file contains the results of each stage in more detail than `README.md`.
Until 2026-12-14, this text was in `README.md`. It is here without change, but for the headings of the part about S4, the division of that part into paragraphs, and the notes that have a date.
The record of each step, with all its numbers, is in the plan of its stage (`docs/s1b_plan.md`, `docs/s2_plan.md`, `docs/s3_plan.md`, `docs/s4_plan.md`).
The results of S5 and its grading were added on 2026-12-21. The record of S5 is `docs/s5_plan.md`.
The results of BRAM.1 to BRAM.10 were added on 2026-12-24, those of BRAM.9e and of the grading of block RAM on 2026-12-25. The record of BRAM is `docs/bram_plan.md`.
The results of the write side of block RAM (BRAM.12 to BRAM.18) were added from 2026-12-26 to 2026-12-28, each on the day of its runs.
On 2026-12-28 the owner closed the stage on block RAM, and `README.md` was made shorter. The changes of the image in BRAM.15 were in `README.md` only; they are here now. All other results that `README.md` gave were in this file.
The results of B2, the second board, were added on 2026-12-29, and the owner closed B2 on the same day. The record of B2 is `docs/second_board_plan.md`.
A note in italics with a date tells where a later result changed an earlier statement.

## Results of S1b

- Block type 0 has 3,864 frame addresses. Block type 1 has 1,280 frame addresses.
- The 5,144 addresses are the same as in prjxray-db.
- Block type 2 has 112 frame addresses. All their frames contain zero. The database has no data for them.
- The census is in `census/`.

## Results of S2

These results are closed-book, with one exception. In step S2.5, the site of each table comes from the initial words that the design put in the memories, and the predictions of S2.4 and S2.5 use the frames with those words. The proposal (section 3) calls this half-open. The grading came after the results (see "Grading of S2").

- Control register 0 reads `0x00000501`. Bit 8 is set. Thus the readback shows the contents of LUT RAM.
- LUT RAM, one site, four memories of 64 bits:
  - 256 bits of block type 0 follow the 256 cells.
  - The bits are in the frames `0x00401220` to `0x00401223`, in words 61 and 62.
  - Each cell has one bit. A different run for each cell agrees with the table.
- Shift registers, one site, four registers of 32 outputs:
  - 256 bits follow the 128 outputs. 128 bits show the value of an output, one for each output.
  - The other 128 bits show the opposite value: 120 outputs have one such bit, the first output of each register has two, and the last has none.
  - The bits are in the frames `0x00001820` to `0x00001823`, in words 40 and 41.
  - The prediction gave these frames and these words before the run.
- The two tables are `evidence/s2_3_17A6_2026-11-23/ram_map.json` and `evidence/s2_4b_17A6_2026-11-23/srl_map.json`.
- LUT RAM, 110 sites, four memories of 64 bits at each site (step S2.5):
  - The design gives each of the 440 memories a different initial word. The search found each word one time in the frames. Thus each memory has a known position.
  - 28,160 bits of block type 0 follow the 28,160 cells. Each cell has one bit.
  - A different run for each cell agrees with the table at all the sites.
  - The table is `evidence/s2_5b_17A6/ram_map.json`.
- The prediction of step S2.5:
  - Before the run, a prediction gave the position of each of the 440 memories. It is in `evidence/s2_5_prediction_2026-11-23/`.
  - 432 memories are in the predicted position.
  - 8 memories, at two sites, are not. They are in the predicted words, but six columns of frames lower.
- The rule of step S2.5 is `evidence/s2_5b_17A6/rule.json`. It has five parts:
  - Four parts are correct for all the 110 sites: the sequence of the bits in a memory, the word and the half word for each LUT position, the half of the device, and the word for each row.
  - The part for the column is not one rule. It is correct for the site columns X16 to X42. The site columns X10 and X12 are six columns of frames lower.
  - The measurement is for 110 of the 1,500 sites of this type. For the other sites, the rule is not a measurement.

## Results of S3

These results are closed-book in their programs. In the grading of S2, the authors saw the lines of the database for the flip-flops of SLICEM sites. They did not keep the numbers. The descriptions of S3 say this.

- Control register 0 (COR0) reads `0x02003fe5`. Bit 23 (SINGLE) is clear. Thus the design can capture more than one time.
- After a capture, the readback through PCAP shows the state of each flip-flop. Each place reads the opposite value (it is inverted).
- One site, `SLICE_X10Y77`, eight flip-flops (steps S3.2 and S3.3):
  - A search of all block type 0 found eight bits that follow the eight flip-flops, in frame `0x00000d1f`, words 55 and 56. No other bit of block type 0 follows them.
  - Each of the eight bits follows one flip-flop through 52 captures. The table is `evidence/s3_3_17A6_2026-12-01/ff_map.json`.
- 222 sites, 1,776 flip-flops (step S3.4): 111 SLICEM sites and the 111 SLICEL sites adjacent to them, with the four types `FDRE`, `FDSE`, `FDCE` and `FDPE`:
  - A search of all block type 0 found 1,776 bits that follow the flip-flops, all inverted. Each bit follows one flip-flop. Each flip-flop has one bit.
  - The table is `evidence/s3_4_part2_17A6/ff_map.json`.
  - The positions in the two words of a site's row:

    | Position | SLICEM | SLICEL |
    |---|---|---|
    | AFF, A5FF, B5FF, BFF | first word, bits 3, 6, 22, 28 | first word, bits 4, 5, 23, 29 |
    | CFF, C5FF, D5FF, DFF | second word, bits 1, 9, 19, 26 | second word, bits 2, 10, 20, 27 |

  - The positions are the same for the four types of flip-flop.
  - The flip-flops of a site are in one frame: frame 31 of the 36 frames of its column. At the 110 sites that S2.5 also measured, this is one frame before the four frames of the LUT RAM.
- The prediction of step S3.4 is in `evidence/s3_4_prediction_2026-12-02/`. It came before the runs. It gave the position of each of the 888 flip-flops at SLICEM sites, and only the column of each of the 888 at SLICEL sites. All of this was correct.
- The rule of step S3.4 is `evidence/s3_4_part2_17A6/rule.json`. Its five parts are correct for all the 222 sites: the bits of the site, the sense, the half of the device, the column and the word for each row.
- The search also found 140 bits that change but follow no flip-flop, and 6 bits that change between two captures of the same state. 100 of the 140 are in the frames `0x00001b9c`, `0x00001b9d`, `0x00401b9c` and `0x00401b9d`. They are the same bits that S3.2 found. What these bits are is not known.

## Grading of S2

The grading was on 2026-11-26. Before the grading, a document gave the comparisons (`docs/s2_plan.md`, section 57). The result is in `evidence/s2_grade_2026-11-26/`.

- There is no difference.
- LUT RAM: the 28,160 bits of step S2.5 and the 256 bits of step S2.3 are in the same positions as in prjxray-db.
- Shift registers: the 256 bits are bits of the contents of the correct LUTs. The database does not give the sequence of the stages. Thus there is no grading for the sequence.
- The rule: the four correct parts are correct for all the 1,500 sites of this type in the database. The 11 measured columns are correct.
- For the 990 sites that are not measured but are in measured columns, the rule gives the same positions as the database: 253,440 bits.
- The sites of this type are in 15 columns. 4 columns (X0, X4, X6, X8) are not measured.
- The grading does not show that a write to these bits changes a LUT. That is the subject of S4.

## Grading of S3

The grading was on 2026-12-04. Before the grading, a document gave the comparisons (`docs/s3_plan.md`, section 53). The result is in `evidence/s3_grade_2026-12-04/`.

- All the measured places agree with prjxray-db: the 1,776 flip-flops of step S3.4 and the 8 flip-flops of step S3.3.
- As loaded, each of the 1,784 places reads the opposite of the initial value. The database gives the same sense.
- The rule: the half, the word and the frame are correct for all the 4,400 SLICEM and SLICEL sites in the database. The 22 measured columns are correct. At the 110 sites that S2.5 also measured, the flip-flops are one frame before the LUT RAM, as the rule says.
- For the 1,978 sites that are not measured but are in measured columns, the rule gives the same positions as the database: 15,824 flip-flops.
- One difference. The rule gives one set of eight bits for each type of site. But in the database the bits depend on the position of the site in its tile: the first site or the second site. Each measured SLICEM site was the first site of its tile, and each measured SLICEL site was the second. Thus the measurement could not show the difference. At the 700 SLICEL sites that are the first site of a tile with two SLICEL sites, the rule is incorrect by one bit at each position. These sites were not measured.
- The grading does not show that a write to these bits changes a flip-flop. *(2026-12-05: S4 does not write these bits. UG470 says that GRESTORE gives the flip-flops their initial state, and this project does not send GRESTORE. See `docs/s4_plan.md`, section 9.)*

## Grading of S5

The grading was on 2026-12-21. Before the grading, a document gave the comparisons (`docs/s5_plan.md`, sections 23 and 24). The result is in `evidence/s5_grade_2026-12-21/`.

- All the measured cells agree with prjxray-db: the 32,768 cells of 512 LUTs at 128 SLICEL sites.
- The number of a cell is the same as in the database. No LUT has its cells in a different sequence.
- A cell that contains one reads one. The database gives the same sense.
- The database has SLICEL sites in six positions in its tiles. The 128 measured sites include all six positions.
- The grading did not examine the rule at the 2,772 SLICEL sites that were not measured. That comparison was made on 2026-12-28. Refer to the next section.
- A count without the database (2026-12-21, before block RAM): the project has located 62,960 of the 16,625,408 bits of block types 0 and 1 by measurement. This is 0.38 %. The rules give positions for 825,296 more bits that were not measured. *Correction of 2026-12-29: 825,040. Refer to the last section of this file.*

## The rule of S5 at the sites that were not measured

The comparison was on 2026-12-28. The owner asked for it before S6. Before the comparison, a document gave the method (`docs/s5_plan.md`, section 28), and the program was made and its 73 mutants were killed (sections 29 and 30). The program is `host/grade_s5_rule.py`. The result is in `evidence/s5_rule_grade_2026-12-28/`.

- prjxray-db has 2,900 SLICEL sites in 29 columns of sites. S5 measured 128 sites in 23 columns, and the rule names these 23 columns. Thus 2,772 sites were not measured: 2,172 in the 23 columns, and 600 in six columns that the rule does not name (X1, X2, X3, X5, X7 and X9).
- At the 2,172 sites, the rule gives the same frame, word and bit as the database for all the 556,032 cells.
- At the 600 sites, the rule gives no position, because it has no column of frames for them. The comparison examined the five parts of the rule that do not use a column: the half of the device, the word, the position of each LUT, the moves (the frame and the bit of each of the 64 cells of a LUT), and the first frame of a LUT for an even or an odd site number. Each part is correct at all the 600 sites. The comparison did not print the frames of these columns, and it does not add them to the rule.
- A SLICEL site can have six positions in the tiles of the database. Each of the six is among the measured sites. Thus the rule does not speak about a position that was not measured.
- The prediction before the comparison was "no difference". It was correct. Three earlier rules or predictions were incorrect at sites of a type that was not sampled (S2.5, S3 and S5.2).
- The comparison does not show the sense of a cell at a site that was not measured. It does not show that such a cell accepts a write.
- With this comparison, the gradings have examined all the 825,296 positions that the rules give for bits that were not measured: 253,440 cells of LUT RAM (grading of S2), 15,824 flip-flops (grading of S3) and 556,032 cells of LUTs. No position differs from the database. The count is not changed. It is made again in S6. *Correction of 2026-12-29: 256 of the 253,440 cells had been measured in S2.4. Thus the number of positions that were not measured is 825,040.*

## Grading of BRAM

The grading was on 2026-12-25. Before the grading, a document gave the comparisons (`docs/bram_plan.md`, sections 34 and 35), and the grader was made and its 91 mutants were killed (section 36). Before the grading, the form of the database's files was examined with all numbers removed (section 37); the grader was not changed. The result is in `evidence/bram_grade_2026-12-25/`.

- All the cells agree with prjxray-db: the 2,211,840 cells of the 120 halves of `bram_b`. This includes the 245,760 parity cells. The two types of tile and the two halves of a tile each agree.
- The number of a cell is the same as in the database, through the relation of UG473 between a word of the memory and the `INIT` and `INITP` values. No half has its cells in a different sequence.
- A cell that contains one reads one. The database gives the same sense.
- The table of `bram_a` agrees also: the 2,211,840 cells of the 60 memories of 36 Kb, through the rule of BRAM.8 for the two halves.
- In the opposite direction, each of the 2,211,840 lines of the database for the content of block RAM is at a position of the table. No position of the table is without a line.
- The 60 pairs of halves agree with the tiles of the database.
- The database has no line of block type 1 at the 7,680 bits that read one for all contents. The grader counts 60 of these bits below lines of the other files. Those lines are of block type 0, and the grader reads them as block type 1; `RESULT.md` gives the explanation. The count is not a result.
- The grading did not examine the settings of a memory, the effect of a read on the outputs, or a write. The project has not written to block RAM through the configuration memory. *(2026-12-28: this was correct on the day of the grading. The project wrote to block RAM from 2026-12-26; refer to "BRAM.12 and BRAM.13" and the parts after it. The write side has no grading: it finds no new position of a cell, and the database has no line at the bit that a write needs.)*

## S4, step by step

This part is the text of the status table of `README.md` on 2026-12-13. It is not in Simplified Technical English. S4 was closed on 2026-12-14.
The section numbers refer to `docs/s4_plan.md`.

### S4.0 and S4.1: the image that can write, and a frame sent back as it was read

In work. The owner agreed the plan on 2026-12-05 (`docs/s4_plan.md`). The programs for the first two steps (S4.0, S4.1) are written and tested on the host (section 16 of the plan). A review found faults in them, and they are corrected (section 17). S4.0 ran on the board on 2026-12-05 and passed: the new image, sending no frame, reads what the image before it read, and COR1 is zero — the device does not read itself back in the background (section 19; `evidence/s4_0_17A6/`). S4.1 ran the same day, two runs, both pass: the first frame this project sent to the device — a frame of the LUT RAM sent back as it was read — is taken, and nothing read afterwards is changed (section 20; `evidence/s4_1a_17A6/`, `evidence/s4_1b_17A6/`). The second run did not test what it was made for (the frame it sent back was still the frame as loaded), and no run of S4.1 can show that a frame is written at all. A third run, which sets every cell of the RAM first so that the frame sent back is not the frame loaded, ran on 2026-12-06 and passes: the frame differed from the loaded one in its 64 cells of the RAM, the device took it, and nothing read afterwards is changed (sections 22 and 23; `evidence/s4_1c_17A6/`). On the way a fault of the mutant tool was found and corrected: a mutant could be given the failing tests of the mutant judged before it (section 21).

### S4.2: one located bit changed by a write, and changed back

The next step, S4.2 — one located bit changed by a write, and changed back — is agreed (sections 24 and 25), and its host side is built and tested (section 26): two runs, one that turns over a cell holding zero and one that turns over a cell holding one, with the image unchanged. A review of it found four faults, none of which could pass a run that should fail; they are corrected (section 27). The mutant tool then judged the 112 mutants it had not judged: 111 were killed and one survived, which no run can tell from the program; a test was written for it, and the tool then killed it (section 28). The first run of S4.2 ran on the board on 2026-12-06 and passes: one located bit of the LUT RAM, written from 0 to 1, made the design read 1 at that cell's address and changed nothing else read, and writing it back undid it — the first bit this project has changed by a write, and the first run that shows a frame it sent was written (section 29; `evidence/s4_2a_17A6/`). Bit 5 of the status showed after every read of the frame while its bit was changed, where it had not shown before. The second run, made the same day on the owner's word, passes too: with every cell set by user logic, another located bit written from 1 to 0 cleared that cell as the design reads it and changed nothing else, and writing it back undid it; bit 5 showed where the first run had led to expect and nowhere else (section 30; `evidence/s4_2b_17A6/`). S4.2 is done: for two cells, the bit located by reading is the cell.

### S4.3: each of the 256 cells of one site

The next step, S4.3 — every one of the 256 cells written and written back, 32 cells a run — is agreed (sections 31 and 32). Its host side is built and tested, with the image unchanged, and a rehearsal on the twin with the board's own lists passes for all sixteen runs; a review of it found six faults, which are corrected (section 33). The sentence of sections 24 and 31 that a run ends where bit 5 of the status does not clear was wrong and is corrected there: such a run goes through, and the chain of runs halts after it. The mutant tool then judged the 423 mutants it had not judged or whose file the step changed: all were killed (section 34; a second run of the same 423, on a second machine, gave the same 423 verdicts). **Part 1 is complete** (2026-12-07; sections 35 to 37, `evidence/s4_3_part1_17A6/`): eight runs, all PASS. Each of the 256 bits S2.3 located, written from 0 to 1 through the configuration port, was read as 1 by the design at that cell's address and nowhere else, and writing it back undid it — 512 writes, each whole; bit 5 showed where the rule says and nowhere else. The two runs that write the last frame of the column, whose stream carries a frame of the next column as read, were as the others, and nothing they read changed. The runs cannot show whether the second frame of a write is written. **Part 2 is complete too** (2026-12-07; sections 38 to 40, `evidence/s4_3_part2_17A6/`): the same eight runs with the RAM first set to ones by user logic, all PASS. Each of the 256 bits, written from 1 to 0, was read as 0 by the design at that cell's address and nowhere else, and writing it back undid it — 512 writes more, each whole; bit 5 after the same records as in part 1. No cell follows in one part and not in the other, and the two cells S4.2 wrote are as it had them. So for every cell of the slice the bit S2.3 located by reading is the cell, set and cleared through the configuration port from both states.

### Bit 5 of the status

What comes next was agreed on 2026-12-07: first what raises bit 5 of the status, then the wider step S4.4. A first pass over the 114 stored runs that record the status after every read, by a script and with no board (section 43, `evidence/bit5_stored_runs_2026-12-07/`): the flag is a function of what was read, with no exception; every content that did not raise it has an even number of ones, and two such contents of a frame are never fewer than four bits apart; it does not follow who wrote the bits. A second pass (section 45, `evidence/bit5_candidate_d_2026-12-07/`) held one candidate against the same contents — one check, the same for every frame, that adds up: nothing stored contradicts it, the stored runs ask it of little, and it predicts sets of four cells of the LUT RAM that should leave a frame quiet. A run on the board asked it (sections 46 to 48, `evidence/s4_b5_17A6/`, 2026-12-08; a run that only reads, the cells set by the design): forty states, 80 reads, bit 5 after the 26 predicted and no other — the sets of four are quiet in each of the four frames, together, and taken from all ones; one, two or three cells of a set, or a set with one cell exchanged, raise it. What the device computes is not established, and the frames of the shift registers are not explained.

### S4.4a and S4.4b: all of block type 0 round two writes, and four bits of one frame

S4.4 was proposed and agreed on 2026-12-09 (sections 49 and 50), in six parts. The programs for its first round are written and tested on the host (section 51): a pass that reads all of block type 0 before, with two cells turned over by writes, and after, every frame held to what S2.2 stored; and four bits of one frame changed by writes. The mutant tool judged the 458 mutants of the round on 2026-12-09: all killed (section 52). Run 0 of the pass ran on the board on 2026-12-10 and its chain halted at it: the frames, the writes and bit 5 were as said, but the judge failed the run because the design's counter went on further between two readings than the judge allowed — a bound taken from runs that read 72 frames, where the pass reads 488 (section 54). That was a fault of the judge, not of the board. The bound of the pass is changed and the halted run is set aside as stored (section 55), and the mutant tool judged the 115 mutants of the changed judge: all killed (section 56). The pass then ran on the board on 2026-12-10 and is complete (section 57, `evidence/s4_4a_17A6/`): eight runs, every one of the 3,864 addresses of block type 0 read in three states — before, with two cells of the LUT RAM turned over by writes, and after — and each of the 11,592 frames the frame S2.2 stored, but for the two bits written; 32 writes, each whole; bit 5 after exactly the records said. The counter's step stayed under the changed bound in every run. The four bits of one frame (S4.4b) ran the same day (section 58, `evidence/s4_4b_17A6/`): four cells of one frame of the RAM turned over by writes one after the other and back, each write taken with the others standing and each cell read by the design; bit 5 raised with one, two or three of the four standing and quiet with all four, as said beforehand. The first round of S4.4 is done on the board.

### S4.4c and S4.4d: one place of the shift registers written, and shifted

The programs for the second round are written and tested on the host (section 59): one place of the shift registers' outputs turned over by a write, at four kinds of place taken from the map S2.4 stored — in four runs turned back by a second write (S4.4c), in four more followed by one shift and then 32 (S4.4d). What such a write does is what these runs ask; the judge holds the base and sets down the rest. The runs of each part are made by a chain in the order the owner names; a run that stops where the device did not read back what was sent is kept as a finding, and the chain goes on past it only on the owner's word (section 60). The mutant tool judged the round's mutants and every other mutant of the run script: all killed (sections 59 and 60). S4.4c ran on the board on 2026-12-11 (section 61, `evidence/s4_4c_17A6/`): four runs, in the order the owner named. The two places that read as they are — one of a cell with two places, one of a cell with a single place — took the write and kept it: the design read that output turned and no other, and a second write turned it back with every frame as before; in the cell with two places the other, inverted place turned with it. The two inverted places did not keep a write of their own: the stream was sent, the transfer ended clean, and the frame read back as it was before. Those two runs stopped there, as the prober is built to, and are kept as findings; the board was switched off and on by hand after the first of them. Bit 5 showed after exactly the records said beforehand in all four runs. S4.4d ran the same day for the two places that took the write (section 62, `evidence/s4_4d_17A6/`): after one shift the design read the next output of the register turned, and the frames differed at that output's places and no longer at the place written — from the last output of a register nothing the run reads changed — and after 32 more shifts everything was as with the registers all zero. No run of S4.4d was made for the two inverted places.

### S4.4e: each place of the shift registers

S4.4e — every place of the shift registers, from the write side — was proposed and decided on 2026-12-12 (sections 63 and 64): two rounds, the first with the image as it is, for the 116 places that read their output as it is and have no other place of their cell in the two frames a write reads back; the second with the image changed in one thing, for the other 140. The host side of round 1 is built (section 65): four runs a part, with the registers all zero and all one, each place turned over by a write and back by a second with the design read between. The mutant tool judged it on 2026-12-13: 575 mutants, 575 killed (section 66). Round 1 ran on the board the same day, both parts, four runs each (section 67; `evidence/s4_4e_round1_part1_17A6/`, `evidence/s4_4e_round1_part2_17A6/`): every one of the 116 places took the write and kept it, from zero to one and back and from one to zero and back — while a place was turned over the design read that place's own output turned and no other of the 128, and after the second write every output read as before. With a run's last place turned over the frames differed at that place and, where its cell has an inverted place, at that one too — the other place of a cell turns with the place written (seen for two cells here, one in S4.4c). Bit 5 showed after exactly the records said beforehand in all eight runs. No run stopped. The other 140 places — the 128 inverted ones and 12 with another place of their cell in the frame after the one written — are round 2, which changes the image. On 2026-12-13 the owner agreed section 68 — before round 2, one run that asks whether the second of the two frames of a write's stream is written at all, which nothing so far had asked — and the host side of round 2 is built (section 69): the image's second change (a second form of the write block, in which a write names the bits that are let be at the reading after it, and may turn over a bit of the second frame of its stream; a block of the first form is taken as before), that run, six runs for the 140 places, the first run of S4.4c made again with the new image, the chain of round 2 and the description of the two rounds. The owner had it reviewed the same day; the review's seven points stand and are in (section 70). Nothing of round 2 has run on a board, and the mutant tool has not judged it.

*2026-12-14:* the mutant tool judged the 1,655 mutants of the twelve files that round 2 changed or added: all killed. 80 of them were judged a second time, on a second machine, and killed again (sections 71 and 72). The first step of round 2 ran on the board the same day: run 1 of S4.4c made again with the new image, the same in everything that is held (section 73; `evidence/s4_4e_round2_again_17A6/`); two write streams more. Then the run on the second frame (section 74; `evidence/s4_4e_round2_second_frame_17A6/`): two streams at `0x00401220` carried the frame after it with one cell of the RAM turned over, and it was not written — reading C was reading B in every bit, the design read every cell as loaded — where the same bit sent as the first frame of a stream at `0x00401221` was kept and turned back. That is the answer said beforehand, for one place. Four write streams more. Then the first of the six runs for the 140 places (section 75; `evidence/s4_4e_round2_part1_17A6/`): the six places of `0x00001821`, word 40, that round 1 left out, each turned over by a write and turned back — the place kept the write, the other place of its cell, inverted and in the frame after, read turned with it, and the design read that output turned and no other, as said beforehand. Twelve write streams more. Then the other five runs (section 76), and round 2 is complete: the six places of word 41 as those of word 40; and of the 128 inverted places — 32 a run, in `0x00001820` and `0x00001822`, words 40 and 41 — no write stayed: at each of the 256 writes the two frames read back as they were read before, the design read every output zero throughout, and bit 5 showed after no record. All 140 places are as said beforehand. The description of the two rounds (`evidence/s4_4e_round2_part1_17A6/srl_write_map.json`) has all 256 places: 128 kept the first write and the design read their output otherwise, 128 did not. 268 write streams more, 1,833 in all. The whole suite passed on that tree (2,252 tests), and the owner closed S4 the same day (section 77).

### The write streams

Until S4.1 (2026-12-05), no program of this project wrote to the configuration memory; S4.1 to round 1 of S4.4e sent 1,547 write streams (3, 4 and 1,024 in S4.1 to S4.3; 36 in S4.4a — 32 in the eight runs of the pass and 4 in a first run that was set aside — 8 in S4.4b, 6 in S4.4c, of which the 2 to inverted places of the shift registers left the frame as it was, 2 in S4.4d, and 464 in round 1 of S4.4e), each to a frame in which S2 found cells; a stream of S4.3, S4.4a or S4.4e for the last frame of its column carries the first frame of the next column too, unchanged. *2026-12-14:* round 2 of S4.4e sent 286 more, 1,833 in all: 2 in the run of S4.4c made again, 4 in the run on the second frame, and 280 in the six runs for the places, of which the 256 to inverted places left the frame as it was. Of those 4, two carried their second frame with one bit turned over — the only streams of the project whose second frame was not sent as read — and the device did not write it (`docs/s4_plan.md`, section 74). In S3, a capture in the design (`CAPTUREE2`) caused the device to write the state of the flip-flops into configuration memory cells. The prober sent no frame and no write command for this (`docs/s3_plan.md`, section 3).

## Results of S5

S5 was closed on 2026-12-21. The record of each step is in `docs/s5_plan.md`, and each directory `evidence/s5_*` has a file `RESULT.md`.

### S5.1 to S5.3: the position of each cell

The contents of an ordinary LUT are in the bitstream, and the design cannot change them. The design `s5a` has 512 LUTs at 128 SLICEL sites and 33 members. The members are different only in the contents of the LUTs.

- Each of the 32,768 cells has one position (`evidence/s5_2_17A6/table.json`).
- One rule gives the positions at all 128 sites (`evidence/s5_2_17A6/rule.json`).
- A member that was not used to make the table confirmed all the positions (S5.3).
- The prediction made before the runs was correct in six parts and incorrect in one: the sequence of the four frames of a LUT.
- In each frame with cells, bits 0 to 12 of word 50 change with the cells. They are not cells.

### S5.5 and S5.4: writes

- S5.5 (2026-12-17): 44 cells of LUT RAM at 11 sites, 88 writes. Each time, the design read the change at that cell, and no other bit that the prober read changed.
- S5.4 (2026-12-19): 344 cells of SLICEL LUTs at 23 sites, 688 writes. One site was written at all its 256 cells. Each time, the design read the change at that cell, and no other bit that the prober read changed.

### Bit 5 of the status

- The thirteen bits of word 50 are a check of the contents of a frame. The project calculated the relation from the frames that the device gave (`docs/s5_plan.md`, section 18).
- The bit shows after a read of a frame in which the thirteen bits are not correct for the contents.
- The bit was predicted for each read before the runs of S5.4. The prediction was correct at all 5,231 records: the bit showed after 1,062 of them and after no other.
- In the part of S5.6 that writes, the prediction was correct at all 4,032 records. The bit showed after 1,152 of them and after no other.
- At the end of S5, this was known for block type 0 only. The runs of BRAM showed it in block type 1 also (see the results of BRAM).

### S5.6: the connections between LUTs

The design `s5b` has 64 LUTs at 16 sites in eight columns. Each of the 384 inputs is connected to the output of another LUT or to a bit of a register. In member `p0` each LUT gives the value at its first input, in `p1` the value at its second input, and so on to `p5`.

- Part 1, six runs without a write: each LUT contains what its member loaded.
- Part 2, 24 runs: 768 writes. Each LUT was changed and restored in each member. The design read each of the 384 changes.
- A program found the driver of each input from these readings alone: 92 inputs are connected to LUTs and 292 to the register. No program that finds the graph reads the nets of the design.
- The graph was committed. Then it was compared with the nets of the design, which were committed before the runs. All 384 inputs agree. No net was missed, and no net was found that the design does not have.
- 26,496 control readings: 25,993 where the nets say that no LUT changes, and none changed; 503 where the nets say that a LUT changes, and each changed.
- For one net, 12 writes show where it ends at all the LUTs. They take approximately 92 seconds on the board. The full step took 1 hour and 50 minutes on the board.
- The first start of part 1 stopped when U-Boot loaded the design. Nothing was written. The record of that run is kept (`evidence/s5_6a_17A6/halted_at_run00/`).
- The method does not show the wires of a net. It was done on one board and with one design that the author made.

## Results of BRAM (block RAM; closed on 2026-12-28)

The record of each step is in `docs/bram_plan.md`. The owner closed the stage on 2026-12-28 (section 72 of the plan). Its two tables were graded on 2026-12-25 ("Grading of BRAM", below the grading of S5).

### BRAM.1 to BRAM.3: the position of each cell

The design `bram_a` has 60 memories of 36 Kb, which are all the block RAM of the device. Each memory has one port of 36 bits. The design writes one of 44 contents to all the memories.

- 2,211,840 bits of block type 1 follow the contents, in 768 frames. The design has 2,211,840 cells (BRAM.1, four runs).
- Each cell has one position (`evidence/bram_2_17A6/table.bin`; BRAM.2, twenty runs).
- A content that was not used to make the table, and the content that the bitstream loads, confirmed all the positions (BRAM.3, three runs).
- The first run of BRAM.1 stopped: an output of a memory changed while the prober read the frames, and all the cells were correct. The owner decided that such a change is a result. BRAM.1 was done again with a fourth state, in which the clock of the memories is stopped. An output changes in that state also, and the frames are the same.

### BRAM.4: the memories in use during the reads

- The design read its memories while the prober read the frames (two runs). The design read approximately 7.2 million words. 173 of them were not the contents.
- No cell was changed.

### Bit 5 of the status

- The relation that S5 calculated in block type 0 is also correct in block type 1.
- It was correct at all 12,728 reads of BRAM.1 to BRAM.4. The bit showed after 11,868 of them and after no other.
- The 860 reads that did not raise the bit were reads of frames that contain only zeros.
- Each frame in a column with memories raises the bit, whatever the memories contain. Ten places of bit 17 cause this. It is not known what they are. *(2026-12-28: a cell of a memory keeps a write only when the one of these ten bits for its pair of memories is sent as 0. Refer to "BRAM.14". What the bit is in the device is not known.)*

### BRAM.6 to BRAM.8: the two halves of a memory

The design `bram_b` has 120 memories of 18 Kb. Each has one port of 18 bits and a second port of 1, 2, 4 or 9 bits. All 24 runs of BRAM.6 to BRAM.10 passed (2026-12-24; section 28 of the plan).

- The 2,211,840 bits that follow the contents are the positions in the table of `bram_a`. No position is missing and no position is added (BRAM.6, three runs).
- Each cell of the 120 memories has one position (`evidence/bram_7_17A6/table.bin`; BRAM.7, twelve runs).
- A content that was not used to make the table, and the content that the bitstream loads, confirmed all the positions (BRAM.8, three runs).
- Each memory of 36 Kb is two memories of 18 Kb: `RAMB36_XxYy` is `RAMB18_XxY(2y)` and `RAMB18_XxY(2y + 1)`. Bit b of the word of 36 bits is bit b // 2 of the half b % 2, at the same address.
- The prediction made before the runs was correct for the pair of halves and for the address. It was incorrect for the division of the bits: it gave bits 0 to 15, 32 and 33 to one half.

### BRAM.9 and BRAM.9s: the outputs

- The prober read only the columns that have no memory cells (one run). The outputs of 20 memories changed. These memories have no cell in the frames that were read. The changes were at the end of the reads.
- The prober read only one column with cells of 20 memories (one run). The outputs of those 20 memories changed, and the outputs of 20 other memories changed also.
- The prober read only block type 0 (one run). No output changed.
- The prediction was that an output changes only when a frame with a cell of its memory is read. This was incorrect. A possible cause is that a read at the end of a column continues into the first frame of the next column. BRAM.9e tested this.
- The design read its memories while the prober read the frames (BRAM.9s, one run). 81 words were not the contents. Each incorrect word was a word of the same memory at a different address, and its cells were in a frame that was read. No cell was changed.

### BRAM.9e: the frame after the last frame of a read

Three runs on 2026-12-25, all passed (section 33 of the plan). The content and the design are those of BRAM.9.

- The prober read the columns that have no memory cells, without the last read (85 reads, 254 frames). No output changed.
- The prober made only that last read (two frames, `0x008000fe` and `0x008000ff`; no memory has a cell in them). The outputs of 20 memories changed. These are the memories that have a cell in `0x00800100`, the first frame of the next column. Each output of the wide port showed the word of address 6 of its memory. The cells of that address are in `0x00800100`.
- The prober read one column with cells of 20 memories, without the last read (42 reads, 126 frames). The outputs of those 20 memories changed. No output of another memory changed. In BRAM.9, with the last read, the outputs of the 20 memories of the next column changed also.
- The statement made before the runs was correct for each of the three: an output changes if its memory has a cell in a frame that is read, or in the frame after the last frame of a read.
- It is not known why a read has an effect one frame further. It is not known why the word of address 6 shows. The second column end was tested only by removing the last read.
- Bit 5 did not show after the read of `0x008000fe` and `0x008000ff`. The frame after the last frame has no effect on bit 5.
- No cell changed.

### BRAM.10: bit 5 with the correct check value

- The host calculated words such that each frame with cells has the check value that its content gives. The design wrote the words. Bit 5 showed after 0 of 258 reads.
- With one more cell set in 64 frames, bit 5 showed after 64 of 258 reads. These are the reads that the relation of S5 gives.
- With all cells zero, bit 5 showed after all 258 reads.
- In BRAM.6 to BRAM.10 the relation was correct at all 8,944 reads of block type 1. The bit showed after 7,718 of them and after no other.

### BRAM.12 and BRAM.13: writes to block type 1

Three runs in the chains and one run alone, on 2026-12-26 (sections 44 to 47 of the plan). The design is `bram_b`. The stream is the one that writes block type 0: the frame at the address and the frame after it.

- BRAM.12, two runs, passed. Five frames were sent back as they were read. The frames, the memories, the registers and the status were the same after the writes. This does not show that a write is taken: a frame that is sent back as read reads the same if the device wrote it or not.
- BRAM.13, run 0, failed, and its chain halted. The first write changed one cell (`0x0080010b`, word 0, bit 0) in the frame that was sent. The transfer ended without an error. The frame read after the write was the frame before the write. The prober stopped with status `0xb42` after one write of six.
- A run alone, with the clock of the memories stopped for the write (`evidence/bram_13_1_17A6`), failed in the same way for a cell of another memory (`0x008001f4`, word 0, bit 29).
- So a frame of block type 1 that is sent back as read, with one cell changed, is not written to the memory. The chain of BRAM.13 is halted. BRAM.14 is not run. *(2026-12-28: the chain of BRAM.13 stays halted. BRAM.14 was run on 2026-12-28 in the write side made again, with one bit more sent as 0 in each write. Refer to "BRAM.14".)*

### An experiment that is not a step of the plan: the bit that reads 1, sent as 0

One run on 2026-12-26 (section 47 of the plan). The run and what was built for it are on the branch `exp/bram-mask`, not in this tree. It did not have the tests and the mutants that a step has: the owner allowed one run, with checks only that the board could not be damaged.

- Where the question came from: a paper about a different device family, which says that each memory has a write enable bit in a frame of its contents (section 47.2 has the reference). Where the evidence comes from: this device only.
- Each frame with cells has ten bits that read 1 for all contents. They are not cells. Each is one of the 32 bits that are between the cells of two memories. The other 31 read 0.
- The run was run 0 of BRAM.13 with one difference: in each write, the one of these bits that is next to the cells of the memory (word 4, bit 17) was sent as 0.
- All six writes were kept: three cells of three memories, each changed and changed back. The design read the changed value through its ports between the two writes. The bit that was sent as 0 read 1 again.
- The first write was to the same cell as the first write of BRAM.13, run 0, and the frame before the write was the same. The two streams of 231 words differ in one bit. With 1 the cell did not keep the write; with 0 it kept it.
- The run read 384 frames in each of three states. The second state differs from the first in one bit, the first cell. The third state is equal to the first.
- Not shown: the other nine of the ten bits; whether one bit is for both memories that are next to it; whether another of the 32 bits has an effect; whether the frame after the written frame is written.

### The write side made again: BRAM.15, and the first run of BRAM.16

The owner agreed the proposal of section 48 on 2026-12-26 (section 49). BRAM.15 is its host side and one change of the image of the prober (sections 51 and 53). The image now has a third form of the write block, in which a write names bits of a frame that are sent other than they read. It also has a barrier before and after each transfer, a gate on the control word of the outer cache, a gate on the bit RBCRC_EN of the register COR1, the gate on the bit SEU_EN in all stages, and a second check of the list of reads at the time of each read. Its mutants were judged on 2026-12-27, 927 of the 6,655 of the list: all are killed. Five of the prober did not compile when first judged; they were written again and are killed (sections 54 and 55). BRAM.15 did not run on the board as a step. Its image is the image of all the later runs: BRAM.16, the two runs that BRAM.18 takes, BRAM.17 and BRAM.14 (`prober.bin` is the same file in each directory).

BRAM.16 is a search. For one cell, it makes 33 writes. Each write changes the cell and sends one of the 32 bits that are between the cells of two memories other than it reads. Its first run was on 2026-12-27 (section 56.1 of the plan; `evidence/bram_16_17A6`).

- The first write was to frame `0x00800274`. It changed one cell (word 0, bit 3) and sent the first of the 32 bits (word 4, bit 16) as 1. That bit reads 0 in all stored frames.
- The transfer ended without an error. The frame read after the write had the cell as before the write, and bit 16 of word 4 as 1.
- **Bit 16 of word 4 of the next frame (`0x00800275`) also read 1. The stream had 0 there.** No other bit of the two frames was different from the stream.
- The write block did not name that bit of the next frame. Thus the prober stopped, as its rules say, with status `0xb42` after one write of 33. The chain of BRAM.16 is halted. It has no product.
- Where the question came from: the search is a step of the plan. Where the evidence comes from: this device only.

### Two experiments that are not steps of the plan: the other memory, and bit 16

Two runs on 2026-12-27 (section 56 of the plan). The owner allowed each run, with checks only that the board could not be damaged, as for the experiment of 2026-12-26. The runs and what was built for them are on the branch `exp/bram-gap`, not in this tree. They did not have the tests and the mutants that a step has. They used the image of BRAM.15 without a change, and no program of the project was changed.

The first run (BRAM.16h) made four writes to one cell of the memory on the other side of the 32 bits (frame `0x00800274`, word 6, bit 31).

- Where the question came from: the experiment of 2026-12-26, which started from a paper about a different device family (section 47.2). Where the evidence comes from: this device only.
- Two writes sent the 32 bits as they were read. The cell did not keep the change.
- Two writes sent bit 17 of word 4 as 0. The cell kept the change, from 0 to 1 and back to 0. The design read the changed value through its ports. Bit 17 read 1 again.
- The next frame did not change. The 128 frames of the column were the same before and after the run.
- Thus a write to a cell of the memory on each side is kept only if bit 17 of word 4 is sent as 0. For this side, that was the prediction before the run.
- Not shown: the other nine such positions of a frame for this side; other columns for this side.

The second run (BRAM.16s) made two writes to frame `0x00800274`. No cell was changed. Each write sent bit 16 of word 4 other than it was read. The write block named the same bit of the next frame. The run read 512 frames in each of three states: four of the six columns of block type 1 that contain cells.

- Where the question came from: the first run of BRAM.16 on this device. Where the evidence comes from: this device only.
- After the first write, bit 16 of word 4 read 1 in the written frame and in the next frame. The stream had 0 in the next frame.
- **In the second state, bit 16 of word 4 read 1 in all 128 frames of the written column. No other bit of the 512 frames was different from the stored frames.**
- After the second write, the bit read 0 in the written frame and in the next frame. The stream had 1 in the next frame. In the third state, all 512 frames were the same as the stored frames.
- The design read all words of all memories correctly through the two ports in the three states.
- These four results were the predictions before the run.
- Thus this bit is one bit for all frames of its column. It keeps the value that a write sends. Bit 17, which is next to it, does not: it reads 1 for all values that were sent.
- Not shown: the function of the bit; whether a cell keeps a write while the bit is 1; the two columns that the run did not read; the other 30 bits that read 0; whether the second frame of a stream is written.

### The search made again as an experiment: one run for each memory

Two runs on 2026-12-27 (sections 57 to 59 of the plan). The owner decided that the search of BRAM.16 is made again as an experiment and agreed to the proposal for it. It was built on the branch `exp/bram-gap`, not in this tree, without a change to a program of the project. It did not have the tests and the mutants that a step has. It used the image of BRAM.15 without a change. Each run was on the owner's word, and the board was switched off and on between the two runs.

A run made 65 writes to frame `0x00800274`. For each of the 32 bits in turn, one write changed one cell and sent the bit other than it was read, and a second write sent the bit back without a change to a cell. The write block named the same bit of the next frame in the two writes. A last write changed the cell with bit 17 of word 4 sent as 0. The run read the 128 frames of the column in three states: before the writes, after 4 writes, and after all writes. The cell was word 0, bit 3 in the first run (BRAM.16r, the low side) and word 6, bit 31 in the second run (the high side).

- Where the question came from: the search of the plan (section 48), which started from a paper about a different device family (section 47.2), and the stopped run of BRAM.16 on this device. Where the evidence comes from: this device only.
- The two runs were complete: status 1, 466 records, no anomaly. The results of the two runs agree line by line.
- **In each run, the cell kept the write for 2 of the 33 writes that changed it: the two writes that sent bit 17 of word 4 as 0. It did not keep the write for any of the other 31 bits.** All 33 writes count: the 32 bits read as stored before each of them.
- Bit 17 read 1 for all values that were sent. Each of the other 31 bits kept the value that was sent, and the same bit of the next frame read the same value. Each bit read as stored after it was sent back.
- In the 130 writes, no bit that the write block did not name read other than it was sent.
- In the second state, the column was the same as the stored frames except for the cell. In the third state, all 128 frames were the same as the stored frames.
- The design read all words of all memories as the frames have them (362 readings in each run, none different), also while each of the 31 bits was 1.
- These results were the predictions before the runs. The predictions did not say what the 30 new bits read after they are sent as 1.
- Thus, for one cell of the memory on each side, the device was asked about all 32 bits, and only bit 17 of word 4 sent as 0 lets the cell keep a write.
- Not shown: the function of any of these bits; whether the 30 new bits are one bit for all frames of the column, as bit 16 is; two bits changed together; whether the design can write a memory while a bit is 1; the other nine such positions of a frame; other columns; whether the second frame of a stream is written.

### The search made again as a step of the plan: BRAM.18

The owner agreed the proposal of section 60 of the plan on 2026-12-27 (section 62). The step was built and completed on the host on 2026-12-28 (sections 63 to 67). No run was made on the board.

- The lists and the judge are those of the experiment, moved into the programs of the project. A test compares the lists that are stored with each run, and the parameters that each result gives back, with the sets of the step: the stored runs are runs of the lists of the step.
- The owner agreed a smaller set of checks than a step usually has (section 60.10 of the plan). The programs that take the runs, make the product and let the next steps start have the usual tests and mutants. The lists and the judge have mutants only for the lines that decide the product. The verdicts of the experiment, a rehearsal and a second program are the check of their other lines.
- The step takes the two stored runs of the experiment from the branch `exp/bram-gap` (commits `e9359a6` and `2e03126`), byte for byte: 16 files and the image. A record gives the length and the SHA-256 of each file and where it came from (`evidence/bram_18_17A6/taken.json`). A test compares each file with its commit.
- The mutants were judged before the runs were taken: 188 of the 6,795 of the list, of which 140 are new and 48 were judged again. All are killed (section 64).
- The judge of the step gives PASS for the two results. Its verdict is the verdict that the experiment's judge wrote at the end of each run, except for names and one line about bit 5 of the status.
- The second program shares nothing with the judge. It read the two results. The test gives it the positions of the cell and of the 32 bits as constants. It agrees with the judge: for each side, the cell kept the write only when bit 17 of word 4 was sent as 0 (2 writes of 33).
- **The product is `evidence/bram_18_17A6/places.json`: for each side, the second of the 32 bits.** The lists of BRAM.17 and BRAM.14 are made from it. In a frame, the bit is bit 17 of word 4, 14, 24, 34, 44, 55, 65, 75, 85 or 95, one for each pair of memories.
- The prediction for the 18 runs of BRAM.17 and BRAM.14 was stored before a run (`evidence/bramp_prediction`): 976 writes to 486 cells of 120 memories, each with that bit sent other than it reads; bit 5 of the status after 6,098 of the 8,266 records. It is the prediction of 2026-12-25 for the same runs with the bit added and with no other difference. A test compares the two files.
- Where the question came from: as for the experiment (above). Where the evidence comes from: this device only.
- Not shown: that the same bit is correct for all memories. The search measured one cell on each side of one pair of memories, in one frame. BRAM.17 and BRAM.14 are the test of this, with 120 memories.

### BRAM.17, run 0: three cells changed by a write and changed back

The owner gave the word for this one run on 2026-12-28 (section 69 of the plan). The board was checked first.

- The lists are those of the first run of BRAM.13, with one addition: each write sends the bit of BRAM.18 for its memory as 0. The three memories are on the low side of their pairs. For each of them, the bit is bit 17 of word 4 of the frame.
- The run was complete: status 1, 429 records, no anomaly, six writes of six. The judge gives PASS.
- **All six writes were kept.** Each stream differs from the frame that was read before it in two bits: the cell and that bit. The frame that was read after the write differs from the stream in that bit only, which reads 1 again. Thus it differs from the frame before the write in the cell only. The next frame did not change.

| write | frame | cell | memory | the cell before and after |
|---|---|---|---|---|
| 0 and 1 | `0x0080010b` | word 0 bit 0 | `RAMB18_X0Y20`, word 88, bit 0 | 0 → 1, then 1 → 0 |
| 2 and 3 | `0x0080025e` | word 0 bit 27 | `RAMB18_X2Y20`, word 758, bit 9 | 1 → 0, then 0 → 1 |
| 4 and 5 | `0x00c001b2` | word 2 bit 2 | `RAMB18_X1Y0`, word 404, parity bit 0 | 0 → 1, then 1 → 0 |

- The run reads 384 frames in each of three states. In the second state they differ from the stored frames in one bit, the first cell. In the third state they do not differ.
- After each write the design read the cell through port A, and through port B where port B shows the cell. Its count of the words that are not as the content was 1, 0, 1, 0, 1, 0.
- **All of this is as the prediction said.** The prediction was stored and public before the run. A test compares the words that the design read, as the result has them, with the prediction.
- Bit 5 of the status: after the 405 records of the prediction, and after no other.
- The six writes are those of the experiment of 2026-12-26 (above), which used an image that was made for it. This run used the image of the project and the product of the search. The data words of all 429 records are the same in the two results: each frame that was read and each stream that was sent. A test compares them.
- With the first run of BRAM.13, the first cell has the two results on one cell: the write is not kept when the bit is sent as it reads (1), and it is kept when the bit is sent as 0.
- Where the question came from: as for the experiment (above). Where the evidence comes from: this device only.
- This run does not show: the high side, except for the one cell of the search; a write with the clock of the memories stopped, and the second frame of a stream (runs 1 and 2, below); the other nine such bits of a frame; that the bit is correct for all memories.

### BRAM.17, runs 1 and 2: the clock stopped, and the second frame of a stream

The owner gave the word for the two runs on 2026-12-28, with run 2 only if run 1 was as the prediction said (section 70 of the plan). With these runs the step is complete: `evidence/bram_17_17A6/cells.json`.

**Run 1.** The lists are those of the second run of BRAM.13, with the bit of BRAM.18 sent as 0. The clock of the memories is stopped during each write and is started again before the design reads.

- The run was complete: status 1, 429 records, no anomaly, six writes of six. The judge gives PASS and counts six writes with the clock stopped.
- **All six writes were kept.** The three memories are on the low side of their pairs, and the bit is bit 17 of word 4 of the frame. For each write, the frame before, the stream and the frame after differ as in run 0.

| write | frame | cell | memory | the cell before and after |
|---|---|---|---|---|
| 0 and 1 | `0x008001f4` | word 0 bit 29 | `RAMB18_X1Y20`, word 931, bit 9 | 0 → 1, then 1 → 0 |
| 2 and 3 | `0x00c00148` | word 0 bit 4 | `RAMB18_X0Y0`, word 577, bit 0 | 1 → 0, then 0 → 1 |
| 4 and 5 | `0x00c0021c` | word 2 bit 7 | `RAMB18_X2Y0`, word 231, parity bit 0 | 0 → 1, then 1 → 0 |

- The 384 frames of each of the three states, the words that the design read after each write, and bit 5 of the status (after 405 records) are as the prediction said.

**Run 2.** One cell: frame `0x008001f2`, word 51, bit 10, which is bit 8 of word 916 of `RAMB18_X1Y30`. The content has 0 there. The memory is on the low side of a pair in the middle of the frame, thus the bit is bit 17 of word 55. This is a different one of the ten such bits of a frame.

| write | the stream starts at | the frame of the cell is | result |
|---|---|---|---|
| 0 and 1 | `0x008001f1` | the second frame of the stream | the frame did not change: all bits read as before |
| 2 and 3 | `0x008001f2` | the first frame of the stream | the cell changed (0 → 1), then changed back |

- In each stream, the cell and bit 17 of word 55 of its frame were sent other than they read. In writes 0 and 1, the first frame of the stream was sent as it read.
- **The second frame of a stream was not written.** This is as the prediction said. The design read the cell as the content has it after writes 0 and 1, read 1 after write 2 and read 0 after write 3, through the two ports. Eleven of the words that the design read are different in the two cases; all eleven are as in the case "not written".
- The run reads 128 frames in each of five states. They differ from the stored frames in one bit only, the cell, in the state after write 2.
- Bit 5 of the status: after the 227 records of the prediction, and after no other.

**Run 2 was made two times.**

- The first time, the device completed the run (status 1, 247 records, no anomaly) and the result was saved to the card. The copy on the card had the checksum that the board gave for the result.
- Then the console lost characters while the host pulled the result. The result is pulled in parts, and each part is compared with the checksum that the board gives for it. Three parts were received complete only at the second, third and fifth attempt. The subsequent part was not received complete in five attempts. The run script stopped, as its rule says, and the chain stopped. Nothing more was sent to the board.
- The owner decided: read the result from the card, then make the run again. The owner switched the board off and on.
- A script read the file from the card. It sent only commands that read, and one command that loads the file into memory. The file has the checksum that the board gave during the run. The judge gives PASS for it. All that is written above for run 2 is true for this result also.
- That run was moved to `evidence/bram_17_17A6/halted_at_run02` and was not changed. The chain made run 2 again, and that run was complete.
- **The two results have the same data words in all 247 records.** They differ only in values that differ between any two runs: the number of polls of a transfer, the counter of the design, and the number of times that an output of a memory moved while frames were read.
- At the time of the first run 2, a different session on the same computer did heavy work in intervals. The load of the computer was 2.9 immediately before that run; it was 0.09 and 0.02 before runs 0 and 1. The load during the pull was not recorded. Before the read from the card and before the second run 2, the computer was idle. In the consoles that were stored before this run, 306 lines of approximately 18 million were damaged; in the last twelve attempts of this run, 56 of approximately 6,100 were. It is not shown that the heavy work caused this: no run was made to show it.

Not shown by the three runs: the high side, except for the one cell of the search; the other eight such bits of a frame; the cause that the second frame of a stream is not written (the question was asked with the first frame sent as it read, and not in a different way); that the bit is correct for all memories. Eight memories of 120 have kept a write with it: seven on the low side and one on the high side.

### BRAM.14: 960 writes on 480 cells of the 120 memories

The owner gave the word on 2026-12-28 for the 15 runs, one after the other (`docs/bram_plan.md`, section 71). Each run was committed as it came and was compared with the prediction before the next run was made. A run that stopped, or that was not as the prediction said, was to stop the series. No run stopped. The runs were made between 11:16Z and 13:42Z. Result: `evidence/bram_14_17A6/write_table.json`.

| | |
|---|---|
| Runs | 15, all PASS; 7,161 records |
| Writes | 960: each run changes 32 cells with one write each, and changes each back with a second write |
| Cells | 480: four cells of one word in each of the 120 memories. 432 are data bits and 48 are parity bits. 240 are 1 in the content (`w19`) and 240 are 0 |
| Memories | 120: in each of the 60 pairs, the memory on the low side and the memory on the high side |
| Frames | 60: 30 at `0x0080…` and 30 at `0x00c0…`. Each frame has the eight cells of one pair of memories |
| The bit that was sent as 0 | Bit 17 of word 4, 14, 24, 34, 44, 55, 65, 75, 85 or 95 of the frame: the one for the pair of the cell. Each of the ten was sent in 96 writes |
| Writes that were kept | 960 of 960 |

- Each stream differs from the frame that was read before it in two bits: the cell, and that bit, sent as 0. The frame that was read after each write has the cell as it was sent, and that bit reads 1 again. The second frame of each stream was sent as it was read and did not change. Each transfer ended without an error.
- **The high side.** 480 of the writes are on 240 cells of the 60 memories on the high side. Before these runs, one cell on that side had kept a write (the cell of the search).
- **The design.** After each write the design read the word of the cell through port A, and the cell through port B if port B shows it (444 of the 480 cells). It also counted the words of all memories that are not as the content. All of this is as the prediction said for all 960 writes. The count is 1 after a write that changes a cell and 0 after the write that changes it back. The last four cells of a run are changed one after the other and stay changed while the frames are read: there the count is 1, 2, 3, 4, and then 3, 2, 1, 0. Thus the design found no other word changed after a write.
- **The frames.** Each run reads its frames three times (137 to 149 frames). The first and the third time they are the same in each bit, and they are the stored frames of the reading part. The second time they differ in four bits: the four cells that stay changed at that time.
- Bit 5 of the status: after the 5,061 records of the prediction, and after no other.
- No part of a result was pulled a second time (1,722 parts). No line of the consoles of the 15 runs was damaged.
- **The comparison with the prediction.** The prediction was stored and public before the first run of BRAM.17. Between the runs a script made the comparison: the verdicts, each write, the words that the design read, bit 5, and the words of the result without the judge. The script is not in the repository. It was made before the first run and was tried on the three runs of BRAM.17. A test now makes the comparison from the files in the repository for each of the 960 writes. In the test, the position of the bit is calculated from the word of the cell only.

| Run | Start to end (UTC) | Frames that were written | Records | Bit 5 after | crc32 |
|---|---|---|---|---|---|
| 0 | 11:16:27 to 11:25:21 | `0x0080010b`, `0x00800130`, `0x00800155`, `0x0080017a` | 482 | 342 | `4db2352d` |
| 1 | 11:26:04 to 11:34:59 | `0x00800120`, `0x00800145`, `0x0080016a`, `0x00800110` | 482 | 342 | `4c791e10` |
| 2 | 11:35:15 to 11:44:12 | `0x00800135`, `0x0080015a`, `0x00800180`, `0x008001a5` | 476 | 336 | `da29c40e` |
| 3 | 11:44:26 to 11:53:32 | `0x008001ca`, `0x008001ef`, `0x00800195`, `0x008001ba` | 476 | 336 | `88a579a6` |
| 4 | 11:53:48 to 12:03:00 | `0x008001df`, `0x00800185`, `0x008001aa`, `0x008001cf` | 479 | 339 | `8a08a9e6` |
| 5 | 12:03:14 to 12:12:27 | `0x00800274`, `0x0080021a`, `0x0080023f`, `0x00800264` | 470 | 330 | `47c16cbc` |
| 6 | 12:12:40 to 12:21:50 | `0x0080020a`, `0x0080022f`, `0x00800254`, `0x00800279` | 470 | 330 | `9dc18368` |
| 7 | 12:22:06 to 12:31:32 | `0x0080021f`, `0x00800244`, `0x00c00169`, `0x00c0010f` | 473 | 333 | `76bc8c2d` |
| 8 | 12:31:47 to 12:41:15 | `0x00c00134`, `0x00c00159`, `0x00c0017e`, `0x00c00124` | 473 | 333 | `eff5f725` |
| 9 | 12:41:31 to 12:51:03 | `0x00c00149`, `0x00c0016e`, `0x00c00114`, `0x00c00139` | 473 | 333 | `91690b70` |
| 10 | 12:51:17 to 13:01:06 | `0x00c001de`, `0x00c00184`, `0x00c001a9`, `0x00c001ce` | 482 | 342 | `9d659123` |
| 11 | 13:01:22 to 13:11:14 | `0x00c001f3`, `0x00c00199`, `0x00c001be`, `0x00c001e3` | 482 | 342 | `d72b96a8` |
| 12 | 13:11:27 to 13:21:22 | `0x00c00189`, `0x00c001ae`, `0x00c00253`, `0x00c00278` | 479 | 339 | `04cbd182` |
| 13 | 13:21:36 to 13:31:39 | `0x00c0021e`, `0x00c00243`, `0x00c00268`, `0x00c0020e` | 482 | 342 | `80f784aa` |
| 14 | 13:31:53 to 13:41:52 | `0x00c00233`, `0x00c00258`, `0x00c0027d`, `0x00c00223` | 482 | 342 | `019b22cb` |

**The write side with the bit sent as 0, BRAM.17 and BRAM.14 together.**

- 976 writes that change a cell or change it back. 974 were kept: all those that were sent at the frame of the cell. The other two had the frame of the cell as the second frame of the stream (run 2 of BRAM.17) and changed nothing, as the prediction said.
- 486 cells: the seven of BRAM.17 and the 480 of BRAM.14, with one cell in both. The two cells of the search are two of the 480.
- Each of the 120 memories has kept a write.
- With the bit sent as it reads, a write that changes a cell was not kept: at two cells in BRAM.13, and in 62 of the 66 such writes of the search at its two cells.

Not shown by the 15 runs: a cell that was not changed, except that the design found it as the content after each write (480 of the 2,211,840 cells were changed); more than one changed bit of a frame in one write, or a frame with new content; that the bit must be 0 for each memory (this was measured at four cells only); a write with the clock of the memories stopped (three cells in BRAM.17); the 31 other bits between two memories; what the bit is, or the cause; a second board, a second design.

### The close of the stage (2026-12-28)

The owner closed the stage on block RAM on 2026-12-28 (`docs/bram_plan.md`, section 72). The three parts that the owner put in order on 2026-12-23 are complete: the two halves and other widths, the grading, and the write side.

- The stage has 83 run records in this tree. 79 have the verdict PASS. The other four have the verdict FAIL: the first run of BRAM.1 (an output changed during the reads), the first run of BRAM.13 and the run alone (a cell did not keep its write), and the first run of BRAM.16 (a bit of the next frame changed). One of the 79 is the first run 2 of BRAM.17, which stopped while the host pulled its result; the result was read from the card. Two of the 79 are the runs that BRAM.18 took from the branch `exp/bram-gap`.
- The whole set of tests passed in one process on the tree with the 15 runs of BRAM.14: 3,208 tests (section 72 of the plan).
- The chains of BRAM.13 and BRAM.16 stay halted, as they were built. BRAM.17 and BRAM.14 used the product of BRAM.18.
- The experiments that are not steps of the plan stay on their branches, `exp/bram-mask` and `exp/bram-gap`. The branches are not merged. BRAM.18 took two runs of the second branch into this tree.

Not shown by the stage:

- A second board, and a second design for the writes. All the writes to block RAM were made with `bram_b`, on one device.
- What the bit that a write needs is in the device, and the function of the other 31 bits between the cells of two memories. The project measured only what the device did with 0 and with 1 at these bits.
- That the bit must be 0 for each memory. A write with the bit as it reads was made at four cells only.
- A write that changes more than one cell of a frame, or a frame with new contents. 486 of the 2,211,840 cells were changed by a write, one cell in each write.
- The settings of a memory (the width of a port, the mode of a write, the registers of the outputs). They are not cells, and the project did not look for them.
- A memory that the design writes at the same time as the prober reads or writes its frames.
- Why a read changes the outputs of a memory, and why its effect goes one frame further.

## Results of B2 (a second board; closed on 2026-12-29)

B2 is step 4 of `docs/roadmap.md`. The plan and the record of each part are in `docs/second_board_plan.md`. The comparison of all the runs is in `evidence/b2_compare_F8B3_2026-12-29/`.

The second board is an EBAZ4203 with the label `F8B3`. It is the same type of board as `17A6`, and it was started from the same card. The designs read the number of the die. On `F8B3` it is `0x07c45c16325885c`. On `17A6` it is `0x160b5c163258854`.

**The label of these results is "half-open".** For the second die, the tables of `17A6` are the database. The questions came from the tables and the sets of `17A6`. The evidence is from the second die only. No result of the second die was compared with prjxray-db.

### What was done

- The owner agreed the plan on 2026-12-28, before the first run. Section 3 of the plan tells what "it holds" means. A run of the second die holds when it has, with the run of `17A6`: the same question, the same verdict of the same judge, the same records, the same frames, the same status, the same registers, and the same words from the design.
- The plan named the words that can be different, before the runs. From the design: the number of the die, a counter that does not stop, and the record of the outputs of block RAM that moved during the reads. The number of polls of a transfer and two words of U-Boot in the header are not compared.
- One program was added: `host/b2_compare.py`, which makes the comparison. Its 131 mutants were killed before the first run. No other program was changed. The image of the prober is the image of the write side of block RAM.
- 50 runs were made on 2026-12-28, between 19:57Z and 23:44Z, in three parts. Each run is a set that `17A6` ran. The lists that the board gets are the same, byte for byte, and the judge of the set uses the data that `17A6` stored.
- Each run was committed as it came. It was compared with the run of `17A6` before the next run was made. A difference was to stop the series. No run stopped, and no run was made again.

### The result

**All 50 runs hold in all seven points.** 49 runs have the verdict PASS. The other run is the control. It has the verdict FAIL, as it has on `17A6`.

| | |
|---|---|
| Runs | 50: 45 that only read, four that write, and the control |
| Records | 10,090 |
| Frames | 28,975 frames were read. Each has the same contents as the frame that `17A6` read in the same record of the same run |
| Registers | CTL0 in 49 runs, and IDCODE, STAT, COR0 and COR1 in the five runs of the write side: the same values as on `17A6` |
| Bit 5 of the status | In 23 runs, after the same records as on `17A6`. No other bit |
| Number of the die | 11 runs give it. Each gives `0x07c45c16325885c` |
| Different, as the plan named | 8,886 counts of polls, 13 words of U-Boot, 61 values of a counter, 11 numbers of the die, and 784 entries about outputs of block RAM that moved |
| Different, not named | Nothing |
| Transport | 2,699 parts of results were pulled. No part was pulled a second time. No dump line of the 50 consoles was damaged |

### The tables of `17A6` on the second die

| Table of `17A6` | Runs on the second die | Result |
|---|---|---|
| The known frames of the carrier (S1a) | 1 | The 704 frames are the known frames |
| LUT RAM, one site (S2.3) | 5 | The chain wrote the same map: 256 cells |
| Shift registers (S2.4, part 2) | 4 | The chain wrote the same map: 128 outputs at 256 places |
| LUT RAM, 110 sites (S2.5, part 2) | 1 | The code run: the 28,160 places read the same in its 18 states |
| Flip-flops, 222 sites (S3.4, part 2) | 2 | The chain wrote the same map of 1,776 flip-flops and the same rule |
| LUTs of SLICEL sites (S5.2) | 8 | All 32,768 cells of the member `w16` read as the table says (S5.3) |
| Block RAM, 60 memories of 36 Kb (BRAM.2) | 3 | All of block type 1 with the content `w19`: the same frames |
| Block RAM, 120 memories of 18 Kb (BRAM.7) | 3 | All of block type 1 with the content `w19`: the same frames |
| The map of the check bits (S5, BRAM.10) | 2, and the runs that write | Bit 5 of the status shows after the same records |

- **The frames after a capture.** In S3.4, a capture puts the state of all the flip-flops of the design into the configuration memory. The plan compared only the 1,776 places of the table there, and it was to count the other bits. The two runs read 2,773 frames. No bit is different, at a place of the table or at another place.
- **A run that is not a chain.** For block RAM, the runs are not made by their chains, because a chain of block RAM halts at a run of a different die. Thus no program compared the frames of the second die with the table. The frames are the same as the frames of `17A6`, and the chains of `17A6` compared those frames with the table.

### The search made again (S5.1)

One part was not a confirmation. The chain of S5.1 found the cells of the LUTs again, from the frames of the second die. It read all block type 0 with each LUT as zero and with each LUT as one: 16 runs.

- The chain uses the census of `17A6`, one value of CTL0, and the number of cells of the design. It uses no table.
- It found 32,768 candidates in 184 frames. None is inverted. The design has 32,768 cells.
- The file `candidates.json` is the same as the file of `17A6`, entry for entry. Only the lines that name the 16 results are different.
- The words "from nothing" tell what the programs use. They do not tell what the author knows: the author has seen the lines of the database for each type of bit that the project located.

### Writes on the second die

Each write stream is one that `17A6` got, byte for byte.

| Run | Writes | Result |
|---|---|---|
| BRAM.17, run 0 | 6, at three cells of three memories | All were kept |
| BRAM.14, run 5 | 64, at 32 cells of eight memories | All were kept |
| S5.5, run 0 | 32, at 16 cells of LUT RAM at four sites | All were kept, and the design read each change |
| S5.4, run 8 | 32, at 16 cells of LUTs at four sites | All were kept, and the design read each change |
| BRAM.13, run 0 (the control) | 1 of 6 | The cell did not keep the write. The prober stopped with status `0xb42` |

- **The bit that a write to block RAM needs.** With that bit sent as 0, all 70 writes were kept: 35 cells of ten memories, on the low side and on the high side of a pair. The bit was at four of its ten positions in a frame. After each write, the bit reads 1 again.
- **The control.** The first of the 35 cells was written with that bit as it reads. The transfer ended without an error. The frame that was read after the write is the frame that was read before it. The prober stopped after one write of six: 139 records and one anomaly, as on `17A6`. The judge gives the same three problems, word for word.
- **Thus the second die tells the same about this bit as `17A6`.** The database has no line for this bit. Before B2, `17A6` was the only device that showed it.
- **A cell that was located by a read is the cell for a write.** This was shown at 32 cells of LUT RAM and of LUTs, at eight sites. Each cell was changed and changed back.
- In each run that writes, each frame that the prober read is the frame that `17A6` stored, but for the cells that were changed at that time.
- After the control, the rule is that the owner switches the board off and on (`docs/bram_plan.md`, section 45).

### Which die a run is of

The console cannot tell which board is connected. Three designs read the number of the die, and two of them are used in B2.

- 11 of the 50 runs give the number: the eight runs that read block RAM and the three runs that write to block RAM. Each gives `0x07c45c16325885c`.
- The other 39 runs do not give it. Each part on the board started and ended with a run that gives the number. The plan also asks for the word of the owner that the board was not exchanged between those runs (section 7 of the plan). The owner gave this word on 2026-12-29 (section 18 of the plan).
- The device code that the boot loader reads is the same on the two boards (`13722093`). It does not tell the boards apart.

### Not shown by B2

- A different type of device, a different type of board, a different boot loader or a different image. B2 used one more die of the same part, on the same type of board, with the same card.
- The cause of a difference between two dies. For 13 of the 15 rows of the plan, the image of the prober was also different from the image that `17A6` had. Nothing was different in the results, and thus the question did not occur.
- The limits of the census. All the addresses of block types 0 and 1 were read. No address outside the census was read, and block type 2 was not read.
- The tables with more runs than these. The table of S5.2 was compared with one member, as on `17A6`, and it was not made again. The LUT RAM of the 110 sites was read in the 18 states of the code run, not with each cell set alone. The flip-flops were read in the 71 states of part 2. Block RAM was read with one content in each of the two designs.
- A write to the shift registers (S4.4c to S4.4e), and the connections between LUTs (S5.6).
- Of the bit that a write to block RAM needs: the other 31 bits between the cells of two memories, a write without that bit on the high side, six of the ten positions of the bit, and 110 of the 120 memories.
- That each run is of the second die, by measurement. 11 of the 50 runs give the number of the die.

### The close of the step (2026-12-29)

The owner closed B2 on 2026-12-29 (`docs/second_board_plan.md`, section 18).

- The step has 50 run records in this tree. 49 have the verdict PASS. The other is the control, which has the verdict FAIL, as the plan said before the runs.
- The whole set of tests passed in one process on the tree with the 50 runs and their comparison: 3,371 tests (section 17 of the plan).
- No table of `17A6` was changed, and no program but the one that was added.
- After the control, the owner switched the board off.
- After this step, only S6 remained.

## Results of S6 (closed on 2026-12-29)

S6 is the last stage. It used no board. The plan and the record are in `docs/s6_plan.md`. The report of the project is `docs/report.md`.

### The count (S6.0, 2026-12-29)

The program `host/located_s6.py` counts the bits that the project located. The method was written before the program was made (section 6 of the plan). The program reads the stored files. It does not read the database. The output is in `evidence/s6_count_2026-12-29/`. A test compares the output with the program.

The count is over all the bits of the frames of block types 0 and 1.

| | All | Block type 0 | Block type 1 |
|---|---|---|---|
| All bits | 16,625,408 | 12,488,448 | 4,136,960 |
| Located by measurement | 2,274,800 (13.68 %) | 62,960 (0.504 %) | 2,211,840 (53.47 %) |
| Position from a rule, not measured | 825,040 (4.96 %) | 825,040 (6.61 %) | 0 |
| Check bits | 66,872 (0.40 %) | 50,232 | 16,640 |
| Behaviour seen, function not known | 7,897 (0.05 %) | 186 | 7,711 |
| All other bits | 13,450,799 (80.91 %) | 11,550,030 (92.49 %) | 1,900,769 (45.95 %) |

- **Located by measurement**: 28,160 cells of LUT RAM, 256 places of shift registers, 1,776 flip-flops, 32,768 cells of LUTs at SLICEL sites and 2,211,840 cells of block RAM. The table of the second design for block RAM (`bram_b`) has the same places as the table of the first design.
- **Position from a rule**: 253,184 cells of LUT RAM, 15,824 flip-flops and 556,032 cells of LUTs at SLICEL sites. The stored gradings compared all these positions with prjxray-db: no difference.
- **Behaviour seen, function not known**: 7,680 places are of the same type as the bit that a write to block RAM needs. They are not cells, and they read 1 in all the readings. For 66 of them, a write showed the effect: the place was sent as 0, and a cell kept the write. 31 places are the other bits between two memories. No cell kept a write with one of them. 186 places are in block type 0: they changed after a capture and did not follow a flip-flop of the design.
- **A prediction that was not correct.** The plan gave 825,296 for the number of positions that come from a rule and were not measured. That number came from the count of 2026-12-21, which counted sites and not places. S2.4 had measured the shift registers at one more site in a column of the rule (`SLICE_X34Y70`). The 256 places of that site were in the two parts of that count. The other predictions of the plan were correct.

The next table is not a closed-book result. The number of sites comes from the database, through the stored gradings.

| | In the device | Located by measurement | From a rule, and the same as the database | No position |
|---|---|---|---|---|
| Cells of LUTs at SLICEM sites | 384,000 | 28,416 | 253,184 | 102,400 (400 sites) |
| Cells of LUTs at SLICEL sites | 742,400 | 32,768 | 556,032 | 153,600 (600 sites) |
| Flip-flops | 35,200 | 1,776 | 15,824 | 17,600 (2,200 sites) |
| Cells of block RAM | 2,211,840 | 2,211,840 | 0 | 0 |

A site has no position when no rule names its column of sites. No step measured a site in these columns.

### The check bits and a published formula (S6.1, 2026-12-29)

S5 calculated a map of the check bits from the frames that the device gave. For each position of a frame, the map gives a word of thirteen bits. Published programs have a formula for the error-correcting code of a frame of this device family. S6.1 compared the map with the formula in the tools of Project X-Ray (`lib/xilinx/xc7series/ecc.cc`). The owner permitted this source. It is not the database, and this comparison is not a grading.

- The method and the prediction were written before the source was opened (sections 4 and 16 of the plan). The prediction was "no difference".
- The map gives a word for 3,208 positions. The formula gives the same word at all the 3,208 positions. The prediction was correct.
- When the words, the bits or the check bits are counted from the other end, the words are the same at 52 positions or fewer.
- The map has no word for eleven positions of word 50, because no frame of the project has one of these bits set. The words of the formula for these positions are in the output. The device did not show them.
- The program is `host/check_word_formula.py`. The output is in `evidence/check_word_formula_2026-12-29/`.
- The comparison does not show how the device calculates the check, or that the device corrects a bit.

### The index of the description (S6.2, 2026-12-29)

The structure description is in 24 files, in the directories of the steps that made them. `description/index.json` names each file. It gives the hash, the number of entries, the label, and the step. It also gives the confirming steps, the writes, the grading and the runs of the second die that the file was compared with, and what each comparison said. `description/README.md` tells how to read the files. A test compares the index with the files. No file of the description was changed.

### The report (S6.3, 2026-12-29)

`docs/report.md` is the report of the project, in eleven parts. It has no new result. Each number in it was compared with the file or the section that it comes from. Section 19 of the plan has the table of these sources.

- The list of differences is in part 4 of the report. One item differs: a part of the rule for flip-flops, at 700 sites that were not measured.
- What was not done is in part 8: the scope of the proposal, its nine open questions, and the items that the stages left.

### The close of S6 and of the project (2026-12-29)

The owner closed S6 on 2026-12-29, and the project with it (`docs/s6_plan.md`, section 21).

- The whole set of tests passed in one process: 3,450 tests in 2,606 seconds, two skipped (section 20 of the plan).
- The report was compared with the records again, sentence by sentence. After the test, the incorrect sentences were corrected. No stored result, no table and no program changed.
- The tag `v1.0.0` is on the commit of the close.
- No work remains in this project. Part 8 of the report tells what was not done. Part 11 tells what can come after the project.
