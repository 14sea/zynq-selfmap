# The second board, B2: plan (proposed and agreed on 2026-12-28, all eighteen points as recommended: section 11)

This is step 4 of `docs/roadmap.md`: what `17A6` found, asked of a second die. On 2026-12-28 the owner said which
board it is — the EBAZ4203 `F8B3` — and that it is used with the card `17A6` was used with, and asked for this
proposal. Sections 1 to 9 are the proposal as it was put to the owner, left as it was. Section 10 lists what was the
owner's to decide, each point with what the author recommended. Section 11 has the decision. Section 12 is the
record of B2.0, the host side, as it was built. No line of sections 1 to 12 is a go-ahead for a board or for a push.
Section 13 has the owner's word for the board, and what was done under it follows, a section for each part.
**The owner closed the step on 2026-12-29: section 18.**

Two things of 2026-12-28 that no plan has set down yet:

- The five commits `78c02b3` to `8ef3b91` (16 files changed since `3e5250f`) were pushed that day, on the owner's word.
- The owner's rule for the tests, said that day: the whole suite in one process is run before a stage is closed, and
  then without asking; in between — a program of its own added, a document, stored runs — only the test files that can
  see the change; a push in the middle of a stage does not wait for the suite. `docs/s5_plan.md`, section 31, has the
  case that brought it up.

## 1. What the step is to deliver

The roadmap: "What 'it holds' means is written and committed before the run: the tables of `17A6` — LUT RAM, shift
registers, flip-flops, the LUTs of S5, block RAM — and the map of the check bits, bit for bit on the second die." Most
of it a confirmation, as S5.3 was; a small part found again from nothing; and before it a list of what in the host
programs is of `17A6` alone.

Four questions, in this order:

1. **Do the tables of `17A6` hold on a second die**, each bit where the table has it and reading what the table says?
2. **Does the search come out the same when it is made again from nothing** on the second die? (S5.1, as the roadmap
   proposes.)
3. **Does the second die say the same of the bit a write to block RAM needs?** It is the one place this project
   located for which the database has no line, so `17A6` is its only witness so far (`docs/bram_plan.md`, section 72).
4. **Is a located cell the cell also when it is written, on the second die?** The roadmap's list does not have this
   question. It is proposed here, small (section 4, rows 13 and 14; point 6).

What "it holds" means is section 3. It is to be in git, agreed, before the first run.

## 2. What is known going in

### 2.1 The board and the card

Read at the prompt on 2026-12-28, with commands that read and nothing else — no design loaded, no file written, no
reset (`evidence/board_F8B3_2026-12-28/`):

- The prompt answers, and `version` gives the line the checks of `17A6` have: **the boot loader and its environment
  are on the card**. Nothing at the prompt names the board. That it is `F8B3` is the owner's word (section 7).
- `INT_STS` reads `0xa802000b`: no design is loaded. The device code and the PLL words of the PS are those of an
  XC7Z010 with FCLK0 at the divider the sets of this project hold a run to (`FPGA0_CLK_CTRL` `0x00400800`).
- The card is the 64 GB card of this project. Its first partition, the one the boot loader and the runs use, has
  512 MiB; it holds 575 files: 46 designs, 524 results of runs, one file a probe saved, four files of the boot
  loader. **About 130 MiB are free**, reckoned from the reading of 2026-12-24 and the 56 results added since.
- Each of the nine designs this proposal needs is on the card, with the size of the staged file: `carrier.bit`,
  `s2a.bit`, `s2b.bit`, `s3b.bit`, `s5a_zero.bit`, `s5a_one.bit`, `s5a_w16.bit`, `bram_a.bit`, `bram_b.bit`. A run
  holds the design it loads to the CRC-32 of the staged file before it configures the PL. **The card needs no new
  file**, so it stays in the board.

### 2.2 What in the host programs is of `17A6` alone

The list the roadmap asks for. Looked for on 2026-12-28 in the tree at `8ef3b91`.

| What | Where | What it means for a second die |
|---|---|---|
| Names of directories | 65 of the 153 programs under `host/` name `17A6`, in 143 lines; 68 of the lines are constants: where a step keeps its runs and where it takes what the step before it left | Every chain takes `--dir`, and the run script takes `--out`: a run of the second die is stored elsewhere with no program changed. What a run is planned from and judged by stays the stored product of `17A6`. That is right: to the second die it is the database |
| The census | `census/frame_census_17A6.json` | Every list of reads is made from it. The second die is asked at the addresses `17A6` has, and at no other |
| The frames of the carrier | `data/known_frames_17A6.json`: read on `17A6` by zynq-psmap on 2026-08-29 | The known answer of S1a. A run of `s1a` passes only where the second die reads the same frames |
| Registers as `17A6` read them | IDCODE, CTL0, STAT and COR0 as S3.0 stored them; COR1 as S4.0 did; CTL0 as the runs of S2.2 did | The judges and chains hold a run to them. A second die that reads another value fails the run or halts the chain, with no program changed |
| Four words of the PS "as recorded on this board" | `LVL_SHFTR_EN`, `FPGA_RST_CTRL`, `FPGA0_CLK_CTRL`, `PLL_STATUS`, in every set that reads a design | Read at the prompt before `go`; the run stops there where one differs. `FPGA0_CLK_CTRL` read the same on `F8B3` (2.1); the other three are read once a design is loaded |
| The number of the die | The designs `bram_a`, `bram_b` and `s5b` give it (`DNA_PORT`, 57 bits). The judges set it down and hold nothing to it. **The chains of block RAM halt at a run that names another die than the stored runs they are made over**; the chain of S5.6 holds its part 2 to the number of part 1 | A chain of block RAM makes one run on another die and halts, by its own rule. A single run through the run script is judged as on `17A6` (section 4) |
| The search of BRAM.18 | `host/s1a_run.py` refuses its two sets on any board: the step took its runs from the experiment (`docs/bram_plan.md`, section 60.4) | The search cannot be made on a second die without a change of a program (section 6) |
| The card | The names of the designs, `mmc 0:1`, and the name a result is saved by, made from the time (`s%07x.bin`) | The same card: nothing changes. The results of two boards lie side by side on it; the record of a run names its file |
| The console | The device by the adapter's name (`host/uboot_console.py`) | It is the adapter's, not the board's |
| The clock in the designs' records | "FCLK0 as the boot loader leaves it (50 MHz on `17A6`)" | The same boot loader, and the same PLL words and divider on `F8B3` (2.1). The frequency was not measured on either board |
| The tests | 61 of the 125 files under `tests/` read stored runs of `17A6` | Not touched. The tests that count the stored runs get the new runs, as in every step that stored runs |

So **no host program has to change** for a run of the second die, the search of BRAM.18 apart. The image is not
built again and no design is built.

### 2.3 What today's programs would send to a second die

Made on the host on 2026-12-28, with no board:

- **The same bytes.** For each stored run of `17A6` of the steps in section 4, and of the rest of S2.5, S5.4, S5.5,
  BRAM.14 and BRAM.17 — 95 runs of 14 steps — the lists today's programs make for that set (`list.bin`, `acc.bin`,
  and `wblk.bin` where the run writes) were made and compared with the files stored beside the run: 228 files, all
  the same byte for byte. The set of S1a has no list; its 32 parameter words are those of the set stored with the
  run of `17A6`. The second die is asked what `17A6` was asked.
- **Not the same image**, for most. Every set is fixed to the image on disk, `a895b78a…` (25,380 bytes; BRAM.15,
  `docs/bram_plan.md`, section 53), and the run script refuses a run with another. Of the steps proposed here, `17A6`
  made BRAM.17 and BRAM.14 with it; S5 and the block RAM steps before BRAM.15 with `0276edae…`, S3.4 with
  `18cd254d…`, S2.3 to S2.5 with `8bf3799c…`, S1a with `94762235…`. On a board, 13 of the 15 rows of section 4 are
  made with this image for the first time. The tests rehearse runs on the twin with the image on disk; that each set
  of section 4 is among them is looked up in B2.0, before a board (section 8).
- **Every chain would begin.** Asked, without a board, where it stands in a new and empty directory, each chain
  says that no run is stored and that it can go on: S5 part 1 (16 runs) and part 3 (8), S2.3 (5), S2.4 part 2 (4),
  S2.5 part 2 (17), S3.4 part 2 (2). A dry run of the run script makes the plan of each single run of section 4.

## 3. What "it holds" means

For every run of the second die there is a stored run of `17A6` of the same set, and of the same share or number.
The two are held together in eight points.

1. **The same question.** The lists the run was sent are byte for byte those of the run of `17A6`, and the design is
   the same file. The image is `a895b78a…` in every run of the second die; the run of `17A6` names its own.
