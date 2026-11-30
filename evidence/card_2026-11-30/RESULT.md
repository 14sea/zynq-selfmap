# The probe design `s3a` saved to the project's card — 2026-11-30

docs/s3_plan.md, sections 19 and 21: storing `s3a.bit` on the card is a write to the card and
is released with the first run of S3.1. The owner's word of 2026-11-30: "it may be pushed;
then save to the card and run s3_1r". Done before the run. Nothing was loaded into the PL by
either session here, and neither reset the board.

## The check before (`check.py`, `console_check.log`)

Read-only, 09:05:39–09:05:42 UTC. The prompt is `Zynq> `; U-Boot
`2026.04-rc5-dirty (Aug 01 2026 - 15:00:50 +0100)`; status `a802000b`; the card holds
`carrier.bit` (`filesize=1fcc17`), `s2a.bit` and `s2b.bit` (`filesize=1fcc13` each), which
only the project's card does. `fatsize` of `s3a.bit` answered nothing.

The status is that of a board started afresh, not the `50033004` the run of 2026-11-29 left
(`evidence/s3_0b_17A6_2026-11-29/`): the board was started again in between, and not by
anything this project sent. The host's serial devices were attached anew at 08:54 UTC. No
design was in the PL when this began.

## The saving (`save_s3a.py`, `console_savepl.log`)

One session at the prompt, 09:05:47–09:09:12 UTC.

- The file: `build/pl/s3a.bit`, 2,083,859 bytes (`0x1fcc13`), sha256 `bd18bf9a…1ddc`, crc32
  `7ef4c63f` — the bitstream of `pl/s3a/build.json`, the copy in
  `evidence/s3_1_build_2026-11-30/`: the second build of the design (docs/s3_plan.md, section
  21). The first build was never on this card.
- Before: status `a802000b`. The card had no `s3a.bit` (`Failed to load 's3a.bit'`).
- Sent by YMODEM to `0x04000000` (U-Boot: `Total Size = 0x001fcc13 = 2083859 Bytes`); crc32
  in RAM `7ef4c63f`.
- `fatwrite mmc 0:1 04000000 s3a.bit 1fcc13`: "2083859 bytes written". After `mmc rescan`,
  read back with `fatload` to `0x11000000`: 2,083,859 bytes, crc32 `7ef4c63f`.
- The three designs that were on the card are what they were: `s2b.bit` read back, 2,083,859
  bytes, crc32 `15045cfc`; `s2a.bit`, 2,083,859 bytes, crc32 `6a1efe06`; `carrier.bit`,
  2,083,863 bytes, crc32 `72887bf4`.
- Status afterwards `a802000b`. No reply showed an exception or a restart; nothing was sent
  twice.

`s2a.bit`, `s2b.bit` and `s3a.bit` have the same size. The run script tells them apart by the
checksum of the design in RAM and by the design's identification word.

If the design is built again the card's copy is the old one: the run script then stops at
its checksum of the design in RAM, and the file has to be saved again.
