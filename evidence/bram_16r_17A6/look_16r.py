#!/usr/bin/env python3
"""What the stored result of a run of the search made again says — README.md here.

    look_16r.py low|high [RUN_DIR]      the side; the run directory, run_low or run_high beside this file if none is named

Two things, kept apart:

 1. From the raw words of the result and the write block alone, of every write the run made: where the stream that
    was sent is other than reading B, where reading C is other than what was sent, what the cell read before, was
    sent as and reads after — KEPT where it reads as it was sent, NOT KEPT where it reads as before — and what the
    thirty-two bits of the gap read before, were sent as and read after, in the frame written and in the frame after
    it. Then bit by bit; and of the two later states every place — word and bit — at which a frame reads otherwise
    than in the state before any write, and in which frames. Nothing of a judge is in this part.
 2. The verdict of the stage's judge and of the experiment's part (x16r.py) on the same words: its problems, which
    writes count, what the design read, and the experiment's answer beside what was said beforehand.

The lines from `IN SHORT` on are what the run script shows; the whole is kept in look_low.out or look_high.out. It
writes look.json into the run directory and opens no serial port."""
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

FRAME, DATA, STREAM, REC, D = L.FRAME, L.DATA, L.STREAM, L.REC2_WORDS, L.REC2_DATA
FLIP_NONE = 0xFFFFFFFF
LISTED = 12
SIDES = ("low", "high")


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
    `gap`: the (word, bit) of the bits of the gap in a frame, in their numbering."""
    got, why = s4_block3.read(block)
    if why:
        raise ValueError(f"the block is not one of the third form: {why}")
    if len(got["places"]) != 1 or bin(got["places"][0][2]).count("1") != 1:
        raise ValueError("the block does not have one bit that may be turned over")
    cw, cb = got["places"][0][1], got["places"][0][2].bit_length() - 1
    number = {x: k for k, x in enumerate(gap)}
    n, hdr = words[L.H_N_RECORDS], words[L.H_HDR_WORDS]
    if words[L.H_REC_WORDS] != REC or words[L.H_TOTAL_WORDS] != hdr + n * REC or len(words) < words[L.H_TOTAL_WORDS]:
        raise ValueError("the result is not a whole number of records of 480 words after its header")
    recs = [words[hdr + REC * i: hdr + REC * (i + 1)] for i in range(n)]
    two = lambda r: r[D + FRAME: D + 3 * FRAME]          # noqa: E731 — the two frames of a reading: after the pad frame
    both = lambda fr: [L.gap_word(fr[:FRAME], gap), L.gap_word(fr[FRAME:], gap)]        # noqa: E731 — the gap of the frame written, of the frame after
    out: dict = {"status": f"{words[L.H_STATUS]:#x}", "records": n, "anomalies": words[L.H_ANOMALIES], "entries_in_the_block": len(got["entries"]),
                 "the_cell": L.where(cw, cb), "writes": []}
    for i, r in enumerate(recs):
        if r[L.R_KIND] != L.KIND_WRITE:
            continue
        entry = r[L.R_OP]
        if entry >= len(got["entries"]) or i < 2 or recs[i - 2][L.R_OP] != L.OP_A or recs[i - 1][L.R_OP] != L.OP_B or {recs[i - 2][L.R_FAR], recs[i - 1][L.R_FAR], r[L.R_FAR]} != {got["entries"][entry][0]}:
            raise ValueError(f"record {i} is a write's, and it is not the block's entry it names after its readings A and B")
        far, flip = got["entries"][entry]
        other = got["sent_other"][entry]
        if len(other) != 1 or other[0] >> 8 >= FRAME or (other[0] >> 8, other[0] & 0xFF) not in number:
            raise ValueError(f"entry {entry} of the block does not send one bit of the gap of the frame written other than it reads")
        bw, bb = other[0] >> 8, other[0] & 0xFF
        at = lambda fr: [fr[bw] >> bb & 1, fr[FRAME + bw] >> bb & 1]         # noqa: E731,B023 — the write's bit in the frame written and in the frame after
        a, b, stream = two(recs[i - 2]), two(recs[i - 1]), r[D: D + STREAM]
        sent = stream[DATA: DATA + 2 * FRAME]
        c = two(recs[i + 1]) if i + 1 < n and recs[i + 1][L.R_OP] == L.OP_C and recs[i + 1][L.R_FAR] == far else None
        turns = flip != FLIP_NONE
        w: dict = {"record": i, "entry": entry, "state": r[L.R_REPEAT], "address": f"{far:#010x}", "code": f"{r[L.R_CODE]:#x}", "reading_b_is_reading_a": a == b,
                   "turns_the_cell_over": turns, "bit_of_the_gap": number[bw, bb], "the_bit_s_place": L.where(bw, bb),
                   "the_block_names": [L.where(x >> 8, x & 0xFF) for x in got["names"][entry]],
                   "sent_other_than_reading_b": [L.where(*x) for x in L.bits(sent, b)], "any_stream": any(stream), "the_stream_s_address": f"{stream[20]:#010x}",
                   "the_cell": {"read_before": b[cw] >> cb & 1, "sent": sent[cw] >> cb & 1},
                   "the_bit": {"read_before": at(b), "sent": at(sent)},
                   "the_gap": {"read_before": both(b), "sent": both(sent)}}
        if c is not None:
            w["code_of_reading_c"] = f"{recs[i + 1][L.R_CODE]:#x}"
            w["reading_c_other_than_sent"] = [L.where(*x) for x in L.bits(c, sent)]
            w["reading_c_other_than_reading_b"] = [L.where(*x) for x in L.bits(c, b)]
            w["the_cell"]["read_after"] = c[cw] >> cb & 1
            w["the_bit"]["read_after"] = at(c)
            w["the_gap"]["read_after"] = both(c)
            t = w["the_cell"]
            w["kept"] = None if t["sent"] == t["read_before"] else t["read_after"] == t["sent"]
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
    # ---- in short: the writes that turned the cell over and were kept; and bit by bit
    out["kept"] = [w["entry"] for w in out["writes"] if w.get("kept")]
    out["not_kept"] = [w["entry"] for w in out["writes"] if w.get("kept") is False]
    first = out["writes"][0]["the_gap"]["read_before"] if out["writes"] else None
    was = lambda k: [int(x, 16) >> k & 1 for x in first]     # noqa: E731 — a bit of the gap before the first write, in the frame written and in the frame after
    by_bit: dict[int, dict] = {}
    for w in out["writes"]:
        if "read_after" not in w["the_bit"]:
            continue
        line = by_bit.setdefault(w["bit_of_the_gap"], {"bit_of_the_gap": w["bit_of_the_gap"], "place": w["the_bit_s_place"], "writes": []})
        line["writes"].append({"entry": w["entry"], "turns_the_cell_over": w["turns_the_cell_over"], "kept": w.get("kept"), **w["the_bit"],
                               "the_bit_after_as_before_the_first_write": w["the_bit"]["read_after"] == was(w["bit_of_the_gap"]),
                               "the_gap_before_as_before_the_first_write": w["the_gap"]["read_before"] == first,
                               "the_gap_after_as_before_the_first_write": w["the_gap"]["read_after"] == first})
    out["by_bit"] = list(by_bit.values())
    out["the_gap_before_the_first_write"] = first
    return out


def table(f: dict) -> list[str]:
    """Every write, a line."""
    lines = []
    for w in f["writes"]:
        t, g, b = w["the_cell"], w["the_gap"], w["the_bit"]
        kept = "" if w.get("kept") is None else " KEPT" if w["kept"] else " NOT KEPT"
        after = "no reading C" if "read_after" not in b else (
            f"cell {t['read_before']} sent {t['sent']} reads {t['read_after']}{kept}; the bit, in the frame written and in the frame after: read {b['read_before']} sent {b['sent']} reads "
            f"{b['read_after']}; the gaps: read {g['read_before']} sent {g['sent']} read {g['read_after']}; reading C other than sent at {w['reading_c_other_than_sent'] or 'nothing'}")
        lines.append(f"write {w['entry']:2d} (record {w['record']}, state {w['state']}, code {w['code']}) bit {w['bit_of_the_gap']:2d} of the gap, {w['the_bit_s_place']}"
                     f"{', the cell turned over' if w['turns_the_cell_over'] else ''}: sent other than reading B at {w['sent_other_than_reading_b'] or 'nothing'}"
                     + ("" if w["reading_b_is_reading_a"] else " — READING B IS NOT READING A") + f"; {after}")
    return lines


def short(f: dict) -> list[str]:
    lines = [f"the result: status {f['status']}, {f['records']} records, {f['anomalies']} anomalies; {len(f['writes'])} write(s) made of the block's {f['entries_in_the_block']}; the cell: {f['the_cell']}",
             f"the writes that turned the cell over and were KEPT: {f['kept']}; NOT KEPT: {len(f['not_kept'])} of them",
             f"the gaps of the frame written and of the frame after before the first write: {f['the_gap_before_the_first_write']}"]
    keeps, shows, not_back, twice, dirty = [], [], [], [], []
    for x in f["by_bit"]:
        ws = x["writes"]
        if ws and ws[0]["read_after"][0] != ws[0]["read_before"][0]:
            keeps.append(x["bit_of_the_gap"])
        if ws and ws[0]["read_after"][1] != ws[0]["read_before"][1]:
            shows.append(x["bit_of_the_gap"])
        if len(ws) > 1 and not ws[1]["the_bit_after_as_before_the_first_write"]:
            not_back.append(x["bit_of_the_gap"])
        if ws and ws[0]["turns_the_cell_over"] and not ws[0]["the_gap_before_as_before_the_first_write"]:
            dirty.append(x["bit_of_the_gap"])
        if len(ws) > 1 and ws[1]["sent"][0] == ws[0]["sent"][0]:
            twice.append(x["bit_of_the_gap"])
    lines += [f"bits of the gap that read, after the write that asked them, as they were sent in the frame written: {keeps}",
              f"bits whose same place of the frame after read otherwise after the write that asked them: {shows}",
              f"bits sent as the same value by both of their writes (they read after the first as before it): {twice}",
              f"bits that do NOT read after their second write, in the two frames, as before the first write of the run: {not_back}",
              f"bits whose first write found the gaps of the two frames other than before the first write of the run: {dirty}",
              f"the states: {f['states']} frames"]
    for k, o in f["other_than_before_any_write"].items():
        lines.append(f"    state {k}: {o['bits']} bit(s) read other than before any write" + ("" if not o["bits"] else ":"))
        for p in o["places"]:
            lines.append(f"        word {p['word']} bit {p['bit']} in {p['frames']} frame(s): {', '.join(p['which'])}")
    return lines


def judged(v: dict, f: dict, side_name: str) -> list[str]:
    """Part 2: what the judge says of the same words, and whether the two parts agree."""
    e = v.get("experiment", {})
    lines = [f"the judge (the stage's, and the experiment's part), the {side_name} side: {v['verdict']}, {len(v['problems'])} problem(s)"]
    lines += [f"    {p[:400]}" for p in v["problems"][:LISTED]]
    if "experiment" not in v:
        return lines + ["the judge did not come to the experiment's part: what it says above is of the result as a whole"]
    rows = v.get("table", [])
    lines.append(f"    writes with their readings: {e.get('writes_with_their_readings')} of {e.get('writes_planned')}; every bit asked, and every such write counted: {e.get('every_bit_asked_and_counted')}")
    lines.append(f"    kept, of the writes counted: with bit(s) {e.get('kept_with')} of the gap; the last write kept: {e.get('the_last_write_kept')}; "
                 f"the cell stands turned over at the end: {e.get('the_cell_stands_turned_over_at_the_end')}")
    lines.append(f"    bits that keep what they are sent: {e.get('bits_that_keep_what_they_are_sent')}; that show in the frame after: {e.get('bits_that_show_in_the_frame_after')}; "
                 f"not back: {e.get('bits_not_back')}; whose write is not counted: {e.get('bits_whose_write_is_not_counted')}")
    for s in v["frames"]["by_state"]:
        lines.append(f"    state {s['state']}: {s['frames_read']} frames, {s['bits_other_than_stored']} bit(s) other than stored; the cell other than stored: {s['the_cell_reads_other_than_stored']}; "
                     f"other places: {s['places']}")
    pl = v.get("pl", {})
    lines.append(f"    the design: {pl.get('readings_held_to_the_frames')} readings beside what the frames say, {pl.get('readings_unlike_the_frames')} unlike it; after the writes "
                 f"{e.get('writes_after_which_the_design_does_not_agree_with_the_frames')} it does not agree: {e.get('the_design_s_readings_unlike_the_frames', [])[:4]}")
    answer = {k: e.get(k) for k in e.get("said_beforehand") or {}}
    lines.append(f"the experiment's answer: {json.dumps(answer)}")
    lines.append(f"said beforehand:         {json.dumps(e.get('said_beforehand'))}")
    lines.append("AS SAID BEFOREHAND" if e.get("as_said") and v["verdict"] == "PASS" else "NOT AS SAID BEFOREHAND, or the run is not whole: it is read by hand")
    lines.append(f"as a side of the search's product would have it (nothing takes it from here): {json.dumps(e.get('as_a_side_of_the_search_s_product'))}")
    by_judge = {row["write"]: row.get("kept") for row in rows if row["what"] != "sent back" and "kept" in row}
    raw_kept = {w["entry"]: w.get("kept") for w in f["writes"] if w["turns_the_cell_over"] and "kept" in w}
    raw_bits = {w["entry"]: [w["the_bit"].get(k) for k in ("read_before", "sent", "read_after")] for w in f["writes"]}
    judged_bits = {row["write"]: [row.get("the_bit", {}).get(k) for k in ("read_before", "sent", "read_after")] for row in rows}
    if by_judge != raw_kept or raw_bits != judged_bits:
        lines.append("THE TWO PARTS DO NOT AGREE on which writes were kept, or on what a write's bit read and was sent as")
    return lines


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] not in SIDES:
        print(__doc__); return 2
    side = SIDES.index(argv[1])
    out_dir = Path(argv[2]) if len(argv) > 2 else HERE / f"run_{argv[1]}"
    import set_16r
    import x16r
    raw = (out_dir / "result.bin").read_bytes()
    words = list(struct.unpack("<%dI" % (len(raw) // 4), raw[:len(raw) // 4 * 4]))
    exp = json.loads(set_16r.set_file(side).read_text())
    block = [int(x, 16) for x in exp["wblk"]]
    kept_block = out_dir / "wblk.bin"
    if kept_block.is_file() and kept_block.read_bytes() != struct.pack("<%dI" % len(block), *block):
        print("THE BLOCK KEPT BESIDE THE RUN IS NOT THE SET'S"); return 1
    exp_now, _ = set_16r.made(side)
    if exp_now != exp:
        print("THE SET BESIDE THIS FILE IS NOT THE ONE MADE NOW"); return 1
    gap = [(int(w), int(b)) for w, b in exp["experiment"]["the_gap"]]
    f = facts(words, block, gap)
    for line in table(f):
        print(line)
    print("\nIN SHORT — from the raw words:")
    for line in short(f):
        print(line)
    # part 2: the judge
    import s1a_run
    stage = x16r.stage_of(side)
    known = s1a_run.known_for(stage)
    planned = s1a_run.planned_words(s1a_run.with_cor1(stage, {k: v for k, v in exp.items() if k != "cor1"}, known))
    v = x16r.judge(words, known, planned, side)
    print()
    for line in judged(v, f, argv[1]):
        print(line)
    (out_dir / "look.json").write_text(json.dumps({"from_the_raw_words": f, "the_judge": v}, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
