"""S3.4 on the host: the states of parts 1 and 2 and their lists — host/s3_4_states.py; docs/s3_plan.md, sections
41 to 44.

The design is s3b: 222 sites of eight flip-flops. What a state writes, what every site then holds and what PROBES must
then read are three things here, and each is held to a reckoning written again in this file and to what the design's
bench printed of the simulated design. Nothing here says where a flip-flop lies on the device."""
from __future__ import annotations

import copy
import json
import re
import sys
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s3_1_states as st31  # noqa: E402
import s3_2_states as st32  # noqa: E402
import s3_3_states as st33  # noqa: E402
import s3_4_states as st  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES  # noqa: E402

DESIGN = json.loads((ROOT / "pl" / "s3b" / "design.json").read_text())
S3A = json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
PL = 0x40000000
STOP, PROBES, CAPTURE, COUNT, COUNTS = PL + 0x0C, PL + 0x10, PL + 0x18, PL + 0x08, PL + 0x1C
KINDS = ["FDRE", "FDSE", "FDCE", "FDPE"]


def word64(n: int) -> int:
    """The arithmetic of the initial values, written here again (docs/s2_plan.md, section 46)."""
    mask = (1 << 64) - 1
    x = (0x9E3779B97F4A7C15 * n) & mask
    x ^= x >> 29
    x = (x * 0xBF58476D1CE4E5B9) & mask
    return x ^ (x >> 32)


def kind(s: int) -> str:
    return "FDRE" if s == 110 else KINDS[s % 4]


def init(s: int) -> int:
    return 0x69 if s == 110 else word64(s + 1) & 0xFF


def holds(operation: str | None, argument: int, s: int) -> int:
    """What the eight of site s hold: this file's own reckoning."""
    if operation is None or operation == "INIT":
        return init(s)
    if operation == "BYTE":
        return argument
    if operation == "DRIVE":
        return 0xFF if kind(s) in ("FDSE", "FDPE") else 0x00
    bits = sum(((8 * s + k) >> argument & 1) << k for k in range(8))
    return bits if operation == "CODE" else bits ^ 0xFF


def must_read(bytes_by_site: list[int]) -> int:
    out = 0
    for k in range(8):
        column = [b >> k & 1 for b in bytes_by_site]
        out |= int(any(column)) << k | int(all(column)) << (8 + k) | (sum(column) & 1) << (16 + k)
    return out


def found(places: list[tuple[int, int, int, bool, int]], **change) -> dict:
    """What part 1's chain would write of a device on which these places were found."""
    frames: dict[str, int] = {}
    for far, *_ in places:
        frames[f"{far:#010x}"] = frames.get(f"{far:#010x}", 0) + 1
    doc = {"schema": st.FOUND_BY, "design": "s3b", "candidates": len(places), "frames_with_candidates": frames,
           "places": [{"far": f"{far:#010x}", "word": w, "bit": b, "inverted": inv, "as_loaded": v} for far, w, b, inv, v in places]}
    doc.update(change)
    return doc


