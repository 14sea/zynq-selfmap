"""S5.6 as two chains of runs, the graph they write, and the comparison (docs/s5_plan.md, sections 21 and 22), on the
pretend board with the made-up device of tests/s5_6_made_up.py — whose nets are drawn there and are not the design's.

Part 2 stands on part 1 as it is stored: here part 1 is stored once, by its own chain, and the runs of part 2 are
given what that directory has."""
from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s5_6_chain as C  # noqa: E402
import s5_6_compare as K  # noqa: E402
import s5_6_find as F  # noqa: E402
import s5_6_judge as J  # noqa: E402
import s5_6_made_up as M  # noqa: E402
import s5_6_states as st  # noqa: E402
import scratch_dirs  # noqa: E402
from s5_6_made_up import NETS, good_run, run56  # noqa: E402

ALWAYS = lambda path: ""                                 # noqa: E731 — the directories here are in no repository: said to be committed, unless a test asks


def in_the_tree_without(code: str, *args: str) -> subprocess.CompletedProcess:
    """A line of Python run with the chain of the tree in which no run of S5.6 is stored (part 1 is stored here since
    2026-12-21, and what part 2 says for want of it is asked there)."""
    tree = M.tree_without_s5_6()
    head = f"import sys; from pathlib import Path; sys.path.insert(0, {str(tree / 'host')!r}); import s5_6_chain as C; assert C.ROOT == Path({str(tree)!r}), C.ROOT; "
    return subprocess.run([sys.executable, "-B", "-c", head + code, *args], capture_output=True, text=True)


def runner_1(calls: list, faults: dict | None = None, envs: dict | None = None, **more):
    def run(k: int, out: Path) -> None:
        calls.append(k)
        name = C.NAMES[1][k]
        if k in (faults or {}) or k in (envs or {}) or more:
            run56(name, fault=(faults or {}).get(k, ""), out=out, env=(envs or {}).get(k), **more)
        else:
            shutil.copytree(good_run(name), out)
    return run


def part_1() -> Path:
    """Part 1 complete on the pretend board, stored once by its own chain."""
    def make():
        root = Path(scratch_dirs.mkdtemp(prefix="smchain56a_")) / "part1"
        a = C.drive(root, 1, C.built_sets(1), lambda k: C.known_of(1, k), runner_1([]), committed=ALWAYS)
        assert a["state"] == "complete", a.get("why")
        return root
    return M.once("part 1 stored", make)


def good_2(k: int) -> Path:
    """A stored run of part 2 that went through, given what the stored part 1 has."""
    def make():
        rec, _, out = run56(C.NAMES[2][k], kn=C.known_of(2, k, part_1()))
        assert (rec["verdict"], rec["problems"]) == ("PASS", []), rec["problems"]
        return out
    return M.once(("stored 2", k), make)


def nets_of(pins) -> dict:
    """Made-up nets in the form the generator writes the design's in."""
    return {"schema": "probe_design_nets", "pins": M.as_graph(pins)}


class ThroughTheRunScript(unittest.TestCase):
    def test_a_run_of_each_part_is_made_judged_and_stored_whole(self) -> None:
        out = good_run("s5_6_p0")
        rec = json.loads((out / "run.json").read_text())
        self.assertEqual((rec["stage"], rec["verdict"], rec["cor1"]["word"]), ("s5_6_p0", "PASS", "00000000"))
        self.assertEqual(json.loads((out / "verdict.json").read_text()), json.loads(json.dumps(M.clean("s5_6_p0")[1])), "what the judge says of the same run made without the script")
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json"], "a run that writes nothing has no block")
        self.assertFalse([s for s in rec["steps"] if f"{s1a_run.WBLK_ADDR:08x}" in str(s.get("cmd"))])
        out = good_2(0)
        rec = json.loads((out / "run.json").read_text())
        self.assertEqual((rec["stage"], rec["verdict"]), ("s5_6r0", "PASS"))
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json", "wblk.bin"])
        self.assertEqual(json.loads((out / "verdict.json").read_text())["frames"]["held_to"]["from"], [J.named(part_1() / "run00")])

    def test_a_run_that_stops_is_stored_and_failed(self) -> None:
        rec, _, out = run56("s5_6r5", "wdeaf@3", kn=C.known_of(2, 5, part_1()))
        self.assertEqual((rec["verdict"], rec["went"]), ("FAIL", True))
        self.assertEqual(json.loads((out / "verdict.json").read_text())["header"]["status"], "0xa0a")

    def test_what_a_run_of_part_2_is_given_is_what_the_run_script_gives_it(self) -> None:
        name = "s5_6r9"
        was = s1a_run.STAGES[name]["s5_6_part_1"]
        s1a_run.STAGES[name]["s5_6_part_1"] = part_1()
        try:
            self.assertEqual(s1a_run.known_for(name), C.known_of(2, 9, part_1()))
        finally:
            s1a_run.STAGES[name]["s5_6_part_1"] = was
        kn = C.known_of(2, 9, part_1())
        self.assertEqual((kn["as_loaded_in_part_1"]["from"], kn["in_run_0_of_part_1"]["DNA"]), ([J.named(part_1() / "run02")], f"{M.DNA:015x}"))
        self.assertEqual(kn["as_loaded_in_part_1"]["frames"], J.frames_of(M.clean("s5_6_p2")[0].words))
        self.assertEqual({k: v for k, v in kn.items() if k not in ("as_loaded_in_part_1", "in_run_0_of_part_1")}, C.known_of(1, 2))


