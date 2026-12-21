#!/usr/bin/env python3
"""BRAM: from the frames of the states to the place of each cell — docs/bram_plan.md, sections 3 and 11.

The questions of host/s5_decode.py, asked of 2.2 million cells instead of 32,768, each a function of frames and of
what the contents hold, and of nothing else:

    candidates    which bits read otherwise under `one` than under `zero`: a bit that reads as the content is a
                  candidate as it is, one that reads the opposite is one inverted
    claims        under d0 to d21 a candidate reads twenty-two digits: the number of one cell, which it claims — or a
                  number no cell has
    cells         under w1 to w18 a claimant must read what that cell holds in each. A false one — a bit that hangs on
                  many cells and so spells the sum of their numbers — does not (docs/s5_plan.md, section 4)

and `confirmed`: under a content the table was not made from, whether every cell reads as the table says.

So that it can be done at that size, a frame is one number here (word w at the bits 32 w to 32 w + 31), the candidates
of a frame are two such numbers — which bits, and which of them inverted — and the table is one number a cell.

Nothing here knows a layout: not that the cells of a memory lie together, not which column a site is in, not that a
frame has check bits or where. No prediction is read. A cell with no claimant left, or with more than one, has no
place and is named. No database is read and nothing is graded."""
from __future__ import annotations

import sys
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bram_states as st  # noqa: E402

Frames = dict[int, list[int]]                               # frame address -> its words
Found = dict[int, tuple[int, int]]                          # frame address -> (the bits that are candidates, those of them inverted)
ASKED = st.HASHED                                           # the contents of words that part true claimants from false
LISTED = 32                                                 # of what is wanting, how many are written out; all are counted
NO_PLACE = -1


def as_number(words: list[int]) -> int:
    """A frame as one number: bit 32 w + b is bit b of word w."""
    return int.from_bytes(b"".join(w.to_bytes(4, "little") for w in words), "little")


def bits_of(x: int):
    """The bits set in a number, lowest first."""
    while x:
        low = x & -x
        yield low.bit_length() - 1
        x ^= low


def candidates(zero: Frames, one: Frames) -> Found:
    """Every bit that reads otherwise under `one` than under `zero`, and whether it is inverted, by frame; a frame
    without one is not in it. Both must have been read over the same frames."""
    if set(zero) != set(one):
        raise ValueError(f"the two contents were not read over the same frames: {len(set(zero) ^ set(one))} frame(s) of one alone")
    out: Found = {}
    for far in sorted(zero):
        if len(zero[far]) != len(one[far]):
            raise ValueError(f"{far:#010x} has not as many words under one content as under the other")
        a, b = as_number(zero[far]), as_number(one[far])
        if a ^ b:
            out[far] = (a ^ b, a & (a ^ b))
    return out


def count(found: Found) -> tuple[int, int]:
    """How many candidates, and how many of them inverted."""
    return sum(m.bit_count() for m, _ in found.values()), sum(i.bit_count() for _, i in found.values())


def _needed(states: dict[str, Frames], names: tuple[str, ...], found: Found) -> None:
    for name in names:
        if name not in states:
            raise ValueError(f"the content {name} was not read")
        if not set(found) <= set(states[name]):
            raise ValueError(f"under {name} {len(set(found) - set(states[name]))} frame(s) with candidates were not read")


def claims(found: Found, states: dict[str, Frames]):
    """For every candidate the number it spells under d0 to d21: (frame address, bit of the frame, inverted, number)."""
    _needed(states, st.DIGIT, found)
    for far, (moved, inverted) in found.items():
        spelled: dict[int, int] = {}
        for j, name in enumerate(st.DIGIT):
            for at in bits_of((as_number(states[name][far]) ^ inverted) & moved):
                spelled[at] = spelled.get(at, 0) | 1 << j
        for at in bits_of(moved):
            yield far, at, inverted >> at & 1, spelled.get(at, 0)


def index_of(design: dict, n: int) -> int | None:
    """Where a cell's number stands among the design's cells, sites first; None for a number no cell has."""
    ram = design["ram"]
    site, address, bit = n >> 16, n >> 6 & 1023, n & 63
    if site >= len(ram["sites"]) or address >= ram["words"] or bit >= ram["width"]:
        return None
    return (site * ram["words"] + address) * ram["width"] + bit


def number_at(design: dict, i: int) -> int:
    """The number of the cell that stands at i."""
    ram = design["ram"]
    word, bit = divmod(i, ram["width"])
    site, address = divmod(word, ram["words"])
    return site << 16 | address << 6 | bit


