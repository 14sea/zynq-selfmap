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

One question of the stage on block RAM came from a paper about a different device family.
Each result that follows from it tells where the question came from and where the evidence came from (`docs/bram_plan.md`, section 47).

Where a prediction is possible, the project makes the prediction before the measurement.
The commit of the prediction is earlier than the run on the board.

## Status on 2026-12-29

| Stage | Subject | Status |
|---|---|---|
| S0 | Host programs and tests | Complete |
| S1a | Frames that an earlier project measured | Complete. The prober read the same contents. |
| S1b | Census of the frame addresses | Complete. Grading: no difference. |
| S2 | Position of the bits of LUT RAM and of shift registers | Complete. Grading: no difference. The owner closed S2 on 2026-11-26. |
| S3 | State of flip-flops (not mandatory) | Complete. Grading: no measured place differs. The rule is incorrect at 700 sites that were not measured. The owner closed S3 on 2026-12-04. |
| S4 | First write to the configuration memory | Done and closed on 2026-12-14. 1,833 write streams on the board, each read back. The cells of LUT RAM and 128 of the 256 places of the shift registers take a write, and the design reads it. The other 128 places do not keep a write. S4 has no grading. |
| S5 | LUTs of SLICEL sites, and the connections between LUTs | Complete. Grading: no measured cell differs. The owner closed S5 on 2026-12-21. On 2026-12-28, the rule was compared with the database at the 2,772 sites that were not measured: no difference. |
| BRAM | Block RAM | Complete. Each of the 2,211,840 cells of block RAM has one position. Grading: no difference. A read of the frames changes no cell, but it can change the outputs of the memories. A cell keeps a write when one bit that is not a cell is sent as 0: 486 cells, in all the 120 memories. The owner closed the stage on 2026-12-28. |
| B2 | A second board of the same type | Complete. On 2026-12-28, a second die made 50 runs that `17A6` made before. Each run has the same result: the same frames, bit for bit, and the same decision of the judge. The owner closed the step on 2026-12-29. |
| S6 | Grading and report | Complete. The report is `docs/report.md`. All tests passed. S6 used no board. The owner closed S6 on 2026-12-29, and the project with it. |

The project is complete. The tag `v1.0.0` is on the commit of the close (`docs/s6_plan.md`, section 21).
The tag does not move. If an error is found later, a file of errata on the branch `main` will describe it.

## Results

`docs/report.md` is the report of the project. It is for a reader who did not read the plans.
This section is a summary. `docs/results.md` gives each result in detail, with the files of the tables and the rules.
The plan of each stage is the full record (refer to "Documents").

### S1b: the census of frame addresses

- Block type 0 has 3,864 frame addresses. Block type 1 has 1,280. The 5,144 addresses are the same as in prjxray-db.
- Block type 2 has 112 frame addresses. All their frames contain zero. The database has no data for them.

### S2: LUT RAM and shift registers

The prober only reads in S2. The design changes the data.

- LUT RAM, 110 sites: 28,160 bits of block type 0 follow the 28,160 cells. Each cell has one bit.
- Shift registers, one site: 256 bits follow the 128 outputs. 128 bits show the value of an output, one for each output. The other 128 bits show the opposite value: 120 outputs have one such bit, the first output of each register has two, and the last has none.
- Grading: no difference. The database does not give the sequence of the stages of a shift register. Thus there is no grading for that sequence.
- Before the run on the 110 sites, a prediction gave the position of each of the 440 memories. 432 memories are in the predicted position. The other 8, at two sites, are six columns of frames lower.
- The measurement is for 110 of the 1,500 sites of this type.

### S3: flip-flops

The prober only reads in S3. A capture in the design (`CAPTUREE2`) causes the device to put the state of the flip-flops into the configuration memory.

- After a capture, the readback shows the state of each flip-flop. Each place reads the opposite value.
- 222 sites: 1,776 bits follow the 1,776 flip-flops. Each flip-flop has one bit.
- Grading: all the measured places agree with prjxray-db.
- The rule from the measurement is incorrect at 700 SLICEL sites that were not measured. At these sites, the rule is incorrect by one bit at each position.
- The search also found 140 bits that change but follow no flip-flop, and 6 bits that change between two captures of the same state. What these bits are is not known.

### S4: writes to the configuration memory (closed on 2026-12-14)

Each write changes one bit or no bit, and only a bit that S2 found. The prober sends all the other bits of the frame as it read them immediately before.
S4 has no grading, because it finds no new position.

