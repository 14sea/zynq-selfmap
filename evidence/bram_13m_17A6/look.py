#!/usr/bin/env python3
"""What the stored result of the experiment's run says — README.md here.

    look.py [RUN_DIR]      the run directory; run00 beside this file if none is named

Two things, kept apart:

 1. From the raw words of the result and the write block alone, of every write the run made: where the stream that
    was sent is other than reading B, where reading C is other than what was sent, and whether the cell reads at
    reading C as it was sent (KEPT) or as it read before (NOT KEPT). Nothing of a judge is in this part.
 2. The verdict of the write side's judge on the same words, held to the experiment (host/x_mask.py): its problems,
    and of every cell what the frames and the design's two ports had of it in each state.

It writes look.json into the run directory and opens no serial port."""
from __future__ import annotations

import json
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
os.environ.setdefault("SELFMAP_NO_BOARD", "1")
sys.path.insert(0, str(ROOT / "host"))
import s4_block2  # noqa: E402

STAGE = "bram_13_0"                                      # the set the experiment's set is made from: its layout and its judge
SET = HERE / "expected_bram_13m.json"
FRAME, DATA = 101, 23                                    # a frame's words; where the two frames begin in a stream of 231 words
H_STATUS, H_N_RECORDS, H_TOTAL_WORDS, H_REC_WORDS, H_HDR_WORDS = 2, 3, 5, 6, 7      # prober/sm.h: the header of a result
R_FAR, R_KIND, R_CODE, R_OP = 0, 1, 2, 15                # a record's address, kind, code, and what it is of
REC2_WORDS, REC2_DATA, KIND_WRITE = 480, 76, 4           # a record of stage 10; where its data begin; the record of a write
OP_A, OP_B, OP_C = 0x400, 0x401, 0x402                   # in R_OP: readings A, B and C of a write


def bits(a: list[int], b: list[int]) -> list[tuple[int, int]]:
    """The bits — (word, bit) — at which two runs of words differ."""
    return [(i, k) for i, (x, y) in enumerate(zip(a, b)) for k in range(32) if (x ^ y) >> k & 1]


def where(word: int, bit: int) -> str:
    return f"word {word % FRAME} bit {bit}" + ("" if word < FRAME else " of the frame after it")


def facts(words: list[int], block: list[int]) -> dict:
    """Part 1: every write of a result, from its raw words and the block it was given."""
    got, why = s4_block2.read(block)
    if why:
        raise ValueError(f"the block is not one of the second form: {why}")
    n, hdr = words[H_N_RECORDS], words[H_HDR_WORDS]
    if words[H_REC_WORDS] != REC2_WORDS or words[H_TOTAL_WORDS] != hdr + n * REC2_WORDS or len(words) != words[H_TOTAL_WORDS]:
        raise ValueError("the result is not a whole number of records of 480 words after its header")
    recs = [words[hdr + REC2_WORDS * i: hdr + REC2_WORDS * (i + 1)] for i in range(n)]
    two = lambda r: r[REC2_DATA + FRAME: REC2_DATA + 3 * FRAME]          # noqa: E731 — the two frames of a reading: after the pad frame
    out: dict = {"status": f"{words[H_STATUS]:#x}", "records": n, "entries_in_the_block": len(got["entries"]), "writes": []}
    for i, r in enumerate(recs):
        if r[R_KIND] != KIND_WRITE:
            continue
        e = r[R_OP]
        if e >= len(got["entries"]) or got["entries"][e][0] != r[R_FAR]:
            raise ValueError(f"record {i} is of a write that is no entry of the block")
        far, flip = got["entries"][e]
        if i < 2 or (recs[i - 2][R_OP], recs[i - 1][R_OP]) != (OP_A, OP_B) or recs[i - 2][R_FAR] != far or recs[i - 1][R_FAR] != far:
            raise ValueError(f"record {i}, a write, does not follow its readings A and B")
        a, b = two(recs[i - 2]), two(recs[i - 1])
        c = two(recs[i + 1]) if i + 1 < n and recs[i + 1][R_OP] == OP_C and recs[i + 1][R_FAR] == far and recs[i + 1][R_KIND] == 0 else None
        sent = r[REC2_DATA + DATA: REC2_DATA + DATA + 2 * FRAME]
        w: dict = {"record": i, "entry": e, "address": f"{far:#010x}", "code": f"{r[R_CODE]:#x}", "reading_b_is_reading_a": a == b,
                   "stream_built": any(r[REC2_DATA: REC2_DATA + 231]),
                   "sent_other_than_reading_b": [{"word": x, "bit": k, "reading_b": b[x] >> k & 1, "sent": sent[x] >> k & 1} for x, k in bits(sent, b)]}
        if flip != 0xFFFFFFFF:
            x, k = flip >> 8, flip & 0xFF
            w["cell"] = {"word": x, "bit": k, "reading_b": b[x] >> k & 1, "sent": sent[x] >> k & 1}
        w["named"] = [{"word": name >> 8, "bit": name & 0xFF, "reading_b": b[name >> 8] >> (name & 0xFF) & 1, "sent": sent[name >> 8] >> (name & 0xFF) & 1}
                      for name in got["names"][e]]
        if c is None:
            w["reading_c"] = None
        else:
            w["reading_c"] = {"code": f"{recs[i + 1][R_CODE]:#x}", "is_reading_b": c == b, "is_what_was_sent": c == sent,
                              "other_than_sent": [{"word": x, "bit": k, "sent": sent[x] >> k & 1, "reading_c": c[x] >> k & 1} for x, k in bits(c, sent)],
                              "other_than_reading_b": [{"word": x, "bit": k, "reading_b": b[x] >> k & 1, "reading_c": c[x] >> k & 1} for x, k in bits(c, b)]}
            if "cell" in w:
                w["cell"]["reading_c"] = c[w["cell"]["word"]] >> w["cell"]["bit"] & 1
                w["kept"] = w["cell"]["sent"] != w["cell"]["reading_b"] and w["cell"]["reading_c"] == w["cell"]["sent"]
            for name in w["named"]:
                name["reading_c"] = c[name["word"]] >> name["bit"] & 1
        out["writes"].append(w)
    made = [w for w in out["writes"] if w["reading_c"] is not None and "kept" in w]
    out["writes_with_a_reading_c"] = len(made)
    out["kept"] = sum(1 for w in made if w["kept"])
    out["not_kept"] = sum(1 for w in made if not w["kept"])
    return out


