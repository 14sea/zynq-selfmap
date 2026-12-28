"""The search and the two steps after it (BRAM.16, BRAM.17, BRAM.14 made again) on the host — docs/bram_plan.md, sections
48 and 53: the stretch and its gap as the table gives them, the lists, the sets, and the judge of a run on the twin over
the made-up device of tests/bramp_made_up.py, whose gap has as many bits as the board's and its one at another number."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from array import array
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramp_judge as J  # noqa: E402
import bramp_made_up as M  # noqa: E402
import bramb_states  # noqa: E402
import bramp_states as st  # noqa: E402
import bramw_judge  # noqa: E402
import bramw_made_up as W  # noqa: E402
import bramw_states  # noqa: E402
import s2_2_shares  # noqa: E402
import s4_1_states as st4  # noqa: E402
import s4_block2  # noqa: E402
import s4_block3  # noqa: E402
import scratch_dirs  # noqa: E402
from bramp_made_up import FOUND, GAP, K_ONE, clean, judged, once, plan  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES  # noqa: E402
from s4_judge import DATA, FARBLK  # noqa: E402

FRAME = 101
DESIGN = json.loads(st.DESIGN.read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
SEARCH = st.SEARCH
OWN = {"low": K_ONE, "high": K_ONE + 3}                   # what a search finds where the memory on the high side has a bit of its own (bramp_made_up.gates)
MADE_UP = [(17, 0), (17, 1), (17, 2), (14, 0), (14, 1)]


def table():
    return once("the stored table of BRAM.7", lambda: st.stored_table(DESIGN))


place_of = st.place_of


def stored() -> dict:
    return once("the frames BRAM.6 stored", lambda: bramw_judge.stored_base(st.CONTENT[SEARCH]))


def real(index: int) -> dict:
    return once(("the plan of the board's search", index), lambda: st.plan_of(SEARCH, index, DESIGN, CENSUS, table(), frames=stored()["frames"]))


def has(v: dict, text: str) -> bool:
    return any(text in p for p in v["problems"])


def tampered(index: int, change, **kw) -> dict:
    r, _ = clean(SEARCH, index)
    words = list(r.words)
    change(words, r)
    return judged(SEARCH, index, r, words=words, **kw)


def log_at(r, p: dict, at: int) -> int:
    """Where the value of access `at` of the log lies in a result."""
    return r.hb - 2 * (len(p["log"]) - at) + 1


def readings(p: dict) -> list:
    return [h for (kind, _, _), h in zip(p["entries"], p["held"]) if kind != A_MARK]


class TheStretch(unittest.TestCase):
    def test_the_gap_of_the_made_up_device(self):
        d, t = M.design(), M.table()
        lay = bramw_states.lay_of(d, t)
        for half in range(M.HALVES):
            up = 10 * (half // 2 // 6)
            for far in sorted(lay[half][0])[:2]:
                s = st.stretch(d, t, half, far)
                self.assertEqual((s["half"], s["with"], s["side"], s["gap"]), (half, half ^ 1, st.SIDES[half % 2], [32 * (w + up) + b for w, b in GAP]), (half, hex(far)))
        self.assertEqual((len(GAP), K_ONE, GAP[K_ONE]), (32, 5, (M.LOW_WORD + 1, 17)))

    def test_every_gap_of_the_stored_table(self):
        """Of the board's own table, and of nothing else: the two memories of a pair lie on the two sides of one gap,
        every gap has 32 bits, and in the frames BRAM.6 stored exactly one bit of each reads one."""
        lay, by = bramw_states.lay_of(DESIGN, table()), bramw_states.order(DESIGN, table())
        self.assertEqual(len(by), 120)
        sizes, ones = set(), set()
        for g in range(0, len(by), 2):
            far = min(lay[by[g]][0])
            a, b = st.stretch(DESIGN, table(), by[g], far), st.stretch(DESIGN, table(), by[g + 1], far)
            self.assertEqual((a["with"], b["with"], sorted((a["side"], b["side"])), a["gap"]), (by[g + 1], by[g], ["high", "low"], b["gap"]), g)
            sizes.add(len(a["gap"]))
            ones.add(tuple(b_["number"] for b_ in st.gap_bits(a, stored()["frames"][far]) if b_["reads"]))
        self.assertEqual((sizes, {len(x) for x in ones}, len(ones)), ({32}, {1}, 1), "32 bits a gap; one of them reads one, at the same number in every gap")

    def test_the_cells_of_a_frame(self):
        d, t = M.design(), M.table()
        for half in (0, 1, 13):
            for far in sorted({M.at(n)[0] for n in W.numbers() if n >> 15 == half})[:3]:
                self.assertEqual(st.cells_at(d, t, far), sorted((32 * M.at(n)[1] + M.at(n)[2], n >> 15) for n in W.numbers() if M.at(n)[0] == far), (half, hex(far)))
        self.assertEqual(st.cells_at(d, t, M.at(0)[0] - 0x80), [], "a frame with no cell")

    def test_what_is_no_stretch(self):
        d, t = M.design(), M.table()
        far = M.at(0)[0]
        with self.assertRaisesRegex(ValueError, "do not both have cells in"):
            st.stretch(d, t, 0, M.at(2 << 15)[0])
        odd, fewer = dict(d, ram=dict(d["ram"], halves=d["ram"]["halves"][:15])), array("q", t[:15 * W.WORDS * W.WIDTH])
        last = bramw_states.order(odd, fewer)[-1]
        with self.assertRaisesRegex(ValueError, f"memory {last} has none beside it in the order of the rule"):
            st.stretch(odd, fewer, last, M.at(last << 15)[0])
        mine = [n for n in W.numbers() if n >> 15 == 0 and M.at(n)[0] == far]
        theirs = [n for n in W.numbers() if n >> 15 == 1 and M.at(n)[0] == far]
        swapped = W.table([(*(M.at(theirs[0]) if n == mine[0] else M.at(mine[0]) if n == theirs[0] else M.at(n)), 0, [n]) for n in W.numbers()])
        with self.assertRaisesRegex(ValueError, "do not lie one below the other"):
            st.stretch(d, swapped, 0, far)
        lowest = min(mine, key=lambda n: M.at(n)[1:])        # the lowest cell of the lower memory, and one of the upper, each in the other's place
        swapped = W.table([(*(M.at(theirs[0]) if n == lowest else M.at(lowest) if n == theirs[0] else M.at(n)), 0, [n]) for n in W.numbers()])
        for half in (0, 1):
            with self.assertRaisesRegex(ValueError, "do not lie one below the other"):
                st.stretch(d, swapped, half, far)
        elsewhere = far + 0x40                             # the cells one of the two has in this frame, in a frame that has none: the other is alone in it
        self.assertEqual(st.cells_at(d, t, elsewhere), [])
        for gone, half, said in ((1, 0, "0 and 1"), (0, 1, "1 and 0")):
            alone = W.table([((elsewhere, *M.at(n)[1:]) if n >> 15 == gone and M.at(n)[0] == far else M.at(n)) + (0, [n]) for n in W.numbers()])
            self.assertEqual(bramw_states.order(d, alone), bramw_states.order(d, t))
            with self.assertRaisesRegex(ValueError, f"the memories {said} do not both have cells in"):
                st.stretch(d, alone, half, far)
        third = 2 << 15                                    # a cell of a memory of another column, moved into the gap: the order of the rule is as it was
        between = W.table([((far, *GAP[9]) if n == third else M.at(n)) + (0, [n]) for n in W.numbers()])
        self.assertEqual(bramw_states.order(d, between), bramw_states.order(d, t))
        with self.assertRaisesRegex(ValueError, "between the cells of the memories 0 and 1 in 0x[0-9a-f]{8} there is no bit, or a cell of a third memory"):
            st.stretch(d, between, 0, far)
        touching = W.table([((far, M.LOW_WORD + 2, M.UP - 1) if n == mine[0] else M.at(n)) + (0, [n]) for n in W.numbers()])   # a cell of the one right below the lowest of the other
        with self.assertRaisesRegex(ValueError, "there is no bit, or a cell of a third memory"):
            st.stretch(d, touching, 0, far)

    def test_the_place_of_a_memory(self):
        d, t = M.design(), M.table()
        for half, found, k in ((0, FOUND, K_ONE), (1, FOUND, K_ONE), (1, OWN, K_ONE + 3), (0, OWN, K_ONE), (13, OWN, K_ONE + 3)):
            far = M.at(half << 15)[0]
            word, bit = GAP[k]
            self.assertEqual(st.place_of(d, t, half, far, found),
                             {"half": half, "side": st.SIDES[half % 2], "number": k, "address": far, "word": word + 10 * (half // 12), "bit": bit}, half)
        with self.assertRaisesRegex(ValueError, "the place of the low side is bit 32 of the gap; the gap of memory 0 in 0x[0-9a-f]{8} has 32 bits"):
            st.place_of(d, t, 0, M.at(0)[0], {"low": 32, "high": 0})
        self.assertEqual(st.place_of(d, t, 0, M.at(0)[0], {"low": 31, "high": 0})["bit"], GAP[31][1])

    def test_what_the_search_found_as_the_lists_take_it(self):
        good = {"schema": "bram_18_places", "sides": {"low": {"place": 5, "kept_with": [5, 7]}, "high": {"place": 0}}}
        self.assertEqual(st.places_from(good), {"low": 5, "high": 0})
        path = Path(scratch_dirs.mkdtemp(prefix="smplaces_")) / "places.json"
        path.write_text(json.dumps(good))
        self.assertEqual(st.stored_places(path), {"low": 5, "high": 0})
        for bad, said in (([], "not the product of the search"), (dict(good, schema="bram_13_cells"), "not the product of the search"), ({"schema": "bram_18_places"}, "not the product"),
                          (dict(good, schema="bram_16_places"), "not the product of the search made again \\(BRAM.18\\)"),   # what the chain of BRAM.16 would have left: not taken
                          (dict(good, sides=[]), "not the product of the search"),
                          (dict(good, sides={"low": {"place": 5}}), "on the high side keep its write: no list can be made"),
                          (dict(good, sides={"low": {"place": None}, "high": {"place": 1}}), "on the low side keep its write"),
                          (dict(good, sides={"low": {"place": True}, "high": {"place": 1}}), "on the low side"),
                          (dict(good, sides={"low": {"place": 1}, "high": {"place": -1}}), "on the high side"),
                          (dict(good, sides={"low": {"place": 1}, "high": None}), "on the high side"),
                          (dict(good, sides={"low": {"place": 1}, "high": {"place": "1"}}), "on the high side")):
            with self.assertRaisesRegex(ValueError, said):
                st.places_from(bad)
        self.assertEqual((st.PLACES, st.PLACES_SCHEMA, st.SEARCH_AGAIN), (ROOT / "evidence" / "bram_18_17A6" / "places.json", "bram_18_places", 18))

    def test_the_names_of_the_runs(self):
        self.assertEqual((st.STEPS, st.RUNS, st.OF_BRAM_11, st.CONTENT), ((16, 17, 14), {16: 2, 17: 3, 14: 15}, {17: 13, 14: 14}, {16: "w0", 17: "w0", 14: "w19"}))
        self.assertEqual(sorted(st.SETS), sorted(["bram_16_0", "bram_16_1", "bram_17_0", "bram_17_1", "bram_17_2"] + [f"bram_14p_{k:02d}" for k in range(15)]))
        self.assertEqual(set(st.SETS) & set(bramw_states.SETS), set(), "no set of these steps has the name of a set BRAM.11 built")
        self.assertEqual((st.SETS["bram_14p_07"], st.KINDS[st.kind_of(16, 1)], len(st.KINDS)), ((14, 7), (16, 1), 20))
        self.assertEqual((st.kind_of(16, 0), st.kind_of(17, 2)), ("the search of BRAM.16, the low side", "run 2 of BRAM.17, each write with the place of its memory"))
        for step, index in ((16, 2), (17, 3), (14, 15), (13, 0), (16, -1), (16, True), (16, "0")):
            with self.assertRaisesRegex(ValueError, "there is no run"):
                st.kind_of(step, index)
            with self.assertRaisesRegex(ValueError, "there is no run"):
                st.set_name(step, index)


class TheSearchsLists(unittest.TestCase):
    def test_the_pair_and_the_cell_of_the_search(self):
        """The pair a third of the way through the order of the rule, and in each of its two memories the cell the rule
        of BRAM.11 gives for a memory at that place of the order."""
        d, t = M.design(), M.table()
        by = bramw_states.order(d, t)
        self.assertEqual((len(by), [by.index(plan(SEARCH, k)["stretch"]["half"]) for k in (0, 1)]), (16, [4, 5]))
        self.assertEqual([(c["name"], c["index"], c["bit_of_word"], c["word"], c["bit"]) for c in (plan(SEARCH, k)["cells"][0] for k in (0, 1))],
                         [("RAMB18_X0Y2", 3, 14, 13, 4), ("RAMB18_X0Y3", 7, 9, 16, 21)])
        for k in (0, 1):
            c, g = plan(SEARCH, k)["cells"][0], 4 + k
            there = bramw_states.cells_in(d, t, by[g], c["address"], bramb_states.words_of(d, st.CONTENT[SEARCH]))
            word = bramw_states.word_of(there, g, lambda x: not x["parity"])
            self.assertEqual((c["cell"], c["half"]), (next(x for x in bramw_states.from_on(word, 7 * g) if not x["parity"])["cell"], by[g]), k)
            self.assertNotEqual(c["cell"], next(x for x in word if not x["parity"])["cell"], "not the first cell of its word")
        by = bramw_states.order(DESIGN, table())
        self.assertEqual([(by.index(c["half"]), c["name"], c["index"], c["bit_of_word"], hex(c["address"]), c["word"], c["bit"]) for c in (real(k)["cells"][0] for k in (0, 1))],
                         [(40, "RAMB18_X2Y20", 934, 0, "0x800274", 0, 3), (41, "RAMB18_X2Y21", 935, 10, "0x800274", 6, 31)], "on the board's table")
        self.assertEqual(len(by) // 2 // 3, 20)

    def test_the_cell_and_the_writes(self):
        for index in (0, 1):
            for p, gap_bits in ((plan(SEARCH, index), 32), (real(index), 32)):
                c, far = p["cells"][0], p["write"][0]["address"]
                s = p["stretch"]
                self.assertEqual((p["side"], s["side"], s["half"], c["address"], c["parity"], len(p["gap"]), p["writes"], len(p["search"])),
                                 (st.SIDES[index], st.SIDES[index], c["half"], far, False, gap_bits, gap_bits + 1, gap_bits + 1))
                at = 32 * c["word"] + c["bit"]
                self.assertTrue(at < s["gap"][0] if index == 0 else at > s["gap"][-1], "the cell lies on its side of the gap")
                ones = [b["number"] for b in p["gap"] if b["reads"]]
                self.assertEqual(len(ones), 1)
                self.assertEqual([(t["write"], t["number"], t["last"]) for t in p["search"]], [(k, k, False) for k in range(gap_bits)] + [(gap_bits, ones[0], True)])
                self.assertEqual([(b["number"], 32 * b["word"] + b["bit"]) for b in p["gap"]], list(enumerate(s["gap"])))
                self.assertEqual((p["may_write"] >> 31, p["may_write"] & 0x7FFFFFFF, p["write"][0]["next"], p["content"]), (1, 0x1010, far + 1, "w0"))
        self.assertEqual((plan(SEARCH, 0)["write"], plan(SEARCH, 0)["stretch"]["gap"]), (plan(SEARCH, 1)["write"], plan(SEARCH, 1)["stretch"]["gap"]), "both sides of one stretch")
        self.assertEqual((real(0)["write"], real(0)["stretch"]["with"]), (real(1)["write"], real(1)["stretch"]["half"]))
        self.assertEqual({k: J.LOG_ACCESSES[SEARCH, k] for k in (0, 1)}, {k: len(real(k)["log"]) for k in (0, 1)})
        self.assertEqual([len(plan(SEARCH, k)["log"]) for k in (0, 1)], [len(real(k)["log"]) for k in (0, 1)], "the made-up search has the layout of the board's")
        self.assertLessEqual(max(real(k)["result_words"] for k in (0, 1)), st4.RESULT_MAX_WORDS)

    def test_the_write_block(self):
        every = {(p >> 13, p >> 1 & 0xFFF) for p in table()}
        for index in (0, 1):
            for p, cells in ((plan(SEARCH, index), {(M.at(n)[0], 32 * M.at(n)[1] + M.at(n)[2]) for n in W.numbers()}), (real(index), every)):
                c, far = p["cells"][0], p["write"][0]["address"]
                b, why = s4_block3.read(p["wblk"])
                self.assertEqual((why, b["form"], b["fars"], len(b["entries"])), (None, 3, [far], p["writes"]))
                turned = s4_block2.bit_of(c["word"], c["bit"])
                for e, ((at, flip), names, other, t) in enumerate(zip(b["entries"], b["names"], b["sent_other"], p["search"])):
                    bit = s4_block2.bit_of(t["word"], t["bit"])
                    self.assertEqual((at, flip, sorted(names), sorted(other)), (far, turned, sorted((turned, bit)), [bit]), e)
                    self.assertNotIn((far, 32 * t["word"] + t["bit"]), cells, "no bit sent other than it reads is a cell's")
                self.assertEqual(sorted(x for o in b["sent_other"][:-1] for x in o), sorted(s4_block2.bit_of(g >> 5, g & 31) for g in p["stretch"]["gap"]), "every bit of the gap once")
                self.assertEqual((p["write_list"], p["names"]), ([(far, turned)] * p["writes"], b["names"]))
                self.assertEqual((p["places"], p["named"]), ([(far, c["word"], 1 << c["bit"])],) * 2, "the cell may be flipped, and is named")
                self.assertEqual(sum(bin(m).count("1") for _, _, m in p["sent_other"]), len(p["gap"]))

    def test_how_many_writes(self):
        cell = {"word": 1, "bit": 2}
        bits = [{"number": k, "word": 3, "bit": k, "reads": 0} for k in range(4)]
        one = [dict(b, reads=int(b["number"] == 2)) for b in bits]
        self.assertEqual([t["number"] for t in st.search_writes(cell, bits)], [0, 1, 2, 3], "no bit of the gap reads one: no last write")
        self.assertEqual([(t["number"], t["last"], t["write"]) for t in st.search_writes(cell, one)], [(0, False, 0), (1, False, 1), (2, False, 2), (3, False, 3), (2, True, 4)])
        self.assertEqual(len(st.search_writes(cell, [dict(b, reads=1) for b in bits])), 4, "more than one: none either")
        self.assertEqual([b["reads"] for b in st.gap_bits({"gap": [33, 34]}, None)], [None, None])
        self.assertEqual(st.gap_bits({"gap": [33, 34]}, [0, 4, 0]), [{"number": 0, "word": 1, "bit": 1, "reads": 0}, {"number": 1, "word": 1, "bit": 2, "reads": 1}])

    def test_the_list_of_accesses(self):
        p = plan(SEARCH, 0)
        kinds = [(kind, value) for kind, _, value in p["entries"] if kind == A_MARK]
        marks = [st4.mark_write(e)[2] for e in range(p["writes"])]
        self.assertEqual([v for _, v in kinds], [MARK_FRAMES, MARK_END] + marks + [MARK_FRAMES, MARK_END])
        self.assertEqual(len(p["held"]), len(p["entries"]))
        self.assertEqual([h is None for (kind, _, _), h in zip(p["entries"], p["held"])], [kind in (A_MARK, A_WRITE) for kind, _, _ in p["entries"]])
        first = next(i for i, (kind, _, value) in enumerate(p["entries"]) if kind == A_MARK and value == marks[0])
        self.assertEqual({kind for kind, _, _ in p["entries"][first:]}, {A_MARK, A_WRITE, A_READ}, "after the first write the prober compares nothing")
        before = [(kind, h) for (kind, _, _), h in zip(p["entries"][:first], p["held"][:first]) if h is not None]
        self.assertEqual([kind == A_EXPECT for kind, h in before], [h["wanted"] is not None and h["what"] != "the state" for _, h in before])
        self.assertGreater(sum(1 for kind, _ in before if kind == A_EXPECT), 8)
        for h in readings(p):
            if h is None:
                continue
            self.assertEqual(h["state"] == 1 and h["compared"], False)
            if h["what"] in ("a word", "the words that differ from the content", "the signature"):
                self.assertNotEqual(h["wanted"], h["if_turned"], h["what"])
        after = [h for h in readings(p) if h is not None and h["after_write"] == 7 and h.get("when") == "after a write"]
        self.assertEqual([h["what"] for h in after], ["the state", "the events"] + ["the halves whose port A moved"] * 1 * len([h for h in after if h["what"].endswith("port A moved")])
                         + ["the halves whose port B moved"] * len([h for h in after if h["what"].endswith("port B moved")])
                         + ["a word", "its parity bits", "a word of port B", "its parity bit", "the words that differ from the content", "the counter"])
        self.assertEqual([(h["wanted"], h["if_turned"]) for h in after if h["what"] == "the words that differ from the content"], [(0, 1)])
        self.assertEqual(st4.n_writes(p["entries"]), p["writes"])
        self.assertEqual([s["writes"] for s in p["states"]], [0, p["writes"]])
        self.assertEqual(p["records"], 2 + 2 * st4.REGS + 2 * len(p["reads"]) + st4.WRITE_RECORDS * p["writes"])

    def test_what_is_refused(self):
        d, c, t = M.design(), M.census(), M.table()
        frames = M.base("w0")["frames"]
        far = plan(SEARCH, 0)["write"][0]["address"]
        with self.assertRaisesRegex(ValueError, f"the read side did not store {far:#010x}"):
            st.plan_of(SEARCH, 0, d, c, t, frames={f: x for f, x in frames.items() if f != far})
        with self.assertRaisesRegex(ValueError, "planned over the frames the read side stored, and none were given"):
            st.plan_of(SEARCH, 0, d, c, t)
        for places in (None, {"low": 1}, {"low": 1, "high": True}, {"low": -1, "high": 1}, {"low": "1", "high": 1}):
            with self.assertRaisesRegex(ValueError, "BRAM.17 is planned over what the search made again \\(BRAM.18\\) found for each side"):
                st.plan_of(17, 0, d, c, t, places=places)
        with self.assertRaisesRegex(ValueError, "there is no run 2 of BRAM.16"):
            st.plan_of(SEARCH, 2, d, c, t, frames=frames)
        with self.assertRaisesRegex(ValueError, "the place of the low side is bit 40 of the gap"):
            st.plan_of(17, 0, d, c, t, places={"low": 40, "high": 1})

    def test_the_command_prints_the_runs(self):
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramp_states.py")], capture_output=True, text=True)
        lines = r.stdout.splitlines()
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        for index in (0, 1):
            p = real(index)
            self.assertIn(f"bram_16_{index}: 1 cells, 33 writes, {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state, 2 states, may write 0x80001010, "
                          f"{p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)", lines)
        self.assertEqual(sum(1 for ln in lines if "(* reads one)" in ln and ln.count("*") == 2), 2)
        not_made = lambda text: sum(1 for ln in text.splitlines() if ln.endswith("not made — the product of the search made again (BRAM.18) is not stored"))    # noqa: E731
        self.assertEqual(not_made(r.stdout), 0 if st.PLACES.is_file() else 18)
        # where no search is stored (here one is, since 2026-12-28): the two runs of the search as above, and of each of the eighteen after it a line that it is not made
        r = subprocess.run([sys.executable, "-B", str(M.tree_where_no_search_is_stored() / "host" / "bramp_states.py")], capture_output=True, text=True)
        self.assertEqual((r.returncode, not_made(r.stdout), sum(1 for ln in r.stdout.splitlines() if ln.startswith("the search's product: "))), (0, 18, 1), r.stderr[-300:])
        self.assertEqual([ln for ln in r.stdout.splitlines() if ln.startswith("bram_16_")], [ln for ln in lines if ln.startswith("bram_16_")])


class WithThePlaces(unittest.TestCase):
    def test_the_lists_are_those_of_bram_11_and_each_write_has_the_place_of_its_memory(self):
        d, t = M.design(), M.table()
        cells = {(M.at(n)[0], 32 * M.at(n)[1] + M.at(n)[2]) for n in W.numbers()}
        for found in (FOUND, OWN):
            for step, index in MADE_UP:
                p = plan(step, index, found)
                was = bramw_states.plan_of(st.OF_BRAM_11[step], index, d, M.census(), t)
                for part in ("reads", "entries", "acc", "held", "log", "states", "write_list", "schedule", "cells", "write", "places", "writes", "records", "result_words", "content"):
                    self.assertEqual(p[part], was[part], (step, index, part))
                self.assertEqual((p["may_write"], p["kind"], p["of_bram_11"], p["the_search_found"]), (was["may_write"] | 1 << 31, st.kind_of(step, index), was["kind"], found))
                b, why = s4_block3.read(p["wblk"])
                self.assertEqual((why, b["form"], b["fars"], b["entries"], len(b["entries"])), (None, 3, [x["address"] for x in p["write"]], was["write_list"], p["writes"]))
                for e, (other, names, (n, _), place) in enumerate(zip(b["sent_other"], b["names"], p["schedule"], p["the_places"])):
                    c = p["cells"][n]
                    second = p["write_list"][e][0] != c["address"]
                    word, bit = GAP[found[st.SIDES[c["half"] % 2]]]
                    word += 10 * (c["half"] // 12) + (FRAME if second else 0)
                    self.assertEqual(sorted(other), [s4_block2.bit_of(word, bit)], (step, index, e))
                    self.assertEqual(sorted(names), sorted({s4_block2.bit_of(word, bit)} | ({p["write_list"][e][1]} if second else set())))
                    self.assertEqual((place["write"], place["half"], place["number"], place["word"], place["bit"], place["in_the_second_frame_of_its_stream"], place["memory"]),
                                     (e, c["half"], found[st.SIDES[c["half"] % 2]], word % FRAME, bit, second, c["name"]))
                    self.assertNotIn((c["address"], 32 * (word % FRAME) + bit), cells, "the place is no cell's")
                self.assertEqual(sum(bin(m).count("1") for _, _, m in p["sent_other"]), len({(x["written_at"], x["word"], x["bit"], x["in_the_second_frame_of_its_stream"]) for x in p["the_places"]}))
        sent_back = bramw_states.plan_of(12, 0, d, M.census(), t)   # a run of BRAM.12: its writes send a frame back as read
        self.assertEqual([n for n, _ in sent_back["schedule"]], [None] * len(sent_back["schedule"]))
        with self.assertRaisesRegex(ValueError, "a write that turns no cell over has no memory, and no place"):
            st.with_places(sent_back, 17, 0, d, t, FOUND)
        asked = []
        with mock.patch.object(st, "place_of", lambda design, table, half, far, places: asked.append((half, far)) or place_of(design, table, half, far, places)):
            p = st.plan_of(17, 2, d, M.census(), t, places=FOUND)
        self.assertEqual(asked, [(p["cells"][n]["half"], p["cells"][n]["address"]) for n, _ in p["schedule"]], "the place is asked of the frame the cell is in")
        self.assertEqual([far for far, _ in p["write_list"]], [asked[0][1] - 1, asked[1][1] - 1, asked[2][1], asked[3][1]], "which in the first two writes is the frame after the one written")
        c2, before = plan(17, 2)["cells"][0], plan(17, 2)["write"][0]["address"]
        self.assertEqual(plan(17, 2)["named"], [(before, s4_block2.second(c2["word"]), 1 << c2["bit"])], "the cell's bit of the second frame is named, as in the run of BRAM.13")
        self.assertEqual([x["in_the_second_frame_of_its_stream"] for x in plan(17, 2)["the_places"]], [True, True, False, False])

    def test_on_the_board_s_table(self):
        """With the board's table, and a product that names for each side the bit of the gap that reads one in the
        stored frames — which is what was said beforehand of the low side."""
        ones = [b["number"] for b in real(0)["gap"] if b["reads"]]
        found = {"low": ones[0], "high": ones[0]}
        for step, index in ((17, 0), (14, 3)):
            p = st.plan_of(step, index, DESIGN, CENSUS, table(), places=found)
            b, why = s4_block3.read(p["wblk"])
            self.assertEqual((why, b["form"], len(b["entries"]), len(p["wblk"]) <= s4_block3.WORDS_MAX), (None, 3, p["writes"], True))
            base = bramw_judge.stored_base(st.CONTENT[step])["frames"]
            for (far, _), other in zip(b["entries"], b["sent_other"]):
                (name,) = other
                self.assertEqual(base[far][name >> 8] >> (name & 0xFF) & 1, 1, "the bit sent other than it reads is one that reads one in the stored frame")
            self.assertEqual(len({x["half"] for x in p["the_places"]}), {17: 3, 14: 8}[step])


class TheSets(unittest.TestCase):
    def setUp(self):
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)

    def test_the_sets_of_the_search_are_the_plans_of_its_runs(self):
        import s1a_run
        image = json.loads(s1a_run.STAGES["bram_6_0"]["expected"].read_text())
        for index in (0, 1):
            name, p = st.set_name(SEARCH, index), real(index)
            exp = json.loads(s1a_run.STAGES[name]["expected"].read_text())
            par = [int(w, 16) for w in exp["params"]]
            self.assertEqual((par[2], par[7], par[16], par[18], par[19], par[20], par[23], par[26]),
                             (10, 2, len(p["reads"]), len(p["entries"]), p["may_write"], p["writes"], 0, int(DESIGN["id"], 16)), name)
            self.assertEqual(([int(w, 16) for w in exp["list"]], [int(w, 16) for w in exp["acc"]], [int(w, 16) for w in exp["wblk"]], exp["records"], exp["result_words"]),
                             (s2_2_shares.list_words(p["reads"]), p["acc"], p["wblk"], p["records"], p["result_words"]), name)
            self.assertEqual((exp["pl_design"], exp["image_sha256"]), (image["pl_design"], image["image_sha256"]))
            self.assertEqual([par[k] for k in (3, 4, 5, 9, 15, 24, 25)], [int(image["params"][k], 16) for k in (3, 4, 5, 9, 15, 24, 25)])
            self.assertIn(f"the search, the {st.SIDES[index]} side: one cell of {p['cells'][0]['name']} turned over by each of 33 writes", exp["stage"])
            self.assertIs(s1a_run.STAGES[name]["judge"], J.SETS[name])
            self.assertEqual((s1a_run.STAGES[name]["bramp"], s1a_run.STAGES[name]["known"], J.SETS[name].HDR, J.SETS[name].KIND), ((SEARCH, index), st.DESIGN, p["hdr"], p["kind"]))
            self.assertEqual(s1a_run.planned_words(s1a_run.set_of(name))[32:], s2_2_shares.list_words(p["reads"]) + p["acc"] + p["wblk"])

    def test_what_the_run_script_gives_the_judge(self):
        """The judge of a run of the two steps after the search is given what the search found; the search's is not."""
        import s1a_run
        found = {"low": 5, "high": 7}
        with M.registered(), mock.patch.object(st, "stored_places", lambda: found):
            for_16, for_17, for_14 = (s1a_run.known_for(name) for name in ("bram_16_1", "bram_17_0", "bram_14p_03"))
        self.assertEqual(("places" in for_16, for_17["places"], for_14["places"]), (False, found, found))
        self.assertEqual([k["as_stored"]["content"] for k in (for_16, for_17, for_14)], ["w0", "w0", "w19"])
        self.assertEqual(sorted(set(for_17) - set(for_16)), ["places"])
        with M.registered(), mock.patch.object(st, "stored_places", side_effect=OSError("no product is stored")), self.assertRaisesRegex(OSError, "no product is stored"):
            s1a_run.known_for("bram_17_0")                 # what the lists say where no search is stored is not kept from the one who asks
        with M.registered(), mock.patch.object(st, "stored_places", side_effect=OSError("no product is stored")):
            self.assertNotIn("places", s1a_run.known_for("bram_16_0"))     # and the search's own judge asks for none

    def test_there_are_no_sets_of_the_steps_after_it_until_a_search_is_stored(self):
        import s1a_run
        later = sorted(n for n, (s, _) in st.SETS.items() if s != SEARCH)
        there = st.PLACES.is_file()
        self.assertEqual(([n in s1a_run.STAGES for n in later], [(ROOT / "build" / "prober" / f"expected_{n}.json").is_file() for n in later]), ([there] * 18, [there] * 18))
        ours = lambda: sorted(n for n, m in s1a_run.STAGES.items() if "bramp" in m and "taken" not in m)   # noqa: E731 — but the two sets of the search made again, which are held as the search's are
        self.assertEqual(ours(), sorted(n for n in st.SETS if there or st.SETS[n][0] == SEARCH))
        with M.registered():
            self.assertEqual(ours(), sorted(st.SETS))
        self.assertEqual(ours(), sorted(n for n in st.SETS if there or st.SETS[n][0] == SEARCH), "and are gone again")
        # where no search is stored (here one is, since 2026-12-28), asked of the run script as it lies there: the two sets of the search, and none of a step after it
        asks = ("import json, sys; sys.path.insert(0, 'host'); import s1a_run, bramp_states as st; "
                "print(json.dumps([sorted(n for n in st.SETS if n in s1a_run.STAGES), st.PLACES.is_file()]))")
        r = subprocess.run([sys.executable, "-B", "-c", asks], cwd=M.tree_where_no_search_is_stored(), capture_output=True, text=True)
        self.assertEqual((r.returncode, json.loads(r.stdout or "null")), (0, [["bram_16_0", "bram_16_1"], False]), r.stderr[-300:])

    def test_what_the_judge_is_given(self):
        import check_word
        import s1a_run
        k = s1a_run.known_for("bram_16_1")
        self.assertEqual((k["name"], k["as_stored"]["content"], k["table"], k["check_word"], k["cor1_in_s4_0"][:2], "places" in k, sorted(k["registers_under_s2a"])),
                         ("bram_b", "w0", table(), json.loads(check_word.MAP.read_text()), "0x", False, ["COR0", "CTL0", "IDCODE", "STAT"]))
        exp = s1a_run.set_of("bram_16_0")
        self.assertEqual((exp["params"][23], exp["cor1"]["word"]), (k["cor1_in_s4_0"][2:], k["cor1_in_s4_0"][2:]))
        self.assertEqual([J.SETS[n].LOG_ACCESSES for n in ("bram_17_1", "bram_14p_03")], [bramw_judge.SETS[n].LOG_ACCESSES for n in ("bram_13_1", "bram_14_03")])

    def test_the_dry_run(self):
        out = Path(scratch_dirs.mkdtemp(prefix="smdrybramp_"))
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "bram_16_0", "--out", str(out / "run00"), "--dry-run"], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip().splitlines()[-1]), (0, "Dry run: nothing was sent."), r.stdout[-400:] + r.stderr[-400:])
        self.assertIn("send the write block (33 write(s), ", r.stdout)
        self.assertIn("md.l f8f02100 1", r.stdout)
        self.assertFalse((out / "run00").exists())


