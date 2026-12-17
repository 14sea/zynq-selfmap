"""The check a frame carries of its own content — docs/s5_plan.md, section 18 (host/check_word.py): the map made again from
the stored frames, held to the stored reads, and what the program refuses."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import check_word as W  # noqa: E402
import scratch_dirs  # noqa: E402

STORED = json.loads(W.MAP.read_text())
FRAME, REC, DATA, FARBLK = 101, 480, W.DATA, W.FARBLK


def fr(*bits) -> tuple:
    f = [0] * FRAME
    for w, b in bits:
        f[w] |= 1 << b
    return tuple(f)


def small(columns: dict, word: int = 50, bits: int = 2) -> W.Check:
    """A map with these columns and no other."""
    return W.Check({"word": word, "bits": bits, "columns": [f"{columns[p]:#x}" if p in columns else None for p in range(W.PLACES)]})


def result(records, stage: int = 9) -> list[int]:
    """A made-up stored result: `records` a list of (words of the record to set, frames, bit 5 shown)."""
    words = [0] * 64
    words[3], words[7], words[34] = len(records), 64, stage
    for at, frames, shown in records:
        r = [0] * REC
        r[14], r[FARBLK + 7] = len(frames), 0x50023004 | (0x20 if shown else 0)
        for j, f in enumerate(frames):
            r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)] = f
        for i, v in at.items():
            r[i] = v
        words += r
    return words


class TheMap(unittest.TestCase):
    def test_it_is_what_the_stored_frames_give(self):
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "check_word.py"), "learn"], capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(done.stdout, W.MAP.read_text())

    def test_what_it_is(self):
        self.assertEqual((STORED["word"], STORED["bits"], STORED["contents"], STORED["that_made_the_map"], STORED["that_had_to_follow"]), (50, 13, 5640, 3208, 2432))
        columns = {p: int(c, 16) for p, c in enumerate(STORED["columns"]) if c is not None}
        self.assertEqual((len(columns), STORED["places_with_a_column"]), (3208, 3208))
        self.assertEqual((len(set(columns.values())), STORED["different_columns"]), (3208, 3208), "no two places are taken for each other")
        self.assertTrue(all(bin(c).count("1") % 2 for c in columns.values()), "an odd number of places never cancels")
        self.assertEqual(STORED["columns_with_an_odd_number_of_ones"], 3208)
        self.assertEqual(STORED["columns_with_one_one"], 0)
        without = [p for p in range(W.PLACES) if p not in columns]
        self.assertEqual([divmod(p, 32) for p in without], [(50, b) for b in (*range(13), 13, 15, 16, 17, 19, 24, 26, 27, 28, 29, 31)], "the check itself, and places no stored frame sets")
        self.assertEqual(STORED["places_without_one"], [f"{p // 32}/{p % 32}" for p in without if p % 32 >= 13])

    def test_solved_from_frames(self):
        a, b, c = (1, 1), (2, 2), (3, 3)
        m = W.learn([fr(), fr(a, (50, 0)), fr(a, b, (50, 1)), fr(b, c), fr(b, (50, 0), (50, 1)), fr()], 50, 2)
        self.assertEqual((m["contents"], m["that_made_the_map"], m["that_had_to_follow"]), (5, 3, 2), "a content counts once; one is empty, one follows from two others")
        self.assertEqual({p: v for p, v in enumerate(m["columns"]) if v is not None}, {33: "0x0001", 66: "0x0003", 99: "0x0003"})
        m = W.learn([fr(a, b, (50, 1))], 50, 2)
        self.assertEqual([v for v in m["columns"] if v], [], "two places only ever seen together have no columns")
        with self.assertRaisesRegex(ValueError, "contradicts the others"):
            W.learn([fr(a, (50, 0)), fr(b), fr(a, b)], 50, 2)
        m = W.learn([fr((50, 2), (50, 1))], 50, 2)
        self.assertEqual({p: v for p, v in enumerate(m["columns"]) if v is not None}, {50 * 32 + 2: "0x0002"}, "a bit of that word above the check is content")

    def test_where_the_check_lies(self):
        cells = {(0x10, 1, 1)}
        self.assertEqual(W.check_places({0x10: [fr(), fr((1, 1), (50, 0)), fr((50, 1))], 0x11: [fr((7, 7))]}, cells), (50, 2))
        for there, text in (([fr(), fr((50, 1))], r"words \[50\], bits \[1\]"), ([fr(), fr((50, 0), (51, 0))], r"words \[50, 51\]"), ([fr()], r"words \[\]")):
            with self.assertRaisesRegex(ValueError, text):
                W.check_places({0x10: there}, cells)
        with self.assertRaises(ValueError):
            W.check_places({0x11: [fr(), fr((1, 1), (50, 0))]}, cells)                # the cell is of another address

    def test_a_run_that_did_not_pass_is_not_learnt_from(self):
        d = Path(scratch_dirs.mkdtemp(prefix="smcheck_"))
        (d / "run00").mkdir()
        (d / "run00" / "run.json").write_text('{"verdict": "FAIL"}')
        with self.assertRaisesRegex(ValueError, "no passing run"):
            W.stored_frames([d])


class TheSyndrome(unittest.TestCase):
    def test_of_a_frame(self):
        c = small({33: 1, 66: 3, 50 * 32 + 5: 2})
        self.assertEqual([c.syndrome(f) for f in (fr(), fr((1, 1)), fr((1, 1), (50, 0)), fr((1, 1), (2, 2)), fr((1, 1), (2, 2), (50, 1)), fr((50, 5)), fr((50, 5), (50, 1)))], [0, 1, 0, 2, 0, 2, 0])
        self.assertIsNone(c.syndrome(fr((1, 1), (3, 3))), "a place without a column")
        self.assertEqual(c.syndrome(list(fr((1, 1)))), 1)
        with self.assertRaisesRegex(ValueError, "a frame of 100 words"):
            c.syndrome([0] * 100)

    def test_of_a_read(self):
        c = small({33: 1})
        good, off, unknown = fr((1, 1), (50, 0)), fr((1, 1)), fr((3, 3))
        self.assertEqual([c.raises(x) for x in ([good, good], [good, off], [off, unknown], [unknown, good])], [False, True, True, None])

    def test_what_is_no_map(self):
        with self.assertRaisesRegex(ValueError, "a map of 5 places"):
            W.Check({"word": 50, "bits": 2, "columns": [None] * 5})
        with self.assertRaisesRegex(ValueError, "a column for a place of the check itself"):
            small({50 * 32 + 1: 1})
        small({50 * 32 + 2: 1})


class TheStoredReads(unittest.TestCase):
    """Held to bit 5 after every stored read of a run stored up to S5.5; runs stored later are judged by their own judges."""

    def test_bit_5_is_as_the_map_says(self):
        held = json.loads((W.MAP.parent / "held.json").read_text())
        got = W.hold(W.stored_map())
        self.assertEqual({d: got["by_step"].get(d) for d in held["by_step"]}, held["by_step"], "what was stored then, word for word")
        self.assertEqual([held[x] for x in ("said_and_not_shown", "said_not_and_shown", "nothing_said_and_shown", "nothing_said_and_not_shown")], [0] * 4)
        self.assertEqual(held["said_and_shown"] + held["said_not_and_not_shown"], held["reads"])
        self.assertGreaterEqual(got["reads"], held["reads"], "a run stored since may have the bit otherwise: that is a finding, and no fault of the map as it was made")
        self.assertEqual((held["runs"], held["reads"], held["said_and_shown"], held["said_not_and_not_shown"]), (204, 60446, 7809, 52637))
        learnt = {d.name for d in W.LEARNT_FROM}
        self.assertEqual(sum(sum(v.values()) for d, v in held["by_step"].items() if d not in learnt), 53786, "reads of runs the map was not made from")

    def test_which_records_are_reads_of_frames(self):
        f = fr((1, 1))
        records = [({15: 3}, [f], True), ({15: 0x400}, [f, f], False), ({15: 0x402}, [f], True),
                   ({1: 1}, [f], True), ({2: 0x21}, [f], True), ({15: 0x200}, [f], True), ({15: 0x403}, [f], True), ({0: 1 << 23}, [f], True), ({14: 0}, [], True), ({14: 4}, [], True)]
        self.assertEqual(list(W.reads_of(result(records))), [([f], True), ([f, f], False), ([f], True)])
        self.assertEqual(list(W.reads_of(result(records, stage=7))), [], "a stage that did not read the status after a read")
        self.assertEqual(list(W.reads_of(result(records)[:-1])), [], "cut short")
        self.assertEqual(list(W.reads_of([0] * 10)), [])

    def test_what_is_held_and_how_it_is_counted(self):
        import struct
        d = Path(scratch_dirs.mkdtemp(prefix="smheld_"))
        good, off, unknown = fr((1, 1), (50, 0)), fr((1, 1)), fr((3, 3))
        for name, reads, verdict in (("a/run00", [(good, False), (off, True), (off, False)], True), ("a/run01", [(good, True)], True), ("b", [(unknown, True), (unknown, False), (off, True)], True),
                                     ("c", [(good, True)], False), ("d", [], True)):
            (d / name).mkdir(parents=True)
            w = result([({}, [f], shown) for f, shown in reads])
            (d / name / "result.bin").write_bytes(struct.pack("<%dI" % len(w), *w))
            if verdict:
                (d / name / "verdict.json").write_text("{}")
        self.assertEqual(W.hold(small({33: 1}), d), {
            "runs": 3, "reads": 7, "said_and_shown": 2, "said_not_and_not_shown": 1, "said_and_not_shown": 1, "said_not_and_shown": 1, "nothing_said_and_shown": 1, "nothing_said_and_not_shown": 1,
            "by_step": {"a": {"said_and_shown": 1, "said_not_and_not_shown": 1, "said_and_not_shown": 1, "said_not_and_shown": 1},
                        "b": {"said_and_shown": 1, "nothing_said_and_shown": 1, "nothing_said_and_not_shown": 1}}})
        (d / "b" / "result.bin").write_bytes(b"abc")
        with self.assertRaisesRegex(ValueError, "not a whole number of words"):
            W.hold(small({33: 1}), d)

    def test_the_command(self):
        self.assertEqual(subprocess.run([sys.executable, "-B", str(ROOT / "host" / "check_word.py")], capture_output=True).returncode, 2)
        empty = Path(scratch_dirs.mkdtemp(prefix="smmap_")) / "m.json"
        empty.write_text(json.dumps({"word": 50, "bits": 13, "columns": [None] * 7}))
        done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "check_word.py"), "hold", str(empty)], capture_output=True, text=True)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("a map of 7 places", done.stderr)


if __name__ == "__main__":
    unittest.main()
