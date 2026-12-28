#!/usr/bin/env python3
"""After the fact: hold the rule of S5 against prjxray-db at the SLICEL sites that were not measured
(docs/s5_plan.md, section 23, comparison 4, made as section 28 says).

Not part of any judge and of no chain, and no part of the grade of 2026-12-21 (`host/grade_s5.py`), which is not
changed: the owner left this comparison to S6 on 2026-12-21 and called for it on 2026-12-28, ahead of S6. It reads the
rule and the table as they are stored and changes neither. A disagreement is a finding: the rule said more than was
measured.

    grade_s5_rule.py [<the database's directory of the family>]

Held, at every SLICEL site of the database that the table does not have:

  4a  in a column of sites the rule names: each of the 256 cells of the site's four LUTs, the place the rule gives
      against the place the database gives — frame address, word and bit;
  4b  in a column of sites the rule does not name: the parts of the rule that need no column of frames, each for
      itself, from the places the database gives — the half, the word, the position and the moves (section 23), and
      the frames by the place in the pair (added by section 28, before this program was written).

And listed: any kind of place — a type of tile with the place of the site in its tile — among the sites not measured
that is not among those measured.

The reading of the rule is the grader's of 2026-12-21 (`by_rule`). How the database's numbers are read is S2's
grading's (`host/grade_s2.py`), over the tiles of both kinds of site (`host/grade_s3.py`): a tile has a first frame
address and a first word; a line gives a frame of the tile and a bit counted from the tile's first word, 32 to a word,
bit 0 the least significant. Other readings are counted and named; none is taken as agreement.

It parses no bitstream and reads no report of Vivado; the sites measured are those of the table's LUTs, by the build's
record.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402  (the project's own reading of its census: in which column an address lies)
from grade_s2 import DEFAULT_DB, READINGS, SHOWN, said, xy  # noqa: E402
from grade_s3 import Database  # noqa: E402  (S2's reading of the database, over the tiles of both kinds of site)
from grade_s5 import BUILD, CENSUS, DESIGN, RULE, TABLE, by_rule, luts_of, one  # noqa: E402  (the reading of the rule, and of the table's sites)

KIND = "SLICEL"                                       # the database's name for the sites whose LUTs S5 located
LETTERS = "ABCD"                                      # the four LUTs of a site
CELLS = 64                                            # cells of a LUT
HALF_WORD = 16                                        # the rule speaks of the bits of a half word
SECTION_23 = ("the_half", "the_word", "the_position", "the_moves")     # the parts that need no column, as section 23 names them
ADDED = "the_frames_by_the_place_in_the_pair"         # the part section 28 added


def kind_of_place(db: Database, site: str) -> str:
    """The type of the site's tile with the place of the site in its tile."""
    return f"{db.tile(site)['type']}.{db.key(site)}"


# ---------------------------------------------------------------- 4a: in a column of sites the rule names

def grade_named(sites: list[str], place, db: Database) -> dict:
    """The sites are given in the order of their numbers; the counts by column of sites are in the order they come."""
    out: dict = {"sites": len(sites), "cells": 0, "agree": 0, "differ": 0, "cells_for_which_the_rule_gives_no_place": 0,
                 "cells_the_database_has_no_line_for": 0, "sites_at_which_every_cell_agrees": 0,
                 "by_type_of_tile_and_site": {}, "by_column_of_sites": {}, "differences": [],
                 "cells_that_would_agree_under_another_reading_of_the_database": {name: 0 for name in READINGS}}
    for s in sites:
        theirs = db.content(s)
        good = 0
        for k in LETTERS:
            for a in range(CELLS):
                mine, want = place(s, f"{k}6LUT", a), theirs.get((k, a))
                ok = mine is not None and mine == want
                good += ok
                out["cells_for_which_the_rule_gives_no_place"] += mine is None
                out["cells_the_database_has_no_line_for"] += want is None
                if not ok and len(out["differences"]) < SHOWN:
                    out["differences"].append({"site": s, "position": f"{k}6LUT", "address": a, "the_rule": said(mine), "the_database": said(want)})
                if mine is not None and want is not None:
                    for name, move in READINGS.items():
                        out["cells_that_would_agree_under_another_reading_of_the_database"][name] += move(*want) == mine
        n = len(LETTERS) * CELLS
        out["cells"] += n
        out["agree"] += good
        out["differ"] += n - good
        out["sites_at_which_every_cell_agrees"] += good == n
        for name, key in (("by_type_of_tile_and_site", kind_of_place(db, s)), ("by_column_of_sites", str(xy(s)[0]))):
            g = out[name].setdefault(key, {"sites": 0, "cells": 0, "agree": 0, "sites_at_which_every_cell_agrees": 0})
            g["sites"] += 1
            g["cells"] += n
            g["agree"] += good
            g["sites_at_which_every_cell_agrees"] += good == n
    out["by_type_of_tile_and_site"] = dict(sorted(out["by_type_of_tile_and_site"].items()))
    return out