class TheSearchOnTheTwin(unittest.TestCase):
    def test_as_the_board_showed(self):
        for index in (0, 1):
            r, v = clean(SEARCH, index)
            p = plan(SEARCH, index)
            self.assertEqual((r.status, r.violations, v["verdict"], v["problems"]), (1, [], "PASS", []))
            self.assertEqual(v["search"], {
                "side": st.SIDES[index], "bits_of_the_gap": 32, "writes_that_asked_a_bit": 32, "kept_with": [K_ONE], "place": K_ONE, "bits_of_the_gap_that_read_one": [K_ONE],
                "the_last_write_kept": True, "the_cell_stands_turned_over_at_the_end": False, "bits_of_the_gap_that_read_other_after_a_write": [],
                "every_reading_of_the_design_agrees": True,
                "said_beforehand": {"kept_with": [K_ONE], "the_last_write_kept": True, "the_cell_stands_turned_over_at_the_end": False} if index == 0 else None,
                "as_said": True if index == 0 else None})
            c = p["cells"][0]
            rows = v["table"]
            self.assertEqual([(row["write"], row["bit_of_the_gap"], row["the_last_write"], row["whole"]) for row in rows], [(k, k, False, True) for k in range(32)] + [(32, K_ONE, True, True)])
            self.assertEqual([row["kept"] for row in rows], [k == K_ONE for k in range(32)] + [True])
            self.assertEqual([row["the_cell_then_stands_turned_over"] for row in rows], [False] * K_ONE + [True] * (32 - K_ONE) + [False])
            self.assertEqual([row["the_cell"]["read_before"] for row in rows], [c["bit_before"]] * (K_ONE + 1) + [1 - c["bit_before"]] * (32 - K_ONE))
            self.assertEqual(rows[K_ONE]["the_bit"], {"read_before": 1, "sent": 0, "read_after": 1, "reads_as_sent": False})
            self.assertEqual(rows[0]["the_bit"], {"read_before": 0, "sent": 1, "read_after": 0, "reads_as_sent": False})
            self.assertEqual(rows[K_ONE]["the_design_read"], {"port_a": 1 - c["loaded"], "port_b": 1 - c["loaded"] if c["port_b"]["shows"] else None, "words_unlike_the_content": 1})
            self.assertEqual((rows[3]["the_design_read"]["port_a"], rows[3]["the_design_read"]["words_unlike_the_content"], rows[32]["the_design_read"]["words_unlike_the_content"]),
                             (c["loaded"], 0, 0))
            self.assertEqual(({row["the_design_agrees"] for row in rows}, {row["the_frame_after_as_before"] for row in rows}), ({True}, {True}))
            self.assertEqual((v["run"]["step"], v["run"]["run"], v["run"]["side"], v["run"]["went_through"], v["run"]["lines"], v["run"]["lines_that_hold"], v["run"]["writes"]),
                             ("BRAM.16", index, st.SIDES[index], True, 33, 33, 33))
            self.assertEqual((v["frames"]["states_read"], v["frames"]["bits_other"], v["frames"]["bits_of_the_gap_that_read_other"], v["pl"]["readings_unlike"], v["bit_5"]["as_the_frames_read_say"]),
                             (2, 0, [], 0, True))
            self.assertEqual([[(w_["flip"], len(w_["names"])) for w_ in v["writes"]], {w_["sent_other_than_read"][0]["word"] for w_ in v["writes"]} <= {g[0] for g in GAP}],
                             [[({"word": c["word"], "bit": c["bit"]}, 2)] * 33, True])
            self.assertEqual(J.SETS[st.set_name(SEARCH, index)].judge(r.words, M.known(SEARCH), r.planned), v, "a set judges its own run")

    def test_what_the_board_has_not_shown(self):
        every = list(range(32))
        for model, fixed, index, kept, place, last, stands, other, as_said in (
                ("its own", True, 0, [K_ONE], K_ONE, True, False, [], True),
                ("its own", True, 1, [K_ONE + 3], K_ONE + 3, False, True, [], None),
                ("two", True, 1, [], None, False, False, [], None),
                ("none", True, 0, every, 0, True, True, [], False),
                ("none", True, 1, every, 0, True, True, [], None),
                ("as found", False, 0, [K_ONE], K_ONE, True, False, [k for k in every if k != K_ONE], True)):
            r, v = clean(SEARCH, index, model, fixed)
            f = v["search"]
            self.assertEqual((r.status, v["verdict"], v["problems"]), (1, "PASS", []), (model, index))
            self.assertEqual((f["kept_with"], f["place"], f["the_last_write_kept"], f["the_cell_stands_turned_over_at_the_end"], f["bits_of_the_gap_that_read_other_after_a_write"],
                              f["as_said"], f["every_reading_of_the_design_agrees"]), (kept, place, last, stands, other, as_said, True), (model, fixed, index))
            self.assertEqual(sorted(set(v["frames"]["bits_of_the_gap_that_read_other"])), other)
        r, v = clean(SEARCH, 1, "its own")
        self.assertEqual([row["the_bit"] for row in v["table"] if row["write"] == K_ONE + 3], [{"read_before": 0, "sent": 1, "read_after": 0, "reads_as_sent": False}])
        self.assertEqual([row["the_cell_then_stands_turned_over"] for row in v["table"]], [False] * (K_ONE + 3) + [True] * (33 - K_ONE - 3))
        r, v = clean(SEARCH, 0, "as found", False)
        self.assertEqual([row["bits_of_the_gap_that_read_other_after"] for row in v["table"][:3]], [[0], [1], [2]], "a bit that keeps what it was sent is told at its write")

    def test_a_run_that_stops(self):
        p = plan(SEARCH, 0)
        r = M.Run(p, fault="wstat@3")
        v = judged(SEARCH, 0, r)
        self.assertEqual((r.status, v["verdict"], v["run"]["went_through"], v["search"]["place"], v["search"]["as_said"], len(v["table"])), (0xB43, "FAIL", False, None, False, 3))
        self.assertTrue(has(v, "the run did not complete: status 0xb43"), v["problems"][-2:])
        v = judged(SEARCH, 0, M.Run(p, fault="plid"))
        self.assertTrue(has(v, "the run did not complete: status 0xa02 (the identification register)"), v["problems"][-2:])
        r = M.Run(p, w23=W.COR1 | 0x100, fault="parcor1")
        self.assertEqual((r.written, judged(SEARCH, 0, r)["verdict"]), ([], "FAIL"), "RBCRC_EN in the word for COR1: nothing is written")


