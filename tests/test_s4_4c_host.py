"""S4.4c and S4.4d on the host — docs/s4_plan.md, sections 49 and 50: the rule for the four places, the lists a run is
given, the eight sets, the frames S2.4 stored with the registers all zero, what is said of bit 5, the judge of the
step, and the run script's part.

The device is the made-up one of S4.3's tests (tests/test_s4_3_host.py), with a map of the shift registers made up
here, of the kinds of cell the stored map has: in the last four frames of the column of six, every output at a place
that reads it as it is; every output but the last of a register at a second place, which reads it inverted; the first
output of a register at a third, which in two of the four registers is marked as one that read otherwise before any
shift. What the judge is given as "stored with the
registers all zero" is what a run that shifts zeros in and only reads delivers.

What a write to a place of a shift register does on the twin is what the test says it does (SM_SRLW,
prober/twin_hal.c): no run of a board has made one, and the judge sets down whichever it is."""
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s2_4_states as st24  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_4_judge  # noqa: E402
import s4_4_states  # noqa: E402
import s4_4c_chain  # noqa: E402
import s4_4c_judge as JC  # noqa: E402
import s4_4c_states as stc  # noqa: E402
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

PLACE, SHIFT = stc.PLACE, stc.SHIFT
B = (0xB02, 0xB03, 0xB04, 0xB05)                       # the last four frames of the column of six
WHOLE = T8.READS                                       # the whole made-up device as one list of reads
LOG = 64 + 16                                          # where the log of the accesses begins in a result


def srl_cells() -> list[tuple[int, int, int, int, int, int]]:
    """(output, register, frame address, word, bit, inverted) a place, as the twin takes them; a register of 4 and
    more is a place of output 0 of register - 4 that reads otherwise before any shift. Register k has its places in
    word 10 + k, bit = output: as it is in the second frame (even outputs and the last) or the fourth (odd outputs and
    output 0), inverted in the first or the third — and no inverted place of the last output."""
    out = []
    for k in range(4):
        for a in range(32):
            out.append((a, k, B[3] if a == 0 else B[1] if (a % 2 == 0 or a == 31) else B[3], 10 + k, a, 0))
            if a < 31:
                out.append((a, k, B[2] if a == 0 else B[0] if a % 2 == 0 else B[2], 10 + k, a, 1))
        out.append((0, 4 + k, B[2], 20 + k, 0, 1))
    return out


def as_map(cells) -> dict:
    return {"entries": [dict({"address": f"{far:#010x}/{w}/{b}", "cell": 32 * (m % 4) + a, "inverted": bool(inv)}, **({stc.MARKED: {"reads": 1}} if m in (4, 6) else {}))
                        for a, m, far, w, b, inv in cells]}


SRL_CELLS = srl_cells()
SRL_MAP = as_map(SRL_CELLS)
# the four places of the made-up map, by the rule: (address, word, bit, inverted, cell, the address after)
MADE_UP = {1: (0xB03, 10, 2, False, 2, 0xB04), 2: (0xB02, 10, 2, True, 2, 0xB03), 3: (0xB04, 20, 0, True, 0, 0xB05), 4: (0xB03, 10, 31, False, 31, 0xB04)}


def plan(kind: str, k: int = 1, srl_map: dict = SRL_MAP) -> dict:
    return stc.plan(kind, k, DESIGN, CENSUS, RAM_MAP, srl_map)


def base_frames() -> dict:
    """What a run that shifts 32 zeros in and only reads delivers of every frame of the made-up device."""
    def make():
        states = st24.find_run()[:1]
        e = st24.accesses(states, DESIGN)
        r = T9.Run(states=states, entries=e, reads=WHOLE, cells=CELLS, srl_cells=SRL_CELLS, shifts=True, w19=st9.may_write(e, DESIGN))
        assert r.status == 1, hex(r.status)
        return {int(far, 16): words for far, words in s4_judge.frames_of_state_0(r.words).items()}
    return once("frames of the made-up device, registers all zero", make)


def known(**over) -> dict:
    kn = dict(DESIGN, census=CENSUS, ram_map=RAM_MAP, srl_map=SRL_MAP, registers_under_s2a=dict(H.UNDER), cor1_in_s4_0=H.COR1,
              frames_all_zero={"frames": base_frames(), "from": ["made up"]})
    kn.update(over)
    return {a: b for a, b in kn.items() if b is not None}


def twin(kind: str, k: int = 1, srlw: str = "", fault: str = "", bit5: bool = True, entries=None, wblk=None, **more) -> tuple[dict, T.Run]:
    p = plan(kind, k)
    return p, T.Run("x", fault=fault, entries=p["entries"] if entries is None else entries, wblk=p["wblk"] if wblk is None else wblk, reads=p["reads"],
                    cells=CELLS, srl_cells=SRL_CELLS, bit5=bit5, shifts=True, srlw=srlw, **more)


def planned(p: dict, r: T.Run, entries=None, wblk=None) -> list[int]:
    return (list(r.params) + s2_2_shares.list_words(p["reads"]) + (p["acc"] if entries is None else st9.acc_words(entries, DESIGN))
            + (p["wblk"] if wblk is None else wblk))


def judged(kind: str, k: int, p: dict, r: T.Run, kn: dict | None = None, words=None, plan_words=None) -> dict:
    return JC.judge_run(r.words if words is None else words, known() if kn is None else kn, planned(p, r) if plan_words is None else plan_words, kind, k)


def clean(kind: str, k: int = 1, srlw: str = "") -> tuple[dict, T.Run, dict]:
    """A run of the twin with no fault, under one of the things a write to a place may do, and its verdict."""
    def make():
        p, r = twin(kind, k, srlw)
        return p, r, judged(kind, k, p, r)
    return once(("clean 4.4c", kind, k, srlw), make)


def tampered(kind: str, change, k: int = 1, srlw: str = "", kn: dict | None = None) -> dict:
    """The verdict on a clean run's words with something changed: `change(words, r)` changes them in place."""
    p, r, _ = clean(kind, k, srlw)
    words = list(r.words)
    change(words, r)
    return judged(kind, k, p, r, kn=kn, words=words)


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
    return once("the stored documents, 4.4c", lambda: (json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text()),
                                                       json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text())))


def said(place: dict) -> tuple:
    return (place["address"], place["word"], place["bit"], place["inverted"], place["cell"], place["next"])


class TheRule(unittest.TestCase):
    def test_the_four_places_on_the_stored_map(self):
        """Section 49's table, from the map S2.4 stored and the census: the place, whether it reads inverted, its
        cell, the address after it, and the other places of its cell."""
        design, census, ram_map, srl_map = real()
        want = {1: ((0x1821, 40, 15, False, 4, 0x1822), stc.AS_IT_IS, [(0x1820, 40, 14, True)]),
                2: ((0x1820, 40, 14, True, 4, 0x1821), stc.PARTNER, [(0x1821, 40, 15, False)]),
                3: ((0x1822, 40, 15, True, 0, 0x1823), stc.OTHERWISE, [(0x1822, 40, 14, True), (0x1823, 40, 15, False)]),
                4: ((0x1821, 40, 0, False, 31, 0x1822), stc.ONLY, [])}
        for kind in stc.KINDS:
            for k in range(1, 5):
                at = stc.plan(kind, k, design, census, ram_map, srl_map)["place"]
                self.assertEqual((said(at), at["rule"], [(q["address"], q["word"], q["bit"], q["inverted"]) for q in at["others"]]), want[k], (kind, k))
                self.assertEqual((at["register"], at["output"], at["flip"], at["bit_before"]), (0, at["cell"], at["word"] << 8 | at["bit"], int(at["inverted"])))
        by_cell = stc.places_of(srl_map)
        self.assertEqual((len(by_cell), sum(len(x) for x in by_cell.values())), (128, 256))
        self.assertEqual(sorted(len(x) for x in by_cell.values()), [1] * 4 + [2] * 120 + [3] * 4)
        self.assertEqual([n for n, x in by_cell.items() if any(q["otherwise_before_any_shift"] for q in x)], [0, 64], "the map marks two; the rule takes the first")
        self.assertEqual([n for n, x in by_cell.items() if len(x) == 1], [31, 63, 95, 127])
        self.assertEqual(stc.RULES, ("as it is", "the partner", "otherwise before any shift", "the only place"))

    def test_the_numbers_of_a_run_on_the_stored_map(self):
        design, census, ram_map, srl_map = real()
        for kind, numbers in ((PLACE, (3, 2, 1210, 1203, 94, 47606)), (SHIFT, (4, 1, 1634, 1626, 113, 57572))):
            for k in range(1, 5):
                p = stc.plan(kind, k, design, census, ram_map, srl_map)
                self.assertEqual((len(p["states"]), p["writes"], len(p["entries"]), len(p["log"]), p["records"], p["result_words"]), numbers, (kind, k))
                self.assertEqual((len(p["reads"]), sum(n for _, n in p["reads"]), p["may_write"], p["runs"], p["run"], p["kind"]), (24, 72, 0x01101000, 4, k, kind))
                self.assertEqual(p["reads"], st.reads(st.UP, census, ram_map, srl_map), "the two columns S4.1 read")
                self.assertEqual(len(p["log"]), JC.LOG_ACCESSES[kind], "the room the judge's layout has for the log is what the plan needs")
                self.assertEqual(p["hdr"], JC.SETS[stc.set_name(kind, k)].HDR)
                self.assertLessEqual(p["result_words"], st.RESULT_MAX_WORDS)
                self.assertEqual(p["result_words"], st.result_words(len(p["states"]), len(p["reads"]), len(p["log"]), p["writes"]))
                self.assertEqual(p["acc"], st9.acc_words(p["entries"], design))

    def test_the_places_on_the_made_up_map(self):
        for kind in stc.KINDS:
            for k in range(1, 5):
                p = plan(kind, k)
                self.assertEqual(said(p["place"]), MADE_UP[k], (kind, k))
        at = plan(PLACE, 3)["place"]
        self.assertEqual([(q["address"], q["word"], q["bit"], q["inverted"], q["otherwise_before_any_shift"]) for q in at["others"]],
                         [(0xB04, 10, 0, True, False), (0xB05, 10, 0, False, False)])
        self.assertTrue(at["otherwise_before_any_shift"])
        self.assertEqual(plan(PLACE, 4)["place"]["others"], [])
        # a cell with three places, one of them as it is in the first frame: the rule passes it by — exactly two places
        cells = [(a, k, B[1] if (a, k, inv) == (0, 0, 0) else far, w, b, inv) for a, k, far, w, b, inv in SRL_CELLS]
        self.assertEqual(said(plan(PLACE, 1, as_map(cells))["place"]), MADE_UP[1])
        self.assertEqual(said(plan(PLACE, 2, as_map(cells))["place"]), MADE_UP[2])
        for k in range(1, 5):                              # the rule is of the cells' numbers and the places' addresses, not of the order the map has them in
            self.assertEqual(said(plan(SHIFT, k, {"entries": SRL_MAP["entries"][::-1]})["place"]), MADE_UP[k], k)
        self.assertEqual(plan(PLACE, 1)["reads"], [(0xA00, 3), (0xA03, 3), (0xA06, 1), (0xB00, 3), (0xB03, 3)])

    def test_the_names_of_the_sets(self):
        self.assertEqual([stc.set_name(kind, k) for kind in stc.KINDS for k in range(1, 5)],
                         ["s4_4c1", "s4_4c2", "s4_4c3", "s4_4c4", "s4_4d1", "s4_4d2", "s4_4d3", "s4_4d4"])
        for kind, k in ((PLACE, 0), (PLACE, 5), (SHIFT, True), (SHIFT, "1"), (SHIFT, 1.0), ("pass", 1), ("", 1)):
            with self.assertRaisesRegex(ValueError, "no run .* of a part"):
                stc.set_name(kind, k)

    def test_what_is_refused(self):
        for kind, k, text in (("four", 1, "S4.4 has no part of the kind 'four' here"), (PLACE, 0, "a part has 4 runs, 1 to 4; 0 is none of them"),
                              (PLACE, 5, "5 is none of them"), (SHIFT, True, "True is none of them"), (SHIFT, "2", "'2' is none of them")):
            with self.assertRaisesRegex(ValueError, text):
                plan(kind, k)
        for f in (stc.states, lambda kind: stc.accesses(kind, DESIGN)):
            with self.assertRaisesRegex(ValueError, "S4.4 has no part of the kind 'pass' here"):
                f("pass")
        e = SRL_MAP["entries"]

        def with_entry(i: int, **over) -> dict:
            return {"entries": e[:i] + [dict(e[i], **over)] + e[i + 1:]}
        for srl_map, text in ((with_entry(0, cell=128), "is of no output of a shift register: 128"), (with_entry(0, cell=-1), "is of no output of a shift register"),
                              (with_entry(0, cell=True), "is of no output of a shift register: True"), (with_entry(0, cell="0"), "is of no output of a shift register"),
                              (with_entry(3, address="0x00000b03/101/1"), "is at no place of a frame: '0x00000b03/101/1'"),
                              (with_entry(3, address="0x00000b03/10/32"), "is at no place of a frame"),
                              (with_entry(3, address="0x00000b03/x/1"), "is at no place of a frame"), (with_entry(3, address="0x00000b03/10/y"), "is at no place of a frame"),
                              (with_entry(3, address="0x00000b03/\u00b2/1"), "is at no place of a frame: '0x00000b03/\u00b2/1'"),     # a digit that is no number
                              (with_entry(3, address="0x00000b03/10/\u00b2"), "is at no place of a frame: '0x00000b03/10/\u00b2'"),
                              (with_entry(5, inverted=1), "does not say whether the place 0x00000b02/10/2 is inverted"),
                              (with_entry(5, address=e[4]["address"]), "has the place 0x00000b03/10/2 twice")):
            with self.assertRaisesRegex(ValueError, text):
                plan(PLACE, 1, srl_map)
        self.assertEqual(said(plan(PLACE, 1, with_entry(3, address="0x00000b03/100/31"))["place"]), MADE_UP[1], "the last word and the last bit of a frame are a place")
        self.assertEqual(said(plan(PLACE, 1, with_entry(0, cell=127))["place"]), MADE_UP[1], "the last output of the last register is a cell")

        def only(keep) -> dict:
            return {"entries": [x for x in e if keep(x)]}
        for srl_map, text in ((only(lambda x: x["inverted"]), "the stored map has no place that reads an output as it is"),
                              (only(lambda x: not x["inverted"] or stc.MARKED in x), "no cell with exactly two places has one that reads as it is in 0x00000b03, the first frame"),
                              (only(lambda x: stc.MARKED not in x), "the stored map marks no place as one that read otherwise before any shift"),
                              (only(lambda x: x["cell"] % 32 != 31), "the stored map has no cell with exactly one place")):
            with self.assertRaisesRegex(ValueError, text):
                plan(PLACE, 1, srl_map)
        both = {"entries": [dict(x, inverted=False) if x["address"] == "0x00000b02/10/2" else x for x in e]}
        with self.assertRaisesRegex(ValueError, "both places of cell 2 read it as it is: it has no partner that reads it inverted"):
            plan(PLACE, 1, both)
        # the place marked is the partner: the rule would give two runs one place
        marked = {"entries": [dict(x, **{stc.MARKED: {}}) if x["address"] == "0x00000b02/10/2" else {a: b for a, b in x.items() if a != stc.MARKED} for x in e]}
        with self.assertRaisesRegex(ValueError, "the rule names one place for two runs"):
            plan(PLACE, 1, marked)
        with self.assertRaises(ValueError):                 # a map that is no map
            plan(PLACE, 1, {"entries": []})

    def test_the_address_after_the_place_must_be_a_frame_of_the_registers(self):
        """The second frame of a write's stream is to be one whose content with the registers all zero is stored: a
        place in the last frame the map has is not written."""
        at = stc.the_places(SRL_MAP)
        last = dict(at[0], address=0xB05)
        with self.assertRaisesRegex(ValueError, "the address after 0x00000b05 is 0x00000b80, in which the stored map has no place of the shift registers"):
            stc.with_its_frame(CENSUS, SRL_MAP, last)
        for far in (T8.HI, 0xB9D, 1):                       # the last frame of a row, where the register stands still; an address the census does not have
            with self.assertRaisesRegex(ValueError, f"the census has no address after {far:#010x}"):
                stc.with_its_frame(CENSUS, SRL_MAP, dict(at[0], address=far))
        self.assertEqual(s2_2_shares.register_after(s2_2_shares.layout(CENSUS), T8.HI, 0), T8.HI)
        still = {"entries": SRL_MAP["entries"] + [{"address": "0x00000b9d/10/2", "cell": 127, "inverted": False}]}
        with self.assertRaisesRegex(ValueError, "the census has no address after 0x00000b9d"):
            stc.with_its_frame(CENSUS, still, dict(at[0], address=0xB9D))     # the address "after" is the frame itself, and a frame of the map
        got = stc.with_its_frame(CENSUS, SRL_MAP, dict(at[0], address=0xB04))
        self.assertEqual((got["next"], got["flip"], got["bit_before"]), (0xB05, 10 << 8 | 2, 0))
        self.assertEqual(stc.with_its_frame(CENSUS, SRL_MAP, at[1])["bit_before"], 1, "a place that reads inverted holds one over an output that is zero")


