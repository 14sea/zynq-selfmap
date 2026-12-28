#!/usr/bin/env python3
"""The listing of status bits that are neither an error nor usual (docs/s1b_plan.md, section 54): host only."""
from __future__ import annotations

import json, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import scratch_dirs  # noqa: E402
import status_seen  # noqa: E402

U, B5 = 0x50033004, 0x50033024


def run(*records, first=0x50021004, last=None) -> dict:
    """A verdict as far as this program reads one: the header's two readings and the status words of each record."""
    recs = [{"kind": "target", "far": f"{0x00800100 + i:#010x}", "frames": 1, "int_sts": [f"{w:08x}" for w in ws]} for i, ws in enumerate(records)]
    return {"header": {"int_sts_initial": f"{first:08x}", "int_sts_final": f"{(records[-1][-1] if last is None else last):08x}"}, "records": recs}


class TheBitsListed(unittest.TestCase):
    def test_a_run_within_the_usual_lists_nothing(self) -> None:
        s = status_seen.seen(run([U, U, U], [U, U]))
        self.assertEqual((s["bits"], s["status_words"]), ([], 7), "five words of the records and the header's two")

    def test_what_the_masks_are_is_written_here_and_not_taken_from_the_program(self) -> None:
        self.assertEqual((status_seen.USUAL, status_seen.ERR_MASK), (0x50033004, 0x00F4C840))
        self.assertEqual(status_seen.USUAL & status_seen.ERR_MASK, 0)

    def test_a_bit_that_is_an_error_is_the_judges_business_and_is_not_listed(self) -> None:
        for bit in (6, 11, 14, 15, 18, 20, 21, 22, 23):
            self.assertEqual(status_seen.seen(run([U, U | 1 << bit]))["bits"], [], bit)

    def test_every_other_bit_is_listed_whichever_it_is(self) -> None:
        other = [b for b in range(32) if not (0x50033004 | 0x00F4C840) >> b & 1]
        self.assertEqual(len(other), 16)
        for bit in other:
            s = status_seen.seen(run([U, U], [U, U | 1 << bit, U | 1 << bit]))
            self.assertEqual([b["bit"] for b in s["bits"]], [bit])
        s = status_seen.seen(run([U | 1 << 0 | 1 << 31, U | 1 << 5]))
        self.assertEqual([b["bit"] for b in s["bits"]], [0, 5, 31], "each by itself, in order")

    def test_where_it_first_showed_and_whether_it_stayed(self) -> None:
        s = status_seen.seen(run([U, U], [U, B5, B5], [B5, B5]))
        (b,) = s["bits"]
        self.assertEqual((b["bit"], b["first"]["record"], b["first"]["far"], b["first"]["kind"], b["first"]["frames"]), (5, 1, "0x00800101", "target", 1))
        self.assertEqual(b["first"]["status_words"], ["50033004", "50033024", "50033024"])
        self.assertEqual((b["words_with_it"], b["words"], b["stayed_once_it_showed"], b["in_the_last_word"]), (5, 9, True, True))
        self.assertIn("PCFG_SEU_ERR", b["name"])
        gone = status_seen.seen(run([U, B5], [U, U]))["bits"][0]                 # it showed and was gone again
        self.assertEqual((gone["words_with_it"], gone["stayed_once_it_showed"], gone["in_the_last_word"]), (1, False, False))
        back = status_seen.seen(run([U, B5], [U, B5]))["bits"][0]                # gone and back: it did not stay, and it is there at the end
        self.assertEqual((back["words_with_it"], back["stayed_once_it_showed"], back["in_the_last_word"]), (3, False, True))
        self.assertIsNone(status_seen.seen(run([U, U | 1 << 9]))["bits"][0]["name"], "a bit this program has no name for is listed all the same")

    def test_the_headers_readings_count_too(self) -> None:
        at_first = status_seen.seen(run([U, U], first=0x50021024))["bits"][0]
        self.assertEqual((at_first["first"], at_first["stayed_once_it_showed"]), ({"where": "the header's first reading"}, False))
        at_last = status_seen.seen(run([U, U], last=B5))["bits"][0]
        self.assertEqual((at_last["first"], at_last["words_with_it"], at_last["in_the_last_word"]), ({"where": "the header's last reading"}, 1, True))

    def test_a_verdict_with_little_in_it_is_still_answered(self) -> None:
        self.assertEqual(status_seen.seen({}), {"status_words": 0, "bits": []})
        self.assertEqual(status_seen.seen_after({}), {"status_words": 0, "bits": []})
        self.assertEqual(status_seen.seen({"header": None, "records": [{"int_sts": ["50033024"]}]})["bits"][0]["first"],
                         {"where": "a record", "record": 0, "status_words": ["50033024"]})


