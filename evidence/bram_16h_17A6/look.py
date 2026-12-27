#!/usr/bin/env python3
"""What the stored result of the experiment's run says — README.md here.

    look.py [RUN_DIR]      the run directory; run00 beside this file if none is named

Two things, kept apart:

 1. From the raw words of the result and the write block alone, of every write the run made: where the stream that
    was sent is other than reading B, where reading C is other than what was sent and other than reading B, what the
    cell and the thirty-two bits of the gap read before, were sent as, and read after — in the frame written and in
    the frame after it — and whether the cell reads at reading C as it was sent (KEPT) or as it read before (NOT
    KEPT). And of the two states: every bit at which a frame reads otherwise after the writes than before them.
    Nothing of a judge is in this part.
 2. The verdict of the search's judge on the same words, held to the experiment's plan (x16h.py): its problems, what
    the design read of the cell after each write, and the experiment's answer beside what was said beforehand.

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
sys.path.insert(0, str(HERE))
import s4_block3  # noqa: E402

SET = HERE / "expected_bram_16h.json"
FRAME, DATA, STREAM = 101, 23, 231                       # a frame's words; where the two frames begin in a stream; a stream's words
H_STATUS, H_N_RECORDS, H_ANOMALIES, H_TOTAL_WORDS, H_REC_WORDS, H_HDR_WORDS = 2, 3, 4, 5, 6, 7      # prober/sm.h: the header of a result
R_FAR, R_KIND, R_CODE, R_REPEAT, R_NFRAMES, R_OP = 0, 1, 2, 12, 14, 15   # a record's address, kind, code, state, frames, and what it is of
REC2_WORDS, REC2_DATA, KIND_WRITE = 480, 76, 4           # a record of stage 10; where its data begin; the record of a write
OP_A, OP_B, OP_C = 0x400, 0x401, 0x402                   # in R_OP: readings A, B and C of a write
LISTED = 12


def bits(a, b) -> list[tuple[int, int]]:
    """The bits — (word, bit) — at which two runs of words differ."""
    return [(i, k) for i, (x, y) in enumerate(zip(a, b)) for k in range(32) if (x ^ y) >> k & 1]


def where(word: int, bit: int) -> str:
    return f"word {word % FRAME} bit {bit}" + ("" if word < FRAME else " of the frame after it")


def gap_word(frame, gap) -> str:
    """The bits of a gap as a frame has them, the first of them the lowest bit, as one word."""
    return f"{sum((frame[w] >> b & 1) << k for k, (w, b) in enumerate(gap)):#010x}"


def facts(words: list[int], block: list[int], gap: list[tuple[int, int]]) -> dict:
    """Part 1: every write of a result and its two states, from the raw words and the block the run was given.
    `gap`: the (word, bit) of the bits of the gap in a frame."""
    got, why = s4_block3.read(block)
    if why:
        raise ValueError(f"the block is not one of the third form: {why}")
    n, hdr = words[H_N_RECORDS], words[H_HDR_WORDS]
    if words[H_REC_WORDS] != REC2_WORDS or words[H_TOTAL_WORDS] != hdr + n * REC2_WORDS or len(words) < words[H_TOTAL_WORDS]:
        raise ValueError("the result is not a whole number of records of 480 words after its header")
    recs = [words[hdr + REC2_WORDS * i: hdr + REC2_WORDS * (i + 1)] for i in range(n)]
    two = lambda r: r[REC2_DATA + FRAME: REC2_DATA + 3 * FRAME]          # noqa: E731 — the two frames of a reading: after the pad frame
    out: dict = {"status": f"{words[H_STATUS]:#x}", "records": n, "anomalies": words[H_ANOMALIES], "entries_in_the_block": len(got["entries"]), "writes": []}
    for i, r in enumerate(recs):
        if r[R_KIND] != KIND_WRITE:
            continue
        entry = r[R_OP]
        if entry >= len(got["entries"]) or i < 2 or recs[i - 2][R_OP] != OP_A or recs[i - 1][R_OP] != OP_B or {recs[i - 2][R_FAR], recs[i - 1][R_FAR], r[R_FAR]} != {got["entries"][entry][0]}:
            raise ValueError(f"record {i} is a write's, and it is not the block's entry it names after its readings A and B")
        far, flip = got["entries"][entry]
        cw, cb = flip >> 8, flip & 0xFF
        a, b, stream = two(recs[i - 2]), two(recs[i - 1]), r[REC2_DATA: REC2_DATA + STREAM]
        sent = stream[DATA: DATA + 2 * FRAME]
        c = two(recs[i + 1]) if i + 1 < n and recs[i + 1][R_OP] == OP_C and recs[i + 1][R_FAR] == far else None
        w: dict = {"record": i, "entry": entry, "address": f"{far:#010x}", "code": f"{r[R_CODE]:#x}", "reading_b_is_reading_a": a == b,
                   "the_block_names": [where(x >> 8, x & 0xFF) for x in got["names"][entry]],
                   "the_block_lets_be_sent_other": [where(x >> 8, x & 0xFF) for x in got["sent_other"][entry]],
                   "sent_other_than_reading_b": [where(*x) for x in bits(sent, b)],
                   "any_stream": any(stream), "the_stream_s_address": f"{stream[20]:#010x}",
                   "the_cell": {"where": where(cw, cb), "read_before": b[cw] >> cb & 1, "sent": sent[cw] >> cb & 1},
                   "the_gap": {"read_before": gap_word(b[:FRAME], gap), "sent": gap_word(sent[:FRAME], gap)},
                   "the_gap_of_the_frame_after": {"read_before": gap_word(b[FRAME:], gap), "sent": gap_word(sent[FRAME:], gap)}}
        if c is not None:
            w["code_of_reading_c"] = f"{recs[i + 1][R_CODE]:#x}"
            w["reading_c_other_than_sent"] = [where(*x) for x in bits(c, sent)]
            w["reading_c_other_than_reading_b"] = [where(*x) for x in bits(c, b)]
            w["the_cell"]["read_after"] = c[cw] >> cb & 1
            w["the_gap"]["read_after"] = gap_word(c[:FRAME], gap)
            w["the_gap_of_the_frame_after"]["read_after"] = gap_word(c[FRAME:], gap)
            t = w["the_cell"]
            w["kept"] = None if t["sent"] == t["read_before"] else t["read_after"] == t["sent"]
        out["writes"].append(w)
    # the two states: every frame read before the writes and after them
    states: dict[int, dict[int, list[int]]] = {}
    for r in recs:
        if r[R_KIND] == 0 and r[R_OP] < 0x100 and r[R_CODE] == 0:
            for j in range(r[R_NFRAMES]):
                states.setdefault(r[R_REPEAT], {})[r[R_FAR] + j] = r[REC2_DATA + FRAME * (j + 1): REC2_DATA + FRAME * (j + 2)]
    out["states"] = {str(k): len(v) for k, v in sorted(states.items())}
    if set(states) == {0, 1} and set(states[0]) == set(states[1]):
        other = [(far, x) for far in sorted(states[0]) for x in bits(states[1][far], states[0][far])]
        out["after_the_writes_other_than_before"] = {"bits": len(other), "listed": [f"{far:#010x} word {x[0]} bit {x[1]}" for far, x in other[:LISTED]]}
        out["the_gaps_of_every_frame"] = {str(k): sorted({gap_word(f, gap) for f in v.values()}) for k, v in sorted(states.items())}
    out["kept"] = [w.get("kept") for w in out["writes"]]
    return out


def said(f: dict) -> list[str]:
    lines = [f"the result: status {f['status']}, {f['records']} records, {f['anomalies']} anomalies; {len(f['writes'])} write(s) made of the block's {f['entries_in_the_block']}"]
    for w in f["writes"]:
        t, g, ga = w["the_cell"], w["the_gap"], w["the_gap_of_the_frame_after"]
        lines.append(f"write {w['entry']} (record {w['record']}, code {w['code']}): sent other than reading B at {w['sent_other_than_reading_b'] or 'nothing'}"
                     + ("" if w["reading_b_is_reading_a"] else " — READING B IS NOT READING A"))
        if "read_after" not in t:
            lines.append("    no reading C"); continue
        lines.append(f"    the cell ({t['where']}): read {t['read_before']}, sent {t['sent']}, reads {t['read_after']} — "
                     + ("KEPT" if w["kept"] else "NOT KEPT" if w["kept"] is False else "sent as it read"))
        lines.append(f"    the gap: read {g['read_before']}, sent {g['sent']}, reads {g['read_after']}; of the frame after: read {ga['read_before']}, sent {ga['sent']}, reads {ga['read_after']}")
        lines.append(f"    reading C (code {w['code_of_reading_c']}) other than what was sent at {w['reading_c_other_than_sent'] or 'nothing'}; other than reading B at {w['reading_c_other_than_reading_b'] or 'nothing'}")
    if "after_the_writes_other_than_before" in f:
        o = f["after_the_writes_other_than_before"]
        lines.append(f"the two states: {f['states']} frames; after the writes {o['bits']} bit(s) read other than before them" + (f": {o['listed']}" if o["bits"] else "")
                     + f"; the gaps of every frame read {f['the_gaps_of_every_frame']}")
    else:
        lines.append(f"the two states were not both read: {f['states']}")
    return lines


def main(argv: list[str]) -> int:
    out_dir = Path(argv[1]) if len(argv) > 1 else HERE / "run00"
    raw = (out_dir / "result.bin").read_bytes()
    words = list(struct.unpack("<%dI" % (len(raw) // 4), raw[:len(raw) // 4 * 4]))
    exp = json.loads(SET.read_text())
    block = [int(x, 16) for x in exp["wblk"]]
    kept_block = out_dir / "wblk.bin"
    if kept_block.is_file() and kept_block.read_bytes() != struct.pack("<%dI" % len(block), *block):
        print("THE BLOCK KEPT BESIDE THE RUN IS NOT THE SET'S"); return 1
    import make_set
    import x16h
    exp_now, _ = make_set.made()
    if exp_now != exp:
        print("THE SET BESIDE THIS FILE IS NOT THE ONE MADE NOW"); return 1
    plan_gap = [(int(w), int(b)) for w, b in exp["experiment"]["the_gap"]]
    f = facts(words, block, plan_gap)
    for line in said(f):
        print(line)
    # part 2: the judge
    import s1a_run
    known = s1a_run.known_for(x16h.STAGE)
    planned = s1a_run.planned_words(s1a_run.with_cor1(x16h.STAGE, {k: v for k, v in exp.items() if k != "cor1"}, known))
    v = x16h.judge(words, known, planned)
    e = v.get("experiment", {})
    print(f"\nthe judge (the search's, held to the experiment's plan): {v['verdict']}, {len(v['problems'])} problem(s)")
    for p in v["problems"][:LISTED]:
        print(f"    {p[:400]}")
    for row in v.get("table", []):
        d = row.get("the_design_read") or {}
        print(f"    write {row['write']} (the bit sent {row.get('the_bit_was_sent')}): kept {row.get('kept')}; the design read port A {d.get('port_a')}, port B {d.get('port_b')}, "
              f"{d.get('words_unlike_the_content')} word(s) unlike the content; agrees with the frames: {row.get('the_design_agrees')}")
    answer = {k: e.get(k) for k in x16h.SAID_BEFOREHAND}
    print(f"the experiment's answer: {json.dumps(answer)}")
    print(f"said beforehand:         {json.dumps(x16h.SAID_BEFOREHAND)}")
    print("AS SAID BEFOREHAND" if e.get("as_said") and v["verdict"] == "PASS" else "NOT AS SAID BEFOREHAND, or the run is not whole: nothing of it is taken further before it is read by hand")
    if "experiment" not in v:
        print("the judge did not come to the experiment's part: what it says above is of the result as a whole")
    else:
        raw_kept = ([w.get("kept") for w in f["writes"]] + [None] * x16h.N_WRITES)[:x16h.N_WRITES]
        judged_kept = (e.get("kept_with_the_gap_as_read") or []) + (e.get("kept_with_the_bit_sent_other") or [])
        if raw_kept != judged_kept:
            print(f"THE TWO PARTS DO NOT AGREE on which writes were kept: the raw words say {raw_kept}, the judge {judged_kept}")
    (out_dir / "look.json").write_text(json.dumps({"from_the_raw_words": f, "the_judge": v}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
