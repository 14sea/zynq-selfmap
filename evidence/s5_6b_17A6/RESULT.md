# S5.6, parts 2 and 3: what each input of 64 LUTs hangs on, found by turning each LUT over — EBAZ4203 `17A6`, 2026-12-21: 24 of 24 runs, 384 of 384 inputs as the design has them, no net missed and none that is not there

Question (docs/s5_plan.md, sections 21 and 22): can the device be made to say where a net ends? The design `s5b` has 64 LUTs
at sixteen sites of eight columns; each of their 384 inputs hangs on the output of another of them or on a bit of an address
register. In member `p<j>` of the design a LUT gives what stands at its input j. Each LUT is turned over at address 0 by a
write through the configuration port, and turned back by a second; the design's own registers say which LUTs turned with
it. From those tables and part 1's (`../s5_6a_17A6/RESULT.md`), and from nothing else, a program reads for every input
what it hangs on. **No program that finds the graph has the design's nets.** They were committed before any run
(`pl/s5b/nets.json`, `5a715ef`, 2026-12-20), the graph was committed as the chain wrote it (`2c4de1f`), and only then were
the two compared.

**All 24 runs pass, the chain is complete, and the graph is whole** (`graph.json`, label half-open): all 384 inputs have a
driver, **92 the output of another LUT and 292 a bit of the register; none is listed.** **The comparison
(`comparison.json`): 384 of 384 inputs alike, no net of the design missed, no net found that the design does not have.**
That is the first of the five outcomes section 22 names.

| runs | member | sites written | writes | LUTs turned over and back | that the design read |
|---|---|---|---|---|---|
| 0 to 3 | `p0` | four a run, all sixteen | 32 a run | 64 | 64 |
| 4 to 7 | `p1` | four a run, all sixteen | 32 a run | 64 | 64 |
| 8 to 11 | `p2` | four a run, all sixteen | 32 a run | 64 | 64 |
| 12 to 15 | `p3` | four a run, all sixteen | 32 a run | 64 | 64 |
| 16 to 19 | `p4` | four a run, all sixteen | 32 a run | 64 | 64 |
| 20 to 23 | `p5` | four a run, all sixteen | 32 a run | 64 | 64 |

768 writes in all, 384 turns, each read at the LUT that was written.

## The graph

- **How it is read.** In member `p<j>`, turning a source turns every LUT that is reached from it through inputs j alone.
  For a LUT, the sources that turn it in `p<j>` are its driver at input j, that driver's driver, and so on up to a bit of
  the register; the driver is the source with the fewest above it. An input is listed, and has no driver in the graph,
  where that does not come out. None was.
- **Given back.** The program made all 26,496 readings again from the graph alone — for each member, each source and each
  LUT, whether the LUT turns — and every one is what was read; 503 of them are turns.
- **Its shape**, counted from the graph and the sites: 46 of the 64 LUTs drive another, 18 drive none; 32 have one load,
  8 two, 3 four, 2 eight and one sixteen. Of the 92 edges, 5 stay in their site, 9 go to another site of the same column
  and 78 to another column; 34 cross between rows below 50 and rows from 50. An input was seen through at most three
  LUTs before a bit of the register (5 inputs; 17 through two, 70 through one). 34 of the 292 inputs on the register hang
  on a bit of another number than their own.

## The comparison

`host/s5_6_compare.py` is the one program that reads the nets. It runs only where the graph and the nets are in git as they
stand, and says which commit last changed each.

| | |
|---|---|
| inputs alike | 384 of 384 |
| nets of the design the graph does not have | 0 |
| nets of the graph the design does not have | 0 |
| inputs on the register that the graph has otherwise | 0 |
| controls (member, source, LUT): askings | 26,496 |
| where the nets say nothing turns | 25,993; none read anything |
| where the nets say a turn | 503; none read nothing |

## Nothing else moves

- **In the frames.** Each run reads 108 frames in each of its two states (`before` and `the turns`); no bit is other
  than it must be. The frame of each write was read before it and after it, and after it is what was sent.
- **Registers**: `IDCODE`, `CTL0`, `COR1` as held; `STAT` `0x46107ffc` in all 24 and after each of the 768 writes; `COR0`
  `0x02003fe5`. Both are what part 1 read and what S3.0 read under `s2a`. No edge of `INIT` was seen.
- **The die's number** read `160b5c163258854` at every reading, as in part 1.
- **The counter** went on in every run; its largest steps lie from 5,583,102 to 5,622,663, a third of the judge's limit.

## Bit 5

By the rule of section 18 the judge said for each run, from part 1's frames and the map of the check, the 48 records after
which the bit would show. **It showed after those and after no other: 1,152 said, 1,152 shown.** It cleared each time. Of no
record was nothing said. Held instead to the frames each run did read (4,032 records with frames): the same, no exception.

## What an edge cost

- **One net, where it ends at every input of all 64 LUTs: twelve writes**, two under each of the six members. **One net at
  one input number: two writes.**
- A write with everything around it — the reset, the member loaded from the card, the frames before and after, the result
  brought back over the console — came to 7.64 seconds, where 32 writes are made to a run: 92 seconds for twelve.
- All of S5.6 on the board: 5,865 seconds for these 24 runs and 763 for the six of part 1, an hour and fifty minutes.

## What this does not say

- By what wires a net goes: nothing of the routing is read here.
- Anything the design did not put there; a load that is no probe LUT; the second output of a LUT.
- An input at any state but the base, at which every other input is zero.
- That it would come so in a design whose nets the author did not make. The nets are the author's own; what is kept is that
  no program of the finding has them and that the graph was in git before it was held to them.
- Anything of another die. This is one die and one design.

## The runs

- **The owner's word**, 2026-12-21, for part 2, after part 1 was stored and committed whole.
- **Run 0 alone** (`times.json`, `run00.out`): 08:40:46Z to 08:44:50Z; committed as it stood (`575bc7a`), then read. **Runs 1
  to 23**: 08:50:28Z to 10:24:53Z, with no halt; committed as they came, with the graph, before anything of them was read
  but the chain's own lines (`2c4de1f`). The comparison was run once, after that (`6388928`).
- **Each run**: a reset before it; the bitstream from the card, its crc32 in RAM the file's; no stop, no anomaly, no restart;
  `INT_STS` afterwards `0x50033004`; the card's copy of the result read back. Two pieces of the result of run 6 came short
  over the console — one of them twice —, were seen by their checksum and asked for again; no other run had one.
  2,825,520 words in all.
- The image is `0276edae…86d3`, the one of S5.1 to S5.5 and of part 1; the design `s5b`.
