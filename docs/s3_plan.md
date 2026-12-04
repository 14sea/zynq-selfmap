# S3 — flip-flop state: plan (2026-11-26; agreed by the owner the same day, all ten points as recommended — section 12)

S2 found where the content of LUT RAM and of shift registers lies in configuration memory. S3
asks the same of flip-flops: user logic sets a flip-flop to a known value, the state is
captured into configuration memory, the configuration is read back through PCAP, and the
places where the values land are the answer. The proposal (section 7) calls S3 optional and
read-only; one of the first things this document has to say is that capture, by UG470's own
words, is a write by the device into configuration memory cells (section 2), and so the
owner has to decide what kind of step it is.

This document proposes how S3 is cut into steps, the probe design it needs, and details the
first steps. The later steps are outlined; each gets a proposal of its own when the step
before it has answered. The points for the owner are in section 11. **No board run happens
without the owner's word for that step.**

Every statement below about a document was checked against its text on 2026-11-26 (UG470
v1.17, UG585 v1.15), every statement about the prober and the designs against the source at
commit `d30f1d3` and after; the simulation models are those Vivado 2025.2 ships
(`data/verilog/src/unisims/`). Where something rests on general knowledge of the device
family it is marked as that; such things may stand in this document and go into no program
and no judge.

## 1. What S3 is to deliver

The proposal, section 7: "Flip-flop state through GCAPTURE", optional, no write of
configuration memory, its output a "flip-flop bit table (closed-book)". Section 4 says that
flip-flop state has no place in the copied schema and is recorded beside it, in a document
modelled on it. Of the open questions of the proposal's section 11, S3 is where this one is
answered:

| question | in S3 |
|---|---|
| 6. Does GCAPTURE work through PCAP, and does it disturb the design? | S3.1 (does a capture happen at all, and is the design undisturbed), S3.2 (is anything seen) |

And one thing S2 left (`docs/s2_review.md`, section 6, item 9): bit 5 of `devcfg.INT_STS`
shows after reads of frames whose content is one cell away from what was loaded. A capture
changes cells that were loaded; S3 will meet it as a matter of course.

## 2. What is known going in, and what is not

| fact | source |
|---|---|
| "Readback Capture is a superset of Readback Verify—in addition to reading all configuration memory cells, the current state of all internal CLB and IOB registers is read" | UG470, chapter 6 |
| "Users can sample block RAM outputs, and CLB and IOB registers by instantiating the CAPTUREE2 primitive in their design and asserting the CAP input on that primitive while the design is operating. On the next rising clock edge on the CAPTUREE2 CLK input, the internal GRDBK signal is asserted, storing all CLB and IOB register values into configuration memory cells." | UG470, Readback Capture |
| "Register values are stored in the same memory cell that programs the register's initial state configuration, thus sending the GRESTORE command ... after the Capture sequence can cause registers to return to an unintended state." | the same |
| "Alternatively, the GRDBK signal can be asserted by writing the GCAPTURE command to the CMD register. This command asserts the GRDBK signal for two CCLK or TCK cycles, depending on the start-up clock setting." GCAPTURE is CMD code `01100`; RCAP (`00110`) "Resets the CAPTURE signal after performing readback-capture in single-shot mode" | the same; table 5-25 |
| COR0 (register `01001`, read/write), bit 23 `SINGLE`: "0: Readback is not single-shot. New captured values are loaded on each successive CAP assertion on the CAPTUREE2 primitive. Capture can also be performed with the GCAPTURE instruction in the CMD register. 1: Readback is single-shot. The RCAP instruction must be loaded into the CMD register between successive readbacks." Bits 16:15 `SSCLKSRC`, the start-up clock: CCLK, UserClk, JTAGClk | UG470, tables 5-23, 5-30, 5-31 |
| UG470's sample bitstream, for another part, writes COR0 `02003FE5` (bit 23 clear) | UG470, table 5-19 |
| `CAPTUREE2` has the ports `CAP` and `CLK` and one attribute, `ONESHOT`, `"TRUE"` by default | the simulation model Vivado ships |
| The prober reads IDCODE, CTL0 and STAT through PCAP as one word each; it sends nothing that writes but `CMD` (RCFG, DESYNC) and `FAR`, and has never sent GRESTORE | S2.0; `host/packets.py`; `docs/s2_review.md`, section 1 |
| The prober reaches the probe design on `M_AXI_GP0` and makes the accesses a list from the host names, writes only at offsets its image allows (four registers, and the shift registers' data where a set allows it) | S2.1 to S2.5; `docs/s2_plan.md`, section 30, point 5 |
| zynq-xpart established that GRESTORE disturbs a running design | the proposal, question 6 |

Not known:

- **Whether a capture through either way happens at all under this setup**: the PL configured
  by `fpga loadb` through PCAP, the prober in U-Boot's context. What "CCLK" is for a Zynq
  whose PL is configured from the PS, UG470 does not say and I did not find in UG585; for
  GCAPTURE that is what the length of the pulse depends on. `CAPTUREE2` names its own clock.
- **What COR0 holds** on our board, under our designs: so whether captures repeat or each
  needs RCAP. That `ONESHOT` is what sets `SINGLE` is my reading of the two names (general
  knowledge, not from a document read here).
- **Where any flip-flop's cell is.** S2 found LUT content only. Nothing in this project ties a
  flip-flop to a frame address.
- **What the cell of a flip-flop reads back before any capture**: by UG470's sentence, the
  initial state the bitstream gave it; this is not shown yet.
- **Whether a capture disturbs the running design**, or anything else in configuration memory
  (LUT RAM, shift registers). UG470 says nothing of it that I found; the warning it gives is
  about GRESTORE afterwards.
- **What it means for the cells afterwards.** By UG470's sentence a capture overwrites the
  cells that program the flip-flops' initial states. Our runs reload the design before every
  run (`fpga loadb` after a reset), so nothing would carry from one run to the next; within a
  run, nothing the prober does uses those cells but reading them.

## 3. Capture writes configuration memory cells — what kind of step S3 is

The proposal has S1 to S3 as stages that do not write configuration memory, and S3 as
capture. UG470's sentence above says that a capture stores the registers' values into the
cells that program their initial state: the device writes configuration memory, at our
request, at cells we do not choose and the frames of which we do not send. Nothing of a
frame is sent by us, no FDRI, no WCFG, no MASK or CTL0.

That is neither S2's kind of step (only user logic writes) nor S4's (we write frames). I put
it to the owner (point 2) with a recommendation: treat S3 as its own class — allowed under S3,
on the owner's word for each step as always, never with GRESTORE, and with the design
reloaded before every run, which every run does already. The proposal gets a dated note in
its sections 6 and 7 that says what a capture writes. The mutant rule of `docs/s2_plan.md`
section 35, which counts S3 among the stages that only read, is kept for S3 if the owner
agrees with this; the complete set before S4 stays as it is.

## 4. The method, in outline

The mirror of S2, with one step more: after user logic sets a state, the state is captured,
then frames are read.

1. **States.** The probe design holds a few flip-flops that the prober can set and read
   through registers. A *state* is a content of them. The prober sets a state through user
   logic, reads it back through user logic, *captures*, reads it back through user logic again
   (did the capture disturb it?), and then reads frames.
2. **Before any capture.** One pass of frames with no capture at all, so that what the cells
   hold as loaded is on record, and a capture's change can be told from it.
3. **Is anything seen, and where** (S3.2). States all zero, all one, all zero, each
   captured. A bit is a *candidate* if it follows them (or follows them inverted); every other
   bit must read the same in all three, but for the *restless* ones (point 5). The number of
   probe flip-flops is known; the count of candidates must be that.
4. **Which bit is which** (S3.3): code states and their complements, then singles, as in
   S2.3.
5. **Restless bits.** A capture takes every flip-flop of the design, not only the probes: the
   AXI front, the register file, the counter. Whatever of them differs from one capture to the
   next would show as a bit that follows something. Two things stand against it. The design is
   made so that the accesses before every capture end alike (a fixed write, a fixed read, then
   the capture) and the counter can be stopped by a register; and each state is captured
   twice, so that a bit that differs between two captures of one state is restless, listed,
   and kept out of the candidates. A restless bit inside the probes' candidates is a stop.

What the prober does on the board is set states, capture by a write to the design, and read;
the comparing is the host's, from the raw words, after they are saved.

## 5. The steps

| step | the question | PL design | new in it | writes |
|---|---|---|---|---|
| S3.0 | what does COR0 hold, under the carrier and under `s2a`? | the carrier, `s2a` | one more register read header; a new image | nothing |
| S3.1 | does a capture happen, from the design's side, and is the design undisturbed by it? | `s3a` (section 6) | our third design; the first capture; COR0 under it | user logic; the capture (section 3) |
| S3.2 | is flip-flop state seen in readback, where, and does a capture disturb anything? | `s3a` | reading block type 0 in captured states, and once before any capture | the same |
| S3.3 | which configuration bit is which flip-flop, in one slice | `s3a` | code states and singles; the description | the same |
| S3.4 | wider: more sites, other kinds of flip-flop | a second design | how far is decided when S3.3 is in | the same |

One new thing a step, as in S1 and S2: S3.0 has a new packet on known designs; S3.1 a new
design and the first capture, and reads only the reference frame; S3.2 is the first step that
looks for content.

**S3.0** is S2.0 once more, with COR0 (`28012001`, UG470's form of a one-word read of register
`01001`): the carrier, then `s2a`, three readings each, the reference frame first and last.
Its answer decides whether RCAP has to be proposed (point 5). It can be left out (point 4):
S3.2's three states show a single-shot capture by themselves — the second and third would
capture nothing — but only after a chain has been run for nothing.

**S3.1** sets the probes in four states and after each captures once, reading the probes
through the design before and after the capture, the counter before and after, and COR0,
CTL0 and STAT under `s3a`. Its outcomes, said beforehand, include: the capture write does not
return (the board is switched off and on, as for any PL access that hangs); the probes read
otherwise after a capture (a capture disturbs the design: a finding, and the stop of S3 as
planned); COR0 has bit 23 set under `s3a` though the design asks for repeated captures.

**S3.2** has the shape of S2.2: all 3,864 addresses of block type 0, since nothing says where
the cells are; in eight shares, several runs, of the order of an hour of board time, an
estimate from S2.2's. Whether block types 1 and 2 are read too is a point of its own proposal.

**S3.3** and **S3.4** are outlined only. S3.3 reads where S3.2 found candidates and the rest
of their columns. S3.4's breadth — more sites, a column, the other flip-flop primitives — is
decided after S3.3, as S2.5's was after S2.3.

## 6. The probe design `s3a`

Our own, in `pl/s3a/`, built as `s2a` and `s2b` were (Vivado 2025.2; the build's record; the
bitstream an opaque file known by its hash).

- **Eight flip-flops in one slice**, `FDRE`, placed by the constraints on the slice's eight
  flip-flop positions (that a slice has eight is general knowledge; the build shows it: Vivado
  refuses a placement that cannot be). Their initial values fixed in the source by a rule, not
  all alike, so that S3.2's pass before any capture can show where the initial values lie, if
  it does (a half-open finding: it uses what our design put there). A register write loads all
  eight from the data; a register read gives them.
- **The site** by the rule S2 used: a column of sites numbered 10 or above, a row fixed by a
  rule and not by where I expect anything. Whether it should be a SLICEM site S2 measured, a
  SLICEM site it did not, or a SLICEL site, is point 7.
- **`CAPTUREE2`**, its clock FCLK0, `ONESHOT` `"FALSE"`, its `CAP` a pulse of one clock made by
  a register write. No other way to capture is in the design.
- **The counter stops** while a register bit says so, so that a capture finds it still.
- **The same eight register offsets as `s2a`**, the probes, the capture and the stop put on
  offsets the image already allows to be written, so that the image of S3.0 runs this design
  as the image of S2.3 ran `s2b`. The identification word is another.
- **Nothing else that is a changeable memory cell** but the flip-flops a register file needs:
  no LUT RAM, no shift register, no block RAM, no I/O pin. The build script fails unless the
  eight probes are on their positions, exactly one `CAPTUREE2` exists, and no RAM or
  shift-register primitive does; it writes the bitstream and a record of hashes, and no logic
  location file, no mask file, no report that anyone opens.
- **A bench** under iverilog, with a model of the AXI3 master as before. The capture itself
  is not simulated (the model of `CAPTUREE2` does nothing but check its timing); the bench
  shows that one register write makes one pulse on `CAP`.

## 7. The discipline in S3: what stays and what changes

**Stays.** The four fixed points of the proposal's section 6. Save first, judge afterwards;
the judge re-derives everything from the raw words; a stop is a stop. The prober sends nothing
to PCAP that writes configuration memory or any register but `CMD` (RCFG, DESYNC) and `FAR`;
**never GRESTORE**; `SEU_EN` never set. No board run without the owner's word for that step.
The host runs no mutants while the board is in use.

**Changes, each for the owner to accept:**

- *Capture* (section 3). With `CAPTUREE2`, it is a write to the design, at an offset the list
  allows; the prober's packets do not change. With GCAPTURE it is a new kind of packet, a
  `CMD` write the guard and the parser would have to accept (point 3).
- *One more register read* (COR0) and so a new image, if S3.0 is done.
- *Restless bits* in the judge (section 4, point 5): a bit that differs between two captures
  of the same state is not a candidate; it is listed, and the count of them is part of the
  result.
- *Closed-book, as a fact* (`docs/s2_plan.md`, section 58): in the grading of S2 the
  database's lines for the flip-flops of the sites of this kind were shown along with the LUT
  lines; the numbers in them were not written down and are not looked at again. Section 57
  said then that anything measured afterwards is no longer closed-book for its author and
  would have to say so: the descriptions of S3 will. What keeps S3 honest is what kept S2: the
  search over the whole of block type 0, what is said and committed beforehand, a run of its
  own for every finding, and the tests that keep the database's name and the part's numbers
  out of the programs (`tests/test_s2_numbers.py` is extended to the programs of S3).
- *Grading* once, at the end of S3, on the owner's word, as S2 (point 9).

## 8. What S3 will not show

- IOB flip-flops, block RAM outputs (UG470 names both as captured), latches, the flip-flops of
  other kinds of tile.
- Which flip-flop of a slice a probe is, beyond the build's record of where it was placed; the
  clock enable, set and reset of a flip-flop and where their configuration lies.
- That writing a located cell sets a flip-flop's initial state: that would be a write, S4's
  kind.
- Another die. One board, as in S1 and S2.

## 9. What it costs

- **Host:** the prober's COR0 read (if S3.0) with its twin, judge, set and tests; the design
  `s3a`, its bench and build; the twin's model of capture (a switch for each outcome of
  S3.1 the prober can meet); the judges and chains of S3.1 and S3.2, the restless bits among
  them; tests and mutants; a review before each board step.
- **Board:** S3.0 two short runs; S3.1 one; S3.2 of the order of an hour; S3.3 less than an
  hour, as S2.3. Then S3.4.
- **Mutants:** by `docs/s2_plan.md` sections 35 and 55: the mutants of what changed after each
  change; the never-judged before S3 is graded; the complete set before S4.

## 10. What is carried in from S2

- The prober, the run script, the chains, the twin, the census; the image `8bf3799c…2a8b`, to
  be replaced if S3.0 is done.
- Where every LUT RAM bit of a SLICEM site lies. S3 does not use it to choose where it
  reads; it may use it afterwards to say whether a candidate of S3.2 falls on a LUT RAM bit
  (it must not: the design has none).
- Bit 5, recorded after every read and cleared alone. S3 reads frames whose cells a capture
  changed; where bit 5 shows is recorded as before and nothing rests on it.

## 11. For the owner

1. **The cut into steps** (section 5): S3.0 the COR0 read, S3.1 the design and the first
   capture, S3.2 the search, S3.3 the table, S3.4 wider — each of the last three with a
   proposal of its own.
2. **What kind of step a capture is** (section 3). I recommend: its own class — allowed
   under S3 on the owner's word for each step, never with GRESTORE, the design reloaded before
   every run (as now); a dated note in the proposal's sections 6 and 7; S3 kept among the
   stages that only read for the mutant rule. The other way is to treat it as S4's class and
   hold S3 until the go-ahead the proposal reserves for the first write.
3. **How a capture is made.** I recommend `CAPTUREE2` in the design, triggered by a register
   write: the prober's packets stay as they are (`CMD` with RCFG and DESYNC only), the clock of
   the capture is the design's own, and the capture is an access on the list like any other.
   The other way is GCAPTURE through PCAP, as the proposal's table names it: a new kind of
   `CMD` write for the guard and the parser, with a pulse whose length depends on a start-up
   clock not known here. The proposal's row of S3 gets a dated note either way.
4. **S3.0, the COR0 read** — a new image for one word. I recommend doing it: it says
   beforehand whether captures repeat, and the cost is a step of the size of S2.0. Without it,
   S3.2 would find out after a chain.
5. **RCAP.** Not proposed. If COR0 has `SINGLE` set under `s3a`, RCAP becomes a proposal of
   its own (a `CMD` write that, by UG470, resets the capture signal and writes no cell).
6. **The design `s3a`** as in section 6: eight `FDRE` in one slice, initial values by a rule,
   `CAPTUREE2` with `ONESHOT` `"FALSE"`, a counter that can be stopped, the offsets of `s2a`.
7. **Where the slice is.** I recommend a SLICEM site in a column S2 measured, at a row S2 did
   not probe, chosen by a rule: the flip-flops of the same kind of site as S2's LUTs, and
   nothing of S2's result used to choose it. Other ways: a SLICEL site (a site S2 says nothing
   of), or both at once.
8. **Restless bits** as in section 4, point 5: two captures of every state; a bit that differs
   between them listed and kept out; a restless bit among the probes' candidates a stop.
9. **Grading once, at the end of S3**, on the owner's word, as S2 — and only after its
   results are stored and committed.
10. **Documents**: UG470 and UG585 as before, and the simulation models Vivado ships for
    `CAPTUREE2` and `FDRE`. No other document.

If this is agreed, the next thing built is the host side of S3.0 (if point 4 is agreed):
the COR0 read in the generator, the guard, the parser, the twin, a judge and a set; then its
"as built" section here and the owner's review, and only then, on the owner's word, the board.

## 12. Decisions (owner, 2026-11-26)

The owner: all ten points of section 11 as recommended, and begin.

1. **The steps** as in section 5: S3.0, S3.1, S3.2, S3.3, S3.4; the last three each with a
   proposal of its own.
2. **A capture is a class of its own**: allowed under S3, on the owner's word for each step,
   never with GRESTORE, the design reloaded before every run. The proposal says so in a dated
   note (sections 6 and 7). For the mutant rule S3 stays among the stages that only read
   (`docs/s2_plan.md`, section 35, point 2); the complete set before S4 stands.
3. **Capture by `CAPTUREE2` in the design**, triggered by a register write. GCAPTURE is not
   added to what the prober may send; its packets stay `CMD` with RCFG and DESYNC, and `FAR`.
4. **S3.0, the COR0 read, is done**: a new image.
5. **RCAP is not proposed**; it becomes a proposal of its own only if COR0 has `SINGLE` set
   under `s3a`.
6. **The design `s3a`** as in section 6.
7. **Its slice**: a SLICEM site in a column S2 measured, at a row S2 did not probe, chosen by
   a rule.
8. **Restless bits** as in section 4, point 5.
9. **Grading once, at the end of S3**, on the owner's word.
10. **Documents**: UG470, UG585, and Vivado's simulation models of `CAPTUREE2` and `FDRE`.

The host side of S3.0 is built next. Its account follows here as a section "as built" before
anything is put to the owner for review.

## 13. S3.0 as built (2026-11-26; host side, nothing on a board yet)

What section 5 and point 4 of section 12 asked for: one word of COR0 read through PCAP, beside IDCODE, CTL0 and
STAT, under the carrier and under `s2a`. Nothing else in the prober changed.

### What was built

- **The prober** (`prober/sm.h`, `prober/sm_core.c`): the read header `W_RD_COR0_1` = `28012001` (UG470 table 6-1
  with COR0's address `01001` of table 5-23, one word); `REG_COR0` as the fifth choice an operation may make, so that
  `N_REGS` is 5; the generator sends that header for it; the guard accepts that header as the fifth of its list of
  one-word register reads and nothing more. It still sends nothing that writes but `CMD` (RCFG, DESYNC) and `FAR`.
- **A new image**: 19,260 bytes, sha256 `18cd254d4915518a369bccf4ed80cecb677b4c67bfc02abff2a224c8eccf5557`, crc32
  `ec805203` (section 32's of S2 was 19,244 bytes, `8bf3799c…2a8b`). One literal more in it, the header; the test of
  the image's literals accounts for it (`CONSTANTS_S3_0`).
- **The reader** (`host/packets.py`): COR0 is the fifth register a read-only stage may read one word of. MASK and
  COR1 stay among those that are not.
- **The twin** (`prober/twin_hal.c`): answers a one-word read of COR0; what it holds is `SM_CREG=…,cor0:V`. Its default
  is made up — the word UG470's sample bitstream writes for another part, `02003FE5`.
- **The judge** (`host/s2_judge.py`, the judge of stages 6 and 7): COR0 is a register of its table, its read held to
  the pinned stream with its header; like CTL0 and STAT it has no known answer and must read the same every time. Its
  value is reported with every field of UG470's table 5-31 by name, the bits no field names, SINGLE (bit 23) said in
  words, and the start-up clock (`SSCLKSRC`, bits 16:15) by its name.
- **Two sets** (`host/s1a_run.py`; written with the others by `tests/test_prober_image.py`): `s3_0` is the set of S2.0
  with a fifth operation, COR0 — the carrier loaded, five operations three times, 17 records; `s3_0b` the set of
  S2.1 with a fourth — `s2a` loaded, the gates and the design's sequence of S2.1, four operations three times, 14
  records. Their judges are S2.0's and S2.1's. Nothing else in either set differs from the set it is made from
  (the tests say which words).

### What the first run of the whole suite showed, and what was changed for it

The suite with the new image failed six tests, all for one reason, and ran 30 minutes instead of about 11. S2.5's
part 2 takes the stored runs of part 1 again before it builds on them (`s2_5_chain.taken_again`, sections 48 and 49
of `docs/s2_plan.md`), and held them to the set as the build writes it now — which since this image names another
image than the one kept with part 1's runs. So the stored part 1 "did not stand": the stored chain of part 2 could
not be assessed again (`tests/test_board_evidence.py`), nor the stored runs of part 2 audited
(`tests/test_evidence_audit.py`, five tests sharing one preparation).

That is the check doing what it was made for, in a case it was not made for: a stage closed on one image, read again
under another. **Changed** (`host/s2_5_chain.py`): part 1's runs are held to the set kept with them — copied beside
the runs before the first run, as every chain's procedure has it — and that copy must be the build's set in every
word but the three that say which image it is (`IMAGE_WORDS`); where no set is kept, the build's is taken, as
before. A kept set that cannot be read, or that differs in anything else, is a reason part 1 does not stand. Two
tests (`tests/test_s2_5_part2.py`): with the build's own set kept, part 1 stands; with a kept set that names another
image, the kept image is held to it and fails; with a kept set differing in a parameter, in the design or in a word
added, or not readable, part 1 does not stand and says why; and the part 1 the board made stands under the image of
S3.0.

Why the failing suite took 30 minutes: not the image, and not the long comparison I first took it for (a run with
unittest's comparison output cut short took as long). Two training jobs of another project had been running on this
machine since about 12:35 UTC, about sixteen of its twenty processors between them; the two slowest test modules,
run on a copy of the tree as it was before S3.0 (`9c0255a`), took as long as on this one (457 and 533 seconds). They
were not stopped: they are not this project's.

### Tests

1,264 (13 new: 11 in `tests/test_prober_s3_0.py`, 2 in `tests/test_s2_5_part2.py`). The whole suite, with
`SELFMAP_NO_BOARD=1`: in this tree, 1,264 OK (2 skipped); in a copy made as the mutants tool makes its own (no
`build/`, `XGCC` named, a `TMPDIR` of its own), 1,264 OK (4 skipped) — each in about 38 minutes, for the reason above.

### Other tests changed by the new register

- Three tests used register 4 as "a register that is not on the list" (`tests/test_prober_s2.py`,
  `tests/test_s2_host.py`, `tests/test_prober_packets.py`); since COR0 is 4 they use 5.
- `tests/test_prober_packets.py`: the list of registers both the guard and the reader take is five; a write to COR0
  is among the writes both refuse.
- `tests/test_s2_host.py`: the judge's case of "a header that reads another register" uses COR1, and a COR0 header in
  CTL0's place is now on the list but still not the stream the plan has.
- `tests/test_s2_4_host.py`, `tests/test_s2_5_host.py`: they held the build's image to be section 32's ("no new
  one"). S2.4 and S2.5 ran on that image, and the stored runs say so (`tests/test_board_evidence.py` holds it); the
  build's image is S3.0's.
- New: `tests/test_prober_s3_0.py`, 11 tests — the stream, the guard and the reader, a register beyond COR0 refused
  as a parameter, the judge's report of COR0 (a word made up with SINGLE clear and the start-up clock CCLK; one with
  SINGLE set, another clock and a bit no field names), a COR0 that reads otherwise once, both sets word by word
  against the sets they are made from, and a twin run of each set's own parameter words judged PASS. The image is
  pinned there.

### Mutants

1,720 in the list, none stale by the tool's own rule. **23 are new** — 19 of S3.0 (the header, the generator, the
guard, the list of registers, the reader, the judge's report, the two sets) and 4 of the change to `taken_again` —
and the anchors of six older ones were on lines that changed: their anchors follow the lines, and two of them, which
asked whether COR0 is refused, now ask it of COR1 under new names. **The tool has run none of them**: the owner
(2026-11-26) — not now. By section 55 of `docs/s2_plan.md` every mutant the tool has never judged is run before the
stage is graded; these are among them.

### For the board, when the owner says

The card holds `carrier.bit` and `s2a.bit` already; the image goes by YMODEM, as it does in every run. A precheck as
before every step. Then one run of `s3_0` (the carrier), its result stored and committed as it stands and reported;
then, on the owner's word of its own as in S2.0 and S2.1, one run of `s3_0b` (`s2a`). What is said beforehand is
section 6 of `docs/s2_plan.md` for S2.0 and section 7 for S2.1, with one thing more for each: COR0 reads the same
three times, and what its bit 23 says is the finding — section 5 above says what follows from either answer.

## 14. The external review of S3.0, and what was changed for it (2026-11-27; host side, nothing on a board yet)

The owner brought an external review of `73089a0`. It names nothing that stands in the way of a board run — the header,
the guard as compiled, the fields of table 5-31, the two sets and the dry runs are as section 13 says — and five things
wanting (F1 to F5 below). Each was reproduced against the source before it was taken; all five stand, two of them with
a correction of degree. A sixth (F6) was found while the others were mended. What the review says it verified was
not verified a second time here.

### F1 — a kept set that is no record, or that the system will not give, was an exception of the program

`s2_5_chain.taken_again` (section 13) caught `ValueError` alone when it read the set kept with part 1's runs, and then
asked what it had read for its words. Reproduced: with `expected_s2_5f.json` holding `[]`, `null` or `123` it raised
`AttributeError`; with a file the system refuses to give, `PermissionError`. Neither let anything through — the run
script stops on either — but a reason was owed, as the same file gives one a few lines above and below
(`(OSError, ValueError)`, then "is not a record"). **Changed**: `OSError` is caught with `ValueError` ("is not a file
that can be read"), and what was read must be a record ("is not a set"). One test
(`tests/test_s2_5_part2.py`): the four that are no record, through `taken_again` and through the run script's
`known_for`; and a kept set that reads until the system refuses it.

### F2 — the run script's entry for `s3_0b` was held by no test

The test of the twin run named its own judge and its own file, and only `s3_0`'s entry was held to S2.0's judge.
Reproduced: with `"s3_0b": {"judge": s2_0_judge, …` the whole suite passed — 1,264 OK (4 skipped) in a scratch copy,
a look of mine and not the tool's verdict. Of degree: on the board that entry would not have passed unseen — a run of
`s3_0b`'s set given to S2.0's judge is INVALID ("sizes do not add up for a stage-6 result"). **Changed**
(`tests/test_prober_s3_0.py`): `s3_0b`'s judge is held to S2.1's; the twin run of each set is judged by the judge and
read from the file the run script's entry names, and its record count is held (17, 14); and a new test runs the dry run
of each stage and holds what it would send — the image of S3.0, the one design of the stage (`carrier.bit`,
`s2a.bit`), the stage's number, the number of operations, three passes, the prober's size, the layout's header (64,
2640), and that the design's identification register is read at the prompt for `s2a` alone.

### F3 — fields of COR0 no test had set

No word of the tests had PWRDWN_STAT, DRIVE_DONE, OSCFSEL or bit 26 set, nor SSCLKSRC `11`; SINGLE was held as a word
said of it and not as the field. Reproduced, as a look of mine: PWRDWN_STAT read from bit 26, DRIVE_DONE from bit 26,
OSCFSEL five bits wide, and SSCLKSRC `11` called CCLK each passed `tests/test_prober_s3_0.py`. The fields are a report
and decide nothing; they are stored with the result, and a field read and not held is not checked. **Changed**: a
word with every one of them set (`0DD5D58B`: bits 27, 26, 24, 23; OSCFSEL `101010`; SSCLKSRC `11`; the cycles 5, 2,
6, 1, 3) is held field by field, with all ones and all zeroes; SINGLE is held as the field too. And one thing the
reproduction showed besides: the bits the table names are added up, which is their union only while no two fields
share a bit (a mutant that set two fields on one bit carried into a third). The table is right; a test now holds
that its fields lie apart and leave exactly 26 and 28 to 31 unnamed, as UG470's table 5-31 has them reserved.

### F4 — the mutants of S3.0, and the rehearsal

The review is right that the rule asks for them before the board: point 1 of section 35 of `docs/s2_plan.md` is "after
every change the mutants of what changed", and point 2 lets an image on the board with that. Section 13 named only
section 55 (before grading). Of degree: they are not quick — the tool runs the whole suite for each, about 25 an hour
at eight at a time. **The owner (2026-11-27): the increment only.** That is the 23 of section 13, the 6 older ones
whose anchors moved with S3.0, and the 15 of this section — 44; their run and its record follow this section's commit
and are reported under "Mutants" below. The 1,326 the tool has killed before stay where section 55 puts them: before
S4.

The rehearsal (`docs/s2_review.md`, section 7: a twin run stored under `evidence/` in a scratch copy and the whole
suite run there, before every board step since S2.4) was not named in section 13. It belongs to the board step and is
done when the owner has given the word for it, before the precheck; a run stored is one more in the count
`tests/test_evidence_audit.py` holds (238 now), in the commit that stores it.

### F5 — what is said beforehand, two documents behind, and the old chains' own commands

**What is said beforehand of the two runs.** Section 13 pointed to sections 6 and 7 of `docs/s2_plan.md` and added one
line. Said in full, before either run:

- *Both runs.* The outcomes of section 6 (for `s3_0`) and of section 7 (for `s3_0b`) of `docs/s2_plan.md` hold as
  written. IDCODE, CTL0 and STAT are expected as S2.0 and S2.1 read them on 2026-11-20 — `13722093`, `00000501`,
  `46107ffc`, the same under both designs. The judge holds IDCODE to the known word; a CTL0 or a STAT that reads
  otherwise than then, the same three times, is a finding and not a failure, and nothing is concluded from it without
  the owner.
- *COR0 reads the same three times.* If not, the run fails (the judge: it does not read the same every time), and
  what it read each time is in the result.
- *COR0 has bits set that table 5-31 does not name* (26, 28 to 31), or a field holds something the table has no word
  for: recorded as read, as outcome 7 of S2.0 was for CTL0; nothing is concluded from it.
- *Bit 23 (SINGLE).* Either value is the finding. Clear: captures repeat, as the design `s3a` will ask. Set: RCAP
  may become a proposal of its own — decided by what COR0 reads under `s3a` in S3.1 (section 5), not here.
- *COR0 under `s2a` is not what it was under the carrier* — in bit 23 or anywhere else. A finding, not a failure, as
  outcome 7 of S2.1 was for CTL0: COR0 is a register the bitstream writes (UG470's sample bitstream does, table
  5-19), the carrier was built in another project and `s2a` here. It would say that S3.0 cannot answer for `s3a`,
  which S3.1 reads for itself in any case.

**Two documents were behind.** `README.md` said S3 was not started and counted 1,244 tests; `proposal.md` said S3 to
S6 had not been begun. Both now say what is so: S3 planned and agreed, S3.0 built and reviewed on the host and not
on a board.

**The old chains' own commands.** `host/s2_5_chain.py --dir evidence/s2_5_17A6` without `--go` — a look at a stored
chain, which sends nothing — says "halted" and "it does not stand" since the image changed: it holds the stored runs
to the set of the build. Reproduced; `host/s2_4_chain.py` on its stored chain says the same, and so will every chain
that is given the build's set. **Not changed**: these are the commands that made the chains, the stages are closed, and
nothing reads what they print; what takes a stored chain again for use is `taken_again` and the tests of the stored
evidence, which hold the runs to the set kept with them. Whoever looks at a closed chain with its own command under a
later image is told here what the answer means.

### F6 — the tests of the sets were made ready once for their class (found here, not by the review)

`TheSetsAndTheImage` in `tests/test_prober_s3_0.py` made the image and the sets ready in `setUpClass`, by
`test_s1b2.the_set()`, which runs the image's own tests. Where one of those fails — as it does for a mutant of the
prober — the class's tests did not run at all, the suite counted fewer tests, and the mutant tool calls that a mutant
that did not build. It is the fault of section 25 of `docs/s2_plan.md`, which a test holds every test file to; that
test looked for the image's tests by name and did not see them called through `the_set()`. Reproduced on `73089a0`
in a scratch copy: with `W_RD_COR0_1` naming COR1 the file ran 7 tests of 11. **Changed**: the class makes ready
before every test (`setUp`; the work is done once, `the_set()` keeps what it made or its error), and stages the
designs there too, for a tree that has none staged; the rule's test (`tests/test_stage_designs.py`) now refuses
`the_set(` in a class's or a module's preparation as well. No other class had it.

### Tests

1,268 (4 new: three in `tests/test_prober_s3_0.py` — every field from its own bits, the fields apart, the dry run of each
stage — and one in `tests/test_s2_5_part2.py`). The whole suite, with `SELFMAP_NO_BOARD=1`, in this tree: 1,268 OK (2
skipped), in about 13.5 minutes. In a copy made as the mutants tool makes its own it is the tool's first step, with
the run below.

### Mutants

1,735 in the list, none stale by the tool's own rule. **15 are new**: three of F1 (the system's refusal not caught;
a kept set that is no record asked for its words; such a set taken for the build's), three of F2 (`s3_0b` judged as
stage 6; either stage running the set it is made from) and nine of F3 (PWRDWN_STAT, DRIVE_DONE and DONE_PIPE read
from bit 26; OSCFSEL narrower, and a bit higher; SSCLKSRC one bit wide, `11` called CCLK, `10` called UserClk;
GWE_CYCLE two bits wide).

**The tool's run of the 44 of the increment** (added 2026-11-27, after this section's commit `2068eb6`, on which it
ran): the unmutated tree in the tool's own copy 1,268 OK (4 skipped); **44 judged, 44 killed, none survived**, every
one with all 1,268 tests run — among them the mutants of the prober that F6 would have left with fewer; the eight
copies restored and passing. `evidence/host_checks/mutants_2026-11-27_s3_0_increment.txt`. The tool takes one
substring of a name, and no substring gives these 44: the tool was loaded, its `taken` replaced by one that gives the
44 by name, and its `main` run — everything else the tool's own; the record's first line names them. It took 4 hours
39 minutes, not the two I had said: three jobs of another project ran on this machine for about three hours of it.
Before the run, as a look of mine and not the tool's verdict, each of the 44 had failed the test files of its own
part in a scratch copy.

**Not run**: the other 1,691 of the list. The tool has judged every one of them before, as they stand, on an earlier
tree (the records in `evidence/host_checks/`); of what they mutate, this section changed `host/s2_5_chain.py` and
`host/s2_judge.py` by a few lines each. They are run with the complete set before S4 (point 4 of section 35 of
`docs/s2_plan.md`).

### For the board, when the owner says

As section 13 has it, with what is said beforehand above and the rehearsal named under F4. Nothing in this section
changed the prober: the image is section 13's, 19,260 bytes, sha256 `18cd254d…5557`, crc32 `ec805203`.

## 15. S3.0 on the board, the run under the carrier (2026-11-29): PASS; COR0 is `0x02003fe5`, SINGLE clear

The owner released it on 2026-11-29. One run of the set `s3_0` on `17A6`, the carrier loaded, the image of section 13
for the first time on a board; the account is `evidence/s3_0_17A6_2026-11-29/RESULT.md`. The result was committed as
stored (`23b272b`) before it was read. The run under `s2a` (`s3_0b`) has not been made: it waits for the owner's word
of its own, as section 13 has it.

- **A one-word read of COR0 through PCAP works in the form section 5 gave** (`28012001`): `0x02003fe5`, the same
  three times, every read delivered.
- **Bit 23 (SINGLE) is clear under the carrier.** By the register's word each capture loads new values. No bit set
  that table 5-31 does not name; start-up clock CCLK; the fields are in the result note.
- **IDCODE, CTL0 and STAT are what S2.0 read**: `0x13722093`, `0x00000501`, `0x46107ffc`. The address register
  `0xb9b` after every read of the reference frame; the reference frame the known frame all five times; no error bit,
  no status bit that is not usual, bit 5 not seen.

**The value is the twin's default.** `02003FE5` was put into the twin as a made-up value — the word UG470's sample
bitstream writes for another part (section 13). The device, under the carrier, reads that very word. For COR0 a
result of the twin and a result of the board therefore do not differ in the value; that this result is the board's
rests on the console log, on STAT (`46107ffc` here, `401079fc` in the twin) and on the processor's words in the
header, as the result note says. No program rests on the two differing. **Not changed**: the twin's default. Whether
it should become a word no bitstream would write — so that a twin result can never again be taken for a board's by
its COR0 — is a small question for the owner; I would change it with the host side of S3.1, where the twin is
touched in any case, and not on its own.

**The rehearsal** (section 14, F4) was made before the precheck: a twin run of `s3_0` through the run script, stored
under `evidence/` in a scratch copy made as the mutants tool makes its own, and the whole suite there — 1,268 run,
three failures, all of them counts in `tests/test_evidence_audit.py`. Those counts were raised in the commit that
stored the run (239 runs, 233 with a result of their own, 193 PASS). My first try used the pretend board of
`tests/test_s1a_run.py`, whose address register follows another rule than the device's, and the judge failed it for
that; the pretend board of S2 (`tests/test_s2_host.py`, `run`) is the one that stands for this device.

**What it changes for the steps to come.** Nothing in the plan. `s3_0b` is as built. For S3.1: under the one design
read so far captures are not single-shot, which is what `s3a` will ask; what COR0 holds under `s3a` is read there.

## 16. S3.0 on the board, the run under `s2a` (2026-11-29): PASS; COR0 is the same word, `0x02003fe5`

The owner's word of its own came after section 15 was reported: `s3_0b` may run, and what is committed is pushed when
it is done. One run of the set `s3_0b` on `17A6`, `s2a` loaded from the card, the same image; the account is
`evidence/s3_0b_17A6_2026-11-29/RESULT.md`. The result was committed as stored (`38c7549`) before it was read. A
rehearsal of storing before the precheck, this time with the audit's counts raised in the scratch copy beforehand:
the whole suite there 1,268 OK.

- **COR0 under `s2a` is `0x02003fe5`, the same three times — the word read under the carrier.** SINGLE clear, no bit
  the table does not name. The outcome section 14 named as a finding, a COR0 that differs between the two designs,
  did not come about.
- **IDCODE, CTL0 and STAT are what S2.1 read**: `0x13722093`, `0x00000501`, `0x46107ffc`.
- **The design from its own side is what it was in S2.1**: the identification `53324131` at the prompt, the four
  SLCR words as wanted, 1,164 accesses with nothing wrong, the counter running, the RAM's four states read back, the
  shift registers holding the words they are loaded with, 256 writes and no shift counted.
- The reference frame the same first and last (the all-zero frame under this design, as in S2.1); no error bit, no
  status bit that is not usual, bit 5 not seen.

**S3.0 is done.** Both designs read so far — one built in another project, one built here with Vivado 2025.2 — leave
the same word in COR0, and by that word captures are not single-shot. What section 5 hung on S3.0 is answered for
these two: nothing here asks for RCAP. It is not answered for `s3a`, which is read in S3.1 (section 5; F5 of section
14), and RCAP stays what point 5 of section 12 made it: a proposal of its own only if COR0 has SINGLE set there.

**Open, for the owner** (from section 15, unchanged): whether the twin's default for COR0 should become a word no
bitstream would write, now that the device has read the twin's made-up word under two designs. My recommendation
stands: with the host side of S3.1, not on its own.

**Next**: S3.1 — the design `s3a`, the first capture, COR0 under it — begins with a proposal (point 1 of section 12).
Nothing of it is built.

## 17. S3.1 — the design `s3a`, and the first capture (proposal, 2026-11-29; not yet agreed)

The owner (2026-11-29): begin the proposal of S3.1, and change the twin's default for COR0 with it (the open point of
sections 15 and 16). This section is that proposal. Nothing of it is built. Every statement about the prober is
checked against the source at `60fc3f9` (`prober/sm_core.c`, `run_s9` and what it calls; `prober/sm.h`), every one
about the earlier designs against `pl/s2a/` and `pl/s2b/make_s2b.py`. The points for the owner are at the end.

