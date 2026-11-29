# S3.0, COR0 through PCAP under the carrier — EBAZ4203 `17A6`, 2026-11-29: PASS

Question (docs/s3_plan.md, section 5): what does configuration options register 0 hold with
the carrier loaded, and is its bit 23 (SINGLE) set?

**COR0 reads `0x02003fe5`, the same three times. Bit 23 is clear: by the register's own word
(UG470's table 5-31) readback is not single-shot under the carrier, and each capture loads
new values. No bit is set that the table does not name. IDCODE, CTL0 and STAT are what S2.0
read on 2026-11-20 — `0x13722093`, `0x00000501`, `0x46107ffc`. The address register obeyed
the known rule after every frame read, the reference frame was the known frame all five
times, no error bit, no status bit that is not usual, the PL configured afterwards. Nothing
was written to any configuration register or to configuration memory.**

This is the carrier only. What COR0 holds under `s2a` is the second run of S3.0 (`s3_0b`),
which has not been made and waits for the owner's word of its own; what it holds under `s3a`
is read in S3.1, and that reading, not this one, decides whether RCAP is proposed (section 5
and section 14, F5).

Nothing was graded: there is nothing here to grade.

## The value is the one the twin was given

`0x02003fe5` is the word UG470's sample bitstream writes to COR0 for another part (table
5-19; docs/s3_plan.md, section 2) — and it is the word the twin answers with by default
(`prober/twin_hal.c`), chosen as a made-up value before any board had been asked (section
13). So for COR0 alone a result of the twin and a result of this board cannot be told apart
by the value. That this result is the board's rests on other things, all in what is stored:

- the console log of the run is U-Boot's on the serial line, with the YMODEM transfer, the
  card save and the pull (`run/console.log`, 2,269 lines);
- STAT reads `0x46107ffc`, as on this board on 2026-11-20; the twin's STAT is `0x401079fc`;
- the header's words of the processor (`cpsr` `800001d3`, `sp` `1eacaaf8`) are a
  processor's; the twin puts `c0de0001` and `c0de0002` there (seen in the rehearsal);
- the status word at the start is `50021004` and the first status word of the first record
  `50023004`, as in every run on the board.

Nothing in a program rests on the twin's default being another value than the device's. It is
said here because the plan called that default made up, and after this run it is also what
the device read under the carrier.

## The run

