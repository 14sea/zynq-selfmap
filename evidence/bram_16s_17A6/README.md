# BRAM.16s — one run: the bit that halted the search, sent other than it reads by itself (2026-12-27)

**Not a step of the plan.** The second of the two runs the owner named on 2026-12-27 after the search of BRAM.16
halted at its first write: first the high side with what has been sent before (`evidence/bram_16h_17A6/`, run the
same day), then this. The light way of the experiment of 2026-12-26: on the branch `exp/bram-gap`, without the whole
suite and without the mutants; nothing of it is in the image, the sets or the tests the project's runs are made
with. The run on the board waits for a word of its own.

Everything above the line `## What the run said` was written before the run.

## What is known

- **The search's first write** (BRAM.16 run 0, `evidence/bram_16_17A6/run00/`): the frame `0x00800274` sent with a
  cell of the low side turned over and word 4 bit 16 — the first of the thirty-two bits of the gap — as one. Reading
  C: the cell not kept; bit 16 reads one in the frame written, **and one in the frame after, where the stream had it
  as zero**. Nothing else of the two frames read other. The prober stopped there, as it must; nothing was read of
  any other frame, and the design was not asked anything after the write. The board stood so while that run's
  result was pulled (it ended at 16:51:40 UTC, the console answering throughout) and until the owner switched it
  off, at a time that is not recorded; it came up as ever.
- **Everything else ever read of that bit:** zero — in every stored frame of block type 1, in each of its ten
  stretches, with either content (12,800 places with each), and at all four writes of BRAM.16h, which sent it as it
  reads.
- **BRAM.16h** (the same day): with word 4 bit 17 sent as zero a cell of either memory of the ten words keeps a
  write. The two steps after the search need nothing more of the gap; what bit 16 is, they do not need. This run is
  for the halt itself: what was seen once, of two frames, with a cell turned over in the same stream.

## The question

What the bit is the device's to say; the run asks three things of it, none of which the halted run could:

1. **How far it reaches.** After it is sent as one in one frame: in which frames, and at which places, does
   anything read other than before?
2. **Whether it goes back.** Sent as zero again by the same kind of write: does every frame read as before?
3. **Whether the memories notice.** While it stands as one: does the design read every word of every memory as the
   content has it?

Where the question comes from, and where the evidence does: both from this device — the search's own halted run.
No bitstream is looked into, no database is opened, and nothing is looked up of what such a bit is.

## What the run does

Under the design `bram_b`, the memories holding `w0`. Two writes of the frame `0x00800274`; **no cell is turned
over**, and no bit of the gap but the first can go out other than it reads.

| write | word 4 bit 16 of the frame written | the same place of the frame after | every other bit of the two frames |
|---|---|---|---|
| 0 | other than it reads (it reads zero: sent as one) | as it reads | as reading B has it |
| 1 | other than it reads (if it then reads one: sent as zero) | as it reads | as reading B has it |

The same place of the frame after is *named* in the block: it goes out as reading B has it, and reading C sets down
what it reads without holding it — so what happened on 2026-12-27 does not stop this run. Every other bit of both
frames is held at reading C to what was sent, as in every write.

Three states — before any write, after write 0, after write 1. In each:

- the design reads a word of each of the two memories of the gap through both of its ports, and checks every word
  of every memory through both ports against the content;
- 512 frames are read, four of the six columns of block type 1 that hold cells, whole: the column written
  (`0x00800200`), the same column of the other half of the device (`0x00c00200`), and the two other columns of the
  half written (`0x00800100`, `0x00800180`). The result's area holds no more: the two columns left out are
  `0x00c00100` and `0x00c00180`.

A write sends a bit *other than it reads*, not a value: if write 0 should leave the bit as zero, write 1 sends it as
one a second time. And if the frame after reads one when write 1 is made, the second frame of that stream carries
the bit as one, as read — the block's rules let one place be of one kind only, so the run cannot send it as zero
there. Both are set down in what the run cannot show.

## Said before the run

Each of these is the author's guess. Only the first has been seen.