def packed(far: int, at: int, inverted: int) -> int:
    """A place as one number: the frame address, the bit of the frame, and whether the place is inverted."""
    return far << 13 | at << 1 | inverted


def place_of(p: int) -> tuple[int, int, int, bool]:
    """(frame address, word, bit, inverted) of a packed place."""
    return p >> 13, (p >> 1 & 0xFFF) >> 5, p >> 1 & 31, bool(p & 1)


def cells(design: dict, found: Found, states: dict[str, Frames]) -> dict:
    """The place of every cell that has exactly one claimant left after w1 to w18: "table", a packed place for each
    cell in the order of `index_of`, NO_PLACE where there is none. Beside it what is in no table: the cells without a
    claimant, those with several, and the false claimants — each with the number it spelled and the content that
    parted it, or that it spelled a number no cell has."""
    _needed(states, ASKED, found)
    ram = design["ram"]
    n_cells = len(ram["sites"]) * ram["words"] * ram["width"]
    width = ram["width"]
    held = [st.words_of(design, name) for name in ASKED]
    table = array("q", [NO_PLACE]) * n_cells
    claimed = array("i", [0]) * n_cells                               # how many candidates spelled the cell's number
    several: dict[int, list[int]] = {}
    out: dict = {"candidates": count(found)[0], "false": [], "false_claimants": 0, "false_parted_by": {}, "spelled_no_cell": 0}
    read_as: dict[tuple[int, int], int] = {}                           # (content, frame address) -> the frame as a number

    def false(far: int, at: int, n: int, by: str | None) -> None:
        out["false_claimants"] += 1
        if by is None:
            out["spelled_no_cell"] += 1
        else:
            out["false_parted_by"][by] = out["false_parted_by"].get(by, 0) + 1
        if len(out["false"]) < LISTED:
            out["false"].append({"far": f"{far:#010x}", "word": at >> 5, "bit": at & 31, "spelled": n, "parted_by": by or "no cell has that number"})

    for far, at, inverted, n in claims(found, states):
        i = index_of(design, n)
        if i is None:
            false(far, at, n, None); continue
        claimed[i] += 1
        word, bit = divmod(i, width)
        by = None
        for k, name in enumerate(ASKED):
            frame = read_as.get((k, far))
            if frame is None:
                frame = read_as[(k, far)] = as_number(states[name][far])
            if (frame >> at & 1) ^ inverted != held[k][word] >> bit & 1:
                by = name; break
        if by is not None:
            false(far, at, n, by); continue
        p = packed(far, at, inverted)
        if table[i] == NO_PLACE and i not in several:
            table[i] = p
        else:
            several.setdefault(i, [table[i]] if table[i] != NO_PLACE else []).append(p)
            table[i] = NO_PLACE
    by_claims: dict[int, int] = {}
    for c in claimed:
        by_claims[c] = by_claims.get(c, 0) + 1
    without = [i for i in range(n_cells) if table[i] == NO_PLACE and i not in several]
    out.update(cells=n_cells, table=table, cells_with_one_place=n_cells - len(without) - len(several), cells_inverted=sum(1 for p in table if p != NO_PLACE and p & 1),
               cells_claimed_after_the_digits=n_cells - by_claims.get(0, 0), cells_by_claims_after_the_digits=dict(sorted(by_claims.items())),
               without=len(without), without_first=[number_at(design, i) for i in without[:LISTED]],
               several=len(several), several_first=[{"cell": number_at(design, i), "places": [list(place_of(p)) for p in ps]} for i, ps in sorted(several.items())[:LISTED]])
    return out


def others(found: Found, states: dict[str, Frames]) -> dict:
    """The bits of the frames read under every content given that are no candidates and yet do not read alike under
    all of them — what hangs on cells even in number reads the same under `zero` and `one` — and the bits that are no
    candidates and read one under all: how many of each, and the frames they are in."""
    names = sorted(states)
    fars = set.intersection(*(set(states[n]) for n in names)) if names else set()
    moving = standing = 0
    frames_moving: list[int] = []
    standing_at: dict[int, int] = {}
    for far in sorted(fars):
        every = [as_number(states[n][far]) for n in names]
        moved, ones = 0, every[0]
        for x in every[1:]:
            moved |= x ^ every[0]
            ones &= x
        cand = found.get(far, (0, 0))[0]
        if moved & ~cand:
            moving += (moved & ~cand).bit_count()
            frames_moving.append(far)
        standing += (ones & ~cand & ~moved).bit_count()
        for at in bits_of(ones & ~cand & ~moved):
            standing_at[at] = standing_at.get(at, 0) + 1
    most = sorted(standing_at.items(), key=lambda x: (-x[1], x[0]))
    return {"contents": names, "frames": len(fars), "bits_that_move_and_are_no_candidates": moving, "frames_with_such": len(frames_moving),
            "the_first": [f"{f:#010x}" for f in frames_moving[:LISTED]], "bits_that_are_no_candidates_and_read_one_throughout": standing,
            "places_of_a_frame_with_such": len(standing_at),
            "in_how_many_frames_by_place": {f"word {at >> 5}, bit {at & 31}": k for at, k in most[:LISTED]}}


