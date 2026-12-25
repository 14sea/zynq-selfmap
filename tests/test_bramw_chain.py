"""The chains of BRAM.12 to BRAM.14 — docs/bram_plan.md, sections 39 to 41: their runs on the pretend board, over the made-up
device (tests/bramw_made_up.py), which has sixteen memories: two runs of the sample, where the board's has fifteen."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramw_chain as C  # noqa: E402
import bramw_judge as J  # noqa: E402
import bramw_made_up as M  # noqa: E402
import bramw_states as st  # noqa: E402
import s1a_run  # noqa: E402
import scratch_dirs  # noqa: E402
from bramw_made_up import clean, good_run, known, plan, run_board  # noqa: E402

FREE = lambda path: ""                                    # noqa: E731 — the directories here are in no repository: said to be committed, unless a test asks
RUNS = {step: st.runs_of(step, M.design()) for step in st.STEPS}


def built(step: int) -> list[dict]:
    return [M.the_set(step, k) for k in range(RUNS[step])]


class ThroughTheRunScript(unittest.TestCase):
    def test_a_run_is_made_judged_and_stored_whole(self):
        for step, index in ((12, 0), (13, 2), (14, 1)):
            out = good_run(step, index)
            rec = json.loads((out / "run.json").read_text())
            self.assertEqual((rec["stage"], rec["verdict"], rec["cor1"]["word"]), (st.set_name(step, index), "PASS", f"{M.COR1:08x}"))
            stored, direct = json.loads((out / "verdict.json").read_text()), json.loads(json.dumps(clean(step, index)[1]))
            for part in ("verdict", "problems", "run", "table", "writes", "bit_5", "frames", "pl", "records"):      # the header echoes the set's words, which are the build's
                self.assertEqual(stored[part], direct[part], f"{part}: what the judge says of the same run made without the script")
            self.assertEqual(sorted(p.name for p in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json", "wblk.bin"])

    def test_a_run_that_stops_is_stored_and_failed(self):
        rec, _, out = run_board(14, 0, fault="wdeaf@3")
        self.assertEqual((rec["verdict"], rec["went"]), ("FAIL", True))
        self.assertEqual(json.loads((out / "verdict.json").read_text())["header"]["status"], "0xa0a")


class TheChain(unittest.TestCase):
    def setUp(self) -> None:
        M.the_set(12, 0)
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchainbramw_")) / "chain"
        self.calls: list[int] = []

    def runner(self, step: int, faults: dict | None = None, **more):
        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            if k in (faults or {}) or more:
                run_board(step, k, out=out, fault=(faults or {}).get(k, ""), **more)
            else:
                shutil.copytree(good_run(step, k), out)
        return run

    def drive(self, step: int, **kw) -> dict:
        kw.setdefault("committed", FREE)
        return C.drive(step, kw.pop("root", self.root), kw.pop("built", built(step)), kw.pop("known", known(step)), kw.pop("runner", self.runner(step)), **kw)

    def stored(self, step: int, n: int, root: Path | None = None) -> Path:
        """Runs 0 to n - 1 as the chain leaves them: the sets and the image kept, the runs in their directories."""
        root = self.root if root is None else root
        root.mkdir(parents=True)
        (root / C.KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
        for k, base in enumerate(built(step)):
            (root / C.kept_name(step, k)).write_text(json.dumps(base, indent=1) + "\n")
        for k in range(n):
            shutil.copytree(good_run(step, k), root / f"run{k:02d}")
        return root

    def assess(self, step: int, kn: dict | None = None) -> dict:
        return C.assess(step, self.root, built(step), known(step) if kn is None else kn)

    def test_run_0_alone_then_the_others(self):
        said: list[str] = []
        a = self.drive(13, committed=lambda path: "run00 is not committed whole", say=said.append)
        self.assertEqual((a["state"], self.calls, a.get("blocked"), a["held"]), ("go on", [0], None, "no further run before run 0 is committed as it stands: run00 is not committed whole"))
        self.assertEqual(said, ["run00: 6 write(s), 3 of 3 lines hold, bit 5 as said — go on"])
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["held"], a["held"])
        self.assertEqual((self.root / C.KEPT_IMAGE).read_bytes(), s1a_run.IMAGE.read_bytes())
        self.assertEqual([json.loads((self.root / f"expected_bram_13_{k}.json").read_text()) for k in range(3)], built(13))
        asked: list[str] = []
        a = self.drive(13, committed=lambda path: asked.append(path.name) or "", max_new=1)
        self.assertEqual((a["state"], self.calls, a["next_run"], asked, (self.root / C.PRODUCT[13]).exists()), ("go on", [0, 1], 2, ["run00"], False))

    def test_the_three_chains_and_what_they_leave(self):
        base = self.root
        for step in st.STEPS:
            self.root, self.calls, said = base / str(step), [], []
            n = RUNS[step]
            self.stored(step, n - 1)
            a = self.drive(step, say=said.append)
            self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [n - 1], ["go on"] * (n - 1) + ["complete"]))
            cells = [c for k in range(n) for c in plan(step, k)["cells"]]
            t = json.loads((self.root / C.PRODUCT[step]).read_text())
            self.assertEqual((t["schema"], t["schema_version"], t["label"], t["design"], t["content"], t["what"], t["not_said"]),
                             ({12: "bram_12_sent_back", 13: "bram_13_cells", 14: "bram_14_write_table"}[step], 1, "half-open", "bram_b", st.CONTENT[step], C.WHAT[step], C.NOT_SAID))
            self.assertEqual(t["runs"], [{"dir": f"run{k:02d}", "set": st.set_name(step, k), "written": json.loads(json.dumps(clean(step, k)[1]["run"]["written"])),
                                          "result_sha256": hashlib.sha256((self.root / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest()} for k in range(n)])
            self.assertEqual(t["entries"], [dict(row, run=f"run{k:02d}") for k in range(n) for row in json.loads(json.dumps(clean(step, k)[1]["table"]))])
            self.assertNotIn('"_table"', (self.root / "chain.json").read_text())
            if step == 12:
                self.assertEqual((a["closing"], t["counts"]), ({"frames": 5, "in_a_table": 5, "as_they_were": 5, "problems": []}, {"frames": 5, "in_a_table": 5, "as_they_were": 5}))
                self.assertEqual(said[-1], "run01: 4 write(s), 4 of 4 lines hold, bit 5 as said — complete")
            else:
                counts = {"cells": len(cells), "in_a_table": len(cells), "follow": len(cells), "memories": len({c["name"] for c in cells}),
                          "parity_cells": sum(c["parity"] for c in cells), "cells_that_hold_one": sum(c["loaded"] for c in cells)}
                if step == 13:
                    counts["the_second_frame_of_a_stream"] = "not written"
                    self.assertEqual(said[-1], "run02: 4 write(s), 1 of 1 lines hold, bit 5 as said, the second frame of a stream: not written — complete")
                self.assertEqual((a["closing"], t["counts"], len(cells), counts["memories"]), (dict(counts, problems=[]), counts, {13: 7, 14: 64}[step], {13: 7, 14: 16}[step]))
            self.assertEqual(C.stands(step, self.root, a, known(step), FREE), "")
            self.assertEqual(C.stands(step, self.root, a, known(step), lambda path: f"{path.name} is not committed"), f"{step} is not committed")
        # a complete chain makes no run; and a product of an earlier look is taken away when the runs no longer give it
        self.calls, said = [], []
        self.assertEqual((self.drive(14)["state"], self.calls), ("complete", []))
        (self.root / "run00" / "verdict.json").write_text("{}\n")
        a = self.drive(14, say=said.append)
        self.assertEqual((a["state"], (self.root / C.PRODUCT[14]).exists(), self.calls), ("halted", False, []))
        self.assertIn("write_table.json taken away: the chain is not complete as it is stored now", said)
        self.assertEqual(a["why"], ["run00: the verdict stored beside the result is not what the judge says of the stored result", "run00: the run directories after it were not looked at: ['run01']"])

    def test_a_run_that_does_not_pass_halts_it(self):
        a = self.drive(14, runner=self.runner(14, {1: "wdeaf@9"}))
        self.assertEqual((a["state"], self.calls, a["runs"][1]["decision"], a["runs"][1]["lines_that_hold"], a["runs"][1]["lines"]), ("halted", [0, 1], "halt", 4, 32))
        self.assertTrue(any("run01: the run script's verdict is FAIL" in w for w in a["why"]) and any("run01: the judge says FAIL" in w for w in a["why"]))
        self.assertIn("the board is switched off and on by hand", a["after_a_halt"])
        self.assertEqual((self.drive(14)["state"], self.calls), ("halted", [0, 1]), "nothing is run again")

    def test_a_cell_that_does_not_follow_and_a_frame_that_is_not_as_it_was(self):
        a = self.drive(13, runner=self.runner(13, {0: "wignored@1"}))
        self.assertEqual((a["state"], a["runs"][0]["lines_that_hold"], a["runs"][0]["judge"]), ("halted", 0, "FAIL"))
        self.root = self.root.parent / "other"
        a = self.drive(12, runner=self.runner(12, {1: "wother@2"}))
        self.assertEqual((a["state"], self.calls[-2:], a["runs"][1]["lines_that_hold"], a["runs"][1]["lines"]), ("halted", [0, 1], 0, 4))

    def test_the_other_answer_of_the_second_frame(self):
        self.stored(13, 2)
        a = self.drive(13, runner=self.runner(13, {2: "wpad@1,wpad@2"}))
        self.assertEqual((a["state"], a["closing"]["the_second_frame_of_a_stream"], a["runs"][2]["the_second_frame_of_a_stream"]), ("complete", "written", "written"))
        self.assertEqual(json.loads((self.root / "cells.json").read_text())["entries"][-1]["the_second_frame_of_a_stream"], "written")

    def test_passing_runs_that_halt_it(self):
        a = self.drive(14, runner=self.runner(14, {0: "wbit5@5"}))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"], len(a["why"])), ("halted", [0], "PASS", 1))
        self.assertIn("run00: A PASSING RUN, and bit 5 of the status is not as it was said beforehand: shown after record(s) [", a["why"][0])
        self.root = self.root.parent / "other"
        with mock.patch.object(C.status_seen, "seen", lambda v: {"bits": [{"bit": 5}, {"bit": 11}]}):
            a = self.drive(14)
        self.assertEqual((a["state"], a["runs"][0]["status_bits_other_than_bit_5"], len(a["why"])), ("halted", [11], 1))
        self.assertIn("A PASSING RUN, and bit(s) [11] of the status showed in it", a["why"][0])
        self.root = self.root.parent / "a third"
        a = self.drive(13, runner=lambda k, out: run_board(13, k, out=out, env={"SM_CREG": f"cor0:{0x02003FE5 + (k == 1):x}"}))
        self.assertEqual((a["state"], len(a["runs"]), [r["judge"] for r in a["runs"]]), ("halted", 2, ["PASS", "PASS"]))
        self.assertEqual(a["why"], ["run01: A PASSING RUN, and COR0 reads 0x02003fe6; in run 0 it read 0x02003fe5 — going on is the owner's to say"])
        self.root = self.root.parent / "a fourth"
        a = self.drive(13, runner=lambda k, out: run_board(13, k, out=out, env={"SM_CREG": f"stat:{0x401079FC + (k == 1):x},cor0:{0x02003FE5 + (k == 1):x}"}))
        self.assertEqual([w.split(";")[0] for w in a["why"]], ["run01: A PASSING RUN, and STAT reads 0x401079fd", "run01: A PASSING RUN, and COR0 reads 0x02003fe6"], "both, where both read otherwise")
        self.root = self.root.parent / "another die"                                  # the table and the frames a write goes by are one die's
        a = self.drive(13, runner=lambda k, out: run_board(13, k, out=out, env={"SM_DNA": "123456789abcde"} if k == 1 else None))
        self.assertEqual((a["state"], len(a["runs"]), [r["judge"] for r in a["runs"]], a["runs"][0]["die"]), ("halted", 2, ["PASS", "PASS"], M.DIE))
        self.assertEqual(a["why"], [f"run01: A PASSING RUN, and the die's number reads 0x0123456789abcde; the stored runs of the read side, whose table and frames this step goes by, "
                                    f"name {M.DIE} — going on is the owner's to say"])
        self.root = self.root.parent / "a die that is not the read side's"
        a = self.drive(12, known=known(12, as_stored=dict(M.base("w0"), die="0x0123456789abcde")))
        self.assertEqual((a["state"], len(a["runs"]), a["why"][0].split(";")[0]), ("halted", 1, f"run00: A PASSING RUN, and the die's number reads {M.DIE}"))
        self.root = self.root.parent / "a fifth"
        partial = dict(M.check_map())
        partial["columns"] = [None if place == 32 * 4 + 17 else c for place, c in enumerate(partial["columns"])]
        kn = known(12, check_word=partial)
        a = self.drive(12, known=kn, runner=lambda k, out: self.calls.append(k) or shutil.copytree(good_run(12, k), out) and None)
        self.assertEqual((a["state"], a["runs"][0]["judge"], a["runs"][0]["bit_5"]["nothing_said_of"]), ("halted", "PASS", 27))
        self.assertIn("run00: A PASSING RUN, and nothing could be said of bit 5 after 27 of its records: the map of the check bits has no word for a place of a frame read — "
                      "going on is the owner's to say", a["why"])

    def test_what_keeps_a_run_from_being_started(self):
        a = self.drive(12, refuses=lambda k, out: f"the run script refuses the run (REFUSED: no run {k})")
        self.assertEqual((self.calls, a["blocked"], a["held"]), ([], True, "nothing was sent: the run script refuses the run (REFUSED: no run 0)"))
        self.assertFalse((self.root / C.KEPT_IMAGE).exists(), "and nothing is kept for runs that were not made")
        a = self.drive(13, before_stands="BRAM.12 is go on, not complete, when its stored runs are taken again")
        self.assertEqual((self.calls, a.get("blocked"), a["held"]), ([], None, "no run of BRAM.13: BRAM.12 is go on, not complete, when its stored runs are taken again"))

        def cannot(k, out):
            raise RuntimeError("before run00: no fresh prompt; nothing was run")
        a = self.drive(12, runner=cannot)
        self.assertEqual((a["state"], a["blocked"], a["held"], (self.root / "run00").exists()), ("go on", True, "before run00: no fresh prompt; nothing was run", False))
        begun: list[int] = []

        def leaves_nothing(k, out):
            self.assertEqual(begun, [], "a run that left nothing is not made again")      # said here, or a chain that makes it again goes on for ever
            begun.append(k)
        a = self.drive(12, runner=leaves_nothing)
        self.assertEqual((a["state"], a["why"], begun), ("halted", ["run00: there is no run record"], [0]))

    def test_an_image_of_the_build_that_is_not_the_set_s(self):
        other = [dict(s, image_sha256="0" * 64) for s in built(12)]
        a = self.drive(12, built=other)
        self.assertEqual((a["state"], a["why"], self.calls), ("halted", ["the image of the build is not the image the set declares"], []))
        self.root = self.root.parent / "other"
        self.drive(12, max_new=1)
        other_image = self.root.parent / "prober.bin"       # the build's image is another now: the runs stand, and none is added with it
        other_image.write_bytes(s1a_run.IMAGE.read_bytes() + b"x")
        with mock.patch.object(s1a_run, "IMAGE", other_image):
            a = self.drive(12)
        self.assertEqual((a["state"], a["blocked"], a["held"], self.calls), ("go on", True, "nothing was sent: the image of the build, which the run script would load, is not the image the set declares", [0]))
        (self.root / C.KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes() + b"x")
        self.assertEqual(self.assess(12)["why"], ["the image kept with the runs is not the image the set declares"])

    def test_the_image_and_the_sets_kept_with_the_runs(self):
        self.drive(13, max_new=1)
        records = built(13)[1]["records"]
        for name, change, said in ((C.KEPT_IMAGE, lambda b: b + b"x", "the image kept with the runs is not the image the set declares"),
                                   ("expected_bram_13_1.json", lambda b: b.replace(b'"records": %d' % records, b'"records": %d' % (records + 1)),
                                    "the set kept with the runs (expected_bram_13_1.json) is not the set the build writes now, in more than which image it is"),
                                   ("expected_bram_13_2.json", lambda b: b"{", "the set kept with the runs (expected_bram_13_2.json) is not the set the build writes now, in more than which image it is"),
                                   ("expected_bram_13_2.json", lambda b: b.replace(built(13)[0]["image_sha256"].encode(), b"0" * 64), "the sets kept with the runs do not name one image")):
            kept = (self.root / name).read_bytes()
            self.assertNotEqual(change(kept), kept, name)
            (self.root / name).write_bytes(change(kept))
            a = self.assess(13)
            (self.root / name).write_bytes(kept)
            self.assertEqual((a["state"], a["why"]), ("halted", [said]))
        other = [dict(s, image_sha256="0" * 64, image_bytes=13, image_crc32="00000000") for s in built(13)]
        a = C.assess(13, self.root, other, known(13))
        self.assertEqual((a["state"], a["made_with"]["image_from"]), ("go on", "kept with the runs"), "the runs are held to the sets kept with them, also when the build's image is another")
        (self.root / "expected_bram_13_2.json").unlink()
        self.assertEqual(self.assess(13)["why"], ["2 of the 3 sets are kept with the runs, not all"])
        for k in (0, 1):
            (self.root / f"expected_bram_13_{k}.json").unlink()
        self.assertEqual(self.assess(13)["why"], ["runs are stored and the sets they were made with are not kept beside them"])

    def test_what_a_stored_run_must_show(self):
        self.drive(13, max_new=1)
        d = self.root / "run00"
        rec = json.loads((d / "run.json").read_text())
        kept = {p.name: p.read_bytes() for p in d.iterdir()}

        def with_(name: str, data: bytes) -> list[str]:
            (d / name).write_bytes(data)
            a = self.assess(13)
            (d / name).write_bytes(kept[name])
            self.assertEqual(a["state"], "halted", name)
            return a["why"]
        self.assertIn("run00: the write block kept beside the run is not the block planned for it", with_("wblk.bin", kept["wblk.bin"][:-1] + b"\x01"))
        self.assertIn("run00: the stored result is not the one whose checksum the board gave", with_("result.bin", kept["result.bin"][:-1] + b"\x01"))
        self.assertIn("run00: the stored result is not the one whose checksum the board gave", with_("result.bin", kept["result.bin"] + b"\x00"))
        self.assertEqual(with_("run.json", b"[]"), ["run00: the run record is not a record"])
        self.assertEqual(with_("run.json", b"{"), ["run00: there is no run record"])
        self.assertEqual(with_("verdict.json", b"{"), ["run00: the verdict stored beside the result is not what the judge says of the stored result"])
        for change, said in ((dict(stage="bram_13_1"), "run00: the run record is of stage bram_13_1, not bram_13_0"),
                             (dict(cor1=None), f"run00: the run record says the run was given None for COR1; the set in force has {M.COR1:08x}"),
                             (dict(card_verified=False), "run00: the card copy was not verified"),
                             (dict(stop="the console failed"), "run00: the run script stopped: the console failed"),
                             (dict(went=False), "run00: the prober was not started"),
                             (dict(verdict="FAIL", problems=["x"]), "run00: the run script's verdict is FAIL: ['x']"),
                             (dict(restart={"step": 3}), "run00: a reply showed an exception or a restart: {'step': 3}")):
            self.assertIn(said, with_("run.json", json.dumps(dict(rec, **change)).encode()), change)
        (d / "result.bin").unlink()
        self.assertIn("run00: there is no stored result", self.assess(13)["why"])
        (d / "result.bin").write_bytes(kept["result.bin"])
        a = self.assess(13)
        self.assertEqual((a["state"], a["runs"][0]["result_sha256"], a["runs"][0]["set"], a["runs"][0]["written"]),
                         ("go on", hashlib.sha256(kept["result.bin"]).hexdigest(), "bram_13_0",
                          [{"address": f"{w['address']:#010x}", "address_after": f"{w['next']:#010x}"} for w in plan(13, 0)["write"]]))
        self.assertEqual((a["runs"][0]["bit_5"]["as_said"], a["runs"][0]["bit_5"]["said_after"] == a["runs"][0]["bit_5"]["shown_after"] > 0, a["runs"][0]["registers"]["COR1"]),
                         (True, True, f"{M.COR1:#010x}"))

    def test_the_chain_reads_the_verdict_itself(self):
        self.stored(14, 2)
        real = J.judge_run
        for change, said in ((lambda v: v["table"][5].update(follows=False), "run01: 31 of the 32 lines of the run's table hold"), (lambda v: v.update(table=[]), "run01: 0 of the 0 lines of the run's table hold"),
                             (lambda v: v["run"].update(run=0), "run01: the result is of run 0 of BRAM.14: not the run the chain plans here"),
                             (lambda v: v["run"].update(step="BRAM.13"), "run01: the result is of run 1 of BRAM.13: not the run the chain plans here"),
                             (lambda v: v["bit_5"].update(nothing_said_of_records=[7, 9]),
                              "run01: A PASSING RUN, and nothing could be said of bit 5 after 2 of its records: the map of the check bits has no word for a place of a frame read — "
                              "going on is the owner's to say")):
            def other(words, known_, planned_, step, k, change=change):
                v = real(words, known_, planned_, step, k)
                if k == 1:
                    change(v)
                return v
            with mock.patch.object(J, "judge_run", other):
                a = self.assess(14)
            self.assertEqual((a["state"], a["runs"][1]["judge"]), ("halted", "PASS"), said)
            self.assertIn(said, a["why"])

        def broken(*_):
            raise IndexError("no such word")
        with mock.patch.object(J, "judge_run", broken):
            self.assertEqual(self.assess(14)["why"][0], "run00: the judge could not judge the stored result: IndexError: no such word")
        self.root = self.root.parent / "twelve"
        self.stored(12, 2)

        def not_as_it_was(words, known_, planned_, step, k):
            v = real(words, known_, planned_, step, k)
            v["table"][0]["as_it_was"] = False
            return v
        with mock.patch.object(J, "judge_run", not_as_it_was):
            self.assertIn("run00: 0 of the 1 lines of the run's table hold", self.assess(12)["why"])

    def test_the_tables_together(self):
        def rows(step: int) -> list[dict]:
            return [{"_table": [dict(row) for row in clean(step, k)[1]["table"]], "the_second_frame_of_a_stream": clean(step, k)[1]["run"].get("the_second_frame_of_a_stream")}
                    for k in range(RUNS[step])]
        for step in st.STEPS:
            self.assertEqual(C.close(step, rows(step), known(step))["problems"], [], step)
        r = rows(14)
        r[1]["_table"][0]["address"] = r[1]["_table"][1]["address"]
        self.assertEqual(C.close(14, r, known(14))["problems"], ["the tables of the runs together are not the lines of the rule, each once and at its place"])
        r[0]["_table"][0]["follows"] = False
        self.assertEqual(C.close(14, r[:1], known(14))["problems"], ["the tables of the runs together are not the lines of the rule, each once and at its place", "31 of 64 lines hold"])
        for change, at in ((lambda row: row.update(holds=1 - row["holds"]), 0), (lambda row: row.update(index=row["index"] ^ 1), 3), (lambda row: row.update(name="RAMB18_X9Y9"), 5),
                           (lambda row: row.update(bit_of_word=(row["bit_of_word"] + 1) % 18), 31)):
            r = rows(14)
            change(r[0]["_table"][at])
            self.assertEqual(C.close(14, r, known(14))["problems"], ["the tables of the runs together are not the lines of the rule, each once and at its place"])
        r = rows(13)
        r[st.SECOND]["the_second_frame_of_a_stream"] = None
        self.assertEqual(C.close(13, r, known(13))["problems"], ["the run on the second frame gave no answer"])
        self.assertEqual(C.close(13, rows(13)[:2], known(13))["problems"],
                         ["the run on the second frame gave no answer", "the tables of the runs together are not the lines of the rule, each once and at its place", "6 of 7 lines hold"])
        r = rows(12)
        r[1]["_table"][2]["frame"] = r[1]["_table"][1]["frame"]
        r[1]["_table"][3]["as_it_was"] = False
        self.assertEqual(C.close(12, r, known(12)), {"frames": 5, "in_a_table": 5, "as_they_were": 4,
                                                     "problems": ["the tables of the runs together are not the lines of the rule, each once and at its place", "4 of 5 lines hold"]})
        self.root = self.stored(12, 2)
        with mock.patch.object(C, "close", lambda step, runs, kn: {"frames": 5, "problems": ["the tables do not close"]}):
            a = self.assess(12)
        self.assertEqual((a["state"], a["why"], [x["decision"] for x in a["runs"]]), ("halted", ["the tables do not close"], ["go on", "complete"]))
        self.assertEqual(st.runs_of(14, json.loads(st.DESIGN.read_text())), st.RUNS[14], "and on the board's design the sample has the runs the run script has sets for")
        self.assertEqual((RUNS, st.runs_of(14, {"ram": {"halves": [0] * 17}})), ({12: 2, 13: 3, 14: 2}, 3))

    def test_the_directories(self):
        self.drive(13, max_new=1)
        shutil.copytree(self.root / "run00", self.root / "run02")
        self.assertEqual(self.assess(13)["why"], ["the run directories are not run00, run01, ... without a gap: ['run00', 'run02']"])
        (self.root / "run02").rename(self.root / "aside")
        a = self.assess(13)
        self.assertEqual((a["state"], a["set_aside"], a["next_run"], a["step"], a["runs_planned"]), ("go on", ["aside"], 1, "bram_13", 3))
        (self.root / "run01").write_text("")
        self.assertEqual(self.assess(13)["why"], ["what has the name of a run and is not a directory: ['run01']"])
        (self.root / "run01").unlink()
        for k in range(1, 4):
            (self.root / f"run{k:02d}").mkdir()
        self.assertEqual(self.assess(13)["why"], ["4 run directories for 3 runs"])
        self.assertEqual(C.assess(13, self.root.parent / "nothing", built(13), known(13)), {"step": "bram_13", "runs_planned": 3, "runs": [], "set_aside": [], "made_with": mock.ANY,
                                                                                           "state": "go on", "next_run": 0})

    # ------------------------------------------------------------------------------------------ what stands between the steps
    def test_what_a_step_must_be_for_the_next_to_be_run(self):
        self.stored(12, 1)
        a = self.assess(12)
        self.assertEqual(C.stands(12, self.root, a, known(12), FREE), "BRAM.12 is go on, not complete, when its stored runs are taken again")
        a = self.drive(12)
        self.assertEqual((a["state"], C.stands(12, self.root, a, known(12), FREE)), ("complete", ""))
        kept = (self.root / "sent_back.json").read_text()
        (self.root / "sent_back.json").write_text(kept.replace('"as_it_was": true', '"as_it_was": false', 1))
        self.assertEqual(C.stands(12, self.root, a, known(12), FREE), "sent_back.json of BRAM.12 is not what its stored runs give when they are taken again")
        (self.root / "sent_back.json").write_text("{")
        self.assertEqual(C.stands(12, self.root, a, known(12), FREE), "sent_back.json of BRAM.12 is not there as a file that can be read")
        (self.root / "sent_back.json").unlink()
        self.assertEqual(C.stands(12, self.root, a, known(12), FREE), "sent_back.json of BRAM.12 is not there as a file that can be read")
        (self.root / "sent_back.json").write_text(kept)
        (self.root / "run01" / "run.json").write_text("{}")
        self.assertEqual(C.stands(12, self.root, self.assess(12), known(12), FREE), "BRAM.12 is halted, not complete, when its stored runs are taken again: run01: the run record is of stage None, not bram_12_1")

    def test_the_steps_before_a_step(self):
        at = self.root
        dirs = {step: at / str(step) for step in st.STEPS}
        asked: list[str] = []
        free = lambda path: asked.append(path.name) or ""                                             # noqa: E731
        with mock.patch.object(s1a_run, "known_for", lambda stage: known(st.SETS[stage][0])), mock.patch.object(C, "built_sets", built):
            self.assertEqual((C.up_to(12, dirs, free), asked), ("", []), "the first step waits for none")
            self.assertEqual(C.up_to(13, dirs, free), "BRAM.12 is go on, not complete, when its stored runs are taken again")
            self.root = dirs[12]
            self.stored(12, 2)
            self.drive(12)
            self.assertEqual((C.up_to(13, dirs, free), asked), ("", ["12"]))
            self.assertEqual(C.up_to(13, dirs, lambda path: f"{path.name} has a file that is not in the commit"), "12 has a file that is not in the commit")
            self.assertEqual(C.up_to(14, dirs, free), "BRAM.13 is go on, not complete, when its stored runs are taken again")
            self.root = dirs[13]
            self.stored(13, 3)
            self.drive(13)
            asked.clear()
            self.assertEqual((C.up_to(14, dirs, free), asked), ("", ["12", "13"]))
            (dirs[12] / "sent_back.json").unlink()
            self.assertEqual(C.up_to(14, dirs, free), "sent_back.json of BRAM.12 is not there as a file that can be read")

    def test_the_read_side_a_run_is_made_over(self):
        self.assertEqual({step: [s1a_run.named(p) for p in C.READ_SIDE[step]] for step in st.STEPS},
                         {12: ["evidence/bram_7_17A6/table.json", "evidence/bram_7_17A6/table.bin", "evidence/bram_6_17A6"],
                          13: ["evidence/bram_7_17A6/table.json", "evidence/bram_7_17A6/table.bin", "evidence/bram_6_17A6"],
                          14: ["evidence/bram_7_17A6/table.json", "evidence/bram_7_17A6/table.bin", "evidence/bram_8_17A6"]})
        asked: list[Path] = []
        self.assertEqual((C.read_side_stands(14, lambda path: asked.append(path) or ""), asked), ("", list(C.READ_SIDE[14])))
        for n, path in enumerate(C.READ_SIDE[12]):
            self.assertEqual(C.read_side_stands(12, lambda p, path=path: "it has a file that is not in the commit" if p == path else ""),
                             f"the read side is not in git as it stands ({s1a_run.named(path)}): it has a file that is not in the commit", n)
        self.assertEqual((C.DIRS, C.ORDER), ({step: ROOT / "evidence" / f"bram_{step}_17A6" for step in (12, 13, 14)}, (12, 13, 14)))

    def test_what_is_said_beforehand_is_stored_and_committed(self):
        said = {"runs": [{"set": "bram_12_0"}]}
        at = self.root / "said" / "prediction.json"
        at.parent.mkdir(parents=True)
        asked: list[Path] = []
        stands = lambda **kw: C.prediction_stands(kw.pop("committed", lambda p: asked.append(p) or ""), at, kw.pop("now", lambda: said))      # noqa: E731
        self.assertEqual((stands(), asked), (f"what is said beforehand is not stored as a file that can be read ({at})", []))
        at.write_text("{")
        self.assertEqual(stands(), f"what is said beforehand is not stored as a file that can be read ({at})")
        at.write_text(json.dumps(said, indent=1) + "\n")
        self.assertEqual((stands(), asked), ("", [at]))
        self.assertEqual(stands(now=lambda: {"runs": [{"set": "bram_12_1"}]}), f"what is said beforehand ({at}) is not what host/bramw_predict.py gives now")
        self.assertEqual(stands(now=lambda: {"runs": ({"set": "bram_12_0"},)}), "", "held as it is written out")
        self.assertEqual(stands(committed=lambda p: "prediction.json is not in the last commit as it stands"),
                         f"what is said beforehand is not in git as it stands ({at}): prediction.json is not in the last commit as it stands")
        self.assertEqual((C.bramw_predict.STORED, C.prediction_stands.__defaults__[1:]), (ROOT / "evidence" / "bramw_prediction_2026-12-25" / "prediction.json",
                                                                                           (C.bramw_predict.STORED, C.bramw_predict.now)))

    # ------------------------------------------------------------------------------------------ the command
    def command(self, *args: str, **patched) -> tuple[int, list[str]]:
        def no_board(step, root):
            raise AssertionError("a board was asked for")
        out = io.StringIO()
        patched.setdefault("board_runner", no_board)
        patched.setdefault("prediction_stands", lambda committed: "")
        with contextlib.ExitStack() as stack:
            for name, value in patched.items():
                stack.enter_context(mock.patch.object(C, name, value) if name != "DIRS" else mock.patch.dict(C.DIRS, value))
            stack.enter_context(mock.patch.object(sys, "argv", ["bramw_chain.py", *args]))
            stack.enter_context(contextlib.redirect_stdout(out))
            rc = C.main()
        return rc, out.getvalue().strip().splitlines()

    def test_looking_asks_git_nothing_and_touches_nothing(self):
        def no_git(path):
            raise AssertionError("git was asked")
        empty = self.root.parent / "nothing"
        for step, n in ((12, 2), (13, 3), (14, 15)):
            rc, said = self.command(str(step), "--dir", str(empty), committed=no_git)
            self.assertEqual((rc, said[-1], empty.exists()), (0, f"0 run(s) stored of {n}; the chain: go on", False))
        self.stored(12, 1)                                # a run of the made-up device is not a run of the board
        rc, said = self.command("12", "--dir", str(self.root), committed=no_git)
        self.assertEqual((rc, said[-1], said[-2]), (1, "0 run(s) stored of 2; the chain: halted", f"HALTED — {C.AFTER_A_HALT}"), "its sets are not the build's")
        self.assertFalse((self.root / "chain.json").exists())
        rc, said = self.command("12", DIRS={12: empty})
        self.assertEqual((rc, said[-1]), (0, "0 run(s) stored of 2; the chain: go on"), "without --dir, the step's own directory")

    def test_going_on_asks_git_and_the_steps_before(self):
        empty = {step: self.root / str(step) for step in st.STEPS}
        rc, said = self.command("12", "--go", committed=lambda p: "it has a file that is not in the commit" if p == C.READ_SIDE[12][2] else "", DIRS=empty)
        self.assertEqual((rc, said), (1, ["HELD: no run of BRAM.12: the read side is not in git as it stands (evidence/bram_6_17A6): it has a file that is not in the commit"]))
        rc, said = self.command("12", "--go", committed=FREE, DIRS=empty, prediction_stands=lambda committed: "what is said beforehand (x) is not what host/bramw_predict.py gives now")
        self.assertEqual((rc, said), (1, ["HELD: no run of BRAM.12: what is said beforehand (x) is not what host/bramw_predict.py gives now"]))
        for step, before in ((13, 12), (14, 12)):
            rc, said = self.command(str(step), "--go", committed=FREE, DIRS=empty)
            self.assertEqual((rc, said), (1, [f"HELD: no run of BRAM.{step}: BRAM.{before} is go on, not complete, when its stored runs are taken again"]))
        self.assertFalse(self.root.exists(), "nothing is made where no run is")

        def cannot(step, root):
            def run(k, out):
                raise RuntimeError(f"before {out.name}: no fresh prompt; nothing was run")
            return run
        asked: list[tuple] = []
        rc, said = self.command("12", "--go", "--max-new", "1", committed=FREE, DIRS=empty, board_runner=cannot, refusal=lambda step, k, out: asked.append((step, k, out.name)) or "")
        self.assertEqual((rc, said[-2:], asked), (1, ["HELD: before run00: no fresh prompt; nothing was run", "0 run(s) stored of 2; the chain: go on"], [(12, 0, "run00")]))
        self.assertEqual(sorted(p.name for p in empty[12].iterdir()), ["chain.json", "expected_bram_12_0.json", "expected_bram_12_1.json", C.KEPT_IMAGE])
        def never(step, root):
            def run(k, out):
                raise AssertionError("a run was begun")
            return run
        rc, said = self.command("12", "--go", committed=FREE, DIRS=empty, board_runner=never, refusal=lambda step, k, out: "the run script refuses the run (REFUSED: no)")
        self.assertEqual((rc, said[-2]), (1, "HELD: nothing was sent: the run script refuses the run (REFUSED: no)"))

    def test_sets_that_cannot_be_had_are_a_refusal_and_no_traceback(self):
        for error in (FileNotFoundError("no expected_bram_13_0.json"), ValueError("the table is not the file its description names")):
            rc, said = self.command("13", built_sets=mock.Mock(side_effect=error))
            self.assertEqual((rc, said), (2, [f"REFUSED: the sets of the step cannot be had: {error}"]))
        with mock.patch.object(s1a_run, "with_cor1", mock.Mock(side_effect=ValueError("S4.0's verdict names no word for COR1"))):
            self.assertEqual(self.command("12"), (2, ["REFUSED: the sets of the step cannot be had: S4.0's verdict names no word for COR1"]))

    def test_the_run_script_s_own_refusal_and_its_arguments(self):
        self.assertEqual(C.arguments(14, 7, Path("x") / "run07"), ["--stage", "bram_14_07", "--out", "x/run07"])
        self.assertEqual(C.refusal(13, 0, self.root / "run00"), "")
        (self.root / "run00").mkdir(parents=True)
        self.assertEqual(C.refusal(13, 0, self.root / "run00"), "the run script refuses the run (REFUSED: --out must name a directory that does not exist yet)")
        self.assertEqual([len(C.built_sets(step)) for step in st.STEPS], [2, 3, 15])
        self.assertEqual(C.built_sets(14)[9], json.loads(s1a_run.STAGES["bram_14_09"]["expected"].read_text()))


if __name__ == "__main__":
    unittest.main()
