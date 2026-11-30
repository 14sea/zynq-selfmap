# S3.1, the first run: the configuration registers under `s3a` — EBAZ4203 `17A6`, 2026-11-30: PASS

Question (docs/s3_plan.md, sections 5 and 17): what does configuration options register 0 hold
with the design that will make the captures loaded — is its bit 23 (SINGLE) set — and are the
other registers what they were under the two designs read before?

**COR0 reads `0x02003fe5` under `s3a`, the same three times: the word it read under the
carrier and under `s2a` on 2026-11-29. Bit 23 is clear: by the register's own word (UG470's
table 5-31) readback is not single-shot under this design, and each capture loads new values.
No bit is set that the table does not name. IDCODE, CTL0 and STAT are what they were under
both designs — `0x13722093`, `0x00000501`, `0x46107ffc`. At the prompt, before the prober was
started, the four SLCR words were the words wanted and the first access to the design returned
its identification, `53334131`. The prober touched nothing of the design. The reference frame
read the same all five times, the address register `0xb9b` after each; no error bit, no status
bit that is not usual, the PL configured afterwards. Nothing was written to any configuration
register or to configuration memory, and no capture was made.**

So nothing here asks for RCAP: the outcome that would have held the second run back for the
owner's decision — SINGLE set under `s3a` (point 6 of section 18) — did not come about. The
second run, the first capture, waits for the owner's word of its own all the same.

Nothing was graded: there is nothing here to grade.

This time the value is not the twin's: since section 19 the twin answers a COR0 read with
`0xf2003fe5`, a word with bits no table names, and a result of the twin is refused nothing but
says so in its listing of bits. The board's word has none of them.

## The run

On the owner's word of 2026-11-30 ("it may be pushed; then save to the card and run s3_1r").
The host side at commit `c501cb0`, pushed before the board was touched; the image
`prober.bin`, 19,260 bytes, sha256 `18cd254d…5557` (kept here), the image of both runs of
S3.0; the set `s3_1r` (kept here as `expected_s3_1r.json`); the design `s3a.bit`, 2,083,859
bytes, sha256 `bd18bf9a…1ddc`, crc32 `7ef4c63f`, the second build
(`evidence/s3_1_build_2026-11-30/`), saved to the card twenty seconds before
(`evidence/card_2026-11-30/`). No mutants ran on the host during the run.

- Before anything was sent: a rehearsal of storing. In a scratch copy made as the mutants
  tool makes its own, a twin run of the set through the run script on the pretend board of
  S3.1 (PASS, 17 records) was stored under `evidence/`, the audit's four counts raised there,
  and the whole suite run: 1,334 OK (4 skipped).
- The card: checked read-only, then `s3a.bit` saved and read back, the three designs on it
  before read back as they were. The board had been started afresh since 2026-11-29 (status
  `a802000b`, no design in the PL), not by anything of this project's.
- Pre-check 09:09:24–09:09:28 UTC (`precheck_console.log`): the prompt is `Zynq> `, U-Boot the
  one of this board's card, status `a802000b`, `s3a.bit` on the card (`filesize=1fcc13`); a
  `reset`; the usual fresh prompt, `Model: Ebang EBAZ4203`, status `a802000a`.
- 09:09:32–09:10:09 UTC: the one run (`run/`, `run.out`), 37 seconds. The design loaded from
  the card, its checksum in RAM `7ef4c63f`; `fpga loadb` named it `s3a_top`, dated
  2026/11/30 05:31:57, 2,083,740 bytes of bitstream; status after the load `50021004`.
- At the prompt, before anything was started: `LVL_SHFTR_EN` `0000000f`, `FPGA_RST_CTRL`
  `00000000`, `FPGA0_CLK_CTRL` `00400800`, `PLL_STATUS` `0000003f` — the words wanted — and
  then `md.l 40000000 1`: `53334131`, with a prompt after it. The first access to a design
  never on a board before was made by U-Boot, where an abort is caught and said, and it was
  answered.
- The prober: `SM6 start`, `SM6 end status=00000001 records=00000011 anomalies=00000000
  words=00002020`; it returned `0x0` to U-Boot.
- The result is the board's: the checksum on the board before the save is the checksum on the
  host after the pull (`61e3bc0b`); the card copy (`sb0d3d4d.bin`, 32,896 bytes) verified;
  none of the 5 pieces pulled a second time; no reply not whole; no reply showed an exception
  or a restart. The image in RAM after the run has the checksum it had before (`ec805203`).
- Status afterwards `50033004`: the PL configured, no error bit, no bit 5.
- The whole suite with the run stored: 1,334 OK (2 skipped). Committed as stored (`073590c`)
  before this note and the listing of status bits were made. Before that commit I had read of
  the result the run record's verdict, its problems and its two checksums, to know that the
  run had not stopped; nothing else.
- After the run nothing was sent to the board: no second run, no `reset`. It stands at the
  U-Boot prompt with `s3a` loaded.

## What it read (`run/verdict.json`, `status_seen.json`)

17 records: the reference frame `0xb99` first and last, and between them three times over the
five reads of the set.

| read | all three times | under the carrier and under `s2a` (2026-11-29) |
|---|---|---|
| the address register, after a read of the reference frame | `0x00000b9b` (and after the first and the last reference read: five times in all) | the same |
| IDCODE | `0x13722093` | the same |
| CTL0 | `0x00000501` (bits 10, 8, 0) | the same |
| STAT | `0x46107ffc` | the same |
| COR0 | `0x02003fe5` | **the same** |

COR0's fields are those of the two runs of S3.0, every one: DONE_PIPE 1; **SINGLE 0**;
start-up clock CCLK; the cycles 3, 7, 7, 4, 5; PWRDWN_STAT, DRIVE_DONE, OSCFSEL 0; bits 26 and
28 to 31 clear. By section 14 nothing is concluded from a field other than SINGLE.

- **The reference frame `0xb99`** has one content in all five reads (sha256
  `0441772f…8de9`), the pad before it all zero. Under a design of ours no frame has a known
  content, and the judge holds each reading to the first; that content is also the one this
  frame had under `s2a` (S2.1, and `s3_0b`).
- **Every read delivered**: no sentinel survived, every code `0x0`. A register read with no
  frame read made no frame-read transfer; its register command was done after 2 or 3 polls,
  its register read after 2.
- **Status words**: in the records 73 taken at a transfer — 72 of them `50033004`, and the
  first of the first record `50023004`, as at the start of every run — and 12 slots zero, the
  frame reads not made. `status_seen.py`, over the 87 words of the records and the header: no
  bit that is neither an error nor usual.
- **The design**: the prober made no access to it (the header's block for user logic is not
  part of this stage), and the run script made one, the identification at the prompt.

## Against what was said beforehand (docs/s3_plan.md, section 17, the outcomes of run 1)

- The design answers at the prompt with its identification: so.
- IDCODE, CTL0 and STAT as under the designs before: so.
- COR0 the same three times: so. Bits the table does not name: none set.
- Bit 23: clear. Run 2 is not held back by it.
- COR0 under `s3a` against COR0 under the other two: the same word. Three designs now — one
  built in another project, two built here, the last with a `CAPTUREE2` in it — leave one word
  in COR0.

## What this does not show

- That a capture happens, or what it does: none has been made. Run 2 (`s3_1c`).
- Whether the register's word about single-shot is borne out by captures in a row: run 2 asks
  it from the design's side and at the reference frame only; S3.2 asks it of the frames.
- Anything of the design from its own side beyond its identification: the probes, the stop,
  the counts. Run 2.
- That the three designs' COR0 would be another design's too. It is a register the bitstream
  writes.
