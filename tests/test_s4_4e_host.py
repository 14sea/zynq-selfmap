"""S4.4e, round 1, on the host: the rule, the lists, the judge, the chain and the description —
docs/s4_plan.md, sections 63 to 65.

The made-up device is the one the tests of S2.2 to S4.4d use; its shift registers are given a map of their own here,
shaped as the stored one is: two registers a word, the places that read as they are in two frames — the second the
last of its column — and the inverted ones in the frames before them; for some outputs the inverted place lies in the
frame after the one that holds the place that reads as it is, and those the rule leaves out.

No test here touches a board: the runs are made on the twin, through the run script where a test says so."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import struct
import sys
import unittest
import zlib
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "host")]
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s2_4_states as st24  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_4c_judge  # noqa: E402
import s4_4c_states as stc  # noqa: E402
import s4_4e_chain as CH  # noqa: E402
import s4_4e_judge as JE  # noqa: E402
import s4_4e_states as ste  # noqa: E402
import s4_4e_table as TB  # noqa: E402
import s4_judge  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
import test_prober_s2_3 as T9  # noqa: E402
import test_prober_s4 as T  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
import test_s4_host as H  # noqa: E402
from test_prober_s2_3 import DESIGN  # noqa: E402
from test_prober_s4 import DATA, FRAME, REC  # noqa: E402
from test_s4_3_host import CELLS, CENSUS, RAM_MAP, has, once  # noqa: E402

ZERO, ONE = ste.ZERO, ste.ONE
B = (0xB02, 0xB03, 0xB04, 0xB05)                       # the last four frames of the column of six; after 0xb05 the census has 0xb80
AFTER = 0xB80
WHOLE = T8.READS                                       # the whole made-up device as one list of reads
LOG = 64 + 16                                          # where the log of the accesses begins in a result
LEFT = (6, 14, 22)                                     # the outputs whose inverted place lies in the frame after the one written
SCHEMA = json.loads((ROOT / "schemas" / "srl_write_map_v1.schema.json").read_text())


def srl_cells() -> list[tuple[int, int, int, int, int, int]]:
    """(output, register, frame address, word, bit, inverted) a place, as the twin takes them; a register of 4 and
    more is a place of output 0 of register - 4 that reads otherwise before any shift.

    Registers 0 and 1 have their places that read as they are in word 10, registers 2 and 3 in word 11: the even
    outputs but output 0, and the last, in the second frame; the odd ones but the last, and output 0, in the fourth,
    the last of the column. The inverted places are in words 20 and 21 of the first frame (even outputs) and the third
    (odd outputs, and output 0 twice) — but those of outputs 6, 14 and 22 lie in word 30 or 31 of the third: the
    frame after the one that holds their place that reads as it is. The last output has no inverted place. So the
    runs have 26, 26, 32 and 32 places, as those of the stored map have, and a result of the twin has the layout of
    the board's."""
    out = []
    for k in range(4):
        w, up = k // 2, 16 * (k % 2)
        for a in range(32):
            second = (a % 2 == 0 and a != 0) or a == 31
            bit = up + (0 if a in (0, 31) else a // 2 if second else (a + 1) // 2)
            out.append((a, k, B[1] if second else B[3], 10 + w, bit, 0))
            if a == 31:
                continue
            if a in LEFT:
                out.append((a, k, B[2], 30 + w, bit, 1))
            else:
                out.append((a, k, B[0] if second else B[2], 20 + w, bit, 1))
        out.append((0, 4 + k, B[2], 25 + w, up, 1))
    return out


def as_map(cells) -> dict:
    return {"entries": [dict({"address": f"{far:#010x}/{w}/{b}", "cell": 32 * (m % 4) + a, "inverted": bool(inv)}, **({stc.MARKED: {"reads": 1}} if m >= 4 else {}))
                        for a, m, far, w, b, inv in cells]}


SRL_CELLS = srl_cells()
SRL_MAP = as_map(SRL_CELLS)
# the four runs of the made-up map, by the rule: (address, word, places, cells left out, the address after, whether that is in another column)
LEFT_0, LEFT_1 = [a + 32 * k for k in (0, 1) for a in LEFT], [a + 32 * k for k in (2, 3) for a in LEFT]
MADE_UP = [(B[1], 10, 26, LEFT_0, B[2], False), (B[1], 11, 26, LEFT_1, B[2], False), (B[3], 10, 32, [], AFTER, True), (B[3], 11, 32, [], AFTER, True)]
RUNS = len(MADE_UP)


def plan(part: str, k: int = 0, srl_map: dict = SRL_MAP) -> dict:
    return ste.plan(part, k, DESIGN, CENSUS, RAM_MAP, srl_map)


def uniform_frames(cells=None) -> dict:
    """What a run that shifts 32 zeros in, then 32 ones, and only reads delivers of every frame of the made-up device."""
    def make():
        out = {"from": ["made up"]}
        for part, i in ((ZERO, 0), (ONE, 1)):
            states = st24.find_run()[i:i + 1]
            e = st24.accesses(states, DESIGN)
            r = T9.Run(states=states, entries=e, reads=WHOLE, cells=CELLS, srl_cells=SRL_CELLS if cells is None else cells, shifts=True, w19=st9.may_write(e, DESIGN))
            assert r.status == 1, hex(r.status)
            out[part] = {int(far, 16): words for far, words in s4_judge.frames_of_state_0(r.words).items()}
        return out
    return once(("frames of the made-up device, registers all zero and all one, 4.4e", None if cells is None else tuple(cells)), make)


def known(**over) -> dict:
    kn = dict(DESIGN, census=CENSUS, ram_map=RAM_MAP, srl_map=SRL_MAP, registers_under_s2a=dict(H.UNDER), cor1_in_s4_0=H.COR1, frames_uniform=uniform_frames())
    kn.update(over)
    return {a: b for a, b in kn.items() if b is not None}


def twin(part: str, k: int = 0, srlw: str = "", fault: str = "", bit5: bool = True, entries=None, wblk=None, p: dict | None = None, cells=None, **more) -> tuple[dict, T.Run]:
    p = plan(part, k) if p is None else p
    return p, T.Run("x", fault=fault, entries=p["entries"] if entries is None else entries, wblk=p["wblk"] if wblk is None else wblk, reads=p["reads"],
                    cells=CELLS, srl_cells=SRL_CELLS if cells is None else cells, bit5=bit5, shifts=True, srlw=srlw, **more)


def planned(p: dict, r: T.Run, entries=None, wblk=None) -> list[int]:
    return (list(r.params) + s2_2_shares.list_words(p["reads"]) + (p["acc"] if entries is None else st9.acc_words(entries, DESIGN))
            + (p["wblk"] if wblk is None else wblk))


def judged(part: str, k: int, p: dict, r: T.Run, kn: dict | None = None, words=None, plan_words=None) -> dict:
    return JE.judge_run(r.words if words is None else words, known() if kn is None else kn, planned(p, r) if plan_words is None else plan_words, part, k)


def clean(part: str, k: int = 0, srlw: str = "") -> tuple[dict, T.Run, dict]:
    """A run of the twin with no fault, under one of the things a write to a place may do, and its verdict."""
    def make():
        p, r = twin(part, k, srlw)
        return p, r, judged(part, k, p, r)
    return once(("clean 4.4e", part, k, srlw), make)


def tampered(part: str, change, k: int = 0, srlw: str = "", kn: dict | None = None) -> dict:
    """The verdict on a clean run's words with something changed: `change(words, r)` changes them in place."""
    p, r, _ = clean(part, k, srlw)
    words = list(r.words)
    change(words, r)
    return judged(part, k, p, r, kn=kn, words=words)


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


def log_of(p: dict, r: T.Run) -> list[tuple[int, int]]:
    return [(r.words[LOG + 2 * k], r.words[LOG + 2 * k + 1]) for k in range(len(p["log"]))]


def readings(p: dict, r: T.Run, name: str, write: bool = False) -> list[int]:
    """Where in the log the accesses to a register of the design stand: its reads, or its writes."""
    at = st9.registers(DESIGN)[name]
    return [k for k, (word, _) in enumerate(log_of(p, r)) if word & ~3 == at and bool(word & 1) == write]


def real() -> tuple[dict, dict, dict, dict]:
    return once("the stored documents, 4.4e", lambda: (json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text()),
                                                       json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text())))


def at(p: dict) -> tuple[int, int, int]:
    return (p["address"], p["word"], p["bit"])


def moved(change) -> list[tuple]:
    """The made-up places with some of them elsewhere: `change(place)` gives the place, another, or None to drop it."""
    return [c for c in (change(c) for c in SRL_CELLS) if c is not None]


# a map that has the inverted places of outputs 6, 14 and 22 in the first frame — where the twin does not have them
ELSEWHERE = as_map(moved(lambda c: (c[0], c[1], B[0], c[3], c[4], c[5]) if c[5] and c[1] < 4 and c[0] in LEFT else c))


class TheRule(unittest.TestCase):
    def test_the_four_runs_on_the_stored_map(self):
        design, census, ram_map, srl_map = real()
        runs = ste.runs(census, srl_map)
        self.assertEqual([(r["run"], r["address"], r["word"], len(r["places"]), [p["cell"] for p in r["left_out"]], r["next"], r["column_after"] is not None) for r in runs],
                         [(0, 0x1821, 40, 26, [7, 15, 23, 39, 47, 55], 0x1822, False), (1, 0x1821, 41, 26, [71, 79, 87, 103, 111, 119], 0x1822, False),
                          (2, 0x1823, 40, 32, [], 0x1880, True), (3, 0x1823, 41, 32, [], 0x1880, True)])
        self.assertEqual(len(runs), JE.RUNS)
        by_cell = stc.places_of(srl_map)
        every = [p for x in by_cell.values() for p in x]
        plain = {at(p) for p in every if not p["inverted"]}
        taken = [at(p) for r in runs for p in r["places"]]
        left = [at(p) for r in runs for p in r["left_out"]]
        self.assertEqual((len(every), len(plain), len(taken), len(left), len(set(taken) | set(left))), (256, 128, 116, 12, 128))
        self.assertEqual(set(taken) | set(left), plain, "every place that reads as it is is in a run or left out by the rule, and no inverted one")
        for r in runs:
            cells = [p["cell"] for p in r["places"]]
            self.assertEqual(cells, sorted(cells), "in the order of the cells' numbers")
            self.assertEqual({(p["address"], p["word"], p["inverted"]) for p in r["places"] + r["left_out"]}, {(r["address"], r["word"], False)})
            self.assertEqual(r["mask"], sum(1 << p["bit"] for p in r["places"]))
            self.assertEqual({p["register"] for p in r["places"]}, {0, 1} if r["word"] == 40 else {2, 3})
            for p in r["places"]:
                self.assertEqual(p["flip"], r["word"] << 8 | p["bit"])
                self.assertEqual(sorted(at(q) for q in p["others"]), sorted(at(q) for q in by_cell[p["cell"]] if at(q) != at(p)))
                self.assertFalse({q["address"] for q in p["others"]} & {r["address"], r["next"]}, "no other place of the cell in the two frames of reading C")
            for p in r["left_out"]:
                self.assertEqual([(q["address"], q["inverted"]) for q in p["others"]], [(r["next"], True)], "its inverted place is in the frame after")
        # section 64, point 15: the place of cell 0 that reads as it is, which S4.4c left unwritten, is in run 2
        zero = next(p for p in runs[2]["places"] if p["cell"] == 0)
        self.assertEqual((at(zero), [(at(q), q["inverted"]) for q in zero["others"]]), ((0x1823, 40, 15), [((0x1822, 40, 14), True), ((0x1822, 40, 15), True)]))
        # the cells with one place only are in the first two runs, two in each
        self.assertEqual([[p["cell"] for p in r["places"] if not p["others"]] for r in runs], [[31, 63], [95, 127], [], []])

    def test_the_numbers_of_a_run_on_the_stored_map(self):
        design, census, ram_map, srl_map = real()
        numbers = {0: (52, 11400, 11343, 24, 72, 344, 187886), 1: (52, 11400, 11343, 24, 72, 344, 187886),
                   2: (64, 13752, 13683, 34, 100, 434, 235766), 3: (64, 13752, 13683, 34, 100, 434, 235766)}
        for part in ste.PARTS:
            for k in range(4):
                p = ste.plan(part, k, design, census, ram_map, srl_map)
                self.assertEqual((p["writes"], len(p["entries"]), len(p["log"]), len(p["reads"]), sum(n for _, n in p["reads"]), p["records"], p["result_words"]), numbers[k], (part, k))
                self.assertEqual((p["may_write"], p["part"], p["value"], p["run"], p["runs"]), (0x01101000, part, ste.VALUE[part], k, 4))
                self.assertEqual(len(p["log"]), JE.LOG_ACCESSES[k], "the judge's layout has room for the log of this run, and no more")
                self.assertLessEqual(p["result_words"], st.RESULT_MAX_WORDS)
                self.assertEqual({q["bit_before"] for q in p["places"]}, {ste.VALUE[part]}, "a place that reads as it is holds the part's value")
                self.assertEqual(any(far <= 0x1880 < far + n for far, n in p["reads"]), k >= 2, "the column after is read where the address after lies in it")
                self.assertEqual(p["reads"][:24], st.reads(st.UP, census, ram_map, srl_map))
        self.assertEqual(len(JE.LOG_ACCESSES), JE.RUNS)

    def test_the_runs_on_the_made_up_map(self):
        runs = ste.runs(CENSUS, SRL_MAP)
        self.assertEqual([(r["address"], r["word"], len(r["places"]), [p["cell"] for p in r["left_out"]], r["next"], r["column_after"] is not None) for r in runs], MADE_UP)
        self.assertEqual([r["mask"] for r in runs], [0xF777F777, 0xF777F777, 0xFFFFFFFF, 0xFFFFFFFF])
        self.assertEqual([r["run"] for r in runs], [0, 1, 2, 3])
        self.assertEqual([p["cell"] for p in runs[0]["places"]][:5] + [p["cell"] for p in runs[0]["places"]][-2:], [2, 4, 8, 10, 12, 62, 63])
        self.assertEqual(sorted(AFTER + j for j in range(3)), sorted(runs[2]["column_after"])[:3], "the column in which the address after lies")
        p = plan(ZERO, 2)
        self.assertTrue(any(far <= AFTER < far + n for far, n in p["reads"]))
        self.assertFalse(any(far <= AFTER < far + n for far, n in plan(ZERO, 0)["reads"]))
        self.assertEqual(p["write"], {"address": B[3], "next": AFTER, "word": 10, "mask": 0xFFFFFFFF, "column_after": runs[2]["column_after"]})

    def test_a_place_with_another_place_of_its_cell_in_the_frame_itself_is_left_out(self):
        same = as_map(moved(lambda c: (2, 0, B[1], 40, 0, 1) if c[:2] == (2, 0) and c[5] else c))
        runs = ste.runs(CENSUS, same)
        self.assertEqual(([p["cell"] for p in runs[0]["left_out"]], len(runs[0]["places"])), ([2] + LEFT_0, 25))
        self.assertEqual(runs[0]["mask"], 0xF777F777 & ~2)
        far = ste.runs(CENSUS, ELSEWHERE)                # and with the inverted places two frames away, none is
        self.assertEqual([(len(r["places"]), r["left_out"]) for r in far], [(32, [])] * 4)

    def test_the_names_of_the_sets(self):
        self.assertEqual([ste.set_name(part, k) for part in ste.PARTS for k in range(4)],
                         ["s4_4ez0", "s4_4ez1", "s4_4ez2", "s4_4ez3", "s4_4eo0", "s4_4eo1", "s4_4eo2", "s4_4eo3"])
        self.assertEqual(list(JE.SETS), [ste.set_name(part, k) for part in ste.PARTS for k in range(4)])
        for part, k in (("two", 0), (ZERO, -1), (ZERO, True), (ZERO, "1"), (ONE, 1.0)):
            with self.assertRaisesRegex(ValueError, "no run .* of a part"):
                ste.set_name(part, k)
        self.assertEqual((ste.PARTS, ste.VALUE, ste.STATES), (("zero", "one"), {"zero": 0, "one": 1}, ("the base", "the places", "after")))
        self.assertEqual((ste.the_outputs(ZERO), ste.the_outputs(ONE)), ([0] * 32, [15] * 32))

    def test_what_is_refused(self):
        with self.assertRaisesRegex(ValueError, "the stored map has no place that reads an output as it is"):
            ste.runs(CENSUS, as_map([c for c in SRL_CELLS if c[5]]))
        # every place of a word with its inverted place in the frame after: a run with no place
        def beside(c):
            a, k, far, w, b, inv = c
            if k in (2, 3) and far == B[0] and inv:
                return (a, k, B[2], 31, b, 1)
            return c
        all_left = moved(beside) + [(31, k, B[2], 31, 16 * (k % 2), 1) for k in (2, 3)]
        with self.assertRaisesRegex(ValueError, "the rule leaves out every place of word 11 of 0x00000b03: a run with no place"):
            ste.runs(CENSUS, as_map(all_left))
        last = max(s2_2_shares.layout(CENSUS)["block0"])
        with self.assertRaisesRegex(ValueError, f"the census has no address of block type 0 after {last:#010x}"):
            ste.runs(CENSUS, {"entries": [{"address": f"{last:#010x}/10/0", "cell": 0, "inverted": False}]})
        for k in (4, -1, True, "0", None):
            with self.assertRaisesRegex(ValueError, "a part has 4 runs, 0 to 3; .* is none of them"):
                plan(ZERO, k)
        with self.assertRaisesRegex(ValueError, "S4.4e has no part 'two'"):
            plan("two", 0)
        with self.assertRaisesRegex(ValueError, "S4.4e has no part 'two'"):
            ste.states("two", [{}])
        with self.assertRaisesRegex(ValueError, "S4.4e has no part 'two'"):
            ste.the_outputs("two")
        with self.assertRaisesRegex(ValueError, "a run with no place"):
            ste.states(ZERO, [])
        for n in (0, -1, True, 1.0):
            with self.assertRaisesRegex(ValueError, "a run with no place"):
                ste.accesses(ZERO, DESIGN, n)
        with self.assertRaisesRegex(ValueError, "twice"):
            ste.runs(CENSUS, {"entries": SRL_MAP["entries"] + SRL_MAP["entries"][:1]})

    def test_a_result_that_would_not_fit_is_refused(self):
        real_ = st.RESULT_MAX_WORDS
        p = plan(ZERO, 2)
        try:
            st.RESULT_MAX_WORDS = p["result_words"]
            self.assertEqual(plan(ZERO, 2)["result_words"], p["result_words"])
            st.RESULT_MAX_WORDS = p["result_words"] - 1
            with self.assertRaisesRegex(ValueError, f"the result would have {p['result_words']} words; its area holds {p['result_words'] - 1}"):
                plan(ZERO, 2)
        finally:
            st.RESULT_MAX_WORDS = real_


