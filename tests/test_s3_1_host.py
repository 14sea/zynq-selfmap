"""S3.1 on the host: the design s3a under the image as it is — docs/s3_plan.md, section 17.

Two sets. s3_1r: stage 6 with s3a loaded — the four registers under this design, the first access to it made at the
prompt, nothing of it touched by the prober. s3_1c: stage 9 — the design from its own side and four captures, the
reference frame read in every state. The device and the design here are models (prober/twin_hal.c, SM_DESIGN=s3a):
what a capture does in them is made up, and where captured state shows is whatever a test says."""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import types
import unittest
import unittest.mock
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_0_judge  # noqa: E402
import s2_judge  # noqa: E402
import s2_3_judge  # noqa: E402
import s3_1_states as st  # noqa: E402
import s3_1c_judge  # noqa: E402
import s3_1r_judge  # noqa: E402
import scratch_dirs  # noqa: E402
import status_seen  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
from test_prober_s3_0 import IMAGE_BYTES, IMAGE_SHA256  # noqa: E402
from test_s2_host import Board, has  # noqa: E402

BUILD = ROOT / "build" / "prober"
DESIGN = json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())
CARRIER = json.loads((ROOT / "data" / "known_frames_17A6.json").read_text())
ID, PL, REF = 0x53334131, 0x40000000, 0xB99
STOP, PROBES, NONE, CAPTURE, COUNTS = 0x0C, 0x10, 0x14, 0x18, 0x1C
BOARD_COR0 = 0x02003FE5                                # what the board read under the carrier and under s2a on 2026-11-29
IN_THE_FRAME = [(k, REF, 10 + k, 3, k & 1) for k in range(8)]   # a made-up device: every probe's captured state shows in the reference frame
AS_THE_FILE_HAS_IT = [int(w, 16) for w in CARRIER["frames"]["0x00000b99"]["words"]]   # the reference frame of the pretend board, before any capture


def shown(p: int) -> list[dict]:
    """What a reading of the reference frame differs in from the first, on that device, once the probes were captured
    at `p`: a place shows its probe, the odd ones inverted — listed where the probe does not hold its initial value,
    which is what the place showed in the first reading, before any capture (the twin since S3.2; before that a place
    read as the file of frames has it until a capture took)."""
    return [{"word": 10 + k, "bit": 3, "reads": (p >> k & 1) ^ (k & 1)} for k in range(8) if (p ^ 0x69) >> k & 1]


def exp_of(stage: str) -> dict:
    H9.prepared()
    return json.loads(s1a_run.STAGES[stage]["expected"].read_text())


