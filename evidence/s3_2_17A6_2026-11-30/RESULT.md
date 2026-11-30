# S3.2: is flip-flop state seen in readback, and where — EBAZ4203 `17A6`, 2026-11-30: complete

Question (docs/s3_plan.md, section 26): the design `s3a` has eight flip-flops in one slice,
the probes, and a capture primitive. After a capture, is what the probes held seen in the
frames of block type 0 read back through PCAP — and where?

**Yes. Eight bits follow the probes through six captures — as many as the design has
probes — all eight inverted, all in one frame, `0x00000d1f`, in its words 55 and 56. No bit
of block type 0 is of no class. 141 bits read otherwise after the first capture than as
loaded and the same at all six; 6 differ between the two captures of one level; the other
12,488,293 read the same seven times. All 3,864 addresses were read as loaded and after
each of six captures, in nineteen runs; every run passed. In every run the six captures
each returned, the probes read what was written before and after every capture, the
stopped counter stood across every one, and the reference frame read the same first and
last. CTL0 was `0x00000501` in every run, as in S2.2's.**

This is outcome 1 of the eleven section 26 named, and outcome 8 with it (bit 5 of
`INT_STS`, below). The criterion said beforehand — exactly eight candidates and no bit of
no class — is met.

Nothing was graded. Which of the eight is which probe is not known from this: every probe
held the same at every capture. That is S3.3's question.

## The eight

| frame | word | bit | sense | read as loaded |
|---|---|---|---|---|
| `0x00000d1f` | 55 | 3 | inverted | 0 |
| `0x00000d1f` | 55 | 6 | inverted | 1 |
| `0x00000d1f` | 55 | 22 | inverted | 0 |
| `0x00000d1f` | 55 | 28 | inverted | 1 |
| `0x00000d1f` | 56 | 1 | inverted | 1 |
| `0x00000d1f` | 56 | 9 | inverted | 0 |
| `0x00000d1f` | 56 | 19 | inverted | 1 |
| `0x00000d1f` | 56 | 26 | inverted | 0 |

Inverted: the bit read 1 after the captures with every probe at zero, and 0 after those
with every probe at one. As loaded, before any capture, four of the eight read 0 — in
their sense, four ones: the probes' initial values, `69`, have four ones. That is what
section 26 said beforehand would be seen if a flip-flop's state is stored in the cell that
holds its initial value; the order is S3.3's.

**Held afterwards against what S2 measured** (section 26, point 7; S2's result chose nothing
here). The probes are at `SLICE_X10Y77`. S2.5 found the LUT RAM of the row 77 in the words
55 and 56 of its frames, and that of `SLICE_X10Y7`, the same column of sites in the other
half, in the four frames `0x00400d20` to `0x00400d23`. The eight are in the words 55 and 56
of the frame one before those four, in the upper half. No candidate is a bit of a LUT RAM
as S2 found them.

## What else changed

**Six bits that differ between two captures of one level** — twice the same three, eight
words apart: `0x00400a1f` word 91 bits 4 and 29 and word 92 bit 2 (run 12), and
`0x00400b9f` word 83 bits 4 and 29 and word 84 bit 2 (run 13). Their seven readings are
`1010101`, `1100110` and `1111000`: read inverted, the three count 0, 1, 2, 3, 4, 5, 6 —
the state of the run. The design has two such counts, of the loads of the probes and of
the pulses of the capture, each 0 as loaded and s at the capture of state s. This is what
section 21's first rule was made for: PROBES is written before every capture so that the
count of loads does not follow the levels, and it does not — it is restless, as the count
of pulses is.

**141 bits that changed at the first capture and stayed:**

- **41 in five frames** — `0x0040099f` (9), `0x00400a1f` (7), `0x00400a9f` (21),
  `0x00400b9f` (3), `0x00400c1f` (1) — in the words 81 to 100; 40 of them read 1 as loaded
  and 0 after every capture, one the other way. What other flip-flops of the design would
  show that hold the same at all six captures and not what they hold as loaded: the stop,
  the stopped counter, the word last read. How many there are is of these runs and not of
  the design: a flip-flop that holds at the captures what it holds as loaded reads the
  same seven times, and the counter stops where it happens to stand.
- **100 that the design's record does not explain**: one bit every four words in two
  frames next to each other, in the upper half and in the lower alike — `0x00001b9c` and
  `0x00401b9c`, bit 10 of the words 1, 5, … 49 and 54, 58, … 98; `0x00001b9d` and
  `0x00401b9d`, bit 21 of the words 2, 6, … 46 and 51, 55, … 99. Every one read 0 as
  loaded and 1 after every capture. The design has no pin and nothing placed by column
  and row in such a pattern. (A guess from general knowledge of this family, marked as
  such, in no program, and nothing rests on it: the part has 100 pins on its programmable
  side, 50 in each half, and each pin has storage of its own that a capture would take.)

**Every frame in which a flip-flop of the design shows** — the eight, the six, the 41 — has
the same lowest seven bits of its address, `1f`: six frames, in six columns. The frames in
which S2 found LUT RAM have `20` to `23` there.

