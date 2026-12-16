"""S5.5 on the host — docs/s5_plan.md, sections 6 and 16: the rule for the sites and the cells, the lists a run is given,
the three sets, the judge of the step, and the run script's part. The chain is in tests/test_s5_5_chain.py.

The device is the one S2.5 stored (tests/s5_5_made_up.py); how it takes a write is the twin's model."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s2_5_states as s25  # noqa: E402
import s4_1_states as st4  # noqa: E402
import s5_5_judge as J  # noqa: E402
import s5_5_made_up as M  # noqa: E402
import s5_5_states as st  # noqa: E402
from s4_1_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES  # noqa: E402
from s5_5_made_up import CENSUS, DATA, DESIGN, ENTRIES, FARBLK, FRAME, MAP, clean, judged, known, plan  # noqa: E402

REG = st9.registers(DESIGN)
ORDER = ["SLICE_X10Y7", "SLICE_X12Y44", "SLICE_X16Y80", "SLICE_X20Y81", "SLICE_X24Y18", "SLICE_X28Y55", "SLICE_X30Y92", "SLICE_X32Y29", "SLICE_X34Y66",
         "SLICE_X38Y3", "SLICE_X42Y40"]
SEU = 0x20


def has(v: dict, text: str) -> bool:
    return any(text in p for p in v["problems"])


def changed_map(change) -> dict:
    """S2.5's map with something changed: `change(entries)` in place."""
    m = {"entries": [dict(e) for e in MAP["entries"]]}
    change(m["entries"])
    return m


def tampered(k: int, change) -> dict:
    """The verdict on a clean run's words with something changed: `change(words, r)` changes them in place."""
    r, _ = clean(k)
    words = list(r.words)
    change(words, r)
    return judged(k, r, words=words)


