# BRAM.16h — one run: the memory on the high side, asked with what has been sent before (2026-12-27)

**Not a step of the plan.** One run on board `17A6`, after the search of BRAM.16 halted at its first write
(`evidence/bram_16_17A6/`). The owner's word of 2026-12-27: first the high side with what has been sent before, then
the one bit that halted the search by itself — both the light way of the experiment of 2026-12-26
(`evidence/bram_13m_17A6/` on the branch `exp/bram-mask`): on a branch, without the whole suite and without the
mutants. What was built for it lives on the branch `exp/bram-gap` and is not in the image, the sets or the tests the
project's runs are made with. The run on the board waits for a word of its own.

Everything above the line `## What the run said` was written before the run.

## What is known

- **The gap.** From the table of BRAM.7: two memories lie side by side in ten words of a frame, the one in the low
  words and the other in the high words; between the cells of the two are thirty-two bits that are no cell — in the
  ten words 0 to 9, bits 16 to 31 of word 4 and bits 0 to 15 of word 5. In each of the 768 frames of block type 1
  that hold cells, as the read side stored them with either content, the second of them (word 4 bit 17) reads one
  and the other thirty-one read zero, and so in each of the ten such stretches of a frame (docs/bram_plan.md,
  sections 14 and 22; counted again over the stored frames on 2026-12-27).
- **The low side, the gap as read** (BRAM.12 and BRAM.13, sections 44 to 47): a frame sent back as it was read
  changes nothing (five writes); with one cell of a memory on the low side turned over, the cell does not keep it
  (two writes, two memories), and nothing else reads other.
- **The low side, word 4 bit 17 sent as zero** (the experiment BRAM.13m, section 47): six writes of three cells, all
  of memories on the low side, each kept; the bit reads one again at reading C; the frame after is unchanged in every
  one of them.
- **The search's first write** (BRAM.16 run 0, 2026-12-27, `evidence/bram_16_17A6/run00/`): the cell of the low side
  turned over, word 4 bit 16 — the first bit of the gap — sent as one, bit 17 as read. Reading C: the cell not kept;
  bit 16 reads one in the frame written, **and reads one in the frame after it, where it was sent as zero**. The
  prober stopped there (`0xb42`), as it must at a bit no entry names. So one bit of the gap keeps what it is sent
  and is not one frame's alone; and the search as built, which sends each of the thirty-two bits other than it reads
  in turn, cannot be read as it was planned: every write after the first would go out with that bit standing as one.
- **The high side:** no cell of a memory on the high side of a gap has been turned over by any write.

## The question

Whether a cell of the memory on the **high** side keeps a write (a) with every bit of the gap as it reads and (b)
with word 4 bit 17 sent as zero — the two things known of the low side. It is what the two steps after the search
need of the high side (BRAM.17, BRAM.14 made again), and it asks nothing of any bit of the gap that has not been
sent before.

Where the question comes from, and where the evidence does: that a bit which is no cell may stand before a memory's
cells began with a hint from outside this device (the README of BRAM.13m names it; section 47). Where the gap is,
which of its bits reads one, which cell is turned over, and what the run then reads are this device's own, by this
project's programs. No bitstream is looked into and no database is opened; what any bit of the gap *is*, the run does
not say and nobody here looks up.

## What the run does

The search's run of the high side with another write list: the same design (`bram_b`, the memories holding `w0`),
the same cell by the search's own rule, the same frame, the same list of reads (the whole column, 128 frames, before
the writes and after them), the same accesses of the design after each write.

The cell: `RAMB18_X2Y21`, address 935, bit 10 — word 6 bit 31 of the frame `0x00800274`; it holds 0.

| write | the cell | word 4 bit 17 | every other bit of the two frames of the stream |
|---|---|---|---|
| 0 | turned over from what reading B has | as it reads | as reading B has it |
| 1 | turned over from what reading B has | as it reads | as reading B has it |
| 2 | turned over from what reading B has | other than it reads (it reads one: sent as zero) | as reading B has it |
| 3 | turned over from what reading B has | other than it reads | as reading B has it |

