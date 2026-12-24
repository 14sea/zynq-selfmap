"""The grader of S3 (host/grade_s3.py; docs/s3_plan.md, section 53). The database here is made up by the test, and so
is the device: the comparison has to say "agrees" and "differs" correctly whatever the database holds.

The made-up device: two halves of four rows; a frame of nine words, one word more after row 1 of a half; six columns
of frames a half, four of them twelve frames wide. A tile holds two sites, numbered X and X + 1, in one column of
frames: tiles of type CLBM (a SLICEM and a SLICEL) at X0, X4 and X6, of type CLBL (two SLICEL) at X2. The initial
value of a flip-flop lies in frame 7 of the column's twelve; a site's LUT content in the frames 8 to 11. The first
site of a tile has its positions at the bits FIRST_SITE of the tile's two words, the second at those bits plus one.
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
import grade_s3  # noqa: E402

ROWS, AFTER, WIDE, FF = 4, 1, 12, 7
WIDTHS = [6, WIDE, WIDE, 6, WIDE, WIDE]                # the columns of frames of a half, by their number
COLUMN = {0: 1, 2: 2, 4: 4, 6: 5}                      # the tile whose first site is numbered X: its column of frames
TYPE = {0: "CLBM_L", 2: "CLBL_L", 4: "CLBM_R", 6: "CLBM_L"}
FIRST_SITE = {"AFF": 0, "A5FF": 2, "B5FF": 4, "BFF": 6, "CFF": 32, "C5FF": 34, "D5FF": 36, "DFF": 38}
POSITIONS = ["AFF", "BFF", "CFF", "DFF", "A5FF", "B5FF", "C5FF", "D5FF"]
PRIMITIVES = ["FDRE", "FDSE", "FDCE", "FDPE"]
MEASURED_X = (0, 1, 4, 5)                              # the columns of sites the made-up S3.4 probed
S2_5_MEASURED = [f"SLICE_X0Y{y}" for y in range(2 * ROWS)]


def far(y: int, column: int, minor: int) -> int:
    return (0 if y >= ROWS else 0x400000) | column << 7 | minor


def first_word(y: int) -> int:
    r = y % ROWS
    return 2 * r + (1 if r > AFTER else 0)


def kind(x: int) -> str:
    return "SLICEM" if x % 2 == 0 and TYPE[x].startswith("CLBM") else "SLICEL"


def bit_of(x: int, pos: str) -> int:
    return FIRST_SITE[pos] + x % 2


def truth(site: str, pos: str) -> tuple[int, int, int]:
    """Where the made-up device has that flip-flop's initial value: written here on its own, not taken from the grader."""
    x, y = grade_s3.xy(site)
    b = bit_of(x, pos)
    return far(y, COLUMN[x - x % 2], FF), first_word(y) + b // 32, b % 32


def sites(xs=tuple(range(8))) -> list[str]:
    return [f"SLICE_X{x}Y{y}" for x in xs for y in range(2 * ROWS)]


def census() -> dict:
    entries, rows = [], []
    for half, y in (("top", ROWS), ("bottom", 0)):
        for column, wide in enumerate(WIDTHS):
            entries += [{"far": f"{far(y, column, m):#010x}", "block_type": 0, "half": half, "row": 0, "column": column} for m in range(wide)]
        rows.append({"last": entries[-1]["far"], "ended_by": "the register stood still"})
    return {"entries": entries, "rows": rows}


def lines(ttype: str, name: str = "ZINI") -> str:
    first = "SLICEM" if ttype.startswith("CLBM") else "SLICEL"
    out = []
    for i, k in ((0, first), (1, "SLICEL")):
        out += [f"{ttype}.{k}_X{i}.{pos}.{name} {FF:02d}_{FIRST_SITE[pos] + i:02d}" for pos in POSITIONS]
        out += [f"{ttype}.{k}_X{i}.{pos}.ZRST {FF - 1:02d}_{FIRST_SITE[pos] + i:02d}" for pos in POSITIONS]
    if first == "SLICEM":
        out += [f"{ttype}.SLICEM_X0.{l}LUT.INIT[{a:02d}] {8 + a % 4:02d}_{16 * n + a // 4:02d}" for n, l in enumerate("ABCD") for a in range(64)]
    return "\n".join(out) + "\n"


