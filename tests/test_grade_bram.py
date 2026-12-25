"""The grader of block RAM (host/grade_bram.py; docs/bram_plan.md, sections 34 and 35). The database here is made up
by the test, and so is the device: the comparison has to say "agrees" and "differs" correctly whatever the database
holds. The files are in the form section 34 expects of the database's, which had not been seen when this was written.

The made-up device: two columns of sites, X0 in tiles of the type BRAM_L (two tiles) and X1 in tiles of the type
BRAM_R (one tile). A tile holds two halves, RAMB18_XxY(2y) and RAMB18_XxY(2y + 1), and the site of 36 Kb they make;
it has 128 frames of block type 1 and ten words of each from word 10 y. The 36,864 cells of a tile lie in its frames
and words by SPOT, which is no order of the address; bit 145 of the tile — word 4, bit 17 — and fifteen about it hold
no cell.
"""
from __future__ import annotations

import ast
import contextlib
import copy
import functools
import hashlib
import io
import json
import struct
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import grade_bram as G  # noqa: E402

TYPE = {0: "BRAM_L", 1: "BRAM_R"}                        # the type of tile by the column of sites
TILES = {0: 2, 1: 1}                                     # tiles in a column of sites
COLUMN = {0: 2, 1: 3}                                    # the column of frames, of block type 1
CELLS = 1024 * 18                                        # of a half
HALVES = [f"RAMB18_X{x}Y{y}" for x in TYPE for y in range(2 * TILES[x])]
SITES = [f"RAMB36_X{x}Y{y}" for x in TYPE for y in range(TILES[x])]
N = len(HALVES) * CELLS


def far(x: int, frame: int, block: int = 1) -> int:
    return block << 23 | COLUMN[x] << 7 | frame


def spot(k: int, a: int, b: int, mul: int = 13) -> tuple[int, int]:
    """Frame of the tile and bit of the tile of a cell of the tile's half k: written here on its own."""
    m = ((k * CELLS + a * 18 + b) * mul + 7) % (2 * CELLS)
    return m % 128, m // 128 + (16 if m // 128 >= 144 else 0)


