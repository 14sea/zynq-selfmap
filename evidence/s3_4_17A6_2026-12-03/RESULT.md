# S3.4, part 1: the first run (share 0) — EBAZ4203 `17A6`, 2026-12-03: PASS, the chain goes on

Part 1 of S3.4 (docs/s3_plan.md, sections 41, 43 and 45) reads the whole of block type 0 in
nineteen runs, each in the seven states of S3.2, under the design `s3b`: 1,776 probes in
222 sites. Its criterion, said beforehand, is for the chain's close: exactly 1,776
candidates and no bit of no class. Section 43 releases part 1 in two words; this is the
first, for the first run alone, given by the owner on 2026-12-03 ("released, run the first
run").

**The run passed. Share 0 — 72 reads, 216 addresses, `0x00000000` to `0x000002a3` — has
698,112 bits, and every one read the same in all seven readings: 0 changed, 0 candidates,
0 restless, 0 of no class. The chain goes on to share 1.** The prediction of part 0
(`evidence/s3_4_prediction_2026-12-02/`) named 13 frames for the 888 places of the SLICEM
sites, none of them in share 0; for the SLICEL sites it names columns only.

Nothing was graded.

## Before it

- The design on the card: `evidence/card_2026-12-03/` (section 49).
- The rehearsal of storing, in a scratch copy: the chain driven for one run of share 0 of
  the device's census on the pretend board (the run script's own dry run first, as on the
  board), stored as `run00`, the audit's four counts raised, the whole suite — 1,574 tests,
  OK.
- The precheck (`precheck_console.log`), 19:12:42 UTC: the prompt `Zynq> `, the U-Boot of
  `17A6`, status `a802000b`, `s3b.bit` on the card with `filesize=1fcc13`, a reset, status
  `a802000a` after it.

## The run

`host/s3_4_chain.py --dir evidence/s3_4_17A6_2026-12-03 --go --max-new 1`, 19:12:53 to
19:20:12 UTC (`first_run.out`, `first_run.times`); before the run the chain reset the board
(`resets_console.log`) and the run script's dry run had nothing against it; the chain
returned 0.

| | |
|---|---|
| the share | 0 of 19: 72 reads, 216 addresses, `0x00000000` to `0x000002a3` |
| the result | 244,056 words, 508 records, status 1, no anomaly; return code 0; crc32 `e1eb5b31`, the board's and the host's the same |
| the pull | 120 pieces; one (51) came short the first time (2,040 words of 2,048) and was pulled again, as the run script does |
| the design | ID `0x53334231`; as loaded the read of the probes `0x001f00ff`; then `0x00000000` with every probe zero, `0x0000ffff` with every probe one, `0x00000000` again — before and after each capture |
| the captures | six, each returned, each with the stop set; the words written before them `0000`, `0000`, `00ff`, `00ff`, `0000`, `0000` |
| CTL0 | `0x00000501` in every record — the value of S2.2 and S3.2 |
| the reference frame | `0x00000b99` the same first and last |
| bit 5 of `INT_STS` | never shown; `INT_STS` `50033004` at the end |
| **the finding** | **698,112 bits (216 frames of 101 words), every one the same in all seven readings** |

That share 0 has nothing that follows the probes is what S3.2 found of `s3a` there too: its
run of share 0 had no bit that a capture changed.

## Files

| file | what |
|---|---|
| `expected_s3_4f.json`, `prober.bin` | the set and the image the chain is made with (the image of S3.0, `18cd254d…5557`) |
| `precheck_console.log` | the precheck's console |
| `run00/` | the run as the run script stored it: `run.json`, `verdict.json`, `result.bin`, `header.bin`, `list.bin`, `acc.bin`, `console.log` |
| `run00.out`, `resets_console.log` | what the run script printed; the console of the reset before the run |
| `chain.json`, `first_run.out`, `first_run.times` | the chain as it stands; what it printed; when |

`tests/test_board_evidence.py` (`test_s3_4_part_1_as_far_as_it_is_stored`) assesses the
chain again from the raw words of the result and holds the chain's file to it.

## Next

The other eighteen runs, on the owner's second word for part 1.