class AStatusWrittenAsOneWord(unittest.TestCase):
    """2026-12-05, the first run of S4.1: the judge of stage 10 writes the status of a write's transfer as one word,
    where every other record has a list of them. Read as a list, the word `50033004` was eight "status words" —
    its letters — and three of them had bit 0 and two bit 1: the two bits that record an edge of INIT, in a run
    that had none."""

    def test_it_is_one_status_word(self) -> None:
        v = {"records": [{"int_sts": ["50033004"]}, {"kind": "write", "int_sts": "50033004"}, {"int_sts": ["50033004"]}]}
        self.assertEqual(status_seen.seen(v), {"status_words": 3, "bits": []})
        v["records"][1]["int_sts"] = "50033024"
        (b,) = status_seen.seen(v)["bits"]
        self.assertEqual((b["bit"], b["words_with_it"], b["words"], b["first"]), (5, 1, 3, {"where": "a record", "record": 1, "kind": "write", "status_words": ["50033024"]}))

    def test_the_first_run_of_s4_1_has_bit_5_and_no_other(self) -> None:
        v = json.loads((ROOT / "evidence" / "s4_1a_17A6" / "run" / "verdict.json").read_text())
        write = [r for r in v["records"] if r["kind"] == "write"]
        self.assertEqual([r["int_sts"] for r in write], ["50033004"], "the one write, its transfer's status one word")
        s = status_seen.seen(v)
        self.assertEqual([(b["bit"], b["stayed_once_it_showed"]) for b in s["bits"]], [(5, False)])
        self.assertEqual(v["init_edges"], [], "and the judge, from the raw words, found no edge of INIT")


