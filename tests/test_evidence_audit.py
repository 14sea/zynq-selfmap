"""Every stored run under evidence/, taken again (docs/s1b_review.md, finding F1).

The other tests of the stored evidence hold particular runs to what their records say of them. This one leaves none
out: every run record there is, its result judged again from its raw words by the judge of its set as that judge is
now, and held against what was stored beside it. A result that was altered, a verdict that was edited, a run nobody
wrote a test for: each shows here.

What is pinned below is what the audit found when it was first made (2026-11-19), with the reason beside it. No
database is read and nothing is graded."""
from __future__ import annotations

import collections
import json
import struct
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramr_chain  # noqa: E402
import bramr_states  # noqa: E402
import s1a_run  # noqa: E402
import test_s1b2 as row_tests  # noqa: E402

EVIDENCE = ROOT / "evidence"
# Runs whose record has a stop and no result of its own. Four pulls did not give the board's checksum, or the serial
# adapter dropped off the host; each of those results was taken from the card afterwards and is kept beside the run.
# The fifth was set aside when the console lost characters before anything could be pulled: there is no result.
# And run 2 of BRAM.17 as its chain halted on it (2026-12-28): one piece of the result did not come whole in five
# attempts. The result had been saved to the card and the card's copy held to the board's checksum; it was read back
# from the card after the board had been switched off and on, and is kept beside the run, both set aside.
RECOVERED = {"fifo_rate_17A6_2026-11-14/rate1_run01", "fifo_rate_17A6_2026-11-14/ratep_run03", "s1b1_17A6_2026-11-14/run1", "s1b1_17A6_2026-11-14/run2",
             "bram_17_17A6/halted_at_run02/run02"}
# The run of S5.6 stopped before the prober was started: U-Boot did not configure the PL (2026-12-21). There was nothing to pull.
NEVER_PULLED = {"s1b3_17A6_2026-11-17/halted_at_run51/run51", "s2_2_17A6_2026-11-22/halted_at_run01/run01", "s5_6a_17A6/halted_at_run00/run00"}
# Stored verdicts that are the judges' words of their day: the judges were given more to say afterwards (where the
# polling variable lay and what the polling loop was, 2026-11-15; the words of a record, 2026-11-14) and the stored
# files were left as they were. Directory: how many of its runs. PASS or FAIL is the same in every one of them.
OLDER_FORM = {"dx_17A6_2026-11-15": 18, "fifo_rate_17A6_2026-11-14": 19, "s1b0_17A6_2026-11-14": 1, "s1b0b_17A6_2026-11-14": 1, "s1b1_17A6_2026-11-14": 2}
# What they may lack, and nothing else: every field a stored verdict has must be what the judge writes now.
# All of it is about the polling loop that the overflow was traced to (plan, sections 15 to 22), but for the words of a
# record, which the first judge of the address register's value did not list.
ADDED_SINCE = {"params.polling_loop", "params.diagnostic.polling_loop", "params.extra_stack_words", "polling_variable", "records[].poll_variable_at", "records[].words"}
# The one run in which today's judge lists a problem the stored verdict does not have: the run that first met the
# overflow. Its header says the reference frame changed; its records imply a failure of the interface. Failed then, failed now.
ONE_PROBLEM_MORE = {"fifo_rate_17A6_2026-11-14/s1b1_run03": "the header's status is 0x300; the records imply 0x221"}
# The one run that the judge of its day failed and the judge now passes: run 0 of the pass of S4.4 on 2026-12-10, at
# which its chain halted. Its three problems were one — the counter's step across the 488 frames of a state, above a
# bound taken from runs that read 72. The bound of the pass was changed for it (docs/s4_plan.md, sections 54 and 55);
# the run was set aside as it was stored, and the pass does not rely on it. What differs in its verdict, and nothing else:
FAILED_BY_A_BOUND_SINCE_CHANGED = {"s4_4a_17A6/halted_at_run00/run00": ["pl.counter_not_a_step_at", "problems", "verdict"]}
# The two runs that were taken, not made, by the step that stores them: BRAM.18 (docs/bram_plan.md, section 60.4).
# They were made on 2026-12-27 as an experiment, by the run script in the place of the search's set of each side with
# the experiment's set and judge given it, so the record of each names that set of the search (the first name) — and
# the step holds each to its own set of that side (the second), the one kept beside the runs, by whose judge the
# verdict stored beside the result was written. The audit judges them by that one; the verdict the record names is
# the experiment's judge's, PASS for both.
TAKEN = {f"{bramr_chain.DIR.name}/run{k:02d}": (bramr_chain.MADE_AS[k], bramr_states.set_name(k)) for k in range(bramr_states.RUNS)}


