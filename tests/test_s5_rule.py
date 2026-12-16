"""S5: the rule the sites obey and the prediction held to the table (host/s5_rule.py; docs/s5_plan.md, sections 4, 5 and
11) — on made-up tables over the device's census."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s5_predict as P  # noqa: E402
import s5_rule as R  # noqa: E402
import scratch_dirs  # noqa: E402

CENSUS = json.loads(P.CENSUS.read_text())
SAID = P.document()
COLS = P.columns(CENSUS)
SLICEM = R.slicem_columns(R.SLICEM_SITES.read_text())
# where the made-up device has the columns of sites no prediction speaks of: a column of the census each pair, none of them another's
PAIRS = {7: 2, 9: 3, 11: 4, 13: 5, 18: 7, 20: 8}


def table(frames=lambda x: 26 if x % 2 else 32, column=None, change=None) -> dict:
    """A table in which every LUT lies as the prediction says, its lowest frame `frames(x)` into its column."""
    luts = []
    for p in SAID["luts"]:
        x, _ = P.site_xy(p["site"])
        at = COLS[(p["half"], (column or {}).get(x, p["column"] if p["column"] is not None else PAIRS[x // 2]))][frames(x)]
        luts.append({"lut": p["lut"], "site": p["site"], "position": p["position"], "inverted": [],
                     "places": [[f"{at + f:#010x}", p["word"], p["lowest_bit"] + b] for f, b in SAID["forms"]["the_moves"]]})
    if change:
        change(luts)
    return {"design": "s5a", "luts": luts}


class TheRule(unittest.TestCase):
    def of(self, t: dict) -> dict:
        return R.rule(t, CENSUS, SLICEM)

    def test_sites_that_obey_one_rule(self) -> None:
        r = self.of(table())
        self.assertEqual((r["one_rule"], set(r["obeyed"].values()), r["luts"], r["one_word_more_after_row"], r["cells_inverted"]), (True, {True}, 512, [24], 0))
        self.assertEqual(r["the_position"], {"A6LUT": [[0, 0]], "B6LUT": [[0, 16]], "C6LUT": [[1, 0]], "D6LUT": [[1, 16]]})
        self.assertEqual((r["the_half"], r["the_word"]["0"], r["the_word"]["49"], r["the_column"]["14"], r["the_column"]["11"]), ({"0 to 49": ["bottom"], "50 to 99": ["top"]}, [0], [99], [2], [26]))
        self.assertEqual(r["the_frames_by_the_place_in_the_pair"], {"even": [32], "odd": [26]})
        self.assertEqual(r["the_frames_by_the_pair_as_well"], {"even, in a pair of SLICEL columns": [32], "odd, beside a SLICEM column": [26], "odd, in a pair of SLICEL columns": [26]})
        self.assertEqual(r["the_moves"], SAID["forms"]["the_moves"])

    def test_the_place_in_the_pair_and_the_pair_are_asked_apart(self) -> None:
        r = self.of(table(frames=lambda x: 26 if x ^ 1 in SLICEM else 30 if x % 2 else 32))
        self.assertEqual((r["obeyed"]["the_frames_by_the_place_in_the_pair"], r["obeyed"]["the_frames_by_the_pair_as_well"], r["one_rule"]), (False, True, False))
        self.assertEqual(r["the_frames_by_the_place_in_the_pair"], {"even": [32], "odd": [26, 30]})

    def test_what_one_lut_does_otherwise_is_said(self) -> None:
        def moved(k: int, f):
            return lambda luts: luts[k].__setitem__("places", [f(a, list(p)) for a, p in enumerate(luts[k]["places"])])
        swapped = lambda luts: luts[7]["places"].__setitem__(slice(0, 2), luts[7]["places"][1::-1])   # noqa: E731
        r = self.of(table(change=swapped))
        self.assertEqual((r["obeyed"]["the_moves"], r["luts_with_other_moves"], r["one_rule"]), (False, [7], False))
        for name, key, change in (("another word", "the_word", lambda ls: [moved(k, lambda a, p: [p[0], p[1] + 3, p[2]])(ls) for k in range(4)]),
                                  ("the halves exchanged", "the_position", moved(8, lambda a, p: [p[0], p[1], p[2] ^ 16])),
                                  ("the first address elsewhere", "the_lut", moved(9, lambda a, p: p if a else [p[0], p[1] + 1, p[2]])),
                                  ("a half word of two words", "the_lut", moved(9, lambda a, p: [p[0], p[1], p[2] ^ 16] if a == 3 else p)),
                                  ("a frame apart", "the_lut", moved(9, lambda a, p: [f"{int(p[0], 16) + 7:#010x}", p[1], p[2]] if a == 3 else p)),
                                  ("four frames with a gap", "the_lut", moved(9, lambda a, p: [f"{int(p[0], 16) + 1:#010x}", p[1], p[2]] if SAID["forms"]["the_moves"][a][0] == 3 else p)),
                                  ("a place twice", "the_lut", lambda ls: ls[9]["places"].__setitem__(3, ls[9]["places"][5]))):
            with self.subTest(name):
                r = self.of(table(change=change))
                self.assertEqual((r["obeyed"][key], r["one_rule"]), (False, False), r["obeyed"])
                if key == "the_lut":
                    self.assertEqual(r["luts_not_laid_out_so"], [9])
        self.assertEqual(self.of({"luts": []})["one_rule"], False)
        self.assertIsNone(R.laid_out([]))

    def test_four_frames_of_two_columns_are_not_a_lut_laid_out_so(self) -> None:
        where = {f: (("bottom", 1 if f < 102 else 2), f) for f in range(100, 110)}
        at = lambda low: [(low + a // 16, 5, a % 16) for a in range(64)]   # noqa: E731
        self.assertEqual([bool(R.of_one_column(at(low), where)) for low in (97, 98, 99, 100, 101, 102, 106, 107, 200)], [False] * 5 + [True, True, False, False])

    def test_a_column_of_sites_in_two_columns_and_a_row_in_the_other_half(self) -> None:
        t = table()
        for l in t["luts"]:
            if l["site"] == "SLICE_X11Y7":
                fars = COLS[("top", 27)]
                l["places"] = [[f"{fars[26] + f:#010x}", w, b] for (f, _), (_, w, b) in zip(SAID["forms"]["the_moves"], l["places"])]
        r = self.of(t)
        self.assertEqual((r["obeyed"]["the_half"], r["obeyed"]["the_column"], r["the_column"]["11"], r["the_half"]["0 to 49"]), (False, False, [26, 27], ["bottom", "top"]))

    def test_the_prediction_held_to_the_table(self) -> None:
        h = R.held(table(), SAID, CENSUS)
        self.assertEqual({k: (v["said_of"], v["so"]) for k, v in h.items()},
                         {"the_half": (512, 512), "the_column": (240, 240), "the_word": (512, 512), "the_half_word": (512, 512), "the_moves": (512, 512),
                          "not_the_memories_frames": (240, 240), "as_it_is": (512, 512)})
        h = R.held(table(column={11: 27}), SAID, CENSUS)
        self.assertEqual((h["the_column"]["so"], h["the_half"]["so"]), (240 - 4 * sum(p["site"].startswith("SLICE_X11Y") and p["position"] == "A6LUT" for p in SAID["luts"]), 512))
        for low, so in ((28, 240), (29, 0), (31, 0), (32, 0), (35, 0)):      # one frame of the neighbour's four is enough
            self.assertEqual(R.held(table(frames=lambda x: low), SAID, CENSUS)["not_the_memories_frames"]["so"], so, low)
        h = R.held(table(column={x: 2 for x in (11, 13, 15)}, frames=lambda x: 32), SAID, CENSUS)     # the same frames of another column are not the neighbour's
        n = sum(P.site_xy(p["site"])[0] in (11, 13, 15) and p["column"] not in (None, 2) for p in SAID["luts"])
        self.assertEqual((n > 0, h["not_the_memories_frames"]["so"], h["the_column"]["so"]), (True, n, 240 - n))
        h = R.held(table(frames=lambda x: 32), SAID, CENSUS)
        self.assertEqual((h["not_the_memories_frames"]["so"], len(h["not_the_memories_frames"]["not_so"])), (0, 32))
        t = copy.deepcopy(table())
        t["luts"][5]["inverted"] = [3]
        t["luts"][6]["places"][0] = t["luts"][6]["places"][1]
        h = R.held(t, SAID, CENSUS)
        self.assertEqual([(k, v["not_so"]) for k, v in h.items() if v["not_so"]],
                         [("the_half", [6]), ("the_column", [6]), ("the_word", [6]), ("the_half_word", [6]), ("the_moves", [6]), ("not_the_memories_frames", [6]), ("as_it_is", [5])])

    def test_the_command(self) -> None:
        path = Path(scratch_dirs.mkdtemp(prefix="smrule5_")) / "table.json"
        path.write_text(json.dumps(table()))
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_rule.py"), str(path)], capture_output=True, text=True)
        doc = json.loads(r.stdout)
        self.assertEqual((r.returncode, doc["schema"], doc["label"], doc["rule"]["one_rule"], doc["the_prediction"]["the_half"]["so"]), (0, "s5_rule", "half-open", True, 512))


if __name__ == "__main__":
    unittest.main()