2. **The same verdict of the same judge.** The judge of the set, not changed, given what it is given for `17A6` — the
   tables, the frames and the registers `17A6` stored (2.2) — says PASS. For the control of section 6 it says FAIL,
   with the stop `17A6` had.
3. **The same records.** Judged again from their raw words, the two results have the same number of records, and
   record for record the same kind, the same address, the same number of frames and the same register.
4. **The same frames.** Every frame that was read has the same content, bit for bit. One exception, named now: the
   runs of S3.4 read the flip-flops after a capture, a capture takes every flip-flop of the design, and some of the
   design's own run free — the search of S3.4 found 6 bits that differ between two captures of one state on `17A6`.
   In those runs the 1,776 places of the table are held, each in each of the 71 states as `17A6` read it. The other
   bits of those frames are counted where they differ and set down, and hold nothing up.
5. **The same status.** Bit 5 of the status shows after the same records — the records the map of the check bits
   says — and the run shows no bit of the status that no clean stored run has shown (`host/status_seen.py`).
6. **The same registers.** Every register of the configuration logic the prober read has the same value: IDCODE,
   CTL0, STAT, COR0 and COR1, where the set reads them.
7. **The same words from the design.** Every word the design gave is the same, but for three kinds, named now: the
   number of the die (section 7), the design's free-running counter, and, in the two designs of block RAM, the count
   and the record of outputs that moved while frames were read. These are what differs between two runs of one set on
   `17A6` (the two runs 2 of BRAM.17, `docs/results.md`).
8. **Not held**: the number of polls of a transfer, times, and the words of U-Boot's own context in the header.

Where a chain made the runs, **what it wrote from them is the same too**: `candidates.json` (S5.1), `confirmed.json`
(S5.3), `ram_map.json` (S2.3), `srl_map.json` (S2.4), `ff_map.json` and `rule.json` (S3.4) — entry for entry what the
chain of `17A6` wrote, the lines that name the runs themselves set aside.

**A table holds on the second die** where points 1 to 7 are met by every run that reads it, and what the chain wrote
is the same. The result says for each table how much of it the runs of this step read (section 9 says what they do
not).

**Where a point is not met**, the series stops at that run. Nothing is run again, no table of `17A6` is changed, and
the result is what was found, with the readings of both dies. What follows is the owner's to say.

**A difference is asked of the image first.** For 13 of the 15 rows the run of `17A6` had another image (2.3). The
same set made on `17A6` with this image would say whether the die or the image is the cause; it is not part of this
proposal, and it is the first thing put to the owner if a difference shows. If nothing differs, the question does not
come up: the die and the image were both other, and nothing that is held changed.

**How the result is labelled.** "Half-open": to the second die the tables of `17A6` are the database. Where the
question came from: the tables and the sets of `17A6`. Where the evidence comes from: the second die alone. Nothing
of the second die is held to prjxray-db (point 15).

## 4. The runs

Fifty runs. Each is a set that exists, made by a program that exists. "The chain" is the step's own chain, with
`--dir` naming a new directory; "the run script" is `host/s1a_run.py --stage <set> --go --out <directory>`, which a
chain calls for each of its runs, after a `reset` of the board. A single run gets the same `reset` before it. The
time is the time between the starts of the runs of `17A6`.

| Row | What is asked of the second die | Design | Sets | Runs | Made by | About | On the card |
|---|---|---|---|---|---|---|---|
| 1 | The image on this board: the frames of the carrier, as known | `carrier` | `s1a` | 1 | the run script | 2 min | 0.01 MiB |
| 2 | Block RAM, the table of BRAM.2: the content `w19`, all of block type 1 | `bram_a` | `bram_3_0` to `_2` | 3 | the run script | 10 min | 0.8 MiB |
| 3 | **The search of S5.1 again**: the members `zero` and `one`, all of block type 0 | `s5a` | `s5_zero`, `s5_one` | 16 | the chain | 54 min | 5.4 MiB |
| 4 | The LUTs, the table of S5.2: the member `w16`, all of block type 0 (S5.3) | `s5a` | `s5_w16` | 8 | the chain | 27 min | 2.7 MiB |
| 5 | LUT RAM, one site (S2.3) | `s2a` | `s2_3c`, `s2_3s` | 5 | the chain | 20 min | 2.1 MiB |
| 6 | Shift registers (S2.4, part 2) | `s2a` | `s2_4c`, `s2_4s`, `s2_4p` | 4 | the chain | 13 min | 1.1 MiB |
| 7 | LUT RAM, 110 sites (S2.5, part 2): the code run | `s2b` | `s2_5c` | 1 | the run script | 7 min | 0.9 MiB |
| 8 | Flip-flops, 222 sites (S3.4, part 2) | `s3b` | `s3_4w` | 2 | the chain | 14 min | 1.7 MiB |
| 9 | The check bits in block type 1 (BRAM.10) | `bram_b` | `bram_10_0`, `_1` | 2 | the run script | 16 min | 1.7 MiB |
| 10 | Block RAM, the table of BRAM.7: `w19`, all of block type 1 (BRAM.8) | `bram_b` | `bram_8_0` to `_2` | 3 | the run script | 10 min | 0.8 MiB |
| 11 | A write to block RAM with the bit sent as 0: three cells, there and back (BRAM.17, run 0) | `bram_b` | `bram_17_0` | 1 | the run script | 8 min | 0.8 MiB |
| 12 | The same at 32 cells of eight memories, both sides of four pairs (BRAM.14, run 5) | `bram_b` | `bram_14p_05` | 1 | the run script | 9 min | 0.9 MiB |
| 13 | LUT RAM written: 16 cells at four sites (S5.5, run 0) | `s2b` | `s5_5r0` | 1 | the run script | 8 min | 0.9 MiB |
| 14 | LUTs written: 16 cells at four sites in four columns (S5.4, run 8) | `s5a` | `s5_4r8` | 1 | the run script | 8 min | 0.8 MiB |
| 15 | **The control**: the first cell of row 11 written with the bit as it reads (BRAM.13, run 0) | `bram_b` | `bram_13_0` | 1 | the run script | 4 min | 0.3 MiB |
| | | | | **50** | | **3 h 30 min** | **21 MiB** |

- **Rows 2, 9 and 10 are single runs and not their chains**, because a chain of block RAM halts at a run of another
  die (2.2). A single run has no chain to hold the table to its frames. Point 4 of section 3 does it instead: the
  frames are those `17A6` read with the same content, and the chains of `17A6` held the tables to those.
- **Row 7 is the code run alone**: its 18 states say which cell of its memory each of the 28,160 places is
  (`docs/s2_plan.md`, sections 45 and 46); whose memory a place is, is what part 1 found on `17A6`. The 16 runs that
  follow it on `17A6`, in which each cell is set alone, are not proposed: 1 h 50 min more, 13 MiB on the card and
  81 MiB in the tree. Point 3 of section 10 has the other way.
- **The map of the check bits** is what bit 5 of the status is said by, before a run. In block type 0 the runs that
  say most of it are rows 13 and 14: a write turns a cell over and leaves the check bits as they were, and the map
  says after which reads the bit shows. In block type 1 it is row 9: the design writes words the host reckoned so
  that each frame has the check value its content gives, and the bit shows after none of 258 reads; with one cell
  more set in 64 frames, after those 64. In the frames as a bitstream loads them the check bits are right and the bit
  does not show, which says little.
- **Rows 11 to 15 write.** Each stream is one `17A6` was sent, byte for byte (2.3). The judges of these sets hold
  every frame to what the read side of `17A6` stored, so a passing run says the frames of the second die are those
  frames but for the cells the run turned over.
- The order of the rows is the order proposed for the board (section 8).

## 5. The part that is found again from nothing

Row 3 is S5.1 as `17A6` made it: all of block type 0 read with every LUT of the design holding zero, and again with
every LUT holding one; the bits that differ are the candidates. On `17A6`: 32,768 candidates, as many as the design
has cells, none inverted. The chain takes no table. What it takes from `17A6` is the census — the addresses to read —
and the word CTL0 read in the runs of S2.2, to which it holds each run; from the design it takes the number of its
cells. What it writes, `candidates.json`, is held to the file of `17A6` entry for entry.

Row 4 then holds the table of S5.2 to the second die, as S5.3 held it to `17A6`. The table itself is not made again:
that was 30 runs.

**The note the owner asked for** (`docs/s5_plan.md`, section 24, point 5): by now the author has seen the lines of
the database for every kind of bit this project located — in the gradings of S1b, S2, S3, S5 and block RAM. "From
nothing" says what the programs take, and they take what is named above. It does not say what the author knows.

## 6. The bit a write to block RAM needs

