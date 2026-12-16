#!/usr/bin/env python3
"""S5.1 to S5.3 (docs/s5_plan.md, sections 4, 5 and 11): the runs and lists, the twin's model of the family s5a, the
judge, the decoding, the sets in the run script, and the three chains — on the twin and on the pretend board, over a
made-up device (tests/s5_made_up.py). No board is touched."""
from __future__ import annotations

import json, shutil, subprocess, sys, unittest, unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s5_chain as C  # noqa: E402
import s5_decode as D  # noqa: E402
import s5_judge as J  # noqa: E402
import s5_made_up as M  # noqa: E402
import s5_states as st  # noqa: E402
import scratch_dirs  # noqa: E402
from s5_made_up import once  # noqa: E402

DESIGN, CENSUS = M.DESIGN, json.loads(s2_2_shares.CENSUS.read_text())
REG = st9.registers(DESIGN)
SPARE = (0xB8C, 90, 31)                                # a place of the made-up device where nothing shows


def frames_of(shows=None) -> dict:
    """What every member's frames are, over the frames of the LUTs, worked out here and not by the twin."""
    shows = M.places() if shows is None else shows
    out = {}
    for m in st.MEMBERS:
        words = st.contents(m)
        its = {g + f: [0] * 101 for g in M.GROUPS for f in range(4)}
        for far, w, b, inv, of in shows:
            v = inv
            for n in of:
                v ^= words[n >> 6] >> (n & 63) & 1
            its.setdefault(far, [0] * 101)[w] |= v << b
        out[m] = its
    return out


def plain() -> dict:
    return once("the frames of all members", frames_of)


class TheRuns(unittest.TestCase):
    def test_the_members_and_how_each_is_read(self) -> None:
        self.assertEqual(list(st.MEMBERS), DESIGN["members"]["names"])
        self.assertEqual([m for m in st.MEMBERS if st.kind_of(m) == st.WHOLE], ["zero", "one", "w16"])
        self.assertEqual((st.set_of("d3"), st.LUTS, st.CELLS, st.WORDS), ("s5_d3", 512, 32768, 16))
        for f in (st.kind_of, st.set_of, st.contents):
            self.assertRaisesRegex(ValueError, "no member 'w17'", f, "w17")

    def test_what_a_cell_holds_and_what_the_design_reads_of_it(self) -> None:
        self.assertEqual([st.cell(f"d{j}", 0b101_0000_1100_0011) for j in range(15)], [1, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 0, 1])
        self.assertEqual((st.cell("zero", 5), st.cell("one", 5)), (0, 1))
        self.assertEqual(st.cell("w2", 64 * 7 + 9), st.hashed(1031) >> 9 & 1)
        self.assertRaisesRegex(ValueError, "no cell 32768", st.cell, "one", 32768)
        self.assertRaisesRegex(ValueError, "no cell -1", st.cell, "one", -1)
        words = tuple(1 << (n % 64) for n in range(512))
        self.assertEqual((st.outputs(words, 0, 3), st.outputs(words, 1, 3), st.outputs(words, 1, 35), st.outputs(words, 3, 63)), (1 << 3, 0, 1 << 3, 1 << 31))
        self.assertEqual([st.check_of(w, 0) for w in ((0,) * 512, (1,) * 512, (1,) + (0,) * 511, (0,) + (1,) * 511, (1, 1) + (0,) * 510)], [0, 3, 5, 5, 1])

    def test_the_list_of_accesses(self) -> None:
        e = st.accesses("w3", DESIGN)
        words = st.contents("w3")
        mark = next(i for i, x in enumerate(e) if x[0] == st.A_MARK)
        self.assertEqual((len(e), e[mark], e[-1]), (4292, (st.A_MARK, 0, st.MARK_FRAMES), (st.A_MARK, 0, st.MARK_END)))
        self.assertEqual((e[mark - 1], e[mark + 1]), ((st.A_READ, REG["COUNT"], 0),) * 2, "the counter on both sides of the frames")
        first, second = e[:mark - 1], e[mark + 2:-1]
        self.assertEqual(first, second, "every cell before the frames, and every cell again after them")
        self.assertEqual(first[:5], [(st.A_WRITE, REG["WORD"], 0), (st.A_EXPECT, REG["WORD"], 0), (st.A_WRITE, REG["LUT_ADDR"], 0),
                                     (st.A_EXPECT, REG["LUT_DATA"], sum((words[b] & 1) << b for b in range(32))), (st.A_EXPECT, REG["CHECK"], st.check_of(words, 0))])
        self.assertEqual(sum(x[:2] == (st.A_EXPECT, REG["LUT_DATA"]) for x in first), 1024)
        self.assertEqual(sum(x[:2] == (st.A_EXPECT, REG["CHECK"]) for x in first), 64)
        self.assertEqual({x[1] for x in e if x[0] == st.A_WRITE}, {REG["WORD"], REG["LUT_ADDR"]})
        self.assertEqual(st9.may_write(e, DESIGN), 0x00001010)

    def test_the_plans_of_the_device(self) -> None:
        for member in ("zero", "one", "w16"):
            plans = [st.plan(st.WHOLE, s, dict(DESIGN, member=member), CENSUS) for s in range(8)]
            self.assertEqual([len(p["reads"]) for p in plans], [174, 174, 174, 176, 172, 176, 172, 82], "eight runs: a list holds 178 reads")
            self.assertEqual(sorted(far + j for p in plans for far, n in p["reads"] for j in range(n)), sorted(s2_2_shares.layout(CENSUS)["block0"]))
            self.assertEqual((max(p["result_words"] for p in plans), {p["may_write"] for p in plans}, {len(p["states"]) for p in plans}), (95062, {0x1010}, {1}))
        cand = {"frames_with_candidates": ["0x00000a01", "0x00000a02", "0x00000a09"]}
        p = st.plan(st.OVER, None, dict(DESIGN, member="d0"), CENSUS, cand)
        self.assertEqual(p["reads"], [(0xA00, 3), (0xA09, 3)], "the reads of three that deliver them")
        d = dict(DESIGN, member="d0")
        w = dict(DESIGN, member="w16")
        for why, args in (("which member", (st.OVER, None, DESIGN, CENSUS, cand)), ("is read over the candidates, not whole", (st.WHOLE, 0, d, CENSUS)),
                          ("is read whole, not over", (st.OVER, None, w, CENSUS, cand)), ("one share of 8: which", (st.WHOLE, None, w, CENSUS)),
                          ("one share of 8: which", (st.WHOLE, 8, w, CENSUS)), ("one share of 8: which", (st.WHOLE, -1, w, CENSUS)), ("read in one run", (st.OVER, 0, d, CENSUS, cand)),
                          ("what S5.1 found is not given", (st.OVER, None, d, CENSUS)), ("no candidate", (st.OVER, None, d, CENSUS, {"frames_with_candidates": []})),
                          ("no address of block type 0", (st.OVER, None, d, CENSUS, {"frames_with_candidates": ["0x00c00000"]})),
                          ("1300 reads; a run's list holds 178", (st.OVER, None, d, CENSUS, {"frames_with_candidates": [f"{f:#010x}" for f in s2_2_shares.layout(CENSUS)["block0"]]}))):
            with self.subTest(why):
                self.assertRaisesRegex(ValueError, why, st.plan, *args)