def run3(stage: str, fault: str = "", env: dict | None = None, ffmap=None, change=None, given=None, **quirks):
    """A run of a set of S3.1 through the run script, on the pretend board, with the twin's model of s3a behind it.
    `ffmap`: where captured state shows — (probe, frame address, word, bit, inverted). `change`: the set, altered.
    `given`: what the run script is handed as known, altered — the pretend board is made from what is known as it is."""
    exp = exp_of(stage)
    if change is not None:
        exp = change(exp)
    known = s1a_run.known_for(stage)
    handed = known if given is None else given(json.loads(json.dumps(known)))
    out = Path(scratch_dirs.mkdtemp(prefix="smout3_")) / "run"
    out.mkdir()
    e = {"SM_DESIGN": "s3a", **(env or {})}
    if ffmap is not None:
        (out.parent / "ffmap.txt").write_text("".join("%d %x %d %d %d\n" % c for c in ffmap))
        e["SM_FFMAP"] = str(out.parent / "ffmap.txt")
    quirks.setdefault("pl_id", ID)
    if "list" in exp:
        (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
        (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
        exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"))
        reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
        u = H9.Board9(fault, far_rule="skip", cells=[], env=e, **H8.device(known["census"], reads), **quirks)
    else:
        u = Board(fault, far_rule="skip", env=e, **quirks)
    pl = s1a_run.pl_file(exp).read_bytes()
    if not quirks.get("card_is_empty"):
        u.card["s3a.bit"] = pl
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), handed, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", "s3000001.bin", stage)
    return rec, u, out, exp


def verdict(out: Path) -> dict:
    return json.loads((out / "verdict.json").read_text())


def words_of(out: Path) -> list[int]:
    raw = (out / "result.bin").read_bytes()
    return list(struct.unpack("<%dI" % (len(raw) // 4), raw))


def pl_accesses(u) -> list[tuple[str, int, int]]:
    """What the twin saw done to the design: (R or W, offset, value)."""
    return [(e[0], int(e[1], 16) - PL, int(e[2], 16)) for e in (ln.split() for ln in u.twin_lines) if e and e[0] in ("R", "W") and PL <= int(e[1], 16) < PL + 0x20]


class TheSets(unittest.TestCase):
    def test_the_sets_name_the_image_the_build_makes(self) -> None:
        for name in ("s3_1r", "s3_1c"):
            exp = exp_of(name)
            self.assertEqual((exp["image_sha256"], exp["image_bytes"]), (IMAGE_SHA256, IMAGE_BYTES), name)
        image = (BUILD / "prober.bin").read_bytes()
        self.assertEqual((hashlib.sha256(image).hexdigest(), len(image)), (IMAGE_SHA256, IMAGE_BYTES), "the build's image — S4's since 2026-12-05; S3.1 ran on S3.0's, as its stored runs say")

    def test_s3_1r_is_the_set_of_s3_0_with_the_design_and_what_is_read_at_the_prompt(self) -> None:
        a, b = exp_of("s3_1r"), exp_of("s3_0")
        self.assertEqual(a["params"], b["params"], "the parameter block word for word: stage 6, five operations, three times")
        self.assertEqual((a["records"], a["result_words"], a["console"]), (b["records"], b["result_words"], b["console"]))
        self.assertNotIn("frames", a)
        self.assertEqual(a["at_the_prompt"], {"slcr": ["0000000f", "00000000", "00400800", "0000003f"], "id": "53334131", "address": "40000000"})
        self.assertEqual(a["at_the_prompt"]["slcr"], exp_of("s3_0b")["params"][28:32], "the four words every set of a design of ours carries")
        self.assertEqual(set(a) - set(b), {"at_the_prompt"})
        self.assertEqual(set(b) - set(a), {"frames"})
        self.assertEqual([k for k in a if k in b and a[k] != b[k]], ["stage", "pl_design"])
        entry = s1a_run.STAGES["s3_1r"]
        self.assertIs(entry["judge"], s3_1r_judge)
        self.assertEqual((entry["known"], s1a_run.known_for("s3_1r")), (ROOT / "pl" / "s3a" / "design.json", DESIGN))
        self.assertEqual(all(int(w, 16) == 0 for w in a["params"][21:32]), True, "stage 6 has no word for a design: what is read at the prompt is said beside the block")

    def test_s3_1c_word_by_word(self) -> None:
        exp = exp_of("s3_1c")
        par = [int(w, 16) for w in exp["params"]]
        want = [0] * 32
        want[0:10] = [0x31504D53, 1, 9, 0xB98, 0xB9A, REF, 0, 5, 0, 0x00200000]
        want[15] = 2 << 8
        want[16], want[18], want[19] = 1, 59, 0x01011000
        want[24], want[25], want[26] = PL, PL + 0x1F, ID
        want[28:32] = [0x0000000F, 0x00000000, 0x00400800, 0x0000003F]
        self.assertEqual(par, want)
        self.assertTrue(s2_3_judge.params_valid(par))
        self.assertEqual(exp["list"], ["10000b99"], "one read: the reference frame, one frame")
        plan = st.plan(DESIGN, REF)
        self.assertEqual([int(w, 16) for w in exp["acc"]], plan["acc"])
        self.assertEqual((len(exp["acc"]), exp["records"], exp["result_words"], plan["hdr"]), (2 * 59, 9, 180 + 9 * 480, 180))
        self.assertEqual(exp["console"], ["SM9 start", "SM9 end status=00000001 records=00000009 anomalies=00000000 words=00001194"])
        self.assertNotIn("frames", exp)
        self.assertNotIn("at_the_prompt", exp, "stage 9 carries the four SLCR words and the identification in its block")
        entry = s1a_run.STAGES["s3_1c"]
        self.assertIs(entry["judge"], s3_1c_judge)
        self.assertEqual(entry["known"], ROOT / "pl" / "s3a" / "design.json")
        self.assertNotIn("s3_1c", s1a_run.PLANS_AT_RUN_TIME)
        self.assertNotIn("s3_1c", s1a_run.SHARES_AT_RUN_TIME)
        self.assertEqual((s3_1c_judge.HDR, s3_1c_judge.REC, s3_1c_judge.STAGE), (plan["hdr"], 480, 9), "the judge's own number for where the records begin is the plan's")
        self.assertEqual((s3_1c_judge.LOG_ACCESSES, len(plan["log"])), (50, 50))
        import ast
        loaded = [n for n in ast.walk(ast.parse((ROOT / "host" / "s3_1c_judge.py").read_text())) if isinstance(n, ast.Assign) and "plan(" in ast.unparse(n.value)
                  and n.col_offset == 0]
        self.assertEqual(loaded, [], "no plan is made when the judge is loaded: the run script loads every judge")
        layouts = [(m["judge"].HDR, m["judge"].REC) for m in s1a_run.STAGES.values()]
        self.assertEqual(layouts.count((180, 480)), 1, "no other stage's result can be taken for this one's")

    def test_the_list_of_accesses_is_what_the_plan_says_it_is(self) -> None:
        reg = st.registers(DESIGN)
        off = {v - PL: k for k, v in reg.items()}
        entries = st.entries(DESIGN)
        self.assertEqual(len(entries), 59)
        states: list[list] = [[]]
        for kind, addr, value in entries:
            if kind == st.A_MARK:
                states[-1].append(("mark", value))
                if value == st.MARK_END:
                    states.append([])
            else:
                states[-1].append(({st.A_READ: "read", st.A_WRITE: "write", st.A_EXPECT: "expect"}[kind], off[addr - PL], value))
        self.assertEqual(states.pop(), [])
        self.assertEqual(len(states), 5)
        self.assertEqual(states[0], [("expect", "PROBES", 0x69), ("expect", "COUNTS", 0), ("read", "COUNT", 0), ("read", "COUNT", 0),
                                     ("write", "STOP", 1), ("expect", "STOP", 1), ("read", "COUNT", 0), ("read", "COUNT", 0), ("mark", 0),
                                     ("read", "COUNT", 0), ("expect", "PROBES", 0x69), ("mark", 1)])
        for s, p in enumerate((0x00, 0xFF, 0xA5, 0x5A), 1):
            want = [("write", "PROBES", p), ("expect", "PROBES", p), ("read", "COUNT", 0), ("write", "CAPTURE", 1),
                    ("expect", "PROBES", p), ("read", "COUNT", 0), ("expect", "COUNTS", s | s << 16), ("mark", 0),
                    ("expect", "PROBES", p), ("read", "COUNT", 0)]
            if s == 4:
                want += [("write", "STOP", 0), ("read", "COUNT", 0), ("read", "COUNT", 0)]
            self.assertEqual(states[s], want + [("mark", 1)], s)
        written = {x[1] for state in states for x in state if x[0] == "write"}
        self.assertEqual(written, {"STOP", "PROBES", "CAPTURE"})
        self.assertEqual(st.may_write(DESIGN), sum(1 << int(DESIGN["registers"][n]["offset"], 16) for n in written))
        self.assertEqual(len({s["probes"] for s in st.states(DESIGN)}), 5, "no two states hold the same in the probes")
        self.assertNotIn(0x69, st.CAPTURED)

    def test_a_design_s_record_that_is_not_of_this_design_makes_no_plan(self) -> None:
        for name, change, says in (
                ("another register", lambda d: d["registers"].update(EXTRA=d["registers"].pop("COUNTS")), "the design's registers are"),
                ("seven probes", lambda d: d["probes"]["cells"].pop("7"), "does not give eight probes one initial value each"),
                ("a count that is not eight", lambda d: d["probes"].update(count=7), "does not give eight probes one initial value each"),
                ("an initial value that is no bit", lambda d: d["probes"]["cells"]["3"].update(init=2), "does not give eight probes one initial value each"),
                ("a word that is not the cells'", lambda d: d["probes"].update(init="0x68"), "do not make up the word the design's record gives"),
                ("an initial word that is one of the captured states",
                 lambda d: (d["probes"].update(init="0xa5"), [d["probes"]["cells"][str(k)].update(init=0xA5 >> k & 1) for k in range(8)]), "two states hold the same in the probes"),
                # the review of 9310b37, point 2: a record that is JSON and not of the record's shape. Each of these raised
                # something else than a ValueError, or — `true` for an initial value — was taken for a one.
                ("a probe that is nothing", lambda d: d["probes"]["cells"].update({"0": None}), "does not give eight probes one initial value each"),
                ("a probe that is a list", lambda d: d["probes"]["cells"].update({"5": [1]}), "does not give eight probes one initial value each"),
                ("an initial value that is `true`", lambda d: d["probes"]["cells"]["0"].update(init=True), "does not give eight probes one initial value each"),
                ("an initial value that is `false`", lambda d: d["probes"]["cells"]["1"].update(init=False), "does not give eight probes one initial value each"),
                ("a count that is `true`", lambda d: d["probes"].update(count=True), "does not give eight probes one initial value each"),
                ("probes that are a list", lambda d: d["probes"].update(cells=[1] * 8), "does not give eight probes one initial value each"),
                ("probes that are nothing", lambda d: d["probes"].update(cells=None), "does not give eight probes one initial value each"),
                ("no probes but a word", lambda d: d.update(probes="0x69"), "does not give eight probes one initial value each"),
                ("an initial word that is a number", lambda d: d["probes"].update(init=0x69), "do not make up the word the design's record gives"),
                ("registers that are a list", lambda d: d.update(registers=list(d["registers"])), "does not give a base and registers with an offset each"),
                ("a register that is nothing", lambda d: d["registers"].update(STOP=None), "does not give a base and registers with an offset each"),
                ("an offset that is a number", lambda d: d["registers"]["STOP"].update(offset=12), "does not give a base and registers with an offset each"),
                ("a base that is a number", lambda d: d.update(base=0x40000000), "does not give a base and registers with an offset each")):
            d = json.loads(json.dumps(DESIGN))
            change(d)
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, says):
                    st.plan(d, REF)
                if "does not give" in says:                  # and so does the one function that reads that part of the record
                    with self.assertRaisesRegex(ValueError, says):
                        st.registers(d) if "registers" in says else st.initial(d)

    def test_the_dry_run_of_each(self) -> None:
        for name, stage, lists in (("s3_1r", 6, False), ("s3_1c", 9, True)):
            with self.subTest(name):
                p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", name, "--dry-run"], capture_output=True, text=True)
                self.assertEqual((p.returncode, p.stdout.splitlines()[0], p.stdout.strip().splitlines()[-1]), (0, f"stage {name}", "Dry run: nothing was sent."), p.stderr)
                self.assertIn(f"image {IMAGE_SHA256}  ({IMAGE_BYTES} bytes)", p.stdout)
                cmds = [line.split("#")[0].split(". ", 1)[1].strip() for line in p.stdout.splitlines() if re.match(r" *\d+a?\. ", line)]
                self.assertEqual([c for c in cmds if c.startswith("fatload mmc 0:1 04000000 ")], ["fatload mmc 0:1 04000000 s3a.bit"])
                at = [cmds.index(c) for c in ("md.l f8000900 1", "md.l f8000240 1", "md.l f8000170 1", "md.l f800010c 1", "md.l 40000000 1")]
                self.assertEqual(at, sorted(at), "the four SLCR words, then the first access to the design")
                self.assertLess(cmds.index("fpga loadb 0 04000000 1fcc13"), at[0])
                self.assertLess(at[-1], cmds.index("go 02000000"))
                self.assertIn("reads 53334131", p.stdout)
                self.assertIn(f"mw.l 10100008 {stage:08x} 1", cmds)
                self.assertEqual(("loady 10180000" in cmds, "loady 10190000" in cmds), (lists, lists))
                self.assertIn("loady 02000000", cmds)

    def test_a_set_that_does_not_name_the_four_words_is_not_run(self) -> None:
        exp = exp_of("s3_1r")
        exp["at_the_prompt"]["slcr"] = exp["at_the_prompt"]["slcr"][:3]
        with self.assertRaises(ValueError):
            s1a_run.before_go(exp, 1, "0")


class TheRegistersUnderTheDesign(unittest.TestCase):
    def test_clean(self) -> None:
        rec, u, out, exp = run3("s3_1r")
        self.assertEqual((rec["verdict"], rec["problems"], rec["judge"], rec["result_layout"], rec["pl_source"]), ("PASS", [], "PASS", "s3_1r", "card"))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], len(v["records"])), ("PASS", [], 17))
        self.assertEqual(sorted(v["registers"]), ["COR0", "CTL0", "FAR", "IDCODE", "STAT"])
        self.assertEqual(pl_accesses(u), [], "the prober touches nothing of the design in this run")
        self.assertIn("md.l 40000000 1", u.commands)
        self.assertLess(u.commands.index("md.l 40000000 1"), u.commands.index("go 02000000"))
        self.assertEqual(u.blobs[0x04000000], (ROOT / "build" / "pl" / "s3a.bit").read_bytes())
        self.assertEqual(status_seen.seen(v)["bits"], [])

    def test_the_twin_s_cor0_says_of_itself_that_it_is_the_twin_s(self) -> None:
        """Sections 15 and 17: the board read the word the twin had been given as a made-up one. The twin's default is
        now the board's word with the four bits set that the table has reserved and the board read as zero."""
        rec, u, out, exp = run3("s3_1r")
        cor0 = verdict(out)["registers"]["COR0"]
        self.assertEqual(int(cor0["value"], 16), BOARD_COR0 | 0xF0000000)
        self.assertEqual(cor0["bits_set_the_table_does_not_name"], [28, 29, 30, 31])
        self.assertEqual((cor0["SINGLE"], cor0["start_up_clock"]), (0, "CCLK"), "what means something is the device's: its captures repeat")
        self.assertNotEqual(int(cor0["value"], 16), BOARD_COR0)
        named = sum(((1 << width) - 1) << low for _, low, width in s2_judge.COR0_FIELDS)
        self.assertEqual((BOARD_COR0 | 0xF0000000) & named, BOARD_COR0 & named, "every field the table names is as the board read it")
        self.assertIn("creg_cor0 = 0xF2003FE5u", (ROOT / "prober" / "twin_hal.c").read_text())
        rec, u, out, exp = run3("s3_1r", env={"SM_CREG": f"cor0:{BOARD_COR0:08x}"})
        self.assertEqual(verdict(out)["registers"]["COR0"]["bits_set_the_table_does_not_name"], [], "a test that wants the board's word names it")

    def test_single_shot_under_this_design_passes_and_is_said(self) -> None:
        rec, u, out, exp = run3("s3_1r", env={"SM_CREG": "cor0:02803fe5"})
        cor0 = verdict(out)["registers"]["COR0"]
        self.assertEqual((rec["verdict"], cor0["SINGLE"]), ("PASS", 1), "outcome 3: the judge has no known answer for COR0; the finding is what it reads")
        self.assertIn("single-shot: RCAP must be sent", cor0["by_the_register_s_word"])

    def test_what_is_read_at_the_prompt_is_held_before_go(self) -> None:
        for name, quirks, says in (("another design answers", {"pl_id": 0x53324131}, "'md.l 40000000 1': reads 53334131 (read 53324131)"),
                                   ("the design does not answer", {"pl_does_not_answer": True}, "no prompt after 'md.l 40000000 1'"),
                                   ("an SLCR word is another", {"slcr": {0xF8000170: 0x00200A00}}, "'md.l f8000170 1': reads 00400800 (read 00200a00)")):
            with self.subTest(name):
                rec, u, out, exp = run3("s3_1r", **quirks)
                self.assertEqual((rec["verdict"], bool(rec.get("went"))), ("FAIL", False))
                self.assertTrue(any(says in p for p in rec["problems"]), rec["problems"])
                self.assertNotIn("go 02000000", u.commands)
                self.assertFalse((out / "result.bin").exists())

    def test_a_frame_is_held_to_its_first_reading(self) -> None:
        # a reading that differs from the same operation's first: the prober itself says so, as in every stage
        rec, u, out, exp = run3("s3_1r", "flip@3")           # the third frame read of the run delivers a changed bit
        v = verdict(out)
        self.assertEqual((rec["verdict"], v["verdict"], int(v["header"]["status"], 16)), ("FAIL", "FAIL", 0x400))
        self.assertFalse(has(v, "known frame"))
        # what the prober does not ask: whether the operation's readings are the reference frame's first. Under the
        # carrier the known content holds both; under a design of ours the judge holds every reading to the first.
        rec, u, out, exp = run3("s3_1r")
        words, par = words_of(out), [int(w, 16) for w in exp["params"]]
        frames = [i for i, r in enumerate(verdict(out)["records"]) if r["frames"] == 1]
        self.assertEqual(frames, [0, 1, 6, 11, 16])
        for i in (1, 6, 11):                                 # the three readings of the operation, all alike and not the first reading's
            words[64 + i * 480 + 76 + 101 + 20] ^= 1 << 9
        v = s3_1r_judge.judge(words, DESIGN, par)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual([p for p in v["problems"] if "differs from its first reading" in p],
                         [f"record {i}: frame 0 (FAR 0x00000b99) read cleanly but differs from its first reading (record 0) in 1 word(s), first at 20" for i in (1, 6, 11)])
        self.assertEqual(len(v["problems"]), 3, "and nothing else in the result says so")

    def test_the_judge_is_not_the_carrier_s_and_the_carrier_s_is_not_this_one(self) -> None:
        rec, u, out, exp = run3("s3_1r")
        words, par = words_of(out), [int(w, 16) for w in exp["params"]]
        self.assertEqual(s3_1r_judge.judge(words, DESIGN, par)["verdict"], "PASS")
        for name, known in (("the carrier's known frames", CARRIER), ("nothing", None), ("a record with frames and an identification", dict(DESIGN, frames=CARRIER["frames"])),
                            ("a record without an identification", {k: v for k, v in DESIGN.items() if k != "id"}),
                            # what a file that is JSON and no record gives: `true` and a number ended the judge in a TypeError (seen 2026-11-30,
                            # trying every damaged form of the record after the review of 9310b37, point 2)
                            ("`true`", True), ("a number", 5), ("a text", "s3a"), ("a list", ["id"]), ("an empty record", {})):
            with self.subTest(name):
                v = s3_1r_judge.judge(words, known, par)
                self.assertEqual(v["verdict"], "INVALID")
                self.assertTrue(has(v, "judged as a run under a design of ours"))
        v = s2_judge.judge(words, DESIGN, par, stage=7, own_design=True)
        self.assertEqual((v["verdict"], v["problems"]), ("INVALID", ["judged as a run under a design of ours: that is stage 6 with the design's own record, which names no known frame"]),
                         "only stage 6 is judged so, and that is what is said")
        # the judge of the carrier's sets is not made more lenient by any of this: given a record without known frames
        # it has nothing to hold a frame to and does not judge (it asks for the frames and there are none)
        self.assertNotIn("frames", DESIGN)
        with self.assertRaises(KeyError):
            s2_0_judge.judge(words, DESIGN, par)
        self.assertIs(s1a_run.STAGES["s3_0"]["judge"], s2_0_judge)
        self.assertIsNot(s1a_run.STAGES["s3_0"]["judge"], s3_1r_judge)

    def test_the_command(self) -> None:
        rec, u, out, exp = run3("s3_1r")
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_1r_judge.py"), str(out / "result.bin")], capture_output=True, text=True)
        self.assertEqual((p.returncode, json.loads(p.stdout)), (0, verdict(out)), p.stderr)
        # the review of 9310b37, point 3: with nothing given it ended in a traceback
        for args in ([], ["a", "b", "c"]):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_1r_judge.py"), *args], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (2, ""), args)
            self.assertIn("usage: s3_1r_judge.py <result.bin> [expected_s3_1r.json]", p.stdout)

    def test_it_is_judged_again_from_its_raw_words_as_it_was(self) -> None:
        """A rehearsal of storing, as the capture run has one (the review of 9310b37, point 6): the result taken again
        as the audit of stored evidence takes every stored run — the stage's judge, what is known for the stage, the
        set as it is built now."""
        rec, u, out, exp = run3("s3_1r")
        stored = json.loads((out / "run.json").read_text())
        self.assertEqual(stored["stage"], "s3_1r")
        raw = (out / "result.bin").read_bytes()
        again = json.loads(s1a_run.STAGES[stored["stage"]]["expected"].read_text())
        self.assertIs(s1a_run.STAGES[stored["stage"]]["judge"], s3_1r_judge)
        now = s1a_run.STAGES[stored["stage"]]["judge"].judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), s1a_run.known_for(stored["stage"]), s1a_run.planned_words(again))
        self.assertEqual(json.loads(json.dumps(now)), verdict(out))
        self.assertEqual(now["verdict"], "PASS")
        self.assertEqual(f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}", stored["board_crc32"])


