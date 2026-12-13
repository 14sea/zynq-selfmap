# zynq-selfmap

A Zynq-7010 finds the structure of its own PL configuration memory.
It does not use a bit database to do this.

## What the project does

1. A program on the PS reads the PL configuration memory through PCAP. This program is the *prober*.
2. A small design in the PL contains data that we know. The prober can change this data.
3. The prober reads the frames before the change and after the change.
4. The host computer compares the frames. The bits that change show where the data is.
5. The project writes the result as a description of the structure. Each entry of the description refers to the runs that show it.
6. At the end of a stage, the project compares the description with the Project X-Ray database (prjxray-db). This comparison is the *grading*.

## The closed-book rule

These rules apply before the grading of a stage:

- No host program reads a bit database.
- No host program reads the contents of a bitstream.
- No host program uses a Vivado report to find the position of a bit.

A document can contain general knowledge of the 7 series. Such text has a label.
No program and no judge uses it.

Where a prediction is possible, the project makes the prediction before the measurement.
The commit of the prediction is earlier than the run on the board.

## Status on 2026-12-13

| Stage | Subject | Status |
|---|---|---|
| S0 | Host programs and tests | Complete |
| S1a | Frames that an earlier project measured | Complete. The prober read the same contents. |
| S1b | Census of the frame addresses | Complete. Grading: no difference. |
| S2 | Position of the bits of LUT RAM and of shift registers | Complete. All six steps, S2.0 to S2.5, are complete on the board. Grading: no difference. The owner closed S2 on 2026-11-26, after the review in `docs/s2_review.md`. |
| S3 | State of flip-flops (not mandatory) | Complete. All five steps, S3.0 to S3.4, are complete on the board. Grading: no measured place differs; the rule is incorrect at 700 sites that were not measured. The owner closed S3 on 2026-12-04. The record of each step is in `docs/s3_plan.md`. |
| S4 | First write to the configuration memory | In work. The owner agreed the plan on 2026-12-05 (`docs/s4_plan.md`). The programs for the first two steps (S4.0, S4.1) are written and tested on the host (section 16 of the plan). A review found faults in them, and they are corrected (section 17). S4.0 ran on the board on 2026-12-05 and passed: the new image, sending no frame, reads what the image before it read, and COR1 is zero — the device does not read itself back in the background (section 19; `evidence/s4_0_17A6/`). S4.1 ran the same day, two runs, both pass: the first frame this project sent to the device — a frame of the LUT RAM sent back as it was read — is taken, and nothing read afterwards is changed (section 20; `evidence/s4_1a_17A6/`, `evidence/s4_1b_17A6/`). The second run did not test what it was made for (the frame it sent back was still the frame as loaded), and no run of S4.1 can show that a frame is written at all. A third run, which sets every cell of the RAM first so that the frame sent back is not the frame loaded, ran on 2026-12-06 and passes: the frame differed from the loaded one in its 64 cells of the RAM, the device took it, and nothing read afterwards is changed (sections 22 and 23; `evidence/s4_1c_17A6/`). On the way a fault of the mutant tool was found and corrected: a mutant could be given the failing tests of the mutant judged before it (section 21). The next step, S4.2 — one located bit changed by a write, and changed back — is agreed (sections 24 and 25), and its host side is built and tested (section 26): two runs, one that turns over a cell holding zero and one that turns over a cell holding one, with the image unchanged. A review of it found four faults, none of which could pass a run that should fail; they are corrected (section 27). The mutant tool then judged the 112 mutants it had not judged: 111 were killed and one survived, which no run can tell from the program; a test was written for it, and the tool then killed it (section 28). The first run of S4.2 ran on the board on 2026-12-06 and passes: one located bit of the LUT RAM, written from 0 to 1, made the design read 1 at that cell's address and changed nothing else read, and writing it back undid it — the first bit this project has changed by a write, and the first run that shows a frame it sent was written (section 29; `evidence/s4_2a_17A6/`). Bit 5 of the status showed after every read of the frame while its bit was changed, where it had not shown before. The second run, made the same day on the owner's word, passes too: with every cell set by user logic, another located bit written from 1 to 0 cleared that cell as the design reads it and changed nothing else, and writing it back undid it; bit 5 showed where the first run had led to expect and nowhere else (section 30; `evidence/s4_2b_17A6/`). S4.2 is done: for two cells, the bit located by reading is the cell. The next step, S4.3 — every one of the 256 cells written and written back, 32 cells a run — is agreed (sections 31 and 32). Its host side is built and tested, with the image unchanged, and a rehearsal on the twin with the board's own lists passes for all sixteen runs; a review of it found six faults, which are corrected (section 33). The sentence of sections 24 and 31 that a run ends where bit 5 of the status does not clear was wrong and is corrected there: such a run goes through, and the chain of runs halts after it. The mutant tool then judged the 423 mutants it had not judged or whose file the step changed: all were killed (section 34; a second run of the same 423, on a second machine, gave the same 423 verdicts). **Part 1 is complete** (2026-12-07; sections 35 to 37, `evidence/s4_3_part1_17A6/`): eight runs, all PASS. Each of the 256 bits S2.3 located, written from 0 to 1 through the configuration port, was read as 1 by the design at that cell's address and nowhere else, and writing it back undid it — 512 writes, each whole; bit 5 showed where the rule says and nowhere else. The two runs that write the last frame of the column, whose stream carries a frame of the next column as read, were as the others, and nothing they read changed. The runs cannot show whether the second frame of a write is written. **Part 2 is complete too** (2026-12-07; sections 38 to 40, `evidence/s4_3_part2_17A6/`): the same eight runs with the RAM first set to ones by user logic, all PASS. Each of the 256 bits, written from 1 to 0, was read as 0 by the design at that cell's address and nowhere else, and writing it back undid it — 512 writes more, each whole; bit 5 after the same records as in part 1. No cell follows in one part and not in the other, and the two cells S4.2 wrote are as it had them. So for every cell of the slice the bit S2.3 located by reading is the cell, set and cleared through the configuration port from both states. What comes next was agreed on 2026-12-07: first what raises bit 5 of the status, then the wider step S4.4. A first pass over the 114 stored runs that record the status after every read, by a script and with no board (section 43, `evidence/bit5_stored_runs_2026-12-07/`): the flag is a function of what was read, with no exception; every content that did not raise it has an even number of ones, and two such contents of a frame are never fewer than four bits apart; it does not follow who wrote the bits. A second pass (section 45, `evidence/bit5_candidate_d_2026-12-07/`) held one candidate against the same contents — one check, the same for every frame, that adds up: nothing stored contradicts it, the stored runs ask it of little, and it predicts sets of four cells of the LUT RAM that should leave a frame quiet. A run on the board asked it (sections 46 to 48, `evidence/s4_b5_17A6/`, 2026-12-08; a run that only reads, the cells set by the design): forty states, 80 reads, bit 5 after the 26 predicted and no other — the sets of four are quiet in each of the four frames, together, and taken from all ones; one, two or three cells of a set, or a set with one cell exchanged, raise it. What the device computes is not established, and the frames of the shift registers are not explained. S4.4 was proposed and agreed on 2026-12-09 (sections 49 and 50), in six parts. The programs for its first round are written and tested on the host (section 51): a pass that reads all of block type 0 before, with two cells turned over by writes, and after, every frame held to what S2.2 stored; and four bits of one frame changed by writes. The mutant tool judged the 458 mutants of the round on 2026-12-09: all killed (section 52). Run 0 of the pass ran on the board on 2026-12-10 and its chain halted at it: the frames, the writes and bit 5 were as said, but the judge failed the run because the design's counter went on further between two readings than the judge allowed — a bound taken from runs that read 72 frames, where the pass reads 488 (section 54). That was a fault of the judge, not of the board. The bound of the pass is changed and the halted run is set aside as stored (section 55), and the mutant tool judged the 115 mutants of the changed judge: all killed (section 56). The pass then ran on the board on 2026-12-10 and is complete (section 57, `evidence/s4_4a_17A6/`): eight runs, every one of the 3,864 addresses of block type 0 read in three states — before, with two cells of the LUT RAM turned over by writes, and after — and each of the 11,592 frames the frame S2.2 stored, but for the two bits written; 32 writes, each whole; bit 5 after exactly the records said. The counter's step stayed under the changed bound in every run. The four bits of one frame (S4.4b) ran the same day (section 58, `evidence/s4_4b_17A6/`): four cells of one frame of the RAM turned over by writes one after the other and back, each write taken with the others standing and each cell read by the design; bit 5 raised with one, two or three of the four standing and quiet with all four, as said beforehand. The first round of S4.4 is done on the board. The programs for the second round are written and tested on the host (section 59): one place of the shift registers' outputs turned over by a write, at four kinds of place taken from the map S2.4 stored — in four runs turned back by a second write (S4.4c), in four more followed by one shift and then 32 (S4.4d). What such a write does is what these runs ask; the judge holds the base and sets down the rest. The runs of each part are made by a chain in the order the owner names; a run that stops where the device did not read back what was sent is kept as a finding, and the chain goes on past it only on the owner's word (section 60). The mutant tool judged the round's mutants and every other mutant of the run script: all killed (sections 59 and 60). S4.4c ran on the board on 2026-12-11 (section 61, `evidence/s4_4c_17A6/`): four runs, in the order the owner named. The two places that read as they are — one of a cell with two places, one of a cell with a single place — took the write and kept it: the design read that output turned and no other, and a second write turned it back with every frame as before; in the cell with two places the other, inverted place turned with it. The two inverted places did not keep a write of their own: the stream was sent, the transfer ended clean, and the frame read back as it was before. Those two runs stopped there, as the prober is built to, and are kept as findings; the board was switched off and on by hand after the first of them. Bit 5 showed after exactly the records said beforehand in all four runs. S4.4d ran the same day for the two places that took the write (section 62, `evidence/s4_4d_17A6/`): after one shift the design read the next output of the register turned, and the frames differed at that output's places and no longer at the place written — from the last output of a register nothing the run reads changed — and after 32 more shifts everything was as with the registers all zero. No run of S4.4d was made for the two inverted places. S4.4e — every place of the shift registers, from the write side — was proposed and decided on 2026-12-12 (sections 63 and 64): two rounds, the first with the image as it is, for the 116 places that read their output as it is and have no other place of their cell in the two frames a write reads back; the second with the image changed in one thing, for the other 140. The host side of round 1 is built (section 65): four runs a part, with the registers all zero and all one, each place turned over by a write and back by a second with the design read between. The mutant tool judged it on 2026-12-13: 575 mutants, 575 killed (section 66). Round 1 ran on the board the same day, both parts, four runs each (section 67; `evidence/s4_4e_round1_part1_17A6/`, `evidence/s4_4e_round1_part2_17A6/`): every one of the 116 places took the write and kept it, from zero to one and back and from one to zero and back — while a place was turned over the design read that place's own output turned and no other of the 128, and after the second write every output read as before. With a run's last place turned over the frames differed at that place and, where its cell has an inverted place, at that one too — the other place of a cell turns with the place written (seen for two cells here, one in S4.4c). Bit 5 showed after exactly the records said beforehand in all eight runs. No run stopped. The other 140 places — the 128 inverted ones and 12 with another place of their cell in the frame after the one written — are round 2, which changes the image. On 2026-12-13 the owner agreed section 68 — before round 2, one run that asks whether the second of the two frames of a write's stream is written at all, which nothing so far had asked — and the host side of round 2 is built (section 69): the image's second change (a second form of the write block, in which a write names the bits that are let be at the reading after it, and may turn over a bit of the second frame of its stream; a block of the first form is taken as before), that run, six runs for the 140 places, the first run of S4.4c made again with the new image, the chain of round 2 and the description of the two rounds. The owner had it reviewed the same day; the review's seven points stand and are in (section 70). Nothing of round 2 has run on a board, and the mutant tool has not judged it. |
| S5 | LUTs of SLICEL sites | Not started |
| S6 | Grading and report | Not started |

