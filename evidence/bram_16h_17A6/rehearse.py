#!/usr/bin/env python3
"""The experiment of 2026-12-27 (README.md here), rehearsed on the host twin over the made-up device of the tests.

    rehearse.py        runs the scenarios below and says of each whether it ended as written here; exit 0 if all did

No board, no serial port. The twin is the prober's core compiled for the host (prober/twin_hal.c is no part of the
image); the made-up device is tests/bramp_made_up.py's — two memories on the two sides of a gap of thirty-two bits,
one of which reads one — and what a write needs there is the twin's to say (SM_HGATE): as the board showed on
2026-12-26 for both sides, or one of the other things the board has not shown of the high side. Nothing here is the
device's: what is asked is what the image, the lists and the judge do in each case.

Then the run script's own path, on the tests' pretend board, with the experiment's set and judge in the place of the
search's, as run_16h.py gives them."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
os.environ["SELFMAP_NO_BOARD"] = "1"
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(HERE))
import bramp_judge  # noqa: E402
import bramp_made_up as M  # noqa: E402
import bramp_states as st  # noqa: E402
import look  # noqa: E402
import make_set  # noqa: E402
import s1a_run  # noqa: E402
import s4_judge  # noqa: E402
import x16h  # noqa: E402

REC, REC2_DATA, DATA, FRAME = look.REC2_WORDS, look.REC2_DATA, look.DATA, look.FRAME
KEPT_SET = make_set.KEPT / f"expected_{x16h.STAGE}.json"


def main() -> int:
    frames = M.base(st.CONTENT[st.SEARCH])["frames"]
    p = x16h.plan(x16h.SIDE, M.design(), M.census(), M.table(), frames)
    cell, one = p["cells"][0], p["the_bit_that_reads_one"]
    gap = [(b["word"], b["bit"]) for b in p["gap"]]
    cw, cb, ow, ob = cell["word"], cell["bit"], one["word"], one["bit"]
    bad: list[str] = []
    said: list[str] = []
    runs: dict[str, object] = {}

    def scenario(name: str, model: str, want_status: int, kept: list, fixed: bool = True, fault: str = "", verdict: str = "PASS", as_said: bool | None = False,
                 must_say: tuple = ()) -> None:
        """A run on the twin: its status, which writes were kept (from the raw words), every stream as the block lets it be, and the judge."""
        r = M.Run(p, model, fixed, fault=fault)
        runs[name[:2]] = r
        f = look.facts(list(r.words), p["wblk"], gap)
        why = []
        if r.status != want_status or r.violations:
            why.append(f"status {r.status:#x}, violations {r.violations[:2]}")
        if f["kept"] != kept:
            why.append(f"kept {f['kept']}")
        for w in f["writes"]:                            # every stream: reading B with the cell turned over, and in the last two the bit that reads one sent other
            want = [look.where(cw, cb)] + ([look.where(ow, ob)] if w["entry"] in x16h.SENT_OTHER else [])
            if sorted(w["sent_other_than_reading_b"]) != sorted(want) or not w["reading_b_is_reading_a"]:
                why.append(f"write {w['entry']} was sent other than reading B at {w['sent_other_than_reading_b']}")
        v = x16h.judge(list(r.words), M.known(st.SEARCH), r.planned)
        e = v.get("experiment", {})
        judged = (e.get("kept_with_the_gap_as_read") or []) + (e.get("kept_with_the_bit_sent_other") or [])
        if v["verdict"] != verdict or (verdict == "PASS" and v["problems"]) or any(not any(m in line for line in v["problems"]) for m in must_say):
            why.append(f"the judge says {v['verdict']}: {v['problems'][:2]}")
        if want_status == 1 and (judged != kept or e.get("as_said") is not as_said or not e.get("every_reading_of_the_design_agrees")):
            why.append(f"the judge has kept {judged}, as said {e.get('as_said')}, the design agreeing {e.get('every_reading_of_the_design_agrees')}")
        said.append(("as written   " if not why else "NOT AS WRITTEN ") + f"{name}: status {r.status:#x}, {len(f['writes'])} write(s), kept {f['kept']}; the judge {v['verdict']}"
                    + (f", as said beforehand: {e.get('as_said')}" if want_status == 1 else "") + ("" if not why else " — " + "; ".join(why)))
        if why:
            bad.append(name)

    # ---- what the twin's device may need for a write, and what the run then says
    scenario("1. the bit that reads one lets the cells of both sides be written (what was said beforehand)", "as found", 1, [False, False, True, True], as_said=True)
    scenario("2. the same, a bit of the gap keeping what it is sent", "as found", 1, [False, False, True, True], fixed=False, as_said=True)
    scenario("3. the high side has a bit of its own, which is never sent other here", "its own", 1, [False, False, False, False])
    scenario("4. the high side lies behind two bits", "two", 1, [False, False, False, False])
    scenario("5. no bit is needed: every write is kept", "none", 1, [True, True, True, True])
    scenario("6. a bit that reads zero must be sent as zero, and is", "all but one", 1, [True, True, True, True])
    # ---- the ways the run ends before its end: what the board did on 2026-12-27 in the search, and its like
    scenario("7. a bit of the frame after changes with the first write (as on 2026-12-27)", "as found", 0xb42, [False], fault="wnext@1", verdict="FAIL",
             must_say=("the run did not complete: status 0xb42",))
    scenario("8. a bit of the frame written changes with the third write", "as found", 0xb42, [False, False, True], fault="wother@3", verdict="FAIL",
             must_say=("the run did not complete: status 0xb42",))
    scenario("9. the third transfer ends with an error bit (the interface stops the run: S_STOP_INTERFACE | C_DEVERR)", "as found", 0x221, [False, False, None], fault="werr@3",
             verdict="FAIL", must_say=("the run did not complete: status 0x221",))

    # ---- the judge is the search's, and holds what it held
    def judged(name: str, want: str, must_say: tuple, words, by=None) -> None:
        r = runs["1."]
        v = (by or x16h.judge)(list(r.words) if words is None else words, M.known(st.SEARCH), r.planned)
        ok = v["verdict"] == want and all(any(m in line for line in v["problems"]) for m in must_say)
        said.append(("as written   " if ok else "NOT AS WRITTEN ") + f"{name}: the judge says {v['verdict']}, {len(v['problems'])} problem(s)" + ("" if ok else f" — {v['problems'][:3]}"))
        if not ok:
            bad.append(name)

    r1 = runs["1."]
    f1 = look.facts(list(r1.words), p["wblk"], gap)
    judged("J1. run 1, held to the search's own plan and not the experiment's", "FAIL", ("the write block is not the one the step has",), None,
           by=lambda words, known, planned: bramp_judge.judge_run(words, known, planned, st.SEARCH, x16h.SIDE))
    w0 = f1["writes"][0]
    at = r1.hb + REC * w0["record"] + REC2_DATA + DATA
    tampered = list(r1.words)
    tampered[at + gap[0][0]] ^= 1 << gap[0][1]           # the first stream with one more bit of the gap sent other than it reads: what the search's first write sent
    judged("J2. run 1 with another bit of the gap sent other in the first stream", "FAIL", ("A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE",), tampered)
    w2 = f1["writes"][2]
    tampered = list(r1.words)
    tampered[r1.hb + REC * (w2["record"] + 1) + REC2_DATA + FRAME + cw] ^= 1 << cb     # reading C of the third write with the cell as it read before: the design read it turned
    judged("J3. run 1 with the cell as before in reading C of the third write", "FAIL", ("PL access",), tampered)
    tampered = list(r1.words)
    tampered[r1.hb + REC * (w2["record"] + 1) + REC2_DATA + 2 * FRAME + gap[0][0]] ^= 1 << gap[0][1]   # a bit of the gap of the frame after reads other at reading C
    judged("J4. run 1 with a bit of the frame after read other at reading C of the third write", "FAIL", (), tampered)

    # ---- the run script's own path, on the pretend board: the experiment's set and judge in the place of the search's, as run_16h.py gives them
    kept_set = json.loads(KEPT_SET.read_text())
    exp = make_set.the_set(kept_set, p, "BRAM.16h rehearsed (the made-up device)")
    stage_was = dict(s1a_run.STAGES[x16h.STAGE])
    s1a_run.STAGES[x16h.STAGE] = dict(stage_was, judge=x16h.Layout(len(p["log"])))
    try:
        for name, model, fault, want, kept in (("B1. the run script on the pretend board, the device as said beforehand", "as found", "", "PASS", [False, False, True, True]),
                                               ("B2. the same, no bit needed", "none", "", "PASS", [True, True, True, True]),
                                               ("B3. the same, a bit of the frame after changing with the first write", "as found", "wnext@1", "FAIL", [False])):
            kn = M.known(st.SEARCH)
            rec, _, out = M.run_board(st.SEARCH, x16h.SIDE, model=model, fault=fault, exp=s1a_run.with_cor1(x16h.STAGE, exp, kn))
            words = s4_judge.load(out / "result.bin")
            f = look.facts(words, p["wblk"], gap)
            v = json.loads((out / "verdict.json").read_text()) if (out / "verdict.json").is_file() else {}
            e = v.get("experiment", {})
            ok = rec.get("verdict") == want and v.get("verdict") == want and f["kept"] == kept and (want == "FAIL" or (e.get("writes_with_their_readings") == x16h.N_WRITES and not v["problems"]))
            said.append(("as written   " if ok else "NOT AS WRITTEN ") + f"{name}: the run script says {rec.get('verdict')}, its judge {v.get('verdict')}, status {f['status']}, kept {f['kept']}"
                        + ("" if ok else f" — {rec.get('problems', [])[:3]} {v.get('problems', [])[:3]}"))
            if not ok:
                bad.append(name)
    finally:
        s1a_run.STAGES[x16h.STAGE] = stage_was
    for line in said:
        print(line)
    for line in look.said(f1)[:5]:
        print("             " + line[:300])
    print("ALL AS WRITTEN" if not bad else f"NOT AS WRITTEN: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
