#!/usr/bin/env python3
"""S5.0: where the cells of the ordinary LUTs of the design s5a will show, said before the board is asked —
docs/s5_plan.md, sections 4 and 11.

    s5_predict.py            print the prediction (JSON); reads stored results and records only, touches no serial port

It carries what this project measured of other things to LUTs it has not measured, form by form:

    the half        S2.5: the rows 0 to 49 in one half of the device as the census names them, 50 to 99 in the other
    the words       S2.5: two words a row of a half, and one word more after row 24 (S3.4 found the same for SLICEL sites)
    the half word   S2.5: by the position A to D of the LUT, as for the memories of a SLICEM site
    the moves       S2.5: the 64 cells of a LUT in four frames next to each other, at one half word, by the six moves
    the column      S3.4: the column of the census that a column of sites lies in — for the 11 columns of SLICEL sites
                    S3.4 measured; for the other 12 nothing is said, since S2.5 found the columns on no line
    the frames      which four of the column is not said, but for one thing: where the column holds a SLICEM site's
                    memories, not the four S2.5 found those in, since two LUTs cannot have one cell

and every cell as it is, not inverted. It decides nothing: no program that finds the cells reads this, and what is
found is held against it afterwards, form by form.

No database is read and nothing is graded. Nothing here is general knowledge of the device family: each form is read
from this project's own stored results, and is refused where those do not say it of every site they measured."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULE_RAM = ROOT / "evidence" / "s2_5b_17A6" / "rule.json"
RULE_FF = ROOT / "evidence" / "s3_4_part2_17A6" / "rule.json"
CENSUS = ROOT / "census" / "frame_census_17A6.json"
DESIGN = ROOT / "pl" / "s5a" / "design.json"
ROWS_A_HALF, CELLS, FRAMES_A_LUT = 50, 64, 4
HALF_WORDS = {"15 down to 0": 0, "31 down to 16": 16}


def site_xy(name: str) -> tuple[int, int]:
    m = re.fullmatch(r"SLICE_X(\d+)Y(\d+)", name) if isinstance(name, str) else None
    if not m:
        raise ValueError(f"{name!r} is no name of a site")
    return int(m.group(1)), int(m.group(2))


def columns(census: dict) -> dict[tuple[str, int], list[int]]:
    """The frame addresses of each column of block type 0, by the half and the number the census gives it."""
    out: dict[tuple[str, int], list[int]] = {}
    for e in census["entries"]:
        if e["block_type"] == 0:
            out.setdefault((e["half"], e["column"]), []).append(int(e["far"], 16))
    return out


def forms(ram: dict, ff: dict, census: dict) -> dict:
    """What the stored rules say, as this prediction uses it. ValueError where one does not say it of every site."""
    for part in ("the_six_moves", "the_position", "the_half", "the_word"):
        if ram["obeyed_by_every_site_measured"].get(part) is not True:
            raise ValueError(f"the rule of S2.5 does not say that every site obeys {part}")
    halves = {}
    for rows, found in ram["the_half"]["rows"].items():
        if len(found) != 1:
            raise ValueError(f"the rule of S2.5 has the rows {rows} in {len(found)} halves")
        halves[rows] = found[0]
    extra = ram["the_word"]["the_one_word_more_after_row"]
    if len(extra) != 1 or extra != ff["the_word"]["the_one_word_more_after_row"]["SLICEL"]:
        raise ValueError("the two rules do not name one row after which a word more lies")
    moves = sorted(ram["the_six_moves"]["moves"], key=lambda m: m["address"])
    if [m["address"] for m in moves] != list(range(CELLS)) or len({(m["frame_above_the_lowest"], m["bit_of_the_half_word"]) for m in moves}) != CELLS \
            or {m["frame_above_the_lowest"] for m in moves} != set(range(FRAMES_A_LUT)):
        raise ValueError("the moves of S2.5 are not 64 places in four frames")
    cols = columns(census)
    of_ram: dict[int, int] = {}                             # the column of the census -> how far into it the lowest frame of a memory lies
    for s in ram["sites"]:
        low = min(int(f, 16) for f in s["frames"])
        (key, fars), = [(k, v) for k, v in cols.items() if low in v]
        if of_ram.setdefault(key[1], fars.index(low)) != fars.index(low):
            raise ValueError("S2.5 found memories of one column at two places of it")
    return {"the_half": halves, "one_word_more_after_row": extra[0],
            "the_position": {p: {"word_of_the_site_s_two": v["word_of_the_site_s_two"], "lowest_bit": HALF_WORDS[v["half"]]} for p, v in ram["the_position"]["positions"].items()},
            "the_moves": [[m["frame_above_the_lowest"], m["bit_of_the_half_word"]] for m in moves],
            "the_column": {x: c for x, c in ff["the_column"]["measured"].items() if int(x) in ff["measured"]["SLICEL"]["columns_of_sites"]},
            "the_memories_frame_of_its_column": {str(c): at for c, at in sorted(of_ram.items())}}


def words_of(row_of_half: int, extra_after: int) -> tuple[int, int]:
    first = 2 * row_of_half + (1 if row_of_half > extra_after else 0)
    return first, first + 1


def predict(design: dict, f: dict) -> list[dict]:
    """For every LUT of the design, by its number: what is said of its place."""
    out = []
    for s in design["lut"]["sites"]:
        x, y = site_xy(s["name"])
        half = f["the_half"]["0 to 49" if y < ROWS_A_HALF else "50 to 99"]
        words = words_of(y % ROWS_A_HALF, f["one_word_more_after_row"])
        column = f["the_column"].get(str(x))
        for k, position in enumerate(s["positions"]):
            p = f["the_position"][position]
            out.append({"lut": len(out), "site": s["name"], "position": position, "half": half, "column": column,
                        "word": words[p["word_of_the_site_s_two"]], "lowest_bit": p["lowest_bit"],
                        "not_the_lowest_frame_of_its_column": f["the_memories_frame_of_its_column"].get(str(column)) if column is not None else None})
    return out


def document() -> dict:
    ram, ff, census, design = (json.loads(p.read_text()) for p in (RULE_RAM, RULE_FF, CENSUS, DESIGN))
    f = forms(ram, ff, census)
    luts = predict(design, f)
    return {"schema": "s5_prediction", "schema_version": 1, "label": "closed-book in its programs",
            "what": "where the cells of the ordinary LUTs of the probe design s5a would show in configuration memory, if what S2.5 found of the memories of "
                    "SLICEM sites and S3.4 of the flip-flops of SLICEL sites carries to them (docs/s5_plan.md, section 4). Made before the board was asked; it decides nothing.",
            "from": {"the_rule_of_s2_5": str(RULE_RAM.relative_to(ROOT)), "the_rule_of_s3_4": str(RULE_FF.relative_to(ROOT)),
                     "census": str(CENSUS.relative_to(ROOT)), "design": str(DESIGN.relative_to(ROOT))},
            "forms": f,
            "not_said": {"the_column_of_luts": sum(x["column"] is None for x in luts),
                         "the_four_frames": "for no LUT: one thing is said of them, for the LUTs with a column — not the four its SLICEM neighbour's memories have"},
            "a_cell": "address a of a LUT lies in the frame the_moves[a][0] above the lowest of its four, at its word, at bit lowest_bit + the_moves[a][1], as it is",
            "luts": luts}


def main() -> int:
    print(json.dumps(document(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
