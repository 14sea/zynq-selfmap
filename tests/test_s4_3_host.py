"""S4.3 on the host — docs/s4_plan.md, sections 31 and 32: the rule for the runs and the cells, the lists a run is
given, the sixteen sets, the judge of the step, the table and the document, the chain, and the run script's part.

The device is the made-up one of the twin's tests (tests/test_prober_s2_2.py), with a map made up for this step: the
RAM's 256 cells lie in four frames of a column of seven — the last four, so that the last of them is the last of its
column — in two words of each, 32 cells a word. The shift registers' places are those of tests/test_s4_host.py. What
the judge is given as "stored by earlier steps" is made up to fit, in the form the stored documents have."""
from __future__ import annotations

import copy
import json
import shutil
import struct
import sys
import unittest
import zlib
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_3_chain  # noqa: E402
import s4_3_judge as J3  # noqa: E402
import s4_3_states as st3  # noqa: E402
import s4_3_table  # noqa: E402
import s4_judge  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
import test_prober_s2_3 as T9  # noqa: E402
import test_prober_s4 as T  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
import test_s4_host as H  # noqa: E402
from test_prober_s2_3 import DESIGN  # noqa: E402
from test_prober_s4 import DATA, FARBLK, FRAME, REC  # noqa: E402

BUILD = ROOT / "build" / "prober"
SCHEMA = json.loads((ROOT / "schemas" / "write_map_v1.schema.json").read_text())
CENSUS = T8.census()
FRAMES4 = (0xA03, 0xA04, 0xA05, 0xA06)                 # the last four of the column of seven; after 0xa06 the census has 0xa80
W_LOW, W_HIGH = 17, 44
UP, DOWN = st.UP, st.DOWN
RUNS = 8