def confirmed(design: dict, table, whole: Frames, name: str) -> dict:
    """The table held to a content none of it was made from: at how many cells the place reads what the cell holds,
    and which do not."""
    if name in st.UNIFORM + st.DIGIT + ASKED:
        raise ValueError(f"the table was made from {name}: it confirms nothing")
    return held_to(design, table, whole, name)


def held_to(design: dict, table, whole: Frames, name: str) -> dict:
    """Frames read under a content held to the table: at how many cells the place reads what the cell holds, and which
    do not. Whether that confirms the table is `confirmed`'s to say."""
    ram = design["ram"]
    held, width = st.words_of(design, name), ram["width"]
    read_as: dict[int, int] = {}
    wrong, unread, placed = [], [], 0
    for i, p in enumerate(table):
        if p == NO_PLACE:
            continue
        placed += 1
        far, at = p >> 13, p >> 1 & 0xFFF
        if far not in whole:
            unread.append(i); continue
        frame = read_as.get(far)
        if frame is None:
            frame = read_as[far] = as_number(whole[far])
        word, bit = divmod(i, width)
        if (frame >> at & 1) ^ (p & 1) != held[word] >> bit & 1:
            wrong.append(i)
    return {"content": name, "cells": placed, "as_the_table_says": placed - len(wrong) - len(unread), "wrong": len(wrong), "not_read": len(unread),
            "wrong_first": [number_at(design, i) for i in wrong[:LISTED]], "not_read_first": [number_at(design, i) for i in unread[:LISTED]],
            "holds": not wrong and not unread and placed == len(table)}


# ---------------------------------------------------------------------------------------------- the table as a file
NONE_STORED = 0xFFFFFFFF


def table_file(table) -> tuple[list[int], bytes]:
    """The table as it is stored: the frames that hold a cell, in order, and four bytes a cell, least significant
    first, in the order of `index_of` — which of those frames (from bit 13 up), the bit of the frame (bits 1 to 12:
    32 x word + bit), and whether the place is inverted (bit 0); all ones where a cell has no place."""
    frames = sorted({p >> 13 for p in table if p != NO_PLACE})
    which = {far: k for k, far in enumerate(frames)}
    if len(frames) >= 1 << 19:
        raise ValueError(f"{len(frames)} frames hold a cell: more than the stored form has room for")
    out = array("I", (NONE_STORED if p == NO_PLACE else which[p >> 13] << 13 | p & 0x1FFF for p in table))
    if out.itemsize != 4:
        raise ValueError("this machine has no word of four bytes to store the table in")
    if sys.byteorder != "little":
        out.byteswap()
    return frames, out.tobytes()


def table_from(frames: list[int], raw: bytes, design: dict):
    """The stored table again. What is not as long as the design has cells, or names a frame that is not listed, is
    refused."""
    ram = design["ram"]
    n_cells = len(ram["sites"]) * ram["words"] * ram["width"]
    if len(raw) != 4 * n_cells:
        raise ValueError(f"a table of {len(raw)} bytes; the design has {n_cells} cells of four bytes each")
    stored = array("I")
    stored.frombytes(raw)
    if sys.byteorder != "little":
        stored.byteswap()
    if any(x != NONE_STORED and x >> 13 >= len(frames) for x in stored):
        raise ValueError("the table names a frame that is not among those listed with it")
    return array("q", (NO_PLACE if x == NONE_STORED else frames[x >> 13] << 13 | x & 0x1FFF for x in stored))


def masks(found: Found) -> dict:
    """The candidates as they are written out: for each frame with one, which bits follow and which of them inverted —
    each a number in hexadecimal whose bit 32 x word + bit is that bit of the frame."""
    return {f"{far:#010x}": {"follow": f"{m:x}", "inverted": f"{i:x}"} for far, (m, i) in sorted(found.items())}


def found_from(written: dict) -> Found:
    return {int(far, 16): (int(x["follow"], 16), int(x["inverted"], 16)) for far, x in written.items()}
