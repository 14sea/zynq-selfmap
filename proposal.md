# zynq-selfmap — proposal (draft v0.3, 2026-11-13)

v0.3 folds in the owner's decisions of 2026-11-13 (section 12). The proposal itself has not
changed since. While the work went on, notes with a date were added to it — where the work
stood, in the stage table of section 7, at the risks of section 10 and the open questions of
section 11. On 2026-12-14 those notes were moved to `docs/proposal_notes.md`, each as it was.
Where a note stood, a line marked *Status* is left; it says where the matter stands now and
is no part of the proposal.

**Where the work stands (2026-12-29).** S0 to S3 are done: the census of the frame addresses
(S1b), the places of LUT RAM and of shift registers (S2) and of flip-flop state (S3). Each was
graded against prjxray-db at its end: nothing that was measured differs; one rule of S3 is wrong
at 700 sites that were not measured. S4, the first writes, ran from 2026-12-05 and was closed on
2026-12-14: 1,833 write streams, each read back, each changing one located bit or none. S4 is
not graded, because it finds no new position. S5, the LUTs of SLICEL sites, ran from 2026-12-15
and was closed by the owner on 2026-12-21 (`docs/s5_plan.md`): each of the 32,768 cells of 512
LUTs has one position, and one rule gives the positions at all 128 sites; 44 cells of LUT RAM and
344 cells of SLICEL LUTs were written, each read by the design; the connections between 64 LUTs of
a second design were found through their pins, all 384 inputs as the design has them. S5 was
graded on 2026-12-21: nothing that was measured differs. On 2026-12-28, ahead of S6, its rule was
held to the database at the 2,772 sites that were not measured, and nothing differs: at 2,172 of
them it gives the database's place for every cell, and at the other 600, where it names no column
and gives no place, each part of it that needs none holds (`docs/s5_plan.md`, section 30). By measurement 62,960 of the 16,625,408 bits of block types 0 and 1 are
located (the count of S5, before block RAM; S6 made it again: 2,274,800 with block RAM). S6, the last stage, used no board; the
owner closed it on 2026-12-29, and the project with it. Its report is `docs/report.md`.
Block RAM, the stage "BRAM" (`docs/bram_plan.md`), was agreed on 2026-12-21 and closed by the owner on 2026-12-28 (section 72
there). Its reading part gave one place in configuration memory for each of the 2,211,840 cells of the device's block RAMs, in
two designs, each confirmed on the device; both tables were graded against prjxray-db on 2026-12-25, and nothing differs.
Reading the frames changed no cell; it moves outputs of the memories, and a design that reads its memories meanwhile is given
a wrong word now and then. Its write side, 2026-12-26 to 2026-12-28: a frame sent with one cell changed and all else as it was
read is not taken by the memory; sent with one bit more as zero — a bit that is no cell and reads one, one for each pair of
memories in a frame — the cell keeps the write: 974 writes of 974 sent at the frame of their cell, on 486 cells of all 120
memories of the second design. The question that led to that bit came with a hint from a paper on another family of devices;
the evidence is this device's alone, and each result says both (section 47 there).
The second board, step 4 of the roadmap ("B2", `docs/second_board_plan.md`), was agreed on 2026-12-28 and run that day:
fifty runs of sets that `17A6` had run, on a second die, the EBAZ4203 `F8B3`, started from the same card. Each holds to
its run of `17A6`: every frame that was read is bit for bit the same, 28,975 of them; the search of S5.1, made again from
nothing, finds the same 32,768 candidates; 134 writes were kept; and a write to block RAM without that bit was not kept,
as on `17A6`. The result is half-open — to the second die the tables of `17A6` are the database — and nothing of the
second die was held to prjxray-db. The owner closed the step on 2026-12-29. `README.md` has the status
table and a summary of the results, `docs/results.md` the results in detail, and the plan of
each stage (`docs/`) its record.

## 1. In one sentence

Let a Zynq-7010 find out, **without consulting any bit database**, which bits of its own PL
configuration memory are what, write the result down as a structure description that carries
its evidence, and only afterwards grade that description against existing data.

The prober is a program running on the PS. It reads the PL configuration through PCAP and
drives a small probe circuit in the PL.

