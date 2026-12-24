# The card, 2026-12-24: `bram_b.bit` copied to it

The card of board `17A6` in a reader on the host; nothing here was on a board. What was done and found is
`docs/bram_plan.md`, section 27.

- `files.sha256` — the SHA-256 of every file of the card's first partition (vfat, `BOOTSMAP`, `21EC-3DC7`) after the
  copy, 519 lines as `sha256sum` prints them, read from the card after the partition had been unmounted and mounted
  again read only. The 518 lines other than `bram_b.bit` are what the files were before the copy.
- `sb01c6e6.bin` — one of the card's files, the one that no stored record names, as it is on the card (the SHA-256
  the list has for it); `judge_sb01c6e6.py` — the judge of S2.2 asked of it, as each share of that chain, and the
  file held to the stored first run of S2.2; `sb01c6e6_judged.json` — what that printed. It is the result of a whole
  run of share 0 of S2.2, made a day before the chain's first: `docs/bram_plan.md`, section 29.
