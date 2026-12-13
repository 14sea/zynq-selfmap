# S4.4e, round 1, part 1: the 116 places of the shift registers that read as they are, each turned over by a write and turned back, with the registers all zero — EBAZ4203 `17A6`, 2026-12-13: every place takes the write and sets its own output, and no other

Question (docs/s4_plan.md, sections 63 and 64): S2.4's map has every output of the design's four shift registers
at a place of the configuration memory that reads it as it is — 128 of them, in the frames `0x00001821` and
`0x00001823`, words 40 and 41. S4.4c wrote two of them. If each is turned over by a write through the
configuration port, with the design at rest, and turned back by a second: does every one take the write and keep
it, does the design read that output turned and no other of the 128, and is everything as before after the
second write? Round 1 asks it of the 116 the image as it is can go through — those with no other place of their
cell in the frame written or the frame after it — in four runs, one for each word of a frame. This part: 32
zeros shifted into all four registers first, so that every output reads zero.

| run | set | frame, word | places | left out by the rule | writes | as said beforehand | bit 5 after | the counter's largest step |
|---|---|---|---|---|---|---|---|---|
| 0 | `s4_4ez0` | `0x00001821`, 40 | 26 (cells 4 to 63) | cells 7, 15, 23, 39, 47, 55 | 52 | **26 of 26** | 79 records, the 79 said | 3,475,111 |
| 1 | `s4_4ez1` | `0x00001821`, 41 | 26 (cells 68 to 127) | cells 71, 79, 87, 103, 111, 119 | 52 | **26 of 26** | 79, the 79 said | 3,482,118 |
| 2 | `s4_4ez2` | `0x00001823`, 40 | 32 (cells 0 to 59) | none | 64 | **32 of 32** | 98, the 98 said | 4,871,694 |
| 3 | `s4_4ez3` | `0x00001823`, 41 | 32 (cells 64 to 123) | none | 64 | **32 of 32** | 98, the 98 said | 4,880,828 |

**116 of 116 as said; none not as said; none not asked.** Every run PASS, none stopped, the chain complete with
no word of the owner's needed past any run.

## What was read

- **The runs**: `run00`, begun 08:02:13Z; `run01`, 08:11:41Z; `run02`, 08:17:48Z; `run03`, 08:25:14Z (the
  chain: 08:02:08Z to 08:08:13Z for run 0 alone, 08:11:36Z to 08:32:38Z for the other three). 344 records in
  runs 0 and 1 and 434 in runs 2 and 3, none with a stop code, no anomaly; 187,886 and 235,766 words, pulled in
  92 and 116 pieces with the board's crc32, every piece whole the first time; the console `SM10 start` and its
  end line, no restart; no reply of the prompt that was not whole.
- **The base**: after 32 shifts of zero every one of the 32 outputs read zero in all four registers, before the
  frames were read and after; each frame of the first state — 72 in runs 0 and 1, 100 in runs 2 and 3, where the
  frame after the one written is `0x00001880`, the first of the next column — is the frame S2.4 stored for its
  address with the registers all zero.
- **Two writes a place, 232 in the part, each whole**: readings A and B the same; the stream the plan's —
  reading B with the one bit turned over; reading C what was sent, one bit other than reading B, in both frames
  of it; STAT after it `0x46107ffc`. The bit at the place: 0 before the first write, 1 after it, 1 at readings
  A and B of the second, 0 after it — at every one of the 116.
- **While a place was turned over the design read that place's own output as one, and no other of the 128**: in
  the one set of readings between its two writes, and for a run's last place in all three — before the frames
  were read, after, and before the second write. **After the second write, none**: every output read zero
  again.
- **The frames with a run's last place turned over**: in runs 0 and 1, whose last places are of cells 63 and
  127 — the last output of a register, with one place only — one bit other than the base, the place written.
  **In runs 2 and 3, whose last places are of cells 59 and 123, two: the place written
  (`0x00001823`, word 40 or 41, bit 16) and `0x00001820`, the same word, bit 19, which the map has as the same
  output, inverted.** The other place of the cell turned with the place written, as in S4.4c's cell 4. After the
  write back no bit of any frame other than the base, in all four runs.