### What S3.1 asks, and what it cannot

Section 5: does a capture happen, from the design's side, and is the design undisturbed by it? Three things in that:

1. Does our third design answer, and is it, from its own side, what it was built to be — eight flip-flops that hold
   what is written, and hold after configuration the initial values the source gave them?
2. Does the write that asks for a capture return, and after it: do the eight read as before, does a stopped counter
   stand where it stood, does CTL0 read as before, does a frame still read?
3. What do COR0, CTL0 and STAT hold under `s3a`?

**What it cannot show: that anything was captured.** `CAPTUREE2` has no output (section 2: two inputs and one
attribute). From the design's side there is the pulse — the design counts the pulses it made on `CAP` — and nothing
of what the device did with it. Whether a capture stored anything is seen in configuration memory alone, and
looking there is S3.2. S3.1 reads one frame, the reference frame; if that frame changes after a capture it is a
finding by chance and is recorded, not concluded from (outcome 8).

### No new image

The image of S3.0 (19,260 bytes, `18cd254d…5557`) runs both runs of S3.1 as it stands:

- **Stage 9** (S2.3's: the host's list of accesses to the design, and the host's list of reads) knows nothing of
  what the design behind the eight offsets is. It holds the identification register to the word the set names, an
  offset to the eight registers and the envelope, and a write to the registers the set allows inside the image's own
  bound `PL_WRITABLE9` — offsets `04`, `0c`, `10`, `14`, `18`. It is how the image of S2.3 ran `s2b`.
- **Stage 6** (S2.0's, with COR0 since S3.0) reads the four registers and touches nothing of the PL.

What stage 9 does not do: it reads CTL0 before the first state and after the last, and no other configuration
register. So COR0 and STAT under `s3a` are read by a run of stage 6 — with the design loaded and before any capture —
and never after a capture. I take that as enough: COR0 is a word the bitstream writes; what S3.1 wants of it is
whether `SINGLE` is set under this design. A read of COR0 after a capture would need a new stage, a new image and
the mutants of it, for a word nothing here expects to move (point 2).

### The design `s3a` (section 6, made definite)

- **The registers**, on `s2a`'s eight offsets, each thing the prober writes on an offset the image lets a run write:

  | offset | name | read | write |
  |---|---|---|---|
  | `00` | ID | `53334131` ("S3A1") | ignored |
  | `04` | SCRATCH | what was last written | stored |
  | `08` | COUNT | a counter of FCLK0; stands while STOP is set | ignored |
  | `0c` | STOP | bit 0 | bit 0: the counter stands |
  | `10` | PROBES | the eight flip-flops, bit k from probe k | all eight loaded from bits 7..0 |
  | `14` | — | zero | ignored |
  | `18` | CAPTURE | zero | one pulse on `CAP`, whatever is written |
  | `1c` | COUNTS | loads of the probes (bits 15..0) and pulses on `CAP` (bits 31..16) since the design was loaded | ignored |

  A run of S3.1 is allowed the writes of `0c`, `10` and `18` (`P_PL_WRITE` = `01011000`) and no other. As in `s2a`
  every transfer is answered: no address and no value leaves a channel waiting.
- **The probes**: eight `FDRE`, each instantiated by name, `R` tied low, one clock enable for all eight (the load),
  `D` of probe k the bit k written. Nothing but a write of PROBES changes them, and no reset reaches them: what they
  hold after configuration is their `INIT`. **The initial values: `69` hex** — bit k of it for probe k (1, 0, 0, 1, 0,
  1, 1, 0 from probe 0 up): four ones, four zeroes, the low byte of the first word `s2a` loads a shift register with,
  so a number already in this project and not one chosen for where anything may lie. That the eight read `69` before
  anything is written is the first known answer of S3.1.
- **The site: `SLICE_X10Y77`**, by continuing the rule that chose `s2b`'s ten single sites (`pl/s2b/make_s2b.py`: the
  i-th of the columns 10, 12, 20, 24, 28, 30, 32, 34, 38, 42 at row (7 + 37 i) mod 100, i from 0 to 9): the next
  term, i = 10, takes the first column again and row 77. It is a SLICEM site of Vivado's list
  (`pl/s2a/slicem_sites.txt`), in a column S2 measured (at row 7 only), at a row S2 did not probe — point 7 of
  section 12 — and nothing S2 found is used to choose it. Any other site under the rule of section 6 would do as
  well; the rule is there so that the choice is not mine (point 3).
- **Their positions.** The eight are constrained to the site, and each to a flip-flop position of its own, the
  position before the site as `s2a.xdc` found it must be. The names of the positions are Vivado's; the build script
  asks Vivado for the flip-flop positions of that one site and fails unless there are eight and each probe is on the
  one the constraints name. That is a second thing asked of Vivado's model of the part, beside the names of the
  SLICEM sites (`pl/s2a/list_sites.tcl`): the names of the positions of one site, and nothing of where they lie
  (point 4). **If Vivado refuses eight in one slice** — I do not know that it will take two flip-flops beside each
  LUT position with eight separate data inputs; that a slice has eight is general knowledge (section 6) — the build
  stops, nothing is run, and I come back with what it said and what is possible (four, or two sites).
- **`CAPTUREE2`**: one, clocked by FCLK0, `ONESHOT` `"FALSE"`. `CAP` is high for one clock, the clock after the one
  that took the write of CAPTURE — the same clock in which the write is answered. So at every capture the design's
  other flip-flops are at the same point of the same transfer; what of them differs from one capture to the next is
  what the lists of S3.2 will have to keep alike, and its restless bits will show (section 4, point 5).
- **The counter** as in `s2a`, with the stop. **No RAM, no shift register, no block RAM, no pin**; every register
  kept from becoming a shift register, as in `s2a`.
- **The build script** fails unless: exactly eight `FDRE` carry the probes' names and are on the site, each on its
  position; exactly one `CAPTUREE2` exists; no primitive whose name begins `RAM`, `SRL`, `FIFO` or `ROM` exists
  (`s2a`'s check, turned round); everything is routed and in time. It writes the bitstream and the record
  (`build.json`: the probes' positions, the hashes) and nothing else that describes the design.
- **A bench** under iverilog with the AXI3 master of `s2a`'s: every register; a load; the stop; one write of CAPTURE
  makes one pulse of one clock, counted; an access to anything else makes none. The capture itself is not simulated.

### The two runs

**Before either: the design to the card** — `s3a.bit` by YMODEM into RAM, its crc32, `fatwrite`, read back; the two
designs already there read back as they were. As `evidence/card_2026-11-20/`.

**Run 1, the set `s3_1r`: the design answers, and the configuration registers under it.** Stage 6, `s3_0`'s
operations (the address register after the reference frame, IDCODE, CTL0, STAT, COR0, three times; the reference
frame first and last), with `s3a` loaded. Before `go` the run script reads the four SLCR words and then the
identification register at the prompt (`md.l 40000000 1`), as it does for every set of `s2a`: the first access to
this design is made where a failure costs least. The prober touches nothing of the PL. No capture, no write to the
design.

One thing the judge needs for it: stage 6 has so far run under the carrier, and its judge holds every frame to the
carrier's known content. Under `s3a` the reference frame has no known content; it is held to its own first reading,
as stage 7's is under `s2a`. That is a case the judge is given by the set — `s3_1r` names `pl/s3a/design.json`,
which has no known frames — and a set of the carrier cannot fall into it (a test, and mutants of it).

**Run 2, the set `s3_1c`: the first capture.** Stage 9. The list of reads is one read: the reference frame. The
list of accesses is five states, written out in the set at build time (no plan made at run time):

- **State 0, as loaded, no capture.** PROBES must read `69`. COUNTS must read zero. COUNT is read twice (the judge:
  it runs). STOP is written 1 and must read 1. COUNT is read twice (the judge: it stands). *The frame is read.*
  COUNT is read (it stands); PROBES must read `69`.
- **States 1 to 4, a capture each**, the probes at `00`, `ff`, `a5`, `5a`. PROBES is written and must read what was
  written. COUNT is read. **CAPTURE is written.** PROBES must read the same. COUNT is read (the judge: where it
  stood). COUNTS must read s loads and s pulses in state s. *The frame is read.* PROBES must read the same; COUNT
  is read (where it stood).
- **At the end of state 4**: STOP is written 0; COUNT is read twice (it runs again).

"Must read" is the prober's own check (`A_EXPECT`): the first reading that is not so ends the run there, and nothing
more is accessed — in particular **no capture is asked for unless everything before it read as it must**. What the
counter read is recorded and compared by the judge. The prober reads CTL0 before state 0 and after state 4, and the
reference frame at the very start and the very end; it holds the last reference read to the first (the image's
health check). Nine records, fifty accesses to the design (the prober's own read of the identification among them),
four captures.

The judge of run 2 is new (`s3_1c_judge`): the log is the list, access for access, in order; every value read is
worked out again from the list and the design's facts (`pl/s3a/design.json`) — the probes, the counts; the
counter's relations (runs, stands, stands across each capture and each frame read, runs again); CTL0 the same twice,
and what it was in run 1; the seven readings of the reference frame, compared with each other, and where they differ
the bits listed against the state they follow.

### What may come out, said beforehand

1. **Pass, both runs.** The design answers; the probes hold `69` as loaded and what is written; a write of CAPTURE
   returns and disturbs nothing S3.1 looks at; COR0 under `s3a` has `SINGLE` clear. S3.2 is proposed.
2. **The access at the prompt does not return**, or raises an abort (run 1). As outcomes 2 and 3 of S2.1: the board
   is switched off and on by the owner; nothing is damaged; the design goes back to the bench.
3. **COR0 under `s3a` has bit 23 set**, though the design asks for repeated captures. Run 1 passes — the judge has no
   known answer for COR0 — and this is its finding. By point 5 of section 12 RCAP becomes a proposal of its own. Run 2
   is not made before the owner has said so: as it stands it would capture once and ask three times more for nothing,
   which from the design's side looks the same (point 6).
4. **COR0 under `s3a` differs from `02003fe5` elsewhere**, or CTL0 or STAT from what the other designs read: a
   finding, recorded; nothing is concluded from a single bit without the owner.
5. **The probes do not read `69` as loaded** (run 2 stops in state 0, before any capture). Either the initial value
   of a flip-flop is not what the source says, or a probe is not connected as meant: the design goes back to the
   bench and the build. Nothing was captured.
6. **The write of CAPTURE does not return.** The prober says `SM9 start` and nothing more. The board is switched off
   and on by the owner. The log is lost with it (it is in memory), so nothing says at which capture; the console log
   and the fact are stored. A finding of weight: S3 as planned stops, and what next is the owner's.
7. **After a capture the probes read otherwise, or the stopped counter moved, or COUNTS is not what was done.** The
   prober stops at that reading (for the counter: the judge fails the run). A capture disturbs the design, or the
   design is wrong; told apart by whether it is the same at every capture and by the bench. If it is the device:
   the stop of S3 as planned (section 5).
8. **The reference frame reads otherwise after a capture.** The run ends as a health stop — the image holds the last
   reference read to the first — with every record taken; the judge fails it and lists which bits differ and after
   which state. That would be captured state seen by chance, in the one frame read: recorded, and S3.2 — which looks
   for exactly this, everywhere — would have to name another reference frame in its proposal. Not a fault of the
   device.
9. **Bit 5 of `INT_STS` after a read of the frame that follows a capture.** Recorded and cleared, alone, as since
   S2.2; it would fit what S2 saw of it (a frame read whose content is not what was loaded) and nothing rests on it.
10. **An error bit of `INT_STS`, or PCFG_DONE gone, after a capture.** The next read meets it and the run ends there
    (`C_LATE`, `C_DEVERR`, `C_DONE_DROPPED`). A finding of weight, as outcome 6.
11. **CTL0 after the captures is not CTL0 before them.** The judge fails the run; a finding.
12. **The counter does not stand when stopped, or does not run again** — with no capture involved (state 0, the end
    of state 4): the design is wrong; back to the bench.

### The twin, and its COR0

- **A model of `s3a`** behind the eight offsets (`SM_DESIGN=s3a`): the registers above; the probes at `69` when the
  run begins; a capture as a counted pulse. A switch for each outcome the prober or the judge can meet: the probes
  loaded otherwise (5); a capture that changes a probe, moves the counter, or is not counted (7); a cell of a probe
  put into the reference frame, so that a capture changes it (8); bit 5 after such a read (9); an error bit after a
  capture (10); another CTL0 afterwards (11); a counter that does not stop (12). A write that never returns (6) and
  an access that hangs (2) cannot be met by a twin; the pretend board of the run script's tests has them.
- **Where captured state shows in the twin's frames** is made up, as the places of the RAM were in S2.2's twin, and
  only as far as outcome 8 needs it. The model of capture into configuration memory proper — every flip-flop, a
  single-shot device — is S3.2's.
- **The default of COR0 becomes `F2003FE5`**: the word the device read, with bits 28 to 31 set — bits UG470's table
  5-31 has reserved and both designs read as zero. A result of the twin then says in its own verdict that bits are
  set which the table does not name, and cannot be taken for a board's by its COR0; the fields that mean something
  (`SINGLE` clear, the start-up clock) stay what the device has, so that the twin's default is still a device whose
  captures repeat. Tests that want a particular word name it, as they do now. The image does not change by this
  (`prober/twin_hal.c` is no part of it; a test holds the hash). The twin's IDCODE and CTL0 stay the device's words —
  they are known answers — and its STAT already differs (point 7).

### What has to be built, and what it costs

The design, its bench, build script and record; a trial build first (about three minutes), because of the eight
positions. The twin's model. Two sets and their words; the judge's case for stage 6 under a design without known
frames; the judge of run 2; the run script's entries (the design, the identification, the SLCR words at the prompt
for `s3_1r` too). `tests/test_s2_numbers.py` extended to the programs of S3 (section 7). Tests; mutants of what is
new and of what changed — the prober's own are not among them, the image does not change; the owner's review; a
rehearsal of storing for each run, with the pretend board of S2. Then the board: the card, run 1, run 2 — a few
minutes of board time in all.

By point 2 of section 12 S3 stays among the stages that only read for the mutant rule: the suite, the mutants of the
increment, the review; the complete set before S4.

### What S3.1 will not show

- That a capture stored anything, or where. S3.2.
- That the design is undisturbed in what S3.1 does not look at: the registers of the AXI front, the scratch
  register. S3.2's captures of one state twice look at every flip-flop.
- That a capture with the counter running, or in the middle of another access, does no harm: every capture here is
  made at one point of one kind of transfer, with the counter stopped.
- COR0 or STAT after a capture.

### For the owner

1. **The cut**: two runs — `s3_1r` (the design answers at the prompt; IDCODE, CTL0, STAT, COR0 under it; stage 6; no
   capture) and `s3_1c` (the design from its own side and four captures; stage 9) — and the design to the card
   before them. I recommend it. The other way is one run: stage 9 alone, leaving COR0 under `s3a` unread; then
   `SINGLE` under this design would be found only by S3.2.
2. **No new image; COR0 and STAT are read before any capture and not after.** I recommend it. The other way is a new
   stage that reads them after a capture as well: a new image, its mutants, and a review of the prober, for words
   nothing expects to move.
3. **The site `SLICE_X10Y77`**, by the next term of `s2b`'s rule. I recommend it. Another rule would do; what should
   not be is a site chosen by looking at what S2 found.
4. **The eight probes each on a named flip-flop position**, the names asked of Vivado for that one site by the build
   script. I recommend it: the description of S3.3 can then say probe k is on position such-and-such from the
   constraints, checked by the build. The other way is `s2a`'s for its RAM: only the site constrained, and the
   positions taken from the build's record, which asks Vivado nothing new before the build.
5. **The initial values `69`**, and the four captured states `00`, `ff`, `a5`, `5a`. S3.1 does not look for
   content, so the states only have to differ from each other and from `69`.
6. **Two words, as in S3.0**: the card and run 1 on one; run 2, the first capture, on a word of its own after run 1
   is reported. And if run 1 finds `SINGLE` set (outcome 3), run 2 waits for the owner's decision. I recommend both.
7. **The twin's COR0 `F2003FE5`**, changed with this step's host side as the owner said. The other choice I see is a
   word that shares nothing with the device's (so that no field of a twin result is a device's either); I recommend
   `F2003FE5` because the twin then stays a model of a device whose captures repeat, which the tests of S3.2 will
   want as the default.
8. **The health check and outcome 8.** The image ends the run as a health stop if the reference frame changed. I
   recommend leaving that as it is and naming the outcome, as above: it costs nothing unless it happens, and if it
   happens the run is whole and says what changed.

If this is agreed, the next thing built is the design and its trial build — because point 4 can fail there — then
the rest of the host side, its "as built" section here, and the owner's review. The board on the owner's word.

## 18. Decisions on S3.1 (owner, 2026-11-29)

The owner: all eight points of section 17 as recommended, and begin the host side.

1. **Two runs**, `s3_1r` and `s3_1c`, the design to the card before them.
2. **No new image**; COR0 and STAT are read before any capture and not after.
3. **The site `SLICE_X10Y77`**, by the next term of `s2b`'s rule.
4. **Each probe on a named flip-flop position**, the names asked of Vivado for that one site by the build script.
5. **The initial values `69`**; the captured states `00`, `ff`, `a5`, `5a`.
6. **Two words**: the card and run 1 on one; run 2, the first capture, on a word of its own; and run 2 waits for the
   owner if run 1 finds `SINGLE` set.
7. **The twin's COR0 `F2003FE5`**.
8. **The health check stays**; outcome 8 is named.

## 19. S3.1 as built (2026-11-29; host side, nothing on a board yet)

What section 17 asked for, with the image untouched: 19,260 bytes, sha256 `18cd254d…5557`, held by a test of this
step as by S3.0's.

### What was built

- **The design** (`pl/s3a/`): `s3a_regs.v`, `s3a_top.v` (`s2a`'s top level with the two names changed — a test holds
  that), `s3a.xdc`, `build_s3a.tcl`, `tb_s3a.v`, `design.json`. **The first build was the build**: Vivado took eight
  `FDRE` on the eight flip-flop positions of `SLICE_X10Y77`, each where the constraints name it (`AFF`, `BFF`, `CFF`,
  `DFF`, `A5FF`, `B5FF`, `C5FF`, `D5FF` for probe 0 to 7), with the initial values of the source and one `CAPTUREE2`,
  `ONESHOT` `"FALSE"`; setup slack 2.5 ns against the 10 ns the design is held to. Nothing was changed in the sources
  afterwards, so its record is the record (`pl/s3a/build.json`) and its bitstream the design: 2,083,859 bytes, sha256
  `1974b6a3…e691`, crc32 `3c17337f`; the copy in git is `evidence/s3_1_build_2026-11-29/s3a.bit`, and
  `host/stage_designs.py` stages it as the other three. (**No longer the design**: the review of section 21 found a
  fault in it, and the design was built again on 2026-11-30. The numbers that hold are there.) Vivado warned at synthesis that the capture primitive has no
  output and may be removed; the script requires it after routing, and it is there.
- **What the build script asks of Vivado**, beyond building: the positions of that one site whose names end in `FF`
  (there must be eight, the eight the constraints name); of each probe its site, its position, what it is and its
  initial value; of the capture primitive its `ONESHOT`; the clock's period and the two slacks. A test holds the
  script to exactly these questions.
- **The bench** (555 checks): every register; the probes at `69` before anything is written and through all 256
  contents, read through the register and inside Vivado's model of `FDRE`; the stop; one write of CAPTURE one clock of
  `CAP`, in the clock in which the write is answered, counted; no pulse from a read, a load, a write of part of a
  word or a far address.
- **The twin** (`prober/twin_hal.c`, `SM_DESIGN=s3a`): the registers; the probes at `69`; a capture a counted pulse;
  `SM_FFMAP` for where a probe's captured state shows in a frame (made up by each test); a device whose COR0 has bit
  23 set takes the first capture only. Faults: `probesinit`, `capdisturbs`, `capmoves`, `capuncounted`, `caperr`,
  `capdrop`, `capctl0`, `nostop`. **COR0's default is `F2003FE5`.**
- **The list of accesses** (`host/s3_1_states.py`): five states, 59 entries, 50 accesses with the prober's own, as
  section 17 has them, written into the set at build time with the list of reads (`10000b99`).
- **Two sets**: `s3_1r` — `s3_0`'s parameter block word for word, `s3a` loaded, no known frame, and beside the block
  what the run script must read at the prompt (`at_the_prompt`: the four SLCR words, the identification, its
  address), since stage 6 has no word for a design and its unused words must be zero. `s3_1c` — stage 9, the envelope
  of the register sets (`b98` to `b9a`), 9 records, 4,500 words.
- **The run script**: the two entries; the steps at the prompt taken from the block (stages 7 to 9, as before) or
  from the set's own word (`s3_1r`).
- **The judges**: `s3_1r_judge` — the judge of stage 6 told that a design of ours is loaded (`s2_judge`,
  `own_design`): every frame delivered is held to the first reading of its address; a record that brings known
  frames, or no identification, or another stage, is refused as INVALID. `s3_1c_judge` — the judge of stage 9 for
  everything of the stage, and for the design's side what section 17 says: the probes worked out from the log, the
  counts, the counter's standing and running by the stop the log shows, CTL0 twice, every reading of the reference
  frame against the first with the bits that differ listed by state.

### Where it departs from section 17, and what was not known there

1. **CTL0 against run 1.** Section 17 has the judge of run 2 hold CTL0 to "what it was in run 1". It holds CTL0 to be
   the same before the first state and after the last, and reports it. That it is the word run 1 read is for the
   result note to say: the judge would need run 1's stored result, and S3.1 has no chain to hand it over. Said here
   so that it is not taken as checked by a program.
2. **A file of four bytes by YMODEM.** The list of reads of run 2 is one word. No run on the board has sent a file
   that small (the lists of S2 had dozens of words). The run script holds what U-Boot reports of the size, and the
   checksum of what is in memory, before `go`: if it does not arrive, nothing was started.
3. **Outcomes 6 and 10 as the image has them.** An error bit after a capture ends the run at the next read with
   status `224` (the bit stood there when a transfer was to begin), PCFG_DONE gone with `223`; four records then, the
   last the read that met it. The judge says the run did not complete and counts the anomalous read.
4. **Outcome 8 on a single-shot device** is not what section 17 describes for a device whose captures repeat: every
   reading after the first capture then shows the first capture. A test has both.
5. **The judge's number for where the records begin** (180) is written in the judge and held to the plan by a test,
   not worked out from the plan when the judge is loaded — see the mutants below.

### What the tests and the look at the mutants showed, and what was changed for it

- **A wrong design the bench passed.** A register file that lowers `CAP` when the write's response is taken, instead
  of in the next clock, passed the bench. Behind the copied front it is the same design: the front takes the
  register file's response in the clock after it is given, whatever the processor does. The bench now has a write of
  CAPTURE whose response the master lets wait five clocks — one clock of `CAP` there too — and the test of wrong
  designs says why that one is not among them.
- **A fault of the twin that undid itself.** `capctl0` turned a bit of CTL0 over at every capture: four captures,
  and CTL0 was as before. Seen when the sweep of faults passed that one. It sets the bit now.
- **A record with seven probes was a `KeyError`.** `s3_1_states.initial` asked for the eighth before it had counted
  them. It counts first and says what is wrong.
- **Three mutants that took the suite down instead of failing it.** The judge of run 2 made the plan when it was
  loaded, to know its header's length. A plan that refuses — the list without its capture, a captured state equal to
  the state as loaded, a register written that the step does not write — then raised in every module that loads the
  run script; the tests of those modules did not run, which the mutant tool calls a mutant that did not build. The
  same fault as section 25 of `docs/s2_plan.md` in another place, and it would have meant that a damaged
  `pl/s3a/design.json` stops the run script for every stage. The judge now carries the number; a test holds it to
  the plan and holds that no plan is made when the judge is loaded. (`s2_3c_judge` and its kin do work out their
  header from `pl/s2a/design.json` when loaded. Not changed here: those stages are closed.)
- **The number 50.** The number the judge now carries — the accesses of the capture run's log — is also the number of
  rows in a half of the device, which the list of sites gives. The test that keeps numbers of the part out of the
  programs (section 7; extended to the programs of S3 in this step) failed the suite for it, as it is meant to: the
  number is listed there now with where it comes from. A coincidence, and the test did its work on its first day
  over S3.

### Tests

1,324 (56 new: 18 in `tests/test_pl_s3a.py`, 38 in `tests/test_s3_1_host.py`; the tests of staging, of the image's
sets and of the numbers of the part are extended, the last to the programs of S3 as section 7 said). In
`tests/test_s3_1_host.py`: both sets word by word and the list of accesses entry by entry; the dry runs; run 1 clean,
with what the prompt must read held before `go`, with `SINGLE` set, with the carrier's frames refused; run 2 clean
and in each of outcomes 5 and 7 to 12, with captured state in the reference frame on a device whose captures repeat
and on one that is single-shot; the judge of run 2 on results altered after the fact (a reading of the probes, of the
counter, of the stop, the counts, a frame, the lists); a rehearsal of storing — run 2's result taken again as the
audit of stored evidence takes every stored run.

The whole suite, with `SELFMAP_NO_BOARD=1`, in this tree: 1,324 OK (2 skipped). In a copy made as the mutants tool
makes its own it is the tool's first step, with the run below.

### Mutants

1,813 in the list, none stale by the tool's own rule. **78 are new**: 10 of the run script (the two entries, what is
read at the prompt), 2 of the staging of the design, 6 of the judge of stage 6 under a design of ours, 27 of the list
of accesses, 33 of the judge of run 2. The anchors of two older ones lay in the steps at the prompt, which were
rewritten; they follow the lines. **80 in the increment.**

As a look of mine and not the tool's verdict: each of the 80 applied in a scratch copy, the six test files of its
part run there — 80 failed them, each with every test of those files run. (The first look had 75: one test asked
only for INVALID where it meant a particular refusal, and the three of the fourth point above.)

**The tool's run of the 80** follows this section's commit and is reported in the section after it, as section 14's
was. The other 1,733 the tool has judged before, as they stand, on earlier trees; of what they mutate this step
changed `host/s1a_run.py` (the steps at the prompt, two entries), `host/s2_judge.py` (the case of a design of ours)
and `host/stage_designs.py` (one design more). They are run with the complete set before S4.

**Held by no mutant, and said.** In the judge of run 2, five things a run that went through is asked for and that
no result can lack while both lists are the step's — which the judge holds first: four captures at the four states;
CTL0 read twice; the counter seen to run before the stop and after it; seven clean readings of the frame (this one
is held: a mutant that leaves the last reading out fails the clean run); and that CAPTURE reads zero and PROBES is
written no more than eight bits, which no list of the step asks. They are there for a list that drifts from the
judge, and a mutant of the list is what tests them: 27 do, and each fails the tests of the list itself first.

### For the board, when the owner says

(The design's crc32 and the wording of the audit's counts here were corrected on 2026-11-30: section 21.)

The card first: `s3a.bit` by YMODEM into RAM, crc32 `7ef4c63f`, `fatwrite`, read back; `carrier.bit`, `s2a.bit` and
`s2b.bit` read back as they were (`evidence/card_2026-11-20/` is the pattern). Then, each with a rehearsal of storing
before it (the pretend board of `tests/test_s3_1_host.py`, `run3`; the audit's counts are 240 runs, 234 with a result
of their own, 194 PASS, and 238 results judged of which 197 are unchanged in form — the test's `238 - 41`; each
stored run adds one to each) and a precheck (`fatsize` of `s3a.bit`,
`filesize=1fcc13`):

- `python3 -B host/s1a_run.py --stage s3_1r --go --out evidence/s3_1r_17A6_<date>/run` — stored, committed as it
  stands, read, reported;
- on the owner's word of its own, `--stage s3_1c` likewise. If run 1 has found `SINGLE` set, run 2 waits for the
  owner's decision (point 6 of section 18).

What may come out is section 17's list of twelve, with items 3 and 4 above.


## 20. The tool's run of the 80 mutants of S3.1 (2026-11-29 to 2026-11-30; host side, nothing on a board)

Section 19 left this for after its commit. The tool ran on that commit, `9310b37`, with nothing changed or new in the
tree, in its own copies, with `SELFMAP_NO_BOARD=1`, eight at a time.

- The unmutated tree in the tool's copy: 1,324 OK (4 skipped).
- **80 judged, 80 killed, none survived**, every one with all 1,324 tests run — among them the three of section 19
  that had taken modules down before the judge's header length was made a constant.
- The eight copies restored and passing.
- The record: `evidence/host_checks/mutants_2026-11-29_s3_1_increment.txt`.

The 80 are the 45 whose names contain "s3.1", the 33 whose names begin "judge31", and the two older ones of the run
script whose anchors moved with this step. The tool takes one substring of a name and no substring gives these 80:
as for section 14's run the tool was loaded, its `taken` replaced by one that gives the 80 by name, and its `main`
run — everything else the tool's own; the record's first line says so.

It took 4 hours 5 minutes (20:54 to 00:59 UTC), not the two to three I had said. I did not measure why; nothing of
mine ran beside it, and nothing was sent to the board while it ran.

**Not run**: the other 1,733 of the list, as section 19 has it; they are run with the complete set before S4.

Nothing in the tree changed for this section but this section and the record. What section 19 says for the board
stands as written, and waits for the owner's word.

## 21. The external review of S3.1, and what was changed for it (2026-11-30; host side, nothing on a board)

A review of `9310b37` came from the owner on 2026-11-30, six points. Each was tried against the source before
anything was changed. **All six hold.** The first is a fault in the design that S3.2 would have met and S3.3 could not
have got round; the design was changed and built again. `s3a.bit` had not been on a card or a board, and nothing was
run with it.

### 1. Eight more flip-flops that held what the probes hold — the design is changed and rebuilt

`s3a_regs.v` kept the word written to PROBES in a register of its own (`probe_d`) and loaded the probes from it in the
next clock. Nothing ever cleared it. So from the first write of PROBES on, eight flip-flops that Vivado places where
it likes held, at every capture, exactly what the eight probes held. A capture takes every flip-flop of the design
(section 4, point 5):

- S3.2 (all zero, all one, all zero, each captured twice) would have found sixteen bits that follow the states, where
  section 4 says the count must be the number of probes: a stop, with no way from the frames to say which eight are
  the probes.
- S3.3 could not have told probe k from bit k of that register by any state: they were equal in all of them.

I had written in section 17 that what differs among the design's other flip-flops from one capture to the next "is
what the lists of S3.2 will have to keep alike" — and did not ask which of them are alike *with the probes*. No list
can part two things the design makes equal.

**Changed**: the register is cleared in every clock in which no write of PROBES is taken. A write of PROBES sets it
at one clock edge, the probes take it at the next, and at that same edge it is cleared; a second write cannot be
taken in between (the register file takes no write while a response waits). It is zero at every capture.

- **The bench**: 559 checks (555). A monitor counts the clocks, from the release of the reset on, in which the
  register is not zero: 256 — one for each of the 256 words written that are not zero — each of them the clock in
  which the probes take it, none of them at a capture. The design as it was fails four of the new checks.
- **The tests of the design**: the variant "the word written to the probes stays in its register" is among the
  register files that are not the design and must fail the bench (eleven now); the source is held to setting the
  register in one place and clearing it in two (the reset, and every clock).
- **Built again** on 2026-11-30 (Vivado 2025.2, the same script but for point 5 below): every check of the script
  passed; setup slack 2.618 ns, hold 0.212 ns. **`s3a.bit` is now 2,083,859 bytes (as before: `filesize=1fcc13`),
  sha256 `bd18bf9a313fbe1005dbad90c6669818646098f489d25a74ec7bcff30b321ddc`, crc32 `7ef4c63f`.** The copy in git is
  `evidence/s3_1_build_2026-11-30/s3a.bit`; the directory of the first build was moved to that name and its file
  replaced (the first build is in the history at `9310b37`). `pl/s3a/build.json` is the new build's record.
  `host/stage_designs.py` leaves a design that is already staged as it is, by its own rule; the old one was removed
  from `build/pl/` by hand and the new one staged — a test holds what is staged to the record, and failed until then.
- **The image is untouched**: 19,260 bytes, `18cd254d…5557`. Both sets of S3.1 were made again by their test and name
  the new bitstream.

**What else of the design is alike with the probes at a capture.** I went through every register of `s3a_regs.v` and
of the copied front for this, by reading; nothing of it is in a program.

- *The read data register* keeps the last word read. A list that reads PROBES last before a capture would put the
  probes' content there. S3.1's list reads COUNT (stopped) between the reading of PROBES and the write of CAPTURE, so
  it holds a constant at every capture. **For the lists of S3.2 and S3.3: the last read before a capture is of a
  register that holds the same at every capture of the run.**
- *The count of loads.* With one write of PROBES a state and two captures a state, bit 0 of the count would be the
  same at both captures of a state and alternate from state to state: it would follow all zero, all one, all zero
  inverted, a ninth candidate, and would not be restless. **For the lists of S3.2 and S3.3: PROBES is written before
  every capture, not once a state.** Then the count goes from odd to even between the two captures of a state, every
  carry falls between them, and every bit of it that changes at all changes between two captures of one state: restless
  or constant. The count of captures is so already. (The reviewer's note, and the arithmetic is mine: at the two
  captures of state s the count is 2s+1 and 2s+2.)
- *The scratch register* is not written by any list of S3; *the stop* is set and *the counter* stands at every
  capture of S3.1; the front's registers hold the address, the kind and the identification of the transfer in hand,
  which at every capture is the write of CAPTURE.

These two rules for the lists are not yet in a program: S3.2's lists are not written. They go into its proposal, with
a test that holds a list to them.

### 2. A design's record that is JSON and no record ended the judge in a traceback — fixed, and looked for further

`s3_1c_judge` takes `ValueError`, `KeyError` and `TypeError` from the reading of the design's record for "not this
design's record" and says so in a verdict. `"0": null` among the probes raised `AttributeError`; `"init": true` was
taken for an initial value of one. Both seen as the reviewer said.

- `s3_1_states.initial` and `s3_1_states.registers` now hold the record to its shape before they read it — the probes
  a record, each cell a record, each initial value a number that is 0 or 1 and not `true`, the initial word a text;
  the registers a record, each register a record with a text for its offset, the base a text — and refuse with
  `ValueError` and nothing else.
- **Looked for further**: both judges, on the raw words of a clean twin run, with every node of the design's record
  replaced in turn by twelve things (nothing, a list, a record, texts, `true`, numbers), and the whole of what is
  known replaced by six: 1,086 damaged records for the first judge, 1,092 for the second (the census replaced
  whole, not gone into). Before: of 900 damaged records, 81 ended the making of the plan in an `AttributeError`; and
  `true` or a number in place of everything known ended either judge in a `TypeError`. After: **no traceback from any damaged design's record in either judge.** `s2_judge` (the case of a
  design of ours) and `s3_1c_judge.judge` now take what is known and is no record at all for nothing known.
