"""B2: a run of the second die held to the stored run of 17A6 of the same set (host/b2_compare.py;
docs/second_board_plan.md, section 3).

On made-up verdicts, records and results: what is held, what is not, and under which point. Nothing here reads a set
or the image, so nothing here asks for the build. What the comparison says of stored runs of 17A6 taken again by
their judges is in tests/test_b2_runs.py, and of all the runs of the plan in tests/test_board_evidence.py.
No board is used, no database is read and nothing is graded."""
from __future__ import annotations

import contextlib
import copy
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
import b2_compare as c  # noqa: E402
import scratch_dirs  # noqa: E402
from s1b0_judge import DATA, FRAME, REC  # noqa: E402

EVIDENCE = ROOT / "evidence"
USUAL = "50033004"
HDR = 64
THE_IMAGE = {"sha256": c.IMAGE, "step": ["crc32 02000000 6324", "51845404"]}     # what `image_of` gives while the set on disk is of the plan's image


def made(place: str, value):
    """A verdict that has one place and nothing else: "a.b[].c" is {"a": {"b": [{"c": value}]}}."""
    out = value
    for part in reversed(place.split(".")):
        out = {part[:-2]: [out]} if part.endswith("[]") else {part: out}
    return out


def step(what: str, cmd: str, crc: str) -> dict:
    return {"what": what, "cmd": cmd, "reply": f"{cmd}\r\ncrc32 for 10100000 ... 1010007f ==> {crc}\r\nZynq> "}


def a_record(params: str = "482c73a9", design: str = "8c427549", image=("crc32 02000000 6324", "51845404"), **more) -> dict:
    steps = [{"what": "prompt", "cmd": "version", "reply": "version\r\nU-Boot ==> 00000000"},
             step("the design in RAM is the file, whichever way it came", "crc32 04000000 1fcc16", design),
             step("the parameter block is as intended", "crc32 10100000 80", params)]
    if image is not None:
        steps.append(step(c.IMAGE_STEP, *image))
    steps.append(step("the prober image in RAM after the run", "crc32 02000000 6324", "51845404"))
    return {"stage": "s1a", "steps": steps, **more}


def a_frame(*ones: tuple[int, int]) -> list[int]:
    """A frame, all zero but the bits named as (word, bit)."""
    f = [0] * FRAME
    for w, bit in ones:
        f[w] |= 1 << bit
    return f


# The records of a made-up run: the address of each and its frames. Two reads of one address in two states, and one of another.
THE_RECORDS = [(0x100, [a_frame((3, 4)), a_frame((7, 0))]), (0x100, [a_frame(), a_frame((7, 0))]), (0x200, [a_frame((0, 31))])]
PLACES = [(0x100, 3, 4), (0x101, 7, 0), (0x200, 0, 31)]                           # the places of a made-up table in those frames
PASSED = dict(went=True, judge="PASS", verdict="PASS", problems=[], return_code="0x0", console=["SM9 start", "SM9 end status=00000001"],
              result_words=HDR + 3 * REC, int_sts_afterwards=USUAL)


def a_result(records: list, hdr: int = HDR) -> list[int]:
    """The raw words of a made-up result: a header that says how many records follow it and how long it is, and each
    record with its address in its first word and its frames after the pad."""
    w = [0] * hdr
    w[3], w[7] = len(records), hdr
    for far, frames in records:
        rec = [0] * REC
        rec[0] = far
        for j, frame in enumerate(frames):
            rec[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)] = frame
        w += rec
    return w


def a_run(d, records: list | None = None, stage: str = "bram_3_0", record: dict | None = None, **said) -> dict:
    """What `judged` gives of a run, made up: its directory, its record, its set, the raw words of its result and what
    a judge says of them."""
    records = THE_RECORDS if records is None else records
    verdict = {"verdict": "PASS", "problems": [],
               "header": {"records": len(records), "int_sts_initial": USUAL, "int_sts_final": USUAL, "sp": "1eb0fd48", "r9": "1eb1aed8"},
               "records": [{"index": i, "kind": "target", "far": f"{far:#010x}", "frames": len(frames), "register": "CTL0", "state": i, "value_read": "0x00000501",
                            "int_sts": [USUAL, USUAL], "int_sts_after": USUAL, "polls": [8, 9], "frame_sha256": [c.digest(f) for f in frames]}
                           for i, (far, frames) in enumerate(records)]}
    verdict.update(said)
    return {"dir": Path(d), "record": a_record(**PASSED) if record is None else record, "stage": stage, "words": a_result(records), "verdict": verdict}


def after_a_capture(d, records: list | None = None, **said) -> dict:
    """A made-up run of a set whose frames are read after a capture: its judge names the places that follow a probe."""
    more = dict(finding={"follow": [{"far": f"{far:#010x}", "word": w, "bit": bit, "probe": k} for k, (far, w, bit) in enumerate(PLACES)], "bits": {"follow": 3, "untouched": 0}},
                criterion={"places_are_those_of_part_1": True, "places_of_part_1_in_the_frames_read": 3})
    more.update(said)
    return a_run(d, records, stage="s3_4w", **more)


class HowItIsWrittenOut(unittest.TestCase):
    def test_a_long_value_is_written_out_by_its_beginning(self) -> None:
        self.assertEqual(c.brief([1, 2, 3]), [1, 2, 3])
        self.assertEqual(c.brief("x" * 158), "x" * 158)                  # 160 with its two quotation marks
        long = c.brief("x" * 159)
        self.assertEqual((len(long), long[:4], long[-3:]), (160, '"xxx', "..."))

    def test_a_path_is_written_from_the_root_of_the_tree_where_it_lies_in_it(self) -> None:
        self.assertEqual(c.name_of(EVIDENCE / "bram_3_17A6" / "run00"), "evidence/bram_3_17A6/run00")
        self.assertEqual(c.name_of(ROOT / "evidence" / ".." / "evidence" / "x"), "evidence/x")
        self.assertEqual(c.name_of(Path("/somewhere/else/run00")), "/somewhere/else/run00")

    def test_two_values_are_the_same_where_their_lines_are(self) -> None:
        self.assertEqual(c.text({"b": 1, "a": [True, None]}), '{"a": [true, null], "b": 1}')
        self.assertEqual(c.text({"b": 1, "a": 2}), c.text({"a": 2, "b": 1}))


class WhereTwoDiffer(unittest.TestCase):
    def test_two_that_are_the_same_differ_nowhere(self) -> None:
        v = {"a": 1, "b": {"c": [1, 2], "d": [{"e": None}, {"e": "x"}]}, "f": []}
        self.assertEqual(c.differences(v, copy.deepcopy(v)), [])

    def test_a_value_differs_at_its_place_which_is_named_with_and_without_the_number_of_its_entry(self) -> None:
        a = {"b": {"d": [{"e": 1}, {"e": 2}, {"e": 3}]}}
        b = {"b": {"d": [{"e": 1}, {"e": 7}, {"e": 3}]}}
        self.assertEqual(c.differences(a, b), [("b.d[].e", "b.d[1].e", 2, 7)])

    def test_every_place_that_differs_is_given_in_the_order_of_the_first(self) -> None:
        a = {"x": 1, "y": {"z": 2, "w": 3}, "v": [{"k": 0}]}
        b = {"x": 9, "y": {"z": 2, "w": 4}, "v": [{"k": 5}]}
        self.assertEqual(c.differences(a, b), [("x", "x", 1, 9), ("y.w", "y.w", 3, 4), ("v[].k", "v[0].k", 0, 5)])

    def test_what_one_has_and_the_other_does_not_is_a_difference_whichever_has_it(self) -> None:
        self.assertEqual(c.differences({"a": 1, "b": 2}, {"a": 1}), [("b", "b", 2, c.ABSENT)])
        self.assertEqual(c.differences({"a": 1}, {"a": 1, "b": None}), [("b", "b", c.ABSENT, None)])
        self.assertEqual(c.differences({"p": [{"a": 1}]}, {"p": [{"a": 1, "q": 0}]}), [("p[].q", "p[0].q", c.ABSENT, 0)])

    def test_lists_of_entries_that_are_not_equally_long_are_one_place(self) -> None:
        a, b = {"p": [{"a": 1}, {"a": 2}]}, {"p": [{"a": 1}]}
        self.assertEqual(c.differences(a, b), [("p", "p", a["p"], b["p"])])
        self.assertEqual(c.differences({"p": []}, {"p": [{"a": 1}]}), [("p", "p", [], [{"a": 1}])])

    def test_a_list_of_values_is_one_place(self) -> None:
        self.assertEqual(c.differences({"p": [1, 2, 3]}, {"p": [1, 5, 3]}), [("p", "p", [1, 2, 3], [1, 5, 3])])
        self.assertEqual(c.differences({"p": [{"a": 1}, 2]}, {"p": [{"a": 9}, 2]}), [("p", "p", [{"a": 1}, 2], [{"a": 9}, 2])])

    def test_a_truth_is_not_the_number_one_and_nothing_is_not_zero(self) -> None:
        self.assertEqual(c.differences({"a": True}, {"a": 1}), [("a", "a", True, 1)])
        self.assertEqual(c.differences({"a": None}, {"a": 0}), [("a", "a", None, 0)])
        self.assertEqual(c.differences({"a": [True]}, {"a": [1]}), [("a", "a", [True], [1])])

    def test_the_order_of_the_names_is_no_difference(self) -> None:
        self.assertEqual(c.differences({"a": {"x": 1, "y": 2}}, {"a": {"y": 2, "x": 1}}), [])
        self.assertEqual(c.differences({"a": [{"x": 1, "y": 2}]}, {"a": [{"y": 2, "x": 1}]}), [])


