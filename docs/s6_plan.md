# S6, the grading and the report: plan (proposed and agreed on 2026-12-29, all sixteen points as recommended: section 14)

This is step 6 of `docs/roadmap.md`, the last: the grading, the report, and the end of this project. On 2026-12-29
the owner closed step 4 and asked for this proposal. Sections 1 to 12 are the proposal. Section 13 lists what is the
owner's to decide, each point with what the author recommended. Sections 1 to 13 are left as they were put to the
owner. Section 14 has the decision, and what is built under it follows, a section for each part. No line of this
file is a go-ahead for a push, and S6 uses no board.

One thing of 2026-12-29 that no plan has set down yet. What was pushed that day has in it the serial number of the
card, as U-Boot prints it (`evidence/board_F8B3_2026-12-28/`). The names of the two boards and the numbers their dies
give were public before. The push was on the owner's word; of the serial number the author had not asked first, and
said so afterwards. **The owner, the same day: the serial number of the card and those of the boards may be
public.**

## 1. What S6 is to deliver

The proposal's table of stages has S6 as "Grading against prjxray-db; the report", writing nothing to configuration
memory, with "a list of differences" as its output. The roadmap adds three things — the rule of S5 held to every
SLICEL site, which was made ahead of S6 on 2026-12-28; the figure of which part of the bits is located; and what of
the scope was not done, said plainly — and ends: "S6 closes zynq-selfmap. The tree is tagged; what follows copies
from it and does not change it."

**Where that stands.** The proposal put the grading at the end. It did not go so: on the owner's decisions each stage
was graded at its own close (section 2.1). No table of this project waits for a grade. What is left is to bring
together, to count, to say what was not done, and to close:

1. **The list of differences, in one place** (section 3): what the gradings found, in both directions, and what they
   did not compare. Today it is spread over nine grade files and five plans.
2. **The count** of which part of the bits is located, made again with block RAM in it (section 6).
3. **The description named in one place** (section 7): which files are the description that the proposal's first
   sentence speaks of, each with its hash, its label and what held it.
4. **The report** (section 8): one document a reader can take without the plans.
5. **The close** (section 12): what is still owed from the stages before, done or said not done (section 9); the
   suite in one process; the documents; the owner's word; the tag.

Two questions more are the owner's, because each would add something no stage did: whether the map of the check
bits is held to a published formula (section 4), and whether anything more is measured where a rule is wrong or
silent (section 5). I recommend the first, which is small, and not the second.

## 2. What is known going in

### 2.1 The gradings that are made

| what | graded | by | stored | differs |
|---|---|---|---|---|
| S1b: the frame addresses of block types 0 and 1 | 2026-11-15 to 2026-11-18 | `host/grade_s1b1.py`, `grade_s1b2.py`, `grade_s1b3.py` | a `grade.json` beside each of four chains (`evidence/s1b1r_…`, `s1b2b_…`, `s1b3_…`, `s1b4_…`) | nothing: 5,144 addresses |
| S2: LUT RAM, the shift registers, the rule | 2026-11-26 | `host/grade_s2.py` | `evidence/s2_grade_2026-11-26/` | nothing |
| S3: flip-flops, the rule | 2026-12-04 | `host/grade_s3.py` | `evidence/s3_grade_2026-12-04/` | no measured place; the rule, at 700 sites that were not measured |
| S5: the cells of LUTs | 2026-12-21 | `host/grade_s5.py` | `evidence/s5_grade_2026-12-21/` | nothing |
| S5: the rule at the sites not measured | 2026-12-28 | `host/grade_s5_rule.py` | `evidence/s5_rule_grade_2026-12-28/` | nothing |
| block RAM: both tables, and the database's lines the other way | 2026-12-25 | `host/grade_bram.py` | `evidence/bram_grade_2026-12-25/` | nothing |

The database is prjxray-db at `0a0adde` (2021-12-14), in a checkout beside the tree. Each grade file names the files
of the database it read, with their hashes.

S4 and the write side of block RAM have no grade: they locate nothing new, and of what the device does with a write
the database says nothing. Nothing of the second die was held to the database (the owner,
`docs/second_board_plan.md`, section 11).

**The gradings are made again at every run of the whole suite.** For each of the five grades since S2 a test runs
the grader on the stored description, with the database beside the tree, and holds the stored file to what the
grader says (`TheGradeThatIsStored` in `tests/test_grade_*.py`; where there is no such checkout the test is skipped).
The suite of 2026-12-29 ran them: its two skipped tests are others.

### 2.2 The count as it stands

`host/located.py` counts in the way the owner fixed on 2026-12-21 (`docs/s5_plan.md`, section 24, point 3). What it
printed that day is stored (`evidence/s5_grade_2026-12-21/located.json`): 62,960 of the 16,625,408 bits of block
types 0 and 1 located by measurement, 0.38 %; 825,296 said by a rule and not measured; the check bits of block type
0 apart. It has nothing of block RAM, and it does not part what a rule says by what the database bears out. Both
were left to S6.

### 2.3 What the stages before handed to S6