def cells() -> list[tuple[int, int, int, int, int, int]]:
    """(RAM address, memory, frame address, word, bit, inverted): 64 cells a frame, by the address modulo four; memories
    0 and 2 in the lower word and 1 and 3 in the higher; the bits in an order of their own."""
    return [(n % 64, n // 64, FRAMES4[n % 64 % 4], W_LOW if n // 64 in (0, 2) else W_HIGH, ((n % 64 // 4) * 2 + n // 64 // 2) * 7 % 32, 0) for n in range(256)]


def as_stored(some) -> dict:
    """A map as S2.3 stored it, as far as S4.3 reads it: the entries of tests/test_s4_host.py, each with the memory and
    the RAM address its cell number is made of, as the stored map has them."""
    return {"entries": [dict(e, memory=e["cell"] // 64, ram_address=e["cell"] % 64) for e in H.as_stored(some)["entries"]]}


CELLS = cells()
RAM_MAP, SRL_MAP = as_stored(CELLS), H.SRL_MAP
AFTER = 0xA80
SRL_READS = [(0xB00, 3), (0xB03, 3)]
_memo: dict = {}


def once(name, make):
    if name not in _memo:
        _memo[name] = make()
    return _memo[name]


def plan(kind: str, k: int, ram_map: dict = RAM_MAP) -> dict:
    return st3.plan(kind, k, DESIGN, CENSUS, ram_map, SRL_MAP)


def base_frames() -> dict:
    """What a run of S2.3's first state stored on this device: the frames of the RAM's column, by address."""
    def make():
        p = st.plan(st.NONE, DESIGN, CENSUS, RAM_MAP, SRL_MAP)
        r = T9.Run(states=st9.code_run()[:1], reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells())
        assert r.status == 1, r.status
        return s4_judge.frames_of_state_0(r.words)
    return once("base frames", make)


def known(k: int, **over) -> dict:
    kn = dict(DESIGN, census=CENSUS, ram_map=RAM_MAP, srl_map=SRL_MAP, registers_under_s2a=dict(H.UNDER), frames_of_s2_3_state_0=base_frames(), cor1_in_s4_0=H.COR1)
    if st3.runs(CENSUS, RAM_MAP)[k]["column_after"] is not None:
        kn["frame_after_in_s2_2"] = {"address": f"{AFTER:#010x}", "words": [0] * FRAME, "states": 3, "from": "made up"}
    kn.update(over)
    return {a: b for a, b in kn.items() if b is not None}


def twin(kind: str, k: int, fault: str = "", bit5: bool = True, **more) -> tuple[dict, T.Run]:
    p = plan(kind, k)
    return p, T.Run(kind, fault=fault, entries=p["entries"], wblk=p["wblk"], reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=bit5, **more)


def planned(p: dict, r: T.Run) -> list[int]:
    return list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + p["wblk"]


def judged(kind: str, k: int, p: dict, r: T.Run, kn: dict | None = None, words=None, plan_words=None) -> dict:
    return J3.judge_run(r.words if words is None else words, known(k) if kn is None else kn, planned(p, r) if plan_words is None else plan_words, kind, k)


def clean(kind: str, k: int) -> tuple[dict, T.Run, dict]:
    def make():
        p, r = twin(kind, k)
        return p, r, judged(kind, k, p, r)
    return once(("clean", kind, k), make)


def faulty(kind: str, k: int, fault: str, **more) -> tuple[dict, T.Run, dict]:
    p, r = twin(kind, k, fault, **more)
    return p, r, judged(kind, k, p, r)


def tampered(kind: str, k: int, change) -> dict:
    """The verdict on a clean run's words with something changed: `change(words, r)` changes them in place."""
    p, r, _ = clean(kind, k)
    words = list(r.words)
    change(words, r)
    return judged(kind, k, p, r, words=words)


def has(v: dict, text: str) -> bool:
    return any(text in p for p in v["problems"])


def frame_at(r: T.Run, record: int, j: int, word: int) -> int:
    """Where word `word` of frame j of a record lies in the result."""
    return r.hb + record * REC + DATA + FRAME * (j + 1) + word


class TheRule(unittest.TestCase):
    def test_the_runs_of_a_part_on_the_stored_map(self):
        """Section 31's table, from the map S2.3 stored and the census: the frames by address, in a frame the lower
        word first, in a word the cells by number."""
        census = json.loads(s2_2_shares.CENSUS.read_text())
        ram_map = json.loads(st.RAM_MAP.read_text())
        runs = st3.runs(census, ram_map)
        self.assertEqual([(r["run"], r["address"], r["word"], r["cells"][0]["cell"], r["cells"][-1]["cell"], sorted({c["memory"] for c in r["cells"]}), r["next"])
                          for r in runs],
                         [(0, 0x00401220, 61, 72, 190, [1, 2], 0x00401221), (1, 0x00401220, 62, 8, 254, [0, 3], 0x00401221),
                          (2, 0x00401221, 61, 73, 191, [1, 2], 0x00401222), (3, 0x00401221, 62, 9, 255, [0, 3], 0x00401222),
                          (4, 0x00401222, 61, 64, 182, [1, 2], 0x00401223), (5, 0x00401222, 62, 0, 246, [0, 3], 0x00401223),
                          (6, 0x00401223, 61, 65, 183, [1, 2], 0x00401280), (7, 0x00401223, 62, 1, 247, [0, 3], 0x00401280)])
        self.assertEqual(len(runs), J3.RUNS, "the number the run script's table is made with")
        self.assertEqual([r["column_after"] is not None for r in runs], [False] * 6 + [True] * 2, "the last frame of the column: the address after it is in another")
        self.assertEqual({r["mask"] for r in runs}, {0xFFFFFFFF}, "by the stored map every bit of a run's word is a cell")
        self.assertEqual(sorted(c["cell"] for r in runs for c in r["cells"]), list(range(256)), "every cell in exactly one run")
        for r in runs:
            self.assertEqual([c["cell"] for c in r["cells"]], sorted(c["cell"] for c in r["cells"]))
            self.assertEqual({(c["cell"] // 64, c["cell"] % 64) for c in r["cells"]}, {(c["memory"], c["ram_address"]) for c in r["cells"]})
        column = runs[6]["column_after"]
        self.assertEqual((column[0], column[-1], len(column)), (0x00401280, 0x004012A3, 36))
        self.assertEqual(runs[0]["cells"][-1]["cell"], 190, "the cell S4.2's second run turned over is the last of run 0: both columns are read with it")
        self.assertEqual(runs[1]["cells"][0]["cell"], 8, "and the cell of its first run the first of run 1")

    def test_the_numbers_of_a_run_on_the_stored_map(self):
        design = json.loads(st.DESIGN.read_text())
        census = json.loads(s2_2_shares.CENSUS.read_text())
        maps = [json.loads(f.read_text()) for f in (st.RAM_MAP, st.SRL_MAP)]
        got = {}
        for kind in st3.PARTS:
            for k in range(J3.RUNS):
                p = st3.plan(kind, k, design, census, *maps)
                got[(kind, k)] = (len(p["entries"]), len(p["log"]), len(p["reads"]), p["records"], p["result_words"])
                self.assertEqual((len(p["states"]), p["writes"], len(p["cells"]), p["hdr"]), (3, 64, 32, J3.SETS[st3.set_name(kind, k)].HDR))
                self.assertEqual((p["write"]["cells"], p["write"]["cells_set"]), (64, 0 if kind == UP else 64), "the frame written holds no set cell, or only set cells")
                self.assertEqual({c["bit_before"] for c in p["cells"]}, {0 if kind == UP else 1})
                self.assertLessEqual(p["result_words"], st.RESULT_MAX_WORDS)
                self.assertLessEqual(len(p["reads"]), s2_2_shares.LIST_MAX)
        for k in range(J3.RUNS):
            edge = k >= 6
            self.assertEqual(got[(UP, k)], (13720, 13651, 36 if edge else 24, 440 if edge else 404, 238582 if edge else 221302))
            self.assertEqual(got[(DOWN, k)], (13848, 13779, 36 if edge else 24, 440 if edge else 404, 238838 if edge else 221558))
        self.assertEqual(J3.LOG_ACCESSES, {UP: 13651, DOWN: 13779})
        self.assertFalse(st9.may_write(st3.plan(UP, 0, design, census, *maps)["entries"], design) >> 0x18 & 1, "no run shifts")

    def test_the_command_lists_the_runs_of_the_board(self):
        import contextlib, io
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            self.assertEqual(st3.main(["s4_3_states.py"]), 0)
        lines = said.getvalue().splitlines()
        self.assertEqual(len(lines), 16)
        self.assertEqual(lines[0], "s4_3u0: 0x00401220 word 61, 32 cells (72 to 190), 64 writes, 0x00401221 after it; 13720 entries (13651 accesses), "
                                   "24 reads a state, 404 records, result 221302 words (885208 bytes)")
        self.assertEqual(lines[15], "s4_3d7: 0x00401223 word 62, 32 cells (1 to 247), 64 writes, 0x00401280 after it — in the column after; 13848 entries "
                                    "(13779 accesses), 36 reads a state, 440 records, result 238838 words (955352 bytes)")
        self.assertEqual([line.split(":")[0] for line in lines], [st3.set_name(kind, k) for kind in st3.PARTS for k in range(RUNS)])
        self.assertEqual([" — in the column after" in line for line in lines], [False] * 6 + [True] * 2 + [False] * 6 + [True] * 2)

    def test_the_rule_does_not_depend_on_the_order_of_the_map_s_entries(self):
        runs = st3.runs(CENSUS, RAM_MAP)
        self.assertEqual([(r["address"], r["word"], len(r["cells"]), r["next"], r["column_after"]) for r in runs],
                         [(far, word, 32, FRAMES4[i + 1] if i < 3 else AFTER, None if i < 3 else [AFTER + m for m in range(4)])
                          for i, far in enumerate(FRAMES4) for word in (W_LOW, W_HIGH)])
        turned = {"entries": list(reversed(RAM_MAP["entries"]))}
        self.assertEqual(st3.runs(CENSUS, turned), runs)
        for r in runs:
            self.assertEqual([c["cell"] for c in r["cells"]], sorted(c["cell"] for c in r["cells"]))
            self.assertEqual(r["mask"], sum(1 << c["bit"] for c in r["cells"]))

    def test_a_word_with_fewer_cells_has_a_run_of_its_own_and_a_mask_of_those_bits(self):
        some = H.as_stored([c for c in CELLS if not (c[2] == 0xA04 and c[3] == W_HIGH and c[4] >= 8)])
        runs = st3.runs(CENSUS, some)
        short = [r for r in runs if (r["address"], r["word"]) == (0xA04, W_HIGH)][0]
        self.assertEqual((len(runs), len(short["cells"]), short["mask"]), (8, 8, 0xFF))
        p = st3.plan(UP, short["run"], DESIGN, CENSUS, some, SRL_MAP)
        self.assertEqual((p["writes"], p["wblk"][st.WB_PLACES:st.WB_PLACES + 3]), (16, [0xA04, W_HIGH, 0xFF]))

    def test_what_is_refused(self):
        with self.assertRaisesRegex(ValueError, "a part has 8 runs, 0 to 7; 8 is none of them"):
            plan(UP, 8)
        for index in (-1, True, "0", None):
            with self.assertRaisesRegex(ValueError, "is none of them"):
                plan(UP, index)
        for kind in (st.LOADED, st.ONES, "sideways"):
            with self.assertRaisesRegex(ValueError, "S4.3 has no part of the kind"):
                plan(kind, 0)
        with self.assertRaisesRegex(ValueError, "the stored map has no entries"):
            st3.runs(CENSUS, {"entries": []})
        with self.assertRaisesRegex(ValueError, "no run 8 of a part 'sideways'"):
            st3.set_name("sideways", 8)
        with self.assertRaisesRegex(ValueError, "no run True of a part"):
            st3.set_name(UP, True)
        self.assertEqual([st3.set_name(UP, 0), st3.set_name(DOWN, 7)], ["s4_3u0", "s4_3d7"])
        # a frame after which the census has no address of block type 0: the last of all — what follows it is block type 1
        last = max(s2_2_shares.layout(CENSUS)["block0"])
        at_the_end = H.as_stored([(a, k, last if far == 0xA06 else far, w, b, i) for a, k, far, w, b, i in CELLS if far == 0xA06])
        with self.assertRaisesRegex(ValueError, "the frames do not lie in one column|the census has no address of block type 0 after"):
            st3.runs(CENSUS, at_the_end)
        with self.assertRaisesRegex(ValueError, "a run with no cell"):
            st3.accesses(UP, DESIGN, [])
        with self.assertRaisesRegex(ValueError, "a run with no cell"):
            st3.states(UP, [])

    def test_a_column_after_that_the_list_reads_already_is_not_read_again(self):
        """The cells in the column before the shift registers': the address after its last frame is in the shift
        registers' column, which every run reads."""
        moved = as_stored([(a, k, far - 0xA03 + 0xA80, w, b, i) for a, k, far, w, b, i in CELLS])
        run = st3.runs(CENSUS, moved)[7]
        self.assertEqual((run["address"], run["next"], run["column_after"]), (0xA83, 0xB00, [0xB00 + m for m in range(6)]))
        self.assertEqual(st3.plan(UP, 7, DESIGN, CENSUS, moved, SRL_MAP)["reads"], [(0xA80, 3), (0xA83, 1)] + SRL_READS)
        self.assertEqual(st3.plan(UP, 0, DESIGN, CENSUS, moved, SRL_MAP)["reads"], [(0xA80, 3), (0xA83, 1)] + SRL_READS)

    def test_a_frame_whose_row_ends_with_it_has_no_address_after_it(self):
        lay = s2_2_shares.layout(CENSUS)
        still = [far for far in lay["block0"] if s2_2_shares.register_after(lay, far, 0) == far]
        self.assertTrue(still, "the made-up device has rows that end where the register stands still")
        column = next(c for c in s2_2_shares.columns(lay) if still[0] in c)
        moved = H.as_stored([(a, k, column[-1], w, b, i) for a, k, far, w, b, i in CELLS if far == 0xA06])
        with self.assertRaisesRegex(ValueError, f"the census has no address of block type 0 after {column[-1]:#010x}"):
            st3.runs(CENSUS, moved)


class TheLists(unittest.TestCase):
    def test_three_states_and_what_the_ram_holds_when_the_frames_of_each_are_read(self):
        for kind, ram in ((UP, st9.base()), (DOWN, [15] * st9.DEPTH)):
            p = plan(kind, 3)
            last = p["cells"][-1]
            self.assertEqual([(s["name"], s["writes"]) for s in p["states"]], [("before", 0), ("the cells", 63), ("after", 1)])
            self.assertEqual([s["ram"] for s in p["states"]], [ram, st.turned(ram, last), ram])
            self.assertEqual(sum(a != b for a, b in zip(p["states"][1]["ram"], ram)), 1, "one address of the RAM, one cell")

    def test_the_list_of_accesses_entry_for_entry(self):
        """Made again here from the plan's cells, by the words of section 31, and held to the list the program makes."""
        reg = st9.registers(DESIGN)
        srl = st9.srl_words(DESIGN)
        for kind, k in ((UP, 0), (DOWN, 5), (UP, 7)):
            p = plan(kind, k)
            ram = st9.base() if kind == UP else [15] * st9.DEPTH
            made = 0 if kind == UP else st9.DEPTH
            want: list[tuple[int, int, int]] = []

            def readings(held):
                for a in range(st9.DEPTH):
                    want.extend([(st.A_WRITE, reg["RAM_ADDR"], a), (st.A_EXPECT, reg["RAM_DATA"], held[a])])
                for a in range(st9.SRL_DEPTH):
                    want.extend([(st.A_WRITE, reg["SRL_ADDR"], a), (st.A_EXPECT, reg["SRL_DATA"], srl[a])])
                want.extend([(st.A_EXPECT, reg["WRITES"], made), (st.A_READ, reg["COUNT"], 0), (st.A_READ, reg["COUNT"], 0)])

            def over(cell):
                return [v ^ (1 << cell["memory"] if a == cell["ram_address"] else 0) for a, v in enumerate(ram)]

            if kind == DOWN:
                for a in range(st9.DEPTH):
                    want.extend([(st.A_WRITE, reg["RAM_ADDR"], a), (st.A_WRITE, reg["RAM_DATA"], 15)])
            readings(ram); want.append((st.A_MARK, 0, st.MARK_FRAMES)); readings(ram); want.append((st.A_MARK, 0, st.MARK_END))
            readings(ram)
            for i, cell in enumerate(p["cells"][:-1]):
                want.append((st.A_MARK, 0, st.MARK_WRITE | (2 * i) << 8)); readings(over(cell))
                want.append((st.A_MARK, 0, st.MARK_WRITE | (2 * i + 1) << 8)); readings(ram)
            last = p["cells"][-1]
            want.append((st.A_MARK, 0, st.MARK_WRITE | 62 << 8)); readings(over(last))
            want.append((st.A_MARK, 0, st.MARK_FRAMES)); readings(over(last)); want.append((st.A_MARK, 0, st.MARK_END))
            readings(over(last)); want.append((st.A_MARK, 0, st.MARK_WRITE | 63 << 8)); readings(ram)
            want.append((st.A_MARK, 0, st.MARK_FRAMES)); readings(ram); want.append((st.A_MARK, 0, st.MARK_END))
            self.assertEqual(p["entries"], want, (kind, k))
            self.assertEqual(sum(1 for e in want if e == (st.A_READ, reg["COUNT"], 0)), 2 * 70, "seventy sets of readings")
            self.assertEqual(p["may_write"], st9.may_write(want, DESIGN))
            self.assertEqual(p["acc"], st9.acc_words(want, DESIGN))
            self.assertEqual(len(p["log"]), 1 + sum(1 for e in want if e[0] != st.A_MARK))

    def test_the_block_one_address_one_place_each_cell_s_flip_twice(self):
        for kind in st3.PARTS:
            for k in range(RUNS):
                p = plan(kind, k)
                far, word = FRAMES4[k // 2], (W_LOW, W_HIGH)[k % 2]
                b = p["wblk"]
                self.assertEqual((b[0], b[1], b[st.WB_FARS:st.WB_N_PLACES]), (st.WBLK_MAGIC, 1, [far, 0, 0, 0]), "one address may be written")
                self.assertEqual((b[st.WB_N_PLACES], b[st.WB_PLACES:st.WB_PLACES + 3], any(b[st.WB_PLACES + 3:st.WB_N_ENTRIES])), (1, [far, word, 0xFFFFFFFF], False))
                flips = [c["word"] << 8 | c["bit"] for c in p["cells"]]
                self.assertEqual((b[st.WB_N_ENTRIES], b[st.WB_ENTRIES:]), (64, [x for f in flips for x in (far, f, far, f)]))
                self.assertEqual(p["write_list"], [(far, f) for f in flips for _ in range(2)])
                self.assertEqual({c["word"] for c in p["cells"]}, {word})
                self.assertEqual(len(set(flips)), 32)
                self.assertEqual([(c["cell"], c["flip"]) for c in p["cells"]],
                                 [(64 * m + a, w << 8 | bit) for a, m, f, w, bit, _ in sorted(CELLS, key=lambda c: 64 * c[1] + c[0]) if (f, w) == (far, word)])

    def test_the_list_of_reads_and_the_column_after(self):
        column = [(0xA00, 3), (0xA03, 3), (0xA06, 1)]
        for k in range(RUNS):
            p = plan(UP, k)
            self.assertEqual(p["reads"], column + SRL_READS + ([(0xA80, 3), (0xA83, 1)] if k >= 6 else []), k)
            self.assertEqual(p["records"], 2 + 10 + 3 * len(p["reads"]) + 5 * 64)
            self.assertEqual(p["result_words"], p["hdr"] + p["records"] * REC)
            self.assertEqual((p["write"]["address"], p["write"]["next"], p["write"]["column_after"]),
                             (FRAMES4[k // 2], FRAMES4[k // 2 + 1] if k < 6 else AFTER, None if k < 6 else [AFTER + m for m in range(4)]))

    def test_a_part_that_would_not_write_the_frame_it_is_for_is_refused(self):
        inverted = H.as_stored([(a, k, far, w, b, 1 if (far, w, b) == (0xA03, W_LOW, 0) else i) for a, k, far, w, b, i in CELLS])
        p = plan(UP, 0, inverted)
        self.assertEqual([c["bit_before"] for c in p["cells"] if c["bit"] == 0], [1], "an inverted place reads one where the cell holds zero")
        with self.assertRaisesRegex(ValueError, "a write at 0x00000a04, which the block does not name"):
            st.write_block([0xA03], [(0xA03, W_LOW, 0xFFFFFFFF)], [(0xA04, W_LOW << 8)])


class TheSets(unittest.TestCase):
    def setUp(self) -> None:
        H9.prepared()

    def test_each_set_is_the_plan_of_its_run_on_the_stored_map(self):
        design = json.loads(st.DESIGN.read_text())
        census = json.loads(s2_2_shares.CENSUS.read_text())
        maps = [json.loads(f.read_text()) for f in (st.RAM_MAP, st.SRL_MAP)]
        block0 = s2_2_shares.layout(census)["block0"]
        self.assertEqual(sorted(J3.SETS), sorted(st3.set_name(kind, k) for kind in st3.PARTS for k in range(8)))
        for kind in st3.PARTS:
            for k in range(J3.RUNS):
                name = st3.set_name(kind, k)
                p = st3.plan(kind, k, design, census, *maps)
                exp = json.loads((BUILD / f"expected_{name}.json").read_text())
                par = [int(w, 16) for w in exp["params"]]
                self.assertEqual((par[2], par[3], par[4], par[7], par[16], par[18], par[19], par[20], par[23]),
                                 (10, min(block0), max(block0), 3, len(p["reads"]), len(p["entries"]), p["may_write"], 64, 0), name)
                self.assertEqual(par, [int(w, 16) for w in json.loads((BUILD / "expected_s4_2a.json").read_text())["params"]][:7] + [3] + par[8:16]
                                 + [len(p["reads"]), 0, len(p["entries"]), p["may_write"], 64] + par[21:], "the block of parameters of S4.2's sets, but for the counts")
                self.assertEqual(par[21:23] + par[24:], [int(w, 16) for w in json.loads((BUILD / "expected_s4_2a.json").read_text())["params"]][21:23]
                                 + [int(w, 16) for w in json.loads((BUILD / "expected_s4_2a.json").read_text())["params"]][24:])
                self.assertEqual([int(w, 16) for w in exp["list"]], s2_2_shares.list_words(p["reads"]))
                self.assertEqual([int(w, 16) for w in exp["acc"]], p["acc"])
                self.assertEqual([int(w, 16) for w in exp["wblk"]], p["wblk"])
                self.assertEqual((exp["records"], exp["result_words"], exp["image_sha256"]), (p["records"], p["result_words"], T.IMAGE_SHA256))
                self.assertEqual(exp["console"][1], "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"]))
                self.assertIn(f"run {k}", exp["stage"])
                self.assertEqual(exp["pl_design"]["file"], "build/pl/s2a.bit")

    def test_the_run_script_s_table(self):
        for name, layout in J3.SETS.items():
            entry = s1a_run.STAGES[name]
            self.assertIs(entry["judge"], layout)
            self.assertEqual((entry["s4"], entry["s4_3"], entry["expected"], entry["s4_0"], entry["known"], entry["census"]),
                             (layout.KIND, layout.RUN, BUILD / f"expected_{name}.json", s1a_run.S4_0_VERDICT, st.DESIGN, s2_2_shares.CENSUS))
            self.assertEqual(name, st3.set_name(layout.KIND, layout.RUN))
            self.assertEqual((layout.STAGE, layout.REC, layout.HDR, layout.MAX_RECORDS), (10, 480, 80 + 2 * J3.LOG_ACCESSES[layout.KIND],
                                                                                         (st.RESULT_MAX_WORDS - 80 - 2 * J3.LOG_ACCESSES[layout.KIND]) // 480))
            self.assertGreaterEqual(layout.MAX_RECORDS, 440)
            same = sorted(other for other, m in s1a_run.STAGES.items() if (m["judge"].HDR, m["judge"].REC) == (layout.HDR, layout.REC))
            self.assertEqual(same, sorted(st3.set_name(layout.KIND, k) for k in range(8)), "the eight runs of a part have one layout, and no other stage has it: "
                             "the run script takes a result for the run it made where several have its layout")
        import ast
        loaded = [n for n in ast.walk(ast.parse((ROOT / "host" / "s4_3_judge.py").read_text())) if isinstance(n, ast.Assign) and n.col_offset == 0
                  and any(w in ast.unparse(n.value) for w in ("plan(", "runs(", "read_text("))]
        self.assertEqual(loaded, [], "nothing of the design, the census or a stored map is read when the judge is loaded: the run script loads every judge")

    def test_a_layout_judges_the_run_it_is_of(self):
        p, r, v = clean(UP, 0)
        self.assertEqual(J3.SETS["s4_3u0"].judge(r.words, known(0), planned(p, r))["verdict"], "PASS")
        self.assertTrue(has(J3.SETS["s4_3u1"].judge(r.words, known(1), planned(p, r)), "the list of accesses is not the one the step has"))
        self.assertTrue(has(J3.SETS["s4_3d0"].judge(r.words, known(0), planned(p, r)), "the list of accesses is not the one the step has"))

    def test_what_the_judge_of_a_set_is_given(self):
        plain, edge = s1a_run.known_for("s4_3u5"), s1a_run.known_for("s4_3d6")
        for kn in (plain, edge):
            self.assertEqual(sorted(k for k in kn if k in ("census", "ram_map", "srl_map", "registers_under_s2a", "frames_of_s2_3_state_0", "cor1_in_s4_0")),
                             ["census", "cor1_in_s4_0", "frames_of_s2_3_state_0", "ram_map", "registers_under_s2a", "srl_map"])
        self.assertNotIn("frame_after_in_s2_2", plain)
        after = edge["frame_after_in_s2_2"]
        self.assertEqual((after["address"], after["words"], after["states"], after["from"]),
                         ("0x00401280", [0] * 101, 3, "evidence/s2_2_17A6_2026-11-22/run06"), "S2.2 read the frame after the column's last all zero, in three states")
        self.assertEqual(s1a_run.set_of("s4_3u6")["params"][s1a_run.P_COR1], f"{int(plain['cor1_in_s4_0'], 16):08x}", "the word for COR1 is filled in as for every run that writes")

    def test_the_dry_run_of_a_set(self):
        import subprocess
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s4_3d7", "--dry-run"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("stage s4_3d7, the word for COR1", r.stdout)
        self.assertIn("send the write block (64 write(s), 640 bytes) by YMODEM", r.stdout)
        self.assertIn("Dry run: nothing was sent.", r.stdout)


class TheFrameS22Stored(unittest.TestCase):
    """The frame after a column's last, as the stored runs of S2.2 have it — taken from the raw words."""

    def setUp(self) -> None:
        H9.prepared()

    def stored(self, **quirks) -> Path:
        """A run of S2.2 over the made-up device, the cells of one frame alone given to the twin: in the state in which
        the RAM holds ones, that frame reads otherwise than the frames beside it."""
        root = Path(scratch_dirs.mkdtemp(prefix="sms22_"))
        rec, u, out = H8.run8(0, census=CENSUS, limit=H8.LIMIT, cells=[c for c in CELLS if c[2] == 0xA04], out=root / "run00", **quirks)
        self.assertEqual(rec["verdict"], "PASS")
        return root

    def test_the_stored_runs_of_s2_2(self):
        got = J3.stored_by_s2_2(st3.S2_2, 0x00401280)
        self.assertEqual((got["address"], got["words"], got["states"], got["from"]), ("0x00401280", [0] * 101, 3, "evidence/s2_2_17A6_2026-11-22/run06"))
        with self.assertRaisesRegex(ValueError, "no stored run of S2.2 in .* read 0x00c00000"):
            J3.stored_by_s2_2(st3.S2_2, 0x00C00000)

    def test_a_made_up_run(self):
        root = self.stored()
        got = J3.stored_by_s2_2(root, 0xA80)
        self.assertEqual((got["address"], got["words"], got["states"], Path(got["from"]).name), ("0x00000a80", [0] * FRAME, 3, "run00"))
        words = s4_judge.load(root / "run00" / "result.bin")
        frames = J3.frames_at(words, 0xA04)
        self.assertEqual(len(frames), 3)
        self.assertNotEqual(frames[0], frames[1], "a frame with cells of the RAM does not read the same in the three states of S2.2")
        ones = [0xFFFFFFFF if w in (W_LOW, W_HIGH) else 0 for w in range(FRAME)]
        self.assertEqual(frames, [[0] * FRAME, ones, [0] * FRAME], "the frame of that address: its 64 cells, in the state that sets them")
        for far in (0xA03, 0xA05, 0xA06, 0xA83):
            self.assertEqual(J3.frames_at(words, far), [[0] * FRAME] * 3, f"{far:#x}: the frame beside it is another")
        self.assertEqual(J3.frames_at(words, 0xA07), [])
        with self.assertRaisesRegex(ValueError, "does not have 0x00000a04 read the same in each of its states"):
            J3.stored_by_s2_2(root, 0xA04)
        with self.assertRaisesRegex(ValueError, "no stored run of S2.2"):
            J3.stored_by_s2_2(root, 0xA07)

    def test_a_run_that_does_not_stand_is_refused(self):
        root = self.stored()
        rj = root / "run00" / "run.json"
        rec = json.loads(rj.read_text())
        rj.write_text(json.dumps(dict(rec, verdict="FAIL")))
        with self.assertRaisesRegex(ValueError, "is no passing run, or its result is not the board's"):
            J3.stored_by_s2_2(root, 0xA80)
        rj.write_text(json.dumps(rec))
        raw = bytearray((root / "run00" / "result.bin").read_bytes())
        raw[-1] ^= 1
        (root / "run00" / "result.bin").write_bytes(bytes(raw))
        with self.assertRaisesRegex(ValueError, "is no passing run, or its result is not the board's"):
            J3.stored_by_s2_2(root, 0xA80)
        listed = (root / "run00" / "list.bin").read_bytes()
        (root / "run00" / "list.bin").write_bytes(listed + b"\0")
        with self.assertRaisesRegex(ValueError, "the list of reads of a stored run of S2.2 .* is not a whole number of words"):
            J3.stored_by_s2_2(root, 0xA80)
        (root / "run00" / "list.bin").unlink()
        with self.assertRaisesRegex(ValueError, "no stored run of S2.2"):
            J3.stored_by_s2_2(root, 0xA80)
        for words in ([], [0] * 7):
            with self.assertRaisesRegex(ValueError, "fewer than eight words"):
                J3.frames_at(words, 0xA80)
        self.assertEqual(J3.frames_at([0] * 8, 0xA80), [])


class OnTheTwin(unittest.TestCase):
    """The judge of the step over runs of the twin: what a clean run is said to be, and what each fault is said to be."""

    def test_a_clean_run_of_each_kind_passes_with_every_cell_following(self):
        for kind, k in ((UP, 0), (UP, 3), (UP, 7), (DOWN, 0), (DOWN, 6)):
            with self.subTest(kind=kind, run=k):
                p, r, v = clean(kind, k)
                self.assertEqual((v["verdict"], v["problems"], r.violations, r.status), ("PASS", [], [], 1))
                self.assertEqual((len(r.words), r.n_records), (p["result_words"], p["records"]))
                run = v["run"]
                self.assertEqual((run["step"], run["kind"], run["run"], run["went_through"], run["cells_that_follow"], run["bit_5_as_said"]), ("S4.3", kind, k, True, 32, True))
                self.assertEqual((run["address"], run["word"], run["address_after"], run["the_address_after_is_in_another_column"]),
                                 (f"{FRAMES4[k // 2]:#010x}", (W_LOW, W_HIGH)[k % 2], f"{(FRAMES4 + (AFTER,))[k // 2 + 1]:#010x}", k >= 6))
                self.assertEqual(run["cells"], [c["cell"] for c in p["cells"]])
                self.assertEqual(len(v["writes"]), 64)
                self.assertTrue(all(w["whole"] and w["b_is_a"] and w["c_is_what_was_sent"] and w["bits_in_which_c_is_not_b"] == 1 for w in v["writes"]))
                zero = 0 if kind == UP else 1
                self.assertEqual([(w["bit_at_the_place_before"], w["bit_at_the_place_after"]) for w in v["writes"]], [(zero, 1 - zero), (1 - zero, zero)] * 32)
                self.assertEqual(r.written, [(FRAMES4[k // 2], 202)] * 64, "sixty-four writes of two frames, all at the one address")

    def test_the_table_of_a_run(self):
        for kind, k in ((UP, 0), (DOWN, 6)):
            p, r, v = clean(kind, k)
            zero = 0 if kind == UP else 1
            self.assertEqual(len(v["table"]), 32)
            n_reads = len(p["reads"])
            for i, (row, cell) in enumerate(zip(v["table"], p["cells"])):
                first = 6 + n_reads + 10 * i if i < 31 else 6 + n_reads + 310
                second = first + 5 if i < 31 else first + 5 + n_reads
                self.assertEqual(row, {"cell": cell["cell"], "memory": cell["cell"] // 64, "ram_address": cell["cell"] % 64,
                                       "address": f"{FRAMES4[k // 2]:#010x}/{cell['word']}/{cell['bit']}", "inverted": False, "writes": [2 * i, 2 * i + 1],
                                       "bit": {"before_the_first_write": zero, "after_the_first_write": 1 - zero, "before_the_second_write": [1 - zero, 1 - zero],
                                               "after_the_second_write": zero},
                                       "the_design_read": {"before": zero, "between": [1 - zero] * (1 if i < 31 else 3), "after": zero},
                                       "records": {"first_write": list(range(first, first + 5)), "second_write": list(range(second, second + 5))}, "follows": True})

    def test_the_design_from_its_own_side(self):
        for kind, k in ((UP, 0), (DOWN, 6)):
            p, r, v = clean(kind, k)
            pl = v["pl"]
            ram = "0" * 64 if kind == UP else "f" * 64
            last = p["cells"][-1]
            other = "".join(f"{x:x}" for x in p["states"][1]["ram"])
            self.assertEqual((pl["accesses"], pl["code"], pl["states_gone_through"], pl["writes_to_the_ram_by_user_logic"], pl["counter_readings"], pl["counter_stood"],
                              pl["bits_turned_over_by_writes"], pl["readings_of_the_ram"], "".join(pl["ram_held"])),
                             (len(p["log"]), "0x0", 3, 0 if kind == UP else 64, 140, 0, 64, 70 * 64, ram))
            self.assertEqual(pl["ram_when_the_frames_of_each_state_are_read"], [ram, other, ram])
            self.assertEqual(sum(a != b for a, b in zip(other, ram)), 1)
            self.assertEqual(int(other[last["ram_address"]], 16) ^ int(ram[last["ram_address"]], 16), 1 << last["memory"])

    def test_the_frames_of_a_clean_run(self):
        for kind, k in ((UP, 0), (DOWN, 6)):
            p, r, v = clean(kind, k)
            f = v["frames"]
            last = p["cells"][-1]
            self.assertEqual((f["states_read"], f["frames_a_state"], f["differ"], f["bits_that_differ"]), (3, sum(n for _, n in p["reads"]), [], 1))
            self.assertEqual(f["turned_over"], [{"state": 1, "frame": f"{FRAMES4[k // 2]:#010x}", "word": last["word"], "bit": last["bit"], "reads_otherwise_than_in_state_0": True}])
            held = 256 if kind == DOWN else 0
            self.assertEqual([(s["state"], s["frames_held"], s["bits_that_differ"], s["cells_the_ram_holds_set"]) for s in f["against_s2_3_s_first_state"]["states"]],
                             [(0, 7, held, held), (1, 7, held + (1 if kind == UP else -1), held + (1 if kind == UP else -1)), (2, 7, held, held)],
                             "against the frames S2.3 stored for the RAM all zero: the cells the RAM then holds set, and no other bit")
            if k >= 6:
                self.assertEqual(f["second_frame_of_a_write"], {"address": f"{AFTER:#010x}", "held_to": "made up", "readings_held": 3 * 64, "all_zero_in_s2_2": True})
            else:
                self.assertNotIn("second_frame_of_a_write", f)

    def test_bit_5_where_it_was_said_and_what_a_run_is_said_to_be_where_it_was_not(self):
        for kind, k in ((UP, 0), (DOWN, 6)):
            p, r, v = clean(kind, k)
            n = len(p["reads"])
            b = v["bit_5"]
            srl = [n_ for n_, (far, m) in enumerate(p["reads"]) if (far, m) in SRL_READS]
            own = next(n_ for n_, (far, m) in enumerate(p["reads"]) if far <= p["write"]["address"] < far + m)
            first = 6 + n
            want = ([6 + s for s in srl]
                    + [x for i in range(31) for x in (first + 10 * i + 3, first + 10 * i + 5, first + 10 * i + 6)]     # reading C of a first write, A and B of the second
                    + [first + 310 + 3]                                                                              # the last cell's first write: reading C
                    + [first + 315 + own] + [first + 315 + s for s in srl]                                             # state 1: the read that takes in the frame written, and the two
                    + [first + 315 + n, first + 315 + n + 1]                                                         # state 2: readings A and B of the last write
                    + [first + 320 + n + s for s in srl])
            self.assertEqual((b["said_to_show_after_records"], b["said_for_the_whole_run"]), (sorted(want), 103))
            self.assertEqual((b["shown_after_records"], b["cleared_after_records"], b["still_set_after_clearing"]), (sorted(want), sorted(want), []))
            self.assertEqual((b["as_said"], b["shown_where_it_was_not_said"], b["not_shown_where_it_was_said"]), (True, [], []))
        # the twin as it was before it had the board's rule: bit 5 never shows. The run passes, and is said not to be as said.
        p, r = twin(UP, 0, bit5=False)
        v = judged(UP, 0, p, r)
        self.assertEqual((v["verdict"], v["run"]["cells_that_follow"], v["bit_5"]["as_said"], v["run"]["bit_5_as_said"], v["bit_5"]["shown_after_records"]),
                         ("PASS", 32, False, False, []))
        self.assertEqual(len(v["bit_5"]["not_shown_where_it_was_said"]), 103)

    def test_bit_5_after_a_record_for_which_it_was_not_said(self):
        p, r, v = faulty(UP, 0, "wbit5@7")                # after the transfer of a write: never said
        self.assertEqual((v["verdict"], v["problems"], v["run"]["cells_that_follow"]), ("PASS", [], 32), "recorded and cleared alone; the run is not failed for it")
        write = v["writes"][6]["records"][2]
        self.assertEqual((v["bit_5"]["as_said"], v["bit_5"]["shown_where_it_was_not_said"], v["bit_5"]["not_shown_where_it_was_said"]), (False, [write], []))
        p, r, v = faulty(UP, 0, "bit5stays")                # the bit does not clear: recorded so, met again at every read after, and the run goes through
        self.assertEqual((v["verdict"], r.status, v["bit_5"]["as_said"], v["bit_5"]["not_shown_where_it_was_said"]), ("PASS", 1, False, []))
        self.assertTrue(v["bit_5"]["still_set_after_clearing"])
        self.assertGreater(len(v["bit_5"]["shown_where_it_was_not_said"]), 200)

    def test_a_write_that_is_not_taken(self):
        p, r, v = faulty(UP, 0, "wignored@9")              # the first write of the fifth cell
        self.assertEqual((v["verdict"], r.status), ("FAIL", 0xB42))
        self.assertTrue(has(v, "the run did not complete: status 0xb42 (reading C was not what was sent)"))
        self.assertEqual((len(v["writes"]), v["run"]["cells_that_follow"], v["run"]["went_through"]), (9, 4, False))
        self.assertEqual([row["follows"] for row in v["table"]], [True] * 4 + [False] * 28)
        self.assertEqual(v["table"][4]["bit"], {"before_the_first_write": 0, "after_the_first_write": 0, "before_the_second_write": [None, None], "after_the_second_write": None})
        self.assertEqual(r.written, [(0xA03, 202)] * 9, "nothing is written after the stop")

    def test_a_cell_that_does_not_follow_the_bit(self):
        for kind in st3.PARTS:
            p, r, v = faulty(kind, 0, "wdeaf@9")
            zero = 0 if kind == UP else 1
            cell = p["cells"][4]
            self.assertEqual((v["verdict"], r.status, len(r.written)), ("FAIL", 0xA0A, 9))
            self.assertTrue(has(v, "the run did not complete: status 0xa0a (a reading before the frames of a state was not what the list says)"))
            self.assertTrue(has(v, f"the RAM reads {15 * zero:#x} at address {cell['ram_address']}; by what user logic wrote and the 9 write(s) of a bit before it, it holds "
                                   f"{15 * zero ^ 1 << cell['memory']:#x} — seen from cell {cell['cell']}, the last a write turned over: the cell itself"))
            row = v["table"][4]
            self.assertEqual((row["follows"], row["bit"]["before_the_first_write"], row["bit"]["after_the_first_write"], row["the_design_read"]),
                             (False, zero, 1 - zero, {"before": zero, "between": [zero], "after": None}), "the frame has the bit changed; the design reads the old value")
            self.assertEqual(v["run"]["cells_that_follow"], 4)

    def test_something_else_of_the_design_changes_with_a_write(self):
        p, r, v = faulty(DOWN, 4, "wram@5")                 # the twin turns over memory 2 at address 9 of the RAM with the write:
        cell = p["cells"][2]                                # a cell whose place is in a frame this run's writes do not read
        self.assertEqual((v["verdict"], r.status), ("FAIL", 0xA0A))
        where = ("the cell's own address in another memory" if cell["ram_address"] == 9 else "another address of its memory" if cell["memory"] == 2
                 else "neither its address nor its memory")
        self.assertTrue(has(v, f"the RAM reads 0xb at address 9; by what user logic wrote and the 5 write(s) of a bit before it, it holds 0xf — seen from cell "
                               f"{cell['cell']}, the last a write turned over: {where}"), v["problems"])
        self.assertEqual(J3.seen_from(9, 0xB, 0xF, 64 * 2 + 9), " — seen from cell 137, the last a write turned over: the cell itself")
        self.assertEqual(J3.seen_from(9, 0xB, 0xF, 64 * 0 + 9), " — seen from cell 9, the last a write turned over: the cell's own address in another memory")
        self.assertEqual(J3.seen_from(9, 0xB, 0xF, 64 * 2 + 10), " — seen from cell 138, the last a write turned over: another address of its memory")
        self.assertEqual(J3.seen_from(9, 0xB, 0xF, 64 * 1 + 10), " — seen from cell 74, the last a write turned over: neither its address nor its memory")
        self.assertEqual(J3.seen_from(9, 0x0, 0xF, 64 * 2 + 9),
                         " — seen from cell 137, the last a write turned over: the cell itself, the cell's own address in another memory")
        self.assertEqual(J3.seen_from(9, 0xB, 0xF, None), "")
        self.assertEqual(J3.seen_from(0, 0x10, 0x0, 72), " — seen from cell 72, the last a write turned over: no bit of the four memories")
        for fault, said in (("wsrl@5", "the shift registers read"), ("wcount@5", "the design counted 65 write(s) and 0 shift(s); the log has 64 write(s) to the RAM and no shift"),
                            ("wreset@5", "it went back")):
            p, r, v = faulty(DOWN, 4, fault)
            self.assertEqual(v["verdict"], "FAIL", fault)
            self.assertTrue(has(v, said), (fault, v["problems"]))
        p, r, v = faulty(DOWN, 4, "wreset@5")
        self.assertTrue(has(v, "the design began again, or its clock is not the one it had — after 5 write(s) of a bit"))

    def test_the_frame_written_or_the_one_after_it_is_not_what_was_sent(self):
        for fault, frame in (("wother@6", "the one written"), ("wnext@6", "the one after it")):
            for k in (0, 7):
                p, r, v = faulty(UP, k, fault)
                self.assertEqual((v["verdict"], r.status, len(r.written)), ("FAIL", 0xB42, 6), (fault, k))
                self.assertEqual(v["writes"][5]["c_differs"], [{"frame": frame, "word": 3, "bit": 16}])
                self.assertEqual(v["run"]["cells_that_follow"], 2)

    def test_a_frame_the_writes_do_not_read_changes_with_a_write(self):
        p, r, v = faulty(UP, 0, "wfar@6")                  # the frame two after the one written: no reading of a write takes it in
        self.assertEqual((v["verdict"], r.status, v["run"]["cells_that_follow"], len(r.written)), ("FAIL", 1, 32, 64), "the prober does not see it; the judge does")
        self.assertEqual(v["problems"][:2], ["state 1: the frame 0x00000a05 differs from its reading in state 0 in 1 bit(s) that no write has left turned over",
                                             "state 2: the frame 0x00000a05 differs from its reading in state 0 in 1 bit(s) that no write has left turned over"])
        self.assertTrue(has(v, "state 1: 1 bit(s) differ from what S2.3 stored for the RAM all zero that are no cell this run sets — the first: 0x00000a05, word 3, bit 16"))
        self.assertEqual(v["frames"]["differ"][0], {"state": 1, "frame": "0x00000a05", "bits": 1, "listed": [{"word": 3, "bit": 16}]})
        # at the edge of the column the frame two after is the second of the column after: read in every state, and held
        p, r, v = faulty(UP, 7, "wfar@6")
        self.assertEqual((v["verdict"], r.status), ("FAIL", 1))
        self.assertEqual(v["problems"][:2], ["state 1: the frame 0x00000a81 differs from its reading in state 0 in 1 bit(s) that no write has left turned over",
                                             "state 2: the frame 0x00000a81 differs from its reading in state 0 in 1 bit(s) that no write has left turned over"])

    def test_the_second_frame_gone_astray_at_the_edge_of_a_column(self):
        """The fault writes the second frame of a write — the first frame of the column after, as read: zeros — over the
        frame one below the one written. That frame holds cells of the RAM here: among ones the design reads it, and
        the prober stops; among zeros nothing of the design changes, and it is seen only if the frame held anything."""
        p, r, v = faulty(DOWN, 7, "wstray@3")
        self.assertEqual((v["verdict"], r.status, len(r.written)), ("FAIL", 0xA0A, 3))
        self.assertTrue(has(v, "the RAM reads"))
        self.assertTrue(has(v, "the last a write turned over: "))
        p, r, v = faulty(UP, 7, "wstray@3")
        self.assertEqual((v["verdict"], v["run"]["cells_that_follow"], v["bit_5"]["as_said"]), ("PASS", 32, True),
                         "zeros over a frame that held zeros: what S4.3 does not show (section 31)")
        held = {0xA05: [0] * 5 + [0x00000100] + [0] * (FRAME - 6)}     # the same frame with a bit set that is no cell
        p, r = twin(UP, 7, "wstray@3", frames=held)
        v = judged(UP, 7, p, r, kn=known(7, frames_of_s2_3_state_0=dict(base_frames(), **{"0x00000a05": held[0xA05]})))
        self.assertEqual((v["verdict"], r.status), ("FAIL", 1))
        self.assertTrue(has(v, "state 1: the frame 0x00000a05 differs from its reading in state 0 in 1 bit(s) that no write has left turned over"))
        # and the second frame written where the device's register names it: the frame that stood there, as read — nothing to see
        p, r, v = faulty(UP, 7, "wpad@3")
        self.assertEqual((v["verdict"], v["run"]["cells_that_follow"]), ("PASS", 32), "whether the second frame is written at all is not shown")

    def test_the_frame_after_the_column_s_last_is_not_the_frame_s2_2_stored(self):
        p, r, _ = clean(UP, 7)
        other = [0] * 7 + [0x00010000] + [0] * (FRAME - 8)
        v = judged(UP, 7, p, r, kn=known(7, frame_after_in_s2_2={"address": f"{AFTER:#010x}", "words": other, "from": "made up"}))
        self.assertEqual(v["verdict"], "FAIL")
        said = [x for x in v["problems"] if "is not the frame S2.2 stored for 0x00000a80: 1 bit(s) differ" in x]
        self.assertEqual(len(said), 3 * 64, "every reading A, B and C of every write")
        self.assertTrue(said[0].startswith("write 0: the second frame of reading A (record"))
        for given in (None, {"address": "0x00000a81", "words": [0] * FRAME}, {"address": f"{AFTER:#010x}", "words": [0] * 100}, {"address": f"{AFTER:#010x}"}, "a frame"):
            v = judged(UP, 7, p, r, kn=known(7, frame_after_in_s2_2=given))
            self.assertEqual(v["verdict"], "FAIL", given)
            self.assertTrue(has(v, "the frame S2.2 stored for 0x00000a80, the address after the frame written, was not given"), given)
        # the twin with something in that frame: every write sends it back as read, and the judge holds it to what was stored
        held = {AFTER: other}
        p, r = twin(UP, 7, frames=held)
        self.assertEqual(r.status, 1)
        v = judged(UP, 7, p, r)
        self.assertEqual((v["verdict"], len([x for x in v["problems"] if "is not the frame S2.2 stored" in x])), ("FAIL", 192))
        v = judged(UP, 7, p, r, kn=known(7, frame_after_in_s2_2={"address": f"{AFTER:#010x}", "words": other, "from": "made up"}))
        self.assertEqual((v["verdict"], v["frames"]["second_frame_of_a_write"]["all_zero_in_s2_2"]), ("PASS", False))

    def test_the_second_frame_at_the_edge_in_the_reading_where_a_write_stopped(self):
        """Found by the review of the as-built tree (2026-12-06): the readings were taken by the code the prober gave
        their record, and the reading in which a write stops has one — so a second frame that changed in reading C,
        or in reading B, was not held to the frame S2.2 stored, in the very reading that showed it."""
        for fault, status, name, held in (("wnext@1", 0xB42, "C", 3), ("flip2@10", 0xB40, "B", 2)):
            p, r, v = faulty(UP, 6, fault)
            self.assertEqual((r.status, v["verdict"], v["frames"]["second_frame_of_a_write"]["readings_held"]), (status, "FAIL", held), fault)
            said = [x for x in v["problems"] if "is not the frame S2.2 stored for 0x00000a80" in x]
            self.assertEqual(len(said), 1, fault)
            self.assertTrue(said[0].startswith(f"write 0: the second frame of reading {name} (record ") and said[0].endswith(": 1 bit(s) differ"), said)
        # a reading whose own transfer was not clean is not held to it: what it delivered is not a reading of the frame.
        # Reading A of the first write, with a word in the frame before the data (the read is then not a clean one)
        # and a bit of its second frame turned over.
        a = clean(UP, 6)[2]["writes"][0]["records"][0]

        def change(words, r):
            words[frame_at(r, a, -1, 0)] = 1
            words[frame_at(r, a, 1, 5)] ^= 1
        v = tampered(UP, 6, change)
        self.assertEqual((v["verdict"], v["frames"]["second_frame_of_a_write"]["readings_held"], [x for x in v["problems"] if "is not the frame S2.2 stored" in x]),
                         ("FAIL", 0, []))
        self.assertTrue(has(v, f"record {a}: "))

        def change(words, r):                             # the same bit alone: the reading is a clean one, and is held
            words[frame_at(r, a, 1, 5)] ^= 1
        v = tampered(UP, 6, change)
        self.assertEqual([x for x in v["problems"] if "is not the frame S2.2 stored" in x],
                         [f"write 0: the second frame of reading A (record {a}) is not the frame S2.2 stored for 0x00000a80: 1 bit(s) differ"])

    def test_a_record_of_a_write_that_says_it_read_no_frame(self):
        """No prober writes one. Reading A or reading B: the judge of the step looked for a frame that was not there;
        now the stage's judge has said what the record is, and no cell follows. Reading C: the stage's judge itself
        (host/s4_judge.py, not changed here) raises — the run script stores that as a judge's error, and the chain
        halts at it (TheChain, test_a_stored_result_the_judge_cannot_read_through_halts_it)."""
        a, b, sent, c = clean(UP, 6)[2]["writes"][0]["records"][:4]

        def no_frame(record):
            def change(words, r):
                words[r.hb + record * REC + 14] = 0xF
            return change
        for record in (a, b):
            v = tampered(UP, 6, no_frame(record))
            self.assertEqual((v["verdict"], v["run"]["cells_that_follow"]), ("FAIL", 0), record)
            self.assertTrue(has(v, f"record {record}: the frame read stream is not the pinned one"), record)
        with self.assertRaises(IndexError):
            tampered(UP, 6, no_frame(c))

    def test_the_command(self):
        """`s4_3_judge.py <result.bin> up|down <run>`: here with the made-up device's sets in the place of the board's."""
        import contextlib, io
        d = Path(scratch_dirs.mkdtemp(prefix="smj43_"))
        p, r, _ = clean(UP, 1)
        (d / "result.bin").write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
        (d / "odd.bin").write_bytes(b"\0" * 9)

        def run(*argv) -> tuple[int, str]:
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                rc = J3.main(["s4_3_judge.py", *argv])
            return rc, said.getvalue()
        for argv in ((), (str(d / "result.bin"), "up"), (str(d / "result.bin"), "sideways", "1"), (str(d / "result.bin"), "up", "8"), (str(d / "result.bin"), "up", "x")):
            rc, said = run(*argv)
            self.assertEqual((rc, said), (2, J3.__doc__ + "\n"), argv)
        self.assertEqual(run(str(d / "odd.bin"), "up", "1"), (2, "the result is not a whole number of words\n"))
        rc, said = run(str(d / "none.bin"), "up", "1")
        self.assertEqual((rc, said[:28]), (2, "the result cannot be read: ["))
        real = s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words
        asked: list[str] = []
        s1a_run.known_for = lambda name: asked.append(name) or known(int(name[-1]))
        s1a_run.set_of = lambda name: asked.append(name) or name
        s1a_run.planned_words = lambda name: planned(*clean(UP if name[-2] == "u" else DOWN, int(name[-1]))[:2])
        try:
            rc, said = run(str(d / "result.bin"), "up", "1")
            self.assertEqual((rc, json.loads(said)["verdict"], json.loads(said)["run"]["run"], asked), (0, "PASS", 1, ["s4_3u1", "s4_3u1"]))
            rc, said = run(str(d / "result.bin"), "up", "3")
            self.assertEqual((rc, json.loads(said)["verdict"], json.loads(said)["run"]["run"]), (1, "FAIL", 3), "the result of run 1, judged as run 3")
        finally:
            s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words = real

    def test_other_outcomes_of_a_write(self):
        for fault, status, said in (("wstat@4", 0xB43, "STAT after the write was not STAT before the first state"), ("wtimeout@4", 0x222, ""),
                                    ("werr@4", 0x221, ""), ("wdrop@4", 0x223, "")):
            p, r, v = faulty(UP, 0, fault)
            self.assertEqual((v["verdict"], r.status, len(r.written) <= 4), ("FAIL", status, True), fault)
            self.assertTrue(has(v, f"the run did not complete: status {status:#x}" + (f" ({said})" if said else "")), (fault, v["problems"]))
            self.assertEqual(v["run"]["cells_that_follow"], 1, fault)
        p, r, v = faulty(UP, 0, "winit@4")
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "an edge of INIT is recorded in INT_STS"))
        self.assertTrue(has(v, "that was not there before the run — after 4 write(s)"))
        p, r, v = faulty(UP, 0, "flip2@40")                 # a reading delivers a second frame with a bit it does not hold
        self.assertEqual(v["verdict"], "FAIL")
        p, r, v = faulty(UP, 0, "wctl0@4")
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "CTL0 does not read the same every time"))

    def test_the_counter_and_the_registers(self):
        p, r, v = clean(UP, 0)
        self.assertEqual(sorted(v["registers"]), ["COR0", "COR1", "CTL0", "IDCODE", "STAT"])
        self.assertEqual(v["registers_held_to"], dict(H.UNDER, COR1=H.COR1))
        self.assertEqual((v["init_edges"], v["init_edges_before_the_run"]), ([], "0x0"))
        for name, other in (("CTL0", "0x00000401"), ("STAT", "0x401079fd"), ("COR0", "0xf2003fe4"), ("IDCODE", "0x23722093")):
            v = judged(UP, 0, p, r, kn=known(0, registers_under_s2a=dict(H.UNDER, **{name: other})))
            self.assertTrue(has(v, f"{name} reads {H.UNDER[name]}; under this design S3.0 read {other}"), name)
        v = judged(UP, 0, p, r, kn=known(0, registers_under_s2a=dict(H.UNDER, CTL0="0x00000401")))
        self.assertTrue(has(v, "the CTL0 word the run was given is 00000501; S3.0 read 0x00000401"))
        v = judged(UP, 0, p, r, kn=known(0, registers_under_s2a=dict(H.UNDER, IDCODE="0x13722094")))
        self.assertTrue(has(v, "the IDCODE word the run was given is 03722093; what S3.0 read, without its four highest bits, is 03722094"))
        v = judged(UP, 0, p, r, kn=known(0, cor1_in_s4_0="0xf0000001"))
        self.assertTrue(has(v, "the COR1 word the run was given is f0000000; S4.0 read 0xf0000001"))
        self.assertTrue(has(v, "COR1 reads 0xf0000000; S4.0 read 0xf0000001"))
        p2, r2 = twin(UP, 0, creg="cor1:f0000100", w23=0xF0000100)     # since BRAM.15 the image refuses a word for COR1 with RBCRC_EN: nothing is written
        v = judged(UP, 0, p2, r2, kn=known(0, cor1_in_s4_0="0xf0000100"))
        self.assertEqual((r2.status, r2.written, v["verdict"]), (0x500, [], "FAIL"))
        v = judged(UP, 0, p, r, kn=known(0, cor1_in_s4_0="0xf0000100"))   # the step's own statement, of a run that was made
        self.assertTrue(has(v, "COR1 as S4.0 read it has RBCRC_EN set: no run that writes is made under it"))
        for missing, said in (("registers_under_s2a", "what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given"),
                              ("cor1_in_s4_0", "what COR1 read in S4.0 was not given"),
                              ("frames_of_s2_3_state_0", "the frames S2.3's code run stored for its first state were not given"),
                              ("ram_map", "the design's record, the census, or what S2.3 and S2.4 stored was not given"),
                              ("srl_map", "the design's record, the census, or what S2.3 and S2.4 stored was not given")):
            v = judged(UP, 0, p, r, kn=known(0, **{missing: None}))
            self.assertEqual(v["verdict"], "FAIL", missing)
            self.assertTrue(has(v, said), missing)
        v = J3.judge_run(r.words, True, planned(p, r), UP, 0)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual((v["table"], v["run"]["cells"], v["run"]["bit_5_as_said"]), ([], [], False))


class NotTheStepsOwn(unittest.TestCase):
    """A run that went through and is not the run the step has for that place of that part."""

    def test_the_run_of_another_place_or_of_the_other_part(self):
        p, r, _ = clean(UP, 0)
        for kind, k, texts in ((UP, 1, ("the list of accesses is not the one the step has for this run of this part", "the write block is not the one the step has for this run")),
                               (DOWN, 0, ("the list of accesses is not the one the step has for this run of this part", "the run's word of what it may write",
                                          "state 0: by what user logic wrote and the bits the writes turned over, the RAM holds 0x0 at address 0 when its frames are "
                                          "read; the step's state has 0xf there (64 address(es) differ)")),
                               (UP, 6, ("the list of reads is not the one the step has for this run", "the write block is not the one the step has for this run"))):
            v = J3.judge_run(r.words, known(k), planned(p, r), kind, k)
            self.assertEqual(v["verdict"], "FAIL", (kind, k))
            for text in texts:
                self.assertTrue(has(v, text), (kind, k, text, v["problems"][:6]))
        v = J3.judge_run(r.words, known(1), planned(p, r), UP, 1)
        last0, last1 = plan(UP, 0)["cells"][-1], plan(UP, 1)["cells"][-1]
        self.assertEqual(last0["ram_address"], last1["ram_address"])
        self.assertTrue(has(v, f"state 1: by what user logic wrote and the bits the writes turned over, the RAM holds {1 << last0['memory']:#x} at address "
                               f"{last0['ram_address']} when its frames are read; the step's state has {1 << last1['memory']:#x} there (1 address(es) differ)"))
        v = J3.judge_run(r.words, known(0), planned(p, r), UP, 8)
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError: a part has 8 runs"))
        v = J3.judge_run(r.words, known(0), planned(p, r), "sideways", 0)
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError: S4.3 has no part of the kind"))

    def test_a_map_that_has_the_cells_elsewhere(self):
        p, r, _ = clean(UP, 0)
        swapped = H.as_stored([(a, k, far, w, (b + 1) % 32 if (far, w) == (0xA03, W_LOW) else b, i) for a, k, far, w, b, i in CELLS])
        v = judged(UP, 0, p, r, kn=known(0, ram_map=swapped))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the write block is not the one the step has for this run"))
        self.assertTrue(has(v, "PL access"), "by that map the writes turn over other cells than the design reads changed")
        self.assertLess(v["run"]["cells_that_follow"], 32)

    def test_a_map_with_fewer_cells_in_the_word(self):
        p, r, _ = clean(UP, 0)
        fewer = as_stored([c for c in CELLS if not (c[2] == 0xA03 and c[3] == W_LOW and c[4] >= 8)])
        v = judged(UP, 0, p, r, kn=known(0, ram_map=fewer))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the run makes 64 write(s); the step makes 16"))
        self.assertTrue(has(v, "which S2.3's map has as no cell of the RAM: a run of S4.3 turns over a cell at every write"))

    def test_a_block_wider_or_a_write_list_in_another_order(self):
        """Lists the prober takes, run on the twin, and not the step's: the judge of the stage has nothing against them."""
        p = plan(UP, 0)
        far = p["write"]["address"]
        cases = {
            "two places": st.write_block([far], [(far, W_LOW, 0xFFFFFFFF), (far, W_HIGH, 0xFFFFFFFF)], p["write_list"]),
            "another order": st.write_block([far], [(far, W_LOW, 0xFFFFFFFF)], p["write_list"][2:4] + p["write_list"][0:2] + p["write_list"][4:]),
            "two addresses": st.write_block([far, far + 1], [(far, W_LOW, 0xFFFFFFFF)], p["write_list"]),
        }
        for name, wblk in cases.items():
            r = T.Run(UP, entries=p["entries"], wblk=wblk, reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=True)
            v = J3.judge_run(r.words, known(0), list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + wblk, UP, 0)
            self.assertEqual(v["verdict"], "FAIL", name)
            self.assertTrue(has(v, "the write block is not the one the step has for this run: one address, one place with the mask of the word's cells, each cell's flip twice"), name)
            if name == "another order":
                self.assertEqual(r.status, 0xA0A, "the prober holds the design to the list: the cell the list expects changed is not the cell written")
                self.assertTrue(has(v, "write 0 is at 0x00000a03 and turns over"))
            else:
                self.assertEqual((r.status, v["run"]["cells_that_follow"]), (1, 32))

    def test_a_write_with_no_flip_among_them(self):
        p = plan(UP, 0)
        far = p["write"]["address"]
        wlist = [(far, st.FLIP_NONE)] + p["write_list"][1:]
        wblk = st.write_block([far], [(far, W_LOW, 0xFFFFFFFF)], wlist)
        r = T.Run(UP, entries=p["entries"], wblk=wblk, reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=True)
        v = J3.judge_run(r.words, known(0), list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + wblk, UP, 0)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "entry 0 of the write list turns over no bit: a run of S4.3 turns over a cell at every write"))
        self.assertFalse(v["table"][0]["follows"])


class Tampered(unittest.TestCase):
    """A clean run's words with something changed: what the step's judge says of it, whatever the stage's says besides."""

    def test_a_frame_of_a_state_differs_where_no_write_left_a_bit_turned_over(self):
        def change(words, r):
            words[frame_at(r, 6 + 5 + 320 + 5 + 1, 2, 9)] ^= 0x40        # state 2, the read of 0xa03..0xa05: its third frame
        v = tampered(UP, 0, change)
        self.assertEqual(v["problems"][:1], ["state 2: the frame 0x00000a05 differs from its reading in state 0 in 1 bit(s) that no write has left turned over"])
        self.assertTrue(has(v, "state 2: 1 bit(s) differ from what S2.3 stored for the RAM all zero that are no cell this run sets — the first: 0x00000a05, word 9, bit 6"))

    def test_the_bit_turned_over_reads_in_state_1_as_it_did_in_state_0(self):
        p, r, _ = clean(UP, 0)
        last = p["cells"][-1]

        def change(words, r):
            words[frame_at(r, 6 + 5 + 315 + 1, 0, last["word"])] ^= 1 << last["bit"]
        v = tampered(UP, 0, change)
        self.assertTrue(has(v, f"state 1: the bit turned over (0x00000a03, word {last['word']}, bit {last['bit']}) reads as it did in state 0"))
        self.assertTrue(has(v, f"state 1: 1 cell(s) of the RAM read as S2.3 stored them for the RAM all zero, and this run sets them — the first: cell {last['cell']}"))
        self.assertEqual(v["frames"]["turned_over"][0]["reads_otherwise_than_in_state_0"], False)

    def test_reading_a_of_a_write_is_not_the_frame_as_state_0_read_it(self):
        def change(words, r):                                             # the frame after the one written, in readings A, B and C and in what was sent alike
            for record in (11, 12, 14):
                words[frame_at(r, record, 1, 50)] ^= 0x8
            words[r.hb + 13 * REC + DATA + 23 + FRAME + 50] ^= 0x8
        v = tampered(UP, 0, change)
        self.assertEqual(v["problems"], ["write 0: reading A of 0x00000a04 is not the frame as state 0 read it"])
        self.assertEqual(v["run"]["cells_that_follow"], 32)

        def later(words, r):                                              # the same at a second write: the bit the first left turned over is in the frame written
            for record in (16, 17, 19):
                words[frame_at(r, record, 1, 50)] ^= 0x8
            words[r.hb + 18 * REC + DATA + 23 + FRAME + 50] ^= 0x8
        v = tampered(UP, 0, later)
        self.assertEqual(v["problems"], ["write 1: reading A of 0x00000a04 is not the frame as state 0 read it, with the bit(s) the writes before it left turned over"])

    def test_the_bit_at_the_place_before_a_write(self):
        p, r, _ = clean(UP, 0)
        cell = p["cells"][0]

        def change(words, r):                                             # the cell's bit set in state 0 and in everything the first write read and sent
            for record in (7, 11, 12, 14):
                words[frame_at(r, record, 0, cell["word"])] ^= 1 << cell["bit"]
            words[r.hb + 13 * REC + DATA + 23 + cell["word"]] ^= 1 << cell["bit"]
        v = tampered(UP, 0, change)
        self.assertTrue(has(v, "write 0: the bit at the place reads 1 before it; by the part's state, the writes before it and S2.3's map it is 0"))
        self.assertFalse(v["table"][0]["follows"])
        self.assertTrue(has(v, "31 of the run's 32 cells follow; the first that does not is cell 0 (0x00000a03/17/0)"))

    def test_the_bit_at_the_place_before_a_cell_s_second_write(self):
        p, r, _ = clean(UP, 0)
        cell = p["cells"][0]

        def change(words, r):                                             # the cell's bit clear in everything its second write read, and in what it sent set
            for record in (16, 17, 19):
                words[frame_at(r, record, 0, cell["word"])] ^= 1 << cell["bit"]
            words[r.hb + 18 * REC + DATA + 23 + cell["word"]] ^= 1 << cell["bit"]
        v = tampered(UP, 0, change)
        self.assertTrue(has(v, "write 1: the bit at the place reads 0 before it; by the part's state, the writes before it and S2.3's map it is 1"))
        self.assertEqual([row["follows"] for row in v["table"]], [False] + [True] * 31)
        self.assertEqual(v["table"][0]["bit"], {"before_the_first_write": 0, "after_the_first_write": 1, "before_the_second_write": [0, 0], "after_the_second_write": 1})

    def test_reading_c_differs_from_reading_b_in_more_than_the_bit(self):
        def change(words, r):                                             # another bit of the frame written, in reading C
            words[frame_at(r, 14, 0, 70)] ^= 0x2
        v = tampered(UP, 0, change)
        self.assertTrue(has(v, "write 0: reading C differs from reading B in 2 bit(s) of the two frames; it is to differ in the one bit turned over (word 17, bit 0) and in no other"))
        self.assertTrue(has(v, "record 14: code 0x0; by its raw words and the records before it, it is 0x42 (reading C was not what was sent)"))
        self.assertEqual((v["table"][0]["follows"], v["writes"][0]["bits_in_which_c_is_not_b"]), (False, 2))

        def other(words, r):                                              # and a bit of the frame after it
            words[frame_at(r, 14, 1, 3)] ^= 0x400
        v = tampered(UP, 0, other)
        self.assertTrue(has(v, "write 0: reading C differs from reading B in 2 bit(s) of the two frames"))
        self.assertFalse(v["table"][0]["follows"])

        def second(words, r):                                             # and the same at the cell's second write
            words[frame_at(r, 19, 0, 70)] ^= 0x2
        v = tampered(UP, 0, second)
        self.assertTrue(has(v, "write 1: reading C differs from reading B in 2 bit(s) of the two frames; it is to differ in the one bit turned over (word 17, bit 0) and in no other"))
        self.assertEqual((v["table"][0]["follows"], v["writes"][1]["bits_in_which_c_is_not_b"]), (False, 2))

    def test_what_the_design_read_and_the_log(self):
        p, r, _ = clean(DOWN, 0)
        reg = st9.registers(DESIGN)
        log = r.pl_log()
        cell = p["cells"][3]

        def at(n_reading: int, address: int) -> int:
            """Where in the result the value of the reading of `address` in set `n_reading` of the readings lies: three
            sets before the first write, then one after each write."""
            seen = -1
            for i, (addr, write, value) in enumerate(log):
                if addr == reg["RAM_DATA"] and not write:
                    seen += 1
                    if seen == n_reading * 64 + address:
                        return 64 + 16 + 2 * i + 1
            raise AssertionError

        def between(words, r):                                            # the cell reads the old value between its two writes
            words[at(3 + 2 * 3, cell["ram_address"])] ^= 1 << cell["memory"]
        v = tampered(DOWN, 0, between)
        self.assertTrue(has(v, f"the RAM reads 0xf at address {cell['ram_address']}; by what user logic wrote and the 7 write(s) of a bit before it, it holds "
                               f"{0xF ^ 1 << cell['memory']:#x} — seen from cell {cell['cell']}, the last a write turned over: the cell itself"))
        self.assertEqual((v["table"][3]["follows"], v["table"][3]["the_design_read"]["between"], v["table"][2]["follows"]), (False, [1], True))

        def after(words, r):                                              # and the changed value still after its second
            words[at(3 + 2 * 3 + 1, cell["ram_address"])] ^= 1 << cell["memory"]
        v = tampered(DOWN, 0, after)
        self.assertEqual((v["table"][3]["follows"], v["table"][3]["the_design_read"]["after"], v["table"][4]["follows"], v["table"][4]["the_design_read"]["before"]),
                         (False, 0, False, 1), "and no cell after it follows: the run had to end at that reading, and what it did after it is not counted")
        self.assertEqual([row["follows"] for row in v["table"]], [True] * 3 + [False] * 29)

        def counter(words, r):
            i = [i for i, (addr, write, value) in enumerate(log) if addr == reg["COUNT"]][5]
            words[64 + 16 + 2 * i + 1] = log[[i for i, (addr, write, value) in enumerate(log) if addr == reg["COUNT"]][4]][2]
        v = tampered(DOWN, 0, counter)
        self.assertTrue(has(v, "twice running: the design's clock did not go on"))

        def user_logic(words, r):                                         # a write to the RAM by user logic where the list has a reading, after a write of a bit
            i = [i for i, (addr, write, value) in enumerate(log) if addr == reg["RAM_DATA"] and not write][3 * 64]
            words[64 + 16 + 2 * i] |= 1
        v = tampered(DOWN, 0, user_logic)
        self.assertTrue(has(v, "user logic writes the RAM after a write of a bit: a run of S4.3 sets the RAM before anything is read, or not at all"))

        def elsewhere(words, r):                                          # a reading of the counter at an address no register of the design has
            i = [i for i, (addr, write, value) in enumerate(log) if addr == reg["COUNT"]][7]
            words[64 + 16 + 2 * i] = (words[64 + 16 + 2 * i] & 3) | (reg["COUNT"] + 0x40)
        v = tampered(DOWN, 0, elsewhere)
        self.assertTrue(has(v, f"a read of {reg['COUNT'] + 0x40:#010x}, which no run of this step makes"))

    def test_a_list_that_expects_otherwise_and_a_design_that_reads_so(self):
        """What the design read of a cell is held by the table itself, and not by the list's expecting it alone: a run
        whose list expects another value at one reading, and whose log has it, goes through — it is not the step's run,
        and the cell does not follow."""
        p, r, _ = clean(UP, 0)
        reg = st9.registers(DESIGN)
        log = r.pl_log()
        cell = p["cells"][3]
        acc0 = 32 + len(p["reads"])

        def both(n_reading: int) -> dict:
            words, plan_words = list(r.words), planned(p, r)
            at = [i for i, (addr, write, value) in enumerate(log) if addr == reg["RAM_DATA"] and not write][n_reading * 64 + cell["ram_address"]]
            entry = [j for j, (k_, a, v_) in enumerate(p["entries"]) if k_ == st.A_EXPECT and a == reg["RAM_DATA"]][n_reading * 64 + cell["ram_address"]]
            words[64 + 16 + 2 * at + 1] ^= 1 << cell["memory"]
            plan_words[acc0 + 2 * entry + 1] ^= 1 << cell["memory"]
            return judged(UP, 0, p, r, words=words, plan_words=plan_words)

        for name, n_reading, read in (("before", 3 + 2 * 2 + 1, {"before": 1, "between": [1], "after": 0}), ("between", 3 + 2 * 3, {"before": 0, "between": [0], "after": 0}),
                                      ("after", 3 + 2 * 3 + 1, {"before": 0, "between": [1], "after": 1})):
            v = both(n_reading)
            self.assertEqual((v["verdict"], v["header"]["status"]), ("FAIL", "0x1"), name)
            self.assertTrue(has(v, "the list of accesses is not the one the step has for this run of this part"), name)
            self.assertTrue(has(v, f"the RAM reads {read[name] if name != 'between' else 0:#x} at address {cell['ram_address']}"), (name, v["problems"][:4]))
            self.assertEqual(([row["follows"] for row in v["table"]], v["table"][3]["the_design_read"]), ([True] * 3 + [False] + [True] * 28, read), name)
            self.assertTrue(has(v, f"31 of the run's 32 cells follow; the first that does not is cell {cell['cell']}"), name)

    def test_bit_5_shown_and_cleared_after_a_record_for_which_it_was_not_said(self):
        def change(words, r):                                             # the first read of the list in state 0: the status after it with bit 5, and the clearing
            at = r.hb + 6 * REC
            words[at + 10] = words[at + FARBLK + 7]
            words[at + FARBLK + 7] |= 0x20
        v = tampered(UP, 0, change)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        self.assertEqual((v["bit_5"]["as_said"], v["bit_5"]["shown_where_it_was_not_said"], v["run"]["bit_5_as_said"]), (False, [6], False))

        def not_shown(words, r):                                          # and a read of the shift registers' column after which it does not show
            at = r.hb + 9 * REC
            words[at + FARBLK + 7] &= ~0x20
            words[at + 10] = 0xFFFFFFFF
        v = tampered(UP, 0, not_shown)
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"], v["bit_5"]["not_shown_where_it_was_said"]), ("PASS", False, [9]))

    def test_a_header_that_says_the_run_stopped(self):
        def change(words, r):
            words[2] = 0xB42
        v = tampered(UP, 0, change)
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["run"]["cells_that_follow"]), ("FAIL", False, 32))
        self.assertTrue(has(v, "the run did not complete: status 0xb42 (reading C was not what was sent)"))
        self.assertFalse(has(v, "cells follow"), "said of a run that went through only: a run that stopped has cells its writes did not come to")

    def test_a_write_is_counted_from_the_first_access_to_the_design_after_it(self):
        """As in S4.2 (section 28): a bit is turned over, in the judge's own RAM, before the first access the log has
        after the write — in these runs it sets the RAM's address — and not one access later. No run of the prober
        ends its log there; the log is said to be shorter than the run made it."""
        for kind in st3.PARTS:
            p, r, _ = clean(kind, 0)
            e = p["entries"]
            the_writes = [i for i, (k, a, x) in enumerate(e) if s4_judge.is_write_mark(k, x)]
            self.assertEqual(len(the_writes), 64)
            for nth in (0, 1, 62, 63):
                before = sum(1 for k, a, x in e[:the_writes[nth]] if k != st.A_MARK)      # the prober's own access is one more
                for after, counted in ((0, nth), (1, nth + 1), (2, nth + 1)):
                    words = list(r.words)
                    words[64 + 1] = before + 1 + after
                    v = judged(kind, 0, p, r, words=words)
                    self.assertEqual((v["pl"]["accesses"], v["pl"]["bits_turned_over_by_writes"]), (before + 1 + after, counted), (kind, nth, after))

    def test_frames_of_a_state_that_the_log_does_not_come_to(self):
        p, r, _ = clean(UP, 0)
        e = p["entries"]
        frames = [i for i, (k, a, x) in enumerate(e) if k == st.A_MARK and x == st.MARK_FRAMES]
        self.assertEqual(len(frames), 3)
        words = list(r.words)
        words[64 + 1] = sum(1 for k, a, x in e[:frames[1]] if k != st.A_MARK) - 3      # three accesses short of the frames of the second state
        v = judged(UP, 0, p, r, words=words)
        self.assertEqual(v["verdict"], "FAIL")
        for state in (1, 2):
            self.assertTrue(has(v, f"state {state}: frames of it were read, and the log of the accesses does not come to where the schedule reads them"), state)
        self.assertFalse(has(v, "state 0: frames of it were read"))

    def test_bit_5_where_it_was_said_and_not_cleared_as_it_is_to_be(self):
        def stays(words, r):                                              # a read of the shift registers' column: the bit shows, and still after the clearing
            words[r.hb + 9 * REC + 10] |= 0x20
        v = tampered(UP, 0, stays)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        b = v["bit_5"]
        self.assertEqual((b["as_said"], b["still_set_after_clearing"], b["shown_where_it_was_not_said"], b["not_shown_where_it_was_said"],
                          b["shown_after_records"] == b["said_to_show_after_records"]), (False, [9], [], [], True))

        def uncleared(words, r):                                          # and nothing recorded of its clearing
            words[r.hb + 9 * REC + 10] = 0xFFFFFFFF
        v = tampered(UP, 0, uncleared)
        self.assertEqual(v["verdict"], "FAIL")
        b = v["bit_5"]
        self.assertEqual((b["as_said"], b["still_set_after_clearing"], b["shown_after_records"] == b["said_to_show_after_records"],
                          9 in b["cleared_after_records"]), (False, [], True, False))

    def test_an_edge_of_init_before_the_run(self):
        def change(words, r):
            words[10] |= 0x2
        v = tampered(UP, 0, change)
        self.assertTrue(has(v, "already records an edge of INIT (bits 0x2)"))


class TheTable(unittest.TestCase):
    """The tables of a part's runs closed into one, and the document."""

    def runs(self, kind: str = UP) -> list[dict]:
        def make():
            out = []
            for k in range(RUNS):
                p, r, v = clean(kind, k)
                out.append({"dir": f"run{k:02d}", "run": k, "table": json.loads(json.dumps(v["table"])), "result_sha256": f"{k:064x}",
                            "address": v["run"]["address"], "word": v["run"]["word"]})
            return out
        return copy.deepcopy(once(("tables", kind), make))

    def test_eight_runs_are_the_part(self):
        for kind in st3.PARTS:
            runs = self.runs(kind)
            closing = s4_3_table.close(runs, RAM_MAP)
            self.assertEqual((closing["problems"], closing["cells"], closing["in_a_table"], closing["follow"]), ([], 256, 256, 256))
            self.assertTrue(closing["outcome"].startswith("1: every cell of S2.3's map"))
            doc = s4_3_table.write_map(DESIGN, kind, runs, RAM_MAP, closing, "a made-up map")
            jsonschema.Draft202012Validator(SCHEMA).validate(json.loads(json.dumps(doc)))
            zero = 0 if kind == UP else 1
            self.assertEqual((doc["schema"], doc["part"], doc["design"], doc["cells"], doc["counts"], doc["held_to"]),
                             ("write_map", kind, DESIGN["name"], 256, {"follows": 256, "does_not_follow": 0}, "a made-up map"))
            self.assertEqual(doc["the_ram_before"], {UP: "as the bitstream loaded it: every cell zero, and no write by user logic in the run",
                                                     DOWN: "every cell set to one through the design before anything was read"}[kind])
            self.assertEqual([e["cell"] for e in doc["entries"]], list(range(256)))
            by_cell = {64 * k + a: (far, w, b) for a, k, far, w, b, _ in CELLS}
            for e in doc["entries"]:
                far, w, b = by_cell[e["cell"]]
                self.assertEqual((e["address"], e["memory"], e["ram_address"], e["state"], e["in_the_map_of_s2_3"]),
                                 (f"{far:#010x}/{w}/{b}", e["cell"] // 64, e["cell"] % 64, "follows", {"address": f"{far:#010x}/{w}/{b}", "confidence": None}))
                self.assertEqual((e["bit"]["before_the_first_write"], e["bit"]["after_the_first_write"], e["bit"]["after_the_second_write"]), (zero, 1 - zero, zero))
                self.assertEqual((e["the_design_read"]["before"], set(e["the_design_read"]["between"]), e["the_design_read"]["after"]), (zero, {1 - zero}, zero))
                self.assertEqual(e["evidence"]["run"], f"run{2 * FRAMES4.index(far) + (w == W_HIGH):02d}")
            self.assertEqual([(r["dir"], r["run"], r["address"], r["word"], r["cells"]) for r in doc["runs"]],
                             [(f"run{k:02d}", k, f"{FRAMES4[k // 2]:#010x}", (W_LOW, W_HIGH)[k % 2], 32) for k in range(8)])

    def test_runs_that_are_not_the_part(self):
        runs = self.runs()
        closing = s4_3_table.close(runs[:7], RAM_MAP)
        self.assertEqual((closing["problems"], len(closing["cells_of_the_map_in_no_table"]), closing["follow"]), (["32 cell(s) of S2.3's map are in no run's table"], 32, 224))
        closing = s4_3_table.close(runs + runs[:1], RAM_MAP)
        self.assertEqual((closing["problems"], len(closing["cells_in_two_tables"])), (["32 cell(s) are in the tables of two runs"], 32))
        some = {"entries": RAM_MAP["entries"][:200]}
        closing = s4_3_table.close(runs, some)
        self.assertEqual(closing["problems"], ["56 cell(s) in a run's table are not in S2.3's map"])
        for field, value in (("address", "0x00000a03/17/31"), ("memory", 3), ("ram_address", 63), ("inverted", True)):
            runs = self.runs()
            runs[0]["table"][0][field] = value
            closing = s4_3_table.close(runs, RAM_MAP)
            self.assertEqual((closing["problems"], closing["cells_not_at_the_place_the_map_has"]), (["1 cell(s) are not at the place, or not the cell, S2.3's map has for them"], [0]), field)
        runs = self.runs()
        runs[2]["table"][5]["follows"] = False
        closing = s4_3_table.close(runs, RAM_MAP)
        self.assertEqual((closing["problems"], closing["cells_that_do_not_follow"], closing["follow"]), (["1 cell(s) do not follow"], [runs[2]["table"][5]["cell"]], 255))
        self.assertTrue(closing["outcome"].startswith("not the part: 1 cell(s) do not follow"))
        doc = s4_3_table.write_map(DESIGN, UP, runs, RAM_MAP, closing, "a made-up map")
        self.assertEqual(doc["counts"], {"follows": 255, "does_not_follow": 1})
        twice = {"entries": RAM_MAP["entries"] + RAM_MAP["entries"][:1]}
        self.assertIn("S2.3's map has a cell twice", s4_3_table.close(self.runs(), twice)["problems"])

    def test_what_the_schema_refuses(self):
        runs = self.runs()
        doc = json.loads(json.dumps(s4_3_table.write_map(DESIGN, UP, runs, RAM_MAP, s4_3_table.close(runs, RAM_MAP), "a made-up map")))
        ok = jsonschema.Draft202012Validator(SCHEMA)
        self.assertTrue(ok.is_valid(doc))
        for change in (lambda d: d.update(label="graded"), lambda d: d.update(part="sideways"), lambda d: d.update(schema="ram_map"), lambda d: d.pop("not_said"),
                       lambda d: d["entries"][0].update(state="confirmed"), lambda d: d["entries"][0].update(init_index=0), lambda d: d["entries"][0]["bit"].update(before_the_first_write=2),
                       lambda d: d["entries"][0].update(address="0xa03/17/0"), lambda d: d["entries"][0]["evidence"].update(writes=[0]), lambda d: d["runs"][0].update(result_sha256="00"),
                       lambda d: d["entries"][0]["the_design_read"].update(between=[2]), lambda d: d["counts"].pop("follows"), lambda d: d.update(lut_init=[]),
                       lambda d: d.update(runs=[]), lambda d: d.update(entries=[])):
            bad = copy.deepcopy(doc)
            change(bad)
            self.assertFalse(ok.is_valid(bad))


def the_set(kind: str, k: int) -> tuple[dict, dict]:
    """The set of a run as the build writes it, with the lists of the made-up device in the place of the board's and
    the word for COR1 as the run script fills it in. (The sets are there: every test that comes here has made them
    ready in its setUp.)"""
    name, p = st3.set_name(kind, k), plan(kind, k)
    exp = s1a_run.with_cor1(name, json.loads(s1a_run.STAGES[name]["expected"].read_text()), {"cor1_in_s4_0": H.COR1})
    par = list(exp["params"])
    for i, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
        par[i] = f"{v:08x}"
    return p, dict(exp, params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])], acc=[f"{w:08x}" for w in p["acc"]],
                   wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                   console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])


def run43(kind: str, k: int, fault: str = "", out: Path | None = None, bit5: bool = True, creg: str = "", **quirks):
    """Run k of a part through the run script, on the pretend board, over the made-up device."""
    name = st3.set_name(kind, k)
    p, exp = the_set(kind, k)
    out = Path(scratch_dirs.mkdtemp(prefix="smout43_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    (out / "wblk.bin").write_bytes(s1a_run.wblk_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"), wblk_file=str(out / "wblk.bin"))
    srl = Path(scratch_dirs.mkdtemp(prefix="smsrl43_")) / "srlmap.txt"
    srl.write_text("".join("%d %d %x %d %d %d\n" % c for c in H.srl_cells()))
    pl = s1a_run.pl_file(exp).read_bytes()
    env = {"SM_SRLMAP": str(srl)}
    if bit5:
        env["SM_BIT5"] = "rule"
    if creg:
        env["SM_CREG"] = creg
    u = H.Board10(fault, far_rule="skip", card_has_s2a=True, cells=CELLS, env=env, **H8.device(CENSUS, p["reads"]), **quirks)
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(k), len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", f"s430000{k}.bin", name)
    return rec, u, out


def good_run(kind: str, k: int) -> Path:
    """A stored run of the pretend board that went through, made once and copied by whoever needs it."""
    def make():
        rec, u, out = run43(kind, k)
        assert (rec["verdict"], rec["problems"]) == ("PASS", []), rec["problems"]
        return out
    return once(("stored", kind, k), make)


class ThroughTheRunScript(unittest.TestCase):
    """The rehearsal: a run made, stored and judged as a board's would be."""

    def setUp(self) -> None:
        H9.prepared()

    def test_a_run_of_each_part_and_one_at_the_edge_pass_and_are_stored_whole(self):
        for kind, k in ((UP, 0), (DOWN, 1), (UP, 6)):
            with self.subTest(kind=kind, run=k):
                out = good_run(kind, k)
                rec = json.loads((out / "run.json").read_text())
                name = st3.set_name(kind, k)
                self.assertEqual((rec["verdict"], rec["problems"], rec.get("stop"), rec["stage"], rec["result_layout"]), ("PASS", [], None, name, name))
                self.assertEqual(rec["cor1"], {"word": "f0000000", "from": "evidence/s4_0_17A6/run/verdict.json"})
                p = plan(kind, k)
                self.assertEqual(rec["result_words"], p["result_words"])
                self.assertEqual(sorted(f.name for f in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json", "wblk.bin"])
                v = json.loads((out / "verdict.json").read_text())
                self.assertEqual((v["verdict"], v["run"]["run"], v["run"]["kind"], v["run"]["cells_that_follow"], v["run"]["bit_5_as_said"]), ("PASS", k, kind, 32, True))
                cmds = [s["cmd"] for s in rec["steps"]]
                self.assertIn(f"loady {s1a_run.WBLK_ADDR:08x}", cmds)
                self.assertLess(cmds.index(f"crc32 {s1a_run.WBLK_ADDR:08x} 280"), cmds.index(f"go {s1a_run.IMG_ADDR:08x}"), "the block is held in RAM before the start")

    def test_a_run_that_stops_is_stored_and_failed(self):
        rec, u, out = run43(UP, 0, fault="wdeaf@9")
        self.assertEqual((rec["verdict"], rec["judge"]), ("FAIL", "FAIL"))
        v = json.loads((out / "verdict.json").read_text())
        self.assertEqual((v["run"]["cells_that_follow"], v["header"]["status"]), (4, "0xa0a"))
        self.assertEqual(rec["console"][1][:28], "SM10 end status=00000a0a rec")


class TheChain(unittest.TestCase):
    """A part as a chain over the made-up device."""

    def setUp(self) -> None:
        H9.prepared()
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain43_")) / "chain"
        self.calls: list[int] = []
        self.parts: dict = {}

    def part(self, kind: str = UP) -> tuple[list[dict], list[dict]]:
        if kind not in self.parts:
            self.parts[kind] = ([the_set(kind, k)[1] for k in range(RUNS)], [known(k) for k in range(RUNS)])
        return self.parts[kind]

    def runner(self, kind: str = UP, faults: dict | None = None, **more):
        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            if k in (faults or {}) or more:
                run43(kind, k, fault=(faults or {}).get(k, ""), out=out, **more)
            else:
                shutil.copytree(good_run(kind, k), out)
        return run

    def drive(self, kind: str = UP, **kw) -> dict:
        kw.setdefault("committed", lambda path: "")     # the directories here are in no repository: said to be committed, unless a test asks
        return s4_3_chain.drive(self.root, kind, *self.part(kind), kw.pop("runner", self.runner(kind)), **kw)

    def assess(self, kind: str = UP) -> dict:
        return s4_3_chain.assess(self.root, kind, *self.part(kind))

    def test_run_0_alone_then_to_the_edge_then_the_part(self):
        said: list[str] = []
        a = self.drive(committed=lambda path: "run00 has files that are not in the last commit as they stand: ['run.json']", say=said.append)
        self.assertEqual((a["state"], self.calls, a.get("blocked")), ("go on", [0], None))
        self.assertEqual(a["held"], "no further run before run 0 is committed as it stands: run00 has files that are not in the last commit as they stand: ['run.json']")
        self.assertEqual(said, ["run00: s4_3u0, 0x00000a03 word 17, 64 write(s), 32 of 32 cells follow, bit 5 as said — go on"])
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["held"], a["held"])
        self.assertEqual((self.root / "prober.bin").read_bytes(), s1a_run.IMAGE.read_bytes(), "the image the runs are made with is kept with them")
        asked: list[Path] = []
        a = self.drive(committed=lambda path: asked.append(path) or "")
        self.assertEqual((a["state"], self.calls, a["next_run"], a.get("blocked")), ("go on", [0, 1, 2, 3, 4, 5], 6, None))
        self.assertEqual({p.name for p in asked}, {"run00"})
        self.assertIn("run 6 writes the last frame of its column", a["held"])
        self.assertIn("was not told to make it (--edge): that is the owner's word", a["held"])
        self.assertEqual(a["runs_at_the_edge_of_a_column"], [6, 7])
        self.assertFalse((self.root / "write_map.json").exists())
        a = self.drive(edge=True, max_new=1)
        self.assertEqual((a["state"], self.calls, a["next_run"]), ("go on", [0, 1, 2, 3, 4, 5, 6], 7))
        a = self.drive(edge=True, map_name="a made-up map")
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", list(range(8)), ["go on"] * 7 + ["complete"]))
        self.assertEqual((a["closing"]["problems"], a["closing"]["follow"], a["closing"]["cells"]), ([], 256, 256))
        doc = json.loads((self.root / "write_map.json").read_text())
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        self.assertEqual((doc["part"], doc["counts"], doc["held_to"], len(doc["entries"])), (UP, {"follows": 256, "does_not_follow": 0}, "a made-up map", 256))
        self.assertEqual([r["result_sha256"] for r in doc["runs"]], [r["result_sha256"] for r in a["runs"]])
        stored = json.loads((self.root / "chain.json").read_text())
        self.assertEqual((stored["state"], stored["write_map_file"], "_closing" in stored, "_table" in stored["runs"][0]), ("complete", "there", False, False))
        self.assertEqual(self.assess()["state"], "complete")
        a = self.drive(edge=True)
        self.assertEqual((a["state"], self.calls), ("complete", list(range(8))), "a complete chain makes no run")
        # a run that no longer stands: the chain is not complete, and the description is taken away
        said = []
        (self.root / "run03" / "verdict.json").write_text("{}\n")
        a = self.drive(edge=True, say=said.append)
        self.assertEqual((a["state"], (self.root / "write_map.json").exists()), ("halted", False))
        self.assertIn("write_map.json taken away: the chain is not complete as it is stored now", said)
        self.assertEqual(a["why"][0], "run03: the verdict stored beside the result is not what the judge says of the stored result")
        self.assertIn("the run directories after it were not looked at: ['run04', 'run05', 'run06', 'run07']", a["why"][1])

    def test_a_run_that_does_not_pass_halts_it_and_nothing_is_run_again(self):
        a = self.drive(runner=self.runner(faults={2: "wdeaf@9"}))
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", [0, 1, 2], ["go on", "go on", "halt"]))
        self.assertIn("run02: the run script's verdict is FAIL", a["why"][0])
        self.assertTrue(any("run02: the judge says FAIL" in w for w in a["why"]))
        self.assertIn("the board is switched off and on by hand", a["after_a_halt"])
        self.assertEqual((a["runs"][2]["cells"], a["runs"][2]["cells_that_follow"]), (32, 4))
        a = self.drive()
        self.assertEqual((a["state"], self.calls), ("halted", [0, 1, 2]), "nothing is run again")

    def test_a_passing_run_in_which_bit_5_is_not_as_said_halts_it(self):
        a = self.drive(runner=self.runner(faults={1: "wbit5@7"}))
        self.assertEqual((a["state"], self.calls, a["runs"][1]["judge"]), ("halted", [0, 1], "PASS"))
        self.assertEqual(len(a["why"]), 1)
        self.assertIn("run01: A PASSING RUN, and bit 5 of the status did not show after exactly the records it was said to: it showed after 104 and was said for 103", a["why"][0])
        self.assertIn("going on is the owner's to say", a["why"][0])
        self.assertEqual((a["runs"][1]["bit_5"]["as_said"], len(a["runs"][1]["bit_5"]["shown_where_it_was_not_said"]), a["runs"][1]["cells_that_follow"]), (False, 1, 32))
        # the twin with no model of the bit: the first run passes and is halted at
        root, self.root = self.root, self.root.parent / "other"
        self.calls = []
        a = self.drive(runner=self.runner(bit5=False))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"], a["runs"][0]["bit_5"]["shown_after"], a["runs"][0]["bit_5"]["said_after"]),
                         ("halted", [0], "PASS", 0, 103))

    def test_what_keeps_a_run_from_being_started(self):
        a = self.drive(part_1=lambda: "part 2 is made when part 1 is complete; the chain stored in part1 is: go on")
        self.assertEqual((a["state"], self.calls, a["blocked"], a["held"]),
                         ("go on", [], True, "nothing was sent: part 2 is made when part 1 is complete; the chain stored in part1 is: go on"))
        a = self.drive(refuses=lambda k, out: f"the run script refuses the run (REFUSED: no run {k})")
        self.assertEqual((self.calls, a["blocked"], a["held"]), ([], True, "nothing was sent: the run script refuses the run (REFUSED: no run 0)"))

        def cannot(k, out):
            raise RuntimeError("before run00: reset did not give the usual fresh prompt; nothing was run")
        a = self.drive(runner=cannot)
        self.assertEqual((a["state"], a["blocked"], a["held"], (self.root / "run00").exists()),
                         ("go on", True, "before run00: reset did not give the usual fresh prompt; nothing was run", False))
        (self.root / "prober.bin").write_bytes(b"another image")
        a = self.drive()
        self.assertEqual((a["state"], self.calls), ("halted", []))
        self.assertEqual(a["why"], ["the image kept with the runs is not the image the set declares"])
        # sets that declare the image kept with the runs, which is not the build's: the run script would load the build's
        import hashlib
        sets, knowns = self.part()
        other = [dict(s, image_sha256=hashlib.sha256(b"another image").hexdigest(), image_bytes=13, image_crc32=s4_3_chain.crc(b"another image")) for s in sets]
        a = s4_3_chain.drive(self.root, UP, other, knowns, self.runner(), committed=lambda path: "")
        self.assertEqual((a["state"], self.calls, a["blocked"], a["held"]),
                         ("go on", [], True, "nothing was sent: the image of the build, which the run script would load, is not the image the set declares"))

    def test_part_2_waits_for_part_1(self):
        self.assertEqual(s4_3_chain.part_1_stands(None), "part 2 is made when part 1 is complete, and it was not said where part 1 is stored (--part-1)")
        nothing = self.root.parent / "part1"
        self.assertEqual(s4_3_chain.part_1_stands(nothing), f"part 2 is made when part 1 is complete; the chain stored in {nothing} is: go on")
        real, asked = s4_3_chain.assess, []
        s4_3_chain.assess = lambda root, kind, sets, knowns: asked.append((root, kind, len(sets), len(knowns))) or {"state": "complete"}
        try:
            self.assertEqual(s4_3_chain.part_1_stands(nothing), "")
        finally:
            s4_3_chain.assess = real
        self.assertEqual(asked, [(nothing, UP, 8, 8)], "the chain of part 1, with its own sets")

    def test_the_run_script_s_own_refusal_is_asked_for(self):
        self.assertEqual(s4_3_chain.refusal(UP, 0, self.root / "run00"), "")
        self.assertEqual(s4_3_chain.refusal(DOWN, 7, self.root / "run07"), "")
        self.assertIn("argument --stage: invalid choice: 's4_3u9'", s4_3_chain.refusal(UP, 9, self.root / "run09"))
        (self.root / "run00").mkdir(parents=True)
        self.assertEqual(s4_3_chain.refusal(UP, 0, self.root / "run00"), "REFUSED: --out must name a directory that does not exist yet")

    def test_the_chain_reads_the_table_and_the_run_s_number_itself(self):
        """A verdict that says PASS and has a cell that does not follow, or is of another run: no judge of this tree
        gives one, and the chain does not take the word PASS for either."""
        self.drive(max_new=2)
        real = J3.judge_run
        for change, said in ((lambda v: v["table"][5].update(follows=False), "run01: 31 of the run's 32 cells follow"),
                             (lambda v: v.update(table=[]), "run01: 0 of the run's 0 cells follow"),
                             (lambda v: v["run"].update(run=0), "run01: the result is of run 0 of the part up: not the run the chain plans here"),
                             (lambda v: v["run"].update(kind=DOWN), "run01: the result is of run 1 of the part down: not the run the chain plans here")):
            def other(words, known_, planned_, kind, k, change=change):
                v = real(words, known_, planned_, kind, k)
                if k == 1:
                    change(v)
                return v
            J3.judge_run = other
            try:
                a = self.assess()
            finally:
                J3.judge_run = real
            self.assertEqual((a["state"], a["runs"][1]["judge"]), ("halted", "PASS"), said)
            self.assertIn(said, a["why"])
        self.assertEqual(self.assess()["state"], "go on")

    def test_tables_that_are_not_the_part_are_no_complete_chain(self):
        """The part is closed against the map the first run's judge was given. Here that map has two cells of another
        run at each other's places: run 0 is judged as before, and the tables together are not that map's part."""
        sets, knowns = self.part()
        two = sorted(c for c in CELLS if (c[2], c[3]) == (0xA05, W_HIGH))[:2]
        swapped = as_stored([(c[0], c[1], c[2], c[3], two[1][4] if c == two[0] else two[0][4] if c == two[1] else c[4], c[5]) for c in CELLS])
        other = [known(0, ram_map=swapped)] + knowns[1:]
        a = s4_3_chain.drive(self.root, UP, sets, other, self.runner(), committed=lambda path: "", edge=True)
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", list(range(8)), ["go on"] * 7 + ["complete"]))
        self.assertEqual(a["why"], ["2 cell(s) are not at the place, or not the cell, S2.3's map has for them"])
        self.assertEqual(a["closing"]["cells_not_at_the_place_the_map_has"], sorted(64 * c[1] + c[0] for c in two))
        self.assertFalse((self.root / "write_map.json").exists())

    def test_a_run_that_left_nothing_behind_is_a_halt(self):
        a = self.drive(runner=lambda k, out: None)
        self.assertEqual((a["state"], a["why"]), ("halted", ["run00: there is no run record"]))

    def test_what_a_stored_run_must_show(self):
        self.drive(max_new=2)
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
        (d / "wblk.bin").unlink()
        self.assertIn("run01: no write block is kept beside the run", self.assess()["why"])
        (d / "wblk.bin").write_bytes(kept["wblk.bin"])
        for change, said in ((dict(stage="s4_3u0"), "run01: the run record is of stage s4_3u0, not s4_3u1"),
                             (dict(cor1={"word": "f0000001", "from": "somewhere"}), "run01: the run record says the run was given f0000001 for COR1; the set in force has f0000000"),
                             (dict(cor1=None), "run01: the run record says the run was given None for COR1; the set in force has f0000000"),
                             (dict(card_verified=False), "run01: the card copy was not verified"),
                             (dict(stop="the console failed"), "run01: the run script stopped: the console failed"),
                             (dict(went=False), "run01: the prober was not started"),
                             (dict(restart={"step": 3}), "run01: a reply showed an exception or a restart: {'step': 3}")):
            self.assertIn(said, with_("run.json", json.dumps(dict(rec, **change)).encode()), change)
        steps = [s for s in rec["steps"] if not s["cmd"].startswith(f"crc32 {s1a_run.WBLK_ADDR:08x}")]
        why = with_("run.json", json.dumps(dict(rec, steps=steps)).encode())
        self.assertTrue(any("run01: the run record does not show the write block planned for the run" in w for w in why), why)
        self.assertEqual(self.assess()["state"], "go on")
        # the run of another place stored where run 1 is due
        shutil.rmtree(d)
        shutil.copytree(good_run(UP, 0), d)
        a = self.assess()
        self.assertEqual(a["state"], "halted")
        self.assertIn("run01: the run record is of stage s4_3u0, not s4_3u1", a["why"])
        # and the other part's sets held against these runs
        a = self.assess(DOWN)
        self.assertEqual(a["state"], "halted")
        self.assertIn("run00: the run record is of stage s4_3u0, not s4_3d0", a["why"])

    def test_the_directories_of_a_chain(self):
        self.drive(max_new=1)
        (self.root / "run02").mkdir()
        self.assertEqual(self.assess()["why"], ["the run directories are not run00, run01, ... without a gap: ['run00', 'run02']"])
        (self.root / "run02").rmdir()
        (self.root / "run01").write_text("a file")
        self.assertEqual(self.assess()["why"], ["what has the name of a run and is not a directory: ['run01']"])
        (self.root / "run01").unlink()
        (self.root / "halted_at_run01").mkdir()
        a = self.assess()
        self.assertEqual((a["state"], a["set_aside"]), ("go on", ["halted_at_run01"]))
        sets, knowns = self.part()
        self.assertEqual(s4_3_chain.assess(self.root, UP, sets[:7], knowns[:7])["why"], ["the stored map gives 8 runs a part; 7 sets were given"])
        self.assertEqual(s4_3_chain.assess(self.root, UP, sets, knowns[:7])["why"], ["the part has no sets, or not one record of what is known for each"])
        self.assertEqual(s4_3_chain.assess(self.root, "sideways", sets, knowns)["why"], ["S4.3 has no part 'sideways'"])
        other = [dict(s, image_sha256="0" * 64) if k == 3 else s for k, s in enumerate(sets)]
        self.assertEqual(s4_3_chain.assess(self.root, UP, other, knowns)["why"], ["the sets of the part do not declare the same image and the same design"])
        for k in range(1, 9):
            (self.root / f"run{k:02d}").mkdir()
        self.assertEqual(self.assess()["why"], ["9 run directories for 8 runs"])

    def test_what_the_chain_says_of_a_run(self):
        self.drive(max_new=1)
        d = self.root / "run01"
        shutil.copytree(good_run(UP, 1), d)
        v = json.loads((d / "verdict.json").read_text())
        a = self.assess()
        self.assertEqual((a["state"], a["runs"][1]["registers"]), ("go on", {name: v["registers"][name]["value"] for name in v["registers"]}))
        self.assertEqual(sorted(a["runs"][1]["registers"]), ["COR0", "COR1", "CTL0", "IDCODE", "STAT"])

    def made_into(self, change, judged: bool = True):
        """A runner whose run 1 is a stored run that went through, made into another: `change(words)` on the result,
        its checksum in the run's record, and — `judged` — the verdict a run script would have stored of it."""
        def runner(k: int, out: Path) -> None:
            shutil.copytree(good_run(UP, k), out)
            if k != 1:
                return
            raw = (out / "result.bin").read_bytes()
            words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
            change(words)
            raw = struct.pack("<%dI" % len(words), *words)
            (out / "result.bin").write_bytes(raw)
            rec = json.loads((out / "run.json").read_text())
            (out / "run.json").write_text(json.dumps(dict(rec, board_crc32=s4_3_chain.crc(raw))))
            if judged:
                sets, knowns = self.part()
                v = J3.judge_run(words, knowns[1], s1a_run.planned_words(sets[1]), UP, 1)
                self.assertEqual((v["verdict"], v["bit_5"]["as_said"], v["run"]["cells_that_follow"]), ("PASS", True, 32), "no judge fails the run for it")
                (out / "verdict.json").write_text(json.dumps(v, indent=1) + "\n")
        return runner

    def test_a_bit_of_the_status_that_is_not_bit_5_halts_it(self):
        """A bit outside the error mask and outside the status of every clean run so far: the judges pass such a run
        (host/status_seen.py lists the bits afterwards), and the runs of a part are made one after another with
        nobody reading in between. The twin has no such bit: the stored run is made into one — the status after a
        read, or the status of a transfer — with its checksum and its verdict as a run script would have stored them."""
        for at, record in ((FARBLK + 7, 0), (3, 13)):
            def change(words, at=at, record=record):
                words[words[7] + record * REC + at] |= 0x80
            shutil.rmtree(self.root, ignore_errors=True)
            a = self.drive(runner=self.made_into(change))
            self.assertEqual((a["state"], [r["decision"] for r in a["runs"]], a["runs"][1]["judge"]), ("halted", ["go on", "halt"], "PASS"), (at, record))
            self.assertEqual((a["runs"][0]["status_bits_other_than_bit_5"], a["runs"][1]["status_bits_other_than_bit_5"]), ([], [7]))
            self.assertEqual(len(a["why"]), 1)
            self.assertTrue(a["why"][0].startswith("run01: A PASSING RUN, and bit(s) [7] of the status showed in it: outside the error mask"), a["why"])
            self.assertIn("going on is the owner's to say", a["why"][0])

    def test_a_stored_result_the_judge_cannot_read_through_halts_it(self):
        """Reading C of a write whose record says it read no frame: the stage's judge raises (OnTheTwin,
        test_a_record_of_a_write_that_says_it_read_no_frame). The chain judges every stored result again, and is to
        halt at such a one and say so; it would have ended there with a traceback."""
        c = clean(UP, 1)[2]["writes"][0]["records"][3]

        def change(words):
            words[words[7] + c * REC + 14] = 0xF
        a = self.drive(runner=self.made_into(change, judged=False))
        self.assertEqual((a["state"], [r["decision"] for r in a["runs"]], self.calls), ("halted", ["go on", "halt"], []))
        self.assertEqual(a["why"], ["run01: the judge could not judge the stored result: IndexError: list index out of range"])
        self.assertNotIn("judge", a["runs"][1])

    def test_part_1_that_cannot_be_read_and_a_part_1_named_for_part_1(self):
        import subprocess
        real = s4_3_chain.the_part

        def none(kind):
            raise ValueError("no set of the part")
        s4_3_chain.the_part = none
        try:
            said = s4_3_chain.part_1_stands(self.root.parent / "part1")
        finally:
            s4_3_chain.the_part = real
        self.assertEqual(said, f"part 2 is made when part 1 is complete, and the chain stored in {self.root.parent / 'part1'} cannot be read: no set of the part")
        inside = ROOT / "tests" / "no_such_part_1"         # in the tree: named from its root
        self.assertEqual(s4_3_chain.part_1_stands(inside), "part 2 is made when part 1 is complete; the chain stored in tests/no_such_part_1 is: go on")
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_3_chain.py"), "--dir", str(self.root), "--part", "up", "--part-1", str(self.root)],
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (2, "REFUSED: --part-1 says where part 1 is stored, for the part `down`; the part `up` is part 1\n", ""))
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_3_chain.py"), "--dir", str(self.root), "--part", "down", "--part-1", str(self.root)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("0 run(s) stored of 8; the chain: go on", r.stdout)

    def test_the_command_says_where_a_chain_stands_and_touches_nothing(self):
        import subprocess
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s4_3_chain.py"), "--dir", str(self.root), "--part", "up"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("0 run(s) stored of 8; the chain: go on", r.stdout)
        self.assertFalse(self.root.exists(), "looking at a chain writes nothing")
        said = json.loads(r.stdout[:r.stdout.rindex("}") + 1])
        self.assertEqual((said["part"], said["runs_planned"], said["runs_at_the_edge_of_a_column"], said["next_run"]), ("up", 8, [6, 7], 0))


if __name__ == "__main__":
    unittest.main()
