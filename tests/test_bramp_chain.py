"""The chains of BRAM.16, BRAM.17 and BRAM.14 made again — docs/bram_plan.md, sections 48 and 53: their runs on the pretend
board, over the made-up device of tests/bramp_made_up.py, which has sixteen memories: two runs of the sample, where the
board's has fifteen."""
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
import bramp_chain as C  # noqa: E402
import bramp_made_up as M  # noqa: E402
import bramp_states as st  # noqa: E402
import bramw_chain  # noqa: E402
import s1a_run  # noqa: E402
import scratch_dirs  # noqa: E402
from bramp_made_up import FOUND, K_ONE, clean, known, once, plan, run_board  # noqa: E402

FREE = lambda path: ""                                    # noqa: E731 — the directories here are in no repository: said to be committed, unless a test asks
RUNS = {16: 2, 17: 3, 14: 2}
OWN = {"low": K_ONE, "high": K_ONE + 3}
SEARCH = st.SEARCH


def built(step: int, places: dict | None = None) -> list[dict]:
    return [M.the_set(step, k, places) for k in range(RUNS[step])]


def good_run(step: int, index: int, model: str = "as found", places: dict | None = None) -> Path:
    def make():
        rec, _, out = run_board(step, index, model=model, places=places)
        assert (rec["verdict"], rec["problems"]) == ("PASS", []), rec["problems"]
        return out
    return once(("a stored run of the made-up bram_b with a gap", step, index, model, tuple(sorted((places or FOUND).items()))), make)


