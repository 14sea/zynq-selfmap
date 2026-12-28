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

## Status on 2026-12-28

| Stage | Subject | Status |
|---|---|---|
| S0 | Host programs and tests | Complete |
| S1a | Frames that an earlier project measured | Complete. The prober read the same contents. |
| S1b | Census of the frame addresses | Complete. Grading: no difference. |
| S2 | Position of the bits of LUT RAM and of shift registers | Complete. Grading: no difference. The owner closed S2 on 2026-11-26. |
| S3 | State of flip-flops (not mandatory) | Complete. Grading: no measured place differs. The rule is incorrect at 700 sites that were not measured. The owner closed S3 on 2026-12-04. |
| S4 | First write to the configuration memory | Done and closed on 2026-12-14. 1,833 write streams on the board, each read back. The cells of LUT RAM and 128 of the 256 places of the shift registers take a write, and the design reads it. The other 128 places do not keep a write. S4 has no grading. |
| S5 | LUTs of SLICEL sites, and the connections between LUTs | Complete. Grading: no measured cell differs. The rule is not yet compared at the sites that were not measured; that comparison is for S6. The owner closed S5 on 2026-12-21. |
| BRAM | Block RAM | In progress. The reading part is complete (2026-12-23): each of the 2,211,840 cells of 60 memories has one position. A different content confirmed the positions. The step for the two halves of a memory and for other widths is complete (2026-12-24): each cell of the 120 halves has one position, and a memory of 36 Kb is two halves. The positions were graded against prjxray-db on 2026-12-25: all 2,211,840 cells of both designs agree, and all the lines of the database for the content of block RAM are in the table. The write side was agreed on 2026-12-25 and its host side is built (BRAM.11). On 2026-12-26 five frames that were sent back as read did not change (BRAM.12), and two cells did not keep a write (BRAM.13): its chain is halted. An experiment that is not a step of the plan then kept six writes of six when one bit that is not a cell was sent as 0. The write side is made again with this (`docs/bram_plan.md`, sections 48 to 71). A search asked each of the 32 bits that are between the cells of two memories, for one cell of each of the two memories: the cell keeps a write only when the second of these bits is sent as 0 (2026-12-27; since 2026-12-28 a step of the plan, BRAM.18, which is complete). The two steps that use this result, BRAM.17 and BRAM.14, are built. The three runs of BRAM.17 were made on 2026-12-28, and the step is complete: seven cells of seven memories were each changed by a write and changed back, with that bit sent as 0. All these writes were kept, also when the clock of the memories was stopped. A frame that was the second frame of a stream was not written. All of this is as the prediction said. The 15 runs of BRAM.14 were made on 2026-12-28, and the step is complete: 480 cells, four in each of the 120 memories, were each changed by a write and changed back, with that bit sent as 0. All 960 writes were kept, for the two memories of each pair. This also is as the prediction said. The three parts that the owner put in order on 2026-12-23 are complete: the two halves, the grading and the write side. The owner decides if the stage is closed. |
| S6 | Grading and report | Not started |

The work that remains is in `docs/roadmap.md`: block RAM, a second board, and S6.

## Results

This section is a summary. `docs/results.md` gives each result in detail, with the files of the tables and the rules.
The plan of each stage is the full record (refer to "Documents").

### S1b: the census of frame addresses

- Block type 0 has 3,864 frame addresses. Block type 1 has 1,280. The 5,144 addresses are the same as in prjxray-db.
- Block type 2 has 112 frame addresses. All their frames contain zero. The database has no data for them.

### S2: LUT RAM and shift registers

The prober only reads in S2. The design changes the data.

- LUT RAM, 110 sites: 28,160 bits of block type 0 follow the 28,160 cells. Each cell has one bit.
- Shift registers, one site: 256 bits follow the 128 outputs. Each output has two bits. One bit shows the value of the output. The other bit shows the opposite value.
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

