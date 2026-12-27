#!/usr/bin/env python3
"""The search made again (README.md here), rehearsed on the host twin over the made-up device of the tests.

    rehearse_16r.py        runs the scenarios below and says of each whether it ended as written here; exit 0 if all did

No board, no serial port. The twin is the prober's core compiled for the host; the made-up device is
tests/bramp_made_up.py's: a gap of thirty-two bits of which the sixth reads one, and the twin's own models of which
bit lets a memory take a frame. **The twin has no bit that is more than one frame's, and none that does not go
back:** a bit of its gap either keeps, in its own frame, what it is sent, or reads the same whatever it is sent. What
the board showed of word 4 bit 16 on 2026-12-27, and a bit that does not go back, the rehearsal has only by changing
the words of a result afterwards, to ask what the judge and the look then say. What is asked here is what the image,
the lists and the judge do; nothing here is the device's.

Then the run script's own path, on the tests' pretend board, with the experiment's set and judge in the place of the
search's, as run_16r.py gives them."""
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
import look_16r  # noqa: E402
import s1a_run  # noqa: E402
import s4_judge  # noqa: E402
import scratch_dirs  # noqa: E402
import set_16r  # noqa: E402
import x16r  # noqa: E402

REC, D, DATA, FRAME = look_16r.REC, look_16r.D, look_16r.DATA, look_16r.FRAME
K = M.K_ONE                                               # the number of the made-up gap's bit that reads one
ALL = list(range(32))


def run_board(side: int, p: dict, exp: dict, model: str, fixed: bool, fault: str = ""):
    """A run through the run script, on the pretend board, over the made-up device: tests/bramp_made_up.py's run_board
    with the experiment's plan in the place of the search's."""
    import test_s2_2_host as H8
    import test_s4_host as H
    stage = x16r.stage_of(side)
    kn = M.known(st.SEARCH)
    exp = s1a_run.with_cor1(stage, exp, kn)
    out = Path(scratch_dirs.mkdtemp(prefix="smoutx16r_"))
    for what, made in (("list", s1a_run.list_bytes), ("acc", s1a_run.acc_bytes), ("wblk", s1a_run.wblk_bytes)):
        (out / f"{what}.bin").write_bytes(made(exp))
    exp = dict(exp, **{f"{what}_file": str(out / f"{what}.bin") for what in ("list", "acc", "wblk")})
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbx16r_"))
    (tmp / "hmap.txt").write_text(W.map_text(M.shows()))
    (tmp / "hcheck.txt").write_text(W.check_text())
    pl = s1a_run.pl_file(exp).read_bytes()
    u = H.Board10(fault, far_rule="skip", cells=[], env={"SM_DESIGN": "bram_b", "SM_BRAM": f"{M.HALVES} {W.WORDS}", "SM_HMAP": str(tmp / "hmap.txt"),
                                                         "SM_HCHECK": str(tmp / "hcheck.txt"), "SM_HGATE": M.gate_file(model, fixed)},
                  **H8.device(M.census(), p["reads"]), pl_id=W.ID, frames=M.background())
    u.card[exp["pl_design"]["card_name"]] = pl
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), kn, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                          "x16r%05x.bin" % (zlib.crc32(f"{model}{side}{fault}".encode()) & 0xFFFFF), stage)
    return rec, out


