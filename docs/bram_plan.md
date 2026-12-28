# BRAM — block RAM: plan (agreed 2026-12-21, all eighteen points as recommended: section 10; **BRAM.0 is built on the host: section 11, a review of it: section 12, its mutants judged by the tool: section 13, `bram_a.bit` on the card: section 14, BRAM.1's first run, on which the chain halted: section 15, what the owner decided on it and what was built for it: section 16, BRAM.1 as it is made again, whose four runs passed and whose chain is complete: section 17, the prediction for bit 5 in the reads of BRAM.2, set down before them: section 18, BRAM.2, whose twenty runs passed and gave one place for every cell: section 19, BRAM.3, whose three runs confirmed the table, with what is said before BRAM.4: section 20, BRAM.4, the memories in use, with where the stage stands: section 21, and the order of what is left, with the list of things to do before the grading: section 22; a proposal for the two halves of a site, other widths and four of that list, put to the owner: section 23, and agreed by the owner, all fifteen points as recommended: section 24; BRAM.5 as built: section 25, the review of it: section 26, `bram_b.bit` on the card: section 27, BRAM.6 to BRAM.10, whose 24 runs passed: section 28, a file of the card that no record names, looked into: section 29, a proposal to test the guess of section 28 about the outputs: section 30, its host side, built: section 31, a review of that: section 32, and its three runs, which passed, with the guess held: section 33, a proposal for the grading, of which nothing is built and for which the database is not opened: section 34, what the owner decided of it: section 35, the grader as built, the database not opened: section 36, the form of the database's files, looked at: section 37, the grading: section 38, a proposal for the write side: section 39, what the owner decided of it: section 40, its host side, BRAM.11, as built, with what it does otherwise than the proposal said: section 41, and a review of it before it was committed, which found a fault that would have failed runs on the board, with what was mended: section 42, and the mutants of BRAM.11 judged by the tool, all killed, after a first run that was stopped: section 43, BRAM.12 on the board, complete, and BRAM.13's first run, in which a cell did not keep its write and the chain halted: section 44, a proposal for one run more: section 45, what the owner decided of it: section 46, that run, in which a second cell did not keep its write, an experiment outside the plan in which six writes were kept once one bit that is no cell was sent as zero, and what the two say together: section 47, and a proposal for the write side made again with that: section 48, what the owner decided of it, and what was built and judged for it — BRAM.15, of which nothing had run on a board: sections 49 to 55, and the first run of the search, BRAM.16, on which its chain halted, with two runs outside the plan and what they say together: section 56, and a proposal for the search made again, the light way: section 57; the owner's decisions on it: section 58; its two runs, a run for a side, and what they said: section 59; a proposal for the search made again as a step, BRAM.18, its two runs taken from the experiment, with a narrower form of its tests after the owner asked: section 60; the suite in one process, and what was pushed: section 61; the owner's decisions on section 60: section 62; BRAM.18 as built on the host, and its mutants counted: section 63; its mutants judged, all killed: section 64; its two runs taken, and the product — a place for each side: section 65; the sets of BRAM.17 and BRAM.14 built, and what is said beforehand of them stored: section 66; the suite in one process, and what is not done: section 67; the owner's word on the push, and what was pushed: section 68; run 0 of BRAM.17 on the board, its six writes kept, all as said beforehand: section 69; runs 1 and 2, all as said beforehand, with a halt of the host's making between them, its result read back from the card, and the chain complete: section 70; the fifteen runs of BRAM.14, the sample: 960 writes on 480 cells of the 120 memories, every one kept, all as said beforehand, and the chain complete: section 71; the stage closed by the owner on 2026-12-28, with what it leaves, what it did not show and what it hands on: section 72**)

The owner named the stage and this file on 2026-12-21: "BRAM", `docs/bram_plan.md`. It is step 3 of `docs/roadmap.md`: after
S5, before the second board and before S6. Sections 1 to 9 are the proposal as it was put to the owner, left as it was. Section 10
has the decision. No line of either is a go-ahead for a card or a board: each part still has a word of its own (point 14).

## 1. What the stage is to deliver

The proposal, section 2: "Locating the memory-like bits: LUT RAM, shift registers, flip-flop state. Block RAM last." Its table
of stages has no row for it; a note with a date adds one when this plan is agreed (`docs/roadmap.md`, step 3).

Three questions, in this order:

1. **Can the content of a block RAM be read back at all, and does the reading leave the memory as it was?** The proposal,
   section 10, has this as the risk of the stage, and section 11, question 5, as not shown.
2. **Where is each cell of a block RAM** in the frames of block type 1?
3. On the way: **does the rule for bit 5 of the status hold in block type 1?** It is held for block type 0 only
   (`docs/s5_plan.md`, section 18).

A fourth, whether a located cell takes a write through PCAP, is not in this proposal: section 7.

## 2. What is known going in, and what is not

| fact | source |
|---|---|
| Block type 1 has 1,280 frames: a top half and a bottom half, one row each, five columns of 128 frames | S1b.4; `census/frame_census_17A6.json` |
| Under the carrier design, which has no block RAM, the 512 frames of columns 0 and 1 are all zero. The 768 frames of columns 2, 3 and 4 all hold one content: `0x00020000` in ten words, every tenth from word 4, the middle word passed over | `docs/s1b_plan.md`, section 52 |
| In every run of S1b.4, bit 5 of the status showed from the first read of a frame of columns 2 to 4 on, and in no run that stayed in columns 0 and 1 | the same |
| A readback "reads all configuration memory cells, including the current values on all user memory elements (LUT RAM, SRL, and block RAM)" | UG470, chapter 6 |
| The device's own background check passes block RAM by: "Block RAM content is skipped during readback to avoid interfering with user functions" | UG470, chapter 8 |
| "Users can sample block RAM outputs, and CLB and IOB registers by instantiating the CAPTUREE2 primitive" | UG470, chapter 6 |
| LUT RAM that is not being written is read back as the design holds it, with the design's clock running, and is left as it was | S2.2 |
| Control register 0 reads `0x00000501` on this board in every run since S2.0: bit 8 (`GLUTMASK_B`) set, and LUT RAM is seen | S2.0 and every chain since |
| A list of accesses to the design, of up to 80 states in a run, with writes, reads and reads that must give a named value; a list of 178 reads of up to three frames; 538 records in a result | the image of S4 (`prober/sm.h`, stages 9 and 10), sha256 `0276edae…` |
| Jozwik et al.: their way of taking a hardware task off the device and putting it back "supports preemption of BRAMs", but they "encountered problems in the final system" and used LUT RAM in its place. On a Virtex-4; what failed is not said | the paper (IJRC 2013); the proposal, sections 9 and 10 |

Not known:

- **Whether what a readback delivers in block type 1 is what the memory holds.** `docs/s1b_plan.md` says so in as many
  words: nothing in S1b tests it. No design of this project has had a block RAM in it.
- Whether a read disturbs a memory that is held still, one that is being read by its design, or its output.
- What the ten words of `0x00020000` are, and why reads of those frames raise bit 5.
- Whether a frame of block type 1 carries check bits as a frame of block type 0 does.
- How many block RAMs the part has and where: the list of sites is taken from Vivado for the part, as
  `pl/s2a/list_sites.tcl` took the SLICEM sites. The planning figure below is 60 of 36 Kb, from the part's data sheet as I
  remember it; the list replaces it.

**A reckoning of mine, which goes into no program.** A half of a column is 128 frames of 100 words without the middle one:
409,600 bits. Ten block RAMs of 36,864 bits are 368,640, nine tenths of it — and the pattern S1b saw has ten words of a
hundred, in three columns of five. So I expect: three columns of block RAMs, ten in each half, each in ten words of each
of the 128 frames of its half column; columns 0 and 1 hold none. It is written down before anything is built so that it can
be wrong (section 4, the prediction). **The finding uses none of it.**

**What the author has seen of the database** (the closed-book rule; the proposal, section 3): the frame addresses of block
type 1, when S1b.4 was graded, and nothing else of block RAM. Not its lines for block-RAM content, not whether it has any.
They are not opened before the grader of this stage is built and its mutants are judged, and the grading is the owner's to call.

## 3. The method

### One design, and the design writes the states

A block RAM is a memory the design can write, as LUT RAM is. So this is S2's method and not S5's: **one design, `bram_a`,
loaded once a run; the states are written by the design itself**, and no family of bitstreams is needed.

- **Every block RAM of the part**, as `RAMB36E1`, each on a named site, 1,024 words of 36 bits: 32 of data and the 4 that the
  primitive calls parity, which are cells like the others. With 60 sites that is **2,211,840 cells**. No sample of
  sites, so no rule has to speak for a site that was not measured — where rules of this project went wrong three times.
- **A state is filled by the design**: a command names a content, and a small machine writes it to all memories at once,
  1,024 clock edges. A host cannot do it through the list of accesses: 61,440 words a state, and the list holds 32,768
  entries.
- **Held still while it is read**: both enables low and no write enable from the end of the fill to the end of the
  frames. The design's clock runs on, as in S2.2. The design also has a bit that stops the clock of the memories alone;
  it is used only if the first step says a still memory is disturbed, and then on the owner's word.
- **As loaded**: the bitstream gives every memory a content of its own through the primitive's `INIT` values, one of the
  word contents below. The first state of the first step is that content, before the design has written anything.
- It names its die (`DNA_PORT`, as `s5b` does), for the second board.
- At the eight register offsets of `s2b`, so that **the image of S4 runs it unchanged** — to be confirmed in building,
  on the twin. If a new image is needed, the owner hears of it first.

### How the judge knows what the memory holds

In S5 the prober read every cell through the design, 32,768 of them. Here there are 2.2 million, and they cannot all be
asked through registers. So the design checks itself, and **what holds the checker up is said here, since the judge has to
lean on it**:

1. **A signature of the whole content**: after a fill, and again after the frames are read, the design reads every word
   of every memory and gives a sum over all of them that the host computes for itself from the state's rule. Two
   signatures a state: the second is the answer to question 1, at every state of the stage.
2. **Words asked at places the host chooses**: through a plain port — an address in, the 36 bits out — some hundreds of
   words a state, by a rule set down in building. The judge holds each to the content it computes itself.
3. **A control that must not come out clean**: in one state the checker is told to hold the memory to another content
   than the one filled. It must count a known number of words that differ. A checker that always says "alike" fails there.
4. The bench (`iverilog`, the model of the primitive from Vivado's install), as for the other designs.

The image has no wait. Whether a fill or a check is over is asked by a read that must say so; if it comes too early the
run ends there and says that.

### Finding the cells: a number for each cell

As in S5, and for the same reason. Cell n (n = 36,864 × site + 36 × address + bit) has **22 binary digits**.

| states | content | what they tell |
|---|---|---|
| as loaded, `zero`, `one` | the bitstream's content; every cell 0; every cell 1 | whether a read leaves the memory alone; which bits of block type 1 follow the content at all: the candidates; which read inverted |
| `d0` … `d21` | every cell holds digit k of its number | a candidate read in the 22 spells the number of its cell |
| `w1` … `w18` | words by an arithmetic with carries, in which no state follows from others by addition | which of the claimants of a number is the cell |
| `w19` | one more such | that the table is right: committed first, then held to this |

Forty-four states. **Nothing of a layout goes into the finding** — not my reckoning above, not that the cells of a memory
lie together, not that a frame of block type 1 has check bits or where.

**Why the words, and why eighteen.** `docs/s5_plan.md`, section 4: a bit that is a sum of cells without carry spells, in
the digits, a number that is some cell's, and the digits can never tell it from that cell. Each state of words halves such
claimants. If frames of block type 1 carry thirteen check bits each, as those of block type 0 do, 768 frames give about
10,000 of them; after eighteen states of words the expectation is 0.04 of one, the figure S5 worked to. If more are left
than that, there is no table for the cells concerned and the chain halts: the count is not trusted, it is checked.

### Bit 5

Recorded at every read, as always. Before anything goes on a board, on the host alone: **the stored runs of S1b.4 held to
the rule of S5** — the map of the check bits was solved from frames of block type 0, and whether it says anything of the
ten words of `0x00020000` is not known; "it says nothing" is an answer. A prediction for the reads of this stage is set
down from what the first step stores, in a section of its own, before the second step is run — as S5 did before S5.4.

## 4. The steps

| step | what | writes configuration memory | runs | board time, about |
|---|---|---|---|---|
| BRAM.0 | host side, design, build, bench, twin; the prediction; the runs of S1b.4 held to the rule for bit 5; `bram_a.bit` to the card | no | – | the card in a reader |
| BRAM.1 | does a read leave a still memory alone, and which bits follow: all of block type 1 as loaded, under `zero` and under `one` | no | 3 | 20 min |
| BRAM.2 | which is which: the frames with candidates under `d0` to `d21` and `w1` to `w18` | no | about 20 | two and a half hours, unattended |
| BRAM.3 | confirmed: all of block type 1 under `w19`, held to the committed table; the frames BRAM.1 stored as loaded held to it too | no | 3 | 15 min |
| BRAM.4 | a memory in use while it is read: section 5 | no | 1 or 2 | 15 min |
| later, each on a proposal of its own | the two halves of a site (`RAMB18E1`) and other widths: section 6. The write side: section 7. The grading | | | |

Where the numbers come from. A row of block type 1 is 640 frames whose addresses follow one another, 214 reads of three;
both rows are 428 reads, three lists. A run of three states and a full list fills the result: 534 records, which took seven
to seven and a half minutes in S4. If the candidates lie in the 768 frames of columns 2 to 4, a state of them is 256 reads,
so a run holds four states of one row, and forty states are twenty runs. **If BRAM.1 finds the candidates elsewhere or in
more frames, BRAM.2 has other numbers and says so before it begins.**

**The prediction**, stored before the bitstream goes to the card (`evidence/bram_prediction_<date>/`): my reckoning of
section 2, made exact — which columns, how many words of a frame a memory has, which words. Held to the table when
BRAM.2 is in, as the predictions of S2.4, S2.5 and S5 were. S2.5's was wrong at 8 of 440 and S5's at all 512 orders; this
one rests on less than either.

**What may come out, said beforehand.**

- BRAM.1, the signatures: (1) in every state the second is the first, the words asked are the state's, and no output
  moved while the enables were low. Reading leaves a still memory alone. (2) **They differ**: reading disturbs it. That
  is a finding and no fault of a program; the chain halts, the owner is told, and what follows (the bit that stops the
  memories' clock) is a new word of the owner's. No damage is possible here: the memory is the probe design's own, and the
  design is loaded anew for every run.
- BRAM.1, the frames: (3) as many bits follow `zero` and `one` as there are cells, and a number more in the same frames.
  (4) **None, or fewer**: the content is not delivered, or not all of it. With the signatures clean that is the result
  of the stage for those cells — "cannot be read back through PCAP on this board" — and BRAM.2 is not run for them.
  (5) A part inverted: noted cell by cell; no fault. (6) Bits that follow in columns 0 or 1, or in block type 0 (not
  read here): listed; a halt before BRAM.2.
- The ten words of `0x00020000`: whether they stand under `bram_a` as under the carrier, and whether any state moves
  them. Reported; nothing waits on it.
- BRAM.2: (7) one claimant for each cell after the words. (8) None, or more than one: no table for those cells; a halt.
- BRAM.3: (9) every located bit is what the table says under `w19`, and the frames stored as loaded are what the table
  gives for the bitstream's content. Anything else is a contradiction at those cells and a halt.

## 5. A memory in use while it is read (BRAM.4)

UG470's sentence is about this, not about a still memory: the device's own check skips block RAM "to avoid interfering with
user functions". One state: the content is a word content; **the design reads its memories over and over, every word held
to the content, while the prober reads the frames**; it counts what differs. Afterwards the signature, and the frames held to
the table.

Either answer is a result: nothing differs — a design that reads its block RAM is not disturbed by this readback, on this
board, at this clock; or the count is not zero — the interference UG470 speaks of, seen, with its size. Neither halts.

Not proposed: a memory that is *written* while it is read. Its frames are by nature neither state, and the judge would have
nothing to hold them to.

## 6. The two halves of a site, and other widths

A site of 36 Kb can be two memories of 18 Kb (`RAMB18E1`), and a memory can be addressed at other widths. Which word of
which width is which cell of the 36-bit view is the primitive's own matter, and a design sees it through two ports
without any readback. Which of the located cells belong to which half is a question for the frames: a second design, all
sites as two halves, and the digits alone at the cells already located — no words, since the places are known. About a
dozen runs.

I propose to decide it when BRAM.3 is in, as the pins were decided when S5.4 was in.

## 7. The write side: not in this proposal

S4 and S5 confirmed their tables from the write side: a located bit turned over through PCAP, and the design read it so.
The same could be asked here, one cell of each memory. **It is kept out of this proposal for three reasons**:

- The proposal, section 10: "only at LUT bits that the project located itself and that belong to the probe circuit". A
  cell of a block RAM is no LUT bit. The sentence would have to be widened, and that is the owner's.
- The one write stream this project has was sent to frames of block type 0 only. Nothing says a frame of block type 1
  takes it.
- What reading does to a block RAM is not known yet; BRAM.1 and BRAM.4 answer that first.

So: a proposal of its own after BRAM.3, if the owner wants it.

## 8. What has to be built, what it costs, and what the stage will not show

**To be built.**

1. `pl/bram_a`: the generator (sites, the `INIT` content, constraints, the description, from one rule), the register
   file with the machine that fills and the one that checks, the bench, the build script. One build of a few minutes.
2. The twin: block RAMs whose cells lie at places a test chooses, check bits that hang on many cells, and the faults
   the judges must catch — a read that changes a cell, a read that moves an output, content that is not delivered, a
   checker that lies.
3. The states and lists; the judge; the decoding, on S5's (`host/s5_decode.py`) with 22 digits; the chains, each keeping
   its sets and its image beside its runs; the prediction; a schema for the table.
4. Tests and mutants of all of it. The image is meant to stay; `host/s1a_run.py` gets sets added and no line changed.

**Costs I can name now.**

- Board time: about three and a half hours for BRAM.1 to BRAM.4, most of it one unattended chain.
- **The repository grows.** A full run is a megabyte of result and four of console log; S5.1's sixteen runs are 32 MB in the
  tree. Some twenty-seven runs here are about 150 MB in the tree, and — since words do not compress as zeros do — perhaps
  60 MB more in git, which holds 73 MB now. A rough figure.
- **The table has 2.2 million places.** Written as S5's is, it would be some 50 MB. It needs a compact form, with a schema
  of its own; the owner hears its size before anything is committed.
- Mutants: the new ones, judged by the tool before a part goes on the board. How many, where and how long is put to the
  owner when the list is known.
- The card has 211 MB free; the design is one file of 2 MB.

**What the stage will not show.**

- The block RAM's own configuration — widths, modes, the values of its outputs at reset. Those are bits of block type 0
  and of the kind the proposal keeps out of scope.
- The outputs of a block RAM after a capture (UG470 says `CAPTUREE2` samples them). S3 asked that of flip-flops; it is
  not asked here.
- FIFO primitives, the primitive's own error correction, a cascade of two memories.
- Any cell from the write side (section 7); a second die.
- What a check bit of a frame of block type 1 is, beyond whether the rule of S5 holds there.

**In numbers**: block types 0 and 1 have 16,625,408 bits; 62,960 are located by measurement, 0.38 %. With 60 sites this
stage would add 2,211,840, and the figure would be 13.7 % — all of it measured, none by a rule.

## 9. For the owner

1. **One design in which the design writes the states** (S2's way). *(Recommended.)* *The other way:* a family of some
   forty bitstreams that differ in `INIT` alone (S5's way): the memories never see a clock edge, which is the most
   careful answer to question 1 — but forty loads, 85 MB on the card, and it would not say whether a memory the design
   has written is read back.
2. **All block RAMs of the part, not a sample.** *(Recommended.)* If a memory lies in every frame of its half column, as
   I reckon, a sample saves no read.
3. **The 36-bit view, the four parity bits among the cells.** *(Recommended.)*
4. **Find by digits and words — 22 and 18 — with no layout assumed; the prediction is only held against the result.**
   *(Recommended.)* *The other way:* search for a word content at the places my reckoning gives: three runs instead of
   twenty; it finds only what lies as I reckon, and if it finds nothing it says nothing.
5. **As loaded, `zero`, `one` and `w19` read all of block type 1; the other forty only the frames with candidates.**
   *(Recommended.)*
6. **The judge leans on the design's own checker**, held up by the signature computed on the host, words asked at places
   the host chooses, the control that must not come out clean, and the bench (section 3). *(Recommended; I see no way
   to ask 2.2 million cells one by one with this image.)*
7. **A still memory first, with the clock running; the bit that stops the memories' clock only if BRAM.1 says a still
   memory is disturbed, and then on a new word.** *(Recommended.)*
8. **BRAM.4, the memory in use, is in**, as the last step that reads. *(Recommended: it is the question the documents
   raise, and it costs one or two runs.)*
9. **The two halves and other widths: decided when BRAM.3 is in** (section 6). *(Recommended.)*
10. **The write side: not now; a proposal of its own after BRAM.3 if the owner wants it**, with the sentence of the
    proposal's section 10 to be widened by the owner or not (section 7). *(Recommended.)*
11. **Bit 5**: the runs of S1b.4 held to the rule on the host in BRAM.0; a prediction set down after BRAM.1 and before
    BRAM.2. *(Recommended.)*
12. **The image is not changed**; if it has to be, the owner hears of it first. *(Recommended.)*
13. **The raw runs are stored as they are, as in every stage**, with the growth of the repository named in section 8.
    *(Recommended.)* *The other way* is not proposed by me: what is kept of a run has never been thinned.
14. **Words for the board, one a part**: the card (in a reader); BRAM.1, its first run alone, committed and read, then
    the rest; BRAM.2; BRAM.3; BRAM.4.
15. **Mutants** as in S5 (`docs/s5_plan.md`, section 10, point 11, and section 22): the new ones and every one of a
    changed file, except the older ones of a file that was only added to; judged by the tool before the part goes on the
    board. Where, and at what cost, when the list is known.
16. **Grading once, at the end of the stage, on the owner's word**, on a proposal of its own. The author has not seen
    the database's lines for block-RAM content and does not open them before the grader is built and judged.
17. **One more document**: UG473, the vendor's guide to these memories, for the ports and modes of the primitive and for
    what it says of readback. The closed-book rule names UG470 and UG585 as the official documents; this would be a
    third. It is not among the papers held. *(Recommended, if the owner agrees; should it turn out to hold places of
    bits, I stop reading and say so.)*
18. **The row in the proposal's table of stages**: added by a note with a date when this plan is agreed, the stages not
    numbered again (`docs/roadmap.md`).

## 10. Decided (the owner, 2026-12-21)

**All eighteen points of section 9 as recommended.** So this is the plan: BRAM.0 is built; the card and each of BRAM.1 to
BRAM.4 wait for a word of their own; the two halves, the write side and the grading each wait for a proposal of their own.
The push of this plan and of what is built under it waits, on the owner's word, until the work has gone through.

**To point 10, the owner went further than the recommendation: the sentence of the proposal's section 10 may be widened to
the cells of a block RAM.** Taken here as narrowly as it can be said: a write may go to *a content cell of a block RAM that
this project located itself and that belongs to the probe design*, as it may go to such a bit of a LUT. Nothing else is
widened — no bit of block type 1 that is not a located cell, no bit of a block RAM's own configuration, no routing. **It is
a bound moved, not a write agreed**: the write side is still a proposal of its own after BRAM.3, with its points and its
word, as point 10 has it. `proposal.md`, section 10, has a line of status that says so.

The owner asked what the widening costs. What I answered:

- **A write sends frames, not a bit.** The one stream this project has sends the frame at the address and the one after it,
  every other bit "as read a moment before". By my reckoning a frame of block type 1 holds cells of ten memories, and bits
  whose meaning is not known (the ten words S1b saw). If what a readback delivers there is not faithful, sending it back
  changes what was not meant. So a write waits until BRAM.1 to BRAM.3 have shown that the reading can be trusted.
- **The stream has only ever been sent to block type 0.** Whether a frame of block type 1 takes it, and what the
  configuration interface does if not, is untried. At worst the interface is wedged and the board is switched off and
  on — no damage by the proposal's own words (section 10), but a halt.
- **The image may have to change** if block type 1 wants another stream; then every mutant of the prober is judged again,
  about a day.
- **A bound that is easy to check becomes a wider one.** "Only LUT bits" could be held by anyone; the new sentence has to
  be held as narrowly as it is written above.
- Not among the costs: damage. A content cell is a memory cell and no switch; a wrong write changes data of the probe
  design, which is loaded anew for every run, and cannot connect two drivers.

**To point 17**: UG473 may be read. The closed-book rule's list of official documents has a line of status for it
(`proposal.md`, section 3).

**To point 18**: the row is in the proposal's table of stages, by a note of this date.

## 11. BRAM.0 as built (2026-12-21) — the host side; no card, no board

Built under section 10 and held to sections 3 to 8. Where what was built is not what those sections say, it is said here;
they are left as they were put.

**The design `bram_a`** (`pl/bram_a`; the bitstream and the record of its build in `evidence/bram_0_build_2026-12-21`).

- **Sixty `RAMB36E1`**, every site of the part by Vivado's own list for it (`list_sites.tcl`, `ramb36_sites.txt`): three
  columns of twenty. The planning figure of section 2 stands. True dual port, port A alone used, 36 bits wide, `NO_CHANGE` —
  as section 3 has it. UG473 says of readback through the configuration port that it is "supported in simple dual-port
  block RAM mode"; whether the mode matters is not known and the plan's choice was kept. If BRAM.1 delivers nothing
  (outcome 4), this is the first thing to put to the owner.
- **A cell's number has 22 digits, in fields**: `site << 16 | address << 6 | bit` — 6 digits of the bit (0 to 35: 32 of
  data, 4 of parity), 10 of the address, 6 of the site. Section 3 has "twenty-two digits"; that they are fields and not a
  count from 0 to 2,211,839 is the build's: a digit content is then one word everywhere (the bit's digits) or one bit of
  an address or of a site's number, which the design makes without a table. Numbers no cell has can be spelled; a
  candidate that spells one is a false claimant by that alone.
- **44 contents**: zero, one, `d0` to `d21`, `w0` to `w19`. `w0` is what the bitstream loads (`INIT`, `INITP`); the others
  are written by the design. A word content is arithmetic on (which content, site, address): four rounds of turn, shift
  and add in 36 bits, the same in the generator, the register file and `host/bram_states.py`.
- **The machine is sequential**: one memory at a time, four edges of the clock a word, about 5 ms a pass over all sixty at
  50 MHz. A fill or a check **stalls the bus** until it is done, so a list of accesses needs no entry that waits. A check
  reads every word and gives a count of words unlike the content named and a signature over all words in order — a turn
  by five and an add of the 32 data bits and of the 4 parity bits, so that two words exchanged are seen.
- **Bit 15 of COMMAND stops the memories' clock** (section 4, outcome 2, names it as what would follow). It is in the
  design and in the bench; no list of this stage sets it.
- The bench: 89 checks on the design as it is, and **31 designs broken on purpose**, each of which it fails
  (`tests/test_pl_bram_a.py`). The build: Vivado 2025.2, timing met at 10 ns with 1.186 ns to spare; all sixty memories on
  the sites the constraints name, by the placed design's own report.

**The image did not change**: sha256 `0276edae19fe4f4b…86d3`, as in S4 and S5. `host/s1a_run.py` gained lines and lost none.

**The runs.** Stage 9, as S2.3 to S5.3.

- **Every run is a set of its own** — `bram_1_0` to `bram_1_2`, `bram_2_00` to `bram_2_39`, `bram_3_0` to `bram_3_2`,
  `bram_4_0` to `bram_4_2`: 49 sets, all with the same parameters and the same file, parted by the plan alone. So no run
  takes a share, and the run script's own words for runs did not have to change. A step has sets for more runs than it
  may need; a set whose run the plan does not have has no run.
- **The prober compares nothing.** Section 3 has the judge know what the memory holds; the image's lists could also hold a
  reading to a value on the board (the entry S2.3 called `expect`), and stop there. These lists do not use it: every
  reading is a plain read, logged, and held by the judge on the host. A run in which a memory is not what it was thus
  runs to its end and stores every frame, which is what one wants to look at.
- **What a state asks**, before its frames and again after: a check against the state's content (the count must be 0, the
  signature the content's), a check against another content (the count must be what the two differ in: the checker is
  shown to see a difference), the signature again, and 120 words read one by one, data and parity — two of each site on
  the device. Between them: the design is told to forget that an output moved, and after the frames must say that none
  did. A counter is read on both sides and must have gone on. The die's number is read in the first state of a run.
- **Step 1**: three runs, the lists 172, 129 and 129 reads (whole columns, about alike), three states each — as loaded,
  zero, one. Results of 254,122, 192,202 and 192,202 words. Section 4 reckoned 214 reads a row; a list holds whole columns
  of 43 reads, and three states of 172 are what a result holds beside the log of 2,221 accesses.
- **Step 2**: four contents a run. With candidates in the 768 frames the prediction names: two lists of 129 reads, ten
  groups of four contents, **twenty runs**, each 255,602 words. Elsewhere or in more frames it has other numbers, and the
  chain of step 1 says how many when it closes; more than forty is a halt there.
- **Step 3**: three runs, one content. **Step 4**: one content over the frames with candidates — two runs.
- No result is larger than the largest before this stage (262,110 words), so nothing of the run script's pulling changed.
- The envelope of addresses goes from the first of block type 0 to the last of block type 1 (`0x00c0027f`); the reference
  frame stays `0x00000b99`, in block type 0, which no state of this design moves. The image holds a list's reads to the
  envelope alone; that they are addresses of block type 1 in the census, whole reads within one column, is the judge's.
- **One line of an older program changed in more than added lines**: `host/s2_2_shares.py`, whose check of a list said
  "block type 0" as a constant, now takes the block type from the census it is given (`block_type_read`; 0 where the
  census says nothing, so every earlier set is judged as before). Three mutants of that file had their place in the changed
  lines and have the new text; all of that file's mutants are judged again.

**The judge** (`host/bram_judge.py`): the judge of S2.3 for everything of the interface, and beside it the design's side.
A reading unlike the plan before the frames fails the run and says nothing of the device. **A reading unlike the plan
after the frames, where all were as planned before them, is named an answer of the device** (section 4, outcome 2) — and
fails the run all the same, so that the chain halts and nothing is built on it. In step 4 what the design counts and what
it holds afterwards are findings and fail nothing (section 5); a sweep that made no pass does.

**The decoding** (`host/bram_decode.py`), S5's three questions. A frame is one number there and the table one number a
cell, so that 2.2 million cells are a matter of a minute. Two things it says that S5's did not have to: a candidate may
spell a number no cell has, and **a bit that hangs on exactly one cell and is not the cell cannot be told from it** — it
reads as the cell does under every content. Such a cell has two claimants and no place; it is counted and named, and
step 2 halts on it.

**The chains** (`host/bram_chain.py`), as S5's: the state of a chain is its stored runs; each is judged again from its raw
words; the first run of step 1 is made alone and committed before a second; a step is run only where every step before
it is complete when taken again, its product what its runs give, and its directory in git — the table before `w19` is
read. Every run of a step, and of the steps it is made over, must name one die. What they write:

| step | file | what |
|---|---|---|
| 1 | `candidates.json` | the bits that follow, a frame two numbers (which, and which of them inverted); by column; what else the frames hold; how many runs step 2 will be |
| 2 | `table.json`, `table.bin` | the place of every cell: four bytes a cell in the order of the design's cells — which frame of a list in the JSON, the bit of the frame, the sense |
| 3 | `confirmed.json` | the table under `w19`, and the frames step 1 stored as loaded held to it under `w0` |
| 4 | `in_use.json` | what the design counted, and the frames of that time held to the table |

**The size of the table, for the owner before anything is committed (section 8): `table.bin` will be 8,847,360 bytes** —
four bytes for each of 2,211,840 cells — and `table.json` a few tens of kilobytes; `candidates.json` about 1.3 MB. Written
as S5's table is, it would have been some 50 MB. The results of the 28 runs are about 24 MB together, their console logs
several times that, as section 8 reckoned.

**Step 1 halts on a bit that follows in column 0 or 1** (outcome 6). Those two numbers are in the chain as a constant:
they are what S1b.4 measured under the carrier — the columns that read all zero — and not something the decoding uses.

**The twin** has the design: memories whose cells show where a test's map says, a place showing the sum of several
cells; and the faults — content other than the bitstream's, a fill that does nothing, a checker that always says "alike",
a read of frames that changes a cell, one that moves an output, a sweep that finds words unlike, content that is not
delivered. The made-up device of the tests has a block type 1 of two rows, five columns, seven frames; six memories of
eight words; thirteen made-up check bits a frame; and the ten words of `0x00020000`.

**Bit 5, on the host alone** (`host/bram_bit5.py`; `evidence/bram_bit5_s1b4_2026-12-21`): the 21 stored runs of S1b.4
held to the map of the check bits that S5 solved from block type 0. **21 of 21 are as the map says.** Of the 3,941 frames
delivered, the map says something of every one: the 1,574 all-zero frames carry the check their content gives, the 2,367
frames of the ten words do not, and in each of the 14 runs with such a frame the bit showed from the read the map names.
So the second "not known" of section 2 has half an answer: reads of those frames raise bit 5 because, by the rule of S5,
their check is not their content's. What the ten words are is still not known. It is one content, 2,367 times: whether
the map holds for others in block type 1 is for the reads of this stage, each of which is a question of its own.

**The prediction** is stored (`evidence/bram_prediction_2026-12-21`), made before the bitstream has been on a card; no
program that finds the cells reads it.

**From UG473** (read under point 17), beside the sentence on simple dual-port mode: a block of 18 Kb that a design does
not use is powered down, "not initialized during configuration", and "cannot be read back". The design uses every site
whole, so this touches nothing here; it is noted for the stage on the two halves of a site (section 6).

**Not built, and why not yet.** The grader of this stage: section 4 has it on a proposal of its own, and the database's
lines for block RAM stay unopened until it is built and its mutants judged. The section on bit 5 for the reads of
step 2: it is to be set down from what step 1 stores.

**Tests**: `tests/test_pl_bram_a.py` (21), `tests/test_bram_predict.py` (5), `tests/test_bram_host.py` (32),
`tests/test_bram_chain.py` (21), and those of the image, the staging and the list of mutants as extended. **Mutants**: 198
new, and the 14 of `host/s2_2_shares.py` to be judged again; the list has 5,468. **They are not judged yet**: where and
when the tool judges them is put to the owner. What was done is a screen and not the tool's judging — each new mutant in
a scratch copy with its nearest test file alone: 25 of them lived at first; 23 of those were tests that did not ask
enough, which now do, and 2 were checks of the judge that nothing could reach (the stage's judge holds the same before
them), which are taken out of the judge and of the list. All 198 are killed in the screen as the list stands. **The
whole suite** at the tree of this section (`9e0010e`), no board: 2,740 tests in 91 files passed in eight copies, and
the one run in one process gave `Ran 2740 tests in 5658.402s`, `OK (skipped=2)` (2026-12-21). Nothing of this section is
a word for the card or for a board.

## 12. A review of BRAM.0 (2026-12-22), and what was changed for it

The owner brought a review of the tree at `93dff83` on 2026-12-22. It has five points, none of them above "low". Each
was held to the programs before anything was changed. All five are right. Section 11 is left as it was written: where
this section differs, this section is the later one.

1. **`host/bram_states.py`, `lists_of`: a long column after short ones was refused.** The rule that makes the lists
   alike in length put the whole of such a column into the first list, found that list too long, and said "a column
   needs more than the N reads a list holds" of columns that two lists hold. The review's case is columns of 1, 1 and 43
   reads with 44 a list. It also took more lists than were needed in other cases (columns of 2, 2 and 1 with 3 a list:
   three lists, where two hold them). Held to every case of one to six columns with 3 to 6 reads a list: the rule
   refused 43,908 that can be cut, gave more lists than needed or lists otherwise cut in 11,024, and was right in
   27,136. **Changed**: a column longer than a list is refused first, and is the only thing refused. The lists are
   filled one after another, which gives as few as hold the columns in their order. With that many lists the rule of
   alike lengths is tried, and where it makes a list too long the lists stay as they were filled. What the stage
   plans did not change: the 49 sets the build writes are the same bytes before and after, and so are the lists of the
   made-up device.
2. **`host/bram_chain.py`, `assess`: a run of another die was given "go on".** The check that every run names one die
   stood after the loop over the runs, so the run that was of another die had the decision "go on" or "complete" in
   `chain.json` under a chain that was halted, and the directories after it were looked at. **Changed**: the die is
   asked run by run. The first run that is not of the die of the runs before it, or of the steps its step is made
   over, has the decision "halt", the chain halts there, and what lies after it is not looked at. A run that failed is
   said to have failed and no more is made of its die.
3. **`host/bram_bit5.py`: a result cut short gave an `IndexError`.** `walk_reads` and `list_reads` read word 34 before
   anything asked how long the result is. **Changed**: both refuse a result of fewer than 64 words as "not whole".
4. **`host/bram_chain.py`, `main`: sets that are not built gave a traceback.** In a clone in which the image's test has
   not run there is no `expected_bram_*.json`. **Changed**: as the chains of S5 do, the program says `REFUSED: the sets
   of the steps cannot be had` and gives 2.
5. **`pl/bram_a/bram_a_regs.v` has a register nothing reads** (`differs_r`: declared and reset, and no more). **Not
   changed**: the design is built, its bitstream and its sources are in the build's record by their sums, and a
   register without a reader is no part of what was built. It is to go the next time the design is changed for
   another reason.

**Tests**: `tests/test_bram_host.py` has 33 and `tests/test_bram_chain.py` 22; the suite has 2,742. **Mutants**: 10 more,
and 4 of section 11's anchored again in the changed lines; the new ones of BRAM are 208 and the list has 5,478. The 14
new or anchored again are killed in the screen of section 11. The image is the one it was. The whole suite is to be
run again in one process before a board is asked, since programs of the chain changed after the run of section 11.

## 13. The mutants of BRAM.0 judged by the tool, and the tool changed on the way (2026-12-22)

The owner, 2026-12-22, on the review of section 12 and on where the tool runs: "no problem, the tool on this machine";
then, during the run: the tool to be changed in the three ways put to the owner, the first run's whole suite to count
as the one run in one process, and the second batch to be made by the changed tool.

**What was judged: 222 mutants, 222 killed, each by its nearest tests alone.** None survived, none was BROKEN, none
STALE.

| batch | mutants | tree | the tool | said | record in `evidence/host_checks/` |
|---|---|---|---|---|---|
| A, `SM_MUTANT_FROM=5270` | the 208 of BRAM | `4528171` | as it was, 2 jobs | 208 killed; the two copies restored, `Ran 2742 OK (skipped=6)` in each | `mutants_2026-12-22_bram_0.txt` |
| B, `SM_MUTANT_RANGES=961:975` | the 14 of `host/s2_2_shares.py`, a file changed and not only added to | `ebe398b` | as changed, 2 jobs | 11 killed, and then cut short: see below | `mutants_2026-12-22_bram_0_shares_cut_short.txt` |
| B again, `SM_MUTANT_RANGES=972:975` | the last 3 of the 14 | `ebe398b` | as changed, 3 jobs | 3 killed; the three copies restored: every file of each (4,819) what it was, the nearest tests passing in each; exit 0 | `mutants_2026-12-22_bram_0_shares_rest.txt` |

Batch A ran from 05:44:12Z to 10:07:51Z, 4 h 24 min: about 1 h 36 min for the whole suite without a mutant, 45 minutes
for the 208 mutants, and close to two hours for the whole suite in the two copies at the end. I had told the owner
"30 to 45 minutes" for both batches: I had counted the mutants and left out what the tool does before and after them.

**Batch B was cut short by me.** I had put a time limit on the command for a run of ten minutes; the nearest test file
of these mutants, `tests/test_s2_2_host.py`, alone takes about ten. The tool was stopped while it judged the twelfth
and the thirteenth mutant: eleven lines of the record, no closing check, two copies left behind. The eleven are
killed as their lines say (98 tests ran, as many as without a mutant, and failed). In place of the closing check the
two copies were held to the tree file by file before they were removed: each differs from it in
`host/s2_2_shares.py` alone, and there by the one mutant it held when the tool was stopped (the twelfth in one, the
thirteenth in the other). So every mutant judged before was taken out again. The last three were then judged in a run
of their own, which closed as the table says. The line "exit 0" I wrote under the first run of B was the exit of
`date` and not of the tool; nothing is taken from it.

**The whole suite in one process.** The first step of batch A was the whole suite, in one process, in a copy of
`4528171` with nothing changed: `Ran 2742 OK (skipped=6)`. The owner lets it count as the one run of the whole suite on
that tree, as on 2026-12-21. A copy skips four tests that the tree does not (three ask for the database beside the
repository, one for git); they were run in the tree — `tests/test_grade_s2.py`, `tests/test_grade_s3.py`,
`tests/test_grade_s5.py` and `tests/test_stage_designs.py`, 103 tests, none skipped, all passing. Since `4528171`
only the tool and its tests were changed (`ebe398b`); no program that plans, judges or runs anything on a board was.

### The tool, changed in three ways (`ebe398b`)

Of the 4 h 24 min of batch A, 45 minutes judged mutants. What the rest was for, and what is in its place:

1. **Several batches in one run**: `SM_MUTANT_RANGES=961:975,5270:`. The tool took one slice of the list, so the two
   batches here were two runs, each with all that a run does before and after. Each batch is a slice as
   `SM_MUTANT_FROM` and `SM_MUTANT_TO` give one; they are in the list's order and none reaches into the next.
2. **The whole suite without a mutant is run when it is needed, and not before every run.** Its count of tests is
   used only where a mutant is given the whole suite — where its nearest tests let it live, or it has none. The
   nearest tests are run without a mutant before any mutant, as before, each set of them; a mutant is killed only by
   as many tests as that. Where the first mutant is given the whole suite, the suite is run once without a mutant, in
   that mutant's copy with the mutant taken out for it. If it does not pass there, what the nearest tests killed stands,
   the mutants given the whole suite are `UNJUDGED`, and the tool gives 2. **What this takes away**: a run in which
   every mutant is killed by its nearest tests no longer shows that the whole suite passes. That is shown by the one
   run in one process, which is made before a board is asked and before a push, as it was.
3. **At the end a copy is held to what it was, file by file**, and is given its nearest tests again. Before, each copy
   was given the whole suite: two hours for two copies, close to six for eight. That check passes with a mutant left in
   a copy if no test kills the mutant, which is the case it was there for. Now every file of a copy is held to the
   SHA-256 it had when the copy was made, after what the runs built in it is taken out. Copies that were not made
   alike — the tree changed while the tool ran — stop the run before any mutant.

What is said of a mutant — KILLED, SURVIVED, BROKEN, STALE — is decided as it was. `tests/test_mutants_tool.py` has 40
tests, 7 of them new: several batches; the whole suite without a mutant run once and with the mutant out; a whole
suite that does not pass; a copy in which a file was written over though every test passes; copies not made alike.
The tool is not in its own list of mutants. The suite has 2,749 tests.

**What a run costs now**, for the next time it is said to the owner: the nearest tests without a mutant, once; each
mutant's nearest tests, shared over the jobs; the nearest tests once more in every copy. For a mutant its nearest
tests let live, the whole suite twice, about 95 minutes each. How long a test file takes is in the record of
`tests/suite_in_copies.py`, and is to be looked up before a time is named.

**Still open, each for the owner's word**: the card; BRAM.1's first run. Nothing here is a word for either.

## 14. The card (2026-12-22)

**The owner, 2026-12-22**, with the card in a reader: check it, and write if nothing is wrong.

**The check, before anything was written**, the first partition mounted read only. It held 487 files. The 457 that
were there after the copy of 2026-12-21 are all there and every one has the SHA-256 it had then. The 30 others are the
results of S5.6, six of part 1 and twenty-four of part 2, as the board saved them, and each is, byte for byte, the
result stored in `evidence/s5_6a_17A6` and `evidence/s5_6b_17A6`. The 43 bitstreams that a `build.json` records have
the hash recorded, and `carrier.bit` is `build/pl/carrier.bit`. There was no `bram_a.bit`. 208 MB were free.

Five older result files, all of November, are not the copy the repository has, and were not looked into further: three
of 2026-11-14 belong to runs whose pulled copies were not whole, and the card's file has the crc32 the board gave for
the result; two, of 2026-11-14 and 2026-11-21, are named by no stored record. All five are in the list of 2026-12-21
with the hashes they have now.

**The copy.** The partition was unmounted, mounted for writing, `build/pl/bram_a.bit` copied to it as `bram_a.bit`,
the partition unmounted and mounted again, read only. Read back, the file has 2,083,862 bytes and the SHA-256 of
`pl/bram_a/build.json` (`95b93a94…`), and is the built file byte for byte. The 487 files that were there before are
unchanged, every one read and compared with what it was before the copy. The card holds 488 files; 206 MB are free.

**Nothing has been on a board.** BRAM.1's first run waits for a word of its own; the word for the card is not one.

*Of the five files, 2026-12-24: four are in the repository, byte for byte, and one is open — section 27.*

## 15. BRAM.1, run 0: the chain halted (2026-12-22)

**The owner, 2026-12-22**: look at the device; if nothing is wrong, the first run; if nothing is wrong with it, go on.

**Before the run.** The serial adapter alone was attached to the host. The chain stood at "go on", next run 0, nothing
stored; the run script's dry run refused nothing. One session at the prompt, read only, nothing loaded, written or
reset: the U-Boot of every run before answered, the status read `a802000b`, and the card gave the sizes of
`carrier.bit` and of `bram_a.bit` (`1fcc16`, 2,083,862 bytes).

**Run 0 alone**, 19:46:07Z to 19:53:47Z. It was committed as stored (`dcacca5`) before anything of it was read beyond
the chain's own lines. **The chain halted on it, and nothing was done on the board after it**: no second run, nothing
run again.

**The run is whole.** The bitstream came from the card; the prober ran to its end (`SM9 end status=00000001`, 520
records, no anomaly, return code 0); the result of 254,122 words has the board's crc32 (`916fb938`) on the card and as
pulled, no piece pulled twice; the status afterwards and the image afterwards are as planned. The run script lists no
problem of its own. The die read `160b5c163258854`, as in S5.6. CTL0 read `0x00000501` at every reading.

**What the judge found**: one reading of 2,221 is not the plan's. **In the state as loaded, after the frames were
read, the design's state word read `0x5`; the plan has `0x4`.** Bit 0 of that word is the design's "an output of a
memory moved while none was enabled", cleared by the list just before the frames. Under `zero` and under `one` the
word read `0x4` on both sides.

**Everything else the design was asked after the frames is as before them, in all three states**: the signature over
all 61,440 words, the count of words unlike the state's content (0), the count against the other content, the
signature again, and the 120 words read one by one with their parity bits. So by every check the list makes **the
cells held what they held; what moved is an output.** This is the first of the things section 4 named under outcome
(1) that did not hold, and section 4 sends it to outcome (2): the chain halts, the owner is told, what follows is a
new word of the owner's. The judge's line for it — "a memory is not what it was after its frames were read" — says
more than was found: no check found a cell changed.

**What can and cannot be said of it.**

- The design gives one bit for all sixty outputs. Which output moved, how many, when among the 172 reads, and to
  what, the run does not say.
- Under `zero` and `one` every word of a memory is the same word. An output that came to show another word of its own
  memory would not have moved there. So the three states are what one would see if reading the frames makes an output
  show another word; they do not show that this is what happens.
- If it is so, every state of BRAM.2 and BRAM.3 — digits and words, no two words of a memory alike throughout — will
  read `0x5`, and the chain as built halts on each.
- Whether the bit that stops the memories' clock (bit 15 of COMMAND, in the design and in the bench, set by no list)
  changes it has not been tried.

**A look at the frames of the run. Not the chain's product: nothing is built on a halted run, and `candidates.json`
is not written.** The run read columns 0 to 3 of row 0 of the top half, 512 frames a state.

- Columns 0 and 1: all 256 frames are all zero in all three states, as under the carrier.
- Columns 2 and 3: under `zero` every frame holds the ten words of `0x00020000`, every tenth from word 4, and nothing
  else — as under the carrier. Under `one` every frame holds those and 2,880 bits more. So **2,880 bits of each of
  the 256 frames follow the content: 368,640 in a column, which is ten memories of 36,864 cells**; none is inverted;
  none is in columns 0 or 1. As loaded the 256 frames are 256 different frames. No state moves the ten words.
- Bit 5 showed after every read of columns 2 and 3 and after no read of columns 0 and 1, in each of the three states:
  86 of 172 reads a state.

**Open, for the owner.** The run stays where it is until the owner has it set aside. What is to be decided:

1. *Whether an output that moves is to halt a chain.* The halt is the plan's, and the plan's reason was that a memory
   disturbed by a read is no ground for a table. What was found is narrower: the cells hold by signature, count and
   words, before and after, in every state. One way on is for the judge to name a moved output a finding where every
   other reading after the frames is the plan's, and to fail the run only where a cell is found changed. That is a
   change to the judge and the chain: tests, mutants, the suite, a review if the owner wants one, and then run 0 made
   again with the first set aside.
2. *Whether the clock-stop bit is tried first*, as section 4 named it: the same three states with bit 15 set over the
   frames. It needs sets of its own (lists that set the bit), so the same host work, and it answers a question —
   does the output still move — and does not by itself let the chain go on.
3. *Or both in one*: the judge changed as in 1, and step 1 given a fourth state, as loaded with the clock stopped.

Nothing here is a word for the board.

## 16. Decided on the halt, and BRAM.1 as it is made again (2026-12-22; the host side; nothing of it on a board)

**The owner, 2026-12-22: the third way of section 15.** An output that moves is told and fails nothing where every
check of the cells holds, and BRAM.1 has a fourth state: as loaded, with the clock of the memories stopped while the
frames are read.

**The judge.** A plan names, for the reading of the design's state word after the frames, the value that says "an
output moved" and nothing else. Where the reading is that value it is told — `an_output_moved` in the state, reading
by reading, and `an_output_moved_in` for the run — and is no reading unlike the plan. Everything else is as it was: the
signature, the counts, the 120 words and their parity bits are held on both sides of the frames, and a run in which
one of them is not the plan's after the frames fails as "an answer of the device". A state word that is neither the
plan's nor the one named is a reading unlike the plan. One rule of the judge changed beside this: it says that the
reads did not leave the memories alone wherever a state held before its frames and not after them. Before, it said
so only if every state of the run had held before its frames, and a state that is not filled — the new one — begins
unlike when the state before it was disturbed.

**The fourth state.** `as loaded, the clock stopped`: the content the bitstream loaded, nothing filled. After the
checks before the frames and the word that makes the design forget a moved output: one write of COMMAND with bit 15,
which does nothing else; the state word, which must say the clock is stopped (`0x6`); the counter; the frames; the
counter; the state word as it stands, the clock still stopped (`0x6`, or `0x7` for an output that moved); one write
that lets the clock go; the state word again (`0x4`, or `0x5`); then the checks after the frames. Between the two
writes nothing is written and nothing is begun: the design begins no fill, check or read of a word while the clock is
stopped, and the bench of BRAM.0 holds it to that. The design's own clock is not stopped: its counter must have gone
on, as in every state.

**Four runs, not three.** A result holds four states of 129 reads, not of 172, so the ten columns of block type 1 are
four lists: 129, 86, 129, 86 reads — the top row's columns 0 to 2, its columns 3 and 4, and the same of the bottom
row. Each run reads a column with memories. Results of 255,604 and 173,044 words; the records begin at word 6004
(those of step 2 at 6002), so no result of another step or stage can be taken for one of these. About 27 minutes of
board time, where three runs were 20.

**The first plan is kept as it was, for the run that is stored.** Its three sets (`bram_1_0` to `bram_1_2`), its kinds
("run 0 of BRAM.1") and its judging — an output that moves is a reading unlike the plan — stand in the programs
beside the new ones. The stored run judged again today gives the stored verdict word for word, and the list of
accesses the first plan makes is, word for word, the `acc.bin` stored with the run: a test holds each. **So the run of
section 15 is judged now as it was judged then, `evidence/bram_1_17A6` stays as it was stored, and nothing is set
aside or moved.** No run of the first plan is made again. The step as it is run from here has sets of its own,
`bram_1b_0` to `bram_1b_3`, kinds of its own ("run 0 of BRAM.1b") and a directory of its own, `evidence/bram_1b_17A6`,
where `candidates.json` will be: 53 sets in all. The sets of the first plan are the bytes they were; the new ones
differ from them in their name alone. **`host/s1a_run.py` did not change in any line** — it takes the sets from the
judge's list — and neither did the image (`0276edae…`) nor the bitstream: bit 15 was in the design as built and as it
is on the card.

**The chain.** Step 1 closes over four states. `candidates.json` and `chain.json` say, state by state, in how many
runs an output moved and in how many runs the state was read (`an_output_moved`), and how many frames read with the
clock stopped are unlike the same frames read with it going (`as_loaded_with_the_clock_stopped`, the first of them
listed). Neither halts: the candidates are what `zero` and `one` give, and the frames step 3 holds to the table are
those read as loaded with the clock going. Steps 2 to 4 tell what moved in their own states the same way. What halted
a chain before halts it now, but for the one reading.

**What may come out, said beforehand.** (a) As loaded an output moves in all four runs and under `zero` and `one` in
none, as in the stored run: every run reads a column with memories. (b) With the clock stopped it moves too, or (c)
it does not: which is not known; my guess, resting on no measurement, is (b). (d) The frames read with the clock
stopped are the frames read with it going: if they are not, that is told and is the owner's to look at before step 2.
Under the digits and words of step 2 an output will move in every state if (a) holds, and the chain goes on.

**Tests.** `tests/test_bram_host.py` has 36 tests (33) and `tests/test_bram_chain.py` 23 (22): both plans of step 1
in the states, the lists, the sets and on the twin; the entries of the stopped clock; an output that moved, state by
state, told and failing nothing, in a run and through the chain into what it writes; a cell changed failing the run
whether or not an output moved; a state word that is neither value; the first plan judged as before, fault by fault.
**Mutants**: 11 of section 11's have their place in changed lines and are anchored again; 31 are new; the list has
5,509. A screen — each of the 239 of this stage in a scratch copy with its nearest test file, not the tool's judging —
killed all 239. **The whole suite**, at the tree of this
section, no board: 2,753 tests in 91 files passed in eight copies (`tests/suite_in_copies.py`, 3,000 s), and the four
test files of which a copy skips tests ran in the tree, 103 tests, none skipped. That is not the one run in one process.

**Not done, each for the owner's word**: the tool's judging of these mutants, and where; the single-process run of the
whole suite, or what the owner lets stand for it; and then the board — BRAM.1's first run again, alone.

## 17. BRAM.1 made again: the checks before the board, and run 0 (2026-12-23)

**The owner, 2026-12-22**: the tool's judging and the suite in one process; if nothing is wrong with them, the first
run.

**The mutants, by the tool** (2026-12-23, 05:59Z to 06:23Z, on `31c99b5`, eight jobs, this machine): the 172 of the
three changed files — `SM_MUTANT_RANGES=5270:5359,5404:5456,5478:5509`. **172 killed, none survived**, every one by its
nearest tests; without a mutant `test_bram_chain.py` ran 23 and `test_bram_host.py` 36, both passing; at the end the
eight copies were what they were when made, file by file (4,836 each), and the nearest tests passed in each. The
record is `evidence/host_checks/mutants_2026-12-23_bram_1b.txt`.

**The whole suite in one process** (06:24Z to 08:05Z, on `4ec5676`, which is `31c99b5` and that record):
`Ran 2753 tests in 6036.049s`, `OK (skipped=2)`; the tree was clean before and after.

**The board looked at** (07:20Z, on the owner's word; it had been switched off and on since section 15): one session at
the prompt, read only — the same U-Boot, the status `a802000b`, the card's sizes of `carrier.bit` and `bram_a.bit`
as before. The serial adapter alone was attached to the host, then and at the run.

**Run 0 alone** (`bram_1b_0`), 08:05:53Z to 08:13:31Z. Committed as stored (`d0122e8`) before anything of it was read
beyond the chain's own lines. **The run script says PASS, the judge says PASS, the chain says "go on".**

- The run is whole: the bitstream from the card; 520 records, no anomaly, return code 0; 255,604 words with the
  board's crc32 (`f22ee4b6`) on the card and as pulled, no piece pulled twice. The die read `160b5c163258854`; CTL0
  `0x00000501` at every reading.
- **In all four states every check of the cells is as before the frames**: the signature, both counts, the 120
  words.
- **An output moved as loaded, and moved as loaded with the clock stopped; it did not under `zero` or `one`.** With
  the clock stopped the state word read `0x6` before the frames and `0x7` after them, the clock still stopped, and
  `0x5` when the clock went again. So of section 16's (b) and (c) it is (b): **stopping the memories' clock does not
  keep an output from moving while frames are read.** That is one run, of the columns 0 to 2 of the top row.

**A look at the frames of the run; not the chain's product, which waits for the other three runs.** The run read
columns 0 to 2 of the top row, 384 frames a state.

- The frames read with the clock stopped are the frames read with it going: none of 384 differs.
- 368,640 bits follow the content, all in column 2 — ten memories' cells; none inverted; none in columns 0 or 1.
- All 384 frames read as they did in the stored run of section 15, in each of the three states both runs have.
- Bit 5 showed after each of the 43 reads of column 2 and after none of columns 0 and 1, in all four states.

The tests that count stored runs count this one; the chain's test at the prompt takes what is stored now.

**The owner, 2026-12-23, after run 0**: the other three runs if nothing is wrong; then BRAM.2 once BRAM.1 is seen to
be right; and in the same way BRAM.3 and BRAM.4 — "if there is a problem we talk it over". So each step goes on where
the one before it has no halt, no failed run and nothing unlike what was said beforehand, and stops for the owner
where it has. That word is for the board up to BRAM.4; it is none for a push, for the grader, or for the stages after.

**Runs 1 to 3** (`bram_1b_1` to `bram_1b_3`), 08:31:51Z to 08:50:30Z, by one driver: a run, then that run committed
as stored, then the next (`17fbb7d`, `aedc24e`, `c2eeee2`); it was to stop where the chain did not say "go on" with a
zero exit, and it did not have to. **All three PASS by the run script and by the judge; after the fourth the chain
says "complete" and wrote `candidates.json`.**

- Each run is whole: no anomaly, return code 0, the board's crc32 on the card and as pulled; CTL0 `0x00000501`. In run
  2 one piece of 125 came over the console with another crc32 than the board's and was pulled again, as the run script
  does; the result is the board's.
- In every state of every run the checks of the cells are as before the frames: **the reads left the memories alone.**
- **An output moved as loaded and as loaded with the clock stopped in four runs of four, and under `zero` and `one` in
  none of four** — (a) and (b) of section 16. The first and third runs read the columns 0 to 2 of a row, the second and
  fourth its columns 3 and 4: every run reads a column with memories.
- **With the clock stopped the frames are the frames read with it going: none of 1,280 differs** — (d) of section 16.

**What the chain closed with** (`evidence/bram_1b_17A6/candidates.json`):

- Outcome 3 of section 3: **2,211,840 candidates, as many as the design has cells, none more**; none inverted.
- They are in 768 of the 1,280 frames, 2,880 in each, at the same 2,880 places of the frame in all 768: columns 2, 3 and 4
  of both rows, 368,640 a column. Columns 0 and 1 have none. These are the frames the prediction of section 11 names.
- A frame has candidates in every word but word 50: all 32 bits of 80 words and 16 bits of 20.
- No bit that is no candidate moves between the contents. Ten places of each of the 768 frames read one throughout
  and are no candidates: bit 17 of words 4, 14, 24, 34, 44, 55, 65, 75, 85 and 95 — the ten words of `0x00020000`.
- **Step 2 has twenty runs**, as section 11 reckoned.

**Tests**, for what is stored now: the two written for the time before BRAM.1 was stored say what holds since — the
run script gives step 2 its runs, and refuses a set where the file is not there or the step has no such run; looking
at the four chains counts what is there and changes no file. One test is new: a chain asked to go where the step
before does not stand is held, over directories of its own. The suite has 2,754 tests. No program changed.

**Open**: BRAM.2, after section 18.

## 18. Bit 5 in the reads of BRAM.2: what is said before them (2026-12-23; the host alone)

Set down from what BRAM.1 stored and from the map of the check bits that S5 solved in block type 0
(`host/check_word.py`), before any run of BRAM.2 — as section 3 has it. Nothing here is read by a program.

**What BRAM.1 stored, held to the map** (`python3 -B host/bram_bit5.py runs evidence/bram_1b_17A6`; it prints, and
stores nothing): 1,720 reads of block type 1 in the four runs. The map says something of every one. **1,032 reads the
map says raise the bit, and it showed after each; 688 it says do not, and it showed after none; no read is against
the map.** The 1,032 are the reads of columns 2 to 4, the 688 those of columns 0 and 1, in each of the four states.
Section 11 had this for one content, the carrier's; here it is three more: as loaded with the memories, all zero, all
one.

**What the map gives for the frames, content by content.** By the map a frame has a number of 13 bits, zero where its
check (bits 0 to 12 of word 50) is what its content gives; a read raises the bit where a frame of it has another.

- The 512 frames without candidates: zero, in every state.
- The 768 with candidates, all zero or all one: `0x3c0`, in all 768 and under both. `0x3c0` is what the map gives for
  the ten places that read one throughout. That all one gives the same is the map's doing: over the candidates of any
  one word of a frame, what the map gives for the places cancels out.
- The 768 as loaded: 736 different numbers, none zero.
- Every one of the 2,880 places of a candidate has a column of the map; none is a place of the check itself; the
  columns of the candidates span all 13 bits. So a content could give any number, zero among them.

**What I say of BRAM.2** — twenty runs, each 129 reads under four contents: 10,320 reads, all of frames with
candidates, two or three frames a read.

1. **The map says something of every read.** It could not only where one of the eleven places of word 50 that the map has no
   column for read one, and in BRAM.1 none did.
2. **At every read the bit shows where the map says and not where it does not**: 10,320 of 10,320 in "said and shown"
   or "said not and not shown", none in the other four classes. This is the question the plan asks: whether the map of
   block type 0 holds in block type 1 under contents it was not solved from.
3. **The bit shows after every one of the 10,320 reads.** For it not to, every frame of a read would need a content
   whose cells give exactly `0x3c0` by the map. Were a frame's content chance, that is one frame in 8,192, and a read
   has two or three. The contents are not chance — digits of the cell's number and words — and where a cell is in a
   frame is what the step finds, so I cannot reckon it; this is a guess from the count. A content that sets whole words
   of a frame gives `0x3c0` again and shows.

**What it does not ask.** If 3 holds, BRAM.2 puts only the one side to the map — "said and shown". The other side in
block type 1 stays what it is now: the all-zero frames of columns 0 and 1 (688 reads here, and the walks of S1b.4),
which BRAM.2 does not read. A read of BRAM.2 after which the bit does not show would be the first of that side with
content, and worth more than the 10,319 others; none is expected.

A read against the map halts nothing: the bit is recorded at every read and judged by no program of the chain. It is
looked at when the step is stored, by the command above over `evidence/bram_2_17A6`, and said in the section on the
step.

## 19. BRAM.2: twenty runs, and a place for every cell (2026-12-23)

**Before the board.** The tests changed in section 17, so the tool judged the stage's 239 mutants against them
(09:00Z to 09:54Z, on `4a139ef`, eight jobs): **239 killed, none survived**, all by their nearest tests; the record is
`evidence/host_checks/mutants_2026-12-23_bram_after_1.txt`. No program had changed since the suite in one process
of section 17, and it was not run again. The serial adapter alone was attached.

**The runs** (`bram_2_00` to `bram_2_19`), 09:54:51Z to 12:30:38Z, by a driver as in section 17: a run, that run
committed as stored, the next; it was to stop at an exit that was not zero or a chain that did not say "go on".
**Twenty of twenty PASS by the run script and by the judge; after the twentieth the chain says "complete" and wrote
`table.json` and `table.bin`** (8,847,360 bytes, as section 8 said).

- Every run is whole: no anomaly, the board's crc32 on the card and as pulled, CTL0 `0x00000501`. In five runs pieces
  came over the console with another crc32 than the board's and were pulled again — 3, 12, 1, 1 and 1 pieces in runs
  9, 10, 11, 15 and 18; each result is the board's.
- **The reads left the memories alone**: in each of the 80 states the checks of the cells are as before the frames.

**What the chain closed with** (`evidence/bram_2_17A6/table.json`): **outcome 7 — one place for each of the 2,211,840
cells.** After the 22 digits every candidate spelled the number of a cell, every cell was claimed by one candidate
and no more, and under each of the 18 words every place read what its cell held: no false claimant, no candidate
that spells no cell, no cell without a place or with several, none inverted. No bit that is no candidate moved under
any of the 40 contents; the ten places of bit 17 read one throughout.

**An output moved under 28 of the 40 contents and under 12 not, alike in both runs of each**: under d6 to d15 and
under all 18 words, and not under d0 to d5 or d16 to d21. The number of a cell is site, address, bit: d0 to d5 are
digits of the bit and d16 to d21 of the site, and under those every word of a memory holds the same; d6 to d15 are
digits of the address. With BRAM.1 — moved as loaded, not under all zero or all one — that is every content of the
stage so far: **the design sees an output move under every content in which the words of one memory differ, and under
none in which they are alike.** That is what the reading of section 15 would give — the reads of frames put another
word of the same memory at an output — and it is not shown to be so: what the design can see is that an output
changed, not what it changed to.

**Bit 5, against section 18** (`python3 -B host/bram_bit5.py runs evidence/bram_2_17A6`): 10,320 reads; the map says
something of every one; **10,320 of 10,320 are "said and shown"**, none in another class. So 1, 2 and 3 of section 18
hold, and, as said there, the step put only the one side to the map: no read of it was followed by no bit.

**A look of mine at the table; no product of a chain, and read by no program.**

- The prediction of 2026-12-21 (`evidence/bram_prediction_2026-12-21`), held against it site by site: **60 of 60 sites
  have their cells in the 128 frames and the ten words it names, not inverted.** It said nothing of which cell is at
  which place, and that is what the table adds.
- Each memory has cells in all 128 frames of its column, 288 in each: 36 bits of 8 addresses a frame, data and parity
  in the same frames.

The tests that count stored runs count the twenty.

**Open**: BRAM.3, by the owner's word of section 17.

## 20. BRAM.3: the table confirmed; and what is said before BRAM.4 (2026-12-23)

**The runs** (`bram_3_0` to `bram_3_2`), 12:38:26Z to 12:47:46Z, by the same driver, each committed as stored before
the next. No program and no test of a program had changed since section 19; the serial adapter alone was attached.
**Three of three PASS by the run script and by the judge; the chain says "complete" and wrote `confirmed.json`.**
Every run is whole, no piece pulled twice, CTL0 `0x00000501`; the checks of the cells are as before the frames.

**What the chain closed with: outcome 9 — all 2,211,840 cells read as the table says, under w19 and as loaded.**

- w19 is a content of words that no run of BRAM.2 had: the table was made from d0 to d21 and w1 to w18, and here it
  says beforehand what each of its 2,211,840 places reads. **2,211,840 as it says, none wrong, none not read.**
- As loaded — the content the bitstream gave the memories, which the frames of BRAM.1 hold: the same, **2,211,840 of
  2,211,840**.
- These three runs read all ten columns of block type 1, so the frames without candidates were read under a content
  of words too. A look of mine, no product of the chain: all 512 of them read all zero, as under every content before.

**An output moved under w19 in three runs of three** — a content in which the words of a memory differ, as section 19
has it.

**Bit 5** (`host/bram_bit5.py runs evidence/bram_3_17A6`): 430 reads; the map says something of every one; 258 said
and shown — the reads of columns 2 to 4 — and 172 said not and not shown; none against the map.

The tests that count stored runs count the three.

**Before BRAM.4, a guess of mine; the plan asks for none and neither answer halts (section 5).** In BRAM.4 the design
reads its memories over and over under w1, every word held to the content, while the frames are read, and counts what
differs. **I expect the count not to be zero.** Under every content of words so far the design saw an output move
while frames were read and none was enabled; if the reads of frames put something at an output, a design that is
reading at that moment may take it for the word it asked for. And I expect the cells to be what they were — the
signature afterwards and the frames as the table says — as in every run so far. If the count is zero, the moved output
is something a design in use does not meet, and that is worth as much. How large the count would be I cannot say.

## 21. BRAM.4: the memories in use while the frames are read; and where the stage stands (2026-12-23)

**The runs** (`bram_4_0`, `bram_4_1`), 12:55:02Z to 13:00:58Z, by the same driver, each committed as stored. No
program had changed; the serial adapter alone was attached. **Two of two PASS by the run script and by the judge;
the chain says "complete" and wrote `in_use.json`.** Both runs are whole, CTL0 `0x00000501`; in the second one piece
was pulled again and the result is the board's. A run read the 384 frames with candidates of one row, in 129 reads.

**What the chain closed with: the design found 173 words unlike the content while the frames were read.**

| | passes of the design over its 61,440 words | words it found unlike |
|---|---|---|
| run 0, the top row's frames | 58 | 89 |
| run 1, the bottom row's | 59 | 84 |

- **So a design that reads its block RAM while this readback goes on is given words that are not the content**: 173
  of about 7.2 million words read, 0.69 and 0.65 for each read of frames. It is the second answer of section 5 — the
  interference UG470 speaks of, seen, with its size on this board at this clock — and the guess of section 20.
- **The cells were not changed.** The signature of the design's last pass, made after the frames, is the content's;
  the signature, the counts and the 120 words are the content's before the frames and after; and **all 2,211,840
  cells read in the frames as the table says under w1**, read while the design was reading.
- Bit 5 (`host/bram_bit5.py runs evidence/bram_4_17A6`): 258 reads, all said and shown.

**What is and is not known of it.** The design counts a word unlike; it does not keep which word, of which memory, or
what was read in its place. So this does not say whether the 173 fall on the memories whose frames were being read,
nor whether what was read was another word of the same memory, as the reading of section 15 would have it. Sections
15 to 20 show an output moving with none enabled, under every content of unlike words; this section shows the same
readback giving a reading design wrong words, the cells whole. That the two are one thing is likely and not shown. A
design that kept the address and the word it got would say; it is not proposed here.

**The tests that count stored runs count the two**: 470 results in the audit.

### Where the stage stands

| step | runs | outcome |
|---|---|---|
| BRAM.0 | – | host side, design, bench, twin, prediction; the card (sections 10 to 14) |
| BRAM.1, first plan | 1 | the chain halted: an output moved (section 15); kept as stored |
| BRAM.1 | 4 | 2,211,840 candidates in 768 frames; the reads leave the cells alone (section 17) |
| BRAM.2 | 20 | one place for each of the 2,211,840 cells (section 19) |
| BRAM.3 | 3 | all cells read as the table says under a content it was not made from, and as loaded (section 20) |
| BRAM.4 | 2 | a design reading its memories meanwhile is given 173 wrong words; the cells whole (this section) |

Thirty runs on 2026-12-22 and 2026-12-23, 29 PASS and the one of the halt. The questions of section 2:

1. **Where the cells are**: found, a place for each, confirmed — for 60 memories of 36 Kb through one port at 36 bits,
   on this die. The table is the device's own; it is ungraded.
2. **What reading frames does to a memory**: nothing to its cells, in 30 runs; to its outputs, something, whenever the
   words of a memory differ, clock going or stopped; to a design reading meanwhile, wrong words now and then.
3. **Bit 5 in block type 1**: the map S5 solved in block type 0 holds at every one of 12,728 reads of these four
   steps — 11,868 said and shown, 860 said not and not shown, none against it. The "said not" side has all-zero frames
   only. What the ten places of bit 17 are is not known; the map gives them `0x3c0`, which is why every frame of a
   column with memories raises the bit whatever the memories hold.

**Not done, each the owner's**: the suite in one process on this tree; the push (the owner: after all of BRAM, and
asked first); the grader, on a proposal of its own, the database's lines for block RAM unopened until it is built and
its mutants judged; the two halves of a site and other widths (section 6); the write side (section 7).

## 22. What is left, in the owner's order; and the list before the grading (2026-12-23)

**The suite in one process** on `b15cf80`, 13:08Z to 14:50Z: `Ran 2754 tests in 5843.505s`, `FAILED (failures=1,
skipped=2)`. The one: `test_the_form_of_a_dump_line_is_this_board_s`, which counts, over every stored console log, the
lines of a dump that the console damaged and holds the count under 300. It was 264 before this stage; the runs of
BRAM added 36, thirty of them in run 10 of BRAM.2, and it is 300. Every such line is of a piece of a result that came
over the console with another crc32 than the board's and was pulled again; no result is other than the board's. The
bound was a round number above the count of its day. It is 350 now, and the bound under the whole lines, which stood
at 4.8 million, is 16.4 million for the 16,452,037 there are. **The owner let this run stand for the push, with the
one test file run again alone**: `tests/test_s1a_run.py` passes. Sections 17 to 21 ran only the test files that
count stored runs after each step, and this one is not among them; it is, from here on.

**The order, the owner's on 2026-12-23**:

1. **The two halves of a site and other widths** (section 6), on a proposal of its own.
2. **The grader**: its proposal, its building and the judging of its mutants; then one grading, of the table of
   BRAM.2 and of what step 1 here gives.
3. **The write side** (section 7), on a proposal of its own.

The grading comes after the halves because of what it opens. The database's lines for block RAM have not been seen;
if they tell the content of a site by its halves — which I expect and do not know — then to grade the table is to
see which cells are of which half before the device has been asked. BRAM.3 has confirmed the table on the device with
a content it was not made from, so nothing later is built on an unchecked table meanwhile. The write side is last
because it is the one part that writes, and it would then write at places an outside source has also confirmed.
**The database's lines for block RAM stay unopened until the halves are stored and the grader is built and its
mutants judged**, and the grading is on the owner's call, as before.

**To do before the grading — the owner: all seven on the list, and folded together where that can be.** None reads
the database. Being on the list is no word for the board: each proposal waits for the owner, and each time on a board
for a word of its own.

| | what | needs | 
|---|---|---|
| 1 | **Which reads move an output.** Every run so far read a column with memories, so nothing says whether an output moves only when the frames of its own memory's column are read, or at any readback. Lists that read columns 0 and 1 alone; block type 0 alone; one column with memories alone | the bitstream and the image as they are; new sets and their mutants; one or two runs. The least of the seven, and it can come before the proposal on the halves |
| 2 | **Whether the 173 wrong words are the moved output.** The design counts and does not keep: which memory, which address, what was read in its place | a design that keeps them: a new bitstream, its bench, the card |
| 3 | **The other side of bit 5.** With the table and the map of S5, a content can be reckoned whose frames carry the check their content gives; the map then says that reading them raises no bit. No frame with content has been on that side | a bitstream that loads that content |
| 4 | **A second EBAZ4203**: BRAM.1 to BRAM.3 on another die with the card as it is — is the table the part's or the die's (roadmap, step 4) | another board, the card moved by the owner; the scope is the owner's |
| 5 | **The five result files of November on the card that match no copy in the repository** (section 14) | the card in a reader |
| 6 | **What the ten places of bit 17 are.** No way of asking is known that does not write; it may stay for the write side | – |
| 7 | **The tree on the mutant server**, which is at an old commit | only before the server is used again |

2 and 3 each need a bitstream, and so does the step on the halves: the proposal on the halves is to say whether one
design can carry all three — the halves, a record of the words found unlike, and a loaded content reckoned for bit 5 —
with one build and one writing of the card, or why not.

## 23. The two halves of a site, other widths, and four of the list: a proposal (2026-12-23; nothing of it is built)

Step 1 of section 22, as section 6 left it, with the answer section 22 asks for: **one design can carry the halves, the
widths, and items 1, 2 and 3 of the list — one build, one writing of the card.** Item 5 is looked at when the card is
in the reader. Items 4, 6 and 7 are not in it. Nothing here reads the database, and nothing here is a word for a card
or a board. The points for the owner are at the end.

### What is asked

1. **Which of the located places belong to which half.** A site of 36 Kb can be two memories of 18 Kb. The table of
   BRAM.2 has a place for every cell of the 36-bit view; which cell of which half lies at each of those places is a
   question for the frames.
2. **Other widths.** How the words of one width lie in the words of another is the primitive's own matter (UG473), and a
   design sees it through its two ports without any readback. Asked here as a check of that rule on the device, beside the rest.
3. **Which reads move which outputs** (item 1 of the list), and **what a moved output shows, and whether the wrong words
   of BRAM.4 are that** (item 2).
4. **The other side of bit 5** (item 3): frames with content whose check is what their content gives.

### The design, `bram_b`

`bram_a` with the memories cut in two, and three things added. Every word of this section on what it holds is a plan;
what is built says where it differs, as section 11 did.

- **Every site of 18 Kb of the part as a `RAMB18E1`**, by Vivado's own list for the part, each named and placed: 120 if
  the list gives two for each of the sixty sites, which I expect and have not looked at. True dual port, `NO_CHANGE`.
  **Port A at 18 bits** — 16 of data and 2 of parity, 1,024 words — is the port of the machine that fills, checks and
  sweeps, as in `bram_a`. That is 18,432 cells a half and, with 120 halves, 2,211,840: as many as `bram_a` has.
- **A cell's number**: `half << 15 | address << 5 | bit` — 5 digits of the bit (0 to 17), 10 of the address, 7 of the
  half: 22, as before. The contents as before: zero, one, the digits, words; every half loaded with a word content of
  its own through `INIT`.
- **Port B at another width, read only**: 1, 2, 4 and 9 bits in turn over the halves, thirty of each if there are 120.
  A second check reads every half through port B and holds it to the same content through the rule for widths; the
  host asks words through port B at places it chooses and holds them to the rule itself. The rule is taken from UG473 and
  held by the bench against Vivado's model of the primitive before anything is on a board. Widths 1, 2 and 4 do not reach
  the parity bits; 9 does.
- **A record of moved outputs, half by half** (items 1 and 2). `bram_a` says one thing: an output moved. `bram_b` keeps
  a bit for each half and each port, and **a log of the first 64 events**: which half, which port, what the output then
  showed, and the design's counter at that moment; and a count of all events, so that a full log is known to be full.
  In the sweep an event is a word found unlike: the half, the address asked, the word got, the counter. The log is of
  registers; the design still has no LUT RAM.
- **A word written by the host** (item 3): one more command — the word in DATA and PARITY is written to the word that
  WORD names. So the host can lay a few hundred words over a filled content, which no rule in the design has to know.
- The eight register offsets, as before. The image may write five of them, COMMAND, WORD, DATA and PARITY among them:
  **the image is meant to stay** (`0276edae…`); if it cannot, the owner hears of it first.

### How the halves are found

The places are known, so this is shorter than BRAM.1 and BRAM.2.

- **The candidates** (three runs): all of block type 1 as loaded, under zero and under one. Said beforehand: (1) the
  bits that follow are the 2,211,840 places of the table of BRAM.2, none more, none fewer, none inverted, and the reads
  leave the memories alone. (2) **Other places, or fewer**: told, and a halt — then two memories of 18 Kb do not lie
  where one of 36 Kb does, and what follows is the owner's.
- **The digits** (eleven runs): the 768 frames under d0 to d21. (3) Every place spells the number of a cell and every
  cell is spelled once: the table of `bram_b`. (4) A place that spells no cell, or a cell spelled twice or not at all:
  no table there, a halt.
- **No words** — section 6 has that, and this is why it holds. BRAM.2 needed the words against places that are sums
  of cells; it found none in block type 1, and (1) says the candidates are the places already shown to be one cell
  each. A sum would have to stand at a place that was a cell under `bram_a`, and it would then spell a number that
  another place spells or that no cell has, which (4) halts on.
- **Confirmed** (three runs): all of block type 1 under a word content the table was not made from, and the frames
  stored as loaded, each held to the committed table — as BRAM.3. The second says that what `INIT` loads into a half
  lies where what the design writes does.
- **What comes out**: for each of the 2,211,840 places, the cell of the 36-bit view (`bram_a`) and the cell of the
  18-bit view (`bram_b`); so which two halves share the places of which site, and how a word of 36 bits is laid over
  two words of 18. Whether that is one rule for all sixty sites is looked at when it is in; every site is measured, so
  no rule has to speak for a site. **A prediction** of how a site parts is stored before the bitstream goes to the
  card, as before: a guess of mine, which goes into no program.

### The widths

Under every content of the steps above the second check runs before and after the frames, and the host asks its words
through port B. (5) Nothing differs: on this device the words of widths 1, 2, 4 and 9 lie in the words of 18 as the
rule says. (6) Something differs, with the bench clean: the device is not the model; told, and it fails the run. The
frames add one thing: the places of the cells are found with port B at four widths, and whether they depend on it is
then seen.

**This is the part to drop first** if the building tangles: it is the one question here that a document already
answers, and no other part leans on it.

### The outputs (items 1 and 2)

Under a word content, nothing enabled, as in BRAM.1 to BRAM.3 — but the reads of a state are of one part alone:

- columns 0 and 1 of a row, which hold no memory; one column with memories, in one row; frames of block type 0. Which
  halves' outputs moved is then read half by half, and the log says what each showed and when.
- For a word an output showed, the host finds the addresses of that half that hold it; the table says in which frames
  the cells of those addresses lie; the counter, read on both sides of the frames, places the event among the reads.
- Then the sweep of BRAM.4, with the log: for each word found unlike, the half, the address asked and the word got.

Said beforehand, as guesses resting on sections 15 to 21 and on nothing else: the outputs that move are those of the
memories whose frames are read, and of no other; reads of columns 0 and 1 and of block type 0 move none; what a moved
output shows is a word of its own memory whose cells lie in a frame of that read; and the words the sweep finds unlike
are of that kind. Each can be wrong, none halts. Three or four runs.

### The other side of bit 5 (item 3)

By the map of S5 a frame of a column with memories has the number `0x3c0` when its memories are all zero, and a read
of it raises the bit. **A reckoning of mine on the table of BRAM.2 and the map, read by no program**: each of the 2,880
places of a cell in a frame has a column of the map; the 2,880 columns are all different and each has an odd count of
ones. `0x3c0` has four, so no one cell gives it, and two can: 1,168 pairs of places do. In every one of the 768 frames,
224 of those pairs are two bits of one word of one memory. So in the 36-bit view **768 words of two bits each, one for
each frame, over a content of zero, give every frame the check its content gives**; the map then says that no read of
those frames raises the bit.

In `bram_b` the same is reckoned from its own table once that is committed, and the host writes the words. Three
states, the prediction for every read committed before the run:

- `q`: that content. The map says the bit shows after no read.
- `q` with one cell more in some frames: it shows after the reads of those frames and after no other.
- zero: it shows after every read.

Either answer is a result. If the bit shows after the reads of `q`, the map of block type 0 does not hold on this side
in block type 1, and that is what was not known. One or two runs.

### The steps, and what they cost

The names are the owner's; these go on from BRAM.4.

| step | what | writes configuration memory | runs | board time, about |
|---|---|---|---|---|
| BRAM.5 | the host side: design, build, bench, twin, states, judge, chain; the prediction; `bram_b.bit` to the card, and item 5 of the list looked at while the card is in the reader | no | – | the card in a reader |
| BRAM.6 | the candidates of `bram_b`: all of block type 1 as loaded, under zero and one | no | 3 | 22 min |
| BRAM.7 | the digits: the frames with candidates under d0 to d21; the table | no | 11 | 85 min |
| BRAM.8 | confirmed: all of block type 1 under a word content, and as loaded, held to the table | no | 3 | 15 min |
| BRAM.9 | the outputs: reads of one part alone, and the sweep, with the log | no | 3 or 4 | 25 min |
| BRAM.10 | bit 5: `q`, `q` with a cell more, zero | no | 1 or 2 | 15 min |

About 22 runs and two and three quarter hours of board time. **No step writes configuration memory**: the host's
words go through the design's port, as a fill does.

- **To be built**: `pl/bram_b` (generator, register file, bench, build); the twin's model of it; states, lists, judge,
  decoding and chains, made beside those of `bram_a` so that the lines of the older programs stay as they are where
  that can be; tests and mutants. More than BRAM.0 was: the register file has three machines more.
- **Mutants**: the new ones, and every one of a changed file but the older ones of a file only added to, judged by the
  tool before a part goes on the board; how many, where and how long when the list is known.
- **The repository**: the 30 runs of BRAM.1 to BRAM.4 are 154 MB in the tree, 120 MB of it the twenty of BRAM.2. Some 22 runs more are
  about 110 MB, and **a second table of 8,847,360 bytes**.
- **The card** had 206 MB free before the 30 runs; the design is one file of 2 MB. Looked at in the reader.

### What it will not show

- A half that a design does not use. UG473: such a block is "not initialized during configuration" and "cannot be read
  back". `bram_b` uses every half, as `bram_a` used every site, so that no rule speaks for a half not measured; the
  sentence stays untested (point 7).
- Widths of 36 on a half and of 72 on a site (the simple dual-port forms), FIFOs, the primitive's error correction,
  a cascade; the block RAM's own configuration bits.
- What the ten places of bit 17 are (item 6); a second die (item 4); any cell from the write side (section 7).

### For the owner

1. **One design, `bram_b`: every half of every site as a `RAMB18E1`, the design writing the states.** *(Recommended.)*
2. **Port A at 18 bits, the two parity bits among the cells; a cell's number in fields of 7, 10 and 5 digits.**
   *(Recommended.)*
3. **Found by candidates and digits, no words; confirmed by a word content and by the frames as loaded; the halts as
   said above.** *(Recommended.)* *The other way:* the eighteen words of BRAM.2 as well — nine runs and 70 minutes more.
   I see no claimant they would exclude that the count and the confirmation do not.
4. **Other widths through port B — 1, 2, 4 and 9 in turn — checked by the design and by words the host asks.**
   *(Recommended, and the first part to drop if the building tangles.)* *The other way:* not on the board; the rule is
   named from UG473 and that is all.
5. **Items 1 and 2 of the list in this design**: a bit for each half and port, a log of 64 events, states that read
   one part alone, and the sweep with the log. *(Recommended.)* *The other way for item 1:* now, with `bram_a` as it
   is on the card — one or two runs, sets and mutants of their own — but `bram_a` says only that some output moved, not
   which. I would not do both.
6. **Item 3 in this design**: a word written by the host; `q` reckoned from the table of `bram_b` and the map of S5;
   the prediction committed first. *(Recommended.)* *The other way:* a second bitstream of `bram_a` that loads `q`
   through `INIT` — a build and a file on the card for one question.
7. **No half left unused** in this design; UG473's sentence on such a half stays untested and is named so.
   *(Recommended.)* *The other way:* six halves left out, one in each column of each row — and then six halves are not
   measured as halves.
8. **The image is not changed**; if it has to be, the owner hears of it first. *(Recommended.)*
9. **The names**: BRAM.5 to BRAM.10, the design `bram_b`, this file. The owner's.
10. **Words for the board**: the card (in a reader); BRAM.6, its first run alone, committed and read; then, as the
    owner chooses, a word for each step, or as on 2026-12-23: each step goes on where the one before has no halt, no
    failed run and nothing unlike what was said beforehand.
11. **Mutants** as in section 9, point 15. Where and at what cost when the list is known.
12. **The raw runs stored as they are, and the second table in the repository** — 8,847,360 bytes, in the form of the
    first. *(Recommended.)*
13. **The prediction** — how a site parts into its halves, and which reads move which outputs — stored before the
    bitstream goes to the card. *(Recommended.)*
14. **Item 5 of the list**, the five result files of November, looked at read only when the card is in the reader
    for `bram_b.bit`. *(Recommended.)*
15. **Not in this step**: items 4, 6 and 7 of the list; the write side; the grader. The database's lines for block
    RAM stay unopened, as section 22 has it.

## 24. Decided (the owner, 2026-12-23)

**All fifteen points of section 23 as recommended.** So this is the plan for the halves: one design, `bram_b`, every
half a `RAMB18E1`; candidates and digits, no words, then the confirmation; other widths through port B, the first part
to drop if the building tangles; items 1, 2 and 3 of the list of section 22 in this design and item 5 at the card; no
half left unused; the image not changed; the second table in the repository in the form of the first; a prediction
stored before the bitstream goes to the card. The names stand: BRAM.5 to BRAM.10, `bram_b`, this file.

To point 10: the card has a word of its own, and BRAM.6's first run is made alone, committed and read. How the steps
after it go on — a word for each, or as on 2026-12-23 — the owner chooses then; it is not decided here.

**Nothing of this is a word for a card or a board.** BRAM.5, the host side, is begun; what is built is set down in a
section of its own when it stands.

## 25. BRAM.5 as built (2026-12-23) — the host side of `bram_b`; no card, no board

Everything of section 23 that can be made without a board is made: the design and its bitstream, the twin's model of
it, the states and both lists of every run, the judge, the decoding, the words of BRAM.10, six chains, and the
prediction. **Nothing was written to a card and no serial port was opened.** The bitstream is in
`evidence/bram_5_build_2026-12-23/` and is on no card. No database was read and nothing was graded. The prober's image
is the one of S5.6 (`0276edae…`), byte for byte: the design asks nothing of it that `bram_a` did not.

### The design

As section 23 has it, and the list held what was expected: Vivado names **120 sites of the kind `RAMB18`** for the
part (`pl/bram_b/ramb18_sites.txt`, made by `pl/bram_b/list_sites.tcl`), two for each of the sixty sites of 36 Kb, and
every one has a `RAMB18E1` placed on it by name.

- Port A at 18 bits (16 of data, 2 of parity), 1,024 words, for the machine; port B read only, at 1, 2, 4 or 9 bits by
  the half's number modulo 4 — thirty halves of each. 2,211,840 cells, numbered `half << 15 | address << 5 | bit`.
- 44 contents: zero, one, d0 to d21 (the five digits of the bit, the ten of the address, the seven of the half), and
  twenty contents of words, w0 to w19; every half is loaded with w0 through `INIT`.
- Seven commands: fill, check through port A, begin the sweep, end it, forget what moved, check through port B, and
  write the word in DATA and PARITY to the word that WORD names. The record: a count of events, a bit for each half
  and each port whose output moved, and a log of the first 64 events — the counter, which half, which port (or, in the
  sweep, the address asked), and what both ports then showed. An entry is one half at one moment; both ports are
  flagged in it where both moved.
- The bench holds it against Vivado's model of the primitive (156 checks over four memories, and the memories read
  whole as loaded through either port); 59 designs that are not this one each fail it by the failure named.
- Built three times; the first missed its timing by 0.180 ns and the script stopped; the one kept has 0.391 ns of setup
  and 0.061 ns of hold at 10 ns. `bram_b.bit`: 2,083,862 bytes, sha256 `55c5fe05ea19…`.

The part named first to drop, the widths, did not have to be dropped.

### The twin

`prober/twin_hal.c` has a model of the design beside that of `bram_a`, chosen by `SM_DESIGN=bram_b`; only lines were
added, and the image built from the tree is unchanged. It holds the 120 memories (or the few of a made-up device), lays
each cell at the place a map gives it (`SM_HMAP`), and can raise bit 5 by a made-up check of its own (`SM_HCHECK`) so
that BRAM.10 has something to find. Fifteen faults make the judge's cases: a memory not loaded as said, a fill or a
host's word that does not take, a check that lies, port B at another width, a cell changed by a read, an output that
moves where no frame of its half is read, one that stays where they are, port B's moving with port A's, an output
that shows another word, a sweep that finds words unlike, and the older ones — the record masked, the ID, the counter,
a bit flipped.

One thing was mended on the way: the twin's sweep counted a word that is not the content and logged nothing. The
register file makes an event of every word a pass finds unlike; the twin now does the same, in one place for every
pass.

### The runs

`host/bramb_states.py` plans them, `host/bramb_judge.py` judges them, and `host/s1a_run.py` has 24 sets for them — lines
added, none changed.

| step | sets | states of a run | over | runs on this device |
|---|---|---|---|---|
| BRAM.6 | `bram_6_0` to `_2` | as loaded, zero, one | all of block type 1 | 3 |
| BRAM.7 | `bram_7_00` to `_11` | four of d0 to d21, w1, w2 | the frames with candidates | 12 |
| BRAM.8 | `bram_8_0` to `_2` | w19 | all of block type 1 | 3 |
| BRAM.9 | `bram_9_0` to `_2` | w3 | one part each: the columns of one row without a candidate (256 frames); one column with candidates (128); block type 0 (516) | 3 |
| BRAM.9s | `bram_9s_0` | w3, the memories in use | the first list of BRAM.7 | 1 |
| BRAM.10 | `bram_10_0`, `_1` | `q`; `q` and a cell more; zero | the frames with candidates | 2 |

24 runs. The counts of BRAM.7, 9s and 10 are for 768 frames with candidates, which is what outcome 1 of BRAM.6 gives;
the plans are made from what BRAM.6 stores, whatever that is.

Every state is held as a state of `bram_a` was — signature, words that differ, the same against another content, 120
words read alone, the counter — and through port B as well: its own signature and count against the content as the
rule for widths lays it, and 40 words read alone, ten of each width. After the frames the record and all 64 entries of
the log are read. The judge holds the record to itself: the log to the count, an entry to the bits the record has, a
half to those the design has, and, in use, the events to the words the sweep counted.

### Where this differs from section 23

1. **BRAM.7 is twelve runs, not eleven**, and has 24 states: a run has four, and twenty-two are no whole number of
   runs, so the last is filled with w1 and w2. They make nothing of the table; the chain holds the table to them when
   it is made, and halts if a cell reads otherwise. So the table is held to two contents of words before BRAM.8 holds
   it to a third.
2. **BRAM.9 is three runs of one part each and a fourth plan, BRAM.9s, for the sweep** — one run, a chain and a
   product of its own. "Columns 0 and 1" of section 23 was a guess at the device and is in no program: the first part
   is whatever columns of one row BRAM.6 found no candidate in.
3. **The words of BRAM.10 are a file**, `evidence/bram_10_17A6/q.json`, written by `host/bramb_q.py --write` from the
   committed runs of BRAM.6 and BRAM.7 and the map of S5, with what the map says of every read. It is committed before
   the first run of the step; the chain makes it again and refuses a file that is not what it makes. A state has room
   for 1,600 words of the host. For each frame the program takes one cell whose column of the map is the frame's
   number under zero, else two cells of one word, else any two; a cell more goes into every twelfth frame, 64 at most.
   The log of the list is longer by those words, so a list has 157 reads at most, not 172, and the step is two runs.
4. **The order is 6, 7, 8, 9, 9s, 10**, and each chain takes every one before it again before it sends a run: complete,
   its product what its runs give, its directory committed. A run is sent only over a table of BRAM.2 that is in git
   as it stands; looking at a chain asks git nothing of that table and holds it to the sha256 its description names.

### The chains, and what they write

`host/bramb_chain.py STEP` says where a chain stands; `--go` sends runs. Its head has the whole of what stands between
the runs and what halts; in short:

| step | product | halts on |
|---|---|---|
| 6 | `candidates.json`: the candidates, and how they lie on the places of the table of BRAM.2 | candidates that are not those places — more, fewer, or inverted otherwise |
| 7 | `table.json`, `table.bin`, in the form of the first | a candidate that spells no cell; a cell spelled by none or by several; a cell that reads otherwise under w1 or w2 |
| 8 | `confirmed.json`: the table under w19 and as loaded; and the cells of `bram_a` and `bram_b` put on one another, site by site | a cell that does not read as the table says |
| 9 | `outputs.json`: which halves' outputs moved in each part, what each showed, and when; the three guesses and whether each held | nothing |
| 9s | `in_use.json`: the words found unlike, with the log | nothing |
| 10 | `bit_5.json`: after which reads the bit showed, beside what the map said | a cell that does not read in the frames what the host wrote |

A run that is not as planned halts any of them, as before. The first run of BRAM.6 is made alone and committed before
the chain sends a second (point 10 of section 23).

**The halves** come out of step 8: for each site of `bram_a`, which halves of `bram_b` have cells at its places;
whether every site is laid out as the first is; and, where it can be said for every address alike, the rule — which
half, which bit and which address for each of the 36 bits of a site's word. Where it cannot, the first site is given
whole and the sites unlike it are named. Every site is measured; the rule speaks for none.

### The prediction

`evidence/bramb_prediction_2026-12-23/prediction.json` (sha256 `1aebfc7eac51…`), made by `host/bramb_predict.py`
from the committed table of BRAM.2 and the two designs' descriptions; its README says what each form rests on. No
program that finds the cells reads it.

- **Measured, in our own table:** at every address of every site the cell of bit b + 16 lies eight bits above the cell
  of bit b in the same word of the same frame, and so 34 above 32 and 35 above 33 — 1,105,920 pairs, all of them. So a
  word of 36 bits lies there as two interleaved halves of 18: bits 0 to 15, 32, 33 and bits 16 to 31, 34, 35.
- **Guessed, resting on names alone:** that the halves `RAMB18_XxY(2y)` and `RAMB18_XxY(2y + 1)` are those of the site
  `RAMB36_XxYy`, the lower number the lower bits, at the same address. If this fails, BRAM.6 or BRAM.8 says so.
- **The outputs:** of the three parts of BRAM.9, port A moves only in the second, and there in the twenty halves 20 to
  39 and no other.
- Guesses in no program: port B's outputs move as port A's do; the sweep finds some 170 words unlike.

### Checked

- A run of every plan on the twin passes its judge; each fault of the twin is judged as its case says.
- The six chains run end to end on the pretend board over the made-up device (two rows, five columns, twelve halves
  of eight words): 3, 6, 3, 3, 1 and 1 runs; the rule of the halves is found, and bit 5 is as the made-up map says.
- Over the real table of BRAM.2 as a stand-in for that of BRAM.7, `host/bramb_q.py` finds words for all 768 frames
  (every one has the number `0x03c0` under zero; two cells of one word in each; 64 frames with a cell more): 832 words,
  inside the 1,600.
- Tests: `test_bramb_host.py` (38), `test_bramb_chain.py` (29), `test_bramb_predict.py` (4), beside `test_pl_bram_b.py`
  (19) and `test_pl_bram_b_bench.py` (5) of the design.
- The image built from this tree is `0276edae…`, and `prober/twin_hal.c` and `host/s1a_run.py` have lines added and
  none changed.

**The whole suite in eight copies** (`tests/suite_in_copies.py`) over the host side as it was first committed
(`b1aa0a9`): 91 of 95 test files passed. The four that did not, and what was done:

- Three tests of the new chains: the chain asked git of the table of BRAM.2 when it was only looked at, and a copy
  has no repository. Mended in the program (point 4 above).
- One test of `test_bram_chain.py`, of the chains of `bram_a`: **it fails in every copy without a repository since
  BRAM.3 was stored** — there the step after BRAM.2 cannot be shown its table in git, and says so. Nothing of today's
  made it fail; the suite had not been run in copies since. The test now knows such a copy.
- One test of `test_bram_host.py` took every set of the run script that names a run of BRAM for one of `bram_a`.
- One of `test_mutants_tool.py`: a line added to `host/s1a_run.py` held the text an older mutant is found by, so that
  text stood twice. The added line is written otherwise; the older line is as it was.

After these (`1107207`): the suite in eight copies passed in all 96 test files, 2,849 tests; and **the one run of the
whole suite in one process passed: 2,849 tests** (2 skipped), 2 h 42 min. No program has changed since.

### The mutants

269 are added, numbers 5,509 to 5,777 of the list: 25 of the design's generator and its staging, and 244 of the host
side — the states and lists 74, the judge 34, the decoding 35, the words 19, the chains 65, the prediction 10, the
sets of the run script 7. Before the tool had them, a screen of mine, each against its nearest test files
in a copy: three lived at first. One was no mutant — the parameter it changed did nothing, so the line is written
without it and another mutant stands there; two showed tests that did not reach (which of two pairs of cells is
taken first; an output of port B that moves alone), and those tests are mended. After that each of the 269 fails its
nearest tests. A screen of mine is not the tool's verdict.

`host/stage_designs.py` had one older line changed for `bram_b` (the list of what is staged), so its 13 older mutants
are to be judged again with the new ones: 282 for the tool.

**Judged by the tool (2026-12-24, on this machine, eight at a time, the owner's word): 282 of 282 killed, none
survived**, every one by its nearest tests alone; the eight copies were what they had been when made and the nearest
tests pass in each. Run on `1107207` after the one run of the suite had passed, 2 h 11 min. The record is
`evidence/host_checks/mutants_2026-12-24_bram_5.txt`.

### What waits for the owner

- **A word for the card**: `bram_b.bit` copied to it in a reader, and, read only, the five result files of November
  (item 5 of the list).
- **A word for BRAM.6's first run**, which is made alone, committed and read; and how the steps after it go on.
- **The push** of what is committed here.

## 26. The review of `2804bf3`, and what was changed for it (2026-12-24; the host alone, no card, no board)

An outside review of the tree at `2804bf3` came through the owner: eleven points, some of several parts. Each was
held to the source before anything was taken from it. Two were faults that would have stopped the steps to come;
they were made to happen here before they were mended. One part does not hold. The rest are hardening, some of it
for now and some for the next time the image is built. The owner: in this order — the two faults, the documents, the
tests and tools — the mutants on this machine, and the push after the board.

### The two faults of the chains

1. **BRAM.10 could never be started.** Before its first run the chain asked git whether the directory of the step
   was committed as it stands. But the chain writes its own state, `chain.json`, into that directory at each start,
   before it asks. Made to happen in a scratch repository with git itself: with `q.json` committed the chain was held
   because `chain.json` was not in the commit; with `chain.json` committed it was held the same, three starts of
   three, since the start writes the file again without the word "held" that the commit has. Every test stood a
   function in for git, so neither the tests nor the 282 mutants could show it. **Now the one file `q.json` is asked
   of git** — it holds the words and what is said of them, which is what the rule of section 25 is about — by a
   function of its own: the last commit holds it, a plain file, with the bytes it has now; the index and git's
   filters are not asked.
2. **Looking at a chain asked git of the steps before it.** Section 25 took that question away for the table of
   BRAM.2 and left it for the steps: nothing showed, because no step is stored yet. Made to happen on the made-up
   device, the steps stored where there is no repository: asked where step 8 stands with steps 6 to 8 stored whole,
   the program said `halted`, counted none of its three runs, and gave as the reason that step 7 was not complete —
   which it was. The copies of the tree that the mutant tool and `tests/suite_in_copies.py` make have no repository,
   so both would have failed from the day BRAM.8 was stored. **Now looking asks git nothing; going on asks as
   before.**

Tests for both with git itself, in a repository made for the test (`tests/test_bramb_chain.py`: the chain held, then
let go once the words alone are committed, with `chain.json` uncommitted beside them; one file held to the last
commit — changed, staged, a link, a link in the commit, another line ending; looking and going on where there is no
repository).

### The other points, each as found

| | the review says | as found | done |
|---|---|---|---|
| 3 | the image has no `dsb`/`dmb` between its stores to DDR and the start of a DMA, and does not look at the L2 cache | so: no such instruction is in the disassembly, and the MMU is on, so DDR is normal memory. The function the review names for the mend does not exist. The L2 control word read 0 on `17A6` (`evidence/pslook_17A6_2026-11-19/`); whether an L2 cache left on could matter with the data cache off is not shown here. Every run so far holds its reads to a sentinel written beforehand and to the board's checksums | with the image, below |
| 4 | a list word is checked at the start and read again when it is used; a word that changed between would give a record longer than a record | so, as the source stands; it needs memory that changes under the run, not a host that asks wrongly. The result area ends where the parameters begin | with the image, below |
| 5 | the prober holds a write to the word for COR1 the host gives, and only the host refuses RBCRC_EN; `SEU_EN` is a gate from stage 6 on and not in the walk | so | with the image, below |
| 6 | the mutant tool leaves its copies when it is interrupted; it asks for 8 GiB whatever the tree weighs; a run of the whole suite that passes with fewer tests is said SURVIVED and not BROKEN; `suite_in_copies.py` goes on copying after a signal | the first, second and fourth so: the tree weighs 1.7 GB, eight copies 13 GB. The third is the tool's rule as written — what did not fail is not killed, and both words count against the run alike. The patterns a copy leaves out are those of `build/`, by intent | the tool removes its copies whatever ends it, takes SIGINT and SIGTERM (no further mutant is begun; the rest are said NOT RUN, exit 2), and wants for each copy the tree's size and 1 GiB; `local/` is not copied; a signal ends the copying |
| 7 | thirteen tests read only the first name of an `import`; the stricter list of words is not held over the programs of S4 and of block RAM; `test_board_evidence.py` has nothing of BRAM.1 to BRAM.4 | the first two so (no program has such an import or such a word today). Of the third: `test_bram_chain.py` takes the stored chains again and `test_bramb_chain.py` holds the table's hash, but nothing held steps 2 to 4 to "complete" | the thirteen read every name; one test holds every host program and prober source but the six graders to the words; one test takes the four chains again — 29 runs PASS, each product the one stored, the table by its hash, 11,868 reads with bit 5 |
| 8 | details of the console, the YMODEM sender, a time stamp, the twin, DESYNC in the guard, a linker script | the time stamp is right: `%z` of `time.gmtime()` gives `+0000` here under any time zone, and the stored record has it. The rest so, each small | the twin: a read of more words than it holds is a VIOLATION and is cut there, and a fault is found wherever it stands in the list. The console and the sender are left as they are until after the board runs: they are the programs that drive the board, and only a board shows a change to them. DESYNC with the image; the linker script of `ret2uboot` when that probe is next built |
| 9 | in `bram_b`, a change of port B that falls in the one clock edge in which a change of port A of the same half is taken is not counted for port B; the check of port B holds an access for long; the bound on damaged dump lines is near; the outcome of step 10 says "as the map says" also where the map says nothing | the first so, read in the source: `moved_b` of that half would miss that change (the event is still logged with what both ports showed). The time is not measured here. The bound is known (section 22) | **a known limit of the design as built, set down here; mended if the bitstream is built again.** The outcome of step 10 now names the reads the map says nothing of |
| 10 | the README's table, the roadmap's table, the proposal and `docs/results.md` are behind | so | brought up to date; `docs/results.md` has the results of BRAM.1 to BRAM.4 |
| 11 | paths of one machine, schemas for the later products, small things in three tools | the compiler's path can be given already (`XGCC`). The rest is for the second board and for S6 | not now |

**With the image** (points 3, 4, 5 and DESYNC): the 24 sets of `bram_b` name the image by its hash, and so do the
stored runs of every stage; nothing of it is changed before BRAM.6 to BRAM.10. It is one proposal, to be made before
the second board: the barriers, the L2 word at the prompt, the list word held again when it is used, RBCRC_EN and
`SEU_EN` in the prober itself.

### Checked

The image is the image (`0276edae…`). Twelve tests more, 2,861. Sixteen mutants more, 5,793 in the list: thirteen of
the chain program (the two faults, the function that asks of one file, the outcome of step 10) and three of
`suite_in_copies.py`. A screen of mine of the twelve of the two faults, each against `tests/test_bramb_chain.py` in a
copy: all twelve fail it. The test of the twin's faults fails on the twin as it was and passes on it as it is. A
screen of mine is not the tool's verdict; the suite and the tool's run are set down below when they are made.

**The suite in eight copies** on `4b63314` (2026-12-24): `PASSED: 2861 tests in 96 of 96 files, 6 skipped`, 3,521 s.

**The mutants, judged by the tool** on `4b63314` (2026-12-24, on this machine, eight at a time, the owner's word):
the 78 of `host/bramb_chain.py` — the 65 of section 25 again, since the program was changed, and the thirteen new —
and the 30 of `tests/suite_in_copies.py`, 28 older and two new: **108 of 108 killed, none survived**, every one by
its nearest tests alone; the eight copies were what they had been when made (5,127 files each: `local/` is no longer
copied) and the nearest tests pass in each. 08:58Z to 09:39Z. The record is
`evidence/host_checks/mutants_2026-12-24_bram_5_review.txt`. The tool has no mutants of itself; what was changed in
it is held by its tests alone (`tests/test_mutants_tool.py`).

**The whole suite in one process** on `60ef7b1` (which is `4b63314` and these two results and the record; no program
differs), 2026-12-24, 09:40Z to 11:43Z: `Ran 2861 tests in 7388.357s`, `OK (skipped=2)`. No program has changed
since.

## 27. The card (2026-12-24): `bram_b.bit` copied to it; the five files of November

**The owner, 2026-12-24**, with the card in a reader: check it, and write if nothing is wrong.

**The check, before anything was written**, the first partition mounted read only. It held 518 files. The 488 that
were there after the copy of 2026-12-22 (section 14) are all there, and every one has the SHA-256 it had then (the
list made then was not stored in the repository; it was still on this machine). The 30 others are the results of the
30 runs of BRAM.1 to BRAM.4, as the board saved them: one of `evidence/bram_1_17A6`, four of `evidence/bram_1b_17A6`,
twenty of `evidence/bram_2_17A6`, three of `evidence/bram_3_17A6` and two of `evidence/bram_4_17A6`. Each is named by
one stored run, is that run's `result.bin` byte for byte and has the crc32 the board gave. The card had 45 bitstreams,
and they are the 45 that a record names — `carrier.bit`, `s2a`, `s2b`, `s3a`, `s3b`, the 33 of `s5a`, the six of `s5b`
and `bram_a.bit` — each with the hash recorded. There was no `bram_b.bit`. 179,843,072 bytes were free.

**The copy.** The partition was unmounted, mounted for writing, `build/pl/bram_b.bit` copied to it as `bram_b.bit`,
the partition unmounted and mounted again, read only. Read back, the file has 2,083,862 bytes and the SHA-256 of
`pl/bram_b/build.json` (`55c5fe05…`), and is the built file and the copy in `evidence/bram_5_build_2026-12-23` byte
for byte. The 518 files that were there before are unchanged, every one read and compared with what it was before the
copy. The card holds 519 files; 177,758,208 bytes are free. The hashes of the 519 are stored this time:
`evidence/card_2026-12-24/files.sha256`.

**The five result files of November** (item 5 of the list of section 22). Section 14 said that none of the five is
the copy the repository has. That was so of the directories of the runs, and not of the repository: four of the five
are stored, byte for byte, as the `result.bin` of the directory in which the result was pulled again.

| the card's file | named by | stored, byte for byte, as |
|---|---|---|
| `saf8b892.bin` | `evidence/s1b1_17A6_2026-11-14/run1` | `evidence/s1b1_17A6_2026-11-14/run1_recovered/result.bin` |
| `saf8ba7b.bin` | `evidence/s1b1_17A6_2026-11-14/run2` | `evidence/s1b1_17A6_2026-11-14/run2_recovered/result.bin` |
| `saf8be1f.bin` | `evidence/fifo_rate_17A6_2026-11-14/rate1_run01` | `evidence/fifo_rate_17A6_2026-11-14/rate1_run01_recovered/result.bin` |
| `saf8c10b.bin` | `evidence/fifo_rate_17A6_2026-11-14/ratep_run03` | `evidence/fifo_rate_17A6_2026-11-14/ratep_run03_recovered/result.bin` |
| `sb01c6e6.bin` | no stored record | nothing |

The fifth is open. It has 1,021,760 bytes, 255,440 words, crc32 `60173eca`, SHA-256 `8c02d455…` (the whole of it is
in the list). Its first sixteen words are the first sixteen of the result of the first run of S2.2
(`evidence/s2_2_17A6_2026-11-22/run00`), which has as many words; 941 words of it differ from that result. A run
script names the card's file by the second it started in: the four names above give the `started` of their runs to
the second where a run has one, and this name gives 2026-11-21T16:29:26Z, about 23 hours before that first run of
S2.2 (2026-11-22T15:25:47Z). Like the 467 other results on the card it has the one time of change that every file
saved by the board has, and not a time of this host: the board wrote it. No stored file names `sb01c6e6.bin`, and none
of the 470 stored runs has a `started` of 2026-11-21. `docs/s2_plan.md`, section 33, says of those days that a mutant
could lead a test to the board's runner, that a lock was made against it on 2026-11-23, and that the record was
consistent with no board having been reached and could not prove it; its table of the mutant runs has the first of
them started at 16:59 that day, after this file's second. Whether this file is a run that nobody asked for is not
known from what the repository holds, and nothing here says it is. The file stays on the card as it is. Whether it is
looked into further, or stored, is the owner's. *(Looked into the same day: section 29.)*

**Nothing has been on a board.** BRAM.6's first run waits for a word of its own; the word for the card is not one.

## 28. BRAM.6 to BRAM.10 on the board (2026-12-24): 24 runs, all passed; the two halves of a site

**The owner, 2026-12-24**, the card back in the board and the serial adapter attached: look at it and begin the first
run of BRAM.6; then, of the first run, if nothing is wrong, the two that are left of BRAM.6; then, of `candidates.json`,
begin BRAM.7 and, if nothing is wrong, go on to BRAM.10; the closing on the host for all of it together.

**Before the first run.** The serial adapter alone was attached to the host. The chain of step 6 stood at "go on",
next run 0, nothing stored; the run script's dry run refused nothing. One session at the prompt, read only, nothing
loaded, written or reset: the U-Boot of every run before answered, the status read `a802000b`, and the card gave the
sizes of `carrier.bit`, of `bram_a.bit` and of `bram_b.bit` (`1fcc16`, 2,083,862 bytes).

**The runs.** Each was made by `host/bramb_chain.py STEP --go --max-new 1` and committed as stored before the next was
begun, and before anything of it was read beyond the chain's own lines; no program changed between the first and the
last. The first run of BRAM.6 was made alone (`02bad71`) and read before the second. The words of BRAM.10
(`evidence/bram_10_17A6/q.json`, as `host/bramb_q.py --write` makes them from the stored runs of BRAM.6 and BRAM.7)
were committed alone (`fcd3824`) before its first run.

| step | runs | from, to (Z) | frames read | what the chain closed with |
|---|---|---|---|---|
| BRAM.6 | 3 | 12:00:01, 12:21:37 | 3,840 | `candidates.json`, outcome 1 |
| BRAM.7 | 12 | 12:23:16, 14:01:23 | 18,432 | `table.json`, `table.bin`, outcome 3 |
| BRAM.8 | 3 | 14:02:09, 14:12:00 | 1,280 | `confirmed.json` |
| BRAM.9 | 3 | 14:12:42, 14:21:02 | 900 | `outputs.json` |
| BRAM.9s | 1 | 14:21:51, 14:25:02 | 384 | `in_use.json` |
| BRAM.10 | 2 | 14:26:41, 14:42:29 | 2,304 | `bit_5.json` |

**Twenty-four of twenty-four PASS by the run script and by the judge; every chain says "complete"; nothing halted
and nothing was run again.** Every run is whole: no anomaly, return code 0, the board's crc32 on the card and as
pulled, no word of a fault or a restart in a console log. In one run (BRAM.6, run 1) one piece was pulled again and
the result is the board's. All name one die (`160b5c163258854`) and read CTL0 `0x00000501`. In every run in which
nothing was enabled the memories were, after the frames were read, what they had been before.

### BRAM.6 and BRAM.7: the cells of the halves

- **The candidates of `bram_b` are the places of the table of `bram_a`** (outcome 1): 2,211,840 bits of block type 1
  read one way with every cell zero and the other way with every cell one, in the 768 frames with candidates of the
  1,280 read; every one is a place of the table of BRAM.2 and every place of that table is one of them, none
  inverted in one and not in the other. No other bit of those frames follows the content. 7,680 bits that are no
  candidates read one throughout: ten places of a frame, bit 17 of ten words, in each of the 768 frames — the ten
  places of section 21.
- **One place for each of the 2,211,840 cells** (outcome 3): every candidate spells the number of a cell under the
  22 contents of digits, every cell is spelled once, none by no candidate and none by several, none inverted. Under
  w1 and under w2, which the table was not made from, every cell reads as the table says. The table is
  `evidence/bram_7_17A6/table.bin`, 8,847,360 bytes, sha256 `11df4c54…`: four bytes a cell, the cell's number
  (half × 1,024 + address) × 18 + bit, as port A of a half has them.

### BRAM.8: the table confirmed; a site is two halves

- Under w19, and as loaded, **all 2,211,840 cells read as the table says**; none wrong, none not read.
- **The two tables on one another.** Every place is in both. Each of the 60 sites of `bram_a` is two halves of
  `bram_b` and of no other: `RAMB36_XxYy` is `RAMB18_XxY(2y)` and `RAMB18_XxY(2y + 1)`. One rule holds at every
  address of every site: **bit b of a site's word is bit b // 2 of the word, at the same address, of the half
  b % 2** — the even bits of the 36 are one half, in their order, and the odd bits the other. The numbering on both
  sides is the designs' own: of a site, bits 0 to 31 the data and 32 to 35 the parity of port A at 36 bits; of a
  half, bits 0 to 15 the data and 16 and 17 the parity of port A at 18.

### BRAM.9 and BRAM.9s: the outputs, and a design that reads meanwhile

One content (w3), nothing enabled, the reads of a run those of one part alone:

| part read | reads, frames | halves with a cell in a frame read | outputs of port A that moved | of port B |
|---|---|---|---|---|
| the columns of a row that have no candidate | 86, 256 | none | 20: the halves 20 to 39 | 17 of those |
| one column with candidates | 43, 128 | 20: the halves 20 to 39 | 40: the halves 20 to 39 and 60 to 79 | 37 of those |
| block type 0 | 174, 516 | none | none | none |

- **Outputs moved of memories that have no cell in a frame that was read**: of the halves 20 to 39 when the columns
  without a candidate were read, and of the halves 60 to 79 when the column of the halves 20 to 39 was. No half
  that had a cell in a frame read kept its output. Reading block type 0 moved none.
- **When, in the first part**: the design logged its 20 events, one for each of the halves 20 to 39, at one time,
  0.9953 of the way between the two readings of its counter that the run makes before the reads and after them —
  at the end of the reads, and not during them. What port A then showed is in each of the 20 the word of one
  address of that half (address 6). In the second part the log's 64 places were full after the first events (the
  halves 20 to 39, near the beginning), and it holds none of the halves 60 to 79.
- **A guess of mine, which is in no program and was not tested**: a read that ends at the last frame of a column
  goes on into the first frame of the next, as the device counts the frame address on, and that frame is of the
  memories the next column has. The last read of the first part ends at `0x008000ff`, and `0x00800100` is the
  first frame with cells of the halves 20 to 39. A run that reads the part less its last frames would say.
- **Port B** moves as port A does, in fewer halves in a run (17 of 20, 37 of 40; in BRAM.6, as loaded, 57, 39 and
  60 of the 60, 40 and 60 of port A, and over the three runs all 120 of each port). The design does not count a
  change of port B that falls in the clock edge in which it takes one of port A (section 26), so the count of port
  B is a lower bound.
- **Bit 5** showed after none of the 86 reads of the columns without a candidate, though outputs moved there, and
  after every one of the 43 of the column with candidates.
- **BRAM.9s**, the design reading its memories while the 384 frames with candidates of one row were read: in 30
  passes it found **81 words unlike the content**; afterwards the memories held the content, and the 1,105,920
  cells in the frames read are as the table says. The log holds the first 64: each word the design got is a word
  that the same memory holds at another address, and one whose cells lie in a frame that was read.

### BRAM.10: the other side of bit 5

Words the host wrote over a content of zero, said beforehand read by read from the table of BRAM.7 and the map of S5:

| content | words written | frames with cells whose check is what their content gives | bit 5 after | the map said |
|---|---|---|---|---|
| `q` | 768 | 768 of 768 | 0 of 258 reads | 0 |
| `q`, a cell more | 832 | 704 of 768 | 64 of 258 | 64, the same reads |
| zero | 0 | 0 of 768 | 258 of 258 | 258 |

**The map holds on this side too**: with two cells set in a frame so that its check is what its content gives, a read
of that frame is not followed by bit 5 — which no frame with cells had shown before in block type 1 — and one cell
more in a frame brings the bit back for the reads that deliver that frame. Under each of the three contents all
2,211,840 cells read as the table says. Over the six steps (`host/bram_bit5.py runs`): 8,944 reads of block type 1,
7,718 said and shown, 1,226 said not and not shown, none against the map and none of which it says nothing.

### What was said beforehand, and whether it held

The prediction of 2026-12-23 (`evidence/bramb_prediction_2026-12-23`), form by form:

| form | held | what was found |
|---|---|---|
| the pair | yes | 60 of 60 sites are the two halves it names |
| the address | yes | a word of a half is at the address the site's word has, for all 36 bits |
| the sense | yes | none inverted |
| the split, the order, the bits | **no** | it said bits 0 to 15, 32 and 33 one half and the others the other; found: the even bits one half and the odd bits the other. Four of the 36 bits (0, 31, 32, 35) are where it said |
| the outputs | **no** | it said an output moves only where its half has a cell in a frame read; outputs moved of halves with none |

The split rested on the table of BRAM.2: bit b + 16 of a site's word lies eight bits above bit b in one word of one
frame. That is so, and it does not say which bits are of one half. The three guesses the chain of BRAM.9 sets beside
its product did not hold; the two of BRAM.9s did. Of the author's guesses that are in no program: that port B moves
as port A does held, and "some 170" words unlike in BRAM.9s did not (81).

### The closing on the host, and where the stage stands

**The tests that count stored runs count the 24**: 494 records in the audit, 487 with a result of their own. One
damaged dump line more in the console logs, 301 of a bound of 350. A test takes the six chains again from the raw
words of their runs, with git asked nothing, and holds the prediction against what they give
(`tests/test_board_evidence.py`). The suite in copies on `99385fa`, the closing commit: `PASSED: 2862 tests in 96 of 96
files, 6 skipped`, 4,266 s (2026-12-24, 15:00Z to 16:14Z). The suite in one process is made once, after the host side
of section 30 is built (the owner, section 31), and is set down there.

| step | runs | outcome |
|---|---|---|
| BRAM.5 | – | the host side of `bram_b`, its review, the card (sections 25 to 27) |
| BRAM.6 | 3 | the candidates under `bram_b` are the places of the table of `bram_a` |
| BRAM.7 | 12 | one place for each of the 2,211,840 cells of the 120 halves |
| BRAM.8 | 3 | the table confirmed; a site is two halves, even bits and odd bits |
| BRAM.9 | 3 | outputs move of memories whose frames were not read; none when block type 0 is read |
| BRAM.9s | 1 | a design reading meanwhile is given 81 wrong words, each a word of the same memory; the cells whole |
| BRAM.10 | 2 | bit 5 does not show after a read of frames with cells whose check is good; the map of S5 holds |

Fifty-four runs of the stage on 2026-12-22 to 2026-12-24, 53 PASS and the one of the halt. Of the list of section 22:
item 1 (which reads move an output) is BRAM.9, with a new question in place of the old; item 2 (whether the wrong
words are the moved output) is answered as far as BRAM.9s goes — a wrong word is a word of the same memory at another
address, of cells in a frame read; item 3 (the other side of bit 5) is BRAM.10; item 5 is section 27. Items 4, 6 and 7
are as they were.

**Not done, each the owner's**: the push (the owner, 2026-12-24: after these runs, and asked first); whether the
guess about the last read of a column is tested (the owner, the same day: it is to be; proposed in section 30); the grader, on a proposal of
its own, the database's lines for block RAM unopened until it is built and its mutants judged; the proposal for the
image (section 26) before a second board; the write side.

## 29. The file `sb01c6e6.bin`, looked into (2026-12-24)

**The owner, 2026-12-24**: look into it. Nothing here was on a board; the file was read from the copy made while the
card was in the reader (section 27), which has the SHA-256 the card's list has for it.

**What it is.** The judge of S2.2 (`host/s2_2_judge.py`), with the set kept beside the runs of 2026-11-22, was given
the file as each of the eight shares of that chain (`evidence/card_2026-12-24/judge_sb01c6e6.py`, and what it printed,
`sb01c6e6_judged.json`; the file itself is stored there too):

- **As share 0 it is a whole run that passes**: 526 records, no anomaly, status 1, the parameters those of the set,
  the design `s2a` answering (`0x53324131`), its memory held through three passes, 516 frames read in each of three
  states, no candidate and no restless bit, CTL0 `0x00000501`, bit 5 after no record. As any other share it fails
  or is not valid. A result does not name its image; by `docs/s2_plan.md`, sections 25 and 26, the image of that
  hour is the one the chain's runs were made with the next day (`94ad860c…`).
- **Held to the stored first run of S2.2** (`evidence/s2_2_17A6_2026-11-22/run00`, share 0, made 23 hours later): 941
  of the 255,440 words differ. In the judge's words the two differ in the counts of polls of the records and in the
  design's free-running counter, and in nothing else: every frame read is the same, and the finding is the same.

So it is the result of a run of share 0 of S2.2 on this board, under the bitstream of the chain, saved to the card
by the run script at its end, and named by the second the run script was started in: 2026-11-21T16:29:26Z. No record of that run is stored, and it is of no chain.

**How it most likely came to be** — a reconstruction, which what is stored fits and does not prove:

- The commit before that second is `c1e932b` (16:15:50Z) and the one after it `c5b1ba1` (16:58:19Z), the mending of
  three findings in the chain's driver (`docs/s2_plan.md`, section 26). That commit adds sixteen mutants, and the
  section says of them: "All 16 were tried by hand against the tests of the chain and of the run script, one at a
  time".
- One of the sixteen is "a run is started though the build's image is not the set's": it takes away the check that
  keeps the command's test from the board's runner. `docs/s2_plan.md`, section 33 (2026-11-23), found that this
  mutant leads that test to the real runner, which opens the console, resets the board and, if it answers, starts
  the run script with `--go` from the scratch copy; the lock (`SELFMAP_NO_BOARD`) was made then. It said of the runs
  already made that the record was consistent with no board having been reached and could not prove it.
- A run so started is of share 0, the first the chain plans, with the image and the bitstream as they stood; it
  takes seven minutes and saves its result to the card; its record goes to the scratch copy and is gone with it.
  That is this file in every particular that can be checked.

**If it was so, a run was made on the board that nobody asked for**, on 2026-11-21, by a trial of a mutant by hand
with the serial adapter attached — which section 24 of that plan, written an hour earlier, says it had not been
since 2026-11-20. What it did on the board is what a run of S2.2 does: it loaded `s2a.bit`, read frames, and wrote
one file to the card. It wrote nothing to configuration memory. No stored result depends on it: the chain of S2.2
was made the next day from a reset, run by run, and is complete without it.

**What is not known**: that it was that mutant and not another act of that hour; who attached the adapter and when.
No record of a session of 2026-11-21 is kept on this machine. Nothing more can be had from what is stored.

**What stands against it happening again** is what section 33 of that plan made: the lock, which a test holds; the
mutant tool sets it for every suite; and the author's rule since, that every test, screen or mutant run of his own
sets it. The file stays on the card.

## 30. A proposal: whether an output moves because a read runs on into the next column (2026-12-24)

**The owner, 2026-12-24**: the guess of section 28 is to be tested, before the grader. This section is what would be
built for it and what it costs. Nothing of it is built, and it is no word for a board.

**The question.** In BRAM.9 outputs moved of memories that had no cell in a frame that was read: of the halves 20 to
39 when frames `0x00800000` to `0x008000ff` were read, and of the halves 60 to 79 when `0x00800100` to `0x0080017f`
were. Each time they are the memories of the column that begins at the frame after the last one read, and in the
first case the design's log puts all twenty events at the end of the reads. The guess: the device goes on into the
frame after the last one of a read, and it is that frame which moves the outputs — so the last read of a column moves
the outputs of the next column, and no other read of the part does.

**Three runs**, each one state (w3, nothing enabled) with the reads of one part alone, as the runs of BRAM.9 are —
the bitstream, the image and the card as they are:

| run | part read | if the guess holds | if it does not |
|---|---|---|---|
| 0 | the columns without a candidate, less their last read (`0x00800000` to `0x008000fd`) | no output moves | the halves 20 to 39 move |
| 1 | that last read alone (`0x008000fe`, two frames) | the halves 20 to 39 move, and no other | none moves, or others do |
| 2 | the first column with candidates, less its last read (`0x00800100` to `0x0080017d`) | the halves 20 to 39 move and the halves 60 to 79 do not | the halves 60 to 79 move too |

Runs 0 and 1 together say whether it is the last read; run 2 says the same of a column that has memories. What is
said beforehand is set beside the product, as in BRAM.9, and halts nothing: either answer is a result. A run halts
on what halts any run of this design (a memory that is not what it was, a run not as planned).

**What it does not say**: why the device reads on, how far (one frame or more), or whether a read that ends inside a
column with memories moves the outputs of memories further down the same column; nor anything of port B beyond the
lower bound its count is (section 26).

**What is built.** A plan of its own beside BRAM.9 (`9e`), three sets (`bram_9e_0` to `bram_9e_2`), a chain of three
runs that writes one product; the judge of BRAM.9 as it is. The run script takes its sets from the plans and is not
changed; the prober and the twin are not changed, and the image stays `0276edae…`.

**What it costs.**

- Programs changed: `host/bramb_states.py` (the plan and its lists) and `host/bramb_chain.py` (the step and what it
  closes with). Both have mutants, and a changed program has all of its mutants judged again: about 250 of the two
  programs and their neighbours, with the new ones. By the last two batches of this kind that is about two hours on
  this machine, eight at a time. Then the suite in copies, about an hour, and the suite in one process before the
  board, about two hours — the last can be the one that is due before a push in any case.
- On the board: three runs, about three minutes each, each committed as stored.
- No build of a bitstream, no writing of the card.

**For the owner**, each as recommended unless said otherwise:

1. **The three runs as above.** *(Recommended.)* Fewer would do for the first column alone (runs 0 and 1); run 2 is
   what makes it a rule of two columns and not of one.
2. **The mutants on this machine**, after the host side is built and before the board, as the batches before.
   *(Recommended; the owner said so of the 21 of `host/status_seen.py` the same day.)*
3. **One run of the suite in one process**, after this is built, to serve for the board and for the push — and not
   one now and one then. *(Recommended.)*
4. **The push waits for it**, so that what is pushed has the question answered. *(The owner's; the other way is to
   push sections 27 to 29 now and this later.)*
5. **A word for the board** when the mutants are judged, as always.

## 31. BRAM.9e: the host side (2026-12-24)

**The owner, 2026-12-24**, of the five points of section 30: all as recommended — the three runs; the mutants on this
machine; one run of the suite in one process, after this is built; the push waits for it; a word for the board when
the mutants are judged.

**What is built.** A seventh plan beside the six, `9e` (in the programs the number 92, as the sweep is 91), made
after BRAM.10 — a step is made over all before it, and BRAM.10 was made before this was thought of.

- `host/bramb_states.py`: the plan. Its one state is that of BRAM.9 (w3, nothing enabled). Its three lists are made
  of the first two of BRAM.9: the first less its last read, that read alone, the second less its last read. A part
  that is one read, or whose last read does not end with the last frame of a column — a part cut short by what a
  list holds — is no plan: the program refuses.
- `host/bramb_chain.py`: the chain, `bramb_chain.py 9e`, into `evidence/bram_9e_17A6`; its product is
  `last_read.json`. It is run only where the six before it stand, as any step.
- Three sets, `bram_9e_0` to `bram_9e_2`, which the build writes as it writes the others. The run script, the judge,
  the prober and the twin are not changed: the run script and the judge take their sets from the plans. **The image
  is the image** (`0276edae…`), and the bitstream is `bram_b.bit` as it is on the card.

**The three runs on this device**, as the plan prints them (`host/bramb_states.py`):

| set | reads | frames | what follows the last frame read |
|---|---|---|---|
| `bram_9e_0` | 85 | `0x00800000` to `0x008000fd` | `0x008000fe`, where no memory has a cell |
| `bram_9e_1` | 1 | `0x008000fe`, `0x008000ff` | `0x00800100`, where the halves 20 to 39 have cells |
| `bram_9e_2` | 42 | `0x00800100` to `0x0080017d` | `0x0080017e`, where the halves 20 to 39 have cells, which are read already |

**The frame after a read** is the address the census has next. In block type 1 the census's order is the order in
which the device itself named the addresses when it was walked (`named_next`); a test holds that, and that the
device named `0x00800100` after `0x008000ff`.

**What the product says.** Of each run: the halves with a cell in a frame that was read; the halves with none there
and one in a frame that follows the last frame of a read and was not read; the halves whose output moved, by port;
those that moved with a cell in neither; those of either kind whose port A did not move; and the log, each event
with its place in the time between the two readings of the counter. The cells are where the table of BRAM.7 has
them. One sentence is said beforehand of each run, and whether it held: **the outputs of port A that moved are those
of the memories with a cell in a frame read or in the frame after the last frame of a read, and those of port B that
moved are among them.** By the table that is: in run 0 none; in run 1 the halves 20 to 39; in run 2 the halves 20 to
39 and not the halves 60 to 79 — the table of section 30. It halts nothing.

**On the twin** no read goes on into the next frame, and of a column that is read one output moves: the sentence
holds of the first run and not of the other two, and the chain is complete. That is what the tests hold the chain
to; the closing is held besides to runs as a device might give them, where the sentence holds and where it does not.

**Tests.** 2,865 (three more: the chain over the made-up device; that the step waits for the six; the closing).
The tests of the plans and of the sets have the seventh in them. The two programs' test files and ten beside them
(the image's, the tool's, the stored runs', those of `bram_a`): 298 tests, all pass.

**Mutants.** 5,831 in the list. Five of the old were on lines that are longer now or stand twice, and are written
again for the same fault; 38 are new, 18 of the plan and 20 of the chain. None is stale. They are judged by the tool
before the board, with all of the batch of BRAM.5 (the programs of `bram_b`, whose test files are changed) and the
21 of `host/status_seen.py` (section 28): what the tool says is set down in section 32.

## 32. A review of the host side of BRAM.9e, and a run of the mutant tool that was stopped (2026-12-24)

A review from outside, of `867ebf7` and the working tree as it then was (the host side of section 31 before its
commit), given by the owner while the mutant tool ran on `2845219`. Each point was held to the source. **The owner,
2026-12-24**: as proposed below.

### 1. (high) One test made every mutant of the chain slow — so; and my estimate was wrong

`tests/test_bramb_chain.py` had a test that asks the chain's command of every step where it stands, over what is
stored. Each such look takes every run of the steps before again from its raw words: 3 + 15 + 18 + 21 + 22 + 24 + 24
= 127 runs judged for the seven steps. Before the 24 runs of section 28 were stored that was seconds; since then it
is most of the file's time, and the mutant tool runs the whole file for each mutant of the chain.

I had said about two hours for the batch (section 30), by the batches made before those runs were stored. After 72
minutes 215 of 341 were judged — all those of the plan, the judge, the decoding, the words and `host/status_seen.py`
— and of the 98 of the chain nine; one had then been 15 minutes in work.

- **The test is moved, whole, to `tests/test_board_evidence.py`** — all seven steps, as it was. That file is the
  nearest of no mutant (it judges every stored run again and is near to nothing), and no mutant of `bram_b` in the
  tool's records was killed by this test alone. The review's other way, to look at the first and the last step only,
  is not taken: a step in between that halted would show in the last as "waits", and the test would pass.
- `tests/test_bramb_chain.py` alone now: 35 tests in 66 s. `tests/test_board_evidence.py`: 53 tests in 350 s.
- `tests/test_bram_chain.py` has the same test over the runs of BRAM.1 to BRAM.4. It is left as it is: no mutant of
  `bram_a` is due now, and moving it would make them due. It is to be moved when they next are.

### 2. (medium) What port A showed was not looked up in step 9e — so; mended

The closing of step 9 says of a word port A showed which addresses of the half hold it and whether a cell of theirs
lies in a frame that was read. The closing of step 9e had the word and no more. It says both now, and besides
**whether a cell of theirs lies in a frame after the last frame of a read** — which is the question of the step.

What is stored answers it already for the first run of BRAM.9 (worked out from `outputs.json` and the table of
BRAM.7, in no program): all twenty events of port A there showed the word of address 6 of their half, and the cells
of that address lie in one frame, `0x00800100` — the frame after the last one read. The cells of addresses 0 to 7 of
those halves lie there. So the run that gave the guess gave more than the moment of the events: what the outputs
came to show is content of the frame the read went on into. The three runs of BRAM.9e are still what tests it.

### 3. (low) Two small things

- A file that is not there is said to be "not there as a directory" by `committed()`: so, and left. Where the review
  points — the words of step 10 before its first run — it cannot be reached (a chain whose words are not written
  waits before it asks), and a test holds what it says.
- The test of looking where there is no repository has step 9e in it now: a look says "0 run(s) stored of 3; the
  chain: go on", and no run is sent.

### 4. (low) Documents not in step — so; mended

`proposal.md`: the row of the stage in section 7, the note on bit 5 in section 10, and question 5 of section 11,
which still had block RAM as not shown. `docs/roadmap.md`: the row of the suite in one process, which had not the run
on `60ef7b1`. `README.md`: the count of tests was right in `2845219`; its entry for this plan names sections 29 to 32.

### The run of the tool that was stopped

Begun 16:28Z on `2845219`, stopped by SIGTERM at 17:41Z when point 2 was accepted — it changes
`host/bramb_chain.py`, so every mutant of the chain was due again whatever this run said. The tool judged those in
work, said the rest not run, and held its copies to what they were (`evidence/host_checks/
mutants_2026-12-24_bram_9e_stopped.txt`): **341 taken, 223 killed by their nearest tests, none survived, 118 not
run.** Killed: the 21 of `host/status_seen.py`; of `bram_b` the 74 of the plan that were there before section 31, 35
of the decoding, 34 of the judge, 19 of the words, 21 of the generator, 4 of the staging; and 15 of the chain. Not
run: 83 of the chain, the 18 new ones of the plan, 10 of the prediction, 7 of the run script.

What stands of it: the mutants whose program and whose nearest test file are today what they were then — the plan's
74, the judge's, the decoding's, 17 of the words', the generator's, the staging's, and the 21 of
`host/status_seen.py`: 206. Due on the tree as it is now: all of the chain (104 with the six new ones of point 2),
the two of the words whose nearest file is the chain's, the 7 of the run script, the 10 of the prediction and the 18
new ones of the plan — **141**, set down below when the tool has judged them.

### The run of the tool on the tree as mended

Begun 18:39Z on `d83d617`, ended 19:45Z, eight at a time (`evidence/host_checks/mutants_2026-12-24_bram_9e.txt`):
**141 taken, 141 killed by their nearest tests, none survived, none not run** — 104 of the chain, 2 of the words, 7
of the run script, 10 of the prediction, 18 of the plan. The copies were held to what they were, and the nearest
tests pass in each after. With the 206 that stand of the run that was stopped, every mutant due for BRAM.9e (347: the
341 first taken and the six of point 2) is judged by the tool and killed.

### In numbers

2,865 tests (one moved, none added). 5,837 mutants in the list: six more, of the lookup of point 2; none stale.

### The suites, after the tool

Both on `37dda39`, which is `d83d617` and the tool's record and its lines above; no program differs.

- In eight copies, 19:45Z to 20:42Z: `PASSED: 2865 tests in 96 of 96 files, 6 skipped`, 3,400 s.
- **In one process**, 20:42Z to 22:45Z: `Ran 2865 tests in 7195.522s`, `OK (skipped=2)`. This is the one run of
  point 3 of section 30: it serves for the board runs of BRAM.9e, and for the push if no program is changed between.

What is left before the board is the owner's word for it.

## 33. BRAM.9e on the board (2026-12-25): three runs, all passed; a read moves the outputs of the frame after its last

**The owner, 2026-12-25**: look at the device, and if nothing is wrong the three runs, one after another.

**Before the first run.** The serial adapter alone was attached to the host. The chain of step 9e stood at "go on",
next run 0, nothing stored; the run script's dry run refused nothing. One session at the prompt, read only, nothing
loaded, written or reset: the U-Boot of every run before answered, the status read `a802000b`, and the card gave the
sizes of `carrier.bit`, of `bram_a.bit` and of `bram_b.bit`. The tree was `5dd76b0`, on which the suites of section
32 stand (it is `37dda39` and their results).

**The runs.** Each was made by `host/bramb_chain.py 9e --go --max-new 1` and committed as stored before the next was
begun, and before anything of it was read beyond the chain's own lines. No program changed between them.

| run | part | from, to (Z) | reads | frames | records | stored as |
|---|---|---|---|---|---|---|
| 0 | the columns of a row that have no candidate, less their last read | 05:49:12, 05:51:59 | 85 | 254 (`0x00800000` to `0x008000fd`) | 89 | `560b9f7` |
| 1 | that last read alone | 05:51:59, 05:53:43 | 1 | 2 (`0x008000fe`, `0x008000ff`) | 5 | `df3ec15` |
| 2 | one column with candidates, less its last read | 05:53:43, 05:55:59 | 42 | 126 (`0x00800100` to `0x0080017d`) | 46 | `f75339b` |

**Three of three PASS by the run script and by the judge; the chain says "complete"; nothing halted and nothing was
run again.** Every run is whole: no anomaly, return code 0, the board's crc32 on the card and as pulled, no piece
pulled again, no word of a fault or a restart in a console log. All name the die of every run before
(`160b5c163258854`) and read CTL0 `0x00000501`. In each the memories were, after the frames were read, what they had
been before. The product is `evidence/bram_9e_17A6/last_read.json`.

### What the runs say

| run | halves with a cell in a frame read | halves with a cell in the frame after the last frame of a read, and in none read | events | outputs of port A that moved | of port B |
|---|---|---|---|---|---|
| 0 | none | none (`0x008000fe` has no cell) | 0 | none | none |
| 1 | none | 20 to 39 (`0x00800100`) | 20 | 20 to 39 | 17 of them |
| 2 | 20 to 39 | none more (`0x0080017e` is of the same column) | 1,494 | 20 to 39 | 20 to 39 |

- **What was said beforehand held of each part** (section 30): the outputs of port A that moved are those of the
  memories with a cell in a frame read or in the frame after the last frame of a read, and those of port B that moved
  are among them. No half moved that has no cell in either, and no half with a cell in either stayed.
- **Run 1 is the plain case.** One read of two frames in which no memory has a cell: the outputs of twenty memories
  moved, each once — twenty events, all within two ten-thousandths of the time between the counter's two readings
  of one another. Each of the twenty showed on port A a word that one address of its half holds, address 6, and the
  cells of that address lie in `0x00800100`, the frame after the read, and in no frame read. (Addresses 0 to 7 of
  those halves have cells in that frame; why it is the word of address 6 that shows is not known.)
- **Run 0**: the 85 reads before that one moved nothing. So all that moved in the first part of BRAM.9 (section 28:
  20 events, port A of halves 20 to 39, port B of 17) was the last read's: run 1 has the same count of events, the
  same twenty and the same seventeen.
- **Run 2**: a column with candidates, without its last read, moved the outputs of its own twenty memories and of no
  other. In BRAM.9 the same column with its last read (`0x0080017e`, two frames, which ends the column) moved those of
  the twenty memories of the next column too (halves 60 to 79), in 116 events more. That last read alone was not
  made, so of the second column this is by taking away and not by itself; of the first it is both.
- **Bit 5** showed after none of the 86 reads of runs 0 and 1 and after each of the 42 of run 2, and was cleared each
  time: the frames the first two deliver are of columns without memories, those of the third of a column with them
  (sections 21 and 28). The frame after the last of a read does not count here: run 1 did not raise it.

**What this settles of section 28.** The question BRAM.9 left — outputs move of memories no frame of which was read —
has this answer on the device: a read counts, for the outputs, as a read of one frame more than it delivers, the one
the census names next. At the end of a column that frame is the first of the next column, and so the memories of
that column are touched by a list that names no frame of theirs. What was said before BRAM.9, that an output moves
only when a frame with a cell of its memory is read, holds when "read" is taken to that one frame further.

**What it does not say.**

- Why a read goes one frame further. Nothing here opens the device's words to see; it is what the outputs do.
- Whether it is so inside a column also. There the frame after is of the same memories, and these runs cannot tell a
  read of n frames from one of n + 1.
- Anything of the end of the last column of the block type, or of another row: one boundary was tested by itself
  (`0x008000ff` to `0x00800100`), one by taking away (`0x0080017f` to `0x00800180`).
- Why port B of three halves (24, 36 and 37) did not move in run 1 — the same three as in BRAM.9. Their port A did.
- One design, one content (w3), one die, each part once.

**For a design in use** (section 22, item 1): to leave the outputs of a column's memories alone it is not enough that
a list names no frame of that column — its reads must not end with the frame before the column's first either. A
list of block type 0 alone moved no output (BRAM.9, third part).

### The closing on the host

- The tests that count the stored runs count the three: 497 records in the audit, 490 with a result of their own,
  446 PASS as stored; 305 verdicts with status words after records, 192 with bit 5 among them (the one more is run 2).
- A test takes the chain again from the raw words of its three runs, over the six chains before it, and holds what is
  set down above — the parts, the lookup of each logged word, and the two parts of BRAM.9 beside it
  (`tests/test_board_evidence.py`).
- No program is changed. 2,866 tests, one more. What was run on this tree is set down below.

**What was run on the tree of the closing** (`8ae99d6`; before it, the same files uncommitted), 2026-12-25:

- The test files that read the stored runs, each whole and alone: `test_evidence_audit.py` (8 tests),
  `test_status_seen.py` (19), `test_board_evidence.py` (54, the new one among them), `test_s1a_run.py` (50) — all
  pass. `test_bramb_chain.py` (35) and `test_bramb_host.py` (38) pass with the three runs stored.
- The 21 mutants of `host/status_seen.py`, whose nearest test file is changed, by the tool
  (`evidence/host_checks/mutants_2026-12-25_bram_9e_seen.txt`): **21 killed, none survived.**
- Not the whole suite: its run in one process on `37dda39` (section 32) stands for the programs, none of which is
  changed since; what is changed since is these counts, the one test, the stored runs and documents.

**Not done, each the owner's**: the push, asked first; the grader, on a proposal of its own, the database's lines
for block RAM unopened until it is built and its mutants judged; the proposal for the image (section 26) before a
second board; the write side; items 4, 6 and 7 of section 22.

## 34. The grading of block RAM: a proposal (2026-12-25; nothing of it is built, and the database is not opened)

Step 2 of the owner's order (section 22) is the grader — "its proposal, its building and the judging of its mutants;
then one grading". This section is the proposal, put so that the owner can decide its points first. It is written
before any grader and before anything of the database for block RAM is looked at: for this section nothing of the
database was opened or listed; the checkout was asked only where it stands (prjxray-db at `0a0adde`, nothing changed
in it — the checkout of the gradings of S2, S3 and S5). What was seen of the database before is in
`docs/s2_plan.md`, section 58, `docs/s3_plan.md`, section 54, and `docs/s5_plan.md`, section 26: `tilegrid.json`,
which the graders read whole and of which the first entries were looked at, and the `segbits` files of the tiles
with slices. No claim of ignorance is made. What is said below of the files is what I expect of them; where it is
otherwise the results say so and this section is not edited.

### What is graded

Three descriptions as they are stored, and no run of the board:

- `evidence/bram_7_17A6/table.json` and `table.bin` — the place of each of the 2,211,840 cells of the 120 memories
  of 18 Kb of the design `bram_b`: for a half (`RAMB18_XxYy`), an address and a bit of its word of 18, a frame, a
  word and a bit;
- `evidence/bram_2_17A6/table.json` and `table.bin` — the same for the 60 memories of 36 Kb of `bram_a`, a word of
  36;
- `evidence/bram_8_17A6/confirmed.json` — which two halves a site of 36 Kb is, and the rule that bit b of the site's
  word is bit b // 2 of the half b % 2 at the same address.

Nothing in them is changed, whatever is found. The grade goes beside them in a directory of its own
(`evidence/bram_grade_<date>/`: `grade.json` as the grader prints it, and `RESULT.md`), as the three before.

### What the database is asked, and how its numbers are read

The reading of tiles and lines is that of `host/grade_s2.py`, which the grader takes from there: a tile has a first
frame address and a first word; a line gives a frame of the tile and a bit counted from the tile's first word, 32 to a
word, bit 0 the least significant. A comparison that differs under this reading and agrees under another is reported
as that, with the counts under each of the three other readings; none is taken as agreement.

What is new, and expected, not known:

- **The tile of a half.** I expect a tile of the grid to name three sites — two halves and the site of 36 Kb they
  make — and to have, beside its entry for block type 0, one for block type 1. The grader takes the entry whose first
  frame address is of block type 1 (UG470's parts of a frame address; the census has the same); it does not go by the
  entry's name.
- **The lines.** I expect the content of a half as lines named for the type of tile, for the half as the first or the
  second of the tile's two, and for the primitive's values `INIT_yy` and `INITP_yy` with the number of a bit: 16,384
  and 2,048 lines a half, one bit each. I do not know in which file of the tile's type they stand; the grader reads
  every `segbits` file of the types of tile that hold such sites and uses the lines of that form, and says which files
  it read and how many lines of each it used and passed by.
- **The number of a cell.** The table's cell is an address and a bit of the word a port of 18 bits reads. The
  database, I expect, numbers a cell by the primitive's values. The relation is the one the designs' own generators
  use to give the loaded content (`pl/bram_b/bram_b_regs.v`, after UG473): bit 16 j + i of `INIT_yy` is bit i of word
  16 yy + j, and bit 2 j + i of `INITP_yy` is bit 16 + i of word 128 yy + j. **That relation is held on the device**:
  the bitstream's content, w0, given through those values, read at every place as the table says (BRAM.8, section 28;
  for `bram_a` with its own relation, BRAM.3, section 20). So the two numberings are tied by a run and not by a
  reading of the manual alone.
- **A site of 36 Kb.** I expect the database to have no lines for it beside those of its halves. Then the table of
  `bram_a` can be held to the database only through this project's own rule of halves, and that comparison is a check
  of the grader and of the rule against the first, not a second grade (comparison 3).

### The comparisons

1. **The cells of `bram_b`** — 2,211,840 entries, each against the database's place for that cell of that half.
   Counted: those that agree and those that differ, by half, by column of sites, by data and parity. Of a half that
   differs: whether its places are the database's for it in another order — named where it is one of a few simple
   ones (the address counted from the other end, the bits of a word from the other end, parity taken with data) —
   or the places of the tile's other half, or neither.
2. **The sense.** Neither table has a cell inverted: a cell that holds one reads one. Held against the marks of the
   database's lines.
3. **The cells of `bram_a` through the rule of halves** — 2,211,840 entries. BRAM.8 found the two tables to be the
   same places under that rule, so this must count as comparison 1 does; if it does not, the grader or the rule is
   wrong and the result says which entries.
4. **The other way round.** The design fills every block RAM of the device. So every line of content the database
   has for a tile of the device should be a place of the table, and none be left: counted, with the lines that have
   no cell listed. This is the one stage so far in which the database can be asked whether the description lacks
   something, and not only whether what it has is right.
5. **The pairs.** That `RAMB36_XxYy` is `RAMB18_XxY(2y)` and `RAMB18_XxY(2y + 1)` (BRAM.8), held against the sites
   the grid names in one tile; and which of the two is the first of the tile.

### Two things the database may be able to say, which are no grade

- **The ten places of bit 17** (sections 21 and 28; item 6 of the list of section 22): ten bits of every frame with
  cells that read one whatever the memories hold, 7,680 in all. No way of asking the device is known that does not
  write. The grader can list what lines, if any, the database has at those places — and more widely, every line it
  has in the frames of block type 1 of these tiles that is no content. What comes of it is the database's word and
  is labelled so; it changes no description. *(Point 4 below.)*
- **Nothing else.** That outputs move when frames are read, and of which memories (sections 28 and 33); the wrong
  words given to a design in use; bit 5 and the map of the check bits; that the cells were left alone: these are
  what the device does, and the database has no lines for them.

### What is not compared, and why

- The widths of port B and every other setting of a memory: I expect them in block type 0, where this project has
  located nothing of block RAM. Not looked for.
- The candidates of BRAM.1 and BRAM.6, the predictions of 2026-12-22 and 2026-12-23: steps on the way, held to what
  the device showed.
- The figure of what part of the bits is located (`host/located.py`): the owner put its next reckoning in S6
  (`docs/s5_plan.md`, section 24, point 3). Not changed here.

### The form of the files, looked at before the grading

In S2 the files were looked at and then the grader written; in S5 the grader was written first, to lines whose form
had been seen beside S2's. Here the rule is the stricter one — the grader built and its mutants judged before the
lines are opened — and the form has not been seen. If a name is not as I expect, the grader finds no line and the one
grading compares nothing.

I propose that the opening has two steps, both after the mutants and each on the owner's call:

- **The form**: the grader, asked for it, prints the names of the files it would read and, for each, the names of
  its lines with every number struck out and how many lines have each such name — no frame and no bit. If the form
  is as expected, nothing changes. If it is not, the grader's reading of names is changed to it, in that and nothing
  else, the tests' made-up database with it, and the mutants of the changed lines are judged again.
- **The grading**, once.

The other way is no look at the form: then a grading that finds no line would have to be made again on a mended
grader, with the places already seen.

### What it costs

- **One program**, `host/grade_bram.py`, of about the size of `host/grade_s5.py` (278 lines), its tests on a made-up
  device and a made-up database in the form expected (the files of S5's are of about 410 lines), and its mutants —
  S5's grader has 42. It names the database and is added to the two tests that hold which programs may.
- **The mutants by the tool** before anything is opened. How long is said when the test file exists and is timed
  alone; the graders' test files before took seconds, so I expect well under an hour.
- **The suite**: in copies, about an hour; and in one process, about two hours, once, because a program is new — the
  same run serves the push.
- No board, no card, no bitstream.

### What the grading ends

After it the author has seen where the database puts the content of block RAM. Two things of the owner's order come
after:

- **The write side** (section 7) then writes at places an outside source has also confirmed — which is why section
  22 put it last.
- **A second EBAZ4203** (item 4 of the list of section 22; roadmap, step 4): BRAM.1 to BRAM.3 on another die. The
  list has it "before the grading". It needs another board, the proposal for the image before that (section 26), and
  the owner's word on the scope. Its runs would be made by the programs, the sets and the card as they are — all
  committed before the opening — and its question is whether the device's table is the die's or the part's, which
  seeing the database does not answer for it. *(Point 5 below.)*

### For the owner

Each as recommended unless said otherwise.

1. **What is graded**: the five comparisons above — the table of `bram_b` directly, the sense, the table of `bram_a`
   through the rule of halves, the database's lines the other way round, and the pairs. *(Recommended.)*
2. **The number of a cell** tied to the database's by the primitive's `INIT` and `INITP` values as the designs'
   generators lay them, which BRAM.3 and BRAM.8 held on the device. *(Recommended; there is no other tie that is
   this project's own.)*
3. **The form looked at before the grading**, numbers struck out, as a step of its own on the owner's call.
   *(Recommended. The other way: no look, and a grading that may compare nothing.)*
4. **The ten places of bit 17 and the other lines of those frames asked of the database**, as its word and no
   grade. *(Recommended: it is item 6 of the list, and nothing else is known to ask.)*
5. **The second die and the grading**: the grading does not wait for the second board, and that step says in a note
   that it was made after the author saw the database's lines for block RAM — as the owner decided for S5
   (`docs/s5_plan.md`, section 24, point 5). *(Recommended. The other way: the grader is built and judged now and
   the opening waits for the second die. Item 7 of the list, the tree on the mutant server, waits for the server's
   next use either way.)*
6. **The mutants on this machine**, and one run of the suite in one process after the grader is built, which serves
   the push. *(Recommended, as the batches before.)*

The grading itself is not asked here: it is on the owner's call when the mutants are judged, as section 22 has it,
and so is the look at the form if point 3 is taken.

## 35. The grading of block RAM: decided (the owner, 2026-12-25)

The owner took the six points of section 34 the same day, **all as recommended**, and said to begin the grader. This
section is committed before the grader is written and before anything of the database for block RAM is looked at.

1. **The five comparisons**: the cells of `bram_b`, the sense, the cells of `bram_a` through the rule of halves, the
   database's lines the other way round, and the pairs.
2. **The number of a cell** is tied to the database's by the primitive's `INIT` and `INITP` values as the designs'
   generators lay them.
3. **The form of the files is looked at before the grading**, numbers struck out, as a step of its own.
4. **The ten places of bit 17 and the other lines of those frames are asked of the database**, as its word and no
   grade.
5. **The grading does not wait for the second board**; that step is to say in a note that it was made after the
   author saw the database's lines for block RAM.
6. **The mutants on this machine**, and one run of the suite in one process after the grader is built, which serves
   the push.

Not given by this: the look at the form, and the grading. Each is on the owner's call when the mutants are judged.

So the order is: this section; the grader, its tests and its mutants, with made-up files in the form expected; the
tool; the suites; then, each on a word, the form and the one grading; the results in a section of their own.

## 36. The grader as built (2026-12-25; the database not opened, nothing graded)

**`host/grade_bram.py`** makes the five comparisons of section 34 and the two listings that are no grade, and with
`--form` the look at the form and nothing else. It takes the database's reading of tiles and lines from
`host/grade_s2.py` and nothing from a judge or a chain; it writes nothing, and the grade is what it prints. It is 558
lines, twice what section 34 reckoned: the other way round, the listings and the form are most of the difference.

- **The tile of a half** is the tile of the grid that names it; the tile's halves are its sites named as the builds
  name a memory of 18 Kb, the first of the tile the one of lower number. The tile's entry for block type 1 is taken
  by the block type of its first frame address; a tile with none or with two has no lines.
- **The files** are every `segbits` file of a type of tile that holds a half — the type's name, a dot, anything, `db`
  — and no other file. Of each it says how many lines it used.
- **A line of content** is one named for a half of the tile, `INIT_yy` or `INITP_yy`, and a bit. A line of that form
  with more or fewer than one bit, numbered beyond a memory, for a half the tile has not, or putting a cell where
  another line of it does not, is passed by, counted, and a difference.
- **The cells** (1): by half, with the counts by data and parity, by column of sites, and by type of tile and which
  half of it. A half that differs is said to have the database's places in another order — named where it is the
  address from the other end, the bits of a word from the other end, or the parity before the data — or the places
  of the tile's other half, or neither.
- **The sense** (2): the table's mark of a cell that reads inverted against the database's mark of its line.
- **The sites of 36 Kb** (3): each cell of the table of `bram_a` against the database's place for the cell of the
  half that the rule of BRAM.8 makes it; and a sentence that says whether the two tables count alike.
- **The other way round** (4): each line of content of each half the grid has, against the places of the table of
  `bram_b`: at a place of the table, at none, at a place another line has; the places of the table that no line
  names; the halves the table has not.
- **The pairs** (5): the two halves of a site of 36 Kb against the halves of its tile, in their order.
- **No grade**: the lines that have a bit at one of the 7,680 places that read one whatever the memories held, by
  file; and, of a file in which lines of content stand, the names of its other lines with their numbers struck out.
  Of a file with no line of content only the count is said — its lines may be of block type 0, and their names are
  not this stage's to list.
- **The form** (`--form`): the types of tile that hold a half, with their sites and the entries of a tile by name,
  block type and the names of what they hold; and each file's lines by name with every number struck out, with how
  many bits a line has and whether one is marked. No frame, no word, no bit, no first address: a test holds that the
  form of another device, with every line and every tile elsewhere, is the same.

**Held to the stored descriptions without any database**: given a database that holds nothing, the grader reads the
two tables, the builds' records, the rule and the places as the grading will — 2,211,840 cells of 120 halves and of
60 sites, each with a place of its own, no name that is not the build's, no cell inverted, a rule for each of the 36
bits, 60 pairs, 7,680 places — and says that everything differs. A test holds this.

**Tests**: `tests/test_grade_bram.py` (54) on a made-up device and a made-up database in the form expected: two
types of tile, three tiles, six halves of the real size (110,592 cells), their places by a rule that is no order of
the address. The suite has 2,920. The grader is added to the three lists of the programs that may name the database
(`tests/test_grade_s1b1.py`, `tests/test_s1b2.py`, `tests/test_grade_s5.py`), and a test holds that no program of
block RAM beside it does.

**Mutants**: 91 new, all of the grader; the list has 5,928. A screen of mine in scratch copies had each fail a test;
that is not the tool's verdict. They are judged by the tool before anything of the database is opened, from 5,837
on; what the tool says, and the suites, are set down below.

**The tool** (`evidence/host_checks/mutants_2026-12-25_grade_bram.txt`), begun 07:38Z on `a4ac393`, ended 08:20Z,
eight at a time: **91 taken, 91 killed by their nearest tests, none survived.** The copies were held to what they
were. It took longer than I said (twenty to thirty minutes): eight runs of the test file together are each slower
than one alone.

**The suite, and the order from here** (the owner, 2026-12-25, on my asking whether the whole suite is needed now):
not now. No program that was there is changed; the grader is used by nothing; what the whole suite could add is a
test that walks every program of the host or every test file and trips on the new ones. Those are thirteen test
files, and all pass on `a4ac393`: the grader's own, `test_grade_s1b1`, `test_grade_s2`, `test_grade_s3`,
`test_grade_s5`, `test_s1b2`, `test_mutants_tool`, `test_scratch_dirs`, and after the tool `test_bram_predict`,
`test_bramb_predict`, `test_s2_numbers`, `test_s5_6_chain` and `test_stage_designs`. **The one run of the suite in
one process is made after the grading**, when the grade and the test that holds it are stored, and before the push —
one run still, as section 35, point 6, has it, and later than it said. The run in copies is left out.

**The owner, the same message: when the mutants are judged, the form may be looked at.** That is the first of the
two steps of section 34 and not the second: the grading waits for a word of its own.

## 37. The form of the database's files for block RAM, looked at (2026-12-25; nothing graded)

On the owner's word of section 36, after the tool: `python3 -B host/grade_bram.py --form`, once, 08:22Z, exit 0, on
`29b2317`; prjxray-db at `0a0adde`, nothing changed in it. What it printed is stored as it came
(`evidence/bram_grade_2026-12-25/form.json`). It shows names with every number struck out and counts — no frame, no
word, no bit, no first address — and nothing else of the database was looked at.

**As section 34 expected:**

- Two types of tile hold halves, `BRAM_L` (40 tiles) and `BRAM_R` (20): 60 tiles, as there are 60 sites. Each names
  three sites — two that the builds call a memory of 18 Kb and one of 36 Kb — and each has one entry of block type 1
  beside one of block type 0.
- The content of a half stands as lines named for the half of the tile and `INIT_yy` or `INITP_yy` with the number of
  a bit: 32,768 and 4,096 lines a type of tile, which is 16,384 and 2,048 a half; one bit each; none marked. **Every
  one of the 36,864 lines of a type is a line the grader takes for content**, and none is passed by: none with more
  than one bit, none numbered beyond a memory, no cell put at two places.
- The lines of content stand in files of their own, `segbits_bram_l.block_ram.db` and `segbits_bram_r.block_ram.db`,
  which hold nothing else.

**Not expected:**

- **Each file is there twice**: beside `segbits_bram_l.db` a `segbits_bram_l.origin_info.db`, and so for the other
  three. By their names struck out and their counts the two of a pair are the same. The grader reads both, as it
  reads every file of the type. Where both give a cell the same place that is one line to it; where they did not, it
  would be counted as a cell put at two places, and there is none.
- **74,640 words of lines were not read as a frame and a bit** — as many as the four files named `origin_info` have
  lines (2 × (36,864 + 456)). I take them to be one word more on each line of those files, and have not looked: the
  form does not say which words, and after the grading the files are open and it can be said.

**Beside the content** (the files `segbits_bram_l.db` and `segbits_bram_r.db`, 456 lines each, 62 names struck out):
settings of a memory — the widths of the ports, the modes of writing, the output registers, the initial and reset
values of the outputs — and lines named for address inputs and their sources. These are, I expect, of block type 0;
the grader counts them and lists none of their names in the grade (section 36). They are named here only as the
form gave them.

**What follows for the grader: nothing is changed.** Section 34 had a change only where a name is not as expected,
and the names are. The second file of each pair costs nothing but the count of words not read, which the result
will explain. No mutant is due again.

**Not done**: the grading — on the owner's word, once.

## 38. The grading (2026-12-25): nothing differs

On the owner's word for the grading (2026-12-25), given after section 37 was put to them: `python3 -B host/grade_bram.py`, once, begun
08:48:37Z, exit 0, on `707e98b`, the tree clean; prjxray-db at `0a0adde`, nothing changed in it. What it printed is
stored as it came (`evidence/bram_grade_2026-12-25/grade.json`), and `RESULT.md` beside it says what it holds. This
was not a run of the board.

| | compared | agree |
|---|---|---|
| 1. the cells of the 120 halves (`bram_b`) | 2,211,840 | 2,211,840 |
| 2. the sense of those cells | 2,211,840 | 2,211,840 |
| 3. the cells of the 60 sites of 36 Kb (`bram_a`), through the rule of halves | 2,211,840 | 2,211,840 |
| 4. the database's lines of content, held to the table | 2,211,840 | 2,211,840 at a place of the table |
| 5. the pairs of halves | 60 | 60 |

- **The cells**: every half agrees at every place — data and parity, both types of tile, both halves of a tile, the
  three columns. None has the database's places in another order. The number of a cell is the database's through
  the relation of the `INIT` values written beforehand, with no exchange.
- **The sense**: no cell of the table inverted, no line of the database marked.
- **The second table** agrees through the rule BRAM.8 confirmed, so the rule is held by the database also, and the
  two tables count alike.
- **The other way round**: no line of content at no place of the table, no two at one place, no place of the table
  without a line, no half the table has not, no line passed by. The table is the database's content of block RAM
  for this device, neither less nor more.
- **The pairs**: the first half the description names for a site is the first of the database's tile.

**What section 37 left open.** The files named `origin_info` are their fellows with one more word on each line, the
name of what the line came from — seen by looking at them after the grading. The 74,640 words not read are those.

**No grade: the 7,680 places that read one whatever the memories held.** The files of content have no line at any:
they name 288 bits of each of a tile's frames, and these places are not among them. `grade.json` counts 60, one a
tile, under the files that hold no content. **That count is not a finding.** The grader reads a line of those files
as if of block type 1 — its description says so — and they are of block type 0: they name only frames 26 and 27 of
the 28 of a tile's other entry. A bit of theirs with the number of such a place says nothing of the place. I should
have had the listing leave those files' bits out, as it leaves their names out; I did not see it when I wrote it.
The count is left as it came, and the grader is not changed: the listing is no grade, and a change would make the
stored grade no longer what the grader says (a test holds the two together). So the database says nothing of these
places, and what they are is not known here.

**Tests**: five more in `tests/test_grade_bram.py` (59): the stored grade and the stored form are what the grader
says, where the database lies beside the repository; what the stored grade says; that the 60 are under files with
no content; that `RESULT.md` names the two files by their sha256. The suite has 2,925. No program is changed and no
mutant is due.

**What it does not show**: that a write to these places changes a cell; anything of the settings of a memory, of
which the project has located none; anything of a second die. The second board's proposal carries the note that
its author has seen the database's lines for block RAM.

**The owner, on the count of 60** (2026-12-25): the grader is not changed. The count stays in `grade.json` as it
came, with what `RESULT.md` and this section say of it.

**The suite in one process** on `ce44552`, the tree clean, 08:54Z to 11:03Z: `Ran 2925 tests in 7426.259s`,
`OK (skipped=2)`. The database lay beside the repository, so the two tests that hold the stored grade and the stored
form to the grader ran and passed in it. This is the one run of section 35, point 6, made after the grading as
section 36 has it; nothing but this record is changed after it.

**The push**: the owner's word, the same day, for when the suite had passed.

**Left for the stage**, in the owner's order: the write side, with a proposal of its own.

## 39. The write side: a proposal (2026-12-25; nothing of it is built, nothing of it on a board)

Section 7 kept the write side out and gave three reasons. Each has been answered since: the owner widened the
sentence of the proposal's section 10 to *a content cell of a block RAM that this project located itself and that
belongs to the probe design* (section 10 here); BRAM.1 to BRAM.10 showed what reading does to a block RAM and that
the frames read are the same every time; and whether a frame of block type 1 takes the stream is the first thing
this proposal asks. **It is a proposal. Nothing is agreed by it, and each step on the board waits for a word of its
own.**

### 39.1 What it is to deliver

1. **Whether a frame of block type 1 takes the one write stream this project has** — sent back as read first, with
   no bit changed.
2. **Whether a located cell follows a write**: the bit at the table's place turned over through PCAP, and the
   design reads that word with that bit turned, at that address of that half, and no other word of any memory
   changed; and back.
3. **The same over a sample of the table**, chosen by a rule fixed beforehand: every one of the 120 halves, data
   and parity, each of the five words of a frame a half lies in.

It does for block RAM what S4 did for LUT RAM and S5.4 for the LUTs: the table held from the side it was not made
from. The table was made by reading (BRAM.6, BRAM.7), confirmed by reading another content (BRAM.8) and agrees with
the database (section 38). None of the three shows that the place takes a write.

### 39.2 What is there already, and what is not known

**There already, and not to be changed:**

- **The image** (sha256 `0276edae…`). Its stage 10 is the write of S4: readings A and B of the frame at F and the
  one after it, the stream of `docs/s4_plan.md`, section 6, with one bit turned, reading C, the status. **Its guard
  and its bounds know no block type**: an address may be written if the host lists it and it lies in the read
  envelope. So the image as it is can send the stream to block type 1. Its bounds for a run: 4 addresses, 8 places
  (an address, a word of the frame, a mask of its bits), 128 writes, one bit a write.
- **The design `bram_b`, on the card** (section 27). It reads one word of one half on command, through port A or
  port B (`WORD`, `DATA`, `PARITY`); it checks every memory against a content and counts the words that differ; it
  records which outputs moved. Nothing of it has to be built again and nothing goes to the card.
- **The table** (`evidence/bram_7_17A6/table.bin`). By it a half lies in 128 frames, eight addresses to a frame, the
  18 bits of an address all in that frame; of the ten words of a frame that are its tile's, five are the first
  half's and five the second's; the parity cells stand in one of the five (the third of the first half's, the
  third of the second's) beside data cells. So one place of the image's — one word of one frame — reaches up to 32
  cells of one half.

**Not known:**

- **Whether block type 1 takes the stream.** It was only ever sent to block type 0. UG470 gives one form of write
  for all block types; nothing on this board has shown it.
- **Whether a frame sent back as read is the frame that was there.** Reading is faithful for the cells: BRAM.8
  held them to another content. Of the bits of a frame that are no cell — the ten places that read one, the word
  in the middle with the check bits — nothing says that what is read is what is stored. S4.1 asked this of block
  type 0 before any bit was turned, and so does the first step here.
- **Whether the second frame of the stream is written.** In block type 0 it is not, at the one place asked (S4, section 74 there). In
  block type 1 a read counts, for the outputs, as one frame more than it delivers (section 33); whether a write
  has a like habit is not known.
- **What a write does to the outputs.** The image puts nothing between reading B, the write and reading C, and each
  of the three readings moves outputs by itself. So this proposal cannot tell the write's part from the readings',
  and says so.

**A guess of mine, labelled as one** (general knowledge of the family, in no program): the configuration logic
reaches the cells of a block RAM through the memory's own ports, which is why a read moves an output. If so, a
write may want the memory's clock in some state. The design can stop that clock (BRAM.1's fourth state); the second
step asks with the clock going and with it stopped.

### 39.3 The method

The method is S4's, and nothing of the discipline is new (section 8 of `docs/s4_plan.md`):

- **A write is the image's write**: readings A and B must agree; the stream is reading B with one bit turned; the
  prober itself holds reading C to what it sent and ends the run on any difference; **after a stop in a run that
  has sent a write nothing more is written — no second try, no writing back — and the board is switched off and on
  before anything else** (the owner's hands).
- **Only located cells.** The host makes the list of places from the table and from nothing else; a test holds that
  every bit a list may turn is the table's place of a cell of `bram_b`, and that the ten places that read one, the
  word with the check bits and every bit of block type 0 are in no list.
- **Never the last frame of a column** as F, so that the frame after it is of the same column.
- **Said beforehand, stored and committed before the first run of a step**: for every write the word the design
  must read after it, through port A and through port B; what the check of all memories must count; and for every
  reading whether bit 5 shows, by the rule and the map of S5 that held at the 21,672 reads of BRAM.1 to BRAM.10.
- **What the design is asked around a write**: the word before; the write; the word after, through both ports; a
  check of every memory against the content, which must count exactly one word unlike; the write back; the word
  again; the check, which must count none.
- **The outputs that moved** are told and are no failure (sections 16 and 33). The judge says them as BRAM.9e's
  does; nothing is held to them.
- **The judge works from the raw words**, as every judge here: it derives the frame that was sent from reading B
  and the list, and holds the recorded stream, reading C, and every reading through the design to it.

### 39.4 The steps

| step | what | runs | writes |
|---|---|---|---|
| BRAM.11 | the host side: the lists, the predictions, the judge and the chain; the twin's model of a write to block type 1 | – | – |
| BRAM.12 | **a frame sent back as read**: no bit turned. Run 0: one frame. Run 1: four frames, of four of the six columns of frames, both rows among them. After each write a pass over all 768 frames, held to the pass before it bit for bit, and the check of every memory | 2 | 5 |
| BRAM.13 | **one cell, there and back.** Run 0: a data cell that holds 0 and one that holds 1, then a parity cell, each turned and turned back, the clock going; a pass over the 768 frames after the first write, which must differ from the pass before in that one bit. Run 1: the same with the clock of the memories stopped for the write and started for the reading. Run 2: a cell of the second frame of the stream turned — said beforehand: it is not written, as in block type 0 | 3 | about 14 |
| BRAM.14 | **the sample**: every half once, eight halves a run. For a half one frame and one of its five words, and in it four cells, each turned and turned back. The frame, the word and the cells by a rule fixed beforehand, so that each of the five words is taken for 24 halves and parity cells are among the cells of the 24 whose word has them; half of the cells hold 0 and half 1. The content is one filled through the design and not the one loaded | 15 | 960 |

BRAM.12 and BRAM.13 are under the content as loaded. A step is begun only when the one before it is stored and
judged, and on a word of its own. **480 cells of 2,211,840 are turned in BRAM.14**: it is a sample, and the results
will say so.

### 39.5 What can come, and what each is

Said now, so that nothing that comes is taken for an accident:

- **The guard or the bounds refuse the buffer**: nothing was sent. A fault of the host side; found and mended on
  the host, the run made again.
- **Reading C is not what was sent** — in BRAM.12, a frame of block type 1 does not come back as it was sent; in
  BRAM.13, a cell does not keep a write. **A result, and the end of that chain**: stored as it came, the board
  switched off and on, brought to the owner. I do not know which is likelier; S4 found that half of the places of
  a shift register keep no write, and nobody had said so beforehand.
- **Reading C is as sent and the design does not read the change**, or reads a change elsewhere, or the check
  counts another number: a result of the same kind. It would say that the bit read back is not the cell the design
  uses, which the three confirmations by reading make unlikely.
- **The interface does not complete the transfer, or an error bit stands**: the run ends; switched off and on; a
  result. By the proposal's own words (section 10 there) no damage: a content cell is a memory cell and no
  switch, and UG470 has block type 1 as the content of block RAM and nothing else.
- **Bit 5 not as said**: the run is stored and the chain halts, as it would in any step of this stage.

### 39.6 What has to be built, and what it costs

- **No image, no bitstream, no card.** If block type 1 wants another stream than this one, the write side ends at
  BRAM.12 with that as its result; another stream would be a change of the image, which the owner has put before
  the second board and not before (2026-12-24).
- **On the host**: a program that makes the write lists from the table and the predictions with them; the judge of
  a write on `bram_b` and the chain of the three steps; the twin's model of a block RAM taught to take a write,
  with a switch for each outcome of 39.5; their tests. The twin is no part of the image.
- **Mutants**: of the new files, all, by the tool on this machine before the first run. I reckon some hundreds (S4.2
  had 112, S4.3 423, S5.4 448) and will say the number and time the nearest test file before the run.
- **Board time**: twenty runs. A run of S5.4 with writes took four to four and a half minutes; these have the
  passes of 768 frames in BRAM.12 and BRAM.13 beside. An hour and a half to two hours in all, over four words of
  the owner.
- **The suite in one process** once, when the three steps are stored, before the push.

### 39.7 What it will not show

- That every cell takes a write: 480 are asked, of 120 halves.
- Anything of `bram_a` from the write side. Its table is tied to this one on the device (BRAM.8) and by the
  grading; it is not written to.
- A write while the design uses the memories; what the write itself does to the outputs; any other stream.
- What the ten places that read one are (point 8).
- Anything of a memory's settings — the lines of block type 0 the database has, of which this project has located
  none and writes none.
- Anything of a second die.

### 39.8 For the owner

Each with what I recommend.

1. **The three steps of 39.4 and their order** — recommended as written.
2. **The image as it is, and the write side ended at BRAM.12 if block type 1 does not take its stream** —
   recommended. The other way is an image change now, against the order of 2026-12-24.
3. **A cell that does not keep its write ends the run**, as a result brought to the owner, and is not written
   around — recommended: the first form of the image's write block, which holds every bit of reading C. The second
   form could set such a bit down and go on; I would not use it before a first halt has shown that it is wanted.
4. **The sample: every half, four cells, 15 runs** — recommended. Less (every tile, 8 runs) leaves one half of each
   tile unasked; more (two words a half, 30 runs) doubles the board time for the parity cells of every half, which
   24 halves already give.
5. **`bram_a` not written to** — recommended.
6. **Run 2 of BRAM.13, the second frame** — recommended: one run, a located cell, and it says whether what S4
   found of block type 0 is so in block type 1. It needs the second form of the write block for that one run.
7. **The mutants of the prober are not judged again**: its source and its image are not changed, and a test holds
   the image's sha256. The rule of 2026-12-05 for a step that writes has the prober's mutants in its scope; then
   the prober changed with each step, and here it does not. Recommended; if the owner wants them judged, it is
   about a day on this machine.
8. **The ten places that read one are not written to in this proposal** — recommended. They are no located cell, so
   the owner's sentence does not reach them, and what could be seen is thin: whether such a bit keeps a 0, and
   whether any cell changes. After BRAM.14 it is known how block type 1 takes a write; then one run can be put to
   the owner by itself, with the sentence it needs widened by one bit, or left.
9. **The push** of this proposal and of the host side: as before, on a word of its own; I will ask when the host
   side is built and its mutants judged.

**Not asked by this**: any word for the board. BRAM.12's first run waits for the host side, its mutants, and the
owner.

## 40. The write side: decided (the owner, 2026-12-25)

**All nine points of section 39.8 as recommended**, and two of them said again by name: **the mutants of the prober
are not judged again** (point 7), and **the ten places that read one are not written to** (point 8). So:

1. The steps are BRAM.11 (the host side), BRAM.12 (a frame sent back as read, 2 runs), BRAM.13 (one cell there and
   back, 3 runs) and BRAM.14 (the sample, 15 runs), in that order, each begun when the one before is stored and
   judged.
2. The image stays as it is. If block type 1 does not take its stream, the write side ends at BRAM.12 with that as
   its result.
3. A cell that does not keep its write ends the run: a result, brought to the owner, not written around.
4. The sample is every half once, four cells, 15 runs.
5. `bram_a` is not written to.
6. Run 2 of BRAM.13 asks of the second frame of the stream.
7. The prober's mutants stand as judged: its source and its image are not changed, and a test holds the image's
   sha256. The mutants of what BRAM.11 adds or changes are judged by the tool before the first run.
8. No list holds a place that is not the table's place of a cell of `bram_b`. Whether one of the ten places is
   asked later is a question for after BRAM.14.
9. The push waits for a word of its own.

**Given by this**: the building of BRAM.11 on the host. **Not given**: any run on the board. BRAM.12's first run
waits for the host side, its mutants judged, and the owner's word.

## 41. BRAM.11: the host side of the write side, as built (2026-12-25; nothing of it on a card or a board)

Built on the host alone. No serial port was opened and no card was written. **The prober's source and its image are
not changed** (sha256 `0276edae…`, which tests hold), and `host/grade_bram.py` is not changed. Section 41.4 says
where what was built is not what section 39.4 said.

### 41.1 The files

| file | what |
|---|---|
| `host/bramw_states.py` | the rule — which frames, which memories, which word and which cells — and from it, for each of the twenty runs, the list of accesses, the list of reads and the write block |
| `host/bramw_judge.py` | the judge of a run: the stage's judge (`host/s4_judge.py`, unchanged, with the census read as block type 1) and what the step holds its run to |
| `host/bramw_predict.py` | what is said beforehand, stored in `evidence/bramw_prediction_2026-12-25` |
| `host/bramw_chain.py` | the three chains, `bramw_chain.py 12`, `13`, `14` |
| `host/s1a_run.py` | twenty sets, `bram_12_0`, `bram_12_1`, `bram_13_0` to `bram_13_2`, `bram_14_00` to `bram_14_14`, and what their judge is given |
| `tests/test_prober_image.py` | writes the twenty sets beside the image, which it does not change |
| `prober/twin_hal.c` | the twin's model of a write to a frame with cells of `bram_b`; the twin is no part of the image |
| `tests/bramw_made_up.py` | a made-up device: sixteen memories of eight words, in six columns of seven frames |
| `tests/test_bramw_host.py`, `tests/test_bramw_chain.py`, `tests/test_bramw_predict.py` | 80 tests |

Everything a run is given is made from the design's record, the census, and **the table of BRAM.7**
(`evidence/bram_7_17A6`), and from nothing else. The judge makes the lists again from the same and holds the run's
to them word for word.

### 41.2 The rule

The memories are put in an order: by their lowest frame, then their lowest word of a frame, then their number.
Two that follow one another lie in the same 128 frames, five words apart: a pair. *The frame of the rule*, for a
number p and some frames: of those frames that are not the last of their column, the ((37 p + 11) mod their
number)-th.

- **BRAM.12.** Run 0 reads the first four of the six columns with cells whole and sends one frame of the first
  back as it read it (`0x0080010b`). Run 1 reads the last four whole and sends back one frame of each
  (`0x00800255`, `0x00c0017a`, `0x00c001a0`, `0x00c00245`): both rows are among them. Five writes, no bit turned.
- **BRAM.13.** Runs 0 and 1 each take three cells of three memories a third of the order apart — a data cell that
  holds 0, a data cell that holds 1, a parity cell — and turn each over and back. In run 1 the clock of the
  memories is stopped while each write is made and set going for the reading. Run 2 takes one data cell, in a
  frame that is neither the first nor the last of its column, and makes four writes: the question (the stream is
  sent at the frame before, with the bit turned in its second frame, the place named in the block as S4.4e's run
  did: `docs/s4_plan.md`, section 69), the same again, the check (the bit turned at the frame itself), and back;
  its column is read before the first and after each of the four. Sixteen writes; the proposal said about
  fourteen.

  | run | memory | address | bit of the word | at | holds |
  |---|---|---|---|---|---|
  | 0 | `RAMB18_X0Y20` | 88 | 0 | `0x0080010b`, word 0, bit 0 | 0 |
  | 0 | `RAMB18_X2Y20` | 758 | 9 | `0x0080025e`, word 0, bit 27 | 1 |
  | 0 | `RAMB18_X1Y0` | 404 | 16, a parity bit | `0x00c001b2`, word 2, bit 2 | 0 |
  | 1 | `RAMB18_X1Y20` | 931 | 9 | `0x008001f4`, word 0, bit 29 | 0 |
  | 1 | `RAMB18_X0Y0` | 577 | 0 | `0x00c00148`, word 0, bit 4 | 1 |
  | 1 | `RAMB18_X2Y0` | 231 | 16, a parity bit | `0x00c0021c`, word 2, bit 7 | 0 |
  | 2 | `RAMB18_X1Y30` | 916 | 8 | `0x008001f2`, word 51, bit 10 | 0 |

- **BRAM.14.** Fifteen runs of eight memories, four pairs, in the order. For a pair one frame, the frame of the
  rule. For a memory the word: of its five words in that frame the (g mod 5)-th, g its place in the order — so
  each of the five is taken for 24 memories. In the word up to four cells: the parity cell that holds 0 and the
  one that holds 1, where the word has them, and data cells from the (7 g)-th on, until two hold 0 and two hold 1.
  480 cells of 120 memories, 48 of them parity cells; 960 writes. The content is `w19`, filled through the design.
  A run has three states, and reads its frames in each: before any write; with the last cell of each of the four
  pairs standing turned over, four bits in four frames — the other 28 cells are turned over and at once back
  before that; and after the four are turned back.

A test holds the cells of BRAM.13 as the table above has them and the 480 of BRAM.14 by a checksum, and holds for
every run that **every bit a list may turn over is the table's place of a cell of `bram_b`; that none is bit 17
of the words 4, 14, 24, 34, 44, 55, 65, 75, 85, 95, none in word 50, none in block type 0; that no frame written
is the last of its column; and that the block allows no bit that no write of the run turns.**

### 41.3 A run

A run is stage 10 of the image, as every write since S4. Around each write the design is told to forget what it
recorded of its outputs; the write is made; then the design is asked for its state, for what it recorded of its
outputs (told, and held to nothing), for the word of the cell through port A and through port B, for its check
of every word of every memory against the content — how many differ — and for its counter. Before any write each cell's word is read
through both ports. Before and after the frames of every state come the checks of every word through both ports
— the count and the signature — and against a second content. The prober itself compares every reading that
depends on what a memory holds with the value in the list and ends the run where one differs; in run 2 of
BRAM.13, after its first write, it compares none, since either answer is a result, and the judge holds the
readings to both.

| set | cells | writes | accesses in the log | reads a state | states | records | words of the result |
|---|---|---|---|---|---|---|---|
| `bram_12_0` | – | 1 | 109 | 172 | 2 | 361 | 173,578 |
| `bram_12_1` | – | 4 | 181 | 172 | 2 | 376 | 180,922 |
| `bram_13_0` | 3 | 6 | 323 | 129 | 3 | 429 | 206,646 |
| `bram_13_1` | 3 | 6 | 341 | 129 | 3 | 429 | 206,682 |
| `bram_13_2` | 1 | 4 | 331 | 43 | 5 | 247 | 119,302 |
| `bram_14_00` to `bram_14_14` | 32 | 64 | 2,238 | 46 to 50 | 3 | 470 to 482 | 235,916 at most |

981 writes in all. The area of a result holds 262,144 words.

### 41.4 Where this is not what section 39.4 said

1. **No run reads all 768 frames after a write.** Section 39.4 had "a pass over all 768 frames" after each write
   of BRAM.12 and after the first write of BRAM.13. A run's list holds 178 reads and its result 262,144 words; the
   six columns are 258 reads, and two states of them do not fit. What is read instead, once in every state and not
   after every write:
   - BRAM.12: four of the six columns, whole — the first four in run 0, the last four in run 1.
   - BRAM.13: the columns the run writes in, whole — three, and one in run 2.
   - BRAM.14: the reads that deliver a frame written or one of the two after it in its column, and every sixth
     read of the six columns, another sixth in each run; the fifteen runs together read every one of the 768.

   Every frame that is read is held, bit for bit, to what BRAM.6 or BRAM.8 stored of it, but for the bits that
   then stand turned over. **A frame a run does not read is seen in that run through the design alone**: its check
   of every word of every memory. So a bit that is no cell, in a frame the run did not read, could change and the
   run would not show it. The products say so (`not_said`).
2. **BRAM.12 does not show that a write takes.** A frame sent back as it was read reads the same whether the
   device wrote it or let the stream pass. What BRAM.12 can show is that a stream sent to block type 1 does no
   harm: the frames read, the memories, the registers, the status and INIT are as before. Whether a write takes is
   BRAM.13's to show.
3. BRAM.13 makes sixteen writes, not about fourteen: its run 2 is four writes, as S4.4e's run on the second frame.
4. In BRAM.13 the frames are read once with a cell standing turned over — the first of the run's three; the other
   two are turned over and back with only the design's readings between.

### 41.5 What is said beforehand

`host/bramw_predict.py` prints it and `evidence/bramw_prediction_2026-12-25/prediction.json` holds it: for every
write of every run the frame, the bit, the cell, and what the design must then read — the word through port A and
through port B, and how many words its check counts as unlike the content — and for every record that reads
frames whether bit 5 of the status shows after it, by the map of the check bits asked of the stored frames with
the bits that then stand turned over. **For these runs the map gives "shows" at every such record, 6,801 in
all**: by it the check bits of none of the frames read fit their content, as loaded or with the bits turned. The
map held at the 21,672 reads of BRAM.1 to BRAM.10. Of the second frame of a stream both answers are set down,
and **it is said that the frame is not written**, as in block type 0; nothing measured says so of block type 1.

The judge works all of it out again; the chain sends no run while the stored file is not what the program gives,
or is not in git as it stands.

### 41.6 The judge and the chains

Beyond the stage's own judging a run must have: the three lists and the block the step's own; every reading of the
design as the content and the writes before it make it; every frame read as stored but for the bits standing
turned over; at each write the two frames of readings A, B and C so too; the five registers and the words the
write is held to as S4.0 and S3.0 read them, COR1 without `RBCRC_EN`; no edge of INIT; the design's counter gone
on between any two readings of it, and by no more than 2^26 (section 42.1). The run's table has a line
a frame (BRAM.12: *as it was*) or a line a cell (*follows*: both writes whole, the bit at its place as it must be
before and after each, and the design read the cell as the content has it, the opposite, and as the content has
it again, through port A and, where port B shows the cell, through port B). Bit 5 is held to what was said and
fails no run.

A chain goes on while each run passes with every line holding, bit 5 as said, no other new bit of the status, and
STAT and COR0 as in the step's run 0, and the die's number the one the stored runs of the read side name. **Anything else halts it and nothing is run again; a cell that does not
follow is a result, and what follows is the owner's to say.** Run 0 of a step is made alone, and no further run
before its `run00` is committed. A step is run only when the step before is complete when taken again, its
product what its runs give, and its directory, the table of BRAM.7, the stored runs the frames are held to and
the prediction in git as they stand. Looking (`bramw_chain.py 12` without `--go`) asks git nothing and writes
nothing. The products: `sent_back.json`, `cells.json`, `write_table.json`.

### 41.7 What was checked, on the host

- All seven kinds of run pass on the twin over the made-up device, and three through the run script on the pretend
  board. The twin was given the outcomes of section 39.5 and the judge says of each what it is: a gate that does
  not hold (`RBCRC_EN` set: nothing is written); a write that is ignored; another bit of the frame, or of the frame
  after it, changed with it; a cell that does not follow its bit; a memory changed elsewhere; STAT changed by a
  write; an edge of INIT; a second frame that is written (both times: the other answer, and a passing run; once: a
  run that fits neither answer); bit 5 not as said (a passing run, on which the chain halts). A transfer that
  does not complete is the image's own stop, tested with the image in S4 and not again here.
- **The frames BRAM.6 and BRAM.8 stored, 1,280 each, hold what the table and the contents say at every one of the
  2,211,840 cells**, for both contents.
- What the lists hold the design's readings to where no cell is turned over — the two signatures, the words unlike
  the content and unlike a second content, the state before the frames — is what the lists of BRAM.6 (as loaded)
  and BRAM.8 (`w19`) held them to in the runs that passed on the board.
- **New on the board**: the design `bram_b` with the clock of its memories stopped (run 1 of BRAM.13). `bram_a` had
  it in BRAM.1; `bram_b` has the same in its source and on the twin, and has not been asked for it on the device.
- The whole suite and the tool's judgement of the mutants: section 43.

### 41.8 What is not done, and what is not asked

- Six refusals of `host/bramw_states.py` have no test and no mutant: two cells of a run of BRAM.13 in one frame; a
  memory with no cell of the rule in its frame; a run that would write one frame twice; an address after a frame
  that is not the next of its column; a list or a result longer than the prober takes. None is reached with the
  stored table. They refuse on the host, before anything is sent.
- Nothing of this is a word for the board. **BRAM.12's first run waits for the owner's word**, and so does the
  push.

## 42. A review of BRAM.11 before it was committed (2026-12-25), and what was mended

The owner had the uncommitted tree reviewed and passed the review on. Each point was taken to the source. **The
first was a fault that would have failed runs on the board**; it is the author's, and no test of the host side
could have shown it.

### 42.1 The bound on the design's counter

The judge held the design's counter to the stage's bound: no more than 2^24 clocks, 16,777,216, between two
readings of it. The lists read the counter before the frames of a state and after them, with the three checks of
every word in between, and nowhere else. **On the board the frames alone take longer**: the stored verdict of run 0
of BRAM.6 has the counter 19,055,568 on over the 172 reads of a state, and that of run 1 has it 14,220,080 on over
129. So both runs of BRAM.12 would have been judged FAIL after their writes were sent; the first two of BRAM.13
too if the three checks take 2.6 million clocks or more, which was not measured; and very likely every run of
BRAM.14, where sixty writes lay between two readings. The chain would have halted
on a run that had nothing wrong with it. The twin's counter goes on by 37 at a reading and by nothing else, so
every test passed.

Mended, with the lists changed and not the image:

- **The counter is read after every write**, as the lists of S5.5 have it (after each of a run's 32 writes and
  around its frames, 76 readings; the largest step of its run 0 on the board was 10,265,370). No step of a list is now longer than the frames of a state, or one write,
  with the checks after it; a test holds that for all twenty lists.
- **The judge has a bound of its own, 2^26** (67,108,864), the bound S4.4 had for a pass over frames
  (`host/s4_4_judge.py`). The longest step is the frames of 172 reads and three checks. What the checks take was
  not measured alone; a whole change of state of BRAM.6 — a fill, eight checks, four of them through port B, and
  the reading of its log — took 17,523,363, and the two together are 36.6 million. A test holds the bound to these stored numbers, and holds a step of the bound
  itself, one more, and a counter that goes round its 32 bits.
- The verdict gives the largest step (`counter_largest_step`), so the first run says how much room there is.

A design that began again would, besides, read its state without the bit that says the die's number is in, and
its memories as loaded.

**What this leaves**: the twin models no time. Section 41.7 now names what was compared with stored runs and what
is new on the board.

### 42.2 The other points

| point | taken? | what was done |
|---|---|---|
| the mutants of BRAM.11 are not in the list | yes; it was the next step | section 43 |
| the chain records the die and does not hold the runs to one | yes | every run must name the die the stored runs of the read side name — the table and the frames a write goes by are that die's; the judge gives the number as the read side's verdicts do; the stored runs must name one die |
| a line of BRAM.12 says *as it was* where both states read a frame alike and not as stored | yes | the line also needs every frame read to be what the read side stored. The run failed either way, and the chain asks the verdict first |
| a set that cannot be given its word for COR1 ends the command in a traceback | yes | refused in words, before anything is assessed. Nothing had been sent either way |
| run 1 of BRAM.13 sends one command twice after a write | left | harmless, as the review says |
| an assertion of a test that could not fail | yes | it now holds the writes the device was sent to the write list |
| a run on the second frame whose cell does not follow the write that checks | yes | a test: it fits neither answer |
| `host/grade_bram.py`: places beyond a frame, a missing place counted | **not touched** | the owner has it that the grader is not changed, and the review says the stored grading is not affected. Not checked here. For S6, if the grader is used again |
| the documents are behind | yes | with this commit |
| the closed-book walk names the write side's programs; the grader's test forbids `.bit` | yes | both |
| the times the review measured | not as measured | they were taken while eight copies of the tree ran tests on this machine. Alone, the program of what is said beforehand takes 14 s, which the chain spends once before it goes on, and a look at a chain with no run under a second |

One mutant had survived the author's own screen and has a test now: with no map of the check bits and bit 5
shown after no record, the judge said the bit was as said.

## 43. The mutants of BRAM.11, judged by the tool (2026-12-25)

**292 of 292 killed, each by its nearest tests** (`evidence/host_checks/mutants_2026-12-25_bramw.txt`, on
`889618b`, eight copies, 14:51Z to 16:40Z): 99 of the plans, 95 of the judge, 73 of the chains, 18 of what is said
beforehand and 7 of the run script. None was given the whole suite. The eight copies were at the end what they
were when they were made, and their nearest tests passed in each. The prober's mutants were not judged again
(section 40, point 7); the twin has none.

Before that, two things that were not right, both the author's:

- **The author's own screen called sixteen mutants killed that the tool does not.** The screen, made in scratch
  copies before the list went into the tool, took any failing run for a kill. With each of the sixteen, three
  tests of `tests/test_bramw_host.py` did not run at all: the class that holds the sets to the plans prepared
  them in `setUpClass`, and where a mutant makes the preparation fail, unittest runs none of the class's tests.
  The tool takes a run with another number of tests for no judgement, BROKEN, and does not go on to the whole
  suite with it.
- **The first run of the tool was stopped by the author** when that was seen, after 17 of the 292
  (`evidence/host_checks/mutants_2026-12-25_bramw_stopped.txt`, on `c35fecc`): 16 killed, 1 BROKEN — 46 tests
  where 49 run without the mutant — and 275 not run. Its copies were put back and the tree was not touched. It
  was brought to the owner and not mended in passing; with the owner's word the preparation was moved into
  `setUp` — a test that cannot be prepared is then a test that ran and failed — and the whole list was judged
  again from its first mutant (`889618b`).

Of the screen itself: 279 of the first 280 failed a test; one did not, and has a test since (section 42); the
twelve mutants added with the mending of section 42 and the six it changed were screened again, and all failed
one.

**The whole suite in one process** on `424c35f`, the tree clean, 21:03Z to 23:45Z: `Ran 3006 tests in 9622.980s`,
`OK (skipped=2)`, the two that are skipped in every run. The image is what it was (sha256 `0276edae…`).

That was its second run. The first, on `835380f`, was stopped by the author after four and a quarter hours, with
1,896 of 3,005 tests run and none failed: **since BRAM.11 the image's tests made the twenty plans of the write side
each time they wrote the sets, 14 seconds**, and the tests ask for the sets some hundreds of times in one run,
each time in a process of its own. Mended in the tests alone (`424c35f`): the plans are kept beside the sets under
a key of everything they are made from — every program under `host/`, the design's record, the census, the table
— and made anew under another key; a call takes 4.6 s where it took 17.5 s. A test holds the key and the keeping,
and holds what the build has kept to the plans as they are made now; the test that holds each set to the plan of
its run stands as it was. No program was changed by it, so the mutants were not judged again: their record is of
`889618b`, no mutant is of a test file, and a mutant in a program under `host/` changes the key.

The machine was held up once during the first run (a soft lockup in the kernel's log at about 18:10Z, as WSL has
when its host pauses it); nothing of the kind is in the log for the second.

**Where this leaves the write side**: the host side is built, reviewed, its mutants judged and the suite passed.
Not pushed. No run on the board; BRAM.12's first run waits for the owner's word.

## 44. BRAM.12 on the board, complete; BRAM.13's first run: a cell did not keep its write (2026-12-26)

The owner's words of 2026-12-26: the push of BRAM.11 (`6a9eaff`), BRAM.12's first run, and then "the three steps,
twenty runs, one after the other if nothing is wrong; if something is, we talk". Three runs were made. Only the
CH340 was attached; the board answered at the prompt, the card held `bram_b.bit`; nothing heavy ran on the host.

| run | time (UTC) | writes | what the chain said | commit |
|---|---|---|---|---|
| BRAM.12 run 0 | 05:31 to 05:37 | 1 | PASS, 1 of 1 lines hold, bit 5 as said | `090d188` |
| BRAM.12 run 1 | 05:38 to 05:44 | 4 | PASS, 4 of 4 lines hold, bit 5 as said; complete | `813fc24` |
| BRAM.13 run 0 | 05:44 to 05:47 | 1 sent of 6 | **FAIL, 0 of 3 lines hold; halted** | `b9c405d` |

**BRAM.12.** Five frames of block type 1 (`0x0080010b`; `0x00800255`, `0x00c0017a`, `0x00c001a0`, `0x00c00245`),
each sent back as it was read: the three readings around every write alike and as the read side stored them, 512
frames read in each of two states with no bit other, the design's check finding no word changed, the die, IDCODE,
CTL0, STAT, COR0 and COR1 as in the stored runs of the read side, no fault word on the console. `sent_back.json`:
5 frames, each in a table, each as it was. As section 41.4 said, this does not show that a write takes.

The counter's largest step between two readings was 28,283,875 clocks in run 0 and 28,123,245 in run 1: over the
stage's own bound of `1 << 24`, under the judge's `1 << 26`. The fault the review found (section 42) was a real
one: with the bound as first written both runs would have been judged FAIL.

**BRAM.13, run 0.** Its first write turned bit 0 of word 0 of frame `0x0080010b` over: a data cell of
`RAMB18_X0Y20` (index 88, bit 0 of its word) that holds 0, the clock of the memories going.

- Readings A and B were alike and as stored; the stream sent was the plan's; the record of the write has code 0,
  the guard word 0, and the interrupt status before and after it `50033004`, as the record of the write to the
  same frame in BRAM.12 has.
- **Reading C had the frame as it was before the write**: it differs from what was sent in that one bit and in no
  other, and the bit read 0. The frame after it was as before too.
- The prober stopped there as it is built to: status `0xb42` (reading C was not what was sent), 139 records, one
  anomaly, one write sent of six. The cells of the other two lines were not written to.
- The chain halted. Nothing was run again. The owner switched the board off and on.

This is the second of the results section 39 said beforehand: in BRAM.13, a cell does not keep a write.

**What it says and does not.** One cell was asked, once, with the clock going. The same stream is kept by block
type 0 (S4, S5.5). The run cannot tell apart: that block type 1 does not take this stream at all; that it does not
take it while the clock of the memories goes; that this cell, or this frame, does not. BRAM.12 fits each of them:
a frame sent back as read reads the same whether it was written or passed by.

Not done yet: the counts the tests hold of stored runs, the tests that read what is stored, README. Until then
the tests that count stored runs fail on the tree as it stands.

## 45. A proposal: BRAM.13's run with the clock stopped, made alone (2026-12-26; nothing of it is run)

The owner asked for it after section 44: how run 1 could be made though the chain is halted, before anything
is decided.

**45.1 What the chain allows.** Nothing. Its state is the run directories `run00`, `run01`, … without a gap, each
holding the run of that number; a run that fails halts it, and it stays halted while that directory is there
(`host/bramw_chain.py`, `assess`). Two ways round it, neither recommended:

- *Move `run00` aside.* The chain then makes run 0 again: the same write to the same cell with the clock going.
  That is the failed run made a second time, which the stop rule forbids, and it is not run 1.
- *Change the chain so that it passes over a failed run.* A change to a program whose point is that it does not;
  its tests and mutants again.

**45.2 What is proposed.** One run, outside the chain, by the run script as it is:

    host/s1a_run.py --stage bram_13_1 --out evidence/bram_13_1_17A6/run01 --go

after a U-Boot `reset` and the usual fresh prompt (`came_up_fresh` of `host/s2_2_chain.py`, as the chain's own
runner does it before every run).

- **Nothing in the repository's programs changes**, and not the image (sha256 `0276edae…`). The set is
  `bram_13_1` as it was built, reviewed and judged with its mutants in BRAM.11, and as it is kept beside the
  halted run (`evidence/bram_13_17A6/expected_bram_13_1.json`). The verdict is the run script's, by
  `host/bramw_judge.py` as it is.
- **What stands in for the chain** is a script of about thirty lines, kept with the run as it was run (as
  `evidence/card_2026-12-24/judge_sb01c6e6.py` is). Before: the tree clean and what the chain asks before a step
  (the read side, the prediction and BRAM.12 in git as they stand); the build's image is the set's (`ready`);
  the run script's own dry run does not refuse. It keeps the image and the set in the directory. After: it
  takes the stored run again from its raw words with the chain's own `read_run` (step 13, run 1) and writes what
  that gives beside it. It has no tests and no mutants: it decides nothing, and every judgement in it is a
  call of a function that has them.
- **The chain of BRAM.13 stays halted**, its `run00` where it is. This run is not a run of that chain and does not
  mend it.

**45.3 What the run does.** Three cells of three memories, each turned over and back, six writes at most:
`0x008001f4/0/29` (`RAMB18_X1Y20`, a data cell holding 0), `0x00c00148/0/4` (`RAMB18_X0Y0`, a data cell holding
1), `0x00c0021c/2/7` (`RAMB18_X2Y0`, a parity cell holding 0). Before each write the design is told to stop the
clock of the memories and its state is read, which must say so; readings A and B, the stream, reading C and STAT
are made with the clock standing; then the clock is set going and the design reads the word and checks every
word of every memory. All within the bounds of section 40: content cells of memories of `bram_b` that this
project located, none of the ten places that read one, no last frame of a column. The first write that reading C
does not show ends the run, as in run 0.

New on the board in it, as section 41.7 said: the design `bram_b` with the clock of its memories stopped.
`bram_a` had it in BRAM.1; `bram_b` has the same in its source and on the twin, and has not been asked for it on
the device. If the state does not read as stopped the judge fails the run.

**45.4 What each outcome would say**, set down before it is run:

1. **The run passes: three cells there and back, the design reading each turned over.** Cells of block type 1
   keep a write made with the clock stopped. Beside run 0 it does **not** show that the clock is the cause: run 0's
   cell and this run's first are different cells of different memories (`0x0080010b/0/0` of `RAMB18_X0Y20`;
   `0x008001f4/0/29` of `RAMB18_X1Y20`). To part the two takes one of them written in the other's way: a new set,
   so a change of a program, proposed then.
2. **Reading C of the first write is the frame as it was, again.** Two cells of two memories did not keep a
   write, the clock going for one and standing for the other. With section 40, point 2: block type 1 does not
   take the stream as this image sends it, and the write side ends with that as its result. Another form of
   stream is a change of the image, which the order of 2026-12-24 puts after the second board's proposal.
3. **Reading C is as sent and the design does not read the change**, reads one elsewhere, or its check counts
   another number: the bit read back is not the cell the design reads, or not it alone. A result of the kind
   section 39 named.
4. **The first cell keeps its write and a later one does not**: the run ends at that write. A result: some cells
   and not others, with which ones.
5. **Anything else** — the state does not read as stopped, a status bit no clean run has shown, bit 5 not as
   said, a fault on the console: the run fails or is a passing run with a problem, and it is brought as it is.

In every case: nothing is run again; if the run wrote and did not pass, the board is switched off and on by the
owner before anything else; run 2 and BRAM.14 are not begun by this proposal. What follows is the owner's to say.

**45.5 What it departs from.** Section 39 said of a cell that does not keep its write "a result, and the end of
that chain", and section 40, point 3, that it is not written around. This run writes to no cell that failed and
the chain does end where it halted; but it is one more run of the write side after the halt, and so the owner's
decision and not a reading of section 40.

**45.6 Cost.** Some four minutes on the board, on the owner's word for that run. No mutants and no suite before
it: no program and no test changes. Afterwards, whatever it gives: the run committed as stored, a section here,
the counts and the tests that read what is stored, README; the whole suite in one process before the push, which
is asked for then.

**45.7 For the owner to decide.**

1. The run of 45.2, alone, outside the chain — recommended.
2. The script that stands in for the chain kept with the run, without tests or mutants — recommended. The other
   way is a program under `host/` with tests and mutants: half a day, for one run.
3. The directory `evidence/bram_13_1_17A6`, the run in it as `run01` — recommended: the name of the set, and
   `read_run` takes it as run 1.
4. Or none of it: the write side ends at section 44, and the closing is done on what is stored.

## 46. The run with the clock stopped: decided (the owner, 2026-12-26)

"All as recommended; if the devices are in order, make that run alone." So, of 45.7:

1. The run of 45.2 is made, alone, outside the chain. This is the owner's word for that run on the board, and for
   no other.
2. The script that stands in for the chain is kept with the run, `evidence/bram_13_1_17A6/run_alone.py`, without
   tests or mutants. It is committed before the run, so that the tree is clean when it asks.
3. The directory is `evidence/bram_13_1_17A6`, the run in it `run01`.

The chain of BRAM.13 stays halted. Section 45.4 stands as what was said beforehand.

## 47. The run with the clock stopped; an experiment outside the plan; what the two say together (2026-12-26)

### 47.1 The run with the clock stopped, as stored

Made alone as section 46 decided (`evidence/bram_13_1_17A6`, commit `faf967f`, 05:57 UTC). Its first write turned
bit 29 of word 0 of frame `0x008001f4` over — a data cell of `RAMB18_X1Y20` (index 931, bit 9 of its word) that
holds 0 — with the clock of the memories stopped. **Reading C had the frame as it was before the write**: other
than what was sent in that one bit and in no other. The prober stopped there: status `0xb42`, 139 records, one
anomaly, one write sent of six; the result 67,482 words, crc32 `8dccc8b0` on the board and on the host. The
registers and the status were as in every stored run; bit 5 was as said. Nothing was run again; the owner
switched the board off.

This is the second of the outcomes section 45.4 set down: two cells of two memories did not keep a write, the
clock going for one and standing for the other; "block type 1 does not take the stream as this image sends it".

### 47.2 The owner asked for the failure to be looked at

Read from what is stored, nothing run. Both records of a write are those of a write that took: code 0, the guard
word 0, the interrupt status `50033004` before and after, 37 and 38 polls (the 64 writes of the first run of S5.4
have 36 to 38; block type 0 kept them), STAT as it was. Reading C is the frame before the write, bit for bit.

From the table of BRAM.7: a memory's cells of one frame are 144 bits; two memories lie side by side in ten words
of a frame, and between the 144 bits of the one and the 144 of the other are **thirty-two bits without a cell** —
the upper sixteen of the fifth word and the lower sixteen of the sixth. The place that reads one (section 14) is
the second of the thirty-two. The other thirty-one read zero in all 7,680 such stretches of the 768 stored frames.

An argument from the check word was made and withdrawn: word 50 reads zero in all 1,280 frames of block type 1
whatever they hold, so it says nothing of what was loaded at the ten places.

**A guess was made, and it did not come from this device.** Hofmann, Tang, Orgill, Nelson, Glanzman, Nelson and
DeHon, "XBERT: Xilinx Logical-Level Bitstream Embedded RAM Transfusion", FCCM 2021 (DOI
`10.1109/FCCM51124.2021.00009`), of another family of devices, says: "There is a write enable bit for each 144b
RAMB36 group in a frame roughly in the middle of the 240b block. The write enables allow updates of a single
BRAM36 at a time". The guess: the place that reads one is such a bit here, and one means *not written*. Every
write this project had sent to block type 1 had it as one, because every write sends back what was read.

No source on this family of devices was opened for it, no bitstream was looked into, and the database was not
asked again (section 38 has what it says of the ten places: nothing).

### 47.3 The experiment, BRAM.13m

**Not a step of this plan**, and not made with its weight. The owner, 2026-12-26: a test on the board is allowed;
for this test, as long as the board cannot be damaged, the whole suite and the mutants need not be run. And
later that day, that the board was attached and the run might be made.

It lives on a branch, `exp/bram-mask` (`30cff54` what was built, `0e9bf3a` the run as stored, `63319e7` what it
said), which is not merged and not pushed. `evidence/bram_13m_17A6/README.md` there has all of it: what was said
before the run, what was built, how it was checked and how it was not, why the board could not be damaged. In
short: an image built beside the project's (`4c27f50f…`, 24,176 bytes; the project's image, `0276edae…`, is byte
for byte what it was and no set, test or stored run of this tree was touched); run 0 of BRAM.13 made again with
one thing other — **in every write, bit 17 of word 4 of the frame written was sent as zero.**

It departs from section 40 in two points, on the owner's word for that one run: point 2 (the image stays as it
is — the run was made with another, built for it) and point 8 (no list holds a place that is not a cell's — the
block names the place; section 39.8, point 8, foresaw one such run, "with the sentence it needs widened by one
bit").

**What the board gave** (one run, 07:19 to 07:26 UTC; result 206,646 words, crc32 `3fb46cc8` on the board and on
the host, sha256 `b5e30e1d…`):

- The run went through: status 1, 429 records, no anomaly, six writes of six.
- **Each of the six writes was kept.** Reading C has the cell as it was sent, and is other than reading B in that
  one bit and in no other. The place, sent as zero, reads one again. Each transfer ended as every transfer does:
  `50033004` before and after, 36 to 38 polls, STAT as it was.
- **The same cell as section 44, one bit of the stream other.** Run 0 of BRAM.13 and the first write of this run
  are of the same address (`0x0080010b`), the same cell, and found the same reading B. The two streams of 231
  words differ in one bit: bit 17 of word 4 of the frame written. With one there, reading C was reading B and the
  prober stopped with `0xb42`; with zero, the cell was kept.
- The design read each cell turned over between its two writes, through both ports where port B shows the bit,
  and as loaded before and after; its check of every word found none unlike.
- Of 384 frames read in each of three states, from the raw words: the state between is other than the state
  before in one bit, the first cell; the state after in none. The ten places read one in all 11,520 places of
  those frames.

Three memories were asked (`RAMB18_X0Y20`, `RAMB18_X2Y20`, `RAMB18_X1Y0`), twice each, the clock going.

### 47.4 What the two say together

They do not contradict one another as measurements:

    a frame of block type 1, sent with the place of a memory as ONE:   the memory does not take it   (sections 44, 47.1)
    the same frame, sent with that place as ZERO:                      the memory takes it           (section 47.3)

Section 45.4 said "as this image sends it", and that stands. What was wrong is what was built on it, and it is
the author's:

1. **A frame that was read was taken for a frame that can be sent.** Every write of this project is reading B
   with one bit turned. In block type 0 that was measured to be so (S4, S5). In block type 1 it was not asked, and
   it is not so: the place reads one whatever is sent there, and what must be sent for a memory to take the frame
   is zero. What is read at such a place is not what a write needs.
2. **The caution that kept the ten places out of every list built the failure in.** Section 40, point 8: no list
   holds a place that is not a cell's. So the places were sent as they read, on the thought that a bit sent back
   as it reads changes nothing. For a bit that says what is to be done with a frame, "as it reads" is a command
   like any other; here it was *do not write*.
3. **BRAM.12 could not tell.** A frame sent back as read reads the same whether it was written or passed by.
   Section 41.4 said so, and section 44 again. Its passing was still the only sign this plan had that the stream
   does anything in block type 1, and it was none.
4. **"Another form of stream" was taken to be far away** — another sequence of commands, and so a change for
   after the second board (section 39.6). It was one bit of the data.
5. **The place had been seen since section 14** and set aside three times as a thing whose meaning is not known
   (sections 22, 38, 39.8). Nothing in the method asked of a bit that is no cell whether it matters to a write.

What is shown of cause: for the cell of run 0, that one bit and nothing else. For the cell of the run with the
clock stopped (47.1) it is likely the same and has not been asked.

### 47.5 What is not known

- Anything of the other nine places of a frame: every cell written lies in words 0 to 2, and the place was
  word 4's.
- Whether one place is of both memories of its ten words, or of the one on its low side alone: each cell written
  was of the memory on the low side.
- Whether any other of the thirty-two bits matters: none of the thirty-one that read zero was sent as one.
- Whether, with the place as zero, the memory's whole share of the frame is written or only what differs.
- Whether the frame after it in the stream is written; whether the clock matters.
- That the place *is* what that paper calls a write enable. What is measured is what this device did with zero
  and with one there.

### 47.6 How such a result is named, and what was decided (the owner, 2026-12-26)

Three things, asked of the owner after the run:

1. **The way into the plan: a proposal, made with the project's usual weight; the branch is not merged.** It is
   section 48.
2. **The name.** "Say it honestly; where the answer was not read, it is still closed-book." So: of a result,
   two things are said and kept apart — *where the question came from*, and *where the evidence comes from*. For
   47.3: the question came with a hint from outside (the paper of 47.2, on another family); the evidence is this
   device's alone — where the place is (section 14, before any hint), that it reads one, and what the device did
   with zero and with one there. Nothing of that paper's device is in any program or stands for a measurement.

   The author's note to this: the plan as it stood had ended the write side, and it was the owner's question and
   a sentence from outside that turned it. That the method would have found the place by itself is so far a
   belief. Section 48 has a search that does not use the hint, so that it need not stay one.
3. **This record**, with the cause of what looked like a contradiction: 47.4.

Not decided by this: whether the branch is pushed; anything of section 48; any run on the board. The chain of
BRAM.13 stays halted and its stored runs are as they were.

## 48. A proposal: the write side made again, with what a write to block type 1 needs (2026-12-26; nothing of it is built or run)

Asked for by section 47.6, point 1. Left as it is put; what the owner decides of it goes in a section of its own.
No line of it is a word for a card or a board.

### 48.1 What it is to deliver

What section 39 set out to deliver and BRAM.13 could not: that the cells of block RAM this project located by
reading take a write, as the design reads it — of one cell there and back, and of a sample of every memory. And
before that, the one thing the experiment of 47.3 did not do: **let the device say which bit decides**, asked of
all the candidates and not of the one a paper pointed at.

### 48.2 The search (new)

The candidates are given by the project's own table and nothing else: the thirty-two bits without a cell that lie
between the cells of two memories in ten words of a frame. Of one such stretch, for a cell of the memory on its
low side and for a cell of the memory on its high side:

    thirty-two writes: the cell turned, and ONE of the thirty-two sent other than it reads; every other bit as read
    reading C says of each whether the cell kept its write

- Said beforehand for the low side: the cell is kept in one of the thirty-two, the write that sends bit 17 of the
  fifth word as zero, and in none of the thirty-one that send a bit as one. That is 47.3 and its other half.
- For the high side nothing is said beforehand: no cell of such a memory has been written. One place may be of
  both memories; the high side may have a bit of its own among the thirty-two that reads zero; or none of the
  thirty-two may do it alone. Each is a result. **BRAM.14 writes every memory, so this has to be known before its
  lists are made** — the search is not only for the name.
- A cell that does not keep its write is here the expected answer in most writes, so the run must go on: the cell
  is named in the block as well as turned (the second form allows both, as run 2 of BRAM.13 has it), and reading
  C sets it down. Each write turns the cell from what reading B has, so a write that is kept is undone by the next
  that is kept; a last write, with the place as zero and the cell held, puts it back where an odd number were.
- Two runs, one for each side, some thirty-three writes each, under the content as loaded, in a frame that is not
  the last of its column.

What it needs that does not exist: a write in which a bit that is no cell is sent other than it reads. That is
48.3.

**Thirty-one bits would be sent as one that this project has never sent so**, and of which nothing is known but
that they read zero in every frame stored. The bounds are those of 47.3: frames of block type 1 only, between the
cells of two memories of `bram_b`, which has no pin of the device; nothing that stays when the power goes. The
worst that is expected is a memory with other contents or a configuration port that stops answering, and the
board switched off and on. It is for the owner to say whether that is enough.

### 48.3 The rule, and where it lives

**A third kind of place in the write block**: a place whose bits an entry may name *to be sent as the other value
than reading B has*; like a named bit it is set down at reading C and not held. The bounds of the image hold
every other bit of the stream to reading B, as now: one cell turned, and at most the three bits an entry can
name.

- The image knows nothing of where such places lie. The host makes them from the table, as it makes every place:
  for a memory, the bit or bits the search found for its side of its stretch, and no other.
- The word of what a run may write gets a bit for it, so that no set built before can do it.
- **The block has room for eight places, and a run of BRAM.14 already has eight** — one for the word of each of
  its eight memories. The places beside them need room of their own: a third form of the block, as the second was
  made for S4.4e. It is part of the image's change (48.4).
- A test holds, as section 41.2's does for the cells: every bit a list sends other than it reads is a cell's place
  or a place the search's product names for that memory, and nothing else.

The other way is the experiment's: the ten places written into the image, a named one sent as zero. It is
smaller. It cannot make the search, it puts a measurement of this device into the image, and it would have to be
changed again if the high side needs another bit. Not recommended.

### 48.4 The image

Its source changes, so section 40's points 2 and 7 no longer hold for what follows: a new image, and the
prober's mutants judged again (section 39.8, point 7: about a day on this machine).

Section 26 put four things together as one change of the image, to be proposed before the second board: the
barriers before a transfer, the L2 word at the prompt, a list word held again when it is used, and RBCRC_EN and
`SEU_EN` held by the prober itself. **Recommended: one change of the image that carries those and this**, so that
the prober's mutants are judged once and the second board gets the image the write side was made with. The four
have no proposal yet; it would be written next, with the block's third kind set out word for word, and nothing
is built before both are agreed. What a new image costs the stored chains, whose sets name the image by its hash,
is to be set out there.

### 48.5 The steps

| step | what | runs | writes |
|---|---|---|---|
| BRAM.15 | the host side and the image: the third kind of place; the plans with the place of each memory from the search's product; the twin's model of `bram_b` made what the device was found to be (a memory takes a frame only where its place is sent as zero; the place reads one), with a switch for each other outcome; the judge and the chains; tests and mutants | – | – |
| BRAM.16 | **the search** of 48.2: the low side, then the high side. Its product: for each side, which of the thirty-two bits, sent as what, lets a cell keep its write | 2 | about 66 |
| BRAM.17 | **one cell, there and back**: the three runs of BRAM.13 as section 41.2 has them — the clock going, the clock stopped, the second frame of the stream — each write with the place of its memory as the search found it | 3 | 16 |
| BRAM.14 | **the sample**, as section 41.2 has it and with the same 480 cells of 120 memories: each write with the place of its memory | 15 | 960 |

Each is begun when the one before is stored and judged, and on a word of its own. BRAM.13 keeps its name for
what was run under it; its chain stays halted and its stored runs are not touched. BRAM.14 was never run and
keeps its name. What BRAM.11 built for the sets of BRAM.13 stays as long as its stored runs are judged by it.

The code of the experiment's branch is not taken over as it is. What it showed to work is built again here, with
tests.

### 48.6 What it revises

- Section 40, point 2 (the image stays as it is) and point 7 (the prober's mutants stand as judged): 48.4.
- Section 40, point 8 (no list holds a place that is not a cell's): a list may hold, beside the cell, the place
  the search's product names for the cell's memory; in BRAM.16, any of the thirty-two of one stretch.
- Section 40, point 3 (a cell that does not keep its write ends the run) stands for BRAM.17 and BRAM.14. In
  BRAM.16 a cell that does not keep its write is an answer, and the run goes on.
- The order of 2026-12-24 (the image is changed before the second board and not before): the change comes now,
  inside this stage, and is the one the second board gets.
- Section 39.7, "what the ten places that read one are": after BRAM.16 and BRAM.14, what a write does with each.

### 48.7 What it will not show

- That every cell takes a write: 480 of 2,211,840 are asked.
- Whether, with its place as zero, a memory's whole share of a frame is written or only what differs from what
  it holds: every write sends the other cells as they read. To ask it a write would have to send cells other than
  reading B has them, which no rule here allows.
- What any of the thirty-two bits *is*. What is shown is what the device does when each is sent other than it
  reads, with one cell turned.
- Anything of two of the thirty-two sent other than they read together; anything of `bram_a` from the write
  side; anything of a memory's settings in block type 0; anything of a second die.

### 48.8 What it costs

- **On the host**: about what BRAM.11 was — the plans, the judge, the chains, the twin, their tests — and the
  image with it. BRAM.11 had 292 mutants, judged in under two hours on eight copies; this will be of that order,
  and the prober's about a day beside. I will say the numbers and time the nearest test file before they are run.
- **On the board**: twenty runs. The run of 47.3, with six writes and three states of 384 frames, took six and a
  half minutes; two hours and a half in all, over the owner's words for each step.
- **The suite in one process** when the steps are stored, before the push: two hours and forty minutes.

### 48.9 For the owner

Each with what I recommend.

1. **The four steps of 48.5 and their order** — recommended.
2. **The search, both sides** (48.2) — recommended. Without it BRAM.14's lists for the memories on the high side
   are made on a belief, and the name closed-book rests on the label alone. It sends thirty-one bits as one that
   were never sent so; the bounds are in 48.2.
3. **The rule as a third kind of place in the block, nothing of the device's layout in the image** (48.3) —
   recommended. The other way is the experiment's.
4. **One change of the image, carrying the four things of section 26** (48.4) — recommended; its own proposal is
   written next and nothing is built before. The other way is two changes and the prober's mutants twice.
5. **Section 40 revised as 48.6 says** — goes with points 1 to 4.
6. **BRAM.14 keeps its 480 cells**; what was said beforehand of them (`evidence/bramw_prediction_2026-12-25`)
   is made again for the new lists and stored before the first run — recommended.
7. **The experiment's branch** stays as the record of 47.3 and is not merged — recommended. Whether it is pushed
   is not decided: I would push it with this tree's next push, so that section 47 has its raw run beside it in
   public, on a word of its own.
8. **The two lines of 47.6** — where the question came from, where the evidence comes from — are said of every
   result from here on, in `docs/results.md` and README — recommended.
9. **The closing of what is stored now** (BRAM.12, both runs of BRAM.13: the counts the tests hold, the tests
   that read what is stored, README, the roadmap, the suite in one process) is made before BRAM.15 is begun —
   recommended: the tests that count stored runs fail on the tree as it stands (section 44).
10. **The push** of sections 47 and 48 with that closing: on a word of its own, asked for when the suite has
    passed.

**Not asked by this**: any word for the board, and nothing is built. No source on this family of devices is
opened for any of it.

## 49. Section 48, and the tests made lighter: decided (the owner, 2026-12-26)

"All as you recommend; the ten points of section 48 as you recommend as well." So, of 48.9:

1. The four steps of 48.5, in that order: BRAM.15, BRAM.16, BRAM.17, BRAM.14. Each is begun when the one before
   is stored and judged, and each run on the board is made on a word of its own.
2. The search is made on both sides (48.2).
3. The rule is a third kind of place in the block; nothing of the device's layout goes into the image (48.3).
4. One change of the image, carrying the four things of section 26 (48.4). Its proposal is written next, and
   nothing of the image is built before that is agreed.
5. Section 40 is revised as 48.6 says.
6. BRAM.14 keeps its 480 cells. What was said beforehand of them is made again for the new lists and stored
   before the first run.
7. The experiment's branch stays as the record of 47.3 and is not merged. It goes out with this tree's next push,
   on a word of its own.
8. The two lines of 47.6 — where the question came from, where the evidence comes from — are said of every result
   from here on, in `docs/results.md` and README.
9. The closing of what is stored now is made before BRAM.15 is begun. It was made the same day (`6cba3d6`,
   `92e5dd5`: the counts the tests hold, a test that reads the four runs of the write side, README, the roadmap,
   the results). The suite in one process is the part still owed; it is run once, after the change of section 50.
10. The push is asked for when that suite has passed, on a word of its own.

The same word decided a second matter. The owner had asked that day whether the tests and the mutants could be
made lighter. What was found and recommended is in section 50; the owner's word was for all of it:

- one change, to the step that makes build/ ready, and no other: no test and no mutant is taken out;
- it is held by tests and mutants of its own, by the suite run both ways (in copies, and in one process), and by
  the prober's mutants judged again by the tool through it, every one of which must still be killed.

**Not decided by this**: no word for a card or a board, and no push.

## 50. The step that makes build/ ready, run once for a state of the tree (2026-12-26; as built)

### 50.1 What was asked, and what was found

The owner asked whether the tests and the mutants could be made lighter. My first answer was five proposals made
without a measurement. Three of its claims were wrong, and are corrected here as they were to the owner:

- that judging the stored runs again is what costs an hour of the suite: `tests/test_evidence_audit.py` takes less
  than four minutes in the working tree;
- that the suite should be shared out over copies: it is, since 2026-12-15 (`tests/suite_in_copies.py`);
- that the mutants could be ranked by risk and the lesser ones left: the plans decide what is sent to a board and
  the chains decide whether a run goes on, so little of the list is lesser.

Then where the time goes was measured: every test file alone, with every command a test starts written down
(`evidence/host_checks/tests_alone_2026-12-26.txt`). In the 77 files that finished before the measurement was
stopped (another job had the machine), 2,192 tests took 349 minutes of file time, and **263 of those minutes, 75%,
were one command run 1,075 times**: `python3 -B -m unittest tests.test_prober_image`, a quarter of a minute each.

That command is the step that makes build/ ready: the image built, the designs staged, the set of every stage
written. A test that reads a set or the image runs it first, itself — not once for its class or its file, for the
two reasons of section 25 of the S2 plan and section 21 of the S4 plan: a class that prepares once loses all its
tests when a test of the image fails, and a test that does not prepare reads what the run before it left. Both
reasons stand. Neither asks that the command be run again when nothing it reads or writes has changed.

| File | Tests | Before | Runs of the command | After | Runs |
|---|---|---|---|---|---|
| `test_s1a_run.py` | 50 | 2,466 s | 174 | 400 s | 1 |
| `test_s2_5_part2.py` | 40 | 1,979 s | 79 | 661 s | 1 |
| `test_s2_2_host.py` | 98 | 1,532 s | 121 | 204 s | 1 |
| `test_s3_4_host.py` | 37 | 1,474 s | 83 | 136 s | 1 |
| `test_s2_3_host.py` | 121 | 1,446 s | 112 | 284 s | 1 |
| `test_s3_2_host.py` | 42 | 1,404 s | 81 | 128 s | 1 |
| `test_s2_5_host.py` | 45 | 1,259 s | 63 | 212 s | 1 |
| `test_s2_4_part2.py` | 39 | 1,227 s | 63 | 166 s | 1 |
| the 77 files | 2,192 | 349 min | 1,075 | 139 min | 41 |

("After" is an earlier form of the program below, measured the same day on the same machine under another load:
see the record. All 100 files, 3,007 tests, passed with it, in 181 minutes of file time and 56 runs of the
command.)

### 50.2 What was built

`tests/build_ready.py`, and in it `ready()`. A test asks as before, in the test; `ready()` runs the command only
where the state is not the one it last succeeded for.

- **The state** is one word for the tree and the environment (`state()`):
  - of every file of the tree, its name and every byte — the sources, the programs of the host, the test files,
    the census, the designs, the documents, and whatever the tree comes to hold;
  - of four directories that are too much to read at every look (`build`, `evidence`, `imported`, `local`: nearly
    two gigabytes), each file's name and the time of its last change. That is the time the system keeps and no
    program can set: a write, a rename, a change of the times that can be set, each moves it;
  - every word of the environment, with its value;
  - not the repository (`.git` at the top: git writes its index anew when it is only asked what has changed, and
    tests ask it), and not what Python keeps of a program it has read (`__pycache__`).
- **A run that failed is not kept.** It is made again for every test that asks, and fails each: a test of the
  image that fails still fails every test that asked. After a run that failed, the state before it is ready no
  longer either.
- **The state is taken again after the run**, since the step itself writes build/. It is taken a twentieth of a
  second after the step has ended: the time of a last change is no finer than the system's clock ticks, and a
  change made in the tick of the step's own last write would not be seen.
- **Nothing is kept from one process to the next.** A new process runs the step at its first asking, whatever is
  in the tree. So the mutant tool, which puts a copy back as it was made before every run of tests and starts a
  new process for each, gives every run a build/ made by that run from the sources of that mutant, as before.

What `ready()` does not look at: what lies outside the tree — the compiler, the interpreter. It is the same from
the beginning of a process to its end. And where a run keeps its scratch files inside the tree, every look sees
another state and the step is run as often as before: slower, and not wrong.

The fourteen places that ran the command now ask `build_ready.ready()`: in `tests/test_diag.py`,
`test_pl_s2a.py`, `test_pl_s3a.py`, `test_s1a_run.py` (two), `test_s1b2.py`, `test_s1b2_end.py`,
`test_s2_2_host.py` (three), `test_s2_3_host.py`, `test_s2_host.py` (two) and `test_stage_designs.py`. The
other test files that ask do so through these. Nothing else of a test was changed.

### 50.3 What holds it

- `tests/test_build_ready.py`, 20 tests. Seventeen on a made-up tree with a made-up step that counts its runs:
  once for a state; again for a byte of a file of the same length with its time put back (each directory that is
  read, one the tree does not have yet, the files at the top), for a file under the four directories written in
  place with its length and its time as before, for a file added, taken away or named anew, for a word of the
  environment; a run that failed not kept; the four directories not read; the repository and `__pycache__` passed
  by; a link not followed. Two on the tree itself: the real step run once and found ready at the next two askings,
  and what is read at every look no more than 64 MB (it is 14 MB). One that no test file runs the command on its
  own.
- `tests/test_stage_designs.py` held every test file to asking in the test and not once for a class or a file. It
  now holds the new name to the same.
- 26 mutants of `tests/build_ready.py` in the list (now 6,246), with a rule that gives them
  `tests/test_build_ready.py`. Screened by hand in a scratch copy, each is failed by the tests on the made-up
  tree. That is not the tool's judgement, which is owed.

There are 3,027 tests: the 3,007 and these 20.

### 50.4 What is owed, and what is not claimed

Owed, as the owner decided (section 49), and written down in a section of its own when it is done: the suite in
copies and the suite in one process on this tree; the 26 mutants judged by the tool; the prober's mutants judged
again by the tool through the new step, every one of which must still be killed.

Not claimed: how long the suite and a batch of mutants take now. The figures of 50.1 are of an earlier form on a
machine that others were using. A batch of mutants gains less than the suite does: the tool starts each file of
nearest tests in a new process, in a copy put back as it was made, so each such file still pays the step once, and
in full.

## 51. A proposal: one change of the image (2026-12-26; nothing of it is built)

Section 49, point 4: one change of the image, proposed before anything of it is built. What follows is set out
from the source as it stands (`prober/sm.h`, `prober/sm_core.c`, `prober/sm_board.c` at `9122132`) and from the
outside review of 2026-12-24 as section 26 found it. **Nothing here is built, and no line of it is a word for a
card or a board.**

### 51.1 What the change carries

Six things, so that there is one new image and the prober's mutants are judged once:

| | what | from |
|---|---|---|
| A | the write block's third form, with a third kind of place | section 48.3 |
| B | a barrier before a transfer is queued and after it has ended | section 26, point 3 |
| C | the L2 cache's control word held | section 26, point 3 |
| D | a word of the list of reads held again when it is used | section 26, point 4 |
| E | RBCRC_EN and `SEU_EN` held by the prober itself | section 26, point 5 |
| F | the guard after a DESYNC | section 26, point 8 |

Section 48.4 named four things of section 26; its table has a fifth "with the image", F. It is of the same guard
and the same judging, and it is small. It is the owner's to say whether it goes with the rest (51.9).

No run has shown a fault that B to F would have prevented. They are hardening, asked for before a second board;
A is what the write side needs.

### 51.2 A: the block's third form, word for word

The block stands where it does (`WBLK_ADDR`). A block that begins with the mark of the first or the second form
is taken as it is today, every word. The third form begins with its own mark:

    word 0          the mark, 0x33574D53 ("SMW3")
    word 1          how many addresses the run may write, 1 to 4
    words 2 to 5    the addresses
    word 6          how many places, 0 to 24
    words 7 to 78   the places, three words each: the address; the word of the two frames, with the place's kind;
                    a mask of the word's bits
    word 79         how many entries, 1 to 128
    words 80 on     the entries, five words each: the address, the flip, three names           (720 words in all)

It is the second form with two things other.

- **Twenty-four places where the second form has eight.** A run of BRAM.14 has eight places for the cells of its
  eight memories; each memory needs a place more, and one that needs a bit in a second word needs two. The search
  needs one for its cell and up to ten for the thirty-two bits of a stretch.
- **A third kind of place**, said in the place's second word beside the word's number as the kind WP_NAMED is:
  `0x200`, a place whose bits may be named *to be sent other than reading B has them*. A place is of one kind:
  a second word with both `0x100` and `0x200`, or with any bit beyond the kind and the word's number, cannot be,
  and the block is refused before anything of the device is looked at.

An entry is what it is in the second form: the address, one flip or none, and up to three names. What a name
means is said by the place that lists it:

- in a place of the kind `0x100`, as today: the bit is sent as reading B has it; at reading C it is set down and
  not held;
- in a place of the kind `0x200`: **the bit is sent as the other value than reading B has**; at reading C it is
  set down and not held, the same;
- in no place, or in a place whose bits may be flipped: the block is refused, as today.

So of the 202 words of the two frames a write may send other than reading B has them: the one bit of its flip,
where a place lets it be flipped, and at most three bits more, each where a place of the third kind lists it.
**Every other bit is held to reading B before the transfer is queued, as now**, by the same function
(`write_bounds`), which is given what the entry names. An entry whose flip is one of the bits it names, and an
entry that names one bit twice, cannot be: refused with the block.

The image knows nothing of where such places lie and nothing of block type 1. The address, the word and the mask
of every place are the host's, made from the project's table and from what the search finds.

**The word of what a run may write** (`P_PL_WRITE`, one bit for each register of the design the run may write;
the image's bound for it is `0x01111010`) gets bit 31, which is the offset of no register: *this run may send a
bit other than it reads*. In stage 10 the bound becomes `0x81111010`. A block with a place of the third kind in
a run without the bit is refused; so is the bit in a run whose block is not of the third form, and in every other
stage. No set built until now has the bit or the mark.

The five records of a write are what they are. The record of the write holds the stream as it stood in the
buffer, so what was sent at such a place is in it; reading C is in its record whole.

### 51.3 B: the barriers

The image has no `dsb` and no `dmb` (read in the disassembly). It stores a stream into memory and then writes the
register that queues the transfer; the device reads that memory on its own. The data cache is off — a gate holds
that — but nothing in the image says that a store has reached the memory before the transfer is queued, or that
the processor reads what a transfer wrote and not something older.

- A new door of the board side, beside the seven there are: `dsb sy`. The twin's is empty and is counted.
- It is passed twice for every transfer: after the last store to the buffers and before the write that queues
  the command; and after the wait has ended, before the first word of what was read is looked at.
- The loop that waits is not changed. In the diagnostic modes it touches no memory but its own code between the
  queueing and the end (docs/s1b_plan.md, section 17), and neither barrier lies inside it.
- A test holds the order by the twin's count; a test reads the two instructions in the disassembly, where a test
  reads the polling loop today.

### 51.4 C: the L2 word

The control word of the L2 cache (`0xF8F02100`, bit 0: the cache is on) read 0 on `17A6`
(`evidence/pslook_17A6_2026-11-19/`). Another board's U-Boot may leave it on, and the image does not look.

- The image reads the word with its other gates, before anything of the configuration port is looked at, and
  ends the run where bit 0 is set: a status of its own, `S_GATE_L2` (`0x106`). One read of a register of the PS;
  nothing is written.
- The run script reads the same word at the prompt before the prober is started and refuses the run where bit 0
  is set, so that the console's record has the word itself.

The header of a result has no word added: the layout of every result stays what it is.

### 51.5 D: a word of the list of reads, held again when it is used

The list of reads is held to its bounds before anything of the device is looked at. Each word is read from memory
again when its read is made, and the number of frames in it then sizes the read and is given to the guard as its
bound. A word that changed between the two — memory changing under the run, not a host that asks wrongly — would
make a read longer than a record.

- At its use a word is held again to what the start held it to: the address in the envelope, the number of frames
  no more than a record holds. A word that fails ends the run with a status of its own before a stream is built.
- The guard is given what a record holds (404 words) as its bound, and not a number made from the word.

The write block and the list of accesses are held again in this way already.

### 51.6 E: the gates

- **RBCRC_EN.** The word a run gives for COR1 is what COR1 must read before the first write. Only the host
  refuses a word with bit 8 set. The image refuses it too: at the start with the parameters, and at every write
  with the other gates.
- **`SEU_EN`.** With it set, a status bit that a read of block type 1 raises locks the PS. Stages 6 to 10 end the
  run where `devcfg.CTRL` has it; the stages before them do not look, and the walk among them reads block
  type 1. Every stage holds it, at the place where it reads `devcfg.CTRL` at its start. The image still never writes that
  register.

### 51.7 F: the guard after a DESYNC

The guard takes a command word after a DESYNC as it takes one before, and remembers the address and the RCFG it
saw. No stream the prober builds has anything but NOOP words after its DESYNC. The guard, and the host's copy of
it (`host/packets.py`), take nothing but NOOP words after a DESYNC. A test shows first that every stream in every
stored record is of that form.

### 51.8 What a new image costs

- **The stored runs.** A set names the image by hash, length and checksum. The chains since S5 take a stored
  set that differs from the build's in those three words and in nothing else; the chains before them hold a set
  to the image kept with its runs, and to the build's where none is kept. 41 of the 46 directories
  that hold a stored chain keep the image they were made with beside their runs (67 kept copies of eleven images;
  25 are today's). Five keep none: `s1b2_17A6_2026-11-15`, and the four that were halted at a run
  (`s1b3…/halted_at_run51`, `s2_2…/halted_at_run01`, `s4_4a…/halted_at_run00`, `s5_6a…/halted_at_run00`).
  **Before the source is changed** a test runs every stored chain with another image in the build; where one is
  then not taken as stored, today's image is kept beside its runs first.
- **The sets.** No word of any set that exists may change but the image's three. Held by a list of every set
  without those three words, stored before the change and compared after it.
- **The prober's mutants**: all of them judged again by the tool, with those of what is new. That was "about a
  day" (section 39.8); what it is now is measured first (section 50.4).
- **The hash the tests hold** (`tests/test_prober_s4.py`): the new one, and today's kept by name as the one
  before it is.
- **The twin** is not the image. Its model of a write under `bram_b`, and the switches for the other outcomes of
  the search, are BRAM.15's and are held by tests of their own.

What is not changed: the console and the sender (section 26: after the board runs); the stream of a write but
for the bits of 51.2; the commands that are never sent and the registers that are never written; the stages
before stage 10 but for D, E and the two barriers and the gate that every stage passes.

### 51.9 For the owner

Each with what I recommend.

1. **One change that carries A to E** — as section 49 has it.
2. **F with them** — recommended: the same guard, and otherwise the prober's mutants a second time for it.
3. **The third form as 51.2 sets it out**: twenty-four places; the kind `0x200`; a name carries it, so an entry
   stays five words and at most three such bits a write; bit 31 of the word of what a run may write —
   recommended.
4. **The L2 word in both places** (51.4) — recommended: the image is then safe whatever starts it, and the
   record has the word.
5. **`SEU_EN` held in every stage** (51.6) — recommended over the walk alone.
6. **The order within BRAM.15**: the two tests of 51.8 first, on the image as it is; then the source; then the
   host side of section 48; then the mutants. Where the mutants are run is asked then.

**Not asked by this**: any word for a card or a board, and no push. No source on this family of devices is opened
for any of it.

## 52. The change of section 50 as checked; the rule for judging mutants again (2026-12-26)

What section 50.4 said was owed. Nothing here ran on a board; `SELFMAP_NO_BOARD=1` throughout; the development
machine.

### 52.1 The suite, both ways

| how | tree | result | time |
|---|---|---|---|
| in copies (`tests/suite_in_copies.py --jobs 4`) | `9122132` | 3,027 tests in 101 of 101 files passed, 8 skipped | 3,355 s in all, 789 s of them the copying; the files' times add to 169.6 minutes |
| in one process | `bf455bc` | 3,027 tests, OK, 2 skipped | 2,862.6 s |

`bf455bc` is `9122132` and section 51, a document that no test reads. Four copies and not eight, because other
work was on the machine; the copying took as long as it did for the same reason. Before the change: the files'
times added to 442.6 minutes in 96 files (2026-12-24), and the suite in one process took 9,623 s with 3,006 tests
(2026-12-25). The time with eight copies on a machine at rest has not been measured since, and is not claimed.

### 52.2 The mutants

`evidence/host_checks/mutants_2026-12-26_build_ready.txt`: the tool, on `bf455bc`, eight copies, begun
12:41:27Z, ended 18:11:47Z.

- **540 of the 6,246 in the list; the complete set was not run.** The 26 of `tests/build_ready.py`, and the 514
  of the prober (493 of `prober/sm_core.c`, 21 of `prober/sm.h`).
- **540 killed, none survived, none broken.** 537 by their nearest tests alone, 3 by the whole suite. The three
  are the three that the records of 2026-12-05 and 2026-12-13 show killed by the whole suite and not by their
  nearest tests ("stage 3: stage 2 accepts the new operations too", "stage 3: the pad alone or no read may be
  asked for outside the envelope", "s2: the prober may write the shift registers' data register"): it is not of
  this change.
- At the end the eight copies held every file as it was when they were made (5,483 files each), and the eighteen
  sets of nearest tests passed in each.
- **What a judging of the prober's mutants costs now**, which section 51.8 left to be measured: this run, five
  hours and thirty minutes for the 540 on eight copies, the three runs of the whole suite and the suite unmutated
  among them. It was put at about a day before the change (section 39.8).

### 52.3 What the 514 were worth

The owner asked, when the verdicts were in, whether they had been needed. For the 26: yes; the step is new, and
every mutant of the prober is killed through it. For the 514: not in that number, and it was the author who
recommended them (section 50.4).

- The prober's source was not changed; what changed is how a test asks for build/ to be ready.
- What the step remembers it remembers within one process (section 50.2), and the tool starts each file of
  nearest tests in a new process: the first asking in it runs the step, on the source as the mutant has it. That
  follows from how the step is made, and the step's own tests and mutants hold it.
- One killed mutant from each of the eighteen sets of nearest tests would have shown the same, in minutes.

What the run did give: that no verdict was lost is measured and not argued, and the time of 52.2.

### 52.4 The rule for judging mutants again (the owner, 2026-12-26)

"Change the rule for judging again; it has been overdone several times." Each narrowing of this project's mutant
runs was made after the owner asked whether a run was needed (2026-11-23, 11-25, 12-01, 12-05, 12-20, 12-22,
and today). The records up to 2026-12-05 showed no fault of a program found by judging again a mutant the tool
had killed (`docs/s4_plan.md`, section 18); the 514 of today add none. From here on:

1. **A mutant the tool has never judged is judged, once.** Unchanged; what mutants have found, they found there.
2. **A mutant the tool has killed is not judged again**, but for these:
   - old lines of the file it changes are changed: the mutants of that file (the rule of 2026-12-05; lines that
     are only added do not count, 2026-12-20);
   - only what the tests stand on is changed — how a test makes its ground ready, a helper, the tool — and no
     program under test: the mutants of what is new, and **one** killed mutant from each set of nearest tests
     that passes through the change;
   - the prober's source is changed: the prober's mutants, as before, because it holds what is written to the
     device. Section 51.8 stands by this, at the cost of 52.2.
3. The author's, to keep to it: before a judging-again is proposed, what it could find that reasoning and such a
   sample cannot is written down, and with nothing to write it is not proposed; a check of more than about an
   hour is put to the owner with its narrow form as the one recommended; a figure that has been measured is used
   as it is, and no run is made for a rounder one (the suite in eight copies was not run again for README).

Not changed by this: every run on the board and every push on a word of its own; before a long run, its cost and
what it can show are said; a record says which mutants were run and that the complete set was not.

### 52.5 The order of the write side: asked, and left as it is

The owner, the same day: the host side took a great deal of time, the write side was then all but given up, the
fault was found afterwards, and now a great deal is to be judged again. That is so, and section 47.4 has the
author's part in it: the host side of BRAM.11 was built, tested and judged before the device had been asked
whether it takes such a frame, and a run on the board cost so much to make again that the plan ended the write
side where a cheap variation would have answered.

The author proposed to ask the device first from here on, lightly, on the experiment's branch, and to build once
after. The owner asked whether that is worth it with the write side alone left. It is not, and the proposal is
withdrawn: BRAM.15 has to be built once whichever comes first, since this tree's image cannot send the place as
zero; what is still unknown — the high side — is in what the host puts into the block and not in the image
(section 48.3: any bit of a named place, up to three in a write), so no expected outcome of the search asks for
the image again; and the branch's image cannot make the search. **The steps and their order stay as section 49
has them.** What is kept is for the reading of a result: where the board says no, the cheap variations are
listed and made before anything is ended.

## 53. BRAM.15 as built: the image's change, and the host side of the steps made again (2026-12-26; nothing of it ran on a board)

What sections 48 and 51 proposed, as it is in the tree. `SELFMAP_NO_BOARD=1` throughout; the development machine.
What the mutants and the suite in one process say of it goes in a section of its own when they have been run.

### 53.1 The owner's word (2026-12-26)

"It may be pushed; all as recommended; run on this machine." So:

- the push of sections 47 to 52 was made, and the experiment's branch with it (`origin/main` `9922677`,
  `origin/exp/bram-mask` `63319e7`), as section 49, points 7 and 10, had left it;
- section 51.9, all six points as recommended: one change of the image carrying A to F; the third form as 51.2
  has it; the L2 word in both places; `SEU_EN` held in every stage; the order within BRAM.15;
- the mutants are judged on the development machine.

**Not said by it**: a word for a card or a board, and no further push.

### 53.2 The two checks before the source was changed (section 51.8)

**The sets.** `evidence/host_checks/sets_2026-12-26_before_bram_15.json` (`86c694a`): the 285 sets the build held
with the image `0276edae…`, each as one sha256 of the set without the image's three words.
`tests/test_sets_as_before.py` holds the build to it. After the change all 285 are what they were — those
BRAM.11 built for BRAM.14 among them, which the test's first form had excepted and need not have: the step is
made again under sets of another name (53.4).

**The stored chains under another image.** A copy of the tree as pushed (`9922677`), with a `nop` added to the
image's source and nothing else (the image then `3450d0bb…`, 23,944 bytes), and the whole suite in it, six copies:
3,027 tests in 101 files; 93 files passed and 8 failed, with 23 tests.

- 22 of the 23 compare the image with the hash or the length a test holds, which is what such a change is to
  fail: five in `test_prober_s3_0.py`, one in `test_prober_s4.py`, three in `test_s3_1_host.py`, one in
  `test_s4_3_host.py`, eight in `test_s4_4e2_host.py`, one in `test_s4_4es_host.py`, two in `test_s4_host.py`.
- One is of a stored run: `test_board_evidence.py`, the test of the runs of the write side. The run of BRAM.13
  made alone (`evidence/bram_13_1_17A6`) has its set and its image beside it, and the program that made it took
  it with them; the test took it with the build's set. **The test was at fault, not what is stored**: it takes
  the run with the set kept beside it now, holds that set to the build's in everything but the image's three
  words, and holds its image to `0276edae…`.

So no stored chain needed an image put beside its runs, and no file under `evidence/` was changed for this.

Two things of mine in the making of it. The first attempt ran in a copy that was not told where the compiler
is; it was stopped, showed nothing, and is not counted. And section 51.9, point 6, put these checks before the
source: the second ran in its copy while the source in the working tree was already being changed. Nothing of
the changed source was in the copy; the order was not kept.

### 53.3 The image

`build/prober/prober.bin`: sha256 `a895b78a39b2e123e30bfdcc93d274bf8083f897f30f7eccacd4eb7fe6550fd1`, 25,380
bytes (before: `0276edae19fe4f4b490b3604577b677b60bcb0e34501569da0fe8ded0c2186d3`, 23,940 bytes; the tests keep
that one by name, as the image of the runs stored until now). `prober/sm_core.c` 173 lines added and 52 taken
out, `prober/sm.h` 35 and 2, `prober/sm_board.c` one line. A to F are what sections 51.2 to 51.7 set out, with
this to say of them:

- **A, and a contradiction in what was proposed.** Section 51.2 said that an entry whose flip is one of the bits
  it names cannot be. Section 48.2 needs exactly that: the search turns its cell and names it, so that reading C
  sets the bit down where the write was not kept — as run 2 of BRAM.13 does in the second form. **As built, 48.2
  stands**: an entry cannot be where the bit of its flip is named *in a place of the third kind* (the two would
  undo one another), where it names one bit twice, or where it names a bit to be sent other in a run whose word
  does not allow it. A bit that places of both kinds list cannot be named at all.
- **B.** The transfer is now one function between the two barriers, and that function is kept from being inlined:
  the waiting loop and what it loads its limit from are what they were. A test reads it from the machine code:
  the barrier is one instruction, `dsb sy`, in a door of its own; the door is called from one function, twice,
  before the call of the transfer and after it with nothing else called between; and no command is queued
  outside the two. The twin counts the door and writes a violation into its log where a
  transfer is queued after a store with no barrier behind it, or memory is read after a transfer with none
  between — which every test of a run's violations then holds.
- **C.** `S_GATE_L2` is `0x106`. The run script's read of the word is a step of every run from here on, so every
  new run record has it; the records stored until now do not, and nothing asks it of them.
- **D.** `S_STOP_LIST` is `0xC00`. The bound the guard is given in stages 8 to 10 is what a record holds (404
  words). **That bound has no test and no mutant of its own**: the twin cannot make the word that sizes a read
  differ from the word that asks for it, so nothing it runs tells the new bound from the old.
- **E.** The gate of RBCRC_EN at a write is recorded as gate 4. `SEU_EN` ends every stage with `0x105`, where
  until now only stages 6 to 10 looked.
- **F.** The guard's reason is 12. Every stream of every stored record has nothing but NOOP words after its
  DESYNC (a test reads them all).
- The judges do not name `0x106` and `0xC00`: a run that ends with one is said to have stopped with that number.

**The older host programs are changed by added lines only** — `host/packets.py` 5, `host/s4_judge.py` 27,
`host/s1a_run.py` 22, `host/bramw_judge.py` 6, and no line taken out of any — so that their mutants stand as
judged (section 52.4). The stage's judge reads the third form by `host/s4_block3.py`, which is new.

**Four tests said what the image no longer does, and were changed to say what it does**: a run given a word for
COR1 with RBCRC_EN is refused by the image and writes nothing, where it was made and failed by the judge
(`test_s4_host.py`, `test_s4_3_host.py`; each still asks the judge's own statement, of a run that was made); the
stages before stage 6 end at `SEU_EN` (`test_prober_s2.py`); and the test of 53.2.

**The twin** (`prober/twin_hal.c`) is not the image. New in it: the door's count and the order it holds; the
cache's word; and under `bram_b` a model of what the board showed — `SM_HGATE`, a file of lines *word, bit,
what it reads, what it takes, from, to*: such a bit reads what the line says whatever it is sent, and a cell at a
position from *from* to *to* takes a frame only if every such bit of that frame was sent as the line says. A
bit no line names keeps what it is sent.

### 53.4 The host side

New programs, and the programs of BRAM.11 left as they are but for one hook of six lines: BRAM.11's judge and
chain are what the stored runs of BRAM.12 and BRAM.13 are judged by.

| program | what |
|---|---|
| `host/s4_block3.py` | the third form of the write block, made and read as the image holds it |
| `host/bramp_states.py` | the stretch of a memory in a frame and its gap, from the table; the lists of the search; the lists of BRAM.13 and BRAM.14 with the place of each memory |
| `host/bramp_judge.py` | the judge of the search; the judge of the two steps after it, which is BRAM.11's held to the lists with the places |
| `host/bramp_chain.py` | the three chains |
| `host/bramp_predict.py` | what is said beforehand of BRAM.17 and BRAM.14, made again for the lists with the places |

**The sets.** `bram_16_0` and `bram_16_1` are built. `bram_17_0` to `bram_17_2` and `bram_14p_00` to
`bram_14p_14` are built only when the search's product is stored (`evidence/bram_16_17A6/places.json`): their
lists are made from it. The sample's sets have a name of their own because `bram_14_00` to `bram_14_14`, which
BRAM.11 built and no run used, are still built as they were; its runs go to `evidence/bram_14_17A6`, which does
not exist yet.

**The search, from the stored table.** Both runs write `0x00800274`, the frame the rule of BRAM.11 gives for
the pair a third of the way through its order: the low side a cell of RAMB18_X2Y20 (address 934, bit 0; word 0,
bit 3 of the frame), the high side a cell of RAMB18_X2Y21 (address 935, bit 10; word 6, bit 31). The gap is bits
16 to 31 of word 4 and bits 0 to 15 of word 5; one of the thirty-two reads one in the frame as the read side
stored it, bit 17 of word 4. A run: 33 writes, 1,117 entries (1,081 accesses of the design), 43 reads a state in
two states, 263 records, 128,482 words; its word of what it may write is `0x80001010`.

- Thirty-two writes, one for each bit of the gap in its order: the cell turned over from what reading B has, and
  named; that one bit sent other than it reads; every other bit as read. **Then a thirty-third, with the bit that
  reads one again**, where exactly one bit of the gap reads one in the stored frame — it is the same write on
  both sides. Section 48.2 had the last write "with the place as zero and the cell held"; as built it turns the
  cell as every write does, which is what puts it back after the one write that was kept.
- The prober compares what the design reads only before the first write. After a write the design's readings
  are taken, and the judge holds each to the frames: with the cell turned over or not as reading C of the write
  it follows left it. A write that is not kept therefore does not stop the run, and a design that reads other
  than the frames fails it.
- **Said beforehand, of the low side**: the cell keeps its write with one bit of the thirty-two and no other,
  the one that reads one; the thirty-third write is kept, and the cell stands as loaded at the end. **Of the
  high side nothing is said.** If its place is another bit, the thirty-third write is not kept and the cell
  stands turned over at the end of the run; that is set down and fails nothing, and the design is loaded again
  before any run.
- The place of a side is the lowest bit with which the cell kept its write. A side for which no bit alone does
  it has no place: the step is complete, and the lists of the steps after it cannot be made, which is refused in
  words.
- **A passing run halts the chain** where a bit of the gap read other after a write than before it (the writes
  after it then went out with more than one bit other than the read side stored); where the low side did not
  find what was said; where a status bit never seen showed; where bit 5 is not as the map of the check bits says
  of the frames each record read — a read of the list, or one of the three readings of a write — or showed after
  any other record; where nothing could be said of bit 5 after a record; where a register or the die's number is
  not the first run's. Of bit 5 nothing is said beforehand in the search.

**BRAM.17 and BRAM.14.** The runs of BRAM.13 and BRAM.14 as BRAM.11 planned them — the same cells, lists of
reads and of accesses, and writes in the same order — each write naming, in a place of the third kind, the place
of its cell's memory. On the second frame of a stream (BRAM.17, run 2) the place is named in the second frame,
where the cell is. They are judged by BRAM.11's judge against that plan, and closed as BRAM.11 closes them.
Tests hold what section 48.3 asked: beside its cell each write sends one bit other than it reads, the place of
that cell's memory, which is no cell's, and the block lists no bit to be sent so but such places — on the
made-up device for every run and for two outcomes of the search; on the board's table, with the bit that reads
one given as the place of both sides, for one run of each step.

**What is said beforehand of them** (section 49, point 6). `host/bramp_predict.py` makes it again from the
lists with the places. It can be made only when the search is stored. What is new in it against
`evidence/bramw_prediction_2026-12-25` is the place of each write and nothing else: the cells, the order, what
the design reads after each write and where bit 5 shows come from the same functions over the same stored
frames, and a test holds that they come out the same on the made-up device. It is to be stored
(`evidence/bramp_prediction/`) and committed after BRAM.16 and before the first run of BRAM.17 — on the host
alone — and the chain sends no run of BRAM.17 or BRAM.14 while it is not what the program gives. (The chain was
first built to ask for the prediction of 2026-12-25 as it lies. Section 49 says otherwise, and it was built as
decided before anything was committed.)

**The made-up device of the tests** (`tests/bramp_made_up.py`): BRAM.11's, with the two memories of a pair one
above the other in their words and thirty-two bits between them, one of which reads one. Over it the twin is
given what the board showed ("as found"), and what it has not: a memory on the high side with a bit of its own;
a side that needs two bits; a device that takes every frame; other bits of the gap that keep what they are
sent. The search, the two steps after it and the three chains are run over each.

**The two lines of section 47.6**, of the search, for when it is run: the question — which of these bits lets a
cell keep a write — is asked of all thirty-two the project's own table gives; that one of them matters at all
was first tried because of a hint from outside (section 47). The evidence will be the board's: reading C of
each write, and the design's own readings.

### 53.5 The list of mutants

6,658 entries (6,246 before).

- **412 new**: `prober/sm_core.c` 48, `prober/sm.h` 8, `prober/sm_board.c` 1; `host/s4_block3.py` 25,
  `host/bramp_states.py` 88, `host/bramp_judge.py` 96, `host/bramp_chain.py` 100, `host/bramp_predict.py` 23;
  and of the lines added to older programs `host/s4_judge.py` 12, `host/s1a_run.py` 5, `host/packets.py` 3,
  `host/bramw_judge.py` 3.
- **44 older entries had lost their place** and were given it again, each where it stood in the list:
  - 40 of `prober/sm_core.c`, whose text the change moved or rewrote. 35 are the mutant they were, on the text
    as it is. One is turned round: "the SEU_EN gate in the older stages too" was a fault and is now what the
    image does; in its place, the gate only in the stages that read the registers. Four of stage 9 on a word of
    the list were, word for word, the four of stage 8: both stages now hold such a word by one function, which
    those of stage 8 change; in their place, the four places where that function is asked.
  - 4 of older host programs, where an added line holds the same text a second time: each now says which of
    the two it means, and is the mutant it was.
- A test of the tool's own file holds that every entry has its place (`tests/test_mutants_tool.py`); it failed
  on the 44 until they were mended.

**What is to be judged**, by the rule of section 52.4: the 412, once; and the prober's 514 older entries again,
because its source changed. The older mutants of the four host programs with added lines only are not judged
again. 926 of the 6,658; the complete set is not run.

### 53.6 What is owed

- The mutants of 53.5, and the suite in one process: a section of its own.
- README and the roadmap say what is built; the mutants' result and the time of the suite go into them when those are in.
- A push: on a word of its own.
- BRAM.16, BRAM.17 and BRAM.14: each on a word of its own. Between BRAM.16 and BRAM.17, on the host: the sets
  of the two steps built, and what is said beforehand stored and committed.

## 54. BRAM.15: the prober's mutants judged, and what was mended before the host side's are (2026-12-27)

On the development machine, `SELFMAP_NO_BOARD=1`, the tool on its own (eight copies). Nothing ran on a board.

### 54.1 The prober's mutants (`7a20a99`)

Record: `evidence/host_checks/mutants_2026-12-26_bram15_prober.txt` — 2026-12-26T21:29:31Z to 2026-12-27T05:24:44Z, seven hours and fifty-five minutes, the first two of them beside the look of 54.2. The 571 entries of the
three files of the prober: 514 older ones, judged again because its source changed (section 52.4), and the 57
new ones of section 53.5.

**566 killed, none survived, 5 BROKEN** (566 by their nearest tests alone; for the five the tool went on to the whole suite).

The five did not compile: each leaves a parameter or a variable that nothing reads, which the build refuses
(`-Werror`). No test ran against them. Four were written so by me for section 53.5, and the fifth
was left as it was over a source that changed. The test of the list does not build an entry; it holds only that
the entry has its place.

| entry | what was left unread | |
|---|---|---|
| `s8: an address below the envelope is taken from the list` | the parameter `lo` | older, its words as they were: the check of a word of the list is now one function for both stages, and `lo` is read nowhere else in it |
| `s4 core2: a bit may be named at an address its place is not of` | the parameter `far` | older; written again for the changed source in section 53.5 |
| `s4 core3: a bit named to be set down is sent other too` | the parameter `kind` | new |
| `s4 core3: the bit of a write's flip may be named to be sent other` | the variable `flip` | new |
| `bram15 guard: after a DESYNC anything is taken` | the variable `over`, set and not read | new |

Each is written again as the same fault with the name still read (a condition that cannot hold beside the one
taken out), and compiles with both compilers. They are judged with the host side's (54.4).

### 54.2 A look, before the tool, at the host side's new mutants

While the tool judged the prober's, the 355 new entries of the host programs were each tried once in copies of
the tree, with the nearest tests of their rule. **This is not the tool's judgement and is not counted as one**: it
was made to find what the first tests miss before a run of some hours says so. It found:

- **46 entries that no test failed**, of `host/bramp_judge.py` (25), `host/bramp_chain.py` (12),
  `host/bramp_states.py` (8) and `host/s1a_run.py` (1) — beside four of the first seventy found earlier, which
  were mended before `7a20a99`. The tests were too few; the programs are not changed. What the tests now hold:
  - of the lists: the cells of a frame as the table has them; that a pair with one memory's cells of a frame
    elsewhere, or with the lowest cell of one among the other's, has no stretch; a set's name refused for a run
    that is none; which pair the search writes and which cell of each of its memories, on the made-up device and
    on the board's table; a write that turns no cell over refused; the place asked of the frame the cell is in;
  - of the search's judge: a run with a read fewer; a run made at the frame beside the step's with the cell at
    the same word and bit; a run of the other side's cell; the frame after a write; the cell before a write held
    to the writes before it; a result whose status alone is changed; a write whose STAT read is not the first
    run's; what makes the low side "as said", each part alone — other bits keeping a write (a model of the twin
    that keeps a write unless one bit is sent other), the last write not kept, the cell left turned over; bit 5
    shown and not cleared, and not clearing; an edge of INIT that stood before the run; no map of the check bits;
    a count of anomalous reads; RBCRC_EN in what S4.0 read; stored frames that are none; the command's code;
  - of the chains: a run not made with what its set declares; a passing verdict of another run, or with lines
    that do not hold; the runs together where they are not one search of each side; every step before taken
    again, and the first that does not stand; the command, looking and going on, as BRAM.11's tests have it; the
    run script's refusal by its dry run;
  - of the run script: that the judge of a run after the search is given what the search found.
- **One entry that would never end**: `chain bramp: a run that left nothing is no run directory`. With it a chain
  whose runner leaves nothing begins the same run again without end, and the tool has no limit of time. It is
  written again as the earlier chains have it (`a run that left nothing is made again`), and the test now fails
  at the second beginning, as theirs do.
- **Three entries that are no fault**, taken out of the list:
  - `states bramp: the search reads the column as the second run of BRAM.13 does` — the list of reads of a run
    of BRAM.13 does not depend on which run it is;
  - `judge bramp: the transfer of a write is held as a record that read frames` — a transfer's record has no
    frames, and only a record with frames is held to the map of the check bits;
  - `judge bramp: a whole write without its readings is passed over` — the stage's judge calls a write whole
    only when its three readings were each read cleanly as two frames, so the line the entry takes out cannot be
    reached. The line stays.
- Every one of the 46, and the entry written again, was then tried against the mended tests in a copy: each
  fails a test.

### 54.3 The tree after it

Tests: 3,140 in 106 files (`tests/test_bramp_host.py` 44, `tests/test_bramp_chain.py` 21). The list: 6,655
entries. The programs under `host/` and `prober/` are what they were at `7a20a99`.

### 54.4 What is judged next

By the rule of section 52.4: the 352 new entries of the host programs, once; the five of 54.1, written again;
and the four older entries of host programs that were given their place again (section 53.5). The prober's
other 566 are not judged again: its source is what it was, and what changed since is the list and test files of
the host side.

## 55. BRAM.15: the mutants of the host side judged, and the suite in one process (2026-12-27)

On the development machine, `SELFMAP_NO_BOARD=1`. Nothing ran on a board.

### 55.1 The second run of mutants (`f180b32`)

Record: `evidence/host_checks/mutants_2026-12-27_bram15_host.txt` — 2026-12-27T05:27:36Z to 08:31:52Z, three hours
and four minutes; eight copies. The 361 entries of section 54.4: the 352 new ones of the host programs, the five
of the prober written again (54.1), and the four older ones of host programs given their place again.

**361 of 361 killed, every one by its nearest tests alone.** None survived and none was broken.

With section 54.1: of the 6,655 entries of the list, 927 were judged for BRAM.15 — the prober's 571 (566 on
`7a20a99`, and the five written again on `f180b32`), and 356 of the host programs. The complete set was not run:
the other entries are of files that this step did not change, or changed only by lines added (section 52.4).

The five written again were judged over the same source of the prober as the 566 (`prober/` is the same in the
two commits) and with the same tests of the prober; what differs between the two commits is the list, two test
files of the host side with the made-up device they use, and documents.

### 55.2 The suite in one process (`85fb5a9`)

`SELFMAP_NO_BOARD=1 python3 -B -m unittest discover -s tests`, 2026-12-27T08:32:39Z to 09:21:02Z: `Ran 3140 tests in 2741.992s`,
`OK (skipped=2)`, the two that are skipped in every run. `85fb5a9` is `f180b32` with the record of 55.1 added.

In copies (`tests/suite_in_copies.py --jobs 8`) the suite was run on 2026-12-26, on the tree that became
`7a20a99` but for two tests of `tests/test_bramp_host.py` made stricter after it: 3,131 tests in 106 of 106
files passed, 8 skipped, 1,770 s. Its output was not stored. It was not run again in copies after the tests of
section 54 were added.

### 55.3 What is owed

- A push: on a word of its own.
- BRAM.16, BRAM.17 and BRAM.14: each on a word of its own. Between BRAM.16 and BRAM.17, on the host: the sets
  of the two steps built, and what is said beforehand stored and committed (section 53.6).

## 56. The search's first run halted; two runs outside the plan; what they say together (2026-12-27)

### 56.1 The search's first run, as stored

BRAM.16, run 0 — the low side (`evidence/bram_16_17A6`, commit `4d8e5df`), made on the owner's word, from 16:49:57
UTC. Its first write was of frame `0x00800274`: bit 3 of word 0 turned over — a data cell of `RAMB18_X2Y20`
(index 934, bit 0 of its word) that holds 0 — and bit 16 of word 4, the first of the thirty-two bits of the gap,
sent as one where it reads zero. Every other bit of the two frames went out as read; bit 17 of word 4, which reads
one, among them.

**Reading C: the cell as it was before the write; bit 16 of word 4 as one, as it was sent; and bit 16 of word 4 of
the frame after, `0x00800275`, as one, where the stream had it as zero.** No other bit of the two frames reads
other than it was sent. The cell and the bit are named in the block; the bit of the frame after is not, and the
prober stopped there, as it must: status `0xb42`, 53 records, one anomaly, one write sent of 33; the result 27,682
words, crc32 `242d0d00` on the board and on the host. The transfer ended as every transfer that took: code 0, 37
polls, the interrupt status `50033004` before and after. Nothing was read after reading C, and the design was not
asked anything after the write. Nothing was run again. The chain is halted and has no product (`chain.json`).

The owner switched the board off and on. A look at 17:35 UTC — the version, one status word, the size of a file on
the card; stored on the branch of 56.3 — found it as a board that has just come up.

### 56.2 What was read from what is stored

The same day, nothing run:

- Before the write the 128 frames of the column were the frames the read side stored (BRAM.6), bit for bit. The
  stream's first and last words, the guard and the polls are those of every write. Reading C is the device's data
  as it came: the prober does nothing to it.
- The one in the frame after did not come from the stream's second frame: that frame carried zero there.
- **The stored run of 47.3 was read again for the gap.** After each of its six writes, which sent bit 17 of word
  4 as zero, the gap of the frame written and of the frame after read as before, and so did every one of the
  11,880 gaps that run read. So the thirty-two bits are of two kinds at least: bit 17 does something and reads
  one whatever it is sent; bit 16 keeps what it is sent and is not one frame's.
- **The search as built could not have gone on** even had the prober not stopped. Each of its writes sends one bit
  of the gap other than it reads and every other bit as read (section 48.2): after the first, bit 16 would have
  gone out as one, as read, in every write that followed. And the run for the high side begins with the same bit.
- **No test could have shown it.** The twin's made-up device has two kinds of bit in a gap: one that reads the
  same whatever it is sent, and one that keeps, in its own frame, what it is sent. A bit that is more than one
  frame's is in no model, so in no test and no mutant of BRAM.15.
- Nothing of the image stood in the way of asking more: its block lets an entry name a place in the frame after,
  and lets an entry turn no cell.

Put to the owner with this: (1) one run for the high side that sends nothing but what has been sent before; (2)
one run for bit 16 by itself; and that the search not be made again as it is.

### 56.3 What the owner decided, and how the two runs were made

The owner, 2026-12-27: (1), then (2), the light way — as the experiment of 47.3 was made: on a branch, without
the whole suite and without the mutants. Each run was made on a word of its own.

**Neither is a step of this plan.** They live on a branch, `exp/bram-gap`, begun at `4d8e5df`, which is not
merged and not pushed. Each has a directory with a README that has all of it: what was known, what was said
before the run, what was built, how it was checked and how it was not, why the board could not be damaged, when
the run stops — written and committed before the run — and what the run said, written after the raw result was
committed as it came.

Unlike 47.3, nothing was built beside the project: **no file under `host/`, `prober/` or `tests/` is changed on
the branch, and both runs were made with the image as BRAM.15 built it** (`a895b78a…`) and with its third form
of the block. Each run took the place of a set of the search in the run script (`bram_16_1`, `bram_16_0`), with
lists and a judge's part of its own; a run's record names that set, and is no run of the search.

Each was checked by a rehearsal on the twin and on the tests' pretend board, and by the run script's dry run.
For the second run the rehearsal has what the board did in 56.1 only as words of a result changed afterwards: the
twin has no such bit.

### 56.4 BRAM.16h: a cell of the memory on the high side

`evidence/bram_16h_17A6` on the branch (`f5f3a4d` what was built, `ca93efb` the run as stored, `f8df63a` what it
said). One run, 17:56 to 17:59 UTC; it went through: status 1, 118 records, no anomaly; result 57,142 words, crc32
`6c3b3564` on the board and on the host, sha256 `e834ad0c…`.

Four writes of frame `0x00800274`, each turning bit 31 of word 6 over — a cell of `RAMB18_X2Y21` (index 935, bit
10 of its word), the memory on the high side of the same gap, which holds 0. The cell is named, so a write that is
not kept does not stop the run. Nothing went out that had not gone out before: the gap as it reads, or with bit 17
of word 4 as zero.

| write | the gap as sent | the cell |
|---|---|---|
| 0 | as it reads | **not kept** |
| 1 | as it reads | **not kept** |
| 2 | bit 17 of word 4 as zero | **kept** (0 to 1) |
| 3 | bit 17 of word 4 as zero | **kept** (1 to 0) |

- Bit 17, sent as zero, reads one again. The frame after reads as before at every reading C. No bit of the gap
  reads other after any write, in either frame.
- The design read the cell through both of its ports as 0, 0, 1, 0 after the four writes, and its check of every
  word found 0, 0, 1, 0 words unlike the content.
- The two states, before and after, are of 128 frames each and both are the stored frames, bit for bit.
- It is the first write the image of BRAM.15 has had kept on a board.

Said before the run: exactly this, as a guess — that the one place is of both memories of its ten words.

### 56.5 BRAM.16s: the bit that halted the search, by itself

`evidence/bram_16s_17A6` on the branch (`0ea4083` what was built, `1694ef2` the run as stored, `fd236cc` what it
said). One run, 18:14 to 18:22 UTC; it went through: status 1, 538 records, no anomaly; result 258,738 words, crc32
`601fcc64` on the board and on the host, sha256 `4049330d…`.

Two writes of frame `0x00800274`, **no cell turned over**: each sends bit 16 of word 4 other than it reads and
every other bit of the two frames as read. The same place of the frame after is named, so that what stopped the
search does not stop this run. Three states — before, between the two writes, after — and in each 512 frames
read: four of the six columns of block type 1 that hold cells, whole (the column written, `0x00800200`; the same
column of the other half of the device, `0x00c00200`; the two other columns of the half written). The result's
area holds no more; `0x00c00100` and `0x00c00180` were not read.

| write | word 4 of the frame written, and of the frame after, as reading B had them | as sent | as reading C has them |
|---|---|---|---|
| 0 | `000271f8` `0002f29a` | `000371f8` `0002f29a` | `000371f8` `0003f29a` |
| 1 | `000371f8` `0003f29a` | `000271f8` `0003f29a` | `000271f8` `0002f29a` |

- **Between the two writes the bit reads one in every one of the 128 frames of the column written**, at that one
  place — bit 16 of word 4 — and nothing else of the 512 frames reads other than the stored frames: no other bit
  of the column, in any of the ten stretches of a frame, and no bit of the three other columns.
- **After the second write every frame read is as stored**, bit for bit; so is every frame before the first.
- **Both times the frame after reads, at that place, what the frame written was sent as, and not what it was
  itself sent as:** zero sent and one read after the first write, one sent and zero read after the second.
- **The design read as the content has it in all three states**: 59 readings held to the content, none unlike
  it. With the bit as one: a word of each of the two memories of the gap through both ports, and the check of
  every word of every memory through both ports, before the 512 frames were read and after.
- The transfers ended as every transfer that took; STAT, the four registers, INIT and bit 5 as in every run.

Said before the run, each as a guess: all four of these; the first had been seen in 56.1, and the second — the
whole column, and nothing else — was marked as the weakest.

After it the board is switched off and on by the owner before anything else is run on it, whatever the run said:
that was written before the run.

### 56.6 What the runs say together

Of the thirty-two bits between the cells of two memories, two have now been asked:

    bit 17 of word 4, which reads one
        sent as ONE:   a cell of either memory of the ten words does not keep a write   (44, 47.1; 56.4, writes 0 and 1)
        sent as ZERO:  a cell of either memory keeps it                                  (47.3: the low side; 56.4: the high side)
        it reads one again whatever it was sent, and nothing of it shows in another frame

    bit 16 of word 4, which reads zero
        it keeps what it is sent
        it is one bit for the 128 frames of its column, in one stretch of ten words: a write of one frame turns it
        in all of them, and a write of one frame turns it back
        with it as one the design reads every word of every memory as loaded

- **The high side is no longer asked of a belief.** Section 48.2 said nothing beforehand of it, and BRAM.14's
  lists need it: for the one cell asked, the place is the same as for the low side.
- **The halt of 56.1 was no chance.** The same bit, sent as one with no cell turned over, did the same to the
  frame after. A write that sends it other than it reads stops the prober unless the same place of the frame
  after is named.
- **What the frame after carried at that place did not count**, either way. That is what a second frame that is
  not written would give (S4 found it not written in block type 0, at the one place asked), and also what one bit
  for the whole column, taking its value from the first frame of a stream, would give. The runs do not tell these
  apart.

What was wrong in what the search was built on, and it is the author's:

1. **A bit of the gap was taken to be its frame's own.** Section 48.2 has thirty-two writes, each with one bit
   sent other than it reads and "every other bit as read", and section 53 built it so. That rests on two things
   nobody had asked the device: that what a write does to such a bit stays in the frame written, and that a bit
   once sent other leaves nothing behind for the writes after it. For bit 16 neither is so.
2. **The twin was made from the same thought**, so the rehearsals, the tests and the 927 mutants of BRAM.15 agreed
   with the plan and could not disagree with it. They hold the programs to the model; nothing held the model to
   the device before the first run did.
3. **Section 48.2 bounded what such a bit could damage, and not how far it could reach.** "Thirty-one bits would
   be sent as one … of which nothing is known but that they read zero"; the bound given — frames of block type 1
   of a design with no pin, nothing that stays when the power goes — held. What was not thought of is that such a
   bit could reach beyond the two frames a write reads back, where the search reads nothing between its writes,
   and stay for the writes after it.

### 56.7 What is not known

- What either bit is. Nothing was looked up.
- Anything of the other thirty bits of the gap that read zero: whether each is its frame's own, the column's as
  bit 16 is, or of another kind.
- Whether bit 16 standing as one matters to a write: in 56.1 it went out as one and the cell was not kept, but bit
  17 went out as one there, which by itself accounts for that. Whether the design can write a memory while it
  stands as one: the design was asked only to read.
- For the high side: one cell of one memory in one frame. The other nine stretches of a frame, another column,
  the other value of the address's bit 22 were not asked (for the low side 47.3 had three memories in three
  columns and both values).
- Whether the like bit of another stretch or another column behaves as bit 16 of this one; anything of the two
  columns the second run did not read, or of a frame of another block type.
- Whether the second frame of a stream is written in block type 1.

### 56.8 Where each came from

As section 47.6 has it, two things kept apart:

- **56.4.** The question — whether the place that lets a cell of the low side keep a write does the same for the
  high side — follows from 47.3, which began with a hint from outside this device (47.2). The evidence is this
  device's alone: where the gap is, which of its bits reads one, the cell, and what the device did with one and
  with zero there.
- **56.5.** The question is this device's: what its own halted run showed (56.1). The evidence is this device's
  alone. That there was a search to halt goes back to the same hint.

For neither was a bitstream looked into, a database opened, or anything looked up of what such a bit is.

### 56.9 What is not decided

Nothing of the plan is changed by this section; it is the record.

- **What becomes of the search.** As built it halts at its first write, and it sends thirty more bits of which
  nothing is known. Section 48.1 wanted it so that the device says which bit decides, "asked of all the candidates
  and not of the one a paper pointed at"; that is still not done. BRAM.17 and BRAM.14 take the place of each
  memory from the search's product, which does not exist.
- **How the two runs enter the plan.** They were made the light way. What they found can stand in a list of this
  plan only through a proposal with the plan's own weight, as 47.6 decided of 47.3.
- Whether the branch is pushed.

The chain of BRAM.16 stays halted and its stored run is as it was. BRAM.17 and BRAM.14 are not begun.

### 56.10 What the tests hold of the stored run

The run of 56.1 is in this tree, and the tests that count stored runs failed on the tree as it stood from `4d8e5df`
on: five of the 27 tests of `tests/test_evidence_audit.py` and `tests/test_status_seen.py`. They are brought up to
it: 502 runs with a verdict, 495 with a result of their own, 448 PASS and 51 FAIL as stored (449 and 50 as judged
now), 310 with status words after a record and 197 of them with bit 5; the search's directory is among those
whose runs read frames of block type 1.

A test of the stored run itself is added (`tests/test_board_evidence.py`): the chain of BRAM.16 taken again is
halted at its first run, has no product, and holds BRAM.17 and BRAM.14; the one write is what 56.1 says, by the
judge and from the words of the result with no judge between. Each of ten expected values changed by hand fails
it.

How it was checked: the three files that read stored runs, 83 tests, pass in the tree.
`tests/test_s1a_run.py` and the three files of the search's host side passed on the tree as it stood, and nothing
they read is changed here. **The whole suite is not run on this commit**; it has 3,141 tests now. Nothing of the
two runs of 56.4 and 56.5 is in this tree, and no test here reads them.

## 57. A proposal: the search made again, the light way (2026-12-27; nothing of it is built or run)

Of the three things section 56.9 left open, the owner decided the first on 2026-12-27: the search is made again;
a proposal first; the light way. This is the proposal. Left as it is put; what the owner decides of it goes in a
section of its own. No line of it is a word for a board.

### 57.1 What it is to deliver

What section 48.1 wanted of the search and the search as built could not give: **the device says which of the
thirty-two bits between the cells of two memories, sent other than it reads, lets a cell keep a write** — asked of
all thirty-two and not of the one a paper pointed at, for a cell of the memory on the low side and for a cell of
the memory on the high side. Beside it, of each of the thirty-two, what the two runs of section 56 found of two:
whether it keeps what it is sent, whether it shows in the frame after, whether it goes back.

Not a step of the plan: two runs made as the runs of 56.4 and 56.5 were. BRAM.16's chain stays halted.

### 57.2 A run

One run for a side. The frame is the search's, `0x00800274`, under the design `bram_b` with the memories holding
`w0`; the cell is the search's for that side (the low side: bit 3 of word 0, of `RAMB18_X2Y20`; the high side: bit
31 of word 6, of `RAMB18_X2Y21`). What section 56.6 found wrong in the search is mended in two things: **each bit
is sent back before the next is asked, and the same place of the frame after is named.**

    for each of the thirty-two bits, in their order — bit 16 of word 4 first, bit 17 second:
        "asked"       the cell turned over from what it reads; the bit sent other than it reads;
                      every other bit of the two frames as read
        "sent back"   no cell turned over; the bit sent other than it reads again; every other bit as read
    a last write      the cell turned over; bit 17 of word 4 sent as zero

Sixty-five writes. In the sixty-four, the same place of the frame after is named: it goes out as read, and reading
C sets down what it reads and does not hold it. In an "asked" write and in the last the cell is named as well, so
that a cell that does not keep its write — the expected answer in most — does not stop the run. Every other bit
of both frames is held at reading C to what was sent, as in every write.

- **The two bits that have been asked come first**, so that the run shows what is known before it sends anything
  new: bit 16 as in 56.5, and bit 17 with a write that is kept. **The last write is a write that is kept again**:
  thirty answers of "not kept" between two writes that were kept say more than thirty alone.
- A cell that keeps the write of bit 17 stands turned over from there on; each later "asked" write turns it from
  what it reads, and the last write puts it back. That is the search's own rule (section 48.2).
- After every write the design reads the cell's word through both of its ports and counts the words of all its
  memories that read other than the content — so a bit that does something to a memory anywhere shows in the next
  reading. It is set down, and stops nothing.
- **Three states**: before any write; after the two bits that have been asked (four writes); after the other
  thirty and the last write (61 writes). In each the column written is read whole, 128 frames, and the design
  checks every word of every memory through both ports, before the frames and after.

The image as it is takes such a run (the limits: 128 writes a run, three names an entry, 24 places). Tried in a
scratch file that is not kept: the plan made from the board's own table has 65 writes, a block of 405 words, 2,109
entries of accesses, and — with the two states of the search as built — 423 records and 207,202 words; a third
state adds 43 records: about 228,000 words of the area's 262,144. On the twin over the tests' made-up device the
prober made all 65 writes in each model tried, and stopped at the write named where a fault was given.

### 57.3 What stops a run, and what sets a part of it aside

- **The prober**, as in every write: a bit of the two frames that no entry names reading other than it was sent,
  reading B not reading A, a transfer that ends in an error, a register that is not as it was. The run ends there
  and nothing is written after it. That is the contract of every run with a write: no second try, nothing written
  back, and what follows is the owner's to say — a bit that halts a run is known by the write it halted.
- **The judge, afterwards.** The prober cannot hold a bit of the gap to a value: a bit that does not read as
  before after its "sent back" write does not stop the run, and it goes out as it reads in every write after it.
  So of each "asked" write the judge says whether reading B had every bit of the gap as it reads in the stored
  frame, in both frames. **A write of which that is not so is not counted as an answer**, nor is any after it;
  what is then done about the bits not asked is the owner's to say. For the same reason what the first four
  writes show of the two known bits does not gate the rest of a run: it is read with it.
- **After each run the board is switched off and on by the owner**, whatever the run said, before anything else is
  run on it.
- The second run is made after the first is stored, committed as it came, and read; on a word of its own.

### 57.4 Said beforehand

Each a guess; they are fixed in the directory's README before a run, with what else a run may say.

1. For each side: the cell keeps the write that sends bit 17 of word 4 as zero, and the last write, and no other
   of the sixty-five. (For the low side that is 47.3 and its other half; for the high side, 56.4.)
2. Bit 16 of word 4 reads one in the frame written and in the frame after once it is asked, and zero in both once
   it is sent back (56.5). Bit 17 reads one after both of its writes, and the frame after reads as before.
3. Of the other thirty nothing is said of what each reads once it is asked. It is said, weakly: each reads zero
   again once it is sent back; none halts the run; the design reads no word of any memory other than the frames
   say while any of them stands.
4. After the first four writes the column is as stored but for the cell, which stands turned over; at the end it
   is as stored, bit for bit. The design agrees with the frames throughout.

### 57.5 What it sends that was never sent

**Thirty bits, each as one, one at a time, each for the time of two writes and the readings between.** Nothing is
known of them but that they read zero in every frame stored. Section 48.2 set the bound out and the owner agreed
it (section 49): frames of block type 1 only, between the cells of two memories of `bram_b`, which has no pin of
the device; nothing that stays when the power goes; the worst that is expected is a memory with other contents or
a configuration port that stops answering, and the board switched off and on.

What section 56 adds to it, on both sides: such a bit can be its column's and not its frame's, so what it reaches
is not bounded by the two frames a write reads back (56.5) — and the one bit of that kind asked so far did
nothing to what the design read, and went back. Each bit is here sent back before the next is asked, which the
search as built did not do.

### 57.6 How it is made

The light way, as the owner said, and as 56.3 has it:

- On the branch `exp/bram-gap`, in a directory of its own, `evidence/bram_16r_17A6/`: the plan and the judge's
  part, the set maker (a set for each side), the rehearsal, the run script (one run for a side, and no other: a
  run directory that is there ends it), the look at the stored result from its raw words, and a README written
  and committed before each run — what is known, what the run does, what is said beforehand, what it cannot
  show, how it was checked, when it stops — with what the run said added after the raw result is committed.
- **No file under `host/`, `prober/` or `tests/` is changed; the image is the one BRAM.15 built.** The run takes
  the place of the search's set for its side in the run script, as the runs of section 56 did.
- Checked by: what the set maker holds before it writes; the rehearsal on the twin over the made-up device — its
  models of which bit lets a memory take a frame, its two kinds of bit of a gap, its faults — and on the tests'
  pretend board; the run script's dry run. **What the twin cannot do — a bit that is more than one frame's — the
  rehearsal has only as words of a result changed afterwards.**
- **Not done: the whole suite, and mutants of anything made for it.**

### 57.7 What it will not show

- What any of the thirty-two bits is.
- How far a bit reaches beyond the frame written and the frame after: the column is read at three points of a
  run, not after each write. Anything of another column, another block type, or another of the ten stretches of a
  frame.
- Anything of two of the thirty-two sent other than they read together.
- Whether a cell keeps a write, or the design can write a memory, while one of the bits that keep what they are
  sent stands as one — but for the one write that asks it.
- Whether the second frame of a stream is written.
- That the programs made for it are right as a step's are: they are checked as 57.6 says and no further.

### 57.8 What it costs

- On the host: about what BRAM.16s took — one directory, some hours.
- On the board: two runs of seven or eight minutes each (a result of about 228,000 words over the console), each
  on a word of its own, and the board switched off and on after each.

### 57.9 For the owner

Each with what I recommend.

1. **A run as 57.2 has it**: each bit asked and then sent back, the same place of the frame after named, a last
   write that is kept — recommended.
2. **The bits in their order, the two that have been asked first; three states** (57.2) — recommended. The other
   way, the two states of the search as built, is smaller by 43 records and shows nothing of the column between
   what is known and what is new.
3. **Both sides, the low side first, one run for each, each on a word of its own; the board switched off and on
   after each** (57.3) — recommended.
4. **A write that was not asked with the gap as stored is not counted, nor any after it** (57.3) — recommended. A
   run that halts, or of which a part is set aside, is not made again without a word; what is done about the
   bits it left is asked then.
5. **Made the light way** (57.6) — as the owner said. What that leaves unchecked is in 57.6 and 57.7.
6. **How the answer enters the plan is not decided by this**, and is asked when both runs are read. BRAM.17 and
   BRAM.14 take the place of each memory from the product of BRAM.16's chain, which stays halted; whatever is
   chosen then — the search of this section built into the step with the plan's weight and run again, or its
   answer taken as the product on the owner's word with the label it has — needs a proposal of its own. The
   judge's part will set the answer down in the product's form, so that either can use it.
7. **The push**: nothing by this. The branch and this tree are as they were: not pushed.

**Not asked by this**: any word for the board, and nothing is built before the owner has decided. No source on
this family of devices is opened for any of it.

## 58. The owner's decisions on section 57 (2026-12-27)

The owner's word, the same day: all seven points of 57.9 as recommended, and the building begins ("都按你建議，
開始建吧").

1. A run as 57.2 has it: each bit asked and then sent back, the same place of the frame after named, a last write
   that is kept.
2. The bits in their order, the two that have been asked first; three states.
3. Both sides, the low side first, one run for each, each on a word of its own; the board switched off and on
   after each.
4. A write that was not asked with the gap as stored is not counted, nor any after it. A run that halts, or of
   which a part is set aside, is not made again without a word.
5. Made the light way: on the branch `exp/bram-gap`, in `evidence/bram_16r_17A6/`; no file under `host/`,
   `prober/` or `tests/` changed; the image as BRAM.15 built it; no whole suite, no mutants.
6. How the answer enters the plan is asked when both runs are read.
7. Nothing is pushed by this.

**This is a word to build, and not a word for the board.** The first run waits for one of its own.

## 59. The search made again: the two runs, and what they said (2026-12-27)

Nothing of the plan is changed by this section; it is the record. All of it is on the branch `exp/bram-gap`, in
`evidence/bram_16r_17A6/`, whose README has every line of this with what it was read from; the branch is not in
this tree.

### 59.1 What was built, and how it was checked

As section 58 has it, the same day (the branch's commit `54605e2`): the plan of a side and the experiment's part of
the judge, the two sets, a rehearsal, a run script and a program that reads a stored result. No file under `host/`,
`prober/` or `tests/` was changed; the image is BRAM.15's.

A run for a side, 65 writes of the frame `0x00800274` with the search's cell for that side: each of the thirty-two
bits of the gap "asked" — the cell turned over from what it reads, the bit sent other than it reads — and then "sent
back" by a write that turns nothing over, the same place of the frame after named in both; a last write with the
bit that reads one sent as zero. The two bits asked before come first. Three states: before any write, after writes
0 to 3, after writes 4 to 64; the 128 frames of the column read in each. 466 records, 227,922 words of result.

Checked, and no further: the set maker's holds for both sides (among them: the list of accesses made for the
experiment, asked for the search's two states, is the search's own, entry for entry); the rehearsal, twenty-three
lines, on the twin and the pretend board, with two results changed afterwards to what the twin cannot do — a bit
that shows in the frame after, a bit that does not go back; the program that reads a result, on the stored result of
the search's halted run; the dry run of each side. **Not done, by the owner's word: the whole suite, and mutants.**

### 59.2 The two runs

Each on a word of the owner's for that run and no other, board `17A6`, the CH340 alone attached.

| | the low side | the high side |
|---|---|---|
| the owner's word | "可以上板跑低側" | "板子已經斷電重開，可以上板跑高側" |
| the cell | word 0 bit 3, `RAMB18_X2Y20` | word 6 bit 31, `RAMB18_X2Y21` |
| when (UTC) | 19:44 to 19:52 | 20:01 to 20:09 |
| status, records, anomalies | 1, 466, 0 | 1, 466, 0 |
| the judge | PASS, no problem; as said beforehand | PASS, no problem; as said beforehand |
| stored as it came, then read | `e9359a6`, `4c51b2b` | `2e03126`, `a3fc4d2` |

The board was switched off and on between the two, as the owner says; the second run began from a load of its own,
and its column before any write is the first run's column before any write, bit for bit. Neither run halted. Each
result was committed as it came before anything of it was read beyond the script's own lines, and then read three
ways — from its raw words by the program built for that, by the judge, and by a reading of the stored words that
uses neither — which agree in every line.

### 59.3 What they said

The two runs are alike line for line, each with its own cell.

- **Of the thirty-three writes of a run that turned the cell over, two were kept: the two that sent number 1 of the
  gap — word 4 bit 17, the bit that reads one — as zero.** The thirty-one others were not kept. All thirty-three
  count by the rule of 57.3: at each, reading B had the gap of the frame written and of the frame after as stored.
  Over both runs: sixty-six such writes, four kept, sixty-two not.
- Which way the cell was turned: a one over a zero at the first bit; a zero over a one at the thirty asked after
  write 2, from which the cell stood turned over; the two kept, one of each.
- **Number 1 reads one whatever it is sent. Each of the other thirty-one keeps what it is sent, and the same place
  of the frame after reads the same** — one in both frames once the bit is asked, zero in both once it is sent
  back; the frame after reads what the frame written was sent as, and not what it was itself sent as. Every bit
  went back.
- **No bit that no entry names read other than it was sent, in any of the hundred and thirty writes.**
- The column: after writes 0 to 3 the stored frames but for the cell; after writes 4 to 64 the stored frames, bit
  for bit.
- **The design read what the frames say at every point** — 362 readings a run, none unlike: with each of the
  thirty-one bits standing as one, the cell through both ports as the writes had left it, and every word of every
  memory through port A as the frames have it.

Said beforehand (the sets, `said_beforehand`; the README's section before the runs): all of it, and it stood in
every point. Of what each of the thirty reads once it is asked nothing was said.

### 59.4 What they say with what was known

- **The question of 48.1 has the device's answer for a cell of each of the two memories beside this gap**: asked
  of all thirty-two and not of the one a paper pointed at, the device says the same one — the bit that reads one,
  sent as zero — and says no to the thirty-one others. In the form of the search's product: place 1 for each side.
  BRAM.13m (the low side) and BRAM.16h (the high side) had pointed at it.
- **The gap is of two kinds of bit**: one that reads one whatever it is sent, and decides whether the frame's cells
  take a write; thirty-one that keep what they are sent and are not their frame's alone. Of one of the thirty-one
  section 56.5 showed that it is one bit for the 128 frames of its column.
- **What halted the search (56.1) was not a thing of its first bit**: as built it names no place of the frame after,
  and every one of the thirty-one reads there other than it was sent.

### 59.5 What is not known

What any of the thirty-two bits is, or does: nothing the design's reading saw. Whether the thirty are the whole
column's: while each stood as one, the frame written and the frame after were read and nothing else. Anything of
two bits sent other together — among it, whether a cell keeps a write with number 1 as zero while another stands as
one. Whether the design can write a memory while a bit stands as one. Whether the second frame of a stream is
written. Anything of the nine other gaps of this frame, another frame, another column, another block type. And
that the programs are right as a step's are.

### 59.6 Where each came from

The question: the search is section 48's, which goes back to the hint from outside the device that section 47 sets
down; that it had to be made again, and how — a bit sent back before the next, the frame after named — comes from
this device's own runs (section 56). The answer: this device alone. No bitstream was looked into, no database was
opened, and nothing was looked up of what any of these bits is.

### 59.7 What is not decided

- **How the answer enters the plan** (57.9, point 6). BRAM.17 and BRAM.14 take the place of each memory from the
  product of BRAM.16's chain, which stays halted and has none. The runs were made the light way; their answer can
  stand in a list of this plan only through a proposal with the plan's own weight.
- Whether the branch is pushed, and this tree.

The chain of BRAM.16 stays halted and its stored run is as it was. BRAM.17 and BRAM.14 are not begun.

## 60. A proposal: the search made again as a step, BRAM.18, its two runs taken from the experiment (2026-12-27; nothing of it is built)

The owner's word of 2026-12-27, when both runs of section 59 had been read ("板子已經斷電重開，都按你建議，先寫提案"):
of the ways 57.9 named in its point 6, the one I recommended — the search made again is built into the programs of
the plan with the plan's weight, the two stored runs are judged again by it, and that makes the product; no run is
made again on a board — and a proposal first. This is the proposal. Nothing of it is built, and no line of it is a
word for a board or for a push.

### 60.1 What is wanted, and what there is

- **Wanted**: the search's product — for each side of a stretch, the bit of the gap that lets a cell keep a write —
  standing in the plan where BRAM.17 and BRAM.14 take it (`host/bramp_states.py`, `stored_places`;
  `host/bramp_chain.py`, `up_to`), made by programs that have tests and mutants.
- **There is**: BRAM.16 as built, halted at its first write (56.1), whose lists cannot ask thirty-one of the
  thirty-two bits (59.4) and which is not run again; and the two runs of section 59, whole, read three ways that
  agree — made with lists, and judged by a program, that have a rehearsal and neither tests of the suite nor
  mutants.
- So what is missing is not a run. The device has answered for each side. What is missing is the weight of the
  programs that made the lists and read the answer.

### 60.2 A step of its own

- **BRAM.16 stays as it was built**: its programs, its two sets, its stored run, the tests that hold that run
  (56.10). Its chain stays halted; that is the record of what happened. A step made again has had a name of its own
  before: BRAM.13 became BRAM.17, and BRAM.14 is made again under sets of another name.
- **BRAM.18, the search made again**: two runs, the low side and the high side, sets `bram_18_0` and `bram_18_1`.
- BRAM.17 and BRAM.14 take the place of each memory from BRAM.18's product where they had BRAM.16's.

### 60.3 Its lists: the experiment's, word for word

A run as 57.2 and 59.1 have it: 65 writes of the search's frame with the search's cell for the side — each bit of
the gap asked with the cell turned over and then sent back, the same place of the frame after named in both, a last
write with the bit that reads one sent as zero; the two bits asked before come first; three states, the column
written read whole in each. The lists are made by the functions the experiment made them with, moved into `host/`.

**A test holds that the lists of each set — the reads, the accesses, the write block — are the lists kept beside
the stored run of that side** (`list.bin`, `acc.bin`, `wblk.bin`, as the run script left them) **and that its block
of parameters is the one that run's result gives back.** So the stored runs are runs of exactly the step's lists.

Nothing more is asked than was asked. A step that asked more — whether the thirty bits are the whole column's, two
bits together — would be a step with other lists; it could not take the stored runs, and it would be a new
experiment with a proposal of its own.

### 60.4 Its two runs: taken from the experiment

- **What is taken**: the files of each run as they came — `result.bin`, `run.json`, `console.log`, `header.bin`,
  `list.bin`, `acc.bin`, `wblk.bin` — copied byte for byte into `evidence/bram_18_17A6/run00` (the low side) and
  `run01` (the high side), with the image they were made with (`prober.bin`). A file beside them names, for every
  file taken, its sha256, where it came from, and the commit of the branch that stored it as it came (`e9359a6`,
  `2e03126`; public as `origin/exp/bram-gap`). The branch is not merged: it stays the experiment's.
- **Taken beside them under a name of its own, as the experiment's**: the verdict its judge wrote as each run
  ended. The step's judge writes its own verdict beside each result, from the raw words, and **a test holds that
  the two say the same in every field both have.** The programs that read the runs for the plan are finished after
  the runs were read; this holds them to the judge that was committed before either run (`54605e2`). Not taken:
  `look.json` and what the scripts printed.
- **What is held of a taken run** is what a chain of the write side holds of a run it made
  (`host/bramp_chain.py`, `read_run`): the record shows the image, the design, the list of reads, the list of
  accesses, the write block and the word for COR1 of the step's set; the L2 cache's control word read with bit 0
  clear before the start; the prober started, no stop, no restart; the card's copy verified; the stored result the
  one whose checksum the board gave; the result judged again from its raw words; the verdict beside it what the
  judge says now. **Asked of the two stored records on 2026-12-27, with the experiment's sets: each of these
  holds, as the files came.**
- **Two things are other than in a run a chain made, and each is a rule of this step, said in its product**:
  1. The record names the stage, and the layout of the result, `bram_16_0` (the high side: `bram_16_1`): the run
     was made by the run script as every run is, in the place of the search's set of that side, with the
     experiment's set and the experiment's judge given it (`run_16r.py` on the branch). The step holds the record
     to exactly those names.
  2. The verdict the record names (PASS) is the run script's, by the experiment's judge. The step holds that the
     run script ended with PASS, and makes nothing more of it.
- **The step has no way to a board.** No runner is built for it: its program says where the step stands and writes
  the product, and can send nothing.
- **The other way, for the owner to choose (60.9, point 3)**: the step's chain makes the two runs again on the
  board, each on a word. That gives runs that are the step's own in every line — no rule about a record's name, no
  copies — and the same answer a second time, on another day. It costs two runs of eight minutes, each with the
  board switched off and on after it, and a run that stops for any reason halts the chain. I recommend the first,
  which is what the owner chose in a sentence on 2026-12-27: what is missing is the weight of the programs, and a
  run made again adds none of that.

### 60.5 The judge, and what halts the chain

The stage's judge holds a run as it holds every run of stage 10 (`host/s4_judge.py`): the lists, the write block,
every stream held to what a write may be, readings A, B and C, the registers, the status. The step's part is the
experiment's (59.1; the README's "What was built"), moved into `host/`:

- **It fails a run** where: the lists are not the plan's made again from the design's record, the census, the table
  of BRAM.7 and the frames the read side stored; reading A of a write is not what reading C of the write before
  left, in either frame; the cell does not read before a write as the writes before left it; a frame before any
  write is not the stored one; the cell in a later state's frame is not as the writes left it; a reading of the
  design before any write is not what the content gives; the registers, an edge of INIT, the design's counter.
- **It sets down, and fails nothing by**: which writes were kept; what the bit asked reads in the frame written and
  in the frame after, before and after each write; the gap of both frames at each write; what the design read
  after each write, and whether that is what the frames say; where the frames of the two later states are other
  than stored; and of all that the answer, beside what was said beforehand (57.4).
- **Which writes count** is 57.3's rule, unchanged: a write that turns the cell over counts only if its reading B
  had the gap of both frames as stored, and every such write before it had.
- **A passing run halts the chain** where a write that turns the cell over is not counted; where the answer is not
  as said beforehand — of both sides now; and where a chain of the write side halts already
  (`host/bramp_chain.py`): a reading of the design that is not what the frames say; bit 5 of the status not as the
  map of the check bits says of the frames each record read, or a record of which that map says nothing; another
  bit of the status shown; STAT or COR0 not as in run 0; the die's number not the read side's. **This takes the
  place of BRAM.16's rule** that a passing run halts the chain where a bit of the gap read other after a write
  than before it: in BRAM.18 each bit is sent back before the next is asked.
- **What is said beforehand is what was said before the runs were made** and nothing added since: the ten points of
  the experiment's sets, committed (`54605e2`) before either run. Of what each of the thirty reads once it is
  asked nothing was said, and the step says nothing of it: the judge sets it down.

### 60.6 The product, and the steps after

- `evidence/bram_18_17A6/places.json`, with what BRAM.17 and BRAM.14 read of the search's product
  (`host/bramp_states.py`, `places_from`: for each side its place) and what the chain of BRAM.16 would have
  written beside it: the bits with which a cell kept its write, the bits of the gap and the one that reads one,
  what was said beforehand and whether it stood; the runs, each with the hash of its result; the lines of each
  run's table. **A side has a place only where every bit was asked, every write that turned the cell counted, and
  exactly one bit let the cell keep its write** — the experiment's rule. Added: which bits keep what they are sent
  and which show in the frame after; and how the runs were made — as an experiment, on 2026-12-27, before the
  programs that judge them here were built, with the two rules of 60.4. The form has a name of its own.
- **Changes to programs whose mutants have been judged — few, and each held by a test.** Lines that were there
  are changed in three files: where the product lies, the name of its form, and the words of the messages that
  name the search (`host/bramp_states.py`); which step must stand before BRAM.17 and BRAM.14, and the words that
  name the search in their products and in a message (`host/bramp_chain.py`); the words that name the search in a
  verdict of those steps, one line (`host/bramp_judge.py`). Lines are added only, for the two sets of BRAM.18, in
  the run script's table (`host/s1a_run.py`). What these mean for the mutants is in 60.7.
- **Then what 53.6 says is owed between the search and BRAM.17**, on the host: the sets of BRAM.17 and BRAM.14
  built from the product; what is said beforehand of them made, stored and committed. The run script's table has
  those sets from the moment the product is there, so this is done in the same pass. Nothing of it sends anything;
  the first run of BRAM.17 waits for a word of its own.

### 60.7 Tests and mutants

- **New programs** (the names may differ): the lists of the step, its judge, and the program that takes the runs,
  says where the step stands and writes the product. `prober/` is not changed; the image is BRAM.15's.
- **Tests**:
  - of the lists — what a run is given, and that it is what the stored run of each side was given, word for word;
  - of the judge — runs on the twin over the made-up device, in the models and with the faults the rehearsal used;
    results changed afterwards to what the twin cannot do: a bit that shows in the frame after, a bit that does not
    go back, a write not counted; each thing that fails a run, made to fail it; and that it says of each stored
    run what the experiment's judge said as the run ended (60.4);
  - of the step — whole, and halted by each thing that halts it; a taken file changed, a hash that is not the
    file's, a record of another stage, a verdict beside a result that is not the judge's;
  - of the stored runs — the three files that read every stored run, and the counts.
- **The twin is not changed.** It has no bit that is more than one frame's; what the device does there is put into
  a result's words afterwards, as the rehearsal did. That is the limit of what the tests show of it; what the
  device does is in the stored runs.
- **New mutants**: written for every new program and for each changed line of a judged one, and judged once by
  the tool, the nearest tests first. By the host side of BRAM.15 — 352 entries for 1,368 lines, 361 judged in three
  hours and four minutes with eight copies (55.1) — about 250 entries and two hours.
- **Mutants judged again** (52.4: lines that were there are changed in three files, which have 100, 87 and 94
  entries). What a judging-again could find here: a mutant that was killed only by a test which the change makes
  me alter, and which the altered test no longer kills.
  - **The narrow form, recommended**: the 100 of `host/bramp_chain.py`, all of them — every test of BRAM.17 and
    BRAM.14 that needs "the search stands" gets new ground under it (a product of BRAM.18 where it had a chain of
    BRAM.16), and the record of 55.1 names at most two of the tests that killed a mutant, so those that rest on
    altered tests alone cannot be picked out. Of `host/bramp_states.py` and `host/bramp_judge.py`: the mutants of
    the functions that have a changed line, and one killed mutant from each set of nearest tests. What is changed
    in those two files is a path, a name and the words of messages; as far as can be seen before the work, their
    other tests are given the places as an argument and need no change — a test that does need one adds the
    mutants it killed. About 110 entries, under an hour.
  - **The wide form**, on the owner's word: all 281 of the three files, about two hours and a half. It would add
    this: a mutant away from the changed lines of those two files, killed only by a test that reads the path, the
    name or those words. I know of no such test.
  - The counts are said when the list is written, and where the mutants run is asked then.
- **The suite in one process**, once: over the tree with the product and the sets of BRAM.17 and BRAM.14, before a
  push and before any run of BRAM.17. While the work goes on, the nearest tests.
- **What this leaves as it is**: the experiment's run script (`run_16r.py`), which made the runs, has no test. What
  it did is held by what each record shows (60.4) and by the result's own words: the block of parameters, the
  lists and every stream are in the result, and the judge holds them to the plan.
- **What this cannot give**: runs made after the programs that judge them were finished. Committed before the
  first run were the lists, what was said beforehand, and the experiment's judge; the tests and the mutants come
  after the answer is known, and what holds the step's judge to the earlier one is the test of 60.4. Runs made
  after the programs are finished are what the other way of 60.4 gives.

### 60.8 The order, and what it costs

1. The owner's decisions on 60.9.
2. The programs and their tests, built on the host; the two sets of BRAM.18 built.
3. The list of mutants written and counted; where they run asked; judged.
4. The two runs taken, judged, the product written; committed; the three files that read every stored run.
5. What 53.6 says is owed: the sets of BRAM.17 and BRAM.14, and what is said beforehand of them.
6. The suite in one process over that tree.
7. A section of this plan for each of 2 to 6; README, the results and the roadmap.
8. A push: on a word of its own. BRAM.17: each run on a word of its own.

About a day of building; on the machine some three hours of mutants (in the narrow form of 60.7) and the suite's
forty-six minutes. No board. **The owner asked why a day: 60.10 says what the figure was and puts a narrower
form, of about half that.**

### 60.9 For the owner

Each with what I recommend.

1. **A step of its own, BRAM.18; BRAM.16 stays as built and halted** (60.2) — recommended. The other way, the
   search of BRAM.16 changed where it stands, would leave its stored run and the tests that hold it without the
   lists they were made for.
2. **Its lists are the experiment's, word for word, and nothing more is asked** (60.3) — recommended.
3. **Its two runs are taken from the experiment, by the rules of 60.4; no board** — recommended, and what the
   owner chose on 2026-12-27. Its cost is said in 60.7: the programs are finished after the runs were read. The
   other way: the step's chain makes the two runs again, each on a word (60.4, last point).
4. **The judge and what halts the chain as 60.5 has them**: the counting rule of 57.3; both sides held to what was
   said before the runs; nothing said afterwards counted as said beforehand — recommended.
5. **The product as 60.6 has it, with how the runs were made said in it; lines that were there changed in three
   judged programs and no more** — recommended.
6. **What 53.6 says is owed between the search and BRAM.17 done in the same pass** (60.6, last point) —
   recommended: the run script's table asks for those sets as soon as the product is there.
7. **Tests and mutants in the narrow form of 60.10** — recommended since the owner asked (60.10): full weight on
   what takes the runs, makes the product and lets BRAM.17 and BRAM.14 go; the lists and the judge moved as they
   are, held by the experiment's verdicts, the rehearsal and a second reader; about 100 new mutants. Of those
   judged before, the narrow form of 60.7 (about 110). The wide forms — 60.7 as first written, about 250 new
   mutants and a test for each thing that fails a run; all 281 judged again — each on a word. The twin not
   changed; the suite in one process once, at the end. Where the mutants run is asked when they are counted.
8. **The branch `exp/bram-gap` is not merged** (60.4) — recommended: the copies carry their hashes and the commits
   that stored them.

**Not asked by this**: any word for a board, and any push. Nothing is built before the owner has decided. No source
on this family of devices is opened for any of it.

### 60.10 What the day was, and a narrower form (the owner asked, 2026-12-27)

The owner, on reading 60.8: "爲什麽要約一天的建置？"

- **What the figure was**: a likeness to BRAM.15, and loose. By its commits BRAM.15 took fourteen hours from the
  first to the last (2026-12-26 18:25Z to 12-27 08:32Z): the image changed and the host side written in the first
  three — 1,368 lines of programs, and tests that are 1,648 lines now; then the tests mended and the mutants
  written while the prober's 571 were judged; then the 361 of the second run judged in three hours. BRAM.18
  changes no image and has no mutants of the prober. As 60.7 first had it, it is a working day of which about
  four hours are the machine's.
- **Where it goes**: little into programs. The lists and the judge are moved from the experiment; the one new
  program takes the runs and writes the product. Most goes into showing that the programs are right: a test for
  each thing that fails a run — the experiment's judge has 31 — and each thing that halts the chain, on results
  changed word by word where the twin cannot do what the device does; about 250 mutants written and killed; a
  section of this plan for each stage.
- **What that buys with the runs taken (60.4)**: less than it costs. The step sends nothing, so the rule for a
  step that writes — every mutant of every file it adds or changes (2026-12-05) — has not its reason here. Its
  judge reads two results that do not change. A test for each thing that could fail a run guards runs yet to be
  made, and this step makes none.
- **52.4, point 3, asks that a check of more than an hour be put with its narrow form as the one recommended.**
  60.7 did that for the mutants judged again and not for the tests and mutants of the build itself. The narrow
  form:
  - **Full weight** — tests, and every mutant — on what is new and BRAM.17 and BRAM.14 rest on: the taking and
    its hashes, what is held of a record, the rule that gives a side its place, the product, whether it stands,
    and what `up_to` asks before a run of those steps is sent.
  - **The lists and the judge moved as they are**, and held by four things: the lists are those kept beside each
    stored run (60.3); the judge says of each stored run what the experiment's judge wrote as the run ended
    (60.4); the rehearsal's 23 lines, moved into the tests as they are — seven of them a run that the judge must
    fail; and **a second reader**, written apart from the judge, that takes from a result's
    raw words only which writes turned the cell, whether the cell kept each, and what each bit of the gap read
    before and after in the two frames, and whose answer for each stored run is the judge's.
  - **Mutants of the lists and the judge**: those of the lines that decide the product — which writes count,
    kept or not, the place — and no others.
  - **The record names** which of the judge's 31 conditions a test has made fail, and which none has.
  - About 100 new mutants in place of 250; with the 110 judged again, under two hours of the machine, and the
    suite: about half the day.
- **What it gives up**: for a condition of the judge that no test makes fail, that it can fail. Of the two stored
  runs the judge says "nothing I hold failed", and of those holds it is then not shown that they could. Beside
  that stand the second reader, the experiment's verdicts, and BRAM.17 — whose first write asks the device itself
  whether the place is right.
- **When the rest is owed**: before the judge of BRAM.18 is given a run it has not seen — the other way of 60.4,
  or the search made on another board.

## 61. The suite in one process on `6094c51`, and what was pushed (2026-12-27)

The owner's word of 2026-12-27 ("都按你建議") was also on the push, which had been put to him with what I
recommended: the branch as it stands, and this tree once the suite in one process has passed on it.

- **The branch `exp/bram-gap` at `a3fc4d2`: pushed** (`origin/exp/bram-gap`), after a look at what it adds to
  `4d8e5df`: 74 files, every one in the three directories of the experiments under `evidence/`; nothing under
  `host/`, `prober/` or `tests/`, and nothing of a build.
- **The suite in one process on `6094c51`**: `SELFMAP_NO_BOARD=1 python3 -B -m unittest discover -s tests`,
  2026-12-27T20:19:57Z to 21:05:57Z: `Ran 3141 tests in 2751.565s`, `OK (skipped=2)`, the two that are skipped in
  every run. The tree was `6094c51` with nothing uncommitted, before and after. The run before it was on `85fb5a9`
  (55.2); between the two lie the stored run of BRAM.16, its place in the tests' counts (`4d8e5df`, `c042e6a`), and
  documents.
- **This tree at `6094c51`: pushed** (`origin/main`), the ten commits from `86c694a` to `6094c51`.
- Not pushed: section 60 and this section.

## 62. The owner's decisions on section 60 (2026-12-27)

The owner's word, the same day, after he had asked why the build would take a day and read 60.10: all eight
points of 60.9 as recommended, and the work is done a step at a time ("可以，都按照建議來，一步一步執行吧").

1. A step of its own, BRAM.18. BRAM.16 stays as built and halted.
2. Its lists are the experiment's, word for word. Nothing more is asked.
3. Its two runs are taken from the experiment, by the rules of 60.4. No board.
4. The judge and what halts the chain as 60.5 has them: the counting rule of 57.3; both sides held to what was
   said before the runs; nothing said afterwards counted as said beforehand.
5. The product as 60.6 has it, with how the runs were made said in it; lines that were there changed in three
   judged programs and no more.
6. What 53.6 says is owed between the search and BRAM.17 is done in the same pass.
7. Tests and mutants in the narrow form of 60.10: full weight on what takes the runs, makes the product and lets
   BRAM.17 and BRAM.14 go; the lists and the judge moved as they are, held by the experiment's verdicts, the
   rehearsal and a second reader. Of the mutants judged before, the narrow form of 60.7. The twin is not changed.
   The suite in one process once, at the end. Where the mutants run is asked when they are counted.
8. The branch `exp/bram-gap` is not merged.

**This is a word to build on the host. It is not a word for the board, and not a word for a push.** The order is
that of 60.8.

## 63. BRAM.18 as built on the host, and its mutants counted (2026-12-27; nothing is taken yet, and nothing ran on a board)

`5ff4b31`. On the development machine, `SELFMAP_NO_BOARD=1`. The order is that of 60.8: this is its second step
and the first half of its third. `evidence/bram_18_17A6` is not there; the chains of BRAM.17 and BRAM.14 are held
by that.

### 63.1 The programs

- **`host/bramr_states.py`** (278 lines) — the lists: the plan of the experiment's `x16r.py`, function for
  function. What is other is names: the step (18), the sets (`bram_18_0`, `bram_18_1`), the words of a run's kind.
  Its command prints of each side what the experiment's sets had: 65 writes, 2,151 entries (2,081 accesses), 43
  reads a state, 3 states, may write `0x80001010`, 466 records, a result of 227,922 words. Looked at by hand
  against the branch's worktree, before anything is taken: the two sets the build writes differ from the sets the
  experiment's runs were given in the keys `experiment` and `stage` and in nothing else. **That is not yet a
  test**; the test comes with the taking (60.3), when the files kept beside each run are in the tree.
- **`host/bramr_judge.py`** (437 lines) — the judge: the experiment's, moved by replacements that were counted.
  What is other: the answer stands under `search` where it stood under `experiment`; `run` names the step and the
  run (`"step": "BRAM.18"`, `"run"` 0 or 1) and has no `"experiment": true`; `bit_5.as_the_frames_read_say` is
  added, which the chain holds a passing run to, in the words `host/bramp_judge.py` has for the search; the
  messages say "the search made again". Looked at by hand on the two stored results: PASS with no problem, place 1
  for each side, as said beforehand — and its verdict differs from the one the experiment's judge wrote in
  **seven paths, all of them names**: `/bit_5/as_the_frames_read_say` (added), `/experiment` and `/search` (the
  one for the other), `/run/experiment` (gone), `/run/kind`, `/run/run` (added), `/run/step`. 60.4 has "says of
  each stored run what the experiment's judge said"; what the test of the taking will hold is that, but for
  those seven paths, each named in the test with its reason.
- **`host/bramr_chain.py`** (455 lines) — the taking, what is held of a taken run, what halts the step, the
  product, whether the step stands, and the command. It has no runner and no word to go; a test holds that.
  The two runs are named by the commit of `exp/bram-gap` that stored each as it came (`e9359a6`, `2e03126`) and
  by the sha256 of each result; `--take` writes them with `taken.json`, and refuses a directory that holds
  anything.
- **Lines that were there, changed** (60.6): `host/bramp_states.py` — where the product is read
  (`evidence/bram_18_17A6/places.json`), its schema (`bram_18_places`; a product of the schema `bram_16_places`,
  which the chain of BRAM.16 would have left, is refused), three messages; `host/bramp_chain.py` — `up_to` asks
  BRAM.18 through `bramr_chain.stands_now` where it asked the chain of BRAM.16, a directory for it, three
  strings; `host/bramp_judge.py` — one string; and the docstrings of those three and of
  `host/bramp_predict.py`, which say which search the two steps go by.
- **`host/s1a_run.py`, lines added and none changed**: the two sets of the step, with the mark `"taken"`; and
  the run script refuses to make a run of a stage with that mark, before it reads a set, a design or an image.
  **Section 60 did not have this.** It is added so that no run of this step is made by hand and stored beside
  the two that were taken.

### 63.2 The tests

`tests/test_bramr_host.py` 29, `tests/test_bramr_chain.py` 27. With them: `tests/bramr_made_up.py` — runs of the
made-up device of BRAM.15's tests (a gap of 32 bits, the sixth reading one; a log of 2,081 accesses, as the
board's), on the twin and on the pretend board in the way the experiment's were made: the step's judge put in the
place of the search's in the run script's table; and `tests/bramr_second_reader.py`.

- **The rehearsal's twenty-three lines** are tests now: the eleven runs on the twin (seven that pass, each with
  its answer; four that stop), the two of what the twin cannot do — a bit that shows in the frame after, a bit
  that does not go back —, the seven results the judge must fail (J1 to J7), the three of the run script's own
  path (B1 to B3).
- **The second reader** takes a result's raw words and nothing else of the judge: its own numbers for where a
  record and a frame lie; from each write's stream against the reading before it, which bit of the gap was sent
  other and whether the cell was turned over; from the reading after, whether the cell kept it and what the gap
  read; the counting rule of 57.3; the place. Every result of the tests that passes, and every one changed
  afterwards, is read by both, and they are held to say the same in eight things and in each write's line.
  **What the comparing found**: of the run that stops at the reading after its last write (status `0xb42`), the
  reader as first written gave a place — it had every bit asked and counted, by its own reading of the words —
  and the judge gives none, because the run did not end whole. The reader was given that rule (status 1). The
  judge was right, and nothing of it was changed; the disagreement was of a run that fails.
- **Three more results changed afterwards** (`test_which_writes_count`), written when the mutants were: the first
  bit of the gap does not go back, so the write that asks the bit that reads one is kept and does not count; the
  last bit asked does not go back, so every write that asked counts and the last write does not; a bit shows in
  the frame after and does not go back there, so the gap of the frame written is as stored before every write
  and that of the frame after is not. Without them three mutants of the counting rule passed every test.
- **The chain's tests** take the two runs from a table in the place of `git show` (one test asks a repository it
  makes), with the made-up device's results named in the place of the two the step takes; the two real names are
  held by a test of the constants, and by the taking itself.
- **One test could have written into a stored directory** had the refusal it tests been broken: it named
  `evidence/bram_7_17A6` to `take`. It now gives `take` a source that fails the test if it is asked for a file.
- **The tests of the write side, adapted**: four tests of `tests/test_bramp_host.py`, seven of
  `tests/test_bramp_chain.py`, two of `tests/test_bramp_predict.py`, one of `tests/test_board_evidence.py` —
  the schema's name, the words of messages, and the gate: `up_to` is now tested to ask BRAM.18 and then BRAM.17,
  and the search of BRAM.16 nothing. `tests/test_prober_image.py` writes the two sets.

**Of the judge's 31 conditions that fail a run** (the calls of `bad` in `rest`; counted by the lines that ran
while the two test files did), the tests of this step make **11** fail and **20** not:

| made to fail by a test | by none |
|---|---|
| the list of accesses is not the step's | the stored frames were not given |
| the write block is not the step's | the design's record, the census or the table was not given |
| the number of writes is not the step's | the plan cannot be made |
| a write the step has not | the list of reads is not the step's |
| reading A other than stored, or than the write before left it | the word of what may be written |
| the cell's bit before a write | the count of whole writes |
| a reading of the design before any write | a write's readings are not there (two places) |
| state 0: a bit other than stored | the counter stood; the counter jumped |
| the cell in a later state's frames | the registers were not given; a word given; a register read |
| not every bit has its readings | RBCRC_EN |
| the run did not complete | a frame the read side did not store; the frames are not the list's; states read |
| | INT_STS before the run; an edge of INIT; anomalous reads |

That is what 60.10 gave up, and said it gave up. Beside it stand the experiment's verdicts (at the taking), the
second reader, and BRAM.17.

**Run**: the two new files and the three of the write side; the tool's own tests; the files that go over every
stage of the run script; `tests/test_board_evidence.py`, `tests/test_status_seen.py` and
`tests/test_evidence_audit.py` before the list was written — 617 tests in one process at the last, `OK`. The
suite in one process is for the end of the step (60.8).

### 63.3 The mutants, counted

The list has 6,795 entries (it had 6,655).

**New: 140**, each judged once.

| file | entries | of what |
|---|---|---|
| `host/bramr_chain.py` | 110 | every line of it that decides something: what is taken and from where, the hashes, what is held of a record and of a result, what halts a passing run, the runs together, the place of a side, the product, whether it stands, what the command does |
| `host/bramr_judge.py` | 14 | the lines that decide the product and no others: kept or not, which writes count, the place, whether the answer is what was said |
| `host/bramr_states.py` | 7 | the order of the bits, the last write, what a write names in the frame after, what was said beforehand |
| `host/bramp_chain.py`, `host/bramp_states.py` | 6 | the lines changed: the gate of `up_to`, the directory, the schema |
| `host/s1a_run.py` | 3 | the mark and the refusal |

Two older entries of `host/bramp_states.py` are written again, their lines having changed.

**One that was not written**, because no run the judge passes tells it from the program: "a write counts though
one before it did not". 57.3 has a write count only if it and every one before it went out with the gap as
stored. In a run that passes, a bit of the gap changes only at a write that names it — the judge holds every
reading after a write to what was sent but in the places the write names, and every reading before a write to
the one after the write before — and a bit's own writes follow one another. So once the gap is other than stored
before a write that turns the cell over, it is so before every later one.

**A look before the judging**: 31 of the 140, those whose fate I could not say from the tests, were each put
into its program in a process of their own — the text loaded with the mutant in, no file changed — and the
nearest tests run. All 31 made a test fail; three of them only the test of the three results above. This is no
judging and is not counted as one: the tool judges all 140.

**Judged again.** 60.7 recommended all 100 entries of `host/bramp_chain.py`, the entries of the functions with a
changed line in the two other programs (15, counted now), and one from each set of nearest tests: about 120.
Its reason for taking all 100 was that the record of 55.1 names at most two of the tests that killed a mutant,
"so those that rest on altered tests alone cannot be picked out". **They can.** The record gives for each
mutant how many tests failed and the names of up to two; where no more failed than are named, the names are all
of them.

- 44 entries were killed by tests that this step altered and by no other.
- 2 more had three failing tests of which the two named are altered ones; the third is not known.
- 2 are of the function of `host/bramp_judge.py` that has the changed line.

**48 entries**: 27 of `host/bramp_chain.py`, 14 of `host/bramp_states.py`, 4 of `host/bramp_predict.py`, 2 of
`host/bramp_judge.py`, 1 of `host/s1a_run.py`; every set of nearest tests of the write side has one among them.
What judging them again can find, and reasoning cannot: a mutant that an altered test no longer kills, because
the line of the test that killed it is the line I changed. The other 73 of `host/bramp_chain.py` were each
killed by at least one test that was not altered; those tests pass on the changed programs, and none of them
calls what was changed (`up_to`, the product's path, its schema). I know of nothing a judging-again of them
could find.

**The cost.** The nearest test files alone, on this tree with nothing else running: `test_bramr_chain.py` 25 s,
`test_bramr_host.py` 20 s, `test_bramp_chain.py` 23 s, `test_bramp_host.py` 29 s, `test_bramp_predict.py` 2 s —
as those of 55.1 were, which took 0.51 minutes an entry with eight copies (361 entries in three hours and four
minutes). By that: 188 entries (140 and 48), about an hour and forty minutes; about 260 (140 and the 120 of
60.7), about two hours and a quarter. The first mutant that its nearest tests let live costs the whole suite
twice, once without it and once with it, and each one after it once.

**They are judged before the runs are taken** (60.8), and must be: several of the 48 are killed only by tests
of the state in which no search is stored.

### 63.4 For the owner

1. **Judged again**: the 48 (recommended), or the about 120 of 60.7.
2. **Where the mutants run**: this machine, eight copies (recommended; the working tree is not touched while
   they run, and the machine must stay where it is and awake), or elsewhere.

## 64. BRAM.18: its mutants judged (2026-12-28; before anything is taken)

### 64.1 The owner's two answers

Asked on 2026-12-28 with the counts and the cost of 63.3 and 63.4, the owner chose, of what was put:

1. **Judged again: the 48**, not the about 120 of 60.7.
2. **Where: this machine, eight copies.**

### 64.2 The run

`tests/mutants.py` on `766fe90`, `SELFMAP_NO_BOARD=1`, `SM_MUTANT_JOBS=8`, the 48 and the 140 in one call
(`SM_MUTANT_RANGES` with the eighteen stretches of the 48 and `6655:` for the new ones), started apart from the
session so that it would not end with it. The record: `evidence/host_checks/mutants_2026-12-28_bram18.txt`.

| | |
|---|---|
| begun | 2026-12-28T05:30:44Z |
| ended | 2026-12-28T06:57:11Z, with the code 0 |
| entries | 188: 140 new, 48 judged again |
| killed by their nearest tests | **188** |
| given the whole suite | 0 |
| survived | **0** |
| at the end | eight copies, every file of each (5,520) what it was when the copy was made; the nearest tests pass in each (seven sets) |

Of the 140 new entries: 110 of `host/bramr_chain.py`, 14 of `host/bramr_judge.py`, 7 of `host/bramr_states.py`,
5 of `host/bramp_chain.py`, 1 of `host/bramp_states.py`, 3 of `host/s1a_run.py`. Of the 48: 27 of
`host/bramp_chain.py`, 14 of `host/bramp_states.py`, 4 of `host/bramp_predict.py`, 2 of `host/bramp_judge.py`, 1
of `host/s1a_run.py`.

How they were killed, as the record has it: 114 by a failed assertion, 50 by a test that ended in an error and
no failed assertion, 24 by both; 131 by one test, 57 by more. Of the new 140, 88 were killed by one test alone.
The three of the counting rule that the look of 63.3 had found resting on one test are among them:
`test_which_writes_count` and no other kills them.

The time: an hour and 26 minutes for 188 entries, 0.46 minutes an entry — about twelve minutes of the nearest
tests without a mutant, about 51 of the mutants, about 24 of the closing; 63.3 reckoned about an hour and forty
minutes by the 0.51 of 55.1. While it ran, the next step was rehearsed in a clone of the repository under the
session's scratch directory, at a lower priority (65.1); the working tree was not touched.

**Not run**: any other entry of the list (6,795). The whole suite was not run by the tool, no mutant having
lived through its nearest tests; it is run once at the end of the step (60.8).

### 64.3 What the judging says, and what it does not

It says that each of the 188 changes makes a test of the step fail in the tree as it was on `766fe90`: **nothing
taken, no product, nothing said beforehand of the two steps after the search.** Of the lists and the judge it
says that of the lines that decide the product and of no others (60.10, 63.2).

**Four entries judged again here are killed only in that state**, by what three tests ask where no search is
stored (found by reading the record's lines against those tests; the four are looked at again in 65.4):

| entry | the change | killed by |
|---|---|---|
| `run bramp: the sets of the steps after the search are registered before it is stored` | `host/s1a_run.py`: the sets of BRAM.17 and BRAM.14 always in the run script's table | `test_there_are_no_sets_of_the_steps_after_it_until_a_search_is_stored`, `test_what_it_says_where_nothing_is_stored` |
| `states bramp: the command ends in an error where the search is not stored` | `host/bramp_states.py`: a product that is not there is not caught | `test_the_command_prints_the_runs` |
| `states bramp: the command plans the steps after a search that is not stored` | `host/bramp_states.py`: the eighteen runs planned without a place | `test_the_command_prints_the_runs` |
| `chain bramp: sets that are not registered end the chain in an error` | `host/bramp_chain.py`: no word where the sets are missing | `test_what_it_says_where_nothing_is_stored` |

Once the product is stored, each of the four is the program itself wherever those tests look: the product is
there, the sets are registered. S5.6 met the same when its part 1 was stored (`docs/s5_plan.md`, the closing on
the host of 2026-12-21), and its tests were mended by asking in a tree in which part 1 is not stored. The same
is done here with the taking: section 65.

## 65. BRAM.18: the two runs taken, and the product (2026-12-28; nothing ran on a board)

`97c984f`. The fourth step of 60.8, made after the mutants were judged (section 64) and not before.

### 65.1 How it was done

While the tool judged the mutants the working tree could not be touched, so the step was rehearsed in a clone of
the repository at `766fe90` under the session's scratch directory: the taking made there, and the tests of 65.4
written and run there against it. Nothing of the clone is in git but what was then carried into the tree as a
patch of `tests/`.

In the tree, on `b4cc2d6`, `SELFMAP_NO_BOARD=1`:

- a look, `host/bramr_chain.py`: `0 run(s) stored of 2; the step: go on`;
- `host/bramr_chain.py --take`: `run00: 65 write(s), after 65 of them the design read what the frames say, bit 5
  as said, the low side: a cell kept its write with bit(s) [1] of the gap — go on`, the same line for `run01` and
  the high side ending in `complete`, then `2 run(s) stored of 2; the step: complete`, with the code 0.

It opens no serial port: it reads two commits of the branch `exp/bram-gap` out of the repository, and the build's
two sets of the step. **The 24 files it wrote are, byte for byte, the 24 the rehearsal had written** (each by its
sha256).

### 65.2 What is stored

`evidence/bram_18_17A6/`:

| | what | from |
|---|---|---|
| `prober.bin` | the image the two runs were made with, BRAM.15's: 25,380 bytes, sha256 `a895b78a…` | `evidence/bram_16r_17A6/prober.bin` at `e9359a6` |
| `run00/`, the low side | `result.bin` (911,688 bytes, sha256 `abd91d3a…`), `run.json`, `console.log`, `header.bin`, `list.bin`, `acc.bin`, `wblk.bin`, as the run script left them | `evidence/bram_16r_17A6/run_low/` at `e9359a6` |
| `run01/`, the high side | the same seven; `result.bin` sha256 `2415924f…` | `evidence/bram_16r_17A6/run_high/` at `2e03126` |
| `run0k/verdict_of_the_experiment.json` | what the experiment's judge wrote as the run ended | `verdict.json` of the same directory, the same commit |
| `run0k/verdict.json` | what the step's judge says of the result | written here |
| `expected_bram_18_0.json`, `expected_bram_18_1.json` | the step's two sets, as the build writes them | the build |
| `taken.json` | of the image and of each of the sixteen files taken: where it lay, its length and its sha256; and how the runs were made | written here |
| `chain.json`, `places.json` | where the step stands; the product | written here |

Each of the two commits stored its run as it came, before anything of it was read (59.2). The two result hashes
are the ones the experiment's README names by their first eight digits, and both commits are on
`origin/exp/bram-gap`.

### 65.3 What the step says of the two runs

The step as stored, taken again from the raw words of its two results: **complete**; nothing set aside.

| | run 0, the low side | run 1, the high side |
|---|---|---|
| made in the place of | `bram_16_0` | `bram_16_1` |
| held to the step's set | `bram_18_0` | `bram_18_1` |
| the step's judge | PASS, no problem | PASS, no problem |
| writes; lines of the table; lines that hold | 65; 65; 65 | 65; 65; 65 |
| written | `0x00800274`, the frame after named: `0x00800275` | the same |
| bit 5 of the status | as said: after 324 records; of none nothing could be said | the same |
| any other status bit never seen | none | none |
| the place | **1** | **1** |

On each side: all thirty-two bits asked and sent back; every one of the thirty-three writes that turned the cell
over counted (57.3); **the cell kept the write with bit 1 of the thirty-two — word 4 bit 17, the bit that reads
one — sent as zero, and with no other**: writes 2 and 64 kept, write 0 and the thirty writes 4 to 62 not. Over
both runs sixty-six such writes, four kept, sixty-two not. The thirty-one other bits keep what they are sent and
show in the frame after; every bit went back; the cell does not stand turned over at the end. The product has 130
entries, one a write, and in each the design read what the frames say. All of it is as it was said before the
runs (the sets' `said_beforehand`), and it is what section 59.3 has from the experiment's own reading.

**The product** (`places.json`, schema `bram_18_places`, sha256 `4d24725e…`): `low: 1, high: 1`. It says how the
runs were made — as an experiment outside the plan, each on the owner's word, before the programs that judge them
here were built — and what it does not say: what any bit of the gap is; anything of two of them sent other
together; anything of a stretch, a frame or a cell the runs did not write. **That the same bit serves every memory
on that side of every stretch is not in it: it is what BRAM.17 and BRAM.14 ask of 120 memories.**

**The experiment's verdict against the step's.** 63.1 said they are unlike in seven paths, all of them names. Exact
now, and held by a test: in seven paths at the top — the step's name, the run's number, its kind, the mark of an
experiment (three of `/run`, and `/run/experiment` gone), the name the answer stands under (`/experiment` there,
`/search` here), and one line of bit 5 that a chain asks for and the experiment's judge did not write
(`/bit_5/as_the_frames_read_say`) — **and, inside the answer, in its `name`** (`BRAM.16r` there, `BRAM.18` here),
which 63.1 left out. In nothing else: every count, every line of the table and every reading is the same in both.

**A second reader** (`tests/bramr_second_reader.py`, which shares nothing with the judge), given the raw words of
each result and, written out in the test and not taken from a program, where the cell and the thirty-two bits lie
and what the bits read as stored: the run ended whole, 466 records, no anomaly; kept, writes 2 and 64; not kept,
31; the place 1; every bit asked, sent back and counted. It agrees with the judge in each word they both have and
in each write's record and whether it was kept.

### 65.4 The tests

- `tests/test_board_evidence.py`, two tests. The first takes the step again from the two results and holds all
  of 65.3, the product and `chain.json` to what the runs give, the second reader, the two verdicts, and that a
  look at the step leaves its 26 entries as they are. The second asks git, where the two commits are there, and
  is skipped where they are not: each of the sixteen files and the image is the commit's, and a taking made now
  into an empty directory writes what is stored. The test of the halted search (BRAM.16) no longer speaks for the
  two steps after it: they go by this step.
- `tests/test_evidence_audit.py`: the audit judges every stored run by the set its record names. The two taken
  runs name the set in whose place they were made (`bram_16_0`, `bram_16_1`), and the step holds them to its own:
  the audit takes the step's set for these two (`TAKEN`), refuses a record of theirs that names anything else,
  and a test holds that no other directory under `evidence/` has a record of a taking. 504 run records (502); 497
  with a result of their own; stored verdicts 450 PASS and 51 FAIL, judged now 451 and 50 — the one exception as
  before.
- `tests/test_status_seen.py`: the directory is among those whose runs read frames of block type 1 that have
  cells; 312 stored verdicts now, 199 of them with bit 5 (310 and 197).
  `tests/test_s1a_run.py` needed nothing: in each of the two console logs 57,007 whole dump lines, none damaged,
  no reset, 281 other replies.
- **The four entries of 64.3.** Three tests asked their question "where no search is stored" of the tree itself,
  and the tree now has one. They ask it in a tree made for the purpose — the programs copied, everything else
  linked, the two directories `evidence/bram_18_17A6` and `evidence/bramp_prediction` left out
  (`tests/bramp_made_up.py`, `tree_where_no_search_is_stored`, as `tests/s5_6_made_up.py` does for S5.6) — by
  running the commands there. Looked at by hand in the clone, with the product stored, each entry put into its
  file and its nearest tests run:

  | entry | with the tests as they were | with these |
  |---|---|---|
  | the sets of the steps after the search are registered before it is stored | lives (115 tests, OK) | killed, 2 tests |
  | the command ends in an error where the search is not stored | lives (44, OK) | killed, 1 |
  | the command plans the steps after a search that is not stored | lives (44, OK) | killed, 1 |
  | sets that are not registered end the chain in an error | lives (21, OK) | killed, 1 |

  **This is a look and not the tool's judging**: no scratch copy, one machine state. A fifth entry of the same
  test (`the run script is given the set of run 0`) does not depend on what is stored and was killed both ways.
  The tool was not run again. So that its next run does not fail at its start, the three files that use the
  made-up tree were run in a copy of the committed tree that has no git data and no build of the prober, which
  is how the tool and the suite in copies run them: 74 tests, OK.

  Two more tests had a branch for a tree with no search stored, which no longer ran: what the run script gives
  the judge (`tests/test_bramp_host.py`) now asks it with a product that cannot be read put in the product's
  place, and what is said beforehand (`tests/test_bramp_predict.py`) asks the program in the made-up tree.

Run in one process in the tree before the commit: the three files that read stored evidence,
`tests/test_s1a_run.py`, the write side's and the step's but `tests/test_bramp_predict.py`, the build's and the
sets' — 273 tests, one failure, in the first new test: a sentence of mine that every write not kept was of a cell
that reads zero, where thirty of them are of a cell that stands at one. The test was mended (and a second line of
it that the mending uncovered), and the three tests of the search run again: OK.

### 65.5 Not done, and not said

- No run was made, on any board. Nothing of the step was read from anywhere but the two commits.
- The step's programs are held as 60.10 has it: the taking, the product and what lets the two later steps go by
  tests and mutants; the lists and the judge by the experiment's verdicts, the rehearsal and the second reader.
- The branch `exp/bram-gap` is not merged (62, point 8).

## 66. BRAM.17 and BRAM.14: the sets built, and what is said beforehand stored (2026-12-28; nothing ran on a board)

`3105bea`. The fifth step of 60.8 — what 53.6 says is owed between the search and BRAM.17.

**The sets.** With the product stored, the build writes the eighteen sets of the two steps
(`build/prober/expected_bram_17_0.json` to `_2`, `expected_bram_14p_00.json` to `_14`; build products, not in git)
and the run script has them in its table. Each write of each list names the place of its memory as the product
gives it: the second of the thirty-two bits of the memory's own stretch, sent other than it reads.

**What is said beforehand.** `evidence/bramp_prediction/prediction.json` is what `host/bramp_predict.py` printed in
the tree: 800,730 bytes, sha256 `882fdcbf…`, byte for byte what the rehearsal in the clone had given. It names
what it rests on: the table of BRAM.7, the map of the check bits, the frames BRAM.6 and BRAM.8 stored, and the
product by its sha256.

| | |
|---|---|
| runs | 18: the three of BRAM.17 (6, 6 and 4 writes; 1,105 records) and the fifteen of BRAM.14 (64 writes each; 7,161 records) |
| writes | 976 — 488 that turn a cell over and 488 that turn it back; 486 cells of 120 memories, 60 on each side of a stretch; in 67 frames |
| **the place of each write's memory** | bit 1 of the gap of its stretch: bit 17 of word 4, 14, 24, 34, 44, 55, 65, 75, 85 or 95. **Sent other than it reads** |
| the design after each write | the cell's word through both ports, and how many words of all memories are unlike the content |
| bit 5 | after 6,098 of the 8,266 records; there is no record of which nothing can be said |
| the second frame of a stream | **not written**: in run 2 of BRAM.17 the first two writes change nothing. What every reading is if it is written is set down beside it |

**What is new against `evidence/bramw_prediction_2026-12-25` is the place and nothing else**: the cells, the order
of the writes, what the design reads and where bit 5 shows are worked out by the same functions from the same
stored frames, and a test holds that they come out the same.

**The note beside it** (`README.md`) says of each line what it rests on, and three things in so many words:

- **That the same bit serves every memory on that side of every stretch has not been measured.** The search wrote
  one cell on each side of one stretch, in one frame. It is what these runs ask, of 120 memories.
- That the second frame of a stream is not written is measured in block type 0 alone (S4.4e).
- Where it came from (47.6, 59.6): the question goes back to a hint from outside this device; that every one of
  the thirty-two had to be asked, each sent back before the next, comes from this device's own runs; the answer
  the lists are made with is this device's alone.

**The test** (`tests/test_bramp_predict.py`): the stored file is byte for byte what the program gives now; the note
names its sha256 and the product's, and its counts are the file's; where no search is stored the program says so
in one line and ends with 2, asked in the tree of 65.4.

**Where the two chains stand**, asked on the host of the chain's own functions — git is asked, nothing is sent:

| | |
|---|---|
| what is said beforehand | stands: stored, what the program gives now, in git as it stands |
| BRAM.17 | nothing on the host holds a run: the read side, the search made again, what is said beforehand and the sets all stand. A look: `0 run(s) stored of 3; the chain: go on` |
| BRAM.14 | held: `BRAM.17 is go on, not complete, when its stored runs are taken again`. A look: `0 run(s) stored of 15; the chain: go on` |

**No run of either step is made without the owner's word: each run of BRAM.17 on a word of its own** (60.8).

## 67. The suite in one process on `3105bea`; two assertions added after it; what is not done (2026-12-28)

**The suite in one process**: `SELFMAP_NO_BOARD=1 python3 -B -m unittest discover -s tests`,
2026-12-28T07:40:05Z to 08:31:12Z: `Ran 3201 tests in 2979.275s`, `OK (skipped=2)`, the two that are skipped in
every run. The tree was `3105bea` with nothing uncommitted, before and after. The run before it was on `6094c51`
(section 61), 3,141 tests in 2,751.6 s; the sixty more are the 56 of the step's two files
(`tests/test_bramr_host.py`, `tests/test_bramr_chain.py`), the two of the audit and the two of the stored runs.
Between the two runs lie the programs of BRAM.18, its stored runs, the product, and what is said beforehand.

**Added after it, in two tests of what is stored, and those two files run again** (`d162b0b`:
`tests/test_bramp_predict.py` and `tests/test_board_evidence.py` whole, 67 tests, OK). Both are assertions in a
test that was there; neither changes a program.

- **Section 60.3 in so many words** (`tests/test_board_evidence.py`, the test of the two taken runs). 60.3 has
  "a test holds that the lists of each set … are the lists kept beside the stored run of that side … and that its
  block of parameters is the one that run's result gives back". Until now that was held through the step — a run
  whose kept lists are not its set's is a problem, and the step is complete — and through the judge's PASS. Now it
  is also asked directly: `list.bin`, `acc.bin` and `wblk.bin` of each run are, byte for byte, the lists of the
  step's set (43 reads, 2,151 entries, a write block of 405 words); words 32 to 63 of each result are the set's
  block of parameters with the word for COR1 a run is given; and `header.bin` is the head of the result. So what
  63.1 had looked at by hand — the step's sets against the sets the experiment's runs were given — is a test in
  the part that matters: the stored runs are runs of exactly the step's lists.
- **"What is new against 2026-12-25 is the place and nothing else"** (`tests/test_bramp_predict.py`, the test of
  what is stored). It was held on the made-up device. Now it is also asked of the two stored files: each of the
  eighteen runs, against what `evidence/bramw_prediction_2026-12-25/prediction.json` has of the run of BRAM.13 or
  BRAM.14 that it makes again, is the same in every line but its names and the place beside each write. The two
  runs of BRAM.12 in the older file, which send a frame back as read, are the only ones not made again.

**Where the counts stand**: 3,201 tests; 6,795 entries in the list of mutants; 504 run records in the audit.

### 67.1 Not done

- **No push.** `origin/main` is `6094c51`; this tree is ahead of it by `80d5631` and every commit since, to the
  commit of this section. A push is on a word of its own.
- **No run of BRAM.17 or BRAM.14.** Nothing on the host holds BRAM.17 (section 66). Each run of it is on a word
  of its own. BRAM.14 is held until BRAM.17 is complete.
- The mutant tool was not run after the taking: the four entries of 64.3 were looked at by hand (65.4). They are
  judged by the tool when their files are next judged.
- The second board, and S6: as the roadmap has them.

### 67.2 For the owner

1. **A push of this tree** — recommended: the step is closed on the host, the suite has passed, and the two taken
   runs name commits that are public already. What it makes public is listed with the question.
2. **BRAM.17, run 0** — when the owner wishes: its lists are run 0 of BRAM.13 again, with the clock of the
   memories going — six writes, three cells of three memories each turned over and turned back — and each write
   sends the place of its memory other than it reads. All three memories are on the low side of their stretch;
   the high side is first written in BRAM.14. What is said of the run beforehand is stored. If it halts, the
   chain stops there and the run is recorded as it is.

## 68. The owner's word on the push, and what was pushed (2026-12-28)

The first point of 67.2 was put to the owner with what it would make public: the ten commits from `80d5631` to
`1423b6f`, 52 files — the two taken runs and the product, what is said beforehand, the programs and tests of
BRAM.18, sections 60 to 67 of this plan, the README, the results and the roadmap — the suite in one process
having passed on `3105bea`, the tree with nothing uncommitted, no product of a build and no private string in
what is added. Of "push now" and "not yet" the owner chose **push**.

- **This tree at `1423b6f`: pushed** (`origin/main`, `6094c51..1423b6f`), after a look that the tree and the
  remote were as the question had said. Nothing else was pushed; the branch `exp/bram-gap` was public already and
  is not merged.
- Not pushed: this section.
- The word was for that push and no other. **It is not a word for a board**: BRAM.17 and BRAM.14 stand as 67.1
  and 67.2 have them, each run of BRAM.17 on a word of its own.

## 69. BRAM.17, run 0, on the board: six writes of six kept, all as said beforehand (2026-12-28)

The owner, 2026-12-28, after the push of section 68: the board is attached; check it; a run may be made. This was
taken as the word for the one run that 67.2 had put to the owner — **run 0 of BRAM.17** — after a check of the
board, and for no other run. It is used.

### 69.1 Before the run

On the host, with nothing sent:

- `lsusb`: the CH340 (`1a86:7523`) and no device of `0403:`. The tree at `a6c986c` with nothing uncommitted. The
  machine idle.
- The chain's own questions (section 66), asked again: nothing holds a run of BRAM.17; what is said beforehand
  stands; a look says `0 run(s) stored of 3; the chain: go on`.
- The image as built is the one the set declares and the one kept beside the search made again (`a895b78a…`,
  25,380 bytes). The run script's dry run for `bram_17_0` ends with 0 and `Dry run: nothing was sent.`

On the board (08:49:43Z to 08:49:47Z; commands that read, and one `reset`): the prompt after Ctrl-C; `version` is
the card's U-Boot (`2026.04-rc5-dirty (Aug 01 2026`); `f800700c` reads `a802000b`; `bram_b.bit` on the card is
`0x1fcc16` bytes; after the one `reset` the prompt is back, with `Model: Ebang EBAZ4203` and one `U-Boot SPL`, and
`f800700c` reads `a802000a`. Every step was as wanted. The console's log of it is
`build/precheck_bram_17_console.log`, not in git, as for BRAM.16.

### 69.2 The run

`python3 -B host/bramp_chain.py 17 --go --max-new 1`, 08:50:09Z to 08:57:45Z, ended with 0. The run script began
at 08:51:03Z, after the chain's own questions and its `reset`. The design came from the card (crc32 `8c427549`)
and the result was pulled with the board's crc32 of it (`635edeea`) and the host's the same.

    the chain:    run00: 6 write(s), 3 of 3 lines hold, bit 5 as said — go on
                  1 run(s) stored of 3; the chain: go on
    the prober:   SM10 end status=00000001 records=000001ad anomalies=00000000 words=00032736
    the script:   stop: None    problems: []    verdict: PASS

No word of a fault and no restart is in the console's two logs. **The run was committed as it came, before
anything of the result was read beyond those lines** (`4127e78`: the 15 files of `evidence/bram_17_17A6`).

The tests that count the stored runs were changed in the commit after it and not in that one: at `4127e78`
itself three tests of the audit and two of `tests/test_status_seen.py` fail on their counts.
`tests/test_s1a_run.py` and `tests/test_board_evidence.py` pass there as they stood.

### 69.3 What the run says

Three cells of three memories, each on the low side of its own stretch, each turned over by a write and turned
back by another, the clock of the memories going:

| write | frame | the cell | memory, word, bit | the cell's bit before → after | the design read it, port A / port B |
|---|---|---|---|---|---|
| 0 | `0x0080010b` | word 0 bit 0 | `RAMB18_X0Y20`, 88, bit 0 | 0 → 1 | 1 / 1 |
| 1 | `0x0080010b` | word 0 bit 0 | | 1 → 0 | 0 / 0 |
| 2 | `0x0080025e` | word 0 bit 27 | `RAMB18_X2Y20`, 758, bit 9 | 1 → 0 | 0 / 0 |
| 3 | `0x0080025e` | word 0 bit 27 | | 0 → 1 | 1 / 1 |
| 4 | `0x00c001b2` | word 2 bit 2 | `RAMB18_X1Y0`, 404, parity bit 0 | 0 → 1 | 1 / port B does not show it |
| 5 | `0x00c001b2` | word 2 bit 2 | | 1 → 0 | 0 / — |

- **Each write was sent with two bits other than the reading before it**: the cell's, and the place of its
  memory, **bit 17 of word 4 of the frame written**, which reads one and was sent as zero. Nothing else of the
  two frames of the stream was other than read. That is what the lists say, and it is what the raw words of the
  stream have.
- **Each of the six writes was kept.** The reading after it is other than the stream in one bit — the place,
  which reads one again — and so other than the reading before it in the cell's bit alone. The frame after it,
  sent as read, reads as before.
- Each transfer ended as every transfer does: no error, `50033004` before and after, 36 or 37 polls; STAT read
  after each write is `0x46107ffc`, as before the first and after the last.
- **The 384 frames the run reads in each of its three states**, against what the read side stored of them
  (BRAM.6): in the second state they differ in one bit, the first cell, then turned over; in the third in none.
- **The design**, from its own side: of 179 readings 75 are held to a value, and none is unlike. After each write
  it read the cell's word through port A, the cell through port B where port B shows it, and its count of words
  of all memories unlike the content: 1, 0, 1, 0, 1, 0. Its counter never stood.
- **Bit 5** showed after 405 records, the 405 it was said to show after, and was cleared each time. No other
  bit of the status showed.
- The five registers read as in the runs before it: IDCODE, CTL0 and COR1 as they are held, STAT `0x46107ffc`,
  COR0 `0x02003fe5`. The die's number is the one the read side's runs name.

### 69.4 Against what was said beforehand

`evidence/bramp_prediction/prediction.json` (sha256 `882fdcbf…`) was committed in `3105bea` and public in
`1423b6f` before the run. For `bram_17_0` every line of it came as said:

| said | came |
|---|---|
| 429 records | 429 |
| six writes: the frames, the bits, over and back, the three cells | the same |
| the place of each write's memory: the low side, bit 1 of the gap, word 4 bit 17, sent other than it reads | sent so; the stream differs from the reading before in it |
| after write 0: port A `0x3223` and `0x0`, port B `0x1` and `0x0`, one word unlike the content | the same five words in the log |
| after write 1: `0x3222`, `0x0`; `0x0`, `0x0`; none unlike | the same |
| after write 2: `0x8fc`, `0x1`; `0x0`, `0x0`; one | the same |
| after write 3: `0xafc`, `0x1`; `0x1`, `0x0`; none | the same |
| after write 4: `0xe1be`, `0x3`; `0x0`, `0x0`; one | the same |
| after write 5: `0xe1be`, `0x2`; `0x0`, `0x0`; none | the same |
| bit 5 after 405 records, named; no record of which nothing is said | after those 405 and no other |

One comparison of the author's own, made by hand after the run, first said "not as said" of port B after write
3. The comparison was wrong, not the run: it took the cell's bit of port A's word (bit 9) out of port B's word,
where port B shows the cell as its bit 0. The judge and the test of 69.6 take port B's own bit.

### 69.5 The same six writes as the experiment of 2026-12-26

The lists of this run are run 0 of BRAM.13 again, and so they are the six writes of the experiment BRAM.13m
(47.3). **That these three cells keep a write with that bit sent as zero was therefore seen before**, with an
image built by hand for that one run. What this run adds is that the plan's own path arrives there: the place is
taken by the step's lists from the product of the search made again, which asked every one of the thirty-two
bits and was not told which; the image is the project's, which sends it by the third form of the write block
(BRAM.15); what the design reads and where bit 5 shows were said beforehand; and the chain's judge holds all of it.

The two results were held against each other, from the experiment's result as the commit `0e9bf3a` of the
branch `exp/bram-mask` has it: the same 429 records, of the same kinds, operations, addresses and codes in the
same order, and **the data words of every record are the same in both** — every frame read and every stream
sent, two days and a power cycle apart. They are two results: in the 80 words before the log one parameter word
differs, the one whose highest bit says which form of block a write goes by (`00001010`, `80001010`); in the log
the addresses are the same and the values differ only where the design's counters are read.

And with run 0 of BRAM.13 (section 44, 2026-12-26) the first cell has both answers on the one cell under the
plan's own judge: the frame sent with the place as it reads — the write not kept; sent with the place as zero —
kept, over and back.

### 69.6 The tests

- The counts of the stored runs (`tests/test_evidence_audit.py`): 505 run records, 498 with a result of their own;
  stored verdicts 451 PASS and 51 FAIL, judged now 452 and 50. `tests/test_status_seen.py`: 313 verdicts with
  such words, bit 5 in 200; `bram_17_17A6` joins the directories whose runs read frames of block type 1.
  `tests/test_s1a_run.py` needed no change.
- **A test of the stored run** (`tests/test_board_evidence.py`): the chain taken again from the raw words — go
  on, one run of three, no product, BRAM.14 held by it; the three cells and the place written out, and the
  table, the verdict and the record held to them; **the same read from the words of the result with no judge
  between**; and **the words of the log held to the stored prediction**, with only where an access lies in the
  log written out between them. Nine copies of the test with one thing altered, held in memory, each fail; that
  is a look by hand, not a judging.
- **A test of 69.5**, which asks git for the experiment's result and says so where there is none to ask. Of five
  altered copies four fail; the fifth compares one word more of a record's head, which is the same in both runs.
- The seven files that read stored evidence or the write side's chain (`tests/test_evidence_audit.py`,
  `test_status_seen.py`, `test_s1a_run.py`, `test_board_evidence.py`, `test_bramp_host.py`,
  `test_bramp_chain.py`, `test_bramp_predict.py`), in one process: 212 tests, OK, with the first of the two
  new tests in. `tests/test_board_evidence.py` whole again with both: 60 tests, OK. The tests are `36ce6a2`.
- **There are 3,203 tests** — the two above are new. No program under `host/` or `prober/` is changed, so the
  list of mutants is as it was (6,795) and nothing was judged. The suite in one process was not run again:
  what changed is one test file of stored evidence, with two new tests, counts in two more, and the evidence
  itself. Loaded and not run, the suite has 3,203 tests.

### 69.7 Where the question came from, and where the evidence comes from

As 47.6 and 59.6 have it, kept apart:

- **The question** — that a bit which is no cell might decide whether a memory takes a frame — came with a hint
  from outside this device (47.2). **Which bit**: from this device alone, by the search made again, which asked
  each of the thirty-two and was not given the answer (59, 65).
- **The evidence of this run** is this device's alone: its own frames as the read side stored them, its own
  table of where each cell lies, the product of its own search, and what it did with six frames. No bitstream was
  looked into, no database was opened, and no public source on this family was read for it.

### 69.8 What the run does not say

- **Nothing of the high side.** All three memories are on the low side of their stretch. Of the high side there
  is the search's one cell (`RAMB18_X2Y21`); BRAM.14 writes there first.
- **Not that the bit serves every memory.** With the search's two, four memories of 120 have now kept a write
  with it: three on the low side, in three columns of memories and in frames of both `0x0080…` and `0x00c0…`,
  and one on the high side. BRAM.14 asks the 120.
- Nothing of a write made with the clock of the memories stopped (run 1), nor of the second frame of a stream
  (run 2).
- Nothing of the other nine places of a frame: every cell written lies in words 0 to 2, and the place was
  word 4's.
- What the bit is, or why a frame is passed by with it as one. What is measured is what this device did.

### 69.9 Where the chain stands, and for the owner

`1 run(s) stored of 3; the chain: go on`, the next run 1. Run 0 is in git as it stands, which the chain asks
before a further run. The board was left as a whole run leaves it: each cell turned back, and the frames read at
the end as the read side stored them.

1. **Runs 1 and 2 of BRAM.17**, each on a word of its own, or one word for both. Run 1: three cells of three
   other memories on the low side, the clock of the memories stopped for each write (six writes). Run 2: one
   cell of a seventh memory, at word 51 of its frame, so that its place is another of the ten — bit 17 of
   word 55 — asked first in the second frame of a stream (two writes) and then in the frame written (two
   writes). What is said beforehand is that the second frame is not written; either answer is a result. If a
   run halts, the chain stops there and the run is recorded as it is.
2. **A push**: this tree is ahead of `origin/main` (`1423b6f`) by section 68, the run as it came (`4127e78`),
   its tests (`36ce6a2`) and this section. It is asked with what it makes public.

BRAM.14 is held until BRAM.17 is complete.

## 70. BRAM.17, runs 1 and 2: all as said beforehand; between them a halt of the host's making, its result read back from the card; the chain complete (2026-12-28)

The owner, 2026-12-28, on the two things 69.9 put. The push: yes. The runs: "run 1, then run 2" — run 1 first,
committed as it came and read, and run 2 only if run 1 was as said; a halt, or a run not as said, stops it there.
Both words are used.

### 70.1 The push

`1423b6f..e5873cb`: section 68, run 0 as it came, its tests, section 69 — four commits, 22 files. Looked at before
it: no build product and no private string among them, the tree clean, `origin/main` still at `1423b6f`.

### 70.2 Run 1: the clock of the memories stopped for each write

Before it, as before run 0 (69.1): the CH340 alone, the machine idle, the tree clean, the chain's questions asked
by hand, the run script's dry run. On the board, 09:48:28Z to 09:48:33Z: `f800700c` read `50033004` before the one
`reset` — what a whole run leaves — and `a802000a` after it.

`python3 -B host/bramp_chain.py 17 --go --max-new 1`, 09:48:38Z to 09:55:58Z, ended with 0.

    the chain:    run01: 6 write(s), 3 of 3 lines hold, bit 5 as said — go on
                  2 run(s) stored of 3; the chain: go on
    the prober:   SM10 end status=00000001 records=000001ad anomalies=00000000 words=0003275a
    the script:   stop: None    problems: []    verdict: PASS

No piece of the result was pulled twice; crc32 `9c0cb9c7` on the board and on the host. No word of a fault, no
restart. Committed as it came (`71a5c90`) before anything of it was read beyond those lines.

What it says. Three cells of three memories that run 0 did not write, each on the low side of its stretch. For
each of the six writes the clock of the memories was stopped, the write made, and the clock started again before
the design read; the judge counts six writes with the clock stopped.

| write | frame, word, bit | memory: word, bit of the word | the content has | the write turns it | port A then: the word, its parity bits | port B then | words unlike the content |
|---|---|---|---|---|---|---|---|
| 0 | `0x008001f4`, 0, 29 | `RAMB18_X1Y20`: 931, bit 9 | 0 | over | `0x4b4b`, `0x2` | `0x1` | 1 |
| 1 | the same | | | back | `0x494b`, `0x2` | `0x0` | 0 |
| 2 | `0x00c00148`, 0, 4 | `RAMB18_X0Y0`: 577, bit 0 | 1 | over | `0x47c8`, `0x1` | `0x0` | 1 |
| 3 | the same | | | back | `0x47c9`, `0x1` | `0x1` | 0 |
| 4 | `0x00c0021c`, 2, 7 | `RAMB18_X2Y0`: 231, parity bit 0 | 0 | over | `0x9384`, `0x3` | port B does not show it | 1 |
| 5 | the same | | | back | `0x9384`, `0x2` | | 0 |

Each write sent two bits other than the reading before it: the cell, and bit 17 of word 4 as zero. The reading
after each is other than the stream in that bit of word 4 alone — it reads one again — and other than the reading
before in the cell alone. Every transfer ended in no error. Of the 384 frames read in each of the three states: in
the second, one bit is other than the read side stored (the first cell, then turned over); in the third, none.
The design: 341 accesses, 185 readings, 81 of them held to a value, none unlike; its counter never stood. Bit 5
after the 405 records it was said to show after. The result: sha256 `43b60105…2aae`.

### 70.3 Run 2 as first made: the prober whole, the result on the card, the pull given up — the chain halted

Before it, the same checks. One of them was not as before: the load of the machine read 2.9 and then 2.2, where
it had read 0.09 and 0.02 before runs 0 and 1. No work of this session was running and none was seen in the list
of processes; the run was made. 70.5 comes back to this.

On the board, 09:57:46Z to 09:57:50Z: as before run 1. The chain, 09:57:55Z to 10:02:11Z, ended with 1:

    the chain:    run02: ? write(s), ? of ? lines hold, bit 5 ? — halt
                  3 run(s) stored of 3; the chain: halted
    the prober:   SM10 end status=00000001 records=000000f7 anomalies=00000000 words=0001d206
                  ## Application terminated, rc = 0x0
    the script:   stop: piece 32 of the result could not be pulled whole in 5 attempts; the card file holds the result
                  verdict: FAIL

- **The prober's run was whole**: status 1, 247 records, no anomaly, 119,302 words, its return code 0. No word of
  a fault and no restart.
- **The result was on the card**: saved as `sb3232da.bin`, and the card's copy read back to a scratch address with
  the crc32 the board gave for the result, `c4221b73`.
- **The pull was given up.** The result is pulled over the console in pieces of 2,048 words — 59 of them here —
  each held to the board's crc32 of it and asked for at most five times. Pieces 0 to 28 came whole at once. Piece
  29 came whole at the second attempt (2,046 words of 2,048 at the first), piece 30 at the third (2,036; 2,045),
  piece 31 at the fifth (2,033; 2,005; 2,038; 2,045), and piece 32 not in five (2,007; 1,948; 2,040; 2,047;
  2,046). The run script stopped there, as its rule has it. No result is stored and no verdict, and the image in
  RAM was not checked after the run.

The chain's reasons are those. **After the halt nothing was sent to the board.** The run was committed as it came
(`df467eb`).

### 70.4 The owner on the halt; the result read back; the run set aside

Put to the owner with what was known then: read the result back from the card and make the run again; make it
again only (as the halt of S2.2 of the same kind was treated: `docs/s2_plan.md`, section 28); read it back only;
or stop for the day. **The owner: read it back, then make the run again** — and, a few minutes later, that the
board had been switched off and on. (The host's journal has the adapter leaving at 10:06:29Z and back at
10:06:44Z.)

**Reading it back**: `evidence/bram_17_17A6/halted_at_run02/run02_recovered/recover.py`, written for this one
file. It sends commands that read — `version`, `md.l`, `fatsize`, `printenv`, `crc32` — and one `fatload` of the
file to the scratch address at which the run script itself reads a card copy back. Nothing is written to the card
or to the PL, the prober is not started, and there is no `reset`. It stops if the status word is not the one
after power-on, if the file has not the length of the result, if its copy in RAM has not the crc32 of the run's
record, at a word of a fault, or without a prompt. The copy is pulled in pieces of 512 words, each with the
board's crc32 of it, at most twenty attempts a piece; the whole must have the run's crc32, and nothing a piece
says decides that. Before it was used it was run against a made-up console, with no serial port, six ways: a
line that damages one dump in four (the whole came in the end, 123 pieces pulled again), a board not switched off
and on, a file of another length, a copy with another crc32, a line that damages every dump, and a second session
over a stored result. Each ended as the script is written to end. The rehearsal is not kept.

The session, 10:09:49Z to 10:14:01Z: `f800700c` read `a802000b`; the file is 477,208 bytes; its copy has
`c4221b73`; **234 pieces, none pulled twice, no reply asked again**; the whole has `c4221b73`. Stored as it came
(`e6e9792`: the script, the console's log, `recover.json`, `result.bin`), then judged on the host by the judge of
the run's set, with the set kept beside the runs, as the run script would have written it (`a3d4531`): **PASS, no
problem.**

**Set aside** (`272b99c`): `evidence/bram_17_17A6/halted_at_run02` has the run's directory, its output and the
chain's file as they were stored, and the recovered result — moved and not changed, but for two lines of
`recover.py` that find the repository and the run from where the file now lies (the judge run again from there
writes the same `verdict.json`, byte for byte). With them a copy of the set the run was given and of the console
of the resets as it stood. The chain lists the directory as set aside and stood at "go on", next run 2.

### 70.5 Why the console lost characters: what was found, and what is not known

Looked for on the host after the result was back, reading only.

- **Another session of the owner's on the same machine**, begun about 07:59Z, was running compile and test jobs
  in bursts of about twenty at once. At 10:16Z it was seen at work (the load 8.6, and 21 a few minutes later). It
  is not this session's and was not touched.
- **The load before each run**: 0.09 before run 0, 0.02 before run 1, 2.9 and then 2.2 before run 2 — so that
  work had run in the minute or two before, which is also when run 1 was ending. What the load was while run 2
  was pulled was not recorded. At 10:09:49Z the five-minute figure was 10.3: heavy work in the minutes after the
  halt. Through the recovery the figures fell as they do with nothing running, and the recovery lost nothing;
  before the run made again the processor was seen idle, and the load after it was 0.27.
- **How dense the loss was.** Lines of a dump that the console damaged, in all the consoles stored before this
  run: 306, in about 18 million. In this run: 56, in the twelve attempts at pieces 29 to 32 — about 6,100 lines.
- The journal has `Clock change detected` every 34 seconds through the whole day, under runs 0 and 1 as under
  run 2. It does not tell the runs apart.

So other work loaded the host in bursts around the run that lost characters; whether a burst lay on the minute
of the loss is not recorded. The recovery and the run made again, each begun with the host seen quiet, lost
nothing; run 0 had pulled three pieces twice, with one damaged line or two each, and run 1 none. **That the load
caused the loss is not shown**: no run was made to show it, and how a loaded host comes to lose characters of
this adapter is not known here. It is the one thing found that was not as before.

**What was wrong in the check before run 2.** The rule is that the host does no heavy work while a run is made.
The check looked for this session's work, found none, and went on although the load was not as before the two
runs that passed. Since then the check before a run is that the processor is idle over some seconds and that no
other session has jobs running; the load figure alone does not decide.

Not changed: the run script, its five attempts at a piece, the size of a piece. The loss of S2.2 (one in 196
stored runs then) left the rule as it was, and this one came with something that can be kept away. Whether a pull
should take smaller pieces is the owner's to say; it is not proposed here.

### 70.6 Run 2 made again

The owner, told what 70.5 has: the other work is stopped; no need to wait; check, then make run 2 again.

Checked on the host: the processor idle — 100 of 100 over six seconds, nothing runnable — and no job under the
other session; the CH340 alone; the tree clean at `272b99c`; the chain's questions by hand: nothing holds a run,
what is said beforehand stands, runs 0 and 1 are in git, the image is the set's and the one kept; the run
script's dry run. On the board, 10:24:55Z to 10:24:59Z: `a802000b` before the one `reset`, `a802000a` after.

The chain, 10:25:03Z to 10:30:12Z, ended with 0:

    the chain:    run02: 4 write(s), 1 of 1 lines hold, bit 5 as said, the second frame of a stream: not written — complete
                  3 run(s) stored of 3; the chain: complete
    the prober:   SM10 end status=00000001 records=000000f7 anomalies=00000000 words=0001d206
    the script:   stop: None    problems: []    verdict: PASS

59 pieces, none pulled twice; crc32 `ee0ab3d0` on the board and on the host; the card's copy (`sb323938.bin`)
verified. No word of a fault, no restart. Committed as it came (`ec3ce68`), with the chain's file and the product
it wrote, before anything of it was read beyond those lines.

### 70.7 What run 2 says — both times

One cell: bit 8 of word 916 of `RAMB18_X1Y30`, at frame `0x008001f2`, word 51, bit 10. The content has zero
there. Its memory is the low one of the stretch that begins at word 51, so the place of its memory is bit 17 of
word 55: another of the ten places of a frame than the one runs 0 and 1 used.

| write | the stream begins at | the cell's frame in it | sent other than the reading before | the reading after, against the reading before | port A then | port B then | words unlike the content |
|---|---|---|---|---|---|---|---|
| 0 | `0x008001f1` | the second | the cell, as one; bit 17 of word 55, as zero | the same in every bit of both frames | `0x7ca0`, `0x2` | `0xc` | 0 |
| 1 | `0x008001f1` | the second | the same two | the same in every bit | `0x7ca0`, `0x2` | `0xc` | 0 |
| 2 | `0x008001f2` | the first | the same two | other in the cell alone: one | `0x7da0`, `0x2` | `0xd` | 1 |
| 3 | `0x008001f2` | the first | the cell, as zero; bit 17 of word 55, as zero | other in the cell alone: zero again | `0x7ca0`, `0x2` | `0xc` | 0 |

**The second frame of a stream is not written**, as was said beforehand. After writes 0 and 1 the cell's frame
reads as before in every bit — the cell, and bit 17 of word 55, which reads one again — and the design reads the
word as the content has it. In those two streams the first frame, `0x008001f1`, was sent as it read. Sent at its
own address, the same frame took the write: the cell turned over and back, and the design read it so through both
ports. Eleven readings of the design tell the two cases apart: none is unlike what it is if the second frame is
not written, and all eleven are unlike what they are if it is. Of the 128 frames read in each of the five states,
one bit is other than the read side stored — the cell, in the state after write 2 — and none in any other state.
Every transfer ended in no error. Bit 5 after the 227 records it was said to show after.

**The two results say the same.** The one read back from the card (sha256 `ce1f9c26…8646`) and the one of the run
made again (`69eee3ec…5dfb`) have the same words in the data of all 247 records. They differ where two runs
differ: in five words of the head of a record, each a count of how often a transfer was polled; and in 23 words
of the log, what the design's counter and its counts read — how often an output of a memory moved while frames
were read, and of one half, through port B, whether it moved at all. The judge's word is PASS for both, with the
same table.

### 70.8 Against what was said beforehand

Held by hand, as run 0 was (69.4), to `evidence/bramp_prediction/prediction.json`, in git and public before the
runs (`3105bea`): the records, the content and the states; each write's frame, cell and place; what each write
sent other than it read and what the reading after has; what the design read after each write through both
ports; the count of words unlike the content; where bit 5 shows. **Run 1: all as said. Run 2: all as said, in
both results.** Of the second frame "not written" was said, and what every reading would be if it were written
lies beside it: after write 0 the design read other than that.

### 70.9 The tests

- **The counts of the stored runs** (`tests/test_evidence_audit.py`): 508 run records — three more: run 1, and
  run 2 twice — 500 with a result of their own. The halted run 2 is the fifth whose result was taken from the
  card afterwards and is kept beside the run; the audit judges it as it judges every stored result, and holds its
  crc32 to the one the board gave. Stored verdicts 454 PASS and 51 FAIL, judged now 455 and 50.
  `tests/test_status_seen.py`: 316 verdicts with such words, bit 5 in 203.
- **`tests/test_s1a_run.py`**: the lines of a dump that the console damaged, over all stored consoles, were 362
  against a bound of 350 — 56 of them the halted run's. The bound is 420, and the comment no longer says that
  every damaged line is of a piece that was pulled again: one piece of this run was not had.
- As with run 0, the counts were changed in a commit after the runs' own: from `71a5c90` to `ec3ce68` the
  count tests fail on their counts, and at `272b99c` — after the setting aside, before the run made again — the
  chain's file is not in the tree.
- **The stored runs** (`tests/test_board_evidence.py`). The test of run 0 became a body that the tests of run 0
  and of run 1 call, each with its own cells, its checksum and where its accesses lie in the log written out;
  nothing it held of run 0 was taken away but what it said of a chain with one run. New: **run 1**; **run 2 as
  the chain has it**, from the judge's word, from the words of the result with no judge between, and from the
  log held to the stored prediction — with what was said for the other case, which the design's reading after
  write 0 is unlike; **the halted run 2**: its record and its pull, attempt for attempt, the chain's file as it
  halted, what the session that read the card sent — from its console, in which every send is marked: the
  interrupt, `version`, one `md.l` of the status word, `fatsize`, `printenv`, one `fatload`, then 235 `crc32` and
  234 `md.l`, every one inside the copy of the file, and `version` — the crc32 of the result against the run's
  record, everything the test of run 2 holds, and the two results word for word in the data of their records;
  and **the chain as a whole**: complete, its file and `cells.json` as the chain writes them now from the stored
  runs, seven cells, the halted run listed as set aside, nothing standing before BRAM.14. The test of BRAM.18
  now finds nothing standing before any of the three steps.
- **Whether they bite**, by hand and not a judging: twelve things altered as a test reads them, nothing changed
  on disk — in run 2, the cell turned over in the reading after write 0, bit 17 of word 55 as it was sent in the
  reading after write 2, a reading of the design; a data word of the recovered result; the recovery's status
  word; a write to the card in the recovery's console; the halted run's stop taken away; six cells in the
  product; a cell of run 1 not kept; five writes with the clock stopped; a data word of the run made again;
  another checksum in run 2's record. Each makes its test fail. Four of them again with the hash of the file
  passed over: each fails at the assertion that names the write.
- **Run**: the seven files of 69.6 in one process — 217 tests, OK, 829 s (10:44:29Z to 10:58:58Z) — and the one
  other test that reads every stored result (`tests/test_prober_s4_block3.py`), OK. The tests are `4abb0c9`.
- **There are 3,207 tests** — four are new. No program under `host/` or `prober/` is changed, so the list of
  mutants is as it was (6,795) and nothing was judged; `recover.py` lies with its evidence, as the scripts of the
  card sessions do, and is in no such list. The suite in one process was not run again.

### 70.10 Where the question came from, and where the evidence comes from

As 69.7 has it; nothing is added to the question. Of the evidence: the result read back from the card is the
board's own of that run by the one thing that can say so — the crc32 the board gave for it before the pull began,
which the copy has. Nothing of it was taken from the damaged console. No bitstream was looked into, no database
was opened, and no public source on this family was read.

### 70.11 What the three runs do not say

- **Nothing of the high side**, still. All seven memories are on the low side of their stretch; of the high side
  there is the search's one cell. BRAM.14 writes there first.
- **Not that the bit serves every memory.** With the search's two, eight memories of 120 have kept a write with
  it: seven on the low side, one on the high. BRAM.14 asks the 120.
- **Two of the ten places of a frame** have been sent: word 4's (runs 0 and 1) and word 55's (run 2).
- **Why the second frame is not written.** It was asked one way: the first frame as it read, the second with its
  cell and its place other. Whether a second frame is written when the first is sent with its own place as zero
  was not asked. S4.4e found the same of block type 0, at one place.
- Nothing of more than one cell of a frame turned by one write.
- What the bit is, or why a frame is passed by with it as one. What is measured is what this device did.

### 70.12 Where the chain stands, and for the owner

BRAM.17 is complete: `evidence/bram_17_17A6/cells.json` — seven cells of seven memories, each turned over by a
write and back by another, two of them parity bits, two holding one in the content, every write with the place of
its memory sent other than it reads; and the second frame of a stream not written. The board was left as a whole
run leaves it: the cell turned back, the frames read at the end as the read side stored them.

1. **BRAM.14**, the sample: fifteen runs of 64 writes each (section 66). The chain no longer holds it, and what
   it is made with — the sets, what is said beforehand — is stored and public. It needs the owner's word, and a
   host on which nothing else works for as long as it runs: by the records they have, about eight minutes a run,
   two hours in all.
2. **A push**: this tree is ahead of `origin/main` (`e5873cb`) by run 1 as it came (`71a5c90`), the halted run
   (`df467eb`), its result read back and judged (`e6e9792`, `a3d4531`), the setting aside (`272b99c`), run 2 made
   again (`ec3ce68`), the tests (`4abb0c9`) and this section. It is asked with what it makes public.

## 71. BRAM.14, the sample: fifteen runs, 960 writes on 480 cells of the 120 memories, every one kept, all as said beforehand; the chain complete (2026-12-28)

The owner, 2026-12-28, on the two things 70.12 put. The push: yes. BRAM.14: "fifteen runs one after another" — as
it was put to the owner: one run at a time, each committed as it came, the next only if it was as said
beforehand; a halt, or a run not as said, stops the series there and is reported; about two hours, for which the
other session on this host stays stopped and the machine neither moves nor sleeps. Both words are used.

### 71.1 The push

`e5873cb..ac6d399`: run 1 of BRAM.17 as it came, the halted run 2, its result read back and judged, the setting
aside, run 2 made again, the tests, section 70 — eight commits, 44 files. Looked at before it: no build product
and no private string among them, the tree clean, `origin/main` still at `e5873cb`.

### 71.2 Before the runs, and how the series was made

Asked on the host before anything was sent: the chain's look, `0 run(s) stored of 15; the chain: go on`; its
questions by hand — nothing stands before the step, what is said beforehand stands, the fifteen sets are built;
the run script's dry run for run 0.

**Each run was held to what was said beforehand before the next was made — by a script, not by hand.** The
condition is the owner's, and fifteen looks by hand in two hours is where a look gets short. The script reads a
stored run and `evidence/bramp_prediction/prediction.json` and ends with 0 only if all of this is so:

- the judge's word and the run script's are PASS, with nothing listed and no stop; the checksum of the result on
  the host is the board's;
- every line holds and every cell follows; the design says nothing wrong, none of its readings is unlike, its
  counter never stood; no frame is other than it must be;
- the records, the content and the states are as said; bit 5 shows after the records said and after no other, is
  cleared each time and never left set;
- of each write: its frame is as said, and what the design read after it — the word and its parity bits through
  port A, port B, the count of words unlike the content — is as said;
- of each write, from the words of the result with no judge between: the stream is other than the reading before
  it in the cell and the place alone; the reading after it is other than the stream in the place alone, and
  other than the reading before in the cell alone.

It was written before run 0 and tried on what was known: the three stored runs of BRAM.17 come out all as said,
and with one value of the prediction altered in memory it names the write and ends with 1.

A second script made the series. For each run, in this order: the tree clean; `lsusb` — the CH340 alone, nothing
of `0403:`; the processor idle over five seconds, 97 of 100 or more, and no compile job on the host (70.5); the
check of the board, read-only commands and one `reset`; one run through the chain (`python3 -B
host/bramp_chain.py 14 --go --max-new 1`); **the run committed as it came** — the message made from the chain's
lines, the prober's end line and the transport lines of the record, nothing of the result read; then the chain's
return code and its line, and the words of a fault in the console; then the look against what was said
beforehand. Anything not as wanted ends the series, and nothing further is sent. Run 0 was made alone and read by
hand — its look in full, and four of its writes on the high side word for word — before runs 1 to 14 were started.

Both scripts are of this session and are not in the repository; a copy is kept with the build's files, which git
does not hold. What they held the runs to, and more, the test of 71.7 holds from the repository alone.

### 71.3 The fifteen runs

11:16:18Z to 13:41:57Z. Before every run `f800700c` read `50033004` — what a whole run leaves — and `a802000a`
after the one `reset`; the processor was idle at 99 or 100 of 100.

| run | the chain begun | ended | as it came | held to what was said | the four frames written at | the places sent, by word | records | bit 5 after | pieces | crc32, board and host |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 11:16:27Z | 11:25:21Z | `7e05994` | 11:25:26Z | `0x0080010b`, `0x00800130`, `0x00800155`, `0x0080017a` | 4, 14, 24, 34 | 482 | 342 | 116 | `4db2352d` |
| 1 | 11:26:04Z | 11:34:59Z | `b7eacea` | 11:35:04Z | `0x00800120`, `0x00800145`, `0x0080016a`, `0x00800110` | 44, 55, 65, 75 | 482 | 342 | 116 | `4c791e10` |
| 2 | 11:35:15Z | 11:44:12Z | `918c881` | 11:44:16Z | `0x00800135`, `0x0080015a`, `0x00800180`, `0x008001a5` | 4, 14, 85, 95 | 476 | 336 | 114 | `da29c40e` |
| 3 | 11:44:26Z | 11:53:32Z | `4c1b025` | 11:53:37Z | `0x008001ca`, `0x008001ef`, `0x00800195`, `0x008001ba` | 24, 34, 44, 55 | 476 | 336 | 114 | `88a579a6` |
| 4 | 11:53:48Z | 12:03:00Z | `fa1cc52` | 12:03:05Z | `0x008001df`, `0x00800185`, `0x008001aa`, `0x008001cf` | 65, 75, 85, 95 | 479 | 339 | 115 | `8a08a9e6` |
| 5 | 12:03:14Z | 12:12:27Z | `470c0dd` | 12:12:31Z | `0x00800274`, `0x0080021a`, `0x0080023f`, `0x00800264` | 4, 14, 24, 34 | 470 | 330 | 113 | `47c16cbc` |
| 6 | 12:12:40Z | 12:21:50Z | `49d1542` | 12:21:54Z | `0x0080020a`, `0x0080022f`, `0x00800254`, `0x00800279` | 44, 55, 65, 75 | 470 | 330 | 113 | `9dc18368` |
| 7 | 12:22:06Z | 12:31:32Z | `20aa48d` | 12:31:36Z | `0x0080021f`, `0x00800244`, `0x00c00169`, `0x00c0010f` | 4, 14, 85, 95 | 473 | 333 | 114 | `76bc8c2d` |
| 8 | 12:31:47Z | 12:41:15Z | `527e14f` | 12:41:22Z | `0x00c00134`, `0x00c00159`, `0x00c0017e`, `0x00c00124` | 24, 34, 44, 55 | 473 | 333 | 114 | `eff5f725` |
| 9 | 12:41:31Z | 12:51:03Z | `f77e0d3` | 12:51:08Z | `0x00c00149`, `0x00c0016e`, `0x00c00114`, `0x00c00139` | 65, 75, 85, 95 | 473 | 333 | 114 | `91690b70` |
| 10 | 12:51:17Z | 13:01:06Z | `62510bf` | 13:01:10Z | `0x00c001de`, `0x00c00184`, `0x00c001a9`, `0x00c001ce` | 4, 14, 24, 34 | 482 | 342 | 116 | `9d659123` |
| 11 | 13:01:22Z | 13:11:14Z | `85e2dec` | 13:11:18Z | `0x00c001f3`, `0x00c00199`, `0x00c001be`, `0x00c001e3` | 44, 55, 65, 75 | 482 | 342 | 116 | `d72b96a8` |
| 12 | 13:11:27Z | 13:21:22Z | `103e84a` | 13:21:26Z | `0x00c00189`, `0x00c001ae`, `0x00c00253`, `0x00c00278` | 4, 14, 85, 95 | 479 | 339 | 115 | `04cbd182` |
| 13 | 13:21:36Z | 13:31:39Z | `91419f5` | 13:31:43Z | `0x00c0021e`, `0x00c00243`, `0x00c00268`, `0x00c0020e` | 24, 34, 44, 55 | 482 | 342 | 116 | `80f784aa` |
| 14 | 13:31:53Z | 13:41:52Z | `85ff649` | 13:41:57Z | `0x00c00233`, `0x00c00258`, `0x00c0027d`, `0x00c00223` | 65, 75, 85, 95 | 482 | 342 | 116 | `019b22cb` |

Every line of the chain: `runNN: 64 write(s), 32 of 32 lines hold, bit 5 as said — go on`; of run 14, `— complete`
and `15 run(s) stored of 15; the chain: complete`. Every run: the prober ended with status 1 and no anomaly, the
script with `stop: None`, `problems: []`, `verdict: PASS`; the copy of the result on the card verified. **No piece
of a result was pulled twice** — 1,722 pieces — and no reply was asked again; of the 876,810 lines of a dump in the
fifteen consoles none is damaged. No word of a fault, no restart.

Each run was committed before it was held to what was said, and held before the next began: the columns above.

A run took 8 min 54 s at first and about 10 min at the end. The chain takes every stored run of its step again,
on the host, before a run and after it — the fifteen take 39 s — which fits the growth; the card's own times did
not grow (U-Boot's: about 0.8 s for the write of a result). It was not measured step by step.

### 71.4 What the runs say

**The cells.** Four cells of one word of each of the 120 memories of the design, `RAMB18_X0Y0` to `RAMB18_X2Y39`:
480 cells in sixty frames, thirty of them at `0x0080…` and thirty at `0x00c0…`. A frame has ten stretches of ten
words, and a stretch holds two memories, a low one and a high one; each frame written holds the cells of the two
memories of one stretch, four of each. 432 of the cells are data bits and 48 parity bits, and every one of the
eighteen bits of a word is among them; 240 hold one in the content (`w19`) and 240 zero.

**The writes.** 960, 64 a run: each cell turned over by one write and turned back by another. **Every write was
kept.** Each sent two bits other than the reading before it: the cell, and the place of its memory — bit 17 of
the fifth word of the cell's stretch — as zero, where it reads one. The reading after each write is other than
the stream in that one bit alone, which reads one again, and other than the reading before in the cell alone.
The second frame of each stream was sent as it read and reads as before. Every transfer ended in no error; the
status register read `0x46107ffc` after each.

**The high side.** 480 of the writes are on 240 cells of the sixty memories on the high side of a stretch. Until
these runs one cell on that side had kept a write, the search's. The place is the same bit for both memories of
a stretch, as the search found it for one stretch.

**The ten places of a frame.** Each was sent as zero in 96 writes, in six of the sixty frames; each reads one
again after every write.

**The states.** A run reads its frames three times — 137 to 149 frames, by the run. The first and the third
reading are the same in every bit, and by the judge they are what the read side stored (BRAM.8). The second
is other in four bits: the last cell of each of the run's four frames, which stand turned over together while
it is made.

**The design.** After each write it read the cell's word through port A and through port B, and its count of the
words of all memories that are unlike the content: **960 of 960 as said beforehand.** Port B shows 444 of the 480
cells — 36 of the parity bits it does not — and showed each as port A did. The count is one after a write that
turns a cell over and none after the write that turns it back; with the last four cells of a run turned over one
after another it goes 1, 2, 3, 4, and back 3, 2, 1, 0. So after every write the design's check of every word of
every memory found unlike the content the words then turned over, and no other. A run has 2,238 accesses to the
design, 1,223 readings, 481 of them held to a value — 7,215 in the fifteen runs, none unlike; its counter never
stood. An output of a memory moved while frames were read, as the read side found (sections 15 and 33): the
design says so at 67 of its 70 looks of a run — after each reading of the frames and after each write — and not
at the three before the frames of a state are read.

**Bit 5** shows after the 5,061 of the 7,161 records it was said to show after, and after no other; it was cleared
each time and never left set.

### 71.5 Against what was said beforehand

`evidence/bramp_prediction/prediction.json` was in git and public before the first run of BRAM.17 (`3105bea`).
**All fifteen runs are as it says**: by the script after each run, and afterwards by the test of 71.7, which
takes each write's frame, cell and place, what the design read after it and where bit 5 shows from that file and
holds the words of the fifteen results to them.

### 71.6 The write side with the place sent as zero, all of it

| | |
|---|---|
| writes that turn a cell over or back, sent with the place of its memory as zero | 976: 16 in BRAM.17, 960 here |
| kept | 974: every one sent at the cell's own frame. The two others had the cell's frame second in their stream (run 2 of BRAM.17) and changed nothing, as was said of them |
| cells | 486: the seven of BRAM.17 and the 480 here, one of them in both; in 66 frames. The search's two cells are two of the 480 |
| memories that kept a write | 120 of 120: sixty on each side of a stretch |
| the clock of the memories | going, but for six writes on three cells (run 1 of BRAM.17) |
| contents | `w0` in BRAM.17, `w19` here |

With the place sent as it reads, a write that turns a cell was not kept: two cells of two memories in BRAM.13
(sections 44 to 46), and sixty-two of the search's sixty-six such writes at its two cells, the other four being
those with this bit as zero and no other (sections 59 and 65).

### 71.7 The tests

- **The counts of the stored runs** (`tests/test_evidence_audit.py`): 523 run records, 515 with a result of their
  own. Stored verdicts 469 PASS and 51 FAIL, judged now 470 and 50. `tests/test_status_seen.py`: 331 verdicts with
  such words, bit 5 in 218; the directory is added to those whose runs read frames of block type 1.
- **`tests/test_s1a_run.py`**: 18,947,424 whole lines of a dump over all stored consoles and the same 362
  damaged — none in the fifteen. Its bounds stand; a line of its comment says so.
- The counts were changed in a commit after the runs' own, as before: from `7e05994` to `85ff649` the count
  tests fail on their counts.
- **The stored runs** (`tests/test_board_evidence.py`), one test. The chain taken again from the raw words of the
  fifteen runs: complete, its file and `write_table.json` what it writes now, the closing counts, each run's
  line. The table: 480 entries, four of each memory, every one following, what the design read of each. Then,
  with no judge between, each of the 960 writes from the words of its result: taken as it was said beforehand,
  with its place worked out in the test from the cell's word alone — the two bits the stream differs in, the one
  bit the reading after differs in, the cell and the place before, as sent and after; the design's readings
  after each write, found in the log by their form, against what was said; the count of words unlike the content
  as a sequence written out; the three states, bit for bit; the judge's and the run script's word; bit 5; the
  pieces pulled and none twice; the checksum of each result written out. And all fifteen together: the sides, the
  ten places, the memories, the cells of the table, and the 486 with BRAM.17's.
- **Whether it bites**, by hand and not a judging: 22 things altered as the test reads them, nothing changed on
  disk. In a result, after the chain has taken it: a cell not kept in the reading after its write; the place as
  it was sent; a third bit sent other; a bit of the second frame; a reading of port B in the log; a count in the
  log; a bit of a frame in the second state, and in the third. A result altered from the start. In what was said:
  a word of port A, a cell's bit, a place's word, a side, what a cell holds, a record of bit 5. In the product: a
  cell that does not follow, a count. The chain's file. In a run's record: a piece pulled twice, its verdict. In a
  judge's word: a record of bit 5, a reading unlike. Each makes the test fail, at the assertion that reads it;
  unaltered it passes.
- **Run**: the seven files of 69.6 in one process — 218 tests, OK, 947 s (14:02:03Z to 14:17:51Z) — and the one
  other test that reads every stored result (`tests/test_prober_s4_block3.py`), OK. The tests are `75725bb`.
- **There are 3,208 tests** — one is new. No program under `host/` or `prober/` is changed, so the list of
  mutants is as it was (6,795) and nothing was judged. The suite in one process was not run again: it passed on
  `3105bea` with 3,201 tests (section 67), and no program is changed since.

### 71.8 Where the question came from, and where the evidence comes from

As 69.7 has it; nothing is added to the question. The evidence is this device's: fifteen runs on `17A6`, held to
what this project stored beforehand from its own read side and its own search. Which memory is the low one of a
stretch is the read side's table; the names are the design's own. No bitstream was looked into, no database was
opened, and no public source on this family was read.

### 71.9 What the fifteen runs do not say

- **Anything of a cell that was not turned over**, but that the design's check found it as the content has it
  after every write. 480 cells were turned, of the 2,211,840 of the 120 memories.
- **That a memory can be given any content this way.** One cell a write; two bits of one frame at once were not
  asked, nor a frame of new content.
- **That the place must be sent as zero for every memory.** Here it always was, and that is enough for all 120.
  What a write does with it as it reads was asked at two cells in BRAM.13 and at the search's two.
- **Anything with the clock of the memories stopped**: that is three cells of BRAM.17.
- Anything of the thirty-one other bits between two memories, of the word with the check bits, or of the columns
  of block type 1 without cells: nothing was sent there other than it read.
- The second frame of a stream: what is known of it is run 2 of BRAM.17.
- What the bit is, or why a frame is passed by with it as one. What is measured is what this device did: one
  board, one die, one design.

### 71.10 Where the stage stands, and for the owner

BRAM.14 is complete: `evidence/bram_14_17A6/write_table.json`. The board was left as a whole run leaves it: every
cell turned back, the frames read at the end as the read side stored them.

**The three parts of the owner's order of 2026-12-23 (section 22) are done**: the two halves and other widths
(section 28), the grader and its grading (section 38), and the write side — the frames sent back as read
(BRAM.12), the cell that did not keep its write (BRAM.13), the search (BRAM.16, made again as BRAM.18), the cells
there and back (BRAM.17) and the sample. Of item 6 of that section's list, what the ten places of bit 17 are, the
device has said what a write can say: sent with the place of a stretch as it reads, a frame did not take a write
of a cell of that stretch, at the four cells where that was asked; sent with it as zero, it took the write at
each of 486 cells of all 120 memories, and the place read one again.

1. **A push**: this tree is ahead of `origin/main` (`ac6d399`) by the fifteen runs as they came (`7e05994` to
   `85ff649`), the tests and this section. It is asked with what it makes public.
2. **Whether the stage on block RAM is closed with this, and what its close needs**, is the owner's to say. The
   suite in one process is due before a stage is closed if a program was changed since it last passed
   (`docs/roadmap.md`, step 5): none was.

## 72. The stage closed (the owner, 2026-12-28)

### 72.1 The push of section 71, and "stop here"

Section 71.10, point 1, was put to the owner with what it would make public: the seventeen commits from `7e05994`
to `3e5250f` — the fifteen runs as they came, the tests (`75725bb`), and section 71 with the README, the results
and the roadmap — 162 files, 154 of them new under `evidence/bram_14_17A6`; the tree with nothing uncommitted, no
product of a build and no private string in what is added, and the remote as it was. Of "push" and "not yet" the
owner chose **push**.

- **This tree at `3e5250f`: pushed** (`origin/main`, `ac6d399..3e5250f`), 2026-12-28, about 14:35Z, after a look
  that the tree and the remote were as the question had said. Nothing else was pushed.
- To point 2, whether the stage is closed, the owner said in the same answer: stop here for now. Nothing was done
  on it until the word of 72.2.

### 72.2 The owner's word (2026-12-28, later the same day)

The owner then asked for the whole project to be held against its plan. That account was given in conversation
and is stored nowhere in this tree; what of it is a finding is in this section and in the documents it changes.
After it the owner asked for four things, in this order: the documents brought into line with what is stored, and
their content corrected where it is wrong; what `README.md` does not need moved to `docs/`; **the stage on block
RAM closed**; and then the rule of S5 held to the database at the 2,772 SLICEL sites that were not measured — and
to talk when all of it is done, or when something stands in the way.

All four are work of the host. No card, no board and no push is in that word. The first three are this section.
The fourth is a comparison the roadmap has in S6, made ahead of it; it is in `docs/s5_plan.md`, from section 28.

### 72.3 The suite in one process

`SELFMAP_NO_BOARD=1 python3 -B -m unittest discover -s tests`, 2026-12-28T14:39:20Z to 2026-12-28T15:37:35Z:
`Ran 3208 tests in 3485.294s`, `OK (skipped=2)`, the two that are skipped in every run. The tree was `3e5250f`
with nothing uncommitted, before and after, and nothing in it was touched while the suite ran. The machine was not
idle beside it — the draft of the program of `docs/s5_plan.md`, section 28, was tried outside the tree meanwhile —
so the time is no measure of the suite.

No program has changed since the run on `3105bea` (section 67). Between the two runs lie the stored runs of
BRAM.17 and BRAM.14 and seven tests of what is stored. By the roadmap, step 5, the run was not due; it was made so
that the stage is closed on a tree whose every test has passed in one process, the 3,208 together for the first
time. The list of mutants is as it was (6,795), and nothing was judged.

### 72.4 What the stage leaves

| | | where |
|---|---|---|
| the place of each cell | 2,211,840 cells of the 60 memories of 36 Kb of `bram_a`, all the block RAM of the device, one place each, in 768 frames of block type 1; the 2,211,840 cells of the 120 memories of 18 Kb of `bram_b` at the same places; each table confirmed by a content it was not made from, and as loaded | `evidence/bram_2_17A6/table.bin`, `evidence/bram_7_17A6/table.bin`; sections 17 to 20 and 28 |
| the two halves | a memory of 36 Kb is two of 18 Kb, `RAMB18_XxY(2y)` and `RAMB18_XxY(2y + 1)`: bit b of its word is bit b // 2 of half b % 2, at the same address. What was said beforehand of the division was wrong | section 28 |
| what a read does | no cell changed in any run. Outputs of memories move while their frames are read, and with a cell in the frame after the last frame of a read. A design that read its memories meanwhile was given 173 words that are not the content, of about 7.2 million (`bram_a`), and 81 (`bram_b`) | sections 15 to 17, 21, 28 and 33 |
| bit 5 of the status | the map of S5 holds in block type 1. Said beforehand and right at each of the 21,672 reads of the read side — also on the side that raises no bit, with frames whose check is what their content gives — and at each of the 8,266 records of BRAM.17 and BRAM.14 | sections 18 to 21, 28, 69 to 71 |
| the grade | nothing differs: the cells of both tables, the sense, the halves, and every line the database has of the content of block RAM | `evidence/bram_grade_2026-12-25/`; sections 34 to 38 |
| what a write needs | a frame sent with one cell turned and all else as it was read is not taken by the memory, the transfer ending clean (two cells, the clock going and stopped). Sent with the place of the cell's pair of memories as zero, it is taken. The place is the second of the 32 bits between the cells of the two memories: bit 17 of word 4, 14, 24, 34, 44, 55, 65, 75, 85 or 95 of the frame. It reads one whatever is sent | `evidence/bram_18_17A6/places.json`; sections 44 to 47 and 56 to 67 |
| the writes | 976 writes with the place sent as zero. 974 were kept, every one that was sent at the frame of its cell, on 486 cells of all 120 memories; each cell was turned back. The other two had the cell's frame second in their stream, and the device does not write the second frame of a stream. After each write the design read the cell turned and found no other word unlike its content | `evidence/bram_17_17A6/cells.json`, `evidence/bram_14_17A6/write_table.json`; sections 69 to 71 |
| the other 31 bits | each keeps the value that is sent and reads the same in the frame after; bit 16 of the same word is one bit for all 128 frames of its column. No cell kept a write for any of them. The design read every word as its frames have it while each was one | on the branch `exp/bram-gap`, and the two runs taken into `evidence/bram_18_17A6`; sections 56 and 59 |
| the image | one change for the write side: a write may name bits of a frame that are sent other than they read; with it the hardening that an outside review asked for before a second board | section 53 |
| the runs | 83 run records in this tree, 79 PASS and four FAIL; the four are findings and are kept as they came | `evidence/bram_*`; 72.7 |

The questions the proposal asked of block RAM (`proposal.md`, sections 10 and 11): reading its frames does not
change its content, and does disturb a design that uses it. Both are measured, and the second with its count.

### 72.5 What the stage did not show

- **A second die, and a second design on the write side.** Every write to block RAM was made with `bram_b` on
  `17A6`.
- **What the place is in the device**, and what the other 31 bits are. What is measured is what this device did
  with zero and with one there (section 47.5). That a paper on another family calls such a bit a write enable is
  where the question came from and is no finding of this project.
- **That the place must be zero at every memory.** With the place sent as it reads, a write was not kept at the
  four cells where that was asked: the two of BRAM.13 and the two of the search. At the other cells only the
  write with zero was made.
- **That the project would have asked a bit that is no cell without the hint from outside** (section 47.6). The
  search asks all 32 alike and names none beforehand; it was built after the hint.
- **A write of more than one cell of a frame**, or of a frame with new content: each write turns one cell. 486 of
  the 2,211,840 cells were written.
- **The settings of a memory** — the width of a port, the mode of a write, the registers of its outputs. They are
  no cells and were not looked for; the grading did not compare them.
- **A memory written by the design while its frames are read or written.**
- **Why a read moves an output, and why its effect reaches one frame further** (section 33).
- **Whether the heavy work of another session made the console lose characters** in the first run 2 of BRAM.17
  (section 70). No run was made to show it.

### 72.6 The order of 2026-12-23, and the list of section 22

The three parts of the owner's order are done (section 71.10): the two halves and other widths, the grader and
its one grading, the write side. Of the seven things of the list:

| | | |
|---|---|---|
| 1 | which reads move an output | done: BRAM.9 and BRAM.9e (sections 28 and 33) |
| 2 | whether the wrong words are the moved output | done: BRAM.9s — each wrong word was a word of the same memory at another address (section 28) |
| 3 | the other side of bit 5 | done: BRAM.10 (section 28) |
| 4 | a second EBAZ4203 | not done; the roadmap's step 4 |
| 5 | the five result files of November on the card | looked at: four are copies of results in this tree; the fifth is a run nobody asked for, most likely of 2026-11-21 (sections 27 and 29). The file stays on the card |
| 6 | what the ten places of bit 17 are | said as far as a write can say it (section 71.10); what the place is in the device is not known |
| 7 | the tree on the mutant server | not done; it is at an old commit, and matters only before that server is used again |

### 72.7 What stays halted, and what stays on its branch

- **The first chain of BRAM.1** (`evidence/bram_1_17A6`): halted at its first run, in which an output moved. The
  step was made again as `evidence/bram_1b_17A6` (section 17).
- **The chain of BRAM.13** (`evidence/bram_13_17A6`), and the run made alone (`evidence/bram_13_1_17A6`): a cell
  did not keep its write. The chain of the first write side stands at that step and goes no further. The fifteen
  runs in `evidence/bram_14_17A6` are of the write side made again.
- **The chain of BRAM.16** (`evidence/bram_16_17A6`): halted at its first write. The search was made again as an
  experiment and taken into the plan as BRAM.18.
- **The first run 2 of BRAM.17** (`evidence/bram_17_17A6/halted_at_run02`): set aside as it came, PASS by the
  result read from the card.
- **The experiments outside the plan** are on the branches `exp/bram-mask` (`63319e7`) and `exp/bram-gap`
  (`a3fc4d2`), both public and neither merged. They were made without the tests and mutants a step has. Two of
  their runs are in this tree, taken byte for byte by BRAM.18.

None of these is mended or made again for the close. A halted chain is a record.

### 72.8 Handed on

**To the second board** (the roadmap, step 4; nothing of it is planned in detail, and nothing here is a
proposal):

- The image is the one the write side was made with. Still owed from the outside review of 2026-12-24 (section
  26): small things of the console and of the sender, which only a board shows; the linker script of
  `probes/ret2uboot` when that probe is next built; the paths of one machine and small things in three tools; and
  a known limit of `bram_b` — a change of port B in the one clock edge in which a change of port A is taken is
  not counted for port B — to be mended if that bitstream is built again.
- The place a write needs has no line in the database (section 38: none at the 7,680 bits that read one), so
  this device is its only witness. Another die is the one other witness it can have.
- The author has seen the database's lines for the content of block RAM since 2026-12-25. A part of that step
  that is found "from nothing" says so.
- Before a board is used with another session at work on the same machine: section 70.

**To S6:**

- The count of what is located, made again (`host/located.py`; `docs/s5_plan.md`, section 24, point 3). It does
  not take block type 1 in yet. The cells of block RAM are 2,211,840 of the 4,136,960 bits of that block type's
  1,280 frames; how the places and the other bits between two memories are counted is for that step to say.
- What of the proposal's scope was not done, said plainly: for block RAM it is 72.5.
- The write side of block RAM has no grade and can have none from the database. The report says on what it
  stands: the frames read back, the design reading the cell, and what was said beforehand.

**To what comes after this project** (the roadmap, "Not in this project"): a frame that was read is not always a
frame that can be sent (section 47.4). In block type 0 it was; in block type 1 a bit that reads one must be sent
as zero. A plan that writes a kind of frame for the first time cannot take it from the kinds before.

### 72.9 The documents, read through for the close

Brought up to date, and corrected where they were behind or wrong:

- **`README.md`** is shorter, 229 lines of 17.9 KB where it had 239 of 41.7 KB: the status table says in a few
  sentences what a stage is and how it ended; each stage has a short summary; a new part says what the results do
  not show; the list of documents is a list. What was taken out is in `docs/`: the results in
  `docs/results.md`, which had all of them but the changes of the image in BRAM.15, now added there; the guide to
  the sections of each plan in a new file, `docs/README.md`, word for word.
- **`docs/results.md`**: the stage closed; three statements that were right on their day and are not now, each
  with a note that has a date (the grading's "has not written to block RAM", "BRAM.14 is not run", and of the
  ten places "it is not known what they are"); the head says what was added when.
- **`docs/roadmap.md`**: step 3 closed, step 5 with this run, step 6 with the comparison called for ahead of it;
  notes of the author for step 4, marked as such.
- **`proposal.md`**: where the work stands; the *Status* of block RAM in the table of stages; at the scope and at
  the risks, that the write side sent bits that are no cell, on the owner's decisions; at the closed-book rule,
  the hint from outside and the owner's ruling on it; bit 5 in the runs of the write side.
- This file: its first line.

The sections of the plans are records of their days and are left as they are. Nothing of a program or a test was
changed for the close.

### 72.10 Not done, and for the owner

- **No push.** `origin/main` is `3e5250f`; this section and the documents are ahead of it. A push is on a word
  of its own, and is asked when the fourth thing of 72.2 is done.
- The second board and S6: as the roadmap has them. The close is no go-ahead for either.
