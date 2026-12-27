"""BRAM.18, the search made again, on the host — docs/bram_plan.md, sections 57 to 62: the lists, the sets, and the
judge of a run on the twin over the made-up device of tests/bramp_made_up.py.

The lists and the judge are the experiment's (evidence/bram_16r_17A6 on the branch exp/bram-gap), moved; and the
twenty-three lines that experiment was rehearsed with before its two runs (rehearse_16r.py there) are tests here: its
eleven scenarios on the twin (TheScenarios), the two things the twin cannot do put into a result's words afterwards
(WhatTheTwinCannotDo), the seven runs the judge must fail (WhatTheJudgeHolds), and the run script's own path on the
pretend board (OnThePretendBoard). Of the rehearsal's lines only what its look printed is not carried: the program
that printed it is not moved. Every result here is read by a second reader as well, which shares nothing with the
judge (tests/bramr_second_reader.py), and the two must say the same."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramp_judge  # noqa: E402
import bramp_made_up as M  # noqa: E402
import bramp_states as st  # noqa: E402
import bramr_judge as J  # noqa: E402
import bramr_made_up as X  # noqa: E402
import bramr_states as R  # noqa: E402
import bramw_judge  # noqa: E402
import s2_2_shares  # noqa: E402
import s4_1_states as st4  # noqa: E402
import s4_block2  # noqa: E402
import s4_block3  # noqa: E402
import s4_judge  # noqa: E402
from bramp_made_up import K_ONE, once  # noqa: E402
from bramr_made_up import ALL, but, clean, judged, plan, second  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES  # noqa: E402

FRAME = 101
SEARCH = st.SEARCH
K = K_ONE                                                 # the number of the made-up gap's bit that reads one
BOTH = ("kept_with", "the_last_write_kept", "the_cell_stands_turned_over_at_the_end", "bits_whose_write_is_not_counted", "bits_that_keep_what_they_are_sent",
        "bits_that_show_in_the_frame_after", "bits_not_back", "every_bit_asked_and_counted")     # what the judge's answer and the second reader both say, in the same words
DESIGN = json.loads(st.DESIGN.read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())


def real(side: int) -> dict:
    return once(("the plan of the board's search made again", side),
                lambda: R.plan(side, DESIGN, CENSUS, once("the stored table of BRAM.7", lambda: st.stored_table(DESIGN)), bramw_judge.stored_base(st.CONTENT[SEARCH])["frames"]))


def has(v: dict, text: str) -> bool:
    return any(text in p for p in v["problems"])


def agree(case: unittest.TestCase, side: int, words, v: dict) -> dict:
    """The second reader and the judge say the same of a result, in everything both say; the second reader's answer."""
    s, e = second(side, words), v["search"]
    case.assertEqual({k: (sorted(s[k]) if isinstance(s[k], list) else s[k]) for k in BOTH}, {k: (sorted(e[k]) if isinstance(e[k], list) else e[k]) for k in BOTH})
    case.assertEqual((s["place"], len(s["bits_asked"]), len(s["bits_sent_back"])), (e["as_a_side_of_the_search_s_product"]["place"], e["bits_asked"], e["bits_sent_back"]))
    case.assertEqual([(w["write"], w["record"], w.get("kept")) for w in s["writes"]], [(row["write"], row["records"][2], row.get("kept")) for row in v["table"]])
    return s


class TheNames(unittest.TestCase):
    def test_the_step_and_its_sets(self):
        self.assertEqual((R.STEP, st.SEARCH_AGAIN, R.RUNS, R.SIDES, R.SETS), (18, 18, 2, ("low", "high"), {"bram_18_0": 0, "bram_18_1": 1}))
        self.assertNotIn(R.STEP, st.STEPS, "it is no step of the search's own program: that one stays as it was built")
        self.assertEqual(R.kind_of(0), "BRAM.18, the search made again, the low side — each bit of the gap asked with the cell turned over and then sent back, the same place of the "
                                       "frame after named; a last write with the bit that reads one sent other")
        self.assertEqual(R.kind_of(1), R.kind_of(0).replace("the low side", "the high side"))
        self.assertEqual((R.ASKED, R.SENT_BACK, R.LAST, R.KNOWN_BITS), ("asked", "sent back", "last", 2))
        self.assertEqual(R.STATES, ("before", "the two bits that have been asked before", "the other bits of the gap, and the last write"))
        for no_side in (2, -1, True, False, None, "0"):
            with self.assertRaisesRegex(ValueError, "a run is of the low side \\(0\\) or of the high side \\(1\\)"):
                R.kind_of(no_side)
            with self.assertRaisesRegex(ValueError, "there is no run .* of BRAM.18"):
                R.set_name(no_side)

    def test_the_order_of_the_bits_and_the_writes(self):
        bits = plan(0)["gap"]
        order, one = R.order_of(bits)
        self.assertEqual(([b["number"] for b in order], one["number"], [b["number"] for b in bits]), ([0, K] + but(0, K), K, ALL))
        todo = R.writes_of(bits)
        self.assertEqual([(t["write"], t["number"], t["what"]) for t in todo],
                         [(2 * i + j, k, what) for i, k in enumerate([0, K] + but(0, K)) for j, what in enumerate(("asked", "sent back"))] + [(64, K, "last")])
        self.assertEqual([(t["word"], t["bit"]) for t in todo], [(bits[t["number"]]["word"], bits[t["number"]]["bit"]) for t in todo])
        self.assertEqual((R.parts_of(65), R.parts_of(len(todo)), sum(R.parts_of(65))), ((0, 4, 61), (0, 4, 61), 65))
        zero = [dict(b, reads=0) for b in bits]
        for other, said in ((zero, "0 bits of the gap read one in the stored frame"), ([dict(b, reads=int(b["number"] in (K, K + 1))) for b in bits], "2 bits of the gap read one"),
                            ([dict(b, reads=int(b["number"] == 0)) for b in bits], "the first bit of the gap is the one that reads one")):
            with self.assertRaisesRegex(ValueError, said):
                R.writes_of(other)


