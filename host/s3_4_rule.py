#!/usr/bin/env python3
"""S3.4: the rule the probed sites obey — docs/s3_plan.md, sections 41 to 45.

From the table of part 2 (which place is which probe, at every site probed), the census and the design's record of its
sites — their names, the kind of site and the kind of flip-flop of each — this says how the place at which a flip-
flop's captured state reads depends on its site, as far as the sites probed show, and for no other site more than
"the rule says":

    the slice     within the site's frame and its words, which position lies at which bit — for each kind of site
    the sense     whether a place reads as its flip-flop holds or the opposite — for each kind of site and of flip-flop
    the half      which half of the device (as the census names the halves) the rows 0 to 49 and 50 to 99 lie in
    the column    which column of the census's block type 0 a column of sites lies in, and which frame of it
    the word      which words of the frame a row has

Each part is read from the measurements alone and is said to be a rule only if every site measured obeys it; where
they do not, what was measured is set down instead and the part says so. The names of the positions, of the sites, of
their kinds and of the kinds of flip-flop are the build's and the design's words; the device showed places.

Beside the rule, and no part of it: how the flip-flops of a SLICEM site lie to its LUT RAM as S2.5 measured it
(`beside`), where that rule is given.

Nothing here reads a database, and nothing is graded. The prediction of part 0 is not read here."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s3_4_states as st  # noqa: E402

ROWS_A_HALF = 50


def one(values) -> object | None:
    """The one value they all have, or None."""
    s = {json.dumps(v, sort_keys=True) for v in values}
    return json.loads(next(iter(s))) if len(s) == 1 else None


def whole_sites(table: dict[int, dict]) -> list[int]:
    """The sites every one of whose eight probes has a place in the table."""
    return [s for s in range(st.SITES) if all(st.POSITIONS * s + k in table for k in range(st.POSITIONS))]


def words_fit(by_row: dict[int, set]) -> list[int] | None:
    """The rows after which the one word more may lie, if every row measured has two words next to each other — 2 r
    and 2 r + 1 up to that row, 2 r + 1 and 2 r + 2 above it; -1: above every row. None where a row has other words
    at one site than at another; an empty list where no such row fits."""
    if any(len(v) != 1 for v in by_row.values()):
        return None
    its = {r: list(min(v)) for r, v in by_row.items()}
    return [f for f in range(-1, ROWS_A_HALF) if all(w == [2 * r + (1 if r > f else 0), 2 * r + (1 if r > f else 0) + 1] for r, w in its.items())]


def rule(table: dict[int, dict], design: dict, census: dict, ram_rule: dict | None = None) -> dict:
    """`table`: probe -> its place ("far", "word", "bit", "inverted"), as the chain of part 2 has it. Sites of which
    not all eight probes have a place are left out and counted."""
    lay = s2_2_shares.layout(census)
    cols = s2_2_shares.columns(lay)
    col_of = {far: i for i, c in enumerate(cols) for far in c}
    at = design["probes"]["at"]
    names = design["probes"]["positions"]
    per: list[dict] = []
    for s in whole_sites(table):
        x, y = (int(v) for v in re.fullmatch(r"SLICE_X(\d+)Y(\d+)", at[s]["name"]).groups())
        its = [table[st.POSITIONS * s + k] for k in range(st.POSITIONS)]
        fars = sorted({int(e["far"], 16) for e in its})
        low, words = fars[0], sorted({e["word"] for e in its})
        col = cols[col_of[low]] if low in col_of else []
        per.append({"site": s, "name": at[s]["name"], "x": x, "y": y, "kind_of_site": at[s]["kind_of_site"], "primitive": at[s]["primitive"],
                    "frames": fars, "words": words, "layout": [[int(e["far"], 16) - low, e["word"] - words[0], e["bit"]] for e in its],
                    "senses": [bool(e["inverted"]) for e in its],
                    "census_half": lay["column"][low][1] if low in lay["column"] else None,
                    "census_column": lay["column"][low][3] if low in lay["column"] else None,
                    "frames_of_its_column": len(col), "frame_of_its_column": col.index(low) if low in col else None})
    kinds_of_site = sorted({p["kind_of_site"] for p in per})
    doc: dict = {"schema": "s3_4_rule", "schema_version": 1, "label": "closed-book in its programs",
                 "what": "how the place at which a flip-flop's captured state reads in configuration memory depends on its site, as the sites probed by the "
                         "design s3b show it (docs/s3_plan.md, section 41). Measured at the sites listed; for every other site this is what the rule says, "
                         "and nothing here has shown it.",
                 "design": design["name"], "sites_measured": len(per), "sites_of_the_design_not_measured": st.SITES - len(per),
                 "measured": {k: {"sites": sum(1 for p in per if p["kind_of_site"] == k),
                                  "columns_of_sites": sorted({p["x"] for p in per if p["kind_of_site"] == k}),
                                  "by_kind_of_flip_flop": {f: sum(1 for p in per if p["kind_of_site"] == k and p["primitive"] == f)
                                                           for f in sorted({p["primitive"] for p in per if p["kind_of_site"] == k})}} for k in kinds_of_site}}
    obeyed: dict[str, bool] = {}
    # ---- the slice: which position lies at which bit, for each kind of site
    layouts = {k: one(p["layout"] for p in per if p["kind_of_site"] == k) for k in kinds_of_site}
    obeyed["the_slice"] = bool(per) and all(v is not None for v in layouts.values())
    if obeyed["the_slice"]:
        doc["the_slice"] = {"says": "at every site measured of one kind of site the eight positions lie at the same eight bits of the site's words, whatever the "
                                    "kind of its flip-flops",
                            "positions": {k: [{"position": names[j], "frame_above_the_lowest": f, "word_of_the_site_s": w, "bit": b} for j, (f, w, b) in enumerate(v)]
                                          for k, v in layouts.items()},
                            "along_the_frame": {k: [names[j] for j in sorted(range(st.POSITIONS), key=lambda j: tuple(v[j]))] for k, v in layouts.items()},
                            "the_same_for_every_kind_of_site": one(layouts.values()) is not None,
                            "whose_word": "the names of the positions and of the kinds of site are the design's record (pl/s3b/design.json), and the build fails "
                                          "unless each probe is on its position: what was placed, not something the device showed"}
    else:
        by_kind: dict[str, int] = {}
        for k in kinds_of_site:
            for f in sorted({p["primitive"] for p in per if p["kind_of_site"] == k}):
                by_kind[f"{k}, {f}"] = len({json.dumps(p["layout"]) for p in per if p["kind_of_site"] == k and p["primitive"] == f})
        doc["the_slice"] = {"says": "the sites measured of one kind of site do not all have their eight positions at the same bits",
                            "layouts": {k: len({json.dumps(p["layout"]) for p in per if p["kind_of_site"] == k}) for k in kinds_of_site},
                            "layouts_by_kind_of_flip_flop": by_kind}
    # ---- the sense: for each kind of site and of flip-flop
    senses: dict[str, set] = {}
    for p in per:
        senses.setdefault(f"{p['kind_of_site']}, {p['primitive']}", set()).update(p["senses"])
    obeyed["the_sense"] = bool(per) and all(len(v) == 1 for v in senses.values())
    doc["the_sense"] = {"says": ("every place of one kind of site and one kind of flip-flop reads in one sense" if obeyed["the_sense"] else
                                 "the places of one kind of site and one kind of flip-flop do not all read in one sense"),
                        "inverted": {k: (next(iter(v)) if len(v) == 1 else sorted(v)) for k, v in sorted(senses.items())},
                        "the_same_for_every_kind": len({json.dumps(sorted(v)) for v in senses.values()}) == 1 and obeyed["the_sense"],
                        "note": "inverted: the place reads one where the flip-flop held zero. The kinds were driven once (docs/s3_plan.md, section 43, point 3): a "
                                "place follows its flip-flop through that too, or it is in no table"}
    # ---- the half
    halves: dict[int, set] = {}
    for p in per:
        halves.setdefault(p["y"] // ROWS_A_HALF, set()).add(p["census_half"])
    obeyed["the_half"] = bool(per) and all(len(v) == 1 and None not in v for v in halves.values()) and len({min(v) for v in halves.values() if None not in v}) == len(halves)
    span = lambda h: f"{ROWS_A_HALF * h} to {ROWS_A_HALF * h + ROWS_A_HALF - 1}"   # noqa: E731
    doc["the_half"] = {"says": ("the rows 0 to 49 lie in one half of the device, as the census names the halves, and the rows 50 to 99 in the other"
                                if obeyed["the_half"] and len(halves) == 2 else
                                f"the rows {span(min(halves))} lie in one half of the device, as the census names the halves; no site of the other rows is whole, "
                                "and of them nothing is said" if obeyed["the_half"] else
                                "the rows do not part into the census's halves at row 50"),
                       "halves_with_a_site_measured": len(halves),
                       "rows": {f"{ROWS_A_HALF * h} to {ROWS_A_HALF * h + ROWS_A_HALF - 1}": sorted(str(x) for x in v) for h, v in sorted(halves.items())}}
    # ---- the column: which column of the census, and which frame of it
    by_x: dict[int, set] = {}
    for p in per:
        by_x.setdefault(p["x"], set()).add(p["census_column"])
    frame_of = {k: one(p["frame_of_its_column"] for p in per if p["kind_of_site"] == k) for k in kinds_of_site}
    wide = {k: one(p["frames_of_its_column"] for p in per if p["kind_of_site"] == k) for k in kinds_of_site}
    in_one = all(len(v) == 1 and None not in v for v in by_x.values())
    obeyed["the_column"] = bool(per) and in_one and all(len(p["frames"]) == 1 for p in per) and all(v is not None for v in frame_of.values()) and all(v is not None for v in wide.values())
    pairs = sorted(x for x in by_x if x % 2 == 0 and x + 1 in by_x)
    doc["the_column"] = ({"says": "the eight of a site lie in one frame; a column of sites lies in one column of the census's block type 0, the same number in both "
                                  "halves, and at every site of one kind of site the frame is the same one of its column (counted from 0)",
                          "frame_of_its_column": frame_of, "frames_of_the_column": wide,
                          "measured": {str(x): next(iter(v)) for x, v in sorted(by_x.items())},
                          "a_column_of_sites_and_the_next_number": {"pairs_measured": len(pairs), "in_one_column_of_the_census": sum(1 for x in pairs if by_x[x] == by_x[x + 1])},
                          "note": "which column of the census a column of sites lies in is measured, column by column; S2.5 found that they do not lie on one line, "
                                  "and no line is said here"}
                         if obeyed["the_column"] else
                         {"says": "the sites measured do not each lie in one frame, the same one of one column of the census for a column of sites",
                          "measured": {str(x): sorted(str(c) for c in v) for x, v in sorted(by_x.items())},
                          "frame_of_its_column": {k: sorted({str(p["frame_of_its_column"]) for p in per if p["kind_of_site"] == k}) for k in kinds_of_site},
                          "sites_in_more_than_one_frame": sum(1 for p in per if len(p["frames"]) != 1)})
    # ---- the word: which words a row has, for each kind of site
    fits: dict[str, list[int] | None] = {}
    rows: dict[str, dict[int, set]] = {}
    for k in kinds_of_site:
        by_row: dict[int, set] = {}
        for p in per:
            if p["kind_of_site"] == k:
                by_row.setdefault(p["y"] % ROWS_A_HALF, set()).add(tuple(p["words"]))
        rows[k], fits[k] = by_row, words_fit(by_row)
    obeyed["the_word"] = bool(per) and all(v for v in fits.values())
    if obeyed["the_word"]:
        def said(f: list[int]) -> str:
            if len(f) > 1:
                return f"row r of its half has two words; where the one word more lies is not fixed by the rows measured: after row {f[0]} to {f[-1]}"
            if 0 <= f[0] < ROWS_A_HALF - 1:
                return (f"row r of its half (the site's row, less 50 in the upper half) has the words 2 r and 2 r + 1 up to row {f[0]}, and 2 r + 1 and 2 r + 2 "
                        "above it: one word of the frame lies between")
            return "row r of its half has the words 2 r and 2 r + 1" if f[0] == ROWS_A_HALF - 1 else "row r of its half has the words 2 r + 1 and 2 r + 2"
        doc["the_word"] = {"says": {k: said(v) for k, v in fits.items()}, "the_one_word_more_after_row": fits, "rows_measured": {k: len(v) for k, v in rows.items()},
                           "the_same_for_every_kind_of_site": one(fits.values()) is not None,
                           "the_same_row_in_both_halves_and_in_every_column_has_the_same_words": True}
    else:
        doc["the_word"] = {"says": "the rows measured do not have their words by one such rule",
                           "rows": {k: {str(r): sorted(list(w) for w in v) for r, v in sorted(by_row.items())} for k, by_row in rows.items()}}
    doc["obeyed_by_every_site_measured"] = obeyed
    doc["one_rule"] = all(obeyed.values())
    if ram_rule is not None:
        doc["beside_the_lut_ram"] = beside(per, ram_rule)
    doc["sites"] = [{"site": p["site"], "name": p["name"], "kind_of_site": p["kind_of_site"], "primitive": p["primitive"],
                     "frames": [f"{f:#010x}" for f in p["frames"]], "words": p["words"], "inverted": sum(p["senses"])} for p in per]
    return doc


def beside(per: list[dict], ram_rule: dict) -> dict:
    """How the flip-flops of a SLICEM site lie to its LUT RAM, at the sites both steps measured: S2.5's description of
    a site has its four frames and its two words. Read off; no part of the rule."""
    theirs = {s["name"]: s for s in ram_rule.get("sites", []) if isinstance(s, dict)}
    both = [p for p in per if p["name"] in theirs]
    one_frame = [p for p in both if len(p["frames"]) == 1]
    before = {p["frames"][0] - int(theirs[p["name"]]["frames"][0], 16) for p in one_frame}
    same_words = sum(1 for p in both if p["words"] == theirs[p["name"]]["words"])
    alike = bool(both) and len(one_frame) == len(both) and same_words == len(both) and len(before) == 1   # every site, none left out
    d = next(iter(before)) if alike else 0
    return {"sites_measured_by_both": len(both), "the_same_words_as_the_lut_ram": same_words,
            "sites_in_more_than_one_frame": len(both) - len(one_frame),
            "frames_from_the_lowest_of_the_lut_ram": sorted(before),
            "says": ("at every site both measured the flip-flops lie in the words of the site's LUT RAM, "
                     + (f"{-d} frame(s) before the lowest of its four" if d < 0 else "in the lowest of its four frames" if d == 0 else
                        f"{d} frame(s) after the lowest of its four") if alike else
                     "the flip-flops do not lie to the LUT RAM alike at every site both measured" if both else "no site was measured by both"),
            "from": "the rule of S2.5 (evidence/s2_5b_17A6/rule.json), which lists each site it measured with its frames and words"}