| from | what |
|---|---|
| `docs/s2_review.md`, F4 | at the next grading the grader's first output is committed as it comes, before anything is changed in what it reports |
| `docs/s2_plan.md`, section 35, point 3 | before S6 "the complete set" of mutants once. Changed on 2026-11-25 (section 55 there: before a grading, every mutant the tool has never judged); the owner set the complete set aside on 2026-12-05 (`docs/s4_plan.md`, section 18, point 2), and no stage since has run it. Each of the 6,999 mutants of the list has a verdict of the tool, and all are killed |
| `docs/s4_plan.md`, section 27 | the 700 sites of S3's rule; a message of the write guard that names the wrong word; the console program, which has the serial device written in it and does not close its log; the cost of the mutant tool's copies; whether the stored runs live in the repository |
| `docs/s5_plan.md`, section 24, points 3 and 4 | the count made again when block RAM is done; the map of the check bits not held to a published formula "in this grading" |
| `docs/s5_plan.md`, sections 30 and 31 | the count parted by what the database bears out; one sentence at the head of `host/grade_s5_rule.py` that is not exact |
| `docs/bram_plan.md`, sections 26 and 72.8 | small things of the console and of the sender; the linker script of `probes/ret2uboot`; the paths of one machine; schemas for the later products; small things in three tools; a known limit of `bram_b`; how block type 1 enters the count; that the write side has no grade, and the report says on what it stands |
| `docs/second_board_plan.md`, sections 10 and 18 | the second die's result is half-open; the bit a write to block RAM needs stands on two dies and on no database; B2 located nothing new |
| `docs/roadmap.md`, step 6 | the figure of what is located; what of the scope was not done, said plainly; the tag |

## 3. The grading: one list, and no comparison made again

**No table is graded again, and no new comparison with the database is proposed.** Every description this project
stored has its grade (section 2.1), each made once, on a plan committed before the database was opened for it. A
second grading of the same tables against the same checkout could say only what the tests say at every run of the
suite.

**What S6 makes is the list**, as a part of the report, each line with the grade file and the key it is taken from.
By the stored grades it has this form:

- **Differs: one thing.** The rule of S3 names the eight bits of a slice by the kind of the site. In the database
  they go by the place of the site in its tile. At the 700 SLICEL sites that are the first of a tile of two SLICEL
  sites the rule's slice is one bit off at each position. None of them was measured, and they lie in columns for
  which the rule names no frames. **Nothing that was measured differs, in any stage.**
- **The database has it, and this project has no place for it** — of the kinds in scope: the cells of the LUTs at
  the 400 SLICEM sites of four columns of sites and at the 600 SLICEL sites of six, and the flip-flops at the 2,200
  sites of 22 columns. These are columns in which no step measured a site, so no rule names their frames.
- **This project has it, and the database has no line for it**: which stage of a shift register is which bit; the
  map of the thirteen check bits, and when bit 5 of the status shows; the bit a write to block RAM needs, of which
  7,680 places read one; the 112 frames of block type 2; and what the device does — it does not write the second
  frame of a stream, a read moves outputs of block RAMs, half of the places of a shift register keep no write.
- **Not compared, by decision**: the graph of S5.6, which was held to the design's own nets (the owner,
  2026-12-20); the second die (the owner, 2026-12-28); the check bits and a formula (section 4).
- **Out of scope, and so not compared**: routing, I/O, clocking, the settings of a slice and of a memory. No grader
  compares them.

The numbers above are those of the stored grades as the plans have them. The report takes each from its file.

## 4. The check bits and a published formula

S5 found thirteen bits of a frame that move with its content and are no cells, bits 0 to 12 of word 50. From frames
the device gave it solved a map: which word of thirteen bits each other place of a frame adds to them
(`evidence/check_word_2026-12-17/`). 3,208 places have a word. Eleven have none, all in word 50, because no stored
frame has one of them set. From the map it is said beforehand after which reads bit 5 of the status shows. It was
said, and came so, at each of the 9,263 records of S5's writes, at each of the 21,672 reads of the read side of
block RAM and at each of the 8,266 records of its write side. On the second die it came out the same.

The author expects that the thirteen bits are the error-correcting code of a frame of this family, for which
published open programs have a formula. On 2026-12-21 the owner decided that the map is not held to such a formula
"in this grading" (`docs/s5_plan.md`, section 24, point 4). S6 is the last place where it can be.

**It would be no grading by the proposal's words.** Section 3 of the proposal names one source for grading,
prjxray-db. A formula in the source of a program is another source. So it is the owner's to allow, and wherever it
is told it is told as what it is: a comparison with a published formula, apart from the grades.

**What would be compared**, fixed here before the source is opened: for each of the 3,208 places, the word the map
has and the word the formula gives for a frame with that one place set. Of the eleven places without a word the
formula's words are listed, and nothing is held. If the two differ throughout and agree under another order of the
thirteen bits or of the bits of a word, that is told as a difference, with the reading named, as the graders do.

**The source**: the Project X-Ray tools, whose checkout lies beside the tree at `c9f02d85`; the grading of S3 read
two files of one of its fuzzers afterwards (`docs/s3_plan.md`, section 54). By the names of its files it has the
formula in `lib/xilinx/xc7series/ecc.cc` and vectors in a test beside it. No program of this project reads them,
and neither was opened for this proposal.