class TheRule(unittest.TestCase):
    def test_the_sites_in_their_order(self):
        sites = st.sites_of(DESIGN)
        self.assertEqual([s["name"] for s in sites], ORDER)
        self.assertEqual([s["site"] for s in sites], [100, 101, 80, 102, 103, 104, 105, 106, 107, 108, 109])
        self.assertEqual([[c["name"] for c in plan(k)["cells"][::4]] for k in range(3)], [ORDER[:4], ORDER[4:8], ORDER[8:]], "X10 and X12 in the first run")

    def test_the_cells(self):
        """Held to the rule as section 16 has it, worked out here another way: from the cells of the map, not from the program."""
        cells = [c for k in range(3) for c in plan(k)["cells"]]
        self.assertEqual(len(cells), 44)
        words = s25.loaded(DESIGN)
        for n, c in enumerate(cells):
            i, k = divmod(n, 4)
            mine = [e for e in ENTRIES if e["site"] == c["site"] and e["memory"] == k]
            frames = sorted({e["address"] for e in mine})
            self.assertEqual((c["name"], c["memory"], c["address"], c["order"]), (ORDER[i], k, frames[i % 4], i))
            there = sorted(e["ram_address"] for e in mine if e["address"] == c["address"])
            self.assertEqual(len(there), 16)
            value = (i + i // 4 + k) % 2
            passed = []
            for a in there[i:] + there[:i]:
                if words[c["site"]][k] >> a & 1 == value:
                    break
                passed.append(a)
            self.assertEqual((c["ram_address"], c["loaded"], c["bit_before"]), (a, value, value ^ int(c["inverted"])), (ORDER[i], k))
        self.assertEqual(set(Counter((c["memory"], c["address"] % 4) for c in cells).values()), {2, 3}, "every memory in all four frames")
        both = Counter((c["memory"], c["address"] % 4, c["loaded"]) for c in cells)
        self.assertEqual((len(both), sum(c["loaded"] for c in cells)), (32, 22), "and each with both values")

    def test_the_numbers_of_a_run(self):
        got = [(p["writes"], len(p["entries"]), len(p["log"]), len(p["reads"]), p["records"], p["result_words"], p["hdr"]) for p in map(plan, range(3))]
        self.assertEqual(got, [(32, 24776, 24739, 74, 394, 238678, 49558), (32, 24776, 24739, 76, 400, 241558, 49558), (24, 15660, 15631, 54, 294, 172462, 31342)])
        for p in map(plan, range(3)):
            self.assertLessEqual(p["result_words"], st4.RESULT_MAX_WORDS)
            self.assertLessEqual(len(p["entries"]), st9.ACC_MAX)
            self.assertEqual(p["result_words"], p["hdr"] + 480 * p["records"])

    def test_the_frames_written_and_the_ones_after_them(self):
        got = [[(w["address"], w["next"], w["next_in_another_column"]) for w in plan(k)["write"]] for k in range(3)]
        self.assertEqual(got, [[(0x400D20, 0x400D21, False), (0x400DA1, 0x400DA2, False), (0x1222, 0x1223, False), (0x1323, 0x1380, True)],
                               [(0x4014A0, 0x4014A1, False), (0x1621, 0x1622, False), (0x16A2, 0x16A3, False), (0x4017A3, 0x401800, True)],
                               [(0x1820, 0x1821, False), (0x4019A1, 0x4019A2, False), (0x401AA2, 0x401AA3, False)]])

    def test_what_is_refused(self):
        def moved(text, *change):
            with self.assertRaisesRegex(ValueError, text):
                st.plan(0, DESIGN, CENSUS, changed_map(*change))
        moved("the stored map has 28159 cells; the design has 28160", lambda es: es.pop())
        moved("a cell or a place twice", lambda es: es.append(dict(es[0])))
        moved("a cell or a place twice", lambda es: es[1].update(address=es[0]["address"]))
        moved("a cell or a place twice", lambda es: es.append(dict(es[0], address=es[0]["address"].rsplit("/", 2)[0] + "/50/31")))
        moved("is of no cell of the design", lambda es: es[5].update(cell=es[5]["cell"] + 1))
        moved("is of no cell of the design", lambda es: es[5].update(site=110))
        moved("is of no cell of the design", lambda es: es[5].update(site=True))
        moved("is of no cell of the design", lambda es: es[5].update(inverted=None))
        moved("at no place of a frame", lambda es: es[5].update(address=es[5]["address"].rsplit("/", 2)[0] + "/101/3"))
        moved("at no place of a frame", lambda es: es[5].update(address=es[5]["address"].rsplit("/", 2)[0] + "/3/32"))
        x10 = next(i for i, e in enumerate(MAP["entries"]) if e["site"] == 100)
        moved("in 5 frames, not four", lambda es: es[x10].update(address="0x00400d1f/90/1"))
        with self.assertRaisesRegex(ValueError, "S5.5 has no run 3"):
            st.plan(3, DESIGN, CENSUS, MAP)
        for k in (-1, True, "0", 3):
            self.assertRaises(ValueError, st.set_name, k)

    def test_a_design_of_another_kind_is_refused(self):
        d = copy.deepcopy(DESIGN)
        d["ram"]["sites"][80]["name"] = "SLICE_X16Y200"
        with self.assertRaisesRegex(ValueError, "several sites in column 16, and SLICE_X16Y80 is not one of them"):
            st.sites_of(d)
        d["ram"]["sites"][80]["name"] = "RAMB18_X0Y0"
        with self.assertRaisesRegex(ValueError, "a site named 'RAMB18_X0Y0'"):
            st.sites_of(d)
        d = copy.deepcopy(DESIGN)
        d["ram"]["sites"][100]["init"][0] = "0xffffffffffffffff"
        with self.assertRaisesRegex(ValueError, "memory 0 of SLICE_X10Y7 has no cell loaded with 0 in the frame 0x00400d20"):
            st.cells_of(d, ENTRIES)
        d = copy.deepcopy(DESIGN)
        d["ram"]["sites"][107]["name"], d["ram"]["sites"][108]["name"], d["ram"]["sites"][109]["name"] = "SLICE_X16Y101", "SLICE_X16Y102", "SLICE_X16Y103"
        with self.assertRaisesRegex(ValueError, "8 sites are not 3 runs of 4"):
            st.plan(0, d, CENSUS, MAP)

    def test_the_order_of_the_map_s_entries_is_nothing(self):
        other = st.plan(1, DESIGN, CENSUS, changed_map(lambda es: es.reverse()))
        self.assertEqual((other["acc"], other["wblk"], other["reads"]), (plan(1)["acc"], plan(1)["wblk"], plan(1)["reads"]))


class TheLists(unittest.TestCase):
    def test_the_writes_in_their_order(self):
        for k in range(3):
            p = plan(k)
            sites = len(p["cells"]) // 4
            want = [(4 * s + m, back) for s in range(sites) for m in range(3) for back in (False, True)]
            want += [(4 * s + 3, False) for s in range(sites)] + [(4 * s + 3, True) for s in range(sites)]
            self.assertEqual(p["schedule"], want)
            self.assertEqual(p["write_list"], [(p["cells"][n]["address"], p["cells"][n]["word"] << 8 | p["cells"][n]["bit"]) for n, _ in want])
            self.assertEqual([s["turned_over"] for s in p["states"]], [[], [4 * s + 3 for s in range(sites)], []])
            self.assertEqual([s["writes"] for s in p["states"]], [0, 7 * sites, sites])

    def test_the_list_of_accesses(self):
        """Walked here: what is written, what each reading is held to, and where the marks stand."""
        for k in (0, 2):
            p = plan(k)
            loaded = s25.loaded(DESIGN)
            hold = [list(w) for w in loaded]
            sites = [c["site"] for c in p["cells"][::4]]
            site = address = None
            marks, since, writes = [], Counter(), 0
            blocks = []
            for kind, addr, value in p["entries"]:
                if kind == A_MARK:
                    marks.append(value); blocks.append(since); since = Counter()
                    if value & 0xFF == st4.MARK_WRITE:
                        self.assertEqual(value >> 8, writes)
                        c = p["cells"][p["schedule"][writes][0]]
                        hold[c["site"]][c["memory"]] ^= 1 << c["ram_address"]
                        writes += 1
                    continue
                name = next(n for n, a in REG.items() if a == addr)
                since[name, kind] += 1
                if kind == A_WRITE:
                    self.assertIn(name, ("SITE", "RAM_ADDR"), "user logic writes no cell")
                    site, address = (value, address) if name == "SITE" else (site, value)
                    self.assertLess(value, 110 if name == "SITE" else 64, "never every site at once")
                elif name == "RAM_DATA":
                    self.assertEqual((kind, value), (A_EXPECT, sum((hold[site][m] >> address & 1) << m for m in range(4))))
                elif name == "CHECK":
                    ones = [sum(w[m] >> address & 1 for w in hold) for m in range(4)]
                    self.assertEqual((kind, value), (A_EXPECT, sum((ones[m] > 0) << m | (ones[m] == 110) << (4 + m) | (ones[m] & 1) << (8 + m) for m in range(4))))
                elif name in ("SITE", "WRITES"):
                    self.assertEqual((kind, value), (A_EXPECT, site if name == "SITE" else 0))
                else:
                    self.assertEqual((name, kind), ("COUNT", A_READ))
            blocks.append(since)
            self.assertEqual(hold, loaded, "every cell is turned back")
            n = len(sites)
            one = Counter({("SITE", A_WRITE): n, ("SITE", A_EXPECT): n, ("RAM_ADDR", A_WRITE): 64 * n + 64, ("RAM_DATA", A_EXPECT): 64 * n, ("CHECK", A_EXPECT): 64,
                           ("WRITES", A_EXPECT): 1, ("COUNT", A_READ): 2})
            turn = [0] * (7 * n)
            self.assertEqual([m & 0xFF for m in marks], [MARK_FRAMES, MARK_END] + [st4.MARK_WRITE] * len(turn) + [MARK_FRAMES, MARK_END] + [st4.MARK_WRITE] * n + [MARK_FRAMES, MARK_END])
            self.assertEqual(blocks, [one] * (len(marks)) + [Counter()], "a full set of readings before every mark, and none after the last")
            self.assertEqual(p["may_write"], 1 << 0x04 | 1 << 0x0C)

    def test_the_block_names_those_bits_and_no_other(self):
        for k in range(3):
            p, b = plan(k), plan(k)["wblk"]
            n_fars, n_places, n_entries = b[1], b[6], b[31]
            self.assertEqual((b[2:2 + n_fars], n_places, n_entries), ([w["address"] for w in p["write"]], 2 * n_fars, p["writes"]))
            allowed = {(b[7 + 3 * i], b[8 + 3 * i], bit) for i in range(n_places) for bit in range(32) if b[9 + 3 * i] >> bit & 1}
            self.assertEqual(allowed, {(c["address"], c["word"], c["bit"]) for c in p["cells"]})

    def test_the_list_of_reads(self):
        lay = s2_2_shares.layout(CENSUS)
        with_cells = {e["address"] for e in ENTRIES}
        for k in range(3):
            p = plan(k)
            fars = [far + j for far, n in p["reads"] for j in range(n)]
            self.assertEqual(len(fars), len(set(fars)))
            self.assertLessEqual(with_cells, set(fars), "all the frames with a cell of the design, in every state")
            for w in p["write"]:
                for at in (w["address"], w["next"]):
                    column = next(c for c in s2_2_shares.columns(lay) if at in c)
                    self.assertLessEqual(set(column), set(fars))
            self.assertEqual(s2_2_shares.list_problems(lay, p["reads"]), [])
        self.assertEqual([sum(n for _, n in plan(k)["reads"]) for k in range(3)], [222, 228, 162], "24 reads of threes with cells; the rest of a column written, 30 frames; a column after, 30 and 36")
        with self.assertRaisesRegex(ValueError, "is no address of block type 0"):
            st.reads(CENSUS, ENTRIES, [0x7FFFFF], [])

    def test_the_command_prints_the_runs(self):
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_5_states.py")], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        lines = done.stdout.splitlines()
        self.assertEqual((len(lines), sum(1 for x in lines if "in another column" in x)), (14, 2))
        self.assertTrue(lines[0].startswith("s5_5r0: 16 cells, 32 writes, 24776 entries (24739 accesses), 74 reads a state, may write 0x00001010, 394 records, result 238678 words"))
        self.assertIn("SLICE_X10Y7 memory 0 address 24 (loaded with 0) at 15/27", lines[1])


class TheSets(unittest.TestCase):
    def test_each_set_is_the_plan_of_its_run(self):
        for k in range(3):
            exp, p = M.the_set(k), plan(k)
            par = [int(w, 16) for w in exp["params"]]
            self.assertEqual(par[:20], [0x31504D53, 1, 10, 0, 0x401BA9, 0xB99, 0, 3, 0, 0x200000, 0, 0, 0, 0, 0, 0x200, len(p["reads"]), 0, len(p["entries"]), 0x1010])
            self.assertEqual(par[20:], [p["writes"], 0x03722093, 0x501, 0, 0x40000000, 0x4000001F, 0x53324231, 0, 0xF, 0, 0x400800, 0x3F])
            self.assertEqual(([int(w, 16) for w in exp["list"]], [int(w, 16) for w in exp["acc"]], [int(w, 16) for w in exp["wblk"]]),
                             (s2_2_shares.list_words(p["reads"]), p["acc"], p["wblk"]))
            self.assertEqual((exp["records"], exp["result_words"], exp["pl_design"]["card_name"]), (p["records"], p["result_words"], "s2b.bit"))
            self.assertEqual(exp["cor1"]["word"], "00000000")
            layout = s1a_run.STAGES[st.set_name(k)]["judge"]
            self.assertEqual((layout.RUN, layout.LOG_ACCESSES, layout.HDR), (k, len(p["log"]), p["hdr"]))
            self.assertGreaterEqual(layout.MAX_RECORDS, p["records"])
        self.assertEqual(sorted(J.SETS), ["s5_5r0", "s5_5r1", "s5_5r2"])

    def test_what_the_judge_is_given(self):
        kn = known()
        self.assertEqual((kn["name"], kn["cor1_in_s4_0"], kn["registers_under_s2a"]["CTL0"], len(kn["ram_map"]["entries"])), ("s2b", "0x00000000", "0x00000501", 28160))
        self.assertEqual(len(kn["as_loaded_in_s2_5"]["frames"]), 3864)

    def test_the_dry_run(self):
        M.the_set(0)
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s5_5r0", "--dry-run"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("stage s5_5r0, the word for COR1 00000000", done.stdout)
        self.assertIn("s2b.bit", done.stdout)
        self.assertIn("send the write block (32 write(s), 384 bytes)", done.stdout)


def result(reads, states: int = 1) -> list[int]:
    """A made-up stored result: `reads` a list of (state, address, frames, bit 5 shown)."""
    words = [0] * 64
    words[3], words[7] = len(reads), 64
    for state, far, frames, shown in reads:
        r = [0] * 480
        r[0], r[12], r[14] = far, state, len(frames)
        r[FARBLK + 7] = 0x50023004 | (SEU if shown else 0)
        for j, f in enumerate(frames):
            r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)] = f
        words += r
    return words


