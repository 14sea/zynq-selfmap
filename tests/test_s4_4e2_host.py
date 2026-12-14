"""S4.4e, round 2, on the host — docs/s4_plan.md, sections 63, 64 and 69.

The places round 1 left: those that read as they are with another place of their cell in the two frames a write reads
back, and the inverted ones. What is tested here: the block's second form as the host makes and reads it
(host/s4_block2.py); the lists (host/s4_4e2_states.py); the judge of S4.4e over a run of round 2, and the stage's
judge over a block that names bits; a run through the run script; the chain of round 2, which stands on round 1's;
the description of the two rounds (host/s4_4e2_table.py, schemas/srl_write_map_v2.schema.json); and the set of
S4.4c made again with the new image (host/s4_4c_again.py).

The made-up device is that of round 1's tests with the shift registers' places laid out as the stored map has them:
in each of two words, 32 inverted places in the first frame of the four and 32 — of 30 cells — in the third. So
round 2 has six runs on it, of 6, 6, 32, 32, 32 and 32 places, and a result of the twin has the layout of the
board's."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import shutil
import struct
import sys
import unittest
import zlib
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "host")]
os.environ.setdefault("SELFMAP_NO_BOARD", "1")
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_4c_again as AG  # noqa: E402
import s4_4c_states as stc  # noqa: E402
import s4_4e2_states as st2  # noqa: E402
import s4_4e2_table as TB2  # noqa: E402
import s4_4e_chain as CH  # noqa: E402
import s4_4e_judge as JE  # noqa: E402
import s4_4e_states as ste  # noqa: E402
import s4_block2 as b2  # noqa: E402
import s4_judge  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s4 as T  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
import test_s4_4c_host as HC  # noqa: E402
import test_s4_4e_host as E  # noqa: E402
import test_s4_host as H  # noqa: E402
from test_prober_s2_3 import DESIGN  # noqa: E402
from test_s4_4e_host import B, CELLS, CENSUS, LEFT, RAM_MAP, WHOLE, ZERO, ONE, frame_at, has, once  # noqa: E402

BEFORE = (1, 9, 17, 25)                                # the odd outputs whose inverted place lies in the first frame of the four
MODEL = "inverted:unkept"                              # the twin as the board showed the inverted places S4.4c wrote: they do not keep a write
SCHEMA_1 = E.SCHEMA
SCHEMA_2 = json.loads((ROOT / "schemas" / "srl_write_map_v2.schema.json").read_text())
FIRST = JE.RUNS                                        # the number of round 2's first run


def srl_cells() -> list[tuple]:
    """(output, register, frame address, word, bit, inverted) a place. As round 1's made-up places, but the inverted
    ones all in words 20 and 21: of the first frame — those of the even outputs whose place that reads as it is lies
    in the second, but three (LEFT), and of four odd outputs — and of the third: the other odd outputs', LEFT's, and
    output 0's twice."""
    out, used = [], {}

    def bit(far: int, word: int, up: int) -> int:
        used[(far, word, up)] = used.get((far, word, up), -1) + 1
        assert used[(far, word, up)] < 16
        return up + used[(far, word, up)]
    for k in range(4):
        w, up = k // 2, 16 * (k % 2)
        for a in range(32):
            second = (a % 2 == 0 and a != 0) or a == 31
            far = B[1] if second else B[3]
            out.append((a, k, far, 10 + w, bit(far, 10 + w, up), 0))
            if a == 31:
                continue
            far = B[2] if a in LEFT or (not second and a not in BEFORE) else B[0]
            out.append((a, k, far, 20 + w, bit(far, 20 + w, up), 1))
        out.append((0, 4 + k, B[2], 20 + w, bit(B[2], 20 + w, up), 1))
    return out


SRL_CELLS = srl_cells()
SRL_MAP = E.as_map(SRL_CELLS)
# round 2's runs over the made-up map: (kind, address, word, places, cells, the numbers of bits a write names)
MADE_UP = {4: (st2.LEFT_OUT, B[1], 10, 6, 6, {1}), 5: (st2.LEFT_OUT, B[1], 11, 6, 6, {1}), 6: (st2.INVERTED, B[0], 20, 32, 32, {1, 2}),
           7: (st2.INVERTED, B[0], 21, 32, 32, {1, 2}), 8: (st2.INVERTED, B[2], 20, 32, 30, {1, 2, 3}), 9: (st2.INVERTED, B[2], 21, 32, 30, {1, 2, 3})}


def plan(k: int, part: str = ZERO, srl_map: dict = SRL_MAP) -> dict:
    make = st2.plan if k >= FIRST else ste.plan
    return make(part, k, DESIGN, CENSUS, RAM_MAP, srl_map)


def known(**over) -> dict:
    return E.known(**{"srl_map": SRL_MAP, "frames_uniform": E.uniform_frames(SRL_CELLS), **over})


def twin(k: int, srlw: str = MODEL, fault: str = "", part: str = ZERO, **more) -> tuple[dict, T.Run]:
    return E.twin(part, k, srlw, fault, p=plan(k, part), cells=SRL_CELLS, **more)


def judged(k: int, p: dict, r: T.Run, kn: dict | None = None, words=None, plan_words=None, part: str = ZERO) -> dict:
    return JE.judge_run(r.words if words is None else words, known() if kn is None else kn, E.planned(p, r) if plan_words is None else plan_words, part, k)


def clean(k: int, srlw: str = MODEL, part: str = ZERO) -> tuple[dict, T.Run, dict]:
    def make():
        p, r = twin(k, srlw, part=part)
        return p, r, judged(k, p, r, part=part)
    return once(("clean 4.4e round 2", k, srlw, part), make)


def tampered(k: int, change, srlw: str = MODEL) -> dict:
    p, r, _ = clean(k, srlw)
    words = list(r.words)
    change(words, r)
    return judged(k, p, r, words=words)


def real():
    return E.real()


class TheBlock(unittest.TestCase):
    """host/s4_block2.py: the block made, read back, and what is refused."""

    def test_the_words(self):
        F = 0x1821
        flips, named = [(F, 40, 0x8000), (F + 1, b2.second(3), 1)], [(F, b2.second(40), 0x4000), (F, 41, 3)]
        entries = [(F, b2.bit_of(40, 15), (b2.bit_of(b2.second(40), 14),)), (F + 1, b2.bit_of(b2.second(3), 0), ()), (F, st.FLIP_NONE, (b2.bit_of(41, 0), b2.bit_of(41, 1), b2.bit_of(141, 14)))]
        w = b2.write_block([F, F + 1], flips, named, entries)
        self.assertEqual((w[0], w[0].to_bytes(4, "little"), w[1], w[2:6], w[6], w[31], len(w)), (0x32574D53, b"SMW2", 2, [F, F + 1, 0, 0], 4, 3, 32 + 5 * 3))
        self.assertEqual(w[7:19], [F, 40, 0x8000, F + 1, 104, 1, F, 0x100 | 141, 0x4000, F, 0x100 | 41, 3])
        self.assertEqual(w[19:31], [0] * 12)
        self.assertEqual(w[32:], [F, 40 << 8 | 15, 141 << 8 | 14, 0xFFFFFFFF, 0xFFFFFFFF, F + 1, 104 << 8, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF,
                                  F, 0xFFFFFFFF, 41 << 8, 41 << 8 | 1, 141 << 8 | 14])
        block, why = b2.read(w)
        self.assertEqual((why, block["form"], block["fars"], block["places"], block["named"], block["entries"], block["names"]),
                         (None, 2, [F, F + 1], flips, named, [(f, flip) for f, flip, _ in entries], [names for _, _, names in entries]))
        self.assertEqual((b2.second(0), b2.second(100), b2.bit_of(201, 31), b2.DATA_WORDS, b2.ENTRY_WORDS, b2.MAX_NAMES), (101, 201, 201 << 8 | 31, 202, 5, 3))
        self.assertEqual((b2.WBLK2_MAGIC, b2.WP_NAMED, b2.NAME_NONE), (0x32574D53, 0x100, 0xFFFFFFFF))

    def test_what_is_refused_when_a_block_is_made(self):
        F = 0x1821
        ok = dict(fars=[F], flips=[(F, 40, 1)], named=[(F, 141, 2)], entries=[(F, 40 << 8, (141 << 8 | 1,))])
        self.assertEqual(len(b2.write_block(**ok)), 37)
        for change, why in ((dict(entries=[]), "no write"), (dict(fars=[]), "one to"), (dict(fars=[F] * 2), "each once"), (dict(fars=[F, 1, 2, 3, 4]), "one to"),
                            (dict(flips=[(F, w, 1) for w in range(8)]), "at most"), (dict(entries=ok["entries"] * 129), "at most"),
                            (dict(flips=[(F + 1, 40, 1)]), "no place of an address"), (dict(flips=[(F, 202, 1)]), "no place of an address"),
                            (dict(flips=[(F, True, 1)]), "no place of an address"), (dict(named=[(F, 141, 0)]), "no place of an address"),
                            (dict(named=[(F, 141, 2 ** 32)]), "no place of an address"), (dict(flips=[(F, 40, 1), (F, 40, 2)]), "two places of one kind"),
                            (dict(named=[(F, 141, 2), (F, 141, 4)]), "two places of one kind"), (dict(entries=[(F + 1, 40 << 8, ())]), "does not name"),
                            (dict(entries=[(F, 40 << 8 | 1, ())]), "no place of the block allows"), (dict(entries=[(F, 141 << 8 | 1, ())]), "no place of the block allows"),
                            (dict(entries=[(F, 40 << 8, (141 << 8,))]), "name"), (dict(entries=[(F, 40 << 8, (40 << 8,))]), "name"),
                            (dict(entries=[(F, 40 << 8, (141 << 8 | 1,) * 2)]), "name"),
                            (dict(named=[(F, 141, 0xF)], entries=[(F, 40 << 8, tuple(141 << 8 | b for b in range(4)))]), "name"),
                            # a flip or a name is allowed by a place of its own address and its own word, and by no other
                            (dict(fars=[F, F + 1], entries=[(F + 1, 40 << 8, ())]), "no place of the block allows"),
                            (dict(entries=[(F, 41 << 8, ())]), "no place of the block allows"),
                            (dict(fars=[F, F + 1], flips=[(F, 40, 1), (F + 1, 40, 1)], entries=[(F + 1, 40 << 8, (141 << 8 | 1,))]), "lets be named"),
                            (dict(entries=[(F, 40 << 8, (142 << 8 | 1,))]), "lets be named")):
            with self.assertRaises(ValueError, msg=str(change)) as e:
                b2.write_block(**{**ok, **change})
            self.assertIn(why, str(e.exception), change)
        for word, bit in ((202, 0), (-1, 0), (True, 0), (3, 32), (3, -1), (3, True)):
            with self.assertRaises(ValueError):
                b2.bit_of(word, bit)
        for word in (101, -1, True, 3.0):
            with self.assertRaises(ValueError):
                b2.second(word)
        self.assertEqual(len(b2.write_block([F], [(F, 40, 1), (F, 140, 1)], [(F, 40, 1)], [(F, 40 << 8, (40 << 8,))])), 37, "a word may have a place of each kind")

    def test_what_is_refused_when_a_block_is_read(self):
        F = 0x1821
        good = b2.write_block([F], [(F, 40, 1)], [(F, 141, 2)], [(F, 40 << 8, (141 << 8 | 1,)), (F, st.FLIP_NONE, ())])
        self.assertIsNone(b2.read(good)[1])
        counts, place, flip, name = "the write block counts", "that is of no address it names, or of no word of the two frames", "that no place of the block allows", "lets be named"
        for at, value, says in ((0, 0x31574D53, "does not begin with the mark of its second form"), (1, 0, counts + " 0 addresses"), (1, 5, counts + " 5 addresses"), (2, F + 1, place),
                                (6, 9, counts + " 1 addresses, 9 places"), (6, 3, place), (7, F + 1, place), (8, 202, place), (8, 0x200 | 40, place), (9, 0, flip),
                                (11, 0x100 | 202, place), (31, 0, counts + " 1 addresses, 2 places, 0 writes"), (31, 3, "in its second form, with 3 writes, it has 47"),
                                (31, 129, counts + " 1 addresses, 2 places, 129 writes"), (32, F + 1, "which the block does not name"), (33, 40 << 8 | 1, flip),
                                (33, 141 << 8 | 1, flip), (34, 141 << 8, name), (34, 40 << 8, name), (35, 0, name), (38, 40 << 8 | 1, flip), (41, 5, name),
                                (3, F + 9, "holds words where it names no address or no place"), (13, 1, "holds words where it names no address or no place"),
                                (30, 7, "holds words where it names no address or no place")):
            w = list(good); w[at] = value
            block, why = b2.read(w)
            self.assertIsNone(block, (at, value))
            self.assertIn(says, why, (at, value))
        # in a block of two addresses: a flip and a name at the address their place is not of
        two = b2.write_block([F, F + 1], [(F, 40, 1), (F + 1, 41, 1)], [(F, 141, 2)], [(F, 40 << 8, (141 << 8 | 1,)), (F + 1, 41 << 8, ())])
        self.assertIsNone(b2.read(two)[1])
        for at, value, says in ((32, F + 1, flip), (37, F, flip), (39, 141 << 8 | 1, name), (38, 40 << 8, flip), (33, 41 << 8, flip), (34, 140 << 8 | 1, name)):
            w = list(two); w[at] = value
            self.assertIn(says, b2.read(w)[1] or "", (at, value))
        # the stage's judge holds the addresses of such a block to the run's envelope, as it holds those of the first form
        par = [0] * 32
        par[3], par[4], par[s4_judge.P_WRITES] = F, F + 2, 2
        self.assertEqual(s4_judge.block_of(two, par)[1], None)
        for lo, hi, far in ((F + 1, F + 2, F), (F, F + 1, F + 1), (F - 4, F, F)):
            par[3], par[4] = lo, hi
            self.assertEqual(s4_judge.block_of(two, par), (None, f"the write block names {far:#010x}: it or the address after it lies outside the envelope"))
        for words in ([], good[:31], good[:-1], good + [0], [str(x) for x in good], [float(x) for x in good], good[:5] + [True] + good[6:]):
            self.assertIsNone(b2.read(words)[0])
        # a word is a number of 32 bits: a count below zero would otherwise count from the block's end
        none = b2.write_block([F], [], [], [(F, st.FLIP_NONE, ())])
        self.assertEqual(b2.read(none), ({"form": 2, "fars": [F], "places": [], "named": [], "entries": [(F, st.FLIP_NONE)], "names": [()]}, None))
        for at, value in ((st.WB_N_PLACES, -1), (st.WB_N_PLACES, -10), (5, -1), (5, 1 << 32), (32, F - (1 << 32)), (0, b2.WBLK2_MAGIC + (1 << 32))):
            w = list(none); w[at] = value
            self.assertEqual(b2.read(w), (None, "the write block is not a list of words"), (at, value))
        w = list(none); w[5] = (1 << 32) - 1                 # the largest word is a word: refused for what it says, not for what it is
        self.assertEqual(b2.read(w), (None, "the write block holds words where it names no address or no place"))