class TheLists(unittest.TestCase):
    def walk(self, part: str, k: int = 0) -> list[tuple]:
        """The list of accesses as what it does, piece by piece: ("shift", n), ("readings", held), ("frames",),
        ("end",), ("write", entry) — every entry of the list taken up, each held to what it must be."""
        reg = st9.registers(DESIGN)
        e = plan(part, k)["entries"]
        word_in = 15 if part == ONE else 0
        ram, out, i, shifts = st9.base(), [], 0, 0
        while i < len(e):
            kind, a, v = e[i]
            if (kind, a) == (st.A_WRITE, reg["SRL_DATA"]):
                n = 0
                while i < len(e) and e[i] == (st.A_WRITE, reg["SRL_DATA"], word_in):
                    n, i = n + 1, i + 1
                self.assertGreater(n, 0, "a shift of something other than the part's value")
                shifts += n
                out.append(("shift", n))
            elif kind == st.A_MARK:
                out.append(("frames",) if v == st.MARK_FRAMES else ("end",) if v == st.MARK_END else ("write", v >> 8))
                self.assertEqual(a, 0)
                if out[-1][0] == "write":
                    self.assertEqual(e[i], st.mark_write(v >> 8))
                i += 1
            else:
                want = [x for a_ in range(64) for x in ((st.A_WRITE, reg["RAM_ADDR"], a_), (st.A_EXPECT, reg["RAM_DATA"], ram[a_]))]
                self.assertEqual(e[i:i + 128], want, f"entry {i}: the RAM at every address, held to what the design loads")
                held = e[i + 129][0] == st.A_EXPECT
                want = [x for a_ in range(32) for x in ((st.A_WRITE, reg["SRL_ADDR"], a_), (st.A_EXPECT, reg["SRL_DATA"], word_in) if held else (st.A_READ, reg["SRL_DATA"], 0))]
                self.assertEqual(e[i + 128:i + 192], want, f"entry {i + 128}: the shift registers at every address")
                self.assertEqual(e[i + 192:i + 195], [(st.A_EXPECT, reg["WRITES"], shifts << 16), (st.A_READ, reg["COUNT"], 0), (st.A_READ, reg["COUNT"], 0)])
                out.append(("readings", held))
                i += 195
        return out

    def test_the_accesses_of_both_parts_entry_by_entry(self):
        for part in ste.PARTS:
            for k, n in ((0, 26), (2, 32)):
                want = [("shift", 32), ("readings", True), ("frames",), ("readings", True), ("end",), ("readings", True)]
                for j in range(n - 1):
                    want += [("write", 2 * j), ("readings", False), ("write", 2 * j + 1), ("readings", False)]
                want += [("write", 2 * n - 2), ("readings", False), ("frames",), ("readings", False), ("end",)]
                want += [("readings", False), ("write", 2 * n - 1), ("readings", False), ("frames",), ("readings", False), ("end",)]
                self.assertEqual(self.walk(part, k), want, (part, k))
                self.assertEqual(len(plan(part, k)["entries"]), 32 + 195 * (2 * n + 6) + 2 * n + 6)
        self.assertEqual(plan(ZERO, 0)["entries"], plan(ZERO, 1)["entries"], "the list of accesses is the part's and the number of places': the run's own is the block")
        self.assertNotEqual(plan(ZERO, 0)["entries"], plan(ONE, 0)["entries"])

    def test_the_states_the_write_list_and_the_block(self):
        self.assertEqual(ste.states(ZERO, [{}] * 5), [{"name": "the base", "shifts": 32, "writes": 0, "turned": None}, {"name": "the places", "shifts": 32, "writes": 9, "turned": 4},
                                                     {"name": "after", "shifts": 32, "writes": 1, "turned": None}])
        for part in ste.PARTS:
            for k, (far, word, n, left, after, beyond) in enumerate(MADE_UP):
                p = plan(part, k)
                wlist = [(far, q["flip"]) for q in p["places"] for _ in range(2)]
                self.assertEqual((p["write_list"], p["writes"], len(p["places"]), [q["cell"] for q in p["left_out"]]), (wlist, 2 * n, n, left), (part, k))
                self.assertEqual({f >> 8 for _, f in wlist}, {word})
                self.assertEqual(p["wblk"], st.write_block([far], [(far, word, sum(1 << q["bit"] for q in p["places"]))], wlist))
                self.assertEqual(p["states"], ste.states(part, p["places"]))
                self.assertEqual(p["records"], 2 + 2 * st.REGS + 3 * len(p["reads"]) + st.WRITE_RECORDS * 2 * n)
                self.assertEqual(p["may_write"], st9.may_write(p["entries"], DESIGN))
                self.assertEqual(p["log"], st9.planned_log(p["entries"], DESIGN))
                self.assertEqual(p["acc"], st9.acc_words(p["entries"], DESIGN))
                self.assertEqual(p["hdr"], 64 + st.FIXED_BLOCK + 2 * len(p["log"]))
                self.assertEqual(p["result_words"], st.result_words(3, len(p["reads"]), len(p["log"]), 2 * n))
                self.assertEqual([q["bit_before"] for q in p["places"]], [ste.VALUE[part]] * n)

    def test_the_command_prints_the_eight_runs(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(ste.main(["s4_4e_states.py"]), 0)
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 8)
        self.assertEqual(lines[0], "s4_4ez0: the registers all zero; 0x00001821 word 40, 26 places (cells 4 to 63), left out: cells [7, 15, 23, 39, 47, 55], 52 writes, "
                                   "0x00001822 after it; 11400 entries (11343 accesses), 24 reads a state (72 frames), may write 0x01101000, 344 records, "
                                   "result 187886 words (751544 bytes)")
        self.assertEqual(lines[6], "s4_4eo2: the registers all one; 0x00001823 word 40, 32 places (cells 0 to 59), none left out, 64 writes, 0x00001880 after it — in the "
                                   "column after; 13752 entries (13683 accesses), 34 reads a state (100 frames), may write 0x01101000, 434 records, "
                                   "result 235766 words (943064 bytes)")


class TheSets(unittest.TestCase):
    def setUp(self) -> None:
        H9.prepared()

    def test_the_eight_sets_are_the_plans(self):
        design, census, ram_map, srl_map = real()
        self.assertEqual({n for n, m in s1a_run.STAGES.items() if "s4_4e" in m}, set(JE.SETS))
        for name, layout in JE.SETS.items():
            with self.subTest(set=name):
                exp = json.loads(s1a_run.STAGES[name]["expected"].read_text())
                p = ste.plan(layout.KIND, layout.RUN, design, census, ram_map, srl_map)
                par = [int(w, 16) for w in exp["params"]]
                self.assertEqual((par[2], par[7], par[16], par[18], par[19], par[20]), (10, 3, len(p["reads"]), len(p["entries"]), p["may_write"], p["writes"]))
                self.assertEqual(par[s1a_run.P_COR1], 0, "the word for COR1 is filled in at run time")
                self.assertEqual([int(w, 16) for w in exp["list"]], s2_2_shares.list_words(p["reads"]))
                self.assertEqual([int(w, 16) for w in exp["acc"]], p["acc"])
                self.assertEqual([int(w, 16) for w in exp["wblk"]], p["wblk"])
                self.assertEqual((exp["records"], exp["result_words"]), (p["records"], p["result_words"]))
                self.assertEqual(exp["pl_design"]["card_name"], "s2a.bit")
                self.assertEqual(exp["console"][1], "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"]))
                m = s1a_run.STAGES[name]
                self.assertIs(m["judge"], layout)
                self.assertEqual((m["s4"], m["s4_4e"], m["s4_0"], m["census"]), (layout.KIND, layout.RUN, s1a_run.S4_0_VERDICT, s2_2_shares.CENSUS))
                for other in ("s4_3", "s4_4", "s4_4c", "fours"):
                    self.assertNotIn(other, m, "nothing of another step is asked of these runs")
                self.assertEqual((layout.STAGE, layout.REC, layout.HDR, layout.MAX_RECORDS, layout.PCFG_DONE, layout.ERR_MASK, layout.LOG_ACCESSES),
                                 (10, 480, 80 + 2 * JE.LOG_ACCESSES[layout.RUN], (st.RESULT_MAX_WORDS - 80 - 2 * JE.LOG_ACCESSES[layout.RUN]) // 480,
                                  s4_judge.PCFG_DONE, s4_judge.ERR_MASK, len(p["log"])))
                self.assertEqual(layout.HDR, p["hdr"])
                self.assertGreaterEqual(layout.MAX_RECORDS, p["records"])
                self.assertLessEqual(p["result_words"], layout.HDR + layout.MAX_RECORDS * layout.REC)
                same = sorted(other for other, x in s1a_run.STAGES.items() if (x["judge"].HDR, x["judge"].REC) == (layout.HDR, layout.REC))
                self.assertEqual(same, sorted([ste.set_name(part, k) for part in ste.PARTS for k in ((0, 1) if layout.RUN < 2 else (2, 3))]
                                              + ([] if layout.RUN < 2 else [ste.set_name(ZERO, k) for k in (6, 7, 8, 9)])),
                                 "two runs of each part have one layout — and with runs 2 and 3 the four runs of round 2 that write 32 places each, which "
                                 "have as many accesses — and no set of another step has it: the run script takes a result for the run it made")
        self.assertEqual(json.loads(s1a_run.STAGES["s4_4ez0"]["expected"].read_text())["stage"],
                         "S4.4e, round 1, run 0 with the registers all zero: 32 shifts, then the 26 places of word 40 of 0x00001821 that the rule takes, each turned "
                         "over by a write and turned back by a second")
        self.assertEqual(json.loads(s1a_run.STAGES["s4_4eo3"]["expected"].read_text())["stage"],
                         "S4.4e, round 1, run 3 with the registers all one: 32 shifts, then the 32 places of word 41 of 0x00001823 that the rule takes, each turned "
                         "over by a write and turned back by a second")

    def test_what_the_run_script_gives_the_judge(self):
        design, census, ram_map, srl_map = real()
        for name in ("s4_4ez0", "s4_4eo3"):
            kn = s1a_run.known_for(name)
            self.assertEqual(sorted(kn["frames_uniform"]), ["from", "one", "zero"])
            self.assertEqual((len(kn["frames_uniform"]["zero"]), len(kn["frames_uniform"]["one"])), (3864, 3864), name)
            self.assertEqual(kn["frames_uniform"]["from"], [f"evidence/s2_4_17A6_2026-11-23/run{k:02d}" for k in range(8)])
            self.assertEqual((kn["census"], kn["ram_map"], kn["srl_map"]), (census, ram_map, srl_map))
            self.assertEqual((kn["cor1_in_s4_0"], sorted(kn["registers_under_s2a"])), ("0x00000000", ["COR0", "CTL0", "IDCODE", "STAT"]))
            for other in ("frames_in_s2_2", "frames_of_s2_3_state_0", "frames_all_zero", "frame_after_in_s2_2"):
                self.assertNotIn(other, kn)
            exp = s1a_run.set_of(name)
            self.assertEqual((exp["params"][s1a_run.P_COR1], exp["cor1"]), ("00000000", {"word": "00000000", "from": "evidence/s4_0_17A6/run/verdict.json"}))
        self.assertNotIn("frames_uniform", s1a_run.known_for("s4_4c1"))
        sets, knowns = CH.the_part(ONE)
        self.assertEqual(([s["stage"][:22] for s in sets], len(knowns), CH.RUNS), ([f"S4.4e, round 1, run {k} " for k in range(4)], 4, 4))
        self.assertEqual(CH.whole(sets, knowns), "")

    def test_the_judge_s_own_command(self):
        """`s4_4e_judge.py <result.bin> zero|one <run>`: here with the made-up device's sets in the place of the board's."""
        d = Path(scratch_dirs.mkdtemp(prefix="smj44e_"))
        p, r, _ = clean(ONE, 3)
        (d / "result.bin").write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
        (d / "odd.bin").write_bytes(b"\0" * 9)

        def run(*argv) -> tuple[int, str]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = JE.main(["s4_4e_judge.py", *argv])
            return rc, out.getvalue()
        res = str(d / "result.bin")
        for argv in ((), (res, "one"), (res, "place", "1"), (res, "one", "4"), (res, "one", "-1"), (res, "zero", "x"), (res, "zero", "²"), (res, "one", "1", "more")):
            rc, out = run(*argv)
            self.assertEqual((rc, out), (2, JE.__doc__ + "\n"), argv)
        self.assertEqual(run(str(d / "odd.bin"), "one", "1"), (2, "the result is not a whole number of words\n"))
        rc, out = run(str(d / "none.bin"), "one", "1")
        self.assertEqual((rc, out[:28]), (2, "the result cannot be read: ["))
        real_ = s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words
        try:                                                # a set that is not built, a stored run of S2.4 that is refused
            for raised in (FileNotFoundError("no such set"), ValueError("a stored run of S2.4, part 1, is no passing run")):
                def refuse(name, raised=raised):
                    raise raised
                s1a_run.known_for, s1a_run.set_of = refuse, real_[1]
                self.assertEqual(run(res, "one", "3"), (2, f"the run's set and what is known for it cannot be had: {raised}\n"))
                s1a_run.known_for, s1a_run.set_of = (lambda name: known()), refuse
                self.assertEqual(run(res, "one", "3"), (2, f"the run's set and what is known for it cannot be had: {raised}\n"))
        finally:
            s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words = real_
        asked: list[str] = []
        s1a_run.known_for = lambda name: asked.append(name) or known()
        s1a_run.set_of = lambda name: asked.append(name) or name
        s1a_run.planned_words = lambda name: planned(p, r)
        try:
            rc, out = run(res, "one", "3")
            self.assertEqual((rc, json.loads(out)["verdict"], json.loads(out)["run"]["run"], asked), (0, "PASS", 3, ["s4_4eo3", "s4_4eo3"]))
            rc, out = run(res, "one", "2")
            self.assertEqual((rc, json.loads(out)["verdict"], json.loads(out)["run"]["run"]), (1, "FAIL", 2), "the result of run 3, judged as run 2")
            self.assertIn("the write block is not the one the step has for this run: one address, one place with the mask of the bits written, each place's flip twice",
                          json.loads(out)["problems"])
            rc, out = run(res, "zero", "0")
            self.assertEqual((rc, json.loads(out)["run"]["part"], asked[-1]), (1, "zero", "s4_4ez0"))
        finally:
            s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words = real_