class TheStatusReadAfterARecord(unittest.TestCase):
    """2026-12-06, the review of 847d898 (docs/s4_plan.md, section 27): from stage 8 on a record has the status read
    after its register was read, and the status read once bit 5 was cleared. The program did not look at either: a
    bit that showed there and in no status word of a transfer was not listed."""

    def rec(self, sts, after=None, cleared=None, **more) -> dict:
        r = dict(more, int_sts=sts)
        if after is not None:
            r["int_sts_after"] = f"{after:08x}"
        if cleared is not None:
            r["int_sts_after_clearing_bit_5"] = f"{cleared:08x}"
        return r

    def test_a_bit_that_shows_after_a_record_and_in_no_status_word_of_its_transfers(self) -> None:
        v = {"records": [self.rec(["50033004"], U), self.rec(["50033004", "50033004"], B5, U), self.rec(["50033004"], U | 0x80), self.rec(["50033004"])]}
        s = status_seen.seen(v)
        self.assertEqual(s, {"status_words": 5, "bits": []}, "what is listed of the transfers' words is as it was")
        self.assertEqual(status_seen.seen_after(v), {"status_words": 4, "bits": [
            {"bit": 5, "name": status_seen.NAMES[5], "after_records": [1], "of_them_with_it_in_no_status_word_of_the_record": [1], "still_there_after_bit_5_was_cleared": []},
            {"bit": 7, "name": None, "after_records": [2], "of_them_with_it_in_no_status_word_of_the_record": [2], "still_there_after_bit_5_was_cleared": []}]})

    def test_a_bit_a_transfer_of_the_record_showed_too_and_one_that_stays_after_the_clearing(self) -> None:
        v = {"records": [self.rec(["50033004", "50033024"], B5, U), self.rec(["50033004"], B5, B5), self.rec("50033024", B5, U, kind="write"), self.rec(["50033004"], U, U | 0x100)]}
        a = status_seen.seen_after(v)
        self.assertEqual(a["status_words"], 8)
        self.assertEqual(a["bits"], [{"bit": 5, "name": status_seen.NAMES[5], "after_records": [0, 1, 2], "of_them_with_it_in_no_status_word_of_the_record": [1],
                                      "still_there_after_bit_5_was_cleared": [1]},
                                     {"bit": 8, "name": None, "after_records": [], "of_them_with_it_in_no_status_word_of_the_record": [], "still_there_after_bit_5_was_cleared": [3]}],
                         "the status of a write's transfer is one word, and its bits are its own")

    def test_an_error_bit_and_a_usual_bit_are_not_listed_after_a_record_either(self) -> None:
        v = {"records": [self.rec(["50033004"], U | 0x40, U | 0x00F4C840), self.rec(["50021004"], 0x50021004)]}
        self.assertEqual(status_seen.seen_after(v), {"status_words": 3, "bits": []})
        self.assertEqual(status_seen.seen_after({"records": [{"int_sts_after": None}, {"int_sts_after": ["50033024"]}, {}]}), {"status_words": 0, "bits": []},
                         "a word that is not written as one word is not taken for one")

    def test_the_listing_from_the_command_line_says_which_runs_and_which_bits(self) -> None:
        tmp = Path(scratch_dirs.mkdtemp(prefix="smseenafter_"))
        for name, v in (("run00", {"records": [self.rec(["50033004"], U)]}), ("run01", {"records": [self.rec(["50033004"], U | 0x80)]}), ("run02", {"records": [self.rec(["50033024"], B5, U)]})):
            (tmp / name).mkdir(); (tmp / name / "verdict.json").write_text(json.dumps(v))
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "status_seen.py"), str(tmp)], capture_output=True, text=True)
        d = json.loads(p.stdout)
        self.assertEqual((p.returncode, d["runs_with_such_a_bit"], d["bits"]), (0, [str(tmp / "run02")], [5]))
        self.assertEqual((d["runs_with_such_a_bit_after_a_record"], d["bits_after_records"]), ([str(tmp / "run01"), str(tmp / "run02")], [5, 7]))
        self.assertEqual([r.get("after_records") for r in d["by_run"]], [status_seen.seen_after(json.loads((tmp / n / "verdict.json").read_text())) for n in ("run00", "run01", "run02")])
        self.assertEqual([sorted(r) for r in d["by_run"]], [["after_records", "bits", "run", "status_words"]] * 3)

    def test_no_stored_run_has_a_bit_after_a_record_that_no_transfer_of_the_record_showed(self) -> None:
        """Every stored verdict: 96 of them have such words. Bit 5 is the one bit that shows in them, in 53 runs; after
        every record where it shows, a transfer of that record showed it too; after the clearing it is never there;
        and the records are those the judge of the run lists. What the program passed over till now held nothing that
        was not listed."""
        have, with_bit_5 = 0, 0
        for f in sorted((ROOT / "evidence").rglob("verdict.json")):
            v = json.loads(f.read_text())
            a = status_seen.seen_after(v)
            have += bool(a["status_words"])
            self.assertLessEqual([b["bit"] for b in a["bits"]], [5], f)
            for b in a["bits"]:
                with_bit_5 += 1
                self.assertEqual((b["of_them_with_it_in_no_status_word_of_the_record"], b["still_there_after_bit_5_was_cleared"]), ([], []), f)
                self.assertEqual(b["after_records"], v["bit_5"]["shown_after_records"], f)
            if not a["bits"]:
                self.assertEqual((v.get("bit_5") or {}).get("shown_after_records", []), [], f)
        self.assertEqual((have, with_bit_5), (380, 241))


