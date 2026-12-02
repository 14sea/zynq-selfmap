"""S3.2 on the host: is flip-flop state seen in readback, and where — docs/s3_plan.md, section 26.

A run is of stage 9, the image as it is, the design s3a: one share of block type 0 read seven times — as loaded, and
after each of six captures. The device here is made up: the one of the stage-8 tests (test_prober_s2_2), 55 frames of
block type 0 in six columns, three shares with ten reads a run. Where a flip-flop of the design shows in it is whatever
a test says (the twin's SM_FFMAP); nothing here says where one lies on the device."""
from __future__ import annotations

import ast
import json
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
import s2_3_states as st9  # noqa: E402
import s3_1_states as st31  # noqa: E402
import s3_1c_judge  # noqa: E402
import s3_2_chain  # noqa: E402
import s3_2_judge  # noqa: E402
import s3_2_states as st  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
from test_s2_host import has  # noqa: E402
from test_s3_1_host import CAPTURE, COUNTS, ID, PL, PROBES, STOP, pl_accesses, verdict, words_of  # noqa: E402

DESIGN = json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
CTL0 = "0x00000501"
KNOWN = dict(DESIGN, census=T8.census(), ctl0_in_s2_2=CTL0, reads_a_run=10)   # the made-up device: three shares, of 7, 10 and 3 reads
SHARES = st.shares(KNOWN["census"], KNOWN)
# Where the design's flip-flops show in the made-up device: (flip-flop, frame address, word, bit, inverted). The eight
# probes in two frames of the second share, three of them inverted; in the first share the stop, four bits of the
# counter, three of the count of loads and two of the count of pulses; in the third a flip-flop that holds one at
# every capture, shown inverted.
PROBE_PLACES = [(k, 0xB84 + (k & 1), 20 + k, 5, int(k in (1, 2, 3))) for k in range(8)]
OTHER_PLACES = ([(8, 0xA01, 3, 7, 0), (9, 0x400A01, 9, 0, 1)] + [(16 + b, 0xA80, 1, b, 0) for b in range(4)]
                + [(48 + b, 0xB00, 2, 1 + b, 0) for b in range(3)] + [(64 + b, 0xB03, 4, b, 0) for b in range(2)])
PLACES = PROBE_PLACES + OTHER_PLACES


def run32(share: int, known: dict | None = None, out: Path | None = None, places=None, fault: str = "", env: dict | None = None, change=None, given=None, **quirks):
    """A run of the set of S3.2 through the run script, on the pretend board, over the made-up device. `places`: where
    flip-flops show. `change`: the set with its plan, altered. `given`: what the run script is handed as known, altered."""
    H9.prepared()
    known = KNOWN if known is None else known
    exp = s1a_run.with_plan("s3_2", json.loads(s1a_run.STAGES["s3_2"]["expected"].read_text()), share, known)
    if change is not None:
        exp = change(exp)
    reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
    out = Path(scratch_dirs.mkdtemp(prefix="smout32_")) / "run" if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"))
    pl = s1a_run.pl_file(exp).read_bytes()
    tmp = Path(scratch_dirs.mkdtemp(prefix="smff_"))
    (tmp / "ffmap.txt").write_text("".join("%d %x %d %d %d\n" % c for c in (PLACES if places is None else places)))
    quirks.setdefault("pl_id", ID)
    u = H9.Board9(fault, far_rule="skip", cells=[], env=dict({"SM_DESIGN": "s3a", "SM_FFMAP": str(tmp / "ffmap.txt")}, **(env or {})),
                  **H8.device(known["census"], reads), **quirks)
    if not quirks.get("card_is_empty"):
        u.card["s3a.bit"] = pl
    handed = known if given is None else given(json.loads(json.dumps(known)))
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), handed, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", f"s32000{share:02x}.bin", "s3_2")
    return rec, u, out, exp


def planned(exp: dict) -> list[int]:
    return s1a_run.planned_words({k: v for k, v in exp.items() if k not in ("list_file", "acc_file")})


def where(v: dict, name: str) -> list[tuple]:
    return sorted((int(e["far"], 16), e["word"], e["bit"]) for e in v["finding"][name])


