"""BRAM, the host side without the chains: the states and lists, the judge of a run, the decoding, bit 5 —
docs/bram_plan.md, sections 3, 4 and 11. The device is made up (tests/bram_made_up.py); nothing here touches a board."""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bram_bit5 as B5  # noqa: E402
import bram_decode as D  # noqa: E402
import bram_judge as J  # noqa: E402
import bram_made_up as M  # noqa: E402
import bram_states as st  # noqa: E402
import check_word  # noqa: E402
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import scratch_dirs  # noqa: E402
from s2_5_made_up import once  # noqa: E402
from test_check_word import small  # noqa: E402

DESIGN = json.loads(st.DESIGN.read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
PL = 0x40000000


def generator():
    spec = importlib.util.spec_from_file_location("make_bram_a", ROOT / "pl" / "bram_a" / "make_bram_a.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def in_columns_2_to_4() -> dict:
    """Candidates where the prediction has them — in no program under test."""
    return {"frames_with_candidates": [e["far"] for e in CENSUS["entries"] if e["block_type"] == 1 and e["column"] >= 2]}


class States(unittest.TestCase):
    def test_the_contents_are_the_generator_s(self) -> None:
        g = generator()
        ram = DESIGN["ram"]
        self.assertEqual((len(ram["sites"]), ram["words"], ram["width"], len(st.DIGIT), len(st.HASHED), st.CONFIRMS, st.LOADED_WITH), (60, 1024, 36, 22, 18, "w19", "w0"))
        for name in ("zero", "one", "d0", "d5", "d6", "d15", "d16", "d21", "w0", "w1", "w18", "w19"):
            k = st.number_of(DESIGN, name)
            self.assertEqual(g.name_of(k), name)
            every = st.words_of(DESIGN, name)
            self.assertEqual(len(every), 60 * 1024)
            for site, index in ((0, 0), (0, 1), (1, 513), (59, 1023), (37, 77)):
                self.assertEqual(every[site * 1024 + index], g.word(k, site, index), (name, site, index))
        for name in ("zero", "d7", "w0", "w19"):
            self.assertEqual(st.signature(DESIGN, name), g.signature(g.every_word(st.number_of(DESIGN, name), 60)), name)
        self.assertEqual(st.differing(DESIGN, "w1", "w2"), g.differing(st.number_of(DESIGN, "w1"), st.number_of(DESIGN, "w2"), 60))
        with self.assertRaises(ValueError):
            st.number_of(DESIGN, "w20")

    def test_a_digit_content_spells_the_number_of_every_cell(self) -> None:
        d = M.design()
        numbers = st.numbers(d)
        self.assertEqual((len(numbers), len(set(numbers))), (M.SITES * M.WORDS * M.WIDTH, M.SITES * M.WORDS * M.WIDTH))
        self.assertEqual(sorted(numbers), sorted(M.numbers()))
        for n in numbers[::37]:
            self.assertEqual(sum(st.cell(d, f"d{j}", n) << j for j in range(22)), n)
            self.assertEqual((st.cell(d, "zero", n), st.cell(d, "one", n)), (0, 1))
        site, address, bit = 3, 5, 35
        n = site << 16 | address << 6 | bit
        self.assertEqual(st.cell(d, "w7", n), st.words_of(d, "w7")[site * M.WORDS + address] >> bit & 1)
        for none in (M.SITES << 16, M.WORDS << 6, 36, 5 << 16 | 7 << 6 | 36):   # a site, an address, a bit the design has not
            with self.assertRaises(ValueError, msg=none):
                st.cell(d, "zero", none)

    def test_every_content_is_checked_against_one_that_differs(self) -> None:
        for d in (DESIGN, M.design()):
            for name in ("w0",) + st.UNIFORM + st.DIGIT + st.HASHED + (st.CONFIRMS,):
                other = st.control_of(d, name)
                self.assertNotEqual(other, name)
                self.assertGreater(st.differing(d, name, other), 0, (name, other))

    def test_the_words_read_alone(self) -> None:
        for d in (DESIGN, M.design()):
            n = len(d["ram"]["sites"])
            before, after = st.probes(d, "w3", 0), st.probes(d, "w3", 1)
            self.assertEqual((len(before), len(after)), (st.PROBES, st.PROBES))
            self.assertEqual({s: sum(1 for x, _ in before if x == s) for s in range(n)}, {s: st.PROBES // n for s in range(n)})
            self.assertTrue(all(a < d["ram"]["words"] for _, a in before + after))
            self.assertNotEqual(before, after)
            self.assertNotEqual(before, st.probes(d, "w4", 0))

    def test_the_states_of_the_steps(self) -> None:
        names = lambda step: [s["name"] for s in st.states_of(step, DESIGN)]   # noqa: E731
        self.assertEqual(names(1), ["as loaded", "as loaded, the clock stopped", "zero", "one"])
        self.assertEqual(names(st.FIRST), ["as loaded", "zero", "one"], "BRAM.1 as it was first planned, of which a run is stored")
        self.assertEqual(names(2), [f"d{j}" for j in range(22)] + [f"w{m}" for m in range(1, 19)])
        self.assertEqual((names(3), names(4)), (["w19"], ["w1, in use"]))
        self.assertEqual((st.PLANS, st.STEPS, st.STEP_OF), ((0, 1, 2, 3, 4), (1, 2, 3, 4), {0: 1, 1: 1, 2: 2, 3: 3, 4: 4}))
        for step in (st.FIRST, 1):
            first = st.states_of(step, DESIGN)[0]
            self.assertEqual((first["content"], first["filled"], first["stopped"]), ("w0", False, False), "the first state is what the bitstream loaded: nothing is filled")
        second = st.states_of(1, DESIGN)[1]
        self.assertEqual((second["content"], second["filled"], second["stopped"], second["kind"]), ("w0", False, True, "as loaded"), "the same content, and nothing filled")
        self.assertTrue(all(s["filled"] for step in st.PLANS for s in st.states_of(step, DESIGN)[{st.FIRST: 1, 1: 2}.get(step, 0):]))
        self.assertEqual([s["in_use"] for step in st.STEPS for s in st.states_of(step, DESIGN)].count(True), 1)
        self.assertEqual([(step, s["name"]) for step in st.PLANS for s in st.states_of(step, DESIGN) if s["stopped"]], [(1, st.STOPPED)])
        self.assertEqual({step: {s["moves_told"] for s in st.states_of(step, DESIGN)} for step in st.PLANS}, {0: {False}, 1: {True}, 2: {True}, 3: {True}, 4: {True}},
                         "an output that moves fails a run of the first plan and of no other")
        for step in st.PLANS:
            self.assertEqual(len(st.states_of(step, DESIGN)) % st.STATES_A_RUN[step], 0)
        for none in (5, -1):
            with self.assertRaises(ValueError):
                st.states_of(none, DESIGN)

    def test_the_list_of_accesses_asks_and_compares_nothing_on_the_board(self) -> None:
        reg = st9.registers(DESIGN)
        for step in st.PLANS:
            entries, held = st.accesses(st.states_of(step, DESIGN)[:st.STATES_A_RUN[step]], DESIGN)
            self.assertEqual({kind for kind, _, _ in entries}, {st.A_READ, st.A_WRITE, st.A_MARK}, "the prober compares nothing: the judge holds every reading")
            self.assertEqual({a for kind, a, _ in entries if kind == st.A_WRITE}, {reg["COMMAND"], reg["WORD"]})
            self.assertEqual(st9.may_write(entries, DESIGN), 0x00001010)
            self.assertEqual(len(held), sum(1 for kind, _, _ in entries if kind != st.A_MARK))
            self.assertEqual([h is None for h in held], [kind == st.A_WRITE for kind, _, _ in entries if kind != st.A_MARK])
            marks = [v for kind, _, v in entries if kind == st.A_MARK]
            self.assertEqual(marks, [st.MARK_FRAMES, st.MARK_END] * st.STATES_A_RUN[step])
            sides = [h["side"] for h in held if h is not None and h["state"] == 0]
            self.assertEqual(sides, sorted(sides), "everything of side 0 is asked before the frames, everything of side 1 after")
        with self.assertRaises(ValueError) as e:                        # more entries than the prober takes
            st.accesses(st.states_of(2, DESIGN) + st.states_of(2, DESIGN)[:5], DESIGN)
        self.assertIn(f"a list holds {st.ACC_MAX}", str(e.exception))
        self.assertLessEqual(len(st.accesses(st.states_of(2, DESIGN), DESIGN)[0]), st.ACC_MAX)
        entries, held = st.accesses(st.states_of(1, DESIGN), DESIGN)
        fills = [v & 0x3F for kind, a, v in entries if kind == st.A_WRITE and a == reg["COMMAND"] and v >> 8 & 0xF == DESIGN["do"]["fill"]]
        self.assertEqual(fills, [st.number_of(DESIGN, "zero"), st.number_of(DESIGN, "one")], "the state as loaded is filled with nothing")
        known = [h for h in held if h is not None and h["wanted"] is not None]
        unknown = {h["what"] for h in held if h is not None and h["wanted"] is None}
        self.assertEqual(unknown, {"the counter", "the die's number, low", "the die's number, high"})
        self.assertEqual(sum(1 for h in known if h["what"] == "a word"), 4 * 2 * st.PROBES)
        in_use, held_4 = st.accesses(st.states_of(4, DESIGN), DESIGN)
        sweeps = [v >> 8 & 0xF for kind, a, v in in_use if kind == st.A_WRITE and a == reg["COMMAND"]]
        self.assertIn(DESIGN["do"]["sweep"], sweeps)
        self.assertLess(sweeps.index(DESIGN["do"]["sweep"]), sweeps.index(DESIGN["do"]["end"]))
        at = [k for k, (kind, _, v) in enumerate(in_use) if kind == st.A_MARK and v == st.MARK_FRAMES][0]
        began = [k for k, (kind, a, v) in enumerate(in_use) if kind == st.A_WRITE and a == reg["COMMAND"] and v >> 8 & 0xF == DESIGN["do"]["sweep"]][0]
        ended = [k for k, (kind, a, v) in enumerate(in_use) if kind == st.A_WRITE and a == reg["COMMAND"] and v >> 8 & 0xF == DESIGN["do"]["end"]][0]
        self.assertTrue(began < at < ended, "the design reads its memories while the frames are read")
        self.assertEqual({h["what"] for h in held_4 if h is not None and h["wanted"] is None} - unknown,
                         {"the passes of the sweep", "the words the sweep found unlike", "the signature of the sweep's last pass", "the state"})

    def test_the_clock_is_stopped_over_the_frames_of_one_state_and_a_moved_output_has_its_reading(self) -> None:
        """Section 16: the second state of BRAM.1 has the memories' clock stopped from before its frames until after
        them, nothing is begun meanwhile, and the readings that would say "an output moved" are named in every plan
        but the first."""
        reg, do = st9.registers(DESIGN), DESIGN["do"]
        entries, held = st.accesses(st.states_of(1, DESIGN), DESIGN)
        writes = [(k, v) for k, (kind, a, v) in enumerate(entries) if kind == st.A_WRITE and a == reg["COMMAND"]]
        stops = [k for k, v in writes if v & st.STOP]
        self.assertEqual((st.STOP, len(stops)), (0x8000, 1), "one write stops the clock")
        marks = [k for k, (kind, _, v) in enumerate(entries) if kind == st.A_MARK]
        self.assertTrue(marks[1] < stops[0] < marks[2] - 1, "in the second state, before its frames")
        self.assertEqual(entries[stops[0]][2], st.STOP | DESIGN["show"]["state"] << 12, "and does nothing else: no fill, no check, no content")
        goes = [k for k, v in writes if k > stops[0]][0]               # the next write of COMMAND lets it go again
        self.assertEqual(entries[goes][2], DESIGN["show"]["state"] << 12)
        frames = [k for k, (kind, _, v) in enumerate(entries) if kind == st.A_MARK and v == st.MARK_FRAMES][1]
        self.assertTrue(stops[0] < frames < goes < marks[3])
        between = entries[stops[0] + 1:goes]
        self.assertEqual([(kind, a) for kind, a, _ in between],
                         [(st.A_READ, reg["OTHER"]), (st.A_READ, reg["COUNT"]), (st.A_MARK, 0), (st.A_READ, reg["COUNT"]), (st.A_READ, reg["OTHER"])],
                         "while the clock is stopped the state and the counter are read, and nothing is written")
        tell = lambda hs: [(h["state"], h["side"], h["what"], h["wanted"], h["moved"]) for h in hs if h is not None and "moved" in h]   # noqa: E731
        self.assertEqual(tell(held), [(0, 1, "the state", 4, 5), (1, 1, "the state, the clock stopped", 6, 7), (1, 1, "the state", 4, 5), (2, 1, "the state", 4, 5), (3, 1, "the state", 4, 5)])
        self.assertEqual([(h["state"], h["side"], h["wanted"]) for h in held if h is not None and h["what"] == "the state, the clock stopped" and "moved" not in h], [(1, 0, 6)])
        self.assertEqual([(h["state"], h["wanted"]) for h in held if h is not None and h["what"] == "the state" and h["side"] == 0], [(0, 4), (1, 4), (2, 4), (3, 4)])
        for step, n in ((2, 4), (3, 1)):
            _, its = st.accesses(st.states_of(step, DESIGN)[:n], DESIGN)
            self.assertEqual(tell(its), [(k, 1, "the state", 4, 5) for k in range(n)], step)
        for step in (st.FIRST, 4):                                      # the first plan holds the reading to the plan; a memory in use is held to nothing there
            first, its = st.accesses(st.states_of(step, DESIGN), DESIGN)
            self.assertEqual(tell(its), [], step)
            self.assertFalse(any(kind == st.A_WRITE and v & st.STOP for kind, _, v in first))
        old, _ = st.accesses(st.states_of(st.FIRST, DESIGN), DESIGN)
        self.assertEqual([h["wanted"] for h in st.accesses(st.states_of(st.FIRST, DESIGN), DESIGN)[1] if h is not None and h["what"] == "the state"], [4] * 6)
        import struct
        words = st9.acc_words(old, DESIGN)
        self.assertEqual(struct.pack("<%dI" % len(words), *words), (ROOT / "evidence" / "bram_1_17A6" / "run00" / "acc.bin").read_bytes(),
                         "the first plan's list is the list the stored run was given, word for word")

    def test_where_the_records_of_a_result_begin_is_what_the_lists_give(self) -> None:
        for d in (DESIGN, M.design()):
            for step in st.PLANS:
                entries, _ = st.accesses(st.states_of(step, d)[:st.STATES_A_RUN[step]], d)
                self.assertEqual(64 + st9.FIXED_BLOCK + 2 * len(st9.planned_log(entries, d)), st.HDR[step], step)
        self.assertEqual(st.HDR, {0: 4522, 1: 6004, 2: 6002, 3: 1568, 4: 1582})
        self.assertEqual(st.READS_A_LIST, {0: 172, 1: 129, 2: 129, 3: 178, 4: 178})
        self.assertEqual((st.STATES_A_RUN, st.RUNS_MAX), ({0: 3, 1: 4, 2: 4, 3: 1, 4: 1}, {0: 3, 1: 4, 2: 40, 3: 3, 4: 3}))
        for step in st.PLANS:
            self.assertLessEqual(st.HDR[step] + (4 + st.STATES_A_RUN[step] * st.READS_A_LIST[step]) * st.REC, st.MAX_WORDS)

    def test_the_runs_over_the_device(self) -> None:
        for step, lists in ((st.FIRST, [172, 129, 129]), (1, [129, 86, 129, 86]), (3, [172, 129, 129])):
            runs = st.runs(step, DESIGN, CENSUS)
            self.assertEqual([len(r["reads"]) for r in runs], lists)
            self.assertEqual(sorted(far + j for r in runs for far, n in r["reads"] for j in range(n)),
                             sorted(int(e["far"], 16) for e in CENSUS["entries"] if e["block_type"] == 1), "every address of block type 1, once")
            self.assertEqual([len(r["states"]) for r in runs], [st.STATES_A_RUN[step]] * len(lists))
        p = st.plan("run 0 of BRAM.1", None, DESIGN, CENSUS)
        self.assertEqual((p["step"], p["index"], p["of"], len(p["entries"]), p["result_words"], p["may_write"]), (1, 0, 3, 2226, 254122, 0x1010))
        self.assertEqual((p["reads"][0], p["reads"][-1]), ((0x00800000, 3), (0x008001FE, 2)))
        p = st.plan("run 0 of BRAM.1b", None, DESIGN, CENSUS)
        self.assertEqual((p["step"], p["index"], p["of"], len(p["entries"]), p["result_words"], p["may_write"]), (1, 0, 4, 2969, 255604, 0x1010))
        self.assertEqual((p["reads"][0], p["reads"][-1]), ((0x00800000, 3), (0x0080017E, 2)))
        self.assertEqual(st.plan("run 3 of BRAM.1b", None, DESIGN, CENSUS)["result_words"], 6004 + (4 + 4 * 86) * 480)
        two = st.runs(2, DESIGN, CENSUS, in_columns_2_to_4())
        self.assertEqual((len(two), {len(r["reads"]) for r in two}, {len(r["states"]) for r in two}), (20, {129}, {4}))
        self.assertEqual([s["name"] for r in two[:10] for s in r["states"]], list(st.DIGIT + st.HASHED), "the first list under every content, then the second")
        self.assertEqual(two[0]["reads"], two[9]["reads"])
        self.assertNotEqual(two[0]["reads"], two[10]["reads"])
        self.assertEqual(st.plan("run 19 of BRAM.2", None, DESIGN, CENSUS, in_columns_2_to_4())["result_words"], 255602)
        self.assertEqual(len(st.runs(4, DESIGN, CENSUS, in_columns_2_to_4())), 2)

    def test_what_no_plan_is_made_for(self) -> None:
        cand = in_columns_2_to_4()
        for kind, share, candidates, why in (("run 0 of BRAM.1", 0, None, "is one run"), ("run 3 of BRAM.1", None, None, "no run of the kind"),
                                             ("run 0 of BRAM.1b", 0, None, "is one run"), ("run 4 of BRAM.1b", None, None, "no run of the kind"),
                                             ("run 0 of BRAM.9", None, None, "no run of the kind"), ("run 0 of BRAM.2", None, None, "what BRAM.1 found is not given"),
                                             ("run 20 of BRAM.2", None, cand, "BRAM.2 has 20 runs"), ("run 2 of BRAM.4", None, cand, "BRAM.4 has 2 runs"),
                                             ("run 0 of BRAM.2", None, {"frames_with_candidates": []}, "no candidate"),
                                             ("run 0 of BRAM.2", None, {"frames_with_candidates": ["0x00000b99"]}, "no address of block type 1")):
            with self.assertRaises(ValueError) as e:
                st.plan(kind, share, DESIGN, CENSUS, candidates)
            self.assertIn(why, str(e.exception), kind)
        with self.assertRaises(ValueError) as e:                         # more runs than the run script has sets for
            st.plan("run 0 of BRAM.2", None, dict(DESIGN, reads_a_run=43), CENSUS, cand)
        self.assertIn("the run script has sets for 40", str(e.exception))
        from unittest import mock
        with mock.patch.dict(st.HDR, {st.FIRST: 4524}), self.assertRaises(ValueError) as e:   # a list that is not the one the layout was written for
            st.plan("run 0 of BRAM.1", None, DESIGN, CENSUS)
        self.assertIn("the records of this run would begin at word 4522; those of BRAM.1 begin at 4524", str(e.exception))
        with mock.patch.object(st, "MAX_WORDS", 254121), self.assertRaises(ValueError) as e:
            st.plan("run 0 of BRAM.1", None, DESIGN, CENSUS)
        self.assertIn("the result would have 254122 words", str(e.exception))
        with mock.patch.dict(st.HDR, {1: 6002}), self.assertRaises(ValueError) as e:
            st.plan("run 0 of BRAM.1b", None, DESIGN, CENSUS)
        self.assertIn("the records of this run would begin at word 6004; those of BRAM.1b begin at 6002", str(e.exception))
        with mock.patch.dict(st.RUNS_MAX, {1: 3}), self.assertRaises(ValueError) as e:
            st.plan("run 0 of BRAM.1b", None, DESIGN, CENSUS)
        self.assertIn("BRAM.1b needs 4 runs; the run script has sets for 3", str(e.exception))
        for step, index in ((1, 4), (2, 40), (0, 3), (5, 0), (1, -1), (-1, 0)):
            with self.assertRaises(ValueError, msg=(step, index)):
                st.kind_of(step, index)
            with self.assertRaises(ValueError, msg=(step, index)):
                st.set_of(step, index)
        with mock.patch.dict(st.STATES_A_RUN, {2: 7}), self.assertRaises(ValueError) as e:   # forty states are no whole number of runs of seven
            st.runs(2, DESIGN, CENSUS, cand)
        self.assertIn("are not a whole number of runs of 7", str(e.exception))
        with self.assertRaises(ValueError) as e:
            st.plan("run 0 of BRAM.1", None, DESIGN, {"entries": [e for e in CENSUS["entries"] if e["block_type"] == 0]})
        self.assertIn("no address of block type 1", str(e.exception))

    def test_lists_are_whole_columns_about_alike(self) -> None:
        col = lambda k, n: [(k * 0x100 + 3 * j, 3) for j in range(n)]   # noqa: E731
        cols = [col(k, 43) for k in range(10)]
        lists = st.lists_of(cols, 172)
        self.assertEqual([len(x) for x in lists], [172, 129, 129])
        self.assertEqual([r for x in lists for r in x], [r for c in cols for r in c])
        self.assertEqual([len(x) for x in st.lists_of(cols, 178)], [172, 129, 129])
        self.assertEqual([len(x) for x in st.lists_of(cols, 430)], [430])
        self.assertEqual([len(x) for x in st.lists_of(cols[:6], 129)], [129, 129])
        self.assertEqual(st.lists_of([[], col(0, 2), []], 5), [col(0, 2)])
        self.assertEqual([len(x) for x in st.lists_of([col(k, 3) for k in range(3)], 5)], [3, 3, 3], "two lists would be as few as hold nine reads, and one of them too long")
        # Where the lists cannot be alike they are as they were filled: a long column after short ones (the rule
        # alone put all of it into the first list and refused: the review of 93dff83, docs/bram_plan.md, section 12).
        long_last = [col(0, 1), col(1, 1), col(2, 43)]
        self.assertEqual(st.lists_of(long_last, 44), [col(0, 1) + col(1, 1), col(2, 43)])
        self.assertEqual([len(x) for x in st.lists_of([col(k, n) for k, n in enumerate((3, 3, 1, 1, 1, 1))], 5)], [3, 5, 2], "alike they would be 6, 1 and 3")
        self.assertEqual([len(x) for x in st.lists_of([col(k, n) for k, n in enumerate((2, 2, 1))], 3)], [2, 3], "as few as hold them, and not three")
        self.assertEqual([len(x) for x in st.lists_of([col(k, 5) for k in range(4)], 5)], [5, 5, 5, 5])
        for bad, why in (([col(0, 6)], "a column needs more"), ([col(0, 1), col(1, 6), col(2, 1)], "a column needs more than the 5 reads a list holds"), ([[]], "nothing to read")):
            with self.assertRaises(ValueError) as e:
                st.lists_of(bad, 5)
            self.assertIn(why, str(e.exception))

    def test_the_sets_and_what_the_run_script_has_of_them(self) -> None:
        self.assertEqual(len(st.SETS), sum(st.RUNS_MAX.values()))
        self.assertEqual((st.set_of(1, 0), st.set_of(2, 7), st.set_of(2, 39), st.kind_of(2, 7)), ("bram_1b_0", "bram_2_07", "bram_2_39", "run 7 of BRAM.2"))
        self.assertEqual((st.set_of(st.FIRST, 0), st.kind_of(st.FIRST, 2), st.set_of(1, 3), st.kind_of(1, 3)), ("bram_1_0", "run 2 of BRAM.1", "bram_1b_3", "run 3 of BRAM.1b"))
        self.assertEqual((len(st.SETS), len(st.KINDS), list(st.SETS)[:8]), (53, 53, ["bram_1_0", "bram_1_1", "bram_1_2", "bram_1b_0", "bram_1b_1", "bram_1b_2", "bram_1b_3", "bram_2_00"]))
        self.assertEqual({n for n, m in s1a_run.STAGES.items() if "bram" in m and m["known"] == st.DESIGN}, set(st.SETS))     # those of bram_b are another design's
        self.assertEqual(set(J.SETS), set(st.SETS))
        before = max(m["judge"].HDR + m["judge"].MAX_RECORDS * m["judge"].REC for n, m in s1a_run.STAGES.items() if n not in st.SETS)
        self.assertEqual((before, s1a_run.MAX_RESULT_WORDS), (262110, 262110), "no set of these has a larger result than the sets before them")
        for name, (step, index) in st.SETS.items():
            m = s1a_run.STAGES[name]
            layout = m["judge"]
            self.assertEqual((layout.KIND, layout.HDR, layout.REC, layout.STAGE, m["bram"]), (st.kind_of(step, index), st.HDR[step], 480, 9, st.kind_of(step, index)))
            self.assertEqual("candidates" in m, step in (2, 4), name)
            self.assertEqual((s1a_run.PLANS_AT_RUN_TIME[name], s1a_run.PLANNED_BY[name]), (layout.KIND, st))
            self.assertIn(layout.KIND, s1a_run.ONE_RUN)
            same = {other for other, x in s1a_run.STAGES.items() if (x["judge"].HDR, x["judge"].REC) == (layout.HDR, layout.REC)}
            self.assertEqual(same, {n for n, (s, _) in st.SETS.items() if s == step}, "no other stage's result can be taken for one of this step")

    def test_the_run_script_plans_a_run_and_refuses_what_has_none(self) -> None:
        M.prepared()
        exp = json.loads(s1a_run.STAGES["bram_1_1"]["expected"].read_text())
        p = [int(w, 16) for w in exp["params"]]
        self.assertEqual((p[2], p[3], p[4], p[5], p[26]), (9, 0, 0x00C0027F, 0xB99, 0x42524131))
        self.assertEqual((exp["pl_design"]["card_name"], exp["pl_design"]["sha256"]), ("bram_a.bit", json.loads((ROOT / "pl" / "bram_a" / "build.json").read_text())["bitstream"]["sha256"]))
        planned = s1a_run.with_plan("bram_1_1", exp, None)
        self.assertEqual((planned["plan"]["kind"], planned["plan"]["states"], planned["plan"]["reads"], planned["result_words"]), ("run 1 of BRAM.1", 3, 129, 192202))
        self.assertEqual([int(planned["params"][i], 16) for i in (7, 16, 18, 19)], [3, 129, 2226, 0x1010])
        with self.assertRaises(ValueError) as e:
            s1a_run.with_plan("bram_1_1", exp, 0)
        self.assertEqual(str(e.exception), "run 1 of BRAM.1 is one run")
        again = json.loads(s1a_run.STAGES["bram_1b_1"]["expected"].read_text())   # and as the step is run since: the same set in all but its name
        self.assertEqual({k: v for k, v in again.items() if k != "stage"}, {k: v for k, v in exp.items() if k != "stage"})
        self.assertEqual((exp["stage"], again["stage"]), ("BRAM.1, block RAM — run 1, under the design bram_a", "BRAM.1b, block RAM — run 1, under the design bram_a"))
        planned = s1a_run.with_plan("bram_1b_1", again, None)
        self.assertEqual((planned["plan"]["kind"], planned["plan"]["states"], planned["plan"]["reads"], planned["result_words"]), ("run 1 of BRAM.1b", 4, 86, 173044))
        self.assertEqual([int(planned["params"][i], 16) for i in (7, 16, 18, 19)], [4, 86, 2969, 0x1010])
        with self.assertRaises(ValueError) as e:
            s1a_run.with_plan("bram_1b_1", again, 0)
        self.assertEqual(str(e.exception), "run 1 of BRAM.1b is one run")
        self.assertEqual((s1a_run.STAGES["bram_2_00"]["candidates"], s1a_run.STAGES["bram_4_0"]["candidates"], "candidates" in s1a_run.STAGES["bram_3_0"]),
                         (st.CANDIDATES, st.CANDIDATES, False), "steps 2 and 4 read over what BRAM.1 found, where its chain wrote it")
        with mock.patch.dict(s1a_run.STAGES["bram_2_00"], {"candidates": st.CANDIDATES.with_name("not_there.json")}):    # as it was until BRAM.1 was stored
            with self.assertRaises(ValueError) as e:
                s1a_run.known_for("bram_2_00")
        self.assertIn("that is not stored (evidence/bram_1b_17A6/not_there.json)", str(e.exception))
        self.assertEqual(s1a_run.known_for("bram_2_00")["bram_run"], "run 0 of BRAM.2", "BRAM.1 is stored since 2026-12-23")
        self.assertEqual(s1a_run.known_for("bram_3_2")["bram_run"], "run 2 of BRAM.3")


FAULTS = (("ginit", "state as loaded, before the frames, PL access 2: the signature reads", None),
          ("gnofill", "state zero, before the frames", None),
          ("gliar", "the words that differ from w1 reads 0x0; the plan has", None),
          ("gdisturb@5", "state as loaded, after the frames", False),
          ("gdisturb@20", "state zero, after the frames", False),
          ("gmoved@5", "the state reads 0x5; the plan has 0x4", False),
          ("plflip@40", "before the frames, PL access 59: a word (site 5, address 4) reads", None),
          ("plflip@300", "after the frames, PL access 450: a word (site 4, address 3) reads", False),
          ("countstuck", "the design's clock did not go on", True),
          ("plid", "the run did not complete: status 0xa02", None))


class Judge(unittest.TestCase):
    @staticmethod
    def clean(step: int, index: int = 0):
        return once(f"bram clean {step} {index}", lambda: M.twin(step, index))

    def test_a_run_of_every_step_on_the_twin(self) -> None:
        reg = st9.registers(M.design())
        for step in st.PLANS:
            p, r, k = self.clean(step)
            v = M.judged(p, r, k)
            self.assertEqual((v["verdict"], v["problems"], r.rc, r.status, r.violations), ("PASS", [], 0, 1, []), step)
            layout = J.SETS[st.set_of(step, 0)]
            self.assertEqual((len(r.words), r.words[7], r.words[6]), (p["result_words"], layout.HDR, layout.REC))
            self.assertLessEqual(r.words[3], layout.MAX_RECORDS)
            self.assertEqual({a for a, wrote, _ in r.pl_accesses() if wrote}, {reg["COMMAND"], reg["WORD"]}, "the design is written at two registers and nowhere else")
            self.assertEqual(v["run"], {"kind": st.kind_of(step, 0), "step": st.STEP_OF[step], "index": 0, "states": [s["name"] for s in p["states"]]})
            self.assertEqual(v["memory"].get("an_output_moved_in"), None if step in (st.FIRST, 4) else [], step)
            self.assertEqual([s.get("an_output_moved") for s in v["memory"]["states"]],
                             [None if step in (st.FIRST, 4) else dict({"the state": False}, **({"the state, the clock stopped": False} if s["stopped"] else {})) for s in p["states"]])
            self.assertEqual((v["pl"]["id"], v["pl"]["die"]), ("0x42524131", "0x05457494e495754"))
            self.assertEqual(v["frames_read"], len(p["states"]) * sum(n for _, n in p["reads"]))
            self.assertEqual(layout.judge(r.words, k, r.params and __import__("s2_3_judge").planned_words(r.params, p["reads"], p["entries"], k))["verdict"], "PASS")
        v = M.judged(*self.clean(1))
        self.assertEqual((v["memory"]["left_alone_by_the_reads"], v["memory"]["in_use"]), (True, None))
        self.assertEqual([(s["name"], s["content"], s["before"], s["after"]) for s in v["memory"]["states"]],
                         [(n, c, {"held": True, "unlike": []}, {"held": True, "unlike": []})
                          for n, c in (("as loaded", "w0"), ("as loaded, the clock stopped", "w0"), ("zero", "zero"), ("one", "one"))])
        self.assertTrue(all(int(s["counter"][0], 16) < int(s["counter"][1], 16) for s in v["memory"]["states"]))
        old = M.judged(*self.clean(st.FIRST))                           # the first plan: its verdict has the words the stored run's has, and no others
        self.assertEqual([sorted(s) for s in old["memory"]["states"]], [["after", "before", "content", "counter", "in_use", "name"]] * 3)
        self.assertEqual(sorted(old["memory"]), ["in_use", "left_alone_by_the_reads", "states"])

    def test_what_the_twin_does_wrong_is_named(self) -> None:
        """Under the first plan, in which an output that moves is a reading unlike the plan: as the stored run was judged."""
        for fault, said, left_alone in FAULTS:
            p, r, k = M.twin(st.FIRST, 0, fault=fault)
            v = M.judged(p, r, k)
            self.assertEqual(v["verdict"], "FAIL", fault)
            self.assertTrue(any(said in x for x in v["problems"]), (fault, v["problems"][:3]))
            self.assertEqual(v["memory"]["left_alone_by_the_reads"], left_alone, fault)
            disturbed = any("that is no fault of a program — it is an answer of the device" in x for x in v["problems"])
            self.assertEqual(disturbed, left_alone is False, fault)

    def test_an_output_that_moved_is_told_and_fails_nothing(self) -> None:
        """Section 16. The made-up device reads twelve times a state: reads 1 to 12 as loaded, 13 to 24 with the
        clock stopped, 25 to 36 under zero, 37 to 48 under one."""
        for at, name in ((5, "as loaded"), (15, "as loaded, the clock stopped"), (30, "zero"), (48, "one")):
            p, r, k = M.twin(1, 0, fault=f"gmoved@{at}")
            v = M.judged(p, r, k)
            self.assertEqual((v["verdict"], v["problems"]), ("PASS", []), at)
            self.assertEqual((v["memory"]["an_output_moved_in"], v["memory"]["left_alone_by_the_reads"]), ([name], True), at)
            for s in v["memory"]["states"]:
                self.assertEqual(s["an_output_moved"], dict({"the state": s["name"] == name}, **({"the state, the clock stopped": s["name"] == name} if "stopped" in s["name"] else {})))
                self.assertEqual((s["before"], s["after"]), ({"held": True, "unlike": []}, {"held": True, "unlike": []}), "an output that moved is no reading unlike the plan")
        for step, at in ((2, 3), (3, 4)):
            p, r, k = M.twin(step, 0, fault=f"gmoved@{at}")
            v = M.judged(p, r, k)
            self.assertEqual((v["verdict"], v["memory"]["an_output_moved_in"]), ("PASS", [p["states"][0]["name"]]), step)

    def test_a_cell_that_changed_fails_the_run_whether_an_output_moved_or_not(self) -> None:
        for fault, where, also in (("gdisturb@5", "state as loaded, after the frames", "state as loaded, the clock stopped, before the frames"),
                                   ("gdisturb@15", "state as loaded, the clock stopped, after the frames", None),
                                   ("gdisturb@30", "state zero, after the frames", None)):
            p, r, k = M.twin(1, 0, fault=fault)
            v = M.judged(p, r, k)
            self.assertEqual((v["verdict"], v["memory"]["left_alone_by_the_reads"], v["memory"]["an_output_moved_in"]), ("FAIL", False, []), fault)
            self.assertTrue(any(where in x for x in v["problems"]), (fault, v["problems"][:3]))
            self.assertEqual(any(x.startswith(also) for x in v["problems"]) if also else False, bool(also), "what was loaded stays changed: the next state begins unlike")
            self.assertTrue(any("that is no fault of a program — it is an answer of the device" in x for x in v["problems"]), fault)
        # a state word that is neither the plan's nor the one that says an output moved is a reading unlike the plan
        p, r, k = self.clean(1)
        log_at = 64 + st9.FIXED_BLOCK
        at = {(h["state"], h["side"], h["what"]): i for i, h in enumerate(p["held"]) if h is not None and h["what"].startswith("the state")}
        for key, value, said, left_alone in (((1, 0, "the state, the clock stopped"), 4, "before the frames, PL access {n}: the state, the clock stopped reads 0x4; the plan has 0x6", None),
                                             ((1, 1, "the state, the clock stopped"), 5, "after the frames, PL access {n}: the state, the clock stopped reads 0x5; the plan has 0x6", False),
                                             ((1, 1, "the state"), 6, "after the frames, PL access {n}: the state reads 0x6; the plan has 0x4", False),
                                             ((1, 1, "the state"), 7, "after the frames, PL access {n}: the state reads 0x7; the plan has 0x4", False),
                                             ((0, 1, "the state"), 7, "after the frames, PL access {n}: the state reads 0x7; the plan has 0x4", False),
                                             ((2, 0, "the state"), 5, "before the frames, PL access {n}: the state reads 0x5; the plan has 0x4", None)):
            words = list(r.words)
            words[log_at + 2 * (1 + at[key]) + 1] = value
            v = M.judged(p, r, k, words)
            self.assertEqual((v["verdict"], v["memory"]["left_alone_by_the_reads"]), ("FAIL", left_alone), key)
            self.assertIn(f"state {p['states'][key[0]]['name']}, " + said.format(n=at[key] + 1), v["problems"])
            self.assertEqual(v["memory"]["an_output_moved_in"], [], "only the reading that says an output moved and nothing else is told as that")

    def test_a_memory_changed_by_the_reads_is_an_answer_and_fails_the_run(self) -> None:
        p, r, k = M.twin(3, 0, fault="gdisturb@4")
        v = M.judged(p, r, k)
        s = v["memory"]["states"][0]
        self.assertEqual((v["verdict"], s["before"]["held"], s["after"]["held"], v["memory"]["left_alone_by_the_reads"]), ("FAIL", True, False, False))
        self.assertEqual([u["what"] for u in s["after"]["unlike"]][:2], ["the signature", "the words that differ from the state's content"])
        self.assertTrue(all(u["read"] != u["wanted"] for u in s["after"]["unlike"]))
        self.assertTrue(any("nothing may be built on this run" in x for x in v["problems"]))

    def test_a_memory_in_use(self) -> None:
        v = M.judged(*self.clean(4))
        s = v["memory"]["states"][0]
        self.assertEqual(v["memory"]["in_use"], {"passes": s["passes_of_the_sweep"], "found_unlike": 0, "what_the_memories_hold_afterwards_is_the_content": True})
        self.assertGreater(s["passes_of_the_sweep"], 0)
        self.assertEqual((s["in_use"], s["the_last_pass_is_the_content"], s["state_after_the_sweep"]), (True, True, 4))
        for fault, unlike, holds in (("gsweep@3", 3, True), ("gdisturb@4", None, False)):   # what the design counts is a finding: it fails nothing
            p, r, k = M.twin(4, 0, fault=fault)
            v = M.judged(p, r, k)
            self.assertEqual((v["verdict"], v["problems"]), ("PASS", []), fault)
            self.assertEqual(v["memory"]["in_use"]["what_the_memories_hold_afterwards_is_the_content"], holds, fault)
            self.assertEqual(v["memory"]["states"][0]["the_last_pass_is_the_content"], holds, fault)
            self.assertGreater(v["memory"]["in_use"]["found_unlike"], 0)
            if unlike is not None:
                self.assertEqual(v["memory"]["in_use"]["found_unlike"], unlike)
        p, r, k = M.twin(4, 0, fault="countstuck")
        self.assertEqual(M.judged(p, r, k)["verdict"], "FAIL")
        p, r, k = self.clean(4)
        entries = [e for e in p["entries"]]
        reg = st9.registers(M.design())
        at = [i for i, (kind, a, v) in enumerate(entries) if kind == st.A_WRITE and a == reg["COMMAND"] and v >> 8 & 0xF == M.DESIGN["do"]["sweep"]][0]
        entries[at] = (st.A_WRITE, reg["COMMAND"], entries[at][2] & ~0xF00)         # the sweep is never begun: a list that is not the plan's
        import s2_3_judge
        r2 = M.Run(p, k, entries=entries)
        v = J.judge(r2.words, k, s2_3_judge.planned_words(r2.params, p["reads"], entries, k))
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["the list of accesses is not the one the plan makes for this run"]))
        self.assertEqual(v["memory"]["states"], [], "and nothing is said of the memories from a list that is not the plan's")
        passes = [i for i, h in enumerate(p["held"]) if h is not None and h["what"] == "the passes of the sweep"][0]
        words = list(r.words)
        self.assertGreater(words[64 + st9.FIXED_BLOCK + 2 * (1 + passes) + 1], 0)
        words[64 + st9.FIXED_BLOCK + 2 * (1 + passes) + 1] = 0          # the design says its sweep made no pass
        v = M.judged(p, r, k, words)
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["state w1, in use: the sweep made no whole pass while the frames were read: 0"]))

    def test_a_result_held_to_another_run_or_to_none(self) -> None:
        p, r, k = self.clean(1)
        import s2_3_judge
        planned = s2_3_judge.planned_words(r.params, p["reads"], p["entries"], k)
        self.assertEqual(J.SETS["bram_1b_0"].judge(r.words, k, planned)["verdict"], "PASS")
        for name in ("bram_1b_1", "bram_3_0", "bram_1_0"):
            v = J.SETS[name].judge(r.words, k, planned)
            self.assertNotEqual(v["verdict"], "PASS", name)
            self.assertTrue(any("no plan" in x or "which run" in x for x in v["problems"]), v["problems"][:3])
        other = M.known(1, 1)
        self.assertNotEqual(J.judge(r.words, other, planned)["verdict"], "PASS", "the lists are those of another run")
        self.assertIn("the census was not given: the lists cannot be held to the plan of the run",
                      J.judge(r.words, {kk: vv for kk, vv in k.items() if kk != "census"}, planned)["problems"])
        self.assertIn("no plan can be made for the run: what BRAM.1 found is not given: there is nothing to read the contents over",
                      J.judge(r.words, M.known_for(2, 0), planned)["problems"])
        words = list(r.words); words[4] = 1
        self.assertIn("1 anomalous read(s)", J.judge(words, k, planned)["problems"])
        self.assertNotEqual(J.judge(r.words, {kk: vv for kk, vv in k.items() if kk != "bram_run"}, planned)["verdict"], "PASS")

    def test_a_result_that_was_changed(self) -> None:
        p, r, k = self.clean(1)
        hdr = r.words[7]
        log_at = 64 + st9.FIXED_BLOCK
        readings = [i for i, h in enumerate(x for x in p["held"]) if h is not None and h["what"] == "the signature"]
        for name, at, to in (("a logged signature", log_at + 2 * (1 + readings[0]) + 1, None), ("a word of a frame", hdr + 2 * 480 + 76 + 101 + 7, None),
                             ("the status after a read", hdr + 3 * 480 + 68 + 7, 0), ("the number of records", 3, r.words[3] - 1)):
            words = list(r.words)
            words[at] = words[at] ^ 0x10 if to is None else to
            v = M.judged(p, r, k, words)
            if name == "a word of a frame":                              # a frame is held to nothing by the judge of a run: the chain decodes it
                self.assertEqual(v["verdict"], "PASS", name)
            else:
                self.assertNotEqual(v["verdict"], "PASS", name)
        v = M.judged(p, r, k, r.words[:-1])
        self.assertNotEqual(v["verdict"], "PASS")

    def test_the_frames_of_a_result(self) -> None:
        p, r, k = self.clean(1)
        got = J.frames(r.words)
        self.assertEqual(len(got), 4)
        every = sorted(far + j for far, n in p["reads"] for j in range(n))
        for state in got:
            self.assertEqual(sorted(state["frames"]), every)
            self.assertEqual(sorted(state["bit_5"]), [far for far, _ in p["reads"]])
            self.assertTrue(all(len(f) == 101 for f in state["frames"].values()))
            self.assertFalse(any(state["bit_5"].values()))
        shown = list(r.words)
        shown[r.words[7] + (2 + len(p["reads"]) + 1) * 480 + 68 + 7] |= 0x20   # the second read of the second state
        self.assertEqual([[far for far, bit in state["bit_5"].items() if bit] for state in J.frames(shown)], [[], [p["reads"][1][0]], [], []])
        for state in got:
            pass
        far, w, b = M.at(M.numbers()[0])
        self.assertEqual([state["frames"][far][w] >> b & 1 for state in got], [st.cell(M.design(), "w0", M.numbers()[0])] * 2 + [0, 1])
        self.assertEqual(got[1]["frames"][0x00800100 + 6][4], 0x00020000, "what the frames hold beside the cells is delivered as it is")
        for name, words in (("cut", r.words[:-1]), ("too short", r.words[:20]), ("a status", r.words[:2] + [0xA02] + r.words[3:])):
            with self.assertRaises(ValueError, msg=name):
                J.frames(words)
        words = list(r.words)
        words[r.words[7] + 2 * 480 + 15] ^= 1                            # the first read of the list says it is another
        with self.assertRaises(ValueError):
            J.frames(words)

    def test_content_that_is_not_delivered_fails_no_run(self) -> None:
        p, r, k = M.twin(1, 0, fault="masked")
        v = M.judged(p, r, k)
        self.assertEqual((v["verdict"], v["memory"]["left_alone_by_the_reads"]), ("PASS", True))
        got = J.frames(r.words)
        self.assertEqual(D.candidates(got[2]["frames"], got[3]["frames"]), {}, "that nothing follows is the chain's to say, of all runs together")


