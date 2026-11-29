# S3.0, COR0 through PCAP under `s2a` — EBAZ4203 `17A6`, 2026-11-29: PASS

Question (docs/s3_plan.md, section 5): what does configuration options register 0 hold with
our own design `s2a` loaded, and is it what it holds under the carrier?

**COR0 reads `0x02003fe5` under `s2a`, the same three times — the word it read under the
carrier 35 minutes before (`evidence/s3_0_17A6_2026-11-29/`). Bit 23 (SINGLE) is clear under
this design too; no bit is set that UG470's table 5-31 does not name. The outcome named
beforehand as a finding — COR0 differing between the two designs — did not come about.
IDCODE, CTL0 and STAT are what S2.1 read under this design on 2026-11-20 — `0x13722093`,
`0x00000501`, `0x46107ffc`. The first access to user logic returned the design's
identification; the design, from its own side, is what it was in S2.1. The reference frame
was the same first and last, no error bit, no status bit that is not usual. Nothing was
written to any configuration register or to configuration memory.**

Two designs now read the same COR0: one built in another project, one built here. That is
not yet `s3a`: what COR0 holds under the design that makes the captures is read in S3.1, and
that reading decides whether RCAP is proposed (section 5 and section 14, F5).

Nothing was graded: there is nothing here to grade.

As in the run under the carrier, the value is the twin's default, and that this result is
the board's rests on what the note of that run names: the console log, STAT (`46107ffc`;
the twin's is `401079fc`), the processor's words in the header — and here, besides, the
design's counter, which read `0x35549bcb` and then `0x35549c5a`.

## The run

On the owner's word of 2026-11-29, given after the run under the carrier was reported
("s3_0b may run; push when it is done"). The host side at commit `c478abf`; the image
`prober.bin`, 19,260 bytes, sha256 `18cd254d…5557` (kept here), the image of the run under
the carrier; the set `s3_0b` (kept here as `expected_s3_0b.json`); the design `s2a.bit`,
2,083,859 bytes, sha256 `09782815…df64`, from the card (kept beside S2.1's run, the first
that loaded it). No mutants ran on the host during the run.

- Before anything was sent: a rehearsal of storing. In a scratch copy made as the mutants
  tool makes its own, a twin run of the set through the run script on the pretend board of
  S2 (PASS, 14 records) was stored under `evidence/`, the audit's four counts raised there,
  and the whole suite run: 1,268 OK (4 skipped).
- Pre-check 18:39 UTC (`precheck_console.log`): the prompt is `Zynq> `, U-Boot the one of
  this board's card, status `50033004` as the run under the carrier had left it, `s2a.bit` on
  the card (`filesize=1fcc13`).
- A `reset`; the usual fresh prompt, `Model: Ebang EBAZ4203`, status `a802000a`.
- 18:39:25–18:40:04 UTC: the one run (`run/`, `run.out`), 39 seconds. The design loaded from
  the card; `fpga loadb` named it `s2a_top`; status after the load `50021004`.
- At the prompt, before anything was started: `LVL_SHFTR_EN` `0000000f`, `FPGA_RST_CTRL`
  `00000000`, `FPGA0_CLK_CTRL` `00400800`, `PLL_STATUS` `0000003f` — the words wanted — and
  then `md.l 40000000 1`: `53324131`, with a prompt after it.
- The prober: `SM7 start`, `SM7 end status=00000001 records=0000000e anomalies=00000000
  words=00002490`; it returned `0x0` to U-Boot.
- The result is the board's: the checksum on the board before the save is the checksum on
  the host after the pull (`dc686181`); the card copy (`sb0c715d.bin`, 37,440 bytes)
  verified; none of the 5 pieces pulled a second time; no reply not whole; no reply showed an
  exception or a restart.
- Status afterwards `50033004`: the PL configured, no error bit, no bit 5.
- The whole suite with the run stored: 1,268 OK (2 skipped). Committed as stored (`38c7549`)
  before this note and the listing of status bits were made.
- After the run nothing was sent to the board: no second run, no `reset`. It stands at the
  U-Boot prompt with `s2a` loaded.

## What it read (`run/verdict.json`, `status_seen.json`)

14 records: the reference frame `0xb99` first and last, and between them three times over
the four register reads of the set.

**The configuration registers, with our own design loaded:**

| read | header | all three times | under the carrier (2026-11-29) |
|---|---|---|---|
| IDCODE | `28018001` | `0x13722093` | the same |
| CTL0 | `2800a001` | `0x00000501` (bits 10, 8, 0) | the same |
| STAT | `2800e001` | `0x46107ffc` | the same |
| COR0 | `28012001` | `0x02003fe5` | **the same** |

COR0's fields are those of the note of the run under the carrier, every one: DONE_PIPE 1;
SINGLE 0; start-up clock CCLK; the cycles 3, 7, 7, 4, 5; PWRDWN_STAT, DRIVE_DONE, OSCFSEL 0;
bits 26 and 28 to 31 clear.

**The PL gates, read by the prober itself before it touched the PL:** the four SLCR words as
at the prompt, each the word wanted.

**The design, through its registers** (1,164 accesses; the prober's code for user logic
`0x0`, "nothing wrong") — as in S2.1:

| what | read |
|---|---|
| identification | `0x53324131` |
| counter, read twice | `0x35549bcb`, then `0x35549c5a`: it runs |
| RAM: four states written to all 64 addresses, each read back | all four as written |
| writes the design counted | 256 to the RAM, 0 shifts |
| shift registers | `0xa5c30f69`, `0x0f1e2d3c`, `0x13579bdf`, `0xfedcba98` — the words the design loads them with |

**The reference frame `0xb99`** read the same first and last (sha256 `0441772f…8de9`, as in
S2.1: the all-zero frame under this design), the address register `0xb9b` after each.

- **Every read delivered**: no sentinel survived, every code `0x0`. A register read with no
  frame read made no frame-read transfer; its register command was done after 2 or 3 polls,
  its register read after 2.
- **Status words**: in the records 58 taken at a transfer — 57 of them `50033004`, and the
  first of the first record `50023004` — and 12 slots zero, the frame reads not made.
  `status_seen.py`, over the 72 words of the records and the header: no bit that is neither
  an error nor usual.

## Against what was said beforehand (docs/s3_plan.md, section 14, F5)

- IDCODE, CTL0 and STAT as S2.1 read them: so.
- COR0 the same three times: so.
- Bits the table does not name: none set.
- Bit 23: clear.
- COR0 under `s2a` is not what it was under the carrier: it is the same word.

## What this does not show

- What COR0 holds under `s3a`, which is not built yet. Two designs alike is not a rule for a
  third; S3.1 reads it.
- That a capture happens, or what it does: no capture has been made. S3.1.
- Whether the register's word about single-shot is borne out by two captures in a row: S3.1
  and S3.2.
