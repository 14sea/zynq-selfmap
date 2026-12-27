# BRAM.16r — the search made again, the light way: two runs, one for a side (2026-12-27)

**Not a step of the plan.** The proposal is docs/bram_plan.md, section 57, and the owner's decisions on it section 58
(both on `main`, commits `848d685` and `4c967c3`; this branch does not carry them). Made as the two runs of the same
day were (`evidence/bram_16h_17A6/`, `evidence/bram_16s_17A6/`): on the branch `exp/bram-gap`, without the whole
suite and without the mutants; nothing of it is in the image, the sets or the tests the project's runs are made with.
BRAM.16's chain stays halted. **Each of the two runs on the board waits for a word of its own.**

Everything above the line `## What the runs said` was written before the first run.

## What is known

Under the design `bram_b`, the memories holding `w0`, in the frame `0x00800274` of block type 1. Between the cells of
the memory on the low side (`RAMB18_X2Y20`) and those of the memory on the high side (`RAMB18_X2Y21`) lie thirty-two
bits that are no cell: word 4 bits 16 to 31 and word 5 bits 0 to 15 — numbered 0 to 31 here, as the search numbers
them. In each of the 768 stored frames of the six columns that hold cells, number 1 (word 4 bit 17) reads one and
the other thirty-one read zero.

- **Number 1, word 4 bit 17.** A write that turns a cell over is kept only if this bit is sent as zero: of the low
  side in BRAM.13 (as read: not kept) and BRAM.13m (as zero: kept, six times of six); of the high side in BRAM.16h
  (as read: not kept, twice; as zero: kept, twice). It reads one again after every such write.
- **Number 0, word 4 bit 16.** Sent as one in one frame it reads one in all 128 frames of the column, and in the
  frame after it reads what the frame written was sent as; sent as zero by a second write it reads zero in all of
  them again; the design read every word of every memory as loaded while it stood as one (BRAM.16s). The search as
  built sent it first, with a cell turned over: the cell was not kept, and the prober stopped at the bit of the frame
  after, which no entry named (BRAM.16 run 0).
- **Numbers 2 to 31.** Nothing but that they read zero in every stored frame. None has been sent other than it
  reads.

So the place of a memory is known for both sides — but from two bits that were pointed at, not from the device being
asked of all thirty-two.

## The question

What the search of BRAM.16 was built to ask and could not (docs/bram_plan.md, sections 47.6, 48.1 and 56.6): **of
the thirty-two bits between the cells of two memories, which — sent other than it reads, alone — lets a cell keep a
write?** Asked of each of the thirty-two in turn, for a cell of each side. And of each bit, beside that: does it
keep what it is sent, does the same place of the frame after read otherwise, does it go back.

Where the question comes from: the search itself goes back to a hint from outside the device (BRAM.13m's README;
docs/bram_plan.md, section 47); that it must be made again, and how, comes from this device — the halted run and the
two runs after it. Where the evidence will come from: this device alone. No bitstream is looked into, no database is
opened, and nothing is looked up of what any of these bits is.

## What a run does

One run for a side. The cell is the search's for that side: word 0 bit 3 for the low side, word 6 bit 31 for the
high side; each reads zero in the stored frame. Sixty-five writes of the frame `0x00800274`, each a stream of that
frame and the frame after it, built from reading B:

| writes | called | the cell | the bit of the gap | the same place of the frame after | every other bit of the two frames |
|---|---|---|---|---|---|
| 0, 2, 4, … 62 | "asked", bit 0, 1, 2, … 31 | turned over from what it reads | other than it reads | as it reads | as reading B has it |
| 1, 3, 5, … 63 | "sent back", the same bit | as it reads | other than it reads | as it reads | as reading B has it |
| 64 | the last | turned over from what it reads | number 1 other than it reads (as zero) | as it reads | as reading B has it |