def database(types=("CLBM_L", "CLBL_L", "CLBM_R"), without: tuple[str, ...] = (), name: str = "ZINI") -> grade_s3.Database:
    tiles = {}
    for x, ttype in TYPE.items():
        if ttype not in types:
            continue
        for y in range(2 * ROWS):
            two = {s: kind(xx) for xx in (x, x + 1) if (s := f"SLICE_X{xx}Y{y}") not in without}
            tiles[f"{ttype}_X{x}Y{y}"] = {"bits": {"CLB_IO_CLK": {"baseaddr": f"0x{far(y, COLUMN[x], 0):08X}", "frames": WIDE, "offset": first_word(y), "words": 2}},
                                         "sites": two, "type": ttype}
    tiles["INT_X9Y9"] = {"bits": {}, "sites": {}, "type": "INT"}
    return grade_s3.Database(tiles, {t: lines(t, name) for t in sorted(set(TYPE.values())) if t in types})


def address(p: tuple[int, int, int]) -> dict:
    return {"far": f"{p[0]:#010x}", "word": p[1], "bit": p[2]}


def s3_4(names: list[str] | None = None) -> tuple[dict, dict]:
    """A map of the made-up S3.4 and its build's record: every site of the columns measured."""
    names = names or sites(MEASURED_X)
    entries, probes = [], {}
    for s, n in enumerate(names):
        x, _ = grade_s3.xy(n)
        for k, pos in enumerate(POSITIONS):
            cell = f"at[{s}].probe[{k}]"
            init = (s + k) % 2
            probes[cell] = {"site": n, "bel": pos, "primitive": PRIMITIVES[s % 4], "init": init}
            entries.append({"probe": 8 * s + k, "site": s, "name": n, "kind_of_site": kind(x), "primitive": PRIMITIVES[s % 4], "cell": cell,
                            "position": pos, "initial_value": init, **address(truth(n, pos)), "inverted": True, "as_loaded": 1 - init})
    return {"entries": entries}, {"probes": probes}


def s3_3(site: str = "SLICE_X0Y5") -> tuple[dict, dict]:
    entries, probes = [], {}
    for k, pos in enumerate(POSITIONS):
        probes[f"regs/probe{k}"] = {"site": site, "bel": pos, "primitive": "FDRE", "init": k % 2}
        entries.append({"probe": k, "cell": f"regs/probe{k}", "position": pos, "initial_value": k % 2, **address(truth(site, pos)),
                        "inverted": True, "as_loaded": 1 - k % 2})
    return {"site": {"name": site}, "entries": entries}, {"probes": probes}


def the_rule(names: list[str] | None = None) -> dict:
    names = names or sites(MEASURED_X)
    return {"sites": [{"site": s, "name": n} for s, n in enumerate(names)],
            "obeyed_by_every_site_measured": {"the_slice": True, "the_sense": True, "the_half": True, "the_column": True, "the_word": True},
            "the_slice": {"positions": {k: [{"position": p, "frame_above_the_lowest": 0, "word_of_the_site_s": (FIRST_SITE[p] + i) // 32,
                                             "bit": (FIRST_SITE[p] + i) % 32} for p in POSITIONS] for k, i in (("SLICEM", 0), ("SLICEL", 1))}},
            "the_half": {"rows": {f"0 to {ROWS - 1}": ["bottom"], f"{ROWS} to {2 * ROWS - 1}": ["top"]}},
            "the_word": {"the_one_word_more_after_row": {"SLICEM": [AFTER], "SLICEL": [AFTER]}},
            "the_column": {"frame_of_its_column": {"SLICEM": FF, "SLICEL": FF}, "frames_of_the_column": {"SLICEM": WIDE, "SLICEL": WIDE},
                           "measured": {str(x): COLUMN[x - x % 2] for x in MEASURED_X}},
            "beside_the_lut_ram": {"frames_from_the_lowest_of_the_lut_ram": [-1]}}


