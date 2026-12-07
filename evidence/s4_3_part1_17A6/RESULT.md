# S4.3, part 1: every cell of the LUT RAM written from 0 to 1 and back, in the RAM as loaded — EBAZ4203 `17A6`, 2026-12-07: complete, 256 of 256 follow

Question (docs/s4_plan.md, section 31): S2.3 located, by reading alone, a bit of the configuration memory for each
of the 256 cells of the design's LUT RAM. S4.2 wrote two of them. If each of the 256 is changed by a write through
PCAP — one bit a write, the frame otherwise as it was just read — does the design read that cell set and nothing
else changed; and when the bit is written back, is everything as it was?

**Yes, for all 256, from 0 to 1 and back, in the RAM as the bitstream loads it.** Outcome 1 of section 31 for this
part: every cell of S2.3's map, written through the configuration port, set and cleared the cell the design reads.
Whether the same holds from 1 to 0, with the RAM set to ones by user logic, is part 2's question; it has not run.

- **512 writes in eight runs, each whole.** Readings A and B of the frame and of the frame after it the same; the
  stream that stood in the buffer the plan's, word for word — reading B with the one bit turned over; the transfer
  ended after 36 to 38 polls (37 in 371 of them) with status `50033004`; reading C what was sent, one bit other
  than reading B; STAT after it `0x46107ffc`. No record of any run has a stop code.
- **Each cell**: the bit read 0 before its first write and 1 after it, 1 at both readings before its second write
  and 0 after it; the design read 0 at the cell's address before, 1 while the bit was turned over, 0 after. Each
  cell is in one run's table and no other, at the place S2.3's map has for it. None is inverted.
- **Everything else the design read stayed as it was**: 4,480 readings of the RAM a run, each what the judge's own
  copy of the RAM holds at that access. The design counted no write of its own in any run.
- **The frames of the columns, read in each of three states a run** — 72 frames in runs 0 to 5, 108 in runs 6 and
  7, which read the column after as well: the same before and after; in the state read while the run's last cell
  was turned over, one bit other, that cell's. Against the 36 frames S2.3 stored for the RAM all zero: 0, 1 and 0
  bits in every run.
- **Bit 5 of the status showed after exactly the 103 records the rule of section 31 names, in every run**, and
  cleared each time. No other bit outside the error mask showed (`status_seen.json`).
- IDCODE, CTL0, COR0 and COR1 the same before the first state and after the last in every run, and what S3.0 and
  S4.0 read: `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` all 66 times a run.
