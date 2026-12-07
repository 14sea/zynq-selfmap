"""The run of the fours on the host — docs/s4_plan.md, sections 45 and 46: the states and what is predicted of them,
the judge, and the run script's part. No board is touched.

The device, the design and where the cells of the RAM show are models (prober/twin_hal.c; the made-up device of the
stage-9 tests). Here the 256 cells lie in four frames of its column as S2.3 found them in four frames of the board's
— each cell at the word and bit of S2.3's map, the map's first frame being the made-up device's 0xa02 — and the sets
of four are those the script of section 45 wrote. So the states of the run are the states of the run on the board,
cell for cell, and its lists as long. The twin shows bit 5 only where a test tells it to, so that a run in which the
prediction holds, and runs in which it does not, can both be made."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_judge  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_b5_judge  # noqa: E402
import s4_b5_states as st  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
from test_prober_s2_3 import DESIGN, Run  # noqa: E402

FRAMES4 = (0xA02, 0xA03, 0xA04, 0xA05)
SETS = [[[61, 0], [61, 2], [62, 21], [62, 23]], [[61, 16], [61, 17], [62, 14], [62, 15]]]
FOUND = {"C_remainders": {"the_cells_of_the_ram": {"every_four_as_places": SETS}}}


REAL_MAP = json.loads(st.RAM_MAP.read_text())


def cells_of(swap: tuple[int, int] | None = None) -> list[tuple[int, int, int, int, int, int]]:
    """Where the 256 cells show on the made-up device: (RAM address, memory, frame address, word, bit, inverted). Each
    at the word and bit S2.3's map has it at, in the frame of the four that stands where the map's frame stands among
    its four. `swap`: two cells that show at each other's places."""
    real = sorted({e["address"].split("/")[0] for e in REAL_MAP["entries"]})
    place = {}
    for e in REAL_MAP["entries"]:
        far, word, bit = e["address"].split("/")
        place[e["cell"]] = (FRAMES4[real.index(far)], int(word), int(bit))
    if swap:
        place[swap[0]], place[swap[1]] = place[swap[1]], place[swap[0]]
    return [(n % st9.DEPTH, n // st9.DEPTH, *place[n], 0) for n in range(st9.CELLS)]


def map_of(cells) -> dict:
    """The made-up device's cells as S2.3's map has the real ones."""
    return {"entries": [{"cell": mem * st9.DEPTH + addr, "address": f"{far:#010x}/{word}/{bit}", "inverted": bool(inv)} for addr, mem, far, word, bit, inv in cells]}


CELLS = cells_of()
KNOWN = dict(DESIGN, census=T8.census(), candidates=H9.candidates_of(CELLS), ctl0_in_s2_2=H9.CTL0, ram_map=map_of(CELLS), fours=FOUND)
REAL = dict(DESIGN, fours=json.loads(st.FOUND.read_text()), ram_map=json.loads(st.RAM_MAP.read_text()))
REAL_CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
REAL_CANDIDATES = json.loads(st9.CANDIDATES.read_text())


def plan(known: dict = KNOWN) -> dict:
    return st.plan(st.KIND, None, known, known["census"], known["candidates"])


def twin(fault: str = "", cells=None, p: dict | None = None) -> tuple[dict, Run]:
    p = plan() if p is None else p
    return p, Run(states=p["states"], reads=p["reads"], cells=CELLS if cells is None else cells, fault=fault, w19=p["may_write"])


def judged(p: dict, r: Run, known: dict = KNOWN, words=None) -> dict:
    return s4_b5_judge.judge(r.words if words is None else words, known, s2_3_judge.planned_words(r.params, p["reads"], p["entries"], DESIGN))


def faults_for(p: dict, but: tuple = (), also: tuple = ()) -> str:
    """The twin told to show bit 5 after exactly the reads the plan predicts — but for some, and after some others.
    A read is (state, which read of the list); its frame read is the twin's read 2 + state x (reads a state) + which."""
    n = len(p["reads"])
    at = {(s, k) for s, said in enumerate(p["predicted"]) for k in range(n) if said["reads"][k]}
    return ",".join(f"bit5@{2 + s * n + k}" for s, k in sorted((at - set(but)) | set(also)))


_memo: dict = {}


def once(name: str, make):
    if name not in _memo:
        _memo[name] = make()
    return _memo[name]


def clean() -> tuple[dict, Run, dict]:
    def make():
        p, r = twin()
        return p, r, judged(p, r)
    return once("clean", make)


def as_predicted() -> tuple[dict, Run, dict]:
    def make():
        p, r = twin(faults_for(plan()))
        return p, r, judged(p, r)
    return once("as predicted", make)


class TheSets(unittest.TestCase):
    def test_the_sets_are_taken_from_the_file_and_the_cells_from_the_map(self) -> None:
        self.assertEqual([sorted(s) for s in st.sets_of(FOUND)], [[(61, 0), (61, 2), (62, 21), (62, 23)], [(61, 16), (61, 17), (62, 14), (62, 15)]])
        every = st.fours(FOUND, KNOWN["ram_map"])
        self.assertEqual([(f["frame"], f["set"]) for f in every], [(far, k) for far in FRAMES4 for k in (0, 1)])
        at = st.places_of(KNOWN["ram_map"])
        for f in every:
            self.assertEqual(f["cells"], sorted(f["cells"]))
            self.assertEqual({p for p, n in at[f["frame"]].items() if n in f["cells"]}, {tuple(p) for p in SETS[f["set"]]})
        self.assertEqual([f["cells"] for f in every], [f["cells"] for f in st.fours(REAL["fours"], REAL["ram_map"])], "the made-up device has the board's cells")
        self.assertEqual(SETS, REAL["fours"]["C_remainders"]["the_cells_of_the_ram"]["every_four_as_places"])

    def test_the_real_sets_are_the_cells_section_45_names(self) -> None:
        every = st.fours(REAL["fours"], REAL["ram_map"])
        self.assertEqual(len(every), 8)
        self.assertEqual([(f["frame"], f["cells"]) for f in every[:3]],
                         [(0x00401220, [40, 44, 122, 126]), (0x00401220, [188, 190, 200, 202]), (0x00401221, [41, 45, 123, 127])])
        self.assertEqual([f["cells"] for f in every[6:]], [[33, 37, 115, 119], [181, 183, 193, 195]])

    def test_a_file_that_does_not_have_the_sets_is_refused(self) -> None:
        def found(sets):
            return {"C_remainders": {"the_cells_of_the_ram": {"every_four_as_places": sets}}}
        for bad, why in (({}, "does not have them"), ({"C_remainders": None}, "does not have them"), (found([]), "no set"), (found("x"), "no set"),
                         (found([SETS[0], SETS[0]]), "the same set twice"), (found([SETS[0], list(reversed(SETS[0]))]), "the same set twice"),
                         (found([SETS[0][:3]]), "is not 4 places"), (found([SETS[0] + [[61, 5]]]), "is not 4 places"),
                         (found([SETS[0][:3] + [SETS[0][0]]]), "is not 4 places"), (found([[[61, 0], [61, 2], [62, 21], [62, True]]]), "is not 4 places"),
                         (found([[[61, 0], [61, 2], [62, 21], "x"]]), "is not 4 places")):
            self.assertRaisesRegex(ValueError, why, st.sets_of, bad)
        self.assertRaisesRegex(ValueError, "no cell of the map in 0x00000a02", st.fours, found([[[60, 0], [61, 2], [62, 21], [62, 23]]]), KNOWN["ram_map"])

    def test_a_map_that_is_not_every_cell_once_is_refused(self) -> None:
        entries = KNOWN["ram_map"]["entries"]
        self.assertRaisesRegex(ValueError, "does not have the 256 cells", st.places_of, {"entries": entries[:-1]})
        self.assertRaisesRegex(ValueError, "a place or a cell twice", st.places_of, {"entries": entries[:-1] + [dict(entries[-1], cell=3)]})
        self.assertRaisesRegex(ValueError, "a place or a cell twice", st.places_of, {"entries": entries[:-1] + [dict(entries[-1], address=entries[0]["address"])]})
        for address in ("0x00000a02/101/0", "0x00000a02/0/32", "0x00000a02/-1/0", "0x00000a02/0/-1"):
            self.assertRaisesRegex(ValueError, "no bit of a frame", st.places_of, {"entries": entries[:-1] + [dict(entries[-1], address=address)]})
        self.assertEqual(len(st.places_of({"entries": entries[:-1] + [dict(entries[-1], address="0x00000a02/100/31")]})[0xA02]), 65)


class TheStates(unittest.TestCase):
    def test_the_forty_states_of_the_real_run(self) -> None:
        sts = st.states(REAL["fours"], REAL["ram_map"])
        self.assertEqual(len(sts), 40)
        self.assertEqual([s["kind"] for s in sts], ["base"] + [k for _ in range(8) for k in ["part of a set"] * 3 + ["set"]]
                         + ["exchanged"] * 2 + ["sets"] * 2 + ["ones", "set from ones", "base"])
        self.assertEqual([s["cells"] for s in sts[1:5]], [[40], [40, 44], [40, 44, 122], [40, 44, 122, 126]])
        self.assertEqual([s["cells"] for s in sts[33:37]],
                         [[40, 44, 122, 136], [188, 190, 200, 204], [40, 44, 122, 126, 188, 190, 200, 202], [40, 41, 44, 45, 122, 123, 126, 127]])
        self.assertEqual((sts[0]["ram"], sts[39]["ram"], sts[37]["ram"]), ([0] * 64, [0] * 64, [15] * 64))
        self.assertEqual([n for n in range(256) if not st9.cell(sts[38]["ram"], n)], [40, 44, 122, 126])
        for s in sts:                                     # a state's RAM holds one in the cells it names and in no other
            self.assertEqual([n for n in range(256) if st9.cell(s["ram"], n)], s["cells"], s["name"])
        self.assertEqual(sts[33]["name"], "0x00401220, set 0 with its last cell exchanged")

    def test_the_exchanged_cell_is_the_next_above_in_the_same_frame(self) -> None:
        at = st.places_of(REAL["ram_map"])
        for f in st.fours(REAL["fours"], REAL["ram_map"])[:2]:
            new = st.exchanged(f, at[f["frame"]])
            self.assertEqual(new[:3], f["cells"][:3])
            self.assertIn(new[3], at[f["frame"]].values())
            self.assertFalse([n for n in at[f["frame"]].values() if f["cells"][3] < n < new[3]])
        top = max(at[0x00401220].values())
        self.assertRaisesRegex(ValueError, "no cell above the last", st.exchanged, {"frame": 0x00401220, "cells": [40, 44, 122, top]}, at[0x00401220])

    def test_sets_that_share_a_cell_at_once_are_the_cells_an_odd_number_of_them_have(self) -> None:
        self.assertEqual(st.together([1, 2, 3], [3, 4]), [1, 2, 4])
        self.assertEqual(st.together([5, 1], [7], [1, 9]), [5, 7, 9])
        shared = [SETS[0], [SETS[0][0], [61, 17], [62, 14], [62, 15]]]         # the second set has the first's first place
        found = {"C_remainders": {"the_cells_of_the_ram": {"every_four_as_places": shared}}}
        sts = st.states(found, REAL["ram_map"])
        both = next(s for s in sts if s["name"] == "0x00401220, all its sets at once")
        self.assertEqual((len(both["cells"]), len(set(both["cells"]))), (6, 6))
        for s in sts:
            self.assertEqual([n for n in range(256) if st9.cell(s["ram"], n)], s["cells"], s["name"])
        said = st.predicted_of_frame(both["ram"], found, st.places_of(REAL["ram_map"])[0x00401220])
        self.assertEqual((said["raised"], said["why"]), (False, "candidate (d)"))

    def test_a_map_with_cells_in_one_frame_asks_nothing_of_two(self) -> None:
        one = {"entries": [dict(e, address=f"0x00000a02/{n // 32}/{n % 32}") for n, e in enumerate(KNOWN["ram_map"]["entries"])]}
        found = {"C_remainders": {"the_cells_of_the_ram": {"every_four_as_places": [[[0, 0], [0, 1], [0, 2], [0, 3]]]}}}
        self.assertRaisesRegex(ValueError, "one frame only", st.states, found, one)


class ThePrediction(unittest.TestCase):
    def setUp(self) -> None:
        self.at = st.places_of(KNOWN["ram_map"])[0xA02]
        self.cell = {p: n for p, n in self.at.items()}
        self.a, self.b = ([self.cell[tuple(p)] for p in s] for s in SETS)

    def said(self, cells, ram=None) -> dict:
        return st.predicted_of_frame(st.ram_with(cells, ram), FOUND, self.at)

    def test_what_is_said_quiet(self) -> None:
        patterns = st.quiet_patterns(FOUND, self.at)
        self.assertEqual(len(patterns), 8)
        self.assertEqual(sorted(len(p) for p in patterns), [0, 4, 4, 8, 56, 60, 60, 64])
        self.assertEqual({why for p, why in patterns.items() if len(p) in (0, 64)}, {"stored"})
        self.assertEqual({why for p, why in patterns.items() if len(p) not in (0, 64)}, {"candidate (d)"})
        every = list(self.at.values())
        for cells, ram, why in (([], None, "stored"), (self.a, None, "candidate (d)"), (self.b, None, "candidate (d)"), (self.a + self.b, None, "candidate (d)"),
                                (every, None, "stored"), ([], st.ones(), "stored"), (self.a, st.ones(), "candidate (d)"), (self.a + self.b, st.ones(), "candidate (d)")):
            self.assertEqual((self.said(cells, ram)["raised"], self.said(cells, ram)["why"]), (False, why), (cells, ram is None))

    def test_fewer_than_four_places_from_a_quiet_pattern_is_raised(self) -> None:
        other = [n for n in self.at.values() if n not in self.a + self.b]
        for cells, off in ((self.a[:1], 1), (self.a[:2], 2), (self.a[:3], 1), (self.a[:3] + other[:1], 2), (self.a + other[:1], 1), (self.a + other[:3], 3),
                           (self.a + self.b[:2], 2), (other[:3], 3)):
            got = self.said(cells)
            self.assertEqual((got["raised"], got["why"], got["places_other_than_zero"]), (True, f"{off} place(s) from a pattern said quiet", len(cells)))
        self.assertTrue(self.said(self.a[:1], st.ones())["raised"])

    def test_four_places_and_more_from_every_quiet_pattern_is_not_predicted(self) -> None:
        other = [n for n in self.at.values() if n not in self.a + self.b]
        for cells in (other[:4], self.a[:2] + other[:2], other[:10]):
            self.assertRaisesRegex(ValueError, "nothing is predicted of it", self.said, cells)

    def test_cells_of_other_frames_say_nothing_of_a_frame(self) -> None:
        elsewhere = [n for n in range(256) if n not in self.at.values()][:5]
        self.assertEqual(self.said(elsewhere), self.said([]))

    def test_a_read_is_predicted_by_the_frames_it_delivers(self) -> None:
        p = plan()
        self.assertEqual(p["reads"], [(0xA00, 3), (0xA03, 3)])
        self.assertEqual(p["predicted"][0]["reads"], [False, False])
        self.assertEqual(p["predicted"][1]["reads"], [True, False], "one cell of frame 0xa02, which the first read delivers")
        self.assertEqual(p["predicted"][4]["reads"], [False, False], "the whole set")
        self.assertEqual(p["predicted"][9]["reads"], [False, True], "one cell of frame 0xa03, which the second read delivers")
        self.assertEqual(sum(sum(x["reads"]) for x in p["predicted"]), 26, "three of every set of four in four frames, and the two exchanged")
        self.assertEqual(sorted(p["predicted"][0]["frames"]), ["0x00000a02", "0x00000a03", "0x00000a04", "0x00000a05"])
        self.assertRaisesRegex(ValueError, "do not deliver every frame", st.predicted, p["states"], p["reads"][:1], FOUND, KNOWN["ram_map"])

    def test_the_real_run_predicts_every_state(self) -> None:
        p = st.plan(st.KIND, None, REAL, REAL_CENSUS, REAL_CANDIDATES)
        self.assertEqual((len(p["states"]), len(p["entries"]), len(p["log"]), p["reads"], p["may_write"], p["result_words"]),
                         (40, 13634, 13555, [(0x0040121E, 3), (0x00401221, 3)], 0x00111000, 67510))
        self.assertEqual(s4_b5_judge.LOG_ACCESSES, len(p["log"]), "the number the judge has written in it is the plan's")
        made_up = plan()
        self.assertEqual(([s["ram"] for s in made_up["states"]], len(made_up["log"])), ([s["ram"] for s in p["states"]], len(p["log"])),
                         "and the made-up device's run is that run, state for state")
        said = p["predicted"]
        self.assertEqual([x["reads"] for x in said[1:5]], [[True, False]] * 3 + [[False, False]])
        self.assertEqual([x["reads"] for x in said[9:13]], [[False, True]] * 3 + [[False, False]])
        self.assertEqual([x["reads"] for x in said[33:40]], [[True, False]] * 2 + [[False, False]] * 5)
        self.assertEqual(sum(sum(x["reads"]) for x in said), 26)
        self.assertEqual([said[s]["frames"]["0x00401220"]["why"] for s in (0, 4, 8, 35, 36, 37, 38)],
                         ["stored", "candidate (d)", "candidate (d)", "candidate (d)", "candidate (d)", "stored", "candidate (d)"])

    def test_what_is_no_plan(self) -> None:
        for args, why in (((st.KIND, 0), "one run"), (("singles", None), "one run")):
            self.assertRaisesRegex(ValueError, why, st.plan, *args, KNOWN, KNOWN["census"], KNOWN["candidates"])
        for less in ("fours", "ram_map"):
            known = {k: v for k, v in KNOWN.items() if k != less}
            self.assertRaisesRegex(ValueError, "were not given", st.plan, st.KIND, None, known, KNOWN["census"], KNOWN["candidates"])


class AgainstThePrediction(unittest.TestCase):
    SAID = [{"reads": [False, False], "frames": {}}, {"reads": [True, False], "frames": {}}, {"reads": [False, True], "frames": {}}]
    NAMES = ["base", "one", "two"]
    READS = [(0xA00, 3), (0xA03, 3)]

    def got(self, shown) -> dict:
        return s4_b5_judge.against_the_prediction(shown, self.SAID, self.NAMES, self.READS)

    def test_a_read_is_its_record(self) -> None:
        v = self.got([4, 7])                              # state 1, read 0 is record 2 + 1 x 2 + 0; state 2, read 1 is record 2 + 2 x 2 + 1
        self.assertEqual((v["holds"], v["reads"], v["predicted_to_show"], v["shown"], v["as_predicted"], v["otherwise"]), (True, 6, 2, 2, 6, []))
        self.assertEqual(v["by_state"][1], {"state": 1, "name": "one", "predicted": [True, False], "shown": [True, False]})

    def test_shown_where_it_was_not_predicted_and_not_shown_where_it_was(self) -> None:
        v = self.got([4, 6])
        self.assertEqual((v["holds"], v["as_predicted"], v["shown"]), (False, 4, 2))
        self.assertEqual(v["by_state"][2], {"state": 2, "name": "two", "predicted": [False, True], "shown": [True, False]})
        self.assertEqual([(o["state"], o["name"], o["read"], o["far"], o["record"], o["predicted"], o["shown"]) for o in v["otherwise"]],
                         [(2, "two", 0, "0x00000a00", 6, False, True), (2, "two", 1, "0x00000a03", 7, True, False)])
        v = self.got([])
        self.assertEqual((v["holds"], v["as_predicted"], len(v["otherwise"]), v["shown"]), (False, 4, 2, 0))
        v = self.got([2, 4, 7])
        self.assertEqual((v["holds"], [o["record"] for o in v["otherwise"]]), (False, [2]))

    def test_bit_5_after_a_record_that_is_no_read_of_the_list(self) -> None:
        v = self.got([0, 4, 7, 8])                        # the reference read; the last reference read
        self.assertEqual((v["holds"], v["otherwise"], v["after_records_that_are_no_read_of_the_list"], v["shown"]), (False, [], [0, 8], 2))


class TheJudge(unittest.TestCase):
    def test_a_run_in_which_bit_5_never_shows_goes_through_and_the_prediction_does_not_hold(self) -> None:
        p, r, v = clean()
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        self.assertEqual((v["run"]["kind"], len(v["run"]["states"]), v["run"]["states"][4]), ("fours", 40, "0x00000a02, set 0: 4 of 4"))
        self.assertEqual((v["finding"]["states_read_whole"], v["finding"]["frames"], v["finding"]["frames_as_the_map_gives"], v["finding"]["bits_otherwise"]),
                         (40, 240, 240, 0))
        b5 = v["bit_5_against_the_prediction"]
        self.assertEqual((b5["holds"], b5["reads"], b5["predicted_to_show"], b5["shown"], b5["as_predicted"], len(b5["otherwise"])), (False, 80, 26, 0, 54, 26))
        self.assertEqual({o["predicted"] for o in b5["otherwise"]}, {True})
        self.assertEqual(v["pl"]["writes_counted"]["shifts"], 0)
        self.assertEqual(len(v["records"]), 4 + 40 * 2)

    def test_a_run_in_which_bit_5_shows_as_predicted(self) -> None:
        p, r, v = as_predicted()
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        b5 = v["bit_5_against_the_prediction"]
        self.assertEqual((b5["holds"], b5["reads"], b5["predicted_to_show"], b5["shown"], b5["as_predicted"], b5["otherwise"]), (True, 80, 26, 26, 80, []))
        self.assertEqual(len(v["bit_5"]["shown_after_records"]), 26)
        self.assertEqual(v["bit_5"]["still_set_after_clearing"], [])
        self.assertEqual([x["shown"] for x in b5["by_state"][1:5]], [[True, False]] * 3 + [[False, False]])

    def test_a_set_of_four_that_raises_the_bit_and_a_part_of_one_that_does_not(self) -> None:
        base = plan()
        p, r = twin(faults_for(base, but=((2, 0),), also=((4, 0), (36, 1))))
        v = judged(p, r)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []), "what bit 5 does is the run's answer and no fault of it")
        b5 = v["bit_5_against_the_prediction"]
        self.assertEqual((b5["holds"], b5["as_predicted"], b5["shown"]), (False, 77, 27))
        self.assertEqual([(o["state"], o["read"], o["predicted"], o["shown"]) for o in b5["otherwise"]], [(2, 0, True, False), (4, 0, False, True), (36, 1, False, True)])
        self.assertEqual(b5["otherwise"][1]["name"], "0x00000a02, set 0: 4 of 4")
        self.assertEqual(b5["otherwise"][1]["frames_predicted"]["0x00000a02"], {"raised": False, "why": "candidate (d)", "places_other_than_zero": 4})

    def test_bit_5_that_stays_after_its_clearing_fails_this_run(self) -> None:
        p, r = twin("bit5@4,bit5stays")
        v = judged(p, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(len(v["problems"]), 1)
        self.assertRegex(v["problems"][0], r"bit 5 was still set after its clearing \(record\(s\) \[4, 5, .*\]\): what shows after the reads that follow says nothing of them")
        self.assertNotIn("bit_5_against_the_prediction", v, "and nothing is said of the prediction")
        self.assertEqual(s2_3_judge.judge(r.words, KNOWN, s2_3_judge.planned_words(r.params, p["reads"], p["entries"], DESIGN), rest=lambda c: c["out"])["problems"], [],
                         "the stage's judge reports it and does not judge it")

    def test_a_device_whose_cell_shows_elsewhere_than_the_map_has_it(self) -> None:
        p, r = twin(cells=cells_of(swap=(40, 8)))         # cell 40 is the first of the first set; both cells lie in frame 0xa02
        v = judged(p, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertRegex(" ".join(v["problems"]), r"bit\(s\) of the frames read are not what the first state's frames and the map give")
        self.assertEqual((v["finding"]["otherwise"][0]["state"], v["finding"]["otherwise"][0]["far"]), (1, "0x00000a02"))
        self.assertLess(v["finding"]["frames_as_the_map_gives"], v["finding"]["frames"])
        self.assertEqual(v["finding"]["bits_otherwise"] % 2, 0, "each such frame: the bit that should have turned and the one that did")

    def test_a_frame_with_a_bit_no_cell_accounts_for(self) -> None:
        p, r = twin("flip@7")                             # the frame read of state 2, second read of the list: one bit of its first frame
        v = judged(p, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertRegex(" ".join(v["problems"]), r"1 bit\(s\) of the frames read are not what")
        self.assertEqual((v["finding"]["bits_otherwise"], v["finding"]["otherwise"][0]["state"], v["finding"]["otherwise"][0]["far"]), (1, 2, "0x00000a03"))

    def test_a_ram_that_does_not_hold_through_the_reading_of_the_frames(self) -> None:
        p, r = twin("ramdisturb@6")
        v = judged(p, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertNotIn("bit_5_against_the_prediction", v)
        self.assertRegex(" ".join(v["problems"]), "the run did not complete")

    def test_nothing_is_said_of_the_prediction_in_a_run_that_did_not_complete(self) -> None:
        """Every state went through and every read is clean, but the reference frame read at the end is not the one
        read at first: a health stop. Nothing is made of such a run."""
        probe = clean()[1]
        frames = sum(1 for e in probe.dmas if int(e[5].split("=")[1]) > 1)
        self.assertEqual(frames, 1 + 40 * 2 + 1)
        p, r = twin(f"flip@{frames}")
        v = judged(p, r)
        self.assertEqual((r.status, v["verdict"], v["pl"]["passes_the_ram_held_through"]), (0x300, "FAIL", 40))
        self.assertEqual((v["run"], v["finding"]["frames"], "bit_5_against_the_prediction" in v), ({"kind": None, "states": None}, 0, False))

    def test_a_run_allowed_to_write_more_than_its_lists_write(self) -> None:
        p = plan()
        r = Run(states=p["states"], reads=p["reads"], cells=CELLS, w19=p["may_write"] | 1 << 0x04)    # the scratch register as well
        v = judged(p, r)
        self.assertEqual((r.status, v["verdict"]), (1, "FAIL"))
        self.assertEqual(v["problems"], [f"the run's word of what it may write is {p['may_write'] | 1 << 0x04:#010x}; the plan's lists write {p['may_write']:#010x}"])

    def test_the_states_of_another_run_are_not_this_run(self) -> None:
        p = plan()
        other = dict(p, states=p["states"][:5] + p["states"][6:])     # the same run but for one state
        other["entries"] = st9.accesses(other["states"], DESIGN)
        _, r = twin(p=dict(other, predicted=p["predicted"]))
        v = s4_b5_judge.judge(r.words, KNOWN, s2_3_judge.planned_words(r.params, other["reads"], other["entries"], DESIGN))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("the states the RAM read back as are not those of the run of the fours", v["problems"])
        self.assertEqual((v["run"], "bit_5_against_the_prediction" in v), ({"kind": None, "states": None}, False))

    def test_other_sets_or_another_map_make_another_plan_and_the_run_is_not_theirs(self) -> None:
        p, r, v = clean()
        found = {"C_remainders": {"the_cells_of_the_ram": {"every_four_as_places": [SETS[0], [[61, 16], [61, 17], [62, 14], [62, 16]]]}}}
        got = judged(p, r, known=dict(KNOWN, fours=found))
        self.assertEqual(got["verdict"], "FAIL")
        self.assertIn("the states the RAM read back as are not those of the run of the fours", got["problems"])
        got = judged(p, r, known=dict(KNOWN, ram_map=map_of(cells_of(swap=(40, 8)))))
        self.assertEqual(got["verdict"], "FAIL")
        self.assertNotIn("bit_5_against_the_prediction", got)
        for less in ("fours", "ram_map"):
            got = judged(p, r, known={k: x for k, x in KNOWN.items() if k != less})
            self.assertEqual(got["verdict"], "FAIL")
            self.assertRegex(" ".join(got["problems"]), "no plan can be made for the run: the file of the sets and the map of the RAM were not given")
        got = judged(p, r, known={k: x for k, x in KNOWN.items() if k != "candidates"})
        self.assertIn("the census and what S2.2 found were not given: the lists cannot be held to the plan of the run", got["problems"])

    def test_lists_that_are_not_the_plan_s(self) -> None:
        p, r, v = clean()
        known = dict(KNOWN, candidates=H9.candidates_of(CELLS + [(0, 0, 0xA06, 3, 3, 0)]))   # had S2.2 found a place in one frame more: one read more
        got = judged(p, r, known=known)
        self.assertEqual(got["verdict"], "FAIL")
        self.assertIn("the list of reads is not the one the plan makes for this run", got["problems"])
        self.assertEqual((got["finding"]["frames"], "bit_5_against_the_prediction" in got), (0, False), "nothing is made of reads that are not the plan's")
        self.assertEqual(got["run"]["kind"], "fours")
        longer = plan(known)                             # and the other way round: a run of three reads a state, judged as the run of two
        self.assertEqual(len(longer["reads"]), 3)
        _, r3 = twin(p=longer)
        got = s4_b5_judge.judge(r3.words, KNOWN, s2_3_judge.planned_words(r3.params, longer["reads"], longer["entries"], DESIGN))
        self.assertEqual(got["verdict"], "FAIL")
        self.assertIn("the list of reads is not the one the plan makes for this run", got["problems"])
        self.assertEqual((got["finding"]["frames"], "bit_5_against_the_prediction" in got), (0, False))

    def test_a_list_of_accesses_that_is_not_the_plan_s(self) -> None:
        p = plan()
        reg = st9.registers(DESIGN)
        entries = [(st9.A_READ, a, 0) if k == st9.A_EXPECT and a == reg["WRITES"] else (k, a, val) for k, a, val in p["entries"]]
        r = Run(states=p["states"], reads=p["reads"], cells=CELLS, entries=entries, w19=p["may_write"])
        got = s4_b5_judge.judge(r.words, KNOWN, s2_3_judge.planned_words(r.params, r.reads, entries, DESIGN))
        self.assertEqual(got["problems"], ["the list of accesses is not the one the plan makes for this run"])
        self.assertEqual((got["finding"]["frames"], "bit_5_against_the_prediction" in got), (0, False))

    def test_a_record_without_the_frames_its_read_delivers_is_said_and_nothing_breaks(self) -> None:
        p, r, v = as_predicted()
        hdr = s2_3_judge.hdr_words(r.words[32:64])
        for record in (2, 2 + 5 * 2 + 1):                # a read of the first state; a read of a later one
            words = list(r.words)
            at = hdr + record * s2_3_judge.REC + 14      # how many frames the record says its read delivered
            self.assertEqual(words[at], 3)
            words[at] = 2
            got = judged(p, r, words=words)
            self.assertEqual(got["verdict"], "FAIL")
            self.assertTrue(any(x.startswith(f"record {record}: ") and "where the read delivers 3" in x for x in got["problems"]), got["problems"])
            self.assertNotIn("bit_5_against_the_prediction", got)

    def test_ctl0_is_held_to_what_it_read_in_the_runs_of_s2_2(self) -> None:
        p, r, v = clean()
        self.assertEqual((v["registers"]["CTL0"]["value"], v["registers"]["CTL0"]["in_s2_2"]), (H9.CTL0, H9.CTL0))
        got = judged(p, r, known=dict(KNOWN, ctl0_in_s2_2="0x00000401"))
        self.assertEqual(got["problems"], ["CTL0 reads ['0x00000501']; in the runs of S2.2, in which the places of the RAM were found, it read 0x00000401"])
        self.assertNotIn("bit_5_against_the_prediction", got)
        got = judged(p, r, known={k: x for k, x in KNOWN.items() if k != "ctl0_in_s2_2"})
        self.assertEqual(got["problems"], ["what CTL0 read in the runs of S2.2 was not given: the run cannot be held to it"])

    def test_what_is_no_record_of_what_is_known_is_nothing_known(self) -> None:
        p, r, v = clean()
        for known in (True, None, [1], "x"):
            got = judged(p, r, known=known)
            self.assertEqual(got["verdict"], "FAIL")
            self.assertIn("the census was not given: the list of reads and the address register cannot be held to anything", got["problems"])

    def test_a_word_of_the_result_changed(self) -> None:
        p, r, v = as_predicted()
        hdr = s2_3_judge.hdr_words(r.words[32:64])
        for at, why in ((2, "status"), (hdr + 4 * s2_3_judge.REC + 2, "code")):
            words = list(r.words)
            words[at] ^= 0x100
            got = judged(p, r, words=words)
            self.assertIn(got["verdict"], ("FAIL", "INVALID"), why)

    def test_a_run_cut_short_is_no_run_of_the_fours(self) -> None:
        p, r = twin("short@9")
        v = judged(p, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertNotIn("bit_5_against_the_prediction", v)

    def test_the_command_judges_a_stored_result(self) -> None:
        H9.prepared()                                    # the command reads the run's set
        cmd = [sys.executable, "-B", str(ROOT / "host" / "s4_b5_judge.py")]
        r = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("s4_b5_judge.py <result.bin>", r.stdout)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smb5_"))
        r = subprocess.run(cmd + [str(tmp / "none.bin")], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.startswith("the result cannot be read: "), r.stderr), (2, True, ""))
        (tmp / "odd.bin").write_bytes(b"\0" * 7)
        r = subprocess.run(cmd + [str(tmp / "odd.bin")], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip(), r.stderr), (2, "the result is not a whole number of words", ""))
        import struct
        _, run, _ = as_predicted()                       # a result of the made-up device: the command holds it to the board's census, and says so
        (tmp / "result.bin").write_bytes(struct.pack("<%dI" % len(run.words), *run.words))
        r = subprocess.run(cmd + [str(tmp / "result.bin")], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr), (1, ""))
        v = json.loads(r.stdout)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any("the parameters the prober echoed are not the planned ones" in x for x in v["problems"]), v["problems"])
        self.assertNotIn("bit_5_against_the_prediction", v)


def through_the_run_script(fault: str = "", **quirks):
    """The run through the run script, on the pretend board, over the made-up device."""
    H9.prepared()
    exp = s1a_run.with_plan("s4_b5", json.loads(s1a_run.STAGES["s4_b5"]["expected"].read_text()), None, KNOWN)
    reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
    out = Path(scratch_dirs.mkdtemp(prefix="smoutb5_"))
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"))
    pl = s1a_run.pl_file(exp).read_bytes()
    u = H9.Board9(fault, far_rule="skip", card_has_s2a=True, cells=CELLS, **H9.device(KNOWN["census"], reads), **quirks)
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), KNOWN, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", "s9b50000.bin", "s4_b5")
    return rec, u, out


