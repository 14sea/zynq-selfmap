"""B2: stored runs of 17A6 taken again by their judges and held together (host/b2_compare.py;
docs/second_board_plan.md, section 3).

A stored run of 17A6, and beside it a copy with words of the result changed: a run of another die that no board
made. This is where the comparison meets the judges and the sets as they are; what it does with what they give is
held on made-up runs in tests/test_b2_compare.py, and all the runs of the plan in tests/test_board_evidence.py.
No board is used, no database is read and nothing is graded."""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import struct
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import b2_compare as c  # noqa: E402
import build_ready  # noqa: E402
import s1a_run  # noqa: E402
import scratch_dirs  # noqa: E402
from s1b0_judge import DATA, FARBLK, FRAME, REC  # noqa: E402

EVIDENCE = ROOT / "evidence"
BRAM_3, S3_4, CONTROL = EVIDENCE / "bram_3_17A6" / "run00", EVIDENCE / "s3_4_part2_17A6" / "run01", EVIDENCE / "bram_13_17A6" / "run00"
DIE_LOW = 0x63258854                                 # the low word of the number 17A6's design reads: once in a result that has it
PLAN_S_IMAGE = {"cmd": "crc32 02000000 6324", "reply": "crc32 02000000 6324\r\ncrc32 for 02000000 ... 02006323 ==> 51845404\r\nZynq> "}


def a_copy(run: Path, words=None, record=None, image: bool = True, recovered: bool = False) -> Path:
    """A stored run as a run of its own, in a directory of the test: the set kept beside it, its record, its lists and
    its result. `words` changes the result's words and `record` the record; `image` gives the record the image the
    plan names, as a run of the second die has it; `recovered` puts the result beside the run, as one read back from
    the card lies."""
    home = Path(scratch_dirs.mkdtemp(prefix="smb2_"))
    d = home / run.name
    d.mkdir()
    for kept in run.parent.glob("expected*.json"):
        shutil.copy(kept, home / kept.name)
    for name in c.LISTS:
        if (run / name).is_file():
            shutil.copy(run / name, d / name)
    rec = json.loads((run / "run.json").read_text())
    if image:
        for s in rec["steps"]:
            if s["what"] == c.IMAGE_STEP:
                s.update(PLAN_S_IMAGE)
    if record is not None:
        record(rec)
    (d / "run.json").write_text(json.dumps(rec))
    raw = (run / "result.bin").read_bytes()
    w = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
    if words is not None:
        words(w)
    where = d if not recovered else d.with_name(d.name + "_recovered")
    where.mkdir(exist_ok=True)
    (where / "result.bin").write_bytes(struct.pack("<%dI" % len(w), *w))
    return d


def another_die(w: list[int]) -> None:
    """The one word of a result that is the low word of 17A6's number, made another."""
    at = [i for i, x in enumerate(w) if x == DIE_LOW]
    assert len(at) == 1, at
    w[at[0]] ^= 0x00000100


def both(*changes):
    def change(w: list[int]) -> None:
        for one in changes:
            one(w)
    return change


def record_at(w: list[int], i: int) -> int:
    """Where record i begins in a result."""
    return w[7] + i * REC


def the_first_read(run: Path) -> int:
    """The first record of a stored run that read frames of its list."""
    verdict = json.loads((run / "verdict.json").read_text())
    return next(r["index"] for r in verdict["records"] if r["kind"] == "target" and r["frames"])


