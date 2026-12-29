# The rule of S5 at the sites that were not measured (2026-12-28): nothing differs

Called by the owner on 2026-12-28, ahead of S6. It is comparison 4 of `docs/s5_plan.md`, section 23 (commit `ff818cf`,
2026-12-21), which the owner left to S6 that day (section 24, point 2). How it is made was written beforehand (section
28, commit `e237574`), and the program was built and its mutants judged (`f8ed120`;
`evidence/host_checks/mutants_2026-12-28_s5_rule.txt`) before the database was opened for it. This is not a run of the
board. The grade of 2026-12-21 (`evidence/s5_grade_2026-12-21/`) is not changed, and nothing that S5 stored is.

| | |
|---|---|
| the program | `host/grade_s5_rule.py` (it takes the reading of the rule from `host/grade_s5.py`, and the reading of tiles and lines from `host/grade_s2.py` and `host/grade_s3.py`) |
| its output, as it came | `grade.json` (sha256 `950a1ec7…4e18`): the program's first run against the database, 2026-12-28T15:46:00Z to 15:46:16Z, exit 0. The program is not changed after it; a test runs it again where the database lies beside the tree and holds what it says to this file, byte for byte |
| the database | prjxray-db, commit `0a0addedd73e7e4139d52a6d8db4258763e0f1f3` (2021-12-14), directory `zynq7`; the checkout of the earlier gradings, with nothing changed in it |
| files of it that were read | `xc7z010/tilegrid.json`, `segbits_clbll_l.db`, `segbits_clbll_r.db`, `segbits_clblm_l.db`, `segbits_clblm_r.db` — the five files of the grade of 2026-12-21, with the same sha256 (in `grade.json`) |
| held | `evidence/s5_2_17A6/rule.json`, as stored; the sites measured are those of `evidence/s5_2_17A6/table.json`, by the build's record |
| agrees | 4 statements |
| differs | none |

The database is one more witness, not the answer.

## The sites

The database has 2,900 SLICEL sites, in 29 columns of sites of 100. The stored table has 128 of them; **2,772 were not
measured**, as section 23 had counted. The rule names 23 columns of sites, those that were sampled. It does not name
six: X1, X2, X3, X5, X7 and X9.

## 4a. Sites not measured, in a column of sites the rule names — 2,172 sites, 556,032 cells

For each of the four LUTs of a site and each of the 64 addresses: the place the rule gives — frame address, word and
bit — against the place the database gives for that cell of that LUT.

**556,032 of 556,032 lie where the database puts them.** Every one of the 2,172 sites agrees at each of its 256
cells. The rule gives a place for every cell, and the database has a line for every cell. Under the three other
readings of the database's numbers no cell would agree.

| type of tile, site | sites | cells | agree |
|---|---|---|---|
| `CLBLL_L`, the first site | 284 | 72,704 | 72,704 |
| `CLBLL_L`, the second | 284 | 72,704 | 72,704 |
| `CLBLL_R`, the first | 282 | 72,192 | 72,192 |
| `CLBLL_R`, the second | 282 | 72,192 | 72,192 |
| `CLBLM_L`, the second (the SLICEL beside a SLICEM) | 472 | 120,832 | 120,832 |
| `CLBLM_R`, the second | 568 | 145,408 | 145,408 |

Each of the 23 columns agrees for itself: thirteen with 94 sites not measured, ten with 95.

## 4b. Sites not measured, in a column of sites the rule does not name — 600 sites

The rule has no column of frames for X1, X2, X3, X5, X7 and X9, so it gives no place there. Held are the parts of it
that need no column, each for itself, from the places the database gives for the 256 cells of a site.

| part of the rule | sites at which it holds |
|---|---|
| the half | 600 of 600 |
| the word | 600 of 600 |
| the position | 600 of 600 |
| the moves | 600 of 600 |
| the frames by the place in the pair (added by section 28, before the database was opened) | 600 of 600 |

**All four parts that section 23 names hold at 600 of 600 sites, and so does the fifth.** The parts could be read at
every site: the database has a line for each cell, in a frame the census has.

By the type of tile and the place of the site in it: `CLBLL_L`, the first site, 100; `CLBLL_L`, the second, 100;
`CLBLM_L`, the second, 100; `CLBLM_R`, the second, 300. Each of the six columns for itself: 100 of 100.

**This does not give the rule a place at these 600 sites.** It still names no column of frames for the six columns of
sites, and this comparison does not supply one: the program prints no place of the database where nothing differs,
and none was looked at. What it says is that every part of the rule that can be asked without a column holds there.

## The kinds of place

| type of tile, site | sites measured | sites not measured |
|---|---|---|
| `CLBLL_L`, the first site | 16 | 384 |
| `CLBLL_L`, the second | 16 | 384 |
| `CLBLL_R`, the first | 18 | 282 |
| `CLBLL_R`, the second | 18 | 282 |
| `CLBLM_L`, the second | 28 | 572 |
| `CLBLM_R`, the second | 32 | 868 |

**Every kind of place among the sites not measured is a kind that was measured.** The rule speaks of no kind it never
saw. That is what failed in S3, where the rule was wrong at the one kind no probe had stood at.

## What was said beforehand

Section 28: no difference — in 4a every cell where the database puts it, in 4b all five parts at every site, and no
kind of place that was not measured. **It held in every point.** The same section said that reasons of this sort had
not held three times before (S2.5, S3, S5.2); this time they did. The sites of S5 were chosen after S3 so that no
kind of place was left unseen (section 4), and they take in every row of the device. One comparison that agrees does
not make the next rule right.

## What was not compared

As `grade.json` lists it: the sites that were measured (the grade of 2026-12-21 holds them); the sense in which a cell
reads at a site that was not measured — the rule is of the place of a cell; that a cell at such a site takes a write,
of which the database says nothing; and the count of what is located.

## Beside the grade: what a rule says, and the database

The count of what is located is not made again here (`host/located.py` is not changed; it is made again in S6). It
has 825,296 bits as "said by a rule and not measured", of three kinds. With this grade each kind has been held to
the database, and none differs:

| | bits | held to the database |
|---|---|---|
| LUT RAM, 990 sites not measured in the 11 columns measured | 253,440 | the grading of S2 (2026-11-26) |
| flip-flops, 1,978 sites not measured in the 22 columns measured | 15,824 | the grading of S3 (2026-12-04) |
| ordinary LUTs, 2,172 sites not measured in the 23 columns measured | 556,032 | this grade |

*2026-12-29: 256 of the 253,440 had been measured, by S2.4 at `SLICE_X34Y70`; so 825,040 places are said by a rule and
not measured (`evidence/s6_count_2026-12-29/RESULT.md`). What was held to the database is as the table has it.*

The 700 sites at which S3's rule is wrong lie in columns that count does not take in. Nor does it take in the 600
sites of 4b, where the rule gives no place.

## What the comparison ends

The author has now had the database's lines for LUTs held against every SLICEL site of the device, and knows that
they follow the rule's parts in the six columns below X10 too. Where the frames of those six columns lie was not
printed, looked at or kept. Anything measured of the LUTs of SLICEL sites from here on is not closed-book for its
author, as since 2026-12-21, and says so: the part the second die is to find again "from nothing"
(`docs/roadmap.md`, step 4) carries that note, as the owner accepted (section 24, point 5).
