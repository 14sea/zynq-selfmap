"""S3.3 on the host: which of the eight is which probe — docs/s3_plan.md, section 33.

One run of stage 9, the image as it is, the design s3a: the reads that deliver the frames in which S3.2 found its
places, read 53 times — as loaded, and after each of 52 captures, every word of the probes captured twice. The device
here is made up: the one of the stage-8 tests (test_prober_s2_2). Where a flip-flop of the design shows in it is
whatever a test says (the twin's SM_FFMAP), and so is what "S3.2 found" there; nothing here says where one lies on the
device."""
from __future__ import annotations

import ast
import json
import random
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
import s2_3_states as st9  # noqa: E402
import s3_1c_judge  # noqa: E402
import s3_2_states as st32  # noqa: E402
import s3_3_judge  # noqa: E402
import s3_3_states as st  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
from test_s2_host import has  # noqa: E402
from test_s3_1_host import CAPTURE, COUNTS, ID, PL, PROBES, STOP, pl_accesses, verdict, words_of  # noqa: E402

DESIGN = json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
FOUND = json.loads(st.CANDIDATES.read_text())          # what S3.2 found on the device
SCHEMA = json.loads((ROOT / "schemas" / "ff_map_v1.schema.json").read_text())
CTL0 = "0x00000501"
INIT = 0x69
HELD = [0x00, 0xAA, 0x55, 0xCC, 0x33, 0xF0, 0x0F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80,
        0xFE, 0xFD, 0xFB, 0xF7, 0xEF, 0xDF, 0xBF, 0x7F, 0xFF, 0x69, 0x00]   # the words of the probes, in the order they are captured (section 33)
# Where the probes show in the made-up device: (flip-flop, frame address, word, bit, inverted) — in two frames of one
# read of its fourth column, three of them inverted. S3.2's own tests put them there too.
PROBE_PLACES = [(k, 0xB84 + (k & 1), 20 + k, 5, int(k in (1, 2, 3))) for k in range(8)]
HDR = 64 + 16 + 2 * 482                                # where the records of a result of this run begin


def found(places, **change) -> dict:
    """What S3.2's chain would have written of a device on which the probes show at `places`: the places, each with
    its sense and what it reads as loaded — a probe's initial value, in the place's sense."""
    ps = sorted((far, w, b, bool(inv), (INIT >> k & 1) ^ inv) for k, far, w, b, inv in places)
    frames: dict[str, int] = {}
    for far, *_ in ps:
        frames[f"{far:#010x}"] = frames.get(f"{far:#010x}", 0) + 1
    return dict({"schema": "s3_2_candidates", "design": "s3a", "candidates": len(ps), "frames_with_candidates": frames,
                 "places": [{"far": f"{far:#010x}", "word": w, "bit": b, "inverted": inv, "as_loaded": a} for far, w, b, inv, a in ps]}, **change)


KNOWN = dict(DESIGN, census=T8.census(), candidates=found(PROBE_PLACES), ctl0_in_s3_2=CTL0)


def run33(known: dict | None = None, out: Path | None = None, places=None, fault: str = "", env: dict | None = None, change=None, given=None, **quirks):
    """The run of S3.3 through the run script, on the pretend board, over the made-up device. `places`: where
    flip-flops show. `change`: the set with its plan, altered. `given`: what the run script is handed as known, altered."""
    H9.prepared()
    known = KNOWN if known is None else known
    exp = s1a_run.with_plan("s3_3", json.loads(s1a_run.STAGES["s3_3"]["expected"].read_text()), None, known)
    if change is not None:
        exp = change(exp)
    reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
    out = Path(scratch_dirs.mkdtemp(prefix="smout33_")) / "run" if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"))
    pl = s1a_run.pl_file(exp).read_bytes()
    tmp = Path(scratch_dirs.mkdtemp(prefix="smff_"))
    (tmp / "ffmap.txt").write_text("".join("%d %x %d %d %d\n" % c for c in (PROBE_PLACES if places is None else places)))
    quirks.setdefault("pl_id", ID)
    u = H9.Board9(fault, far_rule="skip", cells=[], env=dict({"SM_DESIGN": "s3a", "SM_FFMAP": str(tmp / "ffmap.txt")}, **(env or {})),
                  **H8.device(known["census"], reads), **quirks)
    if not quirks.get("card_is_empty"):
        u.card["s3a.bit"] = pl
    handed = known if given is None else given(json.loads(json.dumps(known)))
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), handed, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", "s3300000.bin", "s3_3")
    return rec, u, out, exp


def planned(exp: dict) -> list[int]:
    return s1a_run.planned_words({k: v for k, v in exp.items() if k not in ("list_file", "acc_file")})


def at(state: int, frame: int, word: int, read: int = 0, reads: int = 1) -> int:
    """Where in a result of this run a word of a frame lies: the record of a read in a state, the data after the
    record's own 76 words, a pad of one frame, then the frames."""
    return HDR + (2 + state * reads + read) * 480 + 76 + 101 * (1 + frame) + word


def series(k: int, inverted: bool = False, loaded: int | None = None) -> list[int]:
    """What a bit that follows probe k reads in the 53 states: as loaded, then twice in every word of the probes."""
    first = (INIT >> k & 1) if loaded is None else loaded
    return [first ^ int(inverted and loaded is None)] + [(p >> k & 1) ^ int(inverted) for p in HELD for _ in range(2)]


