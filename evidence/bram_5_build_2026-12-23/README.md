# The design `bram_b`, as built on 2026-12-23

One bitstream, `bram_b.bit`, 2,083,862 bytes. `pl/bram_b/build.json` has its hash (Vivado 2025.2,
`pl/bram_b/build_bram_b.tcl`; docs/bram_plan.md, sections 23 to 25). A design cannot be built again to the same
bytes, and `build/` is not in git; this is the copy that is. `host/stage_designs.py` puts it where the run script
looks for it, once it has the recorded hash.

It is the third build of the design, and it took four minutes. The first did not meet its timing — setup slack
-0.180 ns at the constraint of 10 ns — and the build script stopped, as it is made to; no bitstream came of it. The
register file was changed for that: a register for each memory that says the machine is at it, a word the sweep finds
unlike written into the log an edge later, and what is held of an output following beside each memory. The second
met it (0.750 ns) and was not kept: the loops of the record were then bound by the number of memories, so that the
bench, which has four, runs in seconds, and the source the second was built from was no longer the source.

The build script held, and would have stopped otherwise:

- 120 `RAMB18E1`, one on every site of `pl/bram_b/ramb18_sites.txt`, each on the site `bram_b.xdc` names; no other
  memory of any kind, inferred or instantiated, before placement and after routing — the log of 64 entries and what
  is held of the outputs are registers;
- each of them as the source made it: port A of 18 bits, port B of 1, 2, 4 or 9 by the half's number modulo 4, no
  output register, the outputs left as they are by a write;
- every net routed; setup slack 0.391 ns, hold slack 0.061 ns, at the constraint of 10 ns, which is twice the
  clock of the board.

It is an opaque file to everything in this repository: read whole, hashed, written, sent to the board. Nothing
here looks into it. It has been on no card and on no board.