## 2. Scope

In scope:

- A census of the configuration frames that actually exist on the device (the device is the
  authority, not any list).
- Locating the memory-like bits: LUT RAM, shift registers, flip-flop state. Block RAM last.
- Locating the content bits of ordinary LUTs, then LUT-level read-modify-write with
  read-after-write verification.
- Connectivity as seen through LUT pins (which LUT output reaches which pin of which LUT).

Out of scope:

- The meaning of routing switches, I/O, clocking and configuration-centre bits. They can only
  be found by writing unknown bits blind, which risks multiple drivers, and an arbitrary wire
  cannot be observed from inside the device.
- Interpreting bitstream files. The initial design is built by Vivado and loaded; after that
  it is opaque.
- Any other device. This project is limited to the XC7Z010. A no-PS device such as the
  XC7K70T would be a separate project with its own access path; nothing here is designed
  for it.
- Any claim of being first (section 9).

*Status (2026-12-28):* nothing of routing, I/O, clocking or the configuration centre was written. One kind of bit whose meaning
is not known was: the 32 bits that lie between the cells of two block RAMs in a frame of their content, in the stage on block RAM
and on the owner's decisions. The note of that day at section 10 has what was sent and what came of it.

## 3. The closed-book rule

During probing the prober and its author **may use**:

- Official documents: UG470 (frame format, FAR, commands, readback), UG585 (PCAP).
- The source and constraints of our own probe design (what we placed, and on which site).

During probing they **may not use**:

- prjxray-db or any third-party bit database.
- Vivado's logic location file (`.ll`), essential-bits files, mask files.
- Differencing of bitstream files.

*Status (2026-12-21):* for the stage on block RAM the owner added UG473, the vendor's guide to these memories, to the
official documents that may be used (`docs/bram_plan.md`, sections 9 and 10, point 17).

*Status (2026-12-26):* one question of the stage on block RAM — whether a bit that is no cell decides if a memory takes a write —
came with a hint from a paper on another family of devices, which is neither an official document nor a database. The owner's
ruling (`docs/bram_plan.md`, section 47.6): it is said honestly, and where the answer was not read it is still closed-book; of
each such result two things are said and kept apart — where the question came from, and where the evidence comes from. Nothing
of that paper's device is in any program or stands for a measurement.

Used **afterwards, for grading only**: what prjxray-db (zynq7) already contains. Grading results
are recorded separately and never edited back into the probed description. No bitstream is
parsed on the host and no Vivado report file is used, not even for grading (owner, 2026-11-13):
the method is meant to carry over to parts where neither is practical, so nothing may lean on
them. Where no open database exists, a result stands on the device's own evidence alone.

Every result is labelled as one of:

- closed-book: rests on observations made on the device only;
- half-open: also uses "what value our own design put there".

*Status (note of 2026-11-26):* read by the words above, two things in what S2 stored are
half-open — which site a place of S2.5 belongs to, and the predictions of S2.4 and S2.5. The
stored descriptions say `closed-book` and are left as they were stored.

## 4. The structure description

zynq-fabricmap's structure description is used as it is. `schemas/self_map_v2.schema.json` is
a byte-for-byte copy (provenance in `schemas/IMPORT.json`); it is not edited here.

- Coordinates: `FAR/word/bit`.
- Per entry: the address, its relation (which LUT, which INIT position), a confidence
  (0 contradiction, 1 decoded from the code probes only, 2 confirmed by a single probe), a
  state (unknown / decoded / confirmed / no effect / contradiction), the transition actually
  observed, and the record numbers it rests on.
- Interaction edges between entries, and the binding of a map to the run that produced it.

That schema describes LUT content, which is what S2, S4 and S5 produce. The mirror image of
fabricmap's B1 applies: B1 set configuration bits and observed function; here user logic sets
the content and configuration readback is observed, with the same code probes followed by
single confirmations.

Two things it has no place for are recorded beside it, in documents modelled on it and added
only when their stage is reached: the frame census of S1 (which addresses exist, block type,
whether readback is stable) and flip-flop state (S3). The copied schema is never extended in
place.