def graded(db=None, three=None, four=None, rule=None, s2_5=None) -> dict:
    three = three or s3_3()
    four = four or s3_4()
    return grade_s3.grade(db or database(), three[0], three[1], four[0], four[1], rule or the_rule(), s2_5 or {"measured_at": S2_5_MEASURED}, census())


class WhereEverythingIsAsTheDatabaseHasIt(unittest.TestCase):
    def test_without_tiles_of_two_slicel_nothing_differs(self) -> None:
        g = graded(database(types=("CLBM_L", "CLBM_R")))
        self.assertEqual(g["differs"], [])
        self.assertEqual((g["s3_4"]["entries"], g["s3_4"]["agree"], g["s3_4"]["sites"]), (32 * 8, 32 * 8, 32))
        self.assertEqual(g["s3_4"]["sites_compared"], {"sites": 32, "every place agrees": 32, "the same places in another order": 0,
                                                       "the places of the tile's other site": 0, "neither": 0})
        self.assertEqual((g["s3_3"]["entries"], g["s3_3"]["agree"]), (8, 8))
        self.assertEqual((g["sense"]["compared"], g["sense"]["agree"], g["sense"]["the_lines_named"]), (264, 264, {"ZINI": 264}))
        self.assertEqual(g["sense"]["listed_not_graded"]["inverted"], 264)
        r = g["rule"]
        self.assertEqual(r["sites_of_these_kinds_in_the_database"], {"SLICEM": 24, "SLICEL": 24})
        for part in ("the_half", "the_word", "the_frame_of_its_column"):
            self.assertEqual((r[part]["sites"], r[part]["agree"]), (48, 48), part)
        self.assertEqual((r["the_column"]["where_the_rule_names_a_column"]["sites"], r["the_column"]["where_the_rule_names_a_column"]["agree"]), (32, 32))
        self.assertEqual((r["beside_the_lut_ram"]["sites"], r["beside_the_lut_ram"]["agree"]), (8, 8))
        n = r["sites_not_measured"]
        self.assertEqual((n["sites"], n["in_a_column_of_sites_that_was_measured"]["sites"], n["in_a_column_of_sites_not_measured"]["sites"],
                          n["in_a_column_of_sites_not_measured"]["sites_at_which_each_of_those_agrees"]), (16, 0, 16, 16))
        self.assertEqual(len(g["not_compared"]), 5)

    def test_the_sites_not_measured_in_a_measured_column(self) -> None:
        four = s3_4(sites((0, 1))[:3] + sites((4, 5)))
        g = graded(database(types=("CLBM_L", "CLBM_R")), four=four, rule=the_rule(sites((0, 1))[:3] + sites((4, 5))))
        n = g["rule"]["sites_not_measured"]["in_a_column_of_sites_that_was_measured"]
        self.assertEqual((n["sites"], n["flip_flops_compared"], n["agree"], n["differ"]), (13, 13 * 8, 13 * 8, 0))
        self.assertEqual(g["differs"], [])
        rule = the_rule(sites((0, 1))[:3] + sites((4, 5)))
        rule["the_slice"]["positions"]["SLICEL"][0]["bit"] += 2
        n = graded(database(types=("CLBM_L", "CLBM_R")), four=four, rule=rule)["rule"]["sites_not_measured"]["in_a_column_of_sites_that_was_measured"]
        self.assertEqual((n["agree"], n["differ"], n["differences"][0]["position"]), (13 * 8 - 8, 8, "AFF"), "the eight of X1 not measured")

    def test_a_tile_of_two_slicel_is_where_the_rule_said_more_than_it_measured(self) -> None:
        """The rule speaks of every SLICEL site from those beside a SLICEM site; a tile of two has its first at the
        SLICEM's bits. That is a difference of the rule, counted apart, and nothing else differs."""
        g = graded()
        fit = g["rule"]["the_slice"]
        self.assertEqual((fit["CLBL_L.SLICEL_X0"]["positions_that_agree"], fit["CLBL_L.SLICEL_X1"]["positions_that_agree"]), (0, 8))
        self.assertEqual(fit["CLBL_L.SLICEL_X0"]["where_it_differs"]["AFF"], {"the_rule": [FF, 0, 1], "the_database": [FF, 0, 0]})
        self.assertEqual(len(g["differs"]), 2, g["differs"])
        self.assertIn("CLBL_L.SLICEL_X0", g["differs"][0])
        by = g["rule"]["sites_not_measured"]["in_a_column_of_sites_not_measured"]["by_type_of_tile_and_site"]
        self.assertEqual(by["CLBL_L.SLICEL_X0"]["the_slice"], 0)
        self.assertEqual(by["CLBL_L.SLICEL_X1"]["the_slice"], 8)

    def test_read_another_way_nothing_would_agree(self) -> None:
        self.assertEqual(set(graded()["s3_4"]["entries_that_would_agree_under_another_reading_of_the_database"].values()), {0})