# ---------------------------------------------------------------- 4b: in a column of sites the rule does not name

def parts_at(site: str, theirs: dict, r: dict, lay: dict, column_of: dict[int, int], index_of: dict[int, int],
             spans: dict, rows_a_half: int) -> dict[str, bool] | None:
    """Whether each part of the rule that needs no column holds at a site, from the places the database gives for its
    cells; None where the parts cannot be read: the database has not a line for every cell, or puts a cell in a frame
    the census does not have in block type 0."""
    if len(theirs) != len(LETTERS) * CELLS or any(p[0] not in index_of for p in theirs.values()):
        return None
    x, y = xy(site)
    half = one(next((v for (lo, hi), v in spans.items() if lo <= y <= hi), []))
    word = one(r.get("the_word", {}).get(str(y % rows_a_half))) if rows_a_half else None
    first = one(r.get(ADDED, {}).get("even" if x % 2 == 0 else "odd"))
    moves = r.get("the_moves", [])
    least = min((m[0] for m in moves), default=0)      # the rule counts a move from the first of a LUT's frames; the least of them is the lowest frame
    lowest_word = min(p[1] for p in theirs.values())
    ok = {"the_half": half is not None and all(lay["column"][p[0]][1] == half for p in theirs.values()),
          "the_word": word is not None and lowest_word == word,
          "the_position": True, "the_moves": len(moves) == CELLS, ADDED: True}
    for k in LETTERS:
        cells = [theirs[(k, a)] for a in range(CELLS)]
        pos = one(r.get("the_position", {}).get(f"{k}6LUT"))
        one_column = len({column_of[p[0]] for p in cells}) == 1
        lowest = min(index_of[p[0]] for p in cells)
        ok["the_position"] &= pos is not None and all([p[1] - lowest_word, HALF_WORD * (p[2] // HALF_WORD)] == list(pos) for p in cells)
        ok["the_moves"] &= one_column and all([index_of[p[0]] - lowest, p[2] % HALF_WORD] == [m[0] - least, m[1]] for p, m in zip(cells, moves))
        ok[ADDED] &= one_column and first is not None and lowest == first + least
    return ok


def grade_unnamed(sites: list[str], rule: dict, db: Database, census: dict) -> dict:
    """The sites are given in the order of their numbers; the counts by column of sites are in the order they come."""
    r = rule["rule"]
    lay = s2_2_shares.layout(census)
    cols = s2_2_shares.columns(lay)
    column_of = {far: n for n, c in enumerate(cols) for far in c}
    index_of = {far: i for c in cols for i, far in enumerate(c)}
    spans = {tuple(int(n) for n in re.fullmatch(r"(\d+) to (\d+)", k).groups()): v for k, v in r.get("the_half", {}).items()}
    rows_a_half = min((hi - lo + 1 for lo, hi in spans), default=0)
    parts = (*SECTION_23, ADDED)
    out: dict = {"sites": len(sites),
                 "what": "the rule names no column of frames for them and so gives no place; held are the parts that need none, each for itself: "
                         + ", ".join(p.replace("_", " ") for p in parts)
                         + ". Where the database has not a line for every cell of a site, or puts one in a frame the census does not have in block type 0, "
                           "the parts cannot be read and the site holds in none",
                 "sites_at_which_the_parts_cannot_be_read": [],
                 **{p: {"sites": 0, "agree": 0, "differ": 0, "the_first_that_differ": []} for p in parts},
                 "sites_at_which_the_four_parts_of_section_23_hold": 0, "sites_at_which_all_five_hold": 0,
                 "by_type_of_tile_and_site": {}, "by_column_of_sites": {}}
    for s in sites:
        ok = parts_at(s, db.content(s), r, lay, column_of, index_of, spans, rows_a_half)
        if ok is None:
            out["sites_at_which_the_parts_cannot_be_read"].append(s)
            ok = dict.fromkeys(parts, False)
        four, five = all(ok[p] for p in SECTION_23), all(ok.values())
        out["sites_at_which_the_four_parts_of_section_23_hold"] += four
        out["sites_at_which_all_five_hold"] += five
        for p in parts:
            t = out[p]
            t["sites"] += 1
            t["agree" if ok[p] else "differ"] += 1
            if not ok[p] and len(t["the_first_that_differ"]) < SHOWN:
                t["the_first_that_differ"].append(s)
        for name, key in (("by_type_of_tile_and_site", kind_of_place(db, s)), ("by_column_of_sites", str(xy(s)[0]))):
            g = out[name].setdefault(key, {"sites": 0, **{p: 0 for p in parts}, "all_five": 0})
            g["sites"] += 1
            for p in parts:
                g[p] += ok[p]
            g["all_five"] += five
    out["by_type_of_tile_and_site"] = dict(sorted(out["by_type_of_tile_and_site"].items()))
    return out


# ---------------------------------------------------------------- the whole

def sentences(g: dict) -> tuple[list[str], list[str], list[str]]:
    agrees: list[str] = []
    differs: list[str] = []

    def put(ok: bool, text: str) -> None:
        (agrees if ok else differs).append(text)

    s = g["sites"]
    if s["measured_that_the_database_does_not_have"]:
        differs.append(f"the sites measured: the database has no site of this kind named {s['measured_that_the_database_does_not_have']}")
    n = g["in_a_column_the_rule_names"]
    put(n["differ"] == 0 and n["cells"] > 0,
        f"sites not measured, in a column of sites the rule names: by the rule {n['agree']} of {n['cells']} cells at {n['sites']} site(s) lie where the database puts them"
        + (f"; for {n['cells_for_which_the_rule_gives_no_place']} the rule gives no place" if n["cells_for_which_the_rule_gives_no_place"] else "")
        + (f"; for {n['cells_the_database_has_no_line_for']} the database has no line" if n["cells_the_database_has_no_line_for"] else ""))
    u = g["in_a_column_the_rule_does_not_name"]
    if u["sites"]:
        put(u["sites_at_which_the_four_parts_of_section_23_hold"] == u["sites"],
            f"sites not measured, in a column of sites the rule does not name: at {u['sites_at_which_the_four_parts_of_section_23_hold']} of {u['sites']} site(s) "
            f"the half, the word, the position and the moves hold")
        put(u[ADDED]["differ"] == 0,
            f"sites not measured, in a column of sites the rule does not name: at {u[ADDED]['agree']} of {u['sites']} site(s) the frames by the place in the pair hold")
    k = g["kinds_of_place"]["not_measured_and_of_no_kind_that_was_measured"]
    put(not k, "the kinds of place: every kind among the sites not measured is a kind that was measured" if not k else
        f"the kinds of place: {len(k)} kind(s) among the sites not measured were not measured: {', '.join(k)}")
    not_compared = [
        "the sites that were measured: held by the grade of 2026-12-21 (docs/s5_plan.md, section 26)",
        "the sense in which a cell reads at a site that was not measured: the rule is of the place of a cell and has no part for the sense",
        "that a cell at a site not measured takes a write: what the device does, of which the database says nothing",
        "the count of what is located: made again in S6, where what a rule says is parted by this grade (docs/s5_plan.md, sections 23 and 28)",
    ]
    return agrees, differs, not_compared


def grade(db: Database, table: dict, design: dict, build: dict, rule: dict, census: dict) -> dict:
    luts, odd = luts_of(table, design, build)
    measured = sorted({l["site"] for l in luts}, key=xy)
    have = set(measured)
    sites = db.sites_of((KIND,))
    every = set(sites)
    named_columns = sorted(int(x) for x in rule["rule"].get("the_column", {}))
    rest = [s for s in sites if s not in have]
    named = [s for s in rest if xy(s)[0] in named_columns]
    unnamed = [s for s in rest if xy(s)[0] not in named_columns]
    kinds_measured: dict[str, int] = {}
    kinds_rest: dict[str, int] = {}
    for s in sites:
        into = kinds_measured if s in have else kinds_rest
        into[kind_of_place(db, s)] = into.get(kind_of_place(db, s), 0) + 1
    g: dict = {"what": "the rule of S5 held against prjxray-db at the SLICEL sites that were not measured, after the fact (docs/s5_plan.md, section 23, comparison 4, "
                       "and section 28); nothing here is part of a description, and the grade of 2026-12-21 is not changed",
               "database_files": db.files, "words_of_the_database_s_lines_not_read": len(db.not_read),
               "names_that_do_not_fit_the_build": odd,
               "sites": {"of_this_kind_in_the_database": len(sites), "measured": len(measured),
                         "measured_that_the_database_does_not_have": [s for s in measured if s not in every],
                         "not_measured": len(rest),
                         "columns_of_sites_in_the_database": sorted({xy(s)[0] for s in every}),
                         "columns_of_sites_the_rule_names": named_columns,
                         "columns_of_sites_the_rule_does_not_name": sorted({xy(s)[0] for s in every} - set(named_columns))},
               "kinds_of_place": {"measured": dict(sorted(kinds_measured.items())), "not_measured": dict(sorted(kinds_rest.items())),
                                  "not_measured_and_of_no_kind_that_was_measured": sorted(set(kinds_rest) - set(kinds_measured))},
               "in_a_column_the_rule_names": grade_named(named, by_rule(rule, census), db),
               "in_a_column_the_rule_does_not_name": grade_unnamed(unnamed, rule, db, census)}
    g["agrees"], g["differs"], g["not_compared"] = sentences(g)
    if odd:
        g["differs"].append(f"the table names a site or a position otherwise than the build's record at {len(odd)} LUT(s)")
    return g


def main(argv: list[str]) -> int:
    db = Database.read(Path(argv[1]) if len(argv) > 1 else DEFAULT_DB)
    load = lambda p: json.loads(Path(p).read_text())    # noqa: E731
    result = grade(db, load(TABLE), load(DESIGN), load(BUILD), load(RULE), load(CENSUS))
    print(json.dumps(result, indent=1))
    return 0 if not result["differs"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