def said(f: dict) -> list[str]:
    """Part 1 in sentences."""
    lines = [f"the result: status {f['status']}, {f['records']} records; the block has {f['entries_in_the_block']} writes, the result has the records of {len(f['writes'])}"]
    for w in f["writes"]:
        sent = "; ".join(f"{where(d['word'], d['bit'])} {d['reading_b']} -> {d['sent']}" for d in w["sent_other_than_reading_b"]) or "nothing"
        line = f"write {w['entry']} at {w['address']} (record {w['record']}, code {w['code']}): sent other than reading B: {sent}"
        c = w["reading_c"]
        if c is None:
            line += ". NO READING C"
        else:
            cell = w.get("cell")
            if cell is not None:
                line += (f". Reading C (code {c['code']}): the cell reads {cell['reading_c']} — " + ("KEPT" if w["kept"] else "NOT KEPT (as before the write)" if cell["reading_c"] == cell["reading_b"] else "?"))
            for name in w["named"]:
                line += f"; the place {where(name['word'], name['bit'])} reads {name['reading_c']}"
            line += f"; reading C is other than what was sent in {len(c['other_than_sent'])} bit(s), other than reading B in {len(c['other_than_reading_b'])}"
            extra = [d for d in c["other_than_reading_b"] if (d["word"], d["bit"]) not in {(cell["word"], cell["bit"])} | {(m["word"], m["bit"]) for m in w["named"]}] if cell else c["other_than_reading_b"]
            if extra:
                line += " — AND IN BITS THAT ARE NEITHER THE CELL NOR A PLACE NAMED: " + ", ".join(where(d["word"], d["bit"]) for d in extra[:8]) + (" .." if len(extra) > 8 else "")
        lines.append(line)
    lines.append(f"of {f['writes_with_a_reading_c']} write(s) with a reading C: {f['kept']} KEPT, {f['not_kept']} NOT KEPT")
    return lines


def judged(words: list[int], exp: dict) -> dict:
    """Part 2: the judge's verdict of the words, held to the experiment."""
    import s1a_run
    known = dict(s1a_run.known_for(STAGE), x_mask=True)
    exp = s1a_run.with_cor1(STAGE, exp, known)
    return s1a_run.STAGES[STAGE]["judge"].judge(words, known, s1a_run.planned_words(exp))


def main(argv: list[str]) -> int:
    out = Path(argv[1]) if len(argv) > 1 else HERE / "run00"
    raw = (out / "result.bin").read_bytes()
    if len(raw) % 4:
        print("the result is not a whole number of words"); return 2
    words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
    exp = json.loads(SET.read_text())
    f = facts(words, [int(w, 16) for w in exp["wblk"]])
    for line in said(f):
        print(line)
    v = judged(words, exp)
    print(f"\nthe judge, held to the experiment: {v['verdict']}, {len(v['problems'])} problem(s)")
    for p in v["problems"][:12]:
        print(f"  {p[:400]}")
    if len(v["problems"]) > 12:
        print(f"  .. and {len(v['problems']) - 12} more (look.json has them)")
    for c in v.get("table", []):
        print(f"  {c['name']} address {c['index']} bit {c['bit_of_word']} at {c['address']} (holds {c['holds']}): in the frames "
              + ", ".join(f"write {b['write']}: {b['before']} -> {b['after']}" for b in c.get("bit", []))
              + "; the design read " + "; ".join(f"port {port}: " + " ".join(str(r.get("value")) for r in rs) for port, rs in c.get("the_design_read", {}).items())
              + f"; follows: {c.get('follows')}")
    stored = out / "verdict.json"
    same = json.loads(stored.read_text()) == v if stored.is_file() else None
    print("the verdict stored by the run script " + ("is this one" if same else "IS NOT THIS ONE" if same is False else "is not there"))
    (out / "look.json").write_text(json.dumps({"from_the_raw_words": f, "the_judge_held_to_the_experiment": {k: v.get(k) for k in ("verdict", "problems", "writes", "table", "run", "frames", "header")},
                                               "the_stored_verdict_is_this_one": same}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