class TheLists(unittest.TestCase):
    def walk(self, kind: str) -> list[tuple]:
        """The list of accesses as what it does, piece by piece: ("shift", n), ("readings", held), ("frames",),
        ("end",), ("write", entry) — every entry of the list taken up, each held to what it must be."""
        reg = st9.registers(DESIGN)
        e = plan(kind)["entries"]
        ram, out, i, shifts = st9.base(), [], 0, 0
        while i < len(e):
            k, a, v = e[i]
            if (k, a) == (st.A_WRITE, reg["SRL_DATA"]):
                n = 0
                while i < len(e) and e[i] == (st.A_WRITE, reg["SRL_DATA"], 0):
                    n, i = n + 1, i + 1
                self.assertGreater(n, 0, "a shift of something other than zero")
                shifts += n
                out.append(("shift", n))
            elif k == st.A_MARK:
                out.append(("frames",) if v == st.MARK_FRAMES else ("end",) if v == st.MARK_END else ("write", v >> 8))
                self.assertEqual(a, 0)
                if out[-1][0] == "write":
                    self.assertEqual(e[i], st.mark_write(v >> 8))
                i += 1
            else:
                want = [x for a_ in range(64) for x in ((st.A_WRITE, reg["RAM_ADDR"], a_), (st.A_EXPECT, reg["RAM_DATA"], ram[a_]))]
                self.assertEqual(e[i:i + 128], want, f"entry {i}: the RAM at every address, held to what the design loads")
                held = e[i + 129][0] == st.A_EXPECT
                want = [x for a_ in range(32) for x in ((st.A_WRITE, reg["SRL_ADDR"], a_), (st.A_EXPECT, reg["SRL_DATA"], 0) if held else (st.A_READ, reg["SRL_DATA"], 0))]
                self.assertEqual(e[i + 128:i + 192], want, f"entry {i + 128}: the shift registers at every address")
                self.assertEqual(e[i + 192:i + 195], [(st.A_EXPECT, reg["WRITES"], shifts << 16), (st.A_READ, reg["COUNT"], 0), (st.A_READ, reg["COUNT"], 0)])
                out.append(("readings", held))
                i += 195
        return out

    def test_the_accesses_of_both_parts_entry_by_entry(self):
        def state(held: bool) -> list[tuple]:
            return [("readings", held), ("frames",), ("readings", held), ("end",)]
        self.assertEqual(self.walk(PLACE), [("shift", 32)] + state(True) + [("write", 0)] + state(False) + [("write", 1)] + state(False))
        self.assertEqual(self.walk(SHIFT), [("shift", 32)] + state(True) + [("write", 0)] + state(False) + [("shift", 1)] + state(False) + [("shift", 32)] + state(False))
        self.assertEqual((len(plan(PLACE)["entries"]), len(plan(SHIFT)["entries"])), (32 + 6 * 195 + 6 + 2, 65 + 8 * 195 + 8 + 1))

    def test_the_states_the_write_list_and_the_block(self):
        self.assertEqual(stc.states(PLACE), [{"name": "the base", "shifts": 32, "writes": 0}, {"name": "turned over", "shifts": 32, "writes": 1},
                                             {"name": "turned back", "shifts": 32, "writes": 1}])
        self.assertEqual(stc.states(SHIFT), [{"name": "the base", "shifts": 32, "writes": 0}, {"name": "turned over", "shifts": 32, "writes": 1},
                                             {"name": "one shift", "shifts": 33, "writes": 0}, {"name": "shifted through", "shifts": 65, "writes": 0}])
        for kind, n in ((PLACE, 2), (SHIFT, 1)):
            for k in range(1, 5):
                p = plan(kind, k)
                far, word, bit = MADE_UP[k][:3]
                self.assertEqual((p["write_list"], p["writes"]), ([(far, word << 8 | bit)] * n, n), (kind, k))
                self.assertEqual(p["wblk"], st.write_block([far], [(far, word, 1 << bit)], [(far, word << 8 | bit)] * n))
                self.assertEqual(p["records"], 2 + 2 * st.REGS + len(p["states"]) * len(p["reads"]) + st.WRITE_RECORDS * n)
                self.assertEqual(p["may_write"], st9.may_write(p["entries"], DESIGN))
                self.assertEqual(p["log"], st9.planned_log(p["entries"], DESIGN))
                self.assertEqual(p["hdr"], 64 + st.FIXED_BLOCK + 2 * len(p["log"]))
        self.assertEqual(plan(PLACE, 1)["entries"], plan(PLACE, 4)["entries"], "the list of accesses is the part's: the run's own is the block")

    def test_the_command_prints_the_eight_runs(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(stc.main(["s4_4c_states.py"]), 0)
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 8)
        self.assertEqual(lines[0], "s4_4c1: as it is — cell 4 (register 0, output 4) at 0x00001821/40/15, 0x00001822 after it; the cell's other places: "
                                   "0x00001820/40/14 inverted; 2 write(s), states ['the base', 'turned over', 'turned back']; 1210 entries (1203 accesses), "
                                   "24 reads a state (72 frames), may write 0x01101000, 94 records, result 47606 words (190424 bytes)")
        self.assertTrue(lines[6].startswith("s4_4d3: otherwise before any shift — cell 0 (register 0, output 0) at 0x00001822/40/15, inverted, 0x00001823 after it; "
                                            "the cell's other places: 0x00001822/40/14 inverted, 0x00001823/40/15; 1 write(s)"), lines[6])
        self.assertIn("the cell's other places: none;", lines[7])


class TheSets(unittest.TestCase):
    def setUp(self) -> None:
        H9.prepared()

    def test_the_eight_sets_are_the_plans(self):
        design, census, ram_map, srl_map = real()
        self.assertEqual({n for n, m in s1a_run.STAGES.items() if "s4_4c" in m}, set(JC.SETS))
        self.assertEqual(list(JC.SETS), [stc.set_name(kind, k) for kind in stc.KINDS for k in range(1, 5)])
        for name, layout in JC.SETS.items():
            with self.subTest(set=name):
                exp = json.loads(s1a_run.STAGES[name]["expected"].read_text())
                p = stc.plan(layout.KIND, layout.RUN, design, census, ram_map, srl_map)
                par = [int(w, 16) for w in exp["params"]]
                self.assertEqual((par[2], par[7], par[16], par[18], par[19], par[20]), (10, len(p["states"]), len(p["reads"]), len(p["entries"]), p["may_write"], p["writes"]))
                self.assertEqual(par[s1a_run.P_COR1], 0, "the word for COR1 is filled in at run time")
                self.assertEqual([int(w, 16) for w in exp["list"]], s2_2_shares.list_words(p["reads"]))
                self.assertEqual([int(w, 16) for w in exp["acc"]], p["acc"])
                self.assertEqual([int(w, 16) for w in exp["wblk"]], p["wblk"])
                self.assertEqual((exp["records"], exp["result_words"]), (p["records"], p["result_words"]))
                self.assertEqual(exp["pl_design"]["card_name"], "s2a.bit")
                self.assertEqual(exp["console"][1], "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"]))
                m = s1a_run.STAGES[name]
                self.assertIs(m["judge"], layout)
                self.assertEqual((m["s4"], m["s4_4c"], m["s4_0"], m["census"]), (layout.KIND, layout.RUN, s1a_run.S4_0_VERDICT, s2_2_shares.CENSUS))
                self.assertNotIn("s4_4", m, "nothing of the pass or the four is asked of these runs")
                self.assertEqual((layout.STAGE, layout.REC, layout.HDR, layout.MAX_RECORDS, layout.PCFG_DONE, layout.ERR_MASK),
                                 (10, 480, 80 + 2 * JC.LOG_ACCESSES[layout.KIND], (st.RESULT_MAX_WORDS - 80 - 2 * JC.LOG_ACCESSES[layout.KIND]) // 480,
                                  s4_judge.PCFG_DONE, s4_judge.ERR_MASK))
                self.assertGreaterEqual(layout.MAX_RECORDS, p["records"])
                self.assertLessEqual(p["result_words"], layout.HDR + layout.MAX_RECORDS * layout.REC)
                same = sorted(other for other, x in s1a_run.STAGES.items() if (x["judge"].HDR, x["judge"].REC) == (layout.HDR, layout.REC))
                self.assertEqual(same, [stc.set_name(layout.KIND, k) for k in range(1, 5)],
                                 "the four runs of a part have one layout, and no other set has it: the run script takes a result for the run it made")
        self.assertEqual(json.loads(s1a_run.STAGES["s4_4c1"]["expected"].read_text())["stage"],
                         "S4.4c, run 1: 32 zeros shifted in, the place 0x00001821/40/15 of the shift registers (as it is; register 0, output 4) turned over by a "
                         "write, and turned back by a second")
        self.assertEqual(json.loads(s1a_run.STAGES["s4_4d3"]["expected"].read_text())["stage"],
                         "S4.4d, run 3: 32 zeros shifted in, the place 0x00001822/40/15 of the shift registers (otherwise before any shift; register 0, output 0) "
                         "turned over by a write, then one shift, then 32")

    def test_what_the_run_script_gives_the_judge(self):
        design, census, ram_map, srl_map = real()
        for name in ("s4_4c1", "s4_4d4"):
            kn = s1a_run.known_for(name)
            self.assertEqual(len(kn["frames_all_zero"]["frames"]), 3864, name)
            self.assertEqual(kn["frames_all_zero"]["from"], [f"evidence/s2_4_17A6_2026-11-23/run{k:02d}" for k in range(8)])
            self.assertEqual((kn["census"], kn["ram_map"], kn["srl_map"]), (census, ram_map, srl_map))
            self.assertEqual((kn["cor1_in_s4_0"], sorted(kn["registers_under_s2a"])), ("0x00000000", ["COR0", "CTL0", "IDCODE", "STAT"]))
            self.assertNotIn("frames_in_s2_2", kn)
            self.assertNotIn("frames_of_s2_3_state_0", kn)
            exp = s1a_run.set_of(name)
            self.assertEqual((exp["params"][s1a_run.P_COR1], exp["cor1"]), ("00000000", {"word": "00000000", "from": "evidence/s4_0_17A6/run/verdict.json"}))
        self.assertNotIn("frames_all_zero", s1a_run.known_for("s4_4b"))

    def test_the_judge_s_own_command(self):
        """`s4_4c_judge.py <result.bin> place|shift <run>`: here with the made-up device's sets in the place of the board's."""
        d = Path(scratch_dirs.mkdtemp(prefix="smj44c_"))
        p, r, _ = clean(PLACE, 4)
        (d / "result.bin").write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
        (d / "odd.bin").write_bytes(b"\0" * 9)

        def run(*argv) -> tuple[int, str]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = JC.main(["s4_4c_judge.py", *argv])
            return rc, out.getvalue()
        res = str(d / "result.bin")
        for argv in ((), (res, "place"), (res, "pass", "1"), (res, "place", "0"), (res, "place", "5"), (res, "shift", "x"), (res, "place", "²"),
                     (res, "place", "1", "more")):                   # "²": a digit that is no number to int()
            rc, out = run(*argv)
            self.assertEqual((rc, out), (2, JC.__doc__ + "\n"), argv)
        self.assertEqual(run(str(d / "odd.bin"), "place", "1"), (2, "the result is not a whole number of words\n"))
        rc, out = run(str(d / "none.bin"), "place", "1")
        self.assertEqual((rc, out[:28]), (2, "the result cannot be read: ["))
        real_ = s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words
        try:                                                # a set that is not built, a stored run of S2.4 that is refused
            for raised in (FileNotFoundError("no such set"), ValueError("a stored run of S2.4, part 1, is no passing run")):
                def refuse(name, raised=raised):
                    raise raised
                s1a_run.known_for, s1a_run.set_of = refuse, real_[1]
                self.assertEqual(run(res, "place", "4"), (2, f"the run's set and what is known for it cannot be had: {raised}\n"))
                s1a_run.known_for, s1a_run.set_of = (lambda name: known()), refuse
                self.assertEqual(run(res, "place", "4"), (2, f"the run's set and what is known for it cannot be had: {raised}\n"))
        finally:
            s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words = real_
        asked: list[str] = []
        s1a_run.known_for = lambda name: asked.append(name) or known()
        s1a_run.set_of = lambda name: asked.append(name) or name
        s1a_run.planned_words = lambda name: planned(p, r)
        try:
            rc, out = run(res, "place", "4")
            self.assertEqual((rc, json.loads(out)["verdict"], json.loads(out)["run"]["run"], asked), (0, "PASS", 4, ["s4_4c4", "s4_4c4"]))
            rc, out = run(res, "place", "1")
            self.assertEqual((rc, json.loads(out)["verdict"], json.loads(out)["run"]["run"]), (1, "FAIL", 1), "the result of run 4, judged as run 1")
            self.assertIn("the write block is not the one the step has for this run: the one address, the one place, its flip", json.loads(out)["problems"])
            rc, out = run(res, "shift", "4")
            self.assertEqual((rc, json.loads(out)["run"]["step"], asked[-1]), (1, "S4.4d", "s4_4d4"))
        finally:
            s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words = real_


