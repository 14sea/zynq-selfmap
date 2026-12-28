# The second board, B2: plan (proposed and agreed on 2026-12-28, all eighteen points as recommended: section 11)

This is step 4 of `docs/roadmap.md`: what `17A6` found, asked of a second die. On 2026-12-28 the owner said which
board it is — the EBAZ4203 `F8B3` — and that it is used with the card `17A6` was used with, and asked for this
proposal. Sections 1 to 9 are the proposal as it was put to the owner, left as it was. Section 10 lists what was the
owner's to decide, each point with what the author recommended. Section 11 has the decision. No line of them is a
go-ahead for a board or for a push: each part on a board and each push has a word of its own, as before.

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
