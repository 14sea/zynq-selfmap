#!/usr/bin/env python3
"""After the fact: hold the descriptions of S5 against prjxray-db (docs/s5_plan.md, sections 23 and 24).

Not part of any judge and of no chain: it was written after every run of S5 was stored, judged and committed, and after
section 23 had said what it compares and section 24 what the owner decided. It reads the descriptions as they are
stored and changes none of them. A disagreement is a finding, not a failure of S5: the database is one more witness,
not the answer.

    grade_s5.py [<the database's directory of the family>]

Graded: the cells of the ordinary LUTs of S5.2 (32,768 at 128 SLICEL sites), the sense in which a cell reads, and the
rule of S5.2 at the sites that were measured. **The rule at the sites that were not measured is not held here**: the
owner left that to S6 (section 24, point 2).

How the database's numbers are read is S2's grading's (`host/grade_s2.py`), with S3's choice of the types of tile
(`host/grade_s3.py`): a tile has a first frame address and a first word; a line gives a frame of the tile and a bit
counted from the tile's first word, 32 to a word, bit 0 the least significant. Other readings are counted and named;
none is taken as agreement.

The address of a cell is the one the design put on the LUT's inputs, its pins locked in the order of the address; the
database numbers the cells of a LUT by its `INIT`. The two are taken to be the same number. Where a LUT's places are
the database's as a set and not cell by cell, it is said by which exchange of address lines they would agree, if by
one: that is counted as a difference and named.

It parses no bitstream and reads no report of Vivado; the names of sites and of positions are the build's record.
"""
from __future__ import annotations

