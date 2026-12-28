# BRAM.17 and BRAM.14: what is said before the write side is run again — 2026-12-28

`prediction.json` is what `host/bramp_predict.py` printed, on the host alone, from stored results and records
(docs/bram_plan.md, sections 48, 49 (point 6), 53.4, 53.6 and 66). No serial port was opened and nothing was graded.
No run of BRAM.17 or BRAM.14 had been made.

sha256 of `prediction.json`: `882fdcbf634791255257cf650bc43dfe101a90c95ad8127310c55ab7e2657166`

It is made from the lists of the two steps, and those from what the search made again found
(`evidence/bram_18_17A6/places.json`, sha256 `4d24725e3bc233f134a6d9ae186d6bfa248b9f93771615cdc538a6a8de729db8`):
for a memory on either side of a stretch, the second of the thirty-two bits between the cells of the stretch's two
memories — the one that reads one. In a frame that is bit 17 of word 4, 14, 24, 34, 44, 55, 65, 75, 85 or 95, by
the stretch.

For each of the eighteen runs — three of BRAM.17, fifteen of BRAM.14:

| what | what it says | what it rests on |
|---|---|---|
| the writes | each in its order — 976 writes, of cells of 120 memories: the frame, the bit it turns over, the cell of which memory that is, and whether it turns the cell over or back | as on 2026-12-25 (`evidence/bramw_prediction_2026-12-25`): the table of BRAM.7 (`evidence/bram_7_17A6`) and the rule of `host/bramw_states.py` |
| **the place of its memory** | beside each write: which bit of the gap of the memory's stretch, on which side, in which word of which frame of the stream. **It is sent other than it reads** | the search made again (`evidence/bram_18_17A6`): one cell on each side of one stretch, in one frame. **That the same bit serves every memory on that side of every stretch has not been measured: it is what these runs ask** |
| the design after a write | the cell's word through port A and through port B, and how many words the design's check of every word of every memory counts as unlike the content | as on 2026-12-25: the contents the design was built with; BRAM.8 and BRAM.10, where the design read what the table says |
| bit 5 | after which records bit 5 of the status shows: **after every record that reads frames** — 6,098 records in the eighteen runs | as on 2026-12-25: the map of the check bits (`evidence/check_word_2026-12-17`, `host/check_word.py`) asked of the frames BRAM.6 and BRAM.8 stored, with the bits that then stand turned over |
| the second frame of a stream | **not written**: in run 2 of BRAM.17 the first two writes change nothing. What every reading is if it is written is set down beside it | **nothing measured in block type 1**: S4.4e found it so in block type 0 (`docs/s4_plan.md`, section 69) |

What is new against 2026-12-25 is the place, and nothing else: the cells, the order of the writes, what the design
reads after each and where bit 5 shows are worked out by the same functions from the same stored frames.

Not said: what a write's transfer leaves in the status; whether an output of a memory moves; anything of a frame a
run does not read; what the place of a memory reads after a write, which the judge holds to what the read side
stored.

Where it came from (docs/bram_plan.md, sections 47.6 and 59.6). The question — which of the bits between two
memories lets a cell keep a write — goes back to a hint from outside this device; that it had to be asked of every
one of the thirty-two, each sent back before the next, comes from this device's own runs. The answer the lists are
made with is this device's alone. No bitstream was looked into and no database was opened.

The judge (`host/bramp_judge.py`) works out all of it again from the same inputs and reads nothing here. The chain
(`host/bramp_chain.py`) sends no run of BRAM.17 or BRAM.14 while this file is not what the program gives, or is not
in git as it stands. Its label says `half-open`: which memory a cell is of is what our own design put there.
