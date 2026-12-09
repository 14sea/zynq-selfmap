# The frames of the shift registers and bit 5, in the stored contents — one script, 2026-12-09

`docs/s4_plan.md`, section 49, gave these counts from a scratch pass over the table of section 43; section 50,
point 15, puts that pass on file. This is it.

**What this is.** One script over the contents the table of section 43 has
(`evidence/bit5_stored_runs_2026-12-07/table.json`), on the host: no board, nothing sent. It has no tests and no
mutants, and nobody but its writer has read it. Its one built-in check — every content used was found in the raw
words by its hash — found nothing amiss. `srl_frames.json` is its record, `summary.txt` the same in lines,
`run.out` and `run.times` what it printed and when.

**D** is as `evidence/bit5_candidate_d_2026-12-07/candidate_d.py` has it: everything the differences between two
quiet contents of one frame give when combined, over all frames; 3,103 independent patterns.

## What it gives

The four frames are those in which S2.4's map has places: `0x00001820` to `0x00001823`. The table has 634
contents of them (159, 157, 158 and 160); 314 occur only in runs of S2.4 and 308 only in runs of S2.5.

1. **As loaded under `s2a`, every read raised the bit.** `0x00001820`: one content, 30 ones, 142 reads, the bit
   after each. `0x00001821`, `0x00001822`, `0x00001823`: 30, 28 and 42 ones; 143, 69 and 140 reads, the bit after
   each. (`0x00001822` has a second content under `s2a` that was never read without the bit: 26 ones, 75 reads,
   all of them in runs of S2.4.)
2. **With the registers all zero or all one, all four are quiet**: each frame has a content with no ones and
   contents with 64 (one read under `s2a`, one under `s2b`); each was read with the bit not raised.
3. **None of the loaded contents differs from a quiet content of its frame by a pattern of D**, and none is
   within three places of one that does.
4. **The 64 places of words 40 and 41**: 38 independent remainders against D; no two cancel and no three;
   thirteen sets of four do. They are listed in `summary.txt`.

## What it does not show

Why the loaded contents raise the bit. And nothing of a write: these frames have been read only. The rule section
49 proposes for bit 5 in a run that writes them rests on point 2 and on what such a run's own first state reads,
not on points 3 and 4.
