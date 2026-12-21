# BRAM.0: the stored runs of S1b.4 held to the rule of S5 for bit 5 — 2026-12-21, on the host alone

`held.json` is what `host/bram_bit5.py s1b4` printed (docs/bram_plan.md, sections 3 and 11). No serial port was
opened, nothing was run on a board and nothing was graded. It reads the 21 stored runs of
`evidence/s1b4_17A6_2026-11-18` and the map `evidence/check_word_2026-12-17/check_word.json`, and nothing else.

sha256 of `held.json`: `00220f9f3998b3270f7c4dcac2fb63079c100db6f6a3bfe367a5923c966d69a9`

**What was asked.** S1b.4 walked block type 1 under the carrier and saw bit 5 of the status in 14 of its 21 runs, from
the first read of a frame of columns 2 to 4 on; why was not known (`RESULT.md` there, finding 2). S5 solved a map of
the thirteen check bits a frame carries, from frames of block type 0 alone (docs/s5_plan.md, section 18), and showed
that bit 5 follows a read exactly where a frame's check is not what the map makes of its content. Whether that map
says anything of a frame of block type 1 was not known. "It says nothing" would have been an answer.

**What came out.**

| | |
|---|---|
| runs held | 21, every one a passing run |
| frames delivered in them | 3,941 |
| frames of which the map says nothing | 0 |
| frames whose check is what the map makes of their content | 1,574 — every one all zero |
| frames whose check is not | 2,367 — every one the frame of ten words of `0x00020000` |
| runs in which the bit showed | 14 |
| runs in which it showed from the very read the map names, and stayed | 14 of 14 |
| runs in which the map names no read and the bit did not show | 7 of 7 |

The map has a column for bit 17 of each of the ten words; their sum is `0x3c0`, and word 50 of such a frame is zero.
So by the rule of S5 a read that delivers one of these frames is followed by bit 5 — which is what S1b.4 saw, in
every run, at the read the rule names: run 4 at `0x00800100`, run 14 at `0x00c00100`, the twelve runs that begin
inside those columns at their first frame.

**What this does and does not show.**

- The map of S5, made from block type 0, **holds on what is stored of block type 1**: 21 runs of 21. It was not
  fitted to them — no frame of block type 1 was among those it was solved from.
- It is one content only. All 2,367 frames are the same frame, so this is one equation met, 2,367 times; it does not
  show that the map holds for other contents of block type 1. The reads of this stage will: each is a question of
  its own (`bram_bit5.py runs DIR`).
- In S1b.4 the bit, once set, stayed to the end of a run: the prober of that time did not clear it. So of a run this
  shows where the bit first appeared, not that every such read raises it.
- **What the ten words are is still not known.** This says only that the frame as it is delivered does not carry the
  check its content would have — as a frame would whose check bits were never made, or whose ten words are not
  configuration that a check covers. Which, nothing here can say.

A prediction for the reads of BRAM.2 is to be set down from what BRAM.1 stores, before BRAM.2 is run (the plan,
section 3). This file is not that prediction.