- **Not changed, and said**: a *census* that is not the census (nothing, a list, an empty record) still ends the
  judge of the capture run in a traceback, in `s2_2_shares.layout` — the reading of the census that every judge since
  S2.2 has. The census is `data/`'s file, held word for word by tests; this is the judges of closed steps, and I left
  it. It is the owner's to say if it should be closed too.
- That the first judge passes 1,080 of the 1,086 is as it is meant: under a design of ours it asks of the record that
  it is one, that it has an identification and no known frames, and nothing else — the prober touches nothing of the
  design in that run.

### 3. `s3_1r_judge.py` with nothing given ended in an `IndexError` — fixed

It prints what it is and its usage and returns 2, with one or two arguments only.

### 4. The twin took a map of places cut short, and refused one that filled its room — fixed, in all four maps

Both as the reviewer said, seen on the twin: `0 b99 10 3 0` and then `1 b99 11 3` ran with the first place alone, and
64 whole lines were refused. The same reading was in the map of S2.5 (`SM_BMAP`). The two older maps (`SM_RAMMAP`,
`SM_SRLMAP`) asked nothing at all and stopped at the first line that did not fit. All four now: every line a place,
or the twin returns 2 before the prober runs; as many places as there is room for are taken, one more is not. The
twin is not the image: `prober.bin` is the same file.

### 5. Two things not asked alike — both asked now

- `build_s3a.tcl` wrote the capture primitive's `ONESHOT` into the record and left it to a test. It now stops before
  the bitstream is written unless it is `FALSE`, as it stops for a probe that is no `FDRE`.
- The judge of the capture run held a write of PROBES to eight bits and a write of STOP to nothing. A write of STOP of
  more than its one bit is said now. Section 19 had both under "held by no mutant": no list of the step writes such a
  word, and the list is held first. They are tested now on a log that says otherwise, and each has a mutant.

### 6. Two things in the documents and the tests — corrected

- Section 19 said of the audit's counts "238 unchanged now". 238 is the results judged (194 PASS and 44 FAIL); the
  unchanged in form are 197, the test's `238 - 41`. Corrected there, with a note.
- The first run had a test of its judge's command and none of the path the audit takes a stored run by; the capture
  run had. It has one now: the stage's judge, what is known for the stage, the set as built, the checksum.

### Tests

1,330 (6 new, in `tests/test_s3_1_host.py`: the first run taken again from its raw words; a damaged record a verdict
and not a traceback; what is known that is no record; what the log says was written; a map of places whole or not at
all, in all four maps; a run with a map cut short not made). Others were extended: the damaged records that make no
plan (19 cases, 6 before), the first judge's refusals (9, 4 before), its command, the bench's variants, the source
and the build script.

### Mutants