def main() -> int:
    frames = M.base(st.CONTENT[st.SEARCH])["frames"]
    plans = [x16r.plan(side, M.design(), M.census(), M.table(), frames) for side in (0, 1)]
    gap = [(b["word"], b["bit"]) for b in plans[0]["gap"]]
    known = M.known(st.SEARCH)
    bad: list[str] = []
    said: list[str] = []
    runs: dict[str, object] = {}

    def line(ok: bool, text: str, more: str = "") -> None:
        said.append(("as written   " if ok else "NOT AS WRITTEN ") + text + ("" if ok or not more else " — " + more))
        if not ok:
            bad.append(text.split(":")[0])

    def scenario(name: str, side: int, model: str, fixed: bool, kept_with: list[int], last: bool | None, turned: bool, keeps: list[int], fault: str = "",
                 status: int = 1, made: int = 65, must_say: tuple = ()) -> None:
        p = plans[side]
        r = M.Run(p, model, fixed, fault=fault)
        runs[name.split(".")[0]] = r
        f = look_16r.facts(list(r.words), p["wblk"], gap)
        v = x16r.judge(list(r.words), known, r.planned, side)
        e = v.get("experiment", {})
        why = []
        if r.status != status or r.violations:
            why.append(f"status {r.status:#x}, violations {r.violations[:2]}")
        if len(f["writes"]) != made:
            why.append(f"{len(f['writes'])} write(s) made")
        cell = p["cells"][0]
        for x in f["writes"]:                            # every stream: reading B with the write's bit sent other, the cell where the write turns it over, and nothing else
            t = p["search"][x["entry"]]
            want = {look_16r.L.where(t["word"], t["bit"])} | ({look_16r.L.where(cell["word"], cell["bit"])} if t["what"] != x16r.SENT_BACK else set())
            if set(x["sent_other_than_reading_b"]) != want or not x["reading_b_is_reading_a"] or x["turns_the_cell_over"] != (t["what"] != x16r.SENT_BACK) or x["bit_of_the_gap"] != t["number"]:
                why.append(f"write {x['entry']} was sent other than reading B at {x['sent_other_than_reading_b']}")
        if status == 1:
            want_kept = sorted([2 * p["order"].index(k) for k in kept_with] + ([64] if last else []))
            if f["kept"] != want_kept:
                why.append(f"by the raw words the writes kept are {f['kept']}")
            got = (e.get("kept_with"), e.get("the_last_write_kept"), e.get("the_cell_stands_turned_over_at_the_end"), e.get("bits_that_keep_what_they_are_sent"))
            if v["verdict"] != "PASS" or v["problems"] or got != (kept_with, last, turned, keeps):
                why.append(f"the judge says {v['verdict']} {v['problems'][:2]}, and {got}")
            if (e.get("bits_not_back") or e.get("bits_whose_write_is_not_counted") or e.get("every_bit_asked_and_counted") is not True or e.get("bits_that_show_in_the_frame_after")
                    or e.get("every_reading_of_the_design_agrees_with_the_frames") is not True or e.get("as_said") is not False or e.get("writes_with_their_readings") != 65):
                why.append(f"the judge's answer is {({k: e.get(k) for k in e.get('said_beforehand') or {}})}, as said {e.get('as_said')}")
            place = kept_with[0] if len(kept_with) == 1 else None
            if (e.get("as_a_side_of_the_search_s_product") or {}).get("place") != place:
                why.append(f"as a side of the product: {e.get('as_a_side_of_the_search_s_product')}")
        elif v["verdict"] != "FAIL" or any(not any(m in x for x in v["problems"]) for m in must_say):
            why.append(f"the judge says {v['verdict']}: {v['problems'][:2]}")
        text = look_16r.table(f) + look_16r.short(f) + look_16r.judged(v, f, x16r.SIDES[side])     # what look_16r.py prints of such a result
        if len(look_16r.table(f)) != made or any("DO NOT AGREE" in x for x in text) or not any("AS SAID BEFOREHAND" in x for x in text) or any(x == "AS SAID BEFOREHAND" for x in text):
            why.append("the look's lines are not as a result of this kind has them")
        line(not why, f"{name}: status {r.status:#x}, {len(f['writes'])} write(s); kept with {e.get('kept_with')}, the last {e.get('the_last_write_kept')}; the judge {v['verdict']}", "; ".join(why))

    but = lambda *ks: [k for k in ALL if k not in ks]      # noqa: E731
    scenario("1. low side, as the board showed (the one that reads one, sent as zero); a bit of the gap keeps what it is sent", 0, "as found", False, [K], True, False, but(K))
    scenario("2. high side, the same", 1, "as found", False, [K], True, False, but(K))
    scenario("3. low side, the same but every bit of the gap reads the same whatever it is sent", 0, "as found", True, [K], True, False, [])
    scenario("4. high side, its memory behind a bit of its own: the last write is not kept, the cell ends turned over", 1, "its own", False, [K + 3], False, True, but(K, K + 3))
    scenario("5. high side, its memory behind two bits: no bit alone lets it keep a write", 1, "two", False, [], False, False, but(K, K + 3))
    scenario("6. low side, no bit needed: every write is kept", 0, "none", False, ALL, True, True, but(K))
    scenario("7. low side, kept unless one bit is sent other", 0, "all but one", False, but(K + 3), True, False, but(K, K + 3))
    scenario("8. low side, a bit of the frame after that no entry names changes with the first write", 0, "as found", False, [], None, False, [], fault="wnext@1", status=0xb42, made=1,
             must_say=("the run did not complete: status 0xb42",))
    scenario("9. low side, a bit of the frame written that no entry names changes with the sixth write", 0, "as found", False, [], None, False, [], fault="wother@6", status=0xb42, made=6,
             must_say=("the run did not complete: status 0xb42",))
    scenario("10. low side, the ninth transfer ends with an error bit (the interface stops the run)", 0, "as found", False, [], None, False, [], fault="werr@9", status=0x221, made=9,
             must_say=("the run did not complete: status 0x221",))
    scenario("11. high side, a bit of the frame after that no entry names changes with the last write", 1, "as found", False, [], None, False, [], fault="wnext@65", status=0xb42, made=65,
             must_say=("the run did not complete: status 0xb42",))

    # ---- what the twin cannot do, put into the words of run 1 afterwards
    p, r1 = plans[0], runs["1"]
    f1 = look_16r.facts(list(r1.words), p["wblk"], gap)
    far = p["write"][0]["address"]
    by_entry = {x["entry"]: x for x in f1["writes"]}
    at = lambda record, frame, word: r1.hb + REC * record + D + FRAME * (1 + frame) + word       # noqa: E731 — a word of a frame of a record of reads: the pad frame first
    sent_at = lambda record, frame, word: r1.hb + REC * record + D + DATA + FRAME * frame + word  # noqa: E731 — a word of a frame of a write's stream
    answer_of = lambda v: {k: v.get("experiment", {}).get(k) for k in v.get("experiment", {}).get("said_beforehand") or {}}   # noqa: E731

    bw, bb = gap[0]                                       # the first bit of the gap as the board's showed: sent as one in the frame written, it reads one in the frame after
    w0, w1 = by_entry[0], by_entry[1]                     # as well; sent as zero, zero in both
    made_up = list(r1.words)
    made_up[at(w0["record"] + 1, 1, bw)] |= 1 << bb
    for record in (w1["record"] - 2, w1["record"] - 1):
        made_up[at(record, 1, bw)] |= 1 << bb
    made_up[sent_at(w1["record"], 1, bw)] |= 1 << bb      # the second stream carries it as it was read
    v = x16r.judge(made_up, known, r1.planned, 0)
    f = look_16r.facts(made_up, p["wblk"], gap)
    e = v.get("experiment", {})
    text = look_16r.short(f) + look_16r.judged(v, f, "low")
    ok = (v["verdict"] == "PASS" and not v["problems"] and e.get("as_said") is True and answer_of(v) == x16r.said_beforehand(p) and e.get("bits_that_show_in_the_frame_after") == [0]
          and "AS SAID BEFOREHAND" in text and not any("DO NOT AGREE" in x for x in text)
          and "bits whose same place of the frame after read otherwise after the write that asked them: [0]" in text
          and f["by_bit"][0]["writes"][0]["read_after"] == [1, 1] and f["by_bit"][0]["writes"][1]["read_after"] == [0, 0] and e.get("every_bit_asked_and_counted") is True
          and e["as_a_side_of_the_search_s_product"]["place"] == K)
    line(ok, f"12. run 1's words changed to what was said beforehand of the first bit: the judge {v['verdict']}, as said {e.get('as_said')}, shows in the frame after: "
             f"{e.get('bits_that_show_in_the_frame_after')}", f"{v['problems'][:3]} {answer_of(v)}")

    m = p["order"][10]                                    # a bit that does not go back: after its second write it reads one, and in every reading and stream after it
    mw, mb = gap[m]
    stuck = list(r1.words)
    e_back = 2 * 10 + 1
    stuck[at(by_entry[e_back]["record"] + 1, 0, mw)] |= 1 << mb
    for x in f1["writes"]:
        if x["entry"] > e_back:
            for record in (x["record"] - 2, x["record"] - 1, x["record"] + 1):
                stuck[at(record, 0, mw)] |= 1 << mb
            stuck[sent_at(x["record"], 0, mw)] |= 1 << mb
    for k in range(r1.words[3]):                          # and in the frames of the last state
        rec = r1.hb + REC * k
        if r1.words[rec + 1] == 0 and r1.words[rec + 15] < 0x100 and r1.words[rec + 12] == 2:
            for j in range(r1.words[rec + 14]):
                if r1.words[rec] + j == far:
                    stuck[at(k, j, mw)] |= 1 << mb
    v = x16r.judge(stuck, known, r1.planned, 0)
    e = v.get("experiment", {})
    last_state = (v.get("frames", {}).get("by_state") or [{}])[-1]
    f = look_16r.facts(stuck, p["wblk"], gap)
    text = look_16r.short(f) + look_16r.judged(v, f, "low")
    ok = (v["verdict"] == "PASS" and not v["problems"] and e.get("bits_not_back") == [m]
          and f"bits that do NOT read after their second write, in the two frames, as before the first write of the run: [{m}]" in text
          and f"bits whose first write found the gaps of the two frames other than before the first write of the run: {p['order'][11:]}" in text
          and not any("DO NOT AGREE" in x for x in text) and "AS SAID BEFOREHAND" not in text and e.get("bits_whose_write_is_not_counted") == p["order"][11:] and e.get("kept_with") == [K]
          and e.get("the_last_write_kept") is None and e.get("as_said") is False and e.get("every_bit_asked_and_counted") is False
          and e["as_a_side_of_the_search_s_product"]["place"] is None and last_state.get("bits_other_than_stored_beside_the_cell") == 1
          and [(x["word"], x["bit"], x["of_the_gap"], x["frames"]) for x in last_state.get("places", [])] == [(mw, mb, m, 1)])
    line(ok, f"13. run 1's words changed so that bit {m} of the gap does not go back: the judge {v['verdict']}, not back {e.get('bits_not_back')}, "
             f"{len(e.get('bits_whose_write_is_not_counted') or [])} bits after it not counted, the last write {e.get('the_last_write_kept')}, a place of the product: "
             f"{(e.get('as_a_side_of_the_search_s_product') or {}).get('place')}", f"{v['problems'][:3]} {answer_of(v)}")

    # ---- the judge holds what a run of this experiment must be
    def judged(name: str, must_say: tuple, words, by=None) -> None:
        v = (by or (lambda ws, kn, pl: x16r.judge(ws, kn, pl, 0)))(list(r1.words) if words is None else words, known, r1.planned)
        ok = v["verdict"] == "FAIL" and all(any(m_ in x for x in v["problems"]) for m_ in must_say)
        line(ok, f"{name}: the judge says {v['verdict']}, {len(v['problems'])} problem(s)", f"{v['problems'][:3]}")

    judged("J1. run 1, held to the search's plan and not the experiment's", (), None, by=lambda ws, kn, pl: bramp_judge.judge_run(ws, kn, pl, st.SEARCH, 0))
    judged("J2. run 1, held to the experiment's plan for the other side", ("is not the one the experiment has for this side",), None, by=lambda ws, kn, pl: x16r.judge(ws, kn, pl, 1))
    tampered = list(r1.words)
    tampered[sent_at(w0["record"], 0, gap[9][0])] ^= 1 << gap[9][1]      # the first stream with another bit of the gap sent other than it reads
    judged("J3. run 1 with another bit of the gap sent other in the first stream", ("A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE",), tampered)
    tampered = list(r1.words)
    first_read = next(k for k in range(r1.words[3]) if r1.words[r1.hb + REC * k + 1] == 0 and r1.words[r1.hb + REC * k + 15] < 0x100 and r1.words[r1.hb + REC * k + 12] == 0)
    tampered[at(first_read, 0, bw)] ^= 1 << bb                           # a frame of the state before any write with a bit of the gap as one
    judged("J4. run 1 with a bit of the gap as one in a frame before any write", ("state 0: before any write",), tampered)
    tampered = list(r1.words)
    tampered[at(w0["record"] + 1, 1, bw + 1)] ^= 1 << 31                 # reading C of write 0 with a bit of the frame after that no entry names read other
    judged("J5. run 1 with a bit no entry names read other at reading C", (), tampered)
    tampered = list(r1.words)
    x = by_entry[10]                                                     # a write whose readings and stream all have a bit otherwise than the write before left it
    for record in (x["record"] - 2, x["record"] - 1, x["record"] + 1):
        tampered[at(record, 0, 50)] ^= 1
    tampered[sent_at(x["record"], 0, 50)] ^= 1
    judged("J6. run 1 with a frame other at a write's reading A than the write before left it", ("reading A (record",), tampered)
    tampered = list(r1.words)
    for k in range(r1.words[3]):                                         # the cell as stored in the frames of the state in which the writes left it turned over
        rec = r1.hb + REC * k
        if r1.words[rec + 1] == 0 and r1.words[rec + 15] < 0x100 and r1.words[rec + 12] == 1:
            for j in range(r1.words[rec + 14]):
                if r1.words[rec] + j == far:
                    tampered[at(k, j, p["cells"][0]["word"])] ^= 1 << p["cells"][0]["bit"]
    judged("J7. run 1 with the cell as stored in the state in which the writes left it turned over", ("the writes before the state's frames left it turned over",), tampered)

    # ---- the run script's own path, on the pretend board
    for name, side, model, fault, want, kept in (("B1. the run script on the pretend board, the low side", 0, "as found", "", "PASS", [K]),
                                                 ("B2. the same, the high side, its memory behind a bit of its own", 1, "its own", "", "PASS", [K + 3]),
                                                 ("B3. the same, the low side, a bit no entry names changing with the third write", 0, "as found", "wnext@3", "FAIL", None)):
        stage = x16r.stage_of(side)
        kept_set = json.loads((set_16r.KEPT / f"expected_{stage}.json").read_text())
        exp = set_16r.the_set(kept_set, plans[side], f"BRAM.16r rehearsed, the {x16r.SIDES[side]} side (the made-up device)")
        stage_was = dict(s1a_run.STAGES[stage])
        s1a_run.STAGES[stage] = dict(stage_was, judge=x16r.Layout(side, len(plans[side]["log"])))
        try:
            rec, out = run_board(side, plans[side], exp, model, False, fault)
        finally:
            s1a_run.STAGES[stage] = stage_was
        words = s4_judge.load(out / "result.bin")
        f = look_16r.facts(words, plans[side]["wblk"], gap)
        v = json.loads((out / "verdict.json").read_text()) if (out / "verdict.json").is_file() else {}
        e = v.get("experiment", {})
        ok = rec.get("verdict") == want and v.get("verdict") == want and (
            (want == "FAIL" and f["status"] == "0xb42" and len(f["writes"]) == 3) or
            (want == "PASS" and e.get("writes_with_their_readings") == 65 and e.get("kept_with") == kept and not v["problems"] and e.get("side") == x16r.SIDES[side]))
        line(ok, f"{name}: the run script says {rec.get('verdict')}, its judge {v.get('verdict')}, status {f['status']}, {len(f['writes'])} write(s), kept with {e.get('kept_with')}",
             f"{rec.get('problems', [])[:3]} {v.get('problems', [])[:3]}")
    for text in said:
        print(text)
    print("ALL AS WRITTEN" if not bad else f"NOT AS WRITTEN: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