class TheFlipFlops(unittest.TestCase):
    def test_one_entry_elsewhere_is_one_difference_and_is_shown(self) -> None:
        four = s3_4()
        four[0]["entries"][9].update(address((0, 0, 0)))
        r = graded(four=four)["s3_4"]
        self.assertEqual((r["agree"], r["differ"]), (32 * 8 - 1, 1))
        self.assertEqual(r["differences"][0]["probe"], 9)
        self.assertEqual(r["sites_compared"]["neither"], 1)
        self.assertEqual(sum(v["entries"] - v["agree"] for v in r["by_kind"].values()), 1)

    def test_two_positions_changed_about_are_the_same_places_in_another_order(self) -> None:
        four = s3_4()
        a, b = four[0]["entries"][0], four[0]["entries"][1]
        pa, pb = {k: a[k] for k in ("far", "word", "bit")}, {k: b[k] for k in ("far", "word", "bit")}
        a.update(pb)
        b.update(pa)
        r = graded(four=four)["s3_4"]
        self.assertEqual((r["differ"], r["sites_compared"]["the same places in another order"]), (2, 1))

    def test_a_site_at_the_places_of_the_tile_s_other_site(self) -> None:
        four = s3_4()
        for e in four[0]["entries"][:8]:
            e.update(address(truth("SLICE_X1Y0", e["position"])))
        r = graded(four=four)["s3_4"]
        self.assertEqual((r["differ"], r["sites_compared"]["the places of the tile's other site"]), (8, 1))

    def test_bits_counted_from_the_other_end_are_not_taken_as_agreement(self) -> None:
        four = s3_4()
        for e in four[0]["entries"]:
            e["bit"] = 31 - e["bit"]
        r = graded(four=four)["s3_4"]
        self.assertEqual(r["agree"], 0)
        self.assertEqual(r["entries_that_would_agree_under_another_reading_of_the_database"]["the bits of a word counted from the other end"], 32 * 8)
        self.assertTrue(any("S3.4" in d for d in graded(four=four)["differs"]))

    def test_a_site_the_database_does_not_have(self) -> None:
        g = graded(database(without=("SLICE_X0Y3", "SLICE_X1Y3")))
        self.assertEqual(g["s3_4"]["sites_the_database_does_not_have"], ["SLICE_X0Y3", "SLICE_X1Y3"])
        self.assertEqual(g["s3_4"]["entries_the_database_has_no_line_for"], 16)
        self.assertEqual(g["sense"]["not_compared"], 16)
        self.assertEqual(g["rule"]["measured_sites_the_database_does_not_have"], ["SLICE_X0Y3", "SLICE_X1Y3"])

    def test_a_name_in_the_map_that_is_not_the_build_s(self) -> None:
        four = s3_4()
        four[0]["entries"][3]["name"] = "SLICE_X4Y0"
        g = graded(four=four)
        self.assertEqual(len(g["names_that_do_not_fit_the_build"]), 1)
        self.assertTrue(any("otherwise than its build's record" in d for d in g["differs"]))
        self.assertEqual(g["s3_4"]["differ"], 0, "the flip-flop is graded where the build placed it")
        three = s3_3()
        three[1]["probes"]["regs/probe2"]["bel"] = "DFF"
        self.assertTrue(graded(three=three)["names_that_do_not_fit_the_build"])

    def test_s3_3_is_graded_by_itself(self) -> None:
        three = s3_3()
        three[0]["entries"][0].update(address((0, 0, 0)))
        g = graded(three=three)
        self.assertEqual((g["s3_3"]["differ"], g["s3_4"]["differ"]), (1, 0))