class AStoredRunTakenAgain(unittest.TestCase):
    def stored(self, run: Path) -> dict:
        return json.loads((run / "verdict.json").read_text())

    def test_the_first_run_of_all_whose_record_names_no_set(self) -> None:
        build_ready.ready()
        run = EVIDENCE / "s1a_17A6_2026-11-13" / "run1"
        got = c.judged(run)
        self.assertEqual((got["stage"], got["dir"], len(got["words"]), got["record"]["card_file"]), ("s1a", run, 2990, "saf77233.bin"))
        self.assertEqual(got["verdict"], self.stored(run))

    def test_a_run_with_a_plan_is_judged_by_its_plan_and_a_share_of_it_by_its_share(self) -> None:
        build_ready.ready()
        for run in (BRAM_3, EVIDENCE / "s2_3_17A6_2026-11-23" / "run01", EVIDENCE / "s2_3_17A6_2026-11-23" / "run02", S3_4):
            self.assertEqual(c.judged(run)["verdict"], self.stored(run), run)
        self.assertEqual(c.judged(BRAM_3)["stage"], "bram_3_0")

    def test_a_run_of_a_share_of_the_census_and_a_run_that_was_given_where_to_begin(self) -> None:
        build_ready.ready()
        for run in (EVIDENCE / "s2_2_17A6_2026-11-22" / "run03", EVIDENCE / "s1b4_17A6_2026-11-18" / "run05"):
            got = c.judged(run)
            self.assertEqual((got["verdict"]["verdict"], got["verdict"]), ("PASS", self.stored(run)), run)

    def test_the_start_and_the_word_for_cor1_its_record_names_are_what_the_judge_is_given(self) -> None:
        build_ready.ready()
        def start(rec: dict) -> None:
            rec["chain"]["start"] = "0x0080013c"
        def cor1(rec: dict) -> None:
            rec["cor1"]["word"] = "00000100"
        for run, change in ((EVIDENCE / "s1b4_17A6_2026-11-18" / "run05", start), (CONTROL, cor1)):
            plain, other = c.judged(a_copy(run))["verdict"], c.judged(a_copy(run, record=change))["verdict"]
            self.assertEqual(plain, self.stored(run), run)
            self.assertNotEqual(other["problems"], plain["problems"], run)

    def test_the_set_kept_beside_the_run_is_the_one_it_is_judged_by(self) -> None:
        build_ready.ready()
        d = a_copy(BRAM_3)
        kept = d.parent / "expected_bram_3_0.json"
        exp = json.loads(kept.read_text())
        self.assertEqual(c.judged(d)["verdict"], self.stored(BRAM_3))
        other = dict(exp, params=[f"{int(x, 16) ^ (k == 2):08x}" for k, x in enumerate(exp["params"])])
        kept.write_text(json.dumps(other))
        self.assertNotEqual(c.judged(d)["verdict"]["problems"], [])
        kept.unlink()
        (d.parent / "expected.json").write_text(json.dumps(other))                       # the name the first chains gave it
        self.assertNotEqual(c.judged(d)["verdict"]["problems"], [])
        kept.write_text(json.dumps(exp))                                                 # the set's own name comes first
        self.assertEqual(c.judged(d)["verdict"], self.stored(BRAM_3))
        kept.unlink()
        (d.parent / "expected.json").unlink()
        self.assertEqual(c.judged(d)["verdict"], self.stored(BRAM_3))                    # none kept: the set on disk

    def test_a_result_read_back_from_the_card_lies_beside_its_run(self) -> None:
        build_ready.ready()
        d = a_copy(BRAM_3, recovered=True)
        self.assertFalse((d / "result.bin").exists())
        self.assertEqual(c.judged(d)["verdict"], self.stored(BRAM_3))
        (d / "result.bin").write_bytes((BRAM_3 / "result.bin").read_bytes()[:-4])       # the run's own result comes first
        self.assertNotEqual(c.judged(d)["verdict"], self.stored(BRAM_3))

    def test_the_image_a_run_of_the_second_die_has_is_the_one_the_set_on_disk_is_of(self) -> None:
        build_ready.ready()
        image = c.image_of("s1a")
        self.assertEqual(image, {"sha256": c.IMAGE, "step": ["crc32 02000000 6324", "51845404"]})
        self.assertEqual(c.image_of("bram_17_0"), image)
        exp = json.loads(s1a_run.STAGES["bram_13_0"]["expected"].read_text())
        self.assertEqual(c.image_of("bram_13_0"), {"sha256": exp["image_sha256"], "step": [f"crc32 02000000 {exp['image_bytes']:x}", exp["image_crc32"]]})
        self.assertEqual((exp["image_bytes"], s1a_run.IMG_ADDR), (25380, 0x02000000))

    def refused(self, d: Path) -> str:
        build_ready.ready()
        with self.assertRaises(c.Refused) as e:
            c.judged(d)
        return str(e.exception)

    def test_what_is_no_stored_run_is_refused(self) -> None:
        empty = Path(scratch_dirs.mkdtemp(prefix="smb2_"))
        self.assertEqual(self.refused(empty), f"{empty}: no record of a run can be read there (FileNotFoundError)")
        (empty / "run.json").write_text("not a record {")
        self.assertEqual(self.refused(empty), f"{empty}: no record of a run can be read there (JSONDecodeError)")
        d = a_copy(BRAM_3)
        (d / "result.bin").unlink()
        self.assertEqual(self.refused(d), f"{d}: the run has no result")
        def stopped(rec: dict) -> None:
            rec["stop"] = "no prompt came back"
        d = a_copy(BRAM_3, record=stopped)
        (d / "result.bin").unlink()
        self.assertEqual(self.refused(d), f"{d}: the run has no result: no prompt came back")
        d = a_copy(BRAM_3)
        (d / "result.bin").write_bytes(b"12345")
        self.assertEqual(self.refused(d), f"{d}: the result is 5 bytes, not whole words")
        (d / "result.bin").write_bytes(b"")
        self.assertEqual(self.refused(d), f"{d}: the result is 0 bytes, not whole words")

    def test_a_set_the_run_script_makes_no_run_of_is_refused(self) -> None:
        def unknown(rec: dict) -> None:
            rec["stage"] = "no_such_set"
        def taken(rec: dict) -> None:
            rec["stage"] = "bram_18_0"
        d = a_copy(BRAM_3, record=unknown)
        self.assertEqual(self.refused(d), f"{d}: its record names the set 'no_such_set', of which the run script makes no run")
        d = a_copy(BRAM_3, record=taken)
        self.assertEqual(self.refused(d), f"{d}: its record names the set 'bram_18_0', of which the run script makes no run")
        self.assertTrue(s1a_run.STAGES["bram_18_0"]["taken"])


