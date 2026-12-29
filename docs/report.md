# The report of zynq-selfmap

This report is for a reader who did not read the plans. It has no new result. Each number in it comes from a stored file, from a closed section of a document, or from a count of the files of the repository. Section 19 of `docs/s6_plan.md` gives the source of each number. The date of this report is 2026-12-29.

`README.md` is a shorter summary. `docs/results.md` gives the results in more detail. The plans (`docs/*_plan.md`) are the full record.

## 1. The question and the answer

### The question

A Zynq-7010 has a processor part (PS) and programmable logic (PL). The configuration memory of the PL contains the design that is loaded. A program on the PS can read this memory and write to it through a port, the PCAP. The vendor does not publish which bit of the memory is what. The tools of the vendor can give the positions of some bits of a design in a file. The project does not use that file.

The question of the project is: can the device find which bits of its own configuration memory are what, without a bit database? The result must be a description. Each entry of the description must refer to its evidence. The description is compared with an open database only after it is complete. This comparison is the *grading*.

### The answer

Yes, for the bits that a design can set to known contents: LUT RAM, shift registers, flip-flops, LUTs and block RAM. For the frame addresses and for block RAM, the measurement is complete. For the other types, it was made at a part of the sites.

| What | Found by measurement | How many the device has | The grading |
|---|---|---|---|
| Frame addresses | 5,256 | All that the device gives in block types 0, 1 and 2 | 5,144 agree. The database has no data for the other 112 |
| Cells of LUT RAM | 28,160 cells at 110 sites | 1,500 sites of this type | All agree |
| Shift registers | 256 places for 128 outputs, at one site | The same 1,500 sites | All are bits of the correct LUTs. The database does not give their sequence |
| Flip-flops | 1,776 at 222 sites | 35,200 at 4,400 sites | All agree |
| Cells of LUTs at SLICEL sites | 32,768 cells at 128 sites | 2,900 sites of this type | All agree |
| Cells of block RAM | 2,211,840 | All | All agree |

The numbers of sites and of flip-flops that the device has are from the database.

- **No bit that was measured differs from the database.**
- **One rule is incorrect.** The project made rules from the measured sites. The rules give positions at the sites that were not measured. One part of the rule for flip-flops is incorrect, by one bit, at 700 sites. The other two rules are correct at each site for which they give a position.
- **A place that was found by reading is the cell also for a write.** The prober changed one bit of a frame and sent the frame back. The design then read the change in that cell and in no other. This was shown for LUT RAM, for shift registers (at half of the places), for LUTs and for block RAM. For block RAM, one more bit must be sent as 0 (section 6). It was not asked for flip-flops.
- **A second board of the same type gave the same results** in 50 runs.
- **The part of the memory.** The project located 2,274,800 of the 16,625,408 bits of block types 0 and 1: 13.7 %. But 97 % of the located bits are cells of block RAM. In block type 0, which contains the logic, it is 0.50 %.
- **What the project did not look for**: the bits of routing, I/O and clocks. The proposal puts them out of scope.

## 2. The method

### The words

- A *frame* is 101 words of 32 bits. The device reads and writes complete frames.
- A frame has an *address*. The address contains the block type. Block type 0 contains the logic and the contents of LUTs. Block type 1 contains the contents of block RAM.
- A *place* is a frame address, a word and a bit.
- A *cell* is one bit of a memory or of a LUT in the design.
- The *prober* is the program on the PS. It reads and writes frames through PCAP.
- A *run* is one start of the prober on the board, with its records.

### The steps

1. A small design in the PL has cells with known contents. For LUT RAM, shift registers, flip-flops and block RAM, the design changes the contents while it operates. The contents of an ordinary LUT cannot be changed by the design. For LUTs, there is a family of 33 designs that differ only in the contents of the LUTs.
2. The prober reads the frames for each content. The search includes all the frames of the block type, not only the frames where the cells are expected.
3. The bits that change with the contents are the *candidates*.
4. Each cell has a number. Each content gives the cell one binary digit of its number. The candidate that reads the digits of a number is the place of that cell. The result is a table.
5. A content that was not used to make the table confirms the table.
6. For some of the cells, the prober makes a write. It reads the frame, changes one located bit, and sends the frame back. For block RAM, it also sends one more bit as 0 (section 6). The design reads its cell. Then the prober changes the bit back.
7. A rule is made from the measured sites. It gives the places at other sites of the same type.
8. The table and the rule are compared with prjxray-db, the database of Project X-Ray.