class TheDesignAsTheStatesTakeIt(unittest.TestCase):
    def test_the_sites_their_kinds_and_initial_bytes_come_from_the_design_s_record(self) -> None:
        self.assertEqual(st.sites(DESIGN), [(kind(s), init(s)) for s in range(222)])
        self.assertEqual((st.SITES, st.POSITIONS, st.PROBES, st.CODE_BITS), (222, 8, 1776, 11))
        self.assertEqual((st.PROBES - 1).bit_length(), st.CODE_BITS)
        self.assertEqual(st.OPERATIONS, DESIGN["operations"]["codes"])
        self.assertEqual(st.READ, DESIGN["read_of_probes"])
        self.assertEqual(tuple(st.KINDS), tuple(KINDS))
        self.assertEqual(st.registers(DESIGN), st31.registers(S3A), "the eight registers, on s3a's addresses")
        self.assertEqual(st.DESIGN, ROOT / "pl" / "s3b" / "design.json")

    def test_a_record_that_is_not_of_222_sites_of_eight_is_refused(self) -> None:
        def changed(f) -> dict:
            d = copy.deepcopy(DESIGN); f(d); return d
        for name, f in (("a site missing", lambda d: d["probes"]["at"].pop()),
                        ("a site more", lambda d: d["probes"]["at"].append(dict(d["probes"]["at"][0], site=222))),
                        ("two sites in each other's place", lambda d: d["probes"]["at"].__setitem__(slice(3, 5), d["probes"]["at"][3:5][::-1])),
                        ("a kind that is none", lambda d: d["probes"]["at"][7].__setitem__("primitive", "FDXE")),
                        ("an initial byte that is a number", lambda d: d["probes"]["at"][7].__setitem__("init", 0x46)),
                        ("an initial byte of three digits", lambda d: d["probes"]["at"][7].__setitem__("init", "0x146")),
                        ("seven probes at a site", lambda d: d["probes"]["at"][7]["cells"].pop()),
                        ("another count of probes", lambda d: d["probes"].__setitem__("count", 1775)),
                        ("another count of sites", lambda d: d["probes"].__setitem__("sites", 221)),
                        ("no probes", lambda d: d.pop("probes"))):
            with self.subTest(name), self.assertRaisesRegex(ValueError, "the design's record does not give"):
                st.sites(changed(f))
        for no_record in (None, [], "s3b", {"probes": []}):
            with self.assertRaises(ValueError):
                st.sites(no_record)

    def test_the_word_of_an_operation_and_what_is_none(self) -> None:
        self.assertEqual([st.word("BYTE", 0xA5), st.word("CODE", 10), st.word("CODE_N", 0), st.word("INIT"), st.word("DRIVE")],
                         [0x00A5, 0x010A, 0x0200, 0x0300, 0x0400])
        for operation, argument in (("CODE", 11), ("CODE_N", 11), ("INIT", 1), ("DRIVE", 1), ("BYTE", 256), ("BYTE", -1), ("BYTE", True), ("LOAD", 0), (None, 0)):
            with self.subTest(operation=operation, argument=argument), self.assertRaisesRegex(ValueError, "no operation of the design"):
                st.word(operation, argument)

    def test_what_every_site_holds_after_an_operation_by_this_file_s_reckoning(self) -> None:
        for operation, arguments in (("BYTE", (0x00, 0xFF, 0x01, 0x80, 0xA5)), ("CODE", range(11)), ("CODE_N", range(11)), ("INIT", (0,)), ("DRIVE", (0,))):
            for a in arguments:
                h = st.held(operation, a, DESIGN)
                self.assertEqual(h, [holds(operation, a, s) for s in range(222)], (operation, a))
                self.assertEqual(st.reads_of(h), must_read(h), (operation, a))
        self.assertEqual(st.reads_of([init(s) for s in range(222)]), 0x001F00FF, "as loaded, as the design's tests have it")
        for no_bytes in ([0] * 221, [0] * 223, [0] * 221 + [256], [0] * 221 + [True]):
            with self.assertRaises(ValueError):
                st.reads_of(no_bytes)

    def test_and_by_what_the_bench_printed_of_the_simulated_design(self) -> None:
        """A third reckoning, in another language: the design's bench prints what every site holds, as loaded and
        after 25 of its operations, from Vivado's models of the flip-flops."""
        import test_pl_s3b
        table: dict[str, dict[int, int]] = {}
        for label, s, byte in re.findall(r"^HELD\s+(.+?)\s+(\d+)\s+([0-9a-f]{2})$", test_pl_s3b.the_bench(), re.M):
            table.setdefault(label, {})[int(s)] = int(byte, 16)
        asked = {"byte ff": ("BYTE", 0xFF), "init": ("INIT", 0), "drive": ("DRIVE", 0)}
        asked.update({f"code {j:02d}": ("CODE", j) for j in range(11)})
        asked.update({f"code_n {j:02d}": ("CODE_N", j) for j in range(11)})
        self.assertEqual(sorted(table), sorted(["loaded", *asked]))
        for label, (operation, a) in asked.items():
            self.assertEqual(st.held(operation, a, DESIGN), [table[label][s] for s in range(222)], label)
        self.assertEqual([i for _, i in st.sites(DESIGN)], [table["loaded"][s] for s in range(222)])


