# The card, 2026-12-24: `bram_b.bit` copied to it

The card of board `17A6` in a reader on the host; nothing here was on a board. What was done and found is
`docs/bram_plan.md`, section 27.

- `files.sha256` — the SHA-256 of every file of the card's first partition (vfat, `BOOTSMAP`, `21EC-3DC7`) after the
  copy, 519 lines as `sha256sum` prints them, read from the card after the partition had been unmounted and mounted
  again read only. The 518 lines other than `bram_b.bit` are what the files were before the copy.
