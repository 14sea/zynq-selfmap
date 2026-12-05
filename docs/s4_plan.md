# S4 — the first write to configuration memory: plan (2026-12-05; agreed by the owner the same day, all thirteen points as recommended — section 13)

S2 found where the cells of LUT RAM and of shift registers lie in configuration memory, by
letting user logic write them and reading configuration memory back. S4 goes the other way:
the prober changes a bit that S2 located, by sending a frame to the device, and the design
is asked through its own registers what the cell holds now. Until now no program of this
project has sent a frame; S4 is the stage for which the proposal (section 6) reserves the
owner's go-ahead.

This document proposes how S4 is cut into steps, what a write is made of, what guards it,
and details the first steps. The later steps are outlined; each gets a proposal of its own
when the step before it has answered. The points for the owner are in section 12. **Nothing
is built before the owner has agreed, and no board run happens without the owner's word for
that step.**

Every statement below about a document was checked against its text on 2026-12-05 (UG470
v1.17, UG585 v1.15), every statement about the prober and the designs against the source at
commit `4145040`, every statement about an earlier project of the owner's against that
project's own record, named with it. Where something rests on general knowledge of the device
family it is marked as that; such things may stand in this document and go into no program
and no judge.

## 1. What S4 is to deliver

The proposal, section 7: "LUT-level read-modify-write with read-after-write, **writing only
bits that S2 located**"; it writes configuration memory; its output is "the first
configuration write; confirms the located bits are LUT content". Section 10 there: "From S4
on configuration memory is written, and only at LUT bits that the project located itself and
that belong to the probe circuit."

What earlier stages left for it:

| left open | where it was said | in S4 |
|---|---|---|
| "Whether writing a located bit changes the LUT" | `docs/s2_review.md`, section 6, item 13 | S4.2 (one cell), S4.3 (every cell of one slice) |
| "A LUT RAM's cells are presumably the cells that hold a LUT's truth table, but nothing in S2 writes them from the configuration side" | `docs/s2_plan.md`, section 10 | the same |
| "Whether these bits are a LUT's truth table, or what a write to them would do" (the shift registers) | `docs/s2_plan.md`, section 37 | S4.4, outlined only |
| "The grading does not show that a write to these bits changes a flip-flop. That is the subject of S4." | `README.md`, the results of S3 | **not in S4 as proposed** — section 9 and point 11 |

What a result of S4 says, if it comes out as hoped: a bit of configuration memory that
followed a cell of the RAM when user logic wrote the cell (S2) also *sets* that cell when it
is written through the configuration port — the design, reading the RAM at that address
through its own register, reads the new value, though user logic has made no write (the
design counts its writes, and the count must not have moved). The read of a `RAM64X1S` is the
LUT's own output for the address on its inputs (the model Vivado ships: the output is the
memory at the address). So the cell is the entry the LUT gives out at that input: that much
"LUT content" can mean from inside the device, and that much S4 claims.

## 2. What is known going in, and what is not