**What it costs**: one program of the size of `host/located.py`, which writes the formula again in its own lines
and says where it is from, with the notice its licence asks for; its tests, on made-up maps and with the source's
own vectors if it has them; its mutants, once; a line in `NOTICE`. No board. It is run once on the stored map, and
what it prints is committed as it comes.

**What I say beforehand**: no difference at the 3,208 places. The reasons: every word of the map has an odd number
of ones and no two are alike, so that one bit turned over, or two, never leaves the thirteen bits right, which is
what a check of that kind is built for; and bit 5 is `PCFG_SEU_ERR` by UG585's name. If it differs, the map is not
changed. It is what the device showed, and the formula is then not this device's.

*The other way:* not made. The report then says on what the map stands — the device, two dies, and what was said
beforehand — and that the author's expectation was held to nothing.

## 5. The sites at which a rule is wrong or silent

Four sets of sites have no measured place, and no rule gives them one that the database bears out:

| | sites | what is so there |
|---|---|---|
| flip-flops at the first site of a tile of two SLICEL sites | 700 | the rule's slice is one bit off (the grade of S3); the rule names no frames for their columns |
| flip-flops at the other sites of the 22 columns of sites that S3 did not measure | 1,500 | the rule names no frames for their columns; its other parts hold in the database |
| LUT RAM in four columns of sites (X0, X4, X6, X8) | 400 | the rule names no frames for these columns; its other parts hold in the database |
| LUTs of SLICEL sites in six columns of sites (X1, X2, X3, X5, X7, X9) | 600 | the rule names no frames for these columns; its other parts hold in the database |

**I do not propose to measure any of them.** A measurement needs a new design for each, built and brought to the
card, a board, and steps of the weight of S3.4 or S5.3. And it would be made after the database's lines for exactly
these sites have been held against the rules by the graders of this project; whatever it found would have to say
so. What the device was asked is told. Where it was not asked, the report says which rule speaks, whether the
database bears the rule out, and that the device was not asked.

**The rules are left as they are stored.** The proposal has it so: a grade is never edited back into the
description. The report says of S3's rule what its grade found, and names the 700 sites.

*The other way:* a step on the board before the close, on a proposal of its own and with its own words for the
board.

## 6. The count, made again

`host/located.py` and what it printed on 2026-12-21 stay as they are: that figure is a record. The count of S6 is
**a program of its own**, `host/located_s6.py`, which takes the reading of the descriptions from the older one.

The way of counting, to be fixed before the program is written, as on 2026-12-21:

1. **Over** the bits of the frames of block types 0 and 1 that the census has, 16,625,408, **and over each block
   type apart**: 12,488,448 and 4,136,960. The two are so unlike that one figure without the other two misleads.
   Block type 2, 112 frames that read zero, stays outside, as before.
2. **Located by measurement**, each bit once: what the count of 2026-12-21 has, and the cells of block RAM. The
   table of `bram_a` is counted first (BRAM.2, confirmed by BRAM.3), the table of `bram_b` after it (BRAM.7,
   confirmed by BRAM.8), and the program says how many places of the second are new. I expect none.
3. **Said by a rule and not measured**: as before, and now **parted by the stored grades** into what the database
   bears out and what it does not. The program reads the grade files. It reads no database.
4. **Apart, as before: the check bits**, thirteen a frame — now of both block types, since the map held at every
   read of block type 1 that the stage on block RAM made.
5. **Apart, and new: bits of which this project found what the device does with them, and not what they are.** The
   bit a write to block RAM needs: the places where it was sent as zero in a write that was kept, counted from the
   stored products of BRAM.14, BRAM.17 and BRAM.18, and the 7,680 places of its kind, which read one in every
   reading. The other 31 bits between two memories, at the one pair where each was asked. The 140 bits of S3 that
   change and follow no flip-flop, and its six that change between two captures of one state. **None of these is
   counted as located.**
6. **A second table, over the kinds in scope**: of the cells of LUTs at SLICEM sites, of the cells of LUTs at SLICEL
   sites, of the flip-flops and of the cells of block RAM that the part has, how many are located by measurement,
   how many a rule gives that the database bears out, and how many have no place. The count of sites is taken from
   the stored grades, and so it is the database's: this table is no closed-book figure, and says so.

**What I say beforehand**: 2,274,800 bits located by measurement, 13.7 % of all — 62,960 of block type 0, which is
0.50 % of it, and 2,211,840 of block type 1, 53.5 % of it; of the 825,296 places a rule gives, all borne out and
none differing; 66,872 check bits.

The program prints JSON and writes nothing. Its first output on the stored files is committed as it comes
(`evidence/s6_count_<date>/`), and a test holds the stored file to the program, as with a grade. Its tests are on
made-up files; its mutants are judged once (section 10).

## 7. The description, named in one place

The proposal's first sentence asks for "a structure description that carries its evidence". It exists, as files of
several forms, each in the directory of the step that made it:

