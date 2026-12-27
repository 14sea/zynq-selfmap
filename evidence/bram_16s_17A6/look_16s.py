#!/usr/bin/env python3
"""What the stored result of the second experiment's run says — README.md here.

    look_16s.py [RUN_DIR]      the run directory; run00 beside this file if none is named

Two things, kept apart:

 1. From the raw words of the result and the write block alone, of every write the run made: where the stream that
    was sent is other than reading B, where reading C is other than what was sent and other than reading B, and what
    the bit and the thirty-two bits of its gap read before, were sent as, and read after — in the frame written and
    in the frame after it. And of the states after the first: every place — word and bit — at which a frame reads
    otherwise than in the state before any write, and in which frames. Nothing of a judge is in this part.
 2. The verdict of the stage's judge and of the experiment's part (x16s.py) on the same words: its problems, what the
    design read, and the experiment's answer beside what was said beforehand.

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
sys.path.insert(1, str(HERE.parent / "bram_16h_17A6"))    # look.py of the first experiment: how a result's words are laid out
import look as L  # noqa: E402
import s4_block3  # noqa: E402

SET = HERE / "expected_bram_16s.json"
FRAME, DATA, STREAM, REC, D = L.FRAME, L.DATA, L.STREAM, L.REC2_WORDS, L.REC2_DATA
LISTED = 12


def spans(fars: list[int]) -> list[str]:
    out, fars = [], sorted(fars)
    for k, far in enumerate(fars):
        if k and far == fars[k - 1] + 1:
            out[-1][1] = far
        else:
            out.append([far, far])
    return [f"{a:#010x}" if a == b else f"{a:#010x}..{b:#010x} ({b - a + 1})" for a, b in out]


def facts(words: list[int], block: list[int], gap: list[tuple[int, int]]) -> dict:
    """Part 1: every write of a result and its states, from the raw words and the block the run was given.
    `gap`: the (word, bit) of the bits of the gap in a frame; the bit of the experiment is the first of them."""
    got, why = s4_block3.read(block)
    if why:
        raise ValueError(f"the block is not one of the third form: {why}")
    n, hdr = words[L.H_N_RECORDS], words[L.H_HDR_WORDS]
    if words[L.H_REC_WORDS] != REC or words[L.H_TOTAL_WORDS] != hdr + n * REC or len(words) < words[L.H_TOTAL_WORDS]:
        raise ValueError("the result is not a whole number of records of 480 words after its header")
    recs = [words[hdr + REC * i: hdr + REC * (i + 1)] for i in range(n)]
    two = lambda r: r[D + FRAME: D + 3 * FRAME]          # noqa: E731 — the two frames of a reading: after the pad frame
    bw, bb = gap[0]
    at = lambda fr: [fr[bw] >> bb & 1, fr[FRAME + bw] >> bb & 1]         # noqa: E731 — the bit in the frame written and in the frame after
    out: dict = {"status": f"{words[L.H_STATUS]:#x}", "records": n, "anomalies": words[L.H_ANOMALIES], "entries_in_the_block": len(got["entries"]), "writes": []}
    for i, r in enumerate(recs):
        if r[L.R_KIND] != L.KIND_WRITE:
            continue
        entry = r[L.R_OP]
        if entry >= len(got["entries"]) or i < 2 or recs[i - 2][L.R_OP] != L.OP_A or recs[i - 1][L.R_OP] != L.OP_B or {recs[i - 2][L.R_FAR], recs[i - 1][L.R_FAR], r[L.R_FAR]} != {got["entries"][entry][0]}:
            raise ValueError(f"record {i} is a write's, and it is not the block's entry it names after its readings A and B")
        far = got["entries"][entry][0]
        a, b, stream = two(recs[i - 2]), two(recs[i - 1]), r[D: D + STREAM]
        sent = stream[DATA: DATA + 2 * FRAME]
        c = two(recs[i + 1]) if i + 1 < n and recs[i + 1][L.R_OP] == L.OP_C and recs[i + 1][L.R_FAR] == far else None
        w: dict = {"record": i, "entry": entry, "state": r[L.R_REPEAT], "address": f"{far:#010x}", "code": f"{r[L.R_CODE]:#x}", "reading_b_is_reading_a": a == b,
                   "the_block_names": [L.where(x >> 8, x & 0xFF) for x in got["names"][entry]],
                   "the_block_lets_be_sent_other": [L.where(x >> 8, x & 0xFF) for x in got["sent_other"][entry]],
                   "sent_other_than_reading_b": [L.where(*x) for x in L.bits(sent, b)], "any_stream": any(stream), "the_stream_s_address": f"{stream[20]:#010x}",
                   "the_bit": {"read_before": at(b), "sent": at(sent)},
                   "the_gap": {"read_before": L.gap_word(b[:FRAME], gap), "sent": L.gap_word(sent[:FRAME], gap)},
                   "the_gap_of_the_frame_after": {"read_before": L.gap_word(b[FRAME:], gap), "sent": L.gap_word(sent[FRAME:], gap)}}
        if c is not None:
            w["code_of_reading_c"] = f"{recs[i + 1][L.R_CODE]:#x}"
            w["reading_c_other_than_sent"] = [L.where(*x) for x in L.bits(c, sent)]
            w["reading_c_other_than_reading_b"] = [L.where(*x) for x in L.bits(c, b)]
            w["the_bit"]["read_after"] = at(c)
            w["the_gap"]["read_after"] = L.gap_word(c[:FRAME], gap)
            w["the_gap_of_the_frame_after"]["read_after"] = L.gap_word(c[FRAME:], gap)
        out["writes"].append(w)
    states: dict[int, dict[int, list[int]]] = {}
    for r in recs:
        if r[L.R_KIND] == 0 and r[L.R_OP] < 0x100 and r[L.R_CODE] == 0:
            for j in range(r[L.R_NFRAMES]):
                states.setdefault(r[L.R_REPEAT], {})[r[L.R_FAR] + j] = r[D + FRAME * (j + 1): D + FRAME * (j + 2)]
    out["states"] = {str(k): len(v) for k, v in sorted(states.items())}
    out["other_than_before_any_write"] = {}
    for k in sorted(states):
        if k == 0 or 0 not in states or set(states[k]) != set(states[0]):
            continue
        places: dict[tuple[int, int], list[int]] = {}
        for far in sorted(states[k]):
            for x in L.bits(states[k][far], states[0][far]):
                places.setdefault(x, []).append(far)
        out["other_than_before_any_write"][str(k)] = {"bits": sum(len(v) for v in places.values()),
                                                      "places": [{"word": wd, "bit": b_, "frames": len(v), "which": spans(v)[:LISTED]} for (wd, b_), v in sorted(places.items())][:LISTED]}
    out["at_reading_c"] = [w["the_bit"].get("read_after") for w in out["writes"]]
    return out


def said(f: dict) -> list[str]:
    lines = [f"the result: status {f['status']}, {f['records']} records, {f['anomalies']} anomalies; {len(f['writes'])} write(s) made of the block's {f['entries_in_the_block']}"]
    for w in f["writes"]:
        t, g, ga = w["the_bit"], w["the_gap"], w["the_gap_of_the_frame_after"]
        lines.append(f"write {w['entry']} (record {w['record']}, state {w['state']}, code {w['code']}): sent other than reading B at {w['sent_other_than_reading_b'] or 'nothing'}"
                     + ("" if w["reading_b_is_reading_a"] else " — READING B IS NOT READING A"))
        if "read_after" not in t:
            lines.append(f"    the bit, in the frame written and in the frame after: read {t['read_before']}, sent {t['sent']}; no reading C"); continue
        lines.append(f"    the bit, in the frame written and in the frame after: read {t['read_before']}, sent {t['sent']}, reads {t['read_after']}")
        lines.append(f"    the gap: read {g['read_before']}, sent {g['sent']}, reads {g['read_after']}; of the frame after: read {ga['read_before']}, sent {ga['sent']}, reads {ga['read_after']}")
        lines.append(f"    reading C (code {w['code_of_reading_c']}) other than what was sent at {w['reading_c_other_than_sent'] or 'nothing'}; other than reading B at {w['reading_c_other_than_reading_b'] or 'nothing'}")
    lines.append(f"the states: {f['states']} frames")
    for k, o in f["other_than_before_any_write"].items():
        lines.append(f"    state {k}: {o['bits']} bit(s) read other than before any write" + ("" if not o["bits"] else ":"))
        for p in o["places"]:
            lines.append(f"        word {p['word']} bit {p['bit']} in {p['frames']} frame(s): {', '.join(p['which'])}")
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
    import set_16s
    import x16s
    exp_now, _ = set_16s.made()
    if exp_now != exp:
        print("THE SET BESIDE THIS FILE IS NOT THE ONE MADE NOW"); return 1
    gap = [(int(w), int(b)) for w, b in exp["experiment"]["the_gap"]]
    f = facts(words, block, gap)
    for line in said(f):
        print(line)
    # part 2: the judge
    import s1a_run
    known = s1a_run.known_for(x16s.STAGE)
    planned = s1a_run.planned_words(s1a_run.with_cor1(x16s.STAGE, {k: v for k, v in exp.items() if k != "cor1"}, known))
    v = x16s.judge(words, known, planned)
    e = v.get("experiment", {})
    print(f"\nthe judge (the stage's, and the experiment's part): {v['verdict']}, {len(v['problems'])} problem(s)")
    for p in v["problems"][:LISTED]:
        print(f"    {p[:400]}")
    if "experiment" not in v:
        print("the judge did not come to the experiment's part: what it says above is of the result as a whole")
    else:
        for row in v.get("table", []):
            print(f"    write {row['write']} (state {row['state']}): the bit {row.get('the_bit')}; reading C other than reading B at {row.get('reading_c_other_than_reading_b')}")
        for s in v["frames"]["by_state"]:
            print(f"    state {s['state']}: {s['frames_read']} frames, {s['bits_other_than_stored']} bit(s) other than stored; the bit reads other in {s['the_bit_reads_other_in']['frames']} frame(s) "
                  f"({s['the_bit_reads_other_in']['of_the_column_written']} of the column written): {s['the_bit_reads_other_in']['which']}; other places: {s['other_places']}")
        pl = v.get("pl", {})
        print(f"    the design: {pl.get('readings_held_to_the_content')} readings held to the content, {pl.get('readings_unlike_the_content')} unlike it: {e.get('the_design_s_readings_unlike_the_content', [])[:6]}")
        answer = {k: e.get(k) for k in e.get("said_beforehand", {})}
        print(f"the experiment's answer: {json.dumps(answer)}")
        print(f"said beforehand:         {json.dumps(e.get('said_beforehand'))}")
        print("AS SAID BEFOREHAND" if e.get("as_said") and v["verdict"] == "PASS" else "NOT AS SAID BEFOREHAND, or the run is not whole: it is read by hand")
        print(f"at the end every frame read is as the read side stored it: {e.get('the_bit_reads_as_stored_at_the_end')}")
        raw_c = (f["at_reading_c"] + [None] * x16s.N_WRITES)[:x16s.N_WRITES]
        if [x if x is None else list(x) for x in raw_c] != [None if x == [None, None] else x for x in e.get("at_reading_c", [])]:
            print(f"THE TWO PARTS DO NOT AGREE on what the bit reads at reading C: the raw words say {raw_c}, the judge {e.get('at_reading_c')}")
    (out_dir / "look.json").write_text(json.dumps({"from_the_raw_words": f, "the_judge": v}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
