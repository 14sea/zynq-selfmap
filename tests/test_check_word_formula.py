"""The map of the check bits of a frame, held to a published formula (host/check_word_formula.py; docs/s6_plan.md,
sections 4 and 16), on made-up maps; and what came of the stored map.

What the formula gives for a place is written here a second time and in another way: from the place counted through the
whole frame, with no word taken after another. Of long lists the first places that differ are compared with none: a
failure of two lists of 3,232 lines is set out by unittest line against line, and that did not end (2026-12-29)."""
from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import random
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import check_word_formula as f  # noqa: E402
import scratch_dirs  # noqa: E402

PLACES = 101 * 32
CHECK = range(50 * 32, 50 * 32 + 13)                                          # the places of the check itself
WITHOUT = (5, 50 * 32 + 20, PLACES - 1)                                       # what the made-up maps have no word for


def gives(place: int) -> int:
    """The formula's word for a frame with this one place set."""
    if place in CHECK:
        return 0
    low = 0x320 + place + 32 * (place >= 7 * 32) + 32 * (place >= 38 * 32)
    return low if low.bit_count() % 2 else low | 0x1000


def frame(*places: int) -> list[int]:
    out = [0] * 101
    for p in places:
        out[p // 32] |= 1 << p % 32
    return out


def made_up(of=gives, without=WITHOUT, **other) -> dict:
    """A map as host/check_word.py writes one: `of` gives the word of a place."""
    return {"schema": "check_word", "schema_version": 1, "word": 50, "bits": 13, "places_without_one": [f"{p // 32}/{p % 32}" for p in sorted(without)],
            "columns": [None if p in CHECK or p in without else f"{of(p):#06x}" for p in range(PLACES)], **other}


def compared(stored: dict) -> dict:
    return f.compare(json.dumps(stored).encode())


class TheFormula(unittest.TestCase):
    def test_the_vectors_of_the_source(self) -> None:
        """Those of lib/xilinx/tests/xc7series/ecc_test.cc, all six: the word, what it holds, the check before it, the check after it."""
        for word, data, before, after in ((0, 0, 0, 0), (0, 1, 0, 0x1320), (0x7, 1, 0, 0x1420), (0x26, 1, 0, 0x1820), (0x32, 0xFFFFFFFF, 0, 0x19AC), (0x64, 0, 1, 0x1001)):
            self.assertEqual(f.step(word, data, before), after, (word, data, before))

    def test_the_word_of_each_place(self) -> None:
        words = [f.formula(frame(p)) for p in range(PLACES)]
        self.assertEqual([(p, words[p], gives(p)) for p in range(PLACES) if words[p] != gives(p)][:4], [])
        others = [w for p, w in enumerate(words) if p not in CHECK]
        self.assertEqual((len(set(others)), {w.bit_count() % 2 for w in others}, max(others) >> 13), (PLACES - 13, {1}, 0), "no two alike, each with an odd number of ones, in thirteen bits")

    def test_a_frame_has_the_sum_without_carry_of_the_words_of_its_ones(self) -> None:
        r = random.Random(1229)
        for n in (0, 1, 2, 3, 40, 1500, 1501, PLACES):
            for _ in range(4):
                ones = r.sample(range(PLACES), n)
                check = 0
                for p in ones:
                    check ^= gives(p)
                self.assertEqual(f.formula(frame(*ones)), check, n)

    def test_what_the_check_itself_reads_does_not_count(self) -> None:
        self.assertEqual(f.formula(frame(*CHECK)), 0)
        self.assertEqual(f.formula(frame(7, 50 * 32 + 12, 50 * 32 + 13)), gives(7) ^ gives(50 * 32 + 13))

    def test_a_frame_of_another_length_is_refused(self) -> None:
        for n in (0, 100, 102):
            with self.assertRaisesRegex(ValueError, f"a frame of {n} words; it has 101"):
                f.formula([0] * n)


class TheMap(unittest.TestCase):
    def test_the_words_by_their_place(self) -> None:
        has, places = f.words_of(made_up()), [p for p in range(PLACES) if p not in CHECK and p not in WITHOUT]
        self.assertEqual((list(has) == places, [p for p in places if has.get(p) != gives(p)][:4]), (True, []))

    def test_what_is_no_map_of_the_check_word_is_refused(self) -> None:
        elsewhere = [None if p // 32 == 49 and p % 32 < 13 or p in WITHOUT else f"{gives(p):#06x}" for p in range(PLACES)]
        for stored, why in (([], "this is no map"), ("check_word", "this is no map"), ({}, "this is no map"), (made_up(schema="check_words"), "this is no map"), (made_up(schema_version=2), "this is no map"),
                            (made_up(columns=made_up()["columns"][:-1]), "a map of 3231 places"),
                            (made_up(columns=[f"{gives(p):#06x}" for p in range(PLACES)]), "a column for a place of the check itself"),
                            (made_up(word=49), "a column for a place of the check itself"), (made_up(word=49, columns=elsewhere), "the check in the first 13 bits of word 49"),
                            (made_up(bits=12), "the check in the first 12 bits of word 50"),
                            (made_up(lambda p: 0x2000 if p == 9 else gives(p)), "more than thirteen bits"), (made_up(lambda p: -1 if p == 9 else gives(p)), "more than thirteen bits"),
                            (made_up(places_without_one=["0/5", "50/20"]), "not those it lists"), (made_up(places_without_one=["0/5", "50/20", "100/30", "100/31"]), "not those it lists")):
            with self.assertRaisesRegex(ValueError, why):
                f.words_of(stored)

    def test_a_word_of_thirteen_ones_is_one_and_so_is_a_word_of_none(self) -> None:
        has = f.words_of(made_up(lambda p: {8: 0x1FFF, 9: 0}.get(p, gives(p))))
        self.assertEqual((has[8], has[9]), (0x1FFF, 0))


class TheComparison(unittest.TestCase):
    def test_a_map_that_is_the_formula(self) -> None:
        raw = json.dumps(made_up()).encode()
        d = f.compare(raw)
        self.assertEqual((d["schema"], d["schema_version"], d["places_compared"], d["agree"], d["differ"], d["differences"]), ("check_word_formula", 1, PLACES - 16, PLACES - 16, 0, []))
        self.assertEqual(d["map"], {"file": "evidence/check_word_2026-12-17/check_word.json", "sha256": hashlib.sha256(raw).hexdigest()})
        self.assertEqual(d["formula"], f.SOURCE)

    def test_every_place_that_differs_is_named_with_both_words(self) -> None:
        d = compared(made_up(lambda p: {0: 0x1320, 1620: 0x0001, 3199: 0x1FFF}.get(p, gives(p)), without=(5, 6)))
        self.assertEqual((d["places_compared"], d["agree"], d["differ"]), (PLACES - 15, PLACES - 18, 3))
        self.assertEqual(d["differences"], [{"place": "0/0", "the_map": "0x1320", "the_formula": "0x0320"}, {"place": "50/20", "the_map": "0x0001", "the_formula": f"{gives(1620):#06x}"},
                                            {"place": "99/31", "the_map": "0x1fff", "the_formula": f"{gives(3199):#06x}"}])

    def test_a_map_in_another_order_differs_and_its_order_is_named(self) -> None:
        names = ("the words of a frame", "the bits of a word", "the thirteen bits")
        orders = [(True, False, False), (False, True, False), (False, False, True), (True, True, False), (True, False, True), (False, True, True), (True, True, True)]
        self.assertEqual([r["from_the_other_end"] for r in compared(made_up())["in_another_order"]["orders"]], [[n for n, turned in zip(names, order) if turned] for order in orders])
        for k, (words, bits, thirteen) in enumerate(orders):
            def there(p: int) -> int:
                word = gives(32 * (100 - p // 32 if words else p // 32) + (31 - p % 32 if bits else p % 32))
                return sum((word >> n & 1) << 12 - n for n in range(13)) if thirteen else word
            d = compared(made_up(there))
            agree = [r["agree"] for r in d["in_another_order"]["orders"]]
            self.assertEqual((agree[k], max(n for j, n in enumerate(agree) if j != k) < 200, d["agree"] < 200), (PLACES - 16, True, True), names[0] if words else k)
            self.assertEqual((d["agree"] + d["differ"], len(d["differences"])), (PLACES - 16, d["differ"]))

    def test_the_other_orders_are_made_of_a_map_that_is_the_formula_too(self) -> None:
        agree = [r["agree"] for r in compared(made_up())["in_another_order"]["orders"]]
        by_hand = []
        for words, bits, thirteen in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)):
            n = 0
            for p in range(PLACES):
                if p not in CHECK and p not in WITHOUT:
                    word = gives(32 * (100 - p // 32 if words else p // 32) + (31 - p % 32 if bits else p % 32))
                    n += (int(format(word, "013b")[::-1], 2) if thirteen else word) == gives(p)
            by_hand.append(n)
        self.assertEqual(agree, by_hand)

    def test_what_is_listed_and_held_to_nothing(self) -> None:
        d = compared(made_up(without=(1613, 40, 1631)))["held_to_nothing"]
        self.assertEqual(d["places_the_map_has_no_word_for"], {"1/8": f"{gives(40):#06x}", "50/13": f"{gives(1613):#06x}", "50/31": f"{gives(1631):#06x}"})
        self.assertEqual(d["places_of_the_check_itself"], {f"50/{b}": "0x0000" for b in range(13)})


class TheProgram(unittest.TestCase):
    TEXT = (ROOT / "host" / "check_word_formula.py").read_text()

    def test_it_names_the_source_of_the_formula_and_nothing_of_the_database(self) -> None:
        """It is no grader. It names the project for one file of its tools; a file of the database it does not name."""
        self.assertEqual((self.TEXT.lower().count("prjxray"), self.TEXT.count("https://github.com/f4pga/prjxray")), (2, 2))
        for word in ("segbits", "tilegrid", "baseaddr", "prjxray-db", "grade_s", "grade_b", "database"):
            self.assertNotIn(word, self.TEXT.lower(), word)
        self.assertEqual(f.SOURCE, {"project": "Project X-Ray, the tools", "repository": "https://github.com/f4pga/prjxray", "commit": "c9f02d8576042325425824647ab5555b1bc77833",
                                    "file": "lib/xilinx/xc7series/ecc.cc", "sha256": "74065d7a10b8650d77ad9dca14659a43dba1426673fef3901d0e8b16ebda349a", "licence": "ISC"})

    def test_it_reads_the_map_alone_and_writes_nothing(self) -> None:
        tree = ast.parse(self.TEXT)
        imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imported, {"__future__", "hashlib", "json", "sys", "pathlib", "check_word"})
        for word in ("write_text", "write_bytes", "open(", "subprocess"):
            self.assertNotIn(word, self.TEXT, word)
        self.assertEqual(self.TEXT.count("read_bytes"), 1)
        self.assertEqual((f.MAP, f.MAP.is_file()), (ROOT / "evidence" / "check_word_2026-12-17" / "check_word.json", True))

    def test_the_notice_of_the_source_is_in_it_and_the_source_in_the_notice_of_this_project(self) -> None:
        said = " ".join(self.TEXT.split())
        for part in ("Copyright (C) 2017-2020 The Project X-Ray Authors.",
                     "Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby granted, provided that the above copyright notice and this "
                     "permission notice appear in all copies.",
                     'THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS.',
                     "ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE."):
            self.assertIn(part, said)
        notice = " ".join((ROOT / "NOTICE").read_text().split())
        for part in ("host/check_word_formula.py", f.SOURCE["file"], f.SOURCE["repository"], f.SOURCE["commit"], "Copyright (C) 2017-2020 The Project X-Ray Authors", "ISC"):
            self.assertIn(part, notice)

    def run_on(self, raw: bytes | None) -> tuple[int, str, str]:
        said, errors = io.StringIO(), io.StringIO()
        at = Path(scratch_dirs.mkdtemp(prefix="formula_")) / "map.json"
        if raw is not None:
            at.write_bytes(raw)
        with mock.patch.object(f, "ROOT", at.parent), mock.patch.object(f, "MAP", at), contextlib.redirect_stdout(said), contextlib.redirect_stderr(errors):
            rc = f.main(["check_word_formula.py"])
        return rc, said.getvalue(), errors.getvalue()

    def test_the_command(self) -> None:
        for stored, rc in ((made_up(), 0), (made_up(lambda p: gives(p) ^ (p == 77)), 1)):
            raw = json.dumps(stored).encode()
            d = f.compare(raw)
            d["map"]["file"] = "map.json"
            self.assertEqual(self.run_on(raw), (rc, json.dumps(d, indent=1) + "\n", ""))

    def test_what_is_refused_ends_with_two_and_nothing_is_printed(self) -> None:
        columns = made_up()["columns"]
        no_list = made_up()
        del no_list["places_without_one"]
        for raw, why in ((None, "No such file"), (b"{", "Expecting"), (b"[]", "this is no map"), (json.dumps(made_up(schema_version=2)).encode(), "this is no map"),
                         (json.dumps(no_list).encode(), "places_without_one"), (json.dumps(made_up(columns=[5] + columns[1:])).encode(), "string")):
            rc, said, errors = self.run_on(raw)
            self.assertEqual((rc, said, errors.startswith("nothing is compared: "), why in errors), (2, "", True, True), errors)


class TheComparisonThatIsStored(unittest.TestCase):
    """evidence/check_word_formula_2026-12-29/: what the program printed when it was first given the stored map."""
    STORED = ROOT / "evidence" / "check_word_formula_2026-12-29" / "comparison.json"

    def test_it_is_what_the_program_says_of_the_stored_map(self) -> None:
        said, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(errors):
            rc = f.main(["check_word_formula.py"])
        self.assertEqual((rc, errors.getvalue(), said.getvalue() == self.STORED.read_bytes().decode()), (0, "", True))

    def test_what_it_says(self) -> None:
        d = json.loads(self.STORED.read_text())
        self.assertEqual((d["places_compared"], d["agree"], d["differ"], d["differences"]), (3208, 3208, 0, []))
        self.assertEqual([r["agree"] for r in d["in_another_order"]["orders"]], [8, 0, 52, 0, 0, 0, 0])
        self.assertEqual(sorted(d["held_to_nothing"]["places_the_map_has_no_word_for"]), sorted(f"50/{b}" for b in (13, 15, 16, 17, 19, 24, 26, 27, 28, 29, 31)))
        self.assertEqual(set(d["held_to_nothing"]["places_of_the_check_itself"].values()), {"0x0000"})
        self.assertEqual(d["map"]["sha256"], hashlib.sha256(f.MAP.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
