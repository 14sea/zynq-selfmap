# S3.4, part 0: a prediction, made before the board was asked — 2026-12-02

`prediction.json` is what `host/s3_4_predict.py` printed, on the host alone, from stored
results and records (docs/s3_plan.md, sections 41 and 43). No serial port was opened and
nothing was graded. The design it speaks of, `s3b`, has been on no card and on no board.

sha256 of `prediction.json`: `e536fafa7e99d6d61e244f5b515b704cca9d6e90e724aeef5955433a575ca94b`

## What it says

For each of the 888 flip-flops of the 111 SLICEM sites of `s3b`: the frame, the word and
the bit at which its captured state would read; for those of `FDRE` also the sense. For the
111 SLICEL sites: the column of the census each would lie in, and no more.

It puts the table of one slice (S3.3: eight `FDRE` at `SLICE_X10Y77`) on the rule the LUT
RAM of 110 SLICEM sites obeys (S2.5). Each form is held against S3.3's site before it is
used:

| form | what it says | what it rests on |
|---|---|---|
| the column | the column of the census S2.5 measured for the site's column of sites | eleven columns of sites, measured for LUT RAM; that flip-flops share them is one site's word (X10) |
| the half | rows 0–49 the half the census calls bottom, rows 50–99 the one it calls top | S2.5, 110 sites |
| the frame | the 31st frame of the column's 36, counted from 0 | one site: S3.3's frame `0x00000d1f` is the 31st of its column |
| the word | row r of its half has the words 2 r and 2 r + 1 up to row 24, 2 r + 1 and 2 r + 2 above | S2.5, 50 rows, for LUT RAM; S3.3's row 27 has 55 and 56 |
| the bit | by position: AFF word 0 bit 3, BFF 0/28, CFF 1/1, DFF 1/26, A5FF 0/6, B5FF 0/22, C5FF 1/9, D5FF 1/19 | one site |
| the sense | inverted, for the sites of `FDRE` | one site, eight flip-flops |
| the SLICEL sites | in the column of the census of the SLICEM site of the X before them, in the same half | nothing measured: S2.5 read "two numbers of sites to a column" from even numbers only |
| the kinds | `FDSE`, `FDCE`, `FDPE` at the places `FDRE` would have; sense not predicted | nothing measured |

Under it the 888 places lie in thirteen frames:

| frame | sites |
|---|---|
| `0x0040121f` | `SLICE_X16Y0` to `Y49` (50) |
| `0x0000121f` | `SLICE_X16Y50` to `Y99` (50) |
| `0x00400d1f`, `0x00000d1f` | `SLICE_X10Y7`, `SLICE_X10Y77` |
| `0x00400d9f` | `SLICE_X12Y44` |
| `0x0000131f` | `SLICE_X20Y81` |
| `0x0040149f` | `SLICE_X24Y18` |
| `0x0000161f` | `SLICE_X28Y55` |
| `0x0000169f` | `SLICE_X30Y92` |
| `0x0040179f` | `SLICE_X32Y29` |
| `0x0000181f` | `SLICE_X34Y66` |
| `0x0040199f` | `SLICE_X38Y3` |
| `0x00401a9f` | `SLICE_X42Y40` |

For the one site that is already known, `SLICE_X10Y77`, it gives exactly the eight places
S3.3 found. That is no test of it — it was read from them — and is said so that nobody
takes it for one.

## What it leaves open, on purpose

- The sense of `FDSE`, `FDCE` and `FDPE`.
- Everything of a SLICEL site but its column of the census: frame, word, bit, sense.
- Whether the bottom half is laid out as the top: S3.3's one site is in the top half, and
  the prediction carries its table to both. A miss there is section 41's outcome 4.

## What it is for

Part 1 reads all of block type 0 and part 2 reads wherever part 1 found places; neither
reads by this file. When they are closed their chains hold what they found against it,
form by form (`s3_4_predict.held_by_part_1`, `held_by_part_2`), and say "hit" or "miss"
with the numbers. A miss is a finding and fails nothing.