class TheFramesStoredAllZero(unittest.TestCase):
    """Every frame of block type 0 with the registers all zero, from the raw words of the stored runs of S2.4, part 1."""

    def copy_of(self, *runs: str) -> Path:
        root = Path(scratch_dirs.mkdtemp(prefix="sms24_"))
        for name in runs:
            shutil.copytree(stc.ALL_ZERO / name, root / name)
        return root

    def test_every_frame_of_block_type_0_once_and_the_four_as_the_map_has_them(self):
        got = JC.stored_all_zero(stc.ALL_ZERO)
        design, census, ram_map, srl_map = real()
        block0 = s2_2_shares.layout(census)["block0"]
        self.assertEqual(sorted(got["frames"]), sorted(block0))
        self.assertEqual({len(f) for f in got["frames"].values()}, {FRAME})
        # every place of the map: an output that is zero read as it is, or inverted
        places = [q for x in stc.places_of(srl_map).values() for q in x]
        self.assertEqual({(got["frames"][q["address"]][q["word"]] >> q["bit"] & 1) == int(q["inverted"]) for q in places}, {True})
        # and against what S2.2 stored under the design as loaded: other in the frames of the registers' places only
        loaded = s4_4_judge.stored_by_s2_2(s4_4_states.S2_2)["frames"]
        other = sorted(far for far in block0 if got["frames"][far] != loaded[far])
        self.assertEqual(other, sorted({q["address"] for q in places}))
        self.assertEqual(other, [0x1820, 0x1821, 0x1822, 0x1823])

    def test_what_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no stored run of S2.4, part 1, in"):
            JC.stored_all_zero(Path(scratch_dirs.mkdtemp(prefix="sms24_")))
        root = self.copy_of("run07")
        self.assertEqual(len(JC.stored_all_zero(root)["frames"]), sum(n for _, n in s2_2_shares.shares(real()[1])[7]))
        self.assertEqual(JC.stored_all_zero(root)["from"], [str(root / "run07")], "a directory outside the tree is named whole")
        (root / "run06").mkdir()                         # a directory with no list is no run
        (root / "run5").mkdir()                          # and one that is not named as a run is none
        shutil.copy(root / "run07" / "list.bin", root / "run5" / "list.bin")
        self.assertEqual(len(JC.stored_all_zero(root)["from"]), 1)
        raw = bytearray((root / "run07" / "result.bin").read_bytes())
        rec = json.loads((root / "run07" / "run.json").read_text())
        self.assertEqual(rec["stage"], "s2_4f")

        def with_result(data: bytes, **over) -> None:
            (root / "run07" / "result.bin").write_bytes(data)
            (root / "run07" / "run.json").write_text(json.dumps(dict(rec, **over)))

        refused = r"a stored run of S2.4, part 1 \(.*run07\) is no passing run of that part, or its result is not the board's"
        with_result(bytes(raw), verdict="FAIL")
        with self.assertRaisesRegex(ValueError, refused):
            JC.stored_all_zero(root)
        with_result(bytes(raw), stage="s2_4c")           # a run of another part of S2.4
        with self.assertRaisesRegex(ValueError, refused):
            JC.stored_all_zero(root)
        with_result(bytes(raw[:-4]) + bytes([raw[-4] ^ 1]) + bytes(raw[-3:]))
        with self.assertRaisesRegex(ValueError, refused):
            JC.stored_all_zero(root)
        with_result(bytes(raw) + b"\0", board_crc32=f"{zlib.crc32(bytes(raw) + bytes(1)) & 0xFFFFFFFF:08x}")
        with self.assertRaisesRegex(ValueError, refused):
            JC.stored_all_zero(root)
        with_result(b"\0" * 16, board_crc32=f"{zlib.crc32(bytes(16)) & 0xFFFFFFFF:08x}")
        with self.assertRaisesRegex(ValueError, "has no header"):
            JC.stored_all_zero(root)
        # a frame that is not the same in the first state and the last
        words = list(struct.unpack("<%dI" % (len(raw) // 4), bytes(raw)))
        hdr, n = words[7], words[3]
        last = max(i for i in range(n) if words[hdr + i * REC + 1] == 0 and words[hdr + i * REC + 2] == 0 and words[hdr + i * REC + 15] < 0x100)
        words[hdr + last * REC + DATA + FRAME + 5] ^= 1
        data = struct.pack("<%dI" % len(words), *words)
        with_result(data, board_crc32=f"{zlib.crc32(data) & 0xFFFFFFFF:08x}")
        with self.assertRaisesRegex(ValueError, r"does not have 0x[0-9a-f]{8} read the same in its first state and its last"):
            JC.stored_all_zero(root)
        # the same change in a record that is no read of the list — made into one of another kind: not looked at
        words[hdr + last * REC + 1] = 1
        data = struct.pack("<%dI" % len(words), *words)
        with_result(data, board_crc32=f"{zlib.crc32(data) & 0xFFFFFFFF:08x}")
        whole = JC.stored_all_zero(self.copy_of("run07"))["frames"]
        self.assertEqual(JC.stored_all_zero(root)["frames"], whole, "the frames of that address in the two states before are the same")
        # the same run twice
        with_result(bytes(raw))
        shutil.copytree(root / "run07", root / "run08")
        with self.assertRaisesRegex(ValueError, r"two stored runs of S2.4, part 1, read 0x[0-9a-f]{8}"):
            JC.stored_all_zero(root)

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
            JC.stored_all_zero(root)

    def test_the_first_state_is_the_one_given(self):
        """The stored runs read every frame with the registers all zero, all one, and all zero again: what is given is
        the first reading, and the middle one — where the frames of the registers' places are other — is not asked to
        be the same."""
        root = self.copy_of("run03")
        got = JC.stored_all_zero(root)["frames"]
        raw = (root / "run03" / "result.bin").read_bytes()
        words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
        hdr, n = words[7], words[3]
        seen: dict[int, list] = {}
        for i in range(n):
            r = words[hdr + i * REC: hdr + (i + 1) * REC]
            if r[1] == 0 and r[2] == 0 and r[15] < 0x100:
                for j in range(r[14]):
                    seen.setdefault(r[0] + j, []).append(r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)])
        self.assertEqual({len(x) for x in seen.values()}, {3})
        self.assertEqual({far: x[0] for far, x in seen.items()}, got)
        self.assertEqual(sorted(far for far, x in seen.items() if x[1] != x[0]), [0x1820, 0x1821, 0x1822, 0x1823], "the run that reads the registers' column")


class WhatIsSaidOfBit5(unittest.TestCase):
    """Section 49's rule, and section 50, point 4: by how many places each frame a record delivered is other than the
    frame stored for its address."""

    def frame(self, bits: int) -> list[int]:
        return [0x55AA0000] * 3 + [0x55AA0000 ^ ((1 << bits) - 1)] + [0x55AA0000] * (FRAME - 4)

    def test_none_is_quiet_one_to_three_is_raised_four_and_more_is_not_said(self):
        stored = {0x10: self.frame(0), 0x11: self.frame(0)}
        self.assertEqual((JC.QUIET_BELOW, JC.SAID_BELOW), (1, 4))
        for bits, what in ((0, False), (1, True), (2, True), (3, True), (4, None), (5, None), (32, None)):
            self.assertEqual(JC.said_of([(0x10, self.frame(bits))], stored), (what, [bits]), bits)
        for a, b, what in ((0, 0, False), (0, 1, True), (3, 0, True), (4, 1, True), (2, 7, True), (4, 0, None), (0, 4, None), (9, 4, None)):
            self.assertEqual(JC.said_of([(0x10, self.frame(a)), (0x11, self.frame(b))], stored), (what, [a, b]), (a, b))
        spread = [x ^ (1 << 31) if i in (0, 50, 100) else x for i, x in enumerate(self.frame(0))]
        self.assertEqual(JC.said_of([(0x10, spread)], stored), (True, [3]), "places anywhere in the frame are counted")

    def test_a_frame_with_none_stored_for_it(self):
        stored = {0x10: self.frame(0), 0x12: self.frame(0)[:-1], 0x13: "x"}
        self.assertEqual(JC.said_of([(0x11, self.frame(0))], stored), (None, [None]))
        self.assertEqual(JC.said_of([(0x10, self.frame(1)), (0x11, self.frame(0))], stored), (None, [1, None]), "one frame cannot be counted: nothing is said")
        self.assertEqual(JC.said_of([(0x12, self.frame(0))], stored), (None, [None]), "a stored frame of 100 words is none")
        self.assertEqual(JC.said_of([(0x13, self.frame(0))], stored), (None, [None]))
        self.assertEqual(JC.said_of([(0x10, self.frame(0)[:-1])], stored), (None, [None]), "a frame delivered short")
        self.assertEqual(JC.said_of([], stored), (None, []), "a record that delivered no frame")
        self.assertEqual(JC.said_of([(0x10, self.frame(0))], {}), (None, [None]))


def row(v: dict, state: str) -> tuple:
    """A state of the table, short: (the outputs that read one, each as seen from the place; the bits of the frames
    other than the base, each (frame, word, bit, what); whether all is as the base)."""
    x = v["table"][state]
    return ([(o["register"], o["output"], o["seen_from_the_place"]) for o in x["the_design_read_one_at"]],
            [(int(q["frame"], 16), q["word"], q["bit"], q["what"]) for q in x["bits_of_the_frames_other_than_the_base"]], x["as_the_base"])


ITSELF, NEXT = "the output itself", "the next output of the register"
STOP = "the run stopped at reading C of write 0: {n} bit(s) of the two frames are not what was sent, {place} — an outcome section 49 names, and a stop: " \
       "nothing was written after it, and the board is to be switched off and on"
AMONG, AS_SENT = "the place itself among them", "and the place itself is as sent"


class OnTheTwin(unittest.TestCase):
    """Each thing a write to a place of a shift register may do, as the twin is told to do it: what the judge sets
    down, and that it fails none of them but a stop."""

    def went_through(self, kind: str, k: int, srlw: str) -> dict:
        p, r, v = clean(kind, k, srlw)
        self.assertEqual((r.status, r.violations, v["verdict"], v["problems"]), (1, [], "PASS", []), (kind, k, srlw))
        run = v["run"]
        self.assertEqual((run["step"], run["kind"], run["run"], run["runs"], run["went_through"], run["stopped_at_reading_c"], run["a_named_outcome"]),
                         ({PLACE: "S4.4c", SHIFT: "S4.4d"}[kind], kind, k, 4, True, None, False))
        self.assertEqual((run["bit_5_as_said"], run["bit_5_said_of_every_record"], v["bit_5"]["as_said"]), (True, True, True), (kind, k, srlw))
        self.assertEqual(v["bit_5"]["shown_after_records"], v["bit_5"]["said_to_show_after_records"])
        self.assertEqual(len(r.words), p["result_words"])
        return v

    def test_a_clean_run_of_s4_4c_in_which_the_output_and_its_partner_follow(self):
        p, r, _ = clean(PLACE, 1)
        v = self.went_through(PLACE, 1, "")
        t = v["table"]
        self.assertEqual((t["rule"], t["cell"], t["register"], t["output"], t["address"], t["inverted"], t["address_after"], t["other_places_of_the_cell"]),
                         ("as it is", 2, 0, 2, "0x00000b03/10/2", False, "0x00000b04", ["0x00000b02/10/2 inverted"]))
        self.assertEqual(v["run"]["place"], "0x00000b03/10/2")
        self.assertEqual(v["run"]["states"], ["the base", "turned over", "turned back"])
        self.assertEqual([(w["entry"], w["state"], w["whole"], w["a"], w["b"], w["c"], w["c_is_b_but_for_the_bit"], w["c_is_what_was_sent"]) for w in t["writes"]],
                         [(0, 1, True, 0, 0, 1, True, True), (1, 2, True, 1, 1, 0, True, True)])
        self.assertEqual(row(v, "turned_over"), ([(0, 2, ITSELF)], [(0xB02, 10, 2, "another place of the output itself"), (0xB03, 10, 2, "the place written")], False))
        self.assertEqual(row(v, "turned_back"), ([], [], True))
        self.assertEqual(sorted(t), sorted(["rule", "cell", "register", "output", "address", "inverted", "address_after", "other_places_of_the_cell", "writes",
                                            "turned_over", "turned_back"]))
        # the sets of readings of the registers: two a state, before the frames and after them
        sets = v["the_design_read"]
        self.assertEqual([(s["state"], s["after_the_frames"], s["writes_before"], s["shifts_before"], s["outputs_read"], s["how_many_read_one"]) for s in sets],
                         [(0, False, 0, 32, 32, 0), (0, True, 0, 32, 32, 0), (1, False, 1, 32, 32, 1), (1, True, 1, 32, 32, 1), (2, False, 2, 32, 32, 0), (2, True, 2, 32, 32, 0)])
        self.assertEqual(sets[2]["outputs_that_read_one"], [{"register": 0, "output": 2, "seen_from_the_place": ITSELF, "cell": 2}])
        self.assertEqual([s["first_access"] for s in sets], [k for k in readings(p, r, "SRL_DATA")][::32])
        # the frames: every one of every state against the base
        f = v["frames"]
        self.assertEqual((f["states_read"], f["frames_a_state"], f["against_the_base"], f["all_zero_from"]), (3, 13, 39, ["made up"]))
        self.assertEqual([(s["state"], s["name"], s["frames"], s["bits_other_than_the_base"]) for s in f["states"]],
                         [(0, "the base", 13, 0), (1, "turned over", 13, 2), (2, "turned back", 13, 0)])
        pl = v["pl"]
        self.assertEqual((pl["shifts"], pl["sets_of_readings_of_the_registers"], pl["shifts_when_the_frames_of_each_state_are_read"], pl["accesses"]),
                         (32, 6, [32, 32, 32], len(p["log"])))
        self.assertEqual((pl["counter_readings"], pl["counter_stood"], pl["counter_not_a_step_at"]), (12, 0, []))
        self.assertEqual(v["registers_held_to"], dict(H.UNDER, COR1=H.COR1))
        self.assertEqual((v["init_edges"], v["init_edges_before_the_run"]), ([], "0x0"))
        # bit 5: after reading C of the first write, the two reads of the registers' column with the place and its partner other than stored,
        # and readings A and B of the write back
        w0, w1 = (w["records"] for w in v["writes"])
        col = [record_of(v, 1, far)[0] for far in (0xB02, 0xB03)]
        self.assertEqual(v["bit_5"]["said_to_show_after_records"], sorted([w0[3]] + col + [w1[0], w1[1]]))
        self.assertEqual(v["bit_5"]["nothing_said_of_records"], [])
        self.assertEqual(v["bit_5"]["said_quiet_after"], 3 * 5 + 6 - 5, "every read of the list and every reading of a write, but the five")
        self.assertEqual(v["bit_5"]["records_with_a_frame_other_than_stored"][0], {"record": w0[3], "places_other_than_stored": [1, 0], "said": "raised"})
        self.assertEqual((v["writes"][0]["bit_at_the_place_before"], v["writes"][0]["bit_at_the_place_after"], v["writes"][0]["bits_in_which_c_is_not_b"]), (0, 1, 1))
        self.assertIn("section 49", v["run"]["what_it_cannot_show"])

    def test_s4_4c_under_each_thing_a_write_may_do(self):
        """Runs 1 and 4, where the frame written and the one after it hold no other place of the cell: whatever the
        write does, the run goes through, and the table says which it was."""
        here, partner = (0xB03, 10, 2, "the place written"), (0xB02, 10, 2, "another place of the output itself")
        for srlw, over in (("", ([(0, 2, ITSELF)], [partner, here], False)), ("alone", ([(0, 2, ITSELF)], [here], False)), ("alone,out:none", ([], [here], False)),
                           ("out:none", ([], [partner, here], False)), ("out:next", ([(0, 3, NEXT)], [partner, here], False)),
                           ("alone,out:before", ([(0, 1, "the output before it")], [here], False)), ("alone,out:other", ([(1, 2, "the same output of another register")], [here], False)),
                           ("alone,out:none,shift:nowhere", ([], [here], False))):
            with self.subTest(srlw=srlw):
                v = self.went_through(PLACE, 1, srlw)
                self.assertEqual(row(v, "turned_over"), over)
                self.assertEqual(row(v, "turned_back"), ([], [], True))
        last = (0xB03, 10, 31, "the place written")
        for srlw, over in (("", ([(0, 31, ITSELF)], [last], False)), ("out:none", ([], [last], False)), ("out:next", ([], [last], False)),
                           ("out:before", ([(0, 30, "the output before it")], [last], False))):
            with self.subTest(run=4, srlw=srlw):
                v = self.went_through(PLACE, 4, srlw)
                self.assertEqual(row(v, "turned_over"), over)
                self.assertEqual((v["table"]["rule"], v["table"]["other_places_of_the_cell"]), ("the only place", []))

    def test_a_place_that_does_not_keep_the_write_is_a_stop_and_a_named_outcome(self):
        for kind in stc.KINDS:
            for k in range(1, 5):
                with self.subTest(kind=kind, k=k):
                    p, r, v = clean(kind, k, "unkept")
                    far, word, bit = MADE_UP[k][:3]
                    self.assertEqual((r.status, v["verdict"], v["problems"]), (0xB42, "FAIL", [STOP.format(n=1, place=AMONG)]))
                    c = v["run"]["stopped_at_reading_c"]
                    self.assertEqual((v["run"]["a_named_outcome"], v["run"]["went_through"], c["write"], c["record"], c["bits_not_as_sent"], c["the_place_is_as_sent"]),
                                     (True, False, 0, v["writes"][0]["records"][3], 1, False))
                    self.assertEqual(c["listed"], [{"frame": f"{far:#010x}", "word": word, "bit": bit, "cell": MADE_UP[k][4], "what": "the place written"}])
                    self.assertEqual(len(v["writes"]), 1, "nothing was written after it")
                    self.assertEqual((v["frames"]["states_read"], v["table"]["writes"][0]["c"], v["table"]["writes"][0]["c_is_what_was_sent"]), (1, int(MADE_UP[k][3]), False))
                    self.assertEqual(v["bit_5"]["as_said"], True, "nothing in a frame is other than stored, and the bit did not show")

    def test_a_partner_that_follows_into_the_frames_of_the_reading_is_a_stop_too(self):
        """Runs 2 and 3 (found while building, docs/s4_plan.md, section 59): another place of the cell lies in the two
        frames reading C reads. Where the cell's places follow the write, reading C is not what was sent — by those
        places, the place itself as sent — and the prober stops there."""
        for kind in stc.KINDS:
            p, r, v = clean(kind, 2)
            self.assertEqual((r.status, v["verdict"], v["problems"]), (0xB42, "FAIL", [STOP.format(n=1, place=AS_SENT)]), kind)
            c = v["run"]["stopped_at_reading_c"]
            self.assertEqual((v["run"]["a_named_outcome"], c["the_place_is_as_sent"]), (True, True))
            self.assertEqual(c["listed"], [{"frame": "0x00000b03", "word": 10, "bit": 2, "cell": 2, "register": 0, "output": 2, "inverted": False,
                                            "what": "another place of the output itself"}])
            self.assertEqual((v["table"]["writes"][0]["b"], v["table"]["writes"][0]["c"], v["table"]["writes"][0]["c_is_b_but_for_the_bit"]), (1, 0, False))
            self.assertEqual(v["bit_5"]["said_to_show_after_records"], [c["record"]])
            p, r, v = clean(kind, 3)
            self.assertEqual((r.status, v["verdict"], v["problems"]), (0xB42, "FAIL", [STOP.format(n=2, place=AS_SENT)]), kind)
            self.assertEqual([(int(q["frame"], 16), q["word"], q["bit"], q["inverted"], q["what"]) for q in v["run"]["stopped_at_reading_c"]["listed"]],
                             [(0xB04, 10, 0, True, "another place of the output itself"), (0xB05, 10, 0, False, "another place of the output itself")])
        # with places that do not follow, the same runs go through
        for k, here in ((2, (0xB02, 10, 2, "the place written")), (3, (0xB04, 20, 0, "the place written"))):
            v = self.went_through(PLACE, k, "alone")
            self.assertEqual(row(v, "turned_over"), ([(0, MADE_UP[k][4], ITSELF)], [here], False))
            self.assertEqual(row(v, "turned_back"), ([], [], True))
            self.assertEqual((v["table"]["writes"][0]["b"], v["table"]["writes"][0]["c"]), (1, 0), "a place that reads inverted holds one over an output that is zero")
        self.assertEqual(clean(PLACE, 3, "alone")[2]["table"]["rule"], "otherwise before any shift")

    def test_a_clean_run_of_s4_4d(self):
        p, r, _ = clean(SHIFT, 1)
        v = self.went_through(SHIFT, 1, "")
        self.assertEqual(v["run"]["states"], ["the base", "turned over", "one shift", "shifted through"])
        self.assertEqual(row(v, "turned_over"), ([(0, 2, ITSELF)], [(0xB02, 10, 2, "another place of the output itself"), (0xB03, 10, 2, "the place written")], False))
        self.assertEqual(row(v, "one_shift"), ([(0, 3, NEXT)], [(0xB04, 10, 3, "a place of the next output of the register"),
                                                               (0xB05, 10, 3, "a place of the next output of the register")], False))
        self.assertEqual(row(v, "shifted_through"), ([], [], True))
        self.assertEqual(len(v["table"]["writes"]), 1)
        self.assertEqual([(s["state"], s["after_the_frames"], s["writes_before"], s["shifts_before"], s["how_many_read_one"]) for s in v["the_design_read"]],
                         [(0, False, 0, 32, 0), (0, True, 0, 32, 0), (1, False, 1, 32, 1), (1, True, 1, 32, 1), (2, False, 1, 33, 1), (2, True, 1, 33, 1),
                          (3, False, 1, 65, 0), (3, True, 1, 65, 0)])
        self.assertEqual((v["pl"]["shifts"], v["pl"]["shifts_when_the_frames_of_each_state_are_read"], v["frames"]["against_the_base"]), (65, [32, 32, 33, 65], 52))
        c = v["writes"][0]["records"][3]
        self.assertEqual(v["bit_5"]["said_to_show_after_records"],
                         sorted([c] + [record_of(v, 1, far)[0] for far in (0xB02, 0xB03)] + [record_of(v, 2, 0xB04)[0]]),
                         "the two frames of output 3 after one shift are delivered by one read")

    def test_s4_4d_under_each_thing_a_shift_may_do_after_the_write(self):
        here = (0xB03, 10, 2, "the place written")
        moved = ([(0, 3, NEXT)], [(0xB04, 10, 3, "a place of the next output of the register"), (0xB05, 10, 3, "a place of the next output of the register")], False)
        for srlw, over, one in (("alone", ([(0, 2, ITSELF)], [here], False), moved), ("alone,out:none", ([], [here], False), moved),
                                ("alone,shift:same", ([(0, 2, ITSELF)], [here], False),
                                 ([(0, 2, ITSELF)], [(0xB02, 10, 2, "another place of the output itself"), (0xB03, 10, 2, "the place written")], False)),
                                ("alone,out:none,shift:nowhere", ([], [here], False), ([], [], True))):
            with self.subTest(srlw=srlw):
                v = self.went_through(SHIFT, 1, srlw)
                self.assertEqual((row(v, "turned_over"), row(v, "one_shift"), row(v, "shifted_through")), (over, one, ([], [], True)))
        v = self.went_through(SHIFT, 4, "")              # the last output of a register: one shift, and the bit is out of it
        self.assertEqual((row(v, "turned_over"), row(v, "one_shift"), row(v, "shifted_through")),
                         (([(0, 31, ITSELF)], [(0xB03, 10, 31, "the place written")], False), ([], [], True), ([], [], True)))
        v = self.went_through(SHIFT, 3, "alone")         # the place that read otherwise before any shift, of output 0
        self.assertEqual(row(v, "one_shift"), ([(0, 1, NEXT)], [(0xB04, 10, 1, "a place of the next output of the register"),
                                                               (0xB05, 10, 1, "a place of the next output of the register")], False))

    def test_bit_5_not_as_said_is_a_passing_run_and_said(self):
        """A device on which the bit never shows, and one on which it shows after a read that delivered nothing other
        than stored: neither run is failed for it; the verdict says where."""
        said_at = clean(PLACE, 4)[2]["bit_5"]["said_to_show_after_records"]
        self.assertEqual(len(said_at), 4)
        p, r = twin(PLACE, 4, bit5=False)
        v = judged(PLACE, 4, p, r)
        b = v["bit_5"]
        self.assertEqual((v["verdict"], v["problems"], v["run"]["bit_5_as_said"], b["as_said"]), ("PASS", [], False, False))
        self.assertEqual((b["shown_after_records"], b["shown_where_it_was_said_quiet"], b["not_shown_where_it_was_said"], b["shown_where_nothing_was_said"]),
                         ([], [], said_at, []))
        p, r = twin(PLACE, 4, fault="bit5@3")            # the third frame read of the run leaves the bit set: a read of the RAM's column in the base
        v = judged(PLACE, 4, p, r)
        b = v["bit_5"]
        self.assertEqual((v["verdict"], v["problems"], v["run"]["bit_5_as_said"], b["as_said"]), ("PASS", [], False, False))
        self.assertEqual((len(b["shown_where_it_was_said_quiet"]), b["not_shown_where_it_was_said"], b["said_to_show_after_records"]), (1, [], said_at))
        self.assertEqual(sorted(b["shown_where_it_was_said_quiet"] + said_at), b["shown_after_records"])
        at = b["shown_where_it_was_said_quiet"][0]
        self.assertEqual(v["records"][at]["state"], 0)
        # the same run, with a stored frame four places from what that read delivered: nothing is said of the record,
        # and the bit showing there is not against what was said
        far = int(v["records"][at]["far"], 16)
        frames = dict(base_frames())
        frames[far] = [x ^ (0xF0 if i == 60 else 0) for i, x in enumerate(frames[far])]
        v = judged(PLACE, 4, p, r, known(frames_all_zero={"frames": frames, "from": ["made up"]}))
        b = v["bit_5"]
        self.assertEqual((b["shown_where_nothing_was_said"], b["shown_where_it_was_said_quiet"], b["not_shown_where_it_was_said"], b["as_said"]), ([at], [], [], True))
        self.assertIn(at, b["nothing_said_of_records"])
        self.assertFalse(v["run"]["bit_5_said_of_every_record"])

    def test_nothing_is_said_of_a_frame_four_places_from_the_stored_one(self):
        """With a stored frame four places from what the run reads, nothing is said of the records that deliver it —
        here the frame is one of the RAM's column, and the base is then not the stored one either, which is a problem."""
        p, r, v0 = clean(PLACE, 4)
        frames = dict(base_frames())
        frames[0xA00] = [x ^ (0xF if i == 60 else 0) for i, x in enumerate(frames[0xA00])]
        v = judged(PLACE, 4, p, r, known(frames_all_zero={"frames": frames, "from": ["made up"]}))
        at = [record_of(v0, s, 0xA00)[0] for s in range(3)]
        b = v["bit_5"]
        self.assertEqual((b["nothing_said_of_records"], v["run"]["bit_5_said_of_every_record"], b["shown_where_nothing_was_said"], b["as_said"]), (at, False, [], True))
        self.assertEqual(b["records_with_a_frame_other_than_stored"][0], {"record": at[0], "places_other_than_stored": [4, 0, 0], "said": "nothing"})
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "state 0 (the base): 4 bit(s) of the frames are not as S2.4 stored them with the registers all zero; the first is 0x00000a00 word 60 bit 0 "
                               "(no place of the map)"))
        frames[0xA00] = [x ^ (0x7 if i == 60 else 0) for i, x in enumerate(base_frames()[0xA00])]     # three places: said raised, and not shown
        v = judged(PLACE, 4, p, r, known(frames_all_zero={"frames": frames, "from": ["made up"]}))
        self.assertEqual((v["bit_5"]["nothing_said_of_records"], v["bit_5"]["not_shown_where_it_was_said"], v["bit_5"]["as_said"]), ([], at, False))

    def test_a_write_that_is_ignored_is_the_stop_too_and_other_stops_are_not_named(self):
        p, r = twin(PLACE, 1, fault="wignored@1")
        v = judged(PLACE, 1, p, r)
        self.assertEqual((r.status, v["problems"], v["run"]["a_named_outcome"]), (0xB42, [STOP.format(n=1, place=AMONG)], True))
        p, r = twin(PLACE, 1, fault="wstat@1")          # STAT reads otherwise after the write
        v = judged(PLACE, 1, p, r)
        self.assertEqual((r.status, v["verdict"], v["run"]["a_named_outcome"], v["run"]["stopped_at_reading_c"]), (0xB43, "FAIL", False, None))
        self.assertTrue(has(v, "the run did not complete: status 0xb43"), v["problems"])
        p, r = twin(PLACE, 1, fault="wother@1")         # a bit of the frame written changes with it: reading C is not what was sent, and the bit is no place
        v = judged(PLACE, 1, p, r)
        self.assertEqual((r.status, v["problems"], v["run"]["a_named_outcome"]), (0xB42, [STOP.format(n=1, place=AS_SENT)], True))
        self.assertEqual(v["run"]["stopped_at_reading_c"]["listed"], [{"frame": "0x00000b03", "word": 3, "bit": 16, "cell": None, "what": "no place of the map"}])
        p, r = twin(PLACE, 1, "unkept", fault="wother@1")  # the place does not keep the write and another bit changes: reading C is reading B but for one bit, not the place's
        v = judged(PLACE, 1, p, r)
        w = v["table"]["writes"][0]
        self.assertEqual((w["b"], w["c"], w["c_is_b_but_for_the_bit"], v["writes"][0]["bits_in_which_c_is_not_b"], v["run"]["stopped_at_reading_c"]["bits_not_as_sent"]),
                         (0, 0, False, 1, 2))
        p, r = twin(PLACE, 1, "alone", fault="wother@2")  # the same at the write back
        v = judged(PLACE, 1, p, r)
        self.assertEqual((r.status, v["run"]["a_named_outcome"], v["run"]["stopped_at_reading_c"]["write"], len(v["writes"])), (0xB42, True, 1, 2))
        self.assertEqual(v["problems"], [STOP.format(n=1, place=AS_SENT).replace("write 0", "write 1")])