class TheSense(unittest.TestCase):
    def test_a_place_that_reads_its_initial_value_as_loaded(self) -> None:
        four = s3_4()
        four[0]["entries"][5]["as_loaded"] = four[0]["entries"][5]["initial_value"]
        r = graded(four=four)["sense"]
        self.assertEqual((r["agree"], r["differ"], r["differences"][0]["probe"]), (263, 1, 5))

    def test_lines_named_otherwise_are_not_compared(self) -> None:
        g = graded(database(name="INIT"))
        self.assertEqual((g["sense"]["compared"], g["sense"]["not_compared"]), (0, 264))
        self.assertEqual(g["s3_4"]["agree"], 0)
        self.assertTrue(any(d.startswith("the sense as loaded") for d in g["differs"]))

    def test_a_line_marked_with_the_database_s_bang_is_not_an_initial_value(self) -> None:
        db = grade_s3.Database({}, {"CLBM_L": "CLBM_L.SLICEM_X0.AFF.ZINI !07_00\nCLBM_L.SLICEM_X0.BFF.ZINI 07_06\nCLBM_L.SLICEM_X0.CFF.ZINI 07_32 07_33\n"})
        self.assertEqual(db.initial("CLBM_L", "SLICEM_X0"), {"BFF": (7, 6, "SLICEM_X0.BFF.ZINI")})