| fact | source |
|---|---|
| "Writes to this register configure frame data at the frame address specified in the FAR register." | UG470, FDRI register |
| WCFG (`00001`): "Writes Configuration Data: used prior to writing configuration data to the FDRI." | UG470, table 5-25 |
| "Any writes to the FDRI register must be preceded by a write to this register. The provided IDCODE must match the device's IDCODE." STAT bit 15, `ID_ERROR`: "Attempt to write to FDRI without successful DEVICE_ID check." | UG470, IDCODE register; table of STAT |
| CRC register: "Writes to this register are used to perform a CRC check against the bitstream data. If the value written matches the current calculated CRC, the CRC_ERROR flag is cleared and startup is allowed." RCRC (`00111`): "Resets the CRC register." | UG470 |
| UG470's sample bitstream writes, in this order: RCRC, …, IDCODE, …, FAR, CMD WCFG, NOOP, FDRI (a type-1 header of count 0 and a type-2 header with the count), the data, the CRC register, …, GRESTORE, DGHIGH/LFRM, START, …, DESYNC | UG470, table 5-19 (a whole configuration, of another part) |
| "Configuration data coming from the FDRO register passes through the frame buffer. … One extra frame is read to account for the frame buffer." | UG470, readback. **Of a write it says nothing of the kind that I found** |
| GRESTORE (`01010`): "sets/resets (depending on user configuration) IOB and CLB flip-flops" | UG470, table 5-25 |
| CTL0 bit 8, `GLUTMASK_B`: "Masks any changeable memory cell readback value" — of readback; nothing is said of writes | UG470, table of CTL0 |
| COR1 bit 8, `RBCRC_EN`: "Enables continuous readback CRC"; with `RBCRC_ACTION` set to correct, "the bit in error is fixed and written back to the frame"; "The hardware golden CRC is automatically regenerated after any write to FDRI" | UG470, table 5-33; chapter 8 |
| The path without decryption "can be used for configuration and reconfiguration of the PL"; "To transfer boot images and bitstreams to the PL through the PCAP interface, the destination address must be `0xFFFF_FFFF`" | UG585, PCAP bridge |
| The prober sends every command stream of a read in exactly that way already (a DMA transfer from DDR to `0xFFFFFFFF`), tens of thousands of times on this board; it runs with the data cache off and holds that as a gate | `prober/sm_core.c`; S1 to S3 |
| Under `s2a`: IDCODE reads `0x13722093`, CTL0 `0x00000501`, STAT `0x46107ffc`, COR0 `0x02003fe5` | S2.0, S2.1, S3.0 |
| The 256 cells of `s2a`'s LUT RAM are the 32 bits of words 61 and 62 of the frames `0x00401220` to `0x00401223`; the 256 places of its shift registers are in `0x00001820` to `0x00001823`, words 40 and 41 | S2.3, S2.4 (`ram_map.json`, `srl_map.json`) |
| **A frame was written through PCAP on this board, `17A6`, and read back as written**: one frame at `0x00400A20` with a second frame after it in the same FDRI write (the frame at the next address, as it was), by a stream of 231 words — eight dummy words, sync, NOOP, RCRC, two NOOPs, IDCODE `03722093`, WCFG, NOOP, FAR, FDRI of 202 words, DESYNC, four NOOPs; no CRC word, no GRESTORE, START or LFRM. `D_P_DONE` came, no error bit, `PCFG_DONE` stayed, `devcfg.CTRL` was not touched, STAT afterwards `0x46107ffc` (`CRC_ERROR` clear), and the second frame of the write "neither corrupted nor was corrupted" | zynq-psmap `0bd984f`, `docs/p1_findings.md`, `evidence/p1_17A6_2026-08-29-01/` (2026-08-29; host-driven through U-Boot, a carrier design, and a third reader — JTAG — agreeing) |
| Such a write, of LUT content in a column the carrier does not use, and its readback left what could be read of the running carrier as it was: eight words of state at fifteen samples, none differing, and the rate of a counter | zynq-psmap, `docs/p2_findings.md` (2026-08-29); zynq-psoracle, `docs/l2_findings.md` (2026-08-30) |
| Three writes of several frames each, in one session on this board with the data cache off, landed frame for frame, read back so through PCAP and through JTAG, and the later did not disturb the earlier | zynq-psoracle, `docs/l3_findings.md` |
| A write stream prepared with the data cache on was sent stale: "`D_P_DONE` set, no error bits", and nothing had been configured — "'WRITTEN' from devcfg … says nothing about whether configuration happened" | zynq-psoracle, `docs/l3_findings.md` |
| Two sets of frames at addresses not next to each other, sent in one session through ICAP on another board, were committed to the wrong address and the design had to be loaded again | zynq-xpart, `docs/m7_plan.md` |
| On another board and through ICAP, frames whose only fault was their check word were applied | zynq-xpart `74208fa`; `board_shortlist_2026_11`, `p1p2/P1P2_RESULT.md` |

Every write those earlier projects made went to addresses taken from prjxray-db, wrote the
content of LUTs used as logic in a design made for the purpose, and computed the frame's check
word anew by a program copied from prjxray. None of that is used here. What is taken from them
is the form of the stream and the list of what went wrong.

Not known:

- **Whether a cell of LUT RAM takes a write from the configuration side at all** while the
  design runs, and whether the design then reads the new value. Nothing in UG470 that I found
  says so or denies it. Every earlier write of ours changed LUTs used as logic.