def name(d: Path) -> str:
    return str(d.relative_to(EVIDENCE))


def difference(now, stored, at: str = "") -> tuple[list[str], list[str]]:
    """Where two verdicts are not the same: (what the stored one has and the judge now writes otherwise or not at all;
    what the judge now writes and the stored one does not have). Lists of records are gone through record by record."""
    if isinstance(now, dict) and isinstance(stored, dict):
        changed = [f"{at}.{k}".lstrip(".") + " (not written now)" for k in stored if k not in now]
        added = [f"{at}.{k}".lstrip(".") for k in now if k not in stored]
        for k in stored:
            if k in now:
                c, a = difference(now[k], stored[k], f"{at}.{k}".lstrip("."))
                changed += c; added += a
        return changed, added
    if isinstance(now, list) and isinstance(stored, list) and len(now) == len(stored) and all(isinstance(x, dict) for x in now + stored):
        changed, added = [], []
        for x, y in zip(now, stored):
            c, a = difference(x, y, at + "[]")
            changed += c; added += a
        return changed, added
    return ([] if now == stored else [at]), []


def set_of_a_run(d: Path, rec: dict) -> str:
    """The set a stored run is judged by: the one its record names — but for a run that was taken, the set the step
    that took it holds it to, where its record names the set in whose place it was made (TAKEN), and no other."""
    stage = rec.get("stage", "s1a")                      # the first run of all was recorded before runs named their set
    if name(d) in TAKEN:
        made_as, held_to = TAKEN[name(d)]
        if stage != made_as:
            raise ValueError(f"{name(d)} was taken as a run made in the place of {made_as}; its record names {stage}")
        return held_to
    return stage


def params_as_run(exp: dict, rec: dict) -> list[str]:
    """The block of parameters a stored run was given, from its set and what its record says was filled in when it
    was made: where a chain's run began, and — a run of S4 that writes — the word for COR1. (The word for COR1 was not
    filled in here till 2026-12-06; no stored run showed it, every one having been given zero, which is what the set
    has: the review of 847d898, docs/s4_plan.md, section 27.)"""
    params = list(exp["params"])
    if rec.get("chain"):
        params[s1a_run.P_START] = f"{int(rec['chain']['start'], 16):08x}"
    if rec.get("cor1"):
        params[s1a_run.P_COR1] = f"{int(rec['cor1']['word'], 16):08x}"
    return params