Each write turns the cell over from what it then reads: where a write is kept, the next one sends the cell back.
The write block lets one bit of the gap be sent other than it reads — word 4 bit 17 — and no other: bit 16 and the
thirty others go out as reading B has them, in the frame written and in the frame after it.

After each write the prober reads the two frames again (reading C) and holds every bit of them to what was sent,
but for the cell, which the block names so that it is set down as it reads; and the design reads the cell's word
through both of its ports and counts the words that are unlike the content.

## Said before the run

The author's guess, and nothing more than a guess: the bit that reads one stands before the cells of both memories
of its ten words. Then:

- writes 0 and 1 are **not kept**, writes 2 and 3 are **kept**;
- the cell holds 0 again at the end, and the frames after the writes are the frames before them;
- at every write the frame after reads as before, and no bit of the gap reads other than before;
- after each write the design reads the cell as the frames have it.

What else the run may say, and what each would mean:

- **none of the four kept:** word 4 bit 17 alone does not let a cell of the high side keep a write; that memory
  needs something else, which this run does not look for. (The stream of each write is in the result: that bit 17
  went out as zero in writes 2 and 3 is read off it, not assumed.)
- **all four kept:** a cell of the high side needs no bit of the gap sent other than it reads.
- **anything else** (one of a pair kept and the other not): none of these pictures; it is read by hand.
- **the run halts** — a bit that no entry names reads other after a write, or anything else the prober stops at:
  the contract below.

None of these fails the run: which writes were kept is the run's answer, not something it is held to. The judge
fails it where a hold of the stage or of the search does not stand — the lists, the streams, readings A and C, the
design's readings against the frames, the frames of the two states, the registers, the status words.

## What the run cannot show

What any bit of the gap is. Anything of bit 16, or of any bit of the gap but the one that reads one: none of them is
sent other than it reads. Anything of a memory other than the cell's. Why a write was or was not kept. Anything of a
frame outside the column.

## What was built

All of it in this directory; **no file under `host/`, `prober/` or `tests/` is changed**, and the image is the
project's as BRAM.15 built it (`a895b78a…`, the one kept beside the search's run).

- `x16h.py` — the plan: `host/bramp_states.py`'s plan of the search with the experiment's write list in the place of
  the search's (the block by `host/s4_block3.py`); and the judge: the search's (`host/bramp_judge.py`, `search`) held
  to that plan. One line of that judge is taken out by its exact words, where the run is whole: that fewer writes
  were made than the gap has bits. What that judge says of a "place" is set aside under a name of its own; the
  experiment's answer is which of the four writes were kept.
- `make_set.py`, `expected_bram_16h.json` — the set: the search's kept set for the high side
  (`evidence/bram_16_17A6/expected_bram_16_1.json`) with the experiment's lists. Two words of the parameters are
  other (the count of accesses, 1117 → 218; the count of writes, 33 → 4), the list of accesses is the search's with
  the accesses of its writes 4 to 32 taken out, the list of reads is the same, and the block is the experiment's.
- `rehearse.py` — the run on the host twin over the tests' made-up device, and through the run script on the tests'
  pretend board.
- `run_16h.py` — the checks before the run, the run script's dry run, and with `--go` the one run.
- `look.py` — what a stored result says: from its raw words alone, and by the judge.

## How it was checked

- `make_set.py` holds, before it writes: the search's own plan made here is the kept set, list for list; the image
  built here is the image kept beside the search's run, byte for byte; the experiment's plan has the search's cell,
  frame, gap and list of reads; the block read again has one address, one cell, one bit that may be sent other —
  word 4 bit 17, which the table has no cell at and which reads one in the stored frame — and four writes of which
  the last two name it.
