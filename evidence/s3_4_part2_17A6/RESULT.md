# S3.4, part 2: which place is which of 1,776 probes — EBAZ4203 `17A6`, 2026-12-04: complete, one rule

Part 2 of S3.4 (docs/s3_plan.md, sections 41, 43 and 45) reads again the frames that hold
the 1,776 places part 1 found (`evidence/s3_4_part1_17A6/`), in two runs of 71 states each
under the design `s3b`: as loaded, then 35 words of the probes, each captured twice —
every probe zero; the eleven codes of a probe's number and the opposite of each; each
position one alone; every probe one; the initial values written back; the kinds driven;
every probe zero again. A bit follows probe p only if it reads p's series over all 35 words.

**Outcome 7: each of the 1,776 places follows exactly one probe, in the sense part 1
found, and each probe has one; every one inverted. All 222 sites are whole, and every one
of them obeys the rule's five parts — one rule.** Both runs passed: no bit of no class, no
place of part 1 that follows nothing, no probe followed twice, and as loaded each place
reads its probe's initial value. In both, the frames read as loaded at the two captures of
the initial values written back, and bit 5 of `INT_STS` showed after every read of every
other state with a capture behind it and after no other record.

**Part 0's prediction**, made and stored before the board was asked
(`evidence/s3_4_prediction_2026-12-02/`): a hit, probe by probe. Each of the 888 SLICEM
probes is at the place it said, the 232 of `FDRE` in the sense it said; each of the 888
SLICEL probes is in the column of the census it said. It decided nothing.

Nothing was graded.

## The table: one layout of a slice for each kind of site

Words of the site's row (its first and second) and bits, whatever the kind of flip-flop:

| position | SLICEM | SLICEL |
|---|---|---|
| AFF | first, 3 | first, 4 |
| A5FF | first, 6 | first, 5 |
| B5FF | first, 22 | first, 23 |
| BFF | first, 28 | first, 29 |
| CFF | second, 1 | second, 2 |
| C5FF | second, 9 | second, 10 |
| D5FF | second, 19 | second, 20 |
| DFF | second, 26 | second, 27 |

The SLICEM column is S3.3's table of `SLICE_X10Y77`, now at 111 sites and all four kinds of
flip-flop. Along the frame both kinds of site have their positions in one order; the
SLICEL site's bit is the one next to the SLICEM site's, one above it but for `A5FF`, one
below. `ff_map.json` has every probe: its site, kind of site, kind of flip-flop, cell,
position, initial value, and its place (frame, word, bit), sense and reading as loaded.

## The rule (`rule.json`), measured at all 222 sites of the design

- **The slice**: the table above, one for each kind of site, the same for every kind of
  flip-flop.
- **The sense**: inverted, for every kind of site and of flip-flop (`FDRE`, `FDSE`,
  `FDCE`, `FDPE`; the kinds were driven once, and each place followed its flip-flop through
  that too). Outcome 9 — a kind that reads in the other sense — is not seen.
- **The half**: rows 0 to 49 in the bottom half of the census, 50 to 99 in the top.
- **The column**: the eight of a site in one frame, the 31st of its column's 36 (counted
  from 0) for both kinds of site; a column of sites and the next number lie in one column
  of the census, the same in both halves. Measured column by column: X10/X11 → 26,
  X12/X13 → 27, X16/X17 → 36, X20/X21 → 38, X24/X25 → 41, X28/X29 → 44, X30/X31 → 45,
  X32/X33 → 47, X34/X35 → 48, X38/X39 → 51, X42/X43 → 53. No line is said through them.
- **The word**: row r of its half has the words 2r and 2r + 1 up to row 24, and 2r + 1 and
  2r + 2 above it — the frame's middle word lies between — for both kinds of site.

Beside it, read off and deciding nothing: at the 110 sites S2.5 also measured
(`evidence/s2_5b_17A6/rule.json`), the flip-flops lie in the words of the site's LUT RAM,
in the frame just before the lowest of its four.