class OverTheStoredRuns(unittest.TestCase):
    READ_COLUMNS_2_TO_4 = ("s1b4_17A6_2026-11-18", "sbit_17A6_2026-11-19", "bram_1_17A6", "bram_1b_17A6", "bram_2_17A6", "bram_3_17A6", "bram_4_17A6",
                           "bram_6_17A6", "bram_7_17A6", "bram_8_17A6", "bram_9_17A6", "bram_9s_17A6", "bram_10_17A6", "bram_9e_17A6",
                           "bram_12_17A6", "bram_13_17A6", "bram_13_1_17A6", "bram_16_17A6", "bram_18_17A6", "bram_17_17A6", "bram_14_17A6",
                           "bram_3_F8B3", "bram_8_F8B3", "bram_10_F8B3", "bram_17_F8B3", "bram_14_F8B3", "bram_13_F8B3")   # the directories whose runs read such frames of block type 1 (BRAM.1, 2026-12-22: under the design `bram_a`, after every read of columns 2 and 3 and after none of columns 0 and 1; under `bram_b`, 2026-12-24, 22 of the 24 runs have the bit — not the run of BRAM.9 that read the columns without a candidate, nor the one that read block type 0 — and in BRAM.10 it shows as the map of S5 says of the words the host wrote; of the three runs of BRAM.9e, 2026-12-25, the one that read a column with candidates has it, after each of its 42 reads; the four runs of the write side, 2026-12-26 — the two of BRAM.12, run 0 of BRAM.13 and its run with the clock stopped — all have it; and so have the first run of the search and its two made again, the four of the cells there and back — the three of its chain and the result read back from the card — and the fifteen of the sample, 2026-12-27 and 28; and on the second die, F8B3, 2026-12-28: the three runs of B2 that read them under `bram_a`, and under `bram_b` the two of BRAM.10 and the three of BRAM.8, and the three that write to block RAM — run 0 of BRAM.17, run 5 of BRAM.14 and the control, run 0 of BRAM.13 — each with the bit as the run of 17A6 has it)
    S2_2_RUN = "s2_2_17A6_2026-11-22/run03"                                     # and the one run of S2.2 that has such a bit and read none of them
    S2_3_SINGLES = [f"s2_3_17A6_2026-11-23/run{k:02d}" for k in (1, 2, 3, 4)]   # and the four runs of the singles of S2.3 (2026-11-23); its code run has none
    S2_3_SINGLES_F8B3 = [f"s2_3_F8B3/run{k:02d}" for k in (1, 2, 3, 4)]          # and the same four on the second die, F8B3 (B2.2, 2026-12-28); its code run has none there either
    S2_4_PART_2 = [f"s2_4b_17A6_2026-11-23/run{k:02d}" for k in range(4)]       # and the four runs of S2.4, part 2 (2026-11-23); no run of part 1 has one
    S2_4_PART_2_F8B3 = [f"s2_4b_F8B3/run{k:02d}" for k in range(4)]              # and the same four on the second die (B2.2, 2026-12-28)
    S2_5_PART_1 = [f"s2_5_17A6/run{k:02d}" for k in (2, 3, 5, 6, 7)]            # and the five runs of S2.5, part 1 (2026-11-24) that read frames of the memories
    S2_5_SINGLES = [f"s2_5b_17A6/run{k:02d}" for k in range(1, 17)]             # and the sixteen runs of the singles of S2.5 (2026-11-24); its code run has none
    S3_2 = [f"s3_2_17A6_2026-11-30/run{k:02d}" for k in (4, 9, 12, 13, 18)]      # and the five of the nineteen runs of S3.2 (2026-11-30) that read a frame a capture changed; tests/test_board_evidence.py says where
    S3_3 = ["s3_3_17A6_2026-12-01/run"]                                         # and the run of S3.3 (2026-12-01), whose one read holds the frame of S3.2's eight places
    S3_4 = [f"s3_4_part1_17A6/run{k:02d}" for k in (3, 4, 6, 7, 8, 9, 12, 13, 15, 16, 17, 18)]  # and the twelve of the nineteen runs of S3.4, part 1 (2026-12-03) that the chain's closing lists under bit_5
    S3_4_PART_2 = [f"s3_4_part2_17A6/run{k:02d}" for k in (0, 1)]               # and both runs of S3.4, part 2 (2026-12-04)
    S3_4_PART_2_F8B3 = [f"s3_4_part2_F8B3/run{k:02d}" for k in (0, 1)]           # and both on the second die (B2.2, 2026-12-28)
    S4_1 = ["s4_1a_17A6/run", "s4_1b_17A6/run", "s4_1c_17A6/run"]               # and the runs of S4.1 (two on 2026-12-05, the third on 2026-12-06), which read the shift registers' column
    S4_2 = ["s4_2a_17A6/run", "s4_2b_17A6/run"]                                 # and the two of S4.2 (2026-12-06), which read it too
    S4_3 = [f"s4_3_part1_17A6/run{k:02d}" for k in range(8)]                    # and the eight runs of S4.3, part 1 (2026-12-07): every run of S4.3 reads it and writes
    S4_3_PART_2 = [f"s4_3_part2_17A6/run{k:02d}" for k in range(8)]             # and the eight runs of S4.3, part 2 (2026-12-07)
    S4_4A = ["s4_4a_17A6/halted_at_run00/run00"] + [f"s4_4a_17A6/run{k:02d}" for k in range(8)]   # and the pass of S4.4 (2026-12-10): the run 0 at which its chain halted — the judge failed it for the counter's step, and it was set aside — and the eight runs of the pass, run 0 made again
    S4_4B = ["s4_4b_17A6/run"]                                                  # and the run of the four of S4.4 (2026-12-10): four bits of one frame turned over by writes
    S4_4C = ["s4_4c_17A6/run00", "s4_4c_17A6/run01"]                            # and runs 1 and 4 of S4.4c, in the order made (2026-12-11): one place of the shift registers turned over by a write, and turned back
    S4_4D = ["s4_4d_17A6/run00", "s4_4d_17A6/run01"]                            # and runs 1 and 4 of S4.4d (2026-12-11): the place written, then one shift, then 32
    S4_4E = [f"s4_4e_round1_part1_17A6/run{k:02d}" for k in range(4)]           # and the four runs of S4.4e, round 1, part 1 (2026-12-13): the places of one word that read as they are, each turned over by a write and turned back
    S4_4E_PART_2 = [f"s4_4e_round1_part2_17A6/run{k:02d}" for k in range(4)]    # and the four runs of part 2 (2026-12-13): the same with the registers all one
    S4_4E_AGAIN = ["s4_4e_round2_again_17A6/run00"]                             # and run 1 of S4.4c made again with the image of round 2 (2026-12-14): bit 5 after the same records as in the stored run
    S4_4E_ROUND_2 = [f"s4_4e_round2_part1_17A6/run{k:02d}" for k in range(2)]   # and the first two of the six runs of round 2 for the places (2026-12-14): the places round 1 left out; the four runs of the inverted places have no such bit
    S4_4E_SECOND = ["s4_4e_round2_second_frame_17A6/run"]                       # and the run on the second frame (2026-12-14): four writes of one cell of the RAM
    S4_B5 = ["s4_b5_17A6/run"]                                                  # and the run of the fours (2026-12-08): the run that asks where it shows
    S5_5 = [f"s5_5_17A6/run{k:02d}" for k in range(3)]                          # and the three runs of S5.5 (2026-12-17): cells of s2b turned over by a write and turned back, after the records said beforehand and after those of which nothing was said
    S5_4 = [f"s5_4_17A6/run{k:02d}" for k in range(14)]                         # and the fourteen runs of S5.4 (2026-12-19): cells of ordinary LUTs turned over by a write and turned back, after the records the rule for the bit said beforehand and after no other
    S5_5_F8B3 = ["s5_5_F8B3/run00"]                                             # and run 0 of S5.5 on the second die, F8B3 (B2.3, 2026-12-28)
    S5_4_F8B3 = ["s5_4_F8B3/run08"]                                             # and run 8 of S5.4 on the second die (B2.3, 2026-12-28)
    S5_6B = [f"s5_6b_17A6/run{k:02d}" for k in range(24)]                         # and the runs of S5.6, part 2 (2026-12-21): address 0 of a LUT turned over by a write and turned back, after the records the rule of S5.4 says

    def test_no_other_stored_run_has_such_a_bit(self) -> None:
        files = sorted(p for p in (ROOT / "evidence").rglob("verdict.json") if not set(self.READ_COLUMNS_2_TO_4) & set(p.parts))
        self.assertGreaterEqual(len(files), 158, "the 158 verdicts stored before S1b.4, and whatever was stored since elsewhere")
        self.assertEqual([str(f.relative_to(ROOT / "evidence")) for f in files if status_seen.seen(json.loads(f.read_text()))["bits"]],
                         [d + "/verdict.json" for d in [self.S2_2_RUN] + self.S2_3_SINGLES + self.S2_3_SINGLES_F8B3 + self.S2_4_PART_2 + self.S2_4_PART_2_F8B3 + self.S2_5_PART_1 + self.S2_5_SINGLES + self.S3_2 + self.S3_3 + self.S3_4 + self.S3_4_PART_2 + self.S3_4_PART_2_F8B3 + self.S4_1 + self.S4_2 + self.S4_3 + self.S4_3_PART_2 + self.S4_4A + self.S4_4B + self.S4_4C + self.S4_4D + self.S4_4E + self.S4_4E_PART_2 + self.S4_4E_AGAIN + self.S4_4E_ROUND_2 + self.S4_4E_SECOND + self.S4_B5 + self.S5_4 + self.S5_4_F8B3 + self.S5_5 + self.S5_5_F8B3 + self.S5_6B])

    def test_the_one_run_of_block_type_0_that_has_it(self) -> None:
        """S2.2 on 2026-11-22, the run of share 3: bit 5 after two reads next to each other, the same two in each of the
        three states, and nowhere else in the chain's eight runs. Stage 8 clears the bit after such a read, so it does
        not stay. Until then the bit had been seen only when frames of block type 1 were read, under another design."""
        v = json.loads((ROOT / "evidence" / self.S2_2_RUN / "verdict.json").read_text())
        (b,) = status_seen.seen(v)["bits"]
        self.assertEqual((b["bit"], b["words_with_it"], b["stayed_once_it_showed"], b["in_the_last_word"]), (5, 24, False, False))
        self.assertEqual((b["first"]["record"], b["first"]["far"], b["first"]["frames"]), (46, "0x0000181e", 3))
        with_it = [r for r in v["records"] if any(int(w, 16) & 0x20 for w in r["int_sts"])]
        self.assertEqual([(r["index"], r["far"], r["state"]) for r in with_it],
                         [(46 + 176 * k + i, far, k) for k in range(3) for i, far in enumerate(("0x0000181e", "0x00001821"))])
        for r in with_it:
            self.assertEqual((r["int_sts"][0], r["int_sts_after"], r["int_sts_after_clearing_bit_5"], r["code"]), ("50033004", "50033024", "50033004", "0x0"))
        d = ROOT / "evidence" / "s2_2_17A6_2026-11-22"
        others = [f for f in status_seen.verdicts(d) if f.parent.name != "run03"]
        self.assertEqual((len(others), [f for f in others if status_seen.seen(json.loads(f.read_text()))["bits"]]), (7, []))

    def test_the_singles_of_s2_3_show_it_exactly_where_the_one_set_cell_is_read(self) -> None:
        """S2.3 on 2026-11-23 (docs/s2_plan.md, section 36). In a state with one cell of the RAM set, bit 5 shows after
        the read that delivers the frame in which that cell's bit lies, and not after the other read: 256 states, 512
        reads, no exception. With no cell set (the base states) it does not show; nor anywhere in the code run, whose
        states have none, 32 or 64 cells set in a frame. It is cleared each time and does not come back by itself."""
        d = ROOT / "evidence" / "s2_3_17A6_2026-11-23"
        frame = {e["cell"]: int(e["address"].split("/")[0], 16) for e in json.loads((d / "ram_map.json").read_text())["entries"]}
        shown = lambda r: bool(int(r["int_sts_after"], 16) & 0x20)
        with_it = without = 0
        for k in (1, 2, 3, 4):
            v = json.loads((d / f"run{k:02d}" / "verdict.json").read_text())
            names = v["run"]["states"]
            self.assertEqual((names[0], names[-1], names[1:-1]), ("base", "base", [f"single {n}" for n in range(64 * (k - 1), 64 * k)]))
            for r in v["records"]:
                if r["far"] not in ("0x0040121e", "0x00401221"):             # the reference frame and CTL0
                    self.assertFalse(shown(r), (k, r["index"])); continue
                self.assertEqual(r["frames"], 3)
                if names[r["state"]] == "base":
                    self.assertFalse(shown(r), (k, r["index"])); continue
                cell = int(names[r["state"]].split()[1])
                delivers = int(r["far"], 16) <= frame[cell] < int(r["far"], 16) + 3
                self.assertEqual(shown(r), delivers, (k, r["index"], cell))
                with_it += delivers; without += not delivers
                if delivers:
                    self.assertEqual((r["int_sts"][0], r["int_sts_after"], r["int_sts_after_clearing_bit_5"], r["code"]), ("50033004", "50033024", "50033004", "0x0"))
            (b,) = status_seen.seen(v)["bits"]
            self.assertEqual((b["bit"], b["stayed_once_it_showed"], b["in_the_last_word"]), (5, False, False))
        self.assertEqual((with_it, without), (256, 256))
        code = json.loads((d / "run00" / "verdict.json").read_text())
        self.assertEqual((len(code["records"]), [r["index"] for r in code["records"] if shown(r)], status_seen.seen(code)["bits"]), (220, [], []))

    def test_the_chain_over_block_type_1(self) -> None:
        d = ROOT / "evidence" / "s1b4_17A6_2026-11-18"
        got = {f.parent.name: status_seen.seen(json.loads(f.read_text())) for f in status_seen.verdicts(d)}
        self.assertEqual(len(got), 21)
        self.assertEqual(sorted(k for k, s in got.items() if s["bits"]), [f"run{k:02d}" for k in (4, 5, 6, 7, 8, 9, 10, 14, 15, 16, 17, 18, 19, 20)])
        for k, s in got.items():
            for b in s["bits"]:
                self.assertEqual((b["bit"], b["stayed_once_it_showed"], b["in_the_last_word"], b["first"]["kind"], b["first"]["frames"]), (5, True, True, "target", 1), k)
        self.assertEqual((got["run04"]["bits"][0]["first"]["far"], got["run14"]["bits"][0]["first"]["far"]), ("0x00800100", "0x00c00100"))


