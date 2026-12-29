# B2, the second die `F8B3`: its fifty runs held to those of `17A6` (2026-12-29): every run holds

The close of B2, step 4 of the roadmap (`docs/second_board_plan.md`, section 8, B2.4): the comparison made once more
over all the stored runs of the second die, from the files in the tree, and what it says stored as it came. This is
not a run of a board. The fifty runs were made on 2026-12-28, each committed as it came and compared before the next
was made (sections 14 to 16 there). This is the same comparison over all of them at once, on the tree as it stands.

| | |
|---|---|
| the program | `host/b2_compare.py`, as built in B2.0 (`dcb1466`) and not changed since. Its 131 mutants were judged before a run was made: all killed (`evidence/host_checks/mutants_2026-12-28_b2_compare.txt`) |
| what was run | `python3 -B host/b2_compare.py all --board F8B3`, on `b11ffaf`, the tree clean, 2026-12-29T00:01Z; exit 0 |
| its output, as it came | `all.json` (sha256 `a069aad8…9c1b`). A test runs the comparison again and holds what it says to this file, byte for byte (`tests/test_board_evidence.py`) |
| beside it | `table_s2_3.json` and `table_s2_4b.json`: the same program, `made`, over the tables the chains of S2.3 and S2.4 write after their code run (`table/table.json`). The plan does not list them (section 12.7 there) |
| held | the fifty runs of section 4 of the plan, each to the run of `17A6` of the same set and the same share, in the seven points of section 3; and the six files the chains wrote |
| holds | 50 runs of 50; 6 files of 6; the two tables beside |
| differs | nothing that is held |

**The label: half-open.** To the second die the tables of `17A6` are the database. Where the questions came from: the
tables and the sets of `17A6` — each run was sent the lists a run of `17A6` was sent, byte for byte, and judged by the
same judge with what `17A6` stored. Where the evidence comes from: the second die alone. Nothing of the second die is
held to prjxray-db.

## The two dies

| | `17A6` | `F8B3` |
|---|---|---|
| the number of the die, as the designs read it | `0x160b5c163258854` | `0x07c45c16325885c` |
| the runs of the fifty that give it | | 11: rows 2, 9, 10, 11, 12 and 15, each the one number |
| IDCODE, as the prober read it | `0x13722093` | `0x13722093` |
| the image of the prober | five, as the stages made it: the image of the plan in rows 11 and 12, another in the 13 other rows | the image of the plan in every run: `a895b78a…`, crc32 `51845404` |
| the card | the one card | the same card |

`all.json` has the number once without its leading zero, `0x7c45c16325885c`, at its head; in each run it is as the
judge writes it.

## The rows

Records and frames are counted from the stored verdicts. A frame is counted each time it was read.

| Row | What was asked of the second die | Design | Runs | Records | Frames read | Verdicts | Hold |
|---|---|---|---|---|---|---|---|
| 1 | The image on this board: the frames of the carrier, as known | `carrier` | 1 | 11 | 704 | PASS | 1 |
| 2 | Block RAM, the table of BRAM.2: the content `w19`, all of block type 1 | `bram_a` | 3 | 442 | 1,286 | PASS | 3 |
| 3 | The search of S5.1 again: `zero` and `one`, all of block type 0 | `s5a` | 16 | 2,664 | 7,760 | PASS | 16 |
| 4 | The LUTs, the table of S5.2: `w16`, all of block type 0 (S5.3) | `s5a` | 8 | 1,332 | 3,880 | PASS | 8 |
| 5 | LUT RAM, one site (S2.3) | `s2a` | 5 | 764 | 2,242 | PASS | 5 |
| 6 | Shift registers (S2.4, part 2) | `s2a` | 4 | 496 | 1,448 | PASS | 4 |
| 7 | LUT RAM, 110 sites: the code run (S2.5, part 2) | `s2b` | 1 | 436 | 1,298 | PASS | 1 |
| 8 | Flip-flops, 222 sites (S3.4, part 2) | `s3b` | 2 | 931 | 2,773 | PASS | 2 |
| 9 | The check bits in block type 1 (BRAM.10) | `bram_b` | 2 | 782 | 2,308 | PASS | 2 |
| 10 | Block RAM, the table of BRAM.7: `w19`, all of block type 1 (BRAM.8) | `bram_b` | 3 | 442 | 1,286 | PASS | 3 |
| 11 | A write to block RAM with the bit sent as 0: three cells, there and back (BRAM.17, run 0) | `bram_b` | 1 | 429 | 1,190 | PASS | 1 |
| 12 | The same at 32 cells of eight memories (BRAM.14, run 5) | `bram_b` | 1 | 470 | 797 | PASS | 1 |
| 13 | LUT RAM written: 16 cells at four sites (S5.5, run 0) | `s2b` | 1 | 394 | 860 | PASS | 1 |
| 14 | LUTs written: 16 cells at four sites (S5.4, run 8) | `s5a` | 1 | 358 | 752 | PASS | 1 |
| 15 | The control: the first write of row 11 with the bit as it reads (BRAM.13, run 0) | `bram_b` | 1 | 139 | 391 | FAIL, as on `17A6` | 1 |
| | | | **50** | **10,090** | **28,975** | 49 PASS; the control FAIL | **50** |