class WhatPartTwoTakesFromPartOne(unittest.TestCase):
    def copy(self) -> Path:
        d = Path(scratch_dirs.mkdtemp(prefix="smpart1_")) / "part1"
        shutil.copytree(part_1(), d)
        return d

    def test_a_stored_run_that_is_not_a_passing_run_of_the_member_with_the_board_s_result(self) -> None:
        self.assertEqual(sorted(J.stored_as_loaded(part_1(), "p2")["frames"]), sorted(far + j for far, n in M.plan("s5_6_p2")["reads"] for j in range(n)))

        def verdict(d: Path) -> None:
            rec = json.loads((d / "run02" / "run.json").read_text())
            (d / "run02" / "run.json").write_text(json.dumps(dict(rec, verdict="FAIL")))

        def another(d: Path) -> None:
            shutil.rmtree(d / "run02"); shutil.copytree(d / "run03", d / "run02")

        def result(d: Path) -> None:
            raw = (d / "run02" / "result.bin").read_bytes()
            (d / "run02" / "result.bin").write_bytes(raw[:-1] + bytes([raw[-1] ^ 1]))

        def odd(d: Path) -> None:                                                             # a byte more, and the record made to give its checksum
            import zlib
            raw = (d / "run02" / "result.bin").read_bytes() + b"\0"
            (d / "run02" / "result.bin").write_bytes(raw)
            rec = json.loads((d / "run02" / "run.json").read_text())
            (d / "run02" / "run.json").write_text(json.dumps(dict(rec, board_crc32=f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}")))
        for change in (verdict, another, result, odd):
            d = self.copy()
            change(d)
            with self.subTest(change.__name__), self.assertRaisesRegex(ValueError, "^the stored run .*run02 is no passing run of p2, or its result is not the board's$"):
                J.stored_as_loaded(d, "p2")
        d = self.copy()
        shutil.rmtree(d / "run02")
        with self.assertRaisesRegex(ValueError, r"^the run of part 1 with p2 is not stored \(.*run02\)$"):
            J.stored_as_loaded(d, "p2")
        with self.assertRaisesRegex(ValueError, "the family has no member 'p9'"):
            J.stored_as_loaded(part_1(), "p9")

    def test_what_its_chain_wrote(self) -> None:
        d = self.copy()
        found = json.loads((d / C.FOUND[1]).read_text())
        for name, change, says in (("no number", lambda f: f["in_run_0"].pop("DNA"), "does not say what STAT, COR0 and the die's number read in run 0"),
                                   ("a register that is no text", lambda f: f["in_run_0"].update(COR0=None), "does not say what STAT, COR0 and the die's number read in run 0"),
                                   ("nothing of run 0", lambda f: f.pop("in_run_0"), "does not say what STAT, COR0 and the die's number read in run 0")):
            other = copy.deepcopy(found); change(other)
            (d / C.FOUND[1]).write_text(json.dumps(other))
            with self.subTest(name), self.assertRaisesRegex(ValueError, says):
                J.found_by_part_1(d)
        (d / C.FOUND[1]).write_text("[]")
        with self.assertRaisesRegex(ValueError, "does not say what"):
            J.found_by_part_1(d)
        (d / C.FOUND[1]).unlink()
        with self.assertRaisesRegex(ValueError, r"^part 1 of S5.6 is not stored complete \(.*as_loaded.json\)$"):
            J.found_by_part_1(d)


class Chain(unittest.TestCase):
    PART = 1

    def setUp(self) -> None:
        M.the_set("s5_6_p0")
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain56_")) / "chain"
        self.calls: list[int] = []
        self.built = C.built_sets(self.PART)

    def stored(self, n: int) -> None:
        """Runs 0 to n - 1 as the chain leaves them: the sets and the image kept, the runs in their directories."""
        self.root.mkdir(parents=True)
        (self.root / "prober.bin").write_bytes(s1a_run.IMAGE.read_bytes())
        for name, base in zip(C.NAMES[self.PART], self.built):
            (self.root / C.kept_name(name)).write_text(json.dumps(base, indent=1) + "\n")
        for k in range(n):
            shutil.copytree(good_run(C.NAMES[1][k]) if self.PART == 1 else good_2(k), self.root / f"run{k:02d}")


class ChainOfPartOne(Chain):
    def drive(self, **kw) -> dict:
        kw.setdefault("committed", ALWAYS)
        return C.drive(self.root, 1, kw.pop("built", self.built), lambda k: C.known_of(1, k), kw.pop("runner", runner_1(self.calls)), **kw)

    def test_run_0_alone_then_the_others(self) -> None:
        said: list[str] = []
        a = self.drive(committed=lambda path: "run00 is not committed whole", say=said.append)
        self.assertEqual((a["state"], self.calls, a.get("blocked"), a["held"]), ("go on", [0], None, "no further run before run 0 is committed as it stands: run00 is not committed whole"))
        self.assertEqual(said, ["run00: p0: the LUTs hold the member's digit — go on"])
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["held"], a["held"])
        self.assertEqual((self.root / "prober.bin").read_bytes(), s1a_run.IMAGE.read_bytes())
        self.assertEqual([json.loads((self.root / f"expected_s5_6_p{k}.json").read_text()) for k in range(6)], self.built)
        asked: list[str] = []
        a = self.drive(committed=lambda path: asked.append(path.name) or "", max_new=1)
        self.assertEqual((a["state"], self.calls, a["next_run"], asked, (self.root / C.FOUND[1]).exists()), ("go on", [0, 1], 2, ["run00"], False))

    def test_the_last_run_and_what_is_written(self) -> None:
        self.stored(5)
        a = self.drive()
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [5], ["go on"] * 5 + ["complete"]))
        self.assertEqual(a["closing"], {"problems": [], "members": 6, "turns_of_a_bit_of_the_register": 72})
        w = json.loads((self.root / C.FOUND[1]).read_text())
        self.assertEqual((w["schema"], w["label"], w["design"], [m["member"] for m in w["members"]], [m["dir"] for m in w["members"]]),
                         ("s5_6_as_loaded", "half-open", "s5b", list(st.MEMBERS), [f"run{k:02d}" for k in range(6)]))
        v0 = M.clean("s5_6_p0")[1]
        self.assertEqual(w["in_run_0"], {"STAT": v0["registers"]["STAT"]["value"], "COR0": v0["registers"]["COR0"]["value"], "DNA": f"{M.DNA:015x}"})
        self.assertEqual(J.found_by_part_1(self.root), w["in_run_0"])
        for k, m in enumerate(w["members"]):
            self.assertEqual((m["the_luts_hold"], m["register"], m["result_sha256"]),
                             ([f"{x:016x}" for x in st.contents(f"p{k}")], M.clean(f"s5_6_p{k}")[1]["table"], hashlib.sha256((self.root / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest()))
            self.assertEqual(m["bit_5"]["by_the_frames_read"], {"records": 96, "not_as_they_say": 0, "nothing_said_of": 0})
        self.assertNotIn('"_table"', (self.root / "chain.json").read_text())
        said: list[str] = []
        (self.root / "run01" / "verdict.json").write_text("{}\n")
        a = self.drive(say=said.append)
        self.assertEqual((a["state"], (self.root / C.FOUND[1]).exists(), self.calls), ("halted", False, [5]))
        self.assertIn("as_loaded.json taken away: the chain is not complete as it is stored now", said)
        self.assertEqual(a["why"], ["run01: the verdict stored beside the result is not what the judge says of the stored result",
                                    f"run01: the run directories after it were not looked at: {[f'run{k:02d}' for k in range(2, 6)]}"])

    def test_a_complete_chain_makes_no_run(self) -> None:
        self.stored(6)
        self.assertEqual((self.drive()["state"], self.calls), ("complete", []))

    def test_a_run_that_does_not_pass_halts_it(self) -> None:
        a = self.drive(runner=runner_1(self.calls, {1: "fstuck"}))
        self.assertEqual((a["state"], self.calls, a["runs"][1]["decision"]), ("halted", [0, 1], "halt"))
        self.assertTrue(any("run01: the run script's verdict is FAIL" in w for w in a["why"]) and any("run01: the judge says FAIL" in w for w in a["why"]))
        self.assertEqual((self.drive()["state"], self.calls), ("halted", [0, 1]), "nothing is run again")

    def test_another_member_on_the_card_halts_it(self) -> None:
        a = self.drive(runner=runner_1(self.calls, words=st.contents("p3")))
        self.assertEqual((a["state"], self.calls), ("halted", [0]))
        self.assertTrue(any("64 of the 64 LUTs hold otherwise than the member p0" in w for w in a["why"]), a["why"])

    def test_passing_runs_that_halt_it(self) -> None:
        a = self.drive(runner=runner_1(self.calls, envs={2: {"SM_DNA": "1ffffffffffffff"}}))
        self.assertEqual((a["state"], self.calls, a["runs"][2]["judge"]), ("halted", [0, 1, 2], "PASS"))
        self.assertEqual(a["why"], [f"run02: A PASSING RUN, and DNA reads 1ffffffffffffff; in run 0 it read {M.DNA:015x} — going on is the owner's to say"])
        self.root = self.root.parent / "other"
        self.calls.clear()
        real = C.status_seen.seen
        C.status_seen.seen = lambda v: {"bits": [{"bit": 5}, {"bit": 11}]}
        try:
            a = self.drive()
        finally:
            C.status_seen.seen = real
        self.assertEqual((a["state"], self.calls), ("halted", [0]))
        self.assertIn("run00: A PASSING RUN, and bit(s) [11] of the status showed in it", a["why"][0])

    def test_registers_that_read_otherwise_than_in_run_0(self) -> None:
        self.stored(2)
        a = C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))
        self.assertEqual(a["state"], "go on")
        real = C.in_run_0
        C.in_run_0 = lambda r: dict(real(r), STAT="0x401079fd" if r["dir"] == "run01" else real(r)["STAT"])
        try:
            a = C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))
        finally:
            C.in_run_0 = real
        self.assertEqual((a["state"], a["why"]), ("halted", ["run01: A PASSING RUN, and STAT reads 0x401079fd; in run 0 it read 0x401079fc — going on is the owner's to say"]))

    def test_bit_5_is_set_down_and_holds_nothing_up(self) -> None:
        a = self.drive(runner=runner_1(self.calls, {0: "bit5@9"}), max_new=1)
        self.assertEqual((a["state"], a["runs"][0]["bit_5"]["shown_after"], a["runs"][0]["bit_5"]["by_the_frames_read"]["not_as_they_say"]), ("go on", 1, 1))

    def test_what_is_stored_and_is_no_chain(self) -> None:
        self.stored(2)
        shutil.move(self.root / "run00", self.root / "run05")
        self.assertEqual(self.drive()["why"], ["the run directories are not run00, run01, ... without a gap: ['run01', 'run05']"])
        shutil.move(self.root / "run05", self.root / "run00")
        (self.root / "run02").write_text("no directory\n")
        self.assertEqual(self.drive()["why"], ["what has the name of a run and is not a directory: ['run02']"])
        (self.root / "run02").unlink()
        kept = self.root / C.kept_name("s5_6_p1")
        text = kept.read_text()
        kept.write_text(text.replace('"records": 108', '"records": 109'))
        self.assertEqual(self.drive()["why"], ["the set kept with the runs (expected_s5_6_p1.json) is not the set the build writes now, in more than which image it is"])
        kept.unlink()
        self.assertEqual(self.drive()["why"], ["5 of the 6 sets are kept with the runs, not all"])
        for name in C.NAMES[1]:
            (self.root / C.kept_name(name)).unlink(missing_ok=True)
        self.assertEqual(self.drive()["why"], ["runs are stored and the sets they were made with are not kept beside them"])
        self.assertEqual(self.calls, [])

    def test_a_record_that_does_not_show_the_run(self) -> None:
        self.stored(1)
        rec_path = self.root / "run00" / "run.json"
        rec = json.loads(rec_path.read_text())
        for name, change, says in (("of another stage", dict(stage="s5_6_p1"), "run00: the run record is of stage s5_6_p1, not s5_6_p0"),
                                   ("another word for COR1", dict(cor1={"word": "00000100"}), "run00: the run record says the run was given 00000100 for COR1; the set in force has 00000000"),
                                   ("not started", dict(went=False), "run00: the prober was not started"),
                                   ("the card copy not verified", dict(card_verified=False), "run00: the card copy was not verified"),
                                   ("a restart", dict(restart="data abort"), "run00: a reply showed an exception or a restart: data abort")):
            with self.subTest(name):
                rec_path.write_text(json.dumps(dict(rec, **change)))
                a = C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))
                self.assertEqual((a["state"], says in a["why"]), ("halted", True), a["why"])
        rec_path.write_text(json.dumps(rec))
        (self.root / "run00" / "wblk.bin").write_bytes(b"\0" * 8)
        self.assertEqual(C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))["why"], ["run00: a write block is beside a run that writes nothing, or was sent for it"])
        (self.root / "run00" / "wblk.bin").unlink()
        raw = (self.root / "run00" / "result.bin").read_bytes()
        (self.root / "run00" / "result.bin").write_bytes(raw[:-4] + bytes([raw[-4] ^ 1]) + raw[-3:])
        self.assertEqual(C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))["why"], ["run00: the stored result is not the one whose checksum the board gave"])

    def test_the_command_with_nothing_stored(self) -> None:
        empty = Path(scratch_dirs.mkdtemp(prefix="smempty56_")) / "none"
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_6_chain.py"), "--part", "1", "--dir", str(empty)], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.splitlines()[-1], empty.exists()), (0, "part 1: 0 run(s) stored of 6; the chain: go on", False))
        self.assertEqual(subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_6_chain.py")], capture_output=True, text=True).returncode, 2)

    def test_the_command_asked_to_go_on_says_what_held_it(self) -> None:
        import contextlib
        import io
        root = Path(scratch_dirs.mkdtemp(prefix="smheld56_")) / "part1"

        def no_board(root: Path, part: int):
            def run(k: int, out: Path) -> None:
                raise RuntimeError(f"before {out.name}: no fresh prompt; nothing was run")
            return run
        real, argv = C.board_runner, sys.argv
        C.board_runner, sys.argv = no_board, ["s5_6_chain.py", "--part", "1", "--go", "--dir", str(root)]
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = C.main()
        finally:
            C.board_runner, sys.argv = real, argv
        self.assertEqual((code, out.getvalue().splitlines()[-2:], (root / "run00").exists()),
                         (1, ["HELD: before run00: no fresh prompt; nothing was run", "part 1: 0 run(s) stored of 6; the chain: go on"], False))

    def test_the_command_at_a_halt(self) -> None:
        self.root.mkdir(parents=True)
        (self.root / "run00").write_text("no directory\n")
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_6_chain.py"), "--part", "1", "--dir", str(self.root)], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.splitlines()[-2:]),
                         (1, [f"HALTED — {C.AFTER_A_HALT}", "part 1: 0 run(s) stored of 6; the chain: halted"]))

    def test_more_runs_than_the_part_has(self) -> None:
        self.stored(6)
        shutil.copytree(self.root / "run05", self.root / "run06")
        self.assertEqual(self.drive()["why"], ["7 run directories for 6 runs"])
        self.assertEqual(self.calls, [])

    def test_the_image_and_the_sets_kept_with_the_runs(self) -> None:
        self.stored(1)
        for name, change, said in (("prober.bin", lambda b: b + b"x", "the image kept with the runs is not the image the set declares"),
                                   ("expected_s5_6_p2.json", lambda b: b"{", "the set kept with the runs (expected_s5_6_p2.json) is not the set the build writes now, in more than which image it is"),
                                   ("expected_s5_6_p2.json", lambda b: b.replace(self.built[0]["image_sha256"].encode(), b"0" * 64), "the sets kept with the runs do not name one image")):
            kept = (self.root / name).read_bytes()
            self.assertNotEqual(change(kept), kept, name)
            (self.root / name).write_bytes(change(kept))
            a = self.drive()
            (self.root / name).write_bytes(kept)
            self.assertEqual((a["state"], a["why"], self.calls), ("halted", [said], []))
        other = [dict(s, image_sha256="0" * 64, image_bytes=13, image_crc32="00000000") for s in self.built]
        a = C.assess(self.root, 1, other, lambda k: C.known_of(1, k))
        self.assertEqual((a["state"], a["made_with"]["image_from"]), ("go on", "kept with the runs"), "the runs are held to the sets kept with them, also when the build's image is another")

    def test_a_write_block_sent_for_a_run_that_writes_nothing(self) -> None:
        self.stored(1)
        rec_path = self.root / "run00" / "run.json"
        rec = json.loads(rec_path.read_text())
        rec_path.write_text(json.dumps(dict(rec, steps=rec["steps"] + [{"cmd": f"loady {s1a_run.WBLK_ADDR:08x}"}])))
        a = C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))
        self.assertIn("run00: a write block is beside a run that writes nothing, or was sent for it", a["why"])
        rec_path.write_text(json.dumps(dict(rec, stop="the console failed")))
        self.assertIn("run00: the run script stopped: the console failed", C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))["why"])
        rec_path.write_text("[]")
        self.assertEqual(C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))["why"], ["run00: the run record is not a record"])
        rec_path.write_text(json.dumps(rec))
        (self.root / "run00" / "result.bin").unlink()
        self.assertIn("run00: there is no stored result", C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))["why"])

    def test_the_chain_reads_the_verdict_itself(self) -> None:
        self.stored(3)
        real = J.judge_run
        for change, said in ((lambda v: v["frames"]["the_luts_hold"].update(the_member_s=False), "run01: the LUTs do not hold the member's digit by the table, or a turn of a bit of the register was not read"),
                             (lambda v: v["table"].pop(), "run01: the LUTs do not hold the member's digit by the table, or a turn of a bit of the register was not read"),
                             (lambda v: v["table"][4].update(outputs=None), "run01: the LUTs do not hold the member's digit by the table, or a turn of a bit of the register was not read"),
                             (lambda v: v["run"].update(member="p0"), "run01: the result is of the member p0: not the run the chain plans here")):
            def other(words, known_, planned_, kind, which, change=change):
                v = real(words, known_, planned_, kind, which)
                if which == "p1":
                    change(v)
                return v
            J.judge_run = other
            try:
                a = C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))
            finally:
                J.judge_run = real
            self.assertEqual((a["state"], a["runs"][1]["judge"]), ("halted", "PASS"), said)
            self.assertIn(said, a["why"])

        def broken(*_):
            raise IndexError("no such word")
        J.judge_run = broken
        try:
            self.assertEqual(C.assess(self.root, 1, self.built, lambda k: C.known_of(1, k))["why"][0], "run00: the judge could not judge the stored result: IndexError: no such word")
        finally:
            J.judge_run = real

    def test_the_tables_together(self) -> None:
        runs = [{"member": m, "_table": [dict(row) for row in M.clean(st.set_of(m))[1]["table"]]} for m in st.MEMBERS]
        self.assertEqual(C.close(1, runs), {"problems": [], "members": 6, "turns_of_a_bit_of_the_register": 72})
        said = ["the tables of the runs together are not every bit of the register turned from both bases in every member, each once"]
        for change in (lambda: runs[2]["_table"].pop(3), lambda: runs[2].update(member="p3"), lambda: runs[2]["_table"][0].update({"from": "all ones"})):
            runs = [{"member": m, "_table": [dict(row) for row in M.clean(st.set_of(m))[1]["table"]]} for m in st.MEMBERS]
            change()
            self.assertEqual(C.close(1, runs)["problems"], said)

    def test_a_run_that_cannot_begin_and_a_run_that_leaves_nothing(self) -> None:
        a = self.drive(refuses=lambda k, out: "the run script refuses the run (no card)")
        self.assertEqual((a["state"], a["blocked"], a["held"], self.calls, (self.root / "run00").exists()),
                         ("go on", True, "nothing was sent: the run script refuses the run (no card)", [], False))

        def no_prompt(k, out):
            raise RuntimeError("before run00: no fresh prompt; nothing was run")
        a = self.drive(runner=no_prompt)
        self.assertEqual((a["state"], a["blocked"], a["held"], (self.root / "run00").exists()), ("go on", True, "before run00: no fresh prompt; nothing was run", False))
        self.assertTrue(json.loads((self.root / "chain.json").read_text())["blocked"])
        begun: list[int] = []

        def leaves_nothing(k, out):
            self.assertEqual(begun, [], "a run that left nothing is not made again")      # said here, or a chain that makes it again goes on for ever
            begun.append(k)
        a = self.drive(runner=leaves_nothing)
        self.assertEqual((a["state"], a["why"], begun), ("halted", ["run00: there is no run record"], [0]))

    def test_the_time_of_a_run_is_set_down(self) -> None:
        self.root.mkdir(parents=True)
        C.timed(self.root, "run00", time.monotonic() - 7, "2026-12-20T00:00:00+0000")
        C.timed(self.root, "run01", time.monotonic() - 3, "2026-12-20T00:05:00+0000")
        times = json.loads((self.root / C.TIMES).read_text())
        self.assertEqual((sorted(times), times["run00"]["started"], 7 <= times["run00"]["seconds"] < 9, 3 <= times["run01"]["seconds"] < 5), (["run00", "run01"], "2026-12-20T00:00:00+0000", True, True))
        (self.root / C.TIMES).write_text("{")
        C.timed(self.root, "run02", time.monotonic(), "x")
        self.assertEqual(sorted(json.loads((self.root / C.TIMES).read_text())), ["run02"])

    def test_what_the_run_script_would_refuse(self) -> None:
        out = self.root / "run00"
        self.assertEqual(C.refusal(1, 0, out), "", "a dry run of the first set of part 1 is not refused")
        self.assertFalse(out.exists())
        self.assertEqual(C.refusal(2, 0, out), "", "nor one of part 2, where part 1 is stored")
        self.assertFalse(out.exists())
        there = in_the_tree_without("print(C.refusal(2, 0, Path(sys.argv[1])))", str(out))
        why = there.stdout.strip()
        self.assertTrue(why.startswith("the run script refuses the run (") and "the run of part 1 with p0 is not stored" in why, why + there.stderr[-300:])