- **A frame sent back without change.** The device accepted the frame. Nothing that the prober read afterwards changed.
- **The 256 cells of one LUT RAM site.** The prober changed each bit from 0 to 1 and back, and from 1 to 0 and back. Each time, the design read the change at the address of that cell and at no other address. Thus the bit that S2 found by reading is the cell.
- **All block type 0 before and after two writes.** The prober read the 3,864 frames before the writes, with the two bits changed, and after. Each frame is the frame that S2 stored, but for the two bits written.
- **Shift registers.** The 128 places that show the output as it is take a write, and the design reads the change. The 128 places that show the opposite value do not keep a write.
- **The second frame of a write stream.** A stream carries the frame at its address and the frame after it. The device does not write the second frame. S4 shows this at one place, and BRAM.17 shows it again at one place.
- S4 sent 1,833 write streams. Each was to a frame in which S2 found cells, and the prober read each frame back.

### S5: the LUTs of SLICEL sites (closed on 2026-12-21)

The contents of an ordinary LUT are in the bitstream. The design cannot change them.
Thus each state is a member of one family of designs, and the board loads the members one after the other.

- **Position of the cells.** Each of the 32,768 cells of 512 LUTs has one position. One rule gives the positions at all 128 sites. New contents confirmed all the positions.
- **The prediction.** The prediction made before the runs was correct in six parts and incorrect in one: the sequence of the four frames of a LUT.
- **Writes.** 44 cells of LUT RAM at 11 sites and 344 cells of SLICEL LUTs at 23 sites were written: 776 writes. Each time, the design read the change at that cell, and no other bit that the prober read changed.
- **Bit 5 of the status** (`PCFG_SEU_ERR`). This bit shows after some reads. Thirteen bits of each frame are a check of the contents of the frame. The project calculated the relation between the contents and these bits from the frames that the device gave. With this relation, the bit was predicted for each read before the runs. The prediction was correct at all 9,263 records of S5.4 and of the part of S5.6 that writes. On 2026-12-29, the relation was compared with a published formula: the error-correcting code in the tools of Project X-Ray. It is the same at all 3,208 positions of a frame that the relation contains (`evidence/check_word_formula_2026-12-29/`). This comparison is not a grading.
- **The connections between LUTs.** A second design has 64 LUTs at 16 sites. The prober changed and restored each LUT: 768 writes. From the readings of the design alone, a program found the driver of each of the 384 LUT inputs. This graph was committed and then compared with the nets of the design, which were committed before the runs. All 384 inputs agree. The method shows where a net ends. It does not show the wires of a net.
- **Grading** (2026-12-21): no difference. All the 32,768 measured cells are in the position that prjxray-db gives.
- **The rule at the sites that were not measured** (2026-12-28): no difference. The method was written before the database was opened (`docs/s5_plan.md`, section 28). 2,772 SLICEL sites were not measured. 2,172 of them are in the 23 columns that the rule names. There, the rule gives the same position as prjxray-db for all the 556,032 cells. The other 600 sites are in six columns that the rule does not name. There, the rule gives no position. The parts of the rule that do not use a column are correct at all the 600 sites. The result is in `evidence/s5_rule_grade_2026-12-28/`.

### BRAM: block RAM (closed on 2026-12-28)

The design `bram_a` has 60 memories of 36 Kb. These are all the block RAM of the device. The design `bram_b` has 120 memories of 18 Kb at the same sites.
A design writes known contents to its memories, and the prober reads the frames of block type 1.

- **Position of the cells.** Each of the 2,211,840 cells has one position, in 768 frames. A content that was not used to make the table confirmed all the positions. A memory of 36 Kb is two memories of 18 Kb: the even bits of its word are one half and the odd bits are the other half. The prediction made before the runs gave a different division, and it was incorrect.
- **The effect of a read of the frames.** A read changed no cell in any run. But the output of a memory can change while the prober reads its frames. When a design read its memories during the reads of the frames, some words were incorrect: 173 of approximately 7.2 million with `bram_a`, and 81 with `bram_b`. A read also changes the outputs of the memories that have a cell in the frame after its last frame.
- **Bit 5 of the status.** The relation that S5 calculated in block type 0 is also correct in block type 1. It was correct at all 21,672 reads of BRAM.1 to BRAM.10.
- **Grading** (2026-12-25): no difference. All 2,211,840 cells of the two designs agree with prjxray-db. Each line of the database for the content of block RAM is in the table.
- **A write that is not kept.** The stream that writes block type 0 was sent with one cell of block RAM changed and all the other bits as they were read. The transfer ended without an error, and the cell did not keep the change. This occurred for two cells of two memories (BRAM.13).
- **The bit that a write needs.** Each frame with cells has ten bits that read 1 for all contents. They are not cells. There is one for each pair of memories that have cells in the frame. When the prober sends this bit as 0 in the frame that it writes, the cell keeps the write. After the write, the bit reads 1 again.
- **The writes** (BRAM.17 and BRAM.14). 974 writes were sent at the frame of their cell with that bit as 0. All 974 were kept: 486 cells, in all the 120 memories of `bram_b`. After each write, the design read the changed cell through its ports and found no other word changed. Each cell was changed back.
- **The same write without that bit.** When the bit was sent as it reads, the cell did not keep the write. This was measured at four cells.
- **The search** (BRAM.18). Between the cells of two memories there are 32 bits that are not cells. For one cell of each of the two memories, the prober sent each of the 32 bits other than it reads. The cell kept the write only for the bit above.
- **Where the question came from.** The question about this bit came from a paper about a different device family (`docs/bram_plan.md`, section 47). The evidence is from this device only.
- **Not shown.** It is not known what the bit is in the device. 486 of the 2,211,840 cells were changed by a write. All the writes were made with one design.