1,828 in the list, none stale by the tool's own rule. **15 are new**: nine of `s3_1_states` (each check of the
record's shape left out, one at a time), three of the judge of the capture run (the stop's bits, the probes' ninth
bit, what is known that is no record), one of `s2_judge` (the same), two of the first judge's command. **Nine older
ones are anchored again**, their lines changed here: the staging of `s3a` (the directory's name), three of `s2_judge`
and four of `s3_1_states` (the lines the checks were added to), one of the judge of the capture run.

As a look of mine and not the tool's verdict: each of the 24 applied in a scratch copy, six test files of its part
run there — 24 failed them, each with every test of those files run.

**The tool's run of the 24** follows this section's commit and is reported in the section after it. The other 1,804
the tool has judged before, as they stand, on earlier trees.

The twin, the bench, the build script and the Verilog have no mutants in the list: the tool mutates the host's
programs. What stands for them is the tests named above — for the design, the register files that are not the design
and must fail the bench.

### For the board, when the owner says

As section 19 has it, with the design's numbers of this section: `s3a.bit` 2,083,859 bytes, crc32 `7ef4c63f`,
sha256 `bd18bf9a…1ddc`; precheck `filesize=1fcc13`.

What S3.1 asks is not changed by any of this: it reads the reference frame alone and never looked for the probes. The
fault of point 1 would have shown first in S3.2. It is changed now so that the design whose COR0 the first run reads,
and whose captures the second makes, is the design S3.2 and S3.3 run under.

## 22. A judge that ends in an error: the run is recorded all the same (2026-11-30; host side, nothing on a board)

Section 21, point 2, left one thing with the owner: a census that is JSON and not the census ends the judge of the
capture run in a traceback, in the reading of the census that every judge since S2.2 has. Asked whether to close it,
I advised against closing it there and for closing something else, and the owner agreed ("in the direction you
advise; done before the board").

**Why not there.** The census is a file of this repository that tests hold word for word, and the whole suite is run
before every board step: to meet that traceback the file must change between the suite and the judging. The reading
is shared by the judges and chains of closed steps. And a check there would stand against one cause of a judge's
error and no other.

**What a judge's error did.** `host/s1a_run.py` stores the pulled result, then calls the judge, then asks the board
for its status and for the checksum of the image in RAM, and writes the record of the run last. It took `Stop` — its
own word for a run that cannot go on — and nothing else. So any error of any judge ended the script after the result
was stored: no `run.json`, the status afterwards and the image's checksum not read. The result itself was safe, and
could be judged again from its raw words; the record of what was done on the board was not written. That is what
was worth closing, and it does not depend on the cause.

**Changed.** An error of the judge is taken where the judge is called. No verdict is written and none is put in its
place; the record has `judge_error` — the error, and the file, line and function it was raised in — and one problem
that says so; the run's verdict is FAIL, as for every run the judge did not pass. Everything asked of the board after
the judging is asked as always, and the record is written. `Stop` is as it was: what stops a run is not taken for a
judge's error.

Not changed: the judges, the reading of the census, the chains of S2 (which call the same function and get the same
record). The audit of stored evidence reads a verdict for every stored result: a run stored with a judge's error and
no verdict would fail the audit until it is dealt with, which is as it should be — such a run is a stop, recorded
and reported, and nothing is run again by itself.

### Tests

1,334 (4 new, in `tests/test_s3_1_host.py`): the capture run with a census that is an empty record, and with none —
FAIL, the error and where (`s2_2_shares.py`, in `layout`), no verdict file, the record written and equal to what the
script returned, the result stored with the board's checksum, the status and the image's checksum asked for after
`go`, `version` last; and that result, judged again with the census as it is, passes. Both sets with a judge that
raises something else. A clean run of each says nothing of a judge's error. A twin that does not start is a stop and
no judge's error.

### Mutants

1,833 in the list, none stale. **Five are new**, of the run script: the error ends the script; it is no problem of
the run; it is not put in the record; where it was is said to be where the judge was called; a verdict is written all
the same. One older one is judged again with them, its line being inside the new `try`: "run: the judge is given the
echoed parameters as the plan".

As a look of mine and not the tool's verdict: each of the six applied in a scratch copy, the test files of its part
run there — six failed them, each with every test of those files run.

**The tool's runs** — of the 24 of section 21, started on its commit `556e476` before this section was begun, and of
these six, on this section's commit — are reported together in the section after this one.

## 23. The tool's runs of the mutants of sections 21 and 22 (2026-11-30; host side, nothing on a board)

Both in the tool's own copies, with `SELFMAP_NO_BOARD=1`, each on its section's commit with nothing changed or new in
the tree, the mutants given to the tool by name as in section 20 (the first line of each record names them).

| the mutants | on | unmutated | judged | killed | took | the record |
|---|---|---|---|---|---|---|
| the 24 of section 21: 15 new, 9 anchored again | `556e476` | 1,330 OK (4 skipped) | 24 | **24** | 1 h 46 min | `evidence/host_checks/mutants_2026-11-30_s3_1_review.txt` |
| the 6 of section 22: 5 new, 1 whose line is inside the new `try` | `40eb107` | 1,334 OK (4 skipped) | 6 | **6** | 48 min | `evidence/host_checks/mutants_2026-11-30_judge_error.txt` |

None survived; every one was killed with all the tests of its tree run; the copies restored and passing after each.

The first ran eight at a time, and for about an hour of it the work of section 22 ran on this machine beside it (a
quick look at six mutants, the whole suite once). The second ran six at a time, alone. While the second ran, the
record of the first — made, not yet committed — was kept outside the tree, so that the tree it ran on was the commit
and nothing else.

**Not run**: the other 1,803 of the list's 1,833. The tool has judged every one of them before, as they stand, on an
earlier tree. They are run with the complete set before S4.

**Where S3.1 stands.** Built on the host (section 19), reviewed, changed for the review and its design built again
(section 21), the run script made to record a run whose judge ends in an error (section 22); every mutant the tool
had not judged, judged. Nothing of it has been on a card or a board. For the board, section 19's order with section
21's numbers: `s3a.bit` 2,083,859 bytes, crc32 `7ef4c63f`; the image as it is, `18cd254d…5557`; the card and the
first run on the owner's word, the capture run on a word of its own.

## 24. S3.1 on the board, the first run (2026-11-30): PASS; COR0 under `s3a` is `0x02003fe5`, SINGLE clear

The owner's word, after section 23 was reported: what is committed may be pushed, then the card and `s3_1r`. Pushed
(`c501cb0`), and then, in this order: a rehearsal of storing (a twin run of the set stored in a scratch copy, the
audit's counts raised there, the whole suite 1,334 OK); the card checked read-only; `s3a.bit` saved to it and read
back (`evidence/card_2026-11-30/`); a precheck with one reset; the one run. The account is
`evidence/s3_1r_17A6_2026-11-30/RESULT.md`. The result was committed as stored (`073590c`) before it was read.

- **The card**: `s3a.bit` of the second build — crc32 `7ef4c63f` in RAM after YMODEM, written, read back the same;
  `carrier.bit`, `s2a.bit` and `s2b.bit` read back as they were. The board had been started afresh since 2026-11-29,
  not by anything of ours (status `a802000b` at the first question, where the run of 2026-11-29 had left
  `50033004`); no design was in the PL.
- **The design answers.** At the prompt, the four SLCR words as wanted and then the first access to a design never on
  a board before: `53334131`, with a prompt after it. Outcome 2 of section 17 did not come about.
- **COR0 under `s3a` is `0x02003fe5`, the same three times — the word read under the carrier and under `s2a`.**
  SINGLE clear, no bit the table does not name. Outcomes 3 and 4 did not come about.
- **IDCODE, CTL0 and STAT are what they were under both designs**: `0x13722093`, `0x00000501`, `0x46107ffc`.
- The reference frame the same all five times (and the content it had under `s2a`); the address register `0xb9b`
  after each; no error bit, no status bit that is not usual, bit 5 not seen; the PL configured afterwards. The prober
  made no access to the design. Nothing was written to a configuration register or to configuration memory.

**What section 5 hung on COR0 is answered for the design that makes the captures**: by the register's word they are
not single-shot, and RCAP is not proposed. Whether that word is borne out is the second run's to begin to show — from
the design's side and at the reference frame — and S3.2's to show in the frames.

**Next, on the owner's word of its own** (point 6 of section 18): `s3_1c` — five states, four captures, the
reference frame read in each — with a rehearsal and a precheck before it, as here. It is the first capture this
project makes, and the first run in which a 4-byte list goes to the board by YMODEM (section 19); the run script
holds its size and checksum before `go`. The board stands at the U-Boot prompt with `s3a` loaded; nothing was sent
after the run.

## 25. S3.1 on the board, the second run (2026-11-30): PASS; four captures, and the design undisturbed

The owner's word of its own came after section 24 was reported: what is committed may be pushed, and `s3_1c` may run.
Pushed (`851ea5a`); a rehearsal of storing (the whole suite in the scratch copy 1,334 OK); a precheck with one reset;
the one run of the set `s3_1c` on `17A6`, `s3a` loaded from the card, the same image. The account is
`evidence/s3_1c_17A6_2026-11-30/RESULT.md`. The result was committed as stored (`83b96fb`) before it was read.

- **The board came back from every write of CAPTURE.** Four were made. Outcome 6 of section 17 — the one that would
  have stopped S3 as planned — did not come about.
- **The probes read `69` as loaded**, the initial values of the source; and after each capture what had been written
  before it — `00`, `ff`, `a5`, `5a` — before the capture, after it, and after the frame read that followed.
- **The design counted what was done**: one load and one pulse more after every capture, four of each at the end.
- **The stopped counter stood** at `6d38d5bb` through fourteen readings, across the four captures and the five frame
  reads; it ran before the stop and ran again after it.
- **CTL0 `0x00000501` before and after**, the first run's word. **The reference frame the same all seven times.** No
  error bit, no status bit that is not usual, bit 5 not seen; the PL configured afterwards.
- **The 4-byte list went by YMODEM whole** (section 19 had named it as never done): 4 bytes reported, the file's
  checksum in RAM.

**S3.1 is done: outcome 1, both runs pass.** What it set out to show, it shows: a design of ours with a `CAPTUREE2`
loads and answers; COR0 under it says captures are not single-shot; a pulse of `CAP` — as far as the design can say,
and four times — does not stall the processor, does not move the probes, the counter or the counts, does not raise
an error bit, does not change CTL0 or the one frame that is read.

**What it does not show, and S3.2 is for**: that anything was captured. Nothing in either run is the device's word
that a capture took place; one frame was read and it did not change, which a frame that holds none of the cells
would do and a device that captured nothing would do. S3.2 reads block type 0 in captured states, and once before
any capture (section 5).

**Next**: S3.2 begins with a proposal (point 1 of section 12). Into it go the two rules for its lists that section
21 found — the last read before a capture is of a register that is the same at every capture; PROBES is written
before every capture — each with a test, and the question of how much of block type 0 one run reads. Nothing of it is
built. The board stands at the U-Boot prompt with `s3a` loaded; nothing was sent after the run.

## 26. S3.2 — is flip-flop state seen in readback, and where (proposal, 2026-11-30; not yet agreed)

The owner, after section 25 was reported: push, and begin the proposal of S3.2. This is it. Nothing of it is built.
The points for the owner are at the end, each with a recommendation.

Every number below about the image was checked against `prober/sm.h` at `aa81e52`, every number about the census
against `census/frame_census_17A6.json` through `host/s2_2_shares.py`.

### The question

S3.1 made four captures and nothing moved — in the design, and in the one frame it read. Nothing yet is the device's
word that a capture took place. S3.2 asks it of the frames (section 4, points 2, 3 and 5; section 5):

- does a capture change what configuration memory reads back at all;
- do bits follow the state of the eight probes, how many, and in which frames;
- what else changes, and is anything changed that should not be.

Its output is a list of *candidates* — bits of block type 0 that follow the probes — for S3.3 to tell apart. Which
candidate is which probe is S3.3's.

### What a run does

The image as it is (stage 9; `18cd254d…5557`), the design `s3a` as built (`bd18bf9a…1ddc`), a list of reads made
from the census as in S2.2, and a list of accesses of seven states:

| state | the probes | capture | then |
|---|---|---|---|
| 0, as loaded | not written: `69` | none | the list of reads |
| 1 | `00` written | one | the list of reads |
| 2 | `00` written again | one | the list of reads |
| 3 | `ff` written | one | the list of reads |
| 4 | `ff` written again | one | the list of reads |
| 5 | `00` written | one | the list of reads |
| 6 | `00` written again | one | the list of reads |

So every frame of the list is read seven times in a run: once as loaded, and after each of six captures — all zero,
all one, all zero, each captured twice (section 4, points 2, 3 and 5; point 8 of section 12).

The accesses of a state are S3.1's, which the board has run: the probes held to what they should hold before the
capture, after it and after the frames; the stopped counter read before and after; the design's counts held. With
the two rules section 21 found, each held by a test of the list:

- **PROBES is written before every capture**, also the second of a state, so that the count of loads differs between
  the two captures of a state and every bit of it is restless or constant. (The list above does: six writes, six
  captures.)
- **The last read before a capture is of the stopped counter**, which holds one value from the stop to the end of
  the run.

The counter is stopped in state 0 and stays stopped until after the last frame is read, as in S3.1.

### What is read, and in how many runs

**Block type 0, all of it: 3,864 addresses in 112 columns**, the addresses the device named in the census, in the
census's order — because nothing says where a flip-flop's cell is, and nothing S2 found is used to choose. Read in
reads of three frames, whole columns to a run, as S2.2 cut it (`s2_2_shares`).

The image holds a result of 1 MiB. A run of seven states with N reads writes 7N + 4 records of 480 words and a
header of a little over 200 (it grows with the list of accesses, which is not written yet; by my count 216): N can be
77. Cut into whole columns that is **19 runs** (68 to 72 reads each, the last 48), each but the last with a result
of about 0.9 MiB. S2.2's eight runs were of that size and took about seven and a half minutes each, most of
it the pull over the serial line: **about two hours and twenty minutes of board time.** Section 5 said "eight shares
... of the order of an hour"; that was before the states were counted — seven passes, where S2.2 had three.

Every run loads the design afresh (a reset, `fpga loadb`), makes its own six captures and reads its own share. No
run uses what another found.

Block type 1 (1,280 addresses) and block type 2 (112) are not read. See point 2.

### What is made of it: the chain's verdict

Each run is judged by itself as S3.1's capture run was (the design from its own side, the lists the step's, CTL0
before and after, no error bit), and its list of reads as S2.2's were (made from the census, every address once).
The reference frame stays `0xb99`: S3.1 read it through four captures and it did not change, so the image's own
check of it at the end of a run still means what it meant.

Then, over all the runs, every bit of every frame read has seven readings: `L` as loaded, and `c1` to `c6` after the
six captures. Each bit is exactly one of:

| class | the rule | what it would be |
|---|---|---|
| untouched | `c1` to `c6` all equal `L` | a cell no capture changes, or a flip-flop whose state at every capture is its initial value |
| changed, and the same at every capture | `c1` to `c6` equal, and not `L` | a flip-flop whose state at every capture is the same and is not its initial value |
| **candidate** | `c1` = `c2`, `c3` = `c4`, `c5` = `c6`, and `c1` = `c5` ≠ `c3` | a bit that follows all zero, all one, all zero — as it is, or inverted |
| restless | the two captures of one state differ in it | a flip-flop that is not the same at the two captures of a state |
| none of these | | a bit that changed between states, did not go back, and is not restless |

**The criterion, said beforehand: exactly eight candidates, none of them restless (by the rule they cannot be), and
no bit in the last class.** The count of each class, and for the candidates and the restless bits where they are
(frame address, word, bit, direct or inverted), is the result. The numbers of untouched, changed and restless bits
are recorded and are not a criterion: I do not know how many flip-flops the build made of the design, and do not
ask Vivado.

Two things are read off besides, and neither is a criterion:

- **What the candidates read as loaded.** By UG470's sentence (section 2) a flip-flop's state is stored in the cell
  that programs its initial state. If so, the eight candidates read as loaded, each taken with its own sense, are
  the probes' initial values: four ones and four zeroes, `69` in some order. Said beforehand as what is expected;
  the order is S3.3's.
- **Whether anything changed at all** — the second class and the candidates together. That is the first thing in
  this project that would be the device's own word that a capture took place.

### What may come out, said beforehand

1. **Eight candidates, nothing in the last class.** S3.3 is proposed: which is which.
2. **No bit changed at any capture**, anywhere in block type 0: nothing of a capture is seen. Either none takes
   place — the pulse does not reach the configuration logic, or not as the design makes it — or what it stores is
   not read back this way, or not in block type 0. Not told apart by this step. A finding of weight; what next is
   the owner's (block types 1 and 2; the length or the clock of the pulse; GCAPTURE, which point 3 of section 12
   decided against).
3. **Bits changed, and none follows.** Something is captured and the probes are not seen to follow: every changed
   bit the same at all six captures. That is what a device would show that captured once and never again —
   single-shot, whatever COR0 says — and also what one would show that captures every time and not the probes. This
   step does not tell the two apart. Reported as it is; what next is the owner's, and RCAP as a proposal of its own
   (point 5 of section 12) is one of the things it could be.
4. **Fewer than eight candidates.** Some positions of the slice are seen and some not. A finding; S3.3 would say
   which.
5. **More than eight.** Something else in the design holds what the probes hold at every capture — what the review
   of section 21 found once. The design goes back to the bench; nothing is concluded from which eight are "the"
   probes.
6. **A bit in the last class.** The rule of section 4 is broken: something changed between states that is neither a
   probe's nor restless. Reported with where it is; the lists and the design are looked at before anything else is
   run.
7. **The design is disturbed** — after a capture the probes, the stopped counter or the counts are not what was
   done, in a run that reads hundreds of frames where S3.1 read one. The prober stops there (S3.1's outcome 7).
8. **Bit 5 of `INT_STS` after reads of frames a capture changed.** Recorded and cleared alone, as since S2.2; S2
   saw it after reads of frames whose content is not what was loaded, and a capture makes such frames. Where it
   shows is part of the result and nothing rests on it.
9. **An error bit, or PCFG_DONE gone**: the run ends there, the chain stops, nothing is run again by itself.
10. **The reference frame reads otherwise at the end of a run**: a health stop, as in every stage. S3.1 does not
    lead me to expect it.
11. **The runs do not agree where they should**: a class of bits that depends on which run read it in a way the
    design does not explain. Nothing is read twice by two runs, so this could only show as a pattern across
    columns; named so that it is not explained away afterwards.

### What is built for it

- `host/s3_2_states.py`: the seven states and the list of accesses, from the design's record; the shares, from the
  census by `s2_2_shares` with the limit that seven passes leave. `host/s3_2_judge.py`: one run. `host/s3_2_chain.py`:
  the runs in order, a stop at the first that does not pass, and the verdict over all of them — the classes above,
  from the raw words of the stored runs and nothing else. The set, made by run as S2.2's.
- The twin: where captured state shows is a file the tests write (`SM_FFMAP`, as now, for the probes). It gets what
  the outcomes above need and it does not have: other flip-flops of the design that show somewhere (the stop, the
  counter, the two counts), a ninth place that follows the probes, a device that captures once only, one that
  captures nothing. Made up, as everything in the twin.
- Tests for each outcome and each rule; mutants; the tool's run of the new ones; then the owner's review, and only
  then the board.
- **No new image and no new design**, unless a test finds that stage 9 cannot do this as it stands — in which case
  I come back before changing the prober.

### For the owner

1. **The states**: as loaded, then `00`, `00`, `ff`, `ff`, `00`, `00`, a capture after each of the six, PROBES written
   before every capture, the counter stopped throughout. *Recommended as it stands* — it is section 4 with the two
   rules of section 21.
2. **What is read: block type 0, whole.** *Recommended.* Block types 1 and 2 only if outcome 2 or 3 comes about,
   and then as a proposal of its own. (That the logic's configuration is in block type 0 is general knowledge of the
   family, in no program; the census names the block types and says nothing of what they are.)
3. **The cut: 19 runs with the image as it is, about 2 hours 20 minutes of board time.** *Recommended.* The other
   ways: fewer passes in a run (the pass as loaded made a chain of its own: 8 short runs and 16 long ones — more
   time, not less); or a new image with a larger result area, which is a change to the prober for the sake of an
   hour. Neither is worth it.
4. **The criterion**: exactly eight candidates and no bit that changed between states without following or being
   restless; everything else counted and listed. *Recommended.*
5. **The reference frame stays `0xb99`.** *Recommended*, on what S3.1 showed.
6. **How it is released.** I recommend two words: the first run alone — its result read and reported, since it is
   the first time frames are read in number after captures — and then the chain of the other 18, which stops at the
   first run that does not pass and runs nothing again by itself. The other way is one word for all 19.
7. **Nothing of S2's result chooses anything here**; afterwards the candidates may be held against where S2 found
   LUT RAM bits (a candidate must not be one: the design has no LUT RAM), which is our own measurement. *Recommended.*
8. **Grading**: none in S3.2. Once, at the end of S3, on the owner's word (point 9 of section 12).

If this is agreed, the next thing built is the host side: the states and the shares, the judge, the chain, the twin's
additions, tests and mutants; then its "as built" section here, the tool's run, the owner's review, and only then,
on the owner's word, the board.

## 27. Decisions on S3.2 (owner, 2026-11-30)

The owner: all eight points of section 26 as recommended, and begin with the host side.

1. **The states**: as loaded; then all zero, all zero, all one, all one, all zero, all zero, a capture after each of
   the six; PROBES written before every capture; the counter stopped throughout.
2. **What is read**: block type 0, whole. Block types 1 and 2 only as a proposal of their own, if nothing or nothing
   that follows is seen.
3. **The cut**: 19 runs with the image as it is.
4. **The criterion**: exactly eight candidates, and no bit that changed between levels without following or being
   restless; everything else counted and listed.
5. **The reference frame** stays `0xb99`.
6. **Released in two words**: the first run alone, read and reported; then the chain of the other eighteen.
7. **Nothing of S2's result chooses anything**; the candidates may be held against S2's LUT RAM bits afterwards.
8. **No grading in S3.2.**

## 28. S3.2 as built (2026-11-30; host side, nothing on a board yet)

What section 26 asked for, with the image untouched (19,260 bytes, sha256 `18cd254d…5557`) and the design as it is
on the card (`s3a.bit`, sha256 `bd18bf9a…1ddc`).

### What was built

- **`host/s3_2_states.py`**: the seven states; the list of accesses (81 entries, 68 accesses with the prober's own:
  state 0 is S3.1's state as loaded and a captured state S3.1's, entry for entry — a test holds both); the two rules
  of section 21 as a function that is asked of the list itself, whatever made it (`held_to_the_rules`), and the plan
  refuses a list that breaks one; how many reads a run holds, worked out from the result area (77, and 78 does not
  fit); the shares: 19, of 68 to 72 reads and the last of 48, every address of block type 0 once, whole columns in
  the census's order.
- **`host/s3_2_judge.py`**: one run. The stage's judge for everything a stage-9 run is held to; the design's side
  from the log; which share the run is of, found from its reads, and both lists held to that share's plan; CTL0
  before and after; the reference frame first and last; and the finding — every bit of every frame of the share in
  one of five classes by its seven readings. A bit of no class fails the run.
- **`host/s3_2_chain.py`**: the runs in order, as the chain of S2.5's first part is made (the same functions for
  what a stored run must show of the image, the design and the lists): each stored run taken again from its raw
  words before it is relied on; the first run alone, and no second before the first is committed; a halt at the
  first run that does not pass, and nothing run again. The closing names outcomes 1 to 5 of section 26. A complete
  chain writes `candidates.json`.
- **The run script**: the set `s3_2`, a share at a time (`--share`), both lists planned at run time by
  `s3_2_states`. The set is S2.5's first part word for word but for the design's identification.
- **The walk through the log is one function now**, `s3_1c_judge.the_log`, used by the judges of both steps, and it
  asks two things more of every capture — the two rules, from the log: that the probes were written since the
  capture before it, and that the last reading before it was of the counter. S3.1's stored capture run, judged again
  by the audit with these, passes as it did.
- **The twin**: a place of `SM_FFMAP` now delivers its flip-flop's initial value before the first capture that takes
  (it read as the file of frames had it), and may be of other flip-flops than the probes: the stop, a flip-flop that
  holds one at every capture, bits of the counter and of the two counts. Two faults more: no capture takes; only the
  first does, whatever COR0 says. The image is the same file.

### Where it is not section 26, or says more

- **Section 26 gave the criterion as one sentence; it is two places in the programs.** A bit of no class fails *its
  run*, and the chain halts there (outcome 6). How many candidates there are is said by the *closing*, when all 19
  runs are stored: a run cannot know. Under outcomes 2 to 5 the chain is complete and says which; nothing is run
  again either way.
- **The first run is held to the CTL0 of S2.2's runs** (`0x00000501`), under which the census's shares were read,
  and every later run to the first — S2.5's rule, not named in section 26. S3.1 read that word under this design.
- **"The first run alone" is the chain's own rule**, as in S2.5: it makes no second run until the first is in git
  as it stands. The owner's two words of point 6 are `--max-new 1`, and then the chain without it.
- **A run's verdict writes out at most 512 places of a class** and counts all. A run with more candidates than it
  lists halts the chain rather than lose one.
- **A run whose list is not the plan's still gets a finding** (and fails). That is how a test shows what the first
  rule is for: with PROBES written once a level the made-up device shows bit 0 of the count of loads as a ninth bit
  that follows, inverted — and bit 1 of it as a bit of no class.
- **The header is 216 words**, as counted in section 26; the judge has the number 68 for the log and a test holds it
  to the plan. Nothing of the design or the census is read when the judge or the chain is loaded.
- **`candidates.json` is labelled "closed-book in its programs"**, with the note section 7 requires: its author
  was shown the database's flip-flop lines for sites of this kind in the grading of S2.
- The run script's dry run calls a run of this step "part 1, share k", S2.5's words for a run of this kind. Left.

### What the tests and the look at the mutants showed, and what was changed for it

- **The made-up device hid a mistake it was there to show.** Its probes were shown inverted at the odd positions;
  with initial values `69` that makes four ones among the eight places as loaded whether each is taken in its own
  sense or not. Three inverted now, and the two numbers differ (five as they read, four in their sense).
- **Two checks of a run that went through could not be reached by changing a result**: that the captures are the
  step's, and that the counter was seen to run before the stop and after. The stage's judge holds the log to the
  list first, and a log that says otherwise is no whole run. They are reached by a *list* that goes through and is
  not the plan's (all one written as seven probes; the stop never cleared), which the prober takes and the judge
  then names twice. S3.1's judge has the same two, which section 19 set down as held by no mutant.
- **The twin's places read as the file had them until a capture took**: under that, "what a candidate read as
  loaded" would have meant nothing. Changed as above; two expectations of S3.1's tests changed with it.
- The first look at the mutants left 13 of 102 alive, every one for a test that did not ask enough; none for a fault
  in a program.

### Tests

1,376 (42 new, in `tests/test_s3_2_host.py`). The states, the list entry by entry, the two rules and four lists that
break them, the shares of the device's census, the set, the judge's numbers; the five classes over all 128 ways seven
readings can go; a run of each share of the made-up device, with the probes, the stop, the counter and the counts
shown in it; outcomes 2, 3, 4, 5, 6, 7, 9 and 10 a run at a time; lists and words that are not the plan's; what is
known that is no record; the chain — three runs and the eight candidates, the first run alone, one run at a time,
the outcomes the closing names, a run that does not pass, a stored result that was changed, CTL0, a record of
another run, more candidates than a verdict lists, runs that do not cover the block, a chain that cannot be begun,
and the chain over the device's census: nineteen runs.

Not modelled, and so not tested here: bit 5 after a read of a frame a capture changed (outcome 8). The stage's judge
records and clears it as since S2.2, and its tests are S2.2's.

The whole suite, with `SELFMAP_NO_BOARD=1`, in this tree: 1,376 OK (2 skipped).

### Mutants

1,919 in the list, none stale by the tool's own rule. **86 are new**: 2 of the run script, 4 of the two rules in the
walk through the log, 27 of `s3_2_states`, 30 of `s3_2_judge`, 23 of `s3_2_chain`. **16 older ones are anchored
again**, of S3.1's judge: their lines moved into the function.

As a look of mine and not the tool's verdict: each of the 102 applied in a scratch copy, three test files run there
— 102 failed them, each with every test of those files run (89 at the first look).

**The tool's run of the 102** follows this section's commit and is reported in the section after it. At eight at a
time and about 24 minutes a round it is 13 rounds: over five hours. The other 1,817 the tool has judged before, as
they stand, on earlier trees.

The twin has no mutants in the list. What stands for its part is that every outcome above is a run through it.

### For the board, when the owner says

The card holds `s3a.bit` (crc32 `7ef4c63f`). 19 runs, about 2 hours 20 minutes. Before anything is sent: a rehearsal
of storing (a twin run of the first share stored in a scratch copy as `evidence/<dir>/run00`, the audit's counts
raised there, the whole suite), and a precheck. Then:

- `python3 -B host/s3_2_chain.py --dir evidence/s3_2_17A6_<date> --go --max-new 1` — the first run; stored, the
  audit's four counts raised by one (242, 236, 196 and 240 now), the whole suite, committed as it stands; then read
  and reported;
- on the owner's word of its own, the same without `--max-new`: the other eighteen, each after a reset the chain
  makes itself; it stops at the first run that does not pass. The counts are raised by what was stored, the whole
  suite run, and all of it committed before the closing is read.

The chain's `--dir` without `--go` says where it stands and touches no serial port. What may come out is section
26's list of eleven.

## 29. The external review of S3.2's host side, and what was changed for it (2026-11-30; nothing on a board)

A review of `38512cf` came from the owner the same day: four points, all called low and none a hindrance. Each was
tried against the source. **All four hold**, and each is changed.

1. **`s3_2_chain.close` did not ask whether a run has a bit of no class.** Through the chain it cannot be given one:
   the judge fails such a run and the chain halts at it. Called by itself with such runs it gave no problem and named
   the outcome "2: no bit changed at any capture" — seen as the reviewer said. It asks now, and says so as a problem,
   which halts the chain.
2. **`s3_2_states.shares` raised `AttributeError` for a design that is no record** (nothing, `true`, a list), where
   section 21 had made every reading of the design's record refuse with `ValueError` and nothing else. The judge and
   the chain took it before it got there; a caller of its own would not have. It refuses with `ValueError`.
3. **`s3_2_judge.py` with a file that is not there ended in a traceback** and returned 1. So did the commands of
   S3.1's two judges. All three say that the result cannot be read and return 2. (The judges of the steps before
   S3.1 do the same thing and are left as they are.)
4. **A line of the tests that did nothing**, left from writing them. Taken out.

Tests: 1,376 still (the cases added are in tests that were there). Mutants: 1,924 in the list, none stale; **five are
new** — the closing with a bit of no class, the shares of a design that is no record, the three commands. As a look
of mine and not the tool's verdict: each of the five applied in a scratch copy fails the step's test file.

The tool's run of section 28's 102 was begun on `38512cf` before this review came, and its copies of the tree were
made before anything here was changed. It and the run of these five, on this section's commit, are reported together
in the section after this one.

## 30. The tool's runs of the mutants of sections 28 and 29 (2026-11-30; host side, nothing on a board)

Both in the tool's own copies, with `SELFMAP_NO_BOARD=1`, each on its section's commit with nothing changed or new in
the tree, the mutants given to the tool by name as in section 20 (the first line of each record names them).

| the mutants | on | unmutated | judged | killed | took | the record |
|---|---|---|---|---|---|---|
| the 102 of section 28: 86 new, 16 of S3.1's second judge whose lines moved into `the_log` | `38512cf` | 1,376 OK (4 skipped) | 102 | **102** | 5 h 25 min | `evidence/host_checks/mutants_2026-11-30_s3_2.txt` |
| the 5 of section 29 | `8830cb8` | 1,376 OK (4 skipped) | 5 | **5** | 45 min | `evidence/host_checks/mutants_2026-11-30_s3_2_review.txt` |

None survived; every one was killed with all the tests of its tree run; the copies restored and passing after each.

The first ran eight at a time. The review of section 29 came while it ran: the tree was changed for it only after
the tool had made its eight copies, and for about half an hour the whole suite and a quick look at the five ran on
this machine beside it. The second ran five at a time, alone. While the second ran, the record of the first — made,
not yet committed — was kept outside the tree, so that the tree it ran on was the commit and nothing else.

**Not run**: the other 1,817 of the list's 1,924. The tool has judged every one of them before, as they stand, on an
earlier tree. They are run with the complete set before S4.

**Where S3.2 stands.** Proposed (section 26), agreed (section 27), built on the host (section 28), reviewed and
changed for the review (section 29); every mutant the tool had not judged, judged. Nothing of it has been on a
board: the board stands as S3.1's second run left it. For the board, section 28's order, on the owner's two words:
the first run alone, and the other eighteen on a word of their own.

## 31. S3.2 on the board, the first run (2026-11-30): PASS; share 0, no bit of it changed at any capture

On the owner's word for the first run alone. Stored as it came (`b6417b4`) before anything of it was read:
`evidence/s3_2_17A6_2026-11-30/`.

**Before it.** The rehearsal of storing, in a scratch copy: the chain driven for one run of share 0 of the real
census on the pretend board, stored as `run00`, the audit's four counts raised, the whole suite — 1,376 tests, OK.
The precheck (`precheck_console.log`): the prompt `Zynq> `, the U-Boot of `17A6`, `s3a.bit` on the card with
`filesize=1fcc13`, a reset, `INT_STS` `a802000a` after it.

**The run**, 17:51:28 to 17:58:47 UTC, `host/s3_2_chain.py --dir … --go --max-new 1`; the chain returned 0.

| | |
|---|---|
| the share | 0 of 19: 72 reads, 216 addresses, `0x00000000` to `0x000002a3` |
| the result | 244,056 words (976,224 bytes), 508 records, status 1, no anomaly; return code 0; crc32 `a8a5068e`, the board's and the host's the same |
| the pull | 120 pieces; two (3 and 21) came short the first time (2,043 and 2,044 words of 2,048) and were pulled again, as the run script does |
| the design | ID `0x53334131`; the probes read `69` as loaded, then what was written — `00`, `ff`, `00` — before and after each capture and after the frames |
| the captures | six, each returned, each with the stop set and a write of PROBES before it; COUNTS as the list asks, to 6 loads and 6 pulses |
| the counter | ran before the stop and after it was taken away; stood in the 20 readings between, across each of the six captures |
| CTL0 | `0x00000501` in every record — the value of S2.2, which the chain holds the first run to |
| the reference frame | `0x00000b99` the same first and last, sha256 `0441772f…8de9` — as in S3.1's second run |
| bit 5 of `INT_STS` | never shown; `INT_STS` `50033004` at the end |
| **the finding** | **698,112 bits (216 frames of 101 words), every one the same in all seven readings: 0 changed, 0 candidates, 0 restless, 0 of no class** |

The verdict is PASS and the chain stands at "go on": next is run 1, share 1.

**What this shows.** The run as built goes through on the board: seven states, six captures, 504 reads of the share
and the result inside its area, in a little over seven minutes with the reset. In these 216 addresses nothing
follows the probes and nothing else moved either — not the counter's flip-flops, which hold another value at every
capture than as loaded, nor the design's counts.

**What it does not show.** Whether a capture stores anything anywhere: eighteen shares, 3,648 addresses, are not
read yet. A share with nothing in it is what most shares must be if the answer is yes, and what all are if it is no.

The audit's counts are 243, 237, 197 and 241 now. The other eighteen runs are on the owner's word of their own:
`host/s3_2_chain.py --dir evidence/s3_2_17A6_2026-11-30 --go`, about 2 hours 15 minutes; the counts raised by what
is stored, the whole suite, and all of it committed before the closing is read.

## 32. S3.2 on the board, the other eighteen runs and the closing (2026-11-30): eight candidates, all inverted, in one frame

On the owner's word for the other eighteen. Stored as they came (`aab08c9`) before the closing was read. One thing
was known before that commit: the suite's `tests/test_status_seen.py` lists every stored run with a status bit that
is neither an error nor usual, failed, and so named five of these runs; their names went into its list, and what the
bit was and where was read afterwards with the rest.

**The runs.** A precheck again, then 18:23:04 to 20:27:18 UTC, `host/s3_2_chain.py --dir … --go`: eighteen runs, a
reset before each, 2 hours 4 minutes; the chain returned 0 and wrote `candidates.json`. All nineteen: PASS, no
problem, no anomaly, six captures each returned, the probes as written before and after each, the stopped counter
standing across each, CTL0 `0x00000501`, the reference frame the same first and last, the board's checksum of every
result the host's. The table of the runs is in `evidence/s3_2_17A6_2026-11-30/RESULT.md`.

**The closing: outcome 1 of section 26's eleven, and outcome 8 with it.**

| class | bits | where |
|---|---|---|
| candidates, direct | 0 | |
| **candidates, inverted** | **8** | **`0x00000d1f`: word 55 bits 3, 6, 22, 28; word 56 bits 1, 9, 19, 26** (run 4) |
| restless | 6 | `0x00400a1f` word 91 bits 4, 29 and word 92 bit 2 (run 12); `0x00400b9f` word 83 bits 4, 29 and word 84 bit 2 (run 13) |
| changed, the same at every capture | 141 | 41 in `0x0040099f`, `0x00400a1f`, `0x00400a9f`, `0x00400b9f`, `0x00400c1f` (runs 12, 13); 100 in `0x00001b9c`, `0x00001b9d` (run 9) and `0x00401b9c`, `0x00401b9d` (run 18) |
| of no class | **0** | |
| untouched | 12,488,293 | |

All 3,864 addresses read; 12,488,448 bits, each in one class. **The criterion said beforehand — exactly eight
candidates, no bit of no class — is met.**

What is read off besides, as section 26 said it would be:

- **As loaded**, the eight read 0, 1, 0, 1, 1, 0, 1, 0 in the order of the table — in their inverted sense four
  ones and four zeroes, as `69` has. What was expected if the state lies in the cell of the initial value.
- **Something changed at all**: 155 bits in ten frames. This is the device's own word that a capture took place.

**The restless six are the design's two counts.** Twice the same three bits eight words apart, with the readings
`1010101`, `1100110`, `1111000` over the seven states: inverted, the numbers 0 to 6. The count of loads and the
count of pulses are each s at the capture of state s. Section 21's first rule — PROBES written before every capture
— is why the count of loads is here and not among the candidates: written once a level, its lowest bit would have
been a ninth that follows.

**The 41** are what the design's other flip-flops show that hold the same at all six captures and not their
initial value. Their number is of these runs: a flip-flop that holds at the captures what it holds as loaded reads
untouched.

**The 100 are not explained by the design's record**: one bit every four words in two frames next to each other,
the same in both halves, each 0 as loaded and 1 after every capture. Recorded where they are. (A guess from general
knowledge, marked, in no program: storage of the part's 100 pins, 50 a half. Nothing rests on it, and this step does
not ask.)

**Where flip-flops show.** Every frame with one of the eight, the six or the 41 has `1f` as the lowest seven bits
of its address — six frames in six columns; S2 found LUT RAM at `20` to `23` there. Held afterwards against S2
(point 7 of section 26; it chose nothing here): the probes' slice is in row 77, whose LUT RAM S2.5 found in words 55
and 56, and in the column of sites whose LUT RAM lies in `…0d20` to `…0d23`; the eight are in words 55 and 56 of
`0x00000d1f`. No candidate is a bit of a LUT RAM.

**Bit 5 of `INT_STS`** (outcome 8): after 48 records in five runs, and after no other — every read that delivers
one of the ten frames, in each of the six states with a capture behind it, never as loaded. Cleared alone each
time. Again exactly where the content read is not what was loaded.

**Stored and held**: `RESULT.md`, `candidates.json`, `chain.json`, `status_seen.json` beside the runs;
`tests/test_board_evidence.py` assesses the chain again from the raw results and holds it to all of the above
(1,377 tests now). The audit's counts are 261, 255, 215 and 259. No program was changed; no mutant is new.

**Not shown**: which candidate is which probe; that flip-flops at other sites show at the same place of their own
column and row; what the 100 are; anything of block types 1 and 2. Nothing was graded.

**Next, on the owner's word**: the proposal of S3.3 — which of the eight is which probe, with the probes one at a
time and the reads cut down to the frame found.

## 33. S3.3 — which of the eight is which probe (proposal, 2026-12-01; not yet agreed)

The owner, on 2026-12-01: begin the proposal of S3.3. This is it. Nothing of it is built. The points for the owner
are at the end, each with a recommendation.