- The bit of the gap, the same place of the frame after and — where the write turns it over — the cell are *named*
  in the block: reading C sets down what each reads and does not hold it. Every other bit of both frames is held at
  reading C to what was sent, as in every write: the first that reads otherwise ends the run.
- **A write sends a bit other than reading B has it, not a value.** A bit that keeps what it is sent goes out as
  one and then as zero. A bit that reads after its first write as it read before — as number 1 does — goes out the
  same way twice: for number 1, as zero twice, the second time with no cell turned over.
- **The two bits that have been asked before come first**, so a run shows what is known before it sends anything
  new; write 0 of the low side is, bit for bit, the stream of the search's first write. **The last write is one
  that is kept**, as write 2 is: thirty answers lie between two writes that are kept.
- A cell that keeps a write stands turned over from there on; each later write that turns it over turns it from
  what it reads. If things are as said below, the cell stands turned over from write 2 to write 63, and the last
  write puts it back.
- After every write the design reads the cell's word through both of its ports and counts the words of all its
  memories that are unlike the content. After a write none of these readings is compared by the prober: they are
  set down.
- Three states: before any write; after writes 0 to 3; after writes 4 to 64. In each the column written is read
  whole — 43 reads, the 128 frames `0x00800200` to `0x0080027f` — and the design checks every word of every memory
  through both ports, before the frames and after them.

The lists: 2,151 entries of accesses (2,081 of them logged), a block of 405 words, 466 records, 227,922 words of
result — its area holds 262,144. Three words of the block of parameters are other than in the search's kept set for
the side: 3 states, 2,151 accesses, 65 writes.

## Said before the runs

Each of these is the author's guess; they are in each set (`said_beforehand`) and the judge says whether a run is
as said. For both sides alike:

1. The cell keeps write 2 (number 1 sent as zero) and write 64, and no other of the thirty-three that turn it over.
   At the end it is as stored.
2. Number 0 reads one in the frame written and in the frame after once it is asked, and zero in both once it is
   sent back. Number 1 reads one in both after each of its writes.
3. Of numbers 2 to 31 nothing is said of what each reads once it is asked. It is said, weakly: each reads zero
   again in both frames once it is sent back; none halts the run; no reading of the design is other than the frames
   say.
4. In the state after writes 0 to 3 the column is as stored but for the cell, which stands turned over. In the
   last state it is as stored, bit for bit.

What else a run may say, and what each would mean:

- **A cell keeps a write with another bit sent other, alone.** Then more than one bit, alone, lets that memory take
  a frame — or that bit does it by another way. The cell's turns are followed write by write; where it ends is set
  down. The judge gives a "place" in the form of the search's product only where every bit was asked and counted
  and exactly one was kept.
- **Write 2 or write 64 is not kept.** Against BRAM.13m or BRAM.16h. It is read by hand.
- **One of the thirty reads one after it is asked — in the frame written only, or in the frame after as well.** It
  keeps what it is sent; in the second case it is, like number 0, not its frame's alone. Reads zero: like number 1
  it reads the same whatever it is sent, or it is not written.
- **A bit does not go back** — after its second write it does not read as stored. The prober cannot stop at that;
  every write after it finds the gap other than stored. **Such writes are not counted** (below).
- **The design reads a word otherwise than the frames say after some write.** The bit sent other does something to
  a memory, or to how it is read. Which reading, after which write, is set down.
- **A state's frames are other than stored at a place beside the cell.** A bit that reached further than the two
  frames a write reads back, and did not go back there. Where, and in which frames, is set down.
- **The run halts**: a bit that no entry names reads other than it was sent after a write; reading B is not
  reading A; a transfer ends with an error bit; STAT or a register is not as it was. The write at which it halts
  says which bit was out.

None of these fails a run but the last: they are its answer. The judge fails a run where a hold does not stand —
below.

## Which writes count

