# S4.4c: one place of the shift registers' outputs turned over by a write, at four kinds of place — EBAZ4203 `17A6`, 2026-12-11: the two places that read as they are take the write and set the output; the two inverted places do not keep it

Question (docs/s4_plan.md, section 49): S2.4's map has every output of the shift registers at one, two or three
places of the configuration memory — once as it is, and for most once more, inverted. If one such place is turned
over by a write through the configuration port, with the design at rest: is the write taken and kept, what does
the design read at its 32 outputs, do the other places of the cell turn with it, and does a second write turn it
back? Asked of four places, each taken from the stored map by a rule, one a run.

| run | made as | the place | the rule | what came out |
|---|---|---|---|---|
| 1 | `run00` | `0x00001821`, word 40, bit 15 — cell 4 (register 0, output 4) | as it is | **taken and kept; the design read that output turned, and no other; the cell's other place, `0x00001820`/40/14, turned with it**; after the write back all as the base |
| 4 | `run01` | `0x00001821`, word 40, bit 0 — cell 31 (register 0, output 31) | the only place | **taken and kept; the design read that output turned, and no other; no other bit of the frames**; after the write back all as the base |
| 2 | `run02` | `0x00001820`, word 40, bit 14, inverted — cell 4 | the partner | **not kept: reading C is reading B in every bit.** The run stopped there (`0xb42`) |
| 3 | `run03` | `0x00001822`, word 40, bit 15, inverted — cell 0 (register 0, output 0) | otherwise before any shift | **not kept: reading C is reading B in every bit.** The run stopped there (`0xb42`) |

In the numbers of section 49: run 1 is outcomes 1 and 4 together, and 6; run 4 is outcome 1, and 6; runs 2 and 3
are outcome 5. Section 59 expected runs 2 and 3 to stop if the partner followed in run 1 — because a place of
their cells lies in the frames reading C reads. They stopped, but not for that: **in both, the one bit of the two
frames that was not as sent is the place written, and no other place differs from reading B.**

## The runs that went through (1 and 4)

- **The runs**: `run00`, the set `s4_4c1`, 18:00:32Z to 18:02:50Z; `run01`, the set `s4_4c4`, 18:07:50Z to
  18:10:05Z. Each PASS; 94 records, none with a stop code; 47,606 words, pulled in 24 pieces with the board's
  crc32 — in `run00` one piece came short the first time (2,044 words of 2,048) and was whole the second; the
  console `SM10 start` and its end line, no restart.
- **The base**: after 32 shifts of zero every one of the 32 outputs read zero, twice; the 72 frames of the two
  columns each the stored all-zero frame of its address.
- **Two writes a run to the frame `0x00001821`, each whole**: readings A and B the same; the stream the plan's
  — reading B with the one bit turned over; the transfer ended (36 and 38 polls at the first write) with status
  `50033004`; reading C what was sent, one bit other than reading B; STAT after it `0x46107ffc`. The bit at the
  place: 0, 0, 1 at readings A, B, C of the first write; 1, 1, 0 at those of the second.
- **The design read the place's own output turned, and no other**: register 0, output 4 in run 1; register 0,
  output 31 in run 4 — one output of the 32 in each of the two sets of readings of the state, before the frames
  were read and after. After the write back, none.
- **The frames with the place turned over**: in run 1, two bits other than the base — the place written and
  `0x00001820`, word 40, bit 14, which the map has as the same output, inverted (it read 1 at the base and 0
  here). In run 4, whose cell has one place, the place written and no other bit. After the write back, no bit
  of the 72 frames other than the base, in both.
- **The design otherwise**: 1,203 accesses; the RAM as loaded at every reading; 32 shifts counted — those of the
  base — and no write of the RAM; the counter read 12 times, never stood, its largest step 3,468,406 and
  3,480,839, under the part's bound of 2^24.
- **Bit 5 of the status, after exactly the records said beforehand**, cleared each time. Run 1, five: reading C
  of the first write (33); the two reads of the list, in the state turned over, that hold the registers' frames
  — the one that holds `0x00001820`, where the other place stood turned (57), and the one that holds
  `0x00001821` (58); readings A and B of the write back (59, 60). Run 4, four: the same without record 57 — no
  place of `0x00001820` was other than the base. Said quiet after the other 73 and 74 records, and quiet.
- IDCODE, CTL0, COR0 and COR1 the same before the first state and after the last, and what S3.0 and S4.0 read:
  `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` all four times. The status after
  the run `50033004`.

