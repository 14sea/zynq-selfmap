"""The PL designs and their copies in git — host/stage_designs.py, docs/s2_plan.md, section 24.

Found by review (2026-11-21): build/ is not in git, the tests read both designs from it, and a clean copy of the
repository could run almost none of them. Each design now has a copy in git, a record of its hash that is not that
copy, and one program that puts it where it is looked for.
"""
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
import build_ready  # noqa: E402
import scratch_dirs  # noqa: E402
import s1a_run  # noqa: E402
import stage_designs  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TheCopiesInGit(unittest.TestCase):
    def test_each_copy_is_the_file_its_record_names_and_the_file_the_sets_declare(self) -> None:
        carrier, s2a, s2b, s3a, s3b = stage_designs.designs()
        self.assertEqual((carrier["name"], s2a["name"], s2b["name"], s3a["name"], s3b["name"]), ("carrier.bit", "s2a.bit", "s2b.bit", "s3a.bit", "s3b.bit"))
        self.assertEqual(len({carrier["sha256"], s2a["sha256"], s2b["sha256"], s3a["sha256"], s3b["sha256"]}), 5, "five designs, five files")
        for d in (carrier, s2a, s2b, s3a, s3b):
            self.assertEqual((sha(d["copy"]), d["copy"].stat().st_size), (d["sha256"], d["bytes"]), d["name"])
        # the carrier: the hash the known frames were read under (zynq-psmap's record), which every set with the carrier declares
        known = json.loads((ROOT / "data" / "known_frames_17A6.json").read_text())["pl_design"]
        self.assertEqual((carrier["sha256"], carrier["bytes"]), (known["sha256"], known["bytes"]))
        # s2a: what its build recorded, which the sets of S2.1 and S2.2 declare, and the file that was on the board
        build_ready.ready()
        for stage, d in (("s1b4", carrier), ("s2_0", carrier), ("s2_1", s2a), ("s2_2", s2a), ("s2_5f", s2b), ("s3_1r", s3a), ("s3_1c", s3a)):
            declared = json.loads(s1a_run.STAGES[stage]["expected"].read_text())["pl_design"]
            self.assertEqual((declared["sha256"], declared["bytes"]), (d["sha256"], d["bytes"]), stage)
            self.assertEqual(s1a_run.pl_file({"pl_design": declared}), d["staged"], stage)

    def test_the_copies_are_tracked_and_the_staged_files_are_not(self) -> None:
        asked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--", "imported", "evidence/s2_1_17A6_2026-11-20", "evidence/s2_5_build_2026-11-23", "evidence/s3_1_build_2026-11-30", "evidence/s3_4_build_2026-12-02", "evidence/s5_0_build_2026-12-15", "evidence/s5_6_build_2026-12-20", "evidence/bram_0_build_2026-12-21", "evidence/bram_5_build_2026-12-23", "build"],
                               capture_output=True, text=True)
        tracked = asked.stdout.split()
        if asked.returncode or not tracked:
            self.skipTest("not a git checkout (an archive, or a copy made for a mutant): nothing to ask")
        self.assertIn("imported/fabricmap/carrier.bit", tracked)
        self.assertIn("evidence/s2_1_17A6_2026-11-20/s2a.bit", tracked)
        self.assertIn("evidence/s2_5_build_2026-11-23/s2b.bit", tracked)
        self.assertIn("evidence/s3_1_build_2026-11-30/s3a.bit", tracked)
        self.assertIn("evidence/s3_4_build_2026-12-02/s3b.bit", tracked)
        self.assertEqual(sorted(f for f in tracked if f.startswith("evidence/s5_0_build_2026-12-15/") and f.endswith(".bit")),
                         sorted(str(d["copy"].relative_to(ROOT)) for d in stage_designs.family()))
        self.assertEqual(sorted(f for f in tracked if f.startswith("evidence/s5_6_build_2026-12-20/") and f.endswith(".bit")),
                         sorted(str(d["copy"].relative_to(ROOT)) for d in stage_designs.family_b()))
        self.assertEqual([f for f in tracked if f.startswith("evidence/bram_0_build_2026-12-21/") and f.endswith(".bit")],
                         [str(d["copy"].relative_to(ROOT)) for d in stage_designs.of_bram()])
        self.assertEqual([f for f in tracked if f.startswith("evidence/bram_5_build_2026-12-23/") and f.endswith(".bit")],
                         [str(d["copy"].relative_to(ROOT)) for d in stage_designs.of_bram_b()])
        self.assertFalse([f for f in tracked if f.startswith("build/")])

    def test_what_is_staged_here_is_what_the_copies_hold(self) -> None:
        stage_designs.stage()
        for d in stage_designs.designs() + stage_designs.family() + stage_designs.family_b() + stage_designs.of_bram() + stage_designs.of_bram_b():
            self.assertEqual(d["staged"].read_bytes(), d["copy"].read_bytes(), d["name"])


