# S4.4e, round 2, the registers all zero: the places round 1 did not write — EBAZ4203 `17A6`, from 2026-12-14. One run of six made: its six places are as said beforehand

Question (docs/s4_plan.md, sections 63 and 69): round 1 wrote the 116 places of the shift registers' outputs that
read as they are and have no other place of their cell in the two frames a write reads back. Round 2 is for the
other 140, in six runs: two for the twelve places that read as they are and have the other place of their cell
in the frame after (runs 4 and 5), four for the 128 inverted places (runs 6 to 9). Each place is turned over by a
write and by a second. A write of round 2 names the bits of its two frames that reading C is not held in.

**This file is brought forward as the runs are made. The chain is not complete: one run of six is stored.**

| run | made as | the set | the places | what came out |
|---|---|---|---|---|
| 4 | `run00` | `s4_4ez4` | the six of `0x00001821`, word 40: cells 7, 15, 23, 39, 47, 55 | **each as said beforehand: the write taken and kept, the other place of the cell turned with it, the design reading that output turned and no other; all as at the base after the second write** |
| 5 | — | `s4_4ez5` | the six of word 41 | not made |
| 6 to 9 | — | `s4_4ez6` to `s4_4ez9` | the 128 inverted places, 32 a run | not made |

## Run 4 (`run00`)

- **The owner's word**, 2026-12-14: `s4_4ez4` may go.
- **Before it** (`precheck_console.log`, 19:10:59Z): read-only commands and one reset — one SPL banner, the
  model line of the EBAZ4203, `INT_STS` `a802000a`.
- **The run** (`first_run.out`, `first_run.times`, `run00/`): `host/s4_4e_chain.py --round 2 --round1
  evidence/s4_4e_round1_part1_17A6 --part zero --dir … --go --max-new 1`, 19:11:09Z to 19:14:12Z, exit 0. The
  chain took round 1 of the part again from its files and found nothing wanting, made its own reset
  (`resets_console.log`) and the one run, under `s2a`, with the image of round 2 (`prober.bin`, sha256
  `0276edae…86d3`). PASS, no stop, no problem; 144 records; 76,286 words, pulled in 38 pieces with the board's
  crc32 (`1f020bfc`), none asked for twice; the card's copy written and verified; no restart; `INT_STS`
  afterwards `50033004`. The chain's line: "6 of 6 places as said beforehand, bit 5 as said — go on".
- **The base**: after 32 shifts of zero every output read zero; the 72 frames of the two columns each the
  stored all-zero frame of its address.
- **Twelve writes to the frame `0x00001821`, each whole**: readings A and B the same; the stream the plan's;
  STAT after it `0x46107ffc`. Each write names one bit — the other place of the cell, in the frame after,
  `0x00001822`.

| cell | register, output | the place written | the other place of the cell | the bit at the place: before, after write 1, after write 2 | reading C against what was sent | the design read otherwise, with the place turned over |
|---|---|---|---|---|---|---|
| 7 | 0, 7 | `0x00001821`/40/12 | `0x00001822`/40/11, inverted | 0, 1, 0 | other in one bit: the bit named | output 7 of register 0, and no other |
| 15 | 0, 15 | /40/8 | /40/7, inverted | 0, 1, 0 | the bit named | output 15 of register 0, and no other |
| 23 | 0, 23 | /40/4 | /40/3, inverted | 0, 1, 0 | the bit named | output 23 of register 0, and no other |
| 39 | 1, 7 | /40/28 | /40/27, inverted | 0, 1, 0 | the bit named | output 7 of register 1, and no other |
| 47 | 1, 15 | /40/24 | /40/23, inverted | 0, 1, 0 | the bit named | output 15 of register 1, and no other |
| 55 | 1, 23 | /40/20 | /40/19, inverted | 0, 1, 0 | the bit named | output 23 of register 1, and no other |

- **At every one of the twelve writes reading C is other than reading B in two bits** — the place written and
  the other place of its cell — **and other than what was sent in one, the bit the write names**. In no bit
  that is not named.
- **After each second write** the design read every output zero.
- **The frames with the last place (cell 55) turned over**: two bits other than the base, the two said
  beforehand — the place written, and `0x00001822`, word 40, bit 19. After the write back, no bit of the 72
  frames other than the base.
- **The design otherwise**: 3,543 accesses, 18 sets of readings of the outputs; the counter never stood, its
  largest step 3,353,118 (the bound is 2^24); no edge of INIT.
- **Bit 5 of the status** after 19 records, the 19 said beforehand: every reading of `0x00001821` with a place
  standing turned over — reading C of each first write, readings A and B of each second, and the reading of the
  frames with the last place turned over. Cleared each time; no other bit (`status_seen.json`).

## What it shows so far, and what it does not

For six of the twelve places that read as they are and have their cell's other place in the frame after: the
place takes a write and keeps it, the design reads its own output turned and no other, **and the other place of
the cell — which the stream carried as it was read — reads turned with it**; a second write turns all back.
Round 1 saw the same at the two cells where its reads could see it (59 and 123).

The stream sent the other place's bit unchanged, in its second frame. The run on the second frame
(`evidence/s4_4e_round2_second_frame_17A6/`) found a second frame not written, at one place of another column.
Neither run shows how the other place comes to turn.

Not shown (the verdict's own words): why a place does what it does; whether the second frame of a stream is
written; a place of a cell in the frame before the one written while any place but the run's last is turned
over; anything of a frame the run does not read, or that does not show in a read or in the design's 32 outputs.

Twelve write streams were sent. Nothing was graded.

## The files

- `run00`: the run as it came — `result.bin`, the console's log, the lists and the write block sent,
  `run.json`, `verdict.json`; `run00.out` what the run script printed.
- `first_run.out`, `first_run.times`: what the chain printed, its start, end and return code. `chain.json`: the
  chain as it stood after the run. `resets_console.log`: the chain's reset.
- `expected_s4_4ez4.json`: the set of the run. **It was copied from the build after the run**; the chain takes
  its sets from the build and keeps the image only. The test holds the run to it: the chain assessed with it is
  `chain.json` as written at the run. `prober.bin`: the image, kept by the chain before the run.
- `status_seen.json`: `host/status_seen.py` over the verdicts.
- `precheck_console.log`: the check before the run.
- `tests/test_board_evidence.py`, `test_the_runs_of_round_2_that_wrote_the_places_round_1_left_out`, assesses
  the chain again from its files.
