"""The rule of S5 at the sites that were not measured (host/grade_s5_rule.py; docs/s5_plan.md, section 23, comparison 4,
and section 28). The database here is made up by the test, and so is the device: the comparison has to say "agrees" and
"differs" correctly whatever the database holds.

The made-up device and the made-up S5 are those of tests/test_grade_s5.py: SLICEL sites in the columns X1, X2, X3, X5
and X7, eight rows in two halves, and a rule that names the columns X1, X2, X3 and X5. Here the made-up S5 measured
four of the eight rows of those columns, so sixteen sites of the columns the rule names were not measured, and the
eight of X7 lie in a column it does not name. Where a test needs the lines of one column or of one tile to be other
than the rest, it gives those tiles a type of their own.
"""
from __future__ import annotations

import ast
import contextlib
import copy
import hashlib
import io
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import grade_s5_rule as R  # noqa: E402
import test_grade_s5 as T5  # noqa: E402  (the made-up S5: its table, its rule, its database)

G3 = T5.G3
MEASURED = [f"SLICE_X{x}Y{y}" for x in T5.MEASURED_X for y in (0, 1, 4, 5)]     # two rows of each half, in the columns the rule names
PARTS = ("the_half", "the_word", "the_position", "the_moves", "the_frames_by_the_place_in_the_pair")
LINE = re.compile(r"^(\w+)\.(\w+)_X(\d)\.([A-D])LUT\.INIT\[(\d+)\] (!?)(\d+)_(\d+)$")
KINDS = ("CLBL_L.SLICEL_X0", "CLBL_L.SLICEL_X1", "CLBM_L.SLICEL_X1", "CLBM_R.SLICEL_X1")


def relined(f):
    """The lines of a type of tile with the line of each cell of a LUT put where f says: f(site of the tile, LUT,
    address, frame, bit) gives the frame and the bit, or None to leave the line out."""
    def edit(text: str) -> str:
        out = []
        for line in text.splitlines():
            m = LINE.match(line)
            if m:
                i, letter, a = int(m.group(3)), m.group(4), int(m.group(5))
                new = f(i, letter, a, int(m.group(7)), int(m.group(8)))
                if new is None:
                    continue
                line = f"{m.group(1)}.{m.group(2)}_X{i}.{letter}LUT.INIT[{a:02d}] {m.group(6)}{new[0]:02d}_{new[1]:02d}"
            out.append(line)
        return "\n".join(out) + "\n"
    return edit


def database(retype: dict[str, str] | None = None, tiles=None, lines: dict | None = None, without_sites: tuple[str, ...] = ()) -> R.Database:
    """The made-up database of tests/test_grade_s5.py. `retype`: tiles, by a pattern of their names, given another type
    (whose lines are those of the type it had, until `lines` changes them). `tiles`: a change to the grid. `lines`: for a
    type, a change to the text of its lines."""
    grid = copy.deepcopy(T5.database(without_sites=without_sites).tiles)
    for pattern, ttype in (retype or {}).items():
        hit = [name for name in grid if re.fullmatch(pattern, name)]
        assert hit, pattern
        for name in hit:
            grid[name]["type"] = ttype
    if tiles:
        tiles(grid)
    text = {t: T5.lines(t) for t in sorted({tile["type"] for tile in grid.values()})}
    for t, edit in (lines or {}).items():
        assert t in text, t
        text[t] = edit(text[t])
    return R.Database(grid, text)


X7 = {r"CLBM_L_X6Y\d+": "CLBM_Q"}                     # the tiles of the column the rule does not name, as a type of their own


def graded(db=None, names=None, rule=None, table=None) -> dict:
    t, d, b = T5.described(list(names if names is not None else MEASURED))
    return R.grade(db or database(), table or t, d, b, rule or T5.the_rule(), G3.census())