1. Reading C of write 0: the bit reads one in the frame written and one in the frame after — as on 2026-12-27.
2. In the state after write 0: the bit reads one at word 4 bit 16 of **every one of the 128 frames of the column
   written**, and nothing else reads other — no other place, no frame of another column. (The guess behind it: the
   place is not a frame's but one thing of the ten words for the whole column, read wherever a frame of the column
   is read. It is the weakest of the four.)
3. Reading C of write 1: the bit reads zero in both frames; in the state after it every frame read is as stored.
4. In all three states the design reads every word as the content has it.

What else the run may say, and what each would mean:

- **the bit reads one in the two frames only, or in some of the column:** it is shared by few frames; which, the
  state shows.
- **something reads other at another place, or in another column:** wider than guessed; it is read by hand.
- **after write 1 the frame written reads zero and the frame after one:** the run cannot tell a bit of the frame
  after's own from the second frame of the stream having been taken, which carried it as one.
- **after write 1 both read one:** such a write does not send it back.
- **the design reads a word other than the content while the bit stands:** the bit does something to a memory;
  which reading, in which state, is set down.
- **the run halts** — a bit that no entry names reads other after a write, or anything else the prober stops at:
  the contract below.

None of these fails the run: they are its answer. The judge fails it where a hold does not stand — the lists, the
streams, readings A and C, the frames *before any write* against the stored ones, the registers, the status words.

## What the run cannot show

What the bit is. Anything of the two columns it does not read, or of any frame of another block type. Whether the
second frame of a stream is written. Whether a cell keeps a write while the bit stands as one: none is turned over.
Anything of the other thirty bits of the gap that read zero. Why.

## What was built

All of it in this directory; **no file under `host/`, `prober/` or `tests/` is changed**, and the image is the
project's as BRAM.15 built it (`a895b78a…`).

- `x16s.py` — the plan (the search's frame and gap by the search's own rule; the block by `host/s4_block3.py`; the
  list of accesses built as `host/bramp_states.py` builds its own, for three states and no cell) and the
  experiment's part of the judge: the stage's judge (`host/s4_judge.py`) holds the lists, the block, every stream
  and every reading; `rest` holds the run to the plan and the frames before any write to the stored ones, and sets
  down the answer.
- `set_16s.py`, `expected_bram_16s.json` — the set: the envelope of the search's kept set for the low side
  (`evidence/bram_16_17A6/expected_bram_16_0.json`) with the experiment's lists; four words of the parameters are
  other (3 states, 172 reads, 216 accesses, 2 writes).
- `rehearse_16s.py`, `run_16s.py`, `look_16s.py` — as their likes of BRAM.16h; `look_16s.py` uses that
  experiment's `look.py` for how a result's words are laid out.

## How it was checked

- `set_16s.py` holds, before it writes: the search's own plan made here is the kept set, list for list; the image
  built here is the image kept beside the search's run; the bit is the one the search's first write sent other than
  it read; the table has no cell at it nor at the same place of the frame after, and both read zero in the stored
  frames; the block read again has one address, no cell, that bit as the one that may be sent other, the same place
  of the frame after named, and two writes naming both.
- `rehearse_16s.py`, fourteen lines, all as written:
  - on the twin: the bit keeping in its own frame what it is sent (one, then zero again; one frame of the state
    between reads other), and the bit reading zero whatever it is sent — each a whole run the judge passes with the
    answer the raw words give; a bit no entry names changing with the first write, or with the second (`0xb42`); a
    transfer ending with an error bit (`0x221`);
  - **what the twin cannot do** — a bit that is more than one frame's — put into the words of a whole result
    afterwards: the bit of the frame after reading one at reading C of write 0, the bit as one in every frame of the
    column in the state between, and back at the end: the judge passes it and says "as said beforehand"; the same
    with the bit not going back: the judge passes it and says so;
  - the judge: the same result held to the search's plan fails; with another bit of the gap sent other in a stream
    it fails (a stream that is not one a write may be); with the bit as one in a frame before any write it fails;
    with a bit no entry names read other at a reading C it fails;
  - the run script on the pretend board with the experiment's set and judge, as `run_16s.py` gives them: two whole
    runs and one that halts at the first write.