class TheRule(unittest.TestCase):
    def test_a_position_that_is_not_the_database_s(self) -> None:
        rule = the_rule()
        rule["the_slice"]["positions"]["SLICEM"][2]["bit"] += 2
        g = graded(database(types=("CLBM_L", "CLBM_R")), rule=rule)
        fit = g["rule"]["the_slice"]["CLBM_L.SLICEM_X0"]
        self.assertEqual((fit["positions_that_agree"], list(fit["where_it_differs"])), (7, ["CFF"]))
        self.assertTrue(any("slice of SLICEM" in d for d in g["differs"]))

    def test_the_halves_the_other_way_round(self) -> None:
        rule = the_rule()
        rule["the_half"]["rows"] = {f"0 to {ROWS - 1}": ["top"], f"{ROWS} to {2 * ROWS - 1}": ["bottom"]}
        r = graded(rule=rule)["rule"]
        self.assertEqual((r["the_half"]["agree"], r["the_half"]["differ"]), (0, 64))
        self.assertEqual(r["sites_not_measured"]["in_a_column_of_sites_not_measured"]["by_type_of_tile_and_site"]["CLBM_L.SLICEM_X0"]["the_half"], 0)

    def test_columns_of_another_width(self) -> None:
        rule = the_rule()
        rule["the_column"]["frames_of_the_column"]["SLICEL"] = WIDE + 1
        r = graded(rule=rule)["rule"]
        self.assertEqual(r["the_frame_of_its_column"]["differ"], 40)

    def test_the_one_word_more_after_another_row(self) -> None:
        rule = the_rule()
        rule["the_word"]["the_one_word_more_after_row"]["SLICEL"] = [AFTER + 1]
        r = graded(rule=rule)["rule"]
        self.assertEqual(r["the_word"]["differ"], 2 * 5, "row 2 of a half, at the five columns of SLICEL sites")

    def test_another_frame_of_the_column(self) -> None:
        rule = the_rule()
        rule["the_column"]["frame_of_its_column"]["SLICEM"] = FF + 1
        r = graded(database(types=("CLBM_L", "CLBM_R")), rule=rule)["rule"]
        self.assertEqual(r["the_frame_of_its_column"]["differ"], 24)
        self.assertEqual(r["the_slice"]["CLBM_L.SLICEM_X0"]["positions_that_agree"], 0)

    def test_a_column_that_is_not_the_database_s(self) -> None:
        rule = the_rule()
        rule["the_column"]["measured"]["4"] = 5
        r = graded(rule=rule)["rule"]
        self.assertEqual(r["the_column"]["where_the_rule_names_a_column"]["differ"], 8)
        self.assertEqual(r["the_column"]["columns_of_sites"]["4"]["the_database"], [4])

    def test_a_column_of_sites_not_measured_is_listed_and_not_held(self) -> None:
        table = graded()["rule"]["the_column"]["columns_of_sites"]
        self.assertEqual({x: (c["measured"], c["the_rule"], c["the_database"]) for x, c in table.items()},
                         {"0": (True, 1, [1]), "1": (True, 1, [1]), "2": (False, None, [2]), "3": (False, None, [2]),
                          "4": (True, 4, [4]), "5": (True, 4, [4]), "6": (False, None, [5]), "7": (False, None, [5])})

    def test_beside_the_lut_ram_another_gap(self) -> None:
        rule = the_rule()
        rule["beside_the_lut_ram"]["frames_from_the_lowest_of_the_lut_ram"] = [-2]
        r = graded(rule=rule)["rule"]
        self.assertEqual((r["beside_the_lut_ram"]["sites"], r["beside_the_lut_ram"]["differ"]), (8, 8))

    def test_beside_the_lut_ram_only_where_both_measured(self) -> None:
        r = graded(s2_5={"measured_at": S2_5_MEASURED + ["SLICE_X6Y0"]})["rule"]
        self.assertEqual(r["beside_the_lut_ram"]["sites"], 8)

    def test_a_measured_site_the_database_does_not_have(self) -> None:
        names = sites(MEASURED_X) + ["SLICE_X40Y0"]
        r = graded(rule=the_rule(names))["rule"]
        self.assertEqual(r["measured_sites_the_database_does_not_have"], ["SLICE_X40Y0"])


class ClosedBook(unittest.TestCase):
    def test_the_grader_is_the_only_program_of_s3_that_names_the_database(self) -> None:
        for path in sorted((ROOT / "host").glob("s3_*.py")) + sorted((ROOT / "prober").glob("*.[ch]")):
            text = path.read_text().lower()
            for word in ("prjxray", "segbits", "tilegrid", "grade_s3", "grade_s2", "zini"):
                self.assertNotIn(word, text, f"{path.name}: {word}")

    def test_it_uses_nothing_of_the_judges_and_writes_nothing(self) -> None:
        text = (ROOT / "host" / "grade_s3.py").read_text()
        tree = ast.parse(text)
        imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imported - {"__future__", "hashlib", "json", "re", "sys", "pathlib"}, {"grade_s2", "s2_2_shares"},
                         "of the project's programs: S2's grading and its reading of the census")
        for word in ("write_text", "write_bytes", "open(", "subprocess", ".bit", ".rpt", ".ll\""):
            self.assertNotIn(word, text, word)

    def test_what_it_is_given_is_left_as_it_was(self) -> None:
        three, four = s3_3(), s3_4()
        given = [three[0], three[1], four[0], four[1], the_rule(), {"measured_at": S2_5_MEASURED}]
        kept = copy.deepcopy(given)
        grade_s3.grade(database(), *given, census())
        self.assertEqual(given, kept)


