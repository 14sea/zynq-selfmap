#!/usr/bin/env python3
"""BRAM.6 to BRAM.8: from the frames of the states to the place of each cell of bram_b, and how the cells of the two
designs lie on one another — docs/bram_plan.md, sections 23 to 25.

The questions of host/bram_decode.py, asked of the design bram_b; what does not depend on a design is taken from
there (a frame as a number, the candidates, what a candidate spells, a place as one number, the table as a file).
Each is a function of frames and of what the contents hold, and of nothing else:

    against       the candidates of this design held to the places another table has: which are both, which are
                  candidates alone, which are places alone, which are both and read inverted in one and not the other
    table         under d0 to d21 a candidate spells twenty-two digits: the number of one cell of this design. A cell
                  spelled by one candidate has that place; one spelled by none or by several has none, and a candidate
                  that spells a number no cell has is named
    held_to       under a content, whether every cell reads at its place what it holds; `confirmed` for a content the
                  table was not made from
    halves        two tables of the same places, one of each design: which cells of the one lie where which cells of
                  the other do — which halves a site is, and whether one rule says so for every site

There are no contents of words between the digits and the table here (section 23): the candidates are held to places
that are each one cell already, and a place that spells no cell or a cell spelled twice ends the step.

Nothing here knows a layout. No prediction is read, no database, and nothing is graded."""
from __future__ import annotations

import sys
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramb_states as st  # noqa: E402
from bram_decode import (LISTED, NO_PLACE, Found, Frames, as_number, bits_of, candidates, claims, count, found_from, masks, others, packed,  # noqa: E402,F401
                         place_of, table_file)

MADE_FROM = st.UNIFORM + st.DIGIT                                     # the contents the table is made from


def cells_of(design: dict) -> int:
    ram = design["ram"]
    return len(ram["halves"]) * ram["words"] * ram["width"]


def index_of(design: dict, n: int) -> int | None:
    """Where a cell's number stands among the design's cells, halves first; None for a number no cell has."""
    ram = design["ram"]
    half, address, bit = n >> 15, n >> 5 & 1023, n & 31
    if half >= len(ram["halves"]) or address >= ram["words"] or bit >= ram["width"]:
        return None
    return (half * ram["words"] + address) * ram["width"] + bit


def number_at(design: dict, i: int) -> int:
    """The number of the cell that stands at i."""
    ram = design["ram"]
    word, bit = divmod(i, ram["width"])
    half, address = divmod(word, ram["words"])
    return half << 15 | address << 5 | bit


def found_of(table) -> Found:
    """The places of a table as candidates are written: by frame, which bits, and which of them inverted."""
    out: dict[int, list[int]] = {}
    for p in table:
        if p == NO_PLACE:
            continue
        its = out.setdefault(p >> 13, [0, 0])
        its[0] |= 1 << (p >> 1 & 0xFFF)
        its[1] |= (p & 1) << (p >> 1 & 0xFFF)
    return {far: (m, i) for far, (m, i) in out.items()}


def against(found: Found, places: Found) -> dict:
    """The candidates held to the places of another table: how many are both, and which are not."""
    both = alone = missing = otherwise = 0
    first: dict[str, list] = {"candidates_that_are_no_place": [], "places_that_are_no_candidate": [], "inverted_in_one_and_not_the_other": []}

    def note(key: str, far: int, bits: int) -> None:
        for at in bits_of(bits):
            if len(first[key]) < LISTED:
                first[key].append({"far": f"{far:#010x}", "word": at >> 5, "bit": at & 31})

    for far in sorted(set(found) | set(places)):
        m, i = found.get(far, (0, 0))
        pm, pi = places.get(far, (0, 0))
        both += (m & pm).bit_count()
        alone += (m & ~pm).bit_count(); note("candidates_that_are_no_place", far, m & ~pm)
        missing += (pm & ~m).bit_count(); note("places_that_are_no_candidate", far, pm & ~m)
        otherwise += ((i ^ pi) & m & pm).bit_count(); note("inverted_in_one_and_not_the_other", far, (i ^ pi) & m & pm)
    return {"candidates": count(found)[0], "places": count(places)[0], "both": both, "candidates_that_are_no_place": alone, "places_that_are_no_candidate": missing,
            "inverted_in_one_and_not_the_other": otherwise, "first": first,
            "the_same": not alone and not missing and not otherwise and both == count(places)[0]}


def table(design: dict, found: Found, states: dict[str, Frames]) -> dict:
    """The place of every cell that exactly one candidate spells: "table", a packed place for each cell in the order
    of `index_of`, NO_PLACE where there is none. Beside it what is in no table: the candidates that spell a number no
    cell has, the cells no candidate spells, and those several spell."""
    n_cells = cells_of(design)
    out_table = array("q", [NO_PLACE]) * n_cells
    several: dict[int, list[int]] = {}
    no_cell: list[dict] = []
    spelled_no_cell = 0
    for far, at, inverted, n in claims(found, states):
        i = index_of(design, n)
        if i is None:
            spelled_no_cell += 1
            if len(no_cell) < LISTED:
                no_cell.append({"far": f"{far:#010x}", "word": at >> 5, "bit": at & 31, "spelled": n})
            continue
        p = packed(far, at, inverted)
        if out_table[i] == NO_PLACE and i not in several:
            out_table[i] = p
        else:
            several.setdefault(i, [out_table[i]] if out_table[i] != NO_PLACE else []).append(p)
            out_table[i] = NO_PLACE
    without = [i for i in range(n_cells) if out_table[i] == NO_PLACE and i not in several]
    return {"candidates": count(found)[0], "cells": n_cells, "table": out_table, "cells_with_one_place": n_cells - len(without) - len(several),
            "cells_inverted": sum(1 for p in out_table if p != NO_PLACE and p & 1), "spelled_no_cell": spelled_no_cell, "spelled_no_cell_first": no_cell,
            "without": len(without), "without_first": [number_at(design, i) for i in without[:LISTED]],
            "several": len(several), "several_first": [{"cell": number_at(design, i), "places": [list(place_of(p)) for p in ps]} for i, ps in sorted(several.items())[:LISTED]]}


