"""S4.4a and S4.4b on the host — docs/s4_plan.md, sections 49 and 50: the rule for the cells and the shares, the lists
a run is given, the nine sets, the frames S2.2 stored, the judge of the step, the chain of the pass, and the run
script's part.

The device is the made-up one of S4.3's tests (tests/test_s4_3_host.py): the RAM's 256 cells in the last four frames of
a column of seven, the last of them the last of its column. The sets of four are made up for it: two sets of four
places, which every one of the four frames has cells at. The made-up device is one share of the pass; where a test
needs several runs, what is known says how many reads a state may have at most (s4_4_judge.AT_MOST) — nothing the run
script gives has that word. What the judge is given as "stored by S2.2" is what a run that only reads delivers."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import struct
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_4_chain  # noqa: E402
import s4_4_judge as J4  # noqa: E402
import s4_4_states as st4  # noqa: E402
import s4_b5_states as b5  # noqa: E402
import s4_judge  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
import test_prober_s2_3 as T9  # noqa: E402
import test_prober_s4 as T  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
import test_s4_3_host as H3  # noqa: E402
import test_s4_host as H  # noqa: E402
from test_prober_s2_3 import DESIGN  # noqa: E402
from test_prober_s4 import DATA, FRAME, REC  # noqa: E402
from test_s4_3_host import CELLS, CENSUS, RAM_MAP, SRL_MAP, has, once  # noqa: E402

PASS, FOUR = st4.PASS, st4.FOUR
SETS = [[[17, 0], [17, 2], [44, 21], [44, 23]], [[17, 16], [17, 18], [44, 5], [44, 7]]]      # two sets of four places, cells of every frame of the made-up map
FOUND = {"C_remainders": {"the_cells_of_the_ram": {"every_four_as_places": SETS}}}
QUIET4 = [tuple(tuple(p) for p in four) for four in SETS]
AT_MOST = 10                                           # reads a state: the made-up device is then three runs of the pass
WHOLE = T8.READS                                       # the whole made-up device as one list of reads


def plan(kind: str, k: int = 0, at_most: int | None = None, ram_map: dict = RAM_MAP, found: dict | None = FOUND) -> dict:
    return st4.plan(kind, k, DESIGN, CENSUS, ram_map, SRL_MAP, found, at_most)


def stored_frames() -> dict:
    """What a run that only reads delivers of every frame of the made-up device: {address: 101 words}."""
    def make():
        r = T9.Run(states=st9.code_run()[:1], reads=WHOLE, cells=CELLS, srl_cells=H.srl_cells())
        assert r.status == 1, r.status
        return {int(far, 16): words for far, words in s4_judge.frames_of_state_0(r.words).items()}
    return once("frames of the whole made-up device", make)


def known(at_most: int | None = None, **over) -> dict:
    kn = dict(DESIGN, census=CENSUS, ram_map=RAM_MAP, srl_map=SRL_MAP, registers_under_s2a=dict(H.UNDER), cor1_in_s4_0=H.COR1, fours=FOUND,
              frames_in_s2_2={"frames": stored_frames(), "from": ["made up"]})
    if at_most is not None:
        kn[J4.AT_MOST] = at_most
    kn.update(over)
    return {a: b for a, b in kn.items() if b is not None}


def twin(kind: str, k: int = 0, fault: str = "", at_most: int | None = None, bit5: bool = True, quiet4=QUIET4, **more) -> tuple[dict, T.Run]:
    p = plan(kind, k, at_most)
    return p, T.Run("x", fault=fault, entries=p["entries"], wblk=p["wblk"], reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=bit5,
                    quiet4=quiet4, **more)


def planned(p: dict, r: T.Run) -> list[int]:
    return list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + p["wblk"]


def judged(kind: str, k: int, p: dict, r: T.Run, kn: dict | None = None, words=None, plan_words=None) -> dict:
    return J4.judge_run(r.words if words is None else words, known() if kn is None else kn, planned(p, r) if plan_words is None else plan_words, kind, k)


def clean(kind: str, k: int = 0, at_most: int | None = None) -> tuple[dict, T.Run, dict]:
    def make():
        p, r = twin(kind, k, at_most=at_most)
        return p, r, judged(kind, k, p, r, known(at_most))
    return once(("clean 4.4", kind, k, at_most), make)


def faulty(kind: str, fault: str, **more) -> tuple[dict, T.Run, dict]:
    p, r = twin(kind, 0, fault, **more)
    return p, r, judged(kind, 0, p, r)


def tampered(kind: str, change, kn: dict | None = None) -> dict:
    """The verdict on a clean run's words with something changed: `change(words, r)` changes them in place."""
    p, r, _ = clean(kind)
    words = list(r.words)
    change(words, r)
    return judged(kind, 0, p, r, kn=kn, words=words)


def frame_at(r: T.Run, record: int, j: int, word: int) -> int:
    """Where word `word` of frame j of a record lies in the result."""
    return r.hb + record * REC + DATA + FRAME * (j + 1) + word


def record_of(v: dict, state: int, far: int) -> tuple[int, int]:
    """Which record of a verdict is the read of the list that delivers `far` in a state, and which of its frames."""
    for rec in v["records"]:
        if rec.get("kind") == "target" and isinstance(rec.get("op"), int) and not isinstance(rec["op"], bool) and rec.get("state") == state:
            first = int(rec["far"], 16)
            if first <= far < first + rec["frames"]:
                return rec["index"], far - first
    raise AssertionError(f"no read of {far:#x} in state {state}")


def real() -> tuple[dict, dict, dict, dict, dict]:
    return once("the stored documents", lambda: (json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text()),
                                                 json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text()), json.loads(st4.FOUND.read_text())))


class TheRule(unittest.TestCase):
    def test_the_cells_of_both_parts_on_the_stored_map(self):
        """Section 49, from the map S2.3 stored, the census and the sets of four: the pass turns over the cell with the
        lowest number of the first frame of the RAM and of the last; the four, the first set of the first frame."""
        design, census, ram_map, srl_map, found = real()
        p = st4.plan(PASS, 0, design, census, ram_map, srl_map, found)
        self.assertEqual([(c["cell"], c["address"], c["word"], c["bit"], c["next"], c["column_after"] is not None, c["inverted"], c["writes"]) for c in p["cells"]],
                         [(8, 0x00401220, 62, 31, 0x00401221, False, False, [0, 3]), (1, 0x00401223, 62, 31, 0x00401280, True, False, [1, 2])])
        self.assertEqual([(c["memory"], c["ram_address"], c["bit_before"]) for c in p["cells"]], [(0, 8, 0), (0, 1, 0)])
        column = p["cells"][1]["column_after"]
        self.assertEqual((column[0], column[-1], len(column)), (0x00401280, 0x004012A3, 36), "the second frame of that write is the first of the column after")
        f = st4.plan(FOUR, 0, design, census, ram_map, srl_map, found)
        self.assertEqual([(c["cell"], c["address"], c["word"], c["bit"], c["writes"]) for c in f["cells"]],
                         [(40, 0x00401220, 62, 23, [0, 7]), (44, 0x00401220, 62, 21, [1, 6]), (122, 0x00401220, 61, 2, [2, 5]), (126, 0x00401220, 61, 0, [3, 4])])
        self.assertEqual({c["next"] for c in f["cells"]}, {0x00401221})
        self.assertEqual(f["wblk"], st.write_block([0x00401220], [(0x00401220, 61, 0x5), (0x00401220, 62, 0x00A00000)],
                                                   [(0x00401220, w << 8 | b) for w, b in ((62, 23), (62, 21), (61, 2), (61, 0), (61, 0), (61, 2), (62, 21), (62, 23))]))
        self.assertEqual(p["wblk"], st.write_block([0x00401220, 0x00401223], [(0x00401220, 62, 1 << 31), (0x00401223, 62, 1 << 31)],
                                                   [(0x00401220, 62 << 8 | 31), (0x00401223, 62 << 8 | 31), (0x00401223, 62 << 8 | 31), (0x00401220, 62 << 8 | 31)]))

    def test_the_numbers_of_a_run_on_the_stored_map(self):
        design, census, ram_map, srl_map, found = real()
        plans = [st4.plan(PASS, k, design, census, ram_map, srl_map, found) for k in range(J4.RUNS[PASS])]
        self.assertEqual({p["runs"] for p in plans}, {8})
        self.assertEqual(J4.RUNS, {PASS: 8, FOUR: 1}, "the numbers the run script's table is made with")
        self.assertEqual([(len(p["reads"]), sum(n for _, n in p["reads"]), p["records"], p["result_words"]) for p in plans],
                         [(164, 488, 524, 255502), (160, 472, 512, 249742), (164, 492, 524, 255502), (162, 480, 518, 252622)] * 2)
        self.assertEqual({(len(p["entries"]), len(p["log"]), p["writes"], len(p["states"]), p["hdr"]) for p in plans}, {(1960, 1951, 4, 3, J4.SETS["s4_4a0"].HDR)})
        self.assertEqual(J4.LOG_ACCESSES[PASS], 1951)
        f = st4.plan(FOUR, 0, design, census, ram_map, srl_map, found)
        self.assertEqual((len(f["entries"]), len(f["log"]), f["writes"], len(f["reads"]), sum(n for _, n in f["reads"]), f["records"], f["result_words"], f["runs"]),
                         (2744, 2731, 8, 24, 72, 124, 65062, 1))
        self.assertEqual((J4.LOG_ACCESSES[FOUR], f["hdr"]), (2731, J4.SETS["s4_4b"].HDR))
        self.assertEqual(sorted(J4.SETS), ["s4_4a%d" % k for k in range(8)] + ["s4_4b"])
        for name, layout in J4.SETS.items():
            self.assertEqual(name, st4.set_name(layout.KIND, layout.RUN))
            self.assertGreaterEqual(layout.MAX_RECORDS, 524)

    def test_the_shares_are_s2_2_s_reads_cut_anew(self):
        design, census, ram_map, srl_map, found = real()
        plans = [st4.plan(PASS, k, design, census, ram_map, srl_map, found) for k in range(8)]
        every = [read for p in plans for read in p["reads"]]
        self.assertEqual(every, [read for share in s2_2_shares.shares(census) for read in share], "the same reads in the same order")
        block0 = s2_2_shares.layout(census)["block0"]
        self.assertEqual(sorted(far + j for far, n in every for j in range(n)), sorted(block0), "every address of block type 0 in exactly one read")
        self.assertEqual(len(block0), 3864)
        room = st4.room(1951, 4)
        self.assertEqual(room, 168)
        self.assertEqual(st.result_words(3, room, 1951, 4) <= st.RESULT_MAX_WORDS < st.result_words(3, room + 1, 1951, 4), True, "as many reads as the area leaves room for")
        real_max = st.RESULT_MAX_WORDS
        st.RESULT_MAX_WORDS = 2 * real_max
        try:
            self.assertEqual(st4.room(1951, 4), s2_2_shares.LIST_MAX, "and never more than a list holds")
        finally:
            st.RESULT_MAX_WORDS = real_max
        self.assertTrue(all(p["result_words"] <= st.RESULT_MAX_WORDS for p in plans))
        more = st4.plan(PASS, 0, design, census, ram_map, srl_map, found, at_most=10 ** 6)
        self.assertEqual((more["runs"], len(more["reads"])), (8, 164), "more reads a state than there is room for cannot be asked for")
        self.assertEqual(st.result_words(3, 174, 1951, 4), 269902, "S2.2's own shares do not fit three states of a run that writes")
        self.assertGreater(269902, st.RESULT_MAX_WORDS)

    def test_fewer_reads_a_state_only_where_it_is_said(self):
        self.assertEqual([len(plan(PASS, k, AT_MOST)["reads"]) for k in range(3)], [7, 10, 3])
        self.assertEqual((plan(PASS, 0)["runs"], len(plan(PASS, 0)["reads"]), plan(PASS, 0, AT_MOST)["runs"]), (1, 20, 3))
        self.assertEqual(plan(PASS, 0, 500)["runs"], 1, "never more than there is room for")
        for no in (0, -1, True, "7", 1.5):
            with self.assertRaisesRegex(ValueError, "is no number of reads a state may have"):
                plan(PASS, 0, no)
        H9.prepared()
        for name in ("s4_4a0", "s4_4b"):
            self.assertNotIn(J4.AT_MOST, s1a_run.known_for(name), "nothing the run script gives says it")

    def test_what_is_refused(self):
        with self.assertRaisesRegex(ValueError, "the pass has 1 runs, 0 to 0; 1 is none of them"):
            plan(PASS, 1)
        with self.assertRaisesRegex(ValueError, "the pass has 3 runs, 0 to 2; 3 is none of them"):
            plan(PASS, 3, AT_MOST)
        for no in (-1, True, "0", None):
            with self.assertRaisesRegex(ValueError, "is none of them"):
                plan(PASS, no)
            with self.assertRaisesRegex(ValueError, "is none of them"):
                plan(PASS, no, AT_MOST)
        for no in (1, True, False, -1):
            with self.assertRaisesRegex(ValueError, "the four is one run, 0"):
                plan(FOUR, no)
        with self.assertRaisesRegex(ValueError, "no part of the kind 'up'"):
            plan("up", 0)
        with self.assertRaisesRegex(ValueError, "the sets of four were not given"):
            plan(FOUR, 0, found=None)
        self.assertEqual(plan(PASS, 0, found=None)["writes"], 4, "the pass asks no set of four")
        one = {"entries": [e for e in RAM_MAP["entries"] if e["address"].startswith("0x00000a03/")]}
        with self.assertRaisesRegex(ValueError, "cells in one frame only"):
            plan(PASS, 0, ram_map=one)
        set_ = copy.deepcopy(RAM_MAP)
        for e in set_["entries"]:
            if e["cell"] == 0:
                e["inverted"] = True                     # a cell that reads one where the frame holds zero: the frame written is not all of cells that hold zero
        self.assertEqual(plan(PASS, 0, ram_map=set_)["cells"][0]["bit_before"], 1)
        self.assertEqual([st4.set_name(PASS, 0), st4.set_name(PASS, 7), st4.set_name(FOUR, 0)], ["s4_4a0", "s4_4a7", "s4_4b"])
        for kind, run in ((PASS, -1), (PASS, True), (FOUR, 1), ("up", 0), (PASS, "0")):
            with self.assertRaisesRegex(ValueError, "no run"):
                st4.set_name(kind, run)

    def test_the_cells_on_the_made_up_map(self):
        p, f = plan(PASS), plan(FOUR)
        self.assertEqual([(c["cell"], c["address"], c["word"], c["bit"], c["next"], c["column_after"] is not None) for c in p["cells"]],
                         [(0, 0xA03, 17, 0, 0xA04, False), (3, 0xA06, 17, 0, 0xA80, True)])
        self.assertEqual([(c["cell"], c["address"], c["word"], c["bit"]) for c in f["cells"]], [(0, 0xA03, 17, 0), (28, 0xA03, 17, 2), (196, 0xA03, 44, 21), (224, 0xA03, 44, 23)])
        self.assertEqual(f["reads"], st.reads(st.UP, CENSUS, RAM_MAP, SRL_MAP), "the four reads the two columns S4.1 read")
        last = copy.deepcopy(FOUND)                      # a set whose frame is the last of its column cannot be had by the rule; the function says what it would read
        cells = [st4.with_its_frame(CENSUS, RAM_MAP, 0xA06, c) for c in st.places_in(RAM_MAP, 0xA06)[:1]]
        reads = st4.reads_of_the_four(CENSUS, RAM_MAP, SRL_MAP, cells)
        self.assertEqual(reads[:len(f["reads"])], f["reads"])
        self.assertTrue(any(far <= 0xA80 < far + n for far, n in reads) and not any(far <= 0xA80 < far + n for far, n in f["reads"]), "and the column after")
        self.assertEqual(last, FOUND)
        # a map with all its cells in the column's last frame: those of the other frames at words of their own
        only = H.as_stored([(a, k, 0xA06, w + 2 * (far - 0xA03), b, i) for a, k, far, w, b, i in CELLS])
        at_the_edge = plan(FOUR, ram_map=only)
        self.assertEqual(({c["address"] for c in at_the_edge["cells"]}, at_the_edge["reads"]), ({0xA06}, reads), "the plan of the four reads the column after too")
        two = [st4.with_its_frame(CENSUS, RAM_MAP, 0xA06, c) for c in st.places_in(RAM_MAP, 0xA06)[:2]]
        self.assertEqual(st4.reads_of_the_four(CENSUS, RAM_MAP, SRL_MAP, two), reads, "the column after is read once, however many cells have it after them")

    def test_a_frame_with_no_address_of_block_type_0_after_it(self):
        lay = s2_2_shares.layout(CENSUS)
        cell = st.places_in(RAM_MAP, 0xA06)[0]
        still = [far for far in lay["block0"] if s2_2_shares.register_after(lay, far, 0) == far]
        self.assertTrue(still, "the made-up device has rows that end where the register stands still")
        with self.assertRaisesRegex(ValueError, f"the census has no address of block type 0 after {still[0]:#010x}"):
            st4.with_its_frame(CENSUS, RAM_MAP, still[0], cell)
        with self.assertRaisesRegex(ValueError, "the census has no address of block type 0 after 0x00000001"):
            st4.with_its_frame(CENSUS, RAM_MAP, 1, cell)  # an address the census does not have
        # A register that goes on into another block type: neither the made-up census nor the board's has a frame of
        # block type 0 with one after it (it stands still at the last of a row), so the census's answer is made up here.
        real_ = s2_2_shares.register_after
        s2_2_shares.register_after = lambda lay_, far, frames: 0x00800000
        try:
            with self.assertRaisesRegex(ValueError, "the census has no address of block type 0 after 0x00000a06"):
                st4.with_its_frame(CENSUS, RAM_MAP, 0xA06, cell)
        finally:
            s2_2_shares.register_after = real_
        self.assertEqual(st4.with_its_frame(CENSUS, RAM_MAP, 0xA06, cell)["next"], 0xA80)


