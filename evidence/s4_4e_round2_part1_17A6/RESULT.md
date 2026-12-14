# S4.4e, round 2, the registers all zero: the 140 places round 1 did not write — EBAZ4203 `17A6`, 2026-12-14: all 140 as said beforehand. The twelve keep a write, and the other place of their cell turns with it; no write to an inverted place stays

Question (docs/s4_plan.md, sections 63 and 69): round 1 wrote the 116 places of the shift registers' outputs that
read as they are and have no other place of their cell in the two frames a write reads back. Round 2 is for the
other 140, in six runs: two for the twelve places that read as they are and have the other place of their cell
in the frame after (runs 4 and 5), four for the 128 inverted places (runs 6 to 9). Each place is turned over by a
write and by a second. A write of round 2 names the bits of its two frames that reading C is not held in.

| run | made as | the set | the places | writes | what came out |
|---|---|---|---|---|---|
| 4 | `run00` | `s4_4ez4` | the six of `0x00001821`, word 40: cells 7, 15, 23, 39, 47, 55 | 12 | **each: the write taken and kept, the other place of the cell turned with it, the design reading that output turned and no other; all as at the base after the second write** |
| 5 | `run01` | `s4_4ez5` | the six of `0x00001821`, word 41: cells 71, 79, 87, 103, 111, 119 | 12 | **the same** |
| 6 | `run02` | `s4_4ez6` | the 32 inverted places of `0x00001820`, word 40 | 64 | **no write stays: reading C is reading B in every bit, at all 64 writes; the design read every output zero throughout** |
| 7 | `run03` | `s4_4ez7` | the 32 of `0x00001820`, word 41 | 64 | **the same** |
| 8 | `run04` | `s4_4ez8` | the 32 of `0x00001822`, word 40 | 64 | **the same** |
| 9 | `run05` | `s4_4ez9` | the 32 of `0x00001822`, word 41 | 64 | **the same** |

**Every run went through and passes; every one of the 140 places is as section 63 said beforehand. The chain is
complete.** With round 1: of the 256 places of S2.4's map, the 128 that read their output as it is took a write,
kept it and showed it at the design's own reading; the 128 that read it inverted kept no write
(`srl_write_map.json`).

## The runs

- **The owner's words**, 2026-12-14: "`s4_4ez4` may go"; then, after that run was read: "go on yourself, the
  five runs at once".
- **Run 4, alone** (`first_run.out`, `first_run.times`; precheck in `precheck_console.log`, 19:10:59Z):
  `host/s4_4e_chain.py --round 2 --round1 evidence/s4_4e_round1_part1_17A6 --part zero --dir … --go --max-new
  1`, 19:11:09Z to 19:14:12Z, exit 0. Committed as it came and read before anything else was run.
- **Runs 5 to 9** (`runs_5_9.out`, `runs_5_9.times`; precheck in `precheck_runs_5_9_console.log`, 19:28:25Z): the
  same command without `--max-new`, 19:28:34Z to 19:59:50Z, exit 0. The chain went from run to run, each "as
  said beforehand, bit 5 as said", and ended "complete".
- **Before each run** the chain took round 1 of the part again from its files and made its own reset
  (`resets_console.log`: six resets, one SPL banner each). Each run under `s2a`, with the image of round 2
  (`prober.bin`, sha256 `0276edae…86d3`).
- **Each run**: PASS, no stop, no problem; the console `SM10 start` and its end line with no anomalies, no
  restart; the card's copy written and verified; `INT_STS` afterwards `50033004`. Runs 4 and 5: 144 records,
  76,286 words in 38 pieces. Runs 6 to 9: 404 records, 221,366 words in 109 pieces. In run 6 one piece came
  short the first time (2,038 words of 2,048) and in run 7 one (2,046); each was whole the second time, with
  the board's crc32. No other piece was asked for twice.
- **The base of each run**: after 32 shifts of zero every output read zero; the 72 frames of the two columns
  each the stored all-zero frame of its address. Each run ended at the base.
- **All 280 writes whole**: readings A and B the same; the stream the plan's; STAT after it `0x46107ffc`. At
  every write reading C is other than what was sent in one bit, a bit the write names, and in no bit that is
  not named.

## The twelve (runs 4 and 5)

The places of `0x00001821`, words 40 and 41, at bits 12, 8, 4, 28, 24 and 20 — outputs 7, 15 and 23 of each of
the four registers. Each has the other place of its cell, inverted, one bit lower in the frame after,
`0x00001822`, and the write names that bit. Of every one of the twelve:

