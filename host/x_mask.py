#!/usr/bin/env python3
"""The experiment of 2026-12-26 on the ten places of a frame of block type 1 that read one — evidence/bram_13m_17A6/README.md.

Not a step of the plan: one run, on the owner's word of 2026-12-26, with an image built for it (prober/sm_core.c under
-DSM_X_MASK) and never in the place of the image the project's runs are made with. Nothing here is used unless a run
is given "x_mask" among what it is held to; no set of the build has it.

**What is known** (docs/bram_plan.md, sections 14, 22 and 38): in each of the 768 frames of block type 1 that hold
cells, bit 17 of the words 4, 14, 24, 34, 44, 55, 65, 75, 85 and 95 reads one whatever the memories hold; these ten
are no cells; the database has no line at any of them.

**The guess**, which is the author's and comes from no measurement of this device: such a place says, in a frame that
is SENT, that the memory whose cells lie around it is not to be written. A frame sent back as it was read has all
ten as one, and BRAM.13 found twice that a cell turned over in such a frame is not kept. So: send the place of the
cell's memory as zero, and see whether the cell is then kept.

**Which place is a cell's** is part of the guess. Of the table of BRAM.7: a memory's cells of one frame lie in five
words that follow one another, of which one is shared with no cell of another memory and has sixteen bits without a
cell; two memories lie side by side so, the sixteen bits of the one beside the sixteen of the other; and the place
that reads one lies in those thirty-two bits. `place_of` takes the place between a memory and its neighbour from the
table and the stored frames, and holds it to the arithmetic of `ten_of`."""
from __future__ import annotations

TEN = (4, 14, 24, 34, 44, 55, 65, 75, 85, 95)             # the words of a frame whose bit 17 reads one (docs/bram_plan.md, section 14)
BIT = 17
BLOCK_TYPE = 1
FRAME = 101


def ten_of(word: int) -> int:
    """The one of the ten words that lies in the same ten words of a frame as `word`: 0 to 9, 10 to 19, .. 40 to 49;
    51 to 60, .. 91 to 100. Word 50 lies in none."""
    if isinstance(word, bool) or not isinstance(word, int) or not 0 <= word < FRAME or word == 50:
        raise ValueError(f"word {word!r} of a frame lies in no ten words that have one of the ten places")
    return TEN[(word if word < 50 else word - 1) // 10]


def is_place(far: int, word: int, bit: int) -> bool:
    """Whether a bit of the two frames of a stream is one the experiment's image sends as zero where an entry names
    it: one of the ten places of the frame AT the address, and the address of block type 1. As prober/sm_core.c has
    it (x_place)."""
    return far >> 23 & 7 == BLOCK_TYPE and bit == BIT and word in TEN


def name_of(word: int) -> int:
    """The name of the place of a word's ten words, as an entry of a block of the second form names a bit."""
    return ten_of(word) << 8 | BIT


def block(plan: dict) -> list[int]:
    """The write block of a plan of the write side in its second form, each write naming the place of its cell's ten
    words — and so, under the experiment's image, sending it as zero. The addresses, the places that may be flipped
    and the writes are the plan's, in its order. A plan whose writes are not each of one cell of its frame is refused."""
    import s4_block2
    cells, fars = plan["cells"], [w["address"] for w in plan["write"]]
    of: dict[int, set] = {}
    for c in cells:
        of.setdefault(c["address"], set()).add(ten_of(c["word"]))
    if set(of) != set(fars) or any(len(v) != 1 for v in of.values()):
        raise ValueError("the plan does not have, for each frame it writes, cells in one ten words of it")
    named = [(far, min(of[far]), 1 << BIT) for far in fars]
    entries = [(far, flip, (min(of[far]) << 8 | BIT,)) for far, flip in plan["write_list"]]
    return s4_block2.write_block(fars, [tuple(p) for p in plan["places"]], named, entries)


def place_of(cell: dict, table, design: dict, frame: list[int]) -> tuple[int, int]:
    """The place that reads one beside a cell's memory, from the table of BRAM.7 and a stored reading of the cell's
    frame alone: the words of the frame in which the cell's memory has cells; the one of them that is not full of
    cells; that word and the one beside it, on the side where the memory's cells are not, are the thirty-two bits
    without a cell; the bit of them that the stored frame reads as one. Held to `ten_of`."""
    ram = design["ram"]
    words_, width = ram["words"], ram["width"]
    far = cell["address"]
    cells_at: dict[int, set] = {}                         # word of the frame -> its bits that are cells, of any memory
    mine: dict[int, set] = {}
    for h in range(len(ram["halves"])):
        its = table[h * words_ * width:(h + 1) * words_ * width]
        for p in its:
            if p >> 13 == far:
                w, b = (p >> 1 & 0xFFF) >> 5, (p >> 1 & 0xFFF) & 31
                cells_at.setdefault(w, set()).add(b)
                if h == cell["half"]:
                    mine.setdefault(w, set()).add(b)
    part = [w for w in sorted(mine) if len(mine[w]) != 32]
    if sorted(mine) != list(range(min(mine), min(mine) + 5)) or len(part) != 1 or len(mine[part[0]]) != 16:
        raise ValueError(f"the cells of the memory in {far:#010x} do not lie in five words of which one has sixteen")
    w = part[0]
    beside = w + 1 if w == max(mine) else w - 1           # the neighbour's word with sixteen bits without a cell
    gap = [(x, b) for x in sorted((w, beside)) for b in range(32) if b not in cells_at.get(x, set())]
    if len(gap) != 32:
        raise ValueError(f"the bits without a cell beside the memory in {far:#010x} are {len(gap)}, not thirty-two")
    ones = [(x, b) for x, b in gap if frame[x] >> b & 1]
    if len(ones) != 1:
        raise ValueError(f"of the thirty-two bits without a cell beside the memory in {far:#010x}, {len(ones)} read one in the stored frame")
    if ones[0] != (ten_of(cell["word"]), BIT):
        raise ValueError(f"the place beside the memory in {far:#010x} is {ones[0]}, and the arithmetic has {(ten_of(cell['word']), BIT)}")
    return ones[0]