class TheLists(unittest.TestCase):
    def marks(self, p: dict) -> list[tuple[int, int]]:
        return [(i, v) for i, (k, a, v) in enumerate(p["entries"]) if k == st.A_MARK]

    def held(self, p: dict, begin: int, end: int) -> list[int]:
        """The RAM a set of readings between two entries is held to, by its A_EXPECT of RAM_DATA."""
        reg = st9.registers(DESIGN)
        return [v for k, a, v in p["entries"][begin:end] if k == st.A_EXPECT and a == reg["RAM_DATA"]]

    def test_the_states_the_writes_and_the_marks_of_the_four(self):
        p = plan(FOUR)
        cells = p["cells"]
        self.assertEqual([(s["name"], s["writes"]) for s in p["states"]], [("before", 0), ("standing", 4), ("after", 4)])
        self.assertEqual(p["states"][0]["ram"], st9.base())
        self.assertEqual(p["states"][2]["ram"], st9.base())
        self.assertEqual(p["states"][1]["ram"], b5.ram_with([c["cell"] for c in cells]))
        marks = self.marks(p)
        self.assertEqual([v for _, v in marks], [st.MARK_FRAMES, st.MARK_END] + [st.mark_write(k)[2] for k in range(4)] + [st.MARK_FRAMES, st.MARK_END]
                         + [st.mark_write(k)[2] for k in range(4, 8)] + [st.MARK_FRAMES, st.MARK_END])
        self.assertEqual(p["write_list"], [(0xA03, c["flip"]) for c in cells] + [(0xA03, c["flip"]) for c in reversed(cells)])
        self.assertEqual([c["writes"] for c in cells], [[0, 7], [1, 6], [2, 5], [3, 4]], "turned back in the opposite order")
        self.assertEqual((p["writes"], st.n_writes(p["entries"])), (8, 8))
        # every set of readings is held to the RAM with the cells turned over that then stand so
        at = [i for i, _ in marks]
        want = [st9.base()] * 3 + [b5.ram_with([c["cell"] for c in cells[:k + 1]]) for k in range(4)] + [b5.ram_with([c["cell"] for c in cells])] * 2 \
            + [b5.ram_with([c["cell"] for c in cells[:3 - k]]) for k in range(4)] + [st9.base()]
        bounds = [0] + [i + 1 for i in at]
        got = [self.held(p, a, b) for a, b in zip(bounds, bounds[1:])]
        self.assertEqual(got, want)
        self.assertEqual(len(p["entries"]), 14 * (2 * 64 + 2 * 32 + 3) + 14)
        self.assertEqual(st4.places(cells), [(0xA03, 17, 0x5), (0xA03, 44, 0x00A00000)], "one place a word, with the bits of the run's cells and no other")

    def test_the_states_the_writes_and_the_marks_of_the_pass(self):
        p = plan(PASS)
        cells = p["cells"]
        self.assertEqual(p["states"][1]["ram"], b5.ram_with([0, 3]))
        self.assertEqual([v for _, v in self.marks(p)], [st.MARK_FRAMES, st.MARK_END, st.mark_write(0)[2], st.mark_write(1)[2], st.MARK_FRAMES, st.MARK_END,
                                                         st.mark_write(2)[2], st.mark_write(3)[2], st.MARK_FRAMES, st.MARK_END])
        self.assertEqual(p["write_list"], [(0xA03, 17 << 8), (0xA06, 17 << 8), (0xA06, 17 << 8), (0xA03, 17 << 8)])
        self.assertEqual(st4.places(cells), [(0xA03, 17, 1), (0xA06, 17, 1)])
        self.assertEqual(p["wblk"], st.write_block([0xA03, 0xA06], [(0xA03, 17, 1), (0xA06, 17, 1)], p["write_list"]))
        at = [i for i, _ in self.marks(p)]
        bounds = [0] + [i + 1 for i in at]
        got = [self.held(p, a, b) for a, b in zip(bounds, bounds[1:])]
        self.assertEqual(got, [st9.base()] * 3 + [b5.ram_with([0]), b5.ram_with([0, 3]), b5.ram_with([0, 3]), b5.ram_with([0, 3]), b5.ram_with([0])] + [st9.base()] * 2)
        self.assertEqual(p["records"], 2 + 10 + 3 * len(p["reads"]) + 5 * 4)
        self.assertEqual(p["result_words"], st.result_words(3, len(p["reads"]), len(p["log"]), 4))
        reg = st9.registers(DESIGN)
        self.assertEqual(sum(1 for k, a, v in p["entries"] if k == st.A_EXPECT and a == reg["WRITES"] and v == 0), 10, "no write by user logic and no shift, held at every set of readings")
        self.assertEqual(sum(1 for k, a, v in p["entries"] if k == st.A_WRITE and a == reg["SRL_DATA"]), 0)
        self.assertEqual([v for k, a, v in p["entries"] if k == st.A_EXPECT and a == reg["SRL_DATA"]], st9.srl_words(DESIGN) * 10, "the shift registers as loaded, held every time")

    def test_a_run_with_no_cell_and_lists_that_do_not_agree(self):
        for f in (st4.states, lambda cells: st4.accesses(DESIGN, cells)):
            with self.assertRaisesRegex(ValueError, "a run with no cell"):
                f([])
        real_list = st4.write_list
        st4.write_list = lambda cells: real_list(cells)[:-1]
        try:
            with self.assertRaisesRegex(ValueError, "the list of accesses has 4 writes and the write list 3"):
                plan(PASS)
        finally:
            st4.write_list = real_list
        real_max = st.RESULT_MAX_WORDS
        st.RESULT_MAX_WORDS = 31000                     # an area that holds what a run of the four has beside its reads, and not one read a state more
        try:
            with self.assertRaisesRegex(ValueError, "the result's area leaves no room for a read"):
                st4.shares(CENSUS, 2731, 8)
            self.assertEqual((st4.room(2731, 8), st4.room(1951, 4)), (0, (31000 - 64 - st.FIXED_BLOCK - 2 * 1951 - (2 + 10 + 20) * REC) // (3 * REC)))
            self.assertEqual(st4.room(1951, 4), 8)
            with self.assertRaisesRegex(ValueError, "a column of 30 frames needs 10 reads; a run's list holds 8"):
                plan(PASS)
        finally:
            st.RESULT_MAX_WORDS = real_max
        st.RESULT_MAX_WORDS = plan(FOUR)["result_words"] - 1
        try:
            with self.assertRaisesRegex(ValueError, "the result would have 37702 words; its area holds 37701"):
                plan(FOUR)
        finally:
            st.RESULT_MAX_WORDS = real_max


class TheSets(unittest.TestCase):
    def setUp(self) -> None:
        H9.prepared()

    def test_the_nine_sets_are_the_plans(self):
        design, census, ram_map, srl_map, found = real()
        self.assertEqual({n for n, m in s1a_run.STAGES.items() if "s4_4" in m}, set(J4.SETS))
        for name, layout in J4.SETS.items():
            with self.subTest(set=name):
                exp = json.loads(s1a_run.STAGES[name]["expected"].read_text())
                p = st4.plan(layout.KIND, layout.RUN, design, census, ram_map, srl_map, found)
                par = [int(w, 16) for w in exp["params"]]
                self.assertEqual((par[2], par[7], par[16], par[18], par[19], par[20]), (10, 3, len(p["reads"]), len(p["entries"]), p["may_write"], p["writes"]))
                self.assertEqual(par[s1a_run.P_COR1], 0, "the word for COR1 is filled in at run time")
                self.assertEqual([int(w, 16) for w in exp["list"]], s2_2_shares.list_words(p["reads"]))
                self.assertEqual([int(w, 16) for w in exp["acc"]], p["acc"])
                self.assertEqual([int(w, 16) for w in exp["wblk"]], p["wblk"])
                self.assertEqual((exp["records"], exp["result_words"]), (p["records"], p["result_words"]))
                self.assertEqual(exp["pl_design"]["card_name"], "s2a.bit")
                self.assertEqual(exp["console"][1], "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"]))
                self.assertIs(s1a_run.STAGES[name]["judge"], layout)
                self.assertEqual((s1a_run.STAGES[name]["s4"], s1a_run.STAGES[name]["s4_4"], s1a_run.STAGES[name]["fours"]), (layout.KIND, layout.RUN, st4.FOUND))
                self.assertLessEqual(p["result_words"], layout.HDR + layout.MAX_RECORDS * layout.REC)
                self.assertEqual((layout.STAGE, layout.REC, layout.HDR, layout.MAX_RECORDS),
                                 (10, 480, 80 + 2 * J4.LOG_ACCESSES[layout.KIND], (st.RESULT_MAX_WORDS - 80 - 2 * J4.LOG_ACCESSES[layout.KIND]) // 480))
                self.assertGreaterEqual(layout.MAX_RECORDS, p["records"])
                same = sorted(other for other, m in s1a_run.STAGES.items() if (m["judge"].HDR, m["judge"].REC) == (layout.HDR, layout.REC))
                self.assertEqual(same, ["s4_2a"] + [st4.set_name(PASS, k) for k in range(8)] if layout.KIND == PASS else ["s4_4b", "s4_4es"],
                                 "the eight runs of the pass have one layout, and `s4_2a` has it too (as many accesses); the four's is also that of the "
                                 "run on the second frame of S4.4e's round 2 (as many accesses): the run script takes a result for the run it made where "
                                 "several have its layout")
        self.assertIn("S4.4a, the pass, run 3 of 8: cell 8 at 0x00401220/62/31, cell 1 at 0x00401223/62/31 turned over by writes",
                      json.loads(s1a_run.STAGES["s4_4a3"]["expected"].read_text())["stage"])
        self.assertIn("the reads 0x00001500 to 0x00001ba9 of block type 0", json.loads(s1a_run.STAGES["s4_4a3"]["expected"].read_text())["stage"])
        self.assertEqual(json.loads(s1a_run.STAGES["s4_4b"]["expected"].read_text())["stage"],
                         "S4.4b, the four: cell 40 at 0x00401220/62/23, cell 44 at 0x00401220/62/21, cell 122 at 0x00401220/61/2, cell 126 at 0x00401220/61/0 "
                         "turned over by a write each, one after the other, and turned back in the opposite order")

    def test_what_the_run_script_gives_the_judge(self):
        for name in ("s4_4a0", "s4_4a7", "s4_4b"):
            kn = s1a_run.known_for(name)
            self.assertEqual(len(kn["frames_in_s2_2"]["frames"]), 3864, name)
            self.assertEqual(kn["frames_in_s2_2"]["from"], [f"evidence/s2_2_17A6_2026-11-22/run{k:02d}" for k in range(8)])
            self.assertEqual((kn["fours"], kn["ram_map"], kn["srl_map"]), (real()[4], real()[2], real()[3]))
            self.assertEqual((kn["cor1_in_s4_0"], sorted(kn["registers_under_s2a"])), ("0x00000000", ["COR0", "CTL0", "IDCODE", "STAT"]))
            self.assertNotIn("frames_of_s2_3_state_0", kn)
            exp = s1a_run.set_of(name)
            self.assertEqual((exp["params"][s1a_run.P_COR1], exp["cor1"]), ("00000000", {"word": "00000000", "from": "evidence/s4_0_17A6/run/verdict.json"}))
        self.assertNotIn("frames_in_s2_2", s1a_run.known_for("s4_3u0"))

    def test_the_judge_s_own_command(self):
        """`s4_4_judge.py <result.bin> pass|four <run>`: here with the made-up device's sets in the place of the board's."""
        import contextlib, io
        d = Path(scratch_dirs.mkdtemp(prefix="smj44_"))
        p, r, _ = clean(PASS, 1, AT_MOST)
        (d / "result.bin").write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
        (d / "odd.bin").write_bytes(b"\0" * 9)

        def run(*argv) -> tuple[int, str]:
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                rc = J4.main(["s4_4_judge.py", *argv])
            return rc, said.getvalue()
        for argv in ((), (str(d / "result.bin"), "pass"), (str(d / "result.bin"), "up", "1"), (str(d / "result.bin"), "pass", "8"), (str(d / "result.bin"), "four", "1"),
                     (str(d / "result.bin"), "pass", "x"), (str(d / "result.bin"), "pass", "\u00b2")):     # the last: a digit that is no number to int()
            rc, said = run(*argv)
            self.assertEqual((rc, said), (2, J4.__doc__ + "\n"), argv)
        self.assertEqual(run(str(d / "odd.bin"), "pass", "1"), (2, "the result is not a whole number of words\n"))
        rc, said = run(str(d / "none.bin"), "pass", "1")
        self.assertEqual((rc, said[:28]), (2, "the result cannot be read: ["))
        real_ = s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words
        try:                                                # a set that is not built, a stored run of S2.2 that is refused
            for raised in (FileNotFoundError("no such set"), ValueError("a stored run of S2.2 is no passing run")):
                def refuse(name, raised=raised):
                    raise raised
                s1a_run.known_for, s1a_run.set_of = refuse, real_[1]
                self.assertEqual(run(str(d / "result.bin"), "pass", "1"), (2, f"the run's set and what is known for it cannot be had: {raised}\n"))
                s1a_run.known_for, s1a_run.set_of = (lambda name: known(AT_MOST)), refuse
                self.assertEqual(run(str(d / "result.bin"), "pass", "1"), (2, f"the run's set and what is known for it cannot be had: {raised}\n"))
        finally:
            s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words = real_
        asked: list[str] = []
        s1a_run.known_for = lambda name: asked.append(name) or known(AT_MOST)
        s1a_run.set_of = lambda name: asked.append(name) or name
        s1a_run.planned_words = lambda name: planned(p, r)
        try:
            rc, said = run(str(d / "result.bin"), "pass", "1")
            self.assertEqual((rc, json.loads(said)["verdict"], json.loads(said)["run"]["run"], asked), (0, "PASS", 1, ["s4_4a1", "s4_4a1"]))
            rc, said = run(str(d / "result.bin"), "pass", "2")
            self.assertEqual((rc, json.loads(said)["verdict"], json.loads(said)["run"]["run"]), (1, "FAIL", 2), "the result of run 1, judged as run 2")
            self.assertIn("the list of reads is not the one the step has for this run", json.loads(said)["problems"])
        finally:
            s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words = real_


class TheFramesS22Stored(unittest.TestCase):
    """Every frame of block type 0, from the raw words of the stored runs of S2.2."""

    def copy_of(self, *runs: str) -> Path:
        root = Path(scratch_dirs.mkdtemp(prefix="sms22_"))
        for name in runs:
            shutil.copytree(st4.S2_2 / name, root / name)
        return root

    def test_every_frame_of_block_type_0_once(self):
        got = J4.stored_by_s2_2(st4.S2_2)
        block0 = s2_2_shares.layout(real()[1])["block0"]
        self.assertEqual(sorted(got["frames"]), sorted(block0))
        self.assertEqual({len(f) for f in got["frames"].values()}, {FRAME})
        ram_map = real()[2]
        cells = s4_judge.cell_at(ram_map)
        self.assertEqual({got["frames"][far][w] >> b & 1 for far, w, b in cells}, {0}, "the frame of the RAM all zero: every cell's place as the map has a cell that holds zero")
        # the frame S4.3 took for the address after the last of the RAM's column is the same frame
        import s4_3_judge
        self.assertEqual(s4_3_judge.stored_by_s2_2(st4.S2_2, 0x00401280)["words"], got["frames"][0x00401280])

    def test_what_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no stored run of S2.2 in"):
            J4.stored_by_s2_2(Path(scratch_dirs.mkdtemp(prefix="sms22_")))
        root = self.copy_of("run07")
        self.assertEqual(len(J4.stored_by_s2_2(root)["frames"]), sum(n for _, n in s2_2_shares.shares(real()[1])[7]))
        self.assertEqual(J4.stored_by_s2_2(root)["from"], [str(root / "run07")], "a directory outside the tree is named whole")
        (root / "run06").mkdir()                         # a directory with no list is no run
        self.assertEqual(len(J4.stored_by_s2_2(root)["from"]), 1)
        raw = bytearray((root / "run07" / "result.bin").read_bytes())
        rec = json.loads((root / "run07" / "run.json").read_text())

        def with_result(data: bytes, **over) -> None:
            (root / "run07" / "result.bin").write_bytes(data)
            (root / "run07" / "run.json").write_text(json.dumps(dict(rec, **over)))

        with_result(bytes(raw), verdict="FAIL")
        with self.assertRaisesRegex(ValueError, "is no passing run, or its result is not the board's"):
            J4.stored_by_s2_2(root)
        with_result(bytes(raw[:-4]) + bytes([raw[-4] ^ 1]) + bytes(raw[-3:]))
        with self.assertRaisesRegex(ValueError, "is no passing run, or its result is not the board's"):
            J4.stored_by_s2_2(root)
        with_result(bytes(raw) + b"\0", board_crc32=f"{zlib.crc32(bytes(raw) + bytes(1)) & 0xFFFFFFFF:08x}")
        with self.assertRaisesRegex(ValueError, "is no passing run, or its result is not the board's"):
            J4.stored_by_s2_2(root)
        with_result(b"\0" * 16, board_crc32=f"{zlib.crc32(bytes(16)) & 0xFFFFFFFF:08x}")
        with self.assertRaisesRegex(ValueError, "has no header"):
            J4.stored_by_s2_2(root)
        # a frame that is not the same in the first state and the last
        words = list(struct.unpack("<%dI" % (len(raw) // 4), bytes(raw)))
        hdr, n = words[7], words[3]
        last = max(i for i in range(n) if words[hdr + i * REC + 1] == 0 and words[hdr + i * REC + 2] == 0 and words[hdr + i * REC + 15] < 0x100)
        words[hdr + last * REC + DATA + FRAME + 5] ^= 1
        data = struct.pack("<%dI" % len(words), *words)
        with_result(data, board_crc32=f"{zlib.crc32(data) & 0xFFFFFFFF:08x}")
        with self.assertRaisesRegex(ValueError, r"does not have 0x[0-9a-f]{8} read the same in its first state and its last"):
            J4.stored_by_s2_2(root)
        # the same run twice
        with_result(bytes(raw))
        shutil.copytree(root / "run07", root / "run08")
        with self.assertRaisesRegex(ValueError, r"two stored runs of S2.2 read 0x[0-9a-f]{8}"):
            J4.stored_by_s2_2(root)

    def test_a_frame_read_in_one_state_only_is_refused(self):
        root = self.copy_of("run07")
        raw = (root / "run07" / "result.bin").read_bytes()
        rec = json.loads((root / "run07" / "run.json").read_text())
        words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
        hdr, n = words[7], words[3]
        reads = [i for i in range(n) if words[hdr + i * REC + 1] == 0 and words[hdr + i * REC + 2] == 0 and words[hdr + i * REC + 15] < 0x100]
        first = words[hdr + reads[0] * REC]
        for i in reads[1:]:
            if words[hdr + i * REC] == first:
                words[hdr + i * REC + 2] = 0xA01            # the later reads of that address have a code: not clean reads
        data = struct.pack("<%dI" % len(words), *words)
        (root / "run07" / "result.bin").write_bytes(data)
        (root / "run07" / "run.json").write_text(json.dumps(dict(rec, board_crc32=f"{zlib.crc32(data) & 0xFFFFFFFF:08x}")))
        with self.assertRaisesRegex(ValueError, f"does not have {first:#010x} read the same in its first state and its last"):
            J4.stored_by_s2_2(root)


class OnTheTwin(unittest.TestCase):
    def test_a_clean_run_of_the_pass(self):
        p, r, v = clean(PASS)
        self.assertEqual((r.status, v["verdict"], v["problems"]), (1, "PASS", []))
        run = v["run"]
        self.assertEqual((run["step"], run["kind"], run["run"], run["runs"], run["states"], run["went_through"]), ("S4.4a", PASS, 0, 1, ["before", "standing", "after"], True))
        self.assertEqual((run["cells"], run["cells_that_follow"], run["bit_5_as_said"]), ([0, 3], 2, True))
        self.assertEqual((run["frames_held_to_s2_2"], run["bits_not_as_s2_2_stored"], run["first_address_read"], run["last_address_read"]), (3 * 55, 0, "0x00000a00", "0x00400a82"))
        f = v["frames"]
        self.assertEqual((f["states_read"], f["frames_a_state"], f["held_to_s2_2"], f["differ"], f["frames_of_readings_of_writes_held_to_s2_2"], f["s2_2_from"]),
                         (3, 55, 165, [], 4 * 3 * 2, ["made up"]))
        self.assertEqual(f["turned_over"], [{"state": 1, "frame": "0x00000a03", "word": 17, "bit": 0, "cell": 0, "reads_otherwise_than_s2_2_stored": True},
                                            {"state": 1, "frame": "0x00000a06", "word": 17, "bit": 0, "cell": 3, "reads_otherwise_than_s2_2_stored": True}])
        self.assertEqual([(row["cell"], row["address"], row["address_after"], row["the_address_after_is_in_another_column"], row["writes"], row["follows"]) for row in v["table"]],
                         [(0, "0x00000a03/17/0", "0x00000a04", False, [0, 3], True), (3, "0x00000a06/17/0", "0x00000a80", True, [1, 2], True)])
        self.assertEqual(v["table"][0]["bit"], {"before_the_first_write": 0, "after_the_first_write": 1, "before_the_second_write": [1, 1], "after_the_second_write": 0})
        self.assertEqual(v["table"][0]["the_design_read"], {"before": 0, "between": [1] * 5, "after": 0})
        self.assertEqual(v["table"][1]["the_design_read"], {"before": 0, "between": [1] * 3, "after": 0})
        self.assertEqual(v["table"][1]["records"], {"first_write": [31, 32, 33, 34, 35], "second_write": [56, 57, 58, 59, 60]})
        self.assertEqual((v["pl"]["bits_turned_over_by_writes"], v["pl"]["readings_of_the_ram"], v["pl"]["counter_stood"]), (4, 10 * 64, 0))
        self.assertEqual(v["pl"]["ram_when_the_frames_of_each_state_are_read"], ["".join(f"{x:x}" for x in s["ram"]) for s in p["states"]])
        self.assertEqual([w["bits_in_which_c_is_not_b"] for w in v["writes"]], [1] * 4)
        self.assertEqual((v["init_edges"], v["init_edges_before_the_run"]), ([], "0x0"))

    def test_bit_5_in_the_pass_is_said_for_the_reads_of_the_frames_with_a_cell_standing_and_of_the_shift_registers(self):
        p, r, v = clean(PASS)
        n = len(p["reads"])                               # 20 reads a state; records: the reference, five registers, then the states
        ram_read = lambda state: record_of(v, state, 0xA03)[0]      # noqa: E731
        last_ram_read = lambda state: record_of(v, state, 0xA06)[0]  # noqa: E731
        srl = lambda state: sorted({record_of(v, state, far)[0] for far in st.frames_of(SRL_MAP)})   # noqa: E731
        self.assertEqual((ram_read(0), last_ram_read(0), srl(0)), (7, 8, [11, 12]))
        first, second = 6 + n, 6 + n + 5                  # the two writes of the second state
        third, fourth = 6 + n + 10 + n, 6 + n + 10 + n + 5
        want = (srl(0)                                            # before: the shift registers' frames, as loaded
                + [first + 3, second + 3]                         # reading C of each write of the second state: its cell stands
                + [ram_read(1), last_ram_read(1)] + srl(1)        # the reads with a cell standing
                + [third, third + 1, fourth, fourth + 1]          # readings A and B of each write back: the cell still stands
                + srl(2))
        self.assertEqual(v["bit_5"]["said_to_show_after_records"], sorted(want))
        self.assertEqual(v["bit_5"]["shown_after_records"], sorted(want))
        self.assertEqual((v["bit_5"]["as_said"], v["bit_5"]["nothing_said_of_records"], v["bit_5"]["shown_where_it_was_not_said"], v["bit_5"]["not_shown_where_it_was_said"],
                          v["bit_5"]["said_for_the_whole_run"]), (True, [], [], [], 14))

    def test_a_clean_run_of_the_four_and_bit_5_as_section_49_says(self):
        p, r, v = clean(FOUR)
        self.assertEqual((r.status, v["verdict"], v["problems"]), (1, "PASS", []))
        self.assertEqual((v["run"]["step"], v["run"]["cells"], v["run"]["cells_that_follow"], v["run"]["bit_5_as_said"], v["run"]["frames_held_to_s2_2"]),
                         ("S4.4b", [0, 28, 196, 224], 4, True, 3 * 13))
        self.assertEqual([row["the_design_read"]["between"] for row in v["table"]], [[1] * 9, [1] * 7, [1] * 5, [1] * 3])
        self.assertEqual([row["writes"] for row in v["table"]], [[0, 7], [1, 6], [2, 5], [3, 4]])
        n = len(p["reads"])                               # 5: three of the RAM's column, two of the shift registers'
        self.assertEqual(n, 5)
        srl = lambda state: sorted({record_of(v, state, far)[0] for far in st.frames_of(SRL_MAP)})   # noqa: E731
        w = lambda k: (6 + n + 5 * k) if k < 4 else (6 + n + 20 + n + 5 * (k - 4))                   # noqa: E731  the first record of write k
        want = srl(0)
        want += [w(0) + 3, w(1), w(1) + 1, w(1) + 3, w(2), w(2) + 1, w(2) + 3, w(3), w(3) + 1]       # one, two, three of the set standing: raised
        want += srl(1)                                    # all four standing: quiet after C of the fourth write and after the read of the frame; the shift registers' still
        want += [w(4) + 3, w(5), w(5) + 1, w(5) + 3, w(6), w(6) + 1, w(6) + 3, w(7), w(7) + 1]       # three, two, one standing: raised; A and B of the fifth write: quiet
        want += srl(2)
        self.assertEqual(v["bit_5"]["said_to_show_after_records"], sorted(want))
        self.assertEqual(v["bit_5"]["shown_after_records"], sorted(want))
        quiet = [w(3) + 3, record_of(v, 1, 0xA03)[0], w(4), w(4) + 1, w(7) + 3]
        self.assertEqual(set(quiet) & set(want), set(), "all four standing, and none: quiet")
        self.assertEqual((v["bit_5"]["as_said"], v["bit_5"]["nothing_said_of_records"], len(want)), (True, [], 24))
        self.assertEqual(v["frames"]["turned_over"], [{"state": 1, "frame": "0x00000a03", "word": wd, "bit": b, "cell": c, "reads_otherwise_than_s2_2_stored": True}
                                                      for wd, b, c in ((17, 0, 0), (17, 2, 28), (44, 21, 196), (44, 23, 224))])

    def test_bit_5_not_as_said_is_a_passing_run_and_said(self):
        # the twin with no set said quiet: four standing raise the bit like any other bit standing changed
        p, r = twin(FOUR, quiet4=None)
        v = judged(FOUR, 0, p, r)
        self.assertEqual((v["verdict"], v["problems"], v["bit_5"]["as_said"], v["run"]["bit_5_as_said"]), ("PASS", [], False, False))
        n = 5
        w = lambda k: (6 + n + 5 * k) if k < 4 else (6 + n + 20 + n + 5 * (k - 4))                   # noqa: E731
        self.assertEqual(v["bit_5"]["shown_where_it_was_not_said"], [w(3) + 3, 6 + n + 20 + 1, w(4), w(4) + 1])
        self.assertEqual(v["bit_5"]["not_shown_where_it_was_said"], [])
        # the twin with no model of the bit at all
        p, r = twin(PASS, bit5=False)
        v = judged(PASS, 0, p, r)
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"], len(v["bit_5"]["not_shown_where_it_was_said"]), v["bit_5"]["shown_after_records"]), ("PASS", False, 14, []))
        # shown once where it was not said; and a bit that does not clear
        _, _, v = faulty(PASS, "wbit5@4")
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"], len(v["bit_5"]["shown_where_it_was_not_said"])), ("PASS", False, 1))
        _, _, v = faulty(PASS, "bit5stays")
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"]), ("PASS", False))
        self.assertTrue(v["bit_5"]["still_set_after_clearing"])

    def test_bit_5_by_the_second_frame_of_a_reading_of_a_write(self):
        """A reading of a write delivers two frames, and the bit follows either. No run of the step has a second frame
        that raises it where the first does not; here the map of the shift registers is made up to have places in the
        frame after the first one written, so that readings A and B of the first write are said too."""
        srl = [(a, k, 0xA04 if k == 0 else far, w, b, i) for a, k, far, w, b, i in H.srl_cells()]
        p = plan(PASS)
        r = T.Run("x", entries=p["entries"], wblk=p["wblk"], reads=p["reads"], cells=CELLS, srl_cells=srl, bit5=True, quiet4=QUIET4)
        whole = T9.Run(states=st9.code_run()[:1], reads=WHOLE, cells=CELLS, srl_cells=srl)
        frames = {int(far, 16): words for far, words in s4_judge.frames_of_state_0(whole.words).items()}
        v = judged(PASS, 0, p, r, known(srl_map=H.as_stored(srl), frames_in_s2_2={"frames": frames, "from": ["made up"]}))
        self.assertEqual((v["verdict"], v["problems"], v["bit_5"]["as_said"]), ("PASS", [], True))
        first = v["table"][0]["records"]["first_write"]
        self.assertLessEqual({first[0], first[1], first[3]}, set(v["bit_5"]["said_to_show_after_records"]), "readings A, B and C of the first write")
        self.assertNotIn(first[0], clean(PASS)[2]["bit_5"]["said_to_show_after_records"])

    def test_nothing_is_said_of_a_frame_four_places_from_every_quiet_pattern(self):
        """A run of the step never has such a frame; the judge of a result that claims one says of which records
        nothing is said, and bit 5 is then not as said."""
        far = copy.deepcopy(FOUND)
        far["C_remainders"]["the_cells_of_the_ram"]["every_four_as_places"] = [SETS[1]]     # the four cells turned over are then no set of the file
        p, r, _ = clean(FOUR)
        v = judged(FOUR, 0, p, r, known(fours=far))
        self.assertTrue(has(v, "the write block is not the one the step has"), "another set of four is another plan")
        self.assertEqual((v["bit_5"]["as_said"], len(v["bit_5"]["nothing_said_of_records"]) > 0), (False, True))
        n = 5
        w3 = 6 + n + 15
        self.assertIn(w3 + 3, v["bit_5"]["nothing_said_of_records"], "reading C of the fourth write: four places from none standing, and no set")
        self.assertNotIn(w3 + 3, v["bit_5"]["said_to_show_after_records"])
        self.assertNotIn(w3 + 3, v["bit_5"]["shown_after_records"], "the twin has the four as a set, and is quiet")
        words = list(r.words)                           # the same result with the bit shown after that record, and cleared
        at = r.hb + (w3 + 3) * REC
        words[at + 10] = words[at + T.FARBLK + 7]
        words[at + T.FARBLK + 7] |= 0x20
        v = judged(FOUR, 0, p, r, known(fours=far), words=words)
        self.assertIn(w3 + 3, v["bit_5"]["shown_after_records"])
        self.assertEqual((v["bit_5"]["as_said"], v["bit_5"]["shown_where_it_was_not_said"]), (False, []), "shown where nothing was said is not shown where it was not said")

    def test_a_write_that_changes_something_else_of_a_frame_read(self):
        # another bit of the frame written, of the frame after it, of the frame two after it — the last shows in no reading of a write
        for fault, text in (("wother@1", "reading C differs from reading B in 2 bit(s)"), ("wnext@1", "reading C differs from reading B in 2 bit(s)"),
                            ("wfar@1", "state 1: the frame 0x00000a05 is not the frame S2.2 stored for it: 1 bit(s) differ")):
            with self.subTest(fault=fault):
                _, r, v = faulty(PASS, fault)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(has(v, text), v["problems"][:6])
        _, r, v = faulty(PASS, "wnext@1")              # reading C is the reading in which the write stops, and the reading that shows it
        self.assertEqual(r.status, 0xB42)
        self.assertTrue(has(v, "write 0: reading C of 0x00000a04 (record 29) is not the frame S2.2 stored for it, with the cells that stand turned over after the write "
                               "read the other way: 1 bit(s) differ"), v["problems"][:6])
        _, r, v = faulty(PASS, "wfar@1")
        self.assertEqual(r.status, 1, "the prober sees nothing of it")
        self.assertTrue(has(v, "state 2: the frame 0x00000a05 is not the frame S2.2 stored for it: 1 bit(s) differ"), "and it stays")
        self.assertEqual((v["frames"]["bits_that_differ"], v["run"]["bits_not_as_s2_2_stored"]), (2, 2))
        self.assertEqual(v["frames"]["differ"][0], {"state": 1, "frame": "0x00000a05", "bits": 1, "listed": [{"word": 3, "bit": 16}]})
        # the write at the edge: the frame two after 0xa06 is the second of the column after — read by the pass, by no run of S4.3
        _, r, v = faulty(PASS, "wfar@2")
        self.assertEqual(r.status, 1)
        self.assertTrue(has(v, "state 1: the frame 0x00000a81 is not the frame S2.2 stored for it: 1 bit(s) differ"), v["problems"][:6])
        self.assertFalse(has(v, "reading"), "no reading of a write shows it")
        # the second frame of the data written where the device's register names it: the frame that stood there, as read — nothing to see
        for fault in ("wpad@1", "wpad@2"):
            _, r, v = faulty(PASS, fault)
            self.assertEqual((v["verdict"], v["run"]["cells_that_follow"]), ("PASS", 2), "whether the second frame is written at all is not shown")

    def test_the_second_frame_gone_astray(self):
        """The fault writes the second frame of a write, as read, over the frame one below the one written. On a device
        whose frames are all alike nothing shows; where the frame after the one written holds something, the frame
        below is then not the frame S2.2 stored."""
        for fault in ("wstray@1", "wstray@2"):
            self.assertEqual(faulty(PASS, fault)[2]["verdict"], "PASS", "zeros over a frame that held zeros")
        held = {0xA04: [0] * 5 + [0x00000100] + [0] * (FRAME - 6)}       # a bit that is no cell
        kn = known(frames_in_s2_2={"frames": {**stored_frames(), **held}, "from": ["made up"]})
        p, r = twin(PASS, frames=held)
        self.assertEqual(judged(PASS, 0, p, r, kn)["verdict"], "PASS", "the device with that bit, and S2.2's frames with it")
        p, r = twin(PASS, fault="wstray@1", frames=held)
        v = judged(PASS, 0, p, r, kn)
        self.assertEqual((v["verdict"], r.status), ("FAIL", 1))
        self.assertEqual(v["problems"], [f"state {s}: the frame 0x00000a02 is not the frame S2.2 stored for it: 1 bit(s) differ" for s in (1, 2)])
        # at the edge the second frame is the first of the column after: with something in it, it goes over the frame below the last of the RAM's
        held = {0xA80: [0] * 5 + [0x00000100] + [0] * (FRAME - 6)}
        kn = known(frames_in_s2_2={"frames": {**stored_frames(), **held}, "from": ["made up"]})
        p, r = twin(PASS, fault="wstray@2", frames=held)
        v = judged(PASS, 0, p, r, kn)
        self.assertEqual((v["verdict"], r.status), ("FAIL", 1))
        self.assertEqual(v["problems"], [f"state {s}: the frame 0x00000a05 is not the frame S2.2 stored for it: 1 bit(s) differ" for s in (1, 2)])

    def test_a_write_that_does_not_take_or_is_not_followed(self):
        _, r, v = faulty(FOUR, "wignored@3")
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(r.status, 0xB42)
        self.assertTrue(has(v, "the run did not complete: status 0xb42"))
        self.assertEqual((v["run"]["cells_that_follow"], v["run"]["went_through"]), (0, False), "no cell was turned back")
        self.assertFalse(has(v, "frames were read cleanly in"), "what is said of a run that went through is not said of one that stopped")
        _, r, v = faulty(FOUR, "wdeaf@2")                # the frame holds the bit, the cell is as it was: the design's reading is held by the prober
        self.assertEqual((v["verdict"], r.status & 0xF00), ("FAIL", 0xA00))
        self.assertEqual(v["run"]["cells_that_follow"], 0)
        _, r, v = faulty(PASS, "wram@2")                 # another cell of the RAM changes with the write
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "seen from cell 3, the last a write turned over: neither its address nor its memory"), v["problems"][:6])
        _, r, v = faulty(PASS, "wreset@2")
        self.assertTrue(has(v, "the design began again, or its clock is not the one it had — after 2 write(s) of a bit"), v["problems"][:6])
        _, r, v = faulty(PASS, "winit@2")
        self.assertTrue(has(v, "an edge of INIT is recorded in INT_STS"), v["problems"][:6])
        self.assertTrue(has(v, "after 2 write(s)"))
        _, r, v = faulty(PASS, "wctl0@2")
        self.assertEqual(v["verdict"], "FAIL")
        _, r, v = faulty(PASS, "wcount@2")
        self.assertEqual(v["verdict"], "FAIL")
        _, r, v = faulty(PASS, "wsrl@2")
        self.assertEqual(v["verdict"], "FAIL")
        _, r, v = faulty(PASS, "flip2@40")
        self.assertEqual(v["verdict"], "FAIL")

    def test_the_runs_of_the_pass_where_fewer_reads_are_said(self):
        for k, frames in ((0, 17), (1, 30), (2, 8)):
            with self.subTest(run=k):
                p, r, v = clean(PASS, k, AT_MOST)
                self.assertEqual((v["verdict"], v["problems"], v["run"]["run"], v["run"]["runs"], v["run"]["cells_that_follow"], v["run"]["bit_5_as_said"],
                                  v["frames"]["frames_a_state"], v["run"]["frames_held_to_s2_2"]), ("PASS", [], k, 3, 2, True, frames, 3 * frames))
        # a share that reads neither the RAM's column nor the shift registers': bit 5 is said for the readings of the writes alone
        _, _, v = clean(PASS, 1, AT_MOST)
        n = 10
        self.assertEqual(v["bit_5"]["said_to_show_after_records"], [6 + n + 3, 6 + n + 8, 6 + 2 * n + 10, 6 + 2 * n + 11, 6 + 2 * n + 15, 6 + 2 * n + 16])
        self.assertEqual(v["frames"]["turned_over"], [])
        # the run is held to the plan of its own number, and to what is said of the reads
        p, r, _ = clean(PASS, 1, AT_MOST)
        self.assertTrue(has(judged(PASS, 2, p, r, known(AT_MOST)), "the list of reads is not the one the step has for this run"))
        self.assertTrue(has(judged(PASS, 1, p, r, known()), "the plan of the step cannot be made from what was given: ValueError: the pass has 1 runs"))
        self.assertTrue(has(judged(PASS, 1, p, r, known(0)), "is no number of reads a state may have"))


class NotTheStepsOwn(unittest.TestCase):
    """A run that is a run of the stage and not this run of this step."""

    def test_a_run_of_the_other_part_or_of_another_step(self):
        p, r, _ = clean(PASS)
        v = judged(FOUR, 0, p, r)
        self.assertEqual(v["verdict"], "FAIL")
        for text in ("the list of reads is not the one the step has for this run", "the list of accesses is not the one the step has for this part",
                     "the write block is not the one the step has for this part", "the run makes 4 write(s); the step makes 8"):
            self.assertTrue(has(v, text), text)
        p3, r3, _ = H3.clean(st.UP, 0)                   # a run of S4.3, which turns 32 cells over one after the other
        v = J4.judge_run(r3.words, known(), H3.planned(p3, r3), PASS, 0)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the run makes 64 write(s); the step makes 4"))
        self.assertFalse(has(v, "write 0 is at"), "the first write of that run of S4.3 is the first of the pass: the same cell")
        self.assertTrue(has(v, "write 1 is at 0x00000a03 and turns over {'word': 17, 'bit': 0}; the step has no such write there"), v["problems"][:8])
        self.assertTrue(has(v, "state 1: by the bits the writes turned over, the RAM holds 0x0 at address 0 when its frames are read; the step's state has 0x1 there"),
                        [x for x in v["problems"] if "by the bits" in x])
        self.assertEqual([row["follows"] for row in v["table"]], [False, False], "a write that is not the step's is said, and its cell does not follow")

    def test_a_run_that_may_write_more_or_shifts(self):
        p, r, _ = clean(PASS)
        reg = st9.registers(DESIGN)
        more = p["may_write"] | 1 << reg["SCRATCH"] - int(DESIGN["base"], 16)
        self.assertNotEqual(more, p["may_write"])
        p2, r2 = twin(PASS, w19=more)                    # the same lists, and a word that lets the run write a register more
        v = judged(PASS, 0, p2, r2)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["problems"], [f"the run's word of what it may write is {more:#010x}; the step writes {p['may_write']:#010x}"])
        # a list that shifts once: the design counts it, and no run of the step writes that register
        entries = list(p["entries"])
        at = next(i for i, e in enumerate(entries) if e[0] == st.A_MARK)
        entries[at - 1] = (st.A_WRITE, reg["SRL_DATA"], 0)       # in the place of a reading of the counter
        r2 = T.Run("x", entries=entries, wblk=p["wblk"], reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=True, quiet4=QUIET4)
        v = J4.judge_run(r2.words, known(), list(r2.params) + s2_2_shares.list_words(p["reads"]) + st9.acc_words(entries, DESIGN) + p["wblk"], PASS, 0)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this part"))
        self.assertTrue(has(v, f"a write to {reg['SRL_DATA']:#010x}, which no run of this step makes"), v["problems"][:8])
        self.assertTrue(has(v, "the design counted 0 write(s) and 1 shift(s); a run of S4.4a or S4.4b makes neither") or r2.status != 1, v["problems"][:8])

    def test_a_map_that_has_the_first_cell_elsewhere(self):
        """The run as the step makes it, judged with a map in which the cells of the first cell's word lie one bit on:
        by that map the step's first cell is at another place, and the write the run made there is not the step's.
        It is said, and the cell does not follow — whatever the design read."""
        p, r, _ = clean(PASS)
        c0 = p["cells"][0]
        moved = H.as_stored([(a, k, far, w, (b + 1) % 32 if (far, w) == (c0["address"], c0["word"]) else b, i) for a, k, far, w, b, i in CELLS])
        v = judged(PASS, 0, p, r, known(ram_map=moved))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the write block is not the one the step has for this part"))
        for entry in (0, 3):
            self.assertTrue(has(v, f"write {entry} is at 0x00000a03 and turns over {{'word': 17, 'bit': 0}}; the step has no such write there"), v["problems"][:8])
        self.assertEqual(([row["follows"] for row in v["table"]], v["run"]["cells_that_follow"]), ([False, True], 1))

    def test_a_write_list_that_turns_over_a_bit_that_is_no_cell(self):
        p = plan(PASS)
        flips = [(0xA03, 3 << 8 | 5), (0xA06, 17 << 8), (0xA06, 17 << 8), (0xA03, 3 << 8 | 5)]
        block = st.write_block([0xA03, 0xA06], [(0xA03, 3, 1 << 5), (0xA06, 17, 1)], flips)
        r = T.Run("x", entries=p["entries"], wblk=block, reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=True, quiet4=QUIET4)
        v = J4.judge_run(r.words, known(), list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + block, PASS, 0)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the write block is not the one the step has for this part"))
        self.assertTrue(has(v, "entry 0 of the write list turns over word 3 bit 5 of 0x00000a03, which S2.3's map has as no cell of the RAM: a run of S4.4a or S4.4b turns over "
                               "a cell at every write"), v["problems"][:8])
        self.assertEqual(v["pl"]["bits_turned_over_by_writes"], 0)

    def test_what_is_known_is_missing_or_damaged(self):
        p, r, _ = clean(PASS)
        for gone in ("census", "ram_map", "srl_map", "fours", "registers"):
            with self.subTest(gone=gone):
                v = judged(PASS, 0, p, r, {k: x for k, x in known().items() if k != gone})
                self.assertIn(v["verdict"], ("FAIL", "INVALID"))
                if v["verdict"] == "FAIL":
                    self.assertTrue(has(v, "were not given: the run cannot be held to the step's plan") or has(v, "the plan of the step cannot be made"), v["problems"][:4])
        # a map of the RAM that lacks a cell which is none of the run's: the plan can be made, the places cannot be had —
        # said once, and no frame is then said to differ for want of them
        fewer = {"entries": [e for e in RAM_MAP["entries"] if e["cell"] != 200]}
        v = judged(PASS, 0, p, r, known(ram_map=fewer))
        self.assertEqual((v["verdict"], v["problems"]),
                         ("FAIL", ["the maps S2.3 and S2.4 stored cannot be read by place: ValueError: the map does not have the 256 cells of the RAM, each once"]))
        self.assertEqual((v["frames"]["held_to_s2_2"], v["frames"]["frames_of_readings_of_writes_held_to_s2_2"], v["bit_5"]["as_said"]), (0, 0, False))
        v = judged(PASS, 0, p, r, known(frames_in_s2_2=None))
        self.assertTrue(has(v, "the frames the stored runs of S2.2 have were not given"))
        self.assertEqual(v["frames"]["held_to_s2_2"], 0)
        for odd in ({}, {"frames": []}, {"frames": {}}, [], "x"):
            self.assertTrue(has(judged(PASS, 0, p, r, known(frames_in_s2_2=odd)), "the frames the stored runs of S2.2 have were not given"), odd)
        v = judged(PASS, 0, p, r, known(registers_under_s2a=None))
        self.assertTrue(has(v, "what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given"))
        v = judged(PASS, 0, p, r, known(cor1_in_s4_0=None))
        self.assertTrue(has(v, "what COR1 read in S4.0 was not given"))
        v = judged(PASS, 0, p, r, known(cor1_in_s4_0="0xf0000100"))
        self.assertTrue(has(v, "has RBCRC_EN set"))
        v = judged(PASS, 0, p, r, known(cor1_in_s4_0="0xf0000001"))
        self.assertEqual(v["problems"], ["the COR1 word the run was given is f0000000; S4.0 read 0xf0000001", "COR1 reads 0xf0000000; S4.0 read 0xf0000001"])
        v = judged(PASS, 0, p, r, known(registers_under_s2a=dict(H.UNDER, CTL0="0x00000001")))
        self.assertTrue(has(v, "CTL0 reads 0x00000501; under this design S3.0 read 0x00000001"))
        self.assertTrue(has(v, "the CTL0 word the run was given is"))
        v = judged(PASS, 0, p, r, known(registers_under_s2a=dict(H.UNDER, IDCODE="0x13722094")))
        self.assertTrue(has(v, "the IDCODE word the run was given is"))
        for nothing in (True, None, [], "x"):
            self.assertIn(J4.judge_run(r.words, nothing, planned(p, r), PASS, 0)["verdict"], ("FAIL", "INVALID"))
        v = judged(PASS, 0, p, r, known(fours={"C_remainders": {}}))
        self.assertTrue(has(v, "what is said of bit 5 cannot be worked out from the sets of four"), v["problems"][:4])
        self.assertFalse(v["bit_5"]["as_said"])
        v = judged(FOUR, 0, *clean(FOUR)[:2], known(fours={"C_remainders": {}}))
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError: the file of the sets does not have them"))
        bad_map = {"entries": RAM_MAP["entries"][:-1]}
        v = judged(PASS, 0, p, r, known(ram_map=bad_map))
        self.assertTrue(has(v, "the maps S2.3 and S2.4 stored cannot be read by place"), v["problems"][:4])

    def test_the_frames_s2_2_stored_are_not_those_of_the_run(self):
        p, r, _ = clean(PASS)
        frames = dict(stored_frames())
        frames[0x400A80] = [x ^ (1 if i == 7 else 0) for i, x in enumerate(frames[0x400A80])]
        v = judged(PASS, 0, p, r, known(frames_in_s2_2={"frames": frames, "from": ["made up"]}))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual([x for x in v["problems"]], [f"state {s}: the frame 0x00400a80 is not the frame S2.2 stored for it: 1 bit(s) differ" for s in range(3)])
        self.assertEqual((v["frames"]["bits_that_differ"], v["frames"]["held_to_s2_2"]), (3, 165))
        del frames[0x400A80]
        v = judged(PASS, 0, p, r, known(frames_in_s2_2={"frames": frames, "from": ["made up"]}))
        self.assertTrue(has(v, "state 0: the stored runs of S2.2 have no frame of 0x00400a80, and its reading cannot be held to one"))
        self.assertEqual(v["frames"]["held_to_s2_2"], 162)
        frames = dict(stored_frames())
        frames[0xA03] = frames[0xA03][:-1]               # a frame of 100 words is none
        v = judged(PASS, 0, p, r, known(frames_in_s2_2={"frames": frames, "from": ["made up"]}))
        self.assertTrue(has(v, "state 1: the stored runs of S2.2 have no frame of 0x00000a03"))
        self.assertTrue(has(v, "write 0: the stored runs of S2.2 have no frame of 0x00000a03, and reading A cannot be held to one"))
        # the frame of a cell's place as S2.2 stored it, with the cell set: the run's frame, with the cell turned over, is then the other way
        frames = dict(stored_frames())
        frames[0xA06] = [x ^ (1 if i == 17 else 0) for i, x in enumerate(frames[0xA06])]
        v = judged(PASS, 0, p, r, known(frames_in_s2_2={"frames": frames, "from": ["made up"]}))
        self.assertTrue(has(v, "state 1: the frame 0x00000a06 is not the frame S2.2 stored for it, with the cells that stand turned over read the other way: 1 bit(s) differ"))
        self.assertTrue(has(v, "write 1: reading C of 0x00000a06 (record 34) is not the frame S2.2 stored for it, with the cells that stand turned over after the write read the other way"))
        self.assertTrue(has(v, "write 2: reading A of 0x00000a06 (record 56) is not the frame S2.2 stored for it, with the cells that stand turned over before the write read the other way"))


class Tampered(unittest.TestCase):
    """A result that passed, with something changed."""

    def test_a_frame_of_a_read_of_the_list_in_each_state(self):
        _, r, v0 = clean(PASS)
        for state in range(3):
            for far in (0xA00, 0xA80, 0xB9D, 0x400A82):
                with self.subTest(state=state, far=far):
                    i, j = record_of(v0, state, far)

                    def change(words, r, i=i, j=j):
                        words[frame_at(r, i, j, 50)] ^= 0x100
                    v = tampered(PASS, change)
                    self.assertEqual(v["verdict"], "FAIL")
                    self.assertTrue(has(v, f"state {state}: the frame {far:#010x} is not the frame S2.2 stored for it: 1 bit(s) differ"), v["problems"][:4])

    def test_the_place_of_a_cell_in_a_state(self):
        _, r, v0 = clean(PASS)
        i, j = record_of(v0, 1, 0xA03)

        def back(words, r):
            words[frame_at(r, i, j, 17)] ^= 1            # the cell reads as loaded where it stands turned over
        v = tampered(PASS, back)
        self.assertTrue(has(v, "state 1: the frame 0x00000a03 is not the frame S2.2 stored for it, with the cells that stand turned over read the other way: 1 bit(s) differ"))
        self.assertEqual(v["frames"]["turned_over"][0]["reads_otherwise_than_s2_2_stored"], False)
        i0, j0 = record_of(v0, 2, 0xA06)

        def stays(words, r):
            words[frame_at(r, i0, j0, 17)] ^= 1          # a cell that still reads turned over after it was turned back
        v = tampered(PASS, stays)
        self.assertTrue(has(v, "state 2: the frame 0x00000a06 is not the frame S2.2 stored for it: 1 bit(s) differ"))

    def test_a_reading_of_a_write(self):
        _, r, v0 = clean(PASS)
        first = v0["table"][0]["records"]["first_write"]
        edge = v0["table"][1]["records"]["first_write"]
        for rec, j, name, far, when in ((first[0], 1, "A", 0xA04, "before"), (first[1], 1, "B", 0xA04, "before"), (edge[3], 1, "C", 0xA80, "after"),
                                        (edge[0], 0, "A", 0xA06, "before")):
            with self.subTest(reading=name, far=far):
                def change(words, r, rec=rec, j=j):
                    words[frame_at(r, rec, j, 60)] ^= 4
                v = tampered(PASS, change)
                self.assertEqual(v["verdict"], "FAIL")
                write = 0 if rec in first else 1
                self.assertTrue(has(v, f"write {write}: reading {name} of {far:#010x} (record {rec}) is not the frame S2.2 stored for it, with the cells that stand turned "
                                       f"over {when} the write read the other way: 1 bit(s) differ"), v["problems"][:6])

    def test_the_bit_at_the_place_before_a_write(self):
        _, r, v0 = clean(FOUR)
        rows = v0["table"]
        b = rows[1]["records"]["first_write"][1]

        def change(words, r):
            for rec in (rows[1]["records"]["first_write"][0], b):
                words[frame_at(r, rec, 0, 17)] ^= 4      # cell 28 reads one in readings A and B, before its own first write
        v = tampered(FOUR, change)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "write 1: the bit at the place reads 1 before it; by the writes before it and S2.3's map it is 0"), v["problems"][:6])
        self.assertTrue(has(v, "A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE"), "the stage's judge: the stream is not reading B with the flip")
        self.assertTrue(has(v, "write 1: reading B of 0x00000a03 (record 17) is not the frame S2.2 stored for it, with the cells that stand turned over before the write"))
        self.assertEqual(v["table"][1]["follows"], False)

    def test_a_reading_of_the_ram_in_the_log(self):
        p, r, v0 = clean(FOUR)
        reg = st9.registers(DESIGN)
        log = [(r.words[64 + 16 + 2 * k], r.words[64 + 16 + 2 * k + 1]) for k in range(len(p["log"]))]
        ones = [k for k, (word, value) in enumerate(log) if word & ~3 == reg["RAM_DATA"] and not word & 1 and value]
        self.assertEqual(len(ones), 9 + 7 + 5 + 3, "every reading of a cell standing turned over: two of memory 0, two of memory 3")
        self.assertEqual(log[ones[0]][1], 1)

        def change(words, r):
            words[64 + 16 + 2 * ones[0] + 1] = 0
        v = tampered(FOUR, change)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the RAM reads 0x0 at address 0; by the 1 write(s) of a bit before it, it holds 0x1 — seen from cell 0, the last a write turned over: the cell itself"),
                        v["problems"][:6])
        self.assertTrue(has(v, "access(es) to the design after the point where the list ends or the run must have ended"),
                        "the stage's judge: by the list the run ended at that reading, and what follows it is not walked")

    def loose(self) -> tuple[dict, T.Run, list[int]]:
        """The four made with a list that reads the RAM where the step's holds it to a value: nothing of the design's
        readings is then held by the prober or by the stage's judge, and what the table says of them is the step's own."""
        def make():
            p = plan(FOUR)
            reg = st9.registers(DESIGN)
            entries = [(st.A_READ, a, 0) if (k, a) == (st.A_EXPECT, reg["RAM_DATA"]) else (k, a, v) for k, a, v in p["entries"]]
            r = T.Run("x", entries=entries, wblk=p["wblk"], reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=True, quiet4=QUIET4)
            return p, r, list(r.params) + s2_2_shares.list_words(p["reads"]) + st9.acc_words(entries, DESIGN) + p["wblk"]
        return once("the four, read and not held", make)

    def test_what_makes_a_cell_follow_the_design_s_readings(self):
        """Each condition by itself: the design's reading of the cell before its first write, between its writes,
        after its second."""
        p, r, words_planned = self.loose()
        v0 = J4.judge_run(r.words, known(), words_planned, FOUR, 0)
        self.assertEqual((v0["problems"], [row["follows"] for row in v0["table"]], v0["run"]["went_through"]),
                         (["the list of accesses is not the one the step has for this part"], [True] * 4, True))
        reg = st9.registers(DESIGN)
        log = [(r.words[64 + 16 + 2 * k], r.words[64 + 16 + 2 * k + 1]) for k in range(len(p["log"]))]
        addr = None
        at_28: list[int] = []                             # every reading of the RAM at address 28: cell 28 is memory 0 there
        for k, (word, value) in enumerate(log):
            if word & ~3 == reg["RAM_ADDR"] and word & 1:
                addr = value
            elif word & ~3 == reg["RAM_DATA"] and not word & 1 and addr == 28:
                at_28.append(k)
        self.assertEqual([log[k][1] for k in at_28], [0] * 4 + [1] * 7 + [0] * 3, "four sets of readings before its first write, seven between, three after its second")
        for k, what in ((3, "before"), (4, "between"), (10, "between"), (11, "after")):
            words = list(r.words)
            words[64 + 16 + 2 * at_28[k] + 1] ^= 1
            v = J4.judge_run(words, known(), words_planned, FOUR, 0)
            self.assertEqual(([row["follows"] for row in v["table"]], v["run"]["went_through"]), ([True, False, True, True], True), (what, k))
            self.assertTrue(has(v, "3 of the run's 4 cells follow; the first that does not is cell 28 (0x00000a03/17/2)"), what)
            self.assertTrue(has(v, f"PL access {at_28[k]}: the RAM reads"), what)
        for k, what in ((0, "long before the first write"), (2, "not the last before it"), (12, "after the first reading after the second write")):
            words = list(r.words)
            words[64 + 16 + 2 * at_28[k] + 1] ^= 1
            v = J4.judge_run(words, known(), words_planned, FOUR, 0)
            self.assertEqual([row["follows"] for row in v["table"]], [True] * 4, what)
            self.assertTrue(has(v, f"PL access {at_28[k]}: the RAM reads"), "said all the same: " + what)

    def test_what_makes_a_cell_follow_the_bit_before_each_of_its_writes(self):
        """A write made into another, whole by every word of it: readings A and B with the bit the other way, the
        stream that was sent, and reading C. The stage's judge has nothing against such a write; the step's says the
        bit before it is not what the writes before it leave, and the cell does not follow."""
        p, r, v0 = clean(FOUR)
        row = v0["table"][1]                              # cell 28, at word 17 bit 2
        for which, when, reads in (("first_write", "before the first write", 1), ("second_write", "before the second write", 0)):
            a, b, sent, c = row["records"][which][:4]
            stream = r.raw(sent)[DATA:DATA + 3 * FRAME]
            was = r.rec(c)["frames"][0]
            at = [i for i in range(len(stream) - FRAME + 1) if stream[i:i + FRAME] == was]
            self.assertEqual(len(at), 1, "the frame written lies once in the stream, as reading C has it")
            words = list(r.words)
            for rec in (a, b, c):
                words[frame_at(r, rec, 0, 17)] ^= 4
            words[r.hb + sent * REC + DATA + at[0] + 17] ^= 4
            v = judged(FOUR, 0, p, r, words=words)
            self.assertTrue(has(v, f"write {row['writes'][which == 'second_write']}: the bit at the place reads {reads} before it; by the writes before it and S2.3's map it is "
                                   f"{1 - reads}"), (when, v["problems"][:6]))
            self.assertEqual(([x["follows"] for x in v["table"]], len(v["writes"]), all(w.get("whole") for w in v["writes"])), ([True, False, True, True], 8, True), when)
            self.assertFalse(has(v, "STREAM"), when)

    def test_a_record_of_a_write_that_says_it_read_no_frame(self):
        """No prober writes one. Reading A or reading B: the stage's judge has said what the record is, and no cell
        follows. Reading C: the stage's judge itself (host/s4_judge.py, not changed here) raises — the run script
        stores that as a judge's error, and the chain halts at it."""
        a, b, sent, c = clean(PASS)[2]["writes"][0]["records"][:4]

        def no_frame(record):
            def change(words, r):
                words[r.hb + record * REC + 14] = 0xF
            return change
        for record in (a, b):
            v = tampered(PASS, no_frame(record))
            self.assertEqual((v["verdict"], v["run"]["cells_that_follow"]), ("FAIL", 0), record)
            self.assertTrue(has(v, f"record {record}: the frame read stream is not the pinned one"), record)
        with self.assertRaises(IndexError):
            tampered(PASS, no_frame(c))

    def test_a_header_that_says_the_run_stopped(self):
        def change(words, r):
            words[2] = 0xB42
        v = tampered(PASS, change)
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["run"]["cells_that_follow"]), ("FAIL", False, 2))
        self.assertTrue(has(v, "the run did not complete: status 0xb42 (reading C was not what was sent)"))
        self.assertFalse(has(v, "cells follow"), "said of a run that went through only")

    def test_a_write_is_counted_from_the_first_access_to_the_design_after_it(self):
        """As in S4.2 (section 28) and S4.3: a bit is turned over, in the judge's own RAM, before the first access the
        log has after the write, and not one access later. No run of the prober ends its log there; the log is said
        to be shorter than the run made it."""
        for kind, n in ((PASS, 4), (FOUR, 8)):
            p, r, _ = clean(kind)
            e = p["entries"]
            the_writes = [i for i, (k, a, x) in enumerate(e) if s4_judge.is_write_mark(k, x)]
            self.assertEqual(len(the_writes), n)
            for nth in range(n):
                before = sum(1 for k, a, x in e[:the_writes[nth]] if k != st.A_MARK)      # the prober's own access is one more
                for after, counted in ((0, nth), (1, nth + 1), (2, nth + 1)):
                    words = list(r.words)
                    words[64 + 1] = before + 1 + after
                    v = judged(kind, 0, p, r, words=words)
                    self.assertEqual((v["pl"]["accesses"], v["pl"]["bits_turned_over_by_writes"]), (before + 1 + after, counted), (kind, nth, after))

    def test_frames_of_a_state_that_the_log_does_not_come_to(self):
        p, r, _ = clean(PASS)
        e = p["entries"]
        frames = [i for i, (k, a, x) in enumerate(e) if k == st.A_MARK and x == st.MARK_FRAMES]
        self.assertEqual(len(frames), 3)
        words = list(r.words)
        words[64 + 1] = sum(1 for k, a, x in e[:frames[1]] if k != st.A_MARK) - 3      # three accesses short of the frames of the second state
        v = judged(PASS, 0, p, r, words=words)
        self.assertEqual(v["verdict"], "FAIL")
        for state in (1, 2):
            self.assertTrue(has(v, f"state {state}: frames of it were read, and the log of the accesses does not come to where the schedule reads them"), state)
        self.assertFalse(has(v, "state 0: frames of it were read"))
        self.assertEqual(v["frames"]["held_to_s2_2"], 55, "the frames of the first state are held, and no other")

    def test_a_state_whose_reads_are_not_those_of_the_first(self):
        """Records made into records of another kind: the stage's judge says each; the step's says what is then left
        of a state's frames."""
        _, _, v0 = clean(PASS)
        k = record_of(v0, 1, 0xA00)[0]

        def one(words, r):
            words[r.hb + k * REC + 1] = 0x21
        v = tampered(PASS, one)
        self.assertTrue(has(v, "state 1: the frames read are not those state 0 read"), v["problems"])
        self.assertFalse(has(v, "state 2: the frames read are not those state 0 read"))
        self.assertEqual((v["run"]["went_through"], v["frames"]["states_read"], v["frames"]["held_to_s2_2"]), (True, 3, 165 - 3))
        last = [rec["index"] for rec in v0["records"] if rec.get("kind") == "target" and isinstance(rec.get("op"), int) and rec.get("state") == 2]

        def every(words, r):
            for k_ in last:
                words[r.hb + k_ * REC + 1] = 0x21
        v = tampered(PASS, every)
        self.assertTrue(has(v, "frames were read cleanly in 2 state(s); the run has 3"), v["problems"][-4:])
        self.assertEqual((v["run"]["went_through"], v["frames"]["states_read"], v["frames"]["held_to_s2_2"]), (True, 2, 110))

    def test_a_write_that_is_not_whole_is_where_the_run_must_have_ended(self):
        """The stage's judge goes on from a write only where it is whole: a run with a write that is not has not gone
        through, whatever its header says, and the step counts no writes of its own."""
        _, r, v0 = clean(PASS)
        c = v0["writes"][1]["records"][3]

        def change(words, r):
            words[frame_at(r, c, 0, 30)] ^= 1 << 9      # reading C: a bit that is no cell's, not as the stream sent it
        v = tampered(PASS, change)
        self.assertEqual((v["verdict"], v["run"]["went_through"], [w.get("whole", False) for w in v["writes"]]), ("FAIL", False, [True, False]))
        self.assertTrue(has(v, "the header's status is 0x1; the records and the log imply 0xb42"), v["problems"])
        self.assertTrue(has(v, f"write 1: reading C of 0x00000a06 (record {c}) is not the frame S2.2 stored for it"), v["problems"])
        self.assertEqual(([row["follows"] for row in v["table"]], v["run"]["cells_that_follow"]), ([False, False], 0))

    def test_bit_5_where_it_was_said_and_not_cleared_as_it_is_to_be(self):
        _, _, v0 = clean(PASS)
        at = v0["bit_5"]["said_to_show_after_records"][0]

        def stays(words, r):                              # a read of the shift registers' column: the bit shows, and still after the clearing
            words[r.hb + at * REC + 10] |= 0x20
        v = tampered(PASS, stays)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        b = v["bit_5"]
        self.assertEqual((b["as_said"], b["still_set_after_clearing"], b["shown_where_it_was_not_said"], b["not_shown_where_it_was_said"],
                          b["shown_after_records"] == b["said_to_show_after_records"]), (False, [at], [], [], True))

        def uncleared(words, r):                          # and nothing recorded of its clearing
            words[r.hb + at * REC + 10] = 0xFFFFFFFF
        v = tampered(PASS, uncleared)
        self.assertEqual(v["verdict"], "FAIL")
        b = v["bit_5"]
        self.assertEqual((b["as_said"], b["still_set_after_clearing"], b["shown_after_records"] == b["said_to_show_after_records"],
                          at in b["cleared_after_records"]), (False, [], True, False))

    def test_an_edge_of_init_before_the_run(self):
        def change(words, r):
            words[10] |= 0x2
        v = tampered(PASS, change)
        self.assertTrue(has(v, "already records an edge of INIT (bits 0x2)"))

    def test_the_counter_and_the_shift_registers_in_the_log(self):
        p, r, v0 = clean(PASS)
        reg = st9.registers(DESIGN)
        log = [(r.words[64 + 16 + 2 * k], r.words[64 + 16 + 2 * k + 1]) for k in range(len(p["log"]))]
        counts = [k for k, (word, value) in enumerate(log) if word & ~3 == reg["COUNT"]]
        srl = [k for k, (word, value) in enumerate(log) if word & ~3 == reg["SRL_DATA"] and not word & 1]
        writes = [k for k, (word, value) in enumerate(log) if word & ~3 == reg["WRITES"]]

        def stood(words, r):
            words[64 + 16 + 2 * counts[1] + 1] = words[64 + 16 + 2 * counts[0] + 1]
        self.assertTrue(has(tampered(PASS, stood), "twice running: the design's clock did not go on"))
        ram_at = [k for k, (word, value) in enumerate(log) if word & ~3 == reg["RAM_ADDR"] and word & 1]
        srl_at = [k for k, (word, value) in enumerate(log) if word & ~3 == reg["SRL_ADDR"] and word & 1]

        def beyond(words, r):
            words[64 + 16 + 2 * ram_at[5] + 1] = st9.DEPTH
            words[64 + 16 + 2 * srl_at[5] + 1] = st9.SRL_DEPTH
        v = tampered(PASS, beyond)
        self.assertTrue(has(v, f"PL access {ram_at[5] + 1}: the RAM read at an address (64) the log has not set"), v["problems"][:6])
        self.assertTrue(has(v, f"PL access {srl_at[5] + 1}: the shift registers read at an address (32) the log has not set"))

        def other(words, r):
            words[64 + 16 + 2 * srl[3] + 1] ^= 1
        v = tampered(PASS, other)
        self.assertTrue(has(v, "the shift registers read") and has(v, "the design loads"), v["problems"][:4])

        def counted(words, r):
            words[64 + 16 + 2 * writes[2] + 1] = 0x00010002
        self.assertTrue(has(tampered(PASS, counted), "the design counted 2 write(s) and 1 shift(s); a run of S4.4a or S4.4b makes neither"))

    def first_step_of(self, kind):
        """(`n -> change`, the access of the counter's second reading): the change makes the first step of the counter in
        a clean run of the part n — every reading after the first moved by as much, the other steps as they were."""
        p, r, _ = clean(kind)
        count = st9.registers(DESIGN)["COUNT"]
        counts = [k for k in range(len(p["log"])) if r.words[64 + 16 + 2 * k] & ~3 == count]
        was = (r.words[64 + 16 + 2 * counts[1] + 1] - r.words[64 + 16 + 2 * counts[0] + 1]) % 2 ** 32

        def first_step(n):
            def change(words, r):
                for k in counts[1:]:
                    words[64 + 16 + 2 * k + 1] = (words[64 + 16 + 2 * k + 1] + n - was) % 2 ** 32
            return change
        return first_step, counts[1]

    def test_the_counters_step_is_held_to_the_bound_of_the_part(self):
        """Section 54: between two readings of the counter a run of the pass reads its share and is held to 2^26; a run
        of the four reads 72 frames there, as the runs of S4.1 to S4.3 did, and is held to their bound."""
        self.assertEqual(J4.COUNTER_STEP_MAX, {PASS: 1 << 26, FOUR: s4_judge.COUNTER_STEP_MAX})
        self.assertEqual(s4_judge.COUNTER_STEP_MAX, 1 << 24)
        between = (J4.COUNTER_STEP_MAX[FOUR] + J4.COUNTER_STEP_MAX[PASS]) // 2
        for kind in (PASS, FOUR):
            with self.subTest(kind=kind):
                first_step, second_reading = self.first_step_of(kind)
                bound = J4.COUNTER_STEP_MAX[kind]
                ok = tampered(kind, first_step(bound))
                self.assertEqual((ok["verdict"], ok["problems"], ok["pl"]["counter_largest_step"], ok["pl"]["counter_not_a_step_at"]), ("PASS", [], bound, []))
                v = tampered(kind, first_step(bound + 1))
                self.assertEqual((v["verdict"], len(v["problems"]), v["pl"]["counter_not_a_step_at"]), ("FAIL", 1, [second_reading]))
                self.assertIn(f"PL access {second_reading}: the counter read", v["problems"][0])
                self.assertIn(f"it went on by {bound + 1}, more than {bound}: the design began again, or its clock is not the one it had", v["problems"][0])
                self.assertEqual(tampered(kind, first_step(between))["verdict"], {PASS: "PASS", FOUR: "FAIL"}[kind], "a step between the two bounds")

    def test_the_bound_of_the_pass_is_from_the_run_the_board_made(self):
        """Run 0 of the pass on 2026-12-10, at which the chain halted for the bound the judge then had, set aside as
        it was stored (docs/s4_plan.md, section 54). The numbers in the judge's comment are that run's."""
        d = ROOT / "evidence" / "s4_4a_17A6" / "halted_at_run00"
        stored = json.loads((d / "run00" / "verdict.json").read_text())
        self.assertEqual((stored["verdict"], stored["pl"]["counter_largest_step"], stored["pl"]["counter_not_a_step_at"], stored["frames"]["frames_a_state"]),
                         ("FAIL", 23373866, [389, 1169, 1949], 488))
        self.assertEqual([("more than 16777216: the design began again" in x) for x in stored["problems"]], [True] * 3, "the three, and nothing else")
        self.assertIn("a step of 23,373,866 across 488 frames (evidence/s4_4a_17A6/halted_at_run00)", (ROOT / "host" / "s4_4_judge.py").read_text())
        self.assertEqual((J4.COUNTER_STEP_MAX[PASS] // 23373866, J4.COUNTER_STEP_MAX[FOUR] // 23373866), (2, 0))
        self.assertEqual(json.loads((d / "chain.json").read_text())["state"], "halted")

    def test_a_register_and_the_status(self):
        _, r, v0 = clean(PASS)

        def cor1(words, r):
            words[r.hb + 5 * REC + T.FARBLK + 4] ^= 0x100     # the last of the five registers before the first state — COR1 — with RBCRC_EN
        v = tampered(PASS, cor1)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any("COR1" in x for x in v["problems"]), v["problems"][:4])

        def edge(words, r):
            words[3 + r.hb + 9 * REC] |= 1                # the status of a read of the list with a falling edge of INIT
        v = tampered(PASS, edge)
        self.assertTrue(has(v, "an edge of INIT is recorded in INT_STS"), v["problems"][:4])

    def test_a_run_cut_short(self):
        p, r, _ = clean(PASS)
        v = judged(PASS, 0, p, r, words=r.words[:r.hb + 40 * REC])
        self.assertIn(v["verdict"], ("FAIL", "INVALID"))


def the_set(kind: str, k: int = 0, at_most: int | None = None) -> tuple[dict, dict]:
    """The set of a run as the build writes it, with the lists of the made-up device in the place of the board's and
    the word for COR1 as the run script fills it in. (The sets are there: every test that comes here has made them
    ready in its setUp.)"""
    name, p = st4.set_name(kind, k), plan(kind, k, at_most)
    exp = s1a_run.with_cor1(name, json.loads(s1a_run.STAGES[name]["expected"].read_text()), {"cor1_in_s4_0": H.COR1})
    par = list(exp["params"])
    for i, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
        par[i] = f"{v:08x}"
    return p, dict(exp, params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])], acc=[f"{w:08x}" for w in p["acc"]],
                   wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                   console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])


