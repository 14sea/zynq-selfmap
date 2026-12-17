# S5.5: one cell of each memory at eleven SLICEM sites written from the configuration side — EBAZ4203 `17A6`, 2026-12-17: 44 of 44 cells follow, and nothing else moves

Question (docs/s5_plan.md, sections 6 and 16): S2 found the cells of `s2b` by reading alone. Is a bit it located the cell
also when it is written, at one site in each of eleven columns? The cells were chosen by a rule from the committed map of S2.5; the
rule, the lists and what may come out were in git (`1144a11`) before the first write.

**All three runs pass, and the chain is complete, with outcome 1: all 44 cells follow** (`write_table.json`, label
half-open). Each was turned over by one write and turned back by a second, 88 writes in all; after each the design read
that cell as written. 22 of them were loaded with one and 22 with zero.

| run | sites | writes | cells that follow |
|---|---|---|---|
| 0 | X10Y7, X12Y44, X16Y80, X20Y81 | 32 | 16 of 16 |
| 1 | X24Y18, X28Y55, X30Y92, X32Y29 | 32 | 16 of 16 |
| 2 | X34Y66, X38Y3, X42Y40 | 24 | 12 of 12 |

**X10 and X12**, where the prediction of S2.5 was six columns of frames off and its answer rested on reading alone: the eight
cells written there are where S2.5 found them.

## Nothing else moves

- **In the frames.** Every state's frames — all that hold any of the 28,160 cells, and the whole columns written — are bit for
  bit those S2.5 read with the design as loaded, but for the cells that stood turned over then: 4, 4 and 3 bits in state 1,
  none in states 0 and 2. So are the 528 frames of the readings before and after the writes.
- **In the design.** 25,216 readings of single sites and 6,784 of `CHECK` over all 110 sites are what the loaded words and the
  writes before them give. Its count of writes by user logic stayed at zero, and its counter went on.
- **At a column's last frame** (`0x00001323`, `0x004017a3`), where the second frame sent is in the next column: as everywhere.
- **Registers**: `IDCODE`, `CTL0`, `COR1` as held; `STAT` `0x46107ffc` and `COR0` `0x02003fe5` in all three, which are also
  what S3.0 read under `s2a`.

## Bit 5

It showed after 480 records, and cleared each time. Of 417 it had been said, and it showed at all of them; it showed at none of which the
opposite had been said. Of 63 records nothing had been said beforehand, and **it showed at all 63**.

## What this does not say

- Anything of a cell of these sites that was not written, but that it held; or of the other sites of `s2b`.
- Anything of the SLICEM columns `s2b` does not have (0, 4, 6 and 8).
- Anything of the LUTs used as logic: S5.4.
- Whether the second frame of a stream is written: it is sent as read.
- Anything of a frame that no run read, while a cell was turned over.

## The runs

- **The owner's word**, 2026-12-17: it may go on the board, and is pushed together with what was not pushed yet.
- **Precheck** (`precheck_console.log`): the prompt, the U-Boot of this board's card, `s2b.bit` of the right size on the card, a
  reset, `INT_STS` `a802000a`.
- **Run 0 alone** (`runs.times`, `runs.out`): 17:32:50Z to 17:40:39Z; read, and committed as it stood (`4b03c59`). **Runs 1 and 2**:
  17:40:58Z to 17:54:40Z, exit 0; committed as they came (`3735664`).
- **Each run**: a reset before it; the bitstream from the card, its crc32 in RAM the file's; no stop, no anomaly, no restart;
  `INT_STS` afterwards `0x50033004`; the card's copy of the result read back. Two pieces of run 0's result came short over the console,
  were seen by their checksum and asked for again. 652,698 words in all.
- The image is `0276edae…86d3`, the one of S5.1 to S5.3; the design `s2b`, `7f0e1af8…7a12`.