class TheReadinessStep(unittest.TestCase):
    def test_no_test_class_makes_build_ready_once_for_all_its_tests(self) -> None:
        """The step that makes build/ ready is the image's own tests, run as a command that must succeed. A class that
        runs it in setUpClass loses all its tests when one test of the image fails: the suite then runs fewer tests,
        and the mutant tool, which counts them, calls the mutant one that did not build. One class did (found
        2026-11-21, section 25 of the S2 plan); every mutant that only the image's tests catch was BROKEN for it.
        Since 2026-12-26 a test asks for the step through tests/build_ready.py, which runs it once for a state of
        the tree (docs/bram_plan.md, section 50): asked for once for a class, it would lose the class's tests in
        the same way, so it is held to the same."""
        import ast
        for path in sorted((ROOT / "tests").glob("test_*.py")):
            tree = ast.parse(path.read_text())
            for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
                for fn in (n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in ("setUpClass", "tearDownClass")):
                    self.assertNotIn("test_prober_image", ast.unparse(fn), f"{path.name}: {cls.name}.{fn.name}")
                    self.assertNotIn("build_ready", ast.unparse(fn), f"{path.name}: {cls.name}.{fn.name}")
                    self.assertNotIn("the_set(", ast.unparse(fn), f"{path.name}: {cls.name}.{fn.name}")    # the same step by another name: it runs
            for fn in (n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("setUpModule", "tearDownModule")):   # the image's tests
                self.assertNotIn("test_prober_image", ast.unparse(fn), f"{path.name}: {fn.name}")
                self.assertNotIn("build_ready", ast.unparse(fn), f"{path.name}: {fn.name}")
                self.assertNotIn("the_set(", ast.unparse(fn), f"{path.name}: {fn.name}")


