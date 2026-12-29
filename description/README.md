# The structure description

The project made a description of the configuration memory of its device, the XC7Z010. The description is in 24 files of several forms. Two of them have a second file, `table.bin`, with the places. Each file is in the directory of the step that made it, and it is as that step made it. The file `index.json` names all the files. It has no result of its own.

`docs/results.md` tells what the project found. This directory tells where the data is.

## The files

| Kind | File | Entries | An entry |
|---|---|---|---|
| Frame addresses | `census/frame_census_17A6.json` | 5,256 | An address of a frame |
| LUT RAM | `evidence/s2_3_17A6_2026-11-23/ram_map.json` | 256 | A cell, one site |
| LUT RAM | `evidence/s2_5b_17A6/ram_map.json` | 28,160 | A cell, 110 sites |
| Shift registers | `evidence/s2_4b_17A6_2026-11-23/srl_map.json` | 256 | A place. Each of the 128 outputs has one place with its value. The other places have the opposite value |
| Flip-flops | `evidence/s3_3_17A6_2026-12-01/ff_map.json` | 8 | A flip-flop, one site |
| Flip-flops | `evidence/s3_4_part2_17A6/ff_map.json` | 1,776 | A flip-flop, 222 sites |
| LUTs of SLICEL sites | `evidence/s5_2_17A6/table.json` | 32,768 | A cell, 128 sites |
| Block RAM | `evidence/bram_2_17A6/table.json` | 2,211,840 | A cell of the 60 memories of 36 Kb |
| Block RAM | `evidence/bram_7_17A6/table.json` | 2,211,840 | A cell of the 120 memories of 18 Kb, at the same places |
| What takes a write: LUT RAM | `evidence/s4_3_part1_17A6/write_map.json` | 256 | A cell, from 0 to 1 and back |
| What takes a write: LUT RAM | `evidence/s4_3_part2_17A6/write_map.json` | 256 | A cell, from 1 to 0 and back |
| What takes a write: LUT RAM | `evidence/s5_5_17A6/write_table.json` | 44 | A cell, 11 sites |
| What takes a write: shift registers | `evidence/s4_4e_round1_part1_17A6/srl_write_map.json` | 256 | A place. 116 were written, with the registers at zero |
| What takes a write: shift registers | `evidence/s4_4e_round1_part2_17A6/srl_write_map.json` | 256 | A place. The same 116 were written, with the registers at one |
| What takes a write: shift registers | `evidence/s4_4e_round2_part1_17A6/srl_write_map.json` | 256 | A place. All were written, with the registers at zero |
| What takes a write: LUTs of SLICEL sites | `evidence/s5_4_17A6/write_table.json` | 344 | A cell, 23 sites |
| What takes a write: block RAM | `evidence/bram_14_17A6/write_table.json` | 480 | A cell, 120 memories |
| What takes a write: block RAM | `evidence/bram_17_17A6/cells.json` | 7 | A cell, seven memories |
| What takes a write: block RAM | `evidence/bram_18_17A6/places.json` | 130 | A write, for one of the 32 bits between two memories |
| A rule: LUT RAM | `evidence/s2_5b_17A6/rule.json` | 110 | A site that the rule comes from |
| A rule: flip-flops | `evidence/s3_4_part2_17A6/rule.json` | 222 | A site that the rule comes from |
| A rule: LUTs of SLICEL sites | `evidence/s5_2_17A6/rule.json` | 512 | A LUT that the rule comes from |
| The check bits | `evidence/check_word_2026-12-17/check_word.json` | 3,208 | A position of a frame, with its word of thirteen bits |
| The connections of one design | `evidence/s5_6b_17A6/graph.json` | 384 | An input of a LUT, with its driver |

A bit can be in more than one file. The count of the bits is in `docs/s6_plan.md`, section 15: 2,274,800 bits are located by measurement.

## How to read a place

- A place is a frame address, a word and a bit.
- The frame address is the value of the frame address register that the device gave.
- The words of a frame are 0 to 100, in the sequence in which the device gives them.
- Bit 0 is the least significant bit of a word.
- In most of the files, a place is one string: `0x00401222/62/31` is bit 31 of word 62 of the frame `0x00401222`. In the flip-flop maps, it is the three fields `far`, `word` and `bit`. In the table of S5.2, it is a list of three. In the two tables of block RAM, it is four bytes in the file `table.bin`; the field `what` of `table.json` tells how to read them.
- *Inverted* means that the place reads one when the cell or the output holds zero.

## How to read the index

Each file in `index.json` has these fields:

- `sha256` is the hash of the file. `schema_file` is its schema, if there is one.
- `label` is the label in the file, as its program wrote it. *Closed-book* means that the result uses only the observations of the device. *Half-open* means that it also uses the values that the design of the project put there. `note` tells what must be said together with the label.
- `entries` is the number of entries. `counted` tells where this number is in the file.
- `made_by` gives the step, the board, the date, and the section of the plan with the record.
- `held_since` tells what the file was compared with, where the result is, and what the result says. There are five ways: a confirming step, a write, the grade (a comparison with prjxray-db), the second die, and another source.
- `not_held_by` tells what the file was not compared with.

The field `how_to_read_it` of the index gives the details. The test `tests/test_description.py` compares each hash, number and section of the index with the files.

## What the index does not say

- A rule gives places at sites that were not measured. The device was not asked there. The index gives the result of the comparison with the database.
- The names of the sites, of the LUTs and of the memories come from the records of the build. The device does not give them.
