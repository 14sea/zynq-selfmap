# Notes on the proposal

`proposal.md` is the proposal of 2026-11-13 (draft v0.3). While the work went on, notes with a date were
added to it: where the work stood, at its head; what was done, in the stage table of its section 7; and
notes at its sections 3, 4, 6, 10 and 11. By 2026-12-13 the notes were longer than the proposal. On
2026-12-14 they were moved to this file, as the owner said. Each note is here as it stood, nothing changed;
the headings say where it stood. In `proposal.md` a line marked *Status* stands in its place.

Not moved, because it is a decision and stands among the decisions: the last entry of section 12 (2026-11-22).
The text of the proposal's sections is as it was on 2026-12-13 in everything else. It is not the first v0.3 word for word:
some sentences were changed in place on and after 2026-11-13 (for instance that nothing leans on a
bitstream or on a Vivado report, not even for grading, in section 3; and what `probes/ret2uboot` showed
on the board, in questions 8 and 9 of section 11). `git log -p proposal.md` shows each of those.

Later notes say where earlier ones are out of date; the plans of the stages (`docs/`) are the record.

## The head of the document

v0.3 folds in the owner's decisions of 2026-11-13 (section 12). The proposal itself has not
changed since; what has been done under it is noted where it belongs — the stage table of
section 7, the open questions of section 11 — and those notes are dated.