The prober holds a bit of the gap to no value: a bit left other than stored goes out, as read, in every write after
it. So (docs/bram_plan.md, section 57.3, and the owner's decision, section 58): **a write that turns the cell over
is counted as an answer only if its reading B had all thirty-two bits of the gap as the stored frames have them, in
the frame written and in the frame after — and every such write before it had.** What is done about the bits whose
writes are not counted is the owner's to say; a run is not made again without a word.

## What a run cannot show

What any of the thirty-two bits is. How far a bit reaches beyond the frame written and the frame after: the column
is read at three points of a run, not after each write, and no other column is read. Anything of two bits of the
gap sent other together. Whether a cell keeps a write, or the design can write a memory, while a bit stands other
than it read — but for the one write that asks it. Whether the second frame of a stream is written. Anything of
another column, another block type, or another of the ten stretches of a frame. And that the programs here are
right as a step's are: they are checked as said below and no further.

## What was built

All of it in this directory; **no file under `host/`, `prober/` or `tests/` is changed**, and the image is the
project's as BRAM.15 built it (`a895b78a…`, the one kept beside the search's run).

- `x16r.py` — the plan of a side (the search's frame, cell and gap by the search's own rule; the block by
  `host/s4_block3.py`; the list of accesses as `host/bramp_states.py` builds the search's, with the writes shared
  out over three states) and the experiment's part of the judge. The stage's judge (`host/s4_judge.py`) holds the
  lists, the block, every stream and every reading. The part here fails a run where: it is not the plan made here;
  reading A of a write is not what reading C of the write before left, in either frame; the cell does not read
  before a write as the writes before left it; a frame before any write is not the stored one; the cell in a later
  state's frame is not as the writes left it; a reading of the design before any write is not as the content has
  it; the registers, an edge of INIT, the design's counter. Everything else it sets down: write by write, bit by
  bit, state by state, and together as the answer beside what was said beforehand.
- `set_16r.py`, `expected_bram_16r_low.json`, `expected_bram_16r_high.json` — the sets: the envelope of the search's
  kept set for the side (`evidence/bram_16_17A6/expected_bram_16_0.json`, `_1`) with the experiment's lists.
- `rehearse_16r.py` — the rehearsal on the twin and the pretend board.
- `run_16r.py` — `run_16r.py low` or `high`: the checks and a dry run; with `--go`, the run.
- `look_16r.py` — what a stored result says: from its raw words alone, and by the judge; it uses
  `evidence/bram_16h_17A6/look.py` for how a result's words are laid out.

## How it was checked

- `set_16r.py` holds, for each side, before it writes: the search's own plan made here is the kept set, list for
  list; the image built here is the image kept beside the search's run; the experiment's frame, cell, gap and list
  of reads are the search's; **the list of accesses the experiment makes, asked for the search's two states, is the
  search's own, entry for entry**; the gap is of thirty-two bits of which the second alone reads one, in the stored
  frame and in the frame after, and the table has a cell at none of them in either frame; the block read again has
  one address, the cell as the one bit that may be turned over, the bits of the gap of the frame written as the
  only bits that may be sent other than they read, and the sixty-five writes of the table above, each naming what
  the table says; the frames read are the column written, whole; the states are three with no write, four and
  sixty-one.