- **A frame sent back without change** (S4.0 and S4.1; 2026-12-05 and 2026-12-06). The device accepted the frame. Nothing that the prober read afterwards changed.
- **The 256 cells of one LUT RAM site** (S4.2 and S4.3; 2026-12-06 and 2026-12-07). The prober changed each bit from 0 to 1 and back, and from 1 to 0 and back. Each time, the design read the change at the address of that cell and at no other address. Thus the bit that S2 found by reading is the cell.
- **All block type 0 before and after two writes** (S4.4a; 2026-12-10). The prober read the 3,864 frames before the writes, with the two bits changed, and after: 11,592 frames. Each frame is the frame that S2 stored, but for the two bits written.
- **Four bits of one frame** (S4.4b; 2026-12-10). The device accepted each write while the other changed bits stayed.
- **Shift registers** (S4.4c, S4.4d and round 1 of S4.4e; 2026-12-11 and 2026-12-13). 116 of the 256 places were changed by a write and changed back, from the two values. Each time, the design read that output changed and no other output. After a shift, the changed value is at the next output (two places). Two places that show the opposite value were written alone: the device accepted the stream, but the frame read back as it was before.
- **Bit 5 of the status** (`PCFG_SEU_ERR`). This bit shows after some reads. It is a function of the contents that the prober read. One rule gave the bit correctly for 80 reads on the board. What the device calculates is not known. No result uses this bit.
- **Round 2 of S4.4e** (2026-12-14). This round used a changed image of the prober. All its three parts ran on the board.
  - One run of S4.4c, made again with the new image, gave the same result as the stored run.
  - The device does not write the second frame of a write stream. This is shown for one place only.
  - The other 140 places of the shift registers did what was said before the runs. Twelve places show the output as it is, and each took the write. 128 places show the opposite value, and no write to them stayed (tested from the value zero).
  - With round 1, this is the result for all 256 places: the 128 that show the output as it is can be written, and the other 128 cannot.

Until S4.1 (2026-12-05), no program of this project wrote to the configuration memory. S4.1 to round 2 of S4.4e sent 1,833 write streams, each to a frame in which S2 found cells. Each stream also carries the frame after that frame. A stream for the last frame of its column thus carries the first frame of the next column. In 1,831 streams the second frame was sent without change. In two streams of 2026-12-14 it was sent with one bit changed, and the device did not write it.
In S3, the capture caused the device to write into configuration memory cells. The prober sent no frame and no write command for this (`docs/s3_plan.md`, section 3).

### S5: the LUTs of SLICEL sites (closed on 2026-12-21)

The contents of an ordinary LUT are in the bitstream. The design cannot change them.
Thus each state is a member of one family of designs, and the board loads the members one after the other.

- **Position of the cells** (S5.1 to S5.3; 2026-12-16). Each of the 32,768 cells of 512 LUTs has one position. One rule gives the positions at all 128 sites. New contents confirmed all the positions.
- **The prediction.** The prediction made before the runs was correct in six parts and incorrect in one: the sequence of the four frames of a LUT.
- **Writes to LUT RAM at more sites** (S5.5; 2026-12-17). 44 cells at 11 sites, 88 writes. Each time, the design read the change at that cell, and no other bit that the prober read changed.
- **Writes to the LUTs of SLICEL sites** (S5.4; 2026-12-19). 344 cells at 23 sites, 688 writes. One site was written at all its 256 cells. Each time, the design read the change at that cell, and no other bit that the prober read changed.
- **Bit 5 of the status.** Thirteen bits of each frame are a check of the contents of the frame. The project calculated the relation between the contents and these bits from the frames that the device gave. With this relation, the bit was predicted for each read before the runs of S5.4. The prediction was correct at all the 5,231 records of S5.4: the bit showed after 1,062 of them and after no other. It was correct again at all the 4,032 records of the part of S5.6 that writes.
- **The connections between LUTs** (S5.6; 2026-12-21). A second design has 64 LUTs at 16 sites. 30 runs, of which 24 write: 768 writes. Each LUT was changed and restored under six contents of the design, and the design read each change. From these readings alone, a program found the driver of each of the 384 LUT inputs: 92 are outputs of other LUTs, and 292 are bits of a register. This graph was committed and then compared with the nets of the design, which were committed before the runs. All 384 inputs agree. No net was missed, and no net was found that the design does not have.
- To find where one net ends, 12 writes are necessary. They take approximately 92 seconds on the board. The method does not show the wires of a net. It shows only where the net ends.
- **Grading** (2026-12-21): no difference. All the 32,768 measured cells are in the position that prjxray-db gives. The grading did not compare the rule at the 2,772 SLICEL sites that were not measured.
- **A count.** By measurement, the project has located 62,960 of the 16,625,408 bits of block types 0 and 1. This is 0.38 %. The count is that of S5, before block RAM, and is made again in S6. The rules give positions for 825,296 more bits that were not measured.