class TheRuns(unittest.TestCase):
    """host/s4_4e2_states.py over the stored map and over the made-up one."""

    def setUp(self) -> None:
        H9.prepared()

    def test_the_six_runs_of_the_stored_map(self):
        design, census, ram_map, srl_map = real()
        runs = st2.runs(census, srl_map)
        self.assertEqual([(r["run"], r["kind"], f"{r['address']:#010x}", r["word"], len(r["places"]), len({p["cell"] for p in r["places"]}), f"{r['next']:#010x}",
                           r["column_after"], sorted({len(p["named"]) for p in r["places"]})) for r in runs],
                         [(4, "left out", "0x00001821", 40, 6, 6, "0x00001822", None, [1]), (5, "left out", "0x00001821", 41, 6, 6, "0x00001822", None, [1]),
                          (6, "inverted", "0x00001820", 40, 32, 32, "0x00001821", None, [1, 2]), (7, "inverted", "0x00001820", 41, 32, 32, "0x00001821", None, [1, 2]),
                          (8, "inverted", "0x00001822", 40, 32, 30, "0x00001823", None, [1, 2, 3]), (9, "inverted", "0x00001822", 41, 32, 30, "0x00001823", None, [1, 2, 3])])
        self.assertEqual((len(runs), JE.RUNS_2, len(JE.LOG_ACCESSES_2), st2.ROUND, st2.PARTS, list(JE.SETS_2)), (6, 6, 6, 2, ("zero",), [f"s4_4ez{k}" for k in range(4, 10)]))
        self.assertEqual([p["cell"] for p in runs[0]["places"]], [7, 15, 23, 39, 47, 55])
        self.assertEqual({p["inverted"] for r in runs[:2] for p in r["places"]} | {not p["inverted"] for r in runs[2:] for p in r["places"]}, {False})
        by = st2.every_place(census, srl_map)
        self.assertEqual((len(by), sorted(set(by.values()))), (256, [(1, k) for k in range(4)] + [(2, k) for k in range(4, 10)]))
        self.assertEqual([sum(1 for v in by.values() if v == (2, k)) for k in range(4, 10)], [6, 6, 32, 32, 32, 32])
        # the three names of an inverted place of output 0: itself, the cell's other inverted place beside it, and the place that reads as it is in the frame after
        three = [p for p in runs[4]["places"] if len(p["named"]) == 3]
        self.assertEqual(([p["cell"] for p in three], {p["output"] for p in three}), ([0, 0, 32, 32], {0}))
        for p in three:
            self.assertEqual([(q["inverted"], q["address"] - p["address"]) for q in p["names"]], [(True, 0), (True, 0), (False, 1)])
            self.assertIn(p["flip"], p["named"])
        for r in runs:
            for p in r["places"]:
                self.assertEqual(p["flip"], p["word"] << 8 | p["bit"])
                self.assertEqual((p["flip"] in p["named"], len(p["named"]), len(set(p["named"]))), (p["inverted"], len(p["names"]), len(p["names"])))
                for q, name in zip(sorted(p["names"], key=lambda q: b2.bit_of(q["word_of_the_two_frames"], q["bit"])), p["named"]):
                    self.assertEqual((q["cell"], q["address"] in (r["address"], r["next"]), name), (p["cell"], True, ((q["address"] != r["address"]) * 101 + q["word"]) << 8 | q["bit"]))

    def test_the_six_sets_are_the_plans(self):
        design, census, ram_map, srl_map = real()
        self.assertEqual({n for n, m in s1a_run.STAGES.items() if "s4_4e2" in m}, set(JE.SETS_2))
        for name, layout in JE.SETS_2.items():
            with self.subTest(set=name):
                exp = json.loads(s1a_run.STAGES[name]["expected"].read_text())
                p = st2.plan(layout.KIND, layout.RUN, design, census, ram_map, srl_map)
                par = [int(w, 16) for w in exp["params"]]
                self.assertEqual((par[2], par[7], par[16], par[18], par[19], par[20]), (10, 3, len(p["reads"]), len(p["entries"]), p["may_write"], p["writes"]))
                self.assertEqual([int(w, 16) for w in exp["list"]], s2_2_shares.list_words(p["reads"]))
                self.assertEqual([int(w, 16) for w in exp["acc"]], p["acc"])
                self.assertEqual([int(w, 16) for w in exp["wblk"]], p["wblk"])
                self.assertEqual((exp["records"], exp["result_words"], exp["image_sha256"], exp["image_bytes"]), (p["records"], p["result_words"], T.IMAGE_SHA256, T.IMAGE_BYTES))
                self.assertEqual(exp["console"][1], "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"]))
                m = s1a_run.STAGES[name]
                self.assertIs(m["judge"], layout)
                self.assertEqual((m["s4"], m["s4_4e2"], m["s4_0"], m["census"], layout.KIND, layout.RUN >= FIRST), (ZERO, layout.RUN, s1a_run.S4_0_VERDICT, s2_2_shares.CENSUS, ZERO, True))
                for other in ("s4_3", "s4_4", "s4_4c", "s4_4e", "fours", "second_frame"):
                    self.assertNotIn(other, m)
                self.assertEqual((layout.STAGE, layout.REC, layout.HDR, layout.LOG_ACCESSES, layout.LOG_ACCESSES), (10, 480, p["hdr"], len(p["log"]), JE.LOG_ACCESSES_2[layout.RUN - FIRST]))
                self.assertGreaterEqual(layout.MAX_RECORDS, p["records"])
                # the block: of the second form, one address, the run's word for flips, and the words of the two frames in which names lie
                block, why = b2.read(p["wblk"])
                self.assertEqual((why, block["fars"], block["places"], block["named"]), (None, [p["write"]["address"]], [(p["write"]["address"], p["write"]["word"], p["write"]["mask"])],
                                                                                         p["write"]["may_be_named"]))
                self.assertEqual((block["entries"], block["names"]), (p["write_list"], p["names"]))
                self.assertEqual((p["write_list"], p["names"]), ([(p["write"]["address"], q["flip"]) for q in p["places"] for _ in range(2)], [q["named"] for q in p["places"] for _ in range(2)]))
                self.assertEqual(sorted({name >> 8 for names in p["names"] for name in names}), [word for _, word, _ in p["write"]["may_be_named"]])
                for far, word, mask in p["write"]["may_be_named"]:
                    self.assertEqual(mask, sum({1 << (name & 0xFF) for names in p["names"] for name in names if name >> 8 == word}))
                self.assertEqual((p["round"], p["runs"], p["value"], {q["bit_before"] for q in p["places"]}), (2, 6, 0, {int(layout.RUN >= 6)}))
                kn = s1a_run.known_for(name)
                self.assertEqual((sorted(kn["frames_uniform"]), kn["srl_map"] == srl_map, kn["cor1_in_s4_0"]), (["from", "one", "zero"], True, "0x00000000"))
        self.assertEqual(json.loads(s1a_run.STAGES["s4_4ez4"]["expected"].read_text())["stage"],
                         "S4.4e, round 2, run 4 with the registers all zero: 32 shifts, then the 6 places of word 40 of 0x00001821 that read as they are and that round 1 "
                         "left out, each turned over by a write and by a second, each write naming the bits of its two frames that reading C is not held in")
        self.assertEqual(json.loads(s1a_run.STAGES["s4_4ez9"]["expected"].read_text())["stage"],
                         "S4.4e, round 2, run 9 with the registers all zero: 32 shifts, then the 32 places of word 41 of 0x00001822 that read an output inverted, each "
                         "turned over by a write and by a second, each write naming the bits of its two frames that reading C is not held in")
        sets, knowns = CH.the_part(ZERO, 2)
        self.assertEqual(([s["stage"][:22] for s in sets], len(knowns), CH.whole(sets, knowns, 2), CH.whole(sets, knowns) != ""),
                         ([f"S4.4e, round 2, run {k} " for k in range(4, 10)], 6, "", True))

    def test_the_made_up_map_has_the_shape_of_the_stored_one(self):
        runs = st2.runs(CENSUS, SRL_MAP)
        self.assertEqual({r["run"]: (r["kind"], r["address"], r["word"], len(r["places"]), len({p["cell"] for p in r["places"]}), {len(p["named"]) for p in r["places"]}) for r in runs}, MADE_UP)
        self.assertEqual([len(r["places"]) for r in ste.runs(CENSUS, SRL_MAP)], [26, 26, 32, 32])
        self.assertEqual([len(plan(k)["log"]) for k in MADE_UP], list(JE.LOG_ACCESSES_2), "a result of the twin has the layout of the board's")
        self.assertEqual(len(st2.every_place(CENSUS, SRL_MAP)), 256)

    def test_what_is_refused(self):
        for k in (0, 3, 10, -1, True, "4", 4.0, None):
            with self.assertRaises(ValueError, msg=repr(k)) as e:
                st2.plan(ZERO, k, DESIGN, CENSUS, RAM_MAP, SRL_MAP)
            self.assertIn("round 2 has the runs 4 to 9", str(e.exception))
        with self.assertRaises(ValueError) as e:
            st2.plan("two", 4, DESIGN, CENSUS, RAM_MAP, SRL_MAP)
        self.assertIn("no part 'two'", str(e.exception))
        self.assertEqual((st2.plan(ONE, 4, DESIGN, CENSUS, RAM_MAP, SRL_MAP)["value"], {q["bit_before"] for q in st2.plan(ONE, 6, DESIGN, CENSUS, RAM_MAP, SRL_MAP)["places"]}), (1, {0}),
                         "the program takes either value; round 2 is built for one")
        # a cell with four places in the two frames: a write of one of its inverted places would name four bits
        four = E.as_map(SRL_CELLS + [(0, 0, B[3], 20, 0, 1)])
        with self.assertRaises(ValueError) as e:
            st2.runs(CENSUS, four)
        self.assertIn("would name 4 bits; a write names at most 3", str(e.exception))
        with self.assertRaises(ValueError):
            st2.runs(CENSUS, E.as_map([c for c in SRL_CELLS if c[5]]))       # round 1's rule refuses a map with no place that reads as it is
        last = max(s2_2_shares.layout(CENSUS)["block0"])
        with self.assertRaises(ValueError):             # an inverted place in a frame that is not of the registers' column
            st2.runs(CENSUS, E.as_map(SRL_CELLS + [(1, 0, last, 20, 31, 1)]))

    def test_the_numbers_of_a_plan_are_the_run_s(self):
        for k in MADE_UP:
            p, r, v = clean(k)
            self.assertEqual((p["records"], p["result_words"], v["run"]["went_through"]), (r.n_records, len(r.words), True), k)
        real_ = st.RESULT_MAX_WORDS                          # and a result that would not fit its area is refused
        words = plan(4)["result_words"]
        try:
            st.RESULT_MAX_WORDS = words
            self.assertEqual(plan(4)["result_words"], words, "one that just fits is planned")
            st.RESULT_MAX_WORDS = words - 1
            with self.assertRaisesRegex(ValueError, f"the result would have {words} words; its area holds {words - 1}"):
                plan(4)
        finally:
            st.RESULT_MAX_WORDS = real_

    def edge(self) -> dict:
        """The made-up map with one more inverted place, in the last frame of the registers' column."""
        column = st.column_of(CENSUS, st.frames_of(SRL_MAP))
        return E.as_map(SRL_CELLS + [(31, 0, max(column), 20, 0, 1)])

    def test_an_inverted_place_in_the_last_frame_of_the_column(self):
        column = st.column_of(CENSUS, st.frames_of(SRL_MAP))
        rs = st2.runs(CENSUS, self.edge())
        self.assertEqual([(r["run"], r["address"], r["next"], r["column_after"] is None) for r in rs],
                         [(4, B[1], B[2], True), (5, B[1], B[2], True), (6, B[0], B[1], True), (7, B[0], B[1], True), (8, B[2], B[3], True), (9, B[2], B[3], True),
                          (10, max(column), 0xB80, False)])
        after = rs[-1]["column_after"]
        self.assertEqual((B[3], len(column), min(after), len(after), 0xB80 in column), (max(column), 6, 0xB80, 30, False), "the address after it is the first of the column after")
        p = st2.plan(ZERO, 10, DESIGN, CENSUS, RAM_MAP, self.edge())
        self.assertEqual((p["write"]["column_after"], p["write"]["next"], sum(n for _, n in p["reads"]) - sum(n for _, n in plan(8)["reads"])), (after, 0xB80, 30),
                         "and the frames of that column are read in every state")

    def test_the_command_prints_the_runs(self):
        def said() -> list[str]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(st2.main(["s4_4e2_states.py"]), 0)
            return out.getvalue().splitlines()
        lines = said()
        self.assertEqual(len(lines), 7)
        self.assertEqual(lines[0], "s4_4ez4: the registers all zero; left out; 0x00001821 word 40, 6 places (cells 7 to 55, 6 cells), each write naming 1 bit(s) — 1 word(s) of the two "
                                   "frames hold names; 12 writes, 0x00001822 after it; 3560 entries (3543 accesses), 24 reads a state (72 frames), may write 0x01101000, "
                                   "144 records, result 76286 words (305144 bytes); the block has 92 words")
        self.assertEqual(lines[4], "s4_4ez8: the registers all zero; inverted; 0x00001822 word 40, 32 places (cells 0 to 58, 30 cells), each write naming 1 or 2 or 3 bit(s) — 2 word(s) "
                                   "of the two frames hold names; 64 writes, 0x00001823 after it; 13752 entries (13683 accesses), 24 reads a state (72 frames), may write 0x01101000, "
                                   "404 records, result 221366 words (885464 bytes); the block has 352 words")
        self.assertEqual(lines[6], "the two rounds write 256 places: 116 in round 1, 140 in round 2")
        # with the made-up device in the place of the stored documents, and an inverted place at the column's edge
        real_ = st2.runs, st2.plan, st2.every_place
        st2.runs = lambda census, srl_map: real_[0](CENSUS, self.edge())
        st2.plan = lambda part, k, design, census, ram_map, srl_map: real_[1](part, k, DESIGN, CENSUS, RAM_MAP, self.edge())
        st2.every_place = lambda census, srl_map: real_[2](CENSUS, self.edge())
        try:
            lines = said()
        finally:
            st2.runs, st2.plan, st2.every_place = real_
        self.assertEqual((len(lines), [" — in the column after" in x for x in lines]), (8, [False] * 6 + [True, False]))
        self.assertEqual((lines[6][:120], lines[7]), ("s4_4ez10: the registers all zero; inverted; 0x00000b05 word 20, 1 places (cells 31 to 31, 1 cells), each write naming 1 bit"[:120],
                                                      "the two rounds write 257 places: 116 in round 1, 141 in round 2"))
        self.assertIn("2 writes, 0x00000b80 after it — in the column after; ", lines[6])

    def test_lists_that_do_not_agree(self):
        real_ = ste.accesses
        ste.accesses = lambda part, design, n: real_(part, design, n - 1)
        try:
            with self.assertRaisesRegex(ValueError, "the list of accesses has 10 writes and the write list 12"):
                st2.plan(ZERO, 4, DESIGN, CENSUS, RAM_MAP, SRL_MAP)
        finally:
            ste.accesses = real_

    def test_an_inverted_place_with_no_frame_after_it(self):
        lay = s2_2_shares.layout(CENSUS)
        last = max(lay["block0"])
        self.assertEqual(s2_2_shares.register_after(lay, last, 0), last, "the made-up device's last frame of block type 0: the register stands still")
        # the registers' places in the last column: round 1's rule has a run, and the inverted place lies in the last frame
        at_the_end = E.as_map([(0, 0, last - 1, 10, 0, 0), (0, 0, last, 20, 0, 1), (1, 0, last - 1, 10, 1, 0)])
        self.assertEqual([(r["address"], r["word"], len(r["places"])) for r in ste.runs(CENSUS, at_the_end)], [(last - 1, 10, 1)])
        with self.assertRaisesRegex(ValueError, f"the census has no address of block type 0 after {last:#010x}"):
            st2.runs(CENSUS, at_the_end)
        # A register that goes on into another block type: no census here has that after a frame of block type 0 (as in
        # tests/test_s4_4_host.py), so the census's answer is made up — for the frame of the inverted places only.
        real_ = s2_2_shares.register_after
        s2_2_shares.register_after = lambda lay_, far, frames: 0x00800000 if far == B[0] else real_(lay_, far, frames)
        try:
            self.assertEqual(len(ste.runs(CENSUS, SRL_MAP)), FIRST)
            with self.assertRaisesRegex(ValueError, f"the census has no address of block type 0 after {B[0]:#010x}"):
                st2.runs(CENSUS, SRL_MAP)
        finally:
            s2_2_shares.register_after = real_

    def test_a_frame_with_places_of_both_kinds(self):
        """An inverted place in a frame of places that read as they are: its run writes that place and no other of the
        frame, and each place is still written by one run."""
        mixed = E.as_map(SRL_CELLS + [(31, 0, B[1], 30, 0, 1)])
        rs = st2.runs(CENSUS, mixed)
        self.assertEqual([(r["run"], r["kind"], r["address"], r["word"], len(r["places"])) for r in rs],
                         [(4, st2.LEFT_OUT, B[1], 10, 7), (5, st2.LEFT_OUT, B[1], 11, 6), (6, st2.INVERTED, B[0], 20, 32), (7, st2.INVERTED, B[0], 21, 32),
                          (8, st2.INVERTED, B[1], 30, 1), (9, st2.INVERTED, B[2], 20, 32), (10, st2.INVERTED, B[2], 21, 32)])
        self.assertEqual([(q["inverted"], q["word"], q["bit"], q["named"]) for q in rs[4]["places"]], [(True, 30, 0, (b2.bit_of(10, 15), b2.bit_of(30, 0)))])
        self.assertEqual(len(st2.every_place(CENSUS, mixed)), len(SRL_CELLS) + 1)

    def test_every_place_is_written_by_one_run_of_the_two_rounds(self):
        saved = st2.runs
        try:
            st2.runs = lambda census, srl_map: saved(census, srl_map)[:-1]
            with self.assertRaises(ValueError) as e:
                st2.every_place(CENSUS, SRL_MAP)
            self.assertIn("32 place(s) of the stored map are written by no run of either round", str(e.exception))
            st2.runs = lambda census, srl_map: saved(census, srl_map) + saved(census, srl_map)[:1]
            with self.assertRaises(ValueError) as e:
                st2.every_place(CENSUS, SRL_MAP)
            self.assertIn("is written by two runs", str(e.exception))
        finally:
            st2.runs = saved