class TheTwin(unittest.TestCase):
    def test_a_place_gives_the_sum_of_its_cells_and_a_write_to_what_takes_none_is_said(self) -> None:
        shows = [(0xB84, 3, 7, 0, [5]), (0xB84, 3, 8, 1, [5]), (0xB84, 4, 0, 0, [1, 2, 3]), (0xB84, 4, 1, 0, [1, 2])]
        p, r, _ = M.twin("w1", shows=shows)
        f = J.frames(r.words)[0xB84]
        x = [st.cell("w1", n) for n in range(6)]
        self.assertEqual([f[3] >> 7 & 1, f[3] >> 8 & 1, f[4] & 1, f[4] >> 1 & 1], [x[5], 1 - x[5], x[1] ^ x[2] ^ x[3], x[1] ^ x[2]])
        self.assertEqual(r.violations, [])
        entries = [(st.A_WRITE, REG["LUT_DATA"], 1), (st.A_MARK, 0, 0), (st.A_MARK, 0, 1)]
        k = M.known("w1")
        r = M.T.Run(states=[{}], reads=p["reads"], entries=entries, w19=1 << 0x10, w26=M.ID, cells=[], design_e=(st.contents("w1"), shows))
        self.assertEqual(r.violations, ["VIOLATION write 40000010: no register of s5a that is written"])
        self.assertEqual(k["member"], "w1")