class TheCaptureRun(unittest.TestCase):
    def test_clean(self) -> None:
        rec, u, out, exp = run3("s3_1c")
        self.assertEqual((rec["verdict"], rec["problems"], rec["judge"], rec["result_layout"], rec["result_words"], rec["pl_source"]),
                         ("PASS", [], "PASS", "s3_1c", 4500, "card"))
        self.assertEqual(rec["console"], exp["console"])
        self.assertEqual((u.blobs[s1a_run.LIST_ADDR], u.blobs[s1a_run.ACC_ADDR]), ((out / "list.bin").read_bytes(), (out / "acc.bin").read_bytes()))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], len(v["records"])), ("PASS", [], 9))
        self.assertEqual([l for l in u.twin_lines if l.startswith("VIOLATION")], [])
        acc = pl_accesses(u)
        self.assertEqual(len(acc), 50)
        self.assertEqual([x for x in acc if x[0] == "W"], [("W", STOP, 1)] + [x for p in (0x00, 0xFF, 0xA5, 0x5A) for x in (("W", PROBES, p), ("W", CAPTURE, 1))] + [("W", STOP, 0)])
        pl = v["pl"]
        self.assertEqual((pl["accesses"], pl["code"], pl["id"], pl["loads"], pl["states_gone_through"]), (50, "0x0", "0x53334131", 4, 5))
        self.assertEqual(pl["probes_read"], ["0x69", "0x69"] + [f"{p:#04x}" for p in (0x00, 0xFF, 0xA5, 0x5A) for _ in range(3)])
        self.assertEqual([(c["probes"], c["stop"]) for c in pl["captures"]], [("0x00", 1), ("0xff", 1), ("0xa5", 1), ("0x5a", 1)])
        self.assertEqual((len(pl["counter"]["ran"]), len(pl["counter"]["stood"]), pl["counter"]["stood_across_a_capture"]), (2, 14, 4))
        self.assertEqual(v["registers"]["CTL0"]["value"], "0x00000501")
        self.assertEqual(v["reference_frame"], {"readings": 7, "same_every_time": True, "differ": []})
        self.assertEqual(v["run"], {"states": ["as loaded", "captured at 00", "captured at ff", "captured at a5", "captured at 5a"], "went_through": True})
        self.assertEqual([(r["kind"], r["register"], r["frames"], r["state"]) for r in v["records"]],
                         [("baseline", "FAR", 1, 0), ("target", "CTL0", 0, 0)] + [("target", "FAR", 1, s) for s in range(5)] + [("target", "CTL0", 0, 5), ("final", "FAR", 1, 5)])
        self.assertEqual(status_seen.seen(v)["bits"], [])

    def test_it_is_judged_again_from_its_raw_words_as_it_was(self) -> None:
        """A rehearsal of storing: the result taken again as the audit of stored evidence takes every stored run."""
        rec, u, out, exp = run3("s3_1c")
        stored = json.loads((out / "run.json").read_text())
        raw = (out / "result.bin").read_bytes()
        again = json.loads(s1a_run.STAGES[stored["stage"]]["expected"].read_text())
        now = s1a_run.STAGES[stored["stage"]]["judge"].judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), s1a_run.known_for(stored["stage"]), s1a_run.planned_words(again))
        self.assertEqual(json.loads(json.dumps(now)), verdict(out))
        self.assertEqual(f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}", stored["board_crc32"])
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_1c_judge.py"), str(out / "result.bin")], capture_output=True, text=True)
        self.assertEqual((p.returncode, json.loads(p.stdout)), (0, verdict(out)), p.stderr)
        self.assertEqual(subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_1c_judge.py")], capture_output=True, text=True).returncode, 2)

    def outcome(self, fault: str = "", **kw):
        rec, u, out, exp = run3("s3_1c", fault, **kw)
        return rec, u, verdict(out), int(verdict(out)["header"]["status"], 16)

    def test_outcome_5_the_probes_are_not_as_loaded_and_no_capture_is_asked_for(self) -> None:
        rec, u, v, status = self.outcome("probesinit")
        self.assertEqual((rec["verdict"], v["verdict"], status), ("FAIL", "FAIL", 0xA0A))
        self.assertTrue(has(v, "PL access 1: the probes read 0x68; by the log they hold 0x69 (before any capture)"))
        self.assertEqual([x for x in pl_accesses(u) if x[0] == "W"], [], "the run ended at the first reading: nothing was written, no capture asked for")
        self.assertEqual(v["pl"]["captures"], [])

    def test_outcome_7_a_capture_disturbs_the_design(self) -> None:
        rec, u, v, status = self.outcome("capdisturbs")
        self.assertEqual((v["verdict"], status), ("FAIL", 0xA0A))
        self.assertTrue(has(v, "PL access 15: the probes read 0x10; by the log they hold 0x00 (after 1 capture(s))"))
        self.assertEqual(sum(1 for x in pl_accesses(u) if x[:2] == ("W", CAPTURE)), 1, "and no second capture is asked for")
        rec, u, v, status = self.outcome("capmoves")
        self.assertEqual((v["verdict"], status), ("FAIL", 1), "the prober only records the counter: the judge says it moved")
        self.assertEqual(sum(1 for p in v["problems"] if "the stopped counter read" in p and "a capture between the two" in p), 4)
        self.assertEqual(v["pl"]["counter"]["stood_across_a_capture"], 0)
        self.assertTrue(has(v, "the counter was held across 0 of 4 capture(s)"))
        rec, u, v, status = self.outcome("capuncounted")
        self.assertEqual((v["verdict"], status), ("FAIL", 0xA0A))
        self.assertTrue(has(v, "PL access 17: the design counted 1 load(s) and 0 pulse(s); the log has 1 and 1"))

    def test_outcome_8_captured_state_in_the_reference_frame(self) -> None:
        rec, u, v, status = self.outcome(ffmap=IN_THE_FRAME)
        self.assertEqual((rec["verdict"], v["verdict"], status, len(v["records"])), ("FAIL", "FAIL", 0x300, 9), "a health stop, with every record taken")
        frame = v["reference_frame"]
        self.assertEqual((frame["readings"], frame["same_every_time"]), (7, False))
        self.assertEqual([(d["record"], d["read"]) for d in frame["differ"]],
                         [(3, "in state 1"), (4, "in state 2"), (5, "in state 3"), (6, "in state 4"), (8, "at the end, after the last state")])
        self.assertFalse(has(v, "with no capture made before it"), "the reading of state 0, before any capture, is as the first")
        for d, p in zip(frame["differ"], (0x00, 0xFF, 0xA5, 0x5A, 0x5A)):
            self.assertEqual((d["listed"], d["bits"]), (shown(p), len(shown(p))), d["read"])
            self.assertTrue(shown(p))
        self.assertEqual(len({json.dumps(shown(p)) for p in (0x00, 0xFF, 0xA5, 0x5A)}), 4, "each capture shows as itself")
        self.assertTrue(has(v, "record 3: the reference frame, read in state 1, differs from its first reading in 4 bit(s)"))
        self.assertTrue(has(v, "the run did not complete: status 0x300"))
        # a device whose captured state lies elsewhere: nothing of it is seen in this run
        rec, u, v, status = self.outcome(ffmap=[(k, 0xB98, 10 + k, 3, 0) for k in range(8)])
        self.assertEqual((v["verdict"], v["reference_frame"]["same_every_time"]), ("PASS", True))

    def test_a_single_shot_device_shows_the_first_capture_in_every_later_reading(self) -> None:
        rec, u, v, status = self.outcome(ffmap=IN_THE_FRAME, env={"SM_CREG": "cor0:02803fe5"})
        self.assertEqual((v["verdict"], status), ("FAIL", 0x300))
        differ = v["reference_frame"]["differ"]
        self.assertEqual(len(differ), 5)
        self.assertEqual(len({json.dumps(d["listed"]) for d in differ}), 1, "what the first capture stored, in all five: no later capture took")
        self.assertEqual(differ[0]["listed"], shown(0x00))
        self.assertEqual(sum(1 for x in pl_accesses(u) if x[:2] == ("W", CAPTURE)), 4, "the design made its four pulses all the same")

    def test_outcome_9_bit_5_after_a_read_is_recorded_and_cleared(self) -> None:
        rec, u, v, status = self.outcome("bit5@4")
        self.assertEqual((v["verdict"], status), ("PASS", 1))
        self.assertEqual(v["bit_5"], {"shown_after_records": [4], "cleared_after_records": [4], "still_set_after_clearing": []})
        self.assertEqual([b["bit"] for b in status_seen.seen(v)["bits"]], [5])

    def test_outcome_10_an_error_bit_or_done_gone_after_a_capture(self) -> None:
        for fault, status_wanted in (("caperr", 0x224), ("capdrop", 0x223)):
            with self.subTest(fault):
                rec, u, v, status = self.outcome(fault)
                self.assertEqual((rec["verdict"], v["verdict"], status, len(v["records"])), ("FAIL", "FAIL", status_wanted, 4))
                self.assertTrue(has(v, f"the run did not complete: status {status_wanted:#x}"))
                self.assertTrue(has(v, "1 anomalous read(s)"))
                self.assertEqual(sum(1 for x in pl_accesses(u) if x[:2] == ("W", CAPTURE)), 1, "the run ends at the read after the first capture")

    def test_outcome_11_ctl0_is_another_after_the_captures(self) -> None:
        rec, u, v, status = self.outcome("capctl0")
        self.assertEqual((v["verdict"], status), ("FAIL", 1))
        self.assertTrue(has(v, "CTL0 does not read the same before and after: 0x00000501 in record(s) [1], 0x00000511 in record(s) [7]"))

    def test_outcome_12_the_counter_does_not_stop_or_does_not_run(self) -> None:
        rec, u, v, status = self.outcome("nostop")
        self.assertEqual((v["verdict"], status), ("FAIL", 1))
        self.assertTrue(has(v, "PL access 8: the stopped counter read"))
        self.assertFalse(has(v, "PL access 8: the stopped counter read 0x0001004a and then 0x0001006f, a capture"), "with no capture between: the design, not a capture")
        rec, u, v, status = self.outcome("countstuck")
        self.assertEqual((v["verdict"], status), ("FAIL", 1))
        self.assertEqual(sum(1 for p in v["problems"] if "twice with the stop clear" in p), 2)

    def test_another_design_behind_the_registers_is_not_run(self) -> None:
        rec, u, out, exp = run3("s3_1c", pl_id=0x53324131)
        self.assertEqual((rec["verdict"], bool(rec.get("went")), u.commands[-1]), ("FAIL", False, "md.l 40000000 1"))
        rec, u, out, exp = run3("s3_1c", "plid")              # at the prompt the right word, to the prober another
        v = verdict(out)
        self.assertEqual((v["verdict"], int(v["header"]["status"], 16)), ("FAIL", 0xA02))
        self.assertEqual(len(pl_accesses(u)), 1, "the identification and nothing after it")

    def test_a_card_without_the_design_gets_it_by_ymodem(self) -> None:
        rec, u, out, exp = run3("s3_1c", card_is_empty=True)
        self.assertEqual((rec["verdict"], rec["problems"], rec["pl_source"]), ("PASS", [], "ymodem"))
        self.assertIn("loady 04000000", u.commands)


class TheJudgeOfTheCaptureRun(unittest.TestCase):
    """What the judge says is worked out from the raw words, not taken from the run: results altered after the fact."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.made = None

    def clean(self):
        if TheJudgeOfTheCaptureRun.made is None:
            rec, u, out, exp = run3("s3_1c")
            TheJudgeOfTheCaptureRun.made = (words_of(out), s1a_run.planned_words({k: v for k, v in exp.items() if k not in ("list_file", "acc_file")}))
        return list(self.made[0]), list(self.made[1])

    def judged(self, words=None, planned=None, known=None):
        w, p = self.clean()
        return s3_1c_judge.judge(w if words is None else words, dict(s1a_run.known_for("s3_1c")) if known is None else known, p if planned is None else planned)

    def log_at(self, words: list[int], access: int) -> int:
        """Where in the result the value of an access of the log lies."""
        return 64 + 16 + 2 * access + 1

    def test_the_clean_result_passes(self) -> None:
        self.assertEqual(self.judged()["problems"], [])

    def test_a_reading_of_the_probes_after_a_capture_that_is_another(self) -> None:
        w, _ = self.clean()
        w[self.log_at(w, 15)] ^= 0x04                        # the reading of PROBES after the first capture
        v = self.judged(words=w)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "PL access 15: the probes read 0x04; by the log they hold 0x00 (after 1 capture(s))"))

    def test_a_counter_that_moved_across_a_capture_or_a_frame_read(self) -> None:
        w, _ = self.clean()
        w[self.log_at(w, 16)] += 1                           # the counter after the first capture
        v = self.judged(words=w)
        self.assertTrue(has(v, "PL access 16: the stopped counter read"))
        self.assertTrue(has(v, "a capture between the two"))
        w, _ = self.clean()
        w[self.log_at(w, 9)] += 1                            # the counter after the frame of state 0 was read
        v = self.judged(words=w)
        self.assertTrue(has(v, "PL access 9: the stopped counter read"))
        self.assertFalse(has(v, "PL access 9: the stopped counter read 0x0001004a and then 0x0001004b, a capture"))

    def test_a_counter_that_stood_while_it_was_to_run(self) -> None:
        w, _ = self.clean()
        w[self.log_at(w, 4)] = w[self.log_at(w, 3)]
        self.assertTrue(has(self.judged(words=w), "PL access 4: the counter read"))
        w, _ = self.clean()
        w[self.log_at(w, 49)] = w[self.log_at(w, 48)]
        v = self.judged(words=w)
        self.assertTrue(has(v, "PL access 49: the counter read"))

    def test_a_reading_of_the_stop_that_is_not_what_was_written(self) -> None:
        w, _ = self.clean()
        self.assertEqual(w[self.log_at(w, 6)], 1)
        w[self.log_at(w, 6)] = 0                              # the reading of STOP after it was written 1
        self.assertTrue(has(self.judged(words=w), "PL access 6: the stop read 0x0; by the log it was last written 1"))

    def test_counts_that_are_not_the_log_s(self) -> None:
        w, _ = self.clean()
        w[self.log_at(w, 17)] = 0x00020001                   # the design says two pulses after one capture
        v = self.judged(words=w)
        self.assertTrue(has(v, "PL access 17: the design counted 1 load(s) and 2 pulse(s); the log has 1 and 1"))

    def test_a_reference_frame_that_reads_otherwise_in_a_state(self) -> None:
        w, _ = self.clean()
        rec = 180 + 4 * 480                                  # the read of the list in state 2
        w[rec + 76 + 101 + 50] ^= 1 << 7
        v = self.judged(words=w)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertEqual(v["reference_frame"]["differ"], [{"record": 4, "read": "in state 2", "bits": 1, "listed": [{"word": 50, "bit": 7, "reads": w[rec + 76 + 101 + 50] >> 7 & 1}]}])
        self.assertEqual(w[rec + 76 + 101 + 50] ^ 1 << 7, AS_THE_FILE_HAS_IT[50])
        w, _ = self.clean()
        w[180 + 2 * 480 + 76 + 101 + 50] ^= 1 << 7           # in state 0: before any capture
        self.assertTrue(has(self.judged(words=w), "record 2: the reference frame, read in state 0, differs from its first reading in 1 bit(s) — with no capture made before it"))

    def test_lists_that_are_not_the_step_s(self) -> None:
        w, p = self.clean()
        # the plan with the reading after the first capture only recorded, not held: a list the prober would take
        acc = p[33:]
        k = [i for i in range(0, len(acc), 2) if acc[i] == (PROBES | st.A_EXPECT)][3]     # state 1's reading after the capture
        acc[k], acc[k + 1] = PROBES | st.A_READ, 0
        v = self.judged(planned=p[:33] + acc)
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this design"))
        w, p = self.clean()
        p[19] |= 1 << NONE
        w[32 + 19] |= 1 << NONE
        self.assertTrue(has(self.judged(words=w, planned=p), "the run's word of what it may write is 0x01111000; the step writes 0x01011000"))
        w, p = self.clean()
        p[32] = 1 << 28 | 0xB98
        self.assertTrue(has(self.judged(planned=p), "the list of reads is not the reference frame alone"))

    def test_the_design_s_record_is_needed_and_must_be_this_design_s(self) -> None:
        known = dict(s1a_run.known_for("s3_1c"))
        v = self.judged(known={k: x for k, x in known.items() if k != "probes"})
        self.assertTrue(has(v, "the design's registers and the probes' initial values were not given"))
        self.assertEqual(v["verdict"], "FAIL")
        other = json.loads(json.dumps(known)); other["probes"]["init"] = "0x68"
        self.assertTrue(has(self.judged(known=other), "the design's record is not one of a design with eight probes behind these registers"))
        s2a = dict(json.loads((ROOT / "pl" / "s2a" / "design.json").read_text()), census=known["census"], probes=known["probes"])
        self.assertTrue(has(self.judged(known=s2a), "the design's record is not one of a design with eight probes behind these registers"))

    def test_a_record_that_is_not_of_the_record_s_shape_is_a_verdict_and_not_a_traceback(self) -> None:
        """The review of 9310b37, point 2: `"0": null` among the probes ended the judge in an AttributeError."""
        known = s1a_run.known_for("s3_1c")
        for name, change in (("a probe that is nothing", lambda d: d["probes"]["cells"].update({"0": None})),
                             ("an initial value that is `true`", lambda d: d["probes"]["cells"]["0"].update(init=True)),
                             ("probes that are a list", lambda d: d.update(probes=[])),
                             ("registers that are a list", lambda d: d.update(registers=list(d["registers"]))),
                             ("a register that is nothing", lambda d: d["registers"].update(PROBES=None)),
                             ("a base that is a number", lambda d: d.update(base=0x40000000))):
            d = json.loads(json.dumps(known))
            change(d)
            with self.subTest(name):
                v = self.judged(known=d)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(has(v, "the design's record is not one of a design with eight probes behind these registers: ValueError"), v["problems"][:3])

    def test_what_is_known_that_is_no_record_at_all_is_nothing_known(self) -> None:
        """Seen 2026-11-30, trying every damaged form of the record: `true` and a number in place of the whole record
        ended the judge in a TypeError; nothing, a list and a text did not."""
        for known in (True, 5, 1.5, "s3a", ["registers", "probes", "census"], None):
            with self.subTest(repr(known)):
                v = s3_1c_judge.judge(self.clean()[0], known, self.clean()[1])
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(has(v, "the census was not given"))
                self.assertTrue(has(v, "the design's registers and the probes' initial values were not given"))

    def test_what_the_log_says_was_written_is_no_more_than_the_register_is(self) -> None:
        """No list of the step writes such a word, and the list is held first; these are for a log that says otherwise
        (the review of 9310b37, point 5: the stop was not asked what the probes were)."""
        w, _ = self.clean()
        self.assertEqual((w[self.log_at(w, 5) - 1], w[self.log_at(w, 5)]), (PL | STOP | 1, 1))
        w[self.log_at(w, 5)] = 3                              # STOP written 3: bit 0 is the stop, and the design takes no other
        v = self.judged(words=w)
        self.assertTrue(has(v, "PL access 5: 0x00000003 written to the stop: more than the one bit it is"))
        self.assertFalse(has(v, "the stop read"), "bit 0 of it is what the stop was written")
        w, _ = self.clean()
        self.assertEqual((w[self.log_at(w, 11) - 1], w[self.log_at(w, 11)]), (PL | PROBES | 1, 0))
        w[self.log_at(w, 11)] = 0x100                         # PROBES written a ninth bit
        self.assertTrue(has(self.judged(words=w), "PL access 11: 0x00000100 written to the probes: more than the eight bits there are"))

    def test_a_run_that_stopped_is_not_held_to_what_only_a_whole_run_shows(self) -> None:
        rec, u, out, exp = run3("s3_1c", "probesinit")
        v = verdict(out)
        self.assertEqual([p for p in v["problems"] if "the step makes" in p or "held across" in p or "not seen to run" in p or "was not read cleanly both" in p], [])
        self.assertEqual(v["run"]["went_through"], False)


class AJudgeThatEndsInAnError(unittest.TestCase):
    """docs/s3_plan.md, section 22. The run script stored the result and then called the judge; an error of the judge
    ended the script there — the record of the run not written, the status afterwards not read. A run on the board is
    recorded whatever the host's judge does with its result."""

    def recorded(self, rec, u, out, error: str, where: str) -> None:
        self.assertEqual(rec["verdict"], "FAIL")
        self.assertNotIn("judge", rec, "no verdict was given, and none is put in its place")
        self.assertNotIn("stop", rec, "nothing stopped the run: everything asked of the board afterwards was asked")
        self.assertEqual(rec["judge_error"]["error"], error)
        self.assertRegex(rec["judge_error"]["at"], where)
        self.assertEqual([p for p in rec["problems"] if "the judge ended in an error" in p],
                         [f"the judge ended in an error and gave no verdict ({error}); the result is stored and no verdict is"])
        self.assertEqual(len(rec["problems"]), 1, rec["problems"])
        self.assertFalse((out / "verdict.json").exists())
        self.assertEqual(json.loads((out / "run.json").read_text()), json.loads(json.dumps(rec)), "the record is written, and is what was returned")
        raw = (out / "result.bin").read_bytes()
        self.assertEqual((f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}", rec["host_crc32"]), (rec["board_crc32"], rec["board_crc32"]), "the result is stored, and is the board's")
        # what is asked of the board after a result is judged is asked all the same
        self.assertIsNotNone(rec["int_sts_afterwards"])
        after = u.commands[max(i for i, c in enumerate(u.commands) if c.startswith("go ")):]
        self.assertIn("md.l f800700c 1", after)
        self.assertTrue(any(c.startswith("crc32 ") for c in after[after.index("md.l f800700c 1"):]), "the image in RAM after the run")
        self.assertEqual(u.commands[-1], "version")

    def test_a_census_that_is_not_the_census(self) -> None:
        """What the review's second point led to: the reading of the census, which every judge since S2.2 has, ends in
        an error on a census that is JSON and no census. The capture run's judge is handed the census."""
        for name, census, error in (("an empty record", {}, "KeyError: 'rows'"), ("nothing", None, "TypeError: 'NoneType' object is not subscriptable")):
            with self.subTest(name):
                rec, u, out, exp = run3("s3_1c", given=lambda k: dict(k, census=census))
                self.recorded(rec, u, out, error, r"^s2_2_shares\.py:\d+, in layout$")
                # and the result is good: judged again from its raw words with the census as it is, it passes
                now = s3_1c_judge.judge(words_of(out), s1a_run.known_for("s3_1c"), s1a_run.planned_words({k: v for k, v in exp.items() if k not in ("list_file", "acc_file")}))
                self.assertEqual((now["verdict"], now["problems"]), ("PASS", []))

    def test_any_error_of_any_judge(self) -> None:
        def judge(words, known, planned):
            raise RuntimeError("a judge that cannot go on")
        for stage, module in (("s3_1r", s3_1r_judge), ("s3_1c", s3_1c_judge)):
            with self.subTest(stage):
                with unittest.mock.patch.dict(s1a_run.STAGES[stage], {"judge": types.SimpleNamespace(**dict(vars(module), judge=judge))}):
                    rec, u, out, exp = run3(stage)
                self.recorded(rec, u, out, "RuntimeError: a judge that cannot go on", r"^test_s3_1_host\.py:\d+, in judge$")

    def test_a_run_that_is_judged_says_nothing_of_it(self) -> None:
        for stage in ("s3_1r", "s3_1c"):
            rec, u, out, exp = run3(stage)
            self.assertNotIn("judge_error", rec)
            self.assertEqual((rec["verdict"], rec["judge"], rec["problems"]), ("PASS", "PASS", []))
            self.assertTrue((out / "verdict.json").exists())

    def test_what_stops_a_run_is_still_a_stop(self) -> None:
        """The errors taken are the judge's. What the run script itself stops for is not taken for one: a twin that
        does not start is a stop, with no result and no word of the judge."""
        cut = Path(scratch_dirs.mkdtemp(prefix="smmaps_")) / "ffmap.txt"
        cut.write_text("0 b99 10 3\n")
        rec, u, out, exp = run3("s3_1c", env={"SM_FFMAP": str(cut)})
        self.assertIn("stop", rec)
        self.assertNotIn("judge_error", rec)
        self.assertFalse((out / "result.bin").exists())


class TheTwin(unittest.TestCase):
    def test_a_map_of_places_is_taken_whole_or_not_at_all(self) -> None:
        """The review of 9310b37, point 4. The twin read a map of places until a line did not fit, and then asked only
        whether the file had ended: a last line cut short was left out without a word, and a map that filled the room
        exactly was refused. It was so in the two maps of S2.5 and S3.1; the two of S2.2 and S2.4 asked nothing at
        all and stopped at the first line that did not fit. All four now: every line a place, or the twin does not
        start (it returns 2 before the prober runs)."""
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smmaps_"))
        (tmp / "nothing.txt").write_text("")

        def twin(name: str, design: str | None, text: str) -> int:
            (tmp / "map.txt").write_text(text)
            env = {k: v for k, v in os.environ.items() if not k.startswith("SM_")}
            env[name] = str(tmp / "map.txt")
            if design:
                env["SM_DESIGN"] = design
            return subprocess.run([str(BUILD / "twin"), "run", str(tmp / "nothing.txt"), str(tmp / "nothing.txt"), str(tmp / "r.bin")],
                                  capture_output=True, text=True, env=env, timeout=120).returncode

        for name, design, line, room in (("SM_RAMMAP", None, "1 2 b99 10 3 0", 1024), ("SM_SRLMAP", None, "1 2 b99 10 3 0", 1024),
                                         ("SM_BMAP", "s2b", "1 1 2 b99 10 3 0", 40000), ("SM_FFMAP", "s3a", "1 b99 10 3 0", 64)):
            cut = " ".join(line.split()[:-1])
            with self.subTest(name):
                self.assertEqual(twin(name, design, line + "\n"), 0, "one place")
                self.assertEqual(twin(name, design, line), 0, "one place, the file ending without a newline")
                self.assertEqual(twin(name, design, ""), 0, "no place")
                self.assertEqual(twin(name, design, line + "\n" + cut + "\n"), 2, "a last line cut short")
                self.assertEqual(twin(name, design, cut + "\n"), 2, "the only line cut short")
                self.assertEqual(twin(name, design, line + "\nx\n"), 2, "a line that is no place")
                self.assertEqual(twin(name, design, (line + "\n") * room), 0, "as many places as there is room for")
                self.assertEqual(twin(name, design, (line + "\n") * (room + 1)), 2, "one more than there is room for")
        m = re.search(r"#define MAX_PLACES (\d+)\b.*?#define MAX_BPLACES (\d+)u.*?#define MAX_FFPLACES (\d+)u", (ROOT / "prober" / "twin_hal.c").read_text(), re.S)
        self.assertEqual(m.groups(), ("1024", "40000", "64"), "the room the cases above fill")

    def test_a_run_with_a_map_cut_short_is_not_made(self) -> None:
        cut = Path(scratch_dirs.mkdtemp(prefix="smmaps_")) / "ffmap.txt"
        cut.write_text("0 b99 10 3 0\n1 b99 11 3\n")
        rec, u, out, exp = run3("s3_1c", env={"SM_FFMAP": str(cut)})
        self.assertEqual(rec["verdict"], "FAIL")
        self.assertTrue(any("returned non-zero exit status 2" in p for p in rec["problems"]), rec["problems"])
        self.assertFalse((out / "verdict.json").exists())

    def test_a_write_to_the_offset_that_is_nothing_is_a_violation(self) -> None:
        def with_a_write_to_nothing(exp: dict) -> dict:
            acc = [int(w, 16) for w in exp["acc"]]
            acc[0:2] = [NONE | st.A_WRITE, 7]                 # in place of the first entry
            par = list(exp["params"]); par[19] = f"{int(par[19], 16) | 1 << NONE:08x}"
            return dict(exp, acc=[f"{w:08x}" for w in acc], params=par)
        rec, u, out, exp = run3("s3_1c", change=with_a_write_to_nothing)
        self.assertEqual([l for l in u.twin_lines if l.startswith("VIOLATION")], ["VIOLATION write 40000014: no register of s3a that is written"])
        self.assertTrue(has(verdict(out), "the list of accesses is not the one the step has for this design"))
        self.assertTrue(has(verdict(out), "PL access 1: a write to 0x40000014, which no run of this step makes"))

    def test_a_capture_with_the_counter_running_is_said(self) -> None:
        def without_the_stop(exp: dict) -> dict:
            acc = [int(w, 16) for w in exp["acc"]]
            k = next(i for i in range(0, len(acc), 2) if acc[i] == (STOP | st.A_WRITE))
            acc[k + 1] = 0; acc[k + 3] = 0                    # STOP written 0, and held to 0
            return dict(exp, acc=[f"{w:08x}" for w in acc])
        rec, u, out, exp = run3("s3_1c", change=without_the_stop)
        v = verdict(out)
        self.assertEqual(sum(1 for p in v["problems"] if "a capture with the counter not stopped" in p), 4)
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this design"))


if __name__ == "__main__":
    unittest.main()
