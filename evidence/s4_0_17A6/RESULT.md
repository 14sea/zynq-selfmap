# S4.0, the new image with no write, and COR1 through PCAP — EBAZ4203 `17A6`, 2026-12-05: PASS

Questions (docs/s4_plan.md, sections 5 and 14): does the image that can send a frame, sending none, read what the
image before it read; and what does configuration options register 1 hold — is the device reading itself back in
the background?

**COR1 reads `0x00000000`, before the state and after it. RBCRC_EN (bit 8) is clear: continuous readback CRC is not
enabled, and no bit is set that UG470's table does not name. The word S4.1's runs are given for COR1 is zero.**

**IDCODE, CTL0, STAT and COR0 are what S3.0 read under this design — `0x13722093`, `0x00000501`, `0x46107ffc`,
`0x02003fe5`. The 36 frames of the RAM's column read, bit for bit, what S2.3's code run stored for the same state on
2026-11-23: no bit of 116,352 differs. The design, from its own side, is as its list says: its identification, the 64
cells written and read back, the shift registers as loaded, its count of writes, a counter that went on. No error
bit, no status bit that is not usual, bit 5 never shown, no edge of INIT in any status word — and none standing
before the run (`init_edges_before_the_run` `0x0`; the header's first status word is `50021004`, as in every run
before). Nothing was written to configuration memory or to any configuration register: the run has no write mark,
and its verdict lists no write.**

What this run does not show: anything about a write. It is the stage-10 image with a list that has none.

One number for S4.1: the counter read `0x6fd0403d` and then `0x6feaf05d`, a step of 1,749,024 across the frames of
the state. That is more than the largest step in S2.3's stored runs (1,152,954), from which the judge's bound of a
step (2^24 = 16,777,216, docs/s4_plan.md, section 17) was taken; it is a tenth of the bound.

Nothing was graded: there is nothing here to grade.

## The run

On the owner's word of 2026-12-05 ("S4.0 may go on the board; check that the device is there"), given after the
review of the host side was answered (section 17), the mutants were run (section 18) and both were pushed. The host
side at commit `8e3b27c`, with one test changed and not yet committed (it assumed that this run was not stored); the
image `prober.bin`, 23,392 bytes, sha256 `413c28e3…6189` (kept here) — the image the mutants were run on; the set
`s4_0` (kept here as `expected_s4_0.json`); the design `s2a.bit`, 2,083,859 bytes, sha256 `09782815…df64`, from the
card. No mutants and no suite ran on this machine during the run; the owner's server was running mutants of its own.

- A read-only look first, 21:04 UTC, on the owner's "check that the device is there": the prompt `Zynq> `, the
  U-Boot of this board's card, status `a802000b`, `s2a.bit` on the card (`filesize=1fcc13`). Nothing loaded, no
  reset. (Its log is not kept: the precheck below asks the same and is.)
- Before anything else was sent: the rehearsal of storing. In a scratch copy made as the mutants tool makes its
  own, the set's own lists on the twin through the run script on the pretend board (FAIL, as a twin must: its STAT
  and COR0 are made up, its frames are not the board's), stored where this run is, the audit's counts raised, the
  whole suite: 1,740 run, one failure — a fourth count of the audit. So what storing changes is those four counts.
- Pre-check 21:22 UTC (`precheck_console.log`): the prompt, U-Boot `2026.04-rc5-dirty (Aug 01 2026)`, status
  `a802000b`, `s2a.bit` with `filesize=1fcc13`; a `reset`; `Model: Ebang EBAZ4203`, status `a802000a`; no word of
  a fault in the boot.
- 21:22:34–21:23:37 UTC: the one run (`run/`, `run.out`, `run.times`), 63 seconds; the run script returned 0. The
  design loaded from the card; `fpga loadb` named it `s2a_top`; status after the load `50021004`.
- At the prompt, before anything was started: `LVL_SHFTR_EN` `0000000f`, `FPGA_RST_CTRL` `00000000`,
  `FPGA0_CLK_CTRL` `00400800`, `PLL_STATUS` `0000003f` — the words wanted — and then `md.l 40000000 1`: `53324131`,
  with a prompt after it.
- The image in RAM: crc32 `23e6e958`, the checked image's, before the run and after it.
- The prober: `SM10 start`, `SM10 end status=00000001 records=00000018 anomalies=00000000 words=00003158`; it
  returned `0x0` to U-Boot.
- The result is the board's: the checksum on the board before the save is the checksum on the host after the pull
  (`1ad35017`); the card copy (`sb14809a.bin`, 50,528 bytes) verified; none of the 7 pieces pulled a second time; no
  reply not whole; no reply showed an exception or a restart.
- Status afterwards `50033004`: the PL configured, no error bit, no bit 5.
- The whole suite with the run stored: 1,740 OK (2 skipped). Committed as stored (`ca9edd8`) before the result was
  read; what was known till then was that the run script had returned 0, that the console log held no word of a
  fault, and that the audit's count of PASS was right with one more.
- After the run nothing was sent to the board: no second run, no `reset`. It stands at the U-Boot prompt with `s2a`
  loaded.

## The records

24: the reference frame; IDCODE, CTL0, STAT, COR0, COR1; the 12 reads of the list (36 frames); the five registers
again; the reference frame again, the same. 516 accesses to the design in the log, 64 of them writes to the RAM by
user logic (the state is S2.3's first, made as S2.3 made it); two readings of the counter.

`status_seen.json`: 122 status words, none with a bit that is neither an error nor usual.
