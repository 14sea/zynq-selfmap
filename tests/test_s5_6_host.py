"""S5.6 on the host (docs/s5_plan.md, sections 21 and 22): the lists of both parts, the judge of the step, the program
that reads the graph, and the run script's part. The chains and the comparison are in tests/test_s5_6_chain.py.

The device is made up (tests/s5_6_made_up.py): the frames S5.3 stored with a member of s5b in the cells of the 64 LUTs,
and nets that are drawn there and are not the design's. How it takes a write is the twin's model."""
from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s4_1_states as st4  # noqa: E402
import s5_6_find as F  # noqa: E402
import s5_6_judge as J  # noqa: E402
import s5_6_made_up as M  # noqa: E402
import s5_6_states as st  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES  # noqa: E402
from s5_6_made_up import CENSUS, DATA, DESIGN, ENTRIES, FRAME, NETS, TABLE, clean, judged, known, plan  # noqa: E402

PL = int(DESIGN["base"], 16)
REG = {name: PL + int(r["offset"], 16) for name, r in DESIGN["registers"].items()}
P1 = [st.set_of(m) for m in st.MEMBERS]


def maker():
    spec = importlib.util.spec_from_file_location("make_s5b", ROOT / "pl" / "s5b" / "make_s5b.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


class TheMembers(unittest.TestCase):
    def test_a_member_is_a_digit_of_the_address_in_every_lut(self) -> None:
        for j, m in enumerate(st.MEMBERS):
            words = st.contents(m)
            self.assertEqual((len(words), len(set(words))), (64, 1))
            self.assertEqual([words[0] >> a & 1 for a in range(64)], [a >> j & 1 for a in range(64)])
            self.assertEqual((words[5] & 1, words[5] >> 63), (0, 1), "address 0 holds zero and address 63 one, in every member")
        self.assertEqual(st.contents("p0")[0], 0xAAAAAAAAAAAAAAAA)

    def test_they_are_the_words_the_build_put_in(self) -> None:
        make = maker()
        for m in st.MEMBERS:
            self.assertEqual(list(st.contents(m)), [make.word(m, lut) for lut in range(64)])
        self.assertEqual(list(st.MEMBERS), DESIGN["members"]["names"])

    def test_names_that_are_none(self) -> None:
        for bad in ("p6", "zero", "", "P0"):
            with self.subTest(bad), self.assertRaisesRegex(ValueError, "no member"):
                st.contents(bad)
            with self.assertRaisesRegex(ValueError, "no member"):
                st.set_of(bad)
        for bad in (-1, 24, True, "0", 1.0):
            with self.subTest(bad), self.assertRaisesRegex(ValueError, "no run"):
                st.set_name(bad)
            with self.assertRaisesRegex(ValueError, "no run"):
                st.of_run(bad)
        self.assertEqual((st.set_of("p4"), st.set_name(0), st.set_name(23)), ("s5_6_p4", "s5_6r0", "s5_6r23"))

    def test_the_runs_of_part_2_are_every_lut_in_every_member_once(self) -> None:
        every = [(m, x) for r in range(st.RUNS) for m, luts in [st.of_run(r)] for x in luts]
        self.assertEqual(sorted(every), sorted((m, x) for m in st.MEMBERS for x in range(64)))
        self.assertEqual((st.RUNS, st.of_run(0), st.of_run(5)[0], st.of_run(5)[1][0], st.of_run(23)), (24, ("p0", list(range(16))), "p1", 16, ("p5", list(range(48, 64)))))
        for r in range(st.RUNS):
            sites = list(dict.fromkeys(ENTRIES[64 * x]["name"] for x in st.of_run(r)[1]))
            self.assertEqual(sites, [s["name"] for s in DESIGN["lut"]["sites"][4 * (r % 4): 4 * (r % 4) + 4]], "two pairs of neighbouring sites")


class TheCells(unittest.TestCase):
    def test_every_cell_is_where_the_table_has_it_for_the_site_of_s5a(self) -> None:
        self.assertEqual(([e["cell"] for e in ENTRIES], len({(e["address"], e["word"], e["bit"]) for e in ENTRIES})), (list(range(4096)), 4096))
        for e in ENTRIES[::61]:
            site = DESIGN["lut"]["sites"][e["site"]]
            t = TABLE["luts"][4 * site["s5a_site"] + e["lut"] % 4]
            far, word, bit = t["places"][e["lut_address"]]
            self.assertEqual((e["address"], e["word"], e["bit"], e["inverted"], e["name"], e["position"], e["lut"] // 4),
                             (int(far, 16), word, bit, e["lut_address"] in t["inverted"], t["site"], t["position"], e["site"]))

    def test_a_table_that_does_not_have_these_luts_so_is_refused(self) -> None:
        def changed(fn) -> dict:
            t = copy.deepcopy(TABLE); fn(t["luts"]); return t
        first = 4 * DESIGN["lut"]["sites"][3]["s5a_site"]
        for name, fn, says in (("another site", lambda L: L[first].update(site="SLICE_X0Y0"), "the table has no LUT"),
                               ("another position", lambda L: L[first + 1].update(position="A6LUT"), "the table has no LUT"),
                               ("a place short", lambda L: L[first]["places"].pop(), "with 64 places"),
                               ("a place twice", lambda L: L[first]["places"].__setitem__(5, L[first + 2]["places"][9]), "one the table has twice"),
                               ("no place of a frame", lambda L: L[first]["places"].__setitem__(5, [L[first]["places"][5][0], 101, 3]), "no place of a frame"),
                               ("a bit there is not", lambda L: L[first]["places"].__setitem__(5, [L[first]["places"][5][0], 7, 32]), "no place of a frame"),
                               ("a word below zero", lambda L: L[first]["places"].__setitem__(5, [L[first]["places"][5][0], -1, 3]), "no place of a frame"),
                               ("a bit below zero", lambda L: L[first]["places"].__setitem__(5, [L[first]["places"][5][0], 7, -1]), "no place of a frame"),
                               ("another number", lambda L: L[first].update(lut=999), "the table has no LUT")):
            with self.subTest(name), self.assertRaisesRegex(ValueError, says):
                st.entries_of(DESIGN, changed(fn))
        with self.assertRaisesRegex(ValueError, "the table has no LUT"):
            st.entries_of(DESIGN, {"luts": TABLE["luts"][:40]})
        short = copy.deepcopy(DESIGN); short["lut"]["sites"].pop()
        with self.assertRaisesRegex(ValueError, "not of 16 sites"):
            st.entries_of(short, TABLE)
        turned = copy.deepcopy(DESIGN); turned["lut"]["sites"][3], turned["lut"]["sites"][4] = turned["lut"]["sites"][4], turned["lut"]["sites"][3]
        with self.assertRaisesRegex(ValueError, "not of 16 sites of 4 LUTs, in order"):
            st.entries_of(turned, TABLE)

    def test_frames_the_census_does_not_have(self) -> None:
        lay = s2_2_shares.layout(CENSUS)
        last = max(lay["block0"])
        with self.assertRaisesRegex(ValueError, f"the census has no address of block type 0 after {last:#010x}"):
            st.after_of(CENSUS, [ENTRIES[0]["address"], last])
        self.assertEqual(st.after_of(CENSUS, [ENTRIES[0]["address"]]), {ENTRIES[0]["address"]: ENTRIES[0]["address"] + 1})
        for entries, whole in (([dict(ENTRIES[0], address=last + 0x1000)], set()), (ENTRIES[:1], {last + 0x1000})):
            with self.assertRaisesRegex(ValueError, "a frame with cells, or a frame written, is no address of block type 0 of the census"):
                st.reads(CENSUS, entries, whole, True)

    def test_what_a_run_cannot_hold_is_refused(self) -> None:
        for where, name, small, says in ((st, "ACC_MAX", 100, "entries; a list holds 100"), (s2_2_shares, "LIST_MAX", 20, "reads; a run's list holds 20"),
                                         (st4, "RESULT_MAX_WORDS", 1000, "words; its area holds 1000")):
            real = getattr(where, name)
            setattr(where, name, small)
            try:
                for make in (lambda: st.plan_as_loaded("p0", DESIGN, CENSUS, TABLE), lambda: st.plan(3, DESIGN, CENSUS, TABLE)):
                    with self.subTest(name), self.assertRaisesRegex(ValueError, says):
                        make()
            finally:
                setattr(where, name, real)

    def test_a_cell_the_table_says_is_inverted(self) -> None:
        """S5.2's table has no inverted cell at any of its 512 LUTs. The programs carry what a table says all the same,
        and here a table is made up that says it of three cells of one LUT."""
        self.assertEqual(sum(len(t["inverted"]) for t in TABLE["luts"]), 0)
        lut = 9
        t = copy.deepcopy(TABLE)
        t["luts"][4 * DESIGN["lut"]["sites"][lut // 4]["s5a_site"] + lut % 4]["inverted"] = [0, 5, 63]
        entries = st.entries_of(DESIGN, t)
        self.assertEqual([e["cell"] for e in entries if e["inverted"]], [64 * lut, 64 * lut + 5, 64 * lut + 63])
        self.assertEqual([{k: v for k, v in e.items() if k != "inverted"} for e in entries], [{k: v for k, v in e.items() if k != "inverted"} for e in ENTRIES])
        words = st.contents("p0")
        cells = st.cells_of(entries, [lut - 1, lut], words)
        self.assertEqual([(c["lut"], c["loaded"], c["bit_before"], c["inverted"]) for c in cells], [(lut - 1, 0, 0, False), (lut, 0, 1, True)],
                         "loaded with zero, the bit of an inverted cell reads one")
        frames = J.frames_of(clean(P1[0])[0].words)                                          # the frames with p0 in the cells, none inverted
        self.assertEqual(J.held_by(frames, ENTRIES), list(words))
        held = J.held_by(frames, entries)
        self.assertEqual([h ^ w for h, w in zip(held, words)], [0] * lut + [1 | 1 << 5 | 1 << 63] + [0] * (63 - lut), "the same frames, read by a table that says three cells are inverted")

    def test_address_0_of_a_pair_of_sites_is_one_frame_and_four_words(self) -> None:
        at = [(ENTRIES[64 * x]["address"], ENTRIES[64 * x]["word"], ENTRIES[64 * x]["bit"]) for x in range(64)]
        for k in range(8):
            mine = at[8 * k: 8 * k + 8]
            self.assertEqual((len({f for f, _, _ in mine}), len({w for _, w, _ in mine}), len(set(mine))), (1, 4, 8))
        self.assertEqual(len({f for f, _, _ in at}), 8)
        self.assertEqual(st.written(ENTRIES), list(dict.fromkeys(f for f, _, _ in at)))
        self.assertEqual(st.written(ENTRIES, range(16, 32)), list(dict.fromkeys(f for f, _, _ in at[16:32])))


class PartOne(unittest.TestCase):
    """The lists of a run that writes nothing."""

    def test_the_plan(self) -> None:
        for name in P1:
            p = plan(name)
            self.assertEqual((p["kind"], p["member"], len(p["states"]), p["writes"], p["wblk"], p["cells"], p["write_list"]), (st.AS_LOADED, name[-2:], 1, 0, [], [], []))
            self.assertEqual((len(p["entries"]), len(p["log"]), len(p["reads"]), p["may_write"], p["records"], p["result_words"], p["hdr"]),
                             (361, 360, 96, 0x00101010, 108, 52640, 64 + 16 + 2 * 360))
            self.assertEqual(len(p["log"]), J.LOG_ACCESSES[st.AS_LOADED])
            self.assertEqual(p["entries"], plan(P1[0])["entries"], "the list of accesses does not depend on the member: every member reads zero and one at the bases")
            self.assertEqual(p["loaded"], st.contents(p["member"]))

    def test_the_reads_are_the_eight_columns_of_the_cells_whole(self) -> None:
        p = plan(P1[0])
        cols = [c for c in s2_2_shares.columns(s2_2_shares.layout(CENSUS)) if {e["address"] for e in ENTRIES} & set(c)]
        self.assertEqual((len(cols), p["reads"]), (8, [r for c in cols for r in s2_2_shares.reads_of(c)]))
        after = st.after_of(CENSUS, st.written(ENTRIES))
        self.assertTrue(set(after.values()) <= {far + j for far, n in p["reads"] for j in range(n)}, "the frame after each frame part 2 writes is read too")
        self.assertTrue(all(nxt == far + 1 for far, nxt in after.items()))

    def test_the_list_of_accesses(self) -> None:
        e = plan(P1[2])["entries"]
        marks = [i for i, (k, _, _) in enumerate(e) if k == A_MARK]
        self.assertEqual([e[i] for i in marks], [(A_MARK, 0, MARK_FRAMES), (A_MARK, 0, MARK_END)])
        before, after = e[:marks[0]], e[marks[0] + 1:marks[1]]
        self.assertEqual(before[:2], [(A_READ, REG["DNA_LOW"], 0), (A_READ, REG["DNA_HIGH"], 0)])
        base = [(A_WRITE, REG["LUT_ADDR"], 63), (A_EXPECT, REG["LUT_ADDR"], 63),
                (A_WRITE, REG["WORD"], 0), (A_EXPECT, REG["WORD"], 0), (A_EXPECT, REG["LUT_DATA"], 0xFFFFFFFF),
                (A_WRITE, REG["WORD"], 1), (A_EXPECT, REG["WORD"], 1), (A_EXPECT, REG["LUT_DATA"], 0xFFFFFFFF),
                (A_WRITE, REG["LUT_ADDR"], 0), (A_EXPECT, REG["LUT_ADDR"], 0),
                (A_WRITE, REG["WORD"], 0), (A_EXPECT, REG["WORD"], 0), (A_EXPECT, REG["LUT_DATA"], 0),
                (A_WRITE, REG["WORD"], 1), (A_EXPECT, REG["WORD"], 1), (A_EXPECT, REG["LUT_DATA"], 0)]
        self.assertEqual(before[2:18], base)
        ones = before[18:18 + 2 * 129]
        self.assertEqual(ones[:3], [(A_WRITE, REG["LUT_ADDR"], 63), (A_WRITE, REG["ONE"], 0), (A_EXPECT, REG["ONE"], 0x80000000)])
        self.assertEqual(ones[129:132], [(A_WRITE, REG["LUT_ADDR"], 0), (A_WRITE, REG["ONE"], 0), (A_EXPECT, REG["ONE"], 0)])
        self.assertEqual([v for k, a, v in ones if (k, a) == (A_EXPECT, REG["ONE"])], [0x80000000 | x for x in range(64)] + list(range(64)))
        turns = before[18 + 258:-3]
        self.assertEqual(len(turns), 12 * 5)
        self.assertEqual([v for k, a, v in turns if (k, a) == (A_WRITE, REG["LUT_ADDR"])], [1, 2, 4, 8, 16, 32, 62, 61, 59, 55, 47, 31])
        self.assertEqual([t for t in turns if t[1] != REG["LUT_ADDR"]], [(A_WRITE, REG["WORD"], 0), (A_READ, REG["LUT_DATA"], 0), (A_WRITE, REG["WORD"], 1), (A_READ, REG["LUT_DATA"], 0)] * 12)
        self.assertEqual(before[-3:], [(A_WRITE, REG["LUT_ADDR"], 0), (A_READ, REG["COUNT"], 0), (A_READ, REG["COUNT"], 0)])
        self.assertEqual(after, base + [(A_READ, REG["DNA_LOW"], 0), (A_READ, REG["DNA_HIGH"], 0), (A_READ, REG["COUNT"], 0), (A_READ, REG["COUNT"], 0)])
        self.assertEqual([(i, start, a) for i, start, a in st.turned_alone()][:7], [(0, 0, 1), (1, 0, 2), (2, 0, 4), (3, 0, 8), (4, 0, 16), (5, 0, 32), (0, 63, 62)])

    def test_nothing_is_held_of_the_outputs_but_at_the_two_bases(self) -> None:
        """What a word of outputs reads anywhere else depends on the nets, which the lists are not given: there it is recorded."""
        for name in (P1[0], st.set_name(7)):
            address = None
            for kind, addr, value in plan(name)["entries"]:
                if addr == REG["LUT_ADDR"] and kind == A_WRITE:
                    address = value
                if addr == REG["LUT_DATA"] and kind == A_EXPECT:
                    self.assertIn((address, value), ((0, 0), (63, 0xFFFFFFFF)))
                self.assertNotEqual((kind, addr), (A_WRITE, REG["LUT_DATA"]))
        self.assertEqual({addr - PL for name in (P1[0], st.set_name(7)) for kind, addr, _ in plan(name)["entries"] if kind == A_WRITE}, {0x04, 0x0c, 0x14})


class PartTwo(unittest.TestCase):
    """The lists and the block of a run that turns sixteen LUTs."""

    def test_the_plan(self) -> None:
        for r in range(st.RUNS):
            p = plan(st.set_name(r))
            self.assertEqual((p["kind"], p["run"], p["member"], p["luts"]), (st.TURNS, r, *st.of_run(r)))
            self.assertEqual((len(p["entries"]), len(p["log"]), len(p["reads"]), p["may_write"], p["writes"], p["records"], p["result_words"]),
                             (300, 265, 36, 0x00101010, 32, 244, 117730))
            self.assertEqual([(s["name"], s["writes"], s["turned_over"]) for s in p["states"]], [("before", 0, []), ("the turns", 32, [])])
            self.assertEqual(len(p["log"]), J.LOG_ACCESSES[st.TURNS])
            self.assertEqual(p["result_words"], st4.result_words(2, 36, 265, 32))
            self.assertLess(p["result_words"], st4.RESULT_MAX_WORDS)

    def test_the_cells_are_address_0_of_the_runs_luts(self) -> None:
        for r in (0, 9, 22):
            p = plan(st.set_name(r))
            self.assertEqual([(c["lut"], c["lut_address"], c["cell"]) for c in p["cells"]], [(x, 0, 64 * x) for x in p["luts"]])
            for c in p["cells"]:
                self.assertEqual((c["loaded"], c["bit_before"], c["flip"]), (0, int(c["inverted"]), c["word"] << 8 | c["bit"]))
            self.assertEqual(p["schedule"], [(n, back) for n in range(16) for back in (False, True)])
            self.assertEqual(p["write_list"], [(c["address"], c["flip"]) for c in p["cells"] for _ in range(2)])

    def test_the_block_names_two_addresses_and_just_the_sixteen_bits(self) -> None:
        p = plan(st.set_name(6))
        fars = list(dict.fromkeys(c["address"] for c in p["cells"]))
        self.assertEqual(len(fars), 2)
        self.assertEqual(p["wblk"], st4.write_block(fars, [(far, w, sum(1 << c["bit"] for c in p["cells"] if (c["address"], c["word"]) == (far, w)))
                                                           for far in fars for w in sorted({c["word"] for c in p["cells"] if c["address"] == far})], p["write_list"]))
        places = {(c["address"], c["word"]) for c in p["cells"]}
        self.assertEqual((len(places), [sum(1 for c in p["cells"] if (c["address"], c["word"]) == at) for at in sorted(places)], len(p["wblk"])),
                         (8, [2] * 8, len(st4.write_block(fars, [(far, w, 1 << 31 | 1 << 15) for far, w in sorted(places, key=lambda x: (fars.index(x[0]), x[1]))], p["write_list"]))))
        self.assertEqual({c["bit"] for c in p["cells"]}, {15, 31})
        self.assertEqual([w["next"] - w["address"] for w in p["write"]], [1, 1])
        self.assertFalse(any(w["next_in_another_column"] for w in p["write"]))

    def test_the_reads_are_the_two_columns_written_whole_and_every_read_that_delivers_a_cell(self) -> None:
        p = plan(st.set_name(1))
        cols = s2_2_shares.columns(s2_2_shares.layout(CENSUS))
        fars = {c["address"] for c in p["cells"]}
        whole = [r for c in cols if fars & set(c) for r in s2_2_shares.reads_of(c)]
        deliver = [r for c in cols for r in s2_2_shares.reads_of(c) if {e["address"] for e in ENTRIES} & {r[0] + j for j in range(r[1])}]
        self.assertEqual((len(whole), len(deliver)), (24, 16))
        self.assertEqual(sorted(p["reads"]), sorted(set(whole) | set(deliver)))
        self.assertTrue(set(p["reads"]) <= set(plan(P1[0])["reads"]), "part 1 has read every frame a run of part 2 reads")

    def test_the_list_of_accesses(self) -> None:
        p = plan(st.set_name(13))
        e = p["entries"]
        ends = [i for i, x in enumerate(e) if x == (A_MARK, 0, MARK_END)]
        frames = [i for i, x in enumerate(e) if x == (A_MARK, 0, MARK_FRAMES)]
        self.assertEqual((len(ends), len(frames)), (2, 2))
        first = e[:ends[0] + 1]
        self.assertEqual(([x for x in first if x[0] == A_MARK], st4.n_writes(first)), ([(A_MARK, 0, MARK_FRAMES), (A_MARK, 0, MARK_END)], 0))
        base = plan(P1[0])["entries"][2:18]
        number, counter = [(A_READ, REG["DNA_LOW"], 0), (A_READ, REG["DNA_HIGH"], 0)], [(A_READ, REG["COUNT"], 0)] * 2
        self.assertEqual(first, number + base + counter + [(A_MARK, 0, MARK_FRAMES)] + base + [(A_MARK, 0, MARK_END)])
        self.assertEqual(e[ends[0] + 1:][-(16 + 2 + 1 + 16 + 2 + 1) - 5:],
                         [(A_EXPECT, REG["ONE"], p["luts"][-1]), (A_WRITE, REG["WORD"], 0), (A_EXPECT, REG["LUT_DATA"], 0), (A_WRITE, REG["WORD"], 1), (A_EXPECT, REG["LUT_DATA"], 0)]
                         + base + counter + [(A_MARK, 0, MARK_FRAMES)] + base + number + [(A_MARK, 0, MARK_END)])
        second = e[ends[0] + 1:frames[1]]
        writes = [i for i, x in enumerate(second) if x[0] == A_MARK]
        self.assertEqual([second[i] for i in writes], [st4.mark_write(k) for k in range(32)])
        for n, x in enumerate(p["luts"]):
            over, back = second[writes[2 * n] + 1:writes[2 * n + 1]], second[writes[2 * n + 1] + 1:writes[2 * n + 2] if 2 * n + 2 < 32 else writes[2 * n + 1] + 6]
            self.assertEqual(over, [(A_WRITE, REG["ONE"], x), (A_EXPECT, REG["ONE"], 0x80000000 | x), (A_WRITE, REG["WORD"], 0), (A_READ, REG["LUT_DATA"], 0),
                                    (A_WRITE, REG["WORD"], 1), (A_READ, REG["LUT_DATA"], 0), (A_READ, REG["COUNT"], 0)])
            self.assertEqual(back, [(A_EXPECT, REG["ONE"], x), (A_WRITE, REG["WORD"], 0), (A_EXPECT, REG["LUT_DATA"], 0), (A_WRITE, REG["WORD"], 1), (A_EXPECT, REG["LUT_DATA"], 0)])
        self.assertEqual(e[frames[1] + 1:ends[1]][-2:], [(A_READ, REG["DNA_LOW"], 0), (A_READ, REG["DNA_HIGH"], 0)])
        self.assertFalse([x for x in e[ends[0] + 1:] if x[0] == A_WRITE and x[1] == REG["LUT_ADDR"] and x[2] not in (0, 63)])
        self.assertEqual(p["acc"][:4], [0x18 | A_READ, 0, 0x1c | A_READ, 0])

    def test_the_command_prints_the_thirty_runs(self) -> None:
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_6_states.py")], capture_output=True, text=True)
        lines = done.stdout.splitlines()
        self.assertEqual((done.returncode, len(lines)), (0, 6 + 24 * 3))
        self.assertEqual(lines[0], "s5_6_p0: no write, 361 entries (360 accesses), 96 reads, may write 0x00101010, 108 records, result 52640 words (210560 bytes)")
        self.assertEqual(lines[6], "s5_6r0: p0, LUTs 0 to 15, 32 writes, 300 entries (265 accesses), 36 reads a state, may write 0x00101010, 244 records, result 117730 words (470920 bytes)")
        self.assertEqual(lines[7], "  0x00400d1a, 0x00400d1b after it: SLICE_X11Y7 at words [14, 15], SLICE_X11Y9 at words [18, 19]")


class TheSets(unittest.TestCase):
    def test_the_thirty_sets_are_the_plans(self) -> None:
        self.assertEqual(sorted(J.SETS), sorted(P1 + [st.set_name(r) for r in range(st.RUNS)]))
        for name in (P1[4], st.set_name(17)):
            exp, p = M.the_set(name), plan(name)
            self.assertEqual(s1a_run.planned_words(exp)[32:], s2_2_shares.list_words(p["reads"]) + p["acc"] + p["wblk"])
            par = [int(w, 16) for w in exp["params"]]
            self.assertEqual((par[2], par[7], par[16], par[18], par[19], par[20], par[26]), (10, len(p["states"]), len(p["reads"]), len(p["entries"]), p["may_write"], p["writes"], 0x53354231))
            self.assertEqual((exp["records"], exp["result_words"], exp["pl_design"]["card_name"]), (p["records"], p["result_words"], f"s5b_{p['member']}.bit"))
            layout = J.SETS[name]
            self.assertEqual((layout.HDR, layout.REC, layout.STAGE, layout.KIND), (p["hdr"], 480, 10, p["kind"]))
        self.assertEqual((J.SETS[P1[3]].RUN, J.SETS[st.set_name(11)].RUN), ("p3", 11))
        self.assertEqual({name: s1a_run.STAGES[name]["known"] for name in J.SETS}, {name: st.DESIGN for name in J.SETS})
        self.assertEqual(sorted(n for n in J.SETS if "s5_6_part_1" in s1a_run.STAGES[n]), sorted(st.set_name(r) for r in range(st.RUNS)))

    def test_a_dry_run_of_part_1_and_none_of_part_2_before_part_1_is_stored(self) -> None:
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s5_6_p5", "--dry-run"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout[-300:] + done.stderr[-300:])
        self.assertIn("stage s5_6_p5, the word for COR1 00000000", done.stdout)
        self.assertIn("s5b_p5.bit", done.stdout)
        self.assertNotIn("write block", done.stdout)
        tree = M.tree_without_s5_6()                        # part 1 is stored here since 2026-12-21: asked where it is not
        self.assertEqual(sorted(q.name for q in (tree / "evidence").iterdir() if q.name.startswith("s5_6") and "_17A6" in q.name), [])
        done = subprocess.run([sys.executable, "-B", str(tree / "host" / "s1a_run.py"), "--stage", "s5_6_p5", "--dry-run"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, "the tree is whole for the run script: " + done.stdout[-300:] + done.stderr[-300:])
        done = subprocess.run([sys.executable, "-B", str(tree / "host" / "s1a_run.py"), "--stage", "s5_6r0", "--dry-run"], capture_output=True, text=True)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("the run of part 1 with p0 is not stored", done.stdout + done.stderr)


class JudgePartOne(unittest.TestCase):
    def test_every_member_as_loaded_passes_and_says_what_was_read(self) -> None:
        for j, name in enumerate(P1):
            r, v = clean(name)
            self.assertEqual((v["verdict"], v["problems"], r.violations, r.written), ("PASS", [], [], []), name)
            holds = v["frames"]["the_luts_hold"]
            self.assertEqual((holds["the_member_s"], holds["the_contents_of"], holds["words"], holds["luts_that_hold_otherwise"]),
                             (True, f"p{j}", [f"{w:016x}" for w in st.contents(f"p{j}")], []))
            self.assertEqual(v["base"], {"readings": 8, "as_said": True, "one_read_at": 128, "one_as_said": True})
            self.assertEqual(v["run"]["dna"], f"{M.DNA:015x}")
            self.assertEqual((v["pl"]["dna"]["readings"], v["pl"]["id"], v["run"]["went_through"], v["run"]["member"]), (2, "0x53354231", True, f"p{j}"))
            self.assertEqual(v["table"], [{"register_bit": i, "from": "zero" if start == 0 else "all ones", "address": a, "outputs": f"{M.gives(NETS, st.contents(f'p{j}'), a):016x}"}
                                          for i, start, a in st.turned_alone()], "the outputs as the made-up device gives them")
            self.assertEqual(v["bit_5"]["by_the_frames_read"], {"records": 96, "not_as_they_say": [], "nothing_said_of": []})
            self.assertNotIn("as_said", v["bit_5"], "part 1 sets bit 5 down and holds it to nothing")
            self.assertEqual(sorted(v["registers_beside_s2a"]), ["COR0", "STAT"])

    def test_the_verdict_does_not_depend_on_what_hangs_on_what(self) -> None:
        other = M.drawn(7)
        self.assertNotEqual(other, NETS)
        r, v = clean(P1[1], other)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        self.assertNotEqual([row["outputs"] for row in v["table"]], [row["outputs"] for row in clean(P1[1])[1]["table"]])
        text = json.dumps(v)
        for word in ("driver", "hangs on", "\"edges\"", "\"pins\"", "nets.json"):
            self.assertNotIn(word, text.replace("what hangs on what: no reading here is held to the design's nets", ""), word)

    def test_another_member_than_the_set_s_is_seen_in_the_frames(self) -> None:
        r = M.Run(P1[3], words=st.contents("p2"))
        v = judged(P1[3], r)
        self.assertEqual((v["verdict"], r.words[2]), ("FAIL", 1), "every member reads zero and one at the bases: the design itself cannot tell them apart")
        self.assertEqual(v["problems"], ["64 of the 64 LUTs hold otherwise than the member p3 by S5.2's table; LUT 0 (SLICE_X11Y7, A6LUT) holds f0f0f0f0f0f0f0f0, "
                                         "the member has ff00ff00ff00ff00 — these are the contents of p2"])
        self.assertEqual((v["frames"]["the_luts_hold"]["the_contents_of"], v["run"]["the_luts_hold_the_member_s"]), ("p2", False))

    def test_one_cell_other_than_the_member_s(self) -> None:
        words = list(st.contents("p4")); words[37] ^= 1 << 22
        r = M.Run(P1[4], words=words)
        v = judged(P1[4], r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("1 of the 64 LUTs hold otherwise than the member p4 by S5.2's table; LUT 37 (SLICE_X40Y49, B6LUT) holds ffff0000ffbf0000, the member has ffff0000ffff0000", v["problems"][0])
        self.assertEqual((v["frames"]["the_luts_hold"]["luts_that_hold_otherwise"], v["frames"]["the_luts_hold"]["the_contents_of"]), ([37], None))

    def test_a_frame_changed_in_the_result_at_a_cell(self) -> None:
        r, _ = clean(P1[0])
        e = ENTRIES[64 * 9 + 5]
        k = next(i for i, (far, n) in enumerate(plan(P1[0])["reads"]) if far <= e["address"] < far + n)
        words = list(r.words)
        words[r.at(6 + k, DATA + FRAME * (e["address"] - plan(P1[0])["reads"][k][0] + 1) + e["word"])] ^= 1 << e["bit"]
        v = judged(P1[0], r, words=words)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any("1 of the 64 LUTs hold otherwise than the member p0 by S5.2's table; LUT 9 " in p for p in v["problems"]), v["problems"])

    def test_an_input_that_hangs_on_nothing_stops_the_run_of_its_member_and_no_other(self) -> None:
        pins = [list(six) for six in NETS]; pins[20][2] = ("z",)
        r = M.Run(P1[2], pins=pins)
        v = judged(P1[2], r)
        self.assertEqual((v["verdict"], r.words[2]), ("FAIL", 0xA0A))
        self.assertRegex(v["problems"][0], r"^PL access 7: word 0 of the outputs reads 0x[0-9a-f]{8} with the address register at all ones; every LUT gives one there, whatever the nets are$")
        self.assertEqual(v["problems"][1], "the run did not complete: status 0xa0a (a reading before the frames of a state was not what the list says)")
        self.assertEqual(judged(P1[3], M.Run(P1[3], pins=pins))["verdict"], "PASS", "p3 does not look at input 2")

    def test_faults_of_the_design(self) -> None:
        for fault, status, says in (
                ("fstuck", 0xA0A, "PL access 15: word 0 of the outputs reads 0x00002000 with the address register at zero; every LUT gives zero there, whatever the nets are"),
                ("fdna", 1, "PL access 2: the design does not say the die's number is in (0x012b4c6d)"),
                ("edisturb@5", 0xA0B, "PL access 352: word 0 of the outputs reads 0x00000020 with the address register at zero; every LUT gives zero there, whatever the nets are"),
                ("plflip@7", 0xA0A, "PL access 9: the register at 0x04 reads 0x0; 1 was written"),
                ("countstuck", 1, "PL access 339: the counter read 0x00010000 twice running: the design's clock did not go on"),
                ("plid", 0xA02, None)):
            with self.subTest(fault):
                r = M.Run(P1[2], fault)
                v = judged(P1[2], r)
                self.assertEqual((v["verdict"], r.words[2], r.violations), ("FAIL", status, []))
                if says:
                    self.assertEqual(v["problems"][0], says)
                if fault in ("fstuck", "edisturb@5"):
                    self.assertEqual((v["base"]["as_said"], v["base"]["one_as_said"], v["base"]["readings"]), (False, True, 3 if fault == "fstuck" else 7))

    def test_bit_5_that_shows_where_the_frames_do_not_say_so_is_set_down(self) -> None:
        r = M.Run(P1[2], "bit5@9")
        v = judged(P1[2], r)
        self.assertEqual((v["verdict"], v["problems"], len(v["bit_5"]["shown_after_records"]), len(v["bit_5"]["by_the_frames_read"]["not_as_they_say"])), ("PASS", [], 1, 1))
        self.assertEqual(v["bit_5"]["by_the_frames_read"]["not_as_they_say"], v["bit_5"]["shown_after_records"])

    def test_what_the_log_says_is_held_whatever_the_list_let_through(self) -> None:
        r, _ = clean(P1[5])
        log = lambda i: 80 + 2 * i + 1                                                       # noqa: E731 — where the value of access i lies
        e = plan(P1[5])["entries"]
        at = lambda want: 1 + [x for x in e if x[0] != A_MARK].index(want)                   # noqa: E731
        for name, i, change, says in (
                ("ONE says zero at all ones", at((A_EXPECT, REG["ONE"], 0x80000000 | 9)), lambda v: v & 0x7FFFFFFF, "LUT 9 gives zero with the address register at all ones"),
                ("ONE says one at zero", at((A_EXPECT, REG["ONE"], 9)), lambda v: v | 0x80000000, "LUT 9 gives 1 with the address register at zero and no cell of it turned over"),
                ("ONE reads another number", at((A_EXPECT, REG["ONE"], 9)), lambda v: 10, "ONE reads 0x0000000a; the number written was 9"),
                ("the number has a bit above its 57", 2, lambda v: v | 1 << 27, "the high half of the die's number reads 0x892b4c6d: bits above the 57 are set"),
                ("the number reads otherwise the second time", 357, lambda v: v ^ 1, "the die's number does not read the same every time: ['12b4c6c8e0f1a35', '12b4c6d8e0f1a35']")):
            with self.subTest(name):
                words = list(r.words); words[log(i)] = change(words[log(i)])
                v = judged(P1[5], r, words=words)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(any(says in p for p in v["problems"]), v["problems"][:4])
                self.assertEqual((v["base"]["as_said"], v["base"]["one_as_said"]), (True, not name.startswith("ONE says")))

    def test_what_the_judge_is_not_given(self) -> None:
        r, _ = clean(P1[0])
        kn = known(P1[0])
        for missing, says in (("table", "the design's record, the census, or S5.2's table was not given"), ("census", "the design's record, the census, or S5.2's table was not given"),
                              ("check_word", "the map of the check bits was not given: nothing can be said of bit 5"),
                              ("registers_under_s2a", "what the registers read in S3.0 and S4.0 was not given"), ("cor1_in_s4_0", "what the registers read in S3.0 and S4.0 was not given")):
            with self.subTest(missing):
                v = judged(P1[0], r, kn={k: x for k, x in kn.items() if k != missing})
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(any(p.startswith(says) for p in v["problems"]), v["problems"])
        v = judged(P1[0], r, kn=dict(kn, table={"luts": TABLE["luts"][:8]}))
        self.assertTrue(any(p.startswith("the plan of the step cannot be made from what was given: ValueError") for p in v["problems"]))
        other = M.Run(P1[0], exp=dict(M.the_set(P1[0]), list=M.the_set(P1[0])["list"][:-1], params=[w if i != 16 else "0000005f" for i, w in enumerate(M.the_set(P1[0])["params"])]))
        self.assertIn("the list of reads is not the one the step has for this run", judged(P1[0], other)["problems"])

    def test_the_frames_part_1_stored_are_taken_from_the_raw_words(self) -> None:
        r, _ = clean(P1[1])
        frames = J.frames_of(r.words)
        self.assertEqual(sorted(frames), sorted(far + j for far, n in plan(P1[1])["reads"] for j in range(n)))
        loaded = M.as_loaded("p1")
        self.assertTrue(all(list(frames[far]) == loaded[far] for far in frames))
        self.assertEqual(J.held_by(frames, ENTRIES), list(st.contents("p1")))
        self.assertEqual(J.held_by({far: f for far, f in frames.items() if far != ENTRIES[64 * 3]["address"]}, ENTRIES)[:8], [None] * 8, "a LUT of which a frame is missing is not said")
        for name, change, says in (("a run that stopped", lambda w: w.__setitem__(2, 0xA0A), "not the result of a run of one state and no write that went through"),
                                   ("a record of another read", lambda w: w.__setitem__(r.at(9, 15), 4), "record 9 of the stored result is not read 3 of its state, read cleanly"),
                                   ("a record with a code", lambda w: w.__setitem__(r.at(6, 2), 0x21), "record 6 of the stored result is not read 0 of its state, read cleanly"),
                                   ("a frame twice", lambda w: w.__setitem__(r.at(7, 0), w[r.at(6, 0)]), "twice"),
                                   ("two states said", lambda w: w.__setitem__(32 + 7, 2), "not the result of a run of one state and no write that went through"),
                                   ("a write said", lambda w: w.__setitem__(32 + J.J.P_WRITES, 1), "not the result of a run of one state and no write that went through"),
                                   ("a record more", lambda w: (w.__setitem__(3, w[3] + 1), w.extend([0] * 480)), "not the result of a run of one state and no write that went through"),
                                   ("a word short", lambda w: w.pop(), "not the result of a run of one state and no write that went through"),
                                   ("a record of another kind", lambda w: w.__setitem__(r.at(8, 1), 1), "record 8 of the stored result is not read 2 of its state, read cleanly"),
                                   ("a record of the prober's own", lambda w: w.__setitem__(r.at(8, 12), 1), "record 8 of the stored result is not read 2 of its state, read cleanly"),
                                   ("a record of no frame", lambda w: w.__setitem__(r.at(8, 14), 0), "record 8 of the stored result is not read 2 of its state, read cleanly"),
                                   ("a record of more frames than it holds", lambda w: w.__setitem__(r.at(8, 14), 4), "record 8 of the stored result is not read 2 of its state, read cleanly")):
            with self.subTest(name), self.assertRaisesRegex(ValueError, says):
                words = list(r.words); change(words); J.frames_of(words)
        with self.assertRaisesRegex(ValueError, "no header"):
            J.frames_of(r.words[:40])
        with self.assertRaisesRegex(ValueError, "one state and no write"):
            J.frames_of(clean(st.set_name(0))[0].words)


class JudgePartTwo(unittest.TestCase):
    def test_runs_pass_and_their_tables_are_what_the_device_gives(self) -> None:
        for name in (st.set_name(0), st.set_name(13), st.set_name(23)):
            r, v = clean(name)
            p = plan(name)
            self.assertEqual((v["verdict"], v["problems"], r.violations, len(r.written)), ("PASS", [], [], 32), name)
            self.assertEqual((v["run"]["run"], v["run"]["member"], v["run"]["luts"], v["run"]["luts_turned"], v["run"]["luts_that_follow"], v["run"]["bit_5_as_said"]),
                             (p["run"], p["member"], p["luts"], 16, 16, True))
            words = list(st.contents(p["member"]))
            for row, cell in zip(v["table"], p["cells"]):
                over = list(words); over[cell["lut"]] ^= 1
                self.assertEqual((row["lut"], row["site"], row["position"], row["outputs_turned_over"], row["outputs_turned_back"], row["one_said"], row["follows"]),
                                 (cell["lut"], cell["name"], cell["position"], f"{M.gives(NETS, over, 0):016x}", "0" * 16, [1, 0], True))
                was = cell["bit_before"]
                self.assertEqual(list(row["bit"].values()), [was, 1 - was, 1 - was, was])
                self.assertEqual(row["address"], f"{cell['address']:#010x}/{cell['word']}/{cell['bit']}")
            self.assertTrue(any(int(row["outputs_turned_over"], 16) & ~(1 << row["lut"]) for name_ in [st.set_name(0), st.set_name(13)] for row in clean(name_)[1]["table"]),
                            "somewhere a turn is seen at another LUT: the made-up device has nets")
            b = v["bit_5"]
            self.assertEqual((b["as_said"], len(b["shown_after_records"]), len(b["said_to_show_after_records"]), b["nothing_said_of_records"], b["by_the_frames_read"]["not_as_they_say"]),
                             (True, 48, 48, [], []))
            self.assertEqual((v["frames"]["states_read"], v["frames"]["bits_other"], v["frames"]["frames_of_the_writes_readings_held"]), (2, 0, 32 * 3 * 2))
            self.assertEqual({n: x["alike"] for n, x in v["beside_run_0_of_part_1"].items()}, {"STAT": True, "COR0": True, "DNA": True})

    def test_bit_5_is_said_for_the_three_readings_in_which_the_bit_stands_turned_over(self) -> None:
        _, v = clean(st.set_name(0))
        first = 1 + 5 + 36                                                                   # the reference frame, the five registers, the frames of the first state
        want = [first + 5 * e + k for e in range(32) for k in ((3,) if e % 2 == 0 else (0, 1))]
        self.assertEqual(v["bit_5"]["said_to_show_after_records"], want)
        self.assertEqual(v["bit_5"]["shown_after_records"], want)

    def test_the_verdict_does_not_depend_on_what_hangs_on_what(self) -> None:
        other = M.drawn(7)
        name = st.set_name(5)
        r, v = clean(name, other)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        self.assertNotEqual([row["outputs_turned_over"] for row in v["table"]], [row["outputs_turned_over"] for row in clean(name)[1]["table"]])
        self.assertEqual(r.exp, clean(name)[0].exp, "the same lists and the same block, whatever the device's nets are")

    def test_faults_of_a_write(self) -> None:
        name = st.set_name(0)
        for fault, status, verdict, follow, says in (
                ("wdeaf@3", 0xA0A, "FAIL", 1, "PL access 50: LUT 1 gives 0 with the address register at zero and its cell turned over by write 2: the design does not read the write"),
                ("wignored@1", 0xB42, "FAIL", 0, "write 0: reading C (record 45) has 0x00400d1a other than it must be in 1 bit(s), word 14 bit 15 the first: part 1's reading of it, "
                                                 "with the bit that stands turned over"),
                ("wother@3", 0xB42, "FAIL", 1, "write 2: reading C (record 55) has 0x00400d1a other than it must be in 1 bit(s), word 3 bit 16 the first"),
                ("wnext@2", 0xB42, "FAIL", 0, "write 1: reading C (record 50) has 0x00400d1b other than it must be in 1 bit(s), word 3 bit 16 the first"),
                ("wram@2", 0xB42, "FAIL", 0, "write 1: reading C (record 50) has 0x00400d1a other than it must be in 1 bit(s), word 18 bit 31 the first"),
                ("wstat@2", 0xB43, "FAIL", 0, "STAT does not read the same every time: 0x401079fc in record(s) [3, 46], 0x401079fd in record(s) [51]"),
                ("winit@2", 1, "FAIL", 16, "an edge of INIT is recorded in INT_STS (50023005, the write's transfer, record 49) that was not there before the run"),
                ("fstuck", 0xA0A, "FAIL", 0, "PL access 15: word 0 of the outputs reads 0x00002000 with the address register at zero; every LUT gives zero there, whatever the nets are"),
                ("plflip@40", 0xA0A, "FAIL", 2, "PL access 62: ONE reads 0x80000003; the number written was 2"),
                ("edisturb@3", 0xA0B, "FAIL", 0, "PL access 33: word 0 of the outputs reads 0x00000020 with the address register at zero; every LUT gives zero there, whatever the nets are"),
                ("wtimeout@2", 0x222, "FAIL", 0, "the run did not complete: status 0x222")):
            with self.subTest(fault):
                r = M.Run(name, fault)
                v = judged(name, r)
                self.assertEqual((v["verdict"], r.words[2], v["run"]["luts_that_follow"], r.violations), (verdict, status, follow, []))
                self.assertTrue(v["problems"][0].startswith(says), v["problems"][:2])

    def test_the_prober_stops_at_the_first_write_the_design_does_not_read(self) -> None:
        r = M.Run(st.set_name(0), "wdeaf@3")
        self.assertEqual((r.words[2], len(r.written)), (0xA0A, 3), "the third write was made, was not read by the design, and no fourth was sent")
        v = judged(st.set_name(0), r)
        self.assertEqual([row["follows"] for row in v["table"]][:3], [True, False, False])
        self.assertEqual((v["table"][1]["one_said"], v["table"][1]["bit"]["after_the_first_write"]), ([0], 1), "the frame has the bit; the design does not")

    def test_a_passing_run_in_which_something_is_not_as_said(self) -> None:
        name = st.set_name(0)
        for what, kw, key in (("bit 5 after a record it was not said for", {"fault": "wbit5@4"}, "shown_where_it_was_said_not_to"), ("bit 5 never", {"bit5": False}, "not_shown_where_it_was_said")):
            with self.subTest(what):
                v = judged(name, M.Run(name, **kw))
                self.assertEqual((v["verdict"], v["problems"], v["bit_5"]["as_said"], v["run"]["bit_5_as_said"], bool(v["bit_5"][key])), ("PASS", [], False, False, True))
                # the frames as they were read: where bit 5 never shows they say it of the same records; the one record
                # after which the fault shows it is the write's own, which reads no frame
                self.assertEqual(v["bit_5"]["by_the_frames_read"]["not_as_they_say"], [] if kw.get("fault") else v["bit_5"][key])
        v = judged(name, M.Run(name, env={"SM_DNA": "1"}))
        self.assertEqual((v["verdict"], v["beside_run_0_of_part_1"]["DNA"]), ("PASS", {"in_run_0_of_part_1": f"{M.DNA:015x}", "here": "000000000000001", "alike": False}))
        v = judged(name, clean(name)[0], kn=dict(known(name), in_run_0_of_part_1=dict(known(name)["in_run_0_of_part_1"], STAT="0x401079fd")))
        self.assertEqual((v["verdict"], v["beside_run_0_of_part_1"]["STAT"]["alike"], v["beside_run_0_of_part_1"]["COR0"]["alike"]), ("PASS", False, True))

    def test_the_frames_are_held_to_those_of_part_1_with_the_same_member(self) -> None:
        name = st.set_name(4)                                                               # p1
        r, _ = clean(name)
        kn = known(name)
        v = judged(name, r, kn=dict(kn, as_loaded_in_part_1={"frames": J.frames_of(M.part_1("p2")[0].words), "from": ["p2"]}))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any(p.startswith("state 0: the frame 0x") and "differs in" in p for p in v["problems"]))
        self.assertGreater(v["frames"]["bits_other"], 64)
        for missing, says in (("as_loaded_in_part_1", "the frames part 1 read of the member were not given: no frame can be held to them"),
                              ("in_run_0_of_part_1", "what STAT, COR0 and the die's number read in run 0 of part 1 was not given")):
            v = judged(name, r, kn={k: x for k, x in kn.items() if k != missing})
            self.assertEqual((v["verdict"], says in v["problems"]), ("FAIL", True))
        v = judged(name, r, kn={k: x for k, x in kn.items() if k != "as_loaded_in_part_1"})
        self.assertFalse(v["bit_5"]["as_said"], "with nothing to say it from, bit 5 is not as said")
        frames = dict(kn["as_loaded_in_part_1"]["frames"]); far = plan(name)["reads"][30][0]; del frames[far]
        v = judged(name, r, kn=dict(kn, as_loaded_in_part_1={"frames": frames, "from": ["short"]}))
        self.assertIn(f"state 0: part 1 did not read {far:#010x}", v["problems"])
        self.assertTrue(v["bit_5"]["nothing_said_of_records"])

    def test_a_write_that_is_not_the_step_s(self) -> None:
        name = st.set_name(0)
        exp = M.the_set(name)
        swapped = list(exp["wblk"]); n = len(swapped)
        swapped[n - 64:n - 62], swapped[n - 62:n - 60] = swapped[n - 62:n - 60], swapped[n - 64:n - 62]
        self.assertEqual(swapped, exp["wblk"], "a LUT's two writes are the same entry")
        swapped[n - 64:n - 60], swapped[n - 60:n - 56] = swapped[n - 60:n - 56], swapped[n - 64:n - 60]
        r = M.Run(name, exp=dict(exp, wblk=swapped))
        v = judged(name, r)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("the write block is not the one the step has for this run: its addresses, the bits of its cells and no other, the writes in the step's order", v["problems"])
        self.assertTrue(any(p.startswith("write 0 is at 0x") and p.endswith("the step has no such write there") for p in v["problems"]), v["problems"][:4])

    def test_the_command(self) -> None:
        run = lambda *a: subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_6_judge.py"), *a], capture_output=True, text=True)  # noqa: E731
        self.assertEqual(run().returncode, 2)
        done = run("/nonexistent/result.bin", "s5_6_p0")
        self.assertEqual((done.returncode, done.stdout.startswith("the result cannot be read")), (2, True))
        out = M.good_run(P1[0])
        done = run(str(out / "result.bin"), "s5_6_p9")
        self.assertEqual((done.returncode, "S5.6" in done.stdout, done.stderr), (2, True, ""), "a set that is none: the command says what it is for")
        done = run(str(out / "result.bin"), P1[0])
        self.assertEqual((done.returncode, json.loads(done.stdout)), (0, json.loads((out / "verdict.json").read_text())))


def tampered(tables: tuple[dict, dict], member: str, fn) -> tuple[dict, dict]:
    a, b = copy.deepcopy(tables)
    fn(a[member], b[member])
    return a, b


class TheGraph(unittest.TestCase):
    """The reading of the graph, on tables worked out from made-up nets (tests/s5_6_made_up.py, model_tables): the
    program is given the tables and never the nets."""

    def test_the_graph_of_every_drawn_device_is_the_device_s(self) -> None:
        for seed, kw in ((1, {}), (2, {}), (3, {}), (11, {"on_luts": 0.6}), (12, {"on_luts": 0.9, "elsewhere": 0.5}), (13, {"on_luts": 0.0})):
            pins = M.drawn(seed, **kw)
            g = F.graph(*M.model_tables(pins), design="made up")
            self.assertEqual(g["pins"], M.as_graph(pins), seed)
            self.assertEqual((g["whole"], g["listed"], g["not_turned"], g["given_back"]["not_given_back"]), (True, [], {}, []))
            self.assertEqual(F.edges(g["pins"]), M.edges(pins))
            self.assertEqual(g["counts"], {"inputs": 384, "with_a_driver": 384, "on_a_lut": len(M.edges(pins)), "on_the_register": 384 - len(M.edges(pins)), "listed": 0})
            self.assertEqual((g["schema"], g["schema_version"], g["label"], g["design"]), ("s5_6_graph", 1, "half-open", "made up"))
        self.assertEqual(len(M.edges(M.drawn(13, on_luts=0.0))), 0)
        self.assertGreater(len(M.edges(M.drawn(12, on_luts=0.9, elsewhere=0.5))), 300)

    def test_the_readings_counted(self) -> None:
        g = F.graph(*M.model_tables(NETS))
        self.assertEqual(g["given_back"]["readings"], 6 * (6 * 64 + 64 * 63))
        self.assertEqual(g["given_back"]["turned"], sum(len(row) for six in g["seen_through"] for row in six))

    def test_a_row_of_three_through_one_input_number_and_through_two(self) -> None:
        pins = [[("r", j) for j in range(6)] for _ in range(64)]
        pins[20][3], pins[30][3] = ("l", 10), ("l", 20)                                      # 10 -> 20 -> 30, all at input 3: the third turns with the second
        pins[21][1], pins[31][4] = ("l", 11), ("l", 21)                                      # 11 -> 21 at input 1, 21 -> 31 at input 4: the third must not turn with the first
        pins[40][0] = pins[40][5] = ("l", 39)                                                # one net on two inputs of one LUT
        pins[50][2], pins[51][2], pins[51][0] = ("l", 49), ("l", 49), ("l", 50)              # 49 feeds 50 and 51, and 50 feeds 51
        pins[60][1] = ("r", 4)                                                               # an input on another bit of the register
        a, b = M.model_tables(pins)
        self.assertEqual(int(b["p3"][10]["outputs_turned_over"], 16), 1 << 10 | 1 << 20 | 1 << 30)
        self.assertEqual(int(b["p1"][11]["outputs_turned_over"], 16), 1 << 11 | 1 << 21)
        self.assertEqual(int(b["p4"][11]["outputs_turned_over"], 16), 1 << 11)
        g = F.graph(a, b)
        self.assertEqual((g["pins"], g["listed"]), (M.as_graph(pins), []))
        self.assertEqual(g["seen_through"][30][3], [{"lut": 20}, {"lut": 10}, {"register": 3}], "the row, the driver first")
        self.assertEqual((g["seen_through"][31][4], g["seen_through"][31][1]), ([{"lut": 21}, {"register": 4}], [{"register": 1}]))
        self.assertEqual((g["pins"][40][0], g["pins"][40][5], g["pins"][60][1]), ({"lut": 39}, {"lut": 39}, {"register": 4}))
        self.assertEqual(g["seen_through"][60][4], [{"register": 4}])

    def test_an_input_that_hangs_on_nothing_is_listed_and_the_rest_stands(self) -> None:
        pins = [list(six) for six in NETS]; pins[20][2] = ("z",)
        g = F.graph(*M.model_tables(pins))
        # At the base of all ones that LUT gives zero in p2, and with it every LUT it reaches through input 2: there the
        # bits of the register do not turn what they turn from zero, and those inputs are listed too. On the device the
        # base reading of part 1 stops such a run before anything is read (JudgePartOne).
        below = sorted(F.reaches(M.as_graph(NETS), 2)[("lut", 20)])
        self.assertTrue(below)
        self.assertEqual(sorted((x["lut"], x["input"], x["why"]) for x in g["listed"]),
                         sorted([(20, 2, "no source turns it")] + [(y, 2, "a bit of the register turned from all ones does not turn it as from zero") for y in below]))
        want = M.as_graph(pins)
        for y in below:
            want[y][2] = None
        self.assertEqual((g["pins"], g["pins"][20][2], g["counts"]["with_a_driver"], g["counts"]["listed"]), (want, None, 383 - len(below), 1 + len(below)))
        self.assertEqual([x["sources"] for x in g["listed"] if x["lut"] == 20], [[]])

    def test_sets_that_do_not_lie_one_within_another(self) -> None:
        tables = M.model_tables(NETS)
        under_2 = F.reaches(M.as_graph(NETS), 2)[("register", 2)]
        x = next(x for x in range(64) if x not in under_2 and all(p != ("l", x) for six in NETS for p in six))    # a LUT that feeds nothing, and that bit 2 does not turn in p2
        y = next(y for y in range(64) if NETS[y][2] == ("r", 2))

        def also(a, b):                                                                      # LUT x is read turning LUT y — which bit 2 turns, and bit 2 does not turn x
            b[x]["outputs_turned_over"] = f"{int(b[x]['outputs_turned_over'], 16) | 1 << y:016x}"
        g = F.graph(*tampered(tables, "p2", also))
        self.assertEqual([(e["lut"], e["input"], e["why"], e["sources"]) for e in g["listed"]],
                         [(y, 2, "the sets of the sources that turn it do not lie one within another", [{"lut": x}, {"register": 2}])])
        self.assertIsNone(g["pins"][y][2])
        self.assertIn({"lut": x}, [n["source"] for n in g["given_back"]["not_given_back"]], "and the graph without that input does not give the reading back")

        feeds_at_2 = {p[1] for six in NETS for p in [six[2]] if p[0] == "l"}
        z = next(z for z in sorted(under_2) if z not in feeds_at_2 and NETS[z][2] == ("r", 2))
        for loads, y2 in ((True, next(q for q in sorted(feeds_at_2) if q != z and NETS[q][2] == ("r", 2))),
                          (False, next(q for q in range(64) if q not in feeds_at_2 and q != z and NETS[q][2] == ("r", 2)))):
            def looks_like_a_net(a, b):                                                      # the same reading of a LUT that bit 2 does turn: what a net from z to y2 gives at y2
                b[z]["outputs_turned_over"] = f"{int(b[z]['outputs_turned_over'], 16) | 1 << y2:016x}"
            g = F.graph(*tampered(tables, "p2", looks_like_a_net))
            self.assertEqual((g["listed"], g["pins"][y2][2]), ([], {"lut": z}), "a reading that is what a net gives is read as the net")
            back = g["given_back"]["not_given_back"]
            if loads:                                                                        # but a net to y2 would turn what y2 turns, and that was not read
                self.assertEqual([(n["source"], n["read"], set(n["by_the_graph"]) > set(n["read"])) for n in back], [({"lut": z}, [y2], True)])
            else:                                                                            # where y2 turns nothing more, nothing here can tell: the comparison is what holds it
                self.assertEqual(back, [])

    def test_a_bit_of_the_register_cannot_stand_before_another_source(self) -> None:
        pins = [[("r", j) for j in range(6)] for _ in range(64)]
        a, b = M.model_tables(pins)
        for row in a["p2"]:                                                                  # in p2 bit 3 is read turning LUT 5, from both bases; and LUT 3 is one bit 2 turns
            if row["register_bit"] == 3:
                row["outputs"] = f"{int(row['outputs'], 16) ^ 1 << 5:016x}"
        g = F.graph(a, b)
        self.assertEqual([(e["lut"], e["input"], e["why"], e["sources"]) for e in g["listed"]],
                         [(5, 2, "the sets of the sources that turn it do not lie one within another", [{"register": 3}, {"register": 2}])])

    def test_a_source_that_turns_more_than_the_one_behind_it(self) -> None:
        pins = [[("r", j) for j in range(6)] for _ in range(64)]
        pins[9][4] = ("l", 3)
        pins[20][4] = ("z",)                                                                 # nothing turns LUT 20 in p4: its input 4 is on nothing
        a, b = M.model_tables(pins)
        a["p4"] = [dict(row, outputs=f"{int(row['outputs'], 16) | (1 << 20 if row['from'] == 'all ones' else 0):016x}") for row in a["p4"]]   # as if the base of ones held
        g = F.graph(a, b)
        self.assertEqual([(e["lut"], e["input"]) for e in g["listed"]], [(20, 4)])
        b["p4"][3]["outputs_turned_over"] = f"{1 << 3 | 1 << 9 | 1 << 20:016x}"              # LUT 3 is read turning LUT 20 too, which bit 4 does not turn
        g = F.graph(a, b)
        self.assertEqual([(e["lut"], e["input"], e["why"], e["sources"]) for e in g["listed"]],
                         [(9, 4, "the sets of the sources that turn it do not lie one within another", [{"lut": 3}, {"register": 4}])],
                         "bit 4 turns LUT 3, and LUT 3 turns a LUT that bit 4 does not: no row; LUT 20 has its one source")
        self.assertEqual(g["pins"][20][4], {"lut": 3})

    def test_two_sources_that_turn_the_same_and_neither_the_other(self) -> None:
        pins = [[("r", j) for j in range(6)] for _ in range(64)]
        pins[9][0] = ("l", 3)
        a, b = M.model_tables(pins)
        b["p0"][4]["outputs_turned_over"] = f"{1 << 4 | 1 << 9:016x}"                        # LUT 4 turns LUT 9 as LUT 3 does
        g = F.graph(a, b)
        self.assertEqual([(e["lut"], e["input"], e["sources"]) for e in g["listed"]], [(9, 0, [{"lut": 3}, {"lut": 4}, {"register": 0}])])

    def test_a_bit_of_the_register_that_turns_otherwise_from_all_ones(self) -> None:
        tables = M.model_tables(NETS)

        def other(a, b):
            row = next(r for r in a if (r["register_bit"], r["from"]) == (4, "all ones"))
            row["outputs"] = f"{int(row['outputs'], 16) ^ 1 << 17:016x}"
        g = F.graph(*tampered(tables, "p4", other))
        self.assertEqual([(e["lut"], e["input"], e["why"]) for e in g["listed"]], [(17, 4, "a bit of the register turned from all ones does not turn it as from zero")])

        def gone(a, b):
            a[:] = [r for r in a if (r["register_bit"], r["from"]) != (1, "all ones")]
        g = F.graph(*tampered(tables, "p1", gone))
        self.assertEqual((len(g["listed"]), {e["input"] for e in g["listed"]}, g["whole"]), (64, {1}, True))

        def unread(a, b):
            next(r for r in a if (r["register_bit"], r["from"]) == (1, "zero"))["outputs"] = None
        g = F.graph(*tampered(tables, "p1", unread))
        self.assertEqual((g["whole"], len(g["listed"])), (False, 64))

    def test_a_lut_that_was_not_turned_or_did_not_follow(self) -> None:
        tables = M.model_tables(NETS)
        x = M.edges(NETS)[0][0]
        for name, fn in (("did not follow", lambda a, b: b[x].update(follows=False)), ("was not turned", lambda a, b: b.pop(x)),
                         ("has no reading", lambda a, b: b[x].update(outputs_turned_over=None))):
            with self.subTest(name):
                g = F.graph(*tampered(tables, "p3", fn))
                self.assertEqual((g["whole"], g["not_turned"]), (False, {"p3": [x]}))
        self.assertEqual(F.graph({}, {})["whole"], False)
        self.assertEqual(len(F.graph({}, {})["listed"]), 384)

    def test_a_lut_is_not_in_its_own_set(self) -> None:
        zero, _, missing = F.turned_by(*[t["p0"] for t in M.model_tables(NETS)])
        self.assertEqual((missing, len(zero)), ([], 70))
        self.assertTrue(all(x not in zero[("lut", x)] for x in range(64)))
        self.assertEqual(F.luts_of(0b1011), frozenset({0, 1, 3}))

    def test_the_command_says_with_its_code_whether_the_graph_is_whole_and_nothing_is_listed(self) -> None:
        import contextlib
        import io
        import s5_6_chain
        tables = M.model_tables(NETS)
        whole = F.graph(*tables)
        pins = [list(six) for six in NETS]; pins[20][2] = ("z",)
        listed = F.graph(*M.model_tables(pins))
        short = F.graph(*tampered(tables, "p3", lambda a, b: b.pop(7)))
        self.assertEqual((whole["whole"], whole["listed"], listed["whole"], bool(listed["listed"]), short["whole"], short["listed"]), (True, [], True, True, False, []))
        feeds_at_2 = {p[1] for six in NETS for p in [six[2]] if p[0] == "l"}
        z = next(z for z in sorted(F.reaches(M.as_graph(NETS), 2)[("register", 2)]) if z not in feeds_at_2 and NETS[z][2] == ("r", 2))
        y2 = next(q for q in sorted(feeds_at_2) if q != z and NETS[q][2] == ("r", 2))

        def looks_like_a_net(a, b):                                                          # LUT z is read turning y2 and nothing of what y2 turns
            b[z]["outputs_turned_over"] = f"{int(b[z]['outputs_turned_over'], 16) | 1 << y2:016x}"
        not_back = F.graph(*tampered(tables, "p2", looks_like_a_net))
        self.assertEqual((not_back["whole"], not_back["listed"], len(not_back["given_back"]["not_given_back"]), whole["given_back"]["not_given_back"]), (True, [], 1, []),
                         "every input has its one driver, and the graph does not give the readings back")
        feeds = {p[1] for six in NETS for p in six if p[0] == "l"}
        pins = [list(six) for six in NETS]; pins[next(y for y in range(64) if y not in feeds)][0] = ("z",)
        only_listed = F.graph(*M.model_tables(pins))                                         # an input on nothing, of a LUT that feeds nothing: listed, and no reading is otherwise
        self.assertEqual((only_listed["whole"], len(only_listed["listed"]), only_listed["given_back"]["not_given_back"]), (True, 1, []))
        real = s5_6_chain.found
        try:
            for found, code in ((whole, 0), (listed, 1), (short, 1), (not_back, 1), (only_listed, 1)):
                asked: list = []
                s5_6_chain.found = lambda first, second, found=found: asked.append((first, second)) or found
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(F.main(["--part-1", "one", "--part-2", "two"]), code)
                self.assertEqual((json.loads(out.getvalue()), asked), (json.loads(json.dumps(found)), [(Path("one"), Path("two"))]))

            def none(first, second):
                raise ValueError("part 1 does not stand: its chain is go on, 0 of 6 runs stored")
            s5_6_chain.found = none
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(F.main([]), 2)
            self.assertEqual(out.getvalue(), "REFUSED: part 1 does not stand: its chain is go on, 0 of 6 runs stored\n")
        finally:
            s5_6_chain.found = real

    def test_a_graph_that_goes_round_is_said(self) -> None:
        pins = [[{"register": j} for j in range(6)] for _ in range(64)]
        pins[1][0], pins[2][0] = {"lut": 2}, {"lut": 1}
        with self.assertRaisesRegex(ValueError, "goes round"):
            F.reaches(pins, 0)
        self.assertEqual(F.reaches(pins, 1)[("register", 1)], frozenset(range(64)))
        made = F.reaches(F.graph(*M.model_tables(NETS))["pins"], 3)
        self.assertEqual(made[("register", 3)], F.luts_of(M.gives(NETS, st.contents("p3"), 8)))

    def test_the_method_gives_back_the_design_s_own_nets_in_the_model(self) -> None:
        """Not a result of the device: the tables here are worked out from pl/s5b/nets.json by the test, which may read it.
        It says the reading can tell apart every kind of net the design was given."""
        nets = json.loads((ROOT / "pl" / "s5b" / "nets.json").read_text())
        pins = [[("l", p["lut"]) if "lut" in p else ("r", p["register"]) for p in six] for six in nets["pins"]]
        g = F.graph(*M.model_tables(pins))
        self.assertEqual((g["pins"], g["listed"], g["counts"]["on_a_lut"]), (nets["pins"], [], 92))


class OnTheTwin(unittest.TestCase):
    """The thirty runs on the twin, judged, and the graph read from their tables: the made-up device's nets come back."""

    def test_the_graph_of_the_device_from_its_thirty_runs(self) -> None:
        a = {m: clean(st.set_of(m))[1]["table"] for m in st.MEMBERS}
        b: dict = {m: [] for m in st.MEMBERS}
        for r in range(st.RUNS):
            _, v = clean(st.set_name(r))
            self.assertEqual(v["verdict"], "PASS", r)
            b[v["run"]["member"]] += v["table"]
        g = F.graph(a, b, design="the made-up device")
        self.assertEqual((g["pins"], g["whole"], g["listed"], g["given_back"]["not_given_back"]), (M.as_graph(NETS), True, [], []))
        self.assertEqual((a, {m: [{k: row[k] for k in ("lut", "outputs_turned_over", "follows")} for row in b[m]] for m in b}), M.model_tables(NETS),
                         "the tables of the runs are the tables the model has")


def log_at(i: int) -> int:
    """Where the value of access i of the log lies in a result."""
    return 80 + 2 * i + 1


def access(name: str, want: tuple, nth: int = 0) -> int:
    """The number in the log of the nth access of a set's list that is this entry."""
    e = [x for x in plan(name)["entries"] if x[0] != A_MARK]
    return 1 + [i for i, x in enumerate(e) if x == want][nth]


class MoreOfTheJudge(unittest.TestCase):
    """What a result that was changed, or a judge that was given something else, is told."""

    def test_part_1_what_the_run_was_given(self) -> None:
        r, _ = clean(P1[0])
        exp = M.the_set(P1[0])
        acc = list(exp["acc"])
        at = 2 * plan(P1[0])["entries"].index((A_EXPECT, REG["ONE"], 5)) + 1
        self.assertEqual(int(acc[at], 16), 5)
        acc[at] = "00000006"
        v = J.SETS[P1[0]].judge(r.words, known(P1[0]), s1a_run.planned_words(dict(exp, acc=acc)))
        self.assertIn("the list of accesses is not the one the step has for this run", v["problems"])
        par = list(exp["params"]); par[19] = f"{int(par[19], 16) | 1 << 0x10:08x}"        # the run may write one register more
        other = M.Run(P1[0], exp=dict(exp, params=par))
        v = judged(P1[0], other)
        self.assertEqual((v["verdict"], other.words[2]), ("FAIL", 1))
        self.assertEqual(v["problems"], ["the run's word of what it may write is 0x00111010; the step writes 0x00101010"])

    def test_part_1_the_registers(self) -> None:
        r, v0 = clean(P1[0])
        kn = known(P1[0])
        words = list(r.words); words[32 + J.J.P_COR1] ^= 0x10
        v = judged(P1[0], r, words=words)
        self.assertIn("the COR1 word the run was given is 00000010; what was read before is 0x00000000", v["problems"])
        under = dict(kn["registers_under_s2a"], IDCODE="0x13722094", STAT="0x00000000")
        v = judged(P1[0], r, kn=dict(kn, registers_under_s2a=under))
        self.assertEqual(v["problems"], ["the IDCODE word the run was given is 03722093; what was read before is 0x13722094", "IDCODE reads 0x13722093; it read 0x13722094 before"])
        self.assertEqual({n: x["alike"] for n, x in v["registers_beside_s2a"].items()}, {"STAT": False, "COR0": v0["registers_beside_s2a"]["COR0"]["alike"]})
        v = judged(P1[0], r, kn=dict(kn, registers_under_s2a=dict(kn["registers_under_s2a"], STAT="0x00000000")))
        self.assertEqual((v["verdict"], v["registers_beside_s2a"]["STAT"]["alike"]), ("PASS", False), "what STAT read under another design is set beside, and holds nothing")
        v = judged(P1[0], r, kn=dict(kn, cor1_in_s4_0="00000100"))
        self.assertIn("RBCRC_EN IS SET in COR1: the device reads itself back in the background, and no run that writes is made (docs/s4_plan.md, section 5)", v["problems"])

    def test_part_1_the_counter_and_the_frames(self) -> None:
        r, _ = clean(P1[4])
        i = access(P1[4], (A_READ, REG["COUNT"], 0), 3)                                     # the last reading of the counter
        words = list(r.words); words[log_at(i)] = words[log_at(i - 1)] - 5
        v = judged(P1[4], r, words=words)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any(p.startswith(f"PL access {i}: the counter read 0x") and "the design began again" in p for p in v["problems"]), v["problems"])
        words = list(r.words); words[r.at(6 + 40, 0)] += 0x800                              # a read of another address than the list has
        v = judged(P1[4], r, words=words)
        self.assertIn("state 0: the frames read are not those of the list", v["problems"])

    def test_the_command_says_fail_with_its_code(self) -> None:
        rec, _, out = M.run56(P1[1], "fstuck")
        self.assertEqual(rec["verdict"], "FAIL")
        was = dict(s1a_run.STAGES)
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_6_judge.py"), str(out / "result.bin"), P1[1]], capture_output=True, text=True)
        self.assertEqual((done.returncode, json.loads(done.stdout)["verdict"], was), (1, "FAIL", s1a_run.STAGES))

    def test_part_2_what_the_run_was_given(self) -> None:
        name = st.set_name(2)
        r, _ = clean(name)
        kn = known(name)
        v = judged(name, r, kn=dict(kn, as_loaded_in_part_1={"frames": {}, "from": []}))
        self.assertIn("the frames part 1 read of the member were not given: no frame can be held to them", v["problems"])

    def test_part_2_a_lut_that_does_not_show_its_turn_in_the_log(self) -> None:
        name = st.set_name(2)                                                               # LUTs 32 to 47 of p0
        r, v0 = clean(name)
        x = 37
        one = access(name, (A_EXPECT, REG["ONE"], st.SAYS_ONE | x))
        row = v0["table"][x - 32]
        self.assertEqual((row["lut"], row["follows"]), (x, True))
        # The first is of a reading the list only records: the run goes on, and that LUT alone does not follow. The others
        # are of readings the list holds: a prober that read them would have stopped there, the judge takes nothing after
        # that point as made, and the five LUTs before are the ones that follow.
        for what, i, change, follow, says in (
                ("its output in the word of outputs", one + 4, lambda v: v & ~(1 << x - 32), 15, f"PL access {one + 4}: word 1 of the outputs reads 0x"),
                ("what ONE says", one, lambda v: v & 0x7FFFFFFF, 5, f"PL access {one}: LUT {x} gives 0 with the address register at zero and its cell turned over by write {2 * (x - 32)}: "
                                                                        "the design does not read the write"),
                ("the outputs after the write back", one + 8, lambda v: 1 << 3, 5, f"PL access {one + 8}: word 0 of the outputs reads 0x00000008 with the address register at zero; "
                                                                                   "every LUT gives zero there, whatever the nets are"),
                ("what ONE says after the write back", one + 6, lambda v: v | 0x80000000, 5, f"PL access {one + 6}: LUT {x} gives 1 with the address register at zero and no cell of it turned over")):
            with self.subTest(what):
                words = list(r.words); words[log_at(i)] = change(words[log_at(i)])
                self.assertNotEqual(words, r.words)
                v = judged(name, r, words=words)
                self.assertEqual((v["verdict"], v["table"][x - 32]["follows"], v["run"]["luts_that_follow"]), ("FAIL", False, follow))
                self.assertTrue(any(p.startswith(says) for p in v["problems"]), v["problems"][:6])
                if follow == 15:
                    self.assertEqual(v["problems"], [next(p for p in v["problems"] if p.startswith(says)),
                                                     f"15 of the run's 16 LUTs follow; the first that does not is LUT {x} ({row['position']} of {row['site']}, {row['address']})"])
                    self.assertTrue(v["problems"][0].endswith(f" — with LUT(s) [{x}] turned over: a LUT that is turned over does not read one"), v["problems"][0])

    def test_part_2_a_bit_that_does_not_read_as_it_must_at_its_place(self) -> None:
        name = st.set_name(2)
        r, v0 = clean(name)
        kn = known(name)
        without = {k: x for k, x in kn.items() if k != "as_loaded_in_part_1"}
        cell = plan(name)["cells"][0]
        for which, reading, says in ((0, 1, f"write 0: the bit at the place reads {1 - cell['bit_before']} before it; by S5.2's table, the member and the writes before, it is {cell['bit_before']}"),
                                     (1, 3, f"write 1: the bit at the place reads {1 - cell['bit_before']} after it; it was to be turned over to {cell['bit_before']}")):
            k = v0["writes"][which]["records"][reading]
            words = list(r.words); words[r.at(k, DATA + FRAME + cell["word"])] ^= 1 << cell["bit"]
            v = judged(name, r, words=words, kn=without)
            self.assertIn(says, v["problems"])
            self.assertEqual(v["table"][0]["follows"], False)
            v = judged(name, r, words=words)                                                # and with part 1's frames given: the frame is held whole
            self.assertIn(f"write {which}: reading {'ABC'[reading if reading < 2 else 2]} (record {k}) has {cell['address']:#010x} other than it must be in 1 bit(s), word {cell['word']} "
                          f"bit {cell['bit']} the first: part 1's reading of it, with the bit that stands turned over", v["problems"])
            self.assertIn(says, v["problems"])
        k_a, k_b, k_w, k_c = v0["writes"][0]["records"][:4]
        words = list(r.words)
        for k, at in ((k_a, DATA + FRAME), (k_b, DATA + FRAME), (k_c, DATA + FRAME), (k_w, DATA + J.J.WS_DATA)):
            words[r.at(k, at + cell["word"])] ^= 1 << cell["bit"]                           # the same write as the records have it, of a bit that stood the other way
        v = judged(name, r, words=words, kn=without)
        self.assertIn(f"write 0: the bit at the place reads {1 - cell['bit_before']} before it; by S5.2's table, the member and the writes before, it is {cell['bit_before']}", v["problems"])
        self.assertEqual((v["table"][0]["bit"]["before_the_first_write"], v["table"][0]["follows"], v["run"]["luts_that_follow"], v["writes"][0]["whole"]),
                         (1 - cell["bit_before"], False, 15, True), "a whole write, and the LUT does not follow: the bit did not read as due")
        v = judged(name, M.Run(name, "wignored@1"), kn=without)
        self.assertIn(f"write 0: the bit at the place reads {cell['bit_before']} after it; it was to be turned over to {1 - cell['bit_before']}", v["problems"])


if __name__ == "__main__":
    unittest.main()
