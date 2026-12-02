"""S3.4 on the host, part 2: which flip-flop each place is — docs/s3_plan.md, sections 41 to 45.

A run reads the frames in which part 1 found places 71 times: as loaded, and after two captures of each of 35 words
written to the probes. A bit that reads at every word what one probe held then — or the opposite — follows that probe.
The device is the made-up one of part 1's tests; what part 1 found there is written here from the layout a test gives
the twin, and the tests give the twin other layouts than part 1 was told of."""
from __future__ import annotations

import json
import re
import struct
import subprocess
import sys
import unittest
import unittest.mock
import zlib
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s3_4_chain  # noqa: E402
import s3_4_chain2  # noqa: E402
import s3_4_judge  # noqa: E402
import s3_4_made_up as M  # noqa: E402
import s3_4_predict  # noqa: E402
import s3_4_rule  # noqa: E402
import s3_4_states as st  # noqa: E402
import scratch_dirs  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
from s3_4_made_up import AT, CTL0, DESIGN, KNOWN, SITES, d_map, planned, run34  # noqa: E402
from test_s2_host import has  # noqa: E402
from test_s3_1_host import verdict, words_of  # noqa: E402

SCHEMA = json.loads((ROOT / "schemas" / "ff_map_v2.schema.json").read_text())
PL = 0x40000000
COUNT, STOP, PROBES, CAPTURE = 0x08, 0x0C, 0x10, 0x18
HDR = 1368
FRAMES = {0: list(range(0xB80, 0xB89)), 1: list(range(0xB89, 0xB92)), 2: list(range(0x400A00, 0x400A05))}   # what each of the three runs reads
IN = {k: [p for p in range(st.PROBES) if M.at(p)[0] in f] for k, f in FRAMES.items()}                       # the probes whose place lies there
KINDS = ["FDRE", "FDSE", "FDCE", "FDPE"]
# The 35 words, as this file reckons them: what probe p holds in each.
WORDS = ([("zero", None)] + [(name, j) for j in range(11) for name in ("code", "opposite")] + [("alone", k) for k in range(8)]
         + [("one", None), ("initial", None), ("driven", None), ("zero", None)])
DRIVEN, INITIAL = 33, 32                                 # the numbers of two of the words; a word i is captured in the states 1 + 2 i and 2 + 2 i