class TheFramesStored(unittest.TestCase):
    """Every frame of block type 0 with the registers all zero and all one, from the raw words of the stored runs of S2.4, part 1."""

    def copy_of(self, *runs: str) -> Path:
        root = Path(scratch_dirs.mkdtemp(prefix="sms24e_"))
        for name in runs:
            shutil.copytree(ste.STORED / name, root / name)
        return root

    def test_every_frame_of_block_type_0_in_both_and_they_differ_in_the_places_of_the_map(self):
        got = once("stored uniform, the real ones", lambda: JE.stored_uniform(ste.STORED))
        design, census, ram_map, srl_map = real()
        block0 = s2_2_shares.layout(census)["block0"]
        self.assertEqual(sorted(got), ["from", "one", "zero"])
        self.assertEqual((sorted(got[ZERO]), sorted(got[ONE])), (sorted(block0), sorted(block0)))
        self.assertEqual({len(f) for part in ste.PARTS for f in got[part].values()}, {FRAME})
        self.assertEqual(got[ZERO], s4_4c_judge.stored_all_zero(stc.ALL_ZERO)["frames"], "all zero is what S4.4c and S4.4d were held to")
        self.assertEqual(got["from"], [f"evidence/s2_4_17A6_2026-11-23/run{k:02d}" for k in range(8)])
        places = [q for x in stc.places_of(srl_map).values() for q in x]
        for part in ste.PARTS:                           # every place of the map: an output of the part's value read as it is, or inverted
            self.assertEqual({(got[part][q["address"]][q["word"]] >> q["bit"] & 1) == ste.VALUE[part] ^ int(q["inverted"]) for q in places}, {True}, part)
        differ = sorted((far, w, b) for far in block0 for w, b in s4_4c_judge.bits_between(got[ZERO][far], got[ONE][far]))
        self.assertEqual(differ, sorted(at(q) for q in places), "the two differ in the 256 places of the map and in nothing else")
        self.assertEqual(sorted({far for far, _, _ in differ}), [0x1820, 0x1821, 0x1822, 0x1823])
        self.assertEqual(ste.STORED, stc.ALL_ZERO)

    def test_what_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no stored run of S2.4, part 1, in"):
            JE.stored_uniform(Path(scratch_dirs.mkdtemp(prefix="sms24e_")))
        root = self.copy_of("run07")
        whole = JE.stored_uniform(root)
        self.assertEqual((len(whole[ZERO]), len(whole[ONE])), (sum(n for _, n in s2_2_shares.shares(real()[1])[7]),) * 2)
        self.assertEqual(whole["from"], [str(root / "run07")], "a directory outside the tree is named whole")
        (root / "run06").mkdir()                         # a directory with no list is no run
        (root / "run5").mkdir()                          # and one that is not named as a run is none
        shutil.copy(root / "run07" / "list.bin", root / "run5" / "list.bin")
        self.assertEqual(len(JE.stored_uniform(root)["from"]), 1)
        raw = bytearray((root / "run07" / "result.bin").read_bytes())
        rec = json.loads((root / "run07" / "run.json").read_text())
        self.assertEqual(rec["stage"], "s2_4f")

        def with_result(data: bytes, **over) -> None:
            (root / "run07" / "result.bin").write_bytes(data)
            (root / "run07" / "run.json").write_text(json.dumps(dict(rec, **over)))

        def with_words(words: list[int]) -> None:
            data = struct.pack("<%dI" % len(words), *words)
            with_result(data, board_crc32=f"{zlib.crc32(data) & 0xFFFFFFFF:08x}")

        refused = r"a stored run of S2.4, part 1 \(.*run07\) is no passing run of that part, or its result is not the board's"
        with_result(bytes(raw), verdict="FAIL")
        with self.assertRaisesRegex(ValueError, refused):
            JE.stored_uniform(root)
        with_result(bytes(raw), stage="s2_4c")           # a run of another part of S2.4
        with self.assertRaisesRegex(ValueError, refused):
            JE.stored_uniform(root)
        with_result(bytes(raw[:-4]) + bytes([raw[-4] ^ 1]) + bytes(raw[-3:]))
        with self.assertRaisesRegex(ValueError, refused):
            JE.stored_uniform(root)
        with_result(bytes(raw) + b"\0", board_crc32=f"{zlib.crc32(bytes(raw) + bytes(1)) & 0xFFFFFFFF:08x}")
        with self.assertRaisesRegex(ValueError, refused):
            JE.stored_uniform(root)
        with_result(b"\0" * 28, board_crc32=f"{zlib.crc32(bytes(28)) & 0xFFFFFFFF:08x}")
        with self.assertRaisesRegex(ValueError, "has no header"):
            JE.stored_uniform(root)
        words = list(struct.unpack("<%dI" % (len(raw) // 4), bytes(raw)))
        hdr, n = words[7], words[3]
        reads = [i for i in range(n) if words[hdr + i * REC + 1] == 0 and words[hdr + i * REC + 2] == 0 and words[hdr + i * REC + 15] < 0x100]
        not_three = r"does not have 0x[0-9a-f]{8} read in three states, the same in the first and the last"
        for i, what in ((reads[-1], "the last state"), (reads[0], "the first state")):       # a frame that is not the same in the first state and the last
            changed = list(words)
            changed[hdr + i * REC + DATA + FRAME + 5] ^= 1
            with_words(changed)
            with self.assertRaisesRegex(ValueError, not_three, msg=what):
                JE.stored_uniform(root)
        middle = reads[len(reads) // 3]                  # the same change in the state between: that is the frame with the registers all one
        changed = list(words)
        changed[hdr + middle * REC + DATA + FRAME + 5] ^= 1
        with_words(changed)
        got = JE.stored_uniform(root)
        far = words[hdr + middle * REC]
        self.assertEqual((got[ZERO], got[ONE][far][5] ^ 1, {k: v for k, v in got[ONE].items() if k != far}),
                         (whole[ZERO], whole[ONE][far][5], {k: v for k, v in whole[ONE].items() if k != far}))
        changed = list(words)                            # a record that is no read of the list — made into one of another kind: its frames are then read in two states
        changed[hdr + reads[-1] * REC + 1] = 1
        with_words(changed)
        with self.assertRaisesRegex(ValueError, not_three):
            JE.stored_uniform(root)
        changed = list(words)                            # and made into a reading of a write, which is no read of the list either
        changed[hdr + reads[-1] * REC + 15] = 0x100
        with_words(changed)
        with self.assertRaisesRegex(ValueError, not_three):
            JE.stored_uniform(root)
        first = words[hdr + reads[0] * REC]              # a frame read in one state only
        changed = list(words)
        for i in reads[1:]:
            if changed[hdr + i * REC] == first:
                changed[hdr + i * REC + 2] = 0xA01
        with_words(changed)
        with self.assertRaisesRegex(ValueError, f"does not have {first:#010x} read in three states"):
            JE.stored_uniform(root)
        with_result(bytes(raw))                          # the same run twice
        shutil.copytree(root / "run07", root / "run08")
        with self.assertRaisesRegex(ValueError, r"two stored runs of S2.4, part 1, read 0x[0-9a-f]{8}"):
            JE.stored_uniform(root)


def said_run(v: dict) -> tuple:
    run = v["run"]
    return (v["verdict"], v["problems"], run["went_through"], run["places_asked"], run["places_as_said"], run["places_not_as_said"],
            run["the_frames_with_the_last_place_turned_over_are_as_said"], run["every_place_as_said"], run["bit_5_as_said"], run["a_named_outcome"])


def own(place: dict) -> dict:
    return {"register": place["register"], "output": place["output"], "cell": place["cell"], "seen_from_the_place": "the output itself"}


NOT_READ = "turned over, the design did not read its output otherwise than the part's value"
READ_OTHER = "turned over, the design read {n} other output(s) otherwise than the part's value"
STAYED = "after the second write the design read {n} output(s) otherwise than the part's value"
NOT_KEPT = "before the second write the place reads as it did before the first: it did not keep the write"
C_FIRST = "after the first write the two frames of reading C are not the stored ones but for the place"
C_SECOND = "after the second write the two frames of reading C are not the stored ones"
STOP = "the run stopped at reading C of write {w} (cell {cell}): {n} bit(s) of the two frames are not what was sent, {place} — a finding section 63 names for this " \
       "round, and a stop: nothing was written after it, and the board is to be switched off and on"
AMONG, AS_SENT = "the place itself among them", "and the place itself is as sent"


class OnTheTwin(unittest.TestCase):
    """Runs of the twin over the made-up device, under each thing a write to a place may do."""

    def test_a_clean_run_of_each_part_and_every_place_is_as_said(self):
        for part in ste.PARTS:
            for k, (far, word, n, left, after, beyond) in enumerate(MADE_UP):
                with self.subTest(part=part, run=k):
                    p, r, v = clean(part, k)
                    value = ste.VALUE[part]
                    self.assertEqual(said_run(v), ("PASS", [], True, n, n, [], True, True, True, False))
                    run = v["run"]
                    self.assertEqual((run["step"], run["round"], run["part"], run["value"], run["run"], run["runs"], run["states"]),
                                     ("S4.4e", 1, part, value, k, 4, ["the base", "the places", "after"]))
                    self.assertEqual((run["address"], run["word"], run["address_after"], run["the_address_after_is_in_another_column"], run["left_out"]),
                                     (f"{far:#010x}", word, f"{after:#010x}", beyond, left))
                    self.assertEqual((run["places"], run["stopped_at_reading_c"], run["bit_5_said_of_every_record"]), ([q["cell"] for q in p["places"]], None, True))
                    self.assertEqual(len(v["table"]), n)
                    for j, (row, q) in enumerate(zip(v["table"], p["places"])):
                        last = j == n - 1
                        self.assertEqual((row["cell"], row["register"], row["output"], row["address"], row["inverted"], row["writes"], row["asked"], row["as_said"], row["not_as_said"]),
                                         (q["cell"], q["register"], q["output"], f"{far:#010x}/{word}/{q['bit']}", False, [2 * j, 2 * j + 1], True, True, []))
                        self.assertEqual(row["bit"], {"before_the_first_write": value, "after_the_first_write": 1 - value,
                                                      "before_the_second_write": [1 - value, 1 - value], "after_the_second_write": value})
                        over, back = (3, 2) if last else (1, 1)   # the last place is read before the frames, after them, and at the start of the state after
                        self.assertEqual(row["the_design_read_otherwise"], {"turned_over": [[own(q)]] * over, "after_the_second_write": [[]] * back,
                                                                            "sets_turned_over": over, "sets_after_the_second_write": back})
                        self.assertEqual(row["other_places_of_the_cell"], [f"{x['address']:#010x}/{x['word']}/{x['bit']}" + (" inverted" if x["inverted"] else "") for x in q["others"]])
                        w0, w1 = v["writes"][2 * j], v["writes"][2 * j + 1]
                        self.assertEqual(row["records"], {"first_write": w0["records"], "second_write": w1["records"]})
                    lastq = p["places"][-1]
                    self.assertEqual(v["frames"]["with_the_last_place_turned_over"], {"cell": lastq["cell"], "said_other_than_the_base": 1 + len(lastq["others"]),
                                                                                    "other_than_the_base": 1 + len(lastq["others"]), "as_said": True})
                    self.assertEqual([(s["name"], s["bits_other_than_the_base"]) for s in v["frames"]["states"]],
                                     [("the base", 0), ("the places", 1 + len(lastq["others"])), ("after", 0)])
                    self.assertEqual((v["frames"]["states_read"], v["frames"]["frames_a_state"], v["frames"]["against_the_base"], v["frames"]["stored_from"]),
                                     (3, sum(m for _, m in p["reads"]), 3 * sum(m for _, m in p["reads"]), ["made up"]))
                    self.assertEqual(sorted((int(x["frame"], 16), x["word"], x["bit"], x["cell"], x["what"]) for x in v["frames"]["states"][1]["listed"]),
                                     sorted([(far, word, lastq["bit"], lastq["cell"], "the place written")]
                                            + [(x["address"], x["word"], x["bit"], lastq["cell"], "another place of the output itself") for x in lastq["others"]]))
                    self.assertEqual((v["pl"]["shifts"], v["pl"]["sets_of_readings_of_the_registers"], v["pl"]["shifts_when_the_frames_of_each_state_are_read"],
                                      v["the_design_read"]["sets_of_readings"]), (32, 2 * n + 6, [32, 32, 32], 2 * n + 6))
                    self.assertEqual(v["registers_held_to"], dict(H.UNDER, COR1=H.COR1))
                    b = v["bit_5"]
                    # bit 5: three records a place — reading C of its first write, readings A and B of its second — and the read of the list that takes the last place in
                    self.assertEqual((len(b["said_to_show_after_records"]), b["nothing_said_of_records"], b["shown_where_it_was_said_quiet"], b["not_shown_where_it_was_said"],
                                      b["shown_where_nothing_was_said"], b["how_many_records_with_a_frame_other_than_stored"]), (3 * n + 1, [], [], [], [], 3 * n + 1))
                    self.assertEqual(len(b["records_with_a_frame_other_than_stored"]), min(JE.BITS_LISTED, 3 * n + 1), "as many as the list holds, and no more")
                    want = sorted([w["records"][j] for e, w in enumerate(v["writes"]) for j in ((3,) if e % 2 == 0 else (0, 1))] + [record_of(v, 1, far)[0]])
                    self.assertEqual(b["said_to_show_after_records"], want)
                    self.assertEqual(b["said_to_show_after_records"], b["shown_after_records"])

    def test_a_place_that_does_not_take_the_write_is_a_stop_and_a_named_outcome(self):
        for part, k in ((ZERO, 0), (ONE, 2)):
            p, r, v = clean(part, k, "unkept")
            cell = p["places"][0]["cell"]
            self.assertEqual(said_run(v), ("FAIL", [STOP.format(w=0, cell=cell, n=1, place=AMONG)], False, 0, 0, [], None, False, True, True))
            self.assertEqual(r.status, 0xB42)
            q = p["places"][0]
            self.assertEqual(v["run"]["stopped_at_reading_c"], {"write": 0, "cell": cell, "record": v["writes"][0]["records"][3], "bits_not_as_sent": 1,
                                                                "listed": [{"frame": f"{q['address']:#010x}", "word": q["word"], "bit": q["bit"], "cell": cell, "what": "the place written"}],
                                                                "the_place_is_as_sent": False})
            self.assertEqual([(row["asked"], row["as_said"]) for row in v["table"]], [(False, None)] * len(p["places"]))
            self.assertEqual(v["table"][0]["bit"], {"before_the_first_write": ste.VALUE[part], "after_the_first_write": ste.VALUE[part],
                                                    "before_the_second_write": [None, None], "after_the_second_write": None})

    def test_another_place_of_the_cell_that_follows_into_the_frame_after_is_a_stop(self):
        """Why the rule leaves such a place out. Here the run is made by a map that has the inverted places of four
        outputs two frames before, and the twin has three of them in the frame after the one written."""
        kn = known(srl_map=ELSEWHERE)
        p = plan(ZERO, 0, ELSEWHERE)
        self.assertEqual(([q["cell"] for q in p["places"]][:4], len(p["places"])), ([2, 4, 6, 8], 32))
        _, r = twin(ZERO, 0, p=p)
        v = judged(ZERO, 0, p, r, kn=kn)
        self.assertEqual(r.status, 0xB42)
        self.assertEqual((v["verdict"], v["problems"], v["run"]["a_named_outcome"]), ("FAIL", [STOP.format(w=4, cell=6, n=1, place=AS_SENT)], True))
        stop = v["run"]["stopped_at_reading_c"]
        self.assertEqual((stop["write"], stop["cell"], stop["the_place_is_as_sent"], stop["listed"]),
                         (4, 6, True, [{"frame": "0x00000b04", "word": 30, "bit": 3, "cell": None, "what": "no place of the map"}]))
        self.assertEqual([(row["cell"], row["asked"], row["as_said"]) for row in v["table"][:3]], [(2, True, True), (4, True, True), (6, False, None)])
        self.assertEqual((v["run"]["places_asked"], v["run"]["places_as_said"], v["run"]["every_place_as_said"]), (2, 2, False))
        # and by the map that has them where they are, the bit is named
        v = judged(ZERO, 0, p, r)
        self.assertTrue(has(v, "the write block is not the one the step has for this run"))
        self.assertFalse(v["run"]["a_named_outcome"])

    def test_under_each_thing_a_write_may_do_to_what_the_design_reads(self):
        for srlw, part, k, lines in (("out:none", ZERO, 0, [NOT_READ]), ("out:next", ZERO, 0, [NOT_READ, READ_OTHER.format(n=1)]),
                                     ("out:before", ONE, 0, [NOT_READ, READ_OTHER.format(n=1)]), ("out:other", ONE, 2, [NOT_READ, READ_OTHER.format(n=1)])):
            with self.subTest(srlw=srlw):
                p, r, v = clean(part, k, srlw)
                n = len(p["places"])
                self.assertEqual(said_run(v), ("PASS", [], True, n, 0, [q["cell"] for q in p["places"]], True, False, True, False))
                self.assertEqual({tuple(row["not_as_said"]) for row in v["table"] if not (srlw == "out:next" and row["output"] == 31)}, {tuple(lines)})
                row = v["table"][1]
                got = row["the_design_read_otherwise"]["turned_over"]
                want = {"out:none": [], "out:next": [(row["register"], row["output"] + 1, "the next output of the register")],
                        "out:before": [(row["register"], row["output"] - 1, "the output before it")],
                        "out:other": [((row["register"] + 1) % 4, row["output"], "the same output of another register")]}[srlw]
                self.assertEqual([[(o["register"], o["output"], o["seen_from_the_place"]) for o in s] for s in got], [want])
                self.assertEqual(v["the_design_read"]["sets_listed"][0]["outputs_read"], 32)
        # the first three sets of readings, and every set in which an output read otherwise, are listed
        _, _, v = clean(ZERO, 2, "out:next")
        self.assertEqual((len(v["the_design_read"]["sets_listed"]), v["the_design_read"]["sets_of_readings"]), (3 + 31 + 3, 70))
        self.assertEqual([(s["how_many_read_otherwise"], s["writes_before"], s["state"], s["after_the_frames"]) for s in v["the_design_read"]["sets_listed"][:5]],
                         [(0, 0, 0, False), (0, 0, 0, True), (0, 0, 1, False), (1, 1, 1, False), (1, 3, 1, False)])

    def test_a_place_that_turns_alone_shows_in_the_frames_read_with_the_last_place_turned_over(self):
        p, r, v = clean(ONE, 2, "alone")                 # the last place of the run has an inverted place, two frames before
        self.assertEqual(said_run(v), ("PASS", [], True, 32, 32, [], False, False, True, False))
        self.assertEqual(v["frames"]["with_the_last_place_turned_over"], {"cell": p["places"][-1]["cell"], "said_other_than_the_base": 2, "other_than_the_base": 1, "as_said": False})
        p, r, v = clean(ZERO, 0, "alone")                # the last place of this run is the cell's only one
        self.assertEqual((said_run(v)[6:8], p["places"][-1]["others"]), ((True, True), []))

    def test_bit_5_not_as_said_is_a_passing_run_and_said(self):
        p, r = twin(ZERO, 0, bit5=False)                 # a device that never raises it
        v = judged(ZERO, 0, p, r)
        self.assertEqual(said_run(v), ("PASS", [], True, 26, 26, [], True, True, False, False))
        b = v["bit_5"]
        self.assertEqual((b["as_said"], b["shown_after_records"], len(b["not_shown_where_it_was_said"]), b["shown_where_it_was_said_quiet"]), (False, [], 3 * 26 + 1, []))
        p, r = twin(ZERO, 0, fault="bit5@3")             # raised after a read of the list in the base, where it was said quiet
        v = judged(ZERO, 0, p, r)
        b = v["bit_5"]
        self.assertEqual((v["verdict"], b["as_said"], len(b["shown_where_it_was_said_quiet"]), b["not_shown_where_it_was_said"]), ("PASS", False, 1, []))

    def test_the_second_frame_of_a_reading_is_at_the_address_the_census_has_after(self):
        """At the column's edge the address after the frame written is not the next number. What is said of bit 5 after
        readings A, B and C counts the second frame against the frame stored for the census's address."""
        p, r, v = clean(ZERO, 2)
        self.assertEqual((p["write"]["address"], p["write"]["next"]), (B[3], AFTER))
        self.assertNotIn(B[3] + 1, uniform_frames()[ZERO])
        self.assertEqual((v["bit_5"]["nothing_said_of_records"], v["run"]["bit_5_said_of_every_record"]), ([], True))
        a = v["writes"][3]["records"][0]

        def change(words, r):
            words[frame_at(r, a, 1, 60)] ^= 1 << 7       # the second frame of a reading A: one place other than stored
        v2 = tampered(ZERO, change, 2)
        counted = [c for c in v2["bit_5"]["records_with_a_frame_other_than_stored"] if c["record"] == a]
        self.assertEqual(counted, [{"record": a, "places_other_than_stored": [1, 1], "said": "raised"}])
        kn = known(frames_uniform=dict(uniform_frames(), zero={far: f for far, f in uniform_frames()[ZERO].items() if far != AFTER}))
        v3 = judged(ZERO, 2, p, r, kn=kn)                # no frame stored for that address: nothing is said of those records, and the reads of it cannot be held
        self.assertEqual(len(v3["bit_5"]["nothing_said_of_records"]), 3 * 64 + 3)
        self.assertTrue(has(v3, f"state 0: the stored runs of S2.4, part 1, have no frame of {AFTER:#010x}, and its reading cannot be held to one"))
        self.assertFalse(v3["run"]["bit_5_said_of_every_record"])
        self.assertEqual({tuple(row["not_as_said"]) for row in v3["table"]}, {(C_FIRST, C_SECOND)}, "and reading C of no write can be held to the stored frames")
        short = {**uniform_frames()[ZERO], AFTER: uniform_frames()[ZERO][AFTER][:5]}
        v4 = judged(ZERO, 2, p, r, kn=known(frames_uniform=dict(uniform_frames(), zero=short)))   # a stored frame that is not whole is no frame to hold anything to
        self.assertTrue(has(v4, f"state 0: the stored runs of S2.4, part 1, have no frame of {AFTER:#010x}, and its reading cannot be held to one"))
        self.assertEqual({tuple(row["not_as_said"]) for row in v4["table"]}, {(C_FIRST, C_SECOND)})


class NotTheStepsOwn(unittest.TestCase):
    def test_a_run_of_the_other_part_or_of_another_run(self):
        p, r, _ = clean(ONE, 0)
        v = judged(ZERO, 0, p, r)                        # a run of part 2, judged as one of part 1
        self.assertEqual(v["verdict"], "FAIL")
        shifts = readings(p, r, "SRL_DATA", write=True)
        srl = readings(p, r, "SRL_DATA")
        for line in ("the list of accesses is not the one the step has for this run of this part",
                     f"PL access {shifts[0]}: 0xf shifted into the registers; this part shifts in 0x0 only",
                     f"PL access {srl[0]} on: before any write 128 output(s) of the registers read otherwise than 0 after 32 shifts of it; the first is register 0, output 0",
                     "write 0: the bit at the place reads 1 before it; over an output that holds 0 a place that reads as it is holds 0",
                     "state 0 (the base): 256 bit(s) of the frames are not as S2.4 stored them with the registers all zero; the first is 0x00000b02 word 20 bit 1 "
                     "(a place of another output of another register)",
                     "state 2 (after): 256 bit(s) of the frames are not as S2.4 stored them with the registers all zero"):
            self.assertTrue(has(v, line), line)
        self.assertFalse(has(v, "the write block is not"))
        v = judged(ONE, 1, p, r)                         # run 0 as run 1: the same lists, another block
        self.assertEqual(v["problems"][0], "the write block is not the one the step has for this run: one address, one place with the mask of the bits written, each place's flip twice")
        self.assertTrue(has(v, "write 0 is at 0x00000b03 and turns over {'word': 10, 'bit': 1}; the step has no such write there"))
        self.assertEqual((v["verdict"], [row["asked"] for row in v["table"]]), ("FAIL", [False] * 26))
        v = judged(ONE, 2, p, r)                         # run 0 as run 2: other reads, more writes
        for line in ("the list of reads is not the one the step has for this run", "the list of accesses is not the one the step has for this run of this part",
                     "the run makes 52 write(s); the step makes 64"):
            self.assertTrue(has(v, line), line)
        self.assertFalse(v["run"]["went_through"])
        for k in (-1, True, 14):                         # 4 to 13 are the runs of round 2 on this made-up device (tests/test_s4_4e2_host.py)
            v = judged(ONE, k, p, r)
            self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError: "
                                   + ("round 2 has the runs 4 to 13; 14 is none of them" if k == 14 else "a part has 4 runs, 0 to 3;")), k)
            self.assertEqual((v["verdict"], v["run"]["address"], v["run"]["places"], v["table"]), ("FAIL", None, [], []))
        v = judged("two", 0, p, r)
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError: S4.4e has no part 'two'"))

    def test_a_run_that_may_write_more(self):
        p = plan(ZERO, 0)
        reg = st9.registers(DESIGN)
        entries = list(p["entries"])
        entries.insert(32, (st.A_WRITE, reg["RAM_DATA"], st9.base()[0]))     # a write of the RAM by user logic, of what the cell holds
        _, r = twin(ZERO, 0, entries=entries, w19=st9.may_write(entries, DESIGN))
        v = judged(ZERO, 0, p, r, plan_words=planned(p, r, entries=entries))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, f"the run's word of what it may write is {st9.may_write(entries, DESIGN):#010x}; the step writes {p['may_write']:#010x}"), v["problems"][:5])
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this run of this part"))
        self.assertTrue(has(v, "a write to 0x"), "an access no run of this step makes")
        self.assertTrue(has(v, ", which no run of this step makes"))

    def test_what_is_known_is_missing_or_damaged(self):
        p, r, _ = clean(ZERO, 0)
        no_plan = "the design's record, the census, or what S2.3 and S2.4 stored was not given: the run cannot be held to the step's plan"
        for missing in ("census", "ram_map", "srl_map", "registers"):
            v = judged(ZERO, 0, p, r, kn=known(**{missing: None}))
            self.assertEqual(v["verdict"], "FAIL", missing)
            self.assertTrue(has(v, no_plan) or has(v, "was not given"), (missing, v["problems"][:3]))
        v = judged(ZERO, 0, p, r, kn=known(census=None))
        self.assertTrue(has(v, no_plan))
        self.assertEqual((v["run"]["went_through"], v["run"]["places"], v["run"]["every_place_as_said"], v["run"]["runs"], v["run"]["left_out"]), (False, [], False, None, None))
        v = judged(ZERO, 0, p, r, kn=known(srl_map={"entries": []}))
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError:"), v["problems"][:3])
        self.assertFalse(has(v, no_plan))
        none = "the frames the stored runs of S2.4, part 1, have with the registers all zero were not given: the frames of the run cannot be held to them"
        for frames in (None, {}, {"one": uniform_frames()[ONE]}, {"zero": []}, {"zero": {}}, "x"):
            v = judged(ZERO, 0, p, r, kn=known(frames_uniform=frames))
            self.assertEqual((v["verdict"], has(v, none), v["run"]["bit_5_as_said"], v["run"]["every_place_as_said"], v["frames"]["against_the_base"]),
                             ("FAIL", True, False, False, 0), frames)
            self.assertIsNone(v["run"]["the_frames_with_the_last_place_turned_over_are_as_said"])
        v = judged(ZERO, 0, p, r, kn=known(registers_under_s2a=None))
        self.assertTrue(has(v, "what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given: the registers cannot be held to it"))
        v = judged(ZERO, 0, p, r, kn=known(registers_under_s2a=dict(H.UNDER, STAT=None)))
        self.assertTrue(has(v, "what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given"))
        v = judged(ZERO, 0, p, r, kn=known(registers_under_s2a=dict(H.UNDER, COR0="0x00000001")))
        self.assertTrue(has(v, f"COR0 reads {H.UNDER['COR0']}; under this design S3.0 read 0x00000001"), v["problems"][:3])
        v = judged(ZERO, 0, p, r, kn=known(registers_under_s2a=dict(H.UNDER, IDCODE="0x03722093")))
        self.assertTrue(has(v, "IDCODE reads 0x13722093; under this design S3.0 read 0x03722093"))
        self.assertFalse(has(v, "the IDCODE word the run was given"), "without its four highest bits it is the word given")
        v = judged(ZERO, 0, p, r, kn=known(registers_under_s2a=dict(H.UNDER, IDCODE="0x13722094")))
        self.assertTrue(has(v, "the IDCODE word the run was given is 03722093; what S3.0 read, without its four highest bits, is 03722094"))
        v = judged(ZERO, 0, p, r, kn=known(registers_under_s2a=dict(H.UNDER, CTL0="0x00000500")))
        self.assertTrue(has(v, "the CTL0 word the run was given is 00000501; S3.0 read 0x00000500"))
        v = judged(ZERO, 0, p, r, kn=known(cor1_in_s4_0=None))
        self.assertTrue(has(v, "what COR1 read in S4.0 was not given: a run that writes is held to it"))
        self.assertNotIn("COR1", v["registers_held_to"])
        v = judged(ZERO, 0, p, r, kn=known(cor1_in_s4_0="0xf0000001"))
        self.assertTrue(has(v, "the COR1 word the run was given is f0000000; S4.0 read 0xf0000001") and has(v, "COR1 reads 0xf0000000; S4.0 read 0xf0000001"))
        v = judged(ZERO, 0, p, r, kn=known(cor1_in_s4_0="0xf0000100"))
        self.assertTrue(has(v, "COR1 as S4.0 read it has RBCRC_EN set: no run that writes is made under it (docs/s4_plan.md, section 5)"))
        for nothing in (None, True, [], "x"):
            v = JE.judge_run(r.words, nothing, planned(p, r), ZERO, 0)
            self.assertIn(v["verdict"], ("FAIL", "INVALID"), nothing)


