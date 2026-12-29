"""The results brought back from the board, judged again by the judges as they are now.

A judge that is tightened later must still pass what the board really returned, and a stored
result that was edited must not: each file is also held by its hash.
"""
import hashlib, json, re, struct, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s1a_judge, s1b0_judge, s1b0b_judge, s1b1_judge  # noqa: E402

KNOWN = json.loads((ROOT / "data" / "known_frames_17A6.json").read_text())
RUNS = [
    (s1a_judge, "s1a_17A6_2026-11-13", "expected.json", "b5cb491a8c4e3be07b4b0a03fb6afd35e491b938b15792cf06bd792ee7813c33"),
    (s1b0_judge, "s1b0_17A6_2026-11-14", "expected_s1b0.json", "46a5b5b6f643064befe63d36f2824ea45ec21e9c51b11ee9830de1ab46e2da6d"),    (s1b0b_judge, "s1b0b_17A6_2026-11-14", "expected_s1b0b.json", "9b94fe3aea6484e53c49d4e5e2dfe4a7368e7162c2700dc4788151ffb4008411"),
]

QUIET_SUMMARY_SHA256 = "2dba58285bf98c3a0f0d8314c7b65a194dc492fa631e0fab412daa22a9787520"
DX_SUMMARY_SHA256 = "1cd834ae90ae1cb104bf3497a22abedfe5d1638f64dbe4fd52155c5766c8ad38"


def load(run: str, expected: str) -> tuple[bytes, list[int]]:
    d = ROOT / "evidence" / run
    return (d / "run1" / "result.bin").read_bytes(), [int(w, 16) for w in json.loads((d / expected).read_text())["params"]]


class StoredBoardResults(unittest.TestCase):
    def test_each_stored_result_is_the_file_that_came_back(self) -> None:
        for _, run, expected, sha in RUNS:
            with self.subTest(run=run):
                self.assertEqual(hashlib.sha256(load(run, expected)[0]).hexdigest(), sha)

    def test_each_stored_result_still_passes_its_judge(self) -> None:
        for judge, run, expected, _ in RUNS:
            with self.subTest(run=run):
                raw, planned = load(run, expected)
                result = judge.judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, planned)
                self.assertEqual((result["verdict"], result["problems"]), ("PASS", []))

    def test_the_address_rule_seen_on_the_board(self) -> None:
        raw, planned = load("s1b0_17A6_2026-11-14", "expected_s1b0.json")
        result = s1b0_judge.judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, planned)
        self.assertEqual(result["far_deltas"], {"1": list(range(11))})
        self.assertEqual(sorted({(r["far"], r["frames"], r["far_read_back"]) for r in result["records"]}),
                         [("0x00000b98", 1, "0x00000b9a"), ("0x00000b98", 3, "0x00000b9c"), ("0x00000b99", 1, "0x00000b9b")])

    def test_what_the_register_held_after_each_kind_of_read_on_the_board(self) -> None:
        raw, planned = load("s1b0b_17A6_2026-11-14", "expected_s1b0b.json")
        result = s1b0b_judge.judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, planned)
        self.assertEqual(result["steps_by_words"], {"0": [0], "101": [1], "202": [2], "303": [3]})
        self.assertIs(result["one_step_per_frame_of_words"], True)
        self.assertEqual(result["reads_without_a_clean_far_value"], [])
        self.assertEqual({(row["far"], row["read"]): row["far_read_back"] for row in result["far_after"] if row["read"] == "the pad alone"},
                         {("0x00000b98", "the pad alone"): "0x00000b99", ("0x00000b99", "the pad alone"): "0x00000b9a",
                          ("0x00000b9a", "the pad alone"): "0x00000b9b"})

    def test_the_two_stopped_walks_are_judged_as_what_they_were(self) -> None:
        """S1b.1, 2026-11-14: both runs stopped by the prober on a receive-FIFO overflow. The stored results must keep
        failing for exactly that reason, whatever is later changed in the judge."""
        import s1b1_judge
        for run, sha, frames, record, far in (("run1_recovered", "efd5bbe6cb809b2520b12a03ad9260abebc759da83fbf1c9f2ac1e17684e538d", 26, 55, "0x00000b9a"),
                                              ("run2_recovered", "868048b6ba389bbb6152c0e508ab4bfee39154ed82f6cce0ca3b62b844a5fe3d", 7, 16, "0x00000b87")):
            with self.subTest(run=run):
                d = ROOT / "evidence" / "s1b1_17A6_2026-11-14"
                raw = (d / run / "result.bin").read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), sha)
                planned = [int(w, 16) for w in json.loads((d / "expected_s1b1.json").read_text())["params"]]
                v = s1b1_judge.judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, planned)
                self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["the run did not complete: status 0x221", "1 anomalous read(s)"]))
                self.assertEqual((v["frames_walked"], v["passes"][0]["ended"]), (frames, "not ended"))
                last = v["records"][record]
                self.assertEqual((last["far"], last["read"], last["code"], last["int_sts"][1], last["survivors"]), (far, "content read", "0x21", "50070004", 10))
                self.assertEqual([(int(s["far"], 16), int(s["next"], 16)) for s in v["walk"]], [(0xB80 + k, 0xB81 + k) for k in range(frames)])

    def test_the_diagnostic_series_of_2026_11_15_is_what_its_summary_says(self) -> None:
        """18 runs: the summary is made again from the stored results (each judged again, each held by its hash in the
        summary), and the finding is read from it — overflows only where the polling variable lay at 24 modulo 32."""
        import importlib.util
        d = ROOT / "evidence" / "dx_17A6_2026-11-15"
        spec = importlib.util.spec_from_file_location("dx_summarize", d / "summarize.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        made, stored = mod.summary(), json.loads((d / "summary.json").read_text())
        self.assertEqual(made, stored)
        self.assertEqual(hashlib.sha256((d / "summary.json").read_bytes()).hexdigest(), DX_SUMMARY_SHA256)
        runs = {r["run"]: r for r in stored["runs"]}
        self.assertEqual(len(runs), 18)
        self.assertTrue(all(r["problems_other_than_expected"] == [] and r["card_verified"] for r in runs.values()))
        self.assertEqual({name: "".join("o" if runs[f"{name}_run{k:02d}"]["stopped"] else "." for k in (1, 2, 3)) for name in mod.SETS},
                         {"dxw0": "oo.", "dxs0": "...", "dxs18": "oo.", "dxs10": "ooo", "dxw6": "...", "dxw8": ".oo"})
        self.assertEqual([runs[f"dxw6_run{k:02d}"]["verdict"] for k in (1, 2, 3)], ["PASS"] * 3)
        self.assertTrue(all(r["stopped"]["code"] == "0x21" and r["stopped"]["int_sts"][1] == "50070004" for r in runs.values() if r["stopped"]))
        self.assertEqual({k: (v["reads"], v["overflows"]) for k, v in stored["by_address_mod_32"].items()}, {"24": (728, 9), "0": (504, 0)})

    def test_the_series_of_the_three_waits_is_what_its_summary_says(self) -> None:
        """18 runs, 2026-11-15: the summary is made again from the stored results, and the finding is read from it — at
        the stack positions that had overflowed, the original wait overflows and the two that store nothing do not."""
        import importlib.util
        d = ROOT / "evidence" / "quiet_17A6_2026-11-15"
        spec = importlib.util.spec_from_file_location("quiet_summarize", d / "summarize.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        made, stored = mod.summary(), json.loads((d / "summary.json").read_text())
        self.assertEqual(made, stored)
        self.assertEqual(hashlib.sha256((d / "summary.json").read_bytes()).hexdigest(), QUIET_SUMMARY_SHA256)
        runs = {r["run"]: r for r in stored["runs"]}
        self.assertEqual(len(runs), 18)
        self.assertTrue(all(r["problems_other_than_expected"] == [] and r["card_verified"] for r in runs.values()))
        self.assertEqual({name: "".join("o" if runs[f"{name}_run{k:02d}"]["stopped"] else "." for k in (1, 2, 3)) for name in mod.SETS},
                         {"dxs10": "o..", "dxs10n": "...", "dxs10r": "...", "dxw0": "ooo", "dxw0n": "...", "dxw0r": "..."})
        self.assertEqual([runs[f"{name}_run{k:02d}"]["verdict"] for name in ("dxw0n", "dxw0r") for k in (1, 2, 3)], ["PASS"] * 6)
        self.assertEqual({(r["run"][:-6], r["wait"]) for r in runs.values()},
                         {("dxs10", "as before"), ("dxs10n", "no stores"), ("dxs10r", "no stack"), ("dxw0", "as before"), ("dxw0n", "no stores"), ("dxw0r", "no stack")})
        self.assertEqual({w: (v["24"]["reads"], v["24"]["overflows"]) for w, v in stored["by_wait_and_address_mod_32"].items()},
                         {"as before": (297, 4), "no stores": (510, 0), "no stack": (510, 0)})

    def test_the_walk_of_the_column_with_the_quiet_wait(self) -> None:
        """S1b.1, 2026-11-15: the stored result is the file that came back, the judge as it is now passes it and finds
        the column the board named; the grader's stored word is what it says of that verdict's own content."""
        d = ROOT / "evidence" / "s1b1r_17A6_2026-11-15"
        raw = (d / "run1" / "result.bin").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "08e7f4eb7bc599e73b779a62b90bbe98ad86b5a40ad839305f8279dae9e83366")
        planned = [int(w, 16) for w in json.loads((d / "expected_s1b1r.json").read_text())["params"]]
        self.assertEqual(planned[15], 2 << 8)
        words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
        v = s1b1_judge.judge(words, KNOWN, planned)
        self.assertEqual((v["verdict"], v["problems"], v["frames_walked"], len(v["records"])), ("PASS", [], 36, 164))
        self.assertEqual(v["passes"], [{"frames": 36, "ended": "the device named an address outside the envelope", "last_address_named": "0x00000c00"}] * 2)
        self.assertEqual([(int(s["far"], 16), int(s["next"], 16)) for s in v["walk"]], [(0xB80 + k, 0xB81 + k) for k in range(35)] + [(0xBA3, 0xC00)])
        self.assertEqual((v["frames_without_a_second_path"], v["known_frames_not_reached"], len({s["frame_sha256"] for s in v["walk"]})), ([], [], 36))
        self.assertEqual(v["params"]["polling_loop"], s1b1_judge.POLLING[2])
        self.assertTrue(all(not p["interface_failures"] for p in v["polling_variable"].values()))
        self.assertEqual(v, json.loads((d / "run1" / "verdict.json").read_text()), "the verdict stored with the run is the one the judge gives now")
        g = json.loads((d / "grade.json").read_text())
        self.assertEqual((g["judge_verdict"], g["differs"], g["not_compared"], len(g["agrees"]), g["database_frame_count"]), ("PASS", [], [], 3, 36))
        self.assertEqual(g["column_walked"], {"block_type": 0, "half": "top", "row": 0, "column": 23})
        words[len(words) // 2] ^= 1
        self.assertNotEqual(s1b1_judge.judge(words, KNOWN, planned)["verdict"], "PASS")

    def test_the_chain_along_the_row_as_it_was_stored(self) -> None:
        """S1b.2, 2026-11-15: the 31 stored runs, each judged again from its raw words by the chain as it is now. Thirty
        are accepted; the 31st was stopped by the prober at the end of the row and the chain is halted there. The
        summary and the chain's state stored with the runs are what the programs give now."""
        import s1b2_chain, s1b2_row
        d = ROOT / "evidence" / "s1b2_17A6_2026-11-15"
        base = [int(w, 16) for w in json.loads((d / "expected_s1b2.json").read_text())["params"]]
        self.assertEqual((base[3], base[4], base[5], base[12], base[15], base[16]), (0, 0x1FFFF, 0xB99, 64, 2 << 8, 0))
        a = s1b2_chain.assess(d, base, KNOWN)
        self.assertEqual((a["state"], len(a["runs"]), [r["decision"] for r in a["runs"]]), ("halted", 31, ["go on"] * 30 + ["halt"]))
        self.assertEqual(s1b2_chain.brief(a), json.loads((d / "chain.json").read_text()))
        self.assertEqual(len(a["why"]), 2)
        self.assertIn("after the frame at 0x00001ba9 the register held 0x00400000, but the device names 0x00001ba9 after 0x00001ba9", a["why"][1])
        self.assertIn("status 0x800", a["why"][1])
        self.assertEqual([(r["frames"], r["ended"]) for r in a["runs"][:30]], [(64, s1b2_chain.LIMIT)] * 30)
        self.assertEqual((a["runs"][0]["first"], a["runs"][29]["last"], a["runs"][29]["named_after_the_last"]), ("0x00000000", "0x00001b80", "0x00001b81"))
        row = s1b2_row.summarize(a, KNOWN, json.loads((ROOT / "evidence" / "s1b1r_17A6_2026-11-15" / "run1" / "verdict.json").read_text()))
        self.assertEqual(row, json.loads((d / "row.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "row.json").read_bytes()).hexdigest(), "60074f0c3fec866cc86ffb91f6217f1949107bf4814a15c5d1f920ecaa0a85bd")
        self.assertEqual((row["frames"], row["unexpected"], row["end"]["reached"], row["known_frames_not_walked"]), (1891, [], False, []))
        whole = [c for c in row["columns"] if c["walked_whole"]]
        self.assertEqual(([c["column"] for c in whole], sum(c["frames"] for c in whole)), (list(range(55)), 1890))
        self.assertTrue(all(c["minors_are_0_to_n_minus_1"] and c["next_is_minor_0_of_the_column_numbered_one_higher"] for c in whole))
        self.assertEqual(row["columns"][-1]["column"], 55); self.assertFalse(row["columns"][-1]["walked_whole"])
        self.assertEqual(row["column_of_s1b1"], {"frames_there": 36, "of_which_walked_here": 36, "same_frames": True, "same_addresses_named": True, "the_same_column": True})
        # the run that was stopped: what its records say about the end of the row
        last = json.loads((d / "run30" / "verdict.json").read_text())
        self.assertEqual((last["verdict"], last["header"]["status"], last["header"]["anomalies"], last["frames_walked"]), ("FAIL", "0x800", 0, 42))
        self.assertEqual([(r["far"], r["frames"], r["far_read_back"]) for r in last["records"][-4:]],
                         [("0x00001ba8", 0, "0x00001ba9"), ("0x00001ba8", 1, "0x00001ba9"), ("0x00001ba9", 0, "0x00001ba9"), ("0x00001ba9", 1, "0x00400000")])
        for k in range(31):                                  # no overflow and no interface failure anywhere in the chain
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertTrue(all(not p["interface_failures"] for p in v["polling_variable"].values()), k)
        self.assertFalse((d / "grade.json").exists(), "the chain halted: the grader was not run")

    def test_the_two_runs_at_the_end_of_the_row(self) -> None:
        """S1b.2b, 2026-11-16: the two stored runs judged again from their raw words, and the layout made again of
        them and of the stored walk of run 30. Beyond the last address of the row the register stood still once at
        that address and once at 0x00400000; two frames were delivered from beyond, as the owner allowed, and no more."""
        import s1b2_end, s1b2e_judge
        d = ROOT / "evidence" / "s1b2b_17A6_2026-11-16"
        again = {}
        for name, sha, records, frames in (("s1b2e", "f76eda60fddb9b5d0c5dd88e46b336269af69839f8ff991c9e3827b5bd3c8658", 50, 72),
                                           ("s1b2c", "8de52d701dd77006a8a4530242ec43744dc6a04896b7d66abc82f56c2a8d3f82", 30, 84)):
            with self.subTest(run=name):
                raw = (d / name / "result.bin").read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), sha)
                planned = [int(w, 16) for w in json.loads((d / f"expected_{name}.json").read_text())["params"]]
                self.assertEqual((planned[2], planned[3], planned[4], planned[5], planned[8], planned[15]), (5, 0, 0x1FFFF, 0xB99, 0, 2 << 8))
                words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
                v = json.loads(json.dumps(s1b2e_judge.judge(words, KNOWN, planned)))
                self.assertEqual(v, json.loads((d / name / "verdict.json").read_text()))
                self.assertEqual((v["verdict"], v["problems"], v["header"]["records"], v["header"]["anomalies"], v["frames_delivered_without_a_known_answer"]),
                                 ("PASS", [], records, 0, frames))
                self.assertTrue(all(r["code"] == "0x0" for r in v["records"]))
                self.assertTrue(all(not q["interface_failures"] for q in v["polling_variable"].values()))
                words[len(words) // 2] ^= 1
                self.assertNotEqual(s1b2e_judge.judge(words, KNOWN, planned)["verdict"], "PASS")
                again[name] = v
        walk = json.loads((ROOT / "evidence" / "s1b2_17A6_2026-11-15" / "run30" / "verdict.json").read_text())
        out = {"the_end": s1b2_end.end(again["s1b2e"]), "the_column_again": s1b2_end.column(again["s1b2c"], walk, again["s1b2e"])}
        self.assertEqual(out, json.loads((d / "end.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "end.json").read_bytes()).hexdigest(), "2fe7c13fcdd09f65e2e4e79a812bac062767e7f6644a05ad78feceb236b1c7d2")
        end, col = out["the_end"], out["the_column_again"]
        self.assertEqual((end["disagreements"], col["disagreements"]), ([], []))
        self.assertEqual((end["starting_addresses"], end["starting_addresses_one_step_apart"]),
                         (["0x00001ba6", "0x00001ba7", "0x00001ba8", "0x00001ba9"], True))
        self.assertEqual([(q["position"], q["register"], len(q["reached_by"])) for q in end["positions"][1:]],
                         [(1, ["0x00001ba7"], 1), (2, ["0x00001ba8"], 2), (3, ["0x00001ba9"], 3), (4, ["0x00001ba9"], 4),
                          (5, ["0x00400000"], 3), (6, ["0x00400000"], 2), (7, ["0x00400001"], 1)])
        self.assertEqual(end["beyond"]["steps_at_which_the_register_did_not_change"], [1, 3])
        self.assertEqual([(f["steps_beyond"], f["all_zero"], f["ways"]) for f in end["beyond"]["frames_delivered_from_beyond"]], [(1, True, 3), (2, True, 1)])
        self.assertEqual((end["distinct_contents_delivered"], "note_on_content" in end), (1, True))
        self.assertEqual((col["frames_the_walk_delivered"], col["frames_compared"], col["same"], col["addresses_of_the_walk_not_read_again"],
                          col["frames_at_places_the_walk_did_not_reach"], col["distinct_contents"]), (42, 42, 42, [], [], 1))
        self.assertEqual([r["as_the_walk_says"] for r in col["register"]], [True] * 13 + [None])
        self.assertEqual((col["register"][-1]["at"], col["register"][-1]["register_afterwards"]), ("0x00001ba7", ["0x00400000"]))
        self.assertEqual(col["reads_also_made_at_the_end"], [{"at": "0x00001ba7", "steps": 4}])

    def test_the_row_as_closed_from_the_stored_results(self) -> None:
        """Section 32: what s1b2_closed.py makes of the stored summary of the chain, the stored walk of run 30 and the
        two stored runs of S1b.2b. No database is read. The chain's 55 columns are as they were; the 56th has the 42
        frames of the walk, each read again by the second path; the address after the row is the first the register
        showed other than the last frame's own."""
        import s1b2_closed
        a, b = ROOT / "evidence" / "s1b2_17A6_2026-11-15", ROOT / "evidence" / "s1b2b_17A6_2026-11-16"
        row = json.loads((a / "row.json").read_text())
        given = [row] + [json.loads(f.read_text()) for f in (a / "run30" / "verdict.json", b / "s1b2c" / "verdict.json", b / "s1b2e" / "verdict.json")]
        out = s1b2_closed.close(*given)
        self.assertNotIn("refused", out)
        self.assertEqual(out["closed"]["rules"], {"1a": True, "1b": True, "1c": True, "2": True, "3": True, "4": True})
        self.assertEqual((out["chain"], out["columns"][:55], out["addresses"][:1891], out["unexpected"]), (row["chain"], row["columns"][:55], row["addresses"], []))
        self.assertEqual((out["frames"], len(out["columns"]), out["frames_per_column"][55], all(c["walked_whole"] for c in out["columns"])), (1932, 56, [55, 42], True))
        self.assertEqual((out["columns"][55]["first"], out["columns"][55]["last"], out["columns"][55]["minors_are_0_to_n_minus_1"]), ("0x00001b80", "0x00001ba9", True))
        self.assertEqual((out["end"]["reached"], out["end"]["last_frame"], out["end"]["named_after_the_last_frame"]), (True, "0x00001ba9", "0x00400000"))
        self.assertEqual((out["end"]["the_register_stood_still"]["steps_before_that_address"], out["end"]["the_register_stood_still"]["at_steps_beyond_the_last_frame"]), (1, [1, 3]))
        self.assertEqual(out["end"]["frames_delivered_from_beyond_the_last_frame"], [{"steps_beyond": 1, "all_zero": True}, {"steps_beyond": 2, "all_zero": True}])
        self.assertEqual((out["closed"]["frames_added"], out["closed"]["frames_read_again"], out["closed"]["of_which_the_same"], out["closed"]["distinct_contents_among_them"]), (41, 42, 42, 1))
        stored = b / "row_closed.json"                       # written and committed before the grader was run; held here as it was
        self.assertEqual(out, json.loads(stored.read_text()))
        self.assertEqual(hashlib.sha256(stored.read_bytes()).hexdigest(), "d8457ed86e16648eeb5b042021f71dbcde8af8273f644c3e23652b9cf4c7de59")
        swapped = s1b2_closed.close(given[0], given[1], given[3], given[2])       # the two runs of S1b.2b given in each other's place
        self.assertIn("refused", swapped)
        # the grader's stored word (run once, after row_closed.json was committed) is about that summary: the database is not read here
        g = json.loads((b / "grade.json").read_text())
        self.assertEqual(hashlib.sha256((b / "grade.json").read_bytes()).hexdigest(), "6ecfc55f220827eda8403785321b57f0ec6a6e7970585b4ebb59bf0f49b59887")
        self.assertEqual((g["chain"], g["differs"], len(g["agrees"]), len(g["not_compared"]), g["row_walked"]), ("halted", [], 4, 2, {"block_type": 0, "half": "top", "row": 0}))
        self.assertIn("the chain itself halted", g["summary_closed_by"])
        self.assertEqual([[c["column"], c["walked"]] for c in g["columns"]], out["frames_per_column"])
        self.assertTrue(all(c["walked"] == c["database"] and c["walked_whole"] for c in g["columns"]))
        self.assertFalse((a / "grade.json").exists(), "the chain's own summary, halted, was never graded")

    def test_the_run_across_the_end_of_the_row(self) -> None:
        """S1b.3a, 2026-11-17: the stored run judged again from its raw words, and held again against the stored row.
        With one standstill allowed the walk crossed the end of the row at 0x1ba9 and went on at 0x00400000, where the
        pad alone names the next number; 22 frames of the bottom half, each read twice and in a read of three."""
        import s1b2_judge, s1b3a_seam
        d = ROOT / "evidence" / "s1b3a_17A6_2026-11-17"
        raw = (d / "run" / "result.bin").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "e35a57e1f4c9c997b71ef4ef079a7eb0e27e20bc7044236b7a70cce88faf5dda")
        self.assertEqual(hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), "fdc4f07fa71db7ff23d6e64f8a3168bc055ca7ee402c37709d34fd69270e9452")
        planned = [int(w, 16) for w in json.loads((d / "expected_s1b3a.json").read_text())["params"]]
        self.assertEqual((planned[2], planned[3], planned[4], planned[5], planned[7], planned[10], planned[12], planned[15], planned[16]),
                         (4, 0, 0x007FFFFF, 0xB99, 2, 1, 64, 2 << 8, 0x1B80))
        words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
        v = json.loads(json.dumps(s1b2_judge.judge(words, KNOWN, planned)))
        self.assertEqual(v, json.loads((d / "run" / "verdict.json").read_text()))
        self.assertEqual((v["verdict"], v["problems"], v["header"]["status"], v["header"]["records"], v["header"]["anomalies"]), ("PASS", [], "0x1", 292, 0))
        self.assertEqual(v["passes"], [{"frames": 64, "ended": "the limit of frames was reached", "last_address_named": "0x00400016"}] * 2)
        self.assertEqual([int(s["far"], 16) for s in v["walk"]], list(range(0x1B80, 0x1BAA)) + list(range(0x00400000, 0x00400016)))
        self.assertEqual([int(s["next"], 16) for s in v["walk"]], list(range(0x1B81, 0x1BAA)) + list(range(0x00400000, 0x00400017)))
        self.assertEqual(v["standstills"], [{"at": "0x00001ba9", "register_after_the_pad_alone": "0x00001ba9", "register_after_the_frame": "0x00400000"}])
        self.assertEqual((v["pieces"], v["frames_without_a_second_path"], [s["far"] for s in v["walk"] if s.get("stood_still")]), ([42, 22], [], ["0x00001ba9"]))
        self.assertEqual(v["walk"][42], {"far": "0x00400000", "next": "0x00400001", "register_after_the_frame": "0x00400002", "frame_sha256": v["walk"][0]["frame_sha256"]})
        self.assertEqual(len({s["frame_sha256"] for s in v["walk"]}), 1, "every one of the 64 frames is the same content (all zero)")
        self.assertTrue(all(not q["interface_failures"] for q in v["polling_variable"].values()))
        several = [(r["far"], r["frames"], r["far_read_back"]) for r in v["records"] if r["read"] == "read of several frames"]
        self.assertEqual((len(several), several[13], several[14]), (22, ("0x00001ba7", 3, "0x00400000"), ("0x00400000", 3, "0x00400004")))
        words[len(words) // 2] ^= 1
        self.assertNotEqual(s1b2_judge.judge(words, KNOWN, planned)["verdict"], "PASS")
        # held against the stored row
        row = json.loads((ROOT / "evidence" / "s1b2b_17A6_2026-11-16" / "row_closed.json").read_text())
        out = s1b3a_seam.against(v, row)
        self.assertEqual(out, json.loads((d / "seam.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "seam.json").read_bytes()).hexdigest(), "222162b8dfa0b5f2f6383a994effea6b1a30221d12c1236e062ada873dd8bb0e")
        self.assertEqual((out["disagreements"], out["addresses_in_both"], out["same_frames"]), ([], 42, 42))
        self.assertEqual(out["addresses_the_stored_row_does_not_have"], {"count": 22, "first": "0x00400000", "last": "0x00400015", "standstills_among_them": []})
        self.assertFalse((d / "grade.json").exists(), "the grader is not run in this step")

    def test_the_chain_over_block_type_0_as_it_was_stored(self) -> None:
        """S1b.3. 2026-11-17: 51 runs accepted; the 52nd ran on the board and reported done, but its result header came
        back over the console with characters missing, nothing of it was stored, and the chain halted there.
        2026-11-18, with the owner's word: what the halt left — that run's directory, the driver's file for it, the
        chain's state, the summary over rows and the comparison of the first row — was moved as it was into
        `halted_at_run51`, which the chain lists as set aside. The chain stands at 51 accepted runs, each judged again
        here from its raw words, and plans its 52nd from the last frame of run 50."""
        import s1b2_chain, s1b3_rows, s1b3_top
        d = ROOT / "evidence" / "s1b3_17A6_2026-11-17"
        h = d / "halted_at_run51"
        base = [int(w, 16) for w in json.loads((d / "expected_s1b3.json").read_text())["params"]]
        self.assertEqual((base[3], base[4], base[5], base[10], base[12], base[15], base[16]), (0, 0x007FFFFF, 0xB99, 1, 64, 2 << 8, 0))
        self.assertEqual(hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), "fdc4f07fa71db7ff23d6e64f8a3168bc055ca7ee402c37709d34fd69270e9452")
        a = s1b2_chain.assess(d, base, KNOWN, s1b2_chain.BOUNDS["s1b3"], "s1b3")
        first = a["runs"][:51]                               # the runs of 2026-11-17; what was added later is not looked at in this test
        self.assertEqual(([r["decision"] for r in first], a["set_aside"]), (["go on"] * 51, ["halted_at_run51"]))
        self.assertEqual([(r["frames"], r["ended"]) for r in first], [(64, s1b2_chain.LIMIT)] * 51)
        self.assertEqual((first[30]["first"], first[30]["last"], first[50]["last"], first[50]["named_after_the_last"]),
                         ("0x00001b80", "0x00400015", "0x00401283", "0x00401284"))
        self.assertEqual([s["far"] for r in first for s in r["walk"] if s.get("stood_still")], ["0x00001ba9"], "one standstill, met by one run")
        for k in range(51):                                  # no overflow and no interface failure anywhere in these runs
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertTrue(all(not p["interface_failures"] for p in v["polling_variable"].values()), k)
        # ---- the halt, as it was stored then and is kept now
        was = json.loads((h / "chain.json").read_text())
        self.assertEqual(hashlib.sha256((h / "chain.json").read_bytes()).hexdigest(), "e2466a595f432ca0e4e971aa67ce2864cf8e016ae80c05041a02604d30cadcf2")
        self.assertEqual((was["state"], len(was["runs"]), was["set_aside"]), ("halted", 52, []))
        self.assertEqual(was["why"], ["run51: the run script stopped: the result header could not be read",
                                      "run51: the run script's verdict is FAIL: ['the result header could not be read']",
                                      "run51: the card copy was not verified", "run51: there is no stored result"])
        self.assertEqual(was["runs"][:51], s1b2_chain.brief(a)["runs"][:51], "the 51 runs accepted then are the 51 as they are judged now")
        rec = json.loads((h / "run51" / "run.json").read_text())   # its console lines say the prober finished; no result was stored
        self.assertEqual((rec["went"], rec["return_code"], rec["console"][1], rec["stop"]),
                         (True, "0x0", "SM4 end status=00000001 records=00000124 anomalies=00000000 words=000223c0", "the result header could not be read"))
        self.assertEqual(sorted(p.name for p in (h / "run51").iterdir()), ["console.log", "header.bin", "run.json"])
        # the summary over rows made at the halt: what the programs give now for those 51 runs, but for the chain's state
        halted = dict(a, runs=first + [was["runs"][51]], state="halted", why=was["why"], set_aside=[])
        rows = json.loads(json.dumps(s1b3_rows.summarize(halted, KNOWN)))
        self.assertEqual(rows, json.loads((h / "rows.json").read_text()))
        self.assertEqual(hashlib.sha256((h / "rows.json").read_bytes()).hexdigest(), "dcf466c618757d318e419b539812350ce5b1e19607680b07522ad595697c873c")
        self.assertEqual((rows["frames"], rows["unexpected"], rows["frames_per_row"], rows["end"]["reached"], rows["known_frames_not_walked"]),
                         (3214, [], [[0, "top", 0, 1932], [0, "bottom", 0, 1282]], False, []))
        self.assertEqual([(r["walked_whole"], r["ended_by"], len(r["columns"])) for r in rows["rows"]], [(True, "the register stood still", 56), (False, "not ended", 38)])
        self.assertEqual(rows["standstills"], [{"after": "0x00001ba9", "named": "0x00400000"}])
        self.assertEqual((rows["rows"][1]["frames_per_column"][-1], all(c["walked_whole"] for c in rows["rows"][1]["columns"][:-1])), ([37, 4], True))
        # the first row against the row stored before
        stored = json.loads((ROOT / "evidence" / "s1b2b_17A6_2026-11-16" / "row_closed.json").read_text())
        top = s1b3_top.against(rows, stored)
        self.assertEqual(top, json.loads((h / "top.json").read_text()))
        self.assertEqual(hashlib.sha256((h / "top.json").read_bytes()).hexdigest(), "5b9e07ba997e2040951b909d08cb88208ea652cce7cd12d2c5942d4659d51939")
        self.assertEqual((top["disagreements"], top["addresses_in_both"], top["same_frames"], top["same_address_named"], top["frames_not_all_zero"], top["columns"]),
                         ([], 1932, 1932, 1932, 178, 56))
        self.assertFalse((h / "grade.json").exists(), "the chain halted: nothing was graded then")

    def test_the_chain_over_block_type_0_as_it_stands(self) -> None:
        """2026-11-18: taken up again from `0x00401283` with the run script that asks again for a reply that is not whole
        (it never had to). Eleven more runs; the 62nd stood still at `0x00401ba9` and was then told `0x00800000`,
        which is outside the envelope: the chain is complete. Every run is judged again here from its raw words."""
        import s1b2_chain
        d = ROOT / "evidence" / "s1b3_17A6_2026-11-17"
        base = [int(w, 16) for w in json.loads((d / "expected_s1b3.json").read_text())["params"]]
        a = s1b2_chain.assess(d, base, KNOWN, s1b2_chain.BOUNDS["s1b3"], "s1b3")
        self.assertEqual((a["state"], len(a["runs"]), a["named_after_the_last_frame"], a["set_aside"]), ("complete", 62, "0x00800000", ["halted_at_run51"]))
        self.assertEqual([r["decision"] for r in a["runs"]], ["go on"] * 61 + ["complete"])
        self.assertEqual(s1b2_chain.brief(a), json.loads((d / "chain.json").read_text()))
        self.assertEqual((a["runs"][51]["first"], a["runs"][61]["frames"], a["runs"][61]["last"]), ("0x00401283", 21, "0x00401ba9"))
        self.assertEqual([(r["dir"], s["far"], s["next"]) for r in a["runs"] for s in r["walk"] if s.get("stood_still")],
                         [("run30", "0x00001ba9", "0x00400000"), ("run61", "0x00401ba9", "0x00800000")], "two standstills, each met by one run")
        for k in range(51, 62):                              # the runs of this day: nothing asked twice but pieces, no overflow, no interface failure
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], v["header"]["anomalies"]), ("PASS", [], [], 0), k)
            self.assertTrue(all(not p["interface_failures"] for p in v["polling_variable"].values()), k)
        # ---- the summary over rows: what the program gives now, and the file committed before anything was compared
        import s1b3_rows, s1b3_top
        rows = json.loads(json.dumps(s1b3_rows.summarize(a, KNOWN)))
        self.assertEqual(rows, json.loads((d / "rows.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "rows.json").read_bytes()).hexdigest(), "16c1d2391a8f93e4ae5a32e2c52a70985dea82684d9f1da3503f6ecbceabc823")
        self.assertEqual((rows["frames"], rows["unexpected"], rows["frames_per_row"], rows["known_frames_not_walked"]),
                         (3864, [], [[0, "top", 0, 1932], [0, "bottom", 0, 1932]], []))
        self.assertEqual([(r["walked_whole"], r["ended_by"], len(r["columns"]), r["first"], r["last"], r["named_after_the_last_frame"]) for r in rows["rows"]],
                         [(True, "the register stood still", 56, "0x00000000", "0x00001ba9", "0x00400000"),
                          (True, "the register stood still", 56, "0x00400000", "0x00401ba9", "0x00800000")])
        self.assertEqual([n for _, n in rows["rows"][0]["frames_per_column"]], [n for _, n in rows["rows"][1]["frames_per_column"]], "column for column the two rows are as long")
        self.assertTrue(all(c["walked_whole"] and c["minors_are_0_to_n_minus_1"] for r in rows["rows"] for c in r["columns"]))
        self.assertEqual(rows["standstills"], [{"after": "0x00001ba9", "named": "0x00400000"}, {"after": "0x00401ba9", "named": "0x00800000"}])
        self.assertEqual((rows["end"]["reached"], rows["end"]["last_frame"], rows["end"]["named_after_the_last_frame"], rows["end"]["after_a_standstill"]),
                         (True, "0x00401ba9", "0x00800000", True))
        zero = hashlib.sha256(bytes(404)).hexdigest()        # a frame of 101 words, all zero
        not_zero = [sum(1 for s in rows["addresses"] if int(r["first"], 16) <= int(s["far"], 16) <= int(r["last"], 16) and s["frame_sha256"] != zero) for r in rows["rows"]]
        self.assertEqual(not_zero, [178, 250])
        # ---- the first row against the row stored before
        stored = json.loads((ROOT / "evidence" / "s1b2b_17A6_2026-11-16" / "row_closed.json").read_text())
        top = s1b3_top.against(rows, stored)
        self.assertEqual(top, json.loads((d / "top.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "top.json").read_bytes()).hexdigest(), "e71a717ef7708655db164113fad7aedd015bd918427d4655d36491b831db37ec")
        self.assertEqual((top["chain"], top["disagreements"], top["addresses_in_both"], top["same_frames"], top["same_address_named"], top["columns"]),
                         ("complete", [], 1932, 1932, 1932, 56))
        # ---- the grader's stored word (run once, after rows.json and top.json were committed): the database is not read here
        g = json.loads((d / "grade.json").read_text())
        self.assertEqual(hashlib.sha256((d / "grade.json").read_bytes()).hexdigest(), "732c389a4ae138e6a1a8b8dc2d2aa9ce7afac58c7bc969c3fe8ab3471b297148")
        self.assertEqual((g["chain"], g["differs"], len(g["agrees"]), len(g["not_compared"]), len(g["rows"])), ("complete", [], 4, 1, 2))
        self.assertEqual([(r["frames"], r["walked_whole"], r["differs"], len(r["columns"])) for r in g["rows"]], [(1932, True, [], 56)] * 2)
        self.assertIn("the chain found 3864, the database's columns add up to 3864", g["agrees"][2])
        self.assertIn("0x00800000", g["agrees"][3])

    def test_the_run_into_block_type_1(self) -> None:
        """S1b.4a, 2026-11-18: one run of the walk from `0x00800000`, the address the device named after the last frame
        of block type 0. Judged again here from its raw words against the set kept with it; the layout is what the
        program gives now."""
        import s1b2_judge, s1b4a_layout
        d = ROOT / "evidence" / "s1b4a_17A6_2026-11-18"
        raw = (d / "run" / "result.bin").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "77fde8f5ff02ae2af329ac5d698d7a96e305a44139b983c9c290aba1f0c3df51")
        self.assertEqual(hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), "fdc4f07fa71db7ff23d6e64f8a3168bc055ca7ee402c37709d34fd69270e9452")
        planned = [int(w, 16) for w in json.loads((d / "expected_s1b4a.json").read_text())["params"]]
        self.assertEqual((planned[3], planned[4], planned[5], planned[10], planned[12], planned[16]), (0, 0x00FFFFFF, 0xB99, 1, 64, 0x00800000))
        v = s1b2_judge.judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, planned)
        self.assertEqual(v, json.loads((d / "run" / "verdict.json").read_text()))
        self.assertEqual((v["verdict"], v["problems"], v["header"]["status"], v["header"]["records"], v["header"]["anomalies"]), ("PASS", [], "0x1", 292, 0))
        self.assertEqual([int(s["far"], 16) for s in v["walk"]], list(range(0x00800000, 0x00800040)), "64 addresses, each the one named after the one before")
        self.assertEqual(v["passes"], [{"frames": 64, "ended": "the limit of frames was reached", "last_address_named": "0x00800040"}] * 2)
        self.assertEqual((v["standstills"], v["frames_without_a_second_path"]), ([], []))
        self.assertTrue(all(not p["interface_failures"] for p in v["polling_variable"].values()))
        rec = json.loads((d / "run" / "run.json").read_text())
        self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"]), ("PASS", [], [], True, "50033004"))
        out = s1b4a_layout.layout(v)
        self.assertEqual(out, json.loads((d / "layout.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "layout.json").read_bytes()).hexdigest(), "f57d487ab143ec8dc2b5abb83321fd8ab79eb36b39b74fa36c8e841386de64cc")
        self.assertEqual((out["block_types"], out["frames_per_row"], out["rows"][0]["frames_per_column"], out["unexpected"], out["end"]["reached"]),
                         ([1], [[1, "top", 0, 64]], [[0, 64]], [], False))
        self.assertEqual((out["content"]["frames_not_all_zero"], out["content"]["distinct_contents"]), (0, 1), "every frame all zero: the list rests on the register")
        self.assertFalse((d / "grade.json").exists(), "one run is not a list: nothing was graded")

    def test_the_chain_over_block_type_1(self) -> None:
        """S1b.4, 2026-11-18: 21 runs from `0x00800000`; the 21st stood still at `0x00c0027f` and was then told
        `0x01000000`, which is outside the envelope: the chain is complete. Every run is judged again here from its raw
        words against the set kept with the runs; the summary and the comparison are what the programs give now."""
        import s1b2_chain, s1b3_rows, s1b4_first
        d = ROOT / "evidence" / "s1b4_17A6_2026-11-18"
        expected = json.loads((d / "expected_s1b4.json").read_text())
        self.assertEqual(hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), expected["image_sha256"])
        base = [int(w, 16) for w in expected["params"]]
        a = s1b2_chain.assess(d, base, KNOWN, s1b2_chain.BOUNDS["s1b4"], "s1b4")
        self.assertEqual((a["state"], len(a["runs"]), a["named_after_the_last_frame"], a["set_aside"]), ("complete", 21, "0x01000000", []))
        self.assertEqual([r["decision"] for r in a["runs"]], ["go on"] * 20 + ["complete"])
        self.assertEqual(s1b2_chain.brief(a), json.loads((d / "chain.json").read_text()))
        self.assertEqual((a["runs"][0]["first"], a["runs"][20]["frames"], a["runs"][20]["last"]), ("0x00800000", 20, "0x00c0027f"))
        self.assertEqual([(r["dir"], s["far"], s["next"]) for r in a["runs"] for s in r["walk"] if s.get("stood_still")],
                         [("run10", "0x0080027f", "0x00c00000"), ("run20", "0x00c0027f", "0x01000000")], "two standstills, each met by one run")
        # ---- the summary over rows, and the file committed before anything was compared
        rows = json.loads(json.dumps(s1b3_rows.summarize(a, KNOWN)))
        self.assertEqual(rows, json.loads((d / "rows.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "rows.json").read_bytes()).hexdigest(), "d02a372bb120c33254e0f2deab96db24b7a8745f8b36d13383b21430530b222f")
        self.assertEqual((rows["frames"], rows["unexpected"], rows["frames_per_row"]), (1280, [], [[1, "top", 0, 640], [1, "bottom", 0, 640]]))
        self.assertEqual([(r["walked_whole"], r["ended_by"], r["first"], r["last"], r["named_after_the_last_frame"], [n for _, n in r["frames_per_column"]]) for r in rows["rows"]],
                         [(True, "the register stood still", "0x00800000", "0x0080027f", "0x00c00000", [128] * 5),
                          (True, "the register stood still", "0x00c00000", "0x00c0027f", "0x01000000", [128] * 5)])
        self.assertTrue(all(c["walked_whole"] and c["minors_are_0_to_n_minus_1"] for r in rows["rows"] for c in r["columns"]))
        self.assertEqual((rows["end"]["reached"], rows["end"]["named_after_the_last_frame"], rows["end"]["that_address"]["block_type"]), (True, "0x01000000", 2))
        self.assertEqual(rows["known_frames_walked"], [], "the frames with a known answer lie below the set's first address")
        # ---- the stored run of S1b.4a against the chain's list
        first = s1b4_first.against(rows, json.loads((ROOT / "evidence" / "s1b4a_17A6_2026-11-18" / "run" / "verdict.json").read_text()))
        self.assertEqual(first, json.loads((d / "first_run_against_s1b4a.json").read_text()))
        self.assertEqual((first["disagreements"], first["of_which_in_the_chain"], first["same_frames"], first["same_address_named"]), ([], 64, 64, 64))
        # ---- seen and not explained (RESULT.md): the content of columns 2 to 4, and bit 5 of the status register
        zero = hashlib.sha256(bytes(404)).hexdigest()
        ten = hashlib.sha256(b"".join(struct.pack(">I", 0x00020000 if k in (4, 14, 24, 34, 44, 55, 65, 75, 85, 95) else 0) for k in range(101))).hexdigest()
        column = lambda far: int(far, 16) >> 7 & 0x3FF     # noqa: E731  (UG470: bits 16..7 of the address word)
        self.assertEqual({(column(s["far"]) >= 2, s["frame_sha256"]) for s in rows["addresses"]}, {(False, zero), (True, ten)})
        self.assertEqual(sum(1 for s in rows["addresses"] if s["frame_sha256"] == ten), 768)
        for k in range(21):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], v["header"]["anomalies"]), ("PASS", [], [], 0), k)
            self.assertTrue(all(not p["interface_failures"] for p in v["polling_variable"].values()), k)
            # the status words of each record, in order: bit 5 shows from the first read of a frame in columns 2 to 4 on, never before
            seen, reached = False, False
            for r in v["records"]:
                words = [int(x, 16) for x in r["int_sts"]]
                if r["kind"] == "target" and r["frames"] and column(r["far"]) >= 2 and int(r["far"], 16) >> 23 == 1:
                    reached = True
                self.assertTrue(reached or not any(w & 0x20 for w in words), (k, r["far"]))
                seen = seen or any(w & 0x20 for w in words)
                if reached:
                    self.assertTrue(words[-1] & 0x20, (k, r["far"]))
            self.assertEqual((seen, rec["int_sts_afterwards"]), (reached, "50033024" if reached else "50033004"), k)
            self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear: the PS takes no action on that bit")
        self.assertEqual([k for k in range(21) if json.loads((d / f"run{k:02d}" / "run.json").read_text())["int_sts_afterwards"] == "50033024"],
                         [4, 5, 6, 7, 8, 9, 10, 14, 15, 16, 17, 18, 19, 20])
        # ---- the grader's stored word (run once, after the record of the chain was committed): the database is not read here
        g = json.loads((d / "grade.json").read_text())
        self.assertEqual(hashlib.sha256((d / "grade.json").read_bytes()).hexdigest(), "3e70bb861bce222fc270585918f994cc14330a7d156f9a29c56e19a2a92c9892")
        self.assertEqual((g["chain"], g["differs"], len(g["agrees"]), len(g["not_compared"]), len(g["rows"])), ("complete", [], 3, 2, 2))
        self.assertEqual([(r["frames"], r["walked_whole"], r["differs"], len(r["columns"])) for r in g["rows"]], [(640, True, [], 5)] * 2)
        self.assertIn("the chain found 1280, the database's columns add up to 1280", g["agrees"][2])

    def test_the_look_at_ps_registers(self) -> None:
        """2026-11-19: ps_look.py once. The board had been started anew, so the status had neither PCFG_DONE nor bit 5
        and nothing was written; the dumps were read. What the record says of the values is held here."""
        import ps_look
        d = ROOT / "evidence" / "pslook_17A6_2026-11-19"
        rec = json.loads((d / "look.json").read_text())
        self.assertEqual((rec["sent"], rec["clear_sent"], rec["status_before"], rec["status_after"], rec["replies_not_whole"]),
                         ([c for c, _ in ps_look.LOOK] + [ps_look.STATUS], False, "a802000b", [], []))
        self.assertEqual(rec["stopped"], "the status has not both PCFG_DONE and bit 5 set: nothing was written")
        log = (d / "console.log").read_bytes()
        self.assertEqual((log.count(b"<<TX"), log.count(b"<<TX b'md.l "), log.count(b"mw")), (9, 8, 0), "the interrupt and eight dumps; nothing written")
        r = {k: int(v, 16) for k, v in rec["registers"].items()}
        self.assertEqual(len(r), 23)
        self.assertEqual(r["l2cpl310.reg1_control"] & 1, 0, "the level-2 cache is off")
        self.assertEqual({r[f"ddrc.axi_priority_wr_port{k}"] for k in range(4)}, {0x000803FF})
        self.assertEqual({r[f"ddrc.axi_priority_rd_port{k}"] for k in range(4)}, {0x000003FF})
        self.assertEqual((r["slcr.PCAP_CLK_CTRL"] >> 8 & 0x3F, r["slcr.PCAP_CLK_CTRL"] >> 4 & 3, r["slcr.PCAP_CLK_CTRL"] & 1), (8, 0, 1))
        self.assertEqual([r[f"slcr.{n}_PLL_CTRL"] >> 12 & 0x7F for n in ("IO", "ARM", "DDR")], [48, 40, 32])
        self.assertEqual((r["slcr.ARM_CLK_CTRL"] >> 8 & 0x3F, r["slcr.DDR_CLK_CTRL"] >> 26, r["slcr.DDR_CLK_CTRL"] >> 20 & 0x3F), (2, 3, 2))
        self.assertEqual((r["devcfg.CFG"] >> 10 & 3, r["devcfg.CFG"] >> 8 & 3, r["devcfg.CTRL"] >> 8 & 1, r["devcfg.INT_STS"] & 0x24), (1, 1, 0, 0))
        self.assertEqual((r["devcfg.CTRL"], r["devcfg.MCTRL"]), (0x4E00E07F, 0x30800100), "as in the result headers of S1b.4")

    def test_bit_5_of_the_status_cleared_after_a_run(self) -> None:
        """2026-11-19: one run of the set s1b4 from `0x0080013b`, where run 5 of the stored chain began; then, with no
        reset between, ps_look.py: the status with bit 5, the one write, three reads without it."""
        import ps_look, s1a_run, s1b2_judge, status_seen
        d = ROOT / "evidence" / "sbit_17A6_2026-11-19"
        chain = ROOT / "evidence" / "s1b4_17A6_2026-11-18"
        raw = (d / "run" / "result.bin").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "1c4f715e24ff8b9b0a4268445a77616c30c2498ce174550588c312e724174a25")
        exp = s1a_run.with_start("s1b4", json.loads((chain / "expected_s1b4.json").read_text()), 0x0080013B, "the first frame of run05")
        v = s1b2_judge.judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, [int(w, 16) for w in exp["params"]])
        self.assertEqual(v, json.loads((d / "run" / "verdict.json").read_text()))
        self.assertEqual((v["verdict"], v["problems"], v["header"]["records"], v["header"]["anomalies"]), ("PASS", [], 292, 0))
        # ---- the same run as run 5 of the chain: every record, but for how many times a transfer was polled
        was = json.loads((chain / "run05" / "verdict.json").read_text())
        self.assertEqual({k for k in v if v[k] != was[k]}, {"records"})
        self.assertEqual({k for a, b in zip(v["records"], was["records"]) for k in a if a[k] != b[k]}, {"polls"})
        rec = json.loads((d / "run" / "run.json").read_text())
        self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"]), ("PASS", [], [], True, "50033024"))
        # ---- the bit, as the listing has it: from the first read of a frame, to the end
        seen = status_seen.seen(v)
        self.assertEqual(json.loads((d / "status_seen.json").read_text())["by_run"][0]["bits"], seen["bits"])
        (b,) = seen["bits"]
        self.assertEqual((b["bit"], b["first"]["record"], b["first"]["far"], b["first"]["frames"], b["stayed_once_it_showed"], b["in_the_last_word"]),
                         (5, 2, "0x0080013b", 1, True, True))
        # ---- the look straight after it
        look = json.loads((d / "look" / "look.json").read_text())
        self.assertEqual((look["sent"], look["stopped"], look["replies_not_whole"]), (ps_look.commands(), None, []))
        self.assertEqual((look["status_before"], look["clear_sent"], look["status_after"]), ("50033024", True, ["50033004"] * 3))
        log = (d / "look" / "console.log").read_bytes()
        self.assertEqual((log.count(b"<<TX"), log.count(b"<<TX b'mw.l f800700c 00000020\\r'>>"), log.count(b"<<TX b'mw")), (13, 1, 1), "one write, the one meant")
        before = json.loads((ROOT / "evidence" / "pslook_17A6_2026-11-19" / "look.json").read_text())["registers"]
        self.assertEqual({k for k in before if before[k] != look["registers"][k]}, {"devcfg.INT_STS", "devcfg.STATUS"}, "the PL is configured now; nothing else differs")
        import calendar, time
        at = lambda r: calendar.timegm(time.strptime(r["started"], "%Y-%m-%dT%H:%M:%S+0000"))     # noqa: E731
        self.assertLess(at(look) - at(rec), 300, "the look began within five minutes of the run's beginning")

    def test_the_run_into_block_type_2(self) -> None:
        """S1b.5a, 2026-11-19: one run of the walk from `0x01000000`, the address the device named after the last frame
        of block type 1. Judged again here from its raw words against the set kept with it; the layout and the listing
        of status bits are what the programs give now. Nothing was graded: there is nothing to grade against."""
        import s1b2_judge, s1b4a_layout, status_seen
        d = ROOT / "evidence" / "s1b5a_17A6_2026-11-19"
        raw = (d / "run" / "result.bin").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "817a2ada61f5ee7d560519e9fab0bd20f98333f95fc2a4e00e02c60f09c75343")
        self.assertEqual(hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), "fdc4f07fa71db7ff23d6e64f8a3168bc055ca7ee402c37709d34fd69270e9452")
        planned = [int(w, 16) for w in json.loads((d / "expected_s1b5a.json").read_text())["params"]]
        self.assertEqual((planned[3], planned[4], planned[5], planned[10], planned[12], planned[16]), (0, 0x017FFFFF, 0xB99, 1, 64, 0x01000000))
        v = s1b2_judge.judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, planned)
        self.assertEqual(v, json.loads((d / "run" / "verdict.json").read_text()))
        self.assertEqual((v["verdict"], v["problems"], v["header"]["status"], v["header"]["records"], v["header"]["anomalies"]), ("PASS", [], "0x1", 292, 0))
        # ---- the addresses: 56 columns of one frame in the top half, a standstill, 8 in the bottom half, the limit
        top, bottom = [0x01000000 + (c << 7) for c in range(56)], [0x01400000 + (c << 7) for c in range(8)]
        self.assertEqual([int(s["far"], 16) for s in v["walk"]], top + bottom)
        self.assertEqual([int(s["next"], 16) for s in v["walk"]], (top + bottom)[1:] + [0x01400400], "each address is the one named after the one before")
        self.assertEqual(v["passes"], [{"frames": 64, "ended": "the limit of frames was reached", "last_address_named": "0x01400400"}] * 2)
        self.assertEqual(v["standstills"], [{"at": "0x01001b80", "register_after_the_pad_alone": "0x01001b80", "register_after_the_frame": "0x01400000"}])
        self.assertEqual((v["frames_without_a_second_path"], v["most_frames_between_reference_reads"]), ([], 16))
        self.assertTrue(all(not p["interface_failures"] for p in v["polling_variable"].values()))
        # ---- the records: what was read, and the reference frame as known to the end
        kinds = [(r["kind"], r["frames"]) for r in v["records"]]
        self.assertEqual([kinds.count(k) for k in (("target", 0), ("target", 1), ("target", 3))], [128, 128, 22])
        ref = [r for r in v["records"] if r["kind"] != "target"]
        self.assertEqual(([r["kind"] for r in ref], {r["far"] for r in ref}, len({r["frame_sha256"][0] for r in ref})),
                         (["baseline"] + ["health"] * 12 + ["final"], {"0x00000b99"}, 1))
        self.assertIs(v["records"][-1], ref[-1], "the last record is a reference read, after the last read in block type 2")
        self.assertEqual(max(int(r["far"], 16) for r in v["records"] if r["kind"] == "target"), 0x01400380, "nothing asked for above the last address walked")
        self.assertEqual({h for r in v["records"] if r["kind"] == "target" for h in r["frame_sha256"]}, {hashlib.sha256(bytes(404)).hexdigest()}, "every frame all zero")
        self.assertEqual(sum(len(r["frame_sha256"]) for r in v["records"] if r["kind"] == "target"), 194)
        rec = json.loads((d / "run" / "run.json").read_text())
        self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"]), ("PASS", [], [], True, "50033004"))
        self.assertEqual((rec["board_crc32"], len(rec["pull"]["repeated"]), rec["pull"]["pieces"]), (rec["host_crc32"], 2, 69))
        # ---- the layout
        out = s1b4a_layout.layout(v)
        self.assertEqual(out, json.loads((d / "layout.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "layout.json").read_bytes()).hexdigest(), "64ab6d9d6f334c9791a47dd169b1821ee0354644326251b0056905123d7be7d8")
        self.assertEqual((out["block_types"], out["frames_per_row"], out["unexpected"], out["end"]["reached"]), ([2], [[2, "top", 0, 56], [2, "bottom", 0, 8]], [], False))
        self.assertEqual([(r["walked_whole"], r["ended_by"], r["named_after_the_last_frame"], [(c["column"], c["frames"]) for c in r["columns"]]) for r in out["rows"]],
                         [(True, "the register stood still", "0x01400000", [(c, 1) for c in range(56)]), (False, "not ended", None, [(c, 1) for c in range(8)])])
        self.assertEqual((out["content"]["frames_not_all_zero"], out["content"]["distinct_contents"]), (0, 1), "every frame all zero: the list rests on the register")
        # ---- the status: no bit that is neither an error nor usual; bit 5 did not show
        seen = status_seen.seen(v)
        self.assertEqual((seen["status_words"], seen["bits"]), (1462, []))
        self.assertEqual(json.loads((d / "status_seen.json").read_text())["by_run"][0]["bits"], [])
        self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear")
        self.assertFalse((d / "grade.json").exists(), "nothing to grade against: nothing was graded")
        # ---- the board was sent nothing but what the run script sends: one console log, the pre-check's, beside the run's
        self.assertEqual(sorted(p.name for p in d.rglob("console.log")) + sorted(p.name for p in d.glob("*console.log")), ["console.log", "precheck_console.log"])

    def test_the_chain_over_block_type_2(self) -> None:
        """S1b.5, 2026-11-19: two runs from `0x01000000`; the second stood still at `0x01401b80` and was then told
        `0x01800000`, which is outside the envelope: the chain is complete. Both runs are judged again here from their
        raw words against the set kept with them; the summary, the comparison and the listing of status bits are what
        the programs give now. Nothing was graded: there is nothing to grade against."""
        import s1b2_chain, s1b3_rows, s1b4_first, status_seen
        d = ROOT / "evidence" / "s1b5_17A6_2026-11-19"
        expected = json.loads((d / "expected_s1b5.json").read_text())
        self.assertEqual(hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), expected["image_sha256"])
        self.assertEqual(expected["image_sha256"], "fdc4f07fa71db7ff23d6e64f8a3168bc055ca7ee402c37709d34fd69270e9452")
        base = [int(w, 16) for w in expected["params"]]
        self.assertEqual((base[3], base[4], base[5], base[10], base[12], base[16]), (0, 0x017FFFFF, 0xB99, 1, 64, 0x01000000))
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(2)],
                         ["747952c43eee9e2754b83c309ab8bbfbc83021ffb7d00f6babb63baf0ce0552d", "49aafd335ce75257fec6af91ea50d1b9e65fe830b3b5f1e5267e4e38d26d670a"])
        a = s1b2_chain.assess(d, base, KNOWN, s1b2_chain.BOUNDS["s1b5"], "s1b5")
        self.assertEqual((a["state"], len(a["runs"]), a["named_after_the_last_frame"], a["set_aside"]), ("complete", 2, "0x01800000", []))
        self.assertEqual([(r["decision"], r["start"], r["frames"], r["last"]) for r in a["runs"]],
                         [("go on", "0x01000000", 64, "0x01400380"), ("complete", "0x01400380", 49, "0x01401b80")])
        self.assertEqual(s1b2_chain.brief(a), json.loads((d / "chain.json").read_text()))
        # ---- the summary over rows, and the file committed before anything else was made of the chain
        rows = json.loads(json.dumps(s1b3_rows.summarize(a, KNOWN)))
        self.assertEqual(rows, json.loads((d / "rows.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "rows.json").read_bytes()).hexdigest(), "4d1f2fbe02bd8432724a95e222970eeb8ca86af653720cdca1cd094b9451816d")
        self.assertEqual((rows["frames"], rows["unexpected"], rows["frames_per_row"]), (112, [], [[2, "top", 0, 56], [2, "bottom", 0, 56]]))
        self.assertEqual([(r["walked_whole"], r["ended_by"], r["first"], r["last"], r["named_after_the_last_frame"], r["frames_per_column"]) for r in rows["rows"]],
                         [(True, "the register stood still", "0x01000000", "0x01001b80", "0x01400000", [[c, 1] for c in range(56)]),
                          (True, "the register stood still", "0x01400000", "0x01401b80", "0x01800000", [[c, 1] for c in range(56)])])
        self.assertEqual([int(s["far"], 16) for s in rows["addresses"]], [half | c << 7 for half in (0x01000000, 0x01400000) for c in range(56)])
        self.assertEqual(rows["standstills"], [{"after": "0x01001b80", "named": "0x01400000"}, {"after": "0x01401b80", "named": "0x01800000"}])
        self.assertEqual((rows["end"]["reached"], rows["end"]["named_after_the_last_frame"], rows["end"]["after_a_standstill"], rows["end"]["that_address"]["block_type"]),
                         (True, "0x01800000", True, 3))
        self.assertEqual({s["frame_sha256"] for s in rows["addresses"]}, {hashlib.sha256(bytes(404)).hexdigest()}, "every frame all zero: the list rests on the register")
        self.assertEqual(rows["known_frames_walked"], [], "the frames with a known answer lie below the set's first address")
        # ---- the two runs: what was read, the reference frame to the end, nothing asked for above the last address
        records = 0
        for k, (n, frames, pieces) in enumerate(((292, 194, 69), (224, 149, 53))):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"]), ("PASS", [], [], True, "50033004"), k)
            self.assertEqual((rec["board_crc32"], rec["pull"]["pieces"], len(rec["pull"]["repeated"])), (rec["host_crc32"], pieces, 1), k)
            self.assertEqual((v["header"]["records"], v["header"]["anomalies"], v["frames_without_a_second_path"], v["most_frames_between_reference_reads"]), (n, 0, [], 16), k)
            self.assertTrue(all(not p["interface_failures"] for p in v["polling_variable"].values()), k)
            ref = [r for r in v["records"] if r["kind"] != "target"]
            self.assertEqual(({r["far"] for r in ref}, len({r["frame_sha256"][0] for r in ref}), v["records"][-1]["kind"]), ({"0x00000b99"}, 1, "final"), k)
            self.assertEqual(sum(len(r["frame_sha256"]) for r in v["records"] if r["kind"] == "target"), frames, k)
            self.assertLessEqual(max(int(r["far"], 16) for r in v["records"]), 0x01401B80, "the address named above the envelope was never asked for")
            self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear")
            records += len(v["records"])
        self.assertEqual(records, 516)
        log = (d / "resets_console.log").read_bytes()
        self.assertEqual(log.count(b"<<TX b'reset\\r'>>"), 2, "a reset before each run, and none after the last")
        # ---- the stored run of S1b.5a against the chain's list
        stored = json.loads((ROOT / "evidence" / "s1b5a_17A6_2026-11-19" / "run" / "verdict.json").read_text())
        first = s1b4_first.against(rows, stored)
        self.assertEqual(first, json.loads((d / "first_run_against_s1b5a.json").read_text()))
        self.assertEqual((first["disagreements"], first["of_which_in_the_chain"], first["same_frames"], first["same_address_named"], first["frames_not_all_zero"]), ([], 64, 64, 64, 0))
        # the chain's first run is that run over again: every record, but for how many times a transfer was polled
        again = json.loads((d / "run00" / "verdict.json").read_text())
        self.assertEqual({k for k in again if again[k] != stored[k]}, {"records"})
        self.assertEqual({k for x, y in zip(again["records"], stored["records"]) for k in x if x[k] != y[k]}, {"polls"})
        # ---- the status: no bit that is neither an error nor usual, in either run
        files = status_seen.verdicts(d)
        self.assertEqual([f.parent.name for f in files], ["run00", "run01"])
        seen = [status_seen.seen(json.loads(f.read_text())) for f in files]
        self.assertEqual([(s["status_words"], s["bits"]) for s in seen], [(1462, []), (1122, [])])
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"]), (seen, []))
        self.assertFalse((d / "grade.json").exists(), "nothing to grade against: nothing was graded")

    def test_the_run_at_the_address_named_after_block_type_2(self) -> None:
        """S1b.6a, 2026-11-19: one run of the walk from `0x01800000`. It was stopped by the walk at the second
        standstill of its first pass (`0x900`) and is a failed run by its judge. Judged again here from its raw words
        against the set kept with it; what the record says of its 21 records is held here."""
        import s1b2_judge, s1b4a_layout, status_seen
        d = ROOT / "evidence" / "s1b6a_17A6_2026-11-19"
        raw = (d / "run" / "result.bin").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "e7e73c4e4f901bcb72589436007f5a3b9cf86c33892d15e247b788a04ec8f668")
        self.assertEqual(hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), "fdc4f07fa71db7ff23d6e64f8a3168bc055ca7ee402c37709d34fd69270e9452")
        planned = [int(w, 16) for w in json.loads((d / "expected_s1b6a.json").read_text())["params"]]
        self.assertEqual((planned[3], planned[4], planned[5], planned[10], planned[12], planned[16]), (0, 0x01FFFFFF, 0xB99, 1, 64, 0x01800000))
        v = s1b2_judge.judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, planned)
        self.assertEqual(v, json.loads((d / "run" / "verdict.json").read_text()))
        self.assertEqual((v["verdict"], v["header"]["status"], v["header"]["records"], v["header"]["anomalies"], v["header"]["stop_record"]), ("FAIL", "0x900", 21, 0, "0x13"))
        self.assertEqual(len(v["problems"]), 2, "the second standstill, said twice: by the register and by the prober's status")
        self.assertIn("status 0x900", v["problems"][1])
        # ---- the records: the reference frame once, then the pad alone and the pad with a frame at ten addresses
        top, bottom = [0x01800000 + (c << 7) for c in range(5)], [0x01C00000 + (c << 7) for c in range(5)]
        recs = v["records"]
        self.assertEqual([(r["kind"], int(r["far"], 16), r["frames"], r["pass"]) for r in recs],
                         [("baseline", 0xB99, 1, 0)] + [("target", a, n, 0) for a in top + bottom for n in (0, 1)])
        after = [int(r["far_read_back"], 16) for r in recs[1:]]
        self.assertEqual(after[0::2], top[1:] + [top[-1]] + bottom[1:] + [bottom[-1]], "after the pad alone: the next column, and at a row's last frame no step")
        self.assertEqual(after[1::2], top[2:] + [top[-1], 0x01C00000] + bottom[2:] + [bottom[-1], 0x02000000], "after the frame: one step more")
        self.assertEqual(max(int(r["far"], 16) for r in recs), 0x01C00200, "0x02000000 was read in the register and never asked for")
        self.assertEqual({h for r in recs[1:] for h in r["frame_sha256"]}, {hashlib.sha256(bytes(404)).hexdigest()}, "every frame all zero")
        self.assertTrue(all(r["pad_all_zero"] and r["code"] == "0x0" for r in recs))
        self.assertEqual([r["kind"] for r in recs].count("baseline") + [r["kind"] for r in recs].count("health") + [r["kind"] for r in recs].count("final"), 1,
                         "no reference read after the first: the run does not show block type 0 readable afterwards")
        self.assertEqual(v["standstills"], [{"at": "0x01800200", "register_after_the_pad_alone": "0x01800200", "register_after_the_frame": "0x01c00000"}])
        self.assertEqual(v["passes"][0], {"frames": 10, "ended": "not ended", "last_address_named": "0x01c00200"})
        rec = json.loads((d / "run" / "run.json").read_text())
        self.assertEqual((rec["verdict"], rec.get("stop"), rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"]),
                         ("FAIL", None, [], True, "50033004", "0x900"))
        self.assertEqual((rec["board_crc32"], rec["pull"]["pieces"], rec["pull"]["repeated"]), (rec["host_crc32"], 5, []))
        # ---- the layout, which says of itself that it is not a finding
        out = s1b4a_layout.layout(v)
        self.assertEqual(out, json.loads((d / "layout.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "layout.json").read_bytes()).hexdigest(), "d2ca3c829b9dec70222cdbe91c763a5acd1ee256b48dddfcb0beabc6fe531a03")
        self.assertIn("is not a finding", out["note"])
        self.assertEqual((out["block_types"], out["frames_per_row"], out["unexpected"], out["end"]["reached"]), ([3], [[3, "top", 0, 5], [3, "bottom", 0, 5]], [], False))
        self.assertEqual([(r["walked_whole"], r["frames_per_column"]) for r in out["rows"]], [(True, [[c, 1] for c in range(5)]), (False, [[c, 1] for c in range(5)])])
        # ---- the status: no bit that is neither an error nor usual
        seen = status_seen.seen(v)
        self.assertEqual((seen["status_words"], seen["bits"]), (107, []))
        self.assertEqual(json.loads((d / "status_seen.json").read_text())["by_run"][0]["bits"], [])
        self.assertFalse((d / "grade.json").exists(), "nothing to grade against: nothing was graded")

    def test_the_frame_census(self) -> None:
        """2026-11-19: the census as one document (census/frame_census_17A6.json), made by host/s1_census.py from the
        three complete chains, the run at `0x01800000`, and every other stored run with a passing walk. The stored
        document is what the program gives now, from the raw words of the chains; and what census/README.md says of
        it is held here. Nothing in it is graded."""
        import jsonschema, s1_census, stage_designs
        stage_designs.stage()                           # the document says the design's hash was held against the file: the file has to be staged (section 24 of the S2 plan)
        e = ROOT / "evidence"
        parts = [s1_census.chain_part(s, e / d, KNOWN) for s, d in (("s1b3", "s1b3_17A6_2026-11-17"), ("s1b4", "s1b4_17A6_2026-11-18"), ("s1b5", "s1b5_17A6_2026-11-19"))]
        also = [(n, s1_census.stored_verdicts(e / d)) for n, d in (("s1b1r", "s1b1r_17A6_2026-11-15"), ("dx", "dx_17A6_2026-11-15"), ("quiet", "quiet_17A6_2026-11-15"),
                                                                 ("s1b2", "s1b2_17A6_2026-11-15"), ("s1b3a", "s1b3a_17A6_2026-11-17"), ("s1b4a", "s1b4a_17A6_2026-11-18"),
                                                                 ("sbit", "sbit_17A6_2026-11-19"), ("s1b5a", "s1b5a_17A6_2026-11-19"))]
        c = s1_census.build(parts, seen=[("s1b6a", s1_census.stored_verdicts(e / "s1b6a_17A6_2026-11-19"))], also=also)
        stored = ROOT / "census" / "frame_census_17A6.json"
        self.assertEqual(s1_census.dump(c), stored.read_text())
        self.assertEqual(hashlib.sha256(stored.read_bytes()).hexdigest(), "dbc6d4a16f5972fbfb354d983150143a3b83d0396729e96f5e6d64fb0b24a208")
        jsonschema.Draft202012Validator(json.loads((ROOT / "schemas" / "frame_census_v1.schema.json").read_text())).validate(c)
        self.assertEqual((c["label"], c["problems"]), ("closed-book", []))
        self.assertEqual(c["totals"], {"addresses": 5256, "stretches": 1, "by_block_type": [[0, 3864], [1, 1280], [2, 112]], "readings": 16181, "fewest_readings_of_an_address": 3,
                                       "not_stable": 0, "all_zero": 4060, "distinct_contents_that_are_not_zero": 425, "seen_not_walked": 10, "named_not_read": 1})
        self.assertEqual((c["binding"]["pl_design_sha256"][:8], c["binding"]["prober_image_sha256"][:8], [(x["set"], x["runs"], x["addresses"]) for x in c["binding"]["chains"]]),
                         ("8c3369e8", "fdc4f07f", [("s1b3", 62, 3864), ("s1b4", 21, 1280), ("s1b5", 2, 112)]))
        # what each chain's own files show was loaded (review of f465f17): the image kept beside the runs, and U-Boot's checksums in all 85 run records
        self.assertEqual({k: v for k, v in c["binding"].items() if k != "chains"},
                         {"prober_image_sha256": "fdc4f07fa71db7ff23d6e64f8a3168bc055ca7ee402c37709d34fd69270e9452", "prober_image_crc32": "84f107a1",
                          "pl_design_sha256": "8c3369e8e4755da5aceeb7844690d5e132b2e65647004c0a46c0e868e34f0b8a", "pl_design_bytes": 2083863,
                          "pl_design_crc32_in_ram": "72887bf4", "pl_design_sha256_held_against_the_file": True})
        self.assertTrue(all((e / x["directory"] / "prober.bin").is_file() and (e / x["directory"] / f"expected_{x['set']}.json").is_file() for x in c["binding"]["chains"]),
                        "each chain has its image and its set kept with its runs")
        self.assertEqual(c["stretches"], [{"first": "0x00000000", "last": "0x01401b80", "addresses": 5256, "named_after_the_last": "0x01800000"}], "one stretch: no chain left out")
        self.assertEqual(c["seen_runs"], [{"name": "s1b6a", "run": "s1b6a_17A6_2026-11-19", "verdict": "FAIL", "status": "0x900", "records_used": 20, "records_not_used": []}])
        two = s1_census.build([parts[0], parts[2]])        # the reviewer's case: the chain over block type 1 left out
        self.assertEqual([(s["first"], s["last"], s["named_after_the_last"]) for s in two["stretches"]],
                         [("0x00000000", "0x00401ba9", "0x00800000"), ("0x01000000", "0x01401b80", "0x01800000")])
        # ---- the entries: rising, each chain's list linked by the address named, the next chain beginning where the one before pointed
        fars = [int(x["far"], 16) for x in c["entries"]]
        self.assertEqual(fars, sorted(set(fars)))
        self.assertTrue(all(a["named_next"] == b["far"] for a, b in zip(c["entries"], c["entries"][1:])), "5,256 addresses in one line, each named by the one before")
        self.assertEqual(c["entries"][-1]["named_next"], c["seen_not_walked"][0]["far"])
        self.assertEqual([sum(1 for x in c["entries"] if x["readings"] == n) for n in (3, 4, 6)], [5007, 167, 82])
        self.assertEqual(sum(len(x["runs"]) for x in parts) - len(parts), 82, "the frames with six readings are the seams of the chains")
        self.assertEqual([len({x["frame_sha256"] for x in c["entries"] if x["block_type"] == t and not x["all_zero"]}) for t in (0, 1, 2)], [424, 1, 0])
        self.assertEqual([x["far"] for x in c["entries"] if x.get("stood_still")], [r["last"] for r in c["rows"]])
        self.assertEqual([(r["block_type"], r["half"], r["row"], r["frames"], len(r["columns"])) for r in c["rows"]],
                         [(0, "top", 0, 1932, 56), (0, "bottom", 0, 1932, 56), (1, "top", 0, 640, 5), (1, "bottom", 0, 640, 5), (2, "top", 0, 56, 56), (2, "bottom", 0, 56, 56)])
        zero = {t: sum(1 for x in c["entries"] if x["block_type"] == t and x["all_zero"]) for t in (0, 1, 2)}
        self.assertEqual(zero, {0: 3864 - 428, 1: 512, 2: 112})
        # ---- seen and not walked, named and not read
        self.assertEqual([x["far"] for x in c["seen_not_walked"]], [f"{half | col << 7:#010x}" for half in (0x01800000, 0x01C00000) for col in range(5)])
        self.assertEqual({(x["state"], x["readings"], x["all_zero"], x["evidence"]["verdict"], x["evidence"]["status"]) for x in c["seen_not_walked"]}, {("seen", 1, True, "FAIL", "0x900")})
        self.assertEqual([(x["far"], x["block_type"], x["state"]) for x in c["named_not_read"]], [("0x02000000", 4, "named")])
        # ---- the status bit of block type 1, as the chain's test has it
        (bit,) = c["status_bits"]
        self.assertEqual((bit["bit"], bit["chain"], bit["runs"]), (5, "s1b4", [f"run{k:02d}" for k in (4, 5, 6, 7, 8, 9, 10, 14, 15, 16, 17, 18, 19, 20)]))
        self.assertEqual(bit["first_shown_at"][0], ["run04", 10, "0x00800100"])
        # ---- other occasions: every stored run with a passing walk outside the three chains, and nothing in them differs
        outside = set()
        for f in e.rglob("verdict.json"):
            v = json.loads(f.read_text())
            if v.get("verdict") == "PASS" and v.get("walk") and not any(f.is_relative_to(e / x["directory"]) for x in c["binding"]["chains"]):
                outside.add(f.relative_to(e).parts[0])
        self.assertEqual(outside, {"s1b1r_17A6_2026-11-15", "dx_17A6_2026-11-15", "quiet_17A6_2026-11-15", "s1b2_17A6_2026-11-15", "s1b3a_17A6_2026-11-17",
                                   "s1b4a_17A6_2026-11-18", "sbit_17A6_2026-11-19", "s1b5a_17A6_2026-11-19"}, "none left out, none more")
        self.assertEqual([(o["name"], o["runs_used"], o["addresses"], o["readings_alike"], o["different"]) for o in c["other_occasions"]],
                         [("s1b1r", 1, 36, 36, []), ("dx", 5, 26, 130, []), ("quiet", 6, 26, 156, []), ("s1b2", 30, 1891, 1920, []), ("s1b3a", 1, 64, 64, []),
                          ("s1b4a", 1, 64, 64, []), ("sbit", 1, 64, 64, []), ("s1b5a", 1, 64, 64, [])])
        self.assertEqual((sum(o["runs_used"] for o in c["other_occasions"]), sum(o["readings_alike"] for o in c["other_occasions"])), (46, 2498))
        again = set()
        for _, verdicts in also:
            again |= {s["far"] for _, v in verdicts if v.get("verdict") == "PASS" for s in v.get("walk") or []}
        self.assertEqual(len(again & {x["far"] for x in c["entries"]}), 2146, "addresses of the census walked on more than one occasion")

    def test_the_chain_that_finds_the_memories_of_110_sites(self) -> None:
        """S2.5, part 1, 2026-11-24: eight runs, one of each share of block type 0, each in three states of the design
        s2b — as loaded, all one, all zero, the last two written to every site at once. The chain is assessed again here
        from the raw words of its results, against the set and the image kept with the runs: complete; 28,160 bits
        follow, as many as the design has cells, all as they are, in twelve groups of four frames; every other bit
        still; each of the 440 loaded words found once under the six moves of S2.3. The prediction made before the
        design was on the card is a miss at two sites, in its rule of the column and in nothing else. Nothing was
        graded."""
        import s2_5_chain, stage_designs, status_seen
        d = ROOT / "evidence" / "s2_5_17A6"
        base = json.loads((d / "expected_s2_5f.json").read_text())
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"]},
                         {"8bf3799cd5a29b92d9196dfd432e8e4db13e977000bc67503c69cba819e62a8b"}, "the image of section 32: S2.5 has no image of its own")
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(8)],
                         ["f833dda4487cf2a7dbfd925e63138c6e5d5a3a44ef8bb934234f44244dd78709", "96f95f6235a85def5318779d5d1a34a68d94ab7499148664181035ab035b1daf",
                          "dc9815f3ec695f9de8f8a2652637026794c75859eaa151c275afb80361446b06", "c18076601cc71e8a0113779565354cc9addf3e9f75c9c238b4c5bcb3a31445fd",
                          "e2e18e2ad446ddd6463a3cd53c2dc4e091e61e18f4510f61c013f5d4f3b323d0", "67be7234b5ed7e0cc4cc89ce09d4f5b740edff4c2366ad736b72bf89227a91cb",
                          "7900518d7dc85bf136fd4764a50d54e3585cad645babdd83ecaa9f6d4b7f87d3", "e41accca3bd60996a04c29e3af133b84cc11460e0f7be2aa401dd65c71115b0a"])
        known = s2_5_chain.known_of_the_device()
        stage_designs.stage()
        a = s2_5_chain.assess(d, base, known)
        self.assertEqual((a["state"], len(a["runs"]), a["set_aside"]), ("complete", 8, []))
        self.assertEqual([(r["share"], r["decision"], r["reads"], r["frames"], len(r["memories"]), r["bits"]["follow"], r["bits"]["follow_inverted"], r["bits"]["irregular"], r["ctl0"])
                          for r in a["runs"]],
                         [(k, "complete" if k == 7 else "go on", reads, frames, follow // 64, follow, 0, 0, "0x00000501")
                          for k, (reads, frames, follow) in enumerate(((174, 516, 0), (174, 516, 0), (174, 520, 13312), (176, 524, 512), (172, 508, 0), (176, 524, 512), (172, 512, 13312), (82, 244, 512)))])
        self.assertEqual(sum(r["bits"]["still"] for r in a["runs"]) + 28160, 3864 * 101 * 32, "every bit of every frame of block type 0 is still or a candidate")
        c = a["closing"]
        self.assertEqual((c["problems"], c["addresses_read"], c["sites"], c["memories_in_the_design"], c["cells_in_the_design"], c["candidates"], c["candidates_as_they_are"], c["candidates_inverted"]),
                         ([], 3864, 110, 440, 28160, 28160, 28160, 0))
        self.assertEqual((c["memories_found_once"], c["memories_found_inverted"], c["memories_not_found"], c["memories_found_more_than_once"],
                          c["memories_found_whose_places_are_not_all_candidates"], c["candidates_of_no_memory_found"], c["places_looked_at"], c["outcome"][:2], c["ctl0"], c["ctl0_in_s2_2"]),
                         (440, 0, [], [], [], 0, 712656, "2:", ["0x00000501"], "0x00000501"))
        self.assertLess(c["hits_chance_would_give"], 1e-10)
        # ---- where they lie: twelve groups of four frames next to each other, two of 50 sites and ten of one
        groups = {0x00001220: 50, 0x00001320: 1, 0x00001620: 1, 0x000016a0: 1, 0x00001820: 1, 0x00400d20: 1, 0x00400da0: 1, 0x00401220: 50, 0x004014a0: 1, 0x004017a0: 1, 0x004019a0: 1, 0x00401aa0: 1}
        self.assertEqual(c["frames_with_candidates"], {f"0x{g + i:08x}": 64 * n for g, n in groups.items() for i in range(4)})
        # ---- the prediction (part 0, f692832), scored form by form as it was written: a miss, at two sites, by six columns
        p = c["prediction"]
        self.assertEqual((p["memories_named"], {int(k): v for k, v in p["forms"].items()}, p["forms_under_which_every_memory_is_where_it_said"], p["the_form_it_named_first"], p["best_form"]),
                         (440, {20: 400, 21: 408, 22: 416, 23: 424, 24: 432, 25: 424, 26: 416, 27: 408, 28: 400, 29: 388}, [], 24, 24))
        self.assertEqual([(m["name"], m["memory"], m["said"]["frames"][0], m["found"]["frames"][0], m["said"]["word_under_the_form"] == m["found"]["word"], m["said"]["bits"] == m["found"]["bits"], m["found"]["inverted"])
                          for m in p["not_where_it_said"]],
                         [(name, k, said, found, True, True, False) for name, said, found in (("SLICE_X10Y7", "0x00401020", "0x00400d20"), ("SLICE_X12Y44", "0x004010a0", "0x00400da0")) for k in range(4)])
        self.assertEqual({int(m["said"]["frames"][0], 16) - int(m["found"]["frames"][0], 16) for m in p["not_where_it_said"]}, {6 * 0x80}, "six columns of frames lower than said")
        # ---- room for part 2 (section 48): it can be planned
        self.assertEqual(c["part_2"], {"frames_with_candidates": 48, "the_result_area_holds": 262144, "a_list_holds": 178, "reads_a_state": 24,
                                       "result_words": {"code": 222566, "singles": 219110}, "can_be_planned": True})
        # ---- what was written beside the runs when the chain closed is what the programs give now
        self.assertEqual(json.loads(json.dumps(s2_5_chain.brief(a))), json.loads((d / "chain.json").read_text()))
        self.assertEqual(json.loads(json.dumps(s2_5_chain.candidates_file(a, known))), json.loads((d / "candidates.json").read_text()))
        self.assertEqual((hashlib.sha256((d / "candidates.json").read_bytes()).hexdigest(), hashlib.sha256((d / "chain.json").read_bytes()).hexdigest()),
                         ("88be2ae0696d4132a188f87ebfef301cc9db89021587dc22ad8f628f1c70710e", "3534cf545bea8bafbe33d7bf8e54596895421b875e338875228e886a2bdb9fe4"))
        # ---- the eight runs: whole, saved, pulled; every site as held after every pass; nothing to one site alone
        pieces_again, with_bit_5 = 0, {}
        for k in range(8):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"]),
                             ("PASS", [], [], True, "50033004", "0x0"), k)
            self.assertEqual(rec["board_crc32"], rec["host_crc32"], k)
            self.assertEqual((v["header"]["anomalies"], {r["code"] for r in v["records"]}, v["finding"]["states_read_whole"]), (0, {"0x0"}, 3), k)
            self.assertEqual((v["pl"]["code"], v["pl"]["passes_the_sites_held_through"], v["pl"]["writes_counted"], v["pl"]["sites"], v["pl"]["id"]), ("0x0", 3, 128, 110, "0x53324231"), k)
            self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear")
            pieces_again += len(rec["pull"]["repeated"])
            # bit 5: after the two reads that deliver a group of four frames with memories in them, in the state as loaded — and after no other record
            shown = [r["index"] for r in v["records"] if any(int(w, 16) & 0x20 for w in r["int_sts"])]
            self.assertEqual(shown, [r["index"] for r in v["records"] if r["kind"] == "target" and r["state"] == 0 and any(int(r["far"], 16) in (g - 2, g + 1) for g in groups)], k)
            self.assertEqual(shown, c["bit_5"].get(f"run{k:02d}", []), k)
            with_bit_5[k] = len(shown)
        self.assertEqual((pieces_again, with_bit_5, c["bit_5_still_set_after_clearing"]), (4, {0: 0, 1: 0, 2: 6, 3: 4, 4: 0, 5: 4, 6: 6, 7: 4}, {}))
        self.assertEqual(sum(with_bit_5.values()), 2 * len(groups))
        self.assertEqual((d / "resets_console.log").read_bytes().count(b"<<TX b'reset\\r'>>"), 8)
        listed = json.loads((d / "status_seen.json").read_text())
        seen = [status_seen.seen(json.loads(f.read_text())) for f in status_seen.verdicts(d)]
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"], sum(s["status_words"] for s in seen)), (seen, [5], 19676))
        self.assertEqual([Path(r).name for r in listed["runs_with_such_a_bit"]], ["run02", "run03", "run05", "run06", "run07"])
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_chain_that_finds_the_probes_captured_state(self) -> None:
        """S3.2, 2026-11-30: nineteen runs, one of each share of block type 0, each in seven states of the design s3a —
        as loaded, and after six captures with the eight probes all zero, all zero, all one, all one, all zero, all zero.
        The chain is assessed again here from the raw words of its results, against the set and the image kept with
        the runs: complete; eight bits follow the probes, as many as the design has probes, all inverted, in one frame;
        141 bits read otherwise after the first capture than as loaded and the same at all six; six differ between two
        captures of one level; no bit is of no class; every other bit of block type 0 read the same seven times.
        Nothing was graded."""
        import s1a_run, s3_2_chain, stage_designs, status_seen
        d = ROOT / "evidence" / "s3_2_17A6_2026-11-30"
        base = json.loads((d / "expected_s3_2.json").read_text())
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"]},
                         {"18cd254d4915518a369bccf4ed80cecb677b4c67bfc02abff2a224c8eccf5557"}, "the image of S3.0: S3.2 has no image of its own")
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(19)],
                         ["067b6695c9507b8f1e81f19d1d9a5b0485bae4e96f6e20d8653d4b86fc256eef", "aad775e08910b44f837db8e60f37eb3227858844e757bd7f35f85b1389e1faa7",
                          "62650db70719320a7e121b0df9316449c213c1e2f3cd2ecdec1da084bd16ac55", "8db1d33ae47f3f446a688081564ce81842b179850e82990aaf745e4e57fec3e7",
                          "bf6c1f2de8ba19ac190c452a8140b2bcbc27c886cca7284e96d3b25766375be6", "fb286147874b58da1b5af47d41832e6787de7bddcc008fcfc19bd800d360c74f",
                          "e49936731b0dd8a98352d90ca3c0131d893472a6006e0a64aa9fa8ed9451894c", "d4d3f735e30625aa652194301afba3a10570a06ac41021e0869a1d5d84375e18",
                          "4b16547a67424a5806c6b77e131167ba0020f70d5b7c043d48ea446150aaaf57", "1498d582827de9997dcc05ec73f076d169bcc9def7fade2867b45898d9bb241b",
                          "083dd15b4a37389db6c7149135009bb0209910082383d1700f0967909a5b8750", "62d883b9d73e4d510e4935808bc51594ca3be9d91dbabfcd47af851e7402d2c1",
                          "416a52ca71b9e65fb85c2ce8e70b2f21a3c2988a08dce721b1ab10950571a7a1", "2fa7746f363927cf58734b6e034e865a04846031b641b368177f8978d8ad6bd2",
                          "b00d0a85ddbd36f1a4bee2d23c5ba069b8764b4138e6e641be2cde5f8d2e603b", "fe48114bf67f26d369c48f4853de8ffae1568198e0c360851d8ca5a423a22f55",
                          "17f5865925ebfbcdd6538e76a1508a22203807c5d23f770eabcc38b89d95f46b", "8ddf3bc82e6e5e76c6ef5b3e2493687c7bf18ba27d4091c7f5fd9aa358bf62a1",
                          "33549355c003f7c46b0a21837f4c72ada624dc2c8edd1f60531fb022bc188089"])
        known = s1a_run.known_for("s3_2")
        stage_designs.stage()
        a = s3_2_chain.assess(d, base, known)
        self.assertEqual((a["state"], len(a["runs"]), a["set_aside"]), ("complete", 19, []))
        found = {4: (0, 8, 0, 0), 9: (0, 0, 50, 0), 12: (0, 0, 37, 3), 13: (0, 0, 4, 3), 18: (0, 0, 50, 0)}      # candidates, inverted candidates, changed, restless
        self.assertEqual([(r["share"], r["decision"], r["reads"], r["frames"], r["bits"]["candidate"], r["bits"]["candidate_inverted"], r["bits"]["changed"], r["bits"]["restless"], r["bits"]["none"], r["ctl0"])
                          for r in a["runs"]],
                         [(k, "complete" if k == 18 else "go on", reads, frames, *found.get(k, (0, 0, 0, 0)), 0, "0x00000501")
                          for k, (reads, frames) in enumerate(((72, 216), (68, 200), (68, 200), (70, 208), (70, 208), (70, 210), (70, 210), (68, 200), (70, 208), (72, 216), (68, 200), (70, 208),
                                                                (70, 208), (68, 200), (72, 216), (68, 204), (70, 208), (68, 200), (48, 144)))])
        c = a["closing"]
        self.assertEqual((c["problems"], c["addresses_read"], c["probes_in_the_design"], c["candidates"], c["candidates_inverted"], c["outcome"][:2], c["ctl0"], c["ctl0_in_s2_2"]),
                         ([], 3864, 8, 8, 8, "1:", ["0x00000501"], "0x00000501"))
        self.assertEqual(c["bits"], {"untouched": 3864 * 101 * 32 - 155, "changed": 141, "candidate": 0, "candidate_inverted": 8, "restless": 6, "none": 0},
                         "every bit of every frame of block type 0 has its class, and none is of no class")
        self.assertEqual((c["candidates_read_one_as_loaded_in_their_sense"], c["ones_among_the_probes_initial_values"], c["changed_listed"], c["restless_listed"]), (4, 4, 141, 6))
        # ---- what was written beside the runs when the chain closed is what the programs give now
        self.assertEqual(json.loads(json.dumps(s3_2_chain.brief(a))), json.loads((d / "chain.json").read_text()))
        f = json.loads(json.dumps(s3_2_chain.candidates_file(a, known)))
        self.assertEqual(f, json.loads((d / "candidates.json").read_text()))
        self.assertEqual((hashlib.sha256((d / "candidates.json").read_bytes()).hexdigest(), hashlib.sha256((d / "chain.json").read_bytes()).hexdigest()),
                         ("2cdbee2ee176208df0ed845ee2d07278409a9eca52be098f802d8bbfa0722fe8", "054bc10762884e3bd9b7ac170e4ab59c1e0962df6e64ba2b0f257425d6e74653"))
        # ---- the eight that follow the probes: one frame, two words of it, every one inverted; as loaded, four of them read one
        self.assertEqual(c["frames_with_candidates"], {"0x00000d1f": 8})
        self.assertEqual([(e["far"], e["word"], e["bit"], e["inverted"], e["as_loaded"], e["run"]) for e in f["places"]],
                         [("0x00000d1f", w, b, True, one, "run04") for w, b, one in ((55, 3, 0), (55, 6, 1), (55, 22, 0), (55, 28, 1), (56, 1, 1), (56, 9, 0), (56, 19, 1), (56, 26, 0))])
        # ---- held afterwards against what S2 measured, which chose nothing here (section 26, point 7): the words are those of the
        # slice's row, and the frame is the one before the four in which that column of sites has its LUT RAM — so no candidate is a bit of one
        rule = json.loads((ROOT / "evidence" / "s2_5b_17A6" / "rule.json").read_text())
        sites = {s["name"]: s for s in rule["sites"]}
        self.assertEqual(json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())["probes"]["site"], "SLICE_X10Y77")
        self.assertEqual((sites["SLICE_X16Y77"]["words"], sorted({e["word"] for e in f["places"]})), ([55, 56], [55, 56]))
        self.assertEqual(([int(x, 16) for x in sites["SLICE_X10Y7"]["frames"]], rule["the_half"]["rows"]), ([0x00400D20 + i for i in range(4)], {"0 to 49": ["bottom"], "50 to 99": ["top"]}))
        self.assertEqual(int("0x00000d1f", 16), (0x00400D20 & ~0x00400000) - 1)
        # ---- the six that differ between two captures of one level: twice the same three bits eight words apart, and read
        # inverted they count the states of the run, 0 to 6 — as the design's two counts do, of loads and of pulses
        self.assertEqual([(e["far"], e["word"], e["bit"], e["readings"], e["run"]) for e in f["restless"]],
                         [(far, w + k, b, readings, run) for far, w, run in (("0x00400a1f", 91, "run12"), ("0x00400b9f", 83, "run13"))
                          for k, b, readings in ((0, 4, "1010101"), (0, 29, "1100110"), (1, 2, "1111000"))])
        for far in ("0x00400a1f", "0x00400b9f"):
            three = [e["readings"] for e in f["restless"] if e["far"] == far]
            self.assertEqual([sum((1 - int(three[i][s])) << i for i in range(3)) for s in range(7)], list(range(7)))
        # ---- the 141 that changed and stayed: 100 of them one bit every four words in two frames next to each other, in
        # the upper half and in the lower alike, all read 0 as loaded; the other 41 in five frames, 40 of them read 1 as loaded
        changed = f["changed_and_the_same_at_every_capture"]
        by_frame: dict = {}
        for e in changed:
            by_frame.setdefault(e["far"], []).append((e["word"], e["bit"], e["as_loaded"]))
        self.assertEqual({k: len(v) for k, v in by_frame.items()},
                         {"0x00001b9c": 25, "0x00001b9d": 25, "0x0040099f": 9, "0x00400a1f": 7, "0x00400a9f": 21, "0x00400b9f": 3, "0x00400c1f": 1, "0x00401b9c": 25, "0x00401b9d": 25})
        for half in ("0x0000", "0x0040"):
            self.assertEqual(by_frame[half + "1b9c"], [(w, 10, 0) for w in list(range(1, 50, 4)) + list(range(54, 99, 4))])
            self.assertEqual(by_frame[half + "1b9d"], [(w, 21, 0) for w in list(range(2, 47, 4)) + list(range(51, 100, 4))])
        edge = {half + low for half in ("0x0000", "0x0040") for low in ("1b9c", "1b9d")}
        others = [x for far, v in by_frame.items() if far not in edge for x in v]
        self.assertEqual((len(others), sum(one for _, _, one in others), min(w for w, _, _ in others)), (41, 40, 81))
        # ---- every frame with a bit that follows the probes, or differs between captures, or is one of the 41: the same lowest seven bits of its address
        self.assertEqual({int(far, 16) & 0x7F for far in list(c["frames_with_candidates"]) + [e["far"] for e in f["restless"]] + [far for far in by_frame if far not in edge]}, {0x1F})
        # ---- the nineteen runs: whole, saved, pulled; six captures in each, the counter standing across every one
        not_as_loaded = {int(e["far"], 16) for e in f["places"] + f["restless"] + changed}
        self.assertEqual(len(not_as_loaded), 10)
        pieces_again, with_bit_5 = 0, {}
        for k in range(19):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"]),
                             ("PASS", [], [], True, "50033004", "0x0"), k)
            self.assertEqual(rec["board_crc32"], rec["host_crc32"], k)
            self.assertEqual((v["header"]["anomalies"], {r["code"] for r in v["records"]}, v["reference_frame"]), (0, {"0x0"}, {"same_first_and_last": True, "bits_that_differ": 0}), k)
            pl = v["pl"]
            self.assertEqual((pl["code"], pl["states_gone_through"], pl["id"], pl["loads"], [(x["probes"], x["stop"]) for x in pl["captures"]], pl["counter"]["stood_across_a_capture"], len(pl["counter"]["stood"]), pl["counter"]["ran"]),
                             ("0x0", 7, "0x53334131", 6, [(p, 1) for p in ("0x00", "0x00", "0xff", "0xff", "0x00", "0x00")], 6, 20, [4, 67]), k)
            self.assertEqual(pl["probes_read"], ["0x69"] * 2 + ["0x00"] * 6 + ["0xff"] * 6 + ["0x00"] * 6, k)
            self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear")
            pieces_again += len(rec["pull"]["repeated"])
            # bit 5: after every read, in a state with a capture behind it, that delivers a frame with a bit in it that is not as loaded — and after no other record
            shown = [r["index"] for r in v["records"] if any(int(w, 16) & 0x20 for w in r["int_sts"])]
            self.assertEqual(shown, [r["index"] for r in v["records"] if r["kind"] == "target" and 1 <= r["state"] <= 6
                                     and any(int(r["far"], 16) + i in not_as_loaded for i in range(r["frames"]))], k)   # the frames of one read lie in one column: next to each other
            self.assertEqual(shown, c["bit_5"].get(f"run{k:02d}", []), k)
            with_bit_5[k] = len(shown)
        self.assertEqual((pieces_again, {k: n for k, n in with_bit_5.items() if n}, c["bit_5_still_set_after_clearing"]), (4, {4: 6, 9: 6, 12: 18, 13: 12, 18: 6}, {}))
        self.assertEqual(sum(with_bit_5.values()), 6 * 8, "eight reads hold the ten frames, each in six states")
        self.assertEqual((d / "resets_console.log").read_bytes().count(b"<<TX b'reset\\r'>>"), 19)
        listed = json.loads((d / "status_seen.json").read_text())
        seen = [status_seen.seen(json.loads(x.read_text())) for x in status_seen.verdicts(d)]
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"], sum(s["status_words"] for s in seen)), (seen, [5], 45918))
        self.assertEqual([Path(r).name for r in listed["runs_with_such_a_bit"]], ["run04", "run09", "run12", "run13", "run18"])
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_run_that_says_which_place_is_which_probe(self) -> None:
        """S3.3 on 2026-12-01 (docs/s3_plan.md, section 39): one run of stage 9 under `s3a`, 53 states over the one read
        that holds the frame of S3.2's eight places. Each of the eight follows one probe through all 52 captures, each
        probe has one, all inverted; every other bit of the three frames read the same 53 times. Nothing was graded."""
        import jsonschema
        import s1a_run, s3_3_judge, s3_3_states, stage_designs, status_seen
        d = ROOT / "evidence" / "s3_3_17A6_2026-12-01"
        base = json.loads((d / "expected_s3_3.json").read_text())
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"]},
                         {"18cd254d4915518a369bccf4ed80cecb677b4c67bfc02abff2a224c8eccf5557"}, "the image of S3.0: S3.3 has no image of its own")
        raw = (d / "run" / "result.bin").read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        self.assertEqual((len(raw), sha), (4 * 28404, "151f45bec42eaafe8e567a2983a5575b811c762585b377777af24d2630395458"))
        # ---- judged again from its raw words, with what the run script is told now, as the plan makes it now
        known = s1a_run.known_for("s3_3")
        stage_designs.stage()
        exp = s1a_run.with_plan("s3_3", base, None, known)
        self.assertEqual(((d / "run" / "list.bin").read_bytes(), (d / "run" / "acc.bin").read_bytes()), (s1a_run.list_bytes(exp), s1a_run.acc_bytes(exp)), "the lists sent are the plan's")
        v = s3_3_judge.judge(list(struct.unpack(f"<{len(raw) // 4}I", raw)), known, s1a_run.planned_words(exp))
        self.assertEqual(json.loads(json.dumps(v)), json.loads((d / "run" / "verdict.json").read_text()))
        self.assertEqual((v["verdict"], v["problems"], v["run"]["went_through"], v["header"]["anomalies"], {r["code"] for r in v["records"]}, len(v["records"])),
                         ("PASS", [], True, 0, {"0x0"}, 57))
        # ---- the finding: three frames, eight bits that follow, nothing else that is not as loaded throughout
        f, c = v["finding"], v["criterion"]
        self.assertEqual((f["frames_read"], f["bits"]), (["0x00000d1e", "0x00000d1f", "0x00000d20"],
                                                         {"untouched": 3 * 101 * 32 - 8, "changed": 0, "follows": 0, "follows_inverted": 8, "restless": 0, "none": 0}))
        self.assertEqual(c, {"met": True, "follow": 8, "probes_followed": list(range(8)), "places_are_those_of_s3_2": True, "initial_values_as_loaded": True})
        # ---- which is which: the table, probe by probe
        table = [(e["probe"], e["position"], e["far"], e["word"], e["bit"], e["inverted"], e["initial_value"], e["as_loaded"]) for e in v["table"]]
        self.assertEqual(table, [(k, pos, "0x00000d1f", w, b, True, 0x69 >> k & 1, 1 - (0x69 >> k & 1)) for k, (pos, w, b) in enumerate(
            (("AFF", 55, 3), ("BFF", 55, 28), ("CFF", 56, 1), ("DFF", 56, 26), ("A5FF", 55, 6), ("B5FF", 55, 22), ("C5FF", 56, 9), ("D5FF", 56, 19)))])
        cells = json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())["probes"]["cells"]
        self.assertEqual([(e["cell"], e["position"]) for e in v["table"]], [(cells[str(k)]["cell"], cells[str(k)]["bel"]) for k in range(8)])
        # the three answers of every place agree with each other and with the class
        self.assertEqual([(p["word"], p["bit"], p["here"], p["probe"], p["says"]) for p in f["places_of_s3_2"]],
                         [(w, b, "follows", k, {"inverted": True, "by_the_codes": k, "by_one_alone": k, "by_zero_alone": k})
                          for w, b, k in ((55, 3, 0), (55, 6, 4), (55, 22, 5), (55, 28, 1), (56, 1, 2), (56, 9, 6), (56, 19, 7), (56, 26, 3))])
        # what section 33 wrote down before the run: S3.2's readings as loaded left 576 pairings, these four places for probes 0, 3, 5 and 6
        self.assertEqual({(e["word"], e["bit"]): e["probe"] for e in v["table"] if e["probe"] in (0, 3, 5, 6)}, {(55, 3): 0, (56, 26): 3, (55, 22): 5, (56, 9): 6})
        # ---- the description written of it is what the programs give now, and is of the schema
        m = json.loads((d / "ff_map.json").read_text())
        self.assertEqual(m, json.loads(json.dumps(s3_3_judge.the_map(v, known, sha))))
        jsonschema.validate(m, json.loads((ROOT / "schemas" / "ff_map_v1.schema.json").read_text()))
        self.assertEqual((m["design"], m["site"]["name"], m["run"], hashlib.sha256((d / "ff_map.json").read_bytes()).hexdigest()),
                         ("s3a", "SLICE_X10Y77", {"result_sha256": sha, "states": 53, "captures": 52, "frames_read": f["frames_read"], "ctl0": "0x00000501"},
                          "68bf85cef36e8c60144568e28f62e8a47d5b842c72230e8c4d0e0260f28b8f8d"))
        # ---- the design from its own side: 52 captures, each at the word the plan gives, the counter standing across every one
        pl = v["pl"]
        held = [s["probes"] for s in s3_3_states.states(known) if s["capture"]]
        self.assertEqual((pl["code"], pl["states_gone_through"], pl["id"], pl["loads"], [(x["probes"], x["stop"]) for x in pl["captures"]], pl["counter"]["stood_across_a_capture"], pl["counter"]["ran"]),
                         ("0x0", 53, "0x53334131", 52, [(f"{p:#04x}", 1) for p in held], 52, [4, 481]))
        self.assertEqual(pl["probes_read"], ["0x69"] * 2 + [f"{p:#04x}" for p in held for _ in range(3)])
        self.assertEqual((v["registers"]["CTL0"]["values"], v["registers"]["CTL0"]["in_s3_2"], v["reference_frame"]),
                         ({"0x00000501": [1, 55]}, "0x00000501", {"same_first_and_last": True, "bits_that_differ": 0}))
        self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear")
        # ---- the two captures at which the probes hold their initial values again: the three frames read as loaded, bit for bit
        self.assertEqual(f["as_loaded_again"], {"states": [49, 50], "bits_that_differ": 0})
        self.assertEqual([i for i, p in enumerate(held, 1) if p == 0x69], [49, 50])
        # ---- bit 5: after the read of every state in which the frame is not as loaded, and after no other record —
        # not after the two states in which a capture had been made and the frame read as loaded all the same
        shown = [r["index"] for r in v["records"] if any(int(w, 16) & 0x20 for w in r["int_sts"])]
        self.assertEqual(shown, [2 + s for s in range(1, 53) if s not in (49, 50)])
        self.assertEqual((f["bit_5_after_states"], v["bit_5"]["still_set_after_clearing"], v["bit_5"]["cleared_after_records"]), ([s for s in range(1, 53) if s not in (49, 50)], [], shown))
        # ---- the run: whole, saved, pulled
        rec = json.loads((d / "run" / "run.json").read_text())
        self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"], rec["pull"]["repeated"], rec["result_words"]),
                         ("PASS", [], [], True, "50033004", "0x0", [], 28404))
        self.assertEqual((rec["board_crc32"], rec["host_crc32"]), ("26af86e5", "26af86e5"))
        listed = json.loads((d / "status_seen.json").read_text())
        (seen,) = [status_seen.seen(json.loads(x.read_text())) for x in status_seen.verdicts(d / "run")]
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"], seen["status_words"]), ([seen], [5], 287))
        self.assertEqual([(b["bit"], b["words_with_it"], b["stayed_once_it_showed"], b["in_the_last_word"]) for b in seen["bits"]], [(5, 200, False, False)])
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_chain_that_finds_1776_probes_in_222_sites(self) -> None:
        """S3.4, part 1, 2026-12-03: nineteen runs, one of each share of block type 0, each in the seven states of S3.2
        under the design s3b — as loaded, then two captures each with all 1,776 probes zero, one, zero. The chain is
        assessed again here from the raw words of its results, against the set and the image kept with the runs:
        complete; 1,776 bits follow the probes, as many as the design has probes, all inverted, in the thirteen frames
        part 0 named; 140 bits read otherwise after the first capture than as loaded and the same at all six; six differ
        between two captures of one level; no bit is of no class; every other bit of block type 0 read the same seven
        times. Part 0's prediction is held by the chain: a hit. Nothing was graded."""
        import s3_4_chain, stage_designs, status_seen
        d = ROOT / "evidence" / "s3_4_part1_17A6"
        base = json.loads((d / "expected_s3_4f.json").read_text())
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"]},
                         {"18cd254d4915518a369bccf4ed80cecb677b4c67bfc02abff2a224c8eccf5557"}, "the image of S3.0: S3.4 has no image of its own")
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(19)],
                         ["abfade70d4da9f83ef4cd6078321c5089afa8e79f59871fbf87e77e2a830b10e", "6e607499dec52300706bcc7af4c72136f63d5614d9405af56f94db2eea67ab9d",
                          "59bdbd3b39f0553adebebdf73c7e59f339e60672c0ddf7f9c9aef9968ea8e0f2", "4bf2f4b8ec35d1caa1c50e7191c85001315d06fb98fe3dbca0bde4dfa4fd9f2f",
                          "e8318e1893da1e7ce2ef1bc9b6d943e7b8749c7ab1eea5c94d82c1d9bc570b65", "d6effdea4f23154c63f8695712c46259010547cd223a4558a704f43c5b93e959",
                          "18324f0924fbda6a53ae678b45c6717dd01c5fc4028e27c6c2419cfdadefb554", "0a088274f1960832d156a40942145abe59a3edbe2843cbab9f0d623b21ccf03b",
                          "0603f25e825ffa57b6d9aa59e10f0e38effb6712f983f9c8b4804b153366242b", "14d86898c208d0102df22dc3ac75d768c5471860cf8c7d7a13f621f15a0ed6c9",
                          "8c9e701e5890990bb679401409313ef87c658fbc6f700382da1e9129e555d724", "023002037b01e10c400e15cc363f76c821efff0d014af8594a7b57cb8f58aef7",
                          "8b4bb152318eacf48fd619c7300eb62a08dee36b6ddef1ca94b85984c1b7f394", "a19fd4fd3f34187764f234379cd430eb394f0eab7873bd4c7218e08c39e8482a",
                          "b51be8d79624ab8c9d558f486156285032cc1fd0690162efdc6b39a87ca2e814", "872b420d4917d875f4f0b0472ddec068baf8be91b2a4e79e6fc6a7bad2a146d9",
                          "066b454146fd4b541645a1578a056331e906a465afeaf5771c1a2c22fb9e732b", "f0f2999816d25743ac027f39647e3d798d67f3232a27348b32ad9c4d4877c07e",
                          "e13a1df6a06f41192e7a417cda83d976db7ea5f3d5519e25bd1fed089de60c4d"])
        known = s3_4_chain.known_of_the_device()
        stage_designs.stage()
        a = s3_4_chain.assess(d, base, known)
        self.assertEqual((a["state"], len(a["runs"]), a["set_aside"], a["shares"]), ("complete", 19, [], 19))
        found = {3: (0, 7, 0), 4: (16, 0, 0), 6: (816, 0, 0), 7: (32, 0, 0), 8: (16, 0, 0), 9: (0, 50, 0), 12: (0, 30, 6),
                 13: (32, 3, 0), 15: (800, 0, 0), 16: (16, 0, 0), 17: (32, 0, 0), 18: (16, 50, 0)}                     # inverted candidates, changed, restless
        span = ((72, 216, 0x000, 0x2a3), (68, 200, 0x300, 0x5a3), (68, 200, 0x600, 0x89b), (70, 208, 0x900, 0xba3), (70, 208, 0xc00, 0xea3), (70, 210, 0xf00, 0x11a3),
                (70, 210, 0x1200, 0x14a3), (68, 200, 0x1500, 0x17a3), (70, 208, 0x1800, 0x1aa3), (72, 216, 0x1b00, 0x4001a3), (68, 200, 0x400200, 0x40049b),
                (70, 208, 0x400500, 0x4007a3), (70, 208, 0x400800, 0x400aa3), (68, 200, 0x400b00, 0x400da3), (72, 216, 0x400e00, 0x4010a3), (68, 204, 0x401100, 0x40139d),
                (70, 208, 0x401400, 0x4016a3), (68, 200, 0x401700, 0x4019a3), (48, 144, 0x401a00, 0x401ba9))
        self.assertEqual([(r["kind"], r["share"], r["judge"], r["problems"], r["decision"], r["reads"], r["frames"], r["first"], r["last"], r["bits"]["candidate"],
                           r["bits"]["candidate_inverted"], r["bits"]["changed"], r["bits"]["restless"], r["bits"]["none"], r["none"], r["ctl0"]) for r in a["runs"]],
                         [("find", k, "PASS", [], "complete" if k == 18 else "go on", reads, frames, f"{first:#010x}", f"{last:#010x}", 0, *found.get(k, (0, 0, 0)), 0, [], "0x00000501")
                          for k, (reads, frames, first, last) in enumerate(span)])
        c = a["closing"]
        self.assertEqual((c["problems"], c["addresses_read"], c["probes_in_the_design"], c["candidates"], c["candidates_inverted"], c["outcome"][:2], c["ctl0"], c["ctl0_in_s2_2"]),
                         ([], 3864, 1776, 1776, 1776, "1:", ["0x00000501"], "0x00000501"))
        self.assertEqual(c["bits"], {"untouched": 3864 * 101 * 32 - 1922, "changed": 140, "candidate": 0, "candidate_inverted": 1776, "restless": 6, "none": 0},
                         "every bit of every frame of block type 0 has its class, and none is of no class")
        self.assertEqual((c["candidates_read_one_as_loaded_in_their_sense"], c["ones_among_the_probes_initial_values"], c["changed_listed"], c["restless_listed"]), (885, 885, 140, 6))
        # ---- what was written beside the runs when the chain closed is what the programs give now
        self.assertEqual(json.loads(json.dumps(s3_4_chain.brief(a))), json.loads((d / "chain.json").read_text()))
        f = json.loads(json.dumps(s3_4_chain.candidates_file(a, known)))
        self.assertEqual(f, json.loads((d / "candidates.json").read_text()))
        self.assertEqual((hashlib.sha256((d / "candidates.json").read_bytes()).hexdigest(), hashlib.sha256((d / "chain.json").read_bytes()).hexdigest()),
                         ("68b423271bd2a7beaac59702a11003665e58f16c631db40e55ec5b1dd595c018", "3450b2d52e9a423165fcccd0d24b162d890d9b0df32ef6c447b3c163c67c2faa"))
        # ---- the 1,776: in the thirteen frames part 0 named, every one inverted; two frames of 800 (every word but the middle
        # one: fifty rows), eleven of 16 (one row: two words). In every row the same eight bits of its first word and the same
        # eight of its second: S3.3's four in each, and next to each of them one more
        said = known["prediction"]["frames_with_places"]
        self.assertEqual((len(said), sorted(c["frames_with_candidates"]) == sorted(said)), (13, True))
        self.assertEqual(c["frames_with_candidates"], {**{far: 16 for far in ("0x00000d1f", "0x0000131f", "0x0000161f", "0x0000169f", "0x0000181f", "0x00400d1f",
                                                                          "0x00400d9f", "0x0040149f", "0x0040179f", "0x0040199f", "0x00401a9f")},
                                                       "0x0000121f": 800, "0x0040121f": 800})
        self.assertEqual({e["inverted"] for e in f["places"]}, {True})
        self.assertEqual(sum(1 - e["as_loaded"] for e in f["places"]), 885, "read in their sense: inverted")
        s3_3 = {55: [3, 6, 22, 28], 56: [1, 9, 19, 26]}                                   # S3.3's eight places, words 55 and 56 of 0x00000d1f
        first, second = [3, 4, 5, 6, 22, 23, 28, 29], [1, 2, 9, 10, 19, 20, 26, 27]
        for mine, theirs in ((first, s3_3[55]), (second, s3_3[56])):
            self.assertTrue(set(theirs) <= set(mine))
            self.assertEqual(sorted(sum(1 for t in theirs if abs(b - t) == 1) for b in mine if b not in theirs), [1, 1, 1, 1], "each of the other four is next to one of S3.3's")
        for far, n in c["frames_with_candidates"].items():
            here = [e for e in f["places"] if e["far"] == far]
            words = sorted({e["word"] for e in here})
            self.assertEqual(words, [w for w in range(101) if w != 50] if n == 800 else [words[0], words[0] + 1], far)
            self.assertEqual(sorted((e["word"], e["bit"]) for e in here), [(w, b) for i in range(0, len(words), 2) for w, bits in ((words[i], first), (words[i + 1], second)) for b in bits], far)
        self.assertEqual(sorted({e["word"] for e in f["places"] if e["far"] == "0x00000d1f"}), [55, 56], "S3.2's frame and words under s3a")
        # ---- part 0's prediction, held by the chain: a hit, form by form
        p = c["prediction"]
        self.assertEqual(((p["slicem"]["places_said"], p["slicem"]["candidates_among_them"], p["slicem"]["not_candidates"], p["slicem"]["sense_said_for"], p["slicem"]["in_the_other_sense"]),
                          (p["slicel"]["candidates_that_are_no_place_said"], p["slicel"]["in_the_columns_said"], p["slicel"]["outside_them"]), p["says"][:4]),
                         ((888, 888, 0, 232, 0), (888, 888, 0), "hit:"))
        self.assertEqual([(x["half"], x["census_column"], x["said"], x["found"]) for x in p["slicel"]["by_column"]],
                         [(h, col, n, n) for h, col, n in (("bottom", 26, 8), ("bottom", 27, 8), ("bottom", 36, 400), ("bottom", 41, 8), ("bottom", 47, 8), ("bottom", 51, 8),
                                                            ("bottom", 53, 8), ("top", 26, 8), ("top", 36, 400), ("top", 38, 8), ("top", 44, 8), ("top", 45, 8), ("top", 48, 8))])
        # ---- the six that differ between two captures of one level: as in S3.2, twice the same three bits eight words
        # apart, and read inverted they count the states of the run, 0 to 6
        self.assertEqual([(e["far"], e["word"], e["bit"], e["readings"], e["run"]) for e in f["restless"]],
                         [(far, w + k, b + db, readings, "run12") for far, w, db in (("0x00400a1f", 95, 0), ("0x00400a9f", 95, 1))
                          for k, b, readings in ((0, 3, "1010101"), (0, 28, "1100110"), (1, 1, "1111000"))])
        for far in ("0x00400a1f", "0x00400a9f"):
            three = [e["readings"] for e in f["restless"] if e["far"] == far]
            self.assertEqual([sum((1 - int(three[i][s])) << i for i in range(3)) for s in range(7)], list(range(7)))
        # ---- the 140 that changed and stayed: the same 100 as in S3.2, bit for bit; the other 40 in six frames, every one read 1 as loaded
        changed = f["changed_and_the_same_at_every_capture"]
        edge = {half + low for half in ("0x0000", "0x0040") for low in ("1b9c", "1b9d")}
        s3_2 = json.loads((ROOT / "evidence" / "s3_2_17A6_2026-11-30" / "candidates.json").read_text())["changed_and_the_same_at_every_capture"]
        self.assertEqual(sorted((e["far"], e["word"], e["bit"], e["as_loaded"]) for e in changed if e["far"] in edge),
                         sorted((e["far"], e["word"], e["bit"], e["as_loaded"]) for e in s3_2 if e["far"] in edge))
        self.assertEqual(sum(1 for e in changed if e["far"] in edge), 100)
        others = [e for e in changed if e["far"] not in edge]
        self.assertEqual((len(others), sum(e["as_loaded"] for e in others)), (40, 40))
        self.assertEqual({far: sum(1 for e in others if e["far"] == far) for far in sorted({e["far"] for e in others})},
                         {"0x0000099f": 3, "0x00000a9f": 4, "0x0040099f": 9, "0x00400a1f": 7, "0x00400a9f": 14, "0x00400b9f": 3})
        self.assertEqual(sorted((e["far"], e["word"], e["bit"]) for e in others if e["far"].startswith("0x0000")),
                         [("0x0000099f", 0, 4), ("0x0000099f", 0, 5), ("0x0000099f", 0, 23), ("0x00000a9f", 1, 1), ("0x00000a9f", 1, 26), ("0x00000a9f", 2, 28), ("0x00000a9f", 3, 1)])
        # ---- every frame with a bit that follows the probes, or differs between captures, or is one of the 40: the same lowest seven bits of its address
        self.assertEqual({int(far, 16) & 0x7F for far in list(c["frames_with_candidates"]) + [e["far"] for e in f["restless"] + others]}, {0x1F})
        # ---- the nineteen runs: whole, saved, pulled; the design from its own side; six captures in each
        not_as_loaded = {int(e["far"], 16) for e in f["places"] + f["restless"] + changed}
        self.assertEqual(len(not_as_loaded), 23)
        pieces_again, with_bit_5, reads_of_them = [], {}, set()
        for k in range(19):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"]),
                             ("PASS", [], [], True, "50033004", "0x0"), k)
            self.assertEqual(rec["board_crc32"], rec["host_crc32"], k)
            self.assertEqual((v["header"]["anomalies"], {r["code"] for r in v["records"]}, v["header"]["int_sts_final"], v["reference_frame"]),
                             (0, {"0x0"}, "50033004", {"same_first_and_last": True, "bits_that_differ": 0}), k)
            pl = v["pl"]
            self.assertEqual((pl["id"], pl["code"], pl["states_gone_through"], pl["operations"], [x["word"] for x in pl["captures"]], {x["stop"] for x in pl["captures"]}),
                             ("0x53334231", "0x0", 7, 6, ["0x0000", "0x0000", "0x00ff", "0x00ff", "0x0000", "0x0000"], {1}), k)
            self.assertEqual(pl["probes_read"], ["0x001f00ff"] * 2 + ["0x00000000"] * 6 + ["0x0000ffff"] * 6 + ["0x00000000"] * 6, k)
            self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear")
            pieces_again += [(k, x["piece"]) for x in rec["pull"]["repeated"]]
            # bit 5: after every read, in a state with a capture behind it, that delivers a frame with a bit in it that is not as loaded — and after no other record
            shown = [r["index"] for r in v["records"] if any(int(w, 16) & 0x20 for w in r["int_sts"])]
            theirs = [r for r in v["records"] if r["kind"] == "target" and any(int(r["far"], 16) + i in not_as_loaded for i in range(r["frames"]))]
            self.assertEqual(shown, [r["index"] for r in theirs if 1 <= r["state"] <= 6], k)
            self.assertEqual(shown, c["bit_5"].get(f"run{k:02d}", []), k)
            reads_of_them |= {(k, r["far"]) for r in theirs}
            with_bit_5[k] = len(shown)
        self.assertEqual((pieces_again, c["bit_5_still_set_after_clearing"]), ([(0, 51), (3, 4), (4, 88), (10, 30), (14, 46), (18, 59)], {}))
        self.assertEqual({k: n for k, n in with_bit_5.items() if n}, {3: 12, 4: 6, 6: 12, 7: 12, 8: 6, 9: 6, 12: 18, 13: 18, 15: 6, 16: 6, 17: 12, 18: 12})
        self.assertEqual((len(reads_of_them), sum(with_bit_5.values())), (21, 6 * 21), "21 reads hold the 23 frames, each in six states")
        self.assertEqual((d / "resets_console.log").read_bytes().count(b"<<TX b'reset\\r'>>"), 19)
        listed = json.loads((d / "status_seen.json").read_text())
        seen = [status_seen.seen(json.loads(x.read_text())) for x in status_seen.verdicts(d)]
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"], sum(s["status_words"] for s in seen)), (seen, [5], 45918))
        self.assertEqual([Path(r).name for r in listed["runs_with_such_a_bit"]], [f"run{k:02d}" for k in (3, 4, 6, 7, 8, 9, 12, 13, 15, 16, 17, 18)])
        self.assertEqual({b["stayed_once_it_showed"] for s in seen for b in s["bits"]}, {False})
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_chain_that_says_which_place_is_which_of_1776_probes(self) -> None:
        """S3.4, part 2, 2026-12-04: two runs over the reads of part 1 that hold its 1,776 places, each in 71 states of
        s3b — as loaded, and 35 words of the probes captured twice: every probe zero, the eleven codes of a probe's number
        and their opposites, each position one alone, every probe one, the initial values written back, the kinds
        driven, every probe zero again. The chain is assessed again here from the raw words, against the set (kept with
        the runs after them, and shown here to be the one they were made with) and the image: complete, outcome 7 —
        each of the 1,776 places follows exactly one probe and each probe has one, all inverted; 222 sites whole; the
        rule's five parts obeyed by every site; part 0's prediction a hit probe by probe. Nothing was graded."""
        import jsonschema
        import s3_4_chain2, stage_designs, status_seen
        d = ROOT / "evidence" / "s3_4_part2_17A6"
        base = json.loads((d / "expected_s3_4w.json").read_text())
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"]},
                         {"18cd254d4915518a369bccf4ed80cecb677b4c67bfc02abff2a224c8eccf5557"}, "the image of S3.0: S3.4 has no image of its own")
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(2)],
                         ["fcfe9755dc767965f0f24d8fe09cee17657d001a0308b5c3be3f0256235a38d0", "3dec823a0c3f0472d657ed3d311b808aca506fe1a4888e243a91af2b98123f4f"])
        known = s3_4_chain2.known_of_the_device()
        part_1 = json.loads((ROOT / "evidence" / "s3_4_part1_17A6" / "candidates.json").read_text())
        self.assertEqual(known["candidates"], part_1, "part 1's file, where its chain wrote it")
        stage_designs.stage()
        a = s3_4_chain2.assess(d, base, known)
        self.assertEqual((a["state"], len(a["runs"]), a["set_aside"], a["shares"]), ("complete", 2, [], 2))
        self.assertEqual([(r["kind"], r["share"], r["judge"], r["problems"], r["decision"], r["reads"], r["frames"], r["first"], r["last"], r["ctl0"], r["bits"]) for r in a["runs"]],
                         [("tell", 0, "PASS", [], "go on", 7, 21, "0x00000d1e", "0x00400d20", "0x00000501",
                           {"untouched": 21 * 101 * 32 - 896, "changed": 0, "follows": 0, "follows_inverted": 896, "restless": 0, "none": 0}),
                          ("tell", 1, "PASS", [], "complete", 6, 18, "0x00400d9e", "0x00401aa0", "0x00000501",
                           {"untouched": 18 * 101 * 32 - 880, "changed": 0, "follows": 0, "follows_inverted": 880, "restless": 0, "none": 0})])
        c = a["closing"]
        self.assertEqual((c["problems"], c["probes_in_the_design"], c["places_of_part_1"], c["follow"], c["probes_with_one_place"], c["probes_without_a_place"],
                          c["probes_with_more_than_one"], c["sites_whole"], c["sites_not_whole"], c["frames_read"], c["outcome"][:2], c["ctl0"], c["ctl0_in_part_1"]),
                         ([], 1776, 1776, 1776, 1776, 0, 0, 222, [], 39, "7:", ["0x00000501"], "0x00000501"))
        self.assertEqual(c["inverted_by_kind"], {f"{site}, {kind}": {"inverted": n, "as_it_is": 0} for site, kind, n in (
            ("SLICEM", "FDRE", 232), ("SLICEM", "FDSE", 224), ("SLICEM", "FDCE", 216), ("SLICEM", "FDPE", 216),
            ("SLICEL", "FDPE", 224), ("SLICEL", "FDRE", 224), ("SLICEL", "FDSE", 224), ("SLICEL", "FDCE", 216))}, "outcome 9 not met: every kind reads inverted")
        self.assertEqual((c["as_loaded_again"], c["bit_5_still_set_after_clearing"]),
                         ({f"run{k:02d}": {"states": [65, 66], "bits_that_differ": 0} for k in range(2)}, {}))
        # ---- what was written beside the runs when the chain closed is what the programs give now
        self.assertEqual(json.loads(json.dumps(s3_4_chain2.brief(a))), json.loads((d / "chain.json").read_text()), "and so the set kept with the runs is theirs")
        docs = s3_4_chain2.written(a, known)
        self.assertEqual(sorted(docs), ["ff_map.json", "rule.json"])
        for name, doc in docs.items():
            self.assertEqual(json.loads(json.dumps(doc)), json.loads((d / name).read_text()), name)
        self.assertEqual([hashlib.sha256((d / name).read_bytes()).hexdigest() for name in ("chain.json", "ff_map.json", "rule.json")],
                         ["5e79099697521d654c2491ffaeaabb9da06f2b49553a2ba1e657db91ea8906e3", "c580257cbc755cf39630c1908c39dfc58432dd17a4c170474619cca2c55022ee",
                          "bd5bbb0def86221216fb99c233db7ba95e9afef7e55e5c70677e8f0801c5d7a5"])
        # ---- the description: of the schema, an entry for every probe, at part 1's places, each in part 1's sense and reading
        m = json.loads((d / "ff_map.json").read_text())
        jsonschema.validate(m, json.loads((ROOT / "schemas" / "ff_map_v2.schema.json").read_text()))
        self.assertEqual((m["design"], m["sites_described"], m["sites_of_the_design_not_described"], [e["probe"] for e in m["entries"]]), ("s3b", 222, [], list(range(1776))))
        self.assertEqual(sorted((e["far"], e["word"], e["bit"], e["inverted"], e["as_loaded"]) for e in m["entries"]),
                         sorted((e["far"], e["word"], e["bit"], e["inverted"], e["as_loaded"]) for e in part_1["places"]))
        self.assertEqual({e["initial_value"] ^ e["as_loaded"] for e in m["entries"]}, {1}, "as loaded each reads its probe's initial value, inverted")
        # ---- the slice: one layout of the eight for each kind of site, whatever the kind of flip-flop; SLICEM's is S3.3's
        layout = {"SLICEM": {"AFF": (0, 3), "BFF": (0, 28), "CFF": (1, 1), "DFF": (1, 26), "A5FF": (0, 6), "B5FF": (0, 22), "C5FF": (1, 9), "D5FF": (1, 19)},
                  "SLICEL": {"AFF": (0, 4), "BFF": (0, 29), "CFF": (1, 2), "DFF": (1, 27), "A5FF": (0, 5), "B5FF": (0, 23), "C5FF": (1, 10), "D5FF": (1, 20)}}
        s3_3 = json.loads((ROOT / "evidence" / "s3_3_17A6_2026-12-01" / "ff_map.json").read_text())
        self.assertEqual({e["position"]: (e["word"] - 55, e["bit"]) for e in s3_3["entries"]}, layout["SLICEM"])
        for e in m["entries"]:
            site = [x for x in m["entries"] if x["site"] == e["site"]]
            first = min(x["word"] for x in site)
            self.assertEqual((e["word"] - first, e["bit"]), layout[e["kind_of_site"]][e["position"]], e["probe"])
        rule = json.loads((d / "rule.json").read_text())
        self.assertEqual({k: {p["position"]: (p["word_of_the_site_s"], p["bit"]) for p in v} for k, v in rule["the_slice"]["positions"].items()}, layout)
        # ---- the rule: five parts, each obeyed by every site measured; beside S2.5's LUT RAM, the frame before its four
        self.assertEqual((rule["sites_measured"], rule["sites_of_the_design_not_measured"], rule["obeyed_by_every_site_measured"], rule["one_rule"]),
                         (222, 0, {"the_slice": True, "the_sense": True, "the_half": True, "the_column": True, "the_word": True}, True))
        self.assertEqual((rule["the_sense"]["the_same_for_every_kind"], set(rule["the_sense"]["inverted"].values())), (True, {True}))
        self.assertEqual((rule["the_column"]["frame_of_its_column"], rule["the_column"]["frames_of_the_column"]), ({"SLICEL": 31, "SLICEM": 31}, {"SLICEL": 36, "SLICEM": 36}))
        self.assertEqual(rule["the_column"]["measured"], {str(x + i): col for x, col in ((10, 26), (12, 27), (16, 36), (20, 38), (24, 41), (28, 44), (30, 45), (32, 47),
                                                                                        (34, 48), (38, 51), (42, 53)) for i in (0, 1)})
        self.assertEqual((rule["the_half"]["rows"], rule["the_word"]["the_one_word_more_after_row"]), ({"0 to 49": ["bottom"], "50 to 99": ["top"]}, {"SLICEL": [24], "SLICEM": [24]}))
        self.assertEqual({k: v for k, v in rule["beside_the_lut_ram"].items() if k not in ("says", "from")},
                         {"sites_measured_by_both": 110, "the_same_words_as_the_lut_ram": 110, "sites_in_more_than_one_frame": 0, "frames_from_the_lowest_of_the_lut_ram": [-1]})
        # ---- part 0's prediction, held probe by probe
        p = c["prediction"]
        self.assertEqual((p["slicem"], p["slicel"], p["not_where_it_said"], p["says"][:4]),
                         ({"probes": 888, "found": 888, "at_the_place_said": 888, "sense_said_for": 232, "in_the_sense_said": 232},
                          {"probes": 888, "found": 888, "in_the_column_said": 888}, 0, "hit:"))
        said = {q["probe"]: (q["far"], q["word"], q["bit"]) for s in known["prediction"]["sites"] for q in s.get("probes", [])}
        self.assertEqual(len(said), 888)
        self.assertEqual({e["probe"]: (e["far"], e["word"], e["bit"]) for e in m["entries"] if e["probe"] in said}, said)
        # ---- the two runs: whole, saved, pulled; the design from its own side; 70 captures in each
        frames = [f for k in range(2) for f in json.loads((d / f"run{k:02d}" / "verdict.json").read_text())["finding"]["frames_read"]]
        self.assertEqual(sorted({int(f, 16) & ~0x7F | 0x1F for f in frames}), sorted(int(f, 16) for f in part_1["frames_with_candidates"]), "each read: the frame of part 1's places and its two neighbours")
        for k, (words, records) in enumerate(((241848, 501), (207768, 430))):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"], rec["result_words"],
                              rec["pull"]["repeated"], rec["stage"]), ("PASS", [], [], True, "50033004", "0x0", words, [], "s3_4w"), k)
            self.assertEqual(rec["board_crc32"], rec["host_crc32"], k)
            self.assertEqual((v["header"]["anomalies"], v["header"]["records"], {r["code"] for r in v["records"]}, v["header"]["int_sts_final"], v["reference_frame"]),
                             (0, records, {"0x0"}, "50033004", {"same_first_and_last": True, "bits_that_differ": 0}), k)
            self.assertEqual(v["criterion"], {"met": True, "places_of_part_1_in_the_frames_read": (896, 880)[k], "follow": (896, 880)[k], "places_are_those_of_part_1": True,
                                              "one_bit_a_probe": True, "initial_values_as_loaded": True}, k)
            pl = v["pl"]
            self.assertEqual((pl["id"], pl["code"], pl["states_gone_through"], pl["operations"], len(pl["captures"]), {x["stop"] for x in pl["captures"]}, len(pl["probes_read"])),
                             ("0x53334231", "0x0", 71, 70, 70, {1}, 212), k)
            self.assertEqual(pl["probes_read"][:2], ["0x001f00ff"] * 2, k)
            self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear")
            # bit 5: after every read of the states with a capture behind them, but those two in which the initial values were written back
            shown = [r["index"] for r in v["records"] if any(int(w, 16) & 0x20 for w in r["int_sts"])]
            self.assertEqual(shown, [r["index"] for r in v["records"] if r["kind"] == "target" and 1 <= r["state"] <= 70 and r["state"] not in (65, 66)], k)
            self.assertEqual(c["bit_5_after_states"][f"run{k:02d}"], [s for s in range(1, 71) if s not in (65, 66)], k)
        self.assertEqual((d / "resets_console.log").read_bytes().count(b"<<TX b'reset\\r'>>"), 2)
        listed = json.loads((d / "status_seen.json").read_text())
        seen = [status_seen.seen(json.loads(x.read_text())) for x in status_seen.verdicts(d)]
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"], sum(s["status_words"] for s in seen)), (seen, [5], 4659))
        self.assertEqual({b["stayed_once_it_showed"] for s in seen for b in s["bits"]}, {False})
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_chain_that_says_which_place_is_which_cell_at_110_sites(self) -> None:
        """S2.5, part 2, 2026-11-24: the code run and the sixteen runs of the singles, every write to every site at once.
        The chain is assessed again here from the raw words of its results, over what part 1's stored runs give:
        complete; every one of the 28,160 places follows one cell as it is, the cell its place in the loaded word says;
        every cell confirmed at every site by its single. The 28,160 entries follow from the site's name by the rule the
        account sets down and nothing else; of that rule's five parts the column is the one that is not one rule. At
        the site of S2.3 the entries are S2.3's. Bit 5 of the status follows one rule read by read. Nothing was
        graded."""
        import re
        import s1a_run, s2_5_chain2, s2_5_table, stage_designs, status_seen
        d = ROOT / "evidence" / "s2_5b_17A6"
        bases = {stage: json.loads((d / f"expected_{stage}.json").read_text()) for stage in ("s2_5c", "s2_5s")}
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest()} | {b["image_sha256"] for b in bases.values()},
                         {"8bf3799cd5a29b92d9196dfd432e8e4db13e977000bc67503c69cba819e62a8b"})
        self.assertEqual(hashlib.sha256(b"".join(hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).digest() for k in range(17))).hexdigest(),
                         "26b3db316fac63237c985c534069b4c1b2a6a59dbd0f418e3e3ce73c3f9551f9", "the seventeen results, by the hash of their hashes in order")
        # Found 2026-11-25, when the mutant tool's unmutated tree did not pass: part 1 is taken again with its set as the
        # image's tests write it, and in a tree just copied (or just cloned) nothing is built when this test is run — the
        # tests of this file come before the image's. So the image and the sets are built here, as the audit builds them.
        sys.path.insert(0, str(ROOT / "tests"))
        import test_s1b2 as row_tests
        row_tests.the_set()
        known = s1a_run.known_for("s2_5c")              # what part 1 found, taken again from its stored runs (section 48)
        stage_designs.stage()
        a = s2_5_chain2.assess(d, bases, known)
        self.assertEqual((a["state"], len(a["runs"]), a["set_aside"]), ("complete", 17, []))
        self.assertEqual([(r["kind"], r["share"], r["decision"], r["states"], r["reads"], r["frames"], r["bits"], r["ctl0"]) for r in a["runs"]],
                         [("code", None, "go on", 18, 24, 72, {"still": 204544, "follow": 28160, "follow_inverted": 0, "irregular": 0}, "0x00000501")]
                         + [("singles", k, "complete" if k == 15 else "go on", 18, 24, 72, {"still": 230944, "follow": 1760, "follow_inverted": 0, "irregular": 0}, "0x00000501") for k in range(16)])
        code = a["closing_of_the_code_run"]
        self.assertEqual((code["problems"], code["bits_that_follow"], code["inverted"], code["candidates_of_part_1"], code["places_part_1_did_not_have_n"], code["candidates_of_part_1_that_follow_no_cell_n"],
                          code["places_shown_the_other_way_than_in_part_1_n"], code["bits_that_follow_and_are_of_no_memory_found_n"], code["sites_with_a_table"], code["sites_without_a_table"], code["outcome"][:2]),
                         ([], 28160, 0, 28160, 0, 0, 0, 0, 110, [], "7:"))
        c = a["closing"]
        self.assertEqual({k: v for k, v in c.items() if k != "bit_5"},
                         {"sites": 110, "cells_a_site": 256, "places": 28160, "cells_confirmed_at_every_site": 256, "contradictions": 0,
                          "outcome": "7 and 9: a table for every site, and every cell confirmed at every site by its single", "ctl0": ["0x00000501"], "ctl0_in_part_1": "0x00000501"})
        # ---- what was written beside the runs is what the programs give now
        self.assertEqual(json.loads(json.dumps(s2_5_chain2.brief(a))), json.loads((d / "chain.json").read_text()))
        self.assertEqual(json.dumps(a["table"], indent=1) + "\n", (d / "table" / "table.json").read_text())
        self.assertEqual(s2_5_table.dump(s2_5_chain2.ram_map_file(a, bases, known)), (d / "ram_map.json").read_text())
        rule = s2_5_chain2.rule_file(a, known, json.loads(s2_5_chain2.BUILD_RECORD.read_text()), s2_5_chain2.sites_of_the_kind())
        self.assertEqual(json.dumps(rule, indent=1) + "\n", (d / "rule.json").read_text())
        self.assertEqual([hashlib.sha256((d / name).read_bytes()).hexdigest() for name in ("table/table.json", "ram_map.json", "rule.json")],
                         ["760de3a6efa0703c89e0c5a269d57fc551a41d6b057339d3b24c7c7dca4471bb", "4386407d8d2277f27907febb8359c2c22a890cfadf669655508551d48b5b34e2",
                          "7b4cec63521356cf48f37973967b50ab93f77e7b0a81ea0db7d1663390bc3165"])
        doc = json.loads((d / "ram_map.json").read_text())
        self.assertEqual((doc["counts"], doc["label"], len(doc["entries"])), ({"confirmed": 28160, "decoded": 0, "contradiction": 0}, "closed-book", 28160))
        # ---- the rule: four of its five parts are obeyed by every site measured, the column is not
        self.assertEqual((rule["obeyed_by_every_site_measured"], rule["one_rule"], rule["sites_measured"], rule["sites_of_this_kind_not_measured"]),
                         ({"the_six_moves": True, "the_position": True, "the_half": True, "the_column": False, "the_word": True}, False, 110, 1390))
        self.assertEqual((rule["the_word"]["the_one_word_more_after_row"], rule["the_word"]["rows_measured"]), ([24], 50))
        self.assertEqual({int(x): int(v[0]) for x, v in rule["the_column"]["measured"].items()}, {10: 26, 12: 27, 16: 36, 20: 38, 24: 41, 28: 44, 30: 45, 32: 47, 34: 48, 38: 51, 42: 53})
        import s2_2_shares
        lay = s2_2_shares.layout(known["census"])
        wide = {half: [lay["column"][col[0]][3] for col in s2_2_shares.columns(lay) if lay["column"][col[0]][1] == half and len(col) == 36] for half in ("bottom", "top")}
        self.assertEqual((len(wide["bottom"]), wide["bottom"], [n for n in range(26, 34) if n not in wide["bottom"]]), (41, wide["top"], []), "41 columns of 36 frames a half; the census's 26 to 33 are eight of them")
        self.assertEqual({x: wide["bottom"].index(n) - x // 2 for x, n in ((int(x), int(v[0])) for x, v in rule["the_column"]["measured"].items())},
                         {10: 13, 12: 13, 16: 19, 20: 19, 24: 19, 28: 19, 30: 19, 32: 19, 34: 19, 38: 19, 42: 19}, "X16 to X42 on the line of the prediction, X10 and X12 six columns lower")
        # ---- the 28,160 entries, from the site's name and the cell by the account's rule and nothing else (RESULT.md)
        name = {s["site"]: s["name"] for s in doc["sites"]}
        lowest = {10: 0x00400d20, 12: 0x00400da0, 20: 0x00001320, 24: 0x004014a0, 28: 0x00001620, 30: 0x000016a0, 32: 0x004017a0, 34: 0x00001820, 38: 0x004019a0, 42: 0x00401aa0}
        position = {0: (1, 16), 1: (0, 0), 2: (0, 16), 3: (1, 0)}       # the design's memory k: which of the row's two words, and the half's lowest bit — D, A, B, C by the build's names
        moves = {0: (1, 0), 1: (0, -1), 2: (0, -2), 3: (-2, 0), 4: (0, -4), 5: (0, -8)}
        for e in doc["entries"]:
            x, y = (int(n) for n in re.fullmatch(r"SLICE_X(\d+)Y(\d+)", name[e["site"]]).groups())
            low = lowest[x] if x != 16 else 0x00401220 if y < 50 else 0x00001220
            self.assertEqual(low >> 22 & 1, 1 if y < 50 else 0, "rows 0 to 49 in the half of the addresses 0x0040…")
            r, (word, half), address = y % 50, position[e["memory"]], e["ram_address"]
            self.assertEqual(tuple(int(n, 0) for n in e["address"].split("/")),
                             (low + 2 + sum(moves[i][0] for i in range(6) if address >> i & 1), 2 * r + (1 if r > 24 else 0) + word, half + 15 + sum(moves[i][1] for i in range(6) if address >> i & 1)), e)
            self.assertEqual((e["cell"], e["inverted"], e["state"], e["confidence"]), (64 * e["memory"] + address, False, "confirmed", 2), e)
        self.assertEqual(len({e["address"] for e in doc["entries"]}), 28160)
        self.assertEqual({tuple(m["position"] for m in s["memories"]) for s in rule["sites"]}, {("D6LUT", "A6LUT", "B6LUT", "C6LUT")})
        # ---- the site of S2.3, in another design on another day: the same 256 entries
        s2_3 = {e["address"]: (e["memory"], e["ram_address"]) for e in json.loads((ROOT / "evidence" / "s2_3_17A6_2026-11-23" / "ram_map.json").read_text())["entries"]}
        self.assertEqual({e["address"]: (e["memory"], e["ram_address"]) for e in doc["entries"] if name[e["site"]] == "SLICE_X16Y30"}, s2_3)
        # ---- the seventeen runs: whole, saved, pulled; every site as held after every pass; nothing to one site alone
        frame_of = {e["cell"]: int(e["address"].split("/")[0], 0) & 3 for e in doc["entries"]}            # the same at every site: which of its group's four frames a cell lies in
        groups = sorted({int(e["address"].split("/")[0], 0) & ~3 for e in doc["entries"]})
        pieces_again, with_bit_5 = 0, 0
        for k in range(17):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"], rec["result_words"]),
                             ("PASS", [], [], True, "50033004", "0x0", 222566 if k == 0 else 219110), k)
            self.assertEqual(rec["board_crc32"], rec["host_crc32"], k)
            self.assertEqual((v["header"]["anomalies"], {r["code"] for r in v["records"]}, len(v["records"]), v["finding"]["states_read_whole"]), (0, {"0x0"}, 436, 18), k)
            self.assertEqual((v["pl"]["code"], v["pl"]["passes_the_sites_held_through"], v["pl"]["writes_counted"], v["pl"]["sites"], v["pl"]["id"]), ("0x0", 18, 960 if k == 0 else 96, 110, "0x53324231"), k)
            self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear")
            pieces_again += len(rec["pull"]["repeated"])
            # bit 5: in a state with one cell one at every site and every other zero, after the one read of each group that delivers the
            # frame the cell lies in (the read that ends with the group's lowest frame, or the read of its other three) — and after no other
            states = v["run"]["states"]
            self.assertEqual(states, ["base"] + ([f"single {16 * (k - 1) + j}" for j in range(16)] if k else [f"code {j // 2}{' complement' if j % 2 else ''}" for j in range(16)]) + ["base"], k)
            shown = [r["index"] for r in v["records"] if any(int(w, 16) & 0x20 for w in r["int_sts"])]
            want = [r["index"] for r in v["records"] if r["kind"] == "target" and r["state"] < 18 and states[r["state"]].startswith("single")
                    and int(r["far"], 16) in [g - 2 if frame_of[int(states[r["state"]].split()[1])] == 0 else g + 1 for g in groups]]
            self.assertEqual((shown, len(shown)), (want, 192 if k else 0), k)
            self.assertEqual(shown, c["bit_5"].get(f"run{k:02d}", []), k)
            with_bit_5 += len(shown)
        self.assertEqual((pieces_again, with_bit_5, len(groups), sum(1 for f in frame_of.values() if f == 0)), (2, 256 * 12, 12, 64))
        self.assertEqual((d / "resets_console.log").read_bytes().count(b"<<TX b'reset\\r'>>"), 17)
        listed = json.loads((d / "status_seen.json").read_text())
        seen = [status_seen.seen(json.loads(f.read_text())) for f in status_seen.verdicts(d)]
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"], [s["status_words"] for s in seen]), (seen, [5], [2182] * 17))
        self.assertEqual([(Path(r["run"]).name, [(b["bit"], b["words_with_it"], b["stayed_once_it_showed"]) for b in r["bits"]]) for r in listed["by_run"]],
                         [("run00", [])] + [(f"run{k:02d}", [(5, 768, False)]) for k in range(1, 17)])
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_chain_that_finds_the_shift_registers_bits(self) -> None:
        """S2.4, part 1, 2026-11-23: eight runs, one of each share of block type 0, each in the three states of the
        design's shift registers all zero, all one, all zero. The chain is assessed again here from the raw words of
        its results, against the set and the image kept with the runs: complete; 256 bits follow, 128 as they are and
        128 inverted, all in one run and in four frames next to each other; every other bit still; the registers read
        back as shifted before and after every pass, the RAM zero. The prediction made before the board was asked is a
        hit. Nothing was graded."""
        import s1a_run, s2_4_chain, stage_designs, status_seen
        d = ROOT / "evidence" / "s2_4_17A6_2026-11-23"
        base = json.loads((d / "expected_s2_4f.json").read_text())
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"]},
                         {"8bf3799cd5a29b92d9196dfd432e8e4db13e977000bc67503c69cba819e62a8b"}, "the image of section 32: S2.4 has no image of its own")
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(8)],
                         ["ccaad522a868bdb6adaa45941d2f23b744b7b5403645654ac436624bac29d221", "d74f07b36e89cc3803e238e5e7c40d6cadce630d8cc1ea520c777c2a4a9a7820",
                          "873f188ad071af8f46def14d0d08be843c8e5533cc2dbda820bcdc38b7e47060", "93a3c626eebe70e95375b871c9993af0c1594ecec62f3b6f07ee89b647f278f5",
                          "fb57e2daaeb8f31001e989e1fb1254b112fb610655fbb12367e37753ba3a2c0b", "1d184bfd13a35dbc09ceb834e888abb410bedb7e515c42c5215ee707127c0cb6",
                          "b98d22b36bb7990bfc80b20e89c569c356db02b5a1e04b9061e0e8a891588b10", "9640e6e7709cc1d1f78fcdbb6d59b1b4bd3cc2685e588f035861f9c1c035f0f3"])
        known = s2_4_chain.known_of_the_device()
        self.assertEqual((known["ctl0_in_s2_2"], len(known["frames_before"]), known["prediction"]["says"][:6]), ("0x00000501", 3864, "found:"))
        stage_designs.stage()                           # the chain holds the staged design to the set
        a = s2_4_chain.assess(d, base, known)
        self.assertEqual((a["state"], len(a["runs"]), a["set_aside"]), ("complete", 8, []))
        self.assertEqual([(r["share"], r["judge"], r["ctl0"], r["decision"], r["reads"], r["frames"], r["bits"]["follow"], r["bits"]["follow_inverted"], r["bits"]["irregular"],
                           r["elsewhere"], r["bit_5_shown_after_records"]) for r in a["runs"]],
                         [(k, "PASS", "0x00000501", "complete" if k == 7 else "go on", reads, frames, 128 if k == 3 else 0, 128 if k == 3 else 0, 0, [], [])
                          for k, (reads, frames) in enumerate(((174, 516), (174, 516), (174, 520), (176, 524), (172, 508), (176, 524), (172, 512), (82, 244)))])
        c = a["closing"]
        self.assertEqual((c["problems"], c["addresses_read"], c["outputs_in_the_design"], c["candidates"], c["candidates_as_they_are"], c["candidates_inverted"], c["outcome"][:2]),
                         ([], 3864, 128, 256, 128, 128, "2:"))
        self.assertEqual((c["ctl0"], c["ctl0_in_s2_2"], c["bit_5"], c["frames_that_read_otherwise_than_in_s2_2_elsewhere"]), (["0x00000501"], "0x00000501", {}, []))
        self.assertEqual(c["frames_with_candidates"], {f"0x{f:08x}": 64 for f in range(0x1820, 0x1824)})
        self.assertEqual(c["prediction"], {"places_named": 128, "candidates_among_them_that_follow_as_named": 128,
                                           "says": "hit: every place the prediction names is a candidate that follows the way it names", "not_such": []})
        # ---- what was written beside the runs when the chain closed is what the programs give now
        self.assertEqual(json.loads(json.dumps(s2_4_chain.brief(a))), json.loads((d / "chain.json").read_text()))
        self.assertEqual(json.loads(json.dumps(s2_4_chain.candidates_file(a, known))), json.loads((d / "candidates.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "candidates.json").read_bytes()).hexdigest(), "ddc123edce05375959232056d045124ec9c8d531b02dae17772fda3f215ebf48")
        # ---- the candidates, read by the rule of S2.3 (the account, section 41): register k is a half word of word 40 or
        # 41 in the four frames, as a memory of the RAM is in its four; of its 64 places the 32 at the odd addresses follow
        # as they are — the prediction — and the 32 at the even addresses follow inverted. None is a place of the RAM.
        rule = [(2 + (x & 1) - 2 * (x >> 3 & 1), 15 - ((x >> 1 & 1) + 2 * (x >> 2 & 1) + 4 * (x >> 4 & 1) + 8 * (x >> 5 & 1))) for x in range(64)]
        want = {(f"0x{0x1820 + f:08x}", 40 + k // 2, 16 * (k % 2) + b): bool(1 - address % 2) for k in range(4) for address, (f, b) in enumerate(rule)}
        self.assertEqual({(x["far"], x["word"], x["bit"]): x["inverted"] for x in c["found"]}, want)
        self.assertEqual(({x["run"] for x in c["found"]}, len(want)), ({"run03"}, 256))
        ram = json.loads((ROOT / "evidence" / "s2_2_17A6_2026-11-22" / "candidates.json").read_text())["places"]
        self.assertEqual({(x["far"], x["word"], x["bit"]) for x in ram} & set(want), set())
        # ---- the eight runs: whole, saved, pulled; the registers as shifted through every pass, the RAM zero wherever read
        again = 0
        for k in range(8):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"]),
                             ("PASS", [], [], True, "50033004", "0x0"), k)
            self.assertEqual(rec["board_crc32"], rec["host_crc32"], k)
            again += len(rec["pull"]["repeated"])
            self.assertEqual((v["header"]["anomalies"], {r["code"] for r in v["records"]}, v["run"]), (0, {"0x0"}, {"kind": "find", "share": k, "states": ["all zero", "all one", "all zero"]}), k)
            self.assertEqual((v["pl"]["code"], v["pl"]["passes_the_shift_registers_held_through"], v["pl"]["writes_counted"], v["pl"]["ram_readings_all_zero"], v["pl"]["id"]),
                             ("0x0", 3, {"ram": 0, "shifts": 96}, 128, "0x53324131"), k)
            self.assertEqual(v["pl"]["shift_registers_held"], [["0x00000000"] * 4, ["0xffffffff"] * 4, ["0x00000000"] * 4], k)
        self.assertEqual(again, 6, "pieces of results pulled a second time: three in run01, two in run02, one in run04")
        # ---- bit 5: after no record of any run — nor after the two reads of these four frames, where S2.2 saw it in every state
        v = json.loads((d / "run03" / "verdict.json").read_text())
        self.assertEqual([(r["index"], r["far"], r["state"], r["int_sts_after"]) for r in v["records"] if r["far"] in ("0x0000181e", "0x00001821")],
                         [(46 + 176 * s + i, far, s, "50033004") for s in range(3) for i, far in enumerate(("0x0000181e", "0x00001821"))])
        seen = [status_seen.seen(json.loads(f.read_text())) for f in status_seen.verdicts(d)]
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"], listed["runs_with_such_a_bit"]), (seen, [], []))

    def test_the_chain_that_says_which_place_is_which_output(self) -> None:
        """S2.4, part 2, 2026-11-23: the code run, the two runs of the singles and the run of the pairs, assessed again
        here from the raw words of their results, against the sets and the image kept with the runs: complete — every
        candidate of part 1 follows exactly one cell, every cell has a place as it is, and every cell is confirmed by
        its single in all of its places. The table is what was said beforehand (section 42). What was written beside
        the runs is what the programs give now. Nothing was graded."""
        import jsonschema
        import s1a_run, s2_4_chain2, stage_designs, status_seen
        d = ROOT / "evidence" / "s2_4b_17A6_2026-11-23"
        bases = {stage: json.loads((d / f"expected_{stage}.json").read_text()) for stage in ("s2_4c", "s2_4s", "s2_4p")}
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest()} | {b["image_sha256"] for b in bases.values()},
                         {"8bf3799cd5a29b92d9196dfd432e8e4db13e977000bc67503c69cba819e62a8b"})
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(4)],
                         ["38fed8a343d95dd20b73efcb7aabfb9284905b1548d117e6cfa224f693ac074c", "f71fbc761f149972d474712bafbe9e1121c47965d85fe101ff90cc103a95c4b5",
                          "89d2e0ceccc595ee4202a4079470a0b22b3ad6ce1ee44e85c3d236decce01dac", "b73559778fa1dc9995b2392ea4a096dbba81051f83c2275271d51da8286df172"])
        known = s1a_run.known_for("s2_4c")
        self.assertEqual(known["ctl0_in_part_1"], "0x00000501")
        stage_designs.stage()
        a = s2_4_chain2.assess(d, bases, known)
        self.assertEqual((a["state"], len(a["runs"]), a["set_aside"]), ("complete", 4, []))
        self.assertEqual([(r["kind"], r["share"], r["judge"], r["ctl0"], r["decision"], r["states"], r["reads"], r["bits"]) for r in a["runs"]],
                         [("code", None, "PASS", "0x00000501", "go on", 17, 12, {"still": 116096, "follow": 128, "follow_inverted": 128, "irregular": 0}),
                          ("singles", 0, "PASS", "0x00000501", "go on", 66, 2, {"still": 19264, "follow": 64, "follow_inverted": 64, "irregular": 0}),
                          ("singles", 1, "PASS", "0x00000501", "go on", 66, 2, {"still": 19264, "follow": 64, "follow_inverted": 64, "irregular": 0}),
                          ("pairs", None, "PASS", "0x00000501", "complete", 6, 2, {"still": 19381, "follow": 5, "follow_inverted": 6, "irregular": 0})])
        code = a["closing_of_the_code_run"]
        self.assertEqual((code["problems"], code["bits_that_follow"], code["as_they_are"], code["inverted"], code["candidates_of_part_1"], code["outcome"][:3]),
                         ([], 256, 128, 128, 256, "10:"))
        self.assertEqual((code["cells_without_a_bit_as_it_is"], code["places_part_1_did_not_have"], code["candidates_of_part_1_that_follow_no_cell"],
                          code["places_shown_the_other_way_than_in_part_1"]), ([], [], [], []))
        self.assertEqual(code["cells_by_their_places"], {"1 as it is, 0 inverted": 4, "1 as it is, 1 inverted": 120, "1 as it is, 2 inverted": 4})
        self.assertEqual([(r.get("confirmed"), r.get("contradictions")) for r in a["runs"]],
                         [(None, None), (list(range(64)), []), (list(range(64, 128)), []), (None, None)])
        c = a["closing"]
        self.assertEqual((c["confirmed"], c["contradictions"], c["places"], c["ctl0"], c["ctl0_in_part_1"], c["bits_of_the_pairs_that_follow_no_cell"], c["outcome"][:10]),
                         (128, 0, 256, ["0x00000501"], "0x00000501", [], "10 and 12:"))
        # ---- what was written beside the runs is what the programs give now
        self.assertEqual(json.loads(json.dumps(s2_4_chain2.brief(a))), json.loads((d / "chain.json").read_text()))
        self.assertEqual(json.loads(json.dumps(a["table"])), json.loads((d / "table" / "table.json").read_text()))
        doc = json.loads((d / "srl_map.json").read_text())
        self.assertEqual(json.loads(json.dumps(s2_4_chain2.srl_map_file(a, bases, known))), doc)
        self.assertEqual((hashlib.sha256((d / "table" / "table.json").read_bytes()).hexdigest(), hashlib.sha256((d / "srl_map.json").read_bytes()).hexdigest()),
                         ("4b10aef088c315a9c0e2686c56eb85f9f6df623bd37cc8039b6f999242c46690", "927f87a6f7d3ae81af865c5ffc623137f6a0d43e13b709273f8237f8052a49c4"))
        jsonschema.Draft202012Validator(json.loads((ROOT / "schemas" / "srl_map_v1.schema.json").read_text())).validate(doc)
        self.assertEqual((doc["counts"], doc["places"], doc["label"], doc["places_that_read_otherwise_before_any_shift"]),
                         ({"confirmed": 256, "decoded": 0, "contradiction": 0}, 256, "closed-book", 2))
        # ---- the table read as a rule (the account, section 44), which is what section 42 said beforehand. By the rule
        # of S2.3 register k is a half word of word 40 or 41 in the four frames; of its 64 places: output a as it is at
        # address 2a + 1; output a inverted at address 2a + 2, for a up to 30; and at address 0, inverted, output 0 again.
        rule = [(2 + (x & 1) - 2 * (x >> 3 & 1), 15 - ((x >> 1 & 1) + 2 * (x >> 2 & 1) + 4 * (x >> 4 & 1) + 8 * (x >> 5 & 1))) for x in range(64)]
        at = lambda k, address: (f"0x{0x1820 + rule[address][0]:08x}", 40 + k // 2, 16 * (k % 2) + rule[address][1])   # noqa: E731
        want = {}
        for k in range(4):
            for o in range(32):
                want[(32 * k + o, *at(k, 2 * o + 1))] = False
                if o < 31:
                    want[(32 * k + o, *at(k, 2 * o + 2))] = True
            want[(32 * k, *at(k, 0))] = True
        self.assertEqual({(row["cell"], p["far"], p["word"], p["bit"]): p["inverted"] for row in a["table"]["table"] for p in row["places"]}, want)
        self.assertEqual({(e["cell"], *e["address"].split("/")): e["inverted"] for e in doc["entries"]}, {(n, far, str(w), str(b)): inv for (n, far, w, b), inv in want.items()})
        self.assertEqual(len(want), 256)
        # ---- the two places that read otherwise before any shift: those of registers 0 and 2 at address 0, as said beforehand
        self.assertEqual([(x["far"], x["word"], x["bit"], x["cell"], x["inverted"], x["state"], x["reads"], x["the_cell_gives"]) for x in a["table"]["places_that_read_otherwise_as_loaded"]],
                         [("0x00001822", 40, 15, 0, True, 0, 1, 0), ("0x00001822", 41, 15, 64, True, 0, 1, 0)])
        self.assertEqual([(e["address"], e["cell"], e["before_any_shift"]) for e in doc["entries"] if "before_any_shift" in e],
                         [("0x00001822/40/15", 0, {"state": 0, "record": 13, "reads": 1, "the_output_as_loaded_would_give": 0}),
                          ("0x00001822/41/15", 64, {"state": 0, "record": 13, "reads": 1, "the_output_as_loaded_would_give": 0})])
        # ---- the four runs: whole, saved, pulled; the registers as shifted through every pass
        for k, (states, shifts, records) in enumerate(((17, 512, 208), (66, 2112, 136), (66, 2112, 136), (6, 192, 16))):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"], rec["pull"]["repeated"]),
                             ("PASS", [], [], True, "50033004", "0x0", []), k)
            self.assertEqual(rec["board_crc32"], rec["host_crc32"], k)
            self.assertEqual((v["header"]["anomalies"], {r["code"] for r in v["records"]}, len(v["records"])), (0, {"0x0"}, records), k)
            self.assertEqual((v["pl"]["code"], v["pl"]["passes_the_shift_registers_held_through"], v["pl"]["writes_counted"], v["pl"]["ram_readings_all_zero"]),
                             ("0x0", states, {"ram": 0, "shifts": shifts}, 128), k)
        # ---- bit 5: after the two reads of the four frames, in every state but those in which the registers hold all
        # zero or a code state — that is, where they hold what they are loaded with, or that with up to four cells turned
        shown = {}
        for k in range(4):
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            names = v["run"]["states"]
            for r in v["records"]:
                if r["far"] in ("0x0000181e", "0x00001821"):
                    shown.setdefault((k, names[r["state"]]), []).append(bool(int(r["int_sts_after"], 16) & 0x20))
                else:
                    self.assertFalse(int(r.get("int_sts_after", "0"), 16) & 0x20, (k, r["index"]))
        self.assertEqual({s for s in shown.values() if len(set(s)) > 1}, set(), "in a state both reads show it, or neither")
        self.assertEqual(sorted(name for (k, name), s in shown.items() if k == 0 and s[0]), ["as loaded", "loaded again"])
        self.assertEqual(sorted({name for (k, name), s in shown.items() if k == 0 and not s[0]}),
                         sorted(["all zero"] + [f"code {j}{c}" for j in range(7) for c in ("", " complement")]))
        self.assertEqual(([s[0] for (k, name), s in shown.items() if k > 0], len([1 for (k, _) in shown if k > 0])), ([True] * 138, 138), "every state of the singles and of the pairs")
        self.assertEqual([x["bit_5_after_the_reads_at"] for x in c["the_pairs"]], [["0x0000181e", "0x00001821"]] * 6)
        self.assertEqual([x["bits_changed_by_frame"] for x in c["the_pairs"]],
                         [{}, {"0x00001822": 3, "0x00001823": 2}, {"0x00001820": 1, "0x00001821": 1, "0x00001822": 2, "0x00001823": 1},
                          {"0x00001822": 4, "0x00001823": 3}, {"0x00001820": 1, "0x00001822": 4, "0x00001823": 4}, {}])
        seen = [status_seen.seen(json.loads(f.read_text())) for f in status_seen.verdicts(d)]
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual(([{key: r[key] for key in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"]), (seen, [5]))

    def test_the_chain_that_says_which_bit_is_which_cell(self) -> None:
        """S2.3, 2026-11-23: the code run and the four runs of the singles, assessed again here from the raw words of
        their results, against the sets and the image kept with the runs: complete — every cell of the RAM has one
        bit, the 256 are the places S2.2 found, and each is confirmed by its single. CTL0 as in S2.2's runs. What was
        written beside the runs is what the programs give now. Nothing was graded."""
        import s1a_run, s2_3_chain, stage_designs, status_seen
        d = ROOT / "evidence" / "s2_3_17A6_2026-11-23"
        bases = {stage: json.loads((d / f"expected_{stage}.json").read_text()) for stage in ("s2_3c", "s2_3s")}
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest()} | {b["image_sha256"] for b in bases.values()},
                         {"8bf3799cd5a29b92d9196dfd432e8e4db13e977000bc67503c69cba819e62a8b"})
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(5)],
                         ["a223f26bf0cfb7fead6dac1afd3005111a12944757e754eb94fa6c5812380e8f", "8c62dddc212d5918b09d2645b864298f03fa2ace5bc2d05c8caea4b55dafc303",
                          "e652487d2a4f6a3ba29276c688e71ffb0d030222d6f1b5ac61639e1ede9689f5", "175a665a36913a79f31495d16687559b817b60ff2990af00795ca40635ea6622",
                          "dab79ae454d950582accbb1dc3ed0b5ec48439016b886f8ad283e6958f6b79bc"])
        known = s1a_run.known_for("s2_3c")
        self.assertEqual(known["ctl0_in_s2_2"], "0x00000501")
        stage_designs.stage()                           # the chain holds the staged design to the sets
        a = s2_3_chain.assess(d, bases, known)
        self.assertEqual((a["state"], len(a["runs"]), a["set_aside"]), ("complete", 5, []))
        self.assertEqual([(r["judge"], r["ctl0"], r["decision"], r["states"], r["reads"], r["bits"]) for r in a["runs"]],
                         [("PASS", "0x00000501", "go on", 18, 12, {"still": 116096, "follow": 256, "follow_inverted": 0, "irregular": 0})]
                         + [("PASS", "0x00000501", "complete" if k == 3 else "go on", 66, 2, {"still": 19328, "follow": 64, "follow_inverted": 0, "irregular": 0}) for k in range(4)])
        code = a["closing_of_the_code_run"]
        self.assertEqual((code["problems"], code["cells_with_one_bit"], code["cells_with_no_bit"], code["cells_with_several_bits"], code["inverted"], code["outcome"][:2]),
                         ([], 256, [], [], 0, "1:"))
        self.assertEqual((code["places_s2_2_did_not_have"], code["places_of_s2_2_that_follow_no_cell"], code["places_shown_the_other_way_than_in_s2_2"], code["candidates_of_s2_2"]),
                         ([], [], [], 256))
        self.assertEqual([(r.get("confirmed"), r.get("contradictions")) for r in a["runs"]], [(None, None)] + [(list(range(64 * k, 64 * k + 64)), []) for k in range(4)])
        c = a["closing"]
        self.assertEqual((c["confirmed"], c["contradictions"], c["ctl0"], c["ctl0_in_s2_2"], c["outcome"][:8]), (256, 0, ["0x00000501"], "0x00000501", "1 and 9:"))
        # ---- what was written beside the runs is what the programs give now
        self.assertEqual(json.loads(json.dumps(s2_3_chain.brief(a))), json.loads((d / "chain.json").read_text()))
        self.assertEqual(json.loads(json.dumps(a["table"])), json.loads((d / "table" / "table.json").read_text()))
        doc = json.loads((d / "ram_map.json").read_text())
        self.assertEqual(json.loads(json.dumps(s2_3_chain.ram_map_file(a, bases, known))), doc)
        self.assertEqual((hashlib.sha256((d / "table" / "table.json").read_bytes()).hexdigest(), hashlib.sha256((d / "ram_map.json").read_bytes()).hexdigest()),
                         ("e0f6513e5c53a3cb570ab6383759130f11c54d4fa8f3d4cacbc6ce47de1814d0", "1c858207974cbe87e36a2c17e4e76618189b24c9e5ed058d00f3daa3831c741a"))
        self.assertEqual((doc["counts"], doc["label"]), ({"confirmed": 256, "decoded": 0, "contradiction": 0}, "closed-book"))
        # ---- the table read as a rule (the account, section 36): where address 0 of each memory lies, and how each bit
        # of the address moves the place — by frames, by bits of the word. The 256 follow from these and nothing else.
        place = {(e["memory"], e["ram_address"]): tuple(int(x, 0) for x in e["address"].split("/")) for e in doc["entries"]}
        first = {0: (0x00401222, 62, 31), 1: (0x00401222, 61, 15), 2: (0x00401222, 61, 31), 3: (0x00401222, 62, 15)}
        moves = {0: (1, 0), 1: (0, -1), 2: (0, -2), 3: (-2, 0), 4: (0, -4), 5: (0, -8)}
        for (memory, address), at in place.items():
            far, word, bit = first[memory]
            self.assertEqual(at, (far + sum(moves[i][0] for i in range(6) if address >> i & 1), word, bit + sum(moves[i][1] for i in range(6) if address >> i & 1)), (memory, address))
        self.assertEqual(len(place), 256)
        # ---- the five runs: whole, saved, pulled; the RAM as written after every pass; nothing shifted
        for k in range(5):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"], rec["pull"]["repeated"]),
                             ("PASS", [], [], True, "50033004", "0x0", []), k)
            self.assertEqual(rec["board_crc32"], rec["host_crc32"], k)
            self.assertEqual((v["header"]["anomalies"], {r["code"] for r in v["records"]}, len(v["records"])), (0, {"0x0"}, 220 if k == 0 else 136), k)
            self.assertEqual((v["pl"]["code"], v["pl"]["passes_the_ram_held_through"], v["pl"]["writes_counted"], v["pl"]["id"]),
                             ("0x0", 18 if k == 0 else 66, {"ram": 960 if k == 0 else 192, "shifts": 0}, "0x53324131"), k)
            self.assertEqual(v["pl"]["shift_registers_hold"], ["0xa5c30f69", "0x0f1e2d3c", "0x13579bdf", "0xfedcba98"], k)
        listed = json.loads((d / "status_seen.json").read_text())
        seen = [status_seen.seen(json.loads(f.read_text())) for f in status_seen.verdicts(d)]
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"], [s["status_words"] for s in seen]),
                         (seen, [5], [1102] + [682] * 4))
        self.assertEqual([(Path(r["run"]).name, [(b["bit"], b["words_with_it"]) for b in r["bits"]]) for r in listed["by_run"]],
                         [("run00", [])] + [(f"run{k:02d}", [(5, 256)]) for k in range(1, 5)])

    def test_the_two_chains_that_wrote_every_cell_of_the_ram(self) -> None:
        """S4.3, 2026-12-07 (docs/s4_plan.md, sections 33 to 40): the eight runs of each part, assessed again here from
        the raw words of their results, against the sets and the image kept with the runs: complete — each of the 256
        cells of S2.3's map, written through the configuration port, set and cleared (part 1) and cleared and set (part
        2) the cell the design reads. What was written beside the runs is what the programs give now, and the map is
        of the schema. Nothing was graded: the step finds no place."""
        import jsonschema, s1a_run, s4_1_states, s4_3_chain, s4_3_judge, s4_3_states, stage_designs, status_seen
        schema = json.loads((ROOT / "schemas" / "write_map_v1.schema.json").read_text())
        stage_designs.stage()
        stored = {s4_1_states.UP: ("s4_3_part1_17A6", (0, 1, 1, 0),
                                   ['67dd7afe382594ccef20df7b8c567153ac840a646841329b1aeaf56599f951a3', '558443438bd344beb6ee3ae0e8f592fc8b6180ded54dcfc658f5dc961828c3a8',
                             '8660bbaff0e9b099af810e9b77a890a30c813d5e3ddd7b1bd76dec700a233fff', '96627208a69c8989f7f3e73a2630013843a4f3db525ee6ee1862e1d5a8af7d57',
                             '34b1119ee4d957857c91c3c6c78e49996995d0c25ad56a309c381aa0b621720d', 'd817af7cf5db78c6ac79615b0c35a3dbf757ee2014e734c57e748cab9ccd26d8',
                             'bc0efcc1ac4c73ed0cad2073a48b2ca23e4937f0649a2f4b0317b671bba5c4bf', '96e0efbb4437086ac4fa3c05763e80cac3fcb4b5994d50b5a3378353ad9f4657'],
                                   "9c2b7f3c9de17ad70daf297db892b35b2d2bab143bad2c3d1d2daa56994b7167", "394fdb78974b1c6303c5514eb66470d6dac9a5f0cc0da2e03f448575e66fffba"),
                  s4_1_states.DOWN: ("s4_3_part2_17A6", (1, 0, 0, 1),
                                     ['d431700fe41c88e9cef51a39c75704b8a86ccb9f6adb583551c4e6c77d71071f', 'd558c840437af79ad0962eb35a5b443e55c4f754d3f1b5791d304fa4e2cf0123',
                             '6c65ecc0d6396dd6a9b7a225ad36603536928145c816f294ef32ff99a048b47c', 'f5297fb7a097147343b1f6cbb9f0de77aec80b227054950378478568c0002fd8',
                             '33786fadf355009301fb02646dfeb3c78b67f7b7a7fcc300c6917e39db3d36ad', 'b028a7e3be39eb13f038d28530ffb71077b32112d87ea743b6befb45cab79280',
                             '8b357cc9b60bf9c6088c3b9ca509255c959a6fd800b0fec416918f57b674d747', '677ad7d8bad48224455ebea3e71e536ad4c82f418f673c7c3ccea7f2827fabf5'],
                                     "5f4107f84fb9cabfe9757f41ba86e2445255a3b7f1f98004e23081b500c8c8f4", "d83cf7abeb6c6b4a062e667ad39d021dd5d96282974cdc305d385bbecb082ef9")}
        maps = {}
        for part, (name, bit, results, map_sha, chain_sha) in stored.items():
            d = ROOT / "evidence" / name
            names = [s4_3_states.set_name(part, k) for k in range(s4_3_judge.RUNS)]
            sets = [json.loads((d / f"expected_{n}.json").read_text()) for n in names]
            knowns = [s1a_run.known_for(n) for n in names]
            self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest()} | {s["image_sha256"] for s in sets},
                             {"413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189"}, part)
            self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(8)], results, part)
            a = s4_3_chain.assess(d, part, sets, knowns)
            self.assertEqual((a["state"], len(a["runs"]), a["set_aside"], a["runs_at_the_edge_of_a_column"]), ("complete", 8, [], [6, 7]), part)
            self.assertEqual([(r["judge"], r["problems"], r["cells"], r["cells_that_follow"], r["writes"], r["status_bits_other_than_bit_5"], r["registers"]["CTL0"],
                               r["registers"]["COR1"]) for r in a["runs"]], [("PASS", [], 32, 32, 64, [], "0x00000501", "0x00000000")] * 8, part)
            self.assertEqual([(r["bit_5"]["as_said"], r["bit_5"]["said_after"], r["bit_5"]["shown_after"], r["bit_5"]["still_set_after_clearing"]) for r in a["runs"]],
                             [(True, 103, 103, [])] * 8, part)
            self.assertEqual([(r["address"], r["word"], r["address_after"]) for r in a["runs"]],
                             [(f"{0x00401220 + k // 2:#010x}", 61 + k % 2, "0x00401280" if k > 5 else f"{0x00401221 + k // 2:#010x}") for k in range(8)], part)
            c = a["closing"]
            self.assertEqual((c["problems"], c["cells"], c["in_a_table"], c["follow"], c["cells_that_do_not_follow"], c["outcome"][:2]), ([], 256, 256, 256, [], "1:"), part)
            # ---- what was written beside the runs is what the programs give now
            self.assertEqual(json.loads(json.dumps(s4_3_chain.brief(a))), json.loads((d / "chain.json").read_text()), part)
            doc = json.loads((d / "write_map.json").read_text())
            self.assertEqual(json.loads(json.dumps(s4_3_chain.write_map_file(a, part, knowns, s4_3_judge.named(s4_1_states.RAM_MAP)))), doc, part)
            self.assertEqual((hashlib.sha256((d / "write_map.json").read_bytes()).hexdigest(), hashlib.sha256((d / "chain.json").read_bytes()).hexdigest()), (map_sha, chain_sha), part)
            jsonschema.Draft202012Validator(schema).validate(doc)
            self.assertEqual((doc["counts"], doc["label"], doc["part"], len(doc["entries"])), ({"follows": 256, "does_not_follow": 0}, "closed-book", part, 256))
            for e in doc["entries"]:
                self.assertEqual((e["state"], e["bit"]["before_the_first_write"], e["bit"]["after_the_first_write"], set(e["bit"]["before_the_second_write"]),
                                  e["bit"]["after_the_second_write"]), ("follows", bit[0], bit[1], {bit[2]}, bit[3]), (part, e["cell"]))
            maps[part] = {e["cell"]: e["address"] for e in doc["entries"]}
            # ---- the status: bit 5 and no other, in every run, in the words read during it and after records
            listed = json.loads((d / "status_seen.json").read_text())
            files = status_seen.verdicts(d)
            self.assertEqual([f.parent.name for f in files], [f"run{k:02d}" for k in range(8)], part)
            verdicts = [json.loads(f.read_text()) for f in files]
            self.assertEqual([{k: r[k] for k in ("status_words", "bits", "after_records")} for r in listed["by_run"]],
                             [dict(status_seen.seen(v), after_records=status_seen.seen_after(v)) for v in verdicts], part)
            self.assertEqual((listed["bits"], listed["bits_after_records"], sum(r["status_words"] for r in listed["by_run"])), ([5], [5], 14488), part)
            self.assertFalse((d / "grade.json").exists(), "nothing was graded")
        # ---- the two parts: the same cells at the same places, and those are the places of S2.3's map
        s2_3 = {e["cell"]: e["address"] for e in json.loads(s4_1_states.RAM_MAP.read_text())["entries"]}
        self.assertEqual((maps[s4_1_states.UP], maps[s4_1_states.DOWN]), (s2_3, s2_3))

    def test_the_run_that_asked_where_bit_5_shows(self) -> None:
        """The run of the fours, 2026-12-08 (docs/s4_plan.md, sections 46 to 48): judged again here from the raw words
        of its result, against the set and the image kept with it: PASS — forty states of the RAM set by the design,
        every frame as S2.3's map gives it, and bit 5 of the status after each of the 80 reads as it was said
        beforehand: after 26, and after none of the 12 that candidate (d) alone said would be quiet. Nothing was
        written through the configuration port, and nothing was graded."""
        import collections, s1a_run, s2_3_judge, s4_b5_judge, s4_b5_states, stage_designs, status_seen
        d = ROOT / "evidence" / "s4_b5_17A6"
        base = json.loads((d / "expected_s4_b5.json").read_text())
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"]},
                         {"413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189"})
        self.assertEqual(hashlib.sha256((d / "run" / "result.bin").read_bytes()).hexdigest(), "bf64ee92666acf55a3ff54e76dae9d9f72c7e6be88b589780213a69d6a527923")
        stage_designs.stage()
        known = s1a_run.known_for("s4_b5")
        exp = s1a_run.with_plan("s4_b5", base, None, known)
        self.assertEqual(((d / "run" / "list.bin").read_bytes(), (d / "run" / "acc.bin").read_bytes()), (s1a_run.list_bytes(exp), s1a_run.acc_bytes(exp)),
                         "the lists the run was given are the lists the plan makes now")
        v = s4_b5_judge.judge(s2_3_judge.load(d / "run" / "result.bin"), known, s1a_run.planned_words(exp))
        self.assertEqual(json.loads(json.dumps(v)), json.loads((d / "run" / "verdict.json").read_text()))
        self.assertEqual((v["verdict"], v["problems"], v["run"]["kind"], len(v["run"]["states"]), v["header"]["records"], v["header"]["total_words"]),
                         ("PASS", [], "fours", 40, 84, 67510))
        self.assertEqual((v["finding"]["states_read_whole"], v["finding"]["frames"], v["finding"]["frames_as_the_map_gives"], v["finding"]["bits_otherwise"]), (40, 240, 240, 0))
        self.assertEqual((v["pl"]["passes_the_ram_held_through"], v["pl"]["writes_counted"], v["registers"]["CTL0"]["value"], v["registers"]["CTL0"]["in_s2_2"]),
                         (40, {"ram": 285, "shifts": 0}, "0x00000501", "0x00000501"))
        b5 = v["bit_5_against_the_prediction"]
        self.assertEqual((b5["reads"], b5["predicted_to_show"], b5["shown"], b5["as_predicted"], b5["otherwise"], b5["after_records_that_are_no_read_of_the_list"], b5["holds"]),
                         (80, 26, 26, 80, [], [], True))
        self.assertEqual(v["bit_5"]["still_set_after_clearing"], [])
        # ---- on what each of the 80 was said: the stored runs, candidate (d) alone, or nearness to a pattern said quiet
        found, ram_map = json.loads(s4_b5_states.FOUND.read_text()), json.loads(s4_b5_states.RAM_MAP.read_text())
        said = s4_b5_states.predicted(s4_b5_states.states(found, ram_map), [(0x0040121E, 3), (0x00401221, 3)], found, ram_map)
        counts: collections.Counter = collections.Counter()
        for s, p in enumerate(said):
            self.assertEqual(p["reads"], b5["by_state"][s]["predicted"], s)
            for k, far in enumerate((0x0040121E, 0x00401221)):
                frames = [p["frames"][f"{far + j:#010x}"] for j in range(3) if f"{far + j:#010x}" in p["frames"]]
                why = "candidate (d)" if any(f["why"] == "candidate (d)" for f in frames) else "near" if any(f["raised"] for f in frames) else "stored"
                counts[why, b5["by_state"][s]["shown"][k]] += 1
        self.assertEqual(counts, {("candidate (d)", False): 12, ("near", True): 26, ("stored", False): 42})
        # ---- the status: bit 5 and no other
        listed = json.loads((d / "status_seen.json").read_text())
        stored = json.loads((d / "run" / "verdict.json").read_text())
        self.assertEqual([{k: r[k] for k in ("status_words", "bits", "after_records")} for r in listed["by_run"]],
                         [dict(status_seen.seen(stored), after_records=status_seen.seen_after(stored))])
        self.assertEqual((listed["bits"], listed["bits_after_records"]), ([5], [5]))
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_chain_over_the_three_states_of_the_ram(self) -> None:
        """S2.2, 2026-11-22: eight runs, one of each share of block type 0, each in the three states of the design's RAM.
        The chain is assessed again here from the raw words of its results, against the set and the image kept with
        the runs: complete, 256 candidates — as many as the RAM has cells — in four frames next to each other, every
        other bit still, the RAM as written after every pass. The run that stopped at the first try of share 1 lies
        set aside and is no part of it. Nothing was graded."""
        import s1a_run, s2_2_chain, status_seen
        d = ROOT / "evidence" / "s2_2_17A6_2026-11-22"
        base = json.loads((d / "expected_s2_2.json").read_text())
        self.assertEqual(hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"])
        self.assertEqual(base["image_sha256"], "94ad860cf80b4f1f3d41bba7e03d475450846416fc0740789e9dd528aae86f50")
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(8)],
                         ["0294171583108ed3f9302505e3433c6b254c96b9e9e81e768b8e7aac5244f8b1", "e89bb4bd8c7c089e43f397a30453366397036e2b67e62e264e3f4ac309da5aa9",
                          "c90f7f6f80bbf99db7d9be8e1ce7ed20aa5139c2b74ba5f609f1debdcf3f9349", "2e11cbb23c113fe7982482cd95f6d048dd2f127bf72b7759fd9289714f38d433",
                          "9eafb9fc8cab687b0a4afb3b7ee7c5f696cf622850adb777c074e2b2c69cc69a", "0cb3e7984f635d465434a02f2070ed29ef6ff3d66fb346e8532d710a98781220",
                          "7a48e6cc9337771f0727f41673311b8595e0824edd63d294ced323c7a89c234b", "ecae47d0038ffede621051da91b348635b509068898efef951007bde5b46526b"])
        known = s1a_run.known_for("s2_2")
        import stage_designs
        stage_designs.stage()                           # the chain holds the staged design to the set: in a copy fresh from git nothing has staged it yet (review of 5936a8e)
        a = s2_2_chain.assess(d, base, known)
        self.assertEqual((a["state"], len(a["runs"]), a["set_aside"]), ("complete", 8, ["halted_at_run01"]))
        self.assertEqual([(r["share"], r["decision"], r["reads"], r["frames"], len(r["candidates"]), r["restless"], r["ctl0"]) for r in a["runs"]],
                         [(k, "complete" if k == 7 else "go on", reads, frames, 256 if k == 6 else 0, 0, "0x00000501")
                          for k, (reads, frames) in enumerate(((174, 516), (174, 516), (174, 520), (176, 524), (172, 508), (176, 524), (172, 512), (82, 244)))])
        c = a["closing"]
        self.assertEqual((c["problems"], c["addresses_read"], c["cells_in_the_design"], c["candidates"], c["candidates_inverted"], c["outcome"][:2]), ([], 3864, 256, 256, 0, "1:"))
        self.assertEqual(c["frames_with_candidates"], {f"0x{f:08x}": 64 for f in range(0x00401220, 0x00401224)})
        self.assertEqual([(x["far"], x["word"], x["bit"], x["inverted"], x["run"]) for x in c["found"]],
                         [(f"0x{f:08x}", w, b, False, "run06") for f in range(0x00401220, 0x00401224) for w in (61, 62) for b in range(32)])
        self.assertEqual((c["bit_5"], c["bit_5_still_set_after_clearing"]), ({"run03": [46, 47, 222, 223, 398, 399]}, {}))
        # ---- what was written beside the runs when the chain closed is what the programs give now
        self.assertEqual(s2_2_chain.brief(a), json.loads((d / "chain.json").read_text()))
        self.assertEqual(json.loads(json.dumps(s2_2_chain.candidates_file(a, known))), json.loads((d / "candidates.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "candidates.json").read_bytes()).hexdigest(), "9b2103c50985429cdc15839618e756f975bd10f2effc71cbb64e007c78f600f0")
        # ---- the eight runs: whole, saved, pulled; the reference frame the same before and after; the design as it was built
        still = pieces_again = 0
        for k in range(8):
            rec = json.loads((d / f"run{k:02d}" / "run.json").read_text())
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((rec["verdict"], rec["problems"], rec["replies_not_whole"], rec["card_verified"], rec["int_sts_afterwards"], rec["return_code"]),
                             ("PASS", [], [], True, "50033004", "0x0"), k)
            self.assertEqual(rec["board_crc32"], rec["host_crc32"], k)
            self.assertEqual((v["header"]["anomalies"], v["finding"]["states_read_whole"], v["finding"]["bits"]["restless"]), (0, 3, 0), k)
            self.assertEqual((v["pl"]["code"], v["pl"]["passes_the_ram_held_through"], v["pl"]["writes_counted"]["shifts"], v["pl"]["id"]), ("0x0", 3, 0, "0x53324131"), k)
            self.assertEqual(v["pl"]["shift_registers_hold"], ["0xa5c30f69", "0x0f1e2d3c", "0x13579bdf", "0xfedcba98"], k)
            ref = [r for r in v["records"] if r["kind"] != "target"]
            self.assertEqual(([r["kind"] for r in ref], {r["far"] for r in ref}, len({r["frame_sha256"][0] for r in ref}), v["records"][-1]["kind"]),
                             (["baseline", "final"], {"0x00000b99"}, 1, "final"), k)
            self.assertEqual(int(v["header"]["ctrl"], 16) & 0x100, 0, "SEU_EN is clear")
            still += v["finding"]["bits"]["still"]
            pieces_again += len(rec["pull"]["repeated"])
        self.assertEqual((still + 256, pieces_again), (3864 * 101 * 32, 10), "every bit of every frame of block type 0 is still or a candidate")
        # ---- a reset before each run and none after the last: the eight, and the one that was set aside
        self.assertEqual((d / "resets_console.log").read_bytes().count(b"<<TX b'reset\\r'>>"), 9)
        halted = json.loads((d / "halted_at_run01" / "run01" / "run.json").read_text())
        self.assertEqual((halted["share"]["index"], halted["stop"], halted["verdict"], sorted(p.name for p in (d / "halted_at_run01" / "run01").iterdir())),
                         (1, "no prompt after 'md.l 10000000 40'", "FAIL", ["console.log", "list.bin", "run.json"]))
        self.assertEqual(json.loads((d / "halted_at_run01" / "chain.json").read_text())["state"], "halted")
        # ---- the status: one run with a bit that is neither an error nor usual
        files = status_seen.verdicts(d)
        seen = [status_seen.seen(json.loads(f.read_text())) for f in files]
        self.assertEqual([f.parent.name for f, s in zip(files, seen) if s["bits"]], ["run03"])
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual(([{k: r[k] for k in ("status_words", "bits")} for r in listed["by_run"]], listed["bits"], sum(s["status_words"] for s in seen)), (seen, [5], 19676))
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_pass_that_read_every_frame_of_block_type_0_around_two_writes(self) -> None:
        """S4.4a, 2026-12-10 (docs/s4_plan.md, sections 49 to 57): the eight runs of the pass, assessed again here from
        the raw words of their results, against the sets and the image kept with the runs: complete — every address of
        block type 0 read in exactly one run, in three states, with two cells of the RAM turned over by writes in the
        second; every frame the frame S2.2 stored, but for the two bits, which show in the one run that reads their
        frames. The run 0 at which the chain first halted lies set aside and is no part of it. Nothing was graded."""
        import s1a_run, s4_4_chain, s4_4_judge, s4_4_states, stage_designs, status_seen
        stage_designs.stage()
        d = ROOT / "evidence" / "s4_4a_17A6"
        names = [s4_4_states.set_name(s4_4_states.PASS, k) for k in range(8)]
        knowns = [s1a_run.known_for(n) for n in names]
        sets = [s1a_run.with_cor1(n, json.loads((d / f"expected_{n}.json").read_text()), known) for n, known in zip(names, knowns)]
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest()} | {s["image_sha256"] for s in sets},
                         {"413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189"})
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(8)],
                         ['7ca3b786e2d9b162b9ce4a846cecac6eacd795a6d769034e2dabe7af4d388219', 'ca039150c75d23663a9791009407877ec9362c80ca2941e7366bef9cb84698ea',
                          '9cea4153b43558a0286eb7a8d2444a6899a11f01e00a870b89bc09afdb9ba2b5', '29e32af9d125647a187a2c70a992a46594335bea2789b4af619e89245c59574f',
                          '9249a35b19f2c6a98dff82e17d1be934376a4d9a93d7c3217ba957ebd7813567', '7fb43a42681bd899961686cc45551bbd78fbf2e664dcd1e8a315241ecbdfd541',
                          '8d3fb09814de7020e4c0f00824374270f7aa6f604600f3ea6cbf3e8d6ac36810', '48a0922452743d5fe186314ec6223d316a9ec78e28bae3b1990f69ed079176ab'])
        a = s4_4_chain.assess(d, sets, knowns)
        self.assertEqual((a["state"], len(a["runs"]), a["runs_planned"], a["set_aside"]), ("complete", 8, 8, ["halted_at_run00"]))
        self.assertEqual([(r["judge"], r["problems"], r["cells"], r["cells_that_follow"], r["writes"], r["status_bits_other_than_bit_5"], r["bits_not_as_s2_2_stored"],
                           r["frames_of_readings_of_writes_held_to_s2_2"], r["registers"]["CTL0"], r["registers"]["COR1"]) for r in a["runs"]],
                         [("PASS", [], [8, 1], 2, 4, [], 0, 24, "0x00000501", "0x00000000")] * 8)
        shares = [488, 472, 492, 480, 488, 472, 492, 480]
        self.assertEqual([(r["frames_a_state"], r["frames_held_to_s2_2"]) for r in a["runs"]], [(n, 3 * n) for n in shares])
        self.assertEqual([(r["first_address_read"], r["last_address_read"]) for r in a["runs"]],
                         [(f"{half + first:#010x}", f"{half + last:#010x}") for half in (0, 0x00400000)
                          for first, last in ((0x0000, 0x06a3), (0x0700, 0x0da3), (0x0e00, 0x14a3), (0x1500, 0x1ba9))])
        self.assertEqual([(r["bit_5"]["as_said"], r["bit_5"]["said_after"], r["bit_5"]["shown_after"], r["bit_5"]["shown_where_it_was_not_said"],
                           r["bit_5"]["not_shown_where_it_was_said"], r["bit_5"]["nothing_said_of_records"], r["bit_5"]["still_set_after_clearing"]) for r in a["runs"]],
                         [(True, n, n, [], [], [], []) for n in (6, 6, 6, 12, 6, 6, 8, 6)])
        c = a["closing"]
        self.assertEqual((c["problems"], c["addresses_of_block_type_0"], c["addresses_read"], c["states"], c["frames_held_to_s2_2"], c["bits_not_as_s2_2_stored"],
                          c["frames_of_readings_of_writes_held_to_s2_2"], c["cells_turned_over_in_every_run"], c["writes"], c["bit_5_shown_after_records"]),
                         ([], 3864, 3864, 3, 11592, 0, 192, [8, 1], 32, 56))
        self.assertEqual((sum(shares), 3 * sum(shares)), (3864, 11592))
        # ---- what was written beside the runs is what the program gives now
        self.assertEqual(json.loads(json.dumps(a)), json.loads((d / "chain.json").read_text()))
        self.assertEqual(hashlib.sha256((d / "chain.json").read_bytes()).hexdigest(), "ae3500eb44db2060aa76c7a60fa181858b1b94e502af7563cee126223bff18bd")
        # ---- the stored verdicts: the two bits show in the run whose share holds their frames, in the state they stood, and in no other;
        #      the counter's step is above the bound the judge first had (section 54) and under the bound of the pass (section 55), in every run
        files = status_seen.verdicts(d)
        self.assertEqual([f.parent.name for f in files], [f"run{k:02d}" for k in range(8)])
        verdicts = [json.loads(f.read_text()) for f in files]
        self.assertEqual([[(t["state"], t["frame"], t["word"], t["bit"], t["cell"], t["reads_otherwise_than_s2_2_stored"]) for t in v["frames"]["turned_over"]] for v in verdicts],
                         [[]] * 6 + [[(1, "0x00401220", 62, 31, 8, True), (1, "0x00401223", 62, 31, 1, True)]] + [[]])
        self.assertEqual([(v["frames"]["differ"], v["frames"]["states_read"], v["pl"]["counter_stood"], v["pl"]["counter_not_a_step_at"], v["pl"]["counter_readings"],
                           v["pl"]["accesses"], v["pl"]["readings_of_the_ram"], v["init_edges"]) for v in verdicts], [([], 3, 0, [], 20, 1951, 640, [])] * 8)
        steps = [v["pl"]["counter_largest_step"] for v in verdicts]
        self.assertEqual((min(steps), max(steps)), (22785038, 23436343))
        self.assertLess(s4_4_judge.COUNTER_STEP_MAX[s4_4_states.FOUR], min(steps))
        self.assertLess(2 * max(steps), s4_4_judge.COUNTER_STEP_MAX[s4_4_states.PASS])
        # ---- the status: bit 5 and no other, in every run, in the words read during it and after records
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual([{k: r[k] for k in ("status_words", "bits", "after_records")} for r in listed["by_run"]],
                         [dict(status_seen.seen(v), after_records=status_seen.seen_after(v)) for v in verdicts])
        self.assertEqual((listed["bits"], listed["bits_after_records"], sum(r["status_words"] for r in listed["by_run"])), ([5], [5], 20668))
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_run_that_turned_over_four_bits_of_one_frame(self) -> None:
        """S4.4b, 2026-12-10 (docs/s4_plan.md, sections 49 to 51 and 58): the one run of the four, judged again here
        from the raw words of its result, against the set and the image kept with it: PASS — four cells of one frame
        of the RAM turned over by writes one after the other and back in the opposite order, each following; every
        frame read the frame S2.2 stored but for the four bits; and bit 5 of the status after every reading of that
        frame with one, two or three of the four standing, and after none with none or all four. Nothing was graded."""
        import collections, s1a_run, s2_3_judge, s4_4_judge, s4_4_states, stage_designs, status_seen
        d = ROOT / "evidence" / "s4_4b_17A6"
        base = json.loads((d / "expected_s4_4b.json").read_text())
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"]},
                         {"413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189"})
        self.assertEqual(hashlib.sha256((d / "run" / "result.bin").read_bytes()).hexdigest(), "5a8fa433bfc29c14931f6354188400d5c6161bf607c11bf73fd2dd2d31102abe")
        stage_designs.stage()
        known = s1a_run.known_for("s4_4b")
        exp = s1a_run.with_cor1("s4_4b", base, known)
        self.assertEqual(((d / "run" / "list.bin").read_bytes(), (d / "run" / "acc.bin").read_bytes(), (d / "run" / "wblk.bin").read_bytes()),
                         (s1a_run.list_bytes(exp), s1a_run.acc_bytes(exp), s1a_run.wblk_bytes(exp)), "what the run was given is what the set gives now")
        v = s4_4_judge.judge_run(s2_3_judge.load(d / "run" / "result.bin"), known, s1a_run.planned_words(exp), s4_4_states.FOUR, 0)
        self.assertEqual(json.loads(json.dumps(v)), json.loads((d / "run" / "verdict.json").read_text()))
        self.assertEqual((v["verdict"], v["problems"], v["run"]["kind"], v["run"]["cells"], v["run"]["cells_that_follow"], v["header"]["records"], v["header"]["total_words"]),
                         ("PASS", [], "four", [40, 44, 122, 126], 4, 124, 65062))
        # ---- the writes: four places of the one frame, one after the other, and back in the opposite order; each whole
        places = [(62, 23), (62, 21), (61, 2), (61, 0)]
        self.assertEqual([(w["entry"], w["state"], w["address"], (w["flip"]["word"], w["flip"]["bit"]), w["bit_at_the_place_before"], w["bit_at_the_place_after"]) for w in v["writes"]],
                         [(k, 1, "0x00401220", places[k], 0, 1) for k in range(4)] + [(4 + k, 2, "0x00401220", places[3 - k], 1, 0) for k in range(4)])
        self.assertEqual([(w["sent"], w["b_is_a"], w["stream_is_the_plan_s"], w["c_is_what_was_sent"], w["whole"], w["bits_in_which_c_is_not_b"], w["stat_after"]) for w in v["writes"]],
                         [(True, True, True, True, True, 1, "0x46107ffc")] * 8)
        self.assertEqual([(t["cell"], t["address"], t["writes"], t["follows"], t["inverted"], t["bit"]["before_the_first_write"], t["bit"]["after_the_first_write"],
                           t["bit"]["before_the_second_write"], t["bit"]["after_the_second_write"], t["the_design_read"]["before"], set(t["the_design_read"]["between"]),
                           t["the_design_read"]["after"]) for t in v["table"]],
                         [(cell, f"0x00401220/{w}/{b}", [k, 7 - k], True, False, 0, 1, [1, 1], 0, 0, {1}, 0) for k, (cell, (w, b)) in enumerate(zip((40, 44, 122, 126), places))])
        # ---- the frames: 72 a state, each the frame S2.2 stored — but for the four bits, in the state read with all four standing
        f = v["frames"]
        self.assertEqual((f["states_read"], f["frames_a_state"], f["held_to_s2_2"], f["differ"], f["bits_that_differ"], f["frames_of_readings_of_writes_held_to_s2_2"]), (3, 72, 216, [], 0, 48))
        self.assertEqual(sorted((t["state"], t["frame"], t["word"], t["bit"], t["cell"], t["reads_otherwise_than_s2_2_stored"]) for t in f["turned_over"]),
                         sorted((1, "0x00401220", w, b, cell, True) for cell, (w, b) in zip((40, 44, 122, 126), places)))
        # ---- the design, and the counter under the bound S4.1 to S4.3 had
        self.assertEqual((v["pl"]["accesses"], v["pl"]["readings_of_the_ram"], v["pl"]["bits_turned_over_by_writes"], v["pl"]["counter_readings"], v["pl"]["counter_stood"],
                          v["pl"]["counter_not_a_step_at"], v["pl"]["counter_largest_step"], v["init_edges"]), (2731, 896, 8, 28, 0, [], 3475797, []))
        self.assertLess(v["pl"]["counter_largest_step"], s4_4_judge.COUNTER_STEP_MAX[s4_4_states.FOUR])
        # ---- bit 5: as said; and of the readings that take in the frame of the four, by how many of the four then stood turned over
        b5 = v["bit_5"]
        self.assertEqual((b5["as_said"], len(b5["said_to_show_after_records"]), b5["shown_after_records"] == b5["said_to_show_after_records"], b5["nothing_said_of_records"],
                          b5["still_set_after_clearing"]), (True, 24, True, [], []))
        shown, standing, by_standing, elsewhere = set(b5["shown_after_records"]), 0, collections.Counter(), []
        for r in v["records"]:
            if r["kind"] == "write":
                standing += 1 if r["entry_of_the_write_list"] < 4 else -1
            elif r["register"] == "FAR" and "frames" in r:
                if int(r["far"], 16) <= 0x00401220 < int(r["far"], 16) + r["frames"]:
                    by_standing[standing, r["index"] in shown] += 1
                elif r["index"] in shown:
                    elsewhere.append((r["far"], r["state"]))
        self.assertEqual(by_standing, {(0, False): 5, (1, True): 6, (2, True): 6, (3, True): 6, (4, False): 4})
        self.assertEqual(elsewhere, [(far, s) for s in range(3) for far in ("0x0000181e", "0x00001821")], "the reads that hold the shift registers' frames, in each state")
        # ---- the status: bit 5 and no other
        listed = json.loads((d / "status_seen.json").read_text())
        stored = json.loads((d / "run" / "verdict.json").read_text())
        self.assertEqual([{k: r[k] for k in ("status_words", "bits", "after_records")} for r in listed["by_run"]],
                         [dict(status_seen.seen(stored), after_records=status_seen.seen_after(stored))])
        self.assertEqual((listed["bits"], listed["bits_after_records"], listed["by_run"][0]["status_words"]), ([5], [5], 590))
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_four_runs_that_wrote_one_place_of_the_shift_registers(self) -> None:
        """S4.4c, 2026-12-11 (docs/s4_plan.md, sections 49, 50 and 59 to 61): the four runs, in the order made — runs 1,
        4, 2, 3 — assessed again here from the raw words of their results, against the sets and the image kept with
        them. Runs 1 and 4 went through: the place took the write, the design read its own output turned and no other,
        the frames were other than the base at the place — and in run 1 at the other place of its cell too — and all
        was as the base after the write back. Runs 2 and 3 stopped at reading C of their one write: the frame was read
        back as it was before the write, the place not turned. The chain halts at each stop and goes past it only on
        the owner's word; with the word for both, as it was left, it is complete. Nothing was graded."""
        import s1a_run, s4_4c_chain, s4_4c_judge, s4_4c_states, stage_designs, status_seen
        stage_designs.stage()
        d = ROOT / "evidence" / "s4_4c_17A6"
        kind = s4_4c_states.PLACE
        names = {k: s4_4c_states.set_name(kind, k) for k in range(1, 5)}
        knowns = {k: s1a_run.known_for(n) for k, n in names.items()}
        sets = {k: s1a_run.with_cor1(n, json.loads((d / f"expected_{n}.json").read_text()), knowns[k]) for k, n in names.items()}
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest()} | {s["image_sha256"] for s in sets.values()},
                         {"413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189"})
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(4)],
                         ['4b3211dfc7a96f86232efed9b80f0229d98e5ddb3caa9856749548a5b5da6080', '1232bcb27aaa7c7fae76fa7493ccd4c6d8b1d3748ec03c8516d2127fd5b6a4f5',
                          '68e51eac52b10fc88232ca03bc65e906f1582d886a7dd6a1a8088cf11971ede3', '5b6b965af396419a761bfc48f7ffab451b90e28f371e9138561d25801479fba4'])
        # ---- the chain, with the owner's word past both stops (given on 2026-12-11, each after its stop): complete, as it was left
        a = s4_4c_chain.assess(d, kind, sets, knowns, ("run02", "run03"))
        self.assertEqual((a["state"], len(a["runs"]), a["runs_planned"], a["set_aside"], a["past"], a["runs_not_stored"]), ("complete", 4, 4, [], ["run02", "run03"], []))
        self.assertEqual([(r["dir"], r["run"], r["set"], r["outcome"], r["judge"], r["problems"], r["decision"]) for r in a["runs"]],
                         [("run00", 1, "s4_4c1", "went through", "PASS", [], "go on"), ("run01", 4, "s4_4c4", "went through", "PASS", [], "go on"),
                          ("run02", 2, "s4_4c2", "stopped at reading C", "FAIL", [], "gone past, on the owner's word"),
                          ("run03", 3, "s4_4c3", "stopped at reading C", "FAIL", [], "gone past, on the owner's word")])
        self.assertEqual((a["closing"]["went_through"], a["closing"]["stopped_at_reading_c"], a["closing"]["no_run"]), ([1, 4], [2, 3], {}))
        self.assertEqual(json.loads(json.dumps(a)), json.loads((d / "chain.json").read_text()), "what was written beside the runs is what the program gives now")
        self.assertEqual(hashlib.sha256((d / "chain.json").read_bytes()).hexdigest(), "050feb761548893bfca5a710ba10d0c1be069ae92d2a19d5500dc5c8650db40c")
        # ---- without a word it halts at run 2 and looks no further; with the word for run 2 alone it halts at run 3, as it stood before the second word
        none = s4_4c_chain.assess(d, kind, sets, knowns)
        self.assertEqual((none["state"], [r["dir"] for r in none["runs"]], none["runs"][-1]["decision"]), ("halted", ["run00", "run01", "run02"], "halt: the owner's to say"))
        one = s4_4c_chain.assess(d, kind, sets, knowns, ("run02",))
        self.assertEqual((one["state"], [r["decision"] for r in one["runs"]], len(one["why"])),
                         ("halted", ["go on", "go on", "gone past, on the owner's word", "halt: the owner's to say"], 2))
        self.assertTrue(one["why"][0].startswith("run03: the run stopped at reading C of write 0: 1 bit(s) of the two frames are not what was sent, the place itself among them"))
        self.assertIn("--past run03", one["why"][1])
        self.assertEqual([{k: v for k, v in r.items() if k not in ("decision", "owners")} for r in one["runs"]],
                         [{k: v for k, v in r.items() if k not in ("decision", "owners")} for r in a["runs"]], "the owner's word changes nothing in what a run is found to be")
        # ---- for S4.4d: the runs of S4.4c that stand, and for which places a run of S4.4d may be made — those of runs 1 and 4, whatever the word
        for past, left in ((("run02", "run03"), False), (("run02",), True)):
            c_runs = s4_4c_chain.runs_of_c(d, sets, knowns, past)
            self.assertEqual({k: (c["dir"], c["outcome"], c["left_to_the_owner"]) for k, c in c_runs.items()},
                             {1: ("run00", "went through", False), 4: ("run01", "went through", False),
                              2: ("run02", "stopped at reading C", False), 3: ("run03", "stopped at reading C", left)})
            self.assertEqual([s4_4c_chain.not_for(k, c_runs) for k in (1, 2, 3, 4)], ["", s4_4c_chain.C_STOPPED, s4_4c_chain.C_STOPPED, ""])
        # ---- the places, by the rule from the stored map; what the registers read; bit 5 as said; no other bit of the status
        self.assertEqual([(r["run"], r["place"], r["rule"], r["cell"], r["other_places_of_the_cell"], r["writes"]) for r in a["runs"]],
                         [(1, "0x00001821/40/15", "as it is", 4, ["0x00001820/40/14 inverted"], 2), (4, "0x00001821/40/0", "the only place", 31, [], 2),
                          (2, "0x00001820/40/14", "the partner", 4, ["0x00001821/40/15"], 1),
                          (3, "0x00001822/40/15", "otherwise before any shift", 0, ["0x00001822/40/14 inverted", "0x00001823/40/15"], 1)])
        self.assertEqual([(r["registers"], r["status_bits_other_than_bit_5"]) for r in a["runs"]],
                         [({"IDCODE": "0x13722093", "CTL0": "0x00000501", "STAT": "0x46107ffc", "COR0": "0x02003fe5", "COR1": "0x00000000"}, [])] * 4)
        self.assertEqual([(r["bit_5"]["as_said"], r["bit_5"]["said_after"], r["bit_5"]["shown_after"], r["bit_5"]["shown_where_it_was_said_quiet"],
                           r["bit_5"]["not_shown_where_it_was_said"], r["bit_5"]["nothing_said_of_records"], r["bit_5"]["still_set_after_clearing"]) for r in a["runs"]],
                         [(True, n, n, [], [], [], []) for n in (5, 4, 0, 0)])
        # ---- the two runs that went through: the design read the place's own output turned and no other; the frames other than the base at
        #      the place, and in run 1 at the other place of the cell; all as the base after the write back
        went = [r["set_down"] for r in a["runs"][:2]]
        self.assertEqual([(t["turned_over"]["the_design_read_one_at"], t["turned_over"]["sets_of_readings"], t["turned_over"]["as_the_base"]) for t in went],
                         [([{"register": 0, "output": out, "seen_from_the_place": "the output itself", "cell": out}], 2, False) for out in (4, 31)])
        self.assertEqual([[(b["frame"], b["word"], b["bit"], b["cell"], b["what"]) for b in t["turned_over"]["bits_of_the_frames_other_than_the_base"]] for t in went],
                         [[("0x00001820", 40, 14, 4, "another place of the output itself"), ("0x00001821", 40, 15, 4, "the place written")],
                          [("0x00001821", 40, 0, 31, "the place written")]])
        self.assertEqual([(t["turned_back"]["the_design_read_one_at"], t["turned_back"]["bits_of_the_frames_other_than_the_base"], t["turned_back"]["as_the_base"]) for t in went],
                         [([], [], True)] * 2)
        self.assertEqual([r["set_down"] for r in a["runs"][2:]], [None, None])
        # ---- the two that stopped: one bit of the two frames of reading C not as sent — the place itself, which read as before the write
        self.assertEqual([r["stopped_at_reading_c"] for r in a["runs"][2:]],
                         [{"write": 0, "record": 33, "bits_not_as_sent": 1, "the_place_is_as_sent": False,
                           "listed": [{"frame": frame, "word": 40, "bit": bit, "cell": cell, "what": "the place written"}]}
                          for frame, bit, cell in (("0x00001820", 14, 4), ("0x00001822", 15, 0))])
        # ---- the stored verdicts
        files = status_seen.verdicts(d)
        self.assertEqual([f.parent.name for f in files], [f"run{k:02d}" for k in range(4)])
        verdicts = [json.loads(f.read_text()) for f in files]
        self.assertEqual([(v["verdict"], len(v["problems"]), v["run"]["run"], v["run"]["went_through"], v["run"]["a_named_outcome"], v["header"]["status"], v["header"]["records"],
                           v["header"]["total_words"], v["header"]["int_sts_final"]) for v in verdicts],
                         [("PASS", 0, 1, True, False, "0x1", 94, 47606, "50033004"), ("PASS", 0, 4, True, False, "0x1", 94, 47606, "50033004"),
                          ("FAIL", 1, 2, False, True, "0xb42", 34, 18806, "50033004"), ("FAIL", 1, 3, False, True, "0xb42", 34, 18806, "50033004")])
        # every write: readings A and B the same, the stream the plan's and sent; where the run went through, reading C is what was sent —
        # reading B but for the one bit — and STAT after it; where it stopped, reading C is reading B in every bit, the bit at the place inverted over a zero: 1
        self.assertEqual([[(w["entry"], w["state"], w["address"], (w["flip"]["word"], w["flip"]["bit"]), w["sent"], w["b_is_a"], w["stream_is_the_plan_s"], w["c_is_what_was_sent"],
                            w["bit_at_the_place_before"], w["bit_at_the_place_after"], w["bits_in_which_c_is_not_b"]) for w in v["writes"]] for v in verdicts],
                         [[(0, 1, "0x00001821", (40, 15), True, True, True, True, 0, 1, 1), (1, 2, "0x00001821", (40, 15), True, True, True, True, 1, 0, 1)],
                          [(0, 1, "0x00001821", (40, 0), True, True, True, True, 0, 1, 1), (1, 2, "0x00001821", (40, 0), True, True, True, True, 1, 0, 1)],
                          [(0, 1, "0x00001820", (40, 14), True, True, True, False, 1, 1, 0)],
                          [(0, 1, "0x00001822", (40, 15), True, True, True, False, 1, 1, 0)]])
        self.assertEqual([[(w.get("whole"), w.get("stat_after")) for w in v["writes"]] for v in verdicts],
                         [[(True, "0x46107ffc")] * 2] * 2 + [[(None, None)]] * 2, "a write whose reading C stopped the run has no STAT read after it, and is not said to be whole")
        self.assertEqual([[w["whole"] for w in v["table"]["writes"]] for v in verdicts], [[True, True], [True, True], [False], [False]])
        for v in verdicts[2:]:
            (w,) = v["writes"]
            self.assertEqual(w["c_differs"], [{"frame": "the one written", "word": w["flip"]["word"], "bit": w["flip"]["bit"]}])
            self.assertEqual([(r["op"], r["code"], set(r["int_sts"]), r["int_sts_after"]) for r in v["records"][30:34] if r["kind"] == "target"],
                             [("reading A", "0x0", {"50033004"}, "50033004"), ("reading B", "0x0", {"50033004"}, "50033004"), ("reading C", "0x42", {"50033004"}, "50033004")])
            self.assertEqual([(r["kind"], r["code"], r["sent"], r["int_sts"], r["int_sts_after"]) for r in v["records"][32:33]], [("write", "0x0", True, "50033004", "50033004")])
        # the design, from its log: the registers shifted to all zero before the base, no shift after; the frames of each state; the counter under the part's bound
        self.assertEqual([(v["pl"]["code"], v["pl"]["accesses"], v["pl"]["states_gone_through"], v["pl"]["shifts"], v["pl"]["shifts_when_the_frames_of_each_state_are_read"],
                           v["pl"]["sets_of_readings_of_the_registers"], v["pl"]["counter_readings"], v["pl"]["counter_stood"], v["pl"]["counter_not_a_step_at"],
                           v["frames"]["states_read"], v["frames"]["frames_a_state"], v["frames"]["against_the_base"], v["init_edges"]) for v in verdicts],
                         [("0x0", 1203, 3, 32, [32, 32, 32], 6, 12, 0, [], 3, 72, 216, [])] * 2 + [("0x0", 423, 1, 32, [32], 2, 4, 0, [], 1, 72, 72, [])] * 2)
        self.assertEqual([[(x["state"], x["writes_before"], x["how_many_read_one"]) for x in v["the_design_read"]] for v in verdicts],
                         [[(0, 0, 0), (0, 0, 0), (1, 1, 1), (1, 1, 1), (2, 2, 0), (2, 2, 0)]] * 2 + [[(0, 0, 0), (0, 0, 0)]] * 2)
        steps = [v["pl"]["counter_largest_step"] for v in verdicts]
        self.assertEqual(steps, [3468406, 3480839, 3474571, 3475122])
        self.assertLess(max(steps), s4_4c_judge.COUNTER_STEP_MAX)
        # bit 5: in run 1 after reading C of the first write, after the two reads of the registers' frames in the state turned over — the one that
        # holds the other place of the cell, and the one that holds the place — and after readings A and B of the write back; in run 4, whose
        # cell has no other place, after the same but for the first of the two reads; in the runs that stopped, after no record
        self.assertEqual([v["bit_5"]["shown_after_records"] for v in verdicts], [[33, 57, 58, 59, 60], [33, 58, 59, 60], [], []])
        self.assertEqual([[(x["record"], x["places_other_than_stored"], x["said"]) for x in v["bit_5"]["records_with_a_frame_other_than_stored"]] for v in verdicts],
                         [[(33, [1, 0], "raised"), (57, [0, 0, 1], "raised"), (58, [1, 0, 0], "raised"), (59, [1, 0], "raised"), (60, [1, 0], "raised")],
                          [(33, [1, 0], "raised"), (58, [1, 0, 0], "raised"), (59, [1, 0], "raised"), (60, [1, 0], "raised")], [], []])
        self.assertEqual([(v["records"][57]["far"], v["records"][57]["frames"], v["records"][58]["far"], v["records"][58]["frames"]) for v in verdicts[:2]],
                         [("0x0000181e", 3, "0x00001821", 3)] * 2)
        self.assertEqual([v["bit_5"]["said_quiet_after"] for v in verdicts], [73, 74, 27, 27])
        # ---- the status: bit 5 and no other, in the two runs that went through; no such bit in the two that stopped
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual([{k: r[k] for k in ("status_words", "bits", "after_records")} for r in listed["by_run"]],
                         [dict(status_seen.seen(v), after_records=status_seen.seen_after(v)) for v in verdicts])
        self.assertEqual((listed["bits"], listed["bits_after_records"], [r["status_words"] for r in listed["by_run"]], [[b["bit"] for b in r["bits"]] for r in listed["by_run"]]),
                         ([5], [5], [464, 464, 168, 168], [[5], [5], [], []]))
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_two_runs_that_wrote_a_place_of_the_shift_registers_and_then_shifted(self) -> None:
        """S4.4d, 2026-12-11 (docs/s4_plan.md, sections 49, 50 and 59 to 62): the two runs — runs 1 and 4, the places
        whose run of S4.4c went through — assessed again here from the raw words of their results, against the sets
        and the image kept with them and against the stored chain of S4.4c. The place took the write and the design
        read its output turned; after one shift of zero the design read the next output of the register turned and
        the frames were other than the base at that output's places — in run 4, whose output is the register's last,
        nothing read one and no frame was other; after 32 more shifts all was as the base. For the places of runs 2
        and 3 no run is made. Nothing was graded."""
        import s1a_run, s4_4c_chain, s4_4c_judge, s4_4c_states, stage_designs, status_seen
        stage_designs.stage()
        d, c_dir = ROOT / "evidence" / "s4_4d_17A6", ROOT / "evidence" / "s4_4c_17A6"
        kind = s4_4c_states.SHIFT
        names = {k: s4_4c_states.set_name(kind, k) for k in range(1, 5)}
        knowns = {k: s1a_run.known_for(n) for k, n in names.items()}
        self.assertEqual(sorted(p.name for p in d.glob("expected_*.json")), ["expected_s4_4d1.json", "expected_s4_4d4.json"], "the sets of the runs that were made")
        # The sets of the two runs that were not made are the build's, with the image the stored sets declare: the chain asks
        # all four to declare one image, and the build's is another since round 2 of S4.4e (docs/s4_plan.md, section 69).
        of_the_image = {key: json.loads((d / "expected_s4_4d1.json").read_text())[key] for key in ("image_sha256", "image_bytes", "image_crc32")}
        sets = {k: s1a_run.with_cor1(n, json.loads((d / f"expected_{n}.json").read_text()), knowns[k]) if (d / f"expected_{n}.json").exists()
                else dict(s1a_run.set_of(n), **of_the_image) for k, n in names.items()}
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), hashlib.sha256((c_dir / "prober.bin").read_bytes()).hexdigest()}
                         | {s["image_sha256"] for s in sets.values()}, {"413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189"})
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(2)],
                         ['109a1c3305b47497854c6600c065885c561a457fa6d21c5af6cfd67c6961a159', '33aadc1fdf6a1157e88d8f0ad6cd3bacdf6da605bcb4fce0a3294f6765f115f8'])
        # ---- the chain of S4.4c as it is stored, with the owner's word past its two stops: runs 1 and 4 name the places
        c_kind = s4_4c_states.PLACE
        c_names = {k: s4_4c_states.set_name(c_kind, k) for k in range(1, 5)}
        c_knowns = {k: s1a_run.known_for(n) for k, n in c_names.items()}
        c_sets = {k: s1a_run.with_cor1(n, json.loads((c_dir / f"expected_{n}.json").read_text()), c_knowns[k]) for k, n in c_names.items()}
        c_runs = s4_4c_chain.runs_of_c(c_dir, c_sets, c_knowns, ("run02", "run03"))
        self.assertEqual({k: (c["outcome"], c["left_to_the_owner"]) for k, c in c_runs.items()},
                         {1: ("went through", False), 4: ("went through", False), 2: ("stopped at reading C", False), 3: ("stopped at reading C", False)})
        # ---- the chain: complete with two runs; no run is made for the places of runs 2 and 3, and none is waited for
        a = s4_4c_chain.assess(d, kind, sets, knowns, (), c_runs)
        self.assertEqual((a["state"], len(a["runs"]), a["runs_planned"], a["set_aside"], a["past"], a["runs_not_stored"], a["runs_waited_for"]), ("complete", 2, 4, [], [], [], []))
        self.assertEqual(a["runs_not_made"], {"2": s4_4c_chain.C_STOPPED, "3": s4_4c_chain.C_STOPPED})
        self.assertEqual((a["closing"]["went_through"], a["closing"]["stopped_at_reading_c"], a["closing"]["no_run"]), ([1, 4], [], {"2": s4_4c_chain.C_STOPPED, "3": s4_4c_chain.C_STOPPED}))
        self.assertEqual([(r["dir"], r["run"], r["set"], r["outcome"], r["judge"], r["problems"], r["owners"], r["decision"]) for r in a["runs"]],
                         [("run00", 1, "s4_4d1", "went through", "PASS", [], [], "go on"), ("run01", 4, "s4_4d4", "went through", "PASS", [], [], "complete")])
        self.assertEqual(json.loads(json.dumps(a)), json.loads((d / "chain.json").read_text()), "what was written beside the runs is what the program gives now")
        self.assertEqual(hashlib.sha256((d / "chain.json").read_bytes()).hexdigest(), "0f5b15eaf83566617751ae2c1567c9e6fd050f095b96d345c2ed5dca5b685fb0")
        # without the owner's word past the stops of S4.4c the same two runs stand, and the chain is complete as well: a place whose run stopped is never waited for
        b = s4_4c_chain.assess(d, kind, sets, knowns, (), s4_4c_chain.runs_of_c(c_dir, c_sets, c_knowns))
        self.assertEqual((b["state"], b["runs_waited_for"], b["runs_not_made"], [r["outcome"] for r in b["runs"]]),
                         ("complete", [], {"2": s4_4c_chain.C_STOPPED, "3": s4_4c_chain.C_STOPPED}, ["went through", "went through"]))
        # ---- the places; the registers; bit 5 as said; no other bit of the status
        self.assertEqual([(r["run"], r["place"], r["rule"], r["cell"], r["other_places_of_the_cell"], r["writes"], r["stopped_at_reading_c"]) for r in a["runs"]],
                         [(1, "0x00001821/40/15", "as it is", 4, ["0x00001820/40/14 inverted"], 1, None), (4, "0x00001821/40/0", "the only place", 31, [], 1, None)])
        self.assertEqual([(r["registers"], r["status_bits_other_than_bit_5"]) for r in a["runs"]],
                         [({"IDCODE": "0x13722093", "CTL0": "0x00000501", "STAT": "0x46107ffc", "COR0": "0x02003fe5", "COR1": "0x00000000"}, [])] * 2)
        self.assertEqual([(r["bit_5"]["as_said"], r["bit_5"]["said_after"], r["bit_5"]["shown_after"], r["bit_5"]["shown_where_it_was_said_quiet"],
                           r["bit_5"]["not_shown_where_it_was_said"], r["bit_5"]["nothing_said_of_records"], r["bit_5"]["still_set_after_clearing"]) for r in a["runs"]],
                         [(True, n, n, [], [], [], []) for n in (5, 2)])
        # ---- what each state set down: the output itself; after one shift the next output of the register and its places — or, from the last output, nothing; then the base
        down = [r["set_down"] for r in a["runs"]]
        self.assertEqual([list(t) for t in down], [["turned_over", "one_shift", "shifted_through"]] * 2)
        said = lambda t, state: ([(o["register"], o["output"], o["seen_from_the_place"]) for o in t[state]["the_design_read_one_at"]],
                                 [(x["frame"], x["word"], x["bit"], x["cell"], x["what"]) for x in t[state]["bits_of_the_frames_other_than_the_base"]],
                                 t[state]["sets_of_readings"], t[state]["as_the_base"])
        self.assertEqual([said(t, "turned_over") for t in down],
                         [([(0, 4, "the output itself")], [("0x00001820", 40, 14, 4, "another place of the output itself"), ("0x00001821", 40, 15, 4, "the place written")], 2, False),
                          ([(0, 31, "the output itself")], [("0x00001821", 40, 0, 31, "the place written")], 2, False)])
        self.assertEqual([said(t, "one_shift") for t in down],
                         [([(0, 5, "the next output of the register")], [("0x00001820", 40, 13, 5, "a place of the next output of the register"),
                                                                           ("0x00001821", 40, 14, 5, "a place of the next output of the register")], 2, False),
                          ([], [], 2, True)])
        self.assertEqual([said(t, "shifted_through") for t in down], [([], [], 2, True)] * 2)
        # ---- the stored verdicts
        files = status_seen.verdicts(d)
        self.assertEqual([f.parent.name for f in files], ["run00", "run01"])
        verdicts = [json.loads(f.read_text()) for f in files]
        self.assertEqual([(v["verdict"], v["problems"], v["run"]["kind"], v["run"]["run"], v["run"]["states"], v["run"]["went_through"], v["run"]["a_named_outcome"],
                           v["header"]["status"], v["header"]["records"], v["header"]["total_words"], v["header"]["int_sts_final"]) for v in verdicts],
                         [("PASS", [], "shift", k, ["the base", "turned over", "one shift", "shifted through"], True, False, "0x1", 113, 57572, "50033004") for k in (1, 4)])
        self.assertEqual([[(w["entry"], w["state"], w["address"], (w["flip"]["word"], w["flip"]["bit"]), w["sent"], w["b_is_a"], w["stream_is_the_plan_s"], w["c_is_what_was_sent"],
                            w["whole"], w["stat_after"], w["bit_at_the_place_before"], w["bit_at_the_place_after"], w["bits_in_which_c_is_not_b"]) for w in v["writes"]] for v in verdicts],
                         [[(0, 1, "0x00001821", (40, bit), True, True, True, True, True, "0x46107ffc", 0, 1, 1)] for bit in (15, 0)], "one write a run, whole, and none back")
        # the design, from its log: 32 shifts before the base, one after the write, 32 more; what it read in the two sets of readings of each state
        self.assertEqual([(v["pl"]["code"], v["pl"]["accesses"], v["pl"]["states_gone_through"], v["pl"]["shifts"], v["pl"]["shifts_when_the_frames_of_each_state_are_read"],
                           v["pl"]["sets_of_readings_of_the_registers"], v["pl"]["counter_readings"], v["pl"]["counter_stood"], v["pl"]["counter_not_a_step_at"],
                           v["frames"]["states_read"], v["frames"]["frames_a_state"], v["frames"]["against_the_base"], v["init_edges"]) for v in verdicts],
                         [("0x0", 1626, 4, 65, [32, 32, 33, 65], 8, 16, 0, [], 4, 72, 288, [])] * 2)
        self.assertEqual([[(x["state"], x["writes_before"], x["shifts_before"], x["how_many_read_one"]) for x in v["the_design_read"]] for v in verdicts],
                         [[(0, 0, 32, 0), (0, 0, 32, 0), (1, 1, 32, 1), (1, 1, 32, 1), (2, 1, 33, one), (2, 1, 33, one), (3, 1, 65, 0), (3, 1, 65, 0)] for one in (1, 0)])
        steps = [v["pl"]["counter_largest_step"] for v in verdicts]
        self.assertEqual(steps, [3475428, 3482176])
        self.assertLess(max(steps), s4_4c_judge.COUNTER_STEP_MAX)
        # bit 5: after reading C of the write, and after each read of the registers' frames that had a place other than the base — in run 1 the two
        # reads of the state turned over and the same two after the one shift; in run 4 the one read of the state turned over, and none after the shift
        self.assertEqual([v["bit_5"]["shown_after_records"] for v in verdicts], [[33, 57, 58, 81, 82], [33, 58]])
        self.assertEqual([[(x["record"], x["places_other_than_stored"], x["said"]) for x in v["bit_5"]["records_with_a_frame_other_than_stored"]] for v in verdicts],
                         [[(33, [1, 0], "raised"), (57, [0, 0, 1], "raised"), (58, [1, 0, 0], "raised"), (81, [0, 0, 1], "raised"), (82, [1, 0, 0], "raised")],
                          [(33, [1, 0], "raised"), (58, [1, 0, 0], "raised")]])
        self.assertEqual([[(v["records"][i]["far"], v["records"][i]["frames"], v["records"][i]["state"]) for i in (57, 58, 81, 82)] for v in verdicts],
                         [[("0x0000181e", 3, 1), ("0x00001821", 3, 1), ("0x0000181e", 3, 2), ("0x00001821", 3, 2)]] * 2)
        self.assertEqual([v["bit_5"]["said_quiet_after"] for v in verdicts], [94, 97])
        # ---- the status: bit 5 and no other
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual([{k: r[k] for k in ("status_words", "bits", "after_records")} for r in listed["by_run"]],
                         [dict(status_seen.seen(v), after_records=status_seen.seen_after(v)) for v in verdicts])
        self.assertEqual((listed["bits"], listed["bits_after_records"], [r["status_words"] for r in listed["by_run"]]), ([5], [5], [563, 563]))
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_eight_runs_that_wrote_the_places_of_the_shift_registers_that_read_as_they_are(self) -> None:
        """S4.4e, round 1, 2026-12-13 (docs/s4_plan.md, sections 63 to 67): both parts — the registers all zero, and all
        one — four runs each, assessed again here from the raw words of their results, against the sets and the image
        kept with them. Every run went through. Each of the 116 places the round takes was turned over by a write and
        turned back by a second, and each is as section 63 says beforehand: while it was turned over the design read
        that output otherwise and no other, after the second write every output read the part's value. The frames
        read with a run's last place turned over are other than the stored ones at that place and, where its cell has
        another place, at that one too. Bit 5 after exactly the records said. Each chain is complete and its
        description says 116 as said and 140 not written. Nothing was graded."""
        import s1a_run, s4_1_states, s4_4e_chain, s4_4e_judge, s4_4e_states, stage_designs, status_seen
        stage_designs.stage()
        image = "413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189"
        stored = {"zero": ("s4_4e_round1_part1_17A6", 0,
                           ["5fce6c2cfad05cf32661f92b6a6c30d0ea1723090ccb3ed644777006b5c11726", "f7f32da17bc1614c44edfa3e7bf98c012bdf3facedc8a1de6dde32e9ffb266ee",
                            "60c390ad8a85424f3765487b3c43a343e816c564cb8d18e9a5f0391487916eac", "7d42e777e1aae156f007f1b39761059caa89b950aaea064073ff9bdc527c6362"],
                           "2b95bc9498be5a824f96718e5b1ce26cf13de14a85f54a85638e061df18b6b5b", "eeda942716eb8b4ea3528307e0e0c7c021328a63256b077319f1e26f429db2c5",
                           [3475111, 3482118, 4871694, 4880828]),
                  "one": ("s4_4e_round1_part2_17A6", 1,
                          ["7b45c3d1364163f2af222e7aa22476f670e5109e61d57e445881c395d2fd0103", "5bc666f5ca2a575c1eeba74aec7a64629b9c9ed5f9c8f28a0f4a16605b093c82",
                           "7e7545802b20e5a5d73b531d94f1d6981093ff9d939ac0a89f6a869929f9753f", "026ee9898d21578c1b01bc647b1c177afbab2fe094f10b7dce16246de41592e3"],
                          "ad8c06c03c1d2d0509b09692b6b7e6f06831f310e2628d70cad59a0f92f7a747", "314f964e865d2a576b3a05c41e90ffa9a0d6caa5d8bc1c943cf41a6d85274930",
                          [3481931, 3475258, 4880556, 4871647])}
        self.assertEqual(tuple(stored), s4_4e_states.PARTS)
        left_out = [[7, 15, 23, 39, 47, 55], [71, 79, 87, 103, 111, 119], [], []]
        # of each run: the frame and the word, how many places, the last place — its cell, its bit, and the other place of its cell that the run's reads take in
        shape = [("0x00001821", 40, 26, 63, 16, None), ("0x00001821", 41, 26, 127, 16, None),
                 ("0x00001823", 40, 32, 59, 16, ("0x00001820", 40, 19, 1, 27)), ("0x00001823", 41, 32, 123, 16, ("0x00001820", 41, 19, 3, 27))]
        for part, (name, value, shas, chain_sha, map_sha, steps) in stored.items():
            with self.subTest(part=part):
                d = ROOT / "evidence" / name
                names = [s4_4e_states.set_name(part, k) for k in range(4)]
                knowns = [s1a_run.known_for(n) for n in names]
                self.assertEqual(sorted(p.name for p in d.glob("expected_*.json")), [f"expected_{n}.json" for n in names], "the sets of the runs that were made")
                sets = [s1a_run.with_cor1(n, json.loads((d / f"expected_{n}.json").read_text()), kn) for n, kn in zip(names, knowns)]
                self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest()} | {s["image_sha256"] for s in sets}, {image})
                self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(4)], shas)
                # ---- the chain: complete, with no word of the owner's needed past any run, as it was left
                a = s4_4e_chain.assess(d, part, sets, knowns)
                self.assertEqual((a["state"], len(a["runs"]), a["runs_planned"], a["set_aside"], a["past"]), ("complete", 4, 4, [], []))
                self.assertEqual([(r["dir"], r["run"], r["set"], r["outcome"], r["judge"], r["problems"], r["owners"], r["decision"], r["result_sha256"]) for r in a["runs"]],
                                 [(f"run{k:02d}", k, names[k], "went through", "PASS", [], [], "go on" if k < 3 else "complete", shas[k]) for k in range(4)])
                self.assertEqual([(r["address"], r["word"], r["places"], r["left_out"], r["places_asked"], r["places_as_said"], r["places_not_as_said"],
                                   r["the_frames_with_the_last_place_turned_over_are_as_said"], r["every_place_as_said"], r["writes"], r["stopped_at_reading_c"]) for r in a["runs"]],
                                 [(far, word, n, left_out[k], n, n, [], True, True, 2 * n, None) for k, (far, word, n, *_) in enumerate(shape)])
                self.assertEqual(json.loads(json.dumps(s4_4e_chain.written(a))), json.loads((d / "chain.json").read_text()), "what was written beside the runs is what the program gives now")
                self.assertEqual(hashlib.sha256((d / "chain.json").read_bytes()).hexdigest(), chain_sha)
                closing = a["closing"]
                self.assertEqual((closing["problems"], closing["places"], closing["in_a_table"], closing["counts"], closing["went_through"], closing["stopped_at_reading_c"]),
                                 ([], 256, 116, {"as_said": 116, "not_as_said": 0, "not_asked": 0, "not_written": 140}, [0, 1, 2, 3], []))
                # ---- the description written beside the runs: what the program writes now; 116 as said, and of the 140 not written 128 inverted and 12 with
                #      another place of their cell in the two frames a write reads back
                described = json.loads((d / "srl_write_map.json").read_text())
                self.assertEqual(described, json.loads(json.dumps(s4_4e_chain.write_map_file(a, part, knowns, s4_4e_judge.named(s4_1_states.SRL_MAP)))))
                self.assertEqual(hashlib.sha256((d / "srl_write_map.json").read_bytes()).hexdigest(), map_sha)
                self.assertEqual((described["part"], described["round"], described["places"], described["counts"], [(r["dir"], r["result_sha256"]) for r in described["runs"]]),
                                 (part, 1, 256, closing["counts"], [(f"run{k:02d}", shas[k]) for k in range(4)]))
                entries = described["entries"]
                self.assertEqual((len(entries), sum(e["state"] == "as_said" for e in entries), sum(e["state"] == "not_written" and e["inverted"] for e in entries),
                                  sorted(e["cell"] for e in entries if e["state"] == "not_written" and not e["inverted"])),
                                 (256, 116, 128, sorted(left_out[0] + left_out[1])))
                self.assertEqual({e["inverted"] for e in entries if e["state"] == "as_said"}, {False})
                # ---- the registers, the status, bit 5 and the counter, as the chain has them of each run
                self.assertEqual([(r["registers"], r["status_bits_other_than_bit_5"]) for r in a["runs"]],
                                 [({"IDCODE": "0x13722093", "CTL0": "0x00000501", "STAT": "0x46107ffc", "COR0": "0x02003fe5", "COR1": "0x00000000"}, [])] * 4)
                self.assertEqual([(r["bit_5"]["as_said"], r["bit_5"]["said_after"], r["bit_5"]["shown_after"], r["bit_5"]["shown_where_it_was_said_quiet"],
                                   r["bit_5"]["not_shown_where_it_was_said"], r["bit_5"]["nothing_said_of_records"], r["bit_5"]["still_set_after_clearing"]) for r in a["runs"]],
                                 [(True, n, n, [], [], [], []) for n in (79, 79, 98, 98)])
                self.assertEqual([r["counter_largest_step"] for r in a["runs"]], steps)
                self.assertLess(max(steps), s4_4e_judge.COUNTER_STEP_MAX)
                # ---- the stored verdicts
                files = status_seen.verdicts(d)
                self.assertEqual([f.parent.name for f in files], [f"run{k:02d}" for k in range(4)])
                verdicts = [json.loads(f.read_text()) for f in files]
                self.assertEqual([(v["verdict"], v["problems"], v["run"]["part"], v["run"]["value"], v["run"]["run"], v["run"]["went_through"], v["run"]["a_named_outcome"],
                                   v["header"]["status"], v["header"]["records"], v["header"]["total_words"], v["header"]["anomalies"], v["header"]["int_sts_final"]) for v in verdicts],
                                 [("PASS", [], part, value, k, True, False, "0x1", records, words, 0, "50033004")
                                  for k, (records, words) in enumerate([(344, 187886), (344, 187886), (434, 235766), (434, 235766)])])
                self.assertEqual([(v["run"]["address_after"], v["run"]["the_address_after_is_in_another_column"]) for v in verdicts],
                                 [("0x00001822", False)] * 2 + [("0x00001880", True)] * 2, "the second frame of a write, from the census")
                # every write whole: readings A and B the same, the stream the plan's and sent, reading C what was sent — reading B but for the one bit — and STAT after it
                for v, (far, word, n, *_) in zip(verdicts, shape):
                    self.assertEqual(len(v["writes"]), 2 * n)
                    self.assertEqual({(w["address"], w["flip"]["word"], w["sent"], w["b_is_a"], w["stream_is_the_plan_s"], w["c_is_what_was_sent"], w["stat_after"], w["whole"],
                                       w["bits_in_which_c_is_not_b"]) for w in v["writes"]}, {(far, word, True, True, True, True, "0x46107ffc", True, 1)})
                    self.assertEqual([(w["entry"], w["bit_at_the_place_before"], w["bit_at_the_place_after"]) for w in v["writes"]],
                                     [(i, value ^ (i & 1), value ^ (i & 1) ^ 1) for i in range(2 * n)], "each place turned over by its first write and back by its second")
                    self.assertEqual([w["flip"]["bit"] for w in v["writes"][0::2]], [w["flip"]["bit"] for w in v["writes"][1::2]])
                    self.assertEqual(len({w["flip"]["bit"] for w in v["writes"]}), n)
                # the table of each run: every place asked and as said; the bit at the place the part's value, turned, turned, the part's value; while it was
                # turned over the design read the place's own output otherwise and no other, in every set of readings; after the second write, none
                for k, (v, (far, word, n, last, last_bit, other)) in enumerate(zip(verdicts, shape)):
                    rows = v["table"]
                    self.assertEqual((len(rows), v["run"]["places"], v["run"]["left_out"]), (n, [r["cell"] for r in rows], left_out[k]))
                    self.assertFalse(set(left_out[k]) & {r["cell"] for r in rows})
                    self.assertEqual({(r["address"].rsplit("/", 1)[0], r["inverted"], r["asked"], r["as_said"], tuple(r["not_as_said"])) for r in rows}, {(f"{far}/{word}", False, True, True, ())})
                    self.assertEqual({json.dumps(r["bit"], sort_keys=True) for r in rows},
                                     {json.dumps({"before_the_first_write": value, "after_the_first_write": value ^ 1, "before_the_second_write": [value ^ 1] * 2,
                                                  "after_the_second_write": value}, sort_keys=True)})
                    for r in rows:
                        turned = r["the_design_read_otherwise"]
                        self.assertEqual(turned["turned_over"], [[{"register": r["register"], "output": r["output"], "cell": r["cell"], "seen_from_the_place": "the output itself"}]]
                                         * turned["sets_turned_over"], r["cell"])
                        self.assertEqual(turned["after_the_second_write"], [[]] * turned["sets_after_the_second_write"], r["cell"])
                        self.assertEqual((turned["sets_turned_over"], turned["sets_after_the_second_write"]), (3, 2) if r["cell"] == last else (1, 1), r["cell"])
                    self.assertEqual((rows[-1]["cell"], rows[-1]["address"]), (last, f"{far}/{word}/{last_bit}"))
                    # the frames: as the stored ones of the part's value in the first state and in the last; with the run's last place turned over, other at
                    # that place — and in runs 2 and 3 at the inverted place of its cell, in a frame no reading C takes in — and nowhere else
                    f = v["frames"]
                    self.assertEqual((f["states_read"], f["frames_a_state"], f["against_the_base"], [(x["name"], x["bits_other_than_the_base"]) for x in f["states"]]),
                                     (3, 72 if k < 2 else 100, 216 if k < 2 else 300, [("the base", 0), ("the places", 1 if other is None else 2), ("after", 0)]))
                    listed = [(b["frame"], b["word"], b["bit"], b["cell"], b["what"]) for b in f["states"][1]["listed"]]
                    self.assertEqual(listed, ([] if other is None else [(other[0], other[1], other[2], last, "another place of the output itself")])
                                     + [(far, word, last_bit, last, "the place written")])
                    if other is not None:
                        (b,) = [b for b in f["states"][1]["listed"] if b["what"] != "the place written"]
                        self.assertEqual((b["register"], b["output"], b["inverted"]), (other[3], other[4], True))
                    self.assertEqual(f["with_the_last_place_turned_over"], {"cell": last, "said_other_than_the_base": len(listed), "other_than_the_base": len(listed), "as_said": True})
                # the design, from its log: 32 shifts of the part's value before the base and none after; no write of the RAM; the counter never stood
                self.assertEqual([(v["pl"]["code"], v["pl"]["accesses"], v["pl"]["states_gone_through"], v["pl"]["shifts"], v["pl"]["shifts_when_the_frames_of_each_state_are_read"],
                                   v["pl"]["sets_of_readings_of_the_registers"], v["pl"]["counter_readings"], v["pl"]["counter_stood"], v["pl"]["counter_not_a_step_at"], v["init_edges"])
                                  for v in verdicts],
                                 [("0x0", 11343, 3, 32, [32, 32, 32], 58, 116, 0, [], [])] * 2 + [("0x0", 13683, 3, 32, [32, 32, 32], 70, 140, 0, [], [])] * 2)
                # bit 5: after reading C of each first write and readings A and B of each second (three a place), and after each read of the list that holds
                # a frame with a place turned over — one in runs 0 and 1, two in runs 2 and 3 — and after no other record; cleared each time
                for v, (far, word, n, last, last_bit, other) in zip(verdicts, shape):
                    b = v["bit_5"]
                    by_write = [rec for w in v["writes"] for rec in ((w["records"][3],) if w["entry"] % 2 == 0 else tuple(w["records"][:2]))]
                    reads = sorted(set(b["shown_after_records"]) - set(by_write))
                    self.assertEqual((b["shown_after_records"], b["cleared_after_records"], b["still_set_after_clearing"]), (b["said_to_show_after_records"], b["shown_after_records"], []))
                    self.assertEqual((len(by_write), set(by_write) <= set(b["shown_after_records"]), len(reads)), (3 * n, True, 1 if other is None else 2))
                    self.assertEqual([(v["records"][i]["far"], v["records"][i]["frames"], v["records"][i]["state"]) for i in reads],
                                     ([] if other is None else [("0x0000181e", 3, 1)]) + [("0x00001821", 3, 1)])
                    self.assertEqual((b["said_quiet_after"], b["nothing_said_of_records"], b["shown_where_it_was_said_quiet"], b["not_shown_where_it_was_said"], b["shown_where_nothing_was_said"]),
                                     (149 if other is None else 196, [], [], [], []))
                # ---- the status: bit 5 and no other
                seen = json.loads((d / "status_seen.json").read_text())
                self.assertEqual([{k: r[k] for k in ("status_words", "bits", "after_records")} for r in seen["by_run"]],
                                 [dict(status_seen.seen(v), after_records=status_seen.seen_after(v)) for v in verdicts])
                self.assertEqual((seen["bits"], seen["bits_after_records"], [r["status_words"] for r in seen["by_run"]], [[x["bit"] for x in r["bits"]] for r in seen["by_run"]]),
                                 ([5], [5], [1514, 1514, 1916, 1916], [[5]] * 4))
                self.assertFalse((d / "grade.json").exists(), "nothing was graded")
        # ---- the two parts: the same places, in the same runs; the stored frames they were held to differ in the 256 places of the map and in nothing else
        both = [json.loads((ROOT / "evidence" / name / "srl_write_map.json").read_text())["entries"] for name, *_ in stored.values()]
        self.assertEqual(*[[(e["address"], e["cell"], e["state"], e.get("run")) for e in entries] for entries in both])

    def test_run_1_of_s4_4c_made_again_with_the_image_of_round_2(self) -> None:
        """S4.4e, round 2, 2026-12-14 (docs/s4_plan.md, sections 63, 69 and 73): the first run of S4.4c made again on the
        board with the image of round 2, held here against the stored run of 2026-12-11 — both taken from their files
        and judged again from their raw words, each against the set it was made with. The set is the stored run's but
        for the three words of the image, and the image is another. Everything that is held is the same; what is of the
        moment is set down, and is what it was. The directory says what is found here. Nothing was graded."""
        import s1a_run, s4_4c_again, stage_designs, status_seen
        stage_designs.stage()
        d = ROOT / "evidence" / "s4_4e_round2_again_17A6"
        old_image = "413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189"
        image = "0276edae19fe4f4b490b3604577b677b60bcb0e34501569da0fe8ded0c2186d3"
        known = s1a_run.known_for(s4_4c_again.SET)
        self.assertEqual(sorted(f.name for f in d.glob("expected_*.json")), ["expected_s4_4c1.json"], "the set of the run that was made")
        exp = s1a_run.with_cor1(s4_4c_again.SET, json.loads((d / "expected_s4_4c1.json").read_text()), known)
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), exp["image_sha256"]}, {image})
        self.assertEqual(hashlib.sha256((d / "run00" / "result.bin").read_bytes()).hexdigest(), "62fcfaafacae653a709cca19ec1c9605f85067679da62ec520757a231654078e")
        a = s4_4c_again.assess(d, exp, known)
        self.assertEqual((a["state"], a.get("why"), a["not_the_same"], a["the_set_is_the_stored_run_s_but_for_the_image"], a["the_image_is_another"]),
                         ("the same", None, [], True, True))
        self.assertEqual((len(a["same"]), set(a["same"].values())), (19, {True}), "each thing that is held, and each the same")
        self.assertEqual(a["other_words_of_the_header_and_the_design_s_side"], {"header": [], "pl": []})
        self.assertEqual((a["stored"]["dir"], a["stored"]["judge"], a["stored"]["result_sha256"], a["stored"]["made_with"]["image_sha256"]),
                         ("evidence/s4_4c_17A6/run00", "PASS", "4b3211dfc7a96f86232efed9b80f0229d98e5ddb3caa9856749548a5b5da6080", old_image))
        again = a["again"]
        self.assertEqual((again["outcome"], again["judge"], again["made_with"]["image_sha256"], again["made_with"]["image_bytes"], again["place"], again["rule"], again["writes"]),
                         ("went through", "PASS", image, 23940, "0x00001821/40/15", "as it is", 2))
        self.assertEqual((again["bit_5"]["as_said"], again["bit_5"]["said_after"], again["bit_5"]["shown_after"], again["status_bits_other_than_bit_5"]), (True, 5, 5, []))
        # ---- of the moment, set down and not held: the stored run's word first, then this run's; of the records, in how many a word is another
        self.assertEqual(a["of_the_moment"], {"header": {"sp": ["1eacaaa8", "1eacaaa0"], "r9": ["1ead0ec0", "1ead0ec0"], "sctlr": ["08c51878", "08c51878"], "cpsr": ["800001d3", "800001d3"]},
                                              "pl": {"counter_first": ["0x8ec8330d", "0x8f24996e"], "counter_last": ["0x8f7d50ad", "0x8fd2d2a2"], "counter_largest_step": [3468406, 3328897]},
                                              "records": {"polls": 82, "int_sts": 0, "int_sts_after": 0}})
        self.assertEqual(json.loads((d / "again.json").read_text()), json.loads(json.dumps(a)), "what the tool wrote beside the run when it was made")
        # ---- the status: bit 5 and no other, where the stored run had it
        v = json.loads((d / "run00" / "verdict.json").read_text())
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual({k: listed["by_run"][0][k] for k in ("status_words", "bits", "after_records")}, dict(status_seen.seen(v), after_records=status_seen.seen_after(v)))
        before = json.loads((ROOT / "evidence" / "s4_4c_17A6" / "status_seen.json").read_text())["by_run"][0]
        self.assertEqual({k: w for k, w in listed["by_run"][0].items() if k != "run"}, {k: w for k, w in before.items() if k != "run"})
        self.assertEqual((listed["bits"], listed["bits_after_records"], listed["by_run"][0]["status_words"]), ([5], [5], 464))
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_run_that_asked_whether_the_second_frame_of_a_stream_is_written(self) -> None:
        """S4.4e, round 2, 2026-12-14 (docs/s4_plan.md, sections 68, 69 and 74): the run on the second frame, judged
        again here from the raw words of its result, against the set and the image kept with it: PASS, and the answer
        is the one said beforehand — the second frame of a stream is not written. Twice a stream at one frame carried
        the frame after it with one cell of the RAM turned over: reading C was reading B in every bit, the design read
        every cell as loaded, the frames were the first state's. The same bit sent as the first frame of a stream was
        kept, the design read that cell otherwise and no other, and a second such stream turned it back. Nothing was
        graded."""
        import s1a_run, s2_3_judge, s4_4es_judge, s4_4es_states, stage_designs, status_seen
        d = ROOT / "evidence" / "s4_4e_round2_second_frame_17A6"
        base = json.loads((d / "expected_s4_4es.json").read_text())
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest(), base["image_sha256"]},
                         {"0276edae19fe4f4b490b3604577b677b60bcb0e34501569da0fe8ded0c2186d3"})
        self.assertEqual(hashlib.sha256((d / "run" / "result.bin").read_bytes()).hexdigest(), "f7cd215b3921cf7c1aae4092f2719257bd3bafcc712c60d6af861c4d1d703105")
        stage_designs.stage()
        known = s1a_run.known_for(s4_4es_states.SET)
        exp = s1a_run.with_cor1(s4_4es_states.SET, base, known)
        self.assertEqual(((d / "run" / "list.bin").read_bytes(), (d / "run" / "acc.bin").read_bytes(), (d / "run" / "wblk.bin").read_bytes()),
                         (s1a_run.list_bytes(exp), s1a_run.acc_bytes(exp), s1a_run.wblk_bytes(exp)), "what the run was given is what the set gives now")
        v = s4_4es_judge.judge(s2_3_judge.load(d / "run" / "result.bin"), known, s1a_run.planned_words(exp))
        self.assertEqual(json.loads(json.dumps(v)), json.loads((d / "run" / "verdict.json").read_text()))
        self.assertEqual((v["verdict"], v["problems"], v["header"]["records"], v["header"]["total_words"]), ("PASS", [], 152, 78502))
        # ---- the answer, and what was seen at the two writes that ask
        run = v["run"]
        self.assertEqual((run["went_through"], run["said_beforehand"], run["the_second_frame_of_a_stream_is"], run["as_said"]), (True, "not_written", "not_written", True))
        self.assertEqual((run["address"], run["address_after"], run["address_after_that"], run["cell"]),
                         ("0x00401220", "0x00401221", "0x00401222", {"cell": 9, "memory": 0, "ram_address": 9, "word": 62, "bit": 31, "inverted": False}))
        nothing = {"reading_c": "as before", "cells_the_design_read_otherwise": [], "bits_of_the_frames_other_than_in_the_first_state": [], "how_many_bits_of_the_frames": 0}
        self.assertEqual(run["seen"], {"write_0": nothing, "write_1": nothing})
        # ---- the four writes: two at the frame before, the bit in the second frame of the stream and named; two at the frame itself, naming nothing
        w = v["writes"]
        self.assertEqual([(x["entry"], x["state"], x["address"], (x["flip"]["word"], x["flip"]["bit"]), len(x["names"])) for x in w],
                         [(0, 1, "0x00401220", (163, 31), 1), (1, 2, "0x00401220", (163, 31), 1), (2, 3, "0x00401221", (62, 31), 0), (3, 4, "0x00401221", (62, 31), 0)])
        self.assertEqual([(x["sent"], x["b_is_a"], x["stream_is_the_plan_s"], x["whole"], x["stat_after"], x["c_is_what_was_sent_but_for_bits_named"]) for x in w],
                         [(True, True, True, True, "0x46107ffc", True)] * 4)
        self.assertEqual([(x["c_is_what_was_sent"], x["bits_in_which_c_is_not_b"], x["bit_at_the_place_before"], x["bit_at_the_place_after"]) for x in w],
                         [(False, 0, 0, 0), (False, 0, 0, 0), (True, 1, 0, 1), (True, 1, 1, 0)])
        for x in w[:2]:                                                  # reading C is other than what was sent in the one bit sent turned over, which the write names
            self.assertEqual((x["c_differs"], x["c_differs_in_bits_not_named"]), ([{"frame": "the one after it", "word": 62, "bit": 31, "named": True}], 0))
        # ---- the design's readings of the RAM: as loaded till write 2, cell 9 otherwise from write 2 to write 3, as loaded after
        sets = v["the_design_read"]["sets"]
        self.assertEqual((len(sets), {t["addresses_read"] for t in sets}), (14, {64}))
        self.assertEqual([(t["state"], t["writes_before"], t["cells_that_read_otherwise_than_loaded"]) for t in sets if t["cells_that_read_otherwise_than_loaded"]],
                         [(3, 3, [9]), (3, 3, [9]), (4, 3, [9])])
        # ---- the frames: 72 a state; one bit other than in the first state, in the state read after write 2
        f = v["frames"]
        self.assertEqual((f["states_read"], f["frames_a_state"], [t["bits_other_than_in_the_first_state"] for t in f["states"]]), (5, 72, [0, 0, 0, 1, 0]))
        self.assertEqual(f["states"][3]["listed"], [{"frame": "0x00401221", "word": 62, "bit": 31, "the_bit_turned_over": True}])
        first = f["the_first_state_against_s2_3_s"]
        self.assertEqual((first["frames_s2_3_stored"], first["states"][0]["frames_held"], first["states"][0]["bits_that_differ"]), (36, 36, 0))
        # ---- the design otherwise, and the counter under the bound
        self.assertEqual((v["pl"]["accesses"], v["pl"]["sets_of_readings_of_the_ram"], v["pl"]["counter_readings"], v["pl"]["counter_stood"], v["pl"]["counter_not_a_step_at"],
                          v["pl"]["counter_largest_step"], v["init_edges"]), (2731, 14, 28, 0, [], 3352906, []))
        self.assertLess(v["pl"]["counter_largest_step"], 1 << 24)
        # ---- bit 5: as said; and after no record of the two writes that ask
        b5 = v["bit_5"]
        self.assertEqual((b5["as_said"], b5["shown_after_records"], b5["shown_after_records"] == b5["said_to_show_after_records"], b5["nothing_said_of_records"], b5["still_set_after_clearing"]),
                         (True, [28, 29, 57, 58, 86, 87, 91, 104, 115, 116, 117, 118, 144, 145], True, [], []))
        self.assertEqual(set(b5["shown_after_records"]) & {k for x in w[:2] for k in x["records"]}, set())
        self.assertEqual({v["records"][k]["far"] for k in b5["shown_after_records"]}, {"0x0000181e", "0x00001821", "0x00401221"})
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual({k: listed["by_run"][0][k] for k in ("status_words", "bits", "after_records")}, dict(status_seen.seen(v), after_records=status_seen.seen_after(v)))
        self.assertEqual((listed["bits"], listed["bits_after_records"], listed["by_run"][0]["status_words"]), ([5], [5], 746))
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_six_runs_of_round_2_that_wrote_the_other_140_places_of_the_shift_registers(self) -> None:
        """S4.4e, round 2, 2026-12-14 (docs/s4_plan.md, sections 63, 69, 75 and 76): the chain of round 2 with the
        registers all zero — six runs, the first made alone — assessed again here from the raw words, against the sets
        and the image kept with it, standing on round 1 of the part taken again from its files. Every run went through
        and every one of the 140 places is as section 63 says beforehand. The twelve that read as they are and have
        another place of their cell in the frame after (runs 4 and 5): the write taken and kept, reading C other than
        what was sent in the one bit the write names — the other place of the cell — and in no other, the design
        reading that output otherwise and no other, all as at the base after the second write. The 128 inverted
        places (runs 6 to 9): no write stays — reading C is reading B in every bit at both writes, the design reads
        every output zero throughout, no bit of the frames is other than the base, and bit 5 shows after no record.
        The chain is complete, and its description of the two rounds says of the 256 places: 128 kept the first write
        and the design read their output otherwise, 128 did not and it did not. Nothing was graded."""
        import s1a_run, s4_1_states, s4_4e_chain, s4_4e_judge, stage_designs, status_seen
        stage_designs.stage()
        d, r1 = ROOT / "evidence" / "s4_4e_round2_part1_17A6", ROOT / "evidence" / "s4_4e_round1_part1_17A6"
        _, knowns = s4_4e_chain.the_part("zero", 2)
        names = [f"s4_4ez{4 + k}" for k in range(6)]
        self.assertEqual(sorted(f.name for f in d.glob("expected_*.json")), [f"expected_{n}.json" for n in names], "the sets of the runs that were made")
        sets = [s1a_run.with_cor1(n, json.loads((d / f"expected_{n}.json").read_text()), kn) for n, kn in zip(names, knowns)]
        self.assertEqual({hashlib.sha256((d / "prober.bin").read_bytes()).hexdigest()} | {x["image_sha256"] for x in sets},
                         {"0276edae19fe4f4b490b3604577b677b60bcb0e34501569da0fe8ded0c2186d3"})
        shas = ["3b7965739222df923d80ab7ef1fbb54fea557ec277b68b03148cf8aedb773fc1", "bd3a0dbd8e8de91a8383b245056a5e25604770b9ad24fa40184a8fea3a5db64d",
                "638e10517608fa78a4ba077b8d8be011cb6dd999bbfc55def8a58c0178906b9d", "82b399a97559ae3ecf9292bdf26c4ea0e2852a9641754e4e6e771daaf7dfc0b4",
                "bec5a6ee78474f4318611d4c44352e219f98d85091329d7a70a1460ae285ff27", "7c6eae61d4d79f8e27aea06b63904aa28a958f6cad8e212fed3a6b2590bf2b54"]
        self.assertEqual([hashlib.sha256((d / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest() for k in range(6)], shas)
        before = s4_4e_chain.round_1_of(r1, "zero")
        self.assertEqual((before["dir"], before["srl_write_map_sha256"]), ("evidence/s4_4e_round1_part1_17A6", "eeda942716eb8b4ea3528307e0e0c7c021328a63256b077319f1e26f429db2c5"))
        # ---- the chain: complete, with no word of the owner's needed past any run, as it was left
        a = s4_4e_chain.assess(d, "zero", sets, knowns, (), 2, before)
        self.assertEqual((a["state"], a["round"], len(a["runs"]), a["runs_planned"], a["set_aside"], a["past"]), ("complete", 2, 6, 6, [], []))
        self.assertEqual(json.loads(json.dumps(s4_4e_chain.written(a))), json.loads((d / "chain.json").read_text()), "what the chain wrote beside the runs")
        # of each run: the frame and the word, how many places, how many writes, after how many records bit 5 was said and showed, the counter's largest step
        shape = [("0x00001821", 40, 6, 19, 3353118), ("0x00001821", 41, 6, 19, 3353463), ("0x00001820", 40, 32, 0, 3331054), ("0x00001820", 41, 32, 0, 3353497),
                 ("0x00001822", 40, 32, 0, 3330886), ("0x00001822", 41, 32, 0, 3353847)]
        self.assertEqual([(r["dir"], r["run"], r["set"], r["outcome"], r["judge"], r["problems"], r["owners"], r["decision"], r["result_sha256"]) for r in a["runs"]],
                         [(f"run{k:02d}", 4 + k, names[k], "went through", "PASS", [], [], "go on" if k < 5 else "complete", shas[k]) for k in range(6)])
        self.assertEqual([(r["address"], r["word"], r["places"], r["left_out"], r["places_asked"], r["places_as_said"], r["places_not_as_said"],
                           r["the_frames_with_the_last_place_turned_over_are_as_said"], r["every_place_as_said"], r["writes"], r["stopped_at_reading_c"]) for r in a["runs"]],
                         [(far, word, n, [], n, n, [], True, True, 2 * n, None) for far, word, n, *_ in shape])
        self.assertEqual([(r["bit_5"]["as_said"], r["bit_5"]["said_after"], r["bit_5"]["shown_after"], r["bit_5"]["shown_where_it_was_said_quiet"],
                           r["bit_5"]["not_shown_where_it_was_said"], r["bit_5"]["nothing_said_of_records"], r["bit_5"]["still_set_after_clearing"]) for r in a["runs"]],
                         [(True, n, n, [], [], [], []) for *_, n, _ in shape])
        self.assertEqual([(r["registers"], r["status_bits_other_than_bit_5"]) for r in a["runs"]],
                         [({"IDCODE": "0x13722093", "CTL0": "0x00000501", "STAT": "0x46107ffc", "COR0": "0x02003fe5", "COR1": "0x00000000"}, [])] * 6)
        self.assertEqual([r["counter_largest_step"] for r in a["runs"]], [x[-1] for x in shape])
        self.assertLess(max(x[-1] for x in shape), s4_4e_judge.COUNTER_STEP_MAX)
        # ---- the description of the two rounds: what the program writes now; all 256 places as said — 116 of round 1, and of round 2 the twelve and the 128
        described = json.loads((d / "srl_write_map.json").read_text())
        self.assertEqual(described, json.loads(json.dumps(s4_4e_chain.write_map_file(a, "zero", knowns, s4_4e_judge.named(s4_1_states.SRL_MAP), before))))
        self.assertEqual(hashlib.sha256((d / "srl_write_map.json").read_bytes()).hexdigest(), "25a568c4fac2b256bbaac9b7bc63676000dfc67876143bace65eedad622ceba6")
        kinds = {"alone": 116, "beside": 12, "inverted": 128}
        self.assertEqual((described["schema_version"], described["part"], described["round"], described["places"], described["counts"], described["counts_by_kind"],
                          [(r["dir"], r["result_sha256"]) for r in described["runs"]], {k: described["round_1"][k] for k in ("dir", "srl_write_map_sha256")}),
                         (2, "zero", 2, 256, {"as_said": 256, "not_as_said": 0, "not_asked": 0, "not_written": 0},
                          {k: {"as_said": n, "not_as_said": 0, "not_asked": 0, "not_written": 0} for k, n in kinds.items()},
                          [(f"run{k:02d}", shas[k]) for k in range(6)], {k: before[k] for k in ("dir", "srl_write_map_sha256")}))
        import collections
        self.assertEqual(collections.Counter((e["kind"], e["round"], e["inverted"], e["state"], e["kept_the_first_write"], e["the_design_read_its_output_otherwise"]) for e in described["entries"]),
                         {("alone", 1, False, "as_said", True, True): 116, ("beside", 2, False, "as_said", True, True): 12, ("inverted", 2, True, "as_said", False, False): 128})
        self.assertEqual(len({e["address"] for e in described["entries"]}), 256)
        # ---- the stored verdicts
        files = status_seen.verdicts(d)
        self.assertEqual([f.parent.name for f in files], [f"run{k:02d}" for k in range(6)])
        verdicts = [json.loads(f.read_text()) for f in files]
        self.assertEqual([(v["verdict"], v["problems"], v["run"]["kind"], v["run"]["part"], v["run"]["run"], v["run"]["went_through"], v["run"]["a_named_outcome"],
                           v["header"]["status"], v["header"]["records"], v["header"]["total_words"], v["header"]["anomalies"], v["header"]["int_sts_final"]) for v in verdicts],
                         [("PASS", [], kind, "zero", 4 + k, True, False, "0x1", records, words, 0, "50033004")
                          for k, (kind, records, words) in enumerate([("left out", 144, 76286)] * 2 + [("inverted", 404, 221366)] * 4)])
        for k, (v, (far, word, n, *_)) in enumerate(zip(verdicts, shape)):
            with self.subTest(run=4 + k):
                rows, inverted = v["table"], k >= 2
                self.assertEqual((len(rows), v["run"]["places"], len({r["address"] for r in rows})), (n, [r["cell"] for r in rows], n))
                # a cell with two inverted places in one word: the four outputs 0, in the frame 0x00001822 (runs 8 and 9) — each of the two places is written
                self.assertEqual(sorted(c for c in {r["cell"] for r in rows} if sum(r["cell"] == c for r in rows) == 2), {4: [0, 32], 5: [64, 96]}.get(k, []))
                self.assertEqual({(r["address"].rsplit("/", 1)[0], r["inverted"], r["asked"], r["as_said"], tuple(r["not_as_said"])) for r in rows}, {(f"{far}/{word}", inverted, True, True, ())})
                self.assertEqual((len(v["writes"]), {(w["address"], w["flip"]["word"], w["sent"], w["b_is_a"], w["stream_is_the_plan_s"], w["whole"], w["stat_after"], w["c_is_what_was_sent"],
                                                     w["c_is_what_was_sent_but_for_bits_named"], w["c_differs_in_bits"], w["c_differs_in_bits_not_named"]) for w in v["writes"]}),
                                 (2 * n, {(far, word, True, True, True, True, "0x46107ffc", False, True, 1, 0)}), "every write whole; reading C other than what was sent in one bit, which the write names")
                self.assertEqual((v["pl"]["counter_stood"], v["init_edges"]), (0, []))
                if not inverted:
                    # the place takes the write and keeps it; the other place of its cell, inverted and one bit lower in the frame after, turns with it and is the bit named
                    self.assertEqual({(tuple(r["other_places_of_the_cell"]), tuple(r["names"])) == ((f"0x00001822/{word}/{int(r['address'].rsplit('/', 1)[1]) - 1} inverted",),) * 2 for r in rows}, {True})
                    self.assertEqual({json.dumps(r["reading_c"], sort_keys=True) for r in rows}, {json.dumps({"is_reading_b": [False, False], "bits_not_as_sent": [1, 1]}, sort_keys=True)})
                    self.assertEqual({json.dumps(r["bit"], sort_keys=True) for r in rows},
                                     {json.dumps({"before_the_first_write": 0, "after_the_first_write": 1, "before_the_second_write": [1, 1], "after_the_second_write": 0}, sort_keys=True)})
                    for r in rows:
                        own = json.dumps([{"register": r["register"], "output": r["output"], "cell": r["cell"], "seen_from_the_place": "the output itself"}])
                        self.assertEqual((set(map(json.dumps, r["the_design_read_otherwise"]["turned_over"])), set(map(json.dumps, r["the_design_read_otherwise"]["after_the_second_write"]))),
                                         ({own}, {"[]"}))
                    self.assertEqual({w["bits_in_which_c_is_not_b"] for w in v["writes"]}, {2})
                    self.assertEqual([t["bits_other_than_the_base"] for t in v["frames"]["states"]], [0, 2, 0])
                    self.assertEqual([t["what"] for t in v["frames"]["states"][1]["listed"]], ["the place written", "another place of the output itself"])
                else:
                    # no write stays: the place reads 1 before and after each write, reading C is reading B, the design reads no output otherwise, the frames are the base
                    self.assertEqual({json.dumps(r["reading_c"], sort_keys=True) for r in rows}, {json.dumps({"is_reading_b": [True, True], "bits_not_as_sent": [1, 1]}, sort_keys=True)})
                    self.assertEqual({json.dumps(r["bit"], sort_keys=True) for r in rows},
                                     {json.dumps({"before_the_first_write": 1, "after_the_first_write": 1, "before_the_second_write": [1, 1], "after_the_second_write": 1}, sort_keys=True)})
                    self.assertEqual({json.dumps(x) for r in rows for x in r["the_design_read_otherwise"]["turned_over"] + r["the_design_read_otherwise"]["after_the_second_write"]}, {"[]"})
                    self.assertEqual({f"{r['address']} inverted" in r["names"] for r in rows}, {True}, "a write names the place it writes")
                    self.assertEqual({w["bits_in_which_c_is_not_b"] for w in v["writes"]}, {0})
                    self.assertEqual([t["bits_other_than_the_base"] for t in v["frames"]["states"]], [0, 0, 0])
                    self.assertEqual(v["bit_5"]["shown_after_records"], [])
                self.assertEqual((v["frames"]["with_the_last_place_turned_over"]["as_said"], v["frames"]["with_the_last_place_turned_over"]["other_than_the_base"]), (True, 0 if inverted else 2))
        # ---- the status: bit 5 in the two runs of the twelve and in no run of the inverted places; no other bit
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual([{k: r[k] for k in ("status_words", "bits", "after_records")} for r in listed["by_run"]],
                         [dict(status_seen.seen(x), after_records=status_seen.seen_after(x)) for x in verdicts])
        self.assertEqual((listed["bits"], listed["bits_after_records"], [[b["bit"] for b in r["bits"]] for r in listed["by_run"]]), ([5], [5], [[5], [5], [], [], [], []]))
        self.assertFalse((d / "grade.json").exists(), "nothing was graded")

    def test_the_sixteen_runs_that_read_the_frames_under_all_zero_and_all_one(self) -> None:
        """S5.1 (2026-12-16; docs/s5_plan.md, section 13): the chain taken again from the raw words, and what RESULT.md
        says of it — as many candidates as the design has cells, none inverted, in four frames of a column or twice four."""
        import collections
        import s5_chain, s5_predict
        d = ROOT / "evidence" / "s5_1_17A6"
        known = s5_chain.known_of_the_device()
        kept = {m: json.loads((d / s5_chain.kept_name(m)).read_text()) for m in ("zero", "one")}      # what the runs were made with, kept beside them
        a = s5_chain.assess(1, d, kept, known)
        self.assertEqual((a["state"], [(r["member"], r["share"], r["decision"]) for r in a["runs"]]),
                         ("complete", [(m, k, "complete" if (m, k) == ("one", 7) else "go on") for m in ("zero", "one") for k in range(8)]))
        found = json.loads((d / "candidates.json").read_text())
        self.assertEqual(found, json.loads(json.dumps(s5_chain.product(1, a, known))))
        self.assertEqual((found["candidates"], found["candidates_inverted"], found["cells_in_the_design"], found["label"]), (32768, 0, 32768, "half-open"))
        cols = s5_predict.columns(json.loads(s5_predict.CENSUS.read_text()))
        where = {far: (key, at) for key, fars in cols.items() for at, far in enumerate(fars)}
        frames, cells = collections.defaultdict(set), collections.Counter()
        for far, n in found["frames_with_candidates"].items():
            key, at = where[int(far, 16)]
            frames[key].add(at); cells[key] += n
        low, both = set(range(26, 30)), set(range(26, 30)) | set(range(32, 36))
        self.assertEqual((len(frames), {c for (_, c), at in frames.items() if at == both}), (34, {35, 37, 40, 43, 50, 52}))
        self.assertTrue(all(at in (low, both) for at in frames.values()))
        self.assertEqual(collections.Counter(found["frames_with_candidates"].values()), {192: 144, 128: 40})
        said = collections.Counter()
        for p in json.loads((ROOT / "evidence" / "s5_prediction_2026-12-15" / "prediction.json").read_text())["luts"]:
            if p["column"] is not None:
                said[(p["half"], p["column"])] += 64
        self.assertEqual((len(said), [k for k, n in said.items() if cells[k] != n]), (22, []))
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual((listed["runs"], listed["bits"], listed["bits_after_records"]), (16, [], []))

    def test_the_thirty_runs_that_gave_each_cell_of_the_luts_its_place(self) -> None:
        """S5.2 (2026-12-16; docs/s5_plan.md, section 14): the chain taken again from the raw words, the rule from the
        table, and what RESULT.md says of them — with the one form of the prediction that was wrong, and how."""
        import s5_chain, s5_decode, s5_predict, s5_rule
        d1, d = ROOT / "evidence" / "s5_1_17A6", ROOT / "evidence" / "s5_2_17A6"
        known = s5_chain.known_of_the_device()
        kept = lambda at, names: {m: json.loads((at / s5_chain.kept_name(m)).read_text()) for m in names}   # noqa: E731
        asked = [f"d{k}" for k in range(15)] + [f"w{k}" for k in range(1, 16)]
        before = s5_chain.assess(1, d1, kept(d1, ("zero", "one")), known)
        a = s5_chain.assess(2, d, kept(d, asked), known, before)
        self.assertEqual((a["state"], [r["member"] for r in a["runs"]]), ("complete", asked))
        table = json.loads((d / "table.json").read_text())
        self.assertEqual(table, json.loads(json.dumps(s5_chain.product(2, a, known))))
        self.assertEqual((table["cells_with_one_place"], table["cells_by_claims_after_the_digits"], table["false_claimants"], table["cells_inverted"], table["label"]),
                         (32768, {"1": 32768}, 0, 0, "half-open"))
        self.assertEqual(len({tuple(p) for l in table["luts"] for p in l["places"]}), 32768)
        # the other bits that move: a word of each frame that has candidates, and of no other frame
        zero_one = {r["member"]: {} for r in before["runs"]}
        for r in before["runs"]:
            zero_one[r["member"]].update(r["_frames"])
        places = s5_decode.candidates(zero_one["zero"], zero_one["one"])
        moved = s5_decode.others(places, {r["member"]: r["_frames"] for r in a["runs"]})
        self.assertEqual((len(moved), {w for _, w, _ in moved}, {b for _, _, b in moved}), (2184, {50}, set(range(13))))
        self.assertEqual({far for far, _, _ in moved}, {far for far, _, _ in places})
        # the rule and the prediction
        stored = json.loads((d / "rule.json").read_text())
        census, said = json.loads(s5_predict.CENSUS.read_text()), json.loads(s5_rule.PREDICTION.read_text())
        rule = s5_rule.rule(table, census, s5_rule.slicem_columns(s5_rule.SLICEM_SITES.read_text()))
        self.assertEqual((stored["rule"], stored["the_prediction"]), tuple(json.loads(json.dumps(x)) for x in (rule, s5_rule.held(table, said, census))))
        self.assertEqual((rule["one_rule"], len(rule["the_column"]), rule["the_frames_by_the_place_in_the_pair"]), (True, 23, {"even": [32], "odd": [26]}))
        self.assertEqual({k: (v["said_of"], v["so"]) for k, v in stored["the_prediction"].items()},
                         {"the_half": (512, 512), "the_column": (240, 240), "the_word": (512, 512), "the_half_word": (512, 512), "the_moves": (512, 0),
                          "not_the_memories_frames": (240, 240), "as_it_is": (512, 512)})
        found, told = stored["rule"]["the_moves"], said["forms"]["the_moves"]
        self.assertEqual([m[1] for m in found], [m[1] for m in told])
        self.assertEqual({(n >> 3 & 1, n & 1, told[n][0], found[n][0]) for n in range(64)}, {(0, 0, 2, 0), (0, 1, 3, 1), (1, 0, 0, 3), (1, 1, 1, 2)})
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual((listed["runs"], listed["bits"], listed["bits_after_records"]), (30, [], []))

    def test_the_eight_runs_that_held_the_table_of_the_luts_to_a_member_it_was_not_made_from(self) -> None:
        """S5.3 (2026-12-16; docs/s5_plan.md, section 15): every cell as the table says, taken again from the raw words; and
        in all of block type 0 nothing differs from `zero` or from `one` but the cells and a word of their frames."""
        import s5_judge, s5_states
        d1, d = ROOT / "evidence" / "s5_1_17A6", ROOT / "evidence" / "s5_3_17A6"
        self.assertEqual([json.loads((d / f"run{k:02d}" / "verdict.json").read_text())["run"] for k in range(8)], [{"member": "w16", "kind": "whole", "share": k} for k in range(8)])
        frames: dict[str, dict] = {"zero": {}, "one": {}, "w16": {}}
        for at, n in ((d1, 16), (d, 8)):
            for k in range(n):
                raw = (at / f"run{k:02d}" / "result.bin").read_bytes()
                member = json.loads((at / f"run{k:02d}" / "verdict.json").read_text())["run"]["member"]
                frames[member].update(s5_judge.frames(list(struct.unpack("<%dI" % (len(raw) // 4), raw))))
        self.assertEqual([len(f) for f in frames.values()], [3864] * 3)
        table = json.loads((ROOT / "evidence" / "s5_2_17A6" / "table.json").read_text())
        cells = {(int(f, 16), w, b): 64 * l["lut"] + a for l in table["luts"] for a, (f, w, b) in enumerate(l["places"])}
        words = s5_states.contents("w16")
        holds = {n: words[n // 64] >> n % 64 & 1 for n in range(32768)}
        self.assertEqual((len(cells), sum(holds.values())), (32768, 16328))
        self.assertEqual([p for p, n in cells.items() if frames["w16"][p[0]][p[1]] >> p[2] & 1 != holds[n]], [])
        for name, n_cells, n_others in (("zero", 16328, 1084), ("one", 16440, 1084)):
            moved = [(far, w, b) for far, f in frames[name].items() for w, x in enumerate(f) if x != frames["w16"][far][w] for b in range(32) if (x ^ frames["w16"][far][w]) >> b & 1]
            others = [p for p in moved if p not in cells]
            self.assertEqual((len(moved) - len(others), len(others), {w for _, w, _ in others}, {b for _, _, b in others}), (n_cells, n_others, {50}, set(range(13))))
            self.assertLessEqual({far for far, _, _ in others}, {far for far, _, _ in cells})
        said = json.loads((d / "confirmed.json").read_text())
        self.assertEqual((said["holds"], said["cells"], said["as_the_table_says"], said["wrong"], said["not_read"], said["label"]), (True, 32768, 32768, [], [], "half-open"))
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual((listed["runs"], listed["bits"], listed["bits_after_records"]), (8, [], []))

    def test_the_three_runs_that_turned_over_44_cells_at_eleven_sites_of_luts_used_as_ram(self) -> None:
        """S5.5 (2026-12-17; docs/s5_plan.md, section 17): the chain as it stands, taken again from the raw words; and, beside
        the judge, every frame of every state against S2.5's frames: nothing differs but the cells that stood turned over."""
        import s1a_run, s5_5_chain, s5_5_judge
        d = ROOT / "evidence" / "s5_5_17A6"
        known = s1a_run.known_for("s5_5r0")
        a = s5_5_chain.assess(d, [json.loads((d / f"expected_s5_5r{k}.json").read_text()) for k in range(3)], known)
        self.assertEqual((a["state"], a["closing"]), ("complete", {"cells": 44, "in_a_table": 44, "follow": 44, "sites": 11, "problems": []}))
        table = json.loads((d / "write_table.json").read_text())
        self.assertEqual((table["label"], table["counts"], [e["follows"] for e in table["entries"]]), ("half-open", {"sites": 11, "cells": 44, "follow": 44}, [True] * 44))
        loaded = s5_5_judge.stored_as_loaded(s5_5_judge.LOADED_IN)["frames"]
        stood, quiet_of_the_unsaid = [], 0
        for k, n_frames in enumerate((222, 228, 162)):
            raw = (d / f"run{k:02d}" / "result.bin").read_bytes()
            words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
            seen: dict[int, set] = {0: set(), 1: set(), 2: set()}
            other: dict[int, set] = {0: set(), 1: set(), 2: set()}
            for i in range(words[3]):
                r = words[words[7] + 480 * i:][:480]
                if r[1] or r[2] or r[15] >= 0x100:                              # the reference frame, a read that failed, a write's or a register's
                    continue
                for j in range(r[14]):
                    frame = r[s5_5_judge.DATA + 101 * (j + 1):][:101]
                    seen[r[12]].add(r[0] + j)
                    other[r[12]] |= {(r[0] + j, w, b) for w in range(101) if frame[w] != loaded[r[0] + j][w] for b in range(32) if (frame[w] ^ loaded[r[0] + j][w]) >> b & 1}
            self.assertEqual([len(x) for x in seen.values()], [n_frames] * 3)
            self.assertEqual((other[0], other[2]), (set(), set()))
            stood.append(other[1])
            bit5 = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())["bit_5"]
            quiet_of_the_unsaid += len(set(bit5["nothing_said_of_records"]) - set(bit5["shown_after_records"]))
        last = {tuple(int(x, 0) for x in e["address"].split("/")) for e in table["entries"] if e["memory"] == 3}
        self.assertEqual(([len(x) for x in stood], set().union(*stood)), ([4, 4, 3], last))
        self.assertEqual(quiet_of_the_unsaid, 0, "it showed at every record of which nothing had been said")
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual((listed["runs"], listed["bits"], listed["bits_after_records"]), (3, [5], [5]))

    def test_the_fourteen_runs_that_turned_over_344_cells_of_ordinary_luts_at_23_sites(self) -> None:
        """S5.4 (2026-12-19; docs/s5_plan.md, section 20): the chain as it stands, taken again from the raw words; and, beside
        the judge, every frame of every state against S5.3's frames: nothing differs but the cells that stood turned over,
        which are the last cell of each site of each run. Bit 5 after the records it was said for beforehand, and no other."""
        import collections
        import s1a_run, s5_4_chain, s5_4_judge, s5_5_judge
        d = ROOT / "evidence" / "s5_4_17A6"
        known = s1a_run.known_for("s5_4r0")
        a = s5_4_chain.assess(d, [json.loads((d / f"expected_s5_4r{k}.json").read_text()) for k in range(14)], known)
        self.assertEqual((a["state"], a["closing"]), ("complete", {"cells": 344, "in_a_table": 344, "follow": 344, "sites": 23, "problems": []}))
        table = json.loads((d / "write_table.json").read_text())
        self.assertEqual((table["label"], table["counts"], [e["follows"] for e in table["entries"]]), ("half-open", {"sites": 23, "cells": 344, "follow": 344}, [True] * 344))
        self.assertEqual(collections.Counter((e["site"] == "SLICE_X11Y7", e["position"]) for e in table["entries"]),
                         {(whole, lut): n for whole, n in ((True, 64), (False, 22)) for lut in ("A6LUT", "B6LUT", "C6LUT", "D6LUT")})
        self.assertEqual(collections.Counter(e["loaded_with"] for e in table["entries"]), {1: 179, 0: 165})
        loaded = s5_4_judge.stored_as_loaded(s5_4_judge.READ_IN)["frames"]
        stood, said, shown = [], 0, 0
        for k, n_frames in enumerate((72, 72, 72, 72, 69, 69, 66, 66, 186, 189, 216, 180, 180, 114)):
            raw = (d / f"run{k:02d}" / "result.bin").read_bytes()
            words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
            seen: dict[int, set] = {0: set(), 1: set(), 2: set()}
            other: dict[int, set] = {0: set(), 1: set(), 2: set()}
            for i in range(words[3]):
                r = words[words[7] + 480 * i:][:480]
                if r[1] or r[2] or r[15] >= 0x100:                              # the reference frame, a read that failed, a write's or a register's
                    continue
                for j in range(r[14]):
                    frame = r[s5_5_judge.DATA + 101 * (j + 1):][:101]
                    seen[r[12]].add(r[0] + j)
                    other[r[12]] |= {(r[0] + j, w, b) for w in range(101) if frame[w] != loaded[r[0] + j][w] for b in range(32) if (frame[w] ^ loaded[r[0] + j][w]) >> b & 1}
            self.assertEqual([len(x) for x in seen.values()], [n_frames] * 3)
            self.assertEqual((other[0], other[2]), (set(), set()))
            stood.append(other[1])
            bit5 = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())["bit_5"]
            self.assertEqual((bit5["shown_after_records"], bit5["nothing_said_of_records"], bit5["still_set_after_clearing"]), (bit5["said_to_show_after_records"], [], []))
            said, shown = said + len(bit5["said_to_show_after_records"]), shown + len(bit5["shown_after_records"])
        last: dict[tuple, dict] = {}
        for e in table["entries"]:
            if (e["run"], e["site"]) not in last or e["writes"][0] > last[e["run"], e["site"]]["writes"][0]:
                last[e["run"], e["site"]] = e
        self.assertEqual(([len(x) for x in stood], set().union(*stood)), ([1] * 8 + [4] * 5 + [2], {tuple(int(x, 0) for x in e["address"].split("/")) for e in last.values()}))
        self.assertEqual((said, shown), (1062, 1062))
        listed = json.loads((d / "status_seen.json").read_text())
        self.assertEqual((listed["runs"], listed["bits"], listed["bits_after_records"]), (14, [5], [5]))

    def test_the_thirty_runs_of_the_pins_and_the_graph_they_give(self) -> None:
        """S5.6 (2026-12-21; docs/s5_plan.md, section 22): both chains taken again from the raw words, and the graph they give
        is the one stored. Beside the program that reads the graph, by another way: what the stored graph says must turn —
        in a member, a LUT turns with every source its input of that number leads back to — is what the tables of both
        parts have, at every write and at every turn of a bit of the register. The comparison made again is the one stored.
        Bit 5 after the records it was said for beforehand, and no other."""
        import s5_6_chain, s5_6_compare
        d1, d2 = s5_6_chain.DIRS[1], s5_6_chain.DIRS[2]
        one = s5_6_chain.part_1_stands(d1, committed=lambda _: "")
        a1 = one["_assessed"]
        self.assertEqual((one["why"], a1["state"], a1["closing"], a1["set_aside"]), ("", "complete", {"problems": [], "members": 6, "turns_of_a_bit_of_the_register": 72}, ["halted_at_run00"]))
        self.assertEqual(json.loads(json.dumps(s5_6_chain.as_loaded(a1))), json.loads((d1 / "as_loaded.json").read_text()))
        self.assertFalse((d1 / "halted_at_run00" / "run00" / "result.bin").exists(), "the run that halted at its load brought nothing back")
        graph = json.loads((d2 / "graph.json").read_text())
        self.assertEqual(json.loads(json.dumps(s5_6_chain.found(d1, d2))), graph)
        self.assertEqual((graph["whole"], graph["label"], graph["counts"], graph["listed"], graph["not_turned"], graph["given_back"], graph["dna"]),
                         (True, "half-open", {"inputs": 384, "with_a_driver": 384, "on_a_lut": 92, "on_the_register": 292, "listed": 0}, [], {},
                          {"readings": 26496, "turned": 503, "not_given_back": []}, "160b5c163258854"))
        self.assertEqual((graph["cost"]["runs"], graph["cost"]["writes"], graph["cost"]["writes_for_one_net_at_every_input_of_every_lut"], graph["cost"]["seconds_on_the_board"]), (24, 768, 12, 5865.0))
        pins = graph["pins"]
        self.assertEqual(([len(x) for x in pins], sorted({len(d) for x in pins for d in x}), [y for y, x in enumerate(pins) for d in x if d.get("lut") == y]), ([6] * 64, [1], []))

        def root(y: int, j: int) -> int:                    # the bit of the register that input j of LUT y leads back to, through inputs j
            for _ in range(65):
                if "register" in pins[y][j]:
                    return pins[y][j]["register"]
                y = pins[y][j]["lut"]
            self.fail("a ring in the graph")

        def below(x: int, j: int) -> int:                   # the LUTs that turn with LUT x in member j, itself among them
            reach = {x}
            while True:
                more = {y for y in range(64) if y not in reach and pins[y][j].get("lut") in reach}
                if not more:
                    return sum(1 << y for y in reach)
                reach |= more
        for j in range(6):                                  # part 1: a bit of the register turned alone, from zero and from all ones
            v = json.loads((d1 / f"run{j:02d}" / "verdict.json").read_text())
            self.assertEqual((v["verdict"], v["problems"], v["run"]["member"], len(v["table"]), v["bit_5"]["shown_after_records"]), ("PASS", [], f"p{j}", 12, []))
            for e in v["table"]:
                with_it = sum(1 << y for y in range(64) if root(y, j) == e["register_bit"])
                self.assertEqual(int(e["outputs"], 16), with_it if e["from"] == "zero" else with_it ^ (1 << 64) - 1, (j, e))
        turned, said, shown, steps, luts = 0, 0, 0, [], []
        for k in range(24):                                 # part 2: a LUT turned over at address 0 and turned back
            v = json.loads((d2 / f"run{k:02d}" / "verdict.json").read_text())
            j = k // 4
            self.assertEqual((v["verdict"], v["problems"], v["run"]["member"], len(v["table"]), len(v["writes"]), v["frames"]["other_than_they_must_be"]), ("PASS", [], f"p{j}", 16, 32, []))
            for e in v["table"]:
                self.assertEqual((int(e["outputs_turned_over"], 16), int(e["outputs_turned_back"], 16), e["follows"]), (below(e["lut"], j), 0, True), (k, e["lut"]))
                turned += bin(below(e["lut"], j)).count("1") - 1
                luts.append((j, e["lut"]))
            bit5 = v["bit_5"]
            self.assertEqual((bit5["shown_after_records"], bit5["nothing_said_of_records"], bit5["still_set_after_clearing"], bit5["as_said"]), (bit5["said_to_show_after_records"], [], [], True))
            said, shown = said + len(bit5["said_to_show_after_records"]), shown + len(bit5["shown_after_records"])
            steps.append(v["pl"]["counter_largest_step"])
        self.assertEqual((sorted(luts), turned, said, shown), ([(j, x) for j in range(6) for x in range(64)], 119, 1152, 1152))
        self.assertEqual((min(steps), max(steps)), (5583102, 5622663))
        stored = json.loads((d2 / "comparison.json").read_text())
        again = s5_6_compare.compare(graph, json.loads(s5_6_compare.NETS.read_text()))
        self.assertEqual({key: stored[key] for key in again}, json.loads(json.dumps(again)))
        self.assertEqual((stored["the_graph_is_the_design_s"], stored["counts"]["alike"], stored["missed"], stored["not_there"], stored["register_inputs_other"], stored["nets"]["in_git_before_the_graph"],
                          stored["controls"]["askings"], stored["controls"]["of_those_read_something"], stored["controls"]["of_those_read_nothing"]), (True, 384, [], [], [], True, 26496, [], []))
        for d, runs, bits in ((d1, 6, []), (d2, 24, [5])):
            listed = json.loads((d / "status_seen.json").read_text())
            self.assertEqual((listed["runs"], listed["bits"], listed["bits_after_records"]), (runs, bits, bits))

    def test_the_twenty_nine_runs_that_gave_each_cell_of_the_block_rams_its_place(self) -> None:
        """BRAM.1 to BRAM.4 (2026-12-23; docs/bram_plan.md, sections 17 to 21): the four chains taken again from the raw
        words of their runs — each is complete in the runs it planned, its product is the one stored beside them, and
        the table is the file of the hash the later steps name. Git is asked nothing here, so that a copy of the tree
        without its repository holds them the same (review of 2804bf3: this file held every stage to S5.6 and none
        of these)."""
        import bram_chain
        free = lambda _: ""    # noqa: E731
        known = bram_chain.known_of_the_device()
        chains, why = bram_chain.up_to(4, bram_chain.DIRS, known, free)
        self.assertEqual(why, "")
        chains[4] = bram_chain.assess(4, bram_chain.DIRS[4], bram_chain.built_sets(4), known, chains)
        self.assertEqual(bram_chain.stands(4, bram_chain.DIRS[4], chains[4], known, free), "")
        for step, runs in ((1, 4), (2, 20), (3, 3), (4, 2)):
            a = chains[step]
            self.assertEqual((a["state"], len(a["runs"]), a["runs_planned"], a["closing"]["problems"]), ("complete", runs, runs, []), step)
            self.assertEqual([r["decision"] for r in a["runs"]], ["go on"] * (runs - 1) + ["complete"], step)
            for k in range(runs):
                v = json.loads((bram_chain.DIRS[step] / f"run{k:02d}" / "verdict.json").read_text())
                self.assertEqual((v["verdict"], v["problems"]), ("PASS", []), (step, k))
        one, two, three, four = (chains[s]["closing"] for s in (1, 2, 3, 4))
        self.assertEqual((one["candidates"], one["candidates_inverted"], one["cells_in_the_design"], one["frames_read"], len(one["frames_with_candidates"]), one["the_reads_left_the_memories_alone"]),
                         (2211840, 0, 2211840, 1280, 768, True))
        self.assertEqual(one["as_loaded_with_the_clock_stopped"], {"frames": 1280, "frames_unlike_those_read_with_the_clock_going": 0, "the_first": []})
        self.assertEqual(one["an_output_moved"], {"as loaded": {"runs": 4, "of": 4}, "as loaded, the clock stopped": {"runs": 4, "of": 4}, "zero": {"runs": 0, "of": 4}, "one": {"runs": 0, "of": 4}})
        self.assertEqual((two["outcome"], two["cells_with_one_place"], two["cells_inverted"], two["false_claimants"], two["spelled_no_cell"], two["without"], two["several"], two["the_reads_left_the_memories_alone"]),
                         ("7: one place for each of the 2211840 cells", 2211840, 0, 0, 0, 0, 0, True))
        raw = (bram_chain.DIRS[2] / "table.bin").read_bytes()
        said = json.loads((bram_chain.DIRS[2] / "table.json").read_text())
        self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest(), said["table"]["sha256"], len(said["frames"])),
                         (4 * 2211840, "905f6f8cbaa6afcf9045acb930da3ca6f7e96bad5d71c526573ce9e12ca252ce", "905f6f8cbaa6afcf9045acb930da3ca6f7e96bad5d71c526573ce9e12ca252ce", 768))
        holds = {"cells": 2211840, "as_the_table_says": 2211840, "wrong": 0, "not_read": 0, "wrong_first": [], "not_read_first": [], "holds": True}
        self.assertEqual((three["confirmed"], three["as_loaded"], three["the_reads_left_the_memories_alone"]), (dict(holds, content="w19"), dict(holds, content="w0"), True))
        self.assertEqual((four["words_the_design_found_unlike"], four["passes_of_the_design_over_its_memories"], four["the_memories_held_the_content_afterwards"], four["frames_held_to_the_table"]),
                         (173, 117, True, dict(holds, content="w1")))
        shown = sum(one["bit_5_shown_after_reads"].values()) + sum(two["bit_5_shown_after_reads"].values()) + sum(three["bit_5_shown_after_reads"].values()) + sum(four["bit_5_shown_after_reads"].values())
        self.assertEqual(shown, 11868, "bit 5 after 11,868 of the 12,728 reads of the four steps (section 21)")
        first = ROOT / "evidence" / "bram_1_17A6"                       # the run of the first plan, on which the chain halted (section 15): stored, and of no chain
        self.assertTrue((first / "run00" / "result.bin").is_file() and first not in bram_chain.DIRS.values())

    def test_the_twenty_four_runs_under_the_design_of_halves(self) -> None:
        """BRAM.6 to BRAM.10 (2026-12-24; docs/bram_plan.md, section 28): the six chains of the design bram_b taken again
        from the raw words of their runs — each is complete in the runs it planned and its product is the one stored
        beside them — and what they found, with the prediction stored before the design was on a card held against
        it. Git is asked nothing here, as in the test before this one."""
        import bramb_chain as C
        free = lambda _: ""    # noqa: E731
        known = C.known_of_the_device()
        chains, why = C.up_to(10, C.DIRS, known, free)
        self.assertEqual(why, "")
        chains[10] = C.assess(10, C.DIRS[10], C.built_sets(10), known, chains)
        self.assertEqual(C.stands(10, C.DIRS[10], chains[10], known, free), "")
        for step, runs in ((6, 3), (7, 12), (8, 3), (9, 3), (C.SWEEP, 1), (10, 2)):
            a = chains[step]
            self.assertEqual((a["state"], len(a["runs"]), a["runs_planned"], a["closing"]["problems"]), ("complete", runs, runs, []), step)
            self.assertEqual([r["decision"] for r in a["runs"]], ["go on"] * (runs - 1) + ["complete"], step)
            for k in range(runs):
                v = json.loads((C.DIRS[step] / f"run{k:02d}" / "verdict.json").read_text())
                self.assertEqual((v["verdict"], v["problems"], v["pl"]["die"], v["registers"]["CTL0"]["value"]), ("PASS", [], "0x160b5c163258854", "0x00000501"), (step, k))
        six, seven, eight, nine, sweep, ten = (chains[s]["closing"] for s in (6, 7, 8, 9, C.SWEEP, 10))
        self.assertTrue(all(c["the_reads_left_the_memories_alone"] for c in (six, seven, eight, nine, ten)) and sweep["the_reads_left_the_memories_alone"] is None)
        # BRAM.6: the candidates are the places of the table of bram_a
        self.assertEqual(six["outcome"], "1: the 2211840 candidates are the places of the table of BRAM.2, none more, none fewer, none inverted otherwise")
        self.assertEqual((six["candidates"], six["candidates_inverted"], six["cells_in_the_design"], six["frames_read"], len(six["frames_with_candidates"]), six["runs_of_step_7"]), (2211840, 0, 2211840, 1280, 768, 12))
        self.assertEqual((six["held_to_the_table_of_bram_a"]["both"], six["held_to_the_table_of_bram_a"]["the_same"]), (2211840, True))
        self.assertEqual((six["what_else_the_frames_hold"]["bits_that_move_and_are_no_candidates"], six["what_else_the_frames_hold"]["bits_that_are_no_candidates_and_read_one_throughout"]), (0, 7680))
        self.assertEqual(six["an_output_moved"], {"as loaded": {"runs": 3, "of": 3}, "zero": {"runs": 0, "of": 3}, "one": {"runs": 0, "of": 3}})
        self.assertEqual({k: (len(v["A"]), len(v["B"])) for k, v in six["halves_whose_output_moved"].items()}, {"as loaded": (120, 120), "zero": (0, 0), "one": (0, 0)})
        # BRAM.7: one place for every cell, and the table
        holds = {"cells": 2211840, "as_the_table_says": 2211840, "wrong": 0, "not_read": 0, "wrong_first": [], "not_read_first": [], "holds": True}
        self.assertEqual(seven["outcome"], "3: every candidate spells the number of a cell and every one of the 2211840 cells is spelled once")
        self.assertEqual((seven["cells_with_one_place"], seven["cells_inverted"], seven["spelled_no_cell"], seven["without"], seven["several"]), (2211840, 0, 0, 0, 0))
        self.assertEqual(seven["held_to_the_words_beside_the_digits"], {"w1": dict(holds, content="w1"), "w2": dict(holds, content="w2")})
        raw = (C.DIRS[7] / "table.bin").read_bytes()
        said = json.loads((C.DIRS[7] / "table.json").read_text())
        self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest(), said["table"]["sha256"], len(said["frames"]), len(said["halves"]), said["words"], said["width"]),
                         (4 * 2211840, "11df4c5498e9ade5eadd4269684f3ef746dd3c36244f08cabf97fbed48e1e7a9", "11df4c5498e9ade5eadd4269684f3ef746dd3c36244f08cabf97fbed48e1e7a9", 768, 120, 1024, 18))
        # BRAM.8: the table confirmed, and the two designs put on one another
        self.assertEqual((eight["confirmed"], eight["as_loaded"]), (dict(holds, content="w19"), dict(holds, content="w0")))
        both = eight["the_two_designs_on_one_another"]
        self.assertEqual((both["places_in_both_tables"], both["places_in_one_table_alone"], both["inverted_in_one_and_not_the_other"], both["every_site_is_two_halves"], both["one_rule_for_every_site"],
                          both["the_rule_is_one_for_every_address"], len(both["sites"])), (2211840, 0, 0, True, True, True, 60))
        self.assertEqual([(e["bit_of_the_site"], e["which_half"], e["address_less_the_site_s"], e["bit_of_the_half"]) for e in both["rule"]], [(b, b % 2, 0, b // 2) for b in range(36)],
                         "bit b of a site's word is bit b // 2 of the half b % 2, at the same address")
        # BRAM.9: which outputs move, part by part; nothing of it was as said beforehand
        self.assertEqual([(p["part"], p["reads"], p["frames"], p["halves_with_a_cell_in_a_frame_read"], p["halves_whose_output_moved"]["A"], len(p["halves_whose_output_moved"]["B"]),
                           p["moved_with_no_cell_in_a_frame_read"], p["had_a_cell_in_a_frame_read_and_did_not_move"]) for p in nine["parts"]],
                         [("the columns of a row that have no candidate", 86, 256, 0, list(range(20, 40)), 17, list(range(20, 40)), 0),
                          ("one column with candidates", 43, 128, 20, list(range(20, 40)) + list(range(60, 80)), 37, list(range(60, 80)), 0),
                          ("block type 0", 174, 516, 0, [], 0, [], 0)])
        self.assertEqual(list(nine["said_beforehand_and_whether_it_held"].values()), [False, False, False])
        # BRAM.9s: the design reading its memories meanwhile
        self.assertEqual((sweep["passes_of_the_design_over_its_memories"], sweep["words_the_design_found_unlike"], sweep["the_memories_held_the_content_afterwards"], len(sweep["log"])), (30, 81, True, 64))
        self.assertEqual(list(sweep["said_beforehand_and_whether_it_held"].values()), [True, True])
        self.assertEqual({k: sweep["frames_held_to_the_table"][k] for k in ("cells", "as_the_table_says", "wrong", "not_read")}, {"cells": 2211840, "as_the_table_says": 1105920, "wrong": 0, "not_read": 1105920})
        # BRAM.10: the other side of bit 5, as the map of S5 said of the words before they were written
        self.assertEqual({k: (s["words_written"], s["reads"], s["bit_5_shown_after"], s["the_map_says_it_shows_after"], s["reads_the_map_does_not_say_of"], s["reads_not_as_the_map_says"],
                              s["frames_with_cells_whose_check_is_what_their_content_gives"], s["frames_held_to_the_table"]["holds"]) for k, s in ten["states"].items()},
                         {"q": (768, 258, 0, 0, 0, 0, 768, True), "q, a cell more": (832, 258, 64, 64, 0, 0, 704, True), "zero": (0, 258, 258, 258, 0, 0, 0, True)})
        self.assertTrue(ten["the_map_holds_on_this_side"])
        self.assertEqual(sum(sum(c["bit_5_shown_after_reads"].values()) for c in (six, seven, eight, nine, sweep, ten)), 7718)
        # the prediction of 2026-12-23, form by form: the pair and the address held; the split, the order and the bits did not
        said = json.loads((ROOT / "evidence" / "bramb_prediction_2026-12-23" / "prediction.json").read_text())
        self.assertEqual([(s["site"], s["halves"]) for s in said["sites"]], [(s["site"], s["halves"]) for s in both["sites"]])
        rule = lambda d: {e["bit_of_the_site"]: (e["which_half"], e["address_less_the_site_s"], e["bit_of_the_half"]) for e in d}    # noqa: E731
        was, found = rule(said["rule"]), rule(both["rule"])
        self.assertEqual(([b for b in range(36) if was[b] == found[b]], sum(was[b][1] == found[b][1] for b in range(36))), ([0, 31, 32, 35], 36))
        self.assertEqual([(len(p["halves_with_a_cell_in_a_frame_read"]), q["halves_with_a_cell_in_a_frame_read"]) for p, q in zip(said["the_outputs"], nine["parts"])], [(0, 0), (20, 20), (0, 0)])

    def test_the_three_runs_of_the_last_read_of_a_column(self) -> None:
        """BRAM.9e (2026-12-25; docs/bram_plan.md, sections 30 and 33): the chain of the last read taken again from
        the raw words of its three runs, over the six chains before it; it is complete and its product is the one
        stored beside the runs. What was said beforehand held of each part: with the last read of the columns that
        have no candidate taken away no output moved; that read alone, of two frames with no cell in them, moved
        the outputs of the twenty halves with a cell in the frame after it, and each showed on port A the word of
        the one address whose cells lie in that frame; and a column with candidates, less its last read, moved its
        own twenty and no other. Beside step 9: the twenty that moved under the columns without a candidate were
        the last read's, and the twenty more that moved under the column with candidates are not there without
        its last read. Git is asked nothing here."""
        import bramb_chain as C
        free = lambda _: ""    # noqa: E731
        known = C.known_of_the_device()
        chains, why = C.up_to(C.EDGE, C.DIRS, known, free)
        self.assertEqual((why, sorted(chains, key=C.ORDER.index)), ("", list(C.ORDER[:6])))
        a = C.assess(C.EDGE, C.DIRS[C.EDGE], C.built_sets(C.EDGE), known, chains)
        self.assertEqual(C.stands(C.EDGE, C.DIRS[C.EDGE], a, known, free), "")
        self.assertEqual((a["state"], len(a["runs"]), a["runs_planned"], a["closing"]["problems"]), ("complete", 3, 3, []))
        self.assertEqual([r["decision"] for r in a["runs"]], ["go on", "go on", "complete"])
        for k in range(3):
            v = json.loads((C.DIRS[C.EDGE] / f"run{k:02d}" / "verdict.json").read_text())
            self.assertEqual((v["verdict"], v["problems"], v["pl"]["die"], v["registers"]["CTL0"]["value"]), ("PASS", [], "0x160b5c163258854", "0x00000501"), k)
        e = a["closing"]
        own, b17 = list(range(20, 40)), [h for h in range(20, 40) if h not in (24, 36, 37)]
        self.assertEqual([(p["part"], p["reads"], p["frames"], p["first"], p["last"], p["frames_after_the_last_frame_of_a_read_that_were_not_read"], p["halves_with_a_cell_in_a_frame_read"],
                           p["halves_with_a_cell_in_a_frame_after_and_in_none_read"], p["events"], p["halves_whose_output_moved"], p["moved_with_no_cell_in_a_frame_read_or_after"],
                           p["port_a_did_not_move"], p["logged"]) for p in e["parts"]],
                         [("the columns of a row that have no candidate, less their last read", 85, 254, "0x00800000", "0x008000fd", ["0x008000fe"], [], [], 0, {"A": [], "B": []}, [],
                           {"with_a_cell_in_a_frame_read": [], "with_a_cell_in_a_frame_after": []}, 0),
                          ("that last read alone", 1, 2, "0x008000fe", "0x008000ff", ["0x00800100"], [], own, 20, {"A": own, "B": b17}, [],
                           {"with_a_cell_in_a_frame_read": [], "with_a_cell_in_a_frame_after": []}, 20),
                          ("one column with candidates, less its last read", 42, 126, "0x00800100", "0x0080017d", ["0x0080017e"], own, [], 1494, {"A": own, "B": own}, [],
                           {"with_a_cell_in_a_frame_read": [], "with_a_cell_in_a_frame_after": []}, 64)])
        self.assertEqual(list(e["said_beforehand_and_whether_it_held"].values()), [True, True, True])
        self.assertEqual((e["the_reads_left_the_memories_alone"], e["an_output_moved"], e["bit_5_shown_after_reads"]), (True, {"w3": {"runs": 2, "of": 3}}, {"w3": 42}))
        alone, less = e["parts"][1]["log"], e["parts"][2]["log"]
        self.assertEqual(([x["half"] for x in alone], {x["port_a"] for x in alone}), (own, {True}), "the last read alone: one event a half, each on port A")
        self.assertEqual({(x["addresses_of_the_half_that_hold_what_port_a_showed"], tuple(x["the_first"]), x["a_cell_of_theirs_lies_in_a_frame_read"], x["a_cell_of_theirs_lies_in_a_frame_after"])
                          for x in alone}, {(1, (6,), False, True)}, "what each showed is the word of address 6, whose cells lie in the frame after the read and in none read")
        self.assertEqual({(x["port_a"], x["addresses_of_the_half_that_hold_what_port_a_showed"], x["a_cell_of_theirs_lies_in_a_frame_read"]) for x in less}, {(True, 1, True)})
        nine = chains[9]["closing"]["parts"]                # beside step 9, whose first two parts are these with their last reads
        self.assertEqual((nine[0]["events"], nine[0]["halves_whose_output_moved"]), (e["parts"][1]["events"], e["parts"][1]["halves_whose_output_moved"]),
                         "all that moved under the columns without a candidate moved under their last read alone")
        self.assertEqual((sorted(set(nine[1]["halves_whose_output_moved"]["A"]) - set(e["parts"][2]["halves_whose_output_moved"]["A"])), nine[1]["events"] - e["parts"][2]["events"]),
                         (list(range(60, 80)), 116), "the halves of the next column moved in step 9 and do not without the column's last read")

    def test_the_runs_of_the_write_side(self) -> None:
        """BRAM.12 and BRAM.13 (2026-12-26; docs/bram_plan.md, sections 44 to 47): the two chains taken again from the
        raw words of their runs. BRAM.12 is complete and its product is the one stored beside the runs: five frames
        of block type 1, each sent back as it was read with the frame after it, read as before — which a frame sent
        back as read does whether the device wrote it or not. BRAM.13 is halted at its first run: one cell was turned
        over in the frame that was sent, the transfer ended in no error, and the reading after it has the cell as it
        was; the prober stopped there, one write of six made, and none of the run's three lines holds. The run with
        the clock of the memories stopped is no run of that chain: it was made alone and is stored apart, and taken
        again it says the same of a cell of another memory. So BRAM.13 has no product, and a chain of BRAM.14 is held.
        What the runs do not say is why. Git is asked nothing here."""
        import bramw_chain as C
        import bramw_states as st
        import s1a_run
        from s2_2_chain import declared
        free = lambda _: ""    # noqa: E731
        known = s1a_run.known_for(st.set_name(12, 0))
        a = C.assess(12, C.DIRS[12], C.built_sets(12), known)
        self.assertEqual(C.stands(12, C.DIRS[12], a, known, free), "")
        self.assertEqual((a["state"], [r["decision"] for r in a["runs"]], a["closing"]), ("complete", ["go on", "complete"], {"problems": [], "frames": 5, "in_a_table": 5, "as_they_were": 5}))
        self.assertEqual([(r["judge"], r["writes"], r["lines"], r["lines_that_hold"], r["status_bits_other_than_bit_5"], r["bit_5"]["as_said"]) for r in a["runs"]],
                         [("PASS", 1, 1, 1, [], True), ("PASS", 4, 4, 4, [], True)])
        rows = [row for r in a["runs"] for row in r["_table"]]
        self.assertEqual([row["frame"] for row in rows], ["0x0080010b", "0x00800255", "0x00c0017a", "0x00c001a0", "0x00c00245"])
        self.assertEqual({(row["whole"], row["the_three_readings_alike_and_as_stored"], row["as_it_was"]) for row in rows}, {(True, True, True)})
        self.assertEqual(json.loads((C.DIRS[12] / C.PRODUCT[12]).read_text()), json.loads(json.dumps(C.product(12, a, known))))
        self.assertEqual(json.loads((C.DIRS[12] / "chain.json").read_text()), json.loads(json.dumps(C.brief(a))))

        known, built = s1a_run.known_for(st.set_name(13, 0)), C.built_sets(13)
        b = C.assess(13, C.DIRS[13], built, known)
        (r,) = b["runs"]
        said = lambda far, bit: [f"write 0: reading C (record 138) has {far} other than it must be in 1 bit(s), word 0 bit {bit} the first: what the read side stored of it, with the bits "    # noqa: E731
                                 "that stand turned over", "write 0: the bit at the place reads 0 after it; it was to be turned over to 1",
                                 "the run did not complete: status 0xb42 (reading C was not what was sent)"]
        self.assertEqual((b["state"], b["runs_planned"], r["decision"], b["why"]),
                         ("halted", 3, "halt", ["run00: the run script's verdict is FAIL: []", f"run00: the judge says FAIL: {said('0x0080010b', 0)}"]))
        self.assertEqual(json.loads((C.DIRS[13] / "chain.json").read_text()), json.loads(json.dumps(C.brief(b))))
        self.assertFalse((C.DIRS[13] / C.PRODUCT[13]).exists())
        self.assertEqual((C.up_to(13, C.DIRS, free), C.up_to(14, C.DIRS, free)),
                         ("", "BRAM.13 is halted, not complete, when its stored runs are taken again: run00: the run script's verdict is FAIL: []"))
        alone = ROOT / "evidence" / "bram_13_1_17A6"
        # the lone run is held to the set and the image kept beside it, as a chain holds its runs to theirs: the build's image is another since BRAM.15
        # (docs/bram_plan.md, section 53 — until then this test took it with the build's set, and would not have stood with any other image)
        kept_alone = json.loads((alone / C.kept_name(13, 1)).read_text())
        self.assertEqual({n: v for n, v in kept_alone.items() if n not in C.IMAGE_WORDS}, {n: v for n, v in built[1].items() if n not in C.IMAGE_WORDS})
        self.assertEqual((kept_alone["image_sha256"], hashlib.sha256((alone / C.KEPT_IMAGE).read_bytes()).hexdigest()), ("0276edae19fe4f4b490b3604577b677b60bcb0e34501569da0fe8ded0c2186d3",) * 2)
        again = C.read_run(alone / "run01", 13, 1, s1a_run.with_cor1(st.set_name(13, 1), kept_alone, known), known, declared(alone, kept_alone))
        self.assertEqual(json.loads((alone / "taken_again.json").read_text()), json.loads(json.dumps({k: v for k, v in again.items() if k != "_table"})))
        for run, d, far, bit, name, stopped in ((r, C.DIRS[13] / "run00", "0x0080010b", 0, "RAMB18_X0Y20", False), (again, alone / "run01", "0x008001f4", 29, "RAMB18_X1Y20", True)):
            self.assertEqual((run["judge"], run["writes"], run["lines"], run["lines_that_hold"], run["registers"]["STAT"], run["status_bits_other_than_bit_5"], run["bit_5"]["as_said"]),
                             ("FAIL", 1, 3, 0, "0x46107ffc", [], True), d)
            first = run["_table"][0]
            self.assertEqual((first["name"], first["address"], first["holds"], first["bit"][0], first["follows"]), (name, f"{far}/0/{bit}", 0, {"write": 0, "before": 0, "after": 0}, False), d)
            v, rec = json.loads((d / "verdict.json").read_text()), json.loads((d / "run.json").read_text())
            self.assertEqual((v["verdict"], v["problems"], rec["return_code"], rec["problems"], rec["board_crc32"] == rec["host_crc32"]), ("FAIL", said(far, bit), "0xb42", [], True), d)
            self.assertEqual((v["run"]["writes"], v["run"]["the_clock_stopped_for_a_write"], v["run"]["went_through"], len(v["writes"])), (6, stopped, False, 1), d)
            (w,) = v["writes"]
            self.assertEqual((w["address"], w["flip"], w["sent"], w["b_is_a"], w["stream_is_the_plan_s"], w["c_is_what_was_sent"], w["c_differs"], w["bit_at_the_place_before"], w["bit_at_the_place_after"]),
                             (far, {"word": 0, "bit": bit}, True, True, True, False, [{"frame": "the one written", "word": 0, "bit": bit}], 0, 0), d)
            self.assertEqual([(v["records"][i]["kind"], v["records"][i].get("op"), v["records"][i]["code"]) for i in w["records"]],
                             [("target", "reading A", "0x0"), ("target", "reading B", "0x0"), ("write", None, "0x0"), ("target", "reading C", "0x42")], d)

    def test_the_first_run_of_the_search_on_which_its_chain_halted(self) -> None:
        """BRAM.16 (2026-12-27; docs/bram_plan.md, section 56): the chain of the search taken again from the raw words of
        its one run. Its first write turned a cell of the memory on the low side over and sent the first of the
        thirty-two bits between two memories as one. The transfer ended in no error. The reading after it has the cell
        as it was and the bit as it was sent — and the same bit of the frame after as one, where the stream had it as
        zero. No entry names that place, so the prober stopped there, one write of 33 made, and the run's one line
        does not hold. The search has no product, and is asked nothing by the chains of BRAM.17 and BRAM.14: they go by
        the search made again, BRAM.18 (docs/bram_plan.md, sections 60 to 62; the test after this one), whatever
        this one says. The same is read from the words of the result with no judge between. Git is asked nothing here."""
        import bramp_chain as C
        import bramp_states as st
        import s1a_run
        free = lambda _: ""    # noqa: E731
        d = C.DIRS[st.SEARCH]
        known, built = s1a_run.known_for(st.set_name(st.SEARCH, 0)), C.built_sets(st.SEARCH)
        a = C.assess(st.SEARCH, d, built, known)
        (r,) = a["runs"]
        said = "the run did not complete: status 0xb42 (reading C was not what was sent)"
        self.assertEqual((a["state"], a["runs_planned"], r["decision"], a["why"]),
                         ("halted", 2, "halt", ["run00: the run script's verdict is FAIL: []", f"run00: the judge says FAIL: {[said]}"]))
        self.assertEqual(json.loads((d / "chain.json").read_text()), json.loads(json.dumps(C.brief(a))))
        self.assertFalse((d / C.PRODUCT[st.SEARCH]).exists())
        self.assertEqual(C.stands(st.SEARCH, d, a, known, free), "BRAM.16 is halted, not complete, when its stored runs are taken again: run00: the run script's verdict is FAIL: []")
        self.assertEqual((C.ORDER, C.up_to(st.SEARCH, C.DIRS, free)), ((16, 17, 14), ""))
        self.assertEqual((r["judge"], r["writes"], r["lines"], r["lines_that_hold"], r["registers"]["STAT"], r["status_bits_other_than_bit_5"], r["bit_5"]["as_said"]),
                         ("FAIL", 1, 1, 0, "0x46107ffc", [], True))
        found = r["search"]
        self.assertEqual((found["side"], found["writes_that_asked_a_bit"], found["kept_with"], found["place"], found["bits_of_the_gap_that_read_one"],
                          found["bits_of_the_gap_that_read_other_after_a_write"], found["said_beforehand"]["kept_with"], found["as_said"]), ("low", 1, [], None, [1], [0], [1], False))
        (row,) = r["_table"]
        self.assertEqual((row["bit_of_the_gap"], row["word"], row["bit"], row["the_cell"], row["kept"], row["the_bit"], row["the_frame_after_as_before"], row["whole"]),
                         (0, 4, 16, {"read_before": 0, "sent": 1, "read_after": 0}, False, {"read_before": 0, "sent": 1, "read_after": 1, "reads_as_sent": True}, False, False))
        v, rec = json.loads((d / "run00" / "verdict.json").read_text()), json.loads((d / "run00" / "run.json").read_text())
        self.assertEqual((v["verdict"], v["problems"], rec["return_code"], rec["problems"], rec["board_crc32"] == rec["host_crc32"]), ("FAIL", [said], "0xb42", [], True))
        self.assertEqual((v["run"]["writes"], v["run"]["side"], v["run"]["went_through"], v["run"]["cell"]["name"], v["run"]["cell"]["address"], len(v["writes"])),
                         (33, "low", False, "RAMB18_X2Y20", "0x00800274/0/3", 1))
        (w,) = v["writes"]
        cell, bit, after = ({"frame": "the one written", "word": 0, "bit": 3}, {"frame": "the one written", "word": 4, "bit": 16}, {"frame": "the one after it", "word": 4, "bit": 16})
        self.assertEqual((w["address"], w["flip"], w["b_is_a"], w["stream_is_the_plan_s"], w["sent_other_than_read"], w["names"], w["c_is_what_was_sent"], w["c_differs"], w["c_differs_in_bits_not_named"]),
                         ("0x00800274", {"word": 0, "bit": 3}, True, True, [bit], [cell, bit], False, [dict(cell, named=True), dict(after, named=False)], 1))
        self.assertEqual([(v["records"][i]["kind"], v["records"][i].get("op"), v["records"][i]["code"]) for i in w["records"]],
                         [("target", "reading A", "0x0"), ("target", "reading B", "0x0"), ("write", None, "0x0"), ("target", "reading C", "0x42")])
        # the same from the words of the result, with no judge between: a record is 480 words after a header whose length is its eighth word; a reading's
        # two frames come after 76 words and a pad frame, a stream's two frames after 76 words and 23 of its own; a frame is 101 words
        raw = (d / "run00" / "result.bin").read_bytes()
        words = struct.unpack("<%dI" % (len(raw) // 4), raw)
        record = lambda i: words[words[7] + 480 * i: words[7] + 480 * (i + 1)]    # noqa: E731
        self.assertEqual((words[2], words[3], words[4], words[5], len(words)), (0xb42, 53, 1, 27682, 27682))
        a_, b_, sent, c_ = (record(i)[at: at + 202] for i, at in zip(w["records"], (76 + 101, 76 + 101, 76 + 23, 76 + 101)))
        other = lambda x, y: [(i, f"{p ^ q:#x}") for i, (p, q) in enumerate(zip(x, y)) if p != q]    # noqa: E731
        self.assertEqual((other(a_, b_), other(sent, b_), other(c_, sent), other(c_, b_)),
                         ([], [(0, "0x8"), (4, "0x10000")], [(0, "0x8"), (101 + 4, "0x10000")], [(4, "0x10000"), (101 + 4, "0x10000")]))
        self.assertEqual([f"{x[k]:08x}" for x in (b_, sent, c_) for k in (0, 4, 101 + 4)],
                         ["852d63c7", "000271f8", "0002f29a", "852d63cf", "000371f8", "0002f29a", "852d63c7", "000371f8", "0003f29a"])

    def test_the_two_runs_of_the_search_made_again_as_they_were_taken(self) -> None:
        """BRAM.18 (docs/bram_plan.md, sections 57 to 64): the search made again. Its two runs were made on 2026-12-27
        as an experiment outside the plan, one for each side on the owner's word, before the programs that judge them
        here were built (evidence/bram_16r_17A6 on the branch exp/bram-gap), and were taken as they were stored. Taken
        again from their raw words the step is complete.

        On each side each of the thirty-two bits between two memories was sent other than it reads in a write that
        turned a cell over, the same place of the frame after named, and sent other than it then reads in the write
        after it, which turned no cell over; every write that turned the cell over went out with those bits of both
        frames as the read side stored them. The cell kept the write with one bit of the thirty-two — the one that
        reads one, sent as zero — and with no other: of the 66 writes of the two runs that turned a cell over, four
        were kept and 62 were not. That bit reads one whatever it is sent; each of the other thirty-one keeps what it
        is sent, and the same bit of the frame after reads as it does. After each of the 130 writes the design read
        what the frames say. The product is the one stored beside the runs: for each side the second of the
        thirty-two bits, which the lists of BRAM.17 and BRAM.14 then send other than it reads with every cell of a
        memory on that side of its own stretch. By it the chain of BRAM.17 is no longer held.

        The same is read from the words of each result by a reader that shares nothing with the judge
        (tests/bramr_second_reader.py), given where the cell and the bits lie as they are written out here. And the
        verdict the experiment's judge wrote as each run ended says what the step's judge says now of the same words
        but for names: the step, the run and its kind, the mark of an experiment, the name the answer stands under
        and the name in it; and one line of bit 5 that a chain asks for. A look at the step writes nothing. Git is
        asked nothing here."""
        import os, subprocess
        import bramp_chain as P
        import bramp_states as st
        import bramr_chain as C
        import bramr_states as R
        import s1a_run
        if str(ROOT / "tests") not in sys.path:
            sys.path.insert(0, str(ROOT / "tests"))
        import bramr_second_reader
        free = lambda _: ""    # noqa: E731
        known, built = s1a_run.known_for(R.set_name(0)), C.built_sets()
        a = C.assess(C.DIR, built, known)
        self.assertEqual((C.DIR.relative_to(ROOT).as_posix(), a["state"], a["runs_planned"], [r["decision"] for r in a["runs"]], a["set_aside"]),
                         ("evidence/bram_18_17A6", "complete", 2, ["go on", "complete"], []))
        self.assertEqual((C.taken_stands(C.DIR), C.stands(C.DIR, a, known, free)), ([], ""))
        product = json.loads((C.DIR / C.PRODUCT).read_text())
        self.assertEqual(product, json.loads(json.dumps(C.product(a, known))))
        self.assertEqual(json.loads((C.DIR / "chain.json").read_text()), json.loads(json.dumps(C.brief(a))))
        self.assertEqual((product["schema"], st.places_from(product), st.stored_places()), ("bram_18_places", {"low": 1, "high": 1}, {"low": 1, "high": 1}))
        self.assertEqual([P.up_to(step, P.DIRS, free) for step in P.ORDER], ["", "", ""])         # BRAM.17 is complete since 2026-12-28: its test below
        self.assertEqual([(r["judge"], r["made_as"], r["set"], r["writes"], r["lines"], r["lines_that_hold"], r["registers"]["STAT"], r["status_bits_other_than_bit_5"], r["bit_5"], r["written"])
                          for r in a["runs"]],
                         [("PASS", f"bram_16_{k}", f"bram_18_{k}", 65, 65, 65, "0x46107ffc", [], {"as_said": True, "shown_after": 324, "nothing_said_of": 0},
                           [{"address": "0x00800274", "address_after": "0x00800275"}]) for k in (0, 1)])
        others = [k for k in range(32) if k != 1]
        self.assertEqual({side: (s["place"], s["kept_with"], s["bits_of_the_gap"], s["bits_of_the_gap_that_read_one"], s["as_said"], s["every_write_that_turned_the_cell_over_counted"],
                                 s["the_cell_stands_turned_over_at_the_end"], s["bits_that_keep_what_they_are_sent"], s["bits_that_show_in_the_frame_after"])
                          for side, s in a["closing"]["sides"].items()}, {side: (1, [1], 32, [1], True, True, False, others, others) for side in ("low", "high")})
        self.assertEqual((len(product["entries"]), sum(1 for row in product["entries"] if row["the_design_agrees"])), (130, 130))
        kept = not_kept = 0
        for r in a["runs"]:
            rows = r["_table"]
            self.assertEqual(([row["what"] for row in rows], [row["bit_of_the_gap"] for row in rows[::2]], {(row["word"], row["bit"]) for row in rows if row["bit_of_the_gap"] == 1}),
                             (["asked", "sent back"] * 32 + ["last"], list(range(32)) + [1], {(4, 17)}), r["dir"])
            turned = [row for row in rows if row["the_cell"]["sent"] != row["the_cell"]["read_before"]]
            self.assertEqual(([row["write"] for row in turned], {(row["counted"], row["the_gap_as_stored_before"]) for row in turned}), (list(range(0, 65, 2)), {(True, True)}), r["dir"])
            self.assertEqual([(row["write"], row["what"], row["bit_of_the_gap"], row["the_gap"], row["the_cell"]) for row in turned if row["kept"]],
                             [(2, "asked", 1, {"read_before": ["0x00000002"] * 2, "sent": ["0x00000000", "0x00000002"], "read_after": ["0x00000002"] * 2}, {"read_before": 0, "sent": 1, "read_after": 1}),
                              (64, "last", 1, {"read_before": ["0x00000002"] * 2, "sent": ["0x00000000", "0x00000002"], "read_after": ["0x00000002"] * 2}, {"read_before": 1, "sent": 0, "read_after": 0})], r["dir"])
            # the writes that were not kept: the first, of a cell that reads zero; and, the cell standing at one since write 2, the thirty of the other bits
            self.assertEqual([(row["write"], row["the_cell"]["read_before"], row["the_cell"]["sent"], row["the_cell"]["read_after"]) for row in turned if not row["kept"]],
                             [(0, 0, 1, 0)] + [(w, 1, 0, 1) for w in range(4, 64, 2)], r["dir"])
            kept, not_kept = kept + sum(1 for row in turned if row["kept"]), not_kept + sum(1 for row in turned if not row["kept"])
        self.assertEqual((kept, not_kept), (4, 62))

        def unlike(x, y, at: str = "") -> list[str]:
            if isinstance(x, dict) and isinstance(y, dict):
                return [p for k in sorted(set(x) | set(y)) for p in (unlike(x[k], y[k], f"{at}/{k}") if k in x and k in y else [f"{at}/{k}"])]
            return [] if x == y else [at]
        # where the cell and the bits lie, written out and not taken from a program: the frame 0x00800274; on the low side the cell at word 0 bit 3 (RAMB18_X2Y20, word 934, bit 0),
        # on the high side at word 6 bit 31 (RAMB18_X2Y21, word 935, bit 10); between the cells of the two memories bits 16 to 31 of word 4 and then bits 0 to 15 of word 5, which
        # read 2 — the second of them one, the others zero — in that frame and in the frame after as the read side stored them
        gap = [(4, b) for b in range(16, 32)] + [(5, b) for b in range(16)]
        both = ("kept_with", "the_last_write_kept", "the_cell_stands_turned_over_at_the_end", "bits_whose_write_is_not_counted", "bits_that_keep_what_they_are_sent",
                "bits_that_show_in_the_frame_after", "bits_not_back", "every_bit_asked_and_counted")
        for k, (cell, name, sha) in enumerate((((0, 3), "RAMB18_X2Y20", "abd91d3a3f790293a48f4abcf853df83dc598684e8552215474f89725d40986e"),
                                               ((6, 31), "RAMB18_X2Y21", "2415924fcc6eff6a4e432db82b31c92f2bd89b31b2495ffb301d5f04378ca11e"))):
            d = C.DIR / f"run{k:02d}"
            raw = (d / "result.bin").read_bytes()
            words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
            self.assertEqual((hashlib.sha256(raw).hexdigest(), words[2], words[3], words[4], words[5], len(words)), (sha, 1, 466, 0, 227922, 227922), d)
            v, theirs, rec = (json.loads((d / f).read_text()) for f in ("verdict.json", C.THEIR_VERDICT, "run.json"))
            s = bramr_second_reader.read(words, cell, gap, [2, 2])
            self.assertEqual((s["place"], s["kept"], len(s["not_kept"]), s["kept_with"], s["the_last_write_kept"], s["bits_asked"], s["bits_sent_back"], s["bits_whose_write_is_not_counted"],
                              s["bits_not_back"], s["every_bit_asked_and_counted"], s["bits_that_keep_what_they_are_sent"], s["bits_that_show_in_the_frame_after"]),
                             (1, [2, 64], 31, [1], True, list(range(32)), list(range(32)), [], [], True, others, others), d)
            self.assertEqual({(w["address"], w["code"], w["code_of_reading_c"], w["reading_b_is_reading_a"], w["sent_other_elsewhere"] == []) for w in s["writes"]}, {(0x00800274, 0, 0, True, True)}, d)
            e = v["search"]
            self.assertEqual({word: s[word] for word in both}, {word: e[word] for word in both}, d)
            self.assertEqual((s["place"], len(s["bits_asked"]), len(s["bits_sent_back"])), (e["as_a_side_of_the_search_s_product"]["place"], e["bits_asked"], e["bits_sent_back"]), d)
            self.assertEqual([(w["write"], w["record"], w.get("kept")) for w in s["writes"]], [(row["write"], row["records"][2], row.get("kept")) for row in v["table"]], d)
            # and what is written out above is where the step's own lists have them
            self.assertEqual(({(w["flip"]["word"], w["flip"]["bit"]) for w in v["writes"] if w["flip"]}, [w["entry"] for w in v["writes"] if not w["flip"]],
                              {(row["bit_of_the_gap"], row["word"], row["bit"]) for row in v["table"]}), ({cell}, list(range(1, 64, 2)), {(i, *place) for i, place in enumerate(gap)}), d)
            self.assertIn(f"one cell of {name} and the 32 bits between the cells of two memories in 0x00800274", built[k]["stage"])
            # section 60.3: the stored run is a run of exactly the step's lists — the three kept beside it are the lists of the step's set, byte for byte, and the block of parameters
            # its result gives back is the set's, with the word for COR1 a run is given; and the header kept beside it is the result's own
            exp = s1a_run.with_cor1(R.set_name(k), built[k], known)
            self.assertEqual(((d / "list.bin").read_bytes(), (d / "acc.bin").read_bytes(), (d / "wblk.bin").read_bytes()), (s1a_run.list_bytes(exp), s1a_run.acc_bytes(exp), s1a_run.wblk_bytes(exp)), d)
            self.assertEqual((words[32:64], raw[:256]), ([int(w, 16) for w in exp["params"]], (d / "header.bin").read_bytes()), d)
            self.assertEqual((len(exp["list"]), len(exp["acc"]) // 2, len(exp["wblk"]), exp["cor1"]["word"]), (43, 2151, 405, "00000000"), d)
            # the verdict of the experiment's judge, written as the run ended, against what the step's judge says of the same words
            self.assertEqual((v["verdict"], v["problems"], theirs["verdict"], theirs["problems"], rec["verdict"], rec["judge"], rec["stage"], rec["result_layout"]),
                             ("PASS", [], "PASS", [], "PASS", "PASS", f"bram_16_{k}", f"bram_16_{k}"), d)
            self.assertEqual(unlike(v, theirs), ["/bit_5/as_the_frames_read_say", "/experiment", "/run/experiment", "/run/kind", "/run/run", "/run/step", "/search"], d)
            self.assertEqual(unlike(v["search"], theirs["experiment"]), ["/name"], d)
            self.assertEqual(((v["run"]["step"], v["run"]["run"], v["search"]["name"], v["bit_5"]["as_the_frames_read_say"]), (theirs["run"]["step"], theirs["run"]["experiment"], theirs["experiment"]["name"])),
                             (("BRAM.18", k, "BRAM.18", True), ("BRAM.16r", True, "BRAM.16r")), d)
            self.assertEqual(v["run"]["kind"], theirs["run"]["kind"].replace("BRAM.16r, an experiment: the search made again for the", "BRAM.18, the search made again, the"), d)
        # a look at the step: it says where the step stands and leaves every file as it is
        held = lambda: {str(q): (q.read_bytes() if q.is_file() else None) for q in sorted(C.DIR.rglob("*"))}    # noqa: E731
        was = held()
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramr_chain.py")], capture_output=True, text=True, env=dict(os.environ, SELFMAP_NO_BOARD="1"))
        self.assertEqual(((r.stdout.strip().splitlines() or [""])[-1], r.returncode), ("2 run(s) stored of 2; the step: complete", 0), r.stderr[-300:])
        self.assertEqual((held() == was, len(was)), (True, 26))    # six files and the two runs' directories, each with nine files

    def test_the_files_of_the_search_made_again_are_those_of_the_commits_they_were_taken_from(self) -> None:
        """BRAM.18: asked of git, where this is a checkout that has the two commits of the branch exp/bram-gap that
        stored the runs as they came. Every file of the two runs and the image is, byte for byte, the file of that
        commit that taken.json names; and a taking made now, into an empty directory, writes what is stored. Where
        there is no such checkout — an archive, a copy made for a mutant, a clone without that branch — there is
        nothing to ask, and the test says so."""
        import subprocess
        import bramr_chain as C
        import scratch_dirs
        has = lambda commit: subprocess.run(["git", "cat-file", "-e", commit + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0    # noqa: E731
        if not all(has(t["commit"]) for t in C.TAKEN):
            self.skipTest("not a git checkout that has the commits of exp/bram-gap: nothing to ask")
        said = json.loads((C.DIR / C.TAKEN_FILE).read_text())
        asked = 0
        for r in said["runs"]:
            for name, entry in r["files"].items():
                asked += 1
                self.assertEqual(C.git_show(r["commit"], entry["from"]), (C.DIR / r["dir"] / name).read_bytes(), (r["dir"], name))
        self.assertEqual(C.git_show(said["image"]["commit"], said["image"]["from"]), (C.DIR / said["image"]["file"]).read_bytes())
        self.assertEqual(asked, 16)
        again = Path(scratch_dirs.mkdtemp(prefix="smbramrtaken_")) / "taken"
        self.assertEqual(C.take(again, C.built_sets()), "")
        self.assertEqual({q.relative_to(again).as_posix(): q.read_bytes() for q in sorted(again.rglob("*")) if q.is_file()},
                         {q.relative_to(C.DIR).as_posix(): q.read_bytes() for q in sorted(C.DIR.rglob("*")) if q.is_file() and q.name not in (C.OUR_VERDICT, C.PRODUCT, "chain.json")})

    def test_run_0_of_the_cells_there_and_back_each_write_with_the_place_of_its_memory(self) -> None:
        """BRAM.17, run 0 (2026-12-28; docs/bram_plan.md, section 69): the chain taken again from the raw words of its
        runs, and its first asked. Three cells of three memories, each on the low side of its own stretch, each turned
        over by a write and turned back by another, the clock of the memories going. Each of the six writes was sent
        with the place of its memory — bit 17 of word 4 of its frame, the bit the search made again (BRAM.18) found
        for that side in one other frame — as zero, where it reads one. Every transfer ended in no error; the reading
        after each write has the cell as it was sent, and that one bit as it read before: one again. In the second of
        the run's three states the 384 frames it reads are those the read side stored but for the one cell then
        turned over; in the third they are those, whole.

        After each write the design read the cell's word through port A, the cell through port B where port B shows
        it, and its count of the words unlike the content, as was said beforehand: the words of the log are held here
        to the prediction stored and in git before the run (evidence/bramp_prediction), with only where an access
        lies in the log written out between them. Bit 5 shows after the 405 records it was said to show after, and
        after no other.

        The first of the three cells is the cell of run 0 of BRAM.13 (the test of the write side above), which on
        2026-12-26, sent with every other bit of its frame as it read, did not keep its write.

        The same is read from the words of the result with no judge between. Git is asked nothing here. (What the
        chain says of its three runs together, and its product: the test of the chain, below.)"""
        self.three_cells_there_and_back(
            0, [("0x0080010b", 0, 0, "RAMB18_X0Y20", 20, 88, 0, False, 0, True), ("0x0080025e", 0, 27, "RAMB18_X2Y20", 100, 758, 9, False, 1, True),
                ("0x00c001b2", 2, 2, "RAMB18_X1Y0", 40, 404, 16, True, 0, False)],
            "c72581864293cf2e8ca78e650f7e0ad5856f3dfc964a10f9f7fe58a4efa6f802", (1, 429, 0, 206646, 726, 206646), (85, 155, 185, 215, 245, 275), 323, 75, None)

    def test_run_1_of_the_cells_there_and_back_the_clock_of_the_memories_stopped_for_each_write(self) -> None:
        """BRAM.17, run 1 (2026-12-28; docs/bram_plan.md, section 70): what run 0 asks, of three other cells of three
        other memories, with the clock of the memories stopped while each write is made and started again before the
        design reads. One cell holds one in the content and is turned to zero and back; one is a parity bit, which
        port B does not show. All six writes kept, each with bit 17 of word 4 of its frame sent as zero; the reading
        after each has that bit as one again and the cell as sent; the design read each cell so, as was said
        beforehand, through both ports. The judge counts six writes with the clock stopped. Everything the test of
        run 0 holds its run to is held here, with this run's cells, its checksum and where its accesses lie in the
        log written out."""
        self.three_cells_there_and_back(
            1, [("0x008001f4", 0, 29, "RAMB18_X1Y20", 60, 931, 9, False, 0, True), ("0x00c00148", 0, 4, "RAMB18_X0Y0", 0, 577, 0, False, 1, True),
                ("0x00c0021c", 2, 7, "RAMB18_X2Y0", 80, 231, 16, True, 0, False)],
            "43b6010589e9fe5dc7311f4562f0162e63f9728fd1662befa126527148692aae", (1, 429, 0, 206682, 762, 206682), (88, 161, 194, 227, 260, 293), 341, 81, 6)

    def three_cells_there_and_back(self, k: int, cells: list, sha256: str, header: tuple, at_log: tuple, accesses: int, readings_held: int, clock_stopped) -> None:
        """What is held of run 0 and of run 1 of BRAM.17: `cells` are the run's three, written out by the test that
        calls this and not taken from a program."""
        import bramp_chain as C
        import bramp_states as st
        import s1a_run
        step = st.THERE_AND_BACK
        d = C.DIRS[step]
        known, built = s1a_run.known_for(st.set_name(step, 0)), C.built_sets(step)
        a = C.assess(step, d, built, known)
        r = a["runs"][k]
        self.assertEqual((step, d.relative_to(ROOT).as_posix(), r["dir"], r["decision"]), (17, "evidence/bram_17_17A6", f"run{k:02d}", "go on"))
        self.assertEqual((r["judge"], r["set"], r["writes"], r["lines"], r["lines_that_hold"], r["registers"]["STAT"], r["status_bits_other_than_bit_5"], r["the_second_frame_of_a_stream"], r["die"]),
                         ("PASS", f"bram_17_{k}", 6, 3, 3, "0x46107ffc", [], None, "0x160b5c163258854"))
        self.assertEqual(r["bit_5"], {"as_said": True, "shown_after": 405, "said_after": 405, "nothing_said_of": 0, "shown_where_nothing_was_said": 0, "shown_where_it_was_said_not_to": [],
                                      "not_shown_where_it_was_said": [], "still_set_after_clearing": []})
        # the three cells, written out and not taken from a program: the frame, the word and the bit of each; the memory, its half, its word and the bit of the word, whether that is
        # a parity bit; what the content has there; whether port B shows it. And the place of each one's memory: bit 17 of word 4 of the frame written
        place = {"frame": "the one written", "word": 4, "bit": 17}
        self.assertEqual([(row["address"], row["name"], row["half"], row["index"], row["bit_of_word"], row["parity"], row["holds"], row["port_b_shows_it"], row["inverted"], row["writes"], row["follows"])
                          for row in r["_table"]],
                         [(f"{far}/{word}/{bit}", name, half, index, bit_of_word, parity, holds, port_b, False, [2 * n, 2 * n + 1], True)
                          for n, (far, word, bit, name, half, index, bit_of_word, parity, holds, port_b) in enumerate(cells)])
        for row, (*_, holds, port_b) in zip(r["_table"], cells):
            self.assertEqual(row["bit"], [{"write": row["writes"][0], "before": holds, "after": 1 - holds}, {"write": row["writes"][1], "before": 1 - holds, "after": holds}], row["name"])
            read = [{"readings": 1, "value": x} for x in (holds, 1 - holds, holds)]              # before the writes, after the first, after the second
            self.assertEqual(row["the_design_read"], {"A": read, "B": read if port_b else [{"readings": 0, "value": None}] * 3}, row["name"])
        v, rec = json.loads((d / f"run{k:02d}" / "verdict.json").read_text()), json.loads((d / f"run{k:02d}" / "run.json").read_text())
        self.assertEqual((v["verdict"], v["problems"], rec["verdict"], rec["judge"], rec["stage"], rec["return_code"], rec["problems"], rec.get("stop"), rec["board_crc32"] == rec["host_crc32"]),
                         ("PASS", [], "PASS", "PASS", f"bram_17_{k}", "0x0", [], None, True))
        run = v["run"]
        self.assertEqual((run["step"], run["run"], run["content"], run["states"], run["writes"], run["lines"], run["lines_that_hold"], run["cells"], run["cells_that_follow"], run["memories"],
                          run["the_clock_stopped_for_a_write"], run["went_through"], run["bit_5_as_said"], run["the_search_found"], run["as_built_for"], len(v["writes"])),
                         ("BRAM.17", k, "w0", ["before", "one cell turned over", "after"], 6, 3, 3, 3, 3, [c[3] for c in cells], clock_stopped is not None, True, True, {"low": 1, "high": 1},
                          f"run {k} of BRAM.13 (host/bramw_states.py)", 6))
        self.assertIn("sent other than it reads", run["each_write_with"])
        self.assertEqual((v["frames"]["states_read"], v["frames"]["frames_a_state"], v["frames"]["turned_over"], v["frames"]["other_than_they_must_be"], v["frames"]["bits_other"],
                          v["frames"]["held_to"]["content"], v["pl"]["says"], v["pl"]["readings_held"], v["pl"]["readings_unlike"], v["pl"]["counter_stood"],
                          v["pl"].get("writes_with_the_clock_stopped")),
                         (3, 384, [{"state": 1, "frame": cells[0][0], "word": cells[0][1], "bit": cells[0][2], "reads_turned_over": True}], [], 0, "w0", "nothing wrong", readings_held, 0, 0,
                          clock_stopped))
        for e, w in enumerate(v["writes"]):
            far, word, bit, *_, holds, _ = cells[e // 2]
            was = holds ^ e % 2                                                                   # what the cell's bit reads before the write: the content's, or that turned over
            self.assertEqual((w["entry"], w["address"], w["flip"], w["sent"], w["b_is_a"], w["stream_is_the_plan_s"], w["sent_other_than_read"], w["names"], w["c_is_what_was_sent"],
                              w["c_is_what_was_sent_but_for_bits_named"], w["c_differs"], w["c_differs_in_bits_not_named"], w["stat_after"], w["whole"], w["cell"], w["turns_it"],
                              w["bit_at_the_place_before"], w["bit_at_the_place_after"]),
                             (e, far, {"word": word, "bit": bit}, True, True, True, [place], [place], False, True, [dict(place, named=True)], 0, "0x46107ffc", True, e // 2, ("over", "back")[e % 2],
                              was, 1 - was), e)
            self.assertEqual([(v["records"][i]["kind"], v["records"][i].get("op"), v["records"][i]["code"]) for i in w["records"]],
                             [("target", "reading A", "0x0"), ("target", "reading B", "0x0"), ("write", None, "0x0"), ("target", "reading C", "0x0"), ("target", "STAT", "0x0")], e)
        # the same from the words of the result, with no judge between (the layout as in the test of the search's first run): of each write, the stream is other than the reading
        # before it in two bits, the cell's and bit 17 of word 4; the reading after it is other than the stream in that bit of word 4 alone — it reads one again — and so other than
        # the reading before it in the cell's bit alone. The frame after, in the same stream and the same readings, is in none of the three: it was sent as read and reads as before
        raw = (d / f"run{k:02d}" / "result.bin").read_bytes()
        words = struct.unpack("<%dI" % (len(raw) // 4), raw)
        self.assertEqual((hashlib.sha256(raw).hexdigest(), words[2], words[3], words[4], words[5], words[7], len(words)), (sha256, *header))
        record = lambda i: words[words[7] + 480 * i: words[7] + 480 * (i + 1)]    # noqa: E731
        other = lambda x, y: [(i, f"{p ^ q:#x}") for i, (p, q) in enumerate(zip(x, y)) if p != q]    # noqa: E731
        at_records = (137, 271, 276, 281, 286, 291)
        self.assertEqual([i for i in range(words[3]) if record(i)[1] == 4], list(at_records), "the records of the kind a write has")
        for e, i in enumerate(at_records):
            far, word, bit, *_ = cells[e // 2]
            a_, b_, sent, c_ = (record(j)[at: at + 202] for j, at in zip((i - 2, i - 1, i, i + 1), (76 + 101, 76 + 101, 76 + 23, 76 + 101)))
            self.assertEqual(({record(j)[0] for j in range(i - 2, i + 2)}, [record(j)[15] for j in (i - 2, i - 1, i, i + 1)], [record(j)[2] for j in range(i - 2, i + 2)]),
                             ({int(far, 16)}, [0x400, 0x401, e, 0x402], [0] * 4), e)
            self.assertEqual((other(a_, b_), other(sent, b_), other(c_, sent), other(c_, b_)),
                             ([], sorted([(word, f"{1 << bit:#x}"), (4, "0x20000")]), [(4, "0x20000")], [(word, f"{1 << bit:#x}")]), e)
            self.assertEqual([x[4] >> 17 & 1 for x in (b_, sent, c_)], [1, 0, 1], e)
        # what the design read after each write, from the log of the result, held to what was said beforehand, with only where the accesses lie in the log written out between
        # them: after a write, the address of the cell's word given for port A (the half and the word), the word and its parity bits read; the same given for port B, a word of
        # it and its parity bit read; and, two accesses on, the count of the words unlike the content
        said = next(x for x in json.loads((ROOT / "evidence" / "bramp_prediction" / "prediction.json").read_text())["runs"] if x["set"] == f"bram_17_{k}")
        log = lambda at: (words[80 + 2 * at], words[81 + 2 * at])    # noqa: E731
        self.assertEqual((said["kind"], said["records"], said["content"], said["states"], len(said["writes"]), (words[7] - 80) // 2), (run["kind"], 429, "w0", run["states"], 6, accesses))
        for e, (w, at) in enumerate(zip(said["writes"], at_log)):
            far, word, bit, name, half, index, bit_of_word, parity, holds, port_b = cells[e // 2]
            self.assertEqual((w["write"], w["frame"], w["turns_over"], w["cell"], w["turns_it"], w["the_place_of_its_memory"]),
                             (e, far, {"word": word, "bit": bit, "in_the_second_frame_of_its_stream": False},
                              {"name": name, "index": index, "bit_of_word": bit_of_word, "parity": parity, "holds": holds, "port_b_shows_it": port_b}, ("over", "back")[e % 2],
                              {"side": "low", "bit_of_the_gap": 1, "word": 4, "bit": 17, "in_the_second_frame_of_its_stream": False, "sent": "other than it reads"}), e)
            self.assertEqual(([f"{log(k)[0]:#x}" for k in range(at - 1, at + 7)], f"{log(at - 1)[1]:#x}", log(at + 2)[1] >> 31, log(at + 2)[1] >> 16 & 0x7FFF),
                             (["0x4000000d", "0x40000010", "0x40000014", "0x4000000d", "0x40000010", "0x40000014", "0x40000005", "0x4000001c"], f"{half << 16 | index:#x}", 1, half), e)
            then = w["then"]
            self.assertEqual([f"{log(k)[1]:#x}" for k in (at, at + 1, at + 3, at + 4)] + [log(at + 6)[1]], then["port_a"] + then["port_b"] + [then["words_unlike_the_content"]], e)
            now = holds ^ 1 ^ e % 2                                                               # the cell after the write
            self.assertEqual((then["words_unlike_the_content"], int(then["port_a"][parity], 16) >> (bit_of_word - 16 * parity) & 1, int(then["port_b"][0], 16) if port_b else now),
                             (1 - e % 2, now, now), e)
        b5 = v["bit_5"]
        self.assertEqual((said["bit_5"]["shows_after_records"], said["bit_5"]["nothing_said_of_records"], said["bit_5"]["records_said_of"], len(b5["shown_after_records"])),
                         (b5["shown_after_records"], [], 405, 405))
        self.assertEqual((b5["cleared_after_records"] == b5["shown_after_records"], b5["still_set_after_clearing"], b5["shown_where_nothing_was_said"], b5["shown_where_it_was_said_not_to"],
                          b5["not_shown_where_it_was_said"], b5["by_the_frames_read"]), (True, [], [], [], [], {"records": 405, "not_as_they_say": [], "nothing_said_of": []}))

    def a_result_of_run_2_of_the_cells_there_and_back(self, home: Path, sha256: str) -> tuple:
        """What is held of a result of run 2 of BRAM.17 and of the judge's word on it, both in the directory `home`:
        the one cell, its four writes, what the frames read and what the design read. Gives the words of the result."""
        v = json.loads((home / "verdict.json").read_text())
        self.assertEqual((v["verdict"], v["problems"], v["expected_return_code"], v["expected_console"][1]),
                         ("PASS", [], "0x0", "SM10 end status=00000001 records=000000f7 anomalies=00000000 words=0001d206"))
        run = v["run"]
        self.assertEqual((run["step"], run["run"], run["content"], run["states"], run["writes"], run["lines"], run["lines_that_hold"], run["cells"], run["cells_that_follow"], run["memories"],
                          run["the_clock_stopped_for_a_write"], run["went_through"], run["bit_5_as_said"], run["the_search_found"], run["as_built_for"], run["the_second_frame_of_a_stream"],
                          len(v["writes"])),
                         ("BRAM.17", 2, "w0", ["before", "the question", "again", "the check", "back"], 4, 1, 1, 1, 1, ["RAMB18_X1Y30"], False, True, True, {"low": 1, "high": 1},
                          "run 2 of BRAM.13 (host/bramw_states.py)", "not written", 4))
        # the one cell, written out: frame 0x008001f2, word 51, bit 10 — bit 8 of word 916 of RAMB18_X1Y30, half 70; the content has zero there; port B shows it. Its memory is
        # the low one of the stretch that begins at word 51, so the place of its memory is bit 17 of word 55 of the same frame
        (row,) = v["table"]
        self.assertEqual((row["address"], row["name"], row["half"], row["index"], row["bit_of_word"], row["parity"], row["holds"], row["port_b_shows_it"], row["inverted"], row["writes"],
                          row["follows"], row["the_second_frame_of_a_stream"]),
                         ("0x008001f2/51/10", "RAMB18_X1Y30", 70, 916, 8, False, 0, True, False, [0, 1, 2, 3], True, "not written"))
        self.assertEqual(row["bit"], [{"write": 0, "before": 0, "after": 0}, {"write": 1, "before": 0, "after": 0}, {"write": 2, "before": 0, "after": 1}, {"write": 3, "before": 1, "after": 0}])
        read = [{"readings": 1, "value": x} for x in (0, 0, 0, 1, 0)]                             # before the writes, and after each of the four
        self.assertEqual(row["the_design_read"], {"A": read, "B": read})
        self.assertEqual((v["frames"]["states_read"], v["frames"]["frames_a_state"], v["frames"]["turned_over"], v["frames"]["other_than_they_must_be"], v["frames"]["bits_other"],
                          v["frames"]["held_to"]["content"], v["pl"]["says"], v["pl"]["readings_held"], v["pl"]["readings_unlike"], v["pl"]["counter_stood"], v["pl"]["the_second_frame"]),
                         (5, 128, [{"state": 3, "frame": "0x008001f2", "word": 51, "bit": 10, "reads_turned_over": True}], [], 0, "w0", "nothing wrong", 79, 0, 0,
                          {"readings_that_tell": 11, "readings_unlike_what_they_are_if_it_is_not_written": 0, "readings_unlike_what_they_are_if_it_is_written": 11}))
        for e, w in enumerate(v["writes"]):
            second = e < 2                                                                         # writes 0 and 1: the cell and the place lie in the second frame of the stream
            frame = "the one after it" if second else "the one written"
            cell, place = {"frame": frame, "word": 51, "bit": 10}, {"frame": frame, "word": 55, "bit": 17}
            self.assertEqual((w["entry"], w["address"], w["flip"], w["sent"], w["b_is_a"], w["stream_is_the_plan_s"], w["sent_other_than_read"], w["names"], w["c_is_what_was_sent"],
                              w["c_is_what_was_sent_but_for_bits_named"], w["c_differs"], w["c_differs_in_bits_not_named"], w["stat_after"], w["whole"], w["cell"], w["turns_it"],
                              w["bit_at_the_place_before"], w["bit_at_the_place_after"]),
                             (e, ("0x008001f1", "0x008001f2")[e // 2], {"word": 51 + 101 * second, "bit": 10}, True, True, True, [place], [cell, place] if second else [place], False, True,
                              [dict(cell, named=True), dict(place, named=True)] if second else [dict(place, named=True)], 0, "0x46107ffc", True, 0, ("over", "back")[e % 2],
                              (0, 0, 0, 1)[e], (0, 0, 1, 0)[e]), e)
            self.assertEqual([(v["records"][i]["kind"], v["records"][i].get("op"), v["records"][i]["code"]) for i in w["records"]],
                             [("target", "reading A", "0x0"), ("target", "reading B", "0x0"), ("write", None, "0x0"), ("target", "reading C", "0x0"), ("target", "STAT", "0x0")], e)
        # the same from the words of the result, with no judge between. A stream and a reading have two frames: the one at the address and the one after it. Writes 0 and 1 are
        # at 0x008001f1, and the cell's frame is the second of their stream: the stream is other than the reading before it in the cell's bit and in bit 17 of word 55 of that
        # second frame, the first frame sent as read — and the reading after is the reading before, in every bit of both frames: the second frame was not written. Writes 2 and
        # 3 are at the cell's own frame: the reading after is other than the stream in bit 17 of word 55 alone, and so other than the reading before in the cell's bit alone
        raw = (home / "result.bin").read_bytes()
        words = struct.unpack("<%dI" % (len(raw) // 4), raw)
        self.assertEqual((hashlib.sha256(raw).hexdigest(), words[2], words[3], words[4], words[5], words[7], len(words)), (sha256, 1, 247, 0, 119302, 742, 119302))
        record = lambda i: words[words[7] + 480 * i: words[7] + 480 * (i + 1)]    # noqa: E731
        other = lambda x, y: [(i, f"{p ^ q:#x}") for i, (p, q) in enumerate(zip(x, y)) if p != q]    # noqa: E731
        at_records = (51, 99, 147, 195)
        self.assertEqual([i for i in range(words[3]) if record(i)[1] == 4], list(at_records), "the records of the kind a write has")
        for e, i in enumerate(at_records):
            second = e < 2
            a_, b_, sent, c_ = (record(j)[at: at + 202] for j, at in zip((i - 2, i - 1, i, i + 1), (76 + 101, 76 + 101, 76 + 23, 76 + 101)))
            self.assertEqual(({record(j)[0] for j in range(i - 2, i + 2)}, [record(j)[15] for j in (i - 2, i - 1, i, i + 1)], [record(j)[2] for j in range(i - 2, i + 2)]),
                             ({(0x008001f1, 0x008001f2)[e // 2]}, [0x400, 0x401, e, 0x402], [0] * 4), e)
            cell, place = (51 + 101 * second, "0x400"), (55 + 101 * second, "0x20000")
            self.assertEqual((other(a_, b_), other(sent, b_), other(c_, sent), other(c_, b_)),
                             ([], [cell, place], [cell, place] if second else [place], [] if second else [cell]), e)
            self.assertEqual([x[place[0]] >> 17 & 1 for x in (b_, sent, c_)], [1, 0, 1], e)
            self.assertEqual([x[cell[0]] >> 10 & 1 for x in (b_, sent, c_)], [[0, 1, 0], [0, 1, 0], [0, 1, 1], [1, 0, 0]][e], e)
        # what the design read after each write, from the log of the result, held to what was said beforehand — "not written" of the second frame, and what the design reads
        # then; what it reads if that frame is written is stored beside it, and after write 0 it is other than what the design read
        said = next(x for x in json.loads((ROOT / "evidence" / "bramp_prediction" / "prediction.json").read_text())["runs"] if x["set"] == "bram_17_2")
        log = lambda at: (words[80 + 2 * at], words[81 + 2 * at])    # noqa: E731
        self.assertEqual((said["kind"], said["records"], said["content"], said["states"], len(said["writes"]), (words[7] - 80) // 2, said["the_second_frame_of_a_stream"]["said"]),
                         (run["kind"], 247, "w0", run["states"], 4, 331, "not written"))
        if_written = said["the_second_frame_of_a_stream"]["if_it_is_written"]["writes"]
        for e, (w, at) in enumerate(zip(said["writes"], (73, 143, 213, 283))):
            second = e < 2
            self.assertEqual((w["write"], w["frame"], w["turns_over"], w["cell"], w["turns_it"], w["the_place_of_its_memory"]),
                             (e, ("0x008001f1", "0x008001f2")[e // 2], {"word": 51, "bit": 10, "in_the_second_frame_of_its_stream": second},
                              {"name": "RAMB18_X1Y30", "index": 916, "bit_of_word": 8, "parity": False, "holds": 0, "port_b_shows_it": True}, ("over", "back")[e % 2],
                              {"side": "low", "bit_of_the_gap": 1, "word": 55, "bit": 17, "in_the_second_frame_of_its_stream": second, "sent": "other than it reads"}), e)
            self.assertEqual(([f"{log(k)[0]:#x}" for k in range(at - 1, at + 7)], f"{log(at - 1)[1]:#x}", log(at + 2)[1] >> 31, log(at + 2)[1] >> 16 & 0x7FFF),
                             (["0x4000000d", "0x40000010", "0x40000014", "0x4000000d", "0x40000010", "0x40000014", "0x40000005", "0x4000001c"], f"{70 << 16 | 916:#x}", 1, 70), e)
            then = w["then"]
            came = [f"{log(k)[1]:#x}" for k in (at, at + 1, at + 3, at + 4)] + [log(at + 6)[1]]
            self.assertEqual(came, then["port_a"] + then["port_b"] + [then["words_unlike_the_content"]], e)
            now = (0, 0, 1, 0)[e]                                                                 # the cell after the write: only the third write turned it over
            self.assertEqual((then["words_unlike_the_content"], int(then["port_a"][0], 16) >> 8 & 1, int(then["port_b"][0], 16) & 1), (now, now, now), e)
            other_case = if_written[e]["then"]
            self.assertEqual(came != other_case["port_a"] + other_case["port_b"] + [other_case["words_unlike_the_content"]], e == 0, e)
        b5 = v["bit_5"]
        self.assertEqual((said["bit_5"]["shows_after_records"], said["bit_5"]["nothing_said_of_records"], said["bit_5"]["records_said_of"], len(b5["shown_after_records"])),
                         (b5["shown_after_records"], [], 227, 227))
        self.assertEqual((b5["cleared_after_records"] == b5["shown_after_records"], b5["still_set_after_clearing"], b5["shown_where_nothing_was_said"], b5["shown_where_it_was_said_not_to"],
                          b5["not_shown_where_it_was_said"], b5["by_the_frames_read"]), (True, [], [], [], [], {"records": 227, "not_as_they_say": [], "nothing_said_of": []}))
        return words

    def test_run_2_of_the_cells_there_and_back_the_second_frame_of_a_stream_is_not_written(self) -> None:
        """BRAM.17, run 2, the one the chain has (2026-12-28, made again after the halt; docs/bram_plan.md, section
        70). One cell of a memory on the low side of a stretch in the middle of its frame. Twice the stream begins one
        frame before the cell's: that frame is sent as read, and the cell's frame comes second in the stream, with
        the cell turned over (then back) and the place of its memory — bit 17 of word 55 — as zero. The reading after
        is the reading before in every bit, and the design reads the cell as it was: the second frame of a stream
        was not written, as was said beforehand. Then twice the stream begins at the cell's own frame: the cell
        turns over and back, and the design reads it so through both ports. Eleven readings of the design tell the
        two cases apart, and none is unlike what it is if the second frame is not written."""
        import bramp_chain as C
        import bramp_states as st
        d = C.DIRS[st.THERE_AND_BACK]
        self.a_result_of_run_2_of_the_cells_there_and_back(d / "run02", "69eee3ec8ef50abde72ca2dfbeffdb8d12b214255bc5d8d7d97f607bfe835dfb")
        rec = json.loads((d / "run02" / "run.json").read_text())
        self.assertEqual((rec["verdict"], rec["judge"], rec["stage"], rec["return_code"], rec["problems"], rec.get("stop"), rec["board_crc32"], rec["host_crc32"], rec["pull"]["pieces"],
                          rec["pull"]["repeated"], rec["replies_not_whole"]), ("PASS", "PASS", "bram_17_2", "0x0", [], None, "ee0ab3d0", "ee0ab3d0", 59, [], []))

    def test_run_2_of_bram_17_as_its_chain_halted_and_its_result_read_back_from_the_card(self) -> None:
        """The first run 2 of BRAM.17 (2026-12-28; docs/bram_plan.md, section 70), set aside as it was stored. The
        prober ended whole and the run script saved its result to the card, the card's copy held to the board's
        checksum of the result. Then the console lost characters: three pieces of the pull came whole only at the
        second, third and fifth attempt, and the next not in five; the run script stopped there, as its rule has it,
        and the chain halted — no result, no verdict.

        The owner had the result read back from the card after the board had been switched off and on. That session
        sent commands that read, and one `fatload` to a scratch address: nothing else. The copy has the checksum the
        board gave at the run. The judge's word on it is PASS, and everything the test above holds the run made again
        to is held of it. The two results have the same words in the data of every one of their 247 records; what
        differs is what differs between any two runs — how often a transfer was polled, the design's counter and its
        counts of events. The chain does not go by this run: the run made again is the one it has."""
        import ast
        import collections
        import re
        import zlib
        import bramp_chain as C
        import bramp_states as st
        d = C.DIRS[st.THERE_AND_BACK]
        h = d / "halted_at_run02"
        self.assertEqual(sorted(x.name for x in h.iterdir()), ["chain.json", "expected_bram_17_2.json", "resets_console.log", "run02", "run02.out", "run02_recovered"])
        self.assertEqual(sorted(x.name for x in (h / "run02").iterdir()), ["acc.bin", "console.log", "header.bin", "list.bin", "run.json", "wblk.bin"])
        self.assertEqual((h / "expected_bram_17_2.json").read_bytes(), (d / "expected_bram_17_2.json").read_bytes())     # the set the run was given is the set the run made again was given
        rec = json.loads((h / "run02" / "run.json").read_text())
        stop = "piece 32 of the result could not be pulled whole in 5 attempts; the card file holds the result"
        self.assertEqual((rec["stage"], rec["verdict"], rec.get("judge"), rec["return_code"], rec["stop"], rec["problems"], rec["card_file"], rec["card_written"], rec["card_verified"],
                          rec["board_crc32"], rec.get("host_crc32"), rec["result_words"], rec["replies_not_whole"]),
                         ("bram_17_2", "FAIL", None, "0x0", stop, [stop], "sb3232da.bin", True, True, "c4221b73", None, 119302, []))
        self.assertEqual((rec["pull"]["piece_words"], rec["pull"]["pieces"], [(x["piece"], x["attempt"], x["words"]) for x in rec["pull"]["repeated"]]),
                         (2048, 32, [(29, 1, 2046), (30, 1, 2036), (30, 2, 2045), (31, 1, 2033), (31, 2, 2005), (31, 3, 2038), (31, 4, 2045), (32, 1, 2007), (32, 2, 1948), (32, 3, 2040),
                                     (32, 4, 2047), (32, 5, 2046)]))
        self.assertEqual(rec["console"], ["SM10 start", "SM10 end status=00000001 records=000000f7 anomalies=00000000 words=0001d206"])
        self.assertIn(b"## Application terminated, rc = 0x0", (h / "run02" / "console.log").read_bytes())
        self.assertEqual((h / "run02.out").read_text().splitlines()[:1], [f"stop: {stop}"])
        was = json.loads((h / "chain.json").read_text())                                           # the chain's file as it stood halted
        self.assertEqual((was["state"], [(r["dir"], r["decision"]) for r in was["runs"]], was["why"][1], was["why"][3]),
                         ("halted", [("run00", "go on"), ("run01", "go on"), ("run02", "halt")], f"run02: the run script stopped: {stop}", "run02: there is no stored result"))
        # the session that read the card file back: what it recorded, and what it sent — from its console, in which every send is marked
        back = h / "run02_recovered"
        got = json.loads((back / "recover.json").read_text())
        self.assertEqual((got["card_file"], got["int_sts"], got["card_bytes"], got["ram_crc32"], got["host_crc32"], got["piece_words"], got["pieces"], got["repeated"], got["asked_again"],
                          got.get("stop")), ("sb3232da.bin", "a802000b", 4 * 119302, "c4221b73", "c4221b73", 512, 234, [], [], None))
        sent = [ast.literal_eval(m.decode()) for m in re.findall(rb"<<TX (b'(?:[^'\\]|\\.)*')>>", (back / "console.log").read_bytes())]
        self.assertEqual(sent[:6], [b"\x03", b"version\r", b"md.l f800700c 1\r", b"fatsize mmc 0:1 sb3232da.bin\r", b"printenv filesize\r", b"fatload mmc 0:1 11000000 sb3232da.bin\r"])
        self.assertEqual((collections.Counter(x.split()[0] for x in sent[6:]), sent[6], sent[-1], len(sent)), ({b"crc32": 235, b"md.l": 234, b"version": 1}, b"crc32 11000000 74818\r", b"version\r", 476))
        self.assertTrue(all(0x11000000 <= int(x.split()[1], 16) < 0x11000000 + 4 * 119302 for x in sent[6:-1]), "every checksum and every dump of the pull lies in the copy of the file")
        raw = (back / "result.bin").read_bytes()
        self.assertEqual((f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}", len(raw)), (rec["board_crc32"], 4 * rec["result_words"]))
        first = self.a_result_of_run_2_of_the_cells_there_and_back(back, "ce1f9c2673c52587a4d728af79dc11d80e883dbca12b136c7b1821aca4b58646")
        # the two results of run 2: this one and the one of the run made again
        again = (d / "run02" / "result.bin").read_bytes()
        again = struct.unpack("<%dI" % (len(again) // 4), again)
        hdr, n = first[7], first[3]
        record = lambda w, i: w[hdr + 480 * i: hdr + 480 * (i + 1)]    # noqa: E731
        self.assertEqual((len(first), len(again), again[7], again[3]), (119302, 119302, hdr, n))
        self.assertEqual([i for i in range(n) if record(first, i)[76:] != record(again, i)[76:]], [], "the data words of every record")
        self.assertEqual(sorted({j for i in range(n) for j in range(76) if record(first, i)[j] != record(again, i)[j]}), [4, 6, 8, 69, 71])
        differ = [i for i in range(hdr) if first[i] != again[i]]                                   # in the header: the values the log has for the counter and the count of events, and no other word
        self.assertEqual((len(differ), {f"{first[i - 1] & ~3:#x}" for i in differ}, all(i >= 80 and (i - 80) % 2 for i in differ)), (23, {"0x40000008", "0x4000001c"}, True))

    def test_the_chain_of_the_cells_there_and_back_is_complete(self) -> None:
        """BRAM.17 as a whole (2026-12-28): the chain taken again from the raw words of its three runs is complete,
        with the halted run 2 listed as set aside. Its file and its product, cells.json, are what the chain writes
        now from the stored runs. Seven cells of seven memories, each turned over by a write and back by another,
        every write with the place of its memory sent other than it reads; two of the seven are parity bits and two
        hold one in the content; and the second frame of a stream is not written. Nothing stood before the sample
        (BRAM.14) on the host's side; it was made the same day (the test below). Git is asked nothing here."""
        import bramp_chain as C
        import bramp_states as st
        import s1a_run
        free = lambda _: ""    # noqa: E731
        step = st.THERE_AND_BACK
        d = C.DIRS[step]
        known, built = s1a_run.known_for(st.set_name(step, 0)), C.built_sets(step)
        a = C.assess(step, d, built, known)
        self.assertEqual((step, d.relative_to(ROOT).as_posix(), a["state"], a.get("next_run"), a["runs_planned"], [(r["dir"], r["decision"]) for r in a["runs"]], a["set_aside"]),
                         (17, "evidence/bram_17_17A6", "complete", None, 3, [("run00", "go on"), ("run01", "go on"), ("run02", "complete")], ["halted_at_run02"]))
        self.assertEqual(json.loads((d / "chain.json").read_text()), json.loads(json.dumps(C.brief(a))))
        product = json.loads((d / C.PRODUCT[step]).read_text())
        self.assertEqual(product, json.loads(json.dumps(C.product(step, a, known))))
        self.assertEqual((C.PRODUCT[step], C.stands(step, d, a, known, free), C.up_to(st.SAMPLE, C.DIRS, free)), ("cells.json", "", ""))
        self.assertEqual(a["closing"], {"problems": [], "cells": 7, "in_a_table": 7, "follow": 7, "memories": 7, "parity_cells": 2, "cells_that_hold_one": 2,
                                        "the_second_frame_of_a_stream": "not written"})
        self.assertEqual((product["schema"], product["label"], product["design"], product["content"], product["counts"], product["each_write_with_the_place_of_its_memory"]),
                         ("bram_17_cells", "half-open", "bram_b", "w0", {k: v for k, v in a["closing"].items() if k != "problems"}, {"low": 1, "high": 1}))
        self.assertEqual([(e["run"], e["address"], e["name"], e["parity"], e["holds"], e["follows"]) for e in product["entries"]],
                         [("run00", "0x0080010b/0/0", "RAMB18_X0Y20", False, 0, True), ("run00", "0x0080025e/0/27", "RAMB18_X2Y20", False, 1, True), ("run00", "0x00c001b2/2/2", "RAMB18_X1Y0", True, 0, True),
                          ("run01", "0x008001f4/0/29", "RAMB18_X1Y20", False, 0, True), ("run01", "0x00c00148/0/4", "RAMB18_X0Y0", False, 1, True), ("run01", "0x00c0021c/2/7", "RAMB18_X2Y0", True, 0, True),
                          ("run02", "0x008001f2/51/10", "RAMB18_X1Y30", False, 0, True)])
        self.assertEqual([(r["dir"], r["set"], r["result_sha256"]) for r in product["runs"]],
                         [("run00", "bram_17_0", "c72581864293cf2e8ca78e650f7e0ad5856f3dfc964a10f9f7fe58a4efa6f802"),
                          ("run01", "bram_17_1", "43b6010589e9fe5dc7311f4562f0162e63f9728fd1662befa126527148692aae"),
                          ("run02", "bram_17_2", "69eee3ec8ef50abde72ca2dfbeffdb8d12b214255bc5d8d7d97f607bfe835dfb")])

    def test_the_fifteen_runs_of_the_sample_each_write_with_the_place_of_its_memory(self) -> None:
        """BRAM.14 (2026-12-28; docs/bram_plan.md, section 71): the chain taken again from the raw words of its fifteen
        runs is complete, and its file and its product, write_table.json, are what the chain writes now from the
        stored runs. Of each of the 120 memories of the design — the low one and the high one of each of the sixty
        stretches that hold them — four cells of one word of one frame: 480 cells in sixty frames, 48 of them parity
        bits and half of them holding one in the content w19. Each was turned over by a write and turned back by
        another, 960 writes, each sent with the place of its memory — bit 17 of the fifth word of the cell's stretch
        of ten words, the bit the search made again (BRAM.18) found for either side — as zero, where it reads one.
        Every transfer ended in no error and every write was kept: the reading after it has the cell as it was sent
        and that one bit as it read before, one again. Until these runs one cell of a memory on the high side had
        kept a write, the search's; 480 of these writes are on that side, on 240 cells of sixty memories.

        After each write the design read the cell's word through port A, the cell through port B where port B shows
        it, and its count of the words unlike the content: held here to the prediction stored and in git before the
        runs (evidence/bramp_prediction), 960 of 960 as said. In each run four cells — the last of each of its four
        frames — stand turned over together while the frames are read a second time, and the count goes to four and
        back. Bit 5 shows after the 5,061 records it was said to show after, and after no other.

        The same is read from the words of the results with no judge between: the cell of each write is the one
        said beforehand, and its place is worked out here from the word of the cell alone. No piece of a result was
        pulled twice. Git is asked nothing here."""
        import collections, re
        import bramp_chain as C
        import bramp_states as st
        import s1a_run
        free = lambda _: ""    # noqa: E731
        step = st.SAMPLE
        d = C.DIRS[step]
        known, built = s1a_run.known_for(st.set_name(step, 0)), C.built_sets(step)
        a = C.assess(step, d, built, known)
        self.assertEqual((step, d.relative_to(ROOT).as_posix(), a["state"], a.get("next_run"), a["runs_planned"], [(r["dir"], r["decision"]) for r in a["runs"]], a["set_aside"]),
                         (14, "evidence/bram_14_17A6", "complete", None, 15, [(f"run{k:02d}", "go on") for k in range(14)] + [("run14", "complete")], []))
        self.assertEqual(json.loads((d / "chain.json").read_text()), json.loads(json.dumps(C.brief(a))))
        product = json.loads((d / C.PRODUCT[step]).read_text())
        self.assertEqual(product, json.loads(json.dumps(C.product(step, a, known))))
        self.assertEqual((C.PRODUCT[step], C.stands(step, d, a, known, free)), ("write_table.json", ""))
        self.assertEqual(a["closing"], {"problems": [], "cells": 480, "in_a_table": 480, "follow": 480, "memories": 120, "parity_cells": 48, "cells_that_hold_one": 240})
        self.assertEqual((product["schema"], product["label"], product["design"], product["content"], product["counts"], product["each_write_with_the_place_of_its_memory"]),
                         ("bram_14_write_table_with_places", "half-open", "bram_b", "w19", {k: v for k, v in a["closing"].items() if k != "problems"}, {"low": 1, "high": 1}))
        # run by run: the records of the result, the frames each of its three states reads, the pieces it was pulled in, the records after which bit 5 shows (5,061 in all),
        # and the checksum of the result as it is stored
        records = [482, 482, 476, 476, 479, 470, 470, 473, 473, 473, 482, 482, 479, 482, 482]
        frames = [149, 149, 143, 143, 146, 137, 137, 140, 139, 140, 149, 149, 146, 149, 148]
        pieces = [116, 116, 114, 114, 115, 113, 113, 114, 114, 114, 116, 116, 115, 116, 116]
        shown = [342, 342, 336, 336, 339, 330, 330, 333, 333, 333, 342, 342, 339, 342, 342]
        hashes = ["5aba43e1886223332656c970319f78abecdadf06342867736da8f1f8fa3f54d5", "f8d399408da056df1a7eef5b4d9fc9b28fd05ab18fdee8256545954818e84390",
                  "8fbdd40f837b361f1afe7fbf596b13c14c2cdee7ae302f023044e9a820fc8d8f", "770022a460a942e4d955d9ce45db76b51adbd734cc48f7cff94f75f47ebcfa55",
                  "34a59fdb9c826f81e0d65de38fe3fdeb2455eb6d2529c5813c6b7444e14aa3cb", "ffe2063426be627cc4be1f17bcdbca64c48e52d1dc665f0d4a5c4957ef570c4c",
                  "855b36a7abf741df245f745613cdb2666cbb148d388d938e7bd1ffc8a29e84b0", "b256da331e04a6a09185234c709a8e701c2e70c5a591b9a2872a41be99fe2c17",
                  "899a41a83f00051ee672d1f9ee62235abcc22c73104cc55f3ddbf3991cf68564", "3f877ab4aa930b606b459b82cf9ae9d90a3c30479eadf82c6a3665abe283bcb1",
                  "fd996bd1a89da928f1e89957a26c2aca6aeb3aa019dd0d0abdf1a82c431db6e4", "576b879169bff0da0bc4744eaa820e2c93e5e22c64ece9bbef379b66c4d7bcef",
                  "40c0c2618fafa84f11dbd1405129d4d88d186effe15855892c90488f5bc6b155", "cb975af2b0c8ad468826690ef99423a6cbf129486f1bd58dd45693f790bcd917",
                  "7d7bc249b0f0b22801faffc94306c62125d62c7e302ba7c1c00dd7e128450929"]
        self.assertEqual((sum(records), sum(shown), sum(pieces)), (7161, 5061, 1722))
        for k, r in enumerate(a["runs"]):
            self.assertEqual((r["judge"], r["set"], r["writes"], r["lines"], r["lines_that_hold"], r["registers"]["STAT"], r["status_bits_other_than_bit_5"], r["the_second_frame_of_a_stream"], r["die"],
                              len(r["written"])),
                             ("PASS", f"bram_14p_{k:02d}", 64, 32, 32, "0x46107ffc", [], None, "0x160b5c163258854", 4), k)
            self.assertEqual(r["bit_5"], {"as_said": True, "shown_after": shown[k], "said_after": shown[k], "nothing_said_of": 0, "shown_where_nothing_was_said": 0, "shown_where_it_was_said_not_to": [],
                                          "not_shown_where_it_was_said": [], "still_set_after_clearing": []}, k)
        self.assertEqual([(r["dir"], r["set"], r["result_sha256"]) for r in product["runs"]], [(f"run{k:02d}", f"bram_14p_{k:02d}", hashes[k]) for k in range(15)])
        # the table: four cells of each of the 120 memories, 32 a run; every one follows. A cell is turned over by one write and back by the next — but the last cell of each
        # frame, which is turned back four writes on, after the frames are read with it turned over. The design read each through port A before the writes, after the first
        # and after the second, and through port B where port B shows it: 36 of the 48 parity bits it does not
        entries = product["entries"]
        low = lambda name: int(re.fullmatch(r"RAMB18_X\d+Y(\d+)", name)[1]) % 2 == 0    # noqa: E731   (of the two memories of a stretch the low one has the even number in its name)
        cells_of = collections.Counter(e["name"] for e in entries)
        self.assertEqual((len(entries), len(cells_of), set(cells_of.values()), sum(low(name) for name in cells_of), len({e["address"].split("/")[0] for e in entries}),
                          sum(e["parity"] for e in entries), sum(e["holds"] for e in entries), sum(e["port_b_shows_it"] for e in entries), {(e["follows"], e["inverted"]) for e in entries},
                          collections.Counter(e["run"] for e in entries), collections.Counter(e["writes"][1] - e["writes"][0] for e in entries),
                          collections.Counter(e["parity"] for e in entries if not e["port_b_shows_it"])),
                         (480, 120, {4}, 60, 60, 48, 240, 444, {(True, False)}, {f"run{k:02d}": 32 for k in range(15)}, {1: 420, 4: 60}, {True: 36}))
        half_of = {e["name"]: e["half"] for e in entries}
        for e in entries:
            h = e["holds"]
            self.assertEqual(e["bit"], [{"write": e["writes"][0], "before": h, "after": 1 - h}, {"write": e["writes"][1], "before": 1 - h, "after": h}], e["address"])
            read = [{"readings": 1, "value": x} for x in (h, 1 - h, h)]
            self.assertEqual(e["the_design_read"], {"A": read, "B": read if e["port_b_shows_it"] else [{"readings": 0, "value": None}] * 3}, e["address"])
        # the same from the words of the results, with no judge between. Each write is taken as it was said beforehand (the prediction: its frame, the cell's word and bit,
        # what the cell holds), and its place is worked out here from the cell's word alone. A frame has ten stretches of ten words, five before the word in its middle (word
        # 50) and five after it; a stretch holds the low memory in its first 144 bits and the high one in its last 144, with 32 bits between them (the upper half of its fifth
        # word, the lower half of its sixth); the place is bit 17 of the fifth word. The stream is other than the reading before it in two bits, the cell's and the place; the
        # reading after it is other than the stream in the place alone — it reads one again — and so other than the reading before it in the cell alone. The second frame of
        # each stream and of each reading is in none of the three: it was sent as read and reads as before
        said_of = {x["set"]: x for x in json.loads((ROOT / "evidence" / "bramp_prediction" / "prediction.json").read_text())["runs"]}
        place_of = lambda word: 10 * (word // 10) + 4 if word < 50 else 10 * ((word - 51) // 10) + 55    # noqa: E731
        other = lambda x, y: [(i // 101, i % 101, b) for i, (p, q) in enumerate(zip(x, y)) if p != q for b in range(32) if (p ^ q) >> b & 1]    # noqa: E731
        pattern = [0x4000000d, 0x40000010, 0x40000014, 0x4000000d, 0x40000010, 0x40000014, 0x40000005, 0x4000001c]
        sides, places, memories, cells = collections.Counter(), collections.Counter(), {}, set()
        for k in range(15):
            said = said_of[f"bram_14p_{k:02d}"]
            raw = (d / f"run{k:02d}" / "result.bin").read_bytes()
            words = struct.unpack("<%dI" % (len(raw) // 4), raw)
            self.assertEqual((hashlib.sha256(raw).hexdigest(), words[2], words[3], words[4], words[5], words[7], len(words)), (hashes[k], 1, records[k], 0, 4556 + 480 * records[k], 4556, 4556 + 480 * records[k]), k)
            record = lambda i: words[words[7] + 480 * i: words[7] + 480 * (i + 1)]    # noqa: E731,B023
            at_records = [i for i in range(words[3]) if record(i)[1] == 4]
            self.assertEqual((len(at_records), len(said["writes"]), said["records"], said["content"], said["states"]), (64, 64, records[k], "w19", ["before", "the cells", "after"]), k)
            for e, (i, w) in enumerate(zip(at_records, said["writes"])):
                t, cell, place = w["turns_over"], w["cell"], w["the_place_of_its_memory"]
                here, at = (0, t["word"], t["bit"]), (0, place_of(t["word"]), 17)
                nth = t["word"] - (at[1] - 4)                                                      # which of the ten words of its stretch the cell lies in
                side = "low" if nth < 4 or (nth == 4 and t["bit"] < 16) else "high" if nth > 5 or (nth == 5 and t["bit"] > 15) else "between the two"
                self.assertEqual((w["write"], place, t["in_the_second_frame_of_its_stream"], low(cell["name"])),
                                 (e, {"side": side, "bit_of_the_gap": 1, "word": at[1], "bit": 17, "in_the_second_frame_of_its_stream": False, "sent": "other than it reads"}, False, side == "low"), (k, e))
                a_, b_, sent, c_ = (record(j)[x: x + 202] for j, x in zip((i - 2, i - 1, i, i + 1), (76 + 101, 76 + 101, 76 + 23, 76 + 101)))
                self.assertEqual(({record(j)[0] for j in range(i - 2, i + 2)}, [record(j)[15] for j in (i - 2, i - 1, i, i + 1)], [record(j)[2] for j in range(i - 2, i + 2)]),
                                 ({int(w["frame"], 16)}, [0x400, 0x401, e, 0x402], [0] * 4), (k, e))
                self.assertEqual((other(a_, b_), other(sent, b_), other(c_, sent), other(c_, b_)), ([], sorted([here, at]), [at], [here]), (k, e))
                was = cell["holds"] ^ (w["turns_it"] == "back")                                   # what the cell reads before the write: the content's, or that turned over
                self.assertEqual(([x[at[1]] >> 17 & 1 for x in (b_, sent, c_)], [x[t["word"]] >> t["bit"] & 1 for x in (b_, sent, c_)]), ([1, 0, 1], [was, 1 - was, 1 - was]), (k, e))
                sides[side] += 1; places[at[1]] += 1; memories[cell["name"]] = side; cells.add(f"{w['frame']}/{t['word']}/{t['bit']}")
            # what the design read after each write, from the log of the result, held to what was said beforehand. The eight accesses the design makes after a write — the
            # address of the cell's word given for port A (the half and the word), the word and its parity bits read; the same given for port B, a word of it and its parity
            # bit read; and, two accesses on, its count of the words unlike the content — come 64 times in the log, in the order of the writes. The count is one after a write
            # that turns a cell over and none after the one that turns it back, until the last four cells are turned over one after another, and back
            log = [(words[80 + 2 * n], words[81 + 2 * n]) for n in range((words[7] - 80) // 2)]
            at_log = [n for n in range(len(log) - 7) if [x for x, _ in log[n: n + 8]] == pattern]
            self.assertEqual((len(log), len(at_log)), (2238, 64), k)
            for e, (n, w) in enumerate(zip(at_log, said["writes"])):
                cell, then = w["cell"], w["then"]
                self.assertEqual((f"{log[n][1]:#x}", log[n + 3][1] >> 31, log[n + 3][1] >> 16 & 0x7FFF), (f"{half_of[cell['name']] << 16 | cell['index']:#x}", 1, half_of[cell["name"]]), (k, e))
                self.assertEqual([f"{log[n + j][1]:#x}" for j in (1, 2, 4, 5)] + [log[n + 7][1]], then["port_a"] + then["port_b"] + [then["words_unlike_the_content"]], (k, e))
                now = cell["holds"] ^ (w["turns_it"] == "over")                                   # the cell after the write
                self.assertEqual(int(then["port_a"][cell["parity"]], 16) >> (cell["bit_of_word"] - 16 * cell["parity"]) & 1, now, (k, e))
            self.assertEqual([log[n + 7][1] for n in at_log], [1, 0] * 28 + [1, 2, 3, 4, 3, 2, 1, 0], k)
            # the frames of the three states: each state reads the same frames; the first and the third are the same in every bit, and the second is other than they in four
            # bits — the last cell of each of the run's four frames, turned over by writes 56 to 59 and back by writes 60 to 63
            seen: dict[int, dict] = {0: {}, 1: {}, 2: {}}
            for i in range(words[3]):
                r = record(i)
                if r[1] or r[2] or r[15] >= 0x100:                              # the reference frame, a read that failed, a write's or a register's
                    continue
                for j in range(r[14]):
                    seen[r[12]][r[0] + j] = r[76 + 101 * (j + 1): 76 + 101 * (j + 2)]
            self.assertEqual((len(seen[0]), set(seen[1]), seen[2] == seen[0]), (frames[k], set(seen[0]), True), k)
            stood = sorted((far, word, bit) for far in seen[0] for word in range(101) if seen[0][far][word] != seen[1][far][word] for bit in range(32) if (seen[0][far][word] ^ seen[1][far][word]) >> bit & 1)
            self.assertEqual((stood, [w["turns_it"] for w in said["writes"][56:]]),
                             (sorted((int(w["frame"], 16), w["turns_over"]["word"], w["turns_over"]["bit"]) for w in said["writes"][56:60]), ["over"] * 4 + ["back"] * 4), k)
            # what the judge and the run script wrote of the run, and bit 5 against what was said of it
            v, rec = json.loads((d / f"run{k:02d}" / "verdict.json").read_text()), json.loads((d / f"run{k:02d}" / "run.json").read_text())
            self.assertEqual((v["verdict"], v["problems"], rec["verdict"], rec["judge"], rec["stage"], rec["return_code"], rec["problems"], rec.get("stop"), rec["board_crc32"] == rec["host_crc32"],
                              rec["pull"]["pieces"], rec["pull"]["repeated"], rec.get("replies_not_whole") or []),
                             ("PASS", [], "PASS", "PASS", f"bram_14p_{k:02d}", "0x0", [], None, True, pieces[k], [], []), k)
            run, b5 = v["run"], v["bit_5"]
            self.assertEqual((run["step"], run["run"], run["content"], run["states"], run["writes"], run["lines"], run["lines_that_hold"], run["cells"], run["cells_that_follow"], len(run["memories"]),
                              run["the_clock_stopped_for_a_write"], run["went_through"], run["bit_5_as_said"], run["the_search_found"], run["as_built_for"], len(v["writes"])),
                             ("BRAM.14", k, "w19", ["before", "the cells", "after"], 64, 32, 32, 32, 32, 8, False, True, True, {"low": 1, "high": 1}, f"run {k} of BRAM.14 (host/bramw_states.py)", 64), k)
            self.assertIn("sent other than it reads", run["each_write_with"])
            self.assertEqual((v["frames"]["states_read"], v["frames"]["frames_a_state"], len(v["frames"]["turned_over"]), v["frames"]["other_than_they_must_be"], v["frames"]["bits_other"],
                              v["frames"]["held_to"]["content"], v["pl"]["says"], v["pl"]["accesses"], v["pl"]["readings_held"], v["pl"]["readings_unlike"], v["pl"]["counter_stood"]),
                             (3, frames[k], 4, [], 0, "w19", "nothing wrong", 2238, 481, 0, 0), k)
            self.assertEqual((said["bit_5"]["shows_after_records"], said["bit_5"]["nothing_said_of_records"], said["bit_5"]["records_said_of"], len(b5["shown_after_records"])),
                             (b5["shown_after_records"], [], shown[k], shown[k]), k)
            self.assertEqual((b5["cleared_after_records"] == b5["shown_after_records"], b5["still_set_after_clearing"], b5["shown_where_nothing_was_said"], b5["shown_where_it_was_said_not_to"],
                              b5["not_shown_where_it_was_said"], b5["by_the_frames_read"]), (True, [], [], [], [], {"records": shown[k], "not_as_they_say": [], "nothing_said_of": []}), k)
        # all fifteen together: 960 writes, half on each side; each of the ten places of a frame in 96 of them; sixty memories on each side; and the cells are those of the table
        self.assertEqual((dict(sides), dict(places), collections.Counter(memories.values()), cells),
                         ({"low": 480, "high": 480}, {word: 96 for word in (4, 14, 24, 34, 44, 55, 65, 75, 85, 95)}, {"low": 60, "high": 60}, {e["address"] for e in entries}))
        # with the seven cells of BRAM.17, one of which is a cell of this sample too (the first of both): 486 cells have kept a write and the write that turned them back
        there_and_back = {e["address"] for e in json.loads((C.DIRS[st.THERE_AND_BACK] / C.PRODUCT[st.THERE_AND_BACK]).read_text())["entries"]}
        self.assertEqual((sorted(there_and_back & cells), len(there_and_back | cells)), (["0x0080010b/0/0"], 486))

    def test_run_0_of_bram_17_reads_and_sends_what_the_experiment_of_2026_12_26_did(self) -> None:
        """BRAM.17, run 0, against the experiment BRAM.13m (docs/bram_plan.md, section 47.3; the branch exp/bram-mask),
        asked of git where this is a checkout that has the commit that stored that run as it came. The experiment was
        made two days before, with an image built for it by hand that sent bit 17 of word 4 as zero; this run with
        the project's image, its lists taking the place from the product of the search made again. The two results
        have the same records — the same kinds, operations, addresses and codes in the same order — and **the data
        words of every record are the same in both**: every frame read and every stream sent. They are two results:
        their heads differ, in the one parameter word that says which form of block a write goes by and in what the
        design's counters read. Where there is no such checkout — an archive, a copy made for a mutant, a clone
        without that branch — there is nothing to ask, and the test says so."""
        import subprocess
        import bramp_chain as C
        import bramp_states as st
        import bramr_chain
        commit, path = "0e9bf3a9dd4806e91543602824b5bc8e7b460705", "evidence/bram_13m_17A6/run00/result.bin"
        if subprocess.run(["git", "cat-file", "-e", commit + "^{commit}"], cwd=ROOT, capture_output=True).returncode:
            self.skipTest("not a git checkout that has the commit of exp/bram-mask: nothing to ask")
        theirs, ours = bramr_chain.git_show(commit, path), (C.DIRS[st.THERE_AND_BACK] / "run00" / "result.bin").read_bytes()
        self.assertEqual((hashlib.sha256(theirs).hexdigest(), len(theirs), len(ours)), ("b5e30e1d497bb04dc995c13fa90d25f4098279b578e332aff00615f8820bb743", 826584, 826584))
        x, y = (struct.unpack("<%dI" % (len(raw) // 4), raw) for raw in (theirs, ours))
        self.assertEqual(((x[2], x[3], x[4], x[5], x[7]),) * 2, ((y[2], y[3], y[4], y[5], y[7]), (1, 429, 0, 206646, 726)))
        record = lambda w, i: w[w[7] + 480 * i: w[7] + 480 * (i + 1)]    # noqa: E731
        self.assertEqual([(record(x, i)[1], record(x, i)[15], record(x, i)[0], record(x, i)[2]) for i in range(429)], [(record(y, i)[1], record(y, i)[15], record(y, i)[0], record(y, i)[2]) for i in range(429)])
        self.assertEqual([i for i in range(429) if record(x, i)[76:] != record(y, i)[76:]], [], "the records whose data words are not the same in both")
        # two results, not one: of the 80 words before the log one is other, the parameter word that has the form of the block in its highest bit; of the log, the addresses
        # are the same and what was read is other only where the design's counters were read
        self.assertEqual(([i for i in range(80) if x[i] != y[i]], f"{x[51]:08x}", f"{y[51]:08x}", x[80:726:2] == y[80:726:2]), ([51], "00001010", "80001010", True))
        self.assertEqual(sorted({f"{x[k]:#x}" for k in range(80, 726, 2) if x[k + 1] != y[k + 1]}), ["0x40000008", "0x4000001c"])

    def test_the_replies_the_board_gave_by_the_rule_for_a_whole_reply(self) -> None:
        """The run script asks again for a dump of a few words or a checksum whose reply is not whole (2026-11-18). The
        rule for "whole" is held here against every such reply stored from the board so far, as the run records have
        them: all are whole, and say what the run took from them — but two. The header dump of run 51 of the chain over
        block type 0 lost a stretch of characters and stopped that run, before the rule was there. The header dump of
        the second run of S2.2 (2026-11-22) lost stretches too, and most of the prompt after it: no prompt is not a
        reply to ask again for, and that run stopped as the rule has it."""
        import s1a_run
        seen = {"md.l": 0, "crc32": 0}
        not_whole, headers = [], 0
        for record in sorted((ROOT / "evidence").rglob("run.json")):
            rec = json.loads(record.read_text())
            for step in rec.get("steps", []):
                word = step["cmd"].split()[0]
                if word not in seen or " … " in step["reply"]:           # a long reply is stored shortened: a piece of a result
                    continue
                seen[word] += 1
                got = s1a_run.whole(step["cmd"], step["reply"])
                if got is None:
                    not_whole.append((str(record.relative_to(ROOT / "evidence")), step["cmd"]))
                elif step["cmd"] == "md.l 10000000 40" and step["what"] == "the result header":
                    headers += 1
                    self.assertEqual(b"".join(struct.pack("<I", x) for x in got), (record.parent / "header.bin").read_bytes(), record)
                elif step["what"] == "the result checksum on the board":
                    self.assertEqual(got, rec["board_crc32"], record)
                elif step["what"] == "status afterwards":
                    self.assertEqual(f"{got[0]:08x}", rec["int_sts_afterwards"], record)
        self.assertEqual(not_whole, [("s1b3_17A6_2026-11-17/halted_at_run51/run51/run.json", "md.l 10000000 40"),
                                     ("s2_2_17A6_2026-11-22/halted_at_run01/run01/run.json", "md.l 10000000 40")])
        self.assertGreater(seen["crc32"], 7000)
        self.assertGreater(seen["md.l"], 700)
        self.assertGreaterEqual(headers, 145)

    def test_looking_at_the_chains_of_bram_b_writes_nothing_and_touches_no_board(self) -> None:
        """Over what is stored of the steps of bram_b, whatever that is today: looking (`bramb_chain.py STEP`) says where
        each chain stands, counts the runs that are there, and leaves every file as it is. Each look takes every run
        of the steps before again from its raw words, which is why this stands here and not with the tests of the
        chains (docs/bram_plan.md, section 32): no mutant has this file for its nearest."""
        import os, re, subprocess
        import bramb_chain as C
        import bramb_states as st
        if str(ROOT / "tests") not in sys.path:
            sys.path.insert(0, str(ROOT / "tests"))
        import bramb_made_up
        bramb_made_up.prepared()                                        # the sets as the build writes them: a look holds the sets kept with the runs to them
        def held() -> dict:
            return {str(p): (p.read_bytes() if p.is_file() else None) for d in C.DIRS.values() if d.exists() for p in sorted(d.rglob("*"))}
        was = held()
        env = dict(os.environ, SELFMAP_NO_BOARD="1")
        for step in C.ORDER:
            r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "bramb_chain.py"), st.NAME[step]], capture_output=True, text=True, env=env)
            last = (r.stdout.strip().splitlines() or [""])[-1]
            m = re.fullmatch(r"(\d+) run\(s\) stored of (\d+|None); the chain: (go on|complete|waits|halted)", last)
            self.assertTrue(m, last + r.stderr[-300:])
            there = len([p for p in C.DIRS[step].glob("run[0-9][0-9]") if p.is_dir()]) if C.DIRS[step].exists() else 0
            self.assertEqual((int(m[1]), r.returncode), (there, 0 if m[3] in ("complete", "go on") else 1), last)
            self.assertNotEqual(m[3], "halted", f"no chain of these halted: {last}")
            if step == 6:
                self.assertEqual(m[2], "3")
        self.assertEqual(held(), was)

    def test_the_two_runs_2_of_bram_17_held_together_as_two_runs_of_two_dies_are(self) -> None:
        """B2 (docs/second_board_plan.md, section 3): the comparison of a run of the second die with the run of 17A6,
        tried on the one pair of whole runs of one set and one image that 17A6 has — run 2 of BRAM.17 as its chain
        halted on it, its result read back from the card, and run 2 made again.

        The two are the same in the question, the records, the frames, the registers and the words of the design
        that are held. They differ in what the plan names as not held, and in nothing else of what the judge sets
        down: the polls of a transfer, the design's counter, and where and how often an output of a block RAM moved.
        What does not hold is what must not: the record of the run that halted has a stop and a problem and no word
        of a judge, and the two read one number of the die — both are runs of 17A6."""
        if str(ROOT / "tests") not in sys.path:
            sys.path.insert(0, str(ROOT / "tests"))
        import b2_compare as c
        import build_ready
        build_ready.ready()
        d = ROOT / "evidence" / "bram_17_17A6"
        r = c.compare_runs(d / "run02", d / "halted_at_run02" / "run02")
        self.assertEqual((r["set"], r["holds"], r["verdict"]), ("bram_17_2", False, {"17A6": "PASS", "second": "PASS", "wanted": "PASS"}))
        self.assertEqual({n: (v["held"], v["differences"]) for n, v in r["points"].items()},
                         {"1": (True, 0), "2": (False, 4), "3": (True, 0), "4": (True, 0), "5": (False, 1), "6": (True, 0), "7": (True, 0)})
        stop = "piece 32 of the result could not be pulled whole in 5 attempts; the card file holds the result"
        self.assertEqual([(x["at"], x["17A6"], x["second"]) for x in r["points"]["2"]["first"]],
                         [("the run's record: stop", c.ABSENT, stop), ("the run's record: problems", [], [stop]), ("the run's record: judge", "PASS", c.ABSENT),
                          ("the run's record: verdict", "PASS", "FAIL")])
        self.assertEqual(r["points"]["5"]["first"], [{"at": "the run's record: int_sts_afterwards", "17A6": "50033004", "second": c.ABSENT}])
        self.assertEqual({k: v["places_that_differ"] for k, v in r["not_held"].items()}, {c.COUNTER: 3, c.POLLS: 234, c.MOVED: 10})
        self.assertEqual(sorted({re.sub(r"\[\d+\]", "[]", x["at"]) for x in r["not_held"][c.COUNTER]["first"]}), ["pl.counter_first", "pl.counter_largest_step", "pl.counter_last"])
        self.assertEqual({re.sub(r"\[\d+\]", "[]", x["at"]) for x in r["not_held"][c.MOVED]["first"]}, {"pl.outputs[].events", "pl.outputs[].port_b", "pl.outputs[].halves_port_b"})
        self.assertEqual(r["die"], {"17A6": "0x160b5c163258854", "second": "0x160b5c163258854", "the_series_read_before": None, "given": True,
                                    "problems": ["the second die's run reads 0x160b5c163258854, the number of 17A6: the board is 17A6, or the run is one of its own"]})
        self.assertEqual((r["image"]["17A6"], r["image"]["second"], r["status_bits_beside_the_usual"], r["frames_after_a_capture"]),
                         (["crc32 02000000 6324", "51845404"], ["crc32 02000000 6324", "51845404"], {"17A6": [5], "second": [5]}, None))

    def test_the_bits_of_the_status_that_the_stored_runs_of_17A6_that_passed_have_shown(self) -> None:
        """B2, point 5 of section 3: a run of the second die may show no bit of the status, beside the usual ones and
        the errors, that no stored run of 17A6 that passed has shown. Which those are is a constant of the
        comparison (host/b2_compare.py); here it is counted again from every verdict stored with a run of 17A6."""
        import b2_compare as c
        shown: dict[int, int] = {}
        passed = 0
        for path in sorted((ROOT / "evidence").rglob("verdict.json")):
            if "17A6" not in str(path.relative_to(ROOT)):
                continue
            v = json.loads(path.read_text())
            if v.get("verdict") != "PASS":
                continue
            passed += 1
            for bit in c.status_bits(v):
                shown[bit] = shown.get(bit, 0) + 1
        self.assertEqual(passed, 469)
        self.assertEqual(tuple(sorted(shown)), c.SHOWN_BY_RUNS_THAT_PASSED)
        self.assertEqual(shown, {5: 228})

    def test_the_plan_of_b2_as_a_whole_on_a_second_die_that_is_made_up(self) -> None:
        """B2 (docs/second_board_plan.md, sections 3, 4 and 8): every one of the fifty stored runs of 17A6 that the
        plan holds a run of the second die to, taken again by its judge and held to a run of another die that no
        board made — the same result with the one word changed that is the low word of the number of its die, where
        its design gives it, and a record that names the image of the plan — and each file a chain wrote held to
        itself. Were the second die as 17A6, this is what its runs would be: the plan holds, every run of it, and the
        number is that of the first run that gives it. It says nothing of the second die."""
        import shutil
        if str(ROOT / "tests") not in sys.path:
            sys.path.insert(0, str(ROOT / "tests"))
        import b2_compare as c
        import build_ready
        import scratch_dirs
        build_ready.ready()
        home = Path(scratch_dirs.mkdtemp(prefix="smb2e_"))
        low, image = 0x63258854, {"cmd": "crc32 02000000 6324", "reply": "crc32 02000000 6324\r\ncrc32 for 02000000 ... 02006323 ==> 51845404\r\nZynq> "}
        given = []
        for _, step, theirs, runs, files in c.PLAN:
            a, b = ROOT / "evidence" / theirs, home / f"{step}_F8B3"
            b.mkdir()
            for kept in a.glob("expected*.json"):
                shutil.copy(kept, b / kept.name)
            for name in files:
                shutil.copy(a / name, b / name)
            for name in runs:
                (b / name).mkdir()
                for lst in c.LISTS:
                    if (a / name / lst).is_file():
                        (b / name / lst).symlink_to(a / name / lst)
                rec = json.loads((a / name / "run.json").read_text())
                for st in rec["steps"]:
                    if st["what"] == c.IMAGE_STEP:
                        st.update(image)
                (b / name / "run.json").write_text(json.dumps(rec))
                raw = (a / name / "result.bin").read_bytes()
                w = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
                at = [i for i, x in enumerate(w) if x == low]
                self.assertLessEqual(len(at), 1, f"{theirs}/{name}")
                if at:
                    w[at[0]] ^= 0x100
                    given.append(f"{step}/{name}")
                    (b / name / "result.bin").write_bytes(struct.pack("<%dI" % len(w), *w))
                else:
                    (b / name / "result.bin").symlink_to(a / name / "result.bin")
        r = c.compare_all("F8B3", home)
        not_holding = {f"{e['row']}/{k}": (v.get("refused") or {n: p["first"] for n, p in v["points"].items() if not p["held"]} or v["die"]["problems"])
                       for e in r["rows"] for k, v in e["runs"].items() if not v["holds"]}
        self.assertEqual(not_holding, {})
        self.assertEqual((r["holds"], r["runs"], r["die"], [e["holds"] for e in r["rows"]]), (True, {"planned": 50, "stored": 50, "hold": 50}, "0x160b5c163258954", [True] * 15))
        self.assertEqual(given, ["bram_3/run00", "bram_3/run01", "bram_3/run02", "bram_10/run00", "bram_10/run01", "bram_8/run00", "bram_8/run01", "bram_8/run02",
                                 "bram_17/run00", "bram_14/run05", "bram_13/run00"])
        runs = {f"{e['second'].rsplit('/', 1)[-1].removesuffix('_F8B3')}/{k}": v for e in r["rows"] for k, v in e["runs"].items()}
        self.assertEqual(sorted(k for k, v in runs.items() if v["die"]["given"]), sorted(given))
        self.assertEqual({v["die"]["second"] for v in runs.values() if v["die"]["given"]}, {"0x160b5c163258954"})
        self.assertEqual([k for k, v in runs.items() if v["die"]["the_series_read_before"] is None], ["s1a/run1", "bram_3/run00"])      # the first run that gives it is the second of the plan
        self.assertEqual({k: v["verdict"] for k, v in runs.items() if v["verdict"]["wanted"] != "PASS"}, {"bram_13/run00": {"17A6": "FAIL", "second": "FAIL", "wanted": "FAIL"}})
        self.assertEqual({k for k, v in runs.items() if v["frames_after_a_capture"] is not None}, {"s3_4_part2/run00", "s3_4_part2/run01"})
        self.assertEqual({k: (v["frames_after_a_capture"]["places_of_the_table_in_the_frames_read"], v["frames_after_a_capture"]["frames"]) for k, v in runs.items()
                          if v["frames_after_a_capture"] is not None}, {"s3_4_part2/run00": (896, 1493), "s3_4_part2/run01": (880, 1280)})   # the 1,776 places of the table
        self.assertEqual({kind for v in runs.values() for kind in v["not_held"]}, {c.DIE})                                           # nothing else differs: the runs are the same runs
        self.assertEqual({k: v["status_bits_beside_the_usual"]["second"] for k, v in runs.items() if v["status_bits_beside_the_usual"]["second"] not in ([], [5])}, {})
        self.assertEqual(sorted({tuple(v["image"]["17A6"] or ()) for v in runs.values()}),                                           # the images the runs of 17A6 had
                         sorted({tuple(c.said(json.loads((ROOT / "evidence" / theirs / name / "run.json").read_text()), c.IMAGE_STEP) or ()) for _, _, theirs, rr, _ in c.PLAN for name in rr}))
        made = {f"{e['row']}/{k}": (v["holds"], v["differences"], v["results_named_that_differ"]) for e in r["rows"] for k, v in e["made"].items()}
        self.assertEqual(made, {"3/candidates.json": (True, 0, 0), "4/confirmed.json": (True, 0, 0), "5/ram_map.json": (True, 0, 0), "6/srl_map.json": (True, 0, 0),
                                "8/ff_map.json": (True, 0, 0), "8/rule.json": (True, 0, 0)})

    def test_the_fifty_runs_of_b2_on_the_second_die_as_they_are_stored(self) -> None:
        """B2.4 (docs/second_board_plan.md, sections 8 and 17): the comparison made once more over the fifty runs of
        the second die, F8B3, from the files in the tree. What it says now is what was stored as it came on
        2026-12-29 (evidence/b2_compare_F8B3_2026-12-29), byte for byte. What the results say of the step is counted
        from it here: every run of the plan stored, and holding in each of the seven points; 49 that say PASS, and
        the control, which says FAIL as its run of 17A6 does; one number of the die in the eleven runs that give it,
        and not the number of 17A6; no bit of a frame read after a capture other than 17A6 read it, at a place of the
        table or elsewhere; nothing set aside but the five kinds the plan names; bit 5 of the status in the runs it
        shows in on 17A6; the image of the plan in every run, where 13 rows of 17A6 had another; and each file a
        chain wrote the file of 17A6, the lines that name the runs apart. The two tables the chains of S2.3 and S2.4
        write after their code run are held in the same way. And from the verdicts stored with the runs: 10,090
        records and 28,975 frames read on the second die, each frame with the digest of the frame 17A6 read."""
        if str(ROOT / "tests") not in sys.path:
            sys.path.insert(0, str(ROOT / "tests"))
        import b2_compare as c
        import build_ready
        build_ready.ready()
        stored = ROOT / "evidence" / "b2_compare_F8B3_2026-12-29"
        r = c.compare_all("F8B3")
        self.assertEqual((stored / "all.json").read_text(), json.dumps(r, indent=1) + "\n")
        self.assertEqual((r["holds"], r["runs"], r["die"], [e["holds"] for e in r["rows"]]), (True, {"planned": 50, "stored": 50, "hold": 50}, "0x7c45c16325885c", [True] * 15))
        runs = {f"{e['second'].rsplit('/', 1)[-1].removesuffix('_F8B3')}/{k}": v for e in r["rows"] for k, v in e["runs"].items()}
        self.assertEqual(len(runs), 50)
        self.assertEqual({k for k, v in runs.items() if not v["holds"] or sorted(v["points"]) != list("1234567")
                          or any((p["held"], p["differences"]) != (True, 0) for p in v["points"].values())}, set())
        self.assertEqual({k: v["verdict"] for k, v in runs.items() if v["verdict"] != {"17A6": "PASS", "second": "PASS", "wanted": "PASS"}},
                         {"bram_13/run00": {"17A6": "FAIL", "second": "FAIL", "wanted": "FAIL"}})
        self.assertEqual(sorted(k for k, v in runs.items() if v["die"]["given"]),
                         sorted(["bram_3/run00", "bram_3/run01", "bram_3/run02", "bram_10/run00", "bram_10/run01", "bram_8/run00", "bram_8/run01", "bram_8/run02",
                                 "bram_17/run00", "bram_14/run05", "bram_13/run00"]))
        self.assertEqual({(v["die"]["17A6"], v["die"]["second"]) for v in runs.values() if v["die"]["given"]}, {("0x160b5c163258854", "0x07c45c16325885c")})
        self.assertEqual({k for k, v in runs.items() if v["die"]["problems"]}, set())
        self.assertEqual([k for k, v in runs.items() if v["die"]["the_series_read_before"] is None], ["s1a/run1", "bram_3/run00"])
        self.assertEqual({k: tuple(v["frames_after_a_capture"][x] for x in ("places_of_the_table_in_the_frames_read", "frames", "frames_that_differ", "bits_that_differ_at_places",
                                                                           "bits_that_differ_elsewhere")) for k, v in runs.items() if v["frames_after_a_capture"] is not None},
                         {"s3_4_part2/run00": (896, 1493, 0, 0, 0), "s3_4_part2/run01": (880, 1280, 0, 0, 0)})
        aside: dict[str, int] = {}
        for v in runs.values():
            for kind, q in v["not_held"].items():
                aside[kind] = aside.get(kind, 0) + q["places_that_differ"]
        self.assertEqual(aside, {c.POLLS: 8886, c.CONTEXT: 13, c.COUNTER: 61, c.DIE: 11, c.MOVED: 784})
        records = frames = same = 0                      # counted from the verdicts stored with the runs: the digest the judge took of each frame it read
        for _, step, theirs, names, _ in c.PLAN:
            for name in names:
                a, b = (json.loads((ROOT / "evidence" / d / name / "verdict.json").read_text())["records"] for d in (theirs, f"{step}_F8B3"))
                self.assertEqual(len(a), len(b), f"{step}/{name}")
                records += len(b)
                for x, y in zip(a, b):
                    xs, ys = x.get("frame_sha256") or [], y.get("frame_sha256") or []
                    self.assertEqual(len(xs), len(ys), f"{step}/{name}")
                    frames += len(ys)
                    same += sum(p == q for p, q in zip(xs, ys))
        self.assertEqual((records, frames, same), (10090, 28975, 28975))
        self.assertEqual({k for k, v in runs.items() if v["status_bits_beside_the_usual"]["17A6"] != v["status_bits_beside_the_usual"]["second"]
                          or v["status_bits_beside_the_usual"]["second"] not in ([], [5])}, set())
        self.assertEqual(sum(v["status_bits_beside_the_usual"]["second"] == [5] for v in runs.values()), 23)
        self.assertEqual({tuple(v["image"]["second"]) for v in runs.values()}, {("crc32 02000000 6324", "51845404")})
        self.assertEqual(sorted({e["row"] for e in r["rows"] for v in e["runs"].values() if v["image"]["17A6"] != v["image"]["second"]}), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 14, 15])
        made = {f"{e['row']}/{k}": (v["holds"], v["differences"], v["results_named_that_differ"]) for e in r["rows"] for k, v in e["made"].items()}
        self.assertEqual(made, {"3/candidates.json": (True, 0, 16), "4/confirmed.json": (True, 0, 8), "5/ram_map.json": (True, 0, 5), "6/srl_map.json": (True, 0, 3),
                                "8/ff_map.json": (True, 0, 2), "8/rule.json": (True, 0, 0)})
        for name, a, b in (("table_s2_3.json", "s2_3_17A6_2026-11-23", "s2_3_F8B3"), ("table_s2_4b.json", "s2_4b_17A6_2026-11-23", "s2_4b_F8B3")):
            t = c.compare_made(ROOT / "evidence" / a / "table" / "table.json", ROOT / "evidence" / b / "table" / "table.json")
            self.assertEqual((stored / name).read_text(), json.dumps(t, indent=1) + "\n")
            self.assertEqual((t["holds"], t["differences"], t["results_named_that_differ"]), (True, 0, 1))

    def test_a_stored_result_with_one_word_changed_does_not_pass(self) -> None:
        for judge, run, expected, _ in RUNS:
            with self.subTest(run=run):
                raw, planned = load(run, expected)
                words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
                words[len(words) // 2] ^= 1
                self.assertNotEqual(judge.judge(words, KNOWN, planned)["verdict"], "PASS")


if __name__ == "__main__":
    unittest.main()