What `17A6` said (`docs/results.md`): a cell of block RAM keeps a write only when one bit between the cells of its
pair of memories — bit 17 of word 4, 14, 24, 34, 44, 55, 65, 75, 85 or 95 of the frame — is sent as 0. The bit reads
1 always. 974 writes with it sent as 0 were kept, at 486 cells of all 120 memories. With it sent as it reads a write
was not kept, at four cells. The database has no line at that bit.

Three runs are proposed.

- **Row 11**, `bram_17_0`: three cells of three memories, each turned over and back with the bit sent as 0; six
  writes. On `17A6` all six were kept.
- **Row 12**, `bram_14p_05`: 32 cells of the eight memories `RAMB18_X2Y20` to `RAMB18_X2Y27` — four pairs, the low
  and the high side of each — in four frames, each cell turned over and back; 64 writes. The bit is at word 4, 14, 24
  and 34: four of its ten positions. Two of the 32 are the two cells of the search.
- **Row 15**, `bram_13_0`, the control: the first write of row 11 with the bit sent as it reads. On `17A6` the cell
  did not keep it, the prober stopped as it is built to (status `0xb42`, one write of six), and the judge says FAIL.
  **On the second die the run is to stop in the same way.** It is the last run of its part, and the owner switches
  the board off and on after it, as the rule is for a run that wrote and did not pass (`docs/bram_plan.md`,
  section 45).

With the three, the second die would say: kept with the bit, at 35 cells of ten memories on both sides; not kept
without it, at one cell, which is also one of the 35.

**The search itself is not proposed.** The two runs of BRAM.18 asked each of the 32 bits between two memories, one
by one, on each side. The run script refuses its sets (2.2). To make it on a second die, that refusal and the chain
that takes the runs would have to be changed, and their mutants judged; point 5 has it as the other way. Without it
the second die says nothing of the other 31 bits, and nothing of a write without the bit on the high side.

## 7. Which die a run is of

The console cannot say it (2.1). Three designs can: `bram_a`, `bram_b` and `s5b` read the number of the die. Every
stored run of `17A6` that has it reads `0x160b5c163258854`: 83 of block RAM and 30 of S5.6.

- **The first run that gives the number is in the first part on the board** (row 2, its first run). If it reads the
  number of `17A6`, the board on the console is `17A6`, and nothing more is run.
- Every later run that gives it must read that same number. Eleven of the 50 runs give it.
- **The other 39 are of the second die by what stands around them**: each part on the board begins and ends with a
  run that gives the number (section 8), and the owner says that the board was not exchanged in between. That is the
  owner's word and two readings. It is not a measurement of each run, and the result says so.

Not proposed: a reading of the number at the prompt before each run. It would be a new script that touches a design
at the prompt.

## 8. What has to be built, the order, and what it costs

**B2.0 — the host side; no board.**

- **One new program**, the comparison of section 3: given the directory of a run of the second die and that of the
  run of `17A6`, it has both judged again from their raw words by the judge of the set and holds them together point
  by point; and it holds what two chains wrote to one another. It reads what the judges set down of a run and changes
  no judge. Its tests: made-up runs for each point, and stored runs of `17A6` — the two runs 2 of BRAM.17 must come
  out the same but for the three kinds of word of point 7, with one number of the die; a copy with one bit of one
  frame turned must not.
- **Its mutants** are new, all of them, and are judged once by the tool, before the program is used on a run of the
  second die. No other mutant is new: no other program changes.
- A script that makes a series of runs, as for BRAM.14: before a run the tree clean, only the adapter of the console
  on the machine, the machine idle; after it the run committed as it came and compared before the next is made. It is
  not in the tree, as that one was not.
- For each set of section 4, a rehearsal on the twin with the image on disk, looked up among the tests that are
  there. Where a set has none, a test is added; no program is.
- A rehearsal of the storing, as before a board part so far: a run of the twin stored under a directory named for
  the second die, in a copy of the tree, and the tests that audit the stored runs run on that copy.

**B2.1 — the first contact; a word of the owner.** The check of the board, with one reset: `Model: Ebang EBAZ4203`,
one `U-Boot SPL`, and `INT_STS` as `17A6` reads it after a reset (`0xa802000a`; what this board reads then is not
known). Then row 1 alone, committed as it came, and read. Then the first run of row 2 alone, committed and read:
from here the number of the die is known. Two runs, about ten minutes.

**B2.2 — the read side; a word.** The rest of row 2 and rows 3 to 10, in that order: 43 runs, 2 h 46 min by the
times of `17A6`, something over three hours with the commits and the comparisons. Before the first run of each
design the card is asked for the design's file. Each run is committed as it came and compared before the next. The
part begins with `bram_a` and ends with `bram_b` (section 7).

**B2.3 — the writes; a word.** Row 11 alone — the first write to this board — committed and read. Then rows 12, 13
and 14, and row 15 last: five runs, about 40 minutes. Then the owner switches the board off and on.

**B2.4 — the close.** The comparison made once more over all the stored runs, from the files in the tree, and what
it says stored as it came. The results into `docs/results.md`, `README.md` and the roadmap; the tests of the stored
runs and the counts; the whole suite in one process, since a program was added. The owner closes the step.

**What stops a series**, beside section 3: a run that halts, stops or does not pass (row 15 apart, which is to
stop); a restart seen on the console; the number of the die other than section 7 says; a check of the board that
does not read as on `17A6`. Nothing is run again, and the owner hears what was found.

**What it costs.**

- The board: about 4 h 15 min in three parts. During a part the machine does no other heavy work and is not moved
  (`docs/bram_plan.md`, section 70).
- The card: 21 MiB of the 130 MiB that are free. The files of the card are listed before each part; no part is begun
  that would leave less than 64 MiB.
- The repository: about 122 MiB more in the tree. `evidence/` is 1.8 GB in the tree, nearly all of it runs of
  `17A6`, and `.git` is 186 MB; by that measure about 12 MB more there.
- The new directories: `evidence/<step>_F8B3`, beside `evidence/<step>_17A6`.

## 9. What the step will not show

- **Another kind of device, another board type, another boot loader or another image.** It is one more die of the
  same part, on the same kind of board, started from the same card.
- **The bounds of the census.** Every address of block types 0 and 1 is read (rows 3 and 4; rows 2 and 10). No address
  outside the census is asked, and block type 2 is not read. S1b is not made again.
- **The tables at more than these runs read.** The table of S5.2 is held to one member that it was not made from, as
  on `17A6`, and is not made again. The LUT RAM of 110 sites is held in the 18 states of the code run, not with each
  cell set alone. The flip-flops are held in the 71 states of part 2; the searches of S3 are not made again.
- **What a write does at the shift registers** (S4.4c to S4.4e), **and the connections between LUTs** (S5.6): not
  asked.
- **Of the bit a write to block RAM needs**: the other 31 bits between two memories; a write without the bit on the
  high side; six of the ten positions of the bit; 110 of the 120 memories.
- **Why a read moves the outputs of a memory** (BRAM.4, BRAM.9): not asked. Whether an output moved is set down and
  held to nothing.
- **That every run is of the second die**, by measurement: 11 of the 50 give the number (section 7).
- **The cause, if something differs**: with the die, the image differs too, for 13 rows of 15 (section 3).

## 10. For the owner

1. **The name of the step and of this file.** "B2" for the step and its parts (B2.0 to B2.4), `F8B3` in the names of
   its directories, this file as it is named. *(Recommended; any other name is as good.)*
2. **What "it holds" means: section 3**, in git and agreed before the first run. *(Recommended.)*
3. **The read side: rows 1 to 10 of section 4, with row 7 as the code run alone.** *(Recommended.)* *The other way:*
   all 17 runs of S2.5, part 2, by its chain, which then writes the map and the rule of the second die: 66 runs in
   all, about 5 h 20 min of runs, 34 MiB on the card, 204 MiB in the tree.
4. **Found again from nothing: S5.1, row 3**, as the roadmap proposes, with the note of section 5.
   *(Recommended.)*
5. **The bit a write to block RAM needs: rows 11, 12 and 15**, the control among them: a run that is to stop, and
   after it the board switched off and on by the owner. *(Recommended: without the control the second die says the
   cells keep a write with the bit, and does not say that they need it.)* *The other ways:* without row 15; or with
   the search of BRAM.18 made on the second die, which needs two programs changed, their mutants judged, and a
   proposal of its own.
6. **Two runs that write to block type 0: rows 13 and 14.** The roadmap's list does not have them. *(Recommended: a
   table that holds for reading says nothing of writing, and these two are also what says most of the map of the
   check bits in block type 0. About 16 minutes.)*
7. **No host program is changed; the chains where they go through, single runs where they do not** (section 4).
   *(Recommended.)* *The other way:* the chains of block RAM changed to take a second die: several files, and all
   their mutants.
