"""BRAM, the chains of the four steps on the pretend board over the made-up device — docs/bram_plan.md, sections 4,
5 and 11. Nothing here touches a board."""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bram_chain as C  # noqa: E402
import bram_decode as D  # noqa: E402
import bram_made_up as M  # noqa: E402
import bram_states as st  # noqa: E402
import scratch_dirs  # noqa: E402
from s2_5_made_up import once  # noqa: E402

FREE = lambda p: ""   # noqa: E731  everything is taken as committed


class Chains(unittest.TestCase):
    """All four chains over the made-up device. The runs of the whole are made once; each test has its own copy."""

    KNOWN = {k: v for k, v in M.known_for(1, 0, ctl0_in_s2_2=M.CTL0).items() if k != "bram_run"}

    @classmethod
    def runner(cls, at: Path, per_run: dict | None = None, shows=None, known: dict | None = None):
        def run(name: str, out: Path) -> None:
            step, index = st.SETS[name]
            k = dict(known or cls.KNOWN, bram_run=st.kind_of(step, index))
            if step in (2, 4):
                k["candidates"] = json.loads((at / "1" / "candidates.json").read_text())
            M.run_board(name, out, k, **{"shows": shows, **((per_run or {}).get(out.name, {}))})
        return run

    @classmethod
    def drive(cls, at: Path, step: int, **kw) -> dict:
        dirs = {s: at / str(s) for s in st.STEPS}
        shows, per_run, known = kw.pop("shows", None), kw.pop("per_run", None), kw.pop("known", None) or cls.KNOWN
        before, why = C.up_to(step, dirs, known, kw.get("committed", FREE))
        kw.setdefault("committed", FREE)
        return C.drive(step, dirs[step], C.built_sets(step), known, cls.runner(at, per_run, shows, known), before, why, **kw)

    @classmethod
    def made(cls, upto: int = 4, **kw) -> Path:
        def make() -> Path:
            M.prepared()
            at = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))
            for step in range(1, upto + 1):
                a = cls.drive(at, step, **kw)
                if a["state"] != "complete":
                    raise AssertionError((step, a["state"], a.get("why"), a.get("held")))
            return at
        return make() if kw else once(f"the chains of BRAM up to {upto}", make)

    def copy(self, upto: int = 4) -> Path:
        at = Path(scratch_dirs.mkdtemp(prefix="smcopybram_")) / "c"
        shutil.copytree(self.made(upto), at)
        return at

    def look(self, at: Path, step: int, known: dict | None = None) -> dict:
        dirs = {s: at / str(s) for s in st.STEPS}
        before, _ = C.up_to(step, dirs, known or self.KNOWN, FREE)
        return C.assess(step, dirs[step], C.built_sets(step), known or self.KNOWN, before)

    # ------------------------------------------------------------------------------------------ the whole
    def test_the_four_chains_over_the_made_up_device(self) -> None:
        at = self.made()
        one, two, three, four = (self.look(at, s) for s in st.STEPS)
        self.assertEqual([(a["state"], len(a["runs"]), a["runs_planned"]) for a in (one, two, three, four)],
                         [("complete", 3, 3), ("complete", 10, 10), ("complete", 3, 3), ("complete", 1, 1)])
        self.assertEqual([r["set"] for r in two["runs"]], [f"bram_2_{k:02d}" for k in range(10)])
        self.assertEqual([r["states"] for r in one["runs"]], [["as loaded", "as loaded, the clock stopped", "zero", "one"]] * 3)
        c = one["closing"]
        self.assertEqual((c["outcome"], c["candidates"], c["cells_in_the_design"], c["frames_read"], c["runs_of_step_2"]),
                         ("3: as many candidates as the design has cells (2160), or more: 432 more", 2160, 1728, 70, 10))
        self.assertEqual([(x["half"], x["column"], x["candidates"]) for x in c["columns"]], [(h, col, 360) for h in ("bottom", "top") for col in (2, 3, 4)])
        self.assertEqual(c["what_else_the_frames_hold"]["in_how_many_frames_by_place"], {f"word {w}, bit 17": 42 for w in M.TEN_WORDS})
        self.assertEqual((c["the_reads_left_the_memories_alone"], c["bit_5_shown_after_reads"]),
                         (True, {"as loaded": 0, "as loaded, the clock stopped": 0, "zero": 0, "one": 0}))
        self.assertEqual(c["an_output_moved"], {m: {"runs": 0, "of": 3} for m in ("as loaded", "as loaded, the clock stopped", "zero", "one")})
        self.assertEqual(c["as_loaded_with_the_clock_stopped"], {"frames": 70, "frames_unlike_those_read_with_the_clock_going": 0, "the_first": []})
        self.assertEqual([a["closing"]["an_output_moved"] for a in (two, three)],
                         [{m: {"runs": 0, "of": 1} for m in st.DIGIT + st.HASHED}, {"w19": {"runs": 0, "of": 3}}])
        c = two["closing"]
        self.assertEqual((c["outcome"], c["cells_with_one_place"], c["false_claimants"], c["without"], c["several"]), ("7: one place for each of the 1728 cells", 1728, 432, 0, 0))
        d = M.design()
        for n in M.numbers():
            self.assertEqual(D.place_of(c["_table"][D.index_of(d, n)]), (*M.at(n), False))
        c = three["closing"]
        self.assertEqual((c["outcome"], c["confirmed"]["holds"], c["confirmed"]["content"], c["as_loaded"]["holds"], c["as_loaded"]["content"]),
                         ("9: all 1728 cells read as the table says, under w19 and as loaded", True, "w19", True, "w0"))
        c = four["closing"]
        self.assertEqual((c["words_the_design_found_unlike"], c["the_memories_held_the_content_afterwards"], c["frames_held_to_the_table"]["holds"]), (0, True, True))
        self.assertGreater(c["passes_of_the_design_over_its_memories"], 0)
        self.assertIn("nothing differs", c["outcome"])
        self.assertEqual(len({r["die"] for a in (one, two, three, four) for r in a["runs"]}), 1)

    def test_what_the_chains_write(self) -> None:
        at = self.made()
        d = M.design()
        cand = json.loads((at / "1" / "candidates.json").read_text())
        self.assertEqual((cand["schema"], cand["label"], cand["candidates"], len(cand["frames_with_candidates"]), len(cand["places"])), ("bram_1_candidates", "half-open", 2160, 36, 36))
        self.assertEqual(sum(cand["frames_with_candidates"].values()), 2160)
        found = D.found_from(cand["places"])
        self.assertEqual(D.count(found), (2160, 0))
        far, w, b = M.at(M.numbers()[0])
        self.assertTrue(found[far][0] >> (32 * w + b) & 1)
        self.assertEqual([r["set"] for r in cand["runs"]], ["bram_1b_0", "bram_1b_1", "bram_1b_2"])
        self.assertEqual((cand["an_output_moved"]["as loaded"], cand["the_reads_left_the_memories_alone"], cand["as_loaded_with_the_clock_stopped"]["frames"]),
                         ({"runs": 0, "of": 3}, True, 70))
        self.assertEqual(list(cand)[:9], ["schema", "schema_version", "label", "design", "runs", "outcome", "the_reads_left_the_memories_alone", "an_output_moved",
                                          "bit_5_shown_after_reads"])
        table = json.loads((at / "2" / "table.json").read_text())
        raw = (at / "2" / "table.bin").read_bytes()
        import hashlib
        self.assertEqual((table["schema"], table["table"], table["words"], table["width"], len(table["sites"])),
                         ("bram_map", {"file": "table.bin", "bytes": 4 * 1728, "sha256": hashlib.sha256(raw).hexdigest()}, M.WORDS, M.WIDTH, M.SITES))
        again = D.table_from([int(f, 16) for f in table["frames"]], raw, d)
        self.assertEqual(again, self.look(at, 2)["closing"]["_table"])
        self.assertEqual(D.place_of(again[D.index_of(d, M.numbers()[1000])]), (*M.at(M.numbers()[1000]), False))
        self.assertNotIn("_table", json.dumps(table))
        self.assertEqual(json.loads((at / "3" / "confirmed.json").read_text())["confirmed"]["as_the_table_says"], 1728)
        self.assertEqual(json.loads((at / "4" / "in_use.json").read_text())["words_the_design_found_unlike"], 0)
        for s in st.STEPS:
            chain = json.loads((at / str(s) / "chain.json").read_text())
            self.assertEqual(chain["state"], "complete")
            self.assertNotIn('"_frames"', json.dumps(chain))
            kept = sorted(p.name for p in (at / str(s)).glob("expected_*.json"))
            self.assertEqual(kept, sorted(f"expected_{n}.json" for n in C.runs_of(s, dict(self.KNOWN, candidates=cand))), "the sets of the step's runs are kept with them")
            self.assertEqual((at / str(s) / "prober.bin").read_bytes(), (ROOT / "build" / "prober" / "prober.bin").read_bytes())
            self.assertEqual(C.stands(s, at / str(s), self.look(at, s), self.KNOWN, FREE), "")

    def test_the_runs_of_the_device_itself(self) -> None:
        import s2_2_shares
        k = dict(json.loads(st.DESIGN.read_text()), census=json.loads(s2_2_shares.CENSUS.read_text()))
        self.assertEqual((C.runs_of(1, k), C.runs_of(3, k)), (["bram_1b_0", "bram_1b_1", "bram_1b_2", "bram_1b_3"], ["bram_3_0", "bram_3_1", "bram_3_2"]))
        self.assertEqual((set(C.built_sets(1)), C.DIRS[1].name, st.CANDIDATES.parent.name), ({f"bram_1b_{i}" for i in range(4)}, "bram_1b_17A6", "bram_1b_17A6"),
                         "the sets of the first plan are no sets of the chain, and its directory is not the chain's")
        with self.assertRaises(ValueError):
            C.runs_of(2, k)
        where = {"frames_with_candidates": [e["far"] for e in k["census"]["entries"] if e["block_type"] == 1 and e["column"] >= 2]}
        self.assertEqual((len(C.runs_of(2, dict(k, candidates=where))), C.runs_of(4, dict(k, candidates=where))), (20, ["bram_4_0", "bram_4_1"]))
        self.assertEqual(C.cells_of(k), 2211840)
        self.assertEqual(len(C.addresses(k)), 1280)
        self.assertEqual(set(C.built_sets(2)), {f"bram_2_{i:02d}" for i in range(40)})

    # ------------------------------------------------------------------------------------------ what stands between the runs
    def test_no_second_run_before_the_first_is_committed(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))
        a = self.drive(at, 1, committed=lambda p: f"{p.name} is not committed whole")
        self.assertEqual((a["state"], len(a["runs"]), a.get("blocked")), ("go on", 1, None))
        self.assertEqual(a["held"], "no second run before the first is committed: run00 is not committed whole")
        self.assertFalse((at / "1" / "run01").exists())
        self.assertFalse((at / "1" / "candidates.json").exists())
        b = self.drive(at, 1, max_new=1)
        self.assertEqual((b["state"], len(b["runs"])), ("go on", 2))
        self.assertEqual(self.drive(at, 1)["state"], "complete")

    def test_no_run_of_a_step_before_the_one_before_it_stands(self) -> None:
        at = self.copy(1)
        seen = []
        a = self.drive(at, 2, committed=lambda p: seen.append(p.name) or f"{p.name} is not committed whole")
        self.assertEqual((a["state"], len(a["runs"]), seen), ("go on", 0, ["1"]))
        self.assertEqual(a["held"], "no run of step 2: 1 is not committed whole")
        self.assertFalse((at / "2" / "run00").exists())
        self.assertEqual(self.look(at, 3)["state"], "waits")
        self.assertEqual(self.look(at, 3)["why"], ["step 2 is not complete when its stored runs are taken again"])
        (at / "1" / "candidates.json").write_text((at / "1" / "candidates.json").read_text().replace('"candidates": 2160', '"candidates": 2161'))
        a = self.drive(at, 2)
        self.assertEqual(a["held"], "no run of step 2: candidates.json of step 1 is not what its stored runs give when they are taken again")
        (at / "1" / "candidates.json").unlink()
        self.assertIn("is not there as a file that can be read", self.drive(at, 2)["held"])

    def test_the_table_stands_only_with_its_places(self) -> None:
        at = self.copy(2)
        raw = (at / "2" / "table.bin").read_bytes()
        (at / "2" / "table.bin").write_bytes(raw[:8] + bytes([raw[8] ^ 2]) + raw[9:])
        a = self.drive(at, 3)
        self.assertEqual((len(a["runs"]), a["held"]), (0, "no run of step 3: table.bin of step 2 is not what its stored runs give when they are taken again"))
        (at / "2" / "table.bin").unlink()
        self.assertIn("table.bin of step 2 is not there", self.drive(at, 3)["held"])

    def test_a_run_is_not_sent_where_the_run_script_would_refuse_it(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))
        a = self.drive(at, 1, refuses=lambda name, out: f"no {name} into {out.name}")
        self.assertEqual((a["held"], a["blocked"], len(a["runs"])), ("nothing was sent: no bram_1b_0 into run00", True, 0))
        self.assertFalse((at / "1" / "run00").exists())

    # ------------------------------------------------------------------------------------------ what halts
    def test_a_memory_that_a_read_changed_halts_the_chain(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))
        a = self.drive(at, 1, per_run={"run01": {"fault": "gdisturb@4"}})
        self.assertEqual((a["state"], len(a["runs"]), a["runs"][1]["decision"]), ("halted", 2, "halt"))
        self.assertTrue(any("it is an answer of the device" in w for w in a["why"]) or any("the run script's verdict is FAIL" in w for w in a["why"]), a["why"])
        self.assertFalse((at / "1" / "run02").exists(), "nothing is run after a halt")
        self.assertFalse((at / "1" / "candidates.json").exists())
        self.assertEqual(self.drive(at, 1)["state"], "halted", "and nothing is run again")
        self.assertEqual(self.look(at, 2)["state"], "waits")

    def test_an_output_that_moved_halts_nothing_and_is_written_out(self) -> None:
        """Section 16: what the first run on the board showed — under the content as loaded an output moved while the
        frames were read, and every check of the cells held."""
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))
        a = self.drive(at, 1, per_run={"run00": {"fault": "gmoved@5"}, "run01": {"fault": "gmoved@5"}, "run02": {"fault": "gmoved@14"}})
        self.assertEqual((a["state"], len(a["runs"]), [r["decision"] for r in a["runs"]]), ("complete", 3, ["go on", "go on", "complete"]))
        self.assertEqual([r["memory"]["an_output_moved_in"] for r in a["runs"]], [["as loaded"], ["as loaded"], ["as loaded, the clock stopped"]])
        moved = {"as loaded": {"runs": 2, "of": 3}, "as loaded, the clock stopped": {"runs": 1, "of": 3}, "zero": {"runs": 0, "of": 3}, "one": {"runs": 0, "of": 3}}
        self.assertEqual((a["closing"]["an_output_moved"], a["closing"]["the_reads_left_the_memories_alone"]), (moved, True))
        cand = json.loads((at / "1" / "candidates.json").read_text())
        self.assertEqual((cand["an_output_moved"], cand["candidates"], cand["as_loaded_with_the_clock_stopped"]["frames_unlike_those_read_with_the_clock_going"]), (moved, 2160, 0))
        self.assertEqual(json.loads((at / "1" / "chain.json").read_text())["closing"]["an_output_moved"], moved)
        self.assertEqual(C.stands(1, at / "1", self.look(at, 1), self.KNOWN, FREE), "")
        b = self.drive(at, 2, max_new=2, per_run={"run00": {"fault": "gmoved@2"}})   # and the steps after it go on over it, and tell their own
        self.assertEqual((b["state"], [r["memory"]["an_output_moved_in"] for r in b["runs"]]), ("go on", [["d0"], []]))

    def test_runs_of_another_die_halt_the_chain(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))
        a = self.drive(at, 1, per_run={"run01": {"dna": "123456789abcde"}})
        self.assertEqual(a["state"], "halted")
        self.assertEqual(a["why"], ["run01: the runs do not name one die: ['0x0123456789abcde', '0x05457494e495754']"])
        self.assertEqual([r["decision"] for r in a["runs"]], ["go on", "halt"], "the run that is of another die is the one the chain halts at")
        self.assertFalse((at / "1" / "run02").exists(), "nothing is run after a halt")
        self.assertEqual(json.loads((at / "1" / "chain.json").read_text())["runs"][1]["decision"], "halt")
        shutil.copytree(at / "1" / "run00", at / "1" / "run02")       # a directory after the one that halts is not looked at
        a = self.look(at, 1)
        self.assertEqual(a["why"], ["run01: the runs do not name one die: ['0x0123456789abcde', '0x05457494e495754']",
                                    "run01: the run directories after it were not looked at: ['run02']"])
        self.assertEqual(len(a["runs"]), 2)
        at = self.copy(2)
        a = self.drive(at, 3, per_run={f"run{k:02d}": {"dna": "123456789abcde"} for k in range(3)})   # every run of the step on a die that is not the one the table is of
        self.assertEqual((a["state"], a["why"]), ("halted", ["run00: the runs do not name one die: ['0x0123456789abcde', '0x05457494e495754']"]))
        self.assertEqual([r["decision"] for r in a["runs"]], ["halt"])
        self.assertFalse((at / "3" / "confirmed.json").exists())
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))         # a run that failed is said to have failed, and no more is made of its die
        a = self.drive(at, 1, per_run={"run01": {"dna": "123456789abcde", "fault": "gdisturb@4"}})
        self.assertEqual((a["state"], a["runs"][1]["decision"]), ("halted", "halt"))
        self.assertFalse(any("do not name one die" in w for w in a["why"]), a["why"])

    def test_nothing_that_follows_and_what_follows_where_no_memory_is(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))
        a = self.drive(at, 1, per_run={f"run{k:02d}": {"fault": "masked"} for k in range(3)})
        self.assertEqual((a["state"], a["why"], a["closing"]["outcome"]), ("halted", ["nothing follows the content of the memories"], "4: no candidate"))
        self.assertFalse((at / "1" / "candidates.json").exists())
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))
        n = M.numbers()[40]
        a = self.drive(at, 1, shows=M.places(moved={n: (0x00C00080 + 3, 20, 5)}, inverted={M.numbers()[41]}))
        self.assertEqual(a["state"], "halted")
        self.assertEqual(len(a["why"]), 1)                              # the cell, and the made-up check bits of its new frame that hang on it
        self.assertRegex(a["why"][0], r"^1 column\(s\) of the census in which no memory is expected hold candidates: bottom half, row 0, column 1: \d+$")
        self.assertIn("5: 1 of them inverted; 6: and candidates in a column where no memory is expected", a["closing"]["outcome"])

    def test_fewer_candidates_than_cells_halt_nothing_until_the_table(self) -> None:
        gone = M.numbers()[100]
        at = self.made(2 - 1, shows=M.places(without={gone}))
        one = self.look(at, 1)
        self.assertEqual((one["state"], one["closing"]["candidates"] < 2160, one["closing"]["outcome"][:21]), ("complete", True, "3: as many candidates"))
        at2 = self.made(1, shows=M.places(without=set(M.numbers()[:500]), checks=False))
        self.assertEqual(self.look(at2, 1)["closing"]["outcome"], "4: fewer candidates (1228) than the design has cells (1728)")
        a = self.drive(at, 2, shows=M.places(without={gone}))
        self.assertEqual((a["state"], a["why"]), ("halted", [f"1 cell(s) have no place, the first [{gone}]"]))
        self.assertEqual(a["closing"]["outcome"], "8: not every cell has one place")
        self.assertFalse((at / "2" / "table.json").exists() or (at / "2" / "table.bin").exists())
        self.assertEqual(self.look(at, 3)["state"], "waits")

    def test_a_cell_with_two_places_halts_step_2(self) -> None:
        twice = M.numbers()[200]
        shows = M.places() + [(0x00C00100 + 6, 90, 3, 1, [twice])]
        at = self.made(1, shows=shows)
        a = self.drive(at, 2, shows=shows)
        self.assertEqual((a["state"], a["why"]), ("halted", [f"1 cell(s) have more than one claimant after w18, the first {twice}"]))

    def test_a_contradiction_to_the_table_halts_step_3(self) -> None:
        at = self.copy(2)
        a, b = M.numbers()[10], M.numbers()[11]
        a_at, b_at = M.at(a), M.at(b)
        a_new = self.drive(at, 3, shows=M.places(moved={a: b_at, b: a_at}))   # two cells have changed places since the table was made
        self.assertEqual((a_new["state"], a_new["closing"]["outcome"]), ("halted", "a contradiction to the table"))
        self.assertEqual(len(a_new["why"]), 1, "under w19; the frames step 1 stored as loaded were read before the change and hold")
        self.assertRegex(a_new["why"][0], r"^under w19 [12] cell\(s\) do not read as the table says, 0 were not read, of 1728 with a place: \[")
        self.assertEqual((a_new["closing"]["confirmed"]["holds"], a_new["closing"]["as_loaded"]["holds"]), (False, True))
        self.assertTrue(set(a_new["closing"]["confirmed"]["wrong_first"]) <= {a, b})
        self.assertFalse((at / "3" / "confirmed.json").exists())
        self.assertEqual(self.look(at, 4)["state"], "waits")

    def test_what_the_design_counts_in_use_halts_nothing(self) -> None:
        at = self.copy(3)
        a = self.drive(at, 4, per_run={"run00": {"fault": "gsweep@3"}})
        self.assertEqual((a["state"], a["closing"]["words_the_design_found_unlike"]), ("complete", 3))
        self.assertEqual(a["closing"]["outcome"], "the design found 3 word(s) unlike the content while the frames were read")
        self.assertEqual(json.loads((at / "4" / "in_use.json").read_text())["by_run"]["run00"]["found_unlike"], 3)

    # ------------------------------------------------------------------------------------------ what is stored, taken again
    def test_a_stored_run_that_was_changed(self) -> None:
        def changed(name: str, change) -> dict:
            at = self.copy(1)
            change(at / "1")
            return self.look(at, 1)

        def result(d: Path) -> None:
            raw = (d / "run01" / "result.bin").read_bytes()
            (d / "run01" / "result.bin").write_bytes(raw[:4000] + bytes([raw[4000] ^ 1]) + raw[4001:])

        def verdict(d: Path) -> None:
            v = json.loads((d / "run00" / "verdict.json").read_text()); v["frames_read"] += 1
            (d / "run00" / "verdict.json").write_text(json.dumps(v))

        def record(d: Path) -> None:
            r = json.loads((d / "run02" / "run.json").read_text()); r["stage"] = "bram_1b_1"
            (d / "run02" / "run.json").write_text(json.dumps(r))

        def accesses(d: Path) -> None:
            raw = (d / "run00" / "acc.bin").read_bytes()
            (d / "run00" / "acc.bin").write_bytes(raw[:4] + bytes([raw[4] ^ 1]) + raw[5:])

        def kept_set(d: Path) -> None:
            s = json.loads((d / "expected_bram_1b_1.json").read_text()); s["params"][9] = "00200001"
            (d / "expected_bram_1b_1.json").write_text(json.dumps(s))

        def failing(d: Path) -> None:                                   # a result the board gave and the run script passed, which the judge fails now
            import struct
            import zlib
            raw = bytearray((d / "run00" / "result.bin").read_bytes())
            at = 4 * (64 + 16 + 2 * 3 + 1)                              # a reading of the log: the signature of the first check
            raw[at] ^= 1
            (d / "run00" / "result.bin").write_bytes(bytes(raw))
            r = json.loads((d / "run00" / "run.json").read_text()); r["board_crc32"] = f"{zlib.crc32(bytes(raw)) & 0xFFFFFFFF:08x}"
            (d / "run00" / "run.json").write_text(json.dumps(r))
            assert struct.unpack_from("<I", raw, 8)[0] == 1

        def another_image(d: Path) -> None:
            s = json.loads((d / "expected_bram_1b_2.json").read_text()); s["image_sha256"] = "0" * 64
            (d / "expected_bram_1b_2.json").write_text(json.dumps(s))

        for name, change, why in (("the result", result, "run01: the stored result is not the one whose checksum the board gave"),
                                  ("the verdict", verdict, "run00: the verdict stored beside the result is not what the judge says of the stored result"),
                                  ("the record", record, "run02: the run record is of stage bram_1b_1, not bram_1b_2"),
                                  ("the list of accesses", accesses, "run00: the list of accesses kept beside the run is not the list planned for it"),
                                  ("a set", kept_set, "the set kept with the runs (expected_bram_1b_1.json) is not the set the build writes now, in more than which image it is"),
                                  ("the image of a set", another_image, "the sets of the step do not name one image"),
                                  ("no set", lambda d: [x.unlink() for x in d.glob("expected_*.json")], "runs are stored and the sets they were made with are not kept beside them"),
                                  ("a result the judge fails", failing, "run00: the judge says FAIL"),
                                  ("a set missing", lambda d: (d / "expected_bram_1b_0.json").unlink(), "the sets of 2 of the step's 3 runs are kept with the runs, not of all"),
                                  ("a gap", lambda d: shutil.move(d / "run01", d / "run07"), "the run directories are not run00, run01, ... without a gap"),
                                  ("a file for a run", lambda d: (shutil.rmtree(d / "run02"), (d / "run02").write_text("")), "what has the name of a run and is not a directory"),
                                  ("a run too many", lambda d: shutil.copytree(d / "run02", d / "run03"), "4 run directories for 3 runs")):
            a = changed(name, change)
            self.assertEqual(a["state"], "halted", name)
            self.assertTrue(any(why in w for w in a["why"]), (name, a["why"]))
        a = changed("set aside", lambda d: shutil.move(d / "run02", d / "run02_set_aside"))
        self.assertEqual((a["state"], a["next_set"], a["set_aside"]), ("go on", "bram_1b_2", ["run02_set_aside"]))

    def test_a_product_of_an_earlier_look_is_taken_away(self) -> None:
        at = self.copy(1)
        raw = (at / "1" / "run01" / "result.bin").read_bytes()
        (at / "1" / "run01" / "result.bin").write_bytes(raw[:4000] + bytes([raw[4000] ^ 1]) + raw[4001:])
        said = []
        a = self.drive(at, 1, say=said.append)
        self.assertEqual(a["state"], "halted")
        self.assertFalse((at / "1" / "candidates.json").exists())
        self.assertIn("candidates.json taken away: the chain is not complete as it is stored now", said)
        self.assertEqual(json.loads((at / "1" / "chain.json").read_text())["state"], "halted")

    def test_the_runs_put_together(self) -> None:
        runs = self.look(self.made(1), 1)["runs"]
        frames = C.together(runs)
        self.assertEqual({m: len(f) for m, f in frames.items()}, {"as loaded": 70, "as loaded, the clock stopped": 70, "zero": 70, "one": 70})
        with self.assertRaises(ValueError) as e:
            C.together(runs + [runs[1]])
        self.assertEqual(str(e.exception), "two runs read one frame under as loaded")
        fewer = dict(frames, zero={far: f for far, f in frames["zero"].items() if far != 0x00800003})
        c = C.close_1(fewer, self.KNOWN)
        self.assertEqual(c, {"problems": ["under zero 69 addresses were read; block type 1 has 70 in the census"]})
        self.assertEqual(C.close_1({m: f for m, f in frames.items() if m != "one"}, self.KNOWN)["problems"], ["under one 0 addresses were read; block type 1 has 70 in the census"])
        self.assertEqual(C.close_1({m: f for m, f in frames.items() if m != st.STOPPED}, self.KNOWN),
                         {"problems": ["under as loaded, the clock stopped 0 addresses were read; block type 1 has 70 in the census"]})
        # frames that read otherwise with the clock stopped are told, and halt nothing: the candidates are of zero and one
        far = sorted(frames[st.STOPPED])[40]
        turned = dict(frames[st.STOPPED]); turned[far] = [w ^ 1 for w in turned[far]]
        other = dict(frames, **{st.STOPPED: turned})
        c, whole = C.close_1(other, self.KNOWN), C.close_1(frames, self.KNOWN)
        self.assertEqual(c["as_loaded_with_the_clock_stopped"], {"frames": 70, "frames_unlike_those_read_with_the_clock_going": 1, "the_first": [f"{far:#010x}"]})
        self.assertEqual((c["problems"], c["candidates"], c["_found"] == whole["_found"], c["_as_loaded"] == frames["as loaded"]), ([], 2160, True, True))
        self.assertEqual(whole["as_loaded_with_the_clock_stopped"]["frames_unlike_those_read_with_the_clock_going"], 0)
        many = dict(frames, **{st.STOPPED: {f: [1] * 101 for f in frames[st.STOPPED]}})
        self.assertEqual(len(C.close_1(many, self.KNOWN)["as_loaded_with_the_clock_stopped"]["the_first"]), C.LISTED)

    def test_what_step_3_is_closed_over(self) -> None:
        at = self.made()
        one, two, three = (self.look(at, s) for s in (1, 2, 3))
        table, as_loaded, frames = two["closing"]["_table"], one["closing"]["_as_loaded"], C.together(three["runs"])
        self.assertEqual(C.close_3(frames, table, as_loaded, self.KNOWN)["problems"], [])
        fewer = {"w19": {far: f for far, f in frames["w19"].items() if far != 0x00800003}}   # a frame that holds no cell
        self.assertEqual(C.close_3(fewer, table, as_loaded, self.KNOWN)["problems"], ["69 addresses were read; block type 1 has 70 in the census"])
        n = M.numbers()[900]
        far, w, b = M.at(n)
        turned = dict(as_loaded); turned[far] = list(turned[far]); turned[far][w] ^= 1 << b
        c = C.close_3(frames, table, turned, self.KNOWN)
        self.assertEqual(c["problems"], [f"as loaded 1 cell(s) do not read as the table says, 0 were not read, of 1728 with a place: [{n}]"])
        self.assertEqual((c["outcome"], c["confirmed"]["holds"], c["as_loaded"]["holds"]), ("a contradiction to the table", True, False))
        c = C.close_4({C.IN_USE: {}}, table, self.look(at, 4)["runs"], self.KNOWN)
        self.assertEqual(c["problems"], ["1728 cell(s) of the table lie in frames this step did not read"])

    def test_ctl0_as_the_runs_of_s2_2_read_it(self) -> None:
        at = self.copy(1)
        a = self.look(at, 1, dict(self.KNOWN, ctl0_in_s2_2="0x00000401"))
        self.assertEqual((a["state"], a["why"][0]), ("halted", f"run00: CTL0 read {M.CTL0} in this run and 0x00000401 in the runs of S2.2"))
        self.assertEqual(len(a["runs"]), 1, "the runs after it are not looked at")

    def test_more_runs_than_the_run_script_has_sets_for(self) -> None:
        few = dict(self.KNOWN, reads_a_run=3)                           # a list of three reads, one column: step 2 would be 60 runs
        with self.assertRaises(ValueError) as e:
            C.runs_of(2, dict(few, candidates=M.CANDIDATES))
        self.assertIn("the run script has sets for 40", str(e.exception))
        c = C.close_1(C.together(self.look(self.made(1), 1)["runs"]), few)   # and step 1 says so when it closes, before anything of step 2
        self.assertEqual(c["runs_of_step_2"], None)
        self.assertEqual(c["problems"], ["step 2 cannot be planned over the frames with candidates: BRAM.2 would be 60 runs; the run script has sets for 40"])

    # ------------------------------------------------------------------------------------------ the program at the prompt
    def test_looking_writes_nothing_and_touches_no_board(self) -> None:
        """Over what is stored of the steps, whatever that is today: looking says where each chain stands, counts the
        runs that are there, and leaves every file as it is. BRAM.1 is stored whole since 2026-12-23."""
        M.prepared()
        def held() -> dict:
            return {str(p): (p.read_bytes() if p.is_file() else None) for d in C.DIRS.values() if d.exists() for p in sorted(d.rglob("*"))}
        was = held()
        first = ROOT / "evidence" / "bram_1_17A6"                       # the run of 2026-12-22, of BRAM.1 as it was first planned: stored, and no directory of a chain
        self.assertTrue((first / "run00" / "result.bin").is_file() and first not in C.DIRS.values())
        env = dict(os.environ, SELFMAP_NO_BOARD="1")
        no_repository = C.committed(C.DIRS[1]).endswith("is not in a git repository")   # a copy of the tree, as the mutant tool and tests/suite_in_copies.py make them
        said = {}
        for step in st.STEPS:
            r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bram_chain.py"), str(step)], capture_output=True, text=True, env=env)
            last = r.stdout.strip().splitlines()[-1]
            if no_repository and step > 2:                              # there the table of step 2 cannot be shown to be in git, and no step is made over it
                self.assertEqual((last, r.returncode), ("0 run(s) stored of None; the chain: halted", 1))
                self.assertIn('"step 2 is not complete when its stored runs are taken again"', r.stdout)
                continue
            m = re.fullmatch(r"(\d+) run\(s\) stored of (\d+|None); the chain: (go on|complete|waits|halted)", last)
            self.assertTrue(m, last + r.stderr[-300:])
            there = len([p for p in C.DIRS[step].glob("run[0-9][0-9]") if p.is_dir()]) if C.DIRS[step].exists() else 0
            self.assertEqual((int(m[1]), r.returncode), (there, 0 if m[3] in ("complete", "go on") else 1), last)
            self.assertNotEqual(m[3], "halted", f"no chain of the stage halted: {last}")
            said[step] = m.groups()
        self.assertEqual(said[1], ("4", "4", "complete"))
        self.assertEqual(said[2][1], "20", "what BRAM.1 found gives step 2 twenty runs")
        self.assertEqual(held(), was)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bram_chain.py"), "1", "--dir", str(first)], capture_output=True, text=True, env=env)
        self.assertEqual((r.returncode, r.stdout.strip().splitlines()[-1]), (1, "0 run(s) stored of 4; the chain: halted"), "the first plan's directory is none a chain can go on in")
        self.assertIn("runs are stored and the sets they were made with are not kept beside them", r.stdout)
        self.assertEqual(held(), was)

    def test_no_run_of_a_step_is_begun_where_the_step_before_does_not_stand(self) -> None:
        """Asked to go with nothing stored of the step before: held, in one line, and neither a board nor a file touched.
        Over directories of its own, not the stored ones — there a chain asked to go would go."""
        M.prepared()
        base = Path(scratch_dirs.mkdtemp(prefix="smchainbram_"))
        def no_board(root):
            raise AssertionError("a board was asked for")
        out = io.StringIO()
        with mock.patch.dict(C.DIRS, {s: base / f"step{s}" for s in st.STEPS}), mock.patch.object(C, "board_runner", no_board), \
                mock.patch.object(sys, "argv", ["bram_chain.py", "2", "--go"]), contextlib.redirect_stdout(out):
            rc = C.main()
        self.assertEqual((rc, out.getvalue().strip().splitlines()[-1][:22], sorted(base.rglob("*"))), (1, "HELD: no run of step 2", []))
        self.assertEqual(C.arguments("bram_1b_0", Path("x")), ["--stage", "bram_1b_0", "--out", "x"])
        self.assertEqual(C.refusal("bram_1b_0", Path(scratch_dirs.mkdtemp(prefix="smnowhere_")) / "run00"), "")
        self.assertEqual(C.refusal("bram_2_00", Path(scratch_dirs.mkdtemp(prefix="smnowhere_")) / "run00"), "", "BRAM.1 is stored: step 2 has its runs")
        self.assertEqual(C.refusal("bram_2_39", Path(scratch_dirs.mkdtemp(prefix="smnowhere_")) / "run39"),
                         "the run script refuses the run (REFUSED: BRAM.2 has 20 runs, 0 to 19; 39 is none of them)")
        k = C.known_of_the_device()
        self.assertEqual((k["name"], "bram_run" in k, k["ctl0_in_s2_2"], "census" in k), ("bram_a", False, "0x00000501", True))

    def test_sets_that_cannot_be_had_are_a_refusal_and_no_traceback(self) -> None:
        import contextlib
        import io
        from unittest import mock
        for what, error in (("built_sets", FileNotFoundError("no expected_bram_1_0.json")), ("known_of_the_device", ValueError("the census is not whole"))):
            said = io.StringIO()
            with mock.patch.object(C, what, side_effect=error), mock.patch.object(sys, "argv", ["bram_chain.py", "1"]), contextlib.redirect_stdout(said):
                self.assertEqual(C.main(), 2, what)
            self.assertEqual(said.getvalue().strip(), f"REFUSED: the sets of the steps cannot be had: {error}")


if __name__ == "__main__":
    unittest.main()
