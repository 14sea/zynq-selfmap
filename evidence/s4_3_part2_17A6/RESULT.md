# S4.3, part 2: every cell of the LUT RAM written from 1 to 0 and back, the RAM first set to ones by the design — EBAZ4203 `17A6`, 2026-12-07: complete, 256 of 256 follow

Question (docs/s4_plan.md, section 31): part 1 wrote each of the 256 bits S2.3 located from 0 to 1 and back, in the
RAM as the bitstream loads it, and each set and cleared the cell the design reads. If the design first writes a
one to every cell, and each of the 256 bits is then written from 1 to 0 through PCAP — one bit a write, the frame
otherwise as it was just read — does the design read that cell clear and nothing else changed; and when the bit
is written back, is everything as it was?

**Yes, for all 256, from 1 to 0 and back, in a RAM the design had set to ones.** Outcome 1 of section 31 for this
part. With part 1 (`evidence/s4_3_part1_17A6/`), each cell of S2.3's map has now been set and cleared through the
configuration port from both states, and the design read it each time.

- **512 writes in eight runs, each whole.** Readings A and B of the frame and of the frame after it the same; the
  stream that stood in the buffer the plan's, word for word — reading B with the one bit turned over; the transfer
  ended after 36 to 38 polls (37 in 404 of them) with status `50033004`; reading C what was sent, one bit other
  than reading B; STAT after it `0x46107ffc`. No record of any run has a stop code.
- **Each cell**: the bit read 1 before its first write and 0 after it, 0 at both readings before its second write
  and 1 after it; the design read 1 at the cell's address before, 0 while the bit was turned over, 1 after. Each
  cell is in one run's table and no other, at the place S2.3's map has for it. None is inverted.
- **Everything else the design read stayed as it was**: 4,480 readings of the RAM a run over 13,779 accesses, each
  what the judge's own copy of the RAM holds at that access — a one in every cell but the one turned over at the
  time. In every run the design counted 64 writes of its own, those that set the RAM to ones, and no other.
- **The frames of the columns, read in each of three states a run** — 72 frames in runs 0 to 5, 108 in runs 6 and
  7, which read the column after as well: the same before and after; in the state read while the run's last cell
  was turned over, one bit other, that cell's. Against the 36 frames S2.3 stored for the RAM all zero: 256, 255
  and 256 bits in every run, each of them a cell the RAM held set when the frames were read.
- **Bit 5 of the status showed after exactly the 103 records the rule of section 31 names, in every run**, and
  cleared each time. No other bit outside the error mask showed (`status_seen.json`).
- IDCODE, CTL0, COR0 and COR1 the same before the first state and after the last in every run, and what S3.0 and
  S4.0 read: `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` all 66 times a run.
