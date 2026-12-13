"""S4.4e, round 2, the run on the second frame, on the host — docs/s4_plan.md, sections 68 and 69.

One run of four writes under s2a with the RAM as loaded: two streams whose second frame has one cell of the RAM
turned over, then the same cell turned over and back as the first frame of its stream. What is tested here: the
lists (host/s4_4es_states.py); the judge (host/s4_4es_judge.py) over what the twin gives — it gives either answer,
the last frame of a stream not written by default and written with the fault `wpad` — and over results changed
afterwards; and the run through the run script."""
from __future__ import annotations

import contextlib
import io
import json
import os
import struct
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "host")]
os.environ.setdefault("SELFMAP_NO_BOARD", "1")
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_4es_judge as JS  # noqa: E402
import s4_4es_states as sts  # noqa: E402
import s4_block2 as b2  # noqa: E402
import s4_judge  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s4 as T  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
import test_s4_host as H  # noqa: E402
from test_prober_s2_3 import DESIGN  # noqa: E402
from test_prober_s4 import F  # noqa: E402
from test_s4_host import CELLS, CENSUS, RAM_MAP, SRL_MAP, has, once  # noqa: E402

WRITTEN = "wpad@1,wpad@2"                              # the twin with the last frame of the first two streams written too


def plan() -> dict:
    return sts.plan(DESIGN, CENSUS, RAM_MAP, SRL_MAP)


def known(**over) -> dict:
    return H.known(st.UP, **over)


def twin(fault: str = "", bit5: bool = True, **more) -> tuple[dict, T.Run]:
    p = plan()
    return p, T.Run("x", fault=fault, entries=p["entries"], wblk=p["wblk"], reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=bit5, **more)


def judged(p: dict, r: T.Run, kn: dict | None = None, words=None, plan_words=None) -> dict:
    return JS.judge(r.words if words is None else words, known() if kn is None else kn, H.planned(p, r) if plan_words is None else plan_words)


def clean(fault: str = "") -> tuple[dict, T.Run, dict]:
    def make():
        p, r = twin(fault)
        return p, r, judged(p, r)
    return once(("clean 4.4e second frame", fault), make)


def tampered(change, fault: str = "") -> dict:
    p, r, _ = clean(fault)
    words = list(r.words)
    change(words, r)
    return judged(p, r, words=words)


def said(v: dict) -> tuple:
    run = v["run"]
    return v["verdict"], run["the_second_frame_of_a_stream_is"], run["as_said"], run["bit_5_as_said"]


class TheLists(unittest.TestCase):
    def setUp(self) -> None:
        H9.prepared()

    def test_the_run_over_the_stored_maps(self):
        design, census = json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
        ram_map, srl_map = json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text())
        p = sts.plan(design, census, ram_map, srl_map)
        w, cell = p["write"], p["write"]["cell"]
        self.assertEqual((f"{w['first']:#010x}", f"{w['after']:#010x}", f"{w['third']:#010x}"), ("0x00401220", "0x00401221", "0x00401222"))
        self.assertEqual((cell["cell"], cell["memory"], cell["ram_address"], cell["word"], cell["bit"], cell["inverted"], cell["bit_before"]), (9, 0, 9, 62, 31, False, 0))
        self.assertEqual((w["flip_in_the_second_frame"], w["flip_in_the_first_frame"]), ((101 + 62) << 8 | 31, 62 << 8 | 31))
        self.assertEqual(cell["cell"], min(e["cell"] for e in ram_map["entries"] if e["address"].startswith("0x00401221/")), "S4.2's rule: the lowest number in that frame")
        self.assertEqual((sts.SET, sts.STATES, sts.WRITES, sts.SECOND, sts.FIRST, [s["write"] for s in p["states"]]),
                         ("s4_4es", ("before", "the question", "again", "the check", "back"), 4, (0, 1), (2, 3), [None, 0, 1, 2, 3]))
        self.assertEqual((p["writes"], len(p["states"]), len(p["reads"]), sum(n for _, n in p["reads"]), p["records"], p["result_words"], len(p["wblk"]), p["may_write"]),
                         (4, 5, 24, 72, 152, 78502, 52, 0x00101000))
        self.assertEqual((len(p["log"]), JS.LOG_ACCESSES, JS.HDR, p["hdr"]), (2731, 2731, 80 + 2 * 2731, 80 + 2 * 2731))
        self.assertGreaterEqual(JS.MAX_RECORDS, p["records"])
        self.assertEqual(p["reads"], st.reads(st.UP, census, ram_map, srl_map), "the list of reads is S4.2's")
        # the block: two addresses; the cell's bit may be flipped in the second frame of the first and in the first frame of the second; it may be named at the first
        block, why = b2.read(p["wblk"])
        mask = 1 << 31
        self.assertEqual((why, block["fars"], block["places"], block["named"]), (None, [0x00401220, 0x00401221], [(0x00401220, 163, mask), (0x00401221, 62, mask)], [(0x00401220, 163, mask)]))
        self.assertEqual((block["entries"], block["names"]), ([(0x00401220, 163 << 8 | 31)] * 2 + [(0x00401221, 62 << 8 | 31)] * 2, [(163 << 8 | 31,)] * 2 + [()] * 2))
        self.assertEqual((p["write_list"], p["names"]), (block["entries"], block["names"]))
        # the set of the build is this plan, and the run script has it under its own name
        exp = json.loads(s1a_run.STAGES["s4_4es"]["expected"].read_text())
        par = [int(x, 16) for x in exp["params"]]
        self.assertEqual((par[2], par[7], par[16], par[18], par[19], par[20], par[s1a_run.P_COR1]), (10, 5, 24, len(p["entries"]), p["may_write"], 4, 0))
        self.assertEqual(([int(x, 16) for x in exp["list"]], [int(x, 16) for x in exp["acc"]], [int(x, 16) for x in exp["wblk"]]),
                         (s2_2_shares.list_words(p["reads"]), p["acc"], p["wblk"]))
        self.assertEqual((exp["records"], exp["result_words"], exp["image_sha256"], exp["image_bytes"], exp["pl_design"]["card_name"]), (152, 78502, T.IMAGE_SHA256, T.IMAGE_BYTES, "s2a.bit"))
        self.assertEqual(exp["console"], ["SM10 start", "SM10 end status=00000001 records=00000098 anomalies=00000000 words=000132a6"])
        self.assertEqual(exp["stage"], "S4.4e, round 2, the second frame: the RAM as loaded; two streams at 0x00401220 whose second frame, 0x00401221, has word 62 bit 31 "
                                       "(cell 9) turned over; then the same bit turned over and back by two streams at 0x00401221")
        m = s1a_run.STAGES["s4_4es"]
        self.assertIs(m["judge"], JS)
        self.assertEqual((m["s4"], m["second_frame"], m["s4_0"], m["census"], JS.KIND, JS.SAID, JS.STAGE, JS.REC), ("the second frame", True, s1a_run.S4_0_VERDICT, s2_2_shares.CENSUS,
                                                                                                                 "the second frame", "not_written", 10, 480))
        kn = s1a_run.known_for("s4_4es")
        self.assertEqual((len(kn["frames_of_s2_3_state_0"]), kn["cor1_in_s4_0"], sorted(kn["registers_under_s2a"]), "frames_uniform" in kn),
                         (len(s1a_run.known_for("s4_2a")["frames_of_s2_3_state_0"]), "0x00000000", ["COR0", "CTL0", "IDCODE", "STAT"], False))
        self.assertEqual(kn["frames_of_s2_3_state_0"], s1a_run.known_for("s4_2a")["frames_of_s2_3_state_0"])

    def test_the_list_of_accesses(self):
        p = plan()
        reg = st9.registers(DESIGN)
        ram = [(k, v) for k, a, v in p["entries"] if a == reg["RAM_DATA"]]
        marks = [v for k, a, v in p["entries"] if k == st.A_MARK]
        self.assertEqual(marks, [0, 1, st.mark_write(0)[2], 0, 1, st.mark_write(1)[2], 0, 1, st.mark_write(2)[2], 0, 1, st.mark_write(3)[2], 0, 1])
        # the sets of readings of the RAM: two in the first state and the one before write 0 are held to what the design loads; every one after a write is recorded
        sets = [ram[i:i + 64] for i in range(0, len(ram), 64)]
        self.assertEqual((len(ram), len(sets)), (64 * 14, 14))
        self.assertEqual([{k for k, _ in s} for s in sets], [{st.A_EXPECT}] * 3 + [{st.A_READ}] * 11)
        self.assertEqual({v for s in sets for _, v in s}, {0})
        self.assertEqual({k for k, a, v in p["entries"] if a in (reg["SRL_DATA"], reg["WRITES"])}, {st.A_EXPECT}, "the registers' outputs and the count are held throughout")
        self.assertEqual({v for k, a, v in p["entries"] if a == reg["WRITES"]}, {0})
        self.assertEqual((st.n_writes(p["entries"]), p["may_write"], st9.may_write(p["entries"], DESIGN)), (4, 0x00101000, 0x00101000), "nothing of the design is written but the two addresses")

    def test_the_run_over_the_made_up_device(self):
        p = plan()
        w = p["write"]
        self.assertEqual((w["first"], w["after"], w["third"], w["cell"]["cell"], w["cell"]["word"], w["cell"]["bit"]), (F, F + 1, F + 2, 1, 43, 19))
        self.assertEqual(sts.the_cell(CENSUS, RAM_MAP), st.the_cell(st.UP, RAM_MAP, F + 1))

    def test_what_is_refused(self):
        two = {"entries": [e for e in RAM_MAP["entries"] if int(e["address"].split("/")[0], 16) < F + 2]}     # cells in two frames only: the frame after the second has none
        with self.assertRaises(ValueError) as e:
            sts.frames_of_the_run(CENSUS, two)
        self.assertIn(f"the address the census has after {F + 1:#010x} is no frame in which S2.3 found cells of the RAM", str(e.exception))
        with self.assertRaises(ValueError):
            sts.plan(DESIGN, CENSUS, two, SRL_MAP)
        with self.assertRaises(ValueError):
            sts.plan(DESIGN, CENSUS, {"entries": []}, SRL_MAP)
        lay = s2_2_shares.layout(CENSUS)                    # the frame after the first is one after which the register stands still: there is no third
        still = next(far for far in lay["block0"] if s2_2_shares.register_after(lay, far, 0) == far)
        at_the_end = {"entries": [{"address": f"{still - 1:#010x}/10/0", "cell": 0, "inverted": False}, {"address": f"{still:#010x}/10/0", "cell": 1, "inverted": False}]}
        with self.assertRaisesRegex(ValueError, f"the address the census has after {still:#010x} is no frame in which S2.3 found cells of the RAM"):
            sts.frames_of_the_run(CENSUS, at_the_end)
        # a cell whose place reads it inverted: over a cell that holds zero the bit reads one
        inverted = {"entries": [dict(e, inverted=True) if e["cell"] == plan()["write"]["cell"]["cell"] else e for e in RAM_MAP["entries"]]}
        self.assertEqual((plan()["write"]["cell"]["bit_before"], sts.plan(DESIGN, CENSUS, inverted, SRL_MAP)["write"]["cell"]["bit_before"]), (0, 1))
        real_max = st.RESULT_MAX_WORDS                       # a result that would not fit its area
        words = plan()["result_words"]
        try:
            st.RESULT_MAX_WORDS = words
            self.assertEqual(plan()["result_words"], words, "one that just fits is planned")
            st.RESULT_MAX_WORDS = words - 1
            with self.assertRaisesRegex(ValueError, f"the result would have {words} words; its area holds {words - 1}"):
                plan()
        finally:
            st.RESULT_MAX_WORDS = real_max
        real_first = sts.FIRST                               # a write list that is not as long as the list of accesses asks
        sts.FIRST = (2,)
        try:
            with self.assertRaisesRegex(ValueError, "the list of accesses has 4 writes and the write list 3"):
                sts.plan(DESIGN, CENSUS, RAM_MAP, SRL_MAP)
        finally:
            sts.FIRST = real_first


