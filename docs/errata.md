# Errata for `v1.0.0`

This file describes errors that were found after the tag `v1.0.0` (commit `2cdcc95`). The tag does not move, and the other files stay as they are. The line numbers are those of `v1.0.0`.

No item in this file changes a stored run, a table, a rule, a grading or the count.

## Found on 2026-12-29

An external review of `v1.0.0` found items 1 to 6. The author compared each of them with the source. During this check, the author found the second location in item 3, and the runs in item 5 that are not BRAM.9e. The review did not make the gradings again, and it ran only a part of the tests.

Item 7 comes from a search of the literature that the author made later on the same day.

### 1. The disk space for the tests in copies

- **Where:** `README.md`, line 180, and `tests/suite_in_copies.py`, line 22.
- **The text says:** Eight copies are approximately 13 GB. The program does not start if less than approximately 21 GB is free. One copy is approximately 1 GB.
- **Correct:** Eight copies are approximately 16 to 17 GB. The program does not start if less than approximately 25 to 26 GB is free. The larger numbers include the files that the tests build. One copy is approximately 2 GB.
- The numbers in `README.md` were correct on 2026-12-24. The runs that were stored after that date made the repository larger. The program calculates the necessary space before it starts. Thus the incorrect numbers do not change what it does.

### 2. The end of a row

- **Where:** `proposal.md`, lines 367 and 368 (section 11, question 2, *Status*).
- **The text says:** "The address register stands still for one step and then names the next row or block type."
- **Correct:** There are two such steps. One read continued after `0x00001ba9`, the last address of the first row. After one, two, three and four more frames, the register gave `0x00001ba9`, `0x00400000`, `0x00400000` and `0x00400001`.
- `docs/s1b_plan.md`, sections 31 and 37, and `docs/report.md`, part 6, item 8, are correct. Section 19 of `docs/s6_plan.md` told of this difference, but the line in the proposal was not corrected.

### 3. The sites for which a rule gives positions

- **Where:** `README.md`, line 140, and `docs/report.md`, line 31.
- **The text says:** "For the other sites, a rule gives the positions", and "The rules give positions at the sites that were not measured".
- **Correct:** A rule gives positions only in the columns of sites in which a site was measured. In the other columns, it gives no position.

| Rule | Sites of this type | Measured | Not measured, and the rule gives positions | The rule gives no position |
|---|---|---|---|---|
| LUT RAM | 1,500 | 110 | 990 | 400 |
| Flip-flops | 4,400 | 222 | 1,978 | 2,200 |
| LUTs of SLICEL sites | 2,900 | 128 | 2,172 | 600 |

- The 700 sites at which a part of the rule for flip-flops is incorrect are a part of the 2,200 sites.
- The count of 825,040 positions contains only positions that a rule gives. Parts 4, 5 and 9 of the report are correct.

### 4. One of the 990 sites

- **Where:** `README.md`, line 140; `docs/report.md`, line 121; `docs/results.md`, line 82; `description/index.json`, line 345.
- **The text says:** The 990 sites were not measured.
- **Correct:** The LUT RAM of these 990 sites was not measured. But step S2.4 measured the shift registers at one of them, `SLICE_X34Y70`. They use the same 256 places. The rule gives 253,440 positions at the 990 sites, and 253,184 of them were not measured in any step.
- The count uses 253,184. It is correct.

### 5. Bit 5 of the status after reads of block RAM

- **Where:** `README.md`, line 113. The same number is in `docs/bram_plan.md` and in `docs/s6_plan.md`, section 4.
- **The text says:** The relation was correct at all 21,672 reads of BRAM.1 to BRAM.10.
- **Correct:** These are not all the reads of these steps. The number does not contain the 516 reads of the first run of BRAM.1, after which the chain stopped, and the 128 reads of BRAM.9e. The relation is also correct at these 644 reads. With them, the number is 22,316.
- `docs/report.md`, line 179, gives 29,938 records: the 21,672 reads and the 8,266 records of BRAM.14 and BRAM.17. It does not say that these are all the records, and they are not. The relation is also correct at the reads of BRAM.12, BRAM.13, BRAM.16 and BRAM.18, and at those of the second board.
- `host/bram_bit5.py runs <directory>` compares the relation with the reads of block type 1 in the stored runs. It was used on each directory with runs for block RAM on 2026-12-29: 26,948 reads on the first board and 2,288 reads on the second, without an exception. These numbers contain only the reads in the list of each run. They do not contain the writes, or the three reads that the prober makes with each write: two before it and one after it.