def truth(half: str, a: int, b: int) -> tuple[int, int, int]:
    """Where the made-up device has that cell: frame address, word, bit."""
    x, y = G.xy(half)
    f, t = spot(y % 2, a, b)
    return far(x, f), 10 * (y // 2) + t // 32, t % 32


@functools.lru_cache(maxsize=None)
def cells_of_a_tile(mul: int = 13) -> tuple:
    """(half of the tile, address, bit, the line's name after the type, frame, bit of the tile), in the files' order."""
    out = []
    for k in (0, 1):
        for yy in range(64):
            for n in range(256):
                a, b = 16 * yy + n // 16, n % 16
                out.append((k, a, b, f"RAMB18_Y{k}.INIT_{yy:02X}[{n:03d}]", *spot(k, a, b, mul)))
        for yy in range(8):
            for n in range(256):
                a, b = 128 * yy + n // 2, 16 + n % 2
                out.append((k, a, b, f"RAMB18_Y{k}.INITP_{yy:02X}[{n:03d}]", *spot(k, a, b, mul)))
    return tuple(out)


def texts(bang=(), without=(), more=(), other=("RAMB18_Y0.DOA_REG 27_100", "RAMB18_Y1.DOA_REG 27_101", "BRAM_ADDRARDADDRL12.BRAM_IMUX_ADDR5 25_040 !26_041"),
          name=lambda s: s, mul: int = 13, types=("BRAM_L", "BRAM_R"), also=None) -> dict[str, dict[str, str]]:
    """The made-up files: for a type of tile its lines of content in one file and its other lines in another."""
    out = {}
    for t in types:
        rows = [f"{t}.{name(line)} {'!' if (k, a, b) in bang else ''}{f:03d}_{bit:03d}" for k, a, b, line, f, bit in cells_of_a_tile(mul) if (k, a, b) not in without]
        rows += [f"{t}.{line}" for line in more]
        out[t] = {f"segbits_{t.lower()}.block_ram.db": "\n".join(rows) + "\n", f"segbits_{t.lower()}.db": "".join(f"{t}.{line}\n" for line in other)}
        out[t].update(also or {})
    return out


def grid(without_sites: tuple[str, ...] = (), entries=("BLOCK_RAM", "CLB_IO_CLK"), more_entries=None) -> dict:
    tiles = {"CLBL_X9Y0": {"bits": {"CLB_IO_CLK": {"baseaddr": "0x00000480", "frames": 36, "offset": 0, "words": 2}}, "sites": {"SLICE_X9Y0": "SLICEL"}, "type": "CLBL"}}
    for x, t in TYPE.items():
        for y in range(TILES[x]):
            sites = {f"RAMB18_X{x}Y{2 * y}": "FIFO18E1", f"RAMB18_X{x}Y{2 * y + 1}": "RAMB18E1", f"RAMB36_X{x}Y{y}": "RAMBFIFO36E1"}
            bits = {entries[1]: {"baseaddr": f"0x{far(x, 0, 0):08X}", "frames": 28, "offset": 10 * y, "words": 10},
                    entries[0]: {"baseaddr": f"0x{far(x, 0):08X}", "frames": 128, "offset": 10 * y, "words": 10}}
            bits.update(more_entries or {})
            tiles[f"{t}_X{x}Y{y}"] = {"bits": bits, "sites": {s: v for s, v in sites.items() if s not in without_sites}, "type": t}
    return tiles


@functools.lru_cache(maxsize=None)
def the_database() -> G.Database:
    return G.Database(grid(), texts())


def database(without_sites: tuple[str, ...] = (), entries=("BLOCK_RAM", "CLB_IO_CLK"), more_entries=None, **how) -> G.Database:
    return G.Database(grid(without_sites, entries, more_entries), texts(**how))


FRAMES = sorted(far(x, f) for x in TYPE for f in range(128))
INDEX = {f: i for i, f in enumerate(FRAMES)}


def packed(p: tuple[int, int, int] | None, inverted: bool = False) -> bytes:
    return struct.pack("<I", 0xFFFFFFFF if p is None else INDEX[p[0]] << 13 | (32 * p[1] + p[2]) << 1 | inverted)


def raw_of(names: list[str], width: int, where) -> bytes:
    return b"".join(packed(where(n, a, b)) for n in names for a in range(1024) for b in range(width))


def of_a_site(site: str, a: int, b: int) -> tuple[int, int, int]:
    """Where the made-up device has bit b of the word of a site of 36 Kb: bit b // 2 of its half b % 2."""
    x, y = G.xy(site)
    return truth(f"RAMB18_X{x}Y{2 * y + b % 2}", a, b // 2)


RAW_B = raw_of(HALVES, 18, truth)
RAW_A = raw_of(SITES, 36, of_a_site)


def described_b(names: list[str] | None = None, raw: bytes | None = None, where=None) -> dict:
    names = names or HALVES
    raw = raw if raw is not None else RAW_B if names == HALVES and where is None else raw_of(names, 18, where or truth)
    cells = [f"at[{i}].ram" for i in range(len(names))]
    return {"table": {"words": 1024, "width": 18, "halves": list(names), "frames": [f"{f:#010x}" for f in FRAMES], "table": {"file": "table.bin"}}, "raw": raw,
            "design": {"ram": {"words": 1024, "width": 18, "data_bits": 16, "halves": [{"half": i, "name": n, "cell": c} for i, (n, c) in enumerate(zip(names, cells))]}},
            "build": {"memory_primitives": {c: {"site": n, "primitive": "RAMB18E1"} for n, c in zip(names, cells)}}}


def described_a(raw: bytes | None = None) -> dict:
    cells = [f"at[{i}].ram" for i in range(len(SITES))]
    return {"table": {"words": 1024, "width": 36, "sites": list(SITES), "frames": [f"{f:#010x}" for f in FRAMES], "table": {"file": "table.bin"}}, "raw": RAW_A if raw is None else raw,
            "design": {"ram": {"words": 1024, "width": 36, "data_bits": 32, "sites": [{"site": i, "name": n, "cell": c} for i, (n, c) in enumerate(zip(SITES, cells))]}},
            "build": {"memory_primitives": {c: {"site": n, "primitive": "RAMB36E1"} for n, c in zip(SITES, cells)}}}


def the_halves() -> dict:
    return {"the_two_designs_on_one_another": {
        "sites": [{"site": s, "halves": [f"RAMB18_X{G.xy(s)[0]}Y{2 * G.xy(s)[1] + k}" for k in (0, 1)]} for s in SITES],
        "rule": [{"bit_of_the_site": b, "which_half": b % 2, "address_less_the_site_s": 0, "bit_of_the_half": b // 2} for b in range(36)]}}


def the_candidates() -> dict:
    return {"frames_with_candidates": {f"{f:#010x}": 288 for f in FRAMES}, "what_else_the_frames_hold": {"in_how_many_frames_by_place": {"word 4, bit 17": 256, "word 14, bit 17": 128}}}


def graded(db=None, b=None, a=None, halves=None, candidates=None) -> dict:
    return G.grade(db or the_database(), b or described_b(), a or described_a(), halves or the_halves(), candidates or the_candidates())


def poked(raw: bytes, n: int, entry: bytes) -> bytes:
    return raw[:4 * n] + entry + raw[4 * n + 4:]


def cell(half: int, a: int, b: int, width: int = 18) -> int:
    return (half * 1024 + a) * width + b


FREE = (far(0, 5), 4, 17)                                 # a place of the made-up device that holds no cell


class TheCells(unittest.TestCase):
    def test_where_the_description_is_the_database_s_everything_agrees(self) -> None:
        g = graded()
        c = g["cells"]
        self.assertEqual((c["entries"], c["halves"], c["agree"], c["differ"], c["differences"], c["cells_the_database_has_no_line_for"], c["cells_the_table_has_no_place_for"],
                          c["halves_the_database_does_not_have"]), (N, 6, N, 0, [], 0, 0, []))
        self.assertEqual(c["halves_compared"], {"halves": 6, "every place agrees": 6, "the same places in another order": 0, "the places of the tile's other half": 0, "neither": 0})
        self.assertEqual(c["by_data_and_parity"], {"data": {"cells": N * 16 // 18, "agree": N * 16 // 18}, "parity": {"cells": N // 9, "agree": N // 9}})
        self.assertEqual(c["by_column_of_sites"], {"0": {"cells": 4 * CELLS, "agree": 4 * CELLS}, "1": {"cells": 2 * CELLS, "agree": 2 * CELLS}})
        self.assertEqual(c["by_type_of_tile_and_half"], {"BRAM_L.RAMB18_Y0": {"cells": 2 * CELLS, "agree": 2 * CELLS}, "BRAM_L.RAMB18_Y1": {"cells": 2 * CELLS, "agree": 2 * CELLS},
                                                          "BRAM_R.RAMB18_Y0": {"cells": CELLS, "agree": CELLS}, "BRAM_R.RAMB18_Y1": {"cells": CELLS, "agree": CELLS}})
        self.assertEqual((g["differs"], len(g["agrees"]), len(g["not_compared"]), g["names_that_do_not_fit_the_builds"], c["orders_in_which_a_half_s_places_would_be_the_database_s"]),
                         ([], 6, 6, [], {}))
        self.assertEqual(g["agrees"][0], f"the cells of the halves: {N} of {N} of 6 halves lie where the database puts that cell of that half")

    def test_one_cell_elsewhere_is_one_difference_and_is_shown(self) -> None:
        g = graded(b=described_b(raw=poked(RAW_B, cell(3, 700, 17), packed(FREE))))
        c = g["cells"]
        self.assertEqual((c["agree"], c["differ"], c["halves_compared"]["neither"], c["halves_compared"]["every place agrees"]), (N - 1, 1, 1, 5))
        self.assertEqual(c["differences"], [{"half": "RAMB18_X0Y3", "address": 700, "bit": 17, "the_description": G.said(FREE), "the_database": G.said(truth("RAMB18_X0Y3", 700, 17))}])
        self.assertEqual((c["by_data_and_parity"]["parity"], c["by_data_and_parity"]["data"]["agree"]), ({"cells": N // 9, "agree": N // 9 - 1}, N * 16 // 18))
        self.assertEqual((c["by_column_of_sites"]["0"]["agree"], c["by_type_of_tile_and_half"]["BRAM_L.RAMB18_Y1"]["agree"]), (4 * CELLS - 1, 2 * CELLS - 1))
        self.assertEqual(len(g["differs"]), 3, "the cells; the two tables, which no longer count alike; and the database's line that has no place of the table now")
        self.assertEqual(g["differs"][0], f"the cells of the halves: {N - 1} of {N} of 6 halves lie where the database puts that cell of that half; 1 do not")

    def test_many_differences_are_counted_and_only_some_are_shown(self) -> None:
        g = graded(b=described_b(where=lambda n, a, b: truth(n, a, b ^ 1) if n == HALVES[1] and a < 40 else truth(n, a, b)))
        c = g["cells"]
        self.assertEqual((c["differ"], len(c["differences"]), c["differences"][0]["address"], c["differences"][-1]["bit"]), (40 * 18, G.SHOWN, 0, G.SHOWN - 1))

    def test_two_cells_changed_about_are_the_same_places_in_another_order_and_by_none_named(self) -> None:
        raw = poked(poked(RAW_B, cell(2, 5, 0), packed(truth(HALVES[2], 9, 3))), cell(2, 9, 3), packed(truth(HALVES[2], 5, 0)))
        g = graded(b=described_b(raw=raw))
        c = g["cells"]
        self.assertEqual((c["differ"], c["halves_compared"]["the same places in another order"], c["orders_in_which_a_half_s_places_would_be_the_database_s"]), (2, 1, {"none of those named": 1}))
        self.assertIn("the numbering of the cells: 1 half(s) have the database's places in another order", g["differs"])
        self.assertEqual(g["lines"]["at_no_place_of_the_table"], 0, "every place of the database is still a place of the table")

    def test_an_order_that_is_named_is_a_difference_and_is_named(self) -> None:
        for name, where, differ in (("the address counted from the other end", lambda n, a, b: truth(n, 1023 - a, b), CELLS),
                                    ("the bits of a word counted from the other end", lambda n, a, b: truth(n, a, 17 - b), CELLS),
                                    ("the two parity bits of a word counted before its data bits", lambda n, a, b: truth(n, a, (b + 16) % 18), CELLS)):
            with self.subTest(name):
                g = graded(b=described_b(where=lambda n, a, b: where(n, a, b) if n == HALVES[4] else truth(n, a, b)))
                c = g["cells"]
                self.assertEqual((c["differ"], c["halves_compared"]["the same places in another order"], c["orders_in_which_a_half_s_places_would_be_the_database_s"]), (differ, 1, {name: 1}))
                self.assertIn(f"the numbering of the cells: 1 half(s) have the database's places in another order, and would agree with {name}", g["differs"])
        about = raw_of(HALVES[:1], 18, lambda n, a, b: truth(n, 1023 - a, b))
        about = poked(poked(about, cell(0, 5, 0), about[4 * cell(0, 9, 3):][:4]), cell(0, 9, 3), about[4 * cell(0, 5, 0):][:4])
        c = graded(b=described_b(raw=about + RAW_B[len(about):]))["cells"]
        self.assertEqual(c["orders_in_which_a_half_s_places_would_be_the_database_s"], {"none of those named": 1}, "an order is named only where every cell agrees under it")

    def test_a_half_at_the_places_of_the_tile_s_other_half(self) -> None:
        g = graded(b=described_b(where=lambda n, a, b: truth(HALVES[n == HALVES[0]], a, b) if n in HALVES[:2] else truth(n, a, b)))
        c = g["cells"]
        self.assertEqual((c["differ"], c["halves_compared"]["the places of the tile's other half"], c["halves_compared"]["every place agrees"]), (2 * CELLS, 2, 4))
        g = graded(b=described_b(where=lambda n, a, b: truth(HALVES[2] if n == HALVES[0] else n, a, b)))
        self.assertEqual(g["cells"]["halves_compared"]["neither"], 1, "the places of a half of another tile are not those of the tile's other half")

    def test_bits_counted_from_the_other_end_are_not_taken_as_agreement(self) -> None:
        def turned(n, a, b):
            f, w, bit = truth(n, a, b)
            return f, w, 31 - bit
        g = graded(b=described_b(where=turned))
        c = g["cells"]
        self.assertEqual((c["agree"], c["differ"]), (0, N))
        self.assertEqual(c["entries_that_would_agree_under_another_reading_of_the_database"]["the bits of a word counted from the other end"], N)
        self.assertEqual(c["entries_that_would_agree_under_another_reading_of_the_database"]["the words of a frame counted from the other end"], 0)
        self.assertTrue(g["differs"])

    def test_read_another_way_nothing_would_agree(self) -> None:
        self.assertEqual(set(graded()["cells"]["entries_that_would_agree_under_another_reading_of_the_database"].values()), {0})

    def test_a_half_the_database_does_not_have(self) -> None:
        g = graded(db=database(without_sites=("RAMB18_X1Y1",)))
        c = g["cells"]
        self.assertEqual((c["halves_the_database_does_not_have"], c["differ"], c["cells_the_database_has_no_line_for"], c["by_type_of_tile_and_half"]["no such site in the database"]),
                         (["RAMB18_X1Y1"], CELLS, CELLS, {"cells": CELLS, "agree": 0}))
        self.assertEqual(c["differences"][0]["the_database"], "nothing")

    def test_a_cell_the_database_has_no_line_for(self) -> None:
        g = graded(db=database(without=((1, 3, 16),)))
        c = g["cells"]
        self.assertEqual((c["differ"], c["cells_the_database_has_no_line_for"], [(d["half"], d["address"], d["bit"]) for d in c["differences"]]),
                         (3, 3, [("RAMB18_X0Y1", 3, 16), ("RAMB18_X0Y3", 3, 16), ("RAMB18_X1Y1", 3, 16)]))
        self.assertEqual((g["sense"]["not_compared"], g["lines"]["places_of_the_table_no_line_names"], g["lines"]["at_no_place_of_the_table"]), (3, 3, 0))
        self.assertTrue(any(d.startswith("the sense") and d.endswith("; 3 have no line") for d in g["differs"]))
        self.assertTrue(any(d.startswith("the other way round") and d.endswith("; 3 places of the table have no line") for d in g["differs"]))

    def test_a_cell_the_table_has_no_place_for(self) -> None:
        g = graded(b=described_b(raw=poked(RAW_B, cell(0, 0, 0), packed(None))))
        c = g["cells"]
        self.assertEqual((c["differ"], c["cells_the_table_has_no_place_for"], c["differences"][0]["the_description"], c["halves_compared"]["neither"]), (1, 1, "nothing", 1))
        g = graded(b=described_b(raw=RAW_B[:-8]))
        self.assertEqual((g["cells"]["differ"], g["cells"]["cells_the_table_has_no_place_for"]), (2, 2), "a table that is short of two cells")
        self.assertTrue(any(d.startswith("the other way round") and "; 2 do not" in d for d in g["differs"]), "the database's two lines have no place of the table")
        self.assertEqual((g["lines"]["at_no_place_of_the_table"], g["lines"]["places_of_the_table_no_line_names"]), (2, 0))
        g = graded(db=database(without=((0, 0, 0),)), b=described_b(raw=poked(RAW_B, cell(0, 0, 0), packed(None))))
        self.assertEqual((g["cells"]["agree"], g["cells"]["differ"]), (N - 3, 3), "no place and no line is no agreement")

    def test_a_name_in_the_table_that_is_not_the_build_s(self) -> None:
        b = described_b()
        b["table"]["halves"][1], b["table"]["halves"][0] = b["table"]["halves"][:2]
        g = graded(b=b)
        self.assertEqual(g["names_that_do_not_fit_the_builds"], ["memory 0: the table names RAMB18_X0Y1, the build placed it at RAMB18_X0Y0",
                                                                 "memory 1: the table names RAMB18_X0Y0, the build placed it at RAMB18_X0Y1"])
        self.assertEqual((g["cells"]["agree"], g["differs"]), (N, ["a table names a memory otherwise than the build's record at 2 place(s)"]),
                         "the site is the build's and not the table's: every cell agrees, and the names are said")

    def test_a_memory_the_build_has_no_record_of_and_a_list_that_is_short(self) -> None:
        b = described_b()
        del b["build"]["memory_primitives"]["at[2].ram"]
        self.assertEqual(graded(b=b)["names_that_do_not_fit_the_builds"], ["memory 2: the build has no record of its cell"])
        a = described_a()
        a["design"]["ram"]["sites"].pop()
        g = graded(a=a)
        self.assertEqual((g["names_that_do_not_fit_the_builds"], g["sites"]["sites"]), (["the table lists 3 memories and the design's record 2"], 2))

    def test_the_entry_of_block_type_1_is_taken_by_its_address_and_not_by_its_name(self) -> None:
        self.assertEqual(graded(db=database(entries=("CLB_IO_CLK", "BLOCK_RAM")))["cells"]["agree"], N, "the names of the two entries changed about")
        self.assertEqual(graded(db=database(entries=("B", "A")))["cells"]["agree"], N)
        two = database(more_entries={"ANOTHER": {"baseaddr": f"0x{far(1, 0):08X}", "frames": 128, "offset": 0, "words": 10}})
        c = graded(db=two)["cells"]
        self.assertEqual((c["agree"], c["cells_the_database_has_no_line_for"]), (0, N), "two entries of block type 1: neither is taken")
        none = database(more_entries={"ANOTHER": {"baseaddr": f"0x{far(1, 0, 2):08X}", "frames": 128, "offset": 0, "words": 10}})
        self.assertEqual(graded(db=none)["cells"]["agree"], N, "an entry of another block type is passed by")

    def test_the_number_of_a_cell_by_the_values_of_the_primitive(self) -> None:
        self.assertEqual([G.cell_of("INIT", 0, 0), G.cell_of("INIT", 0, 15), G.cell_of("INIT", 0, 16), G.cell_of("INIT", 1, 16), G.cell_of("INIT", 0x3F, 255)],
                         [(0, 0), (0, 15), (1, 0), (17, 0), (1023, 15)])
        self.assertEqual([G.cell_of("INITP", 0, 0), G.cell_of("INITP", 0, 1), G.cell_of("INITP", 0, 2), G.cell_of("INITP", 1, 3), G.cell_of("INITP", 7, 255)],
                         [(0, 16), (0, 17), (1, 16), (129, 17), (1023, 17)])
        self.assertEqual([G.cell_of("INIT", 0x40, 0), G.cell_of("INITP", 8, 0), G.cell_of("INIT", 0, 256), G.cell_of("INITP", 0, 256)], [None] * 4)
        every = {G.cell_of(v, yy, n) for v, rows in (("INIT", 64), ("INITP", 8)) for yy in range(rows) for n in range(256)}
        self.assertEqual(every, {(a, b) for a in range(1024) for b in range(18)}, "each cell of a half once")

    def test_a_design_that_is_not_of_such_a_memory(self) -> None:
        self.assertEqual(graded()["the_memory"], {"words": 1024, "width": 18, "data_bits": 16, "as_the_grader_takes_it": True})
        for key, value in (("words", 2048), ("width", 9), ("data_bits", 8)):
            b = described_b()
            b["design"]["ram"][key] = value
            g = graded(b=b)
            self.assertFalse(g["the_memory"]["as_the_grader_takes_it"], key)
            self.assertTrue(any(d.startswith("the memory: the design's record is not of words of 16 data bits") for d in g["differs"]), key)

    def test_the_table_is_read_as_it_says_it_is_stored(self) -> None:
        place, inverted = G.reader({"frames": ["0x00800100", "0x00800105"]}, struct.pack("<4I", 1 << 13 | (32 * 7 + 30) << 1 | 1, 0xFFFFFFFF, 2 << 13, (32 * 100 + 31) << 1))
        self.assertEqual([place(n) for n in range(5)], [(0x00800105, 7, 30), None, None, (0x00800100, 100, 31), None])
        self.assertEqual([inverted(n) for n in range(5)], [True, False, False, False, False])


class TheSense(unittest.TestCase):
    def test_no_cell_inverted_and_no_line_marked(self) -> None:
        s = graded()["sense"]
        self.assertEqual((s["cells"], s["compared"], s["agree"], s["differ"], s["not_compared"], s["cells_the_description_has_inverted"], s["lines_marked"], s["differences"]), (N, N, N, 0, 0, 0, 0, []))

    def test_a_line_marked_with_the_database_s_bang_at_a_cell_that_is_not_inverted(self) -> None:
        g = graded(db=database(bang=((0, 2, 1),)))
        s = g["sense"]
        self.assertEqual((s["agree"], s["differ"], s["lines_marked"], s["differences"][0]), (N - 3, 3, 3, {"half": "RAMB18_X0Y0", "address": 2, "bit": 1, "the_description_has_it_inverted": False,
                                                                                                        "the_database_marks_its_line": True}))
        self.assertEqual((g["cells"]["agree"], len(g["differs"])), (N, 1), "the place agrees; the sense does not")

    def test_a_cell_the_description_has_inverted_at_a_line_that_is_not_marked(self) -> None:
        g = graded(b=described_b(raw=poked(RAW_B, cell(5, 1, 9), packed(truth(HALVES[5], 1, 9), True))))
        s = g["sense"]
        self.assertEqual((s["differ"], s["cells_the_description_has_inverted"], s["lines_marked"], s["differences"][0]["half"], g["cells"]["agree"]), (1, 1, 0, "RAMB18_X1Y1", N))

    def test_inverted_and_marked_agree(self) -> None:
        raw = RAW_B
        for h in (0, 2, 4):
            raw = poked(raw, cell(h, 2, 1), packed(truth(HALVES[h], 2, 1), True))
        g = graded(db=database(bang=((0, 2, 1),)), b=described_b(raw=raw))
        self.assertEqual((g["sense"]["agree"], g["sense"]["differ"], g["sense"]["lines_marked"], g["sense"]["cells_the_description_has_inverted"], g["differs"]), (N, 0, 3, 3, []))


class TheSites(unittest.TestCase):
    def test_through_the_rule_the_sites_count_as_the_halves_do(self) -> None:
        g = graded()
        s = g["sites"]
        self.assertEqual((s["entries"], s["sites"], s["agree"], s["differ"], s["differences"], s["sites_the_rule_names_no_halves_for"], s["bits_of_a_word_the_rule_says_nothing_of"]), (N, 3, N, 0, [], [], []))
        self.assertIn(f"the two tables count alike: {N} of {N} through the rule, {N} of {N} of the halves", g["agrees"])

    def test_one_cell_of_a_site_elsewhere(self) -> None:
        g = graded(a=described_a(raw=poked(RAW_A, cell(1, 8, 35, 36), packed(FREE))))
        s = g["sites"]
        self.assertEqual((s["agree"], s["differ"], s["differences"]), (N - 1, 1, [{"site": "RAMB36_X0Y1", "address": 8, "bit": 35, "the_description": G.said(FREE),
                                                                                  "the_database_by_the_rule": G.said(truth("RAMB18_X0Y3", 8, 17))}]))
        self.assertEqual(len(g["differs"]), 2, "the sites; and the two tables, which do not count alike")
        self.assertEqual(g["cells"]["agree"], N)

    def test_another_rule_another_place(self) -> None:
        for change, agree in ((lambda e: e.update(which_half=1 - e["which_half"]), 0), (lambda e: e.update(address_less_the_site_s=1), 0),
                              (lambda e: e.update(bit_of_the_half=17 - e["bit_of_the_half"]), 0)):
            h = the_halves()
            for e in h["the_two_designs_on_one_another"]["rule"]:
                change(e)
            self.assertEqual(graded(halves=h)["sites"]["agree"], agree)
        h = the_halves()
        h["the_two_designs_on_one_another"]["rule"][7].update(bit_of_the_half=4)
        self.assertEqual(graded(halves=h)["sites"]["differ"], 3 * 1024, "one bit of the word by another bit of the half: that bit of every word of every site")

    def test_the_address_the_rule_adds_is_added(self) -> None:
        h = the_halves()
        for e in h["the_two_designs_on_one_another"]["rule"]:
            e.update(address_less_the_site_s=1)
        shifted = raw_of(SITES, 36, lambda s, a, b: of_a_site(s, (a + 1) % 1024, b))
        self.assertEqual(graded(halves=h, a=described_a(raw=shifted))["sites"]["agree"], N - 3 * 36, "all but the last word of each site, which the rule puts beyond the half")

    def test_a_site_the_rule_names_no_halves_for_and_a_bit_it_says_nothing_of(self) -> None:
        h = the_halves()
        h["the_two_designs_on_one_another"]["sites"].pop(0)
        g = graded(halves=h)
        self.assertEqual((g["sites"]["sites_the_rule_names_no_halves_for"], g["sites"]["differ"], g["sites"]["differences"][0]["the_database_by_the_rule"]), (["RAMB36_X0Y0"], 36 * 1024, "nothing"))
        g = graded(halves=h, a=described_a(raw=poked(RAW_A, 0, packed(None))))
        self.assertEqual(g["sites"]["differ"], 36 * 1024, "no place and nothing by the rule is no agreement")
        h = the_halves()
        h["the_two_designs_on_one_another"]["rule"].pop(30)
        g = graded(halves=h)
        self.assertEqual((g["sites"]["bits_of_a_word_the_rule_says_nothing_of"], g["sites"]["differ"]), ([30], 3 * 1024))


class TheLines(unittest.TestCase):
    def test_every_line_of_content_is_at_a_place_of_the_table(self) -> None:
        g = graded()
        r = g["lines"]
        self.assertEqual((r["halves_the_database_has"], r["halves_the_database_has_and_the_table_has_not"], r["lines_of_content"], r["at_a_place_of_the_table"], r["at_no_place_of_the_table"],
                          r["the_first_of_those"], r["at_a_place_another_line_has"], r["places_of_the_table"], r["places_of_the_table_no_line_names"]), (6, [], N, N, 0, [], 0, N, 0))
        self.assertEqual(r["passed_by"], {"lines_of_content_with_more_or_fewer_than_one_bit": 0, "lines_of_content_numbered_beyond_a_memory": 0, "cells_that_two_lines_put_at_two_places": 0,
                                          "lines_of_content_for_a_half_the_tile_has_not": 0})
        self.assertEqual(r["lines_used_by_file"], {"segbits_bram_l.block_ram.db": 2 * CELLS, "segbits_bram_l.db": 0, "segbits_bram_r.block_ram.db": 2 * CELLS, "segbits_bram_r.db": 0})
        self.assertIn(f"the other way round: {N} of the database's {N} lines of content for 6 halves lie at a place of the table", g["agrees"])

    def test_a_table_that_lacks_a_half(self) -> None:
        g = graded(b=described_b(names=HALVES[:5]))
        r = g["lines"]
        self.assertEqual((r["halves_the_database_has_and_the_table_has_not"], r["lines_of_content"], r["at_a_place_of_the_table"], r["at_no_place_of_the_table"], len(r["the_first_of_those"]),
                          r["places_of_the_table"]), (["RAMB18_X1Y1"], N, N - CELLS, CELLS, G.SHOWN, N - CELLS))
        self.assertEqual(r["the_first_of_those"][0], {"half": "RAMB18_X1Y1", "address": 0, "bit": 0, "the_database": G.said(truth("RAMB18_X1Y1", 0, 0))})
        self.assertEqual(g["cells"]["agree"], N - CELLS, "all the table has agrees; what it lacks is found only the other way round")
        self.assertTrue(any(d.startswith("the other way round") and "1 halves of the database are not in the table" in d for d in g["differs"]))

    def test_a_line_at_a_place_the_table_has_not(self) -> None:
        g = graded(db=database(without=((0, 0, 0),), more=("RAMB18_Y0.INIT_00[000] 005_145",)))
        r = g["lines"]
        self.assertEqual((r["at_no_place_of_the_table"], r["places_of_the_table_no_line_names"], r["the_first_of_those"][0]),
                         (3, 3, {"half": "RAMB18_X0Y0", "address": 0, "bit": 0, "the_database": G.said(FREE)}))

    def test_two_lines_at_one_place(self) -> None:
        f, bit = spot(1, 4, 4)
        g = graded(db=database(without=((0, 0, 0),), more=(f"RAMB18_Y0.INIT_00[000] {f:03d}_{bit:03d}",)))
        r = g["lines"]
        self.assertEqual((r["at_a_place_another_line_has"], r["at_no_place_of_the_table"], r["places_of_the_table_no_line_names"]), (3, 0, 3))
        self.assertTrue(any("3 lie where another line does" in d for d in g["differs"]))
        r = graded(db=database(without=((0, 0, 0), (0, 0, 1)), more=("RAMB18_Y0.INIT_00[000] 005_145", "RAMB18_Y0.INIT_00[001] 005_145")))["lines"]
        self.assertEqual((r["at_no_place_of_the_table"], r["at_a_place_another_line_has"]), (6, 3), "and where the place is none of the table's")

    def test_what_is_passed_by_is_counted_and_is_a_difference(self) -> None:
        for more, key, n in ((("RAMB18_Y0.INIT_00[001] 005_145",), "cells_that_two_lines_put_at_two_places", 2),
                             (("RAMB18_Y1.INITP_00[000] 005_145 006_145",), "lines_of_content_with_more_or_fewer_than_one_bit", 2),
                             (("RAMB18_Y1.INIT_40[000] 005_145", "RAMB18_Y1.INITP_00[256] 006_145"), "lines_of_content_numbered_beyond_a_memory", 4),
                             (("RAMB18_Y2.INIT_00[000] 005_145",), "lines_of_content_for_a_half_the_tile_has_not", 3)):
            with self.subTest(key):
                g = graded(db=database(more=more))
                self.assertEqual({k: v for k, v in g["lines"]["passed_by"].items() if v}, {key: n})
                self.assertEqual((g["cells"]["agree"], g["lines"]["at_a_place_of_the_table"]), (N, N), "the lines that are used are as they were")
                self.assertTrue(any(d.startswith("the other way round") and f"{n} lines of content were passed by" in d for d in g["differs"]))

    def test_the_same_line_twice_is_one_line(self) -> None:
        f, bit = spot(0, 0, 1)
        g = graded(db=database(more=(f"RAMB18_Y0.INIT_00[001] {f:03d}_{bit:03d}",)))
        self.assertEqual((g["differs"], g["lines"]["lines_of_content"], g["lines"]["lines_used_by_file"]["segbits_bram_l.block_ram.db"]), ([], N, 2 * CELLS + 1))

    def test_lines_in_another_file_of_the_type_are_lines_too(self) -> None:
        split = texts()
        for t, files in split.items():
            rows = files[f"segbits_{t.lower()}.block_ram.db"].splitlines(keepends=True)
            files[f"segbits_{t.lower()}.block_ram.db"] = "".join(rows[:1000])
            files[f"segbits_{t.lower()}.zz.db"] = "".join(rows[1000:])
        g = graded(db=G.Database(grid(), split))
        self.assertEqual((g["differs"], g["cells"]["agree"], g["lines"]["lines_used_by_file"]["segbits_bram_l.block_ram.db"], g["lines"]["lines_used_by_file"]["segbits_bram_l.zz.db"]),
                         ([], N, 1000, 2 * CELLS - 1000))


class ThePairs(unittest.TestCase):
    def test_a_site_is_the_two_halves_of_its_tile(self) -> None:
        self.assertEqual(graded()["pairs"], {"pairs": 3, "agree": 3, "differ": 0, "differences": []})

    def test_other_halves_another_order_and_a_site_the_database_has_not(self) -> None:
        h = the_halves()
        h["the_two_designs_on_one_another"]["sites"][0]["halves"] = ["RAMB18_X0Y0", "RAMB18_X0Y2"]
        h["the_two_designs_on_one_another"]["sites"][1]["halves"].reverse()
        h["the_two_designs_on_one_another"]["sites"][2]["site"] = "RAMB36_X5Y5"
        g = graded(halves=h)
        self.assertEqual((g["pairs"]["agree"], g["pairs"]["differ"]), (0, 3))
        self.assertEqual(g["pairs"]["differences"], [{"site": "RAMB36_X0Y0", "the_description": ["RAMB18_X0Y0", "RAMB18_X0Y2"], "the_database": ["RAMB18_X0Y0", "RAMB18_X0Y1"]},
                                                     {"site": "RAMB36_X0Y1", "the_description": ["RAMB18_X0Y3", "RAMB18_X0Y2"], "the_database": ["RAMB18_X0Y2", "RAMB18_X0Y3"]},
                                                     {"site": "RAMB36_X5Y5", "the_description": ["RAMB18_X1Y0", "RAMB18_X1Y1"], "the_database": "no such site"}])
        self.assertTrue(any(d.startswith("the pairs: 0 of 3") and d.endswith("; 3 are not") for d in g["differs"]))

    def test_the_first_of_a_tile_is_the_lower_and_not_the_first_named(self) -> None:
        tiles = grid()
        for t in tiles.values():
            t["sites"] = dict(reversed(list(t["sites"].items())))
        g = graded(db=G.Database(tiles, texts()))
        self.assertEqual((g["pairs"]["agree"], g["cells"]["agree"]), (3, N))
        self.assertEqual(G.Database({"T": {"type": "T", "sites": {"RAMB18_X0Y10": "", "RAMB18_X0Y9": "", "RAMB36_X0Y4": ""}}}, {}).halves_of({"sites": {"RAMB18_X0Y10": "", "RAMB18_X0Y9": ""}}),
                         ["RAMB18_X0Y9", "RAMB18_X0Y10"], "by the number and not by the letters")


class WhatElse(unittest.TestCase):
    def test_nothing_at_the_places_that_read_one(self) -> None:
        w = graded()["what_else"]
        self.assertEqual((w["places_that_read_one_whatever_the_memories_held"], w["of_them_at_a_bit_of_a_line_of_the_database"], w["the_lines_at_such_places"]), (512, 0, {}))
        self.assertEqual(w["by_file"]["segbits_bram_l.block_ram.db"], {"lines_of_content_used": 2 * CELLS, "other_lines": 0, "names_of_the_other_lines_numbers_struck_out": {}})
        self.assertEqual(w["by_file"]["segbits_bram_l.db"], {"lines_of_content_used": 0, "other_lines": 3}, "of a file with no content only the count: its names are not listed")

    def test_a_line_at_such_a_place_is_named_with_its_file(self) -> None:
        g = graded(db=database(more=("RAMB18_Y0.SOMETHING_3 005_145", "RAMB18_Y0.SOMETHING_4 006_145 000_000", "OTHER 007_144")))
        w = g["what_else"]
        self.assertEqual((w["of_them_at_a_bit_of_a_line_of_the_database"], w["the_lines_at_such_places"]),
                         (6, {"segbits_bram_l.block_ram.db": {"RAMB18_Y0.SOMETHING_3": 2, "RAMB18_Y0.SOMETHING_4": 2}, "segbits_bram_r.block_ram.db": {"RAMB18_Y0.SOMETHING_3": 1, "RAMB18_Y0.SOMETHING_4": 1}}))
        self.assertEqual(w["by_file"]["segbits_bram_r.block_ram.db"]["names_of_the_other_lines_numbers_struck_out"], {"OTHER": 1, "RAMB#_Y#.SOMETHING_#": 2})
        self.assertEqual(g["differs"], [], "it is no grade")

    def test_a_line_of_a_file_without_content_that_falls_there_is_said_with_its_file(self) -> None:
        w = graded(db=database(other=("RAMB18_Y0.DOA_REG 127_145",)))["what_else"]
        self.assertEqual((w["of_them_at_a_bit_of_a_line_of_the_database"], w["the_lines_at_such_places"]), (3, {"segbits_bram_l.db": {"RAMB18_Y0.DOA_REG": 2}, "segbits_bram_r.db": {"RAMB18_Y0.DOA_REG": 1}}))
        self.assertNotIn("names_of_the_other_lines_numbers_struck_out", w["by_file"]["segbits_bram_l.db"])

    def test_only_frames_with_candidates_and_only_the_places_named(self) -> None:
        c = the_candidates()
        c["frames_with_candidates"] = {f"{far(0, 5):#010x}": 288}
        c["what_else_the_frames_hold"]["in_how_many_frames_by_place"] = {"word 14, bit 17": 1}
        w = graded(db=database(more=("A 005_145", "B 006_145", "C 005_146")), candidates=c)["what_else"]
        self.assertEqual((w["places_that_read_one_whatever_the_memories_held"], w["of_them_at_a_bit_of_a_line_of_the_database"], w["the_lines_at_such_places"]), (1, 1, {"segbits_bram_l.block_ram.db": {"A": 1}}))


class TheForm(unittest.TestCase):
    def test_names_with_their_numbers_struck_out(self) -> None:
        self.assertEqual([G.struck(s) for s in ("RAMB18_Y0.INIT_0A[012]", "RAMB18_Y1.INITP_3F[255]", "RAMB18_Y0.INIT_AB[000]", "BRAM_ADDRARDADDRL12.BRAM_IMUX_ADDR5", "RAMB18_X0Y12", "DOA_REG")],
                         ["RAMB#_Y#.INIT_##[#]", "RAMB#_Y#.INITP_##[#]", "RAMB#_Y#.INIT_##[#]", "BRAM_ADDRARDADDRL#.BRAM_IMUX_ADDR#", "RAMB#_X#Y#", "DOA_REG"])

    def test_what_it_says_of_files_in_the_form_expected(self) -> None:
        f = G.form(grid(), texts())
        self.assertEqual(sorted(f["types_of_tile_that_hold_a_half"]), ["BRAM_L", "BRAM_R"], "the tile of slices is none of them")
        self.assertEqual(f["types_of_tile_that_hold_a_half"]["BRAM_L"], {
            "tiles": 2, "tiles_with_one_entry_of_block_type_1": 2, "sites": {"RAMB#_X#Y#: FIFO18E1": 2, "RAMB#_X#Y#: RAMB18E1": 2, "RAMB#_X#Y#: RAMBFIFO36E1": 2},
            "entries": {"BLOCK_RAM: block type 1; baseaddr, frames, offset, words": 2, "CLB_IO_CLK: block type 0; baseaddr, frames, offset, words": 2},
            "passed_by": {"lines_of_content_with_more_or_fewer_than_one_bit": 0, "lines_of_content_numbered_beyond_a_memory": 0, "cells_that_two_lines_put_at_two_places": 0}})
        self.assertEqual(f["files"]["segbits_bram_r.block_ram.db"], {"lines": 2 * CELLS, "lines_of_content_as_expected": 2 * CELLS,
                                                                     "names": {"RAMB#_Y#.INITP_##[#]: 1 bit(s)": 2 * 2048, "RAMB#_Y#.INIT_##[#]: 1 bit(s)": 2 * 16384}})
        self.assertEqual(f["files"]["segbits_bram_l.db"], {"lines": 3, "lines_of_content_as_expected": 0, "names": {"BRAM_ADDRARDADDRL#.BRAM_IMUX_ADDR#: 2 bit(s), marked": 1, "RAMB#_Y#.DOA_REG: 1 bit(s)": 2}})
        self.assertEqual(f["words_of_lines_not_read"], 0)

    def test_it_says_nothing_of_where_a_line_lies(self) -> None:
        one, other = G.form(grid(), texts()), G.form(grid(), texts(mul=17, other=("RAMB18_Y0.DOA_REG 01_001", "RAMB18_Y1.DOA_REG 99_999", "BRAM_ADDRARDADDRL12.BRAM_IMUX_ADDR5 00_000 !11_111")))
        self.assertEqual(one, other, "another device, every line elsewhere: the same form")
        moved = grid()
        for t in moved.values():
            for b in t["bits"].values():
                b["offset"] += 20
                b["baseaddr"] = f"0x{int(b['baseaddr'], 16) + 0x900:08X}"
        self.assertEqual(G.form(moved, texts()), one, "nor of where a tile lies: of an entry only its name, its block type and the names of what it holds")

    def test_names_that_are_not_as_expected_show_as_they_are(self) -> None:
        f = G.form(grid(), texts(name=lambda s: s.replace("RAMB18_Y", "RAMB18E1_").replace("[", "_BIT").replace("]", ""), types=("BRAM_L",)))
        self.assertEqual((f["files"]["segbits_bram_l.block_ram.db"]["lines_of_content_as_expected"], sum(f["files"]["segbits_bram_l.block_ram.db"]["names"].values())), (0, 2 * CELLS))
        self.assertTrue(all(k.startswith("RAMB#E#_#.INIT") for k in f["files"]["segbits_bram_l.block_ram.db"]["names"]))

    def test_a_tile_with_no_entry_of_block_type_1_and_words_that_are_no_bits(self) -> None:
        tiles = grid(more_entries={"ANOTHER": {"baseaddr": f"0x{far(1, 0):08X}", "frames": 128, "offset": 0, "words": 10}})
        f = G.form(tiles, texts(other=("RAMB18_Y0.DOA_REG 27_100 <const0>",)))
        self.assertEqual((f["types_of_tile_that_hold_a_half"]["BRAM_L"]["tiles_with_one_entry_of_block_type_1"], f["words_of_lines_not_read"]), (0, 2))


class TheFilesItOpens(unittest.TestCase):
    def setUp(self) -> None:
        import scratch_dirs
        self.d = Path(scratch_dirs.mkdtemp(prefix="smgradebram_"))
        (self.d / "xc7z010").mkdir()
        (self.d / "xc7z010" / "tilegrid.json").write_text(json.dumps(grid()))
        self.t = texts()
        for files in self.t.values():
            for name, text in files.items():
                (self.d / name).write_text(text)
        for name in ("segbits_bram_l_other.db", "segbits_bram_lx.db", "segbits_clbl.db", "mask_bram_l.db", "segbits_bram_l.block_ram.db.bak", "segbits_bram_l.txt", "ppips_bram_l.db",
                     "segbits_bram_l.xdb"):
            (self.d / name).write_text("BRAM_L.RAMB18_Y0.INIT_00[000] 000_000\n")

    def test_every_segbits_file_of_a_type_that_holds_a_half_and_no_other(self) -> None:
        tiles, read, shas = G.opened(self.d, "xc7z010")
        self.assertEqual((tiles, read), (grid(), self.t))
        self.assertEqual(shas, {"xc7z010/tilegrid.json": hashlib.sha256(json.dumps(grid()).encode()).hexdigest(),
                                **{name: hashlib.sha256(text.encode()).hexdigest() for files in self.t.values() for name, text in files.items()}})

    def test_the_database_read_from_them_grades_as_the_one_made_here(self) -> None:
        db = G.Database.read(self.d, "xc7z010")
        self.assertEqual(sorted(db.files), ["segbits_bram_l.block_ram.db", "segbits_bram_l.db", "segbits_bram_r.block_ram.db", "segbits_bram_r.db", "xc7z010/tilegrid.json"])
        g = graded(db=db)
        self.assertEqual((g["differs"], g["cells"]["agree"], g["database_files"]), ([], N, db.files))


class ClosedBook(unittest.TestCase):
    def test_the_grader_is_the_only_program_of_block_ram_that_names_the_database(self) -> None:
        programs = sorted((ROOT / "host").glob("bram*.py"))
        self.assertGreaterEqual(len(programs), 12)
        for path in programs:
            text = path.read_text().lower()
            for word in ("prjxray", "segbits", "tilegrid", "grade_bram", "grade_s2", "baseaddr", "initp"):
                self.assertNotIn(word, text, f"{path.name}: {word}")

    def test_it_uses_nothing_of_the_judges_and_writes_nothing(self) -> None:
        text = (ROOT / "host" / "grade_bram.py").read_text()
        tree = ast.parse(text)
        imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imported - {"__future__", "array", "hashlib", "json", "re", "sys", "pathlib"}, {"grade_s2"}, "of the project's programs: S2's grading, for its reading of the database")
        for word in ("write_text", "write_bytes", "open(", "subprocess", ".rpt", ".ll\"", ".bit", "bramb_", "bram_chain", "bram_judge", "bram_decode", "bram_states"):
            self.assertNotIn(word, text, word)

    def test_what_it_is_given_is_left_as_it_was(self) -> None:
        given = [described_b(), described_a(), the_halves(), the_candidates()]
        kept = copy.deepcopy(given)
        db = database()
        lines = copy.deepcopy(db.lines)
        G.grade(db, *given)
        self.assertEqual((given, db.lines), (kept, lines))


class TheStoredDescriptions(unittest.TestCase):
    def test_the_grader_reads_them_as_they_are_with_a_database_that_holds_nothing(self) -> None:
        """No database is needed for this: the stored tables, the builds' records, the rule of halves and the places
        that read one, taken by the grader as the grading will take them. With nothing to hold them to, every cell
        differs and none is lost on the way."""
        load = lambda p: json.loads(Path(p).read_text())    # noqa: E731
        one = lambda t, d, b: {"table": load(t), "raw": (Path(t).parent / load(t)["table"]["file"]).read_bytes(), "design": load(d), "build": load(b)}    # noqa: E731
        g = G.grade(G.Database({}, {}), one(G.TABLE_B, G.DESIGN_B, G.BUILD_B), one(G.TABLE_A, G.DESIGN_A, G.BUILD_A), load(G.HALVES), load(G.CANDIDATES))
        cells = 2211840
        c = g["cells"]
        self.assertEqual((g["names_that_do_not_fit_the_builds"], g["the_memory"]["as_the_grader_takes_it"], g["database_files"], len(g["agrees"]), len(g["differs"])), ([], True, {}, 1, 5))
        self.assertEqual((c["entries"], c["halves"], c["agree"], c["differ"], c["cells_the_table_has_no_place_for"], c["cells_the_database_has_no_line_for"], c["halves_compared"]["neither"]),
                         (cells, 120, 0, cells, 0, cells, 120))
        self.assertEqual(c["by_column_of_sites"], {str(x): {"cells": cells // 3, "agree": 0} for x in range(3)})
        self.assertEqual((g["sense"]["cells"], g["sense"]["not_compared"], g["sense"]["cells_the_description_has_inverted"]), (cells, cells, 0))
        s = g["sites"]
        self.assertEqual((s["entries"], s["sites"], s["differ"], s["sites_the_rule_names_no_halves_for"], s["bits_of_a_word_the_rule_says_nothing_of"]), (cells, 60, cells, [], []))
        self.assertEqual((g["lines"]["places_of_the_table"], g["lines"]["places_of_the_table_no_line_names"], g["lines"]["lines_of_content"]), (cells, cells, 0),
                         "each cell of the table has a place of its own")
        self.assertEqual((g["pairs"]["pairs"], g["pairs"]["differ"], g["what_else"]["places_that_read_one_whatever_the_memories_held"]), (60, 60, 7680))


class TheCommand(unittest.TestCase):
    def run_it(self, argv: list[str], db=None, raw_b: bytes = RAW_B) -> tuple[int, dict]:
        import scratch_dirs
        d = Path(scratch_dirs.mkdtemp(prefix="smgradebram_"))
        b, a = described_b(raw=raw_b), described_a()
        for sub, one in (("b", b), ("a", a)):
            (d / sub).mkdir()
            (d / sub / "table.json").write_text(json.dumps(one["table"]))
            (d / sub / "table.bin").write_bytes(one["raw"])
            (d / sub / "design.json").write_text(json.dumps(one["design"]))
            (d / sub / "build.json").write_text(json.dumps(one["build"]))
        (d / "halves.json").write_text(json.dumps(the_halves()))
        (d / "candidates.json").write_text(json.dumps(the_candidates()))
        said = io.StringIO()
        with mock.patch.multiple(G, TABLE_B=d / "b" / "table.json", DESIGN_B=d / "b" / "design.json", BUILD_B=d / "b" / "build.json", TABLE_A=d / "a" / "table.json",
                                 DESIGN_A=d / "a" / "design.json", BUILD_A=d / "a" / "build.json", HALVES=d / "halves.json", CANDIDATES=d / "candidates.json",
                                 opened=lambda root, device=None: (grid(), texts(), {"xc7z010/tilegrid.json": "", "segbits_bram_l.db": ""})), \
                mock.patch.object(G.Database, "read", classmethod(lambda cls, root, device=None: db or the_database())), contextlib.redirect_stdout(said):
            rc = G.main(["grade_bram.py", *argv])
        return rc, json.loads(said.getvalue())

    def test_it_ends_in_zero_where_nothing_differs_and_in_one_where_something_does(self) -> None:
        rc, g = self.run_it(["somewhere"])
        self.assertEqual((rc, g["differs"], g["cells"]["agree"], g["sites"]["agree"]), (0, [], N, N))
        rc, g = self.run_it([], db=database(bang=((1, 0, 0),)))
        self.assertEqual((rc, len(g["differs"])), (1, 1))

    def test_it_reads_the_files_it_names_and_the_table_beside_its_record(self) -> None:
        rc, g = self.run_it([], raw_b=poked(RAW_B, 7, packed(FREE)))
        self.assertEqual((rc, g["cells"]["differ"], g["cells"]["differences"][0]["bit"]), (1, 1, 7))

    def test_asked_for_the_form_it_gives_the_form_and_grades_nothing(self) -> None:
        for argv in (["--form"], ["--form", "somewhere"], ["somewhere", "--form"]):
            rc, f = self.run_it(argv)
            self.assertEqual((rc, f["database_files"], sorted(f)), (0, ["segbits_bram_l.db", "xc7z010/tilegrid.json"], ["database_files", "files", "types_of_tile_that_hold_a_half", "what", "words_of_lines_not_read"]))


class TheGradeThatIsStored(unittest.TestCase):
    """The grade and the form stored with the evidence are what this grader says of the stored descriptions. Held
    only where the database lies beside the repository: it is no part of it."""

    STORED = ROOT / "evidence" / "bram_grade_2026-12-25"

    def said_by(self, *args: str) -> tuple:
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = G.main(["grade_bram.py", *args])
        return rc, json.loads(out.getvalue())

    def test_the_grade_is_what_the_grader_says(self) -> None:
        if not (G.DEFAULT_DB / "xc7z010" / "tilegrid.json").is_file():
            self.skipTest("no checkout of the database beside the repository")
        self.assertEqual(self.said_by(), (0, json.loads((self.STORED / "grade.json").read_text())))

    def test_the_form_is_what_the_grader_says(self) -> None:
        if not (G.DEFAULT_DB / "xc7z010" / "tilegrid.json").is_file():
            self.skipTest("no checkout of the database beside the repository")
        self.assertEqual(self.said_by("--form"), (0, json.loads((self.STORED / "form.json").read_text())))

    def test_what_the_stored_grade_says(self) -> None:
        g = json.loads((self.STORED / "grade.json").read_text())
        files = [f"segbits_bram_{t}{kind}{twice}.db" for t in "lr" for kind in ("", ".block_ram") for twice in ("", ".origin_info")]
        self.assertEqual(sorted(g["database_files"]), sorted([*files, "xc7z010/tilegrid.json"]))
        self.assertTrue(all(len(v) == 64 for v in g["database_files"].values()))
        c = g["cells"]
        self.assertEqual((c["entries"], c["halves"], c["agree"], c["differ"], c["cells_the_table_has_no_place_for"], c["cells_the_database_has_no_line_for"]),
                         (2211840, 120, 2211840, 0, 0, 0))
        self.assertEqual(c["halves_compared"], {"halves": 120, "every place agrees": 120, "the same places in another order": 0, "the places of the tile's other half": 0, "neither": 0})
        self.assertEqual(set(c["entries_that_would_agree_under_another_reading_of_the_database"].values()), {0})
        self.assertEqual(c["by_data_and_parity"], {"data": {"cells": 1966080, "agree": 1966080}, "parity": {"cells": 245760, "agree": 245760}})
        self.assertEqual({k: (v["cells"], v["agree"]) for k, v in c["by_type_of_tile_and_half"].items()},
                         {"BRAM_L.RAMB18_Y0": (737280, 737280), "BRAM_L.RAMB18_Y1": (737280, 737280), "BRAM_R.RAMB18_Y0": (368640, 368640), "BRAM_R.RAMB18_Y1": (368640, 368640)})
        self.assertEqual({k: (v["cells"], v["agree"]) for k, v in c["by_column_of_sites"].items()}, {str(x): (737280, 737280) for x in range(3)})
        self.assertEqual((g["sense"]["compared"], g["sense"]["agree"], g["sense"]["not_compared"], g["sense"]["lines_marked"], g["sense"]["cells_the_description_has_inverted"]),
                         (2211840, 2211840, 0, 0, 0))
        self.assertEqual((g["sites"]["entries"], g["sites"]["sites"], g["sites"]["agree"], g["sites"]["differ"]), (2211840, 60, 2211840, 0))
        n = g["lines"]
        self.assertEqual((n["halves_the_database_has"], n["lines_of_content"], n["at_a_place_of_the_table"], n["at_no_place_of_the_table"], n["at_a_place_another_line_has"],
                          n["places_of_the_table"], n["places_of_the_table_no_line_names"], set(n["passed_by"].values()), n["halves_the_database_has_and_the_table_has_not"]),
                         (120, 2211840, 2211840, 0, 0, 2211840, 0, {0}, []))
        self.assertEqual({f: k for f, k in n["lines_used_by_file"].items()}, {f: 36864 if "block_ram" in f else 0 for f in files})
        self.assertEqual((g["pairs"]["pairs"], g["pairs"]["agree"], g["pairs"]["differ"]), (60, 60, 0))
        self.assertEqual((g["differs"], len(g["agrees"]), g["names_that_do_not_fit_the_builds"], g["the_memory"]["as_the_grader_takes_it"], g["words_of_the_database_s_lines_not_read"]),
                         ([], 6, [], True, 74640))

    def test_the_places_that_read_one_are_at_no_line_of_content(self) -> None:
        """RESULT.md: the 60 the grader counts are under files that hold no content, read as if of block type 1; the
        files of content have none."""
        w = json.loads((self.STORED / "grade.json").read_text())["what_else"]
        self.assertEqual((w["places_that_read_one_whatever_the_memories_held"], w["of_them_at_a_bit_of_a_line_of_the_database"]), (7680, 60))
        self.assertEqual({f: w["by_file"][f]["lines_of_content_used"] for f in w["the_lines_at_such_places"]}, {f: 0 for f in w["the_lines_at_such_places"]})
        self.assertEqual({(v["lines_of_content_used"], v["other_lines"]) for v in w["by_file"].values()}, {(36864, 0), (0, 456)})

    def test_the_result_names_the_stored_files(self) -> None:
        text = (self.STORED / "RESULT.md").read_text()
        for name in ("grade.json", "form.json"):
            h = hashlib.sha256((self.STORED / name).read_bytes()).hexdigest()
            self.assertIn(f"`{name}` (sha256 `{h[:8]}…{h[-4:]}`)", text)


if __name__ == "__main__":
    unittest.main()
