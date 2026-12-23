#!/usr/bin/env python3
"""BRAM.10: the words the host writes, and what the map of S5 says of bit 5 after every read of them —
docs/bram_plan.md, section 23 ("the other side of bit 5") and section 25.

    bramb_q.py               make the words from what is stored of BRAM.6 and BRAM.7 and print them; writes nothing
    bramb_q.py --write       and write them to evidence/bram_10_17A6/q.json, where the run script and the chain look

By the map of S5 (host/check_word.py) a frame carries a check of its own content, and a read of a frame whose check
is not what its content gives is followed by bit 5 of the status. With the memories all zero every frame that holds
their cells has such a check (BRAM.1 to BRAM.4: the bit shows after every read). The other side was never seen in
block type 1: frames with cells whose check is what the content gives.

**The words.** For each frame with cells, from the frame as BRAM.6 stored it under zero and the table of BRAM.7: the
map gives the frame a number (its syndrome); each place of a cell in the frame has a column; a cell that is one turns
its place over and so adds its column. One cell whose column is that number, or two whose columns add up to it
without carry, make the number zero. Taken is the first such cell in the order of the places; where there is none,
the first two that are bits of one word of one memory; where there are none such, the first two. The cells of all frames
together, as words of their memories, are `q`. `more`: in every twelfth of those frames, at most 64, one cell more —
the first place of the frame with a column that is not taken already.

**What is said beforehand**, read by read, for each of the three states of a run of BRAM.10 (`q`; `q` with the cells
more; zero): whether the map says bit 5 shows after the read — the frames the read delivers, each as it would read
with those words in the memories, held to the map. Nothing here is a result. The chain (host/bramb_chain.py) makes
these words again from the same stored runs before it relies on the file, and holds the runs to what is said here.

No database is read. That frames carry check bits is in UG470 and general knowledge; every column is from frames the
device gave (host/check_word.py)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramb_decode as dec  # noqa: E402
import bramb_states as st  # noqa: E402

EVERY = 12                                                            # a cell more in every twelfth frame that has words
MORE_MAX = 64
STATES = (st.Q_NAME, st.MORE_NAME, "zero")


def turned(design: dict, table, zero: dec.Frames, puts) -> dec.Frames:
    """The frames as they would read with these words in memories that are zero otherwise: those stored under zero,
    each place of a cell that is one turned over. Only the frames that change are given."""
    ram = design["ram"]
    out: dict[int, list[int]] = {}
    for half, address, word in puts:
        for bit in dec.bits_of(word):
            i = (half * ram["words"] + address) * ram["width"] + bit
            p = table[i]
            if p == dec.NO_PLACE:
                raise ValueError(f"the cell {dec.number_at(design, i)} has no place in the table")
            far, at = p >> 13, p >> 1 & 0xFFF
            if far not in zero:
                raise ValueError(f"{far:#010x} holds a cell and was not stored under zero")
            frame = out.setdefault(far, list(zero[far]))
            frame[at >> 5] ^= 1 << (at & 31)
    return out


def as_words(design: dict, cells) -> list[list[int]]:
    """Cells, by their place in the table's order, as words of their memories: (half, address, word), in order."""
    ram = design["ram"]
    out: dict[tuple[int, int], int] = {}
    for i in cells:
        word, bit = divmod(i, ram["width"])
        key = divmod(word, ram["words"])
        out[key] = out.get(key, 0) | 1 << bit
    return [[half, address, w] for (half, address), w in sorted(out.items())]


