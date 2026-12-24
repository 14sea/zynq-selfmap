"""BRAM.5, the host side of the design bram_b: the contents, the states and both lists; the judge over runs on the twin;
the decoding; the words of BRAM.10 — docs/bram_plan.md, sections 23 to 25. Nothing here touches a board."""
from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from array import array
from collections import Counter
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bram_decode as DA  # noqa: E402
import bram_made_up as MA  # noqa: E402
import bramb_decode as D  # noqa: E402
import bramb_judge as J  # noqa: E402
import bramb_made_up as M  # noqa: E402
import bramb_q as Q  # noqa: E402
import bramb_states as st  # noqa: E402
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_judge  # noqa: E402
import s2_3_states as st9  # noqa: E402
from s2_5_made_up import once  # noqa: E402

DESIGN = json.loads(st.DESIGN.read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
EVERY = ((6, 0), (7, 0), (8, 0), (9, 0), (9, 1), (9, 2), (st.SWEEP, 0), (st.EDGE, 0), (st.EDGE, 1), (st.EDGE, 2), (10, 0))   # a run of every plan, each part of BRAM.9 and of BRAM.9e


def generator():
    spec = importlib.util.spec_from_file_location("make_bram_b", ROOT / "pl" / "bram_b" / "make_bram_b.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def in_columns_2_to_4() -> dict:
    """Candidates where BRAM.1 found them — given to the programs under test, as the chain will give them."""
    return {"frames_with_candidates": [e["far"] for e in CENSUS["entries"] if e["block_type"] == 1 and e["column"] >= 2]}


def some_words(**more) -> dict:
    return dict(dict(in_columns_2_to_4(), q=[[0, 0, 3], [5, 7, 0x20001]], more=[[0, 1, 1]]), **more)


class States(unittest.TestCase):
    def test_the_contents_are_the_generator_s(self) -> None:
        g = generator()
        ram = DESIGN["ram"]
        self.assertEqual((len(ram["halves"]), ram["words"], ram["width"], ram["data_bits"], len(st.DIGIT), st.BESIDE, st.CONFIRMS, st.PARTS, st.LOADED_WITH),
                         (120, 1024, 18, 16, 22, ("w1", "w2"), "w19", "w3", "w0"))
        for name in ("zero", "one", "d0", "d4", "d5", "d14", "d15", "d21", "w0", "w1", "w3", "w19"):
            k = st.number_of(DESIGN, name)
            self.assertEqual(g.name_of(k), name)
            every = st.words_of(DESIGN, name)
            self.assertEqual(len(every), 120 * 1024)
            for half, index in ((0, 0), (0, 1), (1, 513), (119, 1023), (37, 77), (64, 512)):
                self.assertEqual(every[half * 1024 + index], g.word(k, half, index), (name, half, index))
        for name in ("zero", "d7", "w0", "w19"):
            k = st.number_of(DESIGN, name)
            self.assertEqual(st.signature(DESIGN, name), g.signature(g.every_word(k, 120)), name)
            self.assertEqual(st.signature_b(DESIGN, name), g.signature_b(g.every_word_b(k, 120)), name)
        a, b = st.number_of(DESIGN, "w1"), st.number_of(DESIGN, "w2")
        self.assertEqual((st.differing(DESIGN, "w1", "w2"), st.differing_b(DESIGN, "w1", "w2")), (g.differing(a, b, 120), g.differing_b(a, b, 120)))
        self.assertEqual([h["width_b"] for h in ram["halves"]], [g.width_b(h) for h in range(120)])
        self.assertEqual(Counter(h["width_b"] for h in ram["halves"]), {1: 30, 2: 30, 4: 30, 9: 30})
        for none in ("w20", "d22", "two"):
            with self.assertRaises(ValueError):
                st.number_of(DESIGN, none)

    def test_a_word_of_port_b(self) -> None:
        g = generator()
        for w in (0, 0x3FFFF, 0x2A5C3, 0x15A3C, 0x30001, 0x08000):
            for width in (1, 2, 4, 9):
                for t in range(16):
                    self.assertEqual(st.word_b(w, t, width), g.word_b(w, t, width), (w, t, width))
        self.assertEqual([st.word_b(0x2A5C3, t, 9) for t in (0, 7, 8, 15)], [0x0C3, 0x0C3, 0x1A5, 0x1A5], "the byte, and over it the parity bit of that byte")
        self.assertEqual([st.word_b(0x2A5C3, t, 4) for t in (0, 4, 9, 15)], [3, 0xC, 5, 0xA])
        with self.assertRaises(ValueError):
            st.word_b(0, 0, 3)
        f = st.facts(M.design())
        every = st.words_of(M.design(), "w5")
        through = list(st.words_b_of(every, f))
        self.assertEqual(len(through), 3 * 8 * (16 + 8 + 4 + 2), "three halves of each width, eight words each: 16, 8, 4 and 2 words of port B to a word")
        self.assertEqual(through[:16], [every[0] >> t & 1 for t in range(16)])
        self.assertEqual(st.differing_b_of(every, every, f), 0)
        other = list(every); other[0] ^= 1 << 17; other[8] ^= 1 << 17; other[3 * 8] ^= 1 << 17
        self.assertEqual((st.differing_of(every, other), st.differing_b_of(every, other, f)), (3, 1), "a parity bit is seen through port B at nine bits and at no other width")

    def test_a_digit_content_spells_the_number_of_every_cell(self) -> None:
        d = M.design()
        self.assertEqual(len(st.numbers(d)), M.HALVES * M.WORDS * M.WIDTH)
        for n in st.numbers(d):
            self.assertEqual(sum(st.cell(d, f"d{j}", n) << j for j in range(st.DIGITS)), n)
        for n in (0, 17, 5 << 5 | 3, 1023 << 5 | 17, 119 << 15 | 1023 << 5 | 17, 64 << 15 | 512 << 5 | 9):
            self.assertEqual(sum(st.cell(DESIGN, f"d{j}", n) << j for j in range(st.DIGITS)), n)
            self.assertEqual((st.cell(DESIGN, "zero", n), st.cell(DESIGN, "one", n)), (0, 1))
        for none in (18, 120 << 15, 12 << 15 | 8 << 5):
            with self.assertRaises(ValueError):
                st.cell(d if none >> 15 == 12 else DESIGN, "zero", none)
        with self.assertRaises(ValueError):
            st.cell(d, "zero", 8 << 5)

    def test_every_content_is_checked_against_one_that_differs_through_both_ports(self) -> None:
        for d in (DESIGN, M.design()):
            for name in d["ram"]["contents"]:
                other = st.control_of(d, name)
                self.assertNotEqual(other, name)
                self.assertGreater(st.differing(d, name, other), 0, name)
                self.assertGreater(st.differing_b(d, name, other), 0, name)
        self.assertEqual((st.control_of(DESIGN, "zero"), st.control_of(DESIGN, "w19"), st.control_of(DESIGN, "d21")), ("one", "zero", "w0"))
        with mock.patch.object(st, "differing_b", lambda *a: 0), self.assertRaises(ValueError):
            st.control_of(DESIGN, "zero")

    def test_the_words_read_alone(self) -> None:
        for name in ("zero", "w3"):
            for side in (0, 1):
                a = st.probes(DESIGN, name, side)
                self.assertEqual((len(a), sorted(h for h, _ in a)), (120, list(range(120))), "one word of each half")
                b = st.probes_b(DESIGN, name, side)
                self.assertEqual((len(b), len({h for h, _, _ in b})), (40, 40))
                self.assertEqual(Counter(DESIGN["ram"]["halves"][h]["width_b"] for h, _, _ in b), {1: 10, 2: 10, 4: 10, 9: 10})
                self.assertTrue(all(i < 1024 and t < 16 for _, i, t in b) and all(i < 1024 for _, i in a))
            self.assertNotEqual(st.probes(DESIGN, name, 0), st.probes(DESIGN, name, 1))
            self.assertNotEqual(st.probes_b(DESIGN, name, 0), st.probes_b(DESIGN, name, 1))
        self.assertNotEqual(st.probes(DESIGN, "zero", 0), st.probes(DESIGN, "w3", 0))
        self.assertNotEqual(st.probes_b(DESIGN, "zero", 0), st.probes_b(DESIGN, "w3", 0))
        small = st.probes(M.design(), "zero", 0)
        self.assertEqual(Counter(h for h, _ in small), {h: 10 for h in range(12)})
        self.assertEqual(Counter(M.design()["ram"]["halves"][h]["width_b"] for h, _, _ in st.probes_b(M.design(), "zero", 0)), {1: 10, 2: 10, 4: 10, 9: 10})

    def test_the_states_of_the_steps(self) -> None:
        names = lambda step, q=None: [s["name"] for s in st.states_of(step, DESIGN, q)]   # noqa: E731
        self.assertEqual(names(6), ["as loaded", "zero", "one"])
        self.assertEqual(names(7), [f"d{j}" for j in range(22)] + ["w1", "w2"])
        self.assertEqual((names(8), names(9), names(st.SWEEP), names(st.EDGE)), (["w19"], ["w3"], ["w3, in use"], ["w3"]))
        self.assertEqual(names(10, some_words()), ["q", "q, a cell more", "zero"])
        self.assertEqual((st.PLANS, st.STEPS, st.STEP_OF, st.NAME), ((6, 7, 8, 9, 91, 10, 92), (6, 7, 8, 9, 10), {6: 6, 7: 7, 8: 8, 9: 9, 91: 9, 10: 10, 92: 9},
                                                                  {6: "6", 7: "7", 8: "8", 9: "9", 91: "9s", 10: "10", 92: "9e"}))
        self.assertEqual((st.SWEEP, st.EDGE), (91, 92))
        first = st.states_of(6, DESIGN)[0]
        self.assertEqual((first["content"], first["filled"], first["kind"]), ("w0", False, "as loaded"), "the first state is what the bitstream loaded: nothing is filled")
        every = [s for step in st.PLANS for s in st.states_of(step, DESIGN, some_words())]
        self.assertEqual([s["name"] for s in every if not s["filled"]], ["as loaded"])
        self.assertEqual([s["name"] for s in every if s["in_use"]], ["w3, in use"])
        self.assertTrue(all(s["moves_told"] and not s["stopped"] for s in every), "an output that moves is told in every state; no state stops the clock")
        q, more, zero = st.states_of(10, DESIGN, some_words())
        self.assertEqual((q["content"], q["kind"], q["puts"], more["puts"], zero["puts"], zero["kind"]),
                         ("zero", "written", [(0, 0, 3), (5, 7, 0x20001)], [(0, 0, 3), (5, 7, 0x20001), (0, 1, 1)], [], "uniform"))
        self.assertEqual([s["kind"] for s in st.states_of(7, DESIGN)], ["digit"] * 22 + ["word"] * 2)
        for step in st.PLANS:
            self.assertEqual(len(st.states_of(step, DESIGN, some_words())) % st.STATES_A_RUN[step], 0)
        for none in (5, 11, -1):
            with self.assertRaises(ValueError):
                st.states_of(none, DESIGN)

    def test_the_words_the_host_writes(self) -> None:
        d = M.design()
        zero = (0,) * (M.HALVES * M.WORDS)
        self.assertIs(st.with_puts(d, zero, []), zero)
        every = st.with_puts(d, zero, [(0, 0, 3), (11, 7, 0x3FFFF), (0, 0, 5)])
        self.assertEqual((every[0], every[11 * 8 + 7], sum(every)), (5, 0x3FFFF, 5 + 0x3FFFF), "in their order: a word written twice holds the second")
        for none in ((12, 0, 1), (0, 8, 1), (0, 0, 1 << 18), (-1, 0, 1), (0, 0, -1)):
            with self.assertRaises(ValueError):
                st.with_puts(d, zero, [none])
        self.assertEqual(st.puts_of(some_words(), DESIGN), ([(0, 0, 3), (5, 7, 0x20001)], [(0, 1, 1)]))
        for none, said in ((None, "are not given"), ({"q": [[0, 0, 1]]}, "are not given"), (some_words(q=[]), "there is none"), (some_words(more=[[0, 0]]), "are not (half, address, word)"),
                           (some_words(more=[[0, 0, 1 << 18]]), "no word 0x40000 can be written"), (some_words(q=[[0, i, 1] for i in range(1000)], more=[[1, i, 1] for i in range(601)]), "1601 words to write")):
            with self.assertRaises(ValueError) as e:
                st.puts_of(none, DESIGN)
            self.assertIn(said, str(e.exception))
        st.puts_of(some_words(q=[[0, i, 1] for i in range(1000)], more=[[1, i, 1] for i in range(600)]), DESIGN)

    def test_the_list_of_accesses_asks_and_compares_nothing_on_the_board(self) -> None:
        reg = st9.registers(DESIGN)
        unknown_always = {"the counter", "the die's number, low", "the die's number, high", "the events", "the halves whose port A moved", "the halves whose port B moved",
                          "the entries of the log", "an entry of the log"}
        for step in st.PLANS:
            states = st.states_of(step, DESIGN, some_words())[:st.STATES_A_RUN[step]]
            entries, held = st.accesses(states, DESIGN)
            self.assertEqual({kind for kind, _, _ in entries}, {st.A_READ, st.A_WRITE, st.A_MARK}, "the prober compares nothing: the judge holds every reading")
            self.assertEqual({a for kind, a, _ in entries if kind == st.A_WRITE}, {reg["COMMAND"], reg["WORD"]} | ({reg["DATA"], reg["PARITY"]} if step == 10 else set()))
            self.assertEqual(st9.may_write(entries, DESIGN), 0x00111010 if step == 10 else 0x00001010)
            self.assertEqual(len(held), sum(1 for kind, _, _ in entries if kind != st.A_MARK))
            self.assertEqual([h is None for h in held], [kind == st.A_WRITE for kind, _, _ in entries if kind != st.A_MARK])
            self.assertEqual([v for kind, _, v in entries if kind == st.A_MARK], [st.MARK_FRAMES, st.MARK_END] * st.STATES_A_RUN[step])
            sides = [h["side"] for h in held if h is not None and h["state"] == 0]
            self.assertEqual(sides, sorted(sides), "everything of side 0 is asked before the frames, everything of side 1 after")
            unknown = {h["what"] for h in held if h is not None and h["wanted"] is None}
            self.assertEqual(unknown - unknown_always, {"the passes of the sweep", "the words the sweep found unlike", "the signature of the sweep's last pass", "the state"}
                             if step == st.SWEEP else set(), step)
            for t in range(len(states)):
                its = [h for h in held if h is not None and h["state"] == t]
                self.assertEqual(Counter(h["what"] for h in its if h["what"] in ("a word", "a word of port B", "an entry of the log")),
                                 {"a word": 2 * st.PROBES, "a word of port B": 2 * st.PROBES_B, "an entry of the log": 3 * st.LOG})
                self.assertEqual([(h["side"], h["wanted"]) for h in its if h["what"] == "the events"], [(0, 0), (1, None)], "no event before the frames")
                self.assertEqual([(h["port"], h["first"]) for h in its if h["what"].startswith("the halves whose port")],
                                 [(p, 32 * x) for p in "AB" for x in range(4)], "120 halves in four words, by port")
        with self.assertRaises(ValueError) as e:                        # more entries than the prober takes
            st.accesses(st.states_of(7, DESIGN), DESIGN)
        self.assertIn(f"a list holds {st.ACC_MAX}", str(e.exception))
        entries, held = st.accesses(st.states_of(6, DESIGN), DESIGN)
        fills = [v & 0x3F for kind, a, v in entries if kind == st.A_WRITE and a == reg["COMMAND"] and v >> 8 & 0xF == DESIGN["do"]["fill"]]
        self.assertEqual(fills, [st.number_of(DESIGN, "zero"), st.number_of(DESIGN, "one")], "the state as loaded is filled with nothing")
        tell = [(h["state"], h["side"], h["what"], h["wanted"], h["moved"]) for h in held if h is not None and "moved" in h]
        self.assertEqual(tell, [(t, 1, "the state", 4, 5) for t in range(3)], "the reading that says an output moved is named, and fails nothing")
        checks = [v >> 8 & 0xF for kind, a, v in entries if kind == st.A_WRITE and a == reg["COMMAND"] and v >> 8 & 0xF in (DESIGN["do"]["check"], DESIGN["do"]["check_b"])]
        self.assertEqual(checks, [DESIGN["do"]["check"]] * 2 + [DESIGN["do"]["check_b"]] * 2 + (checks[4:]), "a state is checked through port A and then through port B")
        self.assertEqual(len(checks), 3 * 2 * 4)
        through_b = [v for kind, a, v in entries if kind == st.A_WRITE and a == reg["WORD"] and v >> 31]
        self.assertEqual(len(through_b), 3 * 2 * st.PROBES_B)
        in_use, _ = st.accesses(st.states_of(st.SWEEP, DESIGN), DESIGN)
        cmd = lambda name: [k for k, (kind, a, v) in enumerate(in_use) if kind == st.A_WRITE and a == reg["COMMAND"] and v >> 8 & 0xF == DESIGN["do"][name]]   # noqa: E731
        at = [k for k, (kind, _, v) in enumerate(in_use) if kind == st.A_MARK and v == st.MARK_FRAMES][0]
        self.assertTrue(cmd("forget")[0] < cmd("sweep")[0] < at < cmd("end")[0], "the design reads its memories while the frames are read")

    def test_the_host_s_words_are_written_after_the_fill_in_as_many_entries_whatever_their_number(self) -> None:
        reg = st9.registers(DESIGN)
        states = st.states_of(10, DESIGN, some_words())
        entries, held = st.accesses(states, DESIGN)
        puts = [k for k, (kind, a, v) in enumerate(entries) if kind == st.A_WRITE and a == reg["COMMAND"] and v >> 8 & 0xF == DESIGN["do"]["put"]]
        self.assertEqual(len(puts), 2 * st.PUTS, "the third state, zero, writes none")
        fills = [k for k, (kind, a, v) in enumerate(entries) if kind == st.A_WRITE and a == reg["COMMAND"] and v >> 8 & 0xF == DESIGN["do"]["fill"]]
        self.assertTrue(fills[0] < puts[0] and puts[st.PUTS - 1] < fills[1] < puts[st.PUTS] and puts[-1] < fills[2])
        four = lambda k: [(kind, a, v) for kind, a, v in entries[k - 3:k + 1]]   # noqa: E731
        self.assertEqual(four(puts[1]), [(st.A_WRITE, reg["WORD"], 5 << 16 | 7), (st.A_WRITE, reg["DATA"], 1), (st.A_WRITE, reg["PARITY"], 2),
                                        (st.A_WRITE, reg["COMMAND"], DESIGN["do"]["put"] << 8)])
        self.assertEqual({tuple(four(k)) for k in puts[1:st.PUTS]}, {tuple(four(puts[1]))}, "the last word is written again until the entries are as many as ever")
        self.assertEqual(four(puts[st.PUTS + 2])[:3], [(st.A_WRITE, reg["WORD"], 1), (st.A_WRITE, reg["DATA"], 1), (st.A_WRITE, reg["PARITY"], 0)])
        other, _ = st.accesses(st.states_of(10, DESIGN, some_words(q=[[3, 3, 3]] * 900)), DESIGN)
        self.assertEqual(len(other), len(entries))
        wanted = {(h["state"], h["side"], h["what"]): h["wanted"] for h in held if h is not None and h["what"] in (
            "the words that differ from the state's content", "the words of port B that differ from the state's content", "the signature")}
        f = st.facts(DESIGN)
        every = st.with_puts(DESIGN, st.words_of(DESIGN, "zero"), [(0, 0, 3), (5, 7, 0x20001)])
        for side in (0, 1):
            self.assertEqual(wanted[(0, side, "the words that differ from the state's content")], 2)
            self.assertEqual(wanted[(1, side, "the words that differ from the state's content")], 3)
            self.assertEqual(wanted[(2, side, "the words that differ from the state's content")], 0)
            self.assertEqual(wanted[(0, side, "the words of port B that differ from the state's content")], 2 + 1,
                             "two bits of half 0, of width 1; a data bit of half 5, of width 2, which sees no parity bit")
            self.assertEqual(wanted[(0, side, "the signature")], st.signature_of(every, f[3]))
        self.assertEqual(st.facts(DESIGN)[7][5], 2)

    def test_where_the_records_of_a_result_begin_is_what_the_lists_give(self) -> None:
        for d in (DESIGN, M.design()):
            for step in st.PLANS:
                entries, _ = st.accesses(st.states_of(step, d, some_words())[:st.STATES_A_RUN[step]], d)
                self.assertEqual(64 + st9.FIXED_BLOCK + 2 * len(st9.planned_log(entries, d)), st.HDR[step], step)
        self.assertEqual(st.HDR, {6: 8470, 7: 11266, 8: 2884, 9: 2884, 91: 2898, 10: 34072, 92: 2884})
        self.assertEqual(st.READS_A_LIST, {6: 172, 7: 129, 8: 178, 9: 178, 91: 178, 10: 157, 92: 178}, "BRAM.10: fewer, for its log is longer")
        self.assertEqual((st.STATES_A_RUN, st.RUNS_MAX), ({6: 3, 7: 4, 8: 1, 9: 1, 91: 1, 10: 3, 92: 1}, {6: 3, 7: 12, 8: 3, 9: 3, 91: 1, 10: 2, 92: 3}))
        for step in st.PLANS:
            self.assertLessEqual(st.HDR[step] + (4 + st.STATES_A_RUN[step] * st.READS_A_LIST[step]) * st.REC, st.MAX_WORDS)

    def test_the_runs_over_the_device(self) -> None:
        found = in_columns_2_to_4()
        given = {6: None, 7: found, 8: None, 9: found, st.SWEEP: found, 10: some_words(), st.EDGE: found}
        got = {step: st.runs(step, DESIGN, CENSUS, given[step]) for step in st.PLANS}
        self.assertEqual({step: len(rs) for step, rs in got.items()}, {6: 3, 7: 12, 8: 3, 9: 3, 91: 1, 10: 2, 92: 3})
        self.assertEqual([[s["name"] for s in r["states"]] for r in got[7]][5::6], [["d20", "d21", "w1", "w2"]] * 2, "a list under all its states, then the next")
        self.assertEqual([got[7][k]["reads"] == got[7][0]["reads"] for k in range(12)], [True] * 6 + [False] * 6)
        self.assertEqual([len(r["reads"]) for r in got[7]], [129] * 12)
        frames = lambda r: {far + j for far, n in r["reads"] for j in range(n)}   # noqa: E731
        every_1 = {int(e["far"], 16) for e in CENSUS["entries"] if e["block_type"] == 1}
        with_them = {int(f, 16) for f in found["frames_with_candidates"]}
        for step in (6, 8):
            self.assertEqual(set().union(*(frames(r) for r in got[step])), every_1, "every address of block type 1")
        self.assertTrue(with_them <= set().union(*(frames(r) for r in got[7][::6])) <= every_1, "BRAM.7 reads every frame with a candidate")
        self.assertEqual(set().union(*(frames(r) for r in got[10])), set().union(*(frames(r) for r in got[7])), "BRAM.10 reads what BRAM.7 reads")
        self.assertEqual(got[st.SWEEP][0]["reads"], got[7][0]["reads"], "the sweep runs over the first list of BRAM.7")
        a, b, c = got[9]
        self.assertEqual([(r["part"], r["block_type"]) for r in got[9]], list(zip(st.PART_NAMES, (1, 1, 0))))
        self.assertFalse(frames(a) & with_them)
        self.assertTrue(frames(b) & with_them)
        self.assertEqual(len({(e["half"], e["row"]) for e in CENSUS["entries"] if int(e["far"], 16) in frames(a)}), 1, "columns of one row")
        self.assertEqual(len({(e["half"], e["row"], e["column"]) for e in CENSUS["entries"] if int(e["far"], 16) in frames(b)}), 1, "one column")
        self.assertEqual({e["block_type"] for e in CENSUS["entries"] if int(e["far"], 16) in frames(c)}, {0})
        self.assertEqual([st.block_type_of(st.kind_of(9, k)) for k in range(3)] + [st.block_type_of(st.kind_of(s, 0)) for s in (6, 7, 8, st.SWEEP, 10)] + [st.block_type_of(None)],
                         [1, 1, 0, 1, 1, 1, 1, 1, 1])
        # BRAM.9e: the first two parts of BRAM.9 with the read that ends a column taken away, and that read alone
        e = got[st.EDGE]
        self.assertEqual([(r["part"], r["block_type"], st.block_type_of(st.kind_of(st.EDGE, k))) for k, r in enumerate(e)],
                         [("the columns of a row that have no candidate, less their last read", 1, 1), ("that last read alone", 1, 1), ("one column with candidates, less its last read", 1, 1)])
        self.assertEqual(st.EDGE_NAMES, tuple(r["part"] for r in e))
        self.assertEqual((e[0]["reads"], e[1]["reads"], e[2]["reads"]), (a["reads"][:-1], a["reads"][-1:], b["reads"][:-1]))
        self.assertEqual((e[0]["reads"] + e[1]["reads"], [len(r["reads"]) for r in e], e[1]["reads"]), (a["reads"], [85, 1, 42], [(0x008000FE, 2)]))
        self.assertEqual(([max(frames(r)) for r in e], [r["states"] == a["states"] for r in e]), ([0x008000FD, 0x008000FF, 0x0080017D], [True] * 3))
        last = {(x["half"], x["row"], x["column"]): int(x["far"], 16) for x in CENSUS["entries"] if x["block_type"] == 1}   # the last frame of each column
        self.assertTrue({max(frames(a)), max(frames(b))} <= set(last.values()), "the read taken away ends with the last frame of a column")
        named = {int(x["far"], 16): int(x["named_next"], 16) for x in CENSUS["entries"]}
        order = [int(x["far"], 16) for x in CENSUS["entries"]]
        self.assertEqual((named[0x008000FF], named[0x0080017D], named[0x0080017F]), (0x00800100, 0x0080017E, 0x00800180), "the frame the device names after the last of a read")
        self.assertEqual([named[far] for far in order[:-1] if far >> 23 == 1 and named[far] >> 23 == 1], [nxt for far, nxt in zip(order, order[1:]) if far >> 23 == 1 and nxt >> 23 == 1],
                         "in block type 1 the census's order is the order in which the device names the addresses")
        for step in st.PLANS:
            for k in range(len(got[step])):
                p = st.plan(st.kind_of(step, k), None, DESIGN, CENSUS, given[step])
                self.assertEqual((p["step"], p["index"], p["of"], p["share"], p["block_type"]), (st.STEP_OF[step], k, len(got[step]), None, got[step][k]["block_type"]))
                self.assertLessEqual(p["result_words"], st.MAX_WORDS)
                self.assertEqual(p["may_write"], 0x00111010 if step == 10 else 0x00001010)

    def test_what_no_plan_is_made_for(self) -> None:
        found = in_columns_2_to_4()
        for kind, share, given, said in (("run 0 of BRAM.5", None, None, "no run of the kind"), ("run 3 of BRAM.6", None, None, "no run of the kind"),
                                         ("run 0 of BRAM.6", 0, None, "is one run"), ("run 0 of BRAM.7", None, None, "what BRAM.6 found is not given"),
                                         ("run 0 of BRAM.9", None, None, "what BRAM.6 found is not given"), ("run 0 of BRAM.10", None, found, "the words of BRAM.10 are not given"),
                                         ("run 0 of BRAM.9", None, {"frames_with_candidates": []}, "BRAM.6 has no candidate"),
                                         ("run 0 of BRAM.9", None, {"frames_with_candidates": ["0x00000000"]}, "no column of block type 1 of the census has a frame with candidates"),
                                         ("run 0 of BRAM.9", None, {"frames_with_candidates": [e["far"] for e in CENSUS["entries"] if e["block_type"] == 1]},
                                          "every column of the first row has a candidate"),
                                         ("run 3 of BRAM.9e", None, found, "no run of the kind"), ("run 1 of BRAM.9e", 0, found, "is one run"),
                                         ("run 1 of BRAM.9e", None, None, "what BRAM.6 found is not given"),
                                         ("run 2 of BRAM.9e", None, {"frames_with_candidates": []}, "BRAM.6 has no candidate")):
            with self.assertRaises(ValueError) as e:
                st.plan(kind, share, DESIGN, CENSUS, given)
            self.assertIn(said, str(e.exception), kind)
        k = M.known(7, 0)                                              # the made-up device is smaller: six runs, and the run script has sets for twelve
        with self.assertRaises(ValueError) as e:
            st.plan("run 6 of BRAM.7", None, k, k["census"], k["candidates"])
        self.assertIn("BRAM.7 has 6 runs, 0 to 5; 6 is none of them", str(e.exception))
        with mock.patch.dict(st.RUNS_MAX, {7: 11}), self.assertRaises(ValueError) as e:
            st.plan("run 0 of BRAM.7", None, DESIGN, CENSUS, found)
        self.assertIn("BRAM.7 needs 12 runs; the run script has sets for 11", str(e.exception))
        with mock.patch.dict(st.HDR, {8: 2886}), self.assertRaises(ValueError) as e:
            st.plan("run 0 of BRAM.8", None, DESIGN, CENSUS)
        self.assertIn("would begin at word 2884; those of BRAM.8 begin at 2886", str(e.exception))
        with mock.patch.object(st, "MAX_WORDS", 100), self.assertRaises(ValueError) as e:
            st.plan("run 0 of BRAM.8", None, DESIGN, CENSUS)
        self.assertIn("no set of these has more than 100", str(e.exception))
        with mock.patch.dict(st.STATES_A_RUN, {7: 5}), self.assertRaises(ValueError) as e:
            st.runs(7, DESIGN, CENSUS, found)
        self.assertIn("the 24 states of BRAM.7 are not a whole number of runs of 5", str(e.exception))
        # BRAM.9e takes away the read that ends a column: a part that is one read has nothing left, and a part cut short by what a list holds has no such read
        whole = st.part_reads(CENSUS, found, 178)
        for k, name in enumerate(st.PART_NAMES[:2]):
            for cut, said in ((whole[k][:1], "one read, and nothing is left of it without its last"), (whole[k][:-1], "the last read of the list does not end with the last frame of a column")):
                with mock.patch.object(st, "part_reads", return_value=whole[:k] + [cut] + whole[k + 1:]), self.assertRaises(ValueError) as e:
                    st.plan("run 0 of BRAM.9e", None, DESIGN, CENSUS, found)
                self.assertEqual(str(e.exception), f"{name}: {said}")
        with self.assertRaises(ValueError) as e:
            st.plan("run 0 of BRAM.9e", None, dict(DESIGN, reads_a_run=50), CENSUS, found)     # fifty reads: the first column and seven reads of the second
        self.assertEqual(str(e.exception), "the columns of a row that have no candidate: the last read of the list does not end with the last frame of a column")
        self.assertEqual(len(st.plan("run 0 of BRAM.9e", None, dict(DESIGN, reads_a_run=86), CENSUS, found)["reads"]), 85)
        for none in ((5, 0), (6, 3), (6, -1), (7, 12), (st.SWEEP, 1), (st.EDGE, 3), (93, 0)):
            with self.assertRaises(ValueError):
                st.kind_of(*none)
            with self.assertRaises(ValueError):
                st.set_of(*none)

    def test_the_sets_and_what_the_run_script_has_of_them(self) -> None:
        self.assertEqual(len(st.SETS), sum(st.RUNS_MAX.values()))
        self.assertEqual((len(st.SETS), len(st.KINDS), list(st.SETS)), (27, 27, [f"bram_6_{k}" for k in range(3)] + [f"bram_7_{k:02d}" for k in range(12)]
                         + [f"bram_8_{k}" for k in range(3)] + [f"bram_9_{k}" for k in range(3)] + ["bram_9s_0", "bram_10_0", "bram_10_1"] + [f"bram_9e_{k}" for k in range(3)]))
        self.assertEqual((st.kind_of(7, 3), st.kind_of(st.SWEEP, 0), st.KINDS["run 1 of BRAM.10"]), ("run 3 of BRAM.7", "run 0 of BRAM.9s", (10, 1)))
        self.assertEqual((st.kind_of(st.EDGE, 2), st.KINDS["run 1 of BRAM.9e"], st.SETS["bram_9e_2"]), ("run 2 of BRAM.9e", (92, 1), (92, 2)))
        self.assertFalse(set(st.SETS) & set(__import__("bram_states").SETS), "no set of bram_b has the name of one of bram_a")
        for name, (step, index) in st.SETS.items():
            its = s1a_run.STAGES[name]
            self.assertIs(its["judge"], J.SETS[name])
            self.assertEqual((its["judge"].KIND, its["judge"].HDR, its["judge"].MAX_RECORDS, its["judge"].step), (st.kind_of(step, index), st.HDR[step], {6: 520, 7: 520, 10: 475}.get(step, 182), step))
            self.assertEqual((its["known"], its["bram"], its["census"], its["expected"].name), (st.DESIGN, st.kind_of(step, index), s2_2_shares.CENSUS, f"expected_{name}.json"))
            self.assertEqual(its.get("candidates"), {6: None, 8: None, 10: st.Q}.get(step, st.CANDIDATES), name)
            self.assertEqual((s1a_run.PLANS_AT_RUN_TIME[name], s1a_run.PLANNED_BY[name], s1a_run.ONE_RUN[st.kind_of(step, index)]), (st.kind_of(step, index), st, f"{st.kind_of(step, index)} is one run"))
        self.assertEqual((st.CANDIDATES.relative_to(ROOT).as_posix(), st.Q.relative_to(ROOT).as_posix()), ("evidence/bram_6_17A6/candidates.json", "evidence/bram_10_17A6/q.json"))

    def test_the_run_script_plans_a_run_and_refuses_what_has_none(self) -> None:
        M.prepared()
        for step, index in EVERY:
            name, k = st.set_of(step, index), M.known(step, index)
            base = json.loads(s1a_run.STAGES[name]["expected"].read_text())
            self.assertEqual((base["pl_design"]["card_name"], base["params"][26], base["stage"]),
                             ("bram_b.bit", "42524231", f"BRAM.{st.NAME[step]}, block RAM — run {index}, under the design bram_b"))
            exp = s1a_run.with_plan(name, base, None, k)
            p = st.plan(st.kind_of(step, index), None, k, k["census"], k.get("candidates"))
            self.assertEqual((exp["plan"]["kind"], exp["plan"]["share"], exp["plan"]["states"], exp["plan"]["reads"], exp["result_words"]),
                             (st.kind_of(step, index), None, len(p["states"]), len(p["reads"]), p["result_words"]))
            self.assertEqual(int(exp["params"][s1a_run.P_PL_WRITE], 16), p["may_write"])
            with self.assertRaises(ValueError) as e:
                s1a_run.with_plan(name, base, 0, k)
            self.assertIn("is one run", str(e.exception))
        nowhere = ROOT / "build" / "there_is_no_such_file.json"
        for name in ("bram_7_00", "bram_9_1", "bram_9s_0", "bram_10_0", "bram_9e_0"):
            with mock.patch.dict(s1a_run.STAGES[name], {"candidates": nowhere}), self.assertRaises(ValueError) as e:
                s1a_run.known_for(name)
            self.assertIn("is run over what the part before it found, and that is not stored", str(e.exception))
        k = s1a_run.known_for("bram_6_0")
        self.assertEqual((k["bram_run"], k["name"], "candidates" in k, "census" in k), ("run 0 of BRAM.6", "bram_b", False, True))


FAULTS = (  # (step, index, the twin's fault, what the judge says, whether the reads left the memories alone)
    (6, 0, "hinit", "state as loaded, before the frames, PL access 2: the signature reads", None),
    (6, 0, "hnofill", "state zero, before the frames", None),
    (10, 0, "hnoput", "state q, before the frames", None),
    (6, 0, "hliar", "the words that differ from w1 reads 0x0; the plan has 0x60", None),
    (6, 0, "hbwide", "its parity bit (half 7, address 6) reads 0x0; the plan has 0x1", None),
    (6, 0, "hdisturb@5", "state as loaded, after the frames, PL access 910: the signature reads 0x6f855542; the plan has 0x6e855542", False),
    (8, 0, "hdisturb@5", "the words that differ from the state's content reads 0x1; the plan has 0x0", False),
    (6, 0, "plid", "the run did not complete: status 0xa02 (the identification register)", None),
    (6, 0, "plflip@40", "a word (half 3, address 7) reads 0x8024; the plan has 0x8025", None),
    (6, 0, "countstuck", "the design's clock did not go on", True),
)


class Judge(unittest.TestCase):
    @staticmethod
    def clean(step: int, index: int = 0):
        return once(f"bramb clean {step} {index}", lambda: M.twin(step, index))

    def test_a_run_of_every_step_on_the_twin(self) -> None:
        reg = st9.registers(M.design())
        for step, index in EVERY:
            p, r, k = self.clean(step, index)
            v = M.judged(p, r, k)
            self.assertEqual((v["verdict"], v["problems"], r.rc, r.status, r.violations), ("PASS", [], 0, 1, []), (step, index))
            layout = J.SETS[st.set_of(step, index)]
            self.assertEqual((len(r.words), r.words[7], r.words[6]), (p["result_words"], layout.HDR, layout.REC))
            self.assertLessEqual(r.words[3], layout.MAX_RECORDS)
            self.assertEqual({a for a, wrote, _ in r.pl_accesses() if wrote}, {reg["COMMAND"], reg["WORD"]} | ({reg["DATA"], reg["PARITY"]} if step == 10 else set()))
            self.assertEqual(v["run"], {"kind": st.kind_of(step, index), "step": st.STEP_OF[step], "index": index,
                                        "part": st.PART_NAMES[index] if step == 9 else st.EDGE_NAMES[index] if step == st.EDGE else None,
                                        "states": [s["name"] for s in p["states"]]})
            self.assertEqual((v["pl"]["id"], v["pl"]["die"]), ("0x42524231", "0x05457494e495754"))
            self.assertEqual(v["frames_read"], len(p["states"]) * sum(n for _, n in p["reads"]))
            self.assertEqual(layout.judge(r.words, k, s2_3_judge.planned_words(r.params, p["reads"], p["entries"], k))["verdict"], "PASS")
            self.assertTrue(all(int(s["counter"][0], 16) < int(s["counter"][1], 16) for s in v["memory"]["states"]))
            self.assertEqual([(s["before"], s["after"]) for s in v["memory"]["states"]], [({"held": True, "unlike": []},) * 2] * len(p["states"]))
            self.assertEqual({far >> 23 & 7 for far, _ in p["reads"]}, {p["block_type"]})
        v = M.judged(*self.clean(6))
        self.assertEqual((v["memory"]["left_alone_by_the_reads"], v["memory"]["in_use"]), (True, None))
        self.assertEqual([(s["name"], s["content"], s["words_written"]) for s in v["memory"]["states"]], [("as loaded", "w0", 0), ("zero", "zero", 0), ("one", "one", 0)])
        v = M.judged(*self.clean(10))
        self.assertEqual([(s["name"], s["content"], s["words_written"]) for s in v["memory"]["states"]],
                         [("q", "zero", 12), ("q, a cell more", "zero", 15), ("zero", "zero", 0)])

    def test_what_the_twin_does_wrong_is_named(self) -> None:
        for step, index, fault, said, left_alone in FAULTS:
            p, r, k = M.twin(step, index, fault=fault)
            v = M.judged(p, r, k)
            self.assertEqual(v["verdict"], "FAIL", fault)
            self.assertTrue(any(said in x for x in v["problems"]), (fault, v["problems"][:3]))
            self.assertEqual(v["memory"]["left_alone_by_the_reads"], left_alone, fault)
            disturbed = any("that is no fault of a program — it is an answer of the device" in x for x in v["problems"])
            self.assertEqual(disturbed, left_alone is False, fault)

    def test_an_output_that_moved_is_told_half_by_half_and_fails_nothing(self) -> None:
        """The made-up device: port A of a half that has a place in a frame read shows the word of the last such place."""
        v = M.judged(*self.clean(8))
        self.assertEqual((v["verdict"], v["memory"]["an_output_moved_in"], v["memory"]["halves_whose_output_moved"]), ("PASS", ["w19"], {"w19": {"A": [1, 2, 3], "B": []}}))
        s = v["memory"]["states"][0]
        self.assertEqual((s["an_output_moved"], s["outputs"]["events"], s["outputs"]["logged"], len(s["outputs"]["log"])), ({"the state": True}, 3, 3, 3))
        self.assertEqual([(e["entry"], e["half"], e["port_a"], e["port_b"], e["found_by_the_sweep"], e["address"]) for e in s["outputs"]["log"]],
                         [(0, 1, True, False, False, 0), (1, 2, True, False, False, 0), (2, 3, True, False, False, 0)])
        content = st.words_of(M.design(), "w19")
        for e in s["outputs"]["log"]:
            self.assertIn(int(e["shown_a"], 16), content[e["half"] * 8:e["half"] * 8 + 8], "what it shows is a word of its own memory")
            self.assertTrue(int(s["counter"][0], 16) < int(e["counter"], 16) < int(s["counter"][1], 16))
        p, r, k = M.twin(8, 0, fault="hmoved@5,hmovesb")
        v = M.judged(p, r, k)
        self.assertEqual((v["verdict"], v["memory"]["halves_whose_output_moved"], v["memory"]["left_alone_by_the_reads"]), ("PASS", {"w19": {"A": [1, 2, 3], "B": [0, 1, 2, 3]}}, True))
        self.assertEqual((v["memory"]["states"][0]["outputs"]["events"], [(e["half"], e["port_a"], e["port_b"]) for e in v["memory"]["states"][0]["outputs"]["log"]][:2]),
                         (7, [(1, True, False), (0, False, True)]))
        p, r, k = M.twin(9, 1, fault="hstays")
        v = M.judged(p, r, k)
        self.assertEqual((v["verdict"], v["memory"]["an_output_moved_in"], v["memory"]["halves_whose_output_moved"], v["memory"]["states"][0]["outputs"]["events"]),
                         ("PASS", [], {"w3": {"A": [], "B": []}}, 0))
        for index, moved in ((0, []), (1, [1]), (2, [])):                # BRAM.9: only the part with memories moves an output
            v = M.judged(*self.clean(9, index))
            self.assertEqual(v["memory"]["halves_whose_output_moved"], {"w3": {"A": moved, "B": []}}, index)
        for index, moved, reads in ((0, [], 5), (1, [], 1), (2, [1], 2)):   # BRAM.9e: the same of its parts — on the twin no read goes on into the frame after it
            p, r, k = self.clean(st.EDGE, index)
            v = M.judged(p, r, k)
            self.assertEqual((v["memory"]["halves_whose_output_moved"], len(p["reads"]), v["list"]["reads"]), ({"w3": {"A": moved, "B": []}}, reads, reads), index)

    def test_every_read_of_the_device_and_both_ports(self) -> None:
        """All of block type 1 in one list, port B moving as port A does: an event for each output that came to show
        another word, the halves by port, and every event in the log."""
        p, r, k = M.twin(6, 0, k=M.known_for(6, 0, reads_a_run=None), fault="hmovesb")
        v = M.judged(p, r, k)
        self.assertEqual((v["verdict"], v["problems"], len(p["reads"])), ("PASS", [], 30))
        o = v["memory"]["states"][0]["outputs"]
        self.assertEqual((o["events"], o["logged"], len(o["log"])), (21, 21, 21))
        self.assertEqual(v["memory"]["halves_whose_output_moved"], {"as loaded": {"A": [0, 1, 2, 4, 5, 6, 7, 8, 9, 10], "B": list(range(1, 12))},
                                                                   "zero": {"A": [], "B": []}, "one": {"A": [], "B": []}},
                         "under zero and one every word of a memory is the same: an output shows no other")
        self.assertEqual(Counter((e["port_a"], e["port_b"]) for e in o["log"]), {(True, False): 3, (False, True): 11, (True, True): 7},
                         "an event is one half whose outputs came to show something else, through either port or both")
        self.assertEqual(({e["half"] for e in o["log"] if e["port_a"]}, {e["half"] for e in o["log"] if e["port_b"]}), (set(o["moved_a"]), set(o["moved_b"])))
        self.assertEqual([e["entry"] for e in o["log"]], list(range(21)))
        self.assertEqual(sorted(int(e["counter"], 16) for e in o["log"]), [int(e["counter"], 16) for e in o["log"]], "in the order in which they came")

    def test_a_memory_changed_by_the_reads_is_an_answer_and_fails_the_run(self) -> None:
        p, r, k = M.twin(8, 0, fault="hdisturb@5")
        v = M.judged(p, r, k)
        s = v["memory"]["states"][0]
        self.assertEqual((v["verdict"], s["before"]["held"], s["after"]["held"], v["memory"]["left_alone_by_the_reads"]), ("FAIL", True, False, False))
        self.assertIn("nothing may be built on this run", v["problems"][-1])
        self.assertEqual({u["what"] for u in s["after"]["unlike"]} >= {"the signature", "the words that differ from the state's content", "the signature through port B"}, True)

    def test_a_memory_in_use(self) -> None:
        v = M.judged(*self.clean(st.SWEEP))
        self.assertEqual((v["verdict"], v["memory"]["left_alone_by_the_reads"], v["memory"].get("an_output_moved_in"), v["memory"]["halves_whose_output_moved"]), ("PASS", None, None, {}))
        self.assertEqual(v["memory"]["in_use"], {"passes": 25, "found_unlike": 0, "what_the_memories_hold_afterwards_is_the_content": True})
        s = v["memory"]["states"][0]
        self.assertEqual((s["the_last_pass_is_the_content"], s["outputs"]["events"], s["outputs"]["log"]), (True, 0, []))
        p, r, k = M.twin(st.SWEEP, 0, fault="hsweep@4")
        v = M.judged(p, r, k)
        self.assertEqual((v["verdict"], v["memory"]["in_use"]), ("PASS", {"passes": 25, "found_unlike": 3, "what_the_memories_hold_afterwards_is_the_content": True}),
                         "what the design finds while in use is a result, whichever it is")
        o = v["memory"]["states"][0]["outputs"]
        self.assertEqual((o["events"], o["logged"], o["moved_a"], o["moved_b"]), (3, 3, [], []))
        self.assertEqual(v["memory"]["states"][0]["the_last_pass_is_the_content"], True)
        p, r, k = M.twin(st.SWEEP, 0, fault="hdisturb@5")               # a cell changed while in use: the design finds its word unlike in every pass from then on
        v = M.judged(p, r, k)
        s = v["memory"]["states"][0]
        self.assertEqual((v["verdict"], v["problems"], v["memory"]["in_use"]), ("PASS", [], {"passes": 25, "found_unlike": 19, "what_the_memories_hold_afterwards_is_the_content": False}))
        self.assertEqual((s["outputs"]["events"], s["the_last_pass_is_the_content"], s["after"]["held"], {(e["half"], e["address"]) for e in s["outputs"]["log"]}), (19, False, False, {(0, 2)}))
        self.assertEqual([(e["found_by_the_sweep"], e["port_a"], e["port_b"], e["half"], e["address"], e["shown_b"]) for e in o["log"]],
                         [(True, False, False, 3, a, "0x000") for a in (0, 1, 2)])

    def test_the_record_is_held_to_itself(self) -> None:
        def entry(count=0, what=0, value=0):
            return {"count": count, "what": what, "value": value}

        def said(its=None, raw=None, state=4, in_use=False, **s):
            its = dict({"events": 0, "moved_a": [], "moved_b": [], "logged": 0, "log": []}, **(its or {}))
            full = {k: entry() for k in range(st.LOG)}
            full.update(raw or {})
            return J.record_problems(its, full, state, dict({"in_use": in_use}, **s), 12)

        a = 1 << 29 | 3 << 10
        self.assertEqual(said(), [])
        self.assertEqual(said({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, a, 0x155)}, state=5), [])
        self.assertEqual(said({"events": 70, "logged": 64, "moved_a": [3]}, {k: entry(7, a, 1) for k in range(64)}, state=5), [], "more events than the log holds: it holds the first 64")
        self.assertEqual(J.record_problems({"events": None, "logged": 0, "moved_a": [], "moved_b": [], "log": []}, {}, 4, {"in_use": False}, 12), ["the record was not read whole"])
        self.assertEqual(J.record_problems({"events": 0, "logged": 0, "moved_a": [], "moved_b": [], "log": []}, {k: entry() for k in range(63)}, 4, {"in_use": False}, 12),
                         ["the record was not read whole"])
        self.assertEqual(J.record_problems({"events": 0, "logged": 0, "moved_a": [], "moved_b": [], "log": []}, {k: {"count": 0, "what": 0} for k in range(64)}, 4, {"in_use": False}, 12),
                         ["the record was not read whole"])
        for its, raw, state, why in (
                ({"events": 2, "logged": 1, "moved_a": [3]}, {0: entry(7, a, 1)}, 5, "the log says it holds 1 entries of 2 events"),
                ({"events": 70, "logged": 65, "moved_a": [3]}, {k: entry(7, a, 1) for k in range(64)}, 5, "the log says it holds 65 entries of 70 events"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, a, 1), 5: entry(0, 0, 1)}, 5, "entry 5 of the log, which it does not hold, does not read zero"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, a | 1 << 20, 1)}, 5, "entry 0 of the log is no entry"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, a, 1 << 27)}, 5, "entry 0 of the log is no entry"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, 1 << 29 | 12 << 10, 1)}, 5, "entry 0 of the log is no entry"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, 1 << 31 | 3 << 10, 1)}, 5, "entry 0 of the log is not of an output that moved, and no memory was in use"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, 3 << 10, 1)}, 5, "entry 0 of the log is not of an output that moved, and no memory was in use"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, 1 << 31 | a, 1)}, 5, "entry 0 of the log is not of an output that moved, and no memory was in use"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, a | 1, 1)}, 5, "entry 0 of the log is not of an output that moved, and no memory was in use"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, 1 << 29 | 4 << 10, 1)}, 5, "entry 0 of the log is of half 4, and the record does not say that it moved"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, 1 << 30 | 3 << 10, 1)}, 5, "entry 0 of the log is of half 3, and the record does not say that it moved"),
                ({"events": 1, "logged": 1, "moved_b": [12]}, {0: entry(7, 1 << 30 | 3 << 10, 1)}, 5, "the record names a half the design has not"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, a, 1)}, 4, "the state says an output moved and the record names no half, or the record names one and the state does not say so"),
                ({}, {}, 5, "the state says an output moved and the record names no half, or the record names one and the state does not say so"),
                ({"events": 0, "logged": 0, "moved_a": [3]}, {}, 5, "0 events, and the record names a half whose output moved"),
                ({"events": 1, "logged": 1}, {0: entry(7, a, 1)}, 4, "1 events, and the record names no half whose output moved")):
            self.assertTrue(any(why in x for x in said(its, raw, state)), (why, said(its, raw, state)))
        swept = 1 << 31 | 3 << 10 | 5
        self.assertEqual(said({"events": 1, "logged": 1}, {0: entry(7, swept, 0x155)}, None, True, the_sweep_found_unlike=1), [])
        for its, raw, found, why in (
                ({"events": 1, "logged": 1}, {0: entry(7, a, 1)}, 1, "entry 0 of the log is not of a word the sweep found unlike, and the memories were in use"),
                ({"events": 1, "logged": 1}, {0: entry(7, swept | 1 << 29, 1)}, 1, "entry 0 of the log is not of a word the sweep found unlike, and the memories were in use"),
                ({"events": 1, "logged": 1}, {0: entry(7, swept, 1 << 18)}, 1, "entry 0 of the log is not of a word the sweep found unlike, and the memories were in use"),
                ({"events": 1, "logged": 1, "moved_a": [3]}, {0: entry(7, swept, 1)}, 1, "the record says an output moved while the memories were in use"),
                ({"events": 1, "logged": 1}, {0: entry(7, swept, 1)}, 2, "1 events, and the sweep found 2 words unlike: every such word is an event, and nothing else is")):
            self.assertTrue(any(why in x for x in said(its, raw, None, True, the_sweep_found_unlike=found)), why)
        its = {"events": 1, "moved_a": [3], "moved_b": [], "logged": 1, "log": []}
        J.record_problems(its, {**{k: entry() for k in range(64)}, 0: entry(0x1234, 1 << 30 | 1 << 29 | 3 << 10, 0x155 << 18 | 0x2ABCD)}, 5, {"in_use": False}, 12)
        self.assertEqual(its["log"], [{"entry": 0, "counter": "0x00001234", "found_by_the_sweep": False, "port_a": True, "port_b": True, "half": 3, "address": 0,
                                       "shown_a": "0x2abcd", "shown_b": "0x155"}])

    def test_a_reading_of_the_record_that_was_changed_fails_the_run(self) -> None:
        p, r, k = self.clean(8)
        at = lambda what, n=0: [i for i, h in enumerate(p["held"], 1) if h is not None and h["what"] == what and h["side"] == 1][n]   # noqa: E731
        hdr = 64 + st9.FIXED_BLOCK

        def changed(i: int, value: int) -> list[str]:
            words = list(r.words)
            words[hdr + 2 * i + 1] = value
            return M.judged(p, r, k, words)["problems"]

        self.assertEqual(M.judged(p, r, k)["problems"], [])
        self.assertTrue(any("the log says it holds 3 entries of 5 events" in x for x in changed(at("the events"), 5)))
        self.assertTrue(any("the log says it holds 2 entries of 3 events" in x for x in changed(at("the entries of the log"), 2)))
        self.assertTrue(any("entry 1 of the log is of half 2, and the record does not say that it moved" in x for x in changed(at("the halves whose port A moved"), 0b1010)))
        self.assertTrue(any("entry 9 of the log, which it does not hold, does not read zero" in x for x in changed(at("an entry of the log", 3 * 9 + 2), 1)))
        self.assertTrue(any("the state says an output moved and the record names no half" in x for x in changed(at("the state"), 4)))
        self.assertTrue(any("the record names a half the design has not" in x for x in changed(at("the halves whose port A moved", 1), 1)), "bit 0 of the second word is half 32")
        self.assertTrue(any("the record names a half the design has not" in x for x in changed(at("the halves whose port B moved", 3), 1 << 31)), "and bit 31 of the fourth, half 127")
        words = list(r.words)[:-1]
        self.assertEqual(M.judged(p, r, k, words)["verdict"], "INVALID", "a result that is not whole is no result")

    def test_a_result_held_to_another_run_or_to_none(self) -> None:
        p, r, k = self.clean(6)
        planned = s2_3_judge.planned_words(r.params, p["reads"], p["entries"], k)
        for other, said in ((dict(k, bram_run="run 1 of BRAM.6"), "the list of reads is not the one the plan makes for this run"),
                            (dict(k, bram_run="run 0 of BRAM.8"), "the list of accesses is not the one the plan makes for this run"),
                            (dict(k, bram_run=None), "which run of the stage this is, is not said (None)"),
                            (dict(k, bram_run="run 0 of BRAM.1"), "which run of the stage this is, is not said ('run 0 of BRAM.1')"),
                            (dict(k, bram_run="run 0 of BRAM.7"), "no plan can be made for the run: what BRAM.6 found is not given"),
                            ({x: v for x, v in k.items() if x != "census"}, "the census was not given")):
            v = J.judge(r.words, other, planned)
            self.assertEqual(v["verdict"], "FAIL")
            self.assertTrue(any(said in x for x in v["problems"]), (said, v["problems"][:3]))
        self.assertEqual(J.SETS["bram_6_1"].judge(r.words, k, planned)["verdict"], "FAIL", "the judge of another set takes what is known as of no run")
        self.assertEqual(J.SETS["bram_6_0"].judge(r.words, k, planned)["verdict"], "PASS")
        p, r, k = self.clean(9, 2)                                     # the list of block type 0 is held to block type 0, whatever the census is said to be read at
        planned = s2_3_judge.planned_words(r.params, p["reads"], p["entries"], k)
        self.assertEqual(J.judge(r.words, dict(k, census=dict(k["census"], block_type_read=1)), planned)["verdict"], "PASS")

    def test_content_that_is_not_delivered_fails_no_run(self) -> None:
        """What the frames hold is the chain's to decode: the judge of a run holds the design's readings and the reads."""
        p, r, k = M.twin(6, 0, fault="masked")
        self.assertEqual(M.judged(p, r, k)["verdict"], "PASS")
        frames = J.frames(r.words)
        self.assertEqual(len(frames), 3)
        self.assertEqual(frames[1]["frames"], frames[2]["frames"], "zero and one read alike: nothing follows")
        clean = J.frames(self.clean(6)[1].words)
        self.assertNotEqual(clean[1]["frames"], clean[2]["frames"])

    def test_the_program_judges_a_stored_result(self) -> None:
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(J.main(["bramb_judge.py"]), 2)
            self.assertEqual(J.main(["bramb_judge.py", "x", "bram_1b_0"]), 2)
        self.assertIn("BRAM.6 to BRAM.10", out.getvalue())