def srl_at(p: dict, r: T.Run, s: int, a: int) -> int:
    """Where in the result the word stands that set s of the readings of the registers' outputs read at address a."""
    return LOG + 2 * readings(p, r, "SRL_DATA")[32 * s + a] + 1


class Tampered(unittest.TestCase):
    """A result that passed, with something changed."""

    def test_a_frame_of_a_read_of_the_list_in_each_state(self):
        """In the base and at the end it is a problem. With the last place turned over it is what was said beforehand
        that is not so: the run passes, and says it."""
        _, r, v0 = clean(ZERO, 0)
        for state, name in ((0, "the base"), (1, "the places"), (2, "after")):
            for far in (0xA00, 0xB05):
                with self.subTest(state=state, far=far):
                    i, j = record_of(v0, state, far)

                    def change(words, r, i=i, j=j):
                        words[frame_at(r, i, j, 50)] ^= 0x100
                    v = tampered(ZERO, change)
                    line = f"state {state} ({name}): 1 bit(s) of the frames are not as S2.4 stored them with the registers all zero; the first is {far:#010x} word 50 bit 8 (no place of the map)"
                    self.assertEqual((v["verdict"], v["problems"]), ("PASS", []) if state == 1 else ("FAIL", [line]))
                    self.assertEqual((v["run"]["the_frames_with_the_last_place_turned_over_are_as_said"], v["run"]["every_place_as_said"]), (state != 1, state != 1))
                    self.assertEqual(v["run"]["places_as_said"], 26, "what is said of each place by its own writes stands")
                    already = i in v0["bit_5"]["said_to_show_after_records"]     # the read that delivers the last place, turned over
                    self.assertEqual(already, (state, far) == (1, 0xB05))
                    self.assertEqual((v["bit_5"]["not_shown_where_it_was_said"], v["run"]["bit_5_as_said"]), ([], True) if already else ([i], False))
                    self.assertEqual(v["frames"]["states"][state]["bits_other_than_the_base"], v0["frames"]["states"][state]["bits_other_than_the_base"] + 1)
                    if state == 1:
                        self.assertEqual(v["frames"]["with_the_last_place_turned_over"], {"cell": 63, "said_other_than_the_base": 1, "other_than_the_base": 2, "as_said": False})
        i, j = record_of(v0, 1, B[1])

        def back(words, r):                               # the last place read as the base has it
            words[frame_at(r, i, j, 10)] ^= 1 << 16
        v = tampered(ZERO, back)
        self.assertEqual((v["verdict"], v["frames"]["with_the_last_place_turned_over"]["other_than_the_base"], v["run"]["every_place_as_said"]), ("PASS", 0, False))

        def many(words, r):                               # more bits than the list of a state holds
            for w in (50, 51, 52):
                words[frame_at(r, i, j, w)] ^= 0xFFFFFFFF
        of = tampered(ZERO, many)["frames"]["states"][1]
        self.assertEqual((of["bits_other_than_the_base"], len(of["listed"]), JE.BITS_LISTED), (97, 64, 64))

    def test_what_the_design_read_of_the_registers(self):
        p, r, v0 = clean(ZERO, 0)
        self.assertEqual(len(readings(p, r, "SRL_DATA")), 32 * 58)

        def flip(s: int, a: int, bit: int, part: str = ZERO, k: int = 0):
            pp, rr, _ = clean(part, k)
            return tampered(part, lambda words, r_: words.__setitem__(srl_at(pp, rr, s, a), words[srl_at(pp, rr, s, a)] ^ bit), k)
        first = readings(p, r, "SRL_DATA")
        for s in (0, 1, 2):                               # before any write: the base
            v = flip(s, 5, 8)
            self.assertEqual(v["verdict"], "FAIL")       # (the prober holds these readings itself: the stage's judge says what the log then implies)
            self.assertTrue(has(v, f"PL access {first[32 * s]} on: before any write 1 output(s) of the registers read otherwise than 0 after 32 shifts of it; the first is "
                                   "register 3, output 5"), s)
        for s in (56, 57):                                # after the last write: the run ends at the base
            v = flip(s, 9, 4)
            self.assertEqual((v["verdict"], v["problems"]), ("FAIL", [f"PL access {first[32 * s]} on: after the last write 1 output(s) of the registers read otherwise than 0; the "
                                                                      "first is register 2, output 9 (another output of another register)"]), s)
            self.assertEqual((v["table"][-1]["not_as_said"], v["run"]["places_not_as_said"]), ([STAYED.format(n=1)], [63]))
        # place 1 of the run — register 0, output 4 — while it is turned over, and after it is turned back
        self.assertEqual((v0["table"][1]["cell"], v0["table"][1]["output"]), (4, 4))
        for s, a, bit, lines in ((5, 3, 1, [READ_OTHER.format(n=1)]), (5, 4, 1, [NOT_READ]), (5, 4, 2, [READ_OTHER.format(n=1)]), (6, 4, 1, [STAYED.format(n=1)]),
                                 (6, 31, 8, [STAYED.format(n=1)])):
            v = flip(s, a, bit)
            self.assertEqual((v["verdict"], v["problems"], v["table"][1]["not_as_said"], v["table"][1]["as_said"]), ("PASS", [], lines, False), (s, a, bit))
            self.assertEqual((v["run"]["places_asked"], v["run"]["places_as_said"], v["run"]["places_not_as_said"], v["run"]["every_place_as_said"]), (26, 25, [4], False))
            self.assertEqual([row["as_said"] for row in v["table"]].count(True), 25)
        v = flip(5, 3, 1)
        self.assertEqual(v["table"][1]["the_design_read_otherwise"]["turned_over"],
                         [[{"register": 0, "output": 3, "cell": 3, "seen_from_the_place": "the output before it"}, own(p["places"][1])]])
        self.assertEqual(v["the_design_read"]["sets_listed"][4]["outputs_that_read_otherwise"][0]["seen_from_the_place"], "the output before it")
        # the last place, in each of its three sets and its two
        for s, lines in ((53, [NOT_READ]), (54, [NOT_READ]), (55, [NOT_READ])):
            v = flip(s, 31, 2)
            self.assertEqual((v["verdict"], v["table"][-1]["not_as_said"], v["run"]["places_not_as_said"]), ("PASS", lines, [63]), s)
        # with the registers all one, an output that reads zero is the one that reads otherwise
        po, ro, vo = clean(ONE, 0)
        v = flip(5, 4, 1, ONE)
        self.assertEqual((v["verdict"], v["table"][1]["not_as_said"]), ("PASS", [NOT_READ]))
        v = flip(5, 7, 4, ONE)
        self.assertEqual(v["table"][1]["the_design_read_otherwise"]["turned_over"][0][1], {"register": 2, "output": 7, "cell": 71, "seen_from_the_place": "another output of another register"})
        v = flip(1, 5, 8, ONE)
        self.assertTrue(has(v, "before any write 1 output(s) of the registers read otherwise than 1 after 32 shifts of it; the first is register 3, output 5"))
        v = flip(7, 5, 0x10)                              # a bit above the four
        self.assertEqual(v["problems"], [f"PL access {first[32 * 7]} on: the shift registers read a word with a bit above their four at address(es) [5]"])

    def test_more_sets_than_the_list_holds(self):
        p, r, v0 = clean(ZERO, 2)

        def ones(words, r_):
            for s in range(3, 70):
                words[srl_at(p, r, s, 30)] ^= 4
        v = tampered(ZERO, ones, 2)
        self.assertEqual((len(v["the_design_read"]["sets_listed"]), JE.BITS_LISTED, v["the_design_read"]["sets_of_readings"], v["run"]["places_as_said"]), (64, 64, 70, 0))

        def many(words, r_):
            for a in range(32):
                words[srl_at(p, r, 5, a)] ^= 15
        v = tampered(ZERO, many, 2)
        row = v["table"][1]
        self.assertEqual((len(row["the_design_read_otherwise"]["turned_over"][0]), row["not_as_said"]), (64, [NOT_READ, READ_OTHER.format(n=127)]))
        listed = v["the_design_read"]["sets_listed"][4]  # the first three, the one of place 0 turned over, and this
        self.assertEqual((listed["writes_before"], listed["how_many_read_otherwise"], len(listed["outputs_that_read_otherwise"])), (3, 127, 64))

    def test_the_bit_at_the_place_before_a_first_write(self):
        for part in ste.PARTS:
            p, r, v0 = clean(part, 0)
            a, b = v0["writes"][4]["records"][:2]
            q = p["places"][2]
            value = ste.VALUE[part]

            def change(words, r_):
                for rec in (a, b):
                    words[frame_at(r, rec, 0, q["word"])] ^= 1 << q["bit"]
            v = tampered(part, change)
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(has(v, f"write 4: the bit at the place reads {1 - value} before it; over an output that holds {value} a place that reads as it is holds {value}"), v["problems"])
            self.assertTrue(has(v, "A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE"), "the stage's judge: the stream is not reading B with the flip")
            self.assertEqual((v["table"][2]["bit"]["before_the_first_write"], v["table"][2]["asked"], v["run"]["places_asked"]), (1 - value, False, 2))

    def test_a_place_that_did_not_keep_the_write(self):
        """Between reading C of the first write and reading A of the second the place fell back: the second write then
        turns it over again, and reading C of it is not the stored frame."""
        p, r, v0 = clean(ZERO, 0)
        q = p["places"][2]
        recs = v0["writes"][5]["records"]

        def change(words, r_):
            for rec in (recs[0], recs[1], recs[3]):
                words[frame_at(r, rec, 0, q["word"])] ^= 1 << q["bit"]
            words[r.hb + recs[2] * REC + DATA + s4_judge.WS_DATA + q["word"]] ^= 1 << q["bit"]   # and the stream sent is reading B with the flip
        v = tampered(ZERO, change)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        self.assertEqual(v["table"][2]["not_as_said"], sorted([NOT_KEPT, C_SECOND]))
        self.assertEqual(v["table"][2]["bit"], {"before_the_first_write": 0, "after_the_first_write": 1, "before_the_second_write": [0, 0], "after_the_second_write": 1})
        self.assertEqual((v["run"]["places_not_as_said"], v["run"]["every_place_as_said"], v["run"]["places_as_said"]), ([q["cell"]], False, 25))
        c = v0["writes"][4]["records"][3]

        def more(words, r_):                              # a bit of the frame after that reading C of the first write has otherwise than sent
            words[frame_at(r, c, 1, 70)] ^= 1 << 3
        v = tampered(ZERO, more)
        self.assertEqual(v["verdict"], "FAIL", "reading C of the first write is not what was sent")
        self.assertEqual(v["run"]["stopped_at_reading_c"]["write"], 4)

    def test_the_bit_before_a_write_is_reading_b_s(self):
        """Readings A and B are both set down. What the stream is made from, and so what the place held before the
        write, is reading B."""
        p, r, v0 = clean(ZERO, 0)
        q = p["places"][2]
        a = v0["writes"][5]["records"][0]

        def change(words, r_):
            words[frame_at(r, a, 0, q["word"])] ^= 1 << q["bit"]
        v = tampered(ZERO, change)
        self.assertEqual(v["verdict"], "FAIL")           # the stage's judge: reading B is not reading A
        self.assertEqual((v["table"][2]["bit"]["before_the_second_write"], v["writes"][5]["bit_at_the_place_before"], v["table"][2]["asked"]), ([0, 1], 1, False))

    def test_the_second_frame_of_reading_c_is_held_to_the_stored_one_too(self):
        """A bit of the frame after the one written that reads other than stored before a first write, in the stream and
        after it: reading C is what was sent, the run passes, and the place is not as said."""
        p, r, v0 = clean(ZERO, 0)
        recs = v0["writes"][4]["records"]

        def change(words, r_):
            for rec in (recs[0], recs[1], recs[3]):
                words[frame_at(r, rec, 1, 60)] ^= 1 << 7
            words[r.hb + recs[2] * REC + DATA + s4_judge.WS_DATA + FRAME + 60] ^= 1 << 7
        v = tampered(ZERO, change)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        self.assertEqual((v["table"][2]["not_as_said"], v["run"]["places_not_as_said"], v["run"]["every_place_as_said"]), ([C_FIRST], [p["places"][2]["cell"]], False))
        self.assertFalse(v["run"]["bit_5_as_said"], "and by the rule bit 5 was to show after those three readings")

    def test_a_stop_at_a_write_the_run_does_not_have(self):
        """A result of run 2, which has 64 writes, with reading C of its 61st changed, judged as run 0, which has 52:
        it is not the step's own, and no stop of a place of run 0 is made of it."""
        p, r, v0 = clean(ZERO, 2)
        c = v0["writes"][60]["records"][3]
        words = list(r.words)
        words[frame_at(r, c, 0, 50)] ^= 1
        v = judged(ZERO, 0, p, r, words=words)
        self.assertEqual((v["verdict"], v["run"]["stopped_at_reading_c"], v["run"]["a_named_outcome"]), ("FAIL", None, False))
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this run of this part"), v["problems"])

    def test_a_place_is_asked_only_where_both_its_writes_are_whole(self):
        """The writes are taken by the entry of the write list each names. A list that has the two writes of a place the
        other way round, and the write made second — the list's first — with a STAT that is not the one before: the
        place is not asked, though the write the list calls its second is whole."""
        p, r, v0 = clean(ZERO, 0)
        marks = [i for i, (k, a, x) in enumerate(p["entries"]) if k == st.A_MARK and x not in (st.MARK_FRAMES, st.MARK_END)]
        entries = list(p["entries"])
        entries[marks[0]], entries[marks[1]] = entries[marks[1]], entries[marks[0]]
        words = list(r.words)
        words[r.hb + v0["writes"][1]["records"][4] * REC + T.FARBLK + 4] ^= 1
        v = judged(ZERO, 0, p, r, words=words, plan_words=planned(p, r, entries=entries))
        self.assertEqual([(w["entry"], bool(w.get("whole"))) for w in v["writes"]], [(1, True), (0, False)])
        self.assertEqual((v["verdict"], v["table"][0]["asked"], v["run"]["places_asked"]), ("FAIL", False, 0))

    def test_a_reading_c_that_is_not_what_was_sent_in_a_result_that_says_it_went_through(self):
        for k, far, bit, what in ((2, AFTER, 9, {"cell": None, "what": "no place of the map"}),
                                  (0, B[2], 3, {"cell": 6, "register": 0, "output": 6, "inverted": True, "what": "another place of the same output"})):
            p, r, v0 = clean(ZERO, k)
            entry = 3 if k == 2 else next(2 * j + 1 for j, q in enumerate(p["places"]) if q["cell"] == 4)
            c = v0["writes"][entry]["records"][3]

            def change(words, r_):
                words[frame_at(r, c, 1, 30)] ^= 1 << bit   # the second frame of reading C of a write back
            v = tampered(ZERO, change, k)
            self.assertEqual((v["verdict"], v["run"]["went_through"], v["run"]["a_named_outcome"]), ("FAIL", False, False))
            self.assertTrue(has(v, "the header's status is 0x1; the records and the log imply 0xb42"), v["problems"])
            stop = v["run"]["stopped_at_reading_c"]
            want = dict({"frame": f"{far:#010x}", "word": 30, "bit": bit}, **what)
            if k == 0:
                want["what"] = "a place of another output of the register"
            self.assertEqual((stop["write"], stop["record"], stop["listed"], stop["the_place_is_as_sent"]), (entry, c, [want], True))

    def test_a_header_that_says_the_run_stopped(self):
        def change(words, r):
            words[2] = 0xB42
        v = tampered(ZERO, change)
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["run"]["stopped_at_reading_c"], v["run"]["a_named_outcome"]), ("FAIL", False, None, False))
        self.assertTrue(has(v, "the run did not complete: status 0xb42 (reading C was not what was sent)"))
        self.assertFalse(has(v, "a finding section 63 names"))
        for status, text in ((0xB40, "the run did not complete: status 0xb40 ("), (0xA0A, "the run did not complete: status 0xa0a ("),
                             (0xB00 | s4_judge.C_W_MARK, f"the run did not complete: status {0xB00 | s4_judge.C_W_MARK:#x} ({s4_judge.MARK_STOP})"),
                             (0x777, "the run did not complete: status 0x777")):
            def other(words, r, status=status):
                words[2] = status
            v = tampered(ZERO, other)
            self.assertTrue(has(v, text), text)
            self.assertFalse(has(v, text + " (") if status == 0x777 else False)

    def test_a_stop_at_reading_c_with_anything_else_wrong_is_not_the_named_outcome(self):
        _, r, v0 = clean(ZERO, 0, "unkept")
        self.assertEqual((v0["run"]["a_named_outcome"], len(v0["problems"])), (True, 1))

        def edge(words, r):
            words[10] |= 0x2
        v = tampered(ZERO, edge, 0, "unkept")
        self.assertEqual((v["verdict"], v["run"]["a_named_outcome"], v["run"]["stopped_at_reading_c"]["write"]), ("FAIL", False, 0))
        self.assertTrue(has(v, "already records an edge of INIT (bits 0x2)"))
        self.assertTrue(has(v, "the run did not complete: status 0xb42 (reading C was not what was sent)"))
        self.assertFalse(has(v, "a finding section 63 names"))

        def went_on(words, r):                            # a header that says the run went through, over a reading C that is not what was sent
            words[2] = 1
        v = tampered(ZERO, went_on, 0, "unkept")
        self.assertEqual((v["verdict"], v["run"]["a_named_outcome"]), ("FAIL", False))
        self.assertTrue(has(v, "the header's status is 0x1; the records and the log imply 0xb42"), v["problems"])

    def test_the_design_in_the_log(self):
        p, r, v0 = clean(ZERO, 0)
        reg = st9.registers(DESIGN)
        ram, counts, writes = readings(p, r, "RAM_DATA"), readings(p, r, "COUNT"), readings(p, r, "WRITES")
        shifts = readings(p, r, "SRL_DATA", write=True)
        self.assertEqual((len(ram), len(counts), len(writes), len(shifts), shifts[0]), (58 * 64, 116, 58, 32, 1))

        def cell(words, r):
            words[LOG + 2 * ram[3 * 64 + 7] + 1] ^= 1
        v = tampered(ZERO, cell)
        self.assertTrue(has(v, f"PL access {ram[3 * 64 + 7]}: the RAM reads {st9.base()[7] ^ 1:#x} at address 7; the design loads {st9.base()[7]:#x}, and a run of S4.4e "
                               "writes no cell of it"), v["problems"][:4])

        def count(words, r):
            words[LOG + 2 * writes[4] + 1] ^= 1
        v = tampered(ZERO, count)
        self.assertTrue(has(v, f"PL access {writes[4]}: the design counted 1 write(s) of the RAM and 32 shift(s); the log has 32 shift(s) before it, and no write of the RAM"))

        def shifted(words, r):
            words[LOG + 2 * writes[4] + 1] += 1 << 16
        v = tampered(ZERO, shifted)
        self.assertTrue(has(v, f"PL access {writes[4]}: the design counted 0 write(s) of the RAM and 33 shift(s); the log has 32 shift(s) before it, and no write of the RAM"))

        def one(words, r):
            words[LOG + 2 * shifts[5] + 1] = 1
        v = tampered(ZERO, one)
        self.assertTrue(has(v, f"PL access {shifts[5]}: 0x1 shifted into the registers; this part shifts in 0x0 only"))

        def fewer(words, r):                              # one of the 32 shifts of the base made into a write of the registers' address register
            words[LOG + 2 * shifts[5]], words[LOG + 2 * shifts[5] + 1] = reg["SRL_ADDR"] | 1, 0
        v = tampered(ZERO, fewer)
        for k in range(3):
            self.assertTrue(has(v, f"state {k}: the log has 31 shift(s) when its frames are read; the step's state has 32"), v["problems"][:6])
        self.assertEqual((v["pl"]["shifts"], v["pl"]["shifts_when_the_frames_of_each_state_are_read"]), (31, [31, 31, 31]))
        addr = readings(p, r, "SRL_ADDR", write=True)
        late = addr[5 * 32 + 9]                           # an access after the third write made into a shift

        def shift_after(words, r):
            words[LOG + 2 * late], words[LOG + 2 * late + 1] = reg["SRL_DATA"] | 1, 0
        v = tampered(ZERO, shift_after)
        self.assertTrue(has(v, f"PL access {late}: the registers are shifted after a write of a place: a run of S4.4e shifts before anything is written, and not after"), v["problems"][:4])
        self.assertTrue(has(v, "the design counted 0 write(s) of the RAM and 32 shift(s); the log has 33 shift(s) before it"))
        self.assertEqual(v["pl"]["shifts"], 33)

        def elsewhere(words, r):
            words[LOG + 2 * late] = reg["SRL_ADDR"] + 0x40 | 1
        v = tampered(ZERO, elsewhere)
        self.assertTrue(has(v, f"PL access {late}: a write to {reg['SRL_ADDR'] + 0x40:#010x}, which no run of this step makes"), v["problems"][:4])

        def no_address(words, r):
            words[LOG + 2 * addr[0] + 1] = 32
        v = tampered(ZERO, no_address)
        self.assertTrue(has(v, f"PL access {addr[0] + 1}: the shift registers read at an address (32) the log has not set"), v["problems"][:4])
        ram_addr = readings(p, r, "RAM_ADDR", write=True)

        def no_ram_address(words, r):
            words[LOG + 2 * ram_addr[0] + 1] = 64
        v = tampered(ZERO, no_ram_address)
        self.assertTrue(has(v, f"PL access {ram_addr[0] + 1}: the RAM read at an address (64) the log has not set"), v["problems"][:4])

        def stood(words, r):
            words[LOG + 2 * counts[5] + 1] = words[LOG + 2 * counts[4] + 1]
        v = tampered(ZERO, stood)
        self.assertTrue(has(v, f"PL access {counts[5]}: the counter read {r.words[LOG + 2 * counts[4] + 1]:#010x} twice running: the design's clock did not go on"))
        self.assertEqual(v["pl"]["counter_stood"], 1)
        self.assertEqual((v0["pl"]["counter_readings"], v0["pl"]["counter_stood"], v0["pl"]["counter_not_a_step_at"], v0["pl"]["accesses"], v0["pl"]["states_gone_through"]),
                         (116, 0, [], len(p["log"]), 3))

    def first_step_of(self, part):
        """(`n -> change`, the access of the counter's second reading): the change makes the first step of the counter in
        a clean run of the part n — every reading after the first moved by as much, the other steps as they were."""
        p, r, _ = clean(part, 2)
        counts = readings(p, r, "COUNT")
        was = (r.words[LOG + 2 * counts[1] + 1] - r.words[LOG + 2 * counts[0] + 1]) % 2 ** 32

        def first_step(n):
            def change(words, r):
                for k in counts[1:]:
                    words[LOG + 2 * k + 1] = (words[LOG + 2 * k + 1] + n - was) % 2 ** 32
            return change
        return first_step, counts[1]

    def test_the_counters_step_is_held_to_the_bound_s4_3_was_held_to(self):
        self.assertEqual((JE.COUNTER_STEP_MAX, s4_judge.COUNTER_STEP_MAX), (1 << 24, 1 << 24))
        for part in ste.PARTS:
            with self.subTest(part=part):
                first_step, second_reading = self.first_step_of(part)
                bound = JE.COUNTER_STEP_MAX
                ok = tampered(part, first_step(bound), 2)
                self.assertEqual((ok["verdict"], ok["problems"], ok["pl"]["counter_largest_step"], ok["pl"]["counter_not_a_step_at"]), ("PASS", [], bound, []))
                v = tampered(part, first_step(bound + 1), 2)
                self.assertEqual((v["verdict"], len(v["problems"]), v["pl"]["counter_not_a_step_at"]), ("FAIL", 1, [second_reading]))
                self.assertIn(f"PL access {second_reading}: the counter read", v["problems"][0])
                self.assertIn(f"it went on by {bound + 1}, more than {bound}: the design began again, or its clock is not the one it had", v["problems"][0])
        p, r = twin(ZERO, 0, fault="wreset@3")           # the design begins again at the third write: its counter goes back
        v = judged(ZERO, 0, p, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "it went back: the design began again, or its clock is not the one it had — after 3 write(s) of a place"), v["problems"][:4])

    def test_the_bound_is_from_the_runs_of_s4_3_the_board_made(self):
        """The numbers in the judge's comment: the largest step of S4.3's runs at the column's edge, which read 108 frames a state."""
        steps, frames = [], set()
        for part, k in (("part1", 6), ("part1", 7), ("part2", 6), ("part2", 7)):
            stored = json.loads((ROOT / "evidence" / f"s4_3_{part}_17A6" / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual(stored["verdict"], "PASS")
            steps.append(stored["pl"]["counter_largest_step"])
            frames.add(stored["frames"]["frames_a_state"])
        self.assertEqual((max(steps), frames), (5196126, {108}))
        self.assertEqual(steps[3], 5196126, "evidence/s4_3_part2_17A6/run07")
        self.assertIn("their largest step was 5,196,126 (evidence/s4_3_part2_17A6/run07; with 72\n# frames 3,482,763 at most)", (ROOT / "host" / "s4_4e_judge.py").read_text())
        others = [json.loads((ROOT / "evidence" / f"s4_3_{part}_17A6" / f"run{k:02d}" / "verdict.json").read_text()) for part in ("part1", "part2") for k in range(6)]
        self.assertEqual(({v["frames"]["frames_a_state"] for v in others}, max(v["pl"]["counter_largest_step"] for v in others)), ({72}, 3482763))
        design, census, ram_map, srl_map = real()
        self.assertEqual([sum(n for _, n in ste.plan(ZERO, k, design, census, ram_map, srl_map)["reads"]) for k in range(4)], [72, 72, 100, 100])

    def test_a_record_of_a_write_that_says_it_read_no_frame(self):
        """No prober writes one. Reading A or reading B: the stage's judge has said what the record is, and nothing is
        set down of the bit at the place."""
        a, b = clean(ZERO, 0)[2]["writes"][2]["records"][:2]
        for record in (a, b):
            def change(words, r, record=record):
                words[r.hb + record * REC + 14] = 0xF
            v = tampered(ZERO, change)
            self.assertEqual(v["verdict"], "FAIL", record)
            self.assertTrue(has(v, f"record {record}: the frame read stream is not the pinned one"), record)
            self.assertEqual((v["table"][1]["bit"]["before_the_first_write"], v["table"][1]["asked"]), (None, False))

    def test_the_log_ends_before_the_last_place(self):
        """A run cut short in the log: the places whose sets of readings are not all there are not asked."""
        p, r, v0 = clean(ZERO, 0)
        marks = [i for i, (k, a, x) in enumerate(p["entries"]) if k == st.A_MARK and x not in (st.MARK_FRAMES, st.MARK_END)]
        self.assertEqual(len(marks), 52)
        words = list(r.words)
        words[64 + 1] = sum(1 for k, a, x in p["entries"][:marks[7]] if k != st.A_MARK) + 1 + 100     # the prober's own access; into the readings after the eighth write
        v = judged(ZERO, 0, p, r, words=words)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(([row["asked"] for row in v["table"]], v["run"]["places_asked"], v["run"]["every_place_as_said"]), ([True] * 3 + [False] * 23, 3, False))
        self.assertEqual(v["pl"]["shifts_when_the_frames_of_each_state_are_read"], [32])
        words[64 + 1] = sum(1 for k, a, x in p["entries"][:marks[7]] if k != st.A_MARK) + 1 + 150     # among the readings of the registers' outputs: eleven of the 32
        v = judged(ZERO, 0, p, r, words=words)
        self.assertEqual(([row["asked"] for row in v["table"]], v["the_design_read"]["sets_of_readings"]), ([True] * 3 + [False] * 23, 11))
        words[64 + 1] = sum(1 for k, a, x in p["entries"][:marks[7]] if k != st.A_MARK) + 1 + 195
        v = judged(ZERO, 0, p, r, words=words)
        self.assertEqual([row["asked"] for row in v["table"]], [True] * 4 + [False] * 22, "the set after the eighth write is whole")

    def test_a_state_whose_reads_are_not_those_of_the_first(self):
        _, _, v0 = clean(ZERO, 0)
        k = record_of(v0, 1, 0xA00)[0]

        def one(words, r):
            words[r.hb + k * REC + 1] = 0x21
        v = tampered(ZERO, one)
        self.assertTrue(has(v, "state 1: the frames read are not those state 0 read"), v["problems"])
        self.assertFalse(has(v, "state 2: the frames read are not those state 0 read"))
        self.assertEqual((v["frames"]["states_read"], v["frames"]["against_the_base"]), (3, 3 * 13 - 3))
        last = [rec["index"] for rec in v0["records"] if rec.get("kind") == "target" and isinstance(rec.get("op"), int) and rec.get("state") == 2]

        def every(words, r):
            for k_ in last:
                words[r.hb + k_ * REC + 1] = 0x21
        v = tampered(ZERO, every)
        self.assertTrue(has(v, "frames were read cleanly in 2 state(s); the run has 3"), v["problems"][-4:])
        middle = [rec["index"] for rec in v0["records"] if rec.get("kind") == "target" and isinstance(rec.get("op"), int) and rec.get("state") == 1]

        def no_middle(words, r):
            for k_ in middle:
                words[r.hb + k_ * REC + 1] = 0x21
        v = tampered(ZERO, no_middle)
        self.assertEqual((v["run"]["the_frames_with_the_last_place_turned_over_are_as_said"], v["run"]["every_place_as_said"]), (None, False))
        self.assertNotIn("with_the_last_place_turned_over", v["frames"])

    def test_bit_5_where_it_was_said_and_not_cleared_as_it_is_to_be(self):
        _, _, v0 = clean(ZERO, 0)
        at_ = v0["bit_5"]["said_to_show_after_records"][0]

        def stays(words, r):
            words[r.hb + at_ * REC + 10] |= 0x20
        v = tampered(ZERO, stays)
        b = v["bit_5"]
        self.assertEqual((v["verdict"], v["problems"], b["as_said"], b["still_set_after_clearing"], b["shown_where_it_was_said_quiet"], b["not_shown_where_it_was_said"]),
                         ("PASS", [], False, [at_], [], []))

        def uncleared(words, r):
            words[r.hb + at_ * REC + 10] = 0xFFFFFFFF
        v = tampered(ZERO, uncleared)
        b = v["bit_5"]
        self.assertEqual((v["verdict"], b["as_said"], b["still_set_after_clearing"], at_ in b["cleared_after_records"]), ("FAIL", False, [], False))
        quiet = record_of(v0, 0, 0xA00)[0]

        def shown(words, r):                              # the status after a read of the list in the base, and the clearing of it
            words[r.hb + quiet * REC + 10] = words[r.hb + quiet * REC + T.FARBLK + 7]
            words[r.hb + quiet * REC + T.FARBLK + 7] |= 0x20
        v = tampered(ZERO, shown)
        self.assertIn(quiet, v["bit_5"]["shown_where_it_was_said_quiet"])
        self.assertFalse(v["run"]["bit_5_as_said"])
        qj = record_of(v0, 0, 0xA00)[1]

        def four(words, r):                               # four places of that frame other than stored, and the bit after it: nothing was said of the record
            words[frame_at(r, quiet, qj, 50)] ^= 0xF
            shown(words, r)
        b = tampered(ZERO, four)["bit_5"]
        self.assertEqual((b["nothing_said_of_records"], b["shown_where_nothing_was_said"], b["shown_where_it_was_said_quiet"], b["as_said"]), ([quiet], [quiet], [], True))

    def test_a_register_the_status_and_a_run_cut_short(self):
        p, r, v0 = clean(ZERO, 0)

        def cor1(words, r):
            words[r.hb + 5 * REC + T.FARBLK + 4] ^= 0x100     # the last of the five registers before the first state — COR1 — with RBCRC_EN
        v = tampered(ZERO, cor1)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "COR1 reads 0xf0000100; S4.0 read 0xf0000000 — RBCRC_EN IS SET"), v["problems"][:4])

        def edge(words, r):
            words[3 + r.hb + 9 * REC] |= 1                # the status of a read of the list with a falling edge of INIT
        v = tampered(ZERO, edge)
        self.assertTrue(has(v, "an edge of INIT is recorded in INT_STS") and has(v, "record 9) that was not there before the run"), v["problems"][:4])
        self.assertEqual(v["init_edges"][0]["record"], 9)
        late = v0["writes"][1]["records"][4]

        def after(words, r):
            words[3 + r.hb + late * REC] |= 1
        self.assertTrue(has(tampered(ZERO, after), "that was not there before the run — after 2 write(s)"))

        def before(words, r):
            words[10] |= 0x2
        self.assertTrue(has(tampered(ZERO, before), "already records an edge of INIT (bits 0x2)"))

        def anomalous(words, r):
            words[4] = 1
        self.assertTrue(has(tampered(ZERO, anomalous), "1 anomalous read(s)"))
        v = judged(ZERO, 0, p, r, words=r.words[:r.hb + 20 * REC])
        self.assertIn(v["verdict"], ("FAIL", "INVALID"))