def make(design: dict, table, zero: dec.Frames, check, frames_with: list[int]) -> dict:
    """The words of BRAM.10 and what is said of them beforehand, without the reads (`with_reads` adds those)."""
    by_frame: dict[int, list[tuple[int, int]]] = {}                   # frame -> (the bit of the frame, the cell), in the order of the places
    for i, p in enumerate(table):
        if p != dec.NO_PLACE:
            by_frame.setdefault(p >> 13, []).append((p >> 1 & 0xFFF, i))
    width = design["ram"]["width"]
    q_cells: list[int] = []
    more_cells: list[int] = []
    without: list[int] = []
    not_said: list[int] = []
    under_zero: dict[str, int] = {}
    with_more: list[int] = []
    solved = 0
    for far in sorted(frames_with):
        if far not in zero:
            raise ValueError(f"{far:#010x} has candidates and was not stored under zero")
        syndrome = check.syndrome(zero[far])
        key = "the map does not say" if syndrome is None else f"{syndrome:#06x}"
        under_zero[key] = under_zero.get(key, 0) + 1
        if syndrome is None:
            not_said.append(far); continue
        its = sorted(by_frame.get(far, []))
        column = {at: check.columns[at] for at, _ in its if check.columns[at] is not None}
        cell_at = dict(its)
        taken: list[int] = []
        if syndrome:
            with_column: dict[int, list[int]] = {}
            for at in sorted(column):
                with_column.setdefault(column[at], []).append(at)
            if syndrome in with_column:
                taken = [with_column[syndrome][0]]
            else:
                for at in sorted(column):
                    for other in with_column.get(column[at] ^ syndrome, ()):
                        if other > at and (not taken or cell_at[at] // width == cell_at[other] // width):
                            taken = [at, other]
                            if cell_at[at] // width == cell_at[other] // width:
                                break
                    else:
                        continue
                    break                                             # two cells of one word: no better is looked for
            if not taken:
                without.append(far); continue
        q_cells += [cell_at[at] for at in taken]
        if solved % EVERY == 0 and len(with_more) < MORE_MAX:
            spare = [at for at in sorted(column) if at not in taken and column[at]]
            if spare:
                more_cells.append(cell_at[spare[0]]); with_more.append(far)
        solved += 1
    q = as_words(design, q_cells)
    both = as_words(design, q_cells + more_cells)
    q_at = {(h, a): w for h, a, w in q}
    more = [w for w in both if q_at.get((w[0], w[1])) != w[2]]         # the words that are not as `q` has them: written after it
    return {"schema": "bram_10_words", "schema_version": 1, "label": "half-open", "design": design.get("name"),
            "what": "the words the host writes over a content of zero in BRAM.10 (docs/bram_plan.md, sections 23 and 25), each (half, address, the 18 bits of the "
                    "word): `q`, so that every frame with cells has the check its content gives by the map of S5; `more`, the words written after those for one "
                    "cell more in some frames. Made from the frames BRAM.6 stored under zero, the table of BRAM.7 and the map. `predicted`: the reads after "
                    "which the map says bit 5 of the status shows, state by state. Nothing of it is a result.",
            "frames_with_candidates": [f"{far:#010x}" for far in sorted(frames_with)], "syndrome_under_zero": dict(sorted(under_zero.items())),
            "frames_with_words": solved, "cells_that_are_one": len(q_cells), "frames_no_cell_or_two_make_good": [f"{far:#010x}" for far in without],
            "frames_the_map_does_not_say_of": [f"{far:#010x}" for far in not_said], "frames_with_a_cell_more": [f"{far:#010x}" for far in with_more],
            "q": q, "more": more}


def said(design: dict, table, zero: dec.Frames, check, q: dict, reads: list[tuple[int, int]]) -> dict:
    """For each state of a run of BRAM.10, read by read: whether the map says bit 5 shows after it (True, False, or
    None where it cannot say). `reads`: every read of the step, (address, frames)."""
    first, more = st.puts_of(q, design)
    out = {}
    for name, puts in zip(STATES, (first, first + more, [])):
        every = st.with_puts(design, (0,) * (len(design["ram"]["halves"]) * design["ram"]["words"]), puts)
        ram = design["ram"]
        changed = turned(design, table, zero, [(i // ram["words"], i % ram["words"], w) for i, w in enumerate(every) if w])
        out[name] = {far: check.raises([changed.get(far + j, zero[far + j]) for j in range(n)]) for far, n in reads}
    return out


def with_reads(design: dict, census: dict, table, zero: dec.Frames, check, q: dict) -> dict:
    """The file as it is written: the words, and after which reads of the step the map says the bit shows."""
    reads = [r for run in st.runs(10, design, census, q) for r in run["reads"]]         # a run has all three states: every list once
    every = said(design, table, zero, check, q, reads)
    return dict(q, reads=len(reads),
                predicted={name: {"shows_after": [f"{far:#010x}" for far, _ in reads if every[name][far] is True],
                                  "the_map_does_not_say": [f"{far:#010x}" for far, _ in reads if every[name][far] is None]} for name in STATES})


def main(argv: list[str]) -> int:
    import bramb_chain as chain
    try:
        made = chain.words_of_step_10()
    except (OSError, ValueError) as e:
        print(f"REFUSED: {e}"); return 2
    text = json.dumps(made, indent=1) + "\n"
    if "--write" in argv[1:]:
        st.Q.parent.mkdir(parents=True, exist_ok=True)
        st.Q.write_text(text)
        print(f"{st.Q.relative_to(ROOT)}: {len(made['q'])} words, {len(made['more'])} after them; {made['frames_with_words']} frames of {len(made['frames_with_candidates'])}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
