"""BRAM.12 to BRAM.14, the write side of block RAM, on the host: the rule and the lists (host/bramw_states.py), the
judge (host/bramw_judge.py), and whole runs on the twin over a made-up device (tests/bramw_made_up.py) — docs/bram_plan.md,
sections 39 to 41. No board, and nothing of the device but what is stored."""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import subprocess
import sys
import unittest
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramb_states as bs  # noqa: E402
import bramw_judge as J  # noqa: E402
import bramw_made_up as M  # noqa: E402
import bramw_states as st  # noqa: E402
import s2_2_shares  # noqa: E402
import s4_1_states as st4  # noqa: E402
import s4_block2  # noqa: E402
import s4_judge  # noqa: E402
import scratch_dirs  # noqa: E402
from bram_decode import place_of  # noqa: E402
from bramw_made_up import clean, judged, once, plan  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES  # noqa: E402
from s4_judge import DATA, FARBLK  # noqa: E402

FRAME, SEU = 101, 0x20
DESIGN = json.loads(st.DESIGN.read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
EVERY = [(s, k) for s in st.STEPS for k in range(st.RUNS[s])]
MADE_UP = [(12, 0), (12, 1), (13, 0), (13, 1), (13, 2), (14, 0), (14, 1)]
TEN = (4, 14, 24, 34, 44, 55, 65, 75, 85, 95)             # the words whose bit 17 reads one in every frame of block type 1 with cells (docs/bram_plan.md, section 21)


def table():
    return once("the stored table of BRAM.7", lambda: st.stored_table(DESIGN))


table_ = table


def real(step: int, index: int) -> dict:
    return once(("the plan of the board's run", step, index), lambda: st.plan_of(step, index, DESIGN, CENSUS, table()))


def has(v: dict, text: str) -> bool:
    return any(text in p for p in v["problems"])


def tampered(step: int, index: int, change) -> dict:
    r, _ = clean(step, index)
    words = list(r.words)
    change(words, r)
    return judged(step, index, r, words=words)


class TheRule(unittest.TestCase):
    """Which cells and frames, from the stored table of BRAM.7 and nothing else."""

    def test_the_order_and_the_pairs(self):
        by, lay = st.order(DESIGN, table()), st.lay_of(DESIGN, table())
        self.assertEqual(sorted(by), list(range(120)))
        self.assertEqual([len(frames) for frames, _ in lay], [128] * 120)
        for a, b in zip(by[::2], by[1::2]):
            self.assertEqual(lay[a][0], lay[b][0], "two that follow one another lie in the same frames")
            self.assertEqual(lay[b][1] - lay[a][1], 5 + (lay[a][1] < 50 < lay[b][1]), "five words on, the word of the check bits passed over")
        self.assertEqual((st.RUNS, len(by) // st.A_RUN), ({12: 2, 13: 3, 14: 15}, st.RUNS[14]))
        self.assertEqual(sorted(st.KINDS.values()), EVERY)
        self.assertEqual([n for n in st.SETS][:6], ["bram_12_0", "bram_12_1", "bram_13_0", "bram_13_1", "bram_13_2", "bram_14_00"])
        self.assertEqual((st.set_name(14, 14), st.kind_of(13, 2), st.SETS["bram_14_07"]), ("bram_14_14", "run 2 of BRAM.13", (14, 7)))

    def test_the_sample_takes_every_memory_once(self):
        content = bs.words_of(DESIGN, bs.CONFIRMS)
        halves, parity, cells_in_all = [], 0, []
        for k in range(st.RUNS[14]):
            cells, fars = st.cells_of(14, k, DESIGN, CENSUS, table())
            self.assertEqual((len(cells), len(fars), len(set(fars))), (32, 4, 4), k)
            for h in dict.fromkeys(c["half"] for c in cells):
                mine = [c for c in cells if c["half"] == h]
                self.assertEqual((len(mine), sorted(c["loaded"] for c in mine), len({(c["address"], c["word"]) for c in mine})), (4, [0, 0, 1, 1], 1), (k, h))
                self.assertIn(mine[0]["address"], fars)
                there = [c for c in st.cells_in(DESIGN, table(), h, mine[0]["address"], content) if c["word"] == mine[0]["word"]]
                for value in (0, 1):                      # where the word has a parity cell that holds this, one of the four is such a cell
                    self.assertEqual(any(c["parity"] and c["loaded"] == value for c in there), any(c["parity"] and c["loaded"] == value for c in mine), (k, h))
                halves.append(h)
            self.assertEqual([c["site"] for c in cells], sorted(c["site"] for c in cells))
            self.assertEqual(len({c["site"] for c in cells}), 4)
            for c in cells:
                self.assertEqual((c["loaded"], c["bit_before"], c["flip"]), (content[c["half"] * 1024 + c["index"]] >> c["bit_of_word"] & 1, c["loaded"] ^ int(c["inverted"]),
                                                                           c["word"] << 8 | c["bit"]))
            parity += sum(c["parity"] for c in cells)
            cells_in_all += [c["cell"] for c in cells]
        self.assertEqual((sorted(halves), len(set(cells_in_all))), (list(range(120)), 480))
        self.assertEqual(parity, 48, "the words of a frame with parity cells are one in five")
        with self.assertRaisesRegex(ValueError, "there is no run 15 of BRAM.14"):
            st.cells_of(14, 15, DESIGN, CENSUS, table())

    def test_the_three_runs_of_one_cell(self):
        by = st.order(DESIGN, table())
        for k in (0, 1):
            cells, fars = st.cells_of(13, k, DESIGN, CENSUS, table())
            self.assertEqual([(c["parity"], c["loaded"]) for c in cells][:2], [(False, 0), (False, 1)])
            self.assertTrue(cells[2]["parity"])
            self.assertEqual(([by.index(c["half"]) for c in cells], fars, len(set(fars))), ([(2 * j + k) * 120 // 6 for j in range(3)], [c["address"] for c in cells], 3))
        cells, fars = st.cells_of(13, 2, DESIGN, CENSUS, table())
        c = cells[0]
        self.assertEqual((len(cells), by.index(c["half"]), c["parity"], fars), (1, 30, False, [c["address"] - 1, c["address"]]))
        cols = st.columns_with_cells(DESIGN, CENSUS, table())
        col = next(x for x in cols if c["address"] in x)
        self.assertNotIn(c["address"], (col[0], col[-1]))

    def test_the_frames_sent_back(self):
        cols = st.columns_with_cells(DESIGN, CENSUS, table())
        self.assertEqual(([len(c) for c in cols], [c[0] for c in cols]), ([128] * 6, [0x00800100, 0x00800180, 0x00800200, 0x00C00100, 0x00C00180, 0x00C00200]))
        (none, one), (none_, four) = st.cells_of(12, 0, DESIGN, CENSUS, table()), st.cells_of(12, 1, DESIGN, CENSUS, table())
        self.assertEqual((none, none_, len(one), [next(n for n, c in enumerate(cols) if far in c) for far in one + four]), ([], [], 1, [0, 2, 3, 4, 5]))
        self.assertEqual((st.columns_of_12(0, 6), st.columns_of_12(1, 6), st.columns_of_12(1, 3), st.columns_of_12(0, 2)), ([0, 1, 2, 3], [2, 3, 4, 5], [1, 2], [0, 1]))
        with self.assertRaisesRegex(ValueError, "run 1 of BRAM.12 has none to write in"):
            st.columns_of_12(1, 1)

    def test_the_frame_the_word_and_the_cells_of_the_rule(self):
        cols = [[10, 11, 12, 13], [20, 21, 22]]
        self.assertEqual([st.frame_of(p, cols[0], cols) for p in range(4)], [12, 10, 11, 12], "of the frames that are not the last of their column the ((37 p + 11) mod 3)-th")
        self.assertEqual([st.frame_of(p, cols[0], cols, not_first=True) for p in range(2)], [12, 11], "nor the first, for the run on the second frame")
        self.assertEqual([st.frame_of(p, {10, 21, 13, 22}, cols) for p in range(2)], [21, 10])
        for frames, not_first in (([13, 22], False), ([10, 13], True), ([], False)):
            with self.assertRaisesRegex(ValueError, "no frame of the rule: every frame with these cells is at the edge of its column"):
                st.frame_of(0, frames, cols, not_first)

        def word(loaded: list[int], parity_from: int = 16) -> list[dict]:
            return [{"cell": n, "parity": n >= parity_from, "loaded": v, "word": 0} for n, v in enumerate(loaded)]
        data = [0, 1, 0, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 1, 0, 1]
        cells = lambda there, g: [c["cell"] for c in st.cells_of_word(there, g)]                     # noqa: E731
        self.assertEqual([cells(word(data + [0, 1]), g) for g in range(3)], [[0, 1, 16, 17], [7, 8, 16, 17], [14, 15, 16, 17]], "both parity cells; then from the (7 g)-th on")
        self.assertEqual([cells(word(data + [0, 0]), g) for g in (0, 1, 10)], [[0, 1, 4, 16], [7, 8, 10, 16], [0, 1, 4, 16]],
                         "one parity cell where both hold the same, and it once; two cells of each value")
        self.assertEqual((cells(word(data, 99), 0), cells(word([0] * 16 + [0, 1]), 0), cells(word([1] * 16 + [1, 1]), 3)), ([0, 1, 2, 4], [0, 16, 17], [3, 16]))
        there = [{"cell": 0, "word": 3, "parity": False}, {"cell": 1, "word": 5, "parity": True}, {"cell": 2, "word": 9, "parity": False}, {"cell": 3, "word": 5, "parity": False}]
        self.assertEqual([[c["cell"] for c in st.word_of(there, g)] for g in (0, 4, 5)], [[0], [1, 3], [2]], "of the words it has cells in, the (g mod their number)-th")
        self.assertEqual([c["cell"] for c in st.word_of(there, 2, lambda c: c["parity"])], [1, 3], "or the next, round, that has a cell that is wanted")
        with self.assertRaisesRegex(ValueError, "the memory has no such cell in its frame"):
            st.word_of(there, 0, lambda c: c["cell"] > 3)
        self.assertEqual((st.from_on([1, 2, 3], 4), st.runs_of(14, DESIGN), st.runs_of(14, {"ram": {"halves": [0] * 17}}), st.runs_of(13, DESIGN)), ([2, 3, 1], 15, 3, 3))

    def test_the_cells_as_the_stored_table_gives_them(self):
        """What the rule takes on the board, set down: a rule that takes other cells is another rule."""
        line = lambda c: (c["name"], c["index"], c["bit_of_word"], f"{c['address']:#010x}", c["word"], c["bit"], c["loaded"])                 # noqa: E731
        self.assertEqual([[line(c) for c in st.cells_of(13, k, DESIGN, CENSUS, table())[0]] for k in range(3)],
                         [[("RAMB18_X0Y20", 88, 0, "0x0080010b", 0, 0, 0), ("RAMB18_X2Y20", 758, 9, "0x0080025e", 0, 27, 1), ("RAMB18_X1Y0", 404, 16, "0x00c001b2", 2, 2, 0)],
                          [("RAMB18_X1Y20", 931, 9, "0x008001f4", 0, 29, 0), ("RAMB18_X0Y0", 577, 0, "0x00c00148", 0, 4, 1), ("RAMB18_X2Y0", 231, 16, "0x00c0021c", 2, 7, 0)],
                          [("RAMB18_X1Y30", 916, 8, "0x008001f2", 51, 10, 0)]])
        self.assertEqual([[f"{far:#010x}" for far in st.cells_of(s, k, DESIGN, CENSUS, table())[1]] for s, k in ((12, 0), (12, 1), (13, 2))],
                         [["0x0080010b"], ["0x00800255", "0x00c0017a", "0x00c001a0", "0x00c00245"], ["0x008001f1", "0x008001f2"]])
        by, content = st.order(DESIGN, table()), bs.words_of(DESIGN, bs.CONFIRMS)
        every, ranks = [], [0] * 5
        for k in range(st.RUNS[14]):
            cells, _ = st.cells_of(14, k, DESIGN, CENSUS, table())
            every += [(c["cell"], c["address"], c["word"], c["bit"]) for c in cells]
            for h in dict.fromkeys(c["half"] for c in cells):
                first = next(c for c in cells if c["half"] == h)
                words = sorted({c["word"] for c in st.cells_in(DESIGN, table(), h, first["address"], content)})
                self.assertEqual((len(words), words.index(first["word"])), (5, by.index(h) % 5))
                ranks[words.index(first["word"])] += 1
        self.assertEqual(ranks, [24] * 5, "each of the five words of a memory in a frame is taken for 24 memories")
        self.assertEqual(__import__("hashlib").sha256(repr(every).encode()).hexdigest(), "5f5bca168016db0aad6638bd6fe33286bd3761657450c07d663c8c88900d2277")

    def test_no_list_holds_a_place_that_is_not_a_cell_s(self):
        """Section 40, point 8: every bit a list may turn over is the table's place of a cell of bram_b; the ten places
        that read one, the word with the check bits and every bit of block type 0 are in no list."""
        places = {p >> 1 for p in table()}
        block1 = {int(e["far"], 16) for e in CENSUS["entries"] if e["block_type"] == 1}
        last = {c[-1] for c in st.columns_with_cells(DESIGN, CENSUS, table())}
        self.assertEqual(len(places), 2211840)
        turned = 0
        for step, index in EVERY:
            p = real(step, index)
            block, why = s4_judge.block_of(list(p["wblk"]), [0, 0, 0, 0, 0x00FFFFFF] + [0] * 15 + [p["writes"]] + [0] * 11)
            self.assertIsNotNone(block, why)
            fars = [w["address"] for w in p["write"]]
            self.assertEqual((block["fars"], [w["next"] for w in p["write"]]), (fars, [far + 1 for far in fars]))
            self.assertTrue(set(fars) <= block1 and not set(fars) & last and {far + 1 for far in fars} <= block1, (step, index))
            self.assertEqual([far for far, _ in block["entries"]], [far for far, _ in p["write_list"]])
            may = set()
            for far, word, mask in block["places"] + block.get("named", []):
                f, w = (far + 1, word - FRAME) if word >= FRAME else (far, word)
                may |= {(f, w, b) for b in range(32) if mask >> b & 1}
            for f, w, b in may:
                self.assertIn(f << 12 | 32 * w + b, places, (step, index))
                self.assertFalse(w == 50 or (w in TEN and b == 17), (step, index, w, b))
            flips = {(far, flip) for far, flip in block["entries"] if flip != st4.FLIP_NONE}
            self.assertEqual({(far + 1, (flip >> 8) - FRAME, flip & 0xFF) if flip >> 8 >= FRAME else (far, flip >> 8, flip & 0xFF) for far, flip in flips}, may,
                             "and the block allows no bit that no write turns")
            self.assertEqual(may, {(c["address"], c["word"], c["bit"]) for c in p["cells"]})
            turned += len(may)
        self.assertEqual(turned, 0 + 0 + 3 + 3 + 1 + 480)

    def test_what_is_refused(self):
        for step, index in ((11, 0), (12, 2), (13, 3), (14, 15), (14, -1), (13, True), (14, 1.0)):
            with self.assertRaisesRegex(ValueError, "there is no run"):
                st.kind_of(step, index)
        with self.assertRaisesRegex(ValueError, "no run of the kind"):
            st.plan("run 0 of BRAM.11", DESIGN, CENSUS, table())
        self.assertEqual(st.plan("run 1 of BRAM.12", M.design(), M.census(), M.table())["wblk"], plan(12, 1)["wblk"])
        said = json.loads(st.TABLE.read_text())
        raw = (st.TABLE.parent / said["table"]["file"]).read_bytes()
        for change, why in ((lambda s, r: (s, r[:-4]), "the table is not the file its description names"),
                            (lambda s, r: (dict(s, table=dict(s["table"], sha256=__import__("hashlib").sha256(r[:-4]).hexdigest())), r[:-4]), "a table of 8847356 bytes"),
                            (lambda s, r: (dict(s, frames=s["frames"][:-1]), r), "the table names a frame that is not among those listed with it")):
            with self.assertRaisesRegex(ValueError, why):
                st.table_from(*change(said, raw), DESIGN)
        small = M.table()
        for change, why in ((lambda t: t.__setitem__(5, -1), "the table has a cell without a place, or two cells at one place"),
                            (lambda t: t.__setitem__(5, t[6]), "the table has a cell without a place, or two cells at one place"),
                            (lambda t: t.__setitem__(5, t[6] ^ 1), "the table has a cell without a place, or two cells at one place"),
                            (lambda t: t.pop(), "a table of 2303 places; the design has 2304 cells"),
                            (lambda t: t.__setitem__(5, (0x00400000 << 13) | (t[5] & 0x1FFF)), "is no address of block type 1 of the census")):
            other = array("q", small)
            change(other)
            with self.assertRaisesRegex(ValueError, why):
                st.plan_of(14, 0, M.design(), M.census(), other)

    def test_a_run_and_a_frame_the_device_has_not(self):
        with self.assertRaisesRegex(ValueError, "the design has 16 memories: BRAM.14 has 2 runs, 0 to 1; 2 is none of them"):
            st.cells_of(14, 2, M.design(), M.census(), M.table())
        with self.assertRaisesRegex(ValueError, "a frame written is no frame of a column the table has cells in"):
            st.reads_of(13, 0, M.design(), M.census(), M.table(), [0x00400000])

    def test_an_inverted_cell(self):
        cells, _ = st.cells_of(13, 0, M.design(), M.census(), M.table())
        inverted = {cells[0]["cell"]}
        again, _ = st.cells_of(13, 0, M.design(), M.census(), M.table(M.places(inverted=inverted)))
        self.assertEqual([(c["cell"], c["inverted"], c["bit_before"]) for c in again], [(c["cell"], c["cell"] in inverted, c["loaded"] ^ (c["cell"] in inverted)) for c in cells])
        p = st.plan_of(13, 0, M.design(), M.census(), M.table(M.places(inverted=inverted)))
        r = M.Run(p, shows=M.places(inverted=inverted), checked=False)
        frames = {far: tuple(f) for far, f in M.frames_with(bs.LOADED_WITH, M.places(inverted=inverted)).items()}
        v = J.judge_run(r.words, M.known(13, table=M.table(M.places(inverted=inverted)), as_stored={"content": "w0", "frames": frames, "from": ["made up"]}), r.planned, 13, 0)
        self.assertEqual(([row["follows"] for row in v["table"]], [x["before"] for x in v["table"][0]["bit"]], v["table"][0]["inverted"]),
                         ([True] * 3, [1 - cells[0]["loaded"], cells[0]["loaded"]], True), v["problems"][:3])


class TheLists(unittest.TestCase):
    def test_the_writes_in_their_order(self):
        for index in range(st.RUNS[14]):
            p = real(14, index)
            sites = list(dict.fromkeys(c["site"] for c in p["cells"]))
            last = [max(n for n, c in enumerate(p["cells"]) if c["site"] == s) for s in sites]
            want = [(n, back) for n in range(32) if n not in last for back in (False, True)] + [(n, False) for n in last] + [(n, True) for n in last]
            self.assertEqual((p["schedule"], [s["turned_over"] for s in p["states"]], [s["writes"] for s in p["states"]]), (want, [[], last, []], [0, 60, 4]))
            self.assertEqual(p["write_list"], [(p["cells"][n]["address"], p["cells"][n]["flip"]) for n, _ in want])
            self.assertEqual(len({p["cells"][n]["address"] for n in last}), 4, "while the frames are read, one bit of each frame written stands turned over")
        p = real(13, 0)
        self.assertEqual((p["schedule"], [s["turned_over"] for s in p["states"]], [s["name"] for s in p["states"]]),
                         ([(0, False), (0, True), (1, False), (1, True), (2, False), (2, True)], [[], [0], []], ["before", "one cell turned over", "after"]))
        p = real(13, 2)
        c = p["cells"][0]
        in_second = (FRAME + c["word"]) << 8 | c["bit"]
        self.assertEqual((p["write_list"], [s["name"] for s in p["states"]], [s["writes"] for s in p["states"]], p["second_frame"]),
                         ([(c["address"] - 1, in_second)] * 2 + [(c["address"], c["flip"])] * 2, ["before", "the question", "again", "the check", "back"], [0, 1, 1, 1, 1], True))
        block, why = s4_block2.read(p["wblk"])
        self.assertEqual((why, [tuple(n) for n in block["names"]], block["fars"]), (None, [(in_second,), (in_second,), (), ()], [c["address"] - 1, c["address"]]))
        p = real(12, 1)
        self.assertEqual((p["schedule"], p["write_list"], p["places"]), ([(None, k) for k in range(4)], [(w["address"], st4.FLIP_NONE) for w in p["write"]], []))

    def test_the_list_of_accesses(self):
        reg = {name: int(DESIGN["base"], 16) + int(r["offset"], 16) for name, r in DESIGN["registers"].items()}
        for step, index in EVERY:
            p = real(step, index)
            acc, held = p["entries"], p["held"]
            self.assertEqual((len(acc), len(held), len(p["log"]), J.LOG_ACCESSES[step, index]), (len(held), len(acc), 1 + sum(1 for e in acc if e[0] != A_MARK), len(p["log"])))
            marks = [v for kind, a, v in acc if kind == A_MARK]
            n = len(p["states"])
            self.assertEqual(([m for m in marks if m in (MARK_FRAMES, MARK_END)], [m >> 8 for m in marks if m not in (MARK_FRAMES, MARK_END)]),
                             ([MARK_FRAMES, MARK_END] * n, list(range(p["writes"]))))
            self.assertEqual({a for kind, a, _ in acc if kind == A_WRITE}, {reg["COMMAND"]} | ({reg["WORD"]} if step != 12 else set()),
                             "the design is told what to do and which word; no word of a memory is put")
            self.assertEqual(p["may_write"], 1 << 4 | (1 << 12 if step != 12 else 0))
            self.assertFalse(any(v >> 8 & 15 == DESIGN["do"]["put"] or v >> 8 & 15 == DESIGN["do"]["sweep"] for kind, a, v in acc if kind == A_WRITE and a == reg["COMMAND"]))
            fills = [v for kind, a, v in acc if kind == A_WRITE and a == reg["COMMAND"] and v >> 8 & 15 == DESIGN["do"]["fill"]]
            self.assertEqual(fills, [DESIGN["do"]["fill"] << 8 | DESIGN["ram"]["contents"]["w19"]] if step == 14 else [])
            for (kind, a, v), h in zip(acc, held):
                self.assertEqual(h is None, kind in (A_WRITE, A_MARK))
                if h is not None:
                    self.assertEqual((kind == A_EXPECT, v), (h["compared"], h["wanted"] if h["compared"] else 0))
            first_write = next(i for i, e in enumerate(acc) if e[0] == A_MARK and e[2] not in (MARK_FRAMES, MARK_END))
            after = [h for h in held[first_write:] if h is not None]
            if (step, index) == (13, st.SECOND):
                self.assertFalse(any(h["compared"] for h in after), "after the first write of the run on the second frame nothing is compared")
                differ = [(a["state"], a["what"]) for a, b in zip(p["held"], p["held_if_the_second_frame_is_written"]) if a is not None and a["wanted"] != b["wanted"]]
                self.assertEqual(({s for s, _ in differ}, len(differ)), ({1}, 11), "the two answers differ in the state after the first write, and nowhere else")
            else:
                self.assertIsNone(p["held_if_the_second_frame_is_written"])
                told = [h["what"] for h in after if h["wanted"] is not None and not h["compared"]]
                self.assertEqual(set(told), {"the state"} | ({"the state, the clock stopped"} if (step, index) == (13, st.STOPPED) else set()),
                                 "what depends on what a memory holds is compared by the prober; what the design says of its clock and outputs is not")
            stops = [i for i, (kind, a, v) in enumerate(acc) if kind == A_WRITE and a == reg["COMMAND"] and v & st.STOP]
            self.assertEqual(len(stops), 6 if (step, index) == (13, st.STOPPED) else 0)
            for i in stops:                               # stopped; the state read; the write; the clock set going again
                self.assertEqual((acc[i + 1][:2], acc[i + 2][0], acc[i + 3][0], acc[i + 3][2] & st.STOP), ((A_READ, reg["OTHER"]), A_MARK, A_WRITE, 0))

    def test_what_is_read_around_a_write(self):
        p = plan(13, 0)
        acc, held = p["entries"], p["held"]
        at = next(i for i, e in enumerate(acc) if e[0] == A_MARK and e[2] not in (MARK_FRAMES, MARK_END))
        whats = [h["what"] for h in held[at + 1:] if h is not None][:18]
        self.assertEqual(whats, ["the state", "the events"] + ["the halves whose port A moved"] * 4 + ["the halves whose port B moved"] * 4
                         + ["a word", "its parity bits", "a word of port B", "its parity bit", "the words that differ from the content", "the counter",
                            "the signature", "the words that differ from the content"])
        d = M.design()
        command = int(d["base"], 16) + int(d["registers"]["COMMAND"]["offset"], 16)
        asked = [v for kind, a, v in acc[at + 1:] if kind == A_WRITE and a == command][:10]
        self.assertEqual(asked, [d["show"]["state"] << 12] + [d["show"]["record"] << 12 | place for place in [d["record"]["events"], *d["record"]["moved_a"], *d["record"]["moved_b"]]],
                         "the state; then of the record the events and the eight maps, port A's before port B's")
        c = p["cells"][0]
        word = bs.words_of(M.design(), "w0")[c["half"] * M.WORDS + c["index"]] ^ 1 << c["bit_of_word"]
        mine = [h for h in held if h is not None and h.get("cell") == 0 and h["after_write"] == 0]
        self.assertEqual([h["wanted"] for h in mine][:2], [word & 0xFFFF, word >> 16])
        self.assertEqual([h["wanted"] for h in held if h is not None and h["what"] == "the words that differ from the content" and h["state"] == 1], [1, 1, 1])
        before = [h for h in held if h is not None and h.get("cell") is not None and h["after_write"] is None]
        self.assertEqual((len(before), {h["state"] for h in before}), (4 * len(p["cells"]), {0}), "each cell's word through both ports before any write")

    def test_what_the_memories_hold(self):
        d = M.design()
        hold = st.Hold(d, "w19")
        pure = bs.words_of(d, "w19")
        self.assertEqual((hold.words(), hold.unlike(), hold.whole("w18")["unlike_b"]), (pure, 0, 0))
        self.assertEqual(hold.whole("w18"), {"signature": bs.signature(d, "w19"), "signature_b": bs.signature_b(d, "w19"), "unlike_b": 0, "control": bs.differing(d, "w19", "w18")})
        for n in (3 << 15 | 5 << 5 | 16, 3 << 15 | 5 << 5 | 2, 2 << 15 | 7 << 5 | 17, 9 << 15 | 0 << 5 | 0):
            hold.turn(n)
        every = bs.with_puts(d, pure, [(3, 5, pure[3 * 8 + 5] ^ 1 << 16 ^ 1 << 2), (2, 7, pure[2 * 8 + 7] ^ 1 << 17), (9, 0, pure[9 * 8] ^ 1)])
        self.assertEqual((hold.words(), hold.unlike(), hold.word(3, 5)), (every, 3, pure[29] ^ 0x10004))
        f = bs.facts(d)
        self.assertEqual(hold.whole("w18"), {"signature": bs.signature_of(every, 16), "signature_b": bs.signature_b_of(every, f), "unlike_b": bs.differing_b_of(every, pure, f),
                                             "control": bs.differing_of(every, bs.words_of(d, "w18"))})
        self.assertEqual(hold.whole("w18")["unlike_b"], 2, "half 3 has port B nine bits wide: data bit 2 and parity bit 16 are of one word of it; half 2 four bits wide: a "
                                                           "parity cell does not show; half 9: one word")
        hold.turn(3 << 15 | 5 << 5 | 16); hold.turn(3 << 15 | 5 << 5 | 2)
        self.assertEqual((hold.unlike(), hold.word(3, 5)), (2, pure[29]))

    def test_how_port_b_has_a_cell(self):
        d = M.design()
        self.assertEqual([h["width_b"] for h in d["ram"]["halves"][:4]], [1, 2, 4, 9])
        for half, bit, want in ((0, 13, (13, True, "DATA", 0)), (1, 13, (13, True, "DATA", 1)), (2, 13, (13, True, "DATA", 1)), (3, 13, (13, True, "DATA", 5)),
                                (3, 3, (3, True, "DATA", 3)), (3, 16, (0, True, "PARITY", 0)), (3, 17, (8, True, "PARITY", 0)), (2, 17, (0, False, None, None)),
                                (0, 16, (0, False, None, None))):
            b = st.port_b_of(d, half, bit)
            self.assertEqual((b["t"], b["shows"], b["register"], b["bit"]), want, (half, bit))
            if b["shows"]:
                for w in (0, 0x3FFFF, 0x2A5A5):
                    seen = bs.word_b(w ^ 1 << bit, b["t"], d["ram"]["halves"][half]["width_b"]) ^ bs.word_b(w, b["t"], d["ram"]["halves"][half]["width_b"])
                    self.assertEqual(seen, 1 << (8 if b["register"] == "PARITY" else b["bit"]))

    def test_the_list_of_reads(self):
        cols = st.columns_with_cells(DESIGN, CENSUS, table())
        whole = [s2_2_shares.reads_of(c) for c in cols]
        self.assertEqual([len(w) for w in whole], [43] * 6)
        for step, index in EVERY:
            p = real(step, index)
            fars = [w["address"] for w in p["write"]]
            of = [next(n for n, c in enumerate(cols) if far in c) for far in fars]
            delivered = {far + j for far, m in p["reads"] for j in range(m)}
            self.assertLessEqual(len(p["reads"]), s2_2_shares.LIST_MAX)
            self.assertEqual(s2_2_shares.list_problems(s2_2_shares.layout(dict(CENSUS, block_type_read=1)), p["reads"]), [])
            self.assertLessEqual(p["result_words"], st4.RESULT_MAX_WORDS)
            self.assertEqual((p["records"], p["result_words"]), (2 + 10 + len(p["states"]) * len(p["reads"]) + 5 * p["writes"], p["hdr"] + 480 * p["records"]))
            if step == 12:
                self.assertEqual(p["reads"], [r for n in ((0, 1, 2, 3), (2, 3, 4, 5))[index] for r in whole[n]])
            elif step == 13:
                self.assertEqual(p["reads"], [r for n in sorted(set(of)) for r in whole[n]])
            else:
                every = [r for w in whole for r in w]
                near = {r for r in every for far in fars for col in cols if far in col and set(range(r[0], r[0] + r[1])) & set(col[col.index(far):col.index(far) + 3])}
                self.assertEqual(p["reads"], [r for r in every if r in near or r in every[index % 6::6]], "every sixth read, and those that deliver a frame written or one of the two after it")
                self.assertLessEqual(len(p["reads"]), 43 + 8)
            for far in fars:
                self.assertTrue({far, far + 1} <= delivered, "a frame written and the frame after it are read in every state")
        over = [set(real(14, k)["reads"][j] for j in range(len(real(14, k)["reads"]))) for k in range(st.RUNS[14])]
        self.assertEqual(len(set().union(*over)), 258, "the fifteen runs of the sample together read every frame of the six columns")

    def test_the_numbers_of_the_made_up_runs(self):
        for step, index in MADE_UP:
            p = plan(step, index)
            self.assertEqual((len(p["log"]), p["hdr"]), (J.LOG_ACCESSES[step, index], J.SETS[st.set_name(step, index)].HDR), "as many accesses as the board's run of that kind")
        self.assertEqual(([len(plan(s, k)["cells"]) for s, k in MADE_UP], [plan(s, k)["writes"] for s, k in MADE_UP]), ([0, 0, 3, 3, 1, 32, 32], [1, 4, 6, 6, 4, 64, 64]))
        layout = J.SETS["bram_14_03"]
        self.assertEqual((layout.step, layout.index, layout.KIND, layout.STAGE, layout.REC, layout.MAX_RECORDS), (14, 3, "run 3 of BRAM.14", 10, 480, (262144 - layout.HDR) // 480))

    def test_the_command_prints_the_runs(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(st.main(["bramw_states.py"]), 0)
        lines = out.getvalue().splitlines()
        self.assertEqual(sum(1 for line in lines if line.startswith("bram_1")), 20)
        self.assertIn("bram_12_0: 0 cells, 1 writes, 113 entries (109 accesses), 172 reads a state, 2 states", lines[0])
        self.assertEqual(lines[1], "  0x0080010b: sent back as read")
        self.assertTrue(any("RAMB18_X0Y20 address 88 bit 0 (holds 0) at 0x0080010b/0/0" in line for line in lines))


class TheSets(unittest.TestCase):
    def setUp(self):                                      # in each test and not once for the class: a test that cannot be prepared is then a test that ran and failed
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)

    def test_the_plans_are_kept_only_under_what_they_were_made_from(self):
        """The image's tests keep the twenty plans from one call to the next (tests/test_prober_image.py)."""
        import test_prober_image as I
        d = Path(scratch_dirs.mkdtemp(prefix="smkeptbramw_"))
        a, b = d / "a.py", d / "b.py"
        a.write_text("x = 1\n"); b.write_text("y = 2\n")
        table = array("I", [1, 2, 3])
        key = I.key_w({"id": 1}, {"rows": 2}, table, [a, b])
        self.assertEqual(key, I.key_w({"id": 1}, {"rows": 2}, array("I", [1, 2, 3]), [a, b]))
        others = [I.key_w({"id": 2}, {"rows": 2}, table, [a, b]), I.key_w({"id": 1}, {"rows": 3}, table, [a, b]), I.key_w({"id": 1}, {"rows": 2}, array("I", [1, 2, 4]), [a, b]),
                  I.key_w({"id": 1}, {"rows": 2}, table, [a]), I.key_w({"id": 1}, {"rows": 2}, table, [b, a])]
        a.write_text("x = 2\n")
        others.append(I.key_w({"id": 1}, {"rows": 2}, table, [a, b]))
        a.write_text("x = 1\n")
        (d / "c.py").write_text("x = 1\n")
        others.append(I.key_w({"id": 1}, {"rows": 2}, table, [d / "c.py", b]))
        self.assertEqual(len({key, *others}), 8, "another design, census, table, a program fewer, their order, a program changed, one of another name")
        self.assertEqual(len([p for p in (ROOT / "host").glob("*.py")]) > 130 and I.key_w({"id": 1}, {"rows": 2}, table) != key, True, "by itself it takes every program under host/")
        made: list[int] = []
        make = lambda: made.append(1) or {"n": len(made)}                                            # noqa: E731
        at = d / "kept" / "plans.pickle"
        self.assertEqual([I.kept(at, "k1", make), I.kept(at, "k1", make), I.kept(at, "k2", make), I.kept(at, "k2", make), I.kept(at, "k1", make)],
                         [{"n": 1}, {"n": 1}, {"n": 2}, {"n": 2}, {"n": 3}], "made once under a key, and anew under another")
        at.write_bytes(b"not what was kept")
        self.assertEqual((I.kept(at, "k1", make), I.kept(at, "k1", make), sorted(p.name for p in at.parent.iterdir())), ({"n": 4}, {"n": 4}, ["plans.pickle"]))
        self.assertEqual(set(I.OF_A_PLAN_W) - set(real(12, 0)), set())
        kept = __import__("pickle").loads((I.BUILD / "bramw_plans.pickle").read_bytes())             # and what the build has kept is what the plans are now
        self.assertEqual(kept["key"], I.key_w(DESIGN, CENSUS, table_()))
        for step, index in EVERY:
            self.assertEqual(kept["made"][st.set_name(step, index)], {k: real(step, index)[k] for k in I.OF_A_PLAN_W}, (step, index))

    def test_each_set_is_the_plan_of_its_run(self):
        import s1a_run
        image = json.loads(s1a_run.STAGES["bram_6_0"]["expected"].read_text())
        for step, index in EVERY:
            name, p = st.set_name(step, index), real(step, index)
            exp = json.loads(s1a_run.STAGES[name]["expected"].read_text())
            par = [int(w, 16) for w in exp["params"]]
            self.assertEqual((par[2], par[7], par[16], par[18], par[19], par[20], par[23], par[26]),
                             (10, len(p["states"]), len(p["reads"]), len(p["entries"]), p["may_write"], p["writes"], 0, int(DESIGN["id"], 16)), name)
            self.assertEqual(([int(w, 16) for w in exp["list"]], [int(w, 16) for w in exp["acc"]], [int(w, 16) for w in exp["wblk"]], exp["records"], exp["result_words"]),
                             (s2_2_shares.list_words(p["reads"]), p["acc"], p["wblk"], p["records"], p["result_words"]), name)
            self.assertEqual((exp["pl_design"], exp["image_sha256"]), (image["pl_design"], image["image_sha256"]), "the design and the image of BRAM.6 to BRAM.10")
            self.assertEqual([par[k] for k in (3, 4, 5, 9, 15, 24, 25)], [int(image["params"][k], 16) for k in (3, 4, 5, 9, 15, 24, 25)])
            self.assertEqual(exp["console"][1], "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"]))
            self.assertIs(s1a_run.STAGES[name]["judge"], J.SETS[name])
            self.assertEqual((s1a_run.STAGES[name]["bramw"], s1a_run.STAGES[name]["known"]), ((step, index), st.DESIGN))

    def test_what_the_judge_is_given(self):
        import check_word
        import s1a_run
        k = s1a_run.known_for("bram_14_02")
        self.assertEqual((k["name"], k["as_stored"]["content"], len(k["as_stored"]["frames"]), k["table"], k["check_word"], k["cor1_in_s4_0"][:2]),
                         ("bram_b", "w19", 1280, table(), json.loads(check_word.MAP.read_text()), "0x"))
        self.assertEqual((k["census"], k["ram"]["halves"][119]["name"]), (CENSUS, DESIGN["ram"]["halves"][119]["name"]))
        self.assertEqual((s1a_run.known_for("bram_12_1")["as_stored"]["content"], sorted(s1a_run.known_for("bram_13_2")["registers_under_s2a"])), ("w0", ["COR0", "CTL0", "IDCODE", "STAT"]))
        exp = s1a_run.set_of("bram_13_1")
        self.assertEqual((exp["params"][23], exp["cor1"]["word"]), (k["cor1_in_s4_0"][2:], k["cor1_in_s4_0"][2:]))

    def test_the_dry_run(self):
        out = Path(scratch_dirs.mkdtemp(prefix="smdrybramw_"))
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "bram_13_2", "--out", str(out / "run00"), "--dry-run"], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip().splitlines()[-1]), (0, "Dry run: nothing was sent."), r.stdout[-400:] + r.stderr[-400:])
        self.assertIn("bram_b.bit", r.stdout)
        self.assertFalse((out / "run00").exists())


class AsStored(unittest.TestCase):
    """The frames a run is held to: the stored runs of the read side."""

    def test_the_stored_runs(self):
        cols = st.columns_with_cells(DESIGN, CENSUS, table())
        for content, step in ((bs.LOADED_WITH, 6), (bs.CONFIRMS, 8)):
            base = J.stored_base(content)
            self.assertEqual((base["content"], len(base["frames"]), base["from"]), (content, 1280, [f"evidence/bram_{step}_17A6/run0{k}" for k in range(3)]))
            words = bs.words_of(DESIGN, content)
            for half in (0, 37, 119):                     # the table and the content are what the stored frames have
                for i in range(1024):
                    for b in range(18):
                        far, w, bit, inv = place_of(table()[(half * 1024 + i) * 18 + b])
                        self.assertEqual(base["frames"][far][w] >> bit & 1, (words[half * 1024 + i] >> b & 1) ^ inv)
            for col in cols:
                for far in col:
                    self.assertEqual([base["frames"][far][w] >> 17 & 1 for w in TEN], [1] * 10)
        with self.assertRaisesRegex(ValueError, "no stored runs read the frames with the memories holding 'zero'"):
            J.stored_base("zero")
        self.assertEqual({J.stored_base(content)["die"] for content in (bs.LOADED_WITH, bs.CONFIRMS)}, {"0x160b5c163258854"}, "both of one die: the board's")

    def test_a_stored_run_that_does_not_stand(self):
        src = J.BASES[bs.CONFIRMS][0]
        for change, why in ((lambda d: (d / "run.json").write_text(json.dumps(dict(json.loads((d / "run.json").read_text()), verdict="FAIL"))), "is no passing run of BRAM.8"),
                            (lambda d: (d / "run.json").write_text(json.dumps(dict(json.loads((d / "run.json").read_text()), stage="bram_6_1"))), "is no passing run of BRAM.8"),
                            (lambda d: (d / "result.bin").write_bytes((d / "result.bin").read_bytes()[:-4] + b"\0\0\0\1"), "or its result is not the board's"),
                            (lambda d: (d / "result.bin").write_bytes((d / "result.bin").read_bytes() + b"\0"), "or its result is not the board's")):
            root = Path(scratch_dirs.mkdtemp(prefix="smbasebramw_"))
            for d in sorted(src.glob("run0[01]")):
                shutil.copytree(d, root / d.name)
            self.assertEqual(len(J.stored_base(bs.CONFIRMS, root)["frames"]), 896)
            J.stored_base.cache_clear()
            change(root / "run01")
            with self.assertRaisesRegex(ValueError, why):
                J.stored_base(bs.CONFIRMS, root)
        root = Path(scratch_dirs.mkdtemp(prefix="smbasebramw_"))                    # the same read stored twice, and one bit of one frame otherwise in the second
        shutil.copytree(src / "run00", root / "run00")
        shutil.copytree(src / "run00", root / "run01")
        J.stored_base.cache_clear()
        raw = bytearray((root / "run01" / "result.bin").read_bytes())
        stored = J.stored_base(bs.CONFIRMS, root)["frames"]
        far, frame = next((far, f) for far, f in sorted(stored.items()) if raw.count(__import__("struct").pack("<101I", *f)) == 1)
        at = raw.find(__import__("struct").pack("<101I", *frame))
        raw[at + 4 * 7] ^= 1
        (root / "run01" / "result.bin").write_bytes(raw)
        rec = json.loads((root / "run01" / "run.json").read_text())
        (root / "run01" / "run.json").write_text(json.dumps(dict(rec, board_crc32=f"{__import__('zlib').crc32(raw) & 0xFFFFFFFF:08x}")))
        J.stored_base.cache_clear()
        with self.assertRaisesRegex(ValueError, f"two stored reads have {far:#010x}, and not alike"):
            J.stored_base(bs.CONFIRMS, root)
        with self.assertRaisesRegex(ValueError, "no stored frame in"):
            J.stored_base(bs.CONFIRMS, Path(scratch_dirs.mkdtemp(prefix="smbasebramw_")))
        for said, why in (("0x0123456789abcde", r"do not name one die: \['0x0123456789abcde', '0x160b5c163258854'\]"), (None, r"do not name one die: \['0x160b5c163258854', 'None'\]")):
            root = Path(scratch_dirs.mkdtemp(prefix="smbasebramw_"))            # the stored runs are of two dies, or one does not say of which
            for d in sorted(J.BASES[bs.CONFIRMS][0].glob("run0[01]")):
                shutil.copytree(d, root / d.name)
            v = json.loads((root / "run01" / "verdict.json").read_text())
            (root / "run01" / "verdict.json").write_text(json.dumps(dict(v, pl=dict(v["pl"], die=said))))
            J.stored_base.cache_clear()
            with self.assertRaisesRegex(ValueError, why):
                J.stored_base(bs.CONFIRMS, root)
        root = Path(scratch_dirs.mkdtemp(prefix="smbasebramw_"))                # and none says
        shutil.copytree(J.BASES[bs.CONFIRMS][0] / "run00", root / "run00")
        v = json.loads((root / "run00" / "verdict.json").read_text())
        (root / "run00" / "verdict.json").write_text(json.dumps(dict(v, pl={k: x for k, x in v["pl"].items() if k != "die"})))
        J.stored_base.cache_clear()
        with self.assertRaisesRegex(ValueError, r"do not name one die: \['None'\]"):
            J.stored_base(bs.CONFIRMS, root)
        J.stored_base.cache_clear()

    def test_what_is_said_of_bit_5_on_the_board(self):
        """The map of the check bits has a word for every frame the runs read, as stored and with each cell turned over."""
        import check_word
        check = check_word.stored_map()
        for content, runs in ((bs.LOADED_WITH, [(12, 0), (12, 1), (13, 0), (13, 1), (13, 2)]), (bs.CONFIRMS, [(14, 0), (14, 7), (14, 14)])):
            frames = J.stored_base(content)["frames"]
            for step, index in runs:
                p = real(step, index)
                self.assertEqual({J.says_of_bit_5(check, frames, tuple(range(far, far + m)), set()) for far, m in p["reads"]}, {True}, (step, index))
                for c in p["cells"]:
                    self.assertIs(J.says_of_bit_5(check, frames, (c["address"], c["address"] + 1), {(c["address"], c["word"], c["bit"])}), True)
        self.assertIsNone(J.says_of_bit_5(check, frames, (0x00800100, 0x7FFFFFFF), set()), "a frame that is not stored: nothing is said")


class OnTheTwin(unittest.TestCase):
    """Whole runs, each on the twin over the made-up device."""

    def test_the_runs_pass_with_every_line_holding(self):
        for step, index in MADE_UP:
            r, v = clean(step, index)
            self.assertEqual((v["verdict"], v["problems"], r.violations, r.status), ("PASS", [], [], 1), (step, index))
            p, run, b = plan(step, index), v["run"], v["bit_5"]
            self.assertEqual((run["step"], run["run"], run["kind"], run["went_through"], run["lines"], run["lines_that_hold"], run["content"], run["writes"]),
                             (f"BRAM.{step}", index, st.kind_of(step, index), True, len(p["cells"]) or p["writes"], len(p["cells"]) or p["writes"], st.CONTENT[step], p["writes"]))
            self.assertEqual([(int(e[1]), int(e[2].removeprefix("far="), 16), e[3]) for e in r.written],
                             [(n + 1, far, f"words={2 * FRAME}") for n, (far, _) in enumerate(p["write_list"])], "the device was sent the writes of the list, each two frames")
            self.assertEqual((len(r.written), b["as_said"], run["bit_5_as_said"], b["nothing_said_of_records"], b["shown_after_records"]),
                             (p["writes"], True, True, [], b["said_to_show_after_records"]))
            self.assertEqual((v["pl"]["id"], v["pl"]["accesses"], v["pl"]["readings_unlike"], v["frames"]["states_read"], v["frames"]["frames_of_the_writes_readings_held"],
                              v["frames"]["bits_other"]), (f"{M.ID:#010x}", len(p["log"]), 0, len(p["states"]), 6 * p["writes"], 0))
            self.assertEqual(run["the_clock_stopped_for_a_write"], (step, index) == (13, 1))
            self.assertEqual(v["pl"].get("writes_with_the_clock_stopped"), 6 if (step, index) == (13, 1) else None)
        self.assertEqual([x["reads_turned_over"] for x in clean(14, 0)[1]["frames"]["turned_over"]], [True] * 4, "the last cell of each pair, while the frames were read")
        self.assertEqual([(x["state"], x["reads_turned_over"]) for x in clean(13, 0)[1]["frames"]["turned_over"]], [(1, True)])
        self.assertEqual(clean(12, 1)[1]["frames"]["turned_over"], [])

    def test_bit_5_shows_where_a_cell_stands_turned_over(self):
        """The made-up check fits the upper row as loaded: there a read raises the bit only where a bit stands turned."""
        _, v = clean(13, 0)
        p = plan(13, 0)
        shows = set(v["bit_5"]["said_to_show_after_records"])
        upper = [w for w in v["writes"] if int(w["address"], 16) < 0x00C00000]
        self.assertEqual(len(upper), 4)
        for w in upper:
            a, b, sent, c, stat = w["records"]
            self.assertEqual([i in shows for i in (a, b, sent, c, stat)], [w["turns_it"] == "back"] * 2 + [False, w["turns_it"] == "over", False])
        lower = [w for w in v["writes"] if int(w["address"], 16) >= 0x00C00000]
        self.assertEqual([[i in shows for i in w["records"]] for w in lower], [[True, True, False, True, False]] * 2, "the lower row's check never fits")
        first = 1 + 5
        in_state = [[i for i in range(len(v["records"])) if v["records"][i]["state"] == s and v["records"][i]["kind"] != "write" and isinstance(v["records"][i]["op"], int)]
                    for s in range(3)]
        cell = p["cells"][0]
        of_cell = [i for i in in_state[1] if 0 <= cell["address"] - int(v["records"][i]["far"], 16) < v["records"][i]["frames"]]
        self.assertEqual(len(of_cell), 1)
        self.assertEqual((in_state[0][0], sorted(shows & set(in_state[1])) == sorted(set(of_cell) | (shows & {i + len(p["reads"]) + 5 for i in shows & set(in_state[0])})), True),
                         (first, True, True))
        self.assertIn(of_cell[0], shows)
        self.assertNotIn(of_cell[0] - len(p["reads"]) - 5, shows, "the same read in the state before, the cell as loaded")
        v = judged(13, 0, M.Run(plan(13, 0), checked=False))
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"], v["bit_5"]["shown_after_records"], v["bit_5"]["shown_where_it_was_said_not_to"]), ("PASS", False, [], []))
        self.assertEqual(v["bit_5"]["not_shown_where_it_was_said"], v["bit_5"]["said_to_show_after_records"])
        v = judged(14, 1, M.Run(plan(14, 1), "wbit5@5"))
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"], len(v["bit_5"]["shown_where_it_was_said_not_to"])), ("PASS", False, 1), "after the transfer of a write it is said of none")
        b = clean(14, 0)[1]["bit_5"]["by_the_frames_read"]
        self.assertEqual((b["records"], b["not_as_they_say"], b["nothing_said_of"]), (3 * 7 + 3 * 64, [], []))

    def test_the_table_of_cells(self):
        for step, index in ((13, 0), (13, 1), (14, 0), (14, 1)):
            p, (_, v) = plan(step, index), clean(step, index)
            for n, (row, c) in enumerate(zip(v["table"], p["cells"])):
                self.assertEqual((row["half"], row["name"], row["index"], row["bit_of_word"], row["parity"], row["address"], row["holds"], row["follows"], row["port_b_shows_it"]),
                                 (c["half"], c["name"], c["index"], c["bit_of_word"], c["parity"], f"{c['address']:#010x}/{c['word']}/{c['bit']}", c["loaded"], True, c["port_b"]["shows"]))
                self.assertEqual(row["writes"], [p["schedule"].index((n, False)), p["schedule"].index((n, True))])
                b = c["bit_before"]
                self.assertEqual([(x["before"], x["after"]) for x in row["bit"]], [(b, 1 - b), (1 - b, b)])
                read = row["the_design_read"]
                self.assertEqual(read["A"], [{"readings": 1, "value": c["loaded"]}, {"readings": 1, "value": 1 - c["loaded"]}, {"readings": 1, "value": c["loaded"]}])
                self.assertEqual(read["B"], read["A"] if c["port_b"]["shows"] else [{"readings": 0, "value": None}] * 3)
            self.assertEqual([(w["cell"], w["turns_it"]) for w in v["writes"]], [(n, "back" if back else "over") for n, back in p["schedule"]])
            self.assertEqual((v["run"]["cells"], v["run"]["cells_that_follow"], v["run"]["memories"]), (len(p["cells"]), len(p["cells"]), list(dict.fromkeys(c["name"] for c in p["cells"]))))
        self.assertTrue(any(not c["port_b"]["shows"] for k in (0, 1) for c in plan(14, k)["cells"]) and any(c["parity"] and c["port_b"]["shows"] for k in (0, 1) for c in plan(14, k)["cells"]))

    def test_the_table_of_frames_sent_back(self):
        for index in (0, 1):
            p, (_, v) = plan(12, index), clean(12, index)
            self.assertEqual(v["table"], [{"frame": f"{w['address']:#010x}", "the_frame_after": f"{w['next']:#010x}", "write": e, "records": [x for x in v["writes"][e]["records"]],
                                           "whole": True, "the_three_readings_alike_and_as_stored": True, "as_it_was": True} for e, w in enumerate(p["write"])])
            self.assertEqual([w["flip"] for w in v["writes"]], [None] * p["writes"])
            self.assertNotIn("cells", v["run"])
        v = judged(12, 1, M.Run(plan(12, 1), "wother@2"))
        self.assertEqual(([row["as_it_was"] for row in v["table"]], [row["the_three_readings_alike_and_as_stored"] for row in v["table"]]), ([False] * 4, [True, False, False, False]))

    def test_the_second_frame_of_a_stream(self):
        p, (r, v) = plan(13, 2), clean(13, 2)
        c = p["cells"][0]
        was, holds = c["bit_before"], c["loaded"]
        self.assertEqual((v["run"]["the_second_frame_of_a_stream"], v["pl"]["the_second_frame"]),
                         ("not written", {"readings_that_tell": 11, "readings_unlike_what_they_are_if_it_is_not_written": 0, "readings_unlike_what_they_are_if_it_is_written": 11}))
        row = v["table"][0]
        self.assertEqual((row["follows"], row["the_second_frame_of_a_stream"], row["writes"], [(x["before"], x["after"]) for x in row["bit"]]),
                         (True, "not written", [0, 1, 2, 3], [(was, was), (was, was), (was, 1 - was), (1 - was, was)]))
        self.assertEqual([x["value"] for x in row["the_design_read"]["A"]], [holds, holds, holds, 1 - holds, holds])
        self.assertEqual([w["names"] for w in v["writes"]], [[{"frame": "the one after it", "word": c["word"], "bit": c["bit"]}]] * 2 + [[]] * 2)
        self.assertEqual([(w["c_is_what_was_sent"], w["c_is_what_was_sent_but_for_bits_named"]) for w in v["writes"]], [(False, True)] * 2 + [(True, True)] * 2)
        self.assertEqual([(x["state"], x["reads_turned_over"]) for x in v["frames"]["turned_over"]], [(3, True)])
        # a device that writes the second frame too: the other answer, and as good a run
        v = judged(13, 2, r2 := M.Run(p, "wpad@1,wpad@2"))
        row = v["table"][0]
        self.assertEqual((v["verdict"], r2.status, v["run"]["the_second_frame_of_a_stream"], row["follows"], [(x["before"], x["after"]) for x in row["bit"]]),
                         ("PASS", 1, "written", True, [(was, 1 - was), (1 - was, was), (was, 1 - was), (1 - was, was)]), v["problems"][:3])
        self.assertEqual([x["value"] for x in row["the_design_read"]["A"]], [holds, 1 - holds, holds, 1 - holds, holds])
        self.assertEqual(([(x["state"], x["reads_turned_over"]) for x in v["frames"]["turned_over"]], v["bit_5"]["as_said"]), ([(1, True), (3, True)], True))
        self.assertEqual([(w["c_is_what_was_sent"], w["c_is_what_was_sent_but_for_bits_named"]) for w in v["writes"]], [(True, True)] * 4)
        # one that writes it once and not again fits neither
        v = judged(13, 2, M.Run(p, "wpad@1"))
        self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream"], v["table"][0]["follows"]), ("FAIL", None, False))
        self.assertTrue(has(v, "the readings of the design fit neither answer: "), v["problems"][:2])
        self.assertEqual([x for x in v["problems"] if x.startswith("PL access")], [], "and no reading is listed as unlike one of them")
        # one whose cell does not follow the write that checks: neither
        v = judged(13, 2, M.Run(p, "wdeaf@3"))
        self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream"], v["table"][0]["follows"]), ("FAIL", None, False))
        self.assertTrue(has(v, "the readings of the design fit neither answer: "), v["problems"][:2])
        # and a run that never came to the question has none
        v = judged(13, 2, M.Run(p, "hdisturb@1"))
        self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream"]), ("FAIL", None))
        self.assertTrue(has(v, "the run did not come to a reading that tells whether the second frame of a stream is written"), v["problems"][:3])

    def test_what_a_write_may_do_instead(self):
        c0, c14 = plan(13, 0)["cells"][0], plan(14, 0)["cells"]
        for step, index, fault, status, said in (
                (13, 0, "wignored@1", 0xB42, f"write 0: the bit at the place reads {c0['bit_before']} after it; it was to be turned over to {1 - c0['bit_before']}"),
                (13, 0, "wdeaf@1", 0xA0A, "(state 1, after write 0): a word reads "),
                (14, 0, "wdeaf@9", 0xA0A, "(state 1, after write 8): "),
                (13, 0, "wram@2", 0xA0A, "(state 2, after write 1): the words that differ from the content reads 0x1; by the content and the writes before, it is 0x0"),
                (12, 0, "wram@1", 0xA0A, "(state 1, after write 0): the words that differ from the content reads 0x1; by the content and the writes before, it is 0x0"),
                (13, 0, "wother@1", 0xB42, f"write 0: reading C (record 18) has {c0['address']:#010x} other than it must be in 1 bit(s), word 3 bit 16"),
                (13, 0, "wnext@3", 0xB42, "write 2: reading C (record 37) has 0x00800185 other than it must be in 1 bit(s), word 3 bit 16"),
                (12, 1, "wother@2", 0xB42, "write 1: reading C (record 26) has 0x00c00102 other than it must be in 1 bit(s), word 3 bit 16"),
                (13, 1, "wstat@2", 0xB43, "STAT after the write was not STAT before the first state"),
                (13, 0, "winit@2", 1, "an edge of INIT is recorded in INT_STS"),
                (14, 0, "wreset@3", 1, "the design began again, or its clock is not the one it had"),
                (13, 0, "wctl0@2", 1, "CTL0 reads 0x00000511; it read 0x00000501 before"),
                (13, 0, "wfar@1", 1, "differs in 1 bit(s) from what the read side stored, and no write has left them turned over"),
                (12, 0, "plid", 0xA02, "the run did not complete: status 0xa02 (the identification register)")):
            p = plan(step, index)
            v = judged(step, index, r := M.Run(p, fault))
            self.assertEqual((v["verdict"], r.status), ("FAIL", status), fault)
            self.assertTrue(has(v, said), (fault, v["problems"][:4]))
            if status != 1:
                self.assertLess(v["run"]["lines_that_hold"], v["run"]["lines"])
                self.assertFalse(v["run"]["went_through"])
        self.assertEqual(judged(14, 0, M.Run(plan(14, 0), "wpad@3"))["verdict"], "PASS", "a second frame that is written as it was read shows nowhere")
        v = judged(14, 0, M.Run(plan(14, 0), "wdeaf@9"))
        self.assertEqual([row["follows"] for row in v["table"]], [n < 4 for n in range(32)], "the four before it followed; the fifth read as it was though its bit reads turned over")
        self.assertEqual((v["table"][4]["bit"][0], v["table"][4]["the_design_read"]["A"][1]["value"]),
                         ({"write": 8, "before": c14[4]["bit_before"], "after": 1 - c14[4]["bit_before"]}, c14[4]["loaded"]))

    def test_readback_crc_enabled_and_nothing_is_written(self):
        v = judged(13, 0, r := M.Run(plan(13, 0), env={"SM_CREG": "cor1:f0000100"}))
        self.assertEqual((v["verdict"], r.status, r.written), ("FAIL", 0xB44, []))
        self.assertTrue(has(v, "RBCRC_EN IS SET in COR1") and has(v, "COR1 reads 0xf0000100; it read 0xf0000000 before"), v["problems"])

    def test_what_the_design_says_of_itself(self):
        _, v = clean(13, 1)
        pl = v["pl"]
        self.assertEqual((pl["die"], pl["counter_stood"], pl["an_output_moved_in"] >= 0, pl["readings_held"] < pl["readings"]), (M.DIE, 0, True, True))
        self.assertEqual(pl["die"], f"{0x00545749 << 32 | 0x4E495754:#017x}", "the high word and the low, as the read side's verdicts have the number")
        stops = [x for x in pl["the_state"] if x["when"] == "before a write, the clock stopped"]
        self.assertEqual(([x["the_clock_stopped"] for x in stops], [(x["state"], x["after_write"]) for x in stops]), ([True] * 6, [(1, None), (2, None), (2, 1), (2, 2), (2, 3), (2, 4)]))
        self.assertFalse(any(x["the_clock_stopped"] for x in pl["the_state"] if x["when"] != "before a write, the clock stopped"))
        self.assertEqual(len(pl["outputs"]), 6 + 3, "what the design recorded of its outputs after each write and after the frames of each state")
        self.assertEqual((v["registers_held_to"], {n: x["alike"] for n, x in v["registers_beside_s2a"].items()}),
                         ({"IDCODE": "0x13722093", "CTL0": "0x00000501", "COR1": "0xf0000000"}, {"STAT": False, "COR0": False}))


class Tampered(unittest.TestCase):
    """A clean run's words with one thing changed."""

    def test_a_frame_of_a_state(self):
        p = plan(13, 0)
        far = p["write"][0]["next"]
        n_read, j = next((i, far - f) for i, (f, n) in enumerate(p["reads"]) if f <= far < f + n)
        at = lambda r: r.at(1 + 5 + n_read, DATA + FRAME * (j + 1) + 7)                              # noqa: E731
        v = tampered(13, 0, lambda w, r: w.__setitem__(at(r), w[at(r)] ^ 8))
        self.assertTrue(has(v, f"state 0: the frame {far:#010x} differs in 1 bit(s) from what the read side stored"), v["problems"][:3])
        self.assertEqual((v["frames"]["other_than_they_must_be"], v["frames"]["bits_other"]), ([{"state": 0, "frame": f"{far:#010x}", "bits": 1, "listed": [{"word": 7, "bit": 3}]}], 1))
        v = tampered(12, 0, lambda w, r: w.__setitem__(r.at(1 + 5 + 2, DATA + FRAME + 9), w[r.at(1 + 5 + 2, DATA + FRAME + 9)] ^ 1))
        self.assertEqual((v["verdict"], [row["as_it_was"] for row in v["table"]], [row["the_three_readings_alike_and_as_stored"] for row in v["table"]]), ("FAIL", [False], [True]),
                         "a frame the run read is not afterwards what it was before")
        r0, _ = clean(12, 0)
        p12, stored = plan(12, 0), M.base("w0")
        beside = p12["reads"][6][0]                       # a frame the run reads and does not write
        self.assertNotIn(beside, [x for w in p12["write"] for x in (w["address"], w["next"])])
        other = dict(stored, frames={far: tuple(x ^ (far == beside and n == 9) for n, x in enumerate(f)) for far, f in stored["frames"].items()})
        v = judged(12, 0, r0, kn=M.known(12, as_stored=other))
        self.assertEqual((v["verdict"], v["frames"]["bits_other"], [row["as_it_was"] for row in v["table"]], [row["the_three_readings_alike_and_as_stored"] for row in v["table"]]),
                         ("FAIL", 2, [False], [True]), "the same in both states, and not what the read side stored")
        short = dict(stored, frames={far: f for far, f in stored["frames"].items() if far != beside})
        words = list(r0.words)
        words[r0.at(1 + 5 + 6, DATA + FRAME + 9)] ^= 1
        v = judged(12, 0, r0, words=words, kn=M.known(12, as_stored=short))
        self.assertEqual((v["verdict"], v["frames"]["bits_other"], [row["as_it_was"] for row in v["table"]]), ("FAIL", 0, [False]),
                         "a frame the read side did not store, and not afterwards what it was before")

    def test_the_bit_turned_over_reads_as_it_was_in_the_state(self):
        p, (r0, v0) = plan(13, 0), clean(13, 0)
        c = p["cells"][0]
        x, j = next((x, c["address"] - int(x["far"], 16)) for x in v0["records"] if x["state"] == 1 and isinstance(x.get("op"), int) and 0 <= c["address"] - int(x["far"], 16) < 3)
        at = r0.at(x["index"], DATA + FRAME * (j + 1) + c["word"])
        self.assertEqual(r0.words[at] >> c["bit"] & 1, 1 - c["bit_before"], "the record and the word are the ones meant")
        v = tampered(13, 0, lambda w, r: w.__setitem__(at, w[at] ^ 1 << c["bit"]))
        self.assertTrue(has(v, f"state 1: the bit turned over ({c['address']:#010x}, word {c['word']}, bit {c['bit']}) reads as it was"), v["problems"])
        self.assertEqual([x["reads_turned_over"] for x in v["frames"]["turned_over"]], [False])

    def test_readings_of_a_write(self):
        p, (r0, v0) = plan(14, 0), clean(14, 0)
        w = v0["writes"][5]
        c = p["cells"][w["cell"]]
        a, b, sent, c_, stat = w["records"]
        for rec, name, frame in ((a, "A", 0), (c_, "C", 1)):
            at = r0.at(rec, DATA + FRAME * (frame + 1) + 60)
            v = tampered(14, 0, lambda words, r: words.__setitem__(at, words[at] ^ 1 << 30))
            self.assertTrue(has(v, f"write 5: reading {name} (record {rec}) has {c['address'] + frame:#010x} other than it must be in 1 bit(s), word 60 bit 30 the first"), v["problems"][:3])
        at = r0.at(b, DATA + FRAME + c["word"])
        v = tampered(14, 0, lambda words, r: words.__setitem__(at, words[at] ^ 1 << c["bit"]))
        self.assertTrue(has(v, "write 5: the bit at the place reads "), v["problems"][:4])
        self.assertFalse(v["table"][w["cell"]]["follows"])

    def test_a_frame_sent_back_is_as_it_was_only_if_all_of_it_holds(self):
        p, (r0, v0) = plan(12, 0), clean(12, 0)
        held = [h for (kind, _, _), h in zip(p["entries"], p["held"]) if kind != A_MARK]
        last = 1 + max(i for i, h in enumerate(held) if h is not None and h["what"] == "the words that differ from the content")
        where = r0.hb - 2 * (len(p["log"]) - last) + 1
        v = tampered(12, 0, lambda w, r: w.__setitem__(where, 1))
        self.assertEqual((v["verdict"], v["table"][0]["as_it_was"], v["table"][0]["the_three_readings_alike_and_as_stored"]), ("FAIL", False, True),
                         "the design found a word changed after the frames of the last state")
        a = v0["writes"][0]["records"][0]
        at = r0.at(a, DATA + FRAME + 33)
        v = tampered(12, 0, lambda w, r: w.__setitem__(at, w[at] ^ 2))
        self.assertEqual((v["table"][0]["as_it_was"], v["table"][0]["the_three_readings_alike_and_as_stored"], v["table"][0]["whole"]), (False, False, False), "reading A is not what was stored")

    def test_a_cell_whose_bit_is_not_what_the_table_says(self):
        """A device on which one cell reads inverted, held to a table that says it does not: the writes are whole and
        the design reads the cell turned over and back — and the bit at its place is not what the table says."""
        p = plan(13, 0)
        c = p["cells"][0]
        r = M.Run(p, shows=M.places(inverted={c["cell"]}), checked=False)
        v = judged(13, 0, r)
        row = v["table"][0]
        self.assertEqual((r.status, v["verdict"], [x["follows"] for x in v["table"]], [x["whole"] for x in v["writes"]]), (1, "FAIL", [False, True, True], [True] * 6))
        self.assertEqual(([(x["before"], x["after"]) for x in row["bit"]], [x["value"] for x in row["the_design_read"]["A"]]),
                         ([(1 - c["bit_before"], c["bit_before"]), (c["bit_before"], 1 - c["bit_before"])], [c["loaded"], 1 - c["loaded"], c["loaded"]]))
        self.assertTrue(has(v, f"write 0: the bit at the place reads {1 - c['bit_before']} before it; by the table, the content and the writes before, it is {c['bit_before']}"))

    def test_each_thing_a_cell_must_do_to_follow(self):
        p, (r0, v0) = plan(13, 0), clean(13, 0)
        held = [h for (kind, _, _), h in zip(p["entries"], p["held"]) if kind != A_MARK]
        for what, port in (("a word", "A"), ("a word of port B", "B")):
            for after, at_row in ((None, 0), (0, 1), (1, 2)):
                at = 1 + next(i for i, h in enumerate(held) if h is not None and h.get("cell") == 0 and h["what"] == what and h["after_write"] == after)
                bit = p["cells"][0]["bit_of_word"] if port == "A" else p["cells"][0]["port_b"]["bit"]
                where = r0.hb - 2 * (len(p["log"]) - at) + 1
                self.assertEqual(r0.words[where - 1] & ~3, int(M.DESIGN["base"], 16) + int(M.DESIGN["registers"]["DATA"]["offset"], 16), "the log's entry of that reading")
                v = tampered(13, 0, lambda w, r: w.__setitem__(where, w[where] ^ 1 << bit))
                self.assertEqual((v["verdict"], v["table"][0]["follows"], v["table"][0]["the_design_read"][port][at_row]["value"]),
                                 ("FAIL", False, [c := p["cells"][0]["loaded"], 1 - c, c][at_row] ^ 1), (what, after))
                self.assertTrue(has(v, f"PL access {at} (state {0 if after is None else 1 if after == 0 else 2}" + ("" if after is None else f", after write {after}") + f"): {what} reads "))
        v = tampered(13, 0, lambda w, r: w.__setitem__(r.at(v0["writes"][0]["records"][4], 2), 0x40))
        self.assertEqual(v["verdict"], "FAIL")

    def test_the_counter_and_the_state(self):
        p, (r0, _) = plan(13, 1), clean(13, 1)
        held = [h for (kind, _, _), h in zip(p["entries"], p["held"]) if kind != A_MARK]
        counters = [1 + i for i, h in enumerate(held) if h is not None and h["what"] == "the counter"]
        where = lambda at: r0.hb - 2 * (len(p["log"]) - at) + 1                                      # noqa: E731
        v = tampered(13, 1, lambda w, r: w.__setitem__(where(counters[1]), w[where(counters[0])]))
        self.assertTrue(has(v, f"PL access {counters[1]}: the counter read {r0.words[where(counters[0])]:#010x} twice running"), v["problems"])
        self.assertEqual(v["pl"]["counter_stood"], 1)
        # how far the counter may go on between two readings: the bound, one more, and over the end of its 32 bits
        self.assertEqual((len(counters), r0.words[where(counters[1])] - r0.words[where(counters[0])] < 1000), (2 * len(p["states"]) + p["writes"], True))

        def on_by(first: int, more: int):
            def change(w, r):
                for n, at in enumerate(counters):
                    w[where(at)] = (w[where(at)] + first + (more if n else 0)) % 2 ** 32
            return change
        step = r0.words[where(counters[1])] - r0.words[where(counters[0])]
        v = tampered(13, 1, on_by(0, J.COUNTER_STEP_MAX - step))
        self.assertEqual((v["verdict"], v["pl"]["counter_largest_step"]), ("PASS", J.COUNTER_STEP_MAX))
        v = tampered(13, 1, on_by(0, J.COUNTER_STEP_MAX - step + 1))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual([x for x in v["problems"] if "the counter" in x], [
            f"PL access {counters[1]}: the counter read {r0.words[where(counters[0])]:#010x} and then {r0.words[where(counters[0])] + J.COUNTER_STEP_MAX + 1:#010x}, more than {J.COUNTER_STEP_MAX} on: "
            "the design began again, or its clock is not the one it had"])
        v = tampered(13, 1, on_by(2 ** 32 - r0.words[where(counters[0])] - 5, J.COUNTER_STEP_MAX - step))
        self.assertEqual((v["verdict"], v["pl"]["counter_first"], int(v["pl"]["counter_last"], 16) < 2 ** 27), ("PASS", "0xfffffffb", True), "the counter went round, and went on")
        # the bound against what the board took: the frames of a run of BRAM.6, and a state of it with its fill and all its checks
        took = [[int(x, 16) for x in s["counter"]] for s in json.loads((J.BASES[bs.LOADED_WITH][0] / "run00" / "verdict.json").read_text())["memory"]["states"]]
        frames_took, between = took[0][1] - took[0][0], took[1][0] - took[0][1]
        self.assertEqual((frames_took, between, len(real(12, 0)["reads"])), (19055568, 17523363, 172))
        self.assertLess(s4_judge.COUNTER_STEP_MAX, frames_took, "the stage's own bound is below what the frames of a run of BRAM.12 take")
        self.assertGreater(J.COUNTER_STEP_MAX, frames_took + between)
        self.assertEqual(J.COUNTER_STEP_MAX, 1 << 26, "the bound S4.4 had for a pass over frames")
        for s, k in EVERY:                                # and no step of a list is longer than the frames of a state or one write, with the checks after it
            marks = 0
            for (kind, _, value), h in zip(real(s, k)["entries"], real(s, k)["held"]):
                if kind == A_MARK and value != MARK_END:
                    marks += 1
                elif h is not None and h["what"] == "the counter":
                    self.assertLessEqual(marks, 1, (s, k))
                    marks = 0
            self.assertEqual(marks, 0, (s, k))
        stop = 1 + next(i for i, h in enumerate(held) if h is not None and h["what"] == "the state, the clock stopped")
        v = tampered(13, 1, lambda w, r: w.__setitem__(where(stop), bs.DIE_READ))
        self.assertTrue(has(v, f"PL access {stop} (state 1): the state, the clock stopped reads 0x4; by the content and the writes before, it is 0x6"), v["problems"])
        self.assertTrue(has(v, "the clock of the memories read as stopped before 5 of the run's 6 writes"))
        moved = 1 + next(i for i, h in enumerate(held) if h is not None and h["what"] == "the state" and h.get("when") == "after a write")
        v = tampered(13, 1, lambda w, r: w.__setitem__(where(moved), w[where(moved)] | bs.MOVED))
        self.assertEqual((v["verdict"], v["pl"]["an_output_moved_in"] >= 1), ("PASS", True), "an output that moved is told, and fails nothing")

    def test_an_edge_of_init_before_the_run(self):
        v = tampered(13, 0, lambda w, r: w.__setitem__(10, w[10] | 1))
        self.assertTrue(has(v, "already records an edge of INIT"), v["problems"])
        self.assertFalse(has(v, "that was not there before the run"), "what stood before is no edge of the run")

    def test_bit_5_not_as_the_frames_say(self):
        r, v0 = clean(12, 0)
        quiet = next(i for i in range(6, 6 + len(plan(12, 0)["reads"])) if i not in v0["bit_5"]["shown_after_records"])
        v = tampered(12, 0, lambda w, r: w.__setitem__(r.at(quiet, FARBLK + 7), w[r.at(quiet, FARBLK + 7)] | SEU))
        self.assertEqual((v["bit_5"]["by_the_frames_read"]["not_as_they_say"], v["bit_5"]["shown_where_it_was_said_not_to"], v["bit_5"]["as_said"]), ([quiet], [quiet], False))


class NotTheStepsOwn(unittest.TestCase):
    def test_the_run_of_another_number(self):
        r, _ = clean(14, 0)
        v = judged(14, 1, r)
        self.assertEqual(v["verdict"], "FAIL")
        for said in ("the list of reads is not the one the step has for this run", "the list of accesses is not the one the step has for this run",
                     "the write block is not the one the step has for this run"):
            self.assertTrue(has(v, said), said)
        r, _ = clean(13, 0)
        v = J.judge_run(r.words, M.known(13), r.planned, 13, 1)
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this run"))
        self.assertTrue(has(J.judge_run(r.words, M.known(13), r.planned, 12, 0), "the run makes 6 write(s); the step makes 1"))
        self.assertEqual((J.SETS["bram_13_0"].judge(r.words, M.known(13), r.planned), J.SETS["bram_13_1"].judge(r.words, M.known(13), r.planned)["verdict"]),
                         (clean(13, 0)[1], "FAIL"), "a set judges its own run")
        self.assertEqual(J.halves_in([0x5, 0x80000000, 0, 0x2]), [0, 2, 63, 97])

    def test_a_block_that_allows_more(self):
        p = plan(13, 0)
        c = p["cells"][0]
        more = st4.write_block([w["address"] for w in p["write"]], p["places"][:1] + [(c["address"], c["word"] + 1, 1)] + p["places"][1:], p["write_list"])
        v = judged(13, 0, r := M.Run(p, wblk=more))
        self.assertEqual((r.status, v["verdict"]), (1, "FAIL"))
        self.assertTrue(has(v, "the write block is not the one the step has for this run: its addresses, the bits of its cells and no other"))

    def test_a_run_that_may_write_another_register(self):
        p = plan(12, 0)
        v = judged(12, 0, M.Run(p, w19=p["may_write"] | 1 << 16))
        self.assertTrue(has(v, "the run's word of what it may write is 0x00010010; the step writes 0x00000010"), v["problems"])

    def test_words_for_the_registers_that_were_not_read(self):
        r, _ = clean(13, 0)
        for change, said in (({"registers_under_s2a": dict(M.known(13)["registers_under_s2a"], CTL0="0x00000401")}, "the CTL0 word the run was given is 00000501; what was read before is 0x00000401"),
                             ({"cor1_in_s4_0": "0x00000000"}, "the COR1 word the run was given is f0000000; what was read before is 0x00000000"),
                             ({"cor1_in_s4_0": None}, "what the registers read in S3.0 and S4.0 was not given")):
            self.assertTrue(has(judged(13, 0, r, kn=M.known(13, **change)), said), said)

    def test_what_is_not_given(self):
        r, _ = clean(13, 0)
        full = M.known(13)
        for without, said in (("table", "the design's record, the census, or the table of BRAM.7 was not given"), ("ram", "the design's record, the census, or the table of BRAM.7 was not given"),
                              ("as_stored", "the frames the read side stored with the memories holding w0 were not given"),
                              ("check_word", "the map of the check bits was not given: nothing can be said of bit 5")):
            v = judged(13, 0, r, kn={k: x for k, x in full.items() if k != without})
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(has(v, said), (without, v["problems"][:3]))
        short = M.base("w0")
        gone = plan(13, 0)["write"][1]["address"]
        v = judged(13, 0, r, kn=M.known(13, as_stored=dict(short, frames={far: f for far, f in short["frames"].items() if far != gone})))
        self.assertTrue(has(v, f"state 0: the read side did not store {gone:#010x}") and v["verdict"] == "FAIL", v["problems"][:3])
        self.assertEqual((v["frames"]["frames_of_the_writes_readings_held"], clean(13, 0)[1]["frames"]["frames_of_the_writes_readings_held"]), (36 - 6, 36))
        self.assertIs(judged(13, 0, r, kn={k: x for k, x in full.items() if k != "check_word"})["bit_5"]["as_said"], False, "where nothing was said, nothing is as said")
        quiet = judged(13, 0, M.Run(plan(13, 0), checked=False), kn={k: x for k, x in full.items() if k != "check_word"})["bit_5"]
        self.assertEqual((quiet["shown_after_records"], quiet["as_said"]), ([], False), "nor where the bit showed after no record")
        v = judged(13, 0, r, kn=M.known(13, as_stored=M.base("w19")))
        self.assertTrue(has(v, "the frames the read side stored with the memories holding w0 were not given"), "the frames of another content are not the run's")
        v = judged(13, 0, r, kn=M.known(13, table=array("q", M.table()[:-1])))
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError: a table of 2303 places"))
        self.assertEqual(J.judge_run(r.words, None, r.planned, 13, 0)["verdict"], "FAIL")
        self.assertEqual(J.judge_run(r.words[:40], M.known(13), r.planned, 13, 0)["verdict"], "INVALID")

    def test_records_of_which_nothing_can_be_said_are_listed(self):
        r, v0 = clean(12, 0)
        partial = dict(M.check_map())
        partial["columns"] = [None if place == 32 * 4 + 17 else c for place, c in enumerate(partial["columns"])]      # one of the ten places: in every frame
        v = judged(12, 0, r, kn=M.known(12, check_word=partial))
        b = v["bit_5"]
        self.assertEqual((v["verdict"], b["as_said"], b["shown_where_it_was_said_not_to"], b["not_shown_where_it_was_said"]), ("PASS", True, [], []))
        self.assertEqual((b["said_to_show_after_records"], len(b["nothing_said_of_records"])), ([], 2 * 12 + 3), "every read of the run, and the readings A, B and C of its write")
        self.assertEqual(b["shown_where_nothing_was_said"], v0["bit_5"]["shown_after_records"])
        self.assertEqual(b["by_the_frames_read"]["nothing_said_of"], b["nothing_said_of_records"])

    def test_a_table_that_has_two_cells_in_each_other_s_places(self):
        """The judge makes the plan from the table it is given: a table with two cells exchanged gives other lists, and
        a run made by the right one is not the step's."""
        p = plan(13, 0)
        a = p["cells"][0]
        t = array("q", M.table())
        i = (a["half"] * M.WORDS + a["index"]) * M.WIDTH + a["bit_of_word"]
        j = i + 1 if a["bit_of_word"] + 1 < M.WIDTH else i - 1
        t[i], t[j] = t[j], t[i]
        r, _ = clean(13, 0)
        v = judged(13, 0, r, kn=M.known(13, table=t))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the write block is not the one the step has for this run") or has(v, "the list of accesses is not the one the step has for this run"))


class TheCommand(unittest.TestCase):
    def test_it_judges_a_stored_result(self):
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smcmdbramw_"))
        r, _ = clean(12, 0)
        (tmp / "result.bin").write_bytes(b"".join(w.to_bytes(4, "little") for w in r.words))
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramw_judge.py"), str(tmp / "result.bin"), "bram_12_0"], capture_output=True, text=True)
        v = json.loads(done.stdout)
        self.assertEqual((done.returncode, v["verdict"] in ("FAIL", "INVALID")), (1, True), "a run of the made-up device is not the board's run")
        for args, code, said in (([str(tmp / "result.bin"), "bram_12_2"], 2, "bramw_judge.py <result.bin> <set>"), ([str(tmp / "none.bin"), "bram_12_0"], 2, "the result cannot be read"),
                                 ([], 2, "judges a stored result as that set")):
            done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramw_judge.py"), *args], capture_output=True, text=True)
            self.assertEqual(done.returncode, code)
            self.assertIn(said, done.stdout)
        (tmp / "odd.bin").write_bytes(b"\0" * 7)
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramw_judge.py"), str(tmp / "odd.bin"), "bram_12_0"], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (2, "the result is not a whole number of words"))


if __name__ == "__main__":
    unittest.main()
