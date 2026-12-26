"""S4.0, S4.1 and S4.2 on the host — docs/s4_plan.md, sections 14, 15, 22, 24 and 25: the lists a run is given, the
sets, the judge of stage 10 and of the step, and the run script's part.

The device is the made-up one of the twin's tests (tests/test_prober_s2_2.py): the RAM's 256 cells lie in three frames
of a column of seven, the shift registers' places in four frames of a column of six. What the judge is given as
"stored by earlier steps" is made up to fit it, in the form the stored documents have."""
from __future__ import annotations

import json
import struct
import subprocess
import sys
import unittest
import unittest.mock
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_0_judge  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_1a_judge  # noqa: E402
import s4_1b_judge  # noqa: E402
import s4_1c_judge  # noqa: E402
import s4_2a_judge  # noqa: E402
import s4_2b_judge  # noqa: E402
import s4_judge  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
import test_prober_s2_3 as T9  # noqa: E402
import test_prober_s4 as T  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
import scratch_dirs  # noqa: E402
from test_prober_s2_3 import DESIGN  # noqa: E402
from test_prober_s4 import F, IMAGE_BYTES, IMAGE_SHA256, Run  # noqa: E402

BUILD = ROOT / "build" / "prober"
CENSUS = T8.census()
CELLS = T9.ram_map()                                   # (RAM address, memory, frame address, word, bit, inverted): frames 0xa03 to 0xa05
SRL_FRAMES = (0xB02, 0xB03, 0xB04, 0xB05)


def srl_cells() -> list[tuple[int, int, int, int, int, int]]:
    """Where the 128 outputs of the shift registers show: one place each, in four frames of the third column."""
    return [(a, k, SRL_FRAMES[k], 7 + a, (3 * a + k) % 32, 0) for k in range(4) for a in range(st9.SRL_DEPTH)]


def as_stored(cells) -> dict:
    """A map as an earlier step stored it, as far as S4 reads it: entries with an address frame/word/bit, and the
    number S2.3 gave the cell (64 x memory + RAM address), and whether the place reads the cell inverted."""
    return {"entries": [{"address": f"{far:#010x}/{word}/{bit}", "cell": st9.DEPTH * k + a, "inverted": bool(inv)} for a, k, far, word, bit, inv in cells]}


RAM_MAP, SRL_MAP = as_stored(CELLS), as_stored(srl_cells())
UNDER = {"IDCODE": "0x13722093", "CTL0": "0x00000501", "STAT": "0x401079fc", "COR0": "0xf2003fe5"}   # what the twin's registers read
COR1 = "0xf0000000"
_memo: dict = {}


def once(name, make):
    if name not in _memo:
        _memo[name] = make()
    return _memo[name]


def plan(kind: str) -> dict:
    return st.plan(kind, DESIGN, CENSUS, RAM_MAP, SRL_MAP)


def base_frames() -> dict:
    """What a run of S2.3's first state stored on this device: the frames of the RAM's column, by address."""
    def make():
        r = T9.Run(states=st9.code_run()[:1], reads=plan(st.NONE)["reads"], cells=CELLS, srl_cells=srl_cells())
        assert r.status == 1, r.status
        return s4_judge.frames_of_state_0(r.words)
    return once("base frames", make)


def known(kind: str, **over) -> dict:
    k = dict(DESIGN, census=CENSUS, ram_map=RAM_MAP, srl_map=SRL_MAP, registers_under_s2a=dict(UNDER))
    if kind in (st.NONE, st.ONES) + st.FLIPS:
        k["frames_of_s2_3_state_0"] = base_frames()
    if kind != st.NONE:
        k["cor1_in_s4_0"] = COR1
    k.update(over)
    return {a: b for a, b in k.items() if b is not None}


def twin(kind: str, fault: str = "", creg: str = "", **over) -> tuple[dict, Run]:
    p = plan(kind)
    words = {} if kind != st.NONE else {"w23": 0}
    words.update(over)
    return p, Run(kind, fault=fault, creg=creg, entries=p["entries"], wblk=p["wblk"], reads=p["reads"], cells=CELLS, srl_cells=srl_cells(), **words)


def planned(p: dict, r: Run) -> list[int]:
    return list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + p["wblk"]


def judged(kind: str, p: dict, r: Run, kn: dict | None = None, words=None, plan_words=None) -> dict:
    return s4_judge.judge_kind(r.words if words is None else words, known(kind) if kn is None else kn, planned(p, r) if plan_words is None else plan_words, kind)


def clean(kind: str) -> tuple[dict, Run, dict]:
    def make():
        p, r = twin(kind)
        return p, r, judged(kind, p, r)
    return once(("clean", kind), make)


def has(v: dict, text: str) -> bool:
    return any(text in p for p in v["problems"])


class Plan(unittest.TestCase):
    def test_the_run_with_no_write_is_the_first_state_of_s2_3_s_code_run(self):
        p = plan(st.NONE)
        self.assertEqual(p["entries"], st9.accesses(st9.code_run()[:1], DESIGN))
        self.assertEqual((len(p["states"]), p["writes"], p["wblk"], p["write"], p["write_list"]), (1, 0, [], None, []))
        self.assertEqual(p["reads"], s2_2_shares.reads_of(T9.COLUMN), "the column of the RAM alone")
        self.assertEqual(p["records"], 2 + 10 + len(p["reads"]))

    def test_the_three_runs_that_write(self):
        for kind, ram, made in ((st.LOADED, st9.base(), 0), (st.SET, st9.code(0), st9.DEPTH), (st.ONES, [15] * st9.DEPTH, st9.DEPTH)):
            p = plan(kind)
            e = p["entries"]
            marks = [(i, v) for i, (k, a, v) in enumerate(e) if k == st.A_MARK]
            self.assertEqual([v for _, v in marks], [st.MARK_FRAMES, st.MARK_END, st.MARK_WRITE, st.MARK_FRAMES, st.MARK_END, st.MARK_FRAMES, st.MARK_END],
                             "three states; the write in the middle one, before its frames")
            self.assertEqual([s["name"] for s in p["states"]], ["before", "the write", "after"])
            there = [st9.DEPTH * k + a for a, k, far, _, _, _ in CELLS if far == F]
            self.assertEqual((p["writes"], p["write_list"], p["write"]), (1, [(F, st.FLIP_NONE)], {
                "address": F, "next": F + 1, "cells": len(there), "cells_set": sum(st9.cell(ram, n) for n in there)}))
            reg = st9.registers(DESIGN)
            data_writes = [i for i, (k, a, v) in enumerate(e) if k == st.A_WRITE and a == reg["RAM_DATA"]]
            self.assertEqual(len(data_writes), made)
            self.assertTrue(all(i < marks[0][0] for i in data_writes), "the RAM is set before anything is read")
            self.assertEqual({v for k, a, v in e if k == st.A_EXPECT and a == reg["WRITES"]}, {made})
            readings = [v for k, a, v in e if k == st.A_EXPECT and a == reg["RAM_DATA"]]
            self.assertEqual(len(readings), 7 * st9.DEPTH, "seven sets of readings: two a state, and one more around the write")
            self.assertEqual(readings, ram * 7)
            self.assertEqual(sum(1 for k, a, v in e if k == st.A_READ and a == reg["COUNT"]), 14, "the counter twice in every set of readings")
            self.assertEqual(p["may_write"], st9.may_write(e, DESIGN))
            self.assertFalse(p["may_write"] >> 0x18 & 1, "no run shifts")
            self.assertEqual(p["reads"], s2_2_shares.reads_of(T9.COLUMN) + s2_2_shares.reads_of([0xB00 + m for m in range(6)]), "both columns")
            self.assertEqual(p["records"], 2 + 10 + 3 * len(p["reads"]) + 5)
            self.assertEqual(p["result_words"], p["hdr"] + p["records"] * 480)

    def test_what_the_frame_written_holds_of_what_the_state_set(self):
        """Section 20: the run `set` wrote a frame that held none of the cells its state set, and nothing here had
        asked. The plan now says, of the frame written, how many cells of the RAM the map has there and how many of
        them the state sets; `loaded` must set none, `ones` every one. On this made-up device the frame has 80 cells
        and code state 0 sets 43 of them."""
        there = sorted(st9.DEPTH * k + a for a, k, far, _, _, _ in CELLS if far == F)
        self.assertEqual((len(there), st.cells_in(RAM_MAP, F)), (80, there))
        self.assertEqual(st.cells_in(RAM_MAP, 0xA07), [])
        self.assertEqual([(plan(k)["write"]["cells"], plan(k)["write"]["cells_set"]) for k in (st.LOADED, st.SET, st.ONES)], [(80, 0), (80, 43), (80, 80)])
        self.assertEqual(st.written(st.SET, st9.base(), RAM_MAP, F), (80, 0), "the run `set` is held to no number")
        self.assertEqual(st.written(st.SET, [15] * st9.DEPTH, RAM_MAP, F), (80, 80))
        one = st9.single(there[0])
        all_but_one = [v ^ w for v, w in zip([15] * st9.DEPTH, one)]
        for kind, ram, said in ((st.ONES, st9.code(0), "is to write a frame whose cells are all set; its state sets 43 of the 80"),
                                (st.ONES, all_but_one, "is to write a frame whose cells are all set; its state sets 79 of the 80"),
                                (st.ONES, st9.base(), "is to write a frame whose cells are all set; its state sets 0 of the 80"),
                                (st.LOADED, one, "is to write a frame none of whose cells is set; its state sets 1 of the 80"),
                                (st.LOADED, [15] * st9.DEPTH, "is to write a frame none of whose cells is set; its state sets 80 of the 80")):
            with self.assertRaisesRegex(ValueError, said):
                st.written(kind, ram, RAM_MAP, F)
        with self.assertRaisesRegex(ValueError, "has no cell of the RAM in the frame written, 0x00000a07"):
            st.written(st.ONES, [15] * st9.DEPTH, RAM_MAP, 0xA07)
        self.assertEqual(st.SET_IN_THE_FRAME_WRITTEN, {st.LOADED: "none", st.ONES: "all", st.UP: "none", st.DOWN: "all"})
        self.assertEqual((st.SETS_THE_RAM, st.FLIPS, st.KINDS), ((st.SET, st.ONES, st.DOWN), (st.UP, st.DOWN), (st.NONE, st.LOADED, st.SET, st.ONES, st.UP, st.DOWN)))

    def test_a_map_whose_entries_name_no_cell_is_refused(self):
        first, second, *rest = [e for e in RAM_MAP["entries"] if e["address"].startswith(f"{F:#010x}/")]
        other = [e for e in RAM_MAP["entries"] if not e["address"].startswith(f"{F:#010x}/")]
        for name, changed, said in (("no number", [{"address": first["address"]}, second], "is of no cell of the RAM: None"),
                                    ("a number that is none", [dict(first, cell=True), second], "is of no cell of the RAM: True"),
                                    ("a cell the RAM has not", [dict(first, cell=256), second], "is of no cell of the RAM: 256"),
                                    ("a cell below the first", [dict(first, cell=-1), second], "is of no cell of the RAM: -1"),
                                    ("a cell twice in a frame", [first, dict(second, cell=first["cell"])], "has a cell twice in the frame 0x00000a03")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, said):
                    st.cells_in({"entries": changed + rest + other}, F)
        self.assertEqual(len(st.cells_in({"entries": [first, dict(other[0], cell=first["cell"])] + rest}, F)), 79, "a cell twice, in two frames, is not this function's to refuse")
        with self.assertRaisesRegex(ValueError, "the stored map has no entries"):
            st.cells_in({"entries": []}, F)
        with self.assertRaisesRegex(ValueError, "is of no cell of the RAM"):
            st.plan(st.LOADED, DESIGN, CENSUS, {"entries": [{"address": e["address"]} for e in RAM_MAP["entries"]]}, SRL_MAP)

    def test_the_block_of_a_run_that_writes_names_one_address_one_write_and_no_place(self):
        b = plan(st.LOADED)["wblk"]
        self.assertEqual(b, [st.WBLK_MAGIC, 1, F, 0, 0, 0, 0] + [0] * 24 + [1, F, st.FLIP_NONE])
        self.assertEqual(len(b), 34)

    def test_the_address_written_is_the_first_frame_with_cells_and_the_next_is_one_too(self):
        self.assertEqual(st.target(CENSUS, RAM_MAP), (F, F + 1))
        with self.assertRaises(ValueError):
            st.target(CENSUS, as_stored([c for c in CELLS if c[2] != F + 1]))    # the frame after the first has no cell
        with self.assertRaises(ValueError):
            st.target(CENSUS, as_stored([(0, 0, 0xA06, 1, 1, 0)]))               # the last of its column: nothing after it
        with self.assertRaises(ValueError):
            st.target(CENSUS, as_stored([(0, 0, 0xA03, 1, 1, 0), (0, 1, 0xA81, 1, 1, 0)]))   # two columns
        with self.assertRaises(ValueError):
            st.target(CENSUS, as_stored(CELLS + srl_cells()[:1]))                # every frame of the RAM, and one place in another column
        with self.assertRaises(ValueError):
            st.target(CENSUS, as_stored(CELLS + [(0, 0, 0x00C00000, 1, 1, 0)]))  # and one in a frame the census does not have
        for no_map in ({}, {"entries": []}, {"entries": [{"address": "a03/1/1"}]}, {"entries": [{}]}, [], None):
            with self.assertRaises(ValueError):
                st.frames_of(no_map)

    def test_on_the_board_s_own_records_the_write_is_at_the_first_frame_of_the_ram(self):
        """From the census and what S2.3 and S2.4 stored, and from nothing written in a program: the address the plan
        names (docs/s4_plan.md, section 13, point 6) and the two columns of 36 frames."""
        census = json.loads(s2_2_shares.CENSUS.read_text())
        ram, srl = json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text())
        self.assertEqual(st.target(census, ram), (0x00401220, 0x00401221))
        self.assertEqual(st.frames_of(ram), [0x00401220, 0x00401221, 0x00401222, 0x00401223])
        r = st.reads(st.LOADED, census, ram, srl)
        self.assertEqual((len(r), sum(n for _, n in r)), (24, 72))
        self.assertEqual((r[0][0], r[11][0] + r[11][1] - 1, r[12][0], r[23][0] + r[23][1] - 1), (0x00401200, 0x00401223, 0x00001800, 0x00001823))
        self.assertEqual(st.reads(st.NONE, census, ram, srl), r[:12])

    def test_a_block_that_cannot_be_is_not_made(self):
        ok = st.write_block([F], [(F, 3, 0x20)], [(F, 3 << 8 | 5)])
        self.assertEqual((ok[6], ok[7:10], ok[31:]), (1, [F, 3, 0x20], [1, F, 3 << 8 | 5]))
        for fars, places, entries in (([], [], [(F, st.FLIP_NONE)]), ([F] * 2, [], [(F, st.FLIP_NONE)]), ([F, F + 1, F + 2, F + 3, F + 4], [], [(F, st.FLIP_NONE)]),
                                      ([F], [(F + 1, 3, 1)], [(F, st.FLIP_NONE)]), ([F], [(F, 101, 1)], [(F, st.FLIP_NONE)]), ([F], [], [(F + 1, st.FLIP_NONE)]),
                                      ([F], [], [(F, 3 << 8 | 5)]), ([F], [(F, 3, 0x20)], [(F, 3 << 8 | 4)]), ([F], [(F, 3, 0x20)], [(F, 4 << 8 | 5)]),
                                      ([F], [], [(F, st.FLIP_NONE)] * 129), ([F], [(F, 0, 1)] * 9, [(F, st.FLIP_NONE)]), ([F], [], [])):
            with self.assertRaises(ValueError, msg=f"{fars} {places} {entries[:2]}"):
                st.write_block(fars, places, entries)
        self.assertEqual(st.write_block([], [], []), [])

    def test_the_bounds_and_the_layout_of_the_block_are_the_image_s(self):
        """What this program holds of the prober's is what prober/sm.h has: the four bounds, the mark, the block."""
        h = (ROOT / "prober" / "sm.h").read_text()
        import re
        def define(name: str) -> int:
            return int(re.search(rf"#define {name}\s+(0x[0-9A-Fa-f]+|\d+)u", h).group(1), 0)
        self.assertEqual((st.MAX_WRITE_FARS, st.MAX_PLACES, st.MAX_WRITES, st.MARK_WRITE, st.FLIP_NONE, st.WBLK_MAGIC),
                         tuple(define(n) for n in ("MAX_WRITE_FARS", "MAX_PLACES_W", "MAX_WRITES", "MARK_WRITE", "FLIP_NONE", "WBLK_MAGIC_VALUE")))
        self.assertEqual((st.REGS, st.WRITE_RECORDS, st.FRAME_WORDS), (define("REGS10"), define("WRITE_RECORDS"), define("FRAME_WORDS")))
        self.assertEqual((st.WB_FARS, st.WB_N_PLACES, st.WB_PLACES, st.WB_N_ENTRIES, st.WB_ENTRIES), (2, 2 + st.MAX_WRITE_FARS, 3 + st.MAX_WRITE_FARS,
                                                                                                      3 + st.MAX_WRITE_FARS + 3 * st.MAX_PLACES, 4 + st.MAX_WRITE_FARS + 3 * st.MAX_PLACES))
        self.assertIn("enum { WB_MAGIC, WB_N_FARS, WB_FARS, WB_N_PLACES = WB_FARS + MAX_WRITE_FARS, WB_PLACES,", h)
        self.assertEqual((s4_judge.P_USED, s4_judge.STAGE, s4_judge.C_W_UNSTABLE, s4_judge.C_W_GATE), (0xF7FD82BF, 10, define("C_W_UNSTABLE"), define("C_W_GATE")))
        self.assertEqual((s4_judge.OP_REG, s4_judge.OP_WREAD, s4_judge.KIND_WRITE, s4_judge.WS_WORDS, s4_judge.WS_DATA),
                         (define("OP10_REG"), define("OP10_WREAD"), define("KIND_WRITE"), 231, define("WS_DATA")))

    def test_no_run_of_another_kind(self):
        for what in (st.states, lambda k: st.accesses(k, DESIGN)):
            with self.assertRaises(ValueError):
                what("both")


