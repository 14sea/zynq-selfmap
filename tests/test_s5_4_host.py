"""S5.4 on the host — docs/s5_plan.md, sections 5, 18 and 19: the rule for the cells, the lists a run is given, the fourteen
sets, the judge of the step, and the run script's part. The chain is in tests/test_s5_4_chain.py.

The device is the one S5.3 stored under the member w16 (tests/s5_4_made_up.py); how it takes a write is the twin's model."""
from __future__ import annotations

import copy
import json
import struct
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import check_word  # noqa: E402
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st1  # noqa: E402
import s5_4_judge as J  # noqa: E402
import s5_4_made_up as M  # noqa: E402
import s5_4_states as st  # noqa: E402
import s5_states as s5  # noqa: E402
import scratch_dirs  # noqa: E402
from s4_1_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES  # noqa: E402
from s5_4_made_up import CENSUS, DATA, DESIGN, ENTRIES, FARBLK, FRAME, TABLE, WORDS, clean, judged, known, plan  # noqa: E402

REG = st9.registers(DESIGN)
RUNS = 14
SEU = 0x20


def has(v: dict, text: str) -> bool:
    return any(text in p for p in v["problems"])


def changed_table(change) -> dict:
    """S5.2's table with something changed: `change(luts)` in place."""
    t = {"luts": [dict(lut, places=[list(p) for p in lut["places"]], inverted=list(lut["inverted"])) for lut in TABLE["luts"]]}
    change(t["luts"])
    return t


def tampered(k: int, change) -> dict:
    """The verdict on a clean run's words with something changed: `change(words, r)` changes them in place."""
    r, _ = clean(k)
    words = list(r.words)
    change(words, r)
    return judged(k, r, words=words)