- **Whether a frame sent back as it was read is the frame as it was.** That readback gives
  every bit as it would have to be written is assumed by the method and not shown. (UG470
  describes a mask file for comparing readback with a bitstream, so some bits do not read as
  written; which, it does not say. S2 saw the RAM's own cells read as they are.)
- **What the device makes of a frame whose content was changed and whose other words were
  not.** Our programs know of no check word and compute none. Bit 5 of `devcfg.INT_STS`
  (`docs/s2_review.md`, section 6) has shown after reads of frames one to a few cells away from
  what was loaded; a changed frame will be such a frame.
- **Whether the second frame of an FDRI write is itself written.** In zynq-psmap's run it
  was the frame already there, so the run cannot tell. (That the last frame sent stays in a
  buffer and is not written is general knowledge of the family, and what UG470 says of
  readback; no program here may lean on it.)
- **What COR1 holds** — whether the device reads itself back in the background and corrects
  what it finds. Our builds do not ask for it; the register has never been read.
- **What a write does to the rest of the design**: the other cells of the RAM, the shift
  registers in another column, the counter, the AXI front.
- **What a wrong CRC word does to a running device.** Not tested by anyone here, and S4
  sends no CRC word.

## 3. A device takes whole frames — what "only bits that S2 located" means

A write through FDRI is 101 words for an address: there is no writing of one bit. So the
sentence of the proposal can only mean this, and I put it to the owner in these words
(point 3):

- **Only located bits are changed.** A frame that is sent differs from the frame that was
  read at that address a moment before in bits that S2 located as cells of the loaded design's
  own LUT RAM, and in no other bit.
- **Every other bit is sent as it was read**, the words of other rows and the word in the
  middle among them. Whether sending a bit as read leaves it as it was is the first thing S4
  asks (S4.1), with no bit changed at all.
- **Only frames in which S2 found cells are sent**: for `s2a`, the four frames `0x00401220`
  to `0x00401223`. No other address is ever the target of a write.

The prober never sends frame data from anywhere but its own read of that address in the
same run — nothing from the host, nothing from a file, nothing computed. The host's part is a
list of places that may be flipped.

## 4. The method, in outline

1. **One write is five things, always in this order.** Read the frame F and the frame after
   it, in one read. Read both again: the two readings must be the same word for word, or
   nothing is written. Build the stream from the second reading: frame F with the flips the
   host's list names, then the frame after it exactly as read. Hold the stream to the guard
   (section 7) and send it. Read both frames again: they must be what was sent.
2. **The second frame of the write is the frame at the next address, as read** — as in
   zynq-psmap's run. Whatever the device does with a second frame, what can land at the next
   address is what was there. S4's first targets are chosen so that the next address is also
   one of the RAM's four frames.
3. **One address a session**, from sync to DESYNC, and one session a write (the incident of
   zynq-xpart above).
4. **Around every write the design is asked**: all 64 addresses of the RAM, the 32 of the
   shift registers, the count of writes user logic made, the counter, the identification
   word — before and after. Before the first write and after the last, CTL0, STAT and COR0 as
   in S3, COR1 if point 9 is agreed, and the reference frame.
5. **Nothing changed first** (S4.1): a frame sent back as read. Then one bit (S4.2), there and
   back. Then every cell of the slice (S4.3).
6. **Said beforehand.** For each step its outcomes are listed in its proposal before the
   host side is built, as in S3.
7. **Save first, judge afterwards.** The prober compares only what it must to know whether it
   may go on (section 7); everything is recorded raw, and the host's judge derives every
   statement again from the raw words.

## 5. The steps

| step | the question | PL design | new in it | what is written |
|---|---|---|---|---|
| S4.0 | does the new image do what the old one did, and what does COR1 hold? | `s2a` | the image with the write stage in it, run with no write on its list; one more register read | nothing |
| S4.1 | is a frame taken when sent back as read, and is everything as before? | `s2a` | the first write: `0x00401220`, with `0x00401221` after it; once with the RAM as loaded, once after user logic has written it | one frame, no bit changed |
| S4.2 | one located bit changed: does the cell follow, as the design reads it? | `s2a` | the first changed bit: one cell from 0 to 1 and back, another from 1 to 0 and back | one bit at a time |
| S4.3 | every cell of the slice, from the write side | `s2a` | 256 single writes; the table of S2.3 held against what the design reads | the 256 located bits, one at a time |
| S4.4 | wider: the shift registers; other sites | `s2a`, `s2b` | decided when S4.3 is in | located bits only |

One new thing a step. S4.0 has a new image and no write. S4.1 has the write and no change.
S4.2 has one change. Only S4.3 is a measurement of any size.

**S4.0.** The stage that can write is a new stage of the prober, so the image is new (section
6). Its first run on the board makes no write: a list with no write on it, under `s2a`, one
state of the RAM, the frames of S2.3 read — to be held against what S2.3 stored for that
state. If point 9 is agreed it also reads COR1, one word, as COR0 was read in S3.0. Should
`RBCRC_EN` be set, S4 stops there and what to do is a proposal of its own.

**S4.1.** Two runs, each with one write of `0x00401220` (and `0x00401221` after it), no bit
changed. In the first the RAM is as the bitstream loaded it. In the second user logic has
written the RAM first, so that the frame read and sent back is not the frame that was loaded.
Passing means: the transfer ends as the command streams of a read do, no error bit, STAT as
before; both frames read back as sent; the other two frames of the RAM, the reference frame
and the registers as before; every reading through the design as before, the write count not
moved, the counter gone on. Its outcomes are listed in its own proposal; among them are a
transfer that does not end and a design that no longer answers (the board is switched off and
on, as for any access that hangs).

**S4.2.** One run: a cell that holds 0 is made 1 by a write, the design is read, the cell is
made 0 again by a second write, the design is read; then a cell that holds 1, the other way
round. The cells are chosen by a rule fixed in its proposal, in `0x00401220`. Outcomes to be
said beforehand include: the frame reads back changed and the design reads the old value;
neither changes; another cell changes with it; bit 5 shows or does not.

**S4.3** has the shape of S2.3's singles turned round: for each of the 256 cells one write
and one write back, the design read between. It is the first step that writes
`0x00401223`, whose next address is not one of the RAM's frames; what goes after it in the
write is a point of S4.3's proposal, with S4.1's and S4.2's answers in hand.

**S4.4** is outlined only: the shift registers of `s2a` (S2.4 found every output at two
places, once as it is and once inverted — what the design reads when one of the two is
written and the other not is a question with more than one answer), and the 110 sites of
`s2b`. Whether S4 goes that far, or closes after S4.3, is decided then.

## 6. A write, word for word

The stream zynq-psmap sent on this board, with the address and the data as its only free
parts (point 4):

```
FFFFFFFF x 8      dummy words
AA995566          sync
20000000          NOOP
30008001 00000007 CMD = RCRC
20000000 20000000 NOOP, NOOP
30018001 <id>     IDCODE
30008001 00000001 CMD = WCFG
20000000          NOOP
30002001 <F>      FAR
30004000          FDRI, type 1, count 0
500000CA          type 2, 202 words
<101 words>       the frame at F as read, with the flips
<101 words>       the frame at F + 1 as read
30008001 0000000D CMD = DESYNC
20000000 x 4      NOOP
```

231 words, sent as one DMA transfer the way the prober sends a command stream now.

- **Its order is zynq-psmap's**, WCFG before FAR. UG470's sample has FAR before WCFG. Both
  are orders a document or a board has shown; I recommend the one this board has taken.
- **`<id>`** is what the device gave when its IDCODE register was read in that run, with the
  four highest bits cleared (UG470's table of device codes calls them the revision field,
  which "can vary"); and it must be the word the host's parameter names, `03722093`, the word
  zynq-psmap's write was accepted with.
- **No CRC word** is sent, so there is no word that can be wrong; RCRC at the head as in
  zynq-psmap's stream.
- **Never sent, in S4 or after**: GRESTORE, START, DGHIGH/LFRM, AGHIGH, SHUTDOWN, IPROG,
  MFW, GCAPTURE, RCAP; a write of MASK, CTL0, CTL1, COR0, COR1, MFWR, CBC, or any register
  but CMD, FAR, IDCODE and FDRI. `SEU_EN` is never set; `devcfg.CTRL` is never written.

## 7. The guards

The read-only guard of the prober and the read-only policy of the host's parser stay as they
are and go on being applied to every stream of a read; stages 1 to 9 cannot reach the code
that builds a write, and a test holds that. The write has a guard and a policy of its own,
each written as its read-only counterpart is: the prober's a list of whole words, the host's
by the fields of every header, so that they cannot share a mistake of form.

A write stream is sent only if all of this holds; each is checked on the buffer the transfer
is made from, with nothing between the check and the transfer:

1. **Form**: exactly the words of section 6, in that order and number; the FDRI count is 202.
2. **Address**: F is on the run's list of write addresses (the host's, at most four, each
   inside the read envelope), and F + 1 is inside the read envelope.
