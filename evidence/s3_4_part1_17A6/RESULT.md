# S3.4, part 1: where 1,776 probes in 222 sites are seen — EBAZ4203 `17A6`, 2026-12-03: complete

Part 1 of S3.4 (docs/s3_plan.md, sections 41, 43 and 45) reads the whole of block type 0 in
nineteen runs, each in the seven states of S3.2 — as loaded, then two captures each with
every probe zero, one, zero — under the design `s3b`: 1,776 probes, the eight flip-flops of
each of 111 SLICEM and 111 SLICEL sites. Its criterion, said beforehand, is for the chain's
close: exactly 1,776 candidates and no bit of no class.

**It is met. 1,776 bits follow the probes through six captures — as many as the design has
probes — every one inverted, in thirteen frames. No bit of block type 0 is of no class.
140 bits read otherwise after the first capture than as loaded and the same at all six; 6
differ between the two captures of one level; the other 12,486,526 read the same seven
times. All 3,864 addresses were read in each of the seven states, in nineteen runs; every
run passed. In every run the six captures each returned, the probes read what the sites
held before and after every capture, and the reference frame read the same first and
last. CTL0 was `0x00000501` in every run, as in S2.2's and S3.2's.**

This is outcome 1 of section 45 (1,776 candidates). As loaded, 885 of the 1,776 read one
in their sense; the probes' initial values have 885 ones.

**Part 0's prediction** (`evidence/s3_4_prediction_2026-12-02/`, stored before the board
was asked), as the chain holds it at its close: a hit. Every one of the 888 places it named
for the SLICEM sites' probes is a candidate, and the 232 of them for which it said a sense
(those of `FDRE`) are in that sense; the other 888 candidates lie in the columns of the census it named for the
SLICEL sites, as many in each as the column has probes; the frames with candidates are its
thirteen. The prediction decides nothing: no run and no outcome depends on it.

Nothing was graded. Which candidate is which probe, and which slice of a row each lies in,
is not known from this: every probe held the same at every capture. That is part 2's
question.

## The 1,776

| frames | candidates in each | words |
|---|---|---|
| `0x0000121f`, `0x0040121f` | 800 | every word but the middle one (50): fifty rows |
| `0x00000d1f`, `0x0000131f`, `0x0000161f`, `0x0000169f`, `0x0000181f`, `0x00400d1f`, `0x00400d9f`, `0x0040149f`, `0x0040179f`, `0x0040199f`, `0x00401a9f` | 16 | two next to each other: one row |

**In every row the same sixteen bits**: of its first word bits 3, 4, 5, 6, 22, 23, 28, 29;
of its second bits 1, 2, 9, 10, 19, 20, 26, 27. S3.3's eight places (`0x00000d1f`, words 55
and 56: 3, 6, 22, 28 and 1, 9, 19, 26) are among them, and each of the other eight is next
to one of those. `0x00000d1f` is S3.2's frame, and its row here is S3.2's words 55 and 56.

All 1,776 inverted: each read 1 after the captures with every probe at zero, and 0 after
those with every probe at one. `candidates.json` lists each with its frame, word, bit,
sense, reading as loaded and run.

## What else changed

**Six bits that differ between two captures of one level**, all in run 12 — twice the same
three, in two frames next to each other: `0x00400a1f` word 95 bits 3 and 28 and word 96
bit 1, and `0x00400a9f` word 95 bits 4 and 29 and word 96 bit 2. Their seven readings are
`1010101`, `1100110` and `1111000`: read inverted, the three count 0 to 6, the state of the
run — as the six of S3.2 did, at other places. The design has two such counts (`COUNTS`):
of the operations made on the probes and of the pulses of the capture.

**140 bits that changed at the first capture and stayed:**

- **The same 100 as in S3.2, bit for bit**: one bit every four words in `0x00001b9c`,
  `0x00001b9d`, `0x00401b9c` and `0x00401b9d`, every one read 0 as loaded and 1 after every
  capture. S3.2 found them under `s3a`; what they are is still not known.
- **40 in six frames** — `0x0000099f` (3), `0x00000a9f` (4), `0x0040099f` (9), `0x00400a1f`
  (7), `0x00400a9f` (14), `0x00400b9f` (3) — in the words 0 to 3 of the lower half and 83 to
  100 of the upper; every one read 1 as loaded and 0 after every capture. As in S3.2, what
  the design's other flip-flops would show that hold the same at all six captures and not
  what they held as loaded; they were not told apart.

**Every frame in which a flip-flop of the design shows** — the 1,776, the six, the 40 — has
the same lowest seven bits of its address, `1f`, as in S3.2.

## Bit 5 of `INT_STS`

Shown after 126 records in twelve runs (3, 4, 6, 7, 8, 9, 12, 13, 15, 16, 17, 18) and after
no other: after every read that delivers one of the 23 frames above, in each of the six
states that have a capture behind it, and never in the state as loaded — 21 reads, six
states. Cleared each time; it did not stay. `status_seen.json` lists it run by run.

## The runs

On the owner's two words for part 1 of 2026-12-03: the first run alone, then the other
eighteen. The host side as at `e3c009c` (unchanged since; the image the one of S3.0,
19,260 bytes, sha256 `18cd254d…5557`); the set `s3_4f` (`expected_s3_4f.json`); the
design `s3b.bit` from the card (2,083,859 bytes, crc32 `70b91887`;
`evidence/card_2026-12-03/`). Nothing else ran on the host while the board was in use; the
suite ran between the first run and the others, and after the chain, with
`SELFMAP_NO_BOARD` set.