class TheJudge(unittest.TestCase):
    def test_the_three_runs_pass_on_the_twin(self):
        for kind in st.KINDS:
            p, r, v = clean(kind)
            self.assertEqual((v["verdict"], v["problems"]), ("PASS", []), kind)
            self.assertEqual((v["run"]["went_through"], v["run"]["kind"], r.n_records), (True, kind, p["records"]))
            self.assertEqual(v["expected_console"], ["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])
            self.assertEqual(len(v["writes"]), 0 if kind == st.NONE else 2 if kind in st.FLIPS else 1)
            self.assertEqual(v["frames"]["bits_that_differ"], 1 if kind in st.FLIPS else 0, "the bit a run of S4.2 turns over, while it is turned over")
            self.assertEqual("turned_over" in v["frames"], kind in st.FLIPS, "the verdicts of the runs made before S4.2 keep their form")

    def test_what_the_verdict_of_a_write_says(self):
        for kind in (st.LOADED, st.SET, st.ONES):
            p, r, v = clean(kind)
            w = v["writes"][0]
            self.assertEqual((w["address"], w["flip"], w["sent"], w["b_is_a"], w["stream_is_the_plan_s"], w["c_is_what_was_sent"], w["whole"]),
                             (f"{F:#010x}", None, True, True, True, True, True))
            self.assertEqual(len(w["records"]), 5)
            self.assertEqual(w["stat_after"], UNDER["STAT"])
            self.assertIn("that a frame was written", v["run"]["what_it_cannot_show"])
            self.assertEqual(v["registers_held_to"], dict(UNDER, COR1=COR1))
            self.assertEqual(v["pl"]["writes_to_the_ram_by_user_logic"], 0 if kind == st.LOADED else 64)

    def test_s4_0_reports_cor1_and_what_follows_from_it(self):
        p, r, v = clean(st.NONE)
        self.assertEqual((v["finding"]["COR1"], v["finding"]["RBCRC_EN"]), (COR1, 0))
        self.assertIn("it is not zero", v["finding"]["what_follows"])
        self.assertEqual(v["frames"]["held_to_s2_3_s_first_state"], 7)
        p, r = twin(st.NONE, creg="cor1:00000000")
        v = judged(st.NONE, p, r)
        self.assertEqual((v["verdict"], v["finding"]["COR1"], v["finding"]["what_follows"]), ("PASS", "0x00000000", "the word S4.1's runs are given for COR1"))
        p, r = twin(st.NONE, creg="cor1:00000100")
        v = judged(st.NONE, p, r)
        self.assertEqual((v["verdict"], v["finding"]["RBCRC_EN"]), ("PASS", 1), "the run passes: the judge has no known answer for COR1 (outcome 2)")
        self.assertIn("S4 STOPS HERE", v["finding"]["what_follows"])
        self.assertEqual(v["registers"]["COR1"]["fields"]["RBCRC_EN"], 1)

    def test_a_register_that_does_not_read_what_s3_0_read(self):
        for creg, name in (("ctl0:00000401", "CTL0"), ("cor0:02003fe5", "COR0"), ("stat:401079fd", "STAT"), ("idcode:13722094", "IDCODE")):
            p, r = twin(st.NONE, creg=creg)
            v = judged(st.NONE, p, r)
            self.assertEqual(v["verdict"], "FAIL", creg)
            self.assertTrue(has(v, f"{name} reads "), creg)

    def test_s4_0_a_frame_that_is_not_what_s2_3_stored(self):
        p, r, _ = clean(st.NONE)
        base = {k: list(v) for k, v in base_frames().items()}
        base[f"{0xA04:#010x}"][17] ^= 1 << 9
        v = judged(st.NONE, p, r, known(st.NONE, frames_of_s2_3_state_0=base))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the frame 0x00000a04 differs from what S2.3's code run stored for that state in 1 bit(s): word 17 bit 9"))
        del base[f"{0xA06:#010x}"]
        v = judged(st.NONE, p, r, known(st.NONE, frames_of_s2_3_state_0=base))
        self.assertTrue(has(v, "S2.3's code run has no reading of 0x00000a06"))


REC, DATA, FARBLK = 480, 76, 68


class TheJudgeAndAFlip(unittest.TestCase):
    def test_a_run_that_changes_a_bit_is_held_to_its_flip_by_the_stage_and_is_no_run_of_s4_1(self):
        """The flip the image has from the start (S4.2's), in the lists of S4.1: the judge of the stage makes the stream
        again from reading B with the flip, and holds reading C to what was sent; the step says the run is not its own."""
        p = plan(st.LOADED)
        cells = {(c[2], c[3], c[4]) for c in CELLS}
        word, bit = next((w, b) for w in range(1, 101) for b in range(32) if (F, w, b) not in cells)   # a bit of the frame that is no cell of the RAM
        wblk = st.write_block([F], [(F, word, 1 << bit)], [(F, word << 8 | bit)])
        r = Run(st.LOADED, entries=p["entries"], wblk=wblk, reads=p["reads"], cells=CELLS, srl_cells=srl_cells())
        self.assertEqual((r.status, r.violations), (1, []))
        words = list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + wblk
        v = s4_judge.judge(r.words, known(st.LOADED), words)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        w = v["writes"][0]
        self.assertEqual((w["flip"], w["b_is_a"], w["stream_is_the_plan_s"], w["c_is_what_was_sent"]), ({"word": word, "bit": bit}, True, True, True))
        at = r.write_at()
        sent, b = r.rec(at)["stream"][23:225], r.rec(at - 1)["frames"][0] + r.rec(at - 1)["frames"][1]
        self.assertEqual([(j, sent[j] ^ b[j]) for j in range(202) if sent[j] != b[j]], [(word, 1 << bit)], "what was sent is reading B with that one bit changed")
        v = s4_judge.judge_kind(r.words, known(st.LOADED), words, st.LOADED)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the write in state 1 changes a bit: no run of S4.0 or S4.1 does"), v["problems"][:4])
        self.assertTrue(has(v, f"state 1: the frame {F:#010x} differs from its reading in state 0 in 1 bit(s)"))
        self.assertTrue(has(v, f"state 2: the frame {F:#010x} differs from its reading in state 0 in 1 bit(s)"))

    def test_the_records_of_the_writes_count_in_what_the_result_s_area_holds(self):
        par = list(clean(st.LOADED)[1].params)

        def with_writes(n: int) -> list[int]:
            q = list(par); q[7], q[16], q[18], q[20] = 3, 170, 6 + n, n      # three states of 170 reads; the list is its marks alone
            return q
        self.assertEqual((s4_judge.n_records(with_writes(4)), s4_judge.hdr_words(with_writes(4))), (12 + 510 + 20, 82))
        self.assertTrue(s4_judge.params_valid(with_writes(4)), "542 records after a header of 82 words: 260,242 words")
        self.assertFalse(s4_judge.params_valid(with_writes(5)), "547 records: 262,642 words; the area holds 262,144")
        self.assertLess(82 + (12 + 510) * REC, st.RESULT_MAX_WORDS, "it is the records of the writes that do not fit")

    def test_the_frames_of_s2_3_s_first_state_are_taken_from_records_that_are_its_reads_read_cleanly(self):
        r = T9.Run(states=st9.code_run()[:1], reads=plan(st.NONE)["reads"], cells=CELLS, srl_cells=srl_cells())
        hdr = r.words[7]
        self.assertEqual(s4_judge.frames_of_state_0(r.words), base_frames())
        for word, value in ((1, 2), (2, 0x10), (12, 1), (15, 0)):          # another kind, a code, another state, another read of the list
            words = list(r.words); words[hdr + 3 * REC + word] = value
            with self.assertRaisesRegex(ValueError, "record 3 of the stored result is not read 1 of its first state"):
                s4_judge.frames_of_state_0(words)


def tampered(kind: str, change, fault: str = "") -> dict:
    """The verdict on a result with words changed after the run: `change(words, at)`, `at(record, word)` the place of a
    word of a record."""
    p, r = twin(kind, fault=fault) if fault else clean(kind)[:2]
    words = list(r.words)
    change(words, lambda rec, word: r.hb + rec * REC + word)
    return judged(kind, p, r, words=words)


class TheJudgeAndWhatWentWrong(unittest.TestCase):
    """Every outcome section 14 names beforehand that a twin can meet: the verdict, and that the judge's own reading of
    the raw words agrees with where the prober stopped (nothing is said of a header that does not fit its records)."""

    def test_the_outcomes(self):
        base = clean(st.LOADED)[1]
        b_read = 1 + len(base.reads) + 2               # the frame reads up to reading B: the reference, state 0's, reading A, reading B
        for fault, creg, status, said in (
                ("wother@1", "", 0xB42, "reading C was not what was sent"), ("wnext@1", "", 0xB42, "reading C was not what was sent"),
                ("wstat@1", "", 0xB43, "STAT after the write was not STAT before the first state"),
                ("werr@1", "", 0x221, "the run did not complete: status 0x221"), ("wdrop@1", "", 0x223, "the run did not complete: status 0x223"),
                ("wtimeout@1", "", 0x222, "the run did not complete: status 0x222"),
                ("wram@1", "", 0xA0A, "the RAM reads 0x4 at address 9; by the log user logic left 0x0 there — after the write"),
                ("wsrl@1", "", 0xA0A, "the shift registers read 0xe at address 3; the design loads 0xf"),
                ("wcount@1", "", 0xA0A, "the design counted 1 write(s) and 0 shift(s); the log has 0 write(s)"),
                ("", "idcode:13722094", 0xB44, "a gate of the write did not hold"), ("", "ctl0:00000401", 0xB44, "a gate of the write did not hold"),
                ("", "cor1:f0000100", 0xB44, "a gate of the write did not hold"),
                (f"flip@{b_read}", "", 0xB40, "reading B was not reading A: nothing was sent"),
                ("wbuf@30", "", 0xB41, "the prober refused the buffer: nothing was sent"), ("wbuf@11", "", 0xB41, "the prober refused the buffer"),
                ("wfar@1", "", 1, "state 1: the frame 0x00000a05 differs from its reading in state 0 in 1 bit(s)"),
                ("winit@1", "", 1, "an edge of INIT is recorded in INT_STS"), ("wctl0@1", "", 1, "CTL0 does not read the same every time"),
                ("countstuck", "", 1, "the design's clock did not go on"),
                ("wreset@1", "", 1, "it went back: the design began again, or its clock is not the one it had — after the write")):
            with self.subTest(fault or creg):
                p, r = twin(st.LOADED, fault=fault, creg=creg)
                v = judged(st.LOADED, p, r)
                self.assertEqual((r.status, v["verdict"]), (status, "FAIL"))
                self.assertTrue(has(v, said), v["problems"][:3])
                self.assertFalse([x for x in v["problems"] if "the header's" in x or "by its raw words" in x or "A STREAM" in x or "schedule" in x], v["problems"][:4])
                self.assertEqual(v["run"]["went_through"], status == 1, "a run that went through and is failed by what it read is still whole")

    def test_stat_that_read_otherwise_after_the_write_is_said_of_the_register_too(self):
        p, r = twin(st.LOADED, fault="wstat@1")
        self.assertTrue(has(judged(st.LOADED, p, r), "STAT does not read the same every time"))

    def test_which_gate_and_that_nothing_was_sent(self):
        for creg, name in (("idcode:13722094", "IDCODE"), ("ctl0:00000401", "CTL0"), ("cor1:f0000100", "COR1")):
            p, r = twin(st.LOADED, creg=creg)
            v = judged(st.LOADED, p, r)
            self.assertEqual((v["writes"][0]["gate_that_did_not_hold"], v["writes"][0]["sent"]), (name, False))

    def test_what_passes_and_is_reported(self):
        """Bit 5 after the write: recorded, cleared alone, no stop (outcome 20). A write that is not taken, and a second
        frame that is written too: nothing S4.1 reads tells them from a clean run."""
        p, r = twin(st.LOADED, fault="wbit5@1")
        v = judged(st.LOADED, p, r)
        w = r.write_at()
        self.assertEqual((v["verdict"], v["bit_5"]["shown_after_records"], v["bit_5"]["cleared_after_records"]), ("PASS", [w], [w]))
        p, r = twin(st.LOADED, fault="bit5@3")
        v = judged(st.LOADED, p, r)
        self.assertEqual((v["verdict"], len(v["bit_5"]["shown_after_records"])), ("PASS", 1))
        for fault in ("wignored@1", "wpad@1"):
            p, r = twin(st.LOADED, fault=fault)
            v = judged(st.LOADED, p, r)
            self.assertEqual((v["verdict"], v["problems"]), ("PASS", []), fault)

    def test_the_other_runs_are_judged_the_same_way(self):
        for kind in (st.SET, st.ONES):
            for fault, said in (("wother@1", "reading C was not what was sent"), ("wram@1", "the RAM reads")):
                p, r = twin(kind, fault=fault)
                v = judged(kind, p, r)
                self.assertEqual(v["verdict"], "FAIL", (kind, fault))
                self.assertTrue(has(v, said), (kind, fault))
            self.assertEqual(clean(kind)[2]["pl"]["writes_to_the_ram_by_user_logic"], st9.DEPTH)
        p, r, _ = clean(st.LOADED)
        self.assertTrue(has(judged(st.ONES, p, r), "the list of accesses is not the one the step has for this design"))
        p, r, _ = clean(st.SET)
        v = judged(st.ONES, p, r)
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this design"))
        self.assertTrue(has(v, "cell(s) of the RAM read as S2.3 stored them for the RAM all zero, and this run sets them"), "a run that set half the cells, held to the run that sets all")


def by_states(r: Run, p: dict) -> dict:
    """The frames of a run by state and address, as the judge of the step has them: read here from the records."""
    got: dict = {}
    s4_judge.judge(r.words, known(st.ONES), planned(p, r), rest=lambda c: got.update(c=c) or s4_judge.step(c, st.ONES))
    out: dict = {}
    for rec in got["c"]["recs"]:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                out.setdefault(rec["repeat"], {})[rec["far"] + j] = list(frame)
    return out


class TheFrameWrittenIsNotTheFrameLoaded(unittest.TestCase):
    """The run that sets every cell of the RAM (section 22): its frames against those S2.3 stored for the RAM all
    zero, and the bits that differ against S2.3's map. On the made-up device: 256 cells in three frames, 80 of them in
    the frame written; S2.3's first state read the seven frames of the column."""

    PLACES = {(far, word, bit): st9.DEPTH * k + a for a, k, far, word, bit, _ in CELLS}

    def test_every_cell_differs_at_its_place_and_nothing_else_does(self):
        p, r, v = clean(st.ONES)
        self.assertEqual(v["frames"].get("against_s2_3_s_first_state"), {
            "frames_s2_3_stored": 7, "cells_the_state_sets": 256,
            "states": [{"state": s, "frames_held": 7, "bits_that_differ": 256, "of_them_cells_the_state_sets": 256, "in_the_frame_written": 80} for s in range(3)],
            "frame_written": {"address": f"{F:#010x}", "cells": 80, "cells_the_state_sets": 80}})
        for kind in (st.NONE, st.LOADED, st.SET):
            self.assertNotIn("against_s2_3_s_first_state", clean(kind)[2]["frames"], kind)

    def test_the_function_on_frames_made_up_for_it(self):
        p, r, _ = clean(st.ONES)
        frames, base, ones = by_states(r, p), base_frames(), [15] * st9.DEPTH
        self.assertEqual(sorted(frames), [0, 1, 2])
        got = s4_judge.against_the_base(frames, base, RAM_MAP, ones, F)
        self.assertEqual((got["problems"], len(got["said"]["states"])), ([], 3))
        # a run that set the cells of code state 0, held to that state: the bits that differ are those cells, and no problem
        ps, rs, _ = clean(st.SET)
        got = s4_judge.against_the_base(by_states(rs, ps), base, RAM_MAP, st9.code(0), F)
        self.assertEqual(got["problems"], [])
        self.assertEqual((got["said"]["cells_the_state_sets"], got["said"]["frame_written"]), (128, {"address": f"{F:#010x}", "cells": 80, "cells_the_state_sets": 43}))
        self.assertEqual([(x["bits_that_differ"], x["of_them_cells_the_state_sets"], x["in_the_frame_written"]) for x in got["said"]["states"]], [(128, 128, 43)] * 3)
        # and held to the run that sets none: every one of those bits is a problem, and none is passed over as a cell
        got = s4_judge.against_the_base(by_states(rs, ps), base, RAM_MAP, st9.base(), F)
        self.assertEqual(len(got["problems"]), 3)
        self.assertRegex(got["problems"][0], r"^state 0: 128 bit\(s\) differ from what S2.3 stored for the RAM all zero that are no cell this run sets — the first: "
                                             r"0x00000a0\d, word \d+, bit \d+, which the map has as cell \d+$")

    def test_a_bit_that_is_no_cell_and_a_cell_that_is_not_set(self):
        p, r, _ = clean(st.ONES)
        frames, base, ones = by_states(r, p), base_frames(), [15] * st9.DEPTH
        (far, word, bit), n = min(self.PLACES.items())
        no_cell = next((F, w, b) for w in range(101) for b in range(32) if (F, w, b) not in self.PLACES)
        # in the run's frames, in the last state only
        there = json.loads(json.dumps({s: {str(a): f for a, f in fr.items()} for s, fr in frames.items()}))
        changed = {int(s): {int(a): f for a, f in fr.items()} for s, fr in there.items()}
        changed[2][far][word] ^= 1 << bit
        changed[2][no_cell[0]][no_cell[1]] ^= 1 << no_cell[2]
        got = s4_judge.against_the_base(changed, base, RAM_MAP, ones, F)
        self.assertEqual(got["problems"], [
            f"state 2: 1 bit(s) differ from what S2.3 stored for the RAM all zero that are no cell this run sets — the first: {no_cell[0]:#010x}, word {no_cell[1]}, bit {no_cell[2]}",
            f"state 2: 1 cell(s) of the RAM read as S2.3 stored them for the RAM all zero, and this run sets them — the first: cell {n} at {far:#010x}, word {word}, bit {bit}"])
        self.assertEqual([(x["bits_that_differ"], x["of_them_cells_the_state_sets"]) for x in got["said"]["states"]], [(256, 256), (256, 256), (256, 255)])
        # in a frame the map has no cell in: it is held too
        elsewhere = min(a for a in frames[0] if f"{a:#010x}" in base and a not in {k[0] for k in self.PLACES})
        changed = {s: {a: list(f) for a, f in fr.items()} for s, fr in frames.items()}
        changed[1][elsewhere][100] ^= 1 << 31
        got = s4_judge.against_the_base(changed, base, RAM_MAP, ones, F)
        self.assertEqual(got["problems"], [f"state 1: 1 bit(s) differ from what S2.3 stored for the RAM all zero that are no cell this run sets — the first: {elsewhere:#010x}, word 100, bit 31"])
        # a frame S2.3 did not store is not held, whatever it reads: the shift registers' column
        beyond = max(frames[0])
        self.assertNotIn(f"{beyond:#010x}", base)
        changed = {s: {a: list(f) for a, f in fr.items()} for s, fr in frames.items()}
        changed[0][beyond][0] ^= 1
        self.assertEqual(s4_judge.against_the_base(changed, base, RAM_MAP, ones, F)["problems"], [])

    def test_a_frame_of_the_map_that_was_not_read_or_not_stored(self):
        p, r, _ = clean(st.ONES)
        frames, base, ones = by_states(r, p), base_frames(), [15] * st9.DEPTH
        fewer = {s: {a: f for a, f in fr.items() if not (s == 1 and a == F + 1)} for s, fr in frames.items()}
        got = s4_judge.against_the_base(fewer, base, RAM_MAP, ones, F)
        self.assertEqual(got["problems"], [f"state 1: the frame {F + 1:#010x}, in which S2.3 found cells of the RAM, was not read, or S2.3's code run stored no reading of it"])
        self.assertEqual([x["state"] for x in got["said"]["states"]], [0, 2])
        got = s4_judge.against_the_base(frames, {k: v for k, v in base.items() if k != f"{F:#010x}"}, RAM_MAP, ones, F)
        self.assertEqual((len(got["problems"]), got["said"]["states"]), (3, []))
        self.assertIn(f"the frame {F:#010x}", got["problems"][0])

    def test_a_map_that_is_not_one(self):
        p, r, _ = clean(st.ONES)
        frames, base, ones = by_states(r, p), base_frames(), [15] * st9.DEPTH
        entries = RAM_MAP["entries"]
        for name, changed, said in (("a place twice", [dict(entries[1], address=entries[0]["address"])] + entries[:1] + entries[2:], "twice, or it is no place of a frame"),
                                    ("a word a frame has not", [dict(entries[0], address=f"{F:#010x}/101/0")] + entries[1:], "twice, or it is no place of a frame"),
                                    ("a bit a word has not", [dict(entries[0], address=f"{F:#010x}/3/32")] + entries[1:], "twice, or it is no place of a frame"),
                                    ("a cell missing", entries[1:], "does not have every cell of the RAM once"),
                                    ("a cell twice", [dict(entries[0], cell=entries[1]["cell"])] + entries[1:], "does not have every cell of the RAM once")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, said):
                    s4_judge.against_the_base(frames, base, {"entries": changed}, ones, F)

    def test_the_judge_says_it(self):
        p, r, _ = clean(st.ONES)
        (far, word, bit), n = min(self.PLACES.items())
        k = known(st.ONES)
        base = {a: list(f) for a, f in k["frames_of_s2_3_state_0"].items()}
        base[f"{far:#010x}"][word] ^= 1 << bit                    # what S2.3 stored, with that cell set: the run's does not differ there
        v = judged(st.ONES, p, r, kn=dict(k, frames_of_s2_3_state_0=base))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["problems"], [f"state {s}: 1 cell(s) of the RAM read as S2.3 stored them for the RAM all zero, and this run sets them — the first: "
                                         f"cell {n} at {far:#010x}, word {word}, bit {bit}" for s in range(3)])
        self.assertEqual([x["bits_that_differ"] for x in v["frames"]["against_s2_3_s_first_state"]["states"]], [255] * 3)
        for name, kn, said in (("nothing stored", {a: b for a, b in k.items() if a != "frames_of_s2_3_state_0"}, "the frames S2.3's code run stored for its first state were not given: it cannot be shown that the frame written is not the frame loaded"),
                               ("an empty record", dict(k, frames_of_s2_3_state_0={}), "the frames S2.3's code run stored for its first state were not given"),
                               ("what is no record", dict(k, frames_of_s2_3_state_0=[1]), "the frames S2.3's code run stored for its first state were not given"),
                               ("frames that are none", dict(k, frames_of_s2_3_state_0={a: None for a in base}), "the frames cannot be held to S2.3's map of the RAM: TypeError")):
            with self.subTest(name):
                try:
                    v = judged(st.ONES, p, r, kn=kn)
                except TypeError as e:
                    self.fail(f"the judge stopped: {e}")
                self.assertEqual((v["verdict"], len(v["problems"])), ("FAIL", 1), v["problems"])
                self.assertTrue(has(v, said), v["problems"])
                self.assertNotIn("against_s2_3_s_first_state", v["frames"])

    def test_a_frame_changed_after_the_run_in_one_state(self):
        (far, word, bit), n = min(self.PLACES.items())
        p, r, _ = clean(st.ONES)
        rec = next(i for i in range(r.n_records) for w in [r.raw(i)]                    # the read of the list that has that frame, in the last state
                   if w[1] == 0 and w[2] == 0 and w[15] < 0x100 and w[12] == 2 and w[0] <= far < w[0] + w[14])
        j = far - r.raw(rec)[0]
        v = tampered(st.ONES, lambda w, at: w.__setitem__(at(rec, s4_judge.DATA + 101 * (j + 1) + word), w[at(rec, s4_judge.DATA + 101 * (j + 1) + word)] ^ 1 << bit))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, f"state 2: the frame {far:#010x} differs from its reading in state 0 in 1 bit(s)"))
        self.assertTrue(has(v, f"state 2: 1 cell(s) of the RAM read as S2.3 stored them for the RAM all zero, and this run sets them — the first: cell {n} at {far:#010x}, word {word}, bit {bit}"))