For the frame addresses, the method is different. Each read starts with a frame that has no meaning, the *pad*. The prober reads only the pad at an address, and then reads the address register. There the device gives the subsequent address. Then the prober reads the frame, and continues at the subsequent address.

### The rules of the work

- **Closed book.** Before the grading, no program reads a bit database, the contents of a bitstream, or a report of Vivado about the positions of bits. The permitted documents are the guides of the vendor (UG470, UG585 and, for block RAM, UG473) and the sources of the designs of the project.
- **The prediction comes first.** Where a prediction was possible, it was committed before the run.
- **The data comes before the interpretation.** Each result is saved without change. A program, the *judge*, gives the verdict. A test gives each stored result to its judge again, and the verdict must be the same. The test names the few verdicts that have an older form, and the one run that failed at that time and passes now, because a limit was corrected (section 7).
- **The safety of the device.** The programs can send only packets of permitted forms, in a permitted range of addresses. The prober checks this again when it operates. In a write, only located bits are changed. All other bits are sent as they were read immediately before. There is one exception, for block RAM; refer to section 6.
- **The programs are tested with faults.** The list has 7,219 *mutants*. A mutant is a copy of a program with one fault. For all of them but one, a test found the fault. That one changes the text of a program, but not what the program does.
- **The owner of the project gave the word** for each step on the board and for each grading. There is probably one exception. On 2026-11-21, a test that the author made by hand probably started one run that only reads frames. No result uses that run (`docs/bram_plan.md`, section 29). After this, a lock was added to the programs.

## 3. What was found

### The tables

`description/index.json` names all the files of the description, with their hashes. The most important tables are these:

| Kind | File | Confirmed by | Cells that were written | On the second board |
|---|---|---|---|---|
| Frame addresses | `census/frame_census_17A6.json` | Each address was read three times or more | — | The same frames at the 5,144 addresses of block types 0 and 1 |
| LUT RAM | `evidence/s2_5b_17A6/ram_map.json` | Each cell was set alone, at all 110 sites at the same time | 256 at one site, 44 at 11 sites | The 28,160 places read the same in 18 contents. 16 cells were written |
| Shift registers | `evidence/s2_4b_17A6_2026-11-23/srl_map.json` | Each output was set alone | All 256 places. 128 kept the write | The same table |
| Flip-flops | `evidence/s3_4_part2_17A6/ff_map.json` | Each place followed one flip-flop through 35 words, which is more than the codes need | None | The same table and the same rule |
| LUTs | `evidence/s5_2_17A6/table.json` | New contents, all 32,768 cells | 344 at 23 sites, and 64 at 16 sites in the second design | All 32,768 cells read as the table says. 16 cells were written |
| Block RAM, 60 memories of 36 Kb | `evidence/bram_2_17A6/table.json` | A new content, all cells | None in this design | The same frames |
| Block RAM, 120 memories of 18 Kb | `evidence/bram_7_17A6/table.json` | A new content, all cells | 486, in all 120 memories | The same frames. 35 cells were written |

The two tables of block RAM contain the same places. A memory of 36 Kb is two memories of 18 Kb: the even bits of its word are one half, and the odd bits are the other half.

### The connections between LUTs

A second design for LUTs has 64 LUTs at 16 sites. Each of the 384 inputs is connected to the output of another LUT or to a bit of a register. The prober changed one cell of each LUT and changed it back, in six members of the design: 768 writes. The design also changed each bit of its register, without a write to the configuration memory. From the readings alone, a program found what drives each input: 92 inputs are connected to LUTs and 292 to the register. Then the result was compared with the nets of the design. All 384 inputs agree. The method shows where a net ends. It does not show the wires of a net. The files are `graph.json` and `comparison.json` in `evidence/s5_6b_17A6/`.

### Where the question came from, and where the evidence came from

The proposal has two labels for a result, *closed-book* and *half-open*. The step with the second board uses *half-open* in a second sense. Thus this report does not use a label alone. For each result, it says two things.