class ChainOfPartTwo(Chain):
    PART = 2

    def setUp(self) -> None:
        super().setUp()
        self.first = part_1()

    def runner(self, faults: dict | None = None, envs: dict | None = None, **more):
        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            if k in (faults or {}) or k in (envs or {}) or more:
                run56(C.NAMES[2][k], fault=(faults or {}).get(k, ""), out=out, env=(envs or {}).get(k), kn=C.known_of(2, k, self.first), **more)
            else:
                shutil.copytree(good_2(k), out)
        return run

    def drive(self, **kw) -> dict:
        kw.setdefault("committed", ALWAYS)
        first = kw.pop("first", self.first)
        return C.drive(self.root, 2, self.built, lambda k: C.known_of(2, k, first), kw.pop("runner", self.runner()), first=first, **kw)

    def test_no_run_before_part_1_stands(self) -> None:
        nothing = self.root.parent / "no part 1"
        a = self.drive(first=nothing)
        self.assertEqual((a["state"], self.calls, a["held"]), ("go on", [], "no run of part 2 before part 1 stands: its chain is go on, 0 of 6 runs stored"))
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["part_1"]["why"], "its chain is go on, 0 of 6 runs stored")
        a = self.drive(committed=lambda path: f"{path.name} is not committed whole" if path == self.first else "")
        self.assertEqual((a["state"], self.calls, a["held"]), ("go on", [], "no run of part 2 before part 1 stands: part1 is not committed whole"))
        half = self.root.parent / "half"
        shutil.copytree(self.first, half)
        found = json.loads((half / C.FOUND[1]).read_text())
        found["in_run_0"]["STAT"] = "0x401079fd"
        (half / C.FOUND[1]).write_text(json.dumps(found, indent=1) + "\n")
        self.assertEqual(self.drive(first=half)["held"], "no run of part 2 before part 1 stands: as_loaded.json is not what its runs give now")
        (half / C.FOUND[1]).unlink()
        self.assertEqual(self.drive(first=half)["held"], "no run of part 2 before part 1 stands: as_loaded.json is not what its runs give now")
        shutil.rmtree(half / "run05")
        self.assertEqual(self.drive(first=half)["held"], "no run of part 2 before part 1 stands: its chain is go on, 5 of 6 runs stored")
        self.assertEqual(self.calls, [])

    def test_runs_are_stored_and_part_1_no_longer_stands(self) -> None:
        self.stored(1)
        a = C.assess(self.root, 2, self.built, lambda k: C.known_of(2, k, self.first), self.root.parent / "no part 1", ALWAYS)
        self.assertEqual((a["state"], a["why"]), ("halted", ["part 1 does not stand: its chain is go on, 0 of 6 runs stored"]))

    def test_run_0_alone_then_the_others(self) -> None:
        said: list[str] = []
        a = self.drive(committed=lambda path: "run00 is not committed whole" if path.name == "run00" else "", say=said.append)
        self.assertEqual((a["state"], self.calls, a["held"]), ("go on", [0], "no further run before run 0 is committed as it stands: run00 is not committed whole"))
        self.assertEqual(said, ["run00: p0: 32 write(s), 16 of 16 LUTs follow, bit 5 as said — go on"])
        self.assertEqual([json.loads((self.root / f"expected_s5_6r{k}.json").read_text()) for k in range(24)], self.built)
        a = self.drive(max_new=2)
        self.assertEqual((a["state"], self.calls, a["next_run"], (self.root / C.FOUND[2]).exists()), ("go on", [0, 1, 2], 3, False))
        self.assertEqual((a["runs"][2]["member"], a["runs"][2]["sites"], a["runs"][2]["luts"], a["runs"][2]["luts_that_follow"], a["runs"][2]["bit_5"]["said_after"]),
                         ("p0", ["SLICE_X40Y47", "SLICE_X40Y49", "SLICE_X14Y32", "SLICE_X14Y34"], 16, 16, 48))

    def test_the_last_run_and_the_graph(self) -> None:
        self.stored(23)
        (self.root / C.TIMES).write_text(json.dumps({f"run{k:02d}": {"seconds": 250.0 + k} for k in range(23)}))
        a = self.drive()
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [23], ["go on"] * 23 + ["complete"]))
        self.assertEqual(a["closing"], {"problems": [], "members": 6, "luts_turned": 384, "follow": 384, "writes": 768})
        g = json.loads((self.root / C.FOUND[2]).read_text())
        self.assertEqual((g["pins"], g["whole"], g["listed"], g["counts"]["with_a_driver"], g["given_back"]["not_given_back"]), (M.as_graph(NETS), True, [], 384, []),
                         "the graph the chain writes is the made-up device's nets, which no program of the chain was given")
        self.assertEqual((g["schema"], g["design"], g["dna"], F.edges(g["pins"])), ("s5_6_graph", "s5b", f"{M.DNA:015x}", M.edges(NETS)))
        self.assertEqual(([r["dir"] for r in g["runs"]["part_1"]], [r["member"] for r in g["runs"]["part_2"]][::4], g["runs"]["part_2"][7]["result_sha256"]),
                         ([f"run{k:02d}" for k in range(6)], list(st.MEMBERS), hashlib.sha256((self.root / "run07" / "result.bin").read_bytes()).hexdigest()))
        self.assertEqual(g["cost"], {"runs": 24, "writes": 768, "result_words": 24 * 117730, "writes_for_one_net_at_every_input_of_every_lut": 12,
                                     "writes_for_one_net_at_one_input_number": 2, "seconds_on_the_board": None, "runs_timed": 23}, "one run was not timed: no time is given")
        self.assertNotIn('"_table"', (self.root / "chain.json").read_text())
        self.assertNotIn('"_part_1"', (self.root / "chain.json").read_text())
        self.assertEqual(C.found(self.first, self.root)["pins"], g["pins"])
        (self.root / C.TIMES).write_text(json.dumps({f"run{k:02d}": {"seconds": 240.0} for k in range(24)}))
        cost = C.cost(self.root, a)
        self.assertEqual((cost["seconds_on_the_board"], cost["seconds_a_run"], cost["seconds_a_write_with_everything_around_it"], cost["seconds_for_one_net_at_every_input_of_every_lut"]),
                         (5760.0, 240.0, 7.5, 90.0))
        said: list[str] = []
        (self.root / "run20" / "verdict.json").write_text("{}\n")
        a = self.drive(say=said.append)
        self.assertEqual((a["state"], (self.root / C.FOUND[2]).exists()), ("halted", False))
        self.assertIn("graph.json taken away: the chain is not complete as it is stored now", said)
        with self.assertRaisesRegex(ValueError, "the chain of part 2 is halted"):
            C.found(self.first, self.root)
        with self.assertRaisesRegex(ValueError, "^part 1 does not stand: its chain is go on, 0 of 6 runs stored$"):
            C.found(self.root.parent / "no part 1", self.root)

    def test_the_command_gives_the_graph_of_what_is_stored(self) -> None:
        self.stored(24)
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_6_find.py"), "--part-1", str(self.first), "--part-2", str(self.root)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout[-300:] + done.stderr[-300:])
        g = json.loads(done.stdout)
        self.assertEqual((g["pins"], g["whole"], g["listed"], g["cost"]["runs_timed"]), (M.as_graph(NETS), True, [], 0))
        self.assertFalse((self.root / C.FOUND[2]).exists(), "the command writes nothing")
        shutil.rmtree(self.root / "run23")
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_6_find.py"), "--part-1", str(self.first), "--part-2", str(self.root)], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (2, "REFUSED: the chain of part 2 is go on"))

    def test_the_chain_reads_the_verdict_itself(self) -> None:
        self.stored(3)
        real = J.judge_run
        gone = lambda v: v["beside_run_0_of_part_1"].pop("COR0")                             # noqa: E731
        for change, said in ((lambda v: v["table"][5].update(follows=False), "run01: 15 of the run's 16 LUTs follow"), (lambda v: v.update(table=[]), "run01: 0 of the run's 0 LUTs follow"),
                             (lambda v: v["run"].update(run=0), "run01: the result is of run 0: not the run the chain plans here"),
                             (gone, "run01: the verdict does not set STAT, COR0 and the die's number beside run 0 of part 1"),
                             (lambda v: v["beside_run_0_of_part_1"]["COR0"].update(alike=False, here=["0x1"]),
                              "run01: A PASSING RUN, and COR0 reads ['0x1']; in run 0 of part 1 it read " + C.known_of(2, 1, self.first)["in_run_0_of_part_1"]["COR0"] + " — going on is the owner's to say"),
                             (lambda v: v["bit_5"].update(nothing_said_of_records=[7, 9]),
                              "run01: A PASSING RUN, and nothing could be said of bit 5 after 2 of its records: the map of the check bits has no word for a place of a frame read — "
                              "going on is the owner's to say")):
            def other(words, known_, planned_, kind, which, change=change):
                v = real(words, known_, planned_, kind, which)
                if which == 1:
                    change(v)
                return v
            J.judge_run = other
            try:
                a = C.assess(self.root, 2, self.built, lambda k: C.known_of(2, k, self.first), self.first, ALWAYS)
            finally:
                J.judge_run = real
            self.assertEqual((a["state"], a["runs"][1]["judge"]), ("halted", "PASS"), said)
            self.assertIn(said, a["why"])

    def test_the_tables_together(self) -> None:
        def runs() -> list[dict]:
            return [{"member": st.of_run(k)[0], "writes": 32, "_table": [dict(row) for row in M.clean(st.set_name(k))[1]["table"]]} for k in range(st.RUNS)]
        self.assertEqual(C.close(2, runs()), {"problems": [], "members": 6, "luts_turned": 384, "follow": 384, "writes": 768})
        r = runs(); r[7]["_table"][2]["follows"] = False
        self.assertEqual(C.close(2, r)["problems"], ["383 of 384 turns follow"])
        r = runs(); r[7]["_table"].pop()
        self.assertEqual(C.close(2, r)["problems"], ["the tables of the runs together are not the 64 LUTs in each of the six members, each once"])
        r = runs(); r[7]["member"] = "p2"
        self.assertEqual(C.close(2, r)["problems"], ["the tables of the runs together are not the 64 LUTs in each of the six members, each once"])

    def test_an_input_the_finding_lists_is_no_halt_and_the_graph_is_without_it(self) -> None:
        self.stored(24)
        a = C.assess(self.root, 2, self.built, lambda k: C.known_of(2, k, self.first), self.first, ALWAYS)
        self.assertEqual(a["state"], "complete")
        y, j = next((y, j) for y in range(64) for j in range(6) if NETS[y][j] == ("r", j))
        x = next(x for x in range(64) if x != y and NETS[x][j][0] == "r" and NETS[x][j] != ("r", j))     # a LUT that bit j does not turn in p<j>
        changed = copy.deepcopy(a)
        row = next(row for r in changed["runs"] if r["member"] == f"p{j}" for row in r["_table"] if row["lut"] == x)
        row["outputs_turned_over"] = f"{int(row['outputs_turned_over'], 16) | 1 << y:016x}"
        g = C.graph_of(self.root, changed["_part_1"], changed)
        self.assertEqual(([(e["lut"], e["input"]) for e in g["listed"]], g["pins"][y][j], g["whole"], g["counts"]["with_a_driver"]), ([(y, j)], None, True, 383))

    def test_a_run_that_does_not_pass_halts_it(self) -> None:
        a = self.drive(runner=self.runner({1: "wdeaf@9"}))
        self.assertEqual((a["state"], self.calls, a["runs"][1]["decision"], a["runs"][1]["luts_that_follow"]), ("halted", [0, 1], "halt", 4))
        self.assertTrue(any("run01: the run script's verdict is FAIL" in w for w in a["why"]) and any("run01: the judge says FAIL" in w for w in a["why"]))
        self.assertIn("the board is switched off and on by hand", a["after_a_halt"])
        self.assertEqual((self.drive()["state"], self.calls), ("halted", [0, 1]), "nothing is run again")

    def test_passing_runs_that_halt_it(self) -> None:
        a = self.drive(runner=self.runner({0: "wbit5@5"}))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"], len(a["why"])), ("halted", [0], "PASS", 1))
        self.assertIn("run00: A PASSING RUN, and bit 5 of the status is not as it was said beforehand: shown after record(s) [", a["why"][0])
        self.root, self.calls = self.root.parent / "dna", []
        a = self.drive(runner=self.runner(envs={0: {"SM_DNA": "2"}}))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"]), ("halted", [0], "PASS"))
        self.assertEqual(a["why"], [f"run00: A PASSING RUN, and DNA reads 000000000000002; in run 0 of part 1 it read {M.DNA:015x} — going on is the owner's to say"])
        self.root, self.calls = self.root.parent / "status", []
        real = C.status_seen.seen
        C.status_seen.seen = lambda v: {"bits": [{"bit": 5}, {"bit": 11}]} if v["run"]["kind"] == st.TURNS else real(v)     # in a run of part 2: part 1 stands as it is
        try:
            a = self.drive()
        finally:
            C.status_seen.seen = real
        self.assertEqual((a["state"], self.calls), ("halted", [0]))
        self.assertIn("run00: A PASSING RUN, and bit(s) [11] of the status showed in it", a["why"][0])

    def test_a_run_given_frames_of_part_1_that_are_not_the_stored_ones(self) -> None:
        """The run was judged, when it was made, against other frames than part 1 has stored: taken again it does not stand."""
        other = M.known("s5_6r4")                           # p1: the frames of a part 1 on the twin, named otherwise
        self.stored(4)

        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            run56(C.NAMES[2][k], out=out, kn=other)
        a = self.drive(runner=run)
        self.assertEqual((a["state"], self.calls), ("halted", [4]))
        self.assertEqual(a["why"], ["run04: the verdict stored beside the result is not what the judge says of the stored result"])

    def test_the_command_with_nothing_stored(self) -> None:
        tree = M.tree_without_s5_6()                        # part 1 is stored here since 2026-12-21: asked where it is not
        empty = Path(scratch_dirs.mkdtemp(prefix="smempty56_")) / "none"
        done = subprocess.run([sys.executable, "-B", str(tree / "host" / "s5_6_chain.py"), "--part", "2", "--dir", str(empty)], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.splitlines()[-2:], empty.exists()),
                         (0, ["HELD: no run of part 2 before part 1 stands: its chain is go on, 0 of 6 runs stored", "part 2: 0 run(s) stored of 24; the chain: go on"], False))
        done = subprocess.run([sys.executable, "-B", str(tree / "host" / "s5_6_find.py")], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (2, "REFUSED: part 1 does not stand: its chain is go on, 0 of 6 runs stored"))

    def test_the_command_asked_to_go_on_says_once_why_it_is_held_and_asks_for_no_run(self) -> None:
        empty = Path(scratch_dirs.mkdtemp(prefix="smempty56_")) / "none"
        code = ("asked = []; C.board_runner = lambda root, part: lambda k, out: asked.append(k); "      # no board here: the runner only notes that it was asked
                "sys.argv = ['s5_6_chain.py', '--part', '2', '--go', '--dir', sys.argv[1]]; code = C.main(); print('ASKED', asked, 'CODE', code)")
        done = in_the_tree_without(code, str(empty))
        lines = done.stdout.splitlines()
        self.assertEqual(([line for line in lines if line.startswith("HELD")], lines[-2:]),
                         (["HELD: no run of part 2 before part 1 stands: its chain is go on, 0 of 6 runs stored"], ["part 2: 0 run(s) stored of 24; the chain: go on", "ASKED [] CODE 0"]), done.stderr[-400:])


