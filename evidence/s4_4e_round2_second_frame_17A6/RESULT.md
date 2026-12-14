# S4.4e, round 2: is the second frame of a write's stream written? — EBAZ4203 `17A6`, 2026-12-14: it is not, as said beforehand

Question (docs/s4_plan.md, section 68): a write's stream carries two frames — the frame at the address written and
the frame the device has after it. Every stream before this run carried the second **as it was read a moment
before**, so none of them could tell whether the device writes it. This run sends, twice, a stream whose second
frame has one bit turned over, at a place where a write is known to be kept and to show: a cell of the design's
RAM. Said beforehand (section 69): `not_written`. Either answer passes; `neither` is a halt.

| write | the stream's address | what the stream carries | what came out |
|---|---|---|---|
| 0 | `0x00401220` | that frame as read; `0x00401221` with word 62, bit 31 (cell 9 of the RAM) turned over | **not kept**: reading C is reading B in every bit; the design read every cell as loaded; no bit of the 72 frames other than at the start |
| 1 | `0x00401220` | the same | **not kept**, the same in everything |
| 2 | `0x00401221` | that frame with the same bit turned over; `0x00401222` as read | **kept**: reading C is what was sent; the design read cell 9 otherwise and no other cell; one bit of the 72 frames other than at the start, the bit sent |
| 3 | `0x00401221` | that frame with the bit turned back; `0x00401222` as read | **kept**: everything as at the start |

**The answer: the second frame of a stream is not written — at this place, twice. The same bit sent as the first
frame of a stream is.**

## The run

- **The owner's word**, 2026-12-14: `s4_4es` may go.
- **Before it**: the set (`expected_s4_4es.json`) and the image (`prober.bin`, 23,940 bytes, sha256
  `0276edae…86d3` — the image of round 2, which the step before this showed to do with a set of the first form
  what the old image did, `evidence/s4_4e_round2_again_17A6/`) kept in this directory. The precheck
  (`precheck_console.log`, 18:55:26Z): read-only commands and one reset — one SPL banner, the model line of the
  EBAZ4203, `INT_STS` `a802000a`.
- **The run** (`run.out`, `run.times`, `run/`): `host/s1a_run.py --stage s4_4es --go`, 18:55:35Z to 18:58:36Z,
  exit 0, under `s2a` loaded anew. PASS, no stop, no problem; 152 records; 78,502 words, pulled in 39 pieces
  with the board's crc32 (`f7e90af5`), none asked for twice; the card's copy written and verified; the console
  `SM10 start` and its end line, no restart; `INT_STS` afterwards `50033004`.
- This is the first run on the board with a write block of the second form: a flip in the second frame of a
  stream, and a bit named for reading C.

## What was seen

- **The start**: the 36 frames S2.3 stored, held bit for bit; the design read all 64 addresses of its RAM as
  loaded.
- **Writes 0 and 1** (records 30 to 34 and 59 to 63): readings A and B the same; the stream the plan's, with the
  one bit turned over in its second frame; the transfer whole; STAT after it `0x46107ffc`. **Reading C — the
  two frames read back — is reading B in every bit.** It is other than what was sent in one bit, the bit sent
  turned over, which the block names for these two writes; in no bit that is not named. The bit at the place: 0
  before and 0 after. After each of the two the design read every cell as loaded, in three sets of readings, and
  the 72 frames of the two columns were the first state's in every bit.
- **Writes 2 and 3** (records 88 to 92 and 117 to 121), the check — what S4.3 did with every cell: the bit 0
  then 1 at write 2, 1 then 0 at write 3; reading C what was sent, one bit other than reading B, each time. With
  the bit standing the design read cell 9 otherwise than loaded and no other cell, in the three sets of readings
  between the two writes, and the 72 frames were other than the first state's in one bit: `0x00401221`, word 62,
  bit 31. After write 3 the design read every cell as loaded and no bit of the frames was other.
- **The design otherwise**: 2,731 accesses, 14 sets of readings of the RAM; the counter never stood, its largest
  step 3,352,906 (the bound is 2^24); no edge of INIT.
- **Bit 5 of the status** after 14 records, the 14 said beforehand by S4.3's rule: the readings at `0x0000181e`
  and `0x00001821` in each of the five states (ten), and four readings that take in `0x00401221` while the bit
  stood turned over by write 2 — reading C of write 2, the reading of the frames after it, readings A and B of
  write 3. **After no record of writes 0 and 1.** Cleared each time; no other bit (`status_seen.json`).

## What it shows, and what it does not

That a stream of two frames leaves its second frame unwritten, where the first frame of a stream at the same
address, with the same bit, is written — in one column of the RAM's frames, at one place, twice.

So of the 1,547 streams sent before round 2, each of which carried its second frame as read: what they show of
the frame at their address stands as it stood, and they show nothing of the frame after it — which was not
written, if it was as here.

Not shown (the verdict's own words): a second frame in another column, or at a column's edge; a stream of more
than two frames; the frames of the shift registers; why. Section 2 of the plan has it as general knowledge of
the family that the last frame sent stays in a buffer and is not written; this run did not use that and does
not show the cause, only that the bit was not there to read and the design did not read it.

Four write streams were sent. Nothing was graded.

## The files

- `run`: the run as it came — `result.bin`, the console's log, the lists and the write block sent, `run.json`,
  `verdict.json`; `run.out` what the run script printed, `run.times` its start, end and return code.
- `expected_s4_4es.json`: the set as the run was given it; `prober.bin`: the image.
- `status_seen.json`: `host/status_seen.py` over the verdict.
- `precheck_console.log`: the check before the run.
- `tests/test_board_evidence.py`, `test_the_run_that_asked_whether_the_second_frame_of_a_stream_is_written`,
  judges the run again from its raw words.
