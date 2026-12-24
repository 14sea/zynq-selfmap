"""The count of what is located (host/located.py; docs/s5_plan.md, sections 23 and 24): on made-up descriptions, and on
the stored ones. It is a count and no grade, and it reads no database."""
from __future__ import annotations

import ast
import contextlib
import copy
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import located  # noqa: E402


def census(n0: int = 6, n1: int = 3, n2: int = 2) -> dict:
    return {"entries": [{"far": f"{0x100 * t + k:#010x}", "block_type": t} for t, n in ((0, n0), (1, n1), (2, n2)) for k in range(n)]}


def ram(site: str, far: int, cells: int = 4, sites: bool = False) -> dict:
    doc: dict = {"label": "closed-book", "entries": [{"address": f"{far:#010x}/{2}/{b}"} for b in range(cells)]}
    if sites:
        doc["sites"] = [{"site": 0, "name": site}]
    else:
        doc["as_the_build_placed_them"] = {"site": site}
    return doc


def ffs(names: list[str], far: int, one_site: bool = False) -> dict:
    entries = [{"far": f"{far:#010x}", "word": 7 + i, "bit": b, **({} if one_site else {"name": n})} for i, n in enumerate(names) for b in range(2)]
    return {"label": "closed-book in its programs", "entries": entries, **({"site": {"name": names[0]}} if one_site else {})}


def luts(names: list[str], far: int) -> dict:
    return {"label": "half-open", "luts": [{"site": n, "places": [[f"{far:#010x}", 20 + i, b] for b in range(3)]} for i, n in enumerate(names)]}


def docs() -> list[dict]:
    return [ram("SLICE_X2Y1", 0x000), ram("SLICE_X2Y0", 0x001, sites=True), ram("SLICE_X4Y9", 0x002), ffs(["SLICE_X2Y1"], 0x003, one_site=True),
            ffs(["SLICE_X2Y1", "SLICE_X3Y1", "SLICE_X9Y1"], 0x004), luts(["SLICE_X3Y0", "SLICE_X5Y5"], 0x005)]


def rules() -> list[dict]:
    return [{"the_column": {"says": "words", "measured": {"2": ["1"]}}}, {"the_column": {"measured": {"2": 1, "3": 1}}}, {"rule": {"the_column": {"3": [1], "5": [2], "7": [2]}}}]