def row_of(v: dict, cell: int, n: int = 0) -> dict:
    return [row for row in v["table"] if row["cell"] == cell][n]


class OnTheTwin(unittest.TestCase):
    """The judge of S4.4e over runs of round 2."""

    def test_the_places_round_1_left_out(self):
        p, r, v = clean(4)
        run = v["run"]
        self.assertEqual((r.status, v["verdict"], v["problems"], run["round"], run["kind"], run["part"], run["run"], run["runs"]), (1, "PASS", [], 2, "left out", "zero", 4, 6))
        self.assertEqual((run["places_asked"], run["places_as_said"], run["places_not_as_said"], run["every_place_as_said"], run["stopped_at_reading_c"], run["bit_5_as_said"],
                          run["the_frames_with_the_last_place_turned_over_are_as_said"], run["address"], run["word"]), (6, 6, [], True, None, True, True, f"{B[1]:#010x}", 10))
        self.assertEqual((v["write_block"]["form"], v["write_block"]["places"], v["write_block"]["places_that_may_be_named"], len(v["writes"])), (2, 1, 1, 12))
        for row, place in zip(v["table"], p["places"]):
            self.assertEqual((row["as_said"], row["not_as_said"], row["bit"], row["reading_c"]),
                             (True, [], {"before_the_first_write": 0, "after_the_first_write": 1, "before_the_second_write": [1, 1], "after_the_second_write": 0},
                              {"is_reading_b": [False, False], "bits_not_as_sent": [1, 1]}))
            self.assertEqual(row["names"], [f"{B[2]:#010x}/20/{place['names'][0]['bit']} inverted"])
            last = place is p["places"][-1]             # one set of readings after a write; with the last place turned over the frames are read, and the readings made around them
            self.assertEqual([[(o["register"], o["output"]) for o in s] for s in row["the_design_read_otherwise"]["turned_over"]], [[(place["register"], place["output"])]] * (3 if last else 1))
        for w in v["writes"]:
            self.assertEqual((w["c_is_what_was_sent"], w["c_is_what_was_sent_but_for_bits_named"], w["c_differs_in_bits"], w["c_differs_in_bits_not_named"],
                              [x["named"] for x in w["c_differs"]], len(w["names"]), w["names"][0]["frame"]), (False, True, 1, 0, [True], 1, "the one after it"))
        # the same under the twin as it is by default: what an inverted place does is not asked in these two runs
        self.assertEqual(clean(4, "")[2]["run"]["every_place_as_said"], True)

    def test_the_inverted_places(self):
        for k in (6, 8):
            p, r, v = clean(k)
            run = v["run"]
            self.assertEqual((r.status, v["verdict"], v["problems"], run["round"], run["kind"], run["run"]), (1, "PASS", [], 2, "inverted", k))
            self.assertEqual((run["places_asked"], run["places_as_said"], run["every_place_as_said"], run["the_frames_with_the_last_place_turned_over_are_as_said"],
                              run["bit_5_as_said"], len(v["writes"])), (32, 32, True, True, True, 64))
            for row, place in zip(v["table"], p["places"]):
                self.assertEqual((row["as_said"], row["bit"], row["reading_c"], row["the_design_read_otherwise"]["turned_over"], row["the_design_read_otherwise"]["after_the_second_write"]),
                                 (True, {"before_the_first_write": 1, "after_the_first_write": 1, "before_the_second_write": [1, 1], "after_the_second_write": 1},
                                  {"is_reading_b": [True, True], "bits_not_as_sent": [1, 1]}, [[]] * (3 if place is p["places"][-1] else 1), [[]] * (2 if place is p["places"][-1] else 1)))
                self.assertEqual(len(row["names"]), len(place["named"]))
                self.assertIn(f"{place['address']:#010x}/{place['word']}/{place['bit']} inverted", row["names"])
            self.assertEqual(sorted({len(row["names"]) for row in v["table"]}), sorted(MADE_UP[k][5]))
            self.assertEqual({w["bit_at_the_place_before"] for w in v["writes"]} | {w["bit_at_the_place_after"] for w in v["writes"]}, {1}, "every write found the place as loaded")
            self.assertEqual({f["bits_other_than_the_base"] for f in v["frames"]["states"]}, {0})

    def test_an_inverted_place_that_keeps_the_write_is_not_as_said(self):
        """The twin as it is by default: an inverted place written is kept and its output turns, as a place that reads
        as it is. The run goes through — every bit that is not what was sent is named or as sent — and passes; no
        place is as said, and the lines say what was otherwise."""
        p, r, v = clean(6, "")
        run = v["run"]
        self.assertEqual((r.status, v["verdict"], run["places_asked"], run["places_as_said"], len(run["places_not_as_said"]), run["every_place_as_said"],
                          run["the_frames_with_the_last_place_turned_over_are_as_said"]), (1, "PASS", 32, 0, 32, False, False))
        row = v["table"][0]
        self.assertEqual(row["not_as_said"], ["after the first write reading C is not reading B in every bit: the place, or another bit of the two frames, changed",
                                              "after the first write the design read 1 output(s) otherwise than the part's value",
                                              "after the first write the two frames of reading C are not the stored ones",
                                              "after the second write reading C is not reading B in every bit: the place, or another bit of the two frames, changed",
                                              "before the second write the place does not read as it did before the first: it kept the write"])
        self.assertEqual((row["bit"]["before_the_second_write"], row["reading_c"]["is_reading_b"]), ([0, 0], [False, False]))

    def test_a_place_left_out_whose_partner_does_not_follow(self):
        """`alone`: the place written turns and the other place of its cell does not. The bit the write names is then
        what was sent; nothing ends the run, and the place is not as said."""
        p, r, v = clean(4, "alone")
        self.assertEqual((r.status, v["verdict"], v["run"]["places_as_said"], v["run"]["every_place_as_said"]), (1, "PASS", 0, False))
        self.assertEqual(v["table"][0]["not_as_said"], ["after the first write the two frames of reading C are not the stored ones but for the place and the other places of its cell there",
                                                        "reading C is not other than what was sent in just the bits the write names, at both writes"])
        self.assertEqual((v["table"][0]["reading_c"], v["writes"][0]["c_is_what_was_sent"]), ({"is_reading_b": [False, False], "bits_not_as_sent": [0, 0]}, True))

    def test_a_bit_that_is_not_named_is_a_stop_and_a_named_outcome(self):
        """A place that reads as it is and does not keep its write: the place itself is not what was sent, and no
        write names its own place. And a bit beside an inverted place."""
        p, r, v = clean(4, "unkept")
        self.assertEqual((r.status, v["verdict"], v["run"]["a_named_outcome"], v["run"]["places_asked"]), (0xB42, "FAIL", True, 0))
        self.assertEqual(v["problems"], ["the run stopped at reading C of write 0 (cell 6): 1 bit(s) of the two frames are not what was sent, the place itself among them; 1 of them the "
                                         "write did not name — a finding section 63 names for this round, and a stop: nothing was written after it, and the board is to be switched "
                                         "off and on"])
        self.assertEqual((v["run"]["stopped_at_reading_c"]["bits_not_as_sent"], v["run"]["stopped_at_reading_c"]["bits_not_named"]), (1, 1))
        p, r = twin(6, fault="wother@3")
        v = judged(6, p, r)
        stop = v["run"]["stopped_at_reading_c"]
        self.assertEqual((r.status, v["verdict"], v["run"]["a_named_outcome"], stop["write"], stop["bits_not_as_sent"], stop["bits_not_named"], v["run"]["places_asked"]),
                         (0xB42, "FAIL", True, 2, 2, 1, 1))
        self.assertIn("2 bit(s) of the two frames are not what was sent, the place itself among them; 1 of them the write did not name", v["problems"][0])
        # the table counts every bit in which reading C is not what was sent; the write's own list holds 64 of them at most
        p, r, v = clean(4, "unkept")
        self.assertEqual((v["table"][0]["reading_c"], len(v["writes"][0]["c_differs"])), ({"is_reading_b": [True, None], "bits_not_as_sent": [1, None]}, 1))
        at = r.hb + v["writes"][0]["records"][3] * T.REC + T.DATA + T.FRAME

        def three_words_more(w, r_):
            for word in (60, 61, 62):
                w[at + word] ^= 0xFFFFFFFF
        v = tampered(4, three_words_more, "unkept")
        self.assertEqual((v["run"]["stopped_at_reading_c"]["bits_not_as_sent"], v["writes"][0]["c_differs_in_bits"], len(v["writes"][0]["c_differs"]), v["table"][0]["reading_c"]),
                         (97, 97, 64, {"is_reading_b": [False, None], "bits_not_as_sent": [97, None]}))

    def test_a_run_of_round_1_says_nothing_of_names(self):
        p, r, v = E.clean(ZERO, 0)
        self.assertEqual((v["run"]["round"], "kind" in v["run"], "form" in v["write_block"], "names" in v["table"][0], "reading_c" in v["table"][0],
                          "names" in v["writes"][0], "c_is_what_was_sent_but_for_bits_named" in v["writes"][0]), (1, False, False, False, False, False, False))