class TheRule(unittest.TestCase):
    def test_site_0_whole(self):
        cells = [c for k in range(8) for c in plan(k)["cells"]]
        self.assertEqual(sorted((c["lut"], c["lut_address"]) for c in cells), [(lut, a) for lut in range(4) for a in range(64)])
        for k in range(8):
            mine = plan(k)["cells"]
            self.assertEqual((len(mine), len({(c["address"], c["word"]) for c in mine}), {c["name"] for c in mine}), (32, 1, {"SLICE_X11Y7"}))
            self.assertEqual([c["cell"] for c in mine], sorted(c["cell"] for c in mine))
        at = [(plan(k)["cells"][0]["address"], plan(k)["cells"][0]["word"]) for k in range(8)]
        self.assertEqual(at, [(0x400D1A + k // 2, 14 + k % 2) for k in range(8)], "by address, the lower word first")

    def test_one_cell_of_each_lut_of_the_others(self):
        """Held to the rule as the program states it, worked out here another way: from the cells of the table."""
        cells = [c for k in range(8, RUNS) for c in plan(k)["cells"]]
        self.assertEqual([c["lut"] for c in cells], list(range(4, 92)))
        self.assertEqual([len(plan(k)["cells"]) for k in range(8, RUNS)], [16] * 5 + [8])
        for c in cells:
            i, k = divmod(c["lut"], 4)
            mine = [e for e in ENTRIES if e["lut"] == c["lut"]]
            frames = sorted({e["address"] for e in mine})
            self.assertEqual((len(frames), c["address"], c["site"]), (4, frames[i % 4], i))
            there = sorted(e["lut_address"] for e in mine if e["address"] == c["address"])
            self.assertEqual(len(there), 16)
            value, passed = (i + i // 4 + k) % 2, 0
            while WORDS[c["lut"]] >> there[(i + passed) % 16] & 1 != value:
                passed += 1
            self.assertEqual((c["lut_address"], c["loaded"], c["bit_before"]), (there[(i + passed) % 16], value, value), c["lut"])
        both = Counter((c["lut"] % 4, c["site"] % 4, c["loaded"]) for c in cells)
        self.assertEqual((len(both), set(both.values()), sum(c["loaded"] for c in cells)), (32, {2, 3}, 44), "every LUT of a site in all four frames with both values")
        columns = {DESIGN_COLUMN(c["name"]) for c in cells} | {"11"}
        self.assertEqual(len(columns), 23, "with site 0 one site of every column the design uses")
        self.assertEqual(len({DESIGN_COLUMN(t["site"]) for t in TABLE["luts"]}), 23)

    def test_every_cell_once(self):
        cells = [c for k in range(RUNS) for c in plan(k)["cells"]]
        self.assertEqual((len(cells), len({c["cell"] for c in cells}), len({(c["address"], c["word"], c["bit"]) for c in cells})), (344,) * 3)
        for c in cells:
            self.assertEqual(TABLE["luts"][c["lut"]]["places"][c["lut_address"]], [f"{c['address']:#010x}", c["word"], c["bit"]])

    def test_the_numbers_of_a_run(self):
        got = [(p["writes"], len(p["entries"]), len(p["log"]), len(p["reads"]), p["records"], p["result_words"]) for p in map(plan, range(RUNS))]
        self.assertEqual(got, [(64, 25098, 25029, 24, 404, 244058)] * 4 + [(64, 25098, 25029, 23, 401, 242618)] * 2 + [(64, 25098, 25029, 22, 398, 241178)] * 2
                         + [(32, 18794, 18757, 62, 358, 209434), (32, 22694, 22657, 63, 361, 218674), (32, 18794, 18757, 72, 388, 223834), (32, 22694, 22657, 60, 352, 214354),
                            (32, 18794, 18757, 60, 352, 206554), (16, 15642, 15621, 38, 206, 130202)])
        for p in map(plan, range(RUNS)):
            self.assertLessEqual(p["result_words"], st1.RESULT_MAX_WORDS)
            self.assertEqual(p["result_words"], p["hdr"] + 480 * p["records"])

    def test_the_frames_written_and_the_ones_after_them(self):
        for k in range(RUNS):
            for w in plan(k)["write"]:
                self.assertEqual((w["next"], w["next_in_another_column"]), (0x401600, True) if w["address"] == 0x4015A3 else (w["address"] + 1, False))
        self.assertEqual([len(plan(k)["write"]) for k in range(RUNS)], [1] * 8 + [4] * 5 + [2])
        self.assertIn(0x4015A3, [w["address"] for w in plan(10)["write"]])

    def test_what_is_refused(self):
        def moved(text, change):
            with self.assertRaisesRegex(ValueError, text):
                st.plan(0, DESIGN, CENSUS, changed_table(change))
        moved("not of the LUTs 0 to 511, in order", lambda ls: ls.pop())
        moved("not of the LUTs 0 to 511, in order", lambda ls: ls.reverse())
        moved("has 63 places for LUT 9", lambda ls: ls[9]["places"].pop())
        moved("has 64 places for LUT 9 at SLICE_X0Y0", lambda ls: ls[9].update(site="SLICE_X0Y0"))
        moved("cell 4 of LUT 9 .* no place of a frame, or one the table has twice", lambda ls: ls[9]["places"].__setitem__(4, ls[8]["places"][0]))
        for place in (["0x00400d1a", 101, 3], ["0x00400d1a", 3, 32], ["0x00400d1a", -1, 3], ["0x00400d1a", 3, -1]):
            moved("cell 4 of LUT 9 ", lambda ls, place=place: ls[9]["places"].__setitem__(4, place))
        moved("SLICE_X11Y7 in 9 words of frames, not 8", lambda ls: ls[1]["places"].__setitem__(4, ["0x00400d1a", 3, 3]))
        moved("SLICE_X13Y44 in 5 frames, not four", lambda ls: ls[5]["places"].__setitem__(4, ["0x00400d1a", 3, 3]))
        with self.assertRaisesRegex(ValueError, r"the stored table|no address of block type 0"):
            st.plan(0, DESIGN, CENSUS, changed_table(lambda ls: ls[500]["places"].__setitem__(4, ["0x7fffffff", 3, 3])))
        with self.assertRaisesRegex(ValueError, "LUT 4 has no cell loaded with 1 in the frame 0x00400d9b"):
            st.cells_of(ENTRIES, [0] * 512)
        with self.assertRaisesRegex(ValueError, "S5.4 has no run 14"):
            st.plan(14, DESIGN, CENSUS, TABLE)
        for k in (-1, True, "0", 14):
            self.assertRaises(ValueError, st.set_name, k)

    def test_an_inverted_cell(self):
        """The stored table has none; what a bit then reads, and what the judge is told of it, is the other value."""
        c = plan(8)["cells"][0]
        e = next(x for x in st.entries_of(changed_table(lambda ls: ls[c["lut"]]["inverted"].append(c["lut_address"]))) if x["cell"] == c["cell"])
        self.assertTrue(e["inverted"])
        there = st.cells_of([dict(x, inverted=x["cell"] == c["cell"]) for x in ENTRIES], WORDS)[8]
        self.assertEqual([(x["loaded"], x["bit_before"]) for x in there[:2]], [(1, 0), (0, 0)])


def DESIGN_COLUMN(name: str) -> str:
    return name[len("SLICE_X"):].split("Y")[0]


class TheLists(unittest.TestCase):
    def test_the_writes_in_their_order(self):
        for k in (0, 8, 13):
            p = plan(k)
            size = 32 if k == 0 else 4
            sites = len(p["cells"]) // size
            want = [(size * s + m, back) for s in range(sites) for m in range(size - 1) for back in (False, True)]
            want += [(size * s + size - 1, False) for s in range(sites)] + [(size * s + size - 1, True) for s in range(sites)]
            self.assertEqual(p["schedule"], want)
            self.assertEqual(p["write_list"], [(p["cells"][n]["address"], p["cells"][n]["word"] << 8 | p["cells"][n]["bit"]) for n, _ in want])
            self.assertEqual([s["turned_over"] for s in p["states"]], [[], [size * s + size - 1 for s in range(sites)], []])
            self.assertEqual([s["writes"] for s in p["states"]], [0, p["writes"] - sites, sites])

    def test_no_frame_has_two_bits_turned_over(self):
        for k in range(RUNS):
            p, over = plan(k), set()
            for n, back in p["schedule"]:
                over ^= {n}
                self.assertEqual(n in over, not back)
                self.assertLessEqual(max(Counter(p["cells"][m]["address"] for m in over).values(), default=0), 1)

    def test_the_list_of_accesses(self):
        """Walked here: what is written, what each reading is held to, and where the marks stand."""
        for k in (3, 9, 13):
            p = plan(k)
            hold = list(WORDS)
            word = address = None
            marks, since, writes, blocks = [], Counter(), 0, []
            whole = {(w, a) for w in range(16) for a in range(64)}
            mine = {c["lut"] // 32 for c in p["cells"]}
            seen: set = set()
            for kind, addr, value in p["entries"]:
                if kind == A_MARK:
                    marks.append(value & 0xFF); blocks.append((since, seen)); since, seen = Counter(), set()
                    if value & 0xFF == st1.MARK_WRITE:
                        self.assertEqual(value >> 8, writes)
                        c = p["cells"][p["schedule"][writes][0]]
                        hold[c["lut"]] ^= 1 << c["lut_address"]
                        writes += 1
                    continue
                name = next(n for n, a in REG.items() if a == addr)
                since[name, kind] += 1
                if kind == A_WRITE:
                    self.assertIn(name, ("WORD", "LUT_ADDR"), "user logic writes no cell")
                    word, address = (value, address) if name == "WORD" else (word, value)
                elif name == "LUT_DATA":
                    self.assertEqual((kind, value), (A_EXPECT, sum((hold[32 * word + b] >> address & 1) << b for b in range(32))))
                    seen.add((word, address))
                elif name == "CHECK":
                    ones = sum(w >> address & 1 for w in hold)
                    self.assertEqual((kind, value), (A_EXPECT, (ones > 0) | (ones == 512) << 1 | (ones & 1) << 2))
                elif name == "WORD":
                    self.assertEqual((kind, value), (A_EXPECT, word))
                else:
                    self.assertEqual((name, kind), ("COUNT", A_READ))
            blocks.append((since, seen))
            self.assertEqual(tuple(hold), WORDS, "every cell is turned back")
            def of(n):
                return Counter({("WORD", A_WRITE): n, ("WORD", A_EXPECT): n, ("LUT_ADDR", A_WRITE): 64 * n, ("LUT_DATA", A_EXPECT): 64 * n, ("CHECK", A_EXPECT): 64, ("COUNT", A_READ): 2})
            back = len(p["states"][1]["turned_over"])
            turn = [st1.MARK_WRITE]
            self.assertEqual(marks, [MARK_FRAMES, MARK_END] + turn * (p["writes"] - back) + [MARK_FRAMES, MARK_END] + turn * back + [MARK_FRAMES, MARK_END])
            short, full, nothing = (of(len(mine)), {x for x in whole if x[0] in mine}), (of(16), whole), (Counter(), set())
            self.assertEqual(blocks, [full, full] + [nothing] + [short] * (p["writes"] - back - 1) + [full, full] + [nothing] + [short] * (back - 1) + [full, full] + [nothing],
                             "every cell read before and after the frames of each state; the run's words after every other write")
            self.assertEqual(p["may_write"], 1 << 0x04 | 1 << 0x0C)

    def test_the_block_names_those_bits_and_no_other(self):
        for k in range(RUNS):
            p, b = plan(k), plan(k)["wblk"]
            n_fars, n_places, n_entries = b[1], b[6], b[31]
            self.assertEqual((b[2:2 + n_fars], n_places, n_entries), ([w["address"] for w in p["write"]], 1 if k < 8 else 2 * n_fars, p["writes"]))
            allowed = {(b[7 + 3 * i], b[8 + 3 * i], bit) for i in range(n_places) for bit in range(32) if b[9 + 3 * i] >> bit & 1}
            self.assertEqual(allowed, {(c["address"], c["word"], c["bit"]) for c in p["cells"]})

    def test_the_list_of_reads(self):
        lay = s2_2_shares.layout(CENSUS)
        with_cells = {e["address"] for e in ENTRIES}
        for part in (range(8), range(8, RUNS)):
            seen = set()
            for k in part:
                p = plan(k)
                fars = [far + j for far, n in p["reads"] for j in range(n)]
                self.assertEqual(len(fars), len(set(fars)))
                seen |= set(fars)
                for w in p["write"]:
                    for at in (w["address"], w["next"]):
                        self.assertLessEqual(set(next(c for c in s2_2_shares.columns(lay) if at in c)), set(fars))
                self.assertEqual(s2_2_shares.list_problems(lay, p["reads"]), [])
            self.assertLessEqual(with_cells, seen, "over the runs of a part every frame with a cell")
        with self.assertRaisesRegex(ValueError, "is no address of block type 0"):
            st.reads(0, CENSUS, ENTRIES, [0x7FFFFF], [])

    def test_the_command_prints_the_runs(self):
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_4_states.py")], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        lines = done.stdout.splitlines()
        self.assertEqual((len(lines), sum(1 for x in lines if "in another column" in x)), (14 + 8 + 22, 1))
        self.assertTrue(lines[0].startswith("s5_4r0: 32 cells, 64 writes, 25098 entries (25029 accesses), 24 reads a state, may write 0x00001010, 404 records, result 244058 words"))
        self.assertEqual(lines[1], "  0x00400d1a, 0x00400d1b after it: SLICE_X11Y7, 32 cells of word 14, 20 of them loaded with one")
        self.assertIn("SLICE_X13Y44, A6LUT address 7 (loaded with 1) at 89/12, B6LUT address 7 (loaded with 0) at 89/28", lines[17])


class TheSets(unittest.TestCase):
    def test_each_set_is_the_plan_of_its_run(self):
        for k in range(RUNS):
            exp, p = M.the_set(k), plan(k)
            par = [int(w, 16) for w in exp["params"]]
            self.assertEqual(par[:20], [0x31504D53, 1, 10, 0, 0x401BA9, 0xB99, 0, 3, 0, 0x200000, 0, 0, 0, 0, 0, 0x200, len(p["reads"]), 0, len(p["entries"]), 0x1010])
            self.assertEqual(par[20:], [p["writes"], 0x03722093, 0x501, 0, 0x40000000, 0x4000001F, 0x53354131, 0, 0xF, 0, 0x400800, 0x3F])
            self.assertEqual(([int(w, 16) for w in exp["list"]], [int(w, 16) for w in exp["acc"]], [int(w, 16) for w in exp["wblk"]]),
                             (s2_2_shares.list_words(p["reads"]), p["acc"], p["wblk"]))
            self.assertEqual((exp["records"], exp["result_words"], exp["cor1"]["word"]), (p["records"], p["result_words"], "00000000"))
            layout = s1a_run.STAGES[st.set_name(k)]["judge"]
            self.assertEqual((layout.RUN, layout.LOG_ACCESSES, layout.HDR), (k, len(p["log"]), p["hdr"]))
            self.assertGreaterEqual(layout.MAX_RECORDS, p["records"])
        self.assertEqual(sorted(J.SETS), sorted(f"s5_4r{k}" for k in range(RUNS)))

    def test_the_design_is_the_member_s5_3_read(self):
        stored = json.loads((ROOT / "evidence" / "s5_3_17A6" / "expected_s5_w16.json").read_text())["pl_design"]
        for k in (0, 13):
            its = M.the_set(k)["pl_design"]
            self.assertEqual([its[x] for x in ("sha256", "bytes", "card_name")], [stored[x] for x in ("sha256", "bytes", "card_name")])
        self.assertEqual(stored["card_name"], "s5a_w16.bit")

    def test_what_the_judge_is_given(self):
        kn = known()
        self.assertEqual((kn["name"], kn["cor1_in_s4_0"], kn["registers_under_s2a"]["CTL0"], len(kn["table"]["luts"])), ("s5a", "0x00000000", "0x00000501", 512))
        self.assertEqual((len(kn["as_loaded_in_s5_3"]["frames"]), kn["check_word"]["bits"]), (3864, 13))

    def test_the_dry_run(self):
        M.the_set(0)
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s5_4r0", "--dry-run"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("stage s5_4r0, the word for COR1 00000000", done.stdout)
        self.assertIn("s5a_w16.bit", done.stdout)
        self.assertIn("send the write block (64 write(s), 640 bytes)", done.stdout)


class AsLoaded(unittest.TestCase):
    """The stored frames, and what is said of bit 5 from them."""

    def test_the_stored_runs(self):
        got = J.stored_as_loaded(J.READ_IN)
        self.assertEqual((len(got["frames"]), got["from"]), (3864, [f"evidence/s5_3_17A6/run0{k}" for k in range(8)]))
        for e in ENTRIES:                                  # S5.2's table, once more from the raw words of S5.3
            self.assertEqual(got["frames"][e["address"]][e["word"]] >> e["bit"] & 1, WORDS[e["lut"]] >> e["lut_address"] & 1 ^ int(e["inverted"]))
        check = check_word.stored_map()
        self.assertEqual({check.syndrome(f) for f in got["frames"].values()}, {0}, "every frame as loaded has the check bits its content gives")

    def test_a_stored_run_that_does_not_stand(self):
        import shutil
        root = Path(scratch_dirs.mkdtemp(prefix="smloaded54_"))
        with self.assertRaisesRegex(ValueError, "no stored frame of w16"):
            J.stored_as_loaded(root)
        shutil.copytree(J.READ_IN / "run07", root / "run07")
        self.assertEqual(len(J.stored_as_loaded.__wrapped__(root)["from"]), 1)
        shutil.copytree(J.READ_IN / "run07", root / "run08")
        with self.assertRaisesRegex(ValueError, "two stored reads have 0x"):
            J.stored_as_loaded.__wrapped__(root)
        for name, change in (("run.json", lambda b: b.replace(b'"verdict": "PASS"', b'"verdict": "FAIL"')), ("run.json", lambda b: b.replace(b"s5_w16", b"s5_zero")),
                             ("result.bin", lambda b: b[:-1] + bytes([b[-1] ^ 1]))):
            other = Path(scratch_dirs.mkdtemp(prefix="smloaded54_"))
            shutil.copytree(J.READ_IN / "run07", other / "run07")
            f = other / "run07" / name
            self.assertNotEqual(change(f.read_bytes()), f.read_bytes())
            f.write_bytes(change(f.read_bytes()))
            with self.assertRaisesRegex(ValueError, "no passing run of w16, or its result is not the board's"):
                J.stored_as_loaded(other)

    def test_what_is_said_of_a_read(self):
        columns = [None] * check_word.PLACES
        columns[32 * 4 + 4], columns[32 * 4 + 5] = "0x1", "0x1"
        check = check_word.Check({"word": 50, "bits": 2, "columns": columns})
        none, off = [0] * 101, [0] * 50 + [1] + [0] * 50
        says = lambda here, *over: J.says_of_bit_5(check, {1: none, 2: none, 3: off}, here, set(over))  # noqa: E731
        self.assertEqual([says((1, 2)), says((1, 3)), says((1, 2), (1, 4, 4)), says((1, 2), (3, 4, 4)), says((3,), (3, 4, 4))], [False, True, True, False, False])
        self.assertIs(says((1,), (1, 4, 4), (1, 4, 5)), False, "two places with one column cancel: it is the map that says")
        self.assertIsNone(says((1, 2), (1, 7, 7)), "a place without a column")
        self.assertIsNone(says((1, 9)), "a frame that was not read")

    def test_every_write_of_the_step_is_said_to_show_it(self):
        """For each cell of the step: the frame with it turned over is off, as loaded it is not."""
        check, frames = check_word.stored_map(), known()["as_loaded_in_s5_3"]["frames"]
        for c in (c for k in range(RUNS) for c in plan(k)["cells"]):
            self.assertIs(J.says_of_bit_5(check, frames, (c["address"],), {(c["address"], c["word"], c["bit"])}), True)


class OnTheTwin(unittest.TestCase):
    """Whole runs, each on the twin with the device as S5.3 stored it."""

    def test_the_runs_pass_with_every_cell_following(self):
        for k in range(RUNS):
            r, v = clean(k)
            self.assertEqual((v["verdict"], v["problems"], r.violations), ("PASS", [], []))
            p, run, b = plan(k), v["run"], v["bit_5"]
            self.assertEqual((run["step"], run["went_through"], run["cells"], run["cells_that_follow"], run["sites"]),
                             ("S5.4", True, len(p["cells"]), len(p["cells"]), list(dict.fromkeys(c["name"] for c in p["cells"]))))
            self.assertEqual(r.written, [far for far, _ in p["write_list"]])
            sites = len(p["states"][1]["turned_over"])
            # A and B of the writes back, C of the writes over, and in the state between the reads that take in a frame with a bit turned over
            self.assertEqual([len(b[x]) for x in ("shown_after_records", "said_to_show_after_records", "nothing_said_of_records", "shown_where_nothing_was_said",
                                                  "shown_where_it_was_said_not_to", "not_shown_where_it_was_said")], [3 * p["writes"] // 2 + sites] * 2 + [0] * 4)
            self.assertTrue(b["as_said"] and run["bit_5_as_said"])
            self.assertEqual((v["pl"]["bits_turned_over_by_writes"], v["pl"]["id"], v["pl"]["words_read"], v["frames"]["states_read"], v["frames"]["frames_of_the_writes_readings_held"]),
                             (p["writes"], "0x53354131", list(range(16)), 3, 6 * p["writes"]))
            self.assertEqual([x["reads_turned_over"] for x in v["frames"]["turned_over"]], [True] * sites, "the last cell of each site, while the frames were read")

    def test_the_table(self):
        p, (_, v) = plan(13), clean(13)
        for n, (row, c) in enumerate(zip(v["table"], p["cells"])):
            self.assertEqual((row["site"], row["lut"], row["position"], row["lut_address"], row["address"], row["loaded_with"], row["follows"]),
                             (c["name"], c["lut"], c["position"], c["lut_address"], f"{c['address']:#010x}/{c['word']}/{c['bit']}", c["loaded"], True))
            self.assertEqual(row["writes"], [p["schedule"].index((n, False)), p["schedule"].index((n, True))])
            b = c["bit_before"]
            self.assertEqual(list(row["bit"].values()), [b, 1 - b, 1 - b, b])
            read = row["the_design_read"]
            self.assertEqual([read[x]["value"] for x in ("before", "between", "after")], [c["loaded"], 1 - c["loaded"], c["loaded"]])
            self.assertEqual(sum(read[x]["readings"] for x in read), 20, "every reading of the run counts: six whole ones and fourteen after writes")
        self.assertEqual(sorted({c["position"] for c in p["cells"]}), ["A6LUT", "B6LUT", "C6LUT", "D6LUT"])
        self.assertEqual([(w["cell"], w["turns_it"]) for w in v["writes"]], [(n, "back" if back else "over") for n, back in p["schedule"]])

    def test_what_a_write_may_do_instead(self):
        for k, fault, status, said in (
                (13, "wignored@1", 0xB42, "write 0: the bit at the place reads 0 after it; it was to be turned over to 1"),
                (13, "wdeaf@3", 0xA0A, "word 2 of the outputs reads 0x1e774b08 at address 23; by what is loaded and the writes before, it is 0x1e574b08 — after 3 write(s) of a bit"),
                (13, "wram@4", 0xA0A, "over all LUTs the design says 0x1 at address 9; by what it loads and the writes before, it is 0x5 — after 4 write(s) of a bit"),
                (13, "wother@2", 0xB42, "write 1: reading C (record 52) has 0x00001a1b other than it must be in 1 bit(s), word 3 bit 16"),
                (13, "wnext@2", 0xB42, "write 1: reading C (record 52) has 0x00001a1c other than it must be in 1 bit(s), word 3 bit 16"),
                (10, "wnext@18", 0xB42, "write 17: reading C (record 166) has 0x00401600 other than it must be in 1 bit(s)"),
                (13, "wfar@2", 1, "state 1: the frame 0x00001a1d differs in 1 bit(s) from what S5.3 read"),
                (13, "wstray@1", 0xA0A, "word 2 of the outputs reads 0x7934064b at address 0"),
                (13, "wstat@2", 0xB43, "STAT after the write was not STAT before the first state"),
                (13, "winit@2", 1, "an edge of INIT is recorded in INT_STS"),
                (13, "wreset@3", 1, "the design began again, or its clock is not the one it had — after 3 write(s) of a bit"),
                (13, "wctl0@2", 1, "CTL0 reads 0x00000511; it read 0x00000501 before"),
                (13, "plid", 0xA02, "the run did not complete: status 0xa02 (the identification register)")):
            v = judged(k, r := M.Run(k, fault))
            self.assertEqual((v["verdict"], r.words[2]), ("FAIL", status), fault)
            self.assertTrue(has(v, said), (fault, v["problems"][:4]))
            if status != 1:
                self.assertLess(v["run"]["cells_that_follow"], len(plan(k)["cells"]))
                self.assertFalse(v["run"]["went_through"])
        self.assertEqual(judged(13, M.Run(13, "wpad@1"))["verdict"], "PASS", "a second frame that is written as it was read shows nowhere")

    def test_a_cell_that_does_not_follow_is_not_said_to(self):
        v = judged(13, M.Run(13, "wdeaf@13"))
        self.assertEqual([row["follows"] for row in v["table"]], [n % 4 != 3 for n in range(8)], "the six before it followed, the last of each site never came back")
        self.assertEqual(v["table"][3]["the_design_read"]["between"]["value"], plan(13)["cells"][3]["loaded"], "the cell as loaded, though the bit reads turned over")
        self.assertEqual(v["table"][3]["bit"]["after_the_first_write"], 1 - plan(13)["cells"][3]["bit_before"])

    def test_a_design_that_does_not_hold(self):
        v = judged(13, r := M.Run(13, "edisturb@30"))
        self.assertEqual((r.words[2], r.written), (0xA0B, []))
        self.assertTrue(has(v, "word 0 of the outputs reads 0x7ae6dffc at address 9; by what is loaded and the writes before, it is 0x7ae6dfdc"), v["problems"])

    def test_readback_crc_enabled_and_nothing_is_written(self):
        v = judged(13, r := M.Run(13, env={"SM_CREG": "cor1:100"}))
        self.assertEqual((v["verdict"], r.words[2], r.written), ("FAIL", 0xB44, []))
        self.assertTrue(has(v, "RBCRC_EN IS SET in COR1") and has(v, "COR1 reads 0x00000100; it read 0x00000000 before"))

    def test_bit_5_other_than_said(self):
        v = judged(13, M.Run(13, bit5=False))
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"], len(v["bit_5"]["not_shown_where_it_was_said"]), v["bit_5"]["shown_where_it_was_said_not_to"]), ("PASS", False, 26, []))
        v = judged(13, M.Run(13, "wbit5@5"))
        self.assertEqual((v["verdict"], v["bit_5"]["as_said"], len(v["bit_5"]["shown_where_it_was_said_not_to"])), ("PASS", False, 1), "after the transfer of a write it is said of none")

    def test_bit_5_is_said_of_each_reading_from_the_frames_it_gave(self):
        _, v = clean(13)
        shows = set(v["bit_5"]["said_to_show_after_records"])
        for w in v["writes"]:
            a, b, sent, c, stat = w["records"]
            self.assertEqual([i in shows for i in (a, b, sent, c, stat)], [w["turns_it"] == "back"] * 2 + [False, w["turns_it"] == "over", False])

    def test_check_at_all_addresses_at_once_is_what_it_is_at_each(self):
        for name in ("zero", "one", "d0", "d14", "w1", "w16"):
            words = list(s5.contents(name))
            for k in range(3):
                self.assertEqual(st.checks_of(words), [s5.check_of(words, a) for a in range(64)], (name, k))
                words[77 * k + 5] ^= 1 << (9 + k)

    def test_bit_5_by_the_frames_that_were_read(self):
        """What tells a write that left nothing from a rule that does not hold."""
        for fault, as_said in (("wignored@1", False), ("wignored@2", False), ("wother@1", True), ("wstat@1", True), ("", True)):
            b = judged(13, M.Run(13, fault))["bit_5"]
            self.assertEqual((b["as_said"], b["by_the_frames_read"]["not_as_they_say"], b["by_the_frames_read"]["nothing_said_of"]), (as_said, [], []), fault)
            self.assertGreater(b["by_the_frames_read"]["records"], 38, fault)
        self.assertEqual(b["by_the_frames_read"]["records"], 3 * 38 + 3 * 16, "the reads of three states and the readings A, B and C of sixteen writes")
        self.assertEqual(len(judged(13, M.Run(13, bit5=False))["bit_5"]["by_the_frames_read"]["not_as_they_say"]), 26, "a device that never shows it")
        self.assertEqual(len(judged(13, M.Run(13, "wbit5@5"))["bit_5"]["by_the_frames_read"]["not_as_they_say"]), 0, "after the transfer of a write, which reads nothing")
        r, v0 = clean(13)
        quiet = next(i for i in range(6, 40) if i not in v0["bit_5"]["shown_after_records"])
        v = tampered(13, lambda w, r: w.__setitem__(r.at(quiet, FARBLK + 7), w[r.at(quiet, FARBLK + 7)] | SEU))
        self.assertEqual(v["bit_5"]["by_the_frames_read"]["not_as_they_say"], [quiet], "shown after frames that are right")
        v = tampered(13, lambda w, r: w.__setitem__(r.at(quiet, FARBLK + 7), w[r.at(quiet, FARBLK + 7)] | SEU | 0x8000))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertNotIn(quiet, v["bit_5"]["by_the_frames_read"]["not_as_they_say"], "a read that failed is asked nothing")

    def test_the_registers_beside_those_under_s2a(self):
        _, v = clean(13)
        self.assertEqual(v["registers_held_to"], {"IDCODE": "0x13722093", "CTL0": "0x00000501", "COR1": "0x00000000"})
        self.assertEqual({n: x["alike"] for n, x in v["registers_beside_s2a"].items()}, {"STAT": False, "COR0": False}, "other under the twin, and no problem of the run")


class Tampered(unittest.TestCase):
    """A clean run's words with one thing changed."""

    def test_a_frame_of_a_state(self):
        p = plan(13)
        far = p["write"][0]["next"]
        n_read, j = next((i, far - f) for i, (f, n) in enumerate(p["reads"]) if f <= far < f + n)
        at = lambda r: r.at(1 + 5 + n_read, DATA + FRAME * (j + 1) + 7)                              # noqa: E731
        v = tampered(13, lambda w, r: w.__setitem__(at(r), w[at(r)] ^ 8))
        self.assertTrue(has(v, f"state 0: the frame {far:#010x} differs in 1 bit(s) from what S5.3 read"), v["problems"][:3])
        self.assertEqual(v["frames"]["other_than_they_must_be"], [{"state": 0, "frame": f"{far:#010x}", "bits": 1, "listed": [{"word": 7, "bit": 3}]}])

    def test_the_bit_turned_over_reads_as_loaded_in_the_state(self):
        p, (r0, v0) = plan(13), clean(13)
        c = p["cells"][3]
        x, j = next((x, c["address"] - int(x["far"], 16)) for x in v0["records"] if x["state"] == 1 and isinstance(x.get("op"), int) and 0 <= c["address"] - int(x["far"], 16) < 3)
        at = r0.at(x["index"], DATA + FRAME * (j + 1) + c["word"])
        self.assertEqual(r0.words[at] >> c["bit"] & 1, 1 - c["bit_before"], "the record and the word are the ones meant")
        v = tampered(13, lambda w, r: w.__setitem__(at, w[at] ^ 1 << c["bit"]))
        self.assertTrue(has(v, f"state 1: the bit turned over ({c['address']:#010x}, word {c['word']}, bit {c['bit']}) reads as it was loaded"), v["problems"])
        self.assertIn(False, [x["reads_turned_over"] for x in v["frames"]["turned_over"]])

    def test_readings_of_a_write(self):
        _, v0 = clean(13)
        a, b, _, c, _ = v0["writes"][4]["records"]
        far, after = plan(13)["write"][0]["address"], plan(13)["write"][0]["next"]

        def flip(*at):
            return lambda w, r: [w.__setitem__(r.at(i, DATA + FRAME * (j + 1) + word), w[r.at(i, DATA + FRAME * (j + 1) + word)] ^ 1 << bit) for i, j, word, bit in at]
        v = tampered(13, flip((a, 0, 50, 1), (b, 0, 50, 1)))
        self.assertTrue(has(v, f"write 4: reading A (record {a}) has {far:#010x} other than it must be in 1 bit(s), word 50 bit 1") and has(v, f"reading B (record {b})"), v["problems"])
        v = tampered(13, flip((c, 1, 50, 1)))
        self.assertTrue(has(v, f"write 4: reading C (record {c}) has {after:#010x} other than it must be in 1 bit(s), word 50 bit 1"), v["problems"])
        n = plan(13)["schedule"][4][0]
        cell = plan(13)["cells"][n]
        v = tampered(13, flip((b, 0, cell["word"], cell["bit"])))
        self.assertTrue(has(v, "write 4: the bit at the place reads"), v["problems"])
        self.assertFalse(v["table"][n]["follows"])

    def test_each_thing_a_cell_must_do_to_follow(self):
        """Each taken away by itself, the others left standing: the row of that cell, and of no other, does not follow."""
        p, (r0, v0) = plan(13), clean(13)
        n = p["schedule"][4][0]
        cell, (a, b, sent, c, _) = p["cells"][n], v0["writes"][4]["records"]
        place = DATA + FRAME + cell["word"]

        def flip(*at):
            return lambda w, r: [w.__setitem__(i, w[i] ^ bit) for i, bit in at]
        others = [k != n for k in range(len(p["cells"]))]
        sync = r0.words.index(0xAA995566, r0.at(sent, 0))                                             # in the stream that was sent; its data begins 15 words on
        self.assertEqual(r0.words[sync + 15 + 50], r0.words[r0.at(c, DATA + FRAME + 50)])
        v = tampered(13, flip((sync + 15 + cell["word"], 1 << cell["bit"]), *((r0.at(i, place), 1 << cell["bit"]) for i in (a, b, c))))   # a whole write, of a bit that read otherwise
        self.assertTrue(v["writes"][4]["whole"])
        self.assertEqual([v["table"][n]["bit"][x] for x in ("before_the_first_write", "after_the_first_write")], [1 - cell["bit_before"], cell["bit_before"]])
        self.assertEqual([row["follows"] for row in v["table"]], others)

        for entry in (4, 5):                                                                          # STAT after the write reads otherwise: it is not whole
            v = tampered(13, flip((r0.at(v0["writes"][entry]["records"][4], FARBLK + 4), 1)))
            self.assertNotIn("whole", v["writes"][entry])
            self.assertFalse(v["table"][n]["follows"])
        self.assertEqual((v["table"][n]["bit"], v["table"][n]["the_design_read"]), (v0["table"][n]["bit"], v0["table"][n]["the_design_read"]))

        at, word, address, second, reads = 1, None, None, False, []   # the readings of the cell after its second write; access 0 is the identification
        for kind, addr, value in p["entries"]:
            if kind == A_MARK:
                second = second or value == 5 << 8 | st1.MARK_WRITE
                continue
            word, address = (value if (kind, addr) == (A_WRITE, REG["WORD"]) else word), (value if (kind, addr) == (A_WRITE, REG["LUT_ADDR"]) else address)
            if second and addr == REG["LUT_DATA"] and (word, address) == (cell["lut"] // 32, cell["lut_address"]):
                reads.append(at)
            at += 1
        self.assertEqual(v0["table"][n]["the_design_read"]["after"]["readings"], len(reads))
        v = tampered(13, flip((81 + 2 * reads[1], 1 << cell["lut"] % 32)))                            # both writes whole, the bit as it must be, one reading of many otherwise
        self.assertTrue(v["writes"][4]["whole"] and v["writes"][5]["whole"])
        self.assertEqual((v["table"][n]["bit"], v["table"][n]["the_design_read"]["after"]), (v0["table"][n]["bit"], {"readings": len(reads), "value": None}))
        self.assertEqual([row["follows"] for row in v["table"][:n + 1]], [True] * n + [False])

    def test_the_log(self):
        r, _ = clean(13)
        log = [(r.words[80 + 2 * i], r.words[81 + 2 * i]) for i in range(len(plan(13)["log"]))]
        def first(reg, nth=0):
            return [i for i, (w, _) in enumerate(log) if w & ~3 == REG[reg] and not w & 1][nth]
        for reg, nth, said in (("LUT_DATA", 70, "word 1 of the outputs reads"), ("CHECK", 3, "over all LUTs the design says"),
                               ("WORD", 1, "the register that selects the word reads 0x0; 1 was written")):
            at = first(reg, nth)
            v = tampered(13, lambda w, r, at=at: w.__setitem__(81 + 2 * at, w[81 + 2 * at] ^ 1))
            self.assertTrue(has(v, f"PL access {at}: {said}"), (reg, v["problems"][:3]))
        at = first("COUNT", 1)
        v = tampered(13, lambda w, r: w.__setitem__(81 + 2 * at, w[81 + 2 * at - 2]))
        self.assertTrue(has(v, "twice running: the design's clock did not go on"))
        self.assertEqual(v["pl"]["counter_stood"], 1)
        at = first("COUNT", 0)
        v = tampered(13, lambda w, r: w.__setitem__(80 + 2 * at, w[80 + 2 * at] + 0x0C))               # 0x08 -> 0x14: a register the step has nothing to do with
        self.assertTrue(has(v, f"PL access {at}: a read of 0x40000014, which no run of this step makes"), v["problems"][:3])

    def test_an_edge_of_init_before_the_run(self):
        v = tampered(13, lambda w, r: w.__setitem__(10, w[10] | 1))
        self.assertTrue(has(v, "already records an edge of INIT"))

    def test_bit_5_not_cleared_as_it_is_to_be(self):
        _, v0 = clean(13)
        i = v0["bit_5"]["shown_after_records"][0]
        v = tampered(13, lambda w, r: w.__setitem__(r.at(i, 10), w[r.at(i, 10)] | SEU))
        self.assertEqual((v["bit_5"]["still_set_after_clearing"], v["bit_5"]["as_said"]), ([i], False))


class NotTheStepsOwn(unittest.TestCase):
    def test_the_run_of_another_number(self):
        r, _ = clean(0)
        v = J.judge_run(r.words, known(), s1a_run.planned_words(r.exp), 4)
        for said in ("the list of reads is not the one the step has for this run", "the list of accesses is not the one", "the write block is not the one", "the step has no such write there"):
            self.assertTrue(has(v, said), said)
        self.assertEqual(v["run"]["cells_that_follow"], 0)
        v = J.judge_run(r.words, known(), s1a_run.planned_words(r.exp), 13)
        self.assertTrue(has(v, "the run makes 64 write(s); the step makes 16"))

    def test_a_block_that_allows_more(self):
        exp = copy.deepcopy(M.the_set(13))
        self.assertFalse(int(exp["wblk"][9], 16) & 1)
        exp["wblk"][9] = f"{int(exp['wblk'][9], 16) | 1:08x}"
        v = judged(13, M.Run(13, exp=exp))
        self.assertEqual(v["problems"], ["the write block is not the one the step has for this run: its addresses, the bits of its cells and no other, the writes in the step's order"])

    def test_a_run_that_may_write_another_register(self):
        exp = copy.deepcopy(M.the_set(13))
        exp["params"][19] = f"{0x1010 | 1 << 0x10:08x}"
        v = judged(13, M.Run(13, exp=exp))
        self.assertTrue(has(v, "the run's word of what it may write is 0x00011010; the step writes 0x00001010"), v["problems"])

    def test_words_for_the_registers_that_were_not_read(self):
        r, _ = clean(13)
        for over, said in (({"cor1_in_s4_0": "0x00000002"}, "the COR1 word the run was given is 00000000; what was read before is 0x00000002"),
                           ({"registers_under_s2a": dict(known()["registers_under_s2a"], CTL0="0x00000500")}, "CTL0 reads 0x00000501; it read 0x00000500 before"),
                           ({"registers_under_s2a": dict(known()["registers_under_s2a"], IDCODE="0x13722092")}, "the IDCODE word the run was given is 03722093"),
                           ({"registers_under_s2a": None}, "what the registers read in S3.0 and S4.0 was not given"),
                           ({"cor1_in_s4_0": None}, "what the registers read in S3.0 and S4.0 was not given")):
            v = judged(13, r, kn=dict(known(), **over))
            self.assertTrue(v["verdict"] == "FAIL" and has(v, said), (over, v["problems"]))

    def test_what_is_not_given(self):
        r, _ = clean(13)
        for name, said in (("table", "the design's record, the census, or S5.2's table was not given"), ("as_loaded_in_s5_3", "the frames S5.3 read of the member were not given"),
                           ("check_word", "the map of the check bits was not given: nothing can be said of bit 5")):
            v = judged(13, r, kn={k: x for k, x in known().items() if k != name})
            self.assertEqual((v["verdict"], has(v, said)), ("FAIL", True), name)
            self.assertFalse(v["bit_5"]["as_said"])
        v = judged(13, r, kn=dict(known(), table={"luts": TABLE["luts"][1:]}))
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError: the table is not of the LUTs 0 to 511"))
        self.assertEqual(J.judge_run(r.words, None, s1a_run.planned_words(r.exp), 13)["verdict"], "FAIL")

    def test_records_of_which_nothing_can_be_said_are_listed(self):
        c = plan(13)["cells"][0]
        m = copy.deepcopy(known()["check_word"])
        m["columns"][32 * c["word"] + c["bit"]] = None
        r, v0 = clean(13)
        v = judged(13, r, kn=dict(known(), check_word=m))
        a, b, _, c_, _ = v0["writes"][0]["records"]
        self.assertEqual(v["verdict"], "PASS")
        self.assertIn(c_ if v0["table"][0]["loaded_with"] == 0 else a, v["bit_5"]["nothing_said_of_records"])
        self.assertTrue(v["bit_5"]["shown_where_nothing_was_said"])

    def test_a_table_that_has_two_cells_in_each_other_s_places(self):
        """The bit of cell 0 and that of a cell of the next LUT, exchanged in the table: the plan is another one, and the design
        reads another cell turned over than the table has."""
        c = plan(13)["cells"][0]

        def swap(luts):
            a, b = luts[c["lut"]]["places"], luts[c["lut"] + 1]["places"]
            other = next(i for i, p in enumerate(b) if p[0] == a[c["lut_address"]][0])
            a[c["lut_address"]], b[other] = b[other], a[c["lut_address"]]
        v = judged(13, clean(13)[0], kn=dict(known(), table=changed_table(swap)))
        self.assertTrue(has(v, "the write block is not the one"))
        self.assertFalse(v["table"][0]["follows"])


class TheCommand(unittest.TestCase):
    def test_it_judges_a_stored_result(self):
        r, v = clean(13)
        f = Path(scratch_dirs.mkdtemp(prefix="smcmd54_")) / "result.bin"
        f.write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
        run = lambda *a: subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_4_judge.py"), *a], capture_output=True, text=True)  # noqa: E731
        done = run(str(f), "13")
        self.assertEqual((done.returncode, json.loads(done.stdout)), (0, json.loads(json.dumps(v))))
        self.assertEqual(run(str(f), "1").returncode, 1)
        self.assertEqual([run(str(f), "14").returncode, run(str(f)).returncode, run(str(f) + "x", "13").returncode], [2, 2, 2])
        f.write_bytes(b"abc")
        self.assertIn("not a whole number of words", run(str(f), "13").stdout)


if __name__ == "__main__":
    unittest.main()
