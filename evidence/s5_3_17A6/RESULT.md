# S5.3: the table held to a member it was not made from — EBAZ4203 `17A6`, 2026-12-16: all 32,768 cells read as the table says, and nothing else in block type 0 moves but a word of the same frames

Question (docs/s5_plan.md, sections 4, 5 and 11): does the table of S5.2 say what each of the 32,768 bits reads when the
512 LUTs hold words that had no part in making it? The member is `w16`, read whole in eight runs. The table was in
git (`8e94a6d`) before the first of them. Nothing was written to configuration memory but by U-Boot's load of the
bitstream.

**All eight runs pass, and the chain is complete, with outcome 7: all 32,768 cells read as the table says**
(`confirmed.json`). None reads otherwise, none was not read. `w16` has 16,328 cells one and 16,440 zero.

## Nothing else moves

The eight runs read the same 3,864 frames as S5.1 read under `zero` and `one`. Bit by bit, over all of them:

| between | cells that differ | other bits that differ |
|---|---|---|
| `zero` and `one` | 32,768 | 0 |
| `zero` and `w16` | 16,328, the ones of `w16` | 1,084 |
| `one` and `w16` | 16,440, the zeros of `w16` | 1,084 |

The other bits are all among bits 0 to 12 of word 50, in the 184 frames that hold the cells, as in S5.2. That each is the
check of its frame is likely and was not tested.

## What this does not say

- That a write to one of these places changes what the LUT gives: S5.4.
- Anything of SLICEL sites that were not measured, or of another device.

## The runs

- **The owner's word**, 2026-12-16: it may go on the board, and S5.2 and S5.3 are pushed together.
- **Precheck** (`precheck_console.log`) as for S5.1, all right.
- **The runs** (`runs.out`, `runs.times`): `host/s5_chain.py 3 --go`, 20:35:00Z to 21:00:42Z, exit 0. Before the first, the
  chain took S5.1 and S5.2 again from their raw words and held their products to git. Committed as they came (`98fcf74`).
- **Each run**: a reset before it; the bitstream from the card, its crc32 in RAM the file's; the member known by the
  design's own reading of all 32,768 cells before the frames and after them; `CTL0` `0x00000501`; no stop, no anomaly,
  no restart; `INT_STS` afterwards `0x50033004`; the card's copy of the result read back; no piece asked for twice. 708,656
  words in all. **Bit 5** in no run (`status_seen.json`).
- The image is `0276edae…86d3`.