### B2: a second board (closed on 2026-12-29)

A second EBAZ4203 board, `F8B3`, made 50 runs that `17A6` made before. The board gets the same lists, byte for byte, and the same judges read the results.
These results are *half-open*: for the second die, the tables of `17A6` are the database. The questions came from the tables of `17A6`. The evidence is from the second die only. The second die was not compared with prjxray-db.

- **All 50 runs hold.** The plan told what "it holds" means before the first run: the same question, verdict, records, frames, status, registers and words from the design. 49 runs passed. The other run is a control that must fail, and it failed as on `17A6`.
- **The frames.** The runs read 28,975 frames. Each frame has the same contents as the frame that `17A6` read, bit for bit.
- **The tables.** The runs read the places of LUT RAM, shift registers, flip-flops, LUTs and block RAM that the tables of `17A6` give. The frames are the same as on `17A6`. Thus each place that was read is as the tables say.
- **The search made again.** One step was made again from the start: the search for the cells of the LUTs (S5.1). It found the same 32,768 candidates.
- **Writes.** 134 writes were kept: 70 to cells of block RAM, 32 to cells of LUT RAM and 32 to cells of LUTs.
- **The bit that a write to block RAM needs.** The second die gives the same result as `17A6`. With the bit sent as 0, the cell keeps the write: 70 writes at 35 cells. With the bit sent as it reads, the cell does not keep the write: one cell, the control. prjxray-db has no line for this bit. Thus the second die is the second device that shows it.
- **Which die.** The designs for block RAM read the number of the die. 11 of the 50 runs give it, and it is not the number of `17A6`. The other 39 runs do not give it. Each part on the board started and ended with a run that gives the number, and the owner said that the board was not exchanged between those runs.
- **Not shown.** A different type of device or board. B2 made 50 of the runs of `17A6` again, not all of them.

## What the results do not show

- The tables were made on one board, with one device. A second board of the same type made 50 of the runs again and gave the same results (B2). No other type of device or board was used.
- In block type 0, the measurements are samples: LUT RAM at 110 of 1,500 sites, flip-flops at 222 of 4,400 sites, and LUTs at 128 of 2,900 sites. For the other sites, a rule gives the positions. The rule of S2 gives the same positions as the database at the 990 sites that are in measured columns and were not measured. The rule of S3 is incorrect at 700 sites. The rule of S5 gives the same positions as the database at the 2,172 sites that are in measured columns and were not measured. For 600 sites in six other columns, the rule of S5 gives no position.
- The project does not find the function of the bits for routing, I/O and clocks. The proposal puts them out of scope.
- **A count.** By measurement, the project located 2,274,800 of the 16,625,408 bits of block types 0 and 1. This is 13.7 %. The two block types are very different: 62,960 of the 12,488,448 bits of block type 0 (0.50 %), and 2,211,840 of the 4,136,960 bits of block type 1 (53.5 %). In block type 0, the rules give positions for 825,040 more bits that were not measured. The gradings compared all these positions with prjxray-db: no difference. For 7,897 other bits, the project saw a behaviour, but it does not know what they are. They are not in the count of located bits. The count is in `evidence/s6_count_2026-12-29/`. Before 2026-12-29, this file gave 825,296 positions from the rules. 256 of them had been measured in S2.

## Equipment

- An EBAZ4203 board with an XC7Z010 device. In this project, the name of the board is `17A6`.
- For B2, a second EBAZ4203 board, `F8B3`. It used the same TF card.
- A TF card with U-Boot.
- A USB adapter for the serial console.

The runs use only the serial console. JTAG is not necessary.