def audit() -> dict:
    """Every run record: (the run's name) -> what was found. Made once for the tests of this file."""
    def make() -> dict:
        row_tests.the_set()                              # builds the image and writes the sets, once
        out: dict[str, dict] = {}
        for rj in sorted(EVIDENCE.rglob("run.json")):
            d = rj.parent
            rec = json.loads(rj.read_text())
            stage = set_of_a_run(d, rec)
            home = d if (d / "result.bin").is_file() else d.with_name(d.name + "_recovered")
            one = out[name(d)] = {"stage": stage, "stop": rec.get("stop"), "own_result": home == d, "result": None}
            if not (home / "result.bin").is_file():
                continue
            raw = (home / "result.bin").read_bytes()
            stored = json.loads((home / "verdict.json").read_text())
            kept = [p for p in (d.parent / f"expected_{stage}.json", d.parent / "expected.json") if p.is_file()]
            exp = json.loads((kept[0] if kept else s1a_run.STAGES[stage]["expected"]).read_text())
            if rec.get("share"):                         # a run of one share of the census: its list, and the word that counts it
                exp = s1a_run.with_share(stage, exp, rec["share"]["index"])
            if stage in s1a_run.PLANS_AT_RUN_TIME:       # a run of S2.3: both lists made again from the design, the census and what S2.2 found, as the run script made them
                exp = s1a_run.with_plan(stage, exp, (rec.get("plan") or {}).get("share"))
            params = params_as_run(exp, rec)
            known = s1a_run.known_for(stage)             # what the run script hands the judge of this set: the known frames, or the set's own facts
            now = s1a_run.STAGES[stage]["judge"].judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(dict(exp, params=params)))
            now = json.loads(json.dumps(now))
            changed, added = difference(now, stored)
            one.update(result=home / "result.bin", crc_is_the_boards=len(raw) % 4 == 0 and f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}" == rec.get("board_crc32"),
                       verdict_now=now.get("verdict"), verdict_stored=stored.get("verdict"), judge_in_the_record=rec.get("judge"),
                       changed=sorted(set(changed)), added=sorted(set(added)), problems_now=now.get("problems"), problems_stored=stored.get("problems"))
        return out
    return row_tests.once("the audit of the stored evidence", make)


class TheParametersARunWasGiven(unittest.TestCase):
    def test_what_was_filled_in_when_the_run_was_made_is_filled_in_again(self):
        exp = {"params": ["00000000"] * 32}
        self.assertEqual(params_as_run(exp, {}), exp["params"])
        got = params_as_run(exp, {"cor1": {"word": "00020003", "from": "a stored verdict"}})
        self.assertEqual([(k, w) for k, w in enumerate(got) if w != "00000000"], [(s1a_run.P_COR1, "00020003")])
        got = params_as_run(exp, {"chain": {"start": "0x00400100"}, "cor1": {"word": "f0000000"}})
        self.assertEqual([(k, w) for k, w in enumerate(got) if w != "00000000"], sorted([(s1a_run.P_START, "00400100"), (s1a_run.P_COR1, "f0000000")]))
        self.assertEqual(exp["params"], ["00000000"] * 32, "the set is not changed")

    def test_every_stored_run_that_wrote_says_which_word_it_was_given_for_cor1(self):
        wrote = [rj for rj in sorted(EVIDENCE.rglob("run.json")) if "s4_0" in s1a_run.STAGES.get(json.loads(rj.read_text()).get("stage", "s1a"), {})]
        self.assertGreaterEqual(len(wrote), 3)
        row_tests.the_set()                              # the sets, as the audit has them
        for rj in wrote:
            rec = json.loads(rj.read_text())
            self.assertEqual(sorted(rec.get("cor1", {})), ["from", "word"], rj)
            exp = json.loads(s1a_run.STAGES[rec["stage"]]["expected"].read_text())
            self.assertEqual(params_as_run(exp, rec), s1a_run.set_of(rec["stage"])["params"], f"{rj}: the word S4.0 read, as the run script fills it in")