class WhatAWriteMayDoInstead(unittest.TestCase):
    def test_in_the_search(self):
        c = plan(SEARCH, 0)["cells"][0]
        for fault, status, verdict, kept, said in (
                (f"wignored@{K_ONE + 1}", 1, "PASS", [], ""),                       # the write with the bit that lets a cell keep it is not taken: no bit found, and that is told
                (f"wdeaf@{K_ONE + 1}", 1, "FAIL", [K_ONE], f"(state 1, after write {K_ONE}): a word reads "),    # the frame has the cell turned over, and the design does not
                ("wram@2", 1, "FAIL", [K_ONE], "(state 1, after write 1): the words that differ from the content reads 0x1; with the cell as the content has it, as the frames have it, it is 0x0"),
                ("wother@1", 0xB42, "FAIL", [], "the run did not complete: status 0xb42"),
                ("winit@2", 1, "FAIL", [K_ONE], "an edge of INIT is recorded in INT_STS"),
                ("wreset@3", 1, "FAIL", [K_ONE], "the design began again, or its clock is not the one it had"),
                ("wctl0@2", 1, "FAIL", [K_ONE], "CTL0 reads 0x00000511; it read 0x00000501 before"),
                ("wfar@1", 1, "FAIL", [K_ONE], "differs in 1 bit(s) from what it must be")):
            v = judged(SEARCH, 0, r := M.Run(plan(SEARCH, 0), fault=fault))
            self.assertEqual((r.status, v["verdict"], v["search"]["kept_with"]), (status, verdict, kept), fault)
            if said:
                self.assertTrue(has(v, said), (fault, v["problems"][:4]))
        v = judged(SEARCH, 0, M.Run(plan(SEARCH, 0), fault=f"wignored@{K_ONE + 1}"))
        self.assertEqual((v["search"]["as_said"], v["search"]["place"], v["search"]["the_last_write_kept"], v["search"]["the_cell_stands_turned_over_at_the_end"]), (False, None, True, True))
        v = judged(SEARCH, 0, M.Run(plan(SEARCH, 0), fault=f"wdeaf@{K_ONE + 1}"))
        self.assertEqual((v["table"][K_ONE]["kept"], v["table"][K_ONE]["the_design_agrees"], v["table"][K_ONE]["the_design_read"]["port_a"], v["table"][K_ONE - 1]["the_design_agrees"]),
                         (True, False, c["loaded"], True))


