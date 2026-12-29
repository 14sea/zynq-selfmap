# The check a frame carries of its content, made from stored reads (2026-12-17)

No board was used. `host/check_word.py learn` made `check_word.json` from the raw words of the stored runs of S5.1 to S5.3;
`host/check_word.py hold` held it to bit 5 of the status after every stored read of a frame of block type 0 and made
`held.json`. `docs/s5_plan.md`, section 18, has what follows from it.

**The map.** S5.2 found thirteen bits of a frame that move with the cells and are no cells: bits 0 to 12 of word 50. Each
other place of a frame is given a word of thirteen bits, so that the sum without carry of the words of a frame's ones
is what those thirteen bits read. The stored frames have 5,640 different contents. 3,208 of them were needed to solve for the
words; **the other 2,432 had to come out right, and all did**.

- 3,208 places have a word. Eleven have none, all in word 50 (bits 13, 15, 16, 17, 19, 24, 26 to 29, 31): no stored
  frame has one of them set.
- No two words are alike, and each has an odd number of ones. So one bit turned over, or two or three, never leave
  the thirteen bits right.

**Bit 5.** Said: the bit shows after a read if the thirteen bits of one of its frames are not what its content gives, and
otherwise not.

| | reads | the bit showed |
|---|---|---|
| said to show | 7,809 | 7,809 |
| said not to | 52,637 | 0 |

204 runs, S2.2 to S5.5; no read of which nothing could be said. 53,786 of the reads, and all 7,809 after which the bit
showed, are of runs the map was not made from. Among them are the 63 of S5.5 of which its own rule had said nothing.

**What it does not show.** The runs were stored when the rule was made, so nothing here was said beforehand: S5.4 is the first
step for which it is. The reference frame, reads of other block types, and the runs from before stage 8, whose records
do not have the status after the read, are not among the reads. The map is of this device, at the addresses that were read.

*2026-12-29:* the map was held to a published formula, the error-correcting code in the tools of Project X-Ray: the same word at
all 3,208 places (`evidence/check_word_formula_2026-12-29/RESULT.md`). Nothing of the map was changed.
