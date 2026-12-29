# The grading of S5 (2026-12-21): nothing differs

Called by the owner on 2026-12-21. What is compared and how was written beforehand (`docs/s5_plan.md`, section 23,
commit `ff818cf`), the owner's decisions on it in section 24 (`7007dab`), and the grader was built and its mutants judged
(`a9f171a`; `evidence/host_checks/mutants_2026-12-21_s5_grade.txt`) before the database's lines for LUTs were opened.
This is not a run of the board.

| | |
|---|---|
| the grader | `host/grade_s5.py` (it takes the reading of tiles and lines from `host/grade_s2.py` and `host/grade_s3.py`) |
| its output, as it came | `grade.json` (sha256 `060cee52…ec3f`): the grader's first and only run against the database, 2026-12-21T15:20:51Z, exit 0 |
| the database | prjxray-db, commit `0a0addedd73e7e4139d52a6d8db4258763e0f1f3` (2021-12-14), directory `zynq7`; the checkout of S2's and S3's grading |
| files of it that were read | `xc7z010/tilegrid.json`, `segbits_clbll_l.db`, `segbits_clbll_r.db`, `segbits_clblm_l.db`, `segbits_clblm_r.db` (their sha256 are in `grade.json`) |
| graded | `evidence/s5_2_17A6/table.json` and `rule.json` — as stored; neither is changed |
| agrees | 4 statements |
| differs | none |

The database is one more witness, not the answer.

## The comparisons

### 1. The cells — 32,768 of 512 LUTs at 128 SLICEL sites

**32,768 of 32,768 lie where the database puts that cell of that LUT.** All 512 LUTs agree at every one of their 64
places; none has the database's places in another order, none lies at the places of another LUT. Each position has
8,192 cells and all agree. By the type of tile and the place of the site in it, as the database names them:

| type of tile, site | cells | agree |
|---|---|---|
| `CLBLL_L`, the first site | 4,096 | 4,096 |
| `CLBLL_L`, the second | 4,096 | 4,096 |
| `CLBLL_R`, the first | 4,608 | 4,608 |
| `CLBLL_R`, the second | 4,608 | 4,608 |
| `CLBLM_L`, the second (the SLICEL beside a SLICEM) | 7,168 | 7,168 |
| `CLBLM_R`, the second | 8,192 | 8,192 |

**Those are all six places a SLICEL site has in the database's tiles**: no kind was left unsampled, as one was in S3.
The 23 columns of sites agree each for itself.

The site and the position of a LUT are the build's record of its cell (`pl/s5a/build.json`); the table names none
otherwise. The numbers were read as in S2's and S3's grading; under the three other readings no entry would agree.

**The address.** The design's record has the pins locked in the order of the address (`I0` at `A1` up to `I5` at
`A6`), and the cell of address a is the database's `INIT[a]` at all 32,768: the numbering is the same, with no exchange
of address lines.

### 2. The sense — 32,768 cells

The table has no cell inverted: a cell that holds one reads one. None of the database's lines for these cells is
marked with its "!". **32,768 of 32,768 agree.**

### 3. The rule at the sites measured

The grader's own reading of `rule.json` gives the table's place at 32,768 of 32,768 cells, and so the database's.
**The rule at the 2,772 SLICEL sites that were not measured is not held here**: the owner left it to S6
(`docs/s5_plan.md`, section 24, point 2). Nothing here says that the rule is right at a site that was not measured.

## What was not compared

As `grade.json` lists it: the rule at sites not measured; the 44 cells of LUT RAM of S5.5 (graded in S2); that a cell
takes a write (the device's behaviour); the graph of S5.6 (held to the design's nets); the map of the check bits and
bit 5, which were not held to a published formula; the candidates of S5.1 and the prediction of S5.2.

## A count beside the grade: what part of the bits is located

`located.json` is what `host/located.py` prints (sha256 `446db330…da52`). It reads no database. The way of counting is
the owner's decision of the same day (section 24, point 3); the count is made again in S6.

| | bits | of a million |
|---|---|---|
| the frames of block types 0 and 1 (5,144 frames) | 16,625,408 | |
| **located by measurement**, each bit once | **62,960** | **3,787** |
| said by a rule and not measured | 825,296 | 49,641 |
| the check bits of the frames of block type 0, apart | 50,232 | |

*2026-12-29: 825,040, and not 825,296. S2.4 had measured 256 of these places, and the count had them in both lines
(`evidence/s6_count_2026-12-29/RESULT.md`). The bits located by measurement are right.*

Located by measurement: 28,160 cells of LUT RAM, 256 places of shift registers, 1,776 places of flip-flops, 32,768
cells of ordinary LUTs. With this grading every one of them has been held to the database, and none differs.

## What the grading ends

The author has now seen where the database puts the cells of the LUTs of SLICEL sites. Anything measured of them from
here on is not closed-book for its author, and says so: the part the second die is to find again "from nothing"
(`docs/roadmap.md`, step 4) will carry that note, as the owner accepted (section 24, point 5).