*Status (notes of 2026-11-19 and 2026-11-22):* the frame census is written (`census/`). For S2
the owner changed the first sentence of this section: what S2 finds is written in documents of
this project's own, modelled on the copied schema, and nothing is written in the copied
schema's form in S2 (section 12, the last entry). *2026-12-29:* the documents of the description, 24 files, are
named in one index, `description/index.json`, with a guide beside it (`docs/s6_plan.md`, section 18).

## 5. The prober

- **Where it runs.** A bare-metal program on the PS of an EBAZ4203. The board boots from a TF
  card into the U-Boot already used on these boards; U-Boot loads the probe bitstream
  (`fpga loadb`) and the prober from the card and starts it.
- **What it starts from.** The PCAP readback sequence that zynq-psmap derived from UG585 and
  verified on this die (two unidirectional DMA commands), moved from "the host issues it
  word by word through U-Boot" to "the PS program issues it".
- **Who decides.** The prober chooses what to read and in which order. The host prepares the
  card, starts the run and collects the results.
- **No bitstream is interpreted or generated.** The one bitstream involved is the probe design,
  built by Vivado and loaded as an opaque file; its hash is recorded only to say which design
  was loaded. What the prober sends to PCAP are short configuration command packets it builds
  itself from UG470 (synchronisation, a frame address, a read command), and from S4 on frames
  it has just read from the device and changed.
- **Where results go.** Raw readback is kept in DDR and saved whole to the card; the UART
  carries progress and a digest of every saved block. Nothing is summarised before it is
  saved.
- **Separation.** The probing logic does not call PCAP directly; frame access sits behind a
  small interface so that the same logic runs on the host against recorded or simulated
  frames. This is for testing, not a commitment to other devices.

## 6. Discipline

Lighter than zynq-fabricmap's ruling-per-session regime. Four fixed points:

1. **The program is checked for safety before it runs — by rule, not by enumeration.** A
   census of unknown frames cannot be dry-run as a fixed list: where the prober goes next
   depends on what the device answers. So the check is on the *form* of what the prober can
   send and on an *envelope* it must stay inside:
   - every device access goes through a few helpers; the same source compiled for the host
     logs each access, and a test holds the log to an allow-list written in the test, not
     derived from the source;
   - configuration command packets are produced by one generator whose only free parameters
     are the frame address and the length; a real packet parser (not a word-by-word pattern
     match) checks that for any parameter value a read-only stage can only produce
     read commands — no WCFG, no FDRI, no GRESTORE, no IPROG, no register outside the list;
   - the host gives each run an address envelope and budgets (frames, time, anomalies); the
     prober chooses freely inside it and refuses to step outside. The envelope is a safety
     limit and may be drawn with any knowledge; it restricts where the prober may go, not
     what it may conclude, so it does not break the closed-book rule;
   - the same rules are enforced again inside the prober at run time, and after the run the
     host replays the logged packets through the parser;
   - the board image is inspected for what a host run cannot show (the register U-Boot
     reserves, privileged instructions, sections that would need startup code), and its
     sha256 goes into the run record. An image whose hash was not checked is not run.
2. **The closed-book rule** of section 3, including a check that the prober's build inputs
   contain none of the forbidden sources.
3. **All raw readback is archived**, unmodified, with digests, before any interpretation.
4. **Grading happens afterwards** and is kept apart from the probed description.

A stage that writes configuration memory (S4 onwards) additionally needs the owner's go-ahead
once, when that stage is first reached.

*Status (notes of 2026-11-26 and 2026-12-05):* the go-ahead was given on 2026-12-05, for S4 as
`docs/s4_plan.md` plans it; every board run still needs the owner's word for its step. The
captures of S3 are a class of their own: the device writes cells of configuration memory at our
request, though no frame is sent. They were allowed on the owner's word for each step, made by
`CAPTUREE2` in our own design, and never followed by GRESTORE.

**Small first, then wider.** Every stage starts on a small range where the answer is already
known from our own earlier board work (the frames zynq-psmap read on this die), to confirm the
method. The envelope is then widened in steps — one column, one row, one block type, the
device — and each step is reviewed before the next.

**Anomalies (proposed; the owner raised both halves).** An anomaly is recorded with everything
needed to analyse it (the packet sent, the raw reply, the status registers) and then one of
two things happens:

- *record and skip* when the configuration interface is still healthy — checked by re-reading
  a fixed reference frame and comparing it with its first reading, and by the status
  registers. The run continues and the host analyses all recorded anomalies at the end;
- *stop and report* when that health check fails, when a transfer does not complete, when
  PCFG_DONE drops, or when the anomaly budget of the run is used up. Data taken after a failed
  health check would not be trustworthy, and continuing could hide the cause.

*Status (note of 2026-11-19):* the first stages do this. The walk, from S1b.1 on, is narrower:
it takes no anomaly budget and stops at the first anomaly.

## 7. Stages

| stage | content | writes configuration memory? | output |
|---|---|---|---|
| S0 | Host only: the frame-access interface, the schema, the safety checker, tests; the PCAP readback sequence copied from zynq-psmap | no | a testable skeleton |
| S1a | Read-only, small: the prober reads the few frames zynq-psmap already verified on this die and must reproduce them | no | the method confirmed on a known range — *Status: done 2026-11-13, PASS* |
| S1b | Read-only census, widened in steps: walk the FAR space; record which addresses exist and how many frames each block type has | no | the frame list, compared afterwards with prjxray's 5144 — *Status: done, graded, and closed by the owner on 2026-11-20: 5,144 addresses, nothing differs; block type 2 has 112 more, every frame all zero* |
| S2 | LUT RAM location: the probe circuit writes known patterns into LUT RAM through user logic; read back; find where the patterns land. Also settles the readback mask (GLUTMASK) and the bit order of shift registers | no (only user logic writes) | bit table for SLICEM LUTs (closed-book) — *Status: done in six steps and graded on 2026-11-26: nothing differs* |
| S3 | Flip-flop state through GCAPTURE | no | flip-flop bit table (closed-book); optional — *Status: done in five steps, graded, and closed by the owner on 2026-12-04; the capture is made by `CAPTUREE2` in the design, not by GCAPTURE; no measured place differs, and the rule is wrong at 700 sites that were not measured* |
| S4 | LUT-level read-modify-write with read-after-write, **writing only bits that S2 located** | yes | the first configuration write; confirms the located bits are LUT content — *Status: done, 2026-12-05 to 2026-12-14, and closed (`docs/s4_plan.md`, section 77); a device takes whole frames, so only located bits are changed and every other bit of a frame is sent as it was read a moment before* |
| S5 | Ordinary LUTs (SLICEL): known INIT values with locked pins in our design, searched for in readback; then pin-connectivity probing | yes | bit table for SLICEL LUTs (half-open); a connectivity graph — *Status: done in six steps on the board, 2026-12-16 to 2026-12-21, graded, and closed by the owner on 2026-12-21 (`docs/s5_plan.md`, section 27); nothing that was measured differs from the database; the rule's places at sites that were not measured were held to it on 2026-12-28, ahead of S6, and none differs (section 30 there); the graph is that of the project's own probe design, held to the design's nets* |
| BRAM | *(a row added by a note of 2026-12-21; the scope, section 2, has "Block RAM last", and this table had no row for it. The stages are not numbered again: it comes after S5 and before S6.)* Block RAM: a probe design writes known contents into its block RAMs; read back; whether the reading leaves the memory as it was, and where the contents land | no (only user logic writes); a write to a located cell would be a proposal of its own | bit table for block RAM (half-open) — *Status: plan agreed by the owner on 2026-12-21 (`docs/bram_plan.md`); the reading part, BRAM.0 to BRAM.4, done on the board by 2026-12-23 (sections 11 to 21 there): a place for every cell of the design, confirmed on the device, not graded; the two halves of a site and the other widths of a port, BRAM.5 to BRAM.10, done on the board on 2026-12-24 (sections 23 to 28 there): 24 runs, a place for every cell of the 120 halves of the second design, not graded; three runs more on 2026-12-25 (sections 30 to 33 there): a read moves the outputs of the memories with a cell in the frame after its last; graded against prjxray-db on 2026-12-25 (sections 34 to 38 there): all 2,211,840 cells of both designs agree and the database has no line of content that is not in the table; the write side agreed on 2026-12-25 and its host side built (sections 39 to 42 there); on 2026-12-26 five frames sent back as read unchanged, two cells not keeping a write, and an experiment outside the plan in which the cell kept it once a bit that is no cell was sent as zero (sections 44 to 47 there); the write side made again with that bit, agreed on 2026-12-26 (sections 48 and 49 there): a search over the 32 bits between the cells of two memories, in which a cell kept its write for that one bit alone (sections 56 to 67), and on 2026-12-28 seven cells turned over and back and a sample of 480 cells, four of each of the 120 memories — 974 writes of 974 kept where the stream was sent at the frame of the cell (sections 69 to 71); **closed by the owner on 2026-12-28** (section 72 there)* |
| S6 | Grading against prjxray-db; the report | no | a list of differences — *Status: closed by the owner on 2026-12-29, and the project with it; each stage was graded at its own close; the list and the report are `docs/report.md` (`docs/s6_plan.md`)* |

