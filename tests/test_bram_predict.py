"""BRAM.0: the prediction stored before the board was asked — host/bram_predict.py, docs/bram_plan.md, section 11.

It decides nothing and no program that finds the cells reads it; what is held here is that the stored file is what
the program gives from the stored results, that it says what its README says, and that it refuses where what it
rests on does not say what it needs."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bram_predict  # noqa: E402

STORED = ROOT / "evidence" / "bram_prediction_2026-12-21"
DESIGN = json.loads(bram_predict.DESIGN.read_text())
CENSUS = json.loads(bram_predict.CENSUS.read_text())
RULE = json.loads(bram_predict.RULE_RAM.read_text())


class ThePrediction(unittest.TestCase):
    def test_the_stored_file_is_what_the_program_prints_and_what_the_readme_names(self) -> None:
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bram_predict.py")], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stderr), (0, ""))
        self.assertTrue(p.stdout == (STORED / "prediction.json").read_text())
        self.assertIn(f"`{hashlib.sha256((STORED / 'prediction.json').read_bytes()).hexdigest()}`", (STORED / "README.md").read_text())
        self.assertEqual(json.loads(p.stdout), json.loads(json.dumps(bram_predict.predict(DESIGN, CENSUS, RULE))))

    def test_every_memory_has_ten_words_of_one_column_of_its_half_and_no_two_share_one(self) -> None:
        p = json.loads((STORED / "prediction.json").read_text())
        self.assertEqual((p["label"], p["design"], len(p["sites"]), p["places_a_memory"], p["cells_a_memory"]), ("closed-book in its programs", "bram_a", 60, 40960, 36864))
        seen = set()
        for s, d in zip(p["sites"], DESIGN["ram"]["sites"]):
            x, y = map(int, re.fullmatch(r"RAMB36_X(\d+)Y(\d+)", s["name"]).groups())
            self.assertEqual((s["site"], s["name"]), (d["site"], d["name"]))
            self.assertEqual((s["half"], s["column"], s["frames"]), ("bottom" if y < 10 else "top", 2 + x, 128))
            first = 10 * (y % 10) + (y % 10 >= 5)
            self.assertEqual(s["words"], list(range(first, first + 10)))
            self.assertNotIn(50, s["words"], "the middle word of a frame is no memory's")
            entry = next(e for e in CENSUS["entries"] if e["far"] == s["first_frame"])
            self.assertEqual((entry["block_type"], entry["half"], entry["column"], entry["minor"]), (1, s["half"], s["column"], 0))
            seen |= {(s["half"], s["column"], w) for w in s["words"]}
        self.assertEqual(len(seen), 600)
        self.assertEqual(sorted(p["forms"]), ["the column", "the frames", "the half", "the sense", "the words"])
        self.assertEqual(len(p["not_said"]), 2)

    def test_the_words_of_a_half(self) -> None:
        self.assertEqual([bram_predict.words_of(y)[0] for y in range(10)], [0, 10, 20, 30, 40, 51, 61, 71, 81, 91])
        self.assertEqual(bram_predict.words_of(9)[-1], 100)
        for y in (-1, 10):
            with self.assertRaises(ValueError):
                bram_predict.words_of(y)

    def test_it_refuses_what_it_cannot_rest_on(self) -> None:
        change = lambda d, f: (lambda c: (f(c), c)[1])(json.loads(json.dumps(d)))   # noqa: E731
        for name, design, census, rule, says in (
                ("a site of another kind", change(DESIGN, lambda d: d["ram"]["sites"][3].update(name="RAMB18_X0Y3")), CENSUS, RULE, "no name of a site for a block RAM"),
                ("a fourth column of sites", change(DESIGN, lambda d: d["ram"]["sites"][3].update(name="RAMB36_X3Y3")), CENSUS, RULE, "the census has no column 5"),
                ("a census with no frame of the block type", DESIGN, {"entries": [e for e in CENSUS["entries"] if e["block_type"] != 1]}, RULE, "no address of block type 1"),
                ("a census with one half", DESIGN, {"entries": [e for e in CENSUS["entries"] if e["half"] == "top"]}, RULE, "names the halves"),
                ("the halves the other way round", DESIGN, CENSUS, change(RULE, lambda r: r["the_half"].update(rows={"0 to 49": ["top"], "50 to 99": ["bottom"]})), "does not say that the rows 0 to 49"),
                ("the word more at another row", DESIGN, CENSUS, change(RULE, lambda r: r["the_word"].update(the_one_word_more_after_row=[25])), "one word more after row 24"),
                ("a site named twice", change(DESIGN, lambda d: d["ram"]["sites"][3].update(name="RAMB36_X0Y2")), CENSUS, RULE, "are given one word")):
            with self.subTest(name), self.assertRaisesRegex(ValueError, says):
                bram_predict.predict(design, census, rule)

    def test_no_program_reads_the_prediction(self) -> None:
        for path in sorted((ROOT / "host").glob("*.py")):
            if path.name != "bram_predict.py":
                self.assertNotIn("bram_prediction", path.read_text(), path.name)
                self.assertNotIn("bram_predict", path.read_text(), path.name)


if __name__ == "__main__":
    unittest.main()
