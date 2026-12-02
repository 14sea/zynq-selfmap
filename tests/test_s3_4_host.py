"""S3.4 on the host, part 1: where the flip-flops of the design s3b show — docs/s3_plan.md, sections 41 to 45.

A run is of stage 9, the image as it is, the design s3b: one share of block type 0 read seven times — as loaded, and
after each of six captures. The device here is made up (tests/s3_4_made_up.py): 55 frames of block type 0 in six
columns, three shares with ten reads a run. Where a flip-flop of the design shows in it is whatever a test says (the
twin's SM_DMAP); nothing here says where one lies on the device."""
from __future__ import annotations

import ast
import contextlib
import io
import json
import re
import struct
import subprocess
import sys
import unittest
import unittest.mock
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s3_2_states as st32  # noqa: E402
import s3_4_chain  # noqa: E402
import s3_4_judge  # noqa: E402
import s3_4_made_up as M  # noqa: E402
import s3_4_predict  # noqa: E402
import s3_4_states as st  # noqa: E402
import s3_4f_judge  # noqa: E402
import s3_4w_judge  # noqa: E402
import scratch_dirs  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
from s3_4_made_up import CTL0, DESIGN, ID, KNOWN, SITES, d_map, planned, run34, where  # noqa: E402
from test_s2_host import has  # noqa: E402
from test_s3_1_host import pl_accesses, verdict, words_of  # noqa: E402

CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
PL = 0x40000000
COUNT, STOP, PROBES, NONE, CAPTURE, COUNTS = 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C
AS_LOADED = 0x001F00FF                                   # what PROBES reads of the initial values: this file's own reckoning below
UPPER = [p for p in range(st.PROBES) if M.XY[p // 8][1] >= 50]      # the probes of the rows 50 to 99: the second share of the made-up device
LOWER = [p for p in range(st.PROBES) if M.XY[p // 8][1] < 50]       # and of the rows 0 to 49: the third


def reads_of(held: list[int]) -> int:
    """What PROBES reads when the sites hold these: written here again."""
    out = 0
    for k in range(8):
        column = [h >> k & 1 for h in held]
        out |= (1 if any(column) else 0) << k | (1 if all(column) else 0) << 8 + k | (sum(column) & 1) << 16 + k
    return out


def initial(p: int) -> int:
    return SITES[p // 8][1] >> (p % 8) & 1


class TheSetsAndTheRunScript(unittest.TestCase):
    def test_the_sets_and_the_judges_numbers(self) -> None:
        H9.prepared()
        built = json.loads((ROOT / "pl" / "s3b" / "build.json").read_text())["bitstream"]
        e32 = json.loads(s1a_run.STAGES["s3_2"]["expected"].read_text())
        for name, kind, judge, module in (("s3_4f", "find", s3_4_judge.judge_find, s3_4f_judge), ("s3_4w", "tell", s3_4_judge.judge_which, s3_4w_judge)):
            with self.subTest(name):
                e = json.loads(s1a_run.STAGES[name]["expected"].read_text())
                self.assertEqual([i for i in range(32) if e["params"][i] != e32["params"][i]], [26], "the set of S3.2, but for the design's identification")
                self.assertEqual((int(e["params"][26], 16), int(e["params"][1], 16), int(e["params"][2], 16), int(e["params"][5], 16)), (ID, 1, 9, 0xB99))
                self.assertEqual(ID, 0x53334231)
                self.assertEqual((e["pl_design"]["sha256"], e["pl_design"]["bytes"], e["pl_design"]["card_name"], e["pl_design"]["file"], e["image_sha256"]),
                                 (built["sha256"], built["bytes"], "s3b.bit", "build/pl/s3b.bit", e32["image_sha256"]), "the design as built, and no new image")
                self.assertNotIn("list", e); self.assertNotIn("acc", e)
                self.assertEqual((s1a_run.PLANS_AT_RUN_TIME[name], s1a_run.PLANNED_BY[name], s1a_run.STAGES[name]["judge"], s1a_run.STAGES[name]["known"]),
                                 (kind, st, module, ROOT / "pl" / "s3b" / "design.json"))
                self.assertIs(module.judge, judge)
                self.assertEqual((module.KIND, module.SET, s3_4_judge.SETS[kind]), (kind, name, name))
        self.assertEqual((st.FIND, st.WHICH), ("find", "tell"))
        self.assertNotIn(st.WHICH, s1a_run.ONE_RUN, "a run of part 2 is one of several; S3.3's one run has another name")
        self.assertEqual(s1a_run.STAGES["s3_4f"]["chain_before"], s1a_run.STAGES["s3_2"]["chain_before"], "part 1's first run is held to the CTL0 of S2.2's runs, as S3.2's was")
        self.assertEqual((s1a_run.STAGES["s3_4w"]["candidates"], s1a_run.STAGES["s3_4w"]["chain_of_s3_4_part_1"]), (st.CANDIDATES, st.CHAIN_OF_PART_1))
        self.assertEqual(st.CHAIN_OF_PART_1.parent, st.CANDIDATES.parent)
        x = s1a_run.with_plan("s3_4f", json.loads(s1a_run.STAGES["s3_4f"]["expected"].read_text()), 18)
        self.assertEqual((x["plan"], x["records"], x["result_words"]),
                         ({"kind": "find", "share": 18, "states": 7, "entries": 81, "accesses": 68, "reads": 48, "frames": 144, "first": "0x00401a00", "last": "0x00401ba9"},
                          4 + 7 * 48, 216 + (4 + 7 * 48) * 480))
        self.assertEqual([int(x["params"][i], 16) for i in (7, 16, 18, 19)], [7, 48, 81, 0x01011000])
        # the judges' own numbers for the layouts are the plans', and no plan is made when a judge is loaded
        design = json.loads(st.DESIGN.read_text())
        for kind, module, hdr in ((st.FIND, s3_4f_judge, 216), (st.WHICH, s3_4w_judge, 1368)):
            log = st.st9.planned_log(st.entries(st.states(kind, design), design), design)
            self.assertEqual((s3_4_judge.LOG_ACCESSES[kind], module.HDR, module.REC, module.STAGE, module.MAX_RECORDS),
                             (len(log), 64 + 16 + 2 * len(log), 480, 9, (262144 - hdr) // 480))
            self.assertEqual(module.HDR, hdr)
        for module in ("s3_4_judge.py", "s3_4f_judge.py", "s3_4w_judge.py", "s3_4_chain.py", "s3_4_chain2.py", "s3_4_rule.py", "s3_4_predict.py"):
            loaded = [n for n in ast.walk(ast.parse((ROOT / "host" / module).read_text())) if isinstance(n, ast.Assign) and n.col_offset == 0
                      and any(w in ast.unparse(n.value) for w in ("plan(", "shares(", "read_text(", "entries("))]
            self.assertEqual(loaded, [], f"{module}: nothing of the design or the census is read when it is loaded")
        layouts: dict = {}
        for name, m in s1a_run.STAGES.items():
            layouts.setdefault((m["judge"].HDR, m["judge"].REC), []).append(name)
        self.assertEqual(sorted(layouts[(216, 480)]), ["s3_2", "s3_4f"], "part 1's list of accesses is S3.2's, entry for entry: one layout — and the design's "
                         "identification, which the stage's judge holds a result to, tells the two apart")
        self.assertEqual(layouts[(1368, 480)], ["s3_4w"], "no other stage's result can be taken for one of part 2")

    def test_the_run_script_wants_a_share(self) -> None:
        H9.prepared()
        out = Path(scratch_dirs.mkdtemp(prefix="smdry34_")) / "run"
        for stage, args, code, says in (("s3_4f", ["--share", "3"], 0, "part 1, share 3: 7 states, 81 entries in the list of accesses, 70 reads a state"),
                                        ("s3_4f", [], 2, "REFUSED: a run of part 1 is of one share of the census's addresses (--share)"),
                                        ("s3_4f", ["--share", "19"], 2, "REFUSED: a run of S3.4 of the kind 'find' is of one share of 19: which?")):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", stage, *args, "--out", str(out), "--dry-run"], capture_output=True, text=True)
            self.assertEqual(p.returncode, code, p.stdout + p.stderr)
            self.assertIn(says, p.stdout)
        self.assertFalse(out.exists(), "a dry run makes nothing")
        x = s1a_run.with_plan("s3_4w", json.loads(s1a_run.STAGES["s3_4w"]["expected"].read_text()), 1, dict(KNOWN, candidates=M.candidates()))
        self.assertEqual((x["plan"]["kind"], x["plan"]["share"], x["plan"]["states"], x["plan"]["accesses"], x["plan"]["reads"]), ("tell", 1, 71, 644, 3))
        with self.assertRaisesRegex(ValueError, r"a run of part 2 is of one share of the reads of part 1's places \(--share\)"):
            s1a_run.with_plan("s3_4w", json.loads(s1a_run.STAGES["s3_4w"]["expected"].read_text()), None, dict(KNOWN, candidates=M.candidates()))
        # and the dry run of part 2 says which run it is (the mutants of 59c249a: it was said to be one of the singles), on the made-up device
        buf = io.StringIO()
        with unittest.mock.patch.object(s1a_run, "known_for", lambda stage: dict(KNOWN, candidates=M.candidates(), ctl0_in_part_1=CTL0)), \
                unittest.mock.patch.object(sys, "argv", ["s1a_run.py", "--stage", "s3_4w", "--share", "1", "--out", str(out), "--dry-run"]), contextlib.redirect_stdout(buf):
            rc = s1a_run.main()
        self.assertEqual(rc, 0, buf.getvalue())
        self.assertIn("stage s3_4w, part 2, share 1: 71 states, 785 entries in the list of accesses, 3 reads a state, 0x00000b89 .. 0x00000b91", buf.getvalue())
        self.assertEqual((x["plan"]["entries"], x["plan"]["first"], x["plan"]["last"]), (785, "0x00000b89", "0x00000b91"), "what the plan of that run has")
        self.assertNotIn("singles", buf.getvalue())
        self.assertFalse(out.exists(), "a dry run makes nothing")

    def test_what_ctl0_read_in_part_1_is_taken_from_its_chain_s_own_file(self) -> None:
        good = {"step": "s3_4, part 1", "state": "complete", "closing": {"ctl0": ["0x00000501"]}}
        self.assertEqual(st.ctl0_in_part_1(good), "0x00000501")
        self.assertEqual((st.STEP_OF_PART_1, s3_4_chain.STEP), ("s3_4, part 1", "s3_4, part 1"))
        for name, chain, says in (("of S3.2", dict(good, step="s3_2"), "not given as a complete chain of that part"),
                                  ("halted", dict(good, state="halted"), "not given as a complete chain of that part"),
                                  ("go on", dict(good, state="go on"), "not given as a complete chain"), ("a list", [good], "not given as a complete chain"),
                                  ("no closing", {k: v for k, v in good.items() if k != "closing"}, "does not have one value of CTL0: None"),
                                  ("two values", dict(good, closing={"ctl0": ["0x00000501", "0x00000d01"]}), "does not have one value of CTL0"),
                                  ("no value", dict(good, closing={"ctl0": []}), "does not have one value of CTL0"),
                                  ("a number", dict(good, closing={"ctl0": [0x501]}), "does not have one value of CTL0"),
                                  ("not a word", dict(good, closing={"ctl0": ["0x501"]}), "does not have one value of CTL0")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, says):
                    st.ctl0_in_part_1(chain)


class ARun(unittest.TestCase):
    made: dict = {}

    def clean(self, share: int):
        if share not in ARun.made:
            rec, u, out, exp = run34(st.FIND, share)
            ARun.made[share] = (rec, u, out, exp, words_of(out), planned(exp))
        return ARun.made[share]

    def judged(self, share: int = 1, words=None, plan=None, known=KNOWN):
        rec, u, out, exp, w, p = self.clean(share)
        return s3_4_judge.judge_find(list(w) if words is None else words, known, list(p) if plan is None else plan)

    def log(self, share: int = 1) -> list[tuple[int, int]]:
        w = self.clean(share)[4]
        return [(w[80 + 2 * i], w[81 + 2 * i]) for i in range(68)]

    def walked(self, log) -> tuple[dict, list[str]]:
        said: list[str] = []
        return s3_4_judge.the_log(log, st.registers(DESIGN), DESIGN, said.append), said

    def test_the_share_with_the_upper_rows(self) -> None:
        rec, u, out, exp, w, p = self.clean(1)
        self.assertEqual((rec["verdict"], rec["problems"], rec["judge"], rec["plan"]["share"], rec["pl_source"]), ("PASS", [], "PASS", 1, "card"))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], len(v["records"])), ("PASS", [], 4 + 7 * 10))
        self.assertEqual(v["run"], {"kind": "find", "share": 1, "states": [s["name"] for s in st.states(st.FIND, DESIGN)], "went_through": True})
        self.assertEqual([s["name"] for s in st.states(st.FIND, DESIGN)], [s["name"] for s in st32.states(json.loads((ROOT / "pl" / "s3a" / "design.json").read_text()))])
        self.assertEqual([l for l in u.twin_lines if l.startswith("VIOLATION")], [])
        acc = pl_accesses(u)
        self.assertEqual(len(acc), 68)
        self.assertEqual([x for x in acc if x[0] == "W"], [("W", STOP, 1)] + [x for b in (0x00, 0x00, 0xFF, 0xFF, 0x00, 0x00) for x in (("W", PROBES, b), ("W", CAPTURE, 1))] + [("W", STOP, 0)],
                         "a write of PROBES is the operation BYTE: the byte for every site's eight")
        pl = v["pl"]
        self.assertEqual((pl["accesses"], pl["code"], pl["id"], pl["operations"], pl["states_gone_through"]), (68, "0x0", "0x53334231", 6, 7))
        self.assertEqual([(c["word"], c["stop"]) for c in pl["captures"]], [("0x0000", 1), ("0x0000", 1), ("0x00ff", 1), ("0x00ff", 1), ("0x0000", 1), ("0x0000", 1)])
        self.assertEqual(AS_LOADED, reads_of([init for _, init in SITES]))
        self.assertEqual(pl["probes_read"], [f"{AS_LOADED:#010x}"] * 2 + [f"{x:#010x}" for x in (0, 0, 0xFFFF, 0xFFFF, 0, 0) for _ in range(3)],
                         "all one: the OR and the AND at every position, and the parity of 222 ones is zero")
        self.assertEqual((len(pl["counter"]["ran"]), pl["counter"]["stood_across_a_capture"]), (2, 6))
        self.assertEqual(v["registers"]["CTL0"]["value"], CTL0)
        self.assertEqual(v["reference_frame"], {"same_first_and_last": True, "bits_that_differ": 0})
        f = v["finding"]
        self.assertEqual((f["frames"], len(UPPER), len(LOWER)), (30, 880, 896))
        self.assertEqual(f["bits"], {"untouched": 30 * 101 * 32 - 880, "changed": 0, "candidate": 0, "candidate_inverted": 880, "restless": 0, "none": 0})
        self.assertEqual(where(v, "candidates"), sorted(M.at(p) for p in UPPER))
        by_place = {(int(e["far"], 16), e["word"], e["bit"]): e for e in f["candidates"]}
        for p in UPPER:
            e = by_place[M.at(p)]
            self.assertEqual((e["inverted"], e["as_loaded"]), (True, initial(p) ^ 1), f"probe {p}: as loaded its place shows its initial value, in the place's sense")
        self.assertEqual((f["changed"], f["restless"], f["none"]), ([], [], []))
        self.assertNotIn("probe", json.dumps(f["candidates"]), "which probe a place follows is not said")

    def test_the_lower_rows_and_places_shown_as_they_are(self) -> None:
        rec, u, out, exp, w, p = self.clean(2)
        v = verdict(out)
        self.assertEqual((v["verdict"], v["run"]["share"], v["finding"]["frames"], v["finding"]["bits"]["candidate_inverted"]), ("PASS", 2, 8, 896))
        self.assertEqual(where(v, "candidates"), sorted(M.at(p) for p in LOWER))
        direct = set(LOWER[::3])
        rec, u, out, exp = run34(st.FIND, 2, cells=d_map(as_it_is=direct))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["finding"]["bits"]["candidate"], v["finding"]["bits"]["candidate_inverted"]), ("PASS", len(direct), 896 - len(direct)))
        by_place = {(int(e["far"], 16), e["word"], e["bit"]): e for e in v["finding"]["candidates"]}
        for p in LOWER:
            e = by_place[M.at(p)]
            self.assertEqual((e["inverted"], e["as_loaded"]), (p not in direct, initial(p) ^ int(p not in direct)), p)

    def test_the_other_flip_flops_of_the_design(self) -> None:
        rec, u, out, exp, w, p = self.clean(0)
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], v["run"]["share"]), ("PASS", [], 0))
        f = v["finding"]
        log = self.log(0)
        count_at_the_captures = {value for i, (addr, value) in enumerate(log) if addr == (PL | COUNT) and i + 1 < 68 and log[i + 1][0] == (PL | CAPTURE | 1)}
        self.assertEqual(len(count_at_the_captures), 1, "the stopped counter is one word at every capture")
        count = count_at_the_captures.pop()
        ones = [b for b in range(4) if count >> b & 1]
        self.assertEqual(where(v, "changed"), sorted([(0xA01, 3, 7)] + [(0xA80, 1, b) for b in ones]), "the stop, and the bits of the stopped counter that are one")
        self.assertEqual(where(v, "restless"), sorted([(0xB00, 2, 1 + b) for b in range(3)] + [(0xB03, 4, b) for b in range(3)]), "the two counts")
        for far, readings in (("0x00000b00", {1: "0101010", 2: "0011001", 3: "0000111"}), ("0x00000b03", {0: "0101010", 1: "0011001", 2: "0000111"})):
            self.assertEqual({e["bit"]: e["readings"] for e in f["restless"] if e["far"] == far}, readings,
                             "the count of operations and the count of pulses go 1 to 6: every bit of either differs between the two captures of some level")
        self.assertEqual((f["bits"]["candidate"], f["bits"]["candidate_inverted"], f["bits"]["none"], f["bits"]["changed"], f["bits"]["restless"]), (0, 0, 0, 1 + len(ones), 6))
        self.assertEqual(f["frames"], 17)

    def test_it_is_judged_again_from_its_raw_words_as_it_was(self) -> None:
        rec, u, out, exp, w, p = self.clean(1)
        stored = json.loads((out / "run.json").read_text())
        self.assertEqual((stored["stage"], stored["plan"]["share"], stored["plan"]["kind"]), ("s3_4f", 1, "find"))
        raw = (out / "result.bin").read_bytes()
        again = s1a_run.with_plan(stored["stage"], json.loads(s1a_run.STAGES[stored["stage"]]["expected"].read_text()), stored["plan"]["share"], KNOWN)
        now = s1a_run.STAGES[stored["stage"]]["judge"].judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, s1a_run.planned_words(again))
        self.assertEqual(json.loads(json.dumps(now)), verdict(out))
        self.assertEqual(f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}", stored["board_crc32"])
        self.assertEqual((out / "acc.bin").read_bytes(), s1a_run.acc_bytes(again))
        self.assertEqual((out / "list.bin").read_bytes(), s1a_run.list_bytes(again))
        self.assertEqual((stored["result_layout"], len(raw) // 4), ("s3_4f", 216 + 74 * 480), "the run script knows the result for one of this set, though S3.2's has the same layout")

    def test_a_result_of_this_design_is_none_of_s3_2_s_set_though_the_layouts_are_one(self) -> None:
        rec, u, out, exp, w, p = self.clean(1)
        s3a = int(json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())["id"], 16)
        self.assertEqual((p[26], s3a, w[32 + 26], w[81]), (M.ID, 0x53334131, M.ID, M.ID), "the design's identification: asked for, echoed, and the first access of the log")
        as_s3a = list(p); as_s3a[26] = s3a
        v = s3_4_judge.judge_find(list(w), KNOWN, as_s3a)                    # held to a plan for the design of S3.2
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["the parameters the prober echoed are not the planned ones (word(s) [26]): the run did not do what was asked"]))
        rec, u, out, exp = run34(st.FIND, 1, pl_id=s3a)                      # and with s3a in the PL the run script stops before the prober is started
        self.assertEqual((rec["verdict"], rec["stop"], rec.get("went")), ("FAIL", "'md.l 40000000 1': reads 53334231 (read 53334131)", None))
        self.assertFalse((out / "result.bin").exists())

    def test_the_commands(self) -> None:
        for script, lists in (("s3_4f_judge.py", ([], ["x.bin"], ["x.bin", "1", "2"])), ("s3_4w_judge.py", ([], ["x.bin"], ["x.bin", "1", "2"])),
                              ("s3_4_judge.py", ([], ["x.bin"], ["x.bin", "find"], ["x.bin", "which", "0"], ["x.bin", "find", "one"]))):
            for args in lists:
                p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / script), *args], capture_output=True, text=True)
                self.assertEqual((p.returncode, p.stderr), (2, ""), (script, args))
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_4f_judge.py"), "x.bin", "19"], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout.strip()), (2, "no plan for that run: a run of S3.4 of the kind 'find' is of one share of 19: which?"))
        nowhere = Path(scratch_dirs.mkdtemp(prefix="smnone_")) / "result.bin"
        for command in (["s3_4f_judge.py", str(nowhere), "0"], ["s3_4_judge.py", str(nowhere), "find", "0"], ["s3_4f_judge.py", str(nowhere.parent), "0"]):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / command[0]), *command[1:]], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (2, ""), command)
            self.assertTrue(p.stdout.startswith("the result cannot be read: "), p.stdout)
        rec, u, out, exp, w, p = self.clean(1)                              # of the device's own census the made-up run is no share
        q = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_4f_judge.py"), str(out / "result.bin"), "1"], capture_output=True, text=True)
        self.assertEqual((q.returncode, q.stderr), (1, ""))
        self.assertEqual(json.loads(q.stdout)["verdict"], "INVALID", "its parameters are not those the device's census plans")
        if not st.CANDIDATES.is_file():                                     # until part 1 is stored there is no run of part 2 to judge
            q = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_4w_judge.py"), str(out / "result.bin"), "0"], capture_output=True, text=True)
            self.assertEqual((q.returncode, q.stderr), (2, ""))
            self.assertIn("s3_4w is run over what the part before it found, and that is not stored (evidence/s3_4_part1_17A6/candidates.json)", q.stdout)

    # ---- what may come out (section 41), a run at a time
    def test_no_capture_takes_or_only_the_first(self) -> None:
        rec, u, out, exp = run34(st.FIND, 1, fault="capnone")
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []), "the design is as it should be from its own side: the pulses are made and counted")
        self.assertEqual(v["finding"]["bits"], {"untouched": 30 * 101 * 32, "changed": 0, "candidate": 0, "candidate_inverted": 0, "restless": 0, "none": 0})
        for how in ({"fault": "caponce"}, {"env": {"SM_CREG": "cor0:02803fe5"}}):
            rec, u, out, exp = run34(st.FIND, 1, **how)
            v = verdict(out)
            self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
            b = v["finding"]["bits"]
            ones = [p for p in UPPER if initial(p)]
            self.assertEqual((b["candidate"], b["candidate_inverted"], b["restless"], b["none"], b["changed"]), (0, 0, 0, 0, len(ones)),
                             "the first capture found the probes all zero: those whose initial value is one changed, and stayed")
            self.assertEqual(where(v, "changed"), sorted(M.at(p) for p in ones))

    def test_fewer_or_more_places_follow(self) -> None:
        rec, u, out, exp = run34(st.FIND, 1, cells=d_map(probes=[p for p in range(st.PROBES) if p not in UPPER[:8]]))
        self.assertEqual((verdict(out)["verdict"], verdict(out)["finding"]["bits"]["candidate_inverted"]), ("PASS", 872))
        rec, u, out, exp = run34(st.FIND, 1, cells=d_map() + [(UPPER[3], 0xB9C, 77, 31, 0)])   # something else that holds what a probe holds
        v = verdict(out)
        self.assertEqual((v["verdict"], v["finding"]["bits"]["candidate"], v["finding"]["bits"]["candidate_inverted"]), ("PASS", 1, 880))
        self.assertIn((0xB9C, 77, 31), where(v, "candidates"))

    def test_a_bit_of_no_class_fails_the_run(self) -> None:
        rec, u, out, exp, w, p = self.clean(1)
        w = list(w)
        for s in (5, 6):                                                    # in both captures of the last level, one bit of one frame of the fourth read
            w[216 + (2 + s * 10 + 3) * 480 + 76 + 101 + 40] ^= 1 << 9
        v = self.judged(words=w)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "1 bit(s) changed between the levels, follow nothing and are not restless"))
        self.assertEqual((v["finding"]["bits"]["none"], v["finding"]["none"]), (1, [{"far": "0x00000b89", "word": 40, "bit": 9, "readings": "0000011"}]))
        w2 = list(self.clean(1)[4])
        w2[216 + (2 + 5 * 10 + 3) * 480 + 76 + 101 + 40] ^= 1 << 9          # in one of them only: restless, and no failure
        v = self.judged(words=w2)
        self.assertEqual((v["verdict"], v["finding"]["bits"]["restless"], v["finding"]["restless"][0]["readings"]), ("PASS", 1, "0000010"))

    def test_a_capture_that_disturbs_the_design(self) -> None:
        for fault, says, status in (("capdisturbs", "PROBES read", 0xA00), ("capmoves", "the stopped counter read", 1), ("capuncounted", "the design counted", 0xA00)):
            with self.subTest(fault):
                rec, u, out, exp = run34(st.FIND, 1, fault=fault)
                v = verdict(out)
                self.assertEqual((rec["verdict"], v["verdict"]), ("FAIL", "FAIL"))
                self.assertEqual(int(v["header"]["status"], 16) & 0xF00 if status != 1 else int(v["header"]["status"], 16), status)
                self.assertTrue(has(v, says), v["problems"])
                if status != 1:
                    self.assertEqual(v["run"]["went_through"], False)
                    self.assertEqual(v["finding"]["frames"], 0, "a run that stopped has no finding")
                else:
                    self.assertTrue(has(v, "the counter was held across 0 of 6 capture(s)"))
        rec, u, out, exp = run34(st.FIND, 1, fault="capdisturbs")           # one probe of one site another after the capture: only the parity shows it
        v = verdict(out)
        self.assertTrue(has(v, "PROBES read 0x00100010; by the log the sites make it read 0x00000000 (after 1 capture(s))"), v["problems"])

    def test_a_probe_that_does_not_take_what_an_operation_names(self) -> None:
        self.assertEqual(SITES[77][1] >> 2 & 1, 0, "probe 2 of site 77 is zero as loaded: it takes all zero, and does not take all one")
        rec, u, out, exp = run34(st.FIND, 1, fault="dstuck")
        v = verdict(out)
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["pl"]["states_gone_through"], v["finding"]["frames"]), ("FAIL", False, 3, 0), "as loaded and the two captures of all zero went through")
        self.assertTrue(has(v, "PROBES read 0x8004fbff; by the log the sites make it read 0x0000ffff (after 2 capture(s)); the design says a probe did not hold what an operation named"),
                        v["problems"])

    def test_an_error_bit_or_done_gone_after_a_capture(self) -> None:
        for fault in ("caperr", "capdrop"):
            rec, u, out, exp = run34(st.FIND, 1, fault=fault)
            v = verdict(out)
            self.assertEqual((rec["verdict"], v["verdict"], v["run"]["went_through"]), ("FAIL", "FAIL", False), fault)
            self.assertNotEqual(int(v["header"]["status"], 16), 1)

    def test_the_reference_frame_reads_otherwise_at_the_end(self) -> None:
        one = next(p for p in UPPER if initial(p))                        # a probe whose place reads otherwise after the last capture than as loaded
        rec, u, out, exp = run34(st.FIND, 1, cells=d_map(moved={one: (0xB99, 5, 5)}))
        v = verdict(out)
        self.assertEqual((rec["verdict"], v["verdict"], int(v["header"]["status"], 16)), ("FAIL", "FAIL", 0x300))
        self.assertTrue(has(v, "the run did not complete: status 0x300"))
        self.assertEqual((v["run"]["went_through"], v["finding"]["frames"]), (False, 0))

    def test_ctl0_that_is_another_after_the_captures(self) -> None:
        rec, u, out, exp = run34(st.FIND, 1, fault="capctl0")
        self.assertTrue(has(verdict(out), "CTL0 does not read the same before and after"))

    # ---- the design from its own side: the log
    def test_the_log_of_a_clean_run(self) -> None:
        seen, said = self.walked(self.log())
        self.assertEqual(said, [])
        self.assertEqual((seen["operations"], seen["pulses"], len(seen["probes_read"]), seen["counter"]["stood_across_a_capture"]), (6, 6, 20, 6))
        self.assertEqual([c["word"] for c in seen["captures"]], ["0x0000", "0x0000", "0x00ff", "0x00ff", "0x0000", "0x0000"])

    def at(self, log, offset: int, write: bool = False, nth: int = 0, value=None) -> int:
        return [i for i, (a, v) in enumerate(log) if i and a == (PL | offset | int(write)) and (value is None or v == value)][nth]

    def test_what_the_log_is_held_to(self) -> None:
        log = self.log()
        cap = self.at(log, CAPTURE, True, 2)                                # the first capture of all one
        write = self.at(log, PROBES, True, 2)

        def with_(i: int, word=None, value=None) -> list:
            x = list(log)
            x[i] = (x[i][0] if word is None else word, x[i][1] if value is None else value)
            return x
        read = self.at(log, PROBES, False, 8)                               # a reading of PROBES at all one
        self.assertEqual(log[read][1], 0xFFFF)
        for name, changed, says in (
                ("a reading with the bit that says a probe differed", with_(read, value=0x8000FFFF),
                 f"PL access {read}: PROBES read 0x8000ffff; by the log the sites make it read 0x0000ffff (after 2 capture(s)); the design says a probe did not hold what an operation named"),
                ("a reading with the bit that says a write was no operation", with_(read, value=0x4000FFFF), "the design says a write of PROBES was no operation"),
                ("a parity that is another", with_(read, value=0x0001FFFF), f"PL access {read}: PROBES read 0x0001ffff; by the log the sites make it read 0x0000ffff"),
                ("as loaded, a reading that is another", with_(1, value=AS_LOADED ^ 0x00010000), "PL access 1: PROBES read 0x001e00ff; by the log the sites make it read 0x001f00ff (before any capture)"),
                ("a write that is no operation: operation 5", with_(write, value=0x05FF), f"PL access {write}: 0x000005ff written to PROBES: no operation of the design"),
                ("a write that is no operation: code 11", with_(write, value=0x010B), f"PL access {write}: 0x0000010b written to PROBES: no operation of the design"),
                ("a write that is no operation: INIT with an argument", with_(write, value=0x0301), "written to PROBES: no operation of the design"),
                ("a write that is no operation: a bit above", with_(write, value=0x100FF), "written to PROBES: no operation of the design"),
                ("a capture after a reading of PROBES", with_(cap - 1, word=PL | PROBES, value=0xFFFF), f"PL access {cap}: the last read before the capture was not of the counter"),
                ("a write of STOP of more than its bit", with_(self.at(log, STOP, True), value=3), "written to the stop: more than the one bit it is"),
                ("CAPTURE read and not zero", with_(self.at(log, COUNT, False, 3), word=PL | CAPTURE, value=1), "CAPTURE read 0x1, not zero"),
                ("a read of the register that is nothing", with_(self.at(log, COUNT, False, 3), word=PL | NONE, value=0), "a read of 0x40000014, which no run of this step makes"),
                ("a write of the scratch", with_(write, word=PL | 0x04 | 1), "a write to 0x40000004, which no run of this step makes"),
                ("the counts", with_(self.at(log, COUNTS, False, 2), value=2 | 3 << 16), "the design counted 2 operation(s) and 3 pulse(s); the log has 2 and 2"),
                ("a stopped counter that moved", with_(cap - 1, value=log[cap - 1][1] + 1), "the stopped counter read"),
                ("the stop read otherwise", with_(self.at(log, STOP, False), value=0), "the stop read 0x0; by the log it was last written 1")):
            with self.subTest(name):
                seen, said = self.walked(changed)
                self.assertTrue(any(says in s for s in said), said[:3])
        seen, said = self.walked(with_(write, value=0x05FF))                 # the write that was no operation is not counted, and the sites hold what they held
        self.assertEqual((seen["operations"], sum("PROBES read 0x0000ffff; by the log the sites make it read 0x00000000" in s for s in said)), (5, 3))
        self.assertTrue(any("a capture with no operation on the probes since the capture before it" in s for s in said))
        seen, said = self.walked([x for i, x in enumerate(log) if i != self.at(log, STOP, True)])
        self.assertEqual(sum("a capture with the counter not stopped; no run of this step makes one" in s for s in said), 6)
        seen, said = self.walked(with_(self.at(log, PROBES, True, 0), value=st.word("CODE", 3)))   # another operation: the sites are held to what it names
        self.assertTrue(any(f"by the log the sites make it read {reads_of(st.held('CODE', 3, DESIGN)):#010x}" in s for s in said))
        self.assertEqual(seen["captures"][0]["word"], "0x0103")
        seen, said = self.walked(with_(self.at(log, PROBES, True, 0), value=st.word("INIT")))
        self.assertTrue(any(f"by the log the sites make it read {AS_LOADED:#010x}" in s for s in said))

    # ---- the lists and what is known
    def test_a_list_that_is_not_the_plan_s_and_goes_through(self) -> None:
        def seven_positions(exp: dict) -> dict:                            # all one becomes seven positions of every site, written and held so
            acc = [int(x, 16) for x in exp["acc"]]
            for i in range(0, len(acc), 2):
                if acc[i] & ~3 == PROBES and acc[i + 1] in (0xFF, 0xFFFF):
                    acc[i + 1] = 0x7F if acc[i] & 3 == st.A_WRITE else 0x7F7F
            return dict(exp, acc=[f"{x:08x}" for x in acc])
        rec, u, out, exp = run34(st.FIND, 1, change=seven_positions)
        v = verdict(out)
        self.assertEqual((int(v["header"]["status"], 16), v["run"]["went_through"]), (1, True))
        self.assertTrue(has(v, "the list of accesses is not the one the plan makes for this run"))
        self.assertTrue(has(v, "the log has 6 capture(s), after the operations ['0x0000', '0x0000', '0x007f', '0x007f', '0x0000', '0x0000']...; "
                               "the run makes 6, after ['0x0000', '0x0000', '0x00ff', '0x00ff', '0x0000', '0x0000']..."), v["problems"])
        self.assertEqual(v["finding"]["bits"]["candidate_inverted"], 770, "and seven places of every site follow")
        self.assertEqual(where(v, "candidates"), sorted(M.at(p) for p in UPPER if p % 8 != 7))

    def test_lists_and_words_that_are_not_the_plan_s(self) -> None:
        rec, u, out, exp, w, p = self.clean(1)
        w, p = list(w), list(p)
        p[19] |= 1 << 0x14
        w[32 + 19] |= 1 << 0x14
        self.assertTrue(has(self.judged(words=w, plan=p), "the run's word of what it may write is 0x01111000; the plan's lists write 0x01011000"))
        v = self.judged(known=dict(KNOWN, reads_a_run={"find": 12}))        # the reads are a share of another cut
        self.assertTrue(has(v, "no plan can be made for the run: the list of reads is no share of the census's addresses of block type 0"))
        self.assertEqual((v["run"]["kind"], v["finding"]["frames"]), (None, 0))

    def test_what_is_known_must_be_this_design_s_record_and_the_census(self) -> None:
        s3a = json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())
        for name, known, says in (("no probes", {k: x for k, x in KNOWN.items() if k != "probes"}, "the design's registers and its sites of probes were not given"),
                                  ("a site fewer", dict(KNOWN, probes=dict(DESIGN["probes"], at=DESIGN["probes"]["at"][:-1])),
                                   "the design's record is not one of a design with 222 sites of probes behind these registers: ValueError"),
                                  ("registers that are a list", dict(KNOWN, registers=list(DESIGN["registers"])), "the design's record is not one of a design with 222 sites"),
                                  ("the record of s3a", dict(s3a, census=KNOWN["census"], reads_a_run={"find": 10}), "the design's record is not one of a design with 222 sites"),
                                  ("no census", {k: x for k, x in KNOWN.items() if k != "census"}, "the census was not given"),
                                  ("`true`", True, "the census was not given"), ("nothing", None, "the census was not given")):
            with self.subTest(name):
                v = self.judged(known=known)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(has(v, says), v["problems"][:4])
                self.assertEqual(v["finding"]["frames"], 0)

    def test_a_run_that_stopped_has_no_finding_and_is_not_held_to_what_a_whole_run_shows(self) -> None:
        rec, u, out, exp = run34(st.FIND, 1, fault="probesinit")
        v = verdict(out)
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["finding"]["frames"], v["pl"]["states_gone_through"]), ("FAIL", False, 0, 0))
        self.assertTrue(has(v, f"PL access 1: PROBES read {AS_LOADED ^ 0x00010000:#010x}; by the log the sites make it read {AS_LOADED:#010x} (before any capture)"), v["problems"])
        self.assertEqual([p for p in v["problems"] if "the run makes" in p or "held across" in p or "not seen to run" in p or "was not read cleanly both" in p], [])

    def test_what_a_run_that_went_through_is_held_to(self) -> None:
        w = list(self.clean(1)[4])
        last = 216 + (4 + 7 * 10 - 1) * 480                                  # the last record: the reference frame read again
        w[last + 76 + 101 + 3] ^= 1 << 4
        v = self.judged(words=w)
        self.assertEqual(v["reference_frame"], {"same_first_and_last": False, "bits_that_differ": 1})
        self.assertTrue(has(v, "the reference frame, read after the last state, differs from its first reading in 1 bit(s)"))
        rec, u, out, exp = run34(st.FIND, 1, fault="countstuck")            # a counter that does not go on with the stop clear
        v = verdict(out)
        self.assertEqual(int(v["header"]["status"], 16), 1)
        self.assertEqual(sum(1 for x in v["problems"] if "twice with the stop clear" in x), 2)

        def never_started_again(exp: dict) -> dict:                         # a list that goes through and never clears the stop: the counter is read there instead
            acc = [int(x, 16) for x in exp["acc"]]
            at = max(i for i in range(0, len(acc), 2) if acc[i] == (STOP | st.A_WRITE))
            acc[at:at + 2] = [COUNT | st.A_READ, 0]
            return dict(exp, acc=[f"{x:08x}" for x in acc])
        rec, u, out, exp = run34(st.FIND, 1, change=never_started_again)
        v = verdict(out)
        self.assertEqual((int(v["header"]["status"], 16), v["run"]["went_through"]), (1, True))
        self.assertTrue(has(v, "the counter was not seen to run before the stop and again after it"))