def fr(*bits) -> list[int]:
    f = [0] * FRAME
    for w, b in bits:
        f[w] |= 1 << b
    return f


EVEN, EVEN2, ODD, NONE = fr((1, 1), (2, 2)), fr((1, 1), (3, 3)), fr((5, 5)), fr()


class AsLoaded(unittest.TestCase):
    """The stored frames, and what can be said of bit 5 from them."""

    def test_the_stored_runs(self):
        got = J.stored_as_loaded(J.LOADED_IN)
        self.assertEqual((len(got["frames"]), len(got["from"]), sum(got["reads"].values())), (3864, 8, 24))
        self.assertEqual(Counter(got["raises"].values()), {False: 3816, True: 28, None: 20})
        cells = {e["address"] for e in ENTRIES}
        self.assertEqual({far for far, says in got["raises"].items() if says is not False}, cells, "every frame without a cell was quiet, and no frame with one is known so")
        words = s25.loaded(DESIGN)
        for e in ENTRIES:                                  # S2.5's map, once more from its raw words
            self.assertEqual(got["frames"][e["address"]][e["word"]] >> e["bit"] & 1, words[e["site"]][e["memory"]] >> e["ram_address"] & 1 ^ int(e["inverted"]))

    def test_what_is_made_of_a_result(self):
        got = J.as_loaded([("a", result([(0, 0x10, [NONE, NONE, EVEN], True), (0, 0x13, [EVEN, EVEN2], True), (0, 0x15, [ODD, EVEN], True), (0, 0x17, [NONE], False),
                                         (1, 0x10, [NONE, NONE, NONE], False), (1, 0x13, [NONE, EVEN2], True)]))])
        self.assertEqual(got["raises"], {0x10: False, 0x11: False, 0x12: True, 0x13: None, 0x14: None, 0x15: True, 0x16: None, 0x17: False})
        self.assertEqual(got["reads"], {(0x10, 0x11, 0x12): True, (0x13, 0x14): True, (0x15, 0x16): True, (0x17,): False})
        self.assertEqual((got["frames"][0x12], got["from"]), (tuple(EVEN), ["a"]))

    def test_what_is_refused(self):
        for reads, text in (([(0, 0x10, [NONE], False), (0, 0x10, [NONE], False)], "two stored reads have 0x00000010"),
                            ([(0, 0x10, [ODD], False)], "an odd number of ones did not raise bit 5"),
                            ([(0, 0x10, [NONE, NONE], True), (1, 0x10, [NONE, NONE], False)], "the bit is no function of what is read"),
                            ([(1, 0x10, [NONE], False)], "no stored read of a frame")):
            with self.assertRaisesRegex(ValueError, text):
                J.as_loaded([("a", result(reads))])
        with self.assertRaisesRegex(ValueError, "has no header"):
            J.as_loaded([("a", [0] * 7)])
        skipped = result([(0, 0x10, [NONE], False), (0, 0x11, [NONE], False), (0, 0x12, [NONE], False), (0, 0x13, [NONE], False)])
        for i, (word, value) in enumerate(((1, 1), (2, 0x21), (15, 0x201))):      # a reference read, a read that failed, a register's
            skipped[64 + 480 * i + word] = value
        self.assertEqual(list(J.as_loaded([("a", skipped)])["frames"]), [0x13])

    def test_a_stored_run_that_does_not_stand(self):
        import scratch_dirs
        import shutil
        root = Path(scratch_dirs.mkdtemp(prefix="smloaded_"))
        shutil.copytree(J.LOADED_IN / "run07", root / "run07")
        self.assertEqual(len(J.stored_as_loaded(root)["from"]), 1)
        for name, change in (("run.json", lambda b: b.replace(b'"verdict": "PASS"', b'"verdict": "FAIL"')), ("run.json", lambda b: b.replace(b"s2_5f", b"s2_5c")),
                             ("result.bin", lambda b: b[:-1] + bytes([b[-1] ^ 1]))):
            other = Path(scratch_dirs.mkdtemp(prefix="smloaded_"))
            shutil.copytree(J.LOADED_IN / "run07", other / "run07")
            f = other / "run07" / name
            f.write_bytes(change(f.read_bytes()))
            with self.assertRaisesRegex(ValueError, "no passing run of S2.5's part 1, or its result is not the board's"):
                J.stored_as_loaded(other)

    def test_what_is_said_of_a_read(self):
        loaded = {"frames": {1: NONE, 2: EVEN, 3: ODD, 4: EVEN2, 5: NONE}, "raises": {1: False, 2: None, 3: True, 4: True, 5: False}, "reads": {(2, 9): True, (1, 2): False}}
        says = lambda here, *over: J.says_of_bit_5(loaded, here, set(over))  # noqa: E731
        self.assertEqual([says((1, 5)), says((1, 3)), says((2, 5)), says((2, 3)), says((2, 9)), says((1, 2))], [False, True, None, True, True, False])
        self.assertIs(says((1, 5), (1, 4, 4)), True, "one bit other than a quiet frame")
        self.assertIs(says((5,), (5, 4, 4), (5, 4, 5)), None, "two bits other: nothing is known")
        self.assertIs(says((2,), (2, 4, 4)), True, "an even number of ones is odd with one more")
        self.assertIs(says((3,), (3, 4, 4)), None, "and an odd number even")
        self.assertIs(says((1, 2), (2, 4, 4)), True, "the stored read is asked only where nothing is turned over in it")
        self.assertIs(says((1, 5), (2, 4, 4)), False, "a bit turned over in a frame that is not read")
        self.assertIs(says((1, 7)), None, "a frame that was not read")