import itertools
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402  (the project's own reading of its census: in which column an address lies)
from grade_s2 import DEFAULT_DB, READINGS, SHOWN, said, xy  # noqa: E402
from grade_s3 import Database  # noqa: E402  (S2's reading of the database, over the tiles of both kinds of site)

EVIDENCE = ROOT / "evidence"
TABLE = EVIDENCE / "s5_2_17A6" / "table.json"
RULE = EVIDENCE / "s5_2_17A6" / "rule.json"
CENSUS = ROOT / "census" / "frame_census_17A6.json"
DESIGN = ROOT / "pl" / "s5a" / "design.json"
BUILD = ROOT / "pl" / "s5a" / "build.json"
LINES = 6                                            # address lines of a LUT
IN_ORDER = {f"I{k}": f"A{k + 1}" for k in range(LINES)}   # the pins as the design is to have locked them: input k at pin A(k+1)


# ---------------------------------------------------------------- the description, as a list of LUTs

def luts_of(table: dict, design: dict, build: dict) -> tuple[list[dict], list[str]]:
    """Each LUT of the table with its site and position as the build's record of its cell has them, and its places by
    address. Where the table's names are not the build's, that is listed."""
    cell_of = {4 * s["site"] + k: c for s in design["lut"]["sites"] for k, c in enumerate(s["cells"])}
    out, odd = [], []
    for l in table["luts"]:
        placed = build["probe_luts"].get(cell_of.get(l["lut"]))
        if placed is None:
            odd.append(f"LUT {l['lut']}: the build has no record of its cell")
            continue
        if (l["site"], l["position"]) != (placed["site"], placed["bel"]):
            odd.append(f"LUT {l['lut']}: the table names {l['site']} {l['position']}, the build placed it at {placed['site']} {placed['bel']}")
        out.append({"lut": l["lut"], "site": placed["site"], "position": placed["bel"], "letter": placed["bel"][0],
                    "places": [(int(f, 16), int(w), int(b)) for f, w, b in l["places"]], "inverted": set(l["inverted"])})
    return out, sorted(odd)


def moved(a: int, perm: tuple[int, ...]) -> int:
    """An address with its line k put where line perm[k] is."""
    return sum((a >> k & 1) << perm[k] for k in range(len(perm)))


def exchange(places: list[tuple[int, int, int]], theirs: dict[int, tuple[int, int, int]]) -> str:
    """By which exchange of address lines the places would be the database's cell by cell: named, or "none"."""
    if len(places) != 1 << LINES:
        return "none"
    for perm in itertools.permutations(range(LINES)):
        if all(theirs.get(moved(a, perm)) == p for a, p in enumerate(places)):
            return "line k of the description's address is line " + ", ".join(str(n) for n in perm) + " of the database's, for k = 0 to 5"
    return "none"


# ---------------------------------------------------------------- comparison 1: the cells

def grade_cells(luts: list[dict], db: Database) -> dict:
    sites = sorted({l["site"] for l in luts}, key=xy)
    content = {s: db.content(s) for s in sites}
    out: dict = {"entries": sum(len(l["places"]) for l in luts), "luts": len(luts), "sites": len(sites), "agree": 0, "differ": 0,
                 "sites_the_database_does_not_have": [s for s in sites if db.tile(s) is None],
                 "cells_the_database_has_no_line_for": 0, "differences": [],
                 "by_position": {}, "by_column_of_sites": {}, "by_type_of_tile_and_site": {}}
    kinds = {"every place agrees": 0, "the same places in another order": 0, "the places of another LUT of the site": 0,
             "the places of a LUT of the tile's other site": 0, "neither": 0}
    exchanges: dict[str, int] = {}
    for l in luts:
        s, k = l["site"], l["letter"]
        want = [content[s].get((k, a)) for a in range(len(l["places"]))]
        good = sum(p == w for p, w in zip(l["places"], want))
        out["agree"] += good
        out["differ"] += len(l["places"]) - good
        out["cells_the_database_has_no_line_for"] += sum(w is None for w in want)
        for a, (p, w) in enumerate(zip(l["places"], want)):
            if p != w and len(out["differences"]) < SHOWN:
                out["differences"].append({"site": s, "position": l["position"], "address": a, "the_description": said(p), "the_database": said(w)})
        t = db.tile(s)
        group = f"{t['type']}.{db.key(s)}" if t else "no such site in the database"
        for name, key in (("by_position", l["position"]), ("by_column_of_sites", str(xy(s)[0])), ("by_type_of_tile_and_site", group)):
            g = out[name].setdefault(key, {"cells": 0, "agree": 0})
            g["cells"] += len(l["places"])
            g["agree"] += good
        mine = set(l["places"])
        others = [o for o in (t["sites"] if t else {}) if o != s]
        if l["places"] and good == len(l["places"]):
            kinds["every place agrees"] += 1
        elif mine == {p for (ll, _), p in content[s].items() if ll == k}:
            kinds["the same places in another order"] += 1
            name = exchange(l["places"], {a: p for (ll, a), p in content[s].items() if ll == k})
            exchanges[name] = exchanges.get(name, 0) + 1
        elif any(mine == {p for (ll, _), p in content[s].items() if ll == other} for other in "ABCD" if other != k):
            kinds["the places of another LUT of the site"] += 1
        elif any(mine == {p for (ll, _), p in db.content(o).items() if ll == other} for o in others for other in "ABCD"):
            kinds["the places of a LUT of the tile's other site"] += 1
        else:
            kinds["neither"] += 1
    for name in ("by_position", "by_type_of_tile_and_site"):
        out[name] = dict(sorted(out[name].items()))
    out["by_column_of_sites"] = dict(sorted(out["by_column_of_sites"].items(), key=lambda kv: int(kv[0])))
    out["luts_compared"] = {"luts": len(luts), **kinds}
    out["exchanges_of_address_lines_by_which_a_lut_in_another_order_would_agree"] = dict(sorted(exchanges.items()))
    # counted whether anything differs or not: where all agree, these say how many would have agreed read otherwise
    out["entries_that_would_agree_under_another_reading_of_the_database"] = {
        name: sum(1 for l in luts for a, p in enumerate(l["places"])
                  if (l["letter"], a) in content[l["site"]] and move(*content[l["site"]][(l["letter"], a)]) == p)
        for name, move in READINGS.items()}
    return out


# ---------------------------------------------------------------- comparison 2: the sense

def grade_sense(luts: list[dict], db: Database) -> dict:
    """A cell of the description that is not inverted reads one where it holds one. A line of the database is set where
    the cell holds one, unless it is marked with the database's "!", which says the opposite. The two agree where a
    cell is inverted and its line marked, or neither."""
    out: dict = {"cells": sum(len(l["places"]) for l in luts), "compared": 0, "agree": 0, "differ": 0, "not_compared": 0,
                 "cells_the_description_has_inverted": sum(len(l["inverted"]) for l in luts), "lines_marked": 0, "differences": []}
    for l in luts:
        t = db.tile(l["site"])
        lay = db.layout(t["type"], db.key(l["site"])) if t else {}
        for a in range(len(l["places"])):
            line = lay.get((l["letter"], a))
            if line is None:
                out["not_compared"] += 1
                continue
            good = line[2] == (a in l["inverted"])
            out["compared"] += 1
            out["lines_marked"] += line[2]
            out["agree" if good else "differ"] += 1
            if not good and len(out["differences"]) < SHOWN:
                out["differences"].append({"site": l["site"], "position": l["position"], "address": a,
                                           "the_description_has_it_inverted": a in l["inverted"], "the_database_marks_its_line": line[2]})
    return out


# ---------------------------------------------------------------- comparison 3: the rule, at the sites measured

def one(v):
    return v[0] if isinstance(v, list) and len(v) == 1 else None


def by_rule(rule: dict, census: dict):
    """The place the rule gives for a cell: a function of the site's name, the position and the address; None where a
    part of the rule says nothing of that site, or more than one thing."""
    r = rule["rule"]
    lay = s2_2_shares.layout(census)
    cols = s2_2_shares.columns(lay)
    spans = {tuple(int(n) for n in re.fullmatch(r"(\d+) to (\d+)", k).groups()): v for k, v in r.get("the_half", {}).items()}
    rows_a_half = min((hi - lo + 1 for lo, hi in spans), default=0)

    def place(site: str, position: str, a: int) -> tuple[int, int, int] | None:
        x, y = xy(site)
        half = one(next((v for (lo, hi), v in spans.items() if lo <= y <= hi), []))
        column = one(r.get("the_column", {}).get(str(x)))
        word = one(r.get("the_word", {}).get(str(y % rows_a_half))) if rows_a_half else None
        first = one(r.get("the_frames_by_the_place_in_the_pair", {}).get("even" if x % 2 == 0 else "odd"))
        pos = one(r.get("the_position", {}).get(position))
        move = r["the_moves"][a] if a < len(r.get("the_moves", [])) else None
        if None in (half, column, word, first, pos, move):
            return None
        its = [col for col in cols if lay["column"][col[0]][:2] == (0, half) and lay["column"][col[0]][3] == column]
        if len(its) != 1 or len(its[0]) <= first + move[0]:
            return None
        return its[0][first + move[0]], word + pos[0], pos[1] + move[1]
    return place


def grade_rule(rule: dict, luts: list[dict], db: Database, census: dict) -> dict:
    place = by_rule(rule, census)
    content = {s: db.content(s) for s in {l["site"] for l in luts}}
    out: dict = {"what": "the rule at the LUTs that were measured: it must give the table back, and so count against the database as the table does. "
                         "The sites that were not measured are not held here (docs/s5_plan.md, section 24, point 2)",
                 "luts": len(luts), "cells": 0, "the_rule_gives_no_place": 0, "the_rule_gives_the_table_s_place": 0,
                 "agree": 0, "differ": 0, "differences": [], "obeyed_as_the_rule_says_of_itself": rule["rule"].get("obeyed", {})}
    for l in luts:
        for a, p in enumerate(l["places"]):
            mine = place(l["site"], l["position"], a)
            want = content[l["site"]].get((l["letter"], a))
            out["cells"] += 1
            out["the_rule_gives_no_place"] += mine is None
            out["the_rule_gives_the_table_s_place"] += mine == p
            out["agree" if mine is not None and mine == want else "differ"] += 1
            if (mine is None or mine != want) and len(out["differences"]) < SHOWN:
                out["differences"].append({"site": l["site"], "position": l["position"], "address": a, "the_rule": said(mine), "the_database": said(want)})
    return out


# ---------------------------------------------------------------- the whole

def sentences(g: dict) -> tuple[list[str], list[str], list[str]]:
    agrees: list[str] = []
    differs: list[str] = []

    def put(ok: bool, text: str) -> None:
        (agrees if ok else differs).append(text)

    r = g["cells"]
    put(r["differ"] == 0 and r["entries"] > 0,
        f"the cells: {r['agree']} of {r['entries']} of {r['luts']} LUTs at {r['sites']} site(s) lie where the database puts that cell of that LUT"
        + ("" if r["differ"] == 0 else f"; {r['differ']} do not"))
    for name, n in r["exchanges_of_address_lines_by_which_a_lut_in_another_order_would_agree"].items():
        differs.append(f"the numbering of the cells: {n} LUT(s) have the database's places in another order" + ("" if name == "none" else f", and would agree if {name}"))
    r = g["sense"]
    put(r["differ"] == 0 and r["not_compared"] == 0 and r["compared"] > 0,
        f"the sense: {r['agree']} of {r['compared']} cells read as the database's lines say, {r['lines_marked']} of the lines marked and "
        f"{r['cells_the_description_has_inverted']} of the cells inverted" + (f"; {r['not_compared']} have no line" if r["not_compared"] else ""))
    r = g["rule"]
    put(r["the_rule_gives_the_table_s_place"] == r["cells"] > 0,
        f"the rule and the table: the rule gives the table's place at {r['the_rule_gives_the_table_s_place']} of {r['cells']} cells that were measured")
    put(r["differ"] == 0 and r["cells"] > 0,
        f"the rule at the sites measured: {r['agree']} of {r['cells']} cells lie by the rule where the database puts them")
    if not g["the_address"]["in_the_order_of_the_address"]:
        differs.append("the address: the design's record does not have the pins locked in the order of the address, so the numbers of the cells are not the database's to begin with")
    not_compared = [
        "the rule at the SLICEL sites that were not measured: left to S6 by the owner (docs/s5_plan.md, section 24, point 2)",
        "the 44 cells of LUT RAM of S5.5: cells of S2.5's table, graded in S2",
        "that a cell takes a write (S5.4, S5.5): what the device does, of which the database says nothing; the 344 cells of S5.4 are entries of the table graded here",
        "the graph of S5.6: held to the design's own nets, by the owner's decision of 2026-12-20",
        "the map of the check bits and bit 5 of the status: what the device does; not held to a published formula (section 24, point 4)",
        "the candidates of S5.1 and the prediction of S5.2: steps on the way, held to what the device showed",
    ]
    return agrees, differs, not_compared


def grade(db: Database, table: dict, design: dict, build: dict, rule: dict, census: dict) -> dict:
    luts, odd = luts_of(table, design, build)
    pins = design["lut"].get("pins", {})
    g: dict = {"what": "the descriptions of S5 held against prjxray-db after the fact (docs/s5_plan.md, sections 23 and 24); nothing here is part of a description",
               "database_files": db.files, "words_of_the_database_s_lines_not_read": len(db.not_read),
               "names_that_do_not_fit_the_build": odd,
               "the_address": {"pins_as_the_design_s_record_has_them": pins, "in_the_order_of_the_address": pins == IN_ORDER},
               "cells": grade_cells(luts, db), "sense": grade_sense(luts, db), "rule": grade_rule(rule, luts, db, census)}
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