class OnTheTwin(unittest.TestCase):
    def test_the_last_frame_of_a_stream_is_not_written(self):
        p, r, v = clean()
        run = v["run"]
        self.assertEqual((r.status, r.violations, len(r.written), said(v), v["problems"]), (1, [], 4, ("PASS", "not_written", True, True), []))
        self.assertEqual((run["round"], run["part"], run["said_beforehand"], run["went_through"], run["address"], run["address_after"], run["address_after_that"]),
                         (2, "the second frame", "not_written", True, f"{F:#010x}", f"{F + 1:#010x}", f"{F + 2:#010x}"))
        nothing = {"reading_c": "as before", "cells_the_design_read_otherwise": [], "bits_of_the_frames_other_than_in_the_first_state": [], "how_many_bits_of_the_frames": 0}
        self.assertEqual(run["seen"], {"write_0": nothing, "write_1": nothing})
        self.assertEqual((v["write_block"]["form"], [len(w["names"]) for w in v["writes"]], [w["c_is_what_was_sent"] for w in v["writes"]],
                          [w["c_is_what_was_sent_but_for_bits_named"] for w in v["writes"]]), (2, [1, 1, 0, 0], [False, False, True, True], [True] * 4))
        self.assertEqual([(w["flip"]["word"], w["flip"]["bit"]) for w in v["writes"]], [(101 + 43, 19)] * 2 + [(43, 19)] * 2)
        named = {"frame": "the one after it", "word": 43, "bit": 19}
        self.assertEqual([w["names"] for w in v["writes"]], [[named]] * 2 + [[]] * 2)
        self.assertEqual([w.get("c_differs") for w in v["writes"]], [[dict(named, named=True)]] * 2 + [None] * 2)
        self.assertEqual([w.get("c_differs_in_bits_not_named") for w in v["writes"]], [0, 0, None, None])
        wb = v["write_block"]
        self.assertEqual((wb["places_that_may_be_named"], wb["places"], wb["words"][:39]), (1, 2, "counted over the two frames of a stream"))
        self.assertEqual([w.get("names") for w in wb["writes"]], [[{"word": 144, "bit": 19}]] * 2 + [[]] * 2)
        self.assertEqual([w["flip"] for w in wb["writes"]], [{"word": 144, "bit": 19}] * 2 + [{"word": 43, "bit": 19}] * 2)
        self.assertEqual([f["bits_other_than_in_the_first_state"] for f in v["frames"]["states"]], [0, 0, 0, 1, 0], "the frames are other than the first state's after write 2 only, in one bit")
        self.assertEqual(v["frames"]["states"][3]["listed"], [{"frame": f"{F + 1:#010x}", "word": 43, "bit": 19, "the_bit_turned_over": True}])

    def test_the_last_frame_of_a_stream_is_written(self):
        for fault in (WRITTEN, WRITTEN + ",wpad@3,wpad@4"):
            p, r, v = clean(fault)
            run = v["run"]
            self.assertEqual((r.status, r.violations, said(v), v["problems"]), (1, [], ("PASS", "written", False, True), []), fault)
            self.assertEqual(run["seen"]["write_0"], {"reading_c": "as sent", "cells_the_design_read_otherwise": [1], "bits_of_the_frames_other_than_in_the_first_state":
                                                      [{"frame": f"{F + 1:#010x}", "word": 43, "bit": 19}], "how_many_bits_of_the_frames": 1})
            self.assertEqual(run["seen"]["write_1"], {"reading_c": "as sent", "cells_the_design_read_otherwise": [], "bits_of_the_frames_other_than_in_the_first_state": [],
                                                      "how_many_bits_of_the_frames": 0})
            self.assertEqual(([w["c_is_what_was_sent"] for w in v["writes"]], [f["bits_other_than_in_the_first_state"] for f in v["frames"]["states"]]), ([True] * 4, [0, 1, 0, 1, 0]))
        self.assertGreater(len(clean(WRITTEN)[2]["bit_5"]["said_to_show_after_records"]), len(clean()[2]["bit_5"]["said_to_show_after_records"]),
                           "what is said of bit 5 follows what the run showed")

    def test_neither_answer_is_not_a_pass(self):
        for fault, lines in (("wpad@1", ["write 2: the bit at the cell's place reads 1 before it; after writes 0 and 1 it is to read as loaded, 0"]),
                             ("wpad@2", ["write 2: the bit at the cell's place reads 1 before it; after writes 0 and 1 it is to read as loaded, 0"]),
                             ("wstray@1", ["writes 0 and 1 show neither of the two answers (docs/s4_plan.md, section 68): reading C was as before and then as before"])):
            p, r, v = clean(fault)
            self.assertEqual((r.status, v["verdict"], v["run"]["the_second_frame_of_a_stream_is"], v["run"]["as_said"]), (1, "FAIL", "neither", False), fault)
            for line in lines:
                self.assertTrue(has(v, line), (fault, line))
            self.assertTrue(has(v, "writes 0 and 1 show neither of the two answers"), fault)
        seen = clean("wpad@1")[2]["run"]["seen"]
        self.assertEqual((seen["write_0"]["reading_c"], seen["write_0"]["cells_the_design_read_otherwise"], seen["write_1"]["reading_c"], seen["write_1"]["cells_the_design_read_otherwise"]),
                         ("as sent", [1], "as before", [1]), "kept at the first, not at the second: the cell stays turned")

    def test_a_bit_no_write_names_ends_the_run(self):
        for fault, at_write in (("wother@1", 0), ("wnext@2", 1), ("wnext@3", 2), ("wignored@3", 2), ("wother@4", 3)):
            p, r, v = clean(fault)
            self.assertEqual((r.status, v["verdict"], len(r.written)), (0xB42, "FAIL", at_write + 1), fault)
            self.assertTrue(has(v, "the run did not complete: status 0xb42 (reading C was not what was sent)"), fault)
            self.assertEqual(v["run"]["the_second_frame_of_a_stream_is"], None if at_write < 2 else "not_written", "the answer is of writes 0 and 1, where both were made whole")

    def test_the_check_is_held_as_s4_3_holds_a_write_of_a_cell(self):
        p, r, v = clean("wdeaf@3")                        # the frame holds the bit and the cell does not follow
        self.assertEqual((r.status, v["verdict"], v["run"]["the_second_frame_of_a_stream_is"]), (1, "FAIL", "not_written"))
        self.assertTrue(has(v, "after write 2 — the cell turned over as the first frame of its stream — the design and the frames are not as S4.3 had them: the design read cell(s) [] "
                               "otherwise than loaded, and 1 bit(s) of the frames are other than in the first state"))

    def test_bit_5_not_as_said_is_set_down_and_the_run_passes(self):
        p, r = twin(bit5=False)
        v = judged(p, r)
        self.assertEqual(said(v), ("PASS", "not_written", True, False))
        self.assertEqual((v["bit_5"]["shown_after_records"], len(v["bit_5"]["not_shown_where_it_was_said"]) > 0), ([], True))