- the bit at the place 0, then 1 after the first write, then 0 after the second;
- **reading C other than reading B in two bits — the place and the other place of its cell — and other than
  what was sent in one, the bit named**;
- the design read the place's own output turned and no other; after the second write every output zero.

With the last place of a run turned over (cells 55 and 119) the 72 frames were other than the base in the two
bits said — the place and the other place of its cell; after the write back in none. 3,543 accesses a run.
**Bit 5** after 19 records in each run, the 19 said: every reading of `0x00001821` with a place standing turned
over.

## The 128 inverted places (runs 6 to 9)

The places of `0x00001820` and `0x00001822`, words 40 and 41, that read an output inverted; with the registers
all zero each reads 1. A write sends the frame with that bit 0, and names the place itself and the other places
of its cell in the two frames. Of every one of the 128:

- **the bit at the place 1 before the first write, 1 after it, 1 before the second, 1 after it**;
- **reading C is reading B in every bit of the two frames, at both writes** — other than what was sent in the
  place written, and nowhere else;
- the design read every output zero in every set of readings.

The frames read with the last place of a run "turned over" are the base in every bit. 13,683 accesses a run.
**Bit 5 showed after no record** of the four runs, as said, and no other bit outside the mask.

Four cells have two inverted places in one word — the outputs 0 of the four registers, at `0x00001822`, words
40 and 41, bits 14 and 15, and 30 and 31. Each of the two places was written, and neither kept the write.

## What it shows, and what it does not

- **A place that reads its output as it is takes a write through the configuration port, and the design reads
  the write.** Round 1 showed it for 116 such places, from both values; this round for the other twelve, from
  zero.
- **The other place of such a cell — which reads the output inverted — reads turned afterwards, though the
  stream carried it as it was read.** Seen at all twelve, and at two cells of round 1.
- **A write to a place that reads its output inverted does not stay**: the device takes the stream, and the
  frame reads back as it was. 128 of 128, from zero. S4.4c saw it at two such places.
- So, as far as these runs go: of the places S2.4's map gives a cell, the one that reads the output as it is
  is where a write goes in. A write to another did not stay (with the registers all zero), and where it was
  read — at fourteen cells — the other place turned with the cell.

Not shown: why a place of one kind keeps a write and one of another does not, or what a place is to the
register; the inverted places with the registers all one (round 2 is built for the registers all zero: section
64, point 12); anything of a frame no run read; how the other place of a cell comes to turn — the run on the
second frame (`evidence/s4_4e_round2_second_frame_17A6/`) found a second frame not written, at one place of
another column, and neither it nor these runs say.

280 write streams were sent. Nothing was graded.

## The description

`srl_write_map.json` (`schemas/srl_write_map_v2.schema.json`; sha256 `25a568c4…eba6`), written by the chain when
it was complete: all 256 places of S2.4's map, each with its cell, its kind, the round and the run that wrote
it, the bit and the design's readings as its run had them. 256 as said, none otherwise: 116 `alone` (round 1),
12 `beside`, 128 `inverted`. Worked out from the readings and held to nothing said beforehand: 128 kept the
first write and the design read their output otherwise; 128 did not, and it did not.

## The files

- `run00` to `run05`: the runs as they came — `result.bin`, the console's log, the lists and the write block
  sent, `run.json`, `verdict.json`; `runNN.out` what the run script printed.
- `first_run.out`, `first_run.times`, `runs_5_9.out`, `runs_5_9.times`: what the chain printed, its start, end
  and return code. `chain.json`: the chain as it stood at its end. `resets_console.log`: the chain's resets.
- `expected_s4_4ez4.json` to `expected_s4_4ez9.json`: the sets of the runs. **That of run 4 was copied from
  the build after the run; those of runs 5 to 9 before the chain was started.** The chain takes its sets from
  the build and keeps the image only; the test holds every run to the set kept here. `prober.bin`: the image,
  kept by the chain before the first run.
- `srl_write_map.json`: the description of the two rounds.
- `status_seen.json`: `host/status_seen.py` over the verdicts.
- `precheck_console.log`, `precheck_runs_5_9_console.log`: the checks before the chain was driven.
- `tests/test_board_evidence.py`,
  `test_the_six_runs_of_round_2_that_wrote_the_other_140_places_of_the_shift_registers`, assesses the chain
  again from its files and holds the description to what the program writes now.
