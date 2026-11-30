# The probe design `s3a`, as built on 2026-11-30

`s3a.bit` is the bitstream of the build that `pl/s3a/build.json` records (Vivado 2025.2,
`pl/s3a/build_s3a.tcl`; docs/s3_plan.md, sections 6, 17 and 21): 2,083,859 bytes, sha256
`bd18bf9a313fbe1005dbad90c6669818646098f489d25a74ec7bcff30b321ddc`, crc32 `7ef4c63f`. A design
cannot be built again to the same bytes, and `build/` is not in git; this is the copy that is,
as `evidence/s2_5_build_2026-11-23/s2b.bit` is for `s2b`. `host/stage_designs.py` puts it where
the run script looks for it, once it has the recorded hash.

It is the second build of the design. The first, of 2026-11-29 (sha256 `1974b6a3…e691`, in
this repository's history at `9310b37` as `evidence/s3_1_build_2026-11-29/s3a.bit`), was of a
register file in which the word written to the probes stayed in a register of its own: eight
more flip-flops that held, at every capture, what the eight probes held. The external review
of S3.1 found it (docs/s3_plan.md, section 21). In this build that register is zero in every
clock but the one in which the probes take the word. The first build was never on a card or a
board, and nothing was run with it.

The record has each probe on the position the constraints name, the site's flip-flop positions
as Vivado lists them, each probe's initial value as the source gives it, and one `CAPTUREE2`
with `ONESHOT` `"FALSE"` — which the build script now asks for before it writes the bitstream.
Vivado warned at synthesis that the capture primitive has no output and may be removed
(`Synth 8-4446`); it was not — the script requires it after routing.

It is an opaque file to everything in this repository: read whole, hashed, written, sent to
the board. Nothing here looks into it. It has not been on a board.
