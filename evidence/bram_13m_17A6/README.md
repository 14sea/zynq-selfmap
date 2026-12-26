# BRAM.13m — one run on a guess: the place that reads one, sent as zero (2026-12-26)

**Not a step of the plan.** One run on board `17A6`, on the owner's word of 2026-12-26: a test on the board is
allowed; for this test, as long as the board cannot be damaged, the whole suite and the mutants need not be run.
What was built for it lives on the branch `exp/bram-mask` and is not in the image, the sets or the tests the project's
runs are made with.

Everything above the line `## What the run said` was written before the run.

## What is known

- BRAM.13 (docs/bram_plan.md, sections 44 to 46; `evidence/bram_13_17A6/`, `evidence/bram_13_1_17A6/`): a frame of
  block type 1 sent back with one cell turned over, by the stream that writes block type 0, is not kept. Twice, in
  two memories, the memories' clock going and stopped: the transfer ends as every transfer that took (no error bit,
  the same count of polls), and reading C is reading B, bit for bit.
- docs/bram_plan.md, sections 14 and 22: in each of the 768 frames of block type 1 that hold cells, bit 17 of the
  words 4, 14, 24, 34, 44, 55, 65, 75, 85 and 95 reads one, whatever the memories hold, under either design. These
  ten places are no cells. Section 38: the database has no line at any of them.
- From the table of BRAM.7: a memory's cells of one frame lie in five words that follow one another; two memories lie
  side by side in ten words; between them are thirty-two bits without a cell, and the place that reads one is one of
  those thirty-two.

## The guess

It is the author's, and **it does not come from this device**: it comes from a published description of another
family of devices — Hofmann, Tang, Orgill, Nelson, Glanzman, Nelson and DeHon, "XBERT: Xilinx Logical-Level Bitstream
Embedded RAM Transfusion", FCCM 2021 (DOI `10.1109/FCCM51124.2021.00009`), which reads and writes the contents of
memories through the processor's configuration port of a Zynq UltraScale+. It says: "There is a write enable bit for
each 144b RAMB36 group in a frame roughly in the middle of the 240b block. The write enables allow updates of a
single BRAM36 at a time". The guess is that the place that reads one is such a bit here, and that one means *not
written*. A frame sent back as it was read has all ten as one — so nothing of it would be written, which is what
BRAM.13 found. Nothing of that paper's device is taken for this one: where the place is, and that it reads one, are
this project's own measurements; that it is a write enable, and which way round, is the guess.

How a result that began with a hint from outside the device is to be named beside the project's results is the
owner's to say, and is open.

## What the run does

Run 0 of BRAM.13 again — the same design (`bram_b`), the same three cells, each turned over by a write and turned
back by another, the same list of reads and of accesses, the same stream — with **one thing other: in every write,
bit 17 of word 4 of the frame written is sent as zero.** Word 4 holds the place of the ten words (0 to 9) in which
each of the three cells lies; `make_set.py` finds that from the table of BRAM.7 and the frames BRAM.6 stored, and
holds it to the arithmetic.

| write | address | the cell | holds | sent other than reading B |
|---|---|---|---|---|
| 0, 1 | `0x0080010b` | word 0 bit 0 (`RAMB18_X0Y20`, address 88 bit 0) | 0 | the cell; word 4 bit 17 as 0 |
| 2, 3 | `0x0080025e` | word 0 bit 27 (`RAMB18_X2Y20`, address 758 bit 9) | 1 | the cell; word 4 bit 17 as 0 |
| 4, 5 | `0x00c001b2` | word 2 bit 2 (`RAMB18_X1Y0`, address 404 bit 16, a parity cell) | 0 | the cell; word 4 bit 17 as 0 |

The other nine places of the frame written, and all ten of the frame after it in the stream, are sent as read: one.

## Said before the run

- **If the guess holds:** reading C of write 0 has the cell as it was sent; the run goes through its six writes and
  three states and ends with status 1; in the state between, the frames have the first cell turned over, and
  between a cell's two writes the design's two ports read it turned over, as the plan of BRAM.13 has it; after the
  run every cell is as it was. The place is expected to read one again at reading C
  (it reads one in every frame ever read here); it is named in the block, so the prober sets down what it reads and
  does not hold it.
- **If the guess does not hold:** reading C of write 0 is reading B but for the place; the prober stops there with
  `0xb42`, as BRAM.13 did, having made one write.
- **What a stop would not show:** that no such bit exists. The place might be another of the thirty-two bits, zero
  might be the word for *not written*, or a write of block type 1 might need something the stream does not have. A
  stop says only that this place sent as zero, in this stream, did not make the cell keep its write.
- **Anything else** (a stop elsewhere, a halt, bits of reading C that are neither the cell nor the place) is
  reported as it is and not explained away.

## What was built

