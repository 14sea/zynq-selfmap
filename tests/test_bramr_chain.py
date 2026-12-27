"""The chain of BRAM.18, the search made again — docs/bram_plan.md, sections 60 to 62: the taking of its two runs, what
is held of a taken run, what halts the step, what it leaves, and the word it gives the chains of BRAM.17 and BRAM.14
before a run of theirs is sent.

The runs here are of the made-up device of tests/bramp_made_up.py, made on the pretend board as the experiment's two
were made and then given what the board showed and the twin has not — the first bit of the gap reading in the frame
after as well (tests/bramr_made_up.py, run_with). What `git show` gives of the experiment's branch is a table here: no
test asks the repository for that branch, and none needs it."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramp_chain  # noqa: E402
import bramp_states as st  # noqa: E402
import bramr_chain as C  # noqa: E402
import bramr_made_up as X  # noqa: E402
import bramr_states as R  # noqa: E402
import s1a_run  # noqa: E402
import scratch_dirs  # noqa: E402
import status_seen  # noqa: E402
from bramp_made_up import K_ONE  # noqa: E402

FREE = lambda path: ""                                    # noqa: E731 — the directories here are in no repository: said to be committed, unless a test asks
REAL = C.TAKEN                                            # the two runs the step takes: the tests put the made-up device's in their place
K = K_ONE
SHOWN = "as the board showed"


def built() -> list[dict]:
    return [X.the_set(k) for k in (0, 1)]


def branch(whats: tuple = (SHOWN, SHOWN), models: tuple = ("as found", "as found")) -> dict:
    """What the two commits of the experiment's branch hold, by (commit, path): a run of each side, its verdict as it
    was written when the run ended, and the image."""
    files: dict = {}
    for k, t in enumerate(REAL):
        src = X.run_with(k, whats[k], models[k])
        for name, where in C.sources(k).items():
            files[t["commit"], where] = (src / ("verdict.json" if name == C.THEIR_VERDICT else name)).read_bytes()
        files[t["commit"], f"{C.EXPERIMENT}/{C.KEPT_IMAGE}"] = s1a_run.IMAGE.read_bytes()
    return files


def show_of(files: dict):
    def show(commit: str, path: str) -> bytes:
        if (commit, path) not in files:
            raise ValueError(f"{path} of the commit {commit[:7]} cannot be had")
        return files[commit, path]
    return show


def pinned(files: dict) -> tuple:
    return tuple(dict(t, result_sha256=hashlib.sha256(files[t["commit"], f"{t['from']}/result.bin"]).hexdigest()) for t in REAL)


def tree(root: Path) -> dict:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


class TheStep(unittest.TestCase):
    def setUp(self) -> None:
        X.the_set(0)
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchainbramr_")) / "chain"
        self.files = branch()
        self.pin(self.files)

    def pin(self, files: dict) -> None:
        p = mock.patch.object(C, "TAKEN", pinned(files))
        p.start()
        self.addCleanup(p.stop)

    def take(self, files: dict | None = None, root: Path | None = None) -> str:
        return C.take(self.root if root is None else root, built(), show_of(self.files if files is None else files))

    def leave(self, say=lambda *_: None) -> dict:
        return C.leave(self.root, built(), X.known(), say)

    def assess(self) -> dict:
        return C.assess(self.root, built(), X.known())

    def taken(self, whats: tuple = (SHOWN, SHOWN), models: tuple = ("as found", "as found")) -> dict:
        if (whats, models) != ((SHOWN, SHOWN), ("as found", "as found")):
            self.files = branch(whats, models)
            self.pin(self.files)
        self.assertEqual(self.take(), "")
        return self.leave()

    def held(self, k: int) -> tuple[Path, dict, dict]:
        """What read_run is given of run k."""
        return self.root / f"run{k:02d}", s1a_run.with_cor1(R.set_name(k), built()[k], X.known()), C.declared(self.root, built()[0])

    def judge_says(self, k: int, change) -> None:
        """The judge saying something else of run k from here on, and the verdict stored beside the run with it."""
        real = C.judged

        def judged(d, kk, exp, known):
            v = real(d, kk, exp, known)
            return json.loads(json.dumps(change(v))) if kk == k else v
        p = mock.patch.object(C, "judged", judged)
        p.start()
        self.addCleanup(p.stop)
        d, exp, _ = self.held(k)
        (d / C.OUR_VERDICT).write_text(json.dumps(judged(d, k, exp, X.known()), indent=1) + "\n")

    # ------------------------------------------------------------------------------------------ what it takes, and the taking
    def test_what_this_step_takes(self):
        self.assertEqual(REAL, ({"side": "low", "commit": "e9359a6450e3ed0b61c96b63712782dc570f626c", "from": "evidence/bram_16r_17A6/run_low",
                                 "result_sha256": "abd91d3a3f790293a48f4abcf853df83dc598684e8552215474f89725d40986e"},
                                {"side": "high", "commit": "2e0312644e17a8ad99cd02fd8bead52c5017040a", "from": "evidence/bram_16r_17A6/run_high",
                                 "result_sha256": "2415924fcc6eff6a4e432db82b31c92f2bd89b31b2495ffb301d5f04378ca11e"}))
        self.assertEqual((C.STEP, C.BRANCH, C.EXPERIMENT, C.KEPT_IMAGE, C.TAKEN_FILE, C.THEIR_VERDICT, C.OUR_VERDICT, C.PRODUCT, C.MADE_AS),
                         (18, "exp/bram-gap", "evidence/bram_16r_17A6", "prober.bin", "taken.json", "verdict_of_the_experiment.json", "verdict.json", "places.json", ("bram_16_0", "bram_16_1")))
        self.assertEqual(C.FILES, ("result.bin", "run.json", "console.log", "header.bin", "list.bin", "acc.bin", "wblk.bin"))
        self.assertEqual((C.DIR, C.DIR / C.PRODUCT, bramp_chain.DIRS[18]), (ROOT / "evidence" / "bram_18_17A6", st.PLACES, C.DIR))
        self.assertEqual(C.sources(1), {**{name: f"evidence/bram_16r_17A6/run_high/{name}" for name in C.FILES},
                                        "verdict_of_the_experiment.json": "evidence/bram_16r_17A6/run_high/verdict.json"})
        self.assertEqual((C.kept_name(0), C.kept_name(1), [side["side"] for side in REAL]), ("expected_bram_18_0.json", "expected_bram_18_1.json", list(R.SIDES)))

    def test_it_has_no_way_to_a_board(self):
        """The step takes its runs and makes none: its program has no runner, no word to go, and opens no port."""
        text = (ROOT / "host" / "bramr_chain.py").read_text()
        for word in ("--go", "board_runner", "execute(", "serial", "Console", "drive("):
            self.assertNotIn(word, text.split('"""', 2)[2], word)
        self.assertFalse(any(hasattr(C, name) for name in ("drive", "board_runner", "refusal", "ready", "came_up_fresh")))
        with mock.patch.object(sys, "argv", ["bramr_chain.py", "--go"]), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            C.main()

    def test_before_anything_is_taken(self):
        a = self.assess()
        self.assertEqual(a, {"step": "bram_18", "runs_planned": 2, "runs": [], "set_aside": [], "state": "go on", "next": "the two runs are to be taken (--take)"})
        self.assertEqual(C.stands(self.root, a, X.known(), FREE), "BRAM.18 is go on, not complete, when its stored runs are taken again")
        self.assertFalse(self.root.exists(), "looking writes nothing")
        self.root.mkdir(parents=True)
        self.assertEqual(self.assess()["state"], "go on", "a directory that holds nothing is as none")

    def test_the_taking(self):
        self.assertEqual(self.take(), "")
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["expected_bram_18_0.json", "expected_bram_18_1.json", "prober.bin", "run00", "run01", "taken.json"])
        said = json.loads((self.root / "taken.json").read_text())
        self.assertEqual({k: v for k, v in said.items() if k not in ("image", "runs")}, {"schema": "bram_18_taken", "schema_version": 1, "branch": "exp/bram-gap", "what": C.HOW})
        image = s1a_run.IMAGE.read_bytes()
        self.assertEqual(((self.root / "prober.bin").read_bytes(), said["image"]), (image, {"file": "prober.bin", "commit": REAL[0]["commit"], "from": "evidence/bram_16r_17A6/prober.bin",
                                                                                           "bytes": len(image), "sha256": hashlib.sha256(image).hexdigest()}))
        for k, t in enumerate(REAL):
            d, run = self.root / f"run{k:02d}", said["runs"][k]
            self.assertEqual(sorted(p.name for p in d.iterdir()), sorted(C.FILES + (C.THEIR_VERDICT,)), "every file of a run, the experiment's verdict under a name of its own, and no verdict of the step yet")
            self.assertEqual({k_: v for k_, v in run.items() if k_ != "files"}, {"dir": f"run{k:02d}", "side": t["side"], "commit": t["commit"], "from": t["from"]})
            for name, where in C.sources(k).items():
                data = self.files[t["commit"], where]
                self.assertEqual(((d / name).read_bytes(), run["files"][name]), (data, {"from": where, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}), name)
            self.assertEqual(sorted(run["files"]), sorted(C.sources(k)))
            self.assertEqual(json.loads((self.root / C.kept_name(k)).read_text()), built()[k], "the step's own set is kept beside the runs")
        self.assertEqual(C.taken_stands(self.root), [])
        # nothing is taken into a directory that holds anything, and nothing of it is changed
        was = tree(self.root)
        self.assertEqual(self.take(), f"{self.root} holds something already: nothing is taken into it")
        self.assertEqual(tree(self.root), was)
        for holds in ("a file", "a link"):
            other = self.root.parent / holds.replace(" ", "_")
            other.write_text("x") if holds == "a file" else other.symlink_to(self.root.parent / "nowhere")
            self.assertEqual(self.take(root=other), f"{other} holds something already: nothing is taken into it", holds)
        empty = self.root.parent / "empty"
        empty.mkdir()
        self.assertEqual((self.take(root=empty), tree(empty)), ("", was), "a directory that holds nothing is taken into")
        nothing = mock.Mock(side_effect=AssertionError("a file was asked for"))      # a directory of the repository is named as the repository names it — and is asked nothing
        self.assertEqual((C.take(ROOT / "evidence" / "bram_7_17A6", built(), nothing), nothing.call_count), ("evidence/bram_7_17A6 holds something already: nothing is taken into it", 0))

    def test_nothing_is_taken_where_it_cannot_all_be_had(self):
        t = REAL[1]
        for name, files, why in (
                ("a file of a run is not in its commit", {k: v for k, v in self.files.items() if k != (t["commit"], f"{t['from']}/acc.bin")},
                 "evidence/bram_16r_17A6/run_high/acc.bin of the commit 2e03126 cannot be had"),
                ("the experiment's verdict is not there", {k: v for k, v in self.files.items() if k != (REAL[0]["commit"], f"{REAL[0]['from']}/verdict.json")},
                 "evidence/bram_16r_17A6/run_low/verdict.json of the commit e9359a6 cannot be had"),
                ("the image is not in the second commit", {k: v for k, v in self.files.items() if k != (t["commit"], "evidence/bram_16r_17A6/prober.bin")},
                 "evidence/bram_16r_17A6/prober.bin of the commit 2e03126 cannot be had"),
                ("the result of the high side is another", {**self.files, (t["commit"], f"{t['from']}/result.bin"): self.files[REAL[0]["commit"], f"{REAL[0]['from']}/result.bin"]},
                 "the result of the high side in the commit 2e03126 is not the one this step takes"),
                ("the result of the low side is a byte longer", {**self.files, (REAL[0]["commit"], f"{REAL[0]['from']}/result.bin"): self.files[REAL[0]["commit"], f"{REAL[0]['from']}/result.bin"] + b"\0"},
                 "the result of the low side in the commit e9359a6 is not the one this step takes"),
                ("the two commits hold two images", {**self.files, (t["commit"], "evidence/bram_16r_17A6/prober.bin"): s1a_run.IMAGE.read_bytes() + b"\0"},
                 "the image kept beside the two runs is not one image")):
            self.assertEqual((self.take(files), self.root.exists()), (why, False), name)
        with mock.patch.object(C, "TAKEN", REAL):
            self.assertEqual((self.take(), self.root.exists()), ("the result of the low side in the commit e9359a6 is not the one this step takes", False),
                             "the runs of the made-up device are not the two this step takes")

    def test_what_git_gives(self):
        """A file as a commit holds it, byte for byte; and why it cannot be had."""
        repo = Path(scratch_dirs.mkdtemp(prefix="smgitbramr_"))
        git = lambda *words: subprocess.run(["git", "-c", "user.name=a test", "-c", "user.email=test@example.invalid", *words], cwd=repo, check=True, capture_output=True).stdout  # noqa: E731
        data = bytes(range(256)) * 3 + b"\r\n\0"
        (repo / "dir").mkdir()
        (repo / "dir" / "a.bin").write_bytes(data)
        git("init", "-q")
        git("add", "dir/a.bin")
        git("commit", "-q", "-m", "one file")
        commit = git("rev-parse", "HEAD").decode().strip()
        (repo / "dir" / "a.bin").write_bytes(b"changed since")
        with mock.patch.object(C, "ROOT", repo):
            self.assertEqual(C.git_show(commit, "dir/a.bin"), data, "as the commit holds it, not as the file is now")
            for no_commit, path in ((commit, "dir/none"), ("0" * 40, "dir/a.bin")):
                with self.assertRaisesRegex(ValueError, f"{path} of the commit {no_commit[:7]} cannot be had from this repository \\(the branch exp/bram-gap is not in it\\?\\)"):
                    C.git_show(no_commit, path)

    # ------------------------------------------------------------------------------------------ what it leaves
    def test_what_it_leaves(self):
        said: list[str] = []
        self.assertEqual(self.take(), "")
        a = self.leave(said.append)
        self.assertEqual((a["state"], [r["decision"] for r in a["runs"]], [r["problems"] for r in a["runs"]], a["set_aside"]), ("complete", ["go on", "complete"], [[], []], []))
        self.assertEqual(said, [f"run00: 65 write(s), after 65 of them the design read what the frames say, bit 5 as said, the low side: a cell kept its write with bit(s) [{K}] of the gap — go on",
                                f"run01: 65 write(s), after 65 of them the design read what the frames say, bit 5 as said, the high side: a cell kept its write with bit(s) [{K}] of the gap — complete"])
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["chain.json", "expected_bram_18_0.json", "expected_bram_18_1.json", "places.json", "prober.bin", "run00", "run01", "taken.json"])
        known = X.known()
        for k in (0, 1):
            d, exp, _ = self.held(k)
            self.assertEqual(json.loads((d / "verdict.json").read_text()), C.judged(d, k, exp, known), "the step's own verdict of each result, written beside it")
            r = a["runs"][k]
            self.assertEqual((r["dir"], r["run"], r["set"], r["made_as"], r["judge"], r["writes"], r["lines"], r["lines_that_hold"], r["bit_5"], r["status_bits_other_than_bit_5"]),
                             (f"run{k:02d}", k, f"bram_18_{k}", f"bram_16_{k}", "PASS", 65, 65, 65, {"as_said": True, "shown_after": r["bit_5"]["shown_after"], "nothing_said_of": 0}, []))
            self.assertEqual(r["result_sha256"], hashlib.sha256((d / "result.bin").read_bytes()).hexdigest())
        self.assertEqual(json.loads((self.root / "chain.json").read_text()), json.loads(json.dumps(C.brief(a))))
        self.assertNotIn('"_table"', (self.root / "chain.json").read_text())
        self.assertEqual(a["made_with"]["image_from"], "kept with the runs")
        # the product
        t = json.loads((self.root / "places.json").read_text())
        self.assertEqual(t, json.loads(json.dumps(C.product(a, known))))
        self.assertEqual((t["schema"], t["schema_version"], t["label"], t["design"], t["content"], t["what"], t["not_said"], t["how_the_runs_were_made"]),
                         ("bram_18_places", 1, "half-open", "bram_b", "w0", C.WHAT, C.NOT_SAID, C.HOW))
        self.assertEqual(sorted(t), sorted(["schema", "schema_version", "label", "design", "content", "what", "not_said", "how_the_runs_were_made", "sides", "runs", "entries"]))
        for k, side in enumerate(R.SIDES):
            found = json.loads((self.root / f"run{k:02d}" / "verdict.json").read_text())["search"]
            self.assertEqual(t["sides"][side], {"place": K, "kept_with": [K], "bits_of_the_gap": 32, "bits_of_the_gap_that_read_one": [K], "said_beforehand": R.said_beforehand(X.plan(k)),
                                                "as_said": True, "the_cell_stands_turned_over_at_the_end": False, "every_write_that_turned_the_cell_over_counted": True,
                                                "bits_that_keep_what_they_are_sent": X.but(K), "bits_that_show_in_the_frame_after": [0]}, side)
            self.assertEqual((found["kept_with"], found["as_a_side_of_the_search_s_product"]["place"], X.second(k, s1a_run.s4_judge.load(self.root / f"run{k:02d}" / "result.bin"))["place"]),
                             ([K], K, K), "the place is the judge's, and the second reader's of the same words")
        self.assertEqual(sorted(t["sides"]), ["high", "low"])
        self.assertEqual(t["runs"], [{"dir": f"run{k:02d}", "set": f"bram_18_{k}", "made_as": f"bram_16_{k}",
                                      "taken_from": {"branch": "exp/bram-gap", "commit": REAL[k]["commit"], "directory": REAL[k]["from"]},
                                      "written": json.loads((self.root / f"run{k:02d}" / "verdict.json").read_text())["run"]["written"],
                                      "result_sha256": hashlib.sha256((self.root / f"run{k:02d}" / "result.bin").read_bytes()).hexdigest()} for k in (0, 1)])
        self.assertEqual(t["entries"], [dict(row, run=f"run{k:02d}", side=R.SIDES[k]) for k in (0, 1) for row in json.loads((self.root / f"run{k:02d}" / "verdict.json").read_text())["table"]])
        self.assertEqual((len(t["entries"]), st.places_from(t)), (130, {"low": K, "high": K}), "and the lists of the two steps after the search take it")
        # whether it stands
        self.assertEqual(C.stands(self.root, a, known, FREE), "")
        self.assertEqual(C.stands(self.root, a, known, lambda path: f"{path.name} is not committed"), "chain is not committed")
        (self.root / "places.json").write_text(json.dumps(dict(t, sides=dict(t["sides"], high=dict(t["sides"]["high"], place=K + 1)))))
        self.assertEqual(C.stands(self.root, a, known, FREE), "places.json of BRAM.18 is not what its stored runs give when they are taken again")
        (self.root / "places.json").write_text("{")
        self.assertEqual(C.stands(self.root, a, known, FREE), "places.json of BRAM.18 is not there as a file that can be read")
        (self.root / "places.json").unlink()
        self.assertEqual(C.stands(self.root, a, known, FREE), "places.json of BRAM.18 is not there as a file that can be read")
        was = tree(self.root)
        self.assertEqual(self.assess(), a, "looking again gives the same")
        self.assertEqual(tree(self.root), was, "and writes nothing")
        self.leave()
        self.assertEqual(json.loads((self.root / "places.json").read_text()), t, "what it leaves is written again from the runs")
        # a verdict that is there is not written again; where the step is then not complete its product is taken away
        (self.root / "run01" / "verdict.json").write_text("{}\n")
        said = []
        a = self.leave(said.append)
        self.assertEqual((a["state"], a["why"], (self.root / "places.json").exists(), (self.root / "run01" / "verdict.json").read_text()),
                         ("halted", ["run01: the verdict stored beside the result is not what the judge says of the stored result"], False, "{}\n"))
        self.assertIn("places.json taken away: the step is not complete as it is stored now", said)
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["state"], "halted")
        self.assertEqual(C.stands(self.root, a, known, FREE), "BRAM.18 is halted, not complete, when its stored runs are taken again: " + a["why"][0])
        self.assertEqual(said[-1], f"run01: 65 write(s), after 65 of them the design read what the frames say, bit 5 as said, the high side: a cell kept its write with bit(s) [{K}] of the gap — halt")

    def test_what_is_stored_must_be_what_was_taken(self):
        a = self.taken()
        self.assertEqual(a["state"], "complete")
        was = tree(self.root)

        def halts(why: list[str], change, name: str = "") -> None:
            change()
            got = self.assess()
            self.assertEqual((got["state"], got["why"], got["runs"]), ("halted", why, []), name)
            shutil.rmtree(self.root)
            for rel, data in was.items():
                (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
                (self.root / rel).write_bytes(data)
            self.assertEqual(self.assess()["state"], "complete", name)

        said = json.loads(was["taken.json"])
        put = lambda **change: (self.root / "taken.json").write_text(json.dumps(dict(said, **change)))      # noqa: E731
        run = lambda k, **change: [dict(r, **change) if i == k else r for i, r in enumerate(said["runs"])]   # noqa: E731
        no_record = ["taken.json is not there as a file that can be read: what the runs were taken from is not said"]
        halts(no_record, lambda: (self.root / "taken.json").unlink())
        halts(no_record, lambda: (self.root / "taken.json").write_text("{"))
        not_this = ["taken.json is not the record of this step's taking"]
        halts(not_this, lambda: (self.root / "taken.json").write_text("[]"))
        halts(not_this, lambda: put(schema="bram_16_taken"))
        halts(not_this, lambda: put(branch="main"))
        halts(not_this, lambda: put(runs={}))
        not_the_two = ["taken.json does not name the two runs this step takes, each from the commit that stored it as it came"]
        halts(not_the_two, lambda: put(runs=said["runs"][:1]))
        halts(not_the_two, lambda: put(runs=said["runs"][::-1]))
        halts(not_the_two, lambda: put(runs=run(1, commit=REAL[0]["commit"])), "the high side from the commit that stored the low side")
        halts(not_the_two, lambda: put(runs=run(0, side="high")))
        halts(not_the_two, lambda: put(runs=run(0, **{"from": "evidence/bram_16r_17A6/run_high"})))
        halts(not_the_two, lambda: put(runs=run(1, dir="run00")))
        halts(not_the_two, lambda: put(runs=[said["runs"][0], "run01"]))
        files = said["runs"][0]["files"]
        halts(["run00: taken.json does not name the files of a run, each from its place in the run's commit"], lambda: put(runs=run(0, files={n: v for n, v in files.items() if n != "acc.bin"})))
        halts(["run00: taken.json does not name the files of a run, each from its place in the run's commit"],
              lambda: put(runs=run(0, files=dict(files, **{"list.bin": dict(files["list.bin"], **{"from": "evidence/bram_16r_17A6/run_high/list.bin"})}))))
        halts(["run01: taken.json does not name the files of a run, each from its place in the run's commit"], lambda: put(runs=run(1, files=None)))
        other = hashlib.sha256(b"another").hexdigest()
        halts(["run00/result.bin is not the file that was taken", "run00: the result taken.json names is not the one this step takes"],
              lambda: put(runs=run(0, files=dict(files, **{"result.bin": dict(files["result.bin"], sha256=other)}))))
        # every file is the one taken.json names: its length and its sha256
        for name in C.FILES + (C.THEIR_VERDICT,):
            data = was[f"run01/{name}"]
            halts([f"run01/{name} is not the file that was taken"], lambda: (self.root / "run01" / name).write_bytes(data[:-1] + bytes([data[-1] ^ 1])), name)   # noqa: B023
            halts([f"run01/{name} is not there"], lambda: (self.root / "run01" / name).unlink(), name)                                                          # noqa: B023
        halts(["run00/list.bin is not the file that was taken"], lambda: (self.root / "run00" / "list.bin").write_bytes(was["run00/list.bin"] + b"\0"))
        halts(["run00/list.bin is not the file that was taken"], lambda: put(runs=run(0, files=dict(files, **{"list.bin": dict(files["list.bin"], bytes=files["list.bin"]["bytes"] + 1)}))))
        halts(["run00: taken.json does not name the files of a run, each from its place in the run's commit"], lambda: put(runs=run(0, files=dict(files, **{"list.bin": "taken"}))))
        halts(["the image (prober.bin) is not the file that was taken"], lambda: (self.root / "prober.bin").write_bytes(was["prober.bin"] + b"\0"))
        halts(["the image (prober.bin) is not there"], lambda: (self.root / "prober.bin").unlink())
        halts(["the image (prober.bin) is not the file that was taken"], lambda: put(image=None))
        halts(["run00: beside the files taken and the step's verdict lies what is neither: ['look.json']"], lambda: (self.root / "run00" / "look.json").write_text("{}"))
        # the directories of the runs; the sets kept with them
        halts(["the run directories are not run00 and run01, each a directory: ['run00']"], lambda: shutil.rmtree(self.root / "run01"))
        halts(["the run directories are not run00 and run01, each a directory: ['run00', 'run01', 'run02']"], lambda: shutil.copytree(self.root / "run01", self.root / "run02"))
        halts(["the run directories are not run00 and run01, each a directory: ['run00', 'run01', 'run02']"], lambda: (self.root / "run02").write_text("no directory"))
        halts(["the set the step holds the run to is not kept beside the runs (expected_bram_18_1.json)"], lambda: (self.root / "expected_bram_18_1.json").unlink())
        halts(["the set kept with the runs (expected_bram_18_0.json) is not the set the build writes now, in more than which image it is"],
              lambda: (self.root / "expected_bram_18_0.json").write_text(json.dumps(dict(built()[0], records=1))))
        halts(["the image kept with the runs is not the image the set declares"],
              lambda: [(self.root / C.kept_name(k)).write_text(json.dumps(dict(built()[k], image_sha256="0" * 64))) for k in (0, 1)])
        halts(["the sets kept with the runs do not name one image"], lambda: (self.root / C.kept_name(1)).write_text(json.dumps(dict(built()[1], image_sha256="0" * 64))))
        # what is set aside is told, and halts nothing; a file beside the runs is nothing to the step
        (self.root / "notes").mkdir()
        (self.root / "README.md").write_text("what this directory is\n")
        self.assertEqual((self.assess()["state"], self.assess()["set_aside"]), ("complete", ["notes"]))

    # ------------------------------------------------------------------------------------------ what is held of a taken run
    def test_what_is_held_of_a_taken_run(self):
        self.taken()
        known = X.known()
        d, exp, held = self.held(0)
        self.assertEqual(held["problems"], [])
        good = C.read_run(d, 0, exp, known, held)
        self.assertEqual((good["problems"], good["judge"], good["made_as"]), ([], "PASS", "bram_16_0"))
        record = (d / "run.json").read_text()
        rec = json.loads(record)

        def with_record(change, *why: str, only: bool = True) -> None:
            new = change(json.loads(record)) if callable(change) else change
            (d / "run.json").write_text(new if isinstance(new, str) else json.dumps(new))
            got = C.read_run(d, 0, exp, known, held)["problems"]
            (d / "run.json").write_text(record)
            self.assertEqual(got, list(why)) if only else self.assertEqual([w for w in why if w not in got], [], got)

        (d / "run.json").unlink()
        self.assertEqual(C.read_run(d, 0, exp, known, held)["problems"], ["there is no run record"])
        with_record("{", "there is no run record")
        with_record("[]", "the run record is not a record")
        # the two things that are other than in a run a chain made
        self.assertEqual((rec["stage"], rec["result_layout"], rec["verdict"], rec["judge"]), ("bram_16_0", "bram_16_0", "PASS", "PASS"))
        with_record(lambda r: dict(r, stage="bram_18_0"), "the run record is of stage bram_18_0 with a result laid out as bram_16_0: a run of this side was made in the place of bram_16_0")
        with_record(lambda r: dict(r, result_layout="bram_18_0"), "the run record is of stage bram_16_0 with a result laid out as bram_18_0: a run of this side was made in the place of bram_16_0")
        with_record(lambda r: dict(r, stage="bram_16_1", result_layout="bram_16_1"),
                    "the run record is of stage bram_16_1 with a result laid out as bram_16_1: a run of this side was made in the place of bram_16_0")
        with_record(lambda r: {k: v for k, v in r.items() if k != "stage"}, "the run record is of stage None with a result laid out as bram_16_0: a run of this side was made in the place of bram_16_0")
        with_record(lambda r: dict(r, verdict="FAIL", problems=["the board's checksum is not the host's"]), "the run script's verdict is FAIL: [\"the board's checksum is not the host's\"]")
        with_record(lambda r: {k: v for k, v in r.items() if k != "verdict"}, "the run script's verdict is None: []")
        # what a chain of the write side holds of a run it made
        with_record(lambda r: dict(r, restart="data abort"), "a reply showed an exception or a restart: data abort")
        with_record(lambda r: dict(r, went=False), "the prober was not started")
        with_record(lambda r: dict(r, stop="the card's copy could not be read back"), "the run script stopped: the card's copy could not be read back")
        with_record(lambda r: dict(r, card_verified=False), "the card copy was not verified")
        with_record(lambda r: dict(r, steps=[s for s in r["steps"] if s.get("cmd") != bramp_chain.L2_CMD]), "the run record does not show the L2 cache's control word read whole before the start")
        with_record(lambda r: dict(r, steps=[dict(s, reply=s["reply"].replace("00000000", "00000001", 1)) if s.get("cmd") == bramp_chain.L2_CMD else s for s in r["steps"]]),
                    "the run record shows the L2 cache on before the start (its control word read 0x00000001)")
        with_record(lambda r: dict(r, cor1={"word": "00000001"}), f"the run record says the run was given 00000001 for COR1; the set in force has {exp['params'][s1a_run.P_COR1]}")
        with_record(lambda r: dict(r, steps="none"), "the run record has no list of steps", "the run record does not show the L2 cache's control word read whole before the start")
        with_record(lambda r: dict(r, board_crc32="00000000"), "the stored result is not the one whose checksum the board gave")
        # the lists and the block beside the run are the set's
        block = (d / "wblk.bin").read_bytes()
        (d / "wblk.bin").write_bytes(block[:-1] + bytes([block[-1] ^ 1]))
        self.assertEqual(C.read_run(d, 0, exp, known, held)["problems"], ["the write block kept beside the run is not the block planned for it"])
        (d / "wblk.bin").write_bytes(block)
        other, _, _ = self.held(1)
        self.assertNotEqual(C.read_run(other, 0, exp, known, held)["problems"], [], "the run of the high side is not held as the run of the low side")
        self.assertIn("the run record is of stage bram_16_1 with a result laid out as bram_16_1: a run of this side was made in the place of bram_16_0", C.read_run(other, 0, exp, known, held)["problems"])
        # the result
        raw = (d / "result.bin").read_bytes()
        (d / "result.bin").unlink()
        self.assertEqual(C.read_run(d, 0, exp, known, held)["problems"], ["there is no stored result"])
        for changed in (raw + b"\0", raw[:-4], raw[:-1] + bytes([raw[-1] ^ 1])):
            (d / "result.bin").write_bytes(changed)
            self.assertEqual(C.read_run(d, 0, exp, known, held)["problems"], ["the stored result is not the one whose checksum the board gave"])
        (d / "result.bin").write_bytes(raw)
        with mock.patch.object(C, "TAKEN", (dict(C.TAKEN[0], result_sha256=C.TAKEN[1]["result_sha256"]), C.TAKEN[1])):
            got = C.read_run(d, 0, exp, known, held)
            self.assertEqual((got["problems"], "judge" in got), (["the stored result is not the one this step takes"], False), "it is not judged")
        # the judge, and the verdict beside the result
        with mock.patch.object(C, "judged", mock.Mock(side_effect=IndexError("list index out of range"))):
            self.assertEqual(C.read_run(d, 0, exp, known, held)["problems"], ["the judge could not judge the stored result: IndexError: list index out of range"])
        verdict = (d / "verdict.json").read_text()
        for stored in (None, "{", json.dumps(dict(json.loads(verdict), verdict="FAIL"))):
            (d / "verdict.json").unlink() if stored is None else (d / "verdict.json").write_text(stored)
            self.assertEqual(C.read_run(d, 0, exp, known, held)["problems"], ["the verdict stored beside the result is not what the judge says of the stored result"])
            (d / "verdict.json").write_text(verdict)
        self.judge_says(0, lambda v: dict(v, verdict="FAIL", problems=["one", "two", "three", "four"]))
        self.assertEqual(C.read_run(d, 0, exp, known, held)["problems"], ["the judge says FAIL: ['one', 'two', 'three']"])
        self.assertEqual(self.assess()["why"], ["run00: the judge says FAIL: ['one', 'two', 'three']", "run00: the run directories after it were not looked at: ['run01']"])

    # ------------------------------------------------------------------------------------------ passing runs that halt the step
    def halted(self, k: int, change, *why: str) -> dict:
        self.judge_says(k, change)
        a = self.assess()
        after = [] if k else ["run00: the run directories after it were not looked at: ['run01']"]
        self.assertEqual((a["state"], a["why"], a["runs"][k]["judge"], a["runs"][k]["decision"], "closing" in a), ("halted", [f"run{k:02d}: {w}" for w in why] + after, "PASS", "halt", False))
        return a

    def test_a_passing_run_whose_design_did_not_read_what_the_frames_say(self):
        self.taken()
        self.halted(1, lambda v: dict(v, table=[dict(row, the_design_agrees=row["write"] not in (7, 9)) for row in v["table"]]),
                    "A PASSING RUN, and after 2 of its 65 writes the design did not read what the frames say")

    def test_a_passing_run_with_no_line(self):
        self.taken()
        a = self.halted(0, lambda v: dict(v, table=[]), "A PASSING RUN, and after 0 of its 0 writes the design did not read what the frames say")
        self.assertEqual((a["runs"][0]["lines"], a["runs"][0]["writes"]), (0, 0))

    def test_a_passing_run_that_is_not_the_step_s_run(self):
        self.taken()
        self.halted(0, lambda v: dict(v, run=dict(v["run"], run=1)), "the result is of run 1 of BRAM.18: not the run the step has here")

    def test_a_passing_run_of_another_step(self):
        self.taken()
        self.halted(1, lambda v: dict(v, run=dict(v["run"], step="BRAM.16")), "the result is of run 1 of BRAM.16: not the run the step has here")

    def test_a_passing_run_and_the_status(self):
        self.taken()
        bit = next(b for b in range(32) if not (status_seen.ERR_MASK | status_seen.USUAL) >> b & 1 and b != 5)
        a = self.halted(0, lambda v: dict(v, header=dict(v["header"], int_sts_final=f"{int(v['header']['int_sts_final'], 16) | 1 << bit:08x}")),
                        f"A PASSING RUN, and bit(s) [{bit}] of the status showed in it: outside the error mask, not in the status of any clean run so far, and not bit 5")
        self.assertEqual(a["runs"][0]["status_bits_other_than_bit_5"], [bit])

    def test_a_passing_run_and_bit_5(self):
        self.taken()
        self.halted(1, lambda v: dict(v, bit_5=dict(v["bit_5"], as_the_frames_read_say=False)),
                    "A PASSING RUN, and bit 5 of the status is not as the map of the check bits says of the frames each record read")

    def test_a_passing_run_of_which_the_map_of_the_check_bits_says_nothing(self):
        self.taken()
        self.halted(0, lambda v: dict(v, bit_5=dict(v["bit_5"], by_the_frames_read=dict(v["bit_5"]["by_the_frames_read"], nothing_said_of=[3, 4]))),
                    "A PASSING RUN, and nothing could be said of bit 5 after 2 of its records: the map of the check bits has no word for a place of a frame read")

    def test_a_passing_run_whose_registers_are_not_those_of_run_0(self):
        for reg in ("STAT", "COR0"):
            self.root = self.root.parent / reg
            a = self.taken()
            was = a["runs"][0]["registers"][reg]
            other = f"{int(was, 16) ^ 0x10:#010x}"
            self.halted(1, lambda v: dict(v, registers=dict(v["registers"], **{reg: dict(v["registers"][reg], value=other)})),      # noqa: B023
                        f"A PASSING RUN, and {reg} reads {other}; in run 0 it read {was}")

    def test_a_passing_run_on_another_die(self):
        self.taken()
        die = X.known()["as_stored"]["die"]
        self.halted(0, lambda v: dict(v, pl=dict(v["pl"], die="0x0123456789abcde")),
                    f"A PASSING RUN, and the die's number reads 0x0123456789abcde; the stored runs of the read side, whose table and frames this step goes by, name {die}")

    def test_a_passing_run_in_which_a_write_does_not_count(self):
        """A bit of the gap that does not go back: every write that turns the cell over after it went out with the gap
        other than stored. Such a run passes, and its side has no place: the step halts on it. (The words changed here
        leave the status words as they were, so the map of the check bits says another thing of the changed frames
        than the status showed: that halts the step as well, and is the first thing it says.)"""
        a = self.taken(whats=("not back", SHOWN))
        r = a["runs"][0]
        self.assertEqual((a["state"], r["judge"], r["search"]["every_bit_asked_and_counted"], r["search"]["as_a_side_of_the_search_s_product"]["place"], r["search"]["kept_with"]),
                         ("halted", "PASS", False, None, [K]))
        self.assertEqual(a["why"], ["run00: A PASSING RUN, and bit 5 of the status is not as the map of the check bits says of the frames each record read",
                                    f"run00: A PASSING RUN, and not every bit of the gap was asked in a write that counts: asked 32 of 32, the writes of {list(range(11, 32))} went out with the gap "
                                    "other than the read side stored it (docs/bram_plan.md, section 57.3)",
                                    "run00: A PASSING RUN, and the search did not find what was said before the runs were made: its answer is other than said in ['bits_not_back', "
                                    "'bits_other_than_stored_beside_the_cell_in_each_state', 'bits_whose_write_is_not_counted', 'the_first_bit_of_the_gap', 'the_last_write_kept']; a cell kept its "
                                    f"write with bit(s) [{K}] of the gap, and said was [{K}]",
                                    "run00: the run directories after it were not looked at: ['run01']"])
        self.assertFalse((self.root / "places.json").exists())

    def test_a_passing_run_that_is_not_what_was_said(self):
        """The memory on the high side behind a bit of its own: a passing run, a side with a place — and not what was
        said before the runs were made. The step halts, and what follows is the owner's to say."""
        a = self.taken(models=("as found", "its own"))
        r = a["runs"][1]
        self.assertEqual((a["state"], [x["decision"] for x in a["runs"]], r["judge"], r["search"]["as_a_side_of_the_search_s_product"]["place"], r["search"]["every_bit_asked_and_counted"]),
                         ("halted", ["go on", "halt"], "PASS", K + 3, True))
        self.assertEqual(a["why"], ["run01: A PASSING RUN, and the search did not find what was said before the runs were made: its answer is other than said in ['kept_with', "
                                    "'the_cell_reads_other_than_stored_in_each_state', 'the_cell_stands_turned_over_at_the_end', 'the_last_write_kept']; a cell kept its write with bit(s) "
                                    f"[{K + 3}] of the gap, and said was [{K}]"])
        self.assertFalse((self.root / "places.json").exists())

    def test_a_run_of_the_twin_as_it_came(self):
        """On the twin a bit of the gap reads in its own frame alone: the run finds the place and is not what was said."""
        a = self.taken(whats=("as it came", SHOWN))
        self.assertEqual((a["state"], a["runs"][0]["search"]["kept_with"]), ("halted", [K]))
        self.assertEqual(a["why"][0], "run00: A PASSING RUN, and the search did not find what was said before the runs were made: its answer is other than said in "
                                      f"['the_first_bit_of_the_gap']; a cell kept its write with bit(s) [{K}] of the gap, and said was [{K}]")

    # ------------------------------------------------------------------------------------------ the runs together
    def test_the_runs_together(self):
        a = self.taken()
        runs = a["runs"]
        self.assertEqual(C.close(runs), a["closing"])
        self.assertEqual((a["closing"]["problems"], sorted(a["closing"]["sides"])), ([], ["high", "low"]))
        self.assertEqual(C.close(runs[:1]), {"problems": ["the runs gave an answer for ['low'], not for each side once"], "sides": {"low": a["closing"]["sides"]["low"]}})
        search = lambda k, **change: dict(runs[k], search=dict(runs[k]["search"], **change))       # noqa: E731
        for other, said_of_it in (([runs[0], search(1, side="low")], "run01: the run did not ask every bit of the gap of the high side and send it back"),
                                  ([search(0, bits_asked=31), runs[1]], "run00: the run did not ask every bit of the gap of the low side and send it back"),
                                  ([search(0, bits_sent_back=31), runs[1]], "run00: the run did not ask every bit of the gap of the low side and send it back"),
                                  ([runs[0], search(1, bits_of_the_gap=0, bits_asked=0, bits_sent_back=0)], "run01: the run did not ask every bit of the gap of the high side and send it back"),
                                  ([runs[0], dict(runs[1], search=None)], "run01: the run did not ask every bit of the gap of the high side and send it back")):
            self.assertEqual(C.close(other)["problems"], [said_of_it])
        none = C.close([runs[0], search(1, kept_with=[], as_a_side_of_the_search_s_product=dict(runs[1]["search"]["as_a_side_of_the_search_s_product"], place=None))])
        self.assertEqual((none["problems"], none["sides"]["high"]["place"], none["sides"]["high"]["kept_with"], none["sides"]["low"]), ([], None, [], a["closing"]["sides"]["low"]),
                         "the place is what the judge set down for the side: none is an answer")
        two = C.close([runs[0], search(1, kept_with=[3, 9])])
        self.assertEqual((two["sides"]["high"]["place"], two["sides"]["high"]["kept_with"]), (K, [3, 9]), "and it is not made here from the bits a write was kept with")
        with mock.patch.object(C, "close", lambda runs_: {"problems": ["the runs together are no search"], "sides": {}}):
            halted = self.assess()
        self.assertEqual((halted["state"], halted["why"], [r["decision"] for r in halted["runs"]]), ("halted", ["the runs together are no search"], ["go on", "complete"]))

    # ------------------------------------------------------------------------------------------ the word for the two steps after the search
    def test_the_word_for_the_steps_after_it(self):
        """Before a run of BRAM.17 or BRAM.14 is sent their chain asks whether this step stands, taken again from what is
        stored — and no longer whether the search of BRAM.16 does."""
        a = self.taken()
        known = X.known()
        dirs = {16: self.root.parent / "16", 17: self.root.parent / "17", 14: self.root.parent / "14", 18: self.root}
        asked: list = []

        def git(path):
            asked.append(path)
            return ""
        with mock.patch.object(C, "built_sets", built), mock.patch.object(s1a_run, "known_for", lambda name: known):
            self.assertEqual((C.stands_now(self.root, git), asked), ("", [self.root]))
            self.assertEqual(C.stands_now(self.root, lambda path: "run01 is not committed whole"), "run01 is not committed whole")
            self.assertEqual(bramp_chain.up_to(17, dirs, FREE), "")
            self.assertEqual(bramp_chain.up_to(17, dirs, lambda path: f"{path.name} is not in git as it stands"), "chain is not in git as it stands")
            self.assertEqual(bramp_chain.up_to(16, dirs, lambda path: "asked of nothing"), "", "nothing stands before the search of BRAM.16, and nothing is asked for it")
            self.assertEqual(bramp_chain.up_to(17, {**dirs, 18: self.root.parent / "none"}, FREE), "BRAM.18 is go on, not complete, when its stored runs are taken again")
            (self.root / "places.json").unlink()
            self.assertEqual(bramp_chain.up_to(17, dirs, FREE), "places.json of BRAM.18 is not there as a file that can be read")
            self.leave()
            (self.root / "run00" / "list.bin").write_bytes(b"")
            self.assertEqual(bramp_chain.up_to(17, dirs, FREE), "BRAM.18 is halted, not complete, when its stored runs are taken again: run00/list.bin is not the file that was taken")
        self.assertEqual(a["state"], "complete")
        # what stands_now goes by: the sets the build writes for the step, and what the run script gives its judge
        with mock.patch.object(C, "built_sets", lambda: ["the sets"]), mock.patch.object(s1a_run, "known_for", lambda name: {"known for": name}), \
                mock.patch.object(C, "assess", lambda root, sets, kn: (root, sets, kn)), mock.patch.object(C, "stands", lambda *given: given):
            self.assertEqual(C.stands_now("a directory", "a question to git"), ("a directory", ("a directory", ["the sets"], {"known for": "bram_18_0"}), {"known for": "bram_18_0"}, "a question to git"))
            self.assertEqual(C.stands_now()[0], C.DIR)

    def test_the_steps_before_a_step(self):
        """BRAM.17 goes by BRAM.18; BRAM.14 by BRAM.18 and then by BRAM.17. The search of BRAM.16 is asked nothing."""
        dirs = {16: Path("of 16"), 17: Path("of 17"), 14: Path("of 14"), 18: Path("of 18")}
        asked: list = []
        why: dict = {}

        def of_18(root, committed):
            asked.append((18, root, committed))
            return why.get(18, "")

        def stands(step, root, a, known, committed):
            asked.append((step, root, a, known, committed))
            return why.get(step, "")
        with mock.patch.object(C, "stands_now", of_18), mock.patch.object(bramp_chain, "stands", stands), mock.patch.object(bramp_chain, "built_sets", lambda step: [f"the sets of {step}"]), \
                mock.patch.object(bramp_chain, "assess", lambda step, root, sets, known: ("assessed", step, root, sets, known)), \
                mock.patch.object(s1a_run, "known_for", lambda name: {"known for": name}):
            self.assertEqual((bramp_chain.up_to(16, dirs, FREE), asked), ("", []))
            self.assertEqual((bramp_chain.up_to(17, dirs, FREE), asked), ("", [(18, Path("of 18"), FREE)]))
            del asked[:]
            self.assertEqual(bramp_chain.up_to(14, dirs, FREE), "")
            self.assertEqual(asked, [(18, Path("of 18"), FREE),
                                     (17, Path("of 17"), ("assessed", 17, Path("of 17"), ["the sets of 17"], {"known for": "bram_17_0"}), {"known for": "bram_17_0"}, FREE)])
            del asked[:]
            why[17] = "BRAM.17 does not stand"
            self.assertEqual((bramp_chain.up_to(14, dirs, FREE), [x[0] for x in asked]), ("BRAM.17 does not stand", [18, 17]))
            del asked[:]
            why[18] = "BRAM.18 does not stand"
            self.assertEqual((bramp_chain.up_to(14, dirs, FREE), [x[0] for x in asked]), ("BRAM.18 does not stand", [18]), "the first that does not stand is the answer")
            self.assertEqual(bramp_chain.up_to(17, dirs, FREE), "BRAM.18 does not stand")

    # ------------------------------------------------------------------------------------------ the command
    def command(self, *words: str) -> tuple[int, str]:
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["bramr_chain.py", *words]), contextlib.redirect_stdout(out), mock.patch.object(C, "built_sets", built), \
                mock.patch.object(s1a_run, "known_for", lambda name: X.known()), mock.patch.object(C, "git_show", show_of(self.files)):
            code = C.main()
        return code, out.getvalue()

    def test_the_command(self):
        code, text = self.command("--dir", str(self.root))
        self.assertEqual((code, text.splitlines()[-1], self.root.exists()), (0, "0 run(s) stored of 2; the step: go on", False))
        self.assertEqual(json.loads(text[:text.rindex("}") + 1]), {"step": "bram_18", "runs_planned": 2, "set_aside": [], "state": "go on", "next": "the two runs are to be taken (--take)"})
        code, text = self.command("--dir", str(self.root), "--take")
        lines = text.splitlines()
        self.assertEqual((code, lines[-1], lines[0][:50], lines[1][:50]), (0, "2 run(s) stored of 2; the step: complete", "run00: 65 write(s), after 65 of them the design re", "run01: 65 write(s), after 65 of them the design re"))
        self.assertEqual(st.places_from(json.loads((self.root / "places.json").read_text())), {"low": K, "high": K})
        said = json.loads(text[text.index("{"):text.rindex("}") + 1])
        self.assertEqual((said["state"], sorted(said)), ("complete", ["closing", "runs_planned", "set_aside", "state", "step"]))
        was = tree(self.root)
        code, text = self.command("--dir", str(self.root))
        self.assertEqual((code, text.splitlines()[-1], tree(self.root)), (0, "2 run(s) stored of 2; the step: complete", was), "looking writes nothing")
        code, text = self.command("--dir", str(self.root), "--take")
        self.assertEqual((code, text.strip(), tree(self.root)), (1, f"HELD: nothing was taken: {self.root} holds something already: nothing is taken into it", was))
        (self.root / "run01" / "acc.bin").write_bytes(b"")
        code, text = self.command("--dir", str(self.root))
        self.assertEqual((code, text.splitlines()[-2:]), (1, ["HALTED — nothing is taken again and nothing is changed by hand: what is stored is the record, and what follows is the owner's to say",
                                                              "0 run(s) stored of 2; the step: halted"]))
        self.assertIn('"run01/acc.bin is not the file that was taken"', text)
        with mock.patch.object(C, "DIR", self.root.parent / "its own"):
            code, text = self.command()
            self.assertEqual((code, text.splitlines()[-1]), (0, "0 run(s) stored of 2; the step: go on"), "with no directory named it is the step's own")

    def test_the_command_where_the_sets_cannot_be_had(self):
        out = io.StringIO()
        for error in (OSError("no such file: expected_bram_18_0.json"), ValueError("S4.0's verdict is not stored")):
            with mock.patch.object(sys, "argv", ["bramr_chain.py", "--dir", str(self.root), "--take"]), contextlib.redirect_stdout(out), mock.patch.object(C, "built_sets", mock.Mock(side_effect=error)):
                self.assertEqual(C.main(), 2)
            self.assertEqual(out.getvalue().splitlines()[-1], f"REFUSED: the sets of the step cannot be had: {error}")
        self.assertFalse(self.root.exists())

    def test_the_sets_the_build_writes(self):
        import test_s2_3_host as H9
        X.once("the sets are built", H9.prepared)
        sets = C.built_sets()
        self.assertEqual(sets, [json.loads((ROOT / "build" / "prober" / f"expected_bram_18_{k}.json").read_text()) for k in (0, 1)])
        self.assertEqual([s["records"] for s in sets], [466, 466])


if __name__ == "__main__":
    unittest.main()