class WhatIsHeld(unittest.TestCase):
    def test_a_place_fits_its_name_and_what_lies_under_it_where_that_is_asked(self) -> None:
        self.assertTrue(c.fits("pl.counter", "pl.counter"))
        self.assertTrue(c.fits("pl.counter.ran", "pl.counter"))
        self.assertTrue(c.fits("pl.outputs[].events", "pl.outputs"))
        self.assertFalse(c.fits("pl.counter.ran", "pl.counter", below=False))
        self.assertFalse(c.fits("pl.outputs[].events", "pl.outputs", below=False))
        self.assertFalse(c.fits("pl.counter_first", "pl.counter"))
        self.assertFalse(c.fits("pl", "pl.counter"))

    def test_each_place_that_is_not_held_is_set_aside_as_what_it_is(self) -> None:
        for place, below, what, sets in c.NOT_HELD:
            stage = "bram_3_0" if sets is None else sets[0]
            points, aside = c.held(made(place, 1), made(place, 2), stage)
            self.assertEqual((points, list(aside)), ({n: [] for n in c.POINT}, [what]), place)
            self.assertEqual(aside[what], [{"at": place.replace("[]", "[0]"), "17A6": 1, "second": 2}], place)
            under = place + ".more"
            points, aside = c.held(made(under, 1), made(under, 2), stage)
            self.assertEqual((sum(map(len, points.values())), list(aside)), ((0, [what]) if below else (1, [])), under)

    def test_the_kinds_of_what_is_not_held(self) -> None:
        by_kind: dict[str, list[str]] = {}
        for place, _, what, sets in c.NOT_HELD:
            by_kind.setdefault(what, []).append(place)
            self.assertEqual(sets, c.CAPTURES if what == c.CAPTURED else None, place)
        self.assertEqual(by_kind, {
            c.POLLS: ["records[].polls"], c.CONTEXT: ["header.sp", "header.r9"], c.DIE: ["pl.die", "pl.dna"],
            c.COUNTER: ["pl.counter", "pl.counter_first", "pl.counter_last", "pl.counter_largest_step", "memory.states[].counter"],
            c.MOVED: ["memory.states[].an_output_moved", "memory.states[].outputs", "memory.an_output_moved_in", "memory.halves_whose_output_moved",
                      "pl.outputs[].events", "pl.outputs[].port_a", "pl.outputs[].port_b", "pl.outputs[].halves_port_a", "pl.outputs[].halves_port_b",
                      "pl.the_state[].reads", "pl.the_state[].an_output_moved", "pl.an_output_moved_in"],
            c.CAPTURED: ["records[].frame_sha256", "finding.bits.untouched", "finding.bits.changed", "finding.bits.restless", "finding.changed",
                         "finding.restless", "finding.as_loaded_again.bits_that_differ"]})
        self.assertEqual((c.CAPTURES, c.CONTROLS, c.SHOWN_BY_RUNS_THAT_PASSED), (("s3_4w",), ("bram_13_0",), (5,)))
        self.assertEqual([place for place, below, _, _ in c.NOT_HELD if below],          # of these, all that lies under the place as well
                         ["memory.states[].an_output_moved", "memory.states[].outputs", "memory.halves_whose_output_moved", "finding.changed", "finding.restless"])

    def test_what_is_set_aside_in_a_run_read_after_a_capture_is_held_in_every_other_run(self) -> None:
        for place, _, what, sets in c.NOT_HELD:
            if what == c.CAPTURED:
                points, aside = c.held(made(place, 1), made(place, 2), "s5_w16")
                self.assertEqual((len(points[c.point_of(place)]), aside), (1, {}), place)
                self.assertIsNone(c.not_held(place, "bram_3_0"), place)
                self.assertEqual(c.not_held(place, "s3_4w"), c.CAPTURED, place)

    def test_what_the_judge_says_of_the_counter_beside_its_readings_is_held(self) -> None:
        for place in ("pl.counter.ran", "pl.counter.stood_across_a_capture", "pl.counter_readings", "pl.counter_stood", "pl.outputs[].when",
                      "pl.outputs[].state", "pl.the_state[].the_clock_stopped", "pl.the_state[].access", "memory.states[].before.held",
                      "memory.left_alone_by_the_reads", "header.status", "header.cpsr", "records[].polls_more", "finding.bits.none", "finding.none",
                      "finding.bits.follows_inverted", "finding.follow"):
            self.assertIsNone(c.not_held(place, "s3_4w"), place)

    def test_the_point_a_place_is_held_under(self) -> None:
        want = {"params.far_lo": 1, "list.reads": 1, "write_block.writes": 1,
                "verdict": 2, "problems": 2, "expected_console": 2, "expected_return_code": 2, "header.status": 2, "header.records": 2, "header.ctrl": 2,
                "run.went_through": 2, "slcr.PLL_STATUS.read": 2, "something_no_point_names": 2, "recordsx": 2, "pl_more": 2,
                "records": 3, "records[].kind": 3, "records[].far": 3, "records[].frames": 3, "records[].register": 3, "records[].code": 3, "frames_read": 3,
                "records[].frame_sha256": 4, "records[].stream_sha256": 4, "records[].pad_all_zero": 4, "records[].survivors": 4, "records[].matches_known": 4,
                "frames.bits_other": 4, "finding.bits.follow": 4, "table[].holds": 4, "writes[].sent": 4, "reference_frame.bits_that_differ": 4, "criterion.met": 4,
                "records[].int_sts": 5, "records[].int_sts_after": 5, "records[].int_sts_after_clearing_bit_5": 5, "header.int_sts_initial": 5,
                "header.int_sts_final": 5, "header.status_initial": 5, "header.status_final": 5, "bit_5.shown_after_records": 5, "init_edges": 5,
                "init_edges_before_the_run": 5,
                "records[].value_read": 6, "registers.CTL0.value": 6, "registers_held_to.IDCODE": 6, "registers_beside_s2a.STAT.alike": 6,
                "pl.id": 7, "pl.accesses": 7, "pl.the_state[].the_clock_stopped": 7, "memory.states[].before.held": 7, "memory.in_use": 7}
        self.assertEqual({place: c.point_of(place) for place in want}, want)
        self.assertEqual(sorted(set(want.values())), sorted(c.POINT))
        self.assertEqual({name for name, _ in c.UNDER} - {p for p in want}, {"params", "list", "write_block", "frames", "finding", "table", "writes",
                                                                             "reference_frame", "criterion", "bit_5", "registers", "registers_held_to",
                                                                             "registers_beside_s2a", "pl", "memory"})

    def test_a_place_that_is_held_and_differs_is_counted_under_its_point_and_no_other(self) -> None:
        for place, n in (("verdict", 2), ("records[].far", 3), ("records[].frame_sha256", 4), ("records[].int_sts_after", 5), ("registers.CTL0.value", 6), ("pl.id", 7), ("params.states", 1)):
            points, aside = c.held(made(place, USUAL), made(place, "50023004"), "bram_3_0")
            self.assertEqual(({k: len(v) for k, v in points.items() if v}, aside), ({n: 1}, {}), place)
            self.assertEqual(points[n], [{"at": place.replace("[]", "[0]"), "17A6": USUAL, "second": "50023004"}])

    def test_held_and_not_held_in_one_verdict_are_told_apart(self) -> None:
        a = {"records": [{"far": "0x1", "polls": [8, 9], "int_sts": [USUAL]}, {"far": "0x2", "polls": [8, 8], "int_sts": [USUAL]}], "pl": {"id": "0x5", "die": "0x1", "counter": ["0x7"]}}
        b = {"records": [{"far": "0x1", "polls": [9, 9], "int_sts": [USUAL]}, {"far": "0x3", "polls": [8, 7], "int_sts": [USUAL]}], "pl": {"id": "0x5", "die": "0x2", "counter": ["0x9"]}}
        points, aside = c.held(a, b, "bram_3_0")
        self.assertEqual({k: v for k, v in points.items() if v}, {3: [{"at": "records[1].far", "17A6": "0x2", "second": "0x3"}]})
        self.assertEqual(aside, {c.POLLS: [{"at": "records[0].polls", "17A6": [8, 9], "second": [9, 9]}, {"at": "records[1].polls", "17A6": [8, 8], "second": [8, 7]}],
                                 c.DIE: [{"at": "pl.die", "17A6": "0x1", "second": "0x2"}], c.COUNTER: [{"at": "pl.counter", "17A6": ["0x7"], "second": ["0x9"]}]})

    def test_a_bit_of_the_status_that_no_run_that_passed_has_shown_is_under_point_5_though_both_runs_show_it(self) -> None:
        for word, new in (("50033024", []), ("500330a4", [7]), ("50033005", [0]), ("58033004", [27])):   # bit 5: shown before; the others never
            v = {"header": {"int_sts_initial": USUAL, "int_sts_final": USUAL}, "records": [{"int_sts": [USUAL, word], "int_sts_after": USUAL}]}
            points, aside = c.held(v, copy.deepcopy(v), "bram_3_0")
            self.assertEqual(aside, {})
            self.assertEqual({k: v for k, v in points.items() if v}, {5: [{"at": "the bits of the status beside the usual ones", "second": new,
                                                                             "shown_by_a_stored_run_of_17A6_that_passed": [5]}]} if new else {}, word)

    def test_such_a_bit_in_the_status_after_a_record_or_in_the_header_counts_as_well(self) -> None:
        v = {"header": {"int_sts_initial": USUAL, "int_sts_final": USUAL}, "records": [{"int_sts": [USUAL], "int_sts_after": "500330a4"}]}
        self.assertEqual(c.status_bits(v), [5, 7])
        self.assertEqual(c.held(v, copy.deepcopy(v), "bram_3_0")[0][5][0]["second"], [7])
        v = {"header": {"int_sts_initial": USUAL, "int_sts_final": "50033404"}, "records": [{"int_sts": ["50033024"], "int_sts_after": USUAL}]}
        self.assertEqual(c.status_bits(v), [5, 10])
        self.assertEqual(c.held(v, copy.deepcopy(v), "bram_3_0")[0][5][0]["second"], [10])
        self.assertEqual(c.status_bits({"records": [{"int_sts": [USUAL, "50033004"]}]}), [])

    def test_it_is_the_second_die_s_run_whose_bits_are_asked(self) -> None:
        clean = {"records": [{"int_sts": [USUAL]}]}
        odd = {"records": [{"int_sts": ["500330a4"]}]}
        self.assertEqual([d["at"] for d in c.held(odd, clean, "bram_3_0")[0][5]], ["records[0].int_sts"])
        self.assertEqual([d["at"] for d in c.held(clean, odd, "bram_3_0")[0][5]], ["records[0].int_sts", "the bits of the status beside the usual ones"])