Until S4.1 (2026-12-05), no program of this project wrote to the configuration memory; S4.1 to round 1 of S4.4e sent 1,547 write streams (3, 4 and 1,024 in S4.1 to S4.3; 36 in S4.4a — 32 in the eight runs of the pass and 4 in a first run that was set aside — 8 in S4.4b, 6 in S4.4c, of which the 2 to inverted places of the shift registers left the frame as it was, 2 in S4.4d, and 464 in round 1 of S4.4e), each to a frame in which S2 found cells; a stream of S4.3, S4.4a or S4.4e for the last frame of its column carries the first frame of the next column too, unchanged. In S3, a capture in the design (`CAPTUREE2`) caused the device to write the state of the flip-flops into configuration memory cells. The prober sent no frame and no write command for this (`docs/s3_plan.md`, section 3).

### Results of S1b

- Block type 0 has 3,864 frame addresses. Block type 1 has 1,280 frame addresses.
- The 5,144 addresses are the same as in prjxray-db.
- Block type 2 has 112 frame addresses. All their frames contain zero. The database has no data for them.
- The census is in `census/`.

### Results of S2

These results are closed-book, with one exception. In step S2.5, the site of each table comes from the initial words that the design put in the memories, and the predictions of S2.4 and S2.5 use the frames with those words. The proposal (section 3) calls this half-open. The grading came after the results (see "Grading of S2").