Released by the owner on 2026-11-29 ("check the project and the notes, check the devices; it
may go on the board"), which I took as the word for `s3_0` and not for `s3_0b`, as section 13
has it. The host side at commit `ed5e7bb`; the image `prober.bin`, 19,260 bytes, sha256
`18cd254d…5557` (kept here) — its first time on a board; the set `s3_0` (kept here as
`expected_s3_0.json`). The 44 mutants of the increment had been run on this image's tree
(section 14). No mutants ran on the host during the run.

- Before anything was sent: a rehearsal of storing. In a scratch copy made as the mutants
  tool makes its own, a twin run of the set through the run script (PASS, 17 records) was
  stored under `evidence/`, and the whole suite run there: 1,268 run, three failures, all
  three the counts of `tests/test_evidence_audit.py`. (My first try of the rehearsal used the
  pretend board of S1 — whose address register steps by another rule than the device's —
  and failed on that; the pretend board of S2, `tests/test_s2_host.py`, is the one to use.)
- Pre-check 18:04 UTC (`precheck_console.log`): the prompt is `Zynq> `, U-Boot the one of
  this board's card, status `a802000b`, `carrier.bit` on the card (2,083,863 bytes).
- A `reset`; the usual fresh prompt, `Model: Ebang EBAZ4203`, status `a802000a`.
- 18:04:38–18:05:13 UTC: the one run (`run/`, `run.out`), 35 seconds. The carrier loaded from
  the card; status after the load `50021004`.
- The prober: `SM6 start`, `SM6 end status=00000001 records=00000011 anomalies=00000000
  words=00002020`; it returned `0x0` to U-Boot.
- The result is the board's: the checksum on the board before the save is the checksum on
  the host after the pull (`c531812e`); the card copy (`sb0c6936.bin`, 32,896 bytes)
  verified; none of the 5 pieces pulled a second time; no reply not whole; no reply showed an
  exception or a restart.
- Status afterwards `50033004`: the PL still configured, no error bit, no bit 5.
- The whole suite with the run stored: 1,268 OK (2 skipped). Committed as stored (`23b272b`)
  before this note and the listing of status bits were made.
- After the run nothing was sent to the board: no second run, no `reset`.

That the board is `17A6` is the owner's word and the card's (`carrier.bit` on it, and this
card's U-Boot); nothing the host reads over the console tells one EBAZ4203 from another. The
serial adapter has the same name on the host as the one of another board of the owner's;
the pre-check stops unless the prompt and the version are this card's.

## What it read (`run/verdict.json`, `status_seen.json`)

17 records: the reference frame `0xb99` first and last, and between them three times over
the five reads of the set.

| read | header | all three times | held against |
|---|---|---|---|
| the address register, after a read of the reference frame | `28002001` | `0x00000b9b` (and after the first and the last reference read: five times in all) | the rule of S1b.0: as known |
| IDCODE | `28018001` | `0x13722093` | the low 28 bits `3722093`: as known |
| CTL0 | `2800a001` | `0x00000501` | nothing; as S2.0 read it |
| STAT | `2800e001` | `0x46107ffc` | nothing; as S2.0 read it |
| COR0 | `28012001` | `0x02003fe5` | nothing: the finding |

- **The reference frame** has the known content in all five reads (sha256 `9029c9d0…6b1f`,
  the value of every run since S1a), the pad before it all zero.
- **Every read delivered**: no sentinel survived, every code `0x0`. A register read with no
  frame read made no frame-read transfer (status and polls of that slot zero, as the judge
  requires); its register command was done after 2 or 3 polls, its register read after 2.
- **Status words**: in the records 73 taken at a transfer — 72 of them `50033004`, and the
  first of the first record `50023004`, as at the start of the earlier runs — and 12 slots
  zero, the frame reads not made. `status_seen.py`, over the 87 words of the records and the
  header: no bit that is neither an error nor usual.

### COR0 `0x02003fe5`, by UG470's table 5-31 (the judge's names)

| bits | name | value |
|---|---|---|
| 27 | PWRDWN_STAT | 0 |
| 25 | DONE_PIPE | 1 |
| 24 | DRIVE_DONE | 0 |
| 23 | SINGLE | **0 — readback is not single-shot: each capture loads new values** |
| 22:17 | OSCFSEL | 0 |
| 16:15 | SSCLKSRC | `00` (CCLK) |
| 14:12 | DONE_CYCLE | 3 |
| 11:9 | MATCH_CYCLE | 7 |
| 8:6 | LOCK_CYCLE | 7 |
| 5:3 | GTS_CYCLE | 4 |
| 2:0 | GWE_CYCLE | 5 |
| 26, 28 to 31 | not in the table | 0 |

By section 14 nothing is concluded from a field other than SINGLE.

## Against what was said beforehand (docs/s3_plan.md, section 14, F5)

- IDCODE, CTL0 and STAT as S2.0 read them: so.
- COR0 the same three times: so.
- Bits the table does not name: none set.
- Bit 23: clear. Captures repeat, which is what the design `s3a` will ask of them. Nothing
  about RCAP follows from this run.
- COR0 under `s2a` against COR0 under the carrier: not yet asked.

## What this does not show

- What COR0 holds under a design built here. The carrier was built in another project;
  `s2a` and `s3a` are built here, and COR0 is a register the bitstream writes.
- That a capture happens, or what it does: no capture has been made. S3.1.
- Whether the register's word about single-shot is borne out by two captures in a row: S3.1
  and S3.2.