- `rehearse_16r.py`, twenty-three lines, all as written:
  - on the twin, over the made-up device of the tests (a gap of thirty-two bits of which the sixth reads one, asked
    second): seven whole runs, each passed by the judge with the answer the raw words give — the device as the
    board showed it, for each side; every bit of the gap reading the same whatever it is sent; the high side's
    memory behind another bit (kept with that one, the last write not kept, the cell left turned over); behind two
    bits (kept with none); no bit needed (all thirty-three kept); kept unless one bit is sent other — and four that
    halt: a bit no entry names changing with the first write, with the sixth, with the last (`0xb42`), and a
    transfer ending with an error bit (`0x221`);
  - **what the twin cannot do**, put into the words of a whole result afterwards: the first bit of the gap reading
    one in the frame after once it is asked and zero once it is sent back — the judge passes it and says "as said
    beforehand"; a bit that does not go back — the judge passes it, names the bit, counts none of the twenty-one
    writes that ask after it nor the last, and gives no place;
  - the judge: the same result held to the search's plan fails; held to the plan of the other side it fails; with
    another bit of the gap sent other in a stream it fails; with a bit of the gap as one in a frame before any write
    it fails; with a bit no entry names read other at a reading C it fails; with a frame other at a reading A than
    the write before left it, it fails; with the cell as stored in the state in which the writes left it turned
    over, it fails;
  - the run script on the pretend board with the experiment's set and judge, as `run_16r.py` gives them: a whole run
    of each side and one that halts at its third write.
- `look_16r.py`'s first part, given the stored result of the search's halted run and that run's block, says what was
  found by hand: write 0, the cell not kept; the bit read `[0, 0]` in the two frames, was sent `[1, 0]`, reads
  `[1, 1]`. Its lines for a whole run and for a halted one are made in the rehearsal.
- The plan the judge makes from what the run script gives it — the design's record, the census, the table, the
  stored frames — is the set's, list for list, for both sides.
- `run_16r.py low` and `run_16r.py high` without `--go`: every check before a run holds, and the run script's dry
  run lists what would be sent (57 steps).
- By the design's counter in the stored runs of BRAM.16h and BRAM.16s a write takes about 1.5 million counts and a
  state's frames with their checks about 15 million: some 150 million for a run, about three seconds at the 50 MHz
  the design's clock is set to. The run script waits sixty for the prober.
- **Not done, by the owner's word:** the whole suite, and mutants of anything here. And the limit said above: the
  twin has no bit that is more than one frame's and none that does not go back; what the device does with the
  thirty bits, no model here has. The rehearsal says what the image, the lists and the judge do.

## Why the board cannot be damaged by it, and what is new

- What is written is a frame of block type 1 — where the contents of memories lie — of a design that has no pin of
  the device (`bram_b`), in a device that forgets everything at power-off. A run begins with a reset and a whole
  load of the design.