- **The design otherwise**: 11,343 accesses in runs 0 and 1 and 13,683 in runs 2 and 3; the RAM as loaded at
  every reading; 32 shifts counted — those of the base — and no write of the RAM; the counter read 116 and 140
  times, never stood, its largest step under the bound of 2^24 (the table).
- **Bit 5 of the status, after exactly the records said beforehand**, cleared each time and never still set:
  after reading C of each first write and readings A and B of each second — three a place — and after each read
  of the list, in the state with the last place turned over, that holds a frame with a place turned: the one
  that holds `0x00001821` in runs 0 and 1 (3 × 26 + 1 = 79); in runs 2 and 3 the one that holds `0x00001823`
  and the one that holds `0x00001820`, where the cell's other place stood turned (3 × 32 + 2 = 98). Said quiet
  after the other 149 and 196 records it is said of, and quiet. No other bit outside the error mask.
- IDCODE, CTL0, COR0 and COR1 the same before the first state and after the last, and what S3.0 and S4.0 read:
  `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` every time. The status after each
  run `50033004`.

## The chain and the description

`chain.json` is the chain as it was left: **complete** — four runs stored of four, each gone through. Run 0 was
made alone and committed as it came (`5e62c2f`) before the others were started; they were committed as they
came too (`dd46a91`), each before anything of its verdict was read.

`srl_write_map.json` (schema `srl_write_map`, version 1) is the description the chain wrote when it was
complete: an entry for each of the 256 places of S2.4's map — **116 `as_said`**, each with its run, its two
writes and their records; **140 `not_written`**, each with the reason: 128 read their output inverted, and 12
(cells 7, 15, 23, 39, 47, 55, 71, 79, 87, 103, 111, 119) have another place of their cell in the frame after the
one written. Both are left to round 2.

## What it does not show

- **Why a place does what it does**, and what a place is to the register.
- **Whether the other place of a cell turns with the place written**, but for the last place of a run: the
  frames are read only with a run's last place turned over. Seen here for cells 59 and 123; S4.4c saw it for
  cell 4. The 110 other cells of this round that have another place were not looked at so.
- **Anything of the 140 places not written**: the 128 inverted ones, of which S4.4c wrote two and neither kept
  the write, and the 12 whose other place lies in the frame after.
- **Whether the second frame of a stream is written** (section 64, point 14): it was sent as read, and reads
  the same either way.
- Anything of a frame no run read, or that does not show in a read or at the design's 32 outputs.
- What a shift does to a written place: S4.4d asked that of two.
- What the device computes for bit 5. A frame of the registers with one place other than the stored frame
  raised it, after all 354 records in which a frame was read so, and it was quiet after the other 690 it is said
  of; that is the rule of section 50, point 4, as far as these runs ask it.
- Nothing was graded: the step finds no place.

## The files

- `run00` to `run03`: the runs as they came — `result.bin`, the console's log, the lists and the write block
  sent, `run.json`, `verdict.json`; `run00.out` to `run03.out` what the run script printed.
- `first_run.out`, `runs_1_3.out`: what the chain printed each time it was driven; the `.times` beside each its
  start, end and return code.
- `expected_s4_4ez0.json` to `expected_s4_4ez3.json`: the sets as the runs were given them; `prober.bin`: the
  image (sha256 `413c28e3…6189`, the image of S4.0 to S4.4d).
- `chain.json`: the chain as it was left; `srl_write_map.json`: the description; `resets_console.log`: the
  reset before each run.
- `status_seen.json`: `host/status_seen.py` over the four verdicts — bit 5 and no other in the 6,860 status
  words of the four runs (1,514, 1,514, 1,916 and 1,916).
- `precheck_console.log`: the check before run 0 (08:01:58Z to 08:02:02Z) — the status `a802000b` before the
  reset, `a802000a` after it.