class TheStepsAfterItOnTheTwin(unittest.TestCase):
    def test_each_write_with_its_place_is_kept(self):
        for step, index in MADE_UP:
            r, v = clean(step, index)
            p = plan(step, index)
            self.assertEqual((r.status, r.violations, v["verdict"], v["problems"]), (1, [], "PASS", []), (step, index))
            self.assertEqual((v["run"]["step"], v["run"]["run"], v["run"]["kind"], v["run"]["lines"], v["run"]["lines_that_hold"], v["run"]["the_search_found"]),
                             (f"BRAM.{step}", index, st.kind_of(step, index), len(p["cells"]), len(p["cells"]), FOUND))
            self.assertEqual(v["run"]["as_built_for"], f"run {index} of BRAM.{st.OF_BRAM_11[step]} (host/bramw_states.py)")
            self.assertEqual({len(w_["sent_other_than_read"]) for w_ in v["writes"]}, {1})
            self.assertEqual((v["write_block"]["form"], v["write_block"]["places_whose_bits_are_sent_other_than_read"]), (3, len(p["sent_other"])))
            self.assertEqual([w_["sent_other_than_read"] for w_ in v["write_block"]["writes"]],
                             [[{"word": x["word"] + (FRAME if x["in_the_second_frame_of_its_stream"] else 0), "bit": x["bit"]}] for x in p["the_places"]],
                             "of the bits a write names, the block's own account has as sent other the place and not the cell")
            self.assertEqual(J.SETS[st.set_name(step, index)].judge(r.words, M.known(step), r.planned), v)
        self.assertEqual(clean(17, 2)[1]["run"]["the_second_frame_of_a_stream"], bramw_judge.NOT_WRITTEN)

    def test_a_memory_with_a_place_of_its_own(self):
        for step, index in ((17, 0), (14, 1)):
            p = plan(step, index, OWN)
            r = M.Run(p, "its own")
            v = judged(step, index, r, kn=M.known(step, OWN))
            self.assertEqual((r.status, v["verdict"], v["problems"], v["run"]["the_search_found"]), (1, "PASS", [], OWN), (step, index))
        r = M.Run(plan(14, 1), "its own")                 # and with the one place for both sides, the cells of the memories on the high side do not keep their writes
        v = judged(14, 1, r)
        self.assertEqual((v["verdict"], r.status != 1), ("FAIL", True))

    def test_the_wrong_place_and_a_place_that_keeps_what_it_is_sent(self):
        wrong = {"low": K_ONE - 1, "high": K_ONE - 1}
        r = M.Run(plan(17, 0, wrong))
        v = judged(17, 0, r, kn=M.known(17, wrong))
        self.assertEqual((v["verdict"], r.status != 1, v["run"]["lines_that_hold"]), ("FAIL", True, 0), "the cell does not keep its write, and the prober stops at what the design then reads")
        r = M.Run(plan(17, 0), None)                      # no gate in the twin: the write is kept, and the place then reads the zero it was sent
        v = judged(17, 0, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "differs in 1 bit(s) from what the read side stored"), v["problems"][:3])

    def test_a_run_judged_with_another_search(self):
        r, _ = clean(17, 0)
        self.assertEqual(sorted({x["half"] % 2 for x in plan(17, 0)["cells"]}), [0, 1], "the cells of run 0 are of memories on both sides")
        for other in (OWN, {"low": K_ONE + 1, "high": K_ONE}):
            self.assertTrue(has(judged(17, 0, r, kn=M.known(17, other)), "the write block is not the one the step has for this run"), other)
        v = judged(17, 0, r, kn=M.known(17, {"low": K_ONE + 1, "high": K_ONE}))
        self.assertTrue(has(v, "the write block is not the one the step has for this run"), v["problems"][:3])
        full = M.known(17)
        v = judged(17, 0, r, kn={k: x for k, x in full.items() if k != "places"})
        self.assertTrue(has(v, "the plan of the step cannot be made again with the place of each memory: KeyError: 'places'"), v["problems"][:3])
        self.assertEqual([x for x in v["problems"] if "the step has for this run" in x], [], "and the run is then held to no plan: not to the one BRAM.11 has for it")
        v = judged(17, 0, r, kn=M.known(17, {"low": 99, "high": 0}))
        self.assertTrue(has(v, "the plan of the step cannot be made again with the place of each memory: ValueError: the place of the low side is bit 99 of the gap"))
        self.assertEqual([x for x in v["problems"] if "the step has for this run" in x], [])
        self.assertEqual(judged(17, 1, r)["verdict"], "FAIL", "the run of another number")
        self.assertEqual(J.judge_run(r.words, None, r.planned, 17, 0)["verdict"], "FAIL")

    def test_a_run_of_bram_11_is_not_one_of_these(self):
        """A run of BRAM.13 as BRAM.11 built it — the second form, no place — is not a run of BRAM.17, nor the other way."""
        d = M.design()
        was = bramw_states.plan_of(13, 0, d, M.census(), M.table())
        r = M.Run(was, None)
        v = judged(17, 0, r)
        self.assertTrue(has(v, "the write block is not the one the step has for this run") and has(v, "the run's word of what it may write is 0x00001010"), v["problems"][:4])
        r17, _ = clean(17, 0)
        v = bramw_judge.judge_run(r17.words, M.known(17), r17.planned, 13, 0)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "the write block is not the one the step has for this run"), v["problems"][:4])


