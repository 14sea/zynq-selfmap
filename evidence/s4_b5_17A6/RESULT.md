# The run of the fours — where bit 5 of the status shows (2026-12-08, board 17A6)

`docs/s4_plan.md`, sections 46 (said beforehand), 47 (as built, and the review) and 48 (this result).

**PASS, and every one of the 80 reads as predicted: bit 5 after 26 of them, and after no other.**

## What was run

One run of stage 9, which only reads: the prober image `413c28e3…6189` (the image of S4, not changed), the design
`s2a` loaded from the card. **Nothing was written through the configuration port.** The design's own registers set
the LUT RAM to forty states in turn; in each, two reads through PCAP — `0x0040121e` and `0x00401221`, three frames
each, which between them hold the RAM's four frames `0x00401220` to `0x00401223` — and the status after each.

- Precheck 00:15:54 UTC (`precheck_console.log`): the prompt, the U-Boot of this board's card, `s2a.bit` `1fcc13`,
  `INT_STS` `50033004`, one `reset`, `a802000a` after it.
- The run 00:16:04 to 00:18:44 UTC (`run.out`, `run.times`): `stop: None`, `problems: []`, `verdict: PASS`. 67,510
  words of result, pulled in 33 pieces, none again; the board's crc32 and the host's `88e37a29`; the card's copy
  verified. No reply had to be asked for again. No fault word in the console log.
- Stored and committed (`9da0de6`) before the account of bit 5 was looked at.

## What the judge held, apart from bit 5

- 84 records, each whole; the run's states and both its lists are the plan's.
- The design held each of the 40 states: the RAM read back the same before and after each pair of reads; it counted
  285 writes to the RAM, the number the list makes, and none to the shift registers, which read what the design
  loads; its counter moved.
- **Each of the 240 frames read is what S2.3's map gives for the state**: the first state's frame with exactly the
  bits of the cells set — 0 bits otherwise.
- CTL0 `0x00000501` before and after, as in S2.2's runs.
- No status bit but bit 5 anywhere in the run; bit 5 cleared every time it was cleared.

## Bit 5 against the prediction

The prediction was made by `host/s4_b5_states.py` from the two sets of four places that the second pass over the
stored runs gave (`evidence/bit5_candidate_d_2026-12-07/after_the_table.json`), before the run.

| said beforehand | on what | reads | as said |
|---|---|---|---|
| quiet | the stored runs have this content quiet (the RAM as loaded, all ones, a frame not touched) | 42 | 42 |
| quiet | **candidate (d) alone** — no stored run has the content | 12 | **12** |
| raised | fewer than four places from a pattern said quiet | 26 | **26** |

The twelve that only (d) said:

- **a set of four, in each of the four frames, each of the two sets** — eight reads, all quiet. The same two sets of
  places in every frame.
- **both sets of a frame at once** (eight cells) — quiet.
- **the first set in two frames at once** — both reads quiet.
- **all ones with a set cleared** (sixty cells set) — quiet: a set taken from another quiet content, not only from
  the RAM as loaded.

The twenty-six raised:

- one, two and three cells of a set, for each set and frame — 24 reads, all raised. **Two cells of a set raise
  it**: an even number of ones is not enough, as the stored runs had it. (The eight with one cell are contents
  S2.3's singles had read, and they raised it there too.)
- **a set with its last cell exchanged for the next cell** — two reads, both raised: four cells that are not a
  set are not quiet.

Of the outcomes section 46 listed, this is the first: every state as predicted. Outcomes 2, 3 and 4 did not come.

## What it says, and what it does not

- For the four frames of the LUT RAM, a rule said beforehand holds on the board at every place it was asked: bit 5
  after a read depends on the content read; the contents that leave it quiet differ by patterns that are the same
  in each of the four frames and that add up; a content one, two or three places from a quiet one raises it.
- With the stored runs (sections 43 and 45): 44,486 reads in which the flag follows the content with no exception,
  and now 80 more, 30 of them with a frame content no stored run had read (28 such contents: the 12 reads said
  quiet by (d), and 18 of the 26 raised).
- **It was asked of two sets of four, in one column.** The stored runs gave no other small pattern inside the 64
  places of a frame's cells; that there is none is not shown. Other frames were not asked on the board.
- **The frames of the shift registers** raise the bit as loaded (section 43); nothing here says why, and S4.4 needs
  a rule for them before it writes there.
- **What the device computes is not established.** UG585 names the bit `PCFG_SEU_ERR`, "triggers when PL detects
  POST_CRC or ECC error". A check word over each frame, with these patterns the ones it cannot see, would behave
  this way; that is a guess from general knowledge of the family, and no program here uses it.
- Nothing was graded: the step finds no place.

## Files

| | |
|---|---|
| `precheck_console.log` | the precheck, every byte sent and received |
| `prober.bin`, `expected_s4_b5.json` | the image and the set the run was made with |
| `run.out`, `run.times` | what the run script printed; when it started and ended |
| `run/` | `result.bin` (sha256 `bf64ee92…7923`), `verdict.json`, `run.json`, the lists sent, the console log |
| `status_seen.json` | the status words of the run, listed |
