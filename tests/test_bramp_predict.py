"""BRAM.17 and BRAM.14: what is said beforehand, made again for the lists with the place of each memory
(host/bramp_predict.py; docs/bram_plan.md, section 49, point 6, and section 53) — over the made-up device with a gap
(tests/bramp_made_up.py), and what the chain asks of it before a run."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramp_chain as C  # noqa: E402
import bramp_made_up as M  # noqa: E402
import bramp_predict as P  # noqa: E402
import bramp_states as st  # noqa: E402
import bramw_made_up as W  # noqa: E402
import bramw_predict  # noqa: E402
import scratch_dirs  # noqa: E402
from bramp_made_up import FOUND, GAP, K_ONE, clean, once, plan  # noqa: E402

MADE_UP = [(17, 0), (17, 1), (17, 2), (14, 0), (14, 1)]
OWN = {"low": K_ONE, "high": K_ONE + 3}


def said(places: dict | None = None) -> dict:
    places = places or FOUND
    return once(("what is said of the made-up bram_b with a gap", tuple(sorted(places.items()))),
                lambda: P.predict(M.design(), M.census(), M.table(), {c: M.base(c) for c in ("w0", "w19")}, W.check_map(), {"made": "up"}, places, MADE_UP))


def of(step: int, index: int, places: dict | None = None) -> dict:
    return said(places)["runs"][MADE_UP.index((step, index))]


class Said(unittest.TestCase):
    def test_its_form(self):
        s = said()
        self.assertEqual({k: v for k, v in s.items() if k != "runs"},
                         {"schema": "bramp_prediction", "schema_version": 1, "label": "half-open", "design": "bram_b", "rests_on": {"made": "up"}, "the_search_found": FOUND,
                          "not_said": P.NOT_SAID})
        self.assertIn("what the place of a memory reads after a write", P.NOT_SAID)
        for (step, index), r in zip(MADE_UP, s["runs"]):
            p = plan(step, index)
            self.assertEqual((r["set"], r["kind"], r["as_built_for"], r["content"], r["states"], r["records"], len(r["writes"]), "the_second_frame_of_a_stream" in r),
                             (st.set_name(step, index), st.kind_of(step, index), p["of_bram_11"], st.CONTENT[step], [x["name"] for x in p["states"]], p["records"], p["writes"],
                              (step, index) == (17, 2)))
        self.assertEqual(json.loads(json.dumps(s)), s, "it is written out as it is")
        self.assertEqual(P.predict(M.design(), M.census(), M.table(), {"w0": M.base("w0")}, W.check_map(), {}, dict(FOUND, more=1), [(17, 0)])["the_search_found"], FOUND,
                         "of what was found, the place of each side and nothing else")

    def test_all_but_the_place_is_what_was_said_of_the_runs_of_bram_11(self):
        """The cells, the order of the writes, what the design reads after each, and where bit 5 shows: the same
        functions over the same frames, and the same answers."""
        was = bramw_predict.predict(M.design(), M.census(), M.table(), {c: M.base(c) for c in ("w0", "w19")}, W.check_map(), {}, [(13, 0), (13, 1), (13, 2), (14, 0), (14, 1)])["runs"]
        for (step, index), old in zip(MADE_UP, was):
            new = of(step, index)
            self.assertEqual([{k: v for k, v in w.items() if k != "the_place_of_its_memory"} for w in new["writes"]], old["writes"], (step, index))
            self.assertEqual((new["bit_5"], new["records"], new["states"], new["content"]), (old["bit_5"], old["records"], old["states"], old["content"]), (step, index))
            self.assertTrue(all("the_place_of_its_memory" in w for w in new["writes"]) and not any("the_place_of_its_memory" in w for w in old["writes"]))
        two, old_two = of(17, 2)["the_second_frame_of_a_stream"], was[2]["the_second_frame_of_a_stream"]
        self.assertEqual((two["said"], two["if_it_is_written"]["bit_5"]), ("not written", old_two["if_it_is_written"]["bit_5"]))
        self.assertEqual([{k: v for k, v in w.items() if k != "the_place_of_its_memory"} for w in two["if_it_is_written"]["writes"]], old_two["if_it_is_written"]["writes"])
        self.assertEqual([w["the_place_of_its_memory"] for w in two["if_it_is_written"]["writes"]], [w["the_place_of_its_memory"] for w in of(17, 2)["writes"]])

    def test_the_place_of_each_write(self):
        word, bit = GAP[K_ONE]
        for step, index in MADE_UP:
            p, r = plan(step, index), of(step, index)
            for e, (w, (n, _)) in enumerate(zip(r["writes"], p["schedule"])):
                c = p["cells"][n]
                s = st.stretch(M.design(), M.table(), c["half"], c["address"])
                self.assertEqual(w["the_place_of_its_memory"],
                                 {"side": s["side"], "bit_of_the_gap": K_ONE, "word": s["gap"][K_ONE] >> 5, "bit": s["gap"][K_ONE] & 31,
                                  "in_the_second_frame_of_its_stream": (step, index) == (17, 2) and e < 2, "sent": "other than it reads"}, (step, index, e))
        self.assertEqual({(w["the_place_of_its_memory"]["word"], w["the_place_of_its_memory"]["bit"]) for w in of(17, 0)["writes"]}, {(word, bit)})
        sides = {w["the_place_of_its_memory"]["side"] for w in of(14, 0)["writes"]}
        self.assertEqual(sides, {"low", "high"}, "the sample writes memories on both sides")
        own = of(14, 0, OWN)
        self.assertEqual({(w["the_place_of_its_memory"]["side"], w["the_place_of_its_memory"]["bit_of_the_gap"]) for w in own["writes"]}, {("low", K_ONE), ("high", K_ONE + 3)})
        self.assertEqual(said(OWN)["the_search_found"], OWN)
        self.assertEqual([{k: v for k, v in w.items() if k != "the_place_of_its_memory"} for w in own["writes"]],
                         [{k: v for k, v in w.items() if k != "the_place_of_its_memory"} for w in of(14, 0)["writes"]], "what the search found changes the place and nothing else")

    def test_a_clean_run_is_as_said(self):
        for step, index in MADE_UP:
            r, (_, v) = of(step, index), clean(step, index)
            b = v["bit_5"]
            self.assertEqual((v["verdict"], r["bit_5"]["shows_after_records"], r["bit_5"]["nothing_said_of_records"], b["shown_after_records"]),
                             ("PASS", b["said_to_show_after_records"], b["nothing_said_of_records"], r["bit_5"]["shows_after_records"]), (step, index))
            self.assertEqual(v["run"]["the_search_found"], said()["the_search_found"])

    def test_what_is_refused(self):
        check = P.check_word.Check(W.check_map())
        with self.assertRaisesRegex(ValueError, "the frames given were stored with the memories holding w19; the run has w0"):
            P.of_run(17, 0, M.design(), M.census(), M.table(), M.base("w19"), check, FOUND)
        with self.assertRaisesRegex(ValueError, "nothing is said beforehand of a run of BRAM.16 here"):
            P.of_run(16, 0, M.design(), M.census(), M.table(), M.base("w0"), check, FOUND)
        with self.assertRaisesRegex(ValueError, "there is no run 3 of BRAM.17"):
            P.predict(M.design(), M.census(), M.table(), {"w0": M.base("w0")}, W.check_map(), {}, FOUND, [(17, 3)])
        with self.assertRaisesRegex(ValueError, "BRAM.17 is planned over what the search made again \\(BRAM.18\\) found for each side"):
            P.of_run(17, 0, M.design(), M.census(), M.table(), M.base("w0"), check, {"low": K_ONE, "high": None})
        with self.assertRaises(KeyError):
            P.predict(M.design(), M.census(), M.table(), {"w0": M.base("w0")}, W.check_map(), {}, {"low": K_ONE}, [(17, 0)])
        self.assertEqual((P.STEPS, P.STORED.relative_to(ROOT).as_posix()), ((17, 14), "evidence/bramp_prediction/prediction.json"))


class Stored(unittest.TestCase):
    """Until the search is stored there is nothing to make it from; then it is what the program gives."""

    def test_what_is_stored_is_what_the_program_gives_or_nothing_is(self):
        # where no search is stored (here one is, since 2026-12-28): the program says in one line that nothing can be said
        r = subprocess.run([sys.executable, "-B", str(M.tree_where_no_search_is_stored() / "host" / "bramp_predict.py")], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stderr, len(r.stdout.splitlines()), r.stdout.startswith("REFUSED: nothing can be said from what is stored: ")), (2, "", 1, True))
        if not st.PLACES.is_file():
            self.assertFalse(P.STORED.exists(), "nothing is said of lists that cannot be made yet")
            with self.assertRaises(OSError):
                P.now()
            self.assertEqual(C.prediction_stands(lambda p: ""), "what is said beforehand of the lists with the places is not stored as a file that can be read "
                                                                 "(evidence/bramp_prediction/prediction.json)")
            return
        now = once("what is said of the board's runs with the places", P.now)
        stored = json.loads(P.STORED.read_text())
        self.assertEqual(stored, json.loads(json.dumps(now)))
        self.assertEqual(P.STORED.read_text(), json.dumps(now, indent=1) + "\n", "byte for byte what the command prints")
        self.assertEqual(([r["set"] for r in stored["runs"]], sum(len(r["writes"]) for r in stored["runs"]), stored["the_search_found"]),
                         ([st.set_name(s, k) for s in P.STEPS for k in range(st.RUNS[s])], 6 + 6 + 4 + 15 * 64, st.stored_places()))
        # and the note beside it names this file and the product it was made from, and counts what is in it
        readme = (P.STORED.parent / "README.md").read_text()
        self.assertIn(f"sha256 of `prediction.json`: `{hashlib.sha256(P.STORED.read_bytes()).hexdigest()}`", readme)
        self.assertEqual(stored["rests_on"]["the_search_sha256"], hashlib.sha256(st.PLACES.read_bytes()).hexdigest())
        self.assertIn(f"(`evidence/bram_18_17A6/places.json`, sha256 `{stored['rests_on']['the_search_sha256']}`)", readme)
        writes = [w for r in stored["runs"] for w in r["writes"]]
        self.assertEqual((len(stored["runs"]), len(writes), len({w["cell"]["name"] for w in writes}), sum(len(r["bit_5"]["shows_after_records"]) for r in stored["runs"]),
                          sum(len(r["bit_5"]["nothing_said_of_records"]) for r in stored["runs"]), sorted({(w["the_place_of_its_memory"]["bit_of_the_gap"], w["the_place_of_its_memory"]["bit"]) for w in writes}),
                          sorted({w["the_place_of_its_memory"]["word"] for w in writes}), {w["the_place_of_its_memory"]["sent"] for w in writes}),
                         (18, 976, 120, 6098, 0, [(1, 17)], [4, 14, 24, 34, 44, 55, 65, 75, 85, 95], {"other than it reads"}))
        for said in ("eighteen runs", "976 writes, of cells of 120 memories", "6,098 records", "bit 17 of word 4, 14, 24, 34, 44, 55, 65, 75, 85 or 95"):
            self.assertIn(said, readme)
        # "what is new against 2026-12-25 is the place, and nothing else": each run, held against what was stored then of the run of BRAM.13 or BRAM.14 that it makes again
        # (evidence/bramw_prediction_2026-12-25, of the lists of BRAM.11) — its names apart, the place beside each write, and no other line
        then = {r["set"]: r for r in json.loads((ROOT / "evidence" / "bramw_prediction_2026-12-25" / "prediction.json").read_text())["runs"]}

        def but_for_the_place(run: dict) -> dict:
            bare = lambda rows: [{k: v for k, v in w.items() if k != "the_place_of_its_memory"} for w in rows]    # noqa: E731
            out = {k: v for k, v in run.items() if k not in ("set", "kind", "as_built_for")}
            out["writes"] = bare(out["writes"])
            if "the_second_frame_of_a_stream" in out:
                second = dict(out["the_second_frame_of_a_stream"])
                second["if_it_is_written"] = dict(second["if_it_is_written"], writes=bare(second["if_it_is_written"]["writes"]))
                out["the_second_frame_of_a_stream"] = second
            return out
        for r in stored["runs"]:
            step, k = next((s, k) for s in P.STEPS for k in range(st.RUNS[s]) if st.set_name(s, k) == r["set"])
            was = then[f"bram_13_{k}" if step == st.THERE_AND_BACK else f"bram_14_{k:02d}"]
            self.assertEqual((r["as_built_for"], but_for_the_place(r)), (was["kind"], {k: v for k, v in was.items() if k not in ("set", "kind")}), r["set"])
            self.assertTrue(all("the_place_of_its_memory" in w for w in r["writes"]) and not any("the_place_of_its_memory" in w for w in was["writes"]), r["set"])
        self.assertEqual(sorted(set(then) - {f"bram_13_{k}" for k in range(3)} - {f"bram_14_{k:02d}" for k in range(15)}), ["bram_12_0", "bram_12_1"], "the two runs that write a frame back as read are not made again")

    def test_now_over_what_is_stored(self):
        """The program's own reading of what is stored, with a search's product put where it looks for one."""
        d = Path(scratch_dirs.mkdtemp(prefix="smbramppredict_"))
        (d / "places.json").write_text(json.dumps({"schema": "bram_18_places", "sides": {"low": {"place": 5}, "high": {"place": 5}}}))
        seen = {}

        def predict(design, census, table, bases, check_map, rests_on, places):
            seen.update(bases=sorted(bases), rests_on=rests_on, places=places, design=design.get("name"))
            return {"said": 1}
        with mock.patch.object(st, "PLACES", d / "places.json"), mock.patch.object(P, "predict", predict):
            self.assertEqual(P.now(), {"said": 1})
        self.assertEqual((seen["bases"], seen["places"], seen["design"], sorted(seen["rests_on"]), seen["rests_on"]["the_search_sha256"]),
                         (["w0", "w19"], {"low": 5, "high": 5}, "bram_b", ["check_word_sha256", "frames", "table_sha256", "the_search_sha256"],
                          hashlib.sha256((d / "places.json").read_bytes()).hexdigest()))
        self.assertEqual(seen["rests_on"]["frames"], {"w0": [f"evidence/bram_6_17A6/run0{k}" for k in range(3)], "w19": [f"evidence/bram_8_17A6/run0{k}" for k in range(3)]})
        (d / "places.json").write_text(json.dumps({"schema": "bram_18_places", "sides": {"low": {"place": 5}, "high": {"place": None}}}))
        with mock.patch.object(st, "PLACES", d / "places.json"), self.assertRaisesRegex(ValueError, "no list can be made for such a memory"):
            P.now()

    def test_the_command(self):
        out = io.StringIO()
        with mock.patch.object(P, "now", lambda: {"said": [1, 2]}), contextlib.redirect_stdout(out):
            self.assertEqual(P.main(), 0)
        self.assertEqual(out.getvalue(), '{\n "said": [\n  1,\n  2\n ]\n}\n')
        for error in (FileNotFoundError("no places.json"), ValueError("the search found no bit of the gap")):
            out = io.StringIO()
            with mock.patch.object(P, "now", mock.Mock(side_effect=error)), contextlib.redirect_stdout(out):
                self.assertEqual(P.main(), 2)
            self.assertEqual(out.getvalue().strip(), f"REFUSED: nothing can be said from what is stored: {error}")


class TheChainHoldsARunToIt(unittest.TestCase):
    def test_what_must_stand_before_a_run_of_the_steps_after_the_search(self):
        d = Path(scratch_dirs.mkdtemp(prefix="smbramppredict_"))
        path = d / "prediction.json"
        free, given = (lambda p: ""), (lambda: {"said": [1, 2]})
        named = C.s1a_run.named(path)
        self.assertEqual(C.prediction_stands(free, path, given), f"what is said beforehand of the lists with the places is not stored as a file that can be read ({named})")
        path.write_text("{")
        self.assertEqual(C.prediction_stands(free, path, given), f"what is said beforehand of the lists with the places is not stored as a file that can be read ({named})")
        path.write_text(json.dumps({"said": [1]}))
        self.assertEqual(C.prediction_stands(free, path, given), f"what is said beforehand ({named}) is not what host/bramp_predict.py gives now")
        path.write_text(json.dumps({"said": [1, 2]}))
        self.assertEqual(C.prediction_stands(free, path, given), "")
        self.assertEqual(C.prediction_stands(free, path, lambda: {"said": (1, 2)}), "", "as it is written out")
        asked = []
        self.assertEqual(C.prediction_stands(lambda p: asked.append(p) or "modified", path, given), f"what is said beforehand is not in git as it stands ({named}): modified")
        self.assertEqual(asked, [path])
        for error in (FileNotFoundError("no places.json"), ValueError("no list can be made for such a memory")):
            self.assertEqual(C.prediction_stands(free, path, mock.Mock(side_effect=error)), f"what is said beforehand cannot be made again from what is stored: {error}")
        import inspect
        default = inspect.signature(C.before).parameters["prediction_stands"].default
        self.assertIs(default, C.prediction_stands, "a run of BRAM.17 or BRAM.14 is held to it, and not to what was said of the lists of BRAM.11")
        self.assertEqual((inspect.signature(C.prediction_stands).parameters["path"].default, inspect.signature(C.prediction_stands).parameters["now"].default), (P.STORED, P.now))


if __name__ == "__main__":
    unittest.main()