- `look_16s.py`'s first part, given the stored result of the search's halted run and that run's block, says of the
  bit what was found by hand: read `[0, 0]` in the two frames, sent `[1, 0]`, reads `[1, 1]`. Given the stored run of
  BRAM.16h: the bit reads `[0, 0]` after each of its four writes.
- `run_16s.py` without `--go`: every check before the run holds, and the run script's dry run lists what would be
  sent.
- **Not done, by the owner's word:** the whole suite, and mutants of anything here. And the limit said above: what
  the device does with this bit, no model here has; the rehearsal says what the image, the lists and the judge do.

## Why the board cannot be damaged by it

- What is written is a frame of block type 1 — where the contents of memories lie — of a design that has no pins
  (`bram_b`), in a device that forgets everything at power-off. The run begins with a reset and a whole load of the
  design.
- The bit has been sent as one to this device before, in this frame (the search's first write). It then stood as
  one, in two frames at least, while that run's result was pulled and until the board was switched off — how long,
  is not recorded — and the board came up as ever (the look of 17:35 UTC and the whole run of BRAM.16h after it).
  What the design did meanwhile was not asked.
- Write 0 sends less than that write did: the same bit, and no cell turned over. Write 1 is new in one thing: the
  frame written goes out with the bit as zero while the second frame of the stream may carry it as one, as read.
  It is the same bit, of the same block type.
- No other bit of the gap can go out other than it reads; the prober's gates stand as in every write (IDCODE, CTL0
  and COR1 held before a stream is built; the stream built from reading B; reading C held; the first difference at
  a bit no entry names ends the run with nothing written after it).
- **After the run the board is switched off and on by the owner whatever it said**, before anything else is run on
  it: what the bit leaves in the device is what the run asks, and no later run is to start from it.

## The run, and when it stops

- One run, by `run_16s.py --go`, and no other: a run directory that is there ends it. Before it: the tree clean,
  `lsusb` with the CH340 and no device of `0403:`, the image, the set and the rehearsal as above, a U-Boot `reset`
  and a fresh prompt. The result is 258,738 words where the run is whole — some minutes of console.
- The result is stored as it came and committed on the branch before anything of it is read beyond the script's own
  lines.
- **If the run halts, or the board starts again, or no result is stored:** nothing more is sent, there is no second
  try, nothing is written back.
- **In every case** the board is switched off and on by the owner before anything else.

## What the run said

Written after the run. Board `17A6`, 2026-12-27, on the owner's word for this run ("可以上板跑第 2 輪"): the
script's checks and the reset from 18:14:25 UTC, the run from 18:14:37, all of it ended by 18:22:35 UTC. One run,
and it went through: status 1, 538 records, no anomaly; the run script ended with code 0 and its judge — the
stage's, with the experiment's part — says PASS with no problem. The result is 258,738 words (`run00/result.bin`,
sha256 `4049330d…`), the board's checksum of it and the host's the same (`601fcc64`), the card's copy written and
read back. It was committed as it came (`1694ef2`) before anything of it was read beyond the script's own lines.
The run's record names the stage `bram_16_0`: that is the set in whose place the experiment's was run
(`run_16s.py`), not a run of the search.

**As said beforehand, in every point** — the second, which was the weakest, with the others.

| write | word 4 of the frame written, and of the frame after, as reading B had them | as sent | as reading C has them |
|---|---|---|---|
| 0 | `000271f8` `0002f29a` | `000371f8` `0002f29a` | `000371f8` `0003f29a` |
| 1 | `000371f8` `0003f29a` | `000271f8` `0003f29a` | `000271f8` `0002f29a` |

| state | frames read | bits that read other than the stored frames | where |
|---|---|---|---|
| before any write | 512 | 0 | |
| after write 0 | 512 | 128 | word 4 bit 16 of each of the 128 frames `0x00800200` to `0x0080027f`; nothing else |
| after write 1 | 512 | 0 | |

From the raw words (`look.out`, its first part) and, apart from them, by the judge (`run00/verdict.json`):

- Each stream is reading B with word 4 bit 16 of the frame written sent other than it read; nothing else of the two
  frames went out other than it was read. Reading B was reading A both times.
