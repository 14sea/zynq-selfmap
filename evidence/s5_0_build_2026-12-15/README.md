# The family `s5a`, as built on 2026-12-15

Thirty-three bitstreams of one placed and routed design: `s5a_zero`, `s5a_one`, `s5a_d0` to `s5a_d14` and
`s5a_w1` to `s5a_w16`, 2,083,859 bytes each. `pl/s5a/build.json` has the hash of each (Vivado 2025.2,
`pl/s5a/build_s5a.tcl`; docs/s5_plan.md, sections 4 and 11). A design cannot be built again to the same
bytes, and `build/` is not in git; these are the copies that are. `host/stage_designs.py` puts each where
the run script looks for it, once it has the recorded hash.

It is the first build, and it took four minutes and twenty-one seconds. The build script held, and would
have stopped otherwise:

- 512 `LUT6` on the sites and positions `s5a.xdc` names, each of its six inputs on the pin it is locked to,
  and no memory of any kind in the design;
- every net routed; setup slack 1.851 ns, hold slack 0.091 ns, at the constraint of 10 ns, which is twice
  the clock of the board;
- for each member, that every probe LUT holds the member's word, and that where each cell is, what every
  other LUT holds and how every net is routed is as it was when the design was routed — asked before the
  bitstream was written and again after.

They are opaque files to everything in this repository: read whole, hashed, written, sent to the board.
Nothing here looks into one or compares two. None has been on a card or a board.