class ThroughTheRunScript(unittest.TestCase):
    def test_the_run_over_the_made_up_device(self) -> None:
        rec, u, out = through_the_run_script(faults_for(plan()))
        self.assertEqual((rec["verdict"], rec["problems"], rec["judge"]), ("PASS", [], "PASS"))
        self.assertEqual((rec["plan"]["kind"], rec["plan"]["share"], rec["plan"]["states"], rec["plan"]["reads"]), ("fours", None, 40, 2))
        self.assertEqual((rec["result_layout"], rec["result_words"], rec["pl_source"]), ("s4_b5", s4_b5_judge.HDR + 84 * 480, "card"))
        self.assertEqual((out / "result.bin").read_bytes(), u.twin_result)
        v = json.loads((out / "verdict.json").read_text())
        b5 = v["bit_5_against_the_prediction"]
        self.assertEqual((v["verdict"], v["run"]["kind"], b5["holds"], b5["shown"], b5["as_predicted"]), ("PASS", "fours", True, 26, 80))
        self.assertEqual((u.blobs[s1a_run.LIST_ADDR], u.blobs[s1a_run.ACC_ADDR]), ((out / "list.bin").read_bytes(), (out / "acc.bin").read_bytes()))
        order = [u.commands.index(c) for c in ("md.l 40000000 1", "loady 10180000", "loady 10190000", "loady 02000000", "go 02000000")]
        self.assertEqual(order, sorted(order))
        self.assertFalse([e for e in u.twin_lines if e.startswith("VIOLATION")])
        self.assertFalse([c for c in u.commands if c.startswith("loady") and f"{s1a_run.WBLK_ADDR:08x}" in c], "no write block is sent: the run is of the stage that reads")

    def test_a_run_in_which_bit_5_is_not_as_predicted_passes_through_the_run_script_and_says_so(self) -> None:
        rec, u, out = through_the_run_script(faults_for(plan(), also=((4, 0),)))
        v = json.loads((out / "verdict.json").read_text())
        b5 = v["bit_5_against_the_prediction"]
        self.assertEqual((rec["verdict"], v["verdict"], b5["holds"], [(o["state"], o["read"]) for o in b5["otherwise"]]), ("PASS", "PASS", False, [(4, 0)]))

    def test_what_the_twin_says_no_to_fails_through_the_run_script_as_well(self) -> None:
        for fault, status in (("ramdisturb@9", "0xa0b"), ("seu", "0x105")):
            rec, u, out = through_the_run_script(fault)
            self.assertEqual(rec["verdict"], "FAIL", fault)
            v = json.loads((out / "verdict.json").read_text())
            self.assertEqual((v["header"]["status"], "bit_5_against_the_prediction" in v), (status, False), fault)