- Reading C is what was sent in every bit of both frames but one: word 4 bit 16 of the frame after — the place the
  block names. After write 0 it reads one where the stream had zero; after write 1 it reads zero where the stream
  had one. **Both times the frame after reads, at that place, what the frame written was sent as, and not what it
  was itself sent as.**
- The state after write 0: the bit reads one in every frame of the column written, at that one place. No other
  bit of those 128 frames reads other — not in the nine other stretches of ten words either — and no bit of the 384
  frames of the three other columns (`0x00c00200`, `0x00800100`, `0x00800180`).
- The state before any write and the state after write 1 are the frames the read side stored (BRAM.6), bit for bit.
- The design read as the content has it in all three states: 59 readings held to the content, none unlike it.
  While the bit stood as one: a word of each of the two memories of the gap through both ports, the count of words
  unlike the content (0), and — before the 512 frames were read and again after them — the check of every word of
  every memory through both ports (signatures `329b78ee` and `978a2eef`, no word unlike the content). The design's
  record of outputs that moved after a write is of the kind it was after the writes of BRAM.16h; it is set down
  and not judged.
- The transfers ended as every transfer that took: no error bit, 37 polls each, INT_STS `50033004` before and
  after; STAT `0x46107ffc` at all four of its readings; IDCODE, CTL0, COR0 and COR1 the same at the beginning and
  the end; no edge of INIT; bit 5 as the map of the check bits says of the frames each record read (522 records).
  The board ended at its prompt, INT_STS `50033004`: nothing halted.

**What it says, with what was known.**

- *The halt of the search was no chance.* Sent as one in one frame, the bit reads one in the frame after as well:
  the same on 2026-12-27 with a cell turned over in the stream, and here with none. A write that sends this bit
  other than it reads stops the prober unless the same place of the frame after is named; the search as built
  would halt at its first write again.
- *The bit is not one frame's.* One write of one frame turned it in all 128 frames of the column — at one place,
  in one stretch of ten words, and nowhere else that was read — and one write of one frame turned it back in all
  of them. It keeps what it is sent, which word 4 bit 17 beside it does not (sent as zero in BRAM.13m and
  BRAM.16h, that one read one again each time).
- *The memories did not show it.* With the bit as one the design read every word of every memory as the content,
  through both ports.
- *What the frame after carried at that place did not count,* either way. That is what a second frame that is not
  written would give — S4 found it not written in block type 0, at the one place asked — and also what one thing
  for the whole column, taking its value from the first frame of a stream, would give. The run does not tell
  these apart. It does rule out that the frame after had the bit from the stream's second frame: at write 0 that
  frame carried zero.

**What it does not say.** What the bit is, or what it does: nothing the design's reading saw. Whether a cell
keeps a write while it stands as one — at the search's first write it was sent as one and the cell was not kept,
but word 4 bit 17 went out as one there, which by itself accounts for that. Whether the design can write a memory
while it stands as one: the design was asked only to read. Anything of the two columns the run did not read, of
frames of another block type, of the like bit of another stretch or another column, or of the other thirty bits of
the gap that read zero. Whether the second frame of a stream is written.

**Where it came from.** The question is this device's: the search's own halted run of 2026-12-27. (That there
was a search at all goes back to the hint from outside the device that BRAM.13m's README and docs/bram_plan.md,
section 47, set down.) The bit's place, the column, and every word above are this device's, read by this
project's programs. No bitstream was looked into, no database was opened, and nothing was looked up of what such
a bit is.

**After the run** the board is switched off and on by the owner before anything else is run on it, as said above:
the last state read every frame as stored, and the rule stands whatever was read.

**What is next** is the owner's to say. Both runs were made the light way; what they found — a cell of either
memory keeps a write with word 4 bit 17 sent as zero, and word 4 bit 16 is a thing of the whole column that a
write of one frame turns — enters the plan only through a proposal with the plan's own weight: the record of the
halt and of these two runs in docs/bram_plan.md, and what becomes of the search, whose first write would halt
again and whose other writes send thirty more bits of the gap of which nothing is known.
