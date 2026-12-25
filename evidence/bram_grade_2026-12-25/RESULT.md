# The grading of block RAM (2026-12-25): nothing differs

Called by the owner on 2026-12-25. What is compared and how was written beforehand (`docs/bram_plan.md`, section 34,
commit `8b6a01d`), the owner's decisions on it in section 35 (`74b23cf`), and the grader was built and its mutants
judged (`a4ac393`, `29b2317`; `evidence/host_checks/mutants_2026-12-25_grade_bram.txt`) before anything of the
database's files for block RAM was opened. The form of those files was looked at first, on a word of its own, with
every number struck out (`form.json`; section 37), and the grader was not changed after it. This is not a run of the
board.

| | |
|---|---|
| the grader | `host/grade_bram.py` (it takes the reading of tiles and lines from `host/grade_s2.py`) |
| its output, as it came | `grade.json` (sha256 `86bc8415…9adc`): the grader's first and only run against the database, 2026-12-25T08:48:37Z, exit 0, on `707e98b` |
| the form, as it came | `form.json` (sha256 `9142559a…0b63`): 2026-12-25T08:22:29Z, exit 0, on `29b2317` |
| the database | prjxray-db, commit `0a0addedd73e7e4139d52a6d8db4258763e0f1f3` (2021-12-14), directory `zynq7`; the checkout of the gradings of S2, S3 and S5 |
| files of it that were read | `xc7z010/tilegrid.json`, and the eight files of the two types of tile that hold block RAM: `segbits_bram_l.db`, `segbits_bram_l.block_ram.db`, each with a second file named `origin_info`, and the same four of `bram_r` (their sha256 are in `grade.json`) |
| graded | `evidence/bram_7_17A6/table.json` and `table.bin` (the halves, `bram_b`), `evidence/bram_2_17A6/table.json` and `table.bin` (the sites of 36 Kb, `bram_a`), and the rule and the pairs of `evidence/bram_8_17A6/confirmed.json` — as stored; none is changed |
| agrees | 6 statements |
| differs | none |

The database is one more witness, not the answer.

## The comparisons

### 1. The cells — 2,211,840 of 120 halves

**2,211,840 of 2,211,840 lie where the database puts that cell of that half.** All 120 halves agree at every one of
their 18,432 places; none has the database's places in another order, none lies at the places of the other half of
its tile. The table has a place for every cell and the database a line for every cell.

| | cells | agree |
|---|---|---|
| data (bits 0 to 15 of a word) | 1,966,080 | 1,966,080 |
| parity (bits 16 and 17) | 245,760 | 245,760 |
| `BRAM_L`, the first half of a tile | 737,280 | 737,280 |
| `BRAM_L`, the second | 737,280 | 737,280 |
| `BRAM_R`, the first | 368,640 | 368,640 |
| `BRAM_R`, the second | 368,640 | 368,640 |

**Those are all four places a half has in the database's tiles**, and each of the three columns of sites agrees for
itself (737,280 cells each). The numbers were read as in the gradings before; under the three other readings no
entry would agree.

**The number of a cell.** The table numbers a cell by the address and the bit of the word a port of 18 bits gives;
the database numbers it by the bit of `INIT_yy` or `INITP_yy`. The two were tied by the relation the generator of
the design uses (UG473; held on the device by BRAM.8), written before the database was opened: bit 16j+i of
`INIT_yy` is bit i of word 16yy+j, and bit 2j+i of `INITP_yy` is bit 16+i of word 128yy+j. All cells agree under it,
with no exchange: not the address from the other end, not the bits of a word from the other end, not the parity
before the data.

**The site of a memory** is the build's record of it (`pl/bram_b/build.json`); the table names none otherwise.

### 2. The sense — 2,211,840 cells

The table has no cell inverted: a cell that holds one reads one. None of the database's lines of content is marked
with its "!". **2,211,840 of 2,211,840 agree.**

### 3. The sites of 36 Kb, through the rule of halves — 2,211,840 cells of 60 sites

The table of `bram_a` was made from another design, by other runs. Each of its cells — bit b of the word of 36 bits
at an address — was made the cell of a half by the rule BRAM.8 confirmed (bit b is bit b/2 of half b mod 2, at the
same address), and held to the database's place for that cell of that half. **2,211,840 of 2,211,840 agree**, and
the two tables count alike. The rule has a half for each of the 36 bits and each of the 60 sites.

### 4. The other way round — the database's 2,211,840 lines of content

Each line of content the database has for each of the 120 halves its grid names was held to the places of the table
of `bram_b`. **All 2,211,840 lie at a place of the table; none lies elsewhere; no two share a place; no place of
the table is left unnamed.** The database has no half the table has not, and no line of content was passed by. So
the table is neither short of the database nor longer than it.

### 5. The pairs — 60 sites of 36 Kb

**60 of 60**: the two halves the description names for a site of 36 Kb are the two halves of the tile the database
gives that site, the first of them the first of the tile.

## The second file of each pair

Section 37 found each file twice and 74,640 words that were not read as a frame and a bit. After the grading the
files were looked at: a file named `origin_info` has the lines of its fellow with one more word on each, the name
of what the line came from; taken as sets of lines the two are the same. 74,640 is the number of their lines. The
grader read both, and they put no cell at two places.

## No grade: the places that read one whatever the memories held

BRAM.1 and BRAM.6 found ten places in each of the 768 frames — bit 17 of ten words — that read one whatever the
memories held: 7,680. The grader lists what the database has there, as its word.

**The database's files of content have no line at any of them**: the 36,864 lines of a type of tile name 288 bits
of each of a tile's frames, and bit 17 of the tile's fifth word is not among them.

**The 60 the grader counts are not lines of block type 1.** `grade.json` has `of_them_at_a_bit_of_a_line_of_the_database: 60`,
one a tile, under three names of the files that hold no content. The grader reads a line of those files as if its
frame were a frame of block type 1, and says so in its own description. They are not: those files name only frames
26 and 27, the last two of the 28 frames of the tile's other entry, of block type 0, and their names are of
settings and of the sources of address inputs. That a bit of theirs has the number of a place that reads one says
nothing of that place. **So the database says nothing of the 7,680 places**, as it said nothing of the like places
of S2 and S3; what they are is not known here.

The count is left in `grade.json` as it came. The grader is not changed: the listing is no grade, its description
says what it does, and a change would make the stored grade no longer what the grader says.

## What was not compared

As `grade.json` lists it: the settings of a memory (the lines of block type 0 above; none is located by this
project); that outputs move when frames are read and what a design in use is given; bit 5 of the status and the map
of the check bits; that the reads left the cells alone; the candidates and predictions on the way. These are what
the device does, and the database has no lines for them.

**Not shown by this grading**: that a write to these places changes a cell — nothing was written to block RAM
through configuration memory (the write side is not begun); anything of a second die; anything of another device.
The database's lines for this device are made from its makers' own measurements of other parts and a grid for this
one; that the two agree is two witnesses agreeing.

## After it

The second board's step is made by an author who has now seen the database's lines for block RAM; its proposal
carries that note (section 34).
