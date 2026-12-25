# BRAM.11: what is said before the write side is run — 2026-12-25

`prediction.json` is what `host/bramw_predict.py` printed, on the host alone, from stored results and records
(docs/bram_plan.md, sections 39 and 41). No serial port was opened and nothing was graded. No run of BRAM.12,
BRAM.13 or BRAM.14 had been made.

sha256 of `prediction.json`: `29a4d55485598c836f4894cb3e717846c78a86af3e44b8933596370185882113`

For each of the twenty runs:

| what | what it says | what it rests on |
|---|---|---|
| the writes | each in its order: the frame, the bit it turns over (none where a frame is sent back as it was read), the cell of which memory that is | the table of BRAM.7 (`evidence/bram_7_17A6`) and the rule of `host/bramw_states.py` |
| the design after a write | the cell's word through port A and through port B, and how many words the design's check of every word of every memory counts as unlike the content: one more for a cell turned over, one fewer for a cell turned back | the contents the design was built with; BRAM.8 and BRAM.10, where the design read what the table says |
| bit 5 | after which records bit 5 of the status shows: **after every record that reads frames** — 6,801 records in the twenty runs | the map of the check bits (`evidence/check_word_2026-12-17`, `host/check_word.py`) asked of the frames BRAM.6 and BRAM.8 stored, with the bits that then stand turned over: by the map the check bits of none of the frames read fit. The map held at the 21,672 reads of BRAM.1 to BRAM.10 |
| the second frame of a stream | **not written**: in run 2 of BRAM.13 the first two writes change nothing. What every reading is if it is written is set down beside it | **nothing measured in block type 1**: S4.4e found it so in block type 0 (`docs/s4_plan.md`, section 69) |

Not said: what a write's transfer leaves in the status; whether an output of a memory moves when a frame is
written; anything of a frame a run does not read.

**A guess of the author that is in no program**, labelled as one: that a frame of block type 1 takes this stream
at all, as frames of block type 0 do. BRAM.12 cannot show it either way (a frame sent back as read reads the same
if it was not written); BRAM.13 will.

The judge (`host/bramw_judge.py`) works out all of it again from the same inputs and reads nothing here. The chain
(`host/bramw_chain.py`) sends no run while this file is not what the program gives, or is not in git as it stands.
Its label says `half-open`: which memory a cell is of is what our own design put there.