class TheJudge(unittest.TestCase):
    def clean(self, member: str = "w5", share: int | None = None):
        return once(("clean", member, share), lambda: (lambda x: (*x, M.judged(*x)))(M.twin(member, share)))

    def test_a_run_of_each_kind_passes_and_is_known_by_what_the_design_read(self) -> None:
        p, r, k, v = self.clean()
        self.assertEqual((v["verdict"], v["problems"], v["run"], v["frames_read"]), ("PASS", [], {"member": "w5", "kind": st.OVER, "share": None}, sum(n for _, n in p["reads"])))
        self.assertEqual((v["pl"]["member"], v["registers"]["CTL0"]["value"], r.violations), ("w5", M.CTL0, []))
        self.assertEqual(J.HDR, r.hb, "every run has one layout")
        _, r, _, v = self.clean("one", 2)
        self.assertEqual((v["verdict"], v["run"]), ("PASS", {"member": "one", "kind": st.WHOLE, "share": 2}))
        self.assertEqual(r.hb, J.HDR)

    def test_the_frames_of_a_result(self) -> None:
        p, r, _, _ = self.clean()
        got = J.frames(r.words)
        self.assertEqual(sorted(got), sorted(far + j for far, n in p["reads"] for j in range(n)))
        self.assertTrue(all(got[far] == words for far, words in plain()["w5"].items() if far in got and any(words)))
        for name, change in (("a run that stopped", lambda w: w.__setitem__(2, 0xA0A)), ("a record less", lambda w: w.__delitem__(slice(-J.REC, None))),
                             ("two states", lambda w: w.__setitem__(32 + 7, 2)), ("a record with a code", lambda w: w.__setitem__(J.HDR + 3 * J.REC + 2, 0x10)),
                             ("another read's record", lambda w: w.__setitem__(J.HDR + 3 * J.REC + 15, 0)), ("no frames", lambda w: w.__setitem__(J.HDR + 2 * J.REC + 14, 0)),
                             ("an address twice", lambda w: w.__setitem__(J.HDR + 3 * J.REC, w[J.HDR + 2 * J.REC]))):
            with self.subTest(name):
                w = list(r.words); change(w)
                self.assertRaises(ValueError, J.frames, w)
        for n in (0, 10, 63, 64, 200):                   # too short to say what run it was
            self.assertRaises(ValueError, J.frames, r.words[:n])

    def test_another_member_than_the_one_planned_stops_at_the_first_reading(self) -> None:
        p, r, k = M.twin("w5", holds="w6")
        v = M.judged(p, r, k)
        self.assertEqual((v["verdict"], r.status & 0xF00), ("FAIL", 0xA00))
        self.assertEqual([d for d in r.dmas if len(d) > 2 and d[1] == "READ"], [], "no frame was read")

    def test_a_result_of_another_member_is_not_taken_for_the_planned_one(self) -> None:
        p, r, k, _ = self.clean()
        v = J.judge(r.words, dict(k, member="w6"), M.s2_3_judge.planned_words(r.params, p["reads"], p["entries"], DESIGN))
        self.assertEqual(v["verdict"], "FAIL")
        self.assertIn("the LUTs hold the member w5; the run was planned for w6", v["problems"])

    def test_a_cell_that_changes_under_the_frames_and_an_output_that_is_stuck(self) -> None:
        p, r, k = M.twin("w5", fault="edisturb@3")
        v = M.judged(p, r, k)
        self.assertEqual((v["verdict"], r.status), ("FAIL", 0xA0B), "a reading after the frames was not what the list says")
        p, r, k = M.twin("zero", 0, fault="estuck")
        self.assertEqual((M.judged(p, r, k)["verdict"], r.status), ("FAIL", 0xA0A))
        p, r, k = M.twin("w5", fault="countstuck")
        v = M.judged(p, r, k)
        self.assertEqual(v["verdict"], "FAIL")
        self.assertTrue(any("the design's clock did not go on" in x for x in v["problems"]), v["problems"])

    def altered(self, change_entries, member: str = "w5", holds=None):
        """A run whose list of accesses was changed, judged as if the change had been planned: what is left to the
        design's side is all that can see it."""
        k = M.known(member)
        p = st.plan(st.kind_of(member), None, k, k["census"], k["candidates"])
        entries = change_entries(list(p["entries"]))
        words = st.contents(member) if holds is None else holds
        r = M.T.Run(states=[{}], reads=p["reads"], entries=entries, w19=st9.may_write(entries, DESIGN), w26=M.ID, cells=[], design_e=(words, M.places()))
        self.assertEqual(r.status, 1, "the run itself goes through")
        return J.judge(r.words, k, M.s2_3_judge.planned_words(r.params, p["reads"], entries, DESIGN))

    def test_what_the_list_leaves_out_is_asked_of_the_log(self) -> None:
        mark = next(i for i, x in enumerate(st.accesses("w5", DESIGN)) if x[0] == st.A_MARK)
        data = [i for i, x in enumerate(st.accesses("w5", DESIGN)) if x[1] == REG["LUT_DATA"]]
        check = [i for i, x in enumerate(st.accesses("w5", DESIGN)) if x[1] == REG["CHECK"]]
        for says, change in (("after the frames the design read out 1023 of its 1024 words", lambda e: e[:data[1500]] + e[data[1500] + 1:]),
                             ("before the frames the design read out 1023 of its 1024 words", lambda e: e[:data[7]] + e[data[7] + 1:]),
                             ("before the frames CHECK is not what the cells read out give, or was not read, at 1 address(es), the first 4", lambda e: e[:check[4]] + e[check[4] + 1:]),
                             ("the counter was not read before the frames and after them", lambda e: e[:mark - 1] + e[mark:]),
                             ("is read a second time in one pass", lambda e: e[:data[7]] + [e[data[7]]] + e[data[7]:]),
                             ("the list of accesses is not the one the plan makes for this run", lambda e: e[:1] + e[:1] + e[1:])):
            with self.subTest(says):
                v = self.altered(change)
                self.assertEqual(v["verdict"], "FAIL")
                self.assertTrue(any(says in x for x in v["problems"]), v["problems"])

    def test_contents_that_are_no_member(self) -> None:
        words = list(st.contents("w5")); words[200] ^= 1 << 17

        def as_held(e):
            return [(k, a, st.outputs(tuple(words), w, x) if a == REG["LUT_DATA"] else st.check_of(tuple(words), x) if a == REG["CHECK"] else v)
                    for (k, a, v), w, x in self.walked(e)]
        v = self.altered(as_held, holds=tuple(words))
        self.assertEqual((v["verdict"], v["pl"]["member"]), ("FAIL", None))
        self.assertIn("what the LUTs hold is no member of the family", v["problems"])

    @staticmethod
    def walked(entries):
        w = x = 0
        for kind, addr, value in entries:
            if kind == st.A_WRITE and addr == REG["WORD"]:
                w = value
            if kind == st.A_WRITE and addr == REG["LUT_ADDR"]:
                x = value
            yield (kind, addr, value), w, x

    def test_without_the_design_or_the_census_nothing_passes(self) -> None:
        p, r, k, _ = self.clean()
        words = M.s2_3_judge.planned_words(r.params, p["reads"], p["entries"], DESIGN)
        for known in (None, {x: v for x, v in k.items() if x != "registers"}, {x: v for x, v in k.items() if x != "census"}, {x: v for x, v in k.items() if x != "candidates"}):
            self.assertEqual(J.judge(r.words, known, words)["verdict"], "FAIL")
        v = J.judge(r.words, {x: v for x, v in k.items() if x != "census"}, words)
        self.assertIn("the census was not given: the lists cannot be held to the plan of the run", v["problems"])