- **Sent before:** number 0 as one — with a cell of the low side turned over (the search's first write) and with
  none (BRAM.16s) — and back; number 1 as zero with a cell turned over, of either side (BRAM.13m, BRAM.16h). New in
  the first four writes and the last: number 1 as zero with no cell turned over (write 3); and, in the run of the
  high side, number 0 as one together with a cell of that side turned over (write 0).
- **Never sent: numbers 2 to 31, each as one** — one at a time, each for the time of two writes and the design's
  readings between them; a bit that does not keep it goes out as one twice. Docs/bram_plan.md, section 48.2, set
  out the bound and the owner agreed it (section 49): frames of block type 1 only, between the cells of two
  memories of a design without pins; nothing that stays when the power goes; the worst that is expected is a memory
  with other contents or a configuration port that stops answering, and the board switched off and on.
- What BRAM.16s adds: such a bit can be its column's and not its frame's, so what it reaches is not bounded by the
  two frames a write reads back. The one bit of that kind asked so far did nothing the design's readings saw, and
  went back. Here each bit is sent back before the next is asked — the search as built did not do that — unless
  the run halts between the two writes, and then it stands as it was sent until the power goes.
- The prober's gates stand as in every write: IDCODE, CTL0 and COR1 held before a stream is built; the stream built
  from reading B; reading C held; the first difference at a bit no entry names ends the run with nothing written
  after it.
- **After each run the board is switched off and on by the owner whatever the run said**, before anything else is
  run on it.

## The runs, and when one stops

- The low side first: `run_16r.py low --go`. Then, on a word of its own, after the first is stored, committed as it
  came and read, and the board has been switched off and on: `run_16r.py high --go`. One run for a side and no
  other: a run directory that is there ends it.
- Before a run: the tree clean, `lsusb` with the CH340 and no device of `0403:`, the image, the set and the
  rehearsal as above, a U-Boot `reset` and a fresh prompt. The result is 227,922 words where the run is whole — some
  minutes of console.
- The result is stored as it came and committed on the branch before anything of it is read beyond the script's own
  lines.
- **If a run halts, or the board starts again, or no result is stored:** nothing more is sent, there is no second
  try, nothing is written back. What is done about the bits the run left is the owner's to say.
- **In every case** the board is switched off and on by the owner before anything else.

## What the runs said

### The low side

Written after the run. Board `17A6`, 2026-12-27, on the owner's word for this run and no other ("可以上板跑低側"):
the script's checks and the reset from 19:44:45 UTC, the run from 19:45:04, all of it ended by 19:52:12 UTC. One
run, and it went through: status 1, 466 records, no anomaly; the run script ended with code 0 and its judge — the
stage's, with the experiment's part — says PASS with no problem. The result is 227,922 words
(`run_low/result.bin`, sha256 `abd91d3a…`), the board's checksum of it and the host's the same (`8ae8e4da`), the
card's copy written and read back. It was committed as it came (`e9359a6`) before anything of it was read beyond
the script's own lines. The run's record names the stage `bram_16_0`: that is the set in whose place the
experiment's was run (`run_16r.py`), not a run of the search.

**As said beforehand, in every point.** And one thing of which nothing was said: each of the thirty bits never
sent before reads one once it is asked — in the frame written and in the frame after.

| writes | the bit of the gap | the cell: read, sent, read after | | the bit in the frame written and the frame after: read, sent, read after |
|---|---|---|---|---|
| 0 | number 0, asked | 0, 1, 0 | **not kept** | `[0, 0]` `[1, 0]` `[1, 1]` |
| 1 | number 0, sent back | 0, 0, 0 | | `[1, 1]` `[0, 1]` `[0, 0]` |
| 2 | number 1, asked | 0, 1, 1 | **kept** | `[1, 1]` `[0, 1]` `[1, 1]` |
| 3 | number 1, sent back | 1, 1, 1 | | `[1, 1]` `[0, 1]` `[1, 1]` |
| 4, 6, … 62 | numbers 2 to 31, asked — thirty writes, all alike | 1, 0, 1 | **not kept** | `[0, 0]` `[1, 0]` `[1, 1]` |
| 5, 7, … 63 | numbers 2 to 31, sent back — thirty writes, all alike | 1, 1, 1 | | `[1, 1]` `[0, 1]` `[0, 0]` |
| 64 | number 1, the last | 1, 0, 0 | **kept** | `[1, 1]` `[0, 1]` `[1, 1]` |

| state | frames read | bits that read other than the stored frames | where |
|---|---|---|---|
| before any write | 128 | 0 | |
| after writes 0 to 3 | 128 | 1 | the cell, word 0 bit 3 of `0x00800274`; nothing else |
| after writes 4 to 64 | 128 | 0 | |

From the raw words (`look_low.out`, its first part), by the judge (`run_low/verdict.json`), and a third time by a
reading of the stored words that uses neither program — the three agree in every line:

- **Of the thirty-three writes that turned the cell over, two were kept: write 2 and write 64**, the two that sent
  number 1 (word 4 bit 17) as zero. The thirty-one others were not: the cell read after them what it read before.
  All thirty-three count: at each, reading B had the gap of the frame written and of the frame after as the stored
  frames have them (`0x00000002` each).
- Which way the cell was turned: at write 0 a one was sent where a zero stood; at writes 4 to 62 a zero where a
  one stood, the cell standing turned over from write 2 on. The two that were kept are one of each: write 2 a one
  over a zero, write 64 a zero over a one.
- Each stream is reading B with the bit of the gap of the frame written sent other than it read and, in the writes
  that turn it, the cell; nothing else of the two frames went out other than it was read. Reading B was reading A
  at every write, and reading A what the reading C before it left.
- Reading C is what was sent in every bit of both frames but those the block names. **No bit that no entry names
  read other than it was sent, in any of the sixty-five writes.**
- **Number 1 reads one after each of its three writes**, each of which sent it as zero. **Every other bit of the
  gap — number 0 and the thirty — keeps what it is sent, and the same place of the frame after reads the same:**
  one in both once the bit is asked, where the stream had one for the frame written and zero for the frame after;
  zero in both once it is sent back, where the stream had zero and one. As in BRAM.16s for number 0: the frame
  after reads what the frame written was sent as, and not what it was itself sent as.
- **Every bit went back.** After the write that sent it back, the gap of both frames is as stored; the last
  reading C of the run is the first reading A of the run in every bit of both frames; and the state after writes 4
  to 64 is the 128 stored frames of the column, bit for bit. The state after writes 0 to 3 is the stored frames
  but for the cell.
- **The design read what the frames say at every point**: 362 readings held to the frames, none unlike them.
  After each of writes 2 to 63 it read the cell as one through port A and through port B, and its check of every
  word of every memory through port A counted one word unlike the content — the cell's own; after writes 0, 1 and
  64 it read zero, zero and none. So with each of the thirty-one bits standing as one, the design read every memory
  as the frames have it. Before any write its readings were those the content gives (held by the prober). The
  check of every word of every memory through both ports, before each state's frames and after them: the content's
  own signatures before any write and after writes 4 to 64 (`329b78ee`, `978a2eef`, no word unlike the content);
  after writes 0 to 3 those of the content with the one cell turned over (`529b78ee`, `9f8a2eef`, one word unlike
  through each port). Its record of outputs that moved after a write is of the kind it was after the writes of
  BRAM.16h and BRAM.16s — the same after the writes that asked as after those that sent back; it is set down and
  not judged.
- The transfers ended as every transfer that took: no error bit, 36 to 38 polls each, INT_STS `50033004` before
  each; STAT `0x46107ffc` at all sixty-seven of its readings; IDCODE, CTL0, COR0 and COR1 the same at the beginning
  and the end; no edge of INIT; bit 5 as the map of the check bits says of the frames each record read (324
  records). By the design's counter the prober's run took 2.8 seconds between its first reading and its last. The
  board ended at its prompt, INT_STS `50033004`: nothing halted.

**What it says, with what was known.**

- *The search's question has the device's answer for the low side.* Each of the thirty-two bits between the cells
  of the two memories was sent other than it reads, alone, with the cell turned over: the cell keeps the write
  with number 1 sent as zero, and with no other. In the form of the search's product: place 1, of 32 bits, of
  which number 1 alone reads one; the cell as stored at the end. BRAM.13m and BRAM.16h pointed at this bit; here
  the other thirty-one were asked and said no.
- *Number 1 is alone in another way.* It is the one bit of the gap that reads the same whatever it is sent. The
  other thirty-one keep what they are sent, show in the frame after, and go back — as number 0 did in BRAM.16s.
- *The memories did not show any of them.* With each of the thirty-one standing as one, the design read every
  word of every memory as the frames have it.
- *The search as built could not have asked any of them.* It named no place of the frame after, and each of the
  thirty-one reads there other than it was sent: what stopped it at number 0, its first write, was not a thing of
  that one bit.

**What it does not say.** What any of these bits is, or does: nothing the design's reading saw. Whether the
thirty are, like number 0, the whole column's: while each stood as one, the frame written and the frame after
were read and nothing else; the column was read when every bit asked had been sent back. Whether a cell keeps a
write with number 1 sent as zero while another bit of the gap stands as one; anything of two bits sent other
together. Whether the design can write a memory while a bit stands as one: it was asked only to read. Whether
the second frame of a stream is written. Anything of the high side — its run is not made — of another column,
another block type, or another of the ten stretches of a frame.

**Where it came from.** The question: as said above — the search goes back to a hint from outside the device,
and that it had to be made again, and how, to this device's own halted run and the two runs after it. The answer:
this device alone, read by this project's programs. No bitstream was looked into, no database was opened, and
nothing was looked up of what any of these bits is.

**After the run** the board is switched off and on by the owner before anything else is run on it: the last
state read every frame of the column as stored, and the rule stands whatever was read.

### The high side

Written after the run. Board `17A6`, 2026-12-27, on the owner's word for this run and no other ("板子已經斷電重開，
可以上板跑高側": the board switched off and on after the run of the low side, as the owner says — the host sees
of that only that the CH340 was attached anew): the script's checks and the reset from 20:01:34 UTC, the run from
20:01:53, all of it ended by 20:09:00 UTC. One run, and it went through: status 1, 466 records, no anomaly; the run
script ended with code 0 and its judge says PASS with no problem. The result is 227,922 words
(`run_high/result.bin`, sha256 `2415924f…`), the board's checksum of it and the host's the same (`3cd1ab42`), the
card's copy written and read back. It was committed as it came (`2e03126`) before anything of it was read beyond
the script's own lines. The image sent is the one sent for the low side (`prober.bin`, unchanged); the run's record
names the stage `bram_16_1`, the set in whose place the experiment's was run.