8. **The image as it is, for every run; no run on `17A6` beforehand.** If something differs, the same set on `17A6`
   with this image is the first thing put to the owner (section 3). *(Recommended.)* *The other way:* first one run
   of each kind on `17A6` with this image — the boards exchanged two times more.
9. **Which die: section 7.** The number other than that of `17A6`, the same in every run that gives it, and the
   owner's word for the runs between. *(Recommended.)*
10. **The card: the same card** (the owner, 2026-12-28). No file is added by hand and none is taken away; a part is
    not begun that would leave less than 64 MiB free. *(Recommended.)*
11. **The comparison is a program with tests and mutants, built and judged before the first run**, as a grader is
    (`docs/bram_plan.md`, section 36), and each run is compared as it comes. *(Recommended.)* *The other way:* a
    script between the runs and a test afterwards, as BRAM.14 had; no mutant, and the comparison then rests on a
    test alone.
12. **The first contact as B2.1 has it**: the check with one reset, row 1 alone, then the first run that gives the
    number of the die, alone. *(Recommended.)*
13. **Words for the board, one a part**: B2.1; B2.2; B2.3. And after row 15 the board is switched off and on.
14. **Mutants: those of the new program, once.** Where they are judged, and at what cost, when the list is known.
    **The suite in one process: at the close**, by the owner's rule of 2026-12-28.
15. **No grading.** Nothing of the second die is held to the database. What is the same as on `17A6` is as the
    gradings found `17A6`. *(Recommended.)*
16. **What section 72.8 of `docs/bram_plan.md` left owed** — small things of the console and of the sender, a linker
    script, the paths of one machine, a known limit of `bram_b`: none of it before this step. No program is changed
    here, the image is not built and no design is built. It goes to S6's list of what was not done.
    *(Recommended.)*
17. **If something differs on the second die, that is the result.** No table is changed and no run is made again;
    what follows is decided then.
18. **Each push on a word of its own**, as before; this proposal is committed and not pushed.

## 11. Decided (the owner, 2026-12-28)

**All eighteen points of section 10 as recommended.** So this is the plan. The step is B2. What "it holds" means is
section 3, which has been in git since `1be2cc5`, before anything of the step is built. The runs are the fifty of
section 4: the tables held to the second die with row 7 as the code run alone, S5.1 found again, rows 11, 12 and 15
for the bit a write to block RAM needs, and rows 13 and 14. No host program is changed, the image and the card are as
they are, and nothing is graded. The comparison is a program with tests and mutants, built and judged before the
first run of the second die.

**B2.0, the host side, is begun** on the owner's word of the same day. It touches no board.

**Each of B2.1, B2.2 and B2.3 waits for a word of its own**, as point 13 has it.

**To point 18 the owner said when:** nothing is pushed now. The plan, and what is built and run under it, are pushed
together when B2 is done.

## 12. B2.0 as built (2026-12-28; nothing of it touched a board)

The host side of section 8, on the owner's word of section 11. `SELFMAP_NO_BOARD=1` throughout; the development
machine. No run was made on a board and nothing was pushed. The suite in one process was not run: it is for the close
(point 14). Section 12.8 lists what is not done.

### 12.1 The comparison

`host/b2_compare.py`: the one new program. No other program is changed. It has three uses.

- `run --stored <the run of 17A6> --second <the run of the second die> [--die 0x...]`: both results are judged again
  from their raw words, each by the judge of its set as that judge is now. What the judge sets down of each, and the
  record the run script kept of each, are held together.
- `made --stored <file> --second <file>`: what two chains wrote, entry for entry, the digests that name the runs set
  aside.
- `all --board <name>`: the fifty runs of section 4 in the order of the board, each run in `evidence/<step>_<board>`
  held to the run of `17A6` of the same name, and the six files of section 3. A run or a file that is not there does
  not hold. This is the comparison of B2.4.

It prints what it found as JSON. It ends in 0 where all that is held is the same, in 1 where something that is held is
not, and in 2 where the two cannot be held together at all. It reads no database, grades nothing, makes no run, and
changes no judge and no table.

**How it reads section 3.** The section names eight points, and a judge sets down more than they name. So the program
holds everything the judge sets down of a run, but what a list in it names as not held. A place of a verdict that
belongs to no point by name is counted under point 2, as what the judge says of the run. Nothing is passed over
because no list named it. What that makes of each point:

1. **The question.** The set; the share, the plan, the start and the word for COR1 the record names; the parameter
   block and the design, each by the checksum the board itself gave of it; each list byte for byte. And the image: the
   set on disk must be of the image the plan names, and the second die's run must have had it, by the board's checksum
   of the image before the run. The checksum after the run is the run script's own affair: where it is another, the
   record has a problem, and point 2 does not hold.
2. **The verdict.** The judge's word — PASS, and FAIL for the one control — with the same problems and the same end;
   and from the record: that the run went through, its stop, its problems, its return code, and the lines the prober
   wrote to the console. **A stored run of `17A6` is refused** as one to hold another to where it did not go through,
   where its record has a stop or a problem, or where its judge does not say now what it said then.
3. **The records.** As section 3 has it, and the number of words of the result.
4. **The frames.** Each by the digest the judge takes of it, and all the judge made of them: its finding, its table,
   its writes. In the runs of S3.4 each place of the table is held bit for bit in every record — the places are those
   the run of `17A6` found to follow a probe — and every other bit that differs is counted and set down.
5. **The status.** Every status word the judge sets down, bit 5 after the same records, and the word read at the
   prompt afterwards. And no bit, beside the usual ones and the errors, that no stored run of `17A6` that passed has
   shown: which those are is a constant of the program — bit 5 alone — and a test counts it again from the 469 stored
   verdicts of `17A6` that say PASS (228 show bit 5; none shows another).
6. **The registers.** Every value a register read, and what the judge says of the registers.
7. **The words of the design**, but for the three kinds section 3 names.

Not held, counted where they differ and set down: the polls of a transfer; the two words of U-Boot's own context in
the header; the number of the die; the design's counter; where and how often an output of a block RAM moved; and, in
the runs of S3.4, what the judge counts of the bits that are no place of the table. A verdict has no times.

**The number of the die.** Where the design gives it, both runs must give it; the second die's must be another than
that of `17A6`; and, where the series read a number before, it must be that one.

### 12.2 Its tests

| File | Tests | What they use | About |
|---|---|---|---|
| `tests/test_b2_compare.py` | 88 | made-up verdicts, records and results; no build | 1 s |
| `tests/test_b2_runs.py` | 27 | stored runs of `17A6` taken again, and copies with one thing changed | 17 s |
| `tests/test_board_evidence.py` | 3 added | the stored runs of `17A6` | 1 min |
| `tests/test_b2_twin.py` | 7 | the twin (12.5) | 75 s |

- **What section 8 asked of the stored runs.** A copy of a stored run with one bit of one frame turned does not hold.
  Nor does a copy that reads the number of `17A6`, one that shows a bit of the status no clean run has shown, one with
  another value of a register, or one with another word of the design. A copy with other polls and other words of
  U-Boot's context holds, and they are counted.
- **The two runs 2 of BRAM.17**, the one pair of whole runs of one set and one image that `17A6` has. Section 8 said
  they "must come out the same but for the three kinds of word of point 7, with one number of the die". They do, in
  the question, the records, the frames, the registers and the words of the design; set aside are 234 places of polls,
  3 of the counter and 10 of outputs that moved. **In two points they do not, and that is right.** The first of the
  two is the run its chain halted on: its result could not be pulled whole and was read back from the card. So its
  record has a stop, a problem and no word of a judge (point 2, four places), and no status word read afterwards
  (point 5, one place). And both read one number of the die, which the comparison names as the number of `17A6`.
  Section 8's sentence was not exact. The test holds what is there.
- **The plan as a whole on a second die that is made up.** The fifty stored runs of `17A6`, copied under the
  directories of another board, each record with the image of today, and with another number of the die in the eleven
  runs that give one. `all` holds, 50 of 50, and the six files with them. The two runs of S3.4 have 896 and 880
  places of the table in the frames they read: the 1,776 of section 3.
- A change of any program under `host/` makes the first build check of a process take about 50 seconds, where it took
  four. So the tests are in two files: the one that needs no build, and the one that does.

### 12.3 Its mutants: listed, and not yet judged

131 mutants of `host/b2_compare.py` are in the list of `tests/mutants.py`, which has 6,999 with them. Two rules give
them their nearest tests: `tests/test_b2_compare.py` for 116, `tests/test_b2_runs.py` for 15. No other mutant is new
and none is judged again, because no other program changed.

