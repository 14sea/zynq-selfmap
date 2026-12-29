"""The count of S6 (host/located_s6.py; docs/s6_plan.md, section 6): on a made-up device, and on what is stored. It is
a count and no grade, and it reads no database.

The made-up device has the shapes of the stored files and none of their numbers. A column of frames has nine frames
and holds two columns of sites. The LUTs of a site fill two words of four frames: the frames 5 to 8 of the column for
a column of sites with an even number, the frames 0 to 3 for an odd one. Its eight flip-flops lie in frame 4. A half
has two rows of sites, and one word lies between them. What a site has is written here from that, and not through the
program's reading of a rule."""
from __future__ import annotations

import ast
import contextlib
import copy
import functools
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
import located  # noqa: E402
import located_s6 as s6  # noqa: E402

STORED = ROOT / "evidence" / "s6_count_2026-12-29" / "located.json"             # what the command printed on 2026-12-29, as it came
STORED_BEFORE = ROOT / "evidence" / "s5_grade_2026-12-21" / "located.json"       # what host/located.py printed on 2026-12-21

FRAMES_A_COLUMN = 9
BITS = 101 * 32                                                               # of a frame
HALF = {0: ("bottom", 0), 1: ("bottom", 1), 2: ("top", 0), 3: ("top", 1)}     # the row of a site: its half, and its row of the half
FIRST_WORD = {0: 0, 1: 3}                                                      # of a row of a half
COLUMN = {2: 1, 3: 1, 4: 2, 5: 2, 6: 3, 7: 3}                                  # a column of sites: its column of frames
FLOPS = {"SLICEM": [(0, 3), (0, 28), (0, 7), (0, 30), (1, 2), (1, 9), (1, 20), (1, 31)],       # of a kind of site: the word of its two, and the bit
         "SLICEL": [(0, 4), (0, 29), (0, 8), (0, 31), (1, 3), (1, 10), (1, 21), (1, 30)]}
