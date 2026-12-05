# S4.1, the first write: a frame sent back as read, the RAM as loaded — EBAZ4203 `17A6`, 2026-12-05: PASS

Question (docs/s4_plan.md, section 14): the frame at `0x00401220` — the first of the four that hold the cells of the
design's LUT RAM — is read twice, sent to the device as it was read with the frame after it, and read again. Does
the device take the stream, and is anything not as it was?

**The device took it, and nothing is other than it was.** This is the first frame this project has sent to a
device.

- The two readings before (A, B) are the same, both frames. The stream that stood in the buffer is the plan's, word
  for word — made again by the judge from reading B — and the host's write policy passes it. The prober's guard
  word is 0.
- The transfer ended after 37 polls with status `50033004`: no error bit, `PCFG_DONE` set. The status after it is
  the same word.
- The reading after (C) is what was sent, both frames. STAT after the write is `0x46107ffc`, the word before the
  first state: `ID_ERROR` and `CRC_ERROR` clear.
- No edge of INIT in any status word of the run — the judge looks for it in the raw words — and none before it.
- The 72 frames of the two columns (the RAM's, `0x00401200` to `0x00401223`, and the shift registers',
  `0x00001800` to `0x00001823`), read in each of the three states: no bit of 232,704 differs between a state and
  the first.
- IDCODE, CTL0, COR0 and COR1 read the same before the first state and after the last, and what S3.0 and S4.0 read:
  `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT the same three times.
- The design from its own side, before and after the write and in every state: all 64 addresses of the RAM read 0,
  the shift registers what the design loads, its count of writes 0, its identification `0x53324131`. Its counter
  went on at each of 14 readings, `0x8f425c57` to `0x8fee3c35`; the largest step 3,475,423, a fifth of the judge's
  bound.
- Bit 5 of `INT_STS` showed after two reads in each state, those at `0x0000181e` and `0x00001821`, and was cleared
  each time — the two reads after which S2.2 saw it (2026-11-22, run 3). No new place.

**What this run cannot show** (section 14, and the verdict says so): that the frame was written. A frame sent back
as read and taken leaves the readings a frame sent and ignored leaves.

Nothing was graded: there is nothing here to grade.

## The run

On the owner's word of 2026-12-05 ("S4.1 may go on the board"), given after S4.0's result was reported and pushed.
The host side at commit `fd0912a`; the image `prober.bin`, 23,392 bytes, sha256 `413c28e3…6189` (kept here), the
image of S4.0; the set `s4_1a` (kept here as `expected_s4_1a.json`), its word for COR1 `00000000` taken at run time
from `evidence/s4_0_17A6/run/verdict.json`; the design `s2a.bit` from the card. Nothing heavy ran on this machine
during the run.

- Before it: the rehearsal of storing for both runs of S4.1, in a scratch copy — each set's own lists on the twin
  through the run script on the pretend board, the twin's STAT, COR0 and COR1 set to the board's (both PASS, one
  write each at `0x00401220`), stored where the runs are, the audit's counts raised by two, the whole suite: 1,740
  run, one failure — the list of runs with an unusual status bit named both. (That was the listing's own fault,
  below, and was not seen for what it was until the board's run.)
- Pre-check 22:01 UTC (`precheck_console.log`): the prompt, the U-Boot of this board's card, status `50033004` as
  S4.0 had left it, `s2a.bit` with `filesize=1fcc13`; a `reset`; `Model: Ebang EBAZ4203`, status `a802000a`.
- 22:01:37–22:03:50 UTC: the one run (`run/`, `run.out`, `run.times`); the run script returned 0. Status after the
  load `50021004`. The write block (136 bytes) went to `0x101e0000` and was checked there before the prober.
- The prober: `SM10 start`, `SM10 end status=00000001 records=00000059 anomalies=00000000 words=0000b1dc`; it
  returned `0x0` to U-Boot.
- The result is the board's: the checksum on the board before the save is the checksum on the host after the pull
  (`e8f79fa1`); the card copy (`sb1489c2.bin`) verified; 2 of the 23 pieces pulled a second time; no reply not
  whole; no reply showed an exception or a restart. Status afterwards `50033004`.
- The whole suite with the run stored: 1,740 OK (2 skipped). Committed as stored (`e19b0f6`) before the result was
  read.

## The listing of status bits misread this run

`host/status_seen.py`, run before the result was read to know whether the run belongs on the test's list of runs
with bit 5, named bits 0 and 1 as well — the two bits that record an edge of INIT. The second run was held back
for it. The cause was the listing: the judge of stage 10 writes the status of a write's transfer as one word, where
every other record has a list, and the listing read the word letter by letter — `5`, `3`, `3` have bit 0, `3`, `3`
bit 1. Corrected (`48675e0`), with tests and a mutant; `status_seen.json` here is the corrected listing: 443 status
words, bit 5 in 24 of them, no other bit.