class TheStatesAndTheLists(unittest.TestCase):
    def test_seven_states_and_what_each_is(self) -> None:
        s = st.states(DESIGN)
        self.assertEqual([(x["name"], x["probes"], x["capture"], x["level"], x["which"]) for x in s],
                         [("as loaded", 0x69, False, None, None), ("all zero, capture 1", 0x00, True, 0, 0), ("all zero, capture 2", 0x00, True, 0, 0),
                          ("all one, capture 1", 0xFF, True, 1, 1), ("all one, capture 2", 0xFF, True, 1, 1),
                          ("all zero again, capture 1", 0x00, True, 0, 2), ("all zero again, capture 2", 0x00, True, 0, 2)])
        self.assertEqual(len({x["name"] for x in s}), 7)
        self.assertEqual(s3_2_judge.levels_of(s), [(0, [1, 2]), (1, [3, 4]), (0, [5, 6])])
        self.assertEqual((st.LEVELS, st.CAPTURES_A_LEVEL), ((0, 1, 0), 2), "all zero, all one, all zero; each captured twice (sections 4 and 26)")

    def test_the_list_of_accesses_state_by_state(self) -> None:
        reg = st.registers(DESIGN)
        off = {v - PL: k for k, v in reg.items()}
        kinds = {st.A_READ: "read", st.A_WRITE: "write", st.A_EXPECT: "must", st.A_MARK: "mark"}
        states: list[list] = [[]]
        for kind, addr, value in st.entries(DESIGN):
            if kind == st.A_MARK:
                states[-1].append("FRAMES" if value == st.MARK_FRAMES else "END")
                if value == st.MARK_END:
                    states.append([])
            else:
                states[-1].append((kinds[kind], off[addr - PL]) + (() if kind == st.A_READ else (value,)))
        self.assertEqual(states.pop(), [])
        self.assertEqual(len(states), 7)
        self.assertEqual(states[0], [("must", "PROBES", 0x69), ("must", "COUNTS", 0), ("read", "COUNT"), ("read", "COUNT"), ("write", "STOP", 1), ("must", "STOP", 1),
                                     ("read", "COUNT"), ("read", "COUNT"), "FRAMES", ("read", "COUNT"), ("must", "PROBES", 0x69), "END"])
        for s, p in enumerate((0x00, 0x00, 0xFF, 0xFF, 0x00, 0x00), 1):
            want = [("write", "PROBES", p), ("must", "PROBES", p), ("read", "COUNT"), ("write", "CAPTURE", 1), ("must", "PROBES", p), ("read", "COUNT"),
                    ("must", "COUNTS", s | s << 16), "FRAMES", ("must", "PROBES", p), ("read", "COUNT")]
            self.assertEqual(states[s], want + ([("write", "STOP", 0), ("read", "COUNT"), ("read", "COUNT")] if s == 6 else []) + ["END"], s)
        # state 0 is S3.1's state as loaded, and a captured state S3.1's, entry for entry: what the board has run
        e31, e32 = st31.entries(DESIGN), st.entries(DESIGN)
        self.assertEqual(e32[:12], e31[:12])
        self.assertEqual([x for x in e32[12:23]], [x for x in e31[12:23]], "state 1 is S3.1's first captured state: all zero")
        self.assertEqual(len(st.entries(DESIGN)), 81)
        self.assertEqual(st9.may_write(st.entries(DESIGN), DESIGN), 1 << STOP | 1 << PROBES | 1 << CAPTURE)

    def test_the_two_rules_of_the_list_and_what_breaks_them(self) -> None:
        """Section 21: a capture takes every flip-flop of the design. PROBES is written before every capture, and the
        last read before a capture is of the stopped counter. The list keeps both, and a list that does not is refused
        by what holds it — whatever made it."""
        reg = st.registers(DESIGN)
        e = st.entries(DESIGN)
        st.held_to_the_rules(e, DESIGN)
        writes = [i for i, x in enumerate(e) if x[:2] == (st.A_WRITE, reg["PROBES"])]
        captures = [i for i, x in enumerate(e) if x[:2] == (st.A_WRITE, reg["CAPTURE"])]
        self.assertEqual((len(writes), len(captures)), (6, 6))
        for w, c in zip(writes, captures):
            self.assertLess(w, c)
            self.assertEqual(e[c - 1], (st.A_READ, reg["COUNT"], 0), "the entry before a capture is a read of the counter")
        for a, b in zip(captures, writes[1:]):
            self.assertLess(a, b, "and after every capture PROBES is written again before the next")
        once = [x for i, x in enumerate(e) if i != writes[1]]                # the second capture of all zero without its write of PROBES
        with self.assertRaisesRegex(ValueError, "capture 2 is made with no write of PROBES since the capture before it"):
            st.held_to_the_rules(once, DESIGN)
        probes_last = list(e); probes_last[captures[2] - 1] = (st.A_EXPECT, reg["PROBES"], 0xFF)   # the probes read last before a capture
        with self.assertRaisesRegex(ValueError, "the last read before capture 3 is not of the stopped counter"):
            st.held_to_the_rules(probes_last, DESIGN)
        running = [x for x in e if x[:2] != (st.A_WRITE, reg["STOP"])]         # the counter never stopped
        with self.assertRaisesRegex(ValueError, "the last read before capture 1 is not of the stopped counter"):
            st.held_to_the_rules(running, DESIGN)
        counts_last = list(e); counts_last[captures[0] - 1] = (st.A_READ, reg["COUNTS"], 0)
        with self.assertRaisesRegex(ValueError, "the last read before capture 1 is not of the stopped counter"):
            st.held_to_the_rules(counts_last, DESIGN)
        # the count of loads at the six captures, by the list: odd then even in every level
        loads, at = 0, []
        for kind, addr, _ in e:
            loads += (kind, addr) == (st.A_WRITE, reg["PROBES"])
            if (kind, addr) == (st.A_WRITE, reg["CAPTURE"]):
                at.append(loads)
        self.assertEqual(at, [1, 2, 3, 4, 5, 6])
        for b in range(3):                                                   # every bit of it that changes at all differs between the two captures of some level
            pairs = [(at[i] >> b & 1, at[i + 1] >> b & 1) for i in (0, 2, 4)]
            self.assertTrue(any(x != y for x, y in pairs), (b, pairs))

    def test_the_shares_of_the_device_and_how_many_reads_a_run_holds(self) -> None:
        self.assertEqual(st.reads_a_run(DESIGN), 77)
        plan = st.plan("find", 0, DESIGN, CENSUS)
        self.assertEqual((len(plan["states"]), len(plan["log"])), (7, 68))
        self.assertLessEqual(st9.result_words(7, 77, 68), st9.RESULT_MAX_WORDS)
        self.assertGreater(st9.result_words(7, 78, 68), st9.RESULT_MAX_WORDS, "one read more and the result does not fit its area")
        every = st.shares(CENSUS, DESIGN)
        self.assertEqual(len(every), 19)
        self.assertEqual([len(s) for s in every], [72, 68, 68, 70, 70, 70, 70, 68, 70, 72, 68, 70, 70, 68, 72, 68, 70, 68, 48])
        lay = s2_2_shares.layout(CENSUS)
        addresses = [far + j for s in every for far, n in s for j in range(n)]
        self.assertEqual((len(addresses), len(set(addresses)), set(addresses)), (3864, 3864, set(lay["block0"])), "every address of block type 0, once")
        self.assertEqual([r for s in every for r in s], [r for col in s2_2_shares.columns(lay) for r in s2_2_shares.reads_of(col)], "whole columns, in the census's order")
        for k in range(len(every)):
            p = st.plan("find", k, DESIGN, CENSUS)
            self.assertLessEqual(p["result_words"], st9.RESULT_MAX_WORDS, k)
            self.assertEqual((p["reads"], p["share"], p["kind"], p["may_write"]), (every[k], k, "find", 0x01011000))
        self.assertEqual([len(s) for s in SHARES], [7, 10, 3], "the made-up device")

    def test_what_is_no_run_of_the_step_has_no_plan(self) -> None:
        for kind, share, says in (("code", 0, "no run of the kind 'code'"), ("find", None, "a run of S3.2 is of one share of 19: which"),
                                  ("find", 19, "of one share of 19"), ("find", -1, "of one share of 19")):
            with self.assertRaisesRegex(ValueError, says):
                st.plan(kind, share, DESIGN, CENSUS)
        with self.assertRaisesRegex(ValueError, "does not give eight probes one initial value each"):
            st.plan("find", 0, dict(DESIGN, probes=dict(DESIGN["probes"], count=7)), CENSUS)
        with self.assertRaisesRegex(ValueError, "a column of 30 frames needs 10 reads; a run's list holds 9"):
            st.shares(KNOWN["census"], dict(KNOWN, reads_a_run=9))
        for design in (None, True, [], "s3a", 5):                           # the review of 38512cf, point 2: these raised AttributeError
            with self.subTest(repr(design)):
                with self.assertRaisesRegex(ValueError, "the design's record is no record: the shares cannot be made"):
                    st.shares(KNOWN["census"], design)
                with self.assertRaises(ValueError):
                    st.plan("find", 0, design, CENSUS)
        with self.assertRaisesRegex(ValueError, "the result would have 586776 words; its area holds 262144"):
            st.plan("find", 0, dict(DESIGN, reads_a_run=178), CENSUS)      # S2.2's shares, which three states fitted and seven do not
        with self.assertRaisesRegex(ValueError, "the result would have 317976 words; its area holds 262144"):
            st.plan("find", 0, dict(DESIGN, reads_a_run=100), CENSUS)      # 94 reads: over the area by less than its size
        reg = st.registers(DESIGN)
        drifted = [x for x in st.entries(DESIGN)]
        drifted.remove((st.A_WRITE, reg["PROBES"], 0xFF))                   # a list as a later change might make it: one write of PROBES for all one
        with unittest.mock.patch.object(st, "entries", lambda design: drifted):
            with self.assertRaisesRegex(ValueError, "is made with no write of PROBES since the capture before it"):
                st.plan("find", 0, DESIGN, CENSUS)

    def test_the_set_and_the_judge_s_numbers(self) -> None:
        H9.prepared()
        e = json.loads(s1a_run.STAGES["s3_2"]["expected"].read_text())
        f = json.loads(s1a_run.STAGES["s2_5f"]["expected"].read_text())
        self.assertEqual([i for i in range(32) if e["params"][i] != f["params"][i]], [26], "the set of S2.5, part 1, but for the design's identification")
        self.assertEqual((int(e["params"][26], 16), int(e["params"][1], 16), int(e["params"][2], 16), int(e["params"][5], 16)), (ID, 1, 9, 0xB99))
        built = json.loads((ROOT / "pl" / "s3a" / "build.json").read_text())["bitstream"]
        self.assertEqual((e["pl_design"]["sha256"], e["pl_design"]["card_name"], e["image_sha256"]),
                         (built["sha256"], "s3a.bit", json.loads(s1a_run.STAGES["s3_1c"]["expected"].read_text())["image_sha256"]))
        self.assertNotIn("list", e); self.assertNotIn("acc", e)
        self.assertEqual((s1a_run.PLANS_AT_RUN_TIME["s3_2"], s1a_run.PLANNED_BY["s3_2"], s1a_run.STAGES["s3_2"]["judge"]), ("find", st, s3_2_judge))
        x = s1a_run.with_plan("s3_2", e, 18)
        self.assertEqual((x["plan"], x["records"], x["result_words"]),
                         ({"kind": "find", "share": 18, "states": 7, "entries": 81, "accesses": 68, "reads": 48, "frames": 144, "first": "0x00401a00", "last": "0x00401ba9"},
                          4 + 7 * 48, 216 + (4 + 7 * 48) * 480))
        self.assertEqual([int(x["params"][i], 16) for i in (7, 16, 18, 19)], [7, 48, 81, 0x01011000])
        # the judge's own numbers for the layout are the plan's, and no plan is made when the judge is loaded
        plan = st.plan("find", 0, DESIGN, CENSUS)
        self.assertEqual((s3_2_judge.LOG_ACCESSES, s3_2_judge.HDR, s3_2_judge.REC, s3_2_judge.STAGE), (len(plan["log"]), 64 + 16 + 2 * len(plan["log"]), 480, 9))
        for module in ("s3_2_judge.py", "s3_2_chain.py"):
            loaded = [n for n in ast.walk(ast.parse((ROOT / "host" / module).read_text())) if isinstance(n, ast.Assign) and n.col_offset == 0
                      and any(w in ast.unparse(n.value) for w in ("plan(", "shares(", "read_text(", "entries("))]
            self.assertEqual(loaded, [], f"{module}: nothing of the design or the census is read when it is loaded")
        alike = sorted(name for name, m in s1a_run.STAGES.items() if (m["judge"].HDR, m["judge"].REC) == (216, 480))
        self.assertEqual(alike, ["s3_2", "s3_4f"], "one other stage's result has this layout: part 1 of S3.4, whose list of accesses is this one's entry for entry "
                         "(docs/s3_plan.md, section 45); the design's identification, which each judge holds a result to, tells the two apart")

    def test_the_run_script_wants_a_share(self) -> None:
        H9.prepared()
        out = Path(scratch_dirs.mkdtemp(prefix="smdry32_")) / "run"
        for args, code, says in ((["--share", "3"], 0, "share 3: 7 states, 81 entries in the list of accesses, 70 reads a state"),
                                 ([], 2, "REFUSED"), (["--share", "19"], 2, "REFUSED: a run of S3.2 is of one share of 19: which?")):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s3_2", *args, "--out", str(out), "--dry-run"], capture_output=True, text=True)
            self.assertEqual(p.returncode, code, p.stdout + p.stderr)
            self.assertIn(says, p.stdout)
        self.assertFalse(out.exists(), "a dry run makes nothing")


