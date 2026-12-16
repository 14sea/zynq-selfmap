# S5.1: the 512 LUTs all zero and all one, every frame of block type 0 read under each — EBAZ4203 `17A6`, 2026-12-16: 32,768 bits differ, as many as the LUTs have cells

Question (docs/s5_plan.md, sections 4, 5 and 11): which bits of configuration memory read one way with every cell of
the 512 LUTs of `s5a` zero and the other way with every cell one? Two members of the family, each read whole in
eight runs. Nothing was written to configuration memory but by U-Boot's load of the bitstream.

| runs | member | frames | verdict |
|---|---|---|---|
| `run00` to `run07` | `zero` | 3,864, in shares of 516, 516, 520, 524, 508, 524, 512 and 244 | PASS, all eight |
| `run08` to `run15` | `one` | the same 3,864 | PASS, all eight |

**The chain is complete** (`candidates.json`): **32,768 candidates**, none inverted. The design has 32,768 cells.

## What the candidates look like

- They lie in 184 frames of 34 columns of the census, 17 in each half. In every one of these columns the frames
  are numbers 26 to 29, counted from 0; in the six columns 35, 37, 40, 43, 50 and 52 also numbers 32 to 35.
- A frame has 192 of them or 128: sixteen for each LUT, so twelve LUTs or eight — three sites of the design, or two.
- Of the 22 pairs of a column and a half that the prediction names, each has as many candidates as the prediction has
  cells there.

## What this does not say

- **Which cell a candidate is, or that it is one.** The number is the number of cells; that is no proof for a single
  bit. S5.2 asks each cell for its place by the members `d0` to `w15`.
- That no check bit hangs on these cells. A bit that is the sum of an even number of cells is the same with all of
  them zero and all of them one, and does not show here.
- Anything of the twelve columns of sites for which no column was predicted, but that the candidates are there.

## The runs

- **The owner's words**, 2026-12-16: the devices to be looked at, then the first run; if nothing is wrong with it, all
  of them; the push after all have run and been looked at.
- **Precheck** (`precheck_console.log`): U-Boot of 2026-08-01, the 33 files of the family on the card with their
  sizes, one `reset`, `Ebang EBAZ4203`, `INT_STS` `0xa802000a`.
- **Run 1, alone** (`first_run.out`, `first_run.times`): 17:19:41Z to 17:23:02Z. Committed as it came (`ce04b5b`)
  before the next was begun.
- **Runs 2 to 16** (`runs_1_15.out`, `runs_1_15.times`): 17:31:33Z to 18:19:35Z, exit 0. Committed as they came
  (`138767e`).
- **Each run**: a reset before it (`resets_console.log`, sixteen SPL banners); the bitstream from the card, its crc32 in
  RAM the file's; the member known by the design's own reading of all 32,768 cells, before the frames and after
  them, every one as the member has it; `CTL0` `0x00000501`; no stop, no anomaly, no restart; `INT_STS` afterwards
  `0x50033004`; the card's copy of the result read back. No piece of a result was asked for twice. 1,417,312 words in all.
- **Bit 5** did not show in any run (`status_seen.json`).
- The image is `0276edae…86d3`, the one of S4 (`prober.bin`).