def run44(kind: str, k: int = 0, fault: str = "", out: Path | None = None, at_most: int | None = None, bit5: bool = True, quiet4: bool = True, **quirks):
    """Run k of a part through the run script, on the pretend board, over the made-up device."""
    name = st4.set_name(kind, k)
    p, exp = the_set(kind, k, at_most)
    out = Path(scratch_dirs.mkdtemp(prefix="smout44_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    (out / "wblk.bin").write_bytes(s1a_run.wblk_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"), wblk_file=str(out / "wblk.bin"))
    tmp = Path(scratch_dirs.mkdtemp(prefix="smsrl44_"))
    (tmp / "srlmap.txt").write_text("".join("%d %d %x %d %d %d\n" % c for c in H.srl_cells()))
    (tmp / "quiet4.txt").write_text("".join(" ".join(f"{w} {b}" for w, b in four) + "\n" for four in QUIET4))
    pl = s1a_run.pl_file(exp).read_bytes()
    env = {"SM_SRLMAP": str(tmp / "srlmap.txt")}
    if bit5:
        env["SM_BIT5"] = "rule"
    if quiet4:
        env["SM_QUIET4"] = str(tmp / "quiet4.txt")
    u = H.Board10(fault, far_rule="skip", card_has_s2a=True, cells=CELLS, env=env, **H8.device(CENSUS, WHOLE), **quirks)
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(at_most), len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", f"s440000{k}.bin", name)
    return rec, u, out