def the_set(part: str, k: int) -> tuple[dict, dict]:
    """The set of a run as the build writes it, with the lists of the made-up device in the place of the board's and
    the word for COR1 as the run script fills it in. (The sets are there: every test that comes here has made them
    ready in its setUp.)"""
    name, p = ste.set_name(part, k), plan(part, k)
    exp = s1a_run.with_cor1(name, json.loads(s1a_run.STAGES[name]["expected"].read_text()), {"cor1_in_s4_0": H.COR1})
    par = list(exp["params"])
    for i, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
        par[i] = f"{v:08x}"
    return p, dict(exp, params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])], acc=[f"{w:08x}" for w in p["acc"]],
                   wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                   console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])


def run4e(part: str, k: int, srlw: str = "", fault: str = "", out: Path | None = None, bit5: bool = True):
    """Run k of a part through the run script, on the pretend board, over the made-up device."""
    name = ste.set_name(part, k)
    p, exp = the_set(part, k)
    out = Path(scratch_dirs.mkdtemp(prefix="smout44e_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    (out / "wblk.bin").write_bytes(s1a_run.wblk_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"), wblk_file=str(out / "wblk.bin"))
    tmp = Path(scratch_dirs.mkdtemp(prefix="smsrl44e_"))
    (tmp / "srlmap.txt").write_text("".join("%d %d %x %d %d %d\n" % c for c in SRL_CELLS))
    env = {"SM_SRLMAP": str(tmp / "srlmap.txt"), "SM_SHIFTS": "allowed"}
    if bit5:
        env["SM_BIT5"] = "rule"
    if srlw:
        env["SM_SRLW"] = srlw
    pl = s1a_run.pl_file(exp).read_bytes()
    u = H.Board10(fault, far_rule="skip", card_has_s2a=True, cells=CELLS, env=env, **H8.device(CENSUS, WHOLE))
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(), len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", f"s44e000{k}.bin", name)
    return rec, u, out