class TheDesignSSide(unittest.TestCase):
    """What the judge says of the design from the log, as S2.3's judge says it of its runs — asked here with lists of
    accesses the plan does not make, so that the prober's own holding of a reading does not come first."""

    def custom(self, change, fault: str = "") -> dict:
        p = plan()
        entries = change(list(p["entries"]))
        r = Run(states=p["states"], reads=p["reads"], cells=CELLS, entries=entries, fault=fault, w19=p["may_write"])
        return s4_b5_judge.judge(r.words, KNOWN, s2_3_judge.planned_words(r.params, r.reads, entries, DESIGN))

    def test_a_counter_that_stands_still(self) -> None:
        p, r = twin("countstuck")
        v = judged(p, r)
        self.assertEqual((r.status, v["verdict"], len(v["problems"])), (1, "FAIL", 40))
        self.assertTrue(all("the design's clock did not go on" in x for x in v["problems"]))

    def test_a_list_that_does_not_read_the_ram_back_or_the_shift_registers(self) -> None:
        reg = st9.registers(DESIGN)
        marks = lambda e: [i for i, (kind, _, _) in enumerate(e) if kind == st9.A_MARK]   # noqa: E731

        def no_ram_after(e):                           # the readings of the RAM after the first state's frames taken out
            m = marks(e)
            return e[:m[0] + 1] + [x for x in e[m[0] + 1:m[1]] if x[1] not in (reg["RAM_ADDR"], reg["RAM_DATA"])] + e[m[1]:]
        v = self.custom(no_ram_after)
        self.assertIn("state 0: the RAM was not read back at every address before the frames and after them", v["problems"])
        self.assertNotIn("bit_5_against_the_prediction", v)

        def no_srl_after(e):
            m = marks(e)
            return e[:m[0] + 1] + [x for x in e[m[0] + 1:m[1]] if x[1] not in (reg["SRL_ADDR"], reg["SRL_DATA"])] + e[m[1]:]
        v = self.custom(no_srl_after)
        self.assertIn("state 0: the shift registers were not read at every address after the frames", v["problems"])

        def ram_changed_after(e):                      # after the first state's frames the list itself writes address 3, and holds the readings to that
            m = marks(e)
            after = list(e[m[0] + 1:m[1]])
            at = after.index((st9.A_WRITE, reg["RAM_ADDR"], 3))
            after[at + 1] = (st9.A_EXPECT, reg["RAM_DATA"], 0xF)
            after = [(k, a, val + 1) if a == reg["WRITES"] else (k, a, val) for k, a, val in after]      # one write more than the plan made
            return e[:m[0] + 1] + [(st9.A_WRITE, reg["RAM_ADDR"], 3), (st9.A_WRITE, reg["RAM_DATA"], 0xF)] + after + e[m[1]:]
        v = self.custom(ram_changed_after)
        self.assertIn("state 0: the RAM did not read back after the frames as before them", v["problems"])

    def test_readings_the_list_only_records_are_held_by_the_judge(self) -> None:
        reg = st9.registers(DESIGN)
        record_only = lambda which: (lambda e: [(st9.A_READ, a, 0) if k == st9.A_EXPECT and a == reg[which] else (k, a, val) for k, a, val in e])   # noqa: E731
        v = self.custom(record_only("WRITES"), fault="plcount")
        self.assertTrue(any("state 0: the design counted 65 write(s) and 0 shift(s); the log has 64 write(s) to the RAM and no shift" in x for x in v["problems"]), v["problems"])
        v = self.custom(record_only("SRL_DATA"), fault="srlmoves")
        self.assertTrue(any("the shift registers do not read as the design loads them" in x for x in v["problems"]), v["problems"])
        v = self.custom(record_only("WRITES"))
        self.assertEqual(v["problems"], ["the list of accesses is not the one the plan makes for this run"], "with a design that answers as it must, only that")

    def writes_of_the_plan(self) -> int:
        reg = st9.registers(DESIGN)
        return sum(1 for k, a, _ in plan()["entries"] if k == st9.A_WRITE and a == reg["RAM_DATA"])

    def test_the_count_of_writes_is_of_the_whole_run(self) -> None:
        p, r, v = clean()
        self.assertEqual(v["pl"]["writes_counted"], {"ram": self.writes_of_the_plan(), "shifts": 0})
        self.assertGreater(self.writes_of_the_plan(), 64 + 39, "the first state whole, and every later state at least one address")

    def test_ctl0_that_does_not_read_the_same_before_and_after(self) -> None:
        p, r, v = clean()
        self.assertEqual(list(v["registers"]["CTL0"]["values"]), [H9.CTL0])
        hdr = s2_3_judge.hdr_words(r.words[32:64])
        last = hdr + (len(v["records"]) - 2) * s2_3_judge.REC          # the read of CTL0 after the last state
        words = list(r.words)
        at = last + H9.FARBLK + 4
        self.assertEqual(words[at], int(H9.CTL0, 16))
        words[at] ^= 0x100
        got = judged(p, r, words=words)
        self.assertTrue(any("CTL0 does not read the same before and after" in x for x in got["problems"]), got["problems"])


