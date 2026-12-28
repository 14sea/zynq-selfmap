# The board `F8B3` and the card, 2026-12-28: looked at from the prompt, nothing changed

On 2026-12-28 the owner said that the board on the console is the EBAZ4203 `F8B3`, with the card that `17A6` was
used with. This is what the prompt gave that day, before the proposal for the second board was written
(`docs/second_board_plan.md`, section 2.1). No run of the project was made.

The two files are what `host/uboot_console.py` recorded. Every line that was sent is in them, as `<<TX ...>>`.

- `console.log` — 16:27:23Z to 16:27:31Z. Sent: Ctrl-C for the prompt, `version`, `md.l` of five addresses of the PS
  (`f800700c`, `f8007014`, `f8000530`, `f8000100` three words, `f8000170`), `printenv` of `bootdelay`, `cardid`,
  `boardid`, `role` and `filesize`, `mmc info`, `fatinfo mmc 0:1`, and `fatsize mmc 0:1` of `carrier.bit` and of
  `bram_b.bit`.
- `card_console.log` — about 16:39Z. Sent: Ctrl-C, `md.l f800700c 1`, `mmc part`, and `fatls mmc 0:1` two times.

Nothing was loaded into the PL, no file was written, no `reset` and no `saveenv` was sent. `fatsize` sets the variable
`filesize` in memory; it is not saved.

## What they read

- The prompt came at the first Ctrl-C. `version` is `U-Boot 2026.04-rc5-dirty (Aug 01 2026 - 15:00:50 +0100)`, the line
  the prechecks on `17A6` have: the boot loader is on the card.
- `INT_STS` (`f800700c`) `a802000b`, both times: no design is loaded. The prechecks on `17A6` read `a802000a` after a
  `reset`; what this board reads after a `reset` was not asked.
- The device code of the PS (`f8000530`) `13722093`. The three PLL words (`f8000100`) `00028008 00020008 00030008`,
  and `FPGA0_CLK_CTRL` (`f8000170`) `00400800`, the word the sets of the project hold a run to.
- `bootdelay=-1`. `cardid`, `boardid` and `role` are not defined: **nothing at the prompt names the board.**
- The card: `SK64G`, 59.5 GiB, serial number `2b2d3601`. Two partitions: the first FAT32, 1,048,576 sectors (512 MiB),
  `BOOTSMAP`; the second of type 83, 123,684,864 sectors (58.98 GiB), which the project does not use.
- The first partition holds 575 files, 398,929,525 bytes; the two listings are the same line for line. 46 are designs
  (`.bit`, 95,857,524 bytes). 525 are files the project saved there (`.bin`, 301,728,952 bytes): 524 results of runs,
  and `smr0.bin`, which the first probe wrote (`evidence/ret2uboot_17A6_2026-11-13/RESULT.md`). Four are the boot
  loader's.
- `carrier.bit` has 2,083,863 bytes (`filesize=1fcc17`) and `bram_b.bit` 2,083,862 (`filesize=1fcc16`).

## What is reckoned from them, and not read

**About 130 MiB are free.** No command of this boot loader says the free space. It was read last on 2026-12-24, with
the card in a reader: 177,758,208 bytes free, 519 files (`docs/bram_plan.md`, section 27;
`evidence/card_2026-12-24/files.sha256`). The listing of 2026-12-28 has each of those 519 names and 56 more, all
results of runs, 41,602,208 bytes together. Taken from the figure of 2026-12-24 that leaves 129.0 to 129.8 MiB, for a
cluster of 32 KiB down to one of 4 KiB; the size of a cluster was not read.

That the board is `F8B3` is the owner's word. No design that reads the number of the die was loaded.