**As said beforehand, in every point — and line for line as the low side**, with the cell of the other memory:
word 6 bit 31 of `0x00800274`, a cell of `RAMB18_X2Y21`.

| writes | the bit of the gap | the cell: read, sent, read after | | the bit in the frame written and the frame after: read, sent, read after |
|---|---|---|---|---|
| 0 | number 0, asked | 0, 1, 0 | **not kept** | `[0, 0]` `[1, 0]` `[1, 1]` |
| 1 | number 0, sent back | 0, 0, 0 | | `[1, 1]` `[0, 1]` `[0, 0]` |
| 2 | number 1, asked | 0, 1, 1 | **kept** | `[1, 1]` `[0, 1]` `[1, 1]` |
| 3 | number 1, sent back | 1, 1, 1 | | `[1, 1]` `[0, 1]` `[1, 1]` |
| 4, 6, … 62 | numbers 2 to 31, asked — thirty writes, all alike | 1, 0, 1 | **not kept** | `[0, 0]` `[1, 0]` `[1, 1]` |
| 5, 7, … 63 | numbers 2 to 31, sent back — thirty writes, all alike | 1, 1, 1 | | `[1, 1]` `[0, 1]` `[0, 0]` |
| 64 | number 1, the last | 1, 0, 0 | **kept** | `[1, 1]` `[0, 1]` `[1, 1]` |