Every number below about the image was checked against `prober/sm.h` at `4b58a59`; the numbers of the list and of
the result were computed with the programs as they are (`s2_3_states.result_words`, `s2_3_states.candidate_reads`
on S3.2's `candidates.json`, `s3_2_states.held_to_the_rules` on the list written out by hand) — a trial at the
prompt, not yet a program.

### The question

S3.2 found eight bits that follow the probes, in one frame, and could not say which is which: every probe held the
same at every capture. S3.3 asks:

- which of the eight places follows which probe;
- does each place follow its own probe alone, whatever the other seven hold.

Its output is the description section 5 names: for the one slice, probe by probe, the place in configuration
memory where its captured state reads, and in which sense.

### What a run does

**One run.** The image as it is (stage 9; `18cd254d…5557`), the design `s3a` as built (`bd18bf9a…1ddc`), on the card
since 2026-11-30. Nothing is stored on the card for this step.

The list of reads is one read: `0x00000d1e`, three frames — the read of S3.2's lists that delivers `0x00000d1f`,
taken from the census and from S3.2's `candidates.json` as S2.3's singles took theirs from S2.2's
(`candidate_reads`). Three frames, 9,696 bits, eight of them S3.2's.

The list of accesses is of 53 states:

| states | the probes | what they are | captures |
|---|---|---|---|
| 0 | `69`, not written | as loaded | none |
| 1, 2 | `00` | all zero | one each |
| 3 to 14 | `aa`, `55`, `cc`, `33`, `f0`, `0f` | code 0 and its complement, code 1, code 2: in code j probe k holds bit j of k | one each, every word twice |
| 15 to 30 | `01`, `02`, `04`, `08`, `10`, `20`, `40`, `80` | one alone: probe k one, the other seven zero | one each, every word twice |
| 31 to 46 | `fe`, `fd`, `fb`, `f7`, `ef`, `df`, `bf`, `7f` | zero alone: probe k zero, the other seven one | one each, every word twice |
| 47, 48 | `ff` | all one | one each |
| 49, 50 | `69` | the initial values, written back | one each |
| 51, 52 | `00` | all zero | one each |

So the three frames are read 53 times: once as loaded and after each of 52 captures, every word of the probes
captured twice in a row.

The accesses of a state are S3.2's, entry for entry, which the board has run nineteen times: PROBES written and
held to what was written, the stopped counter read, CAPTURE written, PROBES held again, the counter, COUNTS held to
s loads and s pulses in state s, the frames, PROBES held again, the counter. Both rules of section 21 are kept and
the list is held to them by the function S3.2's is (`held_to_the_rules`): PROBES is written before every capture,
also the second of a word; the last read before a capture is of the stopped counter. The counter is stopped in
state 0 and stays stopped to the end.

What each group is for:

- **The codes and their complements.** Three bits name a probe. A place's readings in the three codes are a number
  from 0 to 7 (or its opposite, for an inverted place); the complements show that the place follows and does not
  merely stand.
- **One alone, and zero alone.** Each probe told from the other seven by itself, against both backgrounds. A second
  and a third answer to "which", neither using the codes; and what shows that a place depends on its own probe and
  on no other.
- **All zero, all one, all zero.** S3.2's levels once more, in this run: the eight by S3.2's own rule, on a design
  loaded afresh. S3.2 saw them in one run of its nineteen.
- **The initial values written back.** A capture while every probe holds what it was loaded with. If the state
  lies in the cell of the initial value, the three frames then read as loaded, word for word. (And S3.2 saw bit 5
  of `INT_STS` exactly after reads of content that was not as loaded: here is a read after a capture whose content
  should be. Recorded; nothing rests on it.)

The numbers, by the trial: 587 entries (a list holds 32,768), 482 accesses in the log, 53 states (the stage takes
80), a result of 28,404 words — 113,616 bytes of the area's 1,048,576. S3.1's capture run, with a result of 18,000
bytes, took 50 seconds; **this one should take under two minutes.**

The design's two counts are s at the capture of state s. With every word captured twice, every bit of them that
changes at all differs between the two captures of some word — bit 0 between the two of every word; a bit j above
it is first set at the count 2^j, an even count and so the second capture of a word, and was clear at the first —
and so is restless by the rule. They do not lie in the frames read here; said because the rule should hold for the
list and not by where the list is read.

### What is made of it

The run is judged as a run of S3.2 was: the design from its own side, the lists the step's, CTL0 the same before
and after and the word S3.2's chain closed with, no error bit, the reference frame `0xb99` the same first and last.

Then every bit of the three frames has 53 readings: `L` as loaded and `c1` to `c52`. Each bit is exactly one of:

| class | the rule |
|---|---|
| untouched | `c1` to `c52` all equal `L` |
| changed, and the same at every capture | `c1` to `c52` equal, and not `L` |
| restless | the two captures of one word differ in it |
| **follows probe k** — direct, or inverted | not restless, and at every one of the 52 captures it reads what probe k held then — or at every one the opposite |
| none of these | |

A bit can follow one probe at most: over the 52 captures the eight probes hold eight different series, none the
opposite of another and none constant. A test holds the list to that.

**The criterion, said beforehand:**

1. exactly eight bits follow a probe, one for each of the eight probes; no bit of the three frames is of no class;
2. the eight places are the eight of S3.2's `candidates.json`, each in the sense S3.2 found;
3. as loaded, each of the eight reads — in its own sense — the initial value of the probe it follows, by the
   design's record.

The classes are made from the raw words of the stored run and nothing else; S3.2's file is held against them
afterwards and chooses no bit.

**What S3.2 already says about the answer**, written here before the run. As loaded, taken inverted, the places
word 55 bits 3 and 22 and word 56 bits 9 and 26 held one, and word 55 bits 6 and 28 and word 56 bits 1 and 19 held
zero. The probes with initial value one are 0, 3, 5 and 6. So if point 3 holds, the first four places are the
probes 0, 3, 5, 6 in some order and the other four the probes 1, 2, 4, 7: 576 of the 40,320 ways of pairing them.
Which of the 576 is not known to anything written here.

Read off besides, and no criterion:

- the three answers to "which" — by the codes, by one alone, by zero alone — each by itself, so that a run that
  fails says where;
- whether the frames read as loaded at the captures of states 49 and 50 (they must, if the criterion holds and no
  bit is of the class "changed");
- where bit 5 showed.

**The description**: `ff_map.json`, beside the run, in a schema of our own (`ff_map_v1`, in `schemas/`, as
`ram_map_v1` and `srl_map_v1`): for the site as the design's record names it, each probe with the name the build's
record gives its position, the frame address, the word, the bit, the sense, and what it read as loaded. Labelled as
S3.2's file is. It says nothing of any other site.

### What may come out, said beforehand

1. **The criterion is met.** The table of the slice is written. Next, on the owner's word, the proposal of S3.4 —
   or the close of S3; section 5 left S3.4's breadth open and the README calls S3 not mandatory.
2. **A place of S3.2's follows no one probe**: it follows the levels and not the mixed words — it depends on more
   than one probe, or on something that went with the levels. A finding, and the criterion not met; no table for
   that place.
3. **Two places follow one probe, and a probe has none.** Reported as found; the table is not whole. What next is
   the owner's.
4. **This run and S3.2 do not agree**: a bit follows here that S3.2 did not list, or a place of S3.2's is untouched
   here, or follows in the other sense. Nothing is run again by itself; both results are looked at before anything
   else.
5. **A place follows probe k and did not read k's initial value as loaded.** Either the state does not lie in the
   cell of the initial value, for that place, or the design's record of the initial values is not what was built.
   A finding; the pairing by the 52 captures stands by itself and is reported with it.
6. **A restless or a changed bit in the three frames.** S3.2 saw none there in six captures; listed, with its
   readings. Among the eight it is a stop.
7. **The design is disturbed**: after a capture, or after the frames, the probes do not read what was written, or
   the counter or the counts are not as the list says. The prober stops there. These are the first captures of
   words in which the probes differ from one another.
8. **Bit 5 of `INT_STS`**: recorded and cleared alone, as since S2.2. By what S3.2 saw I expect it after the read in
   every state with a capture behind it, and do not know for states 49 and 50. Nothing rests on it.
9. **An error bit, or PCFG_DONE gone**: the run ends there; nothing is run again by itself.
10. **The reference frame reads otherwise at the end**: a health stop, as in every stage.

### What is built for it

- `host/s3_3_states.py`: the 53 states and the list of accesses, from the design's record; the one read, from the
  census and S3.2's file. `host/s3_3_judge.py`: the run, the classes, the criterion, the table. A set `s3_3` for the
  run script. **No chain**: it is one run, made by the run script as S3.1's capture run was.
- The twin has what this needs, nearly: its map of places already says which source a place shows and in which
  sense, so the tests can make up places that are paired otherwise, two on one probe, one in the other sense, one
  that is no probe's. To be added: a made-up source that depends on two probes, for outcome 2.
- Tests for each outcome and each rule; mutants; the tool's run of the new ones; then the owner's review, and only
  then the board.
- **No new image and no new design**, unless a test finds that stage 9 cannot do this as it stands — in which case
  I come back before changing the prober.

### What S3.3 leaves alone

Any other site, row or column; a SLICEL site; the other kinds of flip-flop; the design's own flip-flops that S3.2
saw (the 41 and the six); the 100 bits the design's record does not explain; block types 1 and 2. Nothing is graded.

### For the owner

1. **The states**: the 53 of the table — as loaded; all zero; the three codes with their complements; one alone;
   zero alone; all one; the initial values; all zero — every word captured twice, PROBES written before every
   capture, the counter stopped throughout. *Recommended.* The least that would answer "which" is all zero and one
   alone, 21 states; it is the same one run either way, and the 32 more states are what makes the answer three
   answers that must agree.
2. **What is read: the one read with `0x00000d1f`, three frames.** *Recommended* — and it is less than section 5
   outlined ("where S3.2 found candidates and the rest of their columns"). Why less: S3.2 read every address of
   block type 0 through six captures, and a bit that held a probe's state would have followed the levels there;
   what the rest of the column could add is a bit that depends on probes *differing*, which nothing suggests and
   for which that column is no likelier a place than any other. The other way: a second run of the codes alone
   over the column's 36 frames (all 53 states over the column do not fit the result area: 308,244 words of
   262,144) — about four minutes of board time, and a second kind of run to build, test and review.
3. **One run, with the codes and the singles together.** *Recommended.* The other way is S2.3's: a run of codes, its
   answer committed, then a run of singles to confirm it. Here both answers are in one stored result, the
   criterion and the 576 are committed before it, and the judge is fixed before the board; a second run would add
   a second load of the design, which the levels in this run already are with respect to S3.2.
4. **The criterion**, its three points. *Recommended.*
5. **States 49 and 50, the initial values written back.** *Recommended*; two states, and the only captures in S3
   after which the three frames should read as loaded.
6. **The description**: `ff_map.json` in a schema of our own, the positions named as the build's record names them
   (Vivado's names, as point 4 of section 17 meant them to be used), one site and no rule beyond it. *Recommended.*
7. **How it is released**: one word for the one run — the rehearsal of storing, the precheck, the run, stored as it
   came and committed, then read and reported. *Recommended.*
8. **Nothing of S2's result, of the database, or of general knowledge chooses anything here; no grading in S3.3.**
   *Recommended.* Whether S3.4 is proposed afterwards or S3 is closed is asked when S3.3 is in.

If this is agreed, the next thing built is the host side: the states and the read, the judge with the table, the
set, the twin's one addition, tests and mutants; then its "as built" section here, the tool's run, the owner's
review, and only then, on the owner's word, the board.

## 34. Decisions on S3.3 (owner, 2026-12-01)

The owner: all eight points of section 33 as recommended; build the host side, and the owner reviews it when it is
done.

1. **The states**: the 53 of section 33's table, every word of the probes captured twice, PROBES written before
   every capture, the counter stopped throughout.
2. **What is read**: the one read that delivers `0x00000d1f`, three frames. Not the rest of the column.
3. **One run**, the codes and the singles together.
4. **The criterion**: exactly eight bits follow a probe, one for each probe, and no bit of no class; the eight
   places are S3.2's, each in the sense found there; as loaded each reads, in its sense, the initial value of the
   probe it follows.
5. **States 49 and 50**, the initial values written back, are in.
6. **The description**: `ff_map.json`, a schema of our own, the positions named as the build's record names them;
   one site and no rule beyond it.
7. **Released in one word**, for the one run.
8. **Nothing of S2's result, of the database or of general knowledge chooses anything; no grading in S3.3.**

## 35. S3.3 as built (2026-12-01; host side, nothing on a board yet)

Built as sections 33 and 34 say. No new image, no new design, nothing for the card. What follows is what there is,
where it differs from section 33, and what is not done yet.

### What there is

- **`host/s3_3_states.py`** — the states, the two lists and the plan. The words of the probes in the order they are
  captured (`captured`): all zero; code 0 and its complement, code 1, code 2 (`aa 55 cc 33 f0 0f`); probe k one
  alone, k = 0 to 7; probe k zero alone; all one; the initial values; all zero again — 26 words, each in two states
  that follow each other, after the state as loaded: **53 states, 52 captures**. The accesses of a state are S3.2's,
  entry for entry (a test holds the first three states to S3.2's list, which the board has run). The plan refuses a
  list that breaks S3.2's two rules (`s3_2_states.held_to_the_rules`) and states that do not tell the probes apart
  (`told_apart`: over the captures eight different series, none the opposite of another, none the same throughout).
  The read: `s2_3_states.candidate_reads` over the census and S3.2's `candidates.json`, which is first asked whether
  it is what S3.2's chain writes (`found_by_s3_2`: its name, its design, every place a place, none twice, its counts
  those of its places).
- **The numbers on the device**, from the plan: one read, `0x00000d1e`, three frames; 587 entries; 482 accesses in
  the log; the records begin at word 1,044; 57 records; a result of **28,404 words** (113,616 bytes). They are the
  numbers section 33 gave.
- **`host/s3_3_judge.py`** — the run. The stage's judge first (`s2_3_judge.judge`), then: the design from its own
  side by S3.1's walk of the log (`the_log`); both lists and the word of what may be written held to the plan; CTL0
  the same before and after **and the word S3.2's chain closed with**; the reference frame; then the classes of
  section 33 for every bit of every frame read (`sorted_word`), and the criterion.
- **The criterion as the judge holds it.** (1) As many bits follow a probe as there are probes, one for each, and no
  bit is of no class. (2) The places that follow are S3.2's places, each in S3.2's sense. (3) As loaded, each reads
  in its sense the initial value of the probe it follows. Each point failing is said by itself, with the place. The
  verdict has the table — probe, cell, position, initial value, frame address, word, bit, sense, reading as loaded —
  only where the criterion is met.
- **Read off, no criterion** (in the verdict): for each of S3.2's places and each bit that follows, what it says of
  "which probe" by the codes alone, by one alone and by zero alone (`answers`), from the first capture of each word;
  how many bits differ from the reading as loaded after the captures at the initial values; after the reads of
  which states bit 5 showed.
- **The description**: `s3_3_judge.py <result.bin> --map <file>` writes `ff_map.json` of a run that passed, and of
  no other, to a file that must not exist yet. Its form is `schemas/ff_map_v1.schema.json`: the design, the site and
  the primitive as the design's record names them, the run it is from (the result's hash, states, captures, frames
  read, CTL0), and an entry for each probe. Labelled as S3.2's file is, with the same note.
- **The set `s3_3`** in the run script: S3.2's set word for word (a test holds it so), both lists made at run time
  from the design, the census, S3.2's `candidates.json` and, for CTL0, S3.2's `chain.json`. It is one run and takes
  no `--share`. There is no chain.
- **The twin**: one more made-up flip-flop for its map of places, number 80, which holds one where probes 0 and 1
  both do. It is what outcome 2 needs: a place that follows the levels, as S3.2 would have seen it, and no one
  probe. Nothing else of the twin changed; the image is the same.

### Where it differs from section 33, and what was decided in building

1. **Point 2 of the criterion also holds each place's reading as loaded to what S3.2 read there.** Section 33 said
   "each in the sense S3.2 found". Both runs load the same design afresh; a place that reads otherwise as loaded is
   this run and S3.2 not agreeing (outcome 4), and is said so.
2. **S3.2's two files are read as they are stored; they are not made again from S3.2's nineteen stored results at
   run time**, as S2.5's part 2 did with part 1. There, part 1 said whose memory a place was and part 2 could not
   test it. Here nothing the file says can make a run pass that its own readings would not: the file says which
   frames to read, and after the classes are made it is held against them — a file with other places fails point 2.
   That the stored files are what the stored runs give is held by `tests/test_board_evidence.py`, in the suite.
3. **The pairing rests on `told_apart` as a rule of the plan**, refused where it does not hold, and not on a test
   alone as section 33 put it.
4. **A place of S3.2's that the run did not read** — in a frame not delivered, or beyond a frame's last word — is
   said to be "not read", and fails point 2.
5. **The three answers are reported for every place of S3.2's whatever its class**, so that a place that follows
   nothing still says what each group of words made of it.
6. **Not changed, and still as section 21 left it**: the stage's judge ends in a traceback on a census that is no
   census (`s2_2_shares.layout`). The run script records a judge's error since section 22; nothing here adds to
   either.

### Tests

`tests/test_s3_3_host.py`, 38 tests, on the made-up device of the stage-8 tests with the probes in two frames of one
read, three of them inverted:

- the states, the list state by state, S3.2's two rules, `told_apart` and six sets of states it refuses; the read
  on the device and what section 33 wrote down beforehand (the four places that can only be probes 0, 3, 5, 6);
  eighteen forms of a file that is not S3.2's; what has no plan; CTL0 from S3.2's chain and ten things that are no
  such chain; the set and the judge's numbers; the run script's dry run;
- the classes: every probe, both senses, both readings as loaded; what follows nothing; 6,400 made-up bits each in
  exactly one class; the three answers, also where they contradict each other;
- the run on the pretend board: the table and the description (held to the schema); judged again from its raw
  words; the command; and **every outcome of section 33** — a place that follows two probes together (2), two
  places on one probe (3), a bit S3.2 did not list, a place untouched, another sense, another reading as loaded, a
  place more or beyond the frame (4), a place that did not read its probe's initial value (5), restless and changed
  bits in the frames and a restless place (6), a capture that disturbs the design (7), bit 5 by state (8), an error
  bit (9), the reference frame (10) — and: seven places that agree with an S3.2 that found seven; a bit of no class
  that is no place; a device on which no capture takes, or only the first; CTL0 another, or not that of S3.2.

The suite has 1,415 tests.

### Mutants

123 new, the list 2,047, none stale by the tool's rule: 49 of the states, 68 of the judge, 6 of the run script.
Every name has `s3.3` in it and no older name has.

**Screened, which is not the tool's verdict**: each applied in a scratch copy made as the tool makes its own, the
new test file alone run on it — 123 killed. The first screen left three: two ended with no test run, because a test
class worked out the states' words when the file was loaded (moved into `setUp`: the same fault as section 14's F6,
in a new place); one survived, a word other than `--map` taken for it (the test now asks for the usage text).

**The tool's run of these 123 is not made yet.** By S3.2's 102 in 5 hours 25 minutes it is about six and a half
hours at 8 jobs. It is started after this section is committed; its record goes into `evidence/host_checks/` and a
section here. The other 1,924 are run before S4 (`docs/s2_plan.md`, sections 35 and 55).

### On the board, when the owner says so

Not before the tool's run and the owner's review. Then, on one word: the rehearsal of storing in a scratch copy;
the precheck (`s3a.bit` on the card, `filesize=1fcc13`); `host/s1a_run.py --stage s3_3 --go --out
evidence/s3_3_17A6_<date>/run`; the audit's four counts each raised by one; the suite; the run committed as it
came; then read, and `host/s3_3_judge.py <result.bin> --map <dir>/ff_map.json` if it passed.

## 36. Review of S3.3's host side (2026-12-01): four small faults, and what lay under the first

An external review of sections 33 to 35 and of commit `2420366`, given by the owner. It names four things, all of
them small. Each was reproduced against the source before anything was changed; all four are as the review says.
None could have made the run of S3.3 pass wrongly as the programs stood: the first three need states or files the
plan does not make. Under the first lay something the review did not name, and that is corrected with it.

### What was found, and what was done

1. **`captured_words` took states that capture nothing.** Given the state as loaded alone it returned no words and
   said nothing; `sorted_word` handed no words ends in an `IndexError`. (S3.2's `levels_of` refuses the same
   states.) The plan cannot make such states — `told_apart` refuses them first. It now refuses them itself: "no word
   of the probes is captured".

   **Under it: a run could pass with its criterion not met.** The verdict is PASS where no problem is written, and
   the criterion writes its problems point by point where it is asked. With no words the judge passed over the whole
   finding, asked the criterion nothing, and wrote no problem: a run that went through was PASS with
   `criterion.met` false and no table. (`the_map` asks for `met` by itself and would have written no description of
   it.) The verdict no longer rests on every path to the criterion writing a problem of its own: a run whose
   criterion is not met and of which nothing else is said fails of that — "the criterion is not met, and nothing
   above says why: the run shows nothing".
2. **`found_by_s3_2` took two things that are not what S3.2's chain writes.**
   - A count that is `true`: in a file of one place, `"candidates": true` and a frame's count `true` were taken,
     `True` being equal to 1 (and `1.0` likewise). The same function already refused `true` for a word, a bit and a
     reading as loaded. The counts must now be numbers: "its counts are not numbers".
   - A design without a name: where the file named no design and the design given had no name, nothing was equal to
     nothing and the file was taken for that design's. A design whose name is no text is now of no file.

   Neither changed what is read on the device: the file names the frames to read and is held against the run's own
   classes afterwards (section 35, point 2).
3. **`answers` made a number of the codes that were there.** With states that lack one of the three codes, a bit
   that follows probe 5 said `by_the_codes: 1`. The number is now made only where every code of it is among the
   states; else there is none. The three answers are read off and are no part of the criterion (section 33), and
   the plan's 53 states hold all three codes.