class TheSearchTampered(unittest.TestCase):
    """A clean run's words with one thing changed."""

    def test_the_cell_in_reading_c(self):
        p, (r0, v0) = plan(SEARCH, 0), clean(SEARCH, 0)
        c = p["cells"][0]
        for write, kept in ((K_ONE, False), (2, True)):
            rec = v0["writes"][write]["records"][3]
            at = r0.at(rec, DATA + FRAME + c["word"])
            v = tampered(0, lambda w, r: w.__setitem__(at, w[at] ^ 1 << c["bit"]))
            self.assertEqual((v["verdict"], v["table"][write]["kept"], v["table"][write]["the_design_agrees"]), ("FAIL", kept, False), write)
            self.assertTrue(has(v, f"(state 1, after write {write}): a word reads "), v["problems"][:3])
            self.assertTrue(has(v, f"write {write + 1}: reading A (record {v0['writes'][write + 1]['records'][0]}) has {c['address']:#010x} other than reading C of the write before left it in 1 bit(s)"))

    def test_what_else_the_readings_of_a_write_say(self):
        p, (r0, v0) = plan(SEARCH, 0), clean(SEARCH, 0)
        c = p["cells"][0]
        self.assertEqual(({row["the_frame_after_as_before"] for row in v0["table"]}, v0["run"]["went_through"]), ({True}, True))
        at = r0.at(v0["writes"][2]["records"][3], DATA + 2 * FRAME + 60)        # reading C of write 2: a bit of the frame after the one written
        v = tampered(0, lambda w, r: w.__setitem__(at, w[at] ^ 8))
        self.assertEqual((v["verdict"], [row["the_frame_after_as_before"] for row in v["table"]]), ("FAIL", [True, True, False]))
        recs = v0["writes"][2]["records"]                    # write 2 as if the cell had stood turned over before it: readings A and B, and the stream sent (its 23 words, then the frame's)
        ats = [r0.at(recs[0], DATA + FRAME + c["word"]), r0.at(recs[1], DATA + FRAME + c["word"]), r0.at(recs[2], DATA + 23 + c["word"])]
        v = tampered(0, lambda w, r: [w.__setitem__(at, w[at] ^ 1 << c["bit"]) for at in ats])
        self.assertEqual(len(v["table"]), 33, "the stage's judge takes the write: what was sent is reading B with the cell turned over")
        self.assertTrue(has(v, f"write 2: the cell's bit reads {1 - c['bit_before']} before it; by the table, the content and the writes before, it is {c['bit_before']}"), v["problems"])
        v = tampered(0, lambda w, r: w.__setitem__(4, 1))                       # the header's count of anomalous reads
        self.assertEqual((v["verdict"], has(v, "1 anomalous read(s)")), ("FAIL", True), v["problems"][:3])
        v = tampered(0, lambda w, r: w.__setitem__(2, 0xB42))                   # the header's status alone: the run is not said to have gone through
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["search"]["as_said"]), ("FAIL", False, False))
        self.assertTrue(has(v, "the header's status is 0xb42; the records and the log imply 0x1"))
        at = r0.at(v0["writes"][2]["records"][4], FARBLK + 4)                  # STAT after write 2: the write is not whole, and its line does not hold, whatever the log has
        v = tampered(0, lambda w, r: w.__setitem__(at, w[at] ^ 0x10))
        self.assertEqual(([(row["whole"], row["the_design_agrees"]) for row in v["table"]], v["run"]["lines"], v["run"]["lines_that_hold"]), ([(True, True), (True, True), (False, True)], 3, 2))

        def falls_back(last_kept: bool):
            """The cell as if it had fallen back after the one write that was kept: every reading of the writes after it,
            and what they sent; the last write kept or not."""
            def change(w, r):
                for n in range(K_ONE + 1, 33):
                    recs_ = v0["writes"][n]["records"]
                    ats_ = [r0.at(recs_[0], DATA + FRAME + c["word"]), r0.at(recs_[1], DATA + FRAME + c["word"]), r0.at(recs_[2], DATA + 23 + c["word"])]
                    for at_ in ats_ + ([r0.at(recs_[3], DATA + FRAME + c["word"])] if n < 32 or last_kept else []):
                        w[at_] ^= 1 << c["bit"]
            return change
        for last_kept, stands in ((False, False), (True, True)):
            f = tampered(0, falls_back(last_kept))["search"]
            self.assertEqual((f["kept_with"], f["writes_that_asked_a_bit"], f["the_last_write_kept"], f["the_cell_stands_turned_over_at_the_end"], f["as_said"]),
                             ([K_ONE], 32, last_kept, stands, False), "one bit and no other, and yet not as said: the last write is to be kept and to put the cell back")
        r, v = clean(SEARCH, 0, "all but one")                                  # a device that keeps a write unless one bit, which reads zero, is sent as one
        f = v["search"]
        self.assertEqual((r.status, v["verdict"], f["kept_with"], f["place"], f["the_last_write_kept"], f["the_cell_stands_turned_over_at_the_end"], f["as_said"]),
                         (1, "PASS", [k for k in range(32) if k != K_ONE + 3], 0, True, False, False), "the last write kept and the cell put back, and yet not as said: other bits kept a write")
        _, kept = clean(SEARCH, 0, "as found", False)                           # a device whose other bits of the gap keep what they are sent
        self.assertEqual([row["the_bit"] for row in kept["table"] if row["write"] in (0, 1, K_ONE)],
                         [{"read_before": 0, "sent": 1, "read_after": 1, "reads_as_sent": True}] * 2 + [{"read_before": 1, "sent": 0, "read_after": 1, "reads_as_sent": False}])
        self.assertEqual([row["the_bit"] for row in v0["table"][:2]], [{"read_before": 0, "sent": 1, "read_after": 0, "reads_as_sent": False}] * 2)

    def test_what_the_design_read(self):
        p, (r0, v0) = plan(SEARCH, 1), clean(SEARCH, 1)
        c = p["cells"][0]
        held = readings(p)
        for what, key, bit in (("a word", "port_a", c["bit_of_word"]), ("a word of port B", "port_b", c["port_b"]["bit"]), ("the words that differ from the content", "words_unlike_the_content", 0)):
            if key == "port_b" and not c["port_b"]["shows"]:
                continue
            for write in (1, K_ONE, 32):
                at = 1 + next(i for i, h in enumerate(held) if h is not None and h["what"] == what and h["after_write"] == write and h.get("when") == "after a write")
                where = log_at(r0, p, at)
                v = tampered(1, lambda w, r: w.__setitem__(where, w[where] ^ 1 << bit))
                self.assertEqual((v["verdict"], v["table"][write]["the_design_agrees"], v["search"]["every_reading_of_the_design_agrees"], v["run"]["lines_that_hold"]),
                                 ("FAIL", False, False, 32), (what, write))
                self.assertEqual(v["table"][write]["the_design_read"][key], v0["table"][write]["the_design_read"][key] ^ 1)
                self.assertTrue(has(v, f"PL access {at} (state 1, after write {write}): {what} reads "), v["problems"][:2])
                self.assertEqual(v["pl"]["readings_unlike"], 1)
        before = 1 + next(i for i, h in enumerate(held) if h is not None and h["what"] == "the signature" and h["state"] == 0)
        v = tampered(1, lambda w, r: w.__setitem__(log_at(r0, p, before), w[log_at(r0, p, before)] ^ 2))
        self.assertTrue(has(v, f"PL access {before} (state 0): the signature reads "), v["problems"][:2])
        end = 1 + max(i for i, h in enumerate(held) if h is not None and h["what"] == "the signature")
        v = tampered(1, lambda w, r: w.__setitem__(log_at(r0, p, end), w[log_at(r0, p, end)] ^ 2))
        self.assertTrue(has(v, f"PL access {end} (state 1, after write 32): the signature reads ") and has(v, "with the cell as the content has it, as the frames have it"), v["problems"][:2])

    def test_the_counter_the_die_and_an_output(self):
        p, (r0, v0) = plan(SEARCH, 0), clean(SEARCH, 0)
        held = readings(p)
        counters = [1 + i for i, h in enumerate(held) if h is not None and h["what"] == "the counter"]
        self.assertEqual((len(counters), v0["pl"]["counter_readings"], v0["pl"]["counter_stood"], v0["pl"]["die"]), (4 + p["writes"], 4 + p["writes"], 0, W.DIE))
        a, b = log_at(r0, p, counters[3]), log_at(r0, p, counters[4])
        v = tampered(0, lambda w, r: w.__setitem__(b, w[a]))
        self.assertTrue(has(v, f"PL access {counters[4]}: the counter read {r0.words[a]:#010x} twice running"), v["problems"])
        self.assertEqual(v["pl"]["counter_stood"], 1)
        v = tampered(0, lambda w, r: [w.__setitem__(log_at(r0, p, at), (w[log_at(r0, p, at)] + J.COUNTER_STEP_MAX + 1) % 2 ** 32) for at in counters[4:]])
        self.assertTrue(has(v, f"more than {J.COUNTER_STEP_MAX} on: the design began again"), v["problems"])
        moved = 1 + next(i for i, h in enumerate(held) if h is not None and h["what"] == "the state" and h.get("when") == "after a write")
        self.assertEqual(r0.words[log_at(r0, p, moved)] & J.bs.MOVED, J.bs.MOVED)
        v = tampered(0, lambda w, r: w.__setitem__(log_at(r0, p, moved), w[log_at(r0, p, moved)] & ~J.bs.MOVED))
        self.assertEqual((v["verdict"], v["pl"]["an_output_moved_in"] - v0["pl"]["an_output_moved_in"]), ("PASS", -1), "an output that moved is told, and fails nothing")

    def test_a_frame_of_a_state(self):
        p, (r0, v0) = plan(SEARCH, 0), clean(SEARCH, 0)
        c = p["cells"][0]
        far = c["address"]
        n_read, j = next((i, far - f) for i, (f, n) in enumerate(p["reads"]) if f <= far < f + n)
        first = {s: next(x["index"] for x in v0["records"] if x["state"] == s and isinstance(x.get("op"), int) and x.get("far") == f"{p['reads'][0][0]:#010x}") for s in (0, 1)}
        gw, gb = GAP[11]
        for state, word, bit, verdict, listed in ((1, gw, gb, "PASS", [11]), (0, gw, gb, "FAIL", []), (1, 60, 3, "FAIL", []), (1, c["word"], c["bit"], "FAIL", [])):
            at = r0.at(first[state] + n_read, DATA + FRAME * (j + 1) + word)
            v = tampered(0, lambda w, r: w.__setitem__(at, w[at] ^ 1 << bit))
            self.assertEqual((v["verdict"], v["frames"]["bits_of_the_gap_that_read_other"], v["frames"]["bits_other"]), (verdict, listed, int(verdict == "FAIL")), (state, word, bit))
            if verdict == "FAIL":
                self.assertTrue(has(v, f"state {state}: the frame {far:#010x} differs in 1 bit(s) from what it must be"), v["problems"][:2])
                self.assertEqual(v["frames"]["other_than_they_must_be"], [{"state": state, "frame": f"{far:#010x}", "bits": 1, "listed": [{"word": word, "bit": bit}]}])
        other = j + 1 if j + 1 < p["reads"][n_read][1] else j - 1    # the same place in another frame of the read is no bit of the gap written
        at = r0.at(first[1] + n_read, DATA + FRAME * (other + 1) + gw)
        v = tampered(0, lambda w, r: w.__setitem__(at, w[at] ^ 1 << gb))
        self.assertEqual((v["verdict"], v["frames"]["bits_of_the_gap_that_read_other"], v["frames"]["bits_other"]), ("FAIL", [], 1))
        self.assertTrue(has(v, f"state 1: the frame {far - j + other:#010x} differs in 1 bit(s) from what it must be"), v["problems"][:2])
        short = M.base("w0")
        beside = p["reads"][0][0] if p["reads"][0][0] != far else p["reads"][0][0] + 1
        v = judged(SEARCH, 0, r0, kn=M.known(SEARCH, as_stored=dict(short, frames={f: x for f, x in short["frames"].items() if f != beside})))
        self.assertTrue(has(v, f"state 0: the read side did not store {beside:#010x}") and has(v, f"state 1: the read side did not store {beside:#010x}"), v["problems"][:3])

    def test_what_stands_at_the_end(self):
        """Where the last write is not kept, the cell stands turned over in the frames of the state, and is held to that."""
        p, (r0, v0) = plan(SEARCH, 1), clean(SEARCH, 1, "its own")
        self.assertTrue(v0["search"]["the_cell_stands_turned_over_at_the_end"])
        c = p["cells"][0]
        n_read, j = next((i, c["address"] - f) for i, (f, n) in enumerate(p["reads"]) if f <= c["address"] < f + n)
        first = next(x["index"] for x in v0["records"] if x["state"] == 1 and isinstance(x.get("op"), int) and x.get("far") == f"{p['reads'][0][0]:#010x}")
        at = r0.at(first + n_read, DATA + FRAME * (j + 1) + c["word"])
        self.assertEqual(r0.words[at] >> c["bit"] & 1, 1 - c["bit_before"])
        words = list(r0.words)
        words[at] ^= 1 << c["bit"]
        v = judged(SEARCH, 1, r0, words=words)
        self.assertTrue(has(v, f"state 1: the frame {c['address']:#010x} differs in 1 bit(s) from what it must be"), v["problems"][:2])

    def test_reading_a(self):
        r0, v0 = clean(SEARCH, 0)
        far = plan(SEARCH, 0)["write"][0]["address"]
        rec = v0["writes"][0]["records"][0]
        at = r0.at(rec, DATA + FRAME * 2 + 50)
        v = tampered(0, lambda w, r: w.__setitem__(at, w[at] ^ 4))
        self.assertTrue(has(v, f"write 0: reading A (record {rec}) has {far + 1:#010x} other than the read side stored it in 1 bit(s), word 50 bit 2 the first"), v["problems"][:3])
        short = M.base("w0")
        v = judged(SEARCH, 0, r0, kn=M.known(SEARCH, as_stored=dict(short, frames={f: x for f, x in short["frames"].items() if f != far + 1})))
        self.assertTrue(has(v, f"write 0: the read side did not store {far + 1:#010x}, and reading A cannot be held to it"), v["problems"][:3])

    def test_not_the_steps_own(self):
        p, (r0, _) = plan(SEARCH, 0), clean(SEARCH, 0)
        v = judged(SEARCH, 1, r0)
        for said in ("the list of accesses is not the one the step has for this run", "the write block is not the one the step has for this run: its address, the cell, the bits of the gap"):
            self.assertTrue(has(v, said), said)
        c = p["cells"][0]
        far = c["address"]
        self.assertEqual(plan(SEARCH, 1)["cells"][0]["address"], far, "the two runs write one frame, each its own cell")
        self.assertTrue(has(v, f"write 0 is at {far:#010x} and turns over {{'word': {c['word']}, 'bit': {c['bit']}}}; the step has no such write there"), v["problems"][:4])
        r = M.Run(dict(p, reads=p["reads"][:-1]))           # a run with a read fewer
        v = judged(SEARCH, 0, r)
        self.assertEqual((r.status, v["verdict"], v["problems"]), (1, "FAIL", ["the list of reads is not the one the step has for this run"]))
        d, t = M.design(), M.table()                       # a run made at the frame beside the step's, with the cell at the same word and bit
        beside = next(dict(x, site=0) for x in bramw_states.cells_in(d, t, c["half"], far + 1, bramb_states.words_of(d, st.CONTENT[SEARCH])) if (x["word"], x["bit"]) == (c["word"], c["bit"]))
        with mock.patch.object(st, "cell_of_search", lambda index, design, census, table: (beside, st.stretch(design, table, beside["half"], beside["address"]))):
            elsewhere = st.plan_of(SEARCH, 0, d, M.census(), t, frames=M.base("w0")["frames"])
        self.assertEqual((elsewhere["write"][0]["address"], elsewhere["cells"][0]["word"], elsewhere["cells"][0]["bit"]), (far + 1, c["word"], c["bit"]))
        r = M.Run(elsewhere)
        v = judged(SEARCH, 0, r)
        self.assertEqual((r.status, v["verdict"], v["table"]), (1, "FAIL", []))
        self.assertTrue(has(v, "0 of the 32 bits of the gap have their write's readings"), v["problems"])
        self.assertTrue(has(v, f"write 0 is at {far + 1:#010x} and turns over {{'word': {c['word']}, 'bit': {c['bit']}}}; the step has no such write there"), v["problems"][:4])
        todo = [(far, s4_block2.bit_of(c["word"], c["bit"]), names) for names in p["names"]]
        more = s4_block3.write_block([far], p["places"], p["named"], p["sent_other"] + [(far, 70, 1)], todo)
        r = M.Run(p, wblk=more)
        v = judged(SEARCH, 0, r)
        self.assertEqual((r.status, v["verdict"]), (1, "FAIL"))
        self.assertTrue(has(v, "the write block is not the one the step has for this run"), v["problems"][:3])
        r = M.Run(p, w19=p["may_write"] | 1 << 16)
        self.assertTrue(has(judged(SEARCH, 0, r), "the run's word of what it may write is 0x80011010; the step has 0x80001010"))
        fewer = dict(p, wblk=s4_block3.write_block([far], p["places"], p["named"], p["sent_other"], todo[:-1]), writes=p["writes"] - 1)
        acc, _, _ = st.search_accesses(M.design(), c, p["writes"] - 1)
        import s2_3_states as st9
        fewer = dict(fewer, entries=acc, acc=st9.acc_words(acc, M.design()))
        r = M.Run(fewer)
        v = judged(SEARCH, 0, r)
        self.assertTrue(has(v, "the run makes 32 write(s); the step makes 33"), v["problems"][:4])

    def test_what_is_not_given(self):
        r, _ = clean(SEARCH, 0)
        full = M.known(SEARCH)
        for without, said in (("table", "the design's record, the census, or the table of BRAM.7 was not given"), ("ram", "the design's record, the census, or the table of BRAM.7 was not given"),
                              ("as_stored", "the frames the read side stored with the memories holding w0 were not given"),
                              ("check_word", "the map of the check bits was not given: nothing can be said of bit 5"),
                              ("cor1_in_s4_0", "what the registers read in S3.0 and S4.0 was not given")):
            v = judged(SEARCH, 0, r, kn={k: x for k, x in full.items() if k != without})
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(has(v, said), (without, v["problems"][:3]))
            if without == "check_word":
                self.assertEqual((v["bit_5"]["as_the_frames_read_say"], v["bit_5"]["by_the_frames_read"]["records"]), (False, 0), "where no frame was held to the map, bit 5 is not said to be as it says")
        v = judged(SEARCH, 0, r, kn=M.known(SEARCH, as_stored=M.base("w19")))
        self.assertTrue(has(v, "the frames the read side stored with the memories holding w0 were not given"))
        v = judged(SEARCH, 0, r, kn=M.known(SEARCH, as_stored=dict(M.base("w0"), frames={})))
        self.assertTrue(has(v, "the frames the read side stored with the memories holding w0 were not given: neither the plan nor any frame can be held to them"), v["problems"][:3])
        v = judged(SEARCH, 0, r, kn=M.known(SEARCH, cor1_in_s4_0="0x00000100"))
        self.assertTrue(has(v, "RBCRC_EN IS SET in COR1: the device reads itself back in the background, and no run that writes is made"), v["problems"][:4])
        v = judged(SEARCH, 0, r, kn=M.known(SEARCH, table=array("q", M.table()[:-1])))
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError"), v["problems"][:2])
        for change, said in (({"registers_under_s2a": dict(full["registers_under_s2a"], CTL0="0x00000401")}, "the CTL0 word the run was given is 00000501; what was read before is 0x00000401"),
                             ({"cor1_in_s4_0": "0x00000000"}, "the COR1 word the run was given is f0000000; what was read before is 0x00000000")):
            self.assertTrue(has(judged(SEARCH, 0, r, kn=M.known(SEARCH, **change)), said), said)
        self.assertEqual(J.judge_run(r.words, None, r.planned, SEARCH, 0)["verdict"], "FAIL")

    def test_an_edge_of_init_and_bit_5(self):
        v = tampered(0, lambda w, r: w.__setitem__(10, w[10] | 1))
        self.assertTrue(has(v, "already records an edge of INIT"), v["problems"])
        self.assertEqual((v["init_edges"], has(v, "that was not there before the run")), ([], False), "an edge that stood before the run is not one of the run")
        r, v0 = clean(SEARCH, 0)
        quiet = next(i for i in range(6, 6 + len(plan(SEARCH, 0)["reads"])) if i not in v0["bit_5"]["shown_after_records"])
        v = tampered(0, lambda w, r: w.__setitem__(r.at(quiet, FARBLK + 7), w[r.at(quiet, FARBLK + 7)] | 0x20))
        self.assertEqual((v["bit_5"]["by_the_frames_read"]["not_as_they_say"], v["bit_5"]["as_the_frames_read_say"], v0["bit_5"]["as_the_frames_read_say"]), ([quiet], False, True))
        clean_word = r.words[r.at(v0["bit_5"]["shown_after_records"][0], 10)]    # what a record has where bit 5 showed and was cleared
        self.assertEqual(clean_word & 0x20, 0)
        v = tampered(0, lambda w, r: [w.__setitem__(r.at(quiet, FARBLK + 7), w[r.at(quiet, FARBLK + 7)] | 0x20), w.__setitem__(r.at(quiet, 10), clean_word)])
        self.assertEqual((v["bit_5"]["by_the_frames_read"]["not_as_they_say"], v["bit_5"]["cleared_after_records"] == v["bit_5"]["shown_after_records"], v["bit_5"]["still_set_after_clearing"],
                          v["bit_5"]["as_the_frames_read_say"]), ([quiet], True, [], False), "shown, and cleared, where the frames say it is not to show")
        showed = v0["bit_5"]["shown_after_records"][0]
        v = tampered(0, lambda w, r: w.__setitem__(r.at(showed, 10), w[r.at(showed, 10)] | 0x20))
        self.assertEqual((v["bit_5"]["by_the_frames_read"]["not_as_they_say"], v["bit_5"]["cleared_after_records"] == v["bit_5"]["shown_after_records"], v["bit_5"]["still_set_after_clearing"],
                          v["bit_5"]["as_the_frames_read_say"]), ([], True, [showed], False), "it would not clear")
        v = tampered(0, lambda w, r: w.__setitem__(r.at(showed, 10), 0xFFFFFFFF))
        self.assertEqual((v["bit_5"]["by_the_frames_read"]["not_as_they_say"], showed in v["bit_5"]["cleared_after_records"], v["bit_5"]["still_set_after_clearing"],
                          v["bit_5"]["as_the_frames_read_say"]), ([], False, [], False), "nothing is recorded of its clearing")
        v = judged(SEARCH, 0, M.Run(plan(SEARCH, 0), fault="wbit5@5"))       # after the transfer of a write, which read no frame
        sent = v["writes"][4]["records"][2]
        self.assertEqual((v["verdict"], v["bit_5"]["shown_after_a_record_that_read_no_frame"], v["bit_5"]["as_the_frames_read_say"], v["bit_5"]["by_the_frames_read"]["not_as_they_say"]),
                         ("PASS", [sent], False, []))
        self.assertEqual((v0["bit_5"]["shown_after_a_record_that_read_no_frame"], v0["bit_5"]["by_the_frames_read"]["records"]), ([], 2 * len(plan(SEARCH, 0)["reads"]) + 3 * 33))
        turned = v0["writes"][K_ONE]["records"][3]             # reading C of the write that was kept: the cell stands turned over, and the frame's check says so
        self.assertIn(turned, v0["bit_5"]["shown_after_records"])