class TheDecoding(unittest.TestCase):
    def found(self, frames=None):
        f = plain() if frames is None else frames
        return D.candidates(f["zero"], f["one"])

    def test_every_cell_is_found_and_every_check_bit_is_parted_from_the_cell_it_claims(self) -> None:
        f = plain()
        found = self.found()
        self.assertEqual((len(found), any(found.values())), (32768 + 12 * 12, False), "twelve of the thirteen check bits of a frame follow zero and one")
        x = D.cells(found, f)
        self.assertTrue(x["table"] == {n: (M.at(n), False) for n in range(st.CELLS)})
        self.assertEqual((len(x["false"]), x["without"], x["several"], x["cells_claimed_after_the_digits"]), (144, [], [], 32768))
        self.assertEqual(x["claims_a_cell_after_the_digits"], {1: 32768 - 144, 2: 144}, "the digits alone leave every one of them standing")
        self.assertEqual(sum(x["false_parted_by"].values()), 144)
        self.assertEqual({place[1] for place, _, _ in x["false"]}, {M.CHECK_WORD})
        self.assertEqual(len(D.others(found, f)), 12, "and the thirteenth moves and is no candidate")
        c = D.confirmed(x["table"], f["w16"])
        self.assertEqual((c["holds"], c["as_the_table_says"], c["wrong"], c["not_read"]), (True, 32768, [], []))

    def test_cells_shown_inverted(self) -> None:
        f = frames_of(M.places(inverted={5, 700, 32767}))
        x = D.cells(self.found(f), f)
        self.assertEqual(sorted(n for n, (_, inv) in x["table"].items() if inv), [5, 700, 32767])
        self.assertTrue(D.confirmed(x["table"], f["w16"])["holds"])

    def test_a_cell_that_shows_nowhere_and_one_that_shows_twice(self) -> None:
        f = frames_of(M.places(without={77}))
        x = D.cells(self.found(f), f)
        self.assertEqual((x["without"], 77 in x["table"], len(x["table"])), ([77], False, 32767))
        self.assertFalse(D.confirmed(x["table"], f["w16"])["holds"], "a table that is not whole confirms nothing, though all it has is right")
        f = frames_of(M.places() + [SPARE + (0, [78])])
        x = D.cells(self.found(f), f)
        self.assertEqual((x["several"], 78 in x["table"]), ([(78, sorted([M.at(78), SPARE]))], False))

    def test_a_table_with_two_cells_exchanged_is_contradicted(self) -> None:
        f = plain()
        table = {n: (M.at(n), False) for n in range(st.CELLS)}
        a = 100
        b = next(n for n in range(a + 1, 200) if st.cell("w16", n) != st.cell("w16", a))
        table[a], table[b] = table[b], table[a]
        c = D.confirmed(table, f["w16"])
        self.assertEqual((c["holds"], c["wrong"], c["as_the_table_says"]), (False, [a, b], 32766))
        less = {far: w for far, w in f["w16"].items() if far != 0xB84}
        self.assertEqual(len(D.confirmed(table, less)["not_read"]), sum(p[0] == 0xB84 for p, _ in table.values()))
        for m in ("zero", "d4", "w15"):
            self.assertRaisesRegex(ValueError, "it confirms nothing", D.confirmed, table, f[m], m)

    def test_what_is_not_read_is_not_decoded(self) -> None:
        f = plain()
        found = self.found()
        self.assertRaisesRegex(ValueError, "not read over the same frames", D.candidates, f["zero"], {k: v for k, v in f["one"].items() if k != 0xB84})
        self.assertRaisesRegex(ValueError, "not as many words", D.candidates, f["zero"], {**f["one"], 0xB84: [0] * 100})
        self.assertRaisesRegex(ValueError, "the member d7 was not read", D.cells, found, {k: v for k, v in f.items() if k != "d7"})
        self.assertRaisesRegex(ValueError, "the member w9 was not read", D.cells, found, {k: v for k, v in f.items() if k != "w9"})
        self.assertRaisesRegex(ValueError, r"under w9 1 frame\(s\) with candidates were not read", D.cells, found, {**f, "w9": {k: v for k, v in f["w9"].items() if k != 0xB84}})

    def test_no_layout_is_assumed(self) -> None:
        text = (ROOT / "host" / "s5_decode.py").read_text() + (ROOT / "host" / "s5_chain.py").read_text()
        for w in ("s2_5_rule", "rule.json", "six_moves", "s5_predict", "prediction.json", "half_word"):
            self.assertNotIn(w, text)