class TheStatesAndTheLists(unittest.TestCase):
    def test_fifty_three_states_and_what_each_is(self) -> None:
        s = st.states(DESIGN)
        self.assertEqual(len(s), 53)
        self.assertEqual((s[0]["name"], s[0]["probes"], s[0]["capture"], s[0]["word"]), ("as loaded", INIT, False, None))
        self.assertEqual([x["probes"] for x in s[1:]], [p for p in HELD for _ in range(2)])
        self.assertEqual([x["word"] for x in s[1:]], [w for w in range(26) for _ in range(2)], "every word in two states that follow each other")
        self.assertTrue(all(x["capture"] for x in s[1:]))
        self.assertEqual(len({x["name"] for x in s}), 53)
        c = st.captured(DESIGN)
        self.assertEqual([x["name"] for x in c], ["all zero", "code 0", "code 0 complement", "code 1", "code 1 complement", "code 2", "code 2 complement"]
                         + [f"probe {k} one alone" for k in range(8)] + [f"probe {k} zero alone" for k in range(8)] + ["all one", "the initial values", "all zero again"])
        self.assertEqual([x["kind"] for x in c], ["level"] + ["code"] * 6 + ["one alone"] * 8 + ["zero alone"] * 8 + ["level", "initial", "level"])
        self.assertEqual([(x["bit"], x["complement"]) for x in c if x["kind"] == "code"], [(0, False), (0, True), (1, False), (1, True), (2, False), (2, True)])
        self.assertEqual([x["probe"] for x in c if x["kind"] in ("one alone", "zero alone")], list(range(8)) * 2)
        for j in range(3):                                                   # in code j probe k holds bit j of k
            self.assertEqual([st.code(j) >> k & 1 for k in range(8)], [k >> j & 1 for k in range(8)])
            self.assertEqual(st.code(j, True), st.code(j) ^ 0xFF)
        self.assertEqual((st.CODE_BITS, st.CAPTURES_A_WORD, 1 << st.CODE_BITS), (3, 2, st.PROBES), "three bits name one of eight probes; every word twice")
        self.assertEqual(s3_3_judge.captured_words(s), [(p, [1 + 2 * w, 2 + 2 * w]) for w, p in enumerate(HELD)])

    def test_the_list_of_accesses_state_by_state(self) -> None:
        reg = st.registers(DESIGN)
        off = {v - PL: k for k, v in reg.items()}
        kinds = {st.A_READ: "read", st.A_WRITE: "write", st.A_EXPECT: "must", st.A_MARK: "mark"}
        states: list[list] = [[]]
        for kind, addr, value in st.entries(DESIGN):
            if kind == st.A_MARK:
                states[-1].append("FRAMES" if value == st.MARK_FRAMES else "END")
                if value == st.MARK_END:
                    states.append([])
            else:
                states[-1].append((kinds[kind], off[addr - PL]) + (() if kind == st.A_READ else (value,)))
        self.assertEqual(states.pop(), [])
        self.assertEqual(len(states), 53)
        self.assertEqual(states[0], [("must", "PROBES", INIT), ("must", "COUNTS", 0), ("read", "COUNT"), ("read", "COUNT"), ("write", "STOP", 1), ("must", "STOP", 1),
                                     ("read", "COUNT"), ("read", "COUNT"), "FRAMES", ("read", "COUNT"), ("must", "PROBES", INIT), "END"])
        for s, p in enumerate((p for p in HELD for _ in range(2)), 1):
            want = [("write", "PROBES", p), ("must", "PROBES", p), ("read", "COUNT"), ("write", "CAPTURE", 1), ("must", "PROBES", p), ("read", "COUNT"),
                    ("must", "COUNTS", s | s << 16), "FRAMES", ("must", "PROBES", p), ("read", "COUNT")]
            self.assertEqual(states[s], want + ([("write", "STOP", 0), ("read", "COUNT"), ("read", "COUNT")] if s == 52 else []) + ["END"], s)
        # state 0 and the two captures of all zero are S3.2's first three states, entry for entry: what the board has run
        e32, e33 = st32.entries(DESIGN), st.entries(DESIGN)
        self.assertEqual(e33[:12 + 11 + 11], e32[:12 + 11 + 11])
        self.assertEqual(len(e33), 587)
        self.assertEqual(st9.may_write(e33, DESIGN), 1 << STOP | 1 << PROBES | 1 << CAPTURE)

    def test_the_two_rules_of_s3_2_s_list_hold_for_this_one(self) -> None:
        reg = st.registers(DESIGN)
        e = st.entries(DESIGN)
        st32.held_to_the_rules(e, DESIGN)
        writes = [i for i, x in enumerate(e) if x[:2] == (st.A_WRITE, reg["PROBES"])]
        captures = [i for i, x in enumerate(e) if x[:2] == (st.A_WRITE, reg["CAPTURE"])]
        self.assertEqual((len(writes), len(captures)), (52, 52))
        for w, c in zip(writes, captures):
            self.assertLess(w, c)
            self.assertEqual(e[c - 1], (st.A_READ, reg["COUNT"], 0), "the entry before a capture is a read of the counter")
        for a, b in zip(captures, writes[1:]):
            self.assertLess(a, b, "and after every capture PROBES is written again before the next")
        # the design's two counts are s at the capture of state s; every bit of them that changes at all differs between
        # the two captures of some word, and is restless by the rule
        for b in range(16):
            values = [s >> b & 1 for s in range(1, 53)]
            if len(set(values)) > 1 or values[0]:
                self.assertTrue(any(values[2 * w] != values[2 * w + 1] for w in range(26)), b)
        self.assertEqual([b for b in range(16) if any(s >> b & 1 for s in range(1, 53))], [0, 1, 2, 3, 4, 5])
        drifted = [x for i, x in enumerate(e) if i != writes[3]]              # the second capture of code 0 without its write of PROBES
        with unittest.mock.patch.object(st, "entries", lambda design: drifted):
            with self.assertRaisesRegex(ValueError, "capture 4 is made with no write of PROBES since the capture before it"):
                st.plan("which", None, DESIGN, CENSUS, FOUND)

    def test_the_states_tell_the_probes_apart_and_states_that_do_not_are_refused(self) -> None:
        s = st.states(DESIGN)
        st.told_apart(s)
        held = [x["probes"] for x in s[1:]]
        rows = [tuple(p >> k & 1 for p in held) for k in range(8)]
        self.assertEqual(len(set(rows)), 8)
        self.assertEqual(set(rows) & {tuple(1 - b for b in r) for r in rows}, set())
        # each group of words tells them apart by itself: the codes, one alone, zero alone
        for kind in ("code", "one alone", "zero alone"):
            part = [x["probes"] for x in s[1:] if x["kind"] == kind]
            self.assertEqual(len({tuple(p >> k & 1 for p in part) for k in range(8)}), 8, kind)

        def with_probes(change) -> list[dict]:
            return [dict(x, probes=change(x["probes"]) if x["capture"] else x["probes"]) for x in s]
        for name, states, says in (("the levels alone", [x for x in s if x["kind"] in ("as loaded", "level")], "a probe holds the same at every capture|two probes hold the same"),
                                   ("S3.2's states", [dict(x, word=x["which"]) for x in st32.states(DESIGN)], "two probes hold the same at every capture"),
                                   ("probe 7 never one", with_probes(lambda p: p & 0x7F), "a probe holds the same at every capture"),
                                   ("probe 1 what probe 0 holds", with_probes(lambda p: p & ~2 | (p & 1) << 1), "two probes hold the same at every capture"),
                                   ("probe 1 the opposite of probe 0", with_probes(lambda p: p & ~2 | (~p & 1) << 1), "a probe holds at every capture the opposite of another"),
                                   ("no capture", s[:1], "a probe holds the same at every capture")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, "the states do not tell the probes apart: (" + says + ")"):
                    st.told_apart(states)
        with unittest.mock.patch.object(st, "states", lambda design: with_probes(lambda p: p & ~2 | (p & 1) << 1)):
            with self.assertRaisesRegex(ValueError, "two probes hold the same at every capture"):
                st.plan("which", None, DESIGN, CENSUS, FOUND)

    def test_the_read_and_what_s3_2_found_on_the_device(self) -> None:
        places = st.found_by_s3_2(FOUND, DESIGN)
        self.assertEqual(places, [(0xD1F, 55, 3, True, 0), (0xD1F, 55, 6, True, 1), (0xD1F, 55, 22, True, 0), (0xD1F, 55, 28, True, 1),
                                  (0xD1F, 56, 1, True, 1), (0xD1F, 56, 9, True, 0), (0xD1F, 56, 19, True, 1), (0xD1F, 56, 26, True, 0)])
        self.assertEqual(st.reads(CENSUS, FOUND, DESIGN), [(0xD1E, 3)], "the read of S3.2's lists that delivers 0x00000d1f")
        every = [r for share in st32.shares(CENSUS, DESIGN) for r in share]
        self.assertIn((0xD1E, 3), every, "a read S3.2 made")
        p = st.plan("which", None, DESIGN, CENSUS, FOUND)
        self.assertEqual((p["kind"], p["share"], len(p["states"]), len(p["entries"]), len(p["log"]), p["reads"], p["may_write"], p["result_words"]),
                         ("which", None, 53, 587, 482, [(0xD1E, 3)], 0x01011000, 28404))
        self.assertEqual(p["result_words"], st9.result_words(53, 1, 482))
        # what section 33 wrote down before the run: by what they read as loaded, taken inverted, four of the places can
        # only be the probes whose initial value is one, and the other four the other probes
        ones = {(w, b) for _, w, b, inv, loaded in places if loaded ^ int(inv)}
        self.assertEqual(ones, {(55, 3), (55, 22), (56, 9), (56, 26)})
        self.assertEqual([k for k in range(8) if INIT >> k & 1], [0, 3, 5, 6])
        # the made-up device: the probes' two frames are delivered by one read of its fourth column
        self.assertEqual(st.reads(KNOWN["census"], KNOWN["candidates"], DESIGN), [(0xB83, 3)])
        two = found([(k, 0xB81 + 3 * (k & 1), 20 + k, 5, 0) for k in range(8)])
        self.assertEqual(st.reads(KNOWN["census"], two, DESIGN), [(0xB80, 3), (0xB83, 3)], "places in two reads of a column: both")

    def test_what_s3_2_found_must_be_what_its_chain_writes(self) -> None:
        good = found(PROBE_PLACES)
        self.assertEqual(len(st.found_by_s3_2(good, DESIGN)), 8)
        self.assertEqual(len(st.found_by_s3_2(found(PROBE_PLACES[:3]), DESIGN)), 3, "how many it lists is not asked of the file")
        place = good["places"][0]
        for name, doc, says in (("nothing", None, "it is no document of that name"), ("`true`", True, "it is no document of that name"),
                                ("what S2.2 found", dict(good, schema="s2_2_candidates"), "it is no document of that name"),
                                ("of another design", dict(good, design="s2b"), "it is of another design than the run's"),
                                ("no places", dict(good, places=[]), "it lists no places"),
                                ("places that are no list", dict(good, places={"0": place}), "it lists no places"),
                                ("no frames", {k: v for k, v in good.items() if k != "frames_with_candidates"}, "or not the frames they lie in"),
                                ("a place that is a list", dict(good, places=[list(place.values())] + good["places"][1:]), "is no place"),
                                ("an address that is a number", dict(good, places=[dict(place, far=0xB84)] + good["places"][1:]), "is no place"),
                                ("an address in capitals", dict(good, places=[dict(place, far="0x00000B84")] + good["places"][1:]), "is no place"),
                                ("bit 32", dict(good, places=[dict(place, bit=32)] + good["places"][1:]), "is no place"),
                                ("a word below zero", dict(good, places=[dict(place, word=-1)] + good["places"][1:]), "is no place"),
                                ("a sense that is a number", dict(good, places=[dict(place, inverted=0)] + good["places"][1:]), "is no place"),
                                ("as loaded `true`", dict(good, places=[dict(place, as_loaded=True)] + good["places"][1:]), "is no place"),
                                ("as loaded 2", dict(good, places=[dict(place, as_loaded=2)] + good["places"][1:]), "is no place"),
                                ("a place twice", dict(good, places=[good["places"][1]] + good["places"][1:]), "a place is listed twice"),
                                ("a count of nine", dict(good, candidates=9), "its counts are not those of its places"),
                                ("frames that are others", dict(good, frames_with_candidates={"0x00000b84": 8}), "its counts are not those of its places")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, "what S3.2 found is not given as its chain writes it: .*" + says):
                    st.found_by_s3_2(doc, DESIGN)
                with self.assertRaises(ValueError):
                    st.plan("which", None, DESIGN, KNOWN["census"], doc)
        for design in (None, True, [], "s3a"):
            with self.assertRaisesRegex(ValueError, "it is of another design than the run's"):
                st.found_by_s3_2(good, design)
        # a design that has no name is no design a file could be of: nothing equal to nothing is not agreement (review, section 36)
        nameless = {k: v for k, v in good.items() if k != "design"}
        for doc, design in ((nameless, {}), (nameless, {"name": None}), (dict(good, design=5), {"name": 5}), (dict(good, design=["s3a"]), {"name": ["s3a"]})):
            with self.assertRaisesRegex(ValueError, "it is of another design than the run's"):
                st.found_by_s3_2(doc, design)
        # a count is a number: `true` is equal to one, and 1.0 is, and neither is a count
        one = found(PROBE_PLACES[:1])
        far = one["places"][0]["far"]
        self.assertEqual((one["candidates"], one["frames_with_candidates"], len(st.found_by_s3_2(one, DESIGN))), (1, {far: 1}, 1))
        for name, doc in (("a count that is `true`", dict(one, candidates=True)), ("a count that is 1.0", dict(one, candidates=1.0)),
                          ("no count", {k: v for k, v in one.items() if k != "candidates"}),
                          ("a frame's count that is `true`", dict(one, frames_with_candidates={far: True})),
                          ("a frame's count that is 1.0", dict(one, frames_with_candidates={far: 1.0}))):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, "what S3.2 found is not given as its chain writes it: its counts are not numbers"):
                    st.found_by_s3_2(doc, DESIGN)

    def test_what_is_no_run_of_the_step_has_no_plan(self) -> None:
        for kind, share, says in (("find", None, "no run of the kind 'find': the run of S3.3 is one, of the kind 'which'"), ("code", None, "no run of the kind 'code'"),
                                  ("which", 0, "the run of S3.3 is one run: it has no shares"), ("which", 1, "it has no shares")):
            with self.assertRaisesRegex(ValueError, says):
                st.plan(kind, share, DESIGN, CENSUS, FOUND)
        with self.assertRaisesRegex(ValueError, "does not give eight probes one initial value each"):
            st.plan("which", None, dict(DESIGN, probes=dict(DESIGN["probes"], count=7)), CENSUS, FOUND)
        with self.assertRaisesRegex(ValueError, "what S3.2 found is not given as its chain writes it"):
            st.plan("which", None, DESIGN, CENSUS)
        apart = found([(k, 0xB84 if k else 0xA01, 20 + k, 5, 0) for k in range(8)])
        with self.assertRaisesRegex(ValueError, "do not lie in one column of block type 0 of the census"):
            st.plan("which", None, DESIGN, KNOWN["census"], apart)
        with unittest.mock.patch.object(st, "MAX_STATES", 52):
            with self.assertRaisesRegex(ValueError, "53 states; the stage takes 52"):
                st.plan("which", None, DESIGN, CENSUS, FOUND)
        with unittest.mock.patch.object(st, "RESULT_MAX_WORDS", 28403):
            with self.assertRaisesRegex(ValueError, "the result would have 28404 words; its area holds 28403"):
                st.plan("which", None, DESIGN, CENSUS, FOUND)
        with unittest.mock.patch.object(s2_2_shares, "LIST_MAX", 0):
            with self.assertRaisesRegex(ValueError, "1 reads; a run's list holds 0"):
                st.plan("which", None, DESIGN, CENSUS, FOUND)
        self.assertEqual(st.MAX_STATES, 80)
        self.assertIn("#define MAX9_STATES        80u", (ROOT / "prober" / "sm.h").read_text())

    def test_what_ctl0_read_in_the_runs_of_s3_2(self) -> None:
        chain = json.loads(st.CHAIN_OF_S3_2.read_text())
        self.assertEqual(st.ctl0_in_s3_2(chain), CTL0)
        self.assertEqual((st.CANDIDATES.parent, st.CANDIDATES.name, st.CHAIN_OF_S3_2.name), (ROOT / "evidence" / "s3_2_17A6_2026-11-30", "candidates.json", "chain.json"))
        for name, doc, says in (("nothing", None, "not given as a complete chain of that step"), ("a list", [chain], "not given as a complete chain of that step"),
                                ("a chain that halted", dict(chain, state="halted"), "not given as a complete chain of that step"),
                                ("the chain of S2.2", json.loads(st9.CHAIN_OF_S2_2.read_text()), "not given as a complete chain of that step"),
                                ("no closing", {k: v for k, v in chain.items() if k != "closing"}, "does not have one value of CTL0: None"),
                                ("a closing that is a list", dict(chain, closing=[]), "does not have one value of CTL0: None"),
                                ("two values", dict(chain, closing=dict(chain["closing"], ctl0=[CTL0, "0x00000401"])), "does not have one value of CTL0"),
                                ("none", dict(chain, closing=dict(chain["closing"], ctl0=[])), "does not have one value of CTL0"),
                                ("a number", dict(chain, closing=dict(chain["closing"], ctl0=[0x501])), "does not have one value of CTL0"),
                                ("a word not written as one", dict(chain, closing=dict(chain["closing"], ctl0=["0x501"])), "does not have one value of CTL0")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, says):
                    st.ctl0_in_s3_2(doc)

    def test_the_set_and_the_judge_s_numbers(self) -> None:
        H9.prepared()
        e = json.loads(s1a_run.STAGES["s3_3"]["expected"].read_text())
        f = json.loads(s1a_run.STAGES["s3_2"]["expected"].read_text())
        self.assertEqual({k: v for k, v in e.items() if k != "stage"}, {k: v for k, v in f.items() if k != "stage"}, "the set of S3.2, word for word")
        self.assertNotEqual(e["stage"], f["stage"])
        self.assertEqual((int(e["params"][26], 16), int(e["params"][1], 16), int(e["params"][2], 16), int(e["params"][5], 16)), (ID, 1, 9, 0xB99))
        built = json.loads((ROOT / "pl" / "s3a" / "build.json").read_text())["bitstream"]
        self.assertEqual((e["pl_design"]["sha256"], e["pl_design"]["card_name"]), (built["sha256"], "s3a.bit"))
        self.assertNotIn("list", e); self.assertNotIn("acc", e)
        m = s1a_run.STAGES["s3_3"]
        self.assertEqual((s1a_run.PLANS_AT_RUN_TIME["s3_3"], s1a_run.PLANNED_BY["s3_3"], m["judge"], m["known"], m["census"], m["candidates"], m["chain_of_s3_2"]),
                         ("which", st, s3_3_judge, ROOT / "pl" / "s3a" / "design.json", s2_2_shares.CENSUS, st.CANDIDATES, st.CHAIN_OF_S3_2))
        self.assertIn("which", s1a_run.ONE_RUN)
        known = s1a_run.known_for("s3_3")
        self.assertEqual((known["name"], known["census"], known["candidates"], known["ctl0_in_s3_2"]), ("s3a", CENSUS, FOUND, CTL0))
        x = s1a_run.with_plan("s3_3", e, None)
        self.assertEqual((x["plan"], x["records"], x["result_words"]),
                         ({"kind": "which", "share": None, "states": 53, "entries": 587, "accesses": 482, "reads": 1, "frames": 3, "first": "0x00000d1e", "last": "0x00000d20"},
                          4 + 53, 1044 + (4 + 53) * 480))
        self.assertEqual(x["result_words"], 28404)
        self.assertEqual([int(x["params"][i], 16) for i in (7, 16, 18, 19)], [53, 1, 587, 0x01011000])
        self.assertEqual(x["list"], ["30000d1e"])
        with self.assertRaisesRegex(ValueError, "the run of S3.3 is one run"):
            s1a_run.with_plan("s3_3", e, 0)
        # the judge's own numbers for the layout are the plan's, and no plan is made when the judge is loaded
        plan = st.plan("which", None, DESIGN, CENSUS, FOUND)
        self.assertEqual((s3_3_judge.LOG_ACCESSES, s3_3_judge.HDR, s3_3_judge.REC, s3_3_judge.STAGE, s3_3_judge.SET), (len(plan["log"]), 64 + 16 + 2 * len(plan["log"]), 480, 9, "s3_3"))
        self.assertEqual(HDR, s3_3_judge.HDR)
        for module in ("s3_3_judge.py", "s3_3_states.py"):
            loaded = [n for n in ast.walk(ast.parse((ROOT / "host" / module).read_text())) if isinstance(n, ast.Assign) and n.col_offset == 0
                      and any(w in ast.unparse(n.value) for w in ("plan(", "shares(", "read_text(", "entries(", "states("))]
            self.assertEqual(loaded, [], f"{module}: nothing of the design, the census or S3.2's files is read when it is loaded")
        layouts = [(m["judge"].HDR, m["judge"].REC) for m in s1a_run.STAGES.values()]
        self.assertEqual(layouts.count((1044, 480)), 1, "no other stage's result can be taken for this one's")

    def test_a_set_that_has_no_run_until_what_s3_2_found_is_stored(self) -> None:
        nowhere = ROOT / "evidence" / "s3_2_of_no_board" / "candidates.json"
        self.assertFalse(nowhere.exists())
        for what in ("candidates", "chain_of_s3_2"):
            with unittest.mock.patch.dict(s1a_run.STAGES["s3_3"], {what: nowhere}):
                with self.assertRaisesRegex(ValueError, "s3_3 is run over what the part before it found, and that is not stored"):
                    s1a_run.known_for("s3_3")

    def test_the_run_script_wants_no_share(self) -> None:
        H9.prepared()
        out = Path(scratch_dirs.mkdtemp(prefix="smdry33_")) / "run"
        for args, code, says in (([], 0, "the run of S3.3: 53 states, 587 entries in the list of accesses, 1 reads a state, 0x00000d1e .. 0x00000d20"),
                                 (["--share", "0"], 2, "REFUSED: the run of S3.3 is one run")):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", "s3_3", *args, "--out", str(out), "--dry-run"], capture_output=True, text=True)
            self.assertEqual(p.returncode, code, p.stdout + p.stderr)
            self.assertIn(says, p.stdout)
        self.assertFalse(out.exists(), "a dry run makes nothing")
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_3_states.py")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("53 states, 587 entries, 482 accesses with the prober's own, may write 0x01011000; 1 read(s) a state, a result of 28404 words (113616 bytes)", p.stdout)
        self.assertIn("read: 3 frame(s) from 0x00000d1e", p.stdout)


