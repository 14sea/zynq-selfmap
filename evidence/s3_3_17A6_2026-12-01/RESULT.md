# S3.3: which place is which probe — EBAZ4203 `17A6`, 2026-12-01: PASS

Question (docs/s3_plan.md, section 33): S3.2 found eight bits of one frame that follow the eight
probes of the design `s3a` together. Which of the eight is which probe?

**Each of the eight places follows exactly one probe through all 52 captures, each probe has
exactly one place, and all eight are inverted — as S3.2 found them, the same places in the same
sense with the same reading as loaded. As loaded each read, in its sense, the initial value of
the probe it follows. Every other bit of the three frames read (9,688 of 9,696) read the same
in all 53 states: none changed, none differed between the two captures of a word, none is of no
class.**

| probe | position | frame | word | bit | sense | initial value | read as loaded |
|---|---|---|---|---|---|---|---|
| 0 | AFF | `0x00000d1f` | 55 | 3 | inverted | 1 | 0 |
| 1 | BFF | `0x00000d1f` | 55 | 28 | inverted | 0 | 1 |
| 2 | CFF | `0x00000d1f` | 56 | 1 | inverted | 0 | 1 |
| 3 | DFF | `0x00000d1f` | 56 | 26 | inverted | 1 | 0 |
| 4 | A5FF | `0x00000d1f` | 55 | 6 | inverted | 0 | 1 |
| 5 | B5FF | `0x00000d1f` | 55 | 22 | inverted | 1 | 0 |
| 6 | C5FF | `0x00000d1f` | 56 | 9 | inverted | 1 | 0 |
| 7 | D5FF | `0x00000d1f` | 56 | 19 | inverted | 0 | 1 |

The site is `SLICE_X10Y77`; the names of the site and of its positions are Vivado's, from the
design's record. The table is `ff_map.json` (schema `schemas/ff_map_v1.schema.json`).

This is outcome 1 of the ten said beforehand. The three answers the judge reads off for each
place — by the three codes and their complements, by the one probe alone at one, by the one
probe alone at zero — are the same probe for every place. Section 33 had written down before
the run that S3.2's readings as loaded left 576 of the 40,320 pairings, with word 55 bits 3 and
22 and word 56 bits 9 and 26 for the probes 0, 3, 5 and 6: they are probes 0, 5, 6 and 3.

**What it is not**: a rule. It is one slice, one kind of flip-flop, one row, one column. It
does not say where the state of any other flip-flop lies, nor how a position's name relates to
where its place lies. Nothing was graded.

## Read off, and no part of the criterion

- **Along the frame the eight lie in the order AFF, A5FF, B5FF, BFF, CFF, C5FF, D5FF, DFF** —
  from bit 3 of word 55, at 3, 6, 22, 28, 33, 41, 51 and 58 bits. Not the order of the probes'
  numbers, and no rule is made of it.
- **The two captures at which the probes held their initial values again (`69`, states 49 and
  50): the three frames read as loaded, bit for bit.** After 48 captures of other words nothing
  else in them had moved.
- **Bit 5 of `INT_STS` showed after the read of every state in which the frame was not as
  loaded — states 1 to 48, 51 and 52 — and not after states 49 and 50**, in which a capture
  had just been made and the frame read as loaded all the same. Section 33 had said it was not
  known for those two. So the bit goes with what the frame holds when it is read, not with a
  capture having been made. It was cleared alone each of the 50 times and did not stay; 200 of
  the run's 287 status words have it.
- CTL0 read `0x00000501` before the first state and after the last, the word of S3.2's runs.
  The reference frame read the same first and last.

## The run

On the owner's word of 2026-12-01 ("it may be pushed; check the device; it may go on the
board"). The host side at commit `deff1e1`, pushed before the board was touched; the image
`prober.bin`, 19,260 bytes, sha256 `18cd254d…5557` (kept here) — the image of S3.0, S3.3 has
none of its own; the set `s3_3` (kept here as `expected_s3_3.json`), its two lists made at run
time from the design's record, the census and S3.2's `candidates.json`; the design `s3a.bit`,
2,083,859 bytes, crc32 `7ef4c63f`, from the card. No mutants ran on the host during the run.

- Before anything was sent: a rehearsal of storing. In a scratch copy made as the mutants tool
  makes its own, a run of the set through the run script on the pretend board, with what the
  run script itself is told (PASS, 57 records, 28,404 words), was stored under `evidence/`, the
  audit's four counts raised there, and the whole suite run: 1,430 OK (4 skipped).
- Pre-check at 19:42 UTC (`precheck_console.log`): the prompt is `Zynq> `, U-Boot the one of
  this board's card, `s3a.bit` on the card (`filesize=1fcc13`); a `reset`; the usual fresh
  prompt, `Model: Ebang EBAZ4203`, status `a802000a`.
- 19:42:45–19:44:13 UTC: the one run (`run/`, `run.out`), 88 seconds. The design loaded from
  the card, its checksum in RAM `7ef4c63f`.
- The two lists by YMODEM: the list of reads, 4 bytes, crc32 in RAM `bf835c4f`; the list of
  accesses, 4,696 bytes, crc32 `3577056c`; each the file's.
- The prober: `SM9 start`, `SM9 end status=00000001 records=00000039 anomalies=00000000
  words=00006ef4`; it returned `0x0` to U-Boot.
- From the design's side: 52 loads and 52 captures, each capture at the word the plan gives;
  the probes read what was written before every capture, after it and after the frames; the
  stopped counter stood across all 52 captures and ran before the stop and after it.
- The result is the board's: the checksum on the board before the save is the checksum on the
  host after the pull (`26af86e5`); the card copy (`sb0f2335.bin`, 113,616 bytes) verified;
  none of the 14 pieces pulled a second time; no reply not whole.
- Status afterwards `50033004`: the PL configured, no error bit.
- The whole suite with the run stored: 1,430 OK (2 skipped). Committed as stored (`36c5eeb`)
  before it was read; with it the audit's four counts, raised by one, and the run's name among
  those that show bit 5.

## Files

| File | What it is |
|---|---|
| `run/` | the run as the run script stored it: `result.bin` (sha256 `151f45be…5458`), `verdict.json`, `run.json`, `console.log`, the two lists as sent, the header |
| `ff_map.json` | the table, written by `host/s3_3_judge.py run/result.bin --map ff_map.json` |
| `status_seen.json` | the status words of the run, by `host/status_seen.py` |
| `expected_s3_3.json`, `prober.bin` | the set and the image the run was made with |
| `precheck_console.log`, `run.out` | the pre-check's console; what the run script printed |