class TheClassesOfBits(unittest.TestCase):
    LEVELS = [(0, [1, 2]), (1, [3, 4]), (0, [5, 6])]

    def sort(self, readings: str) -> str:
        m = s3_2_judge.sorted_word([int(c) for c in readings], self.LEVELS)
        names = [n for n, mask in m.items() if mask & 1]
        self.assertEqual(len(names), 1, (readings, names))
        self.assertTrue(all(mask >> 1 == (0x7FFFFFFF if n == "untouched" else 0) for n, mask in m.items()), "a bit that reads zero throughout is untouched")
        return names[0]

    def test_every_one_of_the_128_ways_seven_readings_can_go_is_one_class(self) -> None:
        by: dict[str, list[str]] = {}
        for n in range(128):
            r = f"{n:07b}"
            by.setdefault(self.sort(r), []).append(r)
        self.assertEqual({k: len(v) for k, v in by.items()}, {"untouched": 2, "changed": 2, "candidate": 2, "candidate_inverted": 2, "restless": 112, "none": 8})
        self.assertEqual(sorted(by["untouched"]), ["0000000", "1111111"])
        self.assertEqual(sorted(by["changed"]), ["0111111", "1000000"])
        self.assertEqual(sorted(by["candidate"]), ["0001100", "1001100"], "zero, one, zero — whatever it read as loaded")
        self.assertEqual(sorted(by["candidate_inverted"]), ["0110011", "1110011"])
        self.assertEqual(sorted(by["none"]), ["0000011", "0001111", "0110000", "0111100", "1000011", "1001111", "1110000", "1111100"],
                         "it changed between levels, did not go back to where it began, and no level's two readings differ")

    def test_what_the_step_s_cases_are(self) -> None:
        for readings, name, what in (("1001100", "candidate", "a probe whose initial value is one"), ("0110011", "candidate_inverted", "a probe shown inverted"),
                                     ("0111111", "changed", "the stop: zero as loaded, set at every capture"),
                                     ("0101010", "restless", "bit 0 of the count of loads with PROBES written before every capture"),
                                     ("0110011", "candidate_inverted", "and with PROBES written once a level: a ninth bit that follows"),
                                     ("0000111", "restless", "bit 2 of a count that goes 1 to 6"), ("0000011", "none", "a bit that changed once and stayed")):
            self.assertEqual(self.sort(readings), name, what)

    def test_the_bits_of_a_word_are_sorted_each_by_itself(self) -> None:
        ws = [sum(int(r[s]) << b for b, r in enumerate(("0000000", "1001100", "0110011", "0111111", "0101010", "0000011"))) for s in range(7)]
        m = s3_2_judge.sorted_word(ws, self.LEVELS)
        self.assertEqual((m["candidate"], m["candidate_inverted"], m["changed"], m["restless"], m["none"]), (1 << 1, 1 << 2, 1 << 3, 1 << 4, 1 << 5))
        self.assertEqual(m["untouched"], 0xFFFFFFFF & ~0x3E)
        self.assertEqual(sum(m.values()), 0xFFFFFFFF)

    def test_states_that_make_no_levels(self) -> None:
        s = st.states(DESIGN)
        for name, states, says in (("no state as loaded", s[1:], "not one as loaded and then captures only"),
                                   ("a second state without a capture", s[:3] + [s[0]] + s[3:], "not one as loaded and then captures only"),
                                   ("one level only", s[:3], "not both values of the probes"),
                                   ("a level captured once", s[:2] + s[3:], "each captured at least twice"),
                                   ("a level whose captures do not stand together", [s[0], s[1], s[3], s[2], s[4], s[5], s[6]], "do not stand together"),
                                   ("all zero again taken with all zero", [s[0], s[1], s[2], s[5], s[6], s[3], s[4]], "do not stand together")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, says):
                    s3_2_judge.levels_of(states)