class TheNumberOfTheDie(unittest.TestCase):
    def run_of(self, **pl) -> dict:
        return {"verdict": {"pl": pl} if pl else {}}

    def test_where_the_judge_sets_it_down(self) -> None:
        self.assertEqual(c.die_of({"pl": {"die": "0x160b5c163258854"}}), "0x160b5c163258854")
        self.assertEqual(c.die_of({"pl": {"dna": "0x5"}}), "0x5")
        self.assertEqual(c.die_of({"pl": {"die": "0x7", "dna": "0x5"}}), "0x7")
        self.assertIsNone(c.die_of({"pl": {"die": None, "id": "0x1"}}))
        self.assertEqual(c.die_of({"pl": {"die": None, "dna": "0x5"}}), "0x5")
        self.assertIsNone(c.die_of({"pl": None}))
        self.assertIsNone(c.die_of({"records": []}))

    def test_another_number_than_17A6_s_is_what_the_second_die_must_read(self) -> None:
        d = c.the_die(self.run_of(die="0x160b5c163258854"), self.run_of(die="0x160b5c163258954"), None)
        self.assertEqual(d, {"17A6": "0x160b5c163258854", "second": "0x160b5c163258954", "the_series_read_before": None, "given": True, "problems": []})

    def test_the_number_of_17A6_is_said_however_it_is_written(self) -> None:
        for theirs in ("0x160b5c163258854", "0x0160B5C163258854"):
            d = c.the_die(self.run_of(die="0x160b5c163258854"), self.run_of(die=theirs), None)
            self.assertEqual(d["problems"], [f"the second die's run reads {theirs}, the number of 17A6: the board is 17A6, or the run is one of its own"])
            self.assertTrue(d["given"])

    def test_the_number_the_series_read_before_is_held_where_it_is_named(self) -> None:
        a, b = self.run_of(die="0x10"), self.run_of(die="0x0000022")
        self.assertEqual(c.the_die(a, b, 0x22)["problems"], [])
        self.assertEqual(c.the_die(a, b, 0x22)["the_series_read_before"], "0x22")
        self.assertEqual(c.the_die(a, b, 0x23)["problems"], ["the second die's run reads 0x0000022; the number the series read before is 0x23"])
        self.assertEqual(c.the_die(a, self.run_of(die="0x10"), 0x23)["problems"],
                         ["the second die's run reads 0x10, the number of 17A6: the board is 17A6, or the run is one of its own",
                          "the second die's run reads 0x10; the number the series read before is 0x23"])
        self.assertEqual(c.the_die(a, self.run_of(die="0x10"), 0x10)["problems"],
                         ["the second die's run reads 0x10, the number of 17A6: the board is 17A6, or the run is one of its own"])

    def test_a_run_whose_design_does_not_give_it_says_nothing_and_holds_nothing_up(self) -> None:
        d = c.the_die(self.run_of(id="0x1"), self.run_of(id="0x1"), 0x22)
        self.assertEqual(d, {"17A6": None, "second": None, "the_series_read_before": "0x22", "given": False, "problems": []})
        self.assertEqual(c.the_die(self.run_of(), self.run_of(), None)["problems"], [])

    def test_one_run_that_gives_it_and_one_that_does_not_are_not_two_runs_of_one_design(self) -> None:
        said = ["one of the two runs gives the number of its die and the other does not"]
        self.assertEqual(c.the_die(self.run_of(die="0x10"), self.run_of(id="0x1"), None)["problems"], said)
        self.assertEqual(c.the_die(self.run_of(id="0x1"), self.run_of(die="0x10"), 0x10)["problems"], said)
        self.assertFalse(c.the_die(self.run_of(die="0x10"), self.run_of(id="0x1"), None)["given"])
        self.assertTrue(c.the_die(self.run_of(id="0x1"), self.run_of(die="0x10"), None)["given"])


