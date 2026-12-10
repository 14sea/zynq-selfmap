# S4.4a, the pass: every frame of block type 0 read in three states, two cells of the LUT RAM turned over by writes in between — EBAZ4203 `17A6`, 2026-12-10: complete, 11,592 frames held, no bit otherwise than stored

Question (docs/s4_plan.md, sections 49 and 50): S4.1 to S4.3 read, around their writes, only the frames of the
RAM's column and of the column after. If two cells of the RAM are turned over by writes through PCAP and later
turned back, is every frame of block type 0 — all 3,864 addresses the census has — the frame S2.2 stored for
its address, before, while both stand turned over, and after, but for the two bits written?

**Yes.** Eight runs, each a share of the addresses, each reading its share three times: 11,592 frames, each held
word for word to the frame the stored runs of S2.2 have for its address, and not a bit of them otherwise — but
for the two bits turned over, which show in the one run whose share holds their frames, in the state they stood,
and in no other.

- **The runs**: `run00` to `run07`, the sets `s4_4a0` to `s4_4a7`; 488, 472, 492, 480, 488, 472, 492 and 480
  frames a state — 3,864 together, every address of block type 0 in exactly one run. Run 0 alone, 10:27:35Z to
  10:35:21Z, stored and committed before any other was started; runs 1 to 7 by the chain, 10:38:37Z to 11:32:22Z.
  Every run PASS, no record with a stop code, the console `SM10 start` and its end line, no restart.
- **The writes**: 32, four a run, each whole — readings A and B of the frame and of the frame after it the same;
  the stream that stood in the buffer the plan's, reading B with the one bit turned over; the transfer ended after
  36 to 38 polls (37 in 23 of them) with status `50033004`; reading C what was sent, one bit other than reading
  B; STAT after it `0x46107ffc`.
- **The two cells, the same in every run**: cell 8 at `0x00401220`, word 62, bit 31, and cell 1 at `0x00401223`,
  word 62, bit 31 — the last frame of the RAM's column, so the second frame of that write is `0x00401280`, a
  frame of the column after. Cell 8 set, cell 1 set; the share read with both standing; cell 1 cleared, cell 8
  cleared. Each bit read 0 before its first write and 1 after it, 1 at both readings before its second write and
  0 after it; the design read 0 at the cell's address before, 1 while it stood, 0 after. Both follow in all eight
  runs; neither is inverted.
- **The frames**: in each of the three states of each run every frame of the share was the frame S2.2 stored.
  The frames of the two cells are in run 6's share: there, in the state read with both turned over, each of the
  two bits reads otherwise than S2.2 stored it, and nothing else of the two frames does. The 192 frames of the
  readings around the writes — two frames at each of readings A, B and C of 32 writes — are held to S2.2's as
  well, but for the bit or bits standing turned over at the time.
- **The design**: 1,951 accesses a run; the 640 readings of the RAM each what the judge's own copy of the RAM
  holds at that access; the shift registers read what the design loads, and the design counted no write and no
  shift of its own (the judge holds every run to both). The counter was read 20 times a run and never stood; its
  largest step — across the frames of one state — was 22,785,038 to
  23,436,343 over the eight runs, under the pass's bound of 67,108,864 (2^26; section 55) by a factor of 2.86 and
  more.
- **Bit 5 of the status showed after exactly the records the sets said, 56 in all, and cleared each time**: in
  every run after reading C of each of the first two writes and after readings A and B of each of the last two
  (6); in run 3 also after the two reads that hold the shift registers' frames (`0x0000181e`, `0x00001821`), in
  each of the three states (6 more); in run 6 also after the two reads that hold the frames of the two cells
  (`0x0040121e`, `0x00401221`), in the state with both turned over (2 more). No other bit outside the error mask
  showed in any of the 20,668 status words (`status_seen.json`).
- IDCODE, CTL0, COR0 and COR1 the same before the first state and after the last in every run, and what S3.0
  and S4.0 read: `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` all six times a run.
  The status after every run `50033004`.
- **The results as pulled**: the crc32 of each whole result as the host has it is the board's. Of the 992 pieces
  pulled, four came short at the first attempt (one in run 0, one in run 1, two in run 3) and were asked again,
  as the run script does; each came whole the second time.

## What it does not show

- Whether the second frame of a stream is written (S4.2's question, not asked again here).
- Anything that does not show in a read of a frame of block type 0; block types 1 and 2.
- Anything of more than two cells standing turned over, or of other cells than 8 and 1: the four (S4.4b) has
  not run.
- What raises bit 5: the sets said where it would show by the rule of sections 46 to 48, and it showed there.
  That is the rule holding once more, not an account of it.

## The run set aside

`halted_at_run00/` is the first run 0 of 2026-12-10 (05:20:32Z to 05:28:22Z), at which the chain halted: the
judge then held the counter's step to 2^24 and the pass makes steps of about 23 million (section 54). Its frames,
writes and bit 5 were as said. The pass does not rely on it: run 0 was made again after the bound was changed and
the owner had switched the board off and on.

## The files

- `run00` … `run07`: each run as it came — `result.bin`, the console's log, the lists and the write block sent,
  `run.json`, `verdict.json`; `runNN.out` what the run script printed.
- `expected_s4_4a0.json` … `expected_s4_4a7.json`: the sets as the runs were given them; `prober.bin`: the image.
- `chain.json`: the chain's assessment of the eight runs, each judged again from its raw words, and its closing.
- `status_seen.json`: `host/status_seen.py` over the eight verdicts.
- `precheck_console.log` (before the run set aside), `precheck_again_console.log` (before run 0 made again),
  `resets_console.log` (the reset before each run); `first_run.*`, `chain_to_the_end.*`: the chain's output and
  times.