## What holds

Each of the fifty runs holds in each of the seven points, with no difference under any of them.

1. **The same question.** The lists each run was sent are those of the run of `17A6`, byte for byte, and the design is
   the same file.
2. **The same verdict of the same judge.** 49 runs say PASS. The control says FAIL with the stop `17A6` had: status
   `0xb42` after one write of six, and the same three lines of what is wrong.
3. **The same records.** 10,090 records: each of the kind, at the address, with the number of frames and with the
   register of the record of `17A6`.
4. **The same frames.** 28,975 frames were read on the second die, and each has the content of the frame `17A6` read
   in that record of that run, bit for bit. The 2,773 of them that were read after a capture are among these: the
   plan held only the places of the table there and let the other bits be counted, and no bit differs, at a place of
   the table or elsewhere.
5. **The same status.** Bit 5 shows in 23 runs, after the records it shows after on `17A6`. No run shows a bit that no
   stored run of `17A6` that passed has shown.
6. **The same registers.** CTL0 reads `0x00000501` in the 49 runs that read it. IDCODE `0x13722093`, STAT
   `0x46107ffc`, COR0 `0x02003fe5` and COR1 `0x00000000` in the five runs of rows 11 to 15, which read them.
7. **The same words from the design**, but for the three kinds the plan names.

What the chains wrote is entry for entry what the chains of `17A6` wrote, the lines that name the runs apart:

| File | Step | What it has | Differences | Runs named, set aside |
|---|---|---|---|---|
| `candidates.json` | S5.1, made again from nothing | 32,768 candidates in 184 frames, none inverted | 0 | 16 |
| `confirmed.json` | S5.3 | 32,768 cells of `w16`, each as the table of S5.2 says | 0 | 8 |
| `ram_map.json` | S2.3 | 256 cells of one site | 0 | 5 |
| `srl_map.json` | S2.4, part 2 | 128 outputs at 256 places | 0 | 3 |
| `ff_map.json` | S3.4, part 2 | 1,776 flip-flops at 222 sites | 0 | 2 |
| `rule.json` | S3.4, part 2 | one rule at the 222 sites | 0 | 0 |
| `table/table.json` of S2.3 | its code run | | 0 | 1 |
| `table/table.json` of S2.4, part 2 | its code run | | 0 | 1 |

## What is set aside

Named in the plan before a run was made (section 3, points 7 and 8), counted here, and held to nothing.

| | Places that differ | In runs |
|---|---|---|
| the polls of a transfer | 8,886 | 50 |
| the words of U-Boot's own context in the header | 13 | 13 (rows 1 and 5 to 8) |
| the design's free-running counter | 61 | 47 (every row but 1 and 8) |
| the number of the die | 11 | 11 |
| whether, how often and where an output of a block RAM moved | 784 | 8 (rows 9 to 12 and 15) |

Nothing else differs in what the judges set down of the fifty runs and of the fifty runs of `17A6`.

## The writes

Rows 11 to 15, each stream one that `17A6` was sent, byte for byte.

- **With the bit of BRAM.18 sent as 0, a cell of block RAM keeps a write**: 70 writes of 70, at 35 cells of ten
  memories, on the low and on the high side of a pair, the bit at four of its ten positions.
- **With the bit as it reads, it does not**: one write, at the first of the 35 cells. The transfer ended without an
  error and the frame read afterwards is the frame read before. This is the control, and it came out as on `17A6`.
- **A located cell of LUT RAM and of a LUT is the cell when it is written**: 64 writes of 64 kept, at 32 cells of
  eight sites, and the design read each change.

The database has no line at the bit of BRAM.18, so `17A6` was its only witness. The second die is the second.

## What this does not say

- **That every run is of the second die, by measurement.** Eleven of the fifty give the number. The other 39 are of
  the second die by the readings round them: each part on the board began and ended with a run that gives the
  number. Section 7 of the plan asks beside that for the owner's word that the board was not exchanged in between.
  It is asked at the close (section 17 there), and this file was written before it was given.
  *2026-12-29, later: the owner gave that word, and closed the step (section 18 there).*
- **Anything of another kind of device, board, boot loader or image.** It is one more die of the same part, on the
  same kind of board, started from the same card, with one image.
- **The tables at more than these runs read** (section 9 of the plan): the table of S5.2 is held to one member that
  it was not made from; the LUT RAM of 110 sites in the 18 states of the code run; the flip-flops in the 71 states of
  part 2; block RAM with one content under each of its two designs. The census is not made again, and block type 2 is
  not read.
- **Of the bit a write to block RAM needs**: the other 31 bits between two memories; a write without the bit on the
  high side; six of the ten positions of the bit; 110 of the 120 memories.
- **Which of the two caused a difference, the die or the image**: nothing differs, so the question did not come up.
  The image and the die were both other in 13 rows, and nothing that is held changed.
- **Anything against the database.** The second die is held to `17A6` alone.