class TheTwin(unittest.TestCase):
    def test_the_map_of_where_the_flip_flops_show_is_taken_whole_or_not_at_all(self) -> None:
        """As test_s3_1_host holds of the four older maps: every line a place, or the twin does not start (it returns 2
        before the prober runs). A place is a flip-flop of the design, a frame address, a word of a frame, a bit of a
        word, and whether it shows inverted."""
        import os
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smmaps_"))
        (tmp / "nothing.txt").write_text("")

        def twin(text: str) -> int:
            (tmp / "map.txt").write_text(text)
            env = {k: v for k, v in os.environ.items() if not k.startswith("SM_")}
            env.update(SM_DMAP=str(tmp / "map.txt"), SM_DESIGN="s3b")
            return subprocess.run([str(ROOT / "build" / "prober" / "twin"), "run", str(tmp / "nothing.txt"), str(tmp / "nothing.txt"), str(tmp / "r.bin")],
                                  capture_output=True, text=True, env=env, timeout=120).returncode
        line, room = "1 b99 10 3 0", 8192
        cut = " ".join(line.split()[:-1])
        self.assertEqual(twin(line + "\n"), 0, "one place")
        self.assertEqual(twin(line), 0, "one place, the file ending without a newline")
        self.assertEqual(twin(""), 0, "no place")
        self.assertEqual(twin(line + "\n" + cut + "\n"), 2, "a last line cut short")
        self.assertEqual(twin(cut + "\n"), 2, "the only line cut short")
        self.assertEqual(twin(line + "\nx\n"), 2, "a line that is no place")
        self.assertEqual(twin((line + "\n") * room), 0, "as many places as there is room for")
        self.assertEqual(twin((line + "\n") * (room + 1)), 2, "one more than there is room for")
        others = st.PROBES + 76                                             # the design's flip-flops the twin knows: the probes and 76 others
        for name, text, code in (("the last flip-flop", f"{others - 1} b99 10 3 0", 0), ("a flip-flop the design has not", f"{others} b99 10 3 0", 2),
                                 ("the last word of a frame", "1 b99 100 3 0", 0), ("a word no frame has", "1 b99 101 3 0", 2),
                                 ("the last bit of a word", "1 b99 10 31 1", 0), ("a bit no word has", "1 b99 10 32 0", 2), ("a sense that is neither", "1 b99 10 3 2", 2)):
            with self.subTest(name):
                self.assertEqual(twin(line + "\n" + text + "\n"), code)
        text = (ROOT / "prober" / "twin_hal.c").read_text()
        self.assertEqual((re.search(r"#define MAX_DPLACES (\d+)u", text).group(1), re.search(r"#define D_FF_KINDS \(D_PROBES \+ (\d+)u\)", text).group(1)), ("8192", "76"),
                         "the room and the flip-flops the cases above fill")