class NotTheStepsOwn(unittest.TestCase):
    """A run that is a run of the stage and not this run of this step."""

    def test_a_run_of_the_other_part_of_another_run_or_of_another_step(self):
        p, r, _ = clean(PLACE, 1, "alone")
        v = judged(SHIFT, 1, p, r, plan_words=planned(p, r))
        self.assertEqual(v["verdict"], "FAIL")
        for text in ("the list of accesses is not the one the step has for this part", "the write block is not the one the step has for this run",
                     "the run makes 2 write(s); the step makes 1", "write 1 is at 0x00000b03 and turns over {'word': 10, 'bit': 2}; the step has no such write there"):
            self.assertTrue(has(v, text), text)
        self.assertFalse(has(v, "the list of reads"))
        p4, r4, _ = clean(SHIFT, 4)
        v = judged(PLACE, 4, p4, r4)
        self.assertTrue(has(v, "the run makes 1 write(s); the step makes 2"))
        self.assertTrue(has(v, "state 2: the log has 33 shift(s) when its frames are read; the step's state has 32"), v["problems"])
        v = judged(PLACE, 4, p, r)                       # run 1, judged as run 4
        self.assertEqual(v["problems"][0], "the write block is not the one the step has for this run: the one address, the one place, its flip")
        for entry in (0, 1):
            self.assertTrue(has(v, f"write {entry} is at 0x00000b03 and turns over {{'word': 10, 'bit': 2}}; the step has no such write there"), v["problems"])
        self.assertEqual(v["table"]["address"], "0x00000b03/10/31", "the table is of the place the step has for the run it was judged as")
        p2, r2, _ = clean(PLACE, 2, "alone")             # run 2, judged as run 1: the same word and bit, in another frame
        v = judged(PLACE, 1, p2, r2)
        self.assertTrue(has(v, "write 0 is at 0x00000b02 and turns over {'word': 10, 'bit': 2}; the step has no such write there"), v["problems"])
        import test_s4_4_host as H44                       # a run of the pass of S4.4a
        p0, r0, _ = H44.clean(H44.PASS)
        v = JC.judge_run(r0.words, known(), H44.planned(p0, r0), PLACE, 1)
        self.assertEqual(v["verdict"], "FAIL")
        for text in ("the list of reads is not the one the step has", "the list of accesses is not the one the step has for this part",
                     "the run's word of what it may write is", "the run makes 4 write(s); the step makes 2"):
            self.assertTrue(has(v, text), text)
        for kind, k in (("pass", 1), (PLACE, 0), (PLACE, 5), (SHIFT, True)):
            v = JC.judge_run(r.words, known(), planned(p, r), kind, k)
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError"), (kind, k))
            self.assertEqual((v["table"], v["run"]["place"], v["run"]["runs"], v["run"]["states"]), (None, None, None, None))
        self.assertEqual(JC.judge_run(r.words, known(), planned(p, r), "pass", 1)["run"]["step"], None)

    def test_a_run_that_may_write_more_shifts_a_one_or_writes_the_ram(self):
        p, r, _ = clean(PLACE, 4)
        reg = st9.registers(DESIGN)
        more = p["may_write"] | 1 << reg["SCRATCH"] - int(DESIGN["base"], 16)
        self.assertNotEqual(more, p["may_write"])
        p2, r2 = twin(PLACE, 4, w19=more)               # the same lists, and a word that lets the run write a register more
        v = judged(PLACE, 4, p2, r2)
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", [f"the run's word of what it may write is {more:#010x}; the step writes {p['may_write']:#010x}"]))
        # a list whose last shift before the base shifts a one in: the run ends at the first reading that is held to zero
        entries = list(p["entries"])
        self.assertEqual(entries[31], (st.A_WRITE, reg["SRL_DATA"], 0))
        entries[31] = (st.A_WRITE, reg["SRL_DATA"], 1)
        p2, r2 = twin(PLACE, 4, entries=entries)
        v = JC.judge_run(r2.words, known(), planned(p, r2, entries=entries), PLACE, 4)
        self.assertEqual((r2.status, v["verdict"]), (0xA0A, "FAIL"))
        for text in ("the list of accesses is not the one the step has for this part", "PL access 32: 0x1 shifted into the registers; a run of S4.4c or S4.4d shifts in zero only",
                     "before any write 1 output(s) of the registers read one after 32 shifts of zero; the first is register 0, output 0",
                     "the run did not complete: status 0xa0a"):
            self.assertTrue(has(v, text), (text, v["problems"]))
        self.assertEqual(v["run"]["a_named_outcome"], False)
        # a list that writes the RAM where it read the counter: the design counts it, and no run of the step writes that register
        entries = list(p["entries"])
        at = next(i for i, e in enumerate(entries) if e[0] == st.A_MARK)
        entries[at - 1] = (st.A_WRITE, reg["RAM_DATA"], 0)
        p2, r2 = twin(PLACE, 4, entries=entries, w19=st9.may_write(entries, DESIGN))
        v = JC.judge_run(r2.words, known(), planned(p, r2, entries=entries), PLACE, 4)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, f"a write to {reg['RAM_DATA']:#010x}, which no run of this step makes"), v["problems"][:8])
        self.assertTrue(has(v, "the design counted 1 write(s) of the RAM and 32 shift(s); the log has 32 shift(s) before it, and no write of the RAM"), v["problems"][:8])

    def test_a_map_that_has_the_place_elsewhere(self):
        """The run as the step makes it, judged with a map in which the place lies one bit on: by that map the step's
        write is another, and the bit the run turned over is no place of the map."""
        p, r, _ = clean(PLACE, 4)
        moved = as_map([(a, k, far, w, 30 if (far, w, b) == (0xB03, 10, 31) else 31 if (far, w, b) == (0xB03, 10, 30) else b, i) for a, k, far, w, b, i in SRL_CELLS])
        v = judged(PLACE, 4, p, r, known(srl_map=moved))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the write block is not the one the step has for this run"))
        self.assertTrue(has(v, "write 0 is at 0x00000b03 and turns over {'word': 10, 'bit': 31}; the step has no such write there"), v["problems"])
        self.assertEqual(v["table"]["address"], "0x00000b03/10/30")
        self.assertEqual(row(v, "turned_over")[1], [(0xB03, 10, 31, "a place of the output before it")])

    def test_what_is_known_is_missing_or_damaged(self):
        p, r, _ = clean(PLACE, 4)
        for gone in ("census", "ram_map", "srl_map", "registers"):
            with self.subTest(gone=gone):
                v = judged(PLACE, 4, p, r, {k: x for k, x in known().items() if k != gone})
                self.assertIn(v["verdict"], ("FAIL", "INVALID"))
                if v["verdict"] == "FAIL":
                    self.assertTrue(has(v, "was not given: the run cannot be held to the step's plan"), v["problems"][:4])
                    self.assertEqual((v["table"], v["run"]["went_through"], v["the_design_read"]), (None, False, []))
        for damaged, text in (({"entries": SRL_MAP["entries"][:-1] + [{k: x for k, x in SRL_MAP["entries"][-1].items() if k != "inverted"}]}, "ValueError: the stored map does not say"),
                              ({"entries": [dict(e, cell=None) for e in SRL_MAP["entries"]]}, "ValueError"), ({"entries": 5}, "Error"), ({}, "Error"), ("x", "Error")):
            v = judged(PLACE, 4, p, r, known(srl_map=damaged))
            self.assertEqual(v["verdict"], "FAIL", damaged)
            self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ") and has(v, text), v["problems"][:3])
            self.assertFalse(has(v, "was not given: the run cannot be held to the step's plan"), "said once")
        v = judged(PLACE, 4, p, r, known(frames_all_zero=None))
        self.assertTrue(has(v, "the frames the stored runs of S2.4, part 1, have with the registers all zero were not given"))
        self.assertEqual((v["frames"]["against_the_base"], v["bit_5"]["as_said"], v["run"]["bit_5_said_of_every_record"], v["frames"]["all_zero_from"]), (0, False, False, None))
        for odd in ({}, {"frames": []}, {"frames": {}}, [], "x"):
            self.assertTrue(has(judged(PLACE, 4, p, r, known(frames_all_zero=odd)), "with the registers all zero were not given"), odd)
        v = judged(PLACE, 4, p, r, known(registers_under_s2a=None))
        self.assertTrue(has(v, "what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given"))
        self.assertTrue(has(judged(PLACE, 4, p, r, known(registers_under_s2a={k: x for k, x in H.UNDER.items() if k != "COR0"})), "under this design in S3.0 was not given"))
        self.assertTrue(has(judged(PLACE, 4, p, r, known(registers_under_s2a=dict(H.UNDER, STAT=5))), "under this design in S3.0 was not given"))
        v = judged(PLACE, 4, p, r, known(cor1_in_s4_0=None))
        self.assertTrue(has(v, "what COR1 read in S4.0 was not given"))
        v = judged(PLACE, 4, p, r, known(cor1_in_s4_0="0xf0000100"))
        self.assertTrue(has(v, "has RBCRC_EN set"))
        v = judged(PLACE, 4, p, r, known(cor1_in_s4_0="0xf0000001"))
        self.assertEqual(v["problems"], ["the COR1 word the run was given is f0000000; S4.0 read 0xf0000001", "COR1 reads 0xf0000000; S4.0 read 0xf0000001"])
        v = judged(PLACE, 4, p, r, known(registers_under_s2a=dict(H.UNDER, CTL0="0x00000001")))
        self.assertTrue(has(v, "CTL0 reads 0x00000501; under this design S3.0 read 0x00000001"))
        self.assertTrue(has(v, "the CTL0 word the run was given is 00000501; S3.0 read 0x00000001"))
        v = judged(PLACE, 4, p, r, known(registers_under_s2a=dict(H.UNDER, IDCODE="0x13722094")))
        self.assertTrue(has(v, "the IDCODE word the run was given is 03722093; what S3.0 read, without its four highest bits, is 03722094"))
        for name in ("STAT", "COR0"):
            v = judged(PLACE, 4, p, r, known(registers_under_s2a=dict(H.UNDER, **{name: "0x00000000"})))
            self.assertEqual(v["problems"], [f"{name} reads {H.UNDER[name]}; under this design S3.0 read 0x00000000"])
        for nothing in (True, None, [], "x"):
            self.assertIn(JC.judge_run(r.words, nothing, planned(p, r), PLACE, 4)["verdict"], ("FAIL", "INVALID"))

    def test_the_frames_stored_are_not_those_of_the_run(self):
        p, r, v0 = clean(PLACE, 4)
        frames = dict(base_frames())
        frames[0xA06] = [x ^ (1 if i == 7 else 0) for i, x in enumerate(frames[0xA06])]
        v = judged(PLACE, 4, p, r, known(frames_all_zero={"frames": frames, "from": ["made up"]}))
        self.assertEqual(v["problems"], ["state 0 (the base): 1 bit(s) of the frames are not as S2.4 stored them with the registers all zero; the first is "
                                         "0x00000a06 word 7 bit 0 (no place of the map)"], "of the base only: what the later states hold is set down")
        self.assertEqual([s["bits_other_than_the_base"] for s in v["frames"]["states"]], [1, 2, 1])
        self.assertEqual(row(v, "turned_back"), ([], [(0xA06, 7, 0, "no place of the map")], False))
        del frames[0xA06]
        v = judged(PLACE, 4, p, r, known(frames_all_zero={"frames": frames, "from": ["made up"]}))
        self.assertEqual(v["problems"], [f"state {s}: the stored runs of S2.4, part 1, have no frame of 0x00000a06, and its reading cannot be held to one" for s in range(3)])
        self.assertEqual((v["frames"]["against_the_base"], v["bit_5"]["nothing_said_of_records"]), (36, [record_of(v0, s, 0xA06)[0] for s in range(3)]))
        frames = dict(base_frames())
        frames[0xB03] = frames[0xB03][:-1]               # a frame of 100 words is none
        v = judged(PLACE, 4, p, r, known(frames_all_zero={"frames": frames, "from": ["made up"]}))
        self.assertTrue(has(v, "state 1: the stored runs of S2.4, part 1, have no frame of 0x00000b03"))
        self.assertEqual(len(v["bit_5"]["nothing_said_of_records"]), 3 + 6, "the reads of the list that deliver it, and every reading of both writes")