def gathered(shows=None, steps=(1, 2, 3)) -> dict:
    """The frames of every state of the steps, read on the twin over the made-up device."""
    def make() -> dict:
        states: dict = {}
        more: dict = {}
        for step in steps:
            if step == 2:                                               # over the frames in which step 1 found candidates, as the chain has it
                more = {"candidates": {"frames_with_candidates": [f"{far:#010x}" for far in sorted(D.candidates(states["zero"], states["one"]))]}}
            k0 = M.known(step, 0, **more)
            for i in range(len(st.runs(step, k0, k0["census"], k0.get("candidates")))):
                p, r, k = M.twin(step, i, k=M.known(step, i, **more), shows=shows)
                assert M.judged(p, r, k)["verdict"] == "PASS"
                for s, f in zip(p["states"], J.frames(r.words)):
                    states.setdefault(s["name"], {}).update(f["frames"])
        return states
    return make() if shows is not None else once("bram frames of every state", make)


class Decode(unittest.TestCase):
    D0 = M.design()

    def test_the_table_is_the_device_s(self) -> None:
        states = gathered()
        found = D.candidates(states["zero"], states["one"])
        self.assertEqual((D.count(found), len(found)), ((1728 + 432, 0), 36), "every cell, and twelve check bits of each of thirty-six frames")
        x = D.cells(self.D0, found, states)
        self.assertEqual((x["cells"], x["cells_with_one_place"], x["without"], x["several"], x["cells_inverted"]), (1728, 1728, 0, 0, 0))
        for n in M.numbers():
            self.assertEqual(D.place_of(x["table"][D.index_of(self.D0, n)]), (*M.at(n), False))
        self.assertEqual(x["false_claimants"], 432)
        self.assertEqual(x["spelled_no_cell"] + sum(x["false_parted_by"].values()), 432)
        self.assertTrue(set(x["false_parted_by"]) <= set(D.ASKED))
        self.assertTrue(all(f["word"] == M.CHECK_WORD for f in x["false"]), "the false claimants are the made-up check bits")
        self.assertEqual(len(x["false"]), D.LISTED)
        self.assertEqual(sum(k * v for k, v in x["cells_by_claims_after_the_digits"].items()), 2160 - x["spelled_no_cell"])
        c = D.confirmed(self.D0, x["table"], states["w19"], "w19")
        self.assertEqual((c["holds"], c["cells"], c["as_the_table_says"], c["wrong"], c["not_read"]), (True, 1728, 1728, 0, 0))
        self.assertTrue(D.confirmed(self.D0, x["table"], states["as loaded"], "w0")["holds"])

    def test_cells_inverted_moved_and_missing(self) -> None:
        numbers = M.numbers()
        inverted, gone, twice = {numbers[5], numbers[777]}, numbers[100], numbers[200]
        spare = (0x00C00100 + 6, 90, 3)                                 # a place of the seventh frame, which holds no cell
        elsewhere = (M.at(numbers[300])[0], 91, 30)                     # in its own frame, where no cell is
        moved = {numbers[300]: elsewhere}
        shows = [s for s in M.places(moved=moved, inverted=inverted, without={gone})] + [(*spare, 1, [twice])]
        states = gathered(shows)
        found = D.candidates(states["zero"], states["one"])
        x = D.cells(self.D0, found, states)
        self.assertEqual((x["without"], x["without_first"], x["several"], x["cells_with_one_place"]), (1, [gone], 1, 1726))
        self.assertEqual(x["several_first"], [{"cell": twice, "places": sorted([[*M.at(twice), False], [*spare, True]])}])
        table = x["table"]
        self.assertEqual((table[D.index_of(self.D0, gone)], table[D.index_of(self.D0, twice)]), (D.NO_PLACE, D.NO_PLACE))
        self.assertEqual(D.place_of(table[D.index_of(self.D0, numbers[300])]), (*elsewhere, False))
        self.assertEqual([D.place_of(table[D.index_of(self.D0, n)]) for n in sorted(inverted)], [(*M.at(n), True) for n in sorted(inverted)])
        self.assertEqual(x["cells_inverted"], 2)
        c = D.confirmed(self.D0, table, states["w19"], "w19")
        self.assertEqual((c["holds"], c["cells"], c["as_the_table_says"]), (False, 1726, 1726), "a table that has not every cell confirms no whole")

    def test_a_bit_that_hangs_on_one_cell_cannot_be_told_from_it(self) -> None:
        n = M.numbers()[300]
        alone = (0x00800180 + 6, 91, 30)                                # a frame with no other cell: its made-up check bits hang on this cell alone
        states = gathered(M.places(moved={n: alone}))
        x = D.cells(self.D0, D.candidates(states["zero"], states["one"]), states)
        self.assertEqual((x["several"], x["without"], x["cells_with_one_place"]), (1, 0, 1727))
        self.assertEqual(x["several_first"][0]["cell"], n)
        self.assertIn([*alone, False], x["several_first"][0]["places"])
        self.assertTrue(all(p[:2] == [alone[0], M.CHECK_WORD] for p in x["several_first"][0]["places"] if p[:3] != list(alone)))
        self.assertEqual(x["table"][D.index_of(self.D0, n)], D.NO_PLACE, "no place is given where two bits read as the cell does under every content")

    def test_what_a_candidate_spells(self) -> None:
        states = gathered()
        found = D.candidates(states["zero"], states["one"])
        spelled = {(far, at): n for far, at, _, n in D.claims(found, states)}
        for n in M.numbers()[::29]:
            far, w, b = M.at(n)
            self.assertEqual(spelled[(far, 32 * w + b)], n)
        for far, w, b, _, of in [s for s in M.places() if s[1] == M.CHECK_WORD and len(s[4]) % 2][:20]:
            sum_ = 0
            for n in of:
                sum_ ^= n
            self.assertEqual(spelled[(far, 32 * w + b)], sum_, "a bit that hangs on many cells spells the sum of their numbers")
        with self.assertRaises(ValueError) as e:
            list(D.claims(found, {k: v for k, v in states.items() if k != "d21"}))
        self.assertIn("the content d21 was not read", str(e.exception))
        short = dict(states, w5={far: f for far, f in states["w5"].items() if far != min(found)})
        with self.assertRaises(ValueError) as e:
            D.cells(self.D0, found, short)
        self.assertIn("under w5 1 frame(s) with candidates were not read", str(e.exception))

    def test_candidates(self) -> None:
        zero = {1: [0, 0b0110, 0], 2: [0, 0, 0], 3: [5, 5, 5]}
        one = {1: [1 << 31, 0b0101, 0], 2: [0, 0, 0], 3: [5, 5, 4]}
        found = D.candidates(zero, one)
        self.assertEqual(found, {1: (1 << 31 | 0b0011 << 32, 0b0010 << 32), 3: (1 << 64, 1 << 64)})
        self.assertEqual(D.count(found), (4, 2))
        self.assertEqual(list(D.bits_of(found[1][0])), [31, 32, 33])
        self.assertEqual(D.as_number([1, 2, 0x80000000]), 1 | 2 << 32 | 0x80000000 << 64)
        for a, b, why in (({1: [0]}, {2: [0]}, "not read over the same frames"), ({1: [0]}, {1: [0, 0]}, "not as many words")):
            with self.assertRaises(ValueError) as e:
                D.candidates(a, b)
            self.assertIn(why, str(e.exception))
        self.assertEqual(D.found_from(json.loads(json.dumps(D.masks(found)))), found)
        self.assertEqual(list(D.masks(found)), ["0x00000001", "0x00000003"])

    def test_cells_by_number(self) -> None:
        d = self.D0
        for i in (0, 1, 35, 36, 287, 288, 1727):
            self.assertEqual(D.index_of(d, D.number_at(d, i)), i)
        self.assertEqual((D.number_at(d, 0), D.number_at(d, 36), D.number_at(d, 288), D.number_at(d, 1727)), (0, 1 << 6, 1 << 16, 5 << 16 | 7 << 6 | 35))
        for n in (36, 8 << 6, 6 << 16, 1 << 21):
            self.assertIsNone(D.index_of(d, n), n)
        p = D.packed(0x00C0027F, 32 * 100 + 31, 1)
        self.assertEqual(D.place_of(p), (0x00C0027F, 100, 31, True))
        self.assertEqual(D.place_of(D.packed(0x00800100, 0, 0)), (0x00800100, 0, 0, False))

    def test_a_table_held_to_frames(self) -> None:
        states = gathered()
        table = D.cells(self.D0, D.candidates(states["zero"], states["one"]), states)["table"]
        for name in ("zero", "d3", "w1", "w18"):
            with self.assertRaises(ValueError) as e:
                D.confirmed(self.D0, table, states["w19"], name)
            self.assertIn("it confirms nothing", str(e.exception))
        self.assertTrue(D.held_to(self.D0, table, states["w1"], "w1")["holds"], "what is not asked to confirm may be held to any content")
        self.assertFalse(D.held_to(self.D0, table, states["w1"], "w2")["holds"])
        n = M.numbers()[1234]
        far, w, b = M.at(n)
        turned = dict(states["w19"]); turned[far] = list(turned[far]); turned[far][w] ^= 1 << b
        c = D.confirmed(self.D0, table, turned, "w19")
        self.assertEqual((c["holds"], c["wrong"], c["wrong_first"], c["as_the_table_says"]), (False, 1, [n], 1727))
        fewer = {f: x for f, x in states["w19"].items() if f != far}
        c = D.confirmed(self.D0, table, fewer, "w19")
        self.assertEqual((c["holds"], c["wrong"], c["not_read"]), (False, 0, sum(1 for m in M.numbers() if M.at(m)[0] == far)))
        self.assertIn(n, [m for m in M.numbers() if M.at(m)[0] == far])

    def test_the_table_as_a_file(self) -> None:
        states = gathered()
        table = D.cells(self.D0, D.candidates(states["zero"], states["one"]), states)["table"]
        table[7] = D.NO_PLACE
        frames, raw = D.table_file(table)
        self.assertEqual((len(raw), len(frames), frames), (4 * 1728, 36, sorted({M.at(n)[0] for n in M.numbers()})))
        self.assertEqual(raw[28:32], b"\xff\xff\xff\xff")
        far, w, b = M.at(M.numbers()[0])
        self.assertEqual(int.from_bytes(raw[:4], "little"), frames.index(far) << 13 | (32 * w + b) << 1)
        self.assertEqual(D.table_from(frames, raw, self.D0), table)
        for bad, why in ((raw[:-4], "bytes"), (raw + b"\0\0\0\0", "bytes")):
            with self.assertRaises(ValueError) as e:
                D.table_from(frames, bad, self.D0)
            self.assertIn(why, str(e.exception))
        with self.assertRaises(ValueError) as e:
            D.table_from(frames[:-1], raw, self.D0)
        self.assertIn("a frame that is not among those listed", str(e.exception))

    def test_what_else_the_frames_hold(self) -> None:
        states = gathered()
        found = D.candidates(states["zero"], states["one"])
        o = D.others(found, {n: states[n] for n in ("as loaded", "zero", "one")})
        self.assertEqual((o["frames"], o["bits_that_are_no_candidates_and_read_one_throughout"], o["places_of_a_frame_with_such"]), (70, 420, 10))
        self.assertEqual(o["in_how_many_frames_by_place"], {f"word {w}, bit 17": 42 for w in M.TEN_WORDS})
        self.assertEqual(o["bits_that_move_and_are_no_candidates"], o["frames_with_such"], "the thirteenth check bit of a frame hangs on an even number of cells")
        self.assertGreater(o["bits_that_move_and_are_no_candidates"], 0)
        self.assertEqual(D.others(found, {})["frames"], 0)
        alone = D.others(found, {"one": states["one"]})                 # one content: nothing moves, and the candidates that read one are no part of what stands
        self.assertEqual((alone["bits_that_move_and_are_no_candidates"], alone["bits_that_are_no_candidates_and_read_one_throughout"]), (0, 420 + alone["frames_with_such"]))