class TheCommand(unittest.TestCase):
    def run_it(self, db) -> tuple[int, dict]:
        import scratch_dirs
        d = Path(scratch_dirs.mkdtemp(prefix="smgrade3_"))
        three, four = s3_3(), s3_4()
        for name, what in (("s33.json", three[0]), ("s3a.json", three[1]), ("s34.json", four[0]), ("s3b.json", four[1]), ("rule.json", the_rule()),
                           ("s25.json", {"measured_at": S2_5_MEASURED}), ("census.json", census())):
            (d / name).write_text(json.dumps(what))
        said = io.StringIO()
        with mock.patch.multiple(grade_s3, S3_3=d / "s33.json", S3A=d / "s3a.json", S3_4=d / "s34.json", S3B=d / "s3b.json", RULE=d / "rule.json",
                                 S2_5_RULE=d / "s25.json", CENSUS=d / "census.json"), \
                mock.patch.object(grade_s3.Database, "read", classmethod(lambda cls, root, device=None: db)), contextlib.redirect_stdout(said):
            rc = grade_s3.main(["grade_s3.py", str(d)])
        return rc, json.loads(said.getvalue())

    def test_it_ends_in_zero_where_nothing_differs_and_in_one_where_something_does(self) -> None:
        rc, g = self.run_it(database(types=("CLBM_L", "CLBM_R")))
        self.assertEqual((rc, g["differs"]), (0, []))
        rc, g = self.run_it(database())
        self.assertEqual((rc, len(g["differs"])), (1, 2))


class TheGradeThatIsStored(unittest.TestCase):
    """The grade stored with the evidence is what this grader says of the stored descriptions. Held only where the
    database lies beside the repository: it is no part of it."""

    STORED = ROOT / "evidence" / "s3_grade_2026-12-04" / "grade.json"

    def test_it_is_what_the_grader_says(self) -> None:
        if not (grade_s3.DEFAULT_DB / grade_s3.DEVICE / "tilegrid.json").is_file():
            self.skipTest("no checkout of the database beside the repository")
        load = lambda p: json.loads(Path(p).read_text())    # noqa: E731
        g = grade_s3.grade(grade_s3.Database.read(grade_s3.DEFAULT_DB), load(grade_s3.S3_3), load(grade_s3.S3A), load(grade_s3.S3_4), load(grade_s3.S3B),
                           load(grade_s3.RULE), load(grade_s3.S2_5_RULE), load(grade_s3.CENSUS))
        self.assertEqual(json.loads(json.dumps(g)), load(self.STORED))

    def test_what_the_stored_grade_says(self) -> None:
        g = json.loads(self.STORED.read_text())
        self.assertEqual(sorted(g["database_files"]), ["segbits_clbll_l.db", "segbits_clbll_r.db", "segbits_clblm_l.db", "segbits_clblm_r.db",
                                                       "xc7z010/tilegrid.json"])
        self.assertTrue(all(len(v) == 64 for v in g["database_files"].values()))
        self.assertEqual((g["s3_4"]["entries"], g["s3_4"]["agree"], g["s3_3"]["entries"], g["s3_3"]["agree"]), (1776, 1776, 8, 8))
        self.assertEqual((g["sense"]["compared"], g["sense"]["agree"]), (1784, 1784))
        self.assertEqual(g["names_that_do_not_fit_the_build"], [])
        self.assertEqual(len(g["differs"]), 3)
        self.assertEqual(sorted(k for k, v in g["rule"]["the_slice"].items() if v["positions_that_agree"] != 8), ["CLBLL_L.SLICEL_X0", "CLBLL_R.SLICEL_X0"])
        n = g["rule"]["sites_not_measured"]
        self.assertEqual((n["in_a_column_of_sites_that_was_measured"]["flip_flops_compared"], n["in_a_column_of_sites_that_was_measured"]["differ"]), (15824, 0))
        self.assertEqual(n["in_a_column_of_sites_not_measured"]["sites"] - n["in_a_column_of_sites_not_measured"]["sites_at_which_each_of_those_agrees"], 700)


if __name__ == "__main__":
    unittest.main()
