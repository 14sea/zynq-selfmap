# S5.2: which bit is which cell — EBAZ4203 `17A6`, 2026-12-16: one place for each of the 32,768 cells of 512 ordinary LUTs; one rule at all 128 sites; the order of the four frames is not the one predicted

Question (docs/s5_plan.md, sections 4, 5 and 11): for each cell of the 512 LUTs of `s5a`, which of the candidates of S5.1
is it? Thirty members of the family, one run each, over the frames S5.1 found candidates in and those read with them:
`d0` to `d14` spell the number of a cell in binary, `w1` to `w15` hold words made by arithmetic. Nothing was
written to configuration memory but by U-Boot's load of each bitstream.

**All thirty runs pass, and the chain is complete, with outcome 5: one place for each cell** (`table.json`, schema
`lut_map` 1).

| | |
|---|---|
| cells with one place | 32,768 of 32,768 |
| cells with no place, or with two | 0 |
| inverted | 0 |
| claimed by one candidate after the digits alone | 32,768 |
| false claimants, for `w1` to `w15` to part | 0 |

`w1` to `w15` had nothing to part. They are fifteen further readings that each candidate had to agree with, and did.

## The rule (`rule.json`, by `host/s5_rule.py`)

Every one of the 512 LUTs obeys one rule, in every form:

- **The LUT**: 64 cells in one half word of four frames next to each other, one half word of 16 bits in each.
- **The half and the word**: rows 0 to 49 in the half the census calls bottom, 50 to 99 in top; row r of its half has the
  words 2 r and 2 r + 1 up to row 24, and 2 r + 1 and 2 r + 2 above.
- **The position**: A and B in the first word, low and high half; C and D in the second.
- **The frames**: at a column of sites of odd number frames 26 to 29 of its column of the census, at one of even number
  32 to 35. The odd ones beside a SLICEM column and the odd ones in a pair of two SLICEL columns do alike. Both columns
  of sites of such a pair lie in one column of the census.
- **The column**: for each of the 23 columns of sites one column of the census, now measured for all 23.

## The prediction held against it

`evidence/s5_prediction_2026-12-15`, committed and pushed before any bitstream of the family was on a card:

| form | said of | so |
|---|---|---|
| the half | 512 | 512 |
| the word | 512 | 512 |
| the half word | 512 | 512 |
| the column | 240 | 240 |
| not the neighbour's four frames | 240 | 240 |
| as it is, not inverted | 512 | 512 |
| **the moves: where in the half word and the four frames each address lies** | 512 | **0** |

**The moves were predicted wrongly, at every LUT, and in one thing.** S2.5 had measured them at the memories of SLICEM
sites, and the prediction took them over. The bit of the half word is as predicted for all 64 addresses. The frame
is not: numbered from the lowest of the four,

| addresses with | predicted | found |
|---|---|---|
| bit 3 clear, bit 0 clear | 2 | 0 |
| bit 3 clear, bit 0 set | 3 | 1 |
| bit 3 set, bit 0 clear | 0 | 3 |
| bit 3 set, bit 0 set | 1 | 2 |

No exchange or inversion of the address lines makes the one order into the other (all 720 orders with all 64 inversions
were tried). It is an order of its own. Nothing in finding the cells rested on the prediction.

## Other bits that move

2,184 bits of the frames read are no candidates and are not the same under all thirty members. All are bits 0 to 12 of word
50, and they are in the 184 frames that have candidates and in no other frame read. That is what a check word of each
frame would do, a bit of it hanging on an even number of these cells; this was not tested further. It is why S5.1
found no candidate too many.

## What this does not say

- **That the table is right at a reading it was not made from.** That is S5.3, under `w16`.
- That a write to one of these places changes what the LUT gives. That is S5.4.
- Anything of the SLICEL sites that were not measured: for them the rule is a prediction. Nor of SLICEL sites in columns
  of sites below X10, nor of another device.

## The runs

- **The owner's word**, 2026-12-16: "S5.2 may go on the board."
- **Precheck** (`precheck_console.log`) as for S5.1, all right.
- **The runs** (`runs.out`, `runs.times`): `host/s5_chain.py 2 --go`, 19:06:31Z to 20:16:25Z, exit 0. Before the first,
  the chain took S5.1 again from its raw words and held `candidates.json` to git. Committed as they came (`8e94a6d`).
- **Each run**: a reset before it; the bitstream from the card, its crc32 in RAM the file's; the member known by the
  design's own reading of all 32,768 cells before the frames and after them; 276 frames; `CTL0` `0x00000501`; no stop,
  no anomaly, no restart; `INT_STS` afterwards `0x50033004`; the card's copy of the result read back; no piece asked
  for twice. 1,642,260 words in all. **Bit 5** in no run (`status_seen.json`).
- The image is `0276edae…86d3`.
