# The grading of S3 (2026-12-04): everything measured agrees; the rule said more than it measured at 700 sites

Called by the owner on 2026-12-04 with the close of S3. What is compared and how was written and committed beforehand
(`docs/s3_plan.md`, section 53, commit `e211f13`), before the grader was written and before the database's lines for
flip-flops were looked at again. This is not a run of the board.

| | |
|---|---|
| the grader | `host/grade_s3.py` (it takes S2's reading of tiles and lines from `host/grade_s2.py`) |
| its output, as it came | `grade.json` (sha256 `8b5d759f…0c25`), committed in `21952b0` — the grader's second run; its first, to a scratch file, had been read before (see "How `grade.json` came to be stored") |
| the database | prjxray-db, commit `0a0addedd73e7e4139d52a6d8db4258763e0f1f3` (2021-12-14), directory `zynq7` |
| files of it that were read | `xc7z010/tilegrid.json`, `segbits_clbll_l.db`, `segbits_clbll_r.db`, `segbits_clblm_l.db`, `segbits_clblm_r.db` (their sha256 are in `grade.json`) |
| graded | `evidence/s3_3_17A6_2026-12-01/ff_map.json`, `evidence/s3_4_part2_17A6/ff_map.json` and `rule.json` — as stored; none is changed |
| agrees | 15 statements |
| differs | 3 statements, one finding: the rule's slice of SLICEL at the 700 SLICEL sites that are the first of a tile of two |

The database is one more witness, not the answer.

## The comparisons of section 53

### 1. The flip-flops of S3.4 — 1,776 at 222 sites

**1,776 of 1,776 lie where the database puts that position's initial value at that site** — 888 at the 111 SLICEM
sites, 888 at the 111 SLICEL sites, and of each kind of flip-flop all (SLICEM: `FDRE` 232, `FDSE` 224, `FDCE` 216,
`FDPE` 216; SLICEL: `FDRE` 224, `FDSE` 224, `FDCE` 216, `FDPE` 224). All 222 sites agree at every one of their eight;
none is "the same places in another order", none at the places of the tile's other site. The site and position of
each flip-flop are the build's record of its cell; the map names none otherwise.

The numbers were read as S2's grading read them: the tile's first frame address plus the line's frame; the line's bit
counted from the tile's first word, 32 to a word, bit 0 the least significant. Under the three other readings **no
entry would agree** (0 of 1,776 each): the agreement is of the reading named.

### 2. The flip-flops of S3.3 — 8 at `SLICE_X10Y77`

**8 of 8 agree**; under the other readings none would.

### 3. The sense as loaded

**1,784 of 1,784 places read, as loaded, the opposite of their initial value.** The grader takes for each position the
line named `ZINI` (it takes no other by its construction, so that every line it used has that name says nothing by
itself); a position of every site graded has one. That `ZINI` is set where a flip-flop's initial value is zero was
section 53's expectation from the database's documentation, and was checked after the grading against prjxray's own
source (below): its fuzzer of flip-flop configuration sets the bit to one minus the initial value. So the two agree,
for both kinds of site and all four kinds of flip-flop. Listed beside and not counted: all 1,784 read in that same sense after every capture (readback, which the
database does not describe).

### 4. The rule, part by part

| part | held against | agree | differ |
|---|---|---|---|
| the slice, SLICEM | the lines of `CLBLM_L.SLICEM_X0` and `CLBLM_R.SLICEM_X0` (1,500 sites, 111 measured) | 8 of 8 positions in both | 0 |
| the slice, SLICEL | `CLBLM_L.SLICEL_X1`, `CLBLM_R.SLICEL_X1` (1,500 sites, 111 measured); `CLBLL_L.SLICEL_X1`, `CLBLL_R.SLICEL_X1` (700 sites, none measured) | 8 of 8 positions in all four | 0 |
| the slice, SLICEL | `CLBLL_L.SLICEL_X0`, `CLBLL_R.SLICEL_X0` (700 sites, none measured) | 0 of 8 | **8 of 8**, in both |
| the half | the frame addresses of all 4,400 sites of both kinds | 4,400 | 0 |
| the word | the tiles' words, all 4,400 sites | 4,400 | 0 |
| the frame of its column (31 of 36) | the lines' frame, and the width of the census's column the place lies in, all 4,400 sites | 4,400 | 0 |
| the column as measured | the 2,200 sites of the 22 measured columns of sites | 2,200 | 0 |
| beside the LUT RAM | the database's lines of both at the 110 sites S2.5 and S3.4 measured: the frame before the lowest of the four, the LUT RAM's words | 110 | 0 |

**The one finding.** The rule gives one layout for each *kind* of site. Every SLICEM site S3.4 measured is the first
site of its tile (`SLICEM_X0`) and every SLICEL site the second (`SLICEL_X1`), each beside the other; the measurement
could not tell the kind of a site from its place in the tile. The database's lines go by the place: the first site of
a tile has the eight bits S3.4 found for SLICEM, whatever its kind, and the second those it found for SLICEL. So at
the 700 SLICEL sites that are the first of a tile of two SLICEL (`CLBLL_L`, `CLBLL_R`), the rule's slice of SLICEL puts
every position one bit off (`AFF` at bit 4 of the first word, the database at 3; and so on, as `grade.json` lists).
Section 53 said beforehand that these sites were not measured, that the rule spoke of them all the same, and that a
difference there would be reported as the rule's saying more than it measured. That is what it is. Nothing measured
differs.

### 5. Every site of the two kinds not measured — 4,178

- **In a measured column of sites: 1,978 sites, 15,824 flip-flops, all where the rule puts them** — the rule's frame
  (its column, its half, the 31st frame), its words and its slice, against the database, by type of tile and site:
  `CLBLM_L.SLICEM_X0` 395, `CLBLM_L.SLICEL_X1` 395, `CLBLM_R.SLICEM_X0` 594, `CLBLM_R.SLICEL_X1` 594.
- **In a column of sites not measured: 2,200 sites**, held on the parts that need no column. The half, the word and the
  frame of its column hold at all 2,200; the slice at 1,500 — all but the 700 of the finding above. Of these columns
  the database's column of the census is listed in `grade.json`, and nothing is held, as the rule said no line through
  the columns: X0/X1 19, X2/X3 20, X4/X5 21, X6/X7 23, X8/X9 24, X14/X15 35, X18/X19 37, X22/X23 40, X26/X27 43,
  X36/X37 50, X40/X41 52.

## What turned out otherwise than section 53 expected

- The finding above was foreseen as a place where the rule might differ, not as what the database would say.
- The files hold what was expected — a line named for each position and `ZINI`, in the frame and bits the
  descriptions name — and their numbers read as section 53 said. That `ZINI` is set where the initial value is zero
  was not in the files; it was checked afterwards in prjxray's source, as above (for a latch the sense is the other
  way; every probe is a flip-flop).