**The tool has not judged them.** While the list was written, each was tried by a script outside the tool, in one
process: the nearest tests find 130 of the 131. The last is of the line that ends the command: a test runs the file
as a command, and only in a copy the tool makes does that file have the mutant. That is no judging. It is how the list
and the tests were written toward each other.

The owner asked on 2026-12-28 why new mutants are needed where every program of the step has run on `17A6`. The
answer given: for those programs none is. These 131 are of the one program that is new, and that program is what says
"it holds" of each run of the second die. Point 14 left the place and the cost for when the list is known: one run of
the tool, about ten minutes on the development machine with four copies. **Whether it is made, and where, is put to
the owner with this record.** Section 8 has it before the program is used on a run of the second die.

### 12.4 The series script

`build/series_b2/drive_b2.py` and `precheck_b2.py`: not in the tree, as section 8 has it. For each run, in the order
of section 4:

- **Before it.** The run's directory is not there. The tree is clean. No FTDI device is on the machine, and one
  adapter of the console. The processor is idle (97 in 100 or more, over five seconds) and no compile job runs. Then
  the check of the board, with one reset: the prompt; the boot loader's version; the status word; the design's file
  on the card, with the size of the staged file; `Model: Ebang EBAZ4203` and one `U-Boot SPL`; and the status word
  after the reset, `a802000a`.
- **The run.** By the step's chain with `--dir`, `--go` and `--max-new 1`, or by the run script with `--out`. The set
  and the image are kept beside the runs, as they lie beside those of `17A6`.
- **After it.** The run is committed as it came. Then: it ended as it must (in 0; the control in 1); a chain said
  "go on" or "complete"; the console has no word of a fault and no restart. Then `b2_compare.py run`, with the number
  of the die the series read before. After the last run of a chain's row, `b2_compare.py made` for each file of
  section 3.
- **Anything else ends the series at that run**, with one line that says where. Nothing is run again.

It is started for a range of runs, on the owner's word for that part of the step.

Tried without a board:

- **Its looks.** For each of the fifty, the run script's dry run or the chain's own look says what would be made.
  Nothing is sent.
- **Its judgement of a run**, on made-up runs: one that is as the run of `17A6` holds; one with a bit of a frame
  turned, one that reads the number of `17A6`, one that reads another number than the first, and a changed file of a
  chain each end the series.
- **The whole series, rehearsed.** In a clone of the repository: the script and the six chains as they are, and the
  board stood in for. Each run is a copy of the stored run of `17A6` with the image of today in its record and, where
  the design gives one, another number of the die. Fifty runs, each committed and held before the next was made; the
  chain of S5.1 called 16 times, with the commits between; the six files held; the tree clean at the end; and `all`
  then says 50 of 50. Once the stand-in answered the check of the board with a word too many, and the series ended at
  run 1 with nothing made: the stop, seen by accident.

The rehearsal says that the script, the chains and the comparison go through where the runs are as those of `17A6`.
It says nothing of the board. The scripts of the rehearsals lie beside the series script.

### 12.5 The runs of the plan on the twin

Section 8: "For each set of section 4, a rehearsal on the twin with the image on disk, looked up among the tests that
are there. Where a set has none, a test is added; no program is."

**Looked up.** Each run the tests make through the run script was written down as it was made: 428 tests of 12 files
make 596 runs of 122 sets, on the pretend boards of the tests. Of the 24 sets of section 4, 22 are made by name with
the image on disk, in runs that pass. Two are not: `bram_10_1` and `bram_14p_05`, because the made-up devices of
their steps have fewer runs. **"By name" is less than it sounds.** In all sets but six the lists are those of a
made-up device and not the lists the device is sent.

| Row | Sets | Runs that pass, in the tests that were there | Of those, with the lists of a stored run of `17A6` | Runs of the plan in the test added |
|---|---|---|---|---|
| 1 | `s1a` | 7 | 7 | 1 of 1 |
| 2 | `bram_3_0`, `_1`, `_2` | 4, 3, 3 | none | 3 of 3 |
| 3 | `s5_zero`, `s5_one` | 3, 1 | none | 16 of 16 |
| 4 | `s5_w16` | 1 | none | 8 of 8 |
| 5 | `s2_3c`, `s2_3s` | 24, 34 | none | 5 of 5 |
| 6 | `s2_4c`, `s2_4s`, `s2_4p` | 15, 18, 6 | 1, 1, 1 | 4 of 4 |
| 7 | `s2_5c` | 9 | none | 1 of 1 |
| 8 | `s3_4w` | 28 | none | 2 of 2 |
| 9 | `bram_10_0`, `_1` | 6, none | none | 2 of 2 |
| 10 | `bram_8_0`, `_1`, `_2` | 5, 5, 5 | none | 3 of 3 |
| 11 | `bram_17_0` | 2 | none | none |
| 12 | `bram_14p_05` | none | none | none |
| 13 | `s5_5r0` | 2 | 2 | 1 of 1 |
| 14 | `s5_4r8` | 1 | 1 | 1 of 1 |
| 15 | `bram_13_0` | 4 | none | none |

**Added: `tests/test_b2_twin.py`.** 47 of the 50 runs — rows 1 to 10, 13 and 14 — are made on the pretend board of
their step, with what the run script knows of the device in the place of the made-up device. For each run:

- the lists made are byte for byte the lists stored beside the run of `17A6`;
- the twin, which is the prober's source of today built for the host, goes through them without a stop;
- `host/b2_compare.py` holds the result to the stored run in point 1 and in point 3: the same question, as many
  records, and record for record the same kind, the same address and the same number of frames.

A run of another share does not come out so, nor one whose transfer fails on the way; a test has both.

It says nothing of points 2 and 4 to 7, because what a pretend board holds is made up. The judge's word over it is
not looked at.

**Three runs are not rehearsed so: rows 11, 12 and 15, the writes to block RAM.** The prober reads a word of the
design before it writes, and stops where the word is not what the content gives. No pretend board holds the content
of the device's block RAM. Tried once, outside the tests: with the device's lists the twin stops after six records
("a word reads 0x0; by the content and the writes before, it is 0x3222"). What stands for the three, from the stored
runs — the last test of the file holds it:

- Rows 11 and 12: `17A6` itself made these two runs with the image on disk. Their records name it.
- Row 15, the control: `17A6` made it with the image before, `0276edae…`. Its reads and its accesses are byte for byte
  those of row 11; its write block is its own. The stop it is to end in, status `0xb42`, `17A6` has made with the
  image on disk: the first run of BRAM.16.

**So the image on disk meets the write block of the control on the second die first.** For the board, section 2.3
stands: 13 of the 15 rows are made there with this image for the first time. On the twin, 12 of those 13 have now
gone through the device's own lists with it; the thirteenth is the control.

### 12.6 The storing, rehearsed

In two copies of the tree, without the repository.

- **A run of the twin.** One run of `s1a`, stored as `evidence/s1a_F8B3/run1` with its set and the image beside it.
  `tests/test_evidence_audit.py`: three of its ten tests fail, each at a count the test holds — 524 runs for 523,
  470 that say PASS for 469, 479 judged now as they were stored for 478. `tests/test_status_seen.py` and
  `tests/test_board_evidence.py` pass.
- **The fifty made-up runs** of 12.2, under the directories of the second die. `all` holds. The audit fails at the
  counts again (573 runs for 523; 518 PASS and 52 FAIL for 469 and 51), and at two things that come of how the runs
  were made up: the number of the die was changed in a result whose record and whose stored verdict were copied.
  `tests/test_status_seen.py` fails at its two counts (380 and 241 for 331 and 218) and at its list of the runs that
  show a bit. `tests/test_board_evidence.py` and the three files of the comparison pass with the directories there.

So the audit takes a stored run of the second die as it takes one of `17A6`. **What the parts on the board have to
change is the counts**, as every step that stored runs had to: in the commit that closes each part, not run by run.

### 12.7 What B2.0 found that the plan does not say

- **A chain writes more than section 3 lists.** The chains of S2.3 and of S2.4, part 2, write `table/table.json`
  after their code run and want it committed before the runs that follow. Section 3 does not name it, and the plan
  is left as it was agreed. The file is made from the code run alone, and the verdict of that run is held place for
  place. In the rehearsal both tables were those of `17A6`, and `made` holds them. At the close they are held with
  `made`, and what it says is set down.
- **The sets beside the runs.** The chain of S5 keeps the sets it makes runs of. The chains of S2.3, S2.4 and S3.4
  keep none, and beside the runs of `17A6` one lies for each. The series script keeps them: a stored run is judged
  again by the set kept beside it, where one is.