class TheStagesJudgeAndTheThirdForm(unittest.TestCase):
    """What BRAM.15 added to host/s4_judge.py, asked of it directly."""

    def test_the_block_as_the_stage_s_judge_takes_it(self):
        import s4_judge
        p = plan(SEARCH, 0)
        par, far = W.params(p), p["write"][0]["address"]
        block, why = s4_judge.block_of(p["wblk"], par)
        self.assertEqual((why, block["form"], len(block["entries"]), len(block["other"])), (None, 3, 33, len(p["sent_other"])))
        without = par[:19] + [par[19] & 0x7FFFFFFF] + par[20:]
        self.assertEqual(s4_judge.block_of(p["wblk"], without), (None, "the write block has a place whose bits are sent other than they read, and the run's word of what it may write "
                                                                       "does not allow that"))
        turned = p["write_list"][0][1]
        plain = s4_block3.write_block([far], p["places"], p["named"], [], [(far, turned, (turned,))])
        self.assertEqual([s4_judge.block_of(plain, x)[1] for x in (without, par)], [None, None], "a block of the third form that sends no bit other needs no word for it, and may have it")
        was = bramw_states.plan_of(13, 0, M.design(), M.census(), M.table())["wblk"]
        self.assertEqual(s4_judge.block_of(was, par), (None, "the run's word of what it may write allows a bit sent other than it reads, and the write block is not of the third form"))
        self.assertIsNone(s4_judge.block_of(was, without)[1])
        for lo, hi in ((far + 1, par[4]), (par[3], far)):
            self.assertEqual(s4_judge.block_of(p["wblk"], par[:3] + [lo, hi] + par[5:]), (None, f"the write block names {far:#010x}: it or the address after it lies outside the envelope"))
        self.assertIsNone(s4_judge.block_of(p["wblk"], par[:3] + [far, far + 1] + par[5:])[1])
        self.assertEqual(s4_judge.block_of(p["wblk"][:-1], par), (None, f"the write block has {len(p['wblk']) - 1} words; in its third form, with 33 writes, it has {len(p['wblk'])}"))
        self.assertEqual(s4_judge.block_of(p["wblk"] + [0], par), (None, f"the write block has {len(p['wblk']) + 1} words; in its third form, with 33 writes, it has {len(p['wblk'])}"))
        self.assertEqual(s4_block3.read(p["wblk"] + [s4_block3.NAME_NONE])[0], None, "a word after the last entry is no part of a block")

    def test_the_parameters_as_the_stage_s_judge_takes_them(self):
        import s4_judge
        par = W.params(plan(SEARCH, 0))
        self.assertEqual((par[19] >> 31, s4_judge.params_valid(par)), (1, True))
        self.assertFalse(s4_judge.params_valid(par[:23] + [par[23] | 0x100] + par[24:]), "a word for COR1 with RBCRC_EN: the image refuses the run")
        self.assertTrue(s4_judge.params_valid(par[:23] + [par[23] | 0x200] + par[24:]), "another bit of that word is not the judge's to refuse")
        self.assertFalse(s4_judge.params_valid(par[:20] + [0] + par[21:]), "the bit of bit 31 is of a run that writes, and of no other")
        self.assertFalse(s4_judge.params_valid(par[:19] + [par[19] | 1 << 30] + par[20:]))

    def test_a_run_whose_word_for_cor1_changed_under_it(self):
        """The image's gate at a write: COR1 reads with RBCRC_EN, and the block of parameters was changed after the start
        to say so too. Nothing is written; and the judge, which holds the run to the block it was planned with, fails it."""
        r = M.Run(plan(SEARCH, 0), fault="parcor1", env={"SM_CREG": f"cor1:{W.COR1 | 0x100:x}"})
        v = judged(SEARCH, 0, r)
        import s4_judge
        self.assertEqual((r.written, r.status, v["verdict"]), ([], 0xB00 | s4_judge.C_W_GATE, "FAIL"))
        self.assertTrue(has(v, f"the gate recorded is 0x4; by the registers read before the first state it is 3 ({s4_judge.GATES[3]})"), v["problems"][:4])
        self.assertNotIn(4, s4_judge.GATES, "the judge has no fourth gate of its own: a result it takes as planned cannot have come to it")
        self.assertTrue(has(v, "RBCRC_EN IS SET in COR1"), v["problems"])