- No edge of INIT in any status word, and none before any run (each header's first status word `50021004`).
- The counter going on at each of 140 readings a run (largest step 5,196,126, in run 7).

## Part 2 beside part 1

Each run of part 2 has the cells of the run of part 1 with the same number, at the same places, written in the same
order. Held cell against cell from the tables of the sixteen stored verdicts:

- **No cell follows in one part and not in the other** (outcome 12 of section 31 did not come): 256 follow in
  each. In part 1 every cell read 0, 1, 1, 1, 0 at the five readings of its two writes; in part 2 every cell read
  1, 0, 0, 0, 1.
- **Bit 5 showed after the same records in both parts**, run by run: the 103 of each run of part 2 are the 103 of
  the run of part 1 with its number.
- **Cell 190 is as S4.2 had it** (outcome 13 did not come). S4.2's second run (`evidence/s4_2b_17A6/`) wrote it
  from 1 to 0 and back in a RAM set to ones: word 61, bit 16 of `0x00401220`. Run 0 here wrote the same bit the
  same way, as the last cell of its table, and the design followed. Cell 8, which S4.2's first run wrote from 0 to
  1, was in part 1's comparison; here it is written from 1 to 0 (run 1) and follows.

## The runs at the edge of the column

Runs 6 and 7 write `0x00401223`, the last frame of its column. The address the device names after it is
`0x00401280`, the first frame of the column after, and that frame is the second frame of each of their 128 writes'
streams, sent as read. As in part 1:

- Every reading of that frame — readings A, B and C of 64 writes, 192 a run — is the frame S2.2 stored, all zero
  (`evidence/s2_2_17A6_2026-11-22/run06`).
- The 36 frames of the column after, read in each of the three states, are the same every time.
- The transfers ended as in the other runs: 36 to 38 polls, status `50033004`, STAT unchanged.

So nothing a run read was changed by sending a second frame across the end of a column, with the RAM set to ones
as with the RAM as loaded. What it does not show is below.

## What this does not show

- Whether the second frame of a write's stream is written. It is sent as read, so a frame written and a frame
  left alone read the same afterwards. This holds for the frame after in the same column and for `0x00401280`.
- Anything of a frame no run read. If the second frame of the writes of runs 6 and 7 went anywhere but
  `0x00401280`, it went with the bits just read at `0x00401280`, which are all zero, to a place these runs would
  see only among the 108 frames they read.
- Frames other than the one written and the one after it while a cell other than the run's last is turned over:
  the columns are read whole only before, with the last cell turned over, and after.
- Two bits of a frame changed at once.
- A cell written while the cells round it hold anything but all ones (this part) or what the bitstream loads,
  which is all zero (part 1).
- That a bit is entry n of a LUT's truth table, or which input of a LUT a bit of the address goes to.

## The runs

On the owner's word of 2026-12-07 for part 2, which section 32 has as one step: the board to be looked at, and
part 2 begun if nothing is wrong with it. Three sittings: run 0 alone; then runs 1 to 5; then runs 6 and 7. The
host side at `f4807d4` for run 0, `0f454cf` for runs 1 to 5 and `1040ebc` for runs 6 and 7 — the programs the same
in all three, and those of part 1; the image as in every run of S4 (`413c28e3…6189`, kept here as `prober.bin`);
the sets kept here as `expected_s4_3d0.json` to `expected_s4_3d7.json`, their word for COR1 `00000000` from S4.0's
stored run; `s2a.bit` from the card. Through the chain (`host/s4_3_chain.py --part down --part-1
evidence/s4_3_part1_17A6`), which makes no run of part 2 unless the stored part 1 is complete; a `reset` before
each run (`resets_console.log`, eight). Nothing heavy ran on the host while the board was in use; the whole suite
ran between the three sittings and after the last, with `SELFMAP_NO_BOARD` set.

- **A first try at the precheck, 18:09:39 UTC, got no reply from the board**: forty Ctrl-C and not one byte
  back, then six seconds of listening with nothing sent, and none. Nothing else was sent and the chain was not
  started; it was reported to the owner, who said to look again. What was done at the board in between was not
  said. The forty stand at the head of `precheck_console.log`.
- Run 0: precheck 18:11:35 UTC (`precheck_console.log`) — status `a802000b` before its `reset`, that of a board
  that has come up and run nothing, not the `50033004` part 1 had left. The run 18:11:46–18:18:53 (`first_run.out`,
  `first_run.times`). Committed as it stood (`e6f416d`), then read (docs/s4_plan.md, section 38).
- Runs 1 to 5: precheck 18:47:20 UTC (`precheck_chain_console.log`), the runs 18:47:29–19:22:58
  (`chain_to_run5.out`, `chain_to_run5.times`). Committed as they stood (`67c54e3`), then read (section 39).
- Runs 6 and 7, with `--edge`: precheck 19:51:46 UTC (`precheck_edge_console.log`), the runs 19:51:54–20:07:07
  (`chain_edge.out`, `chain_edge.times`). The chain complete, `write_map.json` written. Committed as they stood
  (`e73bdef`), then read (section 40).
- Each precheck: the prompt, the U-Boot of this board's card, `s2a.bit` with `filesize=1fcc13`; a `reset`;
  `Model: Ebang EBAZ4203`, status `a802000a`. Before the `reset` of the second and third the status was
  `50033004`, as the run before had left it.
- In runs 0, 4, 5, 6 and 7 pieces of the result came over the console one to eight words short the first time
  and were pulled again, as the run script's rule has it and records it: one piece in runs 0, 5 and 7, two in runs
  4 and 6, and one of run 4's came short twice. The board's checksum of each result is the host's, and each card
  copy was read back.
- No word of a fault or a restart in any console log. No run stopped and every bit was written back: the board
  was not switched off by anything a run did.

| run | set | started (UTC) | frame written | word | frame after it | cells | writes | follow | records | words | bit 5 after | result sha256 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | `s4_3d0` | 18:11:53 | `0x00401220` | 61 | `0x00401221` | 72 to 190 | 64 | 32 of 32 | 404 | 221,558 | 103 | `d431700f…` |
| 1 | `s4_3d1` | 18:47:36 | `0x00401220` | 62 | `0x00401221` | 8 to 254 | 64 | 32 of 32 | 404 | 221,558 | 103 | `d558c840…` |
| 2 | `s4_3d2` | 18:54:39 | `0x00401221` | 61 | `0x00401222` | 73 to 191 | 64 | 32 of 32 | 404 | 221,558 | 103 | `6c65ecc0…` |
| 3 | `s4_3d3` | 19:01:42 | `0x00401221` | 62 | `0x00401222` | 9 to 255 | 64 | 32 of 32 | 404 | 221,558 | 103 | `f5297fb7…` |
| 4 | `s4_3d4` | 19:08:45 | `0x00401222` | 61 | `0x00401223` | 64 to 182 | 64 | 32 of 32 | 404 | 221,558 | 103 | `33786fad…` |
| 5 | `s4_3d5` | 19:15:58 | `0x00401222` | 62 | `0x00401223` | 0 to 246 | 64 | 32 of 32 | 404 | 221,558 | 103 | `b028a7e3…` |
| 6 | `s4_3d6` | 19:52:02 | `0x00401223` | 61 | `0x00401280` | 65 to 183 | 64 | 32 of 32 | 440 | 238,838 | 103 | `8b357cc9…` |
| 7 | `s4_3d7` | 19:59:39 | `0x00401223` | 62 | `0x00401280` | 1 to 247 | 64 | 32 of 32 | 440 | 238,838 | 103 | `677ad7d8…` |

## Files

| | |
|---|---|
| `run00/` to `run07/` | the eight runs: lists, the write block, the console, the result, the record, the verdict |
| `run00.out` to `run07.out` | what the run script said of each |
| `chain.json` | the chain as it stands: complete |
| `write_map.json` | the description (`schemas/write_map_v1.schema.json`): 256 entries, 256 following |
| `status_seen.json` | the bits of the status outside the error mask, run by run: bit 5 and no other |
| `expected_s4_3d0.json` to `expected_s4_3d7.json`, `prober.bin` | the sets and the image the runs were made with |
| `precheck_console.log`, `precheck_chain_console.log`, `precheck_edge_console.log` | the prechecks' consoles; the first begins with the try that got no reply |
| `resets_console.log` | the console of the reset before each run |
| `first_run.*`, `chain_to_run5.*`, `chain_edge.*` | what the chain said in each sitting, and when |