class TheStatesAndTheLists(unittest.TestCase):
    def test_part_1_is_the_seven_states_of_s3_2(self) -> None:
        every = st.states(st.FIND, DESIGN)
        s32 = st32.states(S3A)
        self.assertEqual([(s["name"], s["capture"], s["level"], s["which"]) for s in every], [(s["name"], s["capture"], s["level"], s["which"]) for s in s32])
        self.assertEqual([s["word"] for s in every], [None, 0x00, 0x00, 0xFF, 0xFF, 0x00, 0x00])
        self.assertEqual([s["reads"] for s in every], [0x001F00FF, 0, 0, 0xFFFF, 0xFFFF, 0, 0])
        for s, a in zip(every, s32):                     # every site holds what s3a's eight held
            self.assertEqual(s["held"], [init(n) for n in range(222)] if not s["capture"] else [a["probes"]] * 222)

    def test_part_2_is_seventy_one_states_and_what_each_is(self) -> None:
        every = st.states(st.WHICH, DESIGN)
        self.assertEqual(len(every), 71)
        self.assertEqual((every[0]["name"], every[0]["capture"], every[0]["word"], every[0]["kind"]), ("as loaded", False, None, "as loaded"))
        words = [("BYTE", 0x00)] + [(op, j) for j in range(11) for op in ("CODE", "CODE_N")] + [("BYTE", 1 << k) for k in range(8)] \
            + [("BYTE", 0xFF), ("INIT", 0), ("DRIVE", 0), ("BYTE", 0x00)]
        self.assertEqual(len(words), 35)
        self.assertEqual([(s["operation"], s["argument"], s["word_of"]) for s in every[1:]], [(op, a, w) for w, (op, a) in enumerate(words) for _ in range(2)])
        for s in every:
            self.assertEqual(s["held"], [holds(s["operation"], s["argument"], n) for n in range(222)], s["name"])
            self.assertEqual(s["reads"], must_read(s["held"]), s["name"])
            self.assertEqual(s["capture"], s["operation"] is not None)
        self.assertEqual([s["kind"] for s in every[1::2]], ["level"] + ["code"] * 22 + ["one alone"] * 8 + ["level", "initial", "driven", "level"])
        self.assertEqual([(s["bit"], s["opposite"]) for s in every if s["kind"] == "code"][::2], [(j, o) for j in range(11) for o in (False, True)])
        self.assertEqual([s["position"] for s in every if s["kind"] == "one alone"][::2], list(range(8)))
        self.assertTrue(all(a["name"] == b["name"].replace("capture 2", "capture 1") and a["held"] == b["held"] for a, b in zip(every[1::2], every[2::2])))
        # the kinds are driven from the initial values: at every site a probe changes under it, whichever kind the site is
        driven = next(i for i, s in enumerate(every) if s["kind"] == "driven")
        self.assertEqual(every[driven - 1]["kind"], "initial")
        self.assertTrue(all(a != b for a, b in zip(every[driven - 1]["held"], every[driven]["held"])))
        self.assertEqual(st.CAPTURES_A_WORD, st33.CAPTURES_A_WORD)
        with self.assertRaisesRegex(ValueError, "no run of the kind"):
            st.states("code", DESIGN)

    def test_the_list_of_a_part_is_s3_2_s_entry_for_entry_with_the_operation_s_word_and_the_design_s_read(self) -> None:
        for kind_, n in ((st.FIND, 7), (st.WHICH, 71)):
            every = st.states(kind_, DESIGN)
            e = st.entries(every, DESIGN)
            self.assertEqual(len(every), n)
            at, want = 0, []
            for s, state in enumerate(every):
                r = state["reads"]
                if s == 0:
                    want += [(A_EXPECT, PROBES, 0x001F00FF), (A_EXPECT, COUNTS, 0), (A_READ, COUNT, 0), (A_READ, COUNT, 0), (A_WRITE, STOP, 1), (A_EXPECT, STOP, 1),
                             (A_READ, COUNT, 0), (A_READ, COUNT, 0), (A_MARK, 0, MARK_FRAMES), (A_READ, COUNT, 0), (A_EXPECT, PROBES, 0x001F00FF)]
                else:
                    want += [(A_WRITE, PROBES, state["word"]), (A_EXPECT, PROBES, r), (A_READ, COUNT, 0), (A_WRITE, CAPTURE, 1), (A_EXPECT, PROBES, r),
                             (A_READ, COUNT, 0), (A_EXPECT, COUNTS, s | s << 16), (A_MARK, 0, MARK_FRAMES), (A_EXPECT, PROBES, r), (A_READ, COUNT, 0)]
                if s == n - 1:
                    want += [(A_WRITE, STOP, 0), (A_READ, COUNT, 0), (A_READ, COUNT, 0)]
                want.append((A_MARK, 0, MARK_END))
            self.assertEqual(e, want, kind_)
            st32.held_to_the_rules(e, DESIGN)
            self.assertEqual(st9.may_write(e, DESIGN), st31.may_write(DESIGN))
        # part 1's list against S3.2's own: the same kinds on the same registers, entry for entry
        mine, theirs = st.entries(st.states(st.FIND, DESIGN), DESIGN), st32.entries(S3A)
        self.assertEqual([(k, a) for k, a, _ in mine], [(k, a) for k, a, _ in theirs])
        self.assertEqual([v for k, a, v in mine if a != PROBES], [v for k, a, v in theirs if a != PROBES])

    def test_one_operation_a_state_so_the_design_s_count_of_operations_is_the_state_s_number(self) -> None:
        e = st.entries(st.states(st.WHICH, DESIGN), DESIGN)
        writes = [v for k, a, v in e if k == A_WRITE and a == PROBES]
        self.assertEqual(len(writes), 70)
        self.assertEqual(sum(1 for k, a, _ in e if k == A_WRITE and a == CAPTURE), 70)
        self.assertTrue(all(v >> 11 == 0 for v in writes), "every word written is an operation: bits 31 to 11 zero")
        header = (ROOT / "prober" / "sm.h").read_text()
        writable = int(re.search(r"#define PL_WRITABLE9\s+\(PL_WRITABLE \| \(1u << PL_SRL_DATA\)\)\s+/\* 0x([0-9a-f]{8}) \*/", header).group(1), 16)
        self.assertEqual(writable, 0x01111010)
        self.assertEqual(st31.may_write(DESIGN) & ~writable, 0, "what a run writes is inside what the image lets any run write: no new image")
        self.assertEqual(st.MAX_STATES, int(re.search(r"#define MAX9_STATES\s+(\d+)u", header).group(1)))

    def test_states_that_are_not_held_together_make_no_list(self) -> None:
        every = st.states(st.WHICH, DESIGN)
        for name, f in (("another word", lambda s: s.__setitem__("word", s["word"] ^ 1)), ("another read", lambda s: s.__setitem__("reads", s["reads"] ^ 1 << 16)),
                        ("a site holds otherwise", lambda s: s["held"].__setitem__(5, s["held"][5] ^ 2))):
            states = copy.deepcopy(every); f(states[9])
            with self.subTest(name), self.assertRaisesRegex(ValueError, "state 9 is not held together"):
                st.entries(states, DESIGN)
        with self.assertRaisesRegex(ValueError, "the state as loaded can only be a run's first"):
            st.entries(every[1:3] + every[:1], DESIGN)

    def test_the_states_of_part_2_tell_the_probes_apart_and_states_that_do_not_are_refused(self) -> None:
        every = st.states(st.WHICH, DESIGN)
        st.told_apart(every)
        codes = [s for s in every if s["capture"] and s["kind"] == "code"]
        levels = [s for s in every if s["capture"] and s["kind"] == "level"]
        # the codes alone name each probe, and with the levels no probe is the opposite of another (section 42, point 4)
        with self.assertRaisesRegex(ValueError, "a probe holds at every capture the opposite of another"):
            st.told_apart(codes)
        st.told_apart(codes + levels)
        with self.assertRaisesRegex(ValueError, "two probes hold the same at every capture"):
            st.told_apart([s for s in every if s["capture"] and not (s["kind"] == "code" and s["bit"] == 7)])
        with self.assertRaisesRegex(ValueError, "a probe holds the same at every capture"):
            st.told_apart(levels[:1] * 3)
        with self.assertRaisesRegex(ValueError, "the states do not tell the probes apart"):
            st.told_apart(st.states(st.FIND, DESIGN))    # part 1's states tell no probe from another, and are not asked to

    def test_a_plan_of_part_2_asks_its_states_whether_they_tell_the_probes_apart(self) -> None:
        """Asked of `told_apart` above; held here that a plan asks it (the mutants of 59c249a, run on the owner's
        server: a plan that did not ask lived)."""
        doc = found([(far, 10, 0, True, 0) for far, _ in st.shares(st.FIND, DESIGN, CENSUS)[0][:3]])
        small = dict(DESIGN, reads_a_run={st.WHICH: 7, st.FIND: 77})
        st.plan(st.WHICH, 0, small, CENSUS, doc)
        real = st.states
        without_code_7 = lambda kind_, design: [s for s in real(kind_, design) if not (s.get("kind") == "code" and s.get("bit") == 7)]
        with unittest.mock.patch.object(st, "states", without_code_7):
            with self.assertRaisesRegex(ValueError, "the states do not tell the probes apart: two probes hold the same at every capture"):
                st.plan(st.WHICH, 0, small, CENSUS, doc)
            st.plan(st.FIND, 0, small, CENSUS)           # part 1's are not asked

    def test_a_plan_whose_result_would_be_beyond_its_area_is_refused(self) -> None:
        """`reads_a_run` keeps a run's result inside its area; the plan asks it again of what it is given, and a design
        that names its own reads a run (as a test's made-up device does) is held to it too."""
        doc = found([(far, 10, 0, True, 0) for far, _ in st.shares(st.FIND, DESIGN, CENSUS)[0][:7]])
        small = dict(DESIGN, reads_a_run={st.WHICH: 7, st.FIND: 77})
        for kind_, d in ((st.WHICH, doc), (st.FIND, None)):
            with self.subTest(kind_):
                words = st.plan(kind_, 0, small, CENSUS, d)["result_words"]
                with unittest.mock.patch.object(st, "RESULT_MAX_WORDS", words):
                    self.assertEqual(st.plan(kind_, 0, small, CENSUS, d)["result_words"], words, "a result that just fills its area is made")
                with unittest.mock.patch.object(st, "RESULT_MAX_WORDS", words - 1):
                    with self.assertRaisesRegex(ValueError, f"the result would have {words} words; its area holds {words - 1}"):
                        st.plan(kind_, 0, small, CENSUS, d)

    def test_how_many_reads_a_run_holds_and_how_many_runs(self) -> None:
        self.assertEqual((st.reads_a_run(st.FIND, DESIGN), st.reads_a_run(st.WHICH, DESIGN)), (77, 7))
        self.assertEqual(st.reads_a_run(st.FIND, DESIGN), st32.reads_a_run(S3A), "part 1's runs are as large as S3.2's")
        find = st.shares(st.FIND, DESIGN, CENSUS)
        self.assertEqual(find, st32.shares(CENSUS, S3A), "and read what S3.2's read, share for share")
        self.assertEqual(len(find), 19)
        p = st.plan(st.FIND, 0, DESIGN, CENSUS)
        self.assertEqual((len(p["states"]), len(p["log"]), p["reads"], p["may_write"]), (7, 68, find[0], st31.may_write(DESIGN)))
        self.assertLessEqual(p["result_words"], st9.RESULT_MAX_WORDS)
        log = st9.planned_log(st.entries(st.states(st.WHICH, DESIGN), DESIGN), DESIGN)
        self.assertEqual((len(log), st9.result_words(71, 7, len(log))), (644, 241848), "section 42, point 5")
        self.assertGreater(st9.result_words(71, 8, len(log)), st9.RESULT_MAX_WORDS)