4. **`README.md` was behind.** It gave 1,377 tests (the count before S3.3's 38 were added), lacked a comma in the
   line on S3.2, gave its status for 2026-11-27 and counted two PL designs where `pl/` has held three since
   2026-11-29. All four are corrected. No test holds the README's count of tests to the suite; it is corrected by
   hand, as before.

### Tests

`tests/test_s3_3_host.py` has 39 tests, the suite 1,416. One test is new (no run passes whose criterion is not met:
the judge is given a `captured_words` that returns no words, as the old one did, and the run fails of that alone;
runs that fail of something else are not told it over), three are longer: the state as loaded alone; a design
without a name, in four forms, and counts that are `true`, `1.0` or missing; states that lack each of the three
codes in turn, for every probe, and states with no code at all.

The tests were written first and run against the programs as they stood: these four failed and the other 35
passed. Then the programs were changed, and all 39 pass.

### Mutants

Eight new, each with `s3.3 review` in its name: three of the judge, five of the states. The list has 2,055, none
stale by the tool's rule; 131 have `s3.3` in their name. The five older mutants anchored on the lines changed here
still have their anchors once each.

**None of the eight has been run, by the tool or in a screen**, and the tool has not judged the other 123 either.
What stands in their place for now is the order of the work above: each of the eight undoes one of the changes, or
part of one, and the tests that were seen to fail before the changes are the tests that should kill them. That is
an expectation and no verdict.

Section 35 said the tool's run would be started after it was committed, and gave it six and a half hours. It was
started on 2026-12-01 at 10:22 UTC with four jobs, on a machine on which another program was training on 16 of 20
cores. The unmutated suite passed (1,415 tests) in 40 minutes; each four mutants then took about an hour, which
makes about thirty hours for the 123. It was stopped by hand at 13:13 UTC, on the owner's word, with 8 of 123
judged (all killed): the two programs most of the 123 change were about to be changed by this review, and the
machine is in use. Its record is of the programs as they were and is not stored as evidence.

**The tool's run of the 131 is still to be made**, when the owner says the machine is free for it; its record goes
into `evidence/host_checks/` and a section here. The other 1,924 are run before S4, as before.

### What is left as it is

- `sorted_word` still cannot be handed no words; `captured_words`, which alone makes them, gives none now.
- The judge of the stage still ends in a traceback on a census that is no census (section 35, point 6).

### On the board, when the owner says so

As section 35 says, and not before the tool's run of the 131.

## 37. How the tool judges a mutant: the tests nearest to it first (owner, 2026-12-01)

Until now the tool ran the whole suite for every mutant: about 25 mutants an hour at eight jobs on a free machine,
six and a half hours for S3.3's, some four days for the list. A second external review, given by the owner, asked
whether that is worth what it costs. The owner asked what I made of it; I answered, proposed the change below, and
the owner agreed to it — and added three smaller points of the reviewer's, to be taken or not.

### What the review said, held against this project's own record

- *A mutant is killed if one test fails; running the other 1,400 tells nothing more of it.* So it is, and the tool
  did run them all.
- *What the mutants found, the quick looks found.* So the record says: S3.2's 13 of 102 (section 28) were left alive
  by "the first look", against the step's own test file; so were S3.3's three (section 35). Section 35 of
  `docs/s2_plan.md` had already set down that the complete set, run again over mutants once killed, ended "none
  survived" ten times over.
- *Faults of the programs were found by review.* Also in that section: "No mutant finds a check that was never
  written." Section 36 here is the latest case.
- *Stop at the first failure (`unittest -f`).* **Not taken.** The tool calls a mutant BROKEN where fewer tests ran
  than without it: the mutant kept tests from running and nothing judged it. That rule found real faults — a class
  that left the count in S2.3 (`docs/s2_plan.md`, section 33), two test classes that could not be loaded in S3.3's
  first screen. A run that stops at the first failure has run fewer tests always, and the rule would say nothing.
  One test file takes seconds and needs no such thing.
- *The 1,924 need not be run before S4, their files being unchanged.* **Not taken.** It is the owner's rule
  (`docs/s2_plan.md`, section 35, point 4) and its reason stands: what a wrong write does, it does before anything
  is graded. Nor are the files unchanged — the run script is changed with every step, and tests are. What is asked
  is whether the tests as they now are still kill them. With the change below that costs hours and not days, and
  the rule is kept as it is.

### What is changed

`tests/mutants.py`:

1. **A mutant is given the tests nearest to it first, and alone** — the test files a rule names for it (`NEAREST`).
   They are run without stopping at a failure.
2. **Killed, as before, only with the count held**: the nearest tests failed *and* as many ran as run without the
   mutant. That number is counted in the run itself — each set of nearest tests is run once on the unmutated copy
   and must pass there, or nothing is started — and is written nowhere.
3. **What the nearest tests let live is given the whole suite**, and judged by it exactly as before. Only the whole
   suite calls a mutant SURVIVED.
4. **Nearest tests that did not all run are BROKEN at once** — another count, or no result — and that mutant is not
   taken to the whole suite: no later run makes those tests have judged it. (The reviewer's first point.)
5. **The unmutated tree is given the whole suite once at the start, and every scratch copy once at the end**, as
   before.

A rule is: what the mutant's name contains; the file it changes, or any; the test files — one or several. The first
rule that fits is taken. So the mutants of a step that lie in a file many steps share (the run script) go to that
step's tests by their name. (The reviewer's second point.) A mutant no rule fits is given the whole suite at once, as
before. **A rule that names the wrong tests costs time and nothing else**: what they let live is given the whole
suite all the same.

One rule is written now: a name with `s3.3` in it, `tests/test_s3_3_host.py` — S3.3's 131, in three files. The rules
for the other 1,924 are to be written, and their rate measured, before the complete set is run for S4.

`SM_MUTANT_WHOLE=1` runs the whole suite for every mutant, as it was.

### What the two ways say of one mutant

- KILLED by its nearest tests is KILLED by the whole suite: the same tests fail there.
- SURVIVED is said by the whole suite in both.
- They differ in one case. A mutant that fails its nearest tests, all of them run, *and* keeps tests of some other
  file from running was BROKEN by the old way and is KILLED by the new. (The reviewer's third point.) The new is
  the better word for it: tests ran with it in, all that run without it in those files, and one failed.

### Found in passing

Where one test ran, unittest writes "Ran 1 test", and the tool read that as none run. The whole suite never says so.
A test file that cannot be loaded does — it is one test that ends in an error — and such files are now run alone:
the mutant was BROKEN either way, with a count of 0 written where 1 was meant. Read rightly now, and held by a test.
The tool's first lines ("unmutated: …") are now written as they come; on 2026-12-01 a record stayed empty for an
hour for want of that.

### Tests

`tests/test_mutants_tool.py`, 26 tests (12 before); the suite 1,430.

- the rules: every file a rule names is there, every rule fits a mutant; S3.3's 131 go to its tests whatever file
  they change; the first rule that fits; a rule of one file;
- `judged`, with what the suites said given to it: killed by the nearest and the whole suite not asked; what they
  let live taken to the whole suite, each of its three verdicts; six ways the nearest tests did not all run, each
  BROKEN with no other run asked; a mutant with no rule;
- **the tool itself, from its command to its last line, on a made-up tree** of one source file and three test files
  — the first test of the tool as a whole. Six mutants, one of each kind: killed by its nearest tests; let live by
  them and killed by the whole suite; tested by nothing and SURVIVED; one that keeps its nearest tests from loading,
  BROKEN; one with no rule; one whose anchor is gone. The copies as they were afterwards, and removed; which
  commands were run for mutants that their nearest tests kill (no whole suite for either); `SM_MUTANT_WHOLE`;
  nearest tests that do not pass unmutated, or name a file that is not there, end the run before any mutant;
- several test files read as one run: a file that ran nothing is not made up for by one that did.

The tool has no mutants in its own list (a mutant of the tool would be judged by the tool). In their place eight
faults were put into it by hand, one at a time, and the tool's tests run on each: every one failed them — killed
whatever the count; nearest tests that did not all run taken on to the whole suite; `SM_MUTANT_WHOLE` not heard; a
file that ran nothing made up for; nearest tests not asked to pass unmutated; the files named not what is run; not
the first rule; "Ran 1 test" read as none.

### Not yet

The tool's run of S3.3's 131, by the new way: next, and its time measured (section 38).

## 38. The mutants of S3.3, run by the tool (2026-12-01): 131 of 131 killed, in 24 minutes

`SELFMAP_NO_BOARD=1 SM_MUTANT_JOBS=2 python3 -B tests/mutants.py 's3.3'` on `6fa3e67`, the tree clean; the record is
`evidence/host_checks/mutants_2026-12-01_s3_3.txt`. It is the first run by the way of section 37.

- The unmutated tree: 1,430 tests, OK. The nearest tests unmutated (`tests/test_s3_3_host.py`): 39, OK.
- **131 judged, 131 killed, none survived, none BROKEN, none stale** — the 123 of section 35 and the 8 of section
  36. Every one was killed by its nearest tests, with all 39 of them run; **none was taken to the whole suite**.
- Both scratch copies restored: 1,430 tests, OK. Exit 0; no copy left behind.

That closes what sections 35 and 36 left open: the eight of the review are killed by the tests written for them,
which until now was an expectation.

### What it cost

Two jobs, on a machine on which another program was training on about 16 of its 20 cores:

| part | by the clock (UTC) | time |
|---|---|---|
| the unmutated tree, the whole suite | 14:52:45 to 15:28:55 | 36 min |
| the nearest tests, unmutated | to 15:29:15 | 20 s |
| **the 131 mutants** | 15:29:55 to 15:53:36 | **23 min 41 s** — about 22 s for each of two at a time |
| the two copies restored, the whole suite on each | 15:53:36 to 18:18:42 | about 19 min of running |

The machine slept from 16:02 to 18:08 by its clock, in the last part (the samples taken every 20 seconds stop and
begin again there, and its uptime went on by minutes only); the run went on where it was and nothing of it is
changed by that. The 3 hours 26 minutes from start to end are therefore not what the run cost: about 80 minutes
were, and 55 of them are the whole suite, at the start and at the end — a fixed cost that does not grow with the
number of mutants.

The same 131 by the old way: about six and a half hours at eight jobs on a free machine (section 35), and about
thirty hours at four jobs on this machine as it was today (section 36, measured over the first eight).

### What it does not show

- Nothing of the rate at which nearest tests let a mutant live: here it was none of 131, with tests written for
  these very mutants. The older steps' rules are not written; their rate is to be measured before the complete set
  is run for S4 (section 37).
- The other 1,924 were not run. They are due before S4, as before.

### On the board, when the owner says so

As section 35 says. What it asked for first is done: the tool's run, and one review (section 36).

## 39. S3.3 on the board (2026-12-01): PASS — each of the eight places is one probe's

On the owner's word of 2026-12-01 ("it may be pushed; check the device; it may go on the board"). Pushed
(`deff1e1`); a rehearsal of storing in a scratch copy (a run on the pretend board with what the run script itself is
told, the audit's counts raised, the whole suite: 1,430 OK); a precheck with one reset; then the one run, 19:42:45
to 19:44:13 UTC, 88 seconds. Stored as it came with the audit's four counts (262, 256, 216 and 260 now) and the
run's name among those that show bit 5, the suite 1,430 OK, committed (`36c5eeb`), and only then read. The record
is `evidence/s3_3_17A6_2026-12-01/` (`RESULT.md` there).

### What it found

**Outcome 1 of section 33.** The criterion is met in all three points:

1. Eight bits follow, one for each probe, and no bit of the three frames is of no class.
2. They are the eight places of S3.2, each in the same sense — inverted — and each read as loaded what it read
   then.
3. As loaded each read, in its sense, the initial value of the probe it follows.

| probe | position | word | bit |
|---|---|---|---|
| 0 | AFF | 55 | 3 |
| 1 | BFF | 55 | 28 |
| 2 | CFF | 56 | 1 |
| 3 | DFF | 56 | 26 |
| 4 | A5FF | 55 | 6 |
| 5 | B5FF | 55 | 22 |
| 6 | C5FF | 56 | 9 |
| 7 | D5FF | 56 | 19 |

All in frame `0x00000d1f`, all inverted. The other 9,688 bits of the three frames read the same in all 53 states:
none changed, none restless. The three answers read off for each place — by the codes, by one alone, by zero alone
— name the same probe for every place. Of the 576 pairings section 33 said S3.2 had left, it is the one with word
55 bits 3 and 22 and word 56 bits 9 and 26 for probes 0, 5, 6 and 3.

The description is `ff_map.json` beside the run, of the schema `ff_map_v1`.

### Read off, and no part of the criterion

- Along the frame the eight lie in the order AFF, A5FF, B5FF, BFF, CFF, C5FF, D5FF, DFF. No rule is made of it:
  it is one slice.
- At the two captures at which the probes held their initial values again (states 49 and 50) the three frames read
  as loaded, bit for bit.
- **Bit 5 of `INT_STS` showed after the read of every state in which the frame was not as loaded, and not after
  states 49 and 50** — where a capture had just been made, the 49th and the 50th of the run, and the frame read as
  loaded all the same. Section 33 (outcome 8) had said this was not known. The bit goes with what the frame holds
  when it is read, and not with a capture having been made. Cleared alone each time, it did not stay.
- From the design's side nothing moved: 52 captures, the probes as written before and after each, the counter
  standing across every one. These were the first captures of words in which the probes differ from one another.
- CTL0 `0x00000501` before and after; the reference frame the same first and last; no error bit.

### What it does not show

One slice, one kind of flip-flop (`FDRE`), one row and one column of sites. Nothing of any other site; nothing of
how a position's name relates to where its place lies; nothing of the 141 bits S3.2 found changed elsewhere, which
this run did not read. Nothing was graded: S3 is graded once, at its end (section 12).

### Tests

`tests/test_board_evidence.py` has one test more (the suite 1,431): the stored result judged again from its raw
words is the stored verdict; the lists sent are the plan's; the table probe by probe, against the design's record;
the description is what the programs give now and is of its schema; the design's side; where bit 5 showed; the run
whole, saved and pulled.

### For the owner

By section 33, outcome 1: **the proposal of S3.4 — more sites, other kinds of flip-flop, a second design — or the
close of S3.** Section 5 left S3.4's breadth open, and the README calls S3 not mandatory. Nothing of either is
begun.

## 40. Rules for the nearest tests of the older steps (2026-12-01): written, not yet run

Section 37 left the other 1,924 mutants with no rule: each would still be given the whole suite at once. The owner
said the rules may be written while S3.3 was on the board. They are written now (`NEAREST` in `tests/mutants.py`,
118 rules with S3.3's); **no mutant was run for them**.

### How they were made

- **From the tool's own records.** Every one of the 2,055 mutants is in a stored record
  (`evidence/host_checks/mutants_*.txt`), and a record names, for a mutant it killed, two of the tests that failed
  with it. A test's name leads to the file that holds it — where several files have a test of that name, to those
  of them that use the mutant's module.
- **A rule for each file and each beginning of a name** (`judge9:`, `run s2.3:`, `stage 4:`): 117 groups. For the
  prober's file there is besides a rule for the names with no such beginning.
- **By what a test file costs.** Each of the 59 test files was run once alone and timed (2,190 seconds together, on
  the machine as busy as it was today). A file is named in a rule where running it for the whole group costs less
  than the whole suite would for the mutants that only it is known to kill.
- `tests/test_evidence_audit.py` and `tests/test_board_evidence.py` are named in no rule: they judge every stored
  run again, take eight minutes together, and are near to nothing.
- Within a file the rule with the longer name stands first. One mutant is so taken by a rule other than that of
  its own beginning (`s8: quiet wait: …`, by the rule for `quiet wait:`): that costs at most time.

### What is known of them, and what is not

- By the records, 1,902 of the 1,924 have among their nearest tests one of the two tests named as having killed
  them. For the other 22 the records name only tests that are not worth running for their whole group; they will
  be let live by their nearest tests, or killed by a test of those files that the record did not name, and in the
  first case are given the whole suite as section 37 says.
- **How many the nearest tests let live is not known until the mutants are run.** The records are of the tests as
  they were when each record was made, and name two failing tests of what may have been hundreds.
- A wrong rule costs time and nothing else (section 37): no verdict rests on a rule.

### What the complete set should cost, as an estimate

Summed over the mutants, the nearest tests take about 71 hours of one job on the machine as it was today, against
about 1,170 hours for the whole suite each — a sixteenth. On a free machine at eight jobs I expect five to six
hours, against about four days by the old way. It is an estimate from times taken on a busy machine; the run
itself will say.

### Tests

`tests/test_mutants_tool.py`, 27 tests (the suite 1,432): every rule is the first to fit some mutant, so none is
hidden by the rules before it, and no two are of the same name and file; no rule names the two files that judge
the stored runs; a rule for every name is a rule of one file; today every mutant of the list has nearest tests.

### Not yet

The run of the 1,924, with the count of those their nearest tests let live. It is due before S4 as before
(`docs/s2_plan.md`, section 35), or sooner if the owner says the machine is free for it.

## 41. S3.4 — other sites, the other slice, other kinds of flip-flop (proposal, 2026-12-02; not yet agreed)

The owner, on 2026-12-01, after section 39 was reported: the next session proposes S3.4. This is it. Nothing of it is
built. The points for the owner are at the end, each with a recommendation; the first of them is whether to do S3.4 at
all or to close S3.

Every number below about the image was checked against `prober/sm.h` at `7a0f91c` (`PL_WRITABLE9`, `MAX9_STATES`,
`REC2_WORDS`, `RESULT_MAX_WORDS`); the sites against `pl/s2b/make_s2b.py`; S2.5's rule against `docs/s2_plan.md`,
section 53; S3.3's table against `evidence/s3_3_17A6_2026-12-01/ff_map.json`. The counts of states and records are
my reckoning at the prompt, not yet a trial with the programs.

### The question

S3.3 wrote the table of one slice: eight `FDRE` of `SLICE_X10Y77`, eight places in frame `0x00000d1f`, all inverted.
Section 39 said what it does not show. S3.4 asks it:

- **does the slice's table carry from site to site** — at the other SLICEM sites, in the other half of the device, in
  other columns of sites;
- **where do the flip-flops of the other kind of site lie** — a SLICEL site, of which this project has measured
  nothing, neither LUT nor flip-flop;
- **does the kind of flip-flop move its place or its sense** — `FDSE`, `FDCE` and `FDPE` beside `FDRE`.

Its output is a description for every probed site and, beside it, the rule the probed sites obey — or the statement
that they obey none — as S2.5 wrote `rule.json` for LUT RAM.

### What is already known, and what of it is used

| | from | what it says |
|---|---|---|
| LUT RAM at 110 SLICEM sites | S2.5 (`rule.json`) | the half by the row (0–49, 50–99); two words a row (2 r and 2 r + 1 up to row 24 of the half, 2 r + 1 and 2 r + 2 above); the column of 36 frames for each of the eleven columns of sites X10 to X42 — measured, and not one line (X10 and X12 off by six) |
| one slice of flip-flops | S3.3 (`ff_map.json`) | at X10 row 77: frame `0x00000d1f`, words 55 and 56, the eight positions at eight bits, all inverted; as loaded each reads its initial value |
| the two together | | S3.3's place obeys S2.5's rule in column (X10: column 26 of the census), half (row 77: the half without bit 22) and word (row 27 of the half: 55 and 56). The flip-flops lie in the frame before the four of the LUT RAM (minor `1f`; the RAM's are `20` to `23`) |

All of this is this project's own measurement. It is used for one thing only: the prediction of part 0, committed
before the design is on the card. It chooses no site and no read; part 1 searches the whole of block type 0 again.

### The design `s3b`

A fourth design, ours, built as `s2b` and `s3a` were (Vivado 2025.2; the build's record; the bitstream an opaque file
known by its hash), with its sites and initial values written by a script, as `make_s2b.py` writes `s2b`'s.

- **The SLICEM sites: `s2b`'s 110, and `SLICE_X10Y77`** — every site of the column X16 (rows 0 to 99) and one site in
  each of the ten other columns S2.5 probed, at row (7 + 37 i) mod 100; and S3.3's site, the next term of that rule.
  So every SLICEM probe is at a site whose LUT RAM S2.5 measured (or, for X10Y77, S3.3's flip-flops), and in a column
  of sites whose column of frames S2.5 measured.
- **The SLICEL sites: for each of the 111, the site of the next number of X at the same row** — `SLICE_X17Y0` to
  `SLICE_X17Y99`, `SLICE_X11Y7`, …, `SLICE_X43Y40`, `SLICE_X11Y77`. A rule of names, chosen so that the choice is not
  mine. That they are SLICEL sites, and exist, is asked of Vivado's model of the part as the SLICEM sites were
  (`pl/s2a/list_sites.tcl`): names only. If any is not a SLICEL site of Vivado's list, the build stops and I come back.
- **222 sites, eight flip-flops each: 1,776 probes**, each on a position of its own, by name as in `s3a`.
- **The kind, by site**: all eight of a site are of one kind — `FDRE`, `FDSE`, `FDCE`, `FDPE` in turn by the site's
  number (site s takes kind s mod 4), except `SLICE_X10Y77`, which stays eight `FDRE` as in S3.3. The set, reset,
  clear and preset inputs are tied to their inactive level; a kind is what the primitive and its attributes are, and
  nothing drives it. One kind to a site so that no two kinds have to share a slice's control inputs; whether Vivado
  takes even that I do not know beforehand, and if it refuses, the build stops and I come back.
- **The initial values**: each probe's by a rule from its number (`init_of`, the arithmetic of `s2b`, which is already
  in this project), not all alike in any site; `SLICE_X10Y77` keeps `69`.
- **The registers, on `s3a`'s eight offsets**, the writes on `0c` (stop), `10` (the probes) and `18` (capture) as in
  `s3a`, inside the image's bound `PL_WRITABLE9` (`04`, `0c`, `10`, `14`, `18`): **no new image**. A write of `10`
  names an operation in its data, done in the clock of the write at every site at once: a byte to every site's eight
  (bit k to position k); code j — probe p (= 8 s + k) takes bit j of p — or its complement; every probe its own
  initial value. **The design keeps no copy of what was written** — the fault section 21 found in `s3a` — so that
  nothing but the probes holds what the probes hold. What a read of `10` gives is made from the probes when it is
  read: over all sites, the AND and the OR of the eight; and a flag, set once and never cleared, if after an
  operation any probe did not hold what the operation named.
- **The build script** fails unless the 1,776 probes are each on their site and position, each of its site's kind;
  exactly one `CAPTUREE2`; no RAM, shift register, block RAM or pin. A bench under iverilog, with the models Vivado
  ships of the four kinds (point 9).

### The step in three parts, as S2.5 was cut

**Part 0 — the prediction, on the host alone, committed before the design goes onto the card.** For every SLICEM
probe: its frame (S2.5's column of frames for its X, the half by its row, minor `1f`), its word (S2.5's row rule) and
its bit and sense (S3.3's table by position, the same in both halves). For the SLICEL probes: one form only — the
column of frames of the SLICEM site of the X before it — and nothing of minor, word or bit. For the kinds: the same
place as `FDRE`; the sense is not predicted. It decides nothing; part 1 and part 2 score it, form by form.

**Part 1 — where: all of block type 0, S3.2's seven states.** The states of section 26 exactly — as loaded; then
`00`, `00`, `ff`, `ff`, `00`, `00` written to every site at once, a capture after each, PROBES written before every
capture, the counter stopped throughout — over the 3,864 addresses in S3.2's 19 shares. S3.2's classes and its rule
for them. **Criterion, said beforehand: exactly 1,776 candidates, and no bit of no class.** About two hours and twenty
minutes of board time: S3.2's 19 runs took two hours and eleven.

**Part 2 — which: the states of S3.3, widened, over the reads that deliver part 1's candidates.** Every word captured
twice, PROBES written before every capture, the counter stopped:

| states | what | count |
|---|---|---|
| 0 | as loaded | 1 |
| | all zero | 2 |
| | code 0 to code 10 and the complement of each — probe p holds bit j of p | 44 |
| | one alone, at every site at once: position k one, the other seven zero | 16 |
| | all one | 2 |
| | the initial values written back | 2 |
| | all zero | 2 |

69 states, inside the stage's 80. "Zero alone", which S3.3 had, is left out for room; the codes and their complements
name each of the 1,776 by itself, and "one alone" names its position a second way. By the prediction the candidates
lie in 13 frames of the SLICEM sites and as many again of the SLICEL sites at most, so 13 to 26 reads; with 69 states a
run holds 7 of them (483 records of 480 words and a header of about 3,800, of the area's 262,144): **2 to 4 runs, a
quarter to half an hour.** The plan is made from what part 1 finds, not from the prediction.

**Criterion, said beforehand:** every candidate of part 1 follows exactly one probe, through all 68 captures, as it
is or inverted; every probe has exactly one; the probe its codes name is at the position "one alone" names; as loaded
each reads, in its sense, its probe's initial value; no bit of the frames read is of no class. Restless and changed
bits elsewhere in those frames are listed, and among the candidates are a stop.

Read off, and no part of either criterion: the sense of each kind; whether the 1,776 are one table moved; how each
place stands to S2.5's rule; the order of the positions along a frame at every site; whether the frames read as
loaded at the captures of the initial values written back; where bit 5 showed — which by section 39 should be after
every read whose frame is not as loaded.

**The description** in a schema of our own, `ff_map_v2` (`ff_map_v1` with the site and the kind added to an entry),
and beside it the rule the probed sites obey, part by part, as `rule.json` was: measured where it was measured, "the
rule says" for no other site, and `one_rule` false if they obey none.

### What may come out, said beforehand

Part 1:

1. **1,776 candidates, nothing of no class.** Part 2 is run on the owner's word.
2. **Fewer than 1,776.** Some kind, or some kind of site, is not seen. Which, part 2 says over what was found; the
   rest is a finding.
3. **More than 1,776.** Something of the design holds what the probes hold. The design goes back to the bench, as
   section 26's outcome 5 said.
4. **The prediction misses** — a SLICEM site not where S2.5's rule and S3.3's table say, or the bottom half laid out
   otherwise than the top. Not a failure; the miss is stored as it was written and is the finding.
5. **A bit of no class; the design disturbed; an error bit or PCFG_DONE gone; the reference frame otherwise**: as in
   S3.2, the run ends or the chain stops, and nothing is run again by itself.
6. **The 100 bits** of S3.2 that the design's record did not explain (`…1b9c`, `…1b9d`): seen again, or other
   ones, or none, under a design with as few pins. Read off and recorded; no criterion and no stop.

Part 2:

7. **Every probe has its one place.** The descriptions and the rule are written.
8. **Codes and "one alone" disagree for a place, a probe has no place or two.** No entry for that site; the chain
   says which and stops.
9. **A kind lies elsewhere than `FDRE`, or in the other sense.** A finding; the table of that kind is written as it
   came.
10. **A place does not read its probe's initial value as loaded.** As S3.3's outcome 5: the pairing by the captures
    stands by itself and is reported with it.

### What has to be built

- `pl/s3b/`: the script that writes the sites, kinds and initial values; the design; its bench; the build, with the
  SLICEL names asked of Vivado; the record. The bitstream stored on the card, as `evidence/card_2026-11-30/` did.
- The host: part 0's prediction; part 1 as S3.2's states and chain with the design as a parameter; part 2's states,
  judge and chain; the two descriptions; the rule.
- The twin: 1,776 places a test chooses, a sense per place, the operations of the design's write, its flag.
- Tests for each outcome and rule; the mutants of what is new, run by the tool; a review; then the board on the
  owner's word. More than S3.3, of the size of S2.5.
- **No new image**, if the operations fit in a write of `10` as above. If a test finds stage 9 cannot do it, I come
  back before changing the prober.

### What S3.4 leaves alone

Latches; the flip-flops of I/O, block RAM and other tiles; where the bits lie that make a flip-flop one kind or
another (that is configuration, not captured state); the columns of sites below X10; SLICEL sites in columns that
have no SLICEM site; block types 1 and 2; the 100 bits beyond reading them off; another die.

### For the owner

1. **S3.4 or the close of S3.** *Recommended: S3.4.* The cost on the board is set by part 1, which reads all of block
   type 0 whatever the number of sites: one site or 222 is the same two hours and twenty minutes. A table of one
   slice says nothing of the next; S2.5 showed a rule can fail at the first column it is carried to. The other way:
   close S3 now, grade it once, and propose S4 — with one slice of `FDRE` as all S3 has to say.
2. **How far: the 111 SLICEM sites of `s2b` and S3.3, and the 111 SLICEL sites at the next X.** *Recommended.* Other
   ways: the SLICEM sites alone (the question of the SLICEL sites left open, and nothing saved on the board); or
   eleven single sites and their SLICEL neighbours, without the column X16 (fewer probes, and the row rule for flip-
   flops then rests on eleven points where it could rest on a hundred).
3. **Four kinds, by site.** *Recommended.* The other way: `FDRE` alone, and the kinds as a later question.
4. **No stored copy in the design; one operation a write; no new image.** *Recommended.*
5. **Part 0, the prediction, committed before the card**, from S2.5's rule and S3.3's table. *Recommended.*
6. **Part 1 as S3.2, whole block type 0, 19 runs.** *Recommended.* Reading only where part 0 points would be cheaper
   and would be no search; the SLICEL sites have no prediction to read by.
7. **Part 2: the 69 states** of the table, "zero alone" left out. *Recommended.*
8. **The criteria** of parts 1 and 2 as written above. *Recommended.*
9. **Documents**: those of section 12, point 10, and Vivado's simulation models of `FDSE`, `FDCE` and `FDPE`, for the
   bench. *Recommended* (needed only if point 3 is taken).
10. **How it is released**: the design onto the card, one word; part 1 as S3.2 was, the first run alone and then the
    other eighteen, two words; part 2, one word. *Recommended.*
11. **The 1,924 mutants of the older steps under the rules of section 40.** Due before S4. *Recommended: run them
    while the host side of S3.4 is under review and before its first board run* — the machine is otherwise idle
    then, and S3.4 leans on S3.2's chain and S2.5's machinery, whose tests they test. The other way: before S4, as
    the rule says.
12. **Grading**: none in S3.4. S3 is graded once at its close, on the owner's word (section 12, point 9), with what
    is held against the database said beforehand in a section of its own, as S2's section 57 did.

If this is agreed, the next thing built is the design: its script, sources, bench and build — the build is where
Vivado first says whether 222 sites of eight, in four kinds, can be placed — then the host side, the twin, tests and
mutants; then its "as built" section here, the tool's run, the owner's review, and only then, on the owner's word,
the board.

## 42. The proposal of S3.4 checked against the source, and what is added to it (2026-12-02; nothing built, nothing on a board)

The owner asked on 2026-12-02 for section 41 to be checked before anything is decided. It was held, number by number,
to the source at `bef2e49`; the reckonings it had marked as made "at the prompt" were made again with the programs
that exist (`s2_3_states.result_words`, `pl/s2b/make_s2b.py`, `pl/s2a/slicem_sites.txt`), reading only. Nothing was
built and no file but this one, the README and the proposal was changed. The owner, the same day: the additions
below are made. **Point 5 is an option and waits for the owner's word; the twelve points of section 41 are decided
in a section of their own, with these additions in them.**

### What holds

| section 41 says | held to | |
|---|---|---|
| the image's bound for writes is `04`, `0c`, `10`, `14`, `18`; a stage takes 80 states; a record is 480 words; the area holds 262,144 | `prober/sm.h` | as said |
| 110 sites of `s2b`, and `SLICE_X10Y77` the next term of its rule | `make_s2b.py`: (7 + 37 · 10) mod 100 = 77; the first of the ten other columns comes round again | as said; all 111 are in `slicem_sites.txt` |
| the site of the next X is a SLICEL site | `slicem_sites.txt` | none of the 111 is in the list of SLICEM sites. That each exists and is a SLICEL site is still Vivado's to say, as section 41 has it |
| 69 states, 7 reads a run | `result_words(69, 7, 626)` = 235,092 words; with 8 reads 268,212 | as said |
| no new image | `sm.h`, `sm_core.c`: what a read must give and what a write carries are both words of the host's list, whatever they are; the offsets are in the bound | as said, by reading. The trial with the twin comes with the host side |
| S3.3's place obeys S2.5's rule | `ff_map.json`, `rule.json` | as said: `0x00000d1f` is column 26, minor `1f`; row 77 gives words 55 and 56 |
| the codes name every probe | reckoned here: 11 bits for 1,776; over the table of states the 1,776 series are all different and none is the opposite of another | as said — and see point 4 |

### Two numbers corrected

- The header of a run of part 2 is **1,332 words**, not "about 3,800": 64, the fixed block of 16, and two words for
  each of 626 accesses (the prober's own one; ten in the state as loaded; nine in each of 68 states with a capture;
  three at the end — S3.3's list, entry for entry).
- Its records are **487**, not 483: 69 states of 7 reads, and the stage's four of its own.

Seven reads a run stands either way.

### What is added

**1. The read of `10` gives the parity too.** Section 41 has it give, by position, the AND and the OR over all
sites, and the flag. For most of part 2's states those two say nothing of any one probe:

- in code j and its complement, for j of 3 and above, a position holds bit j − 3 of its site's number: zero at some
  sites and one at others, at every position. The AND reads `00` and the OR `ff` whatever any single probe holds.
  That is 16 of the 22 code words, 32 of the 68 captures;
- the same where the probes hold their initial values, which differ from site to site: the two captures of the
  initial values written back, and the state as loaded — the one state in which no operation has been made and so
  the flag has nothing to say either.

The flag is set by what the probes hold after an operation. Nothing in section 41 looks at them again after the
capture or after the frames, where S3.2's and S3.3's lists do ("PROBES must read the same").

So the read gives, for each position, a third thing: **the parity of what the 222 sites hold there** — as `s2b`'s
CHECK register gave it for the memories (`docs/s2_plan.md`, section 46), where the state as loaded was held by it. The host knows it for every state from the
design's record. One probe changed, or any odd number at a position, then shows at every reading of every state:
before the capture, after it, after the frames. An even number of changes at one position is not shown by it; that
is said in the description of the step. Where the three and the flag lie in the word is the design's record's to
say.

**2. The numbers of the sites are fixed here**, because the kind of a site and the code of a probe both come from
them and section 41 did not say how the SLICEL sites are numbered:

- sites 0 to 109: `s2b`'s, in its order; site 110: `SLICE_X10Y77`;
- site 111 + s: the SLICEL site at the next X of site s. So site 221 is `SLICE_X11Y77`;
- probe p = 8 s + k, as said; the kind of site s is s mod 4 — 0 `FDRE`, 1 `FDSE`, 2 `FDCE`, 3 `FDPE` — but for
  site 110, which stays `FDRE`. Site 221 takes its kind by the rule: `FDSE`.

Numbered so, the SLICEM sites are 29 `FDRE`, 28 `FDSE`, 27 `FDCE`, 27 `FDPE` and the SLICEL sites 28, 28, 27, 28;
no SLICEL site is of the kind of the SLICEM site beside it. **Numbered in turn — 2 s the SLICEM site and 2 s + 1
its neighbour — every SLICEM site would be `FDRE` or `FDCE` and every SLICEL site `FDSE` or `FDPE`:** the kind
could not be told from the kind of site. That numbering is not used.

What stays tied together, and is said in the description: in the column X16 the kind is the row's remainder by
four (in X17 that remainder less one). A difference between kinds found in that column alone could be a period
of four rows. The ten other SLICEM sites stand against it in part: there the kind is the row's remainder plus one
(`SLICE_X12Y44` is `FDSE` at a row of remainder 0; in X16 the `FDSE` are at remainder 1), one site a column.

**3. No register in what the read of `10` is made from, and the build counts the flip-flops.** A register put
into the trees of the AND, the OR or the parity — by me for timing, or by the tools — would hold, at a capture of
all zero and of all one, what the probes hold: a candidate more in part 1, section 41's outcome 3. So:

- the three are made from the probes in the clock of the read and go nowhere but into the read data register, which
  the lists already keep the same at every capture (section 21); the flag is one flip-flop; what an operation
  carries is in the design for the clocks in which the probes take it and the flag is made, and is zero in every
  other — the bench counts those clocks and holds that none is a capture's, as `s3a`'s bench does for its register;
- **the build script fails unless the built design has exactly as many flip-flops as the source declares** — the
  1,776 probes and those of the register file and the front, by name in the record;
- if the trees do not meet the clock's constraint as built, the build stops and I come back; they are not cut with
  registers.

**4. `told_apart` is carried over**, asked of part 2's states themselves as S3.3's plan asks it. It is not a
formality at this size: by the codes and their complements alone, probe p inverted reads as probe 2047 − p as it
is, and for 1,504 of the 1,776 probes that other one exists. The captures of all zero and all one are what part
them. The table of section 41 has both, and with them no series is another's opposite; the plan refuses states
that lose that.

**5. An option, the owner's to say: the kinds driven, once.** In section 41 the set, reset, clear and preset inputs
are tied to their inactive level. The four kinds then differ in their attributes and in nothing a capture can show;
"the kind moves neither place nor sense" would be said of flip-flops that were never set or reset. The other way:
one more operation of the write of `10` raises, for one clock, the R of every `FDRE`, the S of every `FDSE`, the
CLR of every `FDCE` and the PRE of every `FDPE`. After it the probes of the first and third kind hold zero and
those of the second and fourth hold one — read through the design, and in the frames at a capture, site by site as
the record says its kind is.

- It costs one net to every probed site, one operation, and one word captured twice: 71 states (the stage takes
  80), `result_words(71, 7, 644)` = 241,848 — still seven reads a run. The pulse is in the design for one clock and
  zero at every capture.
- It gives part 2 one more thing held beforehand: after that operation every place reads what its site's kind
  makes it, in the sense the other states gave the place.
- *Recommended: take it.* Without it point 3 of section 41 can still be taken as it stands.

**6. On point 11 of section 41, the older mutants.**

- The rules of section 40 were written and never run. Before the 1,924 are started, **a first batch of one older
  step** is run by the tool, to see that the rules lead where they should (a rule that leads to the wrong file shows
  as a mutant sent on to the whole suite, or as BROKEN). The cost of the whole run, and what it can show, is said
  before it is started, as the owner asks of every long run.
- **They are run on the tree as it stands after the review of S3.4's host side**, not before: what S3.4 takes from
  S3.2 and S2.5 it takes by new programs (`host/s3_4_*.py`) that call theirs. Where a program of a closed step has
  to be changed all the same, that is said in "as built", and its mutants are anchored again before any is run.
- Not beside the tool's run of S3.4's own mutants, and not while the board is in use — as always.

### What this section does not do

It decides none of the twelve points. With the additions above, nothing found in the check speaks against any of
them as recommended. Nothing is built until the owner has said so.

## 43. Decisions on S3.4 (owner, 2026-12-02)

The owner: all twelve points of section 41 as recommended, with what section 42 added; and the option of section
42, point 5, is taken.

1. **S3.4 is done**; S3 is not closed before it.
2. **The sites**: the 111 SLICEM sites — `s2b`'s 110 and `SLICE_X10Y77` — and the 111 SLICEL sites at the next X.
   Numbered as section 42, point 2, has it: 0 to 109, 110, and 111 + s.
3. **Four kinds, by site** — the kind of site s is s mod 4 (`FDRE`, `FDSE`, `FDCE`, `FDPE`), site 110 stays `FDRE`
   — **and the kinds are driven once** (section 42, point 5): one operation raises for one clock the R, S, CLR or
   PRE of every probe, and its word is captured twice. Part 2 has 71 states.
4. **The design `s3b`**: no stored copy; one operation a write of `10`; no new image. The read of `10` gives, by
   position, the AND, the OR and the parity over all sites, and the flag (section 42, point 1). No register in what
   that read is made from, and the build fails unless the design has as many flip-flops as its source declares
   (section 42, point 3).
5. **Part 0, the prediction**, committed before the design goes onto the card. With point 3 it has one form more:
   after the operation that drives the kinds, every place reads what its site's kind makes it.
6. **Part 1** as S3.2: the whole of block type 0, seven states, 19 runs.
7. **Part 2**: the states of section 41's table, "zero alone" left out, and the two of point 3. The plan holds its
   states to telling the probes apart (section 42, point 4).
8. **The criteria** of parts 1 and 2 as section 41 has them.
9. **Documents**: those of section 12, point 10, and Vivado's simulation models of `FDSE`, `FDCE` and `FDPE`.
10. **Released** in four words: the design onto the card; the first run of part 1; its other eighteen; part 2.
11. **The 1,924 older mutants** are run while the host side of S3.4 is under review and before its first board run,
    in the order of section 42, point 6: a first batch of one older step; then the rest, on the tree as the review
    leaves it, the cost said before it is started.
12. **No grading in S3.4.** S3 is graded once at its close, on the owner's word.

The design is built next: its script, its sources, its bench and its build. Its account follows here as a section
"as built" before anything is put to the owner for review. Nothing goes onto a card or a board without the owner's
word for that step.

## 44. The design `s3b` as built, and the owner's decision on its timing (2026-12-02; on no card, on no board)

### What was built

`pl/s3b/`: the script `make_s3b.py`, which makes `s3b.xdc`, `placed.tcl` and `design.json`; the register file
`s3b_regs.v` behind the front that was copied; the top `s3b_top.v`, which is `s2a`'s with the names changed; the
bench `tb_s3b.v`; the build script `build_s3b.tcl`; and the record `build.json`. The bitstream's copy in git is
`evidence/s3_4_build_2026-12-02/s3b.bit`, and `host/stage_designs.py` stages it.

| | |
|---|---|
| sites | 222: numbers 0 to 109 `s2b`'s, 110 `SLICE_X10Y77`, 111 + s the next X at the row of site s |
| probes | 1,776: eight a site, positions `AFF` to `D5FF` as `s3a`'s probes 0 to 7; probe p = 8 s + k |
| kinds | by s mod 4, site 110 `FDRE`: 57 sites `FDRE`, 56 `FDSE`, 54 `FDCE`, 55 `FDPE` |
| initial values | of site s the low byte of the word `s2b` loads memory s + 1 with; of site 110 `0x69` |
| registers | on `s3a`'s offsets: ID `S3B1`, SCRATCH, COUNT, STOP, PROBES, NONE, CAPTURE, COUNTS |
| a write of PROBES | one operation: bits 10 to 8 which, bits 7 to 0 its argument, bits 31 to 11 zero |
| operations | 0 BYTE (every site takes the byte), 1 CODE j and 2 its opposite (j below 11), 3 INIT, 4 DRIVE |
| a read of PROBES | bits 7 to 0 the OR by position, 15 to 8 the AND, 23 to 16 the parity; 30 and 31 stay once set |
| bit 30 | a word was written that names no operation; nothing moved and nothing was counted |
| bit 31 | after an operation a probe did not hold what the operation names for it |
| COUNTS | captures in the high half, operations in the low half |

DRIVE raises for one clock the R, S, CLR or PRE of every probe. A reset and a set act at the clock's edge, a clear
and a preset when they are raised; after the clock every `FDRE` and `FDCE` holds zero and every `FDSE` and `FDPE`
one. The clock enable of every probe is `load`, which is raised for one clock by every other operation.

### The first build did not meet the clock, and what the owner decided

In the first register file the flag of bit 31 was made in one clock: from what the operation is, what each of the
1,776 probes should hold; that held against what it holds; and all of it gathered into one flip-flop. Vivado put
all 222 sites and all 1,776 probes where the constraints name them, every check of the build script held, and the
last did not: setup slack -0.508 ns at the constraint of 10 ns. Section 42, point 3, says what follows: the build
stops, nothing is cut with a register, and the owner is asked. No bitstream was written.

To say which path it was, Vivado was asked, in a scratch directory, for the start, the end and the slack of the
slowest paths by the names of the design's own cells; no report was opened and nothing of where a cell lies was
asked. Four groups: the flag, from `regs/arg` to `regs/differed`, -0.508 ns; the read of PROBES, from the probes to
the read data register, +0.224 ns; the probes' D inputs, +0.649 ns; their clock enables, +1.069 ns.

Three ways were put to the owner. A: constrain the clock at 20 ns, which is the clock the board has and the prober
holds `FPGA0_CLK_CTRL` to before it touches the PL — and gives up the margin every design since `s2a` was built
with. B: make the flag over two clocks. C: other implementation directives and no change of the design — it may
find half a nanosecond, and may not find it the next time. I recommended B, and **the owner took B**.

What B changes, against section 42, point 3, and section 43, point 4:

- **The read of PROBES is as it was**: the three trees over the probes go into the read data register and nowhere
  else, and nothing is stored between a probe and that register.
- **The flag is still one flip-flop**, `differed`. What sets it now passes through 222 flip-flops, `differs_at`,
  one a site: in the second clock of an operation each takes whether the eight of its site differ from what the
  operation names, and in the third the flag is set if any of them is one. They are cleared in the clock after.
- **They are no copies of the probes.** A flip-flop of `differs_at` says that a probe was not what it should be,
  not what a probe holds: with a design that works it is zero in every clock, whatever the probes hold, and so it
  cannot follow the states of part 1 as a probe does. It is zero at every capture in any case, because no write of
  CAPTURE is taken while an operation is in hand. The bench holds both: no flip-flop of them is ever one in the
  whole run but in the one clock after a probe was forced against an operation.
- **An operation takes three clocks**, not two, after the one that took its write. No transfer is taken in them,
  so a list of the prober needs nothing new: its next read or write waits those clocks on the bus.
- **The flip-flops that are no probes are 420**, not 197: 371 of the register file — 222 of them `differs_at`, and
  one for the third clock — and the front's 49. (I told the owner 419; the third clock's own flip-flop was not in
  that count.)

The second build: setup slack 1.070 ns, hold slack 0.068 ns, at 10 ns.

### What the build holds, and what Vivado was asked

The build script stops unless: each of the 222 sites exists and is of the kind it is taken for, by Vivado's own
word for the site; each probe is a flip-flop of its site's kind; the design has one `CAPTUREE2` and no memory
primitive; **its flip-flops and latches, by name, are the 1,776 probes and the 420 that `placed.tcl` lists, and no
other** — asked before placement and again after routing; each site has exactly eight flip-flop positions, the same
eight names at every site, and each probe is on its own; each probe has its initial value; every net is routed and
both slacks are not negative; and the capture primitive has `ONESHOT` `"FALSE"`.

What S3.4 asks of Vivado's model of the part that no step before it asked is **what kind of site each of the 222
is**, by its name — which settles the question section 41 left to the build: all 111 sites at the next X exist
and are SLICEL sites, and the 111 of `s2b` and `s3a` are SLICEM sites. Nothing of where anything lies is asked.

One thing the count of flip-flops found at once: Vivado kept the register `stop` as its opposite, under another
name. A flip-flop that is not the one the source declares is what the check is for; `stop` and the registers of
the operation in hand are now kept as they are written (`DONT_TOUCH`).

The record: 2,196 flip-flops found, 1,776 probes and 420 others; bitstream 2,083,859 bytes, sha256
`ec1debe89e5ea003e4c7a1343309efed6efe85626806b4cd44693c54efdea16d`, crc32 `70b91887`.

### The bench, and the tests of the design

`tb_s3b.v` drives the register file through the copied front, with Vivado's own simulation models of the four
flip-flops and of the capture primitive: 946 checks. It has its own reckoning of what every probe holds after every
operation and holds the models to it after each of the 283 operations it makes — all 256 bytes, the eleven codes
and their opposites, INIT, DRIVE. It looks in the middle of DRIVE's clock, where the clear and the preset have
acted and the reset and the set have not: a read of the register cannot tell those apart, and that look can. It
forces one probe against an operation, twice, and sees bit 31 and the parity say so. A second, small instance is
driven with transfers one right behind the other, and each waits for the operation in hand.

`tests/test_pl_s3b.py` (23 tests) holds the script, the description, the source, the constraints, the build script
and the record to one another and to the sites, kinds and initial values **written again in the test**; it reads
what the bench prints of every site after 26 of its operations and holds that to a third reckoning, in Python,
with the check of section 42, point 4, on it: over the 22 codes no two of the 1,776 probes hold the same series.
It runs the bench on 33 register files that are not the design, each wrong in one thing; the bench fails on every
one and says what. Three of them the design's own flag cannot see, because what the flag holds the probes to is
made by the same lines that load them — a probe that takes its neighbour's bit, a code that takes another bit of
the probe's number, an opposite that is none: the bench's own reckoning sees them.

Two numbers that the tests now hold: with the numbering of section 42, point 2, no SLICEL site is of the kind of
the SLICEM site beside it; and as loaded PROBES reads `0x001F00FF`.

### Not built yet

The twin's model of the design; the programs of the host for parts 0, 1 and 2 (`host/s3_4_*.py`); the prediction;
the mutants of all of it and the rules of their nearest tests. The bench's cost: the tests of this design take
about two minutes of the suite, most of it the 33 register files.

Nothing was on a card or a board for any of this.

## 45. S3.4's host side as built (2026-12-02; on no card, on no board)

Built as sections 41 to 44 say. No new image and nothing for the card beyond the design of section 44. What follows
is what there is, where it differs from section 41, and what is not done yet. It is put to the owner for review as
it stands here.

### What there is

- **`host/s3_4_states.py`** (section 44's first host commit, with two additions) — the states of both parts, the
  lists, the shares and the plan. The two kinds of run are named `find` (part 1) and `tell` (part 2). Added now:
  where part 1's chain keeps its own file (`CHAIN_OF_PART_1`) and `ctl0_in_part_1`, which takes the one value of
  CTL0 from a complete chain of part 1 and from nothing else.
- **The numbers on the device**, from the plans. Part 1: 7 states, 81 entries, 68 accesses in the log, the records
  from word 216; 19 runs of 68 to 72 reads, the largest result 244,056 words. Part 2: 71 states, 785 entries, 644
  accesses, the records from word 1,368; at most 7 reads a run, a result of 241,848 words then. How many runs part 2
  has is known when part 1 is closed: its reads are those that deliver a frame with a place part 1 found.
- **`host/s3_4_judge.py`** — both parts' runs, after the stage's judge (`s2_3_judge.judge`). Common to both: the
  design's record held to 222 sites; which share the reads are, and both lists and the word of what may be written
  held to that share's plan; the design from its own side (`the_log`, below); CTL0 the same before and after; the
  reference frame. `host/s3_4f_judge.py` and `host/s3_4w_judge.py` are what the run script loads for the two sets:
  each a kind, a set and the numbers of its layout.
- **The design from its own side** (`the_log`). What every site holds is worked out from the operations the log has
  written — the initial values before any — and every reading of `PROBES` is held to what the sites then make it
  read: the OR, the AND and the parity by position, and neither of the two bits that stay. A write that is no
  operation, a capture with no operation since the one before, a capture whose last read was not of the counter or
  with the counter running, counts that are not the log's, a stopped counter that moved, a counter that did not go
  on: each is said with its access.
- **Part 1's classes** are S3.2's (`s3_2_judge.levels_of` and `sorted_word`, called and not copied): untouched,
  changed, candidate, candidate inverted, restless, none. A bit of no class fails the run.
- **Part 2's classes.** The 35 words are read from the plan's states (`captured_words`), and from what the sites
  hold in them a table is made of the series each probe holds over the words, and of its opposite (`series`: 3,552
  series, refused if two are one or one is the same throughout). A bit that differs between the two captures of a
  word is restless; a bit that reads the same at every word is untouched or changed, by what it read as loaded; a
  bit whose readings at the first capture of every word are a series of the table **follows** that probe, as it is
  or inverted; any other bit is of no class. What a bit read as loaded does not decide its class.
- **The criterion of a run of part 2**, each point said by itself with the place: (1) every place part 1 found in
  the frames read follows a probe, in the sense part 1 found and with the reading as loaded part 1 had, and no other
  bit of those frames follows one; (2) no probe is followed by two bits; (3) as loaded each reads, in its sense, the
  initial value of the probe it follows; and no bit is of no class. The run is also held to the CTL0 part 1's chain
  closed with.
- **Read off, no criterion**: for a bit of no class, and for a place of part 1's that follows nothing, what it says
  by itself (`answers`) — its sense by the levels, the number its codes make, the position "one alone" names, and
  what it read at the initial values and after the kinds were driven beside what the probe of its codes held there;
  how many bits differ from the reading as loaded at the captures of the initial values written back; after which
  states bit 5 showed.
- **Part 0, `host/s3_4_predict.py`**, and what it printed, stored: `evidence/s3_4_prediction_2026-12-02/` —
  `prediction.json` (176,480 bytes, sha256 `e536fafa…ca94b`, the whole of it in the README beside it). It reads
  S2.5's `rule.json`, S3.3's `ff_map.json`, the census and the design's record, and nothing else. The forms: the
  column of the census S2.5 measured for a column of sites; the half by the row; the 31st frame of the column's 36,
  counted from 0; the row's two words, one word more above row 24; S3.3's eight bits by position; inverted, for the
  sites of `FDRE` alone. 888 places for the 111 SLICEM sites, in thirteen frames; for the 111 SLICEL sites the
  column of the census and no more. Each form is held against S3.3's site before it is used, and forms that do not
  carry are refused. For the one site already measured it gives what was measured, which is no test of it.
- **Part 1's chain, `host/s3_4_chain.py`** — nineteen runs, each stored run judged again from its raw words; the
  first run held to the CTL0 of S2.2's runs and made alone, a second only when the first is committed; every later
  run held to the first's CTL0. The closing: outcome 1 (1,776 candidates), 2 (fewer) or 3 (more), with what the
  candidates read as loaded in their sense beside the ones among the initial values. A complete chain writes
  `candidates.json` (the places, each with its sense and its reading as loaded, and the bits that changed or are
  restless) and takes it away again if the stored runs no longer stand.
- **Part 2's chain, `host/s3_4_chain2.py`** — a run for each share of part 1's reads. The closing: every frame with
  a place of part 1's read in exactly one run; the bits that follow are part 1's places; then outcome 7 (every probe
  has its one place) or 8 (a probe has none, or more than one). A complete chain writes `ff_map.json` and
  `rule.json`, and takes both away if the stored runs no longer stand.
- **The description**, `schemas/ff_map_v2.schema.json`: `ff_map_v1` with the site, its kind and the kind of
  flip-flop in every entry. An entry for each probe of every site all eight of whose probes have their one place;
  of any other site nothing, and its name in a list.
- **The rule, `host/s3_4_rule.py`**, in five parts, each said to be obeyed or not by every site measured: the slice
  (one layout of the eight positions for a kind of site, whatever the kind of flip-flop), the sense (one for a kind
  of site and of flip-flop), the half, the column (one frame a site, the same frame of its column for a kind of
  site; which column of the census, measured column by column), the word (which words a row has). `one_rule` is
  true only if all five are obeyed. Beside it, read off: how the flip-flops of a SLICEM site lie to its LUT RAM at
  the sites S2.5 also measured.
- **The prediction held against what is found**, by both chains at their closing (`held_by_part_1`,
  `held_by_part_2`): "hit" or "miss" with the numbers, form by form. It decides nothing: no run, no outcome and no
  file depends on it.
- **The sets `s3_4f` and `s3_4w`** in the run script: S3.2's set word for word but for the design and its
  identification; both lists made at run time. `s3_4w` has no run until part 1's `candidates.json` and `chain.json`
  are stored.
- **The twin** (in section 44's first host commit): the model of `s3b`, where its flip-flops show taken from a file
  a test writes, and the faults the tests give it.

### Where it differs from section 41, and what was decided in building

1. **Part 2's kind of run is called `tell`.** The run script keys its table of one-run kinds by the kind's name, and
   S3.3's one run is `which`.
2. **"The probe its codes name is at the position 'one alone' names" is not a point of its own.** The table of
   series is made over all 35 words, so a bit follows probe p only if its codes make p *and* it reads one at
   position p mod 8 alone *and* it reads p's initial value and what p's kind makes it when driven. A bit whose codes
   and "one alone" disagree is of no class, fails the run, and the verdict says what each made of it.
3. **The kinds driven are part of the pairing.** A flip-flop that is probe p at every other word and is driven as
   another kind would be is of no class. This is the form section 43, point 5, added to the prediction, asked by the
   classes and not by an entry of the prediction.
4. **Point 1 of the criterion also holds each place's reading as loaded to part 1's**, as section 35 did for S3.3.
5. **Outcome 8, "the chain says which and stops".** A probe followed by two bits in one run fails that run and the
   chain halts there. A probe with no place, or with a place in each of two runs, can be known only when all runs
   are read: there the chain is *complete*, its outcome is 8 and says how many, and the description has no entry for
   a site that is not whole — not its other seven either. Nothing is run again by itself.
6. **Part 1's two files are read as they are stored**, not made again from part 1's nineteen results at run time
   (as section 35, point 2): the file says which frames to read and is then held against the classes — a file with
   other places, senses or readings fails point 1. That the stored files are what the stored runs give is to be
   held by `tests/test_board_evidence.py` when there are stored runs.
7. **Part 2 has no first run made alone.** Section 43 releases it in one word; part 1 keeps the rule of S2.2.
8. **Of problems a run may have hundreds of alike, eight are written out and the rest counted** (a device on which
   no capture takes would say 1,776 times that a place follows nothing). The verdict's lists are as before.
9. **The sets `s3_2` and `s3_4f` have one layout** (216 and 480): their lists of accesses are as long. The design's
   identification, which each judge holds its result to, tells them apart, and the run script records the set.
10. **The prediction says nothing of the sense of `FDSE`, `FDCE` and `FDPE`**, and of a SLICEL site only its column
    of the census — in the column of the SLICEM site of the X before it, which nothing measured has shown.
11. **Not changed**: the prober, the image, the stage's judge, S3.2's and S3.3's programs — the new programs call
    them.

### Tests

Three new files, 86 tests, on the made-up device of the stage-8 tests (55 frames in six columns), where the tests
say where each of the 1,776 probes shows:

- `tests/test_s3_4_host.py`, 36 — the sets and the judges' numbers; the run script's dry run; CTL0 from part 1's
  chain and nine things that are no such chain; a run of each of part 1's three shares; places as they are and
  inverted; the design's other flip-flops (the stop, the counter, the two counts); judged again from raw words; a
  result held to the plan of S3.2's design, and the run script with that design in the PL; the commands; sixteen
  things the log is held to; what may come out of a run; lists and words that are not the plan's; the chain: three
  runs and 1,776 candidates, the first run alone, outcomes 1 to 3, the prediction hit and missed, a run that does
  not pass, a bit of no class, CTL0, the bits that changed set down with their places (outcome 6), stored files that
  were changed, records that are of another run.
- `tests/test_s3_4_part2.py`, 39 — the 35 words and seven sets of states that are refused; the series of every probe
  and its opposite; the classes; what a bit of no class says by itself; the three runs; **which probe a place
  follows taken from the device and not from the layout** (two probes the other way round); each point of the
  criterion missed; the kinds not driven as they should be; what the run script hands a run from part 1's stored
  files; the chain after a real chain of part 1; the description held to its schema, entry by entry; outcomes 7 and
  8 both ways; a kind of flip-flop that reads in the other sense and one that lies at other bits (outcome 9); the
  rule on tables made on the device's census — one rule, and each part broken by one site.
- `tests/test_s3_4_predict.py`, 11 — the stored prediction is what the program prints, byte for byte, and its hash
  is the README's; the forms; every SLICEM probe's place by a reckoning written again in the test; the thirteen
  frames; twelve sets of forms that are refused; hit and miss for both parts.

Two older tests are changed with them: `tests/test_s3_2_host.py`, which held that no other stage has S3.2's layout,
now names the one that has (point 9 above); `tests/test_s2_numbers.py` lists the 50 rows of a half in the two new
programs that use it and holds both to S2.5's.

The suite has 1,558 tests.

### Mutants

188 new, the list 2,246: 38 of the states, 27 of the judge's common part, 4 of part 1's side, 34 of part 2's,
23 of part 1's chain, 17 of part 2's, 15 of the rule, 20 of the prediction, 10 of the run script. Every name has
`s3.4` in it. Their nearest tests are the three new files and `tests/test_s3_4_states.py`, by rules added to
`NEAREST`. None is stale: each anchor occurs once in its file.

**They are not run yet, and were not screened on this host**: since 2026-12-02 mutants are run on the owner's other
machine (its first run is `evidence/host_checks/mutants_2026-12-02_s3_4_designs.txt`). The tool's run of the 188 is
started there after this section is committed; by the first batch's times it is about three hours at two jobs —
fifty minutes of that for the unmutated suite before and the two copies after. Its record goes into
`evidence/host_checks/` and a section here; a mutant that survives is dealt with before the owner's review is asked
for again.

### What is not done

- The run of the 188 mutants, above.
- The 1,924 older mutants under section 40's rules: a first batch of one older step, then the rest on the tree as
  the review leaves it, the cost said first (section 43, point 11).
- **Nothing is on a card or a board.** Section 43, point 10, releases the board in four words: the design onto the
  card; the first run of part 1; its other eighteen; part 2. At each, as before: the rehearsal of storing in a
  scratch copy, the precheck, the run, the audit's counts raised, the suite, and the run committed as it came before
  it is read.
- No grading. S3 is graded once at its close, on the owner's word.

## 46. The review of S3.4's host side (`59c249a`), point by point (2026-12-02)

An outside review of the commit, brought by the owner on the day it was made. Each point was taken to the source,
and made to happen where it could be, before it was agreed to. Of its eleven points ten are so; the eleventh (point
8) describes the tool rightly and nothing is changed for it. No point touches a result: nothing of S3.4 has been on
a card or a board.

### The points

1. **A mutant of S3.3 had lost its anchor** — so. `59c249a` put S3.4's file into the line of `host/s1a_run.py`
   that names what a set must find stored, and the mutant "run s3.3: the set is run though S3.2's chain is not
   stored" was anchored on that whole line: its anchor occurred no more. Section 45 said "none is stale" of the 188
   new mutants, which was checked for those 188 and no others. A second one went the same way in mending point 11
   ("chain s3.4 find: a record of another share is a run of the chain"). Both are anchored again. **Every anchor of
   the list is now counted by the tool's own rule whenever a file that has mutants is changed**; it is a step of the
   work and not a test, because a test that looks for every anchor would fail under every mutant and kill each one
   by itself.
2. **A description of an earlier look was left lying where the chain is complete and no site is whole** — so, and
   made to happen on `59c249a`: `ff_map.json` and `rule.json` stayed, and `chain.json` went on saying they were
   there. `s3_4_chain2.drive` now writes what there is to write and otherwise takes both away and says which of the
   two reasons it had; the command says so too when it only looks.
3. **"Beside the LUT RAM" said "every site" of fewer, and "not alike" of sites that lie alike** — so, both. A site
   whose flip-flops lie in more than one frame was left out of the reckoning and the sentence said "every site" all
   the same; flip-flops in the lowest frame of the LUT RAM's four, or after it, were said not to lie alike. The
   sentence is now said of every site or not at all, names "before", "in the lowest" or "after", and the count of
   sites in more than one frame is written beside it. It is read off and no part of the rule, then as now.
4. **Of how many probes a sense was said was counted of the probes found alone** — so: with no probe found, "0 of 0
   in the sense said" for "0 of 232". Counted now whether or not the probe has a place, as part 1's side counts.
5. **What part 1 found was not asked whether it names its runs; the closing of part 2 asked less than part 1's** —
   so. A `candidates.json` without its runs gave a description with `"runs": null`, which is none by its schema.
   (Building section 45 this showed in a test, and the test was changed to make part 1's chain first; the program
   was not.) The closing now has a problem for it, and the chain halts with no description. It also asks once more
   what each run's judge holds of its own run — one CTL0 over the runs and part 1's, no bit of no class, as many
   bits written out as counted, each place in the sense and with the reading as loaded part 1 found. Through
   `assess` none of these can be reached: a run that fails one has halted the chain before. `found_by_part_1` is
   not changed: the runs are the description's matter, not the places'.
6. **A prediction that is none came out of part 1's side as an `AttributeError` nobody took; `forms` let through
   what is no table** — so: `{"sites": [null]}` ended `s3_4_chain.close` with a traceback. What is held against
   anything is now asked first whether it is made as part 0 writes one (`s3_4_predict.sites_said`), and refused
   with a `ValueError` saying what is wrong with it; `forms` refuses a probe, a word or a bit that is `true`, a bit
   no word has, a frame that is no address, and gives a `ValueError` for whatever else is not made as the two
   documents are.
7. **Dates and numbers** — so. The README's status heading and the proposal's "where the work stands" carry the day
   again. Two numbers of section 45 are corrected here and not there: part 1 has **eighteen runs of 68 to 72 reads
   and a last one of 48**, not "19 runs of 68 to 72"; and though every one of the 188 new mutants has `s3.4` in its
   name, so have the three of the staging program — that part of a name takes 191. The run of the 188 was started
   with `SM_MUTANT_FROM=2058`.
8. **The tool calls a whole suite that gave no result SURVIVED, and nearest tests that gave none BROKEN** — rightly
   described, and left. Neither is ever called killed; a survivor is the louder of the two words and is looked at
   one by one; the behaviour is section 40's "as before" and is held by a test. Changing a rule by which the tool
   judges is the owner's to ask for.
9. **With whole sites in one half only, the rule said where the other half's rows lie** — so. It now says of the
   rows measured and that of the others nothing is said, and writes how many halves have a site measured. "Obeyed
   by every site measured" stays true there: no site measured breaks it.
10. **The twin and the design's files** — so, in four small things. The twin's map of S3.4 left its file open on
    one of its refusals, and had no test of what it refuses: it has the test the four older maps have, and the
    refusals by value besides. The fault `probesinit` changed what the design was made with, and so what `INIT`
    writes back; it now changes what the flip-flop holds after the load and nothing else. The bench's second
    instance is held at a capture to no site differing, as the first is. **Not done**: three variables of
    `pl/s3b/build_s3b.tcl` that nothing reads. The build's record names that file among its sources, so a change
    to it is a new build and a new record; they go when the design is next built for a reason.
11. **Three things at the edge** — so. A share that is `true` was taken for share one (and `false` for share
    nought): a share is now a number. The three commands gave a traceback where the set is not made or a stored file
    cannot be read: they say so and return 2. And a chain of part 2 with more than a hundred runs — there are names
    for a hundred, `run00` to `run99` — would have set its hundred-and-first run aside as no run of the chain: it is
    now halted before its first run. Part 1 has nineteen; how many part 2 has is known when part 1 is closed.

### Tests and mutants

Eight new tests, and more cases in old ones: the closing's checks, each by itself and through the chain; a
chain of more runs than names; the description of an earlier look; the rule of one half alone; seven layouts beside
the LUT RAM; twenty things that are no prediction, each held against all four ways in; the count of senses said;
eleven more tables and rules `forms` refuses; a share that is `true` or `false`; the twin's map. The made-up
"what part 1 found" of the tests names runs now, as the chain's own file does. The suite has 1,566 tests.

Twenty new mutants, the list 2,266, and two anchored again (point 1). None is stale, by the count of the whole
list.

### The mutants on the owner's other machine

The run of section 45's 188 was started on `59c249a` before this review and is not stopped: its record is of that
commit. After it, on the commit of this section: the mutants of the files changed here, with the twenty new ones.
Both records go into `evidence/host_checks/` and a section here.

## 47. The mutants of S3.4's host side, run on the owner's other machine (2026-12-02 and 2026-12-03)

Two runs of the tool on the owner's server (the machine is described in the record of section 44's three,
`evidence/host_checks/mutants_2026-12-02_s3_4_designs.txt`). The first was of section 45's 188 mutants on
`59c249a`; what it left living was taken one by one; the second is of the files changed since, on the commit with
those tests. The complete set was not run, and is still owed before S4 (`docs/s2_plan.md`, section 35, point 4).

### The first run: 188 mutants on `59c249a`

`evidence/host_checks/mutants_2026-12-02_s3_4_host.txt`: started 13:49:05Z, ended 21:03:33Z. The unmutated suite
ran 1,558 tests. **169 killed, every one by its nearest tests; 19 survived the whole suite; none broken.** Both
copies were restored and passed.

### The nineteen, one by one

Two are killed at `e3c009c` already, by tests of section 46: "chain s3.4 tell: a chain with problems at its closing
is complete" (point 5: the closing's checks through the chain) and "rule s3.4: beside the LUT RAM the words are not
asked" (point 3: other words at one site).

Sixteen get tests (`a8b2a8c`):

| Mutant | What lived, and the test |
|---|---|
| states: part 2's states are not asked whether they tell the probes apart | `told_apart` was tested by itself, never through `plan`. A plan of part 2 with code 7's states taken away is refused; part 1's is not asked |
| states: a plan whose result is beyond its area is made | `reads_a_run` keeps the result inside its area, so the plan's own check was never reached. With the area one word smaller than the result, the plan is refused, of both parts |
| judge tell: the criterion is met with a bit of no class | Every run with such a bit also broke another point. The run with one bit of no class and the three points met has the criterion not met |
| judge tell: the criterion is met whatever the places read as loaded | The same: the run in which only the third point fails has the criterion not met |
| judge tell: a run of which the criterion was not asked passes | S3.3's test of this (its section 36) was not carried over. It is now: a run whose finding is passed over fails of that by itself, and nothing is said over where something is said already |
| judge tell says: a number is made of the codes that are there | In a whole run all eleven codes are there. States without code 10 give no number, though the ten codes read as probe 5's |
| judge tell says: one alone is the first of several | A bit that reads one at two positions alone, or at all eight, gives no position |
| chain find: a chain with problems at its closing is complete | `close` was tested by itself. Through the chain, a prediction that cannot be held halts it after three runs that passed, with no `candidates.json` |
| chain tell: a later run is not held to the CTL0 of the first | Through real runs each run's judge holds its CTL0 to part 1's, so this is asked twice. It is held of what the chain is given: a second run read with another CTL0 halts the chain at that run, not at the closing |
| rule: a site with seven places is whole | Only position 0 was ever taken away. Each of the eight, taken away, leaves its site out |
| predict: the forms need not give the site measured its places | The forms are read off S3.3's table, so they always gave it. Forms with another sense or another bit for `SLICE_X10Y77` make no prediction |
| predict held: part 1's other sense is no miss | The misses of part 1 were tested together. A sense missed alone is a miss |
| predict held: part 1's place that is no candidate is no miss | The same: a place said that is no candidate, alone, is a miss |
| predict held: part 2 hits with a sense missed | The same, of part 2: one sense missed, every place and column right, is a miss |
| run: the set is run though part 1's chain is not stored | The test of a set not stored took the places away, and they are asked first. With the places stored and part 1's chain not, `known_for` refuses and names the file |
| run: a run of part 2 without a share is said to be one of the singles | No dry run of part 2 was made in a test, for want of part 1's files. One is made on the made-up device: "part 2, share 1: 71 states, 785 entries ..." |

One is **equivalent** and has no test: "predict held: part 1's candidate outside the columns is no miss" takes
`not outside` out of `hit`. `outside` counts the candidates in columns that are not among those said, and `hit`
also asks `by_column == cols`, which holds only where the columns with candidates are those said; so where the
rest holds, `outside` is nought. A candidate outside the columns said cannot be the only miss.

Each of the eighteen was screened in a scratch copy against its nearest tests, before the second run: killed, by
the test written for it. That is a screening, not the tool's verdict; the second run judges them.

What they share: the checks that decide a conclusion, or refuse a run, were tested by themselves or under faults
that break several of them at once, and not one by one through the program that uses them. S3.3's tests had this
for most of the same checks; the step's tests were written after S3.3's and these cases were not carried over.
Section 46's review found the same of the closing's checks.

### The second run: 222 mutants on `a8b2a8c`

`SM_MUTANT_FROM=2044`: from S3.3's mutant anchored again in section 46, point 1, to the end of the list — the
mutants of every file changed since `59c249a`, S3.4's 188 among them, and section 46's twenty. Started
2026-12-02T21:33:37Z.

`evidence/host_checks/mutants_2026-12-03_s3_4_host_2.txt`: ended 2026-12-03T01:01:51Z. The unmutated suite ran
1,572 tests. **221 killed, every one by its nearest tests; one survived the whole suite — the equivalent one above;
none broken.** Both copies were restored and passed. Each of the eighteen given a test or found killed above is
killed here; the twenty of section 46 and the two anchored again there are killed.

So every mutant of S3.4's host side and of what section 46 changed has a verdict of the tool, and all of them but
the one equivalent are killed. The 1,924 mutants of the older steps are not run again by the new rules yet
(section 43, point 11), and the complete set is still owed before S4.

## 48. The owner's decisions on S3.4's host side (2026-12-03)

The owner, on 2026-12-03:

1. **Passed the review of S3.4's host side**: sections 45 to 47, as they stand at `de563f6`.
2. **Point 8 of section 46 is left as it is**: the tool goes on calling a whole suite that gave no result SURVIVED.
3. **The three variables of `pl/s3b/build_s3b.tcl` that nothing reads** go when the design is next built for a
   reason, as section 46, point 10 said.
4. **The nine commits from `a685913` to `de563f6` were pushed.**

None of this is a go for the card or the board. What follows, in the order section 43 set:

- **The 1,924 older mutants**, before S3.4's first board run (section 43, point 11), on the tree as the review
  leaves it — `de563f6` and this section, which changes no program. First a batch of one older step, to see that
  the rules of section 40 lead where they should; then the rest. The cost of each is said to the owner before it is
  started.
- **Then the card and the board**, each on its own go of the owner (section 43, point 10): the design stored on the
  card; part 1's first run; its other eighteen; part 2. None is given yet.
- When S3.4 goes on the board, `tests/test_board_evidence.py` and `tests/test_evidence_audit.py` take its stored
  runs (section 45, point 6).

### The tool takes a batch, and the first batch of the older steps

The tool could pass by the first mutants of the list (`SM_MUTANT_FROM`) but not stop before its end, so one older
step could not be run alone. `SM_MUTANT_TO` now ends a run before the mutant of that place, as a slice does; an end
that is not after the start, or past the list, is refused, and a batch says its first and last mutant. Two tests
hold it, one of `taken` and one of a run of the made-up tree; the tool has no mutants of its own, and nothing in the
list moved.

The first batch, on the owner's word of 2026-12-03, is S3.1's and S3.2's: `SM_MUTANT_FROM=1753 SM_MUTANT_TO=1924`,
171 mutants (`host/s3_1c_judge.py` 41, `s3_1_states.py` 36, `s3_2_judge.py` 31, `s3_2_states.py` 28,
`s3_2_chain.py` 24, `s1a_run.py` 7, `s3_1r_judge.py` 3, `s2_judge.py` 1). Their nearest tests are
`test_s3_2_host.py` for 88, `test_s3_1_host.py` for 55, that and `test_s1b5a.py` for 27, and `test_s3_3_host.py` for
one. Said beforehand: some three hours on the owner's other machine, more for each mutant its nearest tests let live.

### The first batch: 171 judged, 171 killed (2026-12-03)

The batch ran on the owner's other machine from 06:55:35Z to 09:16:44Z on `480df8c`, two jobs: 2 h 21 min, against
the three hours said beforehand. The record is `evidence/host_checks/mutants_2026-12-03_old_s3.txt`. **All 171 were
killed; none survived and none was broken**; both copies, restored, pass with the 1,574 tests of the unmutated tree.

168 were killed by their nearest tests. Three were let live by them, given the whole suite as section 37 says, and
killed by it:

| Mutant | File | The tests its rule named |
|---|---|---|
| `states s3.2 review: a design that is no record is asked for its reads a run` | `host/s3_2_states.py` | `test_s3_3_host.py` |
| `judge31 review: a result that is not there ends the command in a traceback` | `host/s3_1c_judge.py` | `test_s3_1_host.py` |
| `judge s3.1 review: a result that is not there ends the first judge's command in a traceback` | `host/s3_1r_judge.py` | `test_s3_1_host.py` |

All three are of the review of S3.2's host side (section 29). That review mended S3.1's two judges as well, and its
tests are S3.2's: `test_the_command` and `test_what_is_no_run_of_the_step_has_no_plan` of `tests/test_s3_2_host.py`.
The record names only the test, and tests of those two names are in several files; so, on the local host, each of the
three was put into a scratch copy and six test files were run on it one by one — a screen, not the tool's verdict.
With each of the three `test_s3_2_host.py` fails and `test_s3_1_host.py`, `test_s3_3_host.py`, `test_s3_4_states.py`,
`test_s3_4_host.py` and `test_s3_4_part2.py` pass.

The rules now lead there: that of `states s3.2 review:` names `test_s3_2_host.py`, and a rule each stands before
those of `judge31 review:` and `judge s3.1 review:` for the names that go on `a result that is not there`. No verdict
rests on a rule and none changes; each of the three cost about 25 minutes of one job. The tool has not judged the
three by the new rules; its own 29 tests pass, and the suite as a whole.

This is what the batch was to show. The rules of section 40 led 168 of 171 where they should, and the three they
did not have one cause: a later step's review mended an earlier step's program and kept the test with the later
step. How many of the other 1,753 (index 0 to 1752) are so is not known until they are run. They are not started;
their cost is said to the owner first.

### The other 1,753: all killed (2026-12-03)

On the owner's word the rest of the older steps' mutants, index 0 to 1752, were run on a Colab machine (twelve jobs),
after a trial there of the first batch's 171 gave the same verdicts as the owner's server, line for line but for one
error count. The tree was `da399a2`, with the rules of the subsection above. The record of both runs is
`evidence/host_checks/mutants_2026-12-03_old_0_1753.txt`. **All 1,753 were killed; none survived and none was
broken.**

The run there began at 12:18Z and its output was taken home every five minutes. Between 15:48Z and 15:53Z the machine
was taken away with its files, though its kernel was busy and nobody stopped it; why is not known. By the last copy
taken, the unmutated tree and all 62 sets of nearest tests had passed and 1,700 mutants (index 0 to 1699) were judged:
all killed. That part has no closing: its copies were not restored and run, and its exit code was not seen. The other
53 (index 1700 to 1752) were then run on the machine the work is done on, eight jobs, 17:17Z to 18:30Z: all killed by
their nearest tests, exit 0, all eight copies restored and passing. (The owner's server had begun the same 53 at
17:11Z; it was stopped when that run ended, 15 judged, all killed.) What the lost closing would have shown — that a
copy comes back to the unmutated tree — the closing of the 53 shows for the same tool and the same tree.

1,748 were killed by their nearest tests. Five were let live by them and killed by the whole suite:

| Mutant | File | The tests its rule named |
|---|---|---|
| `stage 3: stage 2 accepts the new operations too` | `prober/sm_core.c` | `test_prober_s2_2.py`, `test_prober_s1b1.py`, `test_s1b0b_host.py` |
| `stage 3: the pad alone or no read may be asked for outside the envelope` | `prober/sm_core.c` | the same three |
| `s2: the prober may write the shift registers' data register` | `prober/sm.h` | `test_s1b5a.py` |
| `chain8: a close that fails alone is passed by` | `host/s2_2_chain.py` | `test_s2_2_host.py` |
| `judge9: another step's side of the judging is not asked` | `host/s2_3_judge.py` | `test_s2_3_host.py` |

The tests the record names for them are of later steps or of other files: for the third, tests of S3.0's sets
(`test_prober_s3_0.py`); for the last, 231 tests, among them S3.4's. As in the subsection above, a program of an
earlier step is held by a later step's tests. Which file kills each of the five has not been screened here, and the
rules are left as they are: no verdict rests on a rule, and each of the five cost about one whole suite of one job.
Whether to point those five rules elsewhere is the owner's to say.

With this, the older steps' mutants, index 0 to 1923, have been judged by the tool as section 43 (point 11) asked before S3.4's
first board run: all killed. The complete set owed before S4 (section 35 of `docs/s2_plan.md`, point 4) is not this:
it is run on the tree S4 is written with.

The owner's word on the five rules, 2026-12-03: they are left as they are, and the suite is not run again for them.

## 49. S3.4 on the card (2026-12-03)

The first of section 43's four words, given by the owner on 2026-12-03 ("released, store it on the card"): `s3b.bit` of the second
build (section 44; sha256 `ec1debe8…a16d`, crc32 `70b91887`) stored on the project's card, as `s3a.bit` was
(`evidence/card_2026-11-30/`). The record is `evidence/card_2026-12-03/`: a read-only check first (the prompt, the
U-Boot of record, status `a802000b` — a board started afresh since S3.3 —, the four designs on the card and no
`s3b.bit`), then one session: YMODEM to `0x04000000`, crc32 `70b91887` in RAM, `fatwrite`, read back with the same
crc32, and the four designs already there read back unchanged. Nothing was loaded into the PL and nothing was reset.

Next, on its own word: part 1's first run (section 41) — with, as before, the rehearsal of storing in a scratch
copy, the precheck, the run, the audit's counts raised, the suite, and the run committed as it came before it is
read.

## 50. S3.4 on the board, part 1's first run (2026-12-03): PASS; share 0, no bit of it changed at any capture

On the owner's word for the first run alone ("released, run the first run"). Stored as it came (`5a1b8c8`) before
anything of it was read: `evidence/s3_4_part1_17A6/`.

**Before it.** The rehearsal of storing, in a scratch copy: the chain driven for one run of share 0 of the device's
census on the pretend board, with the run script's dry run before it as on the board, stored as `run00`, the
audit's four counts raised, the whole suite — 1,574 tests, OK. The precheck (`precheck_console.log`): the prompt
`Zynq> `, the U-Boot of `17A6`, `s3b.bit` on the card with `filesize=1fcc13`, a reset, `INT_STS` `a802000a` after it.

**The run**, 19:12:53 to 19:20:12 UTC, `host/s3_4_chain.py --dir … --go --max-new 1`; the chain returned 0. Share 0
of 19 (72 reads, 216 addresses, `0x00000000` to `0x000002a3`); 244,056 words, 508 records, no anomaly, crc32
`e1eb5b31` on both sides; one piece of 120 pulled again. The design's ID `0x53334231`; its read of the probes
`0x001f00ff` as loaded, then `0x00000000`, `0x0000ffff`, `0x00000000` as written, before and after each of the six
captures, each of which returned. CTL0 `0x00000501` throughout; the reference frame the same first and last; bit 5
never shown. **Every one of the 698,112 bits read the same seven times: 0 changed, 0 candidates, 0 restless, 0 of
no class.** The chain goes on to share 1. Part 0's prediction named none of share 0's frames (its 13 frames for the
SLICEM sites' 888 places are elsewhere), and S3.2's run of share 0 under `s3a` had found nothing there either.

`tests/test_board_evidence.py` holds the stored chain as far as it goes (section 45, point 6): the chain assessed
again from the raw words, its file the same, no candidates file yet, the run whole. The audit's counts are 263 runs,
257 with a result of their own, 217 PASS.

Next, on the owner's second word for part 1: its other eighteen runs (`--max-new` left out; about 2 hours 15
minutes by S3.2's), each with the reset the chain makes before it. Then the record of the whole chain and the
criterion: exactly 1,776 candidates and no bit of no class.

## 51. S3.4 on the board, part 1 complete (2026-12-03): 1,776 candidates, all inverted, no bit of no class

On the owner's second word for part 1 ("push once the suite passes, then run the other eighteen"). The precheck again
(`precheck_chain_console.log`, 19:49:58 UTC: `50033004` as the first run left it, a reset, `a802000a`, `s3b.bit`
`1fcc13`), then `host/s3_4_chain.py --dir evidence/s3_4_part1_17A6 --go`, 19:50:08 to 21:55:21 UTC, a reset
before each run; the chain returned 0, complete, and wrote `candidates.json`. Stored as it came (`76809e4`) before
it was read, with the audit's counts raised by the eighteen and `tests/test_status_seen.py` given the twelve runs
with bit 5; the suite then had one error, the first run's test, which spoke of the chain as it stood after share 0
and is replaced now. The record is `evidence/s3_4_part1_17A6/RESULT.md`.

**The criterion said beforehand is met: exactly 1,776 candidates, and no bit of no class.** Every one of the
nineteen runs passed: no problem, no anomaly, the crc32s the same, CTL0 `0x00000501` throughout, the reference frame
the same first and last, the design from its own side as the log wrote it. Outcome 1 of section 45.

1. **The 1,776 are all inverted**, in thirteen frames: two of 800 (`0x0000121f` and `0x0040121f`, every word but
   the middle one — fifty rows) and eleven of 16 (one row each). As loaded 885 read one in their sense; the
   probes' initial values have 885 ones.
2. **In every row the same sixteen bits**: of its first word 3, 4, 5, 6, 22, 23, 28, 29; of its second 1, 2, 9,
   10, 19, 20, 26, 27. S3.3's eight are among them and each of the other eight is next to one of those. Which
   probe each is, and so which eight are the SLICEM site's, is part 2's question.
3. **Part 0's prediction, held by the chain at its close: a hit.** The 888 places it named for the SLICEM sites are
   candidates, the 232 with a sense said (those of `FDRE`) in that sense; the other 888 lie in the columns it named
   for the SLICEL sites, as many in each as there are probes; the thirteen frames are its thirteen. As section 45
   says, it decides nothing.
4. **Six restless bits**, all in run 12 (`0x00400a1f` and `0x00400a9f`, words 95 and 96): read inverted they count
   the states 0 to 6, as S3.2's six did — the design's two counts of `COUNTS`.
5. **140 changed and stayed**: S3.2's 100 in `…1b9c` and `…1b9d`, bit for bit, still not explained; and 40 in six
   frames, each read 1 as loaded and 0 after every capture, which the design's other flip-flops would give and
   which were not told apart.
6. Every frame in which a flip-flop of the design shows has `1f` as the lowest seven bits of its address.
7. Bit 5 of `INT_STS` after 126 records in twelve runs: after every read of one of the 23 frames above, in each of
   the six states with a capture behind it, and after no other; cleared each time.

`tests/test_board_evidence.py` replaces the first run's test with `test_the_chain_that_finds_1776_probes_in_222_sites`:
the chain assessed again from the nineteen raw results (their hashes), its two files the same as the programs give
now and their hashes, and the points above. `status_seen.json` is stored beside the runs, as for S3.2. The audit's
counts are 281 runs, 275 with a result of their own, 235 PASS.

Next, on the owner's fourth word (section 43, point 10): part 2, `tell` — its reads those of part 1 that deliver a
frame with a place part 1 found (section 45), which say which probe each place follows; its first run is not made alone
(section 45, point 7). Nothing of part 2 has been run.

## 52. S3.4 on the board, part 2 (2026-12-04): outcome 7 — every probe has its one place; one rule at all 222 sites

On the owner's fourth word for S3.4 ("push, then start part 2 (tell)"). The record is
`evidence/s3_4_part2_17A6/RESULT.md`.

**Before it.** Part 2 refused to start: `host/s3_4_states.py` reads part 1 from `evidence/s3_4_part1_17A6/` (section
45), and part 1's runs had been stored under another name. The directory was moved there as it was (`750e8f2`); the
host side was not changed, and sections 50 and 51 name the new place. Then the rehearsal of storing in a scratch copy
(the pretend board over the device's census and part 1's places: two runs, outcome 7, the audit's counts raised, the
whole suite OK) and the precheck (03:35:43 UTC).

**The runs**, 03:35:51 to 03:49:17 UTC, `host/s3_4_chain2.py --dir evidence/s3_4_part2_17A6 --go`: two, of 7 and 6
reads (39 frames: each of part 1's thirteen and the frame on either side), 71 states each; both PASS; the chain
returned 0, complete, and wrote `ff_map.json` and `rule.json`. Stored as it came (`03d2749`) before it was read, with
the audit's counts raised by the two and `tests/test_status_seen.py` given both (bit 5).

1. **Outcome 7.** Each of the 1,776 places part 1 found follows exactly one probe over the 35 words, in part 1's
   sense, and reads as loaded that probe's initial value; each probe has one; no bit of no class, none changed,
   none restless. All 222 sites are whole and described (`ff_map.json`, `ff_map_v2`).
2. **One layout of a slice for each kind of site, whatever the kind of flip-flop.** SLICEM's is S3.3's, now at 111
   sites and four kinds. SLICEL's has the same order along the frame, each position at the bit next to SLICEM's:
   one above, but for `A5FF`, one below (`AFF` 4, `A5FF` 5, `B5FF` 23, `BFF` 29 of the row's first word; `CFF` 2,
   `C5FF` 10, `D5FF` 20, `DFF` 27 of its second).
3. **The sense: inverted for every kind of site and of flip-flop**, through the kinds driven too. Outcome 9 is not
   seen.
4. **The rule's five parts — the slice, the sense, the half, the column, the word — are each obeyed by every site
   measured: one rule.** The frame is the 31st of its column's 36 for both kinds of site; which column of the census
   a pair of columns of sites lies in is measured, eleven pairs, and no line is said through them. Beside it, at the
   110 sites S2.5 also measured: the flip-flops lie in the words of the LUT RAM, one frame before its four.
5. **Part 0's prediction: a hit, probe by probe** — the 888 SLICEM probes at the places said, the 232 of `FDRE` in
   the sense said; the 888 SLICEL probes in the columns said.
6. In both runs the frames read as loaded at the two captures of the initial values written back (states 65 and
   66), and bit 5 showed after every read of every other state with a capture behind it, and after no other record.

The set `expected_s3_4w.json` was not kept with the runs by the chain, which keeps the image; it was copied from the
build afterwards. `tests/test_board_evidence.py` (`test_the_chain_that_says_which_place_is_which_of_1776_probes`)
holds that it is theirs — with it the stored runs are assessed again to the very three files the chain wrote — and
holds the points above, the description to its schema, and S3.3's table as SLICEM's. `status_seen.json` is stored
beside the runs. The audit's counts are 283 runs, 277 with a result of their own, 237 PASS.

**S3.4 is done.** Next is the owner's: whether S3 is closed and graded ("S3 is graded once at its close, on the
owner's word", sections 41 and 43). Nothing more is on a board until then.

## 53. The grading of S3: what is held against the database, and how — said beforehand (2026-12-04)

The owner called for the close of S3 and its grading on 2026-12-04, after section 52 and the push of `806b55c`
("push, S3 close, grading"). This section is written and committed **before** the grader is written and before the
database's lines for flip-flops are looked at again. What the project has read of the database so far is said in
`docs/s2_plan.md`, section 58: `xc7z010/tilegrid.json` and the `segbits` files of the two types of tile that hold
SLICEM sites, and in looking at those files' form, lines for the flip-flops of SLICEM sites were shown; no number of
them was kept, and the descriptions of S3 say so in their notes. Of the files of the tiles that hold only SLICEL
sites nothing but the names has been seen. What I say below of what the files hold is what I expect from the
database's own documentation; where it turns out otherwise, the section of the results says so, and this section is
not edited. The database is the same checkout as S2's, prjxray-db at `0a0adde` (2021-12-14), beside the tree.

### Before it: the mutants

By `docs/s2_plan.md`, section 55, point 3, every mutant the tool has never judged is run before a stage is graded.
There is none: the list has 2,266, and each has a verdict of the tool — index 0 to 1923 on 2026-12-03 (section 48),
S3.3's on 2026-12-01 (section 38), the rest on 2026-12-03 (section 47), all killed but the one equivalent of section
47. No program they mutate has changed since: what was committed after `a8b2a8c` touches the tool's own range
(section 48), evidence, tests of stored evidence and documents. The grader's own mutants are written with it and
run by the tool before the grade is committed. The complete set is still owed before S4.

### What is graded

Three descriptions, as they are stored, and no run of the board:

- `evidence/s3_3_17A6_2026-12-01/ff_map.json` — 8 flip-flops of `FDRE` at one SLICEM site (design `s3a`);
- `evidence/s3_4_part2_17A6/ff_map.json` — 1,776 flip-flops at 222 sites, 111 SLICEM and 111 SLICEL, four kinds
  (design `s3b`);
- `evidence/s3_4_part2_17A6/rule.json` — the rule's five parts, and what it says beside them of the LUT RAM.

Nothing in them is changed by the grading, whatever it finds. The grade is written beside them, in a directory of
its own (`evidence/s3_grade_2026-12-04/`: `grade.json` as the grader writes it, and `RESULT.md`).

### What the database is asked

For a site by its name: which tile holds it, the tile's first frame address and its first word within a frame
(`tilegrid.json`), and which of the tile's sites it is, by kind and by X — the name its lines go under. For each of
the eight positions of a flip-flop (`AFF` to `DFF`, `A5FF` to `D5FF`): the line of its initial value in the `segbits`
file of the tile's type, which gives the frame within the tile and the bit counted from the tile's first word. I
expect that line to be named for the position and `ZINI`, and to be set where the initial value is zero (the
database's documentation of its fuzzer of flip-flops says so); the "Z" is the database's way of naming a sense. From
these: one frame address, one word and one bit for every (site, position) — the three numbers an entry of the
descriptions carries. The types of tile I expect to hold sites of these kinds: `CLBLM_L` and `CLBLM_R` (a SLICEM and
a SLICEL each), `CLBLL_L` and `CLBLL_R` (two SLICEL). The grader takes the types from `tilegrid.json`, not from this
list.

The numbers are read as in S2's grading (`docs/s2_plan.md`, section 57): the frame is the tile's first frame address
plus the line's frame; the bit counts from the tile's first word, 32 to a word, bit 0 the least significant. **If a
comparison differs under this reading and agrees under another** (the bits of a word or the words of a frame counted
from the other end, or both), that is reported as what it is: the counts under the reading above and under each
other, named. It is not taken as agreement.

### The comparisons

1. **The flip-flops of S3.4** — 1,776 entries. For an entry: the site's name and the position, as the build placed
   them (`pl/s3b/design.json`, the build's record); held against the database's place for that position's initial
   value at that site. Counted: entries that agree; entries that differ, by kind of site and by kind of flip-flop. If
   entries differ: whether the eight places of a site are, as a set, the database's eight (another order), those of
   the tile's other site, or neither.
2. **The flip-flops of S3.3** — 8 entries at `SLICE_X10Y77`, in the same way.
3. **The sense as loaded.** Every entry reads, as loaded, the opposite of its initial value (`as_loaded` against
   `initial_value`). As loaded, configuration memory holds what the bitstream put there, and that the database
   describes: if its line is set where the initial value is zero, the two agree. Counted, for the 1,784 entries. The
   sense of a capture — what the place reads after the flip-flop held a value — is readback, which the database does
   not describe; S3 found it the same as as loaded at every place, and that is listed beside and not counted.
4. **The rule, part by part** (`rule.json`):
   - *the slice* — for each kind of site, the eight positions (word of the site's two, bit) against the lines of
     every type of tile that holds that kind, and of each of its sites of that kind. The measured SLICEL sites all
     lie beside a SLICEM site; the SLICEL sites of `CLBLL` tiles were not measured, and the rule speaks of every
     SLICEL site. They are counted apart, by type of tile and by which of its sites, and a difference there is
     reported as a difference of the rule, which said more than it measured;
   - *the sense* — comparison 3, by kind of site and of flip-flop;
   - *the half* (rows 0 to 49 in the bottom half, 50 to 99 in the top) — against the tiles' frame addresses;
   - *the word* (2 r and 2 r + 1 up to row 24, one word more above) — against the tiles' words, for every row of every
     column of sites of both kinds;
   - *the column* — the frame, the 31st of its column (from 0), against the lines' frame and the tile's count of
     frames (36); the 22 measured columns of sites against the database; for the columns of sites not measured, the
     database's column is listed and nothing is held, as no line was said through them;
   - *beside the LUT RAM* — at the 110 sites S2.5 and S3.4 both measured, that the flip-flops lie in the frame just
     before the lowest of the LUT RAM's four: held against the database's lines for both. It decided nothing in S3.4,
     and it is graded as that.
5. **Every site of the two kinds not measured.** Where the rule gives a place (a column of sites measured), the
   place of each of the eight positions by the rule against the database. Where it does not, counted apart, with the
   parts that need no column (the half, the word, the bits of the slice).

### What is not compared, and why

- COR0 and capture itself (S3.0, S3.1), CTL0, restless bits, bit 5 of the status: the device's behaviour, which the
  database does not describe.
- The candidates of S3.2 and of S3.4's part 1, and part 0's prediction: steps on the way, already judged by what the
  device showed and held in full by the descriptions graded.
- The 140 changed bits of part 1 — the 100 at the frames `…1b9c` and `…1b9d` among them. S3 says nothing of what they
  are, and the files that might are not opened for the grading.
- The kinds of flip-flop (`FDRE`, `FDSE`, `FDCE`, `FDPE`): where the bits lie that make one kind or another S3 did not
  look for; the database's lines for them are not compared. Latches likewise.
- That a design's number for a site reaches the site its build names: held as in S2, a probe at another site than its
  name would differ in comparison 1.

### What counts

A difference is a finding, not a failure of S3 and not a fault of the database. Every difference is listed, or
counted with examples where there are many. If a difference turns out to be the grader misreading the database, the
grader is mended and the section of the results shows the counts before and after.

The grader (`host/grade_s3.py`) names the database and, with the graders before it, is the only program that does;
the tests that hold this are extended to it. It parses no bitstream and reads no report of Vivado; the names it uses
are those stored in the descriptions and in the designs' records. It may take the database's reading of tiles and
lines from `host/grade_s2.py`.

### What the grading ends

After it I have seen where the database puts the initial value of every flip-flop of both kinds of site. Anything
measured of flip-flops from here on is no longer closed-book for its author and would have to say so. With the grade
committed, S3 is closed. What comes next is the owner's: S4, the first write to configuration memory, needs the
owner's word and, before it, the complete set of mutants on the tree it is written with.

## 54. S3 graded (2026-12-04): everything measured agrees; the rule's slice said more than it measured

The account in full is `evidence/s3_grade_2026-12-04/RESULT.md`; the grader's output as it came is `grade.json` beside
it. Here: what was done, the counts, and what turned out otherwise than section 53 expected.

### What was done, in order

1. Section 53 written and committed (`e211f13`), before the grader and before the database's lines for flip-flops were
   looked at again.
2. The files looked at: `xc7z010/tilegrid.json` and the `segbits` files of the four types of tile that hold sites of
   either kind (prjxray-db at `0a0adde`). Shown: the lines named `ZINI` of all four, and in `segbits_clblm_l.db` the
   last word of the names of the lines of flip-flop positions (`ZINI`, `ZRST`, 16 each) without their numbers.
3. The grader written (`host/grade_s3.py`, taking S2's reading of tiles and lines from `host/grade_s2.py`) and run;
   its tests on a made-up device and database (`tests/test_grade_s3.py`); the older tests that keep the database's
   name out of every program but the graders take it among them. Its first run wrote to a scratch file and was read;
   its second wrote `grade.json`, committed with it (`21952b0`). The grader was not changed after its first run.
4. Its twenty mutants, run by the tool on the owner's server on `21952b0`, 05:35:17Z to 06:31:32Z
   (`evidence/host_checks/mutants_2026-12-04_grade_s3.txt`): **20 killed, every one by its nearest tests
   (`test_grade_s3.py`); none survived, none broken**; the unmutated tree and both restored copies passed with 1,606
   tests. The database is not beside the copies there, so the test that holds the stored grade to the grader is
   skipped in them; on the local host, where it is, the whole suite passed with it (1,606 tests, 2 skipped). No other
   mutant was run: no program the others mutate was changed.

### The counts

| comparison (section 53) | compared | agree | differ |
|---|---|---|---|
| 1. flip-flops of S3.4, 222 sites, two kinds of site, four kinds of flip-flop | 1,776 | 1,776 | 0 |
| 2. flip-flops of S3.3, one site | 8 | 8 | 0 |
| 3. the sense as loaded (`ZINI`, set where the initial value is zero) | 1,784 | 1,784 | 0 |
| 4. the slice, at the sites of the types of tile measured (`CLBLM_L`, `CLBLM_R`, both sites) | 4 sets of lines × 8 | all | 0 |
| 4. the slice of SLICEL, the second site of a tile of two SLICEL (`CLBLL_*.SLICEL_X1`, 700 sites, none measured) | 2 × 8 | all | 0 |
| 4. the slice of SLICEL, the first site of a tile of two SLICEL (`CLBLL_*.SLICEL_X0`, 700 sites, none measured) | 2 × 8 | 0 | **all** |
| 4. the half, the word, the frame of its column | 4,400 sites each | 4,400 | 0 |
| 4. the column as measured | 2,200 sites, 22 columns of sites | 2,200 | 0 |
| 4. beside the LUT RAM | 110 sites | 110 | 0 |
| 5. sites not measured, in a measured column of sites | 15,824 flip-flops at 1,978 sites | 15,824 | 0 |
| 5. sites not measured, in a column not measured: the parts that need no column | 2,200 sites | 1,500 | 700 (the slice; the same 700) |

Read in any of the three other ways the grader counts, no entry of comparisons 1 and 2 would agree.

### What turned out otherwise than section 53 expected

**The slice goes by a site's place in its tile, not by its kind.** Every SLICEM site S3.4 measured is the first of its
tile and every SLICEL site the second; the rule named the two layouts by kind, and the measurement could not tell the
one from the other. In the database the first site of a tile has the bits S3.4 found for SLICEM whatever its kind, and
the second those it found for SLICEL; so at the 700 SLICEL sites that are the first of a tile of two SLICEL, the rule's
slice of SLICEL is one bit off at every position. Section 53 named these sites beforehand as not measured and as a
place where the rule might differ; it did not foresee what the database would say there. Nothing measured differs.
The rule is not changed: it is graded as stored.

Nothing else in the database: the lines were where and as section 53 expected them, and their numbers read as it
said.

### What it says, and what it does not

- Every place S3 found for a flip-flop is where a database made in another way has its initial value, and reads as
  loaded in the sense the database's name for it says. The rule's half, word and frame hold at every site of both
  kinds; its column wherever it was measured; its slice at every site in the place of a tile it was measured at.
- It does not say what writing these bits does. Nothing has been written to configuration memory: that is S4.
- One database, one board.

### Checked after the push (2026-12-04)

On the owner's word the documents of the grading were checked step by step after `0d5073e` was pushed. Found, and
corrected in `RESULT.md` and here; section 53 is not edited, by its own word, and what is wrong in it is said here:

1. `grade.json` was not committed before it was read. The grader's first run, to a scratch file, was read; its second
   wrote the stored file. The grader was not changed between them, and the stored file is what it says now, byte for
   byte. The message of `21952b0` ("before it is read") and `RESULT.md` said otherwise.
2. Section 53 names `pl/s3b/design.json` as the build's record; the grader reads `pl/s3b/build.json` and
   `pl/s3a/build.json`, which are.
3. Section 53 holds the frame against "the tile's count of frames (36)"; the grader holds the width of the census's
   column. The database's own count, read by hand afterwards, is 36 at all 2,200 tiles of these types.
4. Section 53 says that no program the mutants mutate has changed since their verdicts. Three mutants of
   `host/s1a_run.py` among S3.3's (list numbers 2041 to 2043, `run s3.3:`) were judged on `6fa3e67`, and the file
   gained S3.4's stages in `59c249a`. What section 55 of `docs/s2_plan.md` asks — a verdict for every mutant — holds;
   the sentence does not. They are run again with the complete set before S4.
5. That `ZINI` is set where a flip-flop's initial value is zero was section 53's expectation, not read in the
   database's files. It was checked afterwards in prjxray's source: the README and `generate.py` of the fuzzer
   `011-clb-ffconfig` (`c9f02d85`), which set it to one minus the initial value (for a latch, the other way).
6. `RESULT.md` said the grader uses 64 lines of initial values for each type of tile; it is 16. And that "every line
   the database has for an initial value is named `ZINI`", which the grader cannot show, as it takes no other.

None of these changes a count.

### Where S3 stands

**S3 is closed.** Five steps on the board (S3.0 to S3.4), two descriptions and a rule of flip-flop state in readback
through PCAP, graded once, at its close, on the owner's word: nothing measured differs; the rule's slice said more than
it measured at the 700 sites above. What S3 did not set out to show is in section 8. What comes next is the owner's:
S4, the first write to configuration memory, needs the owner's word and, before it, the complete set of mutants on the
tree it is written with (`docs/s2_plan.md`, section 35, point 4).