def held_to(design: dict, a_table, whole: Frames, name: str, every=None) -> dict:
    """Frames read under a content held to the table: at how many cells the place reads what the cell holds, and which
    do not. `every`: the words the memories held, where they are not a content of the design as it stands."""
    width = design["ram"]["width"]
    held = st.words_of(design, name) if every is None else every
    read_as: dict[int, int] = {}
    wrong, unread, placed = [], [], 0
    for i, p in enumerate(a_table):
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
            "holds": not wrong and not unread and placed == len(a_table)}


def confirmed(design: dict, a_table, whole: Frames, name: str) -> dict:
    """The table held to a content none of it was made from."""
    if name in MADE_FROM:
        raise ValueError(f"the table was made from {name}: it confirms nothing")
    return held_to(design, a_table, whole, name)


def table_from(frames: list[int], raw: bytes, n_cells: int):
    """A stored table again (host/bram_decode.py, `table_file`), of a design of so many cells. What is not as long, or
    names a frame that is not listed, is refused."""
    if len(raw) != 4 * n_cells:
        raise ValueError(f"a table of {len(raw)} bytes; the design has {n_cells} cells of four bytes each")
    stored = array("I")
    stored.frombytes(raw)
    if sys.byteorder != "little":
        stored.byteswap()
    if any(x != 0xFFFFFFFF and x >> 13 >= len(frames) for x in stored):
        raise ValueError("the table names a frame that is not among those listed with it")
    return array("q", (NO_PLACE if x == 0xFFFFFFFF else frames[x >> 13] << 13 | x & 0x1FFF for x in stored))


def halves(design: dict, a_table, other: dict, other_table) -> dict:
    """Two tables of the same places — this design's, and that of a design whose memories are whole sites of words
    twice as wide (`other`: its description, as host/bram_decode.py has its cells: (site x words + address) x width +
    bit) — put on one another: for every site which halves have their cells where its cells are; and whether every
    site is laid over its halves as the first is — each cell of the site the same bit of the same address of the lower
    or the higher of its two halves. Where that is so and the same can be said for every address alike, bit by bit,
    it is: `rule`. The sites that are not as the first are named and nothing more is said of them. A place that only
    one of the tables has is counted and belongs to no site here."""
    ram, wide = design["ram"], other["ram"]
    width, words, w_width, w_words = ram["width"], ram["words"], wide["width"], wide["words"]
    here = {p >> 1: i for i, p in enumerate(a_table) if p != NO_PLACE}           # a place without its inversion -> the cell of this design
    of_site: dict[int, dict[tuple[int, int], tuple[int, int, int]]] = {}        # site -> (address, bit of the site) -> (half, address, bit)
    alone = inverted = 0
    for j, p in enumerate(other_table):
        if p == NO_PLACE:
            continue
        i = here.pop(p >> 1, None)
        if i is None:
            alone += 1; continue
        inverted += (a_table[i] ^ p) & 1
        word, bit = divmod(j, w_width)
        site, address = divmod(word, w_words)
        cell, b = divmod(i, width)
        half, a = divmod(cell, words)
        of_site.setdefault(site, {})[(address, bit)] = (half, a, b)
    sites, first, unlike = [], None, []
    for site in sorted(of_site):
        its = of_site[site]
        pair = sorted({h for h, _, _ in its.values()})
        rank = {h: k for k, h in enumerate(pair)}
        shape = {key: (rank[h], a, b) for key, (h, a, b) in its.items()}               # which of its halves, counted from the lower number; the address; the bit
        sites.append({"site": wide["sites"][site]["name"], "halves": [ram["halves"][h]["name"] for h in pair], "halves_by_number": pair,
                      "width_of_port_b": [ram["halves"][h]["width_b"] for h in pair], "cells": len(its)})
        if first is None:
            first = shape
        elif shape != first:
            unlike.append(wide["sites"][site]["name"])
    rule = None
    if first is not None and not unlike and len(first) == w_words * w_width:           # can it be said bit by bit, the same at every address?
        by_bit: dict[int, set] = {}
        for (address, bit), (k, a, b) in first.items():
            by_bit.setdefault(bit, set()).add((k, a - address, b))
        if all(len(v) == 1 for v in by_bit.values()):
            rule = [{"bit_of_the_site": bit, "which_half": k, "address_less_the_site_s": d, "bit_of_the_half": b} for bit, ((k, d, b),) in sorted(by_bit.items())]
    return {"places_in_both_tables": sum(s["cells"] for s in sites), "places_in_one_table_alone": alone + len(here), "inverted_in_one_and_not_the_other": int(inverted),
            "sites": sites, "every_site_is_two_halves": bool(sites) and all(len(s["halves"]) == 2 for s in sites),
            "one_rule_for_every_site": first is not None and not unlike, "sites_unlike_the_first": unlike[:LISTED], "sites_unlike_the_first_count": len(unlike),
            "the_rule_is_one_for_every_address": rule is not None, "rule": rule,
            "the_first_of_it": None if first is None else [{"address_of_the_site": key[0], "bit_of_the_site": key[1], "which_half": v[0], "address_of_the_half": v[1],
                                                           "bit_of_the_half": v[2]} for key, v in sorted(first.items())[:LISTED]]}
