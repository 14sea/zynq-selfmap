#!/usr/bin/env python3
"""S5: from the frames of the members to the place of each cell — docs/s5_plan.md, sections 4 and 11.

Three questions, each a function of frames and of what the members hold, and of nothing else:

    candidates    which bits read otherwise under `one` than under `zero`: a bit that reads as the content is a
                  candidate as it is, one that reads the opposite is one inverted
    claimants     under d0 to d14 a candidate reads fifteen digits: the number of one cell, which it claims
    cells         under w1 to w15 a claimant must read what that cell holds in each. A false one — a bit that hangs on
                  many cells and so spells the sum of their numbers — does not (section 4)

and `confirmed`: under w16, read whole, whether every cell of the table reads as the table says.

Nothing here knows a layout: not that the cells of a LUT lie together, not where a site's column is. No prediction is
read. A cell with no claimant left, or with more than one, has no place and is named. No database is read and nothing
is graded."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s5_states as st  # noqa: E402

Place = tuple[int, int, int]                                # frame address, word, bit
Frames = dict[int, list[int]]                               # frame address -> its words
ASKED = st.HASHED[:-1]                                      # the members of words that part true claimants from false: all but the one that confirms
LISTED = 32                                                 # of what is wanting, how many are written out; all are counted


def candidates(zero: Frames, one: Frames) -> dict[Place, bool]:
    """Every bit that reads otherwise under `one` than under `zero`, and whether it is inverted. Both must have been
    read over the same frames."""
    if set(zero) != set(one):
        raise ValueError(f"the two members were not read over the same frames: {len(set(zero) ^ set(one))} frame(s) of one alone")
    out: dict[Place, bool] = {}
    for far in sorted(zero):
        if len(zero[far]) != len(one[far]):
            raise ValueError(f"{far:#010x} has not as many words under one member as under the other")
        for w, (a, b) in enumerate(zip(zero[far], one[far])):
            moved = a ^ b
            while moved:
                bit = (moved & -moved).bit_length() - 1
                moved &= moved - 1
                out[(far, w, bit)] = bool(a >> bit & 1)
    return out


def reads(frames: Frames, place: Place, inverted: bool) -> int:
    """What a place says its cell holds."""
    far, w, bit = place
    return (frames[far][w] >> bit & 1) ^ int(inverted)


def _needed(members: dict[str, Frames], names: tuple[str, ...], found: dict[Place, bool]) -> None:
    fars = {far for far, _, _ in found}
    for name in names:
        if name not in members:
            raise ValueError(f"the member {name} was not read")
        if not fars <= set(members[name]):
            raise ValueError(f"under {name} {len(fars - set(members[name]))} frame(s) with candidates were not read")


def claimants(found: dict[Place, bool], members: dict[str, Frames]) -> dict[int, list[Place]]:
    """For every cell the candidates that spell its number under d0 to d14."""
    _needed(members, st.DIGIT, found)
    out: dict[int, list[Place]] = {}
    for place, inverted in found.items():
        out.setdefault(sum(reads(members[name], place, inverted) << j for j, name in enumerate(st.DIGIT)), []).append(place)
    return out


def parted_at(n: int, place: Place, inverted: bool, members: dict[str, Frames]) -> str | None:
    """The first member of words under which a claimant does not read what cell n holds; None where it always does."""
    return next((name for name in ASKED if reads(members[name], place, inverted) != st.cell(name, n)), None)


def cells(found: dict[Place, bool], members: dict[str, Frames]) -> dict:
    """The place of every cell that has exactly one claimant left after w1 to w15: {"table": cell -> (place, inverted)}.
    Beside it what is in no table: the cells without a claimant, those with several, and the false claimants — each
    with the number it spelled and the member that parted it."""
    claimed = claimants(found, members)
    _needed(members, ASKED, found)
    out: dict = {"candidates": len(found), "cells_claimed_after_the_digits": len(claimed), "claims_a_cell_after_the_digits": {},
                 "table": {}, "without": [], "several": [], "false": [], "false_parted_by": {}}
    for n in range(st.CELLS):
        places = claimed.get(n, [])
        out["claims_a_cell_after_the_digits"][len(places)] = out["claims_a_cell_after_the_digits"].get(len(places), 0) + 1
        left = []
        for place in places:
            by = parted_at(n, place, found[place], members)
            if by is None:
                left.append(place)
            else:
                out["false"].append((place, n, by))
                out["false_parted_by"][by] = out["false_parted_by"].get(by, 0) + 1
        if len(left) == 1:
            out["table"][n] = (left[0], found[left[0]])
        elif left:
            out["several"].append((n, left))
        else:
            out["without"].append(n)
    return out


def others(found: dict[Place, bool], members: dict[str, Frames]) -> dict[Place, int]:
    """The bits of the frames read that are no candidates and yet do not read alike under every member given: what
    hangs on cells even in number reads the same under `zero` and `one`. Each with how many members it reads one in."""
    names = sorted(members)
    fars = set.intersection(*(set(members[n]) for n in names)) if names else set()
    out: dict[Place, int] = {}
    for far in sorted(fars):
        for w in range(len(members[names[0]][far])):
            words = [members[n][far][w] for n in names]
            moved = 0
            for x in words[1:]:
                moved |= x ^ words[0]
            for bit in range(32):
                if moved >> bit & 1 and (far, w, bit) not in found:
                    out[(far, w, bit)] = sum(x >> bit & 1 for x in words)
    return out


def confirmed(table: dict[int, tuple[Place, bool]], whole: Frames, member: str = st.CONFIRMS) -> dict:
    """The table held to a member none of it was made from: at how many cells the place reads what the cell holds, and
    which do not."""
    if member in st.UNIFORM + st.DIGIT + ASKED:
        raise ValueError(f"the table was made from {member}: it confirms nothing")
    wrong, unread = [], []
    for n, (place, inverted) in table.items():
        if place[0] not in whole:
            unread.append(n)
        elif reads(whole, place, inverted) != st.cell(member, n):
            wrong.append(n)
    return {"member": member, "cells": len(table), "as_the_table_says": len(table) - len(wrong) - len(unread), "wrong": sorted(wrong), "not_read": sorted(unread),
            "holds": not wrong and not unread and len(table) == st.CELLS}