## Contents of the repository

| Directory | Contents |
|---|---|
| `prober/` | The prober in C: the program for the board, and a twin for the host computer |
| `probes/` | A small program that showed that a program can return to U-Boot |
| `pl/` | The eight PL designs, `s2a`, `s2b`, `s3a`, `s3b`, `s5a`, `s5b`, `bram_a` and `bram_b`, with their test benches and build records |
| `host/` | The host programs: run scripts, judges, chains, tables, census and grading |
| `tests/` | The tests and the list of mutants |
| `evidence/` | The records of each step on the board |
| `description/` | The index of the structure description: the file for each kind of bit, and what each file was compared with |
| `census/` | The census of frame addresses |
| `data/` | Frames that an earlier project measured on this board |
| `schemas/` | The JSON schemas of the descriptions |
| `imported/` | Files from other repositories of the author, with a record of their source |
| `docs/` | The plans, the reviews, the results in detail, and the notes on the proposal |
| `proposal.md` | The proposal for the full project |

## How to do the tests

The tests do not use a board. This command does all the tests:

    SELFMAP_NO_BOARD=1 python3 -B -m unittest discover -s tests

`SELFMAP_NO_BOARD=1` makes sure that no test opens the serial console.
There are 3,450 tests. On 2026-12-29, the whole set took approximately 43 minutes on a computer that did no other heavy work. On 2026-12-28, when there were 3,208 tests, it took approximately 58 minutes on a computer that did other work at the same time.

This command does the same tests in copies of the repository, with one process for each test file. It uses eight processor cores and eight copies, which are approximately 13 GB. With four copies (`--jobs 4`), on a computer that did other work at the same time, it took approximately 56 minutes; the time with eight copies was not measured after the tests became faster. It does not start if less than approximately 21 GB of disk space is free:

    python3 -B tests/suite_in_copies.py

Use it for a check during the work. Before a push, do the first command. Only the first command finds a test file that causes a fault in the next test file.

These tools are necessary:

- Python 3.12 with the packages `jsonschema` and `pyserial`
- `make` and a C compiler
- Icarus Verilog 12
- xPack `arm-none-eabi-gcc` 14.2.1-1.1
- `git`

The Makefiles look for the ARM compiler beside this repository, in `../zynq_psoracle/toolchain/`: the project in which that compiler was pinned keeps it there.
Set `XGCC` to use a compiler in a different location.
One test compares the image of the prober with a recorded hash. A different version of the compiler can make a different image. Then this test fails.

Vivado 2025.2 is necessary to build the PL designs again. The bitstreams are in the repository.
The tests of the PL designs (`tests/test_pl_*.py`) also use the simulation models that Vivado supplies. They look for them in `~/Xilinx/2025.2/Vivado/data/verilog/src/unisims`. Without these files, those tests fail.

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

- `proposal.md` gives the purpose, the closed-book rule and the stages. Each line with the word *Status* tells how that matter is now.
- `docs/report.md` is the report of the project: the question, the method, the results, the grading, the count, what was not done and what can be claimed.
- `docs/results.md` gives the results of each stage in detail.
- `docs/roadmap.md` gives the sequence of the last six steps of the project. The owner set it on 2026-12-19. All the steps are complete.
- `docs/s1a_plan.md`, `docs/s1b_plan.md`, `docs/s2_plan.md`, `docs/s3_plan.md`, `docs/s4_plan.md`, `docs/s5_plan.md` and `docs/bram_plan.md` are the plans of the stages. A plan is also the record of each step of its stage.
- `docs/second_board_plan.md` is the plan for the second board (B2), and the record of its steps.
- `docs/s6_plan.md` is the plan for S6, the last stage, and the record of its steps.
- `docs/README.md` tells what each document is, and which section of a plan gives which step.
- `description/README.md` names the files of the structure description and tells how to read them.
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
| half-open | Made without a bit database, but not from the device alone. The proposal uses this name for a result that also uses the contents that our own design put in the cells. For the second board, it is the name of a result that uses the tables of the first board as the reference |
| census | The list of the frame addresses that the device gives |
| mutant | A copy of a program with one fault. A test must find the fault. |

## Related repositories

- [zynq-psmap](https://github.com/14sea/zynq-psmap): the PCAP readback sequence comes from this project.
- [zynq-fabricmap](https://github.com/14sea/zynq-fabricmap): the AXI front of the design `s2a` comes from this project.
- [ebaz4205-bringup](https://github.com/14sea/ebaz4205-bringup): notes on the related EBAZ4205 board.

## Licence

Apache License, Version 2.0. Refer to [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE).
