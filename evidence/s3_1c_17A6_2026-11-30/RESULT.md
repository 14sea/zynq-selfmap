# S3.1, the second run: the first captures, from the design's side — EBAZ4203 `17A6`, 2026-11-30: PASS

Question (docs/s3_plan.md, sections 5 and 17): does a capture happen as far as the design can
say — a write to the design's CAPTURE register, one clock of `CAP` at a `CAPTUREE2` — and is
the design undisturbed by it?

**Four captures were asked for and the board came back from each. The eight probes read `69`
as loaded — the initial values the source gives them — and after each capture read what had
been written before it: `00`, `ff`, `a5`, `5a`, each read three times, before the capture,
after it, and after the frame read that followed. The design counted four loads and four
pulses, one more of each after every capture. The stopped counter stood at one value through
fourteen readings, across all four captures and five frame reads, and ran before the stop and
after it. CTL0 read `0x00000501` before the first state and after the last — the word of the
first run. The reference frame read the same all seven times. No error bit, no status bit
that is not usual, bit 5 not seen, the PL configured afterwards. Nothing was written to any
configuration register or to configuration memory by a packet: the prober sent only read
commands, as in every run of this project.**

This is outcome 1 of the twelve said beforehand: both runs of S3.1 pass. By section 17, S3.2
is what is proposed next.

**What it is not**: a sign that anything was captured. From the design's side a pulse was made
four times and nothing moved. Whether the device stored the flip-flops' state anywhere is not
asked here — one frame was read, chosen without knowing where anything lies, and it did not
change. S3.2 asks that of the frames.

Nothing was graded: there is nothing here to grade.

## The run

On the owner's word of 2026-11-30, given after the first run was reported ("it may be pushed;
s3_1c may run"). The host side at commit `851ea5a`, pushed before the board was touched; the
image `prober.bin`, 19,260 bytes, sha256 `18cd254d…5557` (kept here); the set `s3_1c` (kept
here as `expected_s3_1c.json`); the design `s3a.bit`, 2,083,859 bytes, sha256
`bd18bf9a…1ddc`, crc32 `7ef4c63f`, from the card. No mutants ran on the host during the run.

- Before anything was sent: a rehearsal of storing. In a scratch copy made as the mutants
  tool makes its own, a twin run of the set through the run script on the pretend board of
  S3.1 (PASS, 9 records) was stored under `evidence/`, the audit's four counts raised there,
  and the whole suite run: 1,334 OK (4 skipped).
- Pre-check 09:42:56–09:43:01 UTC (`precheck_console.log`): the prompt is `Zynq> `, U-Boot the
  one of this board's card, status `50033004` as the first run had left it, `s3a.bit` on the
  card (`filesize=1fcc13`); a `reset`; the usual fresh prompt, `Model: Ebang EBAZ4203`,
  status `a802000a`.
- 09:43:05–09:43:55 UTC: the one run (`run/`, `run.out`), 50 seconds. The design loaded from
  the card, its checksum in RAM `7ef4c63f`; status after the load `50021004`.
- At the prompt, before anything was started: the four SLCR words as wanted, and
  `md.l 40000000 1`: `53334131`, with a prompt after it.
- **The two lists by YMODEM**: the list of reads, 4 bytes (U-Boot: `Total Size = 0x00000004 =
  4 Bytes`), crc32 in RAM `f0ee8eb7`, the file's; the list of accesses, 472 bytes, crc32
  `ed641523`, the file's. A file this small had not been sent to the board before (section
  19); it arrived whole.
- The prober: `SM9 start`, `SM9 end status=00000001 records=00000009 anomalies=00000000
  words=00001194`; it returned `0x0` to U-Boot.
- The result is the board's: the checksum on the board before the save is the checksum on the
  host after the pull (`24867673`); the card copy (`sb0d4529.bin`, 18,000 bytes) verified;
  none of the 3 pieces pulled a second time; no reply not whole; no reply showed an exception
  or a restart.
- Status afterwards `50033004`: the PL configured, no error bit, no bit 5.
- The whole suite with the run stored: 1,334 OK (2 skipped). Committed as stored (`83b96fb`)
  before this note and the listing of status bits were made. Before that commit I had read of
  the result the run record's verdict, its problems and its two checksums, to know that the
  run had not stopped; nothing else.
