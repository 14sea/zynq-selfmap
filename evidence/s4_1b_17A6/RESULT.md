# S4.1, the second run: a frame sent back as read, the RAM set by user logic — EBAZ4203 `17A6`, 2026-12-05: PASS; but the frame written was not one that user logic had changed

**The run passes on everything it is held to, as the first did** (`evidence/s4_1a_17A6/RESULT.md`): the two readings
before the same; the stream the plan's, the guard's word 0; the transfer ended after 37 polls with `50033004`, no
error bit; the reading after is what was sent; STAT after the write `0x46107ffc`; no edge of INIT in any status
word; no bit of the 72 frames differs between a state and the first; IDCODE, CTL0, COR0, COR1 the same before and
after and what S3.0 and S4.0 read; the reference frame the same. The design from its own side: its 64 writes to the
RAM counted, every address reading what was written before and after the write and in every state — `0` at the even
addresses, `f` at the odd —, the shift registers as loaded, the counter going on at each of 14 readings (largest
step 3,475,170). Bit 5 after the same two reads in each state as in the first run, cleared each time.

**What it was made for, it does not show — a fault of the plan, found in this result.** Section 14 says of this
run: "The frame read at `0x00401220` and sent back then holds cells user logic set." It does not. The state the run
sets (S2.3's code state 0: every cell holds bit 0 of its address) puts ones into the cells at odd addresses, and by
S2.3's own map (`evidence/s2_3_17A6_2026-11-23/ram_map.json`) the frame `0x00401220` holds only cells of even
addresses — as does `0x00401222`; the odd ones lie in `0x00401221` and `0x00401223`. So:

- **The frame written, `0x00401220`, is bit for bit the frame the first run wrote** (its digest in the three
  readings of the write is the same in both runs, `8eed31a8…`): the frame as loaded.
- What differs is the second frame of the stream, the one at `0x00401221` that goes with it (`87c6f18c…` in the
  first run, `4ae90531…` here): that one does hold cells user logic set.

What the run does show beyond the first: a write to `0x00401220` with user-set cells of the same RAM standing in the
frames beside it leaves those cells as they were — the design reads `f` at every odd address after the write as
before it — and a stream whose second frame is not the loaded one is taken as the first run's was. What it does
not show: that a frame which differs from the loaded one can be sent back as read. That is still open.

I chose the state without looking at which addresses lie in which frame; nothing in the host side asks that the
frame written holds a cell the run's state sets, so no test and no judge could notice. What to do about it is the
owner's to decide (docs/s4_plan.md, section 20).

Nothing was graded: there is nothing here to grade.

## The run

On the same word as the first run (section 15, point 10: the second only if the first passed and is stored and
committed), after the first run's result was read and the listing of status bits corrected (`48675e0`), and on the
owner's word that the second might then follow. The host side at commit `48675e0`; the image as before (kept
here); the set `s4_1b` (kept here as `expected_s4_1b.json`), its word for COR1 `00000000` from S4.0's stored run;
`s2a.bit` from the card. Nothing heavy ran on this machine during the run.

- Pre-check 22:41 UTC (`precheck_console.log`): the prompt, the U-Boot of this board's card, status `50033004` as
  the first run had left it, `s2a.bit` with `filesize=1fcc13`; a `reset`; `Model: Ebang EBAZ4203`, status
  `a802000a`.
- 22:41:53–22:43:59 UTC: the one run (`run/`, `run.out`, `run.times`); the run script returned 0. Status after the
  load `50021004`.
- The prober: `SM10 start`, `SM10 end status=00000001 records=00000059 anomalies=00000000 words=0000b2dc`; it
  returned `0x0` to U-Boot.
- The result is the board's: the checksum on the board before the save is the checksum on the host after the pull
  (`32a13ce8`); the card copy (`sb149331.bin`) verified; none of the 23 pieces pulled a second time; no reply not
  whole; no reply showed an exception or a restart. Status afterwards `50033004`.
- The whole suite with the run stored: 1,742 OK (2 skipped). Committed as stored (`ea12c45`) before the result was
  read.
- After the run nothing was sent to the board. It stands at the U-Boot prompt with `s2a` loaded.

`status_seen.json`: 443 status words, bit 5 in 24 of them, no other bit.