class NotTheStepsOwn(unittest.TestCase):
    def test_a_run_of_another_run_or_with_another_block(self):
        p, r, _ = clean(4)
        v = judged(5, p, r)
        self.assertTrue(has(v, "the write block is not the one the step has for this run: one address, one place with the mask of the bits written, each place's flip twice, "
                               "each with the bits it names, and the places whose bits may be named"))
        self.assertEqual(v["verdict"], "FAIL")
        v = judged(6, p, r)
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this run of this part"))
        v = judged(4, p, r, part=ONE)
        self.assertTrue(has(v, "the list of accesses is not the one the step has for this run of this part"))
        # the block of the run with one name taken out, or one more: the result is another run's
        for change in (lambda w: w.__setitem__(34, b2.NAME_NONE), lambda w: w.__setitem__(35, w[34])):
            words = list(p["wblk"]); change(words)
            v = judged(4, p, r, plan_words=E.planned(p, r, wblk=words))
            self.assertEqual(v["verdict"], "FAIL", "a block that is not the plan's")
        # a block of the first form with the same flips: no name, so the first reading C is a stop the result does not show
        first_form = st.write_block([B[1]], [(B[1], 10, p["write"]["mask"])], p["write_list"])
        v = judged(4, p, r, plan_words=E.planned(p, r, wblk=first_form))
        self.assertTrue(has(v, "the write block is not the one the step has for this run"))
        self.assertEqual(v["verdict"], "FAIL")

    def test_what_is_known_is_missing(self):
        p, r, _ = clean(4)
        for name in ("srl_map", "census", "frames_uniform"):
            v = judged(4, p, r, kn=known(**{name: None}))
            self.assertEqual(v["verdict"], "FAIL", name)


class Tampered(unittest.TestCase):
    """A result changed after the run: what the judges make of it."""

    def test_reading_c_of_a_place_left_out(self):
        p, r, v0 = clean(4)
        c = v0["writes"][0]["records"][3]
        place = p["places"][0]
        partner = place["names"][0]

        def at(frame: int, word: int) -> int:
            return frame_at(r, c, frame, word)
        # the named bit made what was sent: nothing ends the run, and the place is not as said
        v = tampered(4, lambda w, r_: w.__setitem__(at(1, partner["word"]), w[at(1, partner["word"])] ^ 1 << partner["bit"]))
        self.assertEqual((v["verdict"], row_of(v, place["cell"])["as_said"], v["writes"][0]["c_is_what_was_sent"]), ("PASS", False, True))
        self.assertIn("reading C is not other than what was sent in just the bits the write names, at both writes", row_of(v, place["cell"])["not_as_said"])
        # a bit beside it, which no write names: the stage's judge says the records imply a stop the header does not have
        for frame, word, bit in ((1, partner["word"], partner["bit"] ^ 1), (0, partner["word"], partner["bit"]), (1, partner["word"] + 1, partner["bit"]), (0, 3, 3)):
            v = tampered(4, lambda w, r_: w.__setitem__(at(frame, word), w[at(frame, word)] ^ 1 << bit))
            self.assertEqual(v["verdict"], "FAIL", (frame, word, bit))
            self.assertEqual((v["writes"][0]["c_is_what_was_sent_but_for_bits_named"], v["writes"][0]["c_differs_in_bits_not_named"]), (False, 1))
            self.assertFalse(v["run"]["a_named_outcome"], "the header says the run went through: that is not the named outcome")

    def test_reading_c_of_the_second_write_of_a_place_left_out(self):
        p, r, v0 = clean(4)
        place = p["places"][0]
        partner = place["names"][0]
        c = v0["writes"][1]["records"][3]
        at = frame_at(r, c, 1, partner["word"])
        v = tampered(4, lambda w, r_: w.__setitem__(at, w[at] ^ 1 << partner["bit"]))     # the named bit made what was sent, at the second write only
        row = row_of(v, place["cell"])
        self.assertEqual((v["verdict"], row["as_said"], row["reading_c"]["bits_not_as_sent"], [w["c_is_what_was_sent"] for w in v["writes"][:2]]), ("PASS", False, [1, 0], [False, True]))
        self.assertIn("reading C is not other than what was sent in just the bits the write names, at both writes", row["not_as_said"])

    def test_the_bit_before_the_first_write_of_an_inverted_place(self):
        p, r, v0 = clean(6)
        place = p["places"][2]
        a, b = v0["writes"][4]["records"][:2]

        def change(w, r_):
            for rec in (a, b):
                w[frame_at(r, rec, 0, place["word"])] ^= 1 << place["bit"]
        v = tampered(6, change)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(has(v, "write 4: the bit at the place reads 0 before it; over an output that holds 0 a place that reads it inverted holds 1"))
        p4, r4, v4 = clean(4)                                # and of a place that reads as it is
        place = p4["places"][1]
        a, b = v4["writes"][2]["records"][:2]

        def change4(w, r_):
            for rec in (a, b):
                w[frame_at(r4, rec, 0, place["word"])] ^= 1 << place["bit"]
        self.assertTrue(has(tampered(4, change4), "write 2: the bit at the place reads 1 before it; over an output that holds 0 a place that reads as it is holds 0"))

    def test_reading_c_of_an_inverted_place(self):
        p, r, v0 = clean(8)
        k = next(i for i, q in enumerate(p["places"]) if len(q["named"]) == 3)
        place = p["places"][k]
        c = v0["writes"][2 * k]["records"][3]
        for q in place["names"]:
            j = int(q["address"] != place["address"])
            v = tampered(8, lambda w, r_: w.__setitem__(frame_at(r, c, j, q["word"]), w[frame_at(r, c, j, q["word"])] ^ 1 << q["bit"]))
            row = v["table"][k]
            self.assertEqual((v["verdict"], row["as_said"], row["reading_c"]["is_reading_b"]), ("PASS", False, [False, True]), q)
            self.assertIn("after the first write reading C is not reading B in every bit: the place, or another bit of the two frames, changed", row["not_as_said"])
            self.assertEqual(len(v["run"]["places_not_as_said"]), 1)
        v = tampered(8, lambda w, r_: w.__setitem__(frame_at(r, c, 0, place["word"] + 1), w[frame_at(r, c, 0, place["word"] + 1)] ^ 1 << place["bit"]))
        self.assertEqual((v["verdict"], v["writes"][2 * k]["c_differs_in_bits_not_named"]), ("FAIL", 1))

    def test_what_the_design_read_between_the_writes_of_an_inverted_place(self):
        p, r, v0 = clean(6)
        place = p["places"][5]
        at = E.readings(p, r, "SRL_DATA")[32 * (3 + 2 * 5) + place["output"]]   # three sets before any write, then one after each: the set after the place's first write, its own output
        v = tampered(6, lambda w, r_: w.__setitem__(E.LOG + 2 * at + 1, w[E.LOG + 2 * at + 1] ^ 1 << place["register"]))
        row = v["table"][5]
        self.assertEqual((v["verdict"], row["as_said"], row["not_as_said"]), ("PASS", False, ["after the first write the design read 1 output(s) otherwise than the part's value"]))
        # after its second write
        at = E.readings(p, r, "SRL_DATA")[32 * (4 + 2 * 5) + place["output"]]
        v = tampered(6, lambda w, r_: w.__setitem__(E.LOG + 2 * at + 1, w[E.LOG + 2 * at + 1] ^ 1 << place["register"]))
        row = v["table"][5]
        self.assertEqual((v["verdict"], row["as_said"], row["not_as_said"]), ("PASS", False, ["after the second write the design read 1 output(s) otherwise than the part's value"]))
        # the last place of a run has three sets of readings after its first write and two after its second — the frames are read between them: each is compared
        n = len(p["places"])
        last = p["places"][-1]
        self.assertEqual(len(E.readings(p, r, "SRL_DATA")), 32 * (2 * n + 6))
        for s, said in ((3 + 2 * (n - 1), "first"), (4 + 2 * (n - 1), "first"), (5 + 2 * (n - 1), "first"), (6 + 2 * (n - 1), "second"), (7 + 2 * (n - 1), "second")):
            at = E.readings(p, r, "SRL_DATA")[32 * s + last["output"]]
            v = tampered(6, lambda w, r_: w.__setitem__(E.LOG + 2 * at + 1, w[E.LOG + 2 * at + 1] ^ 1 << last["register"]))
            self.assertEqual((v["verdict"], v["table"][-1]["as_said"], v["table"][-1]["not_as_said"]),      # after the run's last write the outputs are held: the run is to end as it began
                             ("PASS" if said == "first" else "FAIL", False, [f"after the {said} write the design read 1 output(s) otherwise than the part's value"]), s)


def the_set(k: int) -> tuple[dict, dict]:
    """The set of a run of round 2 as the build writes it, with the lists of the made-up device in the place of the
    board's and the word for COR1 as the run script fills it in."""
    name, p = ste.set_name(ZERO, k), plan(k)
    exp = s1a_run.with_cor1(name, json.loads(s1a_run.STAGES[name]["expected"].read_text()), {"cor1_in_s4_0": H.COR1})
    par = list(exp["params"])
    for i, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
        par[i] = f"{v:08x}"
    return p, dict(exp, params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])], acc=[f"{w:08x}" for w in p["acc"]],
                   wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                   console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])


def run_e(k: int, srlw: str = MODEL, fault: str = "", out: Path | None = None, bit5: bool = True):
    """A run of either round through the run script, on the pretend board, over the made-up device."""
    name = ste.set_name(ZERO, k)
    p, exp = the_set(k)
    out = Path(scratch_dirs.mkdtemp(prefix="smout44e2_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    (out / "wblk.bin").write_bytes(s1a_run.wblk_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"), wblk_file=str(out / "wblk.bin"))
    tmp = Path(scratch_dirs.mkdtemp(prefix="smsrl44e2_"))
    (tmp / "srlmap.txt").write_text("".join("%d %d %x %d %d %d\n" % c for c in SRL_CELLS))
    env = {"SM_SRLMAP": str(tmp / "srlmap.txt"), "SM_SHIFTS": "allowed"}
    if bit5:
        env["SM_BIT5"] = "rule"
    if srlw:
        env["SM_SRLW"] = srlw
    pl = s1a_run.pl_file(exp).read_bytes()
    u = H.Board10(fault, far_rule="skip", card_has_s2a=True, cells=CELLS, env=env, **H8.device(CENSUS, WHOLE))
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(), len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", f"s44e000{k}.bin", name)
    return rec, u, out


def stored_run(k: int, srlw: str = MODEL, bit5: bool = True, fault: str = "") -> Path:
    def make():
        rec, u, out = run_e(k, srlw, fault=fault, bit5=bit5)
        assert fault or (rec["problems"] == [] and rec["verdict"] == rec["judge"]), rec
        return out
    return once(("stored 4.4e round 2", k, srlw, bit5, fault), make)


class ThroughTheRunScript(unittest.TestCase):
    def setUp(self) -> None:
        H9.prepared()

    def test_a_run_of_each_kind_passes_and_is_stored_whole(self):
        for k in (4, 8):
            with self.subTest(run=k):
                rec, u, out = run_e(k)
                name = ste.set_name(ZERO, k)
                self.assertEqual((rec["verdict"], rec["problems"], rec.get("stop"), rec["stage"], rec["result_layout"] in JE.SETS_2), ("PASS", [], None, name, True))
                self.assertEqual(sorted(f.name for f in out.iterdir()), ["acc.bin", "header.bin", "list.bin", "result.bin", "run.json", "verdict.json", "wblk.bin"])
                v = json.loads((out / "verdict.json").read_text())
                self.assertEqual((v["verdict"], v["run"]["round"], v["run"]["kind"], v["run"]["run"], v["run"]["every_place_as_said"], len(v["table"])),
                                 ("PASS", 2, MADE_UP[k][0], k, True, MADE_UP[k][3]))
                p = plan(k)
                self.assertEqual((out / "wblk.bin").read_bytes(), struct.pack("<%dI" % len(p["wblk"]), *p["wblk"]))
                cmds = [s["cmd"] for s in rec["steps"]]
                self.assertLess(cmds.index(f"crc32 {s1a_run.WBLK_ADDR:08x} {4 * len(p['wblk']):x}"), cmds.index(f"go {s1a_run.IMG_ADDR:08x}"))

    def test_the_judge_s_own_command_takes_the_runs_of_round_2_and_no_others(self):
        d = Path(scratch_dirs.mkdtemp(prefix="smj44e2_"))
        (d / "odd.bin").write_bytes(b"\0" * 9)

        def run(*argv) -> tuple[int, str]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = JE.main(["s4_4e_judge.py", str(d / "odd.bin"), *argv])
            return rc, out.getvalue()
        for argv in (("zero", "4"), ("zero", "9"), ("zero", "0"), ("one", "3")):         # a run the step has: the file is looked at
            self.assertEqual(run(*argv), (2, "the result is not a whole number of words\n"), argv)
        for argv in (("one", "4"), ("one", "9"), ("zero", "10"), ("zero", "-4")):        # round 2 is built for the registers all zero, and has six runs
            self.assertEqual(run(*argv), (2, JE.__doc__ + "\n"), argv)

    def test_the_run_script_says_how_many_writes_a_block_of_either_form_has(self):
        import subprocess
        for name, said in (("s4_4ez4", "send the write block (12 write(s), 368 bytes) by YMODEM"), ("s4_4ez9", "send the write block (64 write(s), 1408 bytes) by YMODEM"),
                           ("s4_4ez0", "send the write block (52 write(s), 544 bytes) by YMODEM"), ("s4_4es", "send the write block (4 write(s), 208 bytes) by YMODEM")):
            d = Path(scratch_dirs.mkdtemp(prefix="smdry44e2_")) / "run"
            done = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", name, "--out", str(d), "--dry-run"], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout[-400:] + done.stderr[-400:])
            self.assertIn(said, done.stdout, name)
            self.assertIn(f"image {T.IMAGE_SHA256}  ({T.IMAGE_BYTES} bytes)", done.stdout)

    def test_a_stop_is_stored_and_failed_with_the_one_line(self):
        rec, u, out = run_e(4, "unkept")
        v = json.loads((out / "verdict.json").read_text())
        self.assertEqual((rec["verdict"], v["header"]["status"], v["run"]["a_named_outcome"], len(v["problems"])), ("FAIL", "0xb42", True, 1))


