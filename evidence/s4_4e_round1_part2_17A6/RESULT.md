# S4.4e, round 1, part 2: the same 116 places, each turned over by a write and turned back, with the registers all one — EBAZ4203 `17A6`, 2026-12-13: every place takes the write and sets its own output, and no other

Question (docs/s4_plan.md, sections 63 and 64): part 1 (`evidence/s4_4e_round1_part1_17A6/`) turned each of the
116 places over from zero to one and back. Is it the same from the other side — 32 ones shifted into all four
registers first, so that every output reads one, each place written from one to zero and back to one? The same
four runs, the same places in the same order, held to the frames S2.4 stored with the registers all one.

| run | set | frame, word | places | left out by the rule | writes | as said beforehand | bit 5 after | the counter's largest step |
|---|---|---|---|---|---|---|---|---|
| 0 | `s4_4eo0` | `0x00001821`, 40 | 26 (cells 4 to 63) | cells 7, 15, 23, 39, 47, 55 | 52 | **26 of 26** | 79 records, the 79 said | 3,481,931 |
| 1 | `s4_4eo1` | `0x00001821`, 41 | 26 (cells 68 to 127) | cells 71, 79, 87, 103, 111, 119 | 52 | **26 of 26** | 79, the 79 said | 3,475,258 |
| 2 | `s4_4eo2` | `0x00001823`, 40 | 32 (cells 0 to 59) | none | 64 | **32 of 32** | 98, the 98 said | 4,880,556 |
| 3 | `s4_4eo3` | `0x00001823`, 41 | 32 (cells 64 to 123) | none | 64 | **32 of 32** | 98, the 98 said | 4,871,647 |

**116 of 116 as said; none not as said; none not asked.** Every run PASS, none stopped, the chain complete with
no word of the owner's needed past any run. **But for the sets' names and the counter's step, the table is part 1's.**

## What was read

- **The runs**: `run00`, begun 08:36:59Z; `run01`, 08:46:03Z; `run02`, 08:52:11Z; `run03`, 08:59:40Z (the
  chain: 08:36:54Z to 08:43:04Z for run 0 alone, 08:45:58Z to 09:07:03Z for the other three). 344 records in
  runs 0 and 1 and 434 in runs 2 and 3, none with a stop code, no anomaly; 187,886 and 235,766 words, pulled in
  92 and 116 pieces with the board's crc32 — in `run00` one piece came short the first time (2,044 words of
  2,048) and was whole the second; the console `SM10 start` and its end line, no restart; no reply of the prompt
  that was not whole.
- **The base**: after 32 shifts of one every one of the 32 outputs read one in all four registers, before the
  frames were read and after; each frame of the first state — 72 in runs 0 and 1, 100 in runs 2 and 3 — is the
  frame S2.4 stored for its address with the registers all one.
- **Two writes a place, 232 in the part, each whole**: readings A and B the same; the stream the plan's —
  reading B with the one bit turned over; reading C what was sent, one bit other than reading B, in both frames
  of it; STAT after it `0x46107ffc`. The bit at the place: 1 before the first write, 0 after it, 0 at readings
  A and B of the second, 1 after it — at every one of the 116.
- **While a place was turned over the design read that place's own output as zero, and no other of the 128
  otherwise than one**: in the one set of readings between its two writes, and for a run's last place in all
  three. **After the second write, none**: every output read one again.
- **The frames with a run's last place turned over**: in runs 0 and 1 (cells 63 and 127, one place only) one
  bit other than the base, the place written. **In runs 2 and 3 (cells 59 and 123) two: the place written
  (`0x00001823`, word 40 or 41, bit 16) and `0x00001820`, the same word, bit 19 — the same output, inverted.**
  After the write back no bit of any frame other than the base, in all four runs.
- **The design otherwise**: 11,343 accesses in runs 0 and 1 and 13,683 in runs 2 and 3; the RAM as loaded at
  every reading; 32 shifts counted — those of the base — and no write of the RAM; the counter read 116 and 140
  times, never stood, its largest step under the bound of 2^24 (the table).
- **Bit 5 of the status, after exactly the records said beforehand**, cleared each time and never still set:
  the same records as in part 1 — three a place, and the one or two reads of the list that hold a frame with
  the last place or the other place of its cell turned (79 and 98). Said quiet after the other 149 and 196
  records it is said of, and quiet: **the frames of the registers with every output one are quiet, as section
  49 has them**, and one place other than that raises the bit. No other bit outside the error mask.
- IDCODE, CTL0, COR0 and COR1 the same before the first state and after the last, and what S3.0 and S4.0 read:
  `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` every time. The status after each
  run `50033004`.

## The chain and the description

`chain.json` is the chain as it was left: **complete** — four runs stored of four, each gone through. Run 0 was
made alone and committed as it came (`7d295f0`) before the others were started; they were committed as they
came too (`733d80c`), each before anything of its verdict was read.

`srl_write_map.json` is the description the chain wrote: 116 `as_said`, 140 `not_written` (128 and 12), entry
for entry the places and the states of part 1's.

## What it does not show

What part 1 does not show (its `RESULT.md`), and of the two parts together:

- **Whether a place written while its register holds a mixture of zeros and ones does the same.** Both parts
  have every output of all four registers at one value.
- What the device computes for bit 5: as in part 1, after all 354 records in which a frame of the registers was
  read with a place other than the stored frame, and quiet after the other 690 it is said of.
- Nothing was graded.

## The files

- `run00` to `run03`: the runs as they came; `run00.out` to `run03.out` what the run script printed.
- `first_run.out`, `runs_1_3.out`: what the chain printed each time it was driven; the `.times` beside each.
- `expected_s4_4eo0.json` to `expected_s4_4eo3.json`: the sets as the runs were given them; `prober.bin`: the
  image (sha256 `413c28e3…6189`).
- `chain.json`, `srl_write_map.json`, `resets_console.log`.
- `status_seen.json`: bit 5 and no other in the 6,860 status words of the four runs.
- `precheck_console.log`: the check before run 0 (08:36:43Z to 08:36:49Z) — the status `50033004` before the
  reset, as part 1's last run left it, and `a802000a` after it.