class ARunOfAnotherDie(unittest.TestCase):
    """A stored run of 17A6, and beside it a copy with the number of the die made another and the plan's image in its
    record: what a run of the second die is, if the die is as 17A6. Then the copy with one thing more changed."""

    def compared(self, *changes, run: Path = BRAM_3, die: int | None = None, record=None, image: bool = True, own_die: bool = False) -> dict:
        build_ready.ready()
        return c.compare_runs(run, a_copy(run, words=both(*(() if own_die else (another_die,)), *changes), record=record, image=image), die)

    def not_held(self, r: dict) -> dict:
        return {int(n): p["differences"] for n, p in r["points"].items() if not p["held"]}

    def test_a_run_that_is_as_the_run_of_17A6_holds_in_every_point(self) -> None:
        r = self.compared()
        self.assertTrue(r["holds"])
        self.assertEqual((r["schema"], r["schema_version"], r["set"], r["stored"]), ("b2_comparison", 1, "bram_3_0", "evidence/bram_3_17A6/run00"))
        self.assertEqual(r["verdict"], {"17A6": "PASS", "second": "PASS", "wanted": "PASS"})
        self.assertEqual(r["points"], {str(n): {"point": c.POINT[n], "held": True, "differences": 0, "first": []} for n in range(1, 8)})
        self.assertEqual(r["die"], {"17A6": "0x160b5c163258854", "second": "0x160b5c163258954", "the_series_read_before": None, "given": True, "problems": []})
        self.assertEqual(r["not_held"], {c.DIE: {"places_that_differ": 1, "first": [{"at": "pl.die", "17A6": "0x160b5c163258854", "second": "0x160b5c163258954"}]}})
        self.assertIsNone(r["frames_after_a_capture"])
        self.assertEqual(r["image"], {"17A6": ["crc32 02000000 5d84", "2f3c6224"], "second": ["crc32 02000000 6324", "51845404"], "the_plan_s": c.IMAGE})
        self.assertEqual(r["status_bits_beside_the_usual"], {"17A6": [5], "second": [5]})

    def test_the_number_of_17A6_in_the_second_die_s_run(self) -> None:
        r = self.compared(own_die=True)
        self.assertFalse(r["holds"])
        self.assertEqual((self.not_held(r), r["not_held"]), ({}, {}))
        self.assertEqual(r["die"]["problems"], ["the second die's run reads 0x160b5c163258854, the number of 17A6: the board is 17A6, or the run is one of its own"])

    def test_polls_and_the_words_of_u_boot_s_context_are_counted_and_hold_nothing_up(self) -> None:
        first = the_first_read(BRAM_3)
        def polls(w: list[int]) -> None:
            w[record_at(w, first) + 4] += 1
            w[record_at(w, first + 1) + 6] += 2
        def context(w: list[int]) -> None:
            w[14] ^= 0x100
            w[15] ^= 0x10
        r = self.compared(polls, context)
        self.assertTrue(r["holds"])
        self.assertEqual({k: v["places_that_differ"] for k, v in r["not_held"].items()}, {c.POLLS: 2, c.CONTEXT: 2, c.DIE: 1})
        self.assertEqual([d["at"] for d in r["not_held"][c.POLLS]["first"]], [f"records[{first}].polls", f"records[{first + 1}].polls"])
        self.assertEqual([d["at"] for d in r["not_held"][c.CONTEXT]["first"]], ["header.sp", "header.r9"])

    def test_one_bit_of_one_frame_turned(self) -> None:
        first = the_first_read(BRAM_3)
        def turned(w: list[int]) -> None:
            w[record_at(w, first) + DATA + FRAME + 50] ^= 1 << 9
        r = self.compared(turned)
        self.assertFalse(r["holds"])
        # The judge of a single run of block RAM holds no frame to the table — its chain does, and a run of the
        # second die has no chain (plan, section 4). The digests are what says it here.
        self.assertEqual((r["verdict"]["second"], self.not_held(r)), ("PASS", {4: 1}))
        self.assertEqual([d["at"] for d in r["points"]["4"]["first"]], [f"records[{first}].frame_sha256"])
        self.assertEqual(r["not_held"], {c.DIE: r["not_held"][c.DIE]})

    def test_a_bit_of_the_status_that_is_neither_usual_nor_an_error(self) -> None:
        first = the_first_read(BRAM_3)
        def shown(w: list[int]) -> None:
            w[record_at(w, first) + 5] |= 0x80
        r = self.compared(shown)
        self.assertFalse(r["holds"])
        self.assertEqual((r["verdict"]["second"], self.not_held(r)), ("PASS", {5: 2}))
        self.assertEqual([d["at"] for d in r["points"]["5"]["first"]], [f"records[{first}].int_sts", "the bits of the status beside the usual ones"])
        self.assertEqual(r["status_bits_beside_the_usual"], {"17A6": [5], "second": [5, 7]})

    def a_read_of_ctl0(self) -> int:
        """A record of the stored run in which CTL0 was read."""
        records = json.loads((BRAM_3 / "verdict.json").read_text())["records"]
        return next(r["index"] for r in records if r["register"] == "CTL0" and r["value_read"] == "0x00000501")

    def test_another_value_of_a_register(self) -> None:
        ctl0 = self.a_read_of_ctl0()
        def other(w: list[int]) -> None:
            w[record_at(w, ctl0) + FARBLK + 4] ^= 0x400
        r = self.compared(other)
        self.assertFalse(r["holds"])
        held = self.not_held(r)
        self.assertEqual((r["verdict"]["second"], sorted(held)), ("FAIL", [2, 6]))
        self.assertIn({"at": f"records[{ctl0}].value_read", "17A6": "0x00000501", "second": "0x00000101"}, r["points"]["6"]["first"])

    def test_another_word_from_the_design(self) -> None:
        def other(w: list[int]) -> None:
            at = [i for i in range(64, w[7]) if w[i] == 0x42524131]                      # the design's identification, as its log has it
            assert len(at) == 1, at
            w[at[0]] ^= 1
        r = self.compared(other)
        self.assertFalse(r["holds"])
        self.assertEqual(r["verdict"]["second"], "FAIL")
        self.assertIn({"at": "pl.id", "17A6": "0x42524131", "second": "0x42524130"}, r["points"]["7"]["first"])

    def test_the_two_runs_are_of_one_set(self) -> None:
        build_ready.ready()
        with self.assertRaises(c.Refused) as e:
            c.compare_runs(BRAM_3, a_copy(BRAM_3.with_name("run01")))
        self.assertEqual(str(e.exception), "the two runs are not of one set: bram_3_0 and bram_3_1")

    def test_a_run_of_17A6_that_its_judge_does_not_pass_now_is_not_one_another_run_is_held_to(self) -> None:
        build_ready.ready()
        ctl0 = self.a_read_of_ctl0()
        def judged_otherwise_now(w: list[int]) -> None:                                  # its record says PASS, and its judge now says FAIL
            w[record_at(w, ctl0) + FARBLK + 4] ^= 0x400
        stored = a_copy(BRAM_3, words=judged_otherwise_now, image=False)
        with self.assertRaises(c.Refused) as e:
            c.compare_runs(stored, a_copy(BRAM_3, words=another_die))
        self.assertEqual(str(e.exception), f"{stored}: not a run of 17A6 another run is held to — a run of bram_3_0 is held to one that went through, "
                                           "was judged PASS then and is now, and has no stop and no problem in its record")

    def test_the_control_is_held_to_the_run_of_17A6_that_did_not_pass(self) -> None:
        r = self.compared(run=CONTROL)
        self.assertTrue(r["holds"])
        self.assertEqual(r["verdict"], {"17A6": "FAIL", "second": "FAIL", "wanted": "FAIL"})
        self.assertEqual((r["set"], self.not_held(r), r["die"]["second"]), ("bram_13_0", {}, "0x160b5c163258954"))