- Control register 0 reads `0x00000501`. Bit 8 is set. Thus the readback shows the contents of LUT RAM.
- LUT RAM, one site, four memories of 64 bits:
  - 256 bits of block type 0 follow the 256 cells.
  - The bits are in the frames `0x00401220` to `0x00401223`, in words 61 and 62.
  - Each cell has one bit. A different run for each cell agrees with the table.
- Shift registers, one site, four registers of 32 outputs:
  - 256 bits follow the 128 outputs. Each output has two bits.
  - One bit shows the value of the output. The other bit shows the opposite value.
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

### Results of S3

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
- The prediction of step S3.4 is in `evidence/s3_4_prediction_2026-12-02/`. It came before the runs. Each flip-flop was in the predicted position.
- The rule of step S3.4 is `evidence/s3_4_part2_17A6/rule.json`. Its five parts are correct for all the 222 sites: the bits of the site, the sense, the half of the device, the column and the word for each row.
- The search also found 140 bits that change but follow no flip-flop, and 6 bits that change between two captures of the same state. 100 of the 140 are in the frames `0x00001b9c`, `0x00001b9d`, `0x00401b9c` and `0x00401b9d`. They are the same bits that S3.2 found. What these bits are is not known.

### Grading of S2

The grading was on 2026-11-26. Before the grading, a document gave the comparisons (`docs/s2_plan.md`, section 57). The result is in `evidence/s2_grade_2026-11-26/`.