class TheSetARunIsJudgedBy(unittest.TestCase):
    def test_a_run_that_was_taken_is_judged_by_the_set_its_step_holds_it_to(self):
        self.assertEqual(TAKEN, {"bram_18_17A6/run00": ("bram_16_0", "bram_18_0"), "bram_18_17A6/run01": ("bram_16_1", "bram_18_1")})
        for k in (0, 1):
            d = EVIDENCE / "bram_18_17A6" / f"run{k:02d}"
            rec = json.loads((d / "run.json").read_text())
            self.assertEqual((rec["stage"], set_of_a_run(d, rec)), (f"bram_16_{k}", f"bram_18_{k}"))
            for other in (f"bram_16_{1 - k}", f"bram_18_{k}", "s1a"):
                with self.assertRaisesRegex(ValueError, f"bram_18_17A6/run0{k} was taken as a run made in the place of bram_16_{k}; its record names {other}$"):
                    set_of_a_run(d, {"stage": other})
            with self.assertRaisesRegex(ValueError, "its record names s1a$"):
                set_of_a_run(d, {})
        d = EVIDENCE / "bram_16_17A6" / "run00"                 # any other run by the set its record names: the search's own run among them
        self.assertEqual(set_of_a_run(d, json.loads((d / "run.json").read_text())), "bram_16_0")
        self.assertEqual((set_of_a_run(EVIDENCE / "s1a_17A6_2026-11-13" / "run1", {}), set_of_a_run(EVIDENCE / "anywhere" / "run00", {"stage": "bram_16_0"})), ("s1a", "bram_16_0"))

    def test_no_run_was_taken_but_those(self):
        """What marks a directory of runs that were taken is the record of the taking; there is one, and its runs are
        the ones listed here. And the audit judged each by the step's set: the verdict beside it is that judge's."""
        self.assertEqual(sorted(str(p.relative_to(EVIDENCE)) for p in EVIDENCE.rglob(bramr_chain.TAKEN_FILE)), ["bram_18_17A6/taken.json"])
        self.assertEqual(sorted(TAKEN), sorted(name(p.parent) for p in (EVIDENCE / "bram_18_17A6").rglob("run.json")))
        a = audit()
        self.assertEqual([(a[k]["stage"], a[k]["verdict_now"], a[k]["verdict_stored"], a[k]["judge_in_the_record"], a[k]["changed"], a[k]["added"], a[k]["own_result"]) for k in sorted(TAKEN)],
                         [(f"bram_18_{k}", "PASS", "PASS", "PASS", [], [], True) for k in (0, 1)])