| Result | The question came from | The evidence came from |
|---|---|---|
| Frame addresses | UG470, which gives the fields of the address | The device only. Before the first run, the author had seen the number of frames that the database has for one column. The prober and the judge do not use it |
| LUT RAM: the places of the cells in a site | UG470, which says that a readback can contain LUT RAM | The device only |
| LUT RAM: the site of a place | The same | The device, and the words that the design of the project put in each memory |
| Shift registers | The proposal, which says that a different device family uses only the odd places. Then a prediction was made from the table of LUT RAM | The device only |
| Flip-flops | UG470, which describes the capture of a state | The device only. Before this step, the author had seen the lines of the database for flip-flops of SLICEM sites. The numbers were not kept, and no program uses them |
| LUTs of SLICEL sites | The rules for LUT RAM and flip-flops, from which a prediction was made | The device, and the contents that the designs of the project put in the LUTs. The sites were selected after the grading of flip-flops, and because of it: the sample has all the types of position in a tile. The author had seen lines of the database for these LUTs. No program uses them |
| Block RAM | The proposal, UG470 and the census | The device, and the contents that the design put in the memories |
| The check bits of a frame | UG470, which says that a frame contains check bits | The device: 5,640 different contents of frames, from the runs for LUTs |
| Bit 5 of the status | The runs of the project, in which this bit came | The device only |
| The second frame of a write | General knowledge of the device family | The device only |
| The bit that a write to block RAM needs | A paper about a different device family | The two devices of this project only |
| The connections of a design | The proposal | The readings of the design after writes and after changes of its register. No program that finds them reads the nets of the design |
| The second board | The tables of the first board | The second device only |

The names of the sites, of the LUTs and of the memories are from the records of the build. The device does not give them.

## 4. The grading

The database is prjxray-db at commit `0a0adde` (2021-12-14). For each grading, the plan of the comparison was committed before the database was opened for it.

| What was compared | Date | Result | File |
|---|---|---|---|
| 5,144 frame addresses | 2026-11-15 to 2026-11-18 | All agree | `grade.json` in the directories of four chains, for example `evidence/s1b3_17A6_2026-11-17/` |
| 28,160 cells of LUT RAM, 256 places of shift registers, the rule | 2026-11-26 | All agree. The places of the shift registers were compared only as bits of the correct LUTs. The rule agrees at 990 sites that were not measured | `evidence/s2_grade_2026-11-26/` |
| 1,776 flip-flops, the rule | 2026-12-04 | All measured places agree. The rule agrees at 1,978 sites that were not measured, and is incorrect at 700 | `evidence/s3_grade_2026-12-04/` |
| 32,768 cells of LUTs | 2026-12-21 | All agree | `evidence/s5_grade_2026-12-21/` |
| 2,211,840 cells of block RAM, in both tables | 2026-12-25 | All agree. Each line of the database for these contents is in the table | `evidence/bram_grade_2026-12-25/` |
| The rule for LUTs, at 2,772 sites that were not measured | 2026-12-28 | All 556,032 cells agree at 2,172 sites. At 600 sites, the rule gives no position | `evidence/s5_rule_grade_2026-12-28/` |

Two outputs were not stored exactly as they came. On 2026-11-26, the program was changed after its first run in what it reports, but not in what it compares. The first output was not kept. On 2026-12-04, the first output was read before the file was stored. The program was not changed between the two runs.

### The list of differences