class TheQuestion(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(scratch_dirs.mkdtemp(prefix="smb2q_"))
        for name in ("a", "b"):
            (self.home / name).mkdir()

    def runs(self, ra: dict | None = None, rb: dict | None = None, lists_a: dict | None = None, lists_b: dict | None = None) -> tuple[dict, dict]:
        both_have = {"list.bin": b"\x01\x02\x03\x04", "acc.bin": b"the accesses"}
        for name, lists in (("a", lists_a), ("b", lists_b)):
            for left in (self.home / name).iterdir():    # what the call before put there
                left.unlink()
            for f, data in (both_have if lists is None else lists).items():
                (self.home / name / f).write_bytes(data)
        return ({"dir": self.home / "a", "record": ra or a_record(), "stage": "s1a"}, {"dir": self.home / "b", "record": rb or a_record(), "stage": "s1a"})

    def asked(self, *args, image: dict | None = None, **kwargs) -> list[dict]:
        """The question, with the set on disk made up: of the plan's image unless another is given."""
        self.stages: list[str] = []
        def image_of(stage: str) -> dict:
            self.stages.append(stage)
            return dict(THE_IMAGE if image is None else image)
        with mock.patch.object(c, "image_of", image_of):
            return c.question(*self.runs(*args, **kwargs))

    def test_what_the_board_answered_a_step_of_a_record(self) -> None:
        rec = a_record()
        self.assertEqual(c.said(rec, "the parameter block is as intended"), ["crc32 10100000 80", "482c73a9"])
        self.assertEqual(c.said(rec, "the design in RAM is the file"), ["crc32 04000000 1fcc16", "8c427549"])
        self.assertEqual(c.said(rec, c.IMAGE_STEP), ["crc32 02000000 6324", "51845404"])
        self.assertIsNone(c.said(rec, "the list in RAM is the list"))                    # no such step
        self.assertIsNone(c.said(rec, "the pro"))                                         # two steps begin so
        self.assertIsNone(c.said({"steps": [{"what": "the design in RAM is the file", "cmd": "crc32 1 2", "reply": "no checksum came"}]}, "the design"))
        self.assertIsNone(c.said({}, "the design"))
        self.assertIsNone(c.said({"steps": None}, "the design"))

    def test_the_image_the_plan_names(self) -> None:
        self.assertEqual(c.IMAGE, "a895b78a39b2e123e30bfdcc93d274bf8083f897f30f7eccacd4eb7fe6550fd1")
        self.assertEqual(self.asked(), [])
        self.assertEqual(self.stages, ["s1a"])           # the set on disk is asked once, for the set of the run

    def test_two_runs_that_were_asked_the_same_with_the_plan_s_image(self) -> None:
        self.assertEqual(self.asked(), [])
        self.assertEqual(self.asked(a_record(plan={"share": 1}, cor1={"word": "00000000"}), a_record(plan={"share": 1}, cor1={"word": "00000000"})), [])

    def test_the_run_of_17A6_may_name_any_image(self) -> None:
        self.assertEqual(self.asked(ra=a_record(image=("crc32 02000000 5d84", "2f3c6224"))), [])
        self.assertEqual(self.asked(ra=a_record(image=None)), [])

    def test_another_image_in_the_second_die_s_run(self) -> None:
        at = "the image of the second die's run, by the board's checksum of it"
        want = ["crc32 02000000 6324", "51845404"]
        self.assertEqual(self.asked(rb=a_record(image=("crc32 02000000 5d84", "2f3c6224"))), [{"at": at, "the_plan_s": want, "second": ["crc32 02000000 5d84", "2f3c6224"]}])
        self.assertEqual(self.asked(rb=a_record(image=("crc32 02000000 6324", "51845405"))), [{"at": at, "the_plan_s": want, "second": ["crc32 02000000 6324", "51845405"]}])
        self.assertEqual(self.asked(rb=a_record(image=("crc32 02000000 6325", "51845404"))), [{"at": at, "the_plan_s": want, "second": ["crc32 02000000 6325", "51845404"]}])
        self.assertEqual(self.asked(rb=a_record(image=None)), [{"at": at, "the_plan_s": want, "second": None}])

    def test_a_set_on_disk_that_is_of_another_image_than_the_plan_s(self) -> None:
        self.assertEqual(self.asked(image={"sha256": "0" * 64, "step": THE_IMAGE["step"]}),
                         [{"at": "the image the set on disk is of", "the_plan_s": "a895b78a39b2e123e30bfdcc93d274bf8083f897f30f7eccacd4eb7fe6550fd1", "on_disk": "0" * 64}])
        self.assertEqual(self.asked(image={"sha256": None, "step": THE_IMAGE["step"]})[0]["on_disk"], None)
        other = {"sha256": "0" * 64, "step": ["crc32 02000000 5d84", "2f3c6224"]}                   # the set on disk is of the image the second die's run had: both are said
        self.assertEqual([d["at"] for d in self.asked(image=other)], ["the image the set on disk is of", "the image of the second die's run, by the board's checksum of it"])
        self.assertEqual(self.asked(image=other, rb=a_record(image=("crc32 02000000 5d84", "2f3c6224"))),
                         [{"at": "the image the set on disk is of", "the_plan_s": c.IMAGE, "on_disk": "0" * 64}])

    def test_another_parameter_block_or_another_design(self) -> None:
        self.assertEqual(self.asked(rb=a_record(params="482c73aa")),
                         [{"at": "the parameter block, by the board's checksum of it", "17A6": ["crc32 10100000 80", "482c73a9"], "second": ["crc32 10100000 80", "482c73aa"]}])
        self.assertEqual(self.asked(rb=a_record(design="8c427540")),
                         [{"at": "the design, by the board's checksum of it", "17A6": ["crc32 04000000 1fcc16", "8c427549"], "second": ["crc32 04000000 1fcc16", "8c427540"]}])

    def test_a_record_that_does_not_say_what_was_asked_holds_nothing(self) -> None:
        bare = {"stage": "s1a", "steps": [step(c.IMAGE_STEP, "crc32 02000000 6324", "51845404")]}
        self.assertEqual([d["at"] for d in self.asked(ra=bare, rb=copy.deepcopy(bare))],
                         ["the parameter block, by the board's checksum of it", "the design, by the board's checksum of it"])
        self.assertEqual([(d["17A6"], d["second"]) for d in self.asked(ra=bare)],
                         [(None, ["crc32 10100000 80", "482c73a9"]), (None, ["crc32 04000000 1fcc16", "8c427549"])])

    def test_what_the_record_says_the_run_was_given_beside_its_set(self) -> None:
        for key in ("share", "plan", "chain", "cor1"):
            self.assertEqual(self.asked(a_record(**{key: {"index": 0}}), a_record(**{key: {"index": 1}})),
                             [{"at": f"the run's record: {key}", "17A6": {"index": 0}, "second": {"index": 1}}], key)
            self.assertEqual(self.asked(a_record(**{key: {"index": 0}}), a_record()), [{"at": f"the run's record: {key}", "17A6": {"index": 0}, "second": None}], key)
        self.assertEqual(self.asked(a_record(started="2026-12-01"), a_record(started="2026-12-29", card_file="s1.bin")), [])

    def test_a_list_that_is_not_byte_for_byte_the_same_or_that_one_of_the_two_does_not_have(self) -> None:
        sha = lambda data: hashlib.sha256(data).hexdigest()   # noqa: E731
        self.assertEqual(self.asked(lists_a={"list.bin": b"\x01\x02\x03\x04"}, lists_b={"list.bin": b"\x01\x02\x03\x05"}),
                         [{"at": "list.bin", "17A6": sha(b"\x01\x02\x03\x04"), "second": sha(b"\x01\x02\x03\x05")}])
        self.assertEqual(self.asked(lists_a={"acc.bin": b"x", "wblk.bin": b"w"}, lists_b={"acc.bin": b"x"}), [{"at": "wblk.bin", "17A6": sha(b"w"), "second": c.ABSENT}])
        self.assertEqual(self.asked(lists_a={}, lists_b={"acc.bin": b""}), [{"at": "acc.bin", "17A6": c.ABSENT, "second": sha(b"")}])
        self.assertEqual(self.asked(lists_a={}, lists_b={}), [])
        self.assertEqual(c.LISTS, ("list.bin", "acc.bin", "wblk.bin"))


class TheFramesOfARun(unittest.TestCase):
    """The frames of a made-up result, and two such runs of a set that is read after a capture."""

    def setUp(self) -> None:
        self.home = Path(scratch_dirs.mkdtemp(prefix="smb2f_"))

    def test_the_digest_the_judges_take_of_a_frame(self) -> None:
        self.assertEqual(c.digest([0] * FRAME), hashlib.sha256(bytes(4 * FRAME)).hexdigest())
        self.assertEqual(c.digest([1, 0x01020304]), hashlib.sha256(bytes([0, 0, 0, 1, 1, 2, 3, 4])).hexdigest())   # each word with its highest byte first

    def test_the_frames_of_each_record_from_the_raw_words(self) -> None:
        run = a_run(self.home)
        self.assertEqual(c.frames_of(run), [frames for _, frames in THE_RECORDS])
        self.assertEqual([len(f) for f in c.frames_of(run)], [2, 2, 1])
        run["words"] = a_result(THE_RECORDS, hdr=742)                                   # the header says how long it is: the designs of block RAM have a longer one
        self.assertEqual(c.frames_of(run), [frames for _, frames in THE_RECORDS])
        three = [(0x300, [a_frame((0, 0)), a_frame((50, 9)), a_frame((100, 31))])]      # as many frames as a record holds
        self.assertEqual(c.frames_of(a_run(self.home, three)), [three[0][1]])
        self.assertEqual(c.frames_of(a_run(self.home, [(0x300, [])])), [[]])
        none = a_run(self.home, [(0x300, [])])
        del none["verdict"]["records"][0]["frame_sha256"]                               # a record of which the judge sets down no frame
        self.assertEqual(c.frames_of(none), [[]])

    def test_a_result_that_is_not_the_records_the_judge_set_down_is_refused(self) -> None:
        def refused(change) -> str:
            run = a_run(self.home)
            change(run)
            with self.assertRaises(c.Refused) as e:
                c.frames_of(run)
            return str(e.exception)
        said = f"{self.home}: the result is not {{}} records of 480 words after a header of {{}}"
        self.assertEqual(refused(lambda r: r["verdict"]["records"].pop()), said.format(2, 64))
        self.assertEqual(refused(lambda r: r["verdict"].pop("records")), said.format(0, 64))
        self.assertEqual(refused(lambda r: r["words"].append(0)), said.format(3, 64))
        self.assertEqual(refused(lambda r: r["words"].pop()), said.format(3, 64))
        self.assertEqual(refused(lambda r: r["words"].__setitem__(3, 4)), said.format(3, 64))
        self.assertEqual(refused(lambda r: r["words"].__setitem__(7, 65)), said.format(3, 65))
        self.assertEqual(refused(lambda r: r.update(words=r["words"][:7])), said.format(3, 0))       # too short to say how long its header is
        short = a_run(self.home, [])
        short["words"] = short["words"][:63]                                             # no record, and less than the least header
        short["words"][7] = 63
        with self.assertRaises(c.Refused) as e:
            c.frames_of(short)
        self.assertEqual(str(e.exception), said.format(0, 63))
        self.assertEqual(c.frames_of(a_run(self.home, [])), [])

    def test_frames_that_are_not_found_as_the_judge_took_them_are_refused(self) -> None:
        said = f"{self.home}: the frames of record {{}} are not found in the result as the judge took them"
        for i, change in ((0, lambda r: r["verdict"]["records"][0].update(far="0x00000101")),
                          (1, lambda r: r["verdict"]["records"][1]["frame_sha256"].__setitem__(1, "0" * 64)),
                          (2, lambda r: r["words"].__setitem__(HDR + 2 * REC + DATA + FRAME + 100, 1)),
                          (2, lambda r: r["words"].__setitem__(HDR + 2 * REC, 0x201)),
                          (1, lambda r: r["verdict"]["records"][1]["frame_sha256"].append(c.digest(a_frame((0, 0)))))):   # a frame more than the record holds
            run = a_run(self.home)
            change(run)
            with self.assertRaises(c.Refused) as e:
                c.frames_of(run)
            self.assertEqual(str(e.exception), said.format(i))
        run = a_run(self.home)
        run["words"][HDR + DATA + 5] = 7                                                 # a word of the pad, and a word of the record before its data: no frame
        run["words"][HDR + 9] = 7
        run["words"][HDR + DATA + 3 * FRAME + 5] = 7                                     # a word after the frames the judge took
        self.assertEqual(c.frames_of(run), [frames for _, frames in THE_RECORDS])

    def held(self, change=None, records: list | None = None) -> dict:
        """A made-up run held to itself with its frames changed."""
        records = THE_RECORDS if records is None else records
        theirs = copy.deepcopy(records)
        if change is not None:
            change(theirs)
        return c.captured(after_a_capture(self.home / "a", records), after_a_capture(self.home / "b", theirs))

    def test_two_runs_with_the_same_frames(self) -> None:
        self.assertEqual(self.held(), {"places_of_the_table_in_the_frames_read": 3, "frames": 5, "frames_that_differ": 0, "bits_that_differ_at_places": 0,
                                       "first_at_places": [], "bits_that_differ_elsewhere": 0, "first_elsewhere": []})

    def test_a_bit_at_a_place_of_the_table(self) -> None:
        def turned(records: list) -> None:
            records[1][1][1][7] ^= 1                                                     # the second frame of the read at 0x100 is the frame 0x101
        r = self.held(turned)
        self.assertEqual((r["frames"], r["frames_that_differ"], r["bits_that_differ_at_places"], r["bits_that_differ_elsewhere"], r["first_elsewhere"]), (5, 1, 1, 0, []))
        self.assertEqual(r["first_at_places"], [{"record": 1, "state": 1, "far": "0x00000101", "word": 7, "bit": 0, "17A6": 1, "second": 0}])

    def test_the_same_bit_of_the_frame_before_is_no_place(self) -> None:
        def turned(records: list) -> None:
            records[1][1][0][7] ^= 1                                                     # word 7, bit 0 of the frame 0x100
        r = self.held(turned)
        self.assertEqual((r["frames_that_differ"], r["bits_that_differ_at_places"], r["first_at_places"], r["bits_that_differ_elsewhere"]), (1, 0, [], 1))
        self.assertEqual(r["first_elsewhere"], [{"record": 1, "state": 1, "far": "0x00000100", "word": 7, "bit": 0, "17A6": 0, "second": 1}])

    def test_the_highest_bit_of_a_word_and_the_bit_beside_it(self) -> None:
        def turned(records: list) -> None:
            records[2][1][0][0] ^= 1 << 31 | 1 << 30
        r = self.held(turned)
        self.assertEqual((r["frames_that_differ"], r["bits_that_differ_at_places"], r["bits_that_differ_elsewhere"]), (1, 1, 1))
        self.assertEqual(r["first_at_places"], [{"record": 2, "state": 2, "far": "0x00000200", "word": 0, "bit": 31, "17A6": 1, "second": 0}])
        self.assertEqual(r["first_elsewhere"], [{"record": 2, "state": 2, "far": "0x00000200", "word": 0, "bit": 30, "17A6": 0, "second": 1}])

    def test_every_bit_of_every_frame(self) -> None:
        def turned(records: list) -> None:
            for _, frames in records:
                for frame in frames:
                    frame[:] = [w ^ 0xFFFFFFFF for w in frame]
        r = self.held(turned)
        self.assertEqual((r["frames"], r["frames_that_differ"], r["bits_that_differ_at_places"], r["bits_that_differ_elsewhere"]), (5, 5, 5, 5 * FRAME * 32 - 5))
        self.assertEqual((len(r["first_at_places"]), len(r["first_elsewhere"])), (5, c.WRITTEN_OUT))
        self.assertEqual([(d["record"], d["far"], d["word"], d["bit"]) for d in r["first_at_places"]],
                         [(0, "0x00000100", 3, 4), (0, "0x00000101", 7, 0), (1, "0x00000100", 3, 4), (1, "0x00000101", 7, 0), (2, "0x00000200", 0, 31)])
        self.assertEqual([(d["word"], d["bit"]) for d in r["first_elsewhere"]], [(0, k) for k in range(12)])

    def test_more_bits_at_places_than_are_written_out_are_counted(self) -> None:
        many = [(0x100, [a_frame((3, 4)), a_frame()]) for _ in range(14)]
        def turned(records: list) -> None:
            for _, frames in records:
                frames[0][3] ^= 1 << 4
        r = self.held(turned, many)
        self.assertEqual((r["frames"], r["frames_that_differ"], r["bits_that_differ_at_places"], len(r["first_at_places"]), r["bits_that_differ_elsewhere"]), (28, 14, 14, 12, 0))
        self.assertEqual([d["record"] for d in r["first_at_places"]], list(range(12)))

    def test_a_record_that_is_not_the_same_record_is_left_to_point_3(self) -> None:
        def another_address(records: list) -> None:
            records[0] = (0x300, [a_frame(), a_frame()])
        def a_frame_fewer(records: list) -> None:
            records[0] = (0x100, [a_frame()])
        for change in (another_address, a_frame_fewer):
            r = self.held(change)
            self.assertEqual((r["frames"], r["frames_that_differ"], r["bits_that_differ_at_places"], r["bits_that_differ_elsewhere"]), (3, 0, 0, 0), change.__name__)
        def a_record_fewer(records: list) -> None:
            records.pop()
        r = self.held(a_record_fewer)
        self.assertEqual((r["frames"], r["frames_that_differ"]), (4, 0))

    def test_the_run_of_17A6_must_name_the_places(self) -> None:
        said = f"{self.home / 'a'}: the run of 17A6 does not name the places of the table in the frames it read"
        b = after_a_capture(self.home / "b")
        for change in (lambda v: v["finding"].update(follow=[]), lambda v: v["finding"]["follow"].pop(), lambda v: v["finding"].pop("follow"), lambda v: v.pop("finding"),
                       lambda v: v["criterion"].update(places_are_those_of_part_1=False), lambda v: v["criterion"].update(places_are_those_of_part_1=None),
                       lambda v: v["criterion"].update(places_are_those_of_part_1=1), lambda v: v["criterion"].update(places_of_part_1_in_the_frames_read=4),
                       lambda v: v["criterion"].pop("places_of_part_1_in_the_frames_read"), lambda v: v.pop("criterion"),
                       lambda v: v["finding"]["follow"].__setitem__(2, v["finding"]["follow"][0])):      # one place named twice: two places, where the criterion says three
            a = after_a_capture(self.home / "a")
            change(a["verdict"])
            with self.assertRaises(c.Refused) as e:
                c.captured(a, b)
            self.assertEqual(str(e.exception), said)
        none = after_a_capture(self.home / "a", finding={"follow": [], "bits": {}}, criterion={"places_are_those_of_part_1": True, "places_of_part_1_in_the_frames_read": 0})
        with self.assertRaises(c.Refused) as e:                                          # no place at all, and a criterion that says so: nothing would be held
            c.captured(none, b)
        self.assertEqual(str(e.exception), said)

    def test_the_places_are_those_the_run_of_17A6_names(self) -> None:
        a = after_a_capture(self.home / "a")
        theirs = copy.deepcopy(THE_RECORDS)
        theirs[0][1][0][3] ^= 1 << 4
        b = after_a_capture(self.home / "b", theirs, finding={"follow": [], "bits": {}}, criterion={})   # what the second die's run says of the places is not asked
        r = c.captured(a, b)
        self.assertEqual((r["places_of_the_table_in_the_frames_read"], r["bits_that_differ_at_places"], r["bits_that_differ_elsewhere"]), (3, 1, 0))
        self.assertEqual(r["first_at_places"], [{"record": 0, "state": 0, "far": "0x00000100", "word": 3, "bit": 4, "17A6": 1, "second": 0}])


class TwoRunsHeldTogether(unittest.TestCase):
    """`compare_runs` on two made-up runs: the judges and the set on disk are left out (`judged`, `image_of`)."""

    def setUp(self) -> None:
        self.home = Path(scratch_dirs.mkdtemp(prefix="smb2t_"))
        self.stored, self.second = self.home / "17A6" / "run00", self.home / "F8B3" / "run00"

    def compared(self, a: dict, b: dict, die: int | None = None, image: dict | None = None) -> dict:
        runs = {self.stored: a, self.second: b}
        with mock.patch.object(c, "judged", lambda d: runs[d]), mock.patch.object(c, "image_of", lambda stage: dict(THE_IMAGE if image is None else image)):
            return c.compare_runs(self.stored, self.second, die)

    def a(self, **more) -> dict:
        return a_run(self.stored, **more)

    def b(self, **more) -> dict:
        return a_run(self.second, **more)

    def not_held(self, r: dict) -> dict:
        return {int(n): p["differences"] for n, p in r["points"].items() if not p["held"]}

    def test_two_runs_that_are_the_same(self) -> None:
        r = self.compared(self.a(), self.b())
        self.assertEqual(r, {"schema": "b2_comparison", "schema_version": 1, "set": "bram_3_0", "stored": str(self.stored), "second": str(self.second), "holds": True,
                             "verdict": {"17A6": "PASS", "second": "PASS", "wanted": "PASS"},
                             "points": {str(n): {"point": c.POINT[n], "held": True, "differences": 0, "first": []} for n in range(1, 8)},
                             "die": {"17A6": None, "second": None, "the_series_read_before": None, "given": False, "problems": []},
                             "not_held": {}, "frames_after_a_capture": None,
                             "image": {"17A6": ["crc32 02000000 6324", "51845404"], "second": ["crc32 02000000 6324", "51845404"], "the_plan_s": c.IMAGE},
                             "status_bits_beside_the_usual": {"17A6": [], "second": []}})
        self.assertEqual(c.POINT, {1: "the same question", 2: "the same verdict of the same judge", 3: "the same records", 4: "the same frames", 5: "the same status",
                                   6: "the same registers", 7: "the same words from the design"})

    def test_what_is_not_held_is_counted_and_holds_nothing_up(self) -> None:
        a = self.a(pl={"id": "0x42524131", "die": "0x160b5c163258854", "counter": ["0x00000010"]})
        b = self.b(pl={"id": "0x42524131", "die": "0x160b5c163258954", "counter": ["0x00000020"]})
        a["record"]["steps"][3] = step(c.IMAGE_STEP, "crc32 02000000 5d84", "2f3c6224")   # the run of 17A6 names its own image
        b["verdict"]["header"].update(sp="1eb0fd40", r9="1eb1aed0")
        for k in range(3):
            b["verdict"]["records"][k]["polls"] = [9, 9]
        r = self.compared(a, b)
        self.assertTrue(r["holds"])
        self.assertEqual(self.not_held(r), {})
        self.assertEqual({k: v["places_that_differ"] for k, v in r["not_held"].items()}, {c.POLLS: 3, c.CONTEXT: 2, c.DIE: 1, c.COUNTER: 1})
        self.assertEqual(list(r["not_held"]), sorted(r["not_held"]))
        self.assertEqual(r["not_held"][c.DIE], {"places_that_differ": 1, "first": [{"at": "pl.die", "17A6": "0x160b5c163258854", "second": "0x160b5c163258954"}]})
        self.assertEqual([d["at"] for d in r["not_held"][c.POLLS]["first"]], ["records[0].polls", "records[1].polls", "records[2].polls"])
        self.assertEqual(r["die"], {"17A6": "0x160b5c163258854", "second": "0x160b5c163258954", "the_series_read_before": None, "given": True, "problems": []})
        self.assertEqual(r["image"], {"17A6": ["crc32 02000000 5d84", "2f3c6224"], "second": ["crc32 02000000 6324", "51845404"], "the_plan_s": c.IMAGE})

    def test_each_point_is_the_one_its_place_is_counted_under(self) -> None:
        def verdict(b: dict) -> None:
            b["verdict"]["problems"] = ["the console showed another line"]
        def records(b: dict) -> None:
            b["verdict"]["records"][1]["kind"] = "baseline"
        def frames(b: dict) -> None:
            b["verdict"]["records"][1]["frame_sha256"][0] = "0" * 64
        def status(b: dict) -> None:
            b["verdict"]["records"][1]["int_sts_after"] = "50023004"
        def registers(b: dict) -> None:
            b["verdict"]["records"][1]["value_read"] = "0x00000101"
        def design(b: dict) -> None:
            b["verdict"]["pl"]["id"] = "0x42524130"
        def question(b: dict) -> None:
            b["record"]["steps"][2] = step("the parameter block is as intended", "crc32 10100000 80", "482c73aa")
        for n, change in ((1, question), (2, verdict), (3, records), (4, frames), (5, status), (6, registers), (7, design)):
            a, b = self.a(pl={"id": "0x42524131"}), self.b(pl={"id": "0x42524131"})
            change(b)
            r = self.compared(a, b)
            self.assertEqual((r["holds"], self.not_held(r), r["not_held"], r["die"]["problems"]), (False, {n: 1}, {}, []), change.__name__)
            self.assertEqual({k: p["held"] for k, p in r["points"].items()}, {str(k): k != n for k in range(1, 8)})
            self.assertEqual((len(r["points"][str(n)]["first"]), r["points"][str(n)]["point"]), (1, c.POINT[n]))
        self.assertEqual(r["points"]["7"]["first"], [{"at": "pl.id", "17A6": "0x42524131", "second": "0x42524130"}])

    def test_more_differences_than_are_written_out_are_counted(self) -> None:
        many = [(0x100 + k, []) for k in range(20)]
        a, b = self.a(records=many), self.b(records=many)
        for k in range(20):
            b["verdict"]["records"][k]["far"] = f"{0x900 + k:#010x}"
            b["verdict"]["records"][k]["polls"] = [1, 1]
        r = self.compared(a, b)
        self.assertEqual((r["holds"], self.not_held(r), len(r["points"]["3"]["first"]), r["points"]["3"]["first"][-1]["at"]), (False, {3: 20}, 12, "records[11].far"))
        self.assertEqual((r["not_held"][c.POLLS]["places_that_differ"], len(r["not_held"][c.POLLS]["first"])), (20, 12))

    def test_the_number_of_the_die(self) -> None:
        mine, theirs = {"id": "0x1", "die": "0x160b5c163258854"}, {"id": "0x1", "die": "0x160b5c163258954"}
        self.assertTrue(self.compared(self.a(pl=mine), self.b(pl=theirs), 0x160b5c163258954)["holds"])
        r = self.compared(self.a(pl=mine), self.b(pl=theirs), 0x160b5c163258955)
        self.assertEqual((r["holds"], self.not_held(r), r["die"]["problems"]),
                         (False, {}, ["the second die's run reads 0x160b5c163258954; the number the series read before is 0x160b5c163258955"]))
        r = self.compared(self.a(pl=mine), self.b(pl=mine))
        self.assertEqual((r["holds"], self.not_held(r), r["not_held"], r["die"]["problems"]),
                         (False, {}, {}, ["the second die's run reads 0x160b5c163258854, the number of 17A6: the board is 17A6, or the run is one of its own"]))
        r = self.compared(self.a(pl=mine), self.b(pl={"id": "0x1"}))                     # the place is set aside as the number of the die, and the rule of the die has it
        self.assertEqual((r["holds"], self.not_held(r), r["die"]["problems"]), (False, {}, ["one of the two runs gives the number of its die and the other does not"]))
        self.assertEqual(r["not_held"], {c.DIE: {"places_that_differ": 1, "first": [{"at": "pl.die", "17A6": "0x160b5c163258854", "second": c.ABSENT}]}})

    def test_a_bit_of_the_status_no_run_that_passed_has_shown(self) -> None:
        a, b = self.a(), self.b()
        a["verdict"]["records"][1]["int_sts"] = b["verdict"]["records"][1]["int_sts"] = [USUAL, "50033024"]     # bit 5: shown before
        r = self.compared(a, b)
        self.assertEqual((r["holds"], r["status_bits_beside_the_usual"]), (True, {"17A6": [5], "second": [5]}))
        b["verdict"]["records"][1]["int_sts"] = [USUAL, "500330a4"]
        r = self.compared(a, b)
        self.assertEqual((r["holds"], self.not_held(r), r["status_bits_beside_the_usual"]), (False, {5: 2}, {"17A6": [5], "second": [5, 7]}))
        self.assertEqual(r["points"]["5"]["first"], [{"at": "records[1].int_sts", "17A6": [USUAL, "50033024"], "second": [USUAL, "500330a4"]},
                                                     {"at": "the bits of the status beside the usual ones", "second": [7], "shown_by_a_stored_run_of_17A6_that_passed": [5]}])
        a["verdict"]["records"][1]["int_sts"] = [USUAL, "500330a4"]                      # were both runs to show it, it is still a bit no run that passed has shown
        r = self.compared(a, b)
        self.assertEqual((r["holds"], self.not_held(r)), (False, {5: 1}))

    def test_each_thing_the_run_script_recorded_is_held_under_its_point(self) -> None:
        want = {"went": 2, "stop": 2, "problems": 2, "judge_error": 2, "return_code": 2, "console": 2, "judge": 2, "verdict": 2, "result_words": 3, "int_sts_afterwards": 5}
        self.assertEqual(dict(c.RECORD), want)
        for key, n in want.items():
            b = self.b()
            b["record"][key] = "another"
            r = self.compared(self.a(), b)
            self.assertEqual((r["holds"], self.not_held(r)), (False, {n: 1}), key)
            self.assertEqual(r["points"][str(n)]["first"], [{"at": f"the run's record: {key}", "17A6": PASSED.get(key, c.ABSENT), "second": "another"}])
        b = self.b()
        del b["record"]["judge"], b["record"]["int_sts_afterwards"]
        r = self.compared(self.a(), b)
        self.assertEqual(self.not_held(r), {2: 1, 5: 1})
        self.assertEqual(r["points"]["2"]["first"], [{"at": "the run's record: judge", "17A6": "PASS", "second": c.ABSENT}])
        b = self.b()
        b["record"].update(started="2027-01-01T00:00:00+0000", card_file="sffffff.bin", board_crc32="00000000", host_crc32="00000000", replies_not_whole=[3])
        self.assertTrue(self.compared(self.a(), b)["holds"])

    def test_the_question_is_asked_of_the_two_records(self) -> None:
        b = self.b()
        b["record"]["plan"] = {"share": 1}
        b["record"]["steps"][3] = step(c.IMAGE_STEP, "crc32 02000000 5d84", "2f3c6224")
        r = self.compared(self.a(), b)
        self.assertEqual((r["holds"], self.not_held(r)), (False, {1: 2}))
        self.assertEqual([d["at"] for d in r["points"]["1"]["first"]], ["the run's record: plan", "the image of the second die's run, by the board's checksum of it"])
        self.assertEqual(r["image"]["second"], ["crc32 02000000 5d84", "2f3c6224"])
        r = self.compared(self.a(), self.b(), image={"sha256": "0" * 64, "step": THE_IMAGE["step"]})
        self.assertEqual((r["holds"], self.not_held(r), r["points"]["1"]["first"][0]["at"]), (False, {1: 1}, "the image the set on disk is of"))

    def test_the_two_runs_are_of_one_set(self) -> None:
        with self.assertRaises(c.Refused) as e:
            self.compared(self.a(), self.b(stage="bram_3_1"))
        self.assertEqual(str(e.exception), "the two runs are not of one set: bram_3_0 and bram_3_1")

    def test_a_run_of_17A6_that_did_not_pass_is_not_one_another_run_is_held_to(self) -> None:
        said = (f"{self.stored}: not a run of 17A6 another run is held to — a run of bram_3_0 is held to one that went through, was judged PASS then and is now, "
                "and has no stop and no problem in its record")
        def now(a: dict) -> None:
            a["verdict"]["verdict"] = "FAIL"
        for change in (lambda a: a["record"].update(judge="FAIL"), lambda a: a["record"].pop("judge"), lambda a: a["record"].update(went=False), lambda a: a["record"].update(went="yes"),
                       lambda a: a["record"].pop("went"), lambda a: a["record"].update(stop="it stopped"), lambda a: a["record"].update(problems=["the console showed another line"]),
                       now, lambda a: a["verdict"].pop("verdict")):
            a = self.a()
            change(a)
            with self.assertRaises(c.Refused) as e:
                self.compared(a, self.b())
            self.assertEqual(str(e.exception), said)
        a = self.a()
        a["record"].update(stop="", problems=[], verdict="FAIL")                         # no stop and no problem; the record's own last word is not what is asked
        self.assertFalse(self.compared(a, self.b())["holds"])                            # held to, and that word differs under point 2

    def test_the_control_is_held_to_the_run_of_17A6_that_did_not_pass(self) -> None:
        failed = dict(PASSED, judge="FAIL", verdict="FAIL")
        def control(d: Path) -> dict:
            return a_run(d, stage="bram_13_0", record=a_record(**failed), verdict="FAIL", problems=["the write did not take"])
        r = self.compared(control(self.stored), control(self.second))
        self.assertEqual((r["holds"], r["set"], r["verdict"]), (True, "bram_13_0", {"17A6": "FAIL", "second": "FAIL", "wanted": "FAIL"}))
        b = control(self.second)
        b["verdict"].update(verdict="PASS", problems=[])                                 # the control passing on the second die is a difference
        r = self.compared(control(self.stored), b)
        self.assertEqual((r["holds"], self.not_held(r), r["verdict"]), (False, {2: 2}, {"17A6": "FAIL", "second": "PASS", "wanted": "FAIL"}))
        with self.assertRaises(c.Refused) as e:                                          # a run of the control that passed on 17A6 is not the run of the plan
            self.compared(a_run(self.stored, stage="bram_13_0"), control(self.second))
        self.assertIn("a run of bram_13_0 is held to one that went through, was judged FAIL then and is now", str(e.exception))
        with self.assertRaises(c.Refused) as e:                                          # and a run of any other set that did not pass is not one either
            self.compared(a_run(self.stored, record=a_record(**failed), verdict="FAIL"), self.b())
        self.assertIn("a run of bram_3_0 is held to one that went through, was judged PASS then and is now", str(e.exception))
        self.assertEqual(c.CONTROLS, ("bram_13_0",))

    def test_frames_read_after_a_capture_are_held_at_the_places_of_the_table(self) -> None:
        a = after_a_capture(self.stored)
        self.assertEqual(self.compared(a, after_a_capture(self.second))["frames_after_a_capture"],
                         {"places_of_the_table_in_the_frames_read": 3, "frames": 5, "frames_that_differ": 0, "bits_that_differ_at_places": 0, "first_at_places": [],
                          "bits_that_differ_elsewhere": 0, "first_elsewhere": []})
        elsewhere = copy.deepcopy(THE_RECORDS)
        elsewhere[1][1][0][50] ^= 1 << 9
        r = self.compared(a, after_a_capture(self.second, elsewhere))
        self.assertEqual((r["holds"], self.not_held(r), r["frames_after_a_capture"]["bits_that_differ_elsewhere"], r["frames_after_a_capture"]["bits_that_differ_at_places"]), (True, {}, 1, 0))
        self.assertEqual(r["not_held"], {c.CAPTURED: {"places_that_differ": 1, "first": [{"at": "records[1].frame_sha256", "17A6": a["verdict"]["records"][1]["frame_sha256"],
                                                                                         "second": [c.digest(f) for f in elsewhere[1][1]]}]}})
        at_a_place = copy.deepcopy(THE_RECORDS)
        at_a_place[1][1][1][7] ^= 1
        r = self.compared(a, after_a_capture(self.second, at_a_place))
        self.assertEqual((r["holds"], self.not_held(r), r["frames_after_a_capture"]["bits_that_differ_at_places"]), (False, {4: 1}, 1))
        self.assertEqual(r["points"]["4"]["first"], [{"at": "the places of the table, in the frames read after a capture", "bits_that_differ": 1,
                                                      "first": [{"record": 1, "state": 1, "far": "0x00000101", "word": 7, "bit": 0, "17A6": 1, "second": 0}]}])

    def test_only_the_sets_read_after_a_capture_are_held_so(self) -> None:
        elsewhere = copy.deepcopy(THE_RECORDS)
        elsewhere[1][1][0][50] ^= 1 << 9
        a, b = after_a_capture(self.stored), after_a_capture(self.second, elsewhere)
        a["stage"] = b["stage"] = "s5_w16"                                               # the same two runs as runs of another set: the digests are held
        r = self.compared(a, b)
        self.assertEqual((r["holds"], self.not_held(r), r["not_held"], r["frames_after_a_capture"]), (False, {4: 1}, {}, None))
        self.assertEqual(r["points"]["4"]["first"][0]["at"], "records[1].frame_sha256")
        self.assertEqual(c.CAPTURES, ("s3_4w",))


class WhatAChainWrote(unittest.TestCase):
    def files(self, a, b) -> tuple[Path, Path]:
        home = Path(scratch_dirs.mkdtemp(prefix="smb2m_"))
        (home / "a.json").write_text(json.dumps(a))
        (home / "b.json").write_text(json.dumps(b))
        return home / "a.json", home / "b.json"

    def table(self, sha: str = "aa", entries=None) -> dict:
        return {"schema": "ram_map", "cells": 2, "runs": {"code": {"dir": "run00", "result_sha256": sha}, "singles": [{"dir": "run01", "share": 0, "result_sha256": sha + "1"}]},
                "part_1": {"runs": [{"dir": "run00", "result_sha256": "p" + sha}]},
                "entries": entries or [{"address": "0x00401222/62/31", "cell": 0}, {"address": "0x00401222/62/30", "cell": 1}]}

    def test_the_same_but_for_the_digests_that_name_the_runs(self) -> None:
        a, b = self.files(self.table("aa"), self.table("bb"))
        r = c.compare_made(a, b)
        self.assertEqual(r, {"schema": "b2_comparison", "schema_version": 1, "stored": str(a), "second": str(b), "what": "ram_map", "holds": True,
                             "differences": 0, "first": [], "results_named_that_differ": 3})
        self.assertEqual(c.compare_made(*self.files(self.table(), self.table()))["results_named_that_differ"], 0)

    def test_an_entry_that_is_not_the_same(self) -> None:
        other = [{"address": "0x00401222/62/31", "cell": 0}, {"address": "0x00401222/62/29", "cell": 1}]
        r = c.compare_made(*self.files(self.table("aa"), self.table("bb", other)))
        self.assertEqual((r["holds"], r["differences"], r["results_named_that_differ"]), (False, 1, 3))
        self.assertEqual(r["first"], [{"at": "entries[1].address", "17A6": "0x00401222/62/30", "second": "0x00401222/62/29"}])

    def test_an_entry_more_and_a_run_more_are_differences(self) -> None:
        more = [{"address": "0x00401222/62/31", "cell": 0}, {"address": "0x00401222/62/30", "cell": 1}, {"address": "0x00401222/62/29", "cell": 2}]
        self.assertEqual(c.compare_made(*self.files(self.table(), self.table(entries=more)))["first"][0]["at"], "entries")
        b = self.table()
        b["runs"]["singles"].append({"dir": "run02", "share": 1, "result_sha256": "cc"})
        r = c.compare_made(*self.files(self.table(), b))
        self.assertEqual((r["holds"], [d["at"] for d in r["first"]]), (False, ["runs.singles"]))

    def test_the_name_of_a_run_and_what_else_stands_beside_its_digest_is_held(self) -> None:
        b = self.table()
        b["runs"]["code"]["dir"] = "run07"
        b["runs"]["singles"][0]["share"] = 1
        r = c.compare_made(*self.files(self.table(), b))
        self.assertEqual((r["holds"], [d["at"] for d in r["first"]]), (False, ["runs.code.dir", "runs.singles[0].share"]))

    def test_only_an_entry_of_that_very_name_is_set_aside(self) -> None:
        a = {"result_sha256": "1", "x": {"result_sha256_of": "1", "the_result_sha256": "1", "result_sha256": {"inner": "1"}}}
        b = {"result_sha256": "2", "x": {"result_sha256_of": "2", "the_result_sha256": "2", "result_sha256": {"inner": "2"}}}
        r = c.compare_made(*self.files(a, b))
        self.assertEqual((r["results_named_that_differ"], [d["at"] for d in r["first"]]), (1, ["x.result_sha256_of", "x.the_result_sha256", "x.result_sha256.inner"]))
        self.assertIsNone(r["what"])

    def test_more_differences_than_are_written_out_are_counted(self) -> None:
        a = self.table(entries=[{"cell": k} for k in range(20)])
        b = self.table(entries=[{"cell": k + 100} for k in range(20)])
        r = c.compare_made(*self.files(a, b))
        self.assertEqual((r["differences"], len(r["first"]), r["first"][-1]["at"]), (20, 12, "entries[11].cell"))
        self.assertEqual(c.WRITTEN_OUT, 12)

    def test_what_is_not_a_file_a_chain_wrote_is_refused(self) -> None:
        a, b = self.files(self.table(), self.table())
        with self.assertRaises(c.Refused) as e:
            c.compare_made(a, b.with_name("none.json"))
        self.assertIn("what a chain wrote cannot be read: FileNotFoundError", str(e.exception))
        b.write_text("{ not json")
        with self.assertRaises(c.Refused) as e:
            c.compare_made(a, b)
        self.assertIn("what a chain wrote cannot be read: JSONDecodeError", str(e.exception))
        self.assertIsNone(c.compare_made(*self.files([1, 2], [1, 2]))["what"])

    def test_the_stored_files_of_two_chains_of_17A6_held_to_themselves_and_to_one_another(self) -> None:
        ram, srl = EVIDENCE / "s2_3_17A6_2026-11-23" / "ram_map.json", EVIDENCE / "s2_4b_17A6_2026-11-23" / "srl_map.json"
        r = c.compare_made(ram, ram)
        self.assertEqual((r["holds"], r["what"], r["stored"], r["results_named_that_differ"]), (True, "ram_map", "evidence/s2_3_17A6_2026-11-23/ram_map.json", 0))
        r = c.compare_made(ram, srl)
        self.assertEqual((r["holds"], r["results_named_that_differ"] > 0, r["differences"] > 5), (False, True, True))


class ThePlanAsAWhole(unittest.TestCase):
    """The walk over the runs of the plan, with the two comparisons made up: what each says of two real runs is in the
    classes above, and of the fifty stored runs in tests/test_board_evidence.py."""

    def setUp(self) -> None:
        self.home = Path(scratch_dirs.mkdtemp(prefix="smb2a_"))
        self.asked: list[tuple] = []
        self.dies: dict[str, str | None] = {}            # what a run of the second die reads, by "<step>/<run>"; none: its design does not give it
        self.fails: dict[str, object] = {}               # what does not hold, or is refused

    def store(self, *but: str, files: bool = True) -> None:
        """Every run and every file of the plan, as a directory or a file of the second die that is there."""
        for _, step, _, runs, made in c.PLAN:
            for name in runs:
                if f"{step}/{name}" not in but:
                    (self.home / f"{step}_F8B3" / name).mkdir(parents=True, exist_ok=True)
            for name in made if files else ():
                if f"{step}/{name}" not in but:
                    (self.home / f"{step}_F8B3").mkdir(parents=True, exist_ok=True)
                    (self.home / f"{step}_F8B3" / name).write_text("{}")

    def key(self, second: Path) -> str:
        return f"{second.parent.name.removesuffix('_F8B3')}/{second.name}"

    def a_run(self, stored: Path, second: Path, die: int | None = None) -> dict:
        key = self.key(second)
        self.asked.append(("run", str(stored.relative_to(c.EVIDENCE)), key, die))
        if isinstance(self.fails.get(key), Exception):
            raise self.fails[key]
        reads = self.dies.get(key)
        return {"holds": key not in self.fails, "die": {"second": reads, "given": reads is not None}}

    def a_file(self, stored: Path, second: Path) -> dict:
        key = self.key(second)
        self.asked.append(("made", str(stored.relative_to(c.EVIDENCE)), key))
        if isinstance(self.fails.get(key), Exception):
            raise self.fails[key]
        return {"holds": key not in self.fails}

    def all(self, board: str = "F8B3") -> dict:
        with mock.patch.object(c, "compare_runs", self.a_run), mock.patch.object(c, "compare_made", self.a_file):
            return c.compare_all(board, self.home)

    def test_the_runs_of_the_plan(self) -> None:
        self.assertEqual([(row, step, theirs, len(runs), made) for row, step, theirs, runs, made in c.PLAN], [
            (1, "s1a", "s1a_17A6_2026-11-13", 1, ()), (2, "bram_3", "bram_3_17A6", 3, ()), (3, "s5_1", "s5_1_17A6", 16, ("candidates.json",)),
            (4, "s5_3", "s5_3_17A6", 8, ("confirmed.json",)), (5, "s2_3", "s2_3_17A6_2026-11-23", 5, ("ram_map.json",)),
            (6, "s2_4b", "s2_4b_17A6_2026-11-23", 4, ("srl_map.json",)), (7, "s2_5b", "s2_5b_17A6", 1, ()),
            (8, "s3_4_part2", "s3_4_part2_17A6", 2, ("ff_map.json", "rule.json")), (9, "bram_10", "bram_10_17A6", 2, ()), (10, "bram_8", "bram_8_17A6", 3, ()),
            (11, "bram_17", "bram_17_17A6", 1, ()), (12, "bram_14", "bram_14_17A6", 1, ()), (13, "s5_5", "s5_5_17A6", 1, ()), (14, "s5_4", "s5_4_17A6", 1, ()),
            (15, "bram_13", "bram_13_17A6", 1, ())])
        self.assertEqual(sum(len(runs) for _, _, _, runs, _ in c.PLAN), 50)
        self.assertEqual({step: runs for _, step, _, runs, _ in c.PLAN if len(runs) == 1},
                         {"s1a": ("run1",), "s2_5b": ("run00",), "bram_17": ("run00",), "bram_14": ("run05",), "s5_5": ("run00",), "s5_4": ("run08",), "bram_13": ("run00",)})
        self.assertEqual(c.PLAN[2][3], tuple(f"run{k:02d}" for k in range(16)))
        self.assertEqual((c.PLAN[1][3], c.PLAN[7][3]), (("run00", "run01", "run02"), ("run00", "run01")))
        for _, _, theirs, runs, made in c.PLAN:          # each is a run of 17A6 that is stored, and a file its chain wrote
            for name in runs:
                self.assertTrue((c.EVIDENCE / theirs / name / "run.json").is_file(), f"{theirs}/{name}")
            for name in made:
                self.assertTrue((c.EVIDENCE / theirs / name).is_file(), f"{theirs}/{name}")
        self.assertEqual(c.EVIDENCE, ROOT / "evidence")

    def test_no_run_of_the_second_die_stored(self) -> None:
        r = self.all()
        self.assertEqual((r["schema"], r["schema_version"], r["board"], r["holds"], r["runs"], r["die"]), ("b2_comparison", 1, "F8B3", False, {"planned": 50, "stored": 0, "hold": 0}, None))
        self.assertEqual(self.asked, [])
        self.assertEqual(r["rows"][2], {"row": 3, "17A6": "evidence/s5_1_17A6", "second": str(self.home / "s5_1_F8B3"), "runs": dict.fromkeys(c.PLAN[2][3]),
                                        "made": {"candidates.json": None}, "holds": False})
        self.assertEqual([e["row"] for e in r["rows"]], list(range(1, 16)))

    def test_every_run_and_every_file_stored_and_the_same(self) -> None:
        self.store()
        r = self.all()
        self.assertEqual((r["holds"], r["runs"], r["die"], [e["holds"] for e in r["rows"]]), (True, {"planned": 50, "stored": 50, "hold": 50}, None, [True] * 15))
        self.assertEqual(len(self.asked), 56)
        self.assertEqual(self.asked[:5], [("run", "s1a_17A6_2026-11-13/run1", "s1a/run1", None), ("run", "bram_3_17A6/run00", "bram_3/run00", None),
                                          ("run", "bram_3_17A6/run01", "bram_3/run01", None), ("run", "bram_3_17A6/run02", "bram_3/run02", None),
                                          ("run", "s5_1_17A6/run00", "s5_1/run00", None)])
        self.assertEqual([x for x in self.asked if x[0] == "made"], [("made", "s5_1_17A6/candidates.json", "s5_1/candidates.json"), ("made", "s5_3_17A6/confirmed.json", "s5_3/confirmed.json"),
                                                                     ("made", "s2_3_17A6_2026-11-23/ram_map.json", "s2_3/ram_map.json"), ("made", "s2_4b_17A6_2026-11-23/srl_map.json", "s2_4b/srl_map.json"),
                                                                     ("made", "s3_4_part2_17A6/ff_map.json", "s3_4_part2/ff_map.json"), ("made", "s3_4_part2_17A6/rule.json", "s3_4_part2/rule.json")])
        self.assertEqual(self.asked[-1], ("run", "bram_13_17A6/run00", "bram_13/run00", None))
        self.assertEqual(r["rows"][7]["made"], {"ff_map.json": {"holds": True}, "rule.json": {"holds": True}})
        self.assertEqual(r["rows"][0]["runs"], {"run1": {"holds": True, "die": {"second": None, "given": False}}})

    def test_the_directories_are_those_of_the_board_that_is_named(self) -> None:
        self.store()
        r = self.all("08EB")
        self.assertEqual((r["board"], r["runs"], self.asked, r["rows"][0]["second"]), ("08EB", {"planned": 50, "stored": 0, "hold": 0}, [], str(self.home / "s1a_08EB")))

    def test_the_number_the_first_run_gives_is_what_every_later_run_is_held_to(self) -> None:
        self.store()
        self.dies = {"bram_3/run01": "0x22", "bram_3/run02": "0x23", "bram_10/run00": "0x22"}
        r = self.all()
        self.assertEqual(r["die"], "0x22")
        given = {x[2]: x[3] for x in self.asked if x[0] == "run"}
        self.assertEqual((given["s1a/run1"], given["bram_3/run00"], given["bram_3/run01"]), (None, None, None))
        self.assertEqual({d for k, d in given.items() if k not in ("s1a/run1", "bram_3/run00", "bram_3/run01")}, {0x22})
        self.assertEqual(len(given), 50)

    def test_a_run_that_does_not_hold_or_is_refused_or_is_not_there(self) -> None:
        self.store("bram_8/run01")
        self.fails = {"s5_1/run03": True, "s2_3/run00": c.Refused("the two runs are not of one set: s2_3c and s2_3s")}
        r = self.all()
        self.assertEqual((r["holds"], r["runs"]), (False, {"planned": 50, "stored": 49, "hold": 47}))
        self.assertEqual([e["row"] for e in r["rows"] if not e["holds"]], [3, 5, 10])
        self.assertEqual(r["rows"][4]["runs"]["run00"], {"holds": False, "refused": "the two runs are not of one set: s2_3c and s2_3s"})
        self.assertEqual((r["rows"][9]["runs"]["run01"], r["rows"][2]["runs"]["run03"]["holds"], r["rows"][2]["runs"]["run04"]["holds"]), (None, False, True))
        self.assertEqual(len(self.asked), 55)                                            # every other run is still held, and every file

    def test_a_file_a_chain_wrote_that_differs_or_cannot_be_read_or_is_not_there(self) -> None:
        for fails, but, rows in (({"s2_4b/srl_map.json": True}, (), [6]), ({"s5_3/confirmed.json": c.Refused("what a chain wrote cannot be read: JSONDecodeError")}, (), [4]),
                                 ({}, ("s3_4_part2/rule.json",), [8])):
            self.setUp()
            self.store(*but)
            self.fails = fails
            r = self.all()
            self.assertEqual((r["holds"], r["runs"], [e["row"] for e in r["rows"] if not e["holds"]]), (False, {"planned": 50, "stored": 50, "hold": 50}, rows))
        self.assertEqual(r["rows"][7]["made"], {"ff_map.json": {"holds": True}, "rule.json": None})
        self.setUp()
        self.store(files=False)
        r = self.all()
        self.assertEqual((r["holds"], [e["row"] for e in r["rows"] if not e["holds"]]), (False, [3, 4, 5, 6, 8]))

    def test_an_error_that_is_no_refusal_is_not_set_down_as_a_run_that_does_not_hold(self) -> None:
        self.store()
        self.fails = {"bram_3/run00": KeyError("far")}
        with self.assertRaises(KeyError):
            self.all()
        self.assertEqual(c.one(lambda x: {"holds": x}, True), {"holds": True})
        def refuses() -> dict:
            raise c.Refused("no")
        self.assertEqual(c.one(refuses), {"holds": False, "refused": "no"})


class TheCommand(unittest.TestCase):
    def run_it(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = c.main(["b2_compare.py", *args])
        return code, out.getvalue()

    def test_a_run_ends_in_zero_where_it_holds_and_in_one_where_it_does_not(self) -> None:
        asked: list[tuple] = []
        for holds, code in ((True, 0), (False, 1)):
            def compare(stored: Path, second: Path, die, holds: bool = holds) -> dict:
                asked.append((stored, second, die))
                return {"holds": holds, "set": "bram_3_0"}
            with mock.patch.object(c, "compare_runs", compare):
                self.assertEqual(self.run_it("run", "--stored", "a/run00", "--second", "b/run00"), (code, json.dumps({"holds": holds, "set": "bram_3_0"}, indent=1) + "\n"))
        self.assertEqual(asked, [(Path("a/run00"), Path("b/run00"), None)] * 2)

    def test_which_of_the_two_is_the_stored_run_is_said_by_name_and_the_number_of_the_die_in_hexadecimal(self) -> None:
        asked: list[tuple] = []
        def compare(stored: Path, second: Path, die) -> dict:
            asked.append((stored, second, die))
            return {"holds": True}
        with mock.patch.object(c, "compare_runs", compare):
            self.assertEqual(self.run_it("run", "--second", "b", "--stored", "a", "--die", "0x160b5c163258954")[0], 0)
            self.assertEqual(self.run_it("run", "--stored", "a", "--die", "160B5C163258955", "--second", "b")[0], 0)
            self.assertEqual(self.run_it("run", "--stored", "a", "--second", "b", "--die", "10")[0], 0)
        self.assertEqual(asked, [(Path("a"), Path("b"), 0x160b5c163258954), (Path("a"), Path("b"), 0x160b5c163258955), (Path("a"), Path("b"), 16)])

    def test_what_two_chains_wrote(self) -> None:
        asked: list[tuple] = []
        for holds, code in ((True, 0), (False, 1)):
            def compare(stored: Path, second: Path, holds: bool = holds) -> dict:
                asked.append((stored, second))
                return {"holds": holds}
            with mock.patch.object(c, "compare_made", compare), mock.patch.object(c, "compare_runs", side_effect=AssertionError("not a run")):
                self.assertEqual(self.run_it("made", "--stored", "a/ram_map.json", "--second", "b/ram_map.json"), (code, json.dumps({"holds": holds}, indent=1) + "\n"))
        self.assertEqual(asked, [(Path("a/ram_map.json"), Path("b/ram_map.json"))] * 2)

    def test_the_plan_as_a_whole_ends_as_it_holds(self) -> None:
        for holds, code in ((True, 0), (False, 1)):
            with mock.patch.object(c, "compare_all", lambda board, holds=holds: {"board": board, "holds": holds}):
                self.assertEqual(self.run_it("all", "--board", "F8B3"), (code, json.dumps({"board": "F8B3", "holds": holds}, indent=1) + "\n"))

    def test_what_cannot_be_held_together_ends_in_two_with_the_reason(self) -> None:
        for name, args in (("compare_runs", ("run", "--stored", "a", "--second", "b")), ("compare_made", ("made", "--stored", "a", "--second", "b")), ("compare_all", ("all", "--board", "F8B3"))):
            with mock.patch.object(c, name, side_effect=c.Refused("the two runs are not of one set: bram_3_0 and bram_3_1")):
                self.assertEqual(self.run_it(*args), (2, "REFUSED: the two runs are not of one set: bram_3_0 and bram_3_1\n"), name)

    def test_an_error_that_is_no_refusal_ends_in_two_and_not_in_one(self) -> None:
        with mock.patch.object(c, "compare_runs", side_effect=KeyError("far")):
            self.assertEqual(self.run_it("run", "--stored", "a", "--second", "b"), (2, "REFUSED: the two could not be held together: KeyError: 'far'\n"))

    def test_a_command_that_is_none_of_the_three_or_lacks_what_it_needs_ends_in_two_and_holds_nothing(self) -> None:
        never = AssertionError("nothing is held")
        with mock.patch.object(c, "compare_runs", side_effect=never), mock.patch.object(c, "compare_made", side_effect=never), mock.patch.object(c, "compare_all", side_effect=never):
            for args in ((), ("run",), ("run", "--stored", "a"), ("run", "--second", "b"), ("judge", "--stored", "a", "--second", "b"),
                         ("run", "--stored", "a", "--second", "b", "--die", "not a number"), ("made", "--stored", "a", "--second", "b", "--die", "5"),
                         ("all",), ("all", "--stored", "a", "--second", "b"), ("run", "--stored", "a", "--second", "b", "--board", "F8B3"), ("--board", "F8B3"),
                         ("run", "--help"), ("--help",)):
                self.assertEqual(self.run_it(*args)[0], 2, args)
            self.assertEqual(self.run_it("run", "--stored", "a"), (2, ""))

    def test_the_file_is_a_command(self) -> None:
        program, files = str(ROOT / "host" / "b2_compare.py"), EVIDENCE / "s5_3_17A6"
        r = subprocess.run([sys.executable, "-B", program, "made", "--stored", str(files / "confirmed.json"), "--second", str(files / "confirmed.json")], capture_output=True, text=True)
        self.assertEqual((r.returncode, json.loads(r.stdout)["holds"], json.loads(r.stdout)["what"]), (0, True, "s5_3_confirmed"))
        r = subprocess.run([sys.executable, "-B", program, "made", "--stored", str(files / "confirmed.json"), "--second", str(EVIDENCE / "s5_1_17A6" / "candidates.json")],
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, json.loads(r.stdout)["holds"]), (1, False))
        r = subprocess.run([sys.executable, "-B", program, "made", "--stored", str(files / "confirmed.json"), "--second", str(files / "none.json")], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.startswith("REFUSED: what a chain wrote cannot be read: FileNotFoundError: ")), (2, True), r.stdout)


if __name__ == "__main__":
    unittest.main()
