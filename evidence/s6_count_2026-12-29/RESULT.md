# The count of S6 on what is stored (2026-12-29): 2,274,800 bits located by measurement, 13.7 % of all

S6.0 of `docs/s6_plan.md`. The way of counting is section 6 there; the owner agreed it on 2026-12-29 (section 14,
commit `64699d4`), before the program was written. This is a count, and no grade. It is no run of the board.

| | |
|---|---|
| the program | `host/located_s6.py`, as in `be6b242`. It takes the lists of the descriptions and of the rules, and the reading of a description, from `host/located.py` |
| its output, as it came | `located.json` (sha256 `3d603c15…2e68`): 2026-12-29T02:42:39Z to 02:42:47Z, on `55f0550`, exit 0. It was committed (`54026ec`) before it was read into any document. A test makes the count again and holds what it prints to this file, byte for byte |
| what it read | files of this repository: the census, six descriptions of block type 0 and two tables of block RAM, three rules, the four grades of these, three products of the write side of block RAM, two lists of S3, and the map of the check word. No database and no bitstream |
| the mutants | 157, each judged once on the development machine, all killed: 146 on `be6b242`, before this run (`evidence/host_checks/mutants_2026-12-29_located_s6.txt`), and on `c23f17b`, after it, 11 of the part that reads the stored files, which only a test of the stored output can judge (`evidence/host_checks/mutants_2026-12-29_located_s6_2.txt`) |

## The count

Every part is a set of places; a place is a frame, a word and a bit. Block type 2, 112 frames that read zero, is not
counted over.

| | all | block type 0 | block type 1 |
|---|---|---|---|
| frames | 5,144 | 3,864 | 1,280 |
| the bits counted over | 16,625,408 | 12,488,448 | 4,136,960 |
| **located by measurement**, each bit once | **2,274,800** (13.68 %) | **62,960** (0.504 %) | **2,211,840** (53.47 %) |
| said by a rule, and not measured | 825,040 (4.96 %) | 825,040 (6.61 %) | 0 |
| the check bits, 13 a frame | 66,872 (0.40 %) | 50,232 (0.40 %) | 16,640 (0.40 %) |
| apart, and located nowhere | 7,897 (0.05 %) | 186 | 7,711 (0.19 %) |
| in none of these parts | 13,450,799 (80.91 %) | 11,550,030 (92.49 %) | 1,900,769 (45.95 %) |

**The two block types are so unlike that the figure for all of it misleads if it stands alone.** Of block RAM's own
block type more than half of the bits are located; of the block type that holds the logic and the routing, one bit in
two hundred.

The stored grades bear out each of the 825,040 places that a rule gives, and none differs. They are said by a rule and
not measured all the same: the device was not asked there.

### Located by measurement

| description | its label | places | counted here |
|---|---|---|---|
| cells of LUT RAM, one site (S2.3) | closed-book | 256 | 256 |
| cells of LUT RAM, 110 sites (S2.5) | closed-book | 28,160 | 27,904 |
| places of the shift registers (S2.4) | closed-book | 256 | 256 |
| places of flip-flops, one site (S3.3) | closed-book in its programs | 8 | 8 |
| places of flip-flops, 222 sites (S3.4) | closed-book in its programs | 1,776 | 1,768 |
| cells of ordinary LUTs, 128 sites (S5.2) | half-open | 32,768 | 32,768 |
| cells of block RAM, the design `bram_a` (BRAM.2, confirmed by BRAM.3) | half-open | 2,211,840 | 2,211,840 |
| cells of block RAM, the design `bram_b` (BRAM.7, confirmed by BRAM.8) | half-open | 2,211,840 | 0 |

The label is the word of the file itself. What each word means is in the plan of its stage. A place that an earlier
line has is not counted again: the site of S2.3 is one of the 110 of S2.5, the site of S3.3 is one of the 222 of S3.4,
and the two tables of block RAM have the same places.

### Said by a rule, and not measured

| rule | places it gives in the columns of sites it names | measured at its own sites | measured by another description | said and not measured |
|---|---|---|---|---|
| LUT RAM at SLICEM sites (S2.5) | 281,600 at 1,100 sites | 28,160 at 110 | 256 at one site | 253,184 |
| flip-flops at sites of both kinds (S3.4) | 17,600 at 2,200 sites | 1,776 at 222 | 0 | 15,824 |
| ordinary LUTs at SLICEL sites (S5.2) | 588,800 at 2,300 sites | 32,768 at 128 | 0 | 556,032 |
| the three | 888,000 | 62,704 | 256 | 825,040 |

Before a rule's places are counted, the program holds two things. At the sites the rule's own descriptions measured,
the program's reading of the rule gives back the places they measured and no other. And the stored grade of the rule
compared exactly as many places, at as many sites, as the rule gives at the other sites. Both hold for all three.

## What was said beforehand, and what came

| section 6 said, before the program was written | what came |
|---|---|
| 2,274,800 bits located by measurement, 13.7 % of all | so |
| 62,960 of them of block type 0, 0.50 % of it; 2,211,840 of block type 1, 53.5 % of it | so |
| no place of the second table of block RAM is new | so |
| 66,872 check bits | so |
| the places a rule gives: all borne out by the grades, none differing | so |
| there are 825,296 of these that were not measured | **not so: 825,040** |

