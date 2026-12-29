# The map of the check bits and a published formula (2026-12-29): the same word at all 3,208 places

S6.1 of `docs/s6_plan.md` (sections 4, 16 and 17). It is a comparison with a formula in the source of a program, and
no grade: the proposal names one source for grading, prjxray-db, and this is another. The owner allowed it on
2026-12-29. It is no run of the board.

| | |
|---|---|
| the map | `evidence/check_word_2026-12-17/check_word.json` (sha256 `166f0bf8…dc14`): for each place of a frame the word of thirteen bits it adds to bits 0 to 12 of word 50. It was solved from the frames that `17A6` gave in S5.1 to S5.3; no formula and no published table of such a check was read |
| the formula | `icap_ecc` and `calculateECC` in `lib/xilinx/xc7series/ecc.cc` (sha256 `74065d7a…349a`) of the tools of Project X-Ray, https://github.com/f4pga/prjxray at `c9f02d8576042325425824647ab5555b1bc77833`; ISC licence |
| the program | `host/check_word_formula.py`, as in `37d7296`. It has the formula in other lines and names its source |
| its output, as it came | `comparison.json` (sha256 `aaabf968…33fc`): 2026-12-29T03:33:38Z to 03:33:39Z, on `dde3213`, exit 0. It was the first time the program was given the stored map. The output was committed (`3e92145`) before it was read. A test makes the comparison again and holds what it prints to this file, byte for byte |
| the mutants | 63, judged on the development machine before the run, all killed. 62 in one run of the tool; one had no result there, because a test did not end, and was judged by itself after that test was mended (`evidence/host_checks/mutants_2026-12-29_check_word_formula.txt` and `…_formula_2.txt`) |
| said beforehand | no difference at the 3,208 places (section 4, commit `4e01d24`), before the source was opened |

## What came

**3,208 places compared; the same word at 3,208; no place differs.** At each place the word the device showed is the
word the formula gives for a frame with that place alone set.

Beside it, the same comparison with something counted from the other end. Here an agreement would be a difference.
None of these orders comes near:

| counted from the other end | places with the same word |
|---|---|
| the words of a frame | 8 |
| the bits of a word | 0 |
| the thirteen bits | 52 |
| two of these together, each of the three pairs | 0 |
| all three | 0 |

## Listed, and held to nothing

Eleven places have no word in the map, because no frame it was made from has one of them set. The formula gives them:

| place (word 50, bit) | 13 | 15 | 16 | 17 | 19 | 24 | 26 | 27 | 28 | 29 | 31 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| the formula's word | `0x09ad` | `0x19af` | `0x09b0` | `0x19b1` | `0x09b3` | `0x19b8` | `0x09ba` | `0x19bb` | `0x09bc` | `0x19bd` | `0x09bf` |

The device was not asked there. The map is not changed, and these places stay without a word in it. The thirteen
places of the check itself count for nothing in the formula, and the map has no word for them either.

## What it says

- **At these places the thirteen bits are the error-correcting code of a frame as the tools of Project X-Ray have
  it.** The map and the formula both add without carry. So what is the same at each place alone is the same for each
  frame that has none of the eleven places set, and the 5,640 contents the map was made from are such frames.
- The map stood on the device alone before this, and it does so now. The formula is one more witness of the same
  thing. That bit 5 of the status shows when the thirteen bits are not what the content gives was found without it
  (`docs/s5_plan.md`, section 18).
- **Where the question came from**: UG470 says that a frame carries check bits, and the author expected that it is the
  code published programs have. **Where the evidence came from**: the map, from the device; the formula, from the
  source named above.

## What it does not say

- How the configuration logic of the device makes its check, or that it corrects a bit. The project saw that bit 5
  shows, and no more.
- Anything of the eleven places.
- Anything of another type of device.

## How the formula here was held to its source

The six vectors in the test of the source (`lib/xilinx/tests/xc7series/ecc_test.cc`) are in
`tests/test_check_word_formula.py`. Once, by hand and outside this tree, the source itself was compiled, and it and
the program gave the same check for 7,234 made-up frames, each of the 3,232 single places among them.