class TheJudgeDoesNotTakeTheBoardsWord(unittest.TestCase):
    def w(self) -> int:
        return clean(st.LOADED)[1].write_at()

    def test_a_stream_in_the_record_that_is_not_the_plan_s(self):
        w = self.w()
        for word, value, also in ((DATA + 23 + 5, None, ""), (DATA + 23 + 101 + 7, None, ""), (DATA + 17, 0x0000000A, "not CMD = WCFG"), (DATA + 20, T.F + 1, ""),
                                  (DATA + 226, 0x00000005, "not CMD = DESYNC"), (DATA + 15, 0x13722093, "")):
            def change(words, at, word=word, value=value):
                words[at(w, word)] = words[at(w, word)] ^ 0x10 if value is None else value
            v = tampered(st.LOADED, change)
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(has(v, f"record {w}: A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE"), (word, v["problems"][:2]))
            if also:
                self.assertTrue(has(v, also), v["problems"][:2])
            self.assertEqual(v["writes"][0]["stream_is_the_plan_s"], False)

    def test_a_reading_changed_and_the_code_left(self):
        w = self.w()
        for rec, word, code, why in ((w - 1, DATA + 101 + 3, 0x40, "reading B was not reading A"), (w - 1, DATA + 202 + 9, 0x40, "reading B was not reading A"),
                                     (w + 1, DATA + 101 + 3, 0x42, "reading C was not what was sent"),
                                     (w + 1, DATA + 202 + 9, 0x42, "reading C was not what was sent")):
            def change(words, at, rec=rec, word=word):
                words[at(rec, word)] ^= 0x4
            v = tampered(st.LOADED, change)
            self.assertTrue(has(v, f"record {rec}: code 0x0; by its raw words and the records before it, it is {code:#x} ({why}"), v["problems"][:3])
            self.assertTrue(has(v, f"the header's status is 0x1; the records and the log imply {0xB00 | code:#x}"))

    def test_stat_after_the_write_changed_and_the_code_left(self):
        w = self.w()
        def change(words, at):
            words[at(w + 2, FARBLK + 4)] ^= 1
        v = tampered(st.LOADED, change)
        self.assertTrue(has(v, f"record {w + 2}: code 0x0; by its raw words and the records before it, it is 0x43"))

    def test_a_code_of_a_write_said_of_a_record_that_does_not_earn_it(self):
        w = self.w()
        for rec, code in ((w - 1, 0x40), (w, 0x41), (w + 1, 0x42), (w + 2, 0x43), (w, 0x44), (3, 0x42)):
            def change(words, at, rec=rec, code=code):
                words[at(rec, 2)] = code
            v = tampered(st.LOADED, change)
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(has(v, f"record {rec}: code {code:#x}"), (rec, code, v["problems"][:2]))

    def test_a_code_of_a_write_said_of_a_read_whose_own_transfer_failed(self):
        def change(words, at):
            words[at(7, 3)] |= 0x40; words[at(7, 2)] = 0x42            # a read of the list: an error bit in its first transfer's status
        self.assertTrue(has(tampered(st.LOADED, change), "record 7: code 0x42, but its raw words say 0x21"))

    def test_a_write_s_record_with_words_where_a_write_has_none(self):
        w = self.w()
        for word in (5, 16, FARBLK, FARBLK + 6, DATA + 231):
            def change(words, at, word=word):
                words[at(w, word)] = 1
            self.assertTrue(has(tampered(st.LOADED, change), f"record {w}: a write's record holds words where a write has none"), word)

    def test_the_status_after_the_write_changed_and_the_code_left(self):
        w = self.w()
        def error(words, at):
            words[at(w, FARBLK + 7)] |= 0x40                           # an error bit
        v = tampered(st.LOADED, error)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, f"record {w}: code 0x0; by its raw words and the records before it, it is 0x21"), v["problems"][:3])
        def bit5(words, at):
            words[at(w, FARBLK + 7)] |= 0x20
        v = tampered(st.LOADED, bit5)
        self.assertTrue(has(v, f"record {w}: bit 5 shows in the status after the write"), v["problems"][:3])

    def test_a_gate_that_did_not_hold_and_a_record_that_says_otherwise(self):
        p, r = twin(st.LOADED, creg="idcode:13722094")
        w = r.write_at()
        for word, value, said in ((13, 2, f"record {w}: the gate recorded is 0x2; by the registers read before the first state it is 1 (IDCODE)"),
                                  (DATA + 3, 0xFFFFFFFF, f"record {w}: A WRITE WAS SENT, OR A STREAM BUILT, ALTHOUGH A GATE DID NOT HOLD"),
                                  (4, 1, f"record {w}: A WRITE WAS SENT, OR A STREAM BUILT, ALTHOUGH A GATE DID NOT HOLD")):
            words = list(r.words); words[r.hb + w * REC + word] = value
            v = judged(st.LOADED, p, r, words=words)
            self.assertTrue(has(v, said), (word, v["problems"][:3]))

    def test_a_read_s_stream_and_the_address_register_after_it(self):
        def stream(words, at):
            words[at(7, 60)] = 0x2800E001                              # the header that reads STAT, where a read of the list reads the address register
        self.assertTrue(has(tampered(st.LOADED, stream), "record 7: the FAR read stream is not the pinned one"))
        def register(words, at):
            words[at(7, FARBLK + 4)] ^= 1
        self.assertTrue(has(tampered(st.LOADED, register), "record 7: the address register reads"))

    def test_the_flip_the_record_names(self):
        w = self.w()
        def change(words, at):
            words[at(w, FARBLK + 4)] = 3 << 8 | 5
        self.assertTrue(has(tampered(st.LOADED, change), f"record {w}: the write's record names the flip 0x305; the write list has 0xffffffff"))

    def test_a_write_recorded_as_not_sent_and_the_run_going_on(self):
        w = self.w()
        def change(words, at):
            words[at(w, 4)] = 0; words[at(w, 3)] = 0x50020004   # no poll, and a status that keeps no transfer from being queued
        v = tampered(st.LOADED, change)
        self.assertTrue(has(v, f"record {w}: a write that was neither refused nor sent: the status before it"))
        def gone(words, at):
            words[at(w, 4)] = 0; words[at(w, 3)] = 0    # no poll and no status: by the raw words, PCFG_DONE was gone before it
        v = tampered(st.LOADED, gone)
        self.assertTrue(has(v, f"record {w}: code 0x0; by its raw words and the records before it, it is 0x23"))
        self.assertTrue(has(v, "the header's status is 0x1; the records and the log imply 0x223"))
        self.assertFalse(has(v, "neither refused nor sent"))

    def test_a_status_of_a_transfer_in_a_write_that_was_refused(self):
        def change(words, at):
            words[at(self.w(), 3)] = 0x50021004
        v = tampered(st.LOADED, change, fault="wbuf@30")
        self.assertTrue(has(v, f"record {self.w()}: a status of a transfer (50021004) in a write that was refused, or that a gate stopped"))
        p, r = twin(st.LOADED, fault="wbuf@30")
        self.assertFalse(has(judged(st.LOADED, p, r), "a status of a transfer"))

    def test_a_guard_word_on_a_write_that_went(self):
        w = self.w()
        def change(words, at):
            words[at(w, 13)] = 0x124
        v = tampered(st.LOADED, change)
        self.assertTrue(has(v, f"record {w}: the prober refused (guard word 0x124) a buffer that is the stream of the plan"))
        self.assertTrue(has(v, f"record {w}: a transfer was queued although the guard refused"))

    def test_the_header_of_a_run_that_stopped_said_to_be_done(self):
        def change(words, at):
            words[2] = 1; words[4] = 0; words[18] = 0xFFFFFFFF
        v = tampered(st.LOADED, change, fault="wother@1")
        self.assertTrue(has(v, "the header's status is 0x1; the records and the log imply 0xb42"))
        self.assertTrue(has(v, "the header counts 0 anomalies; the records show 1"))
        self.assertTrue(has(v, "the header's stop record is 0xffffffff; the records imply"))

    def test_a_frame_a_register_and_a_status_word_changed(self):
        p, r, _ = clean(st.LOADED)
        after = 6 + len(r.reads) + 5                    # the first read of the list in state 1: after the reference, the five registers, state 0's reads, the write's five
        def frame(words, at):
            words[at(after + 1, DATA + 101 + 40)] ^= 1 << 13
        v = tampered(st.LOADED, frame)
        self.assertTrue(has(v, "state 1: the frame 0x00000a03 differs from its reading in state 0 in 1 bit(s)"))
        self.assertEqual(v["frames"]["differ"][0]["listed"], [{"word": 40, "bit": 13}])
        def last(words, at):
            words[at(after + len(r.reads) + 1, DATA + 101 + 40)] ^= 1 << 13
        self.assertTrue(has(tampered(st.LOADED, last), "state 2: the frame 0x00000a03 differs from its reading in state 0 in 1 bit(s)"), "the last state is held as the others")
        def cor1(words, at):
            words[at(r.n_records - 2, FARBLK + 4)] ^= 0x100
        self.assertTrue(has(tampered(st.LOADED, cor1), "COR1 does not read the same every time"))
        def init(words, at):
            words[at(after + 2, FARBLK + 7)] |= 2
        self.assertTrue(has(tampered(st.LOADED, init), f"an edge of INIT is recorded in INT_STS") )
        def echo(words, at):
            words[32 + 23] ^= 1
        self.assertTrue(has(tampered(st.LOADED, echo), "the parameters the prober echoed are not the planned ones (word(s) [23])"))

    def test_the_log_changed(self):
        p, r, _ = clean(st.LOADED)
        def reading(words, at):
            words[64 + 16 + 2 * 700 + 1] ^= 1          # a value read in the log, somewhere after the write
        v = tampered(st.LOADED, reading)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue([x for x in v["problems"] if x.startswith("PL access") or "the log" in x or "PL block" in x], v["problems"][:3])

    def test_records_after_a_stop(self):
        """A run that stopped at reading C and has the records of one that went on: the judge says where it had to end."""
        p, r, _ = clean(st.LOADED)
        w = r.write_at()
        def change(words, at):
            words[at(w + 1, DATA + 101 + 3)] ^= 1
            words[at(w + 1, 2)] = 0x42
        v = tampered(st.LOADED, change)
        self.assertTrue(has(v, "record(s) after the point where the schedule ends"))
        self.assertTrue(has(v, "access(es) to the design after the point where the list ends or the run must have ended"))


def with_counter(change, kind: str = st.LOADED) -> dict:
    """The verdict on a clean run whose readings of the counter in the log are changed: `change(values) -> values`."""
    p, r, _ = clean(kind)
    words = list(r.words)
    count = st9.registers(known(kind))["COUNT"]
    at = [64 + s4_judge.FIXED + 2 * i for i in range(words[64 + 1]) if words[64 + s4_judge.FIXED + 2 * i] == count]
    for a, value in zip(at, change([words[a + 1] for a in at])):
        words[a + 1] = value % 2 ** 32
    return judged(kind, p, r, words=words)