**Where the 256 come from.** The rule of the LUT RAM names the column of sites X34. S2.5 measured one site of it,
`SLICE_X34Y66`. The day before, S2.4 had measured the shift registers at `SLICE_X34Y70`, a site of the same column:
256 places, and they are exactly the 256 places the rule gives for that site (a test holds it). The count of
2026-12-21 counted by sites: it took from the sites of the rule those that the rule's own descriptions had measured,
S2.3's and S2.5's, and the site of S2.4 is of neither. So these 256 bits stood in both of its parts: located by
measurement, and said by a rule and not measured. The first is right, and the second is not.

What follows from it:

- The count of 2026-12-21 is right in the bits located by measurement, 62,960. The places that a rule gives and that
  nothing had measured were 825,040 and not 825,296: 49,625 of a million and not 49,641.
- The three rules give 888,000 places, and 62,960 of these are measured: all that is located in block type 0. The rest
  is 825,040. With the older figure the sum is 256 too large.
- No grade is touched. The grading of S2 compared these 256 places twice, once as S2.4's and once as the rule's, and
  they agreed both times.
- `host/located.py` and what it printed on 2026-12-21 (`evidence/s5_grade_2026-12-21/located.json`) are records and
  stay as they are. The output here has both figures (`counted_by_sites_as_on_2026_12_21`). The documents that carry
  the older one get a note with a date.

## Apart, and located nowhere

These are bits of which the project saw something the device does, and does not know what they are. **None of them is
counted as located.**

| | places | |
|---|---|---|
| of the kind of the bit a write to block RAM needs: no cell of a memory, and it reads one in every reading | 7,680 | bit 17 of ten words in 768 frames; both tables have the same places |
| of these, those shown to be such a bit: sent as zero, a cell kept the write | 66 | BRAM.18: 1 place, 4 writes. BRAM.17: 7 places, 14 writes. BRAM.14: 60 places, 960 writes; two of the 60 are BRAM.17's |
| the other bits between two memories, at the one pair where each was asked in a write of its own | 31 | no cell kept its write with one of them |
| bits of block type 0 that changed at a capture, read the same at every capture, and follow no probe | 176 | the search under the design `s3a` (S3.2): 141. The search under `s3b` (S3.4): 140, of which 105 are among the 141 |
| bits of block type 0 that read otherwise in two captures of one state | 12 | six in each of the two searches, and none in both |

Two places are in both of the last two lines: word 95, bit 4 and word 96, bit 2 of the frame `0x00400a9f`. They
changed and stayed the same under `s3a`, and did not stay the same under `s3b`. In one search no bit is in both lists.
Of the 21 pairs of parts in this file no other pair shares a place.

## Over the kinds in scope

How many of each kind the part has is the database's count, taken from the stored grades. So **this table is no
closed-book figure.**

| | the part has | located by measurement | given by a rule and borne out by the database | with no place |
|---|---|---|---|---|
| cells of LUTs at the 1,500 SLICEM sites | 384,000 | 28,416 (7.4 %) | 253,184 (65.9 %) | 102,400 (26.7 %), at 400 sites |
| cells of LUTs at the 2,900 SLICEL sites | 742,400 | 32,768 (4.4 %) | 556,032 (74.9 %) | 153,600 (20.7 %), at 600 sites |
| flip-flops at these 4,400 sites | 35,200 | 1,776 (5.0 %) | 15,824 (45.0 %) | 17,600 (50.0 %), at 2,200 sites |
| cells of block RAM | 2,211,840 | 2,211,840 (100 %) | 0 | 0 |

A site has no place here when it lies in a column of sites that no rule names. The 700 sites at which the grading of
S3 found the rule one bit off are among the 2,200 of the third line.

## Where the program does otherwise than section 6 has it

1. **It counts places, and not sites times bits.** Section 6 has "as before" for what a rule says, and the count
   before was by sites. The program was to part these places by what the grades say of them. For that it makes the
   places, and so the 256 showed.
2. **It reads the list of S3.2 as well.** Section 6 names "the 140 bits of S3 that change and follow no flip-flop, and
   its six that change between two captures of one state". These are of the search under `s3b`. The search under `s3a`
   has lists of the same two kinds, 141 and six, and they are counted with them.

## What was seen before this run

The program was written against the stored files, and it was run on them while it was being written. Two runs ended in
an error of the program, one was timed, and three printed the count (2026-12-29, 02:19Z, 02:20Z and 02:28Z). **So the
run of record was not the first look at the result.** After the first of the three, these things were changed: a line
of the write side has each of its places once, and not once for each cell; the table of the kinds has the number of
sites; and some lines of the program are simpler. No count changed with it. The output of record is, byte for byte,
that of 02:28Z.

## What this count does not say

- **Not what the bits in none of the parts are.** The settings of the logic in scope are among them, and the routing,
  I/O and clocks, which were never in scope. It is not known here how many of them the device uses at all.
- **Not that a place a rule gives was measured.** The database bears it out; that is one more witness. The device was
  not asked.
- **Not what a second die says.** The files counted are those of `17A6`. The second board read a part of the same
  places again and found the same (`docs/second_board_plan.md`, section 17); that adds no place and is not counted.
- **Not that a located bit takes a write.** S4, S5 and BRAM say it of the cells they wrote.