class WhereTheRuleIsTheDatabases(unittest.TestCase):
    def test_everything_agrees_and_is_counted_where_it_belongs(self) -> None:
        g = graded()
        self.assertEqual(g["sites"], {"of_this_kind_in_the_database": 40, "measured": 16, "measured_that_the_database_does_not_have": [], "not_measured": 24,
                                      "columns_of_sites_in_the_database": [1, 2, 3, 5, 7], "columns_of_sites_the_rule_names": [1, 2, 3, 5],
                                      "columns_of_sites_the_rule_does_not_name": [7]})
        n = g["in_a_column_the_rule_names"]
        self.assertEqual((n["sites"], n["cells"], n["agree"], n["differ"], n["sites_at_which_every_cell_agrees"], n["differences"]), (16, 4096, 4096, 0, 16, []))
        self.assertEqual((n["cells_for_which_the_rule_gives_no_place"], n["cells_the_database_has_no_line_for"]), (0, 0))
        self.assertEqual(n["by_type_of_tile_and_site"], {k: {"sites": 4, "cells": 1024, "agree": 1024, "sites_at_which_every_cell_agrees": 4} for k in KINDS})
        self.assertEqual(n["by_column_of_sites"], {str(x): {"sites": 4, "cells": 1024, "agree": 1024, "sites_at_which_every_cell_agrees": 4} for x in T5.MEASURED_X})
        self.assertEqual(list(n["by_column_of_sites"]), ["1", "2", "3", "5"])
        self.assertEqual(list(n["by_type_of_tile_and_site"]), list(KINDS), "in the order of their names, whatever site came first")
        self.assertEqual(set(n["cells_that_would_agree_under_another_reading_of_the_database"].values()), {0})
        u = g["in_a_column_the_rule_does_not_name"]
        self.assertEqual(u["sites"], 8)
        for p in PARTS:
            self.assertEqual(u[p], {"sites": 8, "agree": 8, "differ": 0, "the_first_that_differ": []}, p)
        self.assertEqual((u["sites_at_which_the_four_parts_of_section_23_hold"], u["sites_at_which_all_five_hold"]), (8, 8))
        self.assertEqual(u["by_type_of_tile_and_site"], {"CLBM_L.SLICEL_X1": {"sites": 8, **{p: 8 for p in PARTS}, "all_five": 8}})
        self.assertEqual(u["by_column_of_sites"], {"7": {"sites": 8, **{p: 8 for p in PARTS}, "all_five": 8}})
        self.assertEqual(u["sites_at_which_the_parts_cannot_be_read"], [])
        self.assertEqual(g["kinds_of_place"], {"measured": {k: 4 for k in KINDS}, "not_measured": {**{k: 4 for k in KINDS}, "CLBM_L.SLICEL_X1": 12},
                                               "not_measured_and_of_no_kind_that_was_measured": []})
        self.assertEqual((g["differs"], len(g["agrees"]), len(g["not_compared"]), g["names_that_do_not_fit_the_build"]), ([], 4, 4, []))
        self.assertIn("4096 of 4096 cells at 16 site(s)", g["agrees"][0])
        self.assertIn("at 8 of 8 site(s) the half, the word, the position and the moves hold", g["agrees"][1])
        self.assertIn("at 8 of 8 site(s) the frames by the place in the pair hold", g["agrees"][2])
        self.assertIn("every kind among the sites not measured is a kind that was measured", g["agrees"][3])

    def test_the_sites_measured_are_those_of_the_table_and_are_not_held_again(self) -> None:
        g = graded(names=G3.sites(T5.MEASURED_X))             # every site of the columns the rule names was measured
        n = g["in_a_column_the_rule_names"]
        self.assertEqual((g["sites"]["measured"], g["sites"]["not_measured"], n["sites"], n["cells"]), (32, 8, 0, 0))
        self.assertEqual(len(g["differs"]), 1, "a grade in which no cell was held does not say that the cells agree")
        self.assertIn("0 of 0 cells at 0 site(s)", g["differs"][0])
        one_site = graded(names=["SLICE_X2Y5"])
        self.assertEqual((one_site["sites"]["measured"], one_site["in_a_column_the_rule_names"]["sites"], one_site["in_a_column_the_rule_names"]["agree"]), (1, 31, 31 * 256))

    def test_the_sites_measured_are_taken_from_the_build_s_record(self) -> None:
        t, d, b = T5.described(list(MEASURED))
        t["luts"][0]["site"] = "SLICE_X7Y7"                   # the table names a site of the column the rule does not name; the build placed the LUT at X1
        g = R.grade(database(), t, d, b, T5.the_rule(), G3.census())
        self.assertEqual((g["sites"]["measured"], g["in_a_column_the_rule_does_not_name"]["sites"], len(g["names_that_do_not_fit_the_build"])), (16, 8, 1))
        self.assertIn("otherwise than the build's record at 1 LUT(s)", g["differs"][-1])

    def test_a_kind_of_place_at_which_no_site_was_measured_is_listed_though_its_cells_agree(self) -> None:
        g = graded(names=[s for s in MEASURED if R.xy(s)[0] != 3])
        self.assertEqual(g["kinds_of_place"]["measured"], {"CLBL_L.SLICEL_X0": 4, "CLBM_L.SLICEL_X1": 4, "CLBM_R.SLICEL_X1": 4})
        self.assertEqual(g["kinds_of_place"]["not_measured_and_of_no_kind_that_was_measured"], ["CLBL_L.SLICEL_X1"])
        self.assertEqual((g["in_a_column_the_rule_names"]["sites"], g["in_a_column_the_rule_names"]["differ"], len(g["differs"])), (20, 0, 1))
        self.assertIn("1 kind(s) among the sites not measured were not measured: CLBL_L.SLICEL_X1", g["differs"][0])

    def test_a_measured_site_the_database_does_not_have_is_said(self) -> None:
        g = graded(db=database(without_sites=("SLICE_X1Y0",)))
        self.assertEqual((g["sites"]["of_this_kind_in_the_database"], g["sites"]["measured"], g["sites"]["measured_that_the_database_does_not_have"]), (39, 16, ["SLICE_X1Y0"]))
        self.assertEqual(len(g["differs"]), 1)
        self.assertIn("SLICE_X1Y0", g["differs"][0])

    def test_what_it_is_given_is_left_as_it_was(self) -> None:
        given = [*T5.described(list(MEASURED)), T5.the_rule(), G3.census()]
        kept = copy.deepcopy(given)
        R.grade(database(), *given)
        self.assertEqual(given, kept)