class TheSets(unittest.TestCase):
    def setUp(self) -> None:
        M.prepared()

    def test_a_set_for_each_member_which_differ_in_the_file_alone(self) -> None:
        built = json.loads((ROOT / "pl" / "s5a" / "build.json").read_text())
        sets = {m: json.loads(s1a_run.STAGES[st.set_of(m)]["expected"].read_text()) for m in st.MEMBERS}
        other = json.loads(s1a_run.STAGES["s2_5f"]["expected"].read_text())
        for m, s in sets.items():
            self.assertEqual((s["pl_design"]["sha256"], s["pl_design"]["file"], s["pl_design"]["card_name"]),
                             (built["members"][m]["sha256"], f"build/pl/s5a_{m}.bit", f"s5a_{m}.bit"))
            self.assertLessEqual(len(s["pl_design"]["card_name"].split(".")[0]), 8, "a name the card can have")
            self.assertEqual({k: v for k, v in s.items() if k not in ("pl_design", "stage")}, {k: v for k, v in sets["zero"].items() if k not in ("pl_design", "stage")})
            self.assertEqual([i for i in range(32) if s["params"][i] != other["params"][i]], [26], "S2.5's set with another identification word")
            self.assertEqual((s["image_sha256"], int(s["params"][26], 16)), (other["image_sha256"], M.ID))
            self.assertEqual((s1a_run.STAGES[st.set_of(m)]["member"], "candidates" in s1a_run.STAGES[st.set_of(m)]), (m, st.kind_of(m) == st.OVER))
        self.assertEqual(len({s["pl_design"]["sha256"] for s in sets.values()}), 33)

    def test_the_dry_run_and_what_is_refused(self) -> None:
        def dry(*args: str):
            return subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), *args, "--dry-run"], capture_output=True, text=True)
        r = dry("--stage", "s5_one", "--share", "3")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("the member whole, share 3: 1 states, 4292 entries in the list of accesses, 176 reads a state", r.stdout)
        self.assertIn("fatload mmc 0:1", r.stdout)
        self.assertIn("s5a_one.bit", r.stdout)
        r = dry("--stage", "s5_one")
        self.assertEqual((r.returncode, "is of one share of the census's addresses" in r.stdout), (2, True), r.stdout)
        if not st.CANDIDATES.is_file():
            r = dry("--stage", "s5_d3")
            self.assertEqual((r.returncode, "that is not stored" in r.stdout), (2, True), r.stdout)

    def test_what_the_run_script_knows_of_a_set(self) -> None:
        k = s1a_run.known_for("s5_w16")
        self.assertEqual((k["member"], k["name"], k["ctl0_in_s2_2"], "candidates" in k), ("w16", "s5a", M.CTL0, False))
        self.assertNotIn("member", C.known_of_the_device())