class TheLists(unittest.TestCase):
    def test_the_plan_of_a_side(self):
        frames = X.frames()
        for side in (0, 1):
            p = plan(side)
            cell, stretch = st.cell_of_search(side, M.design(), M.census(), M.table())
            far = cell["address"]
            self.assertEqual((p["step"], p["run"], p["side"], p["kind"], p["content"]), (18, side, R.SIDES[side], R.kind_of(side), st.CONTENT[SEARCH]))
            self.assertEqual((p["cells"], p["stretch"], p["gap"], p["write"]), ([cell], stretch, st.gap_bits(stretch, frames[far]), [{"address": far, "next": far + 1}]),
                             "the frame, the cell and the gap are the search's own, by the search's own rule")
            self.assertEqual((len(p["gap"]), p["the_bit_that_reads_one"]["number"], p["order"], p["parts"]), (32, K, [0, K] + but(0, K), (0, 4, 61)))
            self.assertEqual(p["states"], [{"name": R.STATES[0], "writes": 0}, {"name": R.STATES[1], "writes": 4}, {"name": R.STATES[2], "writes": 61}])
            self.assertEqual((p["writes"], len(p["search"]), len(p["write_list"]), len(p["names"]), st4.n_writes(p["entries"])), (65, 65, 65, 65, 65))
            self.assertEqual((p["hdr"], p["records"], p["result_words"]), (64 + st4.FIXED_BLOCK + 2 * len(p["log"]), 2 + 2 * st4.REGS + 3 * len(p["reads"]) + st4.WRITE_RECORDS * 65,
                                                                         st4.result_words(3, len(p["reads"]), len(p["log"]), 65)))
            self.assertEqual((p["may_write"] & s4_block3.PL_WRITE_OTHER, p["reads"]), (s4_block3.PL_WRITE_OTHER, M.plan(SEARCH, side)["reads"]),
                             "it may send a bit other than it reads, and reads the column the search reads")
        self.assertEqual((plan(0)["cells"][0]["address"], plan(0)["gap"]), (plan(1)["cells"][0]["address"], plan(1)["gap"]), "both sides of one stretch: one frame, one gap")
        self.assertNotEqual(plan(0)["cells"][0]["name"], plan(1)["cells"][0]["name"])
        for no_side in (2, -1, None):
            with self.assertRaisesRegex(ValueError, "a run is of the low side \\(0\\) or of the high side \\(1\\)"):
                R.plan(no_side, M.design(), M.census(), M.table(), frames)
        far = plan(0)["cells"][0]["address"]
        with self.assertRaisesRegex(ValueError, "the read side did not store"):
            R.plan(0, M.design(), M.census(), M.table(), {f: v for f, v in frames.items() if f != far + 1})

    def test_the_write_block(self):
        for side in (0, 1):
            p = plan(side)
            cell, far = p["cells"][0], p["cells"][0]["address"]
            b, why = s4_block3.read(p["wblk"])
            turned = s4_block2.bit_of(cell["word"], cell["bit"])
            here = lambda t: s4_block2.bit_of(t["word"], t["bit"])               # noqa: E731
            there = lambda t: s4_block2.bit_of(FRAME + t["word"], t["bit"])      # noqa: E731
            self.assertEqual((why, b["form"], b["fars"], b["places"]), (None, 3, [far], [(far, cell["word"], 1 << cell["bit"])]), "one address is written and one bit may be turned over: the cell")
            words = sorted({g["word"] for g in p["gap"]})
            mask = lambda word: sum(1 << g["bit"] for g in p["gap"] if g["word"] == word)   # noqa: E731
            self.assertEqual(b["named"], [(far, cell["word"], 1 << cell["bit"])] + [(far, FRAME + word, mask(word)) for word in words],
                             "set down at reading C and not held: the cell, and the gap's places in the frame after")
            self.assertEqual(b["other"], [(far, word, mask(word)) for word in words], "what a write may send other than it reads: a bit of the gap of the frame written")
            self.assertEqual(b["entries"], [(far, st4.FLIP_NONE if t["what"] == "sent back" else turned) for t in p["search"]], "the cell is turned over by every write but those that send a bit back")
            self.assertEqual(b["names"], [(turned, here(t), there(t)) if t["what"] == "asked" else (here(t), there(t)) if t["what"] == "sent back" else (turned, here(t)) for t in p["search"]])
            self.assertEqual(b["sent_other"], [(here(t),) for t in p["search"]], "every write sends its own bit of the gap other than it reads, and no other")
            self.assertEqual((b["entries"], b["names"]), (p["write_list"], p["names"]))
            self.assertLessEqual(len(p["wblk"]), s4_block3.WORDS_MAX)

    def test_the_list_of_accesses(self):
        for side in (0, 1):
            p, s = plan(side), M.plan(SEARCH, side)
            self.assertEqual(R.accesses(M.design(), p["cells"][0], (0, s["writes"]), st.STATES), (s["entries"], s["held"], s["states"]),
                             "with its writes in two states it is the search's own list, entry for entry")
            marks = [st4.mark_write(e)[2] for e in range(65)]
            self.assertEqual([value for kind, _, value in p["entries"] if kind == A_MARK],
                             [MARK_FRAMES, MARK_END] + marks[:4] + [MARK_FRAMES, MARK_END] + marks[4:] + [MARK_FRAMES, MARK_END])
            self.assertEqual([h is None for h in p["held"]], [kind in (A_MARK, A_WRITE) for kind, _, _ in p["entries"]])
            first = next(i for i, (kind, _, value) in enumerate(p["entries"]) if kind == A_MARK and value == marks[0])
            self.assertEqual({kind for kind, _, _ in p["entries"][first:]}, {A_MARK, A_WRITE, A_READ}, "after the first write the prober compares nothing")
            self.assertGreater(sum(1 for kind, _, _ in p["entries"][:first] if kind == A_EXPECT), 8)
            self.assertEqual(sorted({h["state"] for h in p["held"] if h is not None}), [0, 1, 2])
            self.assertEqual([sorted({h["after_write"] for h in p["held"] if h is not None and h["state"] == k and h["after_write"] is not None}) for k in (0, 1, 2)],
                             [[], [0, 1, 2, 3], list(range(4, 65))])
            self.assertEqual(len(p["log"]), J.LOG_ACCESSES, "the made-up device's result has the layout of the board's")
        cell = plan(0)["cells"][0]
        for parts, names in (((1, 64), st.STATES), ((0, 0, 65), R.STATES), ((0, 65), R.STATES), ((0, 4, 61, 0), R.STATES + ("more",))):
            with self.assertRaisesRegex(ValueError, "the first state has no write and every other has some"):
                R.accesses(M.design(), cell, parts, names)

    def test_what_was_said_beforehand(self):
        self.assertEqual(R.said_beforehand(plan(0)), {
            "kept_with": [K], "the_last_write_kept": True, "the_cell_stands_turned_over_at_the_end": False,
            "the_first_bit_of_the_gap": {"after_it_is_asked": [1, 1], "after_it_is_sent_back": [0, 0]},
            "the_bit_that_reads_one": {"after_it_is_asked": [1, 1], "after_it_is_sent_back": [1, 1]},
            "bits_not_back": [], "bits_whose_write_is_not_counted": [], "every_reading_of_the_design_agrees_with_the_frames": True,
            "the_cell_reads_other_than_stored_in_each_state": [False, True, False], "bits_other_than_stored_beside_the_cell_in_each_state": [0, 0, 0]})
        self.assertEqual(R.said_beforehand(plan(1)), R.said_beforehand(plan(0)), "the same of both sides")
        self.assertEqual(R.said_beforehand(real(0))["kept_with"], [1], "on the board the bit of the gap that reads one is its second")

    def test_on_the_board_s_table(self):
        for side, (name, word, bit) in enumerate((("RAMB18_X2Y20", 0, 3), ("RAMB18_X2Y21", 6, 31))):
            p = real(side)
            c = p["cells"][0]
            self.assertEqual((c["name"], c["address"], c["word"], c["bit"], c["loaded"], p["write"]), (name, 0x00800274, word, bit, 0, [{"address": 0x00800274, "next": 0x00800275}]))
            self.assertEqual([(g["word"], g["bit"]) for g in p["gap"]], [(4, b) for b in range(16, 32)] + [(5, b) for b in range(16)])
            self.assertEqual(([g["number"] for g in p["gap"] if g["reads"]], p["order"]), ([1], [0, 1] + list(range(2, 32))))
            self.assertEqual((p["writes"], len(p["entries"]), len(p["log"]), len(p["reads"]), len(p["states"]), p["may_write"], p["records"], p["result_words"], p["hdr"]),
                             (65, 2151, J.LOG_ACCESSES, 43, 3, 0x80001010, 466, 227922, 64 + 16 + 2 * 2081))
            self.assertEqual(J.LOG_ACCESSES, 2081)

    def test_the_command_prints_the_runs(self):
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramr_states.py")], capture_output=True, text=True)
        lines = r.stdout.splitlines()
        self.assertEqual((r.returncode, len(lines)), (0, 4), r.stdout[-300:] + r.stderr[-300:])
        self.assertEqual(lines[0], "bram_18_0: 65 writes, 2151 entries (2081 accesses), 43 reads a state, 3 states, may write 0x80001010, 466 records, result 227922 words (911688 bytes)")
        self.assertEqual(lines[2], lines[0].replace("bram_18_0", "bram_18_1"))
        self.assertTrue(lines[1].startswith("  0x00800274: RAMB18_X2Y20 address 934 bit 0 (holds 0) at word 0 bit 3; the gap, in the run's order: 4/16, 4/17*, 4/18, "), lines[1])
        self.assertTrue(lines[3].startswith("  0x00800274: RAMB18_X2Y21 address 935 bit 10 (holds 0) at word 6 bit 31; the gap, in the run's order: 4/16, 4/17*, 4/18, "), lines[3])
        self.assertTrue(lines[1].endswith("5/14, 5/15  (* reads one)") and lines[1].count("*") == 2, lines[1])


