#!/usr/bin/env python3
"""The experiment of 2026-12-26 (README.md here), rehearsed on the host twin over the made-up device of the tests.

    rehearse.py        runs the scenarios below and says of each whether it ended as written here; exit 0 if all did

No board, no serial port. The twin is the prober's core compiled for the host (prober/twin_hal.c is no part of the
image); the made-up device is tests/bramw_made_up.py's: sixteen memories of eight words, and in every frame of block
type 1 the ten places that read one. `SM_HMASK` gives the twin the experiment's guess: a memory's cells of a frame are
written only where the place of its ten words is sent as zero, and the place reads one whatever was sent.

What is asked is what the image does, not what the device is."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
os.environ["SELFMAP_NO_BOARD"] = "1"
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramw_made_up as M  # noqa: E402
import s4_block2  # noqa: E402
import x_mask  # noqa: E402

TWIN_X = ROOT / "build" / "prober_x" / "twin"            # built with -DSM_X_MASK
TWIN = ROOT / "build" / "prober" / "twin"                # the twin of the image as it is
STEP, RUN = 13, 0
TEN = M.TEN_WORDS
assert tuple(TEN) == x_mask.TEN, "the made-up device's ten places are not the experiment's"
FRAME, DATA, REC = 101, 23, M.REC                        # a frame's words; where the two frames begin in a stream; a record's words
R_KIND, R_CODE, REC2_DATA, KIND_WRITE = 1, 2, 76, 4      # prober/sm.h: a record's kind and code; where its data begin; the record of a write


ten_of = x_mask.ten_of


def block_x(p: dict, names=lambda far, cell: (s4_block2.bit_of(ten_of(cell["word"]), 17),), extra_named=()) -> list[int]:
    """The plan's block in its second form, each write naming the place of its cell's ten words."""
    cells, fars = p["cells"], [w["address"] for w in p["write"]]
    of = {c["address"]: c for c in cells}
    named = sorted({(far, ten_of(of[far]["word"]), 1 << 17) for far in fars} | set(extra_named))
    entries = [(far, flip, names(far, of[far])) for far, flip in p["write_list"]]
    return s4_block2.write_block(fars, [tuple(x) for x in p["places"]], named, entries)


def run(twin: Path, p: dict, wblk: list[int], fault: str = "", masked: bool = True):
    M.TWIN = twin
    subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
    return M.Run(p, fault=fault, wblk=wblk, env={"SM_HMASK": "1"} if masked else {})


def writes_of(r) -> list[dict]:
    """Every write of a result: readings A, B and C, the stream as it stood, the record's code."""
    out, w = [], r.words
    n, hb, data = w[3], w[7], REC2_DATA
    if REC != 480 or w[6] != REC:
        raise AssertionError("a record is not of the 480 words this script reads")
    recs = [w[hb + REC * i: hb + REC * (i + 1)] for i in range(n)]
    for i, rec in enumerate(recs):
        if rec[R_KIND] == KIND_WRITE:                    # readings A and B are the two records before it, reading C the one after
            out.append({"i": i, "far": rec[0], "code": rec[R_CODE], "stream": rec[data: data + 231],
                        "a": recs[i - 2][data + FRAME: data + 3 * FRAME], "b": recs[i - 1][data + FRAME: data + 3 * FRAME],
                        "c": recs[i + 1][data + FRAME: data + 3 * FRAME] if i + 1 < n else None, "c_code": recs[i + 1][R_CODE] if i + 1 < n else None})
    return out


def bits(a, b) -> list[tuple[int, int]]:
    return [(i, k) for i, (x, y) in enumerate(zip(a, b)) for k in range(32) if (x ^ y) >> k & 1]


