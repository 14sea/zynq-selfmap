"""The whole suite shared out over copies of the tree (tests/suite_in_copies.py): that it passes nothing that was not
run and did not pass, and that it leaves the tree and the place of temporary files as they were.

It is run whole on a made-up tree of a few small test files, with the mutant tool's own making of copies; it is not run
on this repository here.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import scratch_dirs  # noqa: E402
import suite_in_copies as tool  # noqa: E402

PASSES = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_one(self):\n        pass\n\n    def test_two(self):\n        pass\n"
FAILS = PASSES.replace("def test_two(self):\n        pass", "def test_two(self):\n        self.fail('what went wrong here')")
SKIPS = PASSES.replace("    def test_two", "    @unittest.skip('not here')\n    def test_two")
NO_TEST = "import unittest\n"
NO_PROGRAM = "import unittest\nimport no_module_of_this_name\n"
# it passes only in a copy in which no file was run before it, and leaves a file there
LEAVES = ("import unittest\nfrom pathlib import Path\n\n\nclass T(unittest.TestCase):\n    def test_left(self):\n"
          "        left = Path(__file__).resolve().parents[1] / 'build' / 'left.txt'\n        self.assertFalse(left.exists())\n"
          "        left.parent.mkdir(exist_ok=True)\n        left.write_text('left')\n")
NO_BOARD = ("import os, unittest\n\n\nclass T(unittest.TestCase):\n    def test_env(self):\n"
            "        self.assertEqual(os.environ.get('SELFMAP_NO_BOARD'), '1')\n")


class OnAMadeUpTree(unittest.TestCase):
    def tree(self, **files: str) -> Path:
        root = Path(scratch_dirs.mkdtemp(prefix="smcopies_")) / "root"
        for d in ("tests", "prober", "probes/ret2uboot"):
            (root / d).mkdir(parents=True)
        for name, text in files.items():
            (root / "tests" / f"test_{name}.py").write_text(text)
        return root

    def run_tool(self, root: Path, *argv: str, env: dict | None = None, **patched):
        """(exit code, the lines said, what is left where the copies were)."""
        tmp = Path(scratch_dirs.mkdtemp(prefix="smcopies_tmp_"))
        said = io.StringIO()
        with mock.patch.object(tool.mutants, "ROOT", root), mock.patch.object(tempfile, "tempdir", str(tmp)), mock.patch.object(tool, "SPARE", 0), \
                mock.patch.dict("os.environ", env or {}), contextlib.redirect_stdout(said), contextlib.ExitStack() as more:
            for name, value in patched.items():
                more.enter_context(mock.patch.object(tool, name, value))
            code = tool.main(list(argv))
        self.assertEqual(tool.mutants.MADE, {}, "no copy is remembered that is gone")
        return code, said.getvalue().splitlines(), sorted(p.name for p in tmp.iterdir())

    def test_every_file_is_run_and_all_passed_is_exit_zero(self) -> None:
        root = self.tree(a=PASSES, b=PASSES, c=SKIPS)
        for jobs in ("1", "2", "9"):
            with self.subTest(jobs=jobs):
                code, lines, left = self.run_tool(root, "--jobs", jobs)
                self.assertEqual(code, 0, lines)
                self.assertEqual(lines[-2], "PASSED: 6 tests in 3 of 3 files, 1 skipped — not the one run of the whole suite, which is still made before a push")
                self.assertEqual(lines[0], f"the tree: no git commit known; 3 test files, {min(int(jobs), 3)} copies")
                self.assertEqual(sorted(x.split()[1] for x in lines if x.startswith("ok ")), ["test_a.py", "test_b.py", "test_c.py"])
                self.assertEqual(left, [], "the copies are removed")

    def test_one_file_that_failed_is_exit_one_and_what_it_printed_is_shown(self) -> None:
        root = self.tree(a=PASSES, b=FAILS, c=PASSES)
        code, lines, left = self.run_tool(root, "--jobs", "2")
        self.assertEqual((code, left), (1, []))
        self.assertIn("FAILED   test_b.py: Ran 2 FAILED (failures=1); 1 test(s): two", lines)
        self.assertEqual(lines[-2], "NOT PASSED: 6 tests in 3 of 3 files, 0 skipped")
        self.assertIn("---- test_b.py: the end of what it printed", lines)
        self.assertIn("AssertionError: what went wrong here", lines)
        self.assertFalse(any(x.startswith("---- ") and "test_b.py" not in x for x in lines))
        self.assertFalse((root / tool.TIMES).exists(), "the times of a run that did not pass are not kept")

    def test_a_file_with_no_test_or_that_cannot_be_loaded_did_not_pass(self) -> None:
        for name, text in (("no test in it", NO_TEST), ("it cannot be loaded", NO_PROGRAM)):
            with self.subTest(name):
                code, lines, left = self.run_tool(self.tree(a=PASSES, b=text))
                self.assertEqual((code, left), (1, []))
                self.assertTrue(any(x.startswith("FAILED   test_b.py: ") for x in lines), lines)

    def test_each_file_begins_in_a_copy_as_it_was_made_and_the_tree_itself_is_not_touched(self) -> None:
        root = self.tree(a=LEAVES, b=LEAVES, c=LEAVES)
        code, lines, _ = self.run_tool(root, "--jobs", "1")
        self.assertEqual(code, 0, lines)
        self.assertEqual([str(p.relative_to(root)) for p in sorted(root.rglob("*")) if p.is_file()],
                         ["build/suite_in_copies.json", "tests/test_a.py", "tests/test_b.py", "tests/test_c.py"])

    def test_no_file_can_open_the_board_s_console(self) -> None:
        code, lines, _ = self.run_tool(self.tree(a=NO_BOARD), env={"SELFMAP_NO_BOARD": ""})
        self.assertEqual(code, 0, lines)

    def test_too_little_room_is_refused_before_anything_is_copied(self) -> None:
        root = self.tree(a=PASSES, b=PASSES)
        (root / "some.bin").write_bytes(bytes(3 << 20))
        (root / ".git").mkdir(); (root / ".git" / "pack").write_bytes(bytes(9 << 20))
        need = 2 * tool.size(root)
        self.assertEqual(need >> 20, 6, "the repository's own store is not copied and is not counted")
        for free, code_wanted in ((need - 1, 2), (need, 0)):
            with self.subTest(free), mock.patch.object(tool.shutil, "disk_usage", lambda _: mock.Mock(free=free)):
                code, lines, left = self.run_tool(root)
                self.assertEqual((code, left), (code_wanted, []), lines)
                self.assertEqual(any("nothing was run" in x for x in lines), code_wanted == 2)

    def test_room_is_wanted_for_what_the_files_write_too(self) -> None:
        root = self.tree(a=PASSES, b=PASSES)
        with mock.patch.object(tool.shutil, "disk_usage", lambda _: mock.Mock(free=2 * tool.size(root) + 199)):
            self.assertEqual(self.run_tool(root, SPARE=100)[0], 2)
        self.assertGreaterEqual(tool.SPARE, 1 << 30)

    def test_a_stopped_run_is_exit_two_names_what_was_not_run_and_removes_its_copies(self) -> None:
        for number in (signal.SIGTERM, signal.SIGINT):
            with self.subTest(number):
                root = self.tree(a=PASSES, b=PASSES, c=PASSES)
                real, missed = tool.mutants.suite, []

                def not_caught(*_):                          # in place of what would end this process: the tool is to take the signal itself
                    missed.append(number)
                self.addCleanup(signal.signal, number, signal.signal(number, not_caught))

                def suite(*a):
                    os.kill(os.getpid(), number)
                    time.sleep(0.05)                         # the handler runs in the main thread
                    return real(*a)
                with mock.patch.object(tool.mutants, "suite", suite):
                    code, lines, left = self.run_tool(root, "--jobs", "1")
                self.assertEqual((code, left, missed), (2, [], []), lines)
                self.assertTrue(any(x.startswith("NOT RUN  ") and "test_c.py" in x for x in lines), lines)
                self.assertTrue(lines[-2].startswith("NOT PASSED: "), lines)
                self.assertFalse((root / tool.TIMES).exists())
                self.assertEqual(signal.getsignal(number), not_caught, "the signal is as it was")

    def test_a_signal_while_the_copies_are_made_ends_the_copying(self) -> None:
        for at, copies in ((1, 1), (0, 0)):                             # after the first copy; and before any
            with self.subTest(at):
                root = self.tree(a=PASSES, b=PASSES, c=PASSES)
                missed, made = [], []

                def not_caught(*_):
                    missed.append(1)
                self.addCleanup(signal.signal, signal.SIGTERM, signal.signal(signal.SIGTERM, not_caught))
                real = tool.mutants.scratch

                def scratch():
                    made.append(real())
                    if len(made) == at:
                        os.kill(os.getpid(), signal.SIGTERM)
                    return made[-1]

                def state_of(root):                                     # said before the first copy is made
                    if not at:
                        os.kill(os.getpid(), signal.SIGTERM)
                    return "no git commit known"
                with mock.patch.object(tool.mutants, "scratch", scratch):
                    code, lines, left = self.run_tool(root, "--jobs", "3", state_of=state_of)
                self.assertEqual((code, left, missed, len(made)), (2, [], [], copies), lines)
                self.assertTrue(any(x.startswith("NOT RUN  3 of 3 files: ") for x in lines), lines)
                self.assertEqual(signal.getsignal(signal.SIGTERM), not_caught, "the signal is as it was")

    def test_the_copies_are_removed_where_the_tool_itself_breaks_off(self) -> None:
        root = self.tree(a=PASSES)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smcopies_tmp_"))
        with mock.patch.object(tool.mutants, "ROOT", root), mock.patch.object(tempfile, "tempdir", str(tmp)), mock.patch.object(tool, "SPARE", 0), \
                mock.patch.object(tool, "how_many", side_effect=OSError("no more")), contextlib.redirect_stdout(io.StringIO()), self.assertRaises(OSError):
            tool.main([])
        self.assertEqual(list(tmp.iterdir()), [])

    def test_the_times_of_a_run_that_passed_order_the_next(self) -> None:
        root = self.tree(a=PASSES, b=PASSES, c=PASSES)
        self.assertEqual(self.run_tool(root, "--jobs", "1")[0], 0)
        kept = json.loads((root / tool.TIMES).read_text())
        self.assertEqual(sorted(kept), ["test_a.py", "test_b.py", "test_c.py"])
        self.assertTrue(all(isinstance(t, float) for t in kept.values()), kept)
        (root / tool.TIMES).write_text(json.dumps({"test_a.py": 1, "test_b.py": 5, "test_c.py": 3}))
        code, lines, _ = self.run_tool(root, "--jobs", "1")
        self.assertEqual([x.split()[1] for x in lines if x.startswith("ok ")], ["test_b.py", "test_c.py", "test_a.py"])

    def test_a_run_with_no_test_file_did_not_pass(self) -> None:
        code, lines, left = self.run_tool(self.tree())
        self.assertEqual((code, left), (2, []))
        self.assertEqual(lines[-2], "NOT PASSED: 0 tests in 0 of 0 files, 0 skipped")


class WhatIsSaidOfARun(unittest.TestCase):
    OK2, FAILED2 = ("Ran 2 OK; 0 test(s): ", 1.0, ""), ("Ran 2 FAILED (failures=1); 1 test(s): x", 1.0, "")

    def test_passed_is_every_file_run_and_passed_and_as_many_tests_as_there_are(self) -> None:
        files = ["test_a.py", "test_b.py"]
        for name, done, found, code, word in (
                ("all passed", {"test_a.py": self.OK2, "test_b.py": self.OK2}, 4, 0, "PASSED"),
                ("a test more is found than ran", {"test_a.py": self.OK2, "test_b.py": self.OK2}, 5, 1, "COUNT"),
                ("a test fewer is found than ran", {"test_a.py": self.OK2, "test_b.py": self.OK2}, 3, 1, "COUNT"),
                ("it is not known how many there are", {"test_a.py": self.OK2, "test_b.py": self.OK2}, None, 2, "NOT KNOWN"),
                ("one failed", {"test_a.py": self.OK2, "test_b.py": self.FAILED2}, 4, 1, "FAILED"),
                ("one failed and the number is not known", {"test_a.py": self.OK2, "test_b.py": self.FAILED2}, None, 1, "FAILED"),
                ("one gave no result", {"test_a.py": self.OK2, "test_b.py": ("Ran 2 no result; 0 test(s): ", 1.0, "")}, 4, 1, "FAILED"),
                ("one was not run", {"test_a.py": self.OK2}, 2, 2, "NOT RUN"),
                ("one was not run and the other failed", {"test_a.py": self.FAILED2}, 4, 2, "FAILED")):
            with self.subTest(name):
                got, lines = tool.verdict(files, done, found)
                self.assertEqual(got, code, lines)
                self.assertTrue(lines[0].startswith(word), lines)
                self.assertEqual(lines[-1].startswith("PASSED"), code == 0, lines)

    def test_the_slowest_is_first_and_one_of_no_known_time_before_it(self) -> None:
        self.assertEqual(tool.in_order(["a", "b", "c", "d", "e"], {"a": 3, "b": 700.5, "c": 10, "e": "long"}), ["d", "e", "b", "c", "a"])
        self.assertEqual(tool.in_order(["b", "a"], {}), ["a", "b"])

    def test_times_that_cannot_be_read_are_none(self) -> None:
        d = Path(scratch_dirs.mkdtemp(prefix="smcopies_"))
        for name, data in (("no file", None), ("not JSON", b"{"), ("a list", b"[1]"), ("not text", b"\xff\xfe\x00")):
            with self.subTest(name):
                f = d / name.replace(" ", "_")
                if data is not None:
                    f.write_bytes(data)
                self.assertEqual(tool.known_times(f), {})

    def test_the_number_of_tests_is_unittest_s_own(self) -> None:
        d = Path(scratch_dirs.mkdtemp(prefix="smcopies_"))
        self.assertIsNone(tool.how_many(d), "a tree with no tests directory")
        (d / "tests").mkdir(); (d / "tests" / "test_a.py").write_text("print('found 7')\n" + PASSES); (d / "tests" / "test_b.py").write_text(SKIPS)
        self.assertEqual(tool.how_many(d), 4)

    def test_the_tree_is_named_with_its_commit_and_whether_it_is_changed(self) -> None:
        d = Path(scratch_dirs.mkdtemp(prefix="smcopies_"))
        env = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "GIT_CEILING_DIRECTORIES": str(d.parent)}
        with mock.patch.dict("os.environ", env):
            self.assertEqual(tool.state_of(d), "no git commit known")
            (d / "a").write_text("a\n")
            for c in (["init", "-q"], ["add", "a"], ["-c", "user.name=x", "-c", "user.email=x@x", "commit", "-qm", "a"]):
                subprocess.run(["git", *c], cwd=d, check=True, capture_output=True)
            head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=d, capture_output=True, text=True).stdout.strip()
            self.assertEqual(tool.state_of(d), f"{head}, nothing changed")
            (d / "a").write_text("b\n"); (d / "b").write_text("b\n")
            self.assertEqual(tool.state_of(d), f"{head}, with 2 path(s) changed or new")


class TheCommand(unittest.TestCase):
    """2026-12-15: the mutant tool takes its first argument for a part of a name, so `--help` began a run. Not here."""

    def test_help_and_an_argument_it_does_not_know_run_nothing(self) -> None:
        for argv, code in ((["--help"], 0), (["test_a.py"], 2), (["--jobs", "0"], 2), (["--jobs", "many"], 2)):
            with self.subTest(argv), mock.patch.object(tool.mutants, "scratch", side_effect=AssertionError("a copy was made")), \
                    contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as e:
                    tool.main(argv)
                self.assertEqual(e.exception.code, code)
                if code == 0:
                    self.assertIn("does not take the place of the one run of the whole suite", " ".join(out.getvalue().replace("**", "").split()))


if __name__ == "__main__":
    unittest.main()