## The runs

On the owner's fourth word for S3.4, 2026-12-04 ("push, then start part 2 (tell)"); part
2 has no first run made alone (section 45, point 7). The host side as at `e3c009c`; the
image the one of S3.0 (19,260 bytes, sha256 `18cd254d…5557`); the set `s3_4w`; the design
`s3b.bit` from the card (crc32 `70b91887`).

- Before them: part 1's directory was moved to the place the host side reads it from
  (`750e8f2`); a rehearsal of storing in a scratch copy, on the pretend board over the
  device's census and part 1's places — two runs, outcome 7, the audit's counts raised, the
  whole suite OK.
- The precheck 03:35:43 UTC (`precheck_console.log`): the prompt `Zynq> `, the U-Boot of
  `17A6`, `50033004` as part 1 left it, `s3b.bit` on the card with `filesize=1fcc13`, a
  reset, `a802000a`.
- 03:35:51–03:49:17 UTC: `host/s3_4_chain2.py --dir evidence/s3_4_part2_17A6 --go`
  (`chain.out`, `chain.times`), a reset before each run (`resets_console.log`); the chain
  returned 0, complete, and wrote `ff_map.json` and `rule.json`. Committed as it stood
  (`03d2749`) before it was read.

| run | share | reads | addresses | from | to | places that follow (inverted) | changed | restless | result words |
|---|---|---|---|---|---|---|---|---|---|
| 00 | 0 | 7 | 21 | `0x00000d1e` | `0x00400d20` | 896 | 0 | 0 | 241,848 |
| 01 | 1 | 6 | 18 | `0x00400d9e` | `0x00401aa0` | 880 | 0 | 0 | 207,768 |

Each read is the frame of part 1's places and the frame on either side of it: 39 frames.
Every run: verdict PASS with no problem, return code 0, no anomaly, the board's crc32 of
the result and the host's the same (`7c409b02`, `6c2354a1`), no piece pulled again, the
card file written and read back, `INT_STS` `50033004` afterwards, SEU_EN clear, CTL0
`0x00000501` — part 1's — throughout, the reference frame the same first and last. The
design from its own side: ID `0x53334231`, 70 operations and 70 captures, each returned,
the probes read as the sites then held them before and after every capture.

`expected_s3_4w.json`, the set, was copied here from the build after the runs had been
stored (the chain keeps the image with its runs, not the set). The set is made, not
edited, and the test below holds that it is theirs: with it the stored runs are assessed
again to the very `chain.json`, `ff_map.json` and `rule.json` the chain wrote.

## What this does not show

- Any site that the design does not probe; any other part or die.
- Latches, and where the bits lie that make a flip-flop one kind or another.
- Why a SLICEL site's bit is next to the SLICEM site's, and which way.
- What the 100 bits in the frames `…1b9c` and `…1b9d` that part 1 and S3.2 found are.

## Files

| file | what |
|---|---|
| `expected_s3_4w.json`, `prober.bin` | the set (copied after the runs, above) and the image the chain kept |
| `precheck_console.log` | the precheck's console |
| `run00/`, `run01/` | the runs as the run script stored them: `run.json`, `verdict.json`, `result.bin`, `header.bin`, `list.bin`, `acc.bin`, `console.log` |
| `run00.out`, `run01.out`, `resets_console.log` | what the run script printed; the consoles of the two resets |
| `chain.json`, `ff_map.json`, `rule.json` | the chain's closing, the description (`schemas/ff_map_v2.schema.json`) and the rule, as the chain wrote them |
| `chain.out`, `chain.times` | what the chain printed; when |
| `status_seen.json` | `host/status_seen.py` over the two runs |

`tests/test_board_evidence.py` (`test_the_chain_that_says_which_place_is_which_of_1776_probes`)
assesses the chain again from the stored results, holds its three files to what the
programs give now and to the schema, and holds it to what is written here.
