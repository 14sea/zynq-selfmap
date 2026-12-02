# The probe design `s3b`, as built on 2026-12-02

`s3b.bit` is the bitstream of the build that `pl/s3b/build.json` records (Vivado 2025.2,
`pl/s3b/build_s3b.tcl`; docs/s3_plan.md, sections 41 to 44): 2,083,859 bytes, sha256
`ec1debe89e5ea003e4c7a1343309efed6efe85626806b4cd44693c54efdea16d`, crc32 `70b91887`. A design
cannot be built again to the same bytes, and `build/` is not in git; this is the copy that is,
as `evidence/s3_1_build_2026-11-30/s3a.bit` is for `s3a`. `host/stage_designs.py` puts it where
the run script looks for it, once it has the recorded hash.

It is the second build of the design, and the first that ended. The first, of the same day, was
of a register file in which the flag of read bit 31 was made in one clock: what every probe
should hold, held against what it holds, over all 222 sites. Every check of the build script
held but the last — that one path did not meet the clock's constraint, by 0.508 ns — and the
script stopped before a bitstream was written, so there is no file of it. In this build the
flag is made over two clocks, with one flip-flop a site between them (docs/s3_plan.md,
section 44); setup slack 1.070 ns, hold slack 0.068 ns, at the constraint of 10 ns, which is
twice the clock of the board.

The record has, for each of the 222 sites, what kind of site Vivado says it is; each of the
1,776 probes on the site and the position the constraints name, as the kind of flip-flop and
with the initial value the source gives it; the flip-flop positions of every site as Vivado
lists them; 2,196 flip-flops in the routed design, which are the probes and the 420 the source
declares and no other; and one `CAPTUREE2` with `ONESHOT` `"FALSE"`. Vivado warned at
synthesis that the capture primitive has no output and may be removed (`Synth 8-4446`); it was
not — the script requires it after routing.

It is an opaque file to everything in this repository: read whole, hashed, written, sent to
the board. Nothing here looks into it. It has not been on a card or a board.
