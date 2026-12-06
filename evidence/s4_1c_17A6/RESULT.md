# S4.1, the third run: a frame that is not the frame loaded, sent back as read — EBAZ4203 `17A6`, 2026-12-06: PASS

Question (docs/s4_plan.md, sections 20 and 22): the second run was to send back a frame holding cells user logic
had set, and the frame it wrote held none. This run sets every cell of the design's LUT RAM to one first, so that
the frame at `0x00401220` differs from the frame loaded in all 64 of its cells of the RAM. It is read twice, sent to
the device as it was read with the frame after it, and read again. Does the device take the stream, and is anything
not as it was?

**The device took it, and nothing is other than it was. The frame sent was not the frame loaded.**

- **The frame written differs from the loaded one in 64 bits, and they are its 64 cells of the RAM.** The judge
  holds the run's readings, in each of its three states, to the 36 frames S2.3's code run stored for the RAM all
  zero: 256 bits differ, all 256 are the cells this run sets, at the places S2.3's map has for them, and no other
  bit of those frames differs; 64 of them lie in `0x00401220`. The frame's digest in the three readings of the
  write is `8e251eef…`; in the first two runs it was `8eed31a8…`, the frame as loaded.
- The frame that goes with it in the stream, `0x00401221`, is `4ae90531…` — as in the second run, where all 64 of
  its cells were set too.
- The two readings before (A, B) are the same, both frames. The stream that stood in the buffer is the plan's, word
  for word, and the host's write policy passes it. The prober's guard word is 0.
- The transfer ended after 37 polls with status `50033004`: no error bit, `PCFG_DONE` set. The status after it is
  the same word.
- The reading after (C) is what was sent, both frames. STAT after the write is `0x46107ffc`, the word before the
  first state: `ID_ERROR` and `CRC_ERROR` clear.
- No edge of INIT in any status word of the run, and none before it (the header's first status word `50021004`).
- The 72 frames of the two columns, read in each of the three states: no bit of 232,704 differs between a state and
  the first.
- IDCODE, CTL0, COR0 and COR1 read the same before the first state and after the last, and what S3.0 and S4.0 read:
  `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT the same three times. The reference frame the same
  before and after.
- The design from its own side: its 64 writes to the RAM counted; every address reads `f` before the write, after
  it and in every state; the counter going on at each of 14 readings (largest step 3,481,387); the design says
  nothing wrong.
- Bit 5 of the status after the same two reads in each state as in the first two runs (records 28, 29, 57, 58, 81,
  82), cleared each time. `status_seen.json`: 443 status words, bit 5 in 24 of them, no other bit — the listing is
  the second run's, word for word.

**What this adds to the first two runs**: a frame that differs from the loaded one — changed by the design's own
writes, not by a stream — can be sent back as read; the device takes it, the 64 cells stay set as the design reads
them and as the frames read, and nothing else read afterwards changes. The question the second run left open is
answered.

**What it does not show** is what no run of S4.1 can (section 14): that a frame is written at all. A stream the
device took and then ignored would read the same. No bit has been changed by a write.

Nothing was graded: there is nothing here to grade.

## The run

On the owner's word of 2026-12-06 ("push, then the board"), after the three commits of sections 21 and 22 were
pushed (`97142b2`). The host side at that commit; the image as in every run of S4 (`413c28e3…6189`, kept here); the
set `s4_1c` (kept here as `expected_s4_1c.json`), its word for COR1 `00000000` from S4.0's stored run; `s2a.bit`
from the card. The storing was rehearsed on the made-up device first. Nothing heavy ran on this machine during
the run.

- Pre-check 10:42 UTC (`precheck_console.log`): the prompt, the U-Boot of this board's card, status `50033004` as
  the second run had left it, `s2a.bit` with `filesize=1fcc13`; a `reset`; `Model: Ebang EBAZ4203`, status
  `a802000a`.
- 10:42:50–10:45:00 UTC: the one run (`run/`, `run.out`, `run.times`); the run script returned 0. Status after the
  load `50021004`.
- The prober: `SM10 start`, `SM10 end status=00000001 records=00000059 anomalies=00000000 words=0000b2dc`; it
  returned `0x0` to U-Boot.
- The result is the board's: the checksum on the board before the save is the checksum on the host after the pull
  (`4e8da50f`); the card copy (`sb153c2a.bin`) verified. One of the 23 pieces (piece 11) came over the console four
  words short and was pulled a second time, as the run script does; 111 of the 261 stored runs with a record of the
  pull have such a piece. No reply not whole; no reply showed an exception or a restart. Status afterwards
  `50033004`.
- The whole suite with the run stored: 1,758 OK (2 skipped). Committed as stored (`93804c3`) before the result was
  read.
- After the run nothing was sent to the board. It stands at the U-Boot prompt with `s2a` loaded and every cell of
  the RAM one.