| kind | the files | a schema file |
|---|---|---|
| frame addresses | `census/frame_census_17A6.json` | yes |
| LUT RAM | `evidence/s2_5b_17A6/ram_map.json`; S2.3's, of one site | yes |
| shift registers | `evidence/s2_4b_17A6_2026-11-23/srl_map.json` | yes |
| flip-flops | `evidence/s3_4_part2_17A6/ff_map.json`; S3.3's, of one site | yes |
| LUTs of SLICEL sites | `evidence/s5_2_17A6/table.json` | yes |
| block RAM | `evidence/bram_2_17A6/table.json` and `table.bin`; `evidence/bram_7_17A6/`, the same two | no |
| what takes a write | the write maps of S4.3 and S4.4e; the write tables of S5.4, S5.5 and BRAM.14; the cells of BRAM.17; the places of BRAM.18 | the first two |
| the rules | `rule.json` of S2.5, S3.4 and S5.2 | no |
| the check bits | `evidence/check_word_2026-12-17/check_word.json` | no |
| the connections of one design | `evidence/s5_6b_17A6/graph.json` | no |

Proposed: **an index**, `description/index.json`, with a `README.md` beside it. For each of these files it has the
path, the sha256, the kind, the number of entries, the label the file carries, the step that made it, and what held
it since: a confirming step, a write, the grade, the second die. **No stored file is moved, copied or changed.** One
test holds every hash and every count of the index to the files. The index is no host program, so it has no
mutants.

Not proposed: one description in one form. It would be a new program and a new schema over 2.27 million entries, it
would say nothing the files do not say, and the copied schema of the proposal's section 4 has no place for most of
them (the note of 2026-11-22 there).

**Schemas for the later products** were left for S6 by `docs/bram_plan.md`, section 26, point 11. I propose none. A
schema here was what a chain held its own output to as it wrote it. A schema written afterwards, for files that no
program writes again, guards nothing. The index says which files have one.

## 8. The report

One document, `docs/report.md`, for a reader who has not read the plans. It brings no new result: every number in
it is taken from a stored file or from a section that is closed, and it names where.

Its parts:

1. What was asked, and the answer on one page.
2. The method: the prober on the PS and PCAP; states, candidates, a table, a content that confirms it, a write; that
   nothing is graded before it is stored; the safety check by rule.