class TheCounter(unittest.TestCase):
    """Outcome 16 of section 14, both halves (the review of 92d2d3f, docs/s4_plan.md, section 17): the counter did not
    go on, or went back."""

    def test_its_readings_are_in_the_verdict(self):
        p, r, v = clean(st.LOADED)
        count = st9.registers(known(st.LOADED))["COUNT"]
        read = [value for addr, write, value in r.pl_log() if addr == count and not write]
        self.assertGreater(len(read), 10)
        self.assertEqual(v["pl"]["counter"], [f"{x:#010x}" for x in read])
        self.assertEqual((v["pl"]["counter_readings"], v["pl"]["counter_largest_step"], v["pl"]["counter_stood"], v["pl"]["counter_not_a_step_at"]), (len(read), 37, 0, []))

    def test_a_design_that_began_again_at_the_write_shows_in_nothing_else(self):
        """The run with the RAM as loaded: its cells are zero, the design has counted no write, the shift registers
        hold what they are loaded with — a design that begins again reads the same in all of that."""
        p, r = twin(st.LOADED, fault="wreset@1")
        v = judged(st.LOADED, p, r)
        self.assertEqual((r.status, v["verdict"], len(v["problems"])), (1, "FAIL", 1), v["problems"])
        self.assertEqual(len(v["pl"]["counter_not_a_step_at"]), 1)
        at = v["pl"]["counter_not_a_step_at"][0]
        self.assertTrue(v["problems"][0].startswith(f"PL access {at}: the counter read 0x000"), v["problems"])
        self.assertIn("and then 0x00000000 — it went back", v["problems"][0])
        self.assertGreater(v["pl"]["counter_largest_step"], 2 ** 31)
        self.assertEqual(clean(st.LOADED)[2]["verdict"], "PASS")

    def test_a_counter_that_passes_2_to_the_32_went_on(self):
        v = with_counter(lambda values: [0xFFFFFF00 + 37 * k for k in range(len(values))])
        self.assertEqual((v["verdict"], v["problems"], v["pl"]["counter_largest_step"]), ("PASS", [], 37))
        self.assertLess(int(v["pl"]["counter"][-1], 16), int(v["pl"]["counter"][0], 16), "the readings do pass it")

    def test_a_step_is_at_most_the_bound(self):
        bound = s4_judge.COUNTER_STEP_MAX
        ok = with_counter(lambda values: [v if k < 5 else v + bound - 37 for k, v in enumerate(values)])
        self.assertEqual((ok["verdict"], ok["pl"]["counter_largest_step"]), ("PASS", bound))
        v = with_counter(lambda values: [v if k < 5 else v + bound - 36 for k, v in enumerate(values)])
        self.assertEqual((v["verdict"], len(v["problems"]), v["pl"]["counter_largest_step"]), ("FAIL", 1, bound + 1))
        self.assertIn(f"it went on by {bound + 1}, more than {bound}", v["problems"][0])
        back = with_counter(lambda values: [v if k < 5 else v - 38 for k, v in enumerate(values)])
        self.assertTrue(has(back, "it went back"), "one count back")
        self.assertEqual(back["pl"]["counter_stood"], 0)
        stood = with_counter(lambda values: [v if k < 5 else v - 37 for k, v in enumerate(values)])
        self.assertTrue(has(stood, "twice running: the design's clock did not go on"))
        self.assertEqual((stood["pl"]["counter_stood"], stood["pl"]["counter_not_a_step_at"]), (1, []))

    def test_the_bound_stands_above_every_step_the_stored_runs_of_s2_3_show(self):
        """Where the bound is from: the largest step between two readings of the counter in S2.3's stored runs, whose
        list of reads S4.0 and S4.1 have. The number in the judge's comment is that number."""
        largest = 0
        runs = sorted((ROOT / "evidence" / "s2_3_17A6_2026-11-23").glob("run*/verdict.json"))
        self.assertEqual(len(runs), 5)
        for f in runs:
            values = [int(x, 16) for x in json.loads(f.read_text())["pl"]["counter"]]
            largest = max([largest] + [(b - a) % 2 ** 32 for a, b in zip(values, values[1:])])
        self.assertEqual(largest, 1152954)
        self.assertIn("is 1,152,954 (evidence/s2_3_17A6_2026-11-23)", (ROOT / "host" / "s4_judge.py").read_text())
        self.assertEqual((s4_judge.COUNTER_STEP_MAX, s4_judge.COUNTER_STEP_MAX // largest), (1 << 24, 14))


class WhatTheReviewFound(unittest.TestCase):
    """The review of 92d2d3f (docs/s4_plan.md, section 17), the judge's part of it."""

    def test_a_write_never_queued_because_the_status_read_zero(self):
        """PCFG_DONE gone before the transfer, and every other bit of INT_STS with it: the record has no status and no
        poll, and its code is the prober's own. The judge reads the same out of the raw words."""
        p, r = twin(st.LOADED, fault="wgone@1")
        v = judged(st.LOADED, p, r)
        w = r.write_at()
        self.assertEqual((r.status, r.rec(w)["sts"], r.rec(w)["polls"], r.rec(w)["code"]), (0x223, 0, 0, 0x23))
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["the run did not complete: status 0x223"]))
        self.assertEqual((v["writes"][0]["sent"], v["records"][w]["sent"]), (False, False))

    def test_bit_5_after_a_write_is_held_by_the_raw_words_and_not_by_the_code(self):
        p, r = twin(st.LOADED, fault="wbit5@1")
        w = r.write_at()
        self.assertNotEqual(r.rec(w)["cleared"], 0xFFFFFFFF, "the prober cleared it")
        def change(words, at):
            words[at(w, 10)] = 0xFFFFFFFF; words[at(w, 2)] = 0x21     # the clearing taken out of the record, and a code put in that the words do not bear
        v = tampered(st.LOADED, change, fault="wbit5@1")
        self.assertTrue(has(v, f"record {w}: bit 5 shows in the status after the write"), v["problems"][:4])

    def test_cor1_as_the_run_read_it_is_held_to_s4_0_s_also_when_the_run_never_came_to_its_write(self):
        for creg, more in (("cor1:00000100", " — RBCRC_EN IS SET: the device reads itself back in the background, and S4 stops"), ("cor1:f0000001", "")):
            p, r = twin(st.LOADED, fault="timeout@30", creg=creg)
            v = judged(st.LOADED, p, r)
            self.assertEqual((r.status, v["writes"]), (0x222, []), "the run stopped in the first state")
            said = [x for x in v["problems"] if x.startswith("COR1 reads")]
            self.assertEqual(said, [f"COR1 reads 0x{creg[5:]}; S4.0 read {COR1}" + (more + " (docs/s4_plan.md, section 5)" if more else "")])
        p, r = twin(st.LOADED, fault="timeout@30")
        self.assertFalse(has(judged(st.LOADED, p, r), "COR1 reads"))
        self.assertFalse(has(clean(st.LOADED)[2], "COR1 reads"))
        def last(words, at):                             # the reading after the last state alone: both values are held
            words[at(clean(st.LOADED)[1].n_records - 2, FARBLK + 4)] ^= 0x100
        v = tampered(st.LOADED, last)
        self.assertTrue(has(v, "COR1 reads 0xf0000100; S4.0 read 0xf0000000 — RBCRC_EN IS SET"))

    def test_an_edge_of_init_in_the_header_s_last_status_word(self):
        p, r, _ = clean(st.LOADED)
        def change(words, at):
            words[16] |= 2
        v = tampered(st.LOADED, change)
        self.assertEqual(v["init_edges"], [{"record": r.n_records, "where": "the header, after the run", "int_sts": f"{r.words[16] | 2:08x}"}])
        self.assertTrue(has(v, "an edge of INIT is recorded in INT_STS") and has(v, "the header, after the run"))
        self.assertEqual(clean(st.LOADED)[2]["init_edges"], [])

    def test_an_edge_of_init_in_the_words_of_a_write_that_was_not_sent(self):
        p, r = twin(st.LOADED, fault="wbuf@30")
        w = r.write_at()
        def after(words, at):
            words[at(w, FARBLK + 7)] |= 1
        v = tampered(st.LOADED, after, fault="wbuf@30")
        self.assertEqual([(e["record"], e["where"]) for e in v["init_edges"]][:1], [(w, "after a write that was not sent")])
        def before(words, at):
            words[at(w, 3)] = 1                          # PCFG_DONE gone, and an edge of INIT standing: what the prober read before it would have queued
        v = tampered(st.LOADED, before, fault="wgone@1")
        self.assertEqual([(e["record"], e["where"]) for e in v["init_edges"]][:1], [(w, "before a write that was not sent")])
        self.assertFalse(has(v, "by its raw words"), "and the code is still the record's own")

    def test_an_edge_that_stood_before_the_run_hides_one_after_the_write(self):
        def change(words, at):
            words[10] |= 1
        v = tampered(st.LOADED, change)
        self.assertEqual((v["verdict"], v["init_edges_before_the_run"], v["init_edges"]), ("FAIL", "0x1", []))
        self.assertTrue(has(v, "already records an edge of INIT (bits 0x1): the bit stays, and an edge of that kind after the write cannot be seen in it"))
        self.assertEqual(clean(st.LOADED)[2]["init_edges_before_the_run"], "0x0")
        v = tampered(st.NONE, change)
        self.assertEqual(v["init_edges_before_the_run"], "0x1")
        self.assertFalse(has(v, "already records an edge of INIT"), "a run with no write has nothing an edge could follow")

    def test_a_write_mark_the_start_had_not_let_through(self):
        p, r = twin(st.LOADED)
        k = [i for i, e in enumerate(p["entries"]) if e[0] == st.A_MARK and e[2] & 0xFF == st.MARK_WRITE][0]
        p, r = twin(st.LOADED, fault=f"accmark@{k + 3}")
        v = judged(st.LOADED, p, r)
        self.assertEqual((r.status, v["verdict"]), (0xB45, "FAIL"))
        self.assertTrue(has(v, "the run did not complete: status 0xb45 (a write mark was met that the check at the start had not let through"))
        self.assertTrue(has(v, "the log of PL accesses ends after"), v["problems"][:4])
        self.assertEqual(v["run"]["went_through"], False)


class WhatTheJudgeIsGiven(unittest.TestCase):
    def test_what_is_missing_is_said(self):
        p, r, _ = clean(st.LOADED)
        for gone, said in (("ram_map", "what S2.3 and S2.4 stored was not given"), ("srl_map", "what S2.3 and S2.4 stored was not given"),
                           ("census", "the census was not given"), ("registers_under_s2a", "what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given"),
                           ("cor1_in_s4_0", "what COR1 read in S4.0 was not given")):
            v = judged(st.LOADED, p, r, known(st.LOADED, **{gone: None}))
            self.assertEqual(v["verdict"], "FAIL", gone)
            self.assertTrue(has(v, said), (gone, v["problems"][:2]))
        for nothing in (None, True, [], "s2a"):
            v = s4_judge.judge_kind(r.words, nothing, planned(p, r), st.LOADED)
            self.assertEqual(v["verdict"], "FAIL")
        p0, r0, _ = clean(st.NONE)
        v = judged(st.NONE, p0, r0, known(st.NONE, frames_of_s2_3_state_0=None))
        self.assertTrue(has(v, "the frames S2.3's code run stored for its first state were not given"))

    def test_the_words_the_run_was_given_are_held_to_what_was_stored(self):
        p, r, _ = clean(st.LOADED)
        v = judged(st.LOADED, p, r, known(st.LOADED, cor1_in_s4_0="0xf0000001"))
        self.assertTrue(has(v, "the COR1 word the run was given is f0000000; S4.0 read 0xf0000001"))
        v = judged(st.LOADED, p, r, known(st.LOADED, registers_under_s2a=dict(UNDER, CTL0="0x00000401")))
        self.assertTrue(has(v, "the CTL0 word the run was given is 00000501; S3.0 read 0x00000401"))
        v = judged(st.LOADED, p, r, known(st.LOADED, registers_under_s2a=dict(UNDER, IDCODE="0x13722094")))
        self.assertTrue(has(v, "the IDCODE word the run was given is 03722093"))
        v = judged(st.LOADED, p, r, known(st.LOADED, registers_under_s2a=dict(UNDER, STAT=None)))
        self.assertTrue(has(v, "was not given"))

    def test_no_run_that_writes_under_a_cor1_with_readback_crc_enabled(self):
        p, r = twin(st.LOADED, creg="cor1:f0000100", w23=0xF0000100)
        self.assertEqual((r.status, r.written), (0x500, []), "since BRAM.15 the prober refuses a run that may write and is given such a word for COR1 (docs/bram_plan.md, "
                         "section 51.6); until then it knew no bit of COR1 and held the word it was given")
        v = judged(st.LOADED, p, r, known(st.LOADED, cor1_in_s4_0="0xf0000100"))
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["the run stopped: bad parameters"]))
        p0, r0, _ = clean(st.LOADED)                      # and a run that was made, where S4.0 is said to have read such a word: the judge's own word for it stands
        v = judged(st.LOADED, p0, r0, known(st.LOADED, cor1_in_s4_0="0xf0000100"))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "COR1 as S4.0 read it has RBCRC_EN set: no run of S4.1 is made under it"), v["problems"][:4])

    def test_a_run_with_another_list_of_reads(self):
        p = plan(st.LOADED)
        fewer = p["reads"][:-1]
        r = Run(st.LOADED, entries=p["entries"], wblk=p["wblk"], reads=fewer, cells=CELLS, srl_cells=srl_cells())
        v = s4_judge.judge_kind(r.words, known(st.LOADED), list(r.params) + s2_2_shares.list_words(fewer) + p["acc"] + p["wblk"], st.LOADED)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the list of reads is not the one the step has"))

    def test_a_run_of_one_kind_judged_as_another(self):
        p, r, _ = clean(st.LOADED)
        v = judged(st.SET, p, r)
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this design"))
        p0, r0, _ = clean(st.NONE)
        v = s4_judge.judge_kind(r0.words, known(st.LOADED), planned(p0, r0), st.LOADED)
        self.assertEqual(v["verdict"], "FAIL")

    def test_a_block_with_a_place_is_not_the_step_s(self):
        p = plan(st.LOADED)
        wblk = st.write_block([F], [(F, 3, 1)], [(F, st.FLIP_NONE)])
        r = Run(st.LOADED, entries=p["entries"], wblk=wblk, reads=p["reads"], cells=CELLS, srl_cells=srl_cells())
        self.assertEqual(r.status, 1)
        v = s4_judge.judge_kind(r.words, known(st.LOADED), list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + wblk, st.LOADED)
        self.assertTrue(has(v, "the write block is not the one the step has"))
        self.assertTrue(has(v, "the write block names a place that may be flipped: no run of S4.0 or S4.1 changes a bit"))

    def test_a_plan_that_is_not_a_plan(self):
        p, r, _ = clean(st.LOADED)
        good = planned(p, r)
        for words, said in ((good[:-1], "the planned write block is not one the prober takes"), (good + [0], "the planned write block is not one the prober takes"),
                            (good[:32 + len(p["reads"])], "the plan has"), (good[:-34], "the planned write block is not one the prober takes")):
            v = judged(st.LOADED, p, r, plan_words=words)
            self.assertEqual(v["verdict"], "INVALID")
            self.assertTrue(has(v, said), v["problems"])
        p0, r0, _ = clean(st.NONE)
        v = judged(st.NONE, p0, r0, plan_words=planned(p0, r0) + [st.WBLK_MAGIC])
        self.assertTrue(has(v, "a run with no write was planned with a write block"))

    def test_a_buffer_that_is_no_result(self):
        p, r, _ = clean(st.LOADED)
        for words in ([], r.words[:63], [0] * len(r.words), r.words[:-1], r.words + [0]):
            self.assertEqual(judged(st.LOADED, p, r, words=words)["verdict"], "INVALID")