- Where the grader does otherwise than section 53 said, found in checking these documents after the push:
  - section 53 names `pl/s3b/design.json` as the build's record of where a probe was placed; the build's record is
    `pl/s3b/build.json` (and `pl/s3a/build.json` for S3.3), and that is what the grader reads. The design's file says
    what was asked for, not what was placed;
  - section 53 holds the frame "against the lines' frame and the tile's count of frames (36)"; the grader holds the
    width of the census's column in which the database's place lies, not `frames` of `tilegrid.json`. Read apart,
    after the grading: that count is 36 at all 2,200 tiles of these types, so the comparison as section 53 named it
    would have agreed too — but it is not the grader's, and is said here as read by hand.

## How `grade.json` came to be stored

The grader's first run wrote to a scratch file, and its sentences and counts were read then: the finding was known
before anything was committed. The tests of the grader were then finished (a site the database lacks was made to
lack its whole tile); the grader was not changed. Its second run wrote `grade.json`, which was committed with it in
`21952b0`; it is what the grader says now, byte for byte (rerun after the push), and a test holds it so. The commit's
message says "before it is read" and this file said "committed before it was read": both are wrong in that, and the
file is corrected here. Nothing in the comparisons rests on it, as the grader was not changed after its first run.

## What was not compared (section 53)

- The sense of a capture (listed in comparison 3), COR0 and capture itself, CTL0, restless bits, bit 5 of the status:
  what the device does, which the database does not describe.
- The candidates of S3.2 and of S3.4's part 1, and part 0's prediction: steps on the way, held in full by the
  descriptions graded.
- The 140 changed bits of part 1, the 100 of the frames `…1b9c` and `…1b9d` among them: no file that might say what
  they are was opened.
- The kinds of flip-flop and latches: the database's lines for them (`ZRST` among the lines of the files read, and
  others) were not compared; S3 did not look for where they lie.

## What was read of the database

Said as a fact of this grading. The grader reads `tilegrid.json` and the four `segbits` files whole when it runs; of
their lines it uses those of the flip-flops' initial values (16 for each type of tile: eight positions at each of two
sites) and, beside the LUT RAM, the
LUT content of the SLICEM sites. In looking at the files, the lines named `ZINI` of all four were shown, and of the lines of
the positions of flip-flops in `segbits_clblm_l.db` the last word of their names and how many there are — `ZINI` and
`ZRST`, 16 each — without their numbers; and the whole entries of `tilegrid.json` for two tiles, `CLBLL_L_X2Y0` and
`CLBLM_L_X12Y0`, to see the form. After the grading, in checking these documents: the count of frames `tilegrid.json`
gives the 2,200 tiles of these types (36 at every one), and, in prjxray's source (a checkout of
`github.com/f4pga/prjxray`, `c9f02d85`), the README of the fuzzer `011-clb-ffconfig` — its tables for `ZRST` and
`ZINI` and the headings that follow them — and the line of its `generate.py` that sets `ZINI`. The files named
`mask_…`, those for routing and every other file of the database were not opened. Anything measured of flip-flops from here on is not
closed-book for its author (section 53).

## What this does and does not say

- Every place S3 found for a flip-flop is where a database made in another way has that flip-flop's initial value,
  and in the same sense as loaded; the rule's half, word and frame hold at every site of both kinds of the part, its
  column wherever it was measured, and its slice wherever its words were measured and at every site in the same place
  of a tile as those.
- The slice is a matter of a site's place in its tile, by the database, and the rule's naming it by kind was more than
  S3.4 could tell. The rule is not changed (section 53); this is said here and in the plan.
- It says nothing of what writing these bits does: nothing has been written to configuration memory. That is S4.
- One database, one board.

## The grader

`host/grade_s3.py`, with 30 tests on a made-up device and database (`tests/test_grade_s3.py`): the comparisons, the
other readings, the database's "!" and lines of other names, the rule's parts each wrong by itself, a tile of two SLICEL,
the command's exit code, that it names no judge's program and writes nothing, and that the stored `grade.json` is
what it says of the stored descriptions (held only where the database lies beside the repository). The tests that hold
the database's name out of every other program take it among the graders (`tests/test_grade_s1b1.py`,
`tests/test_s1b2.py`). Its twenty mutants are in `tests/mutants.py`; the tool's run of them is
`evidence/host_checks/mutants_2026-12-04_grade_s3.txt`: all twenty killed by `test_grade_s3.py`, none survived.
