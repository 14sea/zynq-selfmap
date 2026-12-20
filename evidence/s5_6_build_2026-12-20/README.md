# The family `s5b`, as built on 2026-12-20

Six bitstreams of one placed and routed design: `s5b_p0` to `s5b_p5`, 2,083,859 bytes each.
`pl/s5b/build.json` has the hash of each (Vivado 2025.2, `pl/s5b/build_s5b.tcl`; docs/s5_plan.md, section 21).
A design cannot be built again to the same bytes, and `build/` is not in git; these are the copies that are.
`host/stage_designs.py` puts each where the run script looks for it, once it has the recorded hash.

It is the second build of the design, and it took a minute and twenty-seven seconds. The first stopped at
the script's own check of the timing: a LUT may be fed through several others across the device, and that
way was five nanoseconds longer than the one period it was given. The register file now answers no read
before four edges have gone by since a write, and the constraints give that way two periods; nothing was
written by the first build.

The build script held, and would have stopped otherwise:

- 64 `LUT6` on the sites and positions `s5b.xdc` names, each of its six inputs on the pin it is locked to;
  nothing else in their module, so none was made twice; one `DNA_PORT`; no memory of any kind;
- **each of the 384 inputs driven by what `pl/s5b/placed.tcl` says it hangs on**: that bit of the address
  register, or that LUT — which is what `pl/s5b/nets.json` says, a test holds the two alike;
- every net routed; setup slack 2.361 ns, hold slack 0.176 ns, at the constraint of 10 ns, which is twice
  the clock of the board;
- for each member, that every probe LUT holds the member's word, and that where each cell is, what every
  other LUT holds and how every net is routed is as it was when the design was routed — asked before the
  bitstream was written and again after.

They are opaque files to everything in this repository: read whole, hashed, written, sent to the board.
Nothing here looks into one or compares two. None has been on a card or a board.