def round_1() -> dict:
    """Round 1 of the part over the made-up map, as a complete chain, and what round 2 is given of it."""
    def make():
        H9.prepared()
        root = Path(scratch_dirs.mkdtemp(prefix="smchain44e2r1_")) / "round1"
        sets, knowns = [the_set(k)[1] for k in range(FIRST)], [known() for _ in range(FIRST)]

        def run(k: int, out: Path) -> None:
            shutil.copytree(stored_run(k), out)
        a = CH.drive(root, ZERO, sets, knowns, run, committed=lambda path: "", map_name="the made-up map")
        assert a["state"] == "complete", a
        raw = (root / CH.MAP).read_bytes()
        return {"dir": "the made-up round 1", "srl_write_map_sha256": hashlib.sha256(raw).hexdigest(), "description": json.loads(raw)}
    return once("round 1 over the made-up map of round 2's tests", make)


OWNERS = E.OWNERS


class TheChain(unittest.TestCase):
    """Round 2 of a part as a chain over the made-up device: six runs, numbered on from round 1's four."""

    def setUp(self) -> None:
        H9.prepared()
        self.root = Path(scratch_dirs.mkdtemp(prefix="smchain44e2_")) / "chain"
        self.calls: list[int] = []

    def the_part(self) -> tuple[list[dict], list[dict]]:
        return once("round 2 of the part over the made-up device", lambda: ([the_set(k)[1] for k in MADE_UP], [known() for _ in MADE_UP]))

    def runner(self, how: dict | None = None):
        def run(k: int, out: Path) -> None:
            self.calls.append(k)
            shutil.copytree(stored_run(FIRST + k, **(how or {}).get(k, {})), out)
        return run

    def drive(self, how: dict | None = None, **kw) -> dict:
        kw.setdefault("committed", lambda path: "")
        kw.setdefault("map_name", "the made-up map")
        kw.setdefault("before", round_1())
        return CH.drive(self.root, ZERO, *self.the_part(), kw.pop("runner", self.runner(how)), rnd=2, **kw)

    def assess(self, **kw) -> dict:
        kw.setdefault("before", round_1())
        return CH.assess(self.root, ZERO, *self.the_part(), rnd=2, map_name="the made-up map", **kw)

    def test_run_4_alone_then_the_others_and_the_description_of_the_two_rounds(self):
        said: list[str] = []
        not_yet = "run00 has files that are not in the last commit as they stand: ['run.json']"
        a = self.drive(committed=lambda path: not_yet, say=said.append)
        self.assertEqual((a["state"], self.calls, a["held"]), ("go on", [0], "no further run before run00 is committed as it stands: " + not_yet))
        self.assertEqual(said, ["run00: s4_4ez4, 0x00000b03 word 10, went through: 6 of 6 places as said beforehand, bit 5 as said — go on"])
        self.assertEqual((self.root / "prober.bin").read_bytes(), s1a_run.IMAGE.read_bytes())
        a = self.drive()
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("complete", [0, 1, 2, 3, 4, 5], ["go on"] * 5 + ["complete"]))
        self.assertEqual([(r["dir"], r["run"], r["set"], r["outcome"], r["places"], r["places_as_said"], r["every_place_as_said"], r["address"], r["word"]) for r in a["runs"]],
                         [(f"run0{k - 4}", k, f"s4_4ez{k}", "went through", m[3], m[3], True, f"{m[1]:#010x}", m[2]) for k, m in MADE_UP.items()])
        c = a["closing"]
        self.assertEqual((c["problems"], c["places"], c["in_a_table"], c["from_round_1"], c["counts"], c["round_1_wanting"], c["went_through"]),
                         ([], 256, 140, 116, {"as_said": 256, "not_as_said": 0, "not_asked": 0, "not_written": 0}, [], [4, 5, 6, 7, 8, 9]))
        zero = {"not_as_said": 0, "not_asked": 0, "not_written": 0}
        self.assertEqual(c["counts_by_kind"], {"alone": dict(zero, as_said=116), "beside": dict(zero, as_said=12), "inverted": dict(zero, as_said=128)})
        self.assertEqual(c["outcome"], "of the 256 places of S2.4's map 140 are in a table of round 2 and 116 were written in round 1; 0 are written in neither. As said beforehand, "
                                       "of their kind: 116 alone — the design read that output turned and no other, and a second write turned it back; 12 beside another place of "
                                       "their cell — the same, the other place turned with them; 128 inverted — the write did not stay and the design read nothing otherwise. "
                                       "Not as said: 0; not asked, their run not having come to both their writes: 0")
        self.assertIn("why a place of one kind keeps a write and a place of another does not", c["what_it_cannot_show"])
        stored = json.loads((self.root / "chain.json").read_text())
        self.assertEqual((stored["state"], stored["step"], stored["round"], stored["part"], stored["runs_planned"], stored["closing"], stored["write_map_file"], stored["round_1"]),
                         ("complete", "s4_4e", 2, "zero", 6, c, "there", {"dir": "the made-up round 1", "srl_write_map_sha256": round_1()["srl_write_map_sha256"]}))
        doc = json.loads((self.root / CH.MAP).read_text())
        jsonschema.Draft202012Validator(SCHEMA_2).validate(doc)
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.Draft202012Validator(SCHEMA_1).validate(doc)
        # what the schema asks of an entry by its round: a written place has the two things worked out of its readings; a place of round 2 has its
        # names and what reading C was, and a place of round 1 has neither
        of_1, of_2 = (next(i for i, e in enumerate(doc["entries"]) if e["round"] == k) for k in (1, 2))
        self.assertEqual(("names" in doc["entries"][of_1], "reading_c" in doc["entries"][of_1], "names" in doc["entries"][of_2], "reading_c" in doc["entries"][of_2]), (False, False, True, True))
        for i, drop, add in ((of_1, "kept_the_first_write", {}), (of_1, "the_design_read_its_output_otherwise", {}), (of_2, "kept_the_first_write", {}),
                             (of_2, "the_design_read_its_output_otherwise", {}), (of_2, "names", {}), (of_2, "reading_c", {}),
                             (of_1, None, {"names": doc["entries"][of_2]["names"]}), (of_1, None, {"reading_c": doc["entries"][of_2]["reading_c"]})):
            other = json.loads(json.dumps(doc))
            other["entries"][i].pop(drop, None)
            other["entries"][i].update(add)
            with self.assertRaises(jsonschema.ValidationError, msg=(i, drop, sorted(add))):
                jsonschema.Draft202012Validator(SCHEMA_2).validate(other)
        for state in ("not_as_said", "not_asked"):         # whatever the state of a written place
            other = json.loads(json.dumps(doc))
            other["entries"][of_2]["state"] = state
            jsonschema.Draft202012Validator(SCHEMA_2).validate(other)
            del other["entries"][of_2]["names"]
            with self.assertRaises(jsonschema.ValidationError, msg=state):
                jsonschema.Draft202012Validator(SCHEMA_2).validate(other)
        self.assertEqual((doc["schema_version"], doc["round"], doc["part"], doc["places"], doc["counts"], doc["counts_by_kind"], doc["held_to"], len(doc["entries"]), doc["design"]),
                         (2, 2, "zero", 256, c["counts"], c["counts_by_kind"], "the made-up map", 256, DESIGN["name"]))
        self.assertEqual(doc["round_1"], {"dir": "the made-up round 1", "srl_write_map_sha256": round_1()["srl_write_map_sha256"], "runs": round_1()["description"]["runs"]})
        self.assertEqual([(x["dir"], x["run"], x["address"], x["word"], x["places"]) for x in doc["runs"]],
                         [(f"run0{k - 4}", k, f"{m[1]:#010x}", m[2], m[3]) for k, m in MADE_UP.items()])
        self.assertEqual([x["result_sha256"] for x in doc["runs"]], [hashlib.sha256((self.root / f"run0{k}" / "result.bin").read_bytes()).hexdigest() for k in range(6)])
        def where(e: dict) -> tuple:
            far, word, bit = e["address"].split("/")
            return int(far, 16), int(word), int(bit)
        self.assertEqual(doc["entries"], sorted(doc["entries"], key=where), "the entries in the order of their addresses")
        self.assertNotEqual([e["cell"] for e in doc["entries"]], sorted(e["cell"] for e in doc["entries"]), "which is not the order of the cells")
        by_kind = {kind: [e for e in doc["entries"] if e["kind"] == kind] for kind in TB2.KINDS}
        self.assertEqual({kind: len(es) for kind, es in by_kind.items()}, {"alone": 116, "beside": 12, "inverted": 128})
        self.assertEqual({(e["round"], e["inverted"], e["kept_the_first_write"], e["the_design_read_its_output_otherwise"], e["evidence"]["round"], "names" in e, "reading_c" in e)
                          for e in by_kind["alone"]}, {(1, False, True, True, 1, False, False)})
        self.assertEqual({(e["round"], e["inverted"], e["kept_the_first_write"], e["the_design_read_its_output_otherwise"], e["evidence"]["round"], len(e["names"]),
                           tuple(e["reading_c"]["is_reading_b"])) for e in by_kind["beside"]}, {(2, False, True, True, 2, 1, (False, False))})
        self.assertEqual({(e["round"], e["inverted"], e["kept_the_first_write"], e["the_design_read_its_output_otherwise"], e["evidence"]["round"],
                           tuple(e["reading_c"]["is_reading_b"])) for e in by_kind["inverted"]}, {(2, True, False, False, 2, (True, True))})
        was = {e["address"]: e for e in round_1()["description"]["entries"]}
        for e in by_kind["alone"]:
            self.assertEqual((e["bit"], e["the_design_read_otherwise"], e["not_as_said"], e["evidence"]), (was[e["address"]]["bit"], was[e["address"]]["the_design_read_otherwise"],
                                                                                                         was[e["address"]]["not_as_said"], dict(was[e["address"]]["evidence"], round=1)))
        self.assertEqual({e["evidence"]["run"] for e in by_kind["inverted"]} | {e["evidence"]["run"] for e in by_kind["beside"]}, {f"run0{k}" for k in range(6)})
        self.assertEqual(self.assess()["state"], "complete")
        self.assertEqual((self.drive()["state"], self.calls), ("complete", [0, 1, 2, 3, 4, 5]), "a complete chain makes no run")

    def test_inverted_places_that_keep_the_write_halt_it_for_the_owner(self):
        a = self.drive({2: {"srlw": ""}})
        self.assertEqual((a["state"], self.calls, [r["decision"] for r in a["runs"]]), ("halted", [0, 1, 2], ["go on", "go on", "halt: the owner's to say"]))
        self.assertEqual(a["why"][0][:70], "run02: 32 place(s) of it are not as section 63 says beforehand (cells ")
        self.assertEqual(a["why"][-1], "run02: " + OWNERS.format(name="run02"))
        self.assertFalse((self.root / CH.MAP).exists())
        a = self.drive({2: {"srlw": ""}}, past=("run02",))
        self.assertEqual((a["state"], [r["decision"] for r in a["runs"]][2], a["closing"]["counts"], a["closing"]["counts_by_kind"]["inverted"]["not_as_said"]),
                         ("complete", "gone past, on the owner's word", {"as_said": 224, "not_as_said": 32, "not_asked": 0, "not_written": 0}, 32))
        doc = json.loads((self.root / CH.MAP).read_text())
        jsonschema.Draft202012Validator(SCHEMA_2).validate(doc)
        kept = [e for e in doc["entries"] if e["state"] == "not_as_said"]
        self.assertEqual({(e["kind"], e["kept_the_first_write"], e["the_design_read_its_output_otherwise"]) for e in kept}, {("inverted", True, True)})

    def test_a_stop_halts_it_and_the_run_is_not_made_again(self):
        a = self.drive({1: {"srlw": "unkept"}})
        self.assertEqual((a["state"], self.calls, a["runs"][1]["outcome"], a["runs"][1]["decision"]), ("halted", [0, 1], "stopped at reading C", "halt: the owner's to say"))
        self.assertIn("1 of them the write did not name", a["why"][0])
        self.assertEqual((self.drive()["state"], self.calls), ("halted", [0, 1]))

    def test_round_2_stands_on_round_1(self):
        for before, why in ((None, "round 1: its chain was not given"), ({}, "round 1: its chain was not given"),
                            ({"dir": "x", "problems": ["its chain is not complete: halted"]}, "round 1: its chain is not complete: halted"),
                            ({"dir": "x", "srl_write_map_sha256": "0" * 64, "description": "none"}, "round 1: its chain was not given")):
            a = CH.drive(self.root, ZERO, *self.the_part(), self.runner(), rnd=2, before=before, committed=lambda path: "", map_name="the made-up map")
            self.assertEqual((a["state"], a["why"], self.calls), ("halted", [why], []), before)
        good = round_1()
        a = self.drive(before=dict(good, problems=["its chain is not complete: halted", "run01: it halted"]))    # a description beside the problems is not stood on
        self.assertEqual((a["state"], a["why"], self.calls), ("halted", ["round 1: its chain is not complete: halted", "round 1: run01: it halted"], []))

        def with_(change) -> dict:
            d = json.loads(json.dumps(good["description"]))
            change(d)
            return dict(good, description=d)
        for change, why in ((lambda d: d.__setitem__("part", "one"), "round 1's description is not of this part, this design and this stored map"),
                            (lambda d: d.__setitem__("design", "s2b"), "round 1's description is not of this part, this design and this stored map"),
                            (lambda d: d.__setitem__("held_to", "another map"), "round 1's description is not of this part, this design and this stored map"),
                            (lambda d: d.__setitem__("round", 2), "there is no description of round 1"),
                            (lambda d: d.__setitem__("schema_version", 2), "there is no description of round 1"),
                            (lambda d: d.__setitem__("schema", "write_map"), "there is no description of round 1"),
                            (lambda d: d["entries"].pop(), "round 1's description has not one entry for each place of the map"),
                            (lambda d: d["entries"].append(d["entries"][0]), "round 1's description has not one entry for each place of the map"),
                            (lambda d: d.__setitem__("entries", None), "round 1's description has no entries"),
                            (lambda d: d["entries"][0].__setitem__("cell", d["entries"][0]["cell"] ^ 1), "round 1's description has a place at another cell, or of another kind, than the map"),
                            (lambda d: d["entries"][0].__setitem__("inverted", not d["entries"][0]["inverted"]), "round 1's description has a place at another cell, or of another kind, than the map"),
                            (lambda d: d["entries"][0].__setitem__("state", "written"), "round 1's description has an entry in no state"),
                            (lambda d: next(e for e in d["entries"] if e["state"] == "as_said").__setitem__("state", "not_written"),
                             "round 1's description has not written exactly the places round 1's rule takes"),
                            (lambda d: next(e for e in d["entries"] if e["state"] == "not_written").__setitem__("state", "as_said"),
                             "round 1's description has not written exactly the places round 1's rule takes")):
            a = self.drive(before=with_(change))
            self.assertEqual((a["state"], a["why"], self.calls), ("halted", ["round 1: " + why], []), why)
        a = self.drive(before=with_(lambda d: d["entries"][0].__setitem__("address", [1])))     # one that cannot be held to the map at all is a halt, said in a line
        self.assertEqual((a["state"], len(a["why"]), self.calls), ("halted", 1, []))
        # (the words after "TypeError: " are the interpreter's, and not the same in every version of it: Python 3.14 says more than 3.12 does)
        self.assertRegex(a["why"][0], r"^round 1: round 1's description cannot be held to S2\.4's map: TypeError: .*unhashable type: 'list'\)?$")
        self.assertFalse(self.root.joinpath("run00").exists(), "nothing of round 2 was run")

    def test_a_round_1_the_owner_went_on_past_a_run_of_is_taken_with_the_owner_s_words(self):
        """Round 1 stored with a run that the chain left to the owner, and the owner's word to go on past it: taken
        again from its files, it is the chain those words made — complete — and without them it would be a halt."""
        root = Path(scratch_dirs.mkdtemp(prefix="smchain44e2r1p_")) / "round1"
        sets, knowns = [the_set(k)[1] for k in range(FIRST)], [known() for _ in range(FIRST)]

        def run(k: int, out: Path) -> None:
            shutil.copytree(stored_run(k, **({"srlw": "out:none"} if k == 1 else {})), out)
        a = CH.drive(root, ZERO, sets, knowns, run, committed=lambda path: "", map_name=JE.named(st.SRL_MAP))
        self.assertEqual((a["state"], len(a["runs"])), ("halted", 2))
        a = CH.drive(root, ZERO, sets, knowns, run, past=("run01",), committed=lambda path: "", map_name=JE.named(st.SRL_MAP))
        self.assertEqual((a["state"], json.loads((root / "chain.json").read_text())["past"]), ("complete", ["run01"]))
        for k, exp in enumerate(sets):                       # the sets as the run script keeps them beside the runs: without the word for COR1
            as_stored = dict({key: v for key, v in exp.items() if key != "cor1"}, params=[w if i != s1a_run.P_COR1 else "00000000" for i, w in enumerate(exp["params"])])
            (root / f"expected_{ste.set_name(ZERO, k)}.json").write_text(json.dumps(as_stored))
        real_known = s1a_run.known_for
        s1a_run.known_for = lambda name: known()
        try:
            got = CH.round_1_of(root, ZERO)
            self.assertEqual((sorted(got), got["description"]["counts"]["not_as_said"] > 0, got["srl_write_map_sha256"]),
                             (["description", "dir", "srl_write_map_sha256"], True, hashlib.sha256((root / CH.MAP).read_bytes()).hexdigest()))
            # round 2 over it: the places of round 1 keep their state in the description of the two rounds, and what was not as said of them
            a = CH.drive(self.root, ZERO, *self.the_part(), self.runner(), rnd=2, before=got, committed=lambda path: "", map_name=JE.named(st.SRL_MAP))
            self.assertEqual((a["state"], a["closing"]["counts"]), ("complete", {"as_said": 230, "not_as_said": 26, "not_asked": 0, "not_written": 0}))
            doc = json.loads((self.root / CH.MAP).read_text())
            jsonschema.Draft202012Validator(SCHEMA_2).validate(doc)
            was = {e["address"]: e for e in got["description"]["entries"] if e["state"] == "not_as_said"}
            now = {e["address"]: e for e in doc["entries"] if e["state"] == "not_as_said"}
            self.assertEqual((len(was), sorted(now), {e["round"] for e in now.values()}), (26, sorted(was), {1}))
            for address, e in now.items():
                self.assertEqual((e["not_as_said"], bool(e["not_as_said"]), e["evidence"]), (was[address]["not_as_said"], True, dict(was[address]["evidence"], round=1)), address)
            chain = json.loads((root / "chain.json").read_text())
            (root / "chain.json").write_text(json.dumps(dict(chain, past=[])))
            self.assertEqual(CH.round_1_of(root, ZERO)["problems"][0], "its chain is not complete: halted", "without the owner's word it is a chain that halted")
        finally:
            s1a_run.known_for = real_known

    def test_the_board_s_runner_asks_for_the_sets_of_its_round(self):
        """The runner that goes to the board, with the reset and the run script put aside: which set it asks the run
        script for. Round 2's runs are numbered on from round 1's."""
        asked: list = []
        real_fresh, real_sub, log = CH.came_up_fresh, CH.subprocess, os.environ.get("SELFMAP_CONSOLE_LOG")

        class Sub:
            @staticmethod
            def run(argv, **kw):
                asked.append((argv[2:], kw))
                return type("R", (), {"stdout": "said\n", "stderr": "and said\n"})()
        CH.came_up_fresh, CH.subprocess = (lambda ub, name: asked.append(name)), Sub
        try:
            self.root.mkdir(parents=True)
            for rnd, k, name in ((2, 0, "s4_4ez4"), (2, 5, "s4_4ez9"), (1, 0, "s4_4ez0"), (1, 3, "s4_4ez3")):
                asked.clear()
                run = CH.board_runner(self.root, ZERO, rnd) if rnd != 1 else CH.board_runner(self.root, ZERO)
                self.assertEqual(os.environ["SELFMAP_CONSOLE_LOG"], str(self.root / "resets_console.log"))
                run(k, self.root / f"run0{k}")
                self.assertEqual(asked, [f"run0{k}", ([str(ROOT / "host" / "s1a_run.py"), "--stage", name, "--go", "--out", str(self.root / f"run0{k}")],
                                                      {"capture_output": True, "text": True})], (rnd, k))
                self.assertEqual((self.root / f"run0{k}.out").read_text(), "said\nand said\n")
        finally:
            CH.came_up_fresh, CH.subprocess = real_fresh, real_sub
            if log is None:
                os.environ.pop("SELFMAP_CONSOLE_LOG", None)
            else:
                os.environ["SELFMAP_CONSOLE_LOG"] = log

    def test_the_command_drives_round_2_as_round_2(self):
        """The command's own wiring with --go, with the board's runner and the run script's dry run put aside: what
        it hands to the chain."""
        seen: list = []
        real = CH.drive, CH.board_runner, CH.the_part, CH.refusal, CH.round_1_of
        r1 = self.root.parent / "round1"

        def drive(root, part, sets, knowns, runner, past, **kw):
            seen.append((root, part, runner, past, kw["max_new"], kw["rnd"], kw["before"], kw["refuses"](0, root / "run00"), kw["refuses"](5, root / "run05")))
            return real[0](root, part, sets, knowns, self.runner(), past, max_new=kw["max_new"], say=kw["say"], rnd=kw["rnd"], before=kw["before"],
                           committed=lambda path: "", map_name="the made-up map")
        CH.drive, CH.board_runner = drive, lambda root, part, rnd: ("the board's runner", root, part, rnd)
        CH.the_part = lambda part, rnd=1: self.the_part() if rnd == 2 else None
        CH.refusal = lambda part, k, out: f"{part} {k} {out.name}" if k != 4 else ""
        asked: list = []
        CH.round_1_of = lambda d, part: (asked.append((d, part)), round_1())[1]
        try:
            with contextlib.redirect_stdout(io.StringIO()) as said:
                rc = CH.main(["--round", "2", "--round1", str(r1), "--part", "zero", "--dir", str(self.root), "--go", "--max-new", "1"])
            self.assertEqual((rc, self.calls, said.getvalue().splitlines()[-1]), (0, [0], "1 run(s) stored of 6; the chain: go on"))
            self.assertEqual(seen[0][:6], (self.root, ZERO, ("the board's runner", self.root, ZERO, 2), (), 1, 2))
            self.assertEqual((asked, seen[0][6]), ([(r1, ZERO)], round_1()), "round 1's chain is taken from where the command was told, and handed on")
            self.assertEqual(seen[0][7:], ("", "the run script refuses the run (zero 9 run05)"), "the run script is asked of the sets of round 2: 4 to 9")
        finally:
            CH.drive, CH.board_runner, CH.the_part, CH.refusal, CH.round_1_of = real

    def test_the_stored_round_1_of_the_board_taken_again(self):
        d = ROOT / "evidence" / "s4_4e_round1_part1_17A6"
        got = CH.round_1_of(d, ZERO)
        self.assertEqual((sorted(got), got["dir"], got["srl_write_map_sha256"], got["description"]["counts"]),
                         (["description", "dir", "srl_write_map_sha256"], "evidence/s4_4e_round1_part1_17A6", "eeda942716eb8b4ea3528307e0e0c7c021328a63256b077319f1e26f429db2c5",
                          {"as_said": 116, "not_as_said": 0, "not_asked": 0, "not_written": 140}))
        design, census, ram_map, srl_map = real()
        self.assertEqual(TB2.stands(got["description"], ZERO, design["name"], JE.named(st.SRL_MAP), census, srl_map), [])
        self.assertEqual(TB2.stands(got["description"], ONE, design["name"], JE.named(st.SRL_MAP), census, srl_map),
                         ["round 1's description is not of this part, this design and this stored map"])
        self.assertEqual(CH.round_1_of(d, ONE)["problems"][0][:26], "its chain cannot be read: ", "part 1's directory has not the sets of part 2")
        # a copy with something changed is not stood on
        for name, change, why in (("srl_write_map.json", lambda s: s.replace('"as_said": 116', '"as_said": 115'), "its description (srl_write_map.json) is not what the program gives of its runs now"),
                                  ("chain.json", lambda s: s.replace('"complete"', '"go on"', 1), "what is written beside its runs (chain.json) is not what the program gives of them now"),
                                  ("run02/run.json", lambda s: s.replace('"verdict": "PASS"', '"verdict": "FAIL"'), "its chain is not complete: halted")):
            copy = Path(scratch_dirs.mkdtemp(prefix="smr1copy_")) / "round1"
            shutil.copytree(d, copy)
            (copy / name).write_text(change((copy / name).read_text()))
            self.assertEqual(CH.round_1_of(copy, ZERO)["problems"][0], why, name)
        self.assertEqual(CH.round_1_of(ROOT / "evidence" / "none", ZERO)["problems"][0][:26], "its chain cannot be read: ")

    def test_the_command(self):
        def run(*argv) -> tuple[int, str]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = CH.main(list(argv))
            return rc, out.getvalue()
        r1 = str(ROOT / "evidence" / "s4_4e_round1_part1_17A6")
        for argv, said in ((("--round", "2", "--part", "zero", "--dir", str(self.root)), "REFUSED: round 2 is given round 1's chain of the part (--round1), and round 1 is given none"),
                           (("--round1", r1, "--part", "zero", "--dir", str(self.root)), "REFUSED: round 2 is given round 1's chain of the part (--round1), and round 1 is given none"),
                           (("--round", "2", "--round1", r1, "--part", "one", "--dir", str(self.root)), "REFUSED: round 2 is built for the registers all zero (docs/s4_plan.md, section 64, point 12)"),
                           (("--round", "2", "--round1", r1, "--part", "zero", "--dir", r1), "REFUSED: round 2 is stored in a directory of its own")):
            self.assertEqual(run(*argv), (2, said + "\n"), argv)
        rc, out = run("--round", "2", "--round1", r1, "--part", "zero", "--dir", str(self.root))
        self.assertEqual((rc, out.splitlines()[-1]), (0, "0 run(s) stored of 6; the chain: go on"))
        self.assertIn('"srl_write_map_sha256": "eeda942716eb8b4ea3528307e0e0c7c021328a63256b077319f1e26f429db2c5"', out)
        self.assertFalse(self.root.exists(), "looking writes nothing")