def walk(records, stage: int = 4) -> list[int]:
    """A made-up stored result of the walk: `records` a list of (address, frames, bit 5 in the status of the transfer)."""
    words = [0] * 64
    words[3], words[6], words[7], words[34] = len(records), 480, 64, stage
    for far, frames, shown in records:
        r = [0] * 480
        r[0], r[14], r[68] = far, len(frames), 0x50033004 | (0x20 if shown else 0)
        for j, f in enumerate(frames):
            r[76 + 101 * (j + 1): 76 + 101 * (j + 2)] = f
        words += r
    return words


class Bit5(unittest.TestCase):
    QUIET, LOUD, UNSAID = [0] * 101, [0, 2] + [0] * 99, [0, 4] + [0] * 99

    def stored(self, *runs) -> Path:
        import struct
        at = Path(scratch_dirs.mkdtemp(prefix="smbit5_"))
        for k, (records, verdict) in enumerate(runs):
            d = at / f"run{k:02d}"
            d.mkdir()
            (d / "run.json").write_text(json.dumps({"verdict": verdict}))
            words = walk(records)
            (d / "result.bin").write_bytes(struct.pack("<%dI" % len(words), *words))
        return at

    def test_the_stored_runs_of_s1b4_are_as_the_map_says(self) -> None:
        got = B5.hold_walk(check_word.stored_map())
        self.assertEqual((got["runs"], got["runs_as_the_map_says"], got["runs_in_which_the_bit_showed"]), (21, 21, 14))
        self.assertEqual(got["frames_of_which"], {"its check is not what its content gives": 2367, "its check is what its content gives": 1574})
        self.assertEqual([r["dir"] for r in got["by_run"] if r["it_showed_from_read"] is None], ["run00", "run01", "run02", "run03", "run11", "run12", "run13"])
        self.assertEqual({r["dir"]: r["at"] for r in got["by_run"] if r["dir"] in ("run04", "run14")}, {"run04": "0x00800100", "run14": "0x00c00100"})
        stored = json.loads((ROOT / "evidence" / "bram_bit5_s1b4_2026-12-21" / "held.json").read_text())
        self.assertEqual(stored, json.loads(json.dumps(got)), "what is stored is what the program gives of the stored runs")

    def test_a_result_that_is_not_whole_is_refused(self) -> None:
        for short in ([], [0] * 10, [0] * 63):
            for read in (B5.walk_reads, B5.list_reads):
                with self.assertRaises(ValueError, msg=(len(short), read.__name__)) as e:
                    list(read(short))
                self.assertEqual(str(e.exception), "the result is not whole")

    def test_a_walk_held_to_a_map(self) -> None:
        check = small({33: 1})
        good = [(0x800000, [self.QUIET], False), (0x800001, [], False), (0x800001, [self.QUIET, self.LOUD], True), (0x800003, [self.QUIET], True)]
        late = [(0x800000, [self.LOUD], False), (0x800001, [self.QUIET], True)]
        lost = [(0x800000, [self.LOUD], True), (0x800001, [self.QUIET], False)]
        never = [(0x800000, [self.QUIET], False)]
        unsaid = [(0x800000, [self.UNSAID], False)]
        got = B5.hold_walk(check, self.stored(*((r, "PASS") for r in (good, late, lost, never, unsaid))))
        self.assertEqual([r["as_the_map_says"] for r in got["by_run"]], [True, False, False, True, False])
        self.assertEqual([(r["the_map_says_the_bit_shows_from_read"], r["it_showed_from_read"], r["shown_and_then_not"]) for r in got["by_run"]],
                         [(2, 2, []), (0, 1, []), (0, 0, [1]), (None, None, []), (None, None, [])])
        self.assertEqual((got["runs"], got["runs_as_the_map_says"], got["runs_in_which_the_bit_showed"], got["frames"]), (5, 2, 3, 10))
        self.assertEqual(got["by_run"][0]["at"], "0x00800001")
        self.assertEqual(got["by_run"][4]["frames_of_which"], {"nothing said": 1})
        with self.assertRaises(ValueError):
            B5.hold_walk(check, self.stored((good, "FAIL")))
        with self.assertRaises(ValueError):
            list(B5.walk_reads(walk(good, stage=9)))
        with self.assertRaises(ValueError):
            list(B5.walk_reads(walk(good)[:-1]))

    def test_the_reads_of_a_run_of_this_stage(self) -> None:
        p, r, k = Judge.clean(1)
        reads = list(B5.list_reads(r.words))
        self.assertEqual(len(reads), 4 * len(p["reads"]))
        self.assertEqual(sum(len(f) for f, _ in reads), 4 * sum(n for _, n in p["reads"]))
        self.assertEqual(list(B5.list_reads(r.words, block_type=0)), [], "the reference frame is no read of the list")
        self.assertFalse(any(shown for _, shown in reads))
        with self.assertRaises(ValueError):
            list(B5.list_reads(walk([(0x800000, [self.QUIET], False)])))


if __name__ == "__main__":
    unittest.main()