class TheSets(unittest.TestCase):
    def setUp(self):
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)

    def test_the_sets_are_the_plans_of_the_runs(self):
        import s1a_run
        image = json.loads(s1a_run.STAGES["bram_16_0"]["expected"].read_text())
        for side in (0, 1):
            name, p = R.set_name(side), real(side)
            exp = json.loads(s1a_run.STAGES[name]["expected"].read_text())
            par = [int(w, 16) for w in exp["params"]]
            self.assertEqual((par[2], par[7], par[16], par[18], par[19], par[20], par[23], par[26]),
                             (10, 3, len(p["reads"]), len(p["entries"]), p["may_write"], p["writes"], 0, int(DESIGN["id"], 16)), name)
            self.assertEqual(([int(w, 16) for w in exp["list"]], [int(w, 16) for w in exp["acc"]], [int(w, 16) for w in exp["wblk"]], exp["records"], exp["result_words"]),
                             (s2_2_shares.list_words(p["reads"]), p["acc"], p["wblk"], p["records"], p["result_words"]), name)
            self.assertEqual((exp["pl_design"], exp["image_sha256"], exp["image_crc32"], exp["image_bytes"]),
                             (image["pl_design"], image["image_sha256"], image["image_crc32"], image["image_bytes"]), "the image and the design are the search's")
            self.assertEqual([par[k] for k in range(32) if k not in (7, 18, 19, 20)], [int(image["params"][k], 16) for k in range(32) if k not in (7, 18, 19, 20)],
                             "the parameters are the search's but for how many states, entries and writes there are, and what may be written")
            self.assertEqual(sorted(set(exp) ^ set(image)), [], "and the set has what a set of the search has, and nothing more")
            self.assertIn(f"BRAM.18, the search made again, the {R.SIDES[side]} side: under bram_b, the memories holding w0 — one cell of {p['cells'][0]['name']} and the 32 bits between "
                          "the cells of two memories in 0x00800274: each bit asked with the cell turned over and then sent back, 65 writes", exp["stage"])
            self.assertEqual(exp["console"], ["SM10 start", "SM10 end status=00000001 records=000001d2 anomalies=00000000 words=00037a52"])
            self.assertEqual(s1a_run.planned_words(s1a_run.set_of(name))[32:], s2_2_shares.list_words(p["reads"]) + p["acc"] + p["wblk"])

    def test_what_the_run_script_has_of_them(self):
        import s1a_run
        for side in (0, 1):
            name, layout = R.set_name(side), J.SETS[R.set_name(side)]
            entry = s1a_run.STAGES[name]
            self.assertIs(entry["judge"], layout)
            self.assertEqual({k: v for k, v in entry.items() if k not in ("judge", "expected", "taken")},
                             {k: v for k, v in s1a_run.STAGES[st.set_name(SEARCH, side)].items() if k not in ("judge", "expected")},
                             "a result is held to what the search's of that side is held to")
            self.assertEqual((entry["expected"], entry["taken"]), (ROOT / "build" / "prober" / f"expected_{name}.json", True))
            self.assertEqual((layout.step, layout.side, layout.RUN, layout.KIND, layout.LOG_ACCESSES, layout.HDR, layout.MAX_RECORDS),
                             (18, side, (SEARCH, side), R.kind_of(side), 2081, real(side)["hdr"], (s4_judge.RESULT_MAX_WORDS - real(side)["hdr"]) // s4_judge.REC))
            self.assertEqual((layout.REC, layout.HDR), (bramp_judge.SETS[st.set_name(SEARCH, side)].REC, 64 + 16 + 2 * 2081))
            self.assertEqual(s1a_run.known_for(name), s1a_run.known_for(st.set_name(SEARCH, side)))
            exp = s1a_run.set_of(name)
            self.assertEqual((exp["params"][23], exp["cor1"]["word"]), (s1a_run.known_for(name)["cor1_in_s4_0"][2:],) * 2)
        self.assertEqual(sorted(n for n, e in s1a_run.STAGES.items() if e.get("taken")), ["bram_18_0", "bram_18_1"])
        self.assertEqual(sorted(J.SETS), ["bram_18_0", "bram_18_1"])

    def test_the_run_script_makes_no_run_of_them(self):
        """The two runs were made as an experiment and are taken: the run script refuses the stage before it reads a
        set, a design or an image — as a dry run, and with no word at all."""
        for name in ("bram_18_0", "bram_18_1"):
            for more in (["--dry-run"], []):
                r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", name, *more], capture_output=True, text=True)
                self.assertEqual((r.returncode, r.stdout.strip()), (2, f"REFUSED: no run of {name} is made: its runs were made as an experiment on 2026-12-27 and are taken by "
                                                                       "host/bramr_chain.py (docs/bram_plan.md, section 60.4)"), r.stdout[-300:] + r.stderr[-300:])

    def test_it_judges_a_stored_result(self):
        import s1a_run
        import scratch_dirs
        r, v = clean(0)
        d = Path(scratch_dirs.mkdtemp(prefix="smjudgebramr_"))
        import struct
        (d / "result.bin").write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
        with mock.patch.object(sys, "argv", ["bramr_judge.py"]), mock.patch("builtins.print") as said:
            self.assertEqual((J.main(["bramr_judge.py"]), J.main(["bramr_judge.py", str(d / "result.bin"), "bram_16_0"])), (2, 2), "no set of this step: the text is printed")
            self.assertEqual(J.main(["bramr_judge.py", str(d / "none.bin"), "bram_18_0"]), 2)
            self.assertIn("the result cannot be read", said.call_args[0][0])
            (d / "odd.bin").write_bytes(b"\0" * 7)
            self.assertEqual(J.main(["bramr_judge.py", str(d / "odd.bin"), "bram_18_0"]), 2)
            self.assertEqual(said.call_args[0][0], "the result is not a whole number of words")
            with mock.patch.object(s1a_run, "known_for", lambda name: X.known()), mock.patch.object(s1a_run, "planned_words", lambda exp: r.planned), \
                    mock.patch.object(s1a_run, "set_of", lambda name: {}):
                self.assertEqual(J.main(["bramr_judge.py", str(d / "result.bin"), "bram_18_0"]), 0)
                self.assertEqual(json.loads(said.call_args[0][0]), json.loads(json.dumps(v)))
                self.assertEqual(J.main(["bramr_judge.py", str(d / "result.bin"), "bram_18_1"]), 1, "judged as the other side's it fails")


class TheScenarios(unittest.TestCase):
    """The eleven runs on the twin the experiment was rehearsed with."""

    def scenario(self, side: int, model: str, fixed: bool, kept_with: list[int], last: bool, turned: bool, keeps: list[int]) -> dict:
        r, v = clean(side, model, fixed)
        p = plan(side)
        self.assertEqual((r.status, r.violations), (1, []))
        e = v["search"]
        s = agree(self, side, r.words, v)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
        self.assertEqual((e["kept_with"], e["the_last_write_kept"], e["the_cell_stands_turned_over_at_the_end"], e["bits_that_keep_what_they_are_sent"]), (kept_with, last, turned, keeps))
        self.assertEqual((e["bits_not_back"], e["bits_whose_write_is_not_counted"], e["every_bit_asked_and_counted"], e["bits_that_show_in_the_frame_after"],
                          e["every_reading_of_the_design_agrees_with_the_frames"], e["writes_with_their_readings"], e["writes_planned"], e["bits_asked"], e["bits_sent_back"]),
                         ([], [], True, [], True, 65, 65, 32, 32))
        self.assertIs(e["as_said"], False, "the twin has no bit that reads in the frame after as well: no run on it is what was said beforehand of the board")
        self.assertEqual(e["as_a_side_of_the_search_s_product"], {"place": kept_with[0] if len(kept_with) == 1 else None, "kept_with": kept_with, "bits_of_the_gap": 32,
                                                                  "bits_of_the_gap_that_read_one": [K], "the_cell_stands_turned_over_at_the_end": turned})
        # by the raw words: every stream is the reading before it with the write's bit sent other, the cell where the write turns it over, and nothing else
        cell = (0, p["cells"][0]["word"], p["cells"][0]["bit"])
        self.assertEqual(len(s["writes"]), 65)
        for w, t in zip(s["writes"], p["search"]):
            own = (0, t["word"], t["bit"])
            self.assertEqual((w["write"], w["sent_other_than_read"], w["turned"], w["asked"], w["sent_other_elsewhere"], w["reading_b_is_reading_a"]),
                             (t["write"], sorted([own] + ([cell] if t["what"] != "sent back" else [])), t["what"] != "sent back", [t["number"]], [], True), t)
            self.assertLessEqual(set(w["read_other_than_sent"]), {own, cell}, "on the twin a reading after a write is other than what was sent in the cell and in the write's own bit, and nowhere else")
            self.assertEqual(cell in w["read_other_than_sent"], w.get("kept") is False, t)
        self.assertEqual(s["kept"], sorted([2 * p["order"].index(k) for k in kept_with] + ([64] if last else [])), "the writes that turned the cell over and were kept, by the raw words")
        self.assertEqual(len(s["kept"]) + len(s["not_kept"]), 33)
        return v

    def test_as_the_board_showed_on_each_side(self):
        """1 and 2: the bit that reads one, sent as zero, lets the cell keep its write; a bit of the gap keeps what it is sent."""
        for side in (0, 1):
            v = self.scenario(side, "as found", False, [K], True, False, but(K))
            self.assertEqual((v["run"]["step"], v["run"]["run"], v["run"]["side"], v["run"]["kind"], v["search"]["name"], v["search"]["side"]),
                             ("BRAM.18", side, R.SIDES[side], R.kind_of(side), "BRAM.18", R.SIDES[side]))
            self.assertEqual((v["run"]["states"], v["run"]["writes"], v["run"]["went_through"], v["run"]["content"]), (list(R.STATES), 65, True, "w0"))
            self.assertIs(v["bit_5"]["as_the_frames_read_say"], True)

    def test_every_bit_of_the_gap_reads_the_same_whatever_it_is_sent(self):
        """3: no bit of the gap keeps what it is sent, and the answer is the same."""
        self.scenario(0, "as found", True, [K], True, False, [])

    def test_a_memory_behind_a_bit_of_its_own(self):
        """4: the high side behind another bit: that one is its place; the last write is not kept and the cell ends turned over."""
        self.scenario(1, "its own", False, [K + 3], False, True, but(K, K + 3))

    def test_a_memory_behind_two_bits(self):
        """5: no bit alone lets a cell of the high side keep a write: no place."""
        self.scenario(1, "two", False, [], False, False, but(K, K + 3))

    def test_no_bit_needed(self):
        """6: every write is kept: thirty-two bits, and so no place."""
        self.scenario(0, "none", False, ALL, True, True, but(K))

    def test_kept_unless_one_bit_is_sent_other(self):
        """7: kept with every bit but one: thirty-one bits, and so no place."""
        self.scenario(0, "all but one", False, but(K + 3), True, False, but(K, K + 3))

    def test_a_run_that_stops(self):
        """8 to 11: a bit that no entry names changes with a write, or a transfer ends with an error bit: the prober
        stops there, the judge fails the run, and neither it nor the second reader gives a place."""
        for side, fault, status, made, said in ((0, "wnext@1", 0xb42, 1, "the run did not complete: status 0xb42 (reading C was not what was sent)"),
                                                (0, "wother@6", 0xb42, 6, "the run did not complete: status 0xb42 (reading C was not what was sent)"),
                                                (0, "werr@9", 0x221, 9, "the run did not complete: status 0x221"),
                                                (1, "wnext@65", 0xb42, 65, "the run did not complete: status 0xb42 (reading C was not what was sent)")):
            r = X.run(side, fault=fault)
            v = judged(side, r)
            s = second(side, r.words)
            self.assertEqual((r.status, len(s["writes"]), v["verdict"], has(v, said), s["place"], s["every_bit_asked_and_counted"]), (status, made, "FAIL", True, None, False), fault)
            self.assertEqual((v["run"]["went_through"], v["search"]["every_bit_asked_and_counted"], v["search"]["as_a_side_of_the_search_s_product"]["place"], v["search"]["as_said"]),
                             (False, False, None, False), fault)
        r = X.run(1, fault="wnext@65")                       # all its writes were made, and all but the last are whole: what it found before it stopped is told, and is no answer
        self.assertEqual((judged(1, r)["search"]["kept_with"], second(1, r.words)["kept_with"]), ([K], [K]))


class WhatTheTwinCannotDo(unittest.TestCase):
    """The rehearsal's lines 12 and 13: what the board showed and the twin has not, put into the words of a clean run."""

    def test_a_bit_that_shows_in_the_frame_after(self):
        """As the board showed on 2026-12-27 of the first bit of its gap. The run is then what was said beforehand."""
        r, clean_v = clean(0)
        words = X.shown_in_the_frame_after(0)
        v = judged(0, r, words)
        e = v["search"]
        s = agree(self, 0, words, v)
        self.assertEqual((v["verdict"], v["problems"], e["as_said"], e["bits_that_show_in_the_frame_after"], e["every_bit_asked_and_counted"]), ("PASS", [], True, [0], True))
        self.assertEqual({k: e[k] for k in e["said_beforehand"]}, R.said_beforehand(plan(0)))
        self.assertEqual(e["said_beforehand"], R.said_beforehand(plan(0)))
        self.assertEqual((e["as_a_side_of_the_search_s_product"]["place"], s["place"], s["bits_that_show_in_the_frame_after"]), (K, K, [0]))
        self.assertEqual((e["the_first_bit_of_the_gap"], e["the_bit_that_reads_one"]), ({"after_it_is_asked": [1, 1], "after_it_is_sent_back": [0, 0]},
                                                                                         {"after_it_is_asked": [1, 1], "after_it_is_sent_back": [1, 1]}))
        self.assertEqual((clean_v["search"]["the_first_bit_of_the_gap"], clean_v["search"]["as_said"]), ({"after_it_is_asked": [1, 0], "after_it_is_sent_back": [0, 0]}, False),
                         "and without the change the run is not what was said: on the twin the bit reads in its own frame alone")
        first = v["table"][0]
        self.assertEqual((first["what"], first["bit_of_the_gap"], first["the_bit"], first["kept"], first["counted"], first["the_gap_as_stored_before"], first["the_gap_as_stored_after"]),
                         ("asked", 0, {"read_before": [0, 0], "sent": [1, 0], "read_after": [1, 1]}, False, True, True, False))

    def test_a_bit_that_does_not_go_back(self):
        """A bit that reads one after its second write, and from then on: every write that turns the cell over after it
        went out with the gap other than stored, none of them counts, and the side has no place."""
        r, _ = clean(0)
        p = plan(0)
        words, m = X.not_back(0)
        v = judged(0, r, words)
        e = v["search"]
        s = agree(self, 0, words, v)
        self.assertEqual((m, p["order"][10], p["order"][11:]), (10, 10, list(range(11, 32))))
        self.assertEqual((v["verdict"], v["problems"], e["bits_not_back"], e["bits_whose_write_is_not_counted"], e["kept_with"], e["the_last_write_kept"], e["as_said"],
                          e["every_bit_asked_and_counted"], e["as_a_side_of_the_search_s_product"]["place"]), ("PASS", [], [m], p["order"][11:], [K], None, False, False, None))
        self.assertEqual((s["place"], s["bits_not_back"], s["kept_with"], s["the_last_write_kept"]), (None, [m], [K], None))
        mw, mb = X.gap(0)[m]
        last_state = v["frames"]["by_state"][-1]
        self.assertEqual((last_state["bits_other_than_stored_beside_the_cell"], [(x["word"], x["bit"], x["of_the_gap"], x["frames"]) for x in last_state["places"]]), (1, [(mw, mb, m, 1)]))
        rows = {row["write"]: row for row in v["table"]}
        self.assertEqual([(rows[w]["what"], rows[w]["counted"], rows[w]["the_gap_as_stored_before"]) for w in (20, 22, 64)],
                         [("asked", True, True), ("asked", False, False), ("last", False, False)], "the write that asked it counts; the next that turns the cell over, and the last, do not")
        self.assertNotIn("counted", rows[21], "a write that sends a bit back turns no cell over, and is no answer to be counted")

    def test_which_writes_count(self):
        """Section 57.3 of the plan, on three runs changed otherwise: a write that turned the cell over and was kept is
        no answer where it does not count; the last write counts for itself; and the gap is held in both frames."""
        r, _ = clean(0)
        p = plan(0)
        # the first bit of the gap does not go back: the write that asks the bit that reads one is kept, and does not count
        words, m = X.not_back(0, nth=0)
        v = judged(0, r, words)
        e = v["search"]
        s = agree(self, 0, words, v)
        rows = {row["write"]: row for row in v["table"]}
        self.assertEqual((m, v["verdict"], v["problems"], (rows[2]["what"], rows[2]["bit_of_the_gap"], rows[2]["kept"], rows[2]["counted"])), (0, "PASS", [], ("asked", K, True, False)))
        self.assertEqual((e["kept_with"], e["bits_whose_write_is_not_counted"], e["the_last_write_kept"], e["every_bit_asked_and_counted"], e["as_a_side_of_the_search_s_product"]["place"]),
                         ([], p["order"][1:], None, False, None))
        self.assertEqual((s["kept_with"], s["place"], 2 in s["kept"]), ([], None, True), "by the raw words too: kept, and no answer")
        self.assertEqual([x["bits_other_than_stored_beside_the_cell"] for x in v["frames"]["by_state"]], [0, 1, 1], "it reads one in the frames of both states after it")
        # the last bit asked does not go back: every write that asked a bit counts, and the last write does not
        words, m = X.not_back(0, nth=31)
        v = judged(0, r, words)
        e = v["search"]
        s = agree(self, 0, words, v)
        rows = {row["write"]: row for row in v["table"]}
        self.assertEqual((m, v["verdict"], v["problems"], (rows[62]["counted"], rows[64]["what"], rows[64]["kept"], rows[64]["counted"])), (p["order"][31], "PASS", [], (True, "last", True, False)))
        self.assertEqual((e["kept_with"], e["bits_whose_write_is_not_counted"], e["the_last_write_kept"], e["every_bit_asked_and_counted"], e["as_a_side_of_the_search_s_product"]["place"]),
                         ([K], [], None, False, None), "one bit alone lets the cell keep its write, and the side has no place: the last write went out with the gap other than stored")
        self.assertEqual((s["kept_with"], s["place"], s["every_bit_asked_and_counted"]), ([K], None, False))
        # a bit that shows in the frame after and does not go back there: the gap of the frame written is as stored before every write, and that of the frame after is not
        words, m = X.not_back(0, nth=10, frame=1)
        v = judged(0, r, words)
        e = v["search"]
        s = agree(self, 0, words, v)
        rows = {row["write"]: row for row in v["table"]}
        self.assertEqual((m, v["verdict"], v["problems"]), (p["order"][10], "PASS", []))
        self.assertEqual((rows[22]["the_gap"]["read_before"][0], rows[22]["the_gap"]["read_before"][1], rows[22]["the_gap_as_stored_before"], rows[22]["counted"], rows[20]["counted"]),
                         (f"{1 << K:#010x}", f"{1 << K | 1 << m:#010x}", False, False, True))
        self.assertEqual((e["bits_that_show_in_the_frame_after"], e["bits_not_back"], e["bits_whose_write_is_not_counted"], e["kept_with"], e["every_bit_asked_and_counted"],
                          e["as_a_side_of_the_search_s_product"]["place"]), ([m], [m], p["order"][11:], [K], False, None))
        self.assertEqual((s["place"], s["bits_whose_write_is_not_counted"]), (None, sorted(p["order"][11:])))


class WhatTheJudgeHolds(unittest.TestCase):
    """The rehearsal's lines J1 to J7: a run of this step that the judge must fail."""

    def fails(self, words, *must_say: str, by=None) -> dict:
        r, _ = clean(0)
        v = judged(0, r, words) if by is None else by(list(r.words), X.known(), r.planned)
        self.assertEqual((v["verdict"], [m for m in must_say if not has(v, m)]), ("FAIL", []), v["problems"][:3])
        return v

    def changed(self):
        r, _ = clean(0)
        return r, list(r.words), X.record_of(0, r.words)

    def test_a_run_held_to_another_plan(self):
        """J1 and J2: held to the search's plan, and to this step's plan for the other side."""
        self.fails(None, by=lambda ws, kn, pl: bramp_judge.judge_run(ws, kn, pl, SEARCH, 0))
        self.fails(None, "the list of accesses is not the one the search made again has for this side",
                   "the write block is not the one the search made again has for this side", by=lambda ws, kn, pl: J.judge(ws, kn, pl, 1))
        r, v = M.clean(SEARCH, 0)
        self.assertEqual((v["verdict"], J.judge(list(r.words), X.known(), r.planned, 0)["verdict"]), ("PASS", "FAIL"), "and a run of the search is no run of this step")

    def test_a_stream_with_another_bit_sent_other(self):
        """J3: the first stream with another bit of the gap sent other than it reads."""
        r, words, rec = self.changed()
        gw, gb = X.gap(0)[9]
        words[X.sent_at(r.hb, rec[0], 0, gw)] ^= 1 << gb
        self.fails(words, "A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE")

    def test_a_frame_before_any_write(self):
        """J4: a frame of the state before any write with a bit of the gap as one."""
        r, words, _ = self.changed()
        bw, bb = X.gap(0)[0]
        first_read = next(k for k in range(r.words[3]) if r.words[r.hb + X.REC * k + 1] == 0 and r.words[r.hb + X.REC * k + 15] < 0x100 and r.words[r.hb + X.REC * k + 12] == 0)
        words[X.at(r.hb, first_read, 0, bw)] ^= 1 << bb
        self.fails(words, "state 0: before any write 1 bit(s) read other than the read side stored them")

    def test_a_bit_no_entry_names_at_reading_c(self):
        """J5: reading C of the first write with a bit of the frame after that no entry names read other."""
        r, words, rec = self.changed()
        bw, _ = X.gap(0)[0]
        words[X.at(r.hb, rec[0] + 1, 1, bw + 1)] ^= 1 << 31
        self.fails(words)

    def test_reading_a_other_than_the_write_before_left_it(self):
        """J6: a write whose readings and stream all have a bit otherwise than the write before left it."""
        r, words, rec = self.changed()
        for record in (rec[10] - 2, rec[10] - 1, rec[10] + 1):
            words[X.at(r.hb, record, 0, 50)] ^= 1
        words[X.sent_at(r.hb, rec[10], 0, 50)] ^= 1
        self.fails(words, "write 10: reading A (record ", "other than reading C of the write before left it in 1 bit(s), word 50 bit 0 the first")

    def test_the_cell_in_a_state_s_frames(self):
        """J7: the cell as stored in the frames of the state in which the writes left it turned over."""
        r, words, _ = self.changed()
        p = plan(0)
        far, cell = p["write"][0]["address"], p["cells"][0]
        for k in range(r.words[3]):
            o = r.hb + X.REC * k
            if r.words[o + 1] == 0 and r.words[o + 15] < 0x100 and r.words[o + 12] == 1:
                for j in range(r.words[o + 14]):
                    if r.words[o] + j == far:
                        words[X.at(r.hb, k, j, cell["word"])] ^= 1 << cell["bit"]
        self.fails(words, "state 1: the cell reads as the read side stored it; the writes before the state's frames left it turned over")


class OnThePretendBoard(unittest.TestCase):
    """The rehearsal's lines B1 to B3: the run script's own path, the step's set and judge in the place of the
    search's — how the experiment's two runs were made."""

    def test_the_run_script_s_own_path(self):
        import s1a_run
        for side, model, fault, want, kept in ((0, "as found", "", "PASS", [K]), (1, "its own", "", "PASS", [K + 3]), (0, "as found", "wnext@3", "FAIL", None)):
            rec, out = X.stored_run(side, model, fault)
            v = json.loads((out / "verdict.json").read_text())
            s = second(side, s4_judge.load(out / "result.bin"))
            self.assertEqual((rec["verdict"], v["verdict"], rec["stage"], rec["result_layout"]), (want, want, f"bram_16_{side}", f"bram_16_{side}"), rec["problems"])
            self.assertEqual((v["run"]["step"], v["run"]["run"]), ("BRAM.18", side), "judged by this step's judge, in the place of the search's")
            if want == "PASS":
                e = v["search"]
                self.assertEqual((rec["problems"], v["problems"], e["writes_with_their_readings"], e["kept_with"], e["side"], s["kept_with"], s["place"]),
                                 ([], [], 65, kept, R.SIDES[side], kept, kept[0]))
            else:
                self.assertEqual((s["status"], len(s["writes"]), rec["return_code"], s["place"]), (0xb42, 3, "0xb42", None))
        self.assertIs(s1a_run.STAGES["bram_16_0"]["judge"], bramp_judge.SETS["bram_16_0"], "and the search's own judge is back in its place")


if __name__ == "__main__":
    unittest.main()