class ARun(unittest.TestCase):
    made: dict = {}

    def clean(self, share: int):
        if share not in ARun.made:
            rec, u, out, exp = run32(share)
            ARun.made[share] = (rec, u, out, exp, words_of(out), planned(exp))
        return ARun.made[share]

    def judged(self, share: int = 1, words=None, plan=None, known=KNOWN):
        rec, u, out, exp, w, p = self.clean(share)
        return s3_2_judge.judge(list(w) if words is None else words, known, list(p) if plan is None else plan)

    def test_the_share_with_the_probes(self) -> None:
        rec, u, out, exp, w, p = self.clean(1)
        self.assertEqual((rec["verdict"], rec["problems"], rec["judge"], rec["plan"]["share"], rec["pl_source"]), ("PASS", [], "PASS", 1, "card"))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], len(v["records"])), ("PASS", [], 4 + 7 * 10))
        self.assertEqual(v["run"], {"kind": "find", "share": 1, "states": [s["name"] for s in st.states(DESIGN)], "went_through": True})
        self.assertEqual([l for l in u.twin_lines if l.startswith("VIOLATION")], [])
        acc = pl_accesses(u)
        self.assertEqual(len(acc), 68)
        self.assertEqual([x for x in acc if x[0] == "W"], [("W", STOP, 1)] + [x for p in (0x00, 0x00, 0xFF, 0xFF, 0x00, 0x00) for x in (("W", PROBES, p), ("W", CAPTURE, 1))] + [("W", STOP, 0)])
        pl = v["pl"]
        self.assertEqual((pl["accesses"], pl["code"], pl["id"], pl["loads"], pl["states_gone_through"]), (68, "0x0", "0x53334131", 6, 7))
        self.assertEqual([(c["probes"], c["stop"]) for c in pl["captures"]], [("0x00", 1), ("0x00", 1), ("0xff", 1), ("0xff", 1), ("0x00", 1), ("0x00", 1)])
        self.assertEqual(pl["probes_read"], ["0x69", "0x69"] + [f"{x:#04x}" for x in (0x00, 0x00, 0xFF, 0xFF, 0x00, 0x00) for _ in range(3)])
        self.assertEqual((len(pl["counter"]["ran"]), pl["counter"]["stood_across_a_capture"]), (2, 6))
        self.assertEqual(v["registers"]["CTL0"]["value"], CTL0)
        self.assertEqual(v["reference_frame"], {"same_first_and_last": True, "bits_that_differ": 0})
        f = v["finding"]
        self.assertEqual(f["frames"], 30)
        self.assertEqual(f["bits"], {"untouched": 30 * 101 * 32 - 8, "changed": 0, "candidate": 5, "candidate_inverted": 3, "restless": 0, "none": 0})
        self.assertEqual(where(v, "candidates"), sorted((far, word, bit) for _, far, word, bit, _ in PROBE_PLACES))
        by_place = {(int(e["far"], 16), e["word"], e["bit"]): e for e in f["candidates"]}
        for k, far, word, bit, inv in PROBE_PLACES:
            e = by_place[(far, word, bit)]
            self.assertEqual((e["inverted"], e["as_loaded"]), (bool(inv), (0x69 >> k & 1) ^ inv), f"probe {k}: as loaded its place shows its initial value, in the place's sense")
        self.assertEqual(sum((e["as_loaded"] ^ int(e["inverted"])) << k for k, e in enumerate(by_place[p[1:4]] for p in PROBE_PLACES)), 0x69)
        self.assertEqual(sum(e["as_loaded"] for e in f["candidates"]), 5, "as they read, five ones; in their sense, the four of 0x69")
        self.assertEqual((f["changed"], f["restless"], f["none"]), ([], [], []))

    def test_the_other_flip_flops_of_the_design(self) -> None:
        rec, u, out, exp, w, p = self.clean(0)
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], v["run"]["share"]), ("PASS", [], 0))
        f = v["finding"]
        log = [(w[80 + 2 * i], w[81 + 2 * i]) for i in range(68)]
        count_at_the_captures = {value for i, (addr, value) in enumerate(log) if addr == (PL | 0x08) and i + 1 < 68 and log[i + 1][0] == (PL | CAPTURE | 1)}
        self.assertEqual(len(count_at_the_captures), 1, "the stopped counter is one word at every capture")
        count = count_at_the_captures.pop()
        ones = [b for b in range(4) if count >> b & 1]
        self.assertEqual(where(v, "changed"), sorted([(0xA01, 3, 7)] + [(0xA80, 1, b) for b in ones]), "the stop, and the bits of the stopped counter that are one")
        self.assertEqual(where(v, "restless"), sorted([(0xB00, 2, 1 + b) for b in range(3)] + [(0xB03, 4, b) for b in range(2)]), "the two counts")
        self.assertEqual({e["readings"] for e in f["restless"] if e["far"] == "0x00000b00" and e["bit"] == 1}, {"0101010"}, "bit 0 of the count of loads: 1 to 6")
        self.assertEqual((f["bits"]["candidate"], f["bits"]["candidate_inverted"], f["bits"]["none"], f["bits"]["changed"], f["bits"]["restless"]), (0, 0, 0, 1 + len(ones), 5))
        self.assertEqual(f["frames"], 17)
        rec, u, out, exp, w, p = self.clean(2)
        v = verdict(out)
        self.assertEqual((v["verdict"], v["run"]["share"], v["finding"]["frames"], where(v, "changed")), ("PASS", 2, 8, [(0x400A01, 9, 0)]))
        self.assertEqual(v["finding"]["changed"][0]["as_loaded"], 1, "shown inverted: one as loaded, zero after every capture")

    def test_it_is_judged_again_from_its_raw_words_as_it_was(self) -> None:
        """A rehearsal of storing: the result taken again as the audit of stored evidence takes a run whose lists are
        planned at run time — the plan made again from the record's share."""
        rec, u, out, exp, w, p = self.clean(1)
        stored = json.loads((out / "run.json").read_text())
        self.assertEqual((stored["stage"], stored["plan"]["share"]), ("s3_2", 1))
        raw = (out / "result.bin").read_bytes()
        again = s1a_run.with_plan(stored["stage"], json.loads(s1a_run.STAGES[stored["stage"]]["expected"].read_text()), stored["plan"]["share"], KNOWN)
        now = s1a_run.STAGES[stored["stage"]]["judge"].judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, s1a_run.planned_words(again))
        self.assertEqual(json.loads(json.dumps(now)), verdict(out))
        self.assertEqual(f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}", stored["board_crc32"])
        self.assertEqual((out / "acc.bin").read_bytes(), s1a_run.acc_bytes(again))
        self.assertEqual((out / "list.bin").read_bytes(), s1a_run.list_bytes(again))

    def test_the_command(self) -> None:
        for args in ([], ["x.bin"], ["x.bin", "one"], ["x.bin", "1", "2"]):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_2_judge.py"), *args], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (2, ""), args)
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_2_judge.py"), "x.bin", "19"], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout.strip()), (2, "no plan for that run: a run of S3.2 is of one share of 19: which?"))
        # the review of 38512cf, point 3: a file that is not there ended this command, and those of S3.1's two judges, in a traceback
        nowhere = Path(scratch_dirs.mkdtemp(prefix="smnone_")) / "result.bin"
        for command in (["s3_2_judge.py", str(nowhere), "0"], ["s3_1c_judge.py", str(nowhere)], ["s3_1r_judge.py", str(nowhere)], ["s3_2_judge.py", str(nowhere.parent), "0"]):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / command[0]), *command[1:]], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (2, ""), command)
            self.assertTrue(p.stdout.startswith("the result cannot be read: "), p.stdout)

    # ---- what may come out (section 26), a run at a time
    def test_outcome_2_no_capture_takes(self) -> None:
        rec, u, out, exp = run32(1, fault="capnone")
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []), "the design is as it should be from its own side: the pulses are made and counted")
        self.assertEqual(v["finding"]["bits"], {"untouched": 30 * 101 * 32, "changed": 0, "candidate": 0, "candidate_inverted": 0, "restless": 0, "none": 0})

    def test_outcome_3_only_the_first_capture_takes(self) -> None:
        for how in ({"fault": "caponce"}, {"env": {"SM_CREG": "cor0:02803fe5"}}):
            rec, u, out, exp = run32(1, **how)
            v = verdict(out)
            self.assertEqual((v["verdict"], v["problems"]), ("PASS", []))
            b = v["finding"]["bits"]
            self.assertEqual((b["candidate"], b["candidate_inverted"], b["restless"], b["none"], b["changed"]), (0, 0, 0, 0, 4),
                             "the first capture found the probes all zero: the four whose initial value is one changed, and stayed")
            self.assertEqual(where(v, "changed"), sorted((far, word, bit) for k, far, word, bit, _ in PROBE_PLACES if 0x69 >> k & 1))

    def test_outcome_4_and_5_fewer_or_more_places_follow(self) -> None:
        rec, u, out, exp = run32(1, places=PROBE_PLACES[:7])
        self.assertEqual((verdict(out)["verdict"], verdict(out)["finding"]["bits"]["candidate"] + verdict(out)["finding"]["bits"]["candidate_inverted"]), ("PASS", 7))
        rec, u, out, exp = run32(1, places=PROBE_PLACES + [(3, 0xB90, 77, 31, 0)])       # something else that holds what probe 3 holds
        v = verdict(out)
        self.assertEqual((v["verdict"], v["finding"]["bits"]["candidate"] + v["finding"]["bits"]["candidate_inverted"]), ("PASS", 9))
        self.assertIn((0xB90, 77, 31), where(v, "candidates"))

    def test_outcome_6_a_bit_of_no_class_fails_the_run(self) -> None:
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

    def test_outcome_7_a_capture_disturbs_the_design(self) -> None:
        for fault, says, status in (("capdisturbs", "the PL block's code is", 0xA00), ("capmoves", "the stopped counter read", 1), ("capuncounted", "the PL block's code is", 0xA00)):
            with self.subTest(fault):
                rec, u, out, exp = run32(1, fault=fault)
                v = verdict(out)
                self.assertEqual((rec["verdict"], v["verdict"]), ("FAIL", "FAIL"))
                self.assertEqual(int(v["header"]["status"], 16) & 0xF00 if status != 1 else int(v["header"]["status"], 16), status)
                if status != 1:
                    self.assertEqual(v["run"]["went_through"], False)
                    self.assertEqual(v["finding"]["frames"], 0, "a run that stopped has no finding")
                else:
                    self.assertTrue(has(v, says))
                    self.assertTrue(has(v, "the counter was held across 0 of 6 capture(s)"))

    def test_outcome_9_an_error_bit_or_done_gone_after_a_capture(self) -> None:
        for fault in ("caperr", "capdrop"):
            rec, u, out, exp = run32(1, fault=fault)
            v = verdict(out)
            self.assertEqual((rec["verdict"], v["verdict"], v["run"]["went_through"]), ("FAIL", "FAIL", False), fault)
            self.assertNotEqual(int(v["header"]["status"], 16), 1)

    def test_outcome_10_the_reference_frame_reads_otherwise_at_the_end(self) -> None:
        """A device on which a probe shows in the reference frame, which the share of this run holds: the image holds
        its last reading to its first and ends the run as a health stop; the judge fails it."""
        rec, u, out, exp = run32(1, places=[(0, 0xB99, 5, 5, 0)] + PROBE_PLACES[1:])
        v = verdict(out)
        self.assertEqual((rec["verdict"], v["verdict"], int(v["header"]["status"], 16)), ("FAIL", "FAIL", 0x300))
        self.assertTrue(has(v, "the run did not complete: status 0x300"))
        self.assertEqual((v["run"]["went_through"], v["finding"]["frames"]), (False, 0))

    def test_ctl0_that_is_another_after_the_captures(self) -> None:
        rec, u, out, exp = run32(1, fault="capctl0")
        self.assertTrue(has(verdict(out), "CTL0 does not read the same before and after"))

    # ---- the lists and what is known
    def test_a_list_that_breaks_a_rule_and_why_the_rule_is_there(self) -> None:
        """PROBES written once a level: the prober takes the list, the design does what it is asked — and bit 0 of the
        count of loads follows the levels inverted. The judge says the list is not the plan's and that a capture was
        made with no write of the probes before it; the made-up device shows the ninth bit that follows."""
        reg = st.registers(DESIGN)

        def once_a_level(exp: dict) -> dict:
            acc = [int(x, 16) for x in exp["acc"]]
            pairs = [acc[i:i + 2] for i in range(0, len(acc), 2)]
            writes = [i for i, (a, _) in enumerate(pairs) if a == (PROBES | st.A_WRITE)]
            counts = [i for i, (a, _) in enumerate(pairs) if a == (COUNTS | st.A_EXPECT)]
            for k in (1, 3, 5):                                             # the second write of every level becomes a reading of the counter
                pairs[writes[k]] = [0x08 | st.A_READ, 0]
            for n, i in enumerate(counts[1:], 1):                           # and the counts expected are what that gives
                pairs[i][1] = (n + 1) // 2 | n << 16
            return dict(exp, acc=[f"{x:08x}" for pair in pairs for x in pair])
        rec, u, out, exp = run32(0, change=once_a_level)
        v = verdict(out)
        self.assertEqual(int(v["header"]["status"], 16), 1, "the prober and the design went through with it")
        self.assertTrue(has(v, "the list of accesses is not the one the plan makes for this run"))
        self.assertEqual(sum(1 for p in v["problems"] if "a capture with no write of the probes since the capture before it" in p), 3)
        self.assertEqual(v["verdict"], "FAIL")
        again = s3_2_judge.judge(words_of(out), KNOWN, planned(exp))
        self.assertEqual(again["problems"], v["problems"])
        # the frames of that run, sorted all the same: the count of loads goes 1, 1, 2, 2, 3, 3, and its bit 0 follows
        # the levels inverted — a candidate in a share that holds no probe
        f = v["finding"]
        self.assertEqual((f["frames"], f["bits"]["candidate"], f["bits"]["candidate_inverted"]), (17, 0, 1))
        self.assertEqual(f["candidates"], [{"far": "0x00000b00", "word": 2, "bit": 1, "inverted": True, "as_loaded": 0}])
        self.assertEqual(f["none"], [{"far": "0x00000b00", "word": 2, "bit": 2, "readings": "0001111"}], "and its bit 1 changed once and stayed: a bit of no class")
        self.assertTrue(has(v, "1 bit(s) changed between the levels, follow nothing and are not restless"))
        self.assertEqual([e for e in f["restless"] if e["far"] == "0x00000b00"], [], "neither is restless: nothing would have kept them out")
        with self.assertRaisesRegex(ValueError, "no write of PROBES since the capture before it"):
            st.held_to_the_rules([(x & 3, PL + (x & ~3) if x & 3 != st.A_MARK else 0, y) for x, y in zip(*[iter(int(z, 16) for z in exp["acc"])] * 2)], DESIGN)

    def test_the_probes_read_last_before_a_capture_is_said(self) -> None:
        rec, u, out, exp, w, p = self.clean(1)
        w = list(w)
        at = next(i for i in range(68) if w[80 + 2 * i] == (PL | CAPTURE | 1))
        self.assertEqual(w[80 + 2 * (at - 1)], PL | 0x08)
        w[80 + 2 * (at - 1)] = PL | PROBES                                   # the log says the probes were read there, not the counter
        w[80 + 2 * (at - 1) + 1] = 0
        v = self.judged(words=w)
        self.assertTrue(has(v, f"PL access {at}: the last read before the capture was not of the counter"))

    def test_lists_and_words_that_are_not_the_plan_s(self) -> None:
        rec, u, out, exp, w, p = self.clean(1)
        w, p = list(w), list(p)
        p[19] |= 1 << 0x14
        w[32 + 19] |= 1 << 0x14
        self.assertTrue(has(self.judged(words=w, plan=p), "the run's word of what it may write is 0x01111000; the plan's lists write 0x01011000"))
        v = self.judged(known=dict(KNOWN, reads_a_run=12))                   # the reads are a share of another cut
        self.assertTrue(has(v, "no plan can be made for the run: the list of reads is no share of the census's addresses of block type 0"))
        self.assertEqual((v["run"]["kind"], v["finding"]["frames"]), (None, 0))

    def test_what_is_known_must_be_this_design_s_record_and_the_census(self) -> None:
        for name, known, says in (("no probes", {k: x for k, x in KNOWN.items() if k != "probes"}, "the design's registers and the probes' initial values were not given"),
                                  ("a probe that is nothing", dict(KNOWN, probes=dict(DESIGN["probes"], cells=dict(DESIGN["probes"]["cells"], **{"0": None}))),
                                   "the design's record is not one of a design with eight probes behind these registers: ValueError"),
                                  ("registers that are a list", dict(KNOWN, registers=list(DESIGN["registers"])), "the design's record is not one of a design with eight probes"),
                                  ("the record of s2a", dict(json.loads((ROOT / "pl" / "s2a" / "design.json").read_text()), census=KNOWN["census"], probes=DESIGN["probes"], reads_a_run=10),
                                   "the design's record is not one of a design with eight probes"),
                                  ("no census", {k: x for k, x in KNOWN.items() if k != "census"}, "the census was not given"),
                                  ("`true`", True, "the census was not given"), ("nothing", None, "the census was not given")):
            with self.subTest(name):
                v = self.judged(known=known)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(has(v, says), v["problems"][:4])
                self.assertEqual(v["finding"]["frames"], 0)

    def test_a_run_that_stopped_has_no_finding_and_is_not_held_to_what_a_whole_run_shows(self) -> None:
        rec, u, out, exp = run32(1, fault="probesinit")
        v = verdict(out)
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["finding"]["frames"], v["pl"]["states_gone_through"]), ("FAIL", False, 0, 0))
        self.assertEqual([p for p in v["problems"] if "the step makes" in p or "held across" in p or "not seen to run" in p or "was not read cleanly both" in p], [])

    def test_what_a_run_that_went_through_is_held_to(self) -> None:
        def seven_ones(exp: dict) -> dict:                                  # a list that goes through: all one is seven probes, written and held so
            acc = [int(x, 16) for x in exp["acc"]]
            for i in range(0, len(acc), 2):
                if acc[i] & ~3 == PROBES and acc[i + 1] == 0xFF:
                    acc[i + 1] = 0x7F
            return dict(exp, acc=[f"{x:08x}" for x in acc])
        rec, u, out, exp = run32(1, change=seven_ones)
        v = verdict(out)
        self.assertEqual((int(v["header"]["status"], 16), v["run"]["went_through"]), (1, True))
        self.assertTrue(has(v, "the list of accesses is not the one the plan makes for this run"))
        self.assertTrue(has(v, "the log has 6 capture(s) at ['0x00', '0x00', '0x7f', '0x7f', '0x00', '0x00']; the step makes 6, at ['0x00', '0x00', '0xff', '0xff', '0x00', '0x00']"))
        self.assertEqual(v["finding"]["bits"]["candidate"] + v["finding"]["bits"]["candidate_inverted"], 7, "and seven places follow")
        w = list(self.clean(1)[4])
        last = 216 + (4 + 7 * 10 - 1) * 480                                  # the last record: the reference frame read again
        w[last + 76 + 101 + 3] ^= 1 << 4
        v = self.judged(words=w)
        self.assertEqual(v["reference_frame"], {"same_first_and_last": False, "bits_that_differ": 1})
        self.assertTrue(has(v, "the reference frame, read after the last state, differs from its first reading in 1 bit(s)"))
        rec, u, out, exp = run32(1, fault="countstuck")                     # a counter that does not go on with the stop clear
        v = verdict(out)
        self.assertEqual(int(v["header"]["status"], 16), 1)
        self.assertEqual(sum(1 for x in v["problems"] if "twice with the stop clear" in x), 2)

        def never_started_again(exp: dict) -> dict:                         # a list that goes through and never clears the stop: the counter is read there instead
            acc = [int(x, 16) for x in exp["acc"]]
            at = max(i for i in range(0, len(acc), 2) if acc[i] == (STOP | st.A_WRITE))
            acc[at:at + 2] = [0x08 | st.A_READ, 0]
            return dict(exp, acc=[f"{x:08x}" for x in acc])
        rec, u, out, exp = run32(1, change=never_started_again)
        v = verdict(out)
        self.assertEqual((int(v["header"]["status"], 16), v["run"]["went_through"]), (1, True))
        self.assertTrue(has(v, "the counter was not seen to run before the stop and again after it"))

    def test_the_log_s_walk_is_the_one_of_s3_1(self) -> None:
        self.assertIs(s3_2_judge.the_log, s3_1c_judge.the_log)
        rec, u, out, exp, w, p = self.clean(1)
        w = list(w)
        at = next(i for i in range(68) if w[80 + 2 * i] == (PL | PROBES) and i > 20)
        w[80 + 2 * at + 1] ^= 0x10                                           # a reading of the probes after a capture that is another
        self.assertTrue(has(self.judged(words=w), f"PL access {at}: the probes read"))