- `rehearse.py`, sixteen lines, all as written:
  - on the twin, six devices: the bit that reads one lets both sides be written, with the other bits of the gap
    fixed or keeping what they are sent (the two as said beforehand: not kept, not kept, kept, kept); the high side
    with a bit of its own, or behind two (none kept); no bit needed, or a bit that must be sent as zero and is (all
    kept). Each ends with status 1, every stream is reading B with the cell turned over and — in writes 2 and 3 —
    the one bit sent other, and the judge passes it with the answer the raw words give;
  - three ways it ends early: a bit of the frame after changes with the first write, as on the board on 2026-12-27
    (`0xb42`, one write made, nothing after it); a bit of the frame written changes with the third write (`0xb42`);
    the third transfer ends with an error bit (`0x221`);
  - the judge: the same result held to the search's own plan fails (the block is not the step's); with one more bit
    of the gap sent other in a stream it fails (a stream that is not one a write may be); with the cell as before in
    a reading C where the design read it turned over it fails; with a bit of the frame after read other it fails;
  - the run script on the pretend board with the experiment's set and judge, as `run_16h.py` gives them: a whole run
    as said beforehand, a whole run with every write kept, and a run that halts at the first write.
- `look.py`'s first part, given the stored result of the search's halted run and that run's block, says what was
  found of it by hand: the cell not kept; the gap read `0x00000002`, was sent `0x00000003` and reads `0x00000003`;
  that of the frame after read `0x00000002`, was sent `0x00000002` and reads `0x00000003`.
- `run_16h.py` without `--go`: every check before the run holds, and the run script's dry run lists what would be
  sent — the search's steps with the experiment's three lists.
- **Not done, by the owner's word:** the whole suite, and mutants of anything here. Nothing the project's runs are
  made with was changed, so there is nothing of theirs to judge again; what is here is checked by the rehearsal
  alone. A result of this run enters the plan only through a proposal with the plan's own weight.

## Why the board cannot be damaged by it

- What is written is two frames of block type 1 — the contents of memories — of a design that has no pins
  (`bram_b`), in a device that forgets everything at power-off. The run begins, as every run does, with a reset and
  a whole load of the design.
- Each of the two things sent has been sent to this device before: a frame with one cell turned over and the gap as
  read (BRAM.13, twice), and word 4 bit 17 as zero (BRAM.13m, six times, two of them in this column). The frame
  `0x00800274` itself was written once, by the search's first write. What is new is which cell is turned over: one
  bit of a memory's content.
- The bit that halted the search — word 4 bit 16 — is not sent other than it reads, nor is any other bit of the gap
  but the one named. The board was switched off and on after the halt (the look below), so that bit reads zero again
  after the load, as in every frame ever stored; were it otherwise, readings A and B would show it before anything
  is sent, and the judge holds the frames before the writes to the stored ones.
- The prober's own gates stand as in every write of the project: IDCODE, CTL0 and COR1 held before a stream is
  built; the stream built from reading B; reading C held to what was sent in every bit of both frames but the one
  the block names; the first difference ends the run with nothing written after it.

## The run, and when it stops

- One run, by `run_16h.py --go`, and no other: a run directory that is there ends it. Before it: the tree clean,
  `lsusb` with the CH340 and no device of `0403:`, the image, the set and the rehearsal as above, a U-Boot `reset`
  and a fresh prompt.
- The result is stored as it came and committed on the branch before anything of it is read beyond the script's own
  lines.
- **If the run halts, or the board starts again, or no result is stored:** nothing more is sent, there is no second
  try, nothing is written back, and the board is switched off and on by the owner before anything else. The run
  for bit 16 alone is then not made before the owner has seen what this one said.

## The look at the board before the run (2026-12-27, 17:35 UTC)

