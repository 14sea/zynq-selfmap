#!/usr/bin/env python3
"""BRAM.0: where the cells of the block RAMs of the design bram_a will show, said before the board is asked —
docs/bram_plan.md, sections 2, 4 and 11.

    bram_predict.py          print the prediction (JSON); reads stored results and records only, touches no serial port

It carries what this project measured of other things to memories it has not measured, form by form:

    the half        S2.5: the rows of slices 0 to 49 in one half of the device as the census names them, 50 to 99 in
                    the other. Twenty block RAMs stand in a column where a hundred slices do, so: five rows a memory,
                    the memories 0 to 9 of a column in the one half, 10 to 19 in the other
    the words       S2.5: two words a row of a half, and one word more after row 24. Five rows a memory: ten words,
                    10 y to 10 y + 9 for the memories 0 to 4 of a half, 10 y + 1 to 10 y + 10 for 5 to 9. S1b.4 read ten
                    words of a hundred, every tenth from word 4 with the middle one passed over, in frames of this
                    block type under a design without a block RAM — the same ten groups
    the frames      every one of the 128 frames of one column of block type 1, in the memory's half: 128 frames of ten
                    words are 40,960 places for the 36,864 cells of a memory. Which places are no cells is not said
    the column      S1b.4: under a design with no block RAM the columns 0 and 1 of block type 1 were all zero and the
                    columns 2, 3 and 4 were not. Three columns of sites, three columns of frames that are not empty:
                    the sites' column X in the census's column 2 + X. This is the form that rests on least: no stage
                    measured a column of block type 1, and S2.5 found the columns of block type 0 on no line
    the sense       as it is, not inverted (S2.5)

Which cell of a memory is at which of its places is not said at all. It decides nothing: no program that finds the
cells reads this, and what is found is held against it afterwards, form by form.

No database is read and nothing is graded. That a block RAM takes the room of five rows of slices is the author's
reckoning from the two counts above and from nothing else; the prediction is there so that it can be wrong."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CENSUS = ROOT / "census" / "frame_census_17A6.json"
DESIGN = ROOT / "pl" / "bram_a" / "design.json"
RULE_RAM = ROOT / "evidence" / "s2_5b_17A6" / "rule.json"
MEMORIES_A_HALF, WORDS_A_MEMORY, FIRST_COLUMN, MIDDLE = 10, 10, 2, 50


def site_xy(name: str) -> tuple[int, int]:
    m = re.fullmatch(r"RAMB36_X(\d+)Y(\d+)", name) if isinstance(name, str) else None
    if not m:
        raise ValueError(f"{name!r} is no name of a site for a block RAM")
    return int(m.group(1)), int(m.group(2))


def columns(census: dict) -> dict[tuple[str, int], list[int]]:
    """The frame addresses of each column of block type 1, by the half and the number the census gives it."""
    out: dict[tuple[str, int], list[int]] = {}
    for e in census["entries"]:
        if e["block_type"] == 1:
            out.setdefault((e["half"], e["column"]), []).append(int(e["far"], 16))
    return {k: sorted(v) for k, v in out.items()}


def words_of(y: int) -> list[int]:
    """The ten words of the memory numbered y in its half: the middle word of a frame is passed over."""
    if not 0 <= y < MEMORIES_A_HALF:
        raise ValueError(f"a half has no memory {y}")
    first = WORDS_A_MEMORY * y + (1 if WORDS_A_MEMORY * y >= MIDDLE else 0)
    return list(range(first, first + WORDS_A_MEMORY))


def predict(design: dict, census: dict, rule_ram: dict) -> dict:
    cols = columns(census)
    if not cols:
        raise ValueError("the census has no address of block type 1")
    halves = sorted({h for h, _ in cols})
    if halves != ["bottom", "top"]:
        raise ValueError(f"the census names the halves {halves}")
    if rule_ram.get("the_half", {}).get("rows") != {"0 to 49": ["bottom"], "50 to 99": ["top"]}:
        raise ValueError("the rule of S2.5 does not say that the rows 0 to 49 lie in the bottom half and 50 to 99 in the top half")
    if rule_ram.get("the_word", {}).get("the_one_word_more_after_row") != [24]:
        raise ValueError("the rule of S2.5 does not say that a frame has one word more after row 24 of a half")
    sites = []
    for s in design["ram"]["sites"]:
        x, y = site_xy(s["name"])
        half = "bottom" if y < MEMORIES_A_HALF else "top"
        column = FIRST_COLUMN + x
        if (half, column) not in cols:
            raise ValueError(f"{s['name']}: the census has no column {column} of block type 1 in the {half} half")
        frames = cols[(half, column)]
        sites.append({"site": s["site"], "name": s["name"], "half": half, "column": column, "first_frame": f"0x{frames[0]:08x}",
                      "frames": len(frames), "words": words_of(y % MEMORIES_A_HALF)})
    taken: dict[tuple, int] = {}
    for p in sites:                                                   # two memories cannot be said to have one place
        for w in p["words"]:
            if taken.setdefault((p["half"], p["column"], w), p["site"]) != p["site"]:
                raise ValueError(f"the sites {taken[(p['half'], p['column'], w)]} and {p['site']} are given one word")
    return {"schema": "bram_prediction", "schema_version": 1, "label": "closed-book in its programs", "design": design["name"],
            "what": "where the cells of each block RAM of the design are expected among the frames of block type 1, said before any of it was read "
                    "with a block RAM in the design; no program that finds the cells reads this",
            "forms": {"the half": "the memories 0 to 9 of a column in the half the census calls bottom, 10 to 19 in the one it calls top",
                      "the words": "memory y of its half: the ten words 10 y to 10 y + 9 up to y = 4, 10 y + 1 to 10 y + 10 above",
                      "the frames": "every frame of one column of block type 1 of that half",
                      "the column": "the sites' column X in the census's column 2 + X",
                      "the sense": "as it is, not inverted"},
            "not_said": ["which cell of a memory is at which of its places", "which of a memory's 40,960 places are no cells"],
            "places_a_memory": 32 * WORDS_A_MEMORY * len(next(iter(cols.values()))), "cells_a_memory": design["ram"]["words"] * design["ram"]["width"],
            "sites": sites}


def main() -> int:
    print(json.dumps(predict(json.loads(DESIGN.read_text()), json.loads(CENSUS.read_text()), json.loads(RULE_RAM.read_text())), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
