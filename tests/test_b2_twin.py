"""B2: the runs of the plan on the twin, with the device's own lists (docs/second_board_plan.md, sections 2.3, 8 and 12).

Thirteen of the fifteen rows of the plan are made on a board with the image on disk for the first time. What can be
said of that beforehand, without a board: the prober's source as it is today, built for the host — the twin — is given
the question a run of 17A6 was asked, and its result is held to the stored run by the comparison of the step
(host/b2_compare.py). The question is the one the run script makes today from the set on disk and from what it knows of
the device; the lists it gives are, byte for byte, the lists stored beside the run of 17A6. Held: point 1, the
question, and point 3, the records — as many, and record for record the same kind, the same address and the same
number of frames.

What the pretend board holds is made up. So nothing here is said of a frame, of the status, of a word of the design or
of a judge's word: the tests of each step say those, over their made-up devices. And three runs are not rehearsed so;
the last test says which, and what stands for them. Nothing here touches a board, and no test of this file is fast:
the file is not among the nearest of any mutant."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import b2_compare as c  # noqa: E402
import build_ready  # noqa: E402
import s1a_run  # noqa: E402
import scratch_dirs  # noqa: E402

NOT_SO = {11: "bram_17_0", 12: "bram_14p_05", 15: "bram_13_0"}          # the rows that are not rehearsed here, and their sets


def given(run: Path) -> tuple[str, int | None]:
    """The set of a stored run, and the share or the number it was given."""
    rec = json.loads((run / "run.json").read_text())
    share = (rec.get("share") or {}).get("index") if isinstance(rec.get("share"), dict) else (rec.get("plan") or {}).get("share")
    return rec.get("stage", "s1a"), share


def on_the_pretend_board(stage: str, share: int | None, out: Path):
    """One run of a set through the run script on the pretend board of its step, with what the run script knows of the
    device in the place of the made-up device: the record, the board, the directory."""
    k = s1a_run.known_for(stage)
    if stage == "s1a":
        import test_s1a_run as T
        return T.run()
    if stage.startswith("bram_3_"):
        import bram_made_up as M
        return M.run_board(stage, out, k)
    if stage.startswith(("bram_10_", "bram_8_")):
        import bramb_made_up as M
        return M.run_board(stage, out, k)
    if stage in ("s5_zero", "s5_one", "s5_w16"):
        import s5_made_up as M
        return M.run_board(stage[3:], share, out, k)
    if stage in ("s2_3c", "s2_3s"):
        import test_s2_3_host as H9
        return H9.run9(0 if stage == "s2_3c" else 1 + share, known=k, out=out)
    if stage in ("s2_4c", "s2_4s", "s2_4p"):
        import s2_4_chain2
        import test_s2_4_part2 as T4
        return T4.run2(next(n for n in range(4) if s2_4_chain2.run_of(n) == (stage, share)), known=k, out=out, cells=[])
    if stage == "s2_5c":
        import s2_5_made_up as M
        return M.run5(stage, share, known=k, out=out, cells=[])
    if stage == "s3_4w":
        import s3_4_judge
        import s3_4_made_up as M
        return M.run34(next(kind for kind, name in s3_4_judge.SETS.items() if name == stage), share, known=k, out=out)[:3]
    if stage == "s5_5r0":
        import s5_5_made_up as M
        return M.run55(0, out=out)
    if stage == "s5_4r8":
        import s5_4_made_up as M
        return M.run54(8, out=out)
    raise KeyError(stage)


class TheRunsOfThePlanOnTheTwin(unittest.TestCase):
    def rows(self, *rows: int) -> int:
        """Every run of these rows: its lists are the stored ones, the twin went through them, and the question and the
        records are those of the run of 17A6. How many runs."""
        build_ready.ready()
        n = 0
        for row, step, theirs, runs, _ in c.PLAN:
            if row not in rows:
                continue
            for name in runs:
                stored = c.EVIDENCE / theirs / name
                stage, share = given(stored)
                with self.subTest(row=row, run=f"{theirs}/{name}", set=stage, share=share):
                    rec, board, out = on_the_pretend_board(stage, share, Path(scratch_dirs.mkdtemp(prefix="smb2twin_")) / name)
                    self.assertEqual((rec["stage"], rec["went"], rec.get("stop"), hasattr(board, "twin_result")), (stage, True, None, True))
                    for lst in c.LISTS:                                 # the question, as bytes: what is stored beside the run of 17A6 is what was made here
                        was, now = stored / lst, Path(out) / lst
                        self.assertEqual(was.is_file(), now.is_file(), lst)
                        if was.is_file():
                            self.assertEqual(hashlib.sha256(now.read_bytes()).hexdigest(), hashlib.sha256(was.read_bytes()).hexdigest(), lst)
                    held = c.compare_runs(stored, Path(out))
                    self.assertEqual(held["set"], stage)
                    self.assertEqual({p: (held["points"][p]["held"], held["points"][p]["first"]) for p in ("1", "3")}, {"1": (True, []), "3": (True, [])})
                    self.assertEqual(held["image"]["second"], c.image_of(stage)["step"], "the pretend board had the image on disk")
                n += 1
        return n

    def test_the_carrier_and_the_block_ram_of_both_designs_read(self) -> None:
        self.assertEqual(self.rows(1, 2, 9, 10), 1 + 3 + 2 + 3)

    def test_the_luts_read_the_search_of_s5_1_and_the_run_of_s5_3(self) -> None:
        self.assertEqual(self.rows(3, 4), 16 + 8)

    def test_lut_ram_and_shift_registers_read(self) -> None:
        self.assertEqual(self.rows(5, 6, 7), 5 + 4 + 1)

    def test_the_flip_flops_read_after_a_capture(self) -> None:
        self.assertEqual(self.rows(8), 2)

    def test_the_two_runs_that_write_to_block_type_0(self) -> None:
        self.assertEqual(self.rows(13, 14), 1 + 1)

    def test_a_run_of_another_share_and_a_run_that_broke_off_do_not_come_out_so(self) -> None:
        """What the tests above would see. The first share of row 3, made on the twin and held to the stored run of
        the second share, is not the same question and has not the same records. And the first share with a transfer
        that fails on the way is the same question, and has not the same records."""
        build_ready.ready()
        import s5_made_up as M
        stored = c.EVIDENCE / "s5_1_17A6"
        rec, _, out = on_the_pretend_board("s5_zero", 0, Path(scratch_dirs.mkdtemp(prefix="smb2twin_")) / "run00")
        other = c.compare_runs(stored / "run01", Path(out))
        self.assertEqual((rec["verdict"], {p: other["points"][p]["held"] for p in ("1", "3")}), ("PASS", {"1": False, "3": False}))
        self.assertEqual({x["at"] for x in other["points"]["1"]["first"]}, {"the run's record: plan", "list.bin", "list.first", "list.last"})
        self.assertEqual(other["points"]["3"]["first"][0]["at"], "records[2].far")
        rec, _, out = M.run_board("zero", 0, Path(scratch_dirs.mkdtemp(prefix="smb2twin_")) / "run00", s1a_run.known_for("s5_zero"), fault="err@40")
        broke = c.compare_runs(stored / "run00", Path(out))
        self.assertEqual((rec["verdict"], {p: broke["points"][p]["held"] for p in ("1", "3")}), ("FAIL", {"1": True, "3": False}))
        self.assertEqual([x["at"] for x in broke["points"]["3"]["first"]][:2], ["records", "frames_read"])

    def test_the_three_runs_that_are_not_rehearsed_so_and_what_stands_for_them(self) -> None:
        """The writes to block RAM. The prober reads a word of the design before it writes and stops where the word is
        not what the content gives, and no pretend board of the tests holds the content of the device's block RAM. Their
        steps are rehearsed over the made-up device (tests/test_bramp_chain.py, tests/test_bramw_chain.py).

        What stands for the three, from the stored runs of 17A6:

        - rows 11 and 12: 17A6 itself made the run with the image on disk — the record of the stored run names it;
        - row 15, the control: 17A6 made it with the image before. Its reads and its accesses are, byte for byte, those
          of row 11; the write block is its own. And the stop it is to end in — status 0xb42, the reading after a write
          not what was sent — 17A6 has made with the image on disk, in the first run of BRAM.16.

        So the image on disk meets the write block of the control on the second die first. That is said here so that
        it is known, and the record of the step says it too (docs/second_board_plan.md, section 12)."""
        self.assertEqual({row: {given(c.EVIDENCE / theirs / name)[0] for name in runs} for row, _, theirs, runs, _ in c.PLAN if row in NOT_SO},
                         {row: {name} for row, name in NOT_SO.items()})
        self.assertEqual(sorted(row for row, *_ in c.PLAN if row not in NOT_SO), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 14])
        on_disk = c.image_of("bram_13_0")["step"]
        self.assertEqual(on_disk, ["crc32 02000000 6324", "51845404"])
        stored = {row: c.EVIDENCE / theirs / runs[0] for row, _, theirs, runs, _ in c.PLAN if row in NOT_SO}
        image = {row: c.said(json.loads((run / "run.json").read_text()), c.IMAGE_STEP) for row, run in stored.items()}
        self.assertEqual(image, {11: on_disk, 12: on_disk, 15: ["crc32 02000000 5d84", "2f3c6224"]})
        same = {lst: (stored[15] / lst).read_bytes() == (stored[11] / lst).read_bytes() for lst in c.LISTS}
        self.assertEqual(same, {"list.bin": True, "acc.bin": True, "wblk.bin": False})
        stop = {}
        for name in ("bram_13_17A6/run00", "bram_16_17A6/run00"):
            rec = json.loads((c.EVIDENCE / name / "run.json").read_text())
            head = json.loads((c.EVIDENCE / name / "verdict.json").read_text())["header"]
            stop[name] = (c.said(rec, c.IMAGE_STEP) == on_disk, rec["verdict"], head["status"], head["anomalies"])
        self.assertEqual(stop, {"bram_13_17A6/run00": (False, "FAIL", "0xb42", 1), "bram_16_17A6/run00": (True, "FAIL", "0xb42", 1)})

if __name__ == "__main__":
    unittest.main()