class TheRunScript(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        H9.prepared()                                    # the set is written by the image's tests: here it is made sure of, once

    def setUp(self) -> None:
        self.base = json.loads(s1a_run.STAGES["s4_b5"]["expected"].read_text())

    def test_the_set_is_the_set_of_s2_3_but_for_its_name(self) -> None:
        other = json.loads(s1a_run.STAGES["s2_3s"]["expected"].read_text())
        self.assertEqual({k: v for k, v in self.base.items() if k != "stage"}, {k: v for k, v in other.items() if k != "stage"})
        self.assertIn("The run of the fours", self.base["stage"])
        self.assertEqual(int(self.base["params"][2], 16), 9, "stage 9: a run that reads")

    def test_the_plan_of_the_run_on_the_device(self) -> None:
        exp = s1a_run.with_plan("s4_b5", self.base, None)
        self.assertEqual(exp["plan"], {"kind": "fours", "share": None, "states": 40, "entries": 13634, "accesses": 13555, "reads": 2, "frames": 6,
                                       "first": "0x0040121e", "last": "0x00401223"})
        self.assertEqual((exp["records"], exp["result_words"]), (84, 67510))
        self.assertEqual(exp["result_words"], s4_b5_judge.HDR + 84 * s4_b5_judge.REC)
        self.assertEqual([int(exp["params"][k], 16) for k in (7, 16, 18, 19)], [40, 2, 13634, 0x00111000])
        self.assertRaisesRegex(ValueError, "the run of the fours is one run", s1a_run.with_plan, "s4_b5", self.base, 0)

    def test_what_the_run_script_gives_the_judge(self) -> None:
        known = s1a_run.known_for("s4_b5")
        self.assertEqual(known["fours"], json.loads(st.FOUND.read_text()))
        self.assertEqual(known["ram_map"], json.loads(st.RAM_MAP.read_text()))
        self.assertEqual((known["ctl0_in_s2_2"], "census" in known, "candidates" in known, known["id"]), ("0x00000501", True, True, DESIGN["id"]))
        self.assertEqual((s1a_run.PLANS_AT_RUN_TIME["s4_b5"], s1a_run.PLANNED_BY["s4_b5"], s1a_run.STAGES["s4_b5"]["judge"]), ("fours", st, s4_b5_judge))
        self.assertNotIn("s4", s1a_run.STAGES["s4_b5"], "it is no set of the stage that writes")

    def test_sets_or_a_map_that_are_not_stored(self) -> None:
        entry = s1a_run.STAGES["s4_b5"]
        try:
            s1a_run.STAGES["s4_b5"] = dict(entry, fours=ROOT / "evidence" / "no_such_directory" / "after_the_table.json")
            self.assertRaisesRegex(ValueError, r"s4_b5 is run over the sets of four and the map of the RAM, and evidence/no_such_directory/after_the_table.json is not stored",
                                   s1a_run.known_for, "s4_b5")
        finally:
            s1a_run.STAGES["s4_b5"] = entry
        self.assertIn("fours", s1a_run.known_for("s4_b5"))

    def test_its_result_is_known_by_its_layout(self) -> None:
        mine = (s4_b5_judge.HDR, s4_b5_judge.REC)
        self.assertEqual([name for name, m in s1a_run.STAGES.items() if (m["judge"].HDR, m["judge"].REC) == mine], ["s4_b5"])
        self.assertEqual(s4_b5_judge.HDR, 64 + 16 + 2 * 13555)
        self.assertEqual((s4_b5_judge.STAGE, s4_b5_judge.MAX_RECORDS), (9, (0x40000 - s4_b5_judge.HDR) // 480))

    def test_the_dry_run(self) -> None:
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s4_b5", "--dry-run"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("stage s4_b5, the run of the fours: 40 states, 13634 entries in the list of accesses, 2 reads a state, 0x0040121e .. 0x00401223", r.stdout.splitlines()[0])
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s4_b5", "--share", "0", "--dry-run"], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (2, "REFUSED: the run of the fours is one run"))

    def test_the_states_program_prints_the_run(self) -> None:
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_b5_states.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        self.assertIn("the run of the fours: 40 states, 13634 entries (13555 accesses), 2 reads a state (0x0040121e .. 0x00401223), may write 0x00111000", lines[0])
        self.assertEqual(len(lines), 1 + 2 * 40)
        self.assertIn("220 quiet (candidate (d))", lines[10])
        self.assertIn("220 RAISED (2 place(s) from a pattern said quiet)", lines[6])


if __name__ == "__main__":
    unittest.main()
