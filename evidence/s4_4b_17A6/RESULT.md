# S4.4b, the four: four bits of one frame of the LUT RAM turned over by writes, one after the other, and back — EBAZ4203 `17A6`, 2026-12-10: PASS, all four follow, bit 5 as said

Question (docs/s4_plan.md, section 49): S4.1 to S4.3 and the pass never had more than one bit of a frame standing
changed by a write. If four cells of one frame — the first set of four of `0x00401220` that the run of the fours
found quiet when the design had set it — are turned over by writes one after the other, and turned back in the
opposite order: is each write taken with the others standing, does the design read the four cells and no other,
do the frames differ in those four bits and no other, and is bit 5 of the status what was said beforehand —
raised with one, two or three of the four standing, quiet with all four?

**Yes, all of it.** The first of the outcomes section 49 named: several bits of a frame can stand changed by
writes, and a content reached by writes is to bit 5 what the same content set by the design is.

- **The run**: `run`, the set `s4_4b`, 12:16:54Z to 12:19:32Z; PASS; 124 records, none with a stop code; 65,062
  words, pulled in 32 pieces, none asked for twice, their crc32 the board's; the console `SM10 start` and its end
  line, no restart.
- **Eight writes to the one frame, each whole**: cell 40 (word 62, bit 23), cell 44 (62, 21), cell 122 (61, 2),
  cell 126 (61, 0), then 126, 122, 44, 40 back. At each: readings A and B of the frame and of the frame after it
  the same; the stream that stood in the buffer the plan's — reading B with the one bit turned over, the bits
  already standing as they stood; the transfer ended after 37 polls with status `50033004`; reading C what was
  sent, one bit other than reading B; STAT after it `0x46107ffc`.
- **Each of the four cells follows**: the bit read 0 before its first write and 1 after it, 1 at both readings
  before its second write and 0 after it; the design read 0 at the cell's address before, 1 at every reading
  while it stood — while the others were being turned over and back — and 0 after. None is inverted.
- **Everything else the design read stayed as it was**: 896 readings of the RAM over 2,731 accesses, each what
  the judge's own copy of the RAM holds at that access; the shift registers what the design loads; no write and
  no shift counted by the design. The counter read 28 times, never stood; its largest step 3,475,797, under the
  bound of 2^24 that the four keeps.
- **The frames**: the RAM's column and the shift registers' column, 72 frames, read in three states — before,
  with all four standing, and after: 216 frames, each the frame S2.2 stored for its address, but for the four
  bits in the state they stood. The 48 frames of the readings around the writes are held to S2.2's as well, but
  for the bits standing at the time.
- **Bit 5 of the status, after exactly the 24 records said**, cleared each time. Of the 27 readings that take
  in the frame `0x00401220`: with none of the four standing, quiet (5); with one, raised (6); with two, raised
  (6); with three, raised (6); **with all four, quiet (4)** — reading C of the fourth write, the read of the list
  in the state with all four standing, and readings A and B of the fifth write. The other six are the two reads
  that hold the shift registers' frames, in each of the three states. No other bit outside the error mask in
  the 590 status words (`status_seen.json`).
- IDCODE, CTL0, COR0 and COR1 the same before the first state and after the last, and what S3.0 and S4.0 read:
  `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` all ten times. The status after the
  run `50033004`.

## What it does not show

- Whether the second frame of a stream is written; anything of a frame the run does not read, or that does not
  show in a read; block types 1 and 2.
- Anything of another set of four, another frame, or more than four bits standing. One set, one frame, one run.
- What the device computes for bit 5. The run of the fours (`evidence/s4_b5_17A6/`) read this content quiet
  when the design had set it; this run reads it quiet when writes through the configuration port made it, and
  raised on the way there and back. That is one more thing candidate (d) of section 45 said and the board did;
  it does not establish the candidate.

## The files

- `run`: the run as it came — `result.bin`, the console's log, the lists and the write block sent, `run.json`,
  `verdict.json`; `run.out` what the run script printed, `run.times` its start, end and return code.
- `expected_s4_4b.json`: the set as the run was given it; `prober.bin`: the image.
- `status_seen.json`: `host/status_seen.py` over the verdict.
- `precheck_console.log`: the check before the run.