S1–S3 never write configuration memory. They are finished and reviewed before S4 is decided.

*Status:* what stood in the cells of this table until 2026-12-14 is in `docs/proposal_notes.md`.

## 8. Equipment

- Board: EBAZ4203 `17A6` (XC7Z010, TF-card boot). The stages above carry no risk of damaging
  the board. A 4203 keeps no state on the board itself; this project uses **its own TF
  card** and leaves the card and saved environment of other projects untouched.
  *Status (2026-12-29):* a second EBAZ4203, `F8B3`, made the runs of step 4 of the roadmap, started from the
  same card (`docs/second_board_plan.md`).
- The EBAZ4205 is not used (it is the reference board).
- Tools: Vivado 2025.2, to build the probe design and for nothing else; an ARM bare-metal
  toolchain for the prober.

## 9. Prior work, and what can be claimed

From the search as of 2026-11 (notes kept outside this repository):

- On-chip readback has precedent: a soft core reading flip-flop state through ICAP
  (Morales-Villanueva and Gordon-Ross, FCCM 2013); a hard core reading LUT RAM through ICAP
  (Jozwik et al., IJRC 2013); a Zynq ARM core reading and writing block-RAM frames through
  PCAP (Hofmann et al., XBERT, FCCM 2021).
- In every paper read, bit positions came from vendor-tool differencing, the vendor's `.ll`
  file, or the authors' offline analysis (Ziener 2006; Ceschia 2003; Bellato 2004; Kalte and
  Porrmann 2005; Choi and Yoo 2020; Attia and Betz 2020; Kashani et al. 2022).
- Not found: a device locating the bits itself, with no `.ll` and no database, by writing
  through user logic and reading back through the configuration port.

So the only statement available is "not found in a search as of 2026-11", and only for that
combination. Two papers on the list were not read and thirteen candidates were not obtained.

Our own related work: zynq-fabricmap B1 had a board rebuild, closed-book, the map of 292 LUT
INIT addresses — but its address whitelist came from prjxray, and it observed function, not
configuration readback.

This project is engineering and measurement. It makes no claim of a new mechanism.

*Status, 2026-12-14 (the search brought forward to 2026-12; the notes are kept outside this repository):*

- To the first point above: Gomez-Cornejo et al. (Electronics 12(1):102, 2023). On a Zynq-7000
  (XC7Z020) the PS reads flip-flop state back through PCAP after a capture by `CAPTUREE2`, and
  writes changed frames back as partial bitstreams. That is the mechanism of this project's S3,
  and it is near the write of S4. The positions of the bits are taken from the vendor's `.ll`
  file. (Its key sections were read, not every page.)
- Karadağ et al., "SoK: From Silicon to Netlist and Beyond" (arXiv 2603.17883v2, 2026, a
  preprint): a survey of 187 papers on hardware reverse engineering. The sixteen works on
  bitstream formats that it lists find the bit positions on a host computer, by differences or
  correlation of bitstreams made with the vendor's tools. It asks for a measure of coverage —
  which part of a bitstream's bits a work has reversed. This project has not yet worked that
  number out for itself. (Its section on FPGAs, its method and its evaluation of artifacts were
  read; the rest was not.)
- Still not found: a device locating the bits itself.