class ThroughTheCommandLine(unittest.TestCase):
    def test_files_and_directories(self) -> None:
        prog = [sys.executable, "-B", str(ROOT / "host" / "status_seen.py")]
        tmp = Path(scratch_dirs.mkdtemp(prefix="smseen_"))
        for name, v in (("run00", run([U, U])), ("run01", run([U, B5])), ("run02", run([U, U])), ("other", run([U, B5]))):
            (tmp / name).mkdir(); (tmp / name / "verdict.json").write_text(json.dumps(v))
        p = subprocess.run(prog + [str(tmp)], capture_output=True, text=True)
        d = json.loads(p.stdout)
        self.assertEqual((p.returncode, d["runs"], d["bits"], d["runs_with_such_a_bit"]), (0, 3, [5], [str(tmp / "run01")]), "the runNN of a directory, in order, and nothing else in it")
        self.assertEqual((d["error_mask"], d["usual"], [r["run"] for r in d["by_run"]]), ("0x00f4c840", "0x50033004", [str(tmp / f"run0{k}") for k in range(3)]))
        p = subprocess.run(prog + [str(tmp / "other"), str(tmp / "run00" / "verdict.json")], capture_output=True, text=True)
        d = json.loads(p.stdout)
        self.assertEqual((p.returncode, d["runs"], d["runs_with_such_a_bit"]), (0, 2, [str(tmp / "other")]), "a directory with a verdict of its own; a file")
        for bad in ([], [str(tmp / "missing")], [str(tmp), str(tmp / "missing")]):
            p = subprocess.run(prog + bad, capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (2, ""), bad)
        (tmp / "empty").mkdir()
        self.assertEqual(subprocess.run(prog + [str(tmp / "empty")], capture_output=True).returncode, 2, "a directory with no verdict in it")


if __name__ == "__main__":
    unittest.main()
