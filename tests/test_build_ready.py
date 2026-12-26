"""build/ made ready once for a state of the tree: tests/build_ready.py (docs/bram_plan.md, section 50)."""
from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import build_ready  # noqa: E402
import scratch_dirs  # noqa: E402

# The made-up tree. Its names are written out here and not taken from the program: a directory the program left out
# of a list would be left out of the tree with it, and nothing would be seen.
READ = ("prober", "host", "tests", "data", "pl", "census", "schemas", "probes", "docs", "a directory of tomorrow")
BY_TIME = ("build", "evidence", "imported", "local")
AT_THE_TOP = ("README.md", ".gitignore", "a file of tomorrow")
IN_EACH = ("a file", "below/another")


class OnAMadeUpTree(unittest.TestCase):
    """A small tree with the directories the real one has, and a made-up step that says how often it was run."""

    def setUp(self) -> None:
        self.root = Path(scratch_dirs.mkdtemp(prefix="smready_"))
        for top in READ + BY_TIME + (".git",):
            (self.root / top / "below").mkdir(parents=True)
            (self.root / top / "a file").write_bytes(b"what it holds")
            (self.root / top / "below" / "another").write_bytes(b"and this one")
        for name in AT_THE_TOP:
            (self.root / name).write_bytes(b"said at the top")
        self.runs: list = []
        self.does = lambda: None
        for p in (mock.patch.object(build_ready, "ROOT", self.root), mock.patch.object(build_ready, "_ready_for", None),
                  mock.patch.object(subprocess, "run", self.step)):
            p.start()
            self.addCleanup(p.stop)

    def step(self, *args, **kwargs) -> None:
        self.runs.append((args, kwargs))
        self.does()

    def asked(self, runs: int, of=None) -> None:
        """The step is asked for, and has been run so many times since the test began."""
        build_ready.ready()
        self.assertEqual(len(self.runs), runs, of)

    def fails(self) -> None:
        raise subprocess.CalledProcessError(1, build_ready.COMMAND)

    def test_the_step_is_the_image_s_tests_as_a_command_that_must_succeed_run_in_the_tree(self) -> None:
        self.asked(1)
        self.assertEqual(self.runs, [((build_ready.COMMAND,), {"cwd": self.root, "check": True, "capture_output": True})])
        self.assertEqual(build_ready.COMMAND, [sys.executable, "-B", "-m", "unittest", "tests.test_prober_image"])

    def test_it_is_run_once_for_a_state(self) -> None:
        for _ in range(4):
            self.asked(1)

    def test_what_the_step_itself_makes_is_of_the_state_it_is_kept_for(self) -> None:
        """The real step writes build/ anew each time it is run. Kept for the state before it, it would be run for
        every test that asks, as it was before."""
        def makes() -> None:
            (self.root / "build" / f"made by run {len(self.runs)}").write_bytes(b"a set")
            (self.root / "build" / "a file").write_bytes(b"written anew by run %d" % len(self.runs))
        self.does = makes
        for _ in range(3):
            self.asked(1)
        self.assertEqual(sorted(p.name for p in (self.root / "build").iterdir()), ["a file", "below", "made by run 1"])

    def test_a_byte_of_a_file_is_another_and_it_is_run_again(self) -> None:
        """Of every directory that is read, one the tree does not have yet among them, below each, and of the files
        at the top. The length of the file is as it was, and so is the time a program can set."""
        self.asked(1)
        n = 1
        for name in [f"{top}/{f}" for top in READ for f in IN_EACH] + list(AT_THE_TOP):
            f = self.root / name
            was, s = f.read_bytes(), f.stat()
            f.write_bytes(was[:-1] + bytes([was[-1] ^ 1]))
            os.utime(f, ns=(s.st_atime_ns, s.st_mtime_ns))
            self.assertEqual((len(f.read_bytes()), f.stat().st_mtime_ns), (len(was), s.st_mtime_ns))
            n += 1
            self.asked(n, name)
            self.asked(n, name)

    def test_what_is_too_much_to_read_is_not_read(self) -> None:
        """What is stored is nearly two gigabytes, and the look is taken for every test that asks."""
        read: list[str] = []
        real = Path.read_bytes

        def seen(path: Path) -> bytes:
            read.append(str(path.relative_to(self.root)))
            return real(path)

        with mock.patch.object(Path, "read_bytes", seen):
            self.asked(1)
            self.asked(1)
        every = sorted([f"{top}/{f}" for top in READ for f in IN_EACH] + list(AT_THE_TOP))
        self.assertEqual(sorted(read), sorted(every * 3), "each file that is read, once at each look and nothing else: a look before the step, one after it, one at the second asking")

    def test_a_file_that_is_not_read_is_changed_and_the_time_the_system_keeps_tells(self) -> None:
        """Written in place with other bytes of the same number, and the time a program can set put back to what it
        was: the name, the length and that time are as before. The time of the last change is not."""
        self.asked(1)
        n = 1
        for top in BY_TIME:
            for name in IN_EACH:
                f = self.root / top / name
                s = f.stat()
                with open(f, "r+b") as fh:
                    fh.write(bytes(s.st_size))
                os.utime(f, ns=(s.st_atime_ns, s.st_mtime_ns))
                after = f.stat()
                self.assertEqual((after.st_size, after.st_mtime_ns, after.st_ino), (s.st_size, s.st_mtime_ns, s.st_ino))
                n += 1
                self.asked(n, (top, name))
                self.asked(n, (top, name))

    def test_a_file_is_added_taken_away_or_named_anew_and_it_is_run_again(self) -> None:
        self.asked(1)
        n = 1
        for top in READ + BY_TIME:
            new = self.root / top / "below" / "a new one"
            new.write_bytes(b"")
            self.asked(n + 1, (top, "added"))
            new.unlink()
            self.asked(n + 2, (top, "taken away"))
            (self.root / top / "below" / "another").rename(self.root / top / "below" / "by another name")
            self.asked(n + 3, (top, "named anew"))
            self.asked(n + 3, top)
            n += 3
        (self.root / "one more at the top").write_bytes(b"")
        self.asked(n + 1, "added at the top")
        (self.root / "a directory with nothing in it").mkdir()
        self.asked(n + 1, "a directory is no file")

    def test_a_tree_just_cloned_has_no_build_and_the_step_makes_it(self) -> None:
        import shutil
        shutil.rmtree(self.root / "build")

        def makes() -> None:
            (self.root / "build" / "prober").mkdir(parents=True)
            (self.root / "build" / "prober" / "a set").write_bytes(b"")
        self.does = makes
        self.asked(1)
        self.asked(1)
        self.assertIn("build/prober/a set", [name for name, _ in build_ready.files()])

    def test_the_repository_is_passed_by(self) -> None:
        """git writes its index anew when it is asked what has changed, and tests ask it."""
        self.assertEqual([name for name, _ in build_ready.files() if name.startswith(".git/")], [])
        self.asked(1)
        (self.root / ".git" / "a file").write_bytes(b"written anew")
        (self.root / ".git" / "below" / "another").unlink()
        (self.root / ".git" / "one more").write_bytes(b"")
        self.asked(1)
        (self.root / "host" / ".git").mkdir()                # only the one at the top of the tree is the repository
        (self.root / "host" / ".git" / "a file").write_bytes(b"")
        self.asked(2)
        self.assertIn("host/.git/a file", [name for name, _ in build_ready.files()])

    def test_what_python_keeps_of_a_program_is_passed_by(self) -> None:
        self.asked(1)
        before = [name for name, _ in build_ready.files()]
        for top in READ + BY_TIME:
            for d in (self.root / top / "__pycache__", self.root / top / "below" / "__pycache__"):
                d.mkdir()
                (d / "a.cpython-312.pyc").write_bytes(b"kept")
        (self.root / "__pycache__").mkdir()
        (self.root / "__pycache__" / "a.cpython-312.pyc").write_bytes(b"kept")
        self.asked(1)
        self.assertEqual([name for name, _ in build_ready.files()], before)
        (self.root / "host" / "__pycache__.py").write_bytes(b"a file of that name is a file")
        self.asked(2)

    def test_the_files_are_named_from_the_root_in_one_order(self) -> None:
        names = [name for name, _ in build_ready.files()]
        self.assertEqual(names, sorted([f"{top}/{f}" for top in READ + BY_TIME for f in IN_EACH] + list(AT_THE_TOP)))
        self.assertEqual([str(Path(e.path).relative_to(self.root)) for _, e in build_ready.files()], names)

    def test_a_link_is_a_file_and_is_not_followed(self) -> None:
        outside = Path(scratch_dirs.mkdtemp(prefix="smready_outside_"))
        (outside / "far away").write_bytes(b"not of the tree")
        for top in ("host", "build"):
            os.symlink(outside, self.root / top / "a link")
        names = [name for name, _ in build_ready.files()]
        self.assertEqual([n for n in names if n.split("/")[0] in ("host", "build")],
                         ["build/a file", "build/a link", "build/below/another", "host/a file", "host/a link", "host/below/another"])
        self.asked(1)
        (outside / "far away").write_bytes(b"something else")
        (outside / "one more").write_bytes(b"")
        self.asked(1, "what lies behind a link is not of the tree")
        elsewhere = Path(scratch_dirs.mkdtemp(prefix="smready_elsewhere_"))
        for n, top in enumerate(("host", "build")):
            (self.root / top / "a link").unlink()
            os.symlink(elsewhere, self.root / top / "a link")
            self.asked(n + 2, (top, "a link that leads elsewhere is another file"))

    def test_a_link_to_a_file_is_taken_for_where_it_leads_and_not_for_what_is_there(self) -> None:
        outside = Path(scratch_dirs.mkdtemp(prefix="smready_outside_"))
        (outside / "far away").write_bytes(b"not of the tree")
        for top in ("host", "build"):
            os.symlink(outside / "far away", self.root / top / "a link")
        self.asked(1)
        (outside / "far away").write_bytes(b"something else, and longer")
        self.asked(1, "what lies behind a link is not of the tree")
        for top in ("host", "build"):
            (self.root / top / "a link").unlink()
            os.symlink(outside / "nothing there", self.root / top / "a link")
        self.asked(2, "a link that leads nowhere is a file still, and another")
        self.asked(2)

    def test_a_word_of_the_environment_is_another_and_it_is_run_again(self) -> None:
        self.asked(1)
        with mock.patch.dict(os.environ, {"SM_A_WORD_OF_THIS_TEST": "1"}):
            self.asked(2, "a word more")
            self.asked(2)
            with mock.patch.dict(os.environ, {"SM_A_WORD_OF_THIS_TEST": "2"}):
                self.asked(3, "the same word with another value")
            self.asked(4, "and with the first again: the step was last run for the other")
        self.asked(5, "the word gone")
        self.asked(5)

    def test_a_run_that_failed_is_not_kept_and_fails_every_test_that_asks(self) -> None:
        self.does = self.fails
        for n in (1, 2, 3):
            with self.assertRaises(subprocess.CalledProcessError):
                build_ready.ready()
            self.assertEqual(len(self.runs), n)
        self.does = lambda: None
        self.asked(4)
        self.asked(4)

    def test_after_a_run_that_failed_the_state_before_it_is_ready_no_longer(self) -> None:
        """The tree is put back byte for byte to what the step last succeeded for. What the failed run left under
        build/ is not known to be what that run made, so the step is run again."""
        self.asked(1)
        f = self.root / "host" / "a file"
        was = f.read_bytes()
        f.write_bytes(b"something else")
        self.does = self.fails
        with self.assertRaises(subprocess.CalledProcessError):
            build_ready.ready()
        f.write_bytes(was)
        self.does = lambda: None
        self.asked(3)
        self.asked(3)

    def test_the_look_at_what_the_step_left_waits_until_the_clock_has_moved(self) -> None:
        """The time of a last change is no finer than the system's clock ticks: the wait is longer than any tick in
        use (ten milliseconds at the most), and it is made after the step and once for a run."""
        order: list[str] = []
        self.does = lambda: order.append("the step")
        with mock.patch.object(build_ready.time, "sleep", lambda s: order.append(f"a wait of {s}")):
            self.asked(1)
            self.asked(1)
        self.assertEqual(order, ["the step", f"a wait of {build_ready.SETTLE}"])
        self.assertGreaterEqual(build_ready.SETTLE, 0.02)