| | What | The file and the key |
|---|---|---|
| **It differs: one item** | A part of the rule for flip-flops. The rule gives eight bits for each type of site. In the database, the bits depend on the position of the site in its tile. At the 700 SLICEL sites that are the first of a tile with two SLICEL sites, the position of each of the eight bits is incorrect by one | `evidence/s3_grade_2026-12-04/grade.json`: `rule/the_slice` |
| **The database has it, and the project has no position for it** | The cells of LUTs at 400 SLICEM sites: 102,400 cells | `evidence/s2_grade_2026-11-26/grade.json`: `rule/sites_not_measured/in_a_column_of_sites_not_measured` |
| | The cells of LUTs at 600 SLICEL sites: 153,600 cells | `evidence/s5_rule_grade_2026-12-28/grade.json`: `in_a_column_the_rule_does_not_name` |
| | 17,600 flip-flops at 2,200 sites. The 700 sites above are a part of these | `evidence/s3_grade_2026-12-04/grade.json`: `rule/sites_not_measured/in_a_column_of_sites_not_measured` |
| **The project has it, and the database has no line for it** | The sequence of the outputs of a shift register | `evidence/s2_grade_2026-11-26/grade.json`: `s2_4/listed_not_graded` |
| | The 112 frames of block type 2 | `census/frame_census_17A6.json`: `totals/by_block_type/2` |
| | The behaviour of the device | Section 6 |
| **It was not compared** | The connections of the design. They were compared with the nets of that design | `evidence/s5_6b_17A6/comparison.json` |
| | The results of the second board. They were compared with those of the first board | `evidence/b2_compare_F8B3_2026-12-29/all.json` |
| | The check bits. They were compared with a published formula | `evidence/check_word_formula_2026-12-29/comparison.json` |
| **It is out of scope** | Routing, I/O, clocks, and the settings of a site or of a memory | — |

- The SLICEL sites that were measured for flip-flops were all the second of their tile. Thus the measurement could not show the difference at the 700 sites. The rule was not changed after the grading.
- The sites without a position are in columns in which no site was measured. The rules do not name the frames of these columns. The other parts of the rules were also compared with the database at these sites. They are correct there, except at the 700 sites.

## 5. The count

The count is over the 16,625,408 bits of the 5,144 frames of block types 0 and 1. Each bit is counted one time. The program is `host/located_s6.py`. The result is in `evidence/s6_count_2026-12-29/`.

| | Block type 0 | Block type 1 | Both | Part |
|---|---|---|---|---|
| All bits | 12,488,448 | 4,136,960 | 16,625,408 | 100 % |
| Located by measurement | 62,960 | 2,211,840 | 2,274,800 | 13.68 % |
| Given by a rule, not measured, and correct in the database | 825,040 | 0 | 825,040 | 4.96 % |
| Check bits of the frames | 50,232 | 16,640 | 66,872 | 0.40 % |
| A behaviour was seen, but the function is not known | 186 | 7,711 | 7,897 | 0.05 % |
| All others | 11,550,030 | 1,900,769 | 13,450,799 | 80.91 % |

One number alone does not tell the result. In block type 0, 0.50 % is located by measurement. In block type 1, it is 53.47 %.

The next table is for the types of cell in scope. The numbers of sites on the device are from the database, not from the device.

| Type of cell | On the device | Located by measurement | Given by a rule and correct | No position |
|---|---|---|---|---|
| Cells of LUTs at SLICEM sites | 384,000 | 28,416 | 253,184 | 102,400 |
| Cells of LUTs at SLICEL sites | 742,400 | 32,768 | 556,032 | 153,600 |
| Flip-flops | 35,200 | 1,776 | 15,824 | 17,600 |
| Cells of block RAM | 2,211,840 | 2,211,840 | 0 | 0 |

The count does not measure how much of the device is understood. A large part of it is a regular memory.

## 6. What the device does, and no table says

The database gives positions. It does not say what the device does with a read or a write. These results are from the runs of the project.