### BRAM: block RAM (in progress)

The design `bram_a` has 60 memories of 36 Kb. These are all the block RAM of the device. The design writes known contents to the memories, and the prober reads the frames of block type 1.

- **Position of the cells** (BRAM.1 to BRAM.3; 2026-12-23). Each of the 2,211,840 cells has one position, in 768 frames (`evidence/bram_2_17A6/table.bin`). A content that was not used to make the table confirmed all the positions.
- **The effect of a read of the frames.** No cell changed in 30 runs. But the output of a memory can change while the prober reads its frames. The first run stopped because of this. The owner decided that such a change is a result and not a failure. In BRAM.4 the design read its memories during the reads of the frames: 173 of approximately 7.2 million words were incorrect, and no cell was changed.
- **Bit 5 of the status.** The relation that S5 calculated in block type 0 is also correct in block type 1. It was correct at all 12,728 reads of BRAM.1 to BRAM.4: the bit showed after 11,868 of them and after no other. The frames that did not raise the bit contained only zeros.
- **The two halves of a memory** (BRAM.6 to BRAM.10; 2026-12-24; `docs/bram_plan.md`, section 28). The design `bram_b` has 120 memories of 18 Kb, with a second port of 1, 2, 4 or 9 bits. All 24 runs passed. Each of the 2,211,840 cells has one position (`evidence/bram_7_17A6/table.bin`), and the positions are those of `bram_a`. A memory of 36 Kb is two memories of 18 Kb: the even bits of its word are one half and the odd bits are the other half. The prediction made before the runs gave a different division, and it was incorrect.
- **Outputs and bit 5 in these runs.** An output changed for memories that have no cell in the frames that were read. Three more runs gave the cause (BRAM.9e; 2026-12-25; section 33): a read also changes the outputs of the memories that have a cell in the frame after its last frame. At the end of a column this is the first frame of the next column. One read of two frames without cells changed the outputs of the 20 memories of the next column, and the same column read without that last read changed no output. No output changed when only block type 0 was read. When the design read its memories during the reads of the frames, 81 words were incorrect; each was a word of the same memory at a different address. With contents that the host calculated, the frames with cells had the correct check value, and bit 5 did not show after the reads of those frames. This is the relation of S5.
- **Grading** (2026-12-25). The grader and its tests were made before the database's files for block RAM were opened. The two tables agree with prjxray-db in all five comparisons (`evidence/bram_grade_2026-12-25/RESULT.md`): the 2,211,840 cells of the 120 halves, the sense, the 2,211,840 cells of the 60 memories of 36 Kb through the rule of the two halves, the 2,211,840 lines of the database held against the table, and the 60 pairs of halves. The database has no line at the 7,680 bits that read one for all contents.
- **Writes** (BRAM.12 and BRAM.13; 2026-12-26; sections 44 to 47). The prober sent frames of block type 1 with the stream that writes block type 0. Five frames that were sent back as they were read did not change (BRAM.12, two runs, passed). This does not show that a write is taken. In BRAM.13 one cell was changed in the frame before it was sent. The transfer ended without an error, and the cell did not keep the change. This occurred for two cells of two memories, with the clock of the memories running and with it stopped. The chain of BRAM.13 is halted, and BRAM.14 is not run.
- **An experiment that is not a step of the plan** (2026-12-26; section 47). Each frame with cells has ten bits that read 1 for all contents and are not cells. Each is one of the 32 bits that are between the cells of two memories; the other 31 read 0. The experiment made run 0 of BRAM.13 again with one difference: in each write, the one of these bits that is next to the cells of the memory was sent as 0. All six writes were kept, in three memories, and the design read the changed values. The first write was to the same cell as the first write of BRAM.13, and the two streams differ in that one bit. The question came from a paper about a different device family (section 47.2); the evidence is from this device only. The run and what was built for it are on the branch `exp/bram-mask`, which is not in this tree, and did not have the tests and mutants that a step has.
- **The write side made again** (sections 48 to 55). The owner agreed the proposal on 2026-12-26. Its host side and one change of the prober's image are built (BRAM.15, section 53) and have not been on a board. The image now has a third form of the write block, in which a write names bits of a frame that are sent other than they read. It also has a barrier before and after each transfer, a gate on the control word of the outer cache, a gate on the bit RBCRC_EN of the register COR1, the gate on the bit SEU_EN in all stages, and a second check of the list of reads at the time of each read. Three steps are planned. BRAM.16 is a search: for one cell on each side of a pair of memories, 33 writes, each with one of the 32 bits between the two memories sent other than it reads. BRAM.17 is BRAM.13 again, and BRAM.14 is the sample of 480 cells; each of their writes sends the bit that the search found for the memory of its cell. Its mutants were judged on 2026-12-27, 927 of the 6,655 of the list: all are killed. Five of the prober did not compile when first judged; they were written again and are killed (sections 54 and 55).
- **The search stopped at its first write** (BRAM.16; 2026-12-27; section 56). The first write changed one cell and sent the first of the 32 bits (word 4, bit 16) as 1. The transfer ended without an error. The cell did not keep the change. The bit read 1 after the write. The same bit of the next frame also read 1, and the stream had 0 there. The write block did not name that bit of the next frame. Thus the prober stopped, as its rules say, after one write of 33. The chain of BRAM.16 is halted and has no product.
- **Two experiments that are not steps of the plan** (2026-12-27; section 56). The owner allowed each run, with checks only that the board could not be damaged, as on 2026-12-26. The runs are on the branch `exp/bram-gap`, which is not in this tree, and did not have the tests and mutants that a step has. They used the image of BRAM.15 without a change. In the first run, a cell of the memory on the other side of the 32 bits did not keep a write when the 32 bits were sent as read (two writes). It kept the write when bit 17 of word 4 was sent as 0 (two writes). Thus the same bit must be sent as 0 for the memories on both sides. In the second run, no cell was changed. One write of one frame sent bit 16 of word 4 as 1. The bit then read 1 in all 128 frames of that column, and no other bit of the 512 frames that the run read was different. A second write of the same frame sent the bit as 0, and all frames read as before. The design read all words of all memories correctly in the three states. The question of the first run came from the experiment of 2026-12-26, which started from a paper about a different device family. The question of the second run came from the stopped run of this device. The evidence of the two runs is from this device only.
- **The search made again as an experiment** (2026-12-27; sections 57 to 59). As it is built, the search stops at its first write. The owner decided that it is made again as an experiment, like the two above, and agreed to all seven points of the proposal (sections 57 and 58). It was built on the branch `exp/bram-gap` without a change to a program of the project, and without the tests and mutants that a step has. There was one run for each of the two memories, each on the owner's word, with the board switched off and on between them. A run made 65 writes to one frame: each of the 32 bits was sent other than it reads with one cell changed, and was then sent back before the next bit. Both runs were complete, and both were as predicted before the runs. In each run the cell kept the write only when bit 17 of word 4 was sent as 0 (two writes of 33). It did not keep the write for any of the other 31 bits. All 33 writes count: the 32 bits read as stored before each of them. Each of the other 31 bits kept the value that was sent, read the same value in the next frame, and read as stored after it was sent back. The prediction did not include that the 30 new bits also show in the next frame. The design read all words of all memories as the frames have them while each bit was 1. Not shown: the function of any of these bits; whether the 30 new bits are one bit for the whole column, as bit 16 is; two bits changed together; the other nine such positions of a frame; other columns. The question came from the search of the plan, which started from a paper about a different device family, and from the stopped run of this device. The evidence is from this device only.
- **The search made again as a step of the plan** (BRAM.18; 2026-12-28; sections 60 to 67). The owner agreed the proposal of section 60 on 2026-12-27. The step makes no run on the board. It takes the two stored runs of the experiment from the branch `exp/bram-gap`, byte for byte, and judges them again. A record gives the length and the SHA-256 of each file and the commit that stored it, and a test compares each file with that commit. The lists and the judge are those of the experiment, moved into the programs of the project. The owner agreed a smaller set of checks than a step usually has (section 60.10). The programs that take the runs, make the product and let the next steps start have the usual tests and mutants. The lists and the judge have mutants only for the lines that decide the product. The verdicts of the experiment, a rehearsal and a second program that shares nothing with the judge are the check of their other lines. The mutants were judged before the runs were taken: 188 of the 6,795 of the list, of which 140 are new and 48 were judged again. All are killed. The step is complete (`evidence/bram_18_17A6`). Its judge gives the result of the experiment's judge, and the second program agrees. The product gives the position for each side: the second of the 32 bits (`places.json`). In a frame, this is bit 17 of word 4, 14, 24, 34, 44, 55, 65, 75, 85 or 95, one for each pair of memories. The lists of BRAM.17 and BRAM.14 are made from the product. The prediction for their 18 runs was stored before a run (`evidence/bramp_prediction`): 976 writes to cells of 120 memories, each with that bit sent other than it reads. It is the prediction of 2026-12-25 for the same runs with the bit added and with no other difference. Not shown: that the same bit is correct for all memories. The search measured one cell on each side of one pair of memories, in one frame. BRAM.17 and BRAM.14 are the test of this.
- **The first run of BRAM.17** (2026-12-28; section 69). The owner gave the word for this one run. The board was checked first. The run changed three cells of three memories, each with one write, and changed each back with a second write. Each write sent the bit of BRAM.18 as 0 in the frame that was written. All six writes were kept: the frame that was read after each write has the cell as it was sent, and that bit reads 1 again. After each write the design read the cell through its ports, and its count of the words that are not as the content was 1, 0, 1, 0, 1, 0. All of this is as the prediction said. The prediction was stored and public before the run, and a test compares the words of the result with it. Bit 5 of the status was seen after the 405 records of the prediction and after no other. The six writes are those of the experiment of 2026-12-26, which used an image that was made for it; this run used the image of the project and the product of the search. The data words of all 429 records are the same in the two results: each frame that was read and each stream that was sent. The first cell is also the cell of the first run of BRAM.13, which did not keep its write when that bit was sent as it reads. This run does not show: the memories on the high side, except for the one cell of the search; a write with the clock of the memories stopped, and the second frame of a stream (runs 1 and 2, below); that the bit is correct for all memories.
- **Runs 1 and 2 of BRAM.17** (2026-12-28; section 70). The owner gave the word for the two runs, with run 2 only if run 1 was as the prediction said. Run 1 changed three cells of three other memories and changed them back. The clock of the memories was stopped during each write. All six writes were kept. Run 2 changed one cell of a seventh memory; for this memory the bit is bit 17 of word 55 of the frame. When the frame of the cell was the second frame of a stream, the frame did not change (two writes). When the stream started at the frame of the cell, the cell changed and changed back (two writes). All of this is as the prediction said. The step is complete, and its result is `evidence/bram_17_17A6/cells.json`: seven cells of seven memories. Run 2 was made two times. The first time, the device completed the run and the result was saved to the card. Then the console lost characters while the host pulled the result, and one part of the result was not received complete in five attempts. The run script stopped, and the chain stopped. Nothing more was sent to the board. The owner decided: read the result from the card, then make the run again. The owner switched the board off and on. The result that was read from the card has the checksum that the board gave during the run, and the judge gives PASS for it. That run was moved to `evidence/bram_17_17A6/halted_at_run02` and was not changed. The second run 2 was complete. The two results have the same data words in all 247 records. At the time of the first run 2, a different session on the same computer did heavy work in intervals; the load during the pull was not recorded. Before the read from the card and before the second run 2, the computer was idle. It is not shown that the heavy work caused the loss of characters. Not shown by the three runs: the memories on the high side, except for the one cell of the search; the other eight such bits of a frame; the cause that the second frame of a stream is not written; that the bit is correct for all memories. Eight memories of 120 have kept a write with it.
- **BRAM.14, the sample** (2026-12-28; section 71). The owner gave the word for the 15 runs, one after the other. Each run was committed as it came and was compared with the prediction before the next run was made. A run that stopped, or that was not as the prediction said, was to stop the series. No run stopped. Each run changed 32 cells, each with one write, and changed each back with a second write: 960 writes on 480 cells, four cells of one word in each of the 120 memories of the design. In each pair of memories, one memory is on the low side and one on the high side; the cells are in 60 frames. Each write sent the bit of BRAM.18 as 0 in the frame that was written: bit 17 of word 4, 14, 24, 34, 44, 55, 65, 75, 85 or 95, the one for the pair of that cell. **All 960 writes were kept**: the frame that was read after each write has the cell as it was sent, and that bit reads 1 again. The second frame of each stream was sent as it was read and did not change. After each write the design read the cell through its ports and counted the words of all memories that are not as the content. For all 960 writes this is as the prediction said: the count is 1 after a write that changes a cell and 0 after the write that changes it back, and it goes to 4 and back while four cells are changed at the same time. Thus the design found no other word changed after a write. Bit 5 of the status was seen after the 5,061 records of the prediction and after no other. No part of a result was pulled a second time, and no line of the consoles was damaged. Between the runs a script made the comparison with the prediction; the script is not in the repository. A test makes the comparison again from the files in the repository, for each of the 960 writes. With BRAM.17, 486 cells have kept a write and the write that changed them back, and each of the 120 memories has kept a write with the bit sent as 0. Not shown: a cell that was not changed, except that the design found it as the content after each write (480 of the 2,211,840 cells were changed); more than one changed bit of a frame in one write; that the bit must be 0 for each memory (a write with the bit as it reads was made at four cells, and was not kept); what the bit is; a second board.
- **Not done.** The stage on block RAM is not closed; the owner decides this. BRAM.16 stays stopped, as it was built; BRAM.17 and BRAM.14 used the product of BRAM.18.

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
| `pl/` | The eight PL designs, `s2a`, `s2b`, `s3a`, `s3b`, `s5a`, `s5b`, `bram_a` and `bram_b`, with their test benches and build records |
| `host/` | The host programs: run scripts, judges, chains, tables, census and grading |
| `tests/` | The tests and the list of mutants |
| `evidence/` | The records of each step on the board |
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
There are 3,208 tests. The whole set took approximately 50 minutes on 2026-12-28, when there were 3,201.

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