## The runs that stopped at reading C (2 and 3)

- **The runs**: `run02`, the set `s4_4c2`, 18:12:42Z to 18:14:10Z; `run03`, the set `s4_4c3`, 19:33:28Z to
  19:35:00Z. Each FAIL with the one line — "the run stopped at reading C of write 0: 1 bit(s) of the two frames
  are not what was sent, the place itself among them" — and `a_named_outcome`; 34 records, the last with the
  stop code; 18,806 words, pulled in 10 pieces with the board's crc32 — in `run03` one piece came short the
  first time and was whole the second; the console's end line says status `0xb42`; no restart.
- **The base** as in the other two runs: every output zero, the 72 frames the stored ones. At the place the bit
  read 1 — what an inverted place holds over an output that is zero.
- **The one write**: readings A and B the same; the stream the plan's, with the bit at the place 0; it was sent,
  and the transfer ended (37 polls) with status `50033004` and no error bit. **Reading C, of the frame written
  and the frame after it, is reading B in every bit**: the bit at the place still 1. The prober's stop code at
  that record is `0x42`; nothing was written after it, and the design was not read again.
- **Bit 5 after no record**, as said: no frame the run read was other than the base at any place.
- The five registers as in the other runs, read once, before the first state. The counter's largest step
  3,474,571 and 3,475,122. The status after the run `50033004`.
- **The board was switched off and on by hand after each stop**, by the owner, and each time the status was
  read before any reset: `a802000b`, which is what a board just switched on has, not the `50033004` a run
  leaves (`precheck_after_run02_console.log`, 19:33:19Z; `precheck_after_run03_console.log`, 19:43:17Z).

## The chain

`chain.json` is the chain as it was left: **complete** — four runs stored of four, runs 1 and 4 gone through,
runs 2 and 3 stopped at reading C and each gone past on the owner's word (`--past run02`, `--past run03`), given
after its stop was reported and the board had been switched off and on. `past_run03.out` is what the chain
printed when it was given the second word: no run was left to be made, and none was. Without a word the chain
halts at run 2; with the word for run 2 alone, at run 3 (a test holds all three). For S4.4d: the places of runs
1 and 4 may have a run; those of runs 2 and 3 have none (section 49).

## What it does not show

- **Why a place does what it does.** Section 49 set down, as general knowledge and for the document only, that
  a place the logic drives all the time might not keep a write. The runs are as that would have them; they do
  not establish it, and no program has it.
- **Whether the write to an inverted place was taken and lost before reading C, or never taken.** Reading C is
  the first reading after the write; the design was not read between, and not after.
- **What the design read after the write in runs 2 and 3**: the run stopped before its readings.
- **Whether the other place of cell 4 turned at the write or later.** It shows in the read of the list in the
  state turned over; reading C of run 1 does not take in its frame.
- Whether the second frame of a stream is written; anything of a frame the run does not read, or that does not
  show in a read or at the design's 32 outputs.
- **Any place but these four.** Two that read as they are, of two cells of one register; two inverted, of two
  cells of the same register; one run each. The other place of cell 0, as it is (`0x00001823`/40/15), and its
  second inverted place were not written.
- What a shift does to a written place: that is S4.4d.
- What the device computes for bit 5. One place of a frame of the registers other than the stored all-zero
  frame raised it, after all nine records in which a frame was read so, and it was quiet after every other; that
  is the rule of section 50, point 4, as far as these runs ask it.

## The files

- `run00` to `run03`: the runs as they came, in the order made — `result.bin`, the console's log, the lists
  and the write block sent, `run.json`, `verdict.json`; `run00.out` to `run03.out` what the run script printed.
- `first_run.out`, `run_4.out`, `run_2.out`, `run_3.out`: what the chain printed each time it was driven; the
  `.times` beside each its start, end and return code.
- `expected_s4_4c1.json` to `expected_s4_4c4.json`: the sets as the runs were given them; `prober.bin`: the
  image.
- `chain.json`: the chain as it was left; `past_run03.out`: what it printed at the owner's word past run 3.
  `resets_console.log`: the reset before each run.
- `status_seen.json`: `host/status_seen.py` over the four verdicts — bit 5 and no other in the 928 status words
  of the two runs that went through; no bit outside the error mask in the 336 of the two that stopped.
- `precheck_console.log`, `precheck_after_run02_console.log`: the checks before run 1 and before run 3;
  `precheck_after_run03_console.log`: the status read after the board was switched off and on the second time.