class Tampered(unittest.TestCase):
    """A result that passed, with something changed."""

    def test_a_frame_of_a_read_of_the_list_in_each_state(self):
        """In the base it is a problem. After the write it is what the run asks: set down, named by the map, and bit 5
        said of the record — which the result then does not show."""
        _, r, v0 = clean(PLACE, 4)
        for state, name in ((0, "the base"), (1, "turned over"), (2, "turned back")):
            for far in (0xA00, 0xB05):
                with self.subTest(state=state, far=far):
                    i, j = record_of(v0, state, far)

                    def change(words, r, i=i, j=j):
                        words[frame_at(r, i, j, 50)] ^= 0x100
                    v = tampered(PLACE, change, 4)
                    line = f"state {state} ({name}): 1 bit(s) of the frames are not as S2.4 stored them with the registers all zero; the first is {far:#010x} word 50 bit 8 (no place of the map)"
                    self.assertEqual((v["verdict"], v["problems"]), ("FAIL", [line]) if state == 0 else ("PASS", []))
                    already = i in v0["bit_5"]["said_to_show_after_records"]     # the read that delivers the place written, turned over
                    self.assertEqual(already, (state, far) == (1, 0xB05))
                    self.assertEqual((v["bit_5"]["not_shown_where_it_was_said"], v["run"]["bit_5_as_said"]), ([], True) if already else ([i], False))
                    self.assertEqual(v["frames"]["states"][state]["bits_other_than_the_base"], v0["frames"]["states"][state]["bits_other_than_the_base"] + 1)
                    if state:
                        key = name.replace(" ", "_")
                        self.assertIn((far, 50, 8, "no place of the map"), row(v, key)[1])
                        self.assertFalse(row(v, key)[2])

    def test_the_end_of_a_run_of_s4_4d_is_held_to_the_base(self):
        p, r, v0 = clean(SHIFT, 4)
        i, j = record_of(v0, 3, 0xB02)

        def frame(words, r):
            words[frame_at(r, i, j, 10)] ^= 1 << 4      # the place of register 0, output 4, that reads it inverted
        v = tampered(SHIFT, frame, 4)
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["state 3 (shifted through): 1 bit(s) of the frames are not as S2.4 stored them with the registers all zero; "
                                                                  "the first is 0x00000b02 word 10 bit 4 (a place of another output of the register)"]))
        i2, j2 = record_of(v0, 2, 0xB02)

        def earlier(words, r):
            words[frame_at(r, i2, j2, 10)] ^= 1 << 4
        v = tampered(SHIFT, earlier, 4)
        self.assertEqual((v["verdict"], row(v, "one_shift")), ("PASS", ([], [(0xB02, 10, 4, "a place of another output of the register")], False)))
        srl = readings(p, r, "SRL_DATA")
        self.assertEqual(len(srl), 8 * 32)

        def output(n: int, bit: int = 1):
            def change(words, r):
                words[LOG + 2 * srl[n] + 1] ^= bit
            return change
        v = tampered(SHIFT, output(7 * 32 + 9, 4), 4)   # the last set of readings: register 2, output 9
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", [f"PL access {srl[7 * 32]} on: after 65 shifts 1 output(s) of the registers read one; shifted through, every output "
                                                                  "is zero again — the first is register 2, output 9 (another output of another register)"]))
        self.assertTrue(has(tampered(SHIFT, output(6 * 32), 4), f"PL access {srl[6 * 32]} on: after 65 shifts 1 output(s)"), "the set before the frames of the last state")
        v = tampered(SHIFT, output(5 * 32 + 31, 2), 4)  # after one shift: set down
        self.assertEqual((v["verdict"], row(v, "one_shift")), ("PASS", ([(1, 31, "the same output of another register")], [], False)))
        pc, rc, _ = clean(PLACE, 4)                      # and in S4.4c after the write back: set down, and not as the base
        at = readings(pc, rc, "SRL_DATA")[5 * 32 + 3]

        def back(words, r):
            words[LOG + 2 * at + 1] ^= 1
        v = tampered(PLACE, back, 4)
        self.assertEqual((v["verdict"], row(v, "turned_back")), ("PASS", ([(0, 3, "another output of the register")], [], False)))
        self.assertEqual(v["the_design_read"][5]["outputs_that_read_one"], [{"register": 0, "output": 3, "seen_from_the_place": "another output of the register", "cell": 3}])

    def test_more_than_the_lists_hold_and_what_is_counted_is_not_cut_short(self):
        """The lists of a verdict hold 64 entries (review of 8171fba). What is said of the place at a stop, and the
        counts beside the lists of the table, are of everything and not of what the lists hold."""
        self.assertEqual(JC.BITS_LISTED, 64)
        # reading C not what was sent in 97 bits, 96 of them before the place — which did not take the write
        p, r, v0 = clean(PLACE, 1, "unkept")
        c = v0["writes"][0]["records"][3]

        def many(words, r, c=c):
            for wd in range(3):
                words[frame_at(r, c, 0, wd)] ^= 0xFFFFFFFF
        v = tampered(PLACE, many, 1, "unkept")
        at = v["run"]["stopped_at_reading_c"]
        self.assertEqual((at["bits_not_as_sent"], len(at["listed"]), at["the_place_is_as_sent"], v["table"]["writes"][0]["b"], v["table"]["writes"][0]["c"]), (97, 64, False, 0, 0))
        self.assertNotIn("the place written", [b["what"] for b in at["listed"]], "the place is past the end of the list")
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", [STOP.format(n=97, place=AMONG)]))
        # and the same 96 bits where the place took the write and another place of its cell followed
        p, r, v0 = clean(PLACE, 2)
        c = v0["writes"][0]["records"][3]
        v = tampered(PLACE, lambda words, r: many(words, r, c), 2)
        at = v["run"]["stopped_at_reading_c"]
        self.assertEqual((at["bits_not_as_sent"], len(at["listed"]), at["the_place_is_as_sent"], v["problems"]), (97, 64, True, [STOP.format(n=97, place=AS_SENT)]))
        # every output of the four registers read as one, in both sets of readings after the write: 128 of them
        p, r, v0 = clean(PLACE, 4)
        srl = readings(p, r, "SRL_DATA")

        def ones(words, r):
            for n in srl[2 * 32:4 * 32]:
                words[LOG + 2 * n + 1] |= 0xF
        v = tampered(PLACE, ones, 4)
        t = v["table"]["turned_over"]
        self.assertEqual((v["verdict"], t["outputs_that_read_one"], len(t["the_design_read_one_at"]), [s["how_many_read_one"] for s in v["the_design_read"]]),
                         ("PASS", 128, 64, [0, 0, 128, 128, 0, 0]))
        self.assertEqual((v0["table"]["turned_over"]["outputs_that_read_one"], v0["table"]["turned_back"]["outputs_that_read_one"]), (1, 0))
        # a frame of the state after the write other than the base in 96 bits and the one written
        i, j = record_of(v0, 1, 0xA00)

        def frame(words, r):
            for wd in range(3):
                words[frame_at(r, i, j, wd)] ^= 0xFFFFFFFF
        v = tampered(PLACE, frame, 4)
        t = v["table"]["turned_over"]
        self.assertEqual((t["how_many_bits_other_than_the_base"], len(t["bits_of_the_frames_other_than_the_base"]), v["frames"]["states"][1]["bits_other_than_the_base"]), (97, 64, 97))
        self.assertEqual((v0["table"]["turned_over"]["how_many_bits_other_than_the_base"], v0["table"]["turned_back"]["how_many_bits_other_than_the_base"]), (1, 0))

    def test_a_reading_of_the_registers_before_the_write_and_a_word_that_is_none_of_theirs(self):
        p, r, v0 = clean(PLACE, 4)
        srl = readings(p, r, "SRL_DATA")

        def one(words, r):
            words[LOG + 2 * srl[32 + 5] + 1] ^= 8       # the second set of the base: register 3, output 5
        v = tampered(PLACE, one, 4)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, f"PL access {srl[32]} on: before any write 1 output(s) of the registers read one after 32 shifts of zero; the first is register 3, output 5"))

        def above(words, r):
            words[LOG + 2 * srl[2 * 32 + 5] + 1] ^= 0x10
        v = tampered(PLACE, above, 4)
        self.assertEqual(v["problems"], [f"PL access {srl[2 * 32]} on: the shift registers read a word with a bit above their four at address(es) [5]"])

    def test_the_bit_at_the_place_before_the_first_write(self):
        for k, reads, how, holds in ((1, 1, "as it is", 0), (2, 0, "inverted", 1)):
            p, r, v0 = clean(PLACE, k, "alone")
            a, b = v0["writes"][0]["records"][:2]
            word, bit = MADE_UP[k][1:3]

            def change(words, r):
                for rec in (a, b):
                    words[frame_at(r, rec, 0, word)] ^= 1 << bit
            v = tampered(PLACE, change, k, "alone")
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(has(v, f"write 0: the bit at the place reads {reads} before it; over an output that is zero a place that reads {how} holds {holds}"), v["problems"])
            self.assertTrue(has(v, "A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE"), "the stage's judge: the stream is not reading B with the flip")
            self.assertEqual((v["table"]["writes"][0]["a"], v["table"]["writes"][0]["b"]), (reads, reads))

    def test_the_design_in_the_log(self):
        p, r, v0 = clean(PLACE, 4)
        ram, counts, writes = readings(p, r, "RAM_DATA"), readings(p, r, "COUNT"), readings(p, r, "WRITES")
        shifts = readings(p, r, "SRL_DATA", write=True)
        self.assertEqual((len(ram), len(counts), len(writes), len(shifts), shifts[0]), (6 * 64, 12, 6, 32, 1))

        def cell(words, r):
            words[LOG + 2 * ram[3 * 64 + 7] + 1] ^= 1
        v = tampered(PLACE, cell, 4)
        self.assertTrue(has(v, f"PL access {ram[3 * 64 + 7]}: the RAM reads {st9.base()[7] ^ 1:#x} at address 7; the design loads {st9.base()[7]:#x}, and a run of S4.4c or S4.4d "
                               "writes no cell of it"), v["problems"][:4])

        def stood(words, r):
            words[LOG + 2 * counts[1] + 1] = words[LOG + 2 * counts[0] + 1]
        v = tampered(PLACE, stood, 4)
        self.assertTrue(has(v, f"PL access {counts[1]}: the counter read") and has(v, "twice running: the design's clock did not go on"))
        self.assertEqual(v["pl"]["counter_stood"], 1)
        ram_at, srl_at = readings(p, r, "RAM_ADDR", write=True), readings(p, r, "SRL_ADDR", write=True)

        def beyond(words, r):
            words[LOG + 2 * ram_at[5] + 1] = st9.DEPTH
            words[LOG + 2 * srl_at[5] + 1] = st9.SRL_DEPTH
        v = tampered(PLACE, beyond, 4)
        self.assertTrue(has(v, f"PL access {ram_at[5] + 1}: the RAM read at an address (64) the log has not set"), v["problems"][:6])
        self.assertTrue(has(v, f"PL access {srl_at[5] + 1}: the shift registers read at an address (32) the log has not set"))
        self.assertEqual(v["the_design_read"][0]["outputs_read"], 31)

        def counted(n):
            def change(words, r):
                words[LOG + 2 * writes[2] + 1] = n
            return change
        self.assertTrue(has(tampered(PLACE, counted(0x00200001), 4),
                            f"PL access {writes[2]}: the design counted 1 write(s) of the RAM and 32 shift(s); the log has 32 shift(s) before it, and no write of the RAM"))
        self.assertTrue(has(tampered(PLACE, counted(0x00210000), 4), "the design counted 0 write(s) of the RAM and 33 shift(s); the log has 32 shift(s) before it"))

        def shifted(words, r):
            words[LOG + 2 * shifts[4] + 1] = 2
        v = tampered(PLACE, shifted, 4)
        self.assertTrue(has(v, f"PL access {shifts[4]}: 0x2 shifted into the registers; a run of S4.4c or S4.4d shifts in zero only"), v["problems"][:4])

        def no_shift(words, r):                           # a shift made into a write of the scratch register: one shift fewer in the log
            words[LOG + 2 * shifts[4]] = st9.registers(DESIGN)["SCRATCH"] | 1
        v = tampered(PLACE, no_shift, 4)
        self.assertTrue(has(v, f"PL access {shifts[4]}: a write to {st9.registers(DESIGN)['SCRATCH']:#010x}, which no run of this step makes"), v["problems"][:6])
        self.assertTrue(has(v, "state 0: the log has 31 shift(s) when its frames are read; the step's state has 32"))
        self.assertTrue(has(v, "the design counted 0 write(s) of the RAM and 32 shift(s); the log has 31 shift(s) before it"))
        self.assertEqual(v["pl"]["shifts_when_the_frames_of_each_state_are_read"], [31, 31, 31])

    def first_step_of(self, kind):
        """(`n -> change`, the access of the counter's second reading): the change makes the first step of the counter in
        a clean run of the part n — every reading after the first moved by as much, the other steps as they were."""
        p, r, _ = clean(kind, 4)
        counts = readings(p, r, "COUNT")
        was = (r.words[LOG + 2 * counts[1] + 1] - r.words[LOG + 2 * counts[0] + 1]) % 2 ** 32

        def first_step(n):
            def change(words, r):
                for k in counts[1:]:
                    words[LOG + 2 * k + 1] = (words[LOG + 2 * k + 1] + n - was) % 2 ** 32
            return change
        return first_step, counts[1]

    def test_the_counters_step_is_held_to_the_bound_the_four_was_held_to(self):
        self.assertEqual((JC.COUNTER_STEP_MAX, s4_judge.COUNTER_STEP_MAX), (1 << 24, 1 << 24))
        self.assertEqual(JC.COUNTER_STEP_MAX, s4_4_judge.COUNTER_STEP_MAX[s4_4_states.FOUR])
        for kind in stc.KINDS:
            with self.subTest(kind=kind):
                first_step, second_reading = self.first_step_of(kind)
                bound = JC.COUNTER_STEP_MAX
                ok = tampered(kind, first_step(bound), 4)
                self.assertEqual((ok["verdict"], ok["problems"], ok["pl"]["counter_largest_step"], ok["pl"]["counter_not_a_step_at"]), ("PASS", [], bound, []))
                v = tampered(kind, first_step(bound + 1), 4)
                self.assertEqual((v["verdict"], len(v["problems"]), v["pl"]["counter_not_a_step_at"]), ("FAIL", 1, [second_reading]))
                self.assertIn(f"PL access {second_reading}: the counter read", v["problems"][0])
                self.assertIn(f"it went on by {bound + 1}, more than {bound}: the design began again, or its clock is not the one it had", v["problems"][0])
        p, r = twin(PLACE, 4, fault="wreset@1")         # the design begins again at the first write: its counter goes back
        v = judged(PLACE, 4, p, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "it went back: the design began again, or its clock is not the one it had — after 1 write(s) of a place"), v["problems"])

    def test_the_bound_is_from_the_run_of_the_four_the_board_made(self):
        """The numbers in the judge's comment: the four's largest step on the board, and the frames a state of it read."""
        stored = json.loads((ROOT / "evidence" / "s4_4b_17A6" / "run" / "verdict.json").read_text())
        self.assertEqual((stored["verdict"], stored["pl"]["counter_largest_step"], stored["frames"]["frames_a_state"]), ("PASS", 3475797, 72))
        self.assertIn("the four's largest step was\n# 3,475,797 (evidence/s4_4b_17A6), under 2^24", (ROOT / "host" / "s4_4c_judge.py").read_text())
        design, census, ram_map, srl_map = real()
        self.assertEqual(sum(n for _, n in stc.plan(PLACE, 1, design, census, ram_map, srl_map)["reads"]), 72)

    def test_a_header_that_says_the_run_stopped(self):
        def change(words, r):
            words[2] = 0xB42
        v = tampered(PLACE, change, 4)
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["run"]["stopped_at_reading_c"], v["run"]["a_named_outcome"]), ("FAIL", False, None, False))
        self.assertTrue(has(v, "the run did not complete: status 0xb42 (reading C was not what was sent)"))
        self.assertFalse(has(v, "an outcome section 49 names"))
        for status, text in ((0xB40, "the run did not complete: status 0xb40 ("), (0xA0A, "the run did not complete: status 0xa0a ("), (0x777, "the run did not complete: status 0x777")):
            def other(words, r, status=status):
                words[2] = status
            self.assertTrue(has(tampered(PLACE, other, 4), text), text)

    def test_a_stop_at_reading_c_with_anything_else_wrong_is_not_the_named_outcome(self):
        _, r, v0 = clean(PLACE, 4, "unkept")
        self.assertEqual((v0["run"]["a_named_outcome"], len(v0["problems"])), (True, 1))

        def edge(words, r):
            words[10] |= 0x2
        v = tampered(PLACE, edge, 4, "unkept")
        self.assertEqual((v["verdict"], v["run"]["a_named_outcome"], v["run"]["stopped_at_reading_c"]["write"]), ("FAIL", False, 0))
        self.assertTrue(has(v, "already records an edge of INIT (bits 0x2)"))
        self.assertTrue(has(v, "the run did not complete: status 0xb42 (reading C was not what was sent)"))
        self.assertFalse(has(v, "an outcome section 49 names"))

        def went_on(words, r):                            # a header that says the run went through, over a reading C that is not what was sent
            words[2] = 1
        v = tampered(PLACE, went_on, 4, "unkept")
        self.assertEqual((v["verdict"], v["run"]["a_named_outcome"]), ("FAIL", False))
        self.assertTrue(has(v, "the header's status is 0x1; the records and the log imply 0xb42"), v["problems"])

    def test_a_reading_c_that_is_not_what_was_sent_in_a_result_that_says_it_went_through(self):
        _, r, v0 = clean(PLACE, 4)
        c = v0["writes"][1]["records"][3]

        def change(words, r):
            words[frame_at(r, c, 1, 30)] ^= 1 << 9      # the second frame of reading C of the write back
        v = tampered(PLACE, change, 4)
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["run"]["a_named_outcome"], [w.get("whole", False) for w in v["writes"]]), ("FAIL", False, False, [True, False]))
        self.assertTrue(has(v, "the header's status is 0x1; the records and the log imply 0xb42"), v["problems"])
        at = v["run"]["stopped_at_reading_c"]
        self.assertEqual((at["write"], at["record"], at["listed"]), (1, c, [{"frame": "0x00000b04", "word": 30, "bit": 9, "cell": None, "what": "no place of the map"}]))

    def test_a_record_of_a_write_that_says_it_read_no_frame(self):
        """No prober writes one. Reading A or reading B: the stage's judge has said what the record is, and nothing is
        set down of the bit at the place."""
        a, b = clean(PLACE, 4)[2]["writes"][0]["records"][:2]
        for record in (a, b):
            def change(words, r, record=record):
                words[r.hb + record * REC + 14] = 0xF
            v = tampered(PLACE, change, 4)
            self.assertEqual(v["verdict"], "FAIL", record)
            self.assertTrue(has(v, f"record {record}: the frame read stream is not the pinned one"), record)
            self.assertNotIn("b", v["table"]["writes"][0])

    def test_the_log_ends_where_the_frames_of_a_state_are_read(self):
        """A run that stopped in the reads of a state: the log has the accesses before them and no more, and the
        shifts made by then are said for that state too."""
        p, r, _ = clean(SHIFT, 4)
        e = p["entries"]
        frames = [i for i, (k, a, x) in enumerate(e) if k == st.A_MARK and x == st.MARK_FRAMES]
        self.assertEqual(len(frames), 4)
        for state, want in ((2, [32, 32, 33]), (1, [32, 32])):
            words = list(r.words)
            words[64 + 1] = sum(1 for k, a, x in e[:frames[state]] if k != st.A_MARK) + 1     # the prober's own access, and every one before the mark
            v = judged(SHIFT, 4, p, r, words=words)
            self.assertEqual((v["pl"]["accesses"], v["pl"]["shifts_when_the_frames_of_each_state_are_read"]), (words[64 + 1], want), state)
            words[64 + 1] -= 1
            v = judged(SHIFT, 4, p, r, words=words)
            self.assertEqual(v["pl"]["shifts_when_the_frames_of_each_state_are_read"], want[:-1], state)
        # the log ends after the frames of the last state: one set of its readings, and "as the base" is said of two
        pc, rc, vc = clean(PLACE, 4)
        frames = [i for i, (k, a, x) in enumerate(pc["entries"]) if k == st.A_MARK and x == st.MARK_FRAMES]
        words = list(rc.words)
        words[64 + 1] = sum(1 for k, a, x in pc["entries"][:frames[2]] if k != st.A_MARK) + 1
        v = judged(PLACE, 4, pc, rc, words=words)
        self.assertEqual((vc["table"]["turned_back"]["sets_of_readings"], vc["table"]["turned_back"]["as_the_base"]), (2, True))
        self.assertEqual((v["table"]["turned_back"]["sets_of_readings"], v["table"]["turned_back"]["bits_of_the_frames_other_than_the_base"],
                          v["table"]["turned_back"]["as_the_base"]), (1, [], False))
        self.assertEqual((v["table"]["turned_back"]["how_many_bits_other_than_the_base"], v["table"]["turned_back"]["outputs_that_read_one"]), (0, 0))

    def test_a_state_whose_reads_are_not_those_of_the_first(self):
        _, _, v0 = clean(PLACE, 4)
        k = record_of(v0, 1, 0xA00)[0]

        def one(words, r):
            words[r.hb + k * REC + 1] = 0x21
        v = tampered(PLACE, one, 4)
        self.assertTrue(has(v, "state 1: the frames read are not those state 0 read"), v["problems"])
        self.assertFalse(has(v, "state 2: the frames read are not those state 0 read"))
        self.assertEqual((v["frames"]["states_read"], v["frames"]["against_the_base"]), (3, 39 - 3))
        last = [rec["index"] for rec in v0["records"] if rec.get("kind") == "target" and isinstance(rec.get("op"), int) and rec.get("state") == 2]

        def every(words, r):
            for k_ in last:
                words[r.hb + k_ * REC + 1] = 0x21
        v = tampered(PLACE, every, 4)
        self.assertTrue(has(v, "frames were read cleanly in 2 state(s); the run has 3"), v["problems"][-4:])
        self.assertEqual((v["frames"]["states_read"], v["table"]["turned_back"]["bits_of_the_frames_other_than_the_base"], v["table"]["turned_back"]["as_the_base"]), (2, None, False))
        self.assertIsNone(v["table"]["turned_back"]["how_many_bits_other_than_the_base"], "no frame of the state was read: nothing is counted")

    def test_bit_5_where_it_was_said_and_not_cleared_as_it_is_to_be(self):
        _, _, v0 = clean(PLACE, 4)
        at = v0["bit_5"]["said_to_show_after_records"][0]

        def stays(words, r):
            words[r.hb + at * REC + 10] |= 0x20
        v = tampered(PLACE, stays, 4)
        b = v["bit_5"]
        self.assertEqual((v["verdict"], v["problems"], b["as_said"], b["still_set_after_clearing"], b["shown_where_it_was_said_quiet"], b["not_shown_where_it_was_said"]),
                         ("PASS", [], False, [at], [], []))

        def uncleared(words, r):
            words[r.hb + at * REC + 10] = 0xFFFFFFFF
        v = tampered(PLACE, uncleared, 4)
        b = v["bit_5"]
        self.assertEqual((v["verdict"], b["as_said"], b["still_set_after_clearing"], at in b["cleared_after_records"]), ("FAIL", False, [], False))

    def test_a_register_the_status_and_a_run_cut_short(self):
        p, r, v0 = clean(PLACE, 4)

        def cor1(words, r):
            words[r.hb + 5 * REC + T.FARBLK + 4] ^= 0x100     # the last of the five registers before the first state — COR1 — with RBCRC_EN
        v = tampered(PLACE, cor1, 4)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "COR1 reads 0xf0000100; S4.0 read 0xf0000000 — RBCRC_EN IS SET"), v["problems"][:4])

        def edge(words, r):
            words[3 + r.hb + 9 * REC] |= 1                # the status of a read of the list with a falling edge of INIT
        v = tampered(PLACE, edge, 4)
        self.assertTrue(has(v, "an edge of INIT is recorded in INT_STS") and has(v, "record 9) that was not there before the run"), v["problems"][:4])
        self.assertEqual(v["init_edges"][0]["record"], 9)
        late = v0["writes"][1]["records"][4]

        def after(words, r):
            words[3 + r.hb + late * REC] |= 1
        self.assertTrue(has(tampered(PLACE, after, 4), "that was not there before the run — after 2 write(s)"))

        def before(words, r):
            words[10] |= 0x2
        self.assertTrue(has(tampered(PLACE, before, 4), "already records an edge of INIT (bits 0x2)"))

        def anomalous(words, r):
            words[4] = 1
        self.assertTrue(has(tampered(PLACE, anomalous, 4), "1 anomalous read(s)"))
        v = judged(PLACE, 4, p, r, words=r.words[:r.hb + 20 * REC])
        self.assertIn(v["verdict"], ("FAIL", "INVALID"))