class InAColumnTheRuleNames(unittest.TestCase):
    def test_one_cell_elsewhere_in_the_lines_of_a_type_is_one_difference_at_each_site_of_it_that_was_not_measured(self) -> None:
        db = database(lines={"CLBM_R": relined(lambda i, l, a, f, b: (f, b ^ 16) if (i, l, a) == (1, "B", 9) else (f, b))})
        g = graded(db=db)
        n = g["in_a_column_the_rule_names"]
        self.assertEqual((n["cells"], n["agree"], n["differ"], n["sites_at_which_every_cell_agrees"]), (4096, 4092, 4, 12))
        was = T5.truth("SLICE_X5Y2", "B", 9)
        self.assertEqual(n["differences"][0], {"site": "SLICE_X5Y2", "position": "B6LUT", "address": 9, "the_rule": R.said(was), "the_database": R.said((was[0], was[1], was[2] ^ 16))})
        self.assertEqual([d["site"] for d in n["differences"]], ["SLICE_X5Y2", "SLICE_X5Y3", "SLICE_X5Y6", "SLICE_X5Y7"])
        self.assertEqual(n["by_column_of_sites"]["5"], {"sites": 4, "cells": 1024, "agree": 1020, "sites_at_which_every_cell_agrees": 0})
        self.assertEqual(n["by_type_of_tile_and_site"]["CLBM_R.SLICEL_X1"], {"sites": 4, "cells": 1024, "agree": 1020, "sites_at_which_every_cell_agrees": 0})
        self.assertEqual(n["by_column_of_sites"]["1"]["agree"], 1024)
        self.assertEqual(len(g["differs"]), 1)
        self.assertIn("4092 of 4096 cells at 16 site(s)", g["differs"][0])
        self.assertEqual(len(g["agrees"]), 3, "the column the rule does not name, twice, and the kinds of place")

    def test_one_tile_of_another_type_is_held_by_its_own_lines_and_its_kind_is_listed(self) -> None:
        db = database(retype={"CLBM_R_X4Y7": "CLBM_S"}, lines={"CLBM_S": relined(lambda i, l, a, f, b: (f + 1, b) if (i, l, a) == (1, "D", 63) else (f, b))})
        g = graded(db=db)
        n = g["in_a_column_the_rule_names"]
        self.assertEqual((n["differ"], [d["site"] for d in n["differences"]], n["differences"][0]["address"]), (1, ["SLICE_X5Y7"], 63))
        self.assertEqual(n["by_type_of_tile_and_site"]["CLBM_S.SLICEL_X1"], {"sites": 1, "cells": 256, "agree": 255, "sites_at_which_every_cell_agrees": 0})
        self.assertEqual(n["by_type_of_tile_and_site"]["CLBM_R.SLICEL_X1"], {"sites": 3, "cells": 768, "agree": 768, "sites_at_which_every_cell_agrees": 3})
        self.assertEqual(g["kinds_of_place"]["not_measured_and_of_no_kind_that_was_measured"], ["CLBM_S.SLICEL_X1"])
        self.assertEqual(len(g["differs"]), 2)
        self.assertIn("1 kind(s) among the sites not measured were not measured: CLBM_S.SLICEL_X1", g["differs"][1])

    def test_many_differences_are_counted_and_only_some_are_shown(self) -> None:
        db = database(lines={"CLBL_L": relined(lambda i, l, a, f, b: (f, b ^ 16))})
        n = graded(db=db)["in_a_column_the_rule_names"]
        self.assertEqual((n["differ"], len(n["differences"]), n["sites_at_which_every_cell_agrees"]), (2048, R.SHOWN, 8))
        self.assertEqual(n["by_type_of_tile_and_site"]["CLBL_L.SLICEL_X0"]["agree"], 0)
        self.assertEqual(n["by_type_of_tile_and_site"]["CLBL_L.SLICEL_X1"]["agree"], 0)

    def test_a_cell_without_a_line_differs_and_is_counted_as_such(self) -> None:
        db = database(lines={"CLBM_R": relined(lambda i, l, a, f, b: None if (i, l, a) == (1, "A", 0) else (f, b))})
        g = graded(db=db)
        n = g["in_a_column_the_rule_names"]
        self.assertEqual((n["differ"], n["cells_the_database_has_no_line_for"], n["cells_for_which_the_rule_gives_no_place"]), (4, 4, 0))
        self.assertEqual(n["differences"][0]["the_database"], "nothing")
        self.assertIn("for 4 the database has no line", g["differs"][0])
        self.assertNotIn("the rule gives no place", g["differs"][0])

    def test_where_a_part_of_the_rule_says_two_things_there_is_no_place_and_no_agreement(self) -> None:
        rule = T5.the_rule()
        rule["rule"]["the_column"]["5"] = [G3.COLUMN[4], G3.COLUMN[0]]
        g = graded(rule=rule)
        n = g["in_a_column_the_rule_names"]
        self.assertEqual((n["sites"], n["differ"], n["cells_for_which_the_rule_gives_no_place"], n["cells_the_database_has_no_line_for"]), (16, 1024, 1024, 0))
        self.assertEqual(n["differences"][0]["the_rule"], "nothing")
        self.assertIn("for 1024 the rule gives no place", g["differs"][0])
        self.assertEqual(g["sites"]["columns_of_sites_the_rule_names"], [1, 2, 3, 5], "a column the rule names twice over is still a column it names")

    def test_a_column_named_wrongly_is_a_difference_at_every_cell_of_it(self) -> None:
        rule = T5.the_rule()
        rule["rule"]["the_column"]["5"] = [G3.COLUMN[0]]
        n = graded(rule=rule)["in_a_column_the_rule_names"]
        self.assertEqual((n["differ"], n["by_column_of_sites"]["5"]["agree"], n["by_column_of_sites"]["3"]["agree"], n["cells_for_which_the_rule_gives_no_place"]), (1024, 0, 1024, 0))

    def test_cells_that_agree_only_under_another_reading_are_counted_under_it_and_differ(self) -> None:
        db = database(lines={"CLBL_L": relined(lambda i, l, a, f, b: (f, 32 * (b // 32) + 31 - b % 32))})
        g = graded(db=db)
        n = g["in_a_column_the_rule_names"]
        self.assertEqual(n["cells_that_would_agree_under_another_reading_of_the_database"],
                         {"the bits of a word counted from the other end": 2048, "the words of a frame counted from the other end": 0, "both: words and bits counted from the other end": 0})
        self.assertEqual((n["differ"], len(g["differs"])), (2048, 1))


class InAColumnTheRuleDoesNotName(unittest.TestCase):
    def parts(self, db=None, rule=None) -> tuple[dict, dict]:
        g = graded(db=db, rule=rule)
        return g, g["in_a_column_the_rule_does_not_name"]

    def held(self, u: dict) -> dict:
        return {p: u[p]["agree"] for p in PARTS}

    def test_a_type_of_its_own_with_the_same_lines_holds_in_every_part(self) -> None:
        g, u = self.parts(database(retype=X7))
        self.assertEqual((self.held(u), u["sites_at_which_all_five_hold"]), ({p: 8 for p in PARTS}, 8))
        self.assertEqual(g["in_a_column_the_rule_names"]["differ"], 0)
        self.assertEqual(g["kinds_of_place"]["not_measured_and_of_no_kind_that_was_measured"], ["CLBM_Q.SLICEL_X1"])
        self.assertEqual(len(g["differs"]), 1, "the kind of place, and nothing else")

    def test_the_half(self) -> None:
        def other_half(grid: dict) -> None:
            grid["CLBM_L_X6Y0"]["bits"]["CLB_IO_CLK"]["baseaddr"] = f"0x{G3.far(G3.ROWS, G3.COLUMN[6], 0):08X}"
        g, u = self.parts(database(tiles=other_half))
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_half": 7})
        self.assertEqual((u["the_half"]["the_first_that_differ"], u["sites_at_which_the_four_parts_of_section_23_hold"], u["sites_at_which_all_five_hold"]), (["SLICE_X7Y0"], 7, 7))
        self.assertEqual(len(g["differs"]), 1)
        self.assertIn("at 7 of 8 site(s) the half, the word, the position and the moves hold", g["differs"][0])

    def test_the_word(self) -> None:
        def one_word_on(grid: dict) -> None:
            grid["CLBM_L_X6Y3"]["bits"]["CLB_IO_CLK"]["offset"] += 1
        g, u = self.parts(database(tiles=one_word_on))
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_word": 7})
        self.assertEqual(u["the_word"]["the_first_that_differ"], ["SLICE_X7Y3"])

    def test_the_position(self) -> None:
        g, u = self.parts(database(retype=X7, lines={"CLBM_Q": relined(lambda i, l, a, f, b: (f, b ^ 16) if i == 1 and l in "AB" else (f, b))}))
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_position": 0})
        self.assertEqual((u["sites_at_which_the_four_parts_of_section_23_hold"], u["by_type_of_tile_and_site"]["CLBM_Q.SLICEL_X1"]["the_position"], u["by_type_of_tile_and_site"]["CLBM_Q.SLICEL_X1"]["the_moves"]), (0, 0, 8))
        self.assertEqual(g["in_a_column_the_rule_names"]["differ"], 0, "the sites of the columns the rule names have the lines of their own types")

    def test_the_position_of_one_cell_that_is_not_the_first_of_its_lut(self) -> None:
        g, u = self.parts(database(retype=X7, lines={"CLBM_Q": relined(lambda i, l, a, f, b: (f, b ^ 16) if (i, l, a) == (1, "B", 9) else (f, b))}))
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_position": 0}, "its frame and its bit of the half word are the move's still")

    def test_many_sites_at_which_a_part_differs_are_counted_and_only_some_are_listed(self) -> None:
        rule = T5.the_rule()
        rule["rule"]["the_column"].pop("1")                       # sixteen sites in columns the rule does not name
        rule["rule"]["the_position"]["B6LUT"] = [[1, 16]]
        u = graded(names=[s for s in MEASURED if R.xy(s)[0] != 1], rule=rule)["in_a_column_the_rule_does_not_name"]
        self.assertEqual((u["sites"], u["the_position"]["differ"], len(u["the_position"]["the_first_that_differ"])), (16, 16, R.SHOWN))
        self.assertEqual(u["the_position"]["the_first_that_differ"][:2], ["SLICE_X1Y0", "SLICE_X1Y1"])

    def test_the_position_s_word(self) -> None:
        g, u = self.parts(database(retype=X7, lines={"CLBM_Q": relined(lambda i, l, a, f, b: (f, b ^ 32) if i == 1 and l in "AC" else (f, b))}))
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_position": 0})

    def test_the_moves_a_frame(self) -> None:
        def changed_about(i, l, a, f, b):
            if (i, l) == (1, "A") and a in (0, 1):            # the cells of addresses 0 and 1 lie in two frames, at the same bit
                return T5.FIRST[1] + T5.MOVES[a ^ 1][0], b
            return f, b
        self.assertNotEqual(T5.MOVES[0][0], T5.MOVES[1][0])
        g, u = self.parts(database(retype=X7, lines={"CLBM_Q": relined(changed_about)}))
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_moves": 0})
        self.assertEqual(u["the_moves"]["the_first_that_differ"], [f"SLICE_X7Y{y}" for y in range(8)])

    def test_the_moves_a_bit(self) -> None:
        def changed_about(i, l, a, f, b):
            if (i, l) == (1, "C") and a in (0, 4):            # the cells of addresses 0 and 4 lie in one frame, at two bits of the half word
                return f, 32 * T5.POS["C"][0] + T5.POS["C"][1] + T5.MOVES[a ^ 4][1]
            return f, b
        self.assertEqual(T5.MOVES[0][0], T5.MOVES[4][0])
        self.assertNotEqual(T5.MOVES[0][1], T5.MOVES[4][1])
        g, u = self.parts(database(retype=X7, lines={"CLBM_Q": relined(changed_about)}))
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_moves": 0})

    def test_the_frames_by_the_place_in_the_pair_is_held_apart_from_the_four_of_section_23(self) -> None:
        g, u = self.parts(database(retype=X7, lines={"CLBM_Q": relined(lambda i, l, a, f, b: (f + 1, b) if i == 1 else (f, b))}))
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_frames_by_the_place_in_the_pair": 0})
        self.assertEqual((u["sites_at_which_the_four_parts_of_section_23_hold"], u["sites_at_which_all_five_hold"], u["by_column_of_sites"]["7"]["all_five"]), (8, 0, 0))
        self.assertEqual(len(g["differs"]), 2, "the frames, and the kind of place")
        self.assertIn("at 0 of 8 site(s) the frames by the place in the pair hold", g["differs"][0])
        self.assertIn("at 8 of 8 site(s) the half, the word, the position and the moves hold", g["agrees"][1])

    def test_the_frames_of_one_lut_alone(self) -> None:
        g, u = self.parts(database(retype=X7, lines={"CLBM_Q": relined(lambda i, l, a, f, b: (f + 1, b) if (i, l) == (1, "D") else (f, b))}))
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_frames_by_the_place_in_the_pair": 0})

    def test_the_rule_s_own_parts_are_what_is_held(self) -> None:
        for part, change in (("the_half", lambda r: r["the_half"].update({f"0 to {G3.ROWS - 1}": ["top"]})),
                             ("the_word", lambda r: r["the_word"].update({"2": [0]})),
                             ("the_position", lambda r: r["the_position"].update({"B6LUT": [[0, 0]]})),
                             ("the_moves", lambda r: r["the_moves"].__setitem__(5, [r["the_moves"][5][0], r["the_moves"][5][1] ^ 1])),
                             ("the_frames_by_the_place_in_the_pair", lambda r: r["the_frames_by_the_place_in_the_pair"].update({"odd": [1]}))):
            rule = T5.the_rule()
            change(rule["rule"])
            g, u = self.parts(rule=rule)
            self.assertLess(u[part]["agree"], 8, part)
            self.assertEqual({p: u[p]["agree"] for p in PARTS if p != part}, {p: 8 for p in PARTS if p != part}, part)

    def test_a_rule_whose_moves_begin_one_frame_on_and_whose_first_frame_is_one_less_says_the_same(self) -> None:
        rule = T5.the_rule()
        rule["rule"]["the_moves"] = [[m[0] + 1, m[1]] for m in rule["rule"]["the_moves"]]
        rule["rule"]["the_frames_by_the_place_in_the_pair"] = {"even": [T5.FIRST[0] - 1], "odd": [T5.FIRST[1] - 1]}
        g, u = self.parts(rule=rule)
        self.assertEqual((self.held(u), g["in_a_column_the_rule_names"]["differ"], g["differs"]), ({p: 8 for p in PARTS}, 0, []))
        rule["rule"]["the_frames_by_the_place_in_the_pair"]["odd"] = [T5.FIRST[1]]      # the moves one frame on and the first frame as it was: one frame too far
        g, u = self.parts(rule=rule)
        self.assertEqual(self.held(u), {**{p: 8 for p in PARTS}, "the_frames_by_the_place_in_the_pair": 0})

    def test_a_part_that_says_two_things_or_nothing_holds_nowhere(self) -> None:
        for part, change in (("the_half", lambda r: r["the_half"].update({f"0 to {G3.ROWS - 1}": ["bottom", "top"]})),
                             ("the_word", lambda r: r["the_word"].pop("1")),
                             ("the_position", lambda r: r["the_position"].update({"C6LUT": []})),
                             ("the_moves", lambda r: r["the_moves"].pop()),
                             ("the_frames_by_the_place_in_the_pair", lambda r: r["the_frames_by_the_place_in_the_pair"].update({"odd": [0, 0]}))):
            rule = T5.the_rule()
            change(rule["rule"])
            g, u = self.parts(rule=rule)
            self.assertLess(u[part]["agree"], 8, part)
            self.assertEqual({p: u[p]["agree"] for p in PARTS if p != part}, {p: 8 for p in PARTS if p != part}, part)

    def test_a_site_without_a_line_for_every_cell_is_listed_and_holds_in_nothing(self) -> None:
        g, u = self.parts(database(retype=X7, lines={"CLBM_Q": relined(lambda i, l, a, f, b: None if (i, l, a) == (1, "D", 63) else (f, b))}))
        self.assertEqual(u["sites_at_which_the_parts_cannot_be_read"], [f"SLICE_X7Y{y}" for y in range(8)])
        self.assertEqual((self.held(u), u["sites_at_which_all_five_hold"]), ({p: 0 for p in PARTS}, 0))

    def test_a_site_in_a_frame_the_census_does_not_have_is_listed(self) -> None:
        def nowhere(grid: dict) -> None:
            grid["CLBM_L_X6Y5"]["bits"]["CLB_IO_CLK"]["baseaddr"] = f"0x{G3.far(5, 9, 0):08X}"
        g, u = self.parts(database(tiles=nowhere))
        self.assertEqual(u["sites_at_which_the_parts_cannot_be_read"], ["SLICE_X7Y5"])
        self.assertEqual(self.held(u), {p: 7 for p in PARTS})

    def test_a_lut_whose_cells_lie_in_two_columns_of_frames_has_neither_its_moves_nor_its_frames(self) -> None:
        """Here the rule does not name X1 either, and the tiles of X1 lie one column of frames before those of X2: a
        line 128 frames on, as the made-up addresses count, is a frame of that next column."""
        self.assertEqual(G3.COLUMN[2], G3.COLUMN[0] + 1)
        rule = T5.the_rule()
        rule["rule"]["the_column"].pop("1")
        db = database(retype={r"CLBM_L_X0Y\d+": "CLBM_P"}, lines={"CLBM_P": relined(lambda i, l, a, f, b: (f + 128, b) if (i, l, a) == (1, "A", 0) else (f, b))})
        g = graded(db=db, names=[s for s in MEASURED if R.xy(s)[0] != 1], rule=rule)
        u = g["in_a_column_the_rule_does_not_name"]
        self.assertEqual((g["sites"]["columns_of_sites_the_rule_does_not_name"], u["sites"], u["sites_at_which_the_parts_cannot_be_read"]), ([1, 7], 16, []))
        self.assertEqual(self.held(u), {**{p: 16 for p in PARTS}, "the_moves": 8, "the_frames_by_the_place_in_the_pair": 8})
        self.assertEqual(u["by_column_of_sites"]["1"], {"sites": 8, "the_half": 8, "the_word": 8, "the_position": 8, "the_moves": 0, "the_frames_by_the_place_in_the_pair": 0, "all_five": 0})
        self.assertEqual(u["by_column_of_sites"]["7"]["all_five"], 8)
        self.assertEqual(list(u["by_column_of_sites"]), ["1", "7"])
        self.assertEqual(list(u["by_type_of_tile_and_site"]), ["CLBM_L.SLICEL_X1", "CLBM_P.SLICEL_X1"], "in the order of their names, whatever site came first")


class ClosedBook(unittest.TestCase):
    def test_it_takes_the_readings_of_the_graders_before_it_and_writes_nothing(self) -> None:
        text = (ROOT / "host" / "grade_s5_rule.py").read_text()
        tree = ast.parse(text)
        imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imported - {"__future__", "json", "re", "sys", "pathlib"}, {"grade_s2", "grade_s3", "grade_s5", "s2_2_shares"},
                         "of the project's programs: the gradings before it and their reading of the census")
        for word in ("write_text", "write_bytes", "open(", "subprocess", ".bit", ".rpt", ".ll\"", "nets.json", "s5_6"):
            self.assertNotIn(word, text, word)

    def test_the_reading_of_the_rule_is_the_grader_s_of_2026_12_21(self) -> None:
        import grade_s5
        self.assertIs(R.by_rule, grade_s5.by_rule)
        self.assertIs(R.luts_of, grade_s5.luts_of)
        self.assertEqual((R.TABLE, R.RULE, R.CENSUS, R.DESIGN, R.BUILD), (grade_s5.TABLE, grade_s5.RULE, grade_s5.CENSUS, grade_s5.DESIGN, grade_s5.BUILD))


class TheCommand(unittest.TestCase):
    def run_it(self, db, names=None, given: bool = True) -> tuple[int, dict]:
        import scratch_dirs
        d = Path(scratch_dirs.mkdtemp(prefix="smgrade5r_"))
        t, design, build = T5.described(list(names if names is not None else MEASURED))
        for name, what in (("table.json", t), ("design.json", design), ("build.json", build), ("rule.json", T5.the_rule()), ("census.json", G3.census())):
            (d / name).write_text(json.dumps(what))
        said, asked = io.StringIO(), []
        with mock.patch.multiple(R, TABLE=d / "table.json", DESIGN=d / "design.json", BUILD=d / "build.json", RULE=d / "rule.json", CENSUS=d / "census.json"), \
                mock.patch.object(R.Database, "read", classmethod(lambda cls, root, device=None: asked.append(root) or db)), contextlib.redirect_stdout(said):
            rc = R.main(["grade_s5_rule.py", *([str(d)] if given else [])])
        self.assertEqual(asked, [d if given else R.DEFAULT_DB], "the database of the directory it is given, and the checkout beside the tree where it is given none")
        return rc, json.loads(said.getvalue())

    def test_it_ends_in_zero_where_nothing_differs_and_in_one_where_something_does(self) -> None:
        rc, g = self.run_it(database())
        self.assertEqual((rc, g["differs"], g["in_a_column_the_rule_names"]["agree"]), (0, [], 4096))
        rc, g = self.run_it(database(lines={"CLBM_R": relined(lambda i, l, a, f, b: (f, b ^ 1) if (i, l, a) == (1, "A", 0) else (f, b))}))
        self.assertEqual((rc, len(g["differs"])), (1, 1))

    def test_without_a_directory_it_asks_for_the_checkout_beside_the_tree(self) -> None:
        rc, g = self.run_it(database(), given=False)
        self.assertEqual((rc, g["sites"]["not_measured"]), (0, 24))

    def test_it_reads_the_files_it_names(self) -> None:
        rc, g = self.run_it(database(), names=[f"SLICE_X{x}Y0" for x in T5.MEASURED_X])      # one site of each kind of place
        self.assertEqual((rc, g["sites"]["measured"], g["in_a_column_the_rule_names"]["sites"]), (0, 4, 28))


class TheGradeThatIsStored(unittest.TestCase):
    """The grade stored with the evidence is what this program says of the stored rule and table: its first and only
    run against the database, 2026-12-28 (docs/s5_plan.md, section 30). Held to the program only where the database
    lies beside the repository: it is no part of it."""

    STORED = ROOT / "evidence" / "s5_rule_grade_2026-12-28" / "grade.json"

    def test_it_is_what_the_program_says(self) -> None:
        if not (R.DEFAULT_DB / "xc7z010" / "tilegrid.json").is_file():
            self.skipTest("no checkout of the database beside the repository")
        load = lambda p: json.loads(Path(p).read_text())    # noqa: E731
        g = R.grade(R.Database.read(R.DEFAULT_DB), load(R.TABLE), load(R.DESIGN), load(R.BUILD), load(R.RULE), load(R.CENSUS))
        self.assertEqual(json.dumps(g, indent=1) + "\n", self.STORED.read_text(), "byte for byte what the command prints")

    def test_what_the_stored_grade_says(self) -> None:
        self.assertEqual(hashlib.sha256(self.STORED.read_bytes()).hexdigest(), "950a1ec7a72989e2490d40795a916b9016de228bebc3d748353ba359573d4e18")
        g = json.loads(self.STORED.read_text())
        before = json.loads((ROOT / "evidence" / "s5_grade_2026-12-21" / "grade.json").read_text())
        self.assertEqual(g["database_files"], before["database_files"], "the five files of the grade of 2026-12-21, each as it was then")
        self.assertEqual((g["words_of_the_database_s_lines_not_read"], g["names_that_do_not_fit_the_build"]), (0, []))
        s = g["sites"]
        self.assertEqual((s["of_this_kind_in_the_database"], s["measured"], s["not_measured"], s["measured_that_the_database_does_not_have"]), (2900, 128, 2772, []))
        self.assertEqual((len(s["columns_of_sites_in_the_database"]), len(s["columns_of_sites_the_rule_names"]), s["columns_of_sites_the_rule_does_not_name"]), (29, 23, [1, 2, 3, 5, 7, 9]))
        n = g["in_a_column_the_rule_names"]
        self.assertEqual((n["sites"], n["cells"], n["agree"], n["differ"], n["sites_at_which_every_cell_agrees"], n["differences"]), (2172, 556032, 556032, 0, 2172, []))
        self.assertEqual((n["cells_for_which_the_rule_gives_no_place"], n["cells_the_database_has_no_line_for"]), (0, 0))
        self.assertEqual(set(n["cells_that_would_agree_under_another_reading_of_the_database"].values()), {0})
        self.assertEqual({k: v["sites"] for k, v in n["by_type_of_tile_and_site"].items()},
                         {"CLBLL_L.SLICEL_X0": 284, "CLBLL_L.SLICEL_X1": 284, "CLBLL_R.SLICEL_X0": 282, "CLBLL_R.SLICEL_X1": 282, "CLBLM_L.SLICEL_X1": 472, "CLBLM_R.SLICEL_X1": 568})
        self.assertTrue(all(v["cells"] == v["agree"] == 256 * v["sites"] and v["sites_at_which_every_cell_agrees"] == v["sites"]
                            for name in ("by_type_of_tile_and_site", "by_column_of_sites") for v in n[name].values()))
        self.assertEqual([int(x) for x in n["by_column_of_sites"]], s["columns_of_sites_the_rule_names"])
        self.assertEqual(sorted(v["sites"] for v in n["by_column_of_sites"].values()), [94] * 13 + [95] * 10)
        u = g["in_a_column_the_rule_does_not_name"]
        self.assertEqual((u["sites"], u["sites_at_which_the_parts_cannot_be_read"], u["sites_at_which_the_four_parts_of_section_23_hold"], u["sites_at_which_all_five_hold"]), (600, [], 600, 600))
        for p in PARTS:
            self.assertEqual(u[p], {"sites": 600, "agree": 600, "differ": 0, "the_first_that_differ": []}, p)
        self.assertEqual({k: (v["sites"], v["all_five"]) for k, v in u["by_type_of_tile_and_site"].items()},
                         {"CLBLL_L.SLICEL_X0": (100, 100), "CLBLL_L.SLICEL_X1": (100, 100), "CLBLM_L.SLICEL_X1": (100, 100), "CLBLM_R.SLICEL_X1": (300, 300)})
        self.assertEqual({k: (v["sites"], v["all_five"]) for k, v in u["by_column_of_sites"].items()}, {str(x): (100, 100) for x in (1, 2, 3, 5, 7, 9)})
        k = g["kinds_of_place"]
        self.assertEqual(k["measured"], {"CLBLL_L.SLICEL_X0": 16, "CLBLL_L.SLICEL_X1": 16, "CLBLL_R.SLICEL_X0": 18, "CLBLL_R.SLICEL_X1": 18, "CLBLM_L.SLICEL_X1": 28, "CLBLM_R.SLICEL_X1": 32})
        self.assertEqual(k["not_measured"], {"CLBLL_L.SLICEL_X0": 384, "CLBLL_L.SLICEL_X1": 384, "CLBLL_R.SLICEL_X0": 282, "CLBLL_R.SLICEL_X1": 282, "CLBLM_L.SLICEL_X1": 572, "CLBLM_R.SLICEL_X1": 868})
        self.assertEqual(k["not_measured_and_of_no_kind_that_was_measured"], [])
        self.assertEqual((g["differs"], len(g["agrees"]), len(g["not_compared"])), ([], 4, 4))
        self.assertEqual({k: v["cells"] // 256 for k, v in before["cells"]["by_type_of_tile_and_site"].items()}, k["measured"], "the sites measured, as the grade of 2026-12-21 counted their cells")


if __name__ == "__main__":
    unittest.main()