3. What is located, kind by kind: how many by measurement, the file, what confirmed it, whether a write turned it,
   what the second die said, and for each **where the question came from and where the evidence came from** (the
   owner's ruling of 2026-12-26; `docs/bram_plan.md`, section 47.6).
4. The grading: each grade, its date, the database's commit; then the list of section 3.
5. The count of section 6: the three figures side by side, and the table over the kinds in scope.
6. What the device does that no table says: bit 5 and the check bits; the second frame of a stream; a read and the
   outputs of block RAM; the places of a shift register that keep no write; the bit a write to block RAM needs.
7. What was said beforehand and did not hold: the eight memories of S2.5, the slice of S3, the order of the frames
   in S5.2, the two halves of a block RAM. And what stopped: the halted chains, which are kept as records.
8. What was not done, held against the proposal: its scope, line by line; its nine open questions, each with where
   it stands; and what the stages before left owed (section 9).
9. What can be claimed: the proposal's section 9 and its limits — one type of device, two dies, one database, a
   search of the literature as of 2026-12.
10. What it cost: runs, time on the board, programs, tests, mutants.
11. What comes after: routing, and a device without a PS, each a project of its own.

**The style** is that of `README.md` and `docs/results.md`: short sentences, one statement each. **The length**:
under 400 lines. `README.md` keeps its form; its table of stages, its count and its list of documents are brought
up to date, and it points to the report.

**The labels.** "Half-open" has two senses in this tree: the proposal's, "also uses what value our own design put
there" (S5, block RAM), and B2's, "the tables of the first board are the reference". The stored files carry the
labels their programs wrote, and are not changed. The report gives no bare label: of each result it says the two
things of part 3. The table of names in `README.md` gets both senses.

**Before the report is put to the owner its numbers are traced**: each number to its file and its key, and the
trace kept as a table in this plan. No test reads the report.

## 9. What is owed from the stages before

| | owed | from | proposed |
|---|---|---|---|
| 1 | a grader's first output committed as it comes | `docs/s2_review.md`, F4 | done so for the count, and for the comparison of section 4 if it is made |
| 2 | the complete set of mutants before S6 | `docs/s2_plan.md`, section 35 | not run: set aside since 2026-12-05, and each mutant has its verdict (section 2.3). The mutants of the new programs once |
| 3 | small things of the console and of the YMODEM sender | `docs/bram_plan.md`, section 26, point 8 | not done: they are the programs that drive a board, and no run follows in this project |
| 4 | `host/uboot_console.py` has the serial device written in it and does not close its log | `docs/s4_plan.md`, section 27 | not done: the same |
| 5 | a message of the write guard names word 9 where another word is the one | `docs/s4_plan.md`, section 27 | not done: it was for a next image, and there is none |
| 6 | the linker script of `probes/ret2uboot` | `docs/bram_plan.md`, section 26, point 8 | not done: the probe is not built again |
| 7 | the paths of one machine; small things in three tools | `docs/bram_plan.md`, section 26, point 11 | not done. `README.md` says what a reader needs beside the tree |
| 8 | in `bram_b`, a change of port B in the clock edge in which a change of port A is taken is not counted | `docs/bram_plan.md`, section 26, point 9 | not done: the bitstream is not built again |
| 9 | schemas for the later products | `docs/bram_plan.md`, section 26, point 11 | none (section 7) |
| 10 | the mutant tool copies all of `evidence/` for each copy of the tree | `docs/s4_plan.md`, section 27 | not done |
| 11 | one sentence at the head of `host/grade_s5_rule.py` is not exact | `docs/s5_plan.md`, section 31 | left: the program stays what the tool judged and what made the grade |
| 12 | the tree on the mutant server is at an old commit | `docs/bram_plan.md`, section 72.6 | nothing: the server is not used again for this project |
| 13 | whether the stored runs live outside the repository | `docs/s4_plan.md`, section 27 | the owner's. I propose that they stay: the tests judge every stored run again from the tree, and the tag then holds all of it (1.9 GB in the tree) |
| 14 | the 700 sites of S3's rule | `docs/s4_plan.md`, section 27 | section 5 |
| 15 | the labels of what S2 stored | `docs/s2_review.md`, F1 | section 8, the labels |
| 16 | the lines of `proposal.md` marked *Status* | | brought to the close: the table of stages, the count in its section 9, the open questions |

Rows 3 to 12 are each listed in the report, part 8. None of them is done here, because each would change a program
of record at the close, and none matters without a further run on a board or a further use of the tool. If the
owner wants one of them done, it is a change of a program, with its tests and its mutants, before the tag.

## 10. What has to be built, the order, and what it costs

1. **The owner's decisions** on section 13, committed before anything is built.
2. **S6.0, the count**: `host/located_s6.py` and its tests; its mutants listed, and judged by the tool once; then
   the program run once on the stored files, and what it prints committed as it comes; a test of the stored file.
3. **S6.1, the check bits and the formula**, if the owner allows it: the source opened; the program, its tests and
   its mutants as in S6.0; run once on the stored map; what it prints committed as it comes.
4. **S6.2, the index** of the description, and its test.
5. **S6.3, the report**, the trace of its numbers, and the documents.
6. **S6.4, the close** (section 12).

What it costs:

- **Programs**: one, or two with section 4, each between `host/located.py` (123 lines) and `host/grade_s5_rule.py`
  (249 lines) in size. No program of record is changed.
- **Tests**: of the order of 15 to 40 for each program, and one file for the index.
- **Mutants**: the two programs nearest in kind have 14 (`host/located.py`) and 73 (`host/grade_s5_rule.py`); the
  73 took the tool two minutes in two copies on this machine. Where the new ones are judged, and at what cost, is
  put to the owner when the lists are known.
- **The suite in one process**, once, at the close: 43 minutes on 2026-12-29.
- **No board, no card, no image, no design, no Vivado.**

## 11. What S6 will not do

- It measures nothing.
- It changes no table, no rule and no stored run.
- It does not say that a place is right where neither the device nor the database was asked.
- The count is a count and no grade. And 13.7 % is no measure of how much of the device is understood: 97 % of the
  bits it counts are the content of block RAM.
- No new search of the literature. The statement stays "not found in a search as of 2026-12", with the limits that
  the proposal's section 9 gives, and no claim of being first is made.
- Nothing of routing, and nothing for a device without a PS. The roadmap has both as projects of their own.

## 12. The close

- **The suite in one process**, on the tree with everything in. By the owner's rule of 2026-12-28 it is run then
  without asking.
- **The documents**: `README.md`; `docs/results.md`, a last part for S6; `docs/roadmap.md`; `docs/README.md`;
  `proposal.md`, its last lines marked *Status*; `NOTICE`, if section 4 is made.
- **The report is put to the owner. The owner closes S6, and with it the project.**
- **The tag**: an annotated tag on the commit of the close. I propose the name `v1.0.0`. It is pushed with that
  commit, on the owner's word. No release page is made on GitHub unless the owner asks for one.
- **After the tag** `main` is left as it is. A fault found later in a document or in a result is told in a file of
  errata, in a commit after the tag. The tag is not moved, and no stored run is changed. The two branches of
  experiments stay as they are, public and not merged (`docs/bram_plan.md`, section 72.7).

## 13. For the owner

1. **The names.** "S6" for the stage, S6.0 to S6.4 for its parts, this file as it is named, the report as
   `docs/report.md`, the count as `host/located_s6.py`. *(Recommended; any other name is as good.)*
2. **No table is graded again, and no new comparison with the database is made; S6 makes the list** (section 3).
   *(Recommended.)* *The other way:* each grader run once more by hand, and its output stored beside the old. It
   shows nothing that the tests do not show at every run of the suite.
3. **The map of the check bits is held to a published formula** (section 4), in S6, as a comparison of its own and
   no grade, with its source named. *(Recommended: it is small, S6 is the last place for it, and without it the
   report leaves what the thirteen bits are as the author's expectation.)* *The other way:* never, and the report
   says on what the map stands.
4. **Nothing more is measured where a rule is wrong or silent** (section 5); the 700 sites of S3's rule and the
   columns that no rule names are reported. S6 uses no board. *(Recommended.)* *The other way:* a step on the board
   before the close, on a proposal of its own.
5. **The way of counting is section 6**, fixed now: a program of its own; three figures, and never the one alone;
   the bits of its point 5 apart, and not counted as located; the second table over the kinds in scope.
   *(Recommended.)*
6. **The description: an index and one test** (section 7); no description in one form; no new schema.
   *(Recommended.)* *The other way:* a table in the report and nothing more, with hashes that no test holds.
7. **The report: `docs/report.md`**, the eleven parts of section 8, in the style of `README.md`, under 400 lines,
   its numbers traced. *(Recommended.)*
8. **The labels**: no bare label in the report; both senses of "half-open" in the README's table of names; no
   stored file changed. *(Recommended.)*
9. **What is owed: section 9 as it is proposed** — rows 3 to 12 not done, and each listed in the report.
   *(Recommended.)*
10. **The stored runs stay in the repository** (section 9, row 13). *(Recommended.)*
11. **Mutants: those of the new programs, once.** Where they are judged, and at what cost, when the lists are known.
    **The suite in one process: at the close.**
12. **No new search of the literature**; the report's statement is "as of 2026-12". *(Recommended.)* *The other
    way:* the search brought forward once more before the report is written. Its notes are kept outside this
    repository.
13. **A review from outside before the close** is the owner's to call for. If there is one, it is of the tree at
    the commit of the report, and each of its points is held to the source before anything is taken from it, as
    before.
14. **The tag: `v1.0.0`, annotated, on the commit of the close; no release page.** *(Recommended; the name is the
    owner's.)*
15. **After the tag**: `main` left as it is; errata in a file, in commits after the tag; the tag not moved.
    *(Recommended.)*
16. **Each push on a word of its own**, as before. This proposal is committed and not pushed.

## 14. Decided (the owner, 2026-12-29)

**The owner's word**, on the proposal as it stands in `4e01d24`: "All as recommended. It may begin. The mutants, if
there are any, are run on this machine."

**So all sixteen points of section 13 are as recommended**, and this is the plan:

- The names are as proposed: S6, its parts S6.0 to S6.4, `docs/report.md`, `host/located_s6.py` (point 1).
- No table is graded again, and no new comparison with the database is made. S6 makes the list of differences from
  the stored grades (point 2).
- **The map of the check bits is held to the published formula**, in S6.1, as a comparison of its own and no grade,
  with its source named (point 3). With this the owner allows that source for it: the formula as the Project X-Ray
  tools have it. It is opened when S6.1 is begun, and not before.
- Nothing more is measured where a rule is wrong or silent. **S6 uses no board** (point 4).
- The way of counting is section 6, fixed with this section, before the program is written (point 5).
- The description gets an index and one test; no description in one form; no new schema (point 6).
- The report is `docs/report.md`, as section 8 has it, with its numbers traced (point 7); it gives no bare label,
  and the README's table of names gets both senses of "half-open" (point 8).
- Of what is owed, rows 3 to 12 of section 9 are not done and are listed in the report (point 9). The stored runs
  stay in the repository (point 10).
- **The mutants of the new programs are judged once, on this machine** (point 11; the owner said where with the
  decision). What a run costs is said in the record of its part before it is begun. The suite in one process is run
  at the close.
- No new search of the literature (point 12). No review from outside is called for now (point 13).
- The tag is `v1.0.0`, annotated, on the commit of the close, with no release page; after it `main` is left as it
  is, and errata go in a file (points 14 and 15). **The tag is made when the owner closes S6, and not before.**
- Each push is on a word of its own (point 16). Nothing is pushed now.

**S6.0, the count, is begun** on the owner's word of the same day. The order is section 10: the count, the check
bits and the formula, the index, the report, the close.

**What was said beforehand stands as it is written**: of the count in section 6, of the formula in section 4. This
section is committed before either program is written, before the source of the formula is opened, and before
either is run on what is stored.

## 15. S6.0, the count (2026-12-29): 2,274,800 bits located by measurement; one figure said beforehand did not hold

**What is built.** `host/located_s6.py` (467 lines), a program of its own, as section 6 has it; `host/located.py` is
not changed. Every part of the count is a set of places, a place being a frame, a word and a bit. It prints JSON and
writes nothing, and it reads no database: what it says of the database it takes from the stored grades.
`tests/test_located_s6.py` has 49 tests, 45 on a made-up device and four on what is stored.

**Its mutants**, judged once each on this machine, as the owner said. The cost was put at about five minutes. That was
said to the owner before the run and not written here before it, as section 14 has it.

| | mutants | judged on | took | |
|---|---|---|---|---|
| all but the reading of the stored files | 146 | `be6b242` | 02:39:50Z to 02:41:31Z | all killed (`evidence/host_checks/mutants_2026-12-29_located_s6.txt`) |
| the reading of the stored files, which only a test of the stored output can judge | 11 | `c23f17b` | 03:17:35Z to 03:19:42Z | all killed (`evidence/host_checks/mutants_2026-12-29_located_s6_2.txt`) |

**The run of record**: 2026-12-29T02:42:39Z to 02:42:47Z, on `55f0550`, exit 0. What it printed was committed as it
came (`54026ec`), and a test holds the program to it, byte for byte. `evidence/s6_count_2026-12-29/` has the output
and `RESULT.md`, with all the figures. The three that belong together:

| | all | block type 0 | block type 1 |
|---|---|---|---|
| the bits counted over | 16,625,408 | 12,488,448 | 4,136,960 |
| **located by measurement**, each bit once | **2,274,800** (13.68 %) | **62,960** (0.504 %) | **2,211,840** (53.47 %) |
| said by a rule and not measured; the stored grades bear out each | 825,040 (4.96 %) | 825,040 (6.61 %) | 0 |

Beside them: 66,872 check bits; 7,897 places at which a behaviour was seen and of which it is not known what they are,
counted as located nowhere; 13,450,799 bits, 80.9 %, of which the count says nothing.

**What section 6 said beforehand held, but for one figure.** The bits located, the parts of each block type, the check
bits, no new place in the second table of block RAM, and no place of a rule that differs from the database: so. **The
places a rule gives and nothing measured are 825,040, and not 825,296.** S2.4 had measured the shift registers at
`SLICE_X34Y70`, a site in a column of sites the rule of the LUT RAM names, and its 256 places are the 256 the rule
gives there. The count of 2026-12-21 counted by sites, and took from the sites of a rule only those that the rule's
own descriptions have; so these 256 bits stood in both of its parts. What it says of the bits located by measurement
is right. The three rules give 888,000 places in all: 62,960 measured, which is everything located in block type 0,
and 825,040 not.

I had taken the figure of 2026-12-21 over into sections 2 and 6 without making it again. Those sections stay as they
were put to the owner. The other documents that carry the figure have a note with a date: `docs/s5_plan.md` (sections
25, 26 and 30), `docs/results.md`, `README.md`, `proposal.md` (a *Status* line), and the records of the two gradings
of S5.

**Where the program does otherwise than section 6 has it:**

1. By places, and not by sites, for what a rule says. Section 6 has "as before" there, and before it was by sites. The
   older figure is printed beside the new one.
2. The lists of S3.2 are read as well as those of S3.4. Section 6 names the 140 and the six bits of S3.4; S3.2 has 141
   and six of the same two kinds. Together they are 176 places and 12, two of them in both.

**What was seen before the run of record.** Section 6 and section 10 have the program's first output on the stored
files committed as it comes. **That is not quite what was done**: I wrote the program against the stored files, and it
had printed the whole count three times (02:19Z, 02:20Z and 02:28Z) before its mutants were judged. What is committed
is the first output of the finished program. Between the first of the three and the output of record only the form of
two tables changed, and no count; `RESULT.md` says what. For a count over files that were stored and graded long
before, nothing hangs on it. For S6.1 it would: there the program is written, tested and judged on made-up maps, and
the stored map is given to it once, after that.

**Tests run on this tree**, each file in a process of its own: the count's (49), the older count's (14), the mutant
tool's (44), the audit of the stored runs (10), and those that look at every program or every test file
(`test_scratch_dirs`, `test_stage_designs`, `test_grade_s5`, `test_grade_s1b1`, `test_s1b2`, `test_s1b3`,
`test_bram_predict`, `test_bramb_predict`, and one test each of `test_build_ready`, `test_s5_6_chain` and
`test_bramw_host`): all OK. The suite in one process is run at the close.

**Next is S6.1**: the source of the formula is opened, and not before this section is committed.

## 16. S6.1, the check bits and a published formula: fixed before the source is opened (2026-12-29)

Section 4 says what is compared, with which source, and what I expect. The owner allowed that source with the decision
of section 14. No program of this project has read it, and neither of its two files has been opened for this project.
What section 4 leaves open is fixed here, and this section is committed before the source is opened.

**The program** is `host/check_word_formula.py`. It has the formula in its own lines, and names in its head the
source, its commit and its licence. It reads the stored map (`evidence/check_word_2026-12-17/check_word.json`) and no
other file, and it prints JSON and writes nothing. It is called no grader, because by the proposal's words it is none.
Tests hold which programs may name the project the source is of; it is added to their lists, with the reason beside
it.

**The comparison.** For each of the 3,208 places the map has a word for: the map's word, and the word the formula
gives for a frame of 101 words in which that place alone is set. The words of a frame are counted from 0 in the order
the device gives them, the bits of a word by their value, and the thirteen bits by their value as bits 0 to 12 of word
50 — as the map has it, and as the source has it where the source says so. **The result is the number of places at
which the two are the same**, and the list of those at which they are not.

**The other orders** are made whatever the first gives, and are printed beside it: the words of a frame from the last
to the first, the bits of a word from the last to the first, the thirteen bits from the last to the first, alone and
together — seven in all — and for each the number of places at which the words are the same. If the first differs,
they say whether an order alone is the reason. An agreement under one of them is told as a difference, with its order
named.

**What is listed, and held to nothing**: the formula's word at each of the eleven places the map has none for; and
what the formula gives at the thirteen places of the check itself.

**The end of the program**: 0 if no place differs, 1 if one does, and 2 if the map is refused — because it is not a
map as `host/check_word.py` writes it — and nothing is compared.

**The order of the work**, and here it is kept to the letter: this section committed; the source opened; the program
written, with its tests on made-up maps and with the vectors of the source, if it has them; its mutants listed; all of
it committed; the mutants judged once; the program then given the stored map, once; what it prints committed as it
comes; then the record. **The program is not run on the stored map before that, in any form.** The map itself is not
new to me: this project made it, and I looked at eight of its words today when I read the form of the file.

**What a run of the mutants costs**: I expect 40 to 60 of them, and two to three minutes on this machine in eight
copies. The program is small and its tests take less than a second.

## 17. S6.1, made (2026-12-29): the formula gives the word of the map at all 3,208 places

**The source was opened** at 2026-12-29T03:23:21Z, after section 16 was committed (`33e7469`):
`lib/xilinx/xc7series/ecc.cc` at `c9f02d85`, the test beside it, and the licence of that project (ISC). Nothing else
of it was read for this.

**The program** is `host/check_word_formula.py` (150 lines), as section 16 has it, with the notice of its source;
`NOTICE` names the source. Three tests that say which programs may name that project let this one name it and hold it
to every other word they held it to. `tests/test_check_word_formula.py` has 18 tests on made-up maps, among them the
six vectors of the source, and two of what is stored. Once by hand, outside the tree, the source itself was compiled:
it and the program gave the same check for 7,234 made-up frames, each of the 3,232 single places among them.

**Its mutants**: 63, once, on this machine, on `37d7296`, 03:29:46Z to 03:32:56Z. 62 were killed. One had no result:
it made a test fail that compares two lists of 3,232 numbers, `unittest` sets such a failure out line against line,
and after 131 seconds that had not ended. I ended that process by hand and the tool wrote the mutant down as broken.
Two tests now compare the first places that differ with none, which asks the same; so the 62 verdicts stand. The one
was judged by itself on `03c0891`: killed. (`evidence/host_checks/mutants_2026-12-29_check_word_formula.txt`, and
`…_formula_2.txt`.) Section 16 expected 40 to 60 mutants and two to three minutes.

**The stored map was given to the program once**, for the first time, on `dde3213` with the tree clean, 03:33:38Z to
03:33:39Z, exit 0. What it printed was committed as it came (`3e92145`), before it was read:
`evidence/check_word_formula_2026-12-29/`, with `RESULT.md`.

**What came: 3,208 places compared, the same word at 3,208, none different.** So section 4 was right beforehand. With
the words of a frame, the bits of a word or the thirteen bits counted from the other end, alone or together, the same
word comes at 8, 0, 52, 0, 0, 0 and 0 places. The formula's words at the eleven places the map has none for are
listed, and held to nothing.

**What the report may say of it**: that the thirteen bits are, at these places, the error-correcting code of a frame
as the tools of Project X-Ray have it; that the map was made from the device and stood without the formula; and that
this is a comparison with a published source and no grade. Not that the device computes it so, nor that it corrects
anything. The map is not changed.

**Tests run**, all OK: with the program and its list of mutants in, those that look at every program or every test
file, or that say which programs may name what — `test_mutants_tool` (44), `test_s1b2` (28), `test_s1b3` (24),
`test_grade_s5` (36), `test_grade_s1b1` (5), `test_check_word` (12), `test_stage_designs` (8), `test_scratch_dirs`
(3), `test_bram_predict` (5), `test_bramb_predict` (4), and one or two each of `test_build_ready`, `test_s5_6_chain`
and `test_bramw_host`; and with what is stored in, the new file (20), the audit of the stored runs (10), and
`test_scratch_dirs`, `test_check_word` and `test_mutants_tool` again.

**Next is S6.2**, the index of the description.

## 18. S6.2, the index of the description (2026-12-29)

**What is there**: `description/index.json`, `description/README.md`, and one test file, `tests/test_description.py`.
The index names 24 files; two of them have a second one, the places of the block RAM as bytes. For each it has what
section 7 asks for: the path, the sha256, the kind, the number of entries, the label the file carries, the schema file
if there is one, the step that made it, and what held it since. **No stored file was moved, copied or changed.** The
index has no result of its own.

**Four things more than section 7 has**, because without them the index could be read as saying more than it does:

- Each number stands with the place it has in a file, as a path of keys, so that a test can look it up; and so does
  what each confirming step, write, grade and run of the second die said.
- What a file was *not* held to stands beside what held it: that no place of a flip-flop was written, that the graph
  was not made on the second die, that the database says nothing of a write.
- The two files of S2.5 carry a note beside their label. By the words of the proposal, which site a place belongs to
  is half-open there (`docs/s2_review.md`, F1); the files say `closed-book` and are left so.
- The section of the plan that tells each step.

**The test** holds every hash, every number, every label and every section to the files; every schema file to the
files it is for; and the table of the README to the index. It counts the places of the two tables of block RAM from
their bytes: 2,211,840 each, all different. And it looks through `census/` and `evidence/` for any file of a kind the
index names that is not in it. There is none; the copies the second die's chains wrote are named where they held the
first.

**Whether the test sees a mistake** was tried by hand, outside the tree: each of the 298 hashes, numbers, labels and
sections of the index was changed, one at a time, and the test failed at each. By section 7 there are no mutants: the
index is no host program.

**Seen on the way**: one schema of `schemas/` is kept to by no file, the one that was copied at the beginning
(`self_map_v2`). The test says so by name. The proposal's section 4 has why.

**Tests run**: the new file (10 tests, 3 seconds), `test_scratch_dirs` (3) and `test_mutants_tool` (44), which look at
every test file. All OK.

**Next is S6.3**, the report.