- A rehearsal of storing in a scratch copy, then the precheck 19:12:42 UTC
  (`precheck_console.log`): the prompt `Zynq> `, the U-Boot of `17A6`, `s3b.bit` on the
  card with `filesize=1fcc13`, a reset, `a802000a` after it.
- 19:12:53–19:20:12 UTC: the run of share 0 alone (`first_run.out`, `first_run.times`).
  PASS. Committed as it stood (`5a1b8c8`); read and reported (docs/s3_plan.md, section 50).
- The precheck again 19:49:58 UTC (`precheck_chain_console.log`): `50033004` as the first
  run left it, a reset, `a802000a`. Then 19:50:08–21:55:21 UTC: the other eighteen
  (`chain_to_the_end.out`, `chain_to_the_end.times`), a reset before each
  (`resets_console.log`, nineteen in all); the chain returned 0. Complete;
  `candidates.json` written. Committed as it stood (`76809e4`) before it was read.

| run | share | reads | addresses | from | to | candidates (inverted) | changed | restless | bit 5 after |
|---|---|---|---|---|---|---|---|---|---|
| 00 | 0 | 72 | 216 | `0x00000000` | `0x000002a3` | 0 | 0 | 0 | — |
| 01 | 1 | 68 | 200 | `0x00000300` | `0x000005a3` | 0 | 0 | 0 | — |
| 02 | 2 | 68 | 200 | `0x00000600` | `0x0000089b` | 0 | 0 | 0 | — |
| 03 | 3 | 70 | 208 | `0x00000900` | `0x00000ba3` | 0 | 7 | 0 | 12 records |
| 04 | 4 | 70 | 208 | `0x00000c00` | `0x00000ea3` | **16** | 0 | 0 | 6 records |
| 05 | 5 | 70 | 210 | `0x00000f00` | `0x000011a3` | 0 | 0 | 0 | — |
| 06 | 6 | 70 | 210 | `0x00001200` | `0x000014a3` | **816** | 0 | 0 | 12 records |
| 07 | 7 | 68 | 200 | `0x00001500` | `0x000017a3` | **32** | 0 | 0 | 12 records |
| 08 | 8 | 70 | 208 | `0x00001800` | `0x00001aa3` | **16** | 0 | 0 | 6 records |
| 09 | 9 | 72 | 216 | `0x00001b00` | `0x004001a3` | 0 | 50 | 0 | 6 records |
| 10 | 10 | 68 | 200 | `0x00400200` | `0x0040049b` | 0 | 0 | 0 | — |
| 11 | 11 | 70 | 208 | `0x00400500` | `0x004007a3` | 0 | 0 | 0 | — |
| 12 | 12 | 70 | 208 | `0x00400800` | `0x00400aa3` | 0 | 30 | 6 | 18 records |
| 13 | 13 | 68 | 200 | `0x00400b00` | `0x00400da3` | **32** | 3 | 0 | 18 records |
| 14 | 14 | 72 | 216 | `0x00400e00` | `0x004010a3` | 0 | 0 | 0 | — |
| 15 | 15 | 68 | 204 | `0x00401100` | `0x0040139d` | **800** | 0 | 0 | 6 records |
| 16 | 16 | 70 | 208 | `0x00401400` | `0x004016a3` | **16** | 0 | 0 | 6 records |
| 17 | 17 | 68 | 200 | `0x00401700` | `0x004019a3` | **32** | 0 | 0 | 12 records |
| 18 | 18 | 48 | 144 | `0x00401a00` | `0x00401ba9` | **16** | 50 | 0 | 12 records |

Every run: verdict PASS with no problem, return code 0, no anomaly, the board's crc32 of
the result and the host's the same, the card file written and read back, `INT_STS`
`50033004` afterwards, SEU_EN clear. The design from its own side in every run: ID
`0x53334231`, its read of the probes `0x001f00ff` as loaded, then `0x00000000`,
`0x0000ffff`, `0x00000000` as written, before and after each of the six captures. Six
pieces of the pulls came short the first time and were pulled again (one each in runs 00,
03, 04, 10, 14 and 18), as the run script does. No run was set aside and none was made
twice.

## What this does not show

- Which candidate is which probe — and so whether the eight bits of a row that part 0 gave
  to a SLICEM site are its, and the other eight the SLICEL site's: part 2 (`tell`), on the
  owner's word.
- What the 100 bits in the frames `…1b9c` and `…1b9d` are.
- Anything about block types 1 and 2: they were not read.

## Files

| file | what |
|---|---|
| `expected_s3_4f.json`, `prober.bin` | the set and the image the chain is made with |
| `precheck_console.log`, `precheck_chain_console.log` | the two prechecks' consoles |
| `run00/` … `run18/` | the runs as the run script stored them: `run.json`, `verdict.json`, `result.bin`, `header.bin`, `list.bin`, `acc.bin`, `console.log` |
| `run00.out` … `run18.out`, `resets_console.log` | what the run script printed; the consoles of the nineteen resets |
| `chain.json`, `candidates.json` | the chain's closing and its candidates, as the chain wrote them |
| `first_run.out`, `first_run.times`, `chain_to_the_end.out`, `chain_to_the_end.times` | what the chain printed; when |
| `status_seen.json` | `host/status_seen.py` over the nineteen runs |

`tests/test_board_evidence.py` (`test_the_chain_that_finds_1776_probes_in_222_sites`)
assesses the chain again from the stored results, holds its two files to what the programs
give now, and holds it to what is written here.