1. **The check bits of a frame.** Bits 0 to 12 of word 50 are a check of the contents of the frame. The project calculated the relation from frames that the device gave. For 3,208 positions of a frame, the relation gives a word of thirteen bits. On 2026-12-29, the relation was compared with the error-correcting code in the tools of Project X-Ray. All 3,208 words are the same. The project does not know how the device calculates the check. *Where:* `evidence/check_word_2026-12-17/`, `evidence/check_word_formula_2026-12-29/`.
2. **Bit 5 of the status** (`PCFG_SEU_ERR`). This bit comes after a read of a frame in which the check bits are not correct for the contents. Thus the relation says after which reads it comes. This was correct for 9,263 records of the runs that wrote to LUTs, and for 29,938 records of the runs for block RAM, without an exception. *Where:* `docs/s5_plan.md`, section 27; `docs/s6_plan.md`, section 4.
3. **The second frame of a write.** The prober sends the frame at the address and the frame after it. The device writes the first frame. It does not write the second. This was measured at one place in each of the two block types. *Where:* `docs/s4_plan.md`, section 74; `evidence/bram_17_17A6/`.
4. **Shift registers.** Each of the 128 outputs has one place that reads its value. The other 128 places read the opposite value: 120 outputs have one such place, the first output of each register has two, and the last has none. The 128 places with the value keep a write, and the design reads the change. The 128 places with the opposite value do not keep a write. *Where:* `docs/s4_plan.md`, sections 61, 67 and 76.
5. **A read of block RAM changes no cell, but it can change the outputs.** The output of a memory can change when the prober reads a frame with its cells, or when such a frame comes immediately after the last frame of the read. In two steps, the design read its memories at the same time. It got 173 incorrect words in approximately 7.2 million in the first step, and 81 in the second. *Where:* `docs/bram_plan.md`, sections 21, 28 and 33.
6. **The bit that a write to block RAM needs.** Between the cells of two memories, a frame has 32 bits that are not cells. One of them reads 1. If the prober sends it as it reads, the cell does not keep the write, and the transfer gives no error. If the prober sends it as 0, the cell keeps the write, and afterwards the bit reads 1 again. With 0, all the 974 writes that were sent at the frame of their cell were kept, at 486 cells of all 120 memories. With 1, the write was not kept at the four cells where this was measured. The other 31 bits have no such effect at the two cells where they were tested. Each of the 31 keeps the value that is sent, and the same bit of the next frame then reads the same value. The second device gave the same result: 70 writes with 0 were kept, and one write with 1 was not kept. The project does not know what these bits are. *Where:* `docs/bram_plan.md`, sections 47, 56, 65 and 69 to 71; `docs/second_board_plan.md`, section 17.
7. **Block type 2** has 112 frames. All contain zero. Their purpose is not known. *Where:* `census/frame_census_17A6.json`.
8. **The end of a row.** After the last frame of a row, the address register does not go on for one step. Then it gives the first address of the next row. At the end of the first row, one run read further. There are two such steps, and the device gave two frames without an address. They contain zero. *Where:* `docs/s1b_plan.md`, sections 31 and 37.
9. **LUT RAM is not masked** in a readback through PCAP with the designs of this project. The control register 0 reads `0x00000501`. *Where:* `docs/s2_plan.md`, sections 17 and 28.

## 7. What was incorrect, and what stopped

### Predictions

| The prediction | The result | Where |
|---|---|---|
| The places of the shift registers | Correct for all 128 places that it gave | `docs/s2_plan.md`, sections 41 and 44 |
| The positions of 440 memories of LUT RAM | Correct for 432. Eight memories, at two sites, are six columns of frames lower | `docs/s2_plan.md`, section 52 |
| Flip-flops: the positions of 888 at SLICEM sites, and only the columns of 888 at SLICEL sites | All correct | `docs/s3_plan.md`, section 52 |
| Cells of LUTs: seven statements about parts of a position. The column was given for only 240 of the 512 LUTs | Six statements correct. The sequence of the four frames of a LUT was incorrect | `docs/s5_plan.md`, section 14 |
| The frames and words of the 60 block RAMs | All correct | `docs/bram_plan.md`, section 19 |
| The division of a block RAM into two halves | Incorrect for the division of the bits. Correct for the pair and the address | `docs/bram_plan.md`, section 28 |
| When a read changes an output of a block RAM | Incorrect in the first form. The corrected form was tested in three new runs and was correct | `docs/bram_plan.md`, sections 28 and 33 |
| What the design reads after a write to block RAM, in the form that is used for block type 0 | Incorrect: the cell did not keep the write. The plan had named this as a possible result. After the bit of section 6 was found, the new prediction was correct for all 976 writes | `docs/bram_plan.md`, sections 44 and 69 to 71 |
| After which reads bit 5 of the status comes | Correct for each record | `docs/s5_plan.md`, section 20; `docs/bram_plan.md`, section 19 |
| The comparison of the rule for LUTs with the database, and of the check bits with the formula | "No difference", and there is no difference | `docs/s5_plan.md`, section 30; `docs/s6_plan.md`, section 17 |
| The count of the places that only a rule gives | 825,296 was said, and it is 825,040. An earlier count had 256 measured places in it | `docs/s6_plan.md`, section 15 |