MOVES = [(a % 4, 15 - a // 4) for a in range(64)]                              # of an address of a LUT: the frame of the four, the bit of the half word
SPANS = {"0 to 1": ["bottom"], "2 to 3": ["top"]}


def far(block: int, top: int, column: int, minor: int) -> int:
    return block << 23 | top << 22 | column << 7 | minor


def hx(n: int) -> str:
    return f"{n:#010x}"


F = [far(1, 0, 0, m) for m in range(4)]                                        # the frames of block type 1


def census(columns0=(1, 2, 3), frames1: int = 4, frames2: int = 2) -> dict:
    entries = [{"far": hx(far(0, top, c, m)), "block_type": 0, "half": half, "row": 0, "column": c, "minor": m}
               for top, half in ((1, "top"), (0, "bottom")) for c in columns0 for m in range(FRAMES_A_COLUMN)]
    entries += [{"far": hx(far(t, 0, 0, m)), "block_type": t, "half": "bottom", "row": 0, "column": 0, "minor": m} for t, n in ((1, frames1), (2, frames2)) for m in range(n)]
    return {"entries": entries}


def xy(site: str) -> tuple[int, int]:
    m = re.fullmatch(r"SLICE_X(\d+)Y(\d+)", site)
    return int(m.group(1)), int(m.group(2))


def frame_of(site: str, n: int) -> int:
    x, y = xy(site)
    return far(0, HALF[y][0] == "top", COLUMN[x], n)


def cells(site: str, first: int) -> list[tuple[int, int, int]]:
    """The 256 cells of the LUTs of a site: every bit of its two words in its four frames."""
    w = FIRST_WORD[HALF[xy(site)[1]][1]]
    return [(frame_of(site, first + f), w + dw, b) for f in range(4) for dw in range(2) for b in range(32)]


def lut_cells(site: str) -> list[tuple[int, int, int]]:
    return cells(site, 0 if xy(site)[0] % 2 else 5)


def flops(site: str) -> list[tuple[int, int, int]]:
    x, y = xy(site)
    return [(frame_of(site, 4), FIRST_WORD[HALF[y][1]] + dw, b) for dw, b in FLOPS["SLICEL" if x % 2 else "SLICEM"]]


def ram(sites: list[str], many: bool = True) -> dict:
    doc: dict = {"label": "closed-book", "entries": [{"address": f"{hx(f)}/{w}/{b}"} for s in sites for f, w, b in cells(s, 5)]}
    if many:
        doc["sites"] = [{"site": n, "name": s} for n, s in enumerate(sites)]
    else:
        doc["as_the_build_placed_them"] = {"site": sites[0]}
    return doc


def ffs(sites: list[str], one: bool = False) -> dict:
    entries = [{"far": hx(f), "word": w, "bit": b, **({} if one else {"name": s})} for s in sites for f, w, b in flops(s)]
    return {"label": "closed-book in its programs", "entries": entries, **({"site": {"name": sites[0]}} if one else {})}


def luts(sites: list[str]) -> dict:
    return {"label": "half-open", "luts": [{"site": s, "places": [[hx(f), w, b] for f, w, b in lut_cells(s)]} for s in sites]}


def docs() -> list[dict]:
    return [ram(["SLICE_X2Y0"], many=False), ram(["SLICE_X2Y0", "SLICE_X4Y3"]), ram(["SLICE_X2Y1"], many=False),
            ffs(["SLICE_X2Y0"], one=True), ffs(["SLICE_X2Y0", "SLICE_X3Y2"]), luts(["SLICE_X3Y0", "SLICE_X6Y3"])]


def rules() -> list[dict]:
    positions = {"A6LUT": (0, "15 down to 0"), "B6LUT": (0, "31 down to 16"), "C6LUT": (1, "15 down to 0"), "D6LUT": (1, "31 down to 16")}
    return [
        {"the_six_moves": {"moves": [{"address": a, "frame_above_the_lowest": f, "bit_of_the_half_word": b} for a, (f, b) in enumerate(MOVES)]},
         "the_position": {"positions": {k: {"word_of_the_site_s_two": w, "half": h} for k, (w, h) in positions.items()}},
         "the_half": {"rows": copy.deepcopy(SPANS)}, "the_column": {"measured": {"2": ["1"], "4": ["2"]}}, "the_word": {"the_one_word_more_after_row": [0]},
         "sites": [{"name": s, "frames": [hx(frame_of(s, 5 + f)) for f in range(4)]} for s in ("SLICE_X2Y0", "SLICE_X4Y3")]},
        {"measured": {"SLICEL": {"columns_of_sites": [3, 5]}, "SLICEM": {"columns_of_sites": [2, 4]}},
         "the_slice": {"positions": {k: [{"position": str(n), "frame_above_the_lowest": 0, "word_of_the_site_s": dw, "bit": b} for n, (dw, b) in enumerate(v)] for k, v in FLOPS.items()}},
         "the_half": {"rows": copy.deepcopy(SPANS)}, "the_column": {"frame_of_its_column": {"SLICEL": 4, "SLICEM": 4}, "measured": {"2": 1, "3": 1, "4": 2, "5": 2}},
         "the_word": {"the_one_word_more_after_row": {"SLICEL": [0], "SLICEM": [0]}}},
        {"rule": {"the_moves": [list(m) for m in MOVES], "the_position": {"A6LUT": [[0, 0]], "B6LUT": [[0, 16]], "C6LUT": [[1, 0]], "D6LUT": [[1, 16]]},
                  "the_half": copy.deepcopy(SPANS), "the_column": {"3": [1], "5": [2], "6": [3], "7": [3]}, "the_word": {"0": [0], "1": [3]},
                  "the_frames_by_the_place_in_the_pair": {"even": [5], "odd": [0]}}}]


def grades() -> list[dict]:
    return [{"rule": {"sites_of_this_kind_in_the_database": 12,
                      "sites_not_measured": {"in_a_column_of_sites_that_was_measured": {"sites": 6, "cells_compared": 1536, "cells_agree": 1536, "cells_differ": 0}}}},
            {"rule": {"sites_of_these_kinds_in_the_database": {"SLICEM": 12, "SLICEL": 20},
                      "sites_not_measured": {"in_a_column_of_sites_that_was_measured": {"sites": 14, "flip_flops_compared": 112, "agree": 112, "differ": 0}}}},
            {"sites": {"of_this_kind_in_the_database": 20}, "in_a_column_the_rule_names": {"sites": 14, "cells": 3584, "agree": 3584, "differ": 0}}]


def packed(which: int, word: int, bit: int, inverted: int = 0) -> int:
    return which << 13 | (32 * word + bit) << 1 | inverted


def table(frames: list[int], places: list[int | None], ones: dict[str, int]) -> tuple[dict, bytes]:
    """A table of block RAM as it is stored: its description and its file. None is a cell without a place."""
    raw = b"".join((0xFFFFFFFF if p is None else p).to_bytes(4, "little") for p in places)
    return {"label": "half-open", "cells": len(places), "table": {"file": "table.bin", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}, "frames": [hx(f) for f in frames],
            "what_else_the_frames_hold": {"bits_that_are_no_candidates_and_read_one_throughout": sum(ones.values()), "in_how_many_frames_by_place": ones}}, raw


def tables() -> list[tuple[dict, bytes]]:
    return [table([F[0], F[1]], [packed(0, 0, 0), packed(0, 1, 1, 1), None, packed(1, 2, 5), packed(1, 100, 31, 1)], {"word 4, bit 17": 2, "word 14, bit 17": 2}),
            table([F[1], F[0], F[2]], [packed(1, 0, 0, 1), packed(1, 1, 1), packed(0, 2, 5), packed(0, 100, 31), packed(2, 7, 7)], {"word 14, bit 17": 3})]


def search() -> dict:
    entries = []
    for run in ("run00", "run01"):
        for bit, kept in ((16, False), (17, True), (18, False)):
            entries.append({"what": "asked", "word": 4, "bit": bit, "kept": kept, "run": run})
            entries.append({"what": "sent back", "word": 4, "bit": bit, "run": run})
        entries.append({"what": "last", "word": 4, "bit": 17, "kept": True, "run": run})
    return {"sides": {"low": {"place": 1}, "high": {"place": 1}}, "entries": entries,
            "runs": [{"dir": "run00", "written": [{"address": hx(F[0])}, {"address": hx(F[2])}]}, {"dir": "run01", "written": [{"address": hx(F[3])}]}]}


def writes() -> list[dict]:
    there, back, stays = {"before": 0, "after": 1}, {"before": 1, "after": 0}, {"before": 0, "after": 0}
    return [{"each_write_with_the_place_of_its_memory": {"low": 1, "high": 1},
             "entries": [{"half": 0, "address": f"{hx(F[1])}/0/0", "bit": [there, back]}, {"half": 1, "address": f"{hx(F[2])}/51/10", "bit": [stays, stays]}]},
            {"each_write_with_the_place_of_its_memory": {"low": 1, "high": 1},
             "entries": [{"half": 0, "address": f"{hx(F[1])}/0/1", "bit": [there, back]}, {"half": 0, "address": f"{hx(F[1])}/0/2", "bit": [there, back]},
                         {"half": 2, "address": f"{hx(F[2])}/20/3", "bit": [stays, there]}]}]


def place_of(half: int, frame: int) -> tuple[int, int, int]:
    return frame, 4 + 10 * (half // 2), 17


A, B, C, D, E = (far(0, 0, 1, 2), 10, 5), (far(0, 1, 3, 8), 99, 0), (far(0, 0, 2, 4), 95, 3), (far(0, 0, 3, 1), 2, 2), (far(0, 0, 2, 4), 95, 4)


def bits(*places: tuple[int, int, int]) -> list[dict]:
    return [{"far": hx(f), "word": w, "bit": b} for f, w, b in places]


def no_probe() -> list[dict]:
    return [{"changed_and_the_same_at_every_capture": bits(A, B), "restless": bits(C)}, {"changed_and_the_same_at_every_capture": bits(A, D), "restless": bits(E, B)}]


def check_word(word: int = 50, n: int = 13, without=("50/13", "50/31")) -> dict:
    columns: list = ["0x0001"] * BITS
    for b in range(n):
        columns[32 * word + b] = None
    for name in without:
        w, b = name.split("/")
        columns[32 * int(w) + int(b)] = None
    return {"word": word, "bits": n, "columns": columns, "places_without_one": list(without)}


def world() -> dict:
    return {"census": census(), "docs": docs(), "rules": rules(), "grades": grades(), "bram_grade": {"lines": {"lines_of_content": 6}}, "tables": tables(),
            "search": search(), "writes": writes(), "place_of": place_of, "no_probe": no_probe(), "check_word": check_word()}


ALL = 58 * BITS                                        # 54 frames of block type 0 and 4 of block type 1
BLOCK_0, BLOCK_1 = 54 * BITS, 4 * BITS


@functools.lru_cache(maxsize=None)
def counted() -> dict:
    """The count of the made-up device, made once. It is asked for within a test: a program that cannot count fails
    every test that asks, and keeps none from running."""
    return s6.count(world())


@functools.lru_cache(maxsize=None)
def columns_of_frames() -> dict:
    return s6.columns(census())


class TheCount(unittest.TestCase):
    @property
    def d(self) -> dict:
        return counted()

    def test_over_the_frames_of_block_types_0_and_1_and_over_each_apart(self) -> None:
        self.assertEqual(self.d["over"], {"block_types": [0, 1], "frames": 58, "words_a_frame": 101, "bits": ALL,
                                          "by_block_type": {"0": {"frames": 54, "bits": BLOCK_0}, "1": {"frames": 4, "bits": BLOCK_1}}})
        more = world()
        more["census"] = census(frames2=50)
        self.assertEqual(s6.count(more)["over"], self.d["over"], "block type 2 is not counted over")

    def test_every_place_once_in_the_order_of_the_descriptions_and_then_of_the_tables(self) -> None:
        m = self.d["located_by_measurement"]
        self.assertEqual([(r["places"], r["counted_here"], r["already_counted_or_twice_in_it"]) for r in m["by_description"]],
                         [(256, 256, 0), (512, 256, 256), (256, 256, 0), (8, 8, 0), (16, 8, 8), (512, 512, 0), (4, 4, 0), (5, 1, 4)])
        self.assertEqual([r["what"] for r in m["by_description"]], [w for w, _, _ in located.MEASURED] + [w for w, _ in s6.TABLES])
        self.assertEqual([r["file"] for r in m["by_description"]], [str(p.relative_to(ROOT)) for _, p, _ in located.MEASURED] + [str(p.relative_to(ROOT)) for _, p in s6.TABLES])
        self.assertEqual([r["label"] for r in m["by_description"]], ["closed-book"] * 3 + ["closed-book in its programs"] * 2 + ["half-open"] * 3)
        self.assertEqual((m["bits"], m["of_a_million"]), (1301, round(1e6 * 1301 / ALL)))
        self.assertEqual(m["by_block_type"], {"0": {"bits": 1296, "of_a_million": round(1e6 * 1296 / BLOCK_0)}, "1": {"bits": 5, "of_a_million": round(1e6 * 5 / BLOCK_1)}})

    def test_a_place_twice_in_one_description_is_one_bit(self) -> None:
        w = world()
        w["docs"][3]["entries"].append(dict(w["docs"][3]["entries"][0]))
        m = s6.count(w)["located_by_measurement"]
        self.assertEqual((m["by_description"][3]["places"], m["by_description"][3]["counted_here"], m["by_description"][3]["already_counted_or_twice_in_it"], m["bits"]), (9, 8, 1, 1301))

    def test_what_a_rule_gives_and_what_of_it_was_measured(self) -> None:
        r = self.d["said_by_a_rule_and_not_measured"]["by_rule"]
        self.assertEqual([(x["sites_in_its_columns"], x["places_it_gives"], x["sites_its_own_descriptions_measured"], x["places_at_them"], x["sites_they_did_not_measure"], x["places_at_those"],
                           x["places_said_and_not_measured"]) for x in r],
                         [(8, 2048, 2, 512, 6, 1536, 1280), (16, 128, 2, 16, 14, 112, 112), (16, 4096, 2, 512, 14, 3584, 3584)])
        self.assertEqual([x["what"] for x in r], [w for w, _, _, _ in located.RULES])
        self.assertEqual([x["file"] for x in r], [str(p.relative_to(ROOT)) for _, p, _, _ in located.RULES])

    def test_a_site_another_description_measured_is_not_said_by_the_rule(self) -> None:
        """The shift registers lie at a site of a column the rule of the LUT RAM names, and no description of the LUT
        RAM has the site: its 256 places are measured, and are taken off what the rule says."""
        s = self.d["said_by_a_rule_and_not_measured"]
        self.assertEqual(s["by_rule"][0]["of_those_measured_by_another_description"],
                         {"places": 256, "by_description": {"places of the shift registers (S2.4)": 256}, "at_the_sites": ["SLICE_X2Y1"]})
        self.assertEqual([x["of_those_measured_by_another_description"] for x in s["by_rule"][1:]], [{"places": 0, "by_description": {}, "at_the_sites": []}] * 2)
        self.assertEqual((s["places"], s["of_a_million"], s["counted_by_sites_as_on_2026_12_21"], s["of_those_measured_by_another_description"]),
                         (4976, round(1e6 * 4976 / ALL), 5232, 256))
        self.assertEqual(self.d["one_place_in_two_parts"]["pairs_that_share_a_place"], [{"parts": ["changed at a capture and the same at every capture", "other between two captures of one state"], "places": 1}],
                         "and so no place is both located and said by a rule")

    def test_the_other_description_may_lie_in_the_columns_of_another_rule(self) -> None:
        w = world()
        w["docs"][2] = dict(ram(["SLICE_X6Y0"], many=False), entries=[{"address": f"{hx(f)}/{w_}/{b}"} for f, w_, b in lut_cells("SLICE_X6Y0")][:200])
        s = s6.count(w)["said_by_a_rule_and_not_measured"]
        self.assertEqual(s["by_rule"][0]["of_those_measured_by_another_description"], {"places": 0, "by_description": {}, "at_the_sites": []})
        self.assertEqual(s["by_rule"][2]["of_those_measured_by_another_description"], {"places": 200, "by_description": {"places of the shift registers (S2.4)": 200}, "at_the_sites": ["SLICE_X6Y0"]})
        self.assertEqual((s["by_rule"][0]["places_said_and_not_measured"], s["by_rule"][2]["places_said_and_not_measured"], s["by_rule"][2]["borne_out_by_the_database"]), (1536, 3384, 3384))
        self.assertEqual((s["places"], s["counted_by_sites_as_on_2026_12_21"], s["of_those_measured_by_another_description"]), (1536 + 112 + 3384, 5232, 200))

    def test_a_rule_s_own_description_is_no_other(self) -> None:
        """A place the rule's own descriptions have is not `measured by another`, whichever of them has it."""
        w = world()
        w["docs"][0] = ram(["SLICE_X4Y0"], many=False)       # the one-site description at a site the many-site one has not
        w["grades"][0]["rule"]["sites_not_measured"]["in_a_column_of_sites_that_was_measured"].update(sites=5, cells_compared=1280, cells_agree=1280)
        r = s6.count(w)["said_by_a_rule_and_not_measured"]["by_rule"][0]
        self.assertEqual((r["sites_its_own_descriptions_measured"], r["places_at_them"], r["places_at_those"], r["places_said_and_not_measured"]), (3, 768, 1280, 1024))
        self.assertEqual(r["of_those_measured_by_another_description"], {"places": 256, "by_description": {"places of the shift registers (S2.4)": 256}, "at_the_sites": ["SLICE_X2Y1"]})

    def test_two_other_descriptions_at_one_site_are_both_named(self) -> None:
        w = world()
        w["docs"][0] = ram(["SLICE_X2Y0"], many=False)
        w["docs"][0]["entries"] = [{"address": f"{hx(f)}/{w_}/{b}"} for f, w_, b in lut_cells("SLICE_X6Y0")]
        w["docs"][0]["as_the_build_placed_them"]["site"] = "SLICE_X6Y0"
        w["docs"][2] = copy.deepcopy(w["docs"][0])
        r = s6.count(w)["said_by_a_rule_and_not_measured"]["by_rule"]
        self.assertEqual(r[2]["of_those_measured_by_another_description"],
                         {"places": 256, "by_description": {"cells of LUT RAM, one site (S2.3)": 256, "places of the shift registers (S2.4)": 256}, "at_the_sites": ["SLICE_X6Y0"]})
        self.assertEqual((r[0]["sites_its_own_descriptions_measured"], r[0]["of_those_measured_by_another_description"]["places"], r[2]["places_said_and_not_measured"]), (2, 0, 3328))

    def test_a_site_measured_outside_the_columns_of_its_rule(self) -> None:
        w = world()
        w["docs"][4] = ffs(["SLICE_X2Y0", "SLICE_X3Y2", "SLICE_X6Y0"])        # column 6 is none of the rule of the flip-flops
        d = s6.count(w)
        r = d["said_by_a_rule_and_not_measured"]["by_rule"][1]
        self.assertEqual((r["sites_in_its_columns"], r["sites_its_own_descriptions_measured"], r["places_at_them"], r["sites_they_did_not_measure"], r["places_said_and_not_measured"]),
                         (16, 2, 16, 14, 112))
        self.assertEqual((d["located_by_measurement"]["bits"], d["by_kind"]["kinds"][2]["located_by_measurement"], d["by_kind"]["kinds"][2]["with_no_place"]), (1309, 24, 120))

    def test_parted_by_the_stored_grade(self) -> None:
        s = self.d["said_by_a_rule_and_not_measured"]
        self.assertEqual([x["the_stored_grade"] for x in s["by_rule"]],
                         [{"sites": 6, "compared": 1536, "agree": 1536, "differ": 0, "file": "evidence/s2_grade_2026-11-26/grade.json"},
                          {"sites": 14, "compared": 112, "agree": 112, "differ": 0, "file": "evidence/s3_grade_2026-12-04/grade.json"},
                          {"sites": 14, "compared": 3584, "agree": 3584, "differ": 0, "file": "evidence/s5_rule_grade_2026-12-28/grade.json"}])
        self.assertEqual([(x["borne_out_by_the_database"], x["differing_from_the_database"], x["not_held_to_the_database"]) for x in s["by_rule"]], [(1280, 0, 0), (112, 0, 0), (3584, 0, 0)])
        self.assertEqual((s["borne_out_by_the_database"], s["differing_from_the_database"], s["not_held_to_the_database"]), (4976, 0, 0))

    def test_a_grade_that_differs_or_does_not_hold_every_place(self) -> None:
        w = world()
        w["grades"][1]["rule"]["sites_not_measured"]["in_a_column_of_sites_that_was_measured"].update(agree=100, differ=7)
        w["grades"][2]["in_a_column_the_rule_names"].update(agree=3000, differ=500)
        d = s6.count(w)
        s = d["said_by_a_rule_and_not_measured"]
        self.assertEqual((s["by_rule"][1]["borne_out_by_the_database"], s["by_rule"][1]["differing_from_the_database"], s["by_rule"][1]["not_held_to_the_database"]), (100, 7, 5))
        self.assertEqual((s["by_rule"][2]["borne_out_by_the_database"], s["by_rule"][2]["differing_from_the_database"], s["by_rule"][2]["not_held_to_the_database"]), (3000, 500, 84))
        self.assertEqual((s["places"], s["borne_out_by_the_database"], s["differing_from_the_database"], s["not_held_to_the_database"]), (4976, 1280 + 100 + 3000, 507, 89))
        self.assertEqual({k: v for k, v in d["by_kind"]["kinds"][2].items() if k.startswith(("said", "with"))},
                         {"said_by_a_rule_and_borne_out_by_the_database": 100, "said_by_a_rule_and_not_borne_out": 12, "with_no_place": 128})

    def test_a_grade_of_another_set_is_refused(self) -> None:
        for n, name, value in ((0, "sites", 5), (0, "cells_compared", 1280), (1, "flip_flops_compared", 111), (2, "sites", 16), (2, "cells", 3583)):
            w = world()
            s6.at(w["grades"][n], s6.GRADES[n][2])[name] = value
            with self.assertRaisesRegex(ValueError, "the grade is of another set", msg=name):
                s6.count(w)

    def test_a_grade_that_does_not_say_which_places_agree_is_refused_where_some_are_measured(self) -> None:
        w = world()
        w["grades"][0]["rule"]["sites_not_measured"]["in_a_column_of_sites_that_was_measured"].update(cells_agree=1535, cells_differ=1)
        with self.assertRaisesRegex(ValueError, "does not say which of its places agree, and 256 of them are measured by another description"):
            s6.count(w)
        w["docs"][2] = ram(["SLICE_X4Y3"], many=False)       # the shift registers at a site the LUT RAM has: no place of the rule is measured by another
        w["grades"][0]["rule"]["sites_not_measured"]["in_a_column_of_sites_that_was_measured"].update(sites=6)
        r = s6.count(w)["said_by_a_rule_and_not_measured"]["by_rule"][0]
        self.assertEqual((r["places_said_and_not_measured"], r["borne_out_by_the_database"], r["differing_from_the_database"]), (1536, 1535, 1))

    def test_a_reading_that_does_not_give_back_what_was_measured_is_refused(self) -> None:
        w = world()
        del w["docs"][5]["luts"][0]["places"][7]
        with self.assertRaisesRegex(ValueError, r"ordinary LUTs at SLICEL sites \(S5.2\) does not give back what was measured: 1 place"):
            s6.count(w)
        w = world()
        w["rules"][1]["the_column"]["frame_of_its_column"]["SLICEM"] = 3
        with self.assertRaisesRegex(ValueError, r"flip-flops at sites of both kinds \(S3.4\) does not give back what was measured: 8 place"):
            s6.count(w)

    def test_the_check_bits_are_counted_apart_over_both_block_types(self) -> None:
        self.assertEqual(self.d["the_check_bits"], {"bits": 58 * 13, "bits_a_frame": 13, "word": 50, "file": "evidence/check_word_2026-12-17/check_word.json",
                                                    "by_block_type": {"0": {"bits": 54 * 13}, "1": {"bits": 4 * 13}}})
        w = world()
        w["check_word"] = check_word(word=7, n=3, without=("7/9",))
        self.assertEqual({k: v for k, v in s6.count(w)["the_check_bits"].items() if k != "file"}, {"bits": 58 * 3, "bits_a_frame": 3, "word": 7, "by_block_type": {"0": {"bits": 162}, "1": {"bits": 12}}})

    def test_the_bit_a_write_needs(self) -> None:
        n = self.d["apart_and_located_nowhere"]["the_bit_a_write_to_block_ram_needs"]
        self.assertEqual(n["places_that_are_no_cell_and_read_one_in_every_reading"],
                         {"places": 5, "by_table": [{"what": s6.TABLES[0][0], "file": "evidence/bram_2_17A6/table.json", "places": 4, "counted_here": 4, "already_counted_or_twice_in_it": 0},
                                                    {"what": s6.TABLES[1][0], "file": "evidence/bram_7_17A6/table.json", "places": 3, "counted_here": 1, "already_counted_or_twice_in_it": 2}]})
        sent = n["sent_other_than_it_reads_in_a_write_that_was_kept"]
        self.assertEqual((sent["places"], sent["of_them_among_those_that_read_one"]), (4, 3))
        self.assertEqual(sent["by_product"],
                         [{"what": "the search made again (BRAM.18)", "file": "evidence/bram_18_17A6/places.json", "places": 2, "counted_here": 2, "already_counted_or_twice_in_it": 0, "writes_that_were_kept": 4},
                          {"what": s6.WRITES[0][0], "file": "evidence/bram_17_17A6/cells.json", "places": 1, "counted_here": 1, "already_counted_or_twice_in_it": 0, "writes_that_were_kept": 2},
                          {"what": s6.WRITES[1][0], "file": "evidence/bram_14_17A6/write_table.json", "places": 2, "counted_here": 1, "already_counted_or_twice_in_it": 1, "writes_that_were_kept": 5}])

    def test_the_place_of_a_write_is_asked_of_the_write_side_by_memory_and_frame(self) -> None:
        w = world()
        asked = []
        w["place_of"] = lambda half, frame: asked.append((half, frame)) or (F[3], 14, 17)
        sent = s6.count(w)["apart_and_located_nowhere"]["the_bit_a_write_to_block_ram_needs"]["sent_other_than_it_reads_in_a_write_that_was_kept"]
        self.assertEqual(asked, [(0, F[1]), (0, F[1]), (0, F[1]), (2, F[2])], "of the cells with a write that was kept, and of no other")
        self.assertEqual((sent["places"], [r["places"] for r in sent["by_product"]]), (3, [2, 1, 1]))

    def test_writes_not_made_with_the_places_the_search_found_are_refused(self) -> None:
        for n in (0, 1):
            w = world()
            w["writes"][n]["each_write_with_the_place_of_its_memory"] = {"low": 1, "high": 2}
            with self.assertRaisesRegex(ValueError, "were not made with the places the search found"):
                s6.count(w)
        w = world()
        w["search"]["sides"]["high"]["place"] = 2
        with self.assertRaisesRegex(ValueError, "were not made with the places the search found"):
            s6.count(w)

    def test_the_other_bits_between_two_memories(self) -> None:
        self.assertEqual({k: v for k, v in self.d["apart_and_located_nowhere"]["the_other_bits_between_two_memories"].items() if k != "what"},
                         {"file": "evidence/bram_18_17A6/places.json", "bits_asked": 6, "places": 4})
        w = world()
        w["search"]["entries"].append({"what": "sent back", "word": 9, "bit": 9, "run": "run00"})       # a bit that was only sent back was not asked
        w["search"]["entries"].append({"what": "last", "word": 9, "bit": 8, "kept": False, "run": "run00"})
        self.assertEqual(s6.count(w)["apart_and_located_nowhere"]["the_other_bits_between_two_memories"]["bits_asked"], 6)

    def test_the_bits_that_followed_no_probe(self) -> None:
        f = self.d["apart_and_located_nowhere"]["bits_that_changed_and_follow_no_probe"]
        self.assertEqual(f["changed_and_the_same_at_every_capture"],
                         {"places": 3, "by_search": [{"what": s6.NO_PROBE[0][0], "file": "evidence/s3_2_17A6_2026-11-30/candidates.json", "places": 2, "counted_here": 2, "already_counted_or_twice_in_it": 0},
                                                     {"what": s6.NO_PROBE[1][0], "file": "evidence/s3_4_part1_17A6/candidates.json", "places": 2, "counted_here": 1, "already_counted_or_twice_in_it": 1}]})
        self.assertEqual(f["other_between_two_captures_of_one_state"],
                         {"places": 3, "by_search": [{"what": s6.NO_PROBE[0][0], "file": "evidence/s3_2_17A6_2026-11-30/candidates.json", "places": 1, "counted_here": 1, "already_counted_or_twice_in_it": 0},
                                                     {"what": s6.NO_PROBE[1][0], "file": "evidence/s3_4_part1_17A6/candidates.json", "places": 2, "counted_here": 2, "already_counted_or_twice_in_it": 0}]})

    def test_the_parts_that_share_a_place_are_listed(self) -> None:
        self.assertEqual(self.d["one_place_in_two_parts"]["pairs_of_parts_held"], 21)
        w = world()
        f, word, bit = flops("SLICE_X2Y0")[0]                # located by measurement
        g, word2, bit2 = flops("SLICE_X5Y1")[3]              # said by a rule
        w["no_probe"][0]["changed_and_the_same_at_every_capture"] += bits((f, word, bit), (g, word2, bit2), (far(0, 0, 3, 0), 50, 12))
        w["no_probe"][1]["restless"] += bits((F[0], 4, 17), (F[3], 4, 18), (F[0], 0, 0))
        shared = {tuple(p["parts"]): p["places"] for p in s6.count(w)["one_place_in_two_parts"]["pairs_that_share_a_place"]}
        self.assertEqual(shared, {("located by measurement", "changed at a capture and the same at every capture"): 1,
                                  ("located by measurement", "other between two captures of one state"): 1,
                                  ("said by a rule and not measured", "changed at a capture and the same at every capture"): 1,
                                  ("the check bits", "changed at a capture and the same at every capture"): 1,
                                  ("no cell of block RAM, and reads one in every reading", "other between two captures of one state"): 1,
                                  ("the other bits between two memories", "other between two captures of one state"): 1,
                                  ("changed at a capture and the same at every capture", "other between two captures of one state"): 1})

    def test_the_bits_in_no_part(self) -> None:
        in_a_part = 1301 + 4976 + 58 * 13 + 5 + 4 + 3 + 3 - 1
        self.assertEqual({k: v for k, v in self.d["in_no_part"].items() if k != "what"},
                         {"bits": ALL - in_a_part, "of_a_million": round(1e6 * (ALL - in_a_part) / ALL),
                          "by_block_type": {"0": {"bits": BLOCK_0 - (1296 + 4976 + 54 * 13 + 3 + 3 - 1)}, "1": {"bits": BLOCK_1 - (5 + 4 * 13 + 5 + 4)}}})

    def test_the_kinds_in_scope(self) -> None:
        self.assertEqual(self.d["by_kind"]["kinds"],
                         [{"what": "cells of LUTs at SLICEM sites", "sites_in_the_part_as_the_database_has_them": 12, "in_the_part_as_the_database_has_it": 3072, "located_by_measurement": 768,
                           "said_by_a_rule_and_borne_out_by_the_database": 1280, "said_by_a_rule_and_not_borne_out": 0, "with_no_place": 1024},
                          {"what": "cells of LUTs at SLICEL sites", "sites_in_the_part_as_the_database_has_them": 20, "in_the_part_as_the_database_has_it": 5120, "located_by_measurement": 512,
                           "said_by_a_rule_and_borne_out_by_the_database": 3584, "said_by_a_rule_and_not_borne_out": 0, "with_no_place": 1024},
                          {"what": "flip-flops", "sites_in_the_part_as_the_database_has_them": 32, "in_the_part_as_the_database_has_it": 256, "located_by_measurement": 16,
                           "said_by_a_rule_and_borne_out_by_the_database": 112, "said_by_a_rule_and_not_borne_out": 0, "with_no_place": 128},
                          {"what": "cells of block RAM", "in_the_part_as_the_database_has_it": 6, "located_by_measurement": 5,
                           "said_by_a_rule_and_borne_out_by_the_database": 0, "said_by_a_rule_and_not_borne_out": 0, "with_no_place": 1}])
        self.assertIn("no closed-book figure", self.d["by_kind"]["what"])

    def test_a_kind_of_which_more_have_a_place_than_the_database_has_is_refused(self) -> None:
        for change in (lambda w: w["grades"][0]["rule"].update(sites_of_this_kind_in_the_database=7),          # 7 sites: 1792 cells, and 768 + 1280 have a place
                       lambda w: w["grades"][1]["rule"].update(sites_of_these_kinds_in_the_database={"SLICEM": 12, "SLICEL": 3}),
                       lambda w: w["grades"][2]["sites"].update(of_this_kind_in_the_database=15),
                       lambda w: w["bram_grade"]["lines"].update(lines_of_content=4)):
            w = world()
            change(w)
            with self.assertRaisesRegex(ValueError, "have a place than the database has"):
                s6.count(w)
        w = world()
        w["grades"][0]["rule"]["sites_of_this_kind_in_the_database"] = 8                                        # 2048 cells: as many as have a place
        w["bram_grade"]["lines"]["lines_of_content"] = 5
        self.assertEqual([k["with_no_place"] for k in s6.count(w)["by_kind"]["kinds"]], [0, 1024, 128, 0])

    def test_a_place_in_the_descriptions_of_two_kinds_is_refused(self) -> None:
        w = world()
        f, word, bit = flops("SLICE_X3Y2")[5]
        w["docs"][5]["luts"][1]["places"].append([hx(f), word, bit])
        with self.assertRaisesRegex(ValueError, "a place lies in the descriptions of two kinds"):
            s6.count(w)

    def test_a_census_without_a_block_type(self) -> None:
        w = world()
        w["census"] = census(frames1=0)
        w["tables"] = [table([], [], {}), table([], [], {})]
        w["search"], w["writes"], w["bram_grade"] = dict(search(), entries=[]), [dict(d, entries=[]) for d in writes()], {"lines": {"lines_of_content": 0}}
        d = s6.count(w)
        self.assertEqual((d["over"]["frames"], d["over"]["by_block_type"]["1"], d["located_by_measurement"]["by_block_type"]["1"]), (54, {"frames": 0, "bits": 0}, {"bits": 0, "of_a_million": None}))
        self.assertEqual(d["located_by_measurement"]["of_a_million"], round(1e6 * 1296 / BLOCK_0))

    def test_what_it_is_given_is_left_as_it_was(self) -> None:
        given = world()
        kept = copy.deepcopy({k: v for k, v in given.items() if k != "place_of"})
        s6.count(given)
        self.assertEqual({k: v for k, v in given.items() if k != "place_of"}, kept)


class ThePlaces(unittest.TestCase):
    def test_a_place_is_a_frame_a_word_and_a_bit(self) -> None:
        self.assertEqual(s6.key(0x00401234, 100, 31), 0x00401234 << 12 | 100 << 5 | 31)
        self.assertEqual(len({s6.key(f, w, b) for f in (1, 2) for w in (0, 1, 100) for b in (0, 1, 31)}), 18)
        frames = {5: 0, 6: 1}
        self.assertEqual(s6.keys_of(frames, [(5, 0, 0), (6, 100, 31)], "x"), [s6.key(5, 0, 0), s6.key(6, 100, 31)])

    def test_a_bit_outside_the_frames_counted_over_is_refused(self) -> None:
        frames = {5: 0, 6: 1}
        for place in ((7, 0, 0), (5, 101, 0), (5, -1, 0), (5, 0, 32), (5, 0, -1)):
            with self.assertRaisesRegex(ValueError, "something names .* no bit of a frame of block type 0 or 1 that the census has", msg=str(place)):
                s6.keys_of(frames, [place], "something")
        w = world()
        w["docs"][3]["entries"][0]["far"] = hx(far(2, 0, 0, 0))                # a frame of block type 2
        with self.assertRaisesRegex(ValueError, r"places of flip-flops, one site \(S3.3\) names 0x01000000/"):
            s6.count(w)
        for change, what in ((lambda w: w["no_probe"][1]["restless"].append({"far": hx(far(0, 0, 9, 0)), "word": 0, "bit": 0}), r"the search under the design s3b \(S3.4, part 1\) names"),
                             (lambda w: w["no_probe"][0]["changed_and_the_same_at_every_capture"].append({"far": hx(A[0]), "word": 101, "bit": 0}), r"the search under the design s3a \(S3.2\) names"),
                             (lambda w: w["search"]["runs"][1]["written"][0].update(address=hx(far(1, 0, 0, 9))), "the search names"),
                             (lambda w: w.update(place_of=lambda half, frame: (frame, 4, 32)), r"cells written there and back \(BRAM.17\) names"),
                             (lambda w: w["rules"][2]["rule"]["the_word"].update({"1": [100]}), r"the rule of ordinary LUTs at SLICEL sites \(S5.2\) names"),
                             (lambda w: w["tables"][1][0]["frames"].__setitem__(2, hx(far(2, 0, 0, 1))), r"cells of block RAM, the design bram_b \(BRAM.7, confirmed by BRAM.8\) names 0x01000001/7/7")):
            w = world()
            change(w)
            with self.assertRaisesRegex(ValueError, what):
                s6.count(w)

    def test_the_places_of_a_table_of_block_ram(self) -> None:
        doc, raw = table([0x800100, 0x800105], [packed(1, 100, 31, 1), None, packed(0, 3, 7), packed(1, 0, 0)], {})
        self.assertEqual(s6.cells_of(doc, raw), [(0x800105, 100, 31), (0x800100, 3, 7), (0x800105, 0, 0)])

    def test_a_table_that_is_not_the_file_its_description_names_is_refused(self) -> None:
        doc, raw = table([0x800100], [packed(0, 1, 1), packed(0, 2, 2)], {})
        for change in (lambda d: d["table"].update(bytes=4), lambda d: d.update(cells=3), lambda d: d["table"].update(sha256=hashlib.sha256(raw[:4] + raw[:4]).hexdigest())):
            other = copy.deepcopy(doc)
            change(other)
            with self.assertRaisesRegex(ValueError, "is not the file its description names, or not four bytes a cell"):
                s6.cells_of(other, raw)
        with self.assertRaisesRegex(ValueError, "is not the file its description names"):
            s6.cells_of(doc, raw[:4] + raw[:4])
        doc, raw = table([0x800100], [packed(0, 1, 1), packed(1, 2, 2)], {})
        with self.assertRaisesRegex(ValueError, "names a frame that is not among those listed with it"):
            s6.cells_of(doc, raw)

    def test_the_places_a_table_says_read_one(self) -> None:
        doc, _ = table([0x800100, 0x800105], [], {"word 4, bit 17": 2, "word 95, bit 3": 2})
        self.assertEqual(s6.read_one(doc), [(0x800100, 4, 17), (0x800105, 4, 17), (0x800100, 95, 3), (0x800105, 95, 3)])
        for ones, what in (({"word 4, bit 17": 1}, "does not say in which of its frames 'word 4, bit 17' reads one"), ({"word 4": 2}, "does not say in which of its frames 'word 4' reads one"),
                           ({"word 4, bit 17 ": 2}, "does not say in which of its frames")):
            with self.assertRaisesRegex(ValueError, what):
                s6.read_one(table([0x800100, 0x800105], [], ones)[0])
        doc["what_else_the_frames_hold"]["bits_that_are_no_candidates_and_read_one_throughout"] = 5
        with self.assertRaisesRegex(ValueError, "counts the bits that read one otherwise than it lists them"):
            s6.read_one(doc)

    def test_the_check_bits_as_the_stored_map_shows_them(self) -> None:
        self.assertEqual(s6.check_bits(check_word()), [32 * 50 + b for b in range(13)])
        self.assertEqual(s6.check_bits(check_word(word=2, n=4, without=("2/4", "0/0", "100/31"))), [64, 65, 66, 67])
        for doc, why in ((dict(check_word(), bits=12), "one bit more than it says"), (dict(check_word(), bits=14), "one bit fewer"), (dict(check_word(), word=49), "in another word"),
                         (dict(check_word(), places_without_one=["50/13"]), "a place without a word that is not listed"), (check_word(without=("50/13", "51/0")), "listed otherwise than /")):
            if why == "listed otherwise than /":
                doc["places_without_one"] = ["50/13", "51.0"]
            with self.assertRaisesRegex(ValueError, "does not show its check bits as so many bits of its one word", msg=why):
                s6.check_bits(doc)


class TheRules(unittest.TestCase):
    @property
    def cols(self) -> dict:
        return columns_of_frames()

    def test_the_columns_of_frames_as_the_census_has_them(self) -> None:
        self.assertEqual(sorted(self.cols), [("bottom", 1), ("bottom", 2), ("bottom", 3), ("top", 1), ("top", 2), ("top", 3)])
        self.assertEqual(self.cols["top", 2], [far(0, 1, 2, m) for m in range(9)])
        self.assertEqual(self.cols["bottom", 3], [far(0, 0, 3, m) for m in range(9)])
        two = census()
        two["entries"] += [{"far": hx(far(0, 0, 9, m)), "block_type": 0, "half": "bottom", "row": 1, "column": 2, "minor": m} for m in range(9)]
        two["entries"] += [{"far": hx(far(1, 1, 3, m)), "block_type": 1, "half": "top", "row": 0, "column": 3, "minor": m} for m in range(2)]
        cols = s6.columns(two)
        self.assertEqual(sorted(cols), [("bottom", 1), ("bottom", 3), ("top", 1), ("top", 2), ("top", 3)], "a number two rows of one half have is left out")
        self.assertEqual(cols["top", 3], self.cols["top", 3], "and a column of another block type is none of these")
        with self.assertRaisesRegex(ValueError, "the census has no one column of frames where a rule puts the column of sites 4, rows 0 to 1"):
            s6.flip_flop_rule(rules()[1], cols)

    def test_the_rule_of_the_lut_ram(self) -> None:
        sites = s6.lut_ram_rule(rules()[0], self.cols)
        self.assertEqual(sorted(sites), sorted(f"SLICE_X{x}Y{y}" for x in (2, 4) for y in range(4)))
        for s, places in sites.items():
            self.assertEqual((len(places), set(places)), (256, set(cells(s, 5))), s)
        at = sites["SLICE_X4Y3"]                             # the upper half, its second row: the words 3 and 4
        self.assertEqual((at[0], at[1], at[4], at[63]), ((far(0, 1, 2, 5), 3, 15), (far(0, 1, 2, 6), 3, 15), (far(0, 1, 2, 5), 3, 14), (far(0, 1, 2, 8), 3, 0)), "A6LUT: the low half of the first word")
        self.assertEqual((at[64], at[128], at[192], at[255]), ((far(0, 1, 2, 5), 3, 31), (far(0, 1, 2, 5), 4, 15), (far(0, 1, 2, 5), 4, 31), (far(0, 1, 2, 8), 4, 16)), "B6LUT, C6LUT, D6LUT")

    def test_which_four_frames_is_what_the_sites_the_rule_lists_show(self) -> None:
        rule = rules()[0]
        for s in rule["sites"]:
            s["frames"] = [hx(frame_of(s["name"], 2 + f)) for f in range(4)]
        self.assertEqual(set(s6.lut_ram_rule(rule, self.cols)["SLICE_X2Y3"]), set(cells("SLICE_X2Y3", 2)))
        rule["sites"][1]["frames"][0] = hx(frame_of("SLICE_X4Y3", 3))
        with self.assertRaisesRegex(ValueError, "does not say one thing of the first of a site's four frames within its column"):
            s6.lut_ram_rule(rule, self.cols)
        rule["sites"] = [{"name": "SLICE_X2Y0", "frames": [hx(far(0, 0, 9, 5))]}]
        with self.assertRaisesRegex(ValueError, "a site the rule lists lies in no column of frames of the census"):
            s6.lut_ram_rule(rule, self.cols)
        rule["sites"] = []
        with self.assertRaisesRegex(ValueError, "does not say one thing of the first of a site's four frames"):
            s6.lut_ram_rule(rule, self.cols)

    def test_the_rule_of_the_flip_flops(self) -> None:
        sites = s6.flip_flop_rule(rules()[1], self.cols)
        self.assertEqual(sorted(sites), sorted(f"SLICE_X{x}Y{y}" for x in (2, 3, 4, 5) for y in range(4)))
        for s, places in sites.items():
            self.assertEqual(places, flops(s), s)
        rule = rules()[1]
        rule["the_slice"]["positions"]["SLICEL"][2]["frame_above_the_lowest"] = 3
        rule["the_column"]["frame_of_its_column"]["SLICEL"] = 2
        rule["the_word"]["the_one_word_more_after_row"]["SLICEL"] = [1]
        sites = s6.flip_flop_rule(rule, self.cols)
        self.assertEqual(sites["SLICE_X5Y1"][:3], [(far(0, 0, 2, 2), 2, 4), (far(0, 0, 2, 2), 2, 29), (far(0, 0, 2, 5), 2, 8)], "the frame, the word and the positions are those of the site's kind")
        self.assertEqual(sites["SLICE_X4Y1"], flops("SLICE_X4Y1"))
        rule["the_column"]["measured"]["6"] = 3
        with self.assertRaisesRegex(ValueError, "the rule does not say of which kind the sites of column 6 are"):
            s6.flip_flop_rule(rule, self.cols)

    def test_the_rule_of_the_ordinary_luts(self) -> None:
        sites = s6.lut_rule(rules()[2], self.cols)
        self.assertEqual(sorted(sites), sorted(f"SLICE_X{x}Y{y}" for x in (3, 5, 6, 7) for y in range(4)))
        for s, places in sites.items():
            self.assertEqual((len(places), set(places)), (256, set(lut_cells(s))), s)
        at = sites["SLICE_X7Y1"]                             # an odd column: the frames 0 to 3; the lower half, its second row
        self.assertEqual((at[0], at[1], at[63], at[64], at[128], at[255]),
                         ((far(0, 0, 3, 0), 3, 15), (far(0, 0, 3, 1), 3, 15), (far(0, 0, 3, 3), 3, 0), (far(0, 0, 3, 0), 3, 31), (far(0, 0, 3, 0), 4, 15), (far(0, 0, 3, 3), 4, 16)))

    def test_a_rule_that_does_not_say_one_thing_gives_no_place(self) -> None:
        self.assertEqual((s6.need([7], "x"), s6.need(7, "x"), s6.need("7", "x"), s6.need([[0, 16]], "x")), (7, 7, "7", [0, 16]))
        for v in ([], [1, 2], [1, 1]):
            with self.assertRaisesRegex(ValueError, "a rule does not say one thing of the thing"):
                s6.need(v, "the thing")
        for n, change in ((0, lambda r: r["the_column"]["measured"].update({"2": ["1", "2"]})), (0, lambda r: r["the_half"]["rows"].update({"0 to 1": ["bottom", "top"]})),
                          (0, lambda r: r["the_word"].update(the_one_word_more_after_row=[0, 1])), (1, lambda r: r["the_word"]["the_one_word_more_after_row"].update(SLICEM=[])),
                          (2, lambda r: r["rule"]["the_column"].update({"7": []})), (2, lambda r: r["rule"]["the_position"].update(B6LUT=[[0, 16], [1, 16]])),
                          (2, lambda r: r["rule"]["the_frames_by_the_place_in_the_pair"].update(odd=[0, 1])), (2, lambda r: r["rule"]["the_word"].pop("1")),
                          (2, lambda r: r["rule"]["the_half"].update({"2 to 3": []}))):
            rule = rules()[n]
            change(rule)
            with self.assertRaisesRegex(ValueError, "a rule does not say one thing of", msg=str(n)):
                s6.READINGS[n](rule, self.cols)

    def test_a_frame_the_column_has_not_is_refused(self) -> None:
        rule = rules()[2]
        rule["rule"]["the_frames_by_the_place_in_the_pair"]["even"] = [6]
        with self.assertRaisesRegex(ValueError, "a rule puts SLICE_X6Y0 in a frame its column has not"):
            s6.lut_rule(rule, self.cols)
        rule = rules()[1]
        rule["the_column"]["measured"]["3"] = 7
        with self.assertRaisesRegex(ValueError, "the census has no one column of frames where a rule puts the column of sites 3, rows 0 to 1"):
            s6.flip_flop_rule(rule, self.cols)

    def test_the_readings_are_those_of_the_rules_in_their_order(self) -> None:
        self.assertEqual(s6.READINGS, (s6.lut_ram_rule, s6.flip_flop_rule, s6.lut_rule))
        self.assertEqual([w for w, _, _, _ in located.RULES], ["LUT RAM at SLICEM sites (S2.5)", "flip-flops at sites of both kinds (S3.4)", "ordinary LUTs at SLICEL sites (S5.2)"])
        self.assertEqual((len(s6.GRADES), [located.RULES[n][2] for n in range(3)]), (3, [256, 8, 256]))
        self.assertEqual(sorted(k for _, ks, _ in s6.KINDS for k in ks), list(range(len(located.MEASURED) + len(s6.TABLES))), "every description is of one kind")
        self.assertEqual([n for _, _, n in s6.KINDS], [0, 2, 1, None])


class TheProgram(unittest.TestCase):
    def test_it_names_no_database_and_writes_nothing(self) -> None:
        text = (ROOT / "host" / "located_s6.py").read_text()
        imported = {a.name for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(ast.parse(text)) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imported, {"__future__", "hashlib", "json", "re", "struct", "sys", "functools", "pathlib", "bramp_states", "located"})
        for word in ("prjxray", "segbits", "tilegrid", "import grade", "write_text", "write_bytes", "open(", "subprocess", ".bit\"", "nets.json", "database("):
            self.assertNotIn(word, text.lower(), word)

    def test_everything_it_reads_is_stored(self) -> None:
        paths = [p for _, p, _ in located.MEASURED] + [p for _, p, _, _ in located.RULES] + [p for _, p in s6.TABLES + s6.WRITES + s6.NO_PROBE] + [g[0] for g in s6.GRADES]
        paths += [s6.BRAM_GRADE[0], s6.SEARCH, s6.CHECK_WORD, located.CENSUS]
        self.assertEqual([str(p) for p in paths if not p.is_file()], [])
        self.assertEqual(len(set(paths)), 6 + 3 + 2 + 2 + 2 + 3 + 4)

    def test_the_command_prints_the_count_and_nothing_else(self) -> None:
        said, errors = io.StringIO(), io.StringIO()
        with mock.patch.object(s6, "read_stored", world), contextlib.redirect_stdout(said), contextlib.redirect_stderr(errors):
            rc = s6.main(["located_s6.py"])
        self.assertEqual((rc, errors.getvalue(), said.getvalue()), (0, "", json.dumps(s6.count(world()), indent=1) + "\n"))

    def test_what_is_refused_is_said_and_nothing_is_counted(self) -> None:
        def other() -> dict:
            w = world()
            w["grades"][2]["in_a_column_the_rule_names"]["sites"] = 13
            return w
        for stored, message in ((other, "no count: the stored grade of the rule of ordinary LUTs at SLICEL sites (S5.2) compared 3584 place(s) at 13 site(s); the rule gives 3584 at the 14 "
                                        "site(s) of its columns that its own descriptions did not measure: the grade is of another set\n"),
                                (mock.Mock(side_effect=FileNotFoundError("no such file: x")), "no count: no such file: x\n")):
            said, errors = io.StringIO(), io.StringIO()
            with mock.patch.object(s6, "read_stored", stored), contextlib.redirect_stdout(said), contextlib.redirect_stderr(errors):
                rc = s6.main(["located_s6.py"])
            self.assertEqual((rc, said.getvalue(), errors.getvalue()), (1, "", message))


class TheStoredFiles(unittest.TestCase):
    """What is stored, and no made-up device: the count of 2026-12-29 (evidence/s6_count_2026-12-29/)."""

    def test_the_stored_count_is_what_the_command_prints(self) -> None:
        said, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(errors):
            rc = s6.main(["located_s6.py"])
        self.assertEqual((rc, errors.getvalue()), (0, ""))
        self.assertEqual(said.getvalue(), STORED.read_bytes().decode())

    def test_what_the_stored_count_says(self) -> None:
        d = json.loads(STORED.read_text())
        m, s, a = d["located_by_measurement"], d["said_by_a_rule_and_not_measured"], d["apart_and_located_nowhere"]
        self.assertEqual((d["over"]["frames"], d["over"]["bits"], {t: r["bits"] for t, r in d["over"]["by_block_type"].items()}), (5144, 16625408, {"0": 12488448, "1": 4136960}))
        self.assertEqual((m["bits"], {t: r["bits"] for t, r in m["by_block_type"].items()}), (2274800, {"0": 62960, "1": 2211840}))
        self.assertEqual([(r["places"], r["counted_here"]) for r in m["by_description"]],
                         [(256, 256), (28160, 27904), (256, 256), (8, 8), (1776, 1768), (32768, 32768), (2211840, 2211840), (2211840, 0)])
        self.assertEqual((s["places"], s["borne_out_by_the_database"], s["differing_from_the_database"], s["not_held_to_the_database"]), (825040, 825040, 0, 0))
        self.assertEqual([(r["places_it_gives"], r["places_at_them"], r["places_said_and_not_measured"]) for r in s["by_rule"]],
                         [(281600, 28160, 253184), (17600, 1776, 15824), (588800, 32768, 556032)])
        self.assertEqual((d["the_check_bits"]["bits"], {t: r["bits"] for t, r in d["the_check_bits"]["by_block_type"].items()}), (66872, {"0": 50232, "1": 16640}))
        needs, follow = a["the_bit_a_write_to_block_ram_needs"], a["bits_that_changed_and_follow_no_probe"]
        ones, sent = needs["places_that_are_no_cell_and_read_one_in_every_reading"], needs["sent_other_than_it_reads_in_a_write_that_was_kept"]
        self.assertEqual((ones["places"], sent["places"], sent["of_them_among_those_that_read_one"]), (7680, 66, 66))
        self.assertEqual([(r["places"], r["counted_here"], r["writes_that_were_kept"]) for r in sent["by_product"]], [(1, 1, 4), (7, 7, 14), (60, 58, 960)])
        others = a["the_other_bits_between_two_memories"]["places"]
        changed, restless = follow["changed_and_the_same_at_every_capture"]["places"], follow["other_between_two_captures_of_one_state"]["places"]
        self.assertEqual((a["the_other_bits_between_two_memories"]["bits_asked"], others, changed, restless), (32, 31, 176, 12))
        two = d["one_place_in_two_parts"]
        self.assertEqual((two["pairs_of_parts_held"], [(r["parts"], r["places"]) for r in two["pairs_that_share_a_place"]]),
                         (21, [(["changed at a capture and the same at every capture", "other between two captures of one state"], 2)]))
        self.assertEqual((d["in_no_part"]["bits"], {t: r["bits"] for t, r in d["in_no_part"]["by_block_type"].items()}), (13450799, {"0": 11550030, "1": 1900769}))
        parts = m["bits"] + s["places"] + d["the_check_bits"]["bits"] + ones["places"] + others + changed + restless
        self.assertEqual(parts - 2 + d["in_no_part"]["bits"], d["over"]["bits"], "every bit is in one part, or in none, but for two places that are in two")
        self.assertEqual([(r["in_the_part_as_the_database_has_it"], r["located_by_measurement"], r["said_by_a_rule_and_borne_out_by_the_database"], r["with_no_place"]) for r in d["by_kind"]["kinds"]],
                         [(384000, 28416, 253184, 102400), (742400, 32768, 556032, 153600), (35200, 1776, 15824, 17600), (2211840, 2211840, 0, 0)])

    def test_the_stored_count_beside_that_of_2026_12_21(self) -> None:
        """The older count has the same bits by measurement, and says 256 more of the rules: it counted by sites, and those 256 S2.4 had measured."""
        old, new = json.loads(STORED_BEFORE.read_text()), json.loads(STORED.read_text())
        m, s = old["located_by_measurement"], old["said_by_a_rule_and_not_measured"]
        rules = new["said_by_a_rule_and_not_measured"]
        self.assertEqual(m["bits"], new["located_by_measurement"]["by_block_type"]["0"]["bits"])
        self.assertEqual([(r["places"], r["counted_here"]) for r in m["by_description"]], [(r["places"], r["counted_here"]) for r in new["located_by_measurement"]["by_description"][:6]])
        self.assertEqual([r["places_said_and_not_measured"] for r in s["by_rule"]], [r["places_at_those"] for r in rules["by_rule"]])
        self.assertEqual((s["places"], s["places"] - rules["places"]), (rules["counted_by_sites_as_on_2026_12_21"], 256))
        self.assertEqual([r["of_those_measured_by_another_description"] for r in rules["by_rule"]],
                         [{"places": 256, "by_description": {"places of the shift registers (S2.4)": 256}, "at_the_sites": ["SLICE_X34Y70"]}] + 2 * [{"places": 0, "by_description": {}, "at_the_sites": []}])
        self.assertEqual(old["the_check_bits"]["bits"], new["the_check_bits"]["by_block_type"]["0"]["bits"])

    def test_the_places_of_the_shift_registers_are_those_the_rule_of_the_lut_ram_gives(self) -> None:
        """At the one site where another description measured what a rule says. S2.4 found these places before there was a
        rule; the first form of the rule was read from this site and one more (docs/s2_plan.md, section 52)."""
        gives = s6.lut_ram_rule(json.loads(located.RULES[0][1].read_text()), s6.columns(json.loads(located.CENSUS.read_text())))["SLICE_X34Y70"]
        _, path, how = located.MEASURED[2]
        measured = located.places_of(json.loads(path.read_text()), how)
        self.assertEqual((path.parent.name, len(measured), len(gives)), ("s2_4b_17A6_2026-11-23", 256, 256))
        self.assertEqual(set(gives), set(measured))


if __name__ == "__main__":
    unittest.main()