class NotTheStepsOwn(unittest.TestCase):
    def test_lists_or_a_block_that_are_not_the_step_s(self):
        p, r, _ = clean()
        acc = list(p["acc"]); acc[11] ^= 1                # an entry of the list other than the step's
        v = judged(p, r, plan_words=list(r.params) + s2_2_shares.list_words(p["reads"]) + acc + p["wblk"])
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this run"))
        up = H.plan(st.UP)                                # and S4.2's whole list, which has another length: the stage's judge cannot read the plan
        self.assertEqual(judged(p, r, plan_words=list(r.params) + s2_2_shares.list_words(p["reads"]) + up["acc"] + p["wblk"])["verdict"], "INVALID")
        # a block that is another: one the stage's judge can read is not the step's; one it cannot read — a name or a flip no place of it allows — is no block
        for change, verdict, why in ((lambda w: w.__setitem__(34, b2.NAME_NONE), "FAIL", "the names of write 0 taken out"),
                                     (lambda w: w.__setitem__(44, w[34] - (101 << 8)), "INVALID", "a name at write 2, which no place lists"),
                                     (lambda w: w.__setitem__(8, w[8] | b2.WP_NAMED), "INVALID", "the place of the flip made one for names")):
            words = list(p["wblk"]); change(words)
            v = judged(p, r, plan_words=list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + words)
            self.assertEqual(v["verdict"], verdict, why)
            if verdict == "FAIL":
                self.assertTrue(has(v, "the write block is not the one the step has for this run: two addresses, the cell's bit in the second frame of the first and in the "), why)
        v = judged(p, r, plan_words=list(r.params) + s2_2_shares.list_words(p["reads"][:-1]) + p["acc"] + p["wblk"])
        self.assertEqual(v["verdict"], "INVALID", "a list of reads that is one short: the plan has not the words the block of parameters counts")
        other = [(far + 1, n) for far, n in p["reads"][:1]] + p["reads"][1:]
        v = judged(p, r, plan_words=list(r.params) + s2_2_shares.list_words(other) + p["acc"] + p["wblk"])
        self.assertTrue(has(v, "the list of reads is not the one the step has for this run"))

    def test_a_run_of_three_writes_and_a_run_that_may_write_more(self):
        p, _, _ = clean()
        saved = sts.STATES, sts.FIRST, sts.WRITES            # the plan as it would be without the last state and its write
        sts.STATES, sts.FIRST, sts.WRITES = sts.STATES[:-1], (2,), 3
        try:
            p3 = sts.plan(DESIGN, CENSUS, RAM_MAP, SRL_MAP)
        finally:
            sts.STATES, sts.FIRST, sts.WRITES = saved
        r3 = T.Run("x", entries=p3["entries"], wblk=p3["wblk"], reads=p3["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=True)
        v = judged(p3, r3)
        self.assertEqual((r3.words[2], v["verdict"], v["problems"][-1], v["run"]["went_through"]), (1, "FAIL", "the run makes 3 write(s); the step makes 4", False))
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this run"))
        reg = st9.registers(DESIGN)                          # a write of the RAM by user logic, of what the cell holds
        entries = list(p["entries"])
        entries.insert(32, (st.A_WRITE, reg["RAM_DATA"], st9.base()[0]))
        more = st9.may_write(entries, DESIGN)
        r4 = T.Run("x", entries=entries, wblk=p["wblk"], reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=True, w19=more)
        v = judged(p, r4, plan_words=list(r4.params) + s2_2_shares.list_words(p["reads"]) + st9.acc_words(entries, DESIGN) + p["wblk"])
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, f"the run's word of what it may write is {more:#010x}; the step writes {p['may_write']:#010x}"), v["problems"][:5])
        self.assertTrue(has(v, "PL access 33: a write to 0x40000010, which the run on the second frame does not make"))

    def test_the_registers_and_the_words_the_run_was_given(self):
        p, r, _ = clean()
        for kn, lines in ((dict(registers_under_s2a=dict(H.UNDER, COR0="0x00000001")), [f"COR0 reads {H.UNDER['COR0']}; under this design S3.0 read 0x00000001"]),
                          (dict(registers_under_s2a=dict(H.UNDER, IDCODE="0x03722093")), ["IDCODE reads 0x13722093; under this design S3.0 read 0x03722093"]),
                          (dict(registers_under_s2a=dict(H.UNDER, IDCODE="0x13722094")), ["IDCODE reads 0x13722093; under this design S3.0 read 0x13722094",
                                                                                         "the IDCODE word the run was given is 03722093; what S3.0 read, without its four highest bits, is 03722094"]),
                          (dict(registers_under_s2a=dict(H.UNDER, CTL0="0x00000500")), ["CTL0 reads 0x00000501; under this design S3.0 read 0x00000500",
                                                                                       "the CTL0 word the run was given is 00000501; S3.0 read 0x00000500"]),
                          (dict(registers_under_s2a=dict(H.UNDER, STAT=None)), ["what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given: the registers cannot be held to it"]),
                          (dict(cor1_in_s4_0="0xf0000001"), ["the COR1 word the run was given is f0000000; S4.0 read 0xf0000001", "COR1 reads 0xf0000000; S4.0 read 0xf0000001"]),
                          (dict(cor1_in_s4_0="0xf0000100"), ["the COR1 word the run was given is f0000000; S4.0 read 0xf0000100",
                                                             "COR1 as S4.0 read it has RBCRC_EN set: no run that writes is made under it (docs/s4_plan.md, section 5)",
                                                             "COR1 reads 0xf0000000; S4.0 read 0xf0000100"])):
            v = judged(p, r, kn=known(**kn))
            self.assertEqual((v["verdict"], v["problems"]), ("FAIL", lines), kn)
        self.assertEqual(judged(p, r)["registers_held_to"], dict({k: H.UNDER[k] for k in ("IDCODE", "CTL0", "STAT", "COR0")}, COR1=H.COR1))
        self.assertNotIn("COR1", judged(p, r, kn=known(cor1_in_s4_0=None))["registers_held_to"])

    def test_a_write_list_that_is_not_the_step_s(self):
        """Runs made with a block the step does not have: the writes in another order, and the cell's bit turned over
        in the first frame of the streams at the first address. Each write is held to the one the step has in its place."""
        p, _, _ = clean()
        first, after, cell = p["write"]["first"], p["write"]["after"], p["write"]["cell"]
        in_first, in_second, mask = b2.bit_of(cell["word"], cell["bit"]), b2.bit_of(b2.second(cell["word"]), cell["bit"]), 1 << cell["bit"]
        flip_1, flip_2 = {"word": cell["word"], "bit": cell["bit"]}, {"word": b2.second(cell["word"]), "bit": cell["bit"]}
        other_order = b2.write_block([first, after], [(first, b2.second(cell["word"]), mask), (after, cell["word"], mask)], [(first, b2.second(cell["word"]), mask)],
                                     [(after, in_first, ())] * 2 + [(first, in_second, (in_second,))] * 2)
        other_frame = b2.write_block([first, after], [(first, cell["word"], mask), (after, cell["word"], mask)], [], [(first, in_first, ())] * 2 + [(after, in_first, ())] * 2)
        # every write at the second address, the first two with the flip the step has for them — in the second frame of their stream, which is then the third frame
        other_address = b2.write_block([after], [(after, b2.second(cell["word"]), mask), (after, cell["word"], mask)], [(after, b2.second(cell["word"]), mask)],
                                       [(after, in_second, (in_second,))] * 2 + [(after, in_first, ())] * 2)
        for block, lines in ((other_order, [f"write 0 is at {after:#010x} and turns over {flip_1}; the step has no such write there",
                                            f"write 1 is at {after:#010x} and turns over {flip_1}; the step has no such write there",
                                            f"write 2 is at {first:#010x} and turns over {flip_2}; the step has no such write there",
                                            f"write 3 is at {first:#010x} and turns over {flip_2}; the step has no such write there"]),
                             (other_frame, [f"write 0 is at {first:#010x} and turns over {flip_1}; the step has no such write there",
                                            f"write 1 is at {first:#010x} and turns over {flip_1}; the step has no such write there"]),
                             (other_address, [f"write 0 is at {after:#010x} and turns over {flip_2}; the step has no such write there",
                                              f"write 1 is at {after:#010x} and turns over {flip_2}; the step has no such write there"])):
            r = T.Run("x", entries=p["entries"], wblk=block, reads=p["reads"], cells=CELLS, srl_cells=H.srl_cells(), bit5=True)
            v = judged(p, r, plan_words=list(r.params) + s2_2_shares.list_words(p["reads"]) + p["acc"] + block)
            self.assertEqual((r.words[2], v["verdict"], [x for x in v["problems"] if x.startswith("write ")]), (1, "FAIL", lines))
            self.assertTrue(has(v, "the write block is not the one the step has for this run: two addresses"))

    def test_a_plan_that_cannot_be_made(self):
        p, r, _ = clean()
        v = judged(p, r, kn=known(ram_map={"entries": []}))
        self.assertEqual((v["verdict"], v["run"]["went_through"], v["run"]["cell"], v["run"]["the_second_frame_of_a_stream_is"]), ("FAIL", False, None, None))
        self.assertTrue(has(v, "the plan of the step cannot be made from what was given: ValueError: "), v["problems"][:3])
        self.assertFalse(has(v, "the design's record, the census, or what S2.3 and S2.4 stored was not given"))

    def test_the_judge_s_own_command(self):
        """`s4_4es_judge.py <result.bin>`: here with the made-up device's set in the place of the board's."""
        d = Path(scratch_dirs.mkdtemp(prefix="smj44es_"))
        p, r, _ = clean()
        _, stopped = twin("wother@1")
        (d / "result.bin").write_bytes(struct.pack("<%dI" % len(r.words), *r.words))
        (d / "stopped.bin").write_bytes(struct.pack("<%dI" % len(stopped.words), *stopped.words))
        (d / "odd.bin").write_bytes(b"\0" * 9)

        def run(*argv) -> tuple[int, str]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = JS.main(["s4_4es_judge.py", *argv])
            return rc, out.getvalue()
        res = str(d / "result.bin")
        for argv in ((), (res, "more")):
            self.assertEqual(run(*argv), (2, JS.__doc__ + "\n"), argv)
        self.assertEqual(run(str(d / "odd.bin")), (2, "the result is not a whole number of words\n"))
        self.assertEqual(run(str(d / "none.bin"))[1][:28], "the result cannot be read: [")
        self.assertEqual(run(str(d / "none.bin"))[0], 2)
        real_ = s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words
        try:
            for raised in (FileNotFoundError("no such set"), ValueError("a stored run is no passing run")):
                def refuse(name, raised=raised):
                    raise raised
                s1a_run.known_for, s1a_run.set_of = refuse, real_[1]
                self.assertEqual(run(res), (2, f"the run's set and what is known for it cannot be had: {raised}\n"))
                s1a_run.known_for, s1a_run.set_of = (lambda name: known()), refuse
                self.assertEqual(run(res), (2, f"the run's set and what is known for it cannot be had: {raised}\n"))
            asked: list[str] = []
            s1a_run.known_for = lambda name: asked.append(name) or known()
            s1a_run.set_of = lambda name: asked.append(name) or name
            s1a_run.planned_words = lambda name: H.planned(p, r)
            rc, out = run(res)
            self.assertEqual((rc, json.loads(out)["verdict"], json.loads(out)["run"]["the_second_frame_of_a_stream_is"], asked), (0, "PASS", "not_written", ["s4_4es", "s4_4es"]))
            s1a_run.planned_words = lambda name: H.planned(p, stopped)
            rc, out = run(str(d / "stopped.bin"))
            self.assertEqual((rc, json.loads(out)["verdict"]), (1, "FAIL"))
        finally:
            s1a_run.known_for, s1a_run.set_of, s1a_run.planned_words = real_

    def test_what_is_known_is_missing(self):
        p, r, _ = clean()
        for name, line in (("frames_of_s2_3_state_0", "the frames S2.3's code run stored for its first state were not given: the frames of the first state cannot be held to the RAM as loaded"),
                           ("cor1_in_s4_0", "what COR1 read in S4.0 was not given: a run that writes is held to it"),
                           ("registers_under_s2a", "what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given: the registers cannot be held to it"),
                           ("ram_map", "the design's record, the census, or what S2.3 and S2.4 stored was not given: the run cannot be held to the step's plan"),
                           ("census", "the design's record, the census, or what S2.3 and S2.4 stored was not given: the run cannot be held to the step's plan")):
            v = judged(p, r, kn=known(**{name: None}))
            self.assertEqual(v["verdict"], "FAIL", name)
            self.assertTrue(has(v, line), name)
        self.assertEqual(JS.judge(clean()[1].words, None, H.planned(p, r))["verdict"], "FAIL")