- **The device code.** On `F8B3` the word of the PS for the device code reads `13722093`
  (`evidence/board_F8B3_2026-12-28/`): the value the configuration logic of `17A6` gives as IDCODE, the revision with
  it. The judges hold IDCODE to that value (2.2). What the configuration logic of `F8B3` gives is read in the first
  run that reads it.
- **The status word after a reset** is not known for this board (section 8). The check holds it to `a802000a`, which
  `17A6` read in each of the 15 checks of BRAM.14. Another value ends B2.1 at the check, before a run is made, and
  is put to the owner.
- **The card.** It is listed before each part with the script of the first look
  (`build/check_F8B3_2026-12-28_card.py`, which reads and nothing else), and the free space is reckoned as
  `evidence/board_F8B3_2026-12-28/README.md` has it.

### 12.8 What is not done

- **The mutants are not judged by the tool** (12.3). It is the owner's to say whether and where.
- **The suite in one process was not run** (point 14). What was run: the four files of 12.2,
  `tests/test_mutants_tool.py`, and the tests that hold every program and every test file to the rules of the
  project. The loader counts 3,370 tests in 112 files, and no file fails to load.
- **Nothing is pushed** (section 11).
- **No board.** B2.1 waits for the owner's word. It begins with the list of the card and the check with one reset.

## 13. The owner's word for the mutants and for the board; the mutants judged (2026-12-28)

**The owner's word**, on the record of section 12 and the two things put to him with it: "Run it once on this
machine, and then the board may be used; where there is no problem, just go on step by step."

As the author reads it:

- The 131 mutants are judged by the tool, once, on the development machine.
- **The board may be used when they are judged.** B2.1 begins then. Where nothing stops a part, the next follows
  without a further word: B2.2 after B2.1, B2.3 after B2.2, and then the close. Point 13 had one word for each part.
  The owner has given them together, on the condition that there is no problem.
- **Not said by it: a push.** That waits for the end of B2 and a word then (section 11).
- **Nothing of what stops a series is changed** (sections 3 and 8). A halt, a stop, a run that does not pass, a run
  that is not as the run of `17A6`, a restart on the console, another number of the die than section 7 says, a check
  of the board that does not read as on `17A6`: each ends the series at that run. Nothing is run again, and the
  owner hears what was found. After row 15 the owner switches the board off and on.

**The mutants, judged.** `evidence/host_checks/mutants_2026-12-28_b2_compare.txt`, as the tool wrote it: on
`dcb1466`, four copies, from 19:46 to 19:56 UTC.

- 131 taken, and 131 killed by their nearest tests alone: 116 by `tests/test_b2_compare.py`, 15 by
  `tests/test_b2_runs.py`. None was given the whole suite. None survived.
- Each kill is a run of tests that failed: as many tests as run without the mutant, and FAILED.
- At the end each of the four copies was, file for file, what it was when it was made, and its nearest tests passed.

So what section 8 asks is met: the mutants of the comparison are judged before it is used on a run of the second
die. What sections 12.3 and 12.8 say of them was so when they were written.

## 14. B2.1 as run: the first contact (2026-12-28)

On the owner's word of section 13, after the mutants were judged. Two runs; both hold.

**Before the part.** On the machine: the adapter of the console alone, no FTDI device, the processor idle, no other
work. The card, listed through the console with commands that read (`build/check_F8B3_2026-12-28_card.py`): 575
files, 398,929,525 bytes, two listings alike. Those are the figures of the first look (2.1). So about 129 MiB are
free, as reckoned there, and the two runs take 0.34 MiB.

**The check of the board, with one reset**, before each run: the prompt, the boot loader of the card, the design's
file with the size of the staged file, `Model: Ebang EBAZ4203`, one `U-Boot SPL`. **The status word after the reset
reads `a802000a`, as on `17A6`**, both times: what section 8 named as not known. As found it read `a802000b`, and
after run 1 `50033004`, as a finished run leaves it on `17A6`.

| Run | Row | Set | When (UTC) | Verdict | Records | Result | Commit |
|---|---|---|---|---|---|---|---|
| 1 | 1 | `s1a` | 19:57 to 19:58 | PASS | 11 | 11,960 bytes | `ab1dd9a` |
| 2 | 2 | `bram_3_0` | 19:58 to 20:01 | PASS | 176 | 344,192 bytes | `43e845c` |

Each was committed as it came and then held to the run of `17A6` by `host/b2_compare.py`.

- **Run 1 holds, in all seven points.** The 704 frames of the carrier are those known (2.2). Set aside: 9 places of
  polls and one word of U-Boot's context. With it the image on disk has made this set on a board for the first time.
- **Run 2 holds, in all seven points.** 512 frames of block type 1 under `bram_a`, bit for bit as `17A6` read them;
  bit 5 of the status after the same records; CTL0 the same. Set aside: 157 places of polls, one of the design's
  counter, and the number of the die.
- **The number of the die is `0x07c45c16325885c`.** That of `17A6` is `0x160b5c163258854`. **The board on the console
  is not `17A6`.** Every later run that gives the number is held to this one (section 7).
- Neither console has a word of a fault or a restart. No piece of a result was pulled twice, and the card's copy of
  each result was verified.

**The counts.** With the two runs the audit has 525 runs, 517 with a result of their own; stored, 471 say PASS and
51 FAIL; judged now, 472 and 50. `tests/test_status_seen.py` counts 332 verdicts with status words after records,
219 of them with bit 5, and `bram_3_F8B3` joins the directories whose runs read block type 1.
`tests/test_evidence_audit.py`, `tests/test_status_seen.py` and `tests/test_board_evidence.py` pass with them
(97 tests in one process).

Nothing stopped the part. B2.2 follows on the same word.

## 15. B2.2 as run: the read side (2026-12-28)

On the owner's word of section 13, B2.1 having stopped at nothing. Runs 3 to 45 of the plan: 43 runs, from 20:14 to
22:57 UTC, by the series script, one after another. **Each of the 43 holds, in all seven points, and each file a
chain wrote is entry for entry the file of `17A6`.** Nothing stopped the series.

**Before the part.** The machine as before B2.1. The card, listed again: 577 files, 399,285,677 bytes, two listings
alike — the figure of the first look and the two results of B2.1, to the byte. So about 129 MiB were free. The 43
results are 17,764,232 bytes, 16.9 MiB.

**Each run**: the host quiet and the tree clean; the check of the board with one reset, the status word after it
`a802000a` each time, and the design's file on the card with the size of the staged file; the run; the run committed
as it came; then held to the run of `17A6`, with the number of the die of B2.1.

| Row | What was asked | Runs | Verdicts | Give the die | Set aside, in places | What the chain wrote |
|---|---|---|---|---|---|---|
| 2 | Block RAM under `bram_a`: the rest of block type 1 | 2 | PASS | 2 | 180 polls, 2 counter, 2 die | |
| 3 | The search of S5.1 again: `zero` and `one`, all of block type 0 | 16 | PASS | | 2,587 polls, 16 counter | `candidates.json` holds |
| 4 | S5.3: `w16`, all of block type 0 | 8 | PASS | | 1,300 polls, 8 counter | `confirmed.json` holds |
| 5 | S2.3: LUT RAM, one site | 5 | PASS | | 756 polls, 5 counter, 5 context | `ram_map.json` holds |
| 6 | S2.4, part 2: shift registers | 4 | PASS | | 493 polls, 4 counter, 4 context | `srl_map.json` holds |
| 7 | S2.5, part 2: the code run | 1 | PASS | | 434 polls, 1 counter, 1 context | |
| 8 | S3.4, part 2: flip-flops, 222 sites | 2 | PASS | | 748 polls, 2 context | `ff_map.json` and `rule.json` hold |
| 9 | BRAM.10: the check bits in block type 1 | 2 | PASS | 2 | 520 polls, 6 counter, 2 die, 21 moved | |
| 10 | BRAM.8: block RAM under `bram_b`, all of block type 1 | 3 | PASS | 3 | 329 polls, 3 counter, 3 die, 596 moved | |

"Context" is a word of U-Boot's own in the header; "moved" is where and how often an output of a block RAM moved
while frames were read. Nothing else differs in what the judges set down of the 43 runs and of the runs of `17A6`.

- **The search of S5.1, made again on the second die, finds what it found on `17A6`.** 32,768 candidates, as many as
  the design has cells, none inverted, in 184 frames; `candidates.json` is the file of `17A6` entry for entry, the
  digests of the 16 results apart. The chain took the census and one word of CTL0 from `17A6`, and no table
  (section 5).
- **The table of S5.2 holds on the second die** in what S5.3 reads of it: all 32,768 cells of `w16` read as the
  table says; none wrong, none not read.
