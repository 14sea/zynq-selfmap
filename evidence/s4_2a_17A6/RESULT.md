# S4.2, the first run: one cell of the LUT RAM turned over by a write, and back — EBAZ4203 `17A6`, 2026-12-06: PASS

Question (docs/s4_plan.md, section 24): S2.3 located, by reading alone, the bit of the configuration memory that
is each cell of the design's LUT RAM. If that bit is changed by a write through PCAP — word 62, bit 31 of the frame
at `0x00401220`, cell 8 by S2.3's map, which reads 0 — does the design read 1 at that address and nothing else
changed; and when the bit is written back, is everything as it was?

**Yes, in both directions. This is the first bit this project has changed by a write, and the first run that shows
a frame it sent was written.** Outcome 1 of section 24, with outcome 16 beside it: bit 5 of the status showed in
places it had not shown before, which is reported below and waits for the owner.

- **The first write** (records 30 to 34). Readings A and B of the frame and the frame after it are the same
  (digests `8eed31a8…`, `87c6f18c…` — the frame as loaded, as in S4.1's first run). The stream that stood in the
  buffer is the plan's, word for word: reading B with the one bit turned over. The transfer ended after 37 polls
  with status `50033004`. Reading C is what was sent: the frame is `7107cea4…`, one bit other than before, and the
  frame after it is as it was. STAT after it is `0x46107ffc`.
- **The design read the cell.** Of the ten times the design's RAM was read at address 8, the first three — before
  the write — read `0`, the three while the bit was turned over read `1`, and the four after the second write read
  `0`. Every other address read `0` every time, the 32 outputs of the shift registers read what the design loads,
  the design counted no write of its own, and its identification is the design's.
- **The second write** (records 59 to 63). Readings A and B are the changed frame (`7107cea4…`) twice. The stream
  is reading B with the same bit turned over. 37 polls, status `50033004`. Reading C is what was sent, and it is
  the frame as loaded again (`8eed31a8…`). STAT `0x46107ffc`.
- **The 72 frames of the two columns, read in each of the four states.** One bit differs from the first state, in
  the second state, and it is the bit written. Against the 36 frames S2.3's code run stored for the RAM all zero:
  no bit differs in states 0, 2 and 3, and one in state 1 — the cell, at the place S2.3's map has for it.
- No edge of INIT in any status word of the run, and none before it (the header's first status word `50021004`).
- IDCODE, CTL0, COR0 and COR1 read the same before the first state and after the last, and what S3.0 and S4.0
  read: `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT the same four times. The reference frame the
  same before and after.
- The counter going on at each of 20 readings (largest step 3,475,567); the design says nothing wrong; the log of
  accesses is the plan's 1,951.

## Bit 5 of the status (outcome 16)

In S4.1's three runs bit 5 showed after the same two reads of the shift registers' column in every state, and
nowhere else. Here it showed after twelve records, and cleared each time:

| Where | Records | Shown |
|---|---|---|
| The reads at `0x0000181e` and `0x00001821`, in each of the four states | 28, 29, 57, 58, 86, 87, 110, 111 | 8 of 8 — as in S4.1 |
| Reads that take in `0x00401220` **while its bit is turned over**: reading C of the first write; the read of three frames from `0x0040121e` in state 1; readings A and B of the second write | 33, 45, 59, 60 | **4 of 4 — new** |
| Reads that take in `0x00401220` while it is as loaded: the read from `0x0040121e` in states 0, 2 and 3; readings A and B of the first write; reading C of the second | 16, 74, 98, 30, 31, 62 | 0 of 6 |
| The two writes' transfers | 32, 61 | 0 of 2 |
| Every other record | | none |

- So in this run: every read that returned the frame with the one bit changed raised bit 5, and no read of that
  frame as loaded did, before the change or after it was undone. Neither write raised it.
- UG585 names the bit `PCFG_SEU_ERR` and says it "triggers when PL detects POST_CRC or ECC error". What in the
  device raises it for a frame is not established by this run. Nothing in the frames or the design read otherwise
  than planned where it showed.
- `status_seen.json`: 584 status words, bit 5 in 48 of them, no other bit; after no record a bit that no transfer
  of the record showed, and none left after the clearing.
- The run is not failed for it (section 24, outcome 16). **By section 25, point 10, the second run of S4.2 waits
  for the owner.**

## What this shows, and what it does not

- For cell 8: the bit S2.3 located by reading is the cell. A write of that bit, and of no other, changes what the
  design reads at that address, and writing it back undoes it.
- With it, what S4.1 could not show: a frame this project sends through PCAP is written.
- It does not show anything of a cell but this one, or of a bit written from 1 to 0 (the second run); whether the
  second frame of the stream is written; that a write leaves alone what the run does not read; a write while user
  logic uses the RAM. Section 24 lists these.

Nothing was graded: there is nothing here to grade.

## The run

On the owner's word of 2026-12-06 for the push and the board, after `badd5b0` was pushed. The host side at that
commit; the image as in every run of S4 (`413c28e3…6189`, kept here); the set `s4_2a` (kept here as
`expected_s4_2a.json`), its word for COR1 `00000000` from S4.0's stored run; `s2a.bit` from the card. Nothing heavy
ran on this machine during the run.

- Pre-check 17:05 UTC (`precheck_console.log`): the prompt, the U-Boot of this board's card, status `50033004` as
  the run before had left it, `s2a.bit` with `filesize=1fcc13`; a `reset`; `Model: Ebang EBAZ4203`, status
  `a802000a`.
- 17:06:33–17:09:04 UTC: the one run (`run/`, `run.out`, `run.times`); the run script returned 0.
- The prober: `SM10 start`, `SM10 end status=00000001 records=00000076 anomalies=00000000 words=0000ecce`: 118
  records, 60,622 words, as the plan has them.
- No word of a fault or a restart in the console log.
- Stored and committed as it came (`1f701a1`) before it was read.
- The run did not stop, and the bit was written back: the board was not switched off.