Read only, after the owner said the board had been switched off and on; the CH340 alone attached, no reset, nothing
loaded, nothing written (`look_after_power_cycle_console.log`): U-Boot answers (`2026.04-rc5-dirty`, the card's);
`md.l f800700c 1` reads `a802000b` — no design is loaded, as after a power-on and unlike the `50033004` the search's
run left; `fatsize mmc 0:1 bram_b.bit` gives `1fcc16`, the design's 2,083,862 bytes.

## What the run said

Written after the run. Board `17A6`, 2026-12-27, on the owner's word for this run ("可以上板跑第 1 輪"): the
script's checks and the reset from 17:56:39 UTC, the run from 17:56:53, all of it ended by 17:59:25 UTC. One run,
and it went through: status 1, 118 records, no
anomaly; the run script ended with code 0 and its judge — the search's, held to the experiment's plan — says PASS
with no problem. The result is 57,142 words (`run00/result.bin`, sha256 `e834ad0c…`), the board's checksum of it and
the host's the same (`6c3b3564`), the card's copy written and read back. It was committed as it came (`ca93efb`)
before anything of it was read beyond the script's own lines. The run's record names the stage `bram_16_1`: that is
the set in whose place the experiment's was run (`run_16h.py`), not a run of the search.

**As said beforehand, in every point.**

| write | word 4, word 6 as reading B had them | as sent | as reading C has them | the cell | the design after it: port A, port B, words unlike the content |
|---|---|---|---|---|---|
| 0 | `000271f8` `3c05e7cb` | `000271f8` `bc05e7cb` | `000271f8` `3c05e7cb` | **not kept** | 0, 0, 0 |
| 1 | `000271f8` `3c05e7cb` | `000271f8` `bc05e7cb` | `000271f8` `3c05e7cb` | **not kept** | 0, 0, 0 |
| 2 | `000271f8` `3c05e7cb` | `000071f8` `bc05e7cb` | `000271f8` `bc05e7cb` | **kept** | 1, 1, 1 |
| 3 | `000271f8` `bc05e7cb` | `000071f8` `3c05e7cb` | `000271f8` `3c05e7cb` | **kept** | 0, 0, 0 |

From the raw words (`look.out`, its first part) and, apart from them, by the judge (`run00/verdict.json`):

- Every stream is reading B with the cell turned over and, in writes 2 and 3, word 4 bit 17 as zero; nothing else of
  the two frames went out other than it was read.
- Reading C is what was sent in every bit of both frames, but for: the cell in writes 0 and 1, which reads as
  before; and word 4 bit 17 in writes 2 and 3, which reads one again although it was sent as zero.
- The frame after reads at every reading C as it read before (its word 4: `0002f29a` throughout). No bit of the gap
  reads other after any write: the gap reads `0x00000002` before and after each of them, in both frames.
- The design agrees with the frames after every write: it reads the cell through both of its ports as 0, 0, 1, 0,
  and its check of every word counts 0, 0, 1, 0 words unlike the content.
- The two states: 128 frames each; after the writes no bit of any of them reads other than before, and both are the
  frames the read side stored (BRAM.6), bit for bit. The gap of every stretch of every frame reads `0x00000002` in
  both.
- The transfers ended as every transfer that took: no error bit, 37, 37, 37 and 38 polls, INT_STS `50033004` before
  and after each; STAT `0x46107ffc` at all six of its readings; no edge of INIT; bit 5 as the map of the check bits
  says of the frames each record read (98 records). The board ended at its prompt, INT_STS `50033004`: nothing
  halted, and nothing needs to be switched off for this run.

**What it says, with what was known.** A cell of the memory on the high side of a gap does not keep a write when the
frame is sent with the gap as it reads, and keeps it when word 4 bit 17 — the one bit of the gap that reads one — is
sent as zero: the same as BRAM.13 and BRAM.13m showed of memories on the low side. So that one bit stands before the
cells of both memories of its ten words; a write needs nothing else of the gap sent other than it reads. It is also
the first write the image of BRAM.15 has had kept on the board: its block of the third form sent a bit other than
it read, and the device took the frame.

**What it does not say.** It is one cell, of one memory, in one frame: nothing of the other nine stretches of a
frame for the high side, nor of another column, nor of the other value of the address's bit 22 — for the low side
BRAM.13m had three columns and both values. Whether, with the bit as zero, every cell of both memories in the frame
is written or only those that change: the cells of the low side went out as they read, and read the same after.
Nothing of word 4 bit 16, which halted the search: it was sent as it reads throughout, and read zero throughout.
What the bit is, nobody here has looked up.

**Where it came from.** The question — may a bit that is no cell stand before a memory's cells — began with a hint
from outside the device (BRAM.13m's README; docs/bram_plan.md, section 47). Where the gap is, which of its bits
reads one, the cell, and every word above are this device's, read by this project's programs. No bitstream was
looked into and no database was opened.

**What is next** is the owner's to say: the run for word 4 bit 16 alone, on a word of its own; and how this result
enters the plan — it was reached the light way, and the two steps after the search (BRAM.17, BRAM.14 made again)
would take the place of each side from it only through a proposal with the plan's own weight.