3. **Content**: the first frame is the second reading of F but for the flips; each flip is at
   a word and bit the run's list of places allows (for `s2a`: words 61 and 62 of the four
   frames — the host makes the list from `ram_map.json`; the image knows no such number); the
   number of flips is at most what the step allows (S4.1: none; S4.2 and S4.3: one). The
   second frame is the second reading of F + 1, every bit.
4. **The two readings before** agreed, of both frames.
5. **Gates before the first write of a run**, read live: those of stage 9 (PCAP mode, `SEU_EN`
   clear, no loopback, `PCFG_DONE`, the data cache off, the four SLCR words, the design's
   identification); IDCODE as above; CTL0 the word S2 recorded; COR1 the word S4.0 recorded
   (if point 9); no error bit standing.
6. **A budget**: at most so many writes in a run, the host's number inside the image's bound.

After a write the prober itself compares the two frames read back with what it sent. A
difference ends the run there, as do an error bit, a transfer that does not complete,
`PCFG_DONE` dropping, and a reading through the design that is not what the host's list
expects. **After a stop in a run that has sent a write, nothing more is written — no second
try, no writing back of what was there — and the board is switched off and on before
anything else is done with it** (point 7). Every run begins, as now, with the design loaded
anew.

The host: its parser's write policy replays every stream of a result, as it does for reads;
the judge derives the frame that was sent from the two readings and the list, and holds the
recorded stream, the readings after, and every reading through the design to it. The twin
gets a model of a write, with a switch for each outcome a step names beforehand — a write
that is not taken, one that lands at the next address too, one that disturbs another cell, a
RAM that does not follow, each error bit.

## 8. The discipline in S4: what stays and what changes

**Stays.** The four fixed points of the proposal's section 6. Save first, judge afterwards; a
stop is a stop; no board run without the owner's word for that step. Closed-book as before:
UG470 and UG585, our own designs, our own earlier measurements; no bitstream is parsed, no
report of Vivado opened, no database consulted; the tests that keep the database's name and
the part's numbers out of the programs are extended to the programs of S4. No capture: `s2a`
and `s2b` have no `CAPTUREE2`. Bit 5 is recorded after every read and cleared alone.

**Changes, each for the owner to accept:**

- *The prober sends frames* (sections 3 to 7).
- *The prober compares*, where until now it only recorded: the readings before a write with
  each other, the readings after with what was sent. It needs this to know that it must not
  go on. The judge trusts none of it.
- *The complete set of mutants* (`docs/s2_plan.md`, section 35, point 4): due before the
  first write. I propose (point 8) that it is run once, on the tree in which the image of S4
  is built and reviewed, **before S4.0** — the image that goes on the board in S4.0 has the
  write stage in it, and S4.1 and S4.2 are meant to use the same image. After any later
  change: the mutants of what changed, and again every mutant of the prober and of the write
  guards. The list has 2,286 today (one of them equivalent, `docs/s3_plan.md`, section 47);
  on the owner's server, at the rate measured there, of the order of a day and a half, and
  where it runs is the owner's choice as before.
- *Grading.* S4 finds no new place: every bit it writes was graded in S2. There is nothing
  to hold against the database, and I propose none (point 12). What S4 shows stands on the
  device's own evidence.

## 9. What S4 will not show

- That a write is harmless at any frame but those it wrote, or that readback gives every bit
  of any other frame as it has to be written.
- LUTs used as logic, the SLICEL sites: S5.
- **Flip-flops.** S3 found the cells that take a captured state. By UG470 they are the cells
  that program a flip-flop's initial state, and that state is given to the flip-flop by
  GRESTORE, which this project never sends. A write of such a cell could be read back and
  nothing more; it would be a write of a bit of a design that does not show what the bit
  does. I propose to leave it out (point 11) and to correct the sentence of the README that
  names S4 for it.
- What a wrong CRC word does; a write with no second frame; a write of more than one address
  in a session.
- Another die.

## 10. Risks

