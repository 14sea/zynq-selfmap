"""The grader of S5 (host/grade_s5.py; docs/s5_plan.md, sections 23 and 24). The database here is made up by the test,
and so is the device: the comparison has to say "agrees" and "differs" correctly whatever the database holds.

The made-up device is that of tests/test_grade_s3.py: two halves of four rows, a frame of nine words, tiles of two
sites numbered X and X + 1 in one column of twelve frames — CLBM (a SLICEM and a SLICEL) at X0, X4 and X6, CLBL (two
SLICEL) at X2. Here the cells of a LUT lie in four frames of the column, from frame 8 at a site of even number and
from frame 0 at one of odd number; a LUT has a half word of the site's two words, by its position; within its four
frames and its half word a cell lies by MOVES, which is no order of the address.
"""
from __future__ import annotations

import ast
import contextlib
import copy
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import grade_s5  # noqa: E402
import test_grade_s3 as G3  # noqa: E402  (the made-up device: its census, its tiles' addresses and words)

FIRST = {0: 8, 1: 0}                                   # the first of a LUT's four frames, by the site's number even or odd
POS = {"A": (0, 0), "B": (0, 16), "C": (1, 0), "D": (1, 16)}      # word of the site's two, first bit of the half word
MOVES = [((a ^ a >> 3) & 3, 15 - a // 4) for a in range(64)]      # frame of the four, bit of the half word
MEASURED_X = (1, 2, 3, 5)                              # the columns of SLICEL sites the made-up S5 probed
PINS = {f"I{k}": f"A{k + 1}" for k in range(6)}


def truth(site: str, letter: str, a: int) -> tuple[int, int, int]:
    """Where the made-up device has that cell: written here on its own, not taken from the grader."""
    x, y = grade_s5.xy(site)
    return G3.far(y, G3.COLUMN[x - x % 2], FIRST[x % 2] + MOVES[a][0]), G3.first_word(y) + POS[letter][0], POS[letter][1] + MOVES[a][1]


def lines(ttype: str, bang: tuple = (), without: tuple = ()) -> str:
    first = "SLICEM" if ttype.startswith("CLBM") else "SLICEL"
    out = []
    for i, k in ((0, first), (1, "SLICEL")):
        for letter in "ABCD":
            for a in range(64):
                if (i, letter, a) in without:
                    continue
                mark = "!" if (i, letter, a) in bang else ""
                out.append(f"{ttype}.{k}_X{i}.{letter}LUT.INIT[{a:02d}] {mark}{FIRST[i] + MOVES[a][0]:02d}_{32 * POS[letter][0] + POS[letter][1] + MOVES[a][1]:02d}")
        out += [f"{ttype}.{k}_X{i}.{pos}.ZINI {G3.FF:02d}_{G3.FIRST_SITE[pos] + i:02d}" for pos in G3.POSITIONS]
    return "\n".join(out) + "\n"


def database(without_sites: tuple[str, ...] = (), **how) -> grade_s5.Database:
    tiles = {}
    for x, ttype in G3.TYPE.items():
        for y in range(2 * G3.ROWS):
            two = {s: G3.kind(xx) for xx in (x, x + 1) if (s := f"SLICE_X{xx}Y{y}") not in without_sites}
            tiles[f"{ttype}_X{x}Y{y}"] = {"bits": {"CLB_IO_CLK": {"baseaddr": f"0x{G3.far(y, G3.COLUMN[x], 0):08X}", "frames": G3.WIDE, "offset": G3.first_word(y), "words": 2}},
                                         "sites": two, "type": ttype}
    return grade_s5.Database(tiles, {t: lines(t, **how) for t in sorted(set(G3.TYPE.values()))})


def described(names: list[str] | None = None) -> tuple[dict, dict, dict]:
    """The table of the made-up S5.2, the design's record and the build's: four LUTs at every site of the columns measured."""
    names = names or G3.sites(MEASURED_X)
    luts, sites, probes = [], [], {}
    for s, n in enumerate(names):
        cells = [f"at[{s}].lut{k}" for k in range(4)]
        sites.append({"site": s, "name": n, "cells": cells})
        for k, letter in enumerate("ABCD"):
            probes[cells[k]] = {"site": n, "bel": f"{letter}6LUT"}
            luts.append({"lut": 4 * s + k, "site": n, "position": f"{letter}6LUT", "inverted": [],
                         "places": [[f"{p[0]:#010x}", p[1], p[2]] for p in (truth(n, letter, a) for a in range(64))]})
    return {"luts": luts}, {"lut": {"pins": dict(PINS), "sites": sites}}, {"probe_luts": probes}


def the_rule() -> dict:
    return {"rule": {"the_moves": [list(m) for m in MOVES], "the_position": {f"{k}6LUT": [list(v)] for k, v in POS.items()},
                     "the_half": {f"0 to {G3.ROWS - 1}": ["bottom"], f"{G3.ROWS} to {2 * G3.ROWS - 1}": ["top"]},
                     "the_column": {str(x): [G3.COLUMN[x - x % 2]] for x in MEASURED_X},
                     "the_word": {str(r): [G3.first_word(r)] for r in range(G3.ROWS)},
                     "the_frames_by_the_place_in_the_pair": {"even": [FIRST[0]], "odd": [FIRST[1]]}, "obeyed": {"the_moves": True}}}


def graded(db=None, table=None, design=None, build=None, rule=None) -> dict:
    t, d, b = described()
    return grade_s5.grade(db or database(), table or t, design or d, build or b, rule or the_rule(), G3.census())


N = 64 * 4 * len(MEASURED_X) * 2 * G3.ROWS                # the cells of the made-up table


class TheCells(unittest.TestCase):
    def test_where_the_description_is_the_database_s_everything_agrees(self) -> None:
        g = graded()
        c = g["cells"]
        self.assertEqual((c["entries"], c["luts"], c["sites"], c["agree"], c["differ"], c["differences"], c["cells_the_database_has_no_line_for"]), (N, N // 64, N // 256, N, 0, [], 0))
        self.assertEqual(c["luts_compared"], {"luts": N // 64, "every place agrees": N // 64, "the same places in another order": 0, "the places of another LUT of the site": 0,
                                              "the places of a LUT of the tile's other site": 0, "neither": 0})
        self.assertEqual((g["differs"], len(g["agrees"]), len(g["not_compared"]), g["names_that_do_not_fit_the_build"]), ([], 4, 6, []))
        self.assertEqual(c["by_position"], {f"{k}6LUT": {"cells": N // 4, "agree": N // 4} for k in "ABCD"})
        self.assertEqual(c["by_column_of_sites"], {str(x): {"cells": N // 4, "agree": N // 4} for x in MEASURED_X})
        self.assertEqual(c["by_type_of_tile_and_site"], {"CLBL_L.SLICEL_X0": {"cells": N // 4, "agree": N // 4}, "CLBL_L.SLICEL_X1": {"cells": N // 4, "agree": N // 4},
                                                          "CLBM_L.SLICEL_X1": {"cells": N // 4, "agree": N // 4}, "CLBM_R.SLICEL_X1": {"cells": N // 4, "agree": N // 4}})

    def test_one_cell_elsewhere_is_one_difference_and_is_shown(self) -> None:
        t, d, b = described()
        was = t["luts"][5]["places"][9]
        t["luts"][5]["places"][9] = [was[0], was[1], was[2] ^ 16]
        g = graded(table=t)
        c = g["cells"]
        self.assertEqual((c["agree"], c["differ"], c["luts_compared"]["neither"], c["luts_compared"]["every place agrees"]), (N - 1, 1, 1, N // 64 - 1))
        self.assertEqual(c["differences"], [{"site": "SLICE_X1Y1", "position": "B6LUT", "address": 9, "the_description": grade_s5.said((int(was[0], 16), was[1], was[2] ^ 16)),
                                            "the_database": grade_s5.said(truth("SLICE_X1Y1", "B", 9))}])
        self.assertEqual(c["by_position"]["B6LUT"], {"cells": N // 4, "agree": N // 4 - 1})
        self.assertEqual(c["by_column_of_sites"]["1"], {"cells": N // 4, "agree": N // 4 - 1})
        self.assertEqual(c["by_type_of_tile_and_site"]["CLBM_L.SLICEL_X1"], {"cells": N // 4, "agree": N // 4 - 1})
        self.assertEqual(len(g["differs"]), 2)                # the cells; and the rule, which no longer gives the table's place there
        self.assertIn(f"{N - 1} of {N}", g["differs"][0])
        self.assertIn(f"the rule gives the table's place at {N - 1} of {N}", g["differs"][1])
        self.assertEqual((g["rule"]["agree"], g["rule"]["the_rule_gives_the_table_s_place"]), (N, N - 1))

    def test_many_differences_are_counted_and_only_some_are_shown(self) -> None:
        t, d, b = described()
        for l in t["luts"][:2]:
            l["places"] = [[f, w, b ^ 16] for f, w, b in l["places"]]
        c = graded(table=t)["cells"]
        self.assertEqual((c["differ"], len(c["differences"])), (128, grade_s5.SHOWN))

    def test_two_cells_changed_about_are_the_same_places_in_another_order_and_by_no_exchange_of_lines(self) -> None:
        t, d, b = described()
        p = t["luts"][0]["places"]
        p[3], p[40] = p[40], p[3]
        g = graded(table=t)
        c = g["cells"]
        self.assertEqual((c["differ"], c["luts_compared"]["the same places in another order"], c["exchanges_of_address_lines_by_which_a_lut_in_another_order_would_agree"]), (2, 1, {"none": 1}))
        self.assertEqual(len(g["differs"]), 3)
        self.assertIn("1 LUT(s) have the database's places in another order", g["differs"][1])
        self.assertNotIn("would agree", g["differs"][1])

    def test_address_lines_exchanged_are_a_difference_and_the_exchange_is_named(self) -> None:
        t, d, b = described()
        perm = (2, 0, 1, 3, 5, 4)                           # the description's line k is the database's line perm[k]
        for l in t["luts"][:3]:
            old = list(l["places"])
            l["places"] = [old[grade_s5.moved(a, perm)] for a in range(64)]
        g = graded(table=t)
        c = g["cells"]
        name = "line k of the description's address is line 2, 0, 1, 3, 5, 4 of the database's, for k = 0 to 5"
        self.assertEqual((c["luts_compared"]["the same places in another order"], c["exchanges_of_address_lines_by_which_a_lut_in_another_order_would_agree"]), (3, {name: 3}))
        self.assertGreater(c["differ"], 100)
        self.assertTrue(any("would agree if " + name in s for s in g["differs"]), g["differs"])
        self.assertEqual((grade_s5.moved(0b000001, perm), grade_s5.moved(0b100010, perm)), (0b000100, 0b010001))

    def test_a_lut_at_the_places_of_another_lut_of_its_site(self) -> None:
        t, d, b = described()
        t["luts"][0]["places"], t["luts"][1]["places"] = t["luts"][1]["places"], t["luts"][0]["places"]
        c = graded(table=t)["cells"]
        self.assertEqual((c["differ"], c["luts_compared"]["the places of another LUT of the site"], c["luts_compared"]["neither"]), (128, 2, 0))

    def test_a_lut_at_the_places_of_a_lut_of_the_tile_s_other_site(self) -> None:
        t, d, b = described()
        t["luts"][2]["places"] = [[f"{p[0]:#010x}", p[1], p[2]] for p in (truth("SLICE_X0Y0", "A", a) for a in range(64))]
        c = graded(table=t)["cells"]
        self.assertEqual((c["differ"], c["luts_compared"]["the places of a LUT of the tile's other site"], c["luts_compared"]["neither"]), (64, 1, 0))

    def test_bits_counted_from_the_other_end_are_not_taken_as_agreement(self) -> None:
        t, d, b = described()
        for l in t["luts"]:
            l["places"] = [[f, w, 31 - bit] for f, w, bit in l["places"]]
        g = graded(table=t)
        c = g["cells"]
        self.assertEqual((c["agree"], c["differ"]), (0, N))
        self.assertEqual(c["entries_that_would_agree_under_another_reading_of_the_database"]["the bits of a word counted from the other end"], N)
        self.assertTrue(g["differs"])

    def test_read_another_way_nothing_would_agree(self) -> None:
        self.assertEqual(set(graded()["cells"]["entries_that_would_agree_under_another_reading_of_the_database"].values()), {0})

    def test_a_site_the_database_does_not_have(self) -> None:
        g = graded(db=database(without_sites=("SLICE_X3Y2",)))
        c = g["cells"]
        self.assertEqual((c["sites_the_database_does_not_have"], c["differ"], c["cells_the_database_has_no_line_for"]), (["SLICE_X3Y2"], 256, 256))
        self.assertEqual(c["by_type_of_tile_and_site"]["no such site in the database"], {"cells": 256, "agree": 0})
        self.assertEqual((g["sense"]["not_compared"], g["sense"]["compared"]), (256, N - 256))

    def test_a_cell_the_database_has_no_line_for(self) -> None:
        g = graded(db=database(without=((1, "C", 17),)))
        c = g["cells"]
        n = 3 * 2 * G3.ROWS                                 # the measured sites that are the second of their tile: X1, X3, X5
        self.assertEqual((c["cells_the_database_has_no_line_for"], c["differ"], c["luts_compared"]["neither"]), (n, n, n))
        self.assertEqual((g["sense"]["not_compared"], len(g["differs"])), (n, 3))

    def test_a_name_in_the_table_that_is_not_the_build_s(self) -> None:
        t, d, b = described()
        t["luts"][7]["position"] = "A6LUT"
        g = graded(table=t)
        self.assertEqual(g["names_that_do_not_fit_the_build"], ["LUT 7: the table names SLICE_X1Y1 A6LUT, the build placed it at SLICE_X1Y1 D6LUT"])
        self.assertEqual((g["cells"]["differ"], g["differs"]), (0, ["the table names a site or a position otherwise than the build's record at 1 LUT(s)"]))

    def test_a_lut_the_build_has_no_record_of(self) -> None:
        t, d, b = described()
        del b["probe_luts"]["at[2].lut1"]
        g = graded(build=b)
        self.assertEqual((g["names_that_do_not_fit_the_build"], g["cells"]["luts"], g["cells"]["entries"]), (["LUT 9: the build has no record of its cell"], N // 64 - 1, N - 64))

    def test_the_site_and_the_position_are_the_build_s_and_not_the_table_s(self) -> None:
        t, d, b = described()
        t["luts"][4]["site"], t["luts"][4]["position"] = "SLICE_X5Y0", "C6LUT"
        g = graded(table=t)
        self.assertEqual((g["cells"]["differ"], len(g["names_that_do_not_fit_the_build"])), (0, 1))

    def test_pins_that_are_not_in_the_order_of_the_address(self) -> None:
        t, d, b = described()
        d["lut"]["pins"]["I0"], d["lut"]["pins"]["I1"] = "A2", "A1"
        g = graded(design=d)
        self.assertEqual((g["the_address"]["in_the_order_of_the_address"], g["cells"]["differ"], len(g["differs"])), (False, 0, 1))
        self.assertIn("pins", g["differs"][0])
        self.assertTrue(graded()["the_address"]["in_the_order_of_the_address"])


class TheSense(unittest.TestCase):
    def test_no_cell_inverted_and_no_line_marked(self) -> None:
        s = graded()["sense"]
        self.assertEqual((s["cells"], s["compared"], s["agree"], s["differ"], s["not_compared"], s["lines_marked"], s["cells_the_description_has_inverted"], s["differences"]), (N, N, N, 0, 0, 0, 0, []))

    def test_a_line_marked_with_the_database_s_bang_at_a_cell_that_is_not_inverted(self) -> None:
        g = graded(db=database(bang=((0, "A", 5),)))
        s = g["sense"]
        n = 2 * G3.ROWS                                     # the one measured column of first sites: X2
        self.assertEqual((s["differ"], s["lines_marked"], s["agree"]), (n, n, N - n))
        self.assertEqual(s["differences"][0], {"site": "SLICE_X2Y0", "position": "A6LUT", "address": 5, "the_description_has_it_inverted": False, "the_database_marks_its_line": True})
        self.assertEqual((g["cells"]["differ"], len(g["differs"])), (0, 1))
        self.assertIn("the sense", g["differs"][0])

    def test_a_cell_the_description_has_inverted_at_a_line_that_is_not_marked(self) -> None:
        t, d, b = described()
        t["luts"][0]["inverted"] = [7, 8]
        s = graded(table=t)["sense"]
        self.assertEqual((s["differ"], s["cells_the_description_has_inverted"], [x["address"] for x in s["differences"]]), (2, 2, [7, 8]))

    def test_inverted_and_marked_agree(self) -> None:
        t, d, b = described(["SLICE_X2Y0"])
        t["luts"][0]["inverted"] = [5]
        g = grade_s5.grade(database(bang=((0, "A", 5),)), t, d, b, the_rule(), G3.census())
        self.assertEqual((g["sense"]["differ"], g["sense"]["agree"], g["sense"]["lines_marked"], g["differs"]), (0, 256, 1, []))


class TheRule(unittest.TestCase):
    def test_it_gives_the_table_back_and_counts_as_the_table_does(self) -> None:
        r = graded()["rule"]
        self.assertEqual((r["luts"], r["cells"], r["the_rule_gives_the_table_s_place"], r["the_rule_gives_no_place"], r["agree"], r["differ"], r["differences"]), (N // 64, N, N, 0, N, 0, []))
        self.assertEqual(r["obeyed_as_the_rule_says_of_itself"], {"the_moves": True})

    def test_the_place_by_the_rule_is_the_device_s(self) -> None:
        place = grade_s5.by_rule(the_rule(), G3.census())
        for site, letter, a in (("SLICE_X1Y0", "A", 0), ("SLICE_X2Y3", "D", 63), ("SLICE_X5Y6", "C", 22), ("SLICE_X3Y7", "B", 41)):
            self.assertEqual(place(site, f"{letter}6LUT", a), truth(site, letter, a), (site, letter, a))

    def test_a_column_of_sites_the_rule_does_not_name(self) -> None:
        place = grade_s5.by_rule(the_rule(), G3.census())
        self.assertIsNone(place("SLICE_X7Y0", "A6LUT", 0))
        rule = the_rule()
        del rule["rule"]["the_column"]["3"]
        g = graded(rule=rule)
        r = g["rule"]
        self.assertEqual((r["the_rule_gives_no_place"], r["differ"], r["the_rule_gives_the_table_s_place"], g["cells"]["differ"]), (N // 4, N // 4, 3 * N // 4, 0))
        self.assertEqual(r["differences"][0]["the_rule"], "nothing")
        self.assertEqual(len(g["differs"]), 2)

    def test_a_part_that_says_two_things_gives_no_place(self) -> None:
        for part, key in (("the_half", "0 to 3"), ("the_word", "2"), ("the_position", "B6LUT"), ("the_frames_by_the_place_in_the_pair", "odd"), ("the_column", "5")):
            rule = the_rule()
            rule["rule"][part][key] = rule["rule"][part][key] * 2
            r = graded(rule=rule)["rule"]
            self.assertGreater(r["the_rule_gives_no_place"], 0, part)
            self.assertEqual(r["the_rule_gives_no_place"], r["differ"], part)

    def test_another_column_another_frame_another_word_another_half_word(self) -> None:
        for part, key, to, n in (("the_column", "2", [4], N // 4), ("the_frames_by_the_place_in_the_pair", "even", [4], N // 4),
                                 ("the_word", "1", [5], N // 4), ("the_position", "C6LUT", [[1, 16]], N // 4)):
            rule = the_rule()
            rule["rule"][part][key] = to
            g = graded(rule=rule)
            r = g["rule"]
            self.assertEqual((r["differ"], r["the_rule_gives_the_table_s_place"], r["the_rule_gives_no_place"]), (n, N - n, 0), part)
            self.assertEqual(len(g["differs"]), 2, part)

    def test_the_halves_the_other_way_round(self) -> None:
        rule = the_rule()
        h = rule["rule"]["the_half"]
        h["0 to 3"], h["4 to 7"] = h["4 to 7"], h["0 to 3"]
        r = graded(rule=rule)["rule"]
        self.assertEqual((r["differ"], r["the_rule_gives_the_table_s_place"]), (N, 0))

    def test_other_moves(self) -> None:
        rule = the_rule()
        m = rule["rule"]["the_moves"]
        m[0], m[1] = m[1], m[0]
        r = graded(rule=rule)["rule"]
        self.assertEqual((r["differ"], r["agree"]), (N // 32, N - N // 32))

    def test_a_frame_beyond_its_column_is_no_place(self) -> None:
        rule = the_rule()
        rule["rule"]["the_frames_by_the_place_in_the_pair"]["even"] = [10]
        r = graded(rule=rule)["rule"]
        self.assertEqual(r["the_rule_gives_no_place"], N // 4 // 2)   # the cells of the sites of even number whose move is to the third or fourth frame

    def test_the_rule_is_held_only_at_the_luts_of_the_table(self) -> None:
        t, d, b = described(["SLICE_X2Y5"])
        g = grade_s5.grade(database(), t, d, b, the_rule(), G3.census())
        self.assertEqual((g["rule"]["cells"], g["rule"]["agree"], g["cells"]["entries"]), (256, 256, 256))
        self.assertIn("section 24, point 2", g["rule"]["what"])
        self.assertIn("left to S6", g["not_compared"][0])


class ClosedBook(unittest.TestCase):
    def test_the_graders_are_the_only_programs_of_s5_that_name_the_database(self) -> None:
        for path in sorted((ROOT / "host").glob("s5_*.py")) + [ROOT / "host" / "check_word.py", ROOT / "host" / "located.py"]:
            text = path.read_text().lower()
            for word in ("prjxray", "segbits", "tilegrid", "grade_s5", "grade_s3", "grade_s2", "init["):
                self.assertNotIn(word, text, f"{path.name}: {word}")

    def test_no_program_but_a_grader_names_the_database_or_a_file_of_it(self) -> None:
        """Every program of the host and every source of the prober, of whatever stage — the lists of words above and
        in the tests of the other graders are each of the programs of one stage, and those of S4 and of block RAM were
        in none (review of 2804bf3). A grader is a file host/grade_*.py; the eight there are are the eight known (that of block RAM since
        2026-12-25, that of S5's rule at the sites not measured since 2026-12-28), so a ninth is seen here before it is passed over."""
        graders = sorted(p.name for p in (ROOT / "host").glob("grade_*.py"))
        self.assertEqual(graders, ["grade_bram.py", "grade_s1b1.py", "grade_s1b2.py", "grade_s1b3.py", "grade_s2.py", "grade_s3.py", "grade_s5.py", "grade_s5_rule.py"])
        looked = [p for p in sorted((ROOT / "host").glob("*.py")) + sorted((ROOT / "prober").glob("*.[ch]")) if p.name not in graders]
        self.assertGreater(len(looked), 130)
        self.assertTrue({"bram_chain.py", "bramb_chain.py", "bramb_predict.py", "bramw_chain.py", "bramw_judge.py", "bramw_predict.py", "bramw_states.py", "s4_3_chain.py", "s1a_run.py", "sm_core.c", "twin_hal.c"} <= {p.name for p in looked})
        for path in looked:
            text = path.read_text().lower()
            for word in ("prjxray", "segbits", "tilegrid", "baseaddr"):
                if (path.name, word) != ("check_word_formula.py", "prjxray"):     # no grader: it names the project for one formula of its tools, and no file of the database (docs/s6_plan.md, section 16; tests/test_check_word_formula.py holds that)
                    self.assertNotIn(word, text, f"{path.name}: {word}")

    def test_it_uses_nothing_of_the_judges_and_writes_nothing(self) -> None:
        text = (ROOT / "host" / "grade_s5.py").read_text()
        tree = ast.parse(text)
        imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imported - {"__future__", "itertools", "json", "re", "sys", "pathlib"}, {"grade_s2", "grade_s3", "s2_2_shares"},
                         "of the project's programs: the gradings before it and their reading of the census")
        for word in ("write_text", "write_bytes", "open(", "subprocess", ".bit", ".rpt", ".ll\"", "nets.json", "s5_6"):
            self.assertNotIn(word, text, word)

    def test_what_it_is_given_is_left_as_it_was(self) -> None:
        given = [*described(), the_rule(), G3.census()]
        kept = copy.deepcopy(given)
        grade_s5.grade(database(), *given)
        self.assertEqual(given, kept)


class TheCommand(unittest.TestCase):
    def run_it(self, db, table=None) -> tuple[int, dict]:
        import scratch_dirs
        d = Path(scratch_dirs.mkdtemp(prefix="smgrade5_"))
        t, design, build = described()
        for name, what in (("table.json", table or t), ("design.json", design), ("build.json", build), ("rule.json", the_rule()), ("census.json", G3.census())):
            (d / name).write_text(json.dumps(what))
        said = io.StringIO()
        with mock.patch.multiple(grade_s5, TABLE=d / "table.json", DESIGN=d / "design.json", BUILD=d / "build.json", RULE=d / "rule.json", CENSUS=d / "census.json"), \
                mock.patch.object(grade_s5.Database, "read", classmethod(lambda cls, root, device=None: db)), contextlib.redirect_stdout(said):
            rc = grade_s5.main(["grade_s5.py", str(d)])
        return rc, json.loads(said.getvalue())

    def test_it_ends_in_zero_where_nothing_differs_and_in_one_where_something_does(self) -> None:
        rc, g = self.run_it(database())
        self.assertEqual((rc, g["differs"], g["cells"]["agree"]), (0, [], N))
        rc, g = self.run_it(database(bang=((1, "D", 0),)))
        self.assertEqual((rc, len(g["differs"])), (1, 1))

    def test_it_reads_the_files_it_names(self) -> None:
        t, _, _ = described()
        t["luts"] = t["luts"][:8]
        rc, g = self.run_it(database(), table=t)
        self.assertEqual((rc, g["cells"]["entries"], g["rule"]["cells"]), (0, 512, 512))


class TheGradeThatIsStored(unittest.TestCase):
    """The grade stored with the evidence is what this grader says of the stored descriptions. Held only where the
    database lies beside the repository: it is no part of it."""

    STORED = ROOT / "evidence" / "s5_grade_2026-12-21" / "grade.json"

    def test_it_is_what_the_grader_says(self) -> None:
        if not (grade_s5.DEFAULT_DB / "xc7z010" / "tilegrid.json").is_file():
            self.skipTest("no checkout of the database beside the repository")
        load = lambda p: json.loads(Path(p).read_text())    # noqa: E731
        g = grade_s5.grade(grade_s5.Database.read(grade_s5.DEFAULT_DB), load(grade_s5.TABLE), load(grade_s5.DESIGN), load(grade_s5.BUILD), load(grade_s5.RULE), load(grade_s5.CENSUS))
        self.assertEqual(json.loads(json.dumps(g)), load(self.STORED))

    def test_what_the_stored_grade_says(self) -> None:
        g = json.loads(self.STORED.read_text())
        self.assertEqual(sorted(g["database_files"]), ["segbits_clbll_l.db", "segbits_clbll_r.db", "segbits_clblm_l.db", "segbits_clblm_r.db", "xc7z010/tilegrid.json"])
        self.assertTrue(all(len(v) == 64 for v in g["database_files"].values()))
        c = g["cells"]
        self.assertEqual((c["entries"], c["luts"], c["sites"], c["agree"], c["differ"], c["luts_compared"]["every place agrees"]), (32768, 512, 128, 32768, 0, 512))
        self.assertEqual(set(c["entries_that_would_agree_under_another_reading_of_the_database"].values()), {0})
        self.assertEqual({k: v["cells"] for k, v in c["by_type_of_tile_and_site"].items()},
                         {"CLBLL_L.SLICEL_X0": 4096, "CLBLL_L.SLICEL_X1": 4096, "CLBLL_R.SLICEL_X0": 4608, "CLBLL_R.SLICEL_X1": 4608, "CLBLM_L.SLICEL_X1": 7168, "CLBLM_R.SLICEL_X1": 8192})
        self.assertTrue(all(v["cells"] == v["agree"] for v in c["by_type_of_tile_and_site"].values()))
        self.assertEqual((g["sense"]["compared"], g["sense"]["agree"], g["sense"]["lines_marked"]), (32768, 32768, 0))
        self.assertEqual((g["rule"]["cells"], g["rule"]["the_rule_gives_the_table_s_place"], g["rule"]["agree"]), (32768, 32768, 32768))
        self.assertEqual((g["differs"], len(g["agrees"]), g["names_that_do_not_fit_the_build"], g["the_address"]["in_the_order_of_the_address"]), ([], 4, [], True))


if __name__ == "__main__":
    unittest.main()