class TheClassesOfBits(unittest.TestCase):
    def setUp(self) -> None:                                                # made for every test, and not when this is loaded: states that
        self.STATES = st.states(DESIGN)                                     # make no words must fail these tests, not keep the file from being read
        self.WORDS = s3_3_judge.captured_words(self.STATES)

    def sort(self, readings: list[int]):
        """The class of one bit by its 53 readings — as bit 0 of a word whose other bits read zero throughout."""
        self.assertEqual(len(readings), 53)
        m = s3_3_judge.sorted_word(list(readings), self.WORDS)
        masks = {"untouched": m["untouched"], "changed": m["changed"], "restless": m["restless"], "none": m["none"]}
        masks.update({("follows", k, bool(i)): pair[i] for k, pair in enumerate(m["follows"]) for i in (0, 1)})
        names = [n for n, mask in masks.items() if mask & 1]
        self.assertEqual(len(names), 1, names)
        self.assertTrue(all(mask >> 1 == (0x7FFFFFFF if n == "untouched" else 0) for n, mask in masks.items()), "a bit that reads zero throughout is untouched")
        return names[0]

    def test_a_bit_that_follows_a_probe_follows_that_one_and_no_other(self) -> None:
        for k in range(8):
            for inverted in (False, True):
                for loaded in (0, 1):
                    self.assertEqual(self.sort(series(k, inverted, loaded)), ("follows", k, inverted), (k, inverted, loaded))

    def test_what_follows_nothing(self) -> None:
        captures = [p for p in HELD for _ in range(2)]
        for name, readings, want in (("one that stands at zero", [0] * 53, "untouched"), ("one that stands at one", [1] * 53, "untouched"),
                                     ("zero as loaded, one after every capture", [0] + [1] * 52, "changed"), ("the other way", [1] + [0] * 52, "changed"),
                                     ("bit 0 of the count of loads", [s & 1 for s in range(53)], "restless"),
                                     ("bit 5 of it, set at the second capture of one word", [s >> 5 & 1 for s in range(53)], "restless"),
                                     ("one that follows the levels and nothing else", [0] + [int(p == 0xFF) for p in captures], "none"),
                                     ("one where probes 0 and 1 are both one", [0] + [int(p & 3 == 3) for p in captures], "none"),
                                     ("the two of them apart", [0] + [(p ^ p >> 1) & 1 for p in captures], "none"),
                                     ("one that changed once, at the first singles, and stayed", [0] * 15 + [1] * 38, "none"),
                                     ("a probe's bit that missed one word", [x ^ int(i in (21, 22)) for i, x in enumerate(series(3))], "none"),
                                     ("a probe's bit that missed the last word", [x ^ int(i in (51, 52)) for i, x in enumerate(series(3))], "none"),
                                     ("a probe's bit that missed the first", [x ^ int(i in (1, 2)) for i, x in enumerate(series(3))], "none"),
                                     ("a probe's bit with one reading of one word another", [x ^ int(i == 22) for i, x in enumerate(series(3))], "restless")):
            with self.subTest(name):
                self.assertEqual(self.sort(readings), want)

    def test_every_bit_is_in_exactly_one_class_whatever_it_reads(self) -> None:
        rng = random.Random(33)
        columns = [series(k, inv) for k in range(8) for inv in (False, True)] + [[0] * 53, [1] * 53, [0] + [1] * 52]
        for _ in range(200):
            while len(columns) < 32:
                kind = rng.randrange(4)
                base = series(rng.randrange(8), bool(rng.randrange(2)), rng.randrange(2)) if kind < 2 else [rng.randrange(2)] * 53
                flips = rng.sample(range(53), rng.randrange(0, 4)) if kind != 3 else range(53)
                columns.append([x ^ (rng.randrange(2) if kind == 3 else 1) if i in flips else x for i, x in enumerate(base)])
            ws = [sum(columns[b][s] << b for b in range(32)) for s in range(53)]
            m = s3_3_judge.sorted_word(ws, self.WORDS)
            masks = [m["untouched"], m["changed"], m["restless"], m["none"]] + [x for pair in m["follows"] for x in pair]
            self.assertEqual(sum(masks), 0xFFFFFFFF)
            total = 0
            for x in masks:
                self.assertEqual(total & x, 0, "two classes for one bit")
                total |= x
            for b in range(32):                                               # and a word's bits are sorted each by itself
                alone = s3_3_judge.sorted_word([w >> b & 1 for w in ws], self.WORDS)
                alone_masks = [alone["untouched"], alone["changed"], alone["restless"], alone["none"]] + [x for pair in alone["follows"] for x in pair]
                self.assertEqual([x & 1 for x in alone_masks], [x >> b & 1 for x in masks])
            columns = []

    def test_states_that_make_no_words(self) -> None:
        s = self.STATES
        for name, states, says in (("no state as loaded", s[1:], "not one as loaded and then captures only"),
                                   ("a second state without a capture", s[:3] + [s[0]] + s[3:], "not one as loaded and then captures only"),
                                   ("no states", [], "not one as loaded and then captures only"),
                                   ("the state as loaded and no capture", s[:1], "no word of the probes is captured"),
                                   ("a word captured once", s[:2] + s[3:], "captured once only"),
                                   ("the last word captured once", s[:-1], "captured once only"),
                                   ("two words whose captures are mixed", s[:2] + [s[3], s[2]] + s[4:], "do not stand together"),
                                   ("a state that holds another word than its number says", s[:2] + [dict(s[2], probes=1)] + s[3:], "do not stand together")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, says):
                    s3_3_judge.captured_words(states)

    def test_the_three_answers_each_by_itself(self) -> None:
        for k in range(8):
            for inverted in (False, True):
                self.assertEqual(s3_3_judge.answers(series(k, inverted), self.STATES),
                                 {"inverted": inverted, "by_the_codes": k, "by_one_alone": k, "by_zero_alone": k})
        captures = [p for p in HELD for _ in range(2)]
        none = {"inverted": None, "by_the_codes": None, "by_one_alone": None, "by_zero_alone": None}
        self.assertEqual(s3_3_judge.answers([0] * 53, self.STATES), none, "a bit that stands has no sense, and says nothing")
        self.assertEqual(s3_3_judge.answers([1] + [0] * 52, self.STATES), none)
        both = [0] + [int(p & 3 == 3) for p in captures]
        self.assertEqual(s3_3_judge.answers(both, self.STATES), {"inverted": False, "by_the_codes": None, "by_one_alone": None, "by_zero_alone": None},
                         "one where probes 0 and 1 are both one: the levels give it a sense, and none of the three names a probe")
        either = [0] + [int(bool(p & 3)) for p in captures]
        self.assertEqual(s3_3_judge.answers(either, self.STATES)["by_one_alone"], None, "two probes alone set it")
        # the three do not lean on each other: a bit that is probe 5 in the codes and probe 2 in the singles says so
        mixed = [x if 1 <= i <= 14 or i >= 47 else y for i, (x, y) in enumerate(zip(series(5), series(2)))]
        self.assertEqual(s3_3_judge.answers(mixed, self.STATES), {"inverted": False, "by_the_codes": 5, "by_one_alone": 2, "by_zero_alone": 2})
        self.assertEqual(self.sort(mixed), "none")
        # a code whose complement reads the same gives no number
        stuck = [x ^ int(i in (5, 6)) for i, x in enumerate(series(6))]
        self.assertEqual(s3_3_judge.answers(stuck, self.STATES)["by_the_codes"], None)
        # the number is made of all its digits or it is no number: states that lack a code give none (review, section 36)
        for j in range(st.CODE_BITS):
            keep = [i for i, s in enumerate(self.STATES) if not (s["kind"] == "code" and s["bit"] == j)]
            self.assertEqual(len(keep), 53 - 4)
            for k in range(8):
                got = s3_3_judge.answers([series(k)[i] for i in keep], [self.STATES[i] for i in keep])
                self.assertEqual(got, {"inverted": False, "by_the_codes": None, "by_one_alone": k, "by_zero_alone": k}, (j, k))
        keep = [i for i, s in enumerate(self.STATES) if s["kind"] != "code"]
        self.assertEqual(s3_3_judge.answers([series(5)[i] for i in keep], [self.STATES[i] for i in keep])["by_the_codes"], None)
        # the answers are taken from the first capture of a word: a second that differs is the class's to say
        self.assertEqual(s3_3_judge.answers([x ^ int(i == 4) for i, x in enumerate(series(6))], self.STATES)["by_the_codes"], 6)
        # the levels must agree with each other: all zero and all zero again
        self.assertEqual(s3_3_judge.answers([x ^ int(i >= 51) for i, x in enumerate(series(1))], self.STATES), none)