def the_set(kind: str, k: int) -> tuple[dict, dict]:
    """The set of a run as the build writes it, with the lists of the made-up device in the place of the board's and
    the word for COR1 as the run script fills it in. (The sets are there: every test that comes here has made them
    ready in its setUp.)"""
    name, p = stc.set_name(kind, k), plan(kind, k)
    exp = s1a_run.with_cor1(name, json.loads(s1a_run.STAGES[name]["expected"].read_text()), {"cor1_in_s4_0": H.COR1})
    par = list(exp["params"])
    for i, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
        par[i] = f"{v:08x}"
    return p, dict(exp, params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])], acc=[f"{w:08x}" for w in p["acc"]],
                   wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                   console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])


def run4c(kind: str, k: int, srlw: str = "", fault: str = "", out: Path | None = None, bit5: bool = True):
    """Run k of a part through the run script, on the pretend board, over the made-up device."""
    name = stc.set_name(kind, k)
    p, exp = the_set(kind, k)
    out = Path(scratch_dirs.mkdtemp(prefix="smout44c_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    (out / "wblk.bin").write_bytes(s1a_run.wblk_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"), wblk_file=str(out / "wblk.bin"))
    tmp = Path(scratch_dirs.mkdtemp(prefix="smsrl44c_"))
    (tmp / "srlmap.txt").write_text("".join("%d %d %x %d %d %d\n" % c for c in SRL_CELLS))
    env = {"SM_SRLMAP": str(tmp / "srlmap.txt"), "SM_SHIFTS": "allowed"}
    if bit5:
        env["SM_BIT5"] = "rule"
    if srlw:
        env["SM_SRLW"] = srlw
    pl = s1a_run.pl_file(exp).read_bytes()
    u = H.Board10(fault, far_rule="skip", card_has_s2a=True, cells=CELLS, env=env, **H8.device(CENSUS, WHOLE))
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(), len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", f"s44c000{k}.bin", name)
    return rec, u, out