- After the run nothing was sent to the board: no second run, no `reset`. It stands at the
  U-Boot prompt with `s3a` loaded.

## What it read (`run/verdict.json`, `status_seen.json`)

### The design, through its registers: 50 accesses, the prober's code `0x0`, "nothing wrong"

| state | what was done | the probes read | the counts read (pulses, loads) | the counter |
|---|---|---|---|---|
| 0, as loaded | nothing written to the probes; the counter read twice, stopped, read twice; the frame; the counter and the probes read | `69`, and `69` after the frame | 0, 0 | `6d38d414`, then `6d38d4d2`: it runs. Stopped: `6d38d5bb` three times |
| 1 | `00` written, read; **capture**; read; the frame; read | `00`, `00`, `00` | 1, 1 | `6d38d5bb` three times |
| 2 | `ff` written, read; **capture**; read; the frame; read | `ff`, `ff`, `ff` | 2, 2 | `6d38d5bb` three times |
| 3 | `a5` written, read; **capture**; read; the frame; read | `a5`, `a5`, `a5` | 3, 3 | `6d38d5bb` three times |
| 4 | `5a` written, read; **capture**; read; the frame; read; the stop cleared | `5a`, `5a`, `5a` | 4, 4 | `6d38d5bb` three times; after the stop was cleared `6d38d67e`, then `6d38d737`: it runs again |

- The identification, the prober's own first access: `0x53334131`.
- The stop read back `1` after it was written.
- Every reading the list held to a value was that value: the prober compares on the board and
  stops at the first that is not, and it did not stop. The judge derived the same from the
  log, access by access.
- The counter was read before and after every capture with nothing between but the write of
  CAPTURE and a reading of the probes: the same four times.

### Configuration memory and the registers

9 records.

- **The reference frame `0xb99`**: read seven times — first, in each of the five states, and
  last. One content in all seven (sha256 `0441772f…8de9`, the content of the first run and of
  this frame under `s2a`), the address register `0xb9b` after each. So this frame shows
  nothing of four captures of four different states of the probes — as it would if no cell
  that takes captured state from those eight flip-flops, or from any flip-flop that differed
  between the captures, lies in it; or if nothing was captured. One frame cannot tell these
  apart, and was not chosen to.
- **CTL0**: `0x00000501` before state 0 and after state 4 (bits 10, 8, 0). The first run read
  the same word 34 minutes before. The judge holds the two readings of this run to each
  other; that both are the first run's word is said here, as section 19 left it.
- **Every read delivered**: no sentinel survived, every code `0x0`.
- **Status words**: in the records 43 taken at a transfer — 42 of them `50033004`, and the
  first of the first record `50023004`, as at the start of every run — and 2 slots zero, the
  frame reads not made by the two register reads. `status_seen.py`, over the 47 words of the
  records and the header: no bit that is neither an error nor usual. Bit 5 was not shown
  after any record.
- **The PL gates, read by the prober itself before it touched the PL**: the four SLCR words as
  at the prompt, each the word wanted.

## Against what was said beforehand (docs/s3_plan.md, section 17)

| outcome | came about? |
|---|---|
| 1. pass, both runs | **yes** |
| 5. the probes do not read `69` as loaded | no: `69` |
| 6. the write of CAPTURE does not return | no: it returned four times |
| 7. after a capture the probes, the stopped counter or the counts are not what was done | no |
| 8. the reference frame reads otherwise after a capture | no: the same seven times |
| 9. bit 5 after a frame read that follows a capture | no |
| 10. an error bit, or PCFG_DONE gone, after a capture | no |
| 11. CTL0 after the captures is not CTL0 before them | no |
| 12. the counter does not stand when stopped, or does not run again | no |

Outcomes 2 to 4 were the first run's, and did not come about there.

## What this does not show

- **That a capture stored anything, or where.** S3.2: block type 0 read in captured states,
  and once before any capture.
- That captures repeat, as COR0's word says they do. Four pulses were made; what each left in
  configuration memory was not looked for.
- That the design is undisturbed in what this run does not look at: the registers of the AXI
  front, the scratch register. S3.2's two captures of one state look at every flip-flop.
- That a capture with the counter running, or in the middle of another access, does no harm:
  every capture here was made at one point of one kind of transfer, with the counter stopped.
- That `CAP` reached the device's configuration logic at all. The design counted the pulses
  it made; nothing here is the device's word about them.