class Decode(unittest.TestCase):
    @staticmethod
    def frames(shows=None, names=None, d=None, puts=None) -> dict:
        """What the made-up device delivers under each content: the frames by address."""
        d = d or M.design()
        shows = M.places() if shows is None else shows
        out = {}
        for name in names or (("zero", "one") + st.DIGIT + st.BESIDE):
            every = st.words_of(d, name) if puts is None else st.with_puts(d, st.words_of(d, name), puts)
            got = {far: list(ws) for far, ws in M.background().items()}
            for far, w, b, inv, of in shows:
                v = inv
                for n in of:
                    v ^= every[(n >> 15) * d["ram"]["words"] + (n >> 5 & 1023)] >> (n & 31) & 1
                got[far][w] = got[far][w] & ~(1 << b) | v << b
            out[name] = got
        return out

    def made(self, shows=None):
        f = self.frames(shows)
        found = D.candidates(f["zero"], f["one"])
        return f, found, D.table(M.design(), found, f)

    def test_cells_by_number(self) -> None:
        d = M.design()
        self.assertEqual(D.cells_of(d), 12 * 8 * 18)
        self.assertEqual([D.number_at(d, D.index_of(d, n)) for n in st.numbers(d)], st.numbers(d))
        self.assertEqual([D.index_of(d, n) for n in st.numbers(d)], list(range(1728)))
        self.assertEqual([D.index_of(d, n) for n in (18, 8 << 5, 12 << 15, 1 << 22)], [None] * 4)
        self.assertEqual((D.index_of(DESIGN, 119 << 15 | 1023 << 5 | 17), D.cells_of(DESIGN)), (2211839, 2211840))
        self.assertEqual(D.MADE_FROM, ("zero", "one") + tuple(f"d{j}" for j in range(22)))

    def test_the_table_is_the_device_s(self) -> None:
        d = M.design()
        f, found, x = self.made()
        self.assertEqual((x["candidates"], x["cells"], x["cells_with_one_place"], x["cells_inverted"], x["spelled_no_cell"], x["without"], x["several"]), (1728, 1728, 1728, 0, 0, 0, 0))
        for n in st.numbers(d):
            self.assertEqual(D.place_of(x["table"][D.index_of(d, n)]), (*M.at(n), False))
        self.assertEqual(x["table"], M.table_of())
        for name in st.BESIDE + ("w19",):
            got = D.held_to(d, x["table"], self.frames(names=(name,))[name], name)
            self.assertEqual((got["holds"], got["cells"], got["as_the_table_says"], got["wrong"], got["not_read"], got["content"]), (True, 1728, 1728, 0, 0, name))
        self.assertTrue(D.confirmed(d, x["table"], self.frames(names=("w19",))["w19"], "w19")["holds"])
        for name in ("zero", "d3"):
            with self.assertRaises(ValueError) as e:
                D.confirmed(d, x["table"], f[name], name)
            self.assertIn("it confirms nothing", str(e.exception))

    def test_cells_inverted_moved_missing_and_shown_twice(self) -> None:
        d = M.design()
        a, b, c = 0, 5 << 15 | 3 << 5 | 9, 11 << 15 | 7 << 5 | 17
        elsewhere = (M.ROWS[0][1] + (2 << 7) + 6, 20, 30)               # the seventh frame of a column, which holds no cell otherwise
        f, found, x = self.made(M.places(moved={a: elsewhere}, inverted=(b,), without=(c,)))
        self.assertEqual((x["candidates"], x["cells_with_one_place"], x["cells_inverted"], x["without"], x["without_first"], x["several"]), (1727, 1727, 1, 1, [c], 0))
        self.assertEqual((D.place_of(x["table"][D.index_of(d, a)]), D.place_of(x["table"][D.index_of(d, b)]), x["table"][D.index_of(d, c)]),
                         ((*elsewhere, False), (*M.at(b), True), D.NO_PLACE))
        self.assertEqual((D.found_of(x["table"]), D.count(found)), (found, (1727, 1)), "the places of a table are the candidates it was made from, the inverted ones inverted")
        twice = M.places() + [(*elsewhere, 0, [b])]
        f, found, x = self.made(twice)
        self.assertEqual((x["candidates"], x["cells_with_one_place"], x["several"], x["without"]), (1729, 1727, 1, 0))
        self.assertEqual(x["several_first"], [{"cell": b, "places": [list(D.place_of(D.packed(far, 32 * w + bit, 0))) for far, w, bit in sorted([M.at(b), elsewhere])]}])
        self.assertEqual(x["table"][D.index_of(d, b)], D.NO_PLACE)
        thrice = twice + [(elsewhere[0], 21, 30, 0, [b])]
        self.assertEqual((self.made(thrice)[2]["several"], len(self.made(thrice)[2]["several_first"][0]["places"])), (1, 3))

    def test_a_candidate_that_spells_no_cell(self) -> None:
        """A place that hangs on three cells follows zero and one as a cell does; under the digits it spells the sum of
        their numbers without carry, which here is the number of no cell."""
        elsewhere = (M.ROWS[0][1] + (2 << 7) + 6, 20, 30)
        of = [1 << 15 | 2 << 5 | 16, 2 << 15 | 4 << 5 | 1, 4 << 15 | 1 << 5 | 2]
        f, found, x = self.made(M.places() + [(*elsewhere, 0, of)])
        spelled = of[0] ^ of[1] ^ of[2]
        self.assertEqual(D.index_of(M.design(), spelled), None)
        self.assertEqual((x["candidates"], x["cells_with_one_place"], x["spelled_no_cell"], x["without"], x["several"]), (1729, 1728, 1, 0, 0))
        self.assertEqual(x["spelled_no_cell_first"], [{"far": f"{elsewhere[0]:#010x}", "word": 20, "bit": 30, "spelled": spelled}])
        of = [1 << 15 | 2 << 5 | 1, 2 << 15 | 4 << 5 | 2, 3 << 15 | 6 << 5 | 3]     # and one whose sum is a cell's number is that cell's second claimant
        f, found, x = self.made(M.places() + [(*elsewhere, 0, of)])
        self.assertEqual((x["spelled_no_cell"], x["several"], x["several_first"][0]["cell"]), (0, 1, of[0] ^ of[1] ^ of[2]))

    def test_a_table_held_to_frames(self) -> None:
        d = M.design()
        table = M.table_of()
        whole = self.frames(names=("w19",))["w19"]
        far, w, b = M.at(7 << 15 | 2 << 5 | 11)
        wrong = {k: list(v) for k, v in whole.items()}
        wrong[far][w] ^= 1 << b
        got = D.held_to(d, table, wrong, "w19")
        self.assertEqual((got["holds"], got["wrong"], got["wrong_first"], got["as_the_table_says"]), (False, 1, [7 << 15 | 2 << 5 | 11], 1727))
        fewer = {k: v for k, v in whole.items() if k != far}
        got = D.held_to(d, table, fewer, "w19")
        self.assertEqual((got["holds"], got["wrong"], got["not_read"], got["as_the_table_says"]), (False, 0, 48, 1680))
        holed = array("q", table); holed[5] = D.NO_PLACE
        got = D.held_to(d, holed, whole, "w19")
        self.assertEqual((got["holds"], got["cells"], got["wrong"], got["not_read"]), (False, 1727, 0, 0), "a table without a place for every cell holds nothing")
        shows = M.places(inverted=(3 << 15 | 9, 4 << 15 | 7 << 5 | 17))       # a device with two cells inverted, its table, and its frames
        got = D.held_to(d, M.table_of(shows), self.frames(shows, names=("w19",))["w19"], "w19")
        self.assertEqual((got["holds"], got["wrong"]), (True, 0))
        self.assertEqual(D.held_to(d, table, self.frames(shows, names=("w19",))["w19"], "w19")["wrong"], 2)
        puts = [(7, 2, 0x155), (0, 0, 0x3FFFF)]
        written = self.frames(names=("zero",), puts=puts)["zero"]
        self.assertFalse(D.held_to(d, table, written, "zero")["holds"])
        got = D.held_to(d, table, written, "q", every=st.with_puts(d, st.words_of(d, "zero"), puts))
        self.assertEqual((got["holds"], got["content"]), (True, "q"))
        with self.assertRaises(ValueError):
            D.held_to(d, table, whole, "w20")

    def test_the_candidates_held_to_the_places_of_another_table(self) -> None:
        a = M.bram_a()
        places = D.found_of(a["table"])
        f, found, x = self.made()
        self.assertEqual(D.count(places), (1728, 0))
        got = D.against(found, places)
        self.assertEqual({k: v for k, v in got.items() if k != "first"}, {"candidates": 1728, "places": 1728, "both": 1728, "candidates_that_are_no_place": 0,
                                                                         "places_that_are_no_candidate": 0, "inverted_in_one_and_not_the_other": 0, "the_same": True})
        self.assertEqual(D.found_of(x["table"]), found)
        n, c = 3 << 15 | 3 << 5 | 3, 9 << 15 | 1 << 5
        elsewhere = (M.ROWS[1][1] + (4 << 7) + 6, 30, 2)
        f, found, _ = self.made(M.places(moved={n: elsewhere}, inverted=(c,)))
        got = D.against(found, places)
        self.assertEqual((got["both"], got["candidates_that_are_no_place"], got["places_that_are_no_candidate"], got["inverted_in_one_and_not_the_other"], got["the_same"]),
                         (1727, 1, 1, 1, False))
        far, w, b = M.at(n)
        self.assertEqual(got["first"], {"candidates_that_are_no_place": [{"far": f"{elsewhere[0]:#010x}", "word": 30, "bit": 2}],
                                        "places_that_are_no_candidate": [{"far": f"{far:#010x}", "word": w, "bit": b}],
                                        "inverted_in_one_and_not_the_other": [dict(zip(("far", "word", "bit"), (f"{M.at(c)[0]:#010x}",) + M.at(c)[1:]))]})
        f, found, _ = self.made(M.places(inverted=(c,)))
        self.assertEqual([D.against(found, places)[k] for k in ("both", "candidates_that_are_no_place", "places_that_are_no_candidate", "inverted_in_one_and_not_the_other", "the_same")],
                         [1728, 0, 0, 1, False])
        f, found, _ = self.made(M.places(without=(n,)))
        self.assertEqual([D.against(found, places)[k] for k in ("both", "candidates_that_are_no_place", "places_that_are_no_candidate", "the_same")], [1727, 0, 1, False])
        f, found, _ = self.made(M.places() + [(*elsewhere, 0, [n])])
        self.assertEqual([D.against(found, places)[k] for k in ("both", "candidates_that_are_no_place", "places_that_are_no_candidate", "the_same")], [1728, 1, 0, False])
        self.assertEqual(D.found_of(array("q", [D.NO_PLACE] * 4)), {})

    def test_the_two_designs_on_one_another(self) -> None:
        d, a = M.design(), M.bram_a()
        got = D.halves(d, M.table_of(), a["design"], a["table"])
        self.assertEqual({k: got[k] for k in ("places_in_both_tables", "places_in_one_table_alone", "inverted_in_one_and_not_the_other", "every_site_is_two_halves",
                                              "one_rule_for_every_site", "sites_unlike_the_first", "sites_unlike_the_first_count", "the_rule_is_one_for_every_address")},
                         {"places_in_both_tables": 1728, "places_in_one_table_alone": 0, "inverted_in_one_and_not_the_other": 0, "every_site_is_two_halves": True,
                          "one_rule_for_every_site": True, "sites_unlike_the_first": [], "sites_unlike_the_first_count": 0, "the_rule_is_one_for_every_address": True})
        self.assertEqual(got["sites"], [{"site": a["design"]["ram"]["sites"][s]["name"], "halves": [d["ram"]["halves"][2 * s]["name"], d["ram"]["halves"][2 * s + 1]["name"]],
                                         "halves_by_number": [2 * s, 2 * s + 1], "width_of_port_b": [(1, 2, 4, 9)[2 * s % 4], (1, 2, 4, 9)[(2 * s + 1) % 4]], "cells": 288} for s in range(6)])
        self.assertEqual(got["rule"], [{"bit_of_the_site": b, "which_half": b // 18, "address_less_the_site_s": 0, "bit_of_the_half": b % 18} for b in range(36)])
        self.assertEqual(got["the_first_of_it"][0], {"address_of_the_site": 0, "bit_of_the_site": 0, "which_half": 0, "address_of_the_half": 0, "bit_of_the_half": 0})
        # two cells of one site change places: that site is not as the first
        n, m = 6 << 15 | 2 << 5 | 3, 7 << 15 | 5 << 5 | 12
        other = M.table_of(M.places(moved={n: M.at(m), m: M.at(n)}))
        got = D.halves(d, other, a["design"], a["table"])
        self.assertEqual((got["one_rule_for_every_site"], got["sites_unlike_the_first"], got["sites_unlike_the_first_count"], got["rule"], got["every_site_is_two_halves"]),
                         (False, [a["design"]["ram"]["sites"][3]["name"]], 1, None, True))
        # the same in the first site: every other site is unlike it
        n, m = 2 << 5 | 3, 1 << 15 | 5 << 5 | 12
        got = D.halves(d, M.table_of(M.places(moved={n: M.at(m), m: M.at(n)})), a["design"], a["table"])
        self.assertEqual((got["one_rule_for_every_site"], got["sites_unlike_the_first_count"]), (False, 5))
        # a cell of another site among those of one: three halves there
        n, m = 2 << 15 | 2 << 5 | 3, 7 << 15 | 5 << 5 | 12
        got = D.halves(d, M.table_of(M.places(moved={n: M.at(m), m: M.at(n)})), a["design"], a["table"])
        self.assertEqual((got["every_site_is_two_halves"], [len(s["halves"]) for s in got["sites"]], got["one_rule_for_every_site"]), (False, [2, 3, 2, 3, 2, 2], False))
        # places that only one table has, and one inverted in one table alone
        holed = M.table_of(M.places(without=(n,), inverted=(m,)))
        got = D.halves(d, holed, a["design"], a["table"])
        self.assertEqual((got["places_in_both_tables"], got["places_in_one_table_alone"], got["inverted_in_one_and_not_the_other"]), (1727, 1, 1))
        moved = M.table_of(M.places(moved={n: (M.ROWS[0][1] + (2 << 7) + 6, 20, 30)}))
        self.assertEqual(D.halves(d, moved, a["design"], a["table"])["places_in_one_table_alone"], 2, "one of each table")
        # a device on which a word of a site is not the words at one address of its halves: one rule for every site, and none bit by bit
        def at(x: int) -> tuple[int, int, int]:
            half, index, bit = x >> 15, x >> 5 & 1023, x & 31
            return MA.at((half // 2) << 16 | ((((half % 2) * 8 + index) * 18 + bit) // 36) << 6 | (((half % 2) * 8 + index) * 18 + bit) % 36)
        laid = M.table_of([(*at(x), 0, [x]) for x in M.numbers()])
        got = D.halves(d, laid, a["design"], a["table"])
        self.assertEqual((got["places_in_both_tables"], got["one_rule_for_every_site"], got["the_rule_is_one_for_every_address"], got["rule"], got["every_site_is_two_halves"]),
                         (1728, True, False, None, True))
        self.assertEqual(got["the_first_of_it"][18], {"address_of_the_site": 0, "bit_of_the_site": 18, "which_half": 0, "address_of_the_half": 1, "bit_of_the_half": 0})
        none = D.halves(d, array("q", [D.NO_PLACE] * 1728), a["design"], a["table"])
        self.assertEqual((none["places_in_both_tables"], none["places_in_one_table_alone"], none["one_rule_for_every_site"], none["every_site_is_two_halves"], none["rule"], none["the_first_of_it"]),
                         (0, 1728, False, False, None, None))

    def test_the_table_as_a_file(self) -> None:
        table = M.table_of(M.places(without=(5,), inverted=(77,)))
        frames, raw = D.table_file(table)
        self.assertEqual((len(raw), len(frames)), (4 * 1728, 36))
        self.assertEqual(D.table_from(frames, raw, 1728), table)
        for bad, n, said in ((raw[:-4], 1728, "a table of 6908 bytes; the design has 1728 cells"), (raw, 1727, "the design has 1727 cells"),
                             (raw, 1728, "names a frame that is not among those listed")):
            with self.assertRaises(ValueError) as e:
                D.table_from(frames[:-1] if "names" in said else frames, bad, n)
            self.assertIn(said, str(e.exception))


class Words(unittest.TestCase):
    """The words of BRAM.10 (host/bramb_q.py) over the made-up device, which has a made-up check."""

    @staticmethod
    def zero() -> dict:
        return Decode.frames(names=("zero",))["zero"]

    def made(self, **kw):
        d, table, zero, check = M.design(), M.table_of(), self.zero(), M.check()
        with_cells = sorted({p >> 13 for p in table})
        return d, table, zero, check, Q.make(d, table, zero, kw.get("check", check), kw.get("frames", with_cells))

    def test_two_cells_of_a_frame_give_it_the_check_its_content_gives(self) -> None:
        d, table, zero, check, q = self.made()
        self.assertEqual((q["schema"], q["design"], len(q["frames_with_candidates"]), q["frames_with_words"], q["cells_that_are_one"]), ("bram_10_words", "bram_b", 36, 36, 72))
        self.assertEqual((len(q["syndrome_under_zero"]), q["frames_no_cell_or_two_make_good"], q["frames_the_map_does_not_say_of"]), (1, [], []))
        self.assertNotEqual(next(iter(q["syndrome_under_zero"])), "0x0000")
        first, more = st.puts_of(q, d)
        self.assertTrue(all(check.syndrome(f) for far, f in zero.items() if f"{far:#010x}" in q["frames_with_candidates"]), "under zero no frame with cells has the check it gives")
        turned = Q.turned(d, table, zero, first)
        self.assertEqual((len(turned), {check.syndrome(f) for f in turned.values()}), (36, {0}), "with the words in the memories every one has")
        self.assertEqual(sum(bin(w).count("1") for _, _, w in first), 72)
        with_more = Q.turned(d, table, zero, [(h, i, w) for (h, i), w in {**{(h, i): w for h, i, w in first}, **{(h, i): w for h, i, w in more}}.items()])
        unlike = sorted(far for far, f in with_more.items() if check.syndrome(f))
        self.assertEqual(([f"{far:#010x}" for far in unlike], len(more)), (q["frames_with_a_cell_more"], 3), "every twelfth frame has a cell more, and not the check")
        self.assertEqual([q["frames_with_candidates"].index(f) for f in q["frames_with_a_cell_more"]], [0, 12, 24])
        self.assertEqual(Q.as_words(d, [0, 1, 18, 1727]), [[0, 0, 3], [0, 1, 1], [11, 7, 1 << 17]])
        self.assertEqual((Q.EVERY, Q.MORE_MAX), (12, 64))
        with mock.patch.object(Q, "MORE_MAX", 2):
            self.assertEqual(len(self.made()[4]["frames_with_a_cell_more"]), 2, "no more than so many frames have a cell more")
        with mock.patch.object(Q, "EVERY", 7):
            q7 = self.made()[4]
        self.assertEqual([q7["frames_with_candidates"].index(f) for f in q7["frames_with_a_cell_more"]], [0, 7, 14, 21, 28, 35])

    def test_two_cells_of_one_word_are_taken_before_two_of_two(self) -> None:
        """A device whose check is made so: the first two places that make a frame good hold cells of two words, and
        a later two hold two bits of one."""
        d, table, zero, check, q = self.made()
        self.assertTrue(all(bin(w).count("1") in (1, 2) for _, _, w in q["q"]))
        cols = M.check_columns()
        place = {p >> 1 & 0xFFF: i for i, p in enumerate(table) if p >> 13 == M.ROWS[0][1] + (2 << 7)}          # of the first frame: the bit of the frame -> the cell
        at = sorted(place)
        first = M.ROWS[0][1] + (2 << 7)
        s0 = check.syndrome(zero[first])
        good = next((x, y) for x in at for y in at if x < y and cols[x] ^ cols[y] == s0)                      # the first two that make the frame good
        self.assertNotEqual(place[good[0]] // 18, place[good[1]] // 18, "as the device is made up, cells of two words")
        q1 = Q.make(d, table, zero, check, [first])
        self.assertEqual(sorted(w[0] * 8 + w[1] for w in q1["q"]), sorted(place[x] // 18 for x in good), "and those are taken where no two of one word do")
        import check_word
        for pair in ((x, y) for x in at for y in at if good[0] < x < y and good[1] not in (x, y) and place[x] // 18 == place[y] // 18):   # two bits of one word, after them
            cols2 = list(cols)
            cols2[pair[1]] = cols2[pair[0]] ^ s0                       # now this pair makes the frame good as well
            other = check_word.Check({"word": M.CHECK_WORD, "bits": M.CHECKS, "columns": [None if c is None else f"{c:#06x}" for c in cols2]})
            if other.syndrome(zero[first]) == s0:                      # (a place that reads one under zero would change the number)
                break
        else:
            self.fail("no two bits of one word to try")
        q2 = Q.make(d, table, zero, other, [first])
        self.assertEqual(len(q2["q"]), 1, "one word of two bits")
        self.assertEqual((q2["q"][0][0] * 8 + q2["q"][0][1], bin(q2["q"][0][2]).count("1")), (place[pair[0]] // 18, 2))

    def test_a_frame_that_one_cell_makes_good_and_one_that_none_does(self) -> None:
        d, table, zero, check, q = self.made()
        import check_word
        cols = M.check_columns()
        first = M.ROWS[0][1] + (2 << 7)
        s0 = check.syndrome(zero[first])
        at = sorted(p >> 1 & 0xFFF for p in table if p >> 13 == first)
        one = list(cols); one[at[5]] = s0
        made = Q.make(d, table, zero, check_word.Check({"word": 50, "bits": 13, "columns": [None if c is None else f"{c:#06x}" for c in one]}), [first])
        self.assertEqual((made["cells_that_are_one"], len(made["q"]), bin(made["q"][0][2]).count("1")), (1, 1, 1))
        none = [c if k not in at else 1 << 12 for k, c in enumerate(cols)]     # every cell of the frame the same column: no one and no two give the number
        made = Q.make(d, table, zero, check_word.Check({"word": 50, "bits": 13, "columns": [None if c is None else f"{c:#06x}" for c in none]}), [first])
        self.assertEqual((made["frames_with_words"], made["frames_no_cell_or_two_make_good"], made["q"], made["more"]), (0, [f"{first:#010x}"], [], []))
        unsaid = list(cols); unsaid[32 * 4 + 17] = None                 # the map has no column for a place that is one under zero: it says nothing of the frame
        made = Q.make(d, table, zero, check_word.Check({"word": 50, "bits": 13, "columns": [None if c is None else f"{c:#06x}" for c in unsaid]}), [first])
        self.assertEqual((made["frames_the_map_does_not_say_of"], made["syndrome_under_zero"], made["q"], made["frames_with_words"], made["more"]),
                         ([f"{first:#010x}"], {"the map does not say": 1}, [], 0, []))
        already = dict(zero); already[first] = Q.turned(d, table, zero, st.puts_of(q, d)[0])[first]     # a frame that has its check already: no word for it
        made = Q.make(d, table, already, check, [first])
        self.assertEqual((made["frames_with_words"], made["cells_that_are_one"], made["syndrome_under_zero"], len(made["more"])), (1, 0, {"0x0000": 1}, 1))
        with self.assertRaises(ValueError) as e:
            Q.make(d, table, {}, check, [first])
        self.assertIn("has candidates and was not stored under zero", str(e.exception))

    def test_what_is_said_of_every_read(self) -> None:
        d, table, zero, check, q = self.made()
        k = M.known_for(10, 0)
        whole = Q.with_reads(k, k["census"], table, zero, check, q)
        self.assertEqual((whole["reads"], {n: {x: len(v) for x, v in p.items()} for n, p in whole["predicted"].items()}),
                         (12, {"q": {"shows_after": 0, "the_map_does_not_say": 0}, "q, a cell more": {"shows_after": 3, "the_map_does_not_say": 0},
                               "zero": {"shows_after": 12, "the_map_does_not_say": 0}}))
        self.assertEqual({a: b for a, b in whole.items() if a not in ("reads", "predicted")}, q)
        reads = [r for run in st.runs(10, k, k["census"], q) for r in run["reads"]]
        short = M.known_for(10, 0, reads_a_run=6)                       # the same reads in two runs: every list is spoken of
        self.assertEqual((len(st.runs(10, short, short["census"], q)), Q.with_reads(short, short["census"], table, zero, check, q)["predicted"]), (2, whole["predicted"]))
        with mock.patch.object(Q, "EVERY", 7):                          # a cell more in frames that are not the first of their read
            q7 = Q.make(d, table, zero, check, sorted({p >> 13 for p in table}))
        more7 = {int(f, 16) for f in q7["frames_with_a_cell_more"]}
        self.assertEqual(Q.with_reads(k, k["census"], table, zero, check, q7)["predicted"]["q, a cell more"]["shows_after"],
                         [f"{far:#010x}" for far, n in reads if more7 & set(range(far, far + n))])
        self.assertTrue(any(far not in more7 and more7 & set(range(far, far + n)) for far, n in reads))
        more = {int(f, 16) for f in q["frames_with_a_cell_more"]}
        self.assertEqual(whole["predicted"]["q, a cell more"]["shows_after"], [f"{far:#010x}" for far, n in reads if more & set(range(far, far + n))])
        said = Q.said(d, table, zero, check, q, reads)
        self.assertEqual(set(said), set(Q.STATES))
        self.assertEqual({v for v in said["zero"].values()}, {True})
        import check_word
        unsaid = M.check_columns(); unsaid[32 * 4 + 17] = None
        blind = check_word.Check({"word": 50, "bits": 13, "columns": [None if c is None else f"{c:#06x}" for c in unsaid]})
        self.assertEqual({v for v in Q.said(d, table, zero, blind, q, reads)["q"].values()}, {None})
        with self.assertRaises(ValueError) as e:
            Q.turned(d, array("q", [D.NO_PLACE] * 1728), zero, [(0, 0, 1)])
        self.assertIn("has no place in the table", str(e.exception))
        with self.assertRaises(ValueError) as e:
            Q.turned(d, table, {}, [(0, 0, 1)])
        self.assertIn("holds a cell and was not stored under zero", str(e.exception))

    def test_the_twin_shows_bit_5_as_the_made_up_check_says(self) -> None:
        d, table, zero, check, q = self.made()
        k = M.known_for(10, 0)
        whole = Q.with_reads(k, k["census"], table, zero, check, q)
        k = dict(k, candidates=whole)
        p = st.plan(st.kind_of(10, 0), None, k, k["census"], whole)
        r = M.Run(p, k, checked=True)
        v = M.judged(p, r, k)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        got = J.frames(r.words)
        for name, its in zip(Q.STATES, got):
            self.assertEqual([f"{far:#010x}" for far, shown in its["bit_5"].items() if shown], whole["predicted"][name]["shows_after"], name)
        plain = J.frames(M.Run(p, k).words)
        self.assertEqual([sum(s["bit_5"].values()) for s in plain], [0, 0, 0], "without a check the made-up device shows the bit after no read")


if __name__ == "__main__":
    unittest.main()