## Bit 5 of `INT_STS`

Shown after 48 records in five runs (4, 9, 12, 13, 18) and after no other: after every
read that delivers one of the ten frames above, in each of the six states that have a
capture behind them, and never in the state as loaded — eight reads, six states. Cleared
alone each time; it did not stay. As section 26 said it might (outcome 8): since S2 the
bit has shown after reads of frames whose content is not what was loaded, and here again
after exactly those. `status_seen.json` lists it run by run.

## The runs

On the owner's two words of 2026-11-30: the first run alone, then the other eighteen. The
host side at commit `9ce5ca3`; the image the one of S3.0 (19,260 bytes, sha256
`18cd254d…5557`); the set `s3_2` (`expected_s3_2.json`); the design `s3a.bit` from the
card (2,083,859 bytes, crc32 `7ef4c63f`). Nothing else ran on the host while the board was
in use; the suite ran between the first run and the others, and after the chain, with
`SELFMAP_NO_BOARD` set.

- A rehearsal of storing in a scratch copy, then the pre-check 17:51 UTC
  (`precheck_console.log`): the prompt, the U-Boot of `17A6`, `s3a.bit` on the card with
  its size; a `reset`: `Model: Ebang EBAZ4203`, `a802000a`.
- 17:51:28–17:58:47 UTC: the run of share 0 alone (`first_run.out`). PASS. Committed as it
  stood (`b6417b4`); the chain starts no second run before that. Read and reported
  (docs/s3_plan.md, section 31).
- A pre-check again 18:22 UTC (`precheck_chain_console.log`), then 18:23:04–20:27:18 UTC:
  the other eighteen (`chain_to_the_end.out`), a `reset` before each. Complete;
  `candidates.json` written. Committed as it stood (`aab08c9`).

| run | share | reads | addresses | from | to | candidates | changed | restless | bit 5 after |
|---|---|---|---|---|---|---|---|---|---|
| 00 | 0 | 72 | 216 | `0x00000000` | `0x000002a3` | 0 | 0 | 0 | — |
| 01 | 1 | 68 | 200 | `0x00000300` | `0x000005a3` | 0 | 0 | 0 | — |
| 02 | 2 | 68 | 200 | `0x00000600` | `0x0000089b` | 0 | 0 | 0 | — |
| 03 | 3 | 70 | 208 | `0x00000900` | `0x00000ba3` | 0 | 0 | 0 | — |
| 04 | 4 | 70 | 208 | `0x00000c00` | `0x00000ea3` | **8** | 0 | 0 | 6 records |
| 05 | 5 | 70 | 210 | `0x00000f00` | `0x000011a3` | 0 | 0 | 0 | — |
| 06 | 6 | 70 | 210 | `0x00001200` | `0x000014a3` | 0 | 0 | 0 | — |
| 07 | 7 | 68 | 200 | `0x00001500` | `0x000017a3` | 0 | 0 | 0 | — |
| 08 | 8 | 70 | 208 | `0x00001800` | `0x00001aa3` | 0 | 0 | 0 | — |
| 09 | 9 | 72 | 216 | `0x00001b00` | `0x004001a3` | 0 | 50 | 0 | 6 records |
| 10 | 10 | 68 | 200 | `0x00400200` | `0x0040049b` | 0 | 0 | 0 | — |
| 11 | 11 | 70 | 208 | `0x00400500` | `0x004007a3` | 0 | 0 | 0 | — |
| 12 | 12 | 70 | 208 | `0x00400800` | `0x00400aa3` | 0 | 37 | 3 | 18 records |
| 13 | 13 | 68 | 200 | `0x00400b00` | `0x00400da3` | 0 | 4 | 3 | 12 records |
| 14 | 14 | 72 | 216 | `0x00400e00` | `0x004010a3` | 0 | 0 | 0 | — |
| 15 | 15 | 68 | 204 | `0x00401100` | `0x0040139d` | 0 | 0 | 0 | — |
| 16 | 16 | 70 | 208 | `0x00401400` | `0x004016a3` | 0 | 0 | 0 | — |
| 17 | 17 | 68 | 200 | `0x00401700` | `0x004019a3` | 0 | 0 | 0 | — |
| 18 | 18 | 48 | 144 | `0x00401a00` | `0x00401ba9` | 0 | 50 | 0 | 6 records |

Every run: verdict PASS with no problem, return code 0, no anomaly, the board's crc32 of
the result and the host's the same, the card file written and read back, `INT_STS`
`50033004` afterwards, SEU_EN clear. Four pieces of the pulls came short the first time and
were pulled again (two in run 00, two in run 01), as the run script does. No run was set
aside and none was made twice.

## What this does not show

- Which candidate is which probe (S3.3).
- That a flip-flop elsewhere in the device shows at the same place of its own column and
  row: one slice was asked, and the design's other flip-flops were not told apart.
- What the 100 bits in the frames `…1b9c` and `…1b9d` are.
- Anything about block types 1 and 2: they were not read.

`tests/test_board_evidence.py` assesses the chain again from the stored results and holds
it to what is written here.
