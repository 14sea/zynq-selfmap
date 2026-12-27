#!/usr/bin/env python3
"""The second experiment of 2026-12-27 (README.md here), rehearsed on the host twin over the made-up device of the tests.

    rehearse_16s.py        runs the scenarios below and says of each whether it ended as written here; exit 0 if all did

No board, no serial port. The twin is the prober's core compiled for the host; the made-up device is
tests/bramp_made_up.py's. **The twin has no bit that is more than one frame's:** a bit of its gap either keeps, in its
own frame, what it is sent, or reads zero whatever it is sent. So what the board did on 2026-12-27 — the bit of the
frame after reading one after a write that sent it as zero — cannot be had from the twin; the rehearsal has it only
by changing the words of a result afterwards, to ask what the judge and the look then say. What is asked here is what
the image, the lists and the judge do; nothing here is the device's.

Then the run script's own path, on the tests' pretend board, with the experiment's set and judge in the place of the
search's, as run_16s.py gives them."""
from __future__ import annotations

import json
import os
import sys
import zlib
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
import bramw_made_up as W  # noqa: E402
import bramw_states as w  # noqa: E402
import look_16s  # noqa: E402
import s1a_run  # noqa: E402
import s4_judge  # noqa: E402
import scratch_dirs  # noqa: E402
import set_16s  # noqa: E402
import x16s  # noqa: E402

REC, D, DATA, FRAME = look_16s.REC, look_16s.D, look_16s.DATA, look_16s.FRAME
KEPT_SET = set_16s.KEPT / f"expected_{x16s.STAGE}.json"


def run_board(p: dict, exp: dict, model: str, fixed: bool, fault: str = ""):
    """A run through the run script, on the pretend board, over the made-up device: tests/bramp_made_up.py's run_board
    with the experiment's plan — its list of reads — in the place of the search's."""
    import test_s2_2_host as H8
    import test_s4_host as H
    kn = M.known(st.SEARCH)
    exp = s1a_run.with_cor1(x16s.STAGE, exp, kn)
    out = Path(scratch_dirs.mkdtemp(prefix="smoutx16s_"))
    for what, made in (("list", s1a_run.list_bytes), ("acc", s1a_run.acc_bytes), ("wblk", s1a_run.wblk_bytes)):
        (out / f"{what}.bin").write_bytes(made(exp))
    exp = dict(exp, **{f"{what}_file": str(out / f"{what}.bin") for what in ("list", "acc", "wblk")})
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbx16s_"))
    (tmp / "hmap.txt").write_text(W.map_text(M.shows()))
    (tmp / "hcheck.txt").write_text(W.check_text())
    pl = s1a_run.pl_file(exp).read_bytes()
    u = H.Board10(fault, far_rule="skip", cells=[], env={"SM_DESIGN": "bram_b", "SM_BRAM": f"{M.HALVES} {W.WORDS}", "SM_HMAP": str(tmp / "hmap.txt"),
                                                         "SM_HCHECK": str(tmp / "hcheck.txt"), "SM_HGATE": M.gate_file(model, fixed)},
                  **H8.device(M.census(), p["reads"]), pl_id=W.ID, frames=M.background())
    u.card[exp["pl_design"]["card_name"]] = pl
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), kn, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                          "x16s%05x.bin" % (zlib.crc32(model.encode()) & 0xFFFFF), x16s.STAGE)
    return rec, out