class TheChain(unittest.TestCase):
    """The chain over the made-up device: three shares."""

    def setUp(self) -> None:
        H9.prepared()
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain32_")) / "chain"
        self.base = json.loads(s1a_run.STAGES["s3_2"]["expected"].read_text())
        self.calls: list[int] = []

    def runner(self, per_run: dict | None = None, **kw):
        def run(share: int, out: Path) -> None:
            self.calls.append(share)
            run32(share, kw.get("known", KNOWN), out=out, **{k: v for k, v in kw.items() if k != "known"}, **(per_run or {}).get(share, {}))
        return run

    def drive(self, known: dict = KNOWN, **kw) -> dict:
        kw.setdefault("committed", lambda path: "")     # the directories here are in no repository: said to be committed, unless a test asks
        return s3_2_chain.drive(self.root, self.base, known, kw.pop("runner", self.runner()), **kw)

    def test_three_runs_and_the_eight_candidates(self) -> None:
        said: list[str] = []
        a = self.drive(say=said.append)
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [0, 1, 2], ["go on", "go on", "complete"]))
        c = a["closing"]
        self.assertEqual((c["problems"], c["addresses_read"], c["probes_in_the_design"], c["candidates"], c["candidates_inverted"]), ([], 55, 8, 8, 3))
        self.assertTrue(c["outcome"].startswith("1: 8 candidates, as many as the design has probes (3 inverted); as loaded, each in its own sense, 4 of them read one"), c["outcome"])
        self.assertEqual((c["candidates_read_one_as_loaded_in_their_sense"], c["ones_among_the_probes_initial_values"]), (4, 4))
        self.assertEqual((c["bits"]["none"], c["bits"]["restless"], c["restless_listed"], c["bits"]["candidate"], c["bits"]["candidate_inverted"]), (0, 5, 5, 5, 3))
        self.assertEqual(c["bits"]["changed"], c["changed_listed"])
        self.assertEqual(sum(c["bits"].values()), 55 * 101 * 32, "every bit of every frame read is in one class")
        self.assertEqual((c["ctl0"], c["ctl0_in_s2_2"], c["bit_5"]), ([CTL0], CTL0, {}))
        self.assertEqual(c["frames_with_candidates"], {"0x00000b84": 4, "0x00000b85": 4})
        self.assertEqual(sum(e["as_loaded"] for e in c["found"]), 5)
        self.assertEqual(sorted(s3_2_chain.place(e) for e in c["found"]), sorted(p[1:4] for p in PROBE_PLACES))
        self.assertEqual({e["run"] for e in c["found"]}, {"run01"})
        doc = json.loads((self.root / "candidates.json").read_text())
        self.assertEqual((doc["schema"], doc["label"], doc["candidates"], doc["candidates_inverted"], doc["design"], doc["probes_in_the_design"], len(doc["places"])),
                         ("s3_2_candidates", "closed-book in its programs", 8, 3, "s3a", 8, 8))
        self.assertEqual([(r["dir"], r["share"]) for r in doc["runs"]], [("run00", 0), ("run01", 1), ("run02", 2)])
        self.assertEqual((len(doc["restless"]), doc["frames_with_candidates"], doc["outcome"]), (5, c["frames_with_candidates"], c["outcome"]))
        self.assertNotIn("probe", json.dumps(doc["places"]), "which probe a place follows is not said")
        chain = json.loads((self.root / "chain.json").read_text())
        self.assertEqual((chain["state"], chain["shares"], chain["closing"]["outcome"], [r["candidates"] for r in chain["runs"]]), ("complete", 3, c["outcome"], [0, 8, 0]))
        self.assertNotIn("found", chain["closing"])
        self.assertTrue((self.root / "prober.bin").is_file(), "the image the runs were made with is kept with them")
        self.assertEqual(len(said), 3, "a line after each run")
        self.assertIn("run01: share 1, 30 addresses, 5 candidate(s) and 3 inverted, 0 changed, 0 restless, 0 of no class — go on", said)
        self.assertEqual(s3_2_chain.assess(self.root, self.base, KNOWN)["state"], "complete", "assessed again from what is stored")
        self.assertEqual((self.drive()["state"], self.calls), ("complete", [0, 1, 2]), "driven again, it runs nothing")

    def test_the_first_run_is_made_alone(self) -> None:
        a = self.drive(committed=s3_2_chain.committed)   # the real question, of a directory that is in no repository
        self.assertEqual((a["state"], self.calls, a.get("blocked")), ("go on", [0], None))
        self.assertTrue(a["held"].startswith("no second run before the first is committed"))
        a = self.drive(max_new=1)
        self.assertEqual((a["state"], self.calls, a["next_share"]), ("go on", [0, 1], 2))
        self.assertFalse((self.root / "candidates.json").exists())

    def test_one_run_at_a_time_as_the_owner_s_first_word_has_it(self) -> None:
        a = self.drive(max_new=1)
        self.assertEqual((a["state"], self.calls, a["next_share"], len(a["runs"])), ("go on", [0], 1, 1))
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["state"], "go on")

    def test_the_outcomes_the_closing_names(self) -> None:
        for name, kw, starts, n in (("2: nothing of a capture is seen", {"fault": "capnone"}, "2: no bit changed at any capture", 0),
                                    ("3: only the first capture takes", {"fault": "caponce"}, "3: ", 0),
                                    ("4: a probe that shows nowhere", {"places": PROBE_PLACES[:7] + OTHER_PLACES}, "4: 7 candidates, fewer than the design's 8 probes", 7),
                                    ("5: something else holds what a probe holds", {"places": PLACES + [(3, 0x400A80, 5, 5, 1)]}, "5: 9 candidates, more than the design's 8 probes", 9)):
            with self.subTest(name):
                self.setUp()
                a = self.drive(runner=self.runner(**kw))
                self.assertEqual((a["state"], self.calls, a["closing"]["problems"]), ("complete", [0, 1, 2], []), "the chain is complete, and says what it found")
                self.assertTrue(a["closing"]["outcome"].startswith(starts), a["closing"]["outcome"])
                self.assertEqual(a["closing"]["candidates"], n)
                self.assertEqual(json.loads((self.root / "candidates.json").read_text())["outcome"], a["closing"]["outcome"])
        self.assertIn("4 bit(s) changed and are the same at every capture", s3_2_chain.close([dict(r) for r in self.three(fault="caponce", places=PROBE_PLACES)], KNOWN)["outcome"])

    def three(self, **kw) -> list[dict]:
        self.setUp()
        return self.drive(runner=self.runner(**kw))["runs"]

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
        a = s3_2_chain.assess(self.root, self.base, KNOWN)
        self.assertEqual(a["state"], "halted")
        self.assertTrue(any("the stored result is not the one whose checksum the board gave" in w for w in a["why"]), "a result that was changed is not relied on")
        rec = json.loads((r / "run.json").read_text())                      # and with the record's checksum changed to fit: the judge is asked again, and fails it
        (r / "run.json").write_text(json.dumps(dict(rec, board_crc32=f"{zlib.crc32(bytes(raw)) & 0xFFFFFFFF:08x}"), indent=1) + "\n")
        a = s3_2_chain.assess(self.root, self.base, KNOWN)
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
        a = s3_2_chain.assess(self.root, self.base, KNOWN)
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
        r.write_text(json.dumps(dict(rec, plan=dict(rec["plan"], share=2)), indent=1) + "\n")
        a = s3_2_chain.assess(self.root, self.base, KNOWN)
        self.assertEqual((a["state"], a["why"][0]), ("halted", "run01: the run is find, share 2; the chain plans share 1 for it"))
        r.write_text(json.dumps(dict(rec, verdict="FAIL", problems=["something"]), indent=1) + "\n")
        a = s3_2_chain.assess(self.root, self.base, KNOWN)
        self.assertEqual((a["state"], a["why"][0]), ("halted", "run01: the run script's verdict is FAIL: ['something']"))
        r.write_text(json.dumps(dict(rec, judge_error={"error": "KeyError: 'rows'", "at": "s2_2_shares.py:33, in layout"}), indent=1) + "\n")
        a = s3_2_chain.assess(self.root, self.base, KNOWN)
        self.assertIn("run01: the judge ended in an error when the run was made", a["why"][0])
        r.write_text(json.dumps(rec, indent=1) + "\n")
        self.assertEqual(s3_2_chain.assess(self.root, self.base, KNOWN)["state"], "complete")

    def test_more_candidates_than_a_verdict_lists_and_runs_that_do_not_cover_the_block(self) -> None:
        with unittest.mock.patch.object(s3_2_judge, "PLACES_LISTED", 4):
            a = self.drive()
        self.assertEqual((a["state"], self.calls), ("halted", [0, 1]))
        self.assertIn("run01: the run has 8 candidates and its verdict writes out 4: more than a verdict lists", a["why"])
        runs = self.three()
        c = s3_2_chain.close(runs[:2], KNOWN)
        self.assertEqual(c["problems"], ["the runs read 47 addresses; block type 0 has 55 in the census"])
        c = s3_2_chain.close(runs + runs[1:2], KNOWN)
        self.assertIn("a place is a candidate in two runs: the shares are not apart", c["problems"])
        # the review of 38512cf, point 1: runs given with a bit of no class closed as "nothing of a capture is seen"
        odd = [dict(r, bits=dict(r["bits"], none=int(k == 0), changed=0, restless=0, candidate=0, candidate_inverted=0), candidates=[], changed=[], restless=[])
               for k, r in enumerate(runs)]
        c = s3_2_chain.close(odd, KNOWN)
        self.assertEqual(c["problems"], ["the runs have 1 bit(s) of no class: no run with one passes, and these are taken for runs that passed"])
        self.assertEqual(s3_2_chain.close(runs, KNOWN)["problems"], [])

    def test_a_chain_that_cannot_be_planned_or_begun(self) -> None:
        a = s3_2_chain.assess(self.root, self.base, {k: v for k, v in KNOWN.items() if k != "census"})
        self.assertEqual((a["state"], a["shares"]), ("halted", None))
        self.assertIn("the shares cannot be made from what is known", a["why"][0])
        a = s3_2_chain.assess(self.root, self.base, KNOWN)
        self.assertEqual((a["state"], a["next_share"], a["shares"], a["runs"]), ("go on", 0, 3, []))
        a = self.drive(refuses=lambda share, out: "the run script refuses the run (no)")
        self.assertEqual((a["state"], a.get("blocked"), self.calls), ("go on", True, []))
        self.assertTrue(a["held"].startswith("nothing was sent: the run script refuses the run"))

    def test_the_chain_on_the_device_s_census_has_nineteen_runs(self) -> None:
        known = s1a_run.known_for("s3_2")
        self.assertEqual(known["ctl0_in_s2_2"], CTL0)
        a = s3_2_chain.assess(self.root, self.base, known)
        self.assertEqual((a["state"], a["shares"], a["next_share"]), ("go on", 19, 0))
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_2_chain.py"), "--dir", str(self.root)], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("0 run(s) stored of 19; the chain: go on", p.stdout)
        self.assertFalse(self.root.exists(), "looking at a chain writes nothing")
        self.assertEqual(s3_2_chain.refusal(0, self.root / "run00"), "")
        self.assertIn("REFUSED", s3_2_chain.refusal(19, self.root / "run19"))


if __name__ == "__main__":
    unittest.main()