class TheChain(unittest.TestCase):
    def setUp(self) -> None:
        M.the_set(SEARCH, 0)
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchainbramp_")) / "chain"
        self.calls: list[int] = []
        self.registered = M.registered()
        self.registered.__enter__()
        self.addCleanup(self.registered.__exit__)

    def runner(self, step: int, faults: dict | None = None, model: str = "as found", places: dict | None = None, **more):
        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            if k in (faults or {}) or more:
                run_board(step, k, out=out, fault=(faults or {}).get(k, ""), model=model, places=places, **more)
            else:
                shutil.copytree(good_run(step, k, model, places), out)
        return run

    def drive(self, step: int, places: dict | None = None, **kw) -> dict:
        kw.setdefault("committed", FREE)
        return C.drive(step, kw.pop("root", self.root), kw.pop("built", built(step, places)), kw.pop("known", known(step, places)),
                       kw.pop("runner", self.runner(step, places=places)), **kw)

    def stored(self, step: int, n: int) -> Path:
        self.root.mkdir(parents=True)
        (self.root / C.KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
        for k, base in enumerate(built(step)):
            (self.root / C.kept_name(step, k)).write_text(json.dumps(base, indent=1) + "\n")
        for k in range(n):
            shutil.copytree(good_run(step, k), self.root / f"run{k:02d}")
        return self.root

    # ------------------------------------------------------------------------------------------ the search
    def test_the_search_and_what_it_leaves(self):
        said: list[str] = []
        a = self.drive(SEARCH, committed=lambda path: "run00 is not committed whole", say=said.append)
        self.assertEqual((a["state"], self.calls, a.get("blocked"), a["held"]), ("go on", [0], None, "no further run before run 0 is committed as it stands: run00 is not committed whole"))
        self.assertEqual(said, [f"run00: 33 write(s), 33 of 33 lines hold, bit 5 as said, the low side: a cell kept its write with bit(s) [{K_ONE}] of the gap — go on"])
        self.assertEqual((self.root / C.KEPT_IMAGE).read_bytes(), s1a_run.IMAGE.read_bytes())
        self.assertEqual([json.loads((self.root / f"expected_bram_16_{k}.json").read_text()) for k in range(2)], built(SEARCH))
        self.assertFalse((self.root / "places.json").exists())
        a = self.drive(SEARCH, say=said.append)
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [0, 1], ["go on", "complete"]))
        self.assertEqual(said[-1], f"run01: 33 write(s), 33 of 33 lines hold, bit 5 as said, the high side: a cell kept its write with bit(s) [{K_ONE}] of the gap — complete")
        t = json.loads((self.root / "places.json").read_text())
        self.assertEqual((t["schema"], t["schema_version"], t["label"], t["design"], t["content"], t["what"], t["not_said"]),
                         ("bram_16_places", 1, "half-open", "bram_b", "w0", C.WHAT[SEARCH], C.NOT_SAID_OF_THE_SEARCH))
        said_low = {"kept_with": [K_ONE], "the_last_write_kept": True, "the_cell_stands_turned_over_at_the_end": False}
        side = {"place": K_ONE, "kept_with": [K_ONE], "bits_of_the_gap": 32, "bits_of_the_gap_that_read_one": [K_ONE], "the_cell_stands_turned_over_at_the_end": False}
        self.assertEqual(t["sides"], {"low": dict(side, said_beforehand=said_low, as_said=True), "high": dict(side, said_beforehand=None, as_said=None)})
        self.assertEqual(a["closing"], {"problems": [], "sides": t["sides"]})
        runs, kn = a["runs"], known(SEARCH)                  # the runs together, where they are not one search of each side
        self.assertEqual(C.close(SEARCH, runs[:1], kn), {"problems": ["the runs gave an answer for ['low'], not for each side once"], "sides": {"low": a["closing"]["sides"]["low"]}})
        for other, said_of_it in (([runs[0], dict(runs[1], search=dict(runs[1]["search"], side="low"))], "run01: the run did not ask every bit of the gap of the high side"),
                                  ([dict(runs[0], search=dict(runs[0]["search"], writes_that_asked_a_bit=31)), runs[1]], "run00: the run did not ask every bit of the gap of the low side"),
                                  ([runs[0], dict(runs[1], search=dict(runs[1]["search"], bits_of_the_gap=0, writes_that_asked_a_bit=0))],
                                   "run01: the run did not ask every bit of the gap of the high side"),
                                  ([runs[0], dict(runs[1], search=None)], "run01: the run did not ask every bit of the gap of the high side")):
            self.assertEqual(C.close(SEARCH, other, kn)["problems"], [said_of_it])
        two = C.close(SEARCH, [runs[0], dict(runs[1], search=dict(runs[1]["search"], kept_with=[3, 9], place=3))], kn)
        self.assertEqual((two["problems"], two["sides"]["high"]["place"], two["sides"]["high"]["kept_with"], two["sides"]["low"]), ([], 3, [3, 9], a["closing"]["sides"]["low"]),
                         "the place is what the judge found, the lowest: not the last of the bits a write was kept with")
        with mock.patch.object(C, "close", lambda step, runs_, known_: {"problems": ["the runs together are no search"], "sides": {}}):
            halted = C.assess(SEARCH, self.root, built(SEARCH), kn)
        self.assertEqual((halted["state"], halted["why"], [r["decision"] for r in halted["runs"]]), ("halted", ["the runs together are no search"], ["go on", "complete"]))
        self.assertEqual(t["runs"], [{"dir": f"run{k:02d}", "set": f"bram_16_{k}", "written": json.loads(json.dumps(clean(SEARCH, k)[1]["run"]["written"])),
                                      "result_sha256": hashlib.sha256((self.root / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest()} for k in range(2)])
        self.assertEqual(t["entries"], [dict(row, run=f"run{k:02d}", side=st.SIDES[k]) for k in range(2) for row in json.loads(json.dumps(clean(SEARCH, k)[1]["table"]))])
        self.assertEqual(st.places_from(dict(t, schema=st.PLACES_SCHEMA)), FOUND, "its sides are in the form the lists of the steps after the search read")
        with self.assertRaisesRegex(ValueError, "not the product of the search made again \\(BRAM.18\\)"):
            st.places_from(t)                                # and the lists do not take it: they go by the search made again (host/bramr_chain.py)
        self.assertNotIn('"_table"', (self.root / "chain.json").read_text())
        self.assertEqual(C.stands(SEARCH, self.root, a, known(SEARCH), FREE), "")
        self.assertEqual(C.stands(SEARCH, self.root, a, known(SEARCH), lambda path: f"{path.name} is not committed"), "chain is not committed")
        # a complete chain makes no run; a product that is not what the runs give does not stand; one of an earlier look is taken away
        self.calls = []
        self.assertEqual((self.drive(SEARCH)["state"], self.calls), ("complete", []))
        (self.root / "places.json").write_text(json.dumps(dict(t, sides=dict(t["sides"], high=dict(t["sides"]["high"], place=K_ONE + 1)))))
        self.assertEqual(C.stands(SEARCH, self.root, a, known(SEARCH), FREE), "places.json of BRAM.16 is not what its stored runs give when they are taken again")
        (self.root / "places.json").unlink()
        self.assertEqual(C.stands(SEARCH, self.root, a, known(SEARCH), FREE), "places.json of BRAM.16 is not there as a file that can be read")
        self.drive(SEARCH)
        (self.root / "run01" / "verdict.json").write_text("{}\n")
        said = []
        a = self.drive(SEARCH, say=said.append)
        self.assertEqual((a["state"], (self.root / "places.json").exists(), self.calls), ("halted", False, []))
        self.assertIn("places.json taken away: the chain is not complete as it is stored now", said)
        self.assertEqual(a["why"], ["run01: the verdict stored beside the result is not what the judge says of the stored result"])
        self.assertEqual(C.stands(SEARCH, self.root, a, known(SEARCH), FREE), "BRAM.16 is halted, not complete, when its stored runs are taken again: " + a["why"][0])

    def test_a_memory_with_a_bit_of_its_own_and_one_with_none(self):
        a = self.drive(SEARCH, runner=self.runner(SEARCH, model="its own"))
        t = json.loads((self.root / "places.json").read_text())
        self.assertEqual((a["state"], t["sides"]["high"]["place"], t["sides"]["high"]["kept_with"], t["sides"]["high"]["the_cell_stands_turned_over_at_the_end"], st.places_from(dict(t, schema=st.PLACES_SCHEMA))),
                         ("complete", K_ONE + 3, [K_ONE + 3], True, OWN))
        self.root = self.root.parent / "two"
        a = self.drive(SEARCH, runner=self.runner(SEARCH, model="two"))
        t = json.loads((self.root / "places.json").read_text())
        self.assertEqual((a["state"], t["sides"]["high"]["place"], t["sides"]["high"]["kept_with"], t["sides"]["low"]["place"]), ("complete", None, [], K_ONE),
                         "nothing was said of the high side beforehand: no bit found is a result, and the step is complete")
        with self.assertRaisesRegex(ValueError, "on the high side keep its write: no list can be made for such a memory"):
            st.places_from(dict(t, schema=st.PLACES_SCHEMA))

    def test_passing_runs_of_the_search_that_halt_it(self):
        a = self.drive(SEARCH, runner=self.runner(SEARCH, model="none"))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"], len(a["why"])), ("halted", [0], "PASS", 1))
        self.assertIn(f"run00: A PASSING RUN, and the search did not find what was said beforehand: a cell kept its write with bit(s) {list(range(32))} of the gap; said was "
                      f"[{K_ONE}], and that the last write turns the cell back — going on is the owner's to say", a["why"])
        self.assertFalse((self.root / "places.json").exists())
        self.root = self.root.parent / "not fixed"
        a = self.drive(SEARCH, runner=self.runner(SEARCH, fixed=False))
        self.assertEqual((a["state"], a["runs"][0]["judge"], len(a["why"])), ("halted", "PASS", 1))
        self.assertIn(f"run00: A PASSING RUN, and bit(s) {[k for k in range(32) if k != K_ONE]} of the gap read other after a write than before it", a["why"][0])
        self.root = self.root.parent / "not taken"
        a = self.drive(SEARCH, runner=self.runner(SEARCH, {0: f"wignored@{K_ONE + 1}"}))
        self.assertEqual((a["state"], a["runs"][0]["judge"], a["runs"][0]["search"]["kept_with"]), ("halted", "PASS", []))
        self.assertIn("the search did not find what was said beforehand: a cell kept its write with bit(s) [] of the gap", a["why"][0])
        self.root = self.root.parent / "the high side, not fixed"
        self.stored(SEARCH, 1)
        a = self.drive(SEARCH, runner=self.runner(SEARCH, fixed=False))
        self.assertEqual((a["state"], self.calls[-1], [r["judge"] for r in a["runs"]]), ("halted", 1, ["PASS", "PASS"]))
        self.assertIn("run01: A PASSING RUN, and bit(s) ", a["why"][0])
        self.root = self.root.parent / "bit 5"
        a = self.drive(SEARCH, runner=self.runner(SEARCH, {0: "wbit5@5"}))
        self.assertEqual((a["state"], a["runs"][0]["judge"], a["why"]),
                         ("halted", "PASS", ["run00: A PASSING RUN, and bit 5 of the status is not as the map of the check bits says of the frames each record read — going on is the "
                                             "owner's to say"]))
        self.root = self.root.parent / "a bit of the status"
        with mock.patch.object(C.status_seen, "seen", lambda v: {"bits": [{"bit": 5}, {"bit": 11}]}):
            a = self.drive(SEARCH)
        self.assertEqual((a["state"], a["runs"][0]["status_bits_other_than_bit_5"]), ("halted", [11]))
        self.root = self.root.parent / "cor0"
        a = self.drive(SEARCH, runner=lambda k, out: run_board(SEARCH, k, out=out, env={"SM_CREG": f"cor0:{0x02003FE5 + (k == 1):x}"}))
        self.assertEqual(a["why"], ["run01: A PASSING RUN, and COR0 reads 0x02003fe6; in run 0 it read 0x02003fe5 — going on is the owner's to say"])
        self.root = self.root.parent / "another die"
        a = self.drive(SEARCH, known=known(SEARCH, as_stored=dict(M.base("w0"), die="0x0123456789abcde")))
        self.assertEqual((a["state"], len(a["runs"]), a["why"][0].split(";")[0]), ("halted", 1, f"run00: A PASSING RUN, and the die's number reads {M.W.DIE}"))
        self.root = self.root.parent / "nothing said of bit 5"
        partial = dict(M.W.check_map())
        partial["columns"] = [None if place == 32 * 4 + 17 else c for place, c in enumerate(partial["columns"])]
        a = self.drive(SEARCH, known=known(SEARCH, check_word=partial))
        self.assertEqual((a["state"], a["runs"][0]["judge"], a["runs"][0]["bit_5"]["nothing_said_of"] > 0), ("halted", "PASS", True))
        self.assertTrue(any("nothing could be said of bit 5 after" in w for w in a["why"]), a["why"])

    def test_a_run_that_does_not_pass_halts_it(self):
        a = self.drive(SEARCH, runner=self.runner(SEARCH, {0: f"wdeaf@{K_ONE + 1}"}))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["decision"], a["runs"][0]["lines_that_hold"], a["runs"][0]["lines"]), ("halted", [0], "halt", 6, 33),
                         "the frames have the cell turned over from that write on, and the design does not; the last write turns the frame's bit back")
        self.assertTrue(any("run00: the run script's verdict is FAIL" in w for w in a["why"]) and any("run00: the judge says FAIL" in w for w in a["why"]))
        self.assertIn("the board is switched off and on by hand", a["after_a_halt"])
        self.assertEqual((self.drive(SEARCH)["state"], self.calls), ("halted", [0]), "nothing is run again")
        self.root = self.root.parent / "stops"
        a = self.drive(SEARCH, runner=self.runner(SEARCH, {0: "wstat@3"}))
        self.assertEqual((a["state"], a["runs"][0]["lines"], a["runs"][0]["judge"]), ("halted", 3, "FAIL"))

    def test_the_record_must_show_the_l2_cache_off(self):
        self.stored(SEARCH, 1)
        at = self.root / "run00" / "run.json"
        rec = json.loads(at.read_text())
        self.assertEqual(C.l2_shown(rec), "")
        asked = [s for s in rec["steps"] if s.get("cmd") == C.L2_CMD]
        self.assertEqual((len(asked), C.L2_CMD, s1a_run.whole(C.L2_CMD, asked[0]["reply"])), (1, "md.l f8f02100 1", [0]))
        without = dict(rec, steps=[s for s in rec["steps"] if s.get("cmd") != C.L2_CMD])
        on = dict(rec, steps=[dict(s, reply=s["reply"].replace("f8f02100: 00000000", "f8f02100: 00000001")) if s.get("cmd") == C.L2_CMD else s for s in rec["steps"]])
        cut = dict(rec, steps=[dict(s, reply="md.l f8f02100 1\r\nZynq> ") if s.get("cmd") == C.L2_CMD else s for s in rec["steps"]])
        go = next(i for i, s in enumerate(rec["steps"]) if s.get("cmd") == f"go {s1a_run.IMG_ADDR:08x}")
        after = dict(rec, steps=[s for s in rec["steps"][:go + 1] if s.get("cmd") != C.L2_CMD] + asked + rec["steps"][go + 1:])
        for other, said in ((without, "the run record does not show the L2 cache's control word read whole before the start"), (cut, "does not show the L2 cache's control word read whole"),
                            (on, "the run record shows the L2 cache on before the start (its control word read 0x00000001)"), (after, "read whole before the start"),
                            (dict(rec, steps=None), "read whole before the start"), (dict(rec, steps=[None, {"cmd": 3}]), "read whole before the start")):
            self.assertIn(said, C.l2_shown(other))
        at.write_text(json.dumps(without))
        a = C.assess(SEARCH, self.root, built(SEARCH), known(SEARCH))
        self.assertEqual((a["state"], a["why"]), ("halted", ["run00: the run record does not show the L2 cache's control word read whole before the start"]))

    def test_the_pretend_board_with_the_cache_on(self):
        rec, u, out = run_board(SEARCH, 0, prepare=lambda board: board.mem.__setitem__(s1a_run.L2C_CTRL, 1))
        self.assertEqual((rec["verdict"], rec.get("went", False)), ("FAIL", False), "the run script does not start a run over a cache that is on")
        self.assertEqual(rec["problems"], ["'md.l f8f02100 1': bit 0 (the cache is on) clear (read 00000001)"])
        self.assertFalse(any(c.startswith("go ") or c.startswith("fpga ") for c in u.commands), "and nothing was loaded")

    def test_what_is_stored_and_is_not_the_chain_s(self):
        self.stored(SEARCH, 2)
        b = built(SEARCH)
        self.assertEqual(C.assess(SEARCH, self.root, b, known(SEARCH))["state"], "complete")
        (self.root / "run05").mkdir()
        self.assertIn("the run directories are not run00, run01, ... without a gap", C.assess(SEARCH, self.root, b, known(SEARCH))["why"][0])
        (self.root / "run05").rmdir()
        (self.root / "run02").mkdir()
        self.assertEqual(C.assess(SEARCH, self.root, b, known(SEARCH))["why"], ["3 run directories for 2 runs"])
        (self.root / "run02").rmdir()
        (self.root / "run02").write_text("x")
        self.assertEqual(C.assess(SEARCH, self.root, b, known(SEARCH))["why"], ["what has the name of a run and is not a directory: ['run02']"])
        (self.root / "run02").unlink()
        kept = self.root / C.kept_name(SEARCH, 1)
        was = kept.read_text()
        kept.write_text(json.dumps(dict(json.loads(was), records=1)))
        self.assertEqual(C.assess(SEARCH, self.root, b, known(SEARCH))["why"],
                         ["the set kept with the runs (expected_bram_16_1.json) is not the set the build writes now, in more than which image it is"])
        kept.write_text(json.dumps(dict(json.loads(was), image_sha256="0" * 64)))
        self.assertIn("the sets kept with the runs do not name one image", C.assess(SEARCH, self.root, b, known(SEARCH))["why"])
        kept.unlink()
        self.assertEqual(C.assess(SEARCH, self.root, b, known(SEARCH))["why"], ["1 of the 2 sets are kept with the runs, not all"])
        (self.root / C.kept_name(SEARCH, 0)).unlink()
        self.assertEqual(C.assess(SEARCH, self.root, b, known(SEARCH))["why"], ["runs are stored and the sets they were made with are not kept beside them"])
        self.assertEqual((C.kept_name(14, 3), C.kept_name(17, 2)), ("expected_bram_14p_03.json", "expected_bram_17_2.json"))
        self.root = self.root.parent / "swapped"
        self.stored(SEARCH, 0)
        shutil.copytree(good_run(SEARCH, 1), self.root / "run00")
        a = C.assess(SEARCH, self.root, b, known(SEARCH))
        self.assertEqual(a["state"], "halted")
        self.assertIn("run00: the run record is of stage bram_16_1, not bram_16_0", a["why"])
        self.root = self.root.parent / "one side twice"
        self.stored(SEARCH, 2)
        a = C.assess(SEARCH, self.root, b, known(SEARCH))
        a["runs"][1]["search"] = dict(a["runs"][1]["search"], side="low")
        self.assertEqual(C.close(SEARCH, a["runs"], known(SEARCH))["problems"], ["run01: the run did not ask every bit of the gap of the high side"])
        a["runs"][1]["search"] = dict(a["runs"][0]["search"], side="high", writes_that_asked_a_bit=31)
        self.assertEqual(C.close(SEARCH, a["runs"], known(SEARCH))["problems"], ["run01: the run did not ask every bit of the gap of the high side"])
        self.assertEqual(C.close(SEARCH, a["runs"][:1], known(SEARCH))["problems"], ["the runs gave an answer for ['low'], not for each side once"])

    def test_what_a_stored_run_must_show(self):
        self.stored(SEARCH, 1)
        d = self.root / "run00"
        rec = json.loads((d / "run.json").read_text())
        kept = {p.name: p.read_bytes() for p in d.iterdir() if p.is_file()}
        b, kn = built(SEARCH), known(SEARCH)

        def with_(name: str, data: bytes) -> list[str]:
            (d / name).write_bytes(data)
            a = C.assess(SEARCH, self.root, b, kn)
            (d / name).write_bytes(kept[name])
            self.assertEqual((a["state"], a["runs"][0]["decision"]), ("halted", "halt"), name)
            return a["why"]
        self.assertIn("run00: the stored result is not the one whose checksum the board gave", with_("result.bin", kept["result.bin"][:-1] + b"\x01"))
        self.assertIn("run00: the stored result is not the one whose checksum the board gave", with_("result.bin", kept["result.bin"] + b"\x00"))
        self.assertEqual(with_("run.json", b"[]"), ["run00: the run record is not a record"])
        self.assertEqual(with_("run.json", b"{"), ["run00: there is no run record"])
        self.assertEqual(with_("verdict.json", b"{"), ["run00: the verdict stored beside the result is not what the judge says of the stored result"])
        for change, said in ((dict(card_verified=False), "run00: the card copy was not verified"),
                             (dict(stop="the console failed"), "run00: the run script stopped: the console failed"),
                             (dict(went=False), "run00: the prober was not started"),
                             (dict(verdict="FAIL", problems=["x"]), "run00: the run script's verdict is FAIL: ['x']"),
                             (dict(restart={"step": 3}), "run00: a reply showed an exception or a restart: {'step': 3}")):
            self.assertEqual(with_("run.json", json.dumps(dict(rec, **change)).encode()), [said], change)
        self.assertEqual(with_("run.json", json.dumps(dict(rec, stage="bram_16_1")).encode()), ["run00: the run record is of stage bram_16_1, not bram_16_0"])
        self.assertIn("run00: the run record has no list of steps", with_("run.json", json.dumps(dict(rec, steps="none")).encode()))
        start = next(n for n, s_ in enumerate(rec["steps"]) if s_.get("cmd") == f"go {C.s1a_run.IMG_ADDR:08x}")
        self.assertIn("run00: the run record does not show one load of the declared design and, after it, one start of the prober",
                      with_("run.json", json.dumps(dict(rec, steps=rec["steps"][:start] + rec["steps"][start + 1:])).encode()))
        said = json.loads(kept["verdict.json"])             # what the chain itself asks of a passing run, with a judge that would let it by
        self.assertEqual((said["verdict"], said["run"]["step"], said["run"]["run"], len(said["table"])), ("PASS", "BRAM.16", 0, 33))

        def judged_as(v: dict) -> list[str]:
            (d / "verdict.json").write_text(json.dumps(v))
            with mock.patch.object(C.bramp_judge, "judge_run", lambda *a_, **kw: json.loads(json.dumps(v))):
                a = C.assess(SEARCH, self.root, b, kn)
            (d / "verdict.json").write_bytes(kept["verdict.json"])
            self.assertEqual((a["state"], a["runs"][0]["decision"]), ("halted", "halt"))
            return a["why"]
        self.assertEqual(judged_as(dict(said, run=dict(said["run"], run=1))), ["run00: the result is of run 1 of BRAM.16: not the run the chain plans here"])
        self.assertEqual(judged_as(dict(said, run=dict(said["run"], step="BRAM.17"))), ["run00: the result is of run 0 of BRAM.17: not the run the chain plans here"])
        self.assertEqual(judged_as(dict(said, table=[dict(row, the_design_agrees=n != 4 and row["the_design_agrees"]) for n, row in enumerate(said["table"])])),
                         ["run00: 32 of the 33 lines of the run's table hold"])
        self.assertEqual(judged_as(dict(said, table=[])), ["run00: 0 of the 0 lines of the run's table hold"])
        short = kept["result.bin"][:4 * 40]                 # a result that is none, and a judge that cannot read one through: the chain halts at it in words
        (d / "result.bin").write_bytes(short); (d / "run.json").write_text(json.dumps(dict(rec, board_crc32=C.crc(short))))
        a = C.assess(SEARCH, self.root, b, kn)
        (d / "result.bin").write_bytes(kept["result.bin"]); (d / "run.json").write_bytes(kept["run.json"])
        self.assertEqual((a["state"], a["why"]), ("halted", ["run00: the judge says INVALID: ['not a result buffer (magic or version)']",
                                                             "run00: the verdict stored beside the result is not what the judge says of the stored result"]))
        with mock.patch.object(C.bramp_judge, "judge_run", side_effect=KeyError("x")):
            a = C.assess(SEARCH, self.root, b, kn)
        self.assertEqual((a["state"], a["why"]), ("halted", ["run00: the judge could not judge the stored result: KeyError: 'x'"]))
        (d / "result.bin").unlink()
        self.assertIn("run00: there is no stored result", C.assess(SEARCH, self.root, b, kn)["why"])
        (d / "result.bin").write_bytes(kept["result.bin"])
        a = C.assess(SEARCH, self.root, b, kn)
        far = M.plan(SEARCH, 0)["write"][0]
        self.assertEqual((a["state"], a["next_run"], a["runs"][0]["decision"], a["runs"][0]["result_sha256"], a["runs"][0]["set"], a["runs"][0]["written"]),
                         ("go on", 1, "go on", hashlib.sha256(kept["result.bin"]).hexdigest(), "bram_16_0", [{"address": f"{far['address']:#010x}", "address_after": f"{far['next']:#010x}"}]))
        (self.root / "run01").mkdir(); (self.root / "run00" / "run.json").write_text(json.dumps(dict(rec, went=False)))
        a = C.assess(SEARCH, self.root, b, kn)
        self.assertEqual(a["why"], ["run00: the prober was not started", "run00: the run directories after it were not looked at: ['run01']"])

    def test_what_keeps_a_run_from_being_started(self):
        a = self.drive(SEARCH, refuses=lambda k, out: f"the run script refuses the run (REFUSED: no run {k})")
        self.assertEqual((self.calls, a["blocked"], a["held"]), ([], True, "nothing was sent: the run script refuses the run (REFUSED: no run 0)"))
        self.assertFalse((self.root / C.KEPT_IMAGE).exists(), "and nothing is kept for runs that were not made")
        a = self.drive(17, before_stands="BRAM.18 is go on, not complete, when its stored runs are taken again")
        self.assertEqual((self.calls, a.get("blocked"), a["held"]), ([], None, "no run of BRAM.17: BRAM.18 is go on, not complete, when its stored runs are taken again"))

        def cannot(k, out):
            raise RuntimeError("before run00: no fresh prompt; nothing was run")
        a = self.drive(SEARCH, runner=cannot)
        self.assertEqual((a["state"], a["blocked"], a["held"], (self.root / "run00").exists()), ("go on", True, "before run00: no fresh prompt; nothing was run", False))
        begun: list[int] = []

        def leaves_nothing(k, out):
            self.assertEqual(begun, [], "a run that left nothing is not made again")      # said here, or a chain that makes it again goes on for ever
            begun.append(k)
        a = self.drive(SEARCH, runner=leaves_nothing)
        self.assertEqual((a["state"], a["why"], begun), ("halted", ["run00: there is no run record"], [0]), "a run that left nothing behind is a halt")
        self.root = self.root.parent / "max"
        a = self.drive(SEARCH, max_new=0)
        self.assertEqual((a["state"], a["next_run"], self.calls), ("go on", 0, []))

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
            stack.enter_context(mock.patch.object(sys, "argv", ["bramp_chain.py", *args]))
            stack.enter_context(contextlib.redirect_stdout(out))
            rc = C.main()
        return rc, out.getvalue().strip().splitlines()

    def test_looking_asks_git_nothing_and_touches_nothing(self):
        def no_git(path):
            raise AssertionError("git was asked")
        empty = self.root.parent / "nothing"
        rc, said = self.command("16", "--dir", str(empty), committed=no_git)
        self.assertEqual((rc, said[-1], empty.exists()), (0, "0 run(s) stored of 2; the chain: go on", False))
        rc, said = self.command("16", DIRS={16: empty}, committed=no_git)
        self.assertEqual((rc, said[-1]), (0, "0 run(s) stored of 2; the chain: go on"), "without --dir, the step's own directory")
        self.stored(SEARCH, 1)                            # a run of the made-up device is not a run of the board
        rc, said = self.command("16", "--dir", str(self.root), committed=no_git)
        self.assertEqual((rc, said[-1], said[-2]), (1, "0 run(s) stored of 2; the chain: halted", f"HALTED — {C.AFTER_A_HALT}"), "its sets are not the build's")
        self.assertFalse((self.root / "chain.json").exists(), "looking writes nothing")

    def test_going_on_asks_git_and_the_steps_before(self):
        empty = {step: self.root / str(step) for step in st.STEPS}
        asked_of = []

        def held(step, built_, known_):
            asked_of.append((step, built_ == C.built_sets(step), sorted(known_) == sorted(s1a_run.known_for("bram_16_0"))))
            return "the read side is not in git as it stands (evidence/bram_7_17A6/table.json): it has a file that is not in the commit"
        rc, said = self.command("16", "--go", before=held, DIRS=empty)
        self.assertEqual((rc, said, asked_of), (1, ["HELD: no run of BRAM.16: the read side is not in git as it stands (evidence/bram_7_17A6/table.json): it has a file that is not in "
                                                    "the commit"], [(16, True, True)]))
        rc, said = self.command("16", DIRS=empty, before=mock.Mock(side_effect=AssertionError("looking asks nothing of what must stand before a run")))
        self.assertEqual((rc, said[-1]), (0, "0 run(s) stored of 2; the chain: go on"))
        self.assertFalse(self.root.exists(), "nothing is made where no run is")

        def cannot(step, root):
            def run(k, out):
                raise RuntimeError(f"before {out.name}: no fresh prompt; nothing was run")
            return run
        asked: list[tuple] = []
        rc, said = self.command("16", "--go", "--max-new", "1", committed=FREE, before=lambda *a_: "", DIRS=empty, board_runner=cannot, refusal=lambda step, k, out: asked.append((step, k, out.name)) or "")
        self.assertEqual((rc, said[-2:], asked), (1, ["HELD: before run00: no fresh prompt; nothing was run", "0 run(s) stored of 2; the chain: go on"], [(16, 0, "run00")]))
        self.assertEqual(sorted(p.name for p in empty[16].iterdir()), ["chain.json", "expected_bram_16_0.json", "expected_bram_16_1.json", C.KEPT_IMAGE])

        def never(step, root):
            def run(k, out):
                raise AssertionError("a run was begun")
            return run
        rc, said = self.command("16", "--go", committed=FREE, before=lambda *a_: "", DIRS=empty, board_runner=never, refusal=lambda step, k, out: "the run script refuses the run (REFUSED: no)")
        self.assertEqual((rc, said[-2]), (1, "HELD: nothing was sent: the run script refuses the run (REFUSED: no)"))

    def test_sets_that_cannot_be_had_are_a_refusal_and_no_traceback(self):
        for error in (FileNotFoundError("no expected_bram_16_0.json"), ValueError("the table is not the file its description names")):
            rc, said = self.command("16", built_sets=mock.Mock(side_effect=error))
            self.assertEqual((rc, said), (2, [f"REFUSED: the sets of the step cannot be had: {error}"]))
        with mock.patch.object(s1a_run, "with_cor1", mock.Mock(side_effect=ValueError("S4.0's verdict names no word for COR1"))):
            self.assertEqual(self.command("16"), (2, ["REFUSED: the sets of the step cannot be had: S4.0's verdict names no word for COR1"]))

    # ------------------------------------------------------------------------------------------ the two steps after it
    def test_the_two_steps_after_it_and_what_they_leave(self):
        base = self.root
        for step, found, model in ((17, FOUND, "as found"), (14, FOUND, "as found"), (17, OWN, "its own"), (14, OWN, "its own")):
            self.root, self.calls, said = base / f"{step}{model}", [], []
            n = RUNS[step]
            a = self.drive(step, found, runner=self.runner(step, model=model, places=found), say=said.append)
            self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", list(range(n)), ["go on"] * (n - 1) + ["complete"]), (step, model))
            cells = [c for k in range(n) for c in plan(step, k, found)["cells"]]
            t = json.loads((self.root / C.PRODUCT[step]).read_text())
            self.assertEqual((t["schema"], t["label"], t["design"], t["content"], t["what"], t["each_write_with_the_place_of_its_memory"]),
                             ({17: "bram_17_cells", 14: "bram_14_write_table_with_places"}[step], "half-open", "bram_b", st.CONTENT[step], C.WHAT[step], found))
            self.assertIn("anything of the bits between the cells of two memories but that the place was sent other than it reads", t["not_said"])
            self.assertNotIn("the ten places", t["not_said"])
            self.assertEqual([r["set"] for r in t["runs"]], [st.set_name(step, k) for k in range(n)])
            counts = {"cells": len(cells), "in_a_table": len(cells), "follow": len(cells), "memories": len({c["name"] for c in cells}),
                      "parity_cells": sum(c["parity"] for c in cells), "cells_that_hold_one": sum(c["loaded"] for c in cells)}
            if step == 17:
                counts["the_second_frame_of_a_stream"] = "not written"
                self.assertEqual(said[-1], "run02: 4 write(s), 1 of 1 lines hold, bit 5 as said, the second frame of a stream: not written — complete")
            self.assertEqual((a["closing"], t["counts"], len(cells), counts["memories"]), (dict(counts, problems=[]), counts, {17: 7, 14: 64}[step], {17: 7, 14: 16}[step]))
            self.assertEqual(len(t["entries"]), len(cells))
            self.assertEqual(C.stands(step, self.root, a, known(step, found), FREE), "")
        self.assertEqual(C.WHAT[17].count("Each write was sent with the place of the cell's memory"), 1)
        self.assertTrue(C.WHAT[14].startswith(bramw_chain.WHAT[14]))

    def test_the_wrong_place_halts_it(self):
        wrong = {"low": K_ONE, "high": K_ONE + 3}         # a search that found a bit of its own for the high side, over a device that has none
        a = self.drive(17, wrong, runner=self.runner(17, {0: ""}, places=wrong))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"]), ("halted", [0], "FAIL"))
        self.assertLess(a["runs"][0]["lines_that_hold"], a["runs"][0]["lines"])

    def test_passing_runs_of_the_steps_after_it_that_halt_it(self):
        a = self.drive(14, runner=self.runner(14, {0: "wbit5@5"}))
        self.assertEqual((a["state"], self.calls, a["runs"][0]["judge"], a["why"]),
                         ("halted", [0], "PASS", ["run00: A PASSING RUN, and bit 5 of the status is not as it was said beforehand — going on is the owner's to say"]))
        self.root = self.root.parent / "second"
        self.stored(17, 2)
        a = self.drive(17, runner=self.runner(17, {2: "wpad@1,wpad@2"}))
        self.assertEqual((a["state"], a["closing"]["the_second_frame_of_a_stream"], a["runs"][2]["the_second_frame_of_a_stream"]), ("complete", "written", "written"))

    def test_the_sets_must_be_the_lists_made_now(self):
        self.assertEqual(C.sets_stand(17, built(17), known(17)), "")
        self.assertEqual(C.sets_stand(SEARCH, built(SEARCH), known(SEARCH)), "")
        self.assertEqual(C.sets_stand(17, built(17), known(17, OWN)), "the set bram_17_0 is not the lists the step has for that run now: the sets are to be built again",
                         "sets made from one search, and another search stored")
        self.assertEqual(C.sets_stand(17, built(17, OWN), known(17, OWN)), "")
        b = built(14)
        for word, name in ((19, "bram_14p_01"), (20, "bram_14p_01")):
            par = list(b[1]["params"])
            par[word] = f"{int(par[word], 16) ^ 1:08x}"
            self.assertIn(f"the set {name} is not the lists", C.sets_stand(14, [b[0], dict(b[1], params=par)], known(14)))
        self.assertIn("the set bram_14p_00", C.sets_stand(14, [dict(b[0], acc=b[0]["acc"][:-2] + b[0]["acc"][:2]), b[1]], known(14)))

    def test_before_anything_is_sent(self):
        asked: list[str] = []

        def git(path):
            asked.append(path.name)
            return ""
        dirs = {s: self.root / str(s) for s in C.ORDER}
        with mock.patch.object(C, "up_to", lambda step, d, committed: f"BRAM.18 does not stand ({step})" if step != SEARCH else ""):
            self.assertEqual(C.before(SEARCH, built(SEARCH), known(SEARCH), dirs, git), "")
            self.assertEqual(asked, [p.name for p in C.READ_SIDE[SEARCH]])
            self.assertEqual(C.before(17, built(17), known(17), dirs, git), "BRAM.18 does not stand (17)")
            self.assertEqual(C.before(SEARCH, built(SEARCH), known(SEARCH), dirs, lambda p: "changed" if p.name == "table.bin" else ""),
                             "the read side is not in git as it stands (evidence/bram_7_17A6/table.bin): changed")
        with mock.patch.object(C, "up_to", lambda step, d, committed: ""):
            self.assertEqual(C.before(17, built(17), known(17), dirs, FREE, prediction_stands=lambda c: "what is said beforehand is not stored"), "what is said beforehand is not stored")
            self.assertEqual(C.before(17, built(17), known(17, OWN), dirs, FREE, prediction_stands=lambda c: ""),
                             "the set bram_17_0 is not the lists the step has for that run now: the sets are to be built again")
            self.assertEqual(C.before(17, built(17), known(17), dirs, FREE, prediction_stands=lambda c: ""), "")
            self.assertEqual(C.before(SEARCH, built(SEARCH), known(SEARCH), dirs, FREE, prediction_stands=lambda c: "not asked of the search"), "")
        self.assertEqual((C.ORDER, C.PRODUCT, {s: d.name for s, d in C.DIRS.items()}),
                         ((16, 17, 14), {16: "places.json", 17: "cells.json", 14: "write_table.json"}, {16: "bram_16_17A6", 17: "bram_17_17A6", 14: "bram_14_17A6", 18: "bram_18_17A6"}))
        self.assertEqual(C.DIRS[18], st.PLACES.parent, "where the search made again is stored, whose product the lists of the two steps after the search read")
        self.assertEqual({s: [p.name for p in C.READ_SIDE[s]] for s in C.ORDER},
                         {16: ["table.json", "table.bin", "bram_6_17A6"], 17: ["table.json", "table.bin", "bram_6_17A6"], 14: ["table.json", "table.bin", "bram_8_17A6"]})


