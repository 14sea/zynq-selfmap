"""The chain of S5.4 — docs/s5_plan.md, sections 5 and 19: fourteen runs on the pretend board, with the device as S5.3 stored it under the
member w16 (tests/s5_4_made_up.py)."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s5_4_chain as C  # noqa: E402
import s5_4_judge as J  # noqa: E402
import s5_4_made_up as M  # noqa: E402
import s5_4_states as st  # noqa: E402
import scratch_dirs  # noqa: E402
from s5_4_made_up import good_run, known, run54  # noqa: E402


class ThroughTheRunScript(unittest.TestCase):
    def test_a_run_is_made_judged_and_stored_whole(self):
        out = good_run(0)
        rec = json.loads((out / "run.json").read_text())
        self.assertEqual((rec["stage"], rec["verdict"], rec["cor1"]["word"]), ("s5_4r0", "PASS", "00000000"))
        self.assertEqual(json.loads((out / "verdict.json").read_text()), json.loads(json.dumps(M.clean(0)[1])), "what the judge says of the same run made without the script")
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json", "wblk.bin"])

    def test_a_run_that_stops_is_stored_and_failed(self):
        rec, _, out = run54(13, "wdeaf@3")
        self.assertEqual((rec["verdict"], rec["went"]), ("FAIL", True))
        self.assertEqual(json.loads((out / "verdict.json").read_text())["header"]["status"], "0xa0a")


class TheChain(unittest.TestCase):
    def setUp(self) -> None:
        M.the_set(0)
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain54_")) / "chain"
        self.calls: list[int] = []
        self.built = C.built_sets()

    def runner(self, faults: dict | None = None, **more):
        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            if k in (faults or {}) or more:
                run54(k, fault=(faults or {}).get(k, ""), out=out, **more)
            else:
                shutil.copytree(good_run(k), out)
        return run

    def drive(self, **kw) -> dict:
        kw.setdefault("committed", lambda path: "")       # the directories here are in no repository: said to be committed, unless a test asks
        return C.drive(self.root, kw.pop("built", self.built), known(), kw.pop("runner", self.runner()), **kw)

    def stored(self, n: int) -> None:
        """Runs 0 to n - 1 as the chain leaves them: the sets and the image kept, the runs in their directories."""
        self.root.mkdir(parents=True)
        (self.root / "prober.bin").write_bytes(s1a_run.IMAGE.read_bytes())
        for k, base in enumerate(self.built):
            (self.root / C.kept_name(k)).write_text(json.dumps(base, indent=1) + "\n")
        for k in range(n):
            shutil.copytree(good_run(k), self.root / f"run{k:02d}")

    def assess(self) -> dict:
        return C.assess(self.root, self.built, known())

    def test_run_0_alone_then_the_others(self):
        said: list[str] = []
        a = self.drive(committed=lambda path: "run00 is not committed whole", say=said.append)
        self.assertEqual((a["state"], self.calls, a.get("blocked"), a["held"]), ("go on", [0], None, "no further run before run 0 is committed as it stands: run00 is not committed whole"))
        self.assertEqual(said, ["run00: SLICE_X11Y7: 64 write(s), 32 of 32 cells follow, bit 5 as said — go on"])
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["held"], a["held"])
        self.assertEqual((self.root / "prober.bin").read_bytes(), s1a_run.IMAGE.read_bytes())
        self.assertEqual([json.loads((self.root / f"expected_s5_4r{k}.json").read_text()) for k in range(14)], self.built)
        asked: list[str] = []
        a = self.drive(committed=lambda path: asked.append(path.name) or "", max_new=1)
        self.assertEqual((a["state"], self.calls, a["next_run"], asked, (self.root / C.TABLE).exists()), ("go on", [0, 1], 2, ["run00"], False))

    def test_the_last_run_and_the_table(self):
        self.stored(13)
        a = self.drive()
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [13], ["go on"] * 13 + ["complete"]))
        self.assertEqual(a["closing"], {"cells": 344, "in_a_table": 344, "follow": 344, "sites": 23, "problems": []})
        t = json.loads((self.root / C.TABLE).read_text())
        self.assertEqual((t["label"], t["design"], t["member"], t["counts"], len(t["entries"])), ("half-open", "s5a", "w16", {"sites": 23, "cells": 344, "follow": 344}, 344))
        self.assertEqual([r["result_sha256"] for r in t["runs"]], [hashlib.sha256((self.root / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(14)])
        self.assertEqual([(e["run"], e["site"], e["lut"]) for e in t["entries"][255:257]], [("run07", "SLICE_X11Y7", 3), ("run08", "SLICE_X13Y44", 4)])
        self.assertNotIn('"_table"', (self.root / "chain.json").read_text())
        said: list[str] = []
        (self.root / "run01" / "verdict.json").write_text("{}\n")
        a = self.drive(say=said.append)
        self.assertEqual((a["state"], (self.root / C.TABLE).exists(), self.calls), ("halted", False, [13]))
        self.assertIn("write_table.json taken away: the chain is not complete as it is stored now", said)
        self.assertEqual(a["why"], ["run01: the verdict stored beside the result is not what the judge says of the stored result",
                                    f"run01: the run directories after it were not looked at: {[f'run{k:02d}' for k in range(2, 14)]}"])

    def test_a_complete_chain_makes_no_run(self):
        self.stored(14)
        self.assertEqual((self.drive()["state"], self.calls), ("complete", []))

    def test_a_run_that_does_not_pass_halts_it(self):
        a = self.drive(runner=self.runner({1: "wdeaf@9"}))
        self.assertEqual((a["state"], self.calls, a["runs"][1]["decision"], a["runs"][1]["cells_that_follow"]), ("halted", [0, 1], "halt", 4))
        self.assertTrue(any("run01: the run script's verdict is FAIL" in w for w in a["why"]) and any("run01: the judge says FAIL" in w for w in a["why"]))
        self.assertIn("the board is switched off and on by hand", a["after_a_halt"])
        self.assertEqual((self.drive()["state"], self.calls), ("halted", [0, 1]), "nothing is run again")

    def test_passing_runs_that_halt_it(self):
        a = self.drive(runner=self.runner({0: "wbit5@5"}))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"], len(a["why"])), ("halted", [0], "PASS", 1))
        self.assertIn("run00: A PASSING RUN, and bit 5 of the status is not as it was said beforehand: shown after record(s) [", a["why"][0])
        self.root = self.root.parent / "other"
        real = C.status_seen.seen
        C.status_seen.seen = lambda v: {"bits": [{"bit": 5}, {"bit": 11}]}
        try:
            a = self.drive()
        finally:
            C.status_seen.seen = real
        self.assertEqual((a["state"], a["runs"][0]["status_bits_other_than_bit_5"], len(a["why"])), ("halted", [11], 1))
        self.assertIn("A PASSING RUN, and bit(s) [11] of the status showed in it", a["why"][0])
        self.root = self.root.parent / "a third"
        a = self.drive(runner=lambda k, out: run54(k, out=out, env={"SM_CREG": f"cor1:0,cor0:{0x02003FE5 + (k == 1):x}"}))
        self.assertEqual((a["state"], len(a["runs"]), [r["judge"] for r in a["runs"]]), ("halted", 2, ["PASS", "PASS"]))
        self.assertEqual(a["why"], ["run01: A PASSING RUN, and COR0 reads 0x02003fe6; in run 0 it read 0x02003fe5 — going on is the owner's to say"])
        self.root = self.root.parent / "a fourth"
        a = self.drive(runner=lambda k, out: run54(k, out=out, env={"SM_CREG": f"cor1:0,stat:{0x401079FC + (k == 1):x},cor0:{0x02003FE5 + (k == 1):x}"}))
        self.assertEqual([w.split(";")[0] for w in a["why"]], ["run01: A PASSING RUN, and STAT reads 0x401079fd", "run01: A PASSING RUN, and COR0 reads 0x02003fe6"], "both, where both read otherwise")

    def test_what_keeps_a_run_from_being_started(self):
        a = self.drive(refuses=lambda k, out: f"the run script refuses the run (REFUSED: no run {k})")
        self.assertEqual((self.calls, a["blocked"], a["held"]), ([], True, "nothing was sent: the run script refuses the run (REFUSED: no run 0)"))

        def cannot(k, out):
            raise RuntimeError("before run00: no fresh prompt; nothing was run")
        a = self.drive(runner=cannot)
        self.assertEqual((a["state"], a["blocked"], a["held"], (self.root / "run00").exists()), ("go on", True, "before run00: no fresh prompt; nothing was run", False))
        begun: list[int] = []

        def leaves_nothing(k, out):
            self.assertEqual(begun, [], "a run that left nothing is not made again")      # said here, or a chain that makes it again goes on for ever
            begun.append(k)
        a = self.drive(runner=leaves_nothing)
        self.assertEqual((a["state"], a["why"], begun), ("halted", ["run00: there is no run record"], [0]))

    def test_the_image_and_the_sets_kept_with_the_runs(self):
        self.drive(max_new=1)
        for name, change, said in (("prober.bin", lambda b: b + b"x", "the image kept with the runs is not the image the set declares"),
                                   ("expected_s5_4r1.json", lambda b: b.replace(b'"records": 404', b'"records": 405'),
                                    "the set kept with the runs (expected_s5_4r1.json) is not the set the build writes now, in more than which image it is"),
                                   ("expected_s5_4r2.json", lambda b: b"{", "the set kept with the runs (expected_s5_4r2.json) is not the set the build writes now, in more than which image it is"),
                                   ("expected_s5_4r2.json", lambda b: b.replace(s1a_run.STAGES and self.built[0]["image_sha256"].encode(), b"0" * 64), "the sets kept with the runs do not name one image")):
            kept = (self.root / name).read_bytes()
            self.assertNotEqual(change(kept), kept, name)
            (self.root / name).write_bytes(change(kept))
            a = self.assess()
            (self.root / name).write_bytes(kept)
            self.assertEqual((a["state"], a["why"]), ("halted", [said]))
        (self.root / "expected_s5_4r2.json").unlink()
        self.assertEqual(self.assess()["why"], ["13 of the 14 sets are kept with the runs, not all"])
        for k in (0, 1, *range(3, 14)):
            (self.root / f"expected_s5_4r{k}.json").unlink()
        self.assertEqual(self.assess()["why"], ["runs are stored and the sets they were made with are not kept beside them"])

    def test_an_image_of_the_build_that_is_another(self):
        self.drive(max_new=1)
        other = [dict(s, image_sha256="0" * 64, image_bytes=13, image_crc32="00000000") for s in self.built]
        a = C.assess(self.root, other, known())
        self.assertEqual((a["state"], a["made_with"]["image_from"]), ("go on", "kept with the runs"), "the runs are held to the sets kept with them, also when the build's image is another")

    def test_what_a_stored_run_must_show(self):
        self.drive(max_new=1)
        d = self.root / "run00"
        rec = json.loads((d / "run.json").read_text())
        kept = {p.name: p.read_bytes() for p in d.iterdir()}

        def with_(name: str, data: bytes) -> list[str]:
            (d / name).write_bytes(data)
            a = self.assess()
            (d / name).write_bytes(kept[name])
            self.assertEqual(a["state"], "halted", name)
            return a["why"]
        self.assertIn("run00: the write block kept beside the run is not the block planned for it", with_("wblk.bin", kept["wblk.bin"][:-1] + b"\x01"))
        self.assertIn("run00: the stored result is not the one whose checksum the board gave", with_("result.bin", kept["result.bin"][:-1] + b"\x01"))
        self.assertEqual(with_("run.json", b"[]"), ["run00: the run record is not a record"])
        for change, said in ((dict(stage="s5_4r1"), "run00: the run record is of stage s5_4r1, not s5_4r0"),
                             (dict(cor1=None), "run00: the run record says the run was given None for COR1; the set in force has 00000000"),
                             (dict(card_verified=False), "run00: the card copy was not verified"),
                             (dict(stop="the console failed"), "run00: the run script stopped: the console failed"),
                             (dict(went=False), "run00: the prober was not started"),
                             (dict(verdict="FAIL", problems=["x"]), "run00: the run script's verdict is FAIL: ['x']"),
                             (dict(restart={"step": 3}), "run00: a reply showed an exception or a restart: {'step': 3}")):
            self.assertIn(said, with_("run.json", json.dumps(dict(rec, **change)).encode()), change)
        (d / "result.bin").unlink()
        self.assertIn("run00: there is no stored result", self.assess()["why"])
        (d / "result.bin").write_bytes(kept["result.bin"])
        self.assertEqual(self.assess()["state"], "go on")

    def test_the_chain_reads_the_verdict_itself(self):
        self.stored(3)
        real = J.judge_run
        for change, said in ((lambda v: v["table"][5].update(follows=False), "run01: 31 of the run's 32 cells follow"), (lambda v: v.update(table=[]), "run01: 0 of the run's 0 cells follow"),
                             (lambda v: v["run"].update(run=0), "run01: the result is of run 0: not the run the chain plans here"),
                             (lambda v: v["bit_5"].update(nothing_said_of_records=[7, 9]),
                              "run01: A PASSING RUN, and nothing could be said of bit 5 after 2 of its records: the map of the check bits has no word for a place of a frame read — "
                              "going on is the owner's to say")):
            def other(words, known_, planned_, k, change=change):
                v = real(words, known_, planned_, k)
                if k == 1:
                    change(v)
                return v
            J.judge_run = other
            try:
                a = self.assess()
            finally:
                J.judge_run = real
            self.assertEqual((a["state"], a["runs"][1]["judge"]), ("halted", "PASS"), said)
            self.assertIn(said, a["why"])

        def broken(*_):
            raise IndexError("no such word")
        J.judge_run = broken
        try:
            self.assertEqual(self.assess()["why"][0], "run00: the judge could not judge the stored result: IndexError: no such word")
        finally:
            J.judge_run = real

    def test_the_tables_together(self):
        rows = [{"_table": [dict(row) for row in M.clean(k)[1]["table"]]} for k in range(14)]
        self.assertEqual(C.close(rows, known())["problems"], [])
        rows[1]["_table"][0]["address"] = rows[1]["_table"][1]["address"]
        self.assertEqual(C.close(rows, known())["problems"], ["the tables of the runs together are not the cells of the rule, each once and at its place"])
        rows[2]["_table"][0]["follows"] = False
        self.assertEqual(C.close([rows[0], rows[2]], known())["problems"][1], "63 of 344 cells follow")

    def test_the_directories(self):
        self.drive(max_new=1)
        shutil.copytree(self.root / "run00", self.root / "run02")
        self.assertEqual(self.assess()["why"], ["the run directories are not run00, run01, ... without a gap: ['run00', 'run02']"])
        (self.root / "run02").rename(self.root / "aside")
        a = self.assess()
        self.assertEqual((a["state"], a["set_aside"], a["next_run"]), ("go on", ["aside"], 1))
        (self.root / "run01").write_text("")
        self.assertEqual(self.assess()["why"], ["what has the name of a run and is not a directory: ['run01']"])
        (self.root / "run01").unlink()
        for k in range(1, 15):
            (self.root / f"run{k:02d}").mkdir()
        self.assertEqual(self.assess()["why"], ["15 run directories for 14 runs"])

    def test_the_run_script_s_own_refusal_and_the_command(self):
        self.assertEqual(C.refusal(0, self.root / "run00"), "")
        (self.root / "run00").mkdir(parents=True)
        self.assertEqual(C.refusal(0, self.root / "run00"), "the run script refuses the run (REFUSED: --out must name a directory that does not exist yet)")
        empty = self.root.parent / "nothing"
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_4_chain.py"), "--dir", str(empty)], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stdout.splitlines()[-1], empty.exists()), (0, "0 run(s) stored of 14; the chain: go on", False), "it touches nothing")
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_4_chain.py"), "--dir", str(self.root)], capture_output=True, text=True)
        self.assertEqual((done.returncode, "HALTED — if the run wrote" in done.stdout), (1, True))


if __name__ == "__main__":
    unittest.main()