class FramesReadAfterACapture(unittest.TestCase):
    """A stored run of S3.4, part 2, and a copy of it with bits of its frames turned (the design has no number of the die)."""

    def setUp(self) -> None:
        build_ready.ready()
        self.a = c.judged(S3_4)
        records = self.a["verdict"]["records"]
        self.places = {(int(e["far"], 16), e["word"], e["bit"]) for e in self.a["verdict"]["finding"]["follow"]}
        self.first = next(r["index"] for r in records if r["kind"] == "target" and r["frames"])
        far = int(records[self.first]["far"], 16)
        self.place = min(p for p in self.places if far <= p[0] < far + records[self.first]["frames"])
        self.frame = self.place[0] - far                                                 # the frame of that read in which a place lies
        self.free = next((w, b) for w in range(FRAME) for b in range(32) if (self.place[0], w, b) not in self.places)
        self.reads = [r["index"] for r in records if r["kind"] == "target" and r["far"] == records[self.first]["far"] and r["frames"]]

    def at(self, w: list[int], i: int, word: int) -> int:
        return record_at(w, i) + DATA + FRAME * (self.frame + 1) + word

    def test_the_run_and_what_is_turned_in_it(self) -> None:
        self.assertEqual((len(self.places), len(self.reads), self.a["verdict"]["criterion"]["places_of_part_1_in_the_frames_read"]), (880, 71, 880))
        self.assertEqual((self.first, self.frame, self.place, self.free), (2, 1, (0x00400d9f, 89, 3), (0, 0)))

    def test_the_frames_of_each_record_as_the_judge_took_them(self) -> None:
        frames = c.frames_of(self.a)
        records = self.a["verdict"]["records"]
        self.assertEqual([len(f) for f in frames], [r["frames"] for r in records])
        self.assertEqual(sum(map(len, frames)), 1280)
        self.assertEqual([[c.digest(x) for x in f] for f in frames], [r["frame_sha256"] for r in records])
        self.assertEqual({len(x) for f in frames for x in f}, {FRAME})

    def test_a_run_that_is_as_the_run_of_17A6(self) -> None:
        r = c.compare_runs(S3_4, a_copy(S3_4))
        self.assertTrue(r["holds"])
        self.assertEqual(r["frames_after_a_capture"], {"places_of_the_table_in_the_frames_read": 880, "frames": 1280, "frames_that_differ": 0,
                                                       "bits_that_differ_at_places": 0, "first_at_places": [], "bits_that_differ_elsewhere": 0, "first_elsewhere": []})
        self.assertEqual((r["not_held"], r["die"]["given"], r["die"]["problems"]), ({}, False, []))

    def test_a_bit_that_is_no_place_of_the_table_is_counted_and_holds_nothing_up(self) -> None:
        def everywhere(w: list[int]) -> None:
            for i in self.reads:
                w[self.at(w, i, self.free[0])] ^= 1 << self.free[1]
        r = c.compare_runs(S3_4, a_copy(S3_4, words=everywhere))
        self.assertTrue(r["holds"])
        self.assertEqual(r["verdict"]["second"], "PASS")
        cap = r["frames_after_a_capture"]
        self.assertEqual((cap["frames"], cap["frames_that_differ"], cap["bits_that_differ_at_places"], cap["first_at_places"], cap["bits_that_differ_elsewhere"]), (1280, 71, 0, [], 71))
        self.assertEqual(len(cap["first_elsewhere"]), c.WRITTEN_OUT)
        self.assertEqual(cap["first_elsewhere"][0], {"record": self.reads[0], "state": 0, "far": "0x00400d9f", "word": 0, "bit": 0, "17A6": 0, "second": 1})
        self.assertEqual(cap["first_elsewhere"][1]["record"], self.reads[1])
        self.assertEqual(r["not_held"], {c.CAPTURED: {"places_that_differ": 71, "first": r["not_held"][c.CAPTURED]["first"]}})
        self.assertEqual([d["at"] for d in r["not_held"][c.CAPTURED]["first"]], [f"records[{i}].frame_sha256" for i in self.reads[:c.WRITTEN_OUT]])

    def test_a_place_of_the_table_that_reads_otherwise_in_one_record_is_not_held(self) -> None:
        def turned(w: list[int]) -> None:
            w[self.at(w, self.reads[5], self.place[1])] ^= 1 << self.place[2]
        r = c.compare_runs(S3_4, a_copy(S3_4, words=turned))
        self.assertFalse(r["holds"])
        cap = r["frames_after_a_capture"]
        self.assertEqual((cap["frames_that_differ"], cap["bits_that_differ_at_places"], cap["bits_that_differ_elsewhere"], cap["first_elsewhere"]), (1, 1, 0, []))
        was = self.a["words"][self.at(self.a["words"], self.reads[5], self.place[1])] >> self.place[2] & 1
        self.assertEqual(cap["first_at_places"], [{"record": self.reads[5], "state": 5, "far": "0x00400d9f", "word": 89, "bit": 3, "17A6": was, "second": was ^ 1}])
        self.assertIn({"at": "the places of the table, in the frames read after a capture", "bits_that_differ": 1, "first": cap["first_at_places"]}, r["points"]["4"]["first"])
        self.assertFalse(r["points"]["4"]["held"])