- There is no difference.
- LUT RAM: the 28,160 bits of step S2.5 and the 256 bits of step S2.3 are in the same positions as in prjxray-db.
- Shift registers: the 256 bits are bits of the contents of the correct LUTs. The database does not give the sequence of the stages. Thus there is no grading for the sequence.
- The rule: the four correct parts are correct for all the 1,500 sites of this type in the database. The 11 measured columns are correct.
- For the 990 sites that are not measured but are in measured columns, the rule gives the same positions as the database: 253,440 bits.
- The sites of this type are in 15 columns. 4 columns (X0, X4, X6, X8) are not measured.
- The grading does not show that a write to these bits changes a LUT. That is the subject of S4.

### Grading of S3

The grading was on 2026-12-04. Before the grading, a document gave the comparisons (`docs/s3_plan.md`, section 53). The result is in `evidence/s3_grade_2026-12-04/`.

- All the measured places agree with prjxray-db: the 1,776 flip-flops of step S3.4 and the 8 flip-flops of step S3.3.
- As loaded, each of the 1,784 places reads the opposite of the initial value. The database gives the same sense.
- The rule: the half, the word and the frame are correct for all the 4,400 SLICEM and SLICEL sites in the database. The 22 measured columns are correct. At the 110 sites that S2.5 also measured, the flip-flops are one frame before the LUT RAM, as the rule says.
- For the 1,978 sites that are not measured but are in measured columns, the rule gives the same positions as the database: 15,824 flip-flops.
- One difference. The rule gives one set of eight bits for each type of site. But in the database the bits depend on the position of the site in its tile: the first site or the second site. Each measured SLICEM site was the first site of its tile, and each measured SLICEL site was the second. Thus the measurement could not show the difference. At the 700 SLICEL sites that are the first site of a tile with two SLICEL sites, the rule is incorrect by one bit at each position. These sites were not measured.
- The grading does not show that a write to these bits changes a flip-flop. *(2026-12-05: S4 does not write these bits. UG470 says that GRESTORE gives the flip-flops their initial state, and this project does not send GRESTORE. See `docs/s4_plan.md`, section 9.)*