class ThroughTheRunScript(unittest.TestCase):
    """The rehearsal: a run made, stored and judged as a board's would be."""

    def setUp(self) -> None:
        H9.prepared()

    def test_a_run_of_each_part_passes_and_is_stored_whole(self):
        for part, k in ((ZERO, 0), (ONE, 3)):
            with self.subTest(part=part):
                rec, u, out = run4e(part, k)
                name = ste.set_name(part, k)
                self.assertEqual((rec["verdict"], rec["problems"], rec.get("stop"), rec["stage"], rec["result_layout"]), ("PASS", [], None, name, name))
                self.assertEqual(rec["cor1"], {"word": "f0000000", "from": "evidence/s4_0_17A6/run/verdict.json"})
                self.assertEqual(rec["result_words"], plan(part, k)["result_words"])
                self.assertEqual(sorted(f.name for f in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json", "wblk.bin"])
                self.assertEqual(json.loads((out / "run.json").read_text())["verdict"], "PASS")
                v = json.loads((out / "verdict.json").read_text())
                self.assertEqual((v["verdict"], v["run"]["part"], v["run"]["run"], v["run"]["went_through"], v["run"]["bit_5_as_said"], v["run"]["every_place_as_said"],
                                  v["run"]["address"], len(v["table"])), ("PASS", part, k, True, True, True, "0x%08x" % MADE_UP[k][0], MADE_UP[k][2]))
                cmds = [s["cmd"] for s in rec["steps"]]
                self.assertIn(f"loady {s1a_run.WBLK_ADDR:08x}", cmds)
                self.assertLess(cmds.index(f"crc32 {s1a_run.WBLK_ADDR:08x} {4 * len(plan(part, k)['wblk']):x}"), cmds.index(f"go {s1a_run.IMG_ADDR:08x}"),
                                "the block is held in RAM before the start")

    def test_a_run_that_stops_at_reading_c_is_stored_and_failed_with_the_one_line(self):
        rec, u, out = run4e(ZERO, 0, "unkept")
        self.assertEqual((rec["verdict"], rec["judge"]), ("FAIL", "FAIL"))
        self.assertEqual(rec["console"][1][:28], "SM10 end status=00000b42 rec")
        v = json.loads((out / "verdict.json").read_text())
        self.assertEqual((v["header"]["status"], v["run"]["a_named_outcome"], v["problems"]), ("0xb42", True, [STOP.format(w=0, cell=2, n=1, place=AMONG)]))
        self.assertEqual(json.loads((out / "run.json").read_text())["verdict"], "FAIL", "a stop is a stop: nothing takes this run for one that went through")
        self.assertTrue((out / "result.bin").is_file())

    def test_a_place_not_as_said_is_stored_as_a_run_that_passes(self):
        rec, u, out = run4e(ONE, 1, "out:none")
        v = json.loads((out / "verdict.json").read_text())
        self.assertEqual((rec["verdict"], rec["problems"], v["run"]["every_place_as_said"], v["run"]["places_as_said"], len(v["run"]["places_not_as_said"])), ("PASS", [], False, 0, 26))


def stored_run(part: str, k: int, srlw: str = "", bit5: bool = True, fault: str = "") -> Path:
    """A stored run of the pretend board, made once and copied by whoever needs it."""
    def make():
        rec, u, out = run4e(part, k, srlw, fault=fault, bit5=bit5)
        assert fault or (rec["problems"] == [] and rec["verdict"] == rec["judge"]), rec
        return out
    return once(("stored 4.4e", part, k, srlw, bit5, fault), make)


OWNERS = "going on past it is the owner's to say (--past {name}); if the run wrote, the board is switched off and on by hand first, and the run is committed as it stands"


class TheChain(unittest.TestCase):
    """A part as a chain over the made-up device: four runs, in their order."""

    def setUp(self) -> None:
        H9.prepared()
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain44e_")) / "chain"
        self.calls: list[int] = []

    def the_part(self, part: str = ZERO) -> tuple[list[dict], list[dict]]:
        return once(("the part over the made-up device, 4.4e", part), lambda: ([the_set(part, k)[1] for k in range(RUNS)], [known() for _ in range(RUNS)]))

    def runner(self, part: str = ZERO, how: dict | None = None):
        """`how`: (the run) -> what the twin is told for it (srlw, bit5, fault)."""
        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            shutil.copytree(stored_run(part, k, **(how or {}).get(k, {})), out)
        return run

    def drive(self, part: str = ZERO, how: dict | None = None, **kw) -> dict:
        kw.setdefault("committed", lambda path: "")     # the directories here are in no repository: said to be committed, unless a test asks
        kw.setdefault("map_name", "the made-up map")
        return CH.drive(self.root, part, *self.the_part(part), kw.pop("runner", self.runner(part, how)), **kw)

    def assess(self, part: str = ZERO, **kw) -> dict:
        return CH.assess(self.root, part, *self.the_part(part), **kw)

    def test_run_0_alone_then_the_others_in_their_order_and_the_description(self):
        said: list[str] = []
        not_yet = "run00 has files that are not in the last commit as they stand: ['run.json']"
        a = self.drive(committed=lambda path: not_yet, say=said.append)
        self.assertEqual((a["state"], self.calls, a.get("blocked")), ("go on", [0], None))
        self.assertEqual(a["held"], "no further run before run00 is committed as it stands: " + not_yet)
        self.assertEqual(said, ["run00: s4_4ez0, 0x00000b03 word 10, went through: 26 of 26 places as said beforehand, bit 5 as said — go on"])
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["held"], a["held"])
        self.assertEqual((self.root / "prober.bin").read_bytes(), s1a_run.IMAGE.read_bytes(), "the image the runs are made with is kept with them")
        self.assertFalse((self.root / CH.MAP).exists())
        asked: list[Path] = []
        a = self.drive(committed=lambda path: asked.append(path) or "", max_new=1)
        self.assertEqual((a["state"], self.calls, len(a["runs"])), ("go on", [0, 1], 2))
        self.assertEqual({p.name for p in asked}, {"run00"})
        a = self.drive()
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [0, 1, 2, 3], ["go on", "go on", "go on", "complete"]))
        self.assertEqual([(r["dir"], r["run"], r["set"], r["outcome"], r["places"], r["places_as_said"], r["every_place_as_said"], r["address"], r["word"]) for r in a["runs"]],
                         [(f"run0{k}", k, f"s4_4ez{k}", "went through", n, n, True, f"{far:#010x}", word) for k, (far, word, n, _, _, _) in enumerate(MADE_UP)])
        self.assertEqual([r["left_out"] for r in a["runs"]], [m[3] for m in MADE_UP])
        c = a["closing"]
        self.assertEqual((c["problems"], c["places"], c["in_a_table"], c["counts"], c["went_through"], c["stopped_at_reading_c"]),
                         ([], 256, 116, {"as_said": 116, "not_as_said": 0, "not_asked": 0, "not_written": 140}, [0, 1, 2, 3], []))
        self.assertEqual(c["outcome"], "of the 256 places of S2.4's map 116 are in a run's table: 116 written, written back and as said beforehand — the design read "
                                       "that output turned and no other, and a second write turned it back — 0 written, written back and not as said, 0 not asked, "
                                       "their run not having come to both their writes; 140 are in no run of this round")
        self.assertIn("the inverted ones, and those with another place of their cell in the two frames a write reads back", c["what_it_cannot_show"])
        stored = json.loads((self.root / "chain.json").read_text())
        self.assertEqual((stored["state"], stored["step"], stored["round"], stored["part"], stored["runs_planned"], stored["closing"], stored["write_map_file"]),
                         ("complete", "s4_4e", 1, "zero", 4, c, "there"))
        self.assertNotIn("_closing", stored)
        self.assertNotIn("_table", stored["runs"][0])
        self.assertNotIn("rows", stored["closing"])
        doc = json.loads((self.root / CH.MAP).read_text())
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        self.assertEqual((doc["part"], doc["round"], doc["places"], doc["counts"], doc["held_to"], len(doc["entries"]), doc["design"]),
                         ("zero", 1, 256, c["counts"], "the made-up map", 256, DESIGN["name"]))
        self.assertEqual([(x["dir"], x["run"], x["address"], x["word"], x["places"]) for x in doc["runs"]],
                         [(f"run0{k}", k, f"{far:#010x}", word, n) for k, (far, word, n, _, _, _) in enumerate(MADE_UP)])
        self.assertEqual([x["result_sha256"] for x in doc["runs"]], [hashlib.sha256((self.root / f"run0{k}" / "result.bin").read_bytes()).hexdigest() for k in range(4)])
        self.assertEqual(self.assess()["state"], "complete")
        a = self.drive()
        self.assertEqual((a["state"], self.calls), ("complete", [0, 1, 2, 3]), "a complete chain makes no run")
        # a run that no longer stands: the description of the earlier look is taken away
        shutil.rmtree(self.root / "run03")
        a = self.assess()
        self.assertEqual((a["state"], a["write_map_file"]), ("go on", "there"))
        a = self.drive(max_new=0)
        self.assertEqual((a["state"], (self.root / CH.MAP).exists(), "write_map_file" in a), ("go on", False, False))
        self.assertNotIn("write_map_file", json.loads((self.root / "chain.json").read_text()))

    def test_part_2_is_a_chain_of_its_own(self):
        a = self.drive(ONE)
        self.assertEqual((a["state"], a["part"], [r["set"] for r in a["runs"]], a["closing"]["counts"]["as_said"]), ("complete", "one", [f"s4_4eo{k}" for k in range(4)], 116))
        doc = json.loads((self.root / CH.MAP).read_text())
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        self.assertEqual((doc["part"], doc["the_registers_before"]), ("one", TB.BEFORE[ONE]))
        self.assertEqual({e["bit"]["before_the_first_write"] for e in doc["entries"] if e["state"] == "as_said"}, {1})
        # and a run of part 1 in it is none of its runs
        shutil.rmtree(self.root / "run02")
        shutil.copytree(stored_run(ZERO, 2), self.root / "run02")
        a = self.assess(ONE)
        self.assertEqual((a["state"], a["why"]), ("halted", ["run02: the run record is of stage s4_4ez2: the runs of a part are made in their order, and this directory is run 2's "
                                                             "(s4_4eo2)", "run02: the run directories after it were not looked at: ['run03']"]))

    def test_a_place_not_as_said_halts_it_for_the_owner(self):
        said: list[str] = []
        a = self.drive(how={1: {"srlw": "out:none"}}, say=said.append)
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", [0, 1], ["go on", "halt: the owner's to say"]))
        self.assertEqual(said[-1], "run01: s4_4ez1, 0x00000b03 word 11, went through: 0 of 26 places as said beforehand, NOT as said: cells [66, 68, 72, 74, 76, 80, 82, 84], "
                                   "bit 5 as said — halt: the owner's to say")
        line = ("run01: 26 place(s) of it are not as section 63 says beforehand (cells [66, 68, 72, 74, 76, 80, 82, 84]; 26 of 26 asked; the frames with the last place "
                "turned over as said: True)")
        self.assertEqual(a["why"], [line, "run01: " + OWNERS.format(name="run01")])
        self.assertEqual(a["after_a_halt"], CH.AFTER_A_HALT)
        self.assertEqual(self.drive(how={1: {"srlw": "out:none"}})["state"], "halted")
        self.assertEqual(self.calls, [0, 1], "a halted chain makes no run")
        asked: list[str] = []
        a = self.drive(past=("run01",), committed=lambda path: asked.append(path.name) or ("not committed" if path.name == "run01" else ""))
        self.assertEqual((a["state"], a["held"], asked, self.calls), ("go on", "no further run before run01 is committed as it stands: not committed", ["run00", "run01"], [0, 1]))
        a = self.drive(past=("run01",))
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]], a["past"]),
                         ("complete", [0, 1, 2, 3], ["go on", "gone past, on the owner's word", "go on", "complete"], ["run01"]))
        self.assertEqual(a["closing"]["counts"], {"as_said": 90, "not_as_said": 26, "not_asked": 0, "not_written": 140})
        doc = json.loads((self.root / CH.MAP).read_text())
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        self.assertEqual({tuple(e["not_as_said"]) for e in doc["entries"] if e["state"] == "not_as_said"}, {(NOT_READ,)})
        self.assertEqual(self.assess()["state"], "halted", "the owner's word is given every time")
        a = self.assess(past=("run01", "run02"))
        self.assertEqual((a["state"], a["why"]), ("halted", ["--past names ['run02']: the chain holds no run there that is left to the owner"]))

    def test_the_frames_with_the_last_place_turned_over_not_as_said_halt_it_too(self):
        a = self.drive(how={2: {"srlw": "alone"}})
        self.assertEqual((a["state"], self.calls), ("halted", [0, 1, 2]))
        self.assertEqual(a["why"][0], "run02: 0 place(s) of it are not as section 63 says beforehand (cells []; 32 of 32 asked; the frames with the last place turned over as "
                                      "said: False)")

    def test_a_stop_at_reading_c_halts_it_and_the_run_is_not_made_again(self):
        a = self.drive(how={0: {"srlw": "unkept"}})
        self.assertEqual((a["state"], self.calls, a["runs"][0]["outcome"], a["runs"][0]["decision"]), ("halted", [0], "stopped at reading C", "halt: the owner's to say"))
        self.assertEqual(a["why"], ["run00: " + STOP.format(w=0, cell=2, n=1, place=AMONG), "run00: " + OWNERS.format(name="run00")])
        a = self.drive(how={0: {"srlw": "unkept"}}, past=("run00",))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["decision"]), ("complete", [0, 1, 2, 3], "gone past, on the owner's word"))
        c = a["closing"]
        self.assertEqual((c["counts"], c["went_through"], c["stopped_at_reading_c"]), ({"as_said": 90, "not_as_said": 0, "not_asked": 26, "not_written": 140}, [1, 2, 3], [0]))
        doc = json.loads((self.root / CH.MAP).read_text())
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        first = next(e for e in doc["entries"] if e["cell"] == 2 and not e["inverted"])   # the place whose write stopped the run
        self.assertEqual((first["state"], first["bit"]["after_the_first_write"], first["evidence"]["run"], first["not_as_said"]), ("not_asked", 0, "run00", []))
        self.assertEqual({e["bit"]["after_the_first_write"] for e in doc["entries"] if e["state"] == "not_asked" and e["cell"] != 2}, {None})

    def test_bit_5_not_as_said_halts_it_for_the_owner(self):
        said: list[str] = []
        a = self.drive(how={0: {"bit5": False}}, say=said.append)
        self.assertEqual((a["state"], self.calls), ("halted", [0]))
        self.assertEqual(said, ["run00: s4_4ez0, 0x00000b03 word 10, went through: 26 of 26 places as said beforehand, bit 5 NOT as said — halt: the owner's to say"])
        self.assertTrue(a["why"][0].startswith("run00: bit 5 of the status did not show after exactly the records it was said to: it showed after 0 and was said for 79 (where "
                                               "said quiet: []; said and not shown: ["), a["why"][0])
        self.assertEqual(a["why"][1], "run00: " + OWNERS.format(name="run00"))
        self.assertEqual(self.drive(how={0: {"bit5": False}}, past=("run00",), max_new=1)["state"], "go on")
        self.assertEqual(self.calls, [0, 1])

    def test_a_run_found_wanting_is_not_left_to_the_owner(self):
        """A run with places not as said whose record shows a restart: it halts the chain for good, and nothing of it
        is put to the owner."""
        self.drive(how={0: {"srlw": "out:none"}})
        d = self.root / "run00"
        rec = json.loads((d / "run.json").read_text())
        (d / "run.json").write_text(json.dumps(dict(rec, restart="data abort")))
        a = self.assess(past=("run00",))
        self.assertEqual((a["state"], a["why"], a["runs"][0]["owners"], a["runs"][0]["decision"]),
                         ("halted", ["run00: a reply showed an exception or a restart: data abort"], [], "halt"))

    def test_the_last_run_gone_past_on_the_owner_s_word(self):
        a = self.drive(how={3: {"srlw": "out:none"}})
        self.assertEqual((a["state"], self.calls, a["runs"][3]["decision"], (self.root / CH.MAP).exists()), ("halted", [0, 1, 2, 3], "halt: the owner's to say", False))
        a = self.drive(how={3: {"srlw": "out:none"}}, past=("run03",))
        self.assertEqual((a["state"], [r["decision"] for r in a["runs"]]), ("complete", ["go on", "go on", "go on", "gone past, on the owner's word"]))
        self.assertEqual((a["closing"]["counts"], (self.root / CH.MAP).exists()), ({"as_said": 84, "not_as_said": 32, "not_asked": 0, "not_written": 140}, True))

    def test_a_status_bit_no_clean_run_has_shown_halts_it_for_the_owner(self):
        real_ = CH.status_seen.seen
        CH.status_seen.seen = lambda v: {"bits": [{"bit": 9}, {"bit": 5}]}
        try:
            a = self.drive(max_new=1)
        finally:
            CH.status_seen.seen = real_
        self.assertEqual((a["state"], a["runs"][0]["status_bits_other_than_bit_5"]), ("halted", [9]))
        self.assertEqual(a["why"][0], "run00: bit(s) [9] of the status showed in it: outside the error mask, not in the status of any clean run so far, and not bit 5 "
                                      "(python3 host/status_seen.py on the run says where)")

    def test_anything_else_halts_it_for_good(self):
        a = self.drive(how={0: {"fault": "wreset@3"}})   # the design begins again at a write
        self.assertEqual((a["state"], self.calls, a["runs"][0]["decision"], a["runs"][0]["outcome"]), ("halted", [0], "halt", None))
        self.assertTrue(any("run00: the judge says FAIL: [" in w for w in a["why"]), a["why"])
        self.assertEqual(self.assess(past=("run00",))["state"], "halted", "no word of the owner goes past such a run")
        self.assertEqual(self.drive(how={0: {"fault": "wreset@3"}}, past=("run00",))["state"], "halted")
        self.assertEqual(self.calls, [0])

    def test_what_is_stored_must_be_the_chain_s(self):
        self.drive(max_new=2)
        self.assertEqual(self.calls, [0, 1])
        d = self.root / "run01"

        def halts(line: str) -> None:
            a = self.assess()
            self.assertEqual(a["state"], "halted")
            self.assertTrue(any(line in w for w in a["why"]), a["why"])
        rec = json.loads((d / "run.json").read_text())
        verdict = (d / "verdict.json").read_text()
        (d / "verdict.json").write_text(json.dumps(dict(json.loads(verdict), verdict="FAIL")))
        halts("run01: the verdict stored beside the result is not what the judge says of the stored result")
        (d / "verdict.json").unlink()
        halts("run01: the verdict stored beside the result is not what the judge says of the stored result")
        (d / "verdict.json").write_text(verdict)
        self.assertEqual(self.assess()["state"], "go on")
        for change, line in (({"verdict": "FAIL"}, "run01: the run script's verdict is FAIL; the judge says PASS of the stored result"),
                             ({"restart": "data abort"}, "run01: a reply showed an exception or a restart: data abort"),
                             ({"went": False}, "run01: the prober was not started"), ({"stop": "no prompt"}, "run01: the run script stopped: no prompt"),
                             ({"problems": ["x"]}, "run01: the run script found: ['x']"), ({"card_verified": False}, "run01: the card copy was not verified"),
                             ({"board_crc32": "00000000"}, "run01: the stored result is not the one whose checksum the board gave"),
                             ({"stage": "s4_4ez0"}, "run01: the run record is of stage s4_4ez0: the runs of a part are made in their order, and this directory is run 1's (s4_4ez1)"),
                             ({"stage": "s4_4c1"}, "run01: the run record is of stage s4_4c1:")):
            (d / "run.json").write_text(json.dumps(dict(rec, **change)))
            halts(line)
        (d / "run.json").write_text(json.dumps(dict(rec, cor1=dict(rec["cor1"], word="f0000100"))))   # what the chain of S4.3 asks of a run: the block, the word for COR1
        halts(f"run01: the run record says the run was given f0000100 for COR1; the set in force has {self.the_part()[0][1]['params'][s1a_run.P_COR1]}")
        (d / "run.json").write_text(json.dumps(rec))
        block = (d / "wblk.bin").read_bytes()
        (d / "wblk.bin").write_bytes(block[:-1] + bytes([block[-1] ^ 1]))
        halts("run01: the write block kept beside the run is not the block planned for it")
        (d / "wblk.bin").unlink()
        halts("run01: no write block is kept beside the run")
        (d / "wblk.bin").write_bytes(block)
        self.assertEqual(self.assess()["state"], "go on")
        (d / "run.json").write_text("[]")
        halts("run01: the run record is not a record")
        (d / "run.json").unlink()
        halts("run01: there is no run record")
        (d / "run.json").write_text(json.dumps(rec))
        result = (d / "result.bin").read_bytes()
        (d / "result.bin").write_bytes(result + b"\0")
        halts("run01: the stored result is not the one whose checksum the board gave")
        (d / "result.bin").unlink()
        halts("run01: there is no stored result")
        (d / "result.bin").write_bytes(result)
        real_ = JE.judge_run

        def raises(*a):
            raise KeyError("x")
        CH.s4_4e_judge.judge_run = raises
        try:
            halts("run00: the judge could not judge the stored result: KeyError: 'x'")
        finally:
            CH.s4_4e_judge.judge_run = real_
        self.assertEqual(self.assess()["state"], "go on")
        # the directories
        (self.root / "run03").mkdir()
        halts("the run directories are not run00, run01, ... without a gap: ['run00', 'run01', 'run03']")
        (self.root / "run03").rmdir()
        (self.root / "run02").write_text("")
        halts("what has the name of a run and is not a directory: ['run02']")
        (self.root / "run02").unlink()
        for k in (2, 3, 4):
            shutil.copytree(stored_run(ZERO, min(k, 3)), self.root / f"run0{k}")
        halts("5 run directories for 4 runs")
        shutil.rmtree(self.root / "run04")
        (self.root / "aside").mkdir()
        a = self.assess()
        self.assertEqual((a["state"], a["set_aside"]), ("complete", ["aside"]))
        self.assertEqual(self.calls, [0, 1])

    def test_the_sets_must_be_the_part_s_and_the_tables_the_round_s(self):
        sets, knowns = self.the_part()
        self.assertEqual(CH.whole(sets, knowns), "")
        none = "the part has not a set, and a record of what is known, for each of its runs"
        self.assertEqual((CH.whole(sets[:3], knowns), CH.whole(sets, knowns[:3]), CH.whole(sets + sets[:1], knowns + knowns[:1])), (none, none, none))
        self.assertEqual(CH.whole(sets[:3] + [dict(sets[3], image_sha256="0" * 64)], knowns), "the sets of the part do not declare the same image and the same design")
        self.assertEqual(CH.whole(sets[:1] + [dict(sets[1], pl_design={})] + sets[2:], knowns), "the sets of the part do not declare the same image and the same design")
        self.assertEqual(CH.whole(sets, [dict(knowns[0], srl_map={"entries": []})] + knowns[1:])[:62], "the runs of the part cannot be had from what is known: ValueEr")
        a = CH.assess(self.root, ZERO, sets[:3], knowns)
        self.assertEqual((a["state"], a["why"], a["runs"]), ("halted", [none], []))
        a = self.drive()
        self.assertEqual(a["state"], "complete")
        real_ = CH.s4_4e_table.close
        CH.s4_4e_table.close = lambda runs, census, srl_map: dict(real_(runs[:3], census, srl_map))
        try:
            a = self.assess()
            self.assertEqual((a["state"], a["why"]), ("halted", ["32 place(s) the round's rule takes are in no run's table"]))
            a = self.drive()
            self.assertEqual((a["state"], (self.root / CH.MAP).exists()), ("halted", False))

            def raises(*x):
                raise ValueError("no map")
            CH.s4_4e_table.close = raises
            self.assertEqual(self.assess()["why"], ["the tables of the runs cannot be closed over S2.4's map: ValueError: no map"])
        finally:
            CH.s4_4e_table.close = real_

    def test_nothing_is_sent_where_the_run_could_not_be_made(self):
        a = self.drive(refuses=lambda k, out: f"the run script refuses run {k} into {out.name}")
        self.assertEqual((a["state"], a["held"], a.get("blocked"), self.calls), ("go on", "nothing was sent: the run script refuses run 0 into run00", True, []))
        self.assertFalse((self.root / "run00").exists())

        self.drive(max_new=1)                             # with run 0 stored and the image kept with it, a build that is another image
        self.assertEqual(self.calls, [0])
        real_ = s1a_run.IMAGE
        other = Path(scratch_dirs.mkdtemp(prefix="smimg44e_")) / "prober.bin"
        other.write_bytes(real_.read_bytes() + b"\0")
        s1a_run.IMAGE = other
        try:
            a = self.drive(max_new=1)
        finally:
            s1a_run.IMAGE = real_
        self.assertEqual((a["state"], a["held"], a.get("blocked"), self.calls),
                         ("go on", "nothing was sent: the image of the build, which the run script would load, is not the image the set declares", True, [0]))
        shutil.rmtree(self.root)
        self.calls.clear()

        def cannot(k, out):
            raise RuntimeError("the board did not come up fresh")
        a = self.drive(runner=cannot)
        self.assertEqual((a["held"], a["blocked"], (self.root / "run00").exists()), ("the board did not come up fresh", True, False))
        a = self.drive(runner=lambda k, out: None, max_new=1)   # a runner that leaves nothing: a run directory without a record
        self.assertEqual((a["state"], a["why"]), ("halted", ["run00: there is no run record"]))
        real_ = s1a_run.IMAGE
        other = Path(scratch_dirs.mkdtemp(prefix="smimg44e_")) / "prober.bin"
        other.write_bytes(real_.read_bytes() + b"\0")
        shutil.rmtree(self.root)
        s1a_run.IMAGE = other
        try:
            a = self.drive()
        finally:
            s1a_run.IMAGE = real_
        self.assertEqual((a["state"], a["why"], self.calls), ("halted", ["the image of the build is not the image the set declares"], []))

    def test_the_command(self):
        real_ = CH.the_part
        CH.the_part = lambda part: self.the_part(part)

        def run(*argv) -> tuple[int, list[str]]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = CH.main(list(argv))
            return rc, out.getvalue().splitlines()
        try:
            rc, lines = run("--part", "zero", "--dir", str(self.root))
            self.assertEqual((rc, lines[-1], self.root.exists()), (0, "0 run(s) stored of 4; the chain: go on", False), "without --go nothing is written")
            self.drive(how={1: {"srlw": "out:none"}})
            rc, lines = run("--part", "zero", "--dir", str(self.root))
            self.assertEqual((rc, lines[-2], lines[-1]), (1, f"HALTED — {CH.AFTER_A_HALT}", "2 run(s) stored of 4; the chain: halted"))
            rc, lines = run("--part", "zero", "--dir", str(self.root), "--past", "run01")
            self.assertEqual((rc, lines[-1]), (0, "2 run(s) stored of 4; the chain: go on"))
            self.drive(how={1: {"srlw": "out:none"}}, past=("run01",))
            rc, lines = run("--part", "zero", "--dir", str(self.root), "--past", "run01")
            self.assertEqual((rc, lines[-1]), (0, "4 run(s) stored of 4; the chain: complete"))
            self.assertNotIn("_closing", "".join(lines))
            shutil.rmtree(self.root / "run03")
            rc, lines = run("--part", "zero", "--dir", str(self.root), "--past", "run01")
            self.assertEqual((rc, lines[-2]), (0, f"{self.root / CH.MAP} is there, and the chain is not complete: it is of an earlier look, and is taken away when the chain is driven"))

            def refuse(part):
                raise ValueError("no such set")
            CH.the_part = refuse
            self.assertEqual(run("--part", "one", "--dir", str(self.root)), (2, ["REFUSED: the sets of the part cannot be had: no such set"]))
        finally:
            CH.the_part = real_
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            CH.main(["--part", "two", "--dir", str(self.root)])