class OnTheTreeItself(unittest.TestCase):
    def test_the_real_step_is_run_once_and_what_it_leaves_stays_as_it_is(self) -> None:
        """The step as it is, in this tree: run where nothing is kept yet, it leaves the image and the sets, and a
        state that is the same at the next look — or every test that asks would run it again."""
        real, runs = subprocess.run, []

        def counted(*args, **kwargs):
            if args and args[0] == build_ready.COMMAND:
                runs.append(kwargs)
            return real(*args, **kwargs)

        build_ready._ready_for = None                       # as in a process in which no test has asked yet
        with mock.patch.object(subprocess, "run", counted):
            build_ready.ready()
            self.assertEqual(runs, [{"cwd": ROOT, "check": True, "capture_output": True}])
            for name in ("prober.bin", "expected.json", "expected_bram_13_0.json"):
                self.assertTrue((ROOT / "build" / "prober" / name).is_file(), name)
            left = build_ready.state()
            build_ready.ready()
            build_ready.ready()
            self.assertEqual((len(runs), build_ready.state()), (1, left))
        self.assertEqual(build_ready._ready_for, left, "kept for the tests after this one")

    def test_what_is_read_at_every_look_is_little(self) -> None:
        """A directory that grows large and is not named among those taken by name and time would be read whole for
        every test that asks: right, and slow without a word. Some fifteen megabytes are read on 2026-12-26."""
        read = [(name, e.stat(follow_symlinks=False).st_size) for name, e in build_ready.files()
                if name.split("/")[0] not in build_ready.BY_NAME_AND_TIME]
        self.assertLess(sum(size for _, size in read), 64 << 20, sorted(read, key=lambda x: -x[1])[:5])


class EveryTestAsksThroughIt(unittest.TestCase):
    def test_no_test_file_runs_the_image_s_tests_as_a_command_of_its_own(self) -> None:
        """Such a test would be right and would pay a quarter of a minute each time it ran, unseen. (The list of
        mutants has the command only as this program writes it.)"""
        for path in sorted((ROOT / "tests").glob("*.py")):
            if path.name not in ("build_ready.py", "test_build_ready.py"):
                self.assertNotIn("tests.test_prober_image", path.read_text(), path.name)


if __name__ == "__main__":
    unittest.main()