class OnTheTwin(unittest.TestCase):
    """Whole runs, each on the twin with the device as S2.5 stored it."""

    def test_the_three_runs_pass_with_every_cell_following(self):
        for k, shown, said, nothing in ((0, 168, 154, 14), (1, 168, 144, 24), (2, 144, 119, 25)):
            r, v = clean(k)
            self.assertEqual((v["verdict"], v["problems"], r.violations), ("PASS", [], []))
            p, run, b = plan(k), v["run"], v["bit_5"]
            self.assertEqual((run["went_through"], run["cells"], run["cells_that_follow"], run["sites"]), (True, len(p["cells"]), len(p["cells"]), [c["name"] for c in p["cells"][::4]]))
            self.assertEqual(r.written, [far for far, _ in p["write_list"]])
            self.assertEqual([len(b[x]) for x in ("shown_after_records", "said_to_show_after_records", "nothing_said_of_records", "shown_where_nothing_was_said",
                                                  "shown_where_it_was_said_not_to", "not_shown_where_it_was_said")], [shown, said, nothing, nothing, 0, 0])
            self.assertTrue(b["as_said"] and run["bit_5_as_said"])
            self.assertEqual((v["pl"]["bits_turned_over_by_writes"], v["pl"]["id"], v["frames"]["states_read"], v["frames"]["frames_of_the_writes_readings_held"]),
                             (p["writes"], "0x53324231", 3, 6 * p["writes"]))
            self.assertEqual([x["reads_turned_over"] for x in v["frames"]["turned_over"]], [True] * (len(p["cells"]) // 4), "the last cell of each site, while the frames were read")

    def test_the_table(self):
        p, (_, v) = plan(0), clean(0)
        for n, (row, c) in enumerate(zip(v["table"], p["cells"])):
            self.assertEqual((row["site"], row["memory"], row["ram_address"], row["address"], row["loaded_with"], row["follows"]),
                             (c["name"], c["memory"], c["ram_address"], f"{c['address']:#010x}/{c['word']}/{c['bit']}", c["loaded"], True))
            self.assertEqual(row["writes"], [p["schedule"].index((n, False)), p["schedule"].index((n, True))])
            b = c["bit_before"]
            self.assertEqual(list(row["bit"].values()), [b, 1 - b, 1 - b, b])
            read = row["the_design_read"]
            self.assertEqual([read[x]["value"] for x in ("before", "between", "after")], [c["loaded"], 1 - c["loaded"], c["loaded"]])
            self.assertEqual(sum(read[x]["readings"] for x in read), 38, "every reading of the run counts")
        first = v["writes"][0]
        self.assertEqual((first["cell"], first["turns_it"], first["bit_at_the_place_before"], first["bit_at_the_place_after"]), (0, "over", 0, 1))
        self.assertEqual([(w["cell"], w["turns_it"]) for w in v["writes"]], [(n, "back" if back else "over") for n, back in p["schedule"]])

    def test_what_a_write_may_do_instead(self):
        for k, fault, status, said in (
                (0, "wignored@1", 0xB42, "write 0: the bit at the place reads 0 after it; it was to be turned over to 1"),
                (0, "wdeaf@3", 0xA0A, "site 100 reads 0xb at address 12; by what it loads and the writes before, it holds 0x9 — after 3 write(s) of a bit"),
                (0, "wram@4", 0xA0A, "over all sites the design says 0x60f at address 9; by what it loads and the writes before, it is 0x20f"),
                (0, "wother@2", 0xB42, "write 1: reading C (record 88) has 0x00400d20 other than it must be in 1 bit(s), word 3 bit 16"),
                (0, "wnext@2", 0xB42, "write 1: reading C (record 88) has 0x00400d21 other than it must be in 1 bit(s), word 3 bit 16"),
                (0, "wfar@2", 1, "state 1: the frame 0x00400d22 differs in 1 bit(s) from what S2.5 read with the design as loaded"),
                (0, "wstray@1", 1, "state 1: the frame 0x00400d1f differs in 39 bit(s)"),
                (0, "wcount@3", 0xA0A, "the design counted 1 write(s) by user logic; the step makes none"),
                (0, "wstat@2", 0xB43, "STAT after the write was not STAT before the first state"),
                (0, "winit@2", 1, "an edge of INIT is recorded in INT_STS"),
                (0, "wreset@3", 1, "the design began again, or its clock is not the one it had — after 3 write(s) of a bit"),
                (0, "wctl0@2", 1, "CTL0 reads 0x00000511; it read 0x00000501 before"),
                (0, "plid", 0xA02, "the run did not complete: status 0xa02 (the identification register)")):
            v = judged(k, r := M.Run(k, fault))
            self.assertEqual((v["verdict"], r.words[2]), ("FAIL", status), fault)
            self.assertTrue(has(v, said), (fault, v["problems"][:4]))
            if status != 1:
                self.assertLess(v["run"]["cells_that_follow"], 16)
                self.assertFalse(v["run"]["went_through"])
        self.assertEqual(judged(0, M.Run(0, "wpad@1"))["verdict"], "PASS", "a second frame that is written as it was read shows nowhere")

    def test_a_cell_that_does_not_follow_is_not_said_to(self):
        v = judged(0, M.Run(0, "wdeaf@25"))
        self.assertEqual([row["follows"] for row in v["table"]], [n % 4 != 3 for n in range(16)], "the twelve before it followed, the last of each site never came back")
        self.assertEqual(v["table"][3]["the_design_read"]["between"]["value"], 1, "the cell as loaded, though the bit reads turned over")
        self.assertEqual(v["table"][3]["bit"]["after_the_first_write"], 0)

    def test_a_design_that_does_not_hold_before_any_write(self):
        v = judged(0, r := M.Run(0, "bdisturb@30"))
        self.assertEqual((r.words[2], r.written), (0xA0B, []))
        self.assertTrue(has(v, "state 0: the frame 0x00401221 differs in 1 bit(s)"), v["problems"])

    def test_readback_crc_enabled_and_nothing_is_written(self):
        v = judged(0, r := M.Run(0, env={"SM_CREG": "cor1:100"}))
        self.assertEqual((v["verdict"], r.words[2], r.written), ("FAIL", 0xB44, []))
        self.assertTrue(has(v, "RBCRC_EN IS SET in COR1") and has(v, "COR1 reads 0x00000100; it read 0x00000000 before"))

    def test_bit_5_other_than_said(self):
        v = judged(2, M.Run(2, bit5=False))
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"], len(v["bit_5"]["not_shown_where_it_was_said"]), v["bit_5"]["shown_where_it_was_said_not_to"]), ("PASS", False, 119, []))
        v = judged(0, M.Run(0, "wbit5@5"))
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"], len(v["bit_5"]["shown_where_it_was_said_not_to"])), ("PASS", False, 1), "after the transfer of a write it is said of none")

    def test_bit_5_is_said_of_each_reading_from_the_frames_it_gave(self):
        """A reading of a write whose frames have an odd number of ones is said to show the bit; A and B by the frame before
        the write, C by the one after."""
        odd = lambda f: sum(bin(w).count("1") for w in f) & 1                                       # noqa: E731
        before_only = after_only = 0
        for k in range(3):
            r, v = clean(k)
            shows = set(v["bit_5"]["said_to_show_after_records"])
            for w in v["writes"]:
                is_odd = {i: any(odd(r.words[r.at(i, DATA + FRAME * (j + 1)):][:FRAME]) for j in range(2)) for i in w["records"][:2] + w["records"][3:4]}
                self.assertLessEqual({i for i, x in is_odd.items() if x}, shows)
                said = [i in shows for i in is_odd]
                before_only, after_only = before_only + (said == [True, True, False]), after_only + (said == [False, False, True])
        self.assertTrue(before_only and after_only, "there are writes after which it is said of C alone, and of A and B alone")

    def test_the_registers_beside_those_under_s2a(self):
        _, v = clean(0)
        self.assertEqual(v["registers_held_to"], {"IDCODE": "0x13722093", "CTL0": "0x00000501", "COR1": "0x00000000"})
        self.assertEqual({n: x["alike"] for n, x in v["registers_beside_s2a"].items()}, {"STAT": False, "COR0": False}, "other under the twin, and no problem of the run")


class Tampered(unittest.TestCase):
    """A clean run's words with one thing changed."""

    def test_a_frame_of_a_state(self):
        p = plan(2)
        n_read = next(i for i, (far, n) in enumerate(p["reads"]) if far == 0x1821)
        first = 1 + 5
        v = tampered(2, lambda w, r: w.__setitem__(r.at(first + n_read, DATA + FRAME + 7), w[r.at(first + n_read, DATA + FRAME + 7)] ^ 8))
        self.assertTrue(has(v, "state 0: the frame 0x00001821 differs in 1 bit(s) from what S2.5 read"), v["problems"][:3])
        self.assertEqual(v["frames"]["other_than_they_must_be"], [{"state": 0, "frame": "0x00001821", "bits": 1, "listed": [{"word": 7, "bit": 3}]}])

    def test_the_bit_turned_over_reads_as_loaded_in_the_state(self):
        p, (r0, v0) = plan(2), clean(2)
        c = p["cells"][3]
        i = next(x["index"] for x in v0["records"] if x["state"] == 1 and x.get("op") is not None and not isinstance(x["op"], str) and x["far"] == "0x0000181e")
        at = r0.at(i, DATA + FRAME * 3 + c["word"])
        self.assertEqual(r0.words[at] >> c["bit"] & 1, 1 - c["bit_before"], "the record and the word are the ones meant")
        v = tampered(2, lambda w, r: w.__setitem__(at, w[at] ^ 1 << c["bit"]))
        self.assertTrue(has(v, f"state 1: the bit turned over (0x00001820, word {c['word']}, bit {c['bit']}) reads as it was loaded"), v["problems"])
        self.assertIn(False, [x["reads_turned_over"] for x in v["frames"]["turned_over"]])

    def test_readings_of_a_write(self):
        _, v0 = clean(2)
        a, b, _, c, _ = v0["writes"][4]["records"]
        def flip(*at):
            return lambda w, r: [w.__setitem__(r.at(i, DATA + FRAME * (j + 1) + word), w[r.at(i, DATA + FRAME * (j + 1) + word)] ^ 1 << bit) for i, j, word, bit in at]
        v = tampered(2, flip((a, 0, 50, 1), (b, 0, 50, 1)))
        self.assertTrue(has(v, f"write 4: reading A (record {a}) has 0x00001820 other than it must be in 1 bit(s), word 50 bit 1") and has(v, f"reading B (record {b})"), v["problems"])
        v = tampered(2, flip((c, 1, 50, 1)))
        self.assertTrue(has(v, f"write 4: reading C (record {c}) has 0x00001821 other than it must be in 1 bit(s), word 50 bit 1"), v["problems"])
        cell = plan(2)["cells"][plan(2)["schedule"][4][0]]
        v = tampered(2, flip((b, 0, cell["word"], cell["bit"])))
        self.assertTrue(has(v, "write 4: the bit at the place reads"), v["problems"])
        self.assertFalse(v["table"][plan(2)["schedule"][4][0]]["follows"])

    def test_each_thing_a_cell_must_do_to_follow(self):
        """Each taken away by itself, the others left standing: the row of that cell, and of no other, does not follow."""
        p, (r0, v0) = plan(2), clean(2)
        n = p["schedule"][4][0]
        cell, (a, b, sent, c, _) = p["cells"][n], v0["writes"][4]["records"]
        place = DATA + FRAME + cell["word"]

        def flip(*at):
            return lambda w, r: [w.__setitem__(i, w[i] ^ bit) for i, bit in at]
        others = [k != n for k in range(len(p["cells"]))]
        sync = r0.words.index(0xAA995566, r0.at(sent, 0))                                             # in the stream that was sent; its data begins 15 words on
        self.assertEqual(r0.words[sync + 15 + 50], r0.words[r0.at(c, DATA + FRAME + 50)])
        v = tampered(2, flip((sync + 15 + cell["word"], 1 << cell["bit"]), *((r0.at(i, place), 1 << cell["bit"]) for i in (a, b, c))))   # a whole write, of a bit that read otherwise
        self.assertTrue(v["writes"][4]["whole"])
        self.assertEqual([v["table"][n]["bit"][x] for x in ("before_the_first_write", "after_the_first_write")], [1 - cell["bit_before"], cell["bit_before"]])
        self.assertEqual([row["follows"] for row in v["table"]], others)

        v = tampered(2, flip((r0.at(v0["writes"][5]["records"][4], FARBLK + 4), 1)))                  # STAT after the write back reads otherwise: the write is not whole
        self.assertNotIn("whole", v["writes"][5])
        self.assertEqual((v["table"][n]["bit"], v["table"][n]["the_design_read"]), (v0["table"][n]["bit"], v0["table"][n]["the_design_read"]))
        self.assertFalse(v["table"][n]["follows"])

        at, site, address, second, reads = 1, None, None, False, []   # the readings of the cell after its second write; access 0 is the identification
        for kind, addr, value in p["entries"]:
            if kind == A_MARK:
                second = second or value == 5 << 8 | st4.MARK_WRITE
                continue
            site, address = (value if (kind, addr) == (A_WRITE, REG["SITE"]) else site), (value if (kind, addr) == (A_WRITE, REG["RAM_ADDR"]) else address)
            if second and addr == REG["RAM_DATA"] and (site, address) == (cell["site"], cell["ram_address"]):
                reads.append(at)
            at += 1
        self.assertEqual(v0["table"][n]["the_design_read"]["after"]["readings"], len(reads))
        v = tampered(2, flip((81 + 2 * reads[1], 1 << cell["memory"])))                               # both writes whole, the bit as it must be, one reading of many otherwise
        self.assertTrue(v["writes"][4]["whole"] and v["writes"][5]["whole"])
        self.assertEqual((v["table"][n]["bit"], v["table"][n]["the_design_read"]["after"]), (v0["table"][n]["bit"], {"readings": len(reads), "value": None}))
        self.assertEqual([row["follows"] for row in v["table"][:n + 1]], [True] * n + [False])

    def test_the_log(self):
        r, _ = clean(2)
        log = [(r.words[80 + 2 * i], r.words[81 + 2 * i]) for i in range(len(plan(2)["log"]))]
        def first(reg, nth=0):
            return [i for i, (w, _) in enumerate(log) if w & ~3 == REG[reg] and not w & 1][nth]
        for reg, nth, said in (("RAM_DATA", 9, "site 107 reads"), ("CHECK", 3, "over all sites the design says"), ("WRITES", 1, "the design counted 1 write(s) by user logic"),
                               ("SITE", 0, "the site register reads 0x6a; 107 was written")):
            at = first(reg, nth)
            v = tampered(2, lambda w, r, at=at: w.__setitem__(81 + 2 * at, w[81 + 2 * at] ^ 1))
            self.assertTrue(has(v, f"PL access {at}: {said}"), (reg, v["problems"][:3]))
        at = first("COUNT", 1)
        v = tampered(2, lambda w, r: w.__setitem__(81 + 2 * at, w[81 + 2 * at - 2]))
        self.assertTrue(has(v, "twice running: the design's clock did not go on"))
        self.assertEqual(v["pl"]["counter_stood"], 1)

    def test_an_edge_of_init_before_the_run(self):
        v = tampered(2, lambda w, r: w.__setitem__(10, w[10] | 1))
        self.assertTrue(has(v, "already records an edge of INIT"))

    def test_bit_5_not_cleared_as_it_is_to_be(self):
        _, v0 = clean(2)
        i = v0["bit_5"]["shown_after_records"][0]
        v = tampered(2, lambda w, r: w.__setitem__(r.at(i, 10), w[r.at(i, 10)] | SEU))
        self.assertEqual((v["bit_5"]["still_set_after_clearing"], v["bit_5"]["as_said"]), ([i], False))


class NotTheStepsOwn(unittest.TestCase):
    def test_the_run_of_another_number(self):
        r, _ = clean(0)
        v = J.judge_run(r.words, known(), s1a_run.planned_words(r.exp), 1)
        for said in ("the list of reads is not the one the step has for this run", "the list of accesses is not the one", "the write block is not the one", "the step has no such write there"):
            self.assertTrue(has(v, said), said)
        self.assertEqual(v["run"]["cells_that_follow"], 0)

    def test_a_block_that_allows_more(self):
        exp = copy.deepcopy(M.the_set(2))
        exp["wblk"][9] = f"{int(exp['wblk'][9], 16) | 1:08x}"
        v = judged(2, M.Run(2, exp=exp))
        self.assertEqual(v["problems"], ["the write block is not the one the step has for this run: its addresses, the bits of its cells and no other, the writes in the step's order"])

    def test_a_run_that_may_write_the_ram(self):
        exp = copy.deepcopy(M.the_set(2))
        exp["params"][19] = f"{0x1010 | 1 << 0x10:08x}"
        v = judged(2, M.Run(2, exp=exp))
        self.assertTrue(has(v, "the run's word of what it may write is 0x00011010; the step writes 0x00001010"), v["problems"])

    def test_words_for_the_registers_that_were_not_read(self):
        r, _ = clean(2)
        for over, said in (({"cor1_in_s4_0": "0x00000002"}, "the COR1 word the run was given is 00000000; what was read before is 0x00000002"),
                           ({"registers_under_s2a": dict(known()["registers_under_s2a"], CTL0="0x00000500")}, "CTL0 reads 0x00000501; it read 0x00000500 before"),
                           ({"registers_under_s2a": dict(known()["registers_under_s2a"], IDCODE="0x13722092")}, "the IDCODE word the run was given is 03722093"),
                           ({"registers_under_s2a": None}, "what the registers read in S3.0 and S4.0 was not given"),
                           ({"cor1_in_s4_0": None}, "what the registers read in S3.0 and S4.0 was not given")):
            v = judged(2, r, kn=dict(known(), **over))
            self.assertTrue(v["verdict"] == "FAIL" and has(v, said), (over, v["problems"]))

    def test_what_is_not_given(self):
        r, _ = clean(2)
        for name, said in (("ram_map", "the design's record, the census, or S2.5's map was not given"), ("as_loaded_in_s2_5", "the frames S2.5 read with the design as loaded were not given")):
            v = judged(2, r, kn={k: x for k, x in known().items() if k != name})
            self.assertEqual((v["verdict"], has(v, said)), ("FAIL", True), name)
            self.assertFalse(v["bit_5"]["as_said"])
        v = judged(2, r, kn=dict(known(), ram_map={"entries": MAP["entries"][1:]}))
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError: the stored map has 28159 cells"))
        self.assertEqual(J.judge_run(r.words, None, s1a_run.planned_words(r.exp), 2)["verdict"], "FAIL")

    def test_a_map_that_has_two_cells_in_each_other_s_places(self):
        """The bit of cell 0 and that of another cell of its memory, exchanged in the map: the plan is another one, and where the
        judge is given both, the design reads another cell turned over than the map has."""
        c = plan(2)["cells"][0]
        def swap(es):
            a = next(e for e in es if e["site"] == c["site"] and e["memory"] == 0 and e["ram_address"] == c["ram_address"])
            b = next(e for e in es if e["site"] == c["site"] and e["memory"] == 1 and e["address"].startswith(a["address"][:10]))
            a["address"], b["address"] = b["address"], a["address"]
        v = judged(2, clean(2)[0], kn=dict(known(), ram_map=changed_map(swap)))
        self.assertTrue(has(v, "the write block is not the one"))
        self.assertFalse(v["table"][0]["follows"])


class TheCommand(unittest.TestCase):
    def test_it_judges_a_stored_result(self):
        import scratch_dirs
        import struct
        r, v = clean(2)
        f = Path(scratch_dirs.mkdtemp(prefix="smcmd55_")) / "result.bin"
        f.write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
        run = lambda *a: subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_5_judge.py"), *a], capture_output=True, text=True)  # noqa: E731
        done = run(str(f), "2")
        self.assertEqual((done.returncode, json.loads(done.stdout)), (0, json.loads(json.dumps(v))))
        self.assertEqual(run(str(f), "1").returncode, 1)
        self.assertEqual([run(str(f), "3").returncode, run(str(f)).returncode, run(str(f) + "x", "2").returncode], [2, 2, 2])
        f.write_bytes(b"abc")
        self.assertIn("not a whole number of words", run(str(f), "2").stdout)


if __name__ == "__main__":
    unittest.main()