- **LUT RAM and shift registers.** `ram_map.json`, 256 cells, and `srl_map.json`, 128 cells at 256 places, are those
  of `17A6`. The code run of S2.5, part 2, holds: its 18 states read as on `17A6`. The tables the chains of S2.3 and
  S2.4 write after their code run (12.7) were held with `made` after the part: both hold.
- **Flip-flops.** `ff_map.json`, 1,776 entries at 222 sites, and `rule.json`, one rule at all 222 sites, are those of
  `17A6`. **Of the 2,773 frames read after a capture, none differs in any bit**: the 896 and 880 places of the table
  in every record, and every other bit too. Section 3 allowed the other bits to differ and be counted. They do not.
- **Block RAM.** All of block type 1 under `bram_a` (row 2) and under `bram_b` (row 10), bit for bit as `17A6` read
  it; the check bits of row 9, with bit 5 of the status after the same records.
- **The status.** Bit 5 shows in the runs it shows in on `17A6`, after the same records, and no other bit beside the
  usual ones shows in any run.
- **The number of the die** is `0x07c45c16325885c` in each of the 8 runs that give it so far (rows 2, 9 and 10). The
  part began with `bram_a` and ended with `bram_b`, as section 7 has it. The 35 runs between are of this die by the
  readings around them. Section 7 asks for the owner's word that the board was not exchanged in between; it is asked
  at the close.
- **The transport.** 2,232 pieces of results pulled in the 45 runs so far, none a second time. No console has a word
  of a fault or of a restart.

**The labels in the files.** What a chain writes carries the label its program writes: "half-open" in
`candidates.json` and `confirmed.json`, "closed-book" in the maps of S2 and S3. The programs were written for `17A6`
and are not changed. Of the second die these files are half-open, all of them, as section 3 has it: the question came
from the tables and the sets of `17A6`, and the evidence from the second die alone.

**The counts.** The audit has 568 runs, 560 with a result of their own; stored, 514 say PASS and 51 FAIL; judged
now, 515 and 50. `tests/test_status_seen.py` counts 375 verdicts with status words after records, 236 of them with
bit 5; `bram_8_F8B3` and `bram_10_F8B3` join the directories whose runs read block type 1, and the runs of S2.3,
S2.4 and S3.4 on the second die that show the bit are listed beside those of `17A6`. The stored consoles have
20,081,171 dump lines that are whole and 362 that are damaged; the 362 are those there were before, and the 45
consoles of the second die have 1,133,747 whole lines and none damaged. `tests/test_evidence_audit.py`,
`tests/test_status_seen.py`, `tests/test_board_evidence.py` and the test of the consoles' dump lines pass (98 tests
in one process).

Nothing stopped the part. B2.3 follows on the same word.

## 16. B2.3 as run: the writes (2026-12-28)

On the owner's word of section 13, B2.2 having stopped at nothing. Runs 46 to 50 of the plan: five runs, from 23:12
to 23:44 UTC. **Each of the five holds, in all seven points. The four that were to pass say PASS, with every write
kept; the control stopped as it stopped on `17A6`, and its judge says FAIL, as it was to.** Nothing stopped the
series.

**Before the part.** The machine as before. The card, listed again: 620 files, 417,049,909 bytes, two listings
alike — the figure before B2.2 and its 43 results, to the byte. So 111 to 112 MiB were free, reckoned as
`evidence/board_F8B3_2026-12-28/README.md` reckons it. The five results are 3,809,440 bytes, 3.6 MiB.

**The order.** Row 11 alone, the first write to this board: committed as it came, held to the run of `17A6`, and
read, before anything more was sent. Then rows 12, 13 and 14, one after another. Then row 15, the control, alone and
last. Before each run the check of the board with one reset, the status word after it `a802000a` each time.

| Row | What was asked | The run | Verdict | Records | Writes sent | Kept |
|---|---|---|---|---|---|---|
| 11 | Block RAM, the bit sent as 0: three cells of three memories, there and back | BRAM.17, run 0 | PASS | 429 | 6 | 6 |
| 12 | The same at 32 cells of eight memories, both sides of four pairs | BRAM.14, run 5 | PASS | 470 | 64 | 64 |
| 13 | LUT RAM written: 16 cells at four sites | S5.5, run 0 | PASS | 394 | 32 | 32 |
| 14 | LUTs written: 16 cells at four sites in four columns | S5.4, run 8 | PASS | 358 | 32 | 32 |
| 15 | The control: the first write of row 11, the bit sent as it reads | BRAM.13, run 0 | FAIL | 139 | 1 | 0 |

- **What the judge set down of each run is what it set down of the run of `17A6`.** The comparison holds every line
  of it (12.1). Set aside, as section 3 names them: the polls of a transfer, in 1,373 records; the design's counter,
  three words in each run; the number of the die, in three runs; and where an output of a block RAM moved, in 167
  places. Nothing else differs: not a line of a write, not a frame, not the status, not a register.
- **The bit a write to block RAM needs** (section 6). With the bit sent as 0, all 70 writes were kept: 35 cells of
  ten memories, on the low and on the high side of a pair, the bit at four of its ten positions (bit 17 of word 4,
  14, 24 and 34). Each stream differs from the frame read before it in two bits, the cell and that bit. The frame
  read after the write differs from the stream in that bit alone, which reads 1 again. With the bit sent as it
  reads, the write was not kept: the transfer ended without an error, the frame read after it is the frame read
  before it, and the prober stopped with status `0xb42` after one write of six — 139 records and one anomaly, the
  numbers of `17A6`, and the three lines of what the judge finds wrong are word for word those of `17A6`. The cell
  of the control is the first of the 35. **So the second die says of this bit what `17A6` said, at these cells.**
  The database has no line at the bit, and `17A6` was its only witness.
- **A located cell is the cell when it is written** (section 1, question 4). 16 cells of LUT RAM at four sites and
  16 cells of LUTs at four sites: each turned over by one write and back by a second, 64 writes, all kept — the
  frame read after each write is the stream that was sent. After each the design read the change at that cell, and
  what it read of its sites is word for word what it read on `17A6`.
- **The frames round the writes.** Each run reads its frames in three states: before, with cells turned over, and
  after; the control read them once and stopped. They are held to what the read side of `17A6` stored. No frame is
  other than it must be, and no bit differs beside the cells that stand turned over while the frames are read.
- **The status.** Bit 5 shows after the records the map of the check bits says, and after no other, in each of the
  five. No other bit beside the usual ones shows in any of them.
- **The registers.** IDCODE `0x13722093`, CTL0 `0x00000501`, STAT `0x46107ffc`, COR0 `0x02003fe5` and COR1
  `0x00000000` in each of the five, as on `17A6`; STAT reads the same after each of the 134 writes that were kept.
- **The number of the die** is `0x07c45c16325885c` in rows 11, 12 and 15. With the eight runs before, all eleven
  runs of the fifty that give it read that number. The part began and ended with a run that gives it.
- **The transport.** 467 pieces pulled, none a second time; in the fifty runs 2,699, none a second time. No console
  has a word of a fault or of a restart.

**After the control** the rule is that the owner switches the board off and on (section 6). The owner was asked to,
in the report of the run. Nothing was sent to the board after run 50, and the card was not listed again.

**The counts.** The audit has 573 runs, 565 with a result of their own; stored, 518 say PASS and 52 FAIL; judged
now, 519 and 51. `tests/test_status_seen.py` counts 380 verdicts with status words after records, 241 of them with
bit 5; `bram_17_F8B3`, `bram_14_F8B3` and `bram_13_F8B3` join the directories whose runs read block type 1, and the
runs of S5.5 and S5.4 on the second die are listed beside those of `17A6`. The stored consoles have 20,319,393 dump
lines that are whole and 362 that are damaged, the 362 there were before: the 50 consoles of the second die have
1,371,969 whole lines and none damaged. `tests/test_evidence_audit.py`, `tests/test_status_seen.py`,
`tests/test_board_evidence.py` and the test of the consoles' dump lines pass (98 tests in one process).

**The fifty runs of section 4 are made.** 49 say PASS and the control FAIL, as they were to. Each holds to its run
of `17A6` in all seven points, and the six files the chains wrote are those of `17A6`. No run was made twice, nothing
stopped a series, and no table of `17A6` was changed. Of the fifty, 39 are of the second die by the readings round
them; section 7 asks for the owner's word that the board was not exchanged in between, and it is asked at the close.
B2.4, the close, follows.

## 17. B2.4: the close (2026-12-29)

On the owner's word of section 13: the three parts on the board stopped at nothing. No board is used in this part.