class TheSets(unittest.TestCase):
    def setUp(self):
        import test_s1b2
        import stage_designs
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "all"], check=True)
        stage_designs.stage()
        test_s1b2.the_set()                             # the image and every set of it, written as the image's tests write them

    def real(self, kind: str) -> dict:
        return st.plan(kind, json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text()), json.loads(st.RAM_MAP.read_text()),
                       json.loads(st.SRL_MAP.read_text()))

    def test_each_set_is_the_plan_s_lists_and_the_words_that_count_them(self):
        design = json.loads(st.DESIGN.read_text())
        for name, kind in (("s4_0", st.NONE), ("s4_1a", st.LOADED), ("s4_1b", st.SET), ("s4_1c", st.ONES), ("s4_2a", st.UP), ("s4_2b", st.DOWN)):
            exp, p = json.loads((BUILD / f"expected_{name}.json").read_text()), self.real(kind)
            par = [int(w, 16) for w in exp["params"]]
            self.assertEqual((par[0], par[1], par[2], par[5], par[9], par[15]), (0x31504D53, 1, 10, 0xB99, 0x00200000, 2 << 8), name)
            self.assertEqual((par[7], par[16], par[18], par[19], par[20]), (len(p["states"]), len(p["reads"]), len(p["entries"]), p["may_write"], p["writes"]), name)
            self.assertEqual((par[21], par[22], par[23]), (0x03722093, 0x00000501, 0), "IDCODE without its four highest bits and CTL0 as S3.0 read them; no word for COR1")
            self.assertEqual((par[24], par[25], par[26]), (0x40000000, 0x4000001F, int(design["id"], 16)))
            self.assertEqual([k for k in range(32) if par[k] and not s4_judge.P_USED >> k & 1], [])
            self.assertTrue(s4_judge.params_valid(par), name)
            self.assertEqual([int(w, 16) for w in exp["list"]], s2_2_shares.list_words(p["reads"]))
            self.assertEqual([int(w, 16) for w in exp["acc"]], p["acc"])
            self.assertEqual([int(w, 16) for w in exp["wblk"]], p["wblk"])
            self.assertEqual((exp["records"], exp["result_words"]), (p["records"], p["result_words"]))
            self.assertEqual(exp["console"], ["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])
            self.assertEqual((exp["image_sha256"], exp["image_bytes"], exp["pl_design"]["card_name"]), (IMAGE_SHA256, IMAGE_BYTES, "s2a.bit"))
            self.assertEqual(s1a_run.planned_words(exp), par + [int(w, 16) for w in exp["list"]] + p["acc"] + p["wblk"])

    def test_the_block_of_the_three_sets_that_write_is_one_address_one_write_no_place(self):
        for name in ("s4_1a", "s4_1b", "s4_1c"):
            b = [int(w, 16) for w in json.loads((BUILD / f"expected_{name}.json").read_text())["wblk"]]
            self.assertEqual(b, [st.WBLK_MAGIC, 1, 0x00401220, 0, 0, 0, 0] + [0] * 24 + [1, 0x00401220, 0xFFFFFFFF], name)
        self.assertEqual(json.loads((BUILD / "expected_s4_0.json").read_text())["wblk"], [])

    def test_the_block_of_the_two_sets_that_turn_a_bit_over_is_one_address_one_place_of_one_bit_two_writes(self):
        """Section 24, the bounds of a run: the tightest block that lets it do what it is for. By the map S2.3 stored
        the place is word 62, bit 31 (the lowest-numbered cell of the frame, cell 8) and word 61, bit 16 (the
        highest-numbered in the frame's other word, cell 190)."""
        for name, word, bit in (("s4_2a", 62, 31), ("s4_2b", 61, 16)):
            b = [int(w, 16) for w in json.loads((BUILD / f"expected_{name}.json").read_text())["wblk"]]
            self.assertEqual(b, [st.WBLK_MAGIC, 1, 0x00401220, 0, 0, 0, 1, 0x00401220, word, 1 << bit] + [0] * 21 + [2] + [0x00401220, word << 8 | bit] * 2, name)

    def test_the_cells_of_s4_2_by_the_map_s2_3_stored(self):
        """Section 24, "which cell": cell 8 — memory 0 at RAM address 8 — and cell 190 — memory 2 at RAM address 62;
        they differ in memory, address, word and bit. No place of the stored map is inverted."""
        up, down = self.real(st.UP), self.real(st.DOWN)
        self.assertEqual(up["write"], {"address": 0x00401220, "next": 0x00401221, "cells": 64, "cells_set": 0, "flip": 62 << 8 | 31, "bit_before": 0,
                                       "cell": {"cell": 8, "word": 62, "bit": 31, "inverted": False, "memory": 0, "ram_address": 8}})
        self.assertEqual(down["write"], {"address": 0x00401220, "next": 0x00401221, "cells": 64, "cells_set": 64, "flip": 61 << 8 | 16, "bit_before": 1,
                                         "cell": {"cell": 190, "word": 61, "bit": 16, "inverted": False, "memory": 2, "ram_address": 62}})
        self.assertEqual([(len(p["states"]), p["writes"], p["records"], len(p["log"]), p["result_words"]) for p in (up, down)],
                         [(4, 2, 118, 1951, 60622), (4, 2, 118, 2079, 60878)])
        self.assertEqual((up["states"][1]["ram"][8], down["states"][1]["ram"][62]), (1, 0xB), "what the design must read at the cell's address between the two writes")
        self.assertEqual({e["inverted"] for e in json.loads(st.RAM_MAP.read_text())["entries"]}, {False})
        self.assertLess(max(up["result_words"], down["result_words"]), st.RESULT_MAX_WORDS // 4 + 1)

    def test_each_judge_has_the_layout_of_its_run_and_no_other_stage_has_it(self):
        for name, kind, module in (("s4_0", st.NONE, s4_0_judge), ("s4_1a", st.LOADED, s4_1a_judge), ("s4_1b", st.SET, s4_1b_judge), ("s4_1c", st.ONES, s4_1c_judge),
                                   ("s4_2a", st.UP, s4_2a_judge), ("s4_2b", st.DOWN, s4_2b_judge)):
            p = self.real(kind)
            self.assertEqual((module.LOG_ACCESSES, module.HDR, module.KIND, module.STAGE, module.REC), (len(p["log"]), p["hdr"], kind, 10, 480))
            self.assertIs(s1a_run.STAGES[name]["judge"], module)
            self.assertEqual(s1a_run.STAGES[name]["s4"], kind, "the run script's table names the run its judge judges")
            self.assertEqual(s1a_run.STAGES[name]["expected"], BUILD / f"expected_{name}.json")
            self.assertGreaterEqual(module.MAX_RECORDS, p["records"])
            same = [other for other, m in s1a_run.STAGES.items() if (m["judge"].HDR, m["judge"].REC) == (module.HDR, module.REC)]
            # the two runs that set the RAM make the same accesses but for the values written, and have one layout: the run
            # script takes a result for the run it made where several have its layout (s1a_run.execute)
            # (2026-12-09) and the eight runs of S4.4's pass make as many accesses as `s4_2a` — ten sets of readings each,
            # though the pass has four writes among them and `s4_2a` two — so their results have its layout too
            pass_ = [f"s4_4a{k}" for k in range(8)]
            self.assertEqual(same, ["s4_1b", "s4_1c"] if kind in (st.SET, st.ONES) else [name] + pass_ if kind == st.UP else [name],
                             "the run script knows a result by its layout")

    def test_what_the_frame_written_holds_by_the_map_s2_3_stored(self):
        """Section 20, as a number: by S2.3's map the frame the runs write has 64 cells of the RAM, those at the even
        addresses; code state 0 sets the odd ones. The run `set` wrote a frame none of whose cells it had set."""
        self.assertEqual([(k, self.real(k)["write"]) for k in (st.LOADED, st.SET, st.ONES)],
                         [(st.LOADED, {"address": 0x00401220, "next": 0x00401221, "cells": 64, "cells_set": 0}),
                          (st.SET, {"address": 0x00401220, "next": 0x00401221, "cells": 64, "cells_set": 0}),
                          (st.ONES, {"address": 0x00401220, "next": 0x00401221, "cells": 64, "cells_set": 64})])
        ram_map = json.loads(st.RAM_MAP.read_text())
        self.assertEqual({n % st9.DEPTH & 1 for n in st.cells_in(ram_map, 0x00401220)}, {0}, "the even addresses of the RAM")
        self.assertEqual([len(st.cells_in(ram_map, 0x00401220 + m)) for m in range(5)], [64, 64, 64, 64, 0])
        self.assertEqual({a & 1 for a in range(st9.DEPTH) if st9.code(0)[a]}, {1})

    def test_what_the_judges_are_given_is_what_earlier_steps_stored(self):
        k = s1a_run.known_for("s4_0")
        self.assertEqual(k["registers_under_s2a"], {"IDCODE": "0x13722093", "CTL0": "0x00000501", "STAT": "0x46107ffc", "COR0": "0x02003fe5"})
        self.assertEqual(sorted(k["frames_of_s2_3_state_0"]), [f"{0x00401200 + m:#010x}" for m in range(36)])
        self.assertTrue(all(len(f) == 101 for f in k["frames_of_s2_3_state_0"].values()))
        self.assertEqual(st.frames_of(k["ram_map"]), [0x00401220 + m for m in range(4)])
        self.assertEqual(st.frames_of(k["srl_map"]), [0x00001820 + m for m in range(4)])
        self.assertNotIn("cor1_in_s4_0", k)
        k1 = s1a_run.known_for("s4_1c")                 # the run that sets every cell is held to those frames too, and as a run that writes to S4.0's COR1
        self.assertEqual((k1["frames_of_s2_3_state_0"], k1["cor1_in_s4_0"]), (k["frames_of_s2_3_state_0"], "0x00000000"))
        self.assertEqual([n for n in ("s4_1a", "s4_1b") if "frames_of_s2_3_state_0" in s1a_run.known_for(n)], [])
        for name in ("s4_2a", "s4_2b"):                 # the runs that turn a bit over: every state of theirs is held to those frames
            k2 = s1a_run.known_for(name)
            self.assertEqual((k2.get("frames_of_s2_3_state_0"), k2.get("cor1_in_s4_0")), (k["frames_of_s2_3_state_0"], "0x00000000"), name)
        run = json.loads((s1a_run.REGISTERS_UNDER_S2A.parent / "run.json").read_text())
        self.assertEqual((run["stage"], s1a_run.STAGES[run["stage"]].get("known")), ("s3_0b", st.DESIGN), "the registers are those S3.0 read under the design S4's runs are made under")

    def test_the_twin_run_of_s4_0_with_the_set_s_own_words_passes_but_for_what_the_twin_cannot_be(self):
        """The set's own lists on the twin, with the RAM's cells where S2.3 found them: the judge the run script has for
        the stage passes everything but the two things a twin is not — its frames are not the board's, and its STAT
        and COR0 are made up so that they are not taken for a board's."""
        exp = json.loads((BUILD / "expected_s4_0.json").read_text())
        k = s1a_run.known_for("s4_0")
        ram = json.loads(st.RAM_MAP.read_text())
        cells = [(e["ram_address"], e["memory"], *[int(x, 0) if i == 0 else int(x) for i, x in enumerate(e["address"].split("/"))], 0) for e in ram["entries"]]
        import test_s2_2_host as H8
        reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
        dev = H8.device(k["census"], reads)
        r = T.Run(st.NONE, entries=self.real(st.NONE)["entries"], reads=reads, cells=cells, device=dev, **{f"w{i}": int(w, 16) for i, w in enumerate(exp["params"])})
        v = s1a_run.STAGES["s4_0"]["judge"].judge(r.words, k, s1a_run.planned_words(exp))
        self.assertEqual(r.status, 1)
        self.assertEqual(v["expected_console"], exp["console"])
        left = [x for x in v["problems"] if not (x.startswith("STAT reads") or x.startswith("COR0 reads") or "differs from what S2.3's code run stored" in x)]
        self.assertEqual(left, [])
        self.assertEqual(v["finding"]["COR1"], COR1)


class TheStoredRunsOfS41(unittest.TestCase):
    """The two runs of S4.1 made on the board on 2026-12-05, from their raw words: what their frames say against the
    frames S2.3 stored for the RAM all zero and against S2.3's map — the check the judge now makes of the run that
    sets every cell, made here of the two that were run before it. It is section 20 in numbers: the run with the RAM
    set had 128 cells set and read every one of them in its frames, **and none of them was in the frame it wrote.**"""

    def frames(self, name: str, kind: str):
        H9.prepared()
        d = ROOT / "evidence" / f"{name}_17A6"
        words = s4_judge.load(d / "run" / "result.bin")
        exp = json.loads((d / f"expected_{name}.json").read_text())
        k = s1a_run.known_for(name)
        got: dict = {}
        v = s4_judge.judge(words, k, s1a_run.planned_words(exp), rest=lambda c: got.update(c=c) or s4_judge.step(c, kind))
        self.assertEqual((v["verdict"], v, got["c"]["n_states"]), ("PASS", json.loads((d / "run" / "verdict.json").read_text()), 3), name)
        by: dict = {}
        for rec in got["c"]["recs"]:
            if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
                for j, frame in enumerate(rec["frames"]):
                    by.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
        return by, s1a_run.known_for("s4_0")["frames_of_s2_3_state_0"], k["ram_map"]

    def test_the_run_with_the_ram_as_loaded_read_the_frames_s2_3_stored(self):
        by, base, ram_map = self.frames("s4_1a", st.LOADED)
        got = s4_judge.against_the_base(by, base, ram_map, st9.base(), 0x00401220)
        self.assertEqual(got["problems"], [])
        self.assertEqual(got["said"], {"frames_s2_3_stored": 36, "cells_the_state_sets": 0,
                                       "states": [{"state": s, "frames_held": 36, "bits_that_differ": 0, "of_them_cells_the_state_sets": 0, "in_the_frame_written": 0} for s in range(3)],
                                       "frame_written": {"address": "0x00401220", "cells": 64, "cells_the_state_sets": 0}})

    def test_the_run_with_the_ram_set_read_its_cells_and_wrote_a_frame_that_held_none_of_them(self):
        by, base, ram_map = self.frames("s4_1b", st.SET)
        got = s4_judge.against_the_base(by, base, ram_map, st9.code(0), 0x00401220)
        self.assertEqual(got["problems"], [])
        self.assertEqual(got["said"], {"frames_s2_3_stored": 36, "cells_the_state_sets": 128,
                                       "states": [{"state": s, "frames_held": 36, "bits_that_differ": 128, "of_them_cells_the_state_sets": 128, "in_the_frame_written": 0} for s in range(3)],
                                       "frame_written": {"address": "0x00401220", "cells": 64, "cells_the_state_sets": 0}})
        self.assertEqual({a: sum(1 for w in range(101) for b in range(32) if (by[0][a][w] ^ base[f"{a:#010x}"][w]) >> b & 1) for a in range(0x00401220, 0x00401224)},
                         {0x00401220: 0, 0x00401221: 64, 0x00401222: 0, 0x00401223: 64}, "the frame written and the one after it: the stream's second frame was not the frame loaded")
        # held to the run that sets every cell, it is not that run: half the cells read as loaded
        problems = s4_judge.against_the_base(by, base, ram_map, [15] * st9.DEPTH, 0x00401220)["problems"]
        self.assertEqual(len(problems), 3)
        self.assertTrue(problems[0].startswith("state 0: 128 cell(s) of the RAM read as S2.3 stored them for the RAM all zero, and this run sets them — the first: cell 126 at 0x00401220, word 61, bit 0"), problems[0])

    def test_the_judge_of_the_new_run_given_the_stored_run_with_the_ram_set(self):
        H9.prepared()
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_1c_judge.py"), str(ROOT / "evidence" / "s4_1b_17A6" / "run" / "result.bin")], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stderr), (1, ""), "the judge ran and failed the result")
        v = json.loads(p.stdout)
        self.assertEqual((v["verdict"], v["run"]["kind"]), ("FAIL", "ones"))
        self.assertTrue(has(v, "PL access 2: 0x00000000 written to 0x40000010, where 0x0000000f is due"), "its first write to the RAM is not this run's")
        self.assertTrue(has(v, "state 0: 128 cell(s) of the RAM read as S2.3 stored them for the RAM all zero, and this run sets them — the first: cell 126 at 0x00401220"))
        self.assertEqual([x["in_the_frame_written"] for x in v["frames"]["against_s2_3_s_first_state"]["states"]], [0, 0, 0])
        self.assertEqual(v["frames"]["against_s2_3_s_first_state"]["frame_written"], {"address": "0x00401220", "cells": 64, "cells_the_state_sets": 64})


class FromTheCommandLine(unittest.TestCase):
    def test_the_lists_program_prints_the_six_runs(self):
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_1_states.py")], capture_output=True, text=True)
        lines = p.stdout.splitlines()
        self.assertEqual((p.returncode, len(lines)), (0, 6), p.stderr)
        self.assertEqual(lines[4], "up: 4 states, 1960 entries (1951 accesses), 24 reads a state, 2 writes at 0x00401220 (0 of its 64 cells of the RAM set), 0x00401221 after it, "
                                   "each with word 62 bit 31 turned over — cell 8, memory 0 at RAM address 8; the bit reads 0 before the first, may write 0x00101000, "
                                   "118 records, result 60622 words (242488 bytes)")
        self.assertEqual(lines[5], "down: 4 states, 2088 entries (2079 accesses), 24 reads a state, 2 writes at 0x00401220 (64 of its 64 cells of the RAM set), 0x00401221 after it, "
                                   "each with word 61 bit 16 turned over — cell 190, memory 2 at RAM address 62; the bit reads 1 before the first, may write 0x00111000, "
                                   "118 records, result 60878 words (243512 bytes)")
        self.assertTrue(lines[0].startswith("none: 1 states, 517 entries (516 accesses), 12 reads a state, no write,"))
        self.assertIn("loaded: 3 states, 1372 entries (1366 accesses), 24 reads a state, one write at 0x00401220 (0 of its 64 cells of the RAM set), 0x00401221 after it", lines[1])
        self.assertIn("set: 3 states, 1500 entries (1494 accesses), 24 reads a state, one write at 0x00401220 (0 of its 64 cells of the RAM set), 0x00401221 after it", lines[2])
        self.assertIn("ones: 3 states, 1500 entries (1494 accesses), 24 reads a state, one write at 0x00401220 (64 of its 64 cells of the RAM set), 0x00401221 after it", lines[3])
        self.assertEqual(lines[2].split(", may write")[1], lines[3].split(", may write")[1], "the two runs that set the RAM are of one size")

    def test_a_judge_run_on_a_file(self):
        H9.prepared()
        exp = json.loads((BUILD / "expected_s4_0.json").read_text())
        k = s1a_run.known_for("s4_0")
        cells = [(e["ram_address"], e["memory"], int(e["address"].split("/")[0], 16), int(e["address"].split("/")[1]), int(e["address"].split("/")[2]), 0)
                 for e in k["ram_map"]["entries"]]
        reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
        r = T.Run(st.NONE, reads=reads, cells=cells, device=H8.device(k["census"], reads), **{f"w{i}": int(w, 16) for i, w in enumerate(exp["params"])})
        d = Path(scratch_dirs.mkdtemp(prefix="sms4cli_"))
        (d / "result.bin").write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_0_judge.py"), str(d / "result.bin")], capture_output=True, text=True)
        v = json.loads(p.stdout)
        self.assertEqual((p.returncode, v["verdict"], v["run"]["kind"], v["finding"]["COR1"]), (1, "FAIL", "none", COR1), "a twin's STAT and COR0 are not the board's")
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_judge.py"), str(d / "result.bin"), "none"], capture_output=True, text=True)
        self.assertEqual(json.loads(p.stdout)["problems"], v["problems"])
        for args in ([str(d / "no_such_file")], []):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_0_judge.py"), *args], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2, args)
        (d / "odd.bin").write_bytes(b"abc")
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_0_judge.py"), str(d / "odd.bin")], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout.strip()), (2, "the result is not a whole number of words"))
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_judge.py"), str(d / "result.bin"), "both"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)


class Board10(H9.Board9):
    """The pretend board of the stage-9 tests with the write block where the run script sends it."""

    def c_go(self, w):
        tmp = Path(scratch_dirs.mkdtemp(prefix="smwblk_"))
        blob = self.blobs.get(s1a_run.WBLK_ADDR, b"")
        (tmp / "wblk.txt").write_text("\n".join(f"{x:x}" for x in struct.unpack("<%dI" % (len(blob) // 4), blob)) + "\n")
        self.q["env"] = dict(self.q.get("env", {}), SM_WBLK=str(tmp / "wblk.txt"))
        return super().c_go(w)

    def load(self, loady: str, path: str):
        reply = super().load(loady, path)
        if self.q.get("corrupt_wblk") and f"{s1a_run.WBLK_ADDR:08x}" in loady:
            blob = self.blobs[s1a_run.WBLK_ADDR]; self.blobs[s1a_run.WBLK_ADDR] = blob[:8] + bytes([blob[8] ^ 1]) + blob[9:]
        return reply


NAMES = {st.NONE: "s4_0", st.LOADED: "s4_1a", st.SET: "s4_1b", st.ONES: "s4_1c", st.UP: "s4_2a", st.DOWN: "s4_2b"}


def the_set(kind: str) -> dict:
    """The set of a run as the build writes it, with the lists of the made-up device in the place of the board's: the
    words that count them, and for a run that writes the word for COR1 as the run script fills it in."""
    H9.prepared()
    name, p = NAMES[kind], plan(kind)
    exp = json.loads(s1a_run.STAGES[name]["expected"].read_text())
    if kind != st.NONE:
        exp = s1a_run.with_cor1(name, exp, known(kind))
    par = list(exp["params"])
    for k, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
        par[k] = f"{v:08x}"
    return dict(exp, params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])], acc=[f"{w:08x}" for w in p["acc"]],
                wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])


def run10(kind: str, fault: str = "", env: dict | None = None, out: Path | None = None, **quirks):
    """A run of S4.0 or S4.1 through the run script, on the pretend board, over the made-up device."""
    name, p = NAMES[kind], plan(kind)
    exp = the_set(kind)
    out = Path(scratch_dirs.mkdtemp(prefix="smout10_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"))
    if exp["wblk"]:
        (out / "wblk.bin").write_bytes(s1a_run.wblk_bytes(exp))
        exp = dict(exp, wblk_file=str(out / "wblk.bin"))
    srl = Path(scratch_dirs.mkdtemp(prefix="smsrl10_")) / "srlmap.txt"
    srl.write_text("".join("%d %d %x %d %d %d\n" % c for c in srl_cells()))
    pl = s1a_run.pl_file(exp).read_bytes()
    u = Board10(fault, far_rule="skip", card_has_s2a=True, cells=CELLS, env=dict({"SM_SRLMAP": str(srl)}, **(env or {})),
                **H8.device(CENSUS, p["reads"]), **quirks)
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(kind), len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", "s4000000.bin", name)
    return rec, u, out


class ThroughTheRunScript(unittest.TestCase):
    """The rehearsal: each run made, stored and judged as a board's would be."""

    def test_the_three_runs_pass_and_are_stored_whole(self):
        for kind in st.KINDS:
            with self.subTest(kind):
                rec, u, out = run10(kind)
                self.assertEqual((rec["verdict"], rec["problems"], rec.get("stop")), ("PASS", [], None))
                self.assertEqual(rec["result_layout"], NAMES[kind])
                v = json.loads((out / "verdict.json").read_text())
                self.assertEqual((v["verdict"], v["run"]["kind"]), ("PASS", kind))
                sent = [c for c in u.commands if c.startswith("loady")]
                self.assertEqual(f"loady {s1a_run.WBLK_ADDR:08x}" in sent, kind != st.NONE, "the write block goes to the board for a run that writes, and for no other")
                self.assertEqual((out / "wblk.bin").is_file(), kind != st.NONE)
                self.assertTrue(all((out / n).is_file() for n in ("result.bin", "run.json", "header.bin", "list.bin", "acc.bin")))
                if kind != st.NONE:
                    self.assertLess(sent.index(f"loady {s1a_run.WBLK_ADDR:08x}"), sent.index("loady 02000000"), "before the prober")
                    crc = f"{zlib.crc32((out / 'wblk.bin').read_bytes()) & 0xFFFFFFFF:08x}"
                    self.assertIn(f"crc32 {s1a_run.WBLK_ADDR:08x} {(out / 'wblk.bin').stat().st_size:x}", u.commands)
                    self.assertIn(crc, json.dumps(rec))

    def test_the_first_access_to_the_design_is_made_at_the_prompt(self):
        rec, u, out = run10(st.NONE)
        self.assertIn("md.l 40000000 1", u.commands)
        self.assertLess(u.commands.index("md.l 40000000 1"), u.commands.index("go 02000000"))

    def test_a_write_block_that_does_not_arrive_whole_and_the_prober_is_not_started(self):
        rec, u, out = run10(st.LOADED, corrupt_wblk=True)
        self.assertNotEqual(rec["verdict"], "PASS")
        self.assertNotIn("go 02000000", u.commands)
        self.assertIn("the write block in RAM is the block", json.dumps(rec))

    def test_a_run_that_stops_at_the_write_is_stored_whole_and_fails(self):
        for fault, said in (("wother@1", "reading C was not what was sent"), ("werr@1", "the run did not complete: status 0x221")):
            rec, u, out = run10(st.LOADED, fault=fault)
            self.assertEqual((rec["verdict"], rec["judge"]), ("FAIL", "FAIL"), fault)
            self.assertTrue((out / "result.bin").is_file() and (out / "verdict.json").is_file())
            self.assertTrue(any(said in x for x in json.loads((out / "verdict.json").read_text())["problems"]))

    def test_a_register_that_reads_otherwise_under_the_run_script(self):
        rec, u, out = run10(st.LOADED, env={"SM_CREG": "cor1:f0000100"})
        self.assertEqual((rec["verdict"], rec["judge"]), ("FAIL", "FAIL"))
        v = json.loads((out / "verdict.json").read_text())
        self.assertTrue(any("a gate of the write did not hold" in x for x in v["problems"]))
        self.assertEqual(v["writes"][0]["gate_that_did_not_hold"], "COR1")


class TheWordForCor1(unittest.TestCase):
    """A run that writes is given, for COR1, the word S4.0 read; and there is no such run before S4.0's is stored."""

    def stored(self, verdict) -> Path:
        d = Path(scratch_dirs.mkdtemp(prefix="sms40_"))
        (d / "verdict.json").write_text(json.dumps(verdict))
        return d / "verdict.json"

    def with_stored(self, verdict, what):
        H9.prepared()
        old = {n: s1a_run.STAGES[n]["s4_0"] for n in ("s4_1a", "s4_1b", "s4_1c", "s4_2a", "s4_2b")}
        try:
            for n in old:
                s1a_run.STAGES[n]["s4_0"] = ROOT / "evidence" / "no_such_run" / "verdict.json" if verdict is None else self.stored(verdict)
            self.at = s1a_run.STAGES["s4_1a"]["s4_0"]
            return what()
        finally:
            for n, path in old.items():
                s1a_run.STAGES[n]["s4_0"] = path

    def verdict(self, cor1: str = "0x00000000", verdict: str = "PASS") -> dict:
        return {"verdict": verdict, "registers": {"COR1": {"values": {cor1: [5, 22]}, "value": cor1}}}

    def test_no_run_that_writes_before_s4_0_is_stored(self):
        for name in ("s4_1a", "s4_1b", "s4_1c", "s4_2a", "s4_2b"):
            with self.assertRaisesRegex(ValueError, "no run that writes is made before S4.0's is stored"):
                self.with_stored(None, lambda: s1a_run.known_for(name))
            with self.assertRaisesRegex(ValueError, "no run that writes is made before S4.0's is stored"):
                self.with_stored(None, lambda: s1a_run.set_of(name))
        self.assertNotIn("s4_0", s1a_run.STAGES["s4_0"], "S4.0 itself waits for nothing")
        self.assertEqual(s1a_run.set_of("s4_0")["params"][23], "00000000")

    def test_the_word_is_what_s4_0_read(self):
        for cor1 in ("0x00000000", "0x00020003"):
            exp = self.with_stored(self.verdict(cor1), lambda: s1a_run.set_of("s4_1a"))
            self.assertEqual(exp["params"][23], cor1[2:])
            self.assertEqual(exp["cor1"], {"word": cor1[2:], "from": str(self.at)}, "a file outside the tree is named whole")
            k = self.with_stored(self.verdict(cor1), lambda: s1a_run.known_for("s4_1b"))
            self.assertEqual(k["cor1_in_s4_0"], cor1)
            self.assertNotIn("frames_of_s2_3_state_0", k)
            k = self.with_stored(self.verdict(cor1), lambda: s1a_run.known_for("s4_1c"))
            self.assertEqual((k["cor1_in_s4_0"], len(k["frames_of_s2_3_state_0"])), (cor1, 36))

    def test_a_stored_s4_0_that_is_not_a_pass_or_has_no_one_word_or_has_readback_crc_on(self):
        for verdict, said in ((self.verdict(verdict="FAIL"), "the stored verdict of S4.0 is not PASS"), (True, "the stored verdict of S4.0 is not PASS"),
                              ({"verdict": "PASS"}, "does not have one value of COR1"),
                              ({"verdict": "PASS", "registers": {"COR1": {"values": {"0x00000000": [5], "0x00000001": [22]}, "value": "0x00000000"}}}, "does not have one value of COR1"),
                              ({"verdict": "PASS", "registers": {"COR1": {"values": {"0x0": [5]}, "value": "0x0"}}}, "does not have one value of COR1"),
                              (self.verdict("0x00000100"), "has RBCRC_EN set: no run that writes is made")):
            with self.assertRaisesRegex(ValueError, said):
                self.with_stored(verdict, lambda: s1a_run.set_of("s4_1a"))

    def test_a_file_is_named_from_the_tree_s_root_where_it_lies_in_the_tree(self):
        self.assertEqual(s1a_run.named(ROOT / "evidence" / "s4_0_17A6" / "run" / "verdict.json"), "evidence/s4_0_17A6/run/verdict.json")
        self.assertEqual(s1a_run.named(Path("/nowhere/verdict.json")), "/nowhere/verdict.json")
        self.assertEqual(s1a_run.STAGES["s4_1a"]["s4_0"], ROOT / "evidence" / "s4_0_17A6" / "run" / "verdict.json")
        with self.assertRaisesRegex(ValueError, r"is stored \(evidence/no_such_run/verdict.json\)"):   # whether S4.0's own run is stored or not
            self.with_stored(None, lambda: s1a_run.known_for("s4_1a"))
        self.assertFalse((ROOT / "build" / "prober" / "s4_0_made_up").exists(), "no test puts a made-up verdict into the tree")

    def test_the_run_s_record_and_the_dry_run_say_where_the_word_for_cor1_is_from(self):
        rec, u, out = run10(st.LOADED)
        stored = json.loads((out / "run.json").read_text())
        self.assertEqual(stored.get("cor1"), the_set(st.LOADED)["cor1"])
        self.assertEqual(the_set(st.LOADED)["cor1"]["word"], COR1[2:])
        self.assertNotIn("cor1", json.loads((run10(st.NONE)[2] / "run.json").read_text()), "a run with no write is given no word")
        printed: list[str] = []
        def dry():
            with unittest.mock.patch.object(sys, "argv", ["s1a_run.py", "--stage", "s4_1a", "--dry-run"]), \
                    unittest.mock.patch("builtins.print", lambda *a: printed.append(" ".join(map(str, a)))):
                return s1a_run.main()
        self.assertEqual(self.with_stored(self.verdict("0x00020003"), dry), 0, printed[-3:])
        self.assertEqual(printed[0], f"stage s4_1a, the word for COR1 00020003 ({self.at})")

    def test_a_set_that_already_names_a_word_and_a_stage_that_is_given_none(self):
        exp = json.loads(s1a_run.STAGES["s4_1a"]["expected"].read_text())
        exp["params"][23] = "00000001"
        with self.assertRaisesRegex(ValueError, "already names a word for COR1"):
            s1a_run.with_cor1("s4_1a", exp, {"cor1_in_s4_0": "0x00000000"})
        for stage in ("s4_0", "s3_1c", "nothing"):
            with self.assertRaisesRegex(ValueError, "is given no word for COR1 at run time"):
                s1a_run.with_cor1(stage, exp, {"cor1_in_s4_0": "0x00000000"})

    def test_the_dry_run_of_s4_0_and_of_a_run_that_writes(self):
        H9.prepared()
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s4_0", "--dry-run"], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout.strip().splitlines()[-1]), (0, "Dry run: nothing was sent."), p.stderr)
        self.assertIn(f"image {IMAGE_SHA256}  ({IMAGE_BYTES} bytes)", p.stdout)
        self.assertIn("mw.l 10100008 0000000a 1", p.stdout)
        self.assertNotIn("101e0000", p.stdout, "no write block for a run with no write")
        steps = s1a_run.before_go(the_set(st.LOADED), 100, "00000000")
        cmds = [x["cmd"] for x in steps]
        self.assertIn("loady 101e0000", cmds)
        self.assertEqual(cmds[cmds.index("loady 101e0000") + 1], "crc32 101e0000 88")
        self.assertIn("mw.l 1010005c f0000000 1", cmds, "the word for COR1, as the made-up S4.0 read it")
        self.assertIn("md.l 40000000 1", cmds)


# ---- S4.2: a bit turned over by a write, and turned back by a second (docs/s4_plan.md, sections 24 and 25) ----

FLIP_OF = {st.UP: "0→1→0", st.DOWN: "1→0→1"}


def cell_of(kind: str) -> dict:
    return plan(kind)["write"]["cell"]


def ram_reads(r: Run) -> list[int]:
    """Where in the result the values the design read of the RAM stand, in the order read: sixty-four a set of readings."""
    data = st9.registers(DESIGN)["RAM_DATA"]
    return [64 + s4_judge.FIXED + 2 * i + 1 for i, (addr, write, _) in enumerate(r.pl_log()) if addr == data and not write]


def frame_at(r: Run, state: int, far: int) -> tuple[int, int]:
    """Which record holds the frame at an address as a state read it, and where in the record its first word is."""
    for i, rec in enumerate(r.recs()):
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0 and rec["state"] == state and rec["far"] <= far < rec["far"] + len(rec["frames"]):
            return i, DATA + 101 * (far - rec["far"] + 1)
    raise AssertionError(f"no read of {far:#x} in state {state}")


def writes_of(r: Run) -> list[int]:
    return [i for i in range(r.n_records) if r.rec(i)["kind"] == T.KIND_WRITE]


class TheCellOfS42(unittest.TestCase):
    """Section 24, "which cell": named by a rule and by what S2.3 stored, by nothing read for the purpose."""

    def small(self, places, inverted=False) -> dict:
        return {"entries": [{"address": f"{F:#010x}/{word}/{bit}", "cell": n, "inverted": inverted} for n, word, bit in places]}

    def test_the_lowest_numbered_cell_and_the_highest_numbered_in_another_word(self):
        there = sorted((st9.DEPTH * k + a, word, bit) for a, k, far, word, bit, _ in CELLS if far == F)
        low = there[0]
        high = [c for c in there if c[1] != low[1]][-1]
        for kind, (n, word, bit) in ((st.UP, low), (st.DOWN, high)):
            self.assertEqual(st.the_cell(kind, RAM_MAP, F), {"cell": n, "word": word, "bit": bit, "inverted": False, "memory": n // st9.DEPTH, "ram_address": n % st9.DEPTH})
        self.assertEqual((low, high), ((0, 82, 24), (241, 26, 2)), "on the made-up device")
        m = self.small([(7, 5, 1), (9, 6, 2), (200, 5, 3), (3, 5, 30)])           # the highest-numbered cell lies in the word of the lowest
        self.assertEqual((st.the_cell(st.UP, m, F)["cell"], st.the_cell(st.DOWN, m, F)["cell"]), (3, 9))
        m = self.small([(7, 5, 1), (9, 6, 2), (200, 7, 3), (3, 5, 30)])
        self.assertEqual(st.the_cell(st.DOWN, m, F), {"cell": 200, "word": 7, "bit": 3, "inverted": False, "memory": 3, "ram_address": 8})
        self.assertEqual([c["cell"] for c in st.places_in(m, F)], [3, 7, 9, 200], "in the order of the cells' numbers")
        self.assertEqual(st.places_in(m, F + 1), [])

    def refused(self, said: str, what) -> None:
        """`what()` is refused, in those words — and does not fail in some other way."""
        try:
            got = what()
        except ValueError as e:
            self.assertIn(said, str(e))
        except Exception as e:                          # noqa: BLE001 - whatever it is, it is no refusal
            self.fail(f"not refused: it failed with {type(e).__name__}: {e}")
        else:
            self.fail(f"not refused: {got}")

    def test_what_the_rule_cannot_name_is_refused(self):
        for kind in (st.NONE, st.LOADED, st.SET, st.ONES, "both"):
            self.refused(f"the run `{kind}` flips no bit", lambda: st.the_cell(kind, RAM_MAP, F))
        for kind in st.FLIPS:
            self.refused("has no cell of the RAM in the frame written, 0x00000a07", lambda: st.the_cell(kind, RAM_MAP, 0xA07))
        one_word = self.small([(7, 5, 1), (9, 5, 2)])
        self.assertEqual(st.the_cell(st.UP, one_word, F)["cell"], 7)
        self.refused("every cell of the frame 0x00000a03 lies in one word: the rule names no cell for the run `down`", lambda: st.the_cell(st.DOWN, one_word, F))

    def test_a_map_that_does_not_say_where_or_how_a_cell_shows_is_refused(self):
        ok = self.small([(7, 5, 1), (9, 6, 2)])["entries"]
        for name, entries, said in (("a word a frame has not", [dict(ok[0], address=f"{F:#010x}/101/1"), ok[1]], "is at no place of a frame"),
                                    ("a bit a word has not", [dict(ok[0], address=f"{F:#010x}/5/32"), ok[1]], "is at no place of a frame"),
                                    ("a word that is no number", [dict(ok[0], address=f"{F:#010x}/-5/1"), ok[1]], "is at no place of a frame"),
                                    ("nothing said of inversion", [{k: v for k, v in ok[0].items() if k != "inverted"}, ok[1]], "does not say whether the place 0x00000a03/5/1 is inverted"),
                                    ("inversion that is no yes or no", [dict(ok[0], inverted=0), ok[1]], "does not say whether the place"),
                                    ("two cells at one place", [ok[0], dict(ok[1], address=ok[0]["address"])], "has two cells at one place of the frame 0x00000a03"),
                                    ("a cell twice", [ok[0], dict(ok[1], cell=7)], "has a cell twice in the frame")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, said):
                    st.places_in({"entries": entries}, F)
        self.assertEqual(len(st.places_in({"entries": [ok[0], dict(ok[1], address=f"{F:#010x}/100/31")]}, F)), 2, "the last word and the last bit are places")
        with self.assertRaisesRegex(ValueError, "does not say whether the place"):
            st.plan(st.UP, DESIGN, CENSUS, {"entries": [{k: v for k, v in e.items() if k != "inverted"} for e in RAM_MAP["entries"]]}, SRL_MAP)
        self.assertEqual(st.plan(st.ONES, DESIGN, CENSUS, {"entries": [{k: v for k, v in e.items() if k != "inverted"} for e in RAM_MAP["entries"]]}, SRL_MAP)["write"]["cells"], 80,
                         "the runs of S4.1 ask nothing of it")

    def test_a_state_with_one_cell_turned_over(self):
        cell = {"cell": 3 * st9.DEPTH + 9, "memory": 3, "ram_address": 9}
        self.assertEqual(st.turned(st9.base(), cell), [8 if a == 9 else 0 for a in range(st9.DEPTH)])
        self.assertEqual(st.turned([15] * st9.DEPTH, cell), [7 if a == 9 else 15 for a in range(st9.DEPTH)])
        self.assertEqual(st.turned(st.turned(st9.code(0), cell), cell), st9.code(0))


class TheListsOfS42(unittest.TestCase):
    def test_four_states_and_the_same_bit_turned_over_twice(self):
        for kind, ram in ((st.UP, st9.base()), (st.DOWN, [15] * st9.DEPTH)):
            cell = cell_of(kind)
            other = st.turned(ram, cell)
            self.assertEqual(st.states(kind, cell), [{"name": "before", "kind": kind, "ram": ram, "write": False},
                                                     {"name": "the flip", "kind": kind, "ram": other, "write": True, "entry": 0, "before": ram},
                                                     {"name": "the flip back", "kind": kind, "ram": ram, "write": True, "entry": 1, "before": other},
                                                     {"name": "after", "kind": kind, "ram": ram, "write": False}])
            self.assertEqual(sum(bin(a ^ b).count("1") for a, b in zip(ram, other)), 1)
            with self.assertRaisesRegex(ValueError, "flips a bit, and no cell was given"):
                st.states(kind)
            with self.assertRaisesRegex(ValueError, "flips a bit, and no cell was given"):
                st.accesses(kind, DESIGN)

    def test_the_accesses_of_a_run(self):
        reg = st9.registers(DESIGN)
        for kind, ram, made in ((st.UP, st9.base(), 0), (st.DOWN, [15] * st9.DEPTH, st9.DEPTH)):
            p = plan(kind)
            e, other = p["entries"], p["states"][1]["ram"]
            marks = [(i, v) for i, (k, a, v) in enumerate(e) if k == st.A_MARK]
            self.assertEqual([v for _, v in marks], [st.MARK_FRAMES, st.MARK_END, st.MARK_WRITE, st.MARK_FRAMES, st.MARK_END, st.MARK_WRITE | 1 << 8, st.MARK_FRAMES, st.MARK_END,
                                                     st.MARK_FRAMES, st.MARK_END], "the first entry of the write list in the second state, the second in the third")
            data_writes = [(i, v) for i, (k, a, v) in enumerate(e) if k == st.A_WRITE and a == reg["RAM_DATA"]]
            self.assertEqual((len(data_writes), {v for _, v in data_writes}), (made, {15} if made else set()))
            self.assertTrue(all(i < marks[0][0] for i, _ in data_writes), "user logic writes before anything is read, and never after")
            self.assertEqual({v for k, a, v in e if k == st.A_EXPECT and a == reg["WRITES"]}, {made}, "the design's count of its writes is the same in every reading")
            readings = [v for k, a, v in e if k == st.A_EXPECT and a == reg["RAM_DATA"]]
            # ten sets of readings: two in the first state; before the write, after it and after the frames in each of the next two; two in the last
            self.assertEqual(readings, ram * 3 + other * 3 + ram * 4)
            between = [i for i, (k, a, v) in enumerate(e) if k == st.A_EXPECT and a == reg["RAM_DATA"] and v != ram[0 if kind == st.UP else 1]]
            self.assertEqual(len(between), 3, "the one address reads otherwise in three sets of readings")
            self.assertTrue(marks[2][0] < between[0] and between[-1] < marks[5][0], "after the first write and before the second")
            self.assertEqual(sum(1 for k, a, v in e if k == st.A_READ and a == reg["COUNT"]), 20)
            self.assertEqual(p["may_write"], st9.may_write(e, DESIGN))
            self.assertEqual(p["reads"], s2_2_shares.reads_of(T9.COLUMN) + s2_2_shares.reads_of([0xB00 + m for m in range(6)]), "both columns, in every state")
            self.assertEqual((p["records"], p["result_words"]), (2 + 10 + 4 * len(p["reads"]) + 10, p["hdr"] + p["records"] * 480))

    def test_the_run_with_the_ram_as_loaded_may_write_no_data_to_the_ram(self):
        up, down, ones = (plan(k)["may_write"] for k in (st.UP, st.DOWN, st.ONES))
        self.assertEqual((down, up & down, bin(up ^ down).count("1")), (ones, up, 1), "the one register more a run that sets the RAM may write: the RAM's data")
        self.assertEqual(up, plan(st.LOADED)["may_write"])

    def test_the_block_names_one_address_one_place_of_one_bit_and_two_writes(self):
        for kind, before, set_there in ((st.UP, 0, 0), (st.DOWN, 1, 80)):
            p, cell = plan(kind), st.the_cell(kind, RAM_MAP, F)
            flip = cell["word"] << 8 | cell["bit"]
            self.assertEqual(p["wblk"], [st.WBLK_MAGIC, 1, F, 0, 0, 0, 1, F, cell["word"], 1 << cell["bit"]] + [0] * 21 + [2, F, flip, F, flip])
            self.assertEqual((p["writes"], p["write_list"]), (2, [(F, flip), (F, flip)]))
            self.assertEqual(p["write"], {"address": F, "next": F + 1, "cells": 80, "cells_set": set_there, "cell": cell, "flip": flip, "bit_before": before})

    def test_the_bit_before_is_read_through_the_map_s_inversion(self):
        inverted = {"entries": [dict(e, inverted=True) for e in RAM_MAP["entries"]]}
        self.assertEqual([st.plan(k, DESIGN, CENSUS, inverted, SRL_MAP)["write"]["bit_before"] for k in st.FLIPS], [1, 0])
        self.assertEqual([plan(k)["write"]["bit_before"] for k in st.FLIPS], [0, 1])


class ABitTurnedOverByAWrite(unittest.TestCase):
    """The two runs on the twin: what the prober does, and what the verdict says of a run with nothing amiss."""

    def test_what_is_sent_is_reading_b_with_the_one_bit_turned_over_and_the_second_write_sends_the_frame_as_it_was(self):
        for kind in st.FLIPS:
            p, r, v = clean(kind)
            cell = cell_of(kind)
            self.assertEqual((r.status, r.violations, r.n_anomalies, r.n_records), (1, [], 0, p["records"]))
            w = writes_of(r)
            self.assertEqual((len(w), r.written), (2, [(F, 202), (F, 202)]), "two writes, each of the frame and the frame after it")
            for at in w:
                sent, b = r.rec(at)["stream"][23:225], r.rec(at - 1)["frames"][0] + r.rec(at - 1)["frames"][1]
                self.assertEqual([(j, sent[j] ^ b[j]) for j in range(202) if sent[j] != b[j]], [(cell["word"], 1 << cell["bit"])])
                self.assertEqual(r.rec(at + 1)["frames"][0] + r.rec(at + 1)["frames"][1], sent, "reading C")
                self.assertEqual(r.rec(at)["value"], cell["word"] << 8 | cell["bit"], "the record names the flip")
            self.assertEqual(r.rec(w[1])["stream"][23:225], r.rec(w[0] - 1)["frames"][0] + r.rec(w[0] - 1)["frames"][1], "what the second write sends is what was there before the first")
            data = st9.registers(DESIGN)["RAM_DATA"]
            self.assertEqual(sum(1 for addr, write, _ in r.pl_log() if write and addr == data), 0 if kind == st.UP else st9.DEPTH, "no write to the RAM by user logic but the setting")

    def test_what_the_verdict_says(self):
        for kind, bits, reads, held, there in ((st.UP, [(0, 1), (1, 0)], "0001110000", [0, 1, 0, 0], [0, 1, 0, 0]),
                                               (st.DOWN, [(1, 0), (0, 1)], "fff777ffff", [256, 255, 256, 256], [80, 79, 80, 80])):
            p, r, v = clean(kind)
            cell = cell_of(kind)
            self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
            self.assertEqual([(w["state"], w["entry"], w["flip"], w["bit_at_the_place_before"], w["bit_at_the_place_after"]) for w in v["writes"]],
                             [(1 + k, k, {"word": cell["word"], "bit": cell["bit"]}, *bits[k]) for k in range(2)])
            self.assertTrue(all(w["sent"] and w["b_is_a"] and w["stream_is_the_plan_s"] and w["c_is_what_was_sent"] and w["whole"] for w in v["writes"]))
            self.assertEqual((v["pl"]["bits_turned_over_by_writes"], v["pl"]["cells_turned_over"], "".join(v["pl"]["read_at_the_address_of_the_cell"])), (2, [cell["cell"]], reads))
            self.assertEqual(v["pl"]["ram_when_the_frames_of_each_state_are_read"], ["".join(f"{x:x}" for x in s["ram"]) for s in p["states"]])
            self.assertEqual(v["pl"]["writes_to_the_ram_by_user_logic"], 0 if kind == st.UP else st9.DEPTH)
            self.assertEqual(v["frames"]["turned_over"], [{"state": 1, "frame": f"{F:#010x}", "word": cell["word"], "bit": cell["bit"], "reads_otherwise_than_in_state_0": True}])
            self.assertEqual((v["frames"]["bits_that_differ"], v["frames"]["differ"]), (1, []))
            against = v["frames"].get("against_s2_3_s_first_state", {})
            self.assertEqual(against.get("frames_s2_3_stored"), 7)
            self.assertEqual([(x["state"], x["frames_held"], x["bits_that_differ"], x["of_them_cells_the_state_sets"], x["cells_the_ram_holds_set"], x["in_the_frame_written"])
                              for x in against.get("states", [])], [(k, 7, held[k], held[k], held[k], there[k]) for k in range(4)])
            self.assertEqual((v["run"]["states"], v["run"].get("cell"), v["run"]["went_through"]), (["before", "the flip", "the flip back", "after"], cell, True))
            self.assertIn("anything of a cell but the one turned over", v["run"].get("what_it_cannot_show", ""))
            self.assertNotIn("that a frame was written", v["run"].get("what_it_cannot_show", ""))
            self.assertEqual(v["registers_held_to"], dict(UNDER, COR1=COR1))

    def test_a_place_that_shows_its_cell_inverted(self):
        """No place of the stored map is inverted; the lists and the judge read the bit through the map all the same.
        A device whose every place of the RAM shows its cell inverted, and a map that says so: the bit reads one where
        the cell holds zero, the write that turns it to zero sets the cell, and the run passes."""
        cells = [(a, k, far, word, bit, 1) for a, k, far, word, bit, _ in CELLS]
        ram_map = as_stored(cells)
        base = T9.Run(states=st9.code_run()[:1], reads=plan(st.NONE)["reads"], cells=cells, srl_cells=srl_cells())
        for kind, bits, reads in ((st.UP, [(1, 0), (0, 1)], "0001110000"), (st.DOWN, [(0, 1), (1, 0)], "fff777ffff")):
            p = st.plan(kind, DESIGN, CENSUS, ram_map, SRL_MAP)
            r = Run(kind, entries=p["entries"], wblk=p["wblk"], reads=p["reads"], cells=cells, srl_cells=srl_cells())
            v = judged(kind, p, r, kn=known(kind, ram_map=ram_map, frames_of_s2_3_state_0=s4_judge.frames_of_state_0(base.words)))
            self.assertEqual((r.status, v["verdict"], v["problems"]), (1, "PASS", []))
            self.assertEqual([(w["bit_at_the_place_before"], w["bit_at_the_place_after"]) for w in v["writes"]], bits)
            self.assertEqual("".join(v["pl"]["read_at_the_address_of_the_cell"]), reads)
            v = judged(kind, p, r, kn=known(kind, frames_of_s2_3_state_0=s4_judge.frames_of_state_0(base.words)))   # held to a map that has no place inverted
            self.assertTrue(has(v, f"the write in state 1: the bit at the place reads {bits[0][0]} before it; by the step's state and S2.3's map it is {bits[0][0] ^ 1}"), v["problems"][:3])


class TheOutcomesOfS42(unittest.TestCase):
    """Section 24, "outcomes said beforehand": each one a twin can meet, in both runs — where the prober stops, and
    what the judge says. Nothing is said of a header that does not fit its records."""

    def test_the_outcomes(self):
        for kind in st.FLIPS:
            cell = cell_of(kind)
            a = cell["ram_address"]
            was = 0 if kind == st.UP else 15
            now = was ^ 1 << cell["memory"]
            base = clean(kind)[1]
            b_read = 1 + len(base.reads) + 2
            for fault, creg, status, writes, said in (
                    ("wignored@1", "", 0xB42, 1, "reading C was not what was sent"), ("wignored@2", "", 0xB42, 2, "reading C was not what was sent"),
                    ("wother@1", "", 0xB42, 1, "reading C was not what was sent"), ("wnext@2", "", 0xB42, 2, "reading C was not what was sent"),
                    ("wdeaf@1", "", 0xA0A, 1, f"the RAM reads {was:#x} at address {a}; by what user logic wrote and the 1 write(s) of a bit before it, it holds {now:#x}"),
                    ("wdeaf@2", "", 0xA0A, 2, f"the RAM reads {now:#x} at address {a}; by what user logic wrote and the 2 write(s) of a bit before it, it holds {was:#x}"),
                    ("wram@1", "", 0xA0A, 1, f"the RAM reads {was ^ 4:#x} at address 9; by what user logic wrote and the 1 write(s) of a bit before it, it holds {was:#x}"),
                    ("wram@2", "", 0xA0A, 2, f"the RAM reads {was ^ 4:#x} at address 9; by what user logic wrote and the 2 write(s) of a bit before it, it holds {was:#x}"),
                    ("wsrl@1", "", 0xA0A, 1, "the shift registers read 0xe at address 3; the design loads 0xf"),
                    ("wcount@2", "", 0xA0A, 2, f"the design counted {1 if kind == st.UP else 65} write(s) and 0 shift(s)"),
                    ("wstat@1", "", 0xB43, 1, "STAT after the write was not STAT before the first state"), ("wstat@2", "", 0xB43, 2, "STAT after the write was not STAT before the first state"),
                    ("werr@1", "", 0x221, 1, "the run did not complete: status 0x221"), ("wdrop@2", "", 0x223, 2, "the run did not complete: status 0x223"),
                    ("wtimeout@2", "", 0x222, 2, "the run did not complete: status 0x222"),
                    ("", "idcode:13722094", 0xB44, 1, "a gate of the write did not hold"), ("", "cor1:f0000100", 0xB44, 1, "a gate of the write did not hold"),
                    (f"flip@{b_read}", "", 0xB40, 1, "reading B was not reading A: nothing was sent"),
                    ("wbuf@30", "", 0xB41, 1, "the prober refused the buffer: nothing was sent"),
                    ("wfar@1", "", 1, 2, "state 1: the frame 0x00000a05 differs from its reading in state 0 in 1 bit(s) that no write has left turned over"),
                    ("wfar@2", "", 1, 2, "state 2: the frame 0x00000a05 differs from its reading in state 0 in 1 bit(s) that no write has left turned over"),
                    ("winit@2", "", 1, 2, "an edge of INIT is recorded in INT_STS"), ("wctl0@1", "", 1, 2, "CTL0 does not read the same every time"),
                    ("countstuck", "", 1, 2, "the design's clock did not go on"),
                    ("wreset@2", "", 1, 2, "it went back: the design began again, or its clock is not the one it had — after the write")):
                with self.subTest(kind=kind, fault=fault or creg):
                    p, r = twin(kind, fault=fault, creg=creg)
                    v = judged(kind, p, r)
                    self.assertEqual((r.status, v["verdict"], len(v["writes"])), (status, "FAIL", writes))
                    self.assertTrue(has(v, said), v["problems"][:3])
                    self.assertFalse([x for x in v["problems"] if "the header's" in x or "by its raw words" in x or "A STREAM" in x or "schedule" in x], v["problems"][:4])
                    self.assertEqual(v["run"]["went_through"], status == 1)

    def test_a_cell_that_does_not_follow_ends_the_run_before_the_frames_are_read(self):
        """Section 25, point 5: the lists hold the design to the cell as the write left it, and the prober stops at the
        first reading after the write that is otherwise — the second write is not made. The frame, by reading C, was
        what was sent: it is the design that reads the old value (outcome 9), or after the second write the turned one
        (outcome 11)."""
        for kind in st.FLIPS:
            p, r, _ = clean(kind)
            whole = writes_of(r)
            for fault, made in (("wdeaf@1", 1), ("wdeaf@2", 2)):
                p, r = twin(kind, fault=fault)
                v = judged(kind, p, r)
                self.assertEqual((r.status, len(writes_of(r)), len(r.written)), (0xA0A, made, made))
                self.assertEqual(r.n_records, whole[made - 1] + 3, "the write's own records — the last of them STAT after it — and none of a read of the state's list")
                self.assertTrue(all(w["c_is_what_was_sent"] and w["whole"] for w in v["writes"]), "the frame reads as written")
                self.assertEqual(len(v["pl"]["read_at_the_address_of_the_cell"]), 4 if made == 1 else 7, "stopped at the first set of readings after the write")
                self.assertEqual(v["pl"]["bits_turned_over_by_writes"], made)

    def test_a_run_that_stops_in_the_readings_after_the_frames_of_the_flip(self):
        """The review of 847d898 (docs/s4_plan.md, section 27). A run that stops in the readings after the frames of the
        second state has read those frames, with the bit turned over. The judge took what the RAM holds in a state
        where the state ends, which such a run does not reach: it said of the bit the write had turned over that no
        write had, and held the state's frames to nothing of S2.3's. A reading of the design is made otherwise here:
        the 466th, which is among those after the frames of the second state — four sets of 99 readings stand before
        them."""
        for kind, held in ((st.UP, [0, 1]), (st.DOWN, [256, 255])):
            cell = cell_of(kind)
            p, r = twin(kind, fault="plflip@466")
            v = judged(kind, p, r)
            self.assertEqual((r.status, sorted({x["state"] for x in v["records"] if x["kind"] == "target"})), (0xA0B, [0, 1]), "the frames of two states were read")
            self.assertEqual(len(v["problems"]), 2, v["problems"])
            self.assertTrue(has(v, "the shift registers read") and has(v, "the run did not complete: status 0xa0b"))
            self.assertEqual(v["frames"]["turned_over"], [{"state": 1, "frame": f"{F:#010x}", "word": cell["word"], "bit": cell["bit"], "reads_otherwise_than_in_state_0": True}])
            self.assertEqual((v["frames"]["bits_that_differ"], v["frames"]["differ"]), (1, []))
            self.assertEqual([(x["state"], x["frames_held"], x["bits_that_differ"], x["cells_the_ram_holds_set"]) for x in v["frames"].get("against_s2_3_s_first_state", {}).get("states", [])],
                             [(k, 7, held[k], held[k]) for k in range(2)])
            self.assertEqual(v["pl"]["ram_when_the_frames_of_each_state_are_read"], ["".join(f"{x:x}" for x in s["ram"]) for s in p["states"][:2]])

    def test_a_run_that_stops_among_the_reads_of_the_frames_of_the_flip(self):
        """A transfer that fails in the second state's reads, after two of them: the state's frames are held to the RAM
        as it is where the schedule reads them — the log ends there — and what the judge says of the state is that
        the frame written was not read. Nothing is said of a bit no write turned over."""
        for kind in st.FLIPS:
            p, r, _ = clean(kind)
            first = 6 + len(r.reads) + 5                 # the reference, the five registers, the first state's reads, the write's five records
            p, r = twin(kind, fault="err@76")
            v = judged(kind, p, r)
            self.assertEqual((r.status, r.n_records), (0x221, first + 2))
            self.assertEqual(len(v["pl"]["ram_when_the_frames_of_each_state_are_read"]), 2)
            self.assertTrue(has(v, f"state 1: the frame {F:#010x}, in which S2.3 found cells of the RAM, was not read"), v["problems"])
            self.assertFalse(has(v, "no write has left turned over") or has(v, "does not come to where the schedule reads them"), v["problems"])
            self.assertEqual(v["pl"]["bits_turned_over_by_writes"], 1)

    def test_a_write_that_no_access_to_the_design_follows_is_not_counted_among_the_bits_turned_over(self):
        """The same review. The judge turned the cell over in its own RAM where the log ended at a write, and counted
        the write — also one the prober had refused and never sent. The log says nothing of such a write: what counts
        is a write after which the design was read again."""
        for kind in st.FLIPS:
            for fault, creg, sent, counted in (("wbuf@30", "", [False], 0), ("", "cor1:f0000100", [False], 0), ("werr@1", "", [True], 0), ("wignored@1", "", [True], 0),
                                               ("wother@1", "", [True], 0), ("wstat@1", "", [True], 0), ("wignored@2", "", [True, True], 1), ("werr@2", "", [True, True], 1),
                                               ("wdeaf@1", "", [True], 1), ("wdeaf@2", "", [True, True], 2), ("wram@1", "", [True], 1)):
                p, r = twin(kind, fault=fault, creg=creg)
                v = judged(kind, p, r)
                self.assertEqual(([w["sent"] for w in v["writes"]], v["pl"]["bits_turned_over_by_writes"]), (sent, counted), (kind, fault or creg))
            self.assertEqual(clean(kind)[2]["pl"]["bits_turned_over_by_writes"], 2)

    def test_a_write_is_counted_from_the_first_access_to_the_design_after_it(self):
        """Where the line of the test above is drawn: the bit is turned over before the first access the log has
        after the write, whatever that access is — in these runs it sets the RAM's address — and not one access
        later. No run of the prober ends its log there; the log is said to be shorter than the run made it."""
        for kind in st.FLIPS:
            p, r, _ = clean(kind)
            e = p["entries"]
            the_writes = [i for i, (k, a, x) in enumerate(e) if s4_judge.is_write_mark(k, x)]
            self.assertEqual(len(the_writes), 2)
            for nth, i in enumerate(the_writes):
                before = sum(1 for k, a, x in e[:i] if k != st.A_MARK)          # the prober's own access is one more
                for after, counted in ((0, nth), (1, nth + 1), (2, nth + 1)):
                    words = list(r.words)
                    words[64 + 1] = before + 1 + after
                    v = judged(kind, p, r, words=words)
                    self.assertEqual((v["pl"]["accesses"], v["pl"]["bits_turned_over_by_writes"]), (before + 1 + after, counted), (kind, nth, after))

    def test_frames_of_a_state_that_the_log_does_not_come_to(self):
        """A result whose log is said to be shorter than the run made it: the frames of the states past its end are
        held to nothing, and the judge says so of each."""
        for kind in st.FLIPS:
            p, r, _ = clean(kind)
            e = p["entries"]
            marks = [i for i, (k, a, x) in enumerate(e) if k == st.A_MARK]
            words = list(r.words)
            words[64 + 1] = sum(1 for k, a, x in e[:marks[3]] if k != st.A_MARK) - 3      # three accesses short of the frames of the second state
            v = judged(kind, p, r, words=words)
            self.assertEqual(v["verdict"], "FAIL")
            for state in (1, 2, 3):
                self.assertTrue(has(v, f"state {state}: frames of it were read, and the log of the accesses does not come to where the schedule reads them"), state)
            self.assertFalse(has(v, "state 0: frames of it were read"))

    def test_what_passes_and_is_reported(self):
        """Bit 5 after a write is recorded and cleared, and stops nothing (outcome 16 says where it is expected; the
        twin puts it after a write). A stream whose second frame is written too is not told from a clean run: the run
        cannot show whether it is (section 24, what the step will not show)."""
        for kind in st.FLIPS:
            p, r = twin(kind, fault="wbit5@2")
            v = judged(kind, p, r)
            w = writes_of(r)[1]
            self.assertEqual((v["verdict"], v["bit_5"]["shown_after_records"], v["bit_5"]["cleared_after_records"]), ("PASS", [w], [w]))
            p, r = twin(kind, fault="wpad@1")
            self.assertEqual(judged(kind, p, r)["verdict"], "PASS")

    def test_a_run_that_stops_is_stored_whole_through_the_run_script(self):
        rec, u, out = run10(st.UP, fault="wdeaf@1")
        self.assertEqual((rec["verdict"], rec["judge"]), ("FAIL", "FAIL"))
        v = json.loads((out / "verdict.json").read_text())
        self.assertTrue(any("by what user logic wrote and the 1 write(s) of a bit before it, it holds 0x1" in x for x in v["problems"]))
        self.assertTrue((out / "result.bin").is_file() and (out / "wblk.bin").is_file())


class TheJudgeOfS42DoesNotTakeTheBoardsWord(unittest.TestCase):
    """A run that went through, and words of its result changed afterwards; lists that are not the step's; a map and
    frames that are not what S2.3 stored. Each of the six points of section 24, "what the judge holds"."""

    def changed(self, kind: str, change) -> dict:
        p, r, _ = clean(kind)
        words = list(r.words)
        change(words, r)
        return judged(kind, p, r, words=words)

    def test_the_design_reads_the_cell_as_before_between_the_writes(self):
        for kind in st.FLIPS:
            cell = cell_of(kind)
            a, was = cell["ram_address"], 0 if kind == st.UP else 15
            now = was ^ 1 << cell["memory"]
            for sets, value, n, holds in (((3, 4, 5), was, 1, now),     # between the writes: the old value
                                          ((6,), now, 2, was),          # after the second write: still turned
                                          ((2,), now, 0, was),          # before the first write: turned already
                                          ((9,), now, 2, was)):         # in the last state
                def change(words, r, sets=sets, value=value):
                    at = ram_reads(r)
                    for k in sets:
                        words[at[st9.DEPTH * k + a]] = value
                v = self.changed(kind, change)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(has(v, f"the RAM reads {value:#x} at address {a}; by what user logic wrote and the {n} write(s) of a bit before it, it holds {holds:#x}"), (sets, v["problems"][:3]))

    def test_another_cell_changed_between_the_writes(self):
        for kind in st.FLIPS:
            cell = cell_of(kind)
            a, was = (cell["ram_address"] + 5) % st9.DEPTH, 0 if kind == st.UP else 15
            def change(words, r):
                words[ram_reads(r)[st9.DEPTH * 4 + a]] = was ^ 2
            self.assertTrue(has(self.changed(kind, change), f"the RAM reads {was ^ 2:#x} at address {a}; by what user logic wrote and the 1 write(s) of a bit before it, it holds {was:#x}"))

    def test_the_frames_of_a_state_against_the_first(self):
        for kind in st.FLIPS:
            cell = cell_of(kind)
            def back(words, r):                         # the place reads in the second state as it did in the first
                i, at = frame_at(r, 1, F)
                words[r.hb + i * REC + at + cell["word"]] ^= 1 << cell["bit"]
            v = self.changed(kind, back)
            self.assertTrue(has(v, f"state 1: the bit turned over ({F:#010x}, word {cell['word']}, bit {cell['bit']}) reads as it did in state 0"), v["problems"][:3])
            self.assertEqual(v["frames"]["turned_over"][0]["reads_otherwise_than_in_state_0"], False)
            for state in (2, 3):
                def still(words, r, state=state):       # the place still reads turned over after the second write
                    i, at = frame_at(r, state, F)
                    words[r.hb + i * REC + at + cell["word"]] ^= 1 << cell["bit"]
                v = self.changed(kind, still)
                self.assertTrue(has(v, f"state {state}: the frame {F:#010x} differs from its reading in state 0 in 1 bit(s) that no write has left turned over"), v["problems"][:3])
                self.assertEqual(v["frames"]["differ"][0]["listed"], [{"word": cell["word"], "bit": cell["bit"]}])
            def other(words, r):                        # another bit of the frame written, while the cell is turned over
                i, at = frame_at(r, 1, F)
                words[r.hb + i * REC + at + 40] ^= 1 << 13
            v = self.changed(kind, other)
            self.assertTrue(has(v, f"state 1: the frame {F:#010x} differs from its reading in state 0 in 1 bit(s) that no write has left turned over"))
            self.assertFalse(has(v, "reads as it did in state 0"))
            self.assertEqual(v["frames"]["bits_that_differ"], 2)
            def elsewhere(words, r):                    # a bit of a frame of the other column
                i, at = frame_at(r, 1, 0xB04)
                words[r.hb + i * REC + at + 7] ^= 1
            self.assertTrue(has(self.changed(kind, elsewhere), "state 1: the frame 0x00000b04 differs from its reading in state 0 in 1 bit(s) that no write has left turned over"))

    def test_the_frames_of_every_state_against_what_s2_3_stored(self):
        for kind, held in ((st.UP, [0, 1, 0, 0]), (st.DOWN, [256, 255, 256, 256])):
            p, r, _ = clean(kind)
            v = judged(kind, p, r, kn={k: x for k, x in known(kind).items() if k != "frames_of_s2_3_state_0"})
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(has(v, "the frames S2.3's code run stored for its first state were not given: the frames cannot be held to the cells the RAM holds"))
            self.assertNotIn("against_s2_3_s_first_state", v["frames"])
            base = {k: list(x) for k, x in base_frames().items()}
            base[f"{0xA05:#010x}"][17] ^= 1 << 9        # a bit of a frame the run does not write, in what S2.3 is said to have stored: every state differs there
            v = judged(kind, p, r, kn=known(kind, frames_of_s2_3_state_0=base))
            for state in range(4):
                self.assertTrue(has(v, f"state {state}: 1 bit(s) differ from what S2.3 stored for the RAM all zero that are no cell this run sets — the first: 0x00000a05, word 17, bit 9"), state)
            self.assertEqual([x["bits_that_differ"] for x in v["frames"].get("against_s2_3_s_first_state", {}).get("states", [])], [n + 1 for n in held])

    def test_a_run_whose_lists_turn_over_another_cell(self):
        """A run made with the lists and the block of another cell of the frame goes through on the twin, and is not
        the step's run: the block, the list and the bit turned over are each said."""
        there = st.places_in(RAM_MAP, F)
        for kind in st.FLIPS:
            cell = cell_of(kind)
            n = next(c for c in there if c["cell"] != cell["cell"] and c["cell"] % st9.DEPTH != cell["ram_address"])
            other = dict(n, memory=n["cell"] // st9.DEPTH, ram_address=n["cell"] % st9.DEPTH)
            p = plan(kind)
            flip = other["word"] << 8 | other["bit"]
            entries = st.accesses(kind, DESIGN, other)
            wblk = st.write_block([F], [(F, other["word"], 1 << other["bit"])], [(F, flip)] * 2)
            r = Run(kind, entries=entries, wblk=wblk, reads=p["reads"], cells=CELLS, srl_cells=srl_cells())
            self.assertEqual(r.status, 1)
            words = list(r.params) + s2_2_shares.list_words(p["reads"]) + st9.acc_words(entries, DESIGN) + wblk
            self.assertEqual(s4_judge.judge(r.words, known(kind), words)["verdict"], "PASS", "the stage has nothing against it")
            v = judged(kind, p, r, plan_words=words)
            self.assertEqual(v["verdict"], "FAIL")
            for said in ("the list of accesses is not the one the step has for this design", "the write block is not the one the step has",
                         f"the write in state 1 turns over {{'word': {other['word']}, 'bit': {other['bit']}}}; the step turns over word {cell['word']} bit {cell['bit']}",
                         f"state 1: by what user logic wrote and the bits the writes turned over, the RAM holds"):
                self.assertTrue(has(v, said), (said, v["problems"][:6]))
            self.assertEqual(v["pl"]["cells_turned_over"], [other["cell"]], "what the log is held to is what the block turns over, by the map")

    def test_a_block_that_turns_over_a_bit_that_is_no_cell(self):
        cells = {(c[2], c[3], c[4]) for c in CELLS}
        word, bit = next((w, b) for w in range(1, 101) for b in range(32) if (F, w, b) not in cells)
        for kind in st.FLIPS:
            p = plan(kind)
            wblk = st.write_block([F], [(F, word, 1 << bit)], [(F, word << 8 | bit)] * 2)
            r = Run(kind, entries=p["entries"], wblk=wblk, reads=p["reads"], cells=CELLS, srl_cells=srl_cells())
            self.assertEqual(r.status, 0xA0A, "the frame takes the bit; no cell follows, and the list holds the design to one that does")
            v = judged(kind, p, r, plan_words=list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + wblk)
            self.assertTrue(has(v, f"the write list turns over word {word} bit {bit} of {F:#010x}, which S2.3's map has as no cell of the RAM"), v["problems"][:4])
            self.assertTrue(has(v, "the write block is not the one the step has"))

    def test_a_run_of_s4_1_is_no_run_of_s4_2_and_the_other_way(self):
        p, r, _ = clean(st.ONES)
        v = judged(st.DOWN, p, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this design") and has(v, "the write block is not the one the step has"))
        p, r, _ = clean(st.DOWN)
        v = judged(st.ONES, p, r)
        self.assertTrue(has(v, "the write block names a place that may be flipped: no run of S4.0 or S4.1 changes a bit"))
        self.assertTrue(has(v, "the run makes 2 write(s); the step makes 1"))
        p, r, _ = clean(st.UP)
        self.assertTrue(has(judged(st.DOWN, p, r), "the list of accesses is not the one the step has for this design"))

    def test_a_map_with_an_entry_that_names_no_place(self):
        """An entry of another frame than the one written whose word is no number: the lists can be made, and the judge
        says that it cannot read the map by place."""
        other = next(i for i, e in enumerate(RAM_MAP["entries"]) if not e["address"].startswith(f"{F:#010x}/"))
        entries = list(RAM_MAP["entries"])
        entries[other] = dict(entries[other], address=entries[other]["address"].split("/")[0] + "/x/1")
        for kind in st.FLIPS:
            p, r, _ = clean(kind)
            try:
                v = judged(kind, p, r, kn=known(kind, ram_map={"entries": entries}))
            except Exception as e:                      # noqa: BLE001 - a judge that does not come to a verdict has judged nothing
                self.fail(f"the judge came to no verdict: {type(e).__name__}: {e}")
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(has(v, "S2.3's map of the RAM cannot be read by place: ValueError"), v["problems"][:3])
            self.assertTrue(has(v, "the frames cannot be held to S2.3's map of the RAM: ValueError"), v["problems"][:5])

    def test_the_judges_of_the_two_runs_from_the_command_line(self):
        """Each run's own set on the twin, with the RAM's cells where S2.3 found them and the registers as S3.0 read
        them: the judge of the run, from the command line, judges the result as its own run with its own set's words
        (the twin's frames are not the board's, and that alone is what it has against the result)."""
        H9.prepared()
        design = json.loads(st.DESIGN.read_text())
        d = Path(scratch_dirs.mkdtemp(prefix="sms42cli_"))
        for name, module, kind, other in (("s4_2a", "s4_2a_judge.py", st.UP, st.DOWN), ("s4_2b", "s4_2b_judge.py", st.DOWN, st.UP)):
            exp, k = s1a_run.set_of(name), s1a_run.known_for(name)
            real = st.plan(kind, design, k["census"], k["ram_map"], k["srl_map"])
            cells = [(e["ram_address"], e["memory"], int(e["address"].split("/")[0], 16), int(e["address"].split("/")[1]), int(e["address"].split("/")[2]), 0)
                     for e in k["ram_map"]["entries"]]
            reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
            r = T.Run(kind, entries=real["entries"], wblk=real["wblk"], reads=reads, cells=cells, device=H8.device(k["census"], reads),
                      creg="stat:46107ffc,cor0:02003fe5,cor1:00000000", **{f"w{i}": int(w, 16) for i, w in enumerate(exp["params"])})
            self.assertEqual((r.status, r.n_records), (1, 118))
            (d / f"{name}.bin").write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / module), str(d / f"{name}.bin")], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (1, ""))
            v = json.loads(p.stdout)
            self.assertEqual((v["verdict"], v.get("run", {}).get("kind"), v.get("run", {}).get("went_through")), ("FAIL", kind, True))
            self.assertEqual([x for x in v["problems"] if "S2.3 stored" not in x], [], "nothing but the frames, which are a twin's")
            self.assertEqual([(w["bit_at_the_place_before"], w["bit_at_the_place_after"]) for w in v["writes"]], [(0, 1), (1, 0)] if kind == st.UP else [(1, 0), (0, 1)])
            self.assertEqual("".join(v["pl"]["read_at_the_address_of_the_cell"]), "0001110000" if kind == st.UP else "fffbbbffff")
            q = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_judge.py"), str(d / f"{name}.bin"), kind], capture_output=True, text=True)
            self.assertEqual(json.loads(q.stdout), v)
            q = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_judge.py"), str(d / f"{name}.bin"), other], capture_output=True, text=True)
            self.assertTrue(any("not the planned ones" in x for x in json.loads(q.stdout)["problems"]), "held to the other run's set, it is not that run")


if __name__ == "__main__":
    unittest.main()