class TheCommand(unittest.TestCase):
    def test_what_it_says_where_nothing_is_stored(self):
        import subprocess
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramp_chain.py"), "16", "--dir", str(Path(scratch_dirs.mkdtemp(prefix="smnochain_")) / "none")], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip().splitlines()[-1]), (0, "0 run(s) stored of 2; the chain: go on"), r.stdout[-300:] + r.stderr[-300:])
        # where no search is stored (here one is, since 2026-12-28): the chains of the two steps after it have no sets, and say so
        tree = M.tree_where_no_search_is_stored()
        for step in ("17", "14"):
            r = subprocess.run([sys.executable, "-B", str(tree / "host" / "bramp_chain.py"), step], capture_output=True, text=True)
            self.assertEqual((r.returncode, r.stderr), (2, ""))
            self.assertIn(f"REFUSED: the sets of the step cannot be had: there is no set {st.set_name(int(step), 0)}: the sets of BRAM.{step} are made from what the search made "
                          "again (BRAM.18) found, and that is not stored", r.stdout)
        with mock.patch.dict(s1a_run.STAGES):                # and asked here with the sets of BRAM.14 taken out of the run script's table, as they are where none is stored
            for name in [n for n, (step, _) in st.SETS.items() if step == 14]:
                s1a_run.STAGES.pop(name, None)
            with self.assertRaisesRegex(ValueError, "there is no set bram_14p_00"):
                C.built_sets(14)
        if st.PLACES.is_file():
            self.assertEqual(len(C.built_sets(14)), 15)
        self.assertEqual(len(C.built_sets(16)), 2)
        self.assertEqual(C.arguments(14, 3, Path("/x/run03")), ["--stage", "bram_14p_03", "--out", "/x/run03"])

    def test_the_run_script_s_own_refusal(self):
        """Asked of the run script itself, by its dry run, which sends nothing."""
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)
        root = Path(scratch_dirs.mkdtemp(prefix="smrefusal_"))
        self.assertEqual(C.refusal(16, 0, root / "run00"), "")
        self.assertFalse((root / "run00").exists(), "and it leaves nothing")
        (root / "run00").mkdir()
        self.assertEqual(C.refusal(16, 0, root / "run00"), "the run script refuses the run (REFUSED: --out must name a directory that does not exist yet)")
        self.assertEqual(C.built_sets(16)[1], json.loads(s1a_run.STAGES["bram_16_1"]["expected"].read_text()))

    def test_every_step_before_is_taken_again(self):
        """The search the two steps after it go by is the one made again, BRAM.18, asked through its own chain
        (host/bramr_chain.py); the search of BRAM.16, which halted, is asked nothing."""
        import bramr_chain
        self.assertEqual(C.ORDER, (16, 17, 14))
        dirs = {s: Path(f"/nowhere/{s}") for s in C.ORDER + (18,)}
        asked, why = [], {}

        def stands(s, root, a, known_, committed):
            asked.append((s, root, a, known_, committed))
            return why.get(s, "")

        def of_18(root, committed):
            asked.append((18, root, committed))
            return why.get(18, "")
        with mock.patch.object(C, "assess", lambda s, root, built_, known_: {"state": "complete", "of": (s, root, built_, known_)}), \
                mock.patch.object(C, "built_sets", lambda s: [f"the sets of {s}"]), mock.patch.object(C.s1a_run, "known_for", lambda name: {"known for": name}), \
                mock.patch.object(C, "stands", stands), mock.patch.object(bramr_chain, "stands_now", of_18):
            self.assertEqual((C.up_to(14, dirs, FREE), [x[0] for x in asked]), ("", [18, 17]))
            self.assertEqual(asked[0], (18, dirs[18], FREE))
            self.assertEqual(asked[1], (17, dirs[17], {"state": "complete", "of": (17, dirs[17], ["the sets of 17"], {"known for": "bram_17_0"})}, {"known for": "bram_17_0"}, FREE))
            del asked[:]
            why[18] = "BRAM.18 does not stand"
            self.assertEqual((C.up_to(14, dirs, FREE), [x[0] for x in asked]), ("BRAM.18 does not stand", [18]), "the first that does not stand is the answer")
            del asked[:]
            why.clear(); why[17] = "BRAM.17 does not stand"
            self.assertEqual((C.up_to(14, dirs, FREE), [x[0] for x in asked]), ("BRAM.17 does not stand", [18, 17]))
            del asked[:]
            self.assertEqual((C.up_to(17, dirs, FREE), [x[0] for x in asked]), ("", [18]))
            del asked[:]
            self.assertEqual((C.up_to(16, dirs, FREE), asked), ("", []))

    def test_no_run_is_sent_where_the_step_before_does_not_stand(self):
        """`--go` over a search that is not stored: held, and nothing is opened (the test has no board). The search
        asked is the one made again, in its own directory: nothing of it is there, whatever is stored of it elsewhere."""
        with M.registered():
            with mock.patch.object(C, "committed", FREE):
                why = C.up_to(17, {s: Path(scratch_dirs.mkdtemp(prefix="smupto_")) / str(s) for s in C.ORDER + (18,)}, FREE)
        self.assertEqual(why, "BRAM.18 is go on, not complete, when its stored runs are taken again")


if __name__ == "__main__":
    unittest.main()
