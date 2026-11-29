# The probe design `s3a`, as built on 2026-11-29

`s3a.bit` is the bitstream of the build that `pl/s3a/build.json` records (Vivado 2025.2,
`pl/s3a/build_s3a.tcl`; docs/s3_plan.md, sections 6 and 17): 2,083,859 bytes, sha256
`1974b6a30dc6e63cdf4b09b72cbf68cd7a45a374b1b53891a78947deeae1e691`. A design cannot be built
again to the same bytes, and `build/` is not in git; this is the copy that is, as
`evidence/s2_5_build_2026-11-23/s2b.bit` is for `s2b`. `host/stage_designs.py` puts it where
the run script looks for it, once it has the recorded hash.

It is the first build of the design, made to find out whether Vivado takes eight flip-flops
on the eight flip-flop positions of one site with eight separate data inputs. It does: the
record has each probe on the position the constraints name, the site's flip-flop positions as
Vivado lists them, each probe's initial value as the source gives it, and one `CAPTUREE2` with
`ONESHOT` `"FALSE"`. Vivado warned at synthesis that the capture primitive has no output and
may be removed (`Synth 8-4446`); it was not — the script requires it after routing.

It is an opaque file to everything in this repository: read whole, hashed, written, sent to
the board. Nothing here looks into it. It has not been on a board.