class TheCommand(unittest.TestCase):
    def test_it_judges_a_stored_result(self):
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramp_judge.py")], capture_output=True, text=True)
        self.assertEqual((r.returncode, "judges a stored result as that set" in r.stdout), (2, True))
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramp_judge.py"), "/nonexistent/result.bin", "bram_16_0"], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip().startswith("the result cannot be read")), (2, True))
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramp_judge.py"), "x", "bram_13_0"], capture_output=True, text=True)
        self.assertEqual((r.returncode, "judges a stored result as that set" in r.stdout, "cannot be read" in r.stdout), (2, True, False), "a set of BRAM.11 is none of this judge's")
        import contextlib
        import io
        import s1a_run
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)
        r0, _ = clean(SEARCH, 0)                            # a run of the made-up device is not the board's: judged as the board's set, it fails, and the command says so
        path = Path(scratch_dirs.mkdtemp(prefix="smjudged_")) / "result.bin"
        path.write_bytes(array("I", r0.words).tobytes())
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramp_judge.py"), str(path), "bram_16_0"], capture_output=True, text=True)
        self.assertEqual((r.returncode, json.loads(r.stdout)["verdict"]), (1, "INVALID"), r.stderr[-300:])

        class Passes:
            judge = staticmethod(lambda words, known, planned: {"verdict": "PASS", "words": len(words), "known": known, "planned": planned})
        out = io.StringIO()
        with mock.patch.dict(J.SETS, {"bram_16_0": Passes}), mock.patch.object(s1a_run, "known_for", lambda name: {"known for": name}), \
                mock.patch.object(s1a_run, "set_of", lambda name: {"the set": name}), mock.patch.object(s1a_run, "planned_words", lambda exp: [exp["the set"]]), contextlib.redirect_stdout(out):
            rc = J.main(["bramp_judge.py", str(path), "bram_16_0"])
        self.assertEqual((rc, json.loads(out.getvalue())), (0, {"verdict": "PASS", "words": len(r0.words), "known": {"known for": "bram_16_0"}, "planned": ["bram_16_0"]}))
        path.write_bytes(path.read_bytes()[:-1])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = J.main(["bramp_judge.py", str(path), "bram_16_0"])
        self.assertEqual((rc, out.getvalue().strip()), (2, "the result is not a whole number of words"))


if __name__ == "__main__":
    unittest.main()