## Equipment

- An EBAZ4203 board with an XC7Z010 device. In this project, the name of the board is `17A6`.
- A TF card with U-Boot.
- A USB adapter for the serial console.

The runs use only the serial console. JTAG is not necessary.

## Contents of the repository

| Directory | Contents |
|---|---|
| `prober/` | The prober in C: the program for the board, and a twin for the host computer |
| `probes/` | A small program that showed that a program can return to U-Boot |
| `pl/` | The four PL designs, `s2a`, `s2b`, `s3a` and `s3b`, with their test benches and build records |
| `host/` | The host programs: run scripts, judges, chains, tables, census and grading |
| `tests/` | The tests and the list of mutants |
| `evidence/` | The records of each step on the board |
| `census/` | The census of frame addresses |
| `data/` | Frames that an earlier project measured on this board |
| `schemas/` | The JSON schemas of the descriptions |
| `imported/` | Files from other repositories of the author, with a record of their source |
| `docs/` | The plans and the reviews |
| `proposal.md` | The proposal for the full project |

## How to do the tests

The tests do not use a board. This command does all the tests:

    SELFMAP_NO_BOARD=1 python3 -B -m unittest discover -s tests

`SELFMAP_NO_BOARD=1` makes sure that no test opens the serial console.
There are 2,249 tests. They take approximately 40 minutes.

These tools are necessary:

- Python 3.12 with the packages `jsonschema` and `pyserial`
- `make` and a C compiler
- Icarus Verilog 12
- xPack `arm-none-eabi-gcc` 14.2.1-1.1
- `git`

The Makefiles look for the ARM compiler beside this repository, in `../zynq_psoracle/toolchain/`: the project in which that compiler was pinned keeps it there.
Set `XGCC` to use a compiler in a different location.
One test compares the image of the prober with a recorded hash. A different version of the compiler can make a different image. Then this test fails.

Vivado 2025.2 is necessary only to build the PL designs again. The bitstreams are in the repository.

## How to read the evidence

Each directory in `evidence/` contains the records of one step.
Most steps are a sequence of runs. Each run has its own directory with these files:

| File | Contents |
|---|---|
| `run.json` | The record of the run script |
| `result.bin` | The words that the prober gave, without change |
| `verdict.json` | The decision of the judge |
| `console.log` | All the text on the serial console |

A test reads each `result.bin` again and gives it to the judge again. The new decision must be the same as `verdict.json`.

## Documents

- `proposal.md` gives the purpose, the closed-book rule and the stages.
- `docs/s1a_plan.md`, `docs/s1b_plan.md` and `docs/s1b_review.md` are the records of S1.
- `docs/s2_plan.md` is the record of S2. The first paragraphs tell you the status. `docs/s2_review.md` is the review of S2 as a whole.
- `docs/s3_plan.md` is the plan for S3 and the record of its steps. The owner agreed the plan on 2026-11-26. Section 54 tells how S3 closed.
- `docs/s4_plan.md` is the plan for S4, the first write to the configuration memory. The owner agreed the plan on 2026-12-05.
- `census/README.md` describes the census.

The plans are in time sequence. A later section can correct an earlier section.
The plans are not in Simplified Technical English.

## Technical names in this file

| Name | Meaning |
|---|---|
| prober | The program on the PS that reads the configuration memory |
| twin | A copy of the prober that operates on the host computer for the tests |
| run | One start of the prober on the board, with its records |
| chain | A sequence of runs for one step |
| judge | A host program that reads the result of a run and gives a decision |
| closed-book | Made without a bit database |
| grading | The comparison of a description with prjxray-db |
| census | The list of the frame addresses that the device gives |
| mutant | A copy of a program with one fault. A test must find the fault. |

## Related repositories

- [zynq-psmap](https://github.com/14sea/zynq-psmap): the PCAP readback sequence comes from this project.
- [zynq-fabricmap](https://github.com/14sea/zynq-fabricmap): the AXI front of the design `s2a` comes from this project.
- [ebaz4205-bringup](https://github.com/14sea/ebaz4205-bringup): notes on the related EBAZ4205 board.

## Licence

Apache License, Version 2.0. Refer to [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