def tables(part: str = ZERO) -> list[dict]:
    return [{"dir": f"run0{k}", "run": k, "table": clean(part, k)[2]["table"], "result_sha256": "0" * 64, "address": f"{MADE_UP[k][0]:#010x}", "word": MADE_UP[k][1]}
            for k in range(RUNS)]


class TheTable(unittest.TestCase):
    """The tables of a part's runs closed into one, and the description."""

    def test_the_runs_together_are_the_round(self):
        c = TB.close(tables(), CENSUS, SRL_MAP)
        self.assertEqual((c["problems"], c["places"], c["in_a_table"], c["counts"]), ([], 256, 116, {"as_said": 116, "not_as_said": 0, "not_asked": 0, "not_written": 140}))
        self.assertEqual(len(c["states"]), 256)
        why = [s["why"] for s in c["states"].values() if s["state"] == "not_written"]
        self.assertEqual((why.count(TB.INVERTED), why.count(TB.BESIDE), why.count(TB.NO_RUN)), (128, 12, 0))
        self.assertEqual(c["states"]["0x00000b03/10/3"], {"state": "not_written", "why": TB.BESIDE}, "register 0, output 6")
        self.assertEqual(c["states"]["0x00000b04/30/3"], {"state": "not_written", "why": TB.INVERTED})
        self.assertEqual(c["states"]["0x00000b03/10/1"], {"state": "as_said"})
        self.assertEqual((c["rows"]["0x00000b03/10/1"]["run"], c["rows"]["0x00000b03/10/1"]["dir"], c["rows"]["0x00000b05/11/0"]["run"], c["rows"]["0x00000b05/11/0"]["dir"]),
                         (0, "run00", 3, "run03"))
        for key in ("places_in_two_tables", "places_the_rule_takes_in_no_table", "places_in_a_table_the_map_does_not_have", "places_not_the_cell_the_map_has",
                    "places_in_a_table_of_another_run_than_the_rule_s"):
            self.assertEqual(c[key], [], key)

    def test_what_is_not_the_round(self):
        t = tables()

        def said(runs) -> tuple:
            c = TB.close(runs, CENSUS, SRL_MAP)
            return c["problems"], c["outcome"]
        problems, outcome = said(t[:1] + t[2:])
        self.assertEqual((problems, outcome), (["26 place(s) the round's rule takes are in no run's table"], "not the round: 26 place(s) the round's rule takes are in no run's table"))
        c = TB.close(t[:1] + t[2:], CENSUS, SRL_MAP)
        self.assertEqual((c["counts"], c["states"]["0x00000b03/11/1"]), ({"as_said": 90, "not_as_said": 0, "not_asked": 0, "not_written": 166}, {"state": "not_written", "why": TB.NO_RUN}))
        self.assertEqual(said(t + [dict(t[1], dir="run04")])[0], ["26 place(s) are in the tables of two runs"])
        row = t[0]["table"][0]
        other = dict(t[0], table=[dict(row, address="0x00000b03/10/0")] + t[0]["table"][1:])      # the place of output 31, which this run has as well
        self.assertEqual(said([other] + t[1:])[0], ["1 place(s) are in the tables of two runs", "1 place(s) the round's rule takes are in no run's table"])
        other = dict(t[0], table=[dict(row, address="0x00000b03/50/0")] + t[0]["table"][1:])
        self.assertEqual(said([other] + t[1:])[0], ["1 place(s) the round's rule takes are in no run's table", "1 place(s) in a run's table are not in S2.4's map"])
        for change in ({"cell": 3}, {"inverted": True}):
            other = dict(t[0], table=[dict(row, **change)] + t[0]["table"][1:])
            self.assertEqual(said([other] + t[1:])[0], ["1 place(s) are not the cell, or not the kind of place, S2.4's map has for them"], change)
        swapped = [dict(t[0], run=1), dict(t[1], run=0)] + t[2:]
        self.assertEqual(said(swapped)[0], ["52 place(s) are in the table of a run the round's rule does not give them"])
        left = dict(t[0], table=t[0]["table"] + [dict(row, address="0x00000b03/10/3", cell=6)])      # a place the rule leaves out, in a table
        self.assertEqual(said([left] + t[1:])[0], ["1 place(s) are in the table of a run the round's rule does not give them"])
        # a place not as said, and one not asked: the round all the same
        rows = [dict(row, as_said=False, not_as_said=[NOT_READ]), dict(t[0]["table"][1], asked=False, as_said=None)] + t[0]["table"][2:]
        c = TB.close([dict(t[0], table=rows)] + t[1:], CENSUS, SRL_MAP)
        self.assertEqual((c["problems"], c["counts"]), ([], {"as_said": 114, "not_as_said": 1, "not_asked": 1, "not_written": 140}))
        self.assertEqual((c["states"][row["address"]], c["states"][t[0]["table"][1]["address"]]), ({"state": "not_as_said"}, {"state": "not_asked"}))
        self.assertIn("116 are in a run's table: 114 written, written back and as said beforehand", c["outcome"])
        self.assertIn("1 written, written back and not as said, 1 not asked, their run not having come to both their writes; 140 are in no run of this round", c["outcome"])

    def test_the_description(self):
        t = tables(ONE)
        rows = [dict(t[0]["table"][0], as_said=False, not_as_said=[NOT_READ]), dict(t[0]["table"][1], asked=False, as_said=None)] + t[0]["table"][2:]
        runs = [dict(t[0], table=rows)] + t[1:]
        c = TB.close(runs, CENSUS, SRL_MAP)
        doc = json.loads(json.dumps(TB.write_map(DESIGN, ONE, runs, SRL_MAP, c, "where the map is")))
        ok = jsonschema.Draft202012Validator(SCHEMA)
        ok.validate(doc)
        self.assertEqual((doc["schema"], doc["schema_version"], doc["label"], doc["design"], doc["round"], doc["part"], doc["the_registers_before"], doc["places"], doc["held_to"]),
                         ("srl_write_map", 1, "closed-book", DESIGN["name"], 1, "one", TB.BEFORE[ONE], 256, "where the map is"))
        self.assertEqual(doc["counts"], {"as_said": 114, "not_as_said": 1, "not_asked": 1, "not_written": 140})
        self.assertEqual([e["address"] for e in doc["entries"]], sorted((f"{far:#010x}/{w}/{b}" for a, m, far, w, b, inv in SRL_CELLS),
                                                                        key=lambda x: (int(x.split("/")[0], 16), int(x.split("/")[1]), int(x.split("/")[2]))))
        by = {e["address"]: e for e in doc["entries"]}
        e = by["0x00000b03/10/4"]                         # register 0, output 8: as said
        self.assertEqual((e["cell"], e["register"], e["output"], e["inverted"], e["state"], e["not_as_said"], e["evidence"]["run"], e["evidence"]["writes"]),
                         (8, 0, 8, False, "as_said", [], "run00", [4, 5]))
        self.assertEqual((e["bit"], e["evidence"]["records"]), (t[0]["table"][2]["bit"], t[0]["table"][2]["records"]))
        self.assertEqual(e["the_design_read_otherwise"]["turned_over"], [[{"register": 0, "output": 8, "cell": 8, "seen_from_the_place": "the output itself"}]])
        self.assertNotIn("why_not_written", e)
        self.assertEqual((by["0x00000b03/10/1"]["state"], by["0x00000b03/10/1"]["not_as_said"]), ("not_as_said", [NOT_READ]))
        e = by["0x00000b04/30/3"]
        self.assertEqual(e, {"address": "0x00000b04/30/3", "cell": 6, "register": 0, "output": 6, "inverted": True, "state": "not_written", "why_not_written": TB.INVERTED})
        self.assertEqual(by["0x00000b03/10/3"]["why_not_written"], TB.BESIDE)
        self.assertEqual(by["0x00000b04/25/0"], {"address": "0x00000b04/25/0", "cell": 0, "register": 0, "output": 0, "inverted": True, "state": "not_written",
                                                 "why_not_written": TB.INVERTED})
        self.assertIn("32 ones shifted into all four registers", doc["the_registers_before"])
        self.assertIn("32 zeros shifted into all four registers", TB.BEFORE[ZERO])
        # what the schema refuses
        for change in (lambda d: d["entries"][0].pop("why_not_written"), lambda d: by_state(d, "as_said")["not_as_said"].append("x"),
                       lambda d: by_state(d, "as_said").pop("evidence"), lambda d: by_state(d, "not_written").update(evidence=by_state(d, "as_said")["evidence"]),
                       lambda d: by_state(d, "as_said").update(why_not_written="x"), lambda d: by_state(d, "as_said").update(state="written"),
                       lambda d: d.update(part="up"), lambda d: d.update(round=2), lambda d: d.update(label="open"), lambda d: d["counts"].pop("not_asked"),
                       lambda d: d.pop("said_beforehand"), lambda d: d.update(more=1), lambda d: d.update(runs=[]),
                       lambda d: by_state(d, "as_said")["the_design_read_otherwise"]["turned_over"][0][0].update(more=1),
                       lambda d: by_state(d, "as_said")["the_design_read_otherwise"]["after_the_second_write"][0].append({"register": 0, "output": 0, "cell": 0, "more": 1}), lambda d: by_state(d, "as_said")["bit"].update(after_the_first_write=2)):
            bad = json.loads(json.dumps(doc))
            change(bad)
            self.assertFalse(ok.is_valid(bad))

    def test_the_stored_map_with_no_run(self):
        design, census, ram_map, srl_map = real()
        c = TB.close([], census, srl_map)
        why = [s["why"] for s in c["states"].values()]
        self.assertEqual((c["places"], c["counts"]["not_written"], why.count(TB.INVERTED), why.count(TB.BESIDE), why.count(TB.NO_RUN)), (256, 256, 128, 12, 116))
        self.assertEqual(c["problems"], ["116 place(s) the round's rule takes are in no run's table"])


def by_state(doc: dict, state: str) -> dict:
    return next(e for e in doc["entries"] if e["state"] == state)
