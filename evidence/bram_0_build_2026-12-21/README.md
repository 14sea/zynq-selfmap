# The design `bram_a`, as built on 2026-12-21

One bitstream, `bram_a.bit`, 2,083,862 bytes. `pl/bram_a/build.json` has its hash (Vivado 2025.2,
`pl/bram_a/build_bram_a.tcl`; docs/bram_plan.md, sections 3 and 11). A design cannot be built again to the same
bytes, and `build/` is not in git; this is the copy that is. `host/stage_designs.py` puts it where the run script
looks for it, once it has the recorded hash.

It is the first build of the design, and it took nine minutes.

The build script held, and would have stopped otherwise:

- 60 `RAMB36E1`, one on every site of `pl/bram_a/ramb36_sites.txt`, each on the site `bram_a.xdc` names; no other
  memory of any kind, inferred or instantiated, before placement and after routing;
- each of them as the source made it: port A of 36 bits, port B of none, no output register, the output left as it
  is by a write;
- every net routed; setup slack 1.186 ns, hold slack 0.104 ns, at the constraint of 10 ns, which is twice the
  clock of the board.

It is an opaque file to everything in this repository: read whole, hashed, written, sent to the board. Nothing
here looks into it. It has been on no card and on no board.