So the statement is now "not found in a search as of 2026-12", for the same combination and
with the same limits.

*Status, 2026-12-21:* the measure of coverage has a first number. By measurement this project has
located 62,960 of the 16,625,408 bits of the frames of block types 0 and 1, 0.38 %; its rules give
places for 825,296 more that were not measured (`docs/s5_plan.md`, section 25; `host/located.py`).
The count is made again in S6. *2026-12-28:* each of those 825,296 places has by now been held to the
database — in the gradings of S2 and S3, and for the LUTs of SLICEL sites on 2026-12-28
(`docs/s5_plan.md`, section 30) — and none differs. *2026-12-29:* the count is made again, with block
RAM (`docs/s6_plan.md`, section 15; `host/located_s6.py`). By measurement this project has located
2,274,800 of the 16,625,408 bits, 13.7 %: 62,960 of the 12,488,448 of block type 0, 0.50 %, and
2,211,840 of the 4,136,960 of block type 1, 53.5 %. Its rules give places for 825,040 more, each borne
out by the database. The 825,296 above were 256 too many: those had been measured, in S2.4.

## 10. Risks

- S1–S3 do not write configuration memory; the risk is in readback itself. UG470 says reading
  block-RAM content interferes with user functions, and Jozwik et al. report block-RAM
  readback failing in their final system. Block-RAM frames therefore come last, and the probe
  circuit does not depend on block RAM.
  *Status (2026-12-23):* the frames of block RAM were read in 30 runs under a design of 60 memories
  (`docs/bram_plan.md`, sections 15 to 21). No cell changed. An output of a memory can move while its frames
  are read, and a design that read its memories meanwhile was given 173 wrong words of about 7.2 million.
- The effect of reading an unknown block type, or a FAR that does not exist, is untested.
  *Status (notes of 2026-11-18, 2026-11-22 and 2026-11-26):* block types 1 and 2 and the ends of
  rows have been read (section 11, questions 1 to 3). Some reads raise `PCFG_SEU_ERR` in
  `devcfg.INT_STS`. Nothing stopped; the prober records the bit and clears it alone. What raises
  it is not established (`docs/s4_plan.md`, sections 41 to 48, took the question further), and
  nothing rests on it.
  *Status (2026-12-21):* since S5 a rule says beforehand after which reads the bit shows: after a
  read of a frame whose thirteen check bits are not what its content gives, by a map solved from
  frames the device gave (`docs/s5_plan.md`, section 18). It was said beforehand for the 5,231
  records of S5.4 and the 4,032 of the writing part of S5.6, and came so at each. It is held for
  block type 0 only; of block type 1 nothing is known.
  *Status (2026-12-23):* in block type 1 the same map held at each of the 12,728 reads of BRAM.1 to BRAM.4:
  11,868 said and shown, 860 said not and not shown (`docs/bram_plan.md`, sections 18 to 21). On the side that
  raises no bit there were all-zero frames only.
  *Status (2026-12-24):* and at each of the 8,944 reads of BRAM.6 to BRAM.10: 7,718 said and shown, 1,226 said not
  and not shown. The side that raises no bit has frames with cells in it now: with words the host wrote so that a
  frame's check is what its content gives, bit 5 followed none of 258 reads, and with one cell more in some frames
  it followed the 64 reads that deliver them, as said beforehand (BRAM.10; section 28 there).
  *Status (2026-12-28):* and at each of the 8,266 records of the write side's runs BRAM.17 and BRAM.14: 6,098 said and shown,
  2,168 said not and not shown (sections 69 to 71 there).
  *Status (2026-12-29):* the map was held to a published formula in S6: the same word at each of the 3,208 places that
  have one (`docs/s6_plan.md`, section 17).
