# S4.4d: a place of the shift registers written, then one shift, then 32 — EBAZ4203 `17A6`, 2026-12-11: what was written moves on with the shift as a bit shifted in does

Question (docs/s4_plan.md, section 49): S4.4c found that a write to a place that reads as it is is taken and
kept, and that the design reads that output turned. If the registers are then shifted once, with zero shifted
in: does what was written show at the next output, at the same output, or nowhere — and which bits of the frames
move? And after 32 more shifts, is everything as it was with the registers all zero? Asked of the two places
whose run of S4.4c went through; for the other two, whose runs stopped at reading C, no run is made.

| run | made as | the place | written | after one shift | after 32 more |
|---|---|---|---|---|---|
| 1 | `run00` | `0x00001821`, word 40, bit 15 — cell 4 (register 0, output 4), as it is | the design read output 4 turned, and no other; the frames other than the base at the place and at the cell's other place, `0x00001820`/40/14 | **the design read output 5 turned — the next output of the register — and no other; the frames other than the base at the two places of cell 5, `0x00001820`/40/13 and `0x00001821`/40/14, and at no place of cell 4** | all as the base; every output zero |
| 4 | `run01` | `0x00001821`, word 40, bit 0 — cell 31 (register 0, output 31), the only place | the design read output 31 turned, and no other; the frames other than the base at the place alone | **no output read one; no bit of the frames other than the base** — output 31 is the register's last | all as the base; every output zero |

So for these two places: **what a write put at the place is, to the register, what a one shifted in to that
stage would be.** After one shift it is at the next stage — where the map has two places for that output, at
both — and it is gone from the stage written; from the last stage it goes nowhere the run reads.

- **The runs**: `run00`, the set `s4_4d1`, 19:45:01Z to 19:47:32Z; `run01`, the set `s4_4d4`, 19:50:11Z to
  19:52:42Z. Each PASS; 113 records, none with a stop code; 57,572 words, pulled in 29 pieces with the board's
  crc32, none asked for twice; the console `SM10 start` and its end line, no restart.
- **The base**: after 32 shifts of zero every one of the 32 outputs read zero, twice; the 72 frames of the two
  columns each the stored all-zero frame of its address.
- **The one write of a run, whole**: readings A and B the same; the stream the plan's; the transfer ended (38
  and 37 polls) with status `50033004`; reading C what was sent, one bit other than reading B — the bit at the
  place 0, 0, 1; STAT after it `0x46107ffc`. Nothing was written back.
- **The states after it**, each with the design's 32 outputs read before the frames and after, the two sets
  alike: with the place turned over, as S4.4c's runs 1 and 4 had it; after one shift and after 32 more, as the
  table says.
- **The design otherwise**: 1,626 accesses; the RAM as loaded at every reading; the shifts counted — 32, 32, 33
  and 65 when the frames of the four states were read — and no write of the RAM; only zeros shifted in; the
  counter read 16 times, never stood, its largest step 3,475,428 and 3,482,176, under the part's bound of 2^24.
- **Bit 5 of the status, after exactly the records said beforehand**, cleared each time. Run 1, five: reading C
  of the write (33); the two reads of the list that hold the registers' frames, in the state turned over (57,
  58) and again after the one shift (81, 82) — each time one place of `0x00001820` and one of `0x00001821` other
  than the base. Run 4, two: reading C of the write (33) and the read that holds `0x00001821` in the state
  turned over (58); after the one shift no frame was other than the base, and it was quiet. Said quiet after
  the other 94 and 97 records, and quiet.
- IDCODE, CTL0, COR0 and COR1 the same before the first state and after the last, and what S3.0 and S4.0 read:
  `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` all three times. The status after
  the run `50033004`.
- **The check before** (`precheck_console.log`, 19:44:56Z): the status `a802000b` before any reset — the board
  had been switched off and on by hand after run 3 of S4.4c — the U-Boot of 2026-08-01, `s2a.bit` on the card
  with its size, one reset, the model line, the status `a802000a` after it. Neither run stopped; the board was
  not switched off between them or after.

## The chain

`chain.json` is the chain as it was left: **complete** — runs 1 and 4 stored, both gone through; for the places
of runs 2 and 3 no run is made, their runs of S4.4c having stopped at reading C. It was given the chain of
S4.4c under `evidence/s4_4c_17A6` with the owner's word past its two stops (`--c-past run02 --c-past run03`).
Run 1 was made alone, committed as it stood and read before run 4 was sent.

## What it does not show

- **Why.** Section 49's note of general knowledge — pairs of latches, the place that reads as it is being what
  the design reads — is as these runs would have it and is not established by them; no program has it.
- **Where the bit written to cell 31 went at the shift.** Nothing the run reads changed; whether a register's
  last stage hands on to anything is not asked here.
- **Anything of an inverted place under a shift**: no run of S4.4d was made for one, since neither kept a write
  in S4.4c.
- Whether the second frame of a stream is written; anything of a frame the run does not read, or that does not
  show in a read or at the design's 32 outputs.
- **Any place but these two**, both of register 0, one run each; and any shift count but one and then 32.
- What the device computes for bit 5. As in S4.4c: raised after every record in which a frame of the registers
  was read with one place other than the stored all-zero frame — seven records here — and quiet after every
  other.

## The files

- `run00`, `run01`: the runs as they came, in the order made — `result.bin`, the console's log, the lists and
  the write block sent, `run.json`, `verdict.json`; `run00.out`, `run01.out` what the run script printed.
- `first_run.out`, `run_4.out`: what the chain printed each time it was driven; the `.times` beside each its
  start, end and return code.
- `expected_s4_4d1.json`, `expected_s4_4d4.json`: the sets as the runs were given them; `prober.bin`: the image.
- `chain.json`: the chain as it was left. `resets_console.log`: the reset before each run.
- `status_seen.json`: `host/status_seen.py` over the two verdicts — bit 5 and no other in the 1,126 status
  words.
- `precheck_console.log`: the check before run 1.