- `proposal.md` gives the purpose, the closed-book rule and the stages. `docs/proposal_notes.md` contains the notes that were added to it after 2026-11-13.
- `docs/results.md` gives the results of each stage in detail.
- `docs/s1a_plan.md`, `docs/s1b_plan.md` and `docs/s1b_review.md` are the records of S1.
- `docs/s2_plan.md` is the record of S2. The first paragraphs tell you the status. `docs/s2_review.md` is the review of S2 as a whole.
- `docs/s3_plan.md` is the plan for S3 and the record of its steps. The owner agreed the plan on 2026-11-26. Section 54 tells how S3 closed.
- `docs/s4_plan.md` is the plan for S4, the first write to the configuration memory. The owner agreed the plan on 2026-12-05. The first paragraphs tell you the status.
- `docs/s5_plan.md` is the plan for S5, the ordinary LUTs. The owner agreed the plan on 2026-12-15. Section 11 gives the decision and tells what is built. Section 17 gives the result of the first step that writes. Section 20 gives the result of the second. Section 22 is the record of the step for the pins. Section 26 gives the grading. Section 27 tells how S5 closed.
- `docs/roadmap.md` gives the sequence of the work that remains. The owner set it on 2026-12-19.
- `docs/bram_plan.md` is the plan for the stage on block RAM, "BRAM". The owner agreed the plan on 2026-12-21. Section 10 gives the decision. Section 11 gives what is built: the host side (BRAM.0). Its bitstream was copied to the card on 2026-12-22 (section 14). The first run of BRAM.1 was made the same day and its chain halted on it: an output of a memory moved while the frames were read, with every cell held (section 15). The owner's decision on it and the host side built for it are in section 16: such an output is told and fails nothing, and BRAM.1 is made again with a fourth state, the memories' clock stopped. Its four runs passed on 2026-12-23 and its chain is complete (section 17): 2,211,840 bits of block type 1 follow the content, as many as the design has cells, in 768 frames; an output moves with the clock stopped too, and the frames read the same. BRAM.2 passed in its twenty runs the same day (section 19): one place in configuration memory for each of the 2,211,840 cells, in `evidence/bram_2_17A6/table.bin`; bit 5 showed after every read, as the map of S5 says (sections 18 and 19). BRAM.3 passed in its three runs (section 20): under a content the table was not made from, and as loaded, all 2,211,840 cells read as the table says. BRAM.4 passed in its two runs (section 21): a design that reads its memories while the frames are read was given 173 words that are not the content, of about 7.2 million read, and the cells were whole. The table is ungraded. A proposal for the halves and widths, with four of the things listed to do before the grading, was put to the owner (section 23) and agreed on 2026-12-23, all points as recommended (section 24). Its host side, BRAM.5, is built (section 25): the design `bram_b` with a memory of 18 Kb at each of the 120 sites, its bitstream, the twin's model, the plans and judge of 24 runs, six chains, and a prediction stored beforehand (`evidence/bramb_prediction_2026-12-23/`). Section 26 is the record of an outside review of that host side (2026-12-24): two faults of the chains were found and mended before any run, and the tests and tools were hardened. Section 27: the bitstream copied to the card (2026-12-24), and what the five result files of November on the card are. Section 28: BRAM.6 to BRAM.10 on the board (2026-12-24), 24 runs, all passed — one place for each cell of the 120 halves (`evidence/bram_7_17A6/table.bin`), a site of 36 Kb as two halves, which outputs move, and the other side of bit 5; with the prediction held against it, form by form. Section 29: a result file on the card that no record named, looked into. Sections 30 to 33: three runs more, BRAM.9e, to say whether an output moves because a read goes on into the frame after its last — proposed, the host side built, a review of it, and the runs on the board (2026-12-25): all passed, and it is so. Section 34: a proposal for the grading of block RAM against prjxray-db. Section 35: the owner agreed it (2026-12-25). Section 36: the grader as built, its 91 mutants killed. Section 37: the form of the database's files looked at — names with numbers struck out, no positions; it is as expected. Section 38: the grading (2026-12-25): nothing differs. Section 39: a proposal for the write side. Section 40: the owner agreed it (2026-12-25). Section 41: its host side, BRAM.11, as built — the plans of twenty runs, their judge, three chains, and what is said beforehand (`evidence/bramw_prediction_2026-12-25/`) — with what it does otherwise than the proposal said. Section 42: a review of it before it was committed, which found that the judge would have failed runs on the board for the time they take, and what was mended. Section 43: the mutants of BRAM.11. Section 44: BRAM.12 on the board, complete, and the first run of BRAM.13, in which a cell did not keep its write (2026-12-26). Sections 45 and 46: a proposal for one more run, with the clock of the memories stopped, and the owner's decision. Section 47: that run, an experiment that is not a step of the plan, and what the two results say together. Section 48: a proposal to make the write side again. Section 49: the owner agreed it (2026-12-26). Sections 50 and 52: the step that makes `build/` ready is run once for a state of the tree, and the rule for judging mutants again. Section 51: a proposal for one change of the prober's image, which the owner agreed the same day. Section 53: BRAM.15 as built — that change of the image, and the host side of BRAM.16, BRAM.17 and BRAM.14. Section 54: the mutants of the prober judged, and the tests of the host side mended before its mutants are judged. Section 55: the mutants of the host side judged, and the suite in one process. Section 56: the first run of BRAM.16, which stopped at its first write; two runs that are not steps of the plan; what they show together; and what is not decided. Section 57: a proposal to make the search again as an experiment. Section 58: the owner's decisions on it. Section 59: the two runs of that experiment, and what they show. Section 60: a proposal to make the search a step of the plan, BRAM.18, with the two stored runs taken from the experiment. Section 61: the whole suite in one process on 2026-12-27, and what was pushed. Section 62: the owner's decisions on section 60. Section 63: BRAM.18 as built on the host. Section 64: its mutants judged. Section 65: the two runs taken, and the product. Section 66: the sets of BRAM.17 and BRAM.14, and the prediction stored before a run. Section 67: the whole suite in one process on 2026-12-28, and what is not done. Section 68: the owner's word on the push of 2026-12-28, and what was pushed. Section 69: the first run of BRAM.17 on the board, and what it shows. Section 70: runs 1 and 2 of BRAM.17, the run that stopped while its result was pulled, the result that was read from the card, and the step complete. Section 71: the 15 runs of BRAM.14, the comparison with the prediction between the runs, and the write side as it is now.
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