- From S4 on configuration memory is written, and only at LUT bits that the project located
  itself and that belong to the probe circuit.
  *Status (2026-12-21):* the owner widened this to the content cells of a block RAM that the project located itself
  and that belong to the probe circuit, and to nothing else (`docs/bram_plan.md`, section 10). No such write is planned
  yet; it would be a proposal of its own.
  *Status (2026-12-28):* the writes were proposed and made (`docs/bram_plan.md`, sections 39 to 71), and **they did not stay
  with "the content cells and nothing else"**. A memory takes a frame only when one bit that is no cell — it reads one, and lies
  between the cells of two memories — is sent as zero: each of the 976 writes of BRAM.17 and BRAM.14 sends it so. The search
  that found it sent each of the 32 bits between two memories other than it reads, at one cell on each side of one pair, and
  sent each back before the next (130 writes). Both were the owner's decisions, each on a proposal of its own (sections 48
  and 49, 57 and 58, 60 and 62 there). What the 32 bits are is not known. One run stopped with one of them left as it was sent
  (section 56 there), and the board was switched off and on before it was used again. In the runs that were complete the
  frames read at the end were what they were before the writes, and the design read what the frames say at every point.
- If the PL-side AXI clock is not running, a PS read of the PL never returns and only a power
  cycle recovers. The prober confirms the clock before its first PL access.
- A wedged configuration interface or a hung PS is not damage: power-cycle and continue. Only
  a failed acceptance retest counts as damage.

## 11. Open questions

To be settled from documents or on the board:

1. **Can the whole FAR space be read?** zynq-psmap verified a handful of chosen frames (three
   distinct frames; one FAR read ten times). A full-device read, across block types and row
   boundaries, has not been verified.
   *Status:* block types 0, 1 and 2 have been read whole, by following the addresses the device
   names; a read at `0x01800000` (block type 3) completes. Where the register's address space
   ends is not known.
2. **What happens at a FAR that does not exist?** Zeros, an error, a wrap, or a stuck
   configuration interface.
   *Status:* answered only for the end of a row. The address register stands still for one step
   and then names the next row or block type; a read past the last frame delivers frames of
   zeros, with no error. No address chosen because it should not exist has been read.
3. **What is in block type 010, and can PCAP read it?** UG470 lists it as valid; prjxray does
   not carry it.
   *Status:* PCAP can read it: 112 addresses, two rows of 56 columns of one frame, every frame
   all zero. What it is for is not answered.
4. **Is LUT RAM masked in PCAP readback?** UG470 describes a global GLUTMASK for the 7 series;
   on UltraScale, Attia and Betz had to edit the bitstream to clear per-frame mask bits.
   Untested here.
   *Status:* not masked, on this board and with these designs. Control register 0 reads
   `0x00000501`, bit 8 (`GLUTMASK_B`) set, and the content of LUT RAM is seen.
5. **Must the design be stopped for readback?** Attia and Betz say UltraScale does not support
   readback with clocks running; zynq-psmap's non-perturbation result covers only its few
   frames.
   *Status:* for LUT RAM that is not being written at that moment, no (S2.2). For block RAM the
   reading leaves every cell as it was, but not the design: outputs of memories move while their
   frames are read, and a design that reads its memories meanwhile is given wrong words (173 in
   BRAM.4, 81 in BRAM.9s; `docs/bram_plan.md`, sections 21 and 28), and a read moves the outputs
   of the memories with a cell in the frame after its last frame also (BRAM.9e; section 33). Not
   shown: a RAM written while it is read. Flip-flop state was read after a capture (S3).
6. **Does GCAPTURE work through PCAP, and does it disturb the design?** Never used by us;
   zynq-xpart established only that GRESTORE disturbs a running design.
   *Status:* not asked. S3 made its captures by `CAPTUREE2` in the design, not by GCAPTURE
   through PCAP (section 6).
7. **How are shift-register and LUT-RAM bits laid out within the 64 bits?** On UltraScale the
   shift-register state occupies only the odd bits. For the 7 series this is what S2 is for.
   *Status:* answered for LUT RAM in the form `RAM64X1S` and for `SRLC32E` (S2.3 to S2.5), and
   graded with nothing differing. A memory of 64 cells is a half word in each of four frames next
   to each other. A shift register lies in the same 64 places: each output once as it is, and
   inverted at the next address, which the last output does not have; the first is inverted at
   address 0 also. The order of a shift register's stages is not in the database.
