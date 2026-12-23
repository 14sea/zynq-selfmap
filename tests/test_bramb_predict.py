"""BRAM.5: the prediction stored before the design bram_b went to the card — host/bramb_predict.py, docs/bram_plan.md,
sections 23 and 25.

It decides nothing and no program that finds the cells reads it; what is held here is that the stored file is what
the program gives from the stored table, that it says what its README says, and that it refuses where what it rests
on does not say what it needs."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import unittest
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bram_decode  # noqa: E402
import bramb_predict as P  # noqa: E402

STORED = ROOT / "evidence" / "bramb_prediction_2026-12-23"
DESIGN = json.loads(P.DESIGN.read_text())
DESIGN_A = json.loads(P.DESIGN_A.read_text())
CENSUS = json.loads(P.CENSUS.read_text())


def small() -> tuple[dict, dict, array]:
    """Two sites of four words and their four halves, and a table laid out as the split says."""
    a = dict(DESIGN_A, ram=dict(DESIGN_A["ram"], words=4, sites=DESIGN_A["ram"]["sites"][:2]))
    b = dict(DESIGN, ram=dict(DESIGN["ram"], words=4, halves=DESIGN["ram"]["halves"][:4]))
    table = array("q", [0]) * (2 * 4 * 36)
    for site in range(2):
        for address in range(4):
            for k, (low, high) in enumerate(P.PAIRS):
                far, at = 0x00800100 + address, 32 * (10 * site + k // 2) + 16 * (k % 2)
                table[(site * 4 + address) * 36 + low] = bram_decode.packed(far, at, 0)
                table[(site * 4 + address) * 36 + high] = bram_decode.packed(far, at + 8, 0)
    return b, a, table


class ThePrediction(unittest.TestCase):
    def test_the_stored_file_is_what_the_program_prints_and_what_the_readme_names(self) -> None:
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramb_predict.py")], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stderr), (0, ""))
        self.assertTrue(p.stdout == (STORED / "prediction.json").read_text())
        self.assertIn(f"`{hashlib.sha256((STORED / 'prediction.json').read_bytes()).hexdigest()}`", (STORED / "README.md").read_text())
        said = json.loads(p.stdout)
        self.assertEqual((said["schema"], said["label"], said["design"], len(said["sites"]), len(said["rule"])), ("bramb_prediction", "closed-book in its programs", "bram_b", 60, 36))
        self.assertEqual(said["rests_on"], {"the_table_of_bram_2_sha256": json.loads((P.TABLE_A / "table.json").read_text())["table"]["sha256"],
                                            "pairs_of_cells_that_lie_as_the_split_says": 1105920, "of": 1105920})
        self.assertEqual([(x["part"], x["reads"], x["frames"], x["halves_with_a_cell_in_a_frame_read"]) for x in said["the_outputs"]],
                         [("the columns of a row that have no candidate", 86, 256, []), ("one column with candidates", 43, 128, list(range(20, 40))), ("block type 0", 174, 516, [])])
        self.assertIn("the halves 20 to 39", (STORED / "README.md").read_text())

    def test_a_word_of_a_site_is_two_words_of_its_halves(self) -> None:
        b, a, table = small()
        said = P.predict(b, a, table, CENSUS, "x")
        self.assertEqual([(r["bit_of_the_site"], r["which_half"], r["address_less_the_site_s"], r["bit_of_the_half"]) for r in said["rule"]],
                         [(k, 0, 0, k) for k in range(16)] + [(16 + k, 1, 0, k) for k in range(16)] + [(32, 0, 0, 16), (33, 0, 0, 17), (34, 1, 0, 16), (35, 1, 0, 17)])
        self.assertEqual(said["sites"], [{"site": "RAMB36_X0Y0", "halves": ["RAMB18_X0Y0", "RAMB18_X0Y1"], "halves_by_number": [0, 1]},
                                         {"site": "RAMB36_X0Y1", "halves": ["RAMB18_X0Y2", "RAMB18_X0Y3"], "halves_by_number": [2, 3]}])
        self.assertEqual((said["rests_on"]["pairs_of_cells_that_lie_as_the_split_says"], P.pairs_held(a, table)), (2 * 4 * 18, 144))
        self.assertEqual(sorted(x for pair in P.PAIRS for x in pair), list(range(36)))
        self.assertEqual([x["halves_with_a_cell_in_a_frame_read"] for x in said["the_outputs"]], [[], [0, 1, 2, 3], []])
        self.assertEqual(sorted(said["forms"]), ["the address", "the bits", "the order", "the outputs", "the pair", "the sense", "the split"])

    def test_it_refuses_what_it_cannot_rest_on(self) -> None:
        b, a, table = small()

        def other(change) -> array:
            t = array("q", table); change(t); return t

        def named(d: dict, key: str, at: int, name: str) -> dict:
            its = [dict(x) for x in d["ram"][key]]; its[at]["name"] = name
            return dict(d, ram=dict(d["ram"], **{key: its}))

        for what, args, says in (
                ("a pair nine bits apart", (b, a, other(lambda t: t.__setitem__(16, t[16] + 2))), "site 0, address 0: the cell of bit 16 does not lie 8 bits above that of bit 0"),
                ("a pair in two frames", (b, a, other(lambda t: t.__setitem__(36 * 5 + 34, t[36 * 5 + 34] + (1 << 13)))), "site 1, address 1: the cell of bit 34 does not lie"),
                ("one of a pair inverted", (b, a, other(lambda t: t.__setitem__(1, t[1] | 1))), "the cell of bit 17 does not lie"),
                ("a cell without a place", (b, a, other(lambda t: t.__setitem__(3, bram_decode.NO_PLACE))), "the cell of bit 19 does not lie"),
                ("a pair over the end of a word", (b, a, other(lambda t: (t.__setitem__(0, t[0] + 56), t.__setitem__(16, t[16] + 56)))), "the cell of bit 16 does not lie"),
                ("a table of another length", (b, a, table[:-36]), "the table is not one of memories with words of 36 bits"),
                ("words of another width", (b, dict(a, ram=dict(a["ram"], width=18)), table), "the table is not one of memories with words of 36 bits"),
                ("three halves", (dict(b, ram=dict(b["ram"], halves=b["ram"]["halves"][:3])), a, table), "has not two memories of 18 bits for each of the other's of 36"),
                ("halves of other words", (dict(b, ram=dict(b["ram"], words=8)), a, table), "has not two memories of 18 bits"),
                ("a half of another kind", (named(b, "halves", 1, "RAMB36_X0Y1"), a, table), "is no name of a site of the kind RAMB18"),
                ("a half named twice", (named(b, "halves", 1, "RAMB18_X0Y0"), a, table), "a half is named twice"),
                ("a half elsewhere", (named(b, "halves", 3, "RAMB18_X1Y3"), a, table), "RAMB36_X0Y1: the design has no halves RAMB18_X0Y2 and RAMB18_X0Y3"),
                ("a site of another kind", (b, named(a, "sites", 0, "RAMB18_X0Y0"), table), "is no name of a site of the kind RAMB36"),
                ("a site named twice", (b, named(a, "sites", 1, "RAMB36_X0Y0"), table), "the halves are not each of one site")):
            with self.subTest(what), self.assertRaisesRegex(ValueError, says):
                P.predict(*args, CENSUS, "x")
        with self.assertRaises(ValueError):
            P.xy(None, "RAMB18")

    def test_no_program_reads_the_prediction(self) -> None:
        for path in sorted((ROOT / "host").glob("*.py")):
            if path.name != "bramb_predict.py":
                self.assertNotIn("bramb_prediction", path.read_text(), path.name)
                self.assertNotIn("bramb_predict", path.read_text(), path.name)


if __name__ == "__main__":
    unittest.main()
