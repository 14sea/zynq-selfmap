"""S5.0: the prediction (host/s5_predict.py; docs/s5_plan.md, sections 4 and 11) — that it says what the stored rules of
S2.5 and S3.4 say, says nothing where they say nothing, and that the stored file is what the program prints."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s5_predict as P  # noqa: E402

STORED = ROOT / "evidence" / "s5_prediction_2026-12-15" / "prediction.json"


class ThePrediction(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.ram, cls.ff, cls.census, cls.design = (json.loads(p.read_text()) for p in (P.RULE_RAM, P.RULE_FF, P.CENSUS, P.DESIGN))

    def test_the_stored_file_is_what_the_program_says(self) -> None:
        self.assertTrue(json.loads(STORED.read_text()) == json.loads(json.dumps(P.document())))

    def test_what_is_said_of_a_lut(self) -> None:
        luts = P.document()["luts"]
        self.assertEqual((len(luts), [x["lut"] for x in luts]), (512, list(range(512))))
        self.assertEqual(luts[0], {"lut": 0, "site": "SLICE_X11Y7", "position": "A6LUT", "half": "bottom", "column": 26, "word": 14, "lowest_bit": 0,
                                   "not_the_lowest_frame_of_its_column": 32})
        self.assertEqual([(x["word"], x["lowest_bit"]) for x in luts[8:12]], [(63, 0), (63, 16), (64, 0), (64, 16)], "row 81: row 31 of its half, beyond the word more")
        self.assertEqual({x["site"] for x in luts if x["column"] is None}, {x["site"] for x in luts if int(x["site"][7:].split("Y")[0]) in (14, 15, 18, 19, 22, 23, 26, 27, 36, 37, 40, 41)})
        self.assertEqual(sum(x["column"] is None for x in luts), 272)
        self.assertEqual((P.words_of(24, 24), P.words_of(25, 24), P.words_of(49, 24)), ((48, 49), (51, 52), (99, 100)))

    def test_the_columns_are_those_the_flip_flops_of_slicel_sites_were_measured_in(self) -> None:
        f = P.forms(self.ram, self.ff, self.census)
        self.assertEqual(sorted(map(int, f["the_column"])), sorted(self.ff["measured"]["SLICEL"]["columns_of_sites"]))
        self.assertEqual(len({tuple(m) for m in f["the_moves"]}), 64)

    def test_a_rule_that_does_not_say_it_of_every_site_predicts_nothing(self) -> None:
        for says, change in (("every site obeys the_word", lambda r, f: r["obeyed_by_every_site_measured"].__setitem__("the_word", False)),
                             ("every site obeys the_half", lambda r, f: r["obeyed_by_every_site_measured"].__delitem__("the_half")),
                             ("in 2 halves", lambda r, f: r["the_half"]["rows"]["0 to 49"].append("top")),
                             ("do not name one row", lambda r, f: f["the_word"]["the_one_word_more_after_row"].__setitem__("SLICEL", [23])),
                             ("not 64 places in four frames", lambda r, f: r["the_six_moves"]["moves"].__setitem__(1, dict(r["the_six_moves"]["moves"][0], address=1))),
                             ("at two places of it", lambda r, f: r["sites"][0].__setitem__("frames", ["0x00401221"]))):
            with self.subTest(says):
                ram, ff = copy.deepcopy(self.ram), copy.deepcopy(self.ff)
                change(ram, ff)
                self.assertRaisesRegex(ValueError, says, P.forms, ram, ff, self.census)
        self.assertRaisesRegex(ValueError, "no name of a site", P.site_xy, "SLICE_11")

    def test_no_program_that_finds_the_cells_reads_it(self) -> None:
        for name in ("s5_states.py", "s5_judge.py", "s5_decode.py", "s5_chain.py", "s1a_run.py"):
            self.assertNotIn("s5_predict", (ROOT / "host" / name).read_text(), name)


if __name__ == "__main__":
    unittest.main()