def ram_at(r: T.Run, s: int, a: int) -> int:
    """Where in the result the word stands that set s of the readings of the RAM read at address a."""
    return H.ram_reads(r)[64 * s + a]


class Tampered(unittest.TestCase):
    """A result that passed, with something changed."""

    def test_what_the_design_read_of_the_ram(self):
        p, r, v0 = clean()
        cell = p["write"]["cell"]["ram_address"]
        self.assertEqual(len(H.ram_reads(r)), 64 * 14)
        # the sets: 0 and 1 the first state; 2 before write 0; 3, 4 after it; 5 before write 1; 6, 7 after it; 8 before write 2; 9, 10 after it; 11 before write 3; 12, 13 after it
        for s in (0, 1, 2):                               # before any write the prober holds the readings itself: the stage's judge says what the log implies
            v = tampered(lambda w, r_: w.__setitem__(ram_at(r, s, 5), 1))
            self.assertEqual(v["verdict"], "FAIL", s)
            self.assertTrue(has(v, "before any write 1 cell(s) of the RAM read otherwise than loaded; the first is cell 5"), s)
        # where each set stands: the state it is read in, whether after that state's frames, and how many writes are before it
        self.assertEqual([(x["state"], x["after_the_frames"], x["writes_before"], x["addresses_read"], x["how_many_read_otherwise"]) for x in v0["the_design_read"]["sets"]],
                         [(0, False, 0, 64, 0), (0, True, 0, 64, 0)] + [x for k in range(1, 5) for x in ((k, False, k - 1, 64, int(k == 4)), (k, False, k, 64, int(k == 3)),
                                                                                                         (k, True, k, 64, int(k == 3)))])
        for s in (3, 4, 5):                               # after write 0: the cell itself read otherwise, the frames as before — neither answer
            v = tampered(lambda w, r_: w.__setitem__(ram_at(r, s, cell), 1))
            self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream_is"], v["run"]["seen"]["write_0"]["cells_the_design_read_otherwise"]), ("FAIL", "neither", None), s)
        for s in (6, 7, 8):                               # after write 1
            v = tampered(lambda w, r_: w.__setitem__(ram_at(r, s, 9), 4))
            self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream_is"], v["run"]["seen"]["write_1"]["cells_the_design_read_otherwise"]), ("FAIL", "neither", None), s)
        for s in (9, 10, 11):                             # after write 2: the cell is to read otherwise, and no other
            v = tampered(lambda w, r_: w.__setitem__(ram_at(r, s, cell), 0))
            self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream_is"]), ("FAIL", "not_written"), s)
            self.assertTrue(has(v, "after write 2 — the cell turned over as the first frame of its stream — the design and the frames are not as S4.3 had them"), s)
            v = tampered(lambda w, r_: w.__setitem__(ram_at(r, s, 30), 8))
            self.assertTrue(has(v, "after write 2 — the cell turned over as the first frame of its stream — the design and the frames are not as S4.3 had them"), s)
        for s in (12, 13):                                # after write 3: as it began
            v = tampered(lambda w, r_: w.__setitem__(ram_at(r, s, cell), 1))
            self.assertEqual(v["verdict"], "FAIL", s)
            self.assertTrue(has(v, "after write 3 the run is not as it began: the design read cell(s) None otherwise than loaded"), s)
        v = tampered(lambda w, r_: w.__setitem__(ram_at(r, 4, 7), 0x10))
        self.assertTrue(has(v, "the RAM reads a word with a bit above its four at address(es) [7]"))
        # a set that read one address twice and one not at all is no set of all 64: nothing is said of the cells from it
        reg = st9.registers(DESIGN)
        log = [(r.words[80 + 2 * k], r.words[80 + 2 * k + 1]) for k in range(len(p["log"]))]
        sets_at = [k for k, (word, _) in enumerate(log) if word & ~3 == reg["RAM_ADDR"] and word & 1]
        self.assertEqual((len(sets_at), log[sets_at[64 * 3 + 6]][1]), (64 * 14, 6))
        v = tampered(lambda w, r_: w.__setitem__(80 + 2 * sets_at[64 * 3 + 6] + 1, 5))
        self.assertEqual((v["verdict"], v["the_design_read"]["sets"][3]["addresses_read"], v["the_design_read"]["sets"][3]["how_many_read_otherwise"]), ("FAIL", 63, 0))
        self.assertEqual((v0["run"]["seen"]["write_0"]["cells_the_design_read_otherwise"], v["run"]["seen"]["write_0"]["cells_the_design_read_otherwise"]), ([], None))

    def test_a_frame_read_after_a_write(self):
        p, r, v0 = clean()
        cell = p["write"]["cell"]
        for state in (1, 2):                              # after writes 0 and 1: a bit of a frame other than in the first state — neither answer
            i, at = H.frame_at(r, state, F + 2)
            v = tampered(lambda w, r_: w.__setitem__(r.hb + i * T.REC + at + 7, w[r.hb + i * T.REC + at + 7] ^ 2))
            self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream_is"], v["run"]["seen"][f"write_{state - 1}"]["how_many_bits_of_the_frames"]), ("FAIL", "neither", 1), state)
            self.assertEqual(v["frames"]["states"][state]["listed"], [{"frame": f"{F + 2:#010x}", "word": 7, "bit": 1, "the_bit_turned_over": False}], state)
        i, at = H.frame_at(r, 3, F + 1)                   # after write 2 the cell's bit is to be other than in the first state
        v = tampered(lambda w, r_: w.__setitem__(r.hb + i * T.REC + at + cell["word"], w[r.hb + i * T.REC + at + cell["word"]] ^ 1 << cell["bit"]))
        self.assertTrue(has(v, "after write 2 — the cell turned over as the first frame of its stream — the design and the frames are not as S4.3 had them: the design read cell(s) [1] "
                               "otherwise than loaded, and 0 bit(s) of the frames are other than in the first state"))
        def both(w, r_):                                  # after write 2 one bit is other than in the first state, and it is not the cell's
            w[r.hb + i * T.REC + at + cell["word"]] ^= 1 << cell["bit"] | 1 << (cell["bit"] ^ 1)
        v = tampered(both)
        self.assertEqual(v["frames"]["states"][3]["listed"], [{"frame": f"{F + 1:#010x}", "word": cell["word"], "bit": cell["bit"] ^ 1, "the_bit_turned_over": False}])
        self.assertTrue(has(v, "after write 2 — the cell turned over as the first frame of its stream — the design and the frames are not as S4.3 had them: the design read cell(s) [1] "
                               "otherwise than loaded, and 1 bit(s) of the frames are other than in the first state"))
        i, at = H.frame_at(r, 0, F)                       # the first state is held to what S2.3 stored
        v = tampered(lambda w, r_: w.__setitem__(r.hb + i * T.REC + at + 50, w[r.hb + i * T.REC + at + 50] ^ 1))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, f"state 0: 1 bit(s) differ from what S2.3 stored for the RAM all zero that are no cell this run sets — the first: {F:#010x}, word 50, bit 0"))
        # the first state's frame after the first other than every later reading of it: bit 5 is said after every reading A, B and C — the second
        # frame of those of writes 0 and 1, the first of those of writes 2 and 3 (each held to the first state's frame at its own address)
        i, at = H.frame_at(r, 0, F + 1)
        v = tampered(lambda w, r_: w.__setitem__(r.hb + i * T.REC + at + 50, w[r.hb + i * T.REC + at + 50] ^ 1))
        readings = [w["records"][j] for w in v0["writes"] for j in (0, 1, 3)]
        self.assertEqual(([x for x in readings if x not in v["bit_5"]["said_to_show_after_records"]], v["bit_5"]["nothing_said_of_records"]), ([], []))
        self.assertEqual(([x for x in readings if x in v0["bit_5"]["said_to_show_after_records"]], v0["bit_5"]["nothing_said_of_records"], v0["run"]["bit_5_said_of_every_record"]),
                         ([v0["writes"][2]["records"][3]] + v0["writes"][3]["records"][:2], [], True), "in the run as it was: where the cell was turned over")
        # of the run's 57 records, 37 delivered frames — 25 reads of the list and the three readings of each write; of a read of a register nothing is said
        delivered = len(p["states"]) * len(p["reads"]) + 3 * p["writes"]
        self.assertEqual((r.n_records, delivered, len(v0["bit_5"]["said_to_show_after_records"]), v0["bit_5"]["said_quiet_after"]), (57, 37, 14, 37 - 14))
        i, at = H.frame_at(r, 2, F)                       # a record that delivered frames the first state did not read: nothing is said of bit 5 after it
        v = tampered(lambda w, r_: w.__setitem__(r.hb + i * T.REC, w[r.hb + i * T.REC] + 0x1000))
        self.assertEqual((v["verdict"], v["bit_5"]["nothing_said_of_records"], v["run"]["bit_5_said_of_every_record"]), ("FAIL", [i], False))
        i, at = H.frame_at(r, 1, F)                       # a state that read frames at other addresses than the first state's is not compared with it
        v = tampered(lambda w, r_: w.__setitem__(r.hb + i * T.REC, w[r.hb + i * T.REC] + 8))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "state 1: the frames read are not those state 0 read"))
        self.assertEqual((v["run"]["seen"]["write_0"]["how_many_bits_of_the_frames"], [x["state"] for x in v["frames"]["states"]]), (None, [0, 2, 3, 4]))
        i, at = H.frame_at(r, 4, F + 1)                   # and the last is the first again
        v = tampered(lambda w, r_: w.__setitem__(r.hb + i * T.REC + at + 50, w[r.hb + i * T.REC + at + 50] ^ 1))
        self.assertTrue(has(v, "after write 3 the run is not as it began: the design read cell(s) [] otherwise than loaded, and 1 bit(s) of the frames are other than in the first state"))

    def test_reading_c_of_the_two_streams(self):
        p, r, v0 = clean()
        cell = p["write"]["cell"]
        c0 = v0["writes"][0]["records"][3]

        def flip(record: int, frame: int, word: int, bit: int):
            at = r.hb + record * T.REC + T.DATA + T.FRAME * (frame + 1) + word
            return tampered(lambda w, r_: w.__setitem__(at, w[at] ^ 1 << bit))
        v = flip(c0, 1, cell["word"], cell["bit"])      # the named bit made what was sent, with the design and the frames as before: neither
        self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream_is"], v["run"]["seen"]["write_0"]["reading_c"], v["writes"][0]["c_is_what_was_sent"]),
                         ("FAIL", "neither", "as sent", True))
        for frame, word, bit in ((1, cell["word"], cell["bit"] ^ 1), (0, cell["word"], cell["bit"]), (1, cell["word"] + 1, cell["bit"])):
            v = flip(c0, frame, word, bit)                  # a bit no write names: the records imply a stop the header does not have
            self.assertEqual((v["verdict"], v["writes"][0]["c_is_what_was_sent_but_for_bits_named"]), ("FAIL", False), (frame, word, bit))
            w = v["writes"][0]                              # each bit not as sent is set down with whether the write named it
            self.assertEqual(sorted((x["frame"], x["word"], x["bit"], x["named"]) for x in w["c_differs"]),
                             sorted([("the one after it", cell["word"], cell["bit"], True), ("the one after it" if frame else "the one written", word, bit, False)]))
            self.assertEqual((w["c_differs_in_bits"], w["c_differs_in_bits_not_named"]), (2, 1))
            self.assertEqual((v["run"]["seen"]["write_0"]["reading_c"], v["run"]["the_second_frame_of_a_stream_is"]), ("other", None), "neither as sent nor as before")
        c1 = v0["writes"][1]["records"][3]
        v = flip(c1, 1, cell["word"], cell["bit"])      # as before at write 0 and as sent at write 1: neither
        self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream_is"], v["run"]["seen"]["write_0"]["reading_c"], v["run"]["seen"]["write_1"]["reading_c"]),
                         ("FAIL", "neither", "as before", "as sent"))
        c2 = v0["writes"][2]["records"][3]
        v = flip(c2, 0, cell["word"], cell["bit"])      # write 2 names nothing: its own bit not as sent is a stop
        self.assertEqual((v["verdict"], v["writes"][2]["c_is_what_was_sent"]), ("FAIL", False))
        # and that reading C now delivered the frames as the first state read them: bit 5 is said quiet after it, and it showed
        self.assertIn(c2, v0["bit_5"]["said_to_show_after_records"])
        self.assertEqual((v["bit_5"]["shown_where_it_was_said_quiet"], v["bit_5"]["not_shown_where_it_was_said"], v["bit_5"]["as_said"], v["run"]["bit_5_as_said"]), ([c2], [], False, False))

    def test_the_answer_written_is_held_to_all_it_says(self):
        """The twin that writes the last frame of a stream too — the answer `written` — with one thing of it changed."""
        p, r, v0 = clean(WRITTEN)
        cell = p["write"]["cell"]
        self.assertEqual(said(v0)[:2], ("PASS", "written"))

        def the_answer(change) -> tuple:
            v = tampered(change, WRITTEN)
            seen = v["run"]["seen"]
            return v["verdict"], v["run"]["the_second_frame_of_a_stream_is"], seen["write_0"]["reading_c"], seen["write_1"]["reading_c"]

        def named_bit_of_c(k: int):
            at = r.hb + v0["writes"][k]["records"][3] * T.REC + T.DATA + T.FRAME * 2 + cell["word"]
            return lambda w, r_: w.__setitem__(at, w[at] ^ 1 << cell["bit"])
        self.assertEqual(the_answer(named_bit_of_c(0)), ("FAIL", "neither", "as before", "as sent"))     # reading C of write 0 as reading B had it
        self.assertEqual(the_answer(named_bit_of_c(1)), ("FAIL", "neither", "as sent", "as before"))     # reading C of write 1

        def before_write_1(w, r_):                        # the bit before write 1 as loaded — readings A, B and C and the stream changed together
            a, b, sent, c = v0["writes"][1]["records"][:4]
            for rec in (a, b, c):
                w[r.hb + rec * T.REC + T.DATA + T.FRAME * 2 + cell["word"]] ^= 1 << cell["bit"]
            w[r.hb + sent * T.REC + T.DATA + T.AT_DATA + T.FRAME + cell["word"]] ^= 1 << cell["bit"]
        self.assertEqual(the_answer(before_write_1), ("FAIL", "neither", "as sent", "as sent"))

        def after_write_1(w, r_):                         # after write 1 the design reads the cell otherwise than loaded still
            for s in (6, 7, 8):
                w[ram_at(r, s, cell["ram_address"])] = 1
        self.assertEqual(the_answer(after_write_1), ("FAIL", "neither", "as sent", "as sent"))

    def test_the_bit_before_the_writes(self):
        """The cell's bit as reading B has it before a write. Readings A, B and C and the stream sent are changed
        together, so that the write is whole and nothing but the bit before it is other than the step has it."""
        p, r, v0 = clean()
        cell = p["write"]["cell"]
        for k, frame, line in ((0, 1, "write 0: the bit at the cell's place reads 1 before it; over a cell that holds zero the map says it reads 0"),
                               (2, 0, "write 2: the bit at the cell's place reads 1 before it; after writes 0 and 1 it is to read as loaded, 0"),
                               (3, 0, "write 3: the bit at the cell's place reads 0 before it; after write 2 it is to read 1")):
            a, b, sent, c = v0["writes"][k]["records"][:4]

            def change(w, r_):
                for rec in (a, b, c):
                    w[r.hb + rec * T.REC + T.DATA + T.FRAME * (frame + 1) + cell["word"]] ^= 1 << cell["bit"]
                w[r.hb + sent * T.REC + T.DATA + T.AT_DATA + T.FRAME * frame + cell["word"]] ^= 1 << cell["bit"]
            v = tampered(change)
            self.assertEqual((v["verdict"], v["problems"]), ("FAIL", [line]), k)
        # write 1, whose stream has the cell in its second frame: with the bit before it other than loaded, neither answer is shown — reading C is
        # reading B at both writes and the design read nothing otherwise, and that alone is not `not_written` (the review of 2026-12-13, section 70)
        a, b, sent, c = v0["writes"][1]["records"][:4]

        def before_write_1(w, r_):
            for rec in (a, b, c):
                w[r.hb + rec * T.REC + T.DATA + T.FRAME * 2 + cell["word"]] ^= 1 << cell["bit"]
            w[r.hb + sent * T.REC + T.DATA + T.AT_DATA + T.FRAME + cell["word"]] ^= 1 << cell["bit"]
        v = tampered(before_write_1)
        self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream_is"], v["run"]["seen"]["write_0"]["reading_c"], v["run"]["seen"]["write_1"]["reading_c"],
                          v["writes"][1]["whole"], v["writes"][1]["bit_at_the_place_before"]), ("FAIL", "neither", "as before", "as before", True, 1))
        self.assertEqual(v["problems"], ["writes 0 and 1 show neither of the two answers (docs/s4_plan.md, section 68): reading C was as before and then as before; the design read "
                                         "cell(s) [] and then [] otherwise than loaded; 0 and then 0 bit(s) of the frames were other than in the first state; before write 1 the bit "
                                         "at the cell's place read 1, and before write 0 0"])

    def test_the_design_did_not_read_the_cell_otherwise_where_the_frame_was_written(self):
        """The twin that writes the last frame of a stream too, with the design's readings after write 0 changed to
        the RAM as loaded: reading C and the frames say `written`, the design does not — neither."""
        p, r, v0 = clean(WRITTEN)
        cell = p["write"]["cell"]
        self.assertEqual((said(v0)[:2], v0["run"]["seen"]["write_0"]["cells_the_design_read_otherwise"]), (("PASS", "written"), [cell["cell"]]))

        def change(w, r_):
            for s in (3, 4, 5):
                w[ram_at(r, s, cell["ram_address"])] = 0
        v = tampered(change, WRITTEN)
        self.assertEqual((v["verdict"], v["run"]["the_second_frame_of_a_stream_is"], v["run"]["seen"]["write_0"]["reading_c"], v["run"]["seen"]["write_0"]["cells_the_design_read_otherwise"],
                          v["run"]["seen"]["write_0"]["how_many_bits_of_the_frames"]), ("FAIL", "neither", "as sent", [], 1))

    def test_the_design_in_the_log(self):
        p, r, v0 = clean()
        reg = st9.registers(DESIGN)
        log = [(r.words[80 + 2 * k], r.words[80 + 2 * k + 1]) for k in range(len(p["log"]))]
        writes = [k for k, (word, _) in enumerate(log) if word & ~3 == reg["WRITES"]]
        v = tampered(lambda w, r_: w.__setitem__(80 + 2 * writes[5] + 1, 1))
        self.assertTrue(has(v, f"PL access {writes[5]}: the design counted 1 write(s) of the RAM and 0 shift(s); the run on the second frame makes none of either"))
        srl = [k for k, (word, value) in enumerate(log) if word & ~3 == reg["SRL_DATA"] and not word & 1]
        v = tampered(lambda w, r_: w.__setitem__(80 + 2 * srl[40] + 1, w[80 + 2 * srl[40] + 1] ^ 1))
        self.assertEqual(v["verdict"], "FAIL")
        count = [k for k, (word, _) in enumerate(log) if word & ~3 == reg["COUNT"]]
        v = tampered(lambda w, r_: w.__setitem__(80 + 2 * count[7] + 1, w[80 + 2 * count[6] + 1]))
        self.assertTrue(has(v, f"PL access {count[7]}: the counter read {r.words[80 + 2 * count[6] + 1]:#010x} twice running: the design's clock did not go on"))
        self.assertEqual((v["pl"]["counter_stood"], v0["pl"]["counter_stood"], v0["pl"]["counter_readings"], v0["pl"]["counter_not_a_step_at"], v0["pl"]["accesses"],
                          v0["pl"]["states_gone_through"], v0["pl"]["sets_of_readings_of_the_ram"]), (1, 0, 28, [], len(p["log"]), 5, 14))
        ram_addr = [k for k, (word, _) in enumerate(log) if word & ~3 == reg["RAM_ADDR"] and word & 1]
        v = tampered(lambda w, r_: w.__setitem__(80 + 2 * ram_addr[0] + 1, 64))
        self.assertTrue(has(v, f"PL access {ram_addr[0] + 1}: the RAM read at an address (64) the log has not set"), v["problems"][:4])
        srl_addr = [k for k, (word, _) in enumerate(log) if word & ~3 == reg["SRL_ADDR"] and word & 1]
        v = tampered(lambda w, r_: w.__setitem__(80 + 2 * srl_addr[0] + 1, 32))
        self.assertTrue(has(v, f"PL access {srl_addr[0] + 1}: the shift registers read at an address (32) the log has not set"), v["problems"][:4])
        v = tampered(lambda w, r_: w.__setitem__(80 + 2 * srl_addr[9], reg["SRL_ADDR"] + 0x40 | 1))
        self.assertTrue(has(v, f"PL access {srl_addr[9]}: a write to {reg['SRL_ADDR'] + 0x40:#010x}, which the run on the second frame does not make"), v["problems"][:4])
        v = tampered(lambda w, r_: w.__setitem__(80 + 2 * srl[40] + 1, w[80 + 2 * srl[40] + 1] ^ 1))
        self.assertTrue(has(v, f"PL access {srl[40]}: the shift registers read "), v["problems"][:4])
        at, words = srl_addr[9], st9.srl_words(DESIGN)   # a shift, of the word the registers read at the address set before it: it is no reading of them
        v = tampered(lambda w, r_: (w.__setitem__(80 + 2 * at, reg["SRL_DATA"] | 1), w.__setitem__(80 + 2 * at + 1, words[8])))
        self.assertTrue(has(v, f"PL access {at}: a write to {reg['SRL_DATA']:#010x}, which the run on the second frame does not make"), v["problems"][:6])

    def test_the_counters_step(self):
        p, r, v0 = clean()
        reg = st9.registers(DESIGN)
        count = [k for k in range(len(p["log"])) if r.words[80 + 2 * k] & ~3 == reg["COUNT"]]
        was = (r.words[80 + 2 * count[1] + 1] - r.words[80 + 2 * count[0] + 1]) % 2 ** 32
        bound = JS.COUNTER_STEP_MAX

        def first_step(n: int):                            # the first step of the counter made n: every reading after the first moved by as much
            def change(w, r_):
                for k in count[1:]:
                    w[80 + 2 * k + 1] = (w[80 + 2 * k + 1] + n - was) % 2 ** 32
            return change
        ok = tampered(first_step(bound))
        self.assertEqual((ok["verdict"], ok["problems"], ok["pl"]["counter_largest_step"], ok["pl"]["counter_not_a_step_at"]), ("PASS", [], bound, []))
        v = tampered(first_step(bound + 1))
        self.assertEqual((v["verdict"], len(v["problems"]), v["pl"]["counter_not_a_step_at"]), ("FAIL", 1, [count[1]]))
        self.assertIn(f"PL access {count[1]}: the counter read", v["problems"][0])
        self.assertIn(f"it went on by {bound + 1}, more than {bound}: the design began again, or its clock is not the one it had", v["problems"][0])
        p2, r2 = twin("wreset@3")                        # the design begins again at the third write: its counter goes back
        v = judged(p2, r2)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "it went back: the design began again, or its clock is not the one it had — after 3 write(s)"), v["problems"][:4])

    def test_a_register_the_status_and_the_edges_of_init(self):
        p, r, v0 = clean()
        cor1 = r.hb + 5 * T.REC + T.FARBLK + 4             # the last of the five registers before the first state — COR1 — with RBCRC_EN
        v = tampered(lambda w, r_: w.__setitem__(cor1, w[cor1] ^ 0x100))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "COR1 reads 0xf0000100; S4.0 read 0xf0000000 — RBCRC_EN IS SET"), v["problems"][:4])
        at = 3 + r.hb + 9 * T.REC                          # the status of a read of the list with a falling edge of INIT
        v = tampered(lambda w, r_: w.__setitem__(at, w[at] | 1))
        self.assertEqual((v["problems"], v["init_edges"][0]["record"], v0["init_edges"], v0["init_edges_before_the_run"]),
                         (["an edge of INIT is recorded in INT_STS (50023005, the frame command transfer, record 9) that was not there before the run"], 9, [], "0x0"))
        late = 3 + r.hb + v0["writes"][1]["records"][4] * T.REC
        v = tampered(lambda w, r_: w.__setitem__(late, w[late] | 1))
        self.assertTrue(has(v, f"record {v0['writes'][1]['records'][4]}) that was not there before the run — after 2 write(s)"))
        v = tampered(lambda w, r_: w.__setitem__(10, w[10] | 2))
        self.assertEqual((v["problems"], v["init_edges_before_the_run"]),
                         (["INT_STS before the run (50021006) already records an edge of INIT (bits 0x2): the bit stays, and an edge of that kind after a write cannot be seen in it"], "0x2"))
        self.assertTrue(has(tampered(lambda w, r_: w.__setitem__(4, 1)), "1 anomalous read(s)"))
        # a header that says the run stopped, over records that say it went through
        for status, text in ((0xB42, "the run did not complete: status 0xb42 (reading C was not what was sent)"), (0xA0A, "the run did not complete: status 0xa0a ("),
                             (0xB00 | s4_judge.C_W_MARK, f"the run did not complete: status {0xB00 | s4_judge.C_W_MARK:#x} ({s4_judge.MARK_STOP})"),
                             (0x777, "the run did not complete: status 0x777")):
            v = tampered(lambda w, r_: w.__setitem__(2, status))
            self.assertEqual((v["verdict"], v["run"]["went_through"], v["problems"][-1][:len(text)]), ("FAIL", False, text), status)
            self.assertEqual(v["problems"][-1] == text, status in (0xB42, 0x777, 0xB00 | s4_judge.C_W_MARK), status)
        self.assertIs(v0["run"]["went_through"], True)

    def test_a_run_that_stopped_at_its_first_write_and_a_state_not_read_cleanly(self):
        p, r = twin("wother@1")                          # a stop at reading C of write 0: the readings of that write are no read of a state's frames
        v = judged(p, r)
        self.assertEqual((v["verdict"], r.words[2], v["frames"]["states_read"], [x["state"] for x in v["frames"]["states"]], v["run"]["went_through"]), ("FAIL", 0xB42, 1, [0], False))
        self.assertFalse(has(v, "the frames read are not those state 0 read"))
        p, r, v0 = clean()
        last = [i for i, rec in enumerate(r.recs()) if rec["kind"] == 0 and rec["op"] < 0x100 and rec["state"] == 4]

        def every(w, r_):                                 # every read of the last state made a record of another kind
            for i in last:
                w[r.hb + i * T.REC + 1] = 0x21
        v = tampered(every)
        self.assertEqual((len(last), v0["frames"]["states_read"], v["frames"]["states_read"]), (len(p["reads"]), 5, 4))
        self.assertTrue(has(v, "frames were read cleanly in 4 state(s); the run has 5"), v["problems"][-4:])

    def test_bit_5_where_it_was_said_and_not_cleared_as_it_is_to_be(self):
        p, r, v0 = clean()
        at_ = v0["bit_5"]["said_to_show_after_records"][0]
        v = tampered(lambda w, r_: w.__setitem__(r.hb + at_ * T.REC + 10, w[r.hb + at_ * T.REC + 10] | 0x20))     # it stays after the clearing
        b = v["bit_5"]
        self.assertEqual((v["verdict"], v["problems"], b["as_said"], b["still_set_after_clearing"], b["shown_where_it_was_said_quiet"], b["not_shown_where_it_was_said"]),
                         ("PASS", [], False, [at_], [], []))
        v = tampered(lambda w, r_: w.__setitem__(r.hb + at_ * T.REC + 10, 0xFFFFFFFF))                            # it was not cleared
        b = v["bit_5"]
        self.assertEqual((v["verdict"], b["as_said"], b["still_set_after_clearing"], at_ in b["cleared_after_records"]), ("FAIL", False, [], False))
        quiet, _ = H.frame_at(r, 0, F)

        def shown(w, r_):                                 # the status after a read of the list in the first state, and the clearing of it
            w[r.hb + quiet * T.REC + 10] = w[r.hb + quiet * T.REC + T.FARBLK + 7]
            w[r.hb + quiet * T.REC + T.FARBLK + 7] |= 0x20
        v = tampered(shown)
        self.assertEqual((v["bit_5"]["shown_where_it_was_said_quiet"], v["bit_5"]["shown_where_nothing_was_said"], v["run"]["bit_5_as_said"]), ([quiet], [], False))
        there, _ = H.frame_at(r, 1, 0xB00)               # a record after which it showed, made one that delivered frames the first state did not read
        self.assertIn(there, v0["bit_5"]["shown_after_records"])
        v = tampered(lambda w, r_: w.__setitem__(r.hb + there * T.REC, w[r.hb + there * T.REC] + 0x1000))
        b = v["bit_5"]
        self.assertEqual((b["nothing_said_of_records"], b["shown_where_nothing_was_said"], b["shown_where_it_was_said_quiet"], v["run"]["bit_5_said_of_every_record"]),
                         ([there], [there], [], False))

    def test_the_counters_step_is_held_to_the_bound_of_s4_3(self):
        self.assertEqual((JS.COUNTER_STEP_MAX, s4_judge.COUNTER_STEP_MAX), (1 << 24, 1 << 24))
        self.assertLess(clean()[2]["pl"]["counter_largest_step"], JS.COUNTER_STEP_MAX)