| file | what |
|---|---|
| `prober/sm_core.c` | under `#ifdef SM_X_MASK` only: `x_place`, `x_zeroed`; in a write, a bit the entry **names** is sent as zero where it is bit 17 of one of the ten words of the frame at an address of block type 1; `write_bounds` holds the buffer to exactly that |
| `prober/Makefile` | `X ?=`, given to both compilers; empty unless asked |
| `prober/twin_hal.c` | the twin only (no part of an image): under `SM_HMASK` the made-up device behaves as the guess has it |
| `host/x_mask.py` | the ten places, the block of a plan with the place of each write named, the place of a cell found from the table |
| `host/s4_judge.py`, `host/bramw_judge.py` | only for a run that is given `"x_mask"`: the one stream a write may be has the named place as zero; the step's block is its second form with the places named |
| here | `x_place_test.c`, `rehearse.py`, `make_set.py`, `expected_bram_13m.json`, `run_13m.py`, `look.py` |

The block is an ordinary block of the second form (`host/s4_block2.py`, unchanged): 62 words, three places that may
be flipped, three that may be named, six writes each naming word 4 bit 17.

**The image the project's runs are made with is not changed.** Built without `X`, the source as it stands gives
`0276edae19fe4f4b490b3604577b677b60bcb0e34501569da0fe8ded0c2186d3` (23,940 bytes), byte for byte the image kept
beside the run of BRAM.13. The experiment's image, built with `X=-DSM_X_MASK`, is
`4c27f50f7ef02c9a3f51c12c68b10b848c3c8eb1a0357c83b6640436dc3b4ec5` (24,176 bytes, crc32 `cfbe7ce5`), goes to
`build/prober_x/`, and is given to the run script by `run_13m.py` alone.

    make -C prober image twin BUILD=$PWD/build/prober_x X=-DSM_X_MASK

## How it was checked

By the owner's word this was **not** given the project's usual weight: no whole suite, no mutants, no review by
another reader. What was done instead, all on the host:

1. **The two images, function by function.** Disassembled and compared with addresses normalised: of the 63
   functions of the image as it is, 62 are the same in the experiment's; `sm_run` (which has the write in it) differs;
   `w_named` (no longer folded into `sm_run`) and `x_zeroed` are new. The 236 bytes the experiment's image is longer by
   are those two functions less eight bytes of `sm_run`.
2. **The bound** (`x_place_test.c`): the prober's core compiled for the host with `-DSM_X_MASK` and asked 13,385,337
   questions — `x_place` over every block type and every word of the two frames and beyond; `x_zeroed` with names that
   are and are not of the ten, places that do and do not allow them, both forms of the block, another address, and
   every bit of every word named in turn. Nothing but bit 17 of the ten words of the first frame at block type 1 is
   ever given, and only where the entry names it and a place of the block allows the name.
3. **The rehearsal** (`rehearse.py`), on the twin over the made-up device of the tests, sixteen things, each ending as
   written beforehand: the guess holding with the experiment's image and block (six writes, status 1, every stream
   reading B but for the cell and the place); the same device with the image as it is and the plan's block (`0xb42`
   after one write: what the board did); the experiment's image with the plan's block, and the image as it is with
   the experiment's block (`0xb42`: neither alone sends anything as zero); a device that takes nothing (`0xb42`); a
   device that takes every write and keeps the place as sent (status 1); a name that is none of the ten (not sent as
   zero); the judge of five of these; `look.py` of four.
4. **The set** (`make_set.py`): the plan made now is the set kept beside the run of BRAM.13, list for list; each
   cell's place found from the table and the stored frames is the one the arithmetic gives, reads one, and is no cell.
5. **The other sets:** of 250 stored sets, 101 have a write block, nine of the second form; none but this one names
   one of the ten places.
6. **The run script's dry run** (`run_13m.py`): its commands are those the run of BRAM.13 recorded, but for the size
   of the block (248 bytes for 176) and of the image (24,176 for 23,940).

Not done: the image was not run before the board (there is no emulator of the processor here); the tests of the
project were not run on this branch; no mutant of anything here was made.

## Why the board cannot be damaged by it

- **What is sent** is the stream BRAM.13 sent twice on 2026-12-26 with one bit of its data other in each write: the
  same head and tail, the same three addresses, the same length, no register written that it did not write.
- **Where it is sent:** three frames of block type 1 — the contents of the memories. The routing, the logic and the
  pins are configured in block type 0, of which this run writes nothing: the block has three addresses, all of block
  type 1, and the prober sends no stream to an address that is not of the block. What can damage a device through
  its configuration is two drivers set against each other, and that is made in block type 0.
- **What the bit can be:** it lies among the frame's data for a memory, between the cells of two memories. If it is
  what the guess says, the memory's cells of that frame are written with what was just read of them and the one cell
  turned over. If it is something else of the memory, the worst is a memory holding other contents, which the design
  then reads; `bram_b` has no pin of the device (its top has no ports), so nothing a memory holds reaches the board.