**The comparison, once more over all.** `python3 -B host/b2_compare.py all --board F8B3`, on `b11ffaf` with the tree
clean, 2026-12-29T00:01Z, exit 0. It holds: 50 runs planned, 50 stored, 50 hold; the die `0x7c45c16325885c`, which is
`0x07c45c16325885c` written without its leading zero. What it printed is stored as it came:
`evidence/b2_compare_F8B3_2026-12-29/all.json`. It was made twice, and the two outputs are the same bytes. Beside it,
as 12.7 has it, `made` over the two tables the chains of S2.3 and S2.4 write after their code run: both hold, with no
difference, the one line that names the code run apart. `RESULT.md` there says what the files say.

**A test holds the stored files.** `tests/test_board_evidence.py` makes the comparison again from the files in the
tree and holds what it says to `all.json`, byte for byte, and the two tables likewise. It counts from it the figures
below, and from the stored verdicts the records and the frames. With one figure of a stored file changed, the test
fails. It is a test and no program, so no mutant is new. The loader counts 3,371 tests in 112 files.

**What the fifty runs say to the four questions of section 1.**

1. *Do the tables of `17A6` hold on a second die?* **Yes, in all that these runs read.** Every frame that was read is
   bit for bit the frame `17A6` read: 28,975 frames in 10,090 records. The files the chains wrote from them —
   `confirmed.json`, `ram_map.json`, `srl_map.json`, `ff_map.json` and `rule.json` — are those of `17A6`. Bit 5 of
   the status shows where the map of the check bits says, in 23 runs. How much of each table the runs read is
   section 9, and `docs/results.md` has it table by table.
2. *Does the search come out the same when it is made again from nothing?* **Yes.** The chain of S5.1 found 32,768
   candidates in 184 frames, none inverted, and `candidates.json` is the file of `17A6` entry for entry.
3. *Does the second die say the same of the bit a write to block RAM needs?* **Yes, at the cells that were asked.**
   Kept with the bit sent as 0: 70 writes of 70, at 35 cells of ten memories on both sides of a pair. Not kept with
   the bit as it reads: one write at one cell, the control, which stopped as on `17A6`. The other 31 bits between two
   memories were not asked (section 6).
4. *Is a located cell the cell also when it is written?* **Yes, at the 32 cells that were asked**: 16 of LUT RAM and
   16 of LUTs, at eight sites, 64 writes of 64 kept, and the design read each change.

**In figures**, from `all.json` and the stored verdicts:

| | |
|---|---|
| Runs | 50 of 50 stored; 50 hold, each in all seven points with no difference under any |
| Verdicts | 49 PASS; the control FAIL, with the stop of `17A6` |
| Records, frames | 10,090 records; 28,975 frames read, each with the content `17A6` read |
| Frames after a capture | 2,773 of those; no bit differs, at a place of the table or elsewhere |
| The number of the die | `0x07c45c16325885c` in each of the 11 runs that give it; that of `17A6` is `0x160b5c163258854` |
| The image | that of the plan in all 50; the runs of `17A6` had another in 13 rows of 15 |
| What the chains wrote | 6 files of 6 the files of `17A6`; 34 lines that name a run set aside |
| Set aside, as named in section 3 | 8,886 places of polls, 13 words of U-Boot's context, 61 of the design's counter, 11 of the number of the die, 784 of outputs that moved |
| Not as `17A6`, and not named | nothing |
| The transport | 2,699 pieces pulled, none twice; 1,371,969 dump lines in the 50 consoles, none damaged |
| The check of the board | 50 checks, each with one reset; the status word after it `a802000a` in each |
| On the card | 50 results, 21,929,824 bytes; 107 to 109 MiB left free, reckoned |
| In the tree | 125 MB under `evidence/*_F8B3`; `.git` from 186 MB to 205 MB |

**What B2.0 left open** (12.5 and 12.7), and how it came out:

- The status word after a reset was not known for this board. It reads `a802000a`, as on `17A6`.
- What the configuration logic of `F8B3` gives as IDCODE was not known. It is `0x13722093`, in the five runs that
  read it.
- Three sets could not be rehearsed on the twin: the runs of rows 11, 12 and 15, which write to block RAM. On the
  board each came out as its run of `17A6`.
- For 13 rows the image was not the image `17A6` had (section 3). Nothing differs, so the question whether the die or
  the image is the cause did not come up.

**What the step does not show** is section 9, as it was written before the runs. The runs add nothing to it and take
nothing from it. Of its last point but one: 11 runs give the number of the die, and the other 39 are of the second
die by the readings round them and by the owner's word, which is asked below.

**The label.** Half-open, all of it (section 3). The files the chains wrote carry the labels their programs write —
"closed-book" in the maps of S2 and S3 — because the programs were written for `17A6` and are not changed
(section 15). Nothing of the second die is held to prjxray-db.

**The documents.** `docs/results.md` has a section for B2; `README.md` has its line in the table of the stages, a
summary, and the second board among the equipment; `docs/roadmap.md` has step 4 as made; `docs/README.md` has the
sections of this plan.

**The suite in one process** (point 14; `docs/roadmap.md`, step 5).
`SELFMAP_NO_BOARD=1 python3 -B -m unittest discover -s tests`, 2026-12-29T00:11:33Z to 00:55:09Z:
`Ran 3371 tests in 2608.169s`, `OK (skipped=2)`, the two that are skipped in every run. The tree was `a00a7de` with
nothing uncommitted, before and after, and nothing in it was touched while the suite ran. Beside it the machine did
no heavy work: some stored files were read, to check figures of the documents. Since the suite passed last, on
`3e5250f`, two programs were added, `host/grade_s5_rule.py` and `host/b2_compare.py`, and no program was changed.
This section, the roadmap and one sentence of `README.md` were written after it; no test reads them.

**Put to the owner with this section:**

- **The word of section 7**: that the board on the console was not exchanged between the first and the last run of
  a part — 19:57 to 20:01, 20:14 to 22:57 and 23:12 to 23:44 UTC on 2026-12-28.
- **The close of the step.** It is the owner's (section 8).
- **A push.** Nothing is pushed since `8ef3b91`; the owner said it waits for the end of B2 and a word then
  (section 11).
- After the control the board is to be switched off and on (section 6). The owner was asked to, in the report of
  B2.3.

## 18. The owner's word, and the step closed (the owner, 2026-12-29)

**The owner's word**, on the report of section 17: "The board is switched off. It was not exchanged in between. B2 is
closed. It may be pushed."

- **The board was not exchanged** between the runs of a part. With that, section 7 has what it asks for the 39 runs
  that give no number of the die: the readings round them, and this word. It is the owner's word, and it is not a
  measurement of each run; the results say so.
- **The board is switched off**, after the control (section 6).
- **B2 is closed.**
- **The push.** This section is committed, and then everything since `8ef3b91` is pushed, on this word
  (section 11).

**What the step leaves.**

- The tables of `17A6` hold on a second die, in all that fifty runs read: every frame bit for bit, 28,975 of them,
  and each file a chain wrote from them. The search of S5.1, made again from nothing, comes out the same.
- The bit a write to block RAM needs has a second witness. The database has no line at it; two dies say the same
  of it, at the cells asked.
- A located cell is the cell when it is written, on a second die: 35 cells of block RAM, 16 of LUT RAM and 16 of
  LUTs.
- One program, `host/b2_compare.py`, which holds a run of one board to the run of another of the same set; its
  tests; and the fifty runs with the comparison over all of them, stored (`evidence/b2_compare_F8B3_2026-12-29/`).
- The step took 3 h 47 min from the first run to the last, with no program changed and no table changed.

**What the step did not show** is section 9, and what section 17 adds of the 39 runs.

**What section 72.8 of `docs/bram_plan.md` handed to this step**, and where it is: the image is the one the write
side was made with (2.3); the bit a write needs has its second witness (section 16); the note on what "from
nothing" says is in section 5. Still owed from there, and not touched here: the small things of the console and of
the sender, the linker script of the probe, the paths of one machine, and the known limit of `bram_b`. In the
fifty runs no dump line was damaged and no piece of a result was pulled twice, which mends none of them.

**Handed on.**

- **To S6.** The count of what is located does not change: B2 located nothing new. The report says of the second
  die that its result is half-open, and that the bit a write to block RAM needs stands on two dies and on no
  database.
- **To what comes after this project.** A second board of the same kind cost one new program on the host and no
  change of any other. What made that so was decided long before: the design names its die, a run names the image
  it was made with, and every stored run can be judged again from its raw words.

**The documents, for the close.** `README.md` (the table of the stages, the heading and one line of the summary),
`docs/results.md` (the heading, one line, and the close), `docs/roadmap.md` (step 4, and two notes),
`docs/README.md`, the paragraph at the head of `proposal.md`, a note in
`evidence/b2_compare_F8B3_2026-12-29/RESULT.md`, and the head of this file. Documents only: no test reads them, and
the suite of section 17 stands.