class TheTable(unittest.TestCase):
    """host/s4_4e2_table.py: the tables of round 2 closed over the map with round 1's description."""

    def setUp(self) -> None:
        H9.prepared()

    def tables(self) -> list[dict]:
        return [{"dir": f"run0{k - 4}", "run": k, "table": json.loads(json.dumps(clean(k)[2]["table"]))} for k in MADE_UP]

    def close(self, runs, before=None) -> dict:
        return TB2.close(runs, CENSUS, SRL_MAP, round_1()["description"] if before is None else before, ZERO, DESIGN["name"], "the made-up map")

    def test_what_is_not_the_two_rounds(self):
        runs = self.tables()
        self.assertEqual(self.close(runs)["problems"], [])
        self.assertEqual(self.close(runs[:-1])["problems"], ["32 place(s) the round's rule takes are in no run's table"])
        self.assertEqual(self.close(runs[:-1])["counts"]["not_written"], 32)
        c = self.close(runs[:-1])                           # the places of the run that is not there: written in neither round, and that is said
        self.assertEqual((len(c["places_the_rule_takes_in_no_table"]), {json.dumps(c["states"][a], sort_keys=True) for a in c["places_the_rule_takes_in_no_table"]}, c["from_round_1"]),
                         (32, {json.dumps({"state": "not_written", "round": None, "why": TB2.NO_RUN}, sort_keys=True)}, 116))
        was = json.loads(json.dumps(round_1()["description"]))   # round 1 as it would be with a place not as said and one not asked: their states are kept
        two = [e for e in was["entries"] if e["state"] == "as_said"][:2]
        two[0]["state"], two[1]["state"] = "not_as_said", "not_asked"
        c = self.close(runs, before=was)
        self.assertEqual((c["problems"], c["states"][two[0]["address"]], c["states"][two[1]["address"]], c["counts"], c["counts_by_kind"]["alone"]),
                         ([], {"state": "not_as_said", "round": 1}, {"state": "not_asked", "round": 1}, {"as_said": 254, "not_as_said": 1, "not_asked": 1, "not_written": 0},
                          {"as_said": 114, "not_as_said": 1, "not_asked": 1, "not_written": 0}))
        self.assertEqual(self.close(runs + runs[:1])["problems"], ["6 place(s) are in the tables of two runs"])
        swapped = [dict(runs[0], run=5), dict(runs[1], run=4)] + runs[2:]
        self.assertEqual(self.close(swapped)["problems"], ["12 place(s) are in the table of a run the round's rule does not give them"])
        other = json.loads(json.dumps(runs)); other[0]["table"][0]["address"] = "0x00000b03/10/31"   # a place of round 1
        self.assertEqual(self.close(other)["problems"], ["1 place(s) the round's rule takes are in no run's table", "1 place(s) are not the cell, or not the kind of place, S2.4's map has for them",
                                                         "1 place(s) are in the table of a run the round's rule does not give them"])
        other = json.loads(json.dumps(runs)); other[0]["table"][0]["address"] = "0x00000b03/99/0"
        self.assertEqual(self.close(other)["problems"], ["1 place(s) the round's rule takes are in no run's table", "1 place(s) in a run's table are not in S2.4's map"])
        for key, value in (("cell", 1), ("inverted", True)):
            other = json.loads(json.dumps(runs)); other[0]["table"][0][key] = value
            self.assertEqual(self.close(other)["problems"], ["1 place(s) are not the cell, or not the kind of place, S2.4's map has for them"])
        c = self.close(runs, before={"schema": "srl_write_map"})
        self.assertEqual((c["problems"], c["round_1_wanting"], c["counts"]["not_written"], c["from_round_1"]), (["there is no description of round 1"], ["there is no description of round 1"], 116, 0))
        states = json.loads(json.dumps(runs))
        states[2]["table"][0].update(as_said=False); states[2]["table"][1].update(asked=False, as_said=None)
        c = self.close(states)
        self.assertEqual((c["problems"], c["counts"], c["counts_by_kind"]["inverted"]), ([], {"as_said": 254, "not_as_said": 1, "not_asked": 1, "not_written": 0},
                                                                                         {"as_said": 126, "not_as_said": 1, "not_asked": 1, "not_written": 0}))

    def test_a_description_of_a_round_with_a_run_missing_says_why_a_place_is_not_written(self):
        """`write_map` itself, given a closing that is not the two rounds (the chain writes none of such a closing)."""
        runs = [dict(r, result_sha256="0" * 64, address=f"{MADE_UP[r['run']][1]:#010x}", word=MADE_UP[r["run"]][2]) for r in self.tables()][:-1]
        c = self.close(runs)
        before = round_1()
        doc = TB2.write_map(DESIGN, ZERO, runs, SRL_MAP, c, "the made-up map", before["description"], {k: before[k] for k in ("dir", "srl_write_map_sha256")}, CENSUS)
        none = [e for e in doc["entries"] if e["state"] == "not_written"]
        self.assertEqual((len(none), {(e["round"], e["why_not_written"], e["kind"], "bit" in e, "evidence" in e) for e in none}), (32, {(None, TB2.NO_RUN, "inverted", False, False)}))
        self.assertEqual((len(doc["entries"]), [e for e in doc["entries"] if "why_not_written" in e and e["state"] != "not_written"], len(doc["runs"])), (256, [], 5))
        # a place that is not written has no names and no reading C, whatever round is put on it
        i, j = doc["entries"].index(none[0]), next(i for i, e in enumerate(doc["entries"]) if e["round"] == 2)
        entry = jsonschema.Draft202012Validator(SCHEMA_2["properties"]["entries"]["items"])
        self.assertEqual(([e.message for e in entry.iter_errors(doc["entries"][i])], [e.message for e in entry.iter_errors(doc["entries"][j])]), ([], []))
        for more in ({"names": doc["entries"][j]["names"]}, {"reading_c": doc["entries"][j]["reading_c"]}, {"round": 2, "names": doc["entries"][j]["names"]}):
            self.assertNotEqual([e.message for e in entry.iter_errors(dict(doc["entries"][i], **more))], [], sorted(more))
        self.assertEqual([e.message for e in entry.iter_errors(dict(doc["entries"][i], round=2))], [], "the round alone is not what the schema refuses")

    def test_the_two_things_said_of_a_written_place_from_its_readings(self):
        bit = {"before_the_first_write": 0, "after_the_first_write": 1, "before_the_second_write": [1, 1], "after_the_second_write": 0}
        own, another = {"register": 1, "output": 5, "cell": 37}, {"register": 1, "output": 6, "cell": 38}
        def facts(bit_, sets):
            return tuple(TB2.facts(bit_, {"turned_over": sets}, 1, 5).values())
        self.assertEqual(list(TB2.facts(bit, {"turned_over": []}, 1, 5)), ["kept_the_first_write", "the_design_read_its_output_otherwise"])
        self.assertEqual(facts(bit, [[own], [own, another]]), (True, True))
        self.assertEqual(facts(dict(bit, before_the_second_write=[1, 0]), [[own], []]), (False, False))
        self.assertEqual(facts(dict(bit, before_the_second_write=[0, 1]), [[another], [another]]), (True, False))
        self.assertEqual(facts(dict(bit, before_the_first_write=1), [[{"register": 5, "output": 1, "cell": 0}]]), (False, False))
        self.assertEqual(facts(dict(bit, before_the_first_write=None), []), (None, None))
        self.assertEqual(facts(dict(bit, before_the_second_write=[1, None]), [[own]]), (None, True))
        # a set is listed by output and then by register, and 64 of it at most: a list that long which ends before the place's output says nothing of it
        self.assertEqual(s4_judge.BITS_LISTED, 64)
        every = [{"register": k, "output": a, "cell": 32 * k + a} for a in range(32) for k in range(4)]
        def of(sets, register, output):
            return TB2.facts(bit, {"turned_over": sets}, register, output)["the_design_read_its_output_otherwise"]
        cut = every[:64]                                    # outputs 0 to 15, as the judge lists a set in which all 128 read otherwise
        self.assertEqual([of([cut], 1, 5), of([cut], 3, 15), of([cut], 0, 16), of([cut], 0, 20), of([cut], 3, 31)], [True, True, None, None, None])
        self.assertEqual([of([every[:63]], 0, 20), of([every[:63]], 3, 15), of([every[:63]], 2, 15)], [False, False, True], "a list of 63 is whole")
        without = [o for o in every if (o["register"], o["output"]) != (1, 5)][:64]     # 64 listed, and the place's own would stand before the last of them
        self.assertEqual([of([without], 1, 5), of([without], 0, 16), of([without], 1, 16), of([without], 0, 17)], [False, True, None, None])
        self.assertEqual([of([cut, [own]], 0, 20), of([cut, cut], 0, 20), of([cut, every[80:]], 0, 20), of([[], cut], 0, 20), of([cut, []], 1, 5)], [False, None, None, False, False],
                         "one set that says no is no; a set that cannot say leaves it unsaid")
        same_output = [{"register": k, "output": 9, "cell": 0} for k in (0, 1)] * 32     # 64 listed, the last of them register 1 of output 9
        self.assertEqual([of([same_output], 2, 9), of([same_output], 3, 8), of([same_output], 0, 10)], [None, False, None], "by output first, and then by register")

    def test_the_kinds(self):
        of = TB2.kinds(CENSUS, SRL_MAP)
        self.assertEqual((len(of), sorted(set(of.values()))), (256, [("alone", 1, k) for k in range(4)] + [("beside", 2, 4), ("beside", 2, 5)] + [("inverted", 2, k) for k in (6, 7, 8, 9)]))
        self.assertEqual((sorted(TB2.SAID), TB2.KINDS, TB2.KIND_OF), (["alone", "beside", "inverted"], ("alone", "beside", "inverted"), {"left out": "beside", "inverted": "inverted"}))