- **It does not stay:** the configuration is lost with the power. Nothing is written to the flash; the card gets the
  result file, as in every run.
- **The worst that is expected:** a memory with wrong contents, or a configuration port that stops answering — both
  end with switching the board off and on by hand.

## The run, and when it stops

    evidence/bram_13m_17A6/run_13m.py          # the checks and the dry run; sends nothing
    evidence/bram_13m_17A6/run_13m.py --go     # one run; a run directory that is there ends it

Only the CH340 is attached. The run is one and is not made again. If it stops after a write — `0xb42` or anything
else — nothing more is sent, and the board is switched off and on by hand before anything else is done with it. A
halt, an exception or a restart seen on the console ends it where it is, with what was recorded.

## What the run said

Made on 2026-12-26 from commit `30cff54`, on the owner's second word of that day that the board was attached and
the run might be made. Stored as the board gave it in commit `0e9bf3a` before this section was written. One run;
nothing was run again.

**The guess held: six writes were made and six were kept.**

- The run went through: status 1, 429 records, no anomaly; the console's line is the result's; the result has the
  board's checksum (`3fb46cc8`, 206,646 words; card file `sb2f6a97.bin`, read back). The judge held to the
  experiment says PASS with no problem. The live status afterwards is `50033004`.
- **Every write** (`look.out`, from the raw words): the stream is reading B but for the cell and word 4 bit 17, which
  was sent as zero; reading C has the cell as it was sent; reading C is other than reading B in that one bit and in
  no other; the place reads one again, although zero was sent. Each transfer ended as every transfer does: no error
  bit (`50033004` before and after), 36 to 38 polls, STAT as it was (`0x46107ffc`).

  | write | address | the cell | sent | reading C | |
  |---|---|---|---|---|---|
  | 0 | `0x0080010b` | word 0 bit 0 | 0 -> 1 | 1 | kept |
  | 1 | `0x0080010b` | word 0 bit 0 | 1 -> 0 | 0 | kept |
  | 2 | `0x0080025e` | word 0 bit 27 | 1 -> 0 | 0 | kept |
  | 3 | `0x0080025e` | word 0 bit 27 | 0 -> 1 | 1 | kept |
  | 4 | `0x00c001b2` | word 2 bit 2 | 0 -> 1 | 1 | kept |
  | 5 | `0x00c001b2` | word 2 bit 2 | 1 -> 0 | 0 | kept |

- **The same cell, the same day, one bit of the stream other.** Run 0 of BRAM.13, made earlier on 2026-12-26
  (`evidence/bram_13_17A6/run00`), and write 0 of this run are of the same address and found the same reading B. The
  two streams of 231 words differ in one bit: word 4 bit 17 of the frame written, one then and zero now. Then reading
  C was reading B and the run stopped with `0xb42`; now reading C has the cell turned over.
- **The design read it.** Between a cell's two writes the design's ports gave the word with the cell turned over, and
  before and after as loaded: port A 0 1 0, 1 0 1, 0 1 0 for the three cells; port B the same for the first two (the
  third is a parity cell that port B does not show). The design's own check of every word found nothing unlike.
- **Nothing else moved.** Of the 384 frames read in each of the three states, taken from the raw words: the state
  between differs from the state before in one bit, the first cell; the state after differs from the state before in
  none. The ten places read one in all 11,520 places of those frames. Bit 5 of the status showed where it was said to
  and nowhere else (405 records).

**What this shows.** On this device, under `bram_b`, with the memories' clock going: a frame of block type 1, sent by
the stream that writes block type 0, is written into a memory where bit 17 of the word that lies between that
memory's cells and its neighbour's is sent as zero, and is not written where it is sent as one. That was asked of
three memories (`RAMB18_X0Y20`, `RAMB18_X2Y20`, `RAMB18_X1Y0`: three columns, and both values of bit 22 of the
address), each in the first ten words of its frame, twice each.

**What it does not show.**

- Anything of the other nine places: every cell written lies in words 0 to 2 of its frame, and the place was word 4's.
- Whether one place is of both memories that lie in its ten words or of one: each cell written was of the memory on
  the low side of its place.
- Whether, with the place as zero, every cell of the memory in that frame is written or only one that differs: the
  others were sent as they read.
- Whether the frame after it in the stream is written (the question of run 2 of BRAM.13), and whether the write
  needs the clock going or stopped.
- That the place *is* what the paper calls a write enable. What is measured is what the device did with zero and
  with one there.

**What it changes.** BRAM.13 ended the write side with "a frame of block type 1 does not take this stream". That is
true of the stream as it was sent and is not the whole of it. Nothing of the plan, the sets, the image or the tests
of the project was changed by this experiment; what is done with it is the owner's to say.