class TheCommand(unittest.TestCase):
    def run_it(self, *args: str) -> tuple[int, str]:
        build_ready.ready()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = c.main(["b2_compare.py", *args])
        return code, out.getvalue()

    def test_a_run_that_holds_ends_in_zero_and_one_that_does_not_in_one(self) -> None:
        second = a_copy(BRAM_3, words=another_die)
        code, out = self.run_it("run", "--stored", str(BRAM_3), "--second", str(second))
        self.assertEqual((code, json.loads(out)["holds"], json.loads(out)["second"], json.loads(out)["stored"]), (0, True, str(second), "evidence/bram_3_17A6/run00"))
        self.assertEqual(json.loads(out), c.compare_runs(BRAM_3, second))
        code, out = self.run_it("run", "--stored", str(BRAM_3), "--second", str(second), "--die", "160b5c163258955")
        self.assertEqual((code, json.loads(out)["holds"], json.loads(out)["die"]["the_series_read_before"]), (1, False, "0x160b5c163258955"))
        code, out = self.run_it("run", "--stored", str(BRAM_3), "--second", str(a_copy(BRAM_3)))
        self.assertEqual((code, json.loads(out)["holds"]), (1, False))

    def test_what_cannot_be_held_together_ends_in_two_with_the_reason(self) -> None:
        empty = scratch_dirs.mkdtemp(prefix="smb2_")
        self.assertEqual(self.run_it("run", "--stored", str(BRAM_3), "--second", empty), (2, f"REFUSED: {empty}: no record of a run can be read there (FileNotFoundError)\n"))

    def test_the_file_is_a_command_that_takes_two_stored_runs(self) -> None:
        build_ready.ready()
        second = a_copy(BRAM_3, words=another_die)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "b2_compare.py"), "run", "--stored", str(BRAM_3), "--second", str(second), "--die", "0x160b5c163258954"],
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, json.loads(r.stdout)["holds"], json.loads(r.stdout)["die"]["second"]), (0, True, "0x160b5c163258954"))


if __name__ == "__main__":
    unittest.main()