class WhatPart1FoundAndTheReadsOfPart2(unittest.TestCase):
    """On places a test chooses in the census's columns; where the device's flip-flops lie nobody here knows."""

    def setUp(self) -> None:
        self.reads = [r for share in st.shares(st.FIND, DESIGN, CENSUS) for r in share]
        chosen = self.reads[5:140:9]                     # fifteen reads, far apart
        self.places = sorted((far + (i % n), 10 + i, i % 32, bool(i & 1), i & 1) for i, (far, n) in enumerate(chosen))
        self.chosen = chosen

    def test_the_reads_are_those_that_deliver_a_frame_with_a_place_seven_a_run(self) -> None:
        doc = found(self.places)
        self.assertEqual(st.found_by_part_1(doc, DESIGN), self.places)
        every = st.shares(st.WHICH, DESIGN, CENSUS, doc)
        self.assertEqual([r for share in every for r in share], self.chosen)
        self.assertEqual([len(share) for share in every], [7, 7, 1])
        for i, share in enumerate(every):
            p = st.plan(st.WHICH, i, DESIGN, CENSUS, doc)
            self.assertEqual((p["kind"], p["share"], p["reads"], len(p["states"]), len(p["log"])), (st.WHICH, i, share, 71, 644))
            self.assertLessEqual(p["result_words"], st9.RESULT_MAX_WORDS)
        small = dict(DESIGN, reads_a_run={st.WHICH: 2, st.FIND: 20})  # a test's made-up device has fewer reads a run
        self.assertEqual([len(s) for s in st.shares(st.WHICH, small, CENSUS, doc)], [2] * 7 + [1])
        self.assertLessEqual(max(len(share) for share in st.shares(st.FIND, small, CENSUS)), 20)
        self.assertGreater(len(st.shares(st.FIND, small, CENSUS)), 19)

    def test_the_places_lie_in_many_columns_and_one_outside_the_census_is_refused(self) -> None:
        """S2.3's and S3.3's reads were of one column, and their function refuses more. This design's are not."""
        doc = found(self.places)
        with self.assertRaisesRegex(ValueError, "do not lie in one column"):
            st9.candidate_reads(CENSUS, doc)
        self.assertEqual(st.reads_with_places(CENSUS, self.places), self.chosen)
        self.assertEqual(st.reads_with_places(CENSUS, self.places[::-1] + self.places), self.chosen, "in the census's order, each once")
        two_in_one_read = self.places + [(self.chosen[0][0] + (1 if self.places[0][0] == self.chosen[0][0] else 0), 99, 0, False, 0)]
        self.assertEqual(st.reads_with_places(CENSUS, two_in_one_read), self.chosen)
        outside = max(far + n for far, n in self.reads)
        with self.assertRaisesRegex(ValueError, "lies in no frame of block type 0 of the census"):
            st.reads_with_places(CENSUS, self.places + [(outside, 0, 0, False, 0)])
        with self.assertRaisesRegex(ValueError, "lies in no frame of block type 0 of the census"):
            st.shares(st.WHICH, DESIGN, CENSUS, found(self.places + [(outside, 0, 0, False, 0)]))

    def test_what_part_1_found_must_be_what_its_chain_writes(self) -> None:
        good = found(self.places)
        st.found_by_part_1(good, DESIGN)
        def changed(f) -> dict:
            d = copy.deepcopy(good); f(d); return d
        for name, doc, why in (
                ("no document", None, "no document of that name"), ("S3.2's document", dict(good, schema="s3_2_candidates"), "no document of that name"),
                ("of another design", dict(good, design="s3a"), "another design"),
                ("no places", dict(good, places=[]), "lists no places"), ("no frames", changed(lambda d: d.pop("frames_with_candidates")), "lists no places"),
                ("a place without its word", changed(lambda d: d["places"][0].pop("word")), "is no place"),
                ("an address that is a number", changed(lambda d: d["places"][0].__setitem__("far", 0xB84)), "is no place"),
                ("bit 32", changed(lambda d: d["places"][0].__setitem__("bit", 32)), "is no place"),
                ("a sense that is a number", changed(lambda d: d["places"][0].__setitem__("inverted", 1)), "is no place"),
                ("as loaded two", changed(lambda d: d["places"][0].__setitem__("as_loaded", 2)), "is no place"),
                ("a place twice", changed(lambda d: d["places"].append(dict(d["places"][0]))), "listed twice"),
                ("a count that is `true`", dict(found(self.places[:1]), candidates=True), "not numbers"),
                ("another count", dict(good, candidates=len(self.places) + 1), "not those of its places"),
                ("another count of a frame", changed(lambda d: d["frames_with_candidates"].__setitem__(next(iter(d["frames_with_candidates"])), 9)), "not those of its places")):
            with self.subTest(name), self.assertRaisesRegex(ValueError, f"what part 1 found is not given as its chain writes it: .*{why}"):
                st.found_by_part_1(doc, DESIGN)
            if name != "no document":
                with self.subTest(name + ", and no plan"), self.assertRaises(ValueError):
                    st.plan(st.WHICH, 0, DESIGN, CENSUS, doc)

    def test_what_is_no_run_of_the_step_has_no_plan(self) -> None:
        doc = found(self.places)
        for kind_, share, why in (("code", 0, "no run of the kind"), (st.FIND, None, "is of one share of 19"), (st.FIND, 19, "is of one share of 19"),
                                  (st.FIND, -1, "is of one share of 19"), (st.FIND, True, "is of one share of 19"), (st.WHICH, 3, "is of one share of 3"),
                                  (st.WHICH, None, "is of one share of 3")):
            with self.subTest(kind=kind_, share=share), self.assertRaisesRegex(ValueError, why):
                st.plan(kind_, share, DESIGN, CENSUS, doc)
        with self.assertRaisesRegex(ValueError, "what part 1 found is not given"):
            st.plan(st.WHICH, 0, DESIGN, CENSUS)        # part 2 has no run until part 1's places are stored
        for limit in (0, -1, True, "7"):
            with self.subTest(limit=limit), self.assertRaisesRegex(ValueError, "is no number of reads"):
                st.shares(st.FIND, dict(DESIGN, reads_a_run={st.FIND: limit}), CENSUS)
        with self.assertRaisesRegex(ValueError, "no record"):
            st.shares(st.FIND, None, CENSUS)

    def test_the_command(self) -> None:
        import subprocess
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_4_states.py")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr[-400:])
        lines = p.stdout.splitlines()
        self.assertTrue(lines[0].startswith("find: 7 states, 81 entries, 68 accesses with the prober's own, may write 0x01011000; at most 77 reads a run"), lines[0])
        self.assertTrue(lines[0].endswith("; 19 runs"), lines[0])
        self.assertIn("tell: 71 states, 785 entries, 644 accesses with the prober's own, may write 0x01011000; at most 7 reads a run, a result of 241848 words then", lines)
        self.assertEqual(sum(1 for ln in lines if ln.startswith("  state: ")), 78)
        self.assertEqual(lines[-1], "tell: the states tell the 1,776 probes apart")


if __name__ == "__main__":
    unittest.main()
