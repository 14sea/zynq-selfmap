# The probe design `s3b` saved to the project's card — 2026-12-03

docs/s3_plan.md, section 43, point 10: S3.4 goes onto the board in four words of the owner, the
first of them storing `s3b.bit` on the card. The owner's word of 2026-12-03: "released, store it
on the card". Nothing was loaded into the PL by either session here, and neither reset the
board.

## The check before (`check.py`, `console_check.log`)

Read-only, 18:48:01–18:48:04 UTC. The prompt is `Zynq> `; U-Boot
`2026.04-rc5-dirty (Aug 01 2026 - 15:00:50 +0100)`; status `a802000b`; the card holds
`carrier.bit` (`filesize=1fcc17`), `s2a.bit`, `s2b.bit` and `s3a.bit` (`filesize=1fcc13`
each), which only the project's card does. `fatsize` of `s3b.bit` answered nothing.

The status is that of a board started afresh, not the `50033004` the run of S3.3 left on
2026-12-01 (`evidence/s3_3_17A6_2026-12-01/`): the board was started again in between, and not
by anything this project sent. The host's serial devices were attached anew at 18:46 UTC. No
design of ours was in the PL when this began.

## The saving (`save_s3b.py`, `console_savepl.log`)

One session at the prompt, 18:48:09–18:51:34 UTC.

- The file: `build/pl/s3b.bit`, 2,083,859 bytes (`0x1fcc13`), sha256 `ec1debe8…a16d`, crc32
  `70b91887` — the bitstream of `pl/s3b/build.json`, the copy in
  `evidence/s3_4_build_2026-12-02/`: the second build of the design (docs/s3_plan.md, section
  44). The first build was never on this card.
- Before: status `a802000b`. The card had no `s3b.bit` (`Failed to load 's3b.bit'`).
- Sent by YMODEM to `0x04000000` (U-Boot: `Total Size = 0x001fcc13 = 2083859 Bytes`); crc32
  in RAM `70b91887`.
- `fatwrite mmc 0:1 04000000 s3b.bit 1fcc13`: "2083859 bytes written". After `mmc rescan`,
  read back with `fatload` to `0x11000000`: 2,083,859 bytes, crc32 `70b91887`.
- The four designs that were on the card are what they were: `s3a.bit` read back, 2,083,859
  bytes, crc32 `7ef4c63f`; `s2b.bit`, 2,083,859 bytes, crc32 `15045cfc`; `s2a.bit`, 2,083,859
  bytes, crc32 `6a1efe06`; `carrier.bit`, 2,083,863 bytes, crc32 `72887bf4`.
- Status afterwards `a802000b`. No reply showed an exception or a restart; nothing was sent
  twice.

`s2a.bit`, `s2b.bit`, `s3a.bit` and `s3b.bit` have the same size. The run script tells them
apart by the checksum of the design in RAM and by the design's identification word.