- No edge of INIT in any status word, and none before any run (each header's first status word `50021004`).
- The counter going on at each of 140 readings a run (largest step 5,194,954, in run 7).

## The runs at the edge of the column

Runs 6 and 7 write `0x00401223`, the last frame of its column. The address the device names after it is
`0x00401280`, the first frame of the column after, and that frame is the second frame of each of their 128 writes'
streams, sent as read.

- S2.2 read that frame three times and it was all zero (`evidence/s2_2_17A6_2026-11-22/run06`). Here it was read
  192 times a run — readings A, B and C of 64 writes — and every reading is that stored frame.
- The 36 frames of the column after, read in each of the three states, are the same every time.
- The transfers ended as in the other runs: 36 to 38 polls, status `50033004`, STAT unchanged.

So nothing a run read was changed by sending a second frame across the end of a column. What it does not show is
below.

## What this does not show

- Whether the second frame of a write's stream is written. It is sent as read, so a frame written and a frame
  left alone read the same afterwards. This holds for the frame after in the same column and for `0x00401280`.
- Anything of a frame no run read. If the second frame of the writes of runs 6 and 7 went anywhere but
  `0x00401280`, it went with the bits just read at `0x00401280`, which are all zero, to a place these runs would
  see only among the 108 frames they read.
- Frames other than the one written and the one after it while a cell other than the run's last is turned over:
  the columns are read whole only before, with the last cell turned over, and after.
- Two bits of a frame changed at once, or a cell written from 1 to 0.
- That a bit is entry n of a LUT's truth table, or which input of a LUT a bit of the address goes to.

## The runs

On the owner's word, three times on 2026-12-07: run 0 alone; then runs 1 to 5; then runs 6 and 7. The host side
at `5a77f84` for run 0, `36e9249` for runs 1 to 5 and `f427786` for runs 6 and 7 — the programs the same in all
three; the image as in every run of S4 (`413c28e3…6189`, kept here as `prober.bin`); the sets kept here as
`expected_s4_3u0.json` to `expected_s4_3u7.json`, their word for COR1 `00000000` from S4.0's stored run; `s2a.bit`
from the card. Through the chain (`host/s4_3_chain.py --part up`), a `reset` before each run
(`resets_console.log`, eight). Nothing heavy ran on the host while the board was in use; the whole suite ran
between the three sittings and after the last, with `SELFMAP_NO_BOARD` set.

- Run 0: precheck 05:09:25 UTC (`precheck_console.log`), the run 05:09:36–05:16:35 (`first_run.out`,
  `first_run.times`). Committed as it stood (`867b43b`), then read (docs/s4_plan.md, section 35).
- Runs 1 to 5: precheck 06:04:13 UTC (`precheck_chain_console.log`), the runs 06:04:21–06:39:19
  (`chain_to_run5.out`, `chain_to_run5.times`). Committed as they stood (`7cab142`), then read (section 36).
- Runs 6 and 7, with `--edge`: precheck 07:09:02 UTC (`precheck_edge_console.log`), the runs 07:09:10–07:24:11
  (`chain_edge.out`, `chain_edge.times`). The chain complete, `write_map.json` written. Committed as they stood
  (`1afcdf1`), then read (section 37).
- Each precheck: the prompt, the U-Boot of this board's card, status `50033004` as the run before had left it,
  `s2a.bit` with `filesize=1fcc13`; a `reset`; `Model: Ebang EBAZ4203`, status `a802000a`.
- In runs 1, 2, 3, 6 and 7 one piece of the result came over the console three to five words short the first
  time and was pulled again, as the run script's rule has it and records it. The board's checksum of each result
  is the host's, and each card copy was read back.
- No word of a fault or a restart in any console log. No run stopped and every bit was written back: the board
  was not switched off.

| run | set | started (UTC) | frame written | word | frame after it | cells | writes | follow | records | words | bit 5 after | result sha256 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | `s4_3u0` | 05:09:41 | `0x00401220` | 61 | `0x00401221` | 72 to 190 | 64 | 32 of 32 | 404 | 221,302 | 103 | `67dd7afe…` |
| 1 | `s4_3u1` | 06:04:26 | `0x00401220` | 62 | `0x00401221` | 8 to 254 | 64 | 32 of 32 | 404 | 221,302 | 103 | `55844343…` |
| 2 | `s4_3u2` | 06:11:27 | `0x00401221` | 61 | `0x00401222` | 73 to 191 | 64 | 32 of 32 | 404 | 221,302 | 103 | `8660bbaf…` |
| 3 | `s4_3u3` | 06:18:29 | `0x00401221` | 62 | `0x00401222` | 9 to 255 | 64 | 32 of 32 | 404 | 221,302 | 103 | `96627208…` |
| 4 | `s4_3u4` | 06:25:30 | `0x00401222` | 61 | `0x00401223` | 64 to 182 | 64 | 32 of 32 | 404 | 221,302 | 103 | `34b1119e…` |
| 5 | `s4_3u5` | 06:32:26 | `0x00401222` | 62 | `0x00401223` | 0 to 246 | 64 | 32 of 32 | 404 | 221,302 | 103 | `d817af7c…` |
| 6 | `s4_3u6` | 07:09:16 | `0x00401223` | 61 | `0x00401280` | 65 to 183 | 64 | 32 of 32 | 440 | 238,582 | 103 | `bc0efcc1…` |
| 7 | `s4_3u7` | 07:16:45 | `0x00401223` | 62 | `0x00401280` | 1 to 247 | 64 | 32 of 32 | 440 | 238,582 | 103 | `96e0efbb…` |

## Files

| | |
|---|---|
| `run00/` to `run07/` | the eight runs: lists, the write block, the console, the result, the record, the verdict |
| `run00.out` to `run07.out` | what the run script said of each |
| `chain.json` | the chain as it stands: complete |
| `write_map.json` | the description (`schemas/write_map_v1.schema.json`): 256 entries, 256 following |
| `status_seen.json` | the bits of the status outside the error mask, run by run: bit 5 and no other |
| `expected_s4_3u0.json` to `expected_s4_3u7.json`, `prober.bin` | the sets and the image the runs were made with |
| `precheck_console.log`, `precheck_chain_console.log`, `precheck_edge_console.log` | the three prechecks' consoles |
| `resets_console.log` | the console of the reset before each run |
| `first_run.*`, `chain_to_run5.*`, `chain_edge.*` | what the chain said in each sitting, and when |