| state | frames read | bits that read other than the stored frames | where |
|---|---|---|---|
| before any write | 128 | 0 | |
| after writes 0 to 3 | 128 | 1 | the cell, word 6 bit 31 of `0x00800274`; nothing else |
| after writes 4 to 64 | 128 | 0 | |

Read as the low side's was — the look's first part (`look_high.out`), the judge (`run_high/verdict.json`), and
the reading of the stored words that uses neither; the three agree in every line:

- **Of the thirty-three writes that turned the cell over, two were kept: write 2 and write 64**, the two that sent
  number 1 as zero; the thirty-one others were not. All thirty-three count. Which way the cell was turned is as on
  the low side: a one over a zero at write 0, a zero over a one at writes 4 to 62; the two kept, one of each.
- Each stream is reading B with the bit of the gap and — where the write turns it — the cell sent other, and
  nothing else; reading B was reading A at every write, and reading A what the reading C before it left. **No bit
  that no entry names read other than it was sent, in any of the sixty-five writes.**
- **Number 1 reads one after each of its three writes. Every other bit of the gap keeps what it is sent, the same
  place of the frame after reads the same, and each went back** — as on the low side, bit for bit. Write 0 is new
  in one thing: number 0 as one together with a cell of this memory turned over. It was not kept.
- The column before any write is, bit for bit, the column the run of the low side read before any write: this run
  began from a load of its own. The state after writes 0 to 3 is that column but for the cell; the state after
  writes 4 to 64 is that column. The last reading C of the run is its first reading A.