class MadeAgain(unittest.TestCase):
    """host/s4_4c_again.py: the set s4_4c1 made again with another image, and held to the stored run of it."""

    def setUp(self) -> None:
        H9.prepared()

    def old(self, bit5: bool = True) -> tuple[Path, dict]:
        """A chain of S4.4c with its run 1 stored, made with an image that is not the build's."""
        def make():
            root = Path(scratch_dirs.mkdtemp(prefix="smagain_old_")) / "s4_4c"
            image = s1a_run.IMAGE.read_bytes() + b"\0\0\0\0"
            p, exp = HC.the_set(stc.PLACE, 1)
            exp = dict(exp, image_sha256=hashlib.sha256(image).hexdigest(), image_bytes=len(image), image_crc32=f"{zlib.crc32(image) & 0xFFFFFFFF:08x}")
            root.mkdir(parents=True)
            (root / "prober.bin").write_bytes(image)
            as_stored = dict({k: v for k, v in exp.items() if k != "cor1"}, params=[w if i != s1a_run.P_COR1 else "00000000" for i, w in enumerate(exp["params"])])
            (root / f"expected_{AG.SET}.json").write_text(json.dumps(as_stored))      # as a set is kept with a chain: the word for COR1 is filled in at run time
            saved = (s1a_run.IMAGE, HC.the_set)
            try:
                s1a_run.IMAGE = root / "prober.bin"
                HC.the_set = lambda kind, k: (p, exp)
                rec, u, out = HC.run4c(stc.PLACE, 1, out=root / AG.RUN_DIR, bit5=bit5)
            finally:
                s1a_run.IMAGE, HC.the_set = saved
            assert rec["verdict"] == "PASS" and rec["problems"] == [], rec
            return root, exp
        return once(("a stored run of s4_4c1 made with another image", bit5), make)

    def runner(self, srlw: str = "", calls: list | None = None):
        def run(out: Path) -> None:
            if calls is not None:
                calls.append(out.name)
            HC.run4c(stc.PLACE, 1, srlw, out=out)
        return run

    def drive(self, root: Path, srlw: str = "", exp: dict | None = None, **kw) -> dict:
        old_root, _ = self.old()
        return AG.drive(root, HC.the_set(stc.PLACE, 1)[1] if exp is None else exp, HC.known(), kw.pop("runner", self.runner(srlw)), stored_root=old_root, **kw)

    def test_the_new_image_did_what_the_old_did(self):
        old_root, old_exp = self.old()
        root = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        calls: list[str] = []
        a = AG.assess(root, HC.the_set(stc.PLACE, 1)[1], HC.known(), old_root)
        self.assertEqual((a["state"], a["again"], a["stored"]["judge"], a["stored"]["made_with"]["image_sha256"], root.exists()), ("not made", None, "PASS", old_exp["image_sha256"], False))
        a = self.drive(root, runner=self.runner(calls=calls))
        self.assertEqual((a["state"], calls, a["not_the_same"], a["the_set_is_the_stored_run_s_but_for_the_image"], a["the_image_is_another"]), ("the same", ["run00"], [], True, True))
        self.assertEqual((set(a["same"].values()), sorted(a["same"])), ({True}, sorted(AG.SAME + ("records", "header", "pl"))))
        self.assertEqual((a["again"]["judge"], a["again"]["outcome"], a["again"]["made_with"]["image_sha256"], a["again"]["made_with"]["image_from"]),
                         ("PASS", "went through", T.IMAGE_SHA256, "kept with the runs"))
        self.assertEqual((root / "prober.bin").read_bytes(), s1a_run.IMAGE.read_bytes())
        self.assertEqual(json.loads((root / "again.json").read_text()), json.loads(json.dumps(a)))
        self.assertEqual(sorted(a["of_the_moment"]), ["header", "pl", "records"])
        a = self.drive(root, runner=self.runner(calls=calls))
        self.assertEqual((a["state"], calls), ("the same", ["run00"]), "a run that is stored is not made again")

    def test_what_is_held_the_same_and_what_is_of_the_moment(self):
        """`compare`, over the verdict of the stored run and that verdict with one thing of it changed."""
        old_root, _ = self.old()
        _, v = AG.taken(old_root, AG.stored_set(old_root, HC.known()), HC.known())
        self.assertEqual((AG.KIND, AG.RUN, AG.SET, AG.RUN_DIR), (stc.PLACE, 1, "s4_4c1", "run00"))
        self.assertEqual(AG.SAME, ("the_design_read", "frames", "bit_5", "table", "writes", "registers", "registers_held_to", "run", "write_block", "list", "params",
                                   "init_edges", "init_edges_before_the_run", "expected_console", "problems", "verdict"))
        self.assertEqual(AG.OF_A_RECORD, ("index", "far", "frames", "words", "kind", "op", "register", "code", "state", "value_read", "frame_sha256", "pad_all_zero", "survivors",
                                          "entry_of_the_write_list", "guard_word", "sent", "stream_sha256"))
        of_a_write = {k for r in v["records"] if r["kind"] == "write" for k in r}
        self.assertEqual(sorted(of_a_write - set(AG.OF_A_RECORD) - set(AG.OF_THE_MOMENT["records"])), [], "every word of the record of a write is held or is of the moment")
        self.assertEqual(sorted({k for r in v["records"] for k in r} - set(AG.OF_A_RECORD) - set(AG.OF_THE_MOMENT["records"])), ["int_sts_after_clearing_bit_5"],
                         "and of every other record, but for the one status word more that a read after a write has")
        self.assertEqual(AG.OF_THE_MOMENT, {"header": ("sp", "r9", "sctlr", "cpsr"), "pl": ("counter_first", "counter_last", "counter_largest_step"),
                                            "records": ("polls", "int_sts", "int_sts_after")})
        self.assertEqual(([k for k in AG.SAME if k not in v], [f for f in AG.OF_A_RECORD + AG.OF_THE_MOMENT["records"] if all(f not in r for r in v["records"])],
                          [k for key in ("header", "pl") for k in AG.OF_THE_MOMENT[key] if k not in v[key]]), ([], [], []), "each is something a verdict has")

        def other(change) -> dict:
            w = json.loads(json.dumps(v))
            change(w)
            return AG.compare(v, w)
        c = other(lambda w: None)
        self.assertEqual((c["not_the_same"], set(c["same"].values()), c["other_words_of_the_header_and_the_design_s_side"], c["of_the_moment"]["records"]),
                         ([], {True}, {"header": [], "pl": []}, {"polls": 0, "int_sts": 0, "int_sts_after": 0}))
        for key in AG.SAME:                              # each part of a verdict that is to be the same
            c = other(lambda w: w.__setitem__(key, {"another": 1}))
            self.assertEqual((c["not_the_same"], [k for k, same in c["same"].items() if not same]), ([key], [key]))
        for f in AG.OF_A_RECORD:                         # of a record
            i = next(i for i, r in enumerate(v["records"]) if f in r)     # (a record has the words of its kind)
            self.assertEqual(other(lambda w: w["records"][i].__setitem__(f, "another"))["not_the_same"], ["records"], f)
        for f in AG.OF_THE_MOMENT["records"]:            # and what of a record is of the moment: counted, and no more
            i, j = [i for i, r in enumerate(v["records"]) if f in r][:2]
            c = other(lambda w: (w["records"][i].__setitem__(f, "another"), w["records"][j].__setitem__(f, "another")))
            self.assertEqual((c["not_the_same"], c["of_the_moment"]["records"][f], sum(c["of_the_moment"]["records"].values())), ([], 2, 2), f)
        self.assertEqual(other(lambda w: w["records"].pop())["not_the_same"], ["records"])
        self.assertEqual(AG.compare(dict(v, records=[]), dict(v, records=[]))["not_the_same"], ["records"], "no records at all are not the same records")
        for key in ("header", "pl"):                     # a word of the header, or of the design's side
            for k in v[key]:
                c = other(lambda w: w[key].__setitem__(k, "another"))
                if k in AG.OF_THE_MOMENT[key]:
                    self.assertEqual((c["not_the_same"], c["of_the_moment"][key][k]), ([], [v[key][k], "another"]), k)
                else:
                    self.assertEqual((c["not_the_same"], c["other_words_of_the_header_and_the_design_s_side"]), ([key], {**{"header": [], "pl": []}, key: [k]}), k)
            c = other(lambda w: w[key].__setitem__("a word the stored run has not", 1))
            self.assertEqual(c["not_the_same"], [key])

    def test_a_stored_run_that_is_not_to_be_relied_on(self):
        old_root, _ = self.old()
        exp, kn = AG.stored_set(old_root, HC.known()), HC.known()
        new = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        calls: list[str] = []

        def copy(change) -> Path:
            root = Path(scratch_dirs.mkdtemp(prefix="smagain_old_")) / "s4_4c"
            shutil.copytree(old_root, root)
            change(root)
            return root
        # the image kept with the stored chain is not the one its set declares: nothing of the run is read
        root = copy(lambda d: (d / "prober.bin").write_bytes((d / "prober.bin").read_bytes() + b"\0"))
        line = "the image kept with the runs is not the image the set declares"
        self.assertEqual(AG.taken(root, exp, kn), ({"dir": "run00", "problems": [line], "owners": []}, None))
        a = AG.drive(new, HC.the_set(stc.PLACE, 1)[1], kn, self.runner(calls=calls), stored_root=root)
        self.assertEqual((a["state"], a["why"], calls, a["stored"]["judge"]), ("halted", ["the stored run: " + line], [], None))
        # the stored run's result is not the one its record names: it is not judged again
        def spoil(d: Path) -> None:
            raw = bytearray((d / "run00" / "result.bin").read_bytes())
            raw[-1] ^= 1
            (d / "run00" / "result.bin").write_bytes(bytes(raw))
        root = copy(spoil)
        r, v = AG.taken(root, exp, kn)
        self.assertEqual((v, len(r["problems"]) > 0, r["made_with"]["image_from"]), (None, True, "kept with the runs"))
        a = AG.drive(new, HC.the_set(stc.PLACE, 1)[1], kn, self.runner(calls=calls), stored_root=root)
        self.assertEqual((a["state"], a["why"], calls), ("halted", ["the stored run: " + x for x in r["problems"] + r["owners"]], []))
        self.assertFalse(new.joinpath("run00").exists(), "and no run is made")
        # a stored run that passed and that its chain left to the owner — bit 5 did not show as it was said to
        root, _ = self.old(bit5=False)
        r, v = AG.taken(root, AG.stored_set(root, kn), kn)
        self.assertEqual((v["verdict"], r["problems"], len(r["owners"]), r["owners"][0][:79]),
                         ("PASS", [], 1, "bit 5 of the status did not show after exactly the records it was said to: it s"))
        a = AG.drive(new, HC.the_set(stc.PLACE, 1)[1], kn, self.runner(calls=calls), stored_root=root)
        self.assertEqual((a["state"], a["why"], calls, a["stored"]["judge"]), ("halted", ["the stored run: " + r["owners"][0]], [], "PASS"))

    def test_a_run_made_again_that_is_not_to_be_compared(self):
        old_root, _ = self.old()
        kn = HC.known()
        # it passed, and S4.4c's chain would leave it to the owner: bit 5 did not show as it was said to
        root = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        a = self.drive(root, runner=lambda out: HC.run4c(stc.PLACE, 1, out=out, bit5=False))
        self.assertEqual((a["state"], a["again"]["judge"], len(a["why"]), a["why"][0][:86]),
                         ("halted", "PASS", 1, "run00: bit 5 of the status did not show after exactly the records it was said to: it s"))
        self.assertNotIn("not_the_same", a)
        # it was the same, and then its result is not the one its record names
        root = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        self.assertEqual(self.drive(root)["state"], "the same")
        raw = bytearray((root / "run00" / "result.bin").read_bytes())
        raw[-1] ^= 1
        (root / "run00" / "result.bin").write_bytes(bytes(raw))
        r, v = AG.taken(root, HC.the_set(stc.PLACE, 1)[1], kn)
        a = AG.assess(root, HC.the_set(stc.PLACE, 1)[1], kn, old_root)
        self.assertEqual((v, len(r["problems"]) > 0, a["state"], a["why"]), (None, True, "halted", ["run00: " + x for x in r["problems"]]))
        # a runner that left nothing behind: a run directory without a record, and a halt — it is not made a second time
        root = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        calls: list[str] = []
        a = self.drive(root, runner=lambda out: calls.append(out.name))
        self.assertEqual((a["state"], calls, root.joinpath("run00").is_dir(), a["why"][0][:7]), ("halted", ["run00"], True, "run00: "))
        self.assertEqual((self.drive(root, runner=lambda out: calls.append(out.name))["state"], calls), ("halted", ["run00"]))

    def test_what_the_run_script_s_dry_run_has_against_the_run(self):
        asked: list = []
        real = AG.subprocess
        answer: dict = {}

        class Sub:
            @staticmethod
            def run(argv, **kw):
                asked.append((argv[2:], kw))
                return type("R", (), answer)()
        AG.subprocess = Sub
        try:
            out = Path("/nowhere/run00")
            for code, stdout, stderr, said in ((0, "all is well\n", "", ""), (2, "one line\nREFUSED: the card has no such file\n", "", "REFUSED: the card has no such file"),
                                               (1, "", "a line on the other stream\n\n", "a line on the other stream"), (3, "", "", "it ended with a code and said nothing")):
                answer.update(returncode=code, stdout=stdout, stderr=stderr)
                self.assertEqual(AG.refusal(out), said, code)
            self.assertEqual(asked[0], ([str(ROOT / "host" / "s1a_run.py"), "--stage", "s4_4c1", "--out", str(out), "--dry-run"], {"capture_output": True, "text": True}))
        finally:
            AG.subprocess = real

    def test_the_command_s_own_wiring(self):
        """The command with the board's runner, the run script's dry run and what is found put aside: what it hands
        on, what it says and what it ends with."""
        seen: list = []
        real = AG.drive, AG.assess, AG.board_runner, AG.refusal, s1a_run.set_of, s1a_run.known_for
        d = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        answer: dict = {}

        def run(*argv) -> tuple[int, list[str]]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = AG.main(list(argv))
            return rc, out.getvalue().splitlines()

        def drive(root, exp, known, runner, refuses):
            seen.append(("drive", root, exp, known, runner, refuses(root / "run00")))
            return dict(answer)

        def assess(root, exp, known):
            seen.append(("assess", root, exp, known))
            return dict(answer)
        AG.drive, AG.assess, AG.board_runner = drive, assess, lambda root: ("the board's runner", root)
        s1a_run.set_of, s1a_run.known_for = (lambda name: {"the set": name}), (lambda name: {"known for": name})
        try:
            for state, rc, lines in (({"state": "the same"}, 0, ["s4_4c1 made again: the same"]), ({"state": "not made"}, 0, ["s4_4c1 made again: not made"]),
                                     ({"state": "not made", "held": "nothing was sent: no board"}, 1, ["HELD: nothing was sent: no board", "s4_4c1 made again: not made"]),
                                     ({"state": "halted", "why": ["x"]}, 1, [f"HALTED — {AG.AFTER_A_HALT}", "s4_4c1 made again: halted"])):
                answer.clear(); answer.update(state)
                for go in (False, True):
                    seen.clear()
                    AG.refusal = lambda out: "no board" if go else ""
                    got_rc, said = run("--dir", str(d), *(["--go"] if go else []))
                    self.assertEqual((got_rc, said[-len(lines):], json.loads("\n".join(said[:-len(lines)]))), (rc, lines, state), (state, go))
                    self.assertEqual(seen, [("drive", d, {"the set": "s4_4c1"}, {"known for": "s4_4c1"}, ("the board's runner", d), "the run script refuses the run (no board)")] if go
                                     else [("assess", d, {"the set": "s4_4c1"}, {"known for": "s4_4c1"})])
            AG.refusal = lambda out: ""
            run("--dir", str(d), "--go")
            self.assertEqual(seen[-1][5], "", "a dry run with nothing against the run")

            def none(name):
                raise ValueError("no such set")
            s1a_run.set_of = none
            self.assertEqual(run("--dir", str(d)), (2, ["REFUSED: the set cannot be had: no such set"]))
        finally:
            AG.drive, AG.assess, AG.board_runner, AG.refusal, s1a_run.set_of, s1a_run.known_for = real
        self.assertFalse(d.exists())

    def test_a_run_that_set_down_something_else_is_a_halt(self):
        root = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        a = self.drive(root, "alone")                    # the other place of the cell does not turn with the place written: the frames are other
        self.assertEqual((a["state"], a["again"]["judge"]), ("halted", "PASS"))
        self.assertEqual(a["why"], ["the run made again did not set down what the stored run set down: ['bit_5', 'frames', 'records', 'table']"])
        self.assertEqual(a["after_a_halt"], AG.AFTER_A_HALT)
        root = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        a = self.drive(root, "unkept")                   # a stop at reading C: left to the owner in S4.4c's chain, and a halt here
        self.assertEqual((a["state"], a["again"]["outcome"], len(a["why"])), ("halted", "stopped at reading C", 1))
        calls: list[str] = []
        self.assertEqual((self.drive(root, runner=self.runner(calls=calls))["state"], calls), ("halted", []), "and it is not made again")

    def test_the_same_image_or_another_set_shows_nothing(self):
        old_root, old_exp = self.old()
        root = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        a = AG.drive(root, HC.the_set(stc.PLACE, 1)[1], HC.known(), self.runner(), stored_root=root.parent / "none")
        self.assertEqual((a["state"], a["why"][0][:41], root.joinpath("run00").exists()), ("halted", "the set of the stored run cannot be had: ", False))
        # the stored chain itself as the one made again: the same image
        same = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        shutil.copytree(old_root, same)
        a = AG.assess(same, AG.stored_set(old_root, HC.known()), HC.known(), old_root)
        self.assertEqual((a["state"], a["why"]), ("halted", ["the run was made with the image of the stored run: nothing is shown of another"]))
        # a set with another console line: more than the image is other
        root = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        exp = dict(HC.the_set(stc.PLACE, 1)[1], stage="another run")
        saved = HC.the_set
        try:
            HC.the_set = lambda kind, k: (saved(kind, k)[0], exp)
            a = self.drive(root, exp=exp)
        finally:
            HC.the_set = saved
        self.assertEqual((a["state"], a["why"]), ("halted", ["the run was not made with the set of the stored run: more than the image is other"]))

    def test_nothing_is_sent_where_the_run_could_not_be_made(self):
        root = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        calls: list[str] = []
        a = self.drive(root, runner=self.runner(calls=calls), refuses=lambda out: "the run script refuses the run (no board)")
        self.assertEqual((a["state"], a["held"], calls, root.joinpath("run00").exists()), ("not made", "nothing was sent: the run script refuses the run (no board)", [], False))
        exp = dict(HC.the_set(stc.PLACE, 1)[1], image_sha256="0" * 64)
        a = self.drive(root, exp=exp, runner=self.runner(calls=calls))
        self.assertEqual((a["state"], a["held"], calls), ("not made", "nothing was sent: the image of the build, which the run script would load, is not the image the set declares", []))

        def fails(out: Path) -> None:
            raise RuntimeError("the board did not come up fresh")
        a = self.drive(root, runner=fails)
        self.assertEqual((a["state"], a["held"], root.joinpath("run00").exists()), ("not made", "nothing was sent: the board did not come up fresh", False))

    def test_the_stored_run_of_the_board_and_the_command(self):
        out = io.StringIO()
        d = Path(scratch_dirs.mkdtemp(prefix="smagain_")) / "again"
        with contextlib.redirect_stdout(out):
            rc = AG.main(["--dir", str(d)])
        self.assertEqual((rc, out.getvalue().splitlines()[-1], d.exists()), (0, "s4_4c1 made again: not made", False))
        said = json.loads(out.getvalue()[:out.getvalue().rindex("}") + 1])
        self.assertEqual((said["stored"]["dir"], said["stored"]["judge"], said["stored"]["result_sha256"], said["stored"]["made_with"]["image_sha256"], said["set"]),
                         ("evidence/s4_4c_17A6/run00", "PASS", "4b3211dfc7a96f86232efed9b80f0229d98e5ddb3caa9856749548a5b5da6080", T.IMAGE_OF_S4_0[0], "s4_4c1"))
        # the set of the build is the stored run's but for the image
        new, old = s1a_run.set_of(AG.SET), AG.stored_set(AG.STORED, s1a_run.known_for(AG.SET))
        self.assertEqual({k for k in set(new) | set(old) if new.get(k) != old.get(k)}, set(AG.OF_THE_IMAGE))


if __name__ == "__main__":
    unittest.main()