The rule for flip-flops was not a prediction, but it also said more than its measurement. The grading showed this.

### Runs that stopped or failed

A program stops at the first problem. The record of the run is kept, and the owner decides the next step after the record was examined. In some cases, the cause was not found. These are the types of stop:

- **The first walk through the frame addresses stopped two times.** The receive memory of PCAP overflowed. The cause was a loop of the prober that waited for the transfer and stored data at the same time. Three series of tests found it. It is not known why the stores have this effect. After the correction, it did not occur again. *Where:* `docs/s1b_plan.md`, sections 15 to 24.
- **The end of a row.** The address register stayed the same for one step, and the program did not expect this. A later run stopped because it came to two such ends in one pass. *Where:* `docs/s1b_plan.md`, sections 28 and 67.
- **The equipment.** In three chains, and in the two runs of the first walk, the serial console lost characters of a result. In a fourth chain, U-Boot could not load the design. *Where:* `docs/s1b_plan.md`, sections 15 and 42; `docs/s2_plan.md`, section 28; `docs/bram_plan.md`, section 70; `docs/s5_plan.md`, section 22.
- **Two limits in the programs were incorrect**: a limit for a counter of the design, and the rule that the outputs of block RAM do not change during a read. The runs were correct. The owner decided the new limits, and the runs were made again. *Where:* `docs/s4_plan.md`, sections 54 and 55; `docs/bram_plan.md`, sections 15 and 16.
- **The device did something that was not expected**: the places of the shift registers with the opposite value do not keep a write; a cell of block RAM did not keep a write; and one of the 32 bits of section 6 also changed in the next frame. The chains of the last two stay stopped. *Where:* `docs/s4_plan.md`, section 61; `docs/bram_plan.md`, sections 44, 47 and 56.

### Corrections in the documents

The plans are in time sequence. A later section corrects an earlier section, and the earlier text stays. The stored descriptions were never changed after a grading.

## 8. What was not done

### The scope of the proposal

| In scope | What was done | What was not done |
|---|---|---|
| A census of the frames | Block types 0, 1 and 2, complete | After block type 2, one run read ten more frames, and all contain zero. It is not known where the address space of the register ends |
| The bits of LUT RAM, shift registers, flip-flops and block RAM | Refer to section 1 | LUT RAM at 1,390 sites, and all forms but `RAM64X1S`. Shift registers at all sites but one. Flip-flops at 4,178 sites. A write to a flip-flop |
| The bits of ordinary LUTs, then writes with a check | 128 SLICEL sites. Writes at 34 of them | 2,772 SLICEL sites. An ordinary LUT at a SLICEM site |
| The connections between LUTs, through their pins | One design with 64 LUTs | All other designs |

No site was measured afterwards where a rule is incorrect or gives no position. The owner decided this on 2026-12-29. Such a measurement needs a new design and a board. Also, the rules were already compared with the database at these sites. Thus the new measurement would not be independent of the database.

### The nine open questions of the proposal

| | Question | Where it stands |
|---|---|---|
| 1 | Is it possible to read all the frame addresses? | Yes for block types 0, 1 and 2 |
| 2 | What occurs at an address that does not exist? | Known only for the end of a row (section 6): the register does not go on, and the read gives zeros without an error |
| 3 | What is in block type 2? | 112 frames that contain zero. The purpose is not known |
| 4 | Is LUT RAM masked in the readback? | No, with these designs |
| 5 | Is it necessary to stop the design for a readback? | No for LUT RAM that is not written at that time. For block RAM, the cells do not change, but the outputs can. A memory that is written during the read was not tested |
| 6 | Does a capture through PCAP (GCAPTURE) work? | Not asked. The captures were made in the design, with `CAPTUREE2` |
| 7 | What is the sequence of the bits of LUT RAM and of shift registers? | Known for `RAM64X1S` and `SRLC32E` |
| 8 | Can the program return to U-Boot and save its result? | Yes |
| 9 | Does the path from the PS to the PL operate in such a program? | Yes |

### What the stages left

These items are known, and they were not done. Most of them would change a program of the record at the end of the project. None of them changes a result in this report.