class TheCount(unittest.TestCase):
    def test_every_place_once_over_the_frames_of_block_types_0_and_1(self) -> None:
        d = located.located(census(), docs(), rules())
        self.assertEqual(d["over"], {"block_types": [0, 1], "frames": 9, "words_a_frame": 101, "bits": 9 * 101 * 32})
        m = d["located_by_measurement"]
        self.assertEqual([(r["places"], r["counted_here"], r["already_counted_or_twice_in_it"]) for r in m["by_description"]],
                         [(4, 4, 0), (4, 4, 0), (4, 4, 0), (2, 2, 0), (6, 6, 0), (6, 6, 0)])
        self.assertEqual((m["bits"], m["of_a_million"]), (26, round(1e6 * 26 / (9 * 101 * 32))))
        self.assertEqual([r["label"] for r in m["by_description"]], ["closed-book"] * 3 + ["closed-book in its programs"] * 2 + ["half-open"])
        self.assertEqual([r["what"] for r in m["by_description"]], [w for w, _, _ in located.MEASURED])

    def test_a_place_two_descriptions_have_is_counted_in_the_first(self) -> None:
        many = docs()
        many[1] = ram("SLICE_X2Y0", 0x000, sites=True)       # the very places of the first
        many[4]["entries"][0] = dict(many[3]["entries"][1], name="SLICE_X2Y1")
        m = located.located(census(), many, rules())["located_by_measurement"]
        self.assertEqual([(r["counted_here"], r["already_counted_or_twice_in_it"]) for r in m["by_description"]], [(4, 0), (0, 4), (4, 0), (2, 0), (5, 1), (6, 0)])
        self.assertEqual(m["bits"], 21)

    def test_a_place_twice_in_one_description_is_one_bit(self) -> None:
        many = docs()
        many[5]["luts"][1]["places"][2] = many[5]["luts"][1]["places"][0]
        m = located.located(census(), many, rules())["located_by_measurement"]
        self.assertEqual((m["by_description"][5]["counted_here"], m["by_description"][5]["already_counted_or_twice_in_it"], m["bits"]), (5, 1, 25))

    def test_a_place_is_a_frame_a_word_and_a_bit(self) -> None:
        self.assertEqual(located.places_of(ram("SLICE_X0Y0", 0x00401222, 2), "address"), [(0x00401222, 2, 0), (0x00401222, 2, 1)])
        self.assertEqual(located.places_of(ffs(["SLICE_X0Y0"], 0x1f), "far"), [(0x1f, 7, 0), (0x1f, 7, 1)])
        self.assertEqual(located.places_of(luts(["a", "b"], 0x2a), "luts"), [(0x2a, 20, 0), (0x2a, 20, 1), (0x2a, 20, 2), (0x2a, 21, 0), (0x2a, 21, 1), (0x2a, 21, 2)])
        same = [{"label": None, "entries": [{"address": "0x00000005/1/1"}], "as_the_build_placed_them": {"site": "SLICE_X2Y1"}}, {"label": None, "entries": [{"address": "0x00000005/1/2"}], "sites": []},
                {"label": None, "entries": [{"address": "0x00000006/1/1"}], "as_the_build_placed_them": {"site": "SLICE_X2Y1"}}, ffs(["SLICE_X2Y1"], 5, one_site=True), {"entries": []}, {"luts": []}]
        same[3]["entries"] = [{"far": "0x00000005", "word": 2, "bit": 1}]
        self.assertEqual(located.located(census(), same, rules())["located_by_measurement"]["bits"], 4, "another frame, another word or another bit is another place")

    def test_what_a_rule_says_and_was_not_measured(self) -> None:
        s = located.located(census(), docs(), rules())["said_by_a_rule_and_not_measured"]
        self.assertEqual([(r["columns_of_sites_the_rule_was_measured_in"], r["sites_in_them"], r["of_those_measured"], r["bits_a_site"], r["places_said_and_not_measured"]) for r in s["by_rule"]],
                         [(1, 100, 2, 256, 98 * 256),        # X2: the sites of the first two descriptions
                          (2, 200, 2, 8, 198 * 8),           # X2 and X3: the site at X9 was measured outside the rule's columns
                          (3, 300, 2, 256, 298 * 256)])
        self.assertEqual((s["places"], s["of_a_million"]), (98 * 256 + 198 * 8 + 298 * 256, round(1e6 * (98 * 256 + 198 * 8 + 298 * 256) / (9 * 101 * 32))))
        self.assertEqual([r["what"] for r in s["by_rule"]], [w for w, _, _, _ in located.RULES])

    def test_a_site_two_descriptions_measured_is_one_site(self) -> None:
        many = docs()
        many[1] = ram("SLICE_X2Y1", 0x001, sites=True)
        s = located.located(census(), many, rules())["said_by_a_rule_and_not_measured"]
        self.assertEqual((s["by_rule"][0]["of_those_measured"], s["by_rule"][0]["places_said_and_not_measured"]), (1, 99 * 256))

    def test_the_columns_a_rule_was_measured_in(self) -> None:
        self.assertEqual([located.columns_of(r) for r in rules()], [{2}, {2, 3}, {3, 5, 7}])
        self.assertEqual(located.columns_of({"the_column": {}}), set())

    def test_the_sites_a_description_measured(self) -> None:
        self.assertEqual([sorted(located.sites_of(d)) for d in docs()],
                         [["SLICE_X2Y1"], ["SLICE_X2Y0"], ["SLICE_X4Y9"], ["SLICE_X2Y1"], ["SLICE_X2Y1", "SLICE_X3Y1", "SLICE_X9Y1"], ["SLICE_X3Y0", "SLICE_X5Y5"]])

    def test_the_check_bits_are_counted_apart(self) -> None:
        d = located.located(census(n0=7), docs(), rules())
        self.assertEqual((d["the_check_bits"]["bits"], d["the_check_bits"]["frames_of_block_type_0"], d["the_check_bits"]["bits_a_frame"]), (91, 7, 13))
        self.assertEqual(d["located_by_measurement"]["bits"], 26)

    def test_block_type_2_is_not_counted_over(self) -> None:
        self.assertEqual(located.located(census(n2=50), docs(), rules())["over"]["frames"], 9)
        self.assertEqual(located.located(census(n1=0), docs(), rules())["over"]["frames"], 6)

    def test_what_it_is_given_is_left_as_it_was(self) -> None:
        given = [census(), docs(), rules()]
        kept = copy.deepcopy(given)
        located.located(*given)
        self.assertEqual(given, kept)


class TheProgram(unittest.TestCase):
    def test_it_names_no_database_and_writes_nothing(self) -> None:
        text = (ROOT / "host" / "located.py").read_text()
        imported = {a.name for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(ast.parse(text)) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imported, {"__future__", "json", "sys", "pathlib"})
        for word in ("prjxray", "segbits", "tilegrid", "grade_", "write_text", "write_bytes", "open(", "subprocess", ".bit", "nets.json"):
            self.assertNotIn(word, text.lower(), word)

    def test_the_stored_descriptions(self) -> None:
        """What the command says of what is stored now: S2, S3 and S5 on `17A6`. It changes when a description is added."""
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            rc = located.main(["located.py"])
        d = json.loads(said.getvalue())
        self.assertEqual((rc, d["over"]["frames"], d["over"]["bits"]), (0, 5144, 16625408))
        m = d["located_by_measurement"]
        self.assertEqual([(r["places"], r["counted_here"]) for r in m["by_description"]], [(256, 256), (28160, 27904), (256, 256), (8, 8), (1776, 1768), (32768, 32768)])
        self.assertEqual((m["bits"], m["of_a_million"]), (62960, 3787))
        s = d["said_by_a_rule_and_not_measured"]
        self.assertEqual([(r["columns_of_sites_the_rule_was_measured_in"], r["of_those_measured"], r["places_said_and_not_measured"]) for r in s["by_rule"]],
                         [(11, 110, 253440), (22, 222, 15824), (23, 128, 556032)])
        self.assertEqual((s["places"], s["of_a_million"], d["the_check_bits"]["bits"]), (825296, 49641, 50232))

    def test_the_count_stored_with_the_grade_of_s5_is_what_the_command_said_then(self) -> None:
        stored = json.loads((ROOT / "evidence" / "s5_grade_2026-12-21" / "located.json").read_text())
        self.assertEqual((stored["located_by_measurement"]["bits"], stored["said_by_a_rule_and_not_measured"]["places"], stored["over"]["bits"], stored["the_check_bits"]["bits"]),
                         (62960, 825296, 16625408, 50232))
        self.assertEqual([r["counted_here"] for r in stored["located_by_measurement"]["by_description"]], [256, 27904, 256, 8, 1768, 32768])


if __name__ == "__main__":
    unittest.main()