- **A frame at a wrong address, or data that is not that address's own**, is how a write
  could do harm: bits S4 knows nothing of would be set to values not meant for them, routing
  among them, and two drivers on one wire is the damage the proposal's section 2 names. What
  stands against it: the only data a write can carry is the prober's own reading of that
  address and the next, made twice and compared; the address comes from a list of at most
  four; the guard checks the buffer that is sent; and the first write changes nothing.
- **The four frames themselves.** At every site S2 measured in such a frame, the two words of
  the site are cells of its four memories and nothing else (S2.5, 110 sites). Of the word in
  the middle of a frame S2 says nothing. (General knowledge, for this document only: these
  frames hold LUT content and that word the frame's check bits.) No bit of them is sent
  otherwise than read, but for the located ones.
- **A wedged configuration interface, a design that no longer answers, a PS that hangs**: by
  the proposal's section 10 not damage — switch off and on, load again. `fpga loadb` clears
  the whole configuration before it loads; nothing a run wrote outlasts the next run's load.
- **The check word.** A frame with one cell changed and the rest as read may raise bit 5 at
  the next read of it, as frames changed by user logic do. If it raises anything else, or if
  the device refuses the frame, that is an outcome of S4.2, and a stop.
- **Background readback**, if COR1 turns out to enable it: S4 stops at S4.0.

## 11. What it costs

- **Host:** a new stage of the prober (a third mark in the list of accesses, the write list,
  the generator, the write guard, the comparisons) and so a new image; every test
  that pins the image or holds a stored run against a set built today has to be looked at
  (as in S3.0). The parser's write policy; the twin's model of a write; a judge and a set for
  each step, the chain for S4.3; tests and mutants; an external review before each board
  step. No new design: `s2a` is on the card.
- **Mutants:** the complete set once (section 8), then by the rule.
- **Board:** S4.0 one short run; S4.1 two; S4.2 one; S4.3 of the size of S2.3, under an hour.

## 12. For the owner

1. **S4 is begun**: the go-ahead the proposal reserves for the first stage that writes
   configuration memory. It covers the plan; every board run still needs the owner's word.
2. **The cut into steps** (section 5): S4.0 the new image with no write, S4.1 a frame sent
   back as read, S4.2 one bit, S4.3 the slice, S4.4 wider — the last three each with a
   proposal of its own.
3. **What "only bits that S2 located" means** (section 3): only located bits are changed;
   every other bit of a frame is sent as it was read a moment before; only the frames in
   which S2 found cells are ever sent.
4. **The stream** (section 6): zynq-psmap's, word for word but for the address and the data;
   no CRC word; the list of what is never sent.
5. **The second frame of a write** is the frame at the next address, as read; one address a
   session. *The other way:* a frame of zeros, as a pad is in a bitstream — I advise against
   it: if the device did write it, it would clear a frame.
6. **The design**: `s2a` as it is, for S4.0 to S4.3; the first target `0x00401220`.
7. **After a stop in a run that wrote**: nothing more is written, nothing is put back, the
   board is switched off and on.
8. **The complete set of mutants once, before S4.0**, on the tree with the image of S4 built
   and reviewed; then the rule of section 8. *The other way:* now, on the tree as it is, and
   again before S4.1 — twice the cost for a tree that has no write in it.
9. **COR1 is read** in S4.0, one word, and added to the registers a stage may read. *The other
   way:* leave it; our builds do not ask for background readback, and S1 to S3 have read the
   whole device many times without a sign of it.
10. **The prober compares and stops** (section 7), which it has not done before.
11. **Flip-flop cells are not written in S4** (section 9); the README's sentence is corrected
    with a dated note.
12. **No grading of S4**; whether what S4.3 shows is written in the copied schema's form
    (the proposal's section 4 keeps it "for the stage that shows what its relation claims")
    is a point of S4.3's proposal.
13. **Documents**: UG470 and UG585 as before; the records of zynq-psmap, zynq-psoracle and
    zynq-xpart named in section 2, as records of what a board did; Vivado's simulation model
    of `RAM64X1S`. No other document.

If this is agreed, the proposal gets its dated notes (the head, section 7's row of S4), this
document a section of decisions, and the next thing written is the proposal of S4.0 and S4.1
in detail — the stage, the lists, the outcomes said beforehand — before anything is built.

## 13. Decisions (owner, 2026-12-05)

The owner: all thirteen points of section 12 as recommended.

1. **S4 is begun.** This is the go-ahead the proposal's section 6 reserves for the first stage
   that writes configuration memory. It covers this plan; every board run needs the owner's
   word for that step, as before.
2. **The steps** as in section 5: S4.0, S4.1, S4.2, S4.3, S4.4; the last three each with a
   proposal of its own.
3. **"Only bits that S2 located"** means what section 3 says: only located bits are changed;
   every other bit of a frame is sent as it was read a moment before; only the frames in which
   S2 found cells are ever the target of a write.
4. **The stream** of section 6: zynq-psmap's, word for word but for the address and the data;
   no CRC word; nothing of the list of what is never sent.
5. **The second frame of a write** is the frame at the next address, as read; one address a
   session.
6. **The design** `s2a` as it is, for S4.0 to S4.3; the first target `0x00401220`.
7. **After a stop in a run that wrote**: nothing more is written, nothing is put back, the
   board is switched off and on.
8. **The complete set of mutants once, before S4.0**, on the tree with the image of S4 built
   and reviewed; after that the rule of section 8.
9. **COR1 is read** in S4.0, one word, and added to the registers a stage may read.
10. **The prober compares and stops** as section 7 says.
11. **Flip-flop cells are not written in S4.** The README's sentence that named S4 for them
    has a dated note.
12. **No grading of S4.** Whether what S4.3 shows is written in the copied schema's form is a
    point of S4.3's proposal.
13. **Documents**: UG470, UG585, the records of zynq-psmap, zynq-psoracle and zynq-xpart named
    in section 2, and Vivado's simulation model of `RAM64X1S`.

The proposal has its dated notes (the head, section 6, section 7's row of S4). Nothing is
built yet. What is written next is the proposal of S4.0 and S4.1 in detail, as a section
here, for the owner; only after it is agreed is the host side built.

## 14. S4.0 and S4.1 — the new image, and a frame sent back as read (proposal, 2026-12-05; agreed the same day — section 15)

This section is the proposal section 13 announces. Nothing of it is built. Every statement about the prober is
checked against the source at `f2c5304` (`prober/sm_core.c`, `run_s9`, `read_op`, `s8_read`, `dma`; `prober/sm.h`),
every one about the design against `pl/s2a/`, every one about S2.3's runs against `host/s2_3_states.py` and what it
prints. The points for the owner are at the end.

### What the two steps ask, and what they cannot

**S4.0**: does the image that has the write stage in it do, with no write on its list, what the image before it
did; and what does COR1 hold under `s2a`?

**S4.1**: is the stream of section 6 taken by the device when the frame in it is the frame just read — the
transfer ends, no error bit stands, STAT is what it was — and is everything S4.1 looks at afterwards as it was
before: the two frames of the write, the rest of the RAM's column, the shift registers' column, the registers, and
the design as it answers from its own side?

**What S4.1 cannot show: that anything was written.** A frame sent back as read and taken leaves the same
readings as a frame sent and ignored. zynq-psoracle's stale stream (section 2) ended "`D_P_DONE` set, no error
bits" with nothing configured. So S4.1's pass says: this stream does no harm that S4.1 can see. That a write
lands is S4.2's to show, with one bit.

### Stage 10

A new stage of the prober: stage 9 (the host's list of accesses to the design, the host's list of reads) with a
third mark.

- **The mark.** Among the entries of a state before its `MARK_FRAMES`, an entry `MARK_WRITE` may stand, with the
  number of an entry of the *write list*. A list with no such mark makes the accesses and the reads stage 9 would
  make.
- **The write list** (the host's, beside the two lists there are): for each write the address F, and the flips —
  none, or one: a word of the frame and a bit of it.
- **The run's bounds**, the host's words inside the image's own: the addresses that may be written (the image: at
  most four), the places that may be flipped — an address, a word, a mask of its bits (the image: at most eight),
  the number of writes (the image: at most 128), the flips of one write (the image: at most one). The word the
  IDCODE register must read without its four highest bits; the words CTL0 and COR1 must read.
- **At a `MARK_WRITE`**, in this order, each a record of the result:
  1. the frames at F and F + 1, in one read (reading A);
  2. the same again (reading B). **A and B differ in any word of the two frames: the run ends, nothing is sent.**
  3. The stream of section 6 is built in the buffer the transfer is made from: frame F of reading B with the
     flip, frame F + 1 of reading B. The write guard is held to that buffer (form, address, content against
     reading B and the places, the budget), and the transfer is queued with nothing between. The record: the
     stream as it stood in the buffer, the guard's word, the status and the polls of the transfer.
  4. the frames at F and F + 1 again (reading C). **C is not what was sent, in any word: the run ends.**
  5. STAT, one word. **It is not what STAT read before the first state: the run ends.**
- **Before the first state and after the last**, where stage 9 reads CTL0: IDCODE, CTL0, STAT, COR0, COR1, a word
  each. The gates of a write (section 7, point 5) are held when the first `MARK_WRITE` is met, against the words
  read before the first state; a run with no write is held to none of them — S4.0 can read a COR1 nobody has
  seen.
- **After a write, the configuration port is asked before the design is.** Reading C and STAT come first; each
  transfer holds `PCFG_DONE` as every transfer does. Only when they have passed is the next entry of the list
  made. If the PL has lost its configuration, no access to the design is tried.
- **Nothing else changes.** Stages 1 to 9 are as they are and cannot reach the code that builds or sends a write
  (a test). The read-only guard gains one header, COR1's (`2801C001`), and nothing else; the host's read-only policy
  gains COR1 among the registers a stage may read. The write guard is a function of its own.

### The runs

All under `s2a`, loaded anew before each. The list of reads, for each state: the RAM's column as S2.3 read it
(twelve reads of three frames, `0x00401200` to `0x00401223`), and for S4.1 the shift registers' column the same way
(`0x00001800` to `0x00001823`) — 36 frames each, as the census has them.

**S4.0, the set `s4_0`: no write.** One state: the first state of S2.3's code run, made as that run made it — the
RAM written to all zero through the design and read back, the counter, the frames, the RAM again, the count of
writes, the shift registers. The judge holds the 36 frames to what S2.3's code run stored for that state
(`evidence/s2_3_17A6_2026-11-23/run00`), word for word, and the registers to what S2 and S3 read; COR1 has no
known answer and is the finding.

**S4.1, the set `s4_1a`: the first write, the RAM as loaded.** Nothing writes the RAM (`s2a` loads it with zero;
the design's count of writes must read 0 throughout). Three states:

- *State 0, before.* The RAM read at all 64 addresses, each must read 0. The shift registers' outputs at all 32,
  each must read what the design loads. The count of writes must read 0. The counter read twice. *The frames are
  read.* The same readings again.
- *State 1, the write.* The same readings. **`MARK_WRITE`: F = `0x00401220`, no flip.** The same readings — the RAM
  and the shift registers must read as before, the count of writes 0; the counter is recorded. *The frames are
  read.* The same readings again.
- *State 2, after.* As state 0.

**S4.1, the set `s4_1b`: the frame is not the frame that was loaded.** As `s4_1a`, but state 0 begins by writing
the RAM through the design to S2.3's code state 0 (every cell holds bit 0 of its number), and every reading of
the RAM is held to that state, the count of writes to 64. The frame read at `0x00401220` and sent back then
holds cells user logic set.

"Must read" is the prober's own check (`A_EXPECT`), as in stage 9: the first reading that is not so ends the run
and nothing more is accessed. In `s4_1a` and `s4_1b` the run may write one address, one time, and **no place may be
flipped at all**: the list of places is empty, so a flip on the write list is refused by the image whatever the
host sent.

The judges are new (`s4_0_judge`, `s4_1_judge`). From the raw words: the stream that was sent is derived again from
reading B and held to the record of it, word for word, and replayed through the host's write policy; A against B,
C against what was sent; every frame of the two columns in state 0, state 1 (after the write) and state 2, bit
for bit; the log of accesses against the list; the counter going on in every state; the ten register words; every
status word, the two bits that record an edge of INIT (`devcfg.INT_STS` bits 0 and 1) and bit 5 among them.

### What may come out, said beforehand

*S4.0:*

1. **Pass.** The frames are S2.3's, the registers the known words, COR1 has `RBCRC_EN` clear. (UG470's sample
   writes COR1 as zero; what ours reads is not known.)
2. **COR1 has `RBCRC_EN` set.** The run passes — the judge has no known answer for COR1 — and that is its finding.
   S4 stops (section 5); what next is a proposal of its own.
3. **COR1 is not zero elsewhere.** A finding, recorded; S4.1 waits for the owner.
4. **The read of COR1 does not deliver a word, or raises an error bit.** The run ends there as any register read
   does. A finding: the register is taken off the list again or S4 is thought over, the owner's choice.
5. **A frame differs from S2.3's, or a register from its known word.** The judge fails the run. Something changed
   between the images or on the board; nothing is written until it is understood.

*S4.1, either run:*

6. **Pass.** No error bit, STAT as before, both frames as sent, the columns bit for bit as in state 0, the design
   as before. S4.2 is proposed.
7. **The guard refuses the stream** (nothing is sent). A fault of ours, in the host's lists or the prober.
8. **A gate fails at the first mark** — IDCODE, CTL0 or COR1 is not the word named, an error bit stands. Nothing is
   sent.
9. **A and B differ.** Nothing is sent. A frame of the RAM is not still though nothing writes it: a finding, and
   S4 does not go on until it is understood.
10. **The transfer does not end, or ends with an error bit, or `PCFG_DONE` drops.** The run ends there; no access
    to the design follows. The board is switched off and on. A finding of weight: the stream this board took in
    2026-08 is not taken here. S4 stops.
11. **C is not what was sent.** The run ends there, every record taken; the judge lists the bits. With no bit
    changed by us this means a frame cannot be sent back as read, or the write did not land where it was sent.
    S4 stops as planned.
12. **STAT after the write is another word.** The run ends there. `ID_ERROR` would say the IDCODE word was not
    taken (and so, by UG470, the frame was not); `CRC_ERROR` that a check we did not ask for failed.
13. **An edge of INIT is recorded in `INT_STS`** (bits 0 or 1) after the write. The prober does not stop for it —
    they are not error bits of a transfer — and the judge fails the run. UG470 has INIT_B fall on a CRC error.
14. **A reading through the design is not as before** — a cell of the RAM, an output of the shift registers, the
    count of writes, the identification. The prober stops at that reading. A write disturbs the design.
15. **An access to the design after the write does not return.** The prober says `SM10 start` and nothing more;
    the result is lost with the power. The console log and the fact are stored. A finding of weight; S4 stops.
16. **The counter did not go on, or went back.** The judge fails the run: the design was reset or its clock
    stopped.
17. **A frame of the two columns outside the write differs after it**, or a frame differs between state 1 and
    state 2. The judge fails the run and lists the bits.
18. **CTL0, COR0, COR1 or IDCODE at the end is not what it was at the start.** The judge fails the run.
19. **The reference frame differs at the end.** A health stop, as in every stage.
20. **Bit 5 shows where S2 did not see it** — after a read of a frame whose content S2 read without it. Recorded
    and cleared alone as always; the run passes, and it is reported with the result before S4.2 is proposed.
    Nothing rests on bit 5.

### The twin

- **A model of a write.** A stream of the form of section 6 changes the twin's frame at F to the first frame of
  the data; where the twin's map says a bit of that frame is a cell of the RAM, the RAM as the twin's design reads
  it follows. The twin's STAT, and its IDCODE check: a stream with another IDCODE word sets `ID_ERROR` and writes
  nothing.
- **A switch for each outcome the prober or the judge can meet**: a write that is not taken (11 cannot be met by
  it with no flip — that is S4.2's use of the switch); one that also writes the second frame to F + 1; one that
  changes another bit of F, of F + 1, of another frame of the column (11, 17); a frame that reads otherwise the
  second time (9); a transfer that does not end, each error bit, `PCFG_DONE` gone (10); STAT changed (12); an edge of
  INIT (13); a cell or an output changed, the count moved (14); a counter that stands (16); a register changed at
  the end (18); bit 5 (20). An access that never returns (15) is the pretend board's, in the run script's tests.
- **COR1's default in the twin: `F0000000`** — bits UG470's table has reserved, so that a result of the twin cannot
  be taken for a board's by its COR1, as its COR0 is `F2003FE5` (`docs/s3_plan.md`, section 17). `RBCRC_EN` clear:
  the twin's default is a device that does not read itself back.

### What has to be built, and in what order

1. The prober: stage 10, the write's generator and guard, the comparisons, COR1's read. The host's write policy
   and COR1 in the read-only one. The twin. **The image is new**; the tests that pin the image, and those that
   hold a stored run against a set built today, are looked at first (as in S3.0).
2. The three sets and their lists, the two judges, the run script's entries. `tests/test_s2_numbers.py` extended to
   the programs of S4. Tests; mutants of everything new and changed, each caught by a rule of the tool.
3. The "as built" section here; the owner's review, an external one with it.
4. **The complete set of mutants** on that tree (section 13, point 8), on the owner's server unless the owner says
   otherwise; its record to `evidence/host_checks/`.
5. On the owner's word: S4.0 on the board. Its result stored, read, reported.
6. On the owner's word: S4.1.

The image is meant to serve S4.2 and S4.3 as it stands — the flip, the places and the budget are in it from the
start, and tested from the start. If a later step needs it changed, section 8's rule holds: the mutants of what
changed, and again every mutant of the prober and of the write guards.

Board time: S4.0 one short run; S4.1 two. Minutes.

### What S4.0 and S4.1 will not show

- That a write lands (above).
- That a write leaves alone what was not read: every frame outside the two columns. A pass over all of block type
  0 after a write is a chain of runs, each with a write of its own; whether one is made is a point of S4.3's
  proposal, when a write has been shown to land.
- That the second frame of the stream is or is not written: it is what was there either way.
- Anything of a write while the design is being written or read by user logic: every write here is made with the
  design idle, between two accesses.

### For the owner

1. **The cut**: S4.0 one run (`s4_0`, no write); S4.1 two runs (`s4_1a`, the RAM as loaded; `s4_1b`, the RAM set by
   user logic to S2.3's code state 0 first). I recommend it. *The other way:* `s4_1a` alone, leaving a frame that
   differs from the loaded one to S4.2, where it would be met together with the first changed bit.
2. **Stage 10** as above: stage 9 with a mark for a write; at the mark two readings, the comparison, the stream,
   the guard, the transfer, a third reading, STAT.
3. **The image's bounds**: four addresses, eight places, 128 writes a run, one flip a write. **S4.1's sets: one
   address, one write, no place.**
4. **The prober ends the run when STAT after a write is not STAT before it** — one comparison more than section 7
   named. I recommend it: a changed STAT after a write is nothing a further write should follow.
5. **After a write the configuration port is asked first**, the design only after it has answered.
6. **What is read around a write**: the RAM's column and the shift registers' column, 72 frames, before and
   after; not all of block type 0. I recommend it for S4.1; the wider pass is put off as said above.
7. **S4.1 cannot show that a frame was written**, and is not asked to.
8. **The twin's COR1 `F0000000`.**
9. **Bit 5 in a new place is reported and is no stop** (outcome 20).
10. **Words for the board**: S4.0 on one. S4.1 on one: `s4_1a`, and `s4_1b` only if `s4_1a` passed, its result
    stored and committed first — otherwise the report and nothing more. *The other way:* a word for each of the
    three runs.

If this is agreed, the host side is built in the order above, and its "as built" section is what the owner sees
next. Nothing goes on the board before the review, the complete set of mutants, and the owner's word.

## 15. Decisions on S4.0 and S4.1 (owner, 2026-12-05)

The owner: all ten points of section 14 as recommended.

1. **The cut**: S4.0 one run (`s4_0`, no write); S4.1 two runs, `s4_1a` (the RAM as loaded) and `s4_1b` (the RAM set
   by user logic to S2.3's code state 0 first).
2. **Stage 10**: stage 9 with a mark for a write; at the mark two readings and their comparison, the stream, the
   guard, the transfer, a third reading and its comparison, STAT.
3. **The image's bounds**: four addresses, eight places, 128 writes a run, one flip a write. S4.1's sets: one
   address, one write, no place.
4. **The prober ends the run when STAT after a write is not STAT before it.**
5. **After a write the configuration port is asked first**, the design only after it has answered.
6. **Read around a write**: the RAM's column and the shift registers' column, before and after; not all of block
   type 0. The wider pass is a point of S4.3's proposal.
7. **S4.1 is not asked to show that a frame was written.**
8. **The twin's COR1 is `F0000000`.**
9. **Bit 5 in a new place is reported and is no stop.**
10. **Words for the board**: S4.0 on one; S4.1 on one — `s4_1a`, and `s4_1b` only if `s4_1a` passed and its result is
    stored and committed.

The host side is built next, in the order section 14 gives. Its account follows here as a section "as built"
before anything is put to the owner for review.