class TheRun(unittest.TestCase):
    made: dict = {}

    def clean(self):
        if "run" not in TheRun.made:
            rec, u, out, exp = run33()
            TheRun.made["run"] = (rec, u, out, exp, words_of(out), planned(exp))
        return TheRun.made["run"]

    def judged(self, words=None, plan=None, known=KNOWN):
        rec, u, out, exp, w, p = self.clean()
        return s3_3_judge.judge(list(w) if words is None else words, known, list(p) if plan is None else plan)

    def test_the_run_and_the_table(self) -> None:
        rec, u, out, exp, w, p = self.clean()
        self.assertEqual((rec["verdict"], rec["problems"], rec["judge"], rec["plan"]["kind"], rec["plan"]["share"], rec["pl_source"]), ("PASS", [], "PASS", "which", None, "card"))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], len(v["records"]), len(w)), ("PASS", [], 4 + 53, 28404))
        self.assertEqual(v["run"], {"kind": "which", "share": None, "states": [s["name"] for s in st.states(DESIGN)], "went_through": True})
        self.assertEqual([l for l in u.twin_lines if l.startswith("VIOLATION")], [])
        acc = pl_accesses(u)
        self.assertEqual(len(acc), 482)
        self.assertEqual([x for x in acc if x[0] == "W"], [("W", STOP, 1)] + [x for p in HELD for _ in range(2) for x in (("W", PROBES, p), ("W", CAPTURE, 1))] + [("W", STOP, 0)])
        pl = v["pl"]
        self.assertEqual((pl["accesses"], pl["code"], pl["id"], pl["loads"], pl["states_gone_through"]), (482, "0x0", "0x53334131", 52, 53))
        self.assertEqual([(c["probes"], c["stop"]) for c in pl["captures"]], [(f"{p:#04x}", 1) for p in HELD for _ in range(2)])
        self.assertEqual((len(pl["counter"]["ran"]), pl["counter"]["stood_across_a_capture"]), (2, 52))
        self.assertEqual((v["registers"]["CTL0"]["value"], v["registers"]["CTL0"]["in_s3_2"]), (CTL0, CTL0))
        self.assertEqual(v["reference_frame"], {"same_first_and_last": True, "bits_that_differ": 0})
        f = v["finding"]
        self.assertEqual((f["frames"], f["frames_read"]), (3, ["0x00000b83", "0x00000b84", "0x00000b85"]))
        self.assertEqual(f["bits"], {"untouched": 3 * 101 * 32 - 8, "changed": 0, "follows": 5, "follows_inverted": 3, "restless": 0, "none": 0})
        self.assertEqual((f["changed"], f["restless"], f["none"]), ([], [], []))
        by_place = {(int(e["far"], 16), e["word"], e["bit"]): e for e in f["follow"]}
        for k, far, word, bit, inv in PROBE_PLACES:
            e = by_place[(far, word, bit)]
            self.assertEqual((e["probe"], e["inverted"], e["as_loaded"]), (k, bool(inv), (INIT >> k & 1) ^ inv))
            self.assertEqual(e["says"], {"inverted": bool(inv), "by_the_codes": k, "by_one_alone": k, "by_zero_alone": k}, "the three answers, each by itself, are the same probe")
        self.assertEqual([(e["here"], e["probe"]) for e in f["places_of_s3_2"]], [("follows", k) for k in (0, 2, 4, 6, 1, 3, 5, 7)], "S3.2's places in its order: by address")
        self.assertEqual(v["criterion"], {"met": True, "follow": 8, "probes_followed": list(range(8)), "places_are_those_of_s3_2": True, "initial_values_as_loaded": True})
        self.assertEqual(f["as_loaded_again"], {"states": [49, 50], "bits_that_differ": 0}, "after the captures at the initial values the frames read as loaded")
        self.assertEqual(f["bit_5_after_states"], [])
        cells = DESIGN["probes"]["cells"]
        self.assertEqual(v["table"], [{"probe": k, "cell": cells[str(k)]["cell"], "position": cells[str(k)]["bel"], "initial_value": INIT >> k & 1, "far": f"{far:#010x}",
                                       "word": word, "bit": bit, "inverted": bool(inv), "as_loaded": (INIT >> k & 1) ^ inv} for k, far, word, bit, inv in PROBE_PLACES])
        self.assertEqual([e["position"] for e in v["table"]], ["AFF", "BFF", "CFF", "DFF", "A5FF", "B5FF", "C5FF", "D5FF"])

    def test_the_description(self) -> None:
        rec, u, out, exp, w, p = self.clean()
        v = verdict(out)
        doc = s3_3_judge.the_map(v, KNOWN, "ab" * 32)
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        self.assertEqual((doc["schema"], doc["schema_version"], doc["label"], doc["design"], doc["site"]["name"], doc["site"]["primitive"]),
                         ("ff_map", 1, "closed-book in its programs", "s3a", "SLICE_X10Y77", "FDRE"))
        self.assertEqual(doc["entries"], v["table"])
        self.assertEqual(doc["run"], {"result_sha256": "ab" * 32, "states": 53, "captures": 52, "frames_read": ["0x00000b83", "0x00000b84", "0x00000b85"], "ctl0": CTL0})
        self.assertEqual(doc["note"], FOUND["note"], "what the author was shown is said as S3.2's file says it")
        self.assertEqual(doc["label"], FOUND["label"])
        for name, bad in (("a verdict that failed", dict(v, verdict="FAIL")), ("a criterion not met", dict(v, criterion=dict(v["criterion"], met=False))),
                          ("no table", dict(v, table=None)), ("no criterion", {k: x for k, x in v.items() if k != "criterion"})):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, "no description is written of a run that did not pass"):
                    s3_3_judge.the_map(bad, KNOWN, "ab" * 32)
        for name, change in (("no entries", {"entries": []}), ("another label", {"label": "closed-book"}), ("a word more", {"graded": False}),
                             ("a hash cut short", {"run": dict(doc["run"], result_sha256="ab")})):
            with self.subTest(name):
                with self.assertRaises(jsonschema.ValidationError):
                    jsonschema.Draft202012Validator(SCHEMA).validate(dict(doc, **change))
        for name, entry in (("bit 32", dict(doc["entries"][0], bit=32)), ("a sense that is a number", dict(doc["entries"][0], inverted=1)),
                            ("no position", {k: x for k, x in doc["entries"][0].items() if k != "position"})):
            with self.subTest(name):
                with self.assertRaises(jsonschema.ValidationError):
                    jsonschema.Draft202012Validator(SCHEMA).validate(dict(doc, entries=[entry]))

    def test_it_is_judged_again_from_its_raw_words_as_it_was(self) -> None:
        """A rehearsal of storing: the result taken again as the audit of stored evidence takes a run whose lists are
        planned at run time — the plan made again from the record."""
        rec, u, out, exp, w, p = self.clean()
        stored = json.loads((out / "run.json").read_text())
        self.assertEqual((stored["stage"], stored["plan"]["share"], stored["plan"]["kind"]), ("s3_3", None, "which"))
        raw = (out / "result.bin").read_bytes()
        again = s1a_run.with_plan(stored["stage"], json.loads(s1a_run.STAGES[stored["stage"]]["expected"].read_text()), stored["plan"]["share"], KNOWN)
        now = s1a_run.STAGES[stored["stage"]]["judge"].judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), KNOWN, s1a_run.planned_words(again))
        self.assertEqual(json.loads(json.dumps(now)), verdict(out))
        self.assertEqual(f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}", stored["board_crc32"])
        self.assertEqual((out / "acc.bin").read_bytes(), s1a_run.acc_bytes(again))
        self.assertEqual((out / "list.bin").read_bytes(), s1a_run.list_bytes(again))

    def test_the_command(self) -> None:
        tmp = Path(scratch_dirs.mkdtemp(prefix="smcmd33_"))
        for args in ([], ["x.bin", "y"], ["x.bin", "--map"], ["x.bin", "--mop", "y"], ["x.bin", "--map", "y", "z"]):
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_3_judge.py"), *args], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (2, ""), args)
            self.assertTrue(p.stdout.startswith("Judge the result of the run of S3.3"), "what the command takes is said, and nothing is looked for")
            self.assertFalse((tmp / "y").exists())
        for target in (tmp / "nothing.bin", tmp):                           # a file that is not there; a directory
            p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_3_judge.py"), str(target)], capture_output=True, text=True)
            self.assertEqual((p.returncode, p.stderr), (2, ""), target)
            self.assertTrue(p.stdout.startswith("the result cannot be read: "), p.stdout)
        (tmp / "odd.bin").write_bytes(b"\0" * 7)
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_3_judge.py"), str(tmp / "odd.bin")], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout.strip(), p.stderr), (2, "the result is not a whole number of words", ""))
        # a result that is not one of this run on the device — the made-up device's — fails, and no description is written
        rec, u, out, exp, w, p = self.clean()
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_3_judge.py"), str(out / "result.bin"), "--map", str(tmp / "ff_map.json")], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stderr), (1, ""))
        self.assertEqual(json.loads(p.stdout)["verdict"], "FAIL")
        self.assertFalse((tmp / "ff_map.json").exists())

    def test_the_command_writes_the_description_of_a_run_that_passed_and_never_over_a_file(self) -> None:
        rec, u, out, exp, w, p = self.clean()
        tmp = Path(scratch_dirs.mkdtemp(prefix="smmap33_"))
        argv = ["s3_3_judge.py", str(out / "result.bin"), "--map", str(tmp / "ff_map.json")]
        printed: list[str] = []
        with unittest.mock.patch.object(s1a_run, "known_for", lambda stage: KNOWN), unittest.mock.patch("builtins.print", lambda *a: printed.append(" ".join(map(str, a)))):
            self.assertEqual(s3_3_judge.main(argv), 0)
            doc = json.loads((tmp / "ff_map.json").read_text())
            self.assertEqual(s3_3_judge.main(argv), 2, "the file is there now")
            self.assertTrue(printed[-1].startswith("the description cannot be written: "))
            self.assertEqual(s3_3_judge.main(argv[:2]), 0)
        self.assertEqual(json.loads((tmp / "ff_map.json").read_text()), doc, "and it was not written over")
        jsonschema.Draft202012Validator(SCHEMA).validate(doc)
        import hashlib
        self.assertEqual(doc["run"]["result_sha256"], hashlib.sha256((out / "result.bin").read_bytes()).hexdigest())
        self.assertEqual(doc["entries"], verdict(out)["table"])

    # ---- what may come out (section 33)
    def test_outcome_2_a_place_of_s3_2_s_that_follows_no_one_probe(self) -> None:
        """A device on which the place S3.2 took for a probe's shows what two probes hold together: it follows the
        levels, as S3.2 saw, and not the words in which the probes differ."""
        rec, u, out, exp = run33(places=[(80,) + PROBE_PLACES[0][1:]] + PROBE_PLACES[1:])
        v = verdict(out)
        self.assertEqual((rec["verdict"], v["verdict"], v["run"]["went_through"]), ("FAIL", "FAIL", True))
        self.assertTrue(has(v, "7 bit(s) follow a probe; the design has 8 probes"))
        self.assertTrue(has(v, "probe 0 is followed by 0 bit(s)"))
        self.assertTrue(has(v, "1 bit(s) changed between the words of the probes, follow no probe and are not restless"))
        self.assertTrue(has(v, "S3.2's place 0x00000b84 word 20 bit 5 follows no probe here: it is none"))
        self.assertEqual((v["criterion"]["met"], v["criterion"]["probes_followed"], v["table"]), (False, [1, 2, 3, 4, 5, 6, 7], None))
        self.assertEqual(v["finding"]["places_of_s3_2"][0]["says"], {"inverted": False, "by_the_codes": None, "by_one_alone": None, "by_zero_alone": None})
        self.assertEqual([e["far"] + "/%d/%d" % (e["word"], e["bit"]) for e in v["finding"]["none"]], ["0x00000b84/20/5"])
        with self.assertRaisesRegex(ValueError, "no description is written of a run that did not pass"):
            s3_3_judge.the_map(v, KNOWN, "0" * 64)

    def test_outcome_3_two_places_follow_one_probe_and_a_probe_has_none(self) -> None:
        rec, u, out, exp = run33(places=[(1,) + PROBE_PLACES[0][1:]] + PROBE_PLACES[1:])
        v = verdict(out)
        self.assertEqual((v["verdict"], v["criterion"]["follow"], v["criterion"]["probes_followed"], v["table"]), ("FAIL", 8, [1, 2, 3, 4, 5, 6, 7], None))
        self.assertTrue(has(v, "probe 0 is followed by 0 bit(s)"))
        self.assertTrue(has(v, "probe 1 is followed by 2 bit(s): 0x00000b84 word 20 bit 5, 0x00000b85 word 21 bit 5"))
        self.assertFalse(has(v, "bit(s) follow a probe; the design has"), "eight follow: it is which they follow that is wrong")
        self.assertTrue(has(v, "0x00000b84 word 20 bit 5 read 0 as loaded here and 1 in S3.2"), "and the place shows another initial value than S3.2 saw there")

    def test_outcome_4_this_run_and_s3_2_do_not_agree(self) -> None:
        # a bit follows here that S3.2 did not list
        rec, u, out, exp = run33(places=PROBE_PLACES + [(3, 0xB83, 77, 31, 0)])
        v = verdict(out)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "9 bit(s) follow a probe; the design has 8 probes"))
        self.assertTrue(has(v, "probe 3 is followed by 2 bit(s)"))
        self.assertTrue(has(v, "0x00000b83 word 77 bit 31 follows probe 3 here and is no place of S3.2's"))
        self.assertEqual(v["criterion"], {"met": False, "follow": 9, "probes_followed": list(range(8)), "places_are_those_of_s3_2": False, "initial_values_as_loaded": True})
        # a place of S3.2's is untouched here
        rec, u, out, exp = run33(places=PROBE_PLACES[:7])
        v = verdict(out)
        self.assertTrue(has(v, "S3.2's place 0x00000b85 word 27 bit 5 follows no probe here: it is untouched"))
        self.assertTrue(has(v, "7 bit(s) follow a probe"))
        self.assertTrue(has(v, "probe 7 is followed by 0 bit(s)"))
        self.assertEqual(next(e for e in v["finding"]["places_of_s3_2"] if e["word"] == 27)["says"], {"inverted": None, "by_the_codes": None, "by_one_alone": None, "by_zero_alone": None})
        # a place follows in the other sense than S3.2 found, or read otherwise as loaded there
        def other_sense(known: dict) -> dict:
            known["candidates"]["places"][0]["inverted"] = True
            return known

        def other_reading(known: dict) -> dict:
            known["candidates"]["places"][0]["as_loaded"] ^= 1
            return known
        v = self.judged(known=other_sense(json.loads(json.dumps(KNOWN))))
        self.assertEqual([p for p in v["problems"]], ["0x00000b84 word 20 bit 5 follows probe 0 as it is here; S3.2 found it inverted"])
        self.assertEqual(v["criterion"], {"met": False, "follow": 8, "probes_followed": list(range(8)), "places_are_those_of_s3_2": False, "initial_values_as_loaded": True})
        v = self.judged(known=other_reading(json.loads(json.dumps(KNOWN))))
        self.assertEqual(v["problems"], ["0x00000b84 word 20 bit 5 read 1 as loaded here and 0 in S3.2"])
        self.assertEqual((v["verdict"], v["table"]), ("FAIL", None))
        # S3.2 listed a place more, in a frame the run reads
        more = found(PROBE_PLACES + [(0, 0xB83, 3, 3, 0)])
        v = self.judged(known=dict(KNOWN, candidates=more))
        self.assertEqual(v["problems"], ["S3.2's place 0x00000b83 word 3 bit 3 follows no probe here: it is untouched"])
        self.assertEqual((v["criterion"], v["table"]), ({"met": False, "follow": 8, "probes_followed": list(range(8)), "places_are_those_of_s3_2": False, "initial_values_as_loaded": True}, None))
        # or one that lies beyond the frame's last word: no reading of the run is of it
        beyond = found(PROBE_PLACES + [(0, 0xB83, 101, 3, 0)])
        v = self.judged(known=dict(KNOWN, candidates=beyond))
        self.assertEqual(v["problems"], ["S3.2's place 0x00000b83 word 101 bit 3 follows no probe here: it is not read"])
        self.assertEqual(v["finding"]["places_of_s3_2"][0]["says"], None)

    def test_as_many_bits_as_s3_2_found_is_not_enough_one_for_each_probe_is_asked(self) -> None:
        """A device on which seven probes show, and an S3.2 that found those seven: this run and S3.2 agree, every place
        reads its probe's initial value — and the criterion is not met, because a probe has no place."""
        seven = PROBE_PLACES[:7]
        rec, u, out, exp = run33(known=dict(KNOWN, candidates=found(seven)), places=seven)
        v = verdict(out)
        self.assertEqual(v["problems"], ["7 bit(s) follow a probe; the design has 8 probes", "probe 7 is followed by 0 bit(s)"])
        self.assertEqual(v["criterion"], {"met": False, "follow": 7, "probes_followed": list(range(7)), "places_are_those_of_s3_2": True, "initial_values_as_loaded": True})
        self.assertEqual((v["verdict"], v["table"]), ("FAIL", None))

    def test_a_bit_of_no_class_that_is_no_place_fails_the_run_by_itself(self) -> None:
        rec, u, out, exp, w, p = self.clean()
        w = list(w)
        for s in (15, 16):                                                   # both captures of probe 0 one alone, a bit of the third frame that is no one's
            w[at(s, 2, 60)] ^= 1 << 11
        v = self.judged(words=w)
        self.assertEqual(v["problems"], ["1 bit(s) changed between the words of the probes, follow no probe and are not restless"])
        self.assertEqual(v["finding"]["none"], [{"far": "0x00000b85", "word": 60, "bit": 11, "readings": "0" * 15 + "11" + "0" * 36}])
        self.assertEqual(v["criterion"], {"met": False, "follow": 8, "probes_followed": list(range(8)), "places_are_those_of_s3_2": True, "initial_values_as_loaded": True})
        self.assertEqual((v["verdict"], v["table"]), ("FAIL", None))

    def test_outcome_5_a_place_that_did_not_read_its_probe_s_initial_value_as_loaded(self) -> None:
        rec, u, out, exp, w, p = self.clean()
        w = list(w)
        w[at(0, 1, 20)] ^= 1 << 5                                            # probe 0's place, in the reading as loaded
        known = json.loads(json.dumps(KNOWN))
        known["candidates"]["places"][0]["as_loaded"] = 0                    # and S3.2 saw the same
        v = s3_3_judge.judge(w, known, list(p))
        self.assertEqual(v["problems"], ["0x00000b84 word 20 bit 5 follows probe 0 and read 0 as loaded — in its sense 0; the initial value of probe 0 is 1"])
        self.assertEqual(v["criterion"], {"met": False, "follow": 8, "probes_followed": list(range(8)), "places_are_those_of_s3_2": True, "initial_values_as_loaded": False})
        self.assertEqual((v["verdict"], v["table"]), ("FAIL", None))
        self.assertEqual(v["finding"]["follow"][0]["probe"], 0, "the pairing by the 52 captures stands by itself and is reported")
        w = list(self.clean()[4])
        w[at(0, 2, 21)] ^= 1 << 5                                            # an inverted place: probe 1's
        known = json.loads(json.dumps(KNOWN))
        known["candidates"]["places"][4]["as_loaded"] = 0
        v = s3_3_judge.judge(w, known, list(p))
        self.assertEqual(v["problems"], ["0x00000b85 word 21 bit 5 follows probe 1 and read 0 as loaded — in its sense 1; the initial value of probe 1 is 0"])

    def test_outcome_6_a_restless_or_a_changed_bit_in_the_frames(self) -> None:
        # other flip-flops of the design that show in the frames read: listed, and no failure
        others = [(9, 0xB83, 3, 7, 0)] + [(48 + b, 0xB85, 90, b, 0) for b in range(8)] + [(64 + b, 0xB85, 91, b, 1) for b in range(8)]
        rec, u, out, exp = run33(places=PROBE_PLACES + others)
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"], v["criterion"]["met"]), ("PASS", [], True))
        f = v["finding"]
        self.assertEqual(f["bits"], {"untouched": 3 * 101 * 32 - 8 - 1 - 12, "changed": 1, "follows": 5, "follows_inverted": 3, "restless": 12, "none": 0},
                         "the six bits of each count that change at all are restless, every one; the two that never change are untouched")
        self.assertEqual(f["changed"], [{"far": "0x00000b83", "word": 3, "bit": 7, "as_loaded": 0}])
        self.assertEqual(sorted((e["word"], e["bit"]) for e in f["restless"]), [(90, b) for b in range(6)] + [(91, b) for b in range(6)])
        self.assertEqual(next(e["readings"] for e in f["restless"] if (e["word"], e["bit"]) == (90, 0)), "".join(str(s & 1) for s in range(53)))
        self.assertEqual(f["as_loaded_again"], {"states": [49, 50], "bits_that_differ": 2 + (3 + 3) + (3 + 3)},
                         "what is not a probe's does not read as loaded there: the changed bit, and the three ones of each count at 49 and at 50")
        # among the eight it is a failure: one reading of a probe's place, in the second capture of a word, is another
        rec, u, out, exp, w, p = self.clean()
        w = list(w)
        w[at(8, 1, 22)] ^= 1 << 5                                            # probe 2's place, the second capture of code 1 complement
        v = self.judged(words=w)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "S3.2's place 0x00000b84 word 22 bit 5 follows no probe here: it is restless"))
        self.assertTrue(has(v, "probe 2 is followed by 0 bit(s)"))
        self.assertEqual((v["finding"]["bits"]["restless"], v["finding"]["bits"]["none"], v["criterion"]["follow"]), (1, 0, 7))
        w = list(self.clean()[4])
        for s in (7, 8):                                                     # in both captures of that word: it follows nothing and is not restless
            w[at(s, 1, 22)] ^= 1 << 5
        v = self.judged(words=w)
        self.assertTrue(has(v, "S3.2's place 0x00000b84 word 22 bit 5 follows no probe here: it is none"))
        self.assertTrue(has(v, "1 bit(s) changed between the words of the probes, follow no probe and are not restless"))
        self.assertEqual(v["finding"]["places_of_s3_2"][1]["says"], {"inverted": True, "by_the_codes": None, "by_one_alone": 2, "by_zero_alone": 2},
                         "and what it says by itself shows where: the singles name probe 2, the codes name none")

    def test_outcome_7_a_capture_disturbs_the_design(self) -> None:
        for fault, says, status in (("capdisturbs", "the PL block's code is", 0xA00), ("capmoves", "the stopped counter read", 1), ("capuncounted", "the PL block's code is", 0xA00)):
            with self.subTest(fault):
                rec, u, out, exp = run33(fault=fault)
                v = verdict(out)
                self.assertEqual((rec["verdict"], v["verdict"]), ("FAIL", "FAIL"))
                self.assertEqual(int(v["header"]["status"], 16) & 0xF00 if status != 1 else int(v["header"]["status"], 16), status)
                if status != 1:
                    self.assertEqual((v["run"]["went_through"], v["finding"]["frames"], v["criterion"]["met"], v["table"]), (False, 0, False, None), "a run that stopped has no finding")
                else:
                    self.assertTrue(has(v, says))
                    self.assertTrue(has(v, "the counter was held across 0 of 52 capture(s)"))

    def test_outcome_8_where_bit_5_showed_is_recorded_by_state(self) -> None:
        rec, u, out, exp = run33(fault="bit5@7,bit5@8,bit5@30")
        v = verdict(out)
        self.assertEqual((v["verdict"], v["problems"]), ("PASS", []), "recorded and cleared alone; nothing rests on it")
        shown = v["bit_5"]["shown_after_records"]
        self.assertEqual(len(shown), 3)
        self.assertEqual(v["finding"]["bit_5_after_states"], [i - 2 for i in shown], "one read a state: the record after the first two is the state's")
        self.assertEqual(v["finding"]["bit_5_after_states"], sorted(v["finding"]["bit_5_after_states"]))

    def test_outcome_9_an_error_bit_or_done_gone_after_a_capture(self) -> None:
        for fault in ("caperr", "capdrop"):
            rec, u, out, exp = run33(fault=fault)
            v = verdict(out)
            self.assertEqual((rec["verdict"], v["verdict"], v["run"]["went_through"]), ("FAIL", "FAIL", False), fault)
            self.assertNotEqual(int(v["header"]["status"], 16), 1)

    def test_outcome_10_the_reference_frame_reads_otherwise_at_the_end(self) -> None:
        rec, u, out, exp = run33(places=PROBE_PLACES + [(0, 0xB99, 5, 5, 0)])
        v = verdict(out)
        self.assertEqual((rec["verdict"], v["verdict"], int(v["header"]["status"], 16)), ("FAIL", "FAIL", 0x300))
        self.assertTrue(has(v, "the run did not complete: status 0x300"))
        self.assertEqual((v["run"]["went_through"], v["finding"]["frames"]), (False, 0))
        w = list(self.clean()[4])
        w[HDR + (4 + 53 - 1) * 480 + 76 + 101 + 3] ^= 1 << 4                 # the last record: the reference frame read again
        v = self.judged(words=w)
        self.assertEqual(v["reference_frame"], {"same_first_and_last": False, "bits_that_differ": 1})
        self.assertTrue(has(v, "the reference frame, read after the last state, differs from its first reading in 1 bit(s)"))

    def test_a_device_on_which_no_capture_takes_or_only_the_first(self) -> None:
        rec, u, out, exp = run33(fault="capnone")
        v = verdict(out)
        self.assertEqual((v["verdict"], v["finding"]["bits"]["untouched"], v["criterion"]["follow"], v["criterion"]["probes_followed"]), ("FAIL", 3 * 101 * 32, 0, []))
        self.assertEqual(sum(1 for x in v["problems"] if "follows no probe here: it is untouched" in x), 8)
        rec, u, out, exp = run33(fault="caponce")
        v = verdict(out)
        self.assertEqual((v["verdict"], v["finding"]["bits"]["changed"], v["criterion"]["follow"]), ("FAIL", 4, 0),
                         "the first capture found the probes all zero: the four whose initial value is one changed, and stayed")
        self.assertEqual(sum(1 for x in v["problems"] if "follows no probe here: it is changed" in x), 4)

    # ---- CTL0
    def test_ctl0_is_held_to_itself_and_to_the_runs_of_s3_2(self) -> None:
        rec, u, out, exp = run33(fault="capctl0")
        self.assertTrue(has(verdict(out), "CTL0 does not read the same before and after"))
        v = self.judged(known=dict(KNOWN, ctl0_in_s3_2="0x00000401"))
        self.assertEqual(v["problems"], ["CTL0 reads ['0x00000501']; in the runs of S3.2, in which the places read over here were found, it read 0x00000401"])
        for name, known in (("not given", {k: x for k, x in KNOWN.items() if k != "ctl0_in_s3_2"}), ("a number", dict(KNOWN, ctl0_in_s3_2=0x501))):
            with self.subTest(name):
                v = self.judged(known=known)
                self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["what CTL0 read in the runs of S3.2 was not given: the run cannot be held to it"]))

    # ---- the lists and what is known
    def test_lists_and_words_that_are_not_the_plan_s(self) -> None:
        rec, u, out, exp, w, p = self.clean()
        w, p = list(w), list(p)
        p[19] |= 1 << 0x14
        w[32 + 19] |= 1 << 0x14
        self.assertTrue(has(self.judged(words=w, plan=p), "the run's word of what it may write is 0x01111000; the plan's lists write 0x01011000"))
        # S3.2's places in another read than the run made: the list of reads is not the plan's, and there is no finding
        elsewhere = found([(k, 0xB8A, 20 + k, 5, 0) for k in range(8)])
        v = self.judged(known=dict(KNOWN, candidates=elsewhere))
        self.assertTrue(has(v, "the list of reads is not the one the plan makes"))
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["finding"]["frames"], v["criterion"]["met"], v["table"]), ("FAIL", False, 0, False, None))

        def swapped(exp: dict) -> dict:                                     # a list that goes through: two words of the probes in each other's place
            acc = [int(x, 16) for x in exp["acc"]]
            for i in range(0, len(acc), 2):
                if acc[i] & ~3 == PROBES and acc[i + 1] in (0x01, 0x02):
                    acc[i + 1] ^= 0x03
            return dict(exp, acc=[f"{x:08x}" for x in acc])
        rec, u, out, exp = run33(change=swapped)
        v = verdict(out)
        self.assertEqual((int(v["header"]["status"], 16), v["run"]["went_through"]), (1, True))
        self.assertTrue(has(v, "the list of accesses is not the one the plan makes for this run"))
        self.assertTrue(has(v, "the log has 52 capture(s) at"))
        self.assertTrue(has(v, "S3.2's place 0x00000b84 word 20 bit 5 follows no probe here: it is none"), "what the probes held is taken from the plan: a run that held otherwise does not follow it")
        self.assertEqual(v["verdict"], "FAIL")

    def test_what_is_known_must_be_this_design_s_record_the_census_and_what_s3_2_found(self) -> None:
        for name, known, says in (("no probes", {k: x for k, x in KNOWN.items() if k != "probes"}, "the design's registers and the probes' initial values were not given"),
                                  ("a probe that is nothing", dict(KNOWN, probes=dict(DESIGN["probes"], cells=dict(DESIGN["probes"]["cells"], **{"0": None}))),
                                   "the design's record is not one of a design with eight probes behind these registers: ValueError"),
                                  ("registers that are a list", dict(KNOWN, registers=list(DESIGN["registers"])), "the design's record is not one of a design with eight probes"),
                                  ("no census", {k: x for k, x in KNOWN.items() if k != "census"}, "the census was not given"),
                                  ("nothing of S3.2", {k: x for k, x in KNOWN.items() if k != "candidates"}, "no plan can be made for the run: what S3.2 found is not given as its chain writes it"),
                                  ("what S3.2 found, of another design", dict(KNOWN, candidates=found(PROBE_PLACES, design="s2b")), "no plan can be made for the run: what S3.2 found"),
                                  ("`true`", True, "the census was not given"), ("nothing", None, "the census was not given")):
            with self.subTest(name):
                v = self.judged(known=known)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(has(v, says), v["problems"][:4])
                self.assertEqual((v["finding"]["frames"], v["criterion"]["met"], v["table"]), (0, False, None))

    def test_a_run_that_stopped_has_no_finding_and_is_not_held_to_what_a_whole_run_shows(self) -> None:
        rec, u, out, exp = run33(fault="probesinit")
        v = verdict(out)
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["finding"]["frames"], v["pl"]["states_gone_through"]), ("FAIL", False, 0, 0))
        self.assertEqual([p for p in v["problems"] if "the step makes" in p or "held across" in p or "not seen to run" in p or "was not read cleanly both" in p
                          or "follow" in p or "in the runs of S3.2" in p], [])
        self.assertEqual((v["criterion"], v["table"]), ({"met": False, "follow": None, "probes_followed": None, "places_are_those_of_s3_2": None, "initial_values_as_loaded": None}, None))

    def test_no_run_passes_whose_criterion_is_not_met(self) -> None:
        """A run passes where nothing is said against it, and the criterion says against a run point by point — where
        it is asked. That it was asked at all is held here: were the finding ever passed over (as it was for states
        that made no words, review, section 36), the run fails of that by itself."""
        v = self.judged()
        self.assertEqual((v["verdict"], v["criterion"]["met"], v["problems"]), ("PASS", True, []))
        with unittest.mock.patch.object(s3_3_judge, "captured_words", lambda states: []):
            v = self.judged()
        self.assertEqual((v["run"]["went_through"], v["finding"]["frames"], v["criterion"]["met"], v["table"]), (True, 0, False, None))
        self.assertEqual((v["verdict"], v["problems"]), ("FAIL", ["the criterion is not met, and nothing above says why: the run shows nothing"]))
        with self.assertRaisesRegex(ValueError, "no description is written of a run that did not pass"):
            s3_3_judge.the_map(v, KNOWN, "0" * 64)
        # where something is said already, it is not said over
        rec, u, out, exp = run33(fault="probesinit")
        self.assertFalse(has(verdict(out), "the criterion is not met, and nothing above says why"))
        rec, u, out, exp = run33(places=PROBE_PLACES[:7] + [(7, 0xB85, 27, 5, 1)], known=dict(KNOWN, candidates=found(PROBE_PLACES)))
        v = verdict(out)
        self.assertEqual((v["verdict"], v["criterion"]["met"]), ("FAIL", False))
        self.assertFalse(has(v, "the criterion is not met, and nothing above says why"))

    def test_what_a_run_that_went_through_is_held_to(self) -> None:
        rec, u, out, exp = run33(fault="countstuck")                         # a counter that does not go on with the stop clear
        v = verdict(out)
        self.assertEqual(int(v["header"]["status"], 16), 1)
        self.assertEqual(sum(1 for x in v["problems"] if "twice with the stop clear" in x), 2)

        def never_started_again(exp: dict) -> dict:                         # a list that goes through and never clears the stop: the counter is read there instead
            acc = [int(x, 16) for x in exp["acc"]]
            last = max(i for i in range(0, len(acc), 2) if acc[i] == (STOP | st.A_WRITE))
            acc[last:last + 2] = [0x08 | st.A_READ, 0]
            return dict(exp, acc=[f"{x:08x}" for x in acc])
        rec, u, out, exp = run33(change=never_started_again)
        v = verdict(out)
        self.assertEqual((int(v["header"]["status"], 16), v["run"]["went_through"]), (1, True))
        self.assertTrue(has(v, "the counter was not seen to run before the stop and again after it"))
        # a capture whose log says the probes were read last before it
        rec, u, out, exp, w, p = self.clean()
        w = list(w)
        first = next(i for i in range(482) if w[80 + 2 * i] == (PL | CAPTURE | 1))
        self.assertEqual(w[80 + 2 * (first - 1)], PL | 0x08)
        w[80 + 2 * (first - 1)] = PL | PROBES
        w[80 + 2 * (first - 1) + 1] = 0
        self.assertTrue(has(self.judged(words=w), f"PL access {first}: the last read before the capture was not of the counter"))
        self.assertIs(s3_3_judge.the_log, s3_1c_judge.the_log)
        self.assertEqual(COUNTS, 0x1C)


if __name__ == "__main__":
    unittest.main()