def initial(p: int) -> int:
    return SITES[p // 8][1] >> (p % 8) & 1


def kind(p: int) -> str:
    return AT[p // 8]["primitive"]


def holds(p: int, i: int) -> int:
    name, n = WORDS[i]
    return {"zero": 0, "one": 1, "code": p >> (n or 0) & 1, "opposite": 1 - (p >> (n or 0) & 1), "alone": int(p % 8 == n),
            "initial": initial(p), "driven": int(kind(p) in ("FDSE", "FDPE"))}[name]


def reads_of(held: list[int]) -> int:
    out = 0
    for k in range(8):
        column = [h >> k & 1 for h in held]
        out |= (1 if any(column) else 0) << k | (1 if all(column) else 0) << 8 + k | (sum(column) & 1) << 16 + k
    return out


def known_with(cells=None, **more) -> dict:
    """What a run of part 2 is given: the made-up device, and what part 1 would have found of this layout."""
    return dict(KNOWN, candidates=M.candidates(cells), **more)


def after_part_1(cells=None, **more) -> dict:
    """What a run of part 2 is given when part 1's chain was made over the made-up device, and not written here: the
    places as that chain stored them, and what CTL0 read in its runs from its own file."""
    H9.prepared()
    root = Path(scratch_dirs.mkdtemp(prefix="smchain34f_")) / "chain"
    base = json.loads(s1a_run.STAGES["s3_4f"]["expected"].read_text())
    a = s3_4_chain.drive(root, base, KNOWN, lambda share, out: run34(st.FIND, share, out=out, cells=cells), committed=lambda path: "")
    if a["state"] != "complete":
        raise AssertionError(f"part 1's chain is {a['state']}: {a.get('why')}")
    return dict(KNOWN, candidates=json.loads((root / "candidates.json").read_text()),
                ctl0_in_part_1=st.ctl0_in_part_1(json.loads((root / "chain.json").read_text())), **more)


def at_word(share: int, state: int, far: int, word: int) -> int:
    """Where in a result of part 2 the word of a frame stands, as read in a state."""
    reads = (len(FRAMES[share]) + 2) // 3
    i = FRAMES[share].index(far)
    return HDR + (2 + state * reads + i // 3) * 480 + 76 + 101 * (1 + i % 3) + word


class TheWordsAndTheClasses(unittest.TestCase):
    def setUp(self) -> None:
        self.states = st.states(st.WHICH, DESIGN)
        self.words = s3_4_judge.captured_words(self.states)
        self.table = s3_4_judge.series(self.words)

    def test_the_words_a_run_captures(self) -> None:
        self.assertEqual((len(self.states), len(self.words), len(WORDS)), (71, 35, 35))
        self.assertEqual([its for _, its in self.words], [[1 + 2 * i, 2 + 2 * i] for i in range(35)], "each word in two states that stand together")
        for i, (held, _) in enumerate(self.words):
            self.assertEqual(held, [sum(holds(8 * s + k, i) << k for k in range(8)) for s in range(st.SITES)], WORDS[i])
        one = {"capture": True, "word_of": 0, "held": [0] * st.SITES}
        for name, states, says in (("none", [], "the states are not one as loaded and then captures only"),
                                   ("the first with a capture", self.states[1:], "the states are not one as loaded and then captures only"),
                                   ("a later one without", self.states[:3] + [self.states[0]] + self.states[3:], "the states are not one as loaded and then captures only"),
                                   ("as loaded alone", self.states[:1], "no word is captured: no bit could follow a probe"),
                                   ("a word captured once", self.states[:1] + [one], "a word is captured once only: no bit could be known for restless in it"),
                                   ("a word whose captures stand apart", self.states[:4] + [self.states[1]] + self.states[4:], "the captures of a word do not stand together"),
                                   ("one word with two things held", self.states[:2] + [dict(self.states[2], held=[1] * st.SITES)], "the captures of a word do not stand together")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, says):
                    s3_4_judge.captured_words(states)

    def test_the_series_of_every_probe_and_of_its_opposite(self) -> None:
        full = (1 << 35) - 1
        want = {}
        for p in range(st.PROBES):
            direct = sum(holds(p, i) << i for i in range(35))
            want[direct] = (p, False)
            want[direct ^ full] = (p, True)
        self.assertEqual(len(want), 2 * st.PROBES, "this file's reckoning tells them all apart, either way round")
        self.assertEqual(self.table, want)
        self.assertNotIn(0, self.table); self.assertNotIn(full, self.table)
        for name, words in (("the levels alone", [self.words[0], self.words[31]]), ("the codes without their opposites and the levels", self.words[1:23:2]),
                            ("the codes and no more", self.words[1:23])):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, "the states do not tell the probes apart"):
                    s3_4_judge.series(words)
        self.assertEqual(len(s3_4_judge.series(self.words[:23])), 2 * st.PROBES, "all zero and the codes with their opposites tell them apart already")

    def word_of(self, bits: dict[int, list[int]]) -> list[int]:
        """The 71 readings of one word of a frame, from what each of its bits read in every state."""
        return [sum(r[s] << b for b, r in bits.items()) for s in range(71)]

    def follows(self, p: int, inverted: bool = False, as_loaded: int | None = None) -> list[int]:
        load = initial(p) ^ int(inverted) if as_loaded is None else as_loaded
        return [load] + [holds(p, (s - 1) // 2) ^ int(inverted) for s in range(1, 71)]

    def test_the_classes(self) -> None:
        restless = [0] * 71; restless[8] = 1                               # one of the two captures of one word
        once = [0] * 71; once[67] = once[68] = 1                           # both captures of one word, and no probe holds so
        like_5 = self.follows(5); like_5[67] ^= 1; like_5[68] ^= 1         # probe 5 at every word but the kinds driven
        bits = {0: self.follows(5), 1: self.follows(1775, inverted=True), 2: [0] * 71, 3: [0] + [1] * 70, 4: restless, 5: once, 6: like_5,
                7: self.follows(880, as_loaded=1 - initial(880)), 8: [1] * 71}
        m = s3_4_judge.sorted_word(self.word_of(bits), self.words, self.table)
        self.assertEqual(m["follows"], {0: (5, False), 1: (1775, True), 7: (880, False)}, "what a bit read as loaded does not decide whether it follows")
        self.assertEqual((m["changed"], m["restless"], m["none"]), (1 << 3, 1 << 4, 1 << 5 | 1 << 6))
        self.assertEqual(m["untouched"], 0xFFFFFFFF & ~0xFB, "bit 2, bit 8 and the bits that read zero throughout")
        every = m["untouched"] | m["changed"] | m["restless"] | m["none"] | sum(1 << b for b in m["follows"])
        self.assertEqual((every, bin(m["untouched"]).count("1") + 1 + 1 + 2 + 3), (0xFFFFFFFF, 32), "every bit is in exactly one class")
        both = list(self.follows(5)); both[8] ^= 1                         # follows, and differs once between the two captures of a word: restless
        self.assertEqual(s3_4_judge.sorted_word(self.word_of({0: both}), self.words, self.table)["restless"], 1)

    def test_what_a_bit_of_no_class_says_by_itself(self) -> None:
        like_5 = self.follows(5); like_5[67] ^= 1; like_5[68] ^= 1
        self.assertEqual(kind(5), "FDRE")
        self.assertEqual(s3_4_judge.answers(like_5, self.states, DESIGN),
                         {"inverted": False, "by_the_codes": 5, "by_one_alone": 5, "at_the_initial_values": {"read": initial(5), "the_probe_of_the_codes_held": initial(5)},
                          "after_the_kinds_were_driven": {"read": 1, "the_probe_of_the_codes_held": 0}, "kind_of_the_site_of_the_probe_of_the_codes": "FDRE"},
                         "a flip-flop that is probe 5 by every word and was driven as another kind would be")
        inv = [1 - x for x in self.follows(1001)]
        said = s3_4_judge.answers(inv, self.states, DESIGN)
        self.assertEqual((said["inverted"], said["by_the_codes"], said["by_one_alone"], said["kind_of_the_site_of_the_probe_of_the_codes"]), (True, 1001, 1001 % 8, kind(1001)))
        self.assertEqual(said["after_the_kinds_were_driven"], {"read": holds(1001, DRIVEN), "the_probe_of_the_codes_held": holds(1001, DRIVEN)})
        beyond = [0] + [(2000 >> WORDS[(s - 1) // 2][1] & 1) ^ int(WORDS[(s - 1) // 2][0] == "opposite") if WORDS[(s - 1) // 2][0] in ("code", "opposite")
                        else int(WORDS[(s - 1) // 2][0] == "one") for s in range(1, 71)]
        said = s3_4_judge.answers(beyond, self.states, DESIGN)              # the codes of a number the design has no probe of
        self.assertEqual((said["by_the_codes"], said["by_one_alone"], said["at_the_initial_values"], said.get("kind_of_the_site_of_the_probe_of_the_codes")),
                         (2000, None, {"read": 0}, None))
        nothing = {"inverted": None, "by_the_codes": None, "by_one_alone": None, "at_the_initial_values": None, "after_the_kinds_were_driven": None}
        once = [0] * 71; once[67] = once[68] = 1
        self.assertEqual(s3_4_judge.answers(once, self.states, DESIGN), nothing, "a bit that does not tell all zero from all one has no sense, and gives no answer")
        self.assertEqual(s3_4_judge.answers([0] * 71, self.states, DESIGN), nothing)
        half = self.follows(5); half[3] ^= 1; half[4] ^= 1                 # code 0 and its opposite read alike: no number
        self.assertEqual(s3_4_judge.answers(half, self.states, DESIGN)["by_the_codes"], None)
        # states without code 10 and its opposite (words 21 and 22): the ten codes there make no number, though they
        # read as probe 5's, which bit 10 does not tell from probe 1029 (the mutants of 59c249a)
        keep = [i for i in range(71) if not (i and WORDS[(i - 1) // 2] in (("code", 10), ("opposite", 10)))]
        self.assertEqual(len(keep), 67)
        fewer = s3_4_judge.answers([self.follows(5)[i] for i in keep], [self.states[i] for i in keep], DESIGN)
        self.assertEqual((fewer["inverted"], fewer["by_the_codes"], fewer["by_one_alone"]), (False, None, 5))
        # one alone, read at two positions: no position (and at all eight none either)
        two = self.follows(5)
        for s in (1 + 2 * 29, 2 + 2 * 29):                                 # the word "alone 6"
            two[s] = 1
        self.assertEqual(WORDS[29], ("alone", 6))
        said = s3_4_judge.answers(two, self.states, DESIGN)
        self.assertEqual((said["by_the_codes"], said["by_one_alone"]), (5, None))
        every = self.follows(5)
        for i in range(23, 31):
            every[1 + 2 * i] = every[2 + 2 * i] = 1
        self.assertEqual(s3_4_judge.answers(every, self.states, DESIGN)["by_one_alone"], None)


class ARun(unittest.TestCase):
    made: dict = {}

    def clean(self, share: int):
        if share not in ARun.made:
            known = known_with()
            rec, u, out, exp = run34(st.WHICH, share, known)
            ARun.made[share] = (rec, u, out, exp, words_of(out), planned(exp), known)
        return ARun.made[share]

    def judged(self, share: int = 0, words=None, known=None):
        rec, u, out, exp, w, p, k = self.clean(share)
        return s3_4_judge.judge_which(list(w) if words is None else words, k if known is None else known, list(p))

    def test_the_run_of_the_first_frames(self) -> None:
        rec, u, out, exp, w, p, known = self.clean(0)
        self.assertEqual((rec["verdict"], rec["problems"], rec["judge"], rec["plan"]["share"], rec["plan"]["kind"]), ("PASS", [], "PASS", 0, "tell"))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], len(v["records"]), len(w)), ("PASS", [], 4 + 71 * 3, HDR + (4 + 71 * 3) * 480))
        self.assertEqual((v["run"]["kind"], v["run"]["share"], len(v["run"]["states"]), v["run"]["went_through"]), ("tell", 0, 71, True))
        self.assertEqual([l for l in u.twin_lines if l.startswith("VIOLATION")], [])
        pl = v["pl"]
        self.assertEqual((pl["accesses"], pl["operations"], pl["states_gone_through"], len(pl["captures"]), pl["id"]), (644, 70, 71, 70, "0x53334231"))
        written = ([0x0000] + [op << 8 | j for j in range(11) for op in (1, 2)] + [1 << k for k in range(8)] + [0x00FF, 0x0300, 0x0400, 0x0000])
        self.assertEqual([c["word"] for c in pl["captures"]], [f"{x:#06x}" for x in written for _ in range(2)], "the 35 operations, each before each of its two captures")
        read = [reads_of([sum(holds(8 * s + k, i) << k for k in range(8)) for s in range(st.SITES)]) for i in range(35)]
        self.assertEqual(pl["probes_read"][:2], [f"{reads_of([b for _, b in SITES]):#010x}"] * 2)
        self.assertEqual(sorted(set(pl["probes_read"][2:])), sorted({f"{x:#010x}" for x in read}), "PROBES read at every word what the sites make it read")
        self.assertEqual(read[DRIVEN], 0x00FF00FF, "driven, 111 sites hold all one and 111 all zero")
        self.assertEqual(v["registers"]["CTL0"]["in_part_1"], CTL0)
        f = v["finding"]
        self.assertEqual((f["frames"], f["frames_read"], len(IN[0]), len(IN[1]), len(IN[2])), (9, [f"{x:#010x}" for x in FRAMES[0]], 832, 48, 896))
        self.assertEqual(f["bits"], {"untouched": 9 * 101 * 32 - 832, "changed": 0, "follows": 0, "follows_inverted": 832, "restless": 0, "none": 0})
        self.assertEqual({e["probe"]: (int(e["far"], 16), e["word"], e["bit"], e["site"], e["position"], e["inverted"], e["as_loaded"]) for e in f["follow"]},
                         {p: (*M.at(p), p // 8, p % 8, True, initial(p) ^ 1) for p in IN[0]}, "each place with the probe it follows, its sense, and what it read as loaded")
        self.assertEqual((f["changed"], f["restless"], f["none"], f["places_of_part_1_that_do_not_follow"]), ([], [], [], []))
        self.assertEqual(f["as_loaded_again"], {"states": [65, 66], "bits_that_differ": 0}, "written back, the initial values read in every frame as they did as loaded")
        self.assertEqual(v["criterion"], {"met": True, "places_of_part_1_in_the_frames_read": 832, "follow": 832, "places_are_those_of_part_1": True,
                                          "one_bit_a_probe": True, "initial_values_as_loaded": True})
        self.assertEqual({kind(p) for p in IN[0]}, set(KINDS), "all four kinds are among them: driven, half the places read one way and half the other")

    def test_the_other_two_runs(self) -> None:
        for share in (1, 2):
            rec, u, out, exp, w, p, known = self.clean(share)
            v = verdict(out)
            self.assertEqual((v["verdict"], v["problems"], v["finding"]["frames_read"], v["finding"]["bits"]["follows_inverted"], v["criterion"]["met"]),
                             ("PASS", [], [f"{x:#010x}" for x in FRAMES[share]], len(IN[share]), True))
            self.assertEqual(sorted(e["probe"] for e in v["finding"]["follow"]), IN[share])

    def test_it_is_judged_again_from_its_raw_words_as_it_was(self) -> None:
        rec, u, out, exp, w, p, known = self.clean(1)
        stored = json.loads((out / "run.json").read_text())
        self.assertEqual((stored["stage"], stored["plan"]["share"], stored["plan"]["kind"], stored["result_layout"]), ("s3_4w", 1, "tell", "s3_4w"))
        raw = (out / "result.bin").read_bytes()
        again = s1a_run.with_plan(stored["stage"], json.loads(s1a_run.STAGES[stored["stage"]]["expected"].read_text()), stored["plan"]["share"], known)
        now = s1a_run.STAGES[stored["stage"]]["judge"].judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(again))
        self.assertEqual(json.loads(json.dumps(now)), verdict(out))
        self.assertEqual(f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}", stored["board_crc32"])

    def test_which_probe_a_place_follows_is_what_the_device_shows(self) -> None:
        a = 880
        b = next(p for p in IN[0] if p // 8 != a // 8 and initial(p) == initial(a) and kind(p) != kind(a))
        rec, u, out, exp = run34(st.WHICH, 0, known_with(), cells=d_map(moved={a: M.at(b), b: M.at(a)}))   # the two the other way round, and part 1 none the wiser
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], v["criterion"]["met"]), ("PASS", [], True))
        by_place = {(int(e["far"], 16), e["word"], e["bit"]): e["probe"] for e in v["finding"]["follow"]}
        self.assertEqual((by_place[M.at(a)], by_place[M.at(b)]), (b, a))
        self.assertEqual(sum(1 for p in IN[0] if by_place[M.at(p)] == p), 830)

    def test_places_shown_as_they_are(self) -> None:
        direct = set(IN[0][::5])
        cells = d_map(as_it_is=direct)
        rec, u, out, exp = run34(st.WHICH, 0, known_with(cells), cells=cells)
        v = verdict(out)
        self.assertEqual((v["verdict"], v["finding"]["bits"]["follows"], v["finding"]["bits"]["follows_inverted"]), ("PASS", len(direct), 832 - len(direct)))
        self.assertEqual({e["probe"] for e in v["finding"]["follow"] if not e["inverted"]}, direct)
        self.assertTrue(all(e["as_loaded"] == initial(e["probe"]) ^ int(e["inverted"]) for e in v["finding"]["follow"]))
        rec, u, out, exp = run34(st.WHICH, 0, known_with(), cells=d_map(as_it_is={880}))   # and one of which part 1 found the other sense
        v = verdict(out)
        self.assertEqual((v["verdict"], v["criterion"]["places_are_those_of_part_1"], v["criterion"]["initial_values_as_loaded"], v["criterion"]["met"]), ("FAIL", False, True, False))
        self.assertEqual(v["problems"], ["0x00000b80 word 54 bit 2 follows probe 880 as it is here; part 1 found it inverted",
                                         f"0x00000b80 word 54 bit 2 read {initial(880)} as loaded here and {initial(880) ^ 1} in part 1"])

    def test_the_design_s_other_flip_flops_in_the_frames_read(self) -> None:
        others = ([(M.FF_STOP, 0xB82, 3, 7, 0)] + [(M.FF_COUNTER + b, 0xB82, 1, b, 0) for b in range(4)]
                  + [(M.FF_OPERATIONS + b, 0xB88, 2, 1 + b, 0) for b in range(3)] + [(M.FF_CAPTURES + b, 0xB88, 4, b, 0) for b in range(3)])
        rec, u, out, exp = run34(st.WHICH, 0, known_with(), cells=d_map(others=others))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], v["criterion"]["met"]), ("PASS", [], True), "a bit that changed, or is restless, is no problem: it follows nothing")
        w = words_of(out)
        log = [(w[80 + 2 * i], w[81 + 2 * i]) for i in range(644)]
        counts = {value for i, (addr, value) in enumerate(log) if addr == (PL | COUNT) and i + 1 < 644 and log[i + 1][0] == (PL | CAPTURE | 1)}
        self.assertEqual(len(counts), 1)
        count = counts.pop()
        ones = [b for b in range(4) if count >> b & 1]
        f = v["finding"]
        self.assertEqual(sorted((int(e["far"], 16), e["word"], e["bit"]) for e in f["changed"]), sorted([(0xB82, 3, 7)] + [(0xB82, 1, b) for b in ones]))
        self.assertEqual({(int(e["far"], 16), e["word"], e["bit"]): e["readings"] for e in f["restless"]},
                         {**{(0xB88, 2, 1 + b): "0" + "".join(str(i >> b & 1) for i in range(1, 71)) for b in range(3)},
                          **{(0xB88, 4, b): "0" + "".join(str(i >> b & 1) for i in range(1, 71)) for b in range(3)}}, "the two counts, which go 1 to 70")
        self.assertEqual((f["bits"]["changed"], f["bits"]["restless"], f["bits"]["none"], f["bits"]["follows_inverted"]), (1 + len(ones), 6, 0, 832))

    # ---- the criterion (section 41): each of its points, missed
    def test_a_place_of_part_1_that_follows_no_probe(self) -> None:
        rec, u, out, exp = run34(st.WHICH, 0, known_with(), cells=d_map(probes=[p for p in range(st.PROBES) if p != 880]))
        v = verdict(out)
        self.assertEqual((rec["verdict"], v["verdict"], v["criterion"]["met"], v["criterion"]["places_are_those_of_part_1"], v["criterion"]["follow"]), ("FAIL", "FAIL", False, False, 831))
        self.assertEqual(v["problems"], ["part 1's place 0x00000b80 word 54 bit 2 follows no probe here: it is untouched"])
        nothing = {"inverted": None, "by_the_codes": None, "by_one_alone": None, "at_the_initial_values": None, "after_the_kinds_were_driven": None}
        self.assertEqual(v["finding"]["places_of_part_1_that_do_not_follow"], [{"far": "0x00000b80", "word": 54, "bit": 2, "here": "untouched", "says": nothing}])

    def test_many_alike_are_counted_and_not_all_written_out(self) -> None:
        rec, u, out, exp = run34(st.WHICH, 0, known_with(), fault="capnone")
        v = verdict(out)
        self.assertEqual((v["verdict"], len(v["problems"]), v["criterion"]["follow"], s3_4_judge.SAID_OF_A_KIND), ("FAIL", 9, 0, 8))
        self.assertEqual(v["problems"][-1], "832 place(s) of part 1 follow no probe here: the first 8 are written out above")
        self.assertEqual(len(v["finding"]["places_of_part_1_that_do_not_follow"]), 512, "and the verdict lists as many as it lists of anything")

    def test_a_bit_that_follows_and_is_no_place_of_part_1_s(self) -> None:
        rec, u, out, exp = run34(st.WHICH, 0, known_with(), cells=d_map() + [(880, 0xB82, 9, 9, 1)])
        v = verdict(out)
        c = v["criterion"]
        self.assertEqual((v["verdict"], c["met"], c["places_are_those_of_part_1"], c["one_bit_a_probe"], c["initial_values_as_loaded"], c["follow"]), ("FAIL", False, False, False, True, 833))
        self.assertEqual(v["problems"], ["0x00000b82 word 9 bit 9 follows probe 880 here and is no place of part 1's",
                                         "probe 880 is followed by 2 bits: 0x00000b80 word 54 bit 2, 0x00000b82 word 9 bit 9"])

    def test_a_probe_with_two_places_that_part_1_found_both(self) -> None:
        cells = d_map() + [(880, 0xB82, 9, 9, 0)]
        rec, u, out, exp = run34(st.WHICH, 0, known_with(cells), cells=cells)
        v = verdict(out)
        c = v["criterion"]
        self.assertEqual((v["verdict"], c["met"], c["places_are_those_of_part_1"], c["one_bit_a_probe"], c["places_of_part_1_in_the_frames_read"]), ("FAIL", False, True, False, 833))
        self.assertEqual(v["problems"], ["probe 880 is followed by 2 bits: 0x00000b80 word 54 bit 2, 0x00000b82 word 9 bit 9"])

    def test_a_place_that_did_not_read_its_probe_s_initial_value_as_loaded(self) -> None:
        rec, u, out, exp, w, p, known = self.clean(0)
        w = list(w)
        w[at_word(0, 0, 0xB80, 54)] ^= 1 << 27                              # probe 881's place, as loaded only
        self.assertEqual(M.at(881), (0xB80, 54, 27))
        v = self.judged(words=w)
        i = initial(881)
        self.assertEqual((v["verdict"], v["criterion"]["initial_values_as_loaded"], v["criterion"]["places_are_those_of_part_1"], v["criterion"]["follow"]), ("FAIL", False, False, 832))
        self.assertEqual(v["problems"], [f"0x00000b80 word 54 bit 27 read {i} as loaded here and {i ^ 1} in part 1",
                                         f"0x00000b80 word 54 bit 27 follows probe 881 and read {i} as loaded — in its sense {i ^ 1}; the initial value of probe 881 is {i}"])
        told = json.loads(json.dumps(known))                                # and with part 1 said to have read it so too: the third point alone
        for e in told["candidates"]["places"]:
            if (e["far"], e["word"], e["bit"]) == ("0x00000b80", 54, 27):
                e["as_loaded"] ^= 1
        v = self.judged(words=w, known=told)
        self.assertEqual((v["verdict"], v["criterion"]["initial_values_as_loaded"], v["criterion"]["places_are_those_of_part_1"], v["criterion"]["one_bit_a_probe"]), ("FAIL", False, True, True))
        self.assertEqual((v["criterion"]["met"], v["finding"]["bits"]["none"]), (False, 0), "the third point alone keeps the criterion from being met")
        self.assertEqual(len(v["problems"]), 1)
        self.assertEqual(v["finding"]["as_loaded_again"]["bits_that_differ"], 2, "and written back, that place read in neither capture what it read as loaded")

    def test_a_place_that_follows_its_probe_but_for_the_kinds_driven(self) -> None:
        rec, u, out, exp, w, p, known = self.clean(0)
        w = list(w)
        for state in (1 + 2 * DRIVEN, 2 + 2 * DRIVEN):
            w[at_word(0, state, 0xB80, 54)] ^= 1 << 2                       # probe 880's place
        v = self.judged(words=w)
        self.assertEqual((v["verdict"], v["criterion"]["met"], v["finding"]["bits"]["none"], v["finding"]["bits"]["follows_inverted"]), ("FAIL", False, 1, 831))
        self.assertEqual(v["problems"], ["1 bit(s) changed between the words, follow no probe and are not restless",
                                         "part 1's place 0x00000b80 word 54 bit 2 follows no probe here: it is none"])
        says = {"inverted": True, "by_the_codes": 880, "by_one_alone": 0, "at_the_initial_values": {"read": initial(880), "the_probe_of_the_codes_held": initial(880)},
                "after_the_kinds_were_driven": {"read": 1, "the_probe_of_the_codes_held": 0}, "kind_of_the_site_of_the_probe_of_the_codes": "FDRE"}
        self.assertEqual((v["finding"]["none"][0]["says"], v["finding"]["places_of_part_1_that_do_not_follow"][0]["says"], v["finding"]["places_of_part_1_that_do_not_follow"][0]["here"]),
                         (says, says, "none"), "the verdict says how far it does follow: probe 880 by every word, and driven as a site of another kind would be")
        w = list(self.clean(0)[4])
        w[at_word(0, 1 + 2 * DRIVEN, 0xB81, 0)] ^= 1                         # elsewhere, in one capture of a word only: restless, and no failure
        v = self.judged(words=w)
        self.assertEqual((v["verdict"], v["finding"]["bits"]["restless"], v["criterion"]["met"]), ("PASS", 1, True))
        w[at_word(0, 2 + 2 * DRIVEN, 0xB81, 0)] ^= 1                         # in both: it changed between the words and follows nothing
        v = self.judged(words=w)
        self.assertEqual((v["verdict"], v["problems"], v["criterion"]["places_are_those_of_part_1"]),
                         ("FAIL", ["1 bit(s) changed between the words, follow no probe and are not restless"], True))
        self.assertEqual(v["finding"]["none"][0]["says"]["inverted"], None)
        self.assertEqual(v["criterion"], {"met": False, "places_of_part_1_in_the_frames_read": 832, "follow": 832, "places_are_those_of_part_1": True,
                                          "one_bit_a_probe": True, "initial_values_as_loaded": True}, "the bit of no class alone keeps the criterion from being met")

    def test_no_run_passes_whose_criterion_is_not_met(self) -> None:
        """As S3.3's (its review, section 36): the criterion says against a run point by point where it is asked; were
        the finding ever passed over, the run fails of that by itself (the mutants of 59c249a: S3.4 did not hold it)."""
        v = self.judged()
        self.assertEqual((v["verdict"], v["criterion"]["met"], v["problems"]), ("PASS", True, []))
        with unittest.mock.patch.object(s3_4_judge, "captured_words", lambda states: []), unittest.mock.patch.object(s3_4_judge, "series", lambda words: {}):
            v = self.judged()
        self.assertEqual((v["run"]["went_through"], v["finding"]["frames"], v["criterion"]["met"], v["criterion"]["follow"]), (True, 0, False, None))
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["the criterion is not met, and nothing above says why: the run shows nothing"]))
        # where something is said already, it is not said over
        rec, u, out, exp = run34(st.WHICH, 1, known_with(), fault="dkind")
        self.assertFalse(has(verdict(out), "the criterion is not met, and nothing above says why"))
        rec, u, out, exp = run34(st.WHICH, 0, known_with(), cells=d_map(probes=[p for p in range(st.PROBES) if p != 880]))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["criterion"]["met"]), ("FAIL", False))
        self.assertFalse(has(v, "the criterion is not met, and nothing above says why"))

    # ---- the design from its own side
    def test_a_site_that_is_not_driven_as_its_kind_is(self) -> None:
        rec, u, out, exp = run34(st.WHICH, 1, known_with(), fault="dkind")
        v = verdict(out)
        stay = [b if AT[s]["primitive"] == "FDCE" else (0xFF if AT[s]["primitive"] in ("FDSE", "FDPE") else 0) for s, (_, b) in enumerate(SITES)]
        self.assertEqual((rec["verdict"], v["verdict"], v["run"]["went_through"], v["pl"]["states_gone_through"], v["finding"]["frames"]), ("FAIL", "FAIL", False, 67, 0),
                         "the run stops where the design says so: at the first reading after the kinds were driven")
        self.assertTrue(has(v, f"PROBES read {reads_of(stay) | 1 << 31:#010x}; by the log the sites make it read 0x00ff00ff (after 66 capture(s)); "
                               "the design says a probe did not hold what an operation named"), v["problems"])
        self.assertEqual(v["criterion"]["met"], False)

    def test_a_probe_that_takes_nothing_and_a_capture_that_disturbs(self) -> None:
        for fault, states, says in (("dstuck", 5, "the design says a probe did not hold what an operation named"), ("capdisturbs", 1, "PROBES read 0x00100010; by the log the sites make it read 0x00000000")):
            with self.subTest(fault):
                rec, u, out, exp = run34(st.WHICH, 2, known_with(), fault=fault)
                v = verdict(out)
                self.assertEqual((v["verdict"], v["run"]["went_through"], v["pl"]["states_gone_through"], v["finding"]["frames"], v["criterion"]["met"]), ("FAIL", False, states, 0, False))
                self.assertTrue(has(v, says), v["problems"])

    # ---- what the run is held to besides
    def test_ctl0_is_held_to_what_it_read_in_part_1(self) -> None:
        rec, u, out, exp, w, p, known = self.clean(0)
        v = self.judged(known=dict(known, ctl0_in_part_1="0x00000d01"))
        self.assertEqual((v["verdict"], v["problems"], v["criterion"]["met"]),
                         ("FAIL", ["CTL0 reads ['0x00000501']; in the runs of part 1, in which the places read over here were found, it read 0x00000d01"], True))
        v = self.judged(known={k: x for k, x in known.items() if k != "ctl0_in_part_1"})
        self.assertEqual(v["problems"], ["what CTL0 read in the runs of part 1 was not given: the run cannot be held to it"])
        v = self.judged(known=dict(known, ctl0_in_part_1=0x501))
        self.assertEqual(v["problems"], ["what CTL0 read in the runs of part 1 was not given: the run cannot be held to it"])

    def test_what_part_1_found_must_be_its_chain_s_own_file_of_this_design(self) -> None:
        rec, u, out, exp, w, p, known = self.clean(0)
        c = known["candidates"]
        for name, cands, says in (("not given", None, "it is no document of that name"), ("of S3.2", dict(c, schema="s3_2_candidates"), "it is no document of that name"),
                                  ("of another design", dict(c, design="s3a"), "it is of another design than the run's"),
                                  ("a count that is not its places'", dict(c, candidates=1775), "its counts are not those of its places"),
                                  ("a place twice", dict(c, places=c["places"] + c["places"][:1]), "a place is listed twice"),
                                  ("a place that is none", dict(c, places=c["places"][:-1] + [dict(c["places"][-1], bit=32)]), "is no place"),
                                  ("no places", dict(c, places=[]), "it lists no places, or not the frames they lie in")):
            with self.subTest(name):
                v = self.judged(known=dict(known, candidates=cands))
                self.assertEqual((v["verdict"], v["criterion"]["met"], v["finding"]["frames"], v["run"]["kind"]), ("FAIL", False, 0, None))
                self.assertTrue(has(v, f"no plan can be made for the run: what part 1 found is not given as its chain writes it: {says}") or
                                has(v, says), v["problems"][:3])
        fewer = dict(c, places=[e for e in c["places"] if e["far"] != "0x00000b85"])   # a file that agrees with itself and is of other places: the run is no share of it
        fewer.update(candidates=len(fewer["places"]), frames_with_candidates={k: n for k, n in c["frames_with_candidates"].items() if k != "0x00000b85"})
        v = self.judged(known=dict(known, candidates=fewer))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertFalse(v["criterion"]["met"])

    def test_the_run_script_tells_a_run_what_part_1_s_chain_stored(self) -> None:
        d = Path(scratch_dirs.mkdtemp(prefix="smknown34_"))
        (d / "candidates.json").write_text(json.dumps(M.candidates()))
        (d / "chain.json").write_text(json.dumps({"step": "s3_4, part 1", "state": "complete", "closing": {"ctl0": ["0x00000d01"]}}))
        stored = dict(s1a_run.STAGES["s3_4w"], candidates=d / "candidates.json", chain_of_s3_4_part_1=d / "chain.json")
        with unittest.mock.patch.dict(s1a_run.STAGES, {"s3_4w": stored}):
            known = s1a_run.known_for("s3_4w")
            self.assertEqual((known["candidates"], known["ctl0_in_part_1"], known["name"], known["census"] == json.loads(s2_2_shares.CENSUS.read_text())),
                             (M.candidates(), "0x00000d01", "s3b", True), "the places from part 1's file, CTL0 from its chain's own, and nothing of S2.2's chain")
            self.assertNotIn("ctl0_in_s2_2", known)
            (d / "chain.json").write_text(json.dumps({"step": "s3_4, part 1", "state": "halted", "closing": {"ctl0": ["0x00000d01"]}}))
            with self.assertRaisesRegex(ValueError, "the chain of part 1 is not given as a complete chain of that part"):
                s1a_run.known_for("s3_4w")
        # the places stored and part 1's chain not (the mutants of 59c249a); named in the repository, as the set names its files
        nowhere = ROOT / "evidence" / "no_such_directory_of_a_test" / "chain.json"
        self.assertFalse(nowhere.exists())
        with unittest.mock.patch.dict(s1a_run.STAGES, {"s3_4w": dict(stored, chain_of_s3_4_part_1=nowhere)}):
            with self.assertRaisesRegex(ValueError, r"s3_4w is run over what the part before it found, and that is not stored \(evidence/no_such_directory_of_a_test/chain\.json\)"):
                s1a_run.known_for("s3_4w")
        self.assertIn("ctl0_in_s2_2", s1a_run.known_for("s3_4f"))
        self.assertNotIn("candidates", s1a_run.known_for("s3_4f"))

    def test_the_commands(self) -> None:
        nowhere = Path(scratch_dirs.mkdtemp(prefix="smnone_")) / "result.bin"
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_4_judge.py"), str(nowhere), "tell", "0"], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stderr), (2, ""))
        if not st.CANDIDATES.is_file():
            self.assertIn("s3_4w is run over what the part before it found, and that is not stored", p.stdout)
            with self.assertRaisesRegex(ValueError, "s3_4w is run over what the part before it found, and that is not stored"):
                s3_4_chain2.known_of_the_device()
            root = nowhere.parent / "chain"
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_4_chain2.py"), "--dir", str(root)], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (2, ""))
            self.assertTrue(p.stdout.startswith("REFUSED: s3_4w is run over what the part before it found, and that is not stored"), p.stdout)
            self.assertFalse(root.exists())
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s3_4w", "--share", "0", "--out", str(root), "--dry-run"], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertIn("REFUSED: s3_4w is run over what the part before it found, and that is not stored", p.stdout)


class TheChain(unittest.TestCase):
    """The chain of part 2 over the made-up device: three runs."""
    whole: dict = {}

    def setUp(self) -> None:
        H9.prepared()
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain34w_")) / "chain"
        self.base = json.loads(s1a_run.STAGES["s3_4w"]["expected"].read_text())
        self.calls: list[int] = []

    def runner(self, known: dict, per_run: dict | None = None, **kw):
        def run(share: int, out: Path) -> None:
            self.calls.append(share)
            run34(st.WHICH, share, known, out=out, **kw, **(per_run or {}).get(share, {}))
        return run

    def drive(self, known: dict | None = None, cells=None, per_run=None, **kw) -> dict:
        known = known_with(cells) if known is None else known
        return s3_4_chain2.drive(self.root, self.base, known, kw.pop("runner", None) or self.runner(known, per_run, **({"cells": cells} if cells is not None else {})), **kw)

    def complete(self):
        """A complete chain of the default layout, made once for the tests that only look at it."""
        if not TheChain.whole:
            said: list[str] = []
            known = after_part_1(ram_rule=None)                          # the two chains one after the other, as on the board
            a = self.drive(known, say=said.append)
            TheChain.whole.update(a=a, root=self.root, said=said, calls=list(self.calls), known=known)
        return TheChain.whole

    def test_three_runs_and_every_probe_s_one_place(self) -> None:
        w = self.complete()
        a, root = w["a"], w["root"]
        self.assertEqual((a["state"], a["step"], w["calls"], [r["decision"] for r in a["runs"]], a["shares"]), ("complete", "s3_4, part 2", [0, 1, 2], ["go on", "go on", "complete"], 3))
        c = a["closing"]
        self.assertEqual((c["problems"], c["probes_in_the_design"], c["places_of_part_1"], c["follow"], c["probes_with_one_place"], c["probes_without_a_place"], c["probes_with_more_than_one"]),
                         ([], 1776, 1776, 1776, 1776, 0, 0))
        self.assertEqual((c["outcome"], c["sites_whole"], c["sites_not_whole"], c["frames_read"]), ("7: every one of the 1776 probes has its one place; 1776 of them read inverted", 222, [], 23))
        by_kind = {f"{k}, {f}": 8 * sum(1 for x in AT if x["kind_of_site"] == k and x["primitive"] == f) for k in ("SLICEM", "SLICEL") for f in KINDS}
        self.assertEqual(c["inverted_by_kind"], {k: {"inverted": n, "as_it_is": 0} for k, n in by_kind.items()})
        self.assertEqual(sum(by_kind.values()), 1776)
        self.assertEqual((c["ctl0"], c["ctl0_in_part_1"], c["bit_5_after_states"], c["bit_5_still_set_after_clearing"]), ([CTL0], CTL0, {}, {}))
        self.assertEqual(c["as_loaded_again"], {f"run0{k}": {"states": [65, 66], "bits_that_differ": 0} for k in range(3)})
        self.assertEqual({p: (int(e["far"], 16), e["word"], e["bit"], e["inverted"], e["run"]) for p, e in c["table"].items()},
                         {p: (*M.at(p), True, f"run0{next(k for k in IN if p in IN[k])}") for p in range(st.PROBES)})
        chain = json.loads((root / "chain.json").read_text())
        self.assertEqual((chain["state"], chain["closing"]["outcome"], [r["follow"] for r in chain["runs"]], chain["description_files"]), ("complete", c["outcome"], [832, 48, 896], "there"))
        self.assertNotIn("table", chain["closing"])
        self.assertEqual(w["said"], ["run00: share 0, 9 addresses, 0 bit(s) follow a probe and 832 inverted, 0 changed, 0 restless, 0 of no class — go on",
                                     "run01: share 1, 9 addresses, 0 bit(s) follow a probe and 48 inverted, 0 changed, 0 restless, 0 of no class — go on",
                                     "run02: share 2, 5 addresses, 0 bit(s) follow a probe and 896 inverted, 0 changed, 0 restless, 0 of no class — complete"])
        self.assertTrue((root / "prober.bin").is_file())
        self.assertEqual(s3_4_chain2.assess(root, self.base, w["known"])["state"], "complete", "assessed again from what is stored")
        before = len(w["calls"])
        self.root = root
        self.assertEqual((self.drive(w["known"])["state"], self.calls), ("complete", []), "driven again, it runs nothing")
        self.assertEqual(before, 3)

    def test_the_description_it_writes(self) -> None:
        w = self.complete()
        doc = json.loads((w["root"] / "ff_map.json").read_text())
        jsonschema.Draft202012Validator.check_schema(SCHEMA)
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        self.assertEqual((doc["schema"], doc["schema_version"], doc["label"], doc["design"], doc["sites_described"], doc["sites_of_the_design_not_described"], doc["ctl0"]),
                         ("ff_map", 2, "closed-book in its programs", "s3b", 222, [], CTL0))
        self.assertEqual(len(doc["entries"]), 1776)
        for p, e in enumerate(doc["entries"]):
            s, k = divmod(p, 8)
            self.assertEqual((e["probe"], e["site"], e["name"], e["kind_of_site"], e["primitive"], e["cell"], e["position"], e["initial_value"]),
                             (p, s, AT[s]["name"], AT[s]["kind_of_site"], AT[s]["primitive"], AT[s]["cells"][k], DESIGN["probes"]["positions"][k], initial(p)))
            self.assertEqual((int(e["far"], 16), e["word"], e["bit"], e["inverted"], e["as_loaded"]), (*M.at(p), True, initial(p) ^ 1))
        self.assertEqual([(r["dir"], r["share"], r["frames_read"]) for r in doc["runs"]], [(f"run0{k}", k, [f"{x:#010x}" for x in FRAMES[k]]) for k in range(3)])
        for r in doc["runs"]:
            self.assertEqual(r["result_sha256"], __import__("hashlib").sha256((w["root"] / r["dir"] / "result.bin").read_bytes()).hexdigest())
        self.assertEqual((doc["part_1"]["candidates"], [(r["dir"], r["share"]) for r in doc["part_1"]["runs"]]), (1776, [("run00", 0), ("run01", 1), ("run02", 2)]))
        self.assertEqual(st.found_by_part_1(w["known"]["candidates"], KNOWN), st.found_by_part_1(M.candidates(), KNOWN), "what part 1's chain stored is what this file writes of the layout")
        self.assertNotIn("Vivado's report", json.dumps(doc))
        for name, bad in (("no entries", {k: v for k, v in doc.items() if k != "entries"}), ("version 1", dict(doc, schema_version=1)),
                          ("an entry without its sense", dict(doc, entries=[{k: v for k, v in doc["entries"][0].items() if k != "inverted"}] + doc["entries"][1:])),
                          ("a sense that is a number", dict(doc, entries=[dict(doc["entries"][0], inverted=1)] + doc["entries"][1:])),
                          ("a bit beyond the word", dict(doc, entries=[dict(doc["entries"][0], bit=32)] + doc["entries"][1:])),
                          ("a kind the design has none of", dict(doc, entries=[dict(doc["entries"][0], primitive="LDCE")] + doc["entries"][1:]))):
            with self.subTest(name):
                self.assertRaises(jsonschema.ValidationError, jsonschema.Draft202012Validator(SCHEMA).validate, bad)
        rule = json.loads((w["root"] / "rule.json").read_text())
        self.assertEqual((rule["schema"], rule["design"], rule["sites_measured"], rule["sites_of_the_design_not_measured"], len(rule["sites"])), ("s3_4_rule", "s3b", 222, 0, 222))
        self.assertEqual(rule["obeyed_by_every_site_measured"], {"the_slice": True, "the_sense": True, "the_half": True, "the_column": False, "the_word": True},
                         "the made-up device has every column of sites of the upper rows in one column of its census, a frame each: no one frame of its column")
        self.assertEqual((rule["one_rule"], "beside_the_lut_ram" in rule), (False, False))

    def test_a_probe_without_a_place(self) -> None:
        cells = d_map(probes=[p for p in range(st.PROBES) if p != 43])       # part 1 found 1,775, and the device shows as many
        known = after_part_1(cells)
        self.assertEqual(known["candidates"]["outcome"][:16], "2: 1775 candidat")
        a = self.drive(known, cells=cells)
        c = a["closing"]
        self.assertEqual((a["state"], self.calls, c["problems"]), ("complete", [0, 1, 2], []), "the chain is complete, and says what it found")
        self.assertEqual(c["outcome"], "8: 1 probe(s) have no place and 0 have more than one; 221 of the 222 sites are whole and are described, the others have no entry")
        self.assertEqual((c["probes_without_a_place_listed"], c["sites_whole"], c["sites_not_whole"], c["places_of_part_1"]), ([43], 221, [AT[5]["name"]], 1775))
        doc = json.loads((self.root / "ff_map.json").read_text())
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        self.assertEqual((doc["sites_described"], doc["sites_of_the_design_not_described"], len(doc["entries"]), {e["site"] for e in doc["entries"]} == set(range(222)) - {5}),
                         (221, [AT[5]["name"]], 1768, True), "of a site that is not whole nothing is written: not its seven either")
        rule = json.loads((self.root / "rule.json").read_text())
        self.assertEqual((rule["sites_measured"], rule["sites_of_the_design_not_measured"]), (221, 1))

    def test_a_probe_with_a_place_in_each_of_two_runs(self) -> None:
        cells = d_map() + [(880, 0x400A02, 99, 31, 1)]                       # no run sees both: each passes, and the closing counts
        a = self.drive(cells=cells)
        c = a["closing"]
        self.assertEqual((a["state"], c["problems"], [r["criterion"]["met"] for r in a["runs"]]), ("complete", [], [True, True, True]))
        self.assertEqual(c["outcome"], "8: 0 probe(s) have no place and 1 have more than one; 221 of the 222 sites are whole and are described, the others have no entry")
        self.assertEqual((c["probes_with_more_than_one_listed"], c["sites_not_whole"], c["follow"], c["probes_with_one_place"]), ([880], ["SLICE_X10Y77"], 1777, 1775))
        doc = json.loads((self.root / "ff_map.json").read_text())
        self.assertEqual((doc["sites_described"], len(doc["entries"]), 110 in {e["site"] for e in doc["entries"]}), (221, 1768, False))

    def test_a_kind_that_reads_in_the_other_sense_and_a_kind_that_lies_at_other_bits(self) -> None:
        fdse = {p for p in range(st.PROBES) if kind(p) == "FDSE"}
        fdpe = {p: (M.at(p)[0], M.at(p)[1], M.at(p)[2] + 1) for p in range(st.PROBES) if kind(p) == "FDPE"}
        cells = d_map(as_it_is=fdse, moved=fdpe)                              # the table of each kind is written as it came (section 41, outcome 9)
        known = after_part_1(cells, ram_rule=None)
        self.assertEqual(known["candidates"]["outcome"][:len("1: 1776 candidates, as many as the design has probes (1328 inverted)")],
                         "1: 1776 candidates, as many as the design has probes (1328 inverted)")
        a = self.drive(known, cells=cells)
        c = a["closing"]
        self.assertEqual((a["state"], c["outcome"]), ("complete", "7: every one of the 1776 probes has its one place; 1328 of them read inverted"))
        self.assertEqual((len(fdse), len(fdpe)), (448, 440))
        self.assertEqual({k: v for k, v in c["inverted_by_kind"].items() if "FDSE" in k}, {"SLICEM, FDSE": {"inverted": 0, "as_it_is": 224}, "SLICEL, FDSE": {"inverted": 0, "as_it_is": 224}})
        doc = json.loads((self.root / "ff_map.json").read_text())
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        self.assertEqual({e["probe"] for e in doc["entries"] if not e["inverted"]}, fdse)
        self.assertTrue(all((int(e["far"], 16), e["word"], e["bit"]) == fdpe.get(e["probe"], M.at(e["probe"])) for e in doc["entries"]))
        self.assertTrue(all(e["as_loaded"] == initial(e["probe"]) ^ int(e["inverted"]) for e in doc["entries"]))
        rule = json.loads((self.root / "rule.json").read_text())
        self.assertEqual((rule["obeyed_by_every_site_measured"]["the_sense"], rule["the_sense"]["the_same_for_every_kind"]), (True, False),
                         "one sense for a kind of site and of flip-flop, and not the same for every kind")
        self.assertEqual(rule["the_sense"]["inverted"], {f"{k}, {f}": f != "FDSE" for k in ("SLICEL", "SLICEM") for f in KINDS})
        self.assertEqual((rule["obeyed_by_every_site_measured"]["the_slice"], rule["the_slice"]["layouts"]), (False, {"SLICEL": 2, "SLICEM": 2}))
        self.assertEqual(rule["the_slice"]["layouts_by_kind_of_flip_flop"], {f"{k}, {f}": 1 for k in ("SLICEL", "SLICEM") for f in sorted(KINDS)},
                         "each kind of flip-flop by itself has one layout: it is the kinds that differ")
        self.assertFalse(rule["one_rule"])

    def test_a_run_that_does_not_pass_halts_the_chain_and_nothing_is_written(self) -> None:
        a = self.drive(per_run={1: {"fault": "dkind"}})
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", [0, 1], ["go on", "halt"]))
        self.assertTrue(any("run01" in w and "the design says a probe did not hold what an operation named" in w for w in a["why"]), a["why"][:3])
        self.assertEqual((self.drive()["state"], self.calls), ("halted", [0, 1]), "driven again, it runs nothing")
        self.assertEqual([n for n in s3_4_chain2.WRITTEN if (self.root / n).exists()], [])
        self.assertEqual(s3_4_chain2.WRITTEN, ("ff_map.json", "rule.json"))

    def test_a_place_part_1_found_and_no_probe_is_seen_at_halts_at_its_run(self) -> None:
        known = known_with()                                                # part 1 found 1,776; the device now shows one fewer
        a = self.drive(known, runner=self.runner(known, cells=d_map(probes=[p for p in range(st.PROBES) if p != IN[1][0]])))
        self.assertEqual((a["state"], self.calls), ("halted", [0, 1]))
        far, word, bit = M.at(IN[1][0])
        self.assertIn(f"run01: the judge says FAIL: [\"part 1's place {far:#010x} word {word} bit {bit} follows no probe here: it is untouched\"]", a["why"])

    def test_a_later_run_whose_ctl0_is_not_the_first_s_halts_the_chain_at_it(self) -> None:
        """Every run's judge holds its CTL0 to part 1's, so through real runs this is asked twice; the chain asks it of
        what it is given all the same, and halts at that run, not at the closing (the mutants of 59c249a)."""
        w = self.complete()
        real = s3_4_chain2.read_run

        def another(d, kind_, k, exp, known, held):
            r = real(d, kind_, k, exp, known, held)
            return dict(r, ctl0="0x00000d01") if k == 1 else r
        with unittest.mock.patch.object(s3_4_chain2, "read_run", another):
            a = s3_4_chain2.assess(w["root"], self.base, w["known"])
        self.assertEqual((a["state"], [r["decision"] for r in a["runs"]], "closing" in a), ("halted", ["go on", "halt"], False))
        self.assertEqual(a["why"], [f"run01: CTL0 read 0x00000d01 in this run and {CTL0} in the first run",
                                    "run01: the run directories after it were not looked at: ['run02']"])

    def test_ctl0_that_is_another_in_a_later_run(self) -> None:
        a = self.drive(per_run={1: {"env": {"SM_CREG": "ctl0:00000d01"}}})
        self.assertEqual((a["state"], self.calls), ("halted", [0, 1]))
        self.assertTrue(any("CTL0 reads ['0x00000d01']; in the runs of part 1, in which the places read over here were found, it read 0x00000501" in w for w in a["why"]), a["why"])

    def test_what_is_stored_must_be_the_chain_s_own_runs(self) -> None:
        known = known_with()
        self.assertEqual(self.drive(known)["state"], "complete")
        self.assertTrue((self.root / "ff_map.json").is_file() and (self.root / "rule.json").is_file())
        (self.root / "run01" / "verdict.json").write_text("{}\n")
        a = s3_4_chain2.assess(self.root, self.base, known)
        self.assertEqual((a["state"], a["description_files"]), ("halted", "there"))
        self.assertTrue(any("the verdict stored beside the result is not what the judge says of the stored result" in w for w in a["why"]))
        said: list[str] = []
        a = self.drive(known, say=said.append)
        self.assertEqual(a["state"], "halted")
        self.assertIn("ff_map.json and rule.json taken away: the chain is not complete as it is stored now", said)
        self.assertEqual([n for n in s3_4_chain2.WRITTEN if (self.root / n).exists()], [])
        self.assertEqual(json.loads((self.root / "chain.json").read_text())["state"], "halted")

    def test_a_record_of_part_1_s_set_is_no_run_of_this_chain(self) -> None:
        known = known_with()
        self.drive(known, max_new=1)
        r = self.root / "run00" / "run.json"
        rec = json.loads(r.read_text())
        for name, changed, says in (("the set of part 1", dict(rec, stage="s3_4f"), "run00: the run record is of stage s3_4f, not s3_4w"),
                                    ("the kind of part 1", dict(rec, plan=dict(rec["plan"], kind="find")), "run00: the run is find, share 0; the chain plans tell, share 0 for it"),
                                    ("another share", dict(rec, plan=dict(rec["plan"], share=1)), "run00: the run is tell, share 1; the chain plans tell, share 0 for it"),
                                    ("a share that is `false`", dict(rec, plan=dict(rec["plan"], share=False)),
                                     "run00: the run is tell, share False; the chain plans tell, share 0 for it")):
            with self.subTest(name):
                r.write_text(json.dumps(changed, indent=1) + "\n")
                a = s3_4_chain2.assess(self.root, self.base, known)
                self.assertEqual(a["state"], "halted")
                self.assertIn(says, a["why"][0])
        r.write_text(json.dumps(rec, indent=1) + "\n")
        a = s3_4_chain2.assess(self.root, self.base, known)
        self.assertEqual((a["state"], a["next_share"]), ("go on", 1))

    def test_what_all_runs_together_must_say(self) -> None:
        w = self.complete()
        runs, known = w["a"]["runs"], w["known"]
        self.assertEqual(s3_4_chain2.close(runs, known)["problems"], [])
        self.assertEqual(s3_4_chain2.close(runs[:2], known)["problems"], ["4 frame(s) with a place of part 1 were read in no run: ['0x00400a00', '0x00400a01', '0x00400a02', '0x00400a03']"])
        twice = s3_4_chain2.close(runs + [dict(runs[1], dir="run03")], known)["problems"]
        self.assertIn("0x00000b89 was read in run01 and in run03: the shares are not apart", twice)
        self.assertIn("a place follows in two runs: the shares are not apart", twice)
        fewer = [dict(r, follow=r["follow"][1:]) if k == 1 else r for k, r in enumerate(runs)]
        self.assertEqual(s3_4_chain2.close(fewer, known)["problems"], ["run01: the run counts 48 bits that follow and writes out 47"])
        fewer = [dict(r, bits=dict(r["bits"], follows_inverted=47)) for r in fewer[1:2]]
        self.assertEqual(s3_4_chain2.close([runs[0], fewer[0], runs[2]], known)["problems"], ["the bits that follow in the runs are not the places part 1 found"])
        a = s3_4_chain2.assess(w["root"], self.base, dict(known, candidates=None))
        self.assertEqual(a["state"], "halted")
        self.assertIn("the shares cannot be made from what is known", a["why"][0])

    def test_the_prediction_is_held_against_the_table_and_decides_nothing(self) -> None:
        w = self.complete()
        runs, known = w["a"]["runs"], w["known"]
        self.assertNotIn("prediction", w["a"]["closing"])
        c = s3_4_chain2.close(runs, dict(known, prediction=M.prediction()))
        said = c["prediction"]
        self.assertEqual((c["problems"], said["says"]), ([], "hit: every SLICEM probe is at the place said, those of FDRE in the sense said, and every SLICEL probe is in the column said"))
        fdre = sum(8 for x in AT if x["kind_of_site"] == "SLICEM" and x["primitive"] == "FDRE")
        self.assertEqual(said["slicem"], {"probes": 888, "found": 888, "at_the_place_said": 888, "sense_said_for": fdre, "in_the_sense_said": fdre})
        self.assertEqual((said["slicel"], said["not_where_it_said"]), ({"probes": 888, "found": 888, "in_the_column_said": 888}, 0))
        self.assertEqual({k: (v["slicem_probes"], v["at_the_place_said"], v["inverted"], v["as_it_is"]) for k, v in said["by_kind"].items()},
                         {f: (8 * sum(1 for x in AT if x["kind_of_site"] == "SLICEM" and x["primitive"] == f),) * 2 + (8 * sum(1 for x in AT if x["primitive"] == f), 0) for f in KINDS})
        slicel = next(8 * x["site"] for x in AT if x["kind_of_site"] == "SLICEL" and M.at(8 * x["site"])[0] >= 0x400000)
        wrong = M.prediction(moved={0: (0x400A00, 0, 31), 9: (0xA00, 1, 1)})
        for s in wrong["sites"]:
            if s["site"] == slicel // 8:
                s.update(half="top", census_column=20)
            if s["site"] == 0:
                s["probes"][1]["inverted"] = False
        c = s3_4_chain2.close(runs, dict(known, prediction=wrong))
        said = c["prediction"]
        self.assertEqual((c["problems"], c["outcome"][:2]), ([], "7:"), "a miss is a finding and fails nothing")
        self.assertEqual(said["says"], f"miss: 886 of 888 SLICEM probes are at the place said, {fdre - 1} of {fdre} in the sense said, and 880 of 888 SLICEL probes are in the column said")
        self.assertEqual((said["not_where_it_said"], [e["probe"] for e in said["not_where_it_said_listed"]][:2], len(said["not_where_it_said_listed"])), (10, [0, 9], 10))
        for name, not_one in (("a site without its column", {"sites": [{"site": 0}]}), ("what is no site", {"sites": [None]}), ("no list of sites", {"sites": None}),
                              ("no document", [])):
            with self.subTest(name):
                c = s3_4_chain2.close(runs, dict(known, prediction=not_one))
                self.assertEqual(len(c["problems"]), 1)
                self.assertTrue(c["problems"][0].startswith("the prediction of part 0 cannot be held against the table: ValueError: the prediction is not made as part 0 "
                                                            "writes it"), c["problems"])
                self.assertNotIn("prediction", c)

    def test_what_each_run_s_judge_holds_is_held_once_more_of_all_runs(self) -> None:
        """The review of 59c249a, point 5. Through `assess` a run that fails any of these has halted the chain before
        the closing; the closing asks them again, as part 1's does, and does not write a description that is none."""
        w = self.complete()
        runs, known = w["a"]["runs"], w["known"]
        one = lambda k, **to: [dict(r, **to) if j == k else r for j, r in enumerate(runs)]   # noqa: E731
        without = dict(known, candidates={k: v for k, v in known["candidates"].items() if k != "runs"})
        e = runs[2]["follow"][5]
        for name, rs, kn, says in (
                ("part 1's file without its runs", runs, without, "what part 1 found does not name the runs it is of"),
                ("part 1's runs that are none", runs, dict(known, candidates=dict(known["candidates"], runs=[{"dir": "run00", "share": True, "result_sha256": "0"}])),
                 "what part 1 found does not name the runs it is of"),
                ("a run with another CTL0", one(1, ctl0="0x00000401"), known, "CTL0 is not one value over the runs: ['0x00000401', '0x00000501']"),
                ("a run with no CTL0", one(1, ctl0=None), known, "CTL0 is not one value over the runs: ['0x00000501']"),
                ("the CTL0 of part 1 another", runs, dict(known, ctl0_in_part_1="0x00000401"), "CTL0 read 0x00000501 in these runs and 0x00000401 in part 1's"),
                ("a bit of no class", one(0, bits=dict(runs[0]["bits"], none=2)), known, "run00: 2 bit(s) of no class"),
                ("fewer written out than counted", one(2, follow=runs[2]["follow"][:-1]), known, "run02: the run counts 896 bits that follow and writes out 895"),
                ("a place in the other sense", one(2, follow=[dict(x, inverted=not x["inverted"]) if x is e else x for x in runs[2]["follow"]]), known,
                 f"1 place(s) follow in another sense, or read otherwise as loaded, than part 1 found: the first at {e['far']} word {e['word']} bit {e['bit']}"),
                ("a place that read otherwise as loaded", one(2, follow=[dict(x, as_loaded=1 - x["as_loaded"]) if x is e else x for x in runs[2]["follow"]]), known,
                 f"1 place(s) follow in another sense, or read otherwise as loaded, than part 1 found: the first at {e['far']} word {e['word']} bit {e['bit']}")):
            with self.subTest(name):
                self.assertIn(says, s3_4_chain2.close(rs, kn)["problems"])
        a = s3_4_chain2.assess(w["root"], self.base, without)                 # and through the chain: halted, and no description
        self.assertEqual((a["state"], a["why"]), ("halted", ["what part 1 found does not name the runs it is of"]))
        with self.assertRaisesRegex(ValueError, "no description is written of a chain that is not complete"):
            s3_4_chain2.written(a, without)

    def test_a_chain_of_more_runs_than_there_are_names_for_is_halted_before_a_run(self) -> None:
        known = known_with()                                                # three shares on the made-up device; the names cut to two
        with unittest.mock.patch.object(s3_4_chain2, "RUNS_NAMED", 2):
            a = self.drive(known)
        self.assertEqual((a["state"], a["why"], a["runs"], self.calls), ("halted", ["3 shares: more runs than there are names of run directories (run00 to run1)"], [], []))
        self.assertEqual((s3_4_chain2.RUNS_NAMED, bool(s3_4_chain2.RUN_DIR.match("run99")), s3_4_chain2.RUN_DIR.match("run100")), (100, True, None))

    def test_a_complete_chain_with_no_whole_site_leaves_no_description_of_an_earlier_look(self) -> None:
        """The review of 59c249a, point 2. Seven of every site's eight: the chain is complete, its outcome is 8, and it
        writes nothing — and what an earlier look wrote beside these runs was left lying, and said to be there."""
        cells = d_map(probes=[p for p in range(st.PROBES) if p % 8])
        known = known_with(cells)
        a = self.drive(known, cells=cells)
        c = a["closing"]
        self.assertEqual((a["state"], c["problems"], c["sites_whole"], c["probes_without_a_place"]), ("complete", [], 0, 222))
        self.assertEqual(c["outcome"], "8: 222 probe(s) have no place and 0 have more than one; 0 of the 222 sites are whole and are described, the others have no entry")
        self.assertEqual(([n for n in s3_4_chain2.WRITTEN if (self.root / n).exists()], "description_files" in a), ([], False))
        for name in s3_4_chain2.WRITTEN:                                    # what an earlier look at these run directories wrote
            (self.root / name).write_text("{}\n")
        self.assertEqual(s3_4_chain2.assess(self.root, self.base, known).get("description_files"), "there")
        said: list[str] = []
        a = self.drive(known, cells=cells, say=said.append)
        self.assertEqual(a["state"], "complete")
        self.assertEqual([n for n in s3_4_chain2.WRITTEN if (self.root / n).exists()], [])
        self.assertEqual([s for s in said if "taken away" in s], ["ff_map.json and rule.json taken away: the chain is complete and no site is whole in it"])
        chain = json.loads((self.root / "chain.json").read_text())
        self.assertEqual((chain["state"], "description_files" in chain, "description_files" in a), ("complete", False, False))
        again: list[str] = []
        self.assertEqual(self.drive(known, cells=cells, say=again.append)["state"], "complete")
        self.assertEqual([s for s in again if "taken away" in s], [], "nothing lies there now, and nothing is said to be taken away")

    def test_no_description_of_a_chain_that_is_not_complete_or_has_no_whole_site(self) -> None:
        w = self.complete()
        with self.assertRaisesRegex(ValueError, "no description is written of a chain that is not complete"):
            s3_4_chain2.the_map(dict(w["a"], state="halted"), w["known"])
        with self.assertRaisesRegex(ValueError, "no description is written of a chain that is not complete"):
            s3_4_chain2.written(dict(w["a"], state="go on"), w["known"])
        seven = dict(w["a"], closing=dict(w["a"]["closing"], table={p: e for p, e in w["a"]["closing"]["table"].items() if p % 8}))
        self.assertEqual((s3_4_chain2.the_map(seven, w["known"]), s3_4_chain2.written(seven, w["known"])), (None, {}), "seven of every site's eight: no site is whole")
        b = s3_4_chain2.brief(w["a"])
        self.assertEqual(([r["follow"] for r in b["runs"]], "table" in b["closing"], len(w["a"]["runs"][0]["follow"])), ([832, 48, 896], False, 832))


class TheRule(unittest.TestCase):
    """The rule, of tables made here on the device's own census: the stored prediction's places for the SLICEM sites,
    and for the SLICEL sites places this test makes up beside them. Nothing here is a finding."""

    def setUp(self) -> None:
        self.design = json.loads(st.DESIGN.read_text())
        self.census = json.loads(s2_2_shares.CENSUS.read_text())
        self.prediction = json.loads(s3_4_chain2.PREDICTION.read_text())
        cols = s3_4_predict.columns(self.census)
        self.table: dict[int, dict] = {}
        for s in self.prediction["sites"]:
            if "probes" in s:
                for q in s["probes"]:
                    self.table[q["probe"]] = {"far": q["far"], "word": q["word"], "bit": q["bit"], "inverted": True}
            else:                                                           # the twelfth frame of the same column, the same words, other bits, and a sense by kind
                its, beside = cols[(s["half"], s["census_column"])], self.prediction["sites"][s["site"] - 111]
                for k, q in enumerate(beside["probes"]):
                    self.table[8 * s["site"] + k] = {"far": f"{its[12]:#010x}", "word": q["word"], "bit": 31 - q["bit"], "inverted": s["primitive"] in ("FDSE", "FDPE")}

    def rule(self, table=None, ram_rule=None) -> dict:
        return s3_4_rule.rule(self.table if table is None else table, self.design, self.census, ram_rule)

    def test_one_rule(self) -> None:
        r = self.rule(ram_rule=json.loads(s3_4_chain2.RAM_RULE.read_text()))
        self.assertEqual((r["schema"], r["one_rule"], r["sites_measured"], r["sites_of_the_design_not_measured"]), ("s3_4_rule", True, 222, 0))
        self.assertEqual(r["obeyed_by_every_site_measured"], {"the_slice": True, "the_sense": True, "the_half": True, "the_column": True, "the_word": True})
        self.assertEqual({k: (v["sites"], sum(v["by_kind_of_flip_flop"].values())) for k, v in r["measured"].items()}, {"SLICEM": (111, 111), "SLICEL": (111, 111)})
        self.assertEqual([(p["position"], p["frame_above_the_lowest"], p["word_of_the_site_s"], p["bit"]) for p in r["the_slice"]["positions"]["SLICEM"]],
                         [("AFF", 0, 0, 3), ("BFF", 0, 0, 28), ("CFF", 0, 1, 1), ("DFF", 0, 1, 26), ("A5FF", 0, 0, 6), ("B5FF", 0, 0, 22), ("C5FF", 0, 1, 9), ("D5FF", 0, 1, 19)])
        self.assertEqual(r["the_slice"]["along_the_frame"]["SLICEM"], ["AFF", "A5FF", "B5FF", "BFF", "CFF", "C5FF", "D5FF", "DFF"])
        self.assertEqual((r["the_slice"]["the_same_for_every_kind_of_site"], r["the_sense"]["the_same_for_every_kind"]), (False, False))
        self.assertEqual(r["the_sense"]["inverted"], {**{f"SLICEM, {f}": True for f in KINDS}, **{f"SLICEL, {f}": f in ("FDSE", "FDPE") for f in KINDS}})
        self.assertEqual(r["the_half"]["rows"], {"0 to 49": ["bottom"], "50 to 99": ["top"]})
        self.assertEqual((r["the_column"]["frame_of_its_column"], r["the_column"]["frames_of_the_column"]), ({"SLICEL": 12, "SLICEM": 31}, {"SLICEL": 36, "SLICEM": 36}))
        self.assertEqual(r["the_column"]["a_column_of_sites_and_the_next_number"], {"pairs_measured": 11, "in_one_column_of_the_census": 11})
        self.assertEqual({int(x): c for x, c in r["the_column"]["measured"].items() if int(x) % 2 == 0}, {int(x): c for x, c in self.prediction["forms"]["the_column"].items()})
        self.assertEqual((r["the_word"]["the_one_word_more_after_row"], r["the_word"]["rows_measured"], r["the_word"]["the_same_for_every_kind_of_site"]),
                         ({"SLICEL": [24], "SLICEM": [24]}, {"SLICEL": 50, "SLICEM": 50}, True))
        self.assertIn("has the words 2 r and 2 r + 1 up to row 24, and 2 r + 1 and 2 r + 2 above it", r["the_word"]["says"]["SLICEM"])
        b = r["beside_the_lut_ram"]
        self.assertEqual((b["sites_measured_by_both"], b["the_same_words_as_the_lut_ram"], b["frames_from_the_lowest_of_the_lut_ram"]), (110, 110, [-1]))
        self.assertEqual(b["says"], "at every site both measured the flip-flops lie in the words of the site's LUT RAM, 1 frame(s) before the lowest of its four")
        self.assertEqual((b["sites_in_more_than_one_frame"], r["the_half"]["halves_with_a_site_measured"], r["the_half"]["says"]),
                         (0, 2, "the rows 0 to 49 lie in one half of the device, as the census names the halves, and the rows 50 to 99 in the other"))
        self.assertNotIn("beside_the_lut_ram", self.rule())
        self.assertEqual(self.rule(ram_rule={})["beside_the_lut_ram"]["says"], "no site was measured by both")

    def changed(self, probe: int, **to) -> dict:
        return {p: (dict(e, **to) if p == probe else e) for p, e in self.table.items()}

    def test_each_part_broken_by_one_site(self) -> None:
        e = self.table[16]                                                  # a probe of site 2: SLICE_X16Y2
        other_column = self.table[8 * next(s["site"] for s in self.prediction["sites"] if s["name"] == "SLICE_X20Y81")]["far"]
        for name, table, broken, says in (
                ("a bit that is another", self.changed(16, bit=e["bit"] ^ 1), "the_slice", "the sites measured of one kind of site do not all have their eight positions at the same bits"),
                ("a sense that is another", self.changed(16, inverted=False), "the_sense", "the places of one kind of site and one kind of flip-flop do not all read in one sense"),
                ("a probe in the next frame", self.changed(16, far=f"{int(e['far'], 16) + 1:#010x}"), "the_column",
                 "the sites measured do not each lie in one frame, the same one of one column of the census for a column of sites")):
            with self.subTest(name):
                r = self.rule(table)
                self.assertEqual((r[broken]["says"], r["obeyed_by_every_site_measured"][broken], r["one_rule"]), (says, False, False))
        whole_site = lambda **to: {p: (dict(x, **{k: (f(x) if callable(f) else f) for k, f in to.items()}) if p // 8 == 2 else x) for p, x in self.table.items()}   # noqa: E731
        for name, table, broken in (("a site in the other half", whole_site(far=lambda x: f"{int(x['far'], 16) ^ 0x400000:#010x}"), ["the_half"]),
                                    ("a site in another frame of its column", whole_site(far=lambda x: f"{int(x['far'], 16) - 1:#010x}"), ["the_column"]),
                                    ("a site in another column", whole_site(far=other_column), ["the_half", "the_column"]),
                                    ("a site two words on", whole_site(word=lambda x: x["word"] + 2), ["the_word"])):
            with self.subTest(name):
                r = self.rule(table)
                self.assertEqual([k for k, ok in r["obeyed_by_every_site_measured"].items() if not ok], broken)
                self.assertFalse(r["one_rule"])
        r = self.rule(whole_site(word=lambda x: x["word"] + 2))
        self.assertEqual((r["the_word"]["says"], r["the_word"]["rows"]["SLICEM"]["2"]), ("the rows measured do not have their words by one such rule", [[4, 5], [6, 7]]))

    def test_sites_of_one_half_alone_say_nothing_of_the_other(self) -> None:
        """The review of 59c249a, point 9: with whole sites in rows 0 to 49 only, the rule said where rows 50 to 99 lie."""
        low = {p: e for p, e in self.table.items() if int(re.fullmatch(r"SLICE_X\d+Y(\d+)", self.design["probes"]["at"][p // 8]["name"]).group(1)) < 50}
        high = {p: e for p, e in self.table.items() if p not in low}
        for name, table, rows, half in (("the lower rows", low, "0 to 49", "bottom"), ("the upper rows", high, "50 to 99", "top")):
            with self.subTest(name):
                r = self.rule(table)
                self.assertEqual(r["the_half"], {"says": f"the rows {rows} lie in one half of the device, as the census names the halves; no site of the other rows is whole, "
                                                         "and of them nothing is said", "halves_with_a_site_measured": 1, "rows": {rows: [half]}})
                self.assertTrue(r["obeyed_by_every_site_measured"]["the_half"], "obeyed by every site measured: none of the other rows was")
        self.assertEqual((len(low) + len(high), bool(low), bool(high)), (st.PROBES, True, True))

    def test_beside_the_lut_ram_is_said_of_every_site_or_not_at_all(self) -> None:
        """The review of 59c249a, point 3. A site in two frames was left out of the reckoning and "every site" said all
        the same; and flip-flops in the lowest frame of the LUT RAM's four, or after it, were said not to lie alike."""
        ram = {"sites": [{"name": "A", "frames": ["0x00000010", "0x00000011", "0x00000012", "0x00000013"], "words": [4, 5]},
                         {"name": "B", "frames": ["0x00000020", "0x00000021", "0x00000022", "0x00000023"], "words": [6, 7]}]}
        per = lambda a, b, words=([4, 5], [6, 7]): [{"name": "A", "frames": a, "words": words[0]}, {"name": "B", "frames": b, "words": words[1]}]   # noqa: E731
        every = "at every site both measured the flip-flops lie in the words of the site's LUT RAM, "
        not_alike = "the flip-flops do not lie to the LUT RAM alike at every site both measured"
        for name, sites, says, before, several in (
                ("one frame before", per([0x0F], [0x1F]), every + "1 frame(s) before the lowest of its four", [-1], 0),
                ("a site in two frames", per([0x0F], [0x1F, 0x25]), not_alike, [-1], 1),
                ("both in two frames", per([0x0F, 0x10], [0x1F, 0x20]), not_alike, [], 2),
                ("in the lowest of the four", per([0x10], [0x20]), every + "in the lowest of its four frames", [0], 0),
                ("two frames after it", per([0x12], [0x22]), every + "2 frame(s) after the lowest of its four", [2], 0),
                ("not the same number of frames", per([0x0F], [0x1E]), not_alike, [-2, -1], 0),
                ("other words at one site", per([0x0F], [0x1F], ([4, 5], [7, 8])), not_alike, [-1], 0)):
            with self.subTest(name):
                b = s3_4_rule.beside(sites, ram)
                self.assertEqual((b["says"], b["frames_from_the_lowest_of_the_lut_ram"], b["sites_in_more_than_one_frame"], b["sites_measured_by_both"]), (says, before, several, 2))

    def test_sites_that_are_not_whole_are_left_out_and_counted(self) -> None:
        table = {p: e for p, e in self.table.items() if p != 16 and p // 8 != 7}
        self.assertEqual(s3_4_rule.whole_sites(table), [s for s in range(222) if s not in (2, 7)])
        for k in range(8):                                                  # whichever of the eight has no place (the mutants of 59c249a: the last was not asked)
            with self.subTest(position=k):
                self.assertEqual(s3_4_rule.whole_sites({p: e for p, e in self.table.items() if p != 8 * 3 + k}), [s for s in range(222) if s != 3])
        r = self.rule(table)
        self.assertEqual((r["sites_measured"], r["sites_of_the_design_not_measured"], r["one_rule"], len(r["sites"])), (220, 2, True, 220))
        r = self.rule({})
        self.assertEqual((r["sites_measured"], r["one_rule"], set(r["obeyed_by_every_site_measured"].values())), (0, False, {False}), "of no site nothing is obeyed")

    def test_the_rows_words(self) -> None:
        fit = s3_4_rule.words_fit
        self.assertEqual(fit({r: {(2 * r + (r > 24), 2 * r + (r > 24) + 1)} for r in range(50)}), [24])
        self.assertEqual(fit({r: {(2 * r, 2 * r + 1)} for r in range(50)}), [49])
        self.assertEqual(fit({r: {(2 * r + 1, 2 * r + 2)} for r in range(50)}), [-1])
        self.assertEqual(fit({3: {(6, 7)}, 40: {(81, 82)}}), list(range(3, 40)), "two rows measured do not fix where the one word more lies")
        self.assertEqual(fit({3: {(6, 7)}, 4: {(8, 10)}}), [])
        self.assertEqual(fit({3: {(6, 7), (7, 8)}}), None)
        self.assertEqual((s3_4_rule.one([1, 1, 1]), s3_4_rule.one([1, 2]), s3_4_rule.one([[0, 1], [0, 1]]), s3_4_rule.one([])), (1, None, [0, 1], None))


if __name__ == "__main__":
    unittest.main()