def the_set() -> tuple[dict, dict]:
    name, p = sts.SET, plan()
    exp = s1a_run.with_cor1(name, json.loads(s1a_run.STAGES[name]["expected"].read_text()), {"cor1_in_s4_0": H.COR1})
    par = list(exp["params"])
    for i, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
        par[i] = f"{v:08x}"
    return p, dict(exp, params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])], acc=[f"{w:08x}" for w in p["acc"]],
                   wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                   console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])


def run_es(fault: str = "", bit5: bool = True):
    """The run through the run script, on the pretend board, over the made-up device."""
    p, exp = the_set()
    out = Path(scratch_dirs.mkdtemp(prefix="smout44es_"))
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    (out / "wblk.bin").write_bytes(s1a_run.wblk_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"), wblk_file=str(out / "wblk.bin"))
    srl = Path(scratch_dirs.mkdtemp(prefix="smsrl44es_")) / "srlmap.txt"
    srl.write_text("".join("%d %d %x %d %d %d\n" % c for c in H.srl_cells()))
    env = {"SM_SRLMAP": str(srl)}
    if bit5:
        env["SM_BIT5"] = "rule"
    pl = s1a_run.pl_file(exp).read_bytes()
    u = H.Board10(fault, far_rule="skip", card_has_s2a=True, cells=CELLS, env=env, **H8.device(CENSUS, p["reads"]))
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(), len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", "s44es000.bin", sts.SET)
    return rec, u, out


class ThroughTheRunScript(unittest.TestCase):
    """The rehearsal: both answers, and a stray frame, each made, stored and judged as a board's run would be."""

    def setUp(self) -> None:
        H9.prepared()

    def test_either_answer_passes_and_is_stored_whole(self):
        for fault, answer, as_said in (("", "not_written", True), (WRITTEN, "written", False)):
            with self.subTest(answer=answer):
                rec, u, out = run_es(fault)
                self.assertEqual((rec["verdict"], rec["problems"], rec.get("stop"), rec["stage"], rec["result_words"]), ("PASS", [], None, "s4_4es", plan()["result_words"]))
                self.assertEqual(sorted(f.name for f in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json", "wblk.bin"])
                v = json.loads((out / "verdict.json").read_text())
                self.assertEqual((said(v), v["run"]["went_through"]), (("PASS", answer, as_said, True), True))
                self.assertEqual((out / "wblk.bin").read_bytes(), struct.pack("<%dI" % len(plan()["wblk"]), *plan()["wblk"]))
                self.assertEqual(rec["cor1"], {"word": "f0000000", "from": "evidence/s4_0_17A6/run/verdict.json"})

    def test_a_stray_frame_is_stored_and_is_not_a_pass(self):
        rec, u, out = run_es("wstray@1")
        v = json.loads((out / "verdict.json").read_text())
        self.assertEqual((rec["verdict"], rec["judge"], v["run"]["the_second_frame_of_a_stream_is"], v["header"]["status"]), ("FAIL", "FAIL", "neither", "0x1"))
        self.assertTrue((out / "result.bin").is_file())

    def test_a_stop_at_reading_c_is_stored_and_failed(self):
        rec, u, out = run_es("wother@1")
        v = json.loads((out / "verdict.json").read_text())
        self.assertEqual((rec["verdict"], v["header"]["status"], rec["console"][1][:28]), ("FAIL", "0xb42", "SM10 end status=00000b42 rec"))

    def test_the_judge_s_own_command(self):
        import contextlib
        import io
        d = Path(scratch_dirs.mkdtemp(prefix="smj44es_"))
        (d / "odd.bin").write_bytes(b"\0" * 9)
        for argv in (["s4_4es_judge.py"], ["s4_4es_judge.py", "a", "b"]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = JS.main(argv)
            self.assertEqual((rc, out.getvalue()), (2, JS.__doc__ + "\n"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = JS.main(["s4_4es_judge.py", str(d / "odd.bin")])
        self.assertEqual((rc, out.getvalue()), (2, "the result is not a whole number of words\n"))


if __name__ == "__main__":
    unittest.main()
