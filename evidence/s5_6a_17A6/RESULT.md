# S5.6, part 1: each member of `s5b` as the device has it loaded — EBAZ4203 `17A6`, 2026-12-21: six of six, and nothing written

Question (docs/s5_plan.md, sections 21 and 22): before any LUT of the new design `s5b` is turned over by a write, does the
device hold each of the six members `p0` to `p5` as it was built, and what do the 64 LUTs give when each bit of the address
register is turned alone? Part 2 stands on what is stored here: the frames, the base readings and the tables of the twelve
turns. The design, its nets, the lists, the judge and what may come out were in git before the first run (`5a715ef`,
2026-12-20; a review changed three things of the host side, `5d43105`).

**All six runs pass, and the chain is complete** (`as_loaded.json`, label half-open). No run writes: stage 10 with no write
block.

| run | member | every LUT holds | turns of a bit of the register | counter, largest step | seconds |
|---|---|---|---|---|---|
| 0 | `p0` | `aaaaaaaaaaaaaaaa` | 12 | 13,199,118 | 125.8 |
| 1 | `p1` | `cccccccccccccccc` | 12 | 13,108,519 | 126.0 |
| 2 | `p2` | `f0f0f0f0f0f0f0f0` | 12 | 13,198,007 | 125.8 |
| 3 | `p3` | `ff00ff00ff00ff00` | 12 | 13,109,549 | 125.3 |
| 4 | `p4` | `ffff0000ffff0000` | 12 | 13,199,070 | 127.9 |
| 5 | `p5` | `ffffffff00000000` | 12 | 13,108,831 | 132.4 |

- **The LUTs.** In each run all 64 LUTs hold the member's digit, read out of the frames by S5.2's table: 96 reads, 288
  frames, the eight columns of the design's sixteen sites whole. No bit of those frames is other than it must be.
- **The register.** Each of its six bits was turned alone from zero and from all ones, and the word of the 64 outputs read
  each time; `ONE` said the LUT of its number at all 64 numbers at both bases (768 readings over the six runs).
- **The die's number** read `160b5c163258854` at every reading of all six runs.
- **Registers**: `IDCODE`, `CTL0`, `COR1` as held; `STAT` `0x46107ffc` and `COR0` `0x02003fe5` in all six, which are also what
  S3.0 read under `s2a`.
- **The counter** went on in every run; its largest steps lie from 13,108,519 to 13,199,118, which is 78.1% to 78.7% of the
  judge's limit of 2^24. Said beforehand (section 22): 13.43 million by the author's line and 13.1 million by the reviewer's.
- **Bit 5** showed after no record of any run. The map of section 18, applied to the frames as each record read them, says
  so of all 96 records of each run, and of none does it say nothing (`status_seen.json`: no bit).

## What this does not say

- Anything of what hangs on what: the tables here are read together with part 2's (`../s5_6b_17A6/RESULT.md`).
- Anything of a write.
- Anything of a frame outside the eight columns read.

## The runs

- **The owner's word**, 2026-12-21: the card, and part 1. The mutants of what S5.6 added or changed had been judged by the
  tool, 334 of 334 killed (`evidence/host_checks/mutants_2026-12-20_s5_6.txt`).
- **The card** got the six bitstreams `s5b_p0.bit` to `s5b_p5.bit` in a reader; each was read back and is the file by its
  sha256, and no file that was on the card before was changed.
- **A run that halted, and is set aside** (`halted_at_run00/`, moved and not changed): at 07:56:17Z the first run stopped
  7.6 seconds in, at the load. U-Boot's `fpga loadb` of `s5b_p0.bit` said `zynq_dma_xfer_init: Timeout wait for INIT to
  clear`; the PL was not configured, the prober was not started, nothing was written and no result exists. A second USB
  adapter of the host's bench (an FT4232) was attached into the host's Linux at that time. After the board was switched
  off and on and that adapter detached, a check by hand, on the owner's word, loaded `s5a_d0.bit` and `s5b_p0.bit`
  (`../s5_6_load_check_2026-12-21/console.log`). The two were not told apart: which of them mended it is not known.
- **Run 0 alone** (`times.json`, `run00.out`): 08:09:12Z to 08:11:26Z; committed as it stood (`5e5112d`), then read. **Runs 1
  to 5**: 08:14:36Z to 08:25:55Z; committed as they came (`f7ef7dc`).
- **Each run**: a reset before it; the bitstream from the card, its crc32 in RAM the file's; no stop, no anomaly, no restart;
  `INT_STS` afterwards `0x50033004`; the card's copy of the result read back. One piece of the result of run 4 and one of
  run 5 came short over the console, were seen by their checksum and asked for again. 315,840 words in all.
- The image is `0276edae…86d3`, the one of S5.1 to S5.5; the design `s5b`, `47afea9a…5b3a` for `p0`.