def main() -> int:
    frames = M.base(st.CONTENT[st.SEARCH])["frames"]
    p = x16s.plan(M.design(), M.census(), M.table(), frames)
    bit, far = p["the_bit"], p["write"][0]["address"]
    gap = [(b["word"], b["bit"]) for b in p["gap"]]
    bw, bb = bit["word"], bit["bit"]
    column = next(col for col in w.columns_with_cells(M.design(), M.census(), M.table()) if far in col)
    n_col = len(column)
    here = look_16s.L.where(bw, bb)
    bad: list[str] = []
    said: list[str] = []
    runs: dict[str, object] = {}

    def answer_of(v: dict) -> dict:
        e = v.get("experiment", {})
        return {k: e.get(k) for k in e.get("said_beforehand", {})}

    def scenario(name: str, model: str, fixed: bool, want_status: int, at_c: list, in_column: list, fault: str = "", verdict: str = "PASS", must_say: tuple = ()) -> None:
        r = M.Run(p, model, fixed, fault=fault)
        runs[name[:2]] = r
        f = look_16s.facts(list(r.words), p["wblk"], gap)
        why = []
        if r.status != want_status or r.violations:
            why.append(f"status {r.status:#x}, violations {r.violations[:2]}")
        if f["at_reading_c"] != at_c:
            why.append(f"at reading C {f['at_reading_c']}")
        for x in f["writes"]:                            # every stream: reading B with the bit sent other, and nothing else
            if x["sent_other_than_reading_b"] != [here] or not x["reading_b_is_reading_a"]:
                why.append(f"write {x['entry']} was sent other than reading B at {x['sent_other_than_reading_b']}")
        v = x16s.judge(list(r.words), M.known(st.SEARCH), r.planned)
        a = answer_of(v)
        if v["verdict"] != verdict or (verdict == "PASS" and v["problems"]) or any(not any(m in line for line in v["problems"]) for m in must_say):
            why.append(f"the judge says {v['verdict']}: {v['problems'][:2]}")
        if want_status == 1 and (a.get("frames_of_the_column_written_with_the_bit_as_one") != in_column or a.get("at_reading_c") != at_c
                                 or a.get("the_design_reads_the_content_in_every_state") is not True or v["experiment"]["as_said"] is not False):
            why.append(f"the judge's answer is {a}, as said {v['experiment']['as_said']}")
        said.append(("as written   " if not why else "NOT AS WRITTEN ") + f"{name}: status {r.status:#x}, {len(f['writes'])} write(s), the bit at reading C {f['at_reading_c']}; the judge {v['verdict']}"
                    + ("" if not why else " — " + "; ".join(why)))
        if why:
            bad.append(name)

    scenario("1. a bit of the gap keeps, in its own frame, what it is sent", "as found", False, 1, [[1, 0], [0, 0]], [0, 1, 0])
    scenario("2. the bit reads zero whatever it is sent: both writes send it as one", "as found", True, 1, [[0, 0], [0, 0]], [0, 0, 0])
    scenario("3. a bit of the frame after that no entry names changes with the first write", "as found", False, 0xb42, [[1, 0]], [], fault="wnext@1", verdict="FAIL",
             must_say=("the run did not complete: status 0xb42",))
    scenario("4. a bit of the frame written that no entry names changes with the second write", "as found", False, 0xb42, [[1, 0], [0, 0]], [], fault="wother@2", verdict="FAIL",
             must_say=("the run did not complete: status 0xb42",))
    scenario("5. the second transfer ends with an error bit (the interface stops the run)", "as found", False, 0x221, [[1, 0], None], [], fault="werr@2", verdict="FAIL",
             must_say=("the run did not complete: status 0x221",))

    # ---- what the board did on 2026-12-27, and what was said beforehand of the rest, put into the words of run 1 afterwards
    r1 = runs["1."]
    f1 = look_16s.facts(list(r1.words), p["wblk"], gap)
    w0, w1 = f1["writes"]
    at = lambda record, frame, word: r1.hb + REC * record + D + FRAME * (1 + frame) + word      # noqa: E731 — a word of a frame of a record of reads: the pad frame first
    made_up = list(r1.words)
    made_up[at(w0["record"] + 1, 1, bw)] |= 1 << bb                     # reading C of write 0: the bit of the frame after reads one
    for k in range(r1.words[3]):                                        # the state after write 0: the bit reads one in every frame of the column
        rec = r1.hb + REC * k
        if r1.words[rec + 1] == 0 and r1.words[rec + 15] < 0x100 and r1.words[rec + 12] == 1:
            for j in range(r1.words[rec + 14]):
                if r1.words[rec] + j in column:
                    made_up[at(k, j, bw)] |= 1 << bb
    for record in (w1["record"] - 2, w1["record"] - 1):                 # readings A and B of write 1: the frame after still has it as one
        made_up[at(record, 1, bw)] |= 1 << bb
    made_up[r1.hb + REC * w1["record"] + D + DATA + FRAME + bw] |= 1 << bb   # and so the stream of write 1 carries it as it was read
    v = x16s.judge(made_up, M.known(st.SEARCH), r1.planned)
    f = look_16s.facts(made_up, p["wblk"], gap)
    want = x16s.said_beforehand(n_col)
    ok = (v["verdict"] == "PASS" and not v["problems"] and answer_of(v) == want and v["experiment"]["as_said"] is True and f["at_reading_c"] == [[1, 1], [0, 0]]
          and f["other_than_before_any_write"]["1"]["places"] == [{"word": bw, "bit": bb, "frames": n_col, "which": look_16s.spans(column)}]
          and f["other_than_before_any_write"]["2"]["bits"] == 0 and v["experiment"]["the_bit_reads_as_stored_at_the_end"] is True)
    said.append(("as written   " if ok else "NOT AS WRITTEN ") + f"6. run 1's words changed to what was said beforehand: the judge {v['verdict']}, as said {v.get('experiment', {}).get('as_said')}, "
                f"the bit as one in {answer_of(v).get('frames_of_the_column_written_with_the_bit_as_one')} frames of the column" + ("" if ok else f" — {v['problems'][:3]} {answer_of(v)}"))
    if not ok:
        bad.append("6.")
    stuck = list(made_up)                                               # the same, and the bit does not go back: it reads one after write 1 and in the last state
    for frame in (0, 1):
        stuck[at(w1["record"] + 1, frame, bw)] |= 1 << bb
    for k in range(r1.words[3]):
        rec = r1.hb + REC * k
        if r1.words[rec + 1] == 0 and r1.words[rec + 15] < 0x100 and r1.words[rec + 12] == 2:
            for j in range(r1.words[rec + 14]):
                if r1.words[rec] + j in column:
                    stuck[at(k, j, bw)] |= 1 << bb
    v = x16s.judge(stuck, M.known(st.SEARCH), r1.planned)
    a = answer_of(v)
    ok = (v["verdict"] == "PASS" and a.get("at_reading_c") == [[1, 1], [1, 1]] and a.get("frames_of_the_column_written_with_the_bit_as_one") == [0, n_col, n_col]
          and v["experiment"]["as_said"] is False and v["experiment"]["the_bit_reads_as_stored_at_the_end"] is False)
    said.append(("as written   " if ok else "NOT AS WRITTEN ") + f"7. the same, the bit not going back: the judge {v['verdict']}, as said {v.get('experiment', {}).get('as_said')}, "
                f"at the end as stored: {v.get('experiment', {}).get('the_bit_reads_as_stored_at_the_end')}" + ("" if ok else f" — {v['problems'][:3]} {a}"))
    if not ok:
        bad.append("7.")

    # ---- the judge holds what a run of this experiment must be
    def judged(name: str, want: str, must_say: tuple, words, by=None) -> None:
        v = (by or x16s.judge)(list(r1.words) if words is None else words, M.known(st.SEARCH), r1.planned)
        ok = v["verdict"] == want and all(any(m in line for line in v["problems"]) for m in must_say)
        said.append(("as written   " if ok else "NOT AS WRITTEN ") + f"{name}: the judge says {v['verdict']}, {len(v['problems'])} problem(s)" + ("" if ok else f" — {v['problems'][:3]}"))
        if not ok:
            bad.append(name)

    judged("J1. run 1, held to the search's plan and not the experiment's", "FAIL", (), None,
           by=lambda words, known, planned: bramp_judge.judge_run(words, known, planned, st.SEARCH, 0))
    tampered = list(r1.words)
    tampered[r1.hb + REC * w0["record"] + D + DATA + gap[1][0]] ^= 1 << gap[1][1]      # the first stream with another bit of the gap sent other than it reads
    judged("J2. run 1 with another bit of the gap sent other in the first stream", "FAIL", ("A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE",), tampered)
    tampered = list(r1.words)
    first_read = next(k for k in range(r1.words[3]) if r1.words[r1.hb + REC * k + 1] == 0 and r1.words[r1.hb + REC * k + 15] < 0x100 and r1.words[r1.hb + REC * k + 12] == 0)
    tampered[at(first_read, 0, bw)] ^= 1 << bb                           # a frame of the state before any write with the bit as one
    judged("J3. run 1 with the bit as one in a frame before any write", "FAIL", ("state 0: before any write",), tampered)
    tampered = list(r1.words)
    tampered[at(w0["record"] + 1, 1, bw + 1)] ^= 1                       # reading C of write 0 with a bit of the frame after that no entry names read other
    judged("J4. run 1 with a bit no entry names read other at reading C", "FAIL", (), tampered)

    # ---- the run script's own path, on the pretend board
    kept_set = json.loads(KEPT_SET.read_text())
    exp = set_16s.the_set(kept_set, p, "BRAM.16s rehearsed (the made-up device)")
    stage_was = dict(s1a_run.STAGES[x16s.STAGE])
    s1a_run.STAGES[x16s.STAGE] = dict(stage_was, judge=x16s.Layout(len(p["log"])))
    try:
        for name, fixed, fault, want, at_c in (("B1. the run script on the pretend board, the bit keeping what it is sent", False, "", "PASS", [[1, 0], [0, 0]]),
                                               ("B2. the same, the bit reading zero whatever it is sent", True, "", "PASS", [[0, 0], [0, 0]]),
                                               ("B3. the same, a bit no entry names changing with the first write", False, "wnext@1", "FAIL", [[1, 0]])):
            rec, out = run_board(p, exp, "as found", fixed, fault)
            words = s4_judge.load(out / "result.bin")
            f = look_16s.facts(words, p["wblk"], gap)
            v = json.loads((out / "verdict.json").read_text()) if (out / "verdict.json").is_file() else {}
            ok = rec.get("verdict") == want and v.get("verdict") == want and f["at_reading_c"] == at_c and (want == "FAIL" or (v["experiment"]["writes_with_their_readings"] == x16s.N_WRITES and not v["problems"]))
            said.append(("as written   " if ok else "NOT AS WRITTEN ") + f"{name}: the run script says {rec.get('verdict')}, its judge {v.get('verdict')}, status {f['status']}, the bit at reading C {f['at_reading_c']}"
                        + ("" if ok else f" — {rec.get('problems', [])[:3]} {v.get('problems', [])[:3]}"))
            if not ok:
                bad.append(name)
    finally:
        s1a_run.STAGES[x16s.STAGE] = stage_was
    for line in said:
        print(line)
    print("ALL AS WRITTEN" if not bad else f"NOT AS WRITTEN: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