class EveryStoredRun(unittest.TestCase):
    def test_how_many_there_are_and_which_have_no_result(self) -> None:
        a = audit()
        self.assertEqual(len(a), 573)                         # 185 at the close of S1b; S2.0, S2.1 and S2.2 since: its eight runs and one that stopped; the five runs of S2.3; the eight of S2.4, part 1, and the four of part 2; the eight of S2.5, part 1, and the seventeen of part 2; the two runs of S3.0, under the carrier and under s2a; the two runs of S3.1, under s3a; the nineteen runs of S3.2; the run of S3.3; the nineteen runs of S3.4, part 1, and the two of part 2; the first run of S4.4c made again with the image of round 2 of S4.4e (2026-12-14); the run on the second frame (2026-12-14); the first run of round 2's six for the places (2026-12-14), and the five after it (2026-12-14); the sixteen runs of S5.1, the thirty of S5.2 and the eight of S5.3 (2026-12-16); the three of S5.5 (2026-12-17); the fourteen of S5.4 (2026-12-19); and run 0 of S5.6, part 1, of 2026-12-21, which stopped at the load and has no result; and the runs of S5.6, part 1, made after it (2026-12-21); and run 0 of BRAM.1 (2026-12-22), on which its chain halted: whole, and failed by its judge; and the four runs of BRAM.1 as it is made again (2026-12-23); and the twenty of BRAM.2, the three of BRAM.3 and the two of BRAM.4 (2026-12-23); and the 24 under the design bram_b (2026-12-24): three of BRAM.6, twelve of BRAM.7, three of BRAM.8, three of BRAM.9, one of BRAM.9s and two of BRAM.10; and the three of BRAM.9e (2026-12-25); and the four of the write side (2026-12-26): the two of BRAM.12, run 0 of BRAM.13, on which its chain halted, and its run with the clock stopped, made alone — those two whole, and failed by their judge: a cell did not keep its write; and run 0 of BRAM.16 (2026-12-27), the search's first, on which its chain halted: whole, and failed by its judge: after its first write a bit that no entry names read other than it was sent; and the two runs of BRAM.18, the search made again, made as an experiment on 2026-12-27 and taken as they were stored (TAKEN); and run 0 of BRAM.17 (2026-12-28): three cells of three memories, each turned over by a write and turned back by another, each write with the place of its memory sent other than it reads; and its run 1, the clock of the memories stopped for each write, and its run 2 twice (2026-12-28): the one at which the chain halted, whose result could not be pulled and was read back from the card (RECOVERED), and the one made again; and the fifteen runs of BRAM.14 (2026-12-28), the sample: 960 writes on 480 cells of the 120 memories, each write with the place of its memory sent other than it reads; and, on the second die, F8B3, the two runs of B2.1 (2026-12-28): the frames of the carrier, and the first run of block RAM under `bram_a`, which gives the number of the die; and the 43 runs of B2.2 (2026-12-28), the read side on the second die: the rest of block RAM under `bram_a`, the search of S5.1 again and S5.3, S2.3, S2.4 part 2, the code run of S2.5 part 2, S3.4 part 2, BRAM.10 and BRAM.8; and the five runs of B2.3 (2026-12-28), the writes on the second die: run 0 of BRAM.17, run 5 of BRAM.14, run 0 of S5.5, run 8 of S5.4, and the control, run 0 of BRAM.13, which stopped as on 17A6 and is the one of the fifty that says FAIL
        self.assertEqual({k for k, v in a.items() if v["result"] is None}, NEVER_PULLED)
        self.assertEqual({k for k, v in a.items() if v["result"] is not None and not v["own_result"]}, RECOVERED)
        for k in RECOVERED | NEVER_PULLED:
            self.assertTrue(a[k]["stop"], f"{k}: a run without a result of its own says in its record why")
        self.assertEqual(sum(1 for v in a.values() if v["own_result"]), 565)

    def test_no_result_or_verdict_is_stored_that_the_audit_does_not_reach(self) -> None:
        a = audit()
        reached = {v["result"] for v in a.values() if v["result"] is not None}
        self.assertEqual(set(EVIDENCE.rglob("result.bin")), reached)
        self.assertEqual({p.parent for p in EVIDENCE.rglob("verdict.json")}, {p.parent for p in reached})

    def test_every_result_is_the_one_whose_checksum_the_board_gave(self) -> None:
        for k, v in audit().items():
            if v["result"] is not None:
                self.assertTrue(v["crc_is_the_boards"], k)

    def test_no_run_is_judged_otherwise_now_than_it_was(self) -> None:
        a = audit()
        for k, v in a.items():
            if v["result"] is None:
                continue
            if k in FAILED_BY_A_BOUND_SINCE_CHANGED:           # the one exception: failed then for the bound, and for nothing else
                self.assertEqual((v["verdict_stored"], v["judge_in_the_record"], v["verdict_now"], v["problems_now"]), ("FAIL", "FAIL", "PASS", []), k)
                self.assertEqual([("more than 16777216: the design began again" in x) for x in v["problems_stored"]], [True] * 3, k)
                continue
            self.assertEqual(v["verdict_now"], v["verdict_stored"], k)
            self.assertIn(v["verdict_now"], ("PASS", "FAIL"), k)
            if v["own_result"] and v["judge_in_the_record"] is not None:
                self.assertEqual(v["judge_in_the_record"], v["verdict_now"], f"{k}: what the run script recorded of the judge")
        self.assertEqual(collections.Counter(v["verdict_stored"] for v in a.values() if v["result"] is not None), {"PASS": 518, "FAIL": 52})
        self.assertEqual(collections.Counter(v["verdict_now"] for v in a.values() if v["result"] is not None), {"PASS": 519, "FAIL": 51}, "the one exception")

    def test_the_stored_verdict_is_the_judges_word_as_it_is_now_or_an_older_form_of_it(self) -> None:
        """An older form lacks fields and has nothing else: whatever a stored verdict says, the judge says now."""
        a = audit()
        older = collections.Counter()
        for k, v in a.items():
            if v["result"] is None:
                continue
            if k in FAILED_BY_A_BOUND_SINCE_CHANGED:           # the run the bound failed: the three fields the bound decides, and no other
                self.assertEqual((v["changed"], v["added"]), (FAILED_BY_A_BOUND_SINCE_CHANGED[k], []), k)
                continue
            if k in ONE_PROBLEM_MORE:                        # the one exception, and only in its list of problems
                self.assertEqual(v["changed"], ["problems"], k)
                self.assertEqual([p for p in v["problems_now"] if p not in v["problems_stored"]], [ONE_PROBLEM_MORE[k]], k)
                self.assertTrue(set(v["problems_stored"]) <= set(v["problems_now"]), f"{k}: nothing that was a problem then is none now")
            else:
                self.assertEqual(v["changed"], [], f"{k}: its stored verdict says something the judge does not say now")
            self.assertTrue(set(v["added"]) <= ADDED_SINCE, (k, sorted(set(v["added"]) - ADDED_SINCE)))
            if v["changed"] or v["added"]:
                top = k.split("/")[0]
                older[top] += 1
                self.assertIn(top, OLDER_FORM, f"{k}: its stored verdict is not what the judge writes now")
        self.assertEqual(dict(older), OLDER_FORM)
        self.assertEqual(sum(1 for v in a.values() if v["result"] is not None and not v["changed"] and not v["added"]), 570 - sum(OLDER_FORM.values()) - len(FAILED_BY_A_BOUND_SINCE_CHANGED))
        self.assertEqual({x for v in a.values() if v["result"] is not None for x in v["added"]}, ADDED_SINCE, "each of the additions listed is one that is met")

    def test_a_change_is_not_taken_for_an_addition(self) -> None:
        """Review of 7d7b11f: the audit let any difference in a verdict's `params` pass as "said later". The reviewer's
        case — a field an old stored verdict has, altered — and its kin, on a copy of such a verdict."""
        d = EVIDENCE / "dx_17A6_2026-11-15" / "dxw0_run03"
        stored = json.loads((d / "verdict.json").read_text())
        now = json.loads(json.dumps(stored)); now["params"]["polling_loop"] = "as before"      # what the judge writes now: one field more
        self.assertEqual(difference(now, stored), ([], ["params.polling_loop"]))
        edited = json.loads(json.dumps(stored)); edited["params"]["far_lo"] = "0xdeadbeef"
        self.assertEqual(difference(now, edited), (["params.far_lo"], ["params.polling_loop"]))
        edited = json.loads(json.dumps(stored)); edited["records"][3]["far"] = "0x00000000"; edited["records"][5]["frame_sha256"] = ["0" * 64]
        self.assertEqual(sorted(set(difference(now, edited)[0])), ["records[].far", "records[].frame_sha256"])
        edited = json.loads(json.dumps(stored)); edited["params"]["an_answer"] = 5              # something the judge never wrote
        self.assertEqual(difference(now, edited)[0], ["params.an_answer (not written now)"])
        edited = json.loads(json.dumps(stored)); del edited["records"][-1]                      # a record taken away
        self.assertEqual(difference(now, edited)[0], ["records"])
        edited = json.loads(json.dumps(stored)); edited["verdict"] = "FAIL"
        self.assertEqual(difference(now, edited)[0], ["verdict"])
        more = json.loads(json.dumps(now)); more["records"][0]["anything"] = 1                  # an addition that is not on the list
        self.assertFalse(set(difference(more, stored)[1]) <= ADDED_SINCE)

if __name__ == "__main__":
    unittest.main()
