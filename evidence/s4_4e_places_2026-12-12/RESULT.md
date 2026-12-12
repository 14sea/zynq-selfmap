# The 256 places of the shift registers, by what a write of S4.4e would meet — one script, 2026-12-12

`docs/s4_plan.md`, section 63, gave the counts its proposal turns on from a scratch pass over the stored map that
was no part of the tree; section 64, point 17, puts that pass on file with round 1's build. This is it.

**What this is.** One script (`places.py`) over S2.4's map (`evidence/s2_4b_17A6_2026-11-23/srl_map.json`) and the
census (`evidence/s2_2_17A6_2026-11-22/census.json`), on the host: no board, nothing sent. It has no tests and no
mutants, and nobody but its writer has read it. `places.json` is its record, `summary.txt` the same in lines,
`run.out` and `run.times` what it printed and when (`run.out` is `summary.txt`). It reads no bitstream, no
database and no report of the vendor's tools.

**The runs of S4.4e do not rest on it.** They are made by `host/s4_4e_states.py`, which has tests and mutants of its
own. The script ends by holding its own counts against what that program gives — the places it takes are the first
kind below and the places it leaves out the second — and that held (`agrees_with_host_s4_4e_states`).

## What it gives

256 places of 128 cells: 128 read as they are (64 in `0x00001821`, 64 in `0x00001823`), 128 inverted (64 in
`0x00001820`, 64 in `0x00001822`). "The two frames" are the frame a place lies in and the frame at the address the
census has after it — the two a write's reading C reads.

| frame | word | the places | registers | with another place of the cell in the two frames | the address after |
|---|---|---|---|---|---|
| `0x00001820` | 40 | 32, inverted | 0, 1 | 24: the place that reads as it is, in `0x00001821` | `0x00001821` |
| `0x00001820` | 41 | 32, inverted | 2, 3 | 24: the same | `0x00001821` |
| `0x00001821` | 40 | 32, as they are | 0, 1 | 6 — cells 7, 15, 23, 39, 47, 55: the inverted place, in `0x00001822` | `0x00001822` |
| `0x00001821` | 41 | 32, as they are | 2, 3 | 6 — cells 71, 79, 87, 103, 111, 119: the same | `0x00001822` |
| `0x00001822` | 40 | 32, inverted; 30 cells, cells 0 and 32 twice | 0, 1 | 26: the place that reads as it is, in `0x00001823`; the four places of cells 0 and 32 have the cell's other inverted place in the frame itself as well | `0x00001823` |
| `0x00001822` | 41 | 32, inverted; 30 cells, cells 64 and 96 twice | 2, 3 | 26, and the four places of cells 64 and 96: the same | `0x00001823` |
| `0x00001823` | 40 | 32, as they are | 0, 1 | none | `0x00001880`, not the next number |
| `0x00001823` | 41 | 32, as they are | 2, 3 | none | `0x00001880`, not the next number |

1. **The cells by their places**: 120 have one place that reads as it is and one inverted; 4 have the one that
   reads as it is only (31, 63, 95, 127); 4 have two inverted (0, 32, 64, 96).
2. **Where the other place of a cell lies**, in frames of the census from a place that reads as it is: one frame
   before, 100 times; three frames before, 16; one frame after, 12. (From an inverted place the same the other way
   round, and 8 times in the frame itself.)
3. **The three kinds of section 63**: 116 places that read as they are with no other place of their cell in the two
   frames (26 and 26 in `0x00001821`, 32 and 32 in `0x00001823`); 12 that read as they are with their inverted place
   in the frame after (the twelve cells of the table); 128 inverted.

These are section 63's numbers; none differs.

## What it does not show

Anything of a write. Which places take one, keep one, or follow another is what S4.4e asks on the board; this
counts where the places lie and nothing more.