8. **Getting results off the board, and returning to U-Boot.** The earlier PS program on this
   board (zynq-psoracle's, started with `go 0x02000000`) brought its own startup code and
   took the machine over; it never returned. The prober is meant to be a function in U-Boot's
   context that returns, so that U-Boot can save the DDR buffer (this U-Boot has `go`, FAT
   write and ext4 write). `probes/ret2uboot` tests exactly that and nothing else: it prints
   two lines, snapshots PS registers read-only, fills a 64 KiB buffer and returns 0. Its
   pre-run check passes on the host (`tests/test_ret2uboot.py`, 11 tests; five mutants
   killed). **Run on `17A6` on 2026-11-13: it returns cleanly** — three runs in one power-on,
   every value as fixed beforehand, U-Boot intact afterwards
   (`evidence/ret2uboot_17A6_2026-11-13/RESULT.md`). Saving the buffer to the card works too:
   `fatwrite` of the 64 KiB buffer, read back identical after `mmc rescan` and again after a
   reset (FAT partition only; ext4 untried). This question is closed for S1-sized data.
9. **The PS-to-PL path under a bare-metal program.** What is already known, from our own
   earlier work, none of it re-verified for this project:
   - this U-Boot's `fpga loadb` enables the PS-PL level shifters and releases the FPGA resets
     after a load (`zynq_slcr_devcfg_enable()` in its source);
   - on the 4203 the boot loader leaves FCLK0 at 50 MHz (measured on `17A6`); it must still
     be decoded and confirmed, never assumed;
   - zynq-psoracle's PS program read and wrote an AXI-Lite slave at `0x43C00000` on M_AXI_GP0
     from bare metal on this board, and did PCAP readback by DMA;
   - zynq-fabricmap has the eligibility check for the clock path (PLL lock, FCLK0 source and
     divisors) and an AXI-Lite carrier in RTL;
   - the JTAG smoke test of the 4203 names the three registers that let a load "succeed" into
     a dark fabric (PCFG_PROG_B, LVL_SHFTR_EN, FPGA_RST_CTRL).
   `probes/ret2uboot` recorded these registers as U-Boot leaves them on `17A6` (same result
   file): FCLK0 at 50 MHz, all PLLs locked, level shifters on, FPGA resets released, the SLCR
   locked, and the MMU and both caches on. What remains open is whether anything
   differs when the reader is a returning function rather than a stand-alone image (caches
   and DMA buffers in particular).
   *Status:* the path works (S2.1, 2026-11-20). For PCAP readback one thing did differ: with the
   data cache off, a polling loop that stored to the stack while a transfer ran overflowed the
   receive FIFO about once in a hundred reads; a wait that stores nothing has not overflowed
   since.

Decided on 2026-11-13: see section 12.

## 12. Decisions (owner, 2026-11-13)

- Name: zynq-selfmap. This document in English.
- The prober follows zynq-psmap's method but runs on the PS; the TF card may be used.
- Discipline: a safety check of the program before it runs; the closed-book rule; all raw
  readback archived; grading afterwards.
- Board: `17A6`, on the grounds that these stages cannot damage it.
- XC7K70T work, if any, is a separate project. This one is limited to the XC7Z010.
- Exploring without prjxray-db is the point; prjxray-db is the grader, not the teacher.
- The two attack papers that could not be analysed are dropped from the survey.
- Later the same day: zynq-fabricmap's structure description is used as it is; a run starts
  on a small known range and is widened once the principle is confirmed; the safety check is
  by rule and envelope because unknown frames cannot be enumerated in advance; the first
  board test is whether a bare-metal function returns to U-Boot cleanly.
- *2026-11-22:* one of these is changed by the owner for S2: zynq-fabricmap's structure
  description is not used for what S2 finds; a document of our own, modelled on it, is
  (section 4, the note of that day).

## 13. Relation to other projects

- A new standalone directory. No existing project is modified; anything needed is copied in
  with its source commit recorded.
- Sources that may be copied (all our own): zynq-psmap `0bd984f` (the PCAP readback
  sequence, the UG585 discharge, frame-address helpers); zynq-xpart `74208fa` (notes on the
  PCAP/ICAP hand-off).
- zynq-fabricmap's schema is a reference only. Its board time on `17A6`, its card and the
  zynq-psoracle checkout it pins are not touched; the two projects share the board by turns.