**Where the work stands (first written 2026-12-03; brought forward on 2026-12-05, 2026-12-07, 2026-12-09, 2026-12-10 and 2026-12-13 by the notes at its end).** S0, S1a and S1b are done: the owner closed S1b on
2026-11-20, after its review as a whole (`docs/s1b_review.md`). S1b, the read-only census, has
block types 0 and 1 complete and graded: 3,864 and 1,280 frame addresses, 5,144 in all,
nothing differs from prjxray-db. Block type 2 is complete too: 112 frame addresses, two rows of 56 columns of one frame, every
frame all zero; not graded, there being nothing to grade against. After it the device names
`0x01800000` (block type 3): one unfinished pass there read ten addresses, all zero, and left the
register at `0x02000000`, which was not read. **All six steps of S2 are done on the
board, and S2 is graded (2026-11-26): nothing differs** — control register 0 read (bit 8 set: LUT RAM is not masked in
readback); the path from the prober to a design of our own; the search of block type 0
for the design's LUT RAM (256 bits follow the RAM, as many as it has cells, in four frames
next to each other, and reading does not disturb it); which bit is which cell (every cell
has one bit, each confirmed by a run of its own); and the shift registers at another site
(256 bits follow their 128 outputs, each output shown once as it is and once inverted, in
the frames and words a prediction had named beforehand, every output confirmed); and
**the sixth, S2.5 (2026-11-24) — LUT RAM at 110 sites: each of the 440 memories found
once, every one of the 28,160 cells with one bit and confirmed, and 432 of the 440 where
a prediction had said. The two sites it missed lie six columns of frames lower: of the
five parts of the rule by which a memory's place depends on its site, four hold at every
site measured and the column does not.** S2 was
graded once, at its end, on 2026-11-26, after the mutants the tool had not yet judged had
been run (`docs/s2_plan.md`, sections 55 and 56): what is compared was written beforehand
(section 57), and nothing differs (section 58; `evidence/s2_grade_2026-11-26/`) — the 28,160
cells of S2.5 and the 256 of S2.3 lie where prjxray-db puts them, the 256 places of the
shift registers are content bits of their LUTs, and the rule holds at all 1,500 sites of
this kind. The owner closed S2 on 2026-11-26, after its review as a whole (`docs/s2_review.md`). S3 is planned (`docs/s3_plan.md`, agreed by the owner on 2026-11-26); its first step, S3.0, is built on the host and reviewed (sections 13 and 14 there, 2026-11-27), and both its runs — under the carrier and under `s2a` — were made on 2026-11-29 (sections 15 and 16 there); its second step, S3.1 — a third probe design and the first capture — is agreed and built on the host (sections 17 to 19), was reviewed on 2026-11-30 and its design built again for what the review found (section 21); its first run, the configuration registers under that design, was made on 2026-11-30 (section 24), and its second, the first captures, the same day (section 25): both pass. S3.2 is proposed, agreed, built on the host and reviewed (sections 26 to 30); its 19 runs were made on the board on 2026-11-30 (sections 31 and 32): eight bits follow the eight probes through six captures, inverted, in one frame — flip-flop state is seen in readback. S3.3 (which is which) was proposed and agreed on 2026-12-01 (sections 33 and 34 there) and is built on the host (section 35); a review of it on 2026-12-01 found four small faults, corrected in section 36; the tool has judged its mutants, all killed (section 38); the run was made on the board on 2026-12-01 (section 39): each of the eight places follows one probe and each probe has one — the table of that one slice is written. S3.4 (other sites, the SLICEL sites, other kinds of flip-flop; a fourth design) was proposed on 2026-12-02 (section 41 there), checked against the source the same day and added to (section 42 there), and agreed by the owner with those additions (section 43 there). Its design `s3b` is built (section 44 there) and so is its host side (section 45 there), with a prediction stored before the board is asked and a first review answered (section 46 there); its mutants are run, and all but one equivalent killed (section 47 there), and the owner passed the review (section 48 there); the design has been on no card and no board. S4 to S6 have not been begun, and nothing
has written configuration memory. *(2026-12-05: S3 is done, graded and closed — `docs/s3_plan.md`, section 54. S4 is planned in `docs/s4_plan.md`, agreed by the owner the same day; the host side of its first two steps, S4.0 and S4.1, is built and was reviewed (sections 16 and 17 there); S4.0 — the new image with no write — ran on the board the same day and passed (section 19 there), and so did the two runs of S4.1, which sent a frame back to the device as it was read (section 20 there): the first frame this project has sent. A third run of S4.1 on 2026-12-06 did the same with a frame the design had changed, and passed (section 23 there). No bit of configuration memory has been changed by a write.)* *(2026-12-07: bits have been changed by a write since. S4.2, on 2026-12-06: one cell of the design's LUT RAM written from 0 to 1 and back, another from 1 to 0 and back — in each the bit S2.3 had located by reading is the cell the design reads, and a frame sent through PCAP is written (sections 29 and 30 there). S4.3, on 2026-12-07: every one of the 256 cells of that slice, one bit a write, in sixteen runs — from 0 to 1 and back in the RAM as loaded, and from 1 to 0 and back in a RAM the design had set to ones; 1,024 writes, each whole, 256 of 256 cells follow in both parts, and nothing else a run read changed (sections 35 to 40 there; `evidence/s4_3_part1_17A6/`, `evidence/s4_3_part2_17A6/`). Not shown: whether the second frame of a write's stream is written, what a write does to frames a run did not read, two bits of a frame changed at once. S4 has no grading: it finds no new place. What comes next was agreed by the owner the same day: first what raises bit 5 of the status, beginning with a pass over the stored runs that needs no board (sections 41 and 42 there), then the wider step S4.4. S5 and S6 have not been begun.)* *(2026-12-09: the question of bit 5 was taken as far as the stored runs and one run on the board take it — the flag is a function of what was read; a candidate rule predicted sets of four cells that leave a frame quiet, and a run that only reads found every one of its 80 reads as predicted (`docs/s4_plan.md`, sections 41 to 48; `evidence/s4_b5_17A6/`, 2026-12-08). S4.4 was proposed and agreed on 2026-12-09, in six parts (sections 49 and 50 there); the host side of its first round — a pass over all of block type 0 round two writes, and four bits of one frame changed by writes — is built (section 51 there). Nothing of S4.4 has run on the board.)* *(2026-12-10: the first round of S4.4 is done on the board — the pass: all 3,864 addresses of block type 0 read before, with two cells turned over by writes, and after, each of the 11,592 frames the frame S2.2 stored but for the two bits written; and four bits of one frame, each write taken with the others standing (`docs/s4_plan.md`, sections 57 and 58; `evidence/s4_4a_17A6/`, `evidence/s4_4b_17A6/`). The host side of the second round — one place of the shift registers' outputs turned over by a write, at four kinds of place — is built (section 59 there); nothing of it has run on the board.)* *(2026-12-13: that second round ran on 2026-12-11. S4.4c: of four places of the shift registers' outputs taken from S2.4's map, the two that read their output as it is took a write and kept it — the design read that output turned and no other, and a second write turned it back — and the two that read it inverted did not keep a write of their own: the frame read back as it was before, and those runs stopped there and are kept as findings (section 61 there; `evidence/s4_4c_17A6/`). S4.4d: what was written to such a place moves on with a shift as a bit shifted in does (section 62; `evidence/s4_4d_17A6/`). S4.4e — every place of the shift registers, from the write side — was proposed and decided on 2026-12-12, in two rounds (sections 63 and 64). Round 1, with the image as it is, ran on 2026-12-13: each of the 116 places that read their output as it is and have no other place of their cell in the two frames a write reads back, turned over by a write and back by a second, with the registers all zero and again with them all one. All 116 took the write in both parts; the design read that place's own output turned and no other of the 128; where the frames were read with a place turned over, the inverted place of the same output was turned with it (section 67; `evidence/s4_4e_round1_part1_17A6/`, `evidence/s4_4e_round1_part2_17A6/`). S4.1 to that round sent 1,547 write streams in all. Round 2 — the other 140 places, with the image changed — is built on the host and has not been on a board (sections 69 and 70 there, 2026-12-13): on that day the owner said it is to have, beside the 140, the part that asks whether the second frame of a write's stream is written, which no run so far can tell; the image changed for both (a write may name bits that are let be when it is read back, and may turn over a bit of the second frame), and one run of S4.4c is to be made again with it first. S4.4f, S5 and S6 have not been begun.)* The frame census is written as one document (`census/`). What S1b leaves open and what it leaves unexplained is listed in its review (sections 6 and 10). The steps of S1b, with their evidence, are listed at the head of `docs/s1b_plan.md`.
The plan for S2 is `docs/s2_plan.md`, agreed by the owner on 2026-11-20 (its section 12);
where it stands is said at its head.

## Section 3, the closed-book rule

*2026-11-26 (review of S2, finding F1, as the owner agreed):* every description S2 stored says
`closed-book`, and they are left as they were stored. Read by the words above, two things in
them are half-open: **which site a place of S2.5 belongs to** — part 1 found each memory by the
word the design loaded it with, and part 2 wrote every site at once — and **the predictions of
S2.4 and S2.5**, read from frames as loaded. The cells within a site, S2.3's table and S2.4's
rest on what user logic did and are closed-book. The grading held the build's names of the sites
against the database and found every entry agreeing (`evidence/s2_grade_2026-11-26/`).

## Section 4, the structure description

*2026-11-19:* the frame census is written: `census/frame_census_17A6.json`, following
`schemas/frame_census_v1.schema.json`, made by `host/s1_census.py` from the stored runs
(`census/README.md`; `docs/s1b_plan.md`, section 68).

*2026-11-22:* the owner changed the first sentence of this section for S2. What S2 finds is
written in a document of this project's own, modelled on the copied schema as the census's
was (`schemas/ram_map_v1.schema.json`, to be written in S2.3), and **nothing is written in
the copied schema's form in S2**. The reason (`docs/s2_plan.md`, sections 29 and 30): the
only relation the copied schema has is `lut_init` with an `init_index`, which would say that
the address user logic gives a LUT RAM is the index of a LUT's truth table — and S2 does not
show that; its `binding` and `genome_bit` have no counterpart here either. A field that says
more than was shown would be read as what it says. The copied schema stays as it is, for the
stage that shows what its relation claims (S4 or S5).

## Section 6, discipline: after the four fixed points

*2026-12-05 (owner, `docs/s4_plan.md`, section 13):* the go-ahead is given, for S4 as that
document plans it. Every board run still needs the owner's word for its step.

*2026-11-26 (owner, `docs/s3_plan.md`, section 12):* by UG470 a capture stores the registers'
values "in the same memory cell that programs the register's initial state configuration" —
the device writes cells of configuration memory, at our request, though nothing of a frame is
sent. That is a class of its own, neither S2's (only user logic writes) nor S4's (we write
frames): allowed in S3 on the owner's word for each step, never followed by GRESTORE, and with
the design reloaded before every run. S3 makes its captures by `CAPTUREE2` in our own design,
not by GCAPTURE through PCAP.

## Section 6, discipline: after the anomalies

*2026-11-19 (review of S1b):* this is what the first stages do (S1a, S1b.0, S1b.0b): an
anomaly is recorded and the run goes on, within a budget. **The walk, from S1b.1 on, is
narrower**: it takes no anomaly budget and stops at the first anomaly — after one read of the
reference frame if the interface has not failed, at once if it has; and a run stopped because
the address register does not go on ends on its last read (`docs/s1b_plan.md`, sections 29,
39 and 60). Nothing was skipped in any run of a chain; a chain's run either passed whole or
the chain halted there.

## Section 7, the stage table

**S1a**, added to the cell "output":

**done 2026-11-13, PASS** (`evidence/s1a_17A6_2026-11-13/`)

**S1b**, added to the cell "output":

**done (closed by the owner 2026-11-20, after the review in `docs/s1b_review.md`)**: block type 0 done and graded, 3,864 addresses in two rows of 1,932 frames and 56 columns; block type 1 done and graded, 1,280 addresses in two rows of 640 frames and 5 columns; 5,144 in all and nothing differs. After block type 1 the device names `0x01000000`, block type 2: done (2026-11-19), 112 addresses in two rows of 56 columns of one frame, all zero, not graded (the database has none); after it the device names `0x01800000`, where one unfinished pass (2026-11-19) read ten addresses of block type 3, all zero, and left the register at `0x02000000`, not read. Reading the frames of three of the five columns of block type 1 raises a status bit that is not explained. Step by step in `docs/s1b_plan.md`, which begins with an index

**S2**, added to the cell "output":

**all six steps done on the board; graded 2026-11-26, nothing differs (`evidence/s2_grade_2026-11-26/RESULT.md`)** (`docs/s2_plan.md`, which says at its head where it stands). Done on the board: S2.0 (2026-11-20; control register 0 is `0x00000501`, bit 8 set), S2.1 (2026-11-20; the prober reaches our own design `s2a` and returns), S2.2 (2026-11-22; 256 bits of block type 0 follow the design's 256 cells of LUT RAM, in the frames `0x00401220` to `0x00401223`; every other bit is still; reading does not disturb the RAM). S2.3 (2026-11-23; every one of the 256 cells has one bit, in words 61 and 62 of those frames, each confirmed by a run of its own), S2.4 (2026-11-23; the shift registers of a second site: 256 bits follow their 128 outputs in the frames `0x00001820` to `0x00001823`, words 40 and 41, half as they are and half inverted, where a prediction made beforehand said, and every output is confirmed). S2.5 (2026-11-24; LUT RAM at 110 sites: 28,160 bits follow, each of the 440 memories is found once by the word it was loaded with, every cell has one bit and is confirmed at every site; 432 memories are where a prediction made beforehand said and 8, at two sites, are six columns of frames lower; four of the five parts of the rule the sites obey hold at every site measured, the column does not). The bit tables are closed-book descriptions (`evidence/s2_3_17A6_2026-11-23/ram_map.json`, `evidence/s2_4b_17A6_2026-11-23/`, `evidence/s2_5b_17A6/ram_map.json` with `rule.json`). *(2026-11-26: graded once, at its end, as said above; closed by the owner after its review, `docs/s2_review.md`.)*

**S3**, added to the cell "output":

*(2026-11-26: planned in `docs/s3_plan.md`, agreed by the owner the same day (its section 12): the capture by `CAPTUREE2` in our design, not GCAPTURE, and a class of its own (section 6 above). As first proposed: by UG470 a capture stores register values in the cells that program their initial state, so what kind of step it is, and whether it is made by GCAPTURE or by `CAPTUREE2` in the design, is put to the owner there, section 11)* *(2026-12-04: done on the board in five steps, graded and closed by the owner — `docs/s3_plan.md`, section 54; no measured place differs, and the rule is wrong at 700 sites that were not measured.)*

**S4**, added to the cell "output":

*(2026-12-05: planned in `docs/s4_plan.md`, agreed by the owner the same day. A device takes whole frames, so "only bits that S2 located" is: only located bits are changed, every other bit of a frame is sent as it was read a moment before, and only the frames in which S2 found cells are sent — with one exception, agreed for S4.3: a write stream carries two frames, and for the last frame of its column, `0x00401223`, the second is `0x00401280`, the first frame of the next column, in which S2 found no cell; it is sent as it was read a moment before, unchanged (`docs/s4_plan.md`, sections 31 and 32). The flip-flop cells S3 found are not written.)* *(2026-12-07: S4.0 to S4.3 are done on the board — the 256 cells of one slice, each written and written back from both states, all follow (`docs/s4_plan.md`, sections 19 to 40). S4.4 is not begun.)* *(2026-12-09: S4.4 is proposed and agreed (sections 49 and 50 there) and the host side of its first round is built (section 51 there); nothing of it has run on the board.)* *(2026-12-10: the first round of S4.4 is done on the board (sections 57 and 58 there); the host side of the second — a place of the shift registers written — is built (section 59 there), and nothing of that has run on the board.)* *(2026-12-13: S4.4c and S4.4d are done on the board (sections 61 and 62 there): a place of the shift registers that reads its output as it is takes a write, an inverted one does not keep it, and what was written moves on with a shift. Round 1 of S4.4e is done too (section 67 there): 116 of the 256 places of the shift registers written and written back, from both values, each as said beforehand. Round 2, which changes the image and is to ask as well whether the second frame of a stream is written, is built on the host (sections 69 and 70 there) and has not been on a board.)*

## Section 10, risks: at "The effect of reading an unknown block type, or a FAR that does not exist, is untested."

  (2026-11-18: block type 1 and the places at the end of a row have been read; see section
  11, questions 1 to 3. Reading the frames of three of the five columns of block type 1 sets
  `PCFG_SEU_ERR` in `devcfg.INT_STS`; nothing stopped, and what it means for the running
  design has not been looked into — `docs/s1b_plan.md`, section 52.)
  (2026-11-22: the same bit showed in block type 0, under our own design, after the reads
  of six frames of one column, the same in each of three states of the design's RAM; not
  after the reads of the frames that hold that RAM, whatever it held. From S2.2 on the
  prober records it and clears it alone. Still not explained — `docs/s2_plan.md`,
  section 28.)
  (2026-11-26: through S2.3 to S2.5 the bit answers read by read to the content of the frames
  a read delivers: it shows when they hold what was loaded, or are one to a few cells away from
  it; not with all zero, all one or a code state — over 3,072 records of S2.5 without exception.
  No rule is given and nothing rests on it; nothing stopped — `docs/s2_review.md`, section 6.)

## Section 11, question 1 (can the whole FAR space be read?)

   *2026-11-18:* block type 0 has been read whole, across the end of both of its rows, by
   following the addresses the device names (S1b.3), and block type 1 the same way (S1b.4).
   Not read: anything above block type 1.
   *2026-11-19:* block type 2 has been read whole the same way (S1b.5). Not read: `0x01800000`,
   which the device names after it, and anything above.
   *2026-11-19, later:* a read at `0x01800000` completes and the register goes on (S1b.6a): ten
   addresses of block type 3 in one unfinished pass, then the register at `0x02000000`. UG470
   says a normal bitstream does not include that block type. Where the register's address
   space ends is not known.

## Section 11, question 2 (what happens at a FAR that does not exist?)

   *2026-11-18:* answered only for the end of a row. After the last frame of a row the address
   register stands still for one step and then names the first address of the next row or
   block type; a read that runs on past the last frame delivers frames of zeros, with no error
   and the interface healthy afterwards (S1b.2b, S1b.3a). The walk goes only where the device
   points, so no address chosen because it should not exist has been read.

## Section 11, question 3 (what is in block type 010?)

   *2026-11-18:* still open. After the last frame of block type 1 the device names
   `0x01000000`, the first address of that block type; it was recorded, not read.
   *2026-11-19:* PCAP can read it. One run of 64 addresses (S1b.5a): columns of one frame, 56
   in the top half and at least 8 in the bottom half, every frame all zero, no status bit
   raised. What is in it is not answered: all zero says nothing, and the block type is not
   walked to its end.
   *2026-11-19, later:* walked to its end (S1b.5): 112 addresses, two rows of 56 columns of one
   frame, all zero; then the device names `0x01800000`, which was not read.

## Section 11, question 4 (is LUT RAM masked in PCAP readback?)

   *2026-11-22:* not masked, on this board and with these two designs. Control register 0
   reads `0x00000501` under the carrier and under our own design (S2.0, S2.1): bit 8,
   `GLUTMASK_B`, is set, which by UG470's table does not mask. And the content is seen: the
   256 cells of the design's LUT RAM read back as user logic wrote them, all zero, all one,
   all zero (S2.2). Nothing was written to MASK or CTL0. What a design reads as whose
   bitstream leaves the bit clear is not known.

## Section 11, question 5 (must the design be stopped for readback?)

   *2026-11-22:* for LUT RAM that is not being written at that moment, no. With the design's
   clock running, every address of block type 0 was read in three states of the RAM; after
   each of the 24 passes the RAM read back through the design as written, and the design's
   counter had gone on (S2.2). Not shown: a RAM written while it is read, block RAM,
   flip-flop state.

## Section 11, question 7 (how are shift-register and LUT-RAM bits laid out?)

   *2026-11-22:* still open. For one slice of LUT RAM the places are known — all 32 bits of
   two words in each of four frames (S2.2) — and not yet which place is which cell (S2.3),
   nor anything of the shift registers (S2.4).
   *2026-11-26:* answered for LUT RAM in the form `RAM64X1S` and for `SRLC32E`. A memory of 64
   cells is a half word in each of four frames next to each other; its 64 places follow from the
   first by six moves of the RAM address — address bit 0 one frame up, bit 3 two frames down, bits
   1, 2, 4 and 5 one, two, four and eight bits down the word (S2.3, one site; S2.5, 110 sites, all
   440 memories). A shift register lies in the same 64 places: output a at the place of address
   2 a + 1 as it is and at 2 a + 2 inverted, the place of address 0 following output 0 inverted
   once anything has been shifted in (S2.4, one site). So every output as it is lies at an odd
   place, and the even places hold the outputs inverted. Graded with nothing differing; the
   order of a shift register's stages is not in the database and is not graded.

## Section 11, question 9 (the PS-to-PL path under a bare-metal program)

   *2026-11-18:* for PCAP readback, one thing did differ. With the data cache off, a polling
   loop that stored to the stack while a transfer ran overflowed the receive FIFO about once
   in a hundred reads; a wait that stores nothing has not overflowed since (`docs/s1b_plan.md`,
   sections 15 to 22). The mechanism in the hardware is not known. The AXI path from this
   program to user logic has not been used yet; S2 needs it.
   *2026-11-20:* the path works. With our own design loaded, the first access to user logic
   at the U-Boot prompt returned, and the prober made 1,164 accesses to the design's
   registers on `M_AXI_GP0` and returned to U-Boot (S2.1); in S2.2 it made 11,344 more in
   eight runs, with PCAP reads between them. The gates it holds first: `SEU_EN` clear, the
   level shifters, the FPGA resets, FCLK0's control word and the PLLs as recorded on this
   board, and the design's identification word.
