# Candidate (d) for bit 5, held against the stored contents — two scripts, 2026-12-07

Question (docs/s4_plan.md, section 44): is whether a frame content raises bit 5 decided by one check that is the
same for every frame and that adds up — so that a pattern which changes nothing in one frame changes nothing in
any, and two such patterns laid together change nothing?

**What this is.** Two scripts over the contents section 43's table has, on the host: no board, nothing sent.
Neither has tests or mutants, and nobody but their writer has read them. `candidate_d.py` counts what section 44
said beforehand; its table was committed as made (`eccb512`) before it was read. `after_the_table.py` asks three
things that were thought of only on reading that table; it was committed as made too (`f683927`), and what comes
from it is marked below. The one built-in check — every content used was found in the raw words by its hash,
5,370 of them — found nothing amiss.

**D** is everything the differences between two quiet contents of one frame give when they are combined, bit by
bit, over all frames.

## What was said beforehand, and what came

1. **D from all frames**: 3,880 differences, **3,103 of them independent**, of the 3,232 places a frame has. It
   touches every word.
2. **No difference of a raising content from a quiet content of its frame is in D**: 0 of 3,978.
3. **None is in what its own frame's quiet contents give**: 0 of 3,978, in 68 frames.
4. **The halves** (D made from the frames at even places of the order of addresses, asked of those at odd places,
   and the other way round):

   | made from | independent | quiet differences of the other half, given | raising ones, given |
   |---|---|---|---|
   | even places | 1,631 | 361 of 1,949 | 0 of 2,109 |
   | odd places | 1,648 | 352 of 1,931 | 0 of 1,869 |

5. **For the board**: within the cells of the LUT RAM, the quiet differences seen as they stand have 32 bits (42
   of them in each frame) or 64 (one).

Of section 44's outcomes this is the first — nothing raising is in D, and the halves give part of each other —
**with less behind it than that sentence sounds**; see the next heading.

## After the table was read (not said beforehand)

- **How the halves gave each other's differences.** Of the 361 and 352 given, 346 and 336 are differences the
  making half has as they stand: the same pattern, quiet in another frame. Only 15 and 16 were given by combining.
  So "the same in every frame" was asked some 680 times and held, and "adds up" was asked 31 times and held. The
  3,978 raising differences that are not in D say little by themselves: D is small against all patterns, and a
  pattern taken at random would not be in it either.
  - *Corrected, 2026-12-07 (a reader of the scripts found it):* that count took "as they stand" to be only a
    frame's differences from its **first** quiet content. Counted with the difference of **any two** quiet
    contents of one frame (`halves_by_pairs.py`, `halves_by_pairs.json`): 351 and 341 stand as they are, and **10
    and 11 were given only by combining. "Adds up" was asked 21 times, not 31.** The reading does not change; there
    is less behind it still.
- **The places D does not touch**: 13, all in word 50 — bits 13, 15 to 19, 24 and 26 to 31. All but four of the
  7,744 quiet contents hold zero in all 13; every frame's quiet contents hold one value there; no raising content
  differs from its frame's quiet contents there. Nothing stored ever varied them, so nothing is known of them.
- **What is left of single places.** Against D, every place of a frame has a remainder, and a set of places is in
  D when their remainders cancel. No single place is in D; no two places cancel; **129 remainders are
  independent**.
  - If (d) holds, the check's word has no more than 129 bits. By counting it has no fewer than 13: every quiet
    content has an even number of ones, which is one bit that every place has; and no two places cancel, so the
    rest must tell 3,232 places apart, which takes 12.
  - So D is, as far as the stored runs go, well short of everything that is quiet. **"In D" is a prediction;
    "not in D" is none.**
- **The cells of the LUT RAM** are the same 64 places in each of its four frames (words 61 and 62). Among their
  remainders 45 are independent. No two cancel, no three, and **two sets of four do**:

  | places (word, bit) | cells in `0x00401220` | `…221` | `…222` | `…223` |
  |---|---|---|---|---|
  | (61, 0) (61, 2) (62, 21) (62, 23) | 126, 122, 44, 40 | 127, 123, 45, 41 | 118, 114, 36, 32 | 119, 115, 37, 33 |
  | (61, 16) (61, 17) (62, 14) (62, 15) | 190, 188, 202, 200 | 191, 189, 203, 201 | 182, 180, 194, 192 | 183, 181, 195, 193 |

  No stored run ever held a frame with just four of these cells other than a quiet content. (d), with D as it
  is, says such a frame is quiet. That is something a run can be asked.

## What this does not show

- That (d) is true. Nothing stored contradicts it; the stored runs asked it of few things.
- The check itself — what word each place has. 129 remainders are told apart; how many there are is not known.
- The cause. UG585 has for the bit "triggers when PL detects POST_CRC or ECC error"; that a frame carries check
  bits which the device holds its content to when it is read back is a guess from general knowledge, in no
  script, and nothing here establishes it.
- That the scripts are right.

## Files

| | |
|---|---|
| `candidate_d.py`, `table.json`, `summary.txt`, `run.out`, `run.times` | what section 44 said beforehand: the script, its table, when it ran |
| `after_the_table.py`, `after_the_table.json`, `after_the_table.out`, `after_the_table.times` | the three things asked after: the script, what it wrote, when it ran |
| `halves_by_pairs.py`, `halves_by_pairs.json` | the correction to one count of the above (question B) |
