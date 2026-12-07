# Bit 5 of the status in the stored runs — a reading of 114 runs by a script, 2026-12-07

Question (docs/s4_plan.md, section 41): bit 5 of `devcfg.INT_STS` (`PCFG_SEU_ERR` in UG585's register reference)
has shown after some reads since S1b.4, and two readings of it stood in the documents — that it follows a change
made by a write through PCAP, and that it follows what the frame read holds. What do the runs already stored say?

**What this is.** One pass over stored runs by a script (`bit5_table.py`, here), on the host: no board, nothing
sent. The script has no tests and no mutants, and nobody but its writer has read it. Its two built-in checks found
nothing amiss: in the 114 runs judged again from their raw words, bit 5 after each of 46,952 records and the hashes
of the frames read are what the stored verdicts have; and every frame content was found in the raw words by the
hash the judge gave it. The table was committed as made (`989c503`) before it was read. What was to be tabulated,
three candidates and six outcomes were written beforehand (section 41); what was thought of after the table was
read is under its own heading below and marked.

## What the table shows

The runs: every stored run whose records have the status read after them — S2.2 to S4.3, 114 runs under four
designs (`s2a` 47, `s2b` 25, `s3a` 21, `s3b` 21). 44,486 reads of frames, **bit 5 after 6,436 of them**; after no
record that read no frame; never still there after it was cleared. Every address of block type 0 was read, 3,864
frames, with 5,605 different contents.

1. **The flag is a function of what was read — candidate (b) holds, with no exception.** 7,297 different reads,
   taking a read as its frames and their contents. 3,318 of them were made more than once — 40,507 reads — and
   1,138 under more than one design. **Not one has both answers.**
2. **Candidate (a), by who wrote, fails**: 4,876 reads raised the bit with nothing in their frames standing changed
   by a write through PCAP — 4,746 of them in runs of S2 and S3, which made no write at all, S2.3's 256 singles
   among them. It fails that way only: wherever a bit stood changed by a write, the bit showed.
3. **Candidate (c), by the count, holds one way and fails the other.**
   - *Every content that did not raise the bit has an even number of ones*: 7,744 of 7,744, a content counted
     once for each frame it was read in. No frame has quiet contents of both kinds. So a content with an odd
     number of ones was never read without the bit showing, and one bit other than a quiet content always raised
     it — 3,073 contents.
   - *An even count is not enough to be quiet*: 663 contents with an even number of ones raised the bit, in 25
     frames; 1,226 reads the candidate gets wrong, all of them this way.
4. **Which frame of a read.** Of the 6,436 reads that raised the bit, 6,192 have exactly one frame whose content
   is not known quiet from another read; that gives 3,978 raising contents in 68 frames. The other 244 have two or
   three such frames: 209 are the read at `0x00001821`, which takes in three frames of the shift registers that
   change together; 24 are reads at `0x00001b9b` and `0x00401b9b` in S3.2 and S3.4; 11 are in S2.5's first part.
5. **A raising content against the nearest quiet content of its frame**: one bit other, 3,073; then counts
   from 2 to 27 (not every one), 50 bits (512 contents), some 370 to 430 bits (the frames `0x0000121f` and `0x0040121f`,
   32 contents each), and two above 1,500 (`0x00001220` and `0x00401220`, every bit a place of S2.5's map).
   - The fewest bits at an even count: **two** — one content of `0x00000d1f`, in word 50, bits 3 and 12, places
     no map of this project names. Thirteen at four bits, seven of them four places of S3.3's flip-flop map.
   - The 512 at 50 bits are S2.5's singles: one cell set at every site of a column, 64 contents in each of eight
     frames.
6. **Two quiet contents of one frame never differ in fewer than four bits**, and always in an even number: 12,115
   pairs looked at, the fewest 4 (74 pairs), the most frequent 32 (4,116) and 64 (842). So four bits other can be
   quiet and can raise the bit; which, the count does not say.
   *(Noted 2026-12-07 by a reader of the script: it pairs each quiet content of a frame with at most the 39 after
   it. No frame here has more than 29, so the 12,115 are every pair; with more stored runs the script as it is would
   leave pairs out and not say so.)*
7. **"As loaded" is not the same as "quiet".** The frame `0x00001820` as `s2a` is loaded — 30 ones — raised the
   bit at every one of the 142 reads of it, in S2.2, S2.4, S4.1, S4.2 and S4.3. Its nearest quiet content is 26
   bits away. The frames of the LUT RAM as `s2a` is loaded are quiet.
8. **The LUT RAM under `s2a`, frame by frame**: as loaded, quiet; one cell other, raised (the 64 cells of a frame
   from 0, and from all ones — 128 contents a frame); all 64 cells of the frame set, quiet.
9. **The earlier reads of block type 1** (status of the transfers only): bit 5 in 15 of 23 runs — runs 4 to 10 and
   14 to 20 of S1b.4 and the one run made to look at it — and there in most records of a run, 90 to 290 of them.
   Nothing finer can be had from them.

## Against what was said beforehand

- Outcome 1 came: (b) holds and (a) fails on S2.3's singles. The sentence of section 30 — "the bit follows a
  change made by a write through PCAP … and not the design's own writes to the RAM" — is withdrawn there by a
  note. What S4.2 saw is as the table has it: the 64 bits the design had written left the frame quiet, and one bit
  more raised the bit; so would one bit more have, written by the design.
- Outcome 2 did not come: the same content never gave two answers.
- Outcome 3 did not come, and outcome 4 did in part: (c) fails at even counts — 2, 4, 6 and on, 50 among them —
  and never at an odd one.
- Outcome 5 did not come as said: quiet contents of the shift registers' frames are stored (from S2.4 and S2.5),
  so (c) could be asked of them; the loaded content, at an even count, raises the bit.
- Outcome 6 did not come: there is something simple, and it is one-sided.

## Thought of after the table was read (marked as section 42, point 4, asks)

- **The quiet contents of a frame look like the words of a code**: every one has an even number of ones, no two
  are fewer than four bits apart, and one bit other than any of them always raises the bit. That is what the table
  has; that there is a code is a reading of it.
- A candidate (d) that this suggests, not held against anything yet: whether a content is quiet is decided by one
  check that is the same for every frame — each place of a frame has a short word of its own, and a content is
  quiet when the words of its set bits cancel. The stored contents could be asked: whether the differences between
  quiet contents, combined, ever give the difference of a raising content from a quiet one. No board is needed for
  that.
- Word 50 appears where no map of this project names anything: the one pair two bits apart differs there.
- The guess of section 41 — check bits in each frame, and the flag the device's check of a frame it reads — is
  not contradicted by anything here. It is still a guess from general knowledge: nothing in the script uses it,
  and nothing here establishes it.

## What this does not show

- What raises the bit — the cause. Only which contents it showed after.
- Anything of a content that was never read, so no rule yet by which a run that writes several bits of a frame
  could be told beforehand where the bit will show. For one bit written into a quiet frame the stored runs do say:
  it shows.
- Whether a frame's quiet contents depend on the design loaded beyond what is in the frame: no read gave two
  answers across designs, and that is all that was asked.
- Block types 1 and 2, but for the coarse count above.
- That the script is right. It was read by its writer only; its checks are the two named above.

## Files

| | |
|---|---|
| `bit5_table.py` | the script, whole |
| `table.json` | every read (run, record, address, frames, contents, state, bit 5 after), the runs, and the tallies |
| `summary.txt` | the tallies in a few lines, as the script wrote them |
| `run.out`, `run.times` | what the script printed (its checks), and when it ran |