class Staging(unittest.TestCase):
    """On a made-up tree with the same places and small files."""

    def setUp(self) -> None:
        self.root = Path(scratch_dirs.mkdtemp(prefix="smstage_"))
        self.files = {"carrier.bit": b"the carrier" * 7, "s2a.bit": b"the probe design" * 5, "s2b.bit": b"the second probe design" * 3,
                      "s3a.bit": b"the third probe design" * 2, "s3b.bit": b"the fourth probe design" * 4,
                      "s5a_zero.bit": b"a member of the family" * 2, "s5a_w1.bit": b"another member of it" * 2,
                      "s5b_p0.bit": b"a member of the second family" * 3, "s5b_p3.bit": b"another member of the second" * 2,
                      "bram_a.bit": b"the design of the stage BRAM" * 5, "bram_b.bit": b"its second design" * 9}
        (self.root / "imported" / "fabricmap").mkdir(parents=True)
        (self.root / "pl" / "s2a").mkdir(parents=True)
        (self.root / "pl" / "s2b").mkdir(parents=True)
        (self.root / "pl" / "s3a").mkdir(parents=True)
        (self.root / "pl" / "s3b").mkdir(parents=True)
        (self.root / "evidence" / "s3_4_build_2026-12-02").mkdir(parents=True)
        (self.root / "evidence" / "s3_4_build_2026-12-02" / "s3b.bit").write_bytes(self.files["s3b.bit"])
        (self.root / "evidence" / "s2_1_17A6_2026-11-20").mkdir(parents=True)
        (self.root / "evidence" / "s2_5_build_2026-11-23").mkdir(parents=True)
        (self.root / "evidence" / "s2_5_build_2026-11-23" / "s2b.bit").write_bytes(self.files["s2b.bit"])
        (self.root / "evidence" / "s3_1_build_2026-11-30").mkdir(parents=True)
        (self.root / "evidence" / "s3_1_build_2026-11-30" / "s3a.bit").write_bytes(self.files["s3a.bit"])
        (self.root / "imported" / "fabricmap" / "carrier.bit").write_bytes(self.files["carrier.bit"])
        (self.root / "evidence" / "s2_1_17A6_2026-11-20" / "s2a.bit").write_bytes(self.files["s2a.bit"])
        record = lambda data: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}   # noqa: E731
        (self.root / "imported" / "fabricmap" / "IMPORT.json").write_text(json.dumps({"files": {"carrier.bit": record(self.files["carrier.bit"])}}))
        (self.root / "pl" / "s2a" / "build.json").write_text(json.dumps({"bitstream": record(self.files["s2a.bit"])}))
        (self.root / "pl" / "s2b" / "build.json").write_text(json.dumps({"bitstream": record(self.files["s2b.bit"])}))
        (self.root / "pl" / "s3a" / "build.json").write_text(json.dumps({"bitstream": record(self.files["s3a.bit"])}))
        (self.root / "pl" / "s3b" / "build.json").write_text(json.dumps({"bitstream": record(self.files["s3b.bit"])}))
        (self.root / "pl" / "s5a").mkdir(parents=True)
        (self.root / "evidence" / "s5_0_build_2026-12-15").mkdir(parents=True)
        for m in ("zero", "w1"):
            (self.root / "evidence" / "s5_0_build_2026-12-15" / f"s5a_{m}.bit").write_bytes(self.files[f"s5a_{m}.bit"])
        (self.root / "pl" / "s5a" / "build.json").write_text(json.dumps({"members": {m: dict(record(self.files[f"s5a_{m}.bit"]), file=f"s5a_{m}.bit") for m in ("zero", "w1")}}))
        (self.root / "pl" / "s5b").mkdir(parents=True)
        (self.root / "evidence" / "s5_6_build_2026-12-20").mkdir(parents=True)
        for m in ("p0", "p3"):
            (self.root / "evidence" / "s5_6_build_2026-12-20" / f"s5b_{m}.bit").write_bytes(self.files[f"s5b_{m}.bit"])
        (self.root / "pl" / "s5b" / "build.json").write_text(json.dumps({"members": {m: dict(record(self.files[f"s5b_{m}.bit"]), file=f"s5b_{m}.bit") for m in ("p0", "p3")}}))
        (self.root / "pl" / "bram_a").mkdir(parents=True)
        (self.root / "evidence" / "bram_0_build_2026-12-21").mkdir(parents=True)
        (self.root / "evidence" / "bram_0_build_2026-12-21" / "bram_a.bit").write_bytes(self.files["bram_a.bit"])
        (self.root / "pl" / "bram_a" / "build.json").write_text(json.dumps({"bitstream": dict(record(self.files["bram_a.bit"]), file="bram_a.bit")}))
        (self.root / "pl" / "bram_b").mkdir(parents=True)
        (self.root / "evidence" / "bram_5_build_2026-12-23").mkdir(parents=True)
        (self.root / "evidence" / "bram_5_build_2026-12-23" / "bram_b.bit").write_bytes(self.files["bram_b.bit"])
        (self.root / "pl" / "bram_b" / "build.json").write_text(json.dumps({"bitstream": dict(record(self.files["bram_b.bit"]), file="bram_b.bit")}))
        self.staged = {name: self.root / "build" / "pl" / name for name in self.files}

    def test_what_is_missing_is_staged_and_said(self) -> None:
        done = stage_designs.stage(self.root)
        self.assertEqual({n: p.read_bytes() for n, p in self.staged.items()}, self.files)
        self.assertEqual([line.split(":")[0] for line in done], ["carrier.bit", "s2a.bit", "s2b.bit", "s3a.bit", "s3b.bit", "s5a_zero.bit", "s5a_w1.bit", "s5b_p0.bit", "s5b_p3.bit", "bram_a.bit", "bram_b.bit"])
        self.assertTrue(all("staged from" in line for line in done), done)
        self.assertTrue(all("already staged, left as it is" in line for line in stage_designs.stage(self.root)))

    def test_a_design_that_is_there_is_left_as_it_is_whatever_it_is(self) -> None:
        self.staged["s2a.bit"].parent.mkdir(parents=True)
        self.staged["s2a.bit"].write_bytes(b"built again since")
        stage_designs.stage(self.root)
        self.assertEqual((self.staged["s2a.bit"].read_bytes(), self.staged["carrier.bit"].read_bytes()), (b"built again since", self.files["carrier.bit"]))

    def test_a_copy_that_is_not_what_its_record_says_is_refused_and_nothing_of_it_is_written(self) -> None:
        copy = self.root / "evidence" / "s2_1_17A6_2026-11-20" / "s2a.bit"
        for name, damage in (("one byte changed", lambda b: b[:3] + bytes([b[3] ^ 1]) + b[4:]), ("one byte more", lambda b: b + b"\0"), ("cut short", lambda b: b[:-1])):
            with self.subTest(name):
                shutil.rmtree(self.root / "build", ignore_errors=True)
                copy.write_bytes(damage(self.files["s2a.bit"]))
                with self.assertRaisesRegex(ValueError, r"s2a\.bit: the copy in git \(evidence/s2_1_17A6_2026-11-20/s2a\.bit\) is not the file pl/s2a/build\.json records"):
                    stage_designs.stage(self.root)
                self.assertFalse(self.staged["s2a.bit"].exists())
        copy.unlink()
        with self.assertRaisesRegex(ValueError, r"s2a\.bit: the copy in git .* is not there"):
            stage_designs.stage(self.root)
        copy.write_bytes(self.files["s2a.bit"])
        (self.root / "evidence" / "s5_0_build_2026-12-15" / "s5a_w1.bit").write_bytes(self.files["s5a_w1.bit"][::-1])
        shutil.rmtree(self.root / "build", ignore_errors=True)
        with self.assertRaisesRegex(ValueError, r"s5a_w1\.bit: the copy in git \(evidence/s5_0_build_2026-12-15/s5a_w1\.bit\) is not the file pl/s5a/build\.json records"):
            stage_designs.stage(self.root)
        self.assertEqual((self.staged["s5a_zero.bit"].exists(), self.staged["s5a_w1.bit"].exists()), (True, False))
        (self.root / "evidence" / "s5_0_build_2026-12-15" / "s5a_w1.bit").write_bytes(self.files["s5a_w1.bit"])
        (self.root / "evidence" / "s5_6_build_2026-12-20" / "s5b_p3.bit").write_bytes(self.files["s5b_p3.bit"][::-1])   # the second family: a member that is not the one recorded
        shutil.rmtree(self.root / "build", ignore_errors=True)
        with self.assertRaisesRegex(ValueError, r"s5b_p3\.bit: the copy in git \(evidence/s5_6_build_2026-12-20/s5b_p3\.bit\) is not the file pl/s5b/build\.json records"):
            stage_designs.stage(self.root)
        self.assertEqual((self.staged["s5a_w1.bit"].exists(), self.staged["s5b_p0.bit"].exists(), self.staged["s5b_p3.bit"].exists()), (True, True, False))
        (self.root / "evidence" / "s5_6_build_2026-12-20" / "s5b_p3.bit").write_bytes(self.files["s5b_p3.bit"])
        (self.root / "evidence" / "bram_0_build_2026-12-21" / "bram_a.bit").write_bytes(self.files["bram_a.bit"][::-1])   # the design of the stage BRAM: not the one recorded
        shutil.rmtree(self.root / "build", ignore_errors=True)
        with self.assertRaisesRegex(ValueError, r"bram_a\.bit: the copy in git \(evidence/bram_0_build_2026-12-21/bram_a\.bit\) is not the file pl/bram_a/build\.json records"):
            stage_designs.stage(self.root)
        self.assertEqual((self.staged["s5b_p3.bit"].exists(), self.staged["bram_a.bit"].exists()), (True, False))
        (self.root / "evidence" / "bram_0_build_2026-12-21" / "bram_a.bit").write_bytes(self.files["bram_a.bit"])
        (self.root / "evidence" / "bram_5_build_2026-12-23" / "bram_b.bit").unlink()                            # its second design: no copy
        shutil.rmtree(self.root / "build", ignore_errors=True)
        with self.assertRaisesRegex(ValueError, r"bram_b\.bit: the copy in git \(evidence/bram_5_build_2026-12-23/bram_b\.bit\) is not there"):
            stage_designs.stage(self.root)
        self.assertEqual((self.staged["bram_a.bit"].exists(), self.staged["bram_b.bit"].exists()), (True, False))
        (self.root / "evidence" / "bram_5_build_2026-12-23" / "bram_b.bit").write_bytes(self.files["bram_b.bit"])
        (self.root / "imported" / "fabricmap" / "carrier.bit").write_bytes(b"another carrier")
        shutil.rmtree(self.root / "build", ignore_errors=True)
        with self.assertRaisesRegex(ValueError, r"carrier\.bit: the copy in git \(imported/fabricmap/carrier\.bit\) is not the file imported/fabricmap/IMPORT\.json records"):
            stage_designs.stage(self.root)
        self.assertFalse((self.root / "build").exists())

    def test_the_command(self) -> None:
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "stage_designs.py")], capture_output=True, text=True)
        self.assertEqual((p.returncode, [ln.split(":")[0] for ln in p.stdout.splitlines()]), (0, ["carrier.bit", "s2a.bit", "s2b.bit", "s3a.bit", "s3b.bit"] + [d["name"] for d in stage_designs.family() + stage_designs.family_b() + stage_designs.of_bram() + stage_designs.of_bram_b()]))


if __name__ == "__main__":
    unittest.main()
