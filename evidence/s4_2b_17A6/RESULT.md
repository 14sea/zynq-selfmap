# S4.2, the second run: one cell of the LUT RAM turned over by a write from 1 to 0, and back — EBAZ4203 `17A6`, 2026-12-06: PASS

Question (docs/s4_plan.md, section 24): the first run changed a located bit from 0 to 1 and back, in the RAM as
loaded. Here user logic sets every cell of the RAM to one first. If the bit S2.3 located for cell 190 — word 61,
bit 16 of the frame at `0x00401220`, memory 2 at address 62, which then reads 1 — is written to 0 through PCAP, does
the design read that cell cleared and nothing else changed; and when the bit is written back, is everything as it
was?

**Yes, in both directions.** Outcome 1 of section 24. With the first run: for these two cells the located bit is
the cell, from 0 to 1 and from 1 to 0, in a frame as loaded and in a frame user logic has changed. Bit 5 of the
status showed where section 29 said beforehand it would, and nowhere else.

- **The first write** (records 30 to 34). Readings A and B of the frame and the frame after it are the same
  (digests `8e251eef…`, `4ae90531…` — the frames with all their cells set, as in S4.1's third run). The stream that
  stood in the buffer is the plan's, word for word: reading B with the one bit turned over. The transfer ended
  after 37 polls with status `50033004`. Reading C is what was sent: the frame is `3dee2ff2…`, one bit other than
  before, and the frame after it is as it was. STAT after it is `0x46107ffc`.
- **The design read the cell.** Of the ten times the design's RAM was read at address 62, the first three — before
  the write — read `f`, the three while the bit was turned over read `b` (memory 2 cleared, the other three set),
  and the four after the second write read `f`. Every other address read `f` every time, the 32 outputs of the
  shift registers read what the design loads, the design counted its own 64 writes and no more, and its
  identification is the design's.
- **The second write** (records 59 to 63). Readings A and B are the changed frame (`3dee2ff2…`) twice. The stream
  is reading B with the same bit turned over. 38 polls, status `50033004`. Reading C is what was sent, and it is
  the frame with all its cells set again (`8e251eef…`). STAT `0x46107ffc`.
- **The 72 frames of the two columns, read in each of the four states.** One bit differs from the first state, in
  the second state, and it is the bit written. Against the 36 frames S2.3's code run stored for the RAM all zero:
  256 bits differ in states 0, 2 and 3 and 255 in state 1; every one is a cell the RAM then holds set, at the place
  S2.3's map has for it, and no other bit differs. 64 of them lie in the frame written, 63 in state 1.
- No edge of INIT in any status word of the run, and none before it (the header's first status word `50021004`).
- IDCODE, CTL0, COR0 and COR1 read the same before the first state and after the last, and what S3.0 and S4.0
  read: `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT the same four times. The reference frame the
  same before and after.
- The counter going on at each of 20 readings (largest step 3,474,110); the design says nothing wrong; the log of
  accesses is the plan's 2,079.

## Bit 5 of the status: as said beforehand

Section 29 said, from the first run, after which records bit 5 would show in this one. It showed after those twelve
and no other, and cleared each time — the same twelve record numbers as in the first run.

| Where | Records | Shown |
|---|---|---|
| The reads at `0x0000181e` and `0x00001821`, in each of the four states | 28, 29, 57, 58, 86, 87, 110, 111 | 8 of 8 |
| Reads that take in `0x00401220` while its bit is turned over: reading C of the first write; the read of three frames from `0x0040121e` in state 1; readings A and B of the second write | 33, 45, 59, 60 | 4 of 4 |
| Reads that take in `0x00401220` while it is as user logic left it: the read from `0x0040121e` in states 0, 2 and 3; readings A and B of the first write; reading C of the second | 16, 74, 98, 30, 31, 62 | 0 of 6 |
| The two writes' transfers | 32, 61 | 0 of 2 |
| Every other record | | none |

- In this run the frame as user logic left it differs from the loaded frame in 64 bits, and no read of it raised
  bit 5. The frame with one bit more changed by a write raised it at every read. So over the two runs: the bit
  follows a change made by a write through PCAP, in either direction, and not a change made by the design's own
  writes; and it goes when the write is undone.
- What in the device raises it is not established. UG585 names the bit `PCFG_SEU_ERR`, raised when the PL "detects
  POST_CRC or ECC error".
- `status_seen.json`: 584 status words, bit 5 in 48 of them, no other bit; after no record a bit that no transfer
  of the record showed, and none left after the clearing.

## What this shows, and what it does not

- For cell 190: the bit S2.3 located by reading is the cell, written from 1 to 0 and back, in a frame that is not
  the frame loaded.
- It does not show anything of a cell but the two of S4.2 (S4.3); whether the second frame of the stream is
  written; that a write leaves alone what the run does not read; a write while user logic uses the RAM. Section 24
  lists these.

Nothing was graded: there is nothing here to grade.

## The run

On the owner's word of 2026-12-06, given after the first run's result and its bit 5 were put to the owner
(section 29), and after `a060b33` was pushed. The host side at that commit; the image as in every run of S4
(`413c28e3…6189`, kept here); the set `s4_2b` (kept here as `expected_s4_2b.json`), its word for COR1 `00000000`
from S4.0's stored run; `s2a.bit` from the card. Nothing heavy ran on this machine during the run.

- Pre-check 17:34 UTC (`precheck_console.log`): the prompt, the U-Boot of this board's card, status `50033004` as
  the first run had left it, `s2a.bit` with `filesize=1fcc13`; a `reset`; `Model: Ebang EBAZ4203`, status
  `a802000a`.
- 17:35:02–17:37:33 UTC: the one run (`run/`, `run.out`, `run.times`); the run script returned 0.
- The prober: `SM10 start`, `SM10 end status=00000001 records=00000076 anomalies=00000000 words=0000edce`: 118
  records, 60,878 words, as the plan has them.
- No word of a fault or a restart in the console log.
- Stored and committed as it came (`67f02c8`) before it was read.
- The run did not stop, and the bit was written back: the board was not switched off.