- **The design read what the frames say at every point**: 362 readings held to the frames, none unlike them.
  After each of writes 2 to 63 it read the cell as one through both ports and counted one word of all its memories
  unlike the content; after writes 0, 1 and 64 zero, zero and none. The checks of every word of every memory
  through both ports: the content's own signatures before any write and after writes 4 to 64 (`329b78ee`,
  `978a2eef`); after writes 0 to 3 those of the content with this cell turned over (`329b78f2`, `978a32ef`, one
  word unlike through each port). Its record of outputs that moved after a write is of the kind it was on the low
  side; it takes more values from write to write here, as often after a write that sent a bit back as after one
  that asked; it is set down and not judged.
- The transfers: no error bit, 36 to 38 polls each, INT_STS `50033004` before each; STAT `0x46107ffc` at all
  sixty-seven of its readings; IDCODE, CTL0, COR0 and COR1 the same at the beginning and the end; no edge of INIT;
  bit 5 as the map of the check bits says (324 records); 2.8 seconds by the design's counter. The board ended at
  its prompt, INT_STS `50033004`: nothing halted.

**After the run** the board is switched off and on by the owner before anything else is run on it.

### The two runs together

- **The search's question has the device's answer for both sides, and it is the same bit.** For a cell of each of
  the two memories beside this gap, each of the thirty-two bits was sent other than it reads, alone, with the cell
  turned over: the cell keeps the write with number 1 — word 4 bit 17, the one bit of the gap that reads one —
  sent as zero, and with no other. Sixty-six writes that turned a cell over, all counted; four kept, sixty-two
  not. As the search's product would have a side: place 1 for the low side and place 1 for the high side, of 32
  bits each, the cell as stored at the end of each.
- **The gap is of two kinds of bit.** One reads one whatever it is sent, and what it is sent decides whether the
  frame's cells take a write. Thirty-one keep what they are sent, read the same at the same place of the frame
  after, go back when sent back — and nothing the design read of its memories moved with any of them, on either
  side. Of number 0, BRAM.16s showed that it is the whole column's; of the thirty, these runs show the frame
  written and the frame after.
- **A hundred and thirty writes, and nothing halted**: with the same place of the frame after named, no bit of
  the two frames read other than it was sent but those named.
- What was pointed at before (BRAM.13m for the low side, BRAM.16h for the high side) is now what the device says
  when it is asked of every bit: the two runs agree with both, and add the sixty-two that said no.

**What the two runs do not say.** What any of these bits is, or does. Whether the thirty are the whole column's.
Anything of two bits of the gap sent other together — among it, whether a cell keeps a write with number 1 as
zero while another bit stands as one. Whether the design can write a memory while a bit stands as one. Whether
the second frame of a stream is written. Anything of another gap of this frame — it has ten stretches of ten
words; one was asked — of another frame of the column, another column, or another block type. And that the
programs here are right as a step's are: they were checked as said above and no further; the whole suite and the
mutants were not run, by the owner's word.

**Where it came from.** As said for the low side: the question from the search, which goes back to a hint from
outside the device, and from this device's own halted run; the answer from this device alone. Nothing was looked
up.

**What is next is the owner's to say.** Both runs were made the light way and nothing takes their answer from
here. It enters the plan only through a proposal with the plan's own weight (docs/bram_plan.md, section 57.9,
point 6): the record of these runs there, what becomes of BRAM.16's chain — halted at its first write, and whose
search as built names no place of the frame after — and of the database's rows for the Block RAM.
