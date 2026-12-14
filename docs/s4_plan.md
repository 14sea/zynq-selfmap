# S4 — the first write to configuration memory: plan (2026-12-05; agreed by the owner the same day, all thirteen points as recommended — section 13)

**S4 is closed (the owner, 2026-12-14; section 77).** Everything below this paragraph is in time sequence and is
left as it was written; a later section may correct an earlier one. Done on the board: S4.0 and S4.1 (sections
19 to 23), S4.2 (sections 29 and 30), S4.3 (sections 35 to 40), the question of bit 5 of the status as far as it
was taken (sections 41 to 48), S4.4a and S4.4b (sections 57 and 58), S4.4c and S4.4d (sections 61 and 62), round
1 of S4.4e (section 67), and round 2: one stored run of S4.4c made again with the new image, which came out the
same (section 73); the run that asks whether the second frame of a write's stream is written — it is not, at the
one place asked (section 74); and the six runs for the other 140 places of the shift registers — the twelve keep
a write, no write to an inverted place stays (sections 75 and 76). 1,833 write streams in all. S4.4f was not
made: its question goes to S5 as a sample of SLICEM sites (section 71). S4 is not graded (section 13, point 12).
Not answered by S4: what raises bit 5. Section 77 says what S4 shows and what it does not.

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

## 16. S4.0 and S4.1 as built (2026-12-05; host side, nothing on a board yet)

*(A review of this commit found faults, and the image, the judge and the counts of this section are no longer the
tree's: section 17. This section is left as it was written.)*

What sections 14 and 15 asked for: the stage that can send a frame, with its guards; COR1 read; the lists and sets of
the three runs; the judge; the run script's part; the twin.

**Nothing of it has run on a board, and the mutant tool has judged none of the new mutants.** The whole suite has
passed on this tree and in a copy made as the mutant tool makes its own, and every new mutant has been screened by
its nearest tests, one at a time — see "Tests" and "Mutants" below for exactly what was run, and for what went wrong
on the way.

### What was built

- **The prober** (`prober/sm.h`, `prober/sm_core.c`).
  - *COR1*: the read header `W_RD_COR1_1` = `2801C001` (UG470's table 6-1 with COR1's address `01110` of table 5-23, one
    word); `REG_COR1` the sixth choice of a register read; the read-only guard takes that header as the sixth of its
    list and nothing more.
  - *The words of a write*: `sm_write_head` (the 23 words before the two frames) and `sm_write_tail` (the six after
    them), section 6's stream word for word. Five words are new to the image and belong to a write alone: the header
    that writes IDCODE (`30018001`), the FDRI header of count 0 (`30004000`), the type-2 header with 202 words
    (`500000CA`), and the two commands RCRC and WCFG.
  - *The write guard* `sm_guard_write`: every word of the buffer that is not frame data held to the word it must be,
    by its place, read from the buffer the transfer is made from. *The bounds* `write_bounds`: the address on the
    block's list; the flip one a place allows; the first frame reading B's but for that one bit; the second frame
    reading B's, every bit.
  - *Stage 10*: `run_s9` runs both stages. A list with no write mark makes the accesses and the reads stage 9 makes,
    with the five registers read where stage 9 reads CTL0 (a test holds the log and the frames of the two to each
    other). At a `MARK_WRITE`: `write_op` — reading A, reading B and their comparison, the gates, the buffer built,
    guard and bounds, the transfer, the stream copied into the record as it stood in the buffer, the status after
    it (bit 5 cleared alone where it shows, as after a read of the list), reading C and its comparison, STAT and
    its comparison. Five records a write.
  - *What the stage refuses before anything is touched*: a write mark after the frames of its state, with an offset,
    naming an entry the list has not, or not as many marks as word 20 says; an IDCODE word with one of its four
    highest bits; a block without its magic, with no address or more than four, with an address that is not inside
    the envelope with the one after it, with more than eight places, a place at an address it does not name or at a
    word a frame has not, with no entry or more than 128, an entry at an address it does not name, a flip no place
    allows; a result that would not lie in its area with the records of the writes counted. Stage 9 takes none of
    this: a write mark in its list, or one of the words 20 to 23 set, is a refusal as before.
- **A new image**: 23,256 bytes, sha256 `f553280390db577f4a794bde828d8f6c9edb57002c940db3482c1dd30d070fd7`, crc32 `1fd70230` (S3.0's was 19,260 bytes, `18cd254d…5557`).
  Pinned in `tests/test_prober_s4.py` and nowhere else by its hash.
- **The reader** (`host/packets.py`): COR1 is the sixth register a read-only stage may read one word of.
  `write_problems`: the one stream a write may be, read by the fields of its headers — eight dummy words and the
  sync word; then RCRC, the IDCODE word, WCFG, an address of the run's, the FDRI header of count 0, a type-2 header
  with the words of two frames, DESYNC, with the no-ops where the plan has them and nothing before, between or after.
  The read-only policy is as it was and refuses that stream.
- **The lists** (`host/s4_1_states.py`): the three runs — `none` (S2.3's first state, made by the program that made
  it then), `loaded`, `set` — their accesses, reads and write block. The address a run writes is not written in any
  program: it is the first of the frames in which the stored `ram_map.json` has cells, and the census must have a
  frame with cells next (on the board's records: `0x00401220`, `0x00401221` — a test).
- **Three sets** (`tests/test_prober_image.py` writes them): `s4_0`, `s4_1a`, `s4_1b`, each with its three lists; the
  IDCODE word and CTL0 are what S3.0 read under `s2a` (its stored verdict, read by `s1a_run.registers_read`); the word
  for COR1 is zero in all three as written.
- **The judge** (`host/s4_judge.py`; `host/s4_0_judge.py`, `s4_1a_judge.py`, `s4_1b_judge.py` say each run's layout). The
  stage's part is written anew and not put into the judge of stage 9, so that nothing a stored run of S2 or S3 is
  judged by has changed. Every record from its raw words as there; and of a write: **the stream made again** from
  reading B, the write list and the IDCODE read before the first state, held word for word to the record's and read
  by `write_problems`; A against B, C against what was sent, STAT, the gates worked out again; a code of a write
  (`0x40` to `0x44`) on a record is taken only where the records before it earn it; what the header says against what
  the records and the log imply. The step's part: the lists and the block the step's own; the RAM as the design
  reads it worked out from the log's own writes (nothing is taken from what the list expects); the shift registers,
  the count of writes, the counter; the five registers before and after, IDCODE, CTL0, STAT and COR0 held to S3.0's;
  every frame of every state bit for bit against state 0's; for S4.0 the frames against what S2.3's code run stored
  for that state (`frames_of_state_0` reads them from that run's raw result) and COR1 as the finding, with what
  follows from it; for S4.1 the word for COR1 held to S4.0's and refused if `RBCRC_EN` is set; an edge of INIT in any
  status word that the header did not have before the run; bit 5 where it showed.
- **The run script** (`host/s1a_run.py`): the three sets; the write block sent by YMODEM to `101e0000` and held by its
  checksum, for a run that writes and for no other; the first access to the design at the prompt for stage 10 as for
  7 to 9; `known_for` gives the judges what earlier steps stored; **`with_cor1`**: a set that writes has no run
  until S4.0's verdict is stored at `evidence/s4_0_17A6/run/verdict.json` and says PASS — then the word S4.0 read
  for COR1 is filled into word 23, and refused if it has `RBCRC_EN` set.
- **The twin** (`prober/twin_hal.c`): COR1 (`SM_CREG=…,cor1:V`, default `F0000000`); the write block (`SM_WBLK`); a model
  of a write — after RCRC, an IDCODE word that is the device's but for its four highest bits, and WCFG, every frame
  of an FDRI write but the last is written, a bit that is a place of the RAM or of a shift register's output sets
  the cell; in any stage but 10 a write is a VIOLATION and nothing is written. Twenty faults: a write not taken,
  the last frame written too, a bit changed in the frame written, in the next, in the one after; a cell, an output,
  the count of writes changed; STAT changed, an edge of INIT, bit 5; an error bit, `PCFG_DONE` gone, a transfer that
  does not end; CTL0 changed; a word of the buffer not what was written to it; the block changed after it was held;
  the second frame of a reading flipped; one reading of the design changed.

### Where it departs from section 14, and what was not known there

1. **The gates are held at every write**, not at the first alone: the three register words are the ones read before
   the first state, so nothing is read again for it, and a later write is as much a write as the first.
2. **The buffer of a write is its own**, `WR_BUF` at `10400000` (where zynq-psmap put its stream), not the command
   buffer: the twin's bounds on what a read-only stage may touch stay as tight as they were.
3. **One thing in the bounds cannot be reached by any test**: that the address and the one after it lie in the read
   envelope. Reading A reads those two frames, and the read-only guard refuses it first (a test: the stop is the
   read's). The line stands; it has no mutant.
4. **Two write marks may stand next to each other.** The stage does not ask that an access to the design lies between
   two writes; a list that has none gives the prober no way to see that the design changed before it writes again
   (found by a test of mine that expected otherwise). S4.1's lists have a whole set of readings on either side of
   the one write, and the judge of the step holds the list to the step's.
5. **The judge does not hold bit 5 to S2's pattern.** Where it shows is listed (`bit_5`); whether that is "a new
   place" (outcome 20) is read off the list by whoever reads the result, as section 15, point 9, has it reported.
6. **The compiler no longer puts the stages 2 to 7 into the function the later stages are in.** The image's test
   that an address of the SLCR comes from one literal now finds it in two functions, the same word in both; the
   test says so. Nothing in the source of those stages changed.
7. **The run script did not keep the console lines of a stage of two digits** (`SM10 …`): found by the rehearsal, where
   every run failed for a console that "showed nothing". Mended (`SM\d+`), with a mutant.
8. **The twin's memory ended where the write buffer begins.** The first tests of stage 10 passed with the buffer
   lying one word past it — the words went into whatever the compiler had put there, and the first sign was a
   result whose header was overwritten. The memory is 5 MiB now, and a test runs every kind of run and five ways a
   write ends on the twin built with the address and undefined-behaviour sanitizers.
9. **S4.0's twin run cannot pass whole**: a twin's STAT and COR0 are made up so that they are not a board's, and its
   frames are not the board's. The test of the set's own words on the twin holds that these are the only problems.

### Tests

`tests/test_prober_s4.py` (53 tests: the image, the sanitizers, the stream and the two guards, a run with no write, one
write, what is refused, where a run stops, one bit) and `tests/test_s4_host.py` (62: the lists, the judge on the three
runs and on every outcome a twin can meet, a run that changes a bit, results changed after the run, what the judge
is given, the sets, the command line, the rehearsal through the run script on the pretend board, the word for COR1)
are new.

**The whole suite: 1,722 tests, OK (2 skipped), 975 s, on this tree, run alone; and 1,722, OK (5 skipped), in a copy made
as the mutant tool makes its own** (the tool's `scratch()`: no `.git`, no `build/prober`, the compiler named, a
directory of its own for what the tests put down).

What went wrong on the way, and what is not known:

- The first run of the whole suite was started while the tree was still being changed, beside a screening of the
  mutants in ten scratch copies. The machine stopped both for lack of memory. That was my doing: two heavy things
  at once.
- A screening in four copies, with nothing beside it, was stopped the same way.
- Neither was started again without the owner's word. With it, everything after that was run one thing at a time.
- **The cause was not found.** I thought a mutant made a test build a list without end; the mutant I suspected, run
  alone with its memory watched, held 100 MiB. Then every new mutant was run alone, the memory of each test run
  watched and a run above 3 GB to be killed and named: none was; the most any held was 162 MiB. The whole suite,
  watched from shortly after it began, held 1.1 GB at the most. The machine has 25 GB. What is known is only that
  several at once were stopped twice and one at a time never was; the tool's own run of the complete set uses
  several copies at once, and is made on the server (section 13, point 8), where it has run before.
- One thing was changed for it all the same: the test harness of stage 10 read as many frames, and as many records,
  as a word of the result said. A result whose records are not where the harness looks gives any number there. It
  reads no more than a record, and a result, can hold.

### Other tests changed

- COR1 was the register several tests used as "one that may not be read": `tests/test_prober_packets.py` (the list
  is six; CTL1 and MASK among those refused; a write to COR1, to CTL1, and the FDRI header are refused by the
  read-only checks), `tests/test_prober_s3_0.py` (CTL1 in COR1's place; a register beyond the list is 6),
  `tests/test_prober_s2.py`, `tests/test_s2_host.py` (MASK in COR1's place).
- The image: `tests/test_prober_s3_0.py` and `tests/test_s3_1_host.py` held the build's image to be S3.0's. S3.0 to
  S3.4 ran on that image and their stored runs say so (`tests/test_board_evidence.py` holds it); the build's image is
  S4's, and those tests take the pin from `tests/test_prober_s4.py`.
- `tests/test_prober_image.py`: the six new literals (`CONSTANTS_S4`), the addresses inside the write buffer, the two
  functions with an SLCR literal; and a new test — the words of a write are made in one function and held in one,
  the guard and the head are called from one place, the buffer's address as the source of a transfer is one
  literal.
- `tests/test_s2_numbers.py` looks at the programs of S4 too; four constants are listed with their reasons (128 the
  image's bound on writes; 28, 36 and 1280 as in the judge of stage 9).

### Mutants

2,520 in the list, none stale by the tool's own rule (asked of every one, with the tool's own test of an anchor).

- **41 older mutants** had anchors on lines that changed (the guard's list of registers, the reader's, the list of
  registers in the header, the choice of the wait, what a transfer clears, the log's length, `run_s9`'s CTL0 reads and
  its checks, the run script's stages at the prompt, its console lines). Their anchors follow the lines; each still
  asks what it asked. Three have new names because what they asked of COR1 is now asked of another register:
  "s2: the guard accepts a read of MASK too", "reader: CTL1 may be read", "s3.0: a register beyond COR1 is on the
  list".
- **234 are new**: 114 of the prober (the words of a write, the write guard word by word, the block, the bounds, the
  gates, one write, the stage, COR1), 10 of the reader, 23 of the lists, 66 of the judge, 17 of the run script, 4 of
  the layouts. Seven rules give them their nearest tests (`tests/test_prober_s4.py`, `tests/test_s4_host.py`).
- **The tool has run none of them.** What was done is a screening, which is not the tool's verdict: one scratch copy
  made by the tool's own `scratch()`; each mutant put in alone; its nearest test files run; the run read by the
  tool's own reading of a test run and held to the count of tests of the unmutated run.
  - Before it: eight of the new mutants did not build (a parameter or a function left unused, a comparison that is
    always true) and were rewritten; then every mutant of the prober — the 114 new, and the 32 older ones whose
    anchors moved — was built alone, twin and image: all build.
  - The 236 that were then in the list: **210 killed, 26 lived, none broken.**
- **Two of the 26 asked nothing and are gone**: "the stream made again has reading A's frames" and "the stream made
  again has the IDCODE word the run was given". The judge makes the stream again only after it has held reading B
  to reading A, and the IDCODE it read to the word the run was given; past those two lines the mutant's stream is
  the same stream.
- **Twenty-four showed something no test held.** Each has a test now; screened again the same way, the 24 are
  killed, each by the test written for it.
  - *The reader* (3): seven dummy words, or nine; an IDCODE word with its four highest bits where the stream carries
    that same word; a stream whole in itself of one frame, or of three (the prober's guard is held to the same).
  - *The lists* (1): a map whose frames lie in two columns where the first column has every frame of the RAM; a
    frame the census does not have.
  - *The judge of the stage* (13). **No run of the tests changed a bit**, so nothing held the stream made again to
    the flip, nor reading C to what was sent and not to reading B: a run of S4.1's lists with one bit flipped, at a
    place that is no cell of the RAM, is now judged — the stage passes it and names the flip, the step says it is no
    run of S4.1 and that the frame differs in the two states after it. And results changed after the run: the
    second frame of reading B; in a run a gate stopped, the gate the record names, a word of a stream, a transfer;
    a code of a write on a read whose own transfer failed; the header's stop record; a write's record with a word
    where a write has none; an error bit in the status after the write; bit 5 there with no clearing recorded; a
    read's stream that is read-only and not the pinned one; the address register after a read. And the count of
    records: a block of parameters whose result fits without the records of its writes and not with them.
  - *The judge of the step* (5): a run with another list of reads; STAT that reads two values (said of the register,
    beside the stop); a frame changed in the last state; the write that changes a bit, above; a stored record of
    S2.3's run that is not a read of its first state read cleanly.
  - *The run script* (2). "The registers S3.0 read are those of the carrier's run": S3.0's two runs read the same
    four words, so no value tells one file from the other; the test holds the file to be that of the run whose
    stage is given the design `s2a`. "The run of S4.1 with the RAM set is judged as the one with the RAM as loaded":
    the table's word is looked at only for whether a run writes; the test holds it to the kind its judge has.
- The complete set (section 13, point 8) is run on this tree after the review, as section 14 has it.

### What is stored where, for the board

- S4.0's run goes to `evidence/s4_0_17A6/run` (the run script is told `--out`); `with_cor1` and the judges of S4.1 look
  for its verdict there and nowhere else. A stored verdict that is not PASS gives S4.1 no run.
- The card holds `s2a.bit` already. The image, the lists and the write block go by YMODEM, as in every run.

### For the board, when the owner says

Not yet: by section 14 the review comes first, then the complete set of mutants on this tree, then the owner's word
for S4.0. The procedure then is S3.0's: a precheck; the image and the set copied beside the run; one run of `s4_0`,
its result stored and committed as it stands, read, and reported — COR1 first.

## 17. The review of `92d2d3f`, and what was changed for it (2026-12-05)

The owner had the host side as committed reviewed from outside and passed the review on. It names its points in
three ranks. Each was held to the source; the three it says it had tried were made again on the twin before
anything was changed — the first of them is a run the judge passed that it must fail. **Every point holds as a fact.**
Where this section does not follow the review is said at each point. Nothing was run on a board.

### The points of the first rank

1. **The counter that went back was not looked for** (outcome 16 of section 14 has two halves: "did not go on, or
   went back"; the judge had the first). Made again: the run with the RAM as loaded, its readings of the counter after
   the write set to 1, 2, 3 — **verdict PASS, no problem.** In that run nothing else can show a design that began
   again: the cells are zero, the count of writes is zero, the shift registers hold what they load. My omission; and
   no mutant could have found it, since no line was wrong — one was missing.
   - *Changed.* Between one reading of the counter and the next, the step (the difference, modulo 2^32) must be above
     zero and at most `COUNTER_STEP_MAX`, 2^24. The readings, the largest step and the places where a step was none
     are in the verdict (`pl.counter`, `counter_largest_step`, `counter_not_a_step_at`), as S2.3's judge has them.
   - *Where the bound is from.* The largest step between two readings in the five stored runs of S2.3 — whose list
     of reads these runs have — is 1,152,954; the bound is fourteen times that. A test holds the number to the
     stored runs.
   - *Not the review's formulas.* It offers two. "Lower than the reading before" fails a counter that passes 2^32,
     which this one does once in 2^32 clocks whatever the run does. "The difference is 2^31 or more" does not fail
     a design that began again while the counter stood above 2^31 — and in S2.3's stored runs it stood at
     `7ce2afe7` and near `9b5…`: the reading after would be small, the difference about `64a90000`, and the run would
     pass.
   - *What the bound cannot tell.* A design that began again while the reading before stood within 2^24 below
     2^32: that reads as a step. One part in 256 of the counter's range. And a run on the board whose own steps
     are above the bound fails with the step named; the bound is then the thing to look at, not the design.
   - The twin: `wreset@K`, the counter from zero at write K and nothing else of the design changed.
2. **(a) The budget was held once, at the start, and the write guard did not hold it** — against section 7, point 6,
   and section 14 ("the write guard is held to that buffer (…, the budget)"). A departure section 16 did not list.
   The lists lie in memory; `run_s9` reads every entry again as it comes to it. A list that changed after the check
   could bring more write marks than the start had counted — each still a write the guard and the bounds pass, so
   never a frame that is not reading B with an allowed flip, but more of them than the run was given, and their
   records beyond the size the result was held to (the door to the result has no bound of its own).
   - *Changed.* A write mark is held again when it is met: no offset, before the frames of its state, an entry
     below the block's count and below the image's bound, and no more writes begun than the marks counted at the
     start — that count kept in the function, not read again from the block of parameters. A mark that is not: the
     run ends with status `B45` (`C_W_MARK`, a code no record carries), **nothing read for it, nothing built,
     nothing sent, no record written.** The judge names the stop; the records no longer fit the plan's schedule, and
     it says that too.
   - *Not as the review words it:* it asks for the count in the write guard. It is held at the mark, before reading
     A, so that an over-budget mark costs no record at all.
   - The twin: `accmark@I`, `accoff@I`, `accentry@I`, `accbeyond@I`, `blkn`.
   **(b) `1u << (flip & 0xFF)` when the buffer is built**, before the bounds look at the flip: with a block changed
   after the check and a bit of 32 or more, a shift the language does not define. Holds. (The bounds refused such a
   flip afterwards in any case, and nothing was sent.) *Changed:* the shift is made only for a bit below 32; the
   bounds refuse the flip as before. The twin: `blkbit` (bit 40), run under the sanitizers too — which halt on it
   as the tests start them, as the review says.
3. **A write never queued because INT_STS read zero** was given no outcome by the judge: it then said the record's
   code was wrong, and that the write was "neither refused nor sent". Made again. Holds; **but the run failed in any
   case** ("did not complete: status 0x223"), with two sentences that were not true of an honest record — no
   verdict was wrong. The second rank would have been its place. *Changed:* a write with no poll and no guard word
   is read by the status that stood before it, whatever that was. "Neither refused nor sent" is now said where it
   is true: no poll, and a status that keeps no transfer from being queued. The smaller point — bit 5 after a write
   held by the code the record carries — is changed to the judge's own reading of the raw words. And one thing
   more, found on the way: a refused write, or one a gate stopped, with a status of a transfer in its record is said.
   The twin: `wgone@K`.

### The points of the second rank

4. **COR1 as the run read it was not held to S4.0's** — only the word the run was given. In a run that comes to its
   write the gate holds the reading to that word; in one that stops before, nothing did. Made again: COR1 reading
   `00000100` (RBCRC_EN set) in a run stopped in its first state — the problems said only that the run did not
   complete. *Changed:* every value the run read of COR1 is held to S4.0's, and RBCRC_EN set is said in capitals.
5. **Edges of INIT** were looked for in the status words of the records, not in the header's last one, nor in those
   of a write that was not sent. *Changed:* both are looked at. And the review's remark holds: an edge bit stays
   once set, the run script clears only bit 2 before the load, so an edge standing before the run hides one of its
   kind after the write. *Changed:* the verdict says which edge bits stood before the run
   (`init_edges_before_the_run`), and **a run that writes fails if any did** — the check of outcome 13 cannot be
   made. S4.0, which writes nothing, will show whether they stand. Clearing them at the prompt would be a change to
   what is sent to the board before `go`; that is the owner's to decide if S4.0 shows them set (in every stored run
   the header's first status word is `50021004`: neither).
6. **`cor1_from` was written into the set and read by nothing.** *Changed:* `run.json` has the word and the stored
   verdict it was taken from (`cor1`), and the dry run prints both.

### The points of the third rank

- The test of the word for COR1 made a directory it did not use, and put a made-up verdict into `build/prober/`,
  which stayed. *Changed:* a file is named from the tree's root where it lies in the tree and whole where it does
  not (`named`); the test uses scratch directories only, and holds that the directory is not there.
- `packets.write_frames`: called by nothing. Removed.
- Two branches of `registers_of` that said the same. One now.
- The twin took a transfer from the write buffer as a write's in any stage. It asks for stage 10 now. (No test: no
  stage but 10 can bring the prober there, and in any other the twin's memory refuses the buffer already.)
- `proposal.md` still said nothing of S4 was built. Brought to date.
- The complete set of mutants on this tree before S4.0: unchanged, section 13, point 8. The list is longer now.

### What stands now

- **The image is a new one**: 23,392 bytes, sha256 `413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189`,
  crc32 `23e6e958`. Section 16's (23,256 bytes, `f5532803…0fd7`) was on no board and is gone.
- **Tests: 1,740, OK (2 skipped), 981 s**, the whole suite on this tree, run alone. `tests/test_prober_s4.py` has 56
  (three more: a flip whose bit is none; the write mark held again, six ways; the transfer never queued),
  `tests/test_s4_host.py` 77 (fifteen more: the counter, five; what the review found in the judge, eight; the run
  script's naming of a file, and its record and dry run saying where the word for COR1 is from).
- **Mutants: 2,557 in the list, none stale.** Five older ones follow lines that changed; "STAT reading two values
  is not said" went with its branch; 38 are new (12 of the prober, 21 of the judge, 5 of the run script).
  **The tool has judged none of the 43.** They were screened as section 16 describes — one scratch copy, one
  mutant at a time, the nearest test files: **43 killed, none lived.** Three of them were first killed by a test
  that ended in an error and not in an assertion; those three tests assert now, and the three were screened again:
  killed. Unmutated, the two test files of S4 passed in that scratch copy (133 tests); the whole suite was not run
  in a copy this time.
- Two lines of the changes have no mutant, and why: the twin's `stage10` (above); and in the prober, that the
  budget is the count made at the start and not the word of the block of parameters read again — the two are the
  same number unless that block changes during a run, and the twin has no such fault.

### For the owner

1. The bound of the counter's step (2^24) and what it cannot tell (point 1).
2. A run that writes fails if an edge of INIT stood before it (point 5). If S4.0 shows such a bit, whether the run
   script may clear it at the prompt is asked then.
3. The order of section 14 is as it was: this review answered, then the complete set of mutants on this tree, then
   the owner's word for S4.0.

## 18. Decisions after the review (owner, 2026-12-05)

1. **The corrections of section 17 stand.** The owner looked at `4151e1e` and found nothing to change; the three
   points left for the owner there (the bound of the counter's step, a run that writes failing where an edge of
   INIT stood before it, the order) are taken as written.
2. **Not the complete set of mutants before S4.0** — this changes point 8 of section 13. The owner asked whether
   the complete set had ever found anything; the record (`docs/s2_plan.md`, section 35, and what came after):
   - New mutants in their first run have found something nearly every time — in this step 24 things no test held
     (section 16), one of them that no test let the judge see a write that changes a bit.
   - The set run again over mutants already killed has never found a fault of a program: all killed, time after
     time; the last time two days ago, 1,753 and 171 of the older steps (`docs/s3_plan.md`, section 48).
   - No mutant finds a check that was never written. The gravest fault of this step — a counter that went back,
     passed — was found by the review.
   What is run instead is what section 35 there names as the least ("every mutant of the prober and of what guards
   a write"), and the run script with it: **every mutant of `prober/sm_core.c`, `prober/sm.h`, `host/packets.py`
   and `host/s1a_run.py`, and every mutant of S4** (those the tool's rules give `tests/test_s4_host.py`) — **832 of
   the 2,557**: 472, 16, 16 and 215 of the four files, 113 more of S4's own files. Among them are the 271 of S4 the
   tool has judged none of, and every older mutant of a file the two commits of S4 changed.
   - *What is left out:* 1,725 mutants of the judges, the lists and the chains of the steps before S4. None is in a
     file S4 changed. 143 of them have among their nearest tests a test file S4 changed
     (`tests/test_s3_1_host.py`, 81; `tests/test_s2_host.py`, 44; `tests/test_prober_s3_0.py`, 18): what changed
     there is which register stands for "one that may not be read" (COR1 is read now; MASK and CTL1 stand in its
     place) and where the build's image is pinned. They are not run; this is said so that it is known.
   - *How it is run:* on the owner's server, tree `4151e1e` as pushed, two at a time, by the tool's own `main()`
     with its choice of mutants replaced and nothing else (the few lines that do so are kept with the record).
     Begun 2026-12-05T17:24:18Z. Its record goes to `evidence/host_checks/` when it has ended.
   - *And on a Colab machine, on the owner's word the same evening:* the same 832, the same commit, the same few
     lines, twelve at a time, 17:40:04Z to 20:56:04Z. **832 judged, 832 killed; none survived, none broken, none
     stale.** The unmutated tree passed there with 1,740 tests (5 skipped), all 37 sets of nearest tests passed,
     and the twelve copies, restored, passed again. 829 were killed by their nearest tests; three were let live
     by them and killed by the whole suite — "stage 3: stage 2 accepts the new operations too", "stage 3: the pad
     alone or no read may be asked for outside the envelope", "s2: the prober may write the shift registers' data
     register" — the same three that went to the whole suite when the older mutants were run on 2026-12-03, so
     nothing of S4 changed how they are killed. The record is
     `evidence/host_checks/mutants_2026-12-05_s4_chosen.txt`. The server's run of the same 832 was left running,
     to be held against this one line for line when it ends.
3. **`9486a53`, `92d2d3f` and `4151e1e` are pushed.**

The order is otherwise that of section 14: the run of point 2 ended and read, then the owner's word for S4.0.
*(The run has ended and is read: all killed. What S4.0 waits for now is the owner's word.)*

## 19. S4.0 on the board (2026-12-05): PASS; COR1 is zero, and the new image reads what the old one read

On the owner's word for this step, given with the word to push section 18 ("S4.0 may go on the board; check that
the device is there"). One run of the set `s4_0` on `17A6`, `s2a` loaded from the card, the image of section 17
(`413c28e3…6189`). The account is `evidence/s4_0_17A6/RESULT.md`. The run was committed as stored (`ca9edd8`) before
its result was read.

- **COR1 reads `0x00000000`, twice. RBCRC_EN is clear**: the device does not read itself back in the background,
  and the stop section 5 names for that case does not come about. No bit is set at all, so outcome 3 of section 14
  (a word that is not zero waits for the owner) does not either. **The word S4.1's runs are given for COR1 is
  zero**; the run script's dry run of `s4_1a` now says so and names this run's verdict as where it is from.
- **IDCODE, CTL0, STAT and COR0** are what S3.0 read under this design: `0x13722093`, `0x00000501`, `0x46107ffc`,
  `0x02003fe5`. The two gates of a write that are not COR1 would hold on these words.
- **The 36 frames of the RAM's column are, bit for bit, what S2.3's code run stored for the same state** twelve
  days ago with another image: 0 of 116,352 bits differ. The stage that can send a frame, sending none, reads as
  stage 9 read.
- **No edge of INIT stood before the run** (`init_edges_before_the_run` `0x0`, the header's first status word
  `50021004`), and none in any of the 122 status words. So the rule of section 17, point 5 — a run that writes
  fails where one stood before it — does not bite on this board as it starts, and nothing has to be asked about
  clearing such a bit. (The status at the bare prompt, before the design is loaded, is `a802000a` with bit 1 set;
  the load clears it.)
- **The counter's step across the frames of the state was 1,749,024** — more than the 1,152,954 of S2.3's stored
  runs, from which the bound of section 17 (2^24) was taken, and a tenth of that bound. S4.1's runs read the same
  frames between two readings of the counter and have, beside them, the five records of a write; the bound stands.
- No error bit, bit 5 never shown, the reference frame the same first and last; the design's side as its list has
  it. No write mark in the list, no write in the verdict, nothing sent to the device but reads.

Before it: the rehearsal of storing in a scratch copy (the whole suite there showed that storing changes four
counts of the audit and nothing else) and the precheck with one reset. One test of section 17's own
(`tests/test_s4_host.py`) assumed that this run was not stored; it no longer does, and that change is in the commit
that stored the run. The suite with the run stored: 1,740 OK (2 skipped). The audit's counts are 284 runs, 278 with
a result of their own, 238 PASS.

**What comes next, on the owner's word and not before: S4.1** — `s4_1a` (the RAM as loaded) and then `s4_1b` (the
RAM set), each the first frame of the RAM sent back as it was read, with the frame after it. That is the first
time this project sends a frame to the device. The board stands at the U-Boot prompt with `s2a` loaded; each run
of the run script loads the design again.

## 20. S4.1 on the board (2026-12-05): both runs pass; the first frame sent is taken — and the second run did not test what section 14 said it would

On the owner's word for S4.1, given when S4.0 was reported ("S4.1 may go on the board"). Two runs on `17A6`, each
under `s2a` loaded anew, the image of S4.0, each committed as stored before it was read (`e19b0f6`, `ea12c45`). The
accounts are `evidence/s4_1a_17A6/RESULT.md` and `evidence/s4_1b_17A6/RESULT.md`.

**`s4_1a`, the RAM as loaded: PASS.** The frame at `0x00401220`, sent back as read with the frame after it: the
readings before the same; the stream the plan's; the transfer done in 37 polls, status `50033004`, no error bit;
the reading after what was sent; STAT `0x46107ffc` as before; no edge of INIT; none of the 232,704 bits of the two
columns other than in the first state; the five registers as S3.0 and S4.0 read them; the design reading as before
the write — RAM, shift registers, count of writes, counter. This is outcome 6 of section 14. None of the outcomes 7
to 19 came about. Bit 5 showed after the two reads where S2.2 saw it and nowhere new (outcome 20 does not apply).

**`s4_1b`, the RAM set: PASS on all of the same — and its question is not answered.** Section 14 says the frame
sent back in this run "holds cells user logic set". It does not: the state sets the cells at odd addresses, and the
frame `0x00401220` holds, by S2.3's map, only cells at even addresses. **The frame written in the second run is bit
for bit the frame written in the first.** The frame that differs is the second of the stream, `0x00401221`. The
fault is mine, in section 14: I named the state and the address without holding one to the other, and nothing in
the lists, the judge or the tests asks that the frame written holds a cell the state sets. What the run still adds
is said in its account: user-set cells in the frames beside the one written are left as they were, and a stream
whose second frame is not the loaded one is taken.

**So what S4.1 has shown**: the stream is taken by this board; a frame sent back as read, where it is the frame as
loaded, changes nothing that is read afterwards — frames, registers, status, or the design. **What it has not
shown**: the same for a frame that differs from the loaded one (the aim of the second run), and — as section 14
said beforehand — that a frame is written at all.

### On the way: the listing of status bits

Before the first run's result was read, `host/status_seen.py` named bits 0 and 1 of `INT_STS` for it — the edges of
INIT — while the judge had passed the run. The second run was held back and the owner told. The listing was at
fault, not the run: the judge writes a write's status as one word, the listing read it as a list, letter by letter.
Corrected in `48675e0` with tests and a mutant (2,558 in the list; that mutant and the one whose anchor moved were
tried by hand and are killed; the tool has judged neither). That the judge writes the status of a write in another
form than that of a read is left as it is — the stored verdicts are the judge's word as it is now — and is said
here so that the next program to read a verdict does not meet it unawares. The rehearsal of storing had shown the
same two bits for the twin's runs; I took them for bit 5 without looking, which was wrong.

### For the owner

1. **The second run's question, again or not.** *I recommend a third run of S4.1 before S4.2 is proposed*: as
   `s4_1b`, with a state that sets cells in the frame written — the simplest is every cell of the RAM set to one,
   so that all four frames differ from the loaded ones. It needs a new set (a few lines of the lists), a check in
   the lists that the frame written holds a cell the state sets (the check that would have caught this), their
   tests and mutants, the suite, and the owner's word for the board. *The other way:* go to S4.2 and let its first
   changed bit be in a frame that already differs from the loaded one — two new things at once, which the cut of
   section 14 (point 1) was made to avoid.
2. Nothing else is asked. The board stands at the U-Boot prompt with `s2a` loaded; S4.2 is not proposed yet.

## 21. The mutant tool gave a mutant the failures of the mutant before it (2026-12-06)

Found by comparing two records of the same run of mutants; corrected before anything else of S4 is built. Nothing
here ran on a board.

### What was seen

The 832 mutants of section 18 were run twice: on a Colab machine (twelve copies of the tree at once; the record of
section 18) and on the owner's server (two copies; begun earlier, ended 2026-12-06T04:39:46Z, eleven hours and a
quarter). The server's record is now stored beside the other
(`evidence/host_checks/mutants_2026-12-05_s4_chosen_server.txt`). Line for line: **the same 832 verdicts, in the
same order — all killed.** Six lines differ. All six are mutants of the run script named `run s2:`, killed in both
records; in the Colab record each has one or two failing tests more.

### The cause

Made again on the development machine, in a copy of the tree made as the tool makes its own:

- The tests build into the tree they run in — the twin, the image, and the sets of expected values a run is given
  (`build/prober/expected_*.json`), which the tests of the image write.
- Four tests of `tests/test_s2_host.py` read a set *before* anything in that file has had the sets written: the
  two that print the plan of a run from the command line, the one that gives the command line a set of another
  design, and one that reads a set and then makes its run. They read what the run of tests before had left.
- In a copy just made there is nothing: the four fail with an error, the file is not there. (The run after passes;
  by then the file has been written.)
- In a copy whose last run held a mutant of the prober, the sets are that mutant's — the hash of *its* image. The
  run script refuses a set that is not the image's, and the two tests of the plan fail. With the source as
  committed. The six lines are that: on the Colab machine, the mutant judged in that copy just before had been one
  of the prober.

**So the tool's verdict on a mutant could rest on the mutant before it.** A mutant its nearest tests let live could
have been called KILLED for failures that were not its own.

### Whether a stored verdict is wrong for it

None was found.

- The six: in the server's record each fails tests that read no set (two to fifty-one of them). Killed.
- Every record of mutants stored (the 59 before this, and the server's) was searched for a kill that names only
  tests of those four. One mutant has such lines, in five of the older records and in the server's: "a design that
  is not staged is not refused", killed by the test of the command line with one error. Put into the tree as committed, alone, it gives that one error and nothing
  else: the test is the one written for it, and the kill is its own.
- The other 826 of this run have, in two runs that gave the mutants to the copies in different orders, the same
  count of failures and the same tests named.
- **Not examined:** records made on older trees may have had other tests of this kind than today's four. What is
  known is what today's tests do (below).

### What was changed

1. **The tool** (`tests/mutants.py`, `as_made`): before every run of tests in a scratch copy, whatever was not in
   the copy when it was made is taken out. The unmutated tree's tests and the tests of every mutant then begin from
   the same state, and nothing of one run is there for the next. A file that was in the copy when it was made is
   not touched (the mutant itself is in one); no test changes such a file (below).
2. **The four tests** have the sets written before they read one (`sets_written`).
   - My first correction did it once for the file. An older test refused that, rightly
     (`tests/test_stage_designs.py`, from 2026-11-21): done once for a file, a failing test of the image keeps
     every test of the file from running, and the tool calls the mutant BROKEN. It is done in each of the four.
3. `tests/test_mutants_tool.py` has three tests more: on a made-up tree, a test that fails wherever a run was made
   before it — the tool's whole run passes over it, in both copies; what `as_made` takes out and what it leaves; a
   tree that is no copy of the run is not touched.
   - The tool has no mutants of itself (a mutant of the tool would change what judges it). Six changes to the new
     lines were tried by hand: the tool's tests fail for each. The first form of the new test let one of them
     live — the copies after the first not being listed — and was made to use both copies.

### What was run for it (`evidence/host_checks/tests_alone_2026-12-06.txt`)

- **Every test file alone, from both states**: a copy just made, and a copy holding the image and the sets of
  another source. On the tree as it was, 63 of the 64 pass from the first state and `tests/test_s2_host.py` fails
  its four. On the tree as committed all 64 pass from both.
  - The 64 were not all run again on the last tree: the three files that changed after were, in both states; the
    record says which line is from which tree.
  - No run changed a file that was in the copy when it was made; what the runs left lay in `build/prober` and
    `build/ret2uboot` and nowhere else.
- **The whole suite: 1,745 tests, OK (2 skipped), 1,042 s**, on the tree as committed, run alone.
- **The tool as changed, on this tree, one copy:** every set of nearest tests the list has — 74 — unmutated, each
  from the copy as made: all pass (2,850 s between them). Then two mutants one after the other in that copy, in
  the order that went wrong: a mutant of the prober, then "a design that is not staged is not refused". The second
  is killed with its one error; the two failures more of the Colab record are not there.

### What this costs, and what is not done

- Every run of a mutant's tests now builds the twin and the image again. On the development machine the 74 sets
  took 2,850 s unmutated; no figure for the server is known yet.
- **No mutant has been judged again.** The 832 verdicts stand by what is said above, not by a new run. The
  complete set (section 13, point 8) has not been run on this tree or on any tree since section 18.
- The mutant list is as it was: 2,558.

## 22. The third run of S4.1, `s4_1c`: every cell of the RAM set — as built (2026-12-06; host side, nothing on a board yet)

The owner's word of 2026-12-06 on section 20: the tool first (section 21), then the third run. This is the run that
`s4_1b` was meant to be: **a frame that is not the frame loaded, sent back as read.**

### The run

- As `s4_1b` in everything but the values. The first state begins by writing the RAM through the design, all 64
  addresses, each to `f`: every cell of the RAM one. Then three states — before, the write, after — with the same
  readings, the same list of reads (both columns, 24 reads a state), the same one write: the frame at `0x00401220`
  sent back as read, the frame at `0x00401221` with it, no bit changed, a block that names no place.
- The same size: 1,500 entries, 1,494 accesses, 89 records, 45,788 words. The set `s4_1c` differs from `s4_1b`'s
  in 256 words of the list of accesses — the values written and the values the readings are held to — and in its
  description.
- **The image is the one that ran** (sha256 `413c28e3…6189`); nothing of the prober is changed.
- By S2.3's map the frame written holds 64 cells of the RAM, and this run sets all 64; so do the three other frames
  of the RAM. Both frames of the stream differ from the frames loaded.
- What it cannot show is what no run of S4.1 can: that a frame is written (section 14).

### What is new in the programs

1. **The lists say what the frame written holds** (`host/s4_1_states.py`). The plan of a run that writes has, for
   the frame written, how many cells of the RAM the stored map has in it and how many of those the run's state
   sets. The run with the RAM as loaded must set none, the run with every cell set must set all; a plan in which
   that is not so is refused. The lists program prints the two numbers:
   `set: … one write at 0x00401220 (0 of its 64 cells of the RAM set)`,
   `ones: … one write at 0x00401220 (64 of its 64 cells of the RAM set)`.
   - `s4_1b` is held to no number: it is left as it was run, and a test holds the fact — 0 of 64.
   - Why no test noticed before the run: on the made-up device of the tests the same state sets 43 of the 80 cells
     of the frame written. There the run did send back a changed frame.
2. **The judge holds the run's frames to S2.3's** (`host/s4_judge.py`, `against_the_base`), for this run only. In
   every state, the frames S2.3's code run stored for its first state (the RAM all zero — the 36 frames of the
   RAM's column) against this run's readings of them: every cell the state sets differs at the place S2.3's map has
   for it, and no other bit of those frames differs. The verdict has the numbers, by state and for the frame
   written.
   - Whether a set cell reads one or zero is not asked; the map says where a cell is.
   - The 36 frames of the shift registers' column are not among those S2.3 stored. They are held as before: every
     state against the first.
   - The stored verdicts of the three runs made keep their form: the check is not added to their judges.
3. **The same was held of the two runs already made**, in a test, from their stored raw words:
   - `s4_1a`: 0 bits differ from S2.3's 36 frames, in all three states.
   - `s4_1b`: 128 bits differ, all 128 of them cells its state set, in all three states — **and none of them in
     the frame written**: 0 in `0x00401220`, 64 in `0x00401221`, 0 in `0x00401222`, 64 in `0x00401223`. Section 20
     in numbers.
   - The judge of `s4_1c` given the stored result of `s4_1b` fails it and says so: 128 cells read as they did with
     the RAM all zero, and no bit of the frame written differs.
4. **The run script** has the set `s4_1c` with its judge, and gives that judge the frames S2.3 stored. The run has
   the layout of `s4_1b`'s (the same accesses); the run script takes a result for the run it made where several
   share a layout, as it does for two older stages.
5. The description in `s4_1b`'s set still says "a frame that is not the frame loaded". It is left: the set is what
   the run was given, and a comment where it is written says what the run was.

### Tests and mutants

- **The whole suite: 1,758 tests, OK (2 skipped), 1,023 s**, on this tree, run alone. `tests/test_s4_host.py` has 90
  (13 more): the lists' numbers and refusals, a map whose entries name no cell, the new check on the twin and on
  frames made up for it, the two stored runs, the new judge from the command line on the stored `s4_1b`.
- **Mutants: 2,602 in the list, none stale.** 44 are new (16 of the lists, 21 of the judge, 5 of the run script, 2
  of the new judge's layout). Four older ones follow lines this run changed.
- **Screened, which is not the tool's verdict**: one scratch copy, one mutant at a time, its nearest tests through
  the tool's own functions (each run begun from the copy as made). **48 of 48 killed.** Three of the kills came by
  a test that stopped and not by a failed assertion; those tests were changed and the three screened again:
  killed, each by an assertion.
- **The tool's verdict** (added the same day, after this section was committed in `ba8db5f`): the 48 and the two of
  the listing of status bits from section 20, which it had not judged either — 50 — on the owner's server, on
  `ba8db5f`, 2026-12-06T08:16:25Z to 09:41:07Z. **50 killed, each by its nearest tests; none survived, none broken,
  none stale**; the unmutated tree 1,758 OK there, both copies restored and passing
  (`evidence/host_checks/mutants_2026-12-06_s4_1c.txt`). It is the first run of the tool as section 21 changed it.

### For the owner

1. **The board.** `s4_1c` is ready on the host. It is one run, as `s4_1b` was made: about two minutes on the board,
   the same procedure. Nothing is sent to the board before the owner's word.
2. The tool's verdict on the 50 mutants is in (above): all killed.
3. What the run can show if it passes: a frame that differs from the loaded one in 64 bits, sent back as read, is
   taken, and nothing that is read afterwards changes. If a reading changes, section 14's outcomes say what stops.

## 23. The third run of S4.1 on the board (2026-12-06): PASS — a frame that is not the frame loaded is taken back as read

On the owner's word of 2026-12-06 ("push, then the board"), after sections 21 and 22 were pushed (`97142b2`). One
run of the set `s4_1c` on `17A6`, the image of every run of S4. The account is `evidence/s4_1c_17A6/RESULT.md`. The
run was committed as stored (`93804c3`) before its result was read.

- **The frame sent was not the frame loaded.** Against the 36 frames S2.3 stored for the RAM all zero, in each of
  the three states: 256 bits differ, all 256 the cells this run sets, at the places of S2.3's map; 64 of them in the
  frame written, `0x00401220`; no other bit. The frame's digest is `8e251eef…`, where the first two runs had
  `8eed31a8…`.
- **The device took the stream and nothing read afterwards is other than it was**: A is B; the stream the plan's,
  the guard's word 0; 37 polls, `50033004`; C is what was sent; STAT after the write `0x46107ffc`; no edge of INIT;
  0 of 232,704 bits differ between a state and the first; the five registers as before and as S3.0 and S4.0 read
  them; the design reads `f` at every address before and after; the counter went on; bit 5 where the first two
  runs had it, and no other bit.
- One piece of the result was pulled twice over the console; the checksums of the board and the host agree. That
  is common in the stored runs (111 of 261) and is said in the account.

**S4.1 has now shown what it was cut to show** (section 14, point 1): the stream is taken by this board, and a
frame sent back as read — the frame as loaded, and a frame the design had changed — changes nothing that is read
afterwards. The fault of section 20 is closed. **What it has not shown, and cannot**: that a frame is written at
all. That is S4.2's question: the first bit changed by a write.

### For the owner

1. Nothing is asked about S4.1. Three runs, three accounts; the commits of this run are local until the owner says
   push.
2. **S4.2 is not proposed yet.** It is the first write that changes a bit, and its plan — which bit, in which frame,
   how it is seen from the design's side, what stops it — is to be written and agreed before anything of it is
   built. I recommend that as the next thing.
3. The board stands at the U-Boot prompt with `s2a` loaded and every cell of the RAM one.

## 24. S4.2 — one located bit changed, there and back (proposal, 2026-12-06; agreed the same day — section 25)

The owner's word of 2026-12-06: the plan of S4.2 is written. This section is that proposal, as section 14 was for
S4.0 and S4.1. Every statement about the prober is checked against the source at `3197d49` (`prober/sm.h`, stage 10;
`prober/sm_core.c`, `write_op`, `write_bounds`, `write_gate`), every one about the lists against
`host/s4_1_states.py`, every one about a cell's place against what S2.3 stored
(`evidence/s2_3_17A6_2026-11-23/ram_map.json`). The points for the owner are at the end. **Nothing is built before
the owner has agreed, and nothing goes on the board without the owner's word for it.**

### What S4.2 asks, and what it rests on

**The question** (section 1; `docs/s2_review.md`, section 6, item 13): a bit of configuration memory that followed
a cell of the RAM when user logic wrote the cell — does it *set* the cell when it is written through the
configuration port? The design is asked through its own register, and its count of writes must not have moved.

**It is also the first run that can show a frame is written at all.** S4.1's three runs could not (sections 14 and
23): a stream taken and ignored reads the same as one that landed. A bit that reads otherwise after the write, at
the place where it was sent, is the first reading that tells the two apart.

What S4.1 leaves for it to stand on, on this board and with this image:

- the stream of section 6 is taken — no error bit, `PCFG_DONE` stays, STAT as before, no edge of INIT;
- a frame sent back as read — as loaded, and with 64 of its bits changed by the design — changes nothing that is
  read afterwards, in 72 frames, five registers and the design's own readings;
- COR1 is zero: the device does not read itself back in the background (S4.0), and that is a gate of every write.

Not known, and S4.2's to find: whether a frame with a bit changed is taken; whether the bit then reads changed;
whether the cell follows; whether anything else moves with it; what the status says of a frame whose content was
changed and whose other words were not (section 2).

### The runs

Two, both under `s2a`, loaded anew before each; each is a run of S4.1 that passed, with one thing new.

| set | the RAM before | the cell | first write | second write | count of writes by user logic |
|---|---|---|---|---|---|
| `s4_2a` | as the bitstream loaded it, all zero (as `s4_1a`) | holds 0 | makes it 1 | makes it 0 again | 0 throughout |
| `s4_2b` | every cell set to one through the design (as `s4_1c`) | holds 1 | makes it 0 | makes it 1 again | 64 throughout |

In `s4_2a` nothing in the run writes the RAM from the design's side: if the design reads a one, the configuration
port put it there. In `s4_2b` a one that user logic wrote is cleared from the configuration side.

**Four states a run**, each as a state of S4.1 is — the readings, the frames, the readings again:

- *State 0, before.* The readings: the RAM at all 64 addresses, the shift registers' outputs at all 32, the count
  of writes — each held by the prober to what it must be — and the counter twice. The frames of both columns, 72.
  The readings again.
- *State 1, the flip.* The readings. **`MARK_WRITE`, entry 0: F with one bit flipped.** The readings — the RAM held
  to the state with that one cell changed, everything else as before. The frames. The readings again.
- *State 2, the flip back.* The readings, still with the cell changed. **`MARK_WRITE`, entry 1: F with the same bit
  flipped again.** The readings — everything as in state 0. The frames. The readings again.
- *State 3, after.* As state 0.

A write is what stage 10 makes of a mark, unchanged: reading A, reading B, their comparison, the gates, the stream
built from reading B with the flip, the guard and the bounds on the buffer, the transfer, reading C held to what was
sent, STAT held to what it read before the first state. A flip is one bit turned over in the frame as read; turning
the same bit over twice is the way there and the way back.

By the programs' own arithmetic, to be confirmed when the lists are made: 118 records a run; about 1,950 accesses
(`s4_2a`) and 2,080 (`s4_2b`); a result of about 61,000 words, a quarter of its area. A run on the board is of the
length of S4.1's, about three minutes.

### Which cell

Fixed here, before anything is built, and worked out by the lists' program from the stored map — no address, word
or bit is written in a program:

- **The frame** is the one S4.1 wrote: the first of the frames in which S2.3 found cells of the RAM, whose next
  address is such a frame too. (`0x00401220`, with `0x00401221` after it.)
- **`s4_2a`: of the cells the map has in that frame, the one with the lowest number.** By the stored map: cell 8 —
  memory 0 at RAM address 8 — at word 62, bit 31.
- **`s4_2b`: of the cells the map has in that frame in the other word, the one with the highest number.** By the
  stored map: cell 190 — memory 2 at RAM address 62 — at word 61, bit 16.

The two differ in memory, in address, in the word of the frame and in the bit of the word. What the design must
read at the cell's address after the first write: `1` at address 8 in `s4_2a` (where `0` stood), `b` at address 62 in
`s4_2b` (where `f` stood); at every other address what stood there.

The map has every one of the 256 places as not inverted: a cell that holds one reads one. The lists' program takes
that from the map, and the judge holds the bit, as reading B has it, to what the cell holds before the flip — 0 in
`s4_2a`, 1 in `s4_2b`. A plan in which that is not so is refused.

### The bounds of a run

The image's own bounds are section 15's (four addresses, eight places, 128 writes, one flip a write). A run of S4.2
is given the tightest block that lets it do what it is for:

- **one address** that may be written, F;
- **one place** that may be flipped: F, the cell's word, a mask of that one bit — any other flip is refused by the
  image whatever a list says;
- **two entries** in the write list, both F with that flip.

### What the prober holds, and where it stops

Everything stage 10 holds already (sections 14, 16 and 17), and through the list of accesses:

- **Every reading of the design is held (`A_EXPECT`)**, the reading at the cell's address among them: after the
  first write it must read the changed value, after the second the old one. **A cell that does not follow ends the
  run at that reading**: no second write is made, and by point 7 of section 13 the board is switched off and on.
- So the second write is made only when the configuration port has answered (reading C, STAT) *and* the design has
  read as planned, at all 64 addresses, the 32 outputs and the count.

Whether a cell that does not follow should end the run, or be recorded while the run goes on, is point 5 below.

### What the judge holds, from the raw words

What it holds of every write already — the stream made again from reading B and the write list, A against B, C
against what was sent, STAT, the gates, the codes — and of the step:

1. **The lists and the block are the step's own**: one address, one place of one bit, two entries, the flip the one
   the rule above gives for the stored map. (The judge of S4.0 and S4.1 fails a block that names a place; that
   stays so for their runs.)
2. **Reading B's bit at the place** is what the cell holds before each flip; **reading C differs from reading B in
   that one bit** and in no other of the 202 words, at both writes.
3. **The frames, state by state, against state 0**: in state 1 exactly one bit of the 72 frames differs, the place;
   in states 2 and 3 none.
4. **The frames against what S2.3 stored for the RAM all zero**, in every state of both runs (the check section 22
   made for `s4_1c`, given each state's own RAM): the bits that differ are the cells the RAM holds set in that
   state, as the design read them, and no other bit — 0, 1, 0, 0 in `s4_2a`; 256, 255, 256, 256 in `s4_2b`.
5. **The design**: the RAM as the log's own readings have it in each set of readings — the state's, with the one
   cell changed between the two writes and at no other time; the count of writes 0 (64) in every reading; the shift
   registers as loaded; the counter going on; the identification.
6. The five registers before and after; every status word, the two bits that record an edge of INIT among them;
   bit 5 where it showed.

### What may come out, said beforehand

1. **Pass.** At both writes the frame reads back with the one bit changed and nothing else; the design reads the
   changed value at that address and nothing else changed; after the second write everything is as in state 0. For
   that cell the located bit is the cell, from both sides. S4.3 is proposed.
2. **The guard or the bounds refuse the stream**, or **a gate fails**: nothing is sent. A fault of ours.
3. **A and B differ.** Nothing is sent. At the second write this would say the changed frame does not read the
   same twice: a finding, and S4 stops.
4. **The transfer does not end, ends with an error bit, or `PCFG_DONE` drops.** The run ends there; no access to the
   design follows; the board is switched off and on. A frame with a bit changed is not taken as a frame sent back
   as read is. A finding of weight; S4 stops.
5. **Reading C is reading B: the bit did not change.** The run ends there. With S4.1 this would leave open whether
   any frame this project sent was written. S4 stops for a proposal of its own.
6. **Reading C has the bit changed and another bit with it**, in F or in the frame after it. The run ends there; the
   judge lists the bits. Among what this could be: the device changing a word of its own in a frame it is given.
7. **STAT after a write is another word.** The run ends there (section 14, outcome 12).
8. **An edge of INIT is recorded** after a write. The prober goes on; the judge fails the run.
9. **The frame has the bit changed and the design reads the old value at the cell's address.** The prober stops at
   that reading; the frame stays as written until the board is switched off. The bit is what readback shows of the
   cell and not what sets it — the opposite of what S4 set out to confirm. A finding of weight; S4 stops.
10. **The design reads the changed value, and something else through the design is not as planned**: another
    address of the RAM, an output of the shift registers, the count of writes, the identification. The prober
    stops at that reading. A write of one bit disturbs the design.
11. **After the second write the frame is as before and the design still reads the changed value**, or the other
    way round. The prober stops at reading C or at the design's reading, whichever fails first.
12. **An access to the design after a write does not return.** `SM10 start` and nothing more; the console log and
    the fact are stored (section 14, outcome 15).
13. **The counter did not go on, or went back.** The judge fails the run.
14. **A frame of the two columns differs from state 0 where it should not**: more than the one bit in state 1, any
    bit in states 2 or 3. The judge fails the run and lists the bits. The prober does not see this — it reads
    those frames and compares none of them.
15. **A register at the end is not what it was at the start**, or **the reference frame differs**: as in S4.1.
16. **Bit 5.** In S4.1's three runs it showed after the same two reads of the shift registers' column in every
    state and nowhere else, and cleared each time. If it shows there again and nowhere else: as before. **If it
    shows anywhere else** — after a write's transfer, after reading C, after a read of the RAM's column with the
    bit changed — it is recorded and cleared alone as always, the run is not failed for it, and it is reported with
    the result; `s4_2b` then waits for the owner. If it does not clear, the run ends there as in every stage.

### What S4.2 will not show

- Any cell but the two (S4.3), or anything of the other three frames as the target of a write.
- Whether the second frame of the stream is written: it is the frame that was there, either way.
- That a write leaves alone what is not read: every frame outside the two columns (section 15, point 6).
- A write while user logic reads or writes the RAM: every write is made with the design idle.
- More than one bit changed in a frame; a LUT used as logic (S5); the shift registers (S4.4).

### What has to be built, and in what order

1. **The lists** (`host/s4_1_states.py` or a program beside it): the two kinds, the rule for the cell, the block with
   its one place, the four states; the numbers of the frame written as section 22 has them. **The judge**: the six
   points above; the check against S2.3's frames given each state's RAM. **Two sets, two layouts, the run script's
   entries.** `tests/test_s2_numbers.py` goes on holding that no number of the part stands in a program.
2. **The twin**: the model of a write is there (section 16), and most of the outcomes above have a switch. What is
   missing is added — at the least a frame that takes the bit while the cell does not follow (9), and a cell that
   stays changed when the frame goes back (11). The twin is not part of the image.
3. **The image is meant to stay as it is** (`413c28e3…6189`): the flip, the places and the budget are in it since
   S4.0 and were tested then. If building shows it must change, that is reported before anything else is done,
   and section 8's rule holds: the mutants of what changed and every mutant of the prober and of the write guards
   again.
4. Tests; mutants of everything new and changed, screened as they are written.
5. The "as built" section here, and the review (point 9 below).
6. **The mutant tool on what it has not judged**, on the owner's server, before the board — as for `s4_1c`. Not the
   complete set (section 18).
7. On the owner's word: `s4_2a`. Then `s4_2b` as point 10 below says.

### For the owner

1. **The cut: two runs**, `s4_2a` (the RAM as loaded; a cell from 0 to 1 and back) and `s4_2b` (every cell set by user
   logic; a cell from 1 to 0 and back). Section 5 outlined one run with both. I recommend two: each is then a run
   of S4.1 that passed, with the flip as the one new thing, and the second is not made if the first did not pass.
   *The other way:* one run, four writes, the RAM set by user logic to a state with zeros and ones in the frame.
2. **Four states and two writes a run**; the same bit flipped twice; both columns read in every state.
3. **The cells by the rule above** — the lowest-numbered cell of the frame, and the highest-numbered in its other
   word; cells 8 and 190 by the stored map.
4. **The bounds**: one address, one place of one bit, two writes.
5. **A cell that does not follow ends the run** — every reading of the design is held by the prober, as in S4.1.
   I recommend it: it is section 7's rule as agreed, and the second write is then made only into a design that
   read as planned. It costs, in that case, the readings and frames after it and a switching off and on.
   *The other way:* the reading at the cell's address is recorded and not held; the run goes on, writes the bit
   back, and the judge says what the design read. More is learned from the one run if the cell does not follow;
   the prober writes a second time though the first write did not do what was planned.
6. **What the judge holds** — the six points; the frames of every state against S2.3's, in both runs.
7. **The image is not changed**; if it has to be, the owner hears of it first.
8. **Mutants**: the new and the moved ones judged by the tool on the server before the board; not the complete set.
9. **A review before the board.** The review of S4.0 and S4.1 found the gravest fault of that step (section 17). I
   recommend an external review of the "as built" commit of S4.2 as well, before the mutants are run; whether one is
   made is the owner's to say.
10. **Words for the board**: S4.2 on one. `s4_2a` first; `s4_2b` only if `s4_2a`'s verdict is PASS, it is stored and
    committed, and its result has been read with nothing in it that this section says waits for the owner (outcome
    16). *The other way:* a word for each run.
11. **After a stop in a run that wrote**, the board is switched off and on by hand (section 13, point 7) — in
    outcomes 4 to 7 and 9 to 11 that is asked of the owner.
12. **What S4.2 will not show**, as listed.

If this is agreed, the host side is built in the order above and its "as built" section is what the owner sees
next.

## 25. Decisions on S4.2 (owner, 2026-12-06)

The owner: all twelve points of section 24 as recommended, and the host side is to be built.

1. **Two runs**: `s4_2a` (the RAM as loaded; a cell from 0 to 1 and back) and `s4_2b` (every cell set by user logic; a
   cell from 1 to 0 and back).
2. **Four states and two writes a run**; the same bit flipped twice; both columns read in every state.
3. **The cells by the rule of section 24**: the lowest-numbered cell of the frame written, and the highest-numbered
   in its other word.
4. **The bounds**: one address, one place of one bit, two writes.
5. **A cell that does not follow ends the run**: every reading of the design is held by the prober.
6. **The judge holds the six points**, the frames of every state against S2.3's in both runs among them.
7. **The image is not changed**; if it has to be, the owner hears of it first.
8. **Mutants**: the new and the moved ones judged by the tool on the server before the board; not the complete set.
9. **An external review of the "as built" commit before the board.**
10. **Words for the board**: S4.2 on one; `s4_2b` only if `s4_2a`'s verdict is PASS, it is stored and committed, and its
    result has been read with nothing in it that waits for the owner.
11. **After a stop in a run that wrote**, the board is switched off and on by hand.
12. **What S4.2 will not show** is as section 24 lists it.

`d230b4f` is pushed. The host side is built next, in the order section 24 gives; its "as built" section follows here
before anything is put to the owner for review.

## 26. S4.2 as built (2026-12-06; host side, nothing on a board yet)

The owner's word of 2026-12-06 (section 25): all twelve points as recommended, and the host side built. This section
says what was built. Nothing of it has run on a board, and no bit has been changed by a write.

### The two runs

| | `s4_2a` (the run `up`) | `s4_2b` (the run `down`) |
|---|---|---|
| The RAM before the first state | as loaded: every cell zero | every cell one, written through the design (64 writes) |
| The cell, by the rule of section 24 | cell 8: memory 0 at RAM address 8 | cell 190: memory 2 at RAM address 62 |
| Its place in the frame at `0x00401220`, by S2.3's map | word 62, bit 31 | word 61, bit 16 |
| The bit at the place before the first write | 0 | 1 |
| What the design must read at the cell's address | `0`, then `1` between the writes, then `0` | `f`, then `b` between the writes, then `f` |
| The design's count of its own writes, in every reading | 0 | 64 |
| Entries of the list, accesses | 1,960, 1,951 | 2,088, 2,079 |
| Records, words of the result | 118, 60,622 | 118, 60,878 |

- **Four states**: before, the flip, the flip back, after. Both columns are read in every state (24 reads a state),
  as in S4.1.
- **Two writes**, one in the second state and one in the third. Each sends the frame at `0x00401220` as it was just
  read, with the one bit turned over, and the frame at `0x00401221` after it as read. The second write turns the
  same bit over again: what it sends is the frame as it was before the first.
- **Ten sets of readings** of the design. In a state with a write: one set before the write, held to the RAM as it
  was; the write; one set after it, held to the RAM with the cell turned over; the frames; one more set.
- **The write block** is the tightest that lets the run do this: one address, one place — the word, with a mask of
  the one bit — and two entries of the write list, both with the same flip. The prober refuses anything else
  (section 13; its bounds are unchanged).
- **The image is the one that ran S4.0 and S4.1**: sha256 `413c28e3…6189`, 23,392 bytes. Nothing of the prober is
  changed (section 25, point 7). The flip, the places and the write list were in the image from the start
  (section 16); S4.2 is the first run that uses them.

### What is new in the programs

1. **The lists** (`host/s4_1_states.py`). Two more kinds of run, `up` and `down`.
   - `places_in`: the cells the stored map has in a frame, each with its word, its bit and whether the map has the
     place as inverted. Refused: a word or bit a frame does not have, an entry that does not say whether it is
     inverted, two cells at one place.
   - `the_cell`: the rule of section 24. `up` takes the lowest-numbered cell of the frame written; `down` the
     highest-numbered among those in another word than that one. Refused: a frame with no cell, a frame whose cells
     all lie in one word (for `down`), a run of another kind.
   - The plan says the cell, the flip, and what the bit at the place reads before the first write — the cell's
     value through the map's inversion. No place of the stored map is inverted; a test runs both runs on a made-up
     device where every place is.
   - The lists program prints the two runs with the others.
2. **The judge of the step** (`host/s4_judge.py`), for these two kinds. The six points of section 24, as built:
   1. *The block.* The planned block is the step's: one place, the step's bit, two writes. Each write's record
      names the step's flip.
   2. *The bit at the place.* As reading B has it before each write: what the cell holds then, by the step's state
      and the map. The verdict also has it as reading C has it after the write.
   3. *What the design reads.* The judge keeps its own RAM from the log, as before, and now turns a cell over where
      the schedule has a write: which cell, from the write list and S2.3's map; where in the log, from the marks.
      Nothing of this is taken from the values the list expects. Every reading of the RAM in the log is held to it.
      So the cell must read changed in the three sets of readings between the writes, and in no other; and no
      other cell may read changed at any time.
   4. *The RAM at the end of each state*, so made, is held to the step's four states.
   5. *The frames of a state against the first state's.* The place of the cell differs while the cell is turned
      over — in the second state — and no other bit of any frame of either column differs in any state.
   6. *The frames of every state against what S2.3 stored for the RAM all zero* (the 36 frames of the RAM's
      column). They differ in the cells the RAM holds set in that state and in no other bit: 0, 1, 0, 0 bits in the
      four states of `up`; 256, 255, 256, 256 in those of `down`.
   - Reading A of the second write is held to the frame as the first state read it, with the bit the first write
     turned over.
   - The verdicts of the four kinds of run already made keep their form and their words; the stored runs are judged
     again in the suite and give the verdicts stored.
3. **The run script** (`host/s1a_run.py`) has the sets `s4_2a` and `s4_2b` with their judges and layouts, gives
   those judges the frames S2.3 stored, and — as for every run that writes — makes no such run before S4.0's
   verdict is stored, and gives the run the word S4.0 read for COR1.
4. **The twin** (`prober/twin_hal.c`; no part of the image) has one more fault, `wdeaf@K`: write K is stored and
   reads back as written, and no cell of the RAM follows. It is the device section 24 asks about, if the answer
   were no. `wdeaf@1` is outcome 9 (the frame changed, the design reads the old value); `wdeaf@2` is outcome 11
   (the frame is back, the cell stays changed).

### The outcomes of section 24, on the twin

Both runs, each fault: where the prober stops, and what the judge says. All fail but the last two rows.

| Outcome (section 24) | The twin's fault | The prober | The judge says |
|---|---|---|---|
| 2: a gate does not hold | a register reads otherwise | stops, nothing sent (`0xb44`) | a gate of the write did not hold |
| 2: the guard refuses | `wbuf` | stops, nothing sent (`0xb41`) | the prober refused the buffer |
| 3: reading B is not reading A | `flip` | stops, nothing sent (`0xb40`) | reading B was not reading A |
| 4: the transfer fails | `werr`, `wdrop`, `wtimeout` | stops (`0x221`, `0x223`, `0x222`) | the run did not complete |
| 5: nothing is written | `wignored@1`, `@2` | stops at reading C (`0xb42`) | reading C was not what was sent |
| 6: reading C has another bit | `wother`, `wnext` | stops at reading C (`0xb42`) | reading C was not what was sent |
| 7: STAT reads otherwise | `wstat@1`, `@2` | stops (`0xb43`) | STAT after the write was not STAT before the first state |
| 8: an edge of INIT | `winit` | goes through | an edge of INIT is recorded |
| 9: the frame changed, the design reads the old value | `wdeaf@1` | stops at the first reading after the write (`0xa0a`); the second write is not made | the RAM reads the old value where, by the one write before it, it holds the new |
| 10: something else of the design changed | `wram`, `wsrl`, `wcount` | stops at that reading (`0xa0a`) | that reading, and what was due |
| 11: after the second write the cell stays changed | `wdeaf@2` | stops at the first reading after it (`0xa0a`) | the RAM reads the new value where, by the two writes, it holds the old |
| 13: the counter | `countstuck`, `wreset` | goes through | the clock did not go on; it went back |
| 14: another bit of a frame | `wfar@1`, `@2` | goes through | the frame differs in a bit no write has left turned over; and against S2.3's frames |
| 15: a register | `wctl0` | goes through | CTL0 does not read the same every time |
| 16: bit 5 after a write | `wbit5` | goes through, clears it | passes; where it showed is in the verdict |
| (not an outcome) the second frame of the stream is written too | `wpad` | goes through | passes: the run cannot show it (section 24) |

- Outcome 12 (an access that does not return) cannot be made on the twin. On a board it is a stop by the run
  script's own time limit, as in every stage.
- **A cell that does not follow ends the run** (section 25, point 5), and where it ends matters for what the result
  then holds: the prober stops at the first reading of the design after the write, before the frames of that state
  are read. The result has the write's own records — reading C among them, the frame as sent — and the log with the
  reading that was otherwise. That is the whole of the evidence for outcome 9 or 11 in such a run: the reads of
  the state's list, in either column, are not made after the write.

### The judge does not take the board's word

A run that went through on the twin, and words of its result changed afterwards; or lists that are not the step's.
Each is failed, and for the reason:

- the cell's address reads the old value between the writes; reads the turned value before the first write, after
  the second, or in the last state; another address reads otherwise between the writes;
- the place reads in the second state as it did in the first; the place still reads turned over in the third or
  the fourth state; another bit of the frame written, or a bit of a frame of the other column, differs;
- the frames S2.3 stored are not given; a bit of them is changed;
- a run made, whole and clean, with the lists and the block of another cell of the same frame: the stage has nothing
  against it, and the step says the block, the list and the bit are not its own;
- a block that turns over a bit that is no cell of the map;
- a map that has the place as not inverted where the device shows the cell inverted;
- a run of S4.1 given to a judge of S4.2, and the other way.

### What the programs do not hold

- **Where bit 5 may show** (outcome 16; section 25, point 10). The judge passes a run in which bit 5 shows after
  any record and says where. That it shows only after the reads S4.1's runs showed it after (the reads at
  `0x0000181e` and `0x00001821`) is held by reading the stored verdict and `host/status_seen.py`'s listing after
  `s4_2a`, before `s4_2b` is made — by the one who makes the run, not by a program.
- **Anything of the device.** The twin's cells follow a write because the twin was written so. Whether the cells of
  a LUT RAM follow a frame written through PCAP while the design runs is what the two runs ask.
- What section 24 says the step cannot show is unchanged: nothing of a cell but the two, nothing of another frame
  as the target of a write, and whether the second frame of the stream is written.

### Tests and mutants

- **The whole suite: 1,785 tests, OK (2 skipped), 1,056 s**, on this tree, run alone, with no board.
  `tests/test_s4_host.py` has 117 (27 more): the rule and its refusals; the lists, the block and the numbers of the
  two real sets; both runs on the twin, clean; every outcome of the table above; the judge against a result changed
  after the run; a device whose places are inverted; a stopped run through the run script; the two judges from the
  command line.
- The twin's own tests (`tests/test_prober_s4.py`) now make the two runs by the same rule, and put them — and the
  new fault — through the twin built with the address and undefined-behaviour sanitizers, with the four older runs.
  A first run of the suite failed there, in the test's helper and nowhere else: it made a run of every kind and
  had no cell to give the two new ones.
- **Mutants: 2,683 in the list, none stale.** 81 are new: 36 of the lists, 35 of the judge, 6 of the run script, 4
  of the two layouts. 15 older ones follow lines this build changed. The image is unchanged and has no new mutant.
  The twin is no part of what the mutants are made of, as before.
- **Screened, which is not the tool's verdict**: one scratch copy, one mutant at a time, `tests/test_s4_host.py`
  through the tool's own functions; the whole suite not asked. All 96 — the 81 and the 15 — are killed, each by a
  failed assertion. Three were first killed by a test that ended in an error and not in a failed assertion; those
  tests were changed, and the three screened again.
- The tool has judged none of the 96. By section 25 it does so after the review.

### What is next, in the order section 25 fixed

1. An external review of this commit, before the tool judges the mutants and before the board (point 9).
2. The tool, on the server, for the mutants it has not judged: the 81 new ones and the 15 whose lines
   this build changed (point 8). Not the complete set.
3. The board, on the owner's word for S4.2: `s4_2a`; then `s4_2b` only if `s4_2a` passed, is stored, committed and
   read, and nothing in it waits for the owner (point 10). After a stop in a run that wrote, the board is
   power-cycled by hand (point 11).

## 27. The review of the S4.2 host side, and what was corrected (2026-12-06)

The review section 25 put before the mutants and the board was made of `847d898` by another reader, and the owner
passed it on. It named four faults to correct before the board, and a number of other things. Each of the four was
checked here against the programs: three were made to happen on the twin, the fourth was read. All four stand. The
owner's word: correct those four and three small faults of the documents; nothing else now.

None of the four could have made a run pass that should fail. Two of them made a verdict that fails say something
untrue, in the very runs — outcomes 9 to 11 — whose verdicts will be read most closely.

### The four

1. **The judge took what the RAM holds in a state where the state ends** (`host/s4_judge.py`). A run that stops in
   the readings after the frames of the second state has read those frames, with the bit turned over, and does not
   reach the state's end. Made to happen: a reading of the design made otherwise there, both runs, status `0xa0b`.
   The verdict said of the bit the write had turned over that "no write has left [it] turned over", and held the
   state's frames to nothing of S2.3's.
   - Corrected: what the RAM holds in a state is taken where the schedule reads the state's frames. No access after
     the frames changes the RAM in any run of the step.
   - The same run now: the two true problems and no other; the bit listed as turned over; both states held to
     S2.3's frames.
   - Frames of a state that the log does not come to at all — a result whose log is shorter than its records need —
     were passed over. Now the judge says so of each such state.
   - The verdict's `ram_at_the_end_of_each_state` is now `ram_when_the_frames_of_each_state_are_read`. No stored
     verdict has it.
2. **A write that was never sent was counted among the bits turned over** (`host/s4_judge.py`). Where the log ended
   at a write, the judge turned the cell over in its own RAM and counted it. Made to happen: the guard refuses the
   buffer (`sent: false`) and the verdict had `bits_turned_over_by_writes: 1`. The same for a transfer that failed,
   and for a write the device did not take.
   - Corrected: where the log ends at a write, the write is not counted. The count is of the writes after which the
     design was read again.
   - The review proposed to count the writes that were sent. That takes the record's word for it; the count as
     corrected is taken from the log alone and gives the same numbers in every case the twin can make.
3. **`host/status_seen.py` did not look at two status words of a record**: the status read after the record's
   register was read, and the status read once bit 5 was cleared. From stage 8 on every record has them. A bit that
   showed there, and in no status word of a transfer, was not listed. Section 26 names this program for the
   condition of section 25, point 10.
   - Corrected: the two words are listed apart, by a function of their own, and stand in the listing under
     `after_records`: for each bit, the records after which it showed, those of them none of whose transfers showed
     it, and the records where it was still there after the clearing. What is listed of the transfers' words is as
     it was, so the listings stored with earlier runs still compare.
   - A first form of the correction put the new list into what the old function returns. Eleven tests of
     `tests/test_board_evidence.py` hold the whole of that to the stored listings, and failed in the suite. The old
     function returns again what it did; no stored file was touched.
   - **Nothing was missed by it so far.** Of the 285 stored verdicts, 96 have such words. Bit 5 is the one bit that
     shows in them, in 53 runs; after every record where it shows, a transfer of that record showed it too; it is
     never there after the clearing; and the records are those the run's judge lists. A test holds this.
   - For bit 5 itself the judge's own list (`bit_5`, in the verdict) was made from these words all along.
4. **The audit of the stored runs did not fill in the word for COR1** (`tests/test_evidence_audit.py`). It judges
   every stored run again with the parameters the run was given, and filled in where a chain's run began but not the
   word a run that writes is given for COR1. Every stored run was given zero, which is what the set has; a run given
   another word would have failed the audit — loudly, not silently.
   - Corrected: the word is taken from the run's own record, as the chain's start is.

### The three small ones

- The README's status heading said 2026-12-05 above a text that goes to 2026-12-06.
- The usage lines of `host/s1a_run.py` did not name the sets of S4.
- The README said the ARM compiler is looked for "adjacent to this repository" and did not say in which directory.

### What of the review was not taken up now

Stated here so that it is not lost; none of it is a fault in a result.

- **The mutant tool's cost**: every scratch copy holds the whole of `evidence/` (859 MB), and every mutant builds
  `build/` again. True. To link the stored runs and not copy them is worth doing once it is shown that no test
  writes there. To give a mutant of a host program a `build/` made beforehand is not: the sets a run is given are
  written by the tests from the host programs, and a set made from the unmutated tree is what section 21 found being
  read in the place of the mutant's.
- **The size of things**: the suite takes 18 minutes; `tests/mutants.py` has 3,300 lines; `host/` has 37 judges, most
  of them a few lines round a number; `prober/sm_core.c` says some things once a stage. True, and nothing to change
  before a run that writes. The prober is not touched while its image is the one of record (section 25, point 7);
  the review says the same.
- **The write guard** names word 9 where word 12, 13 or 18 is the one that is not a NOOP. It refuses either way. For
  the next image.
- `host/uboot_console.py` has the serial device written in it and does not close its log. It is the program every
  run on the board goes through; not changed before one.
- Whether the stored runs should live outside the repository is the owner's to decide.
- The 700 sites the rule of S3 was not measured at (README) are S6's matter.

### Tests and mutants

- **The whole suite: 1,796 tests, OK (2 skipped), 1,049 s**, on this tree, run alone, with no board. 11 are new:
  4 in `tests/test_s4_host.py` (a run that stops in the readings after the frames of the flip; one that stops among
  the reads of those frames; a write that no access follows; frames of a state the log does not come to), 5 in
  `tests/test_status_seen.py`, 2 in `tests/test_evidence_audit.py`.
- **Mutants: 2,697 in the list, none stale.** 14 are new: 3 of the judge, 11 of the listing. Two of section 26's 81
  were written again, their lines having changed, and two older ones of the listing follow lines that now occur
  twice.
- **Screened, which is not the tool's verdict**: these 18, each against its nearest tests, are killed, each by a
  failed assertion. The first of the three of the judge is the fault itself put back, and so is the second.
- The image is unchanged: sha256 `413c28e3…6189`.

### What is next

As section 26 has it, the review now being made: the tool, on the server, for the mutants it has not judged — the
81 of section 26, the 14 of this section, and the 17 older ones whose lines the two builds changed, 112 in all — and
then the board, on the owner's word.

## 28. The tool's run of the 112, and the one that survived (2026-12-06)

The tool was started on the owner's server for the 112 mutants of section 27, on `0b93907`. The owner then asked
whether this machine would be quicker, and had the same 112 run here too, the server's run left to go on. This
section is of the run here. The server's record is to follow, and is to be compared with this one line for line.

### The run

- `evidence/host_checks/mutants_2026-12-06_s4_2.txt`: started 14:15:29Z, ended 15:36:27Z, four jobs, no board.
- The unmutated tree: 1,796 tests OK, and both sets of nearest tests pass.
- **112 judged: 111 killed, each by its nearest tests. One survived its nearest tests and the whole suite.** None
  broken, none stale. The four copies were restored and pass.

### The one that survived

`judge s4: S4.2: what stands at an access is taken after it`. The judge turns a cell over in its own RAM before
the first access the log has after the write. The mutant turns it over one access later.

- **Why no test saw it.** The first access after a write sets the RAM's address. It reads nothing. One access
  later the cell is turned over in the program and in the mutant alike, so every reading is held to the same
  thing. The two differ only for a log that ends at that one access: the program counts the write among the bits
  turned over, the mutant does not. The prober does not stop between setting the address and the read that
  follows, so no run makes such a log.
- **What it could not do.** It could not pass a run that should fail: for every log a run can make, the mutant and
  the program give the same verdict.
- **Why it was not seen before the tool.** Section 26's screening killed it. The correction of section 27 changed
  what follows this line in the judge — where the log ends, only the frames are now taken, and a write there is
  left — and after it only the 18 new, rewritten or moved mutants were screened again, not all of the judge's. The
  screening is the author's own; the tool's run before the board is what is held to, and it found this.
- **The test.** `test_a_write_is_counted_from_the_first_access_to_the_design_after_it`, in `tests/test_s4_host.py`:
  for each run and each of its two writes the log is said to end at the write, one access after it and two after
  it, and the count of bits turned over is held to what the program gives: not counted, counted, counted. It says
  where the line of section 27's second correction is drawn. No program other than the test was changed.

### Tests and mutants

- **The whole suite: 1,797 tests, OK (2 skipped), 1,061 s**, with the new test, run alone, with no board.
- **Screened, which is not the tool's verdict**: the mutant is killed by the new test, by a failed assertion.
- A test was added and no program was changed, so the 111 verdicts stand: a mutant its nearest tests fail is
  failed by them still.
- The image is unchanged: sha256 `413c28e3…6189`.

### The tool on the one mutant, and the server's run

- **The tool, on `f68637b`, the tree with the test**
  (`evidence/host_checks/mutants_2026-12-06_s4_2_one.txt`, 15:56:39Z to 16:35:59Z): the unmutated tree 1,797 OK;
  the mutant **killed** by its nearest tests, by one failed assertion of the new test; the copy restored and passing.
- **The server's run of the 112** (`evidence/host_checks/mutants_2026-12-06_s4_2_server.txt`, 14:13:10Z to
  16:29:08Z, two jobs): line for line the output of the run here, but for the count of copies in the line
  `restored`. **The same 112 verdicts, by the same tests: 111 killed, the same one survived.** Two machines of
  different make, two versions of Python.
- So every one of the 112 is killed by the tool: 111 on `0b93907`, on both machines, and the one on `f68637b`.

### What is next

The board, on the owner's word: `s4_2a`, and `s4_2b` only as point 10 of section 25 has it.

## 29. S4.2 on the board, the first run: PASS — the cell follows the write, and bit 5 shows in new places (2026-12-06)

On the owner's word for the push and the board, after `badd5b0` was pushed. `evidence/s4_2a_17A6/`; its `RESULT.md`
has the whole of it. Stored and committed as it came (`1f701a1`) before it was read.

### The result

- **Outcome 1 of section 24.** At both writes the frame at `0x00401220` read back with the one bit changed and
  nothing else; the design read `1` at address 8 while the bit was turned over and `0` before and after, and
  nothing else it read changed; after the second write the frames, the registers and the design are as in state 0.
- **The first bit this project has changed by a write.** For cell 8, the bit S2.3 located by reading is the cell.
  And what S4.1 could not show is shown: a frame sent through PCAP is written.
- The prober stopped nowhere; the judge lists no problem; the audit judges the stored run PASS again.

### Bit 5 (outcome 16): shown where it had not been

- After the two reads of the shift registers' column, in each of the four states: 8 of 8, as in S4.1.
- **After every read that takes in `0x00401220` while its bit is turned over**: reading C of the first write, the
  read of the RAM's column in state 1, readings A and B of the second write — 4 of 4.
- After no read of that frame while it is as loaded (0 of 6), after neither write's transfer, after no other
  record. Cleared each time.
- What raises it is not established. UG585 names the bit `PCFG_SEU_ERR`, raised when the PL "detects POST_CRC or
  ECC error".
- The check of where bit 5 showed was made by hand from the verdict's records, as section 26 says it would be.

### What follows

- **`s4_2b` waits for the owner** (section 25, point 10): bit 5 showed in a place other than S4.1's.
- If it is made, what is said beforehand of bit 5 in it, by this run: after the two reads at `0x0000181e` and
  `0x00001821` in each state; after reading C of the first write, the read from `0x0040121e` in state 1 and
  readings A and B of the second write; and after no other record. Anything else is reported.
- The suite's counts of stored runs moved by one with this run (`1f701a1`): 1,797 tests, OK.

## 30. S4.2 on the board, the second run: PASS — and S4.2 as a whole (2026-12-06)

The owner, after section 29 was put: push, and `s4_2b`. `a060b33` was pushed. `evidence/s4_2b_17A6/`; its `RESULT.md`
has the whole of it. Stored and committed as it came (`67f02c8`) before it was read.

### The result

- **Outcome 1 of section 24.** Every cell of the RAM set by user logic; word 61, bit 16 of the frame at
  `0x00401220` — cell 190, memory 2 at address 62 — written from 1 to 0: the frame read back with that one bit
  changed, the design read `b` at address 62 where it had read `f`, and nothing else it read changed. Written back:
  the frame, the design and every frame of the two columns as in state 0.
- Against S2.3's frames: 256 bits differ in states 0, 2 and 3, 255 in state 1, every one a cell the RAM then holds
  set, at its place in S2.3's map.
- The prober stopped nowhere; the judge lists no problem; the audit judges the stored run PASS again.

### Bit 5: where section 29 said, and nowhere else

- After the same twelve records as in the first run: the eight reads at `0x0000181e` and `0x00001821`, and the four
  reads that take in `0x00401220` while its bit is turned over. After none of the six reads of that frame as user
  logic left it, after neither write. Cleared each time.
- Here the frame differs from the loaded one in 64 bits before any write through PCAP, and no read of it raised
  bit 5; one bit more, changed by a write, raised it at every read. Over the two runs the bit follows a change
  made by a write through PCAP, in either direction, and not the design's own writes to the RAM.
  *(2026-12-07: the last sentence is withdrawn. The stored runs, gone over together, show the bit following what
  the frame read holds, whoever wrote it: S2.3's singles, in which the design set one cell, raised it 256 times.
  Here the design's 64 bits left the frame a content that does not raise it, and one bit more made one that
  does — section 43.)*
- What raises it is not established.

### S4.2 as a whole

- **For two cells of the LUT RAM the bit S2.3 located by reading is the cell**: cell 8 from 0 to 1 and back in the
  frame as loaded, cell 190 from 1 to 0 and back in a frame user logic had changed. Each write changed one bit of
  the frame and what the design read at one address, and nothing else that was read.
- **A frame this project sends through PCAP is written** — what S4.1 could not show.
- Four writes that changed a bit, each followed by STAT unchanged, no edge of INIT, the registers as before.
- What it does not show is as section 24 lists it: any other cell; the second frame of the stream; what is not
  read; a write while user logic uses the RAM; more than one bit a frame; a LUT used as logic; the shift registers.

### What is next

By outcome 1 of section 24, S4.3 is proposed: more cells than two. Its plan is the owner's to ask for.

## 31. S4.3 — every cell of the slice, from the write side (proposal, 2026-12-06; agreed the same day — section 32)

The owner's word of 2026-12-06: the plan of S4.3 — more cells than two — is to be proposed. This section is that
proposal, as section 24 was for S4.2. Every statement about the prober is checked against the source at `7f99b32`
(`prober/sm.h`, stage 10; `prober/sm_core.c`, `wblock_bad`, `w_flip_ok`, `write_bounds`, `write_op`, `run_s9`); the
image is section 17's, unchanged. Every statement about a cell's place is checked against what S2.3 stored
(`evidence/s2_3_17A6_2026-11-23/ram_map.json`), every one about an address and the address after it against the
census (`census/frame_census_17A6.json`), every one about what a frame holds against the stored run named with it.
The numbers of a run were worked out with the functions of `host/s4_1_states.py`, in a scratch computation that is
no part of the tree; they are to be confirmed when the lists are made. The points for the owner are at the end.
**Nothing is built before the owner has agreed, and nothing goes on the board without the owner's word for it.**

### What S4.3 asks, and what it rests on

**The question** (sections 1 and 5): S2.3 located 256 bits of configuration memory, one for each cell of `s2a`'s LUT
RAM, by letting user logic write the cells and reading configuration memory back. S4.2 wrote two of them through
the configuration port, and the design read those two cells changed. S4.3 asks it of all 256: is each bit S2.3
located the cell — set by a write and cleared by a write, as the design reads it, with no write by user logic?
Section 5 called it S2.3's singles turned round: there user logic set one cell and the frames were read; here one
bit of a frame is written and the design is read.

What S4.2 leaves for it to stand on, on this board and with this image:

- a frame with one located bit changed is taken as a frame sent back as read is — four such writes, no error bit,
  STAT as before, no edge of INIT;
- the bit then reads changed, the design reads that cell changed, and nothing else that was read changed: 72
  frames, five registers, every reading of the design; a second write of the same bit undoes it;
- bit 5 of the status showed after every read that took in the frame while a bit of it stood changed by a write,
  after no read of it otherwise, and cleared each time (sections 29 and 30).

Not known, and S4.3's to find:

- the other 254 cells: 62 more in the frame S4.2 wrote, and the 192 in three frames that no write has had as its
  target;
- **more than two writes in a run.** A run of S4.3 makes 64; whether the sixty-fourth is taken as the first was;
- **the frame at `0x00401223`**, the last of its column: the address after it is no frame of the RAM (below).

### What bounds a run

- The image (section 15, point 3): four addresses, eight places, 128 writes, one flip a write. The lists: 80
  states, 178 reads, 32,768 entries of accesses.
- **The result's area holds 262,144 words, and a write is five records of 480 words**, 2,400 words. 128 writes
  would be 307,200 words of write records alone: the image's bound on writes cannot be reached by any list. In the
  shape proposed below the area holds 39 cells a run (78 writes, 260,618 words) and not 40.
- By the stored map each of the four frames has 64 cells: all 32 bits of word 61 (memories 1 and 2) and all 32 bits
  of word 62 (memories 0 and 3).

So: **a run is one word of one frame — 32 cells, 64 writes.** Eight runs for the 256 cells, and the eight places
the image's bound was made for (sections 7 and 14).

### A run

Under `s2a`, loaded anew before each run. Three states. "The readings" are what they were in S4.1 and S4.2: the
RAM at all 64 addresses, the shift registers' outputs at all 32 and the count of writes, each held by the prober to
what it must be, and the counter twice.

- *State 0, before.* The readings. The frames of both columns, 72. The readings again.
- *State 1, the cells.* The readings. Then for each of the first 31 cells of the run, in turn:
  **`MARK_WRITE`, F with the cell's bit flipped**; the readings, held to the RAM with that one cell changed;
  **`MARK_WRITE`, F with the same bit flipped again**; the readings, held to the RAM as it was. Then the 32nd cell:
  `MARK_WRITE`, the flip; the readings, with that cell changed; **the frames, read while that cell is turned over**;
  the readings again.
- *State 2, after.* The readings, the last cell still changed. `MARK_WRITE`, the flip back. The readings, as in
  state 0. The frames. The readings again.

So a run has 64 writes, 70 sets of readings, and the frames three times: before, with one cell turned over, and
after every cell is back. A write is what stage 10 makes of a mark, unchanged: reading A, reading B, their
comparison, the gates, the stream built from reading B with the flip, the guard and the bounds, the transfer,
reading C held to what was sent, STAT held to what it read before the first state.

What every cell gets:

- reading B before its first write, with the bit as the cell holds it, and reading C after it, held by the prober
  to the frame that was sent — the bit changed, and no other word of the two frames;
- a set of readings of the design while it is turned over: its address reads the changed value, every other
  address what it read before, the shift registers and the count of writes as before;
- readings A and B of its second write — the frame with the bit changed, twice the same — and reading C, the bit
  back;
- a set of readings after it, everything as before.

The last cell of a run gets besides what the two cells of S4.2 got: both columns read while it is turned over.
What a cell of the first 31 does not get: any frame but the one written and the one after it read while it is
turned over (point 2 below).

By the lists' own arithmetic, to be confirmed when they are made:

| | part 1 (below) | part 2 |
|---|---|---|
| entries of the list of accesses, accesses | 13,720, 13,651 | 13,848, 13,779 |
| records, words of the result | 404, 221,302 | 404, 221,558 |
| the two runs at `0x00401223` (36 reads a state, below) | 440, 238,582 | 440, 238,838 |

A run on the board: about seven minutes, by the runs of S2.2 whose results were of this size (255,440 words; 7 min
24 s from one run's start to the next); eight runs, about an hour. Stored, such a run is about 5 MB (S2.2's: 5.5
MB), a part about 45 MB.

### The eight runs of a part, and the order of the cells

Fixed here, before anything is built, and worked out by the lists' program from the stored map and the census — no
address, word or bit is written in a program:

- the frames in which the map has cells, in the order of their addresses;
- in a frame, the words in which it has cells, the lower first;
- in a word, the cells in the order of their numbers (cell = 64 x memory + address in the RAM).

By the stored map:

| run | frame | word | its cells, first to last | memories | the address after the frame |
|---|---|---|---|---|---|
| 0 | `0x00401220` | 61 | 72 to 190 | 1, 2 | `0x00401221` |
| 1 | `0x00401220` | 62 | 8 to 254 | 0, 3 | `0x00401221` |
| 2 | `0x00401221` | 61 | 73 to 191 | 1, 2 | `0x00401222` |
| 3 | `0x00401221` | 62 | 9 to 255 | 0, 3 | `0x00401222` |
| 4 | `0x00401222` | 61 | 64 to 182 | 1, 2 | `0x00401223` |
| 5 | `0x00401222` | 62 | 0 to 246 | 0, 3 | `0x00401223` |
| 6 | `0x00401223` | 61 | 65 to 183 | 1, 2 | `0x00401280` |
| 7 | `0x00401223` | 62 | 1 to 247 | 0, 3 | `0x00401280` |

The two cells S4.2 wrote are written again: cell 190 is the last of run 0, the one both columns are read with,
and cell 8 the first of run 1.

### Two parts

| part | the RAM before | each cell | count of writes by user logic |
|---|---|---|---|
| 1, the kind `up` | as the bitstream loaded it, all zero | from 0 to 1 and back | 0 throughout |
| 2, the kind `down` | every cell set to one through the design | from 1 to 0 and back | 64 throughout |

In both parts every cell goes both ways. What parts them is what stands round the cell. With every other cell
zero, a write that cleared another cell would not be seen, in a frame or by the design; with every other cell one,
a write that set another would not. And in part 2 the frame that is written is not the frame that was loaded.
S4.2 made the same cut for its two cells. In part 1 nothing in a run writes the RAM from the design's side: a one
the design reads, the configuration port put there.

Part 2 is the same programs given the other kind. It costs an hour of the board and 45 MB of stored runs.

### The bounds of a run

The tightest block that lets a run do what it is for:

- **one address** that may be written, F;
- **one place**: F, the run's word, and a mask of those bits of the word that the map has as cells — by the stored
  map all 32. A flip in the frame's other word, or at another address, is refused by the image whatever a list
  says;
- **64 entries** of the write list: each cell's flip twice, in the order above.

This is wider than S4.2's one bit: within the run's word the image would let a list flip any bit. Every one of them
is a cell by S2.3's map, and which is flipped at which write is held by the judge to the rule above.

### The frame at `0x00401223`

Section 5 left it for this proposal: its next address is not one of the RAM's frames.

What is known:

- By the census the address after `0x00401223` is `0x00401280`, the first frame of the next column (36 frames, to
  `0x004012a3`).
- The prober does no arithmetic on addresses. Readings A, B and C are reads of two frames from F: what the device
  delivers second is the frame at the address its register names next. S1b's chains read three frames in one read
  across the edges of columns, and what was delivered was held to the frames the walk had read one by one
  (`docs/s1b_plan.md`, section 25; the census is made from those chains).
- The image takes `0x00401223` as an address to write as it stands: what `wblock_bad` and `write_bounds` ask is that
  the address, and the number one above it, lie in the run's envelope, and the envelope of every set of S4 is the
  whole of block type 0.
- So the stream of a write at `0x00401223` is the frame at `0x00401223` with the flip, and after it **the frame at
  `0x00401280` as read**.
- **Under `s2a` the frame at `0x00401280` is all zero.** S2.2 read it in three states of the RAM, 101 zero words each
  time (`evidence/s2_2_17A6_2026-11-22/run06`, records 36, 208 and 380); bit 5 showed after no read of that column
  there. No run of S4 has read it.
- UG470, of the address register: "The address can be written directly or can be auto-incremented at the end of
  each frame. The typical bitstream starts at address 0 and auto-increments to the final count."

What is not known:

- whether the second frame of a write is written at all (section 2);
- if it is, where the device puts it when the first frame is the last of a column. This project has seen the
  register step over a column's edge in reads only; the write of two frames zynq-psmap made lay inside a column.

What section 3 says, held to this: "No other address is ever the target of a write" stands — the target is
`0x00401223`. "Only frames in which S2 found cells are sent" does not stand for the second frame of this write;
section 5 said so. It is point 7.

Proposed: the two runs at `0x00401223` are made as the six before them, with this besides:

- their list of reads has the column after as well: 36 frames more, 108 in each of the three states;
- the judge holds the second frame of every reading A, B and C to the frame S2.2 stored for `0x00401280`, and the
  36 frames of that column to be the same in the three states;
- they are the last two runs of a part, and are made on a word of their own, when the six before them are stored
  and read.

What a second frame gone astray would show. Written to `0x00401280`: zeros where zeros stood, nothing. Written
anywhere else: zeros over what stood there. That is seen if it is one of the 108 frames, or if the design then
reads otherwise than planned (the prober stops, the board is switched off and on). **It is not seen** if it is a
frame the run does not read and the design does not show. The next load clears the configuration (section 10).

### What the prober holds, and where it stops

Everything stage 10 holds already, and through the list of accesses every reading of the design (`A_EXPECT`), as
in S4.2:

- **A cell that does not follow ends the run at that reading.** No further write is made; that cell's bit stays
  as written until the board is switched off.
- So each of the 64 writes is made only when the write before it has answered (reading C, STAT) *and* the design
  has read as planned after it, at all 64 addresses, the 32 outputs and the count.

### What the judge holds, from the raw words

Of every write what the stage's judge holds already — the stream made again from reading B and the write list, A
against B, C against what was sent, STAT, the gates, the codes. Of the step:

1. **The lists and the block are the step's own**: one address, one place with the mask of the word's cells, 64
   entries, the cells and their order those the rule gives for the stored map; three states; the list of reads.
2. **At each of the 64 writes**: the bit at the place, as reading B has it, is what the cell holds before the
   flip; reading C differs from reading B in that one bit and in no other of the 202 words.
3. **The design, from the log alone**: the judge keeps its own RAM, turns a cell over where the schedule has a
   write — which cell, from the write list and S2.3's map — and holds every reading of the RAM to it. So each cell
   reads changed in the sets of readings between its two writes and in no other, and no other cell reads changed
   at any time. The count of writes 0 (64) in every reading; the shift registers as loaded; the counter going on;
   the identification.
4. **The frames**: state 1 against state 0, exactly one bit of the frames differs, the place of the run's last
   cell; state 2 against state 0, none. And each state against what S2.3 stored for the RAM all zero: the bits
   that differ are the cells the RAM then holds set, and no other — 0, 1, 0 in part 1; 256, 255, 256 in part 2.
5. **The run's table**, a line a cell: the cell, its memory and address, its place; the bit as readings B and C
   have it at both of its writes; what the design read at the cell's address before, between and after; the
   records. A cell *follows* when all of it is as the rule says. A run that passes has 32 of 32.
6. The five registers before and after; every status word, the two bits that record an edge of INIT among them.
7. **Bit 5 held to what is said beforehand** (outcome 16) — by the program. In S4.2 that was a check by hand
   (section 26). The verdict says whether bit 5 showed after exactly the records the rule names. A run in which it
   did not is not failed for that; the chain does not go on (point 8).
8. In the two runs at `0x00401223`: what is said above of the frame after it and of its column.

### The chain

A part is a chain of its eight runs (a program beside `host/s2_3_chain.py`, made as that one is):

- the state of the chain is the stored runs and nothing else; each stored run is judged again from its raw words,
  against the plan of that run, before it is relied on;
- **run 0 is made alone.** The chain makes no further run before run 0 is committed as it stands; it is read and
  reported before the chain is taken up again;
- then run after run, as long as each went through, passes, has 32 of 32 in its table, and showed bit 5 where it
  was said and nowhere else;
- runs 6 and 7 are made only when the chain is told to, on the command line — the owner's word for them;
- anything else halts it, and nothing is run again. After a halt in a run that wrote, the board is switched off
  and on by hand before anything else is done with it (section 13, point 7);
- it is complete when the eight runs are stored and all 256 cells follow. Then the document is written (below).

### What is written at the end

A document of the part, 256 entries: for each cell its place (address, word, bit), its memory and address in the
RAM, what the bit read before, between and after its two writes, what the design read at its address, and the
records it rests on; and it is held, entry for entry, to S2.3's `ram_map.json`.

Section 13, point 12, left to this proposal whether it is written in the copied schema's form
(`schemas/self_map_v2.schema.json`). **I propose that it is not**, and that it has a schema of its own
(`schemas/write_map_v1.schema.json`), as S2.3's and S2.5's have. The one relation the copied schema has is `lut_init`
with an `init_index`: that the bit is entry *n* of a LUT's truth table. What S4.3 shows is that the bit sets the cell
the design reads at address *a* of memory *k*. Which input of the LUT a bit of that address goes to is a matter of
the design's routing; nothing here measures it, and no report of Vivado is opened. S5, with LUTs used as logic,
is the stage that shows what the relation claims (the proposal's section 4).

### What may come out, said beforehand

1. **Pass.** A run: 64 writes taken, 32 of 32 cells follow, the frames and the design as said, bit 5 as said. A
   part: 256 of 256. Both parts: for every cell of the slice the bit S2.3 located is the cell — set and cleared by
   a write, among zeros and among ones. S2.3's table holds from the write side. Whether S4 then goes on to S4.4 or
   closes is the owner's to decide (section 5).
2. **Outcomes 2 to 8 of section 24, at any of the 64 writes**: the guard, the bounds or a gate refuse (a fault of
   ours); A and B differ; the transfer does not end, ends with an error bit, or `PCFG_DONE` drops; reading C is
   reading B; reading C has another bit changed; STAT is another word; an edge of INIT is recorded. Each as there.
   What is new: it may come at a later write, after others were taken. Then the number of the write belongs to
   the finding — something that builds up over the writes of a run. The chain halts; S4 stops for the owner.
3. **A cell does not follow**: the frame has the bit changed and the design reads the old value at the cell's
   address. The prober stops at that reading; the chain halts. With the cells that followed before it, a finding
   about that cell: S2.3's place for it is what readback shows of it and not what sets it, or S2.3's table is
   wrong there. Which, the run cannot say.
4. **The design reads the changed value, and something else through the design is not as planned.** Another
   address of the RAM — the judge says whether it is the cell's own address in another memory, another address of
   its memory, or neither — an output of the shift registers, the count of writes, the identification. The prober
   stops at that reading.
5. **After a cell's second write the frame is as before and the design still reads the changed value**, or the
   other way round. The prober stops at reading C or at the design's reading, whichever fails first.
6. **An access to the design after a write does not return.** `SM10 start` and nothing more; the console log and
   the fact are stored.
7. **The counter did not go on, or went back.** The judge fails the run.
8. **A frame differs where it should not**: more than the one bit in state 1, any bit in state 2. The judge fails
   the run and lists the bits; the prober does not see this.
9. **A register at the end is not what it was at the start**, or **the reference frame differs**: as in S4.1.
10. **Bit 5**, by what S4.2's two runs showed. It is said to show, in every run, after these records and no
    other, and to clear each time — 103 of a run's records:
    - the two reads at `0x0000181e` and `0x00001821`, in each of the three states (6);
    - reading C of each cell's first write (32), and readings A and B of each cell's second (64);
    - in state 1, the one read of the list that takes in F while the last cell is turned over (1): the read of
      three frames from `0x0040121e` in runs 0 and 1, the read from `0x00401221` in runs 2 to 7.

    After no transfer of a write, no reading C of a second write, no reading A or B of a first, and no read of the
    column after. **If it shows anywhere else, or not where it is said**: recorded and cleared alone as always, the
    run not failed for it, the chain halted, and it is reported; going on is the owner's to say. If it does not
    clear, the run ends there as in every stage. What raises it stays not established.
11. **In the runs at `0x00401223`:** the frame after it is not the frame S2.2 stored (the judge fails the run; the
    prober has by then sent it as read, as it sends every second frame); reading C's second frame is not what was
    sent (the prober stops, `0xb42`); a frame of the column after differs between two states (the judge fails the
    run); the design reads otherwise, or no longer answers, after the first write there (the prober stops, or
    outcome 6). Each halts the chain, and the board is switched off and on.
12. **A cell follows in one part and not in the other.** Both are recorded; a finding of its own.
13. **Cell 8 or cell 190 is otherwise than in S4.2.** Reported with the result.

### What S4.3 will not show

- Whether the second frame of the stream is written, and that a write leaves alone what the run does not read:
  every frame outside the two columns (three, in the runs at `0x00401223`).
- Frames other than the one written and the one after it, while a cell of the first 31 of a run is turned over.
- Two located bits of a frame changed at once.
- A write while user logic reads or writes the RAM: every write is made with the design idle.
- That the cell is entry *n* of a LUT's truth table, or which input of a LUT a bit of the address is (above).
- The shift registers and the sites of `s2b` (S4.4); a LUT used as logic (S5); flip-flops; another die.
- What raises bit 5.

### Two things section 14 and the runs of S4.2 left open, and why they are not in this step

- **The pass over all of block type 0 after a write** (section 15, point 6: "a point of S4.3's proposal"). Every
  run begins with a load, so it is a chain of eight runs, each with a write of its own and a share of the 3,864
  addresses read before and after it; a chain and a judge of their own. It asks another question than S4.3 — not
  "is the bit the cell" but "what else did a write touch" — and I propose it as a step of its own after S4.3, if
  the owner wants it, with the write at `0x00401223` among those it reads round. It is point 16.
- **What raises bit 5.** S4.3 records where it shows and holds that to the rule; it makes no run for the cause.
  A step for it would be a proposal of its own.

### What has to be built, and in what order

1. **The lists** (a program beside `host/s4_1_states.py`, on its functions): the rule for the runs and the cells,
   the three states, the block with its one place. **Sixteen sets**, written whole with the others
   (`tests/test_prober_image.py`), four of them with the longer list of reads. **The judge** of the step, on
   `host/s4_judge.py`: the eight points above. **The table and the document**, with its schema. **The chain.** The
   run script's entries. `tests/test_s2_numbers.py` goes on holding that no number of the part stands in a program.
2. **The twin**: the model of a write is there, and its faults name the write they act at. What is missing is
   added — at the least a second frame put at another address at a column's edge, and the column after in the
   twin's memory. The twin is not part of the image.
3. **The image is meant to stay as it is** (`413c28e3…6189`). If building shows it must change, that is reported
   before anything else is done, and section 8's rule holds.
4. Tests; mutants of everything new and changed. **Every mutant of a file that is changed is screened again, not
   the new ones alone** (section 28).
5. The rehearsal: a run of the twin's stored in a scratch copy as a board's run would be, and the whole suite on
   it — the suite counts the stored runs in five places.
6. The "as built" section here, and the review (point 13).
7. The mutant tool on what it has not judged and on every mutant of each file changed (point 12).
8. On the owner's word: the board, as point 14 has it.

### For the owner

1. **The cut: a run is one word of one frame — 32 cells, 64 writes; eight runs a part.** The result's area does
   not hold more than 39 cells in a run of this shape, and a word is the unit the map gives.
2. **Three states a run; the frames are read before, with the run's last cell turned over, and after.** Every cell
   has the frame written read three times while it is turned over (reading C, readings A and B), and the design
   read. *The other way:* every cell a state of its own, both columns read while it is turned over, as in S4.2 —
   12 cells a run by the same arithmetic, 22 runs a part, some two and a half hours. I advise against it: S4.2
   made that reading for two cells, each run here makes it for one more, and what the others would add is 70
   frames more round each cell.
   *A third way:* two states, the frames before and after only — a simpler run that reads no frame but the
   written one with a bit changed.
3. **Two parts**: `up` (the RAM as loaded, each cell from 0 to 1 and back) and `down` (every cell set by user
   logic, each from 1 to 0 and back). I recommend both, part 2 when part 1 is complete and read. *The other way:*
   part 1 alone; a write that clears another cell is then not looked for.
4. **The runs and the order of the cells by the rule above** — frames by address, words the lower first, cells
   by number.
5. **The bounds**: one address, one place — the run's word, all its cells — 64 writes.
6. **A cell that does not follow ends the run and halts the chain**, as in S4.2 (section 25, point 5). *The other
   way:* it is recorded and the run goes on; the prober then writes on after a write that did not do what was
   planned. I advise against it.
7. **The frame at `0x00401223` is written**, with the frame at `0x00401280` after it as read — all zero under
   `s2a` by S2.2's stored run — in the last two runs of a part, with the column after read in every state. This
   sets aside, for that one frame, section 3's "only frames in which S2 found cells are sent". *The other way:*
   it is left out: 192 cells, and S4.3 says so. *A third way:* a run of S4.1's kind there first, the frame sent
   back with no bit changed; I do not see what it would tell of the second frame that a run with a flip does
   not.
8. **Bit 5 is held to the rule of outcome 10 by the judge, and a run in which it shows otherwise passes and halts
   the chain.** *The other way:* by hand, as in S4.2, each run read before the next is made.
9. **The chain**: run 0 alone, committed and read; then the runs to 5; runs 6 and 7 when it is told to; a halt at
   anything unplanned, nothing run again.
10. **The document has a schema of its own** (`write_map_v1`); the copied schema is not used in S4.3 and stays for
    S5. *The other way:* the copied schema, with `init_index` the RAM's address — it would say more than was
    shown.
11. **The image is not changed**; if it has to be, the owner hears of it first.
12. **Mutants**: the new ones, and every mutant of each file that is changed, judged by the tool before the board;
    not the complete set. The list has 2,697 today, and the complete set has not been run on a tree of S4
    (section 18). *The other way:* the complete set once, on the tree as built and reviewed — of the order of two
    days on the owner's server (section 8 reckoned a day and a half for 2,286). Where the tool runs, and its cost
    then, is put to the owner when the list is known.
13. **An external review of the "as built" commit**, before the mutants and the board. The reviews of S4.0/S4.1
    and of S4.2 each found faults (sections 17 and 27). Whether one is made is the owner's to say.
14. **Words for the board**, three: part 1, runs 0 to 5 — run 0 alone, stored, committed and read, then the chain;
    part 1, runs 6 and 7, when the six are read; part 2, when part 1 is complete and read — its runs 6 and 7
    with it, if part 1's passed. *The other way:* one word for all of it, or one for each run.
15. **After a stop in a run that wrote**, the board is switched off and on by hand; that is asked of the owner.
16. **No pass over all of block type 0 in this step**, and no run for the cause of bit 5; each a step of its own,
    proposed after S4.3 if the owner wants it.
17. **What S4.3 will not show**, as listed.

If this is agreed, the host side is built in the order above and its "as built" section is what the owner sees
next.

## 32. Decisions on S4.3 (owner, 2026-12-06)

The owner: all seventeen points of section 31 as recommended.

1. **A run is one word of one frame**: 32 cells, 64 writes; eight runs a part.
2. **Three states a run**; the frames are read before, with the run's last cell turned over, and after.
3. **Two parts**: `up` (the RAM as loaded, each cell from 0 to 1 and back) and `down` (every cell set by user logic,
   each from 1 to 0 and back); part 2 when part 1 is complete and read.
4. **The runs and the order of the cells by the rule of section 31**: the frames by address, in a frame the lower
   word first, in a word the cells by number.
5. **The bounds of a run**: one address, one place — the run's word, all its cells — 64 writes.
6. **A cell that does not follow ends the run and halts the chain.**
7. **The frame at `0x00401223` is written**, with the frame at the address after it as read, in the last two runs of
   a part, with the column after read in every state. For that one frame section 3's "only frames in which S2 found
   cells are sent" is set aside: the second frame of those writes is the frame at `0x00401280`.
8. **Bit 5 is held by the judge to the rule of outcome 10**; a run in which it shows otherwise passes and halts the
   chain.
9. **The chain**: run 0 alone, committed and read; then the runs to 5; runs 6 and 7 when it is told to; a halt at
   anything unplanned, and nothing run again.
10. **The document has a schema of its own**, `write_map_v1`; the copied schema is not used in S4.3.
11. **The image is not changed**; if it has to be, the owner hears of it first.
12. **Mutants**: the new ones, and every mutant of each file that is changed, judged by the tool before the board;
    not the complete set. Where the tool runs, and its cost, is put to the owner when the list is known.
13. **An external review of the "as built" commit**, before the mutants and the board.
14. **Three words for the board**: part 1, runs 0 to 5; part 1, runs 6 and 7; part 2.
15. **After a stop in a run that wrote**, the board is switched off and on by hand.
16. **No pass over all of block type 0 in this step, and no run for the cause of bit 5.**
17. **What S4.3 will not show** is as section 31 lists it.

`44bb3f2` is pushed. The host side is built next, in the order section 31 gives; its "as built" section follows here
before anything is put to the owner for review.

## 33. S4.3 as built (2026-12-06; host side, nothing on a board yet)

Section 31 is the proposal and section 32 the owner's decisions. This section says what was built, what a rehearsal
on the twin showed, what a review of the tree found before it was committed and what was done about it, where the
programs differ from section 31, and what they do not hold. **Nothing of S4.3 has been run on a board.** What is
said of a run below is of the twin, a program written here.

### The runs

The rule of section 31 gives, from the stored map and the census, the eight runs it listed; the lists' program
prints them (`python3 host/s4_3_states.py`), and the numbers section 31 worked out in a scratch computation are the
numbers the program gives:

| run | frame | word | cells | the address after | reads a state | records | words, part 1 | words, part 2 |
|---|---|---|---|---|---|---|---|---|
| 0 | `0x00401220` | 61 | 72 to 190 | `0x00401221` | 24 | 404 | 221,302 | 221,558 |
| 1 | `0x00401220` | 62 | 8 to 254 | `0x00401221` | 24 | 404 | 221,302 | 221,558 |
| 2 | `0x00401221` | 61 | 73 to 191 | `0x00401222` | 24 | 404 | 221,302 | 221,558 |
| 3 | `0x00401221` | 62 | 9 to 255 | `0x00401222` | 24 | 404 | 221,302 | 221,558 |
| 4 | `0x00401222` | 61 | 64 to 182 | `0x00401223` | 24 | 404 | 221,302 | 221,558 |
| 5 | `0x00401222` | 62 | 0 to 246 | `0x00401223` | 24 | 404 | 221,302 | 221,558 |
| 6 | `0x00401223` | 61 | 65 to 183 | `0x00401280` | 36 | 440 | 238,582 | 238,838 |
| 7 | `0x00401223` | 62 | 1 to 247 | `0x00401280` | 36 | 440 | 238,582 | 238,838 |

- **Sixteen sets**: `s4_3u0` to `s4_3u7` for part 1 (the kind `up`), `s4_3d0` to `s4_3d7` for part 2 (`down`). Each is
  written whole by `tests/test_prober_image.py` with the others (`build/prober/expected_s4_3*.json`): its parameters,
  its list of reads, its list of accesses, its write block. The list of accesses has 13,720 entries (13,651
  accesses) in part 1 and 13,848 (13,779) in part 2.
- **Three states, 64 writes, 70 sets of readings**, as section 31 has them. The block: one address, one place — the
  run's word with the mask of its cells, by the stored map all 32 bits — and each cell's flip twice.
- **The image is the one that ran S4.0 to S4.2**: sha256 `413c28e3…6189`, 23,392 bytes. Nothing of the prober was
  changed; point 5 of section 32 did not come up.

### What is new in the programs

- **`host/s4_3_states.py`**: the rule — the frames by address, in a frame the lower word first, in a word the cells
  by number — the three states, the list of accesses, the list of reads (S4.1's two columns, and the column after
  the frame written where the address after it lies in neither), the block. It is built on the functions of
  `host/s4_1_states.py`, which is not changed. A census with no address of block type 0 after a frame is refused.
- **`host/s4_3_judge.py`**: the judge of the step, on the judge of the stage (`host/s4_judge.py`, not changed), which
  holds every write as before. The eight points of section 31, below. One object of it for each set, which is what
  the run script asks of a judge: the eight runs of a part have one layout of the result, and the two parts two.
- **`host/s4_3_table.py`** and **`schemas/write_map_v1.schema.json`**: the tables of a part's runs closed into one,
  and the document.
- **`host/s4_3_chain.py`**: a part as a chain, made as `host/s2_3_chain.py` is.

      python3 host/s4_3_chain.py --dir DIR --part up                    where the chain stored in DIR stands; sends nothing, writes nothing
      python3 host/s4_3_chain.py --dir DIR --part up --go [--max-new N] go on with it on the board
          --edge             the runs at the edge of a column are made too
          --part-1 DIR1      for --part down: where part 1 is stored

- **`host/s1a_run.py`**: the sixteen sets in its table. For runs 6 and 7 the judge is given the frame S2.2 stored for
  `0x00401280`, taken from the raw words of the stored run that read it
  (`evidence/s2_2_17A6_2026-11-22/run06`: three states, the same each time, all zero); a run of S2.2 that did not
  pass, a result that is not the board's or a frame that differed between the states would be refused.
- **The twin** (`prober/twin_hal.c`, no part of the image): a fault `wstray@K`, the second frame of write K put at
  the address one below the one written; and `SM_BIT5=rule`, bit 5 of the status raised after a read that takes in
  a frame with a place of the shift registers' map or a frame in which a write left a bit turned over — what
  S2.2 and S4.2 showed of the board, said in section 31, outcome 10. It is a model of what was seen, written here;
  it says nothing of why the board does it.

### The judge, point for point

1. **The lists and the block** are made again from the design's record, the census and the two stored maps, and the
   run's are held to them: the list of reads, the list of accesses, the block, the word of what the run may write,
   the number of writes.
2. **At each write** the bit at the place as reading B has it is held to what the part's state and the writes
   before it make it; reading C is held to differ from reading B in that one bit and in no other bit of the two
   frames. A write that is not the one the step has at that place of the write list is said. A record of reading A
   or B that says it read no frame — no prober writes one — is left to what the stage's judge says of it.
3. **The design, from the log alone.** The judge has a RAM of its own, turns a cell over at each write the schedule
   has — which cell, by the write list and S2.3's map — and holds every reading of the RAM to it. A reading that is
   not what the RAM holds is said with where it lies seen from the cell last turned over: the cell itself, its
   address in another memory, another address of its memory, or neither (outcome 4). The shift registers, the count
   of writes and the counter as in S4.2.
4. **The frames.** Every frame of the list in states 1 and 2 against state 0: the one place of the run's last cell
   differs in state 1 and nothing else, nothing in state 2. Each state against the frames S2.3 stored for the RAM
   all zero. Reading A of every write against the same two frames in state 0, with the bits the writes before it
   left turned over.
5. **The table**, a line a cell. A cell *follows* when: both of its writes are whole and are the step's; the bit
   read as the cell held it before the first write and the opposite before the second; and the design read the
   cell's old value at the last reading before the first write, the new value at every reading between the two, and
   the old value at the first reading after the second. (A write is whole when what was sent is its reading B with
   the flip and its reading C is what was sent: that each write changed the one bit and no other is in it.)
6. The five registers held to what S3.0 and S4.0 read; an edge of INIT.
7. **Bit 5.** The judge works out, from the schedule, the write list and the two maps, after which records bit 5
   is said to show — it writes no address and no count — and says whether it showed after exactly those, cleared
   each time. For each of the sixteen runs it works out 103, section 31's number. A run in which it shows otherwise
   passes, and its verdict says `bit_5.as_said: false`.
8. **At the edge of a column**: the second frame of readings A, B and C of every write is held to the frame S2.2
   stored — every such reading whose own transfer was clean, whatever code the prober gave its record; the frames
   of the column after are among those point 4 holds between the states.

### The chain

As section 31 has it. What it holds a stored run to: what S2.3's chain asks (the image, the design, the list of
reads and the list of accesses, each as loaded and as kept beside the run), the same of the write block, the word
the run was given for COR1, the run script's verdict, and the judge's own verdict on the raw words, made again and
held to the stored one. It reads the table and the run's number itself and does not take the word PASS for them.

- **Run 0 alone**: no run 1 before the directory of run 0 is committed as it stands. Held, not halted.
- **A passing run in which bit 5 is not as said halts it**, and the message says that going on is the owner's.
- **A passing run in which another bit of the status shows halts it** — a bit outside the error mask and outside
  the status of every clean run so far, the bits `host/status_seen.py` lists. No judge fails a run for one, and none
  has shown in a run of this stage. **This is more than section 31 fixed**; it is here because runs 1 to 5 are made
  one after the other with nobody reading in between (the review below, point 5).
- **A stored result the judge cannot read through halts it**, with what the judge raised.
- **Runs 6 and 7 only with `--edge`.** Without it the chain is held before run 6.
- **Part 2 only when part 1's chain is complete**, as stored where `--part-1` says. `--part-1` with the part `up`
  is refused.
- **Complete**: eight runs, and the tables together are the part — every cell of the map in exactly one table, at
  the map's place, following. Then `write_map.json` is written beside the runs; if a stored run no longer stands,
  it is taken away again.
- After a halt it says that the board is to be switched off and on by hand, and does nothing about it.

### The rehearsal: the sixteen sets on the twin

Not a test of the tree and not evidence: a script in scratch gave the twin the board's own lists — the census, the
two stored maps, the frames S2.3 stored — behind the pretend console the tests use, with `SM_BIT5=rule` and the
twin's STAT, COR0 and COR1 set to the board's values so that the judge of a board's run could pass, and drove both
parts through `s4_3_chain.drive`. Its output lies in no repository.

- **All sixteen runs pass.** The results have the planned sizes: 221,302 and 238,582 words in part 1, 221,558 and
  238,838 in part 2. In every run 32 of 32 cells follow, bit 5 shows after 103 records and after exactly those the
  rule names, and no other bit of the status shows.
- **Both chains end complete**, and each writes a `write_map.json` that the schema takes: 256 cells, 256 following.
- **A stored run takes about 1.5 MB** (the result 0.95 MB), a part about 12 MB.
- **Stored as evidence in a scratch copy of the tree and committed there**, the runs are judged again by the audit
  of every stored run and pass it. The whole suite in that copy (1,869 tests, the tree as it was before the review
  below) failed in six: five are the places that count the stored runs, below; the sixth is a test of the mutant
  tool that fails in any copy of the tree laid elsewhere, because it looks for the compiler beside the tree.
- **Five places count the stored runs, and each moves by one with every run stored**: in
  `tests/test_evidence_audit.py` the number of stored runs (289), the number judged PASS (243) and the number whose
  stored verdict is the judge's word now (287); in `tests/test_status_seen.py` the two counts of records (98 and
  55) and the list of runs in which a bit shows, which every run of S4.3 joins because bit 5 shows in each. They
  are changed in the commit that stores a run, as in every step so far.

### Where this differs from section 31

- **A bit 5 that does not clear does not end the run.** Section 31, outcome 10, said: "If it does not clear, the
  run ends there as in every stage", and section 24, outcome 16, said the same of S4.2. Both were wrong about the
  prober: what it holds the status to after a read is the error mask and PCFG_DONE (`prober/sm_core.c`, `s8_sts`),
  and bit 5 is in neither. Since stage 8 a bit 5 that stays is recorded as staying and met again at the next read,
  and the run goes on (`tests/test_prober_s2_2.py`,
  `test_a_bit_5_that_does_not_clear_is_recorded_so_and_met_again_at_the_next_read`). As built: such a run goes
  through all its writes, the judge passes it and says bit 5 is not as said, and the chain halts **after** it. The
  image is not changed for this (section 32, point 5). In S4.2 it did not come up: bit 5 cleared each time.
- **What a stored run takes**: about 1.5 MB (the result is 0.95 MB), a part about 12 MB by the rehearsal, not the
  45 MB section 31 took from S2.2's runs. A board's run has its console log besides.
- **Two checks I had written are not in the programs, because nothing can reach them.** The chain held the five
  registers of each run to those of run 0: every run's judge holds them to what S3.0 and S4.0 read, so two passing
  runs cannot differ in them. The judge held the number of writes by user logic to the part's: a run whose log has
  another number has another list of accesses, which is said first. Neither had a test that could fail.
- **Conditions of "follows" that another condition implies are not written**: what the bit read after a write and
  that the write changed no other bit (the write is whole, and reading B is held), and reading A of the second
  write (it is reading B, or the write is not whole). My own screening found the second of these: its mutant lived.
- **Found by the tests, in the judge as first written**: a write that turned over another bit than the step has at
  that place was said, and its cell still counted as following. It does not now.

### The review of the tree before it was committed (2026-12-06)

Another model read the tree as built, before this commit; the owner passed its findings on. Each was checked
against the source or made to happen. All six stand, and all are corrected in this commit:

1. **A mutant of the run script had gone stale**: the line it changes ended the table of sets with `}}` and now
   ends with `},`, the sets of S4.3 following. The one stale entry of the list; its text is put right. (I had
   looked for stale entries and read only the first lines of what the search printed.)
2. **At the edge of a column the judge did not hold the second frame in the very reading where a write stops.** It
   took the readings whose record has no code; a reading C that is not what was sent, and a reading B that is not
   reading A, have one. Made to happen on the twin (`wnext@1`, `flip2@10`): the changed second frame was not held
   to the frame S2.2 stored. Now every reading whose own transfer was clean is held. Such a run failed before too —
   the stage's judge says of it that reading C is not what was sent — and what was missing is the line that says
   *which frame* changed: section 31, outcome 11.
3. **Sections 24 and 31 on a bit 5 that does not clear**: above.
4. **Three edges of the judge.** A reading that differs in a bit of none of the four memories was said with nothing
   after the colon. A record of reading A or B that says it read no frame made the judge of the step look for a
   frame that was not there; it now leaves the record to the stage's judge, which fails it. The frame S2.2 stored
   was taken from a list of reads that is no whole number of words, cut short without a word, and a result of
   fewer than eight words raised an error of the wrong kind; both are refused now.
5. **The chain.** Part 1's sets were read outside what catches a refusal; `--part-1` with the part `up` was passed
   over in silence; and a bit of the status other than bit 5 did not halt it. All three as said under "The chain".
6. **The schema** took a document with no runs or no entries; **the commands** of the lists and of the judge had
   no test. Both have.

**Not done, and why.** With a record of reading **C** that says it read no frame, the stage's judge itself raises
(`host/s4_judge.py`, as it stands since S4.2). That file is not changed by this step, and it is not changed here:
the run script stores what a judge raises as the judge's error and fails the run, and the chain now halts at such
a stored result and says so. A test holds each of the two.

**Not taken over.** The review also gave a time for one run (about 1.5 s) and a count of the counter's ticks,
worked out from S4.2's runs. Neither was checked here, and nothing in this section rests on them.

### What the programs do not hold

- **Anything of the device.** On the twin the cells follow a write because the twin was written so; the second
  frame goes where the twin's successor table says. Whether the board's cells do, 256 times, at the sixty-fourth
  write as at the first, and what the board does with the second frame at `0x00401223`, is what the runs are for.
- **What section 31 lists under "What S4.3 will not show"**, unchanged. The twin makes one of them concrete: with
  `wstray`, zeros written over a frame that held zeros pass every check (`tests/test_s4_3_host.py`,
  `test_the_second_frame_gone_astray_at_the_edge_of_a_column`); a second frame not written at all (`wpad`) passes
  too.
- **Why bit 5 shows.** The rule is what two steps showed, held as a rule.
- The chain's `--go` path is not run by any test: it resets the board. Its parts are — the runner is given to
  `drive` in the tests, and the run script's dry run is asked through `refusal`.
- **A status bit the chain does not know stops it only after the run that showed it.** Nothing in the image looks
  for one.

### Tests and mutants

- **`tests/test_s4_3_host.py`, 79 tests**: the rule on the stored map and on made-up ones, the lists entry for
  entry, the sixteen sets, the frame S2.2 stored, the judge on the twin — clean runs of both parts and at the edge,
  and each fault the twin has for a write — results changed by hand where the twin has no such fault, the table and
  the schema, runs made, stored and judged through the run script, and the chain.
- **The whole suite: 1,876 tests, all pass** (two skipped, as before: they are for a part 1 that is not stored yet
  — *wrong way round, corrected 2026-12-07 (section 47): the two are tests of S2.5 for the time before its part 1
  was stored, and are skipped because it is stored*).
  About 25 minutes here.
- **The mutant list has 2,894 entries; 197 are of S4.3** — 37 of the lists, 88 of the judge and its layouts, 18 of
  the table, 50 of the chain, 4 of the run script. No entry is stale, and no name is there twice.
- **My own screening, which is not the tool's verdict**: each of the 197, one at a time, against the new test file.
  Of the first 177, five lived: two were conditions of "follows" that another implies (taken out, with their
  mutants), three were lines no test reached (tests written). The 176 then all died. Of the 21 written for the
  review's corrections one lived — the judge held a second frame in a reading whose own transfer was not clean, and
  no test had such a reading — and a test was written; all 21 die. The 176 were not screened again after the
  review's corrections; the tool judges all of them.

### What is next, in the order section 31 fixed

1. The review by another model (section 32, point 13) is the one above. It read the tree before this commit; the
   corrections made for it have been read by nobody but me, and the mutant tool judges them.
2. The mutant tool on what it has not judged and on every mutant of each file changed (point 12): **423** — the
   197 of S4.3 and the other 226 of `host/s1a_run.py`, the one file with mutants that the step changed
   (`host/s4_judge.py` and `host/s4_1_states.py` are as they were). The owner said on 2026-12-06 to run it here and
   on the server at the same time; the two records are then compared line for line. The cost was put as an
   estimate, not measured: about four hours here with four jobs, seven to eight on the server.
3. On the owner's word, and only then: the board, in the three steps of point 14 — run 0 of part 1 alone first.

## 34. The tool's run of the 423 (2026-12-06 to 2026-12-07)

The tool was started on `dc0bfc2`, the tree of section 33, on this machine and on the owner's server at the same
time, as the owner said: the same 423 mutants, the same script. This section is of the run here. The server's run
was not over when this was written; its record is to follow, and is to be compared with this one line for line.

### The run

- `evidence/host_checks/mutants_2026-12-06_s4_3.txt`: started 2026-12-06 22:17:31Z, ended 2026-12-07 04:35:38Z,
  four jobs, no board. The record has the script that chose the mutants.
- The unmutated tree: 1,876 tests OK, and all 22 sets of nearest tests pass.
- **423 judged, 423 killed, each by its nearest tests. None survived, none broken, none stale.** The 197 of S4.3
  are among them, and with them the 21 written for the corrections the review led to, which nobody but me had
  read. The four copies were restored and pass.
- 372 of the 423 are killed by at least one failed assertion. The other 51 are killed by tests that raise an
  error and by no failed assertion; the tool counts both as killed.

### What it took, against what was said

Section 33 put the cost at about four hours here. **It took six hours and eighteen minutes.** The estimate was not
measured, and it was too low for the older mutants of `host/s1a_run.py`: 57 of them have seven test files as their
nearest tests, 245 tests a run.

The server's run, with two jobs, had judged 218 of the 423 when the run here ended — the 197 of S4.3 and 21 of the
others — all killed. Section 33 said seven to eight hours for it. It will take well over that; how long is not
known yet.

### What is next

1. The server's record, when its run ends: compared with this one line for line, and stored.
2. On the owner's word, and only then: the board, in the three steps of point 14 of section 32 — run 0 of part 1
   alone first, stored, committed as it is, and read before anything goes on.

### The server's record (added 2026-12-07, after section 37 was written)

- `evidence/host_checks/mutants_2026-12-06_s4_3_server.txt`: started 2026-12-06 22:17:38Z, ended 2026-12-07
  11:25:40Z, two jobs, exit 0. **Thirteen hours and eight minutes**, against the seven to eight that section 33
  said.
- Line for line the output of the run here, but for the count of copies in the line `restored` (two there, four
  here): 451 lines each, that one differs. **The same 423 verdicts, by the same tests: 423 killed, none survived,
  none broken, none stale.** Two machines of different make, two versions of Python.
- The script run there has the sha256 of the one stored in the record of the run here.
- The server's tree was looked at after the run, not before it: at `dc0bfc2`, nothing changed or new. No job of
  the tool was left there, and the directory its copies were made in was empty.

## 35. S4.3 on the board: run 0 of part 1 (2026-12-07) — PASS

On the owner's word of 2026-12-07 — the push, then run 0 — after `5a77f84` was pushed. The server's run of the 423
mutants was still going; the run here had judged all of them (section 34). Nothing heavy ran on this machine while
the board was in use.

### The run

- The set `s4_3u0`, through the chain, one run and no more
  (`host/s4_3_chain.py --dir evidence/s4_3_part1_17A6 --part up --go --max-new 1`): the frame at `0x00401220`,
  word 61, the 32 cells S2.3's map has in that word, 64 writes. The RAM as loaded, every cell 0 → 1 → 0.
- Precheck 05:09:25 UTC (`precheck_console.log`): the prompt, the U-Boot of this board's card, status `50033004`
  as S4.2's second run had left it, `s2a.bit` with `filesize=1fcc13`; a `reset`; `Model: Ebang EBAZ4203`, status
  `a802000a`.
- 05:09:36–05:16:35 UTC: the run (`run00/`, `first_run.out`, `first_run.times`); the chain returned 0.
- The prober: `SM10 start`, `SM10 end status=00000001 records=00000194 anomalies=00000000 words=00036076`: 404
  records, 221,302 words, as the plan has them. The result was pulled in 109 pieces, none twice; the board's
  checksum of it is the host's and the card's copy was read back.
- No word of a fault or a restart in the console log.
- Stored and committed as it came (`867b43b`) before it was read. The chain finds run 0 committed as it stands.
- The run did not stop and every bit was written back: the board was not switched off.

### What it shows

**Outcome 1 of section 31 for these 32 cells: each bit that S2.3 located by reading is the cell.**

- **The 64 writes.** For each, readings A and B of the frame and of the frame after it are the same; the stream
  that stood in the buffer is the plan's, word for word — reading B with the one bit turned over; the transfer
  ended after 36 to 38 polls (37 in 41 of them) with status `50033004`; reading C is what was sent, one bit other
  than reading B; STAT after it is `0x46107ffc`. No record has a stop code.
- **The 32 cells** — cells 72 to 126 and 136 to 190, the even ones of each group of four: by S2.3's map, bits 15
  down to 0 of the word for the RAM's second memory at addresses 8 to 62, and bits 31 down to 16 for its third.
  For every one: the bit read 0 before the first write and 1 after it, 1 at both readings before the second write
  and 0 after it; the design read 0 at that address before, 1 while the bit was turned over, 0 after. **32 of 32
  follow.**
- **Everything else the design read stayed as it was**: 4,480 readings of the RAM over 13,651 accesses, each of
  them what the judge's own copy of the RAM holds at that access — 0 at every address but the one whose cell was
  turned over at the time. The design counted no write of its own and says nothing wrong; its identification is
  the design's.
- **The 72 frames of the two columns, read in each of the three states.** Before and after, the same. In the
  second state — read while the run's last cell, cell 190, was turned over — one bit differs, and it is that cell's:
  word 61, bit 16 of `0x00401220`. Against the 36 frames S2.3's code run stored: no bit differs in the first and
  third states, one in the second.
- **Bit 5 of the status showed after exactly the 103 records the rule of section 31 names**, and after no other;
  it cleared each time. No other bit outside the error mask showed.
- IDCODE, CTL0, COR0 and COR1 read the same before the first state and after the last, and what S3.0 and S4.0
  read: `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` all 66 times.
- No edge of INIT in any status word, and none before the run (the header's first status word `50021004`).
- The counter going on at each of 140 readings (largest step 3,475,334).

### What it does not show

As the verdict says of itself: whether the second frame of the stream is written; anything of a frame the run does
not read; frames other than the one written and the one after it while a cell other than the last is turned over;
two bits of a frame changed at once.

### Tests

- The five places that count the stored runs moved by one in `867b43b`, and the run joined the list of runs in
  which bit 5 shows. Those two files pass (27 tests).
- **The whole suite on that tree, with no board: 1,876 tests, OK** (two skipped, as before: they are for a part 1
  that is stored whole), 1,497 s. It ran after the run was over.

### What is next

On the owner's word: runs 1 to 5 of part 1, one after another through the chain. Runs 6 and 7 write
`0x00401223` and wait for a word of their own (section 32, point 14).

## 36. S4.3 on the board: runs 1 to 5 of part 1 (2026-12-07) — all PASS; 192 of the 256 cells

On the owner's word of 2026-12-07 — the push, then runs 1 to 5 — after `36e9249` was pushed. Nothing heavy ran on
this machine while the board was in use.

### The runs

- Through the chain, a reset before each (`host/s4_3_chain.py --dir evidence/s4_3_part1_17A6 --part up --go
  --max-new 5`). Precheck 06:04:13 UTC (`precheck_chain_console.log`): status `50033004` as run 0 had left it,
  `s2a.bit` with `filesize=1fcc13`, a `reset`, `a802000a`. The five runs 06:04:21–06:39:19 UTC
  (`chain_to_run5.out`, `chain_to_run5.times`), seven minutes each; the chain returned 0.
- Each: `SM10 end status=00000001 records=00000194 anomalies=00000000 words=00036076` — 404 records, 221,302
  words. The board's checksum of each result is the host's, and the card's copy was read back.
- In runs 1, 2 and 3 one piece of the 109 came over the console three or four words short the first time and was
  pulled again, as the run script's rule has it and records it; 102 of the 236 runs stored before had the same.
- No word of a fault or a restart in any console log.
- Stored and committed as they came (`7cab142`) before they were read.
- No run stopped and every bit was written back: the board was not switched off.

| run | set | frame written | word | frame after it | cells (S2.3's numbers) | writes | cells that follow | polls of the 64 transfers | bit 5 after |
|---|---|---|---|---|---|---|---|---|---|
| 0 | `s4_3u0` | `0x00401220` | 61 | `0x00401221` | 72 to 190 | 64 | 32 of 32 | 36 to 38 | 103 records, as said |
| 1 | `s4_3u1` | `0x00401220` | 62 | `0x00401221` | 8 to 254 | 64 | 32 of 32 | 36 to 38 | 103, as said |
| 2 | `s4_3u2` | `0x00401221` | 61 | `0x00401222` | 73 to 191 | 64 | 32 of 32 | 37, 38 | 103, as said |
| 3 | `s4_3u3` | `0x00401221` | 62 | `0x00401222` | 9 to 255 | 64 | 32 of 32 | 36 to 38 | 103, as said |
| 4 | `s4_3u4` | `0x00401222` | 61 | `0x00401223` | 64 to 182 | 64 | 32 of 32 | 36 to 38 | 103, as said |
| 5 | `s4_3u5` | `0x00401222` | 62 | `0x00401223` | 0 to 246 | 64 | 32 of 32 | 36 to 38 | 103, as said |

### What they show

**For 192 cells — every cell S2.3 located in the frames `0x00401220`, `0x00401221` and `0x00401222` — the bit
located by reading is the cell.** No cell is in two runs.

In every one of the six runs, the same as section 35 has for run 0:

- **The 64 writes are whole**: readings A and B the same, the stream the plan's word for word, every transfer
  ended with status `50033004`, reading C what was sent and one bit other than reading B, STAT `0x46107ffc` after
  it. 384 writes in all, and no record with a stop code.
- **Each cell** read 0, then 1 after its first write, 1 at both readings before its second, 0 after it; the design
  read 0, 1 and 0 at that cell's address. No cell is one of those S2.3 found inverted.
- **Everything else the design read stayed as it was**: 4,480 readings of the RAM a run, each what the judge's copy
  of the RAM holds at that access. The design counted no write of its own.
- **The 72 frames of the two columns**: the same before and after; while the run's last cell was turned over, one
  bit other, that cell's. Against the frames S2.3 stored: 0, 1 and 0 bits.
- **Bit 5 after exactly the 103 records the rule names**, cleared each time; no other bit outside the error mask.
- IDCODE, CTL0, COR0, COR1 and STAT as in run 0. No edge of INIT. The counter going on at each of 140 readings
  (largest step 3,481,483).

Runs 4 and 5 are the first whose stream carries `0x00401223` — the last frame of the column — as its second
frame, as read. Readings A, B and C of it are the same in all 128 writes, and the 72 frames show no change. The
runs cannot show whether that second frame was written (section 31).

### Tests

- The places that count the stored runs moved by five in `7cab142`; those two files pass (27 tests).
- **The whole suite on that tree, with no board: 1,876 tests, OK** (two skipped, as before), 1,592 s. It ran after
  the runs were over, and was over before the board was used again.

### What is next

Runs 6 and 7 of part 1 write `0x00401223`: the frame after it in the stream is `0x00401280`, a frame of the
column after, in which S2 found no cell. They are made only with `--edge`, on a word of the owner's for them
(section 32, point 14). After a halt in one of them the board is switched off and on by hand.

## 37. S4.3 on the board: runs 6 and 7, and part 1 complete (2026-12-07) — 256 of 256 cells follow

On the owner's word of 2026-12-07 — the push, then runs 6 and 7 — after `f427786` was pushed. The whole suite had
ended before the board was used. `evidence/s4_3_part1_17A6/RESULT.md` has the part whole.

### The runs

- Through the chain with the edge allowed (`host/s4_3_chain.py --dir evidence/s4_3_part1_17A6 --part up --go
  --edge --max-new 2`), a reset before each. Precheck 07:09:02 UTC (`precheck_edge_console.log`): `50033004`,
  `filesize=1fcc13`, a `reset`, `a802000a`. The two runs 07:09:10–07:24:11 UTC (`chain_edge.out`,
  `chain_edge.times`); the chain returned 0 and says: complete.
- Each: `SM10 end status=00000001 records=000001b8 anomalies=00000000 words=0003a3f6` — 440 records, 238,582
  words, as the plan has them for a run that reads the column after too. The board's checksum of each result is
  the host's, and the card's copy was read back. One piece of each came short the first time and was pulled again.
- No word of a fault or a restart in either console log.
- Stored and committed as they came (`1afcdf1`), with the `write_map.json` the chain wrote, before they were read.
- No run stopped and every bit was written back: the board was not switched off.

### What they show

**Runs 6 and 7 are as the six before them: 64 whole writes each, 32 of 32 cells follow, bit 5 after exactly the
103 records of the rule.** The frame written is `0x00401223`, words 61 and 62; cells 65 to 183 and 1 to 247.

What is their own — the second frame of every write's stream is `0x00401280`, in the column after:

- **Every reading of that frame is the frame S2.2 stored, all zero**: readings A, B and C of each of the 64
  writes, 192 a run.
- **The 108 frames of the three columns, read in each of three states, are the same before and after**; with the
  last cell turned over, one bit other, that cell's. The 36 frames of the column after are the same all three
  times.
- The transfers ended as in every other run: 36 to 38 polls, status `50033004`; STAT `0x46107ffc` after each.
  No bit of the status but bit 5 showed. The counter's largest step is 5,194,954 — the states are longer — and
  within what the judge allows.

Outcome 11 of section 31 did not come: nothing the runs read was changed by a write whose second frame lies across
the end of a column. They cannot show whether that frame was written, or that it went to `0x00401280` and not to
a frame they did not read; it carried the bits just read at `0x00401280`, which are all zero.

### Part 1

**Complete: outcome 1 of section 31 for the RAM as loaded.** The chain's closing, from the eight stored runs
judged again from their raw words: 256 cells in S2.3's map, 256 in a table, each in one table only and at the
place the map has for it, **256 follow**. 512 writes, each whole. `write_map.json` is written and the schema
takes it. Bit 5 as said in all eight runs; no other bit outside the error mask in any (`status_seen.json`).

- Cell 8, which S4.2's first run wrote, is as that run had it: the same bit, 0 → 1 → 0, the design following
  (run 1). Cell 190 was written from 1 to 0 in S4.2; that comparison is part 2's (outcome 13).
- **The stored part takes 43 MB.** Section 33 said about 12 MB from the rehearsal: the twin's runs have no console
  log, and a board's run has one of 3.6 MB.
- Each run took seven to seven and a half minutes; the part, three sittings between 05:09 and 07:24 UTC.

### Tests

- The places that count the stored runs moved by two in `1afcdf1`; those two files pass (27 tests).
- **The whole suite on that tree, with no board: 1,876 tests, OK** (two skipped, as before), 1,523 s. It ran after
  the runs were over. `RESULT.md` and `status_seen.json` were added after it; the two files that go over every
  stored run pass with them there.

### What is next

Part 2, on a word of the owner's for it (section 32, point 14): the same eight runs with the RAM first set to
ones by user logic, every cell 1 → 0 → 1 (`--part down --part-1 evidence/s4_3_part1_17A6`), run 0 alone first.
The server's record of the 423 mutants is still to come (section 34).

## 38. S4.3 on the board: run 0 of part 2 (2026-12-07) — PASS

On the owner's word of 2026-12-07 for part 2: the board to be looked at, and part 2 begun if nothing is wrong with
it. The three commits after `f427786` were not pushed when it was made. The server's record of the 423 mutants had
been stored (section 34). Nothing heavy ran on this machine while the board was in use.

### The run

- The set `s4_3d0`, through the chain, one run and no more (`host/s4_3_chain.py --dir evidence/s4_3_part2_17A6
  --part down --part-1 evidence/s4_3_part1_17A6 --go --max-new 1`): the frame at `0x00401220`, word 61, the 32
  cells S2.3's map has in that word, 64 writes. The RAM first set to ones by the design, every cell 1 → 0 → 1.
  The chain found part 1 complete before it made the run.
- **A first try at the precheck, 18:09:39 UTC, got no reply**: forty Ctrl-C, not one byte back, and six seconds
  of listening after it with nothing sent brought none either. Nothing else was sent; the chain was not started.
  It was reported to the owner, who then said to look again. What was done at the board in between was not said.
- Precheck 18:11:35 UTC (`precheck_console.log`, which begins with the forty of the first try): the prompt, the
  U-Boot of this board's card, status `a802000b` — not the `50033004` part 1 had left, but that of a board that
  has come up and run nothing —, `s2a.bit` with `filesize=1fcc13`; a `reset`; `Model: Ebang EBAZ4203`, status
  `a802000a`.
- 18:11:46–18:18:53 UTC: the run (`run00/`, `first_run.out`, `first_run.times`); the chain returned 0.
- The prober: `SM10 start`, `SM10 end status=00000001 records=00000194 anomalies=00000000 words=00036176`: 404
  records, 221,558 words, as the plan has them. The result was pulled in 109 pieces; one of them, piece 8, came
  over the console a word short the first time and was pulled again, as the run script's rule has it and records
  it. The board's checksum of the result is the host's and the card's copy was read back.
- No word of a fault or a restart in the console log.
- Stored and committed as it came (`e6f416d`) before it was read. The chain finds run 0 committed as it stands.
- The run did not stop and every bit was written back: the board was not switched off.

### What it shows

**For these 32 cells, the other way round: each bit that S2.3 located by reading is the cell, set as well as
clear.**

- **The 64 writes.** For each, readings A and B of the frame and of the frame after it are the same; the stream
  that stood in the buffer is the plan's, word for word — reading B with the one bit turned over; the transfer
  ended after 36 to 38 polls (37 in 53 of them) with status `50033004`; reading C is what was sent, one bit other
  than reading B; STAT after it is `0x46107ffc`. No record has a stop code.
- **The 32 cells** — the cells of run 0 of part 1: cells 72 to 126 and 136 to 190, the even ones of each group of
  four. For every one: the bit read 1 before the first write and 0 after it, 0 at both readings before the second
  write and 1 after it; the design read 1 at that address before, 0 while the bit was turned over, 1 after. **32
  of 32 follow.**
- **The design's own 64 writes** set the RAM to ones before the first state, and the design counts 64 of them.
  **Everything else the design read stayed as it was**: 4,480 readings of the RAM over 13,779 accesses, each of
  them what the judge's own copy of the RAM holds at that access — 1 in all four memories at every address, but
  for the one cell turned over at the time. The design says nothing wrong; its identification is the design's.
- **The 72 frames of the two columns, read in each of the three states.** Before and after, the same. In the
  second state — read while the run's last cell, cell 190, was turned over — one bit differs, and it is that
  cell's: word 61, bit 16 of `0x00401220`. Against the 36 frames S2.3's code run stored, in which the RAM held
  zeros: 256 bits differ in the first and third states, 255 in the second, and each is a cell the RAM held set
  when the frames were read — 64, 63 and 64 of them in the frame written.
- **Bit 5 of the status showed after exactly the 103 records the rule of section 31 names**, and after no other;
  it cleared each time. No other bit outside the error mask showed.
- IDCODE, CTL0, COR0 and COR1 read the same before the first state and after the last, and what S3.0 and S4.0
  read: `0x13722093`, `0x00000501`, `0x02003fe5`, `0x00000000`. STAT `0x46107ffc` all 66 times.
- No edge of INIT in any status word, and none before the run (the header's first status word `50021004`).
- The counter going on at each of 140 readings (largest step 3,476,187).

### What it does not show

As the verdict says of itself: whether the second frame of the stream is written; anything of a frame the run does
not read; frames other than the one written and the one after it while a cell other than the last is turned over;
two bits of a frame changed at once.

### Tests

- The five places that count the stored runs moved by one in `e6f416d`, and the run joined the list of runs in
  which bit 5 shows. Those two files pass (27 tests).
- **The whole suite on that tree, with no board: 1,876 tests, OK** (two skipped, as before), 1,527 s. It ran after
  the run was over, and the board was idle while it ran.

### What is next

On the same word of the owner's, which was for part 2: runs 1 to 5, one after another through the chain, then runs
6 and 7, which write `0x00401223` (`--edge`). Each sitting is stored and committed as it came before it is read.

## 39. S4.3 on the board: runs 1 to 5 of part 2 (2026-12-07) — all PASS; 192 of the 256 cells

On the same word of the owner's as run 0 (section 38). Nothing heavy ran on this machine while the board was in
use.

### The runs

- Through the chain, a reset before each (`host/s4_3_chain.py --dir evidence/s4_3_part2_17A6 --part down --part-1
  evidence/s4_3_part1_17A6 --go --max-new 5`). Precheck 18:47:20 UTC (`precheck_chain_console.log`): status
  `50033004` as run 0 had left it, `s2a.bit` with `filesize=1fcc13`, a `reset`, `a802000a`. The five runs
  18:47:29–19:22:58 UTC (`chain_to_run5.out`, `chain_to_run5.times`), seven minutes each; the chain returned 0.
- Each: `SM10 end status=00000001 records=00000194 anomalies=00000000 words=00036176` — 404 records, 221,558
  words. The board's checksum of each result is the host's, and the card's copy was read back.
- In run 4 two pieces of the 109 came over the console short and were pulled again — piece 33 four words short
  once, piece 92 eight words short twice — and in run 5 piece 34, a word short once; as the run script's rule has
  it and records it. Runs 1, 2 and 3 had none.
- No word of a fault or a restart in any console log.
- Stored and committed as they came (`67c54e3`) before they were read.
- No run stopped and every bit was written back: the board was not switched off.

| run | set | frame written | word | frame after it | cells (S2.3's numbers) | writes | cells that follow | polls of the 64 transfers | bit 5 after |
|---|---|---|---|---|---|---|---|---|---|
| 0 | `s4_3d0` | `0x00401220` | 61 | `0x00401221` | 72 to 190 | 64 | 32 of 32 | 36 to 38 | 103 records, as said |
| 1 | `s4_3d1` | `0x00401220` | 62 | `0x00401221` | 8 to 254 | 64 | 32 of 32 | 36 to 38 | 103, as said |
| 2 | `s4_3d2` | `0x00401221` | 61 | `0x00401222` | 73 to 191 | 64 | 32 of 32 | 36 to 38 | 103, as said |
| 3 | `s4_3d3` | `0x00401221` | 62 | `0x00401222` | 9 to 255 | 64 | 32 of 32 | 36 to 38 | 103, as said |
| 4 | `s4_3d4` | `0x00401222` | 61 | `0x00401223` | 64 to 182 | 64 | 32 of 32 | 36 to 38 | 103, as said |
| 5 | `s4_3d5` | `0x00401222` | 62 | `0x00401223` | 0 to 246 | 64 | 32 of 32 | 36 to 38 | 103, as said |

### What they show

**For the same 192 cells as runs 0 to 5 of part 1 — every cell S2.3 located in the frames `0x00401220`,
`0x00401221` and `0x00401222` — from the other state: set, cleared by a write, set again by the next.** Each run
of part 2 has the cells of the run of part 1 with its number, at the same places.

In every one of the six runs, the same as section 38 has for run 0:

- **The 64 writes are whole**: readings A and B the same, the stream the plan's word for word, every transfer
  ended with status `50033004`, reading C what was sent and one bit other than reading B, STAT `0x46107ffc` after
  it. 384 writes in all, and no record with a stop code.
- **Each cell** read 1, then 0 after its first write, 0 at both readings before its second, 1 after it; the design
  read 1, 0 and 1 at that cell's address. No cell is one of those S2.3 found inverted.
- **Everything else the design read stayed as it was**: 4,480 readings of the RAM a run over 13,779 accesses, each
  what the judge's copy of the RAM holds at that access. The design counted its own 64 writes, those that set the
  RAM to ones, and no other.
- **The 72 frames of the two columns**: the same before and after; while the run's last cell was turned over, one
  bit other, that cell's. Against the frames S2.3 stored: 256, 255 and 256 bits, each a cell the RAM held set.
- **Bit 5 after exactly the 103 records the rule names**, cleared each time; no other bit outside the error mask.
  In each run they are the records after which it showed in the run of part 1 with the same number.
- IDCODE, CTL0, COR0, COR1 and STAT as in run 0. No edge of INIT. The counter going on at each of 140 readings
  (largest step 3,482,763).

### Tests

- The places that count the stored runs moved by five in `67c54e3`; those two files pass (27 tests).
- **The whole suite on that tree, with no board: 1,876 tests, OK** (two skipped, as before), 1,558 s. It ran after
  the runs were over, and was over before the board was used again.

### What is next

Runs 6 and 7 of part 2 write `0x00401223`: the frame after it in the stream is `0x00401280`, a frame of the
column after, in which S2 found no cell. They are made with `--edge`, on the owner's word for part 2 (section 32,
point 14, has part 2 as one step). After a halt in one of them the board is switched off and on by hand.

## 40. S4.3 on the board: runs 6 and 7 of part 2, and part 2 complete (2026-12-07) — 256 of 256 cells follow

On the same word of the owner's as runs 0 to 5 (sections 38 and 39). The whole suite had ended before the board
was used. `evidence/s4_3_part2_17A6/RESULT.md` has the part whole.

### The runs

- Through the chain with the edge allowed (`host/s4_3_chain.py --dir evidence/s4_3_part2_17A6 --part down --part-1
  evidence/s4_3_part1_17A6 --go --edge`), a reset before each. Precheck 19:51:46 UTC
  (`precheck_edge_console.log`): `50033004`, `filesize=1fcc13`, a `reset`, `a802000a`. The two runs
  19:51:54–20:07:07 UTC (`chain_edge.out`, `chain_edge.times`); the chain returned 0 and says: complete.
- Each: `SM10 end status=00000001 records=000001b8 anomalies=00000000 words=0003a4f6` — 440 records, 238,838
  words, as the plan has them for a run that reads the column after too. The board's checksum of each result is
  the host's, and the card's copy was read back. Two pieces of run 6 and one of run 7 came four or six words short
  the first time and were pulled again.
- No word of a fault or a restart in either console log.
- Stored and committed as they came (`e73bdef`), with the `write_map.json` the chain wrote, before they were read.
- No run stopped and every bit was written back: the board was not switched off.

### What they show

**Runs 6 and 7 are as the six before them: 64 whole writes each, 32 of 32 cells follow, each cell 1, 0, 1 in the
frame and at the design's port, bit 5 after exactly the 103 records of the rule.** The frame written is
`0x00401223`, words 61 and 62; cells 65 to 183 and 1 to 247 — the cells of runs 6 and 7 of part 1.

What is their own — the second frame of every write's stream is `0x00401280`, in the column after:

- **Every reading of that frame is the frame S2.2 stored, all zero**: readings A, B and C of each of the 64
  writes, 192 a run.
- **The 108 frames of the three columns, read in each of three states, are the same before and after**; with the
  last cell turned over, one bit other, that cell's. The 36 frames of the column after are the same all three
  times.
- The transfers ended as in every other run: 36 to 38 polls, status `50033004`; STAT `0x46107ffc` after each.
  No bit of the status but bit 5 showed. The counter's largest step is 5,196,126 — the states are longer — and
  within what the judge allows.

Outcome 11 of section 31 did not come in part 2 either: nothing the runs read was changed by a write whose second
frame lies across the end of a column. As in part 1, they cannot show whether that frame was written, or that it
went to `0x00401280` and not to a frame they did not read; it carried the bits just read at `0x00401280`, which
are all zero.

### Part 2

**Complete: outcome 1 of section 31 for a RAM the design had set to ones.** The chain's closing, from the eight
stored runs judged again from their raw words: 256 cells in S2.3's map, 256 in a table, each in one table only and
at the place the map has for it, **256 follow**. 512 writes, each whole. `write_map.json` is written and the schema
takes it. Bit 5 as said in all eight runs; no other bit outside the error mask in any (`status_seen.json`).

- **Outcome 12 did not come: no cell follows in one part and not in the other.** Held cell against cell from the
  tables of the sixteen stored verdicts: each run of part 2 has the cells of the run of part 1 with its number, at
  the same places, written in the same order, at the same records; 256 follow in each part. Part 1: 0, 1, 1, 1, 0
  at the five readings of a cell's two writes. Part 2: 1, 0, 0, 0, 1.
- **Bit 5 showed after the same records in both parts**, run by run: in each run it showed where the rule says,
  and the rule names the same records for a run of part 2 as for the run of part 1 with its number.
- **Outcome 13 did not come: cell 190 is as S4.2 had it.** S4.2's second run wrote word 61, bit 16 of
  `0x00401220` from 1 to 0 and back in a RAM set to ones, and the design followed; run 0 of part 2 has the same
  bit, the same way, the design following. Cell 8 against S4.2's first run was part 1's (section 37).
- **The stored part takes 43 MB**, as part 1.
- Each run took seven to seven and a half minutes; the part, three sittings between 18:11 and 20:07 UTC, after a
  first try at 18:09 at which the board gave no reply (section 38).

### S4.3

Both parts are complete. For every one of the 256 cells S2.3 located by reading, in the four frames `0x00401220`
to `0x00401223`: the bit, written through the configuration port, is the cell the design reads — set from clear
and cleared from set, and written back each time — 1,024 writes in sixteen runs, each whole, and nothing else a
run read changed. What the step does not show is as section 31 lists it and as the two `RESULT.md` have it; first
of all, whether the second frame of a write's stream is written.

### Tests

- The places that count the stored runs moved by two in `e73bdef`; those two files pass (27 tests).
- **The whole suite on that tree, with no board: 1,876 tests, OK** (two skipped, as before), 1,598 s. It ran after
  the runs were over. `RESULT.md` and `status_seen.json` were added after it; the two files that go over every
  stored run pass with them there.

### What is next

Nothing is planned on the board. Section 5 leaves it to the owner whether S4 goes on to S4.4 — the shift registers
of `s2a`, the 110 sites of `s2b` — or closes here; and section 32, point 16, has two steps that may be proposed
after S4.3 if the owner wants them: a pass over all of block type 0 after a write, and a run for what raises bit
5. None of the three has a proposal yet.

## 41. What raises bit 5 — a first part, from the stored runs alone (proposal, 2026-12-07)

The owner, asked on 2026-12-07 whether S4.4 or the cause of bit 5 should come first, agreed the order I advised:
bit 5 first, and of it first the part that needs no board; S4.4 after. This section is the proposal for that part.
**Nothing in it goes on a board, and nothing is written anywhere but to files of this repository.** A second part,
with writes, would be a proposal of its own (point 9).

### Why before S4.4

- S4.4 would write the frames of the shift registers, `0x00001820` to `0x00001823`. Under `s2a` every read that
  takes them in raises bit 5 as they are loaded: the two reads at `0x0000181e` and `0x00001821` are six of the 103
  records of every run of S4.3 (section 31, outcome 10). The chain of S4.3 holds each run to a rule for bit 5 and
  halts where it is not kept. For those frames there is no rule to hold a run to.
- A LUT used as logic (S5) is changed in many bits of a frame at once. S4.3 lists "two bits of a frame changed at
  once" among what it does not show.
- It is a flag of the device named for an error, raised by what this project now does on purpose. `SEU_EN` is
  never set and nothing acts on the flag; what it reports is still worth knowing before the writes get wider.

### What is on file

- The bit is bit 5 of `devcfg.INT_STS`, `PCFG_SEU_ERR` by UG585's register reference. It clears when written
  and has not come back by itself (S2.2 on). COR1 reads `0x00000000`: by that register's word, continuous
  readback CRC is not enabled (S4.0).
- From S2.2 on every record has the status read after it, and each frame of a read is stored. **114 stored runs
  have such records** — S2.2 to S4.3, under the designs of S2, S3 and S4 — some 47,000 records, bit 5 after
  6,436 of them. S1b.4 and one run after it met the bit while reading block type 1, with
  the status of the transfers only.
- Two readings of it stand in the documents, and they do not agree:
  - *by who wrote*: "the bit follows a change made by a write through PCAP, in either direction, and not the
    design's own writes to the RAM" (section 30, of S4.2's two runs);
  - *by content*: it goes with what the frame read holds and not with the action before the read (S3.3,
    `docs/s3_plan.md`, section 39); and in S2.3's singles it showed after the read of the frame in which the
    design itself had set one cell, 256 times.
- Counted from S4.3, for one frame of the LUT RAM against that frame as loaded: 0 bits other, not raised; 1 bit
  other, raised; 63 other, raised; 64 other — the frame's every cell — not raised. In the shift registers' frames
  (S2.4): raised with the content as loaded and with one to four cells turned over, not raised with all zeros,
  all ones or the code pattern.
- A guess, from general knowledge and nothing measured here: each frame carries check bits, and the flag is the
  device's check of a frame it reads back. It stays a guess. It is not put into any program, and it does not
  choose what is tabulated.

### What the first part does

One pass over the 114 stored runs, by a script, on the host:

1. **A table of every read**: the run, the design, the record, the address, the frames it took in (named by
   the census, as the walk named them — no arithmetic on addresses), each frame's content by its hash, the
   state of the run, and whether bit 5 showed after it.
2. **Is the flag a function of what was read?** For every pair of reads that took in the same frames with the
   same contents: did bit 5 show after both or after neither. Counted over all runs, and across designs.
3. **Which frame of a read?** A read may take in more than one frame. A content of a frame is *quiet* if some read
   that took it in did not raise the bit. Is every read that raised it one with at least one frame not known
   quiet — and is that frame, where the read has only one such, always the same kind of frame?
4. **For each content that raises it, against a quiet content of the same frame** (where one is stored): how
   many bits differ, in which words, and — where a map of this project names them — which cells they are.
5. **The candidates held against the table**, each said here before the table exists:
   - (a) *by who wrote*: raised only where a bit of the frame stands changed by a write through PCAP;
   - (b) *by content alone*: the same frame content gives the same answer, whoever made it;
   - (c) *by the count*: raised when the number of bits other than in a quiet content of that frame is odd,
     not when it is even. It is drawn from the four counts above — 0, 1, 63, 64 — and from nothing else.
   For each: the number of reads it gets right and wrong, and every read it gets wrong, listed.
6. **The reads of block type 1** (S1b.4 and after) apart, as coarsely as they were recorded.

### What may come out, said beforehand

1. (b) holds with no exception and (a) fails on S2.3's singles: the reading of section 30 is withdrawn there, in a
   note that says so.
2. (b) fails: the same content read twice with different answers. Then the flag keeps something between reads;
   the table lists what stood before each such read. Not expected.
3. (c) holds over every frame for which a quiet content is stored, the shift registers' among them.
4. (c) holds for the LUT RAM and fails elsewhere, or fails at an even count other than 0 and 64 — the code
   pattern of S2.3, the states of S2.5 and S3 have such counts. Then the counts and places at which it fails are
   the finding.
5. For the shift registers' frames no quiet content of the loaded kind is stored, and (c) cannot be asked of
   them as loaded: said so, and it becomes a question for a second part.
6. Nothing simple: the table stands as the record, and what a board run would have to separate is listed.

### Points for the owner

1. **The runs**: all 114 with the status after each record, and the earlier reads of block type 1 apart. *The
   other way:* S4 alone — 22 runs; it would leave out S2.3's singles, which are what speaks against (a).
2. **A script and its record, not a program of the suite.** The script is stored whole with its output, as the
   records in `evidence/host_checks/` are, and the result says of itself that it is a reading of stored runs by
   a script nobody else has read. It has no tests and no mutants. Two checks are built into it instead: whether
   bit 5 showed is taken again from each run's raw words and held against the stored verdict, record by record;
   and frames are taken from the raw words by the judges' own functions, which are tested. *The other way:* a
   program under `host/` with tests, mutants and a review before its output is read — the rule for anything a
   board run is judged by. I advise the script here: nothing is judged by it and no run depends on it; and a
   second part, if there is one, gets a judge of the usual kind.
3. **The table is committed as the script made it, before it is read**; the reading is a second commit.
4. **What is said beforehand** is the list above; a candidate thought of after the table is read is marked as
   such.
5. **Closed book**: no bitstream is parsed, no database and no report of Vivado is opened; the guess about check
   bits stays in this document. The maps used to name cells are this project's own (`ram_map.json`,
   `srl_map.json`, `ff_map.json`, `rule.json`).
6. **Where it is stored**: `evidence/bit5_stored_runs_<date>/` — the script, the table, `RESULT.md`; a section
   here with the reading. No stored run is touched.
7. **No whole suite and no mutants for this part**, as no program and no test changes; if the audit's counts are
   moved by the new directory, those two test files are run and it is said.
8. **Cost**: the host alone, some minutes of running; one sitting to write the script and one to read the table.
9. **After it**: I report what the table shows and whether a write would separate what is left — two bits of one
   frame is the first that comes to mind. A second part is proposed only then, and goes on the board only on the
   owner's word for it. S4.4 after that, as agreed.

## 42. Decisions on the first part for bit 5 (owner, 2026-12-07)

The owner: all nine points of section 41 as recommended. And: `proposal.md` is brought up to where the work
stands, and after that the commits not yet pushed may be pushed.

1. **All 114 runs** that have the status after each record; the earlier reads of block type 1 apart.
2. **A script and its record**, not a program of the suite: no tests, no mutants; the two checks built in; the
   result says of itself what it is.
3. **The table is committed as made, before it is read.**
4. **The three candidates and the six outcomes of section 41 are what is said beforehand**; anything thought of
   later is marked so.
5. **Closed book** as stated there.
6. **Stored in** `evidence/bit5_stored_runs_<date>/`; no stored run is touched.
7. **No whole suite and no mutants** for this part; the two files that count stored runs, if the new directory
   moves them.
8. **The host alone.**
9. **A second part, with writes, is a proposal of its own** and goes on a board only on the owner's word for it.
   S4.4 after that.

`proposal.md` has the state of 2026-12-07 at its head and in the row of S4 (section 7 there).

## 43. Bit 5 in the stored runs: what the table shows (2026-12-07)

The first part of sections 41 and 42, made as agreed: a script, its table committed as made (`989c503`), then
read. `evidence/bit5_stored_runs_2026-12-07/RESULT.md` has it whole; this section is the short of it. No board was
used and nothing was sent.

### As made, against section 41

- 114 runs, 46,952 records, 44,486 reads of frames, bit 5 after 6,436. The script ran two minutes.
- Its two checks found nothing amiss: bit 5 after each record and the hashes of the frames, from the runs judged
  again from their raw words, are the stored verdicts'; every frame content was found in the raw words.
- **One thing is not as section 41 put it**: it said frames would be taken from the raw words "by the judges' own
  functions". The judges have no function that hands out a frame. The script takes the hash the judge gave each
  frame and looks the frame up in the run's raw words by it — every window of 101 words. Every one was found.
- Frames are named by the census, as said; 768 reads take in frames that are not one address after another.
- The script has no tests and no mutants, and nobody but me has read it (section 42, point 2).

### What it shows

1. **(b) holds, with no exception: the flag is a function of what was read.** 3,318 different reads were made
   more than once, 1,138 of them under more than one design; none has both answers.
2. **(a) fails**: 4,876 reads raised the bit with nothing standing changed by a write through PCAP. The sentence of
   section 30 is withdrawn there.
3. **(c) holds one way only.** Every content that did not raise the bit has an even number of ones — 7,744 of
   7,744 — so an odd count always raised it. But 663 contents with an even count raised it too.
4. **Two quiet contents of one frame are never fewer than four bits apart** (12,115 pairs looked at). Four bits
   other can be quiet or raise the bit; two bits other raised it the one time it was stored.
5. **"As loaded" is not "quiet"**: the frame `0x00001820` as `s2a` is loaded raised the bit at all 142 reads of
   it.
6. For one bit written into a quiet frame the stored runs give the rule S4.3 used; for several bits of one frame
   they give none.

Outcomes 1 and, in part, 4 of section 41 came; 2, 3, 5 and 6 did not.

### Thought of after the table was read

Marked as section 42, point 4, asks. The quiet contents of a frame look like the words of a code — all even, none
closer than four bits, one bit off always raising the bit. A candidate (d): one check, the same for every frame,
in which each place of a frame has a short word and a content is quiet when the words of its set bits cancel. It
has not been held against anything. The stored contents could be asked without a board.

### What is next

For the owner to say. What I would propose, in this order:

1. **Candidate (d) against the stored contents, on the host** — a second script of the same kind. If it holds, a
   run that writes several bits of a frame, or a frame of the shift registers, can be told beforehand where bit 5
   will show; if it fails, the stored runs have no such rule.
2. **A step on the board with more than one bit of a frame standing changed**, the cells of the LUT RAM, with the
   image as it is (one bit a write, the second write made before the first is undone) — what S4.3 lists as not
   shown, and the test of whatever (d) predicts. A proposal of its own, and the owner's word for the board.
3. S4.4, with a rule for bit 5 if one stands by then.

## 44. Candidate (d) against the stored contents (2026-12-07; said before anything is run)

The owner, on 2026-12-07, to the order section 43 proposed: the host first, then the board, and a push when both
have gone through and the matter is settled. This section is the host part, of the kind sections 41 and 42 agreed:
a script and its record, its table committed as made before it is read. **No board, nothing sent.** The step on
the board gets a proposal of its own after it, and the owner's word.

### What "settled" can mean here

A rule that says beforehand where bit 5 shows, which holds over the stored runs and then on the board. Not the
cause inside the device: for that there is UG585's line for the bit — "triggers when PL detects POST_CRC or ECC
error", as the census quotes it — and the guess of section 41, which stays a guess under the closed-book rule.

### Candidate (d), as it is asked

*Whether a content is quiet is decided by one check, the same for every frame: every place of a frame has a short
word of its own, and a content is quiet when the words of its set bits cancel to what the frame's quiet contents
give.* It was thought of after the table of section 43 was read, from three things in it: quiet contents all have
an even number of ones, no two of a frame are fewer than four bits apart, and one bit off always raises the bit.

If (d) holds, then bit by bit over two contents (their *difference*):

- the difference of two quiet contents of a frame is a pattern that changes nothing — call the set of everything
  that such differences give when combined **D**;
- a pattern of D, laid on a quiet content of *any* frame, gives a quiet content;
- so no content that raises the bit differs from a quiet content of its frame by a pattern of D.

### What the script does

From `table.json` of section 43 (which contents are quiet, which raise the bit, in which frame) and the frames'
words, taken from the raw words by their hashes as there:

1. **D from all frames together**: its size (how many independent patterns), and which words of a frame it
   touches.
2. **The test**: for every raising content, its difference from a quiet content of its frame — is it in D?
   Counted, and each one listed.
3. **The same with each frame's own quiet contents only** (D of that frame alone).
4. **Whether the test can fail at all — its power.** The frames are split in two halves, by their place in the
   order of addresses (even, odd). D is made from one half and asked of the other: how many of the other half's
   quiet differences it gives (these it must), and how many of its raising ones (these it must not). Both ways
   round.
5. **For the board**: the differences between quiet contents that lie wholly in the cells of the LUT RAM of `s2a`
   (S2.3's map), frame by frame, by how many bits — the patterns already seen quiet there.

### What may come out

1. No raising difference is in D, and the halves give a good part of each other's quiet differences: (d) is not
   contradicted by anything stored, and the test had the means to contradict it.
2. A raising difference is in D of all frames, none in a frame's own: the check is not the same in every frame.
3. A raising difference is in its own frame's D: quiet contents do not combine; there is no check of this kind.
4. No raising difference is in D, but the halves give next to nothing of each other: nothing was tested, and it
   is said so.

A count that holds here is no proof of (d): D is only what the stored runs happen to span.

## 45. Candidate (d) against the stored contents: what came (2026-12-07)

Section 44's script, its table committed as made (`eccb512`) and then read; and a second script for three things
thought of on reading it, committed as made too (`f683927`). `evidence/bit5_candidate_d_2026-12-07/RESULT.md` has
it whole. No board, nothing sent; no tests, no mutants, read by me only.

- **Nothing stored contradicts (d).** The differences between quiet contents of a frame, combined over all frames,
  give 3,103 independent patterns of 3,232 places; not one of the 3,978 raising contents differs from a quiet
  content of its frame by any of them, nor by what its own frame's give.
- **The test had less to it than outcome 1 says.** D made from one half of the frames gave 361 and 352 of the
  other half's quiet differences and none of its raising ones — but all except 15 and 16 of those are the same
  pattern standing quiet in another frame. "The same in every frame" was asked some 680 times; "adds up" 31 times.
  *(Corrected 2026-12-07, section 47: counted with every pair of a frame's quiet contents and not only those with
  its first, all except 10 and 11; "adds up" was asked 21 times.)*
  *(Seen after the table was read.)*
- **D is far from all that is quiet**, if (d) holds: it leaves 129 independent remainders among the places of a
  frame, where counting alone asks for 13 at least. So what D gives is a prediction, and what it does not give is
  none. *(After the table.)*
- **A prediction no stored run has asked**: in each of the four frames of the LUT RAM, two sets of four cells whose
  remainders cancel — in `0x00401220` the cells 126, 122, 44, 40 and the cells 190, 188, 202, 200. (d) says a frame
  with just those four other than a quiet content is quiet. No smaller set of the RAM's cells cancels.
  *(After the table.)*
- Thirteen places of word 50 are never other between two quiet contents; nothing stored varied them.

## 46. The step on the board for bit 5: sets of four cells, set through the design (proposal, 2026-12-07)

The owner's order: the host, then the board, then a push when both are through. **Nothing of this is built, and
nothing goes on the board before the owner's word for this step.**

### What is asked

Whether (d)'s prediction holds on the device: a frame of the LUT RAM in which just one of the sets of four of
section 45 is other than a quiet content does **not** raise bit 5, where one, two and three of those cells do.

### How — and why not through PCAP

Section 43 found the flag to be a function of what is read, whoever wrote it. So the cells can be set as S2.3 set
them: **through the design, by its own registers. The run reads; it sends no write of configuration memory.** It
is a run of stage 9 with the image of record, of the kind of S2.3's singles (66 states, two reads a state, four
minutes).

Section 43 proposed writes through PCAP for this, with the second made before the first is undone. That is a step
that writes, with all a step that writes asks for, and for the question of bit 5 it adds nothing. More than one
bit of a frame standing changed by writes is S4.3's open point still; I would take it up with S4.4, with a rule
for bit 5 in hand.

### The states (one run; the RAM as the design holds it when the frames are read)

All from zero unless said. A *set* is one of the eight of section 45 — two in each of four frames.

1. The base: all zero. Quiet (stored).
2. For each of the eight sets: its first cell; its first two; its first three; all four. 32 states.
   - one cell: raised (stored, always). Two: raised (no two quiet contents of a frame were ever fewer than four
     bits apart). Three: raised (an odd count always did). **Four: quiet — (d).**
3. For each of the two sets of `0x00401220`: the set with its last cell exchanged for another cell of the same
   frame, the cell next in number. **Raised** — were it quiet with the set quiet too, two quiet contents would be
   two bits apart. 2 states.
4. Both sets of `0x00401220` at once, eight cells: quiet, (d). 1 state.
5. The first set of `0x00401220` and the first of `0x00401221` at once: both frames quiet. 1 state.
6. All ones; then all ones with the first set of `0x00401220` cleared. All ones is quiet (stored); the second is
   **quiet — (d): what counts is the difference**. 2 states.
7. The base again.

Forty states. The reads: those that deliver the four frames, as the singles had them. What is predicted is, for
every state and each of the two reads, whether bit 5 shows — written into the set before the run, from the list
above and nothing else.

### What may come out

1. Every state as predicted.
2. A set of four raises the bit. (d), with D as the stored runs give it, is wrong: the check does not add up, or
   is not the same in every frame. Which states show it says which.
3. An exchanged set is quiet where its set of four is quiet too: two quiet contents two bits apart, against
   section 43's point 4 *(the premise and the number of the point corrected 2026-12-07, section 47)*.
4. The set cleared from all ones raises the bit where the set from zero did not: the difference is not what
   counts.
5. The design does not hold a state, or anything of S2.3's conditions fails: the run stops as S2.3's did; nothing
   is learned of bit 5.

A run in which bit 5 is not as predicted is **not** a fault of the run and does not stop it: that is the answer.
What stops a run is what stopped S2.3's.

### What has to be built

- A set for stage 9 with these states (`host/`, using S2.3's functions for the accesses and reads, not changing
  them), and a judge: S2.3's conditions for a run of states, and beside them, held apart, bit 5 after each read
  against the prediction.
- Tests for both; a run on the twin.
- The image is not touched.

### For the owner

1. **Through the design, a run that only reads** (recommended) — or through PCAP.
2. **The forty states above** — or fewer, or others.
3. **Before the board**, as for a step that reads: the whole suite, the mutants of the new lines, a review. Who
   reviews is the owner's to say.
4. **One run, alone; stored and committed as made; then read.** A second run only on a new word.
5. **What "through" means** for the push: the forty states as predicted. Anything else is reported, and the owner
   decides what follows.
6. **Cost**: the building, one sitting of mine; the suite, 26 minutes a time; the mutants, said before they are
   started (the new lines only — some hours on four workers at most); the board, one sitting of some ten minutes
   with the precheck, and the owner's hand for the adapter and the power as before.
7. **What will be said at the end**: the rule, where it was asked and held, and UG585's line for the bit. Not a
   cause established by this project.

## 47. The run of the fours as built, and a review of it before the board (2026-12-07)

The owner agreed section 46 as proposed ("continue", then "it can go on the board", 2026-12-07) and had the tree
read by a reviewer before the run. This section says what was built, what the review found, and what was changed
for it. The run is not made yet.

### What was built

- **`host/s4_b5_states.py`** — the forty states and the prediction. The sets of four are read from
  `evidence/bit5_candidate_d_2026-12-07/after_the_table.json` (two sets of places, the same in each of the four
  frames) and turned into cells by S2.3's map. Per frame and set: one, two, three, four of its cells; then, for the
  first frame, each set with its last cell exchanged for the next cell above it in the same frame; both sets at
  once; the first set of the first and of the second frame at once; all ones; all ones with the first set cleared;
  and the base again. The prediction for a frame: quiet if the places set are a combination of the sets and "all 64"
  ("stored" where the stored runs have that content, "candidate (d)" otherwise); raised if they are fewer than four
  places from such a pattern; anything else is not predicted, and the plan refuses to be made.
- **`host/s4_b5_judge.py`** — S2.3's judge for a run of states (stage 9), with the design's side as S2.3 holds it,
  each frame of each read held to S2.3's map, and beside the verdict, of a run that passes, bit 5 after every read
  against the prediction.
- **`host/s1a_run.py`** — the set `s4_b5`: stage 9, one run, the plan made at run time.
- The image is not touched: `413c28e3…6189`. The set is S2.3's set word for word but for its name.
- **The plan for the board**: 40 states, two reads a state (`0x0040121e` and `0x00401221`, three frames each), 13,634
  entries in the list of accesses, 84 records, 67,510 words of result; **26 of the 80 reads predicted to show bit
  5**. The run sends no write stream; the judge holds every stream the prober echoes to the kinds that read.
- **Stage 9 has not run on the board with this image**: S4.0 ran stage 10 with nothing to write. The run is the
  first.

### What the review found, and what was changed

All of it was checked against the source; none of it is disputed.

1. *The judge compared bit 5 with the plan's prediction when the run's list of reads was not the plan's* — a
   traceback for a list longer than the plan's, a comparison out of step for a shorter one. **Changed**: frames are
   looked into, and the comparison made, only when the run's states and both its lists are the plan's; and the
   comparison is set down only of a run that passes.
2. *A record that delivers fewer frames than its read says ended the judge in a traceback.* **Changed**: said as a
   problem of that record, which is then not looked into.
3. *The judge read stored files and made the whole plan when it was loaded* — against what `s3_3_judge.py` and
   `s4_3_judge.py` say of the run script loading every judge. **Changed**: the length of the log is a number in the
   judge (13,555) and a test holds it to the plan.
4. *CTL0 was held to be the same before and after, and not to what it read in S2.2's runs*, though the run script
   hands the judge that value. **Changed**: read twice, the same, and S2.2's value, as S3.3's judge has it.
5. *Smaller things*: sets that share a cell gave a state whose list of cells and whose RAM disagreed (**changed**:
   the cells an odd number of the sets have; the stored sets share none); a map's place outside a frame was taken
   (**refused now**); what is no record of what is known broke the judge (**now nothing known**); the command's path
   that judges a file was not tested, and a result that cannot be read ended in a traceback (**both tested; the
   second caught**); no test went through the run script (**three do now**, on the pretend board); a dead
   expression in a test and a mutant whose name did not say what it does (**both corrected**).
6. *Section 45's "adds up was asked 31 times"* counted as "standing as they are" only a frame's differences from its
   first quiet content. With every pair: **21 times** (10 and 11). Stored as `halves_by_pairs.py` and its output
   beside the script it corrects; noted in section 45 and in both `RESULT.md`. The reading stands, on less. *The
   first script's pair count stops at 39 pairs a content*: all 12,115 pairs are there now (no frame has more than
   29 quiet contents); noted in its `RESULT.md`.
7. *No test held the stored chains of S4.3 as the chains of S2 and S3 are held.* **Added**
   (`tests/test_board_evidence.py`): both parts assessed again from the raw words against the sets stored with
   them — complete, 256 of 256, the chain file and the map as the programs give them now, the map of the schema,
   the hashes of the sixteen results, the status listing. S4.0 to S4.2 are single runs with no chain; each is
   judged again from its raw words by `tests/test_evidence_audit.py`, and has no test of its own here.
8. *Documents*: the README's status date, its sentence that nothing had written to configuration memory, the
   proposal's opening date and its rows for S3 and S4 — brought up to date. This plan: section 46 cited "section
   43, point 6" (it is point 4; point 6 is the `RESULT.md`'s) and its third outcome left out that the set itself
   must be quiet; section 33 said the two skipped tests wait for a part 1 "not stored yet" — they are skipped
   because S2.5's part 1 *is* stored. Each corrected in place with a note. (The reviewer named a second place for
   the last, in section 35; that one reads "stored whole" and stands.)
9. *For S4.4, noted by the reviewer and agreed*: this run asks candidate (d) of the LUT RAM's four frames only.
   The frames of the shift registers raise bit 5 as loaded, and a rule for them has to be said before S4.4 writes
   there.

The tests of the made-up device now place its 256 cells where S2.3's map has them and use the stored sets, so the
run they make is the board's run state for state, and its lists as long.

### The gates before the board (2026-12-07 to 2026-12-08)

- **The whole suite on the corrected tree: 1,929 tests, OK** (five skipped where the tool runs it, in a copy with no
  git) — as the mutant tool's first step and again as its last.
- **The mutant tool refused its first run** (22:54 UTC, exit 2, nothing judged): in its scratch copy, which has no
  built sets, `tests/test_s4_b5_host.py` run alone failed 8 of 52 — tests of the run script and of the judge's
  command read the run's set without making sure the image's tests had written it. The whole suite passed there,
  those tests coming later in it than the ones that write the set; and my screening had passed because its copy
  carried the built sets, so it had not run under the tool's conditions. Corrected in `d5e9192` (tests only).
- **The second run: 116 judged, 116 killed, each by its nearest tests; none survived**; 22:56 to 00:15 UTC, four
  workers. `evidence/host_checks/mutants_2026-12-07_s4_b5.txt`, with the three lines of the refused run.
- **The review**: the reviewer's, above; the owner said on 2026-12-07, after the corrections were reported, that
  the review is through on his side and the run may be made.


## 48. The run of the fours on the board: PASS, every read as predicted (2026-12-08)

`evidence/s4_b5_17A6/`. Stored and committed as made (`9da0de6`) before bit 5 was looked at; read after.

- Precheck 00:15:54 UTC; the run 00:16:04 to 00:18:44 UTC, one sitting, the owner not at the board (he had said the
  run may be made once the gates were through). Stage 9 with the image of S4 — its first run on the board with this
  image — and nothing written through the configuration port. `verdict: PASS`, no problem, no reply asked for
  again, no piece pulled again, no fault word.
- The design held all forty states; **each of the 240 frames read is S2.3's map's**, 0 bits otherwise; CTL0
  `0x00000501`; no status bit but bit 5.
- **Bit 5: after 26 of the 80 reads, the 26 predicted.** The 12 reads that candidate (d) alone said would be quiet
  are quiet: a set of four in each of the four frames, both sets; both sets at once; a set in two frames at once;
  all ones with a set cleared. The 26 said raised are raised: one, two and three cells of a set, and a set with one
  cell exchanged.
- **Outcome 1 of section 46.** Not 2 (a set raises the bit), not 3 (an exchanged set quiet), not 4 (the set
  cleared from all ones raising it).

What stands now, from the stored runs and this run together: bit 5 after a read is a function of the content read
(section 43); in the LUT RAM's four frames, the quiet contents differ by patterns that are the same in each frame
and add up, as (d) has it, at every place asked — two sets of four, in one column. What the device computes is not
established; UG585's line for the bit and the guess of a check word over each frame are in the run's `RESULT.md`,
marked as what they are. The frames of the shift registers, which raise the bit as loaded, are not explained, and
S4.4 needs a rule for them.

A test holds the stored run (`tests/test_board_evidence.py`): judged again from the raw words, the verdict as
stored, and the 80 reads counted by what each prediction rested on — 42 stored, 12 candidate (d), 26 near.
Of the 80 reads, 30 met a frame content that no stored run had read (28 such contents): the 12 said quiet by (d)
and 18 of the 26 raised; the other 8 raised are single cells, which S2.3's singles had read. **The whole suite with
the run stored and that test added: 1,930 tests, OK** (two skipped), 1,532 s, after the run and with the board idle.

### For the owner

1. **The push** of the commits since `2ae0221` (the repository is public) — asked, not done.
2. **S4.4 next**, as agreed: its proposal will carry a rule for bit 5 in the shift registers' frames, or say that
   there is none yet and how the step is judged without one; and the pass over the whole of block type 0 after a
   write, before it or within it.

## 49. S4.4 — wider: what else a write touches, several bits of a frame, and the shift registers (proposal, 2026-12-09)

The owner's word of 2026-12-08: the next session begins S4.4, with its proposal first. This section is that
proposal. **Nothing of it is built, and nothing goes on the board before the owner has agreed and has given his word
for that step.**

Of section 48's first point: the push was made on 2026-12-08, on the owner's word; `81f4638` is `origin/main`.

Every statement about the prober is checked against the source at `81f4638` (`prober/sm.h`, stage 10;
`prober/sm_core.c`); the image is section 17's, `413c28e3…6189`. Every statement about a place of the shift
registers is checked against what S2.4 stored (`evidence/s2_4b_17A6_2026-11-23/srl_map.json`), every one about an
address and the address after it against the census, every one about bit 5 against the table of section 43
(`evidence/bit5_stored_runs_2026-12-07/table.json`). Where a number was worked out in a scratch computation that
is no part of the tree, it is marked so; point 15 is about putting those on file.

### What is asked of S4.4

Section 5 outlined it in three lines: the shift registers of `s2a`, the 110 sites of `s2b`. Since then four things
were left for it by name:

| left open | where it was said |
|---|---|
| a rule for bit 5 in the shift registers' frames, or how a step is judged without one | section 47, point 9; section 48 |
| a pass over the whole of block type 0 after a write: what else did a write touch | section 15, point 6; section 31; section 32, point 16 |
| more than one located bit of a frame standing changed by writes | section 31, "What S4.3 will not show"; section 46 |
| whether the second frame of a write's stream is written; a write while user logic reads or writes the RAM | section 31, the same list |

### What is on file about the shift registers

- **The places** (S2.4): each register is a half word of word 40 or 41 in the four frames `0x00001820` to
  `0x00001823`; the 64 places of a frame are all 32 bits of words 40 and 41, the same in each of the four.
  `0x00001821` and `0x00001823` hold the places that read an output as it is (64 each), `0x00001820` and
  `0x00001822` the places that read it inverted (64 each). Of the 128 outputs, 120 have one place each way; the
  four outputs 31 have one place, as it is; the four outputs 0 have three — one as it is and two inverted, of
  which one (`0x00001822`, word 40 or 41, bit 15, for registers 0 and 2) read otherwise before any shift.
- **Found by reading only.** The design shifted, the frames were read. Nothing has written these frames, and
  S2.4 said so: "whether these bits are a LUT's truth table, or what a write to them would do: S4".
- **The design** (`pl/s2a/design.json`): a write to `SRL_DATA` shifts all four registers by one; `SRL_ADDR` chooses
  which of the 32 outputs `SRL_DATA` reads; `WRITES` counts the shifts in its upper half.
- **The image as it is can do all of what follows.** Stage 10 takes a shift when the run's own word allows it, as
  stage 9 does (`PL_WRITABLE9`); an entry of the list of accesses may record a reading (`A_READ`) instead of
  holding it (`A_EXPECT`); the places a run may flip are the host's list — four addresses, eight places, 128
  writes, one flip a write — and the envelope is the whole of block type 0.
- **The address after `0x00001823`** is `0x00001880` by the census, the first frame of the next column. Under `s2a`
  it is all zero in every stored read of it (S2.2).

### Bit 5 in the shift registers' frames: the rule proposed

What the table of section 43 has for these four frames under `s2a` (counted again for this proposal, in a scratch
pass over that table):

- **As loaded, every read of them raised the bit**: `0x00001820` alone at all 142 reads (30 ones); the read at
  `0x00001821`, which takes in the other three, every time (30, 28 and 42 ones as loaded).
- **With the registers shifted to all zero, all four are quiet**: `0x00001820` and `0x00001822` then hold 64 ones
  (every inverted place), `0x00001821` and `0x00001823` hold nothing; no bit 5 after either read that delivers them
  (S2.4, part 1, both all-zero states; and all one, the other way round, quiet too).
- Candidate (d), with D as section 45 has it, **says nothing of the loaded contents**: none of the four is in D,
  and — scratch — none is within three places of anything D gives. So there is still no rule for these frames
  *as loaded*.
- Among the 64 places of words 40 and 41 — scratch — no two remainders cancel and no three; thirteen sets of four
  do.

**The rule.** It needs none for the loaded content:

1. **Every run that writes a frame of the shift registers begins by shifting 32 zeros into all four, through the
   design.** The base of such a run is then four frames whose content is stored as quiet. The judge holds each of
   the four, as the run's first state reads it, to that stored content.
2. **Bit 5 is predicted from what a record itself delivered**, frame by frame, by the number of places at which a
   frame is other than the base content of its address:
   - none: quiet (stored);
   - one, two or three: raised — one bit other than a quiet content raised the bit every time it was stored
     (3,073 contents), no two quiet contents of a frame were ever fewer than four bits apart (12,115 pairs), and
     the run of the fours read a frame with one, two or three cells of a set standing 24 times, raised each time;
   - four or more: **nothing is said**, and the verdict says that nothing was said.
   A record with several frames is raised if any of them is, quiet if all are, and not predicted otherwise. For
   the frames of the RAM in the same run the rule is the same, with the frame as loaded for its base.
3. The rule does not ask what a write does. Whatever the frame then holds — the place alone turned, its partner
   with it, nothing — the prediction is made from the frames read. That is what makes it usable in a step whose
   outcome is open.

In such a run the two reads at `0x0000181e` and `0x00001821`, which every run of S4 so far had bit 5 after, are
quiet while nothing is turned.

### The cut: six parts

| part | the question | design | writes | new in it | runs, board time |
|---|---|---|---|---|---|
| S4.4a | what else does a write touch: all of block type 0, before, with two cells turned over, and after | `s2a` | cells of the RAM that S4.3 wrote | the reads | 8, about an hour |
| S4.4b | four located bits of one frame standing changed by writes at once | `s2a` | four cells of one frame of the RAM | several bits standing | 1, three minutes |
| S4.4c | a place of the shift registers written: is it taken, does it stay, what does the design read | `s2a` | one place a run, four kinds of place | the frames of the shift registers as targets | 4, a quarter of an hour |
| S4.4d | the same place written, then one shift: where does what was written go | `s2a` | one place a run | a shift after a write | 4, a quarter of an hour |
| S4.4e | every place of the shift registers, from the write side | `s2a` | 256 places | the size | fixed after c and d; of S4.3's size |
| S4.4f | other sites: a sample of `s2b`'s 110 | `s2b` | to be proposed | a second design | a proposal of its own, if at all |

One new thing a part. The order is the order proposed: a and b use only writes of the kind S4.3 made 1,024 of, and
say what such a write leaves alone before the writes go to frames that none has had as its target.

### S4.4a — the pass over block type 0

**The question** is section 31's: not "is the bit the cell" but "what else did a write touch". S4.3 read 72 frames
(108 in the runs at the column's edge) round each run's writes; block type 0 has 3,864.

**A run**, under `s2a`, loaded anew, the registers and the RAM as loaded. Three states:

- *State 0, before.* The readings (as in S4.3: the RAM at its 64 addresses, the shift registers at their 32, the
  count of writes, each held; the counter twice). The frames of the run's share. The readings.
- *State 1, two cells turned over.* The readings. `MARK_WRITE`: a cell of `0x00401220`, from 0 to 1. The readings,
  held to the RAM with that cell set. `MARK_WRITE`: a cell of `0x00401223`, from 0 to 1 — the write whose second
  frame is `0x00401280`, across the column's edge. The readings, held to both. The frames of the share. The readings.
- *State 2, after.* The readings. The two writes back, the readings after each. The frames of the share. The
  readings.

Four writes a run. The cells: in each of the two frames the one section 24's rule `up` gives — the cell with the
lowest number in the frame (cell 8 in `0x00401220`, as S4.2 and S4.3 had it; cell 1 in `0x00401223` by the stored
map).

**The shares.** The 1,300 reads of S2.2's eight shares, cut anew. A run of S4 has ten records of registers and, here,
twenty of writes that a run of S2.2 had not: three states of a share of 174 reads come to some 270,000 words, and
the result's area holds 262,144. By scratch arithmetic eight shares of at most 168 reads fit; if the lists, when
made, say otherwise, nine. The reads themselves are S2.2's, so every record has its like there.

**What the judge holds**, beside what the stage's judge holds of every write:

1. Every frame of the share, in each of the three states, is the frame **S2.2 stored for it** with the RAM all zero
   — but, in state 1, for the two cells' bits, in the share that has their frames. So "nothing else changed" is
   held against a reading of 2026-11-22 as well as against the run's own state 0.
2. State 2 against state 0: no bit.
3. The design: every reading as planned (the prober holds them); the count of writes 0; the counter going on.
4. Bit 5 by S4.3's rule: after reading C of each first write and readings A and B of each write back; after the
   reads of a share that take in a frame with a cell turned over; after the two reads of the shift registers'
   frames, as loaded, in the share that has them; nowhere else. A run in which it shows otherwise passes and
   halts the chain, as in S4.3.

**The chain**: run 0 alone, stored, committed and read; then the others, as long as each passes and bit 5 is as
said.

**What may come out.** (1) Every frame of block type 0 as S2.2 stored it but for the two bits, in all eight runs:
within what a read shows, a write of a located bit — inside a column or with its second frame across a column's
edge — touches nothing else in block type 0. (2) A frame differs somewhere: the judge fails the run and lists the
bits; which of the two writes did it is not told by this run, and a run with one of them is proposed then.
(3) Outcomes 2 to 9 of section 31, each as there.

**What it will not show**: block types 1 and 2; anything that does not show in a read; that the second frame of a
stream is written.

*The other way:* one cell only, or a chain for each of the two (16 runs, two hours). I advise both cells in one
chain: if nothing differs, both are answered at once, and that is what S4.3's 1,024 writes let one expect.

### S4.4b — four bits of one frame, by writes

Section 46 set the sets of four through the design, because for bit 5 it made no difference who wrote. What stayed
open is the write side: more than one bit of a frame standing changed by writes.

**One run**, the RAM as loaded. The first set of four of `0x00401220` as section 47 has it (cells 126, 122, 44, 40;
words 61 and 62, so two places). Three states:

- *before*: the readings, the frames of both columns (72), the readings;
- *the four*: four writes, one cell each — each stream built from a reading that already has the cells before it
  turned — the readings after each, held to the RAM with the cells so far; the frames with all four standing; the
  readings;
- *after*: four writes back, in the opposite order, the readings after each; the frames; the readings.

Eight writes, each of one flip: the image is as it is.

**Bit 5, said beforehand**, by the count of cells standing in the frame a record delivers: one, two, three —
raised; **four — quiet**, as candidate (d) has it and as the run of the fours read that very content when the
design had set it; none — quiet. So: raised after readings C of writes 1 to 3 and A and B of writes 2 to 4; quiet
after reading C of write 4, after the read of the list that takes in the frame with all four standing, and after
readings A and B of write 5; raised after C of 5, 6, 7 and A and B of 6, 7, 8; quiet after C of 8. And in every
state after the two reads of the shift registers' frames, which stand as loaded in this run.

**What may come out**: every write taken, the design reads the four cells and no other, the frames differ in those
four bits and no other, bit 5 as said — several bits of a frame can stand changed by writes, and a content reached
by writes is to bit 5 what the same content set by the design is. Or: a write with another already standing is
not taken, or disturbs it (the prober stops at reading C or at a reading of the design); or bit 5 is otherwise
(reported; the run is not failed for it).

### S4.4c — the shift registers: four kinds of place, one write each

**The question** is section 5's: S2.4 found every output at two places, once as it is and once inverted — what the
design reads when one of the two is written and the other is not "is a question with more than one answer". And
before it: is a write to such a place taken at all, and does the place keep it.

**Four runs, one place each**, the places taken from the stored map by a rule fixed here:

| run | kind | the rule | by the stored map |
|---|---|---|---|
| 1 | a place that reads as it is | in the first frame, by address, that has such places: of the cell with the lowest number that has exactly two places | cell 4 (register 0, output 4): `0x00001821`, word 40, bit 15 |
| 2 | its partner, inverted | the other place of that cell | `0x00001820`, word 40, bit 14 |
| 3 | a place that read otherwise before any shift | of the cell with the lowest number that has one | cell 0 (register 0, output 0): `0x00001822`, word 40, bit 15 |
| 4 | the one place of an output that has only one | of the cell with the lowest number that has exactly one place | cell 31 (register 0, output 31): `0x00001821`, word 40, bit 0 |

None of the four frames written is the last of its column; the second frame of each stream is a frame of the
registers too.

**A run**, under `s2a`, loaded anew:

- *State 0, the base.* 32 shifts of zero. The readings: the RAM, zero, held; **the shift registers at all 32
  addresses, zero, held** — if they do not read so, the run ends before anything is written; the count (no write
  of the RAM, 32 shifts), held. The frames of both columns. The readings.
- *State 1, the place turned over.* `MARK_WRITE`: the place flipped. Then the readings, with the shift registers'
  32 addresses **recorded, not held**; the RAM and the count held. The frames. The readings again, recorded.
- *State 2, back.* `MARK_WRITE`: the same place flipped again — **made whatever the design read in state 1**. The
  readings, recorded. The frames. The readings.

Two writes a run. What the prober itself holds of a write is unchanged: readings A and B alike, reading C what
was sent, STAT.

**What may come out, said beforehand.** For each run, each of these is an answer and none a fault of the run:

1. *Taken and kept, and the design reads that output turned* — all four registers' other outputs as before, the
   frames other in that one bit. The place sets the output.
2. *Taken and kept, and the design reads nothing turned.* The place is read back with the output and does not
   set it — or sets something the design does not show until a shift (S4.4d).
3. *Taken and kept, and the design reads another output turned* — the judge says which: the next output of the
   register, the one before, another register's.
4. *Taken, and a second place turns with it* — the partner, in the frame beside it: the judge lists every bit of
   the 72 frames that differs from state 0.
5. **Reading C is not what was sent**: the place did not take the write, or did not keep it until it was read.
   The prober stops there (`0xb42`), as the image has it; nothing more is written; **the board is switched off and
   on** (section 13, point 7). For a place of this kind that is a finding, stored with the raw words of readings
   A, B and C, and the run is not made again.
6. After the write back: the frames as in state 0 and the design reading zero everywhere — or not, and the judge
   says what stayed.
7. Outcomes 2 to 9 of section 31 otherwise (a transfer that does not end, an error bit, STAT, an edge of INIT, a
   design that no longer answers), each as there.
8. Bit 5 by the rule above, from the frames each record delivered; where the rule says nothing, that is said.

The runs differ only in their place; run 1 is made alone, stored, committed and read before run 2.

**General knowledge, for this document only** and in no program: in this family a shift register in a LUT is
commonly described as pairs of latches, one of each pair feeding the next stage. If that is so here, the place
that reads as it is would be what the design reads, and the inverted place what the next stage takes at a shift —
and a place that the logic drives all the time might not keep a write (outcome 5). Nothing is built on it; the
outcomes above are listed without it.

### S4.4d — the same places, then one shift

**Four runs**, the places of S4.4c. A run:

- *State 0*: the base, as in S4.4c.
- *State 1*: `MARK_WRITE`, the place flipped; the readings, recorded; the frames.
- *State 2*: **one shift of zero**; the readings, recorded; the frames.
- *State 3*: 32 shifts of zero; the readings, recorded; the frames.

One write a run, and none back: what returns the registers to the base is the shifting. The judge holds the count
of shifts (32, 33, 65) and, in state 3, the frames to the base and the outputs to zero — S2.4 has every place
following its output once shifted — and says what it found if that is not so; the next run's load clears the
configuration in any case.

**What it tells**: after the one shift, whether what was written shows at the next output, at the same output,
or nowhere; and which bits of the four frames moved. With S4.4c's answer for the same place that says what a
place is to the register — its output, the next stage's source, or neither. A run is not made for a place whose
run of S4.4c stopped at reading C.

### S4.4e — every place, outlined only

The 256 places, each written and written back with the design read between — S4.3's shape, eight runs, a word of
a frame a run, the frame `0x00001823` last (its second frame is `0x00001880`, all zero under `s2a`). **What the
prober is to hold after each write is not known before S4.4c and S4.4d are read**, so its lists, its judge and
whether a part with the registers all one is made are fixed in a section of their own then, with the owner's word.
Its document would have a schema of its own, as S4.3's has.

### S4.4f — the sites of `s2b`

`s2b` has 110 sites, 440 memories, 28,160 cells. At S4.3's rate every cell would be some 110 hours of the board.
A sample is what can be asked — one cell of each memory, say: 440 cells, and by the image's bounds (four
addresses and eight places a run) four sites a run, 28 runs or more, with a host side of S4.3's size for a second
design. What it would add: that the bits S2.5 located at other sites are those sites' cells from the write side.
**I propose to decide it when S4.4e is in**, as a proposal of its own or not at all; S5, which writes LUTs used as
logic at other sites, may be the better place for the question.

### Not proposed

- **Whether the second frame of a stream is written.** To tell, the second frame would have to be sent otherwise
  than read; section 3 forbids that and the image cannot do it. The method does not need the answer: what is sent
  second is always what stood there. S4.4a says, within what a read shows, that it lands nowhere else.
- **A write while user logic reads or writes the RAM.** Every access of the design is the prober's own, one after
  another; a design that works its RAM by itself would be a new design. Not in S4.
- **Flip-flops** (section 13, point 11), and the frames of the shift registers written as loaded, without the
  shifts first: there is no rule for bit 5 there.

### What has to be built, and in what order

1. **For a and b** — the RAM only: the shares cut anew and the lists of the pass, the list of the four, on the
   functions of `host/s4_1_states.py` and `host/s4_3_states.py`; a judge for each on `host/s4_judge.py`; the
   chain of the pass; the run script's entries; tests; the twin as it is (its model of a write is there).
2. **For c and d**: the lists (the rule for the four places from the stored map; no address, word or bit in a
   program); the rule for bit 5 by content, as a function with tests of its own; a judge that derives, from the
   log and the frames alone, which outcome a run is; **the twin's model of a place of the shift registers under a
   write**, with a switch for each outcome named above — kept, not kept, the output following or not, the partner
   following, what a shift then does.
3. **The image is meant to stay as it is.** If building shows it must change, the owner hears of it first.
4. Tests; mutants of everything new, and every mutant of each file that is changed (section 28); the rehearsal of
   storing a run; the "as built" section; the review; the tool.

### For the owner

1. **The cut into six parts and their order** (the table above): a, the pass; b, four bits of a frame; c and d,
   the shift registers at four places; e, every place; f, `s2b`. *The other way:* the shift registers first and the
   pass after — the pass then could have a place of a shift register standing too; I advise the pass first, with
   writes of a kind already made 1,024 times.
2. **S4.4a**: eight runs, three states, two cells standing at once — one in `0x00401220`, one in `0x00401223` — the
   reads of S2.2 cut anew, every frame held to what S2.2 stored. *The other way:* one cell, or a chain for each.
3. **S4.4b**: one run, the first set of four of `0x00401220`, written one by one and back in the opposite order;
   bit 5 said beforehand as above.
4. **The rule for bit 5 in the shift registers' frames**: 32 zeros shifted in before anything is written; then by
   content — none other than the base, quiet; one to three, raised; four or more, nothing said. *The other way:*
   the registers as loaded — every read of them raises the bit whatever is written, and bit 5 tells nothing.
5. **S4.4c**: four runs, the four places by the rule above; the readings of the shift registers after a write are
   recorded and not held; the write back is made whatever the design read. *The other way:* hold the readings to
   one expected answer — there is none to hold them to; or stop after the first write and not write back — then
   every run ends with the board switched off.
6. **A stop at reading C in S4.4c or S4.4d is a named outcome, not a fault** — and still a stop: nothing more is
   written, the board is switched off and on by hand, and that is asked of the owner.
7. **S4.4d**: the same four places, one write, one shift, then 32; no write back.
8. **S4.4e is outlined only**, and fixed in a section of its own when c and d are read.
9. **S4.4f, `s2b`, is decided when e is in**; I lean to leaving the question to S5.
10. **Not proposed**: the second frame; a write during the design's own accesses; flip-flops; the registers' frames
    written as loaded.
11. **The image is not changed**; if it has to be, the owner hears of it first.
12. **Mutants**: the new ones, and every mutant of each file that is changed, judged by the tool before the board;
    not the complete set (section 18). Where the tool runs, and its cost, is put to the owner when the list is
    known.
13. **An external review of each "as built" commit** before its part goes on the board, as before; whether one is
    made is the owner's to say.
14. **Built and run in two rounds**: a and b built, reviewed and run; then c and d. *The other way:* all four
    built first — one review, but the first board answer comes later, and c and d are built before a has said
    what a write leaves alone.
15. **The scratch findings of this section** (the four frames' stored contents and their answers; the loaded
    contents against D; the sets of four among the places of words 40 and 41) **are put on file as a script and
    its record**, as sections 41 to 45 were — no tests, no mutants, saying of itself what it is — with the first
    round's build. The rule of point 4 rests on the stored table and on the board's own state 0, not on them.
    *The other way:* they stay as said here.
16. **Words for the board**, one a part: a (run 0 alone, committed and read, then the chain); b; c (run 1 alone,
    committed and read, then runs 2 to 4); d; e when it is proposed.
17. **No grading** (section 13, point 12): S4.4 writes no bit that S2 did not locate and grade.

### What it costs

- **Host**: the first round is close to what is there — lists and two judges on S4.3's; the second has the new
  things: the rule by content, the outcome-naming judge, the twin's model of a place under a write.
- **The suite** 26 minutes a time; **the mutants** said when the list is known, some hours on four workers at most
  for a round by what sections 34 and 47 took.
- **Board**: a, about an hour; b, c and d, each a sitting of a quarter of an hour or less; and the owner's hand
  for the power after any stop in a run that wrote.

If this is agreed, the first round is built in the order above and its "as built" section is what the owner sees
next.

## 50. Decisions on S4.4 (owner, 2026-12-09)

The owner: all seventeen points of section 49 as recommended; and of `s2b`, that whether it is left to S5 or made
as the close of S4 is decided when S4.4e is in.

1. **Six parts in the order of section 49**: a, the pass over block type 0; b, four bits of one frame; c and d, the
   shift registers at four places; e, every place; f, `s2b`.
2. **S4.4a**: eight runs, three states, two cells standing at once — one in `0x00401220`, one in `0x00401223` — the
   reads of S2.2 cut anew, every frame held to what S2.2 stored.
3. **S4.4b**: one run, the first set of four of `0x00401220`, written one by one and back in the opposite order; bit
   5 as section 49 says beforehand.
4. **The rule for bit 5 in the shift registers' frames**: 32 zeros shifted in before anything is written; then by
   what each record delivers — none other than the base, quiet; one to three places, raised; four or more, nothing
   said.
5. **S4.4c**: four runs, the four places by the rule of section 49; the readings of the shift registers after a
   write are recorded and not held; the write back is made whatever the design read.
6. **A stop at reading C in S4.4c or S4.4d is a named outcome, not a fault** — and a stop: nothing more is written,
   and the board is switched off and on by hand.
7. **S4.4d**: the same four places, one write, one shift, then 32; no write back.
8. **S4.4e is outlined only**, and fixed in a section of its own when c and d are read.
9. **S4.4f, `s2b`**: decided when e is in — left to S5, or made as the close of S4.
10. **Not proposed, and not made**: whether the second frame of a stream is written; a write during the design's own
    accesses; flip-flops; the shift registers' frames written as loaded.
11. **The image is not changed**; if it has to be, the owner hears of it first.
12. **Mutants**: the new ones, and every mutant of each file that is changed, judged by the tool before the board;
    not the complete set. Where the tool runs, and its cost, is put to the owner when the list is known.
13. **An external review of each "as built" commit** before its part goes on the board.
14. **Two rounds**: a and b built, reviewed and run; then c and d.
15. **The scratch findings of section 49 go on file as a script and its record**, with the first round's build.
16. **A word for the board for each part**: a (run 0 alone, committed and read, then the chain); b; c (run 1 alone,
    committed and read, then runs 2 to 4); d; e when it is proposed.
17. **No grading.**

The host side of the first round is built next, in the order section 49 gives; its "as built" section follows here
before anything is put to the owner for review. Nothing goes on the board without the owner's word for that part.


## 51. S4.4a and S4.4b as built (2026-12-09; host side, nothing on a board yet)

Section 49 is the proposal and section 50 the owner's decisions. This section says what was built for the first
round — the pass over block type 0 and the four bits of one frame — what a rehearsal on the twin showed, where the
programs differ from section 49, and what they do not hold. **Nothing of S4.4 has been run on a board.** What is
said of a run below is of the twin, a program written here. A reviewer read the tree before it was committed; what
was found and what was done about it is below. The mutant tool has not judged it.

### The runs

The lists' program prints the nine runs from the stored map, the census and the stored sets of four
(`python3 host/s4_4_states.py`); the numbers below are its numbers.

**The pass, S4.4a.** Every run turns over cell 8 (`0x00401220`, word 62, bit 31; the address after it
`0x00401221`) and then cell 1 (`0x00401223`, word 62, bit 31; the address after it `0x00401280`, in the column
after), and turns them back in the opposite order: four writes. 1,960 entries in the list of accesses (1,951
accesses), the same in all eight.

| run | set | the share, first and last address | reads a state | frames a state | records | words of result |
|---|---|---|---|---|---|---|
| 0 | `s4_4a0` | `0x00000000` – `0x000006a3` | 164 | 488 | 524 | 255,502 |
| 1 | `s4_4a1` | `0x00000700` – `0x00000da3` | 160 | 472 | 512 | 249,742 |
| 2 | `s4_4a2` | `0x00000e00` – `0x000014a3` | 164 | 492 | 524 | 255,502 |
| 3 | `s4_4a3` | `0x00001500` – `0x00001ba9` | 162 | 480 | 518 | 252,622 |
| 4 | `s4_4a4` | `0x00400000` – `0x004006a3` | 164 | 488 | 524 | 255,502 |
| 5 | `s4_4a5` | `0x00400700` – `0x00400da3` | 160 | 472 | 512 | 249,742 |
| 6 | `s4_4a6` | `0x00400e00` – `0x004014a3` | 164 | 492 | 524 | 255,502 |
| 7 | `s4_4a7` | `0x00401500` – `0x00401ba9` | 162 | 480 | 518 | 252,622 |

- **Eight shares, as section 49 reckoned**: with the log and the twenty records of the writes, the result's area
  (262,144 words) leaves room for 168 reads a state; S2.2's 1,300 reads, cut by S2.2's own function for that room,
  come to eight shares of 160 to 164. Together 3,864 frames a state: every address of block type 0 the census has,
  each in one share.
- Run 3 has the four frames of the shift registers in its share, run 6 the column of the RAM.

**The four, S4.4b.** One run, the set `s4_4b`: the first set of four of `0x00401220` in the stored file of section
45, in the order that file has its cells — 40 (word 62, bit 23), 44 (62, 21), 122 (61, 2), 126 (61, 0) — a write
each, and back in the opposite order: eight writes. The block has the one address and two places, word 61 and word
62, each with the mask of the run's two cells in it. 2,744 entries (2,731 accesses); 24 reads a state, 72 frames —
the two columns S4.1 read; 124 records; 65,062 words.

- **Nine sets**, each written whole by `tests/test_prober_image.py` with the others
  (`build/prober/expected_s4_4a0.json` to `…a7.json`, `expected_s4_4b.json`).
- **The image is the one that ran S4.0 to S4.3**: sha256 `413c28e3…6189`, 23,392 bytes. Nothing of the prober was
  changed; point 11 of section 50 did not come up.

### What is new in the programs

- **`host/s4_4_states.py`**: the cells of each part by rule from the stored map (the pass: in the first and in the
  last frame with cells, the cell section 24's rule `up` gives; the four: the first stored set, by S2.3's map), the
  three states, the list of accesses — the readings after every write, held to the RAM with the cells turned over
  so far — the write list (each cell's flip, then each again in the opposite order), the places with their masks,
  the room for reads and the shares, the reads of the four, the plan. On the functions of `host/s4_1_states.py`,
  `host/s2_3_states.py`, `host/s2_2_shares.py` and `host/s4_b5_states.py`, none of which is changed.
- **`host/s4_4_judge.py`**: the judge of both parts, on the judge of the stage (`host/s4_judge.py`, not changed).
  One object of it for each set. What it holds is below.
- **`host/s4_4_chain.py`**: the pass as a chain of its eight runs.

      python3 host/s4_4_chain.py --dir DIR                      where the chain stored in DIR stands; sends nothing, writes nothing
      python3 host/s4_4_chain.py --dir DIR --go [--max-new N]   go on with it on the board

  The four is one run and has no chain: `python3 host/s1a_run.py --stage s4_4b --go --out DIR`.
- **`host/s1a_run.py`**: the nine sets in its table. The judge of each is given, beside what S4.3's judge is given,
  the sets of four and **every frame the eight stored runs of S2.2 have** (`evidence/s2_2_17A6_2026-11-22/run00`
  to `run07`): 3,864 frames, taken from the raw words — for each address its frame in S2.2's first state, the RAM
  all zero. A run of S2.2 that did not pass, a result that is not the board's, an address in two runs, or a frame
  that S2.2 did not read the same in its first state and its last, is refused.
- **The twin** (`prober/twin_hal.c`, no part of the image): `SM_QUIET4=<file>`, sets of four places; under
  `SM_BIT5=rule` a frame whose turned bits are whole sets and nothing else does not raise bit 5. Without it the
  twin could not show the one thing S4.4b says of bit 5 that S4.3 did not: quiet with all four standing. It is a
  model of what section 48 read, written here. Two of its limits were raised for a share of the pass (640 frames,
  32 sets).

### What the judge holds

Beside what the stage's judge holds of every write — the stream made again from reading B and the write list, A
against B, C against what was sent, STAT:

1. **The lists and the block are the step's own**, made again from the design's record, the census, the stored
   maps and the sets of four; the word of what the run may write; the number of writes.
2. **At each write** the bit at the place is, in reading B, what the cell holds before the flip — at a cell's
   second write, the other way — and reading C differs from reading B in that one bit of the 202 words.
3. **The design, from the log alone**: the judge keeps a RAM of its own, turned over where the schedule has a
   write, and holds every reading of the RAM to it; the shift registers as loaded; no write by user logic and no
   shift counted; the counter going on. And the RAM, when a state's frames are read, is the step's state.
4. **Every frame a read of the list delivered, in each of the three states, is the frame S2.2 stored for its
   address** — but for the places of the cells that then stand turned over, which read the other way. This is
   section 49's point 1 for the pass, and the same is held of the four.
5. **The run's table**, a line a cell, as in S4.3: the bit at both of its writes, what the design read at the
   cell's address before, between and after. A run that passes has every cell following.
6. The five registers against what S3.0 and S4.0 read; the words the run was given; the edges of INIT.
7. **Bit 5, against what was said beforehand**: after every record that takes in a frame with places of the shift
   registers (as loaded in these runs), and after every record — a read of the list, or reading A, B or C of a
   write — that takes in a frame of the RAM whose cells standing turned over are fewer than four places from a
   pattern said quiet (`host/s4_b5_states.py`, `predicted_of_frame`, not changed). Where a frame is four or more
   places from every such pattern nothing is said, and the verdict lists the records. A run in which bit 5 is not
   as said passes; the chain halts after it.

**The chain** asks of each stored run what S4.3's chain asks (`host/s4_3_chain.py`, `bound`, used and not
changed), judges it again from its raw words, and goes on only from a run that passes, has both cells following,
held three times its frames to S2.2's, showed bit 5 as said and no other bit of the status outside the error mask.
Run 0 is made alone and nothing follows until its directory is committed. Complete is: eight runs, every address
of block type 0 in exactly one run's list, 11,592 frames held, the same two cells in every run. The closing is
written into `chain.json`; the pass makes no document of its own.

### The rehearsal: the board's own lists on the twin

`build/scratch_s4_4/rehearsal.py` (scratch, not in the tree): the nine sets as the run script has them, run on the
twin behind the pretend console, with the census, both stored maps, the stored sets of four and the frames of
S2.2; the twin's frames are S2.2's, its registers read what the board's read in S4.0. Stored, judged and, for the
pass, assessed by the chain.

- **The pass**: eight runs, each PASS with no problem, each result of the planned length, both cells following in
  each. The chain: complete — 3,864 addresses, each read in one run; **11,592 frames held to S2.2's, no bit
  differing**; 192 frames of readings of writes held the same way; 32 writes. Bit 5 after 56 records, each as
  said: six a run (reading C of the two first writes, readings A and B of the two writes back), six more in run 3
  (the two reads of the shift registers' frames, in three states), two more in run 6 (the two reads that take in a
  frame with a cell standing).
- **The four**: PASS, all four cells following; 216 frames of the list and 48 of the readings of writes held to
  S2.2's; bit 5 after 24 records, the 24 said: readings C of writes 1 to 3 and 5 to 7, readings A and B of writes 2
  to 4 and 6 to 8, the two reads of the shift registers' frames in each state — and quiet with all four standing,
  as section 49 has it.
- A stored run of the pass takes about 1.5 MB, the pass 12 MB, the four 0.4 MB; a board's run has its console log
  besides.

It shows that the lists, the judge, the run script's entries and the chain fit together at the board's sizes, and
that the frames S2.2 stored are consistent with the stored maps under the judge's rule. It shows nothing of the
board.

### Where this differs from section 49

- **State 2 is not compared with state 0** (section 49, S4.4a, point 2). Each is held to the frame S2.2 stored,
  bit for bit; two states that both pass are the same.
- **The readings of the writes are held to S2.2's frames too**: both frames of readings A, B and C of every write,
  with the cells standing before the write (A, B) and after it (C) — 192 frames in the pass. Section 49 said this
  of the reads of the list only. A reading is held wherever its own transfer was clean, so also the reading C at
  which a write stops (as S4.3's judge does since its review).
- **The second frame of a reading decides nothing for bit 5 in a clean run of this round**: the frame after the one
  written has no cell turned over and no place of the shift registers. The judge says the bit by both frames all
  the same; the one test that makes the second frame decide uses a made-up map of the shift registers.
- **Section 49 named the four as "cells 126, 122, 44, 40"**; they are written in the order the stored file has
  them, 40, 44, 122, 126, and back from 126.
- **One check I had written is not in the judge, because nothing can reach it**: that a run which went through
  made as many whole writes as the step has. The stage's judge goes on from a write only where it is whole, and a
  run that went through has the plan's records. (S4.3's judge has the same line, and no test of S4.3 reaches it
  either; that file is not changed here.)
- **A result of the pass has the layout of a result of `s4_2a`.** Both lists have ten sets of readings — 1,951
  accesses — though the pass has four writes among them and `s4_2a` two; so the header is as long and the record
  as wide. The run script tells results apart by layout only to say that a result is not of the stage it ran; where
  several stages have one layout it takes the result for the run it made (as for the eight runs of a part of
  S4.3, and for `s4_1b` and `s4_1c`), and the judge holds the lists and the block to the plan. A test of S4.2 said
  no other stage has `s4_2a`'s layout; the whole suite failed on it, and it now says which stages have. Nothing
  else was changed for it.
- **Two things the chain and the lists hold that nothing on file can make happen**: the closing (runs that each
  pass and are not the pass together), and the column after the frame of the four (the first frame with cells is
  never the last of its column where the map has four frames). Each has a test with the case made up.
- **The made-up device of the tests has one share**; so that the chain can be tested with several runs, what is
  known may carry `reads_a_state_at_most`, a smaller room for reads. Only tests give it: the run script's `known`
  has no such word, and with the board's census a larger number than the room changes nothing.

### What the programs do not hold

- **Anything of the device.** On the twin a frame reads as S2.2 stored it because the twin was given S2.2's
  frames. Whether the board's 3,864 frames do, with two cells turned over by writes and after, is what the pass is
  for.
- **Whether the second frame of a stream is written** (section 50, point 10): on the twin a second frame not
  written at all (`wpad`) passes every check, and one gone astray (`wstray`) shows only where the frames it lands
  on and comes from differ.
- **Block types 1 and 2**, and anything that does not show in a read of a frame.
- **Why bit 5 shows.** What is said beforehand is the rule of sections 46 to 48 and S2.2's reads of the shift
  registers' frames.
- **A result made into something no prober writes can end the stage's judge in an error** — a write's record made
  into a record of another kind, a reading C that says it read no frame (`host/s4_judge.py`, as it stands since
  S4.2, not changed here). The run script stores what a judge raises as the judge's error and fails the run, and
  the chain halts at such a stored result and says so; a test holds the second.
- The chain's `--go` path is not run by any test: it resets the board. Its parts are.
- **The places that count stored runs move when runs are stored** (`tests/test_evidence_audit.py`,
  `tests/test_status_seen.py`), as in every step so far; nothing is stored yet.

### The scratch findings of section 49, on file (section 50, point 15)

`evidence/bit5_srl_frames_2026-12-09/`: `srl_frames.py`, its record `srl_frames.json` and `summary.txt`. No tests,
no mutants, read by its writer only; it reads the table of section 43 and the stored map of S2.4, and takes about
eight seconds. What it gives is what section 49 said: `0x00001820` as loaded in 142 reads, the bit raised after
each (30 ones); the loaded contents of the other three with 30, 28 and 42 ones, never read without the bit; with
the registers all zero or all one every one of the four quiet; none of the loaded contents in D, and none within
three places of anything D gives; among the 64 places of words 40 and 41, 38 independent remainders, no two and no
three that cancel, thirteen sets of four. The four frames have 634 contents in the table in all; 314 of them occur
only in runs of S2.4 and 308 only in runs of S2.5.

### The review of the tree before it was committed (2026-12-09)

Another model read the tree as built, before this commit; the owner passed its findings on. Each was checked
against the source or made to happen. All stand but half of one, and none changes a verdict.

1. **The chain did not itself ask that no bit differs from S2.2's frames.** It reads the run's number, the table,
   the frames held and bit 5 from a verdict and does not take the word PASS for them; the count of bits that
   differ it only added up. No judge here passes a run with such a bit. **Asked now**, with the others. And the
   closing took runs that turn over no cell at all for runs that turn over the same cells. **Refused now.**
2. **The judge's command** took a digit that is no number to Python (`²`) and ended in a traceback, and ended in
   one where the run's set is not built or what is known is refused. **Both are said now, with exit 2**, as the
   command of `host/s4_b5_judge.py` does since its review. The command of `host/s4_3_judge.py` has the same two
   lines; that file is not changed in this round — the owner said on 2026-12-09 to leave it for now — and the two
   are noted for when it is.
3. **A map of the RAM that lacks a cell which is none of the run's**: the plan can be made, the places by frame
   cannot; the judge said so, and then said of every frame with a cell turned over that it differs from S2.2's in
   one bit — eight more lines in a run of the pass, made to happen here. **Now** the frames are held to nothing
   where the places cannot be had, and the one line says why. (The review named a damaged map of the shift
   registers as a second way to this; that one is said once and nothing follows — checked.)
4. **The twin's quiet sets** are taken away one by one where each stands whole, which is right only for sets that
   share no place — all that this round and its tests give it. **Said in the twin now**; not changed.
5. **The eight sets of the pass read the stored runs of S2.2 eight times over** when the chain takes them up,
   1.2 seconds here. **Not changed**: each set's `known` comes from the run script, as a single run's does, and
   the chain takes them up once a command.
6. **Documents**: the README's status date and its count of tests; its date for S4.1, which read 2026-12-06 where
   the first two runs of S4.1 were on 2026-12-05 (a review had said so once before, and it had been left); the
   README and the mutant list naming a section 51 that was not written yet; the proposal's notes, which ended on
   2026-12-07. **Each put right in this commit.**

The corrections have been read by nobody but me; the mutant tool judges them.

### Tests and mutants

- **`tests/test_s4_4_host.py`, 68 tests**: the rule on the stored map and on made-up ones; the lists entry for
  entry; the nine sets against the plans; the frames S2.2 stored, and each refusal; the judge on the twin — clean
  runs of both parts, the pass in several runs, each fault the twin has for a write; runs that are not the step's
  own; results changed by hand where the twin has no such fault; runs made, stored and judged through the run
  script; the chain. The file also passes alone in a copy laid out as the mutant tool lays its copies, with no
  built sets — the condition under which the tool refused its first run in section 47.
- **The whole suite: 1,998 tests, all pass** (two skipped, as before), 28 minutes here — on the programs as they
  are committed, after the review's corrections. Its first run, before the review, failed one test: the test of
  S4.2 that said no other stage has the layout of `s4_2a` (above).
- **The mutant list has 3,233 entries; 223 are of this round** — 52 of the lists, 111 of the judge and its layouts,
  56 of the chain, 4 of the run script; seven of them written for the review's corrections. No name is there
  twice, and each of the 223 anchors occurs once in its file. The change to `host/s1a_run.py` moved no anchor of
  the 235 older entries of that file (counted against the file as it was before).
- **My own screening, which is not the tool's verdict**: each mutant, one at a time, against the new test file,
  in four copies of the tree (forty minutes a pass). Of the 216 written before the review, 206 died and **ten
  lived**:
  - four of the judge that S4.3's tests kill in S4.3's judge and whose tests I had not carried over — a header
    that says the run stopped, a write counted one access late, the layout's room for records, a write that is not
    the step's whose cell still followed;
  - one of the judge with no test at all: a record of which nothing is said, with bit 5 shown after it, was
    to be counted nowhere as "shown where it was not said";
  - three of the chain: two where the test looked for the right sentence among the reasons and would have taken
    others beside it, and the closing, which no test had failing inside a chain;
  - two of the lists: a frame after which the census goes on into another block type, and the reads of the four
    where its frame is the last of a column.

  A test was written or made stricter for each, and the ten then died. Two of those tests make up the case,
  because nothing on file gives it, and say so: neither census has a frame of block type 0 with another block
  type after it, and runs that each pass cannot fail the closing (each run's judge already holds its list to the
  plan). After the review's corrections all 223 were screened again, on the programs as they are committed:
  **223 died, none lived.** The 235 older mutants of the run script were not screened by me at all. The tool
  judges all 458.

### What is next

1. The review by another reader (section 50, point 13) is the one above. It read the tree before this commit; the
   corrections made for it have been read by nobody but me.
2. **The mutant tool** on what it has not judged and on every mutant of each file changed (point 12): **458** — the
   223 of this round and the other 235 of `host/s1a_run.py`, the one file with mutants that the round changed.
   By what section 34 measured for the like batch of S4.3 (423 in six hours and eighteen minutes, four jobs, most
   of it for the older mutants of the run script), some six to seven hours here with four jobs, about twice that
   on the server with two. An estimate; where it runs is the owner's to say.
3. On the owner's word for each, and only then: the board — run 0 of the pass alone, stored, committed and read;
   then the chain; the four as a word of its own (section 50, point 16).

## 52. The mutants of the first round of S4.4: 458 judged, 458 killed (2026-12-09)

The owner had section 51 pushed and said where the mutant tool runs: on a Colab machine (2026-12-09). Nothing of
S4.4 has run on a board.

### The run

- **What was judged** (section 50, point 12): the 223 mutants of this round, which the tool had not judged, and the
  other 235 of `host/s1a_run.py`, the one file with mutants that the round changed — 458 of the 3,233 in the list.
  The tool's own `main()`, its choice of mutants replaced by a script that is in the record.
- **Where**: a Colab machine with 24 virtual processors, twelve jobs; the repository cloned from its public origin
  at `c74968c`, the tree with nothing changed or new; the same compiler, its hash checked. No board.
- **The result**: started 16:35:29Z, ended 23:17:29Z, exit 0. The unmutated tree 1,998 OK (5 skipped, as in the
  tool's copies in the earlier records); all 24 sets of nearest tests pass unmutated. **458 judged, 458
  killed, each by its nearest tests alone; none survived, none broken, none stale.** The twelve copies restored and
  passing with 1,998 tests. `evidence/host_checks/mutants_2026-12-09_s4_4.txt`: the command, the script, the
  output as it was written.
- The 223 of this round all died to `tests/test_s4_4_host.py` alone, as my own screening had said (section 51).
  The names in the output are the 458 chosen, in the list's order, each once (checked by a script when the record
  was written).

### The first run was refused, and what that shows

A first run on the same machine (14:35:20Z to 15:33:20Z) ended with exit 2 and judged nothing. The unmutated tree
passed; `tests/test_s1b2_end.py`, run alone in the tool's copy, did not: 17 tests, 26 errors, each that
`build/pl/carrier.bit` is not there.

- **The cause is not of this round.** `build/` is not in git. A clone has no staged designs until
  `host/stage_designs.py` has put them there from their copies in git (docs/s2_plan.md, section 24).
  `tests/test_s1b2_end.py` reads the carrier (`s1a_run.PL.read_bytes()`) without making sure of it. In the whole
  suite other tests have staged it by then; alone, in a clone, nothing has. The trees here and on the owner's server
  have had the designs all along, which is why no earlier run of the tool met it. The same kind of fault as the one
  section 47 records for built sets, in a file that S1b.2 wrote.
- **What was done**: on the machine, `python3 -B host/stage_designs.py` — five designs from their copies in git,
  each held to its recorded hash; the tree still `c74968c` with nothing changed or new. **No program and no test
  was changed.** Then the run above.
- **What it does not show**: whether other test files have the same gap. In the clone without staged designs, five
  sets of nearest tests had passed before the refusal (`test_prober_s3_0.py`; `test_s1_census.py`;
  `test_s1a_run.py`; the set of seven files; `test_s1b2.py` with `test_s1b4a.py`); the other nineteen ran only with
  the designs staged.
- **Open, the owner's to say**: `tests/test_s1b2_end.py` should stage the design itself, and a check that every test
  file that reads a design does so alone, in a tree with none staged, would find the others if there are any. A
  change to tests only.
- The nine lines of the refused run are in the record, below the output of the run.

### What I had said, against what it was

- The time: I said two and a half to four hours. The run took 6 h 42 min, and the refused run and what followed it
  two hours before that. The unmutated suite and the 24 sets of nearest tests, one after another in one copy, took
  about an hour and a half before the first mutant; the 235 older mutants of the run script took about four hours
  with twelve jobs (most of their nearest tests are several files); the closing — twelve copies restored, the
  suite on each — the rest. Section 51's estimate for this machine's kind was not measured, and it was wrong by
  about half.
- After the refusal I queued a check of all 24 sets ahead of the second run and then lost it: a command of mine
  that was cut short left the machine's kernel taking no further work for half an hour, until the owner asked how
  far the run was. The kernel was started again and the run begun without that check. Nothing of the result depends
  on it; it cost time.

### What is next

1. **The board, on the owner's word for each step and only then** (section 50, point 16): run 0 of the pass alone,
   stored, committed and read; then the chain; the four as a word of its own.
2. Not done, and noted: the gap in `tests/test_s1b2_end.py` (above); the two lines of the command of
   `host/s4_3_judge.py` (section 51, the review, point 2), left on the owner's word.
3. The second round (S4.4c, S4.4d) is not begun.


## 53. The gap of section 52, closed: a test file that read a design nothing had staged (2026-12-10)

The owner, 2026-12-10: section 52 may be pushed (done, `541ff0d`); the gap in `tests/test_s1b2_end.py` is to be
corrected now; and the board may be used (the pass, section 50, point 16 — what follows this section).

### What was looked for, and what was found

Section 52 left open whether other test files have the gap. So before anything was changed: all 67 test files of
`541ff0d`, each alone, in clones of the repository — nothing built, no design staged, everything a file left taken
out before the next (`git clean -xfdq`) — run as the mutant tool runs a set of nearest tests.

- **65 pass alone. Two do not, and they are one fault**: `tests/test_s1b2_end.py` (17 tests, 26 errors) and
  `tests/test_s1b2_closed.py` (13 tests, 14 errors), every error that `build/pl/carrier.bit` is not there. The
  second file takes its runs from the first one's `run()`, and all 14 of its errors are raised there.
- In `run()` the carrier was read before the set was asked for. Asking for the set runs the tests of the image,
  which stage the designs (docs/s2_plan.md, section 24). The other files that read the carrier pass alone: in a
  run of the whole file something has asked for a set before the first read. Whether each test of them does so by
  itself — a single test run with nothing staged — was not looked at; the order is held by nothing.
- The check of 2026-12-06 (section 21) ran every file alone too, but in the tool's copy of the tree here, which
  has had the designs in `build/pl` all along. It could not have met this.

### What was changed

`tests/test_s1b2_end.py`: `run()` stages the designs (`host/stage_designs.py`, once for the file) before it reads
one. Two lines; no program, and no other test.

- The file corrected and the five that import it (`test_s1b2_closed.py`, `test_s1b3a.py`, `test_s1b4a.py`,
  `test_s1b5a.py`, `test_s1b6a.py`), each alone in a clean clone of the corrected tree: all six pass. The other 61
  files do not import it and are the bytes that passed alone above.
- `evidence/host_checks/tests_alone_2026-12-10.txt`: the script and both outputs as written.

### What this does not hold

- **No test holds it.** That every test file passes alone in a tree with nothing built and nothing staged was
  checked once, by a script, on this tree. A new test file can have the same fault, and the suite here will not
  say so: the tree here has the designs. The check costs about twelve minutes with four files at a time; it is
  to be run again when a round adds or changes test files, before the mutant tool is given a clone.
- **The whole suite as one run has not been run on the corrected tree** when this is committed. It is run when the
  board is idle, with the counts that the first stored run of the pass moves.
- The mutant tool has no mutant of a test, and none was added.


## 54. S4.4a, run 0 on the board: the chain halted at it — the judge's bound on the counter, not the board (2026-12-10)

On the owner's word of 2026-12-10 — "the device is online, it may go on the board" — taken as the word for the
pass and no more (section 50, point 16): run 0 alone, stored, committed, read; then the chain. The four has not
had its word.

### What was done

- The precheck (05:20:17Z): the prompt, the U-Boot of 2026-08-01, `s2a.bit` on the card with its size, one reset,
  the status `a802000a` after it. `evidence/s4_4a_17A6/precheck_console.log`.
- Run 0 through the chain, alone (`host/s4_4_chain.py --dir evidence/s4_4a_17A6 --go --max-new 1`), 05:20:32Z to
  05:28:22Z. **The chain returned 1: halted.** Nothing was run again; nothing more was sent to the board.
- The run stored as it came, `a985e14`. What had been read of it before that commit is in the commit's message.

### What the run says

- **The run went through**: return code 0, 255,502 words pulled, their crc32 the board's; no restart in the
  console's log; the status afterwards `50033004`.
- **What the pass asks, as far as this run goes, came out as said**: four writes; the 1,464 frames of the share —
  488 in each of the three states — held to S2.2's stored frames, and not a bit of them differs; bit 5 after the
  six records it was said for (173, 178, 344, 345, 349, 350) and after no other.
- **The judge's verdict is FAIL, for one thing, three times**: between the reading of the design's counter before
  a state's frames and the reading after them the counter went on by 23,373,866, by 23,372,230 and by 23,373,472 —
  once in each state. The judge's bound is 16,777,216 (`COUNTER_STEP_MAX`, 2^24, `host/s4_judge.py`; section 17,
  point 1). Of the twenty readings' nineteen steps the other sixteen are within the bound — 3,044,197
  together — and the counter stood at no reading.

### Why: the bound was taken from runs that read 72 frames, and the pass reads 488

- The bound was set in section 17 as fourteen times the largest step of S2.3's stored runs, and that section said
  of it: "a run on the board whose own steps are above the bound fails with the step named; the bound is then the
  thing to look at, not the design."
- The step across a state's frames goes with the number of frames read, in every stored run that has one:

  | stored run | frames between the two readings | the step | a frame |
  |---|---|---|---|
  | S4.3, part 2, run 0 | 72 | 3,476,187 | 48,280 |
  | S4.3, part 2, run 6 | 108 | 5,186,907 | 48,027 |
  | S4.4a, run 0 | 488 | 23,373,866 | 47,897 |

  The largest step in any run stored before this one is 5,196,126 (S4.3, part 2, run 7). At 47,897 a frame the
  bound of 2^24 is passed at 351 frames. The eight shares of the pass have 472 to 492.
- **So every run of the pass would have failed at this bound, and that was to be known before the board**: the
  frames a state were in section 51's table, the step a frame in the stored verdicts of S4.3. I did not put the
  two together. The rehearsal could not show it: the twin's counter does not go with time. **A fault of the build
  (section 51), found by the board at the cost of one run.**
- Not a sign of the design having begun again: a counter from zero would read about `0x0164…` after a state's
  frames, where the run read `0x9248b1be`; and the design's readings in every state — the count of writes, the
  RAM, the shift registers — are held by the prober to what is planned, and none of them stopped the run.
- **The four, S4.4b, is not touched by this**: 72 frames a state.

### Where things stand

- **The board**: the run wrote four times, the last two turning the first two back. By the chain's rule (section
  13, point 7) it is switched off and on by hand before anything else is done with it. **Asked of the owner.**
- **The chain** is halted at `run00`, which stays where it is until the owner says what becomes of it.
- **The suite** as one run on `a985e14` — which has the correction of section 53 too — 05:32:12Z to 06:00:38Z:
  1,998 tests, OK (2 skipped).

### For the owner

1. **The bound for the pass.** *Recommended:* the judge of S4.4 holds a run of the pass to 2^26 (67,108,864) —
   2.8 times the largest step a share is reckoned to make (23.6 million for 492 frames) — and everything else,
   the four included, stays at 2^24. What the bound cannot tell grows with it: a design that began again while the
   counter stood within the bound below 2^32 — one part in 64 of the counter's range, where it was one in 256.
   *The other way:* a bound reckoned for each run from its own frames a state and the step a frame of the stored
   runs — closer, and more to get wrong.
2. **Run 0 as stored.** *Recommended:* it is set aside in its directory under another name, as the halted run it
   is, and run 0 is made again on the board with the judge changed. *The other way:* the stored run judged again
   with the changed judge and relied on — its raw words would pass, but its own record says FAIL, and the chain
   does not rely on such a run.
3. **Before the board again**: the change to the judge with its tests; the whole suite; the mutants of
   `host/s4_4_judge.py` judged again by the tool (every mutant of a file that is changed: section 50, point 12) —
   where it runs and what it costs is put to the owner when the change is made; then the owner's word for the
   pass anew, since this one ended at a halt.

### The owner's decisions (2026-12-10)

The board has been switched off and on. All three points as recommended: the pass is held to 2^26 and everything
else stays at 2^24; the stored run 0 is set aside as the halted run it is, and run 0 is made again with the judge
changed; before the board the change with its tests, the suite, and the mutants of the judge by the tool — and
then a word for the pass anew. Sections 53 and 54 and the stored run may be pushed.


## 55. The bound of the pass, as changed; the halted run set aside (2026-12-10; host side)

What section 54 put to the owner and the owner agreed, made. Nothing here ran on a board.

### What was changed

- **`host/s4_4_judge.py`**: the counter's step is held to a bound of the part — `COUNTER_STEP_MAX`, 2^26 for a run
  of the pass, and for the four the bound of S4.1 to S4.3 (`host/s4_judge.py`, 2^24), not changed. Two lines of the
  check name the part's bound where they named the one bound; the comment says where the pass's is from. Nothing
  else of the judge, and no other program: the run script, the chain, the lists, the prober and its image are as
  they were.
- **The halted run is set aside**: `evidence/s4_4a_17A6/halted_at_run00/` has `run00/`, `run00.out`, the chain's
  file and its output and times (`first_run.out`, `first_run.times`) as they were stored in `a985e14`, moved and
  not changed — as S2.2's halted run was (`halted_at_run01`) — and a copy of the set the run was given. The chain
  lists the directory as set aside and stands at "go on", next run 0, with nothing stored.
- **What the judge now says of the stored run**: PASS, no problem. Three fields of its verdict differ from the
  stored one and no other — `verdict`, `problems`, `pl.counter_not_a_step_at` — and
  `tests/test_evidence_audit.py` names the run as the one exception to "no run is judged otherwise now than it
  was", with what must hold of it: failed then and in its record, three problems, each the bound of 2^24. The pass
  does not rely on this run: run 0 is made again.

### Tests and mutants

- `tests/test_s4_4_host.py`, two tests more (70): a step that is the part's bound passes and one above it fails,
  for the pass and for the four, and a step between the two bounds passes the one and fails the other; the pass's
  bound holds the step the board showed twice over, the four's bound does not hold it once, and the numbers in the
  judge's comment are the stored run's.
- `tests/test_status_seen.py`: the run under its new place. `tests/test_evidence_audit.py`: the exception above;
  260 PASS and 45 FAIL as stored, 261 and 44 as judged now.
- **Mutants**: the one of the changed line brought in step, and four new — the four given the pass's bound; the
  pass given the four's; the step held to the pass's bound whatever the part; a step that is the bound said to be
  above it. The list has 3,237; 115 are of `host/s4_4_judge.py`. **A screening of my own, not the tool's
  verdict**: the six of the counter, each against `tests/test_s4_4_host.py` alone — all six fail it, with all 70
  tests run.
- **The whole suite** on this tree, 06:09:21Z to 06:38:39Z: 2,000 tests, OK (2 skipped).
- **The mutant tool has not judged the changed judge.** By section 50, point 12, every mutant of the file: 115.
  Where it runs is the owner's to say; reckoned on this machine with four jobs about an hour and a half: the suite
  before, 28 minutes; 115 mutants at about half a minute each; the suite on each of the four copies after. An
  estimate — section 52's was wrong by half.

### What the rehearsal could not show, and still cannot

The twin's counter goes on by 37 at every reading whatever is read between two of them. Nothing on the host makes
a step of the size the board makes; the tests reach the bound by changing a clean run's words. So what holds that
the pass's runs stay under 2^26 is section 54's reckoning — 472 to 492 frames at about 47,900 a frame, 22.6 to 23.6
million — and the one run the board made. A second run on the board says whether it holds.

### What is next

1. **The mutant tool on the 115, on the owner's server** (the owner, 2026-12-10, asked where: the server; its result
   is reported, and the board is not used after it — it is not at hand today). Reckoned there, with two jobs,
   two and a half to three hours; an estimate.
2. **The owner's word for the pass anew** (section 54, point 3), when the board is at hand: run 0 alone, stored,
   committed and read; then the chain. The four as a word of its own.
3. This commit may be pushed (the owner, the same answer).


## 56. The mutants of the changed judge, by the tool (2026-12-10; host side)

Section 55's first point of what is next, done. Nothing here ran on a board.

### What ran

- **The tool on every mutant of `host/s4_4_judge.py`**: 115 of the 3,237 in the list — the 111 the tool judged
  on 2026-12-09 (section 52), one of them changed with the line it mutates, and the four of section 55.
- **Where**: the owner's server, two jobs, on `82002f5` with nothing changed or new, before the run and after
  it. The designs in `build/pl` there are byte for byte those of this machine.
- **When**: 2026-12-10, 06:40:25Z to 09:28:29Z — 2 h 48 min; section 55 reckoned two and a half to three hours.
- **The record**: `evidence/host_checks/mutants_2026-12-10_s4_4_judge.txt` — the command, the script, and the
  output as it was written.

### What it says

- The unmutated tree: 2,000 tests, OK. The one set of nearest tests, `tests/test_s4_4_host.py`: 70, OK.
- **115 judged, 115 killed**, every one by its nearest tests with all 70 run; none survived, none broken, none
  stale. Both copies restored, and each passes the 2,000 again.
- The six of the counter, which section 55 gave only as a screening of my own, are now the tool's: a counter
  that stood; a counter that went back; the four given the pass's bound; the pass given the four's; the step held
  to the pass's bound whatever the part; a step that is the bound said to be above it. The four new ones fall to
  the two tests section 55 added, and to no other.

### Where things stand

- What the owner asked for before the board again (section 54, point 3) is done on the host: the change with its
  tests, the whole suite, the mutants of the judge by the tool.
- **Not established**: that the pass's runs stay under 2^26 on the board (section 55: the rehearsal cannot show
  it). Run 0, made again, says so for one share of eight.
- The board has not been used since the halt and the owner's switching it off and on. `evidence/s4_4a_17A6`
  holds no run of the pass but the one set aside; the chain stands at "go on", next run 0.

### What is next

1. **The owner's word for the pass anew**, when the board is at hand: the check before (a log of its own, beside
   the first), run 0 alone, stored, committed and read; then the chain, seven runs more. Any halt stops it as
   the first did.
2. The four (S4.4b) as a word of its own.


## 57. S4.4a on the board: the pass is complete — 11,592 frames held, no bit otherwise than stored (2026-12-10)

The owner, 2026-12-10: section 56 may be pushed (done, `ac3bfa1`); "the device is beside me, it may go on the
board" — taken as the word for the pass anew (section 54, point 3) and no more. The four has not had its word.

### What was done

- **The console's adapter was not attached to this machine** (the owner had been out with it). It alone was
  attached; the JTAG adapter was left as it was.
- **The check before** (10:27:25Z, `precheck_again_console.log`): the prompt, the U-Boot of 2026-08-01, `s2a.bit`
  on the card with its size, one reset, the status `a802000a` after it.
- **Run 0 alone**, through the chain (`--go --max-new 1`), 10:27:35Z to 10:35:21Z: the chain returned 0, "go
  on". Stored as it came and committed (`8e4b2e2`) before anything of its verdict was read; then read: PASS, the
  counter's largest step 23,376,446.
- **Runs 1 to 7**, the chain let go on, 10:38:37Z to 11:32:22Z: returned 0, "8 runs stored of 8, complete".
  Stored as they came and committed (`bcf4c4a`) before their verdicts or the closing were read.
- Nothing halted, nothing was run again, and nothing else was sent to the board. The board was not switched off
  between or after; no run ended in a halt.

### What the pass says

`evidence/s4_4a_17A6/RESULT.md` has it in full; `chain.json` has the chain's own closing.

- **Every address of block type 0 the census has, 3,864, was read in exactly one run, in each of three states**:
  before, with cells 8 and 1 of the RAM turned over by writes, and after both were turned back. **11,592 frames,
  each the frame S2.2 stored for its address; not a bit otherwise** — but for the two bits written, which show in
  run 6, whose share holds their frames, in the state they stood, and nowhere else.
- **32 writes, each whole**; both cells follow in all eight runs — the bit as written at every reading, and the
  design read the cell so.
- **Bit 5 of the status after exactly the 56 records the sets said**, cleared each time; no other bit outside
  the error mask in 20,668 status words.
- The registers the same before and after in every run; no record with a stop code; no restart.

### The bound on the counter's step, on the board

Section 55 left open whether the pass's runs stay under 2^26. They do, in these eight: the largest step of a run
was 22,785,038 (472 frames a state) to 23,436,343 (492), against section 54's reckoning of 22.6 to 23.6 million —
under the bound by a factor of 2.86 and more, and above the bound the judge first had (2^24) in every run. The
counter never stood and never went back.

### What it does not show

As section 49 said beforehand, and as the closing repeats: whether the second frame of a stream is written;
anything that does not show in a read of a frame of block type 0; block types 1 and 2. And: only cells 8 and 1,
two at a time — more bits standing in one frame is the four's question.

### Seen and not asked for

Of the 992 pieces in which the eight results were pulled, four came short at the first attempt (runs 0, 1 and 3)
and whole at the second; the crc32 of each whole result is the board's. The run set aside had two such pieces.
The run script has always asked again for a piece that does not match; that it happens about once in 250 pieces
of 2,048 words is noted, not looked into.

### Tests and what was run on the host

- `tests/test_board_evidence.py`, one test more: the eight runs assessed again from their raw words against the
  sets and the image kept with them — complete, the numbers above, `chain.json` what the program gives now, the
  two bits where they show, the counter's step between the two bounds in every run, the status bits.
- `tests/test_evidence_audit.py` and `tests/test_status_seen.py`: the counts moved by the eight runs (268 PASS
  and 45 FAIL as stored; 269 and 44 as judged now, the one exception being the run set aside).
- No program was changed, so the mutant tool was not run.
- **The whole suite** on this tree: 11:38:28Z to 12:07:04Z, 2,001 tests, OK (2 skipped).

### What is next

1. **The four (S4.4b)**: four bits of one frame changed by writes. It needs the owner's word of its own.
2. The second round (S4.4c, S4.4d) is not begun.


## 58. S4.4b on the board: the four — all four follow, bit 5 quiet with all four standing (2026-12-10)

The owner, 2026-12-10: section 57 may be pushed (done, `ca03932`); "the four may go on the board" — the word
for part b (section 50, point 16).

### What was done

- **The check before** (12:16:45Z, `evidence/s4_4b_17A6/precheck_console.log`): the prompt, the U-Boot of
  2026-08-01, `s2a.bit` on the card with its size, one reset, the status `a802000a` after it.
- **The one run**, the set `s4_4b` (`host/s1a_run.py --stage s4_4b --go`), 12:16:54Z to 12:19:32Z: return 0, the
  run script PASS. Stored as it came and committed (`a6bcf7d`) before anything of its verdict was read.
- Nothing halted, nothing was run again, and nothing else was sent to the board.

### What the run says

`evidence/s4_4b_17A6/RESULT.md` has it in full.

- **Eight writes to the one frame `0x00401220`, each whole**, each taken with the others standing: cells 40, 44,
  122 and 126 turned over one after the other and back in the opposite order. **All four follow**: the bit as
  written at every reading, and the design read each cell set for as long as it stood and no other cell changed.
- **216 frames — the RAM's column and the shift registers' column in three states — each the frame S2.2
  stored**, but for the four bits in the state they stood.
- **Bit 5 as said beforehand (section 49), after exactly 24 records**: of the readings that take in the frame,
  raised with one, two or three of the four standing (18), **quiet with all four (4)** and with none (5); and
  after the six reads of the shift registers' frames.
- The counter's largest step 3,475,797: the four reads 72 frames a state and stays under 2^24, as section 54
  reckoned.

So the first outcome section 49 named: several bits of one frame can stand changed by writes, and a content
reached by writes is to bit 5 what the same content set by the design was (sections 46 to 48). What the device
computes is still not established.

### Tests and what was run on the host

- `tests/test_board_evidence.py`, one test more: the run judged again from its raw words against the set and
  the image kept with it — the verdict stored is the verdict now; the eight writes, the table, the frames, the
  counter under the four's bound; and bit 5 by the count of cells standing at each reading of the frame.
- `tests/test_evidence_audit.py` and `tests/test_status_seen.py`: the counts moved by the one run (269 PASS and
  45 FAIL as stored; 270 and 44 as judged now).
- No program was changed, so the mutant tool was not run.
- **The whole suite** on this tree: 12:23:56Z to 12:52:29Z, 2,002 tests, OK (2 skipped).

### Where S4.4 stands

- **The first round is done on the board**: a, the pass (section 57), and b, the four.
- **The second round is not begun**: c (the shift registers: four kinds of place, one write each) and d are to
  be built on the host first — lists, judge, tests, mutants, a rehearsal — and put to the owner as sections 51
  and 52 were, before any word for the board. Part e is not proposed yet.

## 59. S4.4c and S4.4d as built (2026-12-10; host side, nothing on a board yet)

Section 49 is the proposal and section 50 the owner's decisions. This section says what was built for the second
round — one place of the shift registers turned over by a write, and turned back (c) or shifted on (d) — what a
rehearsal on the twin showed, **one thing found while building that section 49 did not say**, where the programs
differ from section 49, and what they do not hold. **Nothing of S4.4c or S4.4d has been run on a board.** What is
said of a run below is of the twin, a program written here; what a write to such a place does on the twin is
whatever the twin was told to do, and is no claim about the device. No reviewer has read this tree, and the
mutant tool has not judged it.

### The runs

The lists' program prints the eight runs from the stored map and the census (`python3 host/s4_4c_states.py`); the
numbers below are its numbers. The four places are those of section 49's table, found again by the rule from
`evidence/s2_4b_17A6_2026-11-23/srl_map.json`:

| run | sets | the rule | cell (register, output) | the place | the address after | the cell's other places |
|---|---|---|---|---|---|---|
| 1 | `s4_4c1`, `s4_4d1` | as it is | 4 (0, 4) | `0x00001821`, word 40, bit 15 | `0x00001822` | `0x00001820`/40/14, inverted |
| 2 | `s4_4c2`, `s4_4d2` | the partner | 4 (0, 4) | `0x00001820`, word 40, bit 14, inverted | `0x00001821` | `0x00001821`/40/15 |
| 3 | `s4_4c3`, `s4_4d3` | otherwise before any shift | 0 (0, 0) | `0x00001822`, word 40, bit 15, inverted | `0x00001823` | `0x00001822`/40/14, inverted; `0x00001823`/40/15 |
| 4 | `s4_4c4`, `s4_4d4` | the only place | 31 (0, 31) | `0x00001821`, word 40, bit 0 | `0x00001822` | none |

- **A run of S4.4c**: three states (the base, turned over, turned back), two writes. 1,210 entries in the list of
  accesses (1,203 accesses); 24 reads a state, 72 frames — the two columns S4.1 read; 94 records; 47,606 words of
  result.
- **A run of S4.4d**: four states (the base, turned over, one shift, shifted through), one write. 1,634 entries
  (1,626 accesses); the same reads; 113 records; 57,572 words.
- The list of accesses is the part's and the same in its four runs; a run's own is its block: the one address, the
  one place with a mask of one bit, and the flip of that bit — twice in c, once in d.
- The run may write the two address registers of the design and the shift registers' data register
  (`0x01101000`): a write to that register is one shift. It writes no cell of the RAM through the design.
- **Eight sets**, each written whole by `tests/test_prober_image.py` with the others
  (`build/prober/expected_s4_4c1.json` to `…c4.json`, `expected_s4_4d1.json` to `…d4.json`).
- **The image is the one that ran S4.0 to S4.4b**: sha256 `413c28e3…6189`, 23,392 bytes. Nothing of the prober was
  changed; point 11 of section 50 did not come up.
- **The layouts** of the results (a header of 2,486 words in c, of 3,332 in d, records of 480) are no other
  stage's: of the 90 sets the run script has, only the four of a part share one.

### What is new in the programs

- **`host/s4_4c_states.py`**: the four places by the rule, from the stored map and from nowhere else; for each the
  address the census has after its frame, which must itself be a frame of the registers; the states; the list of
  accesses; the write list and the block; the plan. On the functions of `host/s4_1_states.py`,
  `host/s2_4_states.py`, `host/s2_3_states.py` and `host/s2_2_shares.py`, none of which is changed.
  `host/s4_4_states.py`, `host/s4_4_judge.py` and `host/s4_4_chain.py` are not changed either.
- **`host/s4_4c_judge.py`**: the judge of both parts, on the judge of the stage (`host/s4_judge.py`, not changed).
  One object of it for each set. What it holds and what it sets down is below.
- **`host/s1a_run.py`**: the eight sets in its table. The judge of each is given, beside what S4.3's judge is given,
  **every frame the eight stored runs of S2.4, part 1, have with the registers all zero**
  (`evidence/s2_4_17A6_2026-11-23/run00` to `run07`): 3,864 frames, taken from the raw words — for each address its
  frame in the first state of that run, which must be its frame in the last (both all zero; the state between is
  all one). A run that did not pass or is not of that part, a result that is not the board's, an address in two
  runs, a frame read in fewer than two states or not the same in the first and the last, is refused.
  Those 3,864 frames are S2.2's frames (the design as loaded) everywhere but in the four frames of the registers'
  places, where they differ in 34, 30, 36 and 42 bits; in them every place the map has reads as the map says an
  output that is zero reads — 64 ones in `0x00001820` and in `0x00001822`, at the 64 inverted places of each,
  none in the other two. (Computed from the files; a test holds it.)
- **No chain.** Each run is started by hand: `python3 host/s1a_run.py --stage s4_4c1 --go --out DIR`.
- **The twin** (`prober/twin_hal.c`, no part of the image) had one answer to a write of such a place — the output
  turns, with every place of it. It can now be told each outcome section 49 names (`SM_SRLW`): a place that does
  not keep the write; a place that turns alone; the design reading the place's own output turned, none, the next,
  the one before, another register's; and after a shift the written bit at the next output, the same, or nowhere.
  And under `SM_BIT5=rule`, once anything was shifted, a frame with places of the registers raises bit 5 where one
  of its places reads other than with every output zero, and not otherwise. That is section 49's rule made into a
  model; before any shift the twin raises it at every such read, as it did. No mutant in the list is of the twin.
- **`tests/test_prober_s4.py`**: its `Run` can be told that a list may shift, and the twin's word for a write.

### What the judge holds, and what it only sets down

**Most of what follows a write is what the run asks, so it is set down and not held.** Held, beside what the
stage's judge holds of every write (the stream made again from reading B and the write list, A against B, C
against what was sent, STAT):

1. **The lists and the block are the step's own** for this run of this part, made again from the design's record,
   the census and the stored maps; the word of what the run may write; the number of writes.
2. **The base.** Every frame the first state read is the stored all-zero frame of its address; every reading of
   the registers' outputs before the first write is zero (the prober holds these too, and ends the run before
   anything is written where one is not); at the first write the bit at the place, in reading B, is what such a
   place holds over an output that is zero — 0 as it is, 1 inverted.
3. **The design, from the log alone**, as far as nothing is asked of it: the RAM as loaded at every reading; the
   count — the shifts the log has made so far, and no write of the RAM; only zeros shifted in; the counter going
   on, its step under 2^24; the shifts made when each state's frames are read (32, 32, 32 in c; 32, 32, 33, 65
   in d).
4. **A run of S4.4d ends at the base**: after the 32 shifts of its last state the frames are the stored ones and
   every output reads zero.
5. The five registers against what S3.0 and S4.0 read; the words the run was given; the edges of INIT.

Set down, whatever it is, and no problem:

- **what the design read** in every set of readings of the registers' outputs (two a state: before the frames and
  after), each output that read one named as seen from the place — the output itself, the next of the register,
  the one before, another output, another register's;
- **every bit of every frame that is other than the base**, state by state, each named by S2.4's map: the place
  written, another place of its output, a place of another output, or no place of the map;
- at each write the bit at the place in readings A, B and C, and whether reading C is reading B but for that bit;
- a table of the run: the place, its rule, the cell's other places, and for each state after the base the two
  lists above and whether all is as the base.

**A stop at reading C** (`0xb42`), with nothing else wrong: the verdict is **FAIL with one line** that says it is
an outcome section 49 names and a stop, the run says `a_named_outcome`, and each bit in which reading C is not
what was sent is named by the map — the place itself, another place of the cell, or neither.

**Bit 5** (section 50, point 4): for every read of the list and every reading A, B and C, each frame delivered is
counted against the stored all-zero frame of its address. No place other in any frame: said quiet. One to three
in some frame: said raised. Otherwise nothing is said, and the record is listed. A run in which bit 5 is not as
said passes, and says so (`bit_5_as_said`).

### Found while building: in runs 2 and 3, places that follow the write stop the run

Section 49's outcome 4 is "taken, and a second place turns with it — the partner, in the frame beside it: the
judge lists every bit of the 72 frames that differs from state 0". **Where the second place lies in one of the two
frames reading C reads, the run never comes to those 72 frames.** The prober compares both frames of reading C
with what it sent, and stops at the first write if one bit is other (`0xb42`); the image does that, and the image
is not changed.

- **Run 1** (`0x00001821`/40/15): the cell's other place is in `0x00001820`, the frame *before*. Reading C does
  not read it. If it turns, the run goes on and the state's frames show it. Outcome 4 can be seen.
- **Run 2** (`0x00001820`/40/14): the cell's other place is in `0x00001821`, the second frame of reading C. If it
  turns with the write, **the run stops at reading C** — with the place itself as sent.
- **Run 3** (`0x00001822`/40/15): the cell's other two places are in `0x00001822` itself and in `0x00001823`.
  If either turns, the run stops the same way.
- **Run 4**: the cell has no other place.

Such a stop is not lost: the result has readings A, B and C whole, the judge names each bit of reading C that is
not as sent by the map ("another place of the output itself"), and the verdict says the place itself is as sent.
What is lost is everything after: the design's readings, the 72 frames, the write back — **and the board has to
be switched off and on** (point 6), and by section 49 no run of S4.4d is made for that place.

**So run 1 says beforehand what runs 2 and 3 will do**, as far as one cell speaks for another: if in run 1 the
partner in `0x00001820` turns with the write, runs 2 and 3 are likely to stop at their first write. That is put
to the owner below; nothing in the programs decides it.

### The rehearsal: the board's own lists on the twin

`build/scratch_s4_4c/rehearsal.py` (scratch, not in the tree): the eight sets as the run script has them, run on
the twin behind the pretend console, with the census, both stored maps and the stored all-zero frames; the twin's
frames are S2.2's, shifted to all zero by the run itself; its registers read what the board's read in S4.0. Each
run stored and judged as a board's would be. Made five times over, the twin told a different thing each time:

| what a write does on the twin | c1 | c2 | c3 | c4 | d1 | d2 | d3 | d4 |
|---|---|---|---|---|---|---|---|---|
| the output turns, every place of it with it (the twin as it was) | PASS | stop at C | stop at C | PASS | PASS | stop at C | stop at C | PASS |
| the place turns alone, the design reads its output turned | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| the place turns alone, the design reads nothing | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| the same, and a shift moves nothing on | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| the place does not keep the write | stop at C | stop at C | stop at C | stop at C | stop at C | stop at C | stop at C | stop at C |

- Every result that went through has the planned length (47,606 and 57,572 words); every stop is at the first
  write, `0xb42`, with the one line and nothing else. 216 frames of a run of c and 288 of a run of d are counted
  against the base.
- **What the tables say differs from row to row as it should.** `s4_4c1`, first row: the design read register 0,
  output 4 turned ("the output itself"); the frames other than the base at `0x00001821`/40/15 ("the place
  written") and `0x00001820`/40/14 ("another place of the output itself"); after the write back, all as the base.
  Second row: the same without the partner. Third: no output read one. `s4_4d1`, second row: after one shift
  register 0, output 5 read one ("the next output of the register") and the frames are other at
  `0x00001820`/40/13 and `0x00001821`/40/14 — the two places of that output; shifted through, all as the base.
  Fourth row: after one shift nothing.
- **Bit 5 as said in all forty runs**, by the twin's model of the rule: in `s4_4c1`, first row, after five
  records — reading C of the first write, the two reads of the registers' column in the state after it, readings
  A and B of the write back.
- The counter's step cannot be rehearsed: the twin's counter does not go with time.
- A stored run takes 0.3 MB (c) or 0.4 MB (d); a board's run has its console log besides.

It shows that the lists, the judge and the run script's entries fit together at the board's sizes, that the
stored all-zero frames are what the twin holds after 32 shifts of zero through the stored maps, and that the
judge tells the outcomes of section 49 apart. It shows nothing of the board.

### Where this differs from section 49

- **Runs 2 and 3 cannot show outcome 4** (above).
- **The judge does not give an outcome its number.** Section 49 asked for a judge "that derives, from the log
  and the frames alone, which outcome a run is". It sets down what outcomes 1 to 6 are made of — which outputs the
  design read turned, each named as seen from the place; which bits of the frames are other than the base, each
  named by the map; whether all is as the base after the write back; a stop at reading C and what in it was not
  as sent — and the reader takes the number from that. The rows of the rehearsal's table above are told apart by
  those lists alone.
- **S4.4d has the readings after the frames too**, in every state, as c has; section 49 listed "the readings; the
  frames" for d's states. Eight sets of readings in a run of d, six in a run of c.
- **The base is held to stored frames, not to anything the run reads twice**: section 49 says "the frames as in
  state 0"; the judge counts every state against the stored all-zero frames, and state 0 must be those.
- **The runs are numbered 1 to 4**, as section 49's table numbers them; the sets are `s4_4c1` to `s4_4d4`.
- **A stop at reading C fails the run.** Section 49 calls it an outcome and no fault, and a stop. The verdict is
  FAIL with the one line and `a_named_outcome`: the board is to be switched off and on and nothing is to go on
  from such a run as from one that went through. The other way — PASS — is the owner's to say.
- **No chain** was built: four runs a part, each read before the next (below, for the owner).
- **The bound on the counter's step is the four's, 2^24**, for both parts: between two readings of the counter
  a run reads the 72 frames the four read there, and on the board the four's largest step was 3,475,797
  (section 58). The shifts and the writes stand between other readings.
- **Three checks I had written are not in the programs, because nothing can reach them**: that the list of
  accesses has as many writes as the write list (both are fixed by the part); that the reads deliver the frame
  written and the one after (both are frames of the map, and the reads are the map's column); that the result
  fits its area (it is a fifth of it; a test holds the numbers for the stored map).

### What the programs do not hold

- **Anything of the device.** No run of a board has written a frame with places of the shift registers. Every
  row of the rehearsal's table is something the twin was told to do.
- **Why a place does what it does**, and anything that shows neither in a read of the 72 frames nor in the
  design's 32 outputs.
- **Whether the second frame of a stream is written** (section 50, point 10). Here that frame is a frame of the
  registers too: if it were written and its places took what was read a moment before, nothing would show.
- **What a place does while the design shifts or reads**: every write is made with the design at rest between
  two of the run's own accesses.
- **Bit 5 where four or more places of a frame are other than the base**: nothing is said. No clean run of the
  rehearsal has such a frame.
- **A result made into something no prober writes can end the stage's judge in an error** (section 51); the run
  script stores that as the judge's error and fails the run.
- **The places that count stored runs move when runs are stored** (`tests/test_evidence_audit.py`,
  `tests/test_status_seen.py`); nothing is stored yet.

### Tests and mutants

- **`tests/test_s4_4c_host.py`, 49 tests**: the rule on the stored map and on made-up ones, and each refusal;
  the lists entry for entry; the eight sets against the plans, and that no other set has their layouts; the stored
  all-zero frames, against the map and against S2.2's, and each refusal; what is said of bit 5, as a function
  with tests of its own; the judge on the twin — each thing a write may do, in both parts, the stops, the twin's
  faults for a write; runs that are not the step's own; results changed by hand where the twin has no such fault;
  runs made, stored and judged through the run script, one that went through and one that stopped at reading C.
  The made-up device is that of S4.3's tests with a map of the registers made up for this file: two places for
  most outputs, a third for the first output of each register — marked in two registers, as in the stored map —
  and one for the last.
- **The file passes alone in a copy laid out as the mutant tool lays its copies, with no built sets** (section
  53): 49 tests, in each of the four copies of the screening below.
- **One line of `tests/test_s4_4_host.py` was changed**: it took every set whose name begins with `s4_4` for a set
  of the first round.
- **The whole suite** on this tree, 17:33:45Z to 18:04:03Z on 2026-12-10: 2,051 tests, OK (2 skipped) — the
  2,002 there were and the 49 of the new file.
- **The mutant list has 3,432 entries; 195 are of this round** — 77 of the lists, 113 of the judge and its layouts
  (15 of them of the stored all-zero frames, 18 of bit 5), 5 of the run script. No
  name is there twice, and each of the 195 anchors occurs once in its file. The change to `host/s1a_run.py` moved
  no anchor of the 239 older entries of that file (counted against the file as it was before).
- **My own screening, which is not the tool's verdict**: each mutant, one at a time, against the new test file,
  in four copies of the tree, each copy as it was made before every run.
  - *A first attempt said nothing and looked like a result*: it reported 195 killed of 195, and the unmutated
    tree had failed in every copy — my copying had left out `tests/scratch_dirs.py`, so no test ran at all
    ("Ran 1 … errors=1"). The script printed the unmutated result, which is how it was seen. It now stops unless
    the unmutated tree passes with the 49 tests, and counts a mutant as killed only where the 49 ran.
  - *The first pass that counts*: 193 died and **two lived**. One of the stored frames: a record of another kind
    than a read of the list was to be taken for one — no stored run has such a record that differs; a test now
    makes one. One of bit 5: a clause that passed by reads of registers, which the clause beside it already
    passes by (they read no frame); the clause is taken out, and the mutant is of the one that is left.
  - *Before that pass*, written into the tests while the list was made, because the mutant written down had no
    test to die by: a cell with three places in the first frame; a map given in another order; a run of another
    place with the same word and bit; a place not kept together with another bit changed; the bit showing where
    nothing was said; a log that ends after a state's frames.
  - *Then all 195 again, on the programs as they are committed*: **195 died of 195**, none not run, none
    timed out; the unmutated tree passed with its 49 tests in each of the four copies, and every one of the 195
    died with the 49 run (17:22Z to 17:33Z).
- **The 239 older mutants of the run script were not screened by me at all.** The tool judges all 434.
- **An evidence audit, rehearsed**: the eight stored runs of the rehearsal's first row, judged again from their raw
  words by the steps `tests/test_evidence_audit.py` takes — nothing changed and nothing added against the stored
  verdicts, the four that stopped among them.

### For the owner

1. **Runs 2 and 3** (above). After run 1 of S4.4c is read: if the partner turned with the write, are runs 2 and 3
   made all the same — each then likely a stop at reading C at its first write, a finding of its own ("the other
   places follow a write to this one"), and a switching off and on — or left out, or made only after the image
   is changed so that reading C is recorded and not held for these runs (point 11: the owner hears first)? My
   recommendation: decide when run 1 is read; if the partner did turn, make run 4 next, and take 2 and 3 last.
2. **A stop at reading C is FAIL with one line** — or PASS, if the owner reads section 49 that way.
3. **No chain.** The other way: a chain as the pass has, which stops after run 1 until it is committed. With
   four runs, each of which may end in a switching off and on by hand, I built none.
4. **S4.4d for a place whose run of c stopped** is not made (section 49). Nothing in the programs refuses it:
   each run is started by hand.
5. **Where the mutant tool runs**, and the external review (points 12 and 13): below.

### What is next

1. **Nothing here has been read by anyone but me.** The external review (section 50, point 13) is the owner's to
   ask for; it would read this commit.
2. **The mutant tool** on what it has not judged and on every mutant of each file changed (point 12): **434** — the
   195 of this round and the other 239 of `host/s1a_run.py`, the one file with mutants that the round changed.
   The like batch of the first round was 458: six hours and forty-two minutes on a Colab machine with twelve
   jobs (section 52). By that and by section 34, some six to seven hours here with four jobs, about twice that on
   the owner's server with two. An estimate; where it runs is the owner's to say.
3. On the owner's word for each, and only then: the board — **c**: run 1 alone, stored, committed and read; then
   what the owner decides for runs 2 to 4 (above); **d** as a word of its own (point 16), and for no place whose
   run of c stopped.

## 60. The owner's decisions on section 59, and the chain of S4.4c and S4.4d (2026-12-10; host side)

**The owner read section 59 on 2026-12-10 and decided**, point by point of its "For the owner":

1. **Runs 2 and 3 are decided when run 1 of S4.4c has been read**, not before.
2. **A stop at reading C is FAIL with the one line and `a_named_outcome`**, as built.
3. **A chain is to be built** ("better with a chain"). This section is that chain. Section 59 said "no chain"; that
   is no longer so.
4. S4.4d for a place whose run of S4.4c stopped: not made (section 49). The chain now refuses it (below).
5. **The mutant tool runs on this machine**, and **the review is the owner's own**. The commit of section 59,
   `8171fba`, was pushed at the owner's word.

Nothing of S4.4c or S4.4d has been run on a board.

### What the chain is

`host/s4_4c_chain.py`, one program for both parts:

    python3 host/s4_4c_chain.py --part c --dir DIR                      where the chain stored in DIR stands; sends nothing, writes nothing
    python3 host/s4_4c_chain.py --part c --dir DIR --go                 run 1 of S4.4c, and no other
    python3 host/s4_4c_chain.py --part c --dir DIR --go --runs 4,2,3    then the runs named, in the order named
    python3 host/s4_4c_chain.py --part d --dir DIR --c DIR_OF_C --go --runs 1,4
    python3 host/s4_4c_chain.py --part d --dir DIR --c DIR_OF_C --c-past run02 --go --runs 4

- **Which runs are made, and in what order, is given with `--runs`.** That is where the owner's decision on runs
  2 and 3 goes: the chain decides nothing about them. Without `--runs` it makes run 1 of S4.4c and nothing else,
  and no run of S4.4d at all.
- **The stored runs are the chain's state**: `DIR/run00`, `DIR/run01`, ... in the order they were made; which run
  of the part each is, its record says. Every stored run is judged again from its raw words each time the chain is
  looked at, and held to the image, the design, the lists, the write block and the word for COR1, as the chains
  before this one hold theirs (`host/s4_3_chain.py`, `bound`, not changed).
- **The first run is made alone**, and in S4.4c it is run 1 (section 49): no further run before `DIR/run00` is
  committed as it stands. **No run is made twice.**
- **S4.4d is made only for a place whose run of S4.4c is stored as one that went through**: the runs under
  `DIR_OF_C` are read, each by itself, and judged again; a run of S4.4d for any other place is not started, and
  one found stored halts the chain. *(Changed after the second review, below: a run of S4.4c that its own chain
  leaves to the owner names its place only with the owner's word, `--c-past`; and a run of S4.4d that is not
  stored is one of three — it may be made, it is never made, or its place is waited for.)*
- Before every run: a U-Boot `reset`, the image of the build held to the one kept with the runs, and the run
  script's own dry run — as the chain of the pass.

### Where it halts, and what is the owner's to say

**A run that went through and passes: the chain goes on** with the next run named. What the run set down — which
outputs the design read turned, which bits of the frames were other than the base, whether all was as the base at
the end — is copied into `DIR/chain.json` and changes nothing in what the chain does: no outcome of section 49 is
better than another to it.

**The chain halts, and going on is the owner's to say**, at a run that

- **stopped at reading C** with nothing else wrong. The run stays where it is, as a finding; it is not made again;
  the board is switched off and on by hand;
- passes or stopped so, and **bit 5 did not show after exactly the records it was said to**;
- passes or stopped so, and a bit of the status showed that is outside the error mask and in no clean run so far.

The owner's word is `--past runNN`, given from then on every time the chain is asked or driven; before a run is
made after it, that directory must be committed as it stands. A `--past` for a run that is not left to the owner
halts the chain.

**Anything else halts it for good**: no record, a record of another stage, a result that is not the one whose
checksum the board gave, a verdict that is not the judge's, a failing run that is no stop at reading C, a run
stored twice, a first run of S4.4c that is not run 1. No `--past` goes by such a run; the directory stays until
someone has looked and moved it.

**Complete**: every run that is to be made is stored, and none is left to the owner without the owner's word —
in S4.4c all four; in S4.4d those whose run of S4.4c went through, once no place is waited for (below).

### Where this differs from the chain of the pass

- The pass had eight runs in a fixed order; here **the order is given from outside**, and a chain may stand at
  "go on" with nothing to do — it then says it is held, and that the next run is the owner's to name.
- **A failing run can be a finding** (the stop at reading C). The chain of the pass had one kind of halt; this
  one has two, and only one of them can be gone past.
- **A passing run with bit 5 not as said** halted the pass's chain with no way on but by hand; here `--past` is
  that way, and the same for a status bit.
- The chain has no closing computation: nothing is added up over the runs. `closing` lists which runs went
  through and which stopped.

### What it does not hold

- **That the board was switched off and on after a stop.** The chain says it must be and cannot see whether it
  was. The reset before the next run is U-Boot's; the prober's own gates and the base it holds before the first
  write are what stand between a board left in an unknown state and a write.
- **The owner's word is an argument, not something stored**: `chain.json` shows the `--past` it was last given.
- **Whether a run of S4.4c was read before S4.4d was begun.** It asks only that it went through.

### A review of `8171fba`, and what was changed for it

The owner brought a review of the commit of section 59 the same day. It found no way to a wrong PASS and nothing
against the rules of section 1; five things, each checked here against the source:

1. **At a stop at reading C, whether the place itself was as sent was read off the list of bits that differ — and
   that list is cut short at 64** (`host/s4_judge.py`). With more than 64 bits not as sent before the place, a
   place that had not taken the write was said to be "as sent". Made again here on the twin: the run of a place
   that does not keep the write, with three words of reading C turned over — 97 bits, and the line said "the
   place itself is as sent". **Changed**: it is read off the two frames — the bit at the place in reading C
   against reading B, which is what was sent there, turned over. The verdict was FAIL either way; what was wrong
   was the one line, which is what a reader takes from such a run.
2. **The two lists of the run's table are cut short at 64 and said no count.** **Changed**: beside them
   `outputs_that_read_one` and `how_many_bits_other_than_the_base`, of everything; the chain's line of a run
   says those.
3. **Where bit 5 is said of readings A, B and C, the second frame is taken to be at the address one above the
   first.** So it is for the four places, and for every place the rule can give: the address after a frame, by
   the census, in the registers' four frames. **Not changed**: nothing in the parts as built can make it
   otherwise, so no test could hold a change. It is a thing to settle when a write to the last frame of a column
   is proposed (S4.4e), where the first round's judge takes the address from the plan.
4. **A digit that is no number** in a place's word or bit of the stored map ("²") was refused by Python and not by
   the program's own line. **Changed**.
5. **The README's count of write streams stopped at S4.3.** **Changed**: 1,075, counted again from the stored
   verdicts — 3, 4 and 1,024; 36 in S4.4a (32 in the pass, 4 in the run set aside); 8 in S4.4b.

### A second review, of `d6f472e`: the chain

The owner brought a review of the chain the same evening. It found no way past a commit, a dry run or the image;
two things in what the chain of S4.4d does, and smaller ones. Each checked against the source; all were so.

1. **A chain of S4.4d could not come to "complete" where S4.4c had not gone through for every place, and it
   offered runs it would refuse.** The runs not stored were counted over all four, whatever S4.4c had shown:
   with runs 2 and 3 of S4.4c stopped at reading C — what section 59 expects if the partner follows — and runs 1
   and 4 of S4.4d stored, it stood at "go on" and said "of runs [2, 3], which is made next is the owner's to
   say". **Changed**: a run of S4.4d that is not stored is one of three —
   - *it may be made*: its run of S4.4c went through. Only these are offered (`runs_not_stored`);
   - *it is never made*: its run of S4.4c stopped at reading C (section 49). The chain does not wait for it;
   - *its place is waited for*: its run of S4.4c is not stored, or is left to the owner there
     (`runs_waited_for`).

   The chain is complete when nothing may be made and nothing is waited for; `runs_not_made` and, in the closing,
   `no_run` say for each place why it has no run.
2. **A run of S4.4c that went through but that its chain leaves to the owner** — bit 5 not as said, or a bit of
   the status — **counted for S4.4d as any other.** The chain of S4.4c stood halted at it, and the chain of S4.4d
   went by. **Changed**: such a run names its place only with the owner's word for it, given to the chain of
   S4.4d as `--c-past` with the run's directory under `DIR_OF_C`. Of a run of S4.4d that is already stored the
   word is not asked again: without it such a run would be found wanting, and halt its chain for good, each time
   the chain was looked at without the argument.
3. A `--past` given twice stood twice in the chain's file: once now. The closing said of S4.4d what S4.4c shows:
   each part has its own sentence. And a note the review made of section 60's first change — the place in
   reading C against reading B says "as sent" rightly only where the write is the plan's — needs nothing: a write
   that is not the plan's is a problem said before it, and such a run is no named outcome.

### Tests and mutants

*(The numbers of this list were those of `d6f472e`; what the second review changed is in the list after it.)*

- **`tests/test_s4_4c_host.py` has 69 tests now**: the 49 of section 59; 19 of the chain (`TheChain`) — run 1
  alone and then the runs named, in the order named; that nothing is made without a run named; the first run of
  S4.4c; a stop at reading C and the owner's word past it; no run twice; a failing run that is no such stop; bit 5
  not as said, in a run that went through and in one that stopped; a bit of the status; a result the judge cannot
  read through; each thing a stored run must show; the directory and what the chain is made with; what keeps a
  run from being started; S4.4d and the runs of S4.4c that went through; the command, looked at and driven; and
  one for the review's first two points (more than the lists hold).
- The chain's tests use the twin as it was — every place of an output follows a write — so that **runs 2 and 3 of
  the made-up device stop at reading C** as section 59 found, and told "alone" where all four are to go through.
- **The whole suite** on this tree, 19:49:21Z to 20:20:20Z on 2026-12-10: 2,071 tests, OK (2 skipped) — the 2,051
  of section 59 and these 20.
- **The mutant list has 3,532 entries; 295 are of this round**: 79 of the lists, 117 of the judge and its layouts,
  5 of the run script, 94 of the chain. Against section 59's 195: the chain's 94; two of the lists and four of
  the judge that are new with the review's changes; and three whose line changed with them.
- **My own screening, which is not the tool's verdict** (as in section 59: clean copies laid out as the tool lays
  its own, with no built sets; it stops unless the unmutated tree passes with the number of tests said; a mutant
  counts as killed only where as many tests ran):
  - *the chain's 94 against the chain's 19 tests*: 93 died and **one lived** — where two directories must be
    committed before the next run, only the last one asked about decided. A test was missing, and is there now;
  - *then all 295 against the whole file, on the programs as they are committed* (18:39Z to 19:49Z): **295 died of
    295**, none not run, none timed out; the unmutated tree passed with its 69 tests in each of the four copies.
- **The 239 older mutants of the run script were not screened by me.** The tool judges all 534.

After the second review:

- **70 tests in the file** (one more: a run of S4.4c left to the owner, and S4.4d); the test of S4.4d written
  again for the three kinds of run that is not stored.
- **112 mutants of the chain** where there were 94, 313 of the round, **3,550 in the list**: 14 whose lines
  changed are written again and 18 are new.
- **My own screening of the chain's 112 against the whole file, on the programs as they are committed**
  (02:54Z to 03:22Z on 2026-12-11): **112 died of 112**, none not run, none timed out; the unmutated tree passed
  with its 70 tests in each of the four copies. Not the tool's verdict.
- **The whole suite** on this tree, 03:21:56Z to 03:52:50Z: 2,072 tests, OK (2 skipped).
- **The changes were written in a second clone and not in the working tree**: the mutant tool takes its copies
  from the working tree, and was running there.

### For the owner

1. **The first run of S4.4d is made alone too**, whichever it is, and committed before the next. Section 50,
   point 16, asked that of S4.4c only. *The other way:* S4.4d's runs one after another from the start.
2. **S4.4d is refused for a place whose run of S4.4c was not made at all**, not only for one that stopped
   (section 49 names only the stop). If runs 2 and 3 of S4.4c are left out, runs 2 and 3 of S4.4d are too, unless
   the owner says otherwise — and then the program has to be changed. *(After the second review: such a place
   is "waited for", and the chain of S4.4d does not come to "complete" while one is. A chain of S4.4d that is to
   end without those places ends at "go on" with nothing to make, and says so.)*
3. **`--past` covers three things**: the stop at reading C, bit 5 not as said, a status bit. *The other way:* the
   stop only, the other two staying halts with no way on, as in the pass.

**The owner, 2026-12-11**, with `abb6782` and the tool's two records to hand: `--c-past` stands as it is built.
Run 1 of S4.4c goes to the board in the session after this one. Of the three points above nothing was said;
they stand as built until something is.

### What is next

1. **The mutant tool**, on what it has not judged and on every mutant of each file changed (section 50, point
   12): **534** — the 295 of this round and the other 239 of `host/s1a_run.py`. **On two machines, as the owner
   said: here with eight jobs, and the same 534 on the owner's server with two**, the tree brought there as a
   bundle. By what the batches before took (423 of S4.3: six hours and eighteen minutes here with four jobs,
   thirteen hours and eight minutes there), some five to six hours here and sixteen to eighteen there — an
   estimate. The two records are compared line for line and stored under `evidence/host_checks/`.
   - *Here, on `d6f472e`*: 2026-12-10T20:21:25Z to 2026-12-11T02:52:40Z, six hours and thirty-one minutes —
     **534 judged, 534 killed**, every one by its nearest tests; none survived, none broken, none stale
     (`evidence/host_checks/mutants_2026-12-10_s4_4c.txt`).
   - *On the server*: begun 20:23:04Z, still running when this is written. **Stopped at 06:29Z on 2026-12-11,
     on the owner's word**, the run here being over: 154 of the 534 judged, each killed, and each line the same
     as the line of the record made here. It is no verdict of the tool — it wrote no closing lines — and is
     stored as what it is (`evidence/host_checks/mutants_2026-12-10_s4_4c_server_stopped.txt`). The chain's 112
     were not judged there.
   - **The chain was changed after both were begun** (the second review). Its mutants — 94 then, 112 now — are
     to be judged again by the tool in the form they have now; the 440 others are of files the change does not
     touch.
   - *The chain's 112, here, on `abb6782`* (added 2026-12-11): 03:53:19Z to 06:08:20Z, two hours and fifteen
     minutes with eight jobs — **112 judged, 112 killed**, every one by its nearest tests; none survived, none
     broken, none stale (`evidence/host_checks/mutants_2026-12-11_s4_4c_chain.txt`). **With that the tool has
     judged, on this machine, every mutant of the round in the form it has now, and every other mutant of the
     run script**: 201 of the lists, the judge and the run script and the other 239 of the run script on
     `d6f472e`, whose files `abb6782` does not change, and the chain's 112 on `abb6782`.
2. **The review of this commit is the owner's.**
3. On the owner's word for each, and only then: the board — **c**: `--part c --go` makes run 1 alone; it is
   stored, committed and read; the owner then names the runs to follow (`--runs`), and says so again past any run
   the chain leaves to the owner (`--past`). **d** as a word of its own.

## 61. S4.4c on the board: the places that read as they are take the write and set the output; the inverted places do not keep it (2026-12-11)

The owner, 2026-12-11: "S4.4c run 1 goes on the board in the next session" — a date, not the word; and in that
session, after the devices were looked at and what would be sent was said, "the board can be started": run 1 and no
other (section 50, point 16). After run 1 was read and reported with section 59's recommendation: "as you
recommend, run 4 first, then 2 and 3". After run 2 stopped and the board was to be switched off and on by hand:
"unplugged and plugged in again, go on" — the word past run 2. After run 3 stopped, was read and reported with
what was the owner's to say: the same words again — taken as the board switched off and on and as the word past
run 3, and as no word for S4.4d, which was put as a question of its own.

### What was done

- **The check before** (18:00:19Z, `evidence/s4_4c_17A6/precheck_console.log`): the prompt, the U-Boot of
  2026-08-01, `s2a.bit` on the card with its size, one reset, the model line, the status `a802000a` after it.
  The adapter of the console follows any board; that it is this board's console is the prompt and the model
  line.
- **Run 1** (`--part c --go`, no `--runs`), 18:00:32Z to 18:02:50Z: return 0, PASS. Stored as it came and
  committed (`4391959`) before anything of its verdict was read.
- **Run 4** (`--runs 4`), 18:07:50Z to 18:10:05Z: return 0, PASS; committed (`c178728`), then read.
- **Run 2** (`--runs 2`), 18:12:42Z to 18:14:10Z: return 1 — **stopped at reading C, and the chain halted**.
  Nothing was sent after it. Committed as it stood (`fa8f311`), then read, then reported.
- **The board switched off and on by hand** by the owner. The check after
  (19:33:19Z, `precheck_after_run02_console.log`): the status `a802000b` before any reset — a board just
  switched on, not the `50033004` a run leaves — and the rest as before run 1.
- **Run 3** (`--runs 3 --past run02`), 19:33:28Z to 19:35:00Z: return 1 — **stopped at reading C, and the chain
  halted**. Nothing was sent after it. Committed as it stood (`2de8461`), then read.
- Before each commit only the chain's lines, the run script's three lines and the counts of fault words in the
  console logs were read. No reply showed an exception or a restart; nothing was run again.
- **The board switched off and on by hand a second time** by the owner; the status read after it, before any
  reset and with no reset made (19:43:17Z, `precheck_after_run03_console.log`): `a802000b`.
- **The chain given the owner's word past run 3** (`--go --runs 1,4,2,3 --past run02 --past run03`,
  `past_run03.out`): every run named is stored, so none was made and nothing was sent; **the chain is
  complete**, and `chain.json` is that.

### What the runs say

`evidence/s4_4c_17A6/RESULT.md` has it in full.

| run | the place | what came out | section 49's outcome |
|---|---|---|---|
| 1 | `0x00001821`/40/15, cell 4, as it is | taken and kept; the design read register 0, output 4 turned and no other; the cell's other place `0x00001820`/40/14 turned with it; all as the base after the write back | 1 and 4; 6 |
| 4 | `0x00001821`/40/0, cell 31, the only place | taken and kept; the design read register 0, output 31 turned and no other; no other bit of the 72 frames; all as the base after the write back | 1; 6 |
| 2 | `0x00001820`/40/14, cell 4, inverted | the stream was sent and the transfer ended clean; reading C is reading B in every bit | 5 |
| 3 | `0x00001822`/40/15, cell 0, inverted | the same | 5 |

- **A place that reads as it is sets the output**: both that were asked took one write, the design read that
  output and no other turned for as long as it stood, and a second write turned it back with nothing left over.
- **The inverted place of cell 4 follows the place that reads as it is** — it showed turned in the frames read
  after the write to the other — **and does not keep a write of its own.** So does not the inverted place of
  cell 0 that read otherwise before any shift.
- **Bit 5 as said (section 50, point 4)** in all four runs: after the nine records, of runs 1 and 4, in which a
  frame of the registers was read with one place other than the stored all-zero frame, and after no other; in
  runs 2 and 3, where no frame was ever other, after none.
- The counter's largest step 3,468,406 to 3,480,839: under 2^24, as section 59 reckoned from the four.

### Where section 59 was wrong beforehand

Section 59 said: "if in run 1 the partner in `0x00001820` turns with the write, runs 2 and 3 are likely to stop
at their first write" — because a place that follows would lie in the frames reading C reads, and reading C
would not be what was sent. The partner did turn in run 1, and runs 2 and 3 did stop at their first write. **But
not by that way**: in each, the other places of the cell in the two frames of reading C are as they were, and
the one bit not as sent is the place written. What that reasoning did not weigh is the outcome section 49 lists
as 5 and its note of general knowledge names — a place that does not keep a write. I reported the expectation to
the owner in section 59's form before runs 2 and 3; the runs were made on it, and what they show is another
thing than expected. Nothing in the programs rested on the expectation.

### What it does not show

As `RESULT.md` lists: why; whether the write to an inverted place was taken and lost, or never taken; what the
design read after it; when the other place of cell 4 turned; the second frame of a stream; any place but these
four — in particular the place of cell 0 that reads as it is (`0x00001823`/40/15) was not written.

### Tests and what was run on the host

- `tests/test_board_evidence.py`, one test more: the chain assessed again from the raw words against the sets
  and the image kept with the runs — complete with the owner's word for both stops, as `chain.json` has it;
  halted at run 2 without a word; halted at run 3 with the word for run 2 alone — and what each run set down, the writes, the
  design's log, the counter under the bound, bit 5 record by record, the status.
- `tests/test_evidence_audit.py` and `tests/test_status_seen.py`: the counts moved with each run stored, in the
  commit that stored it — now 320 runs, 314 with a result of their own; 271 PASS and 47 FAIL as stored, 272 and
  46 as judged now; runs 1 and 4 in the list of runs in which bit 5 shows.
- No program was changed, so the mutant tool was not run.
- A whole suite begun on `4391959` at 18:06:06Z was stopped by hand a minute and a half later, when the owner
  named the next runs: nothing heavy runs here while the board is used. A second, begun at 19:41:41Z on the tree
  with this section, was stopped the same way a minute later, when the owner's word past run 3 came and the
  tree had to change. **The whole suite** was run once, after S4.4d, on the tree with both parts: section 62.

### For the owner

1. **S4.4d** is a word of its own (section 50, point 16). By section 49 it is made for the places whose run of
   S4.4c went through: **runs 1 and 4**, the first alone. Runs 2 and 3 of S4.4d are never made; the chain of
   S4.4d holds that itself. *(Asked and answered the same day: section 62.)*
2. **The place of cell 0 that reads as it is** was not among the four. Whether it is asked before S4.4e — a
   fifth place needs the lists' rule widened, tests and mutants — or left to S4.4e, which writes every place, is
   the owner's to say. My recommendation: leave it to S4.4e.
3. **For S4.4e** (outlined only, section 49): what the prober holds after a write to an inverted place cannot be
   "reading C is what was sent" if these two speak for the others. That is to be settled in its proposal;
   section 60's open point on the second frame of a stream belongs there too.
4. The commits of the runs and this one are not pushed.

## 62. S4.4d on the board: what was written moves on with a shift as a bit shifted in does (2026-12-11)

The owner, 2026-12-11, asked after S4.4c was read whether S4.4d goes on the board now, with what would be sent
said — run 1 alone, stored, committed and read; then run 4 if run 1 neither stops nor halts the chain; no run
for the places of runs 2 and 3: "runs 1 and 4 now". That is the word for part d (section 50, point 16).

### What was done

- **The check before** (19:44:56Z, `evidence/s4_4d_17A6/precheck_console.log`): the prompt, the U-Boot of
  2026-08-01, the status `a802000b` before any reset — the board switched off and on by hand after run 3 of
  S4.4c — `s2a.bit` on the card with its size, one reset, the model line, the status `a802000a` after it.
- **Run 1** (`--part d --dir evidence/s4_4d_17A6 --c evidence/s4_4c_17A6 --c-past run02 --c-past run03 --go
  --runs 1`), 19:45:01Z to 19:47:32Z: return 0, PASS. Stored as it came and committed (`d3b3490`) before
  anything of its verdict was read; then read.
- **Run 4** (`--runs 4`), 19:50:11Z to 19:52:42Z: return 0, PASS; **the chain is complete**. Committed
  (`f800104`), then read.
- Before each commit only the chain's lines, the run script's three lines and the counts of fault words in the
  console logs were read. No reply showed an exception or a restart; nothing halted; nothing was run again; no
  piece of a result was asked for twice. Nothing else was sent to the board.

### What the runs say

`evidence/s4_4d_17A6/RESULT.md` has it in full.

| run | the place | written | after one shift of zero | after 32 more |
|---|---|---|---|---|
| 1 | `0x00001821`/40/15, cell 4, as it is | the design read register 0, output 4 turned; the frames other at the place and at the cell's other place | **the design read output 5 turned and no other; the frames other at the two places of cell 5 and at no place of cell 4** | all as the base |
| 4 | `0x00001821`/40/0, cell 31, the only place | the design read register 0, output 31 turned; the frames other at the place alone | **no output read one; no frame other than the base** | all as the base |

- **The state after the write is S4.4c's**, in both runs: the same output, the same bits of the frames. Two
  runs of each place now say the same of the write.
- **One shift moves what was written to the next stage of the register** — where the map has two places for
  that output, both show it — and takes it from the stage written. From output 31, the register's last, it goes
  nowhere the run reads.
- **32 more shifts of zero bring everything to the base**: the judge holds that, and it held.
- **Bit 5 as said (section 50, point 4)**: after the seven records in which a frame of the registers was read
  with one place other than the stored all-zero frame — in run 1 the state after the shift among them, at other
  places than the state before — and after no other.
- The counter's largest step 3,475,428 and 3,482,176, under 2^24. The shifts counted by the design: 32, 32, 33
  and 65 at the four states' frames, as planned.

**With S4.4c, for the places asked**: a place that reads as it is holds what the design reads at that output
and what the next stage takes at a shift; a write to it is taken and behaves from then on as a bit of the
register's own. An inverted place follows — the place that reads as it is, and after a shift the output's new
content — and did not keep a write of its own. Section 49's note of general knowledge had named both as things
that might be so; the runs are as that note would have them, for four places of one register, and establish no
mechanism.

### What it does not show

As `RESULT.md` lists: why; where the bit written to cell 31 went; anything of an inverted place under a shift;
the second frame of a stream; any place but these two; any shift count but one and then 32.

### Tests and what was run on the host

- `tests/test_board_evidence.py`, one test more (two with section 61's): the chain of S4.4d assessed again from
  the raw words against the sets and the image kept with the runs and against the stored chain of S4.4c —
  complete with two runs, none made for the places of runs 2 and 3, with the owner's word past S4.4c's stops
  and without — and what each state set down, the one write, the design's log and its count of shifts, the
  counter under the bound, bit 5 record by record, the status.
- `tests/test_evidence_audit.py` and `tests/test_status_seen.py`: the counts moved with each run stored, in the
  commit that stored it — now 322 runs, 316 with a result of their own; 273 PASS and 47 FAIL as stored, 274 and
  46 as judged now; both runs in the list of runs in which bit 5 shows.
- No program was changed, so the mutant tool was not run.
- **The whole suite**, once, on `f800104` with both results, both listings of the status, both tests and
  section 61: 19:57:18Z to 20:26:57Z, 2,074 tests, OK (2 skipped). **This section and the README's lines for S4.4d were written
  after it**: no test reads the plan, the README or a `RESULT.md` of these two directories (looked for, not
  assumed), and no test file or program changed after the suite. No board after 19:52:42Z.

### Where S4.4 stands, and what is the owner's to say

- **Done on the board**: a, the pass (section 57); b, the four (section 58); c, four places of the shift
  registers written (section 61); d, the two of them that took the write, shifted (this section).
- **S4.4e is outlined only** (section 49: every place of the shift registers, from the write side). Its
  proposal has these to settle before anything is built: what the prober holds after a write to an inverted
  place, where "reading C is what was sent" stops the run — the stored all-zero frames have 128 inverted places
  (section 59), and in the image as it is each would end a run and want the board switched off and on, if the
  two asked speak for the rest; whether the second frame of a stream is written (section 60); the place of
  cell 0 that reads as it is, which no run has written; and a register other than register 0. A change to the
  image is the owner's to hear first (section 50, point 11).
- **S4.4f** (`s2b`) waits for e, as the owner said on 2026-12-09.
- Seven commits of runs and this one are not pushed.

## 63. S4.4e — every place of the shift registers, from the write side (proposal, 2026-12-12)

The owner's word of 2026-12-11: the next session writes the proposal of S4.4e. This section is that proposal, and
it is all that word covers. **Nothing of it is built, the image is not touched, and nothing goes on the board
before the owner has decided the points at its end and has given his word for that step.**

Of section 62's last line: the eight commits were pushed on 2026-12-11, on the owner's word; `dfde491` is
`origin/main`.

Every statement about the prober is checked against the source at `dfde491` (`prober/sm.h`, stage 10;
`prober/sm_core.c`, `wblock_bad`, `w_flip_ok`, `write_bounds`, `write_op`); the image is section 17's,
`413c28e3…6189`. Every statement about a place is checked against what S2.4 stored
(`evidence/s2_4b_17A6_2026-11-23/srl_map.json`), every one about an address and the address after it against the
census, every one about what a place did under a write against sections 61 and 62 and their `RESULT.md`. **The
counts of places below were worked out in a scratch pass over the stored map that is no part of the tree**; point
17 is about putting them on file. The numbers of a run are S4.3's and S4.4c's, to be confirmed when the lists are
made.

### What c and d leave for it

Section 49 outlined S4.4e in one paragraph — the 256 places, each written and written back with the design read
between, S4.3's shape — and left open "what the prober is to hold after each write". What is known now, for four
places of register 0:

- **A place that reads as it is** (cell 4, cell 31): the write is taken and kept; the design reads that output
  turned and no other; a second write turns it back; after a shift what was written stands at the next output.
  The inverted place of cell 4, in the frame before, was read turned with it.
- **An inverted place** (cell 4's, and the one of cell 0 that read otherwise before any shift): the transfer ends
  clean, and reading C is reading B in every bit. The image stops there (`0xb42`), and the board is switched off
  and on by hand.

And what the image does at reading C, which is what decides the shape of this part: `write_op` reads the frame
written and the frame at the address after it, and ends the run if **any word of either** is other than what was
sent (`prober/sm_core.c`, the loop before `C_W_NOT_AS_SENT`). The frame *before* the one written is not read
there.

### The 256 places, by what the image as it is would do with them

A run of S4.3's shape is one word of one frame. By the stored map that is eight runs of 32 places:

| frame | word | the places | registers | of them: another place of the cell lies in a frame reading C reads | the address after |
|---|---|---|---|---|---|
| `0x00001821` | 40 | 32, as they are | 0, 1 | 6 — cells 7, 15, 23, 39, 47, 55: their inverted place is in `0x00001822` | `0x00001822` |
| `0x00001821` | 41 | 32, as they are | 2, 3 | 6 — cells 71, 79, 87, 103, 111, 119: the same | `0x00001822` |
| `0x00001823` | 40 | 32, as they are | 0, 1 | none | `0x00001880` |
| `0x00001823` | 41 | 32, as they are | 2, 3 | none | `0x00001880` |
| `0x00001820` | 40 | 32, inverted | 0, 1 | 24: the cell's place that reads as it is, in `0x00001821` | `0x00001821` |
| `0x00001820` | 41 | 32, inverted | 2, 3 | 24: the same | `0x00001821` |
| `0x00001822` | 40 | 32, inverted — 30 cells, cells 0 and 32 twice | 0, 1 | 26: the place that reads as it is, in `0x00001823`; and for the four places of cells 0 and 32 the cell's other inverted place, in the frame itself | `0x00001823` |
| `0x00001822` | 41 | 32, inverted — 30 cells, cells 64 and 96 twice | 2, 3 | 26, and the four places of cells 64 and 96: the same | `0x00001823` |

The four cells with one place only (31, 63, 95, 127) are in `0x00001821`, two in each word. The place of cell 0
that reads as it is (`0x00001823`, word 40, bit 15), which section 61 left unwritten, is in the third row.

So the 256 fall into three kinds:

1. **116 places that read as they are and have no other place of their cell in the two frames of reading C**
   (26, 26, 32, 32). Runs 1 and 4 of S4.4c were of this kind and went through. The image as it is can write them.
2. **12 places that read as they are whose inverted place lies in the frame after** — the second frame of the
   stream and of reading C. If that place follows the write as cell 4's did, and has done so by reading C, reading
   C is not what was sent and the image stops: section 59's way, which no run has met yet. **An inference from
   one cell; no board has asked.**
3. **128 inverted places.** If the two that were asked speak for the rest, each ends its run at the first write
   and wants the board switched off and on.

The image as it is cannot go through kinds 2 and 3. That is the question this proposal turns on.

### What is proposed: two rounds

- **Round 1 — the image as it is: the 116.** Four runs, in two parts as S4.3 had (the registers all zero, then
  all one). Nothing of the prober changes. It is needed whatever is decided of the rest.
- **Round 2 — the image changed in one thing: the 12 and the 128.** At reading C, bits that the run's own block
  names for that write are set down and not held; every other bit is held as today. Built after round 1 is read.

*The other ways:* (a) the image changed first and all eight runs made with it — one build and one review, but the
first board answer waits for the image, and 116 places that need nothing new are written with an image that is
new; (b) the image never changed — S4.4e ends at the 116, the inverted places stay at the two of S4.4c, the
twelve are never written. I advise the two rounds, and round 2 made: it is the only way the outline's "every
place" is reached, it turns "two inverted places did not keep a write" into a statement about 128, and a prober
that can go past a bit that does not hold what was sent is likely to be wanted in S5 as well. The cost is at the
end.

### Round 1: a run

Under `s2a`, loaded anew. S4.3's shape with S4.4c's base. Three states:

- *State 0, the base.* 32 shifts of the part's value (zero in part 1). The readings: the RAM, as loaded, held;
  **the registers' outputs at all 32 addresses, held to the part's value** — if they do not read so, the run ends
  before anything is written; the count, held. The frames. The readings.
- *State 1, the places.* For each place of the run but the last, in turn: **`MARK_WRITE`, the place flipped**; the
  readings, the registers' outputs **recorded**; **`MARK_WRITE`, the same place flipped again**; the readings,
  recorded. Then the last place: the flip; the readings; **the frames, read while it is turned over**; the
  readings.
- *State 2, after.* The readings. The flip back. The readings. The frames. The readings.

A write is what stage 10 makes of a mark, unchanged: readings A and B alike, the gates, the stream from reading B
with the one flip, the guard and the bounds, the transfer, reading C held to what was sent in every bit, STAT.

**The four runs**, by a rule fixed here and worked out by the lists' program from the stored map and the census —
no address, word or bit in a program:

- the frames in which the map has places that read as they are, in the order of their addresses; in a frame, the
  words, the lower first; in a word, the places in the order of their cells' numbers;
- **a place is left out of round 1 if its cell has another place in the frame written or in the frame at the
  address after it.**

| run | frame | word | places | left out | writes | the frames of a state |
|---|---|---|---|---|---|---|
| 0 | `0x00001821` | 40 | 26 | cells 7, 15, 23, 39, 47, 55 | 52 | the two columns S4.4c read, 72 |
| 1 | `0x00001821` | 41 | 26 | cells 71, 79, 87, 103, 111, 119 | 52 | 72 |
| 2 | `0x00001823` | 40 | 32 | none | 64 | those and the column after, 108 — as S4.3 at `0x00401223` |
| 3 | `0x00001823` | 41 | 32 | none | 64 | 108 |

232 writes a part. The block of a run: one address, one place (the frame, the word, a mask of the bits written),
the flips twice each — S4.3's block with fewer bits in the mask where places are left out.

**Runs 2 and 3 are the first writes whose second frame is no frame of the registers**: `0x00001880`, the first of
the next column, all zero under `s2a` in every stored read. S4.3 made 256 writes of that kind at the RAM's column
(`0x00401223`, with `0x00401280` after it), and the pass of S4.4a read all of block type 0 round one.

**Size.** A run of S4.3 with 64 writes and 108 frames a state was 238,582 words of the 262,144 the result's area
holds. What this adds is the 32 shifts of the base in the log, about two words an entry by the stored runs'
headers (scratch). If the lists, when made, say a run at `0x00001823` does not fit, it is cut into two of 16
places.

### Two parts

| part | the base | each place | what it can see that the other cannot |
|---|---|---|---|
| 1 | 32 zeros shifted in | from 0 to 1 and back | a write that sets another output |
| 2 | 32 ones shifted in | from 1 to 0 and back | a write that clears another output |

The cut is S4.3's (section 31). The frames of the base in part 2 are on file as those of part 1 are: the eight
runs of S2.4, part 1, read every frame with the registers all one between their two all-zero states, and bit 5
was quiet after the reads that deliver the registers' four frames so (section 49). Part 2 is the same programs
given the other value; it costs the board half an hour.

### What is said beforehand, and what the judge does with it

For every place of round 1, in both parts:

1. the write is taken and kept: reading C is what was sent (the image holds this);
2. while the place is turned over, the design reads **that output turned and no other** of the 128;
3. after the second write, every output reads the part's value again;
4. the frames read with the run's last place turned over are other than the base **at that place and at the
   other places of its cell, and nowhere else**; the frames of state 2 are the base.

1 is held by the prober. 3, at the end of the run, and the frames of state 2 are held by the judge. **2, 4 and 3
place by place are compared by the judge with what the run recorded**, each output that read otherwise named as
seen from the place (S4.4c's words: the output itself, the next, the one before, another, another register's).
**A run in which a place is not as said passes, says so (`places_as_said`), lists the places, and halts the
chain** until the owner has seen it — as a run in which bit 5 is not as said does.

*The other way:* the prober holds the registers' outputs after every write, as S4.3 held the RAM's (`A_EXPECT`).
A place that is not as said then ends the run with the place standing turned and the board to be switched off
and on, and the places after it in the run are not asked. I advise recorded: what the prober holds of the
configuration side is the same either way, and a place that answers otherwise is what the part is looking for.

Held by the judge besides, as S4.4c's holds it: the lists and the block are the step's own; every frame of state
0 is the stored frame of its address for the part's value; at each first write the bit at the place in reading B
is the base's; the RAM as loaded at every reading; the count of shifts, and no write of the RAM; only the part's
value shifted in; the counter going on under a bound; the five registers; the edges of INIT.

**The counter's bound** is to be reckoned when the lists are made and written with its ground: between two
readings of the counter stand at most the frames of a state, 108 in runs 2 and 3; the four's largest step with
72 frames was 3,475,797 (section 58), so some 5.2 million is to be expected against 2^24 — to be held against
what S4.3's stored runs at the column's edge show before a bound is written.

### Bit 5

Section 50's rule, point 4, unchanged: from what each record delivered, frame by frame, by the number of places
at which the frame is other than the stored frame of its address for the part's base — none, quiet; one to
three, raised; four or more, nothing said. In a run of round 1 that means: raised after reading C of each first
write and readings A and B of each second, after the reads of state 1 that take in a frame with a place of the
last cell turned, and after no other record.

**The address of the second frame** (section 60, the first review's third point): where bit 5 is said of
readings A, B and C, S4.4c's judge takes the second frame to be at the address one above the first. In runs 2
and 3 it is not: `0x00001880` follows `0x00001823`. The judge of S4.4e takes the address from the census, as the
first round's judge takes it from the plan, and a test holds it at the column's edge.

### The chain, and the document

- **The chain**: the four runs of a part in the order of the table, run 0 alone, stored, committed and read
  before the next; no run twice. It halts — with the owner's word (`--past`) as the way on, as in S4.4c's chain —
  at a run that passes with a place not as said, with bit 5 not as said, or with a new bit of the status, and at
  a stop at reading C with nothing else wrong, which in round 1 would be a place of kind 1 that did not keep its
  write: a finding, FAIL with the one line, and the board switched off and on. Anything else halts it for good.
- **The document**: when a part's chain is complete, the tables of its runs closed into one — for each place
  whether it sets its output, with the run and the records that say so — with a schema of its own, as S4.3's
  `write_map.json` has. It names for each place of the map that was not written why not, so that after round 1
  it says 116 written and 140 not, and after round 2 holds all 256.

### Round 2: the one change to the image

**What changes.** In `write_op`, after reading C: today any bit of the two frames that is other than what was
sent ends the run. Proposed: **an entry of the write list may name up to three bits of the two frames** — each
the first or the second frame, a word, a bit — **at which reading C is set down and not held. Every other bit of
both frames is held as today**, and an entry that names none is held in every bit, as today.

- The names are the host's, in the write block, and the image holds them to bounds of its own before anything of
  the device is looked at, as it holds a flip to the block's places: at most three a write; each in a word and
  under a mask that the block lists for the run, of which there are at most eight.
- **A block of the form every set so far has is taken exactly as today.** The block that carries names is a
  second form with its own mark. The sets of the stages before stay word for word what they are; only the image
  is another.
- **Nothing else of a write changes**: readings A and B and their comparison; the gates; the stream — the two
  frames of reading B, the first with one flip of one bit at a place of the block, **the second as read**; the
  guard and the bounds; the transfer; STAT. Reading C is stored whole, as it is today; the prober adds no word
  about the named bits — the judge reads them from the raw words.
- The stop `0xb42` stays, and means what it meant: a bit that no one named is not what was sent.

**What the host names**, by a rule from the stored map — the tightest that lets the write go through:

- of a place that reads as it is: every other place of its cell that lies in the frame written or the frame
  after — one bit for each of the twelve, none for the 116;
- of an inverted place: the place itself, and every other place of its cell in those two frames — up to three
  (cell 0's: itself, the cell's other inverted place beside it, and the place that reads as it is in the frame
  after).

So a write to one cell that turned a place of *another* cell in the two frames still ends the run. *The other
way:* one mask for the run — every place of the run's word and of the frame after; simpler in the image, and
wider than any write needs. I advise the names by entry.

**The new image shown to be the old where nothing new is asked** — as S3.0 and S4.0 did for theirs (section 19):
one run of a stored set made again with the new image, **`s4_4c1`**, whose block is of the old form; it must
pass and set down what the stored run of 2026-12-11 set down — the output the design read, the bits of the
frames other than the base, bit 5 after the same records. Stored in a directory of its own. That an old-form
block still stops at a bit not as sent is held on the twin, not on the board: on the board it would be a stop
and a switching off and on for something c's runs 2 and 3 already showed.

**The runs of round 2**, part 1 (the registers all zero):

| runs | what | places | writes |
|---|---|---|---|
| 2 | the twelve: `0x00001821`, word 40 and word 41, the six places of each that round 1 left out | 12 | 24 |
| 4 | the inverted places: `0x00001820` and `0x00001822`, a word a run | 128 | 256 |

The shape is round 1's. **An inverted place is flipped twice as every place is.** If it does not keep the first
write, the second is not a write back but a second asking of the same thing: the stream is built from a reading
B that has the place as it was, and flips it again. If it does keep the first, the second turns it back. Either
way the run ends at the base or the judge says what stayed.

**Said beforehand for round 2**, each compared by the judge and none held by the prober:

- *the twelve*: as the 116 — and reading C has the cell's inverted place in the frame after turned as well, at
  both writes: other than sent in that one bit;
- *an inverted place*: at both writes reading C is reading B in every bit — other than sent in the place and
  nowhere else; the design reads the base throughout.

A place that is not as said is listed, and the chain halts for the owner as in round 1. Bit 5 by the same rule;
it asks nothing of what a write did.

**Whether round 2 has a part with the registers all one** is decided when its part 1 is read.

### Not proposed

- **Whether the second frame of a stream is written.** S4.4c and S4.4d added nothing to it: every second frame
  was sent as read, and where a place of it then read otherwise (which the twelve may show) the place follows
  its output whether or not the frame was written. To ask it, a stream would have to carry a second frame that
  is not the frame read — a flip in the second frame, at a place known to take a write as a first frame. That
  is section 3 relaxed and a second change to what the image may send. The method does not need the answer. I
  advise against it here; if the owner wants it, it is a part of its own after e.
- **The registers' four frames read after every write.** A place's other place in the frame *before* is not
  read at the write; the frames are read with one place of a run turned over, as in S4.3. To read the four
  frames after every write each place would be a state of its own with a list of two reads, and no state would
  read the columns round them. S2.4 has both places of an output following it from the read side; I advise the
  shape of S4.3.
- **A shift after a write** at more places than S4.4d's two; the frames written as loaded, without the shifts
  first; flip-flops; `s2b` (S4.4f waits, as the owner said).

### What has to be built, and in what order

1. **Round 1**: the lists (`host/s4_4e_states.py`: the rule above, both parts, on the functions of
   `host/s4_4c_states.py` and `host/s4_3_states.py`); the stored frames for the registers all one, taken as
   section 59 took those for all zero; the judge (`host/s4_4e_judge.py`, on the judge of the stage and the
   functions of S4.4c's); the chain; the table and its schema; eight sets in the run script; the twin as it is
   (`SM_SRLW` has what a place of kind 1 does); tests; mutants; the rehearsal on the twin; the "as built"
   section; the review; the tool; the board on a word for each part.
2. **Round 1 is read. If it shows something that changes round 2, a section says so before anything of round 2
   is built.**
3. **Round 2**: the image (`prober/sm.h`, `prober/sm_core.c`) and the twin; the block's second form in the
   lists; the stage's judge (`host/s4_judge.py`), which today takes any bit of reading C not as sent for the
   run's end; first of all, every place where a stored run is taken again against what the build makes now
   (the lesson of S3.0); six sets and the set made again; tests; mutants; "as built"; the review; the tool; the
   board.

### What it costs

- **Round 1, host**: of the size of S4.3's and of c and d's. The mutants: the new ones, and the other 244 of
  `host/s1a_run.py` — by the last batch (534 in six and a half hours here with eight jobs) some six to seven
  hours. An estimate; said again when the list is known.
- **Round 1, board**: four runs a part, about seven minutes each by S4.3's — half an hour a part.
- **Round 2, host**: the first change to the image since S4.0. **Every mutant of each file changed** (section
  28) is 488 of the prober (472 and 16), 145 of the stage's judge, 244 of the run script, 75 of
  `host/s4_1_states.py` if the block's second form is made there, and by section 18's rule the 16 of
  `host/packets.py`: **968 older ones, and the new.** By the last batch's rate more than half a day here with
  eight jobs; the prober's were last judged with section 18's 832, on 2026-12-05, and what they cost with the
  tests there are now is not known. Every place that names the image's hash moves.
- **Round 2, board**: the set made again, three minutes; six runs, some forty minutes; and the owner's hand
  for the power after any stop.

### For the owner

1. **Two rounds**: the 116 with the image as it is; then the image changed in one thing, for the 12 and the
   128. *The other ways:* the image first and all eight runs with it; or the image never changed, and S4.4e
   ends at the 116.
2. **Round 2 is made** — the image changes. This is point 11 of section 50, put here before anything is done.
   I advise yes. If the owner says no, points 9 to 13 fall away, and of the inverted places and the twelve
   S4.4e says only what S4.4c said.
3. **Round 1's runs**: four, S4.3's shape with S4.4c's base; 26, 26, 32 and 32 places; a place is left out by
   the rule above and not by a list.
4. **Two parts**: the registers all zero and all one, as S4.3 had the RAM. *The other way:* all zero only.
5. **The registers' outputs after a write are recorded and compared by the judge with what is said
   beforehand**; a place not as said passes, is listed, and halts the chain for the owner. *The other way:*
   held by the prober, a place not as said ending the run.
6. **What is said beforehand** for round 1: the four statements above.
7. **Bit 5** by section 50's rule, the base being the part's stored frames; **the address of the second frame
   from the census**.
8. **The chain** as above, with `--past`; **the document** with a schema of its own, naming for each place not
   written why not.
9. **The change to the image**: at reading C, bits the block names for that write are set down and not held;
   everything else of a write as it is; a block of the old form taken as today.
10. **What is named**: by entry, the places of the written cell in the two frames — the place itself only
    where it is inverted. *The other way:* one mask for the run.
11. **The new image shown to be the old**: `s4_4c1` made again and held to the stored run; the old-form stop
    on the twin only.
12. **Round 2's runs**: two for the twelve, four for the inverted places; an inverted place flipped twice;
    what is said beforehand as above. A part with the registers all one: decided when part 1 is read.
13. **Round 2 is built after round 1 is read**, on this section's word if nothing in round 1 changes it; its
    "as built" section and its review come before any board, as always.
14. **Whether the second frame of a stream is written: not asked here.** *The other way:* a part of its own
    after e, with section 3 relaxed for one flip in a second frame.
15. **The place of cell 0 that reads as it is** is written in run 2 of round 1 with the other 31 of its word;
    it gets no run of its own.
16. **Mutants**: the new ones and every mutant of each file changed, by the tool before the board; not the
    complete set. Where the tool runs, and its cost, is put to the owner when each round's list is known.
    **An external review of each "as built" commit**, the owner's to ask for.
17. **The scratch counts of this section** — the eight rows, the three kinds, the twelve — **go on file as a
    script and its record** with round 1's build, as section 49's did; the lists' program, when made, prints
    the same from the same map, and a test holds them.
18. **Words for the board**, one each: round 1, part 1 (run 0 alone, committed and read, then runs 1 to 3);
    round 1, part 2; the set made again with the new image; round 2 (its first run alone). **No grading**:
    S4.4e writes no bit that S2 did not locate. **S4.4f** is decided when e is in.

If this is agreed, round 1 is built in the order above and its "as built" section is what the owner sees next.

## 64. Decisions on S4.4e (owner, 2026-12-12)

The owner read section 63 the same day: **all eighteen points as recommended**, and `389ea59` pushed on his word
(`origin/main` is that commit). So:

1. **Two rounds**: the 116 with the image as it is; then the image changed in one thing, for the 12 and the 128.
2. **Round 2 is made: the image changes** (section 50, point 11, heard first and agreed).
3. **Round 1's runs**: four, S4.3's shape with S4.4c's base; 26, 26, 32 and 32 places; a place left out by the
   rule of section 63.
4. **Two parts**: the registers all zero, and all one.
5. **The registers' outputs after a write are recorded and compared by the judge with what is said beforehand**;
   a place not as said passes, is listed, and halts the chain for the owner.
6. **What is said beforehand** for round 1: the four statements of section 63.
7. **Bit 5** by section 50's rule, the base being the part's stored frames; the address of the second frame from
   the census.
8. **The chain** with `--past`; **the document** with a schema of its own, naming for each place not written why
   not.
9. **The change to the image**: at reading C, bits the block names for that write are set down and not held;
   everything else of a write as it is; a block of the old form taken as today.
10. **What is named**: by entry, the places of the written cell in the two frames — the place itself only where
    it is inverted.
11. **The new image shown to be the old**: `s4_4c1` made again and held to the stored run; the old-form stop on
    the twin only.
12. **Round 2's runs**: two for the twelve, four for the inverted places; an inverted place flipped twice. A part
    with the registers all one is decided when part 1 is read.
13. **Round 2 is built after round 1 is read**; its "as built" section and its review come before any board.
14. **Whether the second frame of a stream is written is not asked in S4.4e.**
15. **The place of cell 0 that reads as it is** is written in run 2 of round 1.
16. **Mutants**: the new ones and every mutant of each file changed, by the tool before the board; where it runs
    is put to the owner when each round's list is known. An external review of each "as built" commit is the
    owner's to ask for.
17. **The scratch counts of section 63 go on file as a script and its record** with round 1's build.
18. **A word for the board for each**: round 1, part 1 (run 0 alone, committed and read, then runs 1 to 3); round
    1, part 2; the set made again with the new image; round 2. No grading. S4.4f is decided when e is in.

**No word for the board has been given.** The host side of round 1 is built next.

### The owner's question: where could the second frame still be told?

With point 14 agreed the owner asked where, after this, it could be told at all whether the second frame of a
stream is written. What was answered:

- **Not by any run that sends the second frame as read with the design at rest.** Such a run reads the same
  whether the frame is written or not. That is every run of S4 so far and every run of S4.4e in both rounds —
  the twelve too: a place that follows its output reads so either way.
- **By a part of its own with one flip in the second frame** (section 3 relaxed for that part, and the image
  allowing such a flip): a cell of the RAM in `0x00401221`, sent as the second frame of a stream at
  `0x00401220` whose first frame is as read. Cells of the RAM keep a write and the design reads them (S4.3: 256
  of 256), so either answer is clean — the design reads that cell turned, or reading C has the second frame as
  reading B had it and the design reads nothing. The second answer leaves a bit of reading C not as sent, which
  round 2's change lets a block name. **So the cheap moment is the image of round 2**: one build, the prober's
  mutants judged once. After that it is a change to the image of its own.
- **In S5, if S5 wants more than one changed frame in a stream**; it would have to be answered there first. If
  S5 keeps to one changed frame a stream, nothing needs it.
- **Indirectly**, with nothing sent otherwise than read: the address register read between the transfer and
  reading C says how far the device's address went on. That is a change to the image as well, and it tells of
  the address and not of the data. Not advised.
- **What is to be expected**: section 2 has it as general knowledge of the family that the last frame sent
  stays in a buffer and is not written. No program leans on it, and no run here has asked.

Nothing is decided by the question. If the owner wants the part, the time to say so is before round 2 is built.

## 65. S4.4e, round 1, as built (2026-12-12; host side, nothing on a board yet)

Section 63 is the proposal and section 64 the owner's decisions. This section says what was built for round 1 —
the 116 places the image as it is can go through, each turned over by a write and back by a second, in two parts
— what a rehearsal on the twin showed, where the programs differ from section 63, and what they do not hold.
**Nothing of S4.4e has been run on a board, and the image is not changed.** What is said of a run below is of the
twin, a program written here; what a write to such a place does on the twin is whatever the twin was told to do,
and is no claim about the device. A review of the tree as it stood before this section was written is set down
below; the mutant tool has not judged it.

### The runs

The lists' program prints the eight runs from the stored map and the census (`python3 host/s4_4e_states.py`); the
numbers below are its numbers. The rule is section 63's, worked out from
`evidence/s2_4b_17A6_2026-11-23/srl_map.json` and the census and from nothing else:

| run | sets | frame | word | places | left out | the address after | writes | entries (accesses) | reads a state (frames) | records | words of result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | `s4_4ez0`, `s4_4eo0` | `0x00001821` | 40 | 26 (cells 4 to 63) | cells 7, 15, 23, 39, 47, 55 | `0x00001822` | 52 | 11,400 (11,343) | 24 (72) | 344 | 187,886 |
| 1 | `s4_4ez1`, `s4_4eo1` | `0x00001821` | 41 | 26 (cells 68 to 127) | cells 71, 79, 87, 103, 111, 119 | `0x00001822` | 52 | 11,400 (11,343) | 24 (72) | 344 | 187,886 |
| 2 | `s4_4ez2`, `s4_4eo2` | `0x00001823` | 40 | 32 (cells 0 to 59) | none | `0x00001880`, in the column after | 64 | 13,752 (13,683) | 34 (100) | 434 | 235,766 |
| 3 | `s4_4ez3`, `s4_4eo3` | `0x00001823` | 41 | 32 (cells 64 to 123) | none | `0x00001880`, in the column after | 64 | 13,752 (13,683) | 34 (100) | 434 | 235,766 |

- **116 places taken, 12 left out, 128 inverted**: section 63's three kinds, and the twelve cells it names. 232
  writes a part.
- **A run**: three states — the base, the places, after. 32 shifts of the part's value; then for each place a
  write, the readings, a second write, the readings; the frames are read with the last place turned over and
  again after it is turned back. The sets of readings of a run of n places are 2n + 6. The registers' outputs are
  held to the part's value before the first write (`A_EXPECT`: the run ends there, before anything is written,
  where they do not read so) and recorded and not held after it (`A_READ`).
- **The block** of a run: one address that may be written; one place — that address, the run's word, and a mask
  of the bits the run writes (26 bits in runs 0 and 1, all 32 in runs 2 and 3); each place's flip twice, in the
  rule's order. The run may write the design's two address registers and the shift registers' data register
  (`0x01101000`), as S4.4c's may. It writes no cell of the RAM through the design.
- **Every result fits**: the largest is 235,766 words of the 262,144 the result's area holds. No run is cut in
  two.
- **Eight sets**, each written whole by `tests/test_prober_image.py` with the others
  (`build/prober/expected_s4_4ez0.json` to `…z3.json`, `expected_s4_4eo0.json` to `…o3.json`).
- **The image is the one that ran S4.0 to S4.4d**: sha256 `413c28e3…6189`, 23,392 bytes. Nothing of the prober
  was changed.
- **The layouts** of the results (a header of 22,766 words in runs 0 and 1, of 27,446 in runs 2 and 3; records of
  480) are no other stage's: of the 98 sets the run script has, only the four of runs 0 and 1 share the one and
  the four of runs 2 and 3 the other. The judge of a set is told its part and its run by the set's name, not by
  the layout.

### What is new in the programs

- **`host/s4_4e_states.py`**: the rule and the runs it gives; the states; the list of accesses; the list of
  reads; the write list and the block; the plan. No address, word or bit is written in it. On the functions of
  `host/s4_4c_states.py`, `host/s4_1_states.py`, `host/s2_4_states.py`, `host/s2_3_states.py` and
  `host/s2_2_shares.py`, none of which is changed.
- **`host/s4_4e_judge.py`**: the judge of both parts, on the judge of the stage (`host/s4_judge.py`, not
  changed), with S4.4c's rule for bit 5 and its words for an output seen from a place (`host/s4_4c_judge.py`,
  not changed). One object of it for each set. What it holds and what it compares is below.
- **`host/s4_4e_table.py`** and **`schemas/srl_write_map_v1.schema.json`**: the tables of a part's runs closed
  into one, and the description written from it (point 8).
- **`host/s4_4e_chain.py`**: the chain of a part (point 8), on the functions of the chains of S2.2, S4.3 and
  S4.4c, none of which is changed.
- **`host/s1a_run.py`**: the eight sets in its table. The judge of each is given, beside what S4.3's judge is
  given, **every frame the eight stored runs of S2.4, part 1, have with the registers all zero and with the
  registers all one** (`evidence/s2_4_17A6_2026-11-23/run00` to `run07`): 3,864 frames each, from the raw words.
  Those runs read every frame in three states — all zero, all one, all zero again; `zero` is an address's frame
  in the first, which must be its frame in the last, and `one` its frame in the state between. A run that did
  not pass or is not of that part, a result that is not the board's, an address in two runs, a frame not read in
  exactly three states or not the same in the first and the last, is refused. The frames of `zero` are the ones
  S4.4c and S4.4d were held to; the two sets differ **in the 256 places of the map and in nothing else**, and in
  both every place reads what the map says a place over such an output reads. (Computed from the files; a test
  holds it.)
- **`prober/twin_hal.c`** (no part of the image): under `SM_BIT5=rule`, once anything was shifted, a frame with
  places of the registers raised bit 5 where one of its places read other than with every output zero. It now
  raises it where **some of those places, and not all**, read so: quiet with every output zero and with every
  output one, as the board read such frames (section 49). Without the change every read of part 2 on the twin
  raised the bit. It stays a model of the rule and no more. No mutant in the list is of the twin.
- **`tests/test_prober_image.py`**: writes the eight sets.

### What the judge holds, what it compares, and what it sets down

Held, beside what the stage's judge holds of every write (the stream made again from reading B and the write
list, A against B, C against what was sent, STAT):

1. **The lists and the block are the step's own** for this run of this part, made again from the design's
   record, the census and the stored maps; the word of what the run may write; the number of writes.
2. **The base.** Every frame the first state read is the stored frame of its address for the part's value; every
   reading of the registers' outputs before the first write is that value (the prober holds this too); at each
   place's first write the bit at the place, in reading B, is the part's value — the places of this round read
   their output as it is.
3. **The design, from the log alone**, as far as nothing is asked of it: the RAM as loaded at every reading; the
   count — 32 shifts and no write of the RAM; only the part's value shifted in, and no shift after a write; the
   counter going on, its step under 2^24.
4. **The run ends at the base**: the frames of the last state are the stored ones, and after the last write
   every output reads the part's value.
5. The five registers against what S3.0 and S4.0 read; the words the run was given; the edges of INIT.

**Compared with what section 63 says beforehand, and held by nothing** (point 5), place by place:

- in every set of readings between the place's two writes, the design read that output other than the part's
  value and no other of the 128 — each output that read otherwise named as seen from the place: the output
  itself, the next of the register, the one before, another output, another register's;
- in every set of readings after its second write, every output read the part's value;
- the bit at the place in reading B of the second write is the turned one;
- reading C of the first write is the stored frames but for the place, and reading C of the second the stored
  frames — both frames of it, the second at the address the census has after the one written;
- and of the run: the frames read with the last place turned over are other than the stored ones at that place
  and at the other places of its cell, and nowhere else.

The verdict has a line for each place (`table`) with what was read and what, if anything, is not as said, and
says of the run `places_asked`, `places_as_said`, `places_not_as_said` and `every_place_as_said`. **A run in
which a place is not as said passes.** A place is "asked" only where both its writes are whole and every set of
readings around them is complete.

**A stop at reading C** (`0xb42`) with nothing else wrong: FAIL with one line, the run says `a_named_outcome`,
and each bit in which reading C is not what was sent is named by the map — the place written, another place of
its cell, a place of another output, or no place of the map — with whether the place itself is as sent.

**Bit 5** (point 7): section 50's rule, the base being the part's stored frames. For every read of the list and
every reading A, B and C, each frame delivered is counted against the stored frame of its address. **The second
frame of readings A, B and C is taken at the address the census has after the one written** — `0x00001880` in
runs 2 and 3 — and a test holds it at the column's edge: a bit turned in the second frame of a reading A there
is counted against the stored frame of the census's address, and with no frame stored for that address nothing
is said of those records. A run in which bit 5 is not as said passes, and says so (`bit_5_as_said`).

Set down, whatever it is, and no problem: what every set of readings read of the registers; every bit of the
frames of a state that is other than the stored ones, named by the map; the largest step of the counter.

### The chain and the description

- **The chain** (`python3 host/s4_4e_chain.py --part zero --dir DIR [--go] [--past runNN ..]`): the runs of a
  part in the rule's order, `DIR/run00` to `run03`. The state of the chain is the stored runs and nothing else;
  each is judged again from its raw words before it is relied on, and held to the image, the design, the lists,
  the block and the word for COR1 it was made with as S4.3's chain holds a run. **Run 0 is made alone**, and no
  further run is started before it is committed as it stands. No run is made twice.
- **It halts for the owner** at a run that passes with a place not as said, or with the frames read with the
  last place turned over not as said; at a stop at reading C with nothing else wrong; at bit 5 not as said; at a
  bit of the status outside the error mask that no clean run has shown. The way on is `--past` with the run's
  directory, given every time from then on, and that directory committed. A word for a run that is not left to
  the owner is refused. **Anything else halts it for good.**
- **The description** (`DIR/srl_write_map.json`, schema `srl_write_map`, version 1), written when a part's chain
  is complete: an entry for each of the 256 places of S2.4's map, in one of four states — `as_said`;
  `not_as_said`, with what was not; `not_asked`, in a run's table where the run did not come to both its writes;
  `not_written`, with the reason: it reads its output inverted, or another place of its cell lies in the frame
  written or the frame after it. Each written place names its run, its two writes and their records. After a
  clean part it says 116 `as_said` and 140 `not_written` (128 and 12). Before it is written the tables must
  together be the round: no place in two tables, every line at a place the map has and of the cell and the kind
  the map has for it, every place in the table of the run the rule gives it, every place of the rule in a table.
  A chain that is looked at again and is no longer complete takes the file away.

### Where it differs from section 63

1. **Runs 2 and 3 read 100 frames a state, not 108.** Section 63 took S4.3's number at `0x00401223`. The column
   after the RAM's has 36 frames; the column after the registers' — `0x00001880` to `0x0000189b` — has 28 (the
   census). 72 and 28.
2. **The counter's bound** is 2^24, the bound S4.3's runs were held to, and its ground is written with it: the
   runs of S4.3 at the column's edge read 108 frames between two readings of the counter and their largest step
   on the board was 5,196,126 (`evidence/s4_3_part2_17A6/run07`); with 72 frames it was 3,482,763 at most. The
   100 frames of runs 2 and 3 lie between. A test holds the two numbers to the stored runs.
3. **How many runs a part has is the rule's**, not a number in the chain: the chain asks the rule over the
   stored map (four) and wants as many sets. The layouts of the results are written for four runs with their
   sizes, and a test holds them to the plans.
4. **The verdict's names**: section 63 has `places_as_said` for the word of the run; built, that is
   `every_place_as_said`, and `places_as_said` is how many.
5. **A stop at reading C in round 1** is taken as section 63 has it — a place that did not take or keep its
   write — and also where another bit of the two frames moved: the judge names every such bit and says whether
   the place itself is as sent. Both are the one named outcome.
6. **The twin's model of bit 5** was changed, as said above.

### What round 1 cannot show

- **Whether the other place of a cell turns with the place written**, but for the last place of a run. The
  other place lies in a frame reading C does not read (that is why the place is in round 1), and the frames are
  read only with the run's last place turned over. In runs 0 and 1 the last places are of cells 63 and 127,
  which have no other place; in runs 2 and 3 of cells 59 and 123, which have one. So of the 112 places with
  another place of their cell, round 1 sees the other place for two a part. S4.4c saw it for cell 4. The
  rehearsal's second row shows it: a twin whose places turn alone passes runs 0 and 1 with every place as said.
- Anything of the twelve and of the 128: round 2.
- Whether the second frame of a stream is written (point 14).
- The counter's step: the twin's counter does not go with time.

### The rehearsal: the board's own lists on the twin

`build/scratch_s4_4e/rehearsal.py` (scratch, not in the tree): the eight sets as the run script has them, run on
the twin behind the pretend console, with the census, both stored maps and the stored frames of both values; the
twin's frames are S2.2's, shifted to the part's value by the run itself; its registers read what the board's
read in S4.0. Each run stored and judged as a board's would be. Made five times over, the twin told a different
thing each time; the two parts came out alike in every row:

| what a write does on the twin | runs 0 and 1 | runs 2 and 3 |
|---|---|---|
| the output turns, every place of it with it (the twin as it was) | PASS, 26 of 26 as said | PASS, 32 of 32 as said |
| the place turns alone, the design reads its output turned | PASS, 26 of 26 as said | PASS, 32 of 32 places as said, **the frames with the last place turned over not as said** |
| the place turns alone, the design reads nothing | PASS, none of 26 as said | PASS, none of 32 as said; the frames not as said |
| the design reads the next output of the register turned | PASS, none of 26 as said | PASS, none of 32 as said |
| the place does not keep the write | stop at C, the first write | stop at C, the first write |

- Every result that went through has the planned length and the planned number of records; every stop is at the
  first write, `0xb42`, with the one line and nothing else, the bit named as "the place written".
- **The stored frames of both values are what the twin holds after 32 shifts of that value through the stored
  maps**: 216 frames of a run at `0x00001821` and 300 of a run at `0x00001823` are counted against them, and in
  the first row none differs outside the places said.
- **Bit 5 as said in all forty runs**, by the twin's model: in the first row after 79 records in runs 0 and 1
  (3 × 26 + 1: reading C of each first write, readings A and B of each second, the one read that takes in
  `0x00001821` with the last place turned over) and after 98 in runs 2 and 3 (3 × 32 + 2: the last cell's other
  place lies in another read of the list than the place itself). With the places turning alone, 97.
- A stored run takes 1.2 MB (runs 0 and 1) or 1.5 MB (runs 2 and 3); a board's run has its console log besides.

It shows that the lists, the judge, the chain's parts and the run script's entries fit together at the board's
sizes. It shows nothing of the device.

### The tests, and the mutants

- **`tests/test_s4_4e_host.py`**, 66 tests, on a made-up device with a map of its own shaped as the stored one
  is: two registers a word; the places that read as they are in two frames, the second the last of its column;
  the inverted ones in the frames before them; for three outputs of each register in the first of the two the
  inverted place lies in the frame after — the rule leaves those out. Its runs have 26, 26, 32 and 32 places, as
  the stored map's: the run script takes a result only where its header fits the stage's layout, and the layout
  is the real run's. What they hold: the rule on the stored map and on the made-up one, and what it refuses (7);
  the lists entry by entry in both parts (3); the eight sets against the plans, what the run script gives the
  judge, the judge's own command (3); the stored frames of both values (2); clean runs of both parts on the
  twin, and the twin told each other thing a write may do (7); a run of the other part, of another run, one that
  may write more, what is known missing or damaged (3); results tampered with after the run — a frame, a
  reading, the log, a header, a record, the status (20); through the run script (3); the chain (14); the table
  and the description against its schema (4).
- **331 mutants** of the new programs and of the run script's new lines, 3,881 in the list: 63 of the lists, 158
  of the judge and its layout, 32 of the table, 73 of the chain, 5 of the run script. Their nearest tests are
  the step's own file. The 244 older mutants of `host/s1a_run.py` still find their anchors.
- **My own screening, which is not the tool's verdict**: each mutant put into a scratch copy of the tree — a
  copy with nothing built in it — and the step's own test file run there, as the tool runs a mutant's nearest
  tests. A first pass over 330, against the test file as it then was (60 tests): 311 killed, **19 lived**, none
  kept a test from running. All 19 were tests that did not look, none a fault of a program: twelve of the judge
  (a record of a stored run that is no read of the list; the name of another place of the cell written; the
  shifts made when a state's frames are read; the lists of bits and of records cut at their length; reading B
  against reading A at the place; the second frame of reading C against the stored one; a stop at a write the
  run does not have; a first write that is not whole; a set of readings cut short; bit 5 after a record of
  which nothing is said), one of the table (the directory a line keeps), six of the chain (what a stored run
  must show of the block and the word for COR1; a run found wanting and not as said; the last run gone past on
  the owner's word; the two halves of the line said of a run; the image of the build asked before a run). Six
  tests were added and eleven made to look; the 19, and the one mutant added after the review below, were
  screened again against the file as it is: **20 killed**. The other 311 were not screened again after the test
  file changed; the tool's run is what judges all 331.
- **The whole suite** on this tree, 14:30:50Z to 15:05:38Z on 2026-12-12: 2,140 tests, OK (2 skipped) — the 2,074
  of section 62 and the 66 of this step. Before the six tests and the review's points were in it was 2,134, OK:
  no older test was touched by the new sets or by the twin's change.

### A review of the tree before this commit, and what was done with it

The owner had the working tree reviewed while it was being built (the review's text is the owner's; it read the
tree with 60 tests and 330 mutants, before the screening's survivors were dealt with). It found no fault that
passes a run that should fail, weakens a guard or breaks the closed-book rules, and ran the step's tests, the
tests of S4.4c and of the stage, the lists' command and the run script's dry run. Each of its points was checked
against the source, and all stand:

1. **`host/s4_4e_judge.py`: reading C was held to a stored frame without asking that the frame is whole.** The
   frames of a state are held to a stored frame only where it is a list of 101 words; the two frames of reading C
   only asked for a list. Two frames are compared over the shorter, so against a stored frame that is cut short
   reading C of a second write came out "the stored ones". The run fails all the same (state 0 has no frame to
   be held to), but the line of the place was wrong. Now asked; a test and a mutant.
2. **`host/s4_4e_table.py`: the closing said "116 were written" where 26 of them were not asked** — a part with
   a run that stopped at reading C and was gone past. It now says how many are in a run's table, how many of
   those were written and written back (as said, or not), and how many were not asked; the description's own
   line of what it holds says the same.
3. **`schemas/srl_write_map_v1.schema.json`**: the objects of an output read otherwise took further words, and a
   description with no run was valid. Both closed; the test of the schema refuses each.
4. **`README.md`**: the date of the status, the number of tests, and a section 65 named before it was written.
   Done with this commit.
5. `proposal.md` has not been brought forward since 2026-12-10. Not done here; the owner's to say.

### Point 17: the counts of section 63 on file

`evidence/s4_4e_places_2026-12-12/`: `places.py` and its record (`places.json`, `summary.txt`, `RESULT.md`). A
script and its record, as those of sections 43 to 45 and 50 — no tests, no mutants, read by its writer only. It
gives section 63's table from the stored map and the census, the cells by their places (120, 4 and 4), and the
three kinds (116, 12, 128); none of its numbers differs from section 63's. It ends by holding its own counts
against what `host/s4_4e_states.py` gives, which is what the runs rest on.

### What is the owner's

1. **The mutant tool** (point 16): the 331 new mutants and the other 244 of `host/s1a_run.py` — 575. Where it
   runs is the owner's to say.
2. **A further review** of this commit, if the owner wants one before the board: the one above read the tree
   before the six tests, the one mutant and the changes of its own points were in.
3. **A word for the board**: round 1, part 1 — run 0 alone, committed and read, then runs 1 to 3 (point 18). Not
   given.
4. **Pushes**: `c70f15a` (section 64) and this commit are local.

Round 2 is not begun (point 13).

## 66. The mutant tool on round 1 of S4.4e: 575 judged, 575 killed (2026-12-13)

**The owner, 2026-12-12**, on the three things section 65 left: the two commits are pushed (`c70f15a`,
`b5bf374`; origin is at `b5bf374`); the tool runs on this machine with eight jobs, and a copy of the run on a
Colab machine beside it — whichever ends first, the other is shut. Of a further review nothing was said, and no
word for the board is given.

- **What was judged** (section 63, point 16): the 331 mutants of this step, which the tool had not judged, and
  the other 244 of `host/s1a_run.py`, the one file with mutants that the step changed — 575 of the 3,881 in the
  list, on `b5bf374` with nothing changed or new in the tree.
- **On this machine**, eight jobs, 2026-12-12T16:28:12Z to 2026-12-13T00:40:50Z (8 h 13 min; I had told the
  owner three to four hours, then, from the run of section 60, six to seven): the unmutated tree 2,140 OK and
  the 26 sets of nearest tests pass; **575 killed, each by its nearest tests**; none survived, none broken, none
  stale; the eight copies restored and passing. `evidence/host_checks/mutants_2026-12-12_s4_4e.txt`.
- **On the Colab machine**, twelve jobs, begun 16:39:23Z and stopped at 00:43Z, the run here being over, as the
  owner had said: by then it had judged all 575, each killed, each line the same as the line of the record made
  here, and was restoring its copies. It wrote no closing lines, so it is no verdict of the tool, and it is
  stored as what it is (`evidence/host_checks/mutants_2026-12-12_s4_4e_colab_stopped.txt`). The machine is shut.
- The 311 mutants my own screening had not gone over again after the test file changed (section 65) are among
  those the tool killed.

What is left before the board is the owner's: a further review, if one is wanted, and the word for round 1,
part 1 — run 0 alone, committed and read, then runs 1 to 3 (point 18).

## 67. S4.4e, round 1, on the board: the 116 places take the write and set their own output, from both values (2026-12-13)

The owner, 2026-12-13, to the three things section 66 left: "it may be pushed" — `d4616de` is pushed
(`origin/main` is that commit); "is a further review needed?"; and "the device is on line; check it, it may go on
the board". That last was taken as the word for round 1, part 1 (section 64, point 18), and is set down as
taken: the sentence can also be read as a request to check whether the board may be used. After part 1 was
reported complete, with that reading said: "part 2 may go on the board".

### The question of a further review, and what was answered

Not needed before the board; kept for round 2. What changed after the review of section 65 is one check of the
judge (reading C held to a stored frame only where the frame is whole), the closing words of the table, the
schema, the README, and the tests: six added, eleven made to look, one mutant. Nothing that decides what the
board is sent was changed after it — the lists and the block (`host/s4_4e_states.py`), the eight sets of the run
script, and the image, which is the one that ran S4.0 to S4.4d with its guards. A fault of the judge can be
mended afterwards: a run is stored as it came before it is read, and is judged again from its raw words whenever
asked; and the judge as it is went through the tool's 575 mutants (section 66). A review is worth more at round
2, which changes the image and whose "as built" and review come before any board (point 13). The owner did not
ask for one.

### What was done

- **The check before part 1** (08:01:58Z, `evidence/s4_4e_round1_part1_17A6/precheck_console.log`): the prompt,
  the U-Boot of 2026-08-01, the status `a802000b`, `s2a.bit` on the card with its size, one reset, the model
  line, one SPL banner, the status `a802000a` after it. The adapter of the console follows any board; that it is
  this board's console is the prompt and the model line.
- **Part 1, run 0 alone** (`host/s4_4e_chain.py --part zero --dir evidence/s4_4e_round1_part1_17A6 --go
  --max-new 1`), 08:02:08Z to 08:08:13Z: return 0, PASS. Stored as it came and committed (`5e62c2f`) before
  anything of its verdict was read; then read.
- **Part 1, runs 1 to 3** (`--go`), 08:11:36Z to 08:32:38Z: return 0, each PASS, the chain complete. Committed
  as they came (`dd46a91`), then read, then reported.
- **The check before part 2** (08:36:43Z): as before, the status `50033004` before the reset — the board as
  part 1's last run left it.
- **Part 2, run 0 alone** (`--part one --dir evidence/s4_4e_round1_part2_17A6 --go --max-new 1`), 08:36:54Z to
  08:43:04Z: return 0, PASS; committed (`7d295f0`), then read.
- **Part 2, runs 1 to 3**, 08:45:58Z to 09:07:03Z: return 0, each PASS, the chain complete; committed
  (`733d80c`), then read.
- Before each of the four commits only the chain's lines, the run script's three lines of each run and the
  counts of fault words in the console logs were read; the two test files that count the stored runs were run
  (27 tests, OK each time). No run stopped, none was made twice, the board was not switched off, and nothing
  was left to the owner by either chain.

### What came out

| part | run | frame, word | places | as said | bit 5 after | the counter's largest step |
|---|---|---|---|---|---|---|
| 1 (all zero) | 0 | `0x00001821`, 40 | 26 | 26 | 79, the 79 said | 3,475,111 |
| | 1 | `0x00001821`, 41 | 26 | 26 | 79 | 3,482,118 |
| | 2 | `0x00001823`, 40 | 32 | 32 | 98, the 98 said | 4,871,694 |
| | 3 | `0x00001823`, 41 | 32 | 32 | 98 | 4,880,828 |
| 2 (all one) | 0 | `0x00001821`, 40 | 26 | 26 | 79 | 3,481,931 |
| | 1 | `0x00001821`, 41 | 26 | 26 | 79 | 3,475,258 |
| | 2 | `0x00001823`, 40 | 32 | 32 | 98 | 4,880,556 |
| | 3 | `0x00001823`, 41 | 32 | 32 | 98 | 4,871,647 |

- **Every one of the 116 places is as section 63 says beforehand, in both parts.** The write is taken and kept:
  reading C is what was sent, one bit other than reading B. While the place is turned over the design reads
  that place's own output otherwise than the part's value, and no other of the 128. The second write turns it
  back, and every output reads the part's value again. 464 writes, each whole.
- **The frames with a run's last place turned over are as said.** In runs 0 and 1 the last places are of cells
  63 and 127, which have one place: one bit other than the stored frames. **In runs 2 and 3 they are of cells 59
  and 123, and two bits are other: the place written, and the inverted place of the same output in
  `0x00001820` (word 40 or 41, bit 19).** The other place of a cell turns with the place written — in both
  parts, as for cell 4 in S4.4c. After the write back no frame of any run is other than the stored ones.
- **Of the rehearsal's five rows (section 65) the board is the first**: the output turns, every place of it with
  it. The row "the place turns alone" would have left runs 2 and 3 with the frames not as said and bit 5 after
  97 records; the board gave 98.
- **Bit 5 after exactly the records said**, in all eight runs: three a place, and the one or two reads of the
  list that hold a frame with a place turned. In part 2 the frames of the registers with every output one were
  quiet, and one place other than that raised the bit — the rule of section 50, point 4, from the other value.
- **The counter's step** is what section 65 expected: between S4.3's 72 frames and its 108, under 2^24.
- Each chain wrote its description (`srl_write_map.json`): 116 `as_said`, 140 `not_written` — 128 that read
  their output inverted and the 12 with another place of their cell in the frame after the one written. The two
  descriptions have the same places in the same states.

`evidence/s4_4e_round1_part1_17A6/RESULT.md` and `evidence/s4_4e_round1_part2_17A6/RESULT.md` have each part
in full.

### What it does not show

- Whether the other place of a cell turns with the place written, but for cells 59 and 123 (and 4, from S4.4c):
  the other 110 cells of this round that have another place were not read with their place turned over.
- Anything of the 140 places not written: round 2.
- A place written while its register holds zeros and ones mixed: both parts have every output at one value.
- Whether the second frame of a stream is written (point 14); why a place does what it does; what the device
  computes for bit 5.

### The record, the tests, the suite

- The places that count the stored runs moved with each of the four commits: now 330 runs, 324 with a result of
  their own; 281 PASS and 47 FAIL as stored, 282 and 46 as judged now; the eight runs in the list of runs in
  which bit 5 shows (the two counts of `tests/test_status_seen.py` are now 139 and 94).
- `status_seen.json` of both parts: bit 5 and no other, in 6,860 status words each.
- **`tests/test_board_evidence.py`, one test more**: both chains assessed again from the raw words against the
  sets and the image kept with the runs — complete, and what each wrote beside its runs is what the programs
  give now; every write whole; each line of each table; the frames with the last place turned over; bit 5 by
  its records; the descriptions. Shown to fail with one expected number changed.
- No program was changed, so the mutant tool was not run.
- **The whole suite**, once, on `733d80c` with both results, both listings of the status and the test:
  09:14:18Z to 09:49:21Z, 2,141 tests, OK (2 skipped). **This section and the README's lines were written while it ran**: no test reads the plan, the README
  or a `RESULT.md` of these two directories (looked for, not assumed), and no test file or program changed after
  it began. No board after 09:07:03Z.

### Where S4.4e stands, and what is the owner's to say

- **Round 1 is done and read**: 116 places, from both values.
- **Round 2 is built next** (point 13) — the image changed in one thing, for the 12 and the 128; its "as built"
  section and its review come before any board. One thing is the owner's before it is built:
  **whether the part that asks if the second frame of a stream is written is wanted** (section 64: the cheap
  moment is round 2's image; not asked unless the owner says so). Whether round 2 has a part with the registers
  all one is decided when its first part is read (point 12); round 1 gave nothing that differs between the two
  values.
- `proposal.md` has not been brought forward since 2026-12-10; the owner's to say.
- Four commits of runs and this one are not pushed.

## 68. Round 2 of S4.4e is to ask as well whether the second frame of a stream is written (owner, 2026-12-13) — and the proposal for that part

The owner, 2026-12-13, on what section 67 left: "it may be pushed" — the five commits are pushed (`e4b9062` is
`origin/main`); **"round 2 is to have the part on the second frame"**; and "`proposal.md` is to be brought
forward" — done with this commit (its notes of 2026-12-13, at the head and in the table of stages).

So point 14 of section 64 is changed: **whether the second frame of a write's stream is written is asked in
S4.4e, in round 2.** Section 64 said what that takes — a part of its own with one flip in the second frame, and
an image that lets such a flip be sent — and that the cheap moment is round 2's image. This section proposes
that part. **It is a second change to what the image may send, so it is put to the owner before anything of
round 2 is built (section 50, point 11). Nothing of round 2 is built, and the image is not touched.**

Of section 63's order, step 2 ("round 1 is read; if it shows something that changes round 2, a section says
so"): **round 1 shows nothing that changes round 2.** What it adds to round 2's expectation is one thing: at the
two cells where it could be seen (59 and 123), the inverted place of an output was turned with the place
written. That is what section 63 expects of the twelve.

Every statement about the prober below is checked against the source at `e4b9062` (`prober/sm.h`, stage 10;
`prober/sm_core.c`, `w_flip_ok`, `wblock_bad`, `write_bounds`, `write_op`), every one about a cell against what
S2.3 stored (`evidence/s2_3_17A6_2026-11-23/ram_map.json`), every one about the twin against
`prober/twin_hal.c` (`engine_write`).

### What is asked, and why no run so far can tell

A stream carries two frames: the frame at the address written and the frame the device has after it. The image
sends the second **as it was read a moment before, every bit** (`write_bounds` holds it so, reason `0x25`), and
1,547 streams have been sent that way. Such a stream reads the same afterwards whether its second frame was
written or not. Section 2 has it as general knowledge of the family that the last frame sent stays in a buffer
and is not written; no program leans on it and no run has asked.

To ask, a stream must carry a second frame that is **not** the frame read: one bit of it turned over, at a place
where a write is known to be kept and to show. The cells of the design's RAM are such places — S4.3 wrote each
of the 256 as the *first* frame of a stream, from both values, and all followed, in the frames and at the
design's own reading.

### The run

One run, under `s2a` loaded anew, the RAM as loaded (every cell zero), nothing shifted, nothing written through
the design. S4.2's shape (`s4_2a`), with four writes instead of two:

| write | the stream's address | first frame | second frame | what it is |
|---|---|---|---|---|
| 0 | `0x00401220` | as read | `0x00401221` as read **but for one cell turned over** | the question |
| 1 | `0x00401220` | as read | the same cell turned over again | if write 0 was kept, the write back; if not, the question a second time |
| 2 | `0x00401221` | the same cell turned over | `0x00401222` as read | the check: the same cell, as a first frame — what S4.3 did |
| 3 | `0x00401221` | the cell turned back | as read | the write back |

- **The cell** by S4.2's rule, applied to the frame after the one written: of the cells the stored map has in
  that frame, the one with the lowest number. By the stored map that is cell 9 (memory 0, address 9) at
  `0x00401221`, word 62, bit 31 — worked out in a scratch pass over the map; the lists' program prints it from
  the same map when made, and no address, word or bit stands in a program.
- **After every write**: the design's reading of the RAM at all 64 addresses, **recorded and not held** (as round
  1 recorded the registers' outputs); the registers' outputs and the count of writes, held as loaded. **The
  frames of the two columns are read after write 0, after write 1, after write 2 and after write 3.**
- Readings A and B, the gates, the guard, the transfer and STAT as every write has them. **Reading C is held in
  every bit but the one sent turned over in writes 0 and 1**, which the block names for those two writes —
  round 2's own mechanism (section 63, point 9), one name a write. Writes 2 and 3 name nothing and are held in
  every bit, as today.

### The second change to the image

Section 63's change is: at reading C, bits the block names for a write are set down and not held. This part
needs one more thing, in the same block of the second form:

- **A flip may lie in the second frame.** Today a flip is a word of the first frame and a bit, and a place of
  the block is an address, a word and a mask. In a block of the second form a flip and a place are counted over
  the two frames of the stream — the words 0 to 100 are the first frame, 101 to 201 the second — and a flip in
  the second frame is allowed **only where a place of the block lists that word of the second frame for that
  address, with the bit in its mask**. The host lists such a place in the set of this run and in no other.
- **Still one bit a write, never more.** `write_bounds` holds what stands in the buffer to reading B in every
  word of both frames but for the one flip, wherever the block allowed it; the reasons `0x24` and `0x25` stay.
- **A block of the old form is taken exactly as today**: its flip is in the first frame or the block is refused.
  Every set of every stage so far stays word for word what it is.
- Nothing else: the stream's form, its 231 words, the address, the gates, STAT.

**What of section 3 this relaxes, and what it does not.** "Only located bits are changed" stands: the bit is a
cell S2.3 located. "Only frames in which S2 found cells are sent" stands: both frames hold cells of the RAM. What
changes is the sentence of section 6 that the second frame is sent as read: in this one run it is sent as read
but for one located bit. The prober still sends no frame data from anywhere but its own reading of that address
a moment before.

### What is said beforehand, and what the judge does with it

**Said: the second frame is not written.** At writes 0 and 1 reading C has `0x00401221` as reading B had it — the
cell not turned, other than sent in that one bit and in no other; the design reads every cell of the RAM zero;
the frames read after each are the stored ones; bit 5 is quiet. At writes 2 and 3 everything is as S4.3 had it:
the write kept, the design reading that cell as one and no other, the frames other than the stored ones in that
one bit, bit 5 after the records that delivered the frame so, and all as before after write 3.

This is section 2's general knowledge, set down as what is expected and leaned on by no program. **The judge
holds neither answer.** It names what the run shows at writes 0 and 1, from the raw words:

- `not_written` — as said above;
- `written` — reading C is what was sent, the design reads that cell as one and no other after write 0, the
  frames read after write 0 differ from the stored ones in that one bit, and after write 1 all is as before;
- anything else — a bit of reading C that is neither; the frames and the design not agreeing; something left
  after write 1 — is listed as it is, and the run says it is neither.

A run of either named answer passes. Held by the judge, whatever the answer: the lists and the block the step's
own; the base; writes 2 and 3 as S4.3 holds a write of a cell; the run ending with every frame the stored one
and the RAM all zero; the count of writes by user logic zero throughout; the five registers; the counter. Bit 5
is said from what each record delivered, as S4.3's rule has it (section 31, outcome 10): raised after a record
that delivered a frame of the RAM with the cell turned by a write, quiet after the others. So what is said of it
follows the answer, and the judge says whether it showed so.

**If write 0 is not kept, what is left of it in the device is not known**, and the next streams are what would
show it: reading C of write 1 holds every bit of `0x00401220`, and of write 2 every bit of `0x00401221` and
`0x00401222`, to what was sent. A frame that turned up where it was not sent ends the run there (`0xb42`), and
that is a finding, not a fault of the run.

### What it would and would not show

- It would show, for one pair of frames in the middle of the RAM's column and one cell, whether a changed second
  frame is written — the first reading on this board that tells the two apart.
- Not: a second frame in another column (at a column's edge the frame after has no located cell, so by section 3
  it cannot be asked); a stream of more than two frames; the frames of the shift registers; why.
- **What it would settle for later steps**: if the frame is not written, every stream so far is known to have
  changed one frame and no more, and S5 must send a frame after each one it changes. If it is written, S5 may
  change two frames in a stream — a question for S5's plan, not answered here.

### What has to be built, on top of section 63's round 2

- The image: the flip counted over both frames in a block of the second form (`w_flip_ok`, `wblock_bad`,
  `write_bounds`, and where `write_op` builds the stream).
- The twin has both answers already: `engine_write` stores every frame of a write but the last, and `wpad@K`
  stores the last as well. The rehearsal runs both; and a third with a stray frame, which must stop.
- The lists (one set), a judge of its own on S4.2's, the stage's judge taught that a flip may lie in the second
  frame of a second-form block, the run script's entry, tests, mutants.
- No chain: one run. Stored in a directory of its own, committed as it comes before its verdict is read.

**Cost.** The image is being changed and every mutant of the prober judged again in any case (section 63); this
adds a few lines of the prober, their mutants, one small judge and one set. On the board: one run of some three
minutes.

### For the owner

1. **The part is one run of four writes** — the cell as the second frame of a stream, twice; then as a first
   frame, there and back. *The other way:* writes 0 and 1 only, the check being S4.3's stored runs.
2. **The second change to the image**: in a block of the second form a flip may lie in the second frame, where a
   place of the block lists it; one bit a write; the old form as today. *The other way, if this is too much:*
   none — without it the question cannot be asked.
3. **Where**: a stream at `0x00401220`, the cell of `0x00401221` that S4.2's rule gives (cell 9 by the stored
   map).
4. **The design's reading of the RAM is recorded and compared, not held**; reading C is held in every bit but
   the one sent turned over.
5. **What is said beforehand: not written.** Either answer passes and is named; anything else is listed and the
   run says so.
6. **On the board**: after `s4_4c1` is made again with the new image and before the twelve — it is the shortest
   run and the one whose every part but the question is known from S4.3. A word of its own.
7. **Built with round 2**, in one "as built" section, one review, one batch of mutants.

If this is agreed, round 2 is built — section 63's change, this one, the seven sets — and its "as built"
section is what the owner sees next.

## 69. S4.4e, round 2, as built (2026-12-13; host side, nothing of it on a board yet)

The owner, 2026-12-13, on section 68: **"as you advise"** — its seven points are agreed as they stand; "it may
be pushed" — `39f5b0d` is `origin/main`; and **"build round 2"**. This section says what was built: the image's
second change (section 63's names and section 68's flip in the second frame, as one second form of the write
block), the six runs of round 2, the run on the second frame, `s4_4c1` made again, the chain of round 2 and the
description of the two rounds — what a rehearsal on the twin showed, where the programs differ from sections 63
and 68, and what they do not hold. **Nothing of round 2 has been run on a board. The image is another** — the
first change to it since S4.0. What is said of a run below is of the twin, a program written here: what a write
does on the twin is whatever the twin was told to do, and is no claim about the device. **No one but its author
has read what is built here, and the mutant tool has not judged it**; both are the owner's to say (the last part).

### The image

`build/prober/prober.bin` is **23,940 bytes, sha256 `0276edae…86d3`, crc32 `2f3c6224`** (it was 23,392 bytes,
`413c28e3…6189`: every run from S4.0 to round 1 of S4.4e was made with that one). `tests/test_prober_s4.py` holds
the new hash and keeps the old one by name (`IMAGE_OF_S4_0`).

**The write block has a second form** (`prober/sm.h`; `prober/sm_core.c`, stage 10). It begins with a mark of its
own, `0x32574D53` ("SMW2"). **A block that begins with the old mark is taken exactly as before**; of the second
form three things are other:

- **A word is counted over the two frames of a write's stream**: 0 to 100 are the frame at the address written,
  101 to 201 the frame the device has after it. That goes for a place, for a flip and for a name.
- **A place is of one of two kinds**, said in its second word beside the word's number: a place whose bits may be
  flipped, as every place of the first form is, or (`WP_NAMED`, `0x100`) a place whose bits may be **named**.
  Neither allows what the other does. So a flip may lie in the second frame — where a place of the first kind
  lists that word of the second frame for that address, with the bit in its mask — and nowhere else. Still one
  flip a write, of one bit.
- **An entry of the write list has five words**: the address, the flip, and three names, each one bit of the two
  frames written as a flip is, or `0xFFFFFFFF` for none. **At reading C a bit the entry names is set down and not
  held; every other bit of both frames is held to what was sent**, and a bit that is not ends the run with
  `0xb42` as it always did. A name is taken only where a place of the second kind lists it for the address.

Nothing else of a write is other: readings A and B and their comparison, the gates, the guard, the bounds (a
stream that is not reading B with the one flip is refused with reason `0x24` for the first frame and `0x25` for
the second, as before), the transfer, STAT, the five records. **The prober sets down nothing about the names**:
reading C is in its record whole, and the judge works out from the block the run was given which bits were
named. The block is held to its form before anything of the device is looked at — a place at a word the two
frames do not have, a second word with anything beside the kind, a flip where only a named place lists it, a
name where only a flip's place lists it, a name outside its place's mask: each refuses the run. **A name is held
to the block's places again at the moment it is used** (`w_named` asks `w_name_ok`): the block lies in memory,
and the check at the start is not that moment.

What was touched: `wb_two`, `wb_entry`, `w_flip_ok`, `w_name_ok`, `w_named`, `w_place_word_bad`, `wblock_bad`,
`write_bounds`, and in `write_op` the two places where the stream is built and where reading C is compared.
The literal pool has one new constant, the mark; `tests/test_prober_image.py` accounts for it.

**That the new image does what the old did where nothing new is asked** is held three ways: every test of stage
10 written for the old image passes with the new one, unchanged; `tests/test_prober_s4_block2.py` makes the same
run with a block of each form that says the same and holds the two results to be the same word for word (but
for the one word of a record that says where on the twin's stack a status word lay); and `s4_4c1` is to be made
again on the board (below).

**A consequence, as after every change of the image:** the chains' own commands, asked of a stored directory of
an earlier step (`host/s4_4e_chain.py --part zero --dir evidence/s4_4e_round1_part1_17A6`), now say "halted" —
they take the sets from the build, and the build's sets declare the new image. The tests of the stored evidence
judge every stored run against the set kept with it, and pass. Round 2 does not use that command for round 1:
it takes round 1's chain again from the files kept with it (`round_1_of`, below).

### The runs

From the stored map and the census (`python3 host/s4_4e2_states.py`, `python3 host/s4_4es_states.py`); the
numbers are the programs':

| set | what | frame written | word | places | bits a write names | the address after | writes | entries (accesses) | reads a state (frames) | records | words of result | words of the block |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `s4_4ez4` | left out by round 1 | `0x00001821` | 40 | 6 (cells 7, 15, 23, 39, 47, 55) | 1 | `0x00001822` | 12 | 3,560 (3,543) | 24 (72) | 144 | 76,286 | 92 |
| `s4_4ez5` | left out by round 1 | `0x00001821` | 41 | 6 (cells 71, 79, 87, 103, 111, 119) | 1 | `0x00001822` | 12 | 3,560 (3,543) | 24 (72) | 144 | 76,286 | 92 |
| `s4_4ez6` | inverted | `0x00001820` | 40 | 32 (of 32 cells, 3 to 62) | 1 or 2 | `0x00001821` | 64 | 13,752 (13,683) | 24 (72) | 404 | 221,366 | 352 |
| `s4_4ez7` | inverted | `0x00001820` | 41 | 32 (of 32 cells, 67 to 126) | 1 or 2 | `0x00001821` | 64 | 13,752 (13,683) | 24 (72) | 404 | 221,366 | 352 |
| `s4_4ez8` | inverted | `0x00001822` | 40 | 32 (of 30 cells, 0 to 58) | 1, 2 or 3 | `0x00001823` | 64 | 13,752 (13,683) | 24 (72) | 404 | 221,366 | 352 |
| `s4_4ez9` | inverted | `0x00001822` | 41 | 32 (of 30 cells, 64 to 122) | 1, 2 or 3 | `0x00001823` | 64 | 13,752 (13,683) | 24 (72) | 404 | 221,366 | 352 |
| `s4_4es` | the second frame | `0x00401220`, then `0x00401221` | 62 (bit 31, cell 9 of the RAM) | — | 1 at writes 0 and 1, none at 2 and 3 | `0x00401221`, then `0x00401222` | 4 | 2,744 (2,731) | 24 (72) | 152 | 78,502 | 52 |

- **The six runs of the places are numbered on from round 1's** — runs 4 to 9 of the part with the registers all
  zero — and so are their sets. The shape of a run is round 1's: three states; for each place a write, the
  readings, a second write, the readings. 280 writes. Every result fits (262,144 words is the area).
- **The two rounds write every place of the stored map once: 116 and 140, 256.** `every_place` holds that for
  whatever map it is given, and refuses a map of which it is not so.
- **What a write names** is section 63's rule, by entry: of a place that reads as it is, every other place of
  its cell in the frame written or the frame after it (one bit for each of the twelve — the cell's inverted place
  in `0x00001822`); of an inverted place, the place itself and every other place of its cell in those two frames
  (the place alone; with the place that reads as it is in the frame after; and for cells 0, 32, 64 and 96, which
  have two inverted places in the same word, all three). A write that would name more than three is refused when
  the lists are made. The block lists, as places whose bits may be named, the words of the two frames that hold
  a name of the run, each with the mask of the bits named there — one word for the twelve, two for a run of
  inverted places.
- **Only the part with the registers all zero is built** (section 64, point 12): `PARTS` of
  `host/s4_4e2_states.py` has that one, the run script has no set `s4_4eo4` to `s4_4eo9`, and the chain's
  command refuses round 2 of the other part. The programs take either value.
- **Seven sets more**, 105 in the run script; `tests/test_prober_image.py` writes them with the others. The
  layouts of the results: `s4_4ez6` to `s4_4ez9` have the header of round 1's runs 2 and 3 (27,446 words — the
  same number of accesses), and `s4_4es` has S4.4b's (5,542); `s4_4ez4` and `s4_4ez5` (7,166) share theirs with
  no other set. The judge of a set is told what it is by the set's name, not by the layout.

### The run on the second frame (`s4_4es`)

Section 68's run, as proposed: under `s2a` with the RAM as loaded and nothing shifted, five states and four
writes. Writes 0 and 1 send the frame at `0x00401220` as read and, as the second frame of the stream,
`0x00401221` with the bit of cell 9 turned over (word 163 of the two frames, bit 31); each names that bit, so
that a reading C that has it as it was does not end the run. Writes 2 and 3 are at `0x00401221` with the same
bit turned over as the first frame of the stream — there and back — and name nothing. The block: the two
addresses; the bit as a place that may be flipped in the second frame of the first and in the first frame of
the second; the bit as a place that may be named at the first.

The design's readings of the RAM are **held** to what the design loads up to the first write, and from then on
**recorded and held to nothing**: what the design reads is part of the answer. The judge (`host/s4_4es_judge.py`,
on S4.3's) holds the lists and the block, the first state against the frames S2.3 stored, the registers, the
counter, writes 2 and 3 as S4.3 holds a write of a cell (the design reads that cell otherwise and no other; one
bit of the frames is other than in the first state; after write 3 everything is as it began) — and **names the
answer from the raw words**:

- `not_written`: at writes 0 and 1 reading C is reading B in every bit, the design reads every cell as loaded
  after each, the frames read after each are the first state's. **This is what was said beforehand.**
- `written`: at write 0 reading C is what was sent, the design reads cell 9 otherwise and no other, one bit of
  the frames is other; at write 1 reading C is what was sent again and all is as in the first state.
- anything else is `neither`.

**Either of the two answers passes, and the verdict says which and whether it is what was said. `neither` does
not pass** (`FAIL`): what was seen at each of the two writes is set down, and the run is one to be read. Section
68 said "anything else is listed and the run says so" and did not say whether such a run passes; built, it does
not — a run that is neither answer has answered nothing, and a chain or a reader that looks at the verdict's one
word should not take it for an answer. A bit of reading C that no write names still ends the run (`0xb42`).
Bit 5 is said by S4.3's rule from what each record delivered, and a run in which it did not show so is not
failed for that.

### The six runs of the places: what is held, compared and set down

`host/s4_4e_judge.py` judges both rounds; of a run of round 1 it gives what it gave (the tests of the stored
evidence judge the eight stored runs of round 1 again and compare every verdict with the stored one). Of a run
of round 2 it holds what it holds of round 1 — the lists and the block for this run, the base, the design from
the log, that the run ends at the base, the registers — and **compares with what was said beforehand, held by
nothing**:

- **of a place round 1 left out** — what is said of a place of round 1, and: reading C of the first write is
  the stored frames but for the place *and the other place of its cell there*; at both writes reading C is other
  than what was sent in just the bits the write names, and in no other;
- **of an inverted place** — the write does not stay: at both writes reading C is reading B in every bit (so
  other than what was sent in the place, and nowhere else) and the stored frames; before the second write the
  place reads as before the first; the design reads every output at the part's value in every set of readings;
  the frames read with the last place "turned over" are the stored ones.

A line of the table has the places its writes named and, of reading C at each write, whether it was reading B
and in how many bits it was not what was sent. **A run in which a place is not as said passes**, as in round 1;
the chain halts on it for the owner. **A stop at reading C** is the one named outcome of round 1, and its line
says in how many of the bits that differ the write had no name.

The stage's judge (`host/s4_judge.py`) reads a block of the second form where it is made
(`host/s4_block2.py`, `read`), makes the stream again with the flip in whichever frame the block has it, and at
reading C sets down of every bit that is not as sent whether the entry named it; it says the run must have
stopped where a bit that is not named differs, and must have gone on where every bit that differs is named. Of
a block of the first form it takes and sets down nothing otherwise than before.

### The chain of round 2, and the description of the two rounds

`host/s4_4e_chain.py --round 2 --round1 DIR1 --part zero --dir DIR [--go]`. It is round 1's chain with the
round as a word: six runs, the first alone and committed before the next, a halt where a place is not as said
or a run did not pass.

- **Round 2 stands on round 1 of the part, taken again**: `round_1_of(DIR1, part)` reads the sets kept with
  round 1's chain, judges its four runs again from their raw words, and holds what is written beside them
  (`chain.json`, `srl_write_map.json`) to what the program gives of them now. Then `host/s4_4e2_table.py` asks
  that the description is of this part, this design and this stored map, has every place of the map with the
  cell and the kind the map has, and has written exactly the places round 1's rule takes. Anything wanting is a
  halt before any run of round 2 is made. With `evidence/s4_4e_round1_part1_17A6` it finds nothing wanting
  (the description's sha256 is `eeda9427…b2c5`); with the directory of part 2 it halts.
- **Refused by the command**: round 2 without `--round1` and round 1 with it; round 2 of the part with the
  registers all one; round 2 into round 1's directory.
- **The description** (`srl_write_map.json` beside round 2's runs; `schemas/srl_write_map_v2.schema.json`) is of
  all 256 places: for each its cell, register and output, whether it reads inverted, its **kind** — `alone` (no
  other place of its cell in the two frames: round 1), `beside` (another place there: the twelve) or `inverted`
  — the round that wrote it, its state, the bit and the design's readings as its run had them, and **two things
  worked out from those readings and held to nothing said beforehand**: `kept_the_first_write` (the bit, read
  before the second write, other than before the first) and `the_design_read_its_output_otherwise` (in every set
  of readings between the two writes). The entries of round 1's places are round 1's, with those two added;
  round 1's description is named by where it is stored and by its checksum.
- It says nothing of what a place is to the register, nor why a place of one kind keeps a write and one of
  another does not.

`host/s4_4e_table.py` and `host/s4_1_states.py` are not changed; the first form of the block is still made where
it was.

### `s4_4c1` made again (`host/s4_4c_again.py`)

Section 63: one stored run made again with the new image, its block of the old form. `--dir DIR [--go]`: the
stored run of the set (`evidence/s4_4c_17A6/run00`, 2026-12-11) is taken again from its files and judged again
— if it is not a run that passed, nothing is made; the run is made into `DIR/run00` with the build's set, which
must be the stored run's set but for the three words of the image, and the image must be another; then the two
verdicts are compared. **Held the same**: what the design read, the frames against the base, bit 5 and the
records it showed after, the table, the writes, the registers, the run's own words, the block, the lists, the
edges of INIT, the console's two lines, the verdict; of every record its address, kind, operation, code, state,
value and the checksum of its frames; every word of the header and of the design's side but those of the
moment. **Of the moment, set down and not held**: the stack pointer and the three other words of the processor
in the header, the counter's readings, and of a record the polls and the two status words. Its states: "not
made", "the same", "halted". Anything but "the same" is a halt, and nothing is run again.

It is a tool of its own and not S4.4c's chain: that chain takes its sets from the build and would refuse the
stored run for its image. It shows nothing of a block of the second form, and nothing of a stop: that a block
of the first form still stops at a bit that is not what was sent is held on the twin.

### The twin

- **`blkname`** (a fault): after the first transfer of a write the first entry's first name reads as another
  bit — the one the fault `wnext` changes. With the prober as built the run ends at reading C; a prober that
  held a name only at the start would go on.
- **`SM_SRLW=inverted:unkept`**: a place that reads its output inverted does not keep a write, and a place that
  reads as it is does. It is what S4.4c's runs 2 and 3 showed of one place on the board, made the model of all;
  the tests' "as said" for round 2 is this model. It stays a model.
- The twin takes a block of the second form at its length (672 words at most). The last frame of a stream is
  not written by default and written with `wpad@K`, as it was. No mutant in the list is of the twin.

### Where it differs from sections 63 and 68

1. **`neither` is not a pass** (above).
2. **The second form is made and read in a module of its own** (`host/s4_block2.py`), not in
   `host/s4_1_states.py`: the first form's code is untouched, and with it the 75 mutants of that file.
3. **The run on the second frame has its own lists, judge and set**, and no chain (section 68). Its set is
   `s4_4es`, outside the numbering of the places.
4. **The description is a second version of the schema**, not a second document of the first: it holds both
   rounds, and the kind of a place and the two things worked out of its readings are new words.
5. **An inverted place is named at its own writes in every run of round 2.** Section 63 has it so; what it means
   for a run is said here: if the place does *not* keep the write, the named bit is what lets the run go on; if
   it does keep it, reading C is what was sent, nothing needs a name, and the table says "not as said".
6. **How many writes a block has** is read by the run script from the block's own count, not from its length:
   an entry has two words in one form and five in the other.

### What round 2 cannot show

- Why a place keeps a write or does not; what a place is to the register.
- Of the second frame: anything of a second frame in another column or at a column's edge, of a stream of more
  than two frames, of the frames of the shift registers (section 68).
- Whether the other part — the registers all one — gives the same for the 140: not built.
- The counter's step: the twin's counter does not go with time.

### The rehearsal: the board's own lists on the twin

`build/scratch_s4_4e/rehearsal2.py` (scratch, not in the tree): the seven sets as the run script has them, on
the twin behind the pretend console, with the census, both stored maps and the frames S2.2 stored; its
registers read what the board's read in S4.0. Each run stored and judged as a board's would be.

| what a write does on the twin | `s4_4ez4`, `s4_4ez5` | `s4_4ez6` to `s4_4ez9` |
|---|---|---|
| an inverted place does not keep a write (`inverted:unkept`) | PASS, 6 of 6 as said | PASS, 32 of 32 as said |
| the output turns, every place of it with it (the twin as it was) | PASS, 6 of 6 as said | PASS, **none of 32 as said**: the place kept the write, the design read its output turned |

| the twin told | `s4_4es` |
|---|---|
| nothing (the last frame of a stream is not written) | PASS, `not_written`, as said |
| the last frame written at writes 0 and 1 (`wpad@1,wpad@2`) | PASS, `written`, not as said |
| the last frame written at write 0 only | FAIL, `neither` |
| a frame that was not sent changed at write 0 (`wstray@1`) | FAIL, `neither` |
| a bit no write names changed at write 0 (`wother@1`) | FAIL, stop `0xb42` at the first write |

- Every result that went through has the planned length and the planned number of records.
- **The chain of round 2 over the twin's runs, on the board's own round 1** (`evidence/s4_4e_round1_part1_17A6`
  taken again): six runs, complete; the description is valid against its schema and has 256 entries — 116
  `alone` from round 1 (kept the write, the design read the output), 12 `beside` and 128 `inverted` from the
  twin's runs (the first kept and read, the second neither). The 140 are the twin's and say nothing of the
  device; the scratch file is not kept.
- **`s4_4c1` made again on the twin, against the board's stored run**: "halted" — and for the right reasons.
  Everything held the same is the same (the design's readings, the frames against the base, bit 5 after the
  same records, the table, the writes) but three words of the header, which are the twin's status registers and
  not the board's (`status_initial`, `status_final`, `int_sts_final`), and the checksum of the reference frame
  in its two records, which the twin holds otherwise. All 47 stored runs of S4 on the board have those three
  words the same (`40000f30`, `50000f30`, `50033004`), so on the board they are held.
- Bit 5 as said in every run, by the twin's model.

It shows that the lists, the judges, the chain and the run script's entries fit together at the board's sizes,
and that the comparison of `s4_4c1` finds what differs. It shows nothing of the device.

### The tests, the mutants, and my own screening of them

**Tests.** 108 in three new files, and the files of the steps before changed where the image or a count changed:

| file | tests | what |
|---|---|---|
| `tests/test_prober_s4_block2.py` | 21 | the prober and the twin with a block of the second form: the same result as with the first form where nothing new is asked (3), what is refused (5), the one flip in either frame (5), the names (7), the same under the sanitizers (1) |
| `tests/test_s4_4es_host.py` | 33 | the run on the second frame: its lists (4), on the twin under each thing the last frame of a stream may do (6), what is not the step's own (7), results with something changed (12), through the run script (4) |
| `tests/test_s4_4e2_host.py` | 54 | round 2: the block made and read (3), the runs over the stored map and a made-up one (11), on the twin (6), what is not the step's own (2), results with something changed (5), through the run script (4), the chain and round 1 taken again (9), the closing and the description (4), `s4_4c1` made again (10) |

Five files of the steps before changed, in these lines and no others: `tests/test_prober_s4.py` names the new
image and keeps the old one's hash; `tests/test_prober_image.py` accounts for the new constant and builds the
seven new sets; `tests/test_s4_4_host.py` and `tests/test_s4_4e_host.py` say which sets now share a layout with
one of theirs (`s4_4es` with `s4_4b`; the four runs of 32 inverted places with runs 2 and 3 of round 1), and the
second no longer takes 4 for a number that is no run; `tests/test_board_evidence.py` gives the stored chain of
S4.4d the sets of its two runs that were never made with the image the stored sets declare, the build's being
another now. No test of an earlier step was taken out or made weaker. **The whole suite,
2026-12-13 15:56:50Z to 16:36:50Z: 2,249 tests (2,141 and the 108), OK, 2 skipped as before, 2,397 s.** Each of
the three new files alone, in a clone of the repository with this step's changes laid over it and an empty
`build/` each time: 21, 33 and 54, OK. (The clone did not lie beside the project that keeps the ARM compiler, so
`XGCC` named it; without that the two files that go through the run script do not load, the image not being
there to build.)

**Mutants.** `tests/mutants.py` has 4,402 (it had 3,881): **521 new**, and 29 of the earlier ones anchored again
where their line changed — none of the earlier ones was taken out.

| file | new | anchored again | all of the file |
|---|---|---|---|
| `prober/sm_core.c` | 21 | 13 | 493 |
| `prober/sm.h` | 5 | 0 | 21 |
| `host/s4_judge.py` | 17 | 0 | 162 |
| `host/s1a_run.py` | 9 | 4 | 258 |
| `host/s4_4e_judge.py` | 37 | 7 | 195 |
| `host/s4_4e_chain.py` | 35 | 5 | 108 |
| `host/s4_block2.py` | 53 | 0 | 53 |
| `host/s4_4e2_states.py` | 53 | 0 | 53 |
| `host/s4_4e2_table.py` | 74 | 0 | 74 |
| `host/s4_4es_states.py` | 37 | 0 | 37 |
| `host/s4_4es_judge.py` | 133 | 0 | 133 |
| `host/s4_4c_again.py` | 47 | 0 | 47 |
| | 521 | 29 | 1,634 |

**My own screening — not the tool's run.** Each of the new and the re-anchored mutants was given its nearest
tests only, on this machine with eight jobs; nothing was given the whole suite, and none of it is a verdict of
the tool. It is set down because of what it found.

- **First pass**, 555 mutants (526 new as first written, and the 29): 385 killed, **164 lived**, 6 did not build
  or load (6,983 s). The tests as first written were too thin by far: of the run on the second frame the judge's
  step was held by 22 tests, most of which looked at the verdict and at the answer and at little else.
- **What was done.** Every one that lived was read. The tests grew — the run on the second frame from 22 to 33,
  round 2 from 36 to 54 — each new one written to what the judge, the chain or the description says in the case
  the mutant stands for: a result changed in one place (a set of readings with an address missing, a state that
  read other frames, the bit before each write with readings A, B and C and the stream changed together, the
  answer `written` with one thing of it taken away, bit 5 where it stayed, was not cleared, showed where it was
  said quiet, or where nothing can be said), a run made with a block that is not the step's (the writes in
  another order, at another address, of another bit; three writes; a run that may write more), round 1 with a
  run the owner went on past (and its places not as said kept so in the description of the two rounds), the
  comparison of `s4_4c1` part by part, each command's own wiring with the board put aside. Four mutants of the
  prober that did not compile were written again so that they do, and one of `host/s4_4c_again.py` that kept the
  tests from loading.
- **One line of a program was changed by it**: `host/s4_4e2_states.py` refused `True` as a run's number in a
  test of its own; the runs of round 2 are numbered from 4, `True` is 1, and the line could not be reached. It
  is taken out, with its mutant (`states s4.4e2: plan: True is taken for run 1`), and one mutant was added for
  the line as it is now.
- **Five more mutants were taken out, each because no result or map can tell it from the program.** They are
  named, since a mutant taken out is a thing a review should be able to ask about:
  `judge s4.4es: writes: the whole writes are not counted` (a result in which a write is not whole is one in
  which the records end there, and the judge does not call such a run one that went through; the same line
  stands in `host/s4_3_judge.py` and `host/s4_judge.py` with no mutant either);
  `judge s4.4es: bit 5: reading C of a write is taken for a read of the list` (the same wherever the address
  after an address is the next number, which holds of the three frames of this run in the stored census and in
  the made-up one);
  `again s4.4c: a stored run that did not pass is relied on` (S4.4c's chain gives a run that did not pass either
  a problem or a line for the owner, and each is asked before);
  `states s4.4e2: the command prints the runs of part 1 only` (round 2 has one part);
  and, after the second pass, `judge s4.4es: a write of a bit is taken to stand after the access it stands
  before` (every stretch of this run's list after a write, after a state's frames and after a state's end begins
  with a write of an address register, which no reading depends on).
- **One was written again, not taken out**: `run s4.4es: the set is judged by the judge of S4.3` kept the tests
  from loading — the run script works out the longest result of any set from each set's judge as it is loaded,
  and that judge has not the words for it. The same with the judges of S4.4, S4.4c and round 1 of S4.4e did not
  load either. It is now `… by the judge of S4.2a`, which loads.
- **Second pass**, 166 — the 159 that had lived and were left in the list, the 5 written again so that they
  build or load, the one added and one anchored again at the changed line: 162 killed, **4 lived** (2,314 s).
  Three of the four got assertions of their own (a block whose writes are all at the second address; a shift
  where a reading of the shift registers is due; that of the 57 records of the run, bit 5 is said of the 37 that
  deliver a frame and of no other); the fourth is the one about the access a write stands before, above.
  **Third pass**, those 3: killed (20 s). **Fourth**, the one written again: killed (16 s).
- So every one of the 550 mutants that are new or anchored again was killed by its nearest tests in one of the
  passes. **What that does not say:** the 384 that the first pass killed and the second did not run again were
  not run after the tests and the one line changed (a test added does not bring a mutant back to life, a test
  changed could; none of the tests they were killed by was made weaker); nothing was given the whole suite; and
  the other 1,084 mutants of the six files of earlier steps that this step changed — which the tool judged on
  those files as they were — have not been judged on them as they are. The tool's run is the owner's to say
  (below).

### What is the owner's

Nothing of this section has been on a board, and nothing is pushed: the tree is one commit ahead of
`origin/main` (`39f5b0d`).

1. **The push** of this commit. The repository is public.
2. **The mutant tool**, and where it runs. By point 16 of section 63 and as for round 1 (section 66): every
   mutant of each file this step changed or added — **1,634 of the 4,402** (the table above; 550 of them the
   tool has never judged, 1,084 it judged on the files as they were). Round 1's 575 took 8 h 13 min on this
   machine with eight jobs; these are nearly three times as many: **about 23 hours on this machine by that
   proportion, and the proportion is all the estimate rests on** (my estimates for the two runs before were both
   too low; 493 of these are of the prober and 258 of the run script, and how long each of those takes was not
   measured apart). A run of the 550 alone would be about eight hours by the same proportion and would leave the
   1,084 for before the board. No heavy job runs on this machine while the board is in use.
3. **A review by someone else.** I advise it before the board, as section 63 did: the image is changed for the
   first time since S4.0, the new form of the block decides what a write may leave unheld at reading C, and my
   own tests were shown above to have been too thin once already. What a review should be given first: the
   prober's `w_flip_ok`, `w_name_ok`, `w_named`, `wblock_bad` and the two places in `write_op`; `host/s4_block2.py`;
   and the judge's rule for a named bit in `host/s4_judge.py`.
4. **The board, in this order, each on a word of its own** (sections 63 and 68; nothing below is asked for now):
   - `s4_4c1` made again with the new image: `host/s4_4c_again.py --dir evidence/<a new directory> --go`. Two
     writes of the one place that the stored run of 2026-12-11 turned over and back. It must come to "the same";
     anything else is a halt, and nothing of round 2 is run with an image that did not do what the old one did.
   - `s4_4es`, the run on the second frame: four writes of one cell of the RAM, under `s2a`. Either answer is a
     result; `neither` is a halt.
   - Round 2, `host/s4_4e_chain.py --round 2 --round1 evidence/s4_4e_round1_part1_17A6 --part zero --dir
     evidence/<a new directory> --go`: the first run (`s4_4ez4`, 12 writes) alone, committed and read; then
     `s4_4ez5`; then the four runs of the inverted places (64 writes each), of which what was said beforehand is
     that no write stays — 280 writes in all.
   What a halt is and what follows it is as in every chain so far: nothing is run again by the program, the
   board is switched off and on by hand if the run wrote, and the run is committed as it stands.

## 70. A review of round 2 as built, and what was changed (2026-12-13; host side, nothing on a board)

**The owner, 2026-12-13**, on section 69: the commit is pushed (`3d4563b`; `origin/main` is that commit); the
owner had it reviewed and asked whether the review holds; and the mutant tool is to run on this machine, on the
owner's server and on a Colab machine, one copy each — whichever ends first, the other two are shut. No word for
the board is given.

**This section is one commit after `3d4563b`, and is not pushed.** What it changes is what the review found.

### The review

The review's text is the owner's. It read `3d4563b`, changed nothing, and ran 521 tests of the step and of the
steps it rests on, the lists' commands, the run script's dry run for two of the sets, the two chains' commands,
and held the image's hash to the sets. Of the write path — the prober's block of the second form, the judge's
rule for a named bit, `host/s4_block2.py` — it found nothing that reaches the board, loosens the guard or the
bounds, breaks a block of the first form or the closed-book rules. It made seven points. Each was held against
the source, and **all seven stand.** The first was made to happen, as the review says, before anything was
changed; that the second, third and fourth were so is shown by the mutants that put the old line back, each of
which the new assertions kill.

1. **`host/s4_4es_judge.py`: the answer `not_written` did not ask what the cell's bit read before write 1.**
   The answer `written` asks that it read turned over; `not_written` asked that reading C was reading B at both
   writes and that the design and the frames were as at the start after each — and of the bit before a write the
   judge held writes 0, 2 and 3. So a result in which readings A, B and C of write 1 have the bit turned over,
   and the states before and after it have not, was **PASS, `not_written`, no problem**: a run that contradicts
   itself, named as the answer said beforehand. Made to happen as the review says. My own test of "the bit
   before the writes" (section 69) changed writes 0, 2 and 3 and left out write 1, and no mutant stood for it:
   the screening could not have found it, the review did. Now `not_written` asks that the bit before write 1 read
   as loaded; a result that has it otherwise shows neither answer — FAIL — and the line of that problem now says
   what the bit read before each of the two writes.
2. **`host/s4_4e_judge.py`, round 2: the table's count of the bits in which reading C is not what was sent was
   the length of a list that holds 64 at most.** A whole write has three such bits at most; a run that stops at
   reading C with more than 64 said 97 where it names the stop and 64 in the table of the place. Now the table
   takes the count the stage's judge made of all of them.
3. **`host/s4_4e2_table.py`, `facts`: "the design read its output otherwise" was looked up in a list that holds
   64 outputs of a set at most**, by output and then by register — so of a set in which more than 64 read
   otherwise, a place of output 16 or above was said not to have turned, though the judge, which has the whole
   set, held it turned. The list is kept short on purpose (round 1 has a mutant for that), so it stays; `facts`
   now says **null** where a list that long ends before the place's own output and no other set says no, and the
   schema says when it is null.
4. **`host/s4_block2.py`, `read`: a word was any whole number.** A count of places below zero counted from the
   block's end. No block read from a result or from a set is such (their words are 32 bits as stored); a word is
   now a number of 32 bits, or the block is refused as no list of words.
5. **`host/s4_4c_again.py`: of a record, the words of a write's record were not held the same** — which entry
   of the list it was, the guard's word, that the stream was sent, the hash of the stream. They followed from
   what was held (reading B and the block). Now held by name, and with them the two words of a read's record
   that were not (that its pad is all zero, its survivors). One word of a record is in neither list and is not
   compared: the status word more that a read after a write has, a status word as the two beside it. The test
   says that it is the only one.
6. **`schemas/srl_write_map_v2.schema.json`** did not ask a written place for the two things worked out of its
   readings, nor a place of round 2 for its names and its reading C. Now it does, and a place of round 1 or one
   not written may have neither names nor reading C.
7. **`proposal.md`** said in two places that round 2 is not built. Brought forward.

Not changed: `block_of` in `host/s4_judge.py` holds a block of the first form with the same comparison as point
4 had; its words come from a result or a set, 32 bits each, and the first form's code is left as the tool judged
it.

### Tests and mutants

No test was added; seven were made to look at more: the bit before write 1; a stop at reading C with 97 bits; the
lists of `facts` (cut at 64, whole at 63, the place before the end of a cut list, sets that disagree, the
order); words below zero and of more than 32 bits, and the largest word; every word of a write's record held or
of the moment; the schema's refusals, each of which fails against the schema as it was. The mutant list has
**4,423**: 21 new (2 of the answer, 2 of the count, 8 of `facts`, 3 of a block's words, 6 of the record) and 11
anchored again at changed lines; none taken out. My own screen of those 32 against their nearest tests, six
jobs, 697 s: 32 killed — not the tool's run.

**The whole suite** on the tree of this section, 2026-12-13 17:18:43Z to 17:59:13Z: 2,249 tests, OK, 2 skipped as
before, 2,378 s.

### What the tool is to judge

Every mutant of each file section 69 or this section changed or added: **1,655 of the 4,423** — `prober/sm_core.c`
493, `prober/sm.h` 21, `host/s4_judge.py` 162, `host/s1a_run.py` 258, `host/s4_4e_judge.py` 197,
`host/s4_4e_chain.py` 108, `host/s4_block2.py` 56, `host/s4_4e2_states.py` 53, `host/s4_4e2_table.py` 82,
`host/s4_4es_states.py` 37, `host/s4_4es_judge.py` 135, `host/s4_4c_again.py` 53. 571 of them the tool has never
judged (the 550 of section 69 and the 21); the other 1,084 it judged on the files as they were. It runs on the
commit of this section, on the three machines the owner named; what it gave is set down in the section after
this one.

## 71. The mutant tool on round 2 of S4.4e: 1,655 judged, 1,655 killed — of three copies of the run one ended (2026-12-14)

**The owner, 2026-12-14**, on section 70: the commit is pushed (`172ef87`; `origin/main` is that commit); the
copy of the run on the server is not begun again, and the copy on the Colab machine is kept. Later the same day,
the Colab copy being lost: neither is begun again. No word for the board is given.

- **What was judged** (section 70): the 1,655 mutants of the twelve files round 2 changed or added, of the 4,423
  in the list, on `172ef87` with nothing changed or new in the tree.
- **On this machine**, eight jobs, 2026-12-13T17:59:43Z to 2026-12-14T14:01:06Z (20 h 1 min by the clock, of
  which the machine was asleep for about 1 h 35 min — below): the unmutated tree 2,249 OK and the 45 sets of
  nearest tests pass; **1,655 killed** — 1,652 by their nearest tests alone and 3 by the whole suite (two of
  stage 3 of the prober, one of S2's stage; each failed the whole suite with the count of the unmutated tree);
  none survived, none broken, none stale; the eight copies restored and passing.
  `evidence/host_checks/mutants_2026-12-13_s4_4e_round2.txt`. The last step — the whole suite in each of the
  eight copies, all at once — took two hours, 12:01Z to 14:01Z, where one suite alone takes 40 minutes.
- **On the owner's server**, two jobs, begun 18:00:32Z: **the tool refused to begin** at 19:16:27Z, exit 2 —
  there the unmutated tree did not pass. One test of the 2,249 failed, `test_round_2_stands_on_round_1` of
  `tests/test_s4_4e2_host.py`: it held a whole line of the chain, and the end of that line is the text of a
  `TypeError`, which Python 3.14 (the server's) words otherwise than 3.12 (here) and 3.13 (Colab's). The chain
  did the same on all three; the test was held to the interpreter's words, and that was my fault in writing it.
  No mutant was judged there. Stored as what it is
  (`evidence/host_checks/mutants_2026-12-13_s4_4e_round2_server_refused.txt`).
- **On the Colab machine**, twelve jobs, begun 18:06:32Z: **lost on the way.** Its output was fetched every five
  minutes from this machine, and the session there was held open from this machine too. This machine slept from
  07:16Z to 08:51Z on 2026-12-14; the last fetch that came through was at 07:13:18Z, with 825 of the 1,655
  judged, each killed, each of the 872 lines the same as the line of the record made here; after this machine
  woke, the Colab machine was gone. No closing lines were seen, so it is no verdict of the tool
  (`evidence/host_checks/mutants_2026-12-13_s4_4e_round2_colab_lost.txt`). No session is listed there, and none
  was at the end of the run here.
- **What went wrong in the arrangement, and it was mine.** The owner asked for three copies because this machine
  is carried about and may sleep. I let both other copies hang on it: the server's by a test that only this
  machine's interpreter passes, which a run of the suite there before the copies were begun would have shown;
  Colab's by holding its session from here and not from the server. From now on: a run that is to outlast this
  machine is held by the server, and the suite is run on the machine a copy is to run on before the copy is
  counted.

### The test, corrected (`250f314`, one commit after `172ef87`; no program is changed)

`test_round_2_stands_on_round_1` now holds that the chain halted with one line, that the line begins as it did up
to `TypeError: `, and that what follows names the unhashable list — in either interpreter's words. The test file
passes here (54 tests, Python 3.12.3).

### Two groups judged again, on the server

- **The 61 that were being judged round the sleep.** The tool does not write the time of a line. From what was
  looked at before and after, the mutants in work when the machine slept and woke are among the 1,000th to the
  1,060th of the 1,655 — mutants of the judge and of the chain of S4.4e, each judged by
  `tests/test_s4_4e_host.py` alone. Neither that file, nor the judge, the chain or the tool sets a time limit, and
  every one of the 61 lines names tests of that file and no error of time; I know of no way the sleep could have
  made a test fail. They are judged again all the same: a verdict made across a sleep is not one I can vouch for
  by reading.
- **The 19 that the corrected test had killed.** In the record of `172ef87`, 19 lines name
  `round_2_stands_on_round_1`, 17 of them that test alone — mutants of the chain of round 2 and of
  `host/s4_4e2_table.py`. They were judged with the test as it was; it now holds less of one line. They are
  judged again on `250f314`.

**The owner, 2026-12-14**, this machine being about to be carried home: the second judging is stopped here or
put on the server. It is on the server, in a session of its own there, two jobs, on `250f314`, begun
2026-12-14T14:18:08Z: 80 mutants, the tool's own run with its choice of mutants replaced, as before. (A first
start here at 14:12:53Z was stopped at 14:15Z, two minutes into the unmutated suite, and a first start on the
server at 14:15:38Z, of the 61 alone, was stopped by me two minutes later to add the 19; neither judged
anything.) That run begins with the whole suite on the server's interpreter, which is also the first run of the
whole suite on `250f314`. **What it gives is the next section's.** Until then the 1,655 verdicts stand as the
tool gave them, with those 80 marked.

### What is left

The second judging. Then, of round 2, only the owner's word for the board is wanting — in the order section 69
gives: the first run of S4.4c made again with the new image, the run on the second frame, then the six runs for
the 140 places, the first of them alone, committed and read before the rest.

### S4.4f goes to S5 (the owner, 2026-12-14)

S4.4f — a sample of the 110 sites of `s2b` written from the write side — was to be decided when S4.4e is in:
left to S5, or made as the close of S4 (section 50). I put it to the owner on 2026-12-14, before round 2 has been
on a board, and advised S5; the owner asked what the step is, and agreed.

- **What it asks**: whether the bits S2.5 located at the other sites by reading are those sites' cells from the
  write side. S4 has written the LUT RAM at one site only — all 256 of its cells, from both states.
- **Why not in S4**: by section 49 a sample is 440 cells in 28 runs or more, with a host side of S4.3's size for
  a second design. S5 must build a design of many sites and the host side that writes at many sites in any case;
  built here first it would be built twice. And the answer expected is nearly certain: the same mechanism at one
  site, and 28,160 bits that the grading found where the database has them.
- **What S5 is to carry, so that the question is moved and not dropped**: S5 is of SLICEL sites, and this
  question is of SLICEM sites. S5's plan is to have, as a point of its own, **a sample of SLICEM sites written
  from the write side — one site of each column of sites at least, and the columns X10 and X12 among them**, the
  two where the prediction of S2.5 was six columns of frames off.

So round 2 is the last step of S4. S4 is closed on the owner's word when round 2 has been on the board.

## 72. The 80 judged a second time: 80 killed, each line as in the first judging (2026-12-14)

**The owner, 2026-12-14**: nothing that runs long on this machine while it is carried home; and, when it had
arrived, that the suite shared out over copies of the tree is measured (below).

- **The run** (section 71): the owner's server, two jobs, on `250f314` with nothing changed or new in the tree,
  2026-12-14T14:18:08Z to 18:22:17Z, exit 0 (4 h 4 min). The unmutated tree 2,249 OK and the two sets of nearest
  tests pass; **80 judged, 80 killed, each by its nearest tests**; none survived, none broken, none stale; the
  two copies restored and passing. `evidence/host_checks/mutants_2026-12-14_s4_4e_round2_again.txt`.
- **Each of the 80 lines is, character for character, the mutant's line in the record of `172ef87`** — the same
  tests failing, in the same numbers.
- **The 61 round the sleep**: the sleep changed no verdict among them.
- **The 19 of the corrected test**: the test as it is now kills each of them as the test as it was did. What it
  no longer holds — the interpreter's words after `TypeError: ` — no mutant that the test killed rested on.
- **The whole suite on `250f314`** has now run once, on the server's interpreter (Python 3.14.4), which is the
  one the first copy of the run was refused under: 2,249 OK. On this machine (Python 3.12.3) the corrected test
  file passes, and every test file passed alone in the measurement below; the whole suite as one run was not
  made here after `250f314`. Since that commit nothing but documents and stored records has changed.

So the tool's verdict on round 2 stands as section 71 has it: **1,655 judged, 1,655 killed**, 80 of them twice
and on two machines.

### A measurement: the suite shared out over eight copies of the tree

Not a tool of the repository and not a verdict: a script of the moment, kept outside it. Eight copies of the tree
made as the mutant tool makes its copies; the 72 test files taken from one list, the largest first, each run as
the tool runs a set of nearest tests (`python3 -B -m unittest discover -s tests -p <file>`), eight at a time; on
this machine, 2026-12-14 from 17:01:31Z, the tree at `95be4e7`.

- 2,249 tests ran and every file passed. The copies took 15 s, the files 845 s: **14 minutes where the suite as
  one run takes 40** (2,378 s, section 70).
- The times of the files add up to 5,890 s, two and a half times the suite's own time: eight at once get in each
  other's way on this machine. The same was seen at the end of the tool's run of section 71 (eight whole suites
  at once: two hours).
- Nothing more is gained from more workers than the longest file allows: `tests/test_s1a_run.py` took 627 s and
  `tests/test_s2_5_part2.py` 546 s.
- It is not the same check as the suite: a file run alone in a copy does not meet what the files before it left
  in the tree, and that has mattered once (section 21). One measurement, eight workers only.

Whether such a run is made a tool of the repository, with tests of its own, is the owner's to say; until then
the suite is run as it was.

### What is left

Of round 2, the owner's word for the board, in the order section 69 gives. Nothing else is wanting on the host.

## 73. Round 2 on the board, its first step: `s4_4c1` made again with the new image — the same (2026-12-14)

**The owner, 2026-12-14**: the eight commits are pushed (`origin/main` is `13117a3`); and "the device is on line;
look it over, it may go on the board". I read that as the word for the first of the board's steps in the order
of section 69, and for that step alone — as the same words were read for part 1 of round 1 (section 67). The
word for the run on the second frame is not given.

### Before the board, on the host

- The image in the build is the one section 69 names: 23,940 bytes, sha256 `0276edae…86d3`, and the set
  `s4_4c1` in the build declares it.
- `host/s4_4c_again.py` with nothing made yet: the stored run of 2026-12-11 taken again, a run that passed;
  "not made".
- **A rehearsal of the storing**, in a scratch copy of the tree: the twin's run of the set put where the board's
  would be stored, and the three test files that read every stored run. `tests/test_status_seen.py` and
  `tests/test_evidence_audit.py` failed in their counts and in nothing else; `tests/test_board_evidence.py`
  passed. (The twin's run against the board's stored run is "halted", for the reasons section 69 gives; it was
  made for the counts.)

### The run

- **Precheck**, 18:41:09Z to 18:41:13Z: read-only commands and one reset — U-Boot as before, the card's
  `s2a.bit` of `0x1fcc13` bytes, one SPL banner, the model line of the EBAZ4203, `INT_STS` `a802000a`.
- **`host/s4_4c_again.py --dir evidence/s4_4e_round2_again_17A6 --go`**, 18:41:19Z to 18:43:34Z, exit 0: the
  tool's own reset, then the run script with the set `s4_4c1` and the new image. PASS, no stop, no problem; 94
  records; 47,606 words in 24 pieces, none asked for twice; no restart; `INT_STS` afterwards `50033004`.
- **Stored as it came** (`26b114e`): of the run only the run script's lines, the tool's line and the consoles'
  fault words had been looked at; the two tests that count the stored runs were brought forward by the one run
  (331 runs; 140 that record the status after a read, 95 with bit 5) and passed. The result was read after that
  commit.

### What it gave: the same

Both runs — the stored one and this — taken from their files and judged again from their raw words, each
against its set (`evidence/s4_4e_round2_again_17A6/again.json`, `RESULT.md`). The set is the stored run's but
for the three words of the image, and the image is another.

- **Each of the nineteen things held is the same**: what the design read, the frames against the base, bit 5 and
  the records it showed after, the table, the two writes, the registers, the write block, the lists, the
  verdict; of each of the 94 records its address, kind, operation, code, state, value and the checksum of its
  frames; of a write's record the entry of the list, the guard's word, that the stream was sent and the checksum
  of the stream; every word of the header and of the design's side that is not of the moment.
- **Of the moment**: the stack pointer, `1eacaaa8` in the stored run and `1eacaaa0` in this — eight bytes lower
  with the new image, the three other words of the processor the same; the design's counter (largest step
  3,328,897; the bound is 2^24); the polls of a transfer, another number in 82 of the 94 records; the two status
  words of a record the same in all 94.
- **Bit 5** after the five records said, and the listing of the status is the stored run's word for word.

So the new image, given a set of the first form, did on the board what the image before it did. It shows
nothing of a block of the second form — that is what the next two steps are — and not that a stop of the old
image is still a stop, which is held on the twin.

**Two write streams more**, to `0x00001821`: 1,549 since S4.1.

### After the run

- `expected_s4_4c1.json` kept with the run. **It was copied from the build after the run**, where the chains
  copy their sets before: the tool takes its set from the build and keeps the image only. That the copy is the
  set of the run is held by the test: the run's record is held to it, and the assessment made with it is
  `again.json` as the tool wrote it. A tool that makes a run should keep the set as it keeps the image; that is
  a change to `host/s4_4c_again.py`, which has no further run to make, and is noted for the tools of S5.
- `status_seen.json`, `RESULT.md`, and a test of the stored directory
  (`tests/test_board_evidence.py`, `test_run_1_of_s4_4c_made_again_with_the_image_of_round_2`).
- **The whole suite was not run on this tree** — the owner, 2026-12-14: not once more. It was begun and stopped
  three minutes in. Run instead, with the board idle, the three test files that read every stored run:
  `tests/test_board_evidence.py` and `tests/test_status_seen.py`, 61 tests, and `tests/test_evidence_audit.py`,
  8 tests — all passed. Since the last whole suite (`250f314`, section 72) nothing of a program is changed: the
  changes are stored records, documents, the counts of two test files and the one new test.

### What is left

The board's next step in the order of section 69 is `s4_4es`, the run on the second frame: four writes of one
cell of the RAM, under `s2a`, the first run with a block of the second form. It waits for the owner's word.
Then the six runs for the 140 places, the first of them alone.

## 74. Round 2 on the board, its second step: the run on the second frame — not written, as said (2026-12-14)

**The owner, 2026-12-14**, on section 73: "`s4_4es` may go"; and the whole suite is not to be run once more
(section 73 says what was run instead). No word on the push of the two commits of section 73, and none for the
six runs of the places.

### The run

- **Before it**: the set and the image kept in `evidence/s4_4e_round2_second_frame_17A6/` — before the run, as
  the chains do. Precheck 18:55:26Z: one reset, one SPL banner, `INT_STS` `a802000a`.
- **`host/s1a_run.py --stage s4_4es --go`**, 18:55:35Z to 18:58:36Z, exit 0. PASS, no stop, no problem; 152
  records; 78,502 words in 39 pieces, none asked for twice; no restart; `INT_STS` afterwards `50033004`.
- **Stored as it came** (`bf0ab62`), with the counts of the two tests brought forward (332 runs; 141 that record
  the status after a read, 96 with bit 5); which answer the run gave was read after that commit.

### What it gave: `not_written`, which is what was said beforehand

| write | the stream | what came out |
|---|---|---|
| 0 | at `0x00401220`; its second frame, `0x00401221`, with word 62, bit 31 (cell 9) turned over | reading C is reading B in every bit; the design read every cell as loaded; the 72 frames the first state's |
| 1 | the same | the same |
| 2 | at `0x00401221`; its first frame with the same bit turned over | kept: the design read cell 9 otherwise and no other; one bit of the 72 frames other, the bit sent |
| 3 | at `0x00401221`; the bit turned back | kept: all as at the start |

- At writes 0 and 1 reading C is other than what was sent in the one bit the block names, and in no other.
- Bit 5 after the 14 records said: ten readings of the shift registers' two frames, and four readings that take
  in `0x00401221` while the bit stood after write 2. After no record of writes 0 and 1.
- The design's counter never stood (largest step 3,352,906); no edge of INIT.

**So the question section 64 left (its point 14) and section 68 took into round 2 is answered for this place:
a stream of two frames leaves its second frame unwritten.** Of the streams sent before round 2, each of which
carried its second frame as read: what they show of the frame at their address stands; of the frame after it
they show nothing. Not shown here: another column, a column's edge, a stream of more than two frames, the
frames of the shift registers, and why.

**This is also the first run on the board with a block of the second form** — a flip in the second frame of a
stream and a bit named for reading C. The image took it, sent the stream the plan gives, and held reading C in
every bit but the one named.

**Four write streams more**: 1,553 since S4.1.

### After the run

`RESULT.md`, `status_seen.json`, and a test of the stored run (`tests/test_board_evidence.py`,
`test_the_run_that_asked_whether_the_second_frame_of_a_stream_is_written`), which judges it again from its raw
words. Run with the board idle: `tests/test_board_evidence.py` and `tests/test_status_seen.py`, and
`tests/test_evidence_audit.py` — passed. The whole suite was not run, as in section 73.

### What is left

The six runs for the 140 places (section 69): `host/s4_4e_chain.py --round 2 … --part zero`, the first run
(`s4_4ez4`, 12 writes) alone, committed and read; then `s4_4ez5`; then the four runs of the inverted places.
Each waits for the owner's word. And the push of the four commits since `13117a3`.

## 75. Round 2 on the board, its third part begun: the first of the six runs — its six places as said (2026-12-14)

**The owner, 2026-12-14**, on section 74: the four commits may be pushed — done, `origin/main` is `586db65`; and
"`s4_4ez4` may go". No word for the five runs after it.

### The run

- **Before the board**: the chain's command without `--go` — round 1 of the part taken again from its files,
  nothing wanting; nothing stored of round 2; "go on".
- **Precheck** 19:10:59Z: one reset, one SPL banner, `INT_STS` `a802000a`.
- **`host/s4_4e_chain.py --round 2 --round1 evidence/s4_4e_round1_part1_17A6 --part zero --dir
  evidence/s4_4e_round2_part1_17A6 --go --max-new 1`**, 19:11:09Z to 19:14:12Z, exit 0: the chain's reset, then
  the one run, `s4_4ez4`. PASS, no stop, no problem; 144 records; 76,286 words in 38 pieces, none asked for
  twice; no restart. The chain: "6 of 6 places as said beforehand, bit 5 as said — go on".
- **Stored as it came** (`0aad600`), with the counts of the two tests brought forward (333 runs; 142 that record
  the status after a read, 97 with bit 5); read after that commit.

### What it gave

The six places of `0x00001821`, word 40, that read as they are and that round 1 left out — cells 7, 15, 23, 39,
47 and 55, each with the other place of its cell, inverted, one bit lower in `0x00001822`. Twelve writes, each
whole. Of every place:

- the bit at the place 0, then 1 after the first write, then 0 after the second;
- **reading C other than reading B in two bits — the place and the other place of its cell — and other than
  what was sent in one, the bit the write names**; in no bit that is not named;
- the design read the place's own output turned and no other; after the second write every output zero.

With the last place (cell 55) turned over the 72 frames were other than the base in the two bits said; after
the write back in none. Bit 5 after the 19 records said — every reading of `0x00001821` with a place standing
turned over. The counter never stood (largest step 3,353,118); no edge of INIT.

**That is what section 63 said of the twelve, for six of them.** The other place of a cell was sent as it was
read, in the stream's second frame, and read turned afterwards. Section 74 found a second frame not written, at
one place of another column; neither run shows how the other place comes to turn, and nothing here says.

**Twelve write streams more**: 1,565 since S4.1.

### After the run

- `expected_s4_4ez4.json` kept with the run — **again copied from the build after the run, not before**
  (section 73 has the same of the run before last). The chain keeps the image and not the set; the copy is held
  by the test, as there. For the five runs to come the sets are copied before the chain is started.
- `RESULT.md` (brought forward as the runs are made), `status_seen.json`, and a test of the stored chain
  (`tests/test_board_evidence.py`, `test_the_runs_of_round_2_that_wrote_the_places_round_1_left_out`).
- Run with the board idle: `tests/test_board_evidence.py`, `tests/test_status_seen.py` and
  `tests/test_evidence_audit.py` — passed. The whole suite was not run (section 73).

### What is left

`s4_4ez5` — the six places of word 41, the same kind — and then the four runs of the 128 inverted places, 64
writes each, of which what was said beforehand is that no write stays. Each waits for the owner's word. With
`run00` committed the chain goes on from run to run as long as each is as said; how many runs a word covers is
the owner's to say.

## 76. Round 2 on the board, complete: the five runs after the first — all 140 places as said (2026-12-14)

**The owner, 2026-12-14**, on section 75: the two commits may be pushed — done, `origin/main` is `8d9df1f`; and
"go on yourself, the five runs at once".

### The runs

- **Before the board**: the sets of the five runs copied from the build into the chain's directory — before the
  chain was started, as section 75 said. The chain's command without `--go`: one run stored, "go on".
- **Precheck** 19:28:25Z: one reset, one SPL banner, `INT_STS` `a802000a`.
- **The chain with `--go`**, 19:28:34Z to 19:59:50Z, exit 0: run after run, each after the chain's own reset —
  `s4_4ez5` (12 writes), then `s4_4ez6` to `s4_4ez9` (64 writes each). Each PASS, no stop, no problem, no
  restart; each "as said beforehand, bit 5 as said"; the chain "complete" after the last. Two pieces of the
  pulls came short the first time (one in run 6, one in run 7) and were whole the second.
- **Stored as they came** (`97337e6`), with the counts of the two tests brought forward (338 runs; 147 that
  record the status after a read, 98 with bit 5); read after that commit. The test of this chain in
  `tests/test_board_evidence.py` stood at one run and did not pass on that commit; it is brought forward here.

### What they gave

| run | the places | what came out |
|---|---|---|
| 5 | the six of `0x00001821`, word 41 that round 1 left out (cells 71, 79, 87, 103, 111, 119) | as run 4: the write kept; reading C other than what was sent in the one bit named, the other place of the cell; the design read that output turned and no other; back after the second write |
| 6, 7 | the 64 inverted places of `0x00001820`, words 40 and 41 | no write stays |
| 8, 9 | the 64 inverted places of `0x00001822`, words 40 and 41 | no write stays |

Of every one of the 128 inverted places: the bit at the place 1 before and after each of its two writes;
reading C is reading B in every bit of the two frames — other than what was sent in the place, which the write
names, and nowhere else; the design read every output zero in every set of readings; the frames read with a
run's last place "turned over" are the base. **Bit 5 after no record** of the four runs, which is what was
said. Four cells have two inverted places in one word (the outputs 0, in `0x00001822`); each of the two was
written and neither kept it.

**All 280 writes of the six runs whole, and all 140 places as section 63 said beforehand.** The description of
the two rounds (`evidence/s4_4e_round2_part1_17A6/srl_write_map.json`): 256 places, 256 as said — 116 alone
(round 1), 12 beside, 128 inverted; 128 kept the first write and the design read their output otherwise, 128
did not and it did not.

**What S4.4e shows, the two rounds together**: a place that reads its output as it is takes a write through the
configuration port and the design reads it (128 of 128; 116 of them from both values). A write to a place that
reads its output inverted does not stay (128 of 128, with the registers all zero). Where a read could see it —
fourteen cells — the inverted place of a cell turned with the place written, though the stream carried it as
read. Not shown: why; the inverted places with the registers all one; how the other place comes to turn.

**268 write streams more**: 1,833 since S4.1 — 286 of them in round 2.

### After the runs

- `RESULT.md` written anew for the six runs; `status_seen.json` over the six verdicts; the test of the stored
  chain brought forward to the complete chain and its description
  (`test_the_six_runs_of_round_2_that_wrote_the_other_140_places_of_the_shift_registers`).
- Run with the board idle: `tests/test_board_evidence.py`, `tests/test_status_seen.py` and
  `tests/test_evidence_audit.py` — passed.

### What is left of S4

1. **The whole suite on this tree.** It was last run on `250f314` (section 72). Since then: seven stored
   directories of runs, the counts of two test files, four new tests of stored runs, and documents; no program
   of the host or the prober is changed. The owner said on 2026-12-14 that it was not to be run once more
   between the board's steps; with the board's work of S4 at its end I put it to the owner again, before S4 is
   called closed.
2. **Closing S4** is the owner's word (section 71). S4 is not graded (section 13, point 12).
3. S5 has no plan yet. It is to carry, as a named item, the sample of SLICEM sites written from the write side
   (section 71).

## 77. S4 is closed (2026-12-14)

**The owner, 2026-12-14**, on section 76: the two commits may be pushed — done, `origin/main` is `7394d0b`; the
whole suite is to be run once, as one run; "if it passes, S4 is closed".

### The whole suite

On `7394d0b`, the tree as pushed and clean, as one run, with the board idle: 20:45:00Z to 21:25:47Z, exit 0 —
**2,252 tests, OK**, 2 skipped (the two that skip where part 1 of S2.5 is stored; a checkout of the database
lies beside the repository and the tree is a git checkout, so the three others that can skip did not). That is
the 2,249 of section 72 and three more.

**Two things section 76 said wrongly of what changed since the suite before it**: the tests of stored runs
added are three, not four (`s4_4c1` made again, the run on the second frame, the chain of round 2 — the last
written once and brought forward once); and the stored runs added are eight, in three directories of
`evidence/`, not "seven stored directories".

### S4 is closed

By the owner's word, the suite having passed. What S4 was for (`proposal.md`, the table of stages): the first
write to configuration memory, changing only bits that S2 located, each write read back.

**What S4 shows**, each on the board `17A6`, under the design `s2a`, with what the design itself reads as the
witness:

1. **A frame sent back as read changes nothing** that the prober can read (S4.0, S4.1).
2. **The 256 cells of one site of LUT RAM are where S2.3 put them**: each bit written from 0 to 1 and back and
   from 1 to 0 and back, the design reading the change at that cell's address and at no other (S4.2, S4.3).
3. **A write of one bit changes nothing else in block type 0**: all 3,864 frames read before, with two bits
   turned over, and after (S4.4a). Four bits of one frame may stand turned over together (S4.4b).
4. **Of the 256 places S2.4 gave the shift registers' outputs, the 128 that read the output as it is are
   where a write goes in**, and the design reads it; after a shift the value is at the next output (two
   places; S4.4c, S4.4d, S4.4e). **A write to one of the 128 that read it inverted does not stay** (S4.4c; round 2 of S4.4e,
   with the registers all zero). The description: `evidence/s4_4e_round2_part1_17A6/srl_write_map.json`.
5. **The second frame of a write's stream is not written**, at the one place asked (section 74).
6. **Bit 5 of the status** shows after some reads and is a function of what was read; a rule made from stored
   runs said beforehand after which records it shows, and was right in every run of S4.4e. No result leans on
   it.

**What S4 does not show**: why an inverted place keeps no write, or what the places of a cell are to each
other; an inverted place with the registers all one; the second frame of a stream anywhere but at one place;
what raises bit 5 or what the device computes for it; anything of a site other than those of `s2a` — one site
of LUT RAM and the sites of four shift registers; anything of an ordinary LUT, of routing, of a flip-flop
written from the write side, or of a second device. No position was found in S4, and nothing of
it was graded.

**The numbers**: 1,833 write streams, 2026-12-05 to 2026-12-14, every one to a frame in which S2 found cells,
every one changing one bit or none (two of them in their second frame, which was not written).

### What goes on from here

- **S5** (ordinary LUTs of SLICEL sites, then pin connectivity) is not planned. Its plan is to carry, as a
  named item, the question S4.4f would have asked: a sample of SLICEM sites written from the write side — one
  site of each column of sites at least, the columns X10 and X12 among them (section 71).
- Open and not S4's to close: what raises bit 5; the second device.
- The plan of S4 ends here. A later finding about S4 goes into the plan of the stage that finds it, with a
  line at the head of this file.