class ThroughTheRunScript(unittest.TestCase):
    """The rehearsal: a run made, stored and judged as a board's would be."""

    def setUp(self) -> None:
        H9.prepared()

    def test_a_run_of_each_part_passes_and_is_stored_whole(self):
        for kind, k, srlw in ((PLACE, 1, ""), (SHIFT, 3, "alone")):
            with self.subTest(kind=kind):
                rec, u, out = run4c(kind, k, srlw)
                name = stc.set_name(kind, k)
                self.assertEqual((rec["verdict"], rec["problems"], rec.get("stop"), rec["stage"], rec["result_layout"]), ("PASS", [], None, name, name))
                self.assertEqual(rec["cor1"], {"word": "f0000000", "from": "evidence/s4_0_17A6/run/verdict.json"})
                self.assertEqual(rec["result_words"], plan(kind, k)["result_words"])
                self.assertEqual(sorted(f.name for f in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json", "wblk.bin"])
                self.assertEqual(json.loads((out / "run.json").read_text())["verdict"], "PASS")
                v = json.loads((out / "verdict.json").read_text())
                self.assertEqual((v["verdict"], v["run"]["kind"], v["run"]["run"], v["run"]["went_through"], v["run"]["bit_5_as_said"], v["table"]["address"]),
                                 ("PASS", kind, k, True, True, "0x%08x/%d/%d" % MADE_UP[k][:3]))
                cmds = [s["cmd"] for s in rec["steps"]]
                self.assertIn(f"loady {s1a_run.WBLK_ADDR:08x}", cmds)
                self.assertLess(cmds.index(f"crc32 {s1a_run.WBLK_ADDR:08x} {4 * len(plan(kind, k)['wblk']):x}"), cmds.index(f"go {s1a_run.IMG_ADDR:08x}"),
                                "the block is held in RAM before the start")

    def test_a_run_that_stops_at_reading_c_is_stored_and_failed_with_the_one_line(self):
        rec, u, out = run4c(PLACE, 2)                     # the partner follows into the frame after: reading C is not what was sent
        self.assertEqual((rec["verdict"], rec["judge"]), ("FAIL", "FAIL"))
        self.assertEqual(rec["console"][1][:28], "SM10 end status=00000b42 rec")
        v = json.loads((out / "verdict.json").read_text())
        self.assertEqual((v["header"]["status"], v["run"]["a_named_outcome"], v["problems"]), ("0xb42", True, [STOP.format(n=1, place=AS_SENT)]))
        self.assertEqual(json.loads((out / "run.json").read_text())["verdict"], "FAIL", "a stop is a stop: nothing takes this run for one that went through")
        self.assertTrue((out / "result.bin").is_file())


def stored_run(kind: str, k: int, srlw: str = "") -> Path:
    """A stored run of the pretend board, made once and copied by whoever needs it: one that went through or, where
    another place of the cell follows the write into the frames reading C reads, one that stopped there."""
    def make():
        rec, u, out = run4c(kind, k, srlw)
        assert rec["problems"] == [] and rec["verdict"] == rec["judge"], rec
        return out
    return once(("stored 4.4c", kind, k, srlw), make)


OWNERS = "going on past it is the owner's to say (--past {name}); if the run wrote, the board is switched off and on by hand first, and the run is committed as it stands"
NOT_FOR = "no run of S4.4d is made for a place whose run of S4.4c is not stored as one that went through (docs/s4_plan.md, section 49)"
C_STOPPED, C_NONE = "its run of S4.4c stopped at reading C", "no run of S4.4c for its place is stored as one that stands"
C_LEFT = "its run of S4.4c went through and is left to the owner in the chain of S4.4c (--c-past {dir})"
WENT, STOPPED = "went through", "stopped at reading C"


def of_c(name: str, outcome: str = WENT, left: bool = False) -> dict:
    return {"dir": name, "outcome": outcome, "left_to_the_owner": left}


class TheChain(unittest.TestCase):
    """Both parts as chains over the made-up device. On the twin as it was, every place of an output follows a write
    to one: runs 1 and 4 go through, runs 2 and 3 stop at reading C. Told `alone`, all four go through."""

    def setUp(self) -> None:
        H9.prepared()
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain44c_")) / "chain"
        self.calls: list[int] = []

    def the_part(self, kind: str = PLACE) -> tuple[dict, dict]:
        return once(("the part over the made-up device", kind), lambda: ({k: the_set(kind, k)[1] for k in (1, 2, 3, 4)}, {k: known() for k in (1, 2, 3, 4)}))

    def runner(self, srlw: str = "", kind: str = PLACE, **more):
        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            if more:
                run4c(kind, k, srlw, out=out, **more)
            else:
                shutil.copytree(stored_run(kind, k, srlw), out)
        return run

    def drive(self, order=(1,), kind: str = PLACE, **kw) -> dict:
        kw.setdefault("committed", lambda path: "")     # the directories here are in no repository: said to be committed, unless a test asks
        return s4_4c_chain.drive(self.root, kind, *self.the_part(kind), kw.pop("runner", self.runner(kw.pop("srlw", ""), kind)), order, **kw)

    def assess(self, kind: str = PLACE, **kw) -> dict:
        return s4_4c_chain.assess(self.root, kind, *self.the_part(kind), **kw)

    def test_run_1_alone_then_the_runs_named_in_the_order_named(self):
        said: list[str] = []
        not_yet = "run00 has files that are not in the last commit as they stand: ['run.json']"
        a = self.drive((1, 4, 2, 3), srlw="alone", committed=lambda path: not_yet, say=said.append)
        self.assertEqual((a["state"], self.calls, a.get("blocked"), a["runs_not_stored"]), ("go on", [1], None, [2, 3, 4]))
        self.assertEqual(a["held"], "no further run before run00 is committed as it stands: " + not_yet)
        self.assertEqual(said, ["run00: s4_4c1, the place 0x00000b03/10/2 (as it is), went through; turned_over: the design read one at 1 output(s), 1 bit(s) of the "
                                "frames other than the base; turned_back: the design read one at 0 output(s), 0 bit(s) of the frames other than the base, bit 5 as said "
                                "— go on"])
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["held"], a["held"])
        self.assertEqual((self.root / "prober.bin").read_bytes(), s1a_run.IMAGE.read_bytes(), "the image the runs are made with is kept with them")
        asked: list[Path] = []
        a = self.drive((4, 2, 3), srlw="alone", committed=lambda path: asked.append(path) or "", max_new=1)
        self.assertEqual((a["state"], self.calls, a["runs_not_stored"]), ("go on", [1, 4], [2, 3]))
        self.assertEqual({p.name for p in asked}, {"run00"})
        a = self.drive((4, 2, 3), srlw="alone")
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [1, 4, 2, 3], ["go on", "go on", "go on", "complete"]))
        self.assertEqual([(r["dir"], r["run"], r["set"], r["outcome"]) for r in a["runs"]],
                         [("run00", 1, "s4_4c1", "went through"), ("run01", 4, "s4_4c4", "went through"), ("run02", 2, "s4_4c2", "went through"),
                          ("run03", 3, "s4_4c3", "went through")])
        c = a["closing"]
        self.assertEqual((c["went_through"], c["stopped_at_reading_c"], c["no_run"], a["runs_not_stored"], a["past"]), ([1, 2, 3, 4], [], {}, [], []))
        self.assertNotIn("one shift", c["what_it_shows"])
        self.assertIn("for each of the four places", c["what_it_shows"])
        stored = json.loads((self.root / "chain.json").read_text())
        self.assertEqual((stored["state"], stored["step"], stored["runs_planned"], stored["closing"]), ("complete", "s4_4c", 4, c))
        self.assertEqual(self.assess()["state"], "complete")
        a = self.drive((1, 2, 3, 4), srlw="alone")
        self.assertEqual((a["state"], self.calls), ("complete", [1, 4, 2, 3]), "a complete chain makes no run")
        # a run that no longer stands
        (self.root / "run01" / "verdict.json").write_text("{}\n")
        a = self.drive((1, 2, 3, 4))
        self.assertEqual(a["state"], "halted")
        self.assertEqual(a["why"][0], "run01: the verdict stored beside the result is not what the judge says of the stored result")
        self.assertIn("the run directories after it were not looked at: ['run02', 'run03']", a["why"][1])
        self.assertNotIn("closing", a)

    def test_which_runs_are_made_is_the_owner_s_to_say(self):
        a = self.drive(())
        self.assertEqual((a["state"], self.calls, a.get("blocked")), ("go on", [], None))
        self.assertEqual(a["held"], "every run named is stored; of runs [1, 2, 3, 4], which is made next is the owner's to say (--runs)")
        a = self.drive((1,))
        self.assertEqual((a["state"], self.calls, a["held"]), ("go on", [1], "every run named is stored; of runs [2, 3, 4], which is made next is the owner's to say (--runs)"))
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["held"], a["held"])
        a = self.drive((1,))
        self.assertEqual((a["state"], self.calls), ("go on", [1]), "no run is made twice")

    def test_the_first_run_of_s4_4c_is_run_1(self):
        a = self.drive((4, 1))
        self.assertEqual((a["state"], self.calls, a["blocked"]), ("go on", [], True))
        self.assertEqual(a["held"], "nothing was sent: the first run of S4.4c is run 1 (docs/s4_plan.md, section 49), and run 4 was named")
        self.assertFalse((self.root / "run00").exists())
        shutil.copytree(stored_run(PLACE, 4), self.root / "run00")
        a = self.assess()
        self.assertEqual((a["state"], a["why"]), ("halted", ["run00: the first run of S4.4c is run 1 (docs/s4_plan.md, section 49); this is run 4"]))
        shutil.rmtree(self.root / "run00")
        a = self.drive((1, 4))
        self.assertEqual((a["state"], self.calls), ("go on", [1, 4]), "after run 1, any")

    def test_a_stop_at_reading_c_halts_it_and_is_left_to_the_owner(self):
        stop = "the run stopped at reading C of write 0: 1 bit(s) of the two frames are not what was sent, and the place itself is as sent — an outcome section 49 " \
               "names, and a stop: nothing was written after it, and the board is to be switched off and on"
        said: list[str] = []
        a = self.drive((1, 2, 4), say=said.append)
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", [1, 2], ["go on", "halt: the owner's to say"]))
        self.assertEqual(a["why"], ["run01: " + stop, "run01: " + OWNERS.format(name="run01")])
        self.assertIn("the board is switched off and on by hand", a["after_a_halt"])
        r = a["runs"][1]
        self.assertEqual((r["run"], r["outcome"], r["judge"], r["problems"], r["set_down"], r["place"], r["rule"]),
                         (2, "stopped at reading C", "FAIL", [], None, "0x00000b02/10/2", "the partner"))
        self.assertEqual((r["stopped_at_reading_c"]["write"], r["stopped_at_reading_c"]["the_place_is_as_sent"], r["stopped_at_reading_c"]["bits_not_as_sent"]), (0, True, 1))
        self.assertEqual(said[-1], "run01: s4_4c2, the place 0x00000b02/10/2 (the partner), stopped at reading C, bit 5 as said — halt: the owner's to say")
        a = self.drive((1, 2, 4))
        self.assertEqual((a["state"], self.calls), ("halted", [1, 2]), "nothing is run again, and nothing after it")
        # the owner's word, and the run committed as it stands
        asked: list[str] = []
        a = self.drive((4,), past=("run01",), committed=lambda path: asked.append(path.name) or ("" if path.name == "run00" else "run01 has files that are not committed"))
        self.assertEqual((a["state"], self.calls, a.get("blocked"), asked), ("go on", [1, 2], None, ["run00", "run01"]))
        self.assertEqual(a["held"], "no further run before run01 is committed as it stands: run01 has files that are not committed")
        self.assertEqual([r["decision"] for r in a["runs"]], ["go on", "gone past, on the owner's word"])
        a = self.drive((4,), past=("run01",), committed=lambda path: "" if path.name == "run01" else "run00 has files that are not committed")
        self.assertEqual((a["state"], self.calls, a["held"]), ("go on", [1, 2], "no further run before run00 is committed as it stands: run00 has files that are not committed"),
                         "each of them, not the last one asked about")
        a = self.drive((4, 3), past=("run01",))
        self.assertEqual((a["state"], self.calls, [r["outcome"] for r in a["runs"]]),
                         ("halted", [1, 2, 4, 3], ["went through", "stopped at reading C", "went through", "stopped at reading C"]))
        self.assertEqual(a["why"][1], "run03: " + OWNERS.format(name="run03"))
        self.assertNotIn("closing", a)
        a = self.assess(past=("run01", "run03"))
        self.assertEqual((a["state"], [r["decision"] for r in a["runs"]]),
                         ("complete", ["go on", "gone past, on the owner's word", "go on", "gone past, on the owner's word"]))
        self.assertEqual((a["closing"]["went_through"], a["closing"]["stopped_at_reading_c"], a["past"]), ([1, 4], [2, 3], ["run01", "run03"]))
        self.assertEqual(self.assess(past=("run03", "run01", "run03"))["past"], ["run01", "run03"], "a word given twice is one word")
        # without the word, the chain stands where it stood, and what comes after is not looked at
        a = self.assess(past=("run03",))
        self.assertEqual((a["state"], len(a["runs"])), ("halted", 2))
        self.assertEqual(a["why"][1], "run01: the run directories after it were not looked at: ['run02', 'run03']")
        # a word for a run that is not left to the owner
        a = self.assess(past=("run00", "run01", "run03", "run07"))
        self.assertEqual((a["state"], a["why"]), ("halted", ["--past names ['run00', 'run07']: the chain holds no run there that is left to the owner"]))

    def test_no_run_is_stored_twice(self):
        self.drive((1, 4))
        shutil.copytree(self.root / "run00", self.root / "run02")
        a = self.assess()
        self.assertEqual((a["state"], a["why"]), ("halted", ["run02: run 1 is stored twice, in run00 and here: a run is not made again"]))

    def test_a_run_that_does_not_pass_and_did_not_stop_so_halts_it_for_good(self):
        said: list[str] = []
        a = self.drive((1, 4), runner=self.runner(fault="wstat@1"), say=said.append)
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", [1], ["halt"]))
        self.assertEqual(said, ["run00: s4_4c1 — halt"])
        self.assertTrue(a["why"][0].startswith("run00: the judge says FAIL: ["), a["why"])
        self.assertEqual((a["runs"][0]["outcome"], a["runs"][0]["owners"]), (None, []))
        self.assertEqual(self.assess(past=("run00",))["why"], a["why"], "no word of the owner's goes past such a run")
        a = self.drive((1, 4))
        self.assertEqual((a["state"], self.calls), ("halted", [1]), "nothing is run again")

    def test_a_passing_run_in_which_bit_5_is_not_as_said_is_left_to_the_owner(self):
        a = self.drive((1, 4), runner=self.runner(bit5=False))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"], a["runs"][0]["outcome"]), ("halted", [1], "PASS", "went through"))
        self.assertEqual(len(a["why"]), 2)
        self.assertTrue(a["why"][0].startswith("run00: bit 5 of the status did not show after exactly the records it was said to: it showed after 0 "
                                               "and was said for 5 (where said quiet: []; said and not shown: ["), a["why"])
        self.assertEqual(a["why"][1], "run00: " + OWNERS.format(name="run00"))
        self.assertEqual((a["runs"][0]["bit_5"]["as_said"], a["runs"][0]["bit_5"]["shown_after"], a["runs"][0]["bit_5"]["said_after"]), (False, 0, 5))
        a = self.drive((1, 4), past=("run00",))
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("go on", [1, 4], ["gone past, on the owner's word", "go on"]))
        # a run that stopped at reading C, and bit 5 not as said in it: both are said
        said: list[str] = []
        a = self.drive((2,), past=("run00",), runner=self.runner(bit5=False), say=said.append)
        self.assertEqual((a["state"], self.calls, a["runs"][2]["outcome"], len(a["why"])), ("halted", [1, 4, 2], "stopped at reading C", 3))
        self.assertTrue(a["why"][0].startswith("run02: the run stopped at reading C of write 0: "), a["why"])
        self.assertTrue(a["why"][1].startswith("run02: bit 5 of the status did not show after exactly the records it was said to: it showed after 0 and was said for 1 "), a["why"])
        self.assertEqual(said[-1], "run02: s4_4c2, the place 0x00000b02/10/2 (the partner), stopped at reading C, bit 5 NOT as said — halt: the owner's to say")

    def made_into(self, change, k_: int = 1, judged_: bool = True, srlw: str = ""):
        """A runner whose run `k_` is a stored run made into another: `change(words)` on the result, its checksum in
        the run's record, and — `judged_` — the verdict a run script would have stored of it."""
        def runner(k: int, out: Path) -> None:
            self.calls.append(k)
            shutil.copytree(stored_run(PLACE, k, srlw), out)
            if k != k_:
                return
            raw = (out / "result.bin").read_bytes()
            words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
            change(words)
            raw = struct.pack("<%dI" % len(words), *words)
            (out / "result.bin").write_bytes(raw)
            rec = json.loads((out / "run.json").read_text())
            (out / "run.json").write_text(json.dumps(dict(rec, board_crc32=s4_4c_chain.crc(raw))))
            if judged_:
                sets, knowns = self.the_part()
                v = JC.judge_run(words, knowns[k], s1a_run.planned_words(sets[k]), PLACE, k)
                self.assertEqual((v["verdict"], v["bit_5"]["as_said"]), (rec["verdict"], True), "no judge says otherwise of the run for it")
                (out / "verdict.json").write_text(json.dumps(v, indent=1) + "\n")
        return runner

    def test_a_bit_of_the_status_that_is_not_bit_5_is_left_to_the_owner(self):
        """A bit outside the error mask and outside the status of every clean run so far: the judge passes such a run.
        The twin has no such bit: the stored run is made into one — the status after a read, or of a transfer."""
        hdr = JC.SETS["s4_4c1"].HDR
        for k_, at, record, outcome in ((4, T.FARBLK + 7, 0, "went through"), (4, 3, 13, "went through"), (2, T.FARBLK + 7, 0, "stopped at reading C")):
            def change(words, at=at, record=record):
                words[hdr + record * REC + at] |= 0x80
            shutil.rmtree(self.root, ignore_errors=True)
            self.calls = []
            a = self.drive((1, k_), runner=self.made_into(change, k_))
            self.assertEqual((a["state"], [r["decision"] for r in a["runs"]], a["runs"][1]["outcome"]), ("halted", ["go on", "halt: the owner's to say"], outcome), (k_, at))
            self.assertEqual((a["runs"][0]["status_bits_other_than_bit_5"], a["runs"][1]["status_bits_other_than_bit_5"]), ([], [7]))
            said = [w for w in a["why"] if w.startswith("run01: bit(s) [7] of the status showed in it: outside the error mask")]
            self.assertEqual((len(said), len(a["why"])), (1, 2 if k_ == 4 else 3), a["why"])
            self.assertEqual(a["why"][-1], "run01: " + OWNERS.format(name="run01"))

    def test_a_stored_result_the_judge_cannot_read_through_halts_it(self):
        """Reading C of a write whose record says it read no frame: the stage's judge raises. The chain judges every
        stored result again, and is to halt at such a one and say so, not end with a traceback."""
        c = clean(PLACE, 4)[2]["writes"][0]["records"][3]
        hdr = JC.SETS["s4_4c4"].HDR

        def change(words):
            words[hdr + c * REC + 14] = 0xF
        a = self.drive((1, 4), runner=self.made_into(change, 4, judged_=False))
        self.assertEqual((a["state"], [r["decision"] for r in a["runs"]]), ("halted", ["go on", "halt"]))
        self.assertEqual(a["why"], ["run01: the judge could not judge the stored result: IndexError: list index out of range"])
        self.assertNotIn("judge", a["runs"][1])

    def test_a_run_that_left_nothing_behind_is_a_halt(self):
        said: list[str] = []
        a = self.drive(runner=lambda k, out: None, say=said.append)
        self.assertEqual((a["state"], a["why"], said), ("halted", ["run00: there is no run record"], ["run00: None — halt"]))
        self.assertEqual(a["runs"][0]["decision"], "halt")
        (self.root / "run00" / "run.json").write_text("[]")
        self.assertEqual(self.drive()["why"], ["run00: the run record is not a record"])

    def test_what_a_stored_run_must_show(self):
        self.drive((1, 4))
        self.assertEqual(self.assess()["state"], "go on")
        d = self.root / "run01"
        rec = json.loads((d / "run.json").read_text())
        kept = {name: (d / name).read_bytes() for name in ("run.json", "wblk.bin", "acc.bin", "list.bin", "result.bin", "verdict.json")}

        def with_(name: str, data: bytes) -> list[str]:
            (d / name).write_bytes(data)
            a = self.assess()
            (d / name).write_bytes(kept[name])
            self.assertEqual(a["state"], "halted", name)
            return a["why"]

        self.assertIn("run01: the write block kept beside the run is not the block planned for it", with_("wblk.bin", kept["wblk.bin"][:-1] + b"\x01"))
        self.assertIn("run01: the list of accesses kept beside the run is not the list planned for it", with_("acc.bin", kept["acc.bin"][:-1] + b"\x01"))
        self.assertIn("run01: the stored result is not the one whose checksum the board gave", with_("result.bin", kept["result.bin"][:-1] + b"\x01"))
        self.assertIn("run01: the stored result is not the one whose checksum the board gave", with_("result.bin", kept["result.bin"] + b"\x01"))
        odd = kept["result.bin"] + b"\x01"              # no whole number of words, and the run record has its checksum
        (d / "run.json").write_text(json.dumps(dict(rec, board_crc32=s4_4c_chain.crc(odd))))
        self.assertEqual(with_("result.bin", odd), ["run01: the stored result is not the one whose checksum the board gave"])
        (d / "run.json").write_bytes(kept["run.json"])
        (d / "result.bin").unlink()
        self.assertEqual(self.assess()["why"], ["run01: there is no stored result"])
        (d / "result.bin").write_bytes(kept["result.bin"])
        for change, said in ((dict(stage="s4_4d4"), "run01: the run record is of stage s4_4d4: no run of s4_4c"),
                             (dict(stage="s4_4c5"), "run01: the run record is of stage s4_4c5: no run of s4_4c"),
                             (dict(stage=["s4_4c4"]), "run01: the run record is of stage ['s4_4c4']: no run of s4_4c"),
                             (dict(stage=None), "run01: the run record is of stage None: no run of s4_4c"),
                             (dict(stage="s4_4c2"), "run01: the list of accesses kept beside the run is not the list planned for it"),
                             (dict(cor1={"word": "f0000001", "from": "somewhere"}), "run01: the run record says the run was given f0000001 for COR1; the set in force has f0000000"),
                             (dict(card_verified=False), "run01: the card copy was not verified"),
                             (dict(stop="the console failed"), "run01: the run script stopped: the console failed"),
                             (dict(went=False), "run01: the prober was not started"),
                             (dict(problems=["something"]), "run01: the run script found: ['something']"),
                             (dict(verdict="FAIL"), "run01: the run script's verdict is FAIL; the judge says PASS of the stored result"),
                             (dict(restart={"step": 3}), "run01: a reply showed an exception or a restart: {'step': 3}")):
            why = with_("run.json", json.dumps(dict(rec, **change)).encode())
            self.assertTrue(said in why or (change.get("stage") == "s4_4c2" and any("run01: the write block kept beside the run" in w for w in why)), (change, why))
        steps = [x for x in rec["steps"] if not x["cmd"].startswith(f"crc32 {s1a_run.WBLK_ADDR:08x}")]
        why = with_("run.json", json.dumps(dict(rec, steps=steps)).encode())
        self.assertTrue(any("run01: the run record does not show the write block planned for the run" in w for w in why), why)
        self.assertEqual(with_("verdict.json", b"not json")[0], "run01: the verdict stored beside the result is not what the judge says of the stored result")
        self.assertEqual(self.assess()["state"], "go on")
        # a run that stopped at reading C, and the run script's verdict of it is not the judge's
        shutil.rmtree(d)
        shutil.copytree(stored_run(PLACE, 2), d)
        rec = json.loads((d / "run.json").read_text())
        (d / "run.json").write_text(json.dumps(dict(rec, verdict="PASS")))
        a = self.assess()
        self.assertEqual((a["state"], a["why"]), ("halted", ["run01: the run script's verdict is PASS; the judge says FAIL of the stored result"]))
        self.assertEqual((a["runs"][1]["outcome"], a["runs"][1]["owners"]), ("stopped at reading C", []), "what is wanting is not left to the owner")

    def test_what_the_chain_says_of_a_run(self):
        self.drive((1,))
        v = json.loads((self.root / "run00" / "verdict.json").read_text())
        a = self.assess()
        r = a["runs"][0]
        self.assertEqual((a["state"], r["registers"]), ("go on", {name: v["registers"][name]["value"] for name in v["registers"]}))
        self.assertEqual(sorted(r["registers"]), ["COR0", "COR1", "CTL0", "IDCODE", "STAT"])
        self.assertEqual((r["dir"], r["run"], r["set"], r["judge"], r["outcome"], r["place"], r["rule"], r["cell"], r["other_places_of_the_cell"], r["writes"]),
                         ("run00", 1, "s4_4c1", "PASS", "went through", "0x00000b03/10/2", "as it is", 2, ["0x00000b02/10/2 inverted"], 2))
        self.assertEqual(r["set_down"], {"turned_over": v["table"]["turned_over"], "turned_back": v["table"]["turned_back"]})
        self.assertEqual(([o["seen_from_the_place"] for o in r["set_down"]["turned_over"]["the_design_read_one_at"]],
                          [b["what"] for b in r["set_down"]["turned_over"]["bits_of_the_frames_other_than_the_base"]], r["set_down"]["turned_back"]["as_the_base"]),
                         (["the output itself"], ["another place of the output itself", "the place written"], True))
        self.assertEqual(r["bit_5"], {"as_said": True, "said_after": 5, "shown_after": 5, "shown_where_it_was_said_quiet": [], "not_shown_where_it_was_said": [],
                                      "nothing_said_of_records": [], "still_set_after_clearing": []})
        self.assertEqual((r["status_bits_other_than_bit_5"], len(r["result_sha256"]), r["stopped_at_reading_c"], r["owners"]), ([], 64, None, []))
        self.assertEqual((a["made_with"]["image_from"], a["step"], a["runs_planned"], a["set_aside"], a["past"]), ("kept with the runs", "s4_4c", 4, [], []))
        self.assertEqual([k for k in a if "s4_4c" in k or k in ("runs_not_made", "runs_waited_for")], [], "nothing of S4.4c is said in its own chain")

    def test_what_is_under_the_chain_s_directory_and_what_it_is_made_with(self):
        sets, knowns = self.the_part()
        self.drive((1, 4))
        self.assertEqual(self.assess()["state"], "go on")
        fewer = lambda x: {k: v for k, v in x.items() if k != 3}      # noqa: E731
        for s_, k_ in ((fewer(sets), knowns), (sets, fewer(knowns)), ({}, {}), (dict(sets, **{"5": sets[1]}), knowns)):
            self.assertEqual(s4_4c_chain.assess(self.root, PLACE, s_, k_)["why"], ["the part has not a set, and a record of what is known, for each of its runs"])
        other = {**sets, 4: dict(sets[4], image_sha256=hashlib.sha256(b"another image").hexdigest())}
        self.assertEqual(s4_4c_chain.assess(self.root, PLACE, other, knowns)["why"], ["the sets of the part do not declare the same image and the same design"])
        other = {**sets, 4: dict(sets[4], pl_design=dict(sets[4]["pl_design"], bytes=1))}
        self.assertEqual(s4_4c_chain.assess(self.root, PLACE, other, knowns)["why"], ["the sets of the part do not declare the same image and the same design"])
        (self.root / "run03").mkdir()
        self.assertEqual(self.assess()["why"], ["the run directories are not run00, run01, ... without a gap: ['run00', 'run01', 'run03']"])
        (self.root / "run03").rmdir()
        (self.root / "run02").write_text("")
        self.assertEqual(self.assess()["why"], ["what has the name of a run and is not a directory: ['run02']"])
        (self.root / "run02").unlink()
        for n in (2, 3, 4):
            shutil.copytree(self.root / "run00", self.root / f"run{n:02d}")
        self.assertEqual(self.assess()["why"], ["5 run directories for 4 runs"])
        for n in (2, 3, 4):
            shutil.rmtree(self.root / f"run{n:02d}")
        (self.root / "set_aside_once").mkdir()
        a = self.assess()
        self.assertEqual((a["state"], a["set_aside"]), ("go on", ["set_aside_once"]))
        (self.root / "prober.bin").write_bytes(b"another image")
        a = self.drive((1, 4, 2))
        self.assertEqual((a["state"], self.calls, a["why"]), ("halted", [1, 4], ["the image kept with the runs is not the image the set declares"]))

    def test_what_keeps_a_run_from_being_started(self):
        a = self.drive(refuses=lambda k, out: f"the run script refuses the run (REFUSED: no run {k})")
        self.assertEqual((a["state"], self.calls, a["blocked"], a["held"]), ("go on", [], True, "nothing was sent: the run script refuses the run (REFUSED: no run 1)"))

        def cannot(k, out):
            raise RuntimeError("before run00: reset did not give the usual fresh prompt; nothing was run")
        a = self.drive(runner=cannot)
        self.assertEqual((a["state"], a["blocked"], a["held"], (self.root / "run00").exists()),
                         ("go on", True, "before run00: reset did not give the usual fresh prompt; nothing was run", False))
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["blocked"], True)
        sets, knowns = self.the_part()
        other = {k: dict(s, image_sha256=hashlib.sha256(b"another image").hexdigest(), image_bytes=13, image_crc32=s4_4c_chain.crc(b"another image")) for k, s in sets.items()}
        a = s4_4c_chain.drive(self.root.parent / "other", PLACE, other, knowns, self.runner(), (1,), committed=lambda path: "")
        self.assertEqual((a["state"], self.calls, a["why"]), ("halted", [], ["the image of the build is not the image the set declares"]))
        self.drive((1,))
        (self.root / "prober.bin").write_bytes(s1a_run.IMAGE.read_bytes() + b"\0")
        self.assertEqual(self.assess()["state"], "halted")
        (self.root / "prober.bin").write_bytes(s1a_run.IMAGE.read_bytes())
        real_ = s1a_run.IMAGE
        (self.root.parent / "built_since.bin").write_bytes(real_.read_bytes() + b"\0")
        s1a_run.IMAGE = self.root.parent / "built_since.bin"      # the build's image is no longer the one the runs were made with
        try:
            a = self.drive((1, 4))
            self.assertEqual((a["state"], self.calls, a["blocked"]), ("go on", [1], True))
            self.assertEqual(a["held"], "nothing was sent: the image of the build, which the run script would load, is not the image the set declares")
            (self.root / "prober.bin").unlink()
            s1a_run.IMAGE = self.root / "no_image.bin"
            a = self.drive((1, 4))
        finally:
            s1a_run.IMAGE = real_
        self.assertEqual((a["state"], self.calls, a["why"]), ("halted", [1], ["there is no prober image to hold the set to"]))

    def test_s4_4d_is_made_for_the_places_whose_run_of_s4_4c_went_through(self):
        c_root = self.root
        self.drive((1, 2))
        self.drive((4, 3), past=("run01",))
        sets_c, knowns_c = self.the_part()
        c_runs = s4_4c_chain.runs_of_c(c_root, sets_c, knowns_c)
        self.assertEqual(c_runs, {1: of_c("run00"), 2: of_c("run01", STOPPED, True), 4: of_c("run02"), 3: of_c("run03", STOPPED, True)},
                         "runs 2 and 3 stopped at reading C; each run is read by itself, whatever stands before it")
        self.assertEqual(s4_4c_chain.runs_of_c(c_root, sets_c, knowns_c, ("run01",)),
                         {1: of_c("run00"), 2: of_c("run01", STOPPED, False), 4: of_c("run02"), 3: of_c("run03", STOPPED, True)})
        self.root, self.calls = c_root.parent / "chain_d", []
        said: list[str] = []
        a = self.drive((4, 2, 1), SHIFT, c_runs=c_runs, say=said.append)
        self.assertEqual((a["state"], self.calls, a["blocked"]), ("go on", [4], True), "the first run of S4.4d is the first named")
        self.assertEqual(a["held"], f"nothing was sent: run 2: {NOT_FOR}: {C_STOPPED}")
        self.assertEqual((a["step"], a["runs_of_s4_4c"], a["runs_not_stored"], a["runs_not_made"], a["runs_waited_for"]),
                         ("s4_4d", {str(k): c_runs[k] for k in (1, 2, 3, 4)}, [1], {"2": C_STOPPED, "3": C_STOPPED}, []))
        self.assertTrue(said[0].startswith("run00: s4_4d4, the place 0x00000b03/10/31 (the only place), went through; turned_over: the design read one at 1 output(s), "
                                           "1 bit(s) of the frames other than the base; one_shift: "), said)
        self.assertEqual(sorted(a["runs"][0]["set_down"]), ["one_shift", "shifted_through", "turned_over"])
        a = self.drive((4,), SHIFT, c_runs=c_runs)
        self.assertEqual((a["state"], self.calls, a.get("blocked")), ("go on", [4], None))
        self.assertEqual(a["held"], "every run named is stored; of runs [1], which is made next is the owner's to say (--runs)", "only what may be made is offered")
        a = self.drive((1,), SHIFT, c_runs=c_runs, committed=lambda path: "run00 is not committed")
        self.assertEqual((a["state"], self.calls, a["held"]), ("go on", [4], "no further run before run00 is committed as it stands: run00 is not committed"))
        # complete with the runs that may be made: the places whose run of S4.4c stopped are not waited for
        a = self.drive((1,), SHIFT, c_runs=c_runs)
        self.assertEqual((a["state"], self.calls, [(r["run"], r["decision"]) for r in a["runs"]], a["runs_not_stored"]), ("complete", [4, 1], [(4, "go on"), (1, "complete")], []))
        c = a["closing"]
        self.assertEqual((c["went_through"], c["stopped_at_reading_c"], c["no_run"]), ([1, 4], [], {"2": C_STOPPED, "3": C_STOPPED}))
        self.assertIn("then one shift of zero, and then 32", c["what_it_shows"])
        a = self.drive((2, 3), SHIFT, c_runs=c_runs)
        self.assertEqual((a["state"], self.calls), ("complete", [4, 1]), "a complete chain makes no run")
        # a place whose run of S4.4c is not stored is waited for: not complete, and nothing is offered
        fewer = {k: v for k, v in c_runs.items() if k != 3}
        a = self.drive((), SHIFT, c_runs=fewer)
        self.assertEqual((a["state"], a["runs_not_stored"], a["runs_not_made"], a["runs_waited_for"], a.get("blocked")), ("go on", [], {"2": C_STOPPED, "3": C_NONE}, [3], None))
        self.assertEqual(a["held"], f"every run that may be made is stored; no run is made for the others: {{'2': '{C_STOPPED}', '3': '{C_NONE}'}}")
        self.assertNotIn("closing", a)
        a = self.drive((3,), SHIFT, c_runs=fewer)
        self.assertEqual((a["state"], self.calls, a["blocked"], a["held"]), ("go on", [4, 1], True, f"nothing was sent: run 3: {NOT_FOR}: {C_NONE}"))
        # a run of S4.4d that is stored, for a place whose run of S4.4c did not go through
        a = self.assess(SHIFT, c_runs={4: of_c("run02")})
        self.assertEqual((a["state"], a["why"]), ("halted", [f"run01: run 1 is stored: {NOT_FOR}: {C_NONE}"]))
        self.assertEqual(self.assess(SHIFT, c_runs={})["why"], [f"run00: run 4 is stored: {NOT_FOR}: {C_NONE}", "run00: the run directories after it were not looked at: ['run01']"])
        self.assertEqual(self.assess(SHIFT, c_runs=c_runs | {1: of_c("run00", STOPPED, True)})["why"], [f"run01: run 1 is stored: {NOT_FOR}: {C_STOPPED}"])
        # a run of S4.4c that went through and is left to the owner there: no run of S4.4d for its place without the owner's word,
        # and its place is waited for; of a run of S4.4d that is stored the word is not asked again
        left = c_runs | {1: of_c("run00", WENT, True)}
        self.assertEqual(self.assess(SHIFT, c_runs=left)["state"], "complete")
        self.root, self.calls = c_root.parent / "chain_d2", []
        a = self.drive((4, 1), SHIFT, c_runs=left)
        self.assertEqual((a["state"], self.calls, a["blocked"], a["held"]), ("go on", [4], True, f"nothing was sent: run 1: {NOT_FOR}: {C_LEFT.format(dir='run00')}"))
        self.assertEqual((a["runs_not_stored"], a["runs_waited_for"], a["runs_not_made"]["1"]), ([], [1], C_LEFT.format(dir="run00")))
        a = self.drive((4, 1), SHIFT, c_runs=c_runs)
        self.assertEqual((a["state"], self.calls), ("complete", [4, 1]), "with the owner's word for it")
        # no place has a run: complete, with nothing made
        self.root = c_root.parent / "chain_d3"
        a = self.assess(SHIFT, c_runs={k: of_c(f"run0{k}", STOPPED, True) for k in (1, 2, 3, 4)})
        self.assertEqual((a["state"], a["runs"], a["closing"]["went_through"], sorted(a["closing"]["no_run"])), ("complete", [], [], ["1", "2", "3", "4"]))
        self.assertEqual(self.assess(SHIFT, c_runs={})["runs_waited_for"], [1, 2, 3, 4])
        # which runs of S4.4c stand is read from what is stored, and from nothing that does not stand
        (c_root / "run02" / "verdict.json").write_text("{}\n")
        self.assertEqual(sorted(s4_4c_chain.runs_of_c(c_root, sets_c, knowns_c)), [1, 2, 3])
        (c_root / "run05").mkdir()
        self.assertEqual(s4_4c_chain.runs_of_c(c_root, sets_c, knowns_c), {}, "a gap in the directories")
        (c_root / "run05").rmdir()
        self.assertEqual(s4_4c_chain.runs_of_c(c_root, {k: v for k, v in sets_c.items() if k != 2}, knowns_c), {})
        (c_root / "prober.bin").write_bytes(b"another image")
        self.assertEqual(s4_4c_chain.runs_of_c(c_root, sets_c, knowns_c), {})
        self.assertEqual(s4_4c_chain.runs_of_c(c_root.parent / "nowhere", sets_c, knowns_c), {})

    def test_a_run_of_s4_4c_that_is_left_to_the_owner_is_not_taken_for_s4_4d_without_the_owner_s_word(self):
        """A run of S4.4c that went through, and bit 5 was not as said in it: its chain halts there for the owner
        (review of d6f472e). What the chain of S4.4d is told of it says so, until the owner's word is given."""
        a = self.drive((1,), runner=self.runner(bit5=False))
        self.assertEqual((a["state"], a["runs"][0]["outcome"]), ("halted", WENT))
        sets_c, knowns_c = self.the_part()
        self.assertEqual(s4_4c_chain.runs_of_c(self.root, sets_c, knowns_c), {1: of_c("run00", WENT, True)})
        self.assertEqual(s4_4c_chain.runs_of_c(self.root, sets_c, knowns_c, ("run01",)), {1: of_c("run00", WENT, True)}, "a word for another run")
        self.assertEqual(s4_4c_chain.runs_of_c(self.root, sets_c, knowns_c, ("run00",)), {1: of_c("run00", WENT, False)})
        self.assertEqual([s4_4c_chain.not_for(1, {1: of_c("run00", WENT, True)}, stored) for stored in (False, True)], [C_LEFT.format(dir="run00"), ""])
        self.assertEqual([s4_4c_chain.not_for(k, {1: of_c("run00"), 2: of_c("run01", STOPPED)}, stored) for k in (1, 2, 3) for stored in (False, True)],
                         ["", "", C_STOPPED, C_STOPPED, C_NONE, C_NONE])

    def test_the_command_says_where_a_chain_stands_and_touches_nothing(self):
        import subprocess
        chain = [sys.executable, "-B", str(ROOT / "host" / "s4_4c_chain.py")]
        r = subprocess.run(chain + ["--part", "c", "--dir", str(self.root)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("0 run(s) stored of 4; the chain: go on", r.stdout)
        self.assertFalse(self.root.exists(), "looking at a chain writes nothing")
        said = json.loads(r.stdout[:r.stdout.rindex("}") + 1])
        self.assertEqual((said["step"], said["runs_planned"], said["runs_not_stored"], said["state"]), ("s4_4c", 4, [1, 2, 3, 4], "go on"))
        r = subprocess.run(chain + ["--part", "d", "--dir", str(self.root), "--c", str(self.root.parent / "c")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        said = json.loads(r.stdout[:r.stdout.rindex("}") + 1])
        self.assertEqual((said["step"], said["runs_of_s4_4c"], said["runs_waited_for"], said["state"]), ("s4_4d", {}, [1, 2, 3, 4], "go on"))
        r = subprocess.run(chain + ["--part", "c", "--dir", str(self.root), "--past", "run00"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("--past names ['run00']: the chain holds no run there that is left to the owner", r.stdout)
        self.assertIn("HALTED — ", r.stdout)
        for args, said in ((["--part", "d", "--dir", str(self.root)], "REFUSED: --c names where the chain of S4.4c is stored, and is given with --part d and only with it"),
                           (["--part", "c", "--dir", str(self.root), "--c", str(self.root)], "REFUSED: --c names where the chain of S4.4c is stored"),
                           (["--part", "c", "--dir", str(self.root), "--c-past", "run00"], "and only with it; so is --c-past"),
                           (["--part", "c", "--dir", str(self.root), "--runs", "1,5"], "'1,5': the runs of a part are [1, 2, 3, 4], and each is made once"),
                           (["--part", "c", "--dir", str(self.root), "--runs", "0"], "'0': the runs of a part are [1, 2, 3, 4], and each is made once"),
                           (["--part", "c", "--dir", str(self.root), "--runs", "2,2"], "'2,2': the runs of a part are [1, 2, 3, 4], and each is made once"),
                           (["--part", "c", "--dir", str(self.root), "--runs", "2,x"], "'2,x' is not a list of runs, as 4,2,3"),
                           (["--part", "e", "--dir", str(self.root)], "argument --part: invalid choice: 'e'")):
            r = subprocess.run(chain + args, capture_output=True, text=True)
            self.assertEqual(r.returncode, 2, args)
            self.assertIn(said, r.stdout + r.stderr)
        self.assertFalse(self.root.exists())
        self.assertEqual(s4_4c_chain.runs_named("4,2,3"), (4, 2, 3))

    def test_the_command_goes_on_with_the_runs_named_and_with_run_1_of_s4_4c_where_none_is(self):
        """The command's own wiring, with the board's runner and the run script's dry run put aside: which runs it
        asks for, what it hands on, what it ends with."""
        seen: list = []
        real_drive, real_runner, real_part, real_of_c = s4_4c_chain.drive, s4_4c_chain.board_runner, s4_4c_chain.the_part, s4_4c_chain.runs_of_c
        words: list = []

        def drive(root, kind, sets, knowns, runner, order, past, c_runs, **kw):
            seen.append((root, kind, order, past, c_runs, kw["max_new"], runner, kw["refuses"](3, root / "run00")))
            return real_drive(root, kind, sets, knowns, self.runner(kind=kind), order, past, c_runs, max_new=kw["max_new"], say=kw["say"], committed=lambda path: "")

        def of_c_(c_root, sets, knowns, past=()):
            words.append(past)
            return {1: of_c("run00")} if c_root.name == "c" else real_of_c(c_root, sets, knowns, past)
        s4_4c_chain.drive, s4_4c_chain.board_runner = drive, lambda root, kind: ("the board's runner", root, kind)
        s4_4c_chain.the_part = lambda kind: self.the_part(kind)
        s4_4c_chain.runs_of_c = of_c_
        try:
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = s4_4c_chain.main(["--part", "c", "--dir", str(self.root), "--go"])
            self.assertEqual((rc, self.calls, seen[-1][1:6]), (0, [1], (PLACE, (1,), (), None, None)))
            self.assertEqual(seen[-1][6], ("the board's runner", self.root, PLACE))
            self.assertEqual(seen[-1][7], "", "the run script's own dry run has nothing against run 3 of the part")
            self.assertIn("run00: s4_4c1, the place 0x00000b03/10/2 (as it is), went through", said.getvalue())
            self.assertIn("HELD: every run named is stored; of runs [2, 3, 4], which is made next is the owner's to say (--runs)", said.getvalue())
            self.assertIn("1 run(s) stored of 4; the chain: go on", said.getvalue())
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = s4_4c_chain.main(["--part", "c", "--dir", str(self.root), "--go", "--runs", "2,4", "--max-new", "1"])
            self.assertEqual((rc, self.calls, seen[-1][2:6]), (1, [1, 2], ((2, 4), (), None, 1)))
            self.assertIn("HALTED — if the run wrote: the board is switched off and on by hand", said.getvalue())
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = s4_4c_chain.main(["--part", "c", "--dir", str(self.root), "--go", "--runs", "4", "--past", "run01"])
            self.assertEqual((rc, self.calls, seen[-1][2:6]), (0, [1, 2, 4], ((4,), ("run01",), None, None)))
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = s4_4c_chain.main(["--part", "c", "--dir", str(self.root), "--past", "run01"])
            self.assertEqual((rc, len(seen)), (0, 3), "without --go nothing is driven")
            self.assertIn("3 run(s) stored of 4; the chain: go on", said.getvalue())
            # S4.4d: no run without --runs; the runs of S4.4c that went through are handed on
            d_root, self.calls = self.root.parent / "d", []
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = s4_4c_chain.main(["--part", "d", "--dir", str(d_root), "--c", str(self.root.parent / "c"), "--go"])
            self.assertEqual((rc, self.calls, seen[-1][:6], words), (0, [], (d_root, SHIFT, (), (), {1: of_c("run00")}, None), [()]))
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = s4_4c_chain.main(["--part", "d", "--dir", str(d_root), "--c", str(self.root.parent / "c"), "--go", "--runs", "4"])
            self.assertEqual((rc, self.calls), (1, []), "held and blocked: the command ends with a code")
            self.assertIn(f"HELD: nothing was sent: run 4: {NOT_FOR}: {C_NONE}", said.getvalue())
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = s4_4c_chain.main(["--part", "d", "--dir", str(d_root), "--c", str(self.root), "--c-past", "run01", "--go", "--runs", "4"])
            self.assertEqual((rc, self.calls, seen[-1][4], words[-1]), (0, [4], {1: of_c("run00"), 2: of_c("run01", STOPPED, False), 4: of_c("run02")}, ("run01",)),
                             "the chain of S4.4c as it is stored, and the owner's word for a run of it handed on")
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = s4_4c_chain.main(["--part", "d", "--dir", str(d_root), "--c", str(self.root), "--c-past", "run01"])
            self.assertEqual((rc, words[-1], len(seen)), (0, ("run01",), 6), "and when the chain is only looked at")
            self.assertIn("1 run(s) stored of 4; the chain: go on", said.getvalue())
            s4_4c_chain.the_part = lambda kind: (_ for _ in ()).throw(ValueError("no set"))
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = s4_4c_chain.main(["--part", "c", "--dir", str(self.root)])
            self.assertEqual((rc, said.getvalue().strip()), (2, "REFUSED: the sets of the part cannot be had: no set"))
        finally:
            s4_4c_chain.drive, s4_4c_chain.board_runner, s4_4c_chain.the_part, s4_4c_chain.runs_of_c = real_drive, real_runner, real_part, real_of_c

    def test_the_run_script_s_own_refusal_is_asked_for(self):
        self.assertEqual(s4_4c_chain.refusal(PLACE, 1, self.root / "run00"), "")
        self.assertEqual(s4_4c_chain.refusal(SHIFT, 4, self.root / "run03"), "")
        (self.root / "run00").mkdir(parents=True)
        self.assertEqual(s4_4c_chain.refusal(PLACE, 1, self.root / "run00"), "REFUSED: --out must name a directory that does not exist yet")

    def test_the_parts_as_the_run_script_has_them(self):
        for kind, step in ((PLACE, "s4_4c"), (SHIFT, "s4_4d")):
            sets, knowns = s4_4c_chain.the_part(kind)
            self.assertEqual((sorted(sets), sorted(knowns)), ([1, 2, 3, 4], [1, 2, 3, 4]))
            self.assertEqual([s["params"][s1a_run.P_COR1] for s in sets.values()], ["00000000"] * 4, "what S4.0 read on the board")
            self.assertEqual(s4_4c_chain.whole(sets, knowns), "")
            a = s4_4c_chain.assess(self.root, kind, sets, knowns)
            self.assertEqual((a["state"], a["runs_not_stored"], a["runs_planned"], a["step"], a["runs"]), ("go on", [1, 2, 3, 4], 4, step, []))


if __name__ == "__main__":
    unittest.main()