class TheComparison(unittest.TestCase):
    """The graph held to nets: here the made-up device's stand for the design's, and are changed to be other."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.found = F.graph(*M.model_tables(NETS), design="made up")

    def test_the_graph_of_the_device_against_the_device_s_nets(self) -> None:
        c = K.compare(self.found, nets_of(NETS))
        n = len(M.edges(NETS))
        self.assertEqual((c["the_graph_is_the_design_s"], c["missed"], c["not_there"], c["register_inputs_other"], c["listed"]), (True, [], [], [], 0))
        self.assertEqual(c["counts"], {"inputs": 384, "on_a_lut_in_the_design": n, "on_a_lut_in_the_graph": n, "on_the_register_in_the_design": 384 - n,
                                       "on_the_register_in_the_graph": 384 - n, "alike": 384, "missed": 0, "not_there": 0, "register_inputs_other": 0})
        k = c["controls"]
        self.assertEqual((k["askings"], k["the_nets_say_nothing"] + k["the_nets_say_a_turn"], k["the_nets_say_a_turn"], k["of_those_read_something"], k["of_those_read_nothing"]),
                         (6 * (6 * 64 + 64 * 63), 6 * (6 * 64 + 64 * 63), self.found["given_back"]["turned"], [], []))

    def test_a_design_that_has_an_edge_elsewhere(self) -> None:
        x, y, j = M.edges(NETS)[5]
        other = next(q for q in range(64) if q not in (x, y) and (q, y, j) not in M.edges(NETS) and y not in F.reaches(M.as_graph(NETS), j)[("lut", q)] | {q}
                     and q not in F.reaches(M.as_graph(NETS), j)[("lut", y)])
        design = [list(six) for six in NETS]; design[y][j] = ("l", other)                    # the design says `other` drives it; the device has x there
        c = K.compare(self.found, nets_of(design))
        self.assertEqual(c["the_graph_is_the_design_s"], False)
        line = {"lut": y, "input": j, "the_design_has": {"lut": other}, "the_graph_has": {"lut": x}, "seen_through": self.found["seen_through"][y][j]}
        self.assertEqual((c["missed"], c["not_there"], c["register_inputs_other"]), ([line], [line], []))
        self.assertEqual((c["counts"]["alike"], c["counts"]["missed"], c["counts"]["not_there"]), (383, 1, 1))
        self.assertIn({"member": f"p{j}", "source": {"lut": x}, "lut": y}, c["controls"]["of_those_read_something"])
        self.assertIn({"member": f"p{j}", "source": {"lut": other}, "lut": y}, c["controls"]["of_those_read_nothing"])

    def test_an_edge_the_device_does_not_have_and_one_the_design_does_not(self) -> None:
        x, y, j = M.edges(NETS)[0]
        design = [list(six) for six in NETS]; design[y][j] = ("r", j)                        # the device has an edge where the design has the register
        c = K.compare(self.found, nets_of(design))
        self.assertEqual((len(c["missed"]), [(e["lut"], e["input"], e["the_graph_has"]) for e in c["not_there"]], c["register_inputs_other"], c["the_graph_is_the_design_s"]),
                         (0, [(y, j, {"lut": x})], [], False))
        y2, j2 = next((y, j) for y in range(64) for j in range(6) if NETS[y][j] == ("r", j))
        x2 = next(q for q in range(64) if q != y2 and q not in F.reaches(M.as_graph(NETS), j2)[("lut", y2)])
        design = [list(six) for six in NETS]; design[y2][j2] = ("l", x2)                     # the design has an edge the device does not have
        c = K.compare(self.found, nets_of(design))
        self.assertEqual(([(e["lut"], e["input"], e["the_design_has"], e["the_graph_has"]) for e in c["missed"]], c["not_there"], c["counts"]["missed"]),
                         ([(y2, j2, {"lut": x2}, {"register": j2})], [], 1))
        design = [list(six) for six in NETS]; design[y2][j2] = ("r", (j2 + 1) % 6)           # and an input on another bit of the register than the device has it on
        c = K.compare(self.found, nets_of(design))
        self.assertEqual(([(e["lut"], e["input"]) for e in c["register_inputs_other"]], c["missed"], c["not_there"], c["counts"]["register_inputs_other"]), ([(y2, j2)], [], [], 1))

    def test_an_input_the_graph_does_not_have(self) -> None:
        x, y, j = M.edges(NETS)[3]
        found = copy.deepcopy(self.found)
        found["pins"][y][j] = None
        found["listed"] = [{"lut": y, "input": j, "why": "no source turns it", "sources": []}]
        c = K.compare(found, nets_of(NETS))
        self.assertEqual(([(e["lut"], e["input"], e["the_graph_has"]) for e in c["missed"]], c["not_there"], c["listed"], c["counts"]["alike"], c["the_graph_is_the_design_s"]),
                         ([(y, j, None)], [], 1, 383, False))
        y2, j2 = next((y, j) for y in range(64) for j in range(6) if NETS[y][j][0] == "r")
        found = copy.deepcopy(self.found); found["pins"][y2][j2] = None
        self.assertEqual([(e["lut"], e["input"]) for e in K.compare(found, nets_of(NETS))["register_inputs_other"]], [(y2, j2)])

    def test_a_reading_that_the_design_s_nets_do_not_give_though_every_driver_is_alike(self) -> None:
        x, y, j = M.edges(NETS)[2]
        q = next(q for q in range(64) if q != y and y not in F.reaches(M.as_graph(NETS), j)[("lut", q)])
        found = copy.deepcopy(self.found); found["seen_through"][y][j].append({"lut": q})    # LUT q was read turning LUT y, and the nets have no way from q to y
        c = K.compare(found, nets_of(NETS))
        self.assertEqual((c["counts"]["alike"], c["missed"], c["not_there"], c["controls"]["of_those_read_something"], c["controls"]["of_those_read_nothing"], c["the_graph_is_the_design_s"]),
                         (384, [], [], [{"member": f"p{j}", "source": {"lut": q}, "lut": y}], [], False))
        found = copy.deepcopy(self.found); found["seen_through"][y][j].remove({"lut": x})    # and LUT x was not read turning LUT y, which the nets say it does
        c = K.compare(found, nets_of(NETS))
        self.assertEqual((c["counts"]["alike"], c["controls"]["of_those_read_something"], c["controls"]["of_those_read_nothing"], c["the_graph_is_the_design_s"]),
                         (384, [], [{"member": f"p{j}", "source": {"lut": x}, "lut": y}], False))

    def test_the_command_in_a_repository_that_has_both(self) -> None:
        repo = Path(scratch_dirs.mkdtemp(prefix="smgit56_"))
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *a],  # noqa: E731
                                        capture_output=True, text=True, check=True)
        git("init", "-q")
        nets, there = repo / "nets.json", repo / "found"
        there.mkdir()
        nets.write_text(json.dumps(nets_of(NETS)) + "\n")
        (there / K.GRAPH).write_text(json.dumps(self.found) + "\n")
        git("add", "nets.json"); git("commit", "-q", "-m", "the nets")
        said: list[str] = []

        def run(*argv: str) -> tuple[int, str]:
            import contextlib
            import io
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = K.main(["--dir", str(there), *argv], nets=nets, root=repo)
            said.append(out.getvalue())
            return code, out.getvalue()
        self.assertEqual(run(), (2, "REFUSED: the graph is held to the nets only where both are in git as they stand: graph.json is not in the last commit\n"))
        git("add", "found"); git("commit", "-q", "-m", "the graph")
        code, text = run()
        c = json.loads(text)
        self.assertEqual((code, c["the_graph_is_the_design_s"], c["graph"]["file"], c["nets"]["file"], c["nets"]["in_git_before_the_graph"], (there / K.COMPARISON).exists()),
                         (0, True, "found/graph.json", "nets.json", True, False))
        self.assertEqual((c["graph"]["last_changed_in"], c["nets"]["last_changed_in"]), (K.last_commit(there / K.GRAPH), K.last_commit(nets)))
        self.assertEqual((run("--write")[0], json.loads((there / K.COMPARISON).read_text())), (0, c))
        nets.write_text(json.dumps(nets_of(NETS)) + "\n\n")
        self.assertEqual(run(), (2, "REFUSED: the graph is held to the nets only where both are in git as they stand: nets.json is not in the last commit as it stands\n"))
        x, y, j = M.edges(NETS)[0]
        other = [list(six) for six in NETS]; other[y][j] = ("r", j)
        nets.write_text(json.dumps(nets_of(other)) + "\n")
        git("add", "nets.json"); git("commit", "-q", "-m", "other nets")
        code, text = run()
        c = json.loads(text)
        self.assertEqual((code, c["the_graph_is_the_design_s"], len(c["not_there"]), c["nets"]["in_git_before_the_graph"]), (1, False, 1, False), "nets that came into git after the graph are said to")
        (there / K.GRAPH).write_text(json.dumps(self.found) + "\n\n")
        nets.write_text(json.dumps(nets_of(NETS)) + "\n")
        git("add", "-A"); git("commit", "-q", "-m", "both at once")
        code, text = run()
        self.assertEqual((code, json.loads(text)["nets"]["in_git_before_the_graph"]), (0, False), "nets and graph of one commit: the nets were not there before")
        (there / K.GRAPH).write_text("{}\n")
        git("add", "-A"); git("commit", "-q", "-m", "no graph")
        self.assertEqual(run(), (2, "REFUSED: ValueError: not a graph of S5.6 and the nets of a probe design\n"))

    def test_what_is_no_graph_and_no_nets(self) -> None:
        for found, nets in ((dict(self.found, schema="another"), nets_of(NETS)), (self.found, dict(nets_of(NETS), schema="another")),
                            (dict(self.found, pins=self.found["pins"][:63]), nets_of(NETS)), (self.found, {"schema": "probe_design_nets", "pins": [six[:5] for six in M.as_graph(NETS)]})):
            with self.assertRaises(ValueError):
                K.compare(found, nets)

    def test_in_the_model_the_design_s_own_nets_come_out_as_the_design_s(self) -> None:
        nets = json.loads(K.NETS.read_text())
        pins = [[("l", p["lut"]) if "lut" in p else ("r", p["register"]) for p in six] for six in nets["pins"]]
        c = K.compare(F.graph(*M.model_tables(pins), design="s5b"), nets)
        self.assertEqual((c["the_graph_is_the_design_s"], c["counts"]["on_a_lut_in_the_design"], c["counts"]["alike"]), (True, 92, 384))

    def test_it_runs_only_where_the_graph_is_in_git(self) -> None:
        repo = Path(scratch_dirs.mkdtemp(prefix="smgit56_"))
        git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *a],  # noqa: E731
                                        capture_output=True, text=True, check=True)
        git("init", "-q")
        (repo / "nets.json").write_text("{}\n")
        git("add", "nets.json"); git("commit", "-q", "-m", "the nets")
        first = K.last_commit(repo / "nets.json")
        graph = repo / "graph.json"
        self.assertEqual(K.in_git(graph), "graph.json is not there as a file")
        graph.write_text("{}\n")
        self.assertEqual(K.in_git(graph), "graph.json is not in the last commit")
        git("add", "graph.json")
        self.assertEqual(K.in_git(graph), "graph.json is not in the last commit", "what is only staged is not in git")
        git("commit", "-q", "-m", "the graph")
        self.assertEqual(K.in_git(graph), "")
        second = K.last_commit(graph)
        self.assertEqual((len(first), len(second), first != second, K.before(first, second, repo), K.before(second, first, repo), K.before(None, second, repo)), (40, 40, True, True, False, None))
        graph.write_text("{ }\n")
        self.assertEqual(K.in_git(graph), "graph.json is not in the last commit as it stands")
        graph.unlink(); graph.symlink_to(repo / "nets.json")
        self.assertEqual(K.in_git(graph), "graph.json is not there as a file")
        self.assertEqual(K.in_git(Path(scratch_dirs.mkdtemp(prefix="smnogit56_")) / "graph.json"), "graph.json is not there as a file")
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_6_compare.py"), "--dir", str(repo)], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.strip()), (2, "REFUSED: the graph is held to the nets only where both are in git as they stand: graph.json is not there as a file"))


class NoProgramOfTheFindingHasTheNets(unittest.TestCase):
    """docs/s5_plan.md, section 21: the lists, the judge, the program that reads the graph and the chain are not given
    what hangs on what in the design. Held two ways: by what the programs say, and by what they open."""

    FINDING = ("s5_6_states.py", "s5_6_judge.py", "s5_6_find.py", "s5_6_chain.py")
    OF_THE_NETS = ("nets.json", "s5b_nets", "s5b_luts", "placed.tcl", "make_s5b", "members.tcl", "build_s5b", "s5_6_compare")

    def test_none_names_a_file_that_has_them(self) -> None:
        host = ROOT / "host"
        for name in self.FINDING + ("s1a_run.py",):
            text = (host / name).read_text()
            code = "\n".join(line.split("#")[0] for line in text.split('"""')[2].splitlines()) if name != "s1a_run.py" else text
            for word in self.OF_THE_NETS:
                self.assertNotIn(word, code if name != "s5_6_chain.py" or word != "s5_6_compare" else code, f"{name}: {word}")
        self.assertIn("nets.json", (host / "s5_6_compare.py").read_text())
        others = [p.name for p in host.glob("*.py") if p.name != "s5_6_compare.py" and "pl/s5b/nets" in p.read_text().replace('" / "', "/")]
        self.assertEqual(others, [])
        self.assertEqual([p.name for p in host.glob("*.py") if p.name != "s5_6_compare.py" and "import s5_6_compare" in p.read_text()], [])
        self.assertNotIn('"pins"', json.dumps(json.loads((ROOT / "pl" / "s5b" / "design.json").read_text())).replace('"pins": {"I0": "A1"', ""))

    def test_none_opens_one(self) -> None:
        """The plans, a judged run of each part, both chains taken again from what is stored, and the graph: with every
        file that is opened written down."""
        self.assertEqual(part_1().name, "part1")
        second = Path(scratch_dirs.mkdtemp(prefix="smopen56_")) / "part2"
        second.mkdir()
        shutil.copytree(good_2(0), second / "run00")
        (second / "prober.bin").write_bytes(s1a_run.IMAGE.read_bytes())
        for name, base in zip(C.NAMES[2], C.built_sets(2)):
            (second / C.kept_name(name)).write_text(json.dumps(base, indent=1) + "\n")
        script = f"""
import sys, json
opened = []
sys.addaudithook(lambda event, args: opened.append(str(args[0])) if event == "open" else None)
sys.path.insert(0, {str(ROOT / 'host')!r})
from pathlib import Path
import s1a_run, s5_6_states as st, s5_6_judge as J, s5_6_find as F, s5_6_chain as C
design, census, table = (json.loads(p.read_text()) for p in (st.DESIGN, s1a_run.s2_2_shares.CENSUS, st.TABLE))
st.plan_as_loaded("p3", design, census, table); st.plan(17, design, census, table)
first, second = Path({str(part_1())!r}), Path({str(second)!r})
one = C.part_1_stands(first, committed=lambda _: "")
assert one["why"] == "", one["why"]
a2 = C.assess(second, 2, C.built_sets(2), lambda k: C.known_of(2, k, first), first, committed=lambda _: "")
assert (a2["state"], len(a2["runs"]), a2["runs"][0]["judge"]) == ("go on", 1, "PASS"), a2.get("why")
g = F.graph(*C.tables(one["_assessed"], a2))
assert g["counts"]["inputs"] == 384 and not g["whole"]
print(json.dumps(sorted(set(opened))))
"""
        done = subprocess.run([sys.executable, "-B", "-c", script], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        opened = json.loads(done.stdout.splitlines()[-1])
        of_the_design = sorted(Path(p).name for p in opened if "/pl/s5b/" in p)
        self.assertEqual(of_the_design, ["design.json"], "of the design's directory the finding opens its record and nothing else")
        self.assertTrue(any(p.endswith("evidence/s5_2_17A6/table.json") for p in opened) and any(p.endswith("result.bin") for p in opened), "the hook saw what was opened")
        for p in opened:
            for word in self.OF_THE_NETS:
                self.assertNotIn(word, Path(p).name, p)


if __name__ == "__main__":
    unittest.main()
