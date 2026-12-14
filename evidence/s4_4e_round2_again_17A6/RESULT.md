# S4.4e, round 2: run 1 of S4.4c made again with the new image — EBAZ4203 `17A6`, 2026-12-14: the same

Question (docs/s4_plan.md, sections 63 and 69): round 2 changes the prober's image — a write block may be of a
second form. Given a set of the first form, does the new image do on the board what the image before it did? Asked
of one stored run, run 1 of S4.4c (`evidence/s4_4c_17A6/run00`, 2026-12-11): one place of the shift registers'
outputs turned over by a write and turned back by a second. Said beforehand (section 69): it must come to "the
same"; anything else is a halt, and nothing of round 2 is run with an image that did not do what the old one did.

**It came to "the same".**

## The run

- **The owner's word**, 2026-12-14: the device is on line; look it over, it may go on the board. Read as the word
  for this step — the first of the board's steps in the order of section 69 — and for this step alone.
- **Before it** (`precheck_console.log`, 18:41:09Z to 18:41:13Z): read-only commands and one reset. U-Boot
  2026.04-rc5 of 2026-08-01; the card's `s2a.bit` of `0x1fcc13` bytes; after the reset one SPL banner, the model
  line of the EBAZ4203, and `INT_STS` `a802000a`.
- **The run** (`again.out`, `again.times`, `run00/`): `host/s4_4c_again.py --dir … --go`, 18:41:19Z to
  18:43:34Z, exit 0. The tool made its own reset first (`resets_console.log`), then the run script with the set
  `s4_4c1`: the image `prober.bin` of 23,940 bytes, sha256 `0276edae…86d3` (the stored run's was 23,392 bytes,
  `413c28e3…6189`), under `s2a`.
- **What came back**: PASS, no stop, no problem; 94 records; 47,606 words, pulled in 24 pieces with the board's
  crc32 (`40d22c35`), none asked for twice; the card's copy written and verified; the console `SM10 start` and its
  end line, no restart; `INT_STS` afterwards `50033004`.

## Against the stored run

Both runs taken from their files and judged again from their raw words, each against the set it was made with
(`again.json`). The set of this run is the stored run's but for the three words of the image, and the image is
another.

- **Held, and the same — all nineteen**: what the design read at its 32 outputs at every set of readings; the bits
  of the frames other than the base in every state; bit 5 and the records it showed after; the table of the
  place; the two writes; the five registers and what they were held to; the run's own words; the write block; the
  list; the parameters; the edges of INIT, in the run and before it; the console's two lines; the problems (none);
  the verdict; of each of the 94 records its address, kind, operation, code, state, value and the checksum of its
  frames, and of the two records of a write which entry of the list it was, the guard's word, that the stream was
  sent and the checksum of the stream; every word of the header and of the design's side that is not of the
  moment.
- **Of the moment, set down and not held**: the stack pointer in the header, `1eacaaa8` then and `1eacaaa0` now
  (the three other words of the processor the same in both); the design's counter (its largest step 3,468,406
  then, 3,328,897 now; the bound is 2^24); the number of polls of a transfer, another in 82 of the 94 records; the
  two status words of a record, the same in every record.
- **Bit 5** after 5 records, the 5 said beforehand, and the listing of the status (`status_seen.json`) is the
  stored run's word for word: bit 5 and no other bit.

## What it shows, and what it does not

The image of round 2, given a set of the first form, did on the board what the image before it did: the same
reads, the same two writes, every frame read the same, the design reading the same, bit 5 after the same records.

It shows nothing of a block of the second form, nothing of a set other than this one, and not that a stop of the
old image is still a stop — that is held on the twin (`tests/test_prober_s4.py`).

Two write streams were sent, to the frame `0x00001821`, as in the stored run. Nothing was graded.

## The files

`expected_s4_4c1.json` is the set the run was made with. It was copied from the build after the run, where the
chains of earlier steps copy theirs before; the tool takes the set from the build. That it is the set of the run
is held by the test below: the run's record is held to it, and the assessment made with it is `again.json` as
the tool wrote it at the run. `tests/test_board_evidence.py`,
`test_run_1_of_s4_4c_made_again_with_the_image_of_round_2`, assesses the directory again from its files.