def good_run(kind: str, k: int = 0, at_most: int | None = None) -> Path:
    """A stored run of the pretend board that went through, made once and copied by whoever needs it."""
    def make():
        rec, u, out = run44(kind, k, at_most=at_most)
        assert (rec["verdict"], rec["problems"]) == ("PASS", []), rec["problems"]
        return out
    return once(("stored 4.4", kind, k, at_most), make)


class ThroughTheRunScript(unittest.TestCase):
    """The rehearsal: a run made, stored and judged as a board's would be."""

    def setUp(self) -> None:
        H9.prepared()

    def test_a_run_of_each_part_passes_and_is_stored_whole(self):
        for kind, cells in ((PASS, [0, 3]), (FOUR, [0, 28, 196, 224])):
            with self.subTest(kind=kind):
                out = good_run(kind)
                rec = json.loads((out / "run.json").read_text())
                name = st4.set_name(kind, 0)
                self.assertEqual((rec["verdict"], rec["problems"], rec.get("stop"), rec["stage"], rec["result_layout"]), ("PASS", [], None, name, name))
                self.assertEqual(rec["cor1"], {"word": "f0000000", "from": "evidence/s4_0_17A6/run/verdict.json"})
                self.assertEqual(rec["result_words"], plan(kind)["result_words"])
                self.assertEqual(sorted(f.name for f in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json", "wblk.bin"])
                v = json.loads((out / "verdict.json").read_text())
                self.assertEqual((v["verdict"], v["run"]["kind"], v["run"]["cells"], v["run"]["cells_that_follow"], v["run"]["bit_5_as_said"]), ("PASS", kind, cells, len(cells), True))
                cmds = [s["cmd"] for s in rec["steps"]]
                self.assertIn(f"loady {s1a_run.WBLK_ADDR:08x}", cmds)
                self.assertLess(cmds.index(f"crc32 {s1a_run.WBLK_ADDR:08x} {4 * len(plan(kind)['wblk']):x}"), cmds.index(f"go {s1a_run.IMG_ADDR:08x}"),
                                "the block is held in RAM before the start")

    def test_a_run_that_stops_is_stored_and_failed(self):
        rec, u, out = run44(FOUR, fault="wignored@3")
        self.assertEqual((rec["verdict"], rec["judge"]), ("FAIL", "FAIL"))
        v = json.loads((out / "verdict.json").read_text())
        self.assertEqual(v["header"]["status"], "0xb42")
        self.assertEqual(rec["console"][1][:28], "SM10 end status=00000b42 rec")


class TheChain(unittest.TestCase):
    """The pass as a chain over the made-up device: three runs, where ten reads a state are said."""

    def setUp(self) -> None:
        H9.prepared()
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain44_")) / "chain"
        self.calls: list[int] = []

    def the_pass(self) -> tuple[list[dict], list[dict]]:
        return once("the pass over the made-up device", lambda: ([the_set(PASS, k, AT_MOST)[1] for k in range(3)], [known(AT_MOST) for k in range(3)]))

    def runner(self, faults: dict | None = None, **more):
        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            if k in (faults or {}) or more:
                run44(PASS, k, fault=(faults or {}).get(k, ""), out=out, at_most=AT_MOST, **more)
            else:
                shutil.copytree(good_run(PASS, k, AT_MOST), out)
        return run

    def drive(self, **kw) -> dict:
        kw.setdefault("committed", lambda path: "")     # the directories here are in no repository: said to be committed, unless a test asks
        return s4_4_chain.drive(self.root, *self.the_pass(), kw.pop("runner", self.runner()), **kw)

    def test_run_0_alone_then_the_pass(self):
        said: list[str] = []
        a = self.drive(committed=lambda path: "run00 has files that are not in the last commit as they stand: ['run.json']", say=said.append)
        self.assertEqual((a["state"], self.calls, a.get("blocked")), ("go on", [0], None))
        self.assertEqual(a["held"], "no further run before run 0 is committed as it stands: run00 has files that are not in the last commit as they stand: ['run.json']")
        self.assertEqual(said, ["run00: s4_4a0, 0x00000a00 to 0x00000b05, 4 write(s), 51 frames held to S2.2's, 0 bit(s) not as stored, bit 5 as said — go on"])
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["held"], a["held"])
        self.assertEqual((self.root / "prober.bin").read_bytes(), s1a_run.IMAGE.read_bytes(), "the image the runs are made with is kept with them")
        asked: list[Path] = []
        a = self.drive(committed=lambda path: asked.append(path) or "", max_new=1)
        self.assertEqual((a["state"], self.calls, a["next_run"]), ("go on", [0, 1], 2))
        self.assertEqual({p.name for p in asked}, {"run00"})
        a = self.drive()
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [0, 1, 2], ["go on", "go on", "complete"]))
        c = a["closing"]
        self.assertEqual((c["problems"], c["addresses_of_block_type_0"], c["addresses_read"], c["states"], c["frames_held_to_s2_2"], c["bits_not_as_s2_2_stored"]),
                         ([], 55, 55, 3, 165, 0))
        self.assertEqual((c["cells_turned_over_in_every_run"], c["writes"], c["frames_of_readings_of_writes_held_to_s2_2"]), ([0, 3], 12, 72))
        self.assertEqual(c["bit_5_shown_after_records"], 14 + 6 + 6)
        stored = json.loads((self.root / "chain.json").read_text())
        self.assertEqual((stored["state"], stored["step"], stored["runs_planned"], stored["closing"]), ("complete", "s4_4a", 3, c))
        self.assertEqual(s4_4_chain.assess(self.root, *self.the_pass())["state"], "complete")
        a = self.drive()
        self.assertEqual((a["state"], self.calls), ("complete", [0, 1, 2]), "a complete chain makes no run")
        # a run that no longer stands
        (self.root / "run01" / "verdict.json").write_text("{}\n")
        a = self.drive()
        self.assertEqual(a["state"], "halted")
        self.assertEqual(a["why"][0], "run01: the verdict stored beside the result is not what the judge says of the stored result")
        self.assertIn("the run directories after it were not looked at: ['run02']", a["why"][1])
        self.assertNotIn("closing", a)

    def test_a_run_that_does_not_pass_halts_it_and_nothing_is_run_again(self):
        a = self.drive(runner=self.runner(faults={1: "wnext@1"}))
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", [0, 1], ["go on", "halt"]))
        self.assertIn("run01: the run script's verdict is FAIL", a["why"][0])
        self.assertTrue(any("run01: the judge says FAIL" in w and "reading C" in w for w in a["why"]), a["why"])
        self.assertIn("the board is switched off and on by hand", a["after_a_halt"])
        self.assertEqual((a["runs"][1]["bits_not_as_s2_2_stored"], a["runs"][1]["frames_held_to_s2_2"]), (0, 30), "the run stopped at its first write: one state was read")
        a = self.drive()
        self.assertEqual((a["state"], self.calls), ("halted", [0, 1]), "nothing is run again")

    def test_a_passing_run_in_which_bit_5_is_not_as_said_halts_it(self):
        a = self.drive(runner=self.runner(faults={1: "wbit5@4"}))
        self.assertEqual((a["state"], self.calls, a["runs"][1]["judge"]), ("halted", [0, 1], "PASS"))
        self.assertEqual(len(a["why"]), 1)
        self.assertIn("run01: A PASSING RUN, and bit 5 of the status did not show after exactly the records it was said to: it showed after 7 and was said for 6", a["why"][0])
        self.assertIn("going on is the owner's to say", a["why"][0])
        self.assertEqual((a["runs"][1]["bit_5"]["as_said"], len(a["runs"][1]["bit_5"]["shown_where_it_was_not_said"]), a["runs"][1]["cells_that_follow"]), (False, 1, 2))
        self.root, self.calls = self.root.parent / "other", []
        a = self.drive(runner=self.runner(bit5=False))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"], a["runs"][0]["bit_5"]["shown_after"], a["runs"][0]["bit_5"]["said_after"]),
                         ("halted", [0], "PASS", 0, 14))

    def test_what_keeps_a_run_from_being_started(self):
        a = self.drive(refuses=lambda k, out: f"the run script refuses the run (REFUSED: no run {k})")
        self.assertEqual((a["state"], self.calls, a["blocked"], a["held"]), ("go on", [], True, "nothing was sent: the run script refuses the run (REFUSED: no run 0)"))

        def cannot(k, out):
            raise RuntimeError("before run00: reset did not give the usual fresh prompt; nothing was run")
        a = self.drive(runner=cannot)
        self.assertEqual((a["state"], a["blocked"], a["held"], (self.root / "run00").exists()),
                         ("go on", True, "before run00: reset did not give the usual fresh prompt; nothing was run", False))
        (self.root / "prober.bin").write_bytes(b"another image")
        a = self.drive()
        self.assertEqual((a["state"], self.calls, a["why"]), ("halted", [], ["the image kept with the runs is not the image the set declares"]))
        sets, knowns = self.the_pass()
        other = [dict(s, image_sha256=hashlib.sha256(b"another image").hexdigest(), image_bytes=13, image_crc32=s4_4_chain.crc(b"another image")) for s in sets]
        a = s4_4_chain.drive(self.root, other, knowns, self.runner(), committed=lambda path: "")
        self.assertEqual((a["state"], self.calls, a["blocked"], a["held"]),
                         ("go on", [], True, "nothing was sent: the image of the build, which the run script would load, is not the image the set declares"))

    def test_what_halts_before_any_run_is_read(self):
        sets, knowns = self.the_pass()
        self.root.mkdir(parents=True)
        self.assertEqual(s4_4_chain.assess(self.root, sets[:2], knowns[:2])["why"], ["the census and the stored maps give the pass 3 runs; 2 sets were given"])
        self.assertEqual(s4_4_chain.assess(self.root, sets, knowns[:2])["why"], ["the pass has no sets, or not one record of what is known for each"])
        self.assertEqual(s4_4_chain.assess(self.root, [], [])["why"], ["the pass has no sets, or not one record of what is known for each"])
        other = [sets[0], dict(sets[1], image_sha256="0" * 64), sets[2]]
        self.assertEqual(s4_4_chain.assess(self.root, other, knowns)["why"], ["the sets of the pass do not declare the same image and the same design"])
        no_map = [{k: v for k, v in kn.items() if k != "fours"} for kn in knowns]
        self.assertIn("the runs of the pass cannot be made from what is known: KeyError", s4_4_chain.assess(self.root, sets, no_map)["why"][0])
        (self.root / "run01").mkdir()
        self.assertEqual(s4_4_chain.assess(self.root, sets, knowns)["why"], ["the run directories are not run00, run01, ... without a gap: ['run01']"])
        (self.root / "run01").rmdir()
        (self.root / "run00").write_text("x")
        self.assertEqual(s4_4_chain.assess(self.root, sets, knowns)["why"], ["what has the name of a run and is not a directory: ['run00']"])
        (self.root / "run00").unlink()
        for k in range(4):
            (self.root / f"run{k:02d}").mkdir()
        self.assertEqual(s4_4_chain.assess(self.root, sets, knowns)["why"], ["4 run directories for 3 runs"])
        (self.root / "run03").rmdir()
        (self.root / "aside").mkdir()
        a = s4_4_chain.assess(self.root, sets, knowns)
        self.assertEqual((a["set_aside"], a["why"][0]), (["aside"], "run00: there is no run record"))

    def test_a_stored_run_is_held_to_its_set_and_its_number(self):
        self.drive()
        self.assertEqual(self.calls, [0, 1, 2])
        sets, knowns = self.the_pass()
        d = self.root / "run02"
        rec = json.loads((d / "run.json").read_text())
        (d / "run.json").write_text(json.dumps(dict(rec, stage="s4_4a1")))
        self.assertIn("run02: the run record is of stage s4_4a1, not s4_4a2", s4_4_chain.assess(self.root, sets, knowns)["why"])
        (d / "run.json").write_text(json.dumps(dict(rec, cor1={"word": "f0000001"})))
        self.assertIn("run02: the run record says the run was given f0000001 for COR1; the set in force has f0000000", s4_4_chain.assess(self.root, sets, knowns)["why"])
        (d / "run.json").write_text(json.dumps(rec))
        self.assertEqual(s4_4_chain.assess(self.root, sets, knowns)["state"], "complete")
        (d / "wblk.bin").write_bytes(b"\0" * 8)
        self.assertIn("run02: the write block kept beside the run is not the block planned for it", s4_4_chain.assess(self.root, sets, knowns)["why"])

    def test_the_runs_together_are_the_pass(self):
        self.drive()
        sets, knowns = self.the_pass()
        a = s4_4_chain.assess(self.root, sets, knowns)
        runs = a["runs"]
        self.assertEqual(s4_4_chain.close(runs, sets, CENSUS)["problems"], [])
        self.assertEqual(s4_4_chain.close(runs, sets[:2], CENSUS)["problems"][0], "8 address(es) of block type 0 are in no run's list of reads, the first 0x00400a00")
        self.assertEqual(s4_4_chain.close(runs, sets + sets[:1], CENSUS)["problems"][0], "17 address(es) are read in more than one run, the first 0x00000a00")
        fewer = [dict(runs[0], frames_held_to_s2_2=50)] + runs[1:]
        self.assertEqual(s4_4_chain.close(fewer, sets, CENSUS)["problems"], ["164 frames were held to what S2.2 stored; block type 0 has 55 addresses and the pass 3 states"])
        others = runs[:2] + [dict(runs[2], cells=[0, 7])]
        self.assertEqual(s4_4_chain.close(others, sets, CENSUS)["problems"], ["the runs do not all turn over the same cells: [(0, 3), (0, 7)]"])
        none = [dict(r_, cells=[]) for r_ in runs]
        self.assertEqual(s4_4_chain.close(none, sets, CENSUS)["problems"], ["the runs do not all turn over the same cells: [()]"])
        beyond = sets[:2] + [dict(sets[2], list=sets[2]["list"] + ["10000c00"])]
        self.assertEqual(s4_4_chain.close(runs, beyond, CENSUS)["problems"][0], "1 address(es) read are none of block type 0 in the census, the first 0x00000c00")
        self.assertIn("the census cannot be read", s4_4_chain.close(runs, sets, {})["problems"][0])
        # Runs that each pass and are not the pass together: every run's judge holds its list to the plan, so no stored
        # runs give such a closing, and its answer is made up here. The chain is then halted, not complete.
        real_ = s4_4_chain.close
        s4_4_chain.close = lambda runs_, sets_, census_: dict(real_(runs_, sets_, census_), problems=["8 address(es) of block type 0 are in no run's list of reads"])
        try:
            a = s4_4_chain.assess(self.root, sets, knowns)
        finally:
            s4_4_chain.close = real_
        self.assertEqual((a["state"], a["why"], [r_["decision"] for r_ in a["runs"]]),
                         ("halted", ["8 address(es) of block type 0 are in no run's list of reads"], ["go on", "go on", "complete"]))
        self.assertEqual(s4_4_chain.assess(self.root, sets, knowns)["state"], "complete")

    def test_the_chain_reads_the_table_and_the_run_s_number_itself(self):
        """A verdict that says PASS and has a cell that does not follow, or is of another run, or held fewer frames
        than the run reads: no judge of this tree gives one, and the chain does not take the word PASS for any."""
        self.drive(max_new=2)
        real_ = J4.judge_run
        for change, said in ((lambda v: v["table"][1].update(follows=False), "run01: 1 of the run's 2 cells follow"),
                             (lambda v: v.update(table=[]), "run01: 0 of the run's 0 cells follow"),
                             (lambda v: v["run"].update(run=0), "run01: the result is of run 0 of the part pass: not the run the chain plans here"),
                             (lambda v: v["run"].update(kind=FOUR), "run01: the result is of run 1 of the part four: not the run the chain plans here"),
                             (lambda v: v["frames"].update(held_to_s2_2=89), "run01: 89 frames were held to what S2.2 stored; the run reads 30 in each of 3 states"),
                             (lambda v: v["frames"].update(bits_that_differ=3), "run01: 3 bit(s) of the frames read are not as S2.2 stored them"),
                             (lambda v: v["frames"].update(held_to_s2_2=0, frames_a_state=0), "run01: 0 frames were held to what S2.2 stored; the run reads 0 in each of 3 states")):
            def other(words, known_, planned_, kind, k, change=change):
                v = real_(words, known_, planned_, kind, k)
                if k == 1:
                    change(v)
                return v
            J4.judge_run = other
            try:
                a = s4_4_chain.assess(self.root, *self.the_pass())
            finally:
                J4.judge_run = real_
            self.assertEqual((a["state"], a["runs"][1]["judge"]), ("halted", "PASS"), said)
            self.assertIn(said, a["why"])
        self.assertEqual(s4_4_chain.assess(self.root, *self.the_pass())["state"], "go on")

    def test_a_run_that_left_nothing_behind_is_a_halt(self):
        a = self.drive(runner=lambda k, out: None)
        self.assertEqual((a["state"], a["why"]), ("halted", ["run00: there is no run record"]))
        (self.root / "run00" / "run.json").write_text("[]")
        self.assertEqual(self.drive()["why"], ["run00: the run record is not a record"])

    def test_what_a_stored_run_must_show(self):
        self.drive(max_new=2)
        assess = lambda: s4_4_chain.assess(self.root, *self.the_pass())      # noqa: E731
        self.assertEqual(assess()["state"], "go on")
        d = self.root / "run01"
        rec = json.loads((d / "run.json").read_text())
        kept = {name: (d / name).read_bytes() for name in ("run.json", "wblk.bin", "acc.bin", "list.bin", "result.bin", "verdict.json")}

        def with_(name: str, data: bytes) -> list[str]:
            (d / name).write_bytes(data)
            a = assess()
            (d / name).write_bytes(kept[name])
            self.assertEqual(a["state"], "halted", name)
            return a["why"]

        self.assertIn("run01: the write block kept beside the run is not the block planned for it", with_("wblk.bin", kept["wblk.bin"][:-1] + b"\x01"))
        self.assertIn("run01: the list of accesses kept beside the run is not the list planned for it", with_("acc.bin", kept["acc.bin"][:-1] + b"\x01"))
        self.assertIn("run01: the stored result is not the one whose checksum the board gave", with_("result.bin", kept["result.bin"][:-1] + b"\x01"))
        self.assertIn("run01: the stored result is not the one whose checksum the board gave", with_("result.bin", kept["result.bin"] + b"\x01"))
        odd = kept["result.bin"] + b"\x01"              # no whole number of words, and the run record has its checksum
        (d / "run.json").write_text(json.dumps(dict(rec, board_crc32=s4_4_chain.crc(odd))))
        self.assertEqual(with_("result.bin", odd), ["run01: the stored result is not the one whose checksum the board gave"])
        (d / "run.json").write_bytes(kept["run.json"])
        (d / "result.bin").unlink()
        self.assertEqual(assess()["why"], ["run01: there is no stored result"])
        (d / "result.bin").write_bytes(kept["result.bin"])
        (d / "wblk.bin").unlink()
        self.assertIn("run01: no write block is kept beside the run", assess()["why"])
        (d / "wblk.bin").write_bytes(kept["wblk.bin"])
        for change, said in ((dict(stage="s4_4a0"), "run01: the run record is of stage s4_4a0, not s4_4a1"),
                             (dict(cor1={"word": "f0000001", "from": "somewhere"}), "run01: the run record says the run was given f0000001 for COR1; the set in force has f0000000"),
                             (dict(cor1=None), "run01: the run record says the run was given None for COR1; the set in force has f0000000"),
                             (dict(card_verified=False), "run01: the card copy was not verified"),
                             (dict(stop="the console failed"), "run01: the run script stopped: the console failed"),
                             (dict(went=False), "run01: the prober was not started"),
                             (dict(verdict="FAIL", problems=["something"]), "run01: the run script's verdict is FAIL: ['something']"),
                             (dict(restart={"step": 3}), "run01: a reply showed an exception or a restart: {'step': 3}")):
            self.assertIn(said, with_("run.json", json.dumps(dict(rec, **change)).encode()), change)
        steps = [x for x in rec["steps"] if not x["cmd"].startswith(f"crc32 {s1a_run.WBLK_ADDR:08x}")]
        why = with_("run.json", json.dumps(dict(rec, steps=steps)).encode())
        self.assertTrue(any("run01: the run record does not show the write block planned for the run" in w for w in why), why)
        self.assertEqual(with_("verdict.json", b"not json")[0], "run01: the verdict stored beside the result is not what the judge says of the stored result")
        self.assertEqual(assess()["state"], "go on")
        # the run of another share stored where run 1 is due
        shutil.rmtree(d)
        shutil.copytree(good_run(PASS, 0, AT_MOST), d)
        a = assess()
        self.assertEqual(a["state"], "halted")
        self.assertIn("run01: the run record is of stage s4_4a0, not s4_4a1", a["why"])

    def test_what_the_chain_says_of_a_run(self):
        self.drive(max_new=1)
        v = json.loads((self.root / "run00" / "verdict.json").read_text())
        a = s4_4_chain.assess(self.root, *self.the_pass())
        r = a["runs"][0]
        self.assertEqual((a["state"], r["registers"]), ("go on", {name: v["registers"][name]["value"] for name in v["registers"]}))
        self.assertEqual(sorted(r["registers"]), ["COR0", "COR1", "CTL0", "IDCODE", "STAT"])
        self.assertEqual((r["dir"], r["run"], r["set"], r["judge"], r["cells"], r["cells_that_follow"], r["writes"], r["frames_a_state"], r["frames_held_to_s2_2"],
                          r["frames_of_readings_of_writes_held_to_s2_2"], r["bits_not_as_s2_2_stored"], r["first_address_read"], r["last_address_read"]),
                         ("run00", 0, "s4_4a0", "PASS", [0, 3], 2, 4, 17, 51, 24, 0, "0x00000a00", "0x00000b05"))
        self.assertEqual(r["bit_5"], {"as_said": True, "said_after": 14, "shown_after": 14, "shown_where_it_was_not_said": [], "not_shown_where_it_was_said": [],
                                      "nothing_said_of_records": [], "still_set_after_clearing": []})
        self.assertEqual((r["status_bits_other_than_bit_5"], len(r["result_sha256"])), ([], 64))
        self.assertEqual(a["made_with"]["image_from"], "kept with the runs")

    def made_into(self, change, judged_: bool = True):
        """A runner whose run 1 is a stored run that went through, made into another: `change(words)` on the result,
        its checksum in the run's record, and — `judged_` — the verdict a run script would have stored of it."""
        def runner(k: int, out: Path) -> None:
            shutil.copytree(good_run(PASS, k, AT_MOST), out)
            if k != 1:
                return
            raw = (out / "result.bin").read_bytes()
            words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
            change(words)
            raw = struct.pack("<%dI" % len(words), *words)
            (out / "result.bin").write_bytes(raw)
            rec = json.loads((out / "run.json").read_text())
            (out / "run.json").write_text(json.dumps(dict(rec, board_crc32=s4_4_chain.crc(raw))))
            if judged_:
                sets, knowns = self.the_pass()
                v = J4.judge_run(words, knowns[1], s1a_run.planned_words(sets[1]), PASS, 1)
                self.assertEqual((v["verdict"], v["bit_5"]["as_said"], v["run"]["cells_that_follow"]), ("PASS", True, 2), "no judge fails the run for it")
                (out / "verdict.json").write_text(json.dumps(v, indent=1) + "\n")
        return runner

    def test_a_bit_of_the_status_that_is_not_bit_5_halts_it(self):
        """A bit outside the error mask and outside the status of every clean run so far: the judges pass such a run,
        and the runs of the pass are made one after another with nobody reading in between. The twin has no such bit:
        the stored run is made into one — the status after a read, or the status of a transfer."""
        for at, record in ((T.FARBLK + 7, 0), (3, 13)):
            def change(words, at=at, record=record):
                words[words[7] + record * REC + at] |= 0x80
            shutil.rmtree(self.root, ignore_errors=True)
            self.calls = []
            a = self.drive(runner=self.made_into(change))
            self.assertEqual((a["state"], [r["decision"] for r in a["runs"]], a["runs"][1]["judge"]), ("halted", ["go on", "halt"], "PASS"), (at, record))
            self.assertEqual((a["runs"][0]["status_bits_other_than_bit_5"], a["runs"][1]["status_bits_other_than_bit_5"]), ([], [7]))
            self.assertEqual(len(a["why"]), 1)
            self.assertTrue(a["why"][0].startswith("run01: A PASSING RUN, and bit(s) [7] of the status showed in it: outside the error mask"), a["why"])
            self.assertIn("going on is the owner's to say", a["why"][0])

    def test_a_stored_result_the_judge_cannot_read_through_halts_it(self):
        """Reading C of a write whose record says it read no frame: the stage's judge raises (Tampered,
        test_a_record_of_a_write_that_says_it_read_no_frame). The chain judges every stored result again, and is to
        halt at such a one and say so, not end with a traceback."""
        c = clean(PASS, 1, AT_MOST)[2]["writes"][0]["records"][3]

        def change(words):
            words[words[7] + c * REC + 14] = 0xF
        a = self.drive(runner=self.made_into(change, judged_=False))
        self.assertEqual((a["state"], [r["decision"] for r in a["runs"]]), ("halted", ["go on", "halt"]))
        self.assertEqual(a["why"], ["run01: the judge could not judge the stored result: IndexError: list index out of range"])
        self.assertNotIn("judge", a["runs"][1])

    def test_the_command_says_where_a_chain_stands_and_touches_nothing(self):
        import subprocess
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_4_chain.py"), "--dir", str(self.root)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("0 run(s) stored of 8; the chain: go on", r.stdout)
        self.assertFalse(self.root.exists(), "looking at a chain writes nothing")
        said = json.loads(r.stdout[:r.stdout.rindex("}") + 1])
        self.assertEqual((said["step"], said["runs_planned"], said["next_run"], said["state"]), ("s4_4a", 8, 0, "go on"))

    def test_the_run_script_s_own_refusal_is_asked_for(self):
        self.assertEqual(s4_4_chain.refusal(0, self.root / "run00"), "")
        self.assertEqual(s4_4_chain.refusal(7, self.root / "run07"), "")
        self.assertIn("argument --stage: invalid choice: 's4_4a8'", s4_4_chain.refusal(8, self.root / "run08"))
        (self.root / "run00").mkdir(parents=True)
        self.assertEqual(s4_4_chain.refusal(0, self.root / "run00"), "REFUSED: --out must name a directory that does not exist yet")

    def test_the_pass_as_the_run_script_has_it(self):
        sets, knowns = s4_4_chain.the_pass()
        self.assertEqual((len(sets), len(knowns)), (8, 8))
        self.assertEqual([s["params"][s1a_run.P_COR1] for s in sets], ["00000000"] * 8, "what S4.0 read on the board")
        self.assertEqual(s4_4_chain.close([], sets, knowns[0]["census"])["problems"], ["0 frames were held to what S2.2 stored; block type 0 has 3864 addresses and the pass 3 states",
                                                                                         "the runs do not all turn over the same cells: []"])
        a = s4_4_chain.assess(self.root, sets, knowns)
        self.assertEqual((a["state"], a["next_run"], a["runs_planned"], a["step"]), ("go on", 0, 8, "s4_4a"))


if __name__ == "__main__":
    unittest.main()