- Some small changes of the console program and of the program that sends files to the board. The console program contains the name of the serial device, and it does not close its log.
- A message of the prober gives word 9 where a different word is meant.
- The linker script of the first test program (`probes/ret2uboot`).
- Some paths of the development computer are in the programs, and there are small items in three tools.
- In the design `bram_b`, a change of port B is not counted if it comes in the same clock cycle as a change of port A.
- The later tables have no schema.
- The program for the mutants copies all of `evidence/` for each copy.
- One sentence at the start of `host/grade_s5_rule.py` is not exact.
- The full list of mutants was not judged again in one series. Each mutant was judged at least one time, but not again after each later change of its program.
- The copy of the repository on a server for the mutants is old. It is not used again.

## 9. What can be claimed

The proposal permits one statement, with its limits. **In a search of the literature as of 2026-12, the author did not find a device that locates the bits of its configuration memory itself: by contents that a design sets and by a readback through the configuration port, without a database and without the logic location file of the vendor.** This is a statement about a search. It is not a claim to be the first.

- The mechanisms that the method uses have precedents: a readback on the chip through ICAP (2013), a processor of a Zynq that reads and writes frames of block RAM through PCAP (2021), and flip-flops of a Zynq that are read through PCAP after a capture (2023). In all the works that were read, the positions came from the tools of the vendor, or from an analysis on a host computer. `proposal.md`, section 9, has the references.
- Two papers of the search were not read, and thirteen were not available. Of some papers, only parts were read.
- The project claims no new mechanism. It is engineering and measurement.

The limits of the results:

- One type of device, the XC7Z010, on two boards of one type. The tables were made on one device. On the second device, 50 runs were made, not all.
- One database for the grading.
- In block type 0, the measurement is a sample. At the other sites of the measured columns, a rule gives the positions. The database agrees with them, but the device was not asked there. In the other columns, no rule gives a position.
- 486 of the 2,211,840 cells of block RAM were written, in one design.
- The author of the programs knows devices of this family. *Closed-book* tells what the programs use. It does not tell what the author knows.

## 10. What it cost

| | |
|---|---|
| Time | 2026-11-13 to 2026-12-29. There were runs on 35 of these days |
| Runs | 573 records: 523 on the first board and 50 on the second |
| Time on the board | Approximately four minutes for a run, from start to start. In total, approximately 46 to 52 hours. This is an estimate from the start times |
| Write streams | 4,630: 1,833 for LUT RAM and shift registers in stage S4, 1,544 in stage S5, 1,118 for block RAM, and 135 on the second board. Twelve more are on the branches for experiments |
| Designs | Eight. One of them has 33 members and one has six |
| Programs | The prober: approximately 4,400 lines of C. The host programs: approximately 42,000 lines of Python in 156 files |
| Tests | 3,450 tests, in 115 files |
| Mutants | 7,219 |
| Data | Approximately 1.9 GB in the repository. Most of it is the stored runs |

Section 19 of `docs/s6_plan.md` tells how each number was counted. The files of the tests have approximately 74,500 lines, which is more than all the programs. When the programs exist, a run costs little: the 50 runs on the second board took less than four hours.

## 11. What comes after this project

This project ends with this report. Two subjects were discussed. Each is a new project, with a proposal of its own. Nothing of them is decided here.

- **Routing.** A design cannot change its own routes while it operates, and a program in the device cannot see each wire. A write to an unknown bit can connect two drivers. Thus the method must be different.
- **A device without a PS**, the XC7K70T. The prober cannot use PCAP there. It needs a different access path.

What this project gives to them: the prober and its checks, the method of the digits, the check bits of a frame, the two rules for a write (the second frame is not written, and block RAM needs one more bit), and the experience that a rule says only what its sample contains.

## How to check this report

- `SELFMAP_NO_BOARD=1 python3 -B -m unittest discover -s tests` runs all the tests. They use no board. `README.md` lists the necessary tools.
- `tests/test_evidence_audit.py` gives each stored result to its judge again.
- `tests/test_description.py` compares the index of the description with the files.
- `tests/test_located_s6.py` and `tests/test_check_word_formula.py` calculate the count and the comparison of the check bits again.
- With prjxray-db beside the repository, `tests/test_grade_*.py` make each grading since stage S2 again and compare it with the stored file.