def main() -> int:
    p = M.plan(STEP, RUN)
    cells = {c["address"]: c for c in p["cells"]}
    bad: list[str] = []
    said: list[str] = []

    kept: dict[str, object] = {}

    def scenario(name: str, twin: Path, wblk, want_status: int, fault: str = "", masked: bool = True, check=None) -> None:
        r = run(twin, p, wblk, fault, masked)
        kept[name[:2]] = r
        ws = writes_of(r)
        line = f"{name}: status {r.status:#x}, {len(ws)} write(s), violations {len(r.violations)}"
        ok = r.status == want_status and not r.violations
        if check is not None:
            why = check(r, ws)
            if why:
                ok = False
                line += f" — {why}"
        said.append(("as written   " if ok else "NOT AS WRITTEN ") + line)
        if not ok:
            bad.append(name)

    def sent_as(expect_zero: bool):
        """Every stream: reading B with the one flip and — where `expect_zero` — the place of the cell's ten words as zero; nothing else."""
        def check(r, ws):
            for w in ws:
                c = cells[w["far"]]
                sent, b = w["stream"][DATA: DATA + 2 * FRAME], w["b"]
                differ, place = set(bits(sent, b)), (ten_of(c["word"]), 17)
                if expect_zero and sent[place[0]] >> 17 & 1:
                    return f"write record {w['i']}: the place was not sent as zero"
                if expect_zero:                          # the place differs from reading B where B has it as one, and not where a device kept it as zero
                    differ -= {place}
                if differ != {(c["word"], c["bit"])}:
                    return f"write record {w['i']}: the stream differs from reading B at {sorted(differ)}, beside the place; the one flip is at {(c['word'], c['bit'])}"
                if w["stream"][20] != w["far"] or w["stream"][8] != 0xAA995566 or len(w["stream"]) != 231:
                    return f"write record {w['i']}: the stream's address or its form is not the plan's"
            return ""
        return check

    def all_of(*checks):
        return lambda r, ws: next((why for why in (c(r, ws) for c in checks) if why), "")

    def n_writes(n: int):
        return lambda r, ws: "" if len(ws) == n else f"{len(ws)} writes, not {n}"

    def c_kept(r, ws):
        """Reading C of every write: the cell as sent, and the place reading one again."""
        for w in ws:
            c = cells[w["far"]]
            if w["c"] is None:
                return f"write record {w['i']} has no reading C"
            d = set(bits(w["c"], w["stream"][DATA: DATA + 2 * FRAME]))
            if d != {(ten_of(c["word"]), 17)}:
                return f"write record {w['i']}: reading C differs from what was sent at {sorted(d)}; only the place is to (it reads one)"
        return ""

    def c_not_kept(r, ws):
        """The first write's reading C is reading B: the cell did not keep its write."""
        w = ws[0]
        return "" if w["c"] is not None and w["c"] == w["b"] and w["c_code"] == 0x42 else f"reading C of the first write is not reading B with the code 0x42 (code {w['c_code']})"

    x = block_x(p)
    if x != x_mask.block(p):
        print("NOT AS WRITTEN: the block made here is not the one host/x_mask.py makes"); return 1
    # 1. the device as the guess has it, the experiment's image, the experiment's block: every write is kept
    scenario("1. the guess holds: the experiment's image and block", TWIN_X, x, 1, check=all_of(n_writes(len(p["write_list"])), sent_as(True), c_kept))
    # 2. the device as the guess has it, the image as it is, the plan's own block: what the board did on 2026-12-26
    scenario("2. the guess holds: the image as it is, the plan's block (what the board did)", TWIN, p["wblk"], 0xb42, check=all_of(n_writes(1), sent_as(False), c_not_kept))
    # 3. the same device, the experiment's image, the plan's own block: the experiment's image sends nothing as zero unasked
    scenario("3. the guess holds: the experiment's image, the plan's block", TWIN_X, p["wblk"], 0xb42, check=all_of(n_writes(1), sent_as(False), c_not_kept))
    # 4. the same device, the image as it is, the experiment's block: a name alone sends nothing as zero
    scenario("4. the guess holds: the image as it is, the experiment's block", TWIN, x, 0xb42, check=all_of(n_writes(1), sent_as(False), c_not_kept))
    # 5. a device that takes nothing (the guess is wrong), the experiment's image and block: the run ends at reading C of the first write
    scenario("5. nothing is written whatever is sent: the experiment's image and block", TWIN_X, x, 0xb42, fault="wignored@1", masked=False,
             check=all_of(n_writes(1), sent_as(True)))
    # 6. a device that takes every write and keeps the place as sent (no guess): the experiment's image and block go through
    scenario("6. every write is taken, the place kept as sent: the experiment's image and block", TWIN_X, x, 1, masked=False,
             check=all_of(n_writes(len(p["write_list"])), sent_as(True)))
    # 7. the experiment's image: a name that is none of the ten places is a name and nothing more
    far0 = p["write"][0]["address"]
    other = (far0, ten_of(cells[far0]["word"]) - 1, 1 << 17)          # bit 17 of the word before the place: no place
    y = block_x(p, names=lambda far, c: (s4_block2.bit_of(ten_of(c["word"]) - 1, 17),) if far == far0 else (s4_block2.bit_of(ten_of(c["word"]), 17),),
                extra_named=[other])
    scenario("7. the guess holds: the experiment's image, the first write naming a bit that is none of the ten", TWIN_X, y, 0xb42,
             check=all_of(n_writes(1), sent_as(False), c_not_kept))
    # ---- the judge, of what the twin gave
    def judged(name: str, r, want: str, x: bool, must_say: tuple = (), words=None, none_but: bool = False) -> None:
        v = M.judged(STEP, RUN, r, words=words, kn=M.known(STEP, **({"x_mask": True} if x else {})))
        problems = v["problems"]
        ok = v["verdict"] == want and all(any(m in line for line in problems) for m in must_say) and (not none_but or not problems)
        zero = sum(len(w.get("sent_as_zero", [])) for w in v.get("writes", []))
        named_ones = sum(1 for w in v.get("writes", []) for d in w.get("c_differs", []) if d.get("named"))
        said.append(("as written   " if ok else "NOT AS WRITTEN ") + f"{name}: the judge says {v['verdict']}, {len(problems)} problem(s), {len(v.get('writes', []))} write(s), "
                    f"{zero} place(s) sent as zero, {named_ones} named bit(s) of a reading C not as sent" + ("" if ok else f" — {problems[:3]}"))
        if not ok:
            bad.append(name)

    r1, r5, r6 = kept["1."], kept["5."], kept["6."]
    judged("J1. run 1, held to the experiment", r1, "PASS", True, none_but=True)
    judged("J2. run 1, held to the step as it is (no experiment)", r1, "FAIL", False, must_say=("the write block is not the one the step has", "A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE"))
    judged("J3. run 5 (nothing written), held to the experiment", r5, "FAIL", True)
    judged("J4. run 6 (the place kept as sent), held to the experiment", r6, "FAIL", True)
    w1 = writes_of(r1)[0]
    tampered = list(r1.words)
    at = r1.hb + REC * w1["i"] + REC2_DATA + DATA + ten_of(cells[w1["far"]]["word"]) + 10      # the next of the ten places of the frame sent, which no entry names
    if not tampered[at] >> 17 & 1:
        print("NOT AS WRITTEN: the next of the ten places was not sent as one"); return 1
    tampered[at] &= ~(1 << 17)
    judged("J5. run 1 with one more of the ten places as zero in the first stream", r1, "FAIL", True, must_say=("A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE",), words=tampered)
    # ---- look.py's first part, of the three ways a run can end
    import look
    for name, r, wblk, want in (("L1. look.py of run 1", r1, x, (6, 6, 0, 1)), ("L2. look.py of run 5 (nothing written)", r5, x, (1, 0, 1, 1)),
                                ("L3. look.py of run 6 (the place kept as sent)", r6, x, (6, 6, 0, 0)), ("L4. look.py of run 2 (what the board did)", kept["2."], None, (1, 0, 1, None))):
        if wblk is None:                                 # a block of the first form: look.py reads none, and says so
            try:
                look.facts(list(r.words), p["wblk"])
                ok, line = False, "a block of the first form was read"
            except ValueError as e:
                ok, line = True, f"refused: {e}"
        else:
            f = look.facts(list(r.words), wblk)
            places = {n["reading_c"] for w in f["writes"] for n in w["named"] if "reading_c" in n}
            ok = (len(f["writes"]), f["kept"], f["not_kept"]) == want[:3] and places == {want[3]}
            line = f"{len(f['writes'])} write(s), {f['kept']} kept, {f['not_kept']} not kept, the places read {sorted(places)} at reading C"
            if name.startswith("L1"):
                for ln in look.said(f)[:2]:
                    said.append("             " + ln)
        said.append(("as written   " if ok else "NOT AS WRITTEN ") + f"{name}: {line}")
        if not ok:
            bad.append(name)
    for line in said:
        print(line)
    print("ALL AS WRITTEN" if not bad else f"NOT AS WRITTEN: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