### 6. A tool that no document names

- **Where:** `README.md` and the documents in `docs/`.
- **What is missing:** `host/s1a_run.py` sends files to the board with the program `sb`, from the package `lrzsz`. A run on the board needs it. The tests do not use it.

### 7. Earlier works on the bit that a write to block RAM needs

- **Where:** `README.md`, line 133; `docs/results.md`, line 567; `docs/roadmap.md`, lines 97 to 99; `docs/bram_plan.md`, lines 6061 and 6062; `docs/second_board_plan.md`, lines 31, 32 and 789; `evidence/b2_compare_F8B3_2026-12-29/RESULT.md`, line 117.
- **The text says:** prjxray-db has no line for this bit. Thus `17A6` was the only device that showed it, and `F8B3` is the second.
- **Correct:** prjxray-db has no line for this bit, but two earlier works describe the effect, and one of them used a device of the same family. `17A6` and `F8B3` are the only devices of this project that showed it.

| Work | Device and port | What it says |
|---|---|---|
| Malik, Karabulut and Aysu, "EPOCH: Enabling Preemption Operation for Context Saving in Heterogeneous FPGA Systems" (arXiv 2501.16205, 2025-01-27; IEEE Access 14, 2026, DOI `10.1109/ACCESS.2026.3692398`) | XC7Z020, PCAP | A readback of a frame of block RAM "changes certain bits to '1'", and "these bits must be reverted to their original value of '0' to restore BRAM contents successfully". Its equation 1 gives the words 4, 14, 24, 34, 44, 55, 65, 75, 85 and 95. The text gives "bit number 18". |
| Happe, Traber and Keller, "Preemptive Hardware Multitasking in ReconOS" (ARC 2015, DOI `10.1007/978-3-319-16214-0_7`) | Virtex-6, ICAP | After the readback, certain bits of the configuration of block RAM are changed, "otherwise BRAM contents will not be restored". This is "not described in official Xilinx documentation". The slides of the talk do not tell which bits. |

- The ten words are those of this project. The first work gives bit 18, and this project gives bit 17, counted from 0. The first work does not tell if it counts this bit from 0 or from 1. If it counts from 1, the bit is the same. The measurements of this project agree with that. In these words, only bit 17 reads 1 for all contents. When bit 18 was changed and bit 17 was not, the cell did not keep the write, at the two cells where this was tested (BRAM.18).
- **Also not complete:** the lists of earlier works in `proposal.md`, section 9, and in `docs/report.md`, line 268. They do not contain these two works.
- **What does not change:** The author found the two works after the tag. No run, table or judge uses them. The question about this bit came from the paper that `docs/bram_plan.md`, section 47.2, names. The statement in part 9 of the report stays as it is: in both works, the addresses of the frames come from files that the tools of the vendor make.
- The author read only parts of the first work: those about block RAM, PCAP and the source of the addresses. Of the second work, the author read the slides of the talk (<https://pdfs.semanticscholar.org/725e/b51256bf997752a86489884d452cb05f89c9.pdf>), not the paper.

## For a project that copies programs from this one

These items are not errors in a result, and they have no effect in this project. The same review found them.

- `prober/sm_board.c`, line 16, `hal_sync()`: the instruction `dsb sy` has no `"memory"` clobber. In this build, `hal_sync()` is a separate function, and `prober/sm_core.c` calls it. Thus the compiler does not move an access to the buffers across the barrier. If you use link-time optimization, or if you make the function `static inline`, write `__asm__ volatile("dsb sy" ::: "memory")`.
- `tests/test_pl_s2a.py`, line 25, `tests/test_pl_s3a.py`, line 30, and `tests/test_pl_s3b.py`, line 32: the location of the simulation models of Vivado is fixed in the program. `README.md`, line 199, tells the location. There is no environment variable for it, as there is for the ARM compiler (`XGCC`).
- `host/s1a_run.py`, line 1093, `ymodem_send()`: the function closes the serial port and then starts `sb`. If `sb` does not end in time or does not start, the function does not open the port again. In this project, the run then stops and sends nothing more. A program that continues after such a failure must open the port again.
- `prober/sm_core.c`, line 601, `read_deep()`: `extra` must not be 0, because C does not permit an array of length 0. The two callers make sure of this. Keep that check.
- `host/check_word_formula.py`, line 67, `step()`: the function does not end if `data` is negative. A word of a frame is never negative.
