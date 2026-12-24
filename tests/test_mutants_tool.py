"""How the mutant tool reads a run of the suite, and what it says of a mutant (tests/mutants.py).

The tool is not run on this repository here, and nothing here looks at where a mutant of the list is anchored: a
test of that kind would be changed by the mutants themselves. Held are the reading of unittest's last lines — found
wanting on 2026-11-21, when a skipped test made the line "OK (skipped=1)" and the tool took the unmutated tree for
one with no result — and, since 2026-12-01, which tests a mutant is given and what is said of it by them
(docs/s3_plan.md, section 37): there the tool is run whole, on a made-up tree of three small files.
"""
from __future__ import annotations

import importlib.util
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def tool():
    keep = sys.argv
    sys.argv = ["mutants.py"]
    try:
        spec = importlib.util.spec_from_file_location("mutants_tool", ROOT / "tests" / "mutants.py")
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    finally:
        sys.argv = keep
    return m


BAR = "-" * 70


class WhatTheToolReads(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = tool()

    def test_a_suite_that_passed_with_or_without_a_skipped_test(self) -> None:
        for last in ("OK", "OK (skipped=1)", "OK (skipped=2, expected failures=1)"):
            with self.subTest(last):
                killed, summary = self.m.read(f"....s...\n{BAR}\nRan 811 tests in 180.1s\n\n{last}\n")
                self.assertEqual((killed, summary), (False, f"Ran 811 {last}; 0 test(s): "))
                self.assertTrue(self.m.passed(summary))

    def test_a_suite_that_failed(self) -> None:
        out = f"FAIL: test_one_thing (tests.x.Y.test_one_thing)\n{BAR}\nERROR: test_another (tests.x.Y.test_another)\n{BAR}\nRan 811 tests in 3.0s\n\nFAILED (failures=1, errors=1, skipped=1)\n"
        killed, summary = self.m.read(out)
        self.assertEqual((killed, summary), (True, "Ran 811 FAILED (failures=1, errors=1, skipped=1); 2 test(s): another, one_thing"))
        self.assertFalse(self.m.passed(summary))

    def test_a_run_that_said_nothing_is_neither_killed_nor_passed(self) -> None:
        for out in ("", "Traceback (most recent call last):\n  ...\nImportError: no\n", f"{BAR}\nRan 0 tests in 0.0s\n\nOK\n", f"{BAR}\nRan 811 tests in 3.0s\n"):
            with self.subTest(out[-24:]):
                killed, summary = self.m.read(out)
                self.assertEqual((killed, self.m.passed(summary)), (False, False), summary)

    def test_one_test_run_is_one_and_not_none(self) -> None:
        """A test file that cannot be loaded is one test that ends in an error, and unittest then writes "Ran 1 test"."""
        out = f"E\n======\nERROR: test_near (unittest.loader._FailedTest.test_near)\n{BAR}\nImportError: no\n\n{BAR}\nRan 1 test in 0.000s\n\nFAILED (errors=1)\n"
        self.assertEqual(self.m.read(out), (True, "Ran 1 FAILED (errors=1); 1 test(s): near"))
        self.assertEqual(self.m.read(f".\n{BAR}\nRan 1 test in 0.1s\n\nOK\n"), (False, "Ran 1 OK; 0 test(s): "))
        self.assertEqual(self.m.read(f"{BAR}\nRan 12 testsuites in 0.1s\n\nOK\n")[1][:6], "Ran 0 ")

    def test_a_word_in_the_middle_of_a_line_is_not_the_result(self) -> None:
        killed, summary = self.m.read(f"it said OK and then FAILED somewhere\n{BAR}\nRan 5 tests in 0.1s\n\nOK\n")
        self.assertEqual((killed, summary), (False, "Ran 5 OK; 0 test(s): "))


class ASuiteThatShowsAnotherSuite(unittest.TestCase):
    """2026-11-23: tests/test_prober_dirty.py runs the twin tests of the older stages once more and, when they fail,
    shows what they said. That has a "Ran 38 tests" of its own before the suite's; the tool took the first, found it
    was not the count of the unmutated tree, and called eight mutants that tests had killed BROKEN."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.m = tool()

    def test_the_count_is_the_suite_s_own_which_is_the_last(self) -> None:
        out = (f"F..\n======\nFAIL: test_inner (tests.test_x.X.test_inner)\n{BAR}\nAssertionError: 1 != 0 : ...\n{BAR}\nRan 38 tests in 0.4s\n\nFAILED (failures=6)\n"
               f"\n{BAR}\nRan 987 tests in 300.2s\n\nFAILED (failures=1, skipped=1)\n")
        self.assertEqual(self.m.read(out), (True, "Ran 987 FAILED (failures=1, skipped=1); 1 test(s): inner"))
        inner_only = f"{BAR}\nRan 38 tests in 0.4s\n\nFAILED (failures=6)\n"
        self.assertEqual(self.m.read(inner_only)[1][:7], "Ran 38 ")

    def test_that_test_sets_in_what_it_shows(self) -> None:
        text = (ROOT / "tests" / "test_prober_dirty.py").read_text()
        self.assertIn('"  | " + line for line in r.stderr[-1200:].splitlines()', text)
        self.assertEqual(text.count("r.stderr[-"), 1, "nothing of the other suite's words is shown as it came")


class WhereAStoppedRunGoesOn(unittest.TestCase):
    """A run that was stopped (2026-11-22: by the session, the machine short of memory) goes on from where its record
    ends: the record's lines are in the list's order, so the count of them is the place."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.m = tool()

    def test_the_first_of_the_list_are_passed_by_and_the_rest_are_taken_in_order(self) -> None:
        every = self.m.MUTANTS
        self.assertEqual(self.m.taken("", 0), every)
        self.assertEqual(self.m.taken("", 7), every[7:])
        self.assertEqual(self.m.taken("", len(every)), [])
        name = every[9][1]
        self.assertEqual([m[1] for m in self.m.taken(name, 9)][:1], [name])
        self.assertNotIn(every[9], self.m.taken(name, 10))

    def test_a_place_that_is_not_in_the_list_is_refused(self) -> None:
        for start in (-1, len(self.m.MUTANTS) + 1):
            with self.subTest(start), self.assertRaises(ValueError):
                self.m.taken("", start)

    def test_a_batch_ends_before_its_end_and_an_end_not_after_its_start_is_refused(self) -> None:
        every = self.m.MUTANTS
        self.assertEqual(self.m.taken("", 7, 12), every[7:12])
        self.assertEqual(self.m.taken("", 0, 1), every[:1])
        self.assertEqual(self.m.taken("", 7, len(every)), every[7:])
        self.assertEqual(self.m.taken("", 7, None), every[7:])
        name = every[9][1]
        self.assertEqual([m[1] for m in self.m.taken(name, 9, 10)], [name])
        self.assertEqual(self.m.taken(name, 10, 12), [m for m in every[10:12] if name in m[1]])
        for start, end in ((7, 7), (7, 6), (0, len(every) + 1), (0, 0)):
            with self.subTest((start, end)), self.assertRaisesRegex(ValueError, f"SM_MUTANT_TO is {end}"):
                self.m.taken("", start, end)


class NoSuiteOfTheToolReachesABoard(unittest.TestCase):
    """Section 33 of the S2 plan. A mutant can take away the check that keeps a test from the board's runner (the
    chains' tests of the command hold it back by that check alone), and the board's adapter may be attached while the
    tool runs. Every suite the tool starts is given SELFMAP_NO_BOARD, and where that is set no console is opened."""

    def test_the_tool_gives_it_to_every_suite(self) -> None:
        import subprocess
        from unittest import mock
        m = tool()
        self.assertEqual(m.NO_BOARD, {"SELFMAP_NO_BOARD": "1"})
        seen: list[dict] = []

        def run(cmd, **kw):
            seen.append(kw["env"])
            return subprocess.CompletedProcess(cmd, 0, "", f"{BAR}\nRan 3 tests in 0.1s\n\nOK\n")
        sys.path.insert(0, str(ROOT / "tests"))
        import scratch_dirs
        tree = Path(scratch_dirs.mkdtemp(prefix="smtool_")) / "tree"; tree.mkdir()
        with mock.patch.object(m.subprocess, "run", run), mock.patch.dict("os.environ", {"SELFMAP_NO_BOARD": ""}):
            self.assertEqual(m.suite(tree), (False, "Ran 3 OK; 0 test(s): "))
        self.assertEqual([env["SELFMAP_NO_BOARD"] for env in seen], ["1"], "whatever the tool's own environment says of it")

    def test_a_scratch_copy_is_told_where_the_compiler_is(self) -> None:
        """Found 2026-11-24, when the path of the compiler in the Makefiles was made relative to the repository: a copy
        of the tree in another place looked for the compiler beside itself, built no image, and the tool's unmutated
        tree would not have passed. The whole suite did not show it; it runs where the repository lies."""
        import hashlib, os, shutil, subprocess
        from unittest import mock
        sys.path.insert(0, str(ROOT / "tests"))
        import scratch_dirs
        import test_s1b2 as row_tests
        m = tool()
        named = os.environ.get("XGCC")
        with mock.patch.dict("os.environ"):
            os.environ.pop("XGCC", None)
            given = m.compiler()
        self.assertEqual(list(given), ["XGCC"])
        self.assertTrue(Path(given["XGCC"]).is_absolute(), given)
        if named is None:
            self.assertTrue(Path(given["XGCC"]).is_file(), given)
        else:
            # Found 2026-11-25, when the tool was started on the complete set and its unmutated tree did not pass: this
            # test is itself run in the tool's scratch copies, and a copy has no compiler beside it — the tool named one
            # to this suite (XGCC). Where one was named, the place the Makefile looks in need hold nothing, and the
            # compiler a copy of this tree is told is the one this tree was told.
            given = {"XGCC": named}
        with mock.patch.dict("os.environ", {"XGCC": "/somewhere/else/gcc"}):
            self.assertEqual(m.compiler(), {}, "a compiler that was named is left as it was named")
        seen: list[dict] = []
        def run(cmd, **kw):
            if "unittest" in cmd:
                seen.append(kw["env"])
                return subprocess.CompletedProcess(cmd, 0, "", "Ran 3 tests in 0.1s\n\nOK\n")
            return subprocess_run(cmd, **kw)
        subprocess_run = subprocess.run
        tree = Path(scratch_dirs.mkdtemp(prefix="smtool_")) / "tree"
        shutil.copytree(ROOT / "prober", tree / "prober")
        with mock.patch.object(m.subprocess, "run", run):
            m.suite(tree)
        self.assertEqual([env.get("XGCC") for env in seen], [os.environ.get("XGCC") or given["XGCC"]], "every suite the tool starts is given it")
        env = {k: v for k, v in os.environ.items() if k != "XGCC"}
        alone = subprocess.run(["make", "-s", "-C", str(tree / "prober"), "image"], capture_output=True, text=True, env=env)
        self.assertNotEqual(alone.returncode, 0, "left to itself the copy finds no compiler: that is what the tool has to mend")
        told = subprocess.run(["make", "-s", "-C", str(tree / "prober"), "image"], capture_output=True, text=True, env={**env, **given})
        self.assertEqual(told.returncode, 0, told.stderr)
        row_tests.the_set()                              # this tree's own image built, if no test before this one built it
        self.assertEqual(hashlib.sha256((tree / "build" / "prober" / "prober.bin").read_bytes()).hexdigest(),
                         hashlib.sha256((ROOT / "build" / "prober" / "prober.bin").read_bytes()).hexdigest(), "and the image built in the copy is the image")

    def test_where_it_is_set_the_console_is_not_opened(self) -> None:
        from unittest import mock
        sys.path.insert(0, str(ROOT / "host"))
        import serial
        import uboot_console

        def opened(*a, **kw):
            raise AssertionError("the port was opened")
        with mock.patch.object(uboot_console.serial, "Serial", opened), mock.patch.object(uboot_console, "open", opened, create=True):
            with mock.patch.dict("os.environ", {"SELFMAP_NO_BOARD": "1"}):
                self.assertRaisesRegex(serial.SerialException, "SELFMAP_NO_BOARD is set", uboot_console.UB)
            with mock.patch.dict("os.environ"):
                import os
                os.environ.pop("SELFMAP_NO_BOARD", None)
                self.assertRaisesRegex(AssertionError, "the port was opened", uboot_console.UB)   # without it the port is what is asked for

    def test_every_session_with_the_board_begins_with_that_console(self) -> None:
        """What the lock rests on: no file under host/ opens the port by another way before a console of that class
        is made (the run script opens it again after a transfer, with a console in hand)."""
        import re
        for f in sorted((ROOT / "host").glob("*.py")):
            text = f.read_text()
            if f.name == "uboot_console.py":
                self.assertEqual(text.count("serial.Serial("), 1)
                self.assertLess(text.index("SELFMAP_NO_BOARD"), text.index("serial.Serial("))
            elif f.name == "s1a_run.py":
                self.assertEqual(len(re.findall(r"serial\.Serial\(|open\(DEV", text)), 2, "the two of the transfer, after the console was made")
                self.assertIn("    con.s = serial.Serial(DEV, 115200, timeout=0.1)", text)
            else:
                self.assertFalse(re.search(r"serial\.Serial\(|open\(DEV|/dev/", text), f.name)


class TheListAsItStands(unittest.TestCase):
    """A mutant whose place in its file is gone judges nothing: the tool says STALE and the batch is not clean. A change
    to a file can move the place of a mutant written long before (2026-12-20: thirty sets more at the end of a dictionary
    of the run script, and one mutant of S5.4 stood on the two braces that had closed it)."""

    def test_every_mutant_has_its_place_in_its_file_as_the_tool_takes_it(self) -> None:
        m, texts, gone = tool(), {}, []
        for path, name, old, new, *which in m.MUTANTS:
            if path not in texts:
                f = m.ROOT / path
                texts[path] = f.read_text() if f.is_file() else None
            n = -1 if texts[path] is None else texts[path].count(old)
            if n < (which[0] + 1 if which else 1) or (not which and n != 1):                 # the tool's own rule, in its `one`
                gone.append((path, name, n))
        self.assertEqual(gone, [], "(file, mutant, how often its anchor occurs; -1: no such file)")
        self.assertEqual(len({(path, name) for path, name, *_ in m.MUTANTS}), len(m.MUTANTS), "no two mutants of a file have one name")


class TheTestsNearestToAMutant(unittest.TestCase):
    """Section 37 of the S3 plan: a mutant is given the tests nearest to it first, and the whole suite only if those
    let it live."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.m = tool()

    def test_the_rules_name_test_files_that_are_there(self) -> None:
        self.assertTrue(self.m.NEAREST)
        for in_name, of_file, files in self.m.NEAREST:
            with self.subTest(in_name):
                self.assertTrue(files and isinstance(files, tuple) and len(set(files)) == len(files))
                self.assertTrue(in_name or of_file, "a rule for every name is a rule of one file")
                self.assertFalse({"test_evidence_audit.py", "test_board_evidence.py"} & set(files), "they judge every stored run again and are near to nothing")
                for f in files:
                    self.assertRegex(f, r"^test_\w+\.py$")
                    self.assertTrue((ROOT / "tests" / f).is_file(), f)
                self.assertTrue(of_file is None or (ROOT / of_file).is_file(), of_file)
                self.assertTrue(any(in_name in m[1] and of_file in (None, m[0]) for m in self.m.MUTANTS), "a rule that fits no mutant")

    def test_every_rule_is_the_first_to_fit_some_mutant(self) -> None:
        """A rule that the rules before it hide would be written and never used: within a file the longer name stands
        first. And no two rules are of the same name and file."""
        rules = self.m.NEAREST
        self.assertEqual(len({(r[0], r[1]) for r in rules}), len(rules))
        first = {next((i for i, (in_name, of_file, _) in enumerate(rules) if in_name in m[1] and of_file in (None, m[0])), None) for m in self.m.MUTANTS}
        self.assertEqual(sorted(first - {None}), list(range(len(rules))))
        for m in self.m.MUTANTS:                                             # and `nearest` gives what the first such rule names
            i = next((i for i, (in_name, of_file, _) in enumerate(rules) if in_name in m[1] and of_file in (None, m[0])), None)
            self.assertEqual(self.m.nearest(m), rules[i][2] if i is not None else ())

    def test_the_mutants_of_s3_3_have_its_tests_and_those_of_no_rule_have_none(self) -> None:
        of_s3_3 = [m for m in self.m.MUTANTS if "s3.3" in m[1]]
        self.assertGreaterEqual(len(of_s3_3), 131)
        self.assertEqual({self.m.nearest(m) for m in of_s3_3}, {("test_s3_3_host.py",)})
        self.assertEqual({m[0] for m in of_s3_3}, {"host/s3_3_states.py", "host/s3_3_judge.py", "host/s1a_run.py"}, "the rule is by the name, whatever file is changed")
        self.assertEqual(self.m.nearest(("host/s1a_run.py", "the checksum is not asked", "a", "b")), (), "a name of no rule, in a file that has no rule for every name")
        self.assertEqual(self.m.nearest(("host/new_thing.py", "judge9: of a file no rule knows", "a", "b")), ())
        # the older steps: a mutant goes to the tests of its own step by the beginning of its name, in a file many steps share too
        self.assertEqual(self.m.nearest(("host/s1a_run.py", "run s2.3: anything", "a", "b")), ("test_s2_3_host.py",))
        self.assertEqual(self.m.nearest(("host/s2_3_judge.py", "judge9: anything", "a", "b")), ("test_s2_3_host.py",))
        self.assertIn("test_prober_twin.py", self.m.nearest(("prober/sm_core.c", "a name with no beginning of its own", "a", "b")), "the prober's file has a rule for every name")
        self.assertEqual(sum(1 for m in self.m.MUTANTS if not self.m.nearest(m)), 0, "today every mutant of the list has nearest tests; one that has none is given the whole suite at once")

    def test_the_first_rule_that_fits_is_taken_and_a_rule_may_be_of_one_file(self) -> None:
        from unittest import mock
        rules = [("alpha", "host/a.py", ("test_a.py", "test_b.py")), ("alpha", None, ("test_c.py",)), ("al", None, ("test_d.py",))]
        with mock.patch.object(self.m, "NEAREST", rules):
            self.assertEqual(self.m.nearest(("host/a.py", "an alpha thing", "x", "y")), ("test_a.py", "test_b.py"))
            self.assertEqual(self.m.nearest(("host/b.py", "an alpha thing", "x", "y")), ("test_c.py",))
            self.assertEqual(self.m.nearest(("host/b.py", "a pale thing", "x", "y", 1)), ("test_d.py",))
            self.assertEqual(self.m.nearest(("host/a.py", "a beta thing", "x", "y")), ())


class WhatIsSaidOfAMutant(unittest.TestCase):
    """`judged`, with what the suites said given to it. One failing test kills; only the whole suite says SURVIVED;
    tests that did not all run have judged nothing, in the nearest files as in the whole suite."""

    FILES = ("test_a.py", "test_b.py")

    @classmethod
    def setUpClass(cls) -> None:
        cls.m = tool()

    def say(self, near, whole=None, n_near=39, baseline=1416):
        asked: list[int] = []

        def the_whole():
            asked.append(1)
            self.assertIsNotNone(whole, "the whole suite was asked and should not have been")
            return whole
        ok, line, by = self.m.judged("a mutant", self.FILES if near is not None else (), near, n_near, the_whole, baseline)
        return ok, line.split()[0], by, len(asked), line

    def test_killed_by_its_nearest_tests_and_the_whole_suite_is_not_asked(self) -> None:
        ok, word, by, asked, line = self.say((True, "Ran 39 FAILED (failures=1); 1 test(s): one"))
        self.assertEqual((ok, word, by, asked), (True, "KILLED", "nearest", 0))
        self.assertTrue(line.endswith("Ran 39 FAILED (failures=1); 1 test(s): one [test_a.py test_b.py]"), line)

    def test_what_its_nearest_tests_let_live_is_given_the_whole_suite_which_alone_says_survived(self) -> None:
        near = (False, "Ran 39 OK; 0 test(s): ")
        self.assertEqual(self.say(near, (True, "Ran 1416 FAILED (failures=2); 2 test(s): a, b"))[:4], (True, "KILLED", "whole", 1))
        ok, word, by, asked, line = self.say(near, (False, "Ran 1416 OK (skipped=4); 0 test(s): "))
        self.assertEqual((ok, word, by, asked), (False, "SURVIVED", "whole", 1))
        self.assertNotIn("[", line, "a line of the whole suite is as it always was")
        self.assertEqual(self.say(near, (True, "Ran 1407 FAILED (errors=1); 1 test(s): x"))[:4], (False, "BROKEN", "whole", 1))
        self.assertEqual(self.say((False, "Ran 39 OK (skipped=1); 0 test(s): "), (True, "Ran 1416 FAILED (failures=1); 1 test(s): a"))[:4], (True, "KILLED", "whole", 1))

    def test_nearest_tests_that_did_not_all_run_have_judged_nothing_and_no_other_run_is_asked(self) -> None:
        for name, near in (("failed, fewer run", (True, "Ran 1 FAILED (errors=1); 1 test(s): x")),
                           ("failed, more run", (True, "Ran 40 FAILED (failures=1); 1 test(s): x")),
                           ("passed, fewer run", (False, "Ran 30 OK; 0 test(s): ")),
                           ("no test run", (False, "Ran 0 OK; 0 test(s): ")),
                           ("no result", (False, "Ran 39 no result; 0 test(s): ")),
                           ("nothing at all", (False, "Ran 0 no result; 0 test(s): "))):
            with self.subTest(name):
                ok, word, by, asked, line = self.say(near)
                self.assertEqual((ok, word, by, asked), (False, "BROKEN", "nearest", 0))
                self.assertTrue(line.endswith("[test_a.py test_b.py: 39 without it]"), line)

    def test_the_count_without_a_mutant_may_be_asked_for_when_the_whole_suite_has_been_run(self) -> None:
        asked: list[str] = []

        def the_whole():
            asked.append("the whole suite")
            return True, "Ran 9 FAILED (errors=1); 1 test(s): a"

        def the_count() -> int:
            asked.append("the count")
            return 1416
        near = (True, "Ran 39 FAILED (failures=1); 1 test(s): one")
        self.assertEqual(self.m.judged("a mutant", self.FILES, near, 39, the_whole, the_count)[:2][0], True)
        self.assertEqual(asked, [], "killed by its nearest tests: neither is asked")
        ok, line, by = self.m.judged("a mutant", (), None, 0, the_whole, the_count)
        self.assertEqual((ok, line.split()[0], by, asked), (False, "BROKEN", "whole", ["the whole suite", "the count"]))
        ok, line, by = self.m.judged("a mutant", (), None, 0, the_whole, lambda: 9)
        self.assertEqual((ok, line.split()[0]), (True, "KILLED"))

    def test_a_mutant_with_no_nearest_tests_is_given_the_whole_suite_as_before(self) -> None:
        self.assertEqual(self.say(None, (True, "Ran 1416 FAILED (failures=1); 1 test(s): a"))[:4], (True, "KILLED", "whole", 1))
        self.assertEqual(self.say(None, (False, "Ran 1416 OK; 0 test(s): "))[:4], (False, "SURVIVED", "whole", 1))
        self.assertEqual(self.say(None, (True, "Ran 9 FAILED (errors=1); 1 test(s): a"))[:4], (False, "BROKEN", "whole", 1))
        self.assertEqual(self.say(None, (False, "Ran 0 no result; 0 test(s): "))[:4], (False, "SURVIVED", "whole", 1), "not killed is never called killed")


SRC = "def f(x):\n    return x + 1\n\n\ndef g(x):\n    return x * 2\n\n\ndef h(x):\n    return x - 3\n"
NEAR = ("import sys, unittest\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1]))\nimport src\n\n\n"
        "class Near(unittest.TestCase):\n    def test_f(self):\n        self.assertEqual(src.f(1), 2)\n\n    def test_f_again(self):\n        self.assertEqual(src.f(2), 3)\n")
FAR = NEAR.replace("class Near", "class Far").replace("test_f_again", "test_g2").replace("test_f", "test_g").replace("src.f(1), 2", "src.g(1), 2").replace("src.f(2), 3", "src.g(2), 4")
EMPTY = "import unittest\n"
# a test that passes only where no run before it was made in the tree: it leaves a file, in a directory it makes
LEAVES = ("\n\nclass Leaves(unittest.TestCase):\n    def test_nothing_was_left(self):\n        left = Path(__file__).resolve().parents[1] / \"built\" / \"left.txt\"\n"
          "        self.assertFalse(left.exists(), \"a run before this one left a file here\")\n        left.parent.mkdir()\n        left.write_text(\"left\")\n")


def mock_made(m, tree: Path, made):
    from unittest import mock
    return mock.patch.dict(m.MADE, {tree: frozenset(made)})


class TheToolRunOnAMadeUpTree(unittest.TestCase):
    """The tool itself, from its command to its last line, on a tree of one source file and three test files: `f` is
    tested by the near file, `g` by the far one, `h` by none."""

    MUTANTS = [("src.py", "near: f adds two", "x + 1", "x + 2"),                     # killed by its nearest tests
               ("src.py", "near: g takes three times", "x * 2", "x * 3"),            # they let it live; the whole suite kills it
               ("src.py", "near: h takes four", "x - 3", "x - 4"),                   # no test asks: SURVIVED, said by the whole suite
               ("src.py", "near: the file is no program", "def f(x):", "def f(x:"),  # the near tests cannot be loaded: BROKEN there
               ("src.py", "g takes four times", "x * 2", "x * 4"),                   # no rule: the whole suite at once
               ("src.py", "near: gone", "x + 7", "x + 8")]                           # its anchor is not there: STALE

    def tree(self) -> Path:
        sys.path.insert(0, str(ROOT / "tests"))
        import scratch_dirs
        root = Path(scratch_dirs.mkdtemp(prefix="smtool_")) / "root"
        (root / "tests").mkdir(parents=True)
        (root / "src.py").write_text(SRC)
        for name, text in (("test_near.py", NEAR), ("test_far.py", FAR), ("test_empty.py", EMPTY)):
            (root / "tests" / name).write_text(text)
        return root

    def run_tool(self, mutants=None, rules=None, env=None, only="", root=None, copies=None):
        import contextlib
        import io
        import shutil
        from unittest import mock
        import scratch_dirs
        m = tool()
        root = root or self.tree()
        copies = [] if copies is None else copies                          # given: the copies made, also of a run that did not come back

        def scratch() -> Path:
            copy = Path(scratch_dirs.mkdtemp(prefix="smtool_copy_")) / "tree"
            shutil.copytree(root, copy)
            copies.append(copy)
            return copy
        said = io.StringIO()
        with mock.patch.object(m, "MUTANTS", self.MUTANTS if mutants is None else mutants), mock.patch.object(m, "scratch", scratch), mock.patch.object(m, "ROOT", root), \
                mock.patch.object(m, "NEAREST", [("near:", None, ("test_near.py",))] if rules is None else rules), \
                mock.patch.object(m.sys, "argv", ["mutants.py"] + ([only] if only else [])), \
                mock.patch.dict("os.environ", dict({"SM_MUTANT_JOBS": "2", "SM_MUTANT_FROM": "0", "SM_MUTANT_TO": "", "SM_MUTANT_RANGES": "", "SM_MUTANT_WHOLE": ""}, **(env or {}))), \
                contextlib.redirect_stdout(said):
            rc = m.main()
        return rc, said.getvalue().splitlines(), copies, m

    def test_each_mutant_is_given_its_nearest_tests_first_and_the_whole_suite_only_where_they_let_it_live(self) -> None:
        rc, lines, copies, m = self.run_tool()
        # The whole suite is run without a mutant when the first mutant is given the whole suite, and is said there.
        self.assertEqual((lines[0], lines[2]), ("unmutated, test_near.py: Ran 2 OK; 0 test(s): ", "unmutated: Ran 4 OK; 0 test(s): "))
        said = [(line.split()[0], line[9:71].rstrip(), line[72:]) for line in lines[1:2] + lines[3:8]]
        self.assertEqual(said, [
            ("KILLED", "near: f adds two", "Ran 2 FAILED (failures=2); 2 test(s): f, f_again [test_near.py]"),
            ("KILLED", "near: g takes three times", "Ran 4 FAILED (failures=2); 2 test(s): g, g2"),
            ("SURVIVED", "near: h takes four", "Ran 4 OK; 0 test(s): "),
            ("BROKEN", "near: the file is no program", "Ran 1 FAILED (errors=1); 1 test(s): near [test_near.py: 2 without it]"),
            ("KILLED", "g takes four times", "Ran 4 FAILED (failures=2); 2 test(s): g, g2"),
            ("STALE", "near: gone: its anchor occurs 0 times in src.py", "")])
        self.assertEqual(lines[8:], ["restored: 2 cop(ies), every file of each (4) what it was when the copy was made; the nearest tests pass in each (1 set(s))",
                                     "judged by their nearest tests alone: 2; by the whole suite: 3", "6 mutants, 3 survived"])
        self.assertEqual(rc, 1)
        self.assertEqual(len(copies), 2)
        self.assertEqual([c for c in copies if c.parent.exists()], [], "the scratch copies are removed")

    KILLED_NEAR = [("src.py", "near: f adds two", "x + 1", "x + 2"), ("src.py", "near: f adds three", "x + 1", "x + 3"), ("src.py", "near: f adds four", "x + 1", "x + 4")]

    def test_no_copy_is_left_where_the_run_breaks_off(self) -> None:
        """Whatever ends a run, its copies go with it (review of 2804bf3: an error or a signal in the middle of a run
        left them — a tree each — where the scratch copies are made)."""
        from unittest import mock
        m0 = tool()
        real, runs, copies = m0.subprocess.run, [], []

        def run(cmd, **kw):
            if "discover" in cmd:
                runs.append(1)
                if len(runs) == 3:                                          # after the nearest tests without a mutant, and one with
                    raise OSError("no more")
            return real(cmd, **kw)
        with mock.patch("subprocess.run", run), self.assertRaisesRegex(OSError, "no more"):
            self.run_tool(mutants=self.KILLED_NEAR, copies=copies)
        self.assertEqual((len(copies), [c for c in copies if c.parent.exists()]), (2, []))
        m = tool()
        self.assertEqual((m.MADE, m.HELD), ({}, {}))

    def test_a_signal_ends_the_run_and_what_was_not_begun_is_said_not_run(self) -> None:
        import os
        import signal
        import time
        from unittest import mock
        for number in (signal.SIGTERM, signal.SIGINT):
            with self.subTest(number):
                m0 = tool()
                real, runs, missed = m0.subprocess.run, [], []

                def not_caught(*_):                                         # in place of what would end this process: the tool is to take the signal itself
                    missed.append(number)
                self.addCleanup(signal.signal, number, signal.signal(number, not_caught))

                def run(cmd, **kw):
                    if "discover" in cmd:
                        runs.append(1)
                        if len(runs) == 2:                                  # the first run with a mutant in
                            os.kill(os.getpid(), number)
                            time.sleep(0.3)                                 # the handler runs in the main thread
                    return real(cmd, **kw)
                with mock.patch("subprocess.run", run):
                    rc, lines, copies, m = self.run_tool(mutants=self.KILLED_NEAR, env={"SM_MUTANT_JOBS": "1"})
                self.assertEqual((rc, missed), (2, []), lines)
                self.assertEqual([(line.split()[0], line[9:71].rstrip()) for line in lines[1:2]], [("KILLED", "near: f adds two")], "what was being judged is judged")
                self.assertEqual(lines[2:4], ["NOT RUN  near: f adds three", "NOT RUN  near: f adds four"])
                self.assertEqual(lines[-2:], ["judged by their nearest tests alone: 1; by the whole suite: 0",
                                              "3 mutants, 0 survived; 2 NOT RUN: the run was stopped by a signal, and nothing is said of them"])
                self.assertEqual([c for c in copies if c.parent.exists()], [])
                self.assertEqual(signal.getsignal(number), not_caught, "the signal is as it was")

    def test_a_signal_before_a_mutant_is_judged(self) -> None:
        import os
        import signal
        from unittest import mock
        m0 = tool()
        real, runs, missed = m0.subprocess.run, [], []
        self.addCleanup(signal.signal, signal.SIGTERM, signal.signal(signal.SIGTERM, lambda *_: missed.append(1)))

        def run(cmd, **kw):
            if "discover" in cmd:
                runs.append(1)
                os.kill(os.getpid(), signal.SIGTERM)                        # while the nearest tests are run without a mutant: in the main thread
            return real(cmd, **kw)
        with mock.patch("subprocess.run", run):
            rc, lines, copies, m = self.run_tool(mutants=self.KILLED_NEAR)
        self.assertEqual((rc, lines[-1], len(runs), missed), (2, "stopped by a signal before a mutant was judged: nothing is said of any", 1, []))
        self.assertEqual((len(copies), [c for c in copies if c.parent.exists()]), (1, []), "no further copy was made, and the one is gone")

    def test_too_little_room_for_the_copies_is_refused_before_one_is_made(self) -> None:
        from unittest import mock
        root = self.tree()
        (root / "some.bin").write_bytes(bytes(3 << 20))
        (root / ".git").mkdir(); (root / ".git" / "pack").write_bytes(bytes(9 << 20))
        m0 = tool()
        self.assertEqual((m0.weight(root) >> 20, m0.SPARE >= 1 << 30), (3, True), "the repository's own store is not copied and is not counted")
        self.assertIn("local", m0.NOT_COPIED)
        need = 2 * (m0.weight(root) + m0.SPARE)                              # two mutants, two copies: each its own size and what a suite writes
        for free, refused in ((need - 1, True), (need, False)):
            with self.subTest(free), mock.patch("shutil.disk_usage", lambda _: mock.Mock(free=free)):
                rc, lines, copies, m = self.run_tool(root=root, mutants=self.KILLED_NEAR[:2])
                self.assertEqual((rc, len(copies)), (2, 0) if refused else (0, 2), lines)
                self.assertEqual(bool(re.fullmatch(rf"only {free >> 20} MB free in .*; {need >> 20} MB wanted for 2 copies before the mutants are run", lines[-1])), refused, lines[-1])

    def run_tool_keeping(self, **kw):
        """As `run_tool`, with the tool kept from removing its copies, so that they can be looked at."""
        import shutil
        from unittest import mock
        real = shutil.rmtree

        def rmtree(path, **k):
            if Path(path).name == "tmp":                                    # what a run of a suite leaves is removed as ever
                real(path, **k)
        with mock.patch("shutil.rmtree", rmtree):
            return self.run_tool(**kw)

    def test_every_copy_is_as_it_was_after_the_run(self) -> None:
        rc, lines, copies, m = self.run_tool_keeping()
        self.assertEqual(len(copies), 2)
        for copy in copies:
            self.assertEqual((copy / "src.py").read_text(), SRC)

    def test_all_killed_is_exit_zero_and_no_whole_suite_is_run_for_a_mutant(self) -> None:
        from unittest import mock
        runs: list[tuple] = []
        m0 = tool()
        real = m0.subprocess.run

        def run(cmd, **kw):
            if "discover" in cmd:                                           # and not what the tool asks of make when it is loaded
                runs.append(tuple(cmd[cmd.index("discover"):]))
            return real(cmd, **kw)
        with mock.patch("subprocess.run", run):
            rc, lines, copies, m = self.run_tool(mutants=self.MUTANTS[:1] + [("src.py", "near: f adds three", "x + 1", "x + 3")])
        self.assertEqual((rc, lines[-2:]), (0, ["judged by their nearest tests alone: 2; by the whole suite: 0", "2 mutants, 0 survived"]))
        near = ("discover", "-s", "tests", "-p", "test_near.py")
        self.assertEqual(runs, [near] * 5, "the nearest tests without a mutant, with each mutant, and in each copy at the end: the whole suite is not run at all")
        self.assertEqual([line for line in lines if line.startswith("unmutated:")], [], "and nothing is said of a run that was not made")

    def test_a_batch_is_judged_alone_and_says_where_it_begins_and_ends(self) -> None:
        rc, lines, copies, m = self.run_tool(env={"SM_MUTANT_FROM": "1", "SM_MUTANT_TO": "3"})
        self.assertEqual(lines[0], "from mutant 1 up to 3 of the 6 in the list (2 taken); the first is: near: g takes three times; "
                                   "the last is: near: h takes four")
        self.assertEqual([(line.split()[0], line[9:71].rstrip()) for line in lines[3:5]],
                         [("KILLED", "near: g takes three times"), ("SURVIVED", "near: h takes four")])
        self.assertEqual(lines[-1], "2 mutants, 1 survived")
        self.assertEqual(rc, 1)

    def test_the_whole_suite_for_every_mutant_where_that_is_asked(self) -> None:
        rc, lines, copies, m = self.run_tool(env={"SM_MUTANT_WHOLE": "1"})
        self.assertEqual(lines[1].split()[0], "KILLED", "no nearest tests are counted beforehand")
        self.assertEqual([line.split()[0] for line in lines[1:7]], ["KILLED", "KILLED", "SURVIVED", "BROKEN", "KILLED", "STALE"])
        self.assertEqual([line for line in lines if "[" in line], [])
        self.assertEqual(lines[-2:], ["judged by their nearest tests alone: 0; by the whole suite: 5", "6 mutants, 3 survived"])

    def test_nearest_tests_that_do_not_pass_unmutated_stop_the_run_before_any_mutant(self) -> None:
        for name, rules, says in (("a file that runs no test", [("near:", None, ("test_empty.py",))], "unmutated, test_empty.py: Ran 0 "),
                                  ("a file that is not there", [("near:", None, ("test_near.py", "test_gone.py"))], "unmutated, test_near.py test_gone.py: Ran 2 no result")):
            with self.subTest(name):
                rc, lines, copies, m = self.run_tool(rules=rules)
                self.assertEqual((rc, len(lines)), (2, 2))
                self.assertTrue(lines[0].startswith(says), lines[0])
                self.assertEqual(lines[1], "tests that are to be the nearest to a mutant do not pass without one; nothing below would mean anything")
                self.assertEqual([c for c in copies if c.parent.exists()], [], "the copy made so far is not left behind")
                self.assertEqual((m.MADE, m.HELD), ({}, {}))

    def test_what_a_run_left_in_a_copy_is_gone_before_the_next(self) -> None:
        """2026-12-06: tests build into the tree they run in, and some read what the run before left. In a copy that
        had held a mutant of the prober, the tests of the next mutant read that mutant's image and sets and failed
        for it. Here the near file has a test that fails wherever a run was made before it: the tool runs the whole
        near file in one copy, then two mutants, one in each of its two copies — the second of them with its near
        tests first, then the whole suite without it and with it — and at the end the near file in both."""
        root = self.tree()
        (root / "tests" / "test_near.py").write_text(NEAR + LEAVES)
        rc, lines, copies, m = self.run_tool(root=root, mutants=self.MUTANTS[:2])
        self.assertEqual((lines[0], lines[2]), ("unmutated, test_near.py: Ran 3 OK; 0 test(s): ", "unmutated: Ran 5 OK; 0 test(s): "))
        self.assertEqual([(line.split()[0], line[72:]) for line in (lines[1], lines[3])],
                         [("KILLED", "Ran 3 FAILED (failures=2); 2 test(s): f, f_again [test_near.py]"),     # the two tests the mutant fails, and not a third
                          ("KILLED", "Ran 5 FAILED (failures=2); 2 test(s): g, g2")])                         # after its near tests had passed in that copy
        self.assertEqual(lines[4:], ["restored: 2 cop(ies), every file of each (4) what it was when the copy was made; the nearest tests pass in each (1 set(s))",
                                     "judged by their nearest tests alone: 1; by the whole suite: 1", "2 mutants, 0 survived"])
        self.assertEqual(rc, 0)
        self.assertEqual((m.MADE, m.HELD), ({}, {}), "the tool keeps no list of a copy it has removed")

    # ---- 2026-12-22 (docs/bram_plan.md, section 13): several batches, the whole suite only where it is asked, the copies held to their content
    def test_several_batches_are_judged_in_one_run(self) -> None:
        rc, lines, copies, m = self.run_tool(env={"SM_MUTANT_RANGES": "0:1, 4:"})
        self.assertEqual(lines[0], "from mutant 0 up to 1, and from 4 to the end of the 6 in the list (3 taken); the first is: near: f adds two; the last is: near: gone")
        self.assertEqual([(line.split()[0], line[9:71].rstrip()) for line in (lines[2], lines[4])], [("KILLED", "near: f adds two"), ("KILLED", "g takes four times")])
        self.assertEqual(lines[-1], "3 mutants, 1 survived")
        self.assertEqual(m.spans("961:975,5270:"), [(961, 975), (5270, None)])
        self.assertEqual(m.spans(" 3 : 4 "), [(3, 4)])
        for bad, why in (("3", "a batch is written FROM:TO"), ("3:4,", "has ''"), ("a:4", "has 'a:4'"), ("5:,7:", "the batch from 7 begins before the batch before it ends"),
                         ("3:6,5:9", "the batch from 5 begins before"), ("-1:4", "has '-1:4'")):
            with self.assertRaises(ValueError, msg=bad) as e:
                m.spans(bad)
            self.assertIn(why, str(e.exception), bad)
        self.assertEqual(m.spans("3:6,6:9"), [(3, 6), (6, 9)], "a batch may begin where the one before it ends")
        with self.assertRaises(ValueError) as e:                          # each batch is a slice of the list, as SM_MUTANT_FROM and SM_MUTANT_TO are
            self.run_tool(env={"SM_MUTANT_RANGES": "0:1,4:9"})
        self.assertIn("SM_MUTANT_TO is 9", str(e.exception))
        for env in ({"SM_MUTANT_RANGES": "0:1", "SM_MUTANT_FROM": "2"}, {"SM_MUTANT_RANGES": "0:1", "SM_MUTANT_TO": "2"}):
            with self.assertRaises(ValueError) as e:
                self.run_tool(env=env)
            self.assertIn("a run takes the one or the others", str(e.exception))

    def test_a_whole_suite_that_does_not_pass_without_a_mutant_judges_none(self) -> None:
        root = self.tree()
        (root / "tests" / "test_far.py").write_text(FAR.replace("src.g(2), 4", "src.g(2), 5"))    # a test that fails as the tree stands
        rc, lines, copies, m = self.run_tool(root=root, mutants=self.MUTANTS[:3])
        self.assertEqual(lines[0], "unmutated, test_near.py: Ran 2 OK; 0 test(s): ")
        self.assertEqual((lines[1].split()[0], lines[1][9:71].rstrip()), ("KILLED", "near: f adds two"), "what its nearest tests killed is killed")
        self.assertEqual(lines[2], "unmutated: Ran 4 FAILED (failures=1); 1 test(s): g2")
        self.assertEqual([(line.split()[0], line[9:71].rstrip(), line[72:]) for line in lines[3:5]],
                         [("UNJUDGED", "near: g takes three times", "the whole suite does not pass without a mutant"),
                          ("UNJUDGED", "near: h takes four", "the whole suite does not pass without a mutant")])
        self.assertEqual(lines[-3:], ["judged by their nearest tests alone: 1; by the whole suite: 2", "3 mutants, 2 survived",
                                      "the whole suite does not pass without a mutant: what the nearest tests killed stands, and nothing else is judged"])
        self.assertEqual(rc, 2)
        for copy in copies:
            self.assertFalse(copy.parent.exists())

    def test_the_whole_suite_without_a_mutant_is_run_once_and_with_the_mutant_taken_out(self) -> None:
        from unittest import mock
        m0 = tool()
        real, seen = m0.subprocess.run, []

        def run(cmd, **kw):
            if "discover" in cmd and "-p" not in cmd:                       # a run of the whole suite: what the source held as it began
                seen.append((Path(kw["cwd"]) / "src.py").read_text())
            return real(cmd, **kw)
        mutants = [self.MUTANTS[1], self.MUTANTS[2], self.MUTANTS[4]]      # three that are given the whole suite
        with mock.patch("subprocess.run", run):
            rc, lines, copies, m = self.run_tool(mutants=mutants)
        self.assertEqual(seen.count(SRC), 1, "without a mutant once, whichever copy asked first")
        self.assertEqual(sorted(x for x in seen if x != SRC), sorted(SRC.replace(old, new) for _, _, old, new in mutants), "and once with each mutant in")
        self.assertEqual([line for line in lines if line.startswith("unmutated:")], ["unmutated: Ran 4 OK; 0 test(s): "])
        self.assertEqual(lines[1], "unmutated: Ran 4 OK; 0 test(s): ", "said before the first line the whole suite gave")

    def test_a_copy_that_is_not_what_it_was_is_said_though_every_test_passes_in_it(self) -> None:
        """What the whole suite in each copy could not say: a file of the copy that was changed and that no test asks
        about. Here a test of the near file writes into a file that was in the tree when the copies were made."""
        root = self.tree()
        (root / "notes.txt").write_text("as made\n")
        (root / "tests" / "test_near.py").write_text(NEAR + "\n    def test_writes(self):\n        (Path(__file__).resolve().parents[1] / \"notes.txt\").write_text(\"written over\\n\")\n")
        rc, lines, copies, m = self.run_tool(root=root, mutants=self.MUTANTS[:1] + [("src.py", "near: f adds three", "x + 1", "x + 3")])
        self.assertEqual([line.split()[0] for line in lines[1:3]], ["KILLED", "KILLED"])
        self.assertEqual(lines[3], "restored: BUT 2 cop(ies) differ: 1 file(s) are not what they were when the copy was made: notes.txt")
        self.assertEqual((rc, lines[-1]), (1, "2 mutants, 0 survived"))

    def test_what_a_tree_holds_and_what_of_it_is_not_what_it_was(self) -> None:
        import hashlib
        import os
        root = self.tree()
        m = tool()
        os.symlink("src.py", root / "link.py")
        held = m.sums(root)
        self.assertEqual(set(held), {"src.py", "link.py", "tests/test_near.py", "tests/test_far.py", "tests/test_empty.py"})
        self.assertEqual((held["src.py"], held["link.py"]), (hashlib.sha256(SRC.encode()).hexdigest(), "link src.py"))
        self.assertEqual(m.unlike(root, held), [])
        (root / "src.py").write_text(SRC.replace("x + 1", "x + 2"))        # a mutant left in
        (root / "tests" / "test_far.py").unlink()
        (root / "new.txt").write_text("new")
        (root / "link.py").unlink(); os.symlink("tests", root / "link.py")
        self.assertEqual(m.unlike(root, held), ["link.py", "new.txt", "src.py", "tests/test_far.py"])

    def test_copies_that_were_not_made_alike_stop_the_run(self) -> None:
        root = self.tree()
        made: list[int] = []
        import shutil
        import scratch_dirs
        from unittest import mock

        def scratch() -> Path:
            copy = Path(scratch_dirs.mkdtemp(prefix="smtool_copy_")) / "tree"
            shutil.copytree(root, copy)
            if made:
                (copy / "src.py").write_text(SRC + "# the tree was changed while the tool ran\n")
            made.append(1)
            return copy
        import contextlib
        import io
        m = tool()
        said = io.StringIO()
        with mock.patch.object(m, "MUTANTS", self.MUTANTS[:2]), mock.patch.object(m, "scratch", scratch), mock.patch.object(m, "NEAREST", [("near:", None, ("test_near.py",))]), \
                mock.patch.object(m.sys, "argv", ["mutants.py"]), contextlib.redirect_stdout(said), \
                mock.patch.dict("os.environ", {"SM_MUTANT_JOBS": "2", "SM_MUTANT_FROM": "0", "SM_MUTANT_TO": "", "SM_MUTANT_RANGES": "", "SM_MUTANT_WHOLE": ""}):
            rc = m.main()
        self.assertEqual((rc, said.getvalue().splitlines()[-1]),
                         (2, "the scratch copies were not made alike: the tree changed while they were made; nothing below would mean anything"))
        self.assertEqual((m.MADE, m.HELD), ({}, {}))

    def test_a_copy_is_made_as_it_was_and_what_was_in_it_stays(self) -> None:
        root = self.tree()
        m = tool()
        made = m.within(root)
        self.assertEqual(made, {"src.py", "tests", "tests/test_near.py", "tests/test_far.py", "tests/test_empty.py"})
        self.assertEqual(m.as_made(root, made), [], "nothing was left: nothing is taken out")
        (root / "built" / "twin").mkdir(parents=True)
        for name in ("built/image.bin", "built/twin/twin", "tests/left.json", "left.txt"):
            (root / name).write_text("left")
        (root / "src.py").write_text(SRC + "# changed\n")
        self.assertEqual(sorted(m.as_made(root, made)), ["built", "left.txt", "tests/left.json"], "a directory that was left is named once, with all in it")
        self.assertEqual(m.within(root), made)
        self.assertEqual((root / "src.py").read_text(), SRC + "# changed\n", "a file that was there is not touched: the mutant is in one")
        self.assertEqual(m.as_made(root, made), [])

    def test_a_tree_that_is_no_copy_of_the_run_is_left_as_it_is(self) -> None:
        root = self.tree()
        m = tool()
        (root / "tests" / "test_near.py").write_text(NEAR + LEAVES)
        self.assertEqual(m.suite(root, ("test_near.py",)), (False, "Ran 3 OK; 0 test(s): "))
        self.assertEqual(m.suite(root, ("test_near.py",))[1], "Ran 3 FAILED (failures=1); 1 test(s): nothing_was_left", "the file the first run left is there")
        with mock_made(m, root, m.within(root) - {"built", "built/left.txt"}):
            self.assertEqual(m.suite(root, ("test_near.py",)), (False, "Ran 3 OK; 0 test(s): "), "in a copy of the run it is taken out first")

    def test_several_test_files_are_run_as_one(self) -> None:
        root = self.tree()
        m = tool()
        self.assertEqual(m.suite(root, ("test_near.py",)), (False, "Ran 2 OK; 0 test(s): "))
        self.assertEqual(m.suite(root, ("test_near.py", "test_far.py")), (False, "Ran 4 OK; 0 test(s): "))
        self.assertEqual(m.suite(root), (False, "Ran 4 OK; 0 test(s): "))
        (root / "src.py").write_text(SRC.replace("x * 2", "x * 5"))
        self.assertEqual(m.suite(root, ("test_near.py",)), (False, "Ran 2 OK; 0 test(s): "), "the far file is not run")
        self.assertEqual(m.suite(root, ("test_near.py", "test_far.py")), (True, "Ran 4 FAILED (failures=2); 2 test(s): g, g2"))
        self.assertEqual(m.suite(root, ("test_far.py", "test_near.py"))[0], True)
        # a file that ran nothing is not made up for by one that did: neither passed nor killed
        for files in (("test_far.py", "test_empty.py"), ("test_empty.py", "test_far.py"), ("test_far.py", "test_gone.py")):
            killed, summary = m.suite(root, files)
            self.assertEqual((killed, m.passed(summary), summary), (False, False, "Ran 2 no result; 2 test(s): g, g2"), files)
        bar = "-" * 70
        ok, failed, none = f"..\n{bar}\nRan 2 tests in 0.1s\n\nOK (skipped=1)\n", f"F\nFAIL: test_x (a.B.test_x)\n{bar}\nRan 3 tests in 0.1s\n\nFAILED (failures=1)\n", "Traceback\n"
        self.assertEqual(m.several([ok, ok]), (False, "Ran 4 OK (skipped=1); 0 test(s): "))
        self.assertEqual(m.several([ok, failed]), (True, "Ran 5 FAILED (failures=1); 1 test(s): x"))
        self.assertEqual(m.several([failed, none]), (False, "Ran 3 no result; 1 test(s): x"))
        self.assertEqual(m.several([f"{bar}\nRan 0 tests in 0.0s\n\nOK\n", failed]), (False, "Ran 3 no result; 1 test(s): x"))


if __name__ == "__main__":
    unittest.main()