class TheChain(unittest.TestCase):
    """The chain of part 1 over the made-up device: three shares."""

    def setUp(self) -> None:
        H9.prepared()
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain34_")) / "chain"
        self.base = json.loads(s1a_run.STAGES["s3_4f"]["expected"].read_text())
        self.calls: list[int] = []

    def runner(self, per_run: dict | None = None, **kw):
        def run(share: int, out: Path) -> None:
            self.calls.append(share)
            run34(st.FIND, share, kw.get("known", KNOWN), out=out, **{k: v for k, v in kw.items() if k != "known"}, **(per_run or {}).get(share, {}))
        return run

    def drive(self, known: dict = KNOWN, **kw) -> dict:
        kw.setdefault("committed", lambda path: "")     # the directories here are in no repository: said to be committed, unless a test asks
        return s3_4_chain.drive(self.root, self.base, known, kw.pop("runner", self.runner()), **kw)

    def test_three_runs_and_the_1776_candidates(self) -> None:
        said: list[str] = []
        a = self.drive(say=said.append)
        self.assertEqual((a["state"], a["step"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", "s3_4, part 1", [0, 1, 2], ["go on", "go on", "complete"]))
        c = a["closing"]
        ones = sum(initial(p) for p in range(st.PROBES))
        self.assertEqual((c["problems"], c["addresses_read"], c["probes_in_the_design"], c["candidates"], c["candidates_inverted"]), ([], 55, 1776, 1776, 1776))
        self.assertEqual(c["outcome"], "1: 1776 candidates, as many as the design has probes (1776 inverted); as loaded, each in its own sense, "
                                       f"{ones} of them read one — the probes' initial values have {ones} ones")
        self.assertEqual((c["candidates_read_one_as_loaded_in_their_sense"], c["ones_among_the_probes_initial_values"]), (ones, ones))
        self.assertEqual((c["bits"]["none"], c["bits"]["restless"], c["restless_listed"], c["bits"]["candidate"], c["bits"]["candidate_inverted"]), (0, 6, 6, 0, 1776))
        self.assertEqual(c["bits"]["changed"], c["changed_listed"])
        self.assertEqual(sum(c["bits"].values()), 55 * 101 * 32, "every bit of every frame read is in one class")
        self.assertEqual((c["ctl0"], c["ctl0_in_s2_2"], c["bit_5"]), ([CTL0], CTL0, {}))
        self.assertEqual((len(c["frames_with_candidates"]), sum(c["frames_with_candidates"].values()), c["frames_with_candidates"]["0x00400a00"]), (16, 1776, 400))
        self.assertEqual(sorted(s3_4_chain.place(e) for e in c["found"]), sorted(M.at(p) for p in range(st.PROBES)))
        self.assertEqual({e["run"] for e in c["found"]}, {"run01", "run02"})
        self.assertNotIn("prediction", c, "no prediction was given: none is held against what was found")
        doc = json.loads((self.root / "candidates.json").read_text())
        self.assertEqual((doc["schema"], doc["label"], doc["candidates"], doc["candidates_inverted"], doc["design"], doc["probes_in_the_design"], len(doc["places"])),
                         ("s3_4_candidates", "closed-book in its programs", 1776, 1776, "s3b", 1776, 1776))
        self.assertEqual([(r["dir"], r["share"]) for r in doc["runs"]], [("run00", 0), ("run01", 1), ("run02", 2)])
        self.assertEqual((len(doc["restless"]), doc["frames_with_candidates"], doc["outcome"]), (6, c["frames_with_candidates"], c["outcome"]))
        changed = doc["changed_and_the_same_at_every_capture"]               # what changed and follows nothing is set down with its place (section 41, outcome 6)
        self.assertEqual((len(changed), c["changed_listed"], {"far": "0x00000a01", "word": 3, "bit": 7, "as_loaded": 0, "run": "run00"} in changed), (c["bits"]["changed"], len(changed), True))
        self.assertTrue(all(e["far"] == "0x00000a80" and e["word"] == 1 for e in changed if e["far"] != "0x00000a01"), "the stop, and the bits of the stopped counter that are one")
        self.assertNotIn('"probe"', json.dumps(doc["places"]), "which probe a place follows is not said")
        # it is what part 2 is made from: read as part 1's finding, and the same places as the layout has
        found = st.found_by_part_1(doc, KNOWN)
        self.assertEqual(found, st.found_by_part_1(M.candidates(), KNOWN))
        self.assertEqual(sorted(x[:3] for x in found), sorted(M.at(p) for p in range(st.PROBES)))
        chain = json.loads((self.root / "chain.json").read_text())
        self.assertEqual((chain["state"], chain["shares"], chain["closing"]["outcome"], [r["candidates"] for r in chain["runs"]]), ("complete", 3, c["outcome"], [0, 880, 896]))
        self.assertNotIn("found", chain["closing"])
        self.assertEqual(st.ctl0_in_part_1(chain), CTL0, "and its own file says under which CTL0 they were found")
        self.assertTrue((self.root / "prober.bin").is_file(), "the image the runs were made with is kept with them")
        self.assertEqual(len(said), 3, "a line after each run")
        self.assertIn("run01: share 1, 30 addresses, 0 candidate(s) and 880 inverted, 0 changed, 0 restless, 0 of no class — go on", said)
        self.assertEqual(s3_4_chain.assess(self.root, self.base, KNOWN)["state"], "complete", "assessed again from what is stored")
        self.assertEqual((self.drive()["state"], self.calls), ("complete", [0, 1, 2]), "driven again, it runs nothing")

    def test_the_first_run_is_made_alone(self) -> None:
        a = self.drive(committed=s3_4_chain.committed)   # the real question, of a directory that is in no repository
        self.assertEqual((a["state"], self.calls, a.get("blocked")), ("go on", [0], None))
        self.assertTrue(a["held"].startswith("no second run before the first is committed"))
        a = self.drive(max_new=1)
        self.assertEqual((a["state"], self.calls, a["next_share"]), ("go on", [0, 1], 2))
        self.assertFalse((self.root / "candidates.json").exists())
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["state"], "go on")

    def test_the_outcomes_the_closing_names(self) -> None:
        missing = [p for p in range(st.PROBES) if p // 8 != 5]
        for name, kw, starts, n in (
                ("2: nothing of a capture is seen", {"fault": "capnone"}, "2: 0 candidates, fewer than the design's 1776 probes: some kind of flip-flop, or some kind of site, "
                 "is not seen — 0 bit(s) changed and are the same at every capture, 0 are restless, and none follows the probes", 0),
                ("2: a site that shows nowhere", {"cells": d_map(probes=missing)}, "2: 1768 candidates, fewer than the design's 1776 probes", 1768),
                ("3: something else holds what a probe holds", {"cells": d_map() + [(3, 0x400A80, 5, 5, 1)]}, "3: 1777 candidates, more than the design's 1776 probes: "
                 "something else in the design holds what the probes hold at every capture", 1777)):
            with self.subTest(name):
                self.setUp()
                a = self.drive(runner=self.runner(**kw))
                self.assertEqual((a["state"], self.calls, a["closing"]["problems"]), ("complete", [0, 1, 2], []), "the chain is complete, and says what it found")
                self.assertTrue(a["closing"]["outcome"].startswith(starts), a["closing"]["outcome"])
                self.assertEqual(a["closing"]["candidates"], n)
                self.assertEqual(json.loads((self.root / "candidates.json").read_text())["outcome"], a["closing"]["outcome"])

    def three(self, **kw) -> list[dict]:
        self.setUp()
        return self.drive(runner=self.runner(**kw))["runs"]

    def test_the_prediction_is_held_against_what_was_found_and_decides_nothing(self) -> None:
        a = self.drive(dict(KNOWN, prediction=M.prediction()))
        said = a["closing"]["prediction"]
        self.assertEqual(a["state"], "complete")
        self.assertTrue(said["says"].startswith("hit: every place said for a SLICEM probe is a candidate"), said["says"])
        self.assertEqual(said["slicem"], {"places_said": 888, "candidates_among_them": 888, "not_candidates": 0, "not_candidates_listed": [],
                                          "sense_said_for": 232, "in_the_other_sense": 0, "in_the_other_sense_listed": []})
        self.assertEqual((said["slicel"]["candidates_that_are_no_place_said"], said["slicel"]["in_the_columns_said"], said["slicel"]["outside_them"]), (888, 888, 0))
        self.assertTrue(all(c["said"] == c["found"] for c in said["slicel"]["by_column"]))
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["closing"]["prediction"], json.loads(json.dumps(said)))
        runs = a["runs"]
        # a prediction that says two places elsewhere, on a device that shows one site as it is and one SLICEL site in another column
        wrong = M.prediction(moved={0: (0x400A00, 0, 31), 9: (0xA00, 1, 1)})
        c = s3_4_chain.close(runs, dict(KNOWN, prediction=wrong))
        self.assertEqual((c["problems"], c["outcome"][:2]), ([], "1:"), "a miss is a finding and fails nothing")
        self.assertEqual((c["prediction"]["slicem"]["not_candidates"], [e["probe"] for e in c["prediction"]["slicem"]["not_candidates_listed"]]), (2, [9, 0]))
        self.assertEqual((c["prediction"]["slicel"]["candidates_that_are_no_place_said"], c["prediction"]["slicel"]["outside_them"]), (890, 0),
                         "the two places the SLICEM probes do have are candidates no SLICEM place was said for, in a column said for SLICEL probes")
        self.assertTrue(c["prediction"]["says"].startswith("miss: 2 of 888 places said for the SLICEM probes are no candidates, 0 are in the other sense, and 0 of the 890"))
        self.assertTrue(c["prediction"]["says"].endswith("the columns said do not each have as many as their probes"))
        fdre = [p for p in range(st.PROBES) if M.AT[p // 8]["kind_of_site"] == "SLICEM" and M.AT[p // 8]["primitive"] == "FDRE"]
        other = [p for p in range(st.PROBES) if M.AT[p // 8]["kind_of_site"] == "SLICEM" and M.AT[p // 8]["primitive"] == "FDPE"]
        slicel = next(p for p in range(st.PROBES) if M.AT[p // 8]["kind_of_site"] == "SLICEL" and M.XY[p // 8][1] >= 50)
        runs = self.three(cells=d_map(as_it_is={fdre[0], other[0]}, moved={slicel: (0xA03, 9, 9)}))
        c = s3_4_chain.close(runs, dict(KNOWN, prediction=M.prediction()))
        said = c["prediction"]
        self.assertEqual((said["slicem"]["in_the_other_sense"], [e["probe"] for e in said["slicem"]["in_the_other_sense_listed"]]), (1, [fdre[0]]),
                         "a sense was said for the sites of FDRE alone")
        self.assertEqual((said["slicel"]["outside_them"], said["slicel"]["in_the_columns_said"]), (1, 887))
        self.assertTrue(said["says"].startswith("miss: 0 of 888 places said for the SLICEM probes are no candidates, 1 are in the other sense, and 1 of the 888 other candidates lie outside"))
        self.assertIn({"half": "top", "census_column": 20, "said": 0, "found": 1}, said["slicel"]["by_column"])
        for name, not_one in (("a site without its column", {"sites": [{"site": 0}]}), ("what is no site", {"sites": [None]}), ("no list of sites", {"sites": None}),
                              ("no document", [])):                           # the review of 59c249a, point 6: `[None]` came out as an AttributeError nobody took
            with self.subTest(name):
                c = s3_4_chain.close(runs, dict(KNOWN, prediction=not_one))
                self.assertEqual(len(c["problems"]), 1)
                self.assertTrue(c["problems"][0].startswith("the prediction of part 0 cannot be held against what was found: ValueError: the prediction is not made as part 0 "
                                                            "writes it"), c["problems"])
                self.assertNotIn("prediction", c)
        # and through the chain: a closing with a problem halts it, though every run passed (the mutants of 59c249a)
        said: list[str] = []
        a = self.drive(dict(KNOWN, prediction={"sites": None}), say=said.append)
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", [0, 1, 2], ["go on", "go on", "complete"]))
        self.assertEqual(len(a["why"]), 1)
        self.assertTrue(a["why"][0].startswith("the prediction of part 0 cannot be held against what was found"), a["why"])
        self.assertFalse((self.root / "candidates.json").exists(), "no candidates are written of a chain that is not complete")
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["state"], "halted")

    def test_a_run_that_does_not_pass_halts_the_chain_and_nothing_is_run_again(self) -> None:
        a = self.drive(runner=self.runner(per_run={1: {"fault": "capdisturbs"}}))
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", [0, 1], ["go on", "halt"]))
        self.assertTrue(any("run01" in w for w in a["why"]))
        self.assertEqual((self.drive()["state"], self.calls), ("halted", [0, 1]), "driven again, it runs nothing")
        self.assertFalse((self.root / "candidates.json").exists())

    def test_a_bit_of_no_class_halts_the_chain_at_its_run(self) -> None:
        self.drive(max_new=1)
        r = self.root / "run00"
        raw = bytearray((r / "result.bin").read_bytes())
        for s in (5, 6):
            at = 4 * (216 + (2 + s * 7 + 0) * 480 + 76 + 101 + 7)
            raw[at] ^= 0x04
        (r / "result.bin").write_bytes(bytes(raw))
        a = s3_4_chain.assess(self.root, self.base, KNOWN)
        self.assertEqual(a["state"], "halted")
        self.assertTrue(any("the stored result is not the one whose checksum the board gave" in w for w in a["why"]), "a result that was changed is not relied on")
        rec = json.loads((r / "run.json").read_text())                      # and with the record's checksum changed to fit: the judge is asked again, and fails it
        (r / "run.json").write_text(json.dumps(dict(rec, board_crc32=f"{zlib.crc32(bytes(raw)) & 0xFFFFFFFF:08x}"), indent=1) + "\n")
        a = s3_4_chain.assess(self.root, self.base, KNOWN)
        self.assertEqual(a["state"], "halted")
        self.assertTrue(any("run00: the judge says FAIL: ['1 bit(s) changed between the levels, follow nothing and are not restless']" in w for w in a["why"]), a["why"])
        self.assertTrue(any("the verdict stored beside the result is not what the judge says of the stored result" in w for w in a["why"]))
        self.assertEqual((a["runs"][0]["bits"]["none"], a["runs"][0]["none"][0]["readings"]), (1, "0000011"))

    def test_ctl0_is_held_to_the_runs_of_s2_2_and_to_the_first_run(self) -> None:
        a = self.drive(dict(KNOWN, ctl0_in_s2_2="0x00000d01"))
        self.assertEqual((a["state"], self.calls), ("halted", [0]))
        self.assertIn("CTL0 read 0x00000501 in the first run and 0x00000d01 in the runs of S2.2", a["why"][0])
        self.setUp()
        a = self.drive({k: v for k, v in KNOWN.items() if k != "ctl0_in_s2_2"})
        self.assertEqual(a["state"], "halted")
        self.setUp()
        a = self.drive(runner=self.runner(per_run={1: {"env": {"SM_CREG": "ctl0:00000d01"}}}))
        self.assertEqual((a["state"], self.calls), ("halted", [0, 1]))
        self.assertIn("CTL0 read 0x00000d01 in this run and 0x00000501 in the first run", a["why"][0])

    def test_what_is_stored_must_be_the_chain_s_own_runs(self) -> None:
        self.drive()
        (self.root / "run01" / "verdict.json").write_text("{}\n")
        a = s3_4_chain.assess(self.root, self.base, KNOWN)
        self.assertEqual(a["state"], "halted")
        self.assertTrue(any("the verdict stored beside the result is not what the judge says of the stored result" in w for w in a["why"]))
        self.assertTrue(any("the run directories after it were not looked at: ['run02']" in w for w in a["why"]))
        said: list[str] = []
        a = self.drive(say=said.append)
        self.assertEqual(a["state"], "halted")
        self.assertIn("candidates.json taken away: the chain is not complete as it is stored now", said)
        self.assertFalse((self.root / "candidates.json").exists())

    def test_a_record_that_is_of_another_run_or_of_one_that_did_not_pass(self) -> None:
        self.drive()
        r = self.root / "run01" / "run.json"
        rec = json.loads(r.read_text())
        for name, changed, says in (("another share", dict(rec, plan=dict(rec["plan"], share=2)), "run01: the run is find, share 2; the chain plans find, share 1 for it"),
                                    ("a share that is `true`", dict(rec, plan=dict(rec["plan"], share=True)), "run01: the run is find, share True; the chain plans find, share 1 for it"),
                                    ("another set", dict(rec, stage="s3_2"), "run01: the run record is of stage s3_2, not s3_4f"),
                                    ("a verdict that is not PASS", dict(rec, verdict="FAIL", problems=["something"]), "run01: the run script's verdict is FAIL: ['something']"),
                                    ("a judge that ended in an error", dict(rec, judge_error={"error": "KeyError: 'rows'"}), "run01: the judge ended in an error when the run was made"),
                                    ("a restart", dict(rec, restart="data abort"), "run01: a reply showed an exception or a restart: data abort"),
                                    ("not started", dict(rec, went=False), "run01: the prober was not started"),
                                    ("stopped", dict(rec, stop="no prompt"), "run01: the run script stopped: no prompt"),
                                    ("the card copy", dict(rec, card_verified=False), "run01: the card copy was not verified"),
                                    ("a list", [rec], "run01: the run record is not a record")):
            with self.subTest(name):
                r.write_text(json.dumps(changed, indent=1) + "\n")
                a = s3_4_chain.assess(self.root, self.base, KNOWN)
                self.assertEqual(a["state"], "halted")
                self.assertIn(says, a["why"][0])
        r.unlink()
        self.assertEqual(s3_4_chain.assess(self.root, self.base, KNOWN)["why"][0], "run01: there is no run record")
        r.write_text(json.dumps(rec, indent=1) + "\n")
        self.assertEqual(s3_4_chain.assess(self.root, self.base, KNOWN)["state"], "complete")
        (self.root / "run02" / "result.bin").unlink()
        self.assertEqual(s3_4_chain.assess(self.root, self.base, KNOWN)["why"], ["run02: there is no stored result"])

    def test_more_candidates_than_a_verdict_lists_and_runs_that_do_not_cover_the_block(self) -> None:
        with unittest.mock.patch.object(s3_4_judge, "FOLLOW_LISTED", 4):
            a = self.drive()
        self.assertEqual((a["state"], self.calls), ("halted", [0, 1]))
        self.assertIn("run01: the run has 880 candidates and its verdict writes out 4: more than a verdict lists", a["why"])
        self.assertGreaterEqual(s3_4_judge.FOLLOW_LISTED, 2 * st.PROBES, "a verdict lists every candidate of a run, were they all in one share and twice as many")
        runs = self.three()
        c = s3_4_chain.close(runs[:2], KNOWN)
        self.assertEqual(c["problems"], ["the runs read 47 addresses; block type 0 has 55 in the census"])
        c = s3_4_chain.close(runs + runs[1:2], KNOWN)
        self.assertIn("a place is a candidate in two runs: the shares are not apart", c["problems"])
        odd = [dict(r, bits=dict(r["bits"], none=int(k == 0))) for k, r in enumerate(runs)]
        self.assertEqual(s3_4_chain.close(odd, KNOWN)["problems"], ["the runs have 1 bit(s) of no class: no run with one passes, and these are taken for runs that passed"])
        fewer = [dict(r, candidates=r["candidates"][1:]) if k == 1 else r for k, r in enumerate(runs)]
        self.assertEqual(s3_4_chain.close(fewer, KNOWN)["problems"], ["the runs count 1776 candidates and write out 1775"])
        self.assertEqual(s3_4_chain.close(runs, KNOWN)["problems"], [])

    def test_a_chain_that_cannot_be_planned_or_begun(self) -> None:
        a = s3_4_chain.assess(self.root, self.base, {k: v for k, v in KNOWN.items() if k != "census"})
        self.assertEqual((a["state"], a["shares"]), ("halted", None))
        self.assertIn("the shares cannot be made from what is known", a["why"][0])
        a = s3_4_chain.assess(self.root, self.base, KNOWN)
        self.assertEqual((a["state"], a["next_share"], a["shares"], a["runs"]), ("go on", 0, 3, []))
        a = self.drive(refuses=lambda share, out: "the run script refuses the run (no)")
        self.assertEqual((a["state"], a.get("blocked"), self.calls), ("go on", True, []))
        self.assertTrue(a["held"].startswith("nothing was sent: the run script refuses the run"))
        self.drive(max_new=1)
        (self.root / "run02").mkdir()
        self.assertIn("the run directories are not run00, run01, ... without a gap", s3_4_chain.assess(self.root, self.base, KNOWN)["why"][0])
        (self.root / "run02").rmdir()
        (self.root / "run01").write_text("")
        self.assertIn("what has the name of a run and is not a directory: ['run01']", s3_4_chain.assess(self.root, self.base, KNOWN)["why"][0])

    def test_the_chain_on_the_device_s_census_has_nineteen_runs(self) -> None:
        known = s3_4_chain.known_of_the_device()
        self.assertEqual((known["ctl0_in_s2_2"], known["name"], known["prediction"]["schema"]), (CTL0, "s3b", "s3_4_prediction"))
        self.assertEqual(known["prediction"], json.loads(s3_4_chain.PREDICTION.read_text()))
        a = s3_4_chain.assess(self.root, self.base, known)
        self.assertEqual((a["state"], a["shares"], a["next_share"]), ("go on", 19, 0))
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_4_chain.py"), "--dir", str(self.root)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("0 run(s) stored of 19; the chain: go on", p.stdout)
        self.assertFalse(self.root.exists(), "looking at a chain writes nothing")
        self.assertEqual(s3_4_chain.refusal("s3_4f", 0, self.root / "run00"), "")
        self.assertIn("REFUSED", s3_4_chain.refusal("s3_4f", 19, self.root / "run19"))


if __name__ == "__main__":
    unittest.main()
