# S5.4: cells of ordinary LUTs written from the configuration side — EBAZ4203 `17A6`, 2026-12-19: 344 of 344 cells follow, nothing else moves, and bit 5 shows where it was said to

Question (docs/s5_plan.md, sections 5 and 19): S5.1 to S5.3 found the cells of the 512 LUTs of `s5a` by reading alone. Is a bit
they located the cell also when it is written — at one site whole, and at one site of every other column the design uses? The
cells were chosen by a rule from the committed table of S5.2; the rule, the lists, what may come out and the rule for bit 5
(section 18) were in git before the first write (`f652b04`, 2026-12-17; after it a review changed what the judge and the chain
say in two cases, `664833d`, and `de4d3f3` made the same sets in less time).

**All fourteen runs pass, and the chain is complete, with outcome 1: all 344 cells follow** (`write_table.json`, label
half-open). Each was turned over by one write and turned back by a second, 688 writes in all, in 26 frames; after each the
design read that cell as written. 179 of them were loaded with one and 165 with zero; 86 are of each of the four LUTs of a site.

| run | sites | frames written | writes | cells that follow |
|---|---|---|---|---|
| 0, 1 | X11Y7 | `0x00400d1a` | 64, 64 | 32 of 32, 32 of 32 |
| 2, 3 | X11Y7 | `0x00400d1b` | 64, 64 | 32 of 32, 32 of 32 |
| 4, 5 | X11Y7 | `0x00400d1c` | 64, 64 | 32 of 32, 32 of 32 |
| 6, 7 | X11Y7 | `0x00400d1d` | 64, 64 | 32 of 32, 32 of 32 |
| 8 | X13Y44, X14Y81, X15Y18, X17Y55 | four | 32 | 16 of 16 |
| 9 | X18Y92, X19Y29, X21Y66, X22Y3 | four | 32 | 16 of 16 |
| 10 | X23Y40, X25Y77, X26Y14, X27Y51 | four | 32 | 16 of 16 |
| 11 | X29Y88, X31Y25, X33Y62, X35Y99 | four | 32 | 16 of 16 |
| 12 | X36Y36, X37Y73, X39Y10, X40Y47 | four | 32 | 16 of 16 |
| 13 | X41Y84, X43Y21 | two | 16 | 8 of 8 |

**Site 0 whole**: all 256 cells of the four LUTs of `SLICE_X11Y7`, each at the place S5.2's table has for it. **The 22 other
sites**: one cell of each of their four LUTs, so one site of each of the 23 columns the design uses.

## Nothing else moves

- **In the frames.** Every state's frames — 1,623 in each of the three states, over the fourteen runs: the written columns
  whole and a share of the reads with cells — are bit for bit those S5.3 read with the member as loaded, but for the cells that
  stood turned over then: one bit in state 1 of each of runs 0 to 7, four in each of runs 8 to 12, two in run 13, and none in
  states 0 and 2. Those 30 bits are the last cell of each site of each run. So are the 4,128 frames of the readings around the writes.
- **In the design.** 132,096 readings of a word of outputs and 47,616 of `CHECK`, whose parity runs over all 512 LUTs, are what
  the loaded contents and the writes before them give. Its counter went on in every run.
- **At a column's last frame** (`0x004015a3`, the cell of `SLICE_X26Y14`), where the second frame sent is in the next column:
  as everywhere.
- **Registers**: `IDCODE`, `CTL0`, `COR1` as held; `STAT` `0x46107ffc` and `COR0` `0x02003fe5` in all fourteen, which are also
  what S3.0 read under `s2a`.

## Bit 5

**It was said beforehand, and it came so.** By the rule of section 18 — the thirteen bits of word 50 are a check of a frame's
content, and the bit shows after a read of a frame in which they are not what the content gives — the judge works out for each
record whether the bit shows, from S5.3's frames and the map of the check, and not from what the run read. It was said for
1,062 of the 5,231 records. It showed after those 1,062 and after no other, and cleared each time. Of no record was nothing
said. This is the first time that the bit was foretold for writes not yet made: until now the rule had been held to stored
runs only.

Held instead to the frames each run did read (3,687 records with frames): the same, no exception.

## What this does not say

- Anything of a cell that was not turned over, but that it held: at the 22 sites, 252 of the 256 cells of each.
- Anything of the 105 sites of `s5a` no run wrote to, or of the columns the design does not use.
- Which pin of a LUT a bit of the address comes in at: section 7 of the plan (S5.6), not begun.
- What the device computes for the thirteen bits: the map is solved from what was read, and no document is taken for it.
- Whether the second frame of a stream is written: it is sent as read.
- Two bits of one frame changed at once: no run does that.
- Anything of a frame that no run read, while a cell was turned over.

## The runs

- **The owner's word**, 2026-12-19: S5.4 may go on the board. The mutants of the five files it added or changed had been
  judged by the tool, 448 of 448 killed (`evidence/host_checks/mutants_2026-12-18_s5_4.txt`).
- **Precheck** (`precheck_console.log`): the prompt, the U-Boot of this board's card, `s5a_w16.bit` of the right size on the
  card, a reset, `INT_STS` `a802000a`.
- **Run 0 alone** (`runs.times`, `runs.out`): 15:04:50Z to 15:12:41Z; committed as it stood (`69e64f9`), then read. **Runs 1
  to 13**: 15:13:07Z to 16:47:36Z, exit 0; committed as they came (`ec39ff2`).
- **Each run**: a reset before it; the bitstream from the card, its crc32 in RAM the file's; no stop, no anomaly, no restart;
  `INT_STS` afterwards `0x50033004`; the card's copy of the result read back. No piece of a result came short over the
  console, and no reply had to be asked for again. 3,146,876 words in all.
- The image is `0276edae…86d3`, the one of S5.1 to S5.3 and S5.5; the design `s5a` with the member `w16`, `a4ba8281…670c`.