class TheChains(unittest.TestCase):
    """All three chains over the made-up device. The runs of the whole are made once; each test has its own copy."""

    KNOWN = {k: v for k, v in M.known_for("zero", 22, ctl0_in_s2_2=M.CTL0).items() if k != "member"}

    @classmethod
    def runner(cls, root: Path, per_run: dict | None = None, shows=None):
        def run(member: str, share, out: Path) -> None:
            k = dict(cls.KNOWN, member=member)
            if st.kind_of(member) == st.OVER:
                k["candidates"] = json.loads((root.parent / "1" / "candidates.json").read_text())
            M.run_board(member, share, out, k, shows=shows, **((per_run or {}).get(out.name, {})))
        return run

    @classmethod
    def drive(cls, at: Path, part: int, **kw) -> dict:
        dirs = {p: at / str(p) for p in (1, 2, 3)}
        shows, per_run = kw.pop("shows", None), kw.pop("per_run", None)
        before, why = C.up_to(part, dirs, cls.KNOWN, kw.get("committed", lambda p: ""))
        kw.setdefault("committed", lambda p: "")
        return C.drive(part, dirs[part], C.built_sets(part), cls.KNOWN, cls.runner(dirs[part], per_run, shows), before, why, **kw)

    @classmethod
    def made(cls) -> Path:
        def make() -> Path:
            M.prepared()
            at = Path(scratch_dirs.mkdtemp(prefix="smchain5_"))
            for part in (1, 2, 3):
                a = cls.drive(at, part)
                if a["state"] != "complete":
                    raise AssertionError((part, a["state"], a.get("why"), a.get("held")))
            return at
        return once("the three chains", make)

    def copy(self) -> Path:
        at = Path(scratch_dirs.mkdtemp(prefix="smcopy5_")) / "c"
        shutil.copytree(self.made(), at)
        return at

    def look(self, at: Path, part: int) -> dict:
        dirs = {p: at / str(p) for p in (1, 2, 3)}
        before, _ = C.up_to(part, dirs, self.KNOWN, lambda p: "")
        return C.assess(part, dirs[part], C.built_sets(part), self.KNOWN, before)

    def test_the_runs_of_the_device(self) -> None:
        k = dict(DESIGN, census=CENSUS)
        one, two, three = (C.runs_of(p, k) for p in (1, 2, 3))
        self.assertEqual((len(one), one[0], one[7], one[8], one[15]), (16, ("zero", 0), ("zero", 7), ("one", 0), ("one", 7)))
        self.assertEqual((len(two), two[0], two[14], two[15], two[29]), (30, ("d0", None), ("d14", None), ("w1", None), ("w15", None)))
        self.assertEqual(three, [("w16", s) for s in range(8)])

    def test_the_three_parts_from_nothing_to_a_confirmed_table(self) -> None:
        at = self.made()
        one, two, three = (json.loads((at / str(p) / C.PRODUCT[p]).read_text()) for p in (1, 2, 3))
        self.assertEqual((one["candidates"], one["candidates_inverted"], one["frames_with_candidates"][f"{0xB84:#010x}"] > 0, len(one["frames_with_candidates"])), (32912, 0, True, 12))
        self.assertTrue(one["outcome"].startswith("1: as many candidates as the design has cells (32912), or more: 144 more"))
        self.assertEqual(sum(len(p["bits"]) + len(p["bits_inverted"]) for p in one["places"]), 32912)
        self.assertEqual((two["outcome"], two["false_claimants"], len(two["luts"]), len(two["false"]), two["bits_that_move_and_are_no_candidates"]),
                         (f"5: one place for each of the {st.CELLS} cells", 144, 512, 144, 12))
        import jsonschema
        jsonschema.Draft202012Validator(json.loads((ROOT / "schemas" / "lut_map_v1.schema.json").read_text())).validate(two)
        for lut in (0, 5, 255, 511):
            e = two["luts"][lut]
            self.assertEqual((e["lut"], e["site"], e["position"], e["inverted"]), (lut, DESIGN["lut"]["sites"][lut // 4]["name"], "ABCD"[lut % 4] + "6LUT", []))
            self.assertEqual([(int(f, 16), w, b) for f, w, b in e["places"]], [M.at(64 * lut + a) for a in range(64)])
        self.assertEqual((three["holds"], three["as_the_table_says"], three["wrong"], three["member"]), (True, 32768, [], "w16"))
        for part, n in ((1, 2 * len(C.st.shares(self.KNOWN["census"], self.KNOWN))), (2, 30), (3, len(C.st.shares(self.KNOWN["census"], self.KNOWN)))):
            chain = json.loads((at / str(part) / "chain.json").read_text())
            self.assertEqual((chain["state"], len(chain["runs"]), chain["runs_planned"], len(chain["made_with"]["designs"])), ("complete", n, n, len(C.MEMBERS[part])))
            self.assertFalse([k for r in chain["runs"] for k in r if k.startswith("_")] + [k for k in chain["closing"] if k.startswith("_")])
            self.assertTrue((at / str(part) / C.KEPT_IMAGE).is_file())
            self.assertEqual(sorted(p.name for p in (at / str(part)).glob("expected_*.json")), sorted(C.kept_name(m) for m in C.MEMBERS[part]), "the sets are kept with the runs")

    def test_no_second_run_before_the_first_is_committed_and_no_part_before_the_one_before_it_stands(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smheld5_"))
        a = self.drive(at, 1, committed=lambda p: f"{p.name} is not committed whole")
        self.assertEqual((a["state"], len(a["runs"]), a["held"], "blocked" in a), ("go on", 1, "no second run before the first is committed: run00 is not committed whole", False))
        self.assertEqual(self.look(at, 2)["state"], "waits")
        a = self.drive(at, 2)
        self.assertEqual((a["state"], a["runs"], list((at / "2").glob("run*"))), ("waits", [], []))
        at = self.copy()
        shutil.rmtree(at / "3"); shutil.rmtree(at / "2")
        for says, committed, change in (("1 is not committed whole", lambda p: f"{p.name} is not committed whole", lambda: None),
                                        ("candidates.json of part 1 is not what its stored runs give", lambda p: "", lambda: self.alter(at / "1" / "candidates.json")),
                                        ("candidates.json of part 1 is not there", lambda p: "", lambda: (at / "1" / "candidates.json").unlink())):
            with self.subTest(says):
                change()
                a = self.drive_over(at, 2, committed)
                self.assertEqual((a["state"], a["runs"], "blocked" in a), ("go on", [], False))
                self.assertIn(says, a["held"])
                self.assertEqual(list((at / "2").glob("run*")), [])

    def drive_over(self, at: Path, part: int, committed) -> dict:
        return self.drive(at, part, committed=committed)

    @staticmethod
    def alter(path: Path) -> None:
        x = json.loads(path.read_text()); x["candidates"] += 1
        path.write_text(json.dumps(x, indent=1) + "\n")

    def test_a_stored_run_that_was_changed_is_not_relied_on(self) -> None:
        at = self.copy()
        p = at / "2" / "run07" / "result.bin"
        raw = bytearray(p.read_bytes()); raw[-2000] ^= 1; p.write_bytes(raw)
        a = self.look(at, 2)
        self.assertEqual(a["state"], "halted")
        self.assertIn("run07: the stored result is not the one whose checksum the board gave", a["why"])
        self.assertIn("were not looked at", " ".join(a["why"]))
        b = self.drive(at, 2)
        self.assertEqual((b["state"], (at / "2" / "table.json").exists()), ("halted", False), "the table of an earlier look is taken away")
        self.assertEqual(self.look(at, 3)["state"], "halted", "and what was run on it stands no more")

    def test_a_run_in_another_run_s_place(self) -> None:
        at = self.copy()
        shutil.rmtree(at / "2" / "run03"); shutil.copytree(at / "2" / "run04", at / "2" / "run03")
        a = self.look(at, 2)
        self.assertEqual(a["state"], "halted")
        self.assertIn("run03: the run record is of stage s5_d4, not s5_d3", a["why"])
        self.assertTrue(any("does not show" in w for w in a["why"]), a["why"])

    def test_the_sets_kept_with_the_runs(self) -> None:
        at = self.copy()
        name = at / "2" / C.kept_name("d5")
        kept = json.loads(name.read_text())
        other = dict(kept, pl_design=dict(kept["pl_design"], card_name="x.bit"))
        for says, change in (("is not the set the build writes now", lambda: name.write_text(json.dumps(other))), ("is not a file that can be read", lambda: name.write_text("{")),
                             ("do not name one image", lambda: name.write_text(json.dumps(dict(kept, image_bytes=1)))), ("are kept with the runs, not of all", name.unlink),
                             ("are not kept beside them", lambda: [p.unlink() for p in (at / "2").glob("expected_*.json")])):
            with self.subTest(says):
                change()
                a = self.look(at, 2)
                self.assertEqual(a["state"], "halted")
                self.assertTrue(any(says in w for w in a["why"]), a["why"])

    def test_the_runs_stand_under_the_image_kept_with_them_when_the_build_has_another(self) -> None:
        at = self.made()
        built = {m: dict(s, image_sha256="0" * 64, image_bytes=1, image_crc32="00000000") for m, s in C.built_sets(1).items()}
        self.assertEqual(C.assess(1, at / "1", built, self.KNOWN)["state"], "complete")

    def test_under_another_ctl0_the_first_run_halts_the_chain(self) -> None:
        a = C.assess(1, self.made() / "1", C.built_sets(1), dict(self.KNOWN, ctl0_in_s2_2="0x00000401"))
        self.assertEqual((a["state"], len(a["runs"])), ("halted", 1))
        self.assertIn("run00: CTL0 read 0x00000501 in this run and 0x00000401 in the runs of S2.2, under which the census's shares were read", a["why"])

    def test_a_run_that_fails_halts_the_chain_and_is_not_made_again(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smfail5_"))
        a = self.drive(at, 1, per_run={"run01": {"fault": "edisturb@2"}})
        self.assertEqual((a["state"], len(a["runs"])), ("halted", 2))
        b = self.drive(at, 1)
        self.assertEqual((b["state"], len(b["runs"])), ("halted", 2))

    def test_what_the_closing_of_part_1_says(self) -> None:
        lay = s2_2_shares.layout(self.KNOWN["census"])

        def closed(shows) -> dict:
            f = frames_of(shows)
            return C.close_1({m: {far: f[m].get(far, [0] * 101) for far in lay["block0"]} for m in st.UNIFORM}, self.KNOWN)
        c = closed(M.places(without=set(range(64)), checks=False))
        self.assertEqual((c["problems"], c["outcome"]), ([], "2: fewer candidates (32704) than the design has cells (32768)"), "reported, and no halt")
        c = closed(M.places(moved={9: (0xA03, 5, 5)}, checks=False))
        self.assertIn("3: and candidates where no LUT can lie whole", c["outcome"])
        self.assertIn("1 column(s) of the census hold fewer candidates than one LUT has cells", c["problems"][0])
        c = closed([])
        self.assertEqual((c["problems"], c["candidates"]), (["nothing follows the content of the LUTs"], 0))
        f = plain()
        c = C.close_1({m: f[m] for m in st.UNIFORM}, self.KNOWN)
        self.assertIn("under zero 12 addresses were read", c["problems"][0])
        with unittest.mock.patch.object(s2_2_shares, "LIST_MAX", 3):
            self.assertTrue(any("one run's list holds 3" in p for p in closed(None)["problems"]))

    def test_a_cell_without_a_place_or_with_two_gives_no_table_and_a_contradiction_confirms_nothing(self) -> None:
        for says, shows in ((r"1 cell\(s\) have no place, the first \[77\]", M.places(without={77})),
                            (r"1 cell\(s\) have more than one claimant after w15, the first 78", M.places() + [SPARE + (0, [78])])):
            f = frames_of(shows)
            c = C.close_2(f, D.candidates(f["zero"], f["one"]))
            self.assertRegex(c["problems"][0], says)
            self.assertEqual(c["outcome"], "6: not every cell has one place")
        lay = s2_2_shares.layout(self.KNOWN["census"])
        whole = {far: plain()["w16"].get(far, [0] * 101) for far in lay["block0"]}
        table = {n: (M.at(n), False) for n in range(st.CELLS)}
        self.assertEqual(C.close_3({"w16": whole}, table, self.KNOWN)["problems"], [])
        table[3] = (M.at(3), True)
        c = C.close_3({"w16": whole}, table, self.KNOWN)
        self.assertEqual((c["outcome"], c["wrong"]), ("a contradiction to the table", [3]))
        self.assertIn("addresses were read", C.close_3({"w16": plain()["w16"]}, table, self.KNOWN)["problems"][0])

    def test_one_frame_read_by_two_runs_of_a_member_is_refused(self) -> None:
        self.assertRaisesRegex(ValueError, "two runs of one read one frame", C.together, [{"member": "one", "_frames": {1: [0]}}, {"member": "one", "_frames": {1: [0]}}])

    def test_an_image_of_the_build_that_is_not_the_set_s_sends_nothing(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smimg5_"))
        a = self.drive(at, 1, refuses=lambda member, share, out: f"no {member} {share} {out.name}")
        self.assertEqual((a["held"], a["blocked"], (at / "1" / "run00").exists()), ("nothing was sent: no zero 0 run00", True, False))

    def test_the_command_line_on_the_device_says_where_the_chains_stand(self) -> None:
        M.prepared()
        for part in (1, 2, 3):
            r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s5_chain.py"), str(part)], capture_output=True, text=True)
            self.assertRegex(r.stdout, rf"\d+ run\(s\) stored of {(16, 30, 8)[part - 1]}; the chain: ", r.stderr)
        self.assertEqual(C.arguments("d3", None, Path("x")), ["--stage", "s5_d3", "--out", "x"])
        self.assertEqual(C.arguments("one", 4, Path("x")), ["--stage", "s5_one", "--share", "4", "--out", "x"])


if __name__ == "__main__":
    unittest.main()
