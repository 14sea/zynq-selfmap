#!/usr/bin/env python3
"""BRAM.18, the search made again: the judge of a run — docs/bram_plan.md, sections 57 to 62.

    bramr_judge.py <result.bin> <set>          judges a stored result as that set (bram_18_0, bram_18_1)

**This is the judge of the experiment** (evidence/bram_16r_17A6/x16r.py on the branch exp/bram-gap, committed before
either of its runs was made) **moved into host/, line for line**: what differs is how the step, its sets and its
answer are named, the words of the messages, and one word added of bit 5 that the step's chain asks for. A test holds
that it says of each of the two stored runs what that judge wrote as the run ended (tests/test_bramr_stored.py).

**How a run is read.** By the stage's judge (host/s4_judge.py) — the lists, the block, every stream held to what a
write may be, readings A, B and C, the registers, the status — and, of the step, by `rest` below. What fails a run:
it is not the plan of host/bramr_states.py; reading A of a write is not what reading C of the write before left; the
cell does not read before a write as the writes before left it; a frame before any write is not the stored one; the
cell in a state's frame is not as the writes left it; a reading of the design before any write is not what the
content gives; the registers, an edge of INIT, the counter. What is the run's answer and fails nothing: which writes
were kept, what each bit and the gaps of the two frames read after each write, what the design read after a write,
and where the frames of the two later states are other than stored.

**Which writes count** (section 57.3): a write that turns the cell over is an answer only if its reading B had every
bit of the gap as the stored frames have it, in the frame written and in the frame after — and every such write
before it had.

**A place** in the form of the step's product is given only where every bit was asked and counted and exactly one
lets the cell keep its write.

No database is read and nothing is graded."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramb_states as bs  # noqa: E402
import bramp_judge  # noqa: E402
import bramp_states as st  # noqa: E402
import bramr_states as R  # noqa: E402
import check_word  # noqa: E402
import s4_judge as J  # noqa: E402
from bramp_states import A_MARK, A_WRITE  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402
from s5_5_judge import bits_between  # noqa: E402

FRAME = J.FRAME
LISTED = 16
LOG_ACCESSES = 2081                                       # with the stored table; a test holds it


def spans(fars: list[int]) -> list[str]:
    """Addresses as runs of consecutive ones."""
    out, fars = [], sorted(fars)
    for k, far in enumerate(fars):
        if k and far == fars[k - 1] + 1:
            out[-1][1] = far
        else:
            out.append([far, far])
    return [f"{a:#010x}" if a == b else f"{a:#010x}..{b:#010x} ({b - a + 1})" for a, b in out]


def gap_value(frame, gap: list[tuple[int, int]]) -> int:
    """The bits of a gap as a frame has them, as one number: the first of them its lowest bit."""
    return sum((frame[wd] >> b & 1) << k for k, (wd, b) in enumerate(gap))


def rest(c: dict, side: int) -> dict:
    """What a run is held to beyond the stage, and the answer of the search made again."""
    out, known, par, log, recs = c["out"], c["known"] or {}, c["par"], c["log"], c["recs"]
    status, anomalies, plb, reads, entries, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["writes"]
    bad = out["problems"].append

    # ---- the lists and the block: the step's own
    base = known.get("as_stored")
    if not isinstance(base, dict) or not base.get("frames") or base.get("content") != st.CONTENT[st.SEARCH]:
        base = None
        bad(f"the frames the read side stored with the memories holding {st.CONTENT[st.SEARCH]} were not given: neither the plan nor any frame can be held to them")
    p = None
    if not all(k in known for k in ("registers", "ram", "census", "table")):
        bad("the design's record, the census, or the table of BRAM.7 was not given: the run cannot be held to the plan of the search made again")
    elif base is not None:
        try:
            p = R.plan(side, known, known["census"], known["table"], base["frames"])
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
            bad(f"the plan of the search made again cannot be made from what was given: {type(e).__name__}: {e}")
    whole = False
    if p is not None:
        if reads != p["reads"]:
            bad("the list of reads is not the one the search made again has for this side")
        if entries != [(k_, a - PL_BASE if k_ != A_MARK else 0, v) for k_, a, v in p["entries"]]:
            bad("the list of accesses is not the one the search made again has for this side")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != p["wblk"]:
            bad("the write block is not the one the search made again has for this side: its address, the cell, the bits of the gap and the same places of the frame after, the writes in their order")
        if par[19] != p["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the search made again has {p['may_write']:#010x}")
        if par[J.P_WRITES] != p["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the search made again makes {p['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(p["states"]) and len(log) == len(p["log"])
                 and len(recs) == p["records"] and all(r["code"] == 0 for r in recs))
    cell = p["cells"][0] if p else None
    far = cell["address"] if p else None
    after = p["write"][0]["next"] if p else None
    gap = [(b["word"], b["bit"]) for b in p["gap"]] if p else []
    stored_gap = [gap_value(base["frames"][f], gap) for f in (far, after)] if p else None
    hexes = lambda values: [f"{v:#010x}" for v in values]                # noqa: E731

    # ---- the writes, from the frames: what each left of the cell, of its bit, and of the gaps of the two frames
    rows: list[dict] = []
    stands = False                                        # whether the cell stands turned over from what the content loads it with
    stood_after: dict[int | None, bool] = {None: False}   # after each write, by its entry; None: before any
    last_c = [list(base["frames"][f]) for f in (far, after)] if p else [None, None]
    if p is not None:
        if whole and (len(writes) != p["writes"] or any(not w_.get("whole") for w_ in writes)):
            bad(f"the run made {sum(1 for w_ in writes if w_.get('whole'))} whole write(s); the search made again makes {p['writes']}")
        for w_ in writes:
            entry = w_["entry"]
            t = p["search"][entry] if entry < len(p["search"]) else None
            flip = None if t is None or t["what"] == R.SENT_BACK else {"word": cell["word"], "bit": cell["bit"]}
            if t is None or int(w_["address"], 16) != far or w_["flip"] != flip:
                bad(f"write {entry} is at {w_['address']} and turns over {w_['flip']}; the search made again has no such write there"); continue
            row = {"write": entry, "what": t["what"], "bit_of_the_gap": t["number"], "word": t["word"], "bit": t["bit"], "state": w_["state"], "records": list(w_["records"]),
                   "whole": bool(w_.get("whole")), "the_stream_is_what_a_write_may_be": w_.get("stream_is_the_plan_s")}
            got = {}
            for k_, name in zip(w_["records"][:2] + w_["records"][3:4], "ABC"):
                if recs[k_]["own"] == 0 and len(recs[k_]["frames"]) == J.WS_FRAMES:
                    got[name] = recs[k_]["frames"]
            if "A" in got:
                for j, f in enumerate((far, after)):
                    differ = bits_between(got["A"][j], last_c[j])
                    if differ:
                        bad(f"write {entry}: reading A (record {w_['records'][0]}) has {f:#010x} other than "
                            + ("the read side stored it" if not rows else "reading C of the write before left it")
                            + f" in {len(differ)} bit(s), word {differ[0][0]} bit {differ[0][1]} the first")
            at_ = lambda frame: frame[t["word"]] >> t["bit"] & 1            # noqa: E731,B023 — the write's bit in a frame
            if "B" in got:
                gb = [gap_value(got["B"][j], gap) for j in (0, 1)]
                row["the_gap"] = {"read_before": hexes(gb)}                 # of the frame written, of the frame after: the first bit of the gap the lowest
                row["the_gap_as_stored_before"] = gb == stored_gap
                row["the_bit"] = {"read_before": [at_(got["B"][0]), at_(got["B"][1])]}
                before = bramp_judge.cell_bit(got["B"][0], cell)
                row["the_cell"] = {"read_before": before}
                sent = recs[w_["records"][2]].get("stream") if len(w_["records"]) > 2 else None
                if sent:
                    data = sent[J.WS_DATA:J.WS_DATA + J.WS_FRAMES * FRAME]
                    row["the_gap"]["sent"] = hexes([gap_value(data[:FRAME], gap), gap_value(data[FRAME:], gap)])
                    row["the_bit"]["sent"] = [at_(data[:FRAME]), at_(data[FRAME:])]
                    row["the_cell"]["sent"] = bramp_judge.cell_bit(data[:FRAME], cell)
                if before != cell["bit_before"] ^ int(stands):
                    bad(f"write {entry}: the cell's bit reads {before} before it; by the table, the content and the writes before, it is {cell['bit_before'] ^ int(stands)}")
                if "C" in got:
                    gc = [gap_value(got["C"][j], gap) for j in (0, 1)]
                    now = bramp_judge.cell_bit(got["C"][0], cell)
                    row["the_gap"]["read_after"] = hexes(gc)
                    row["the_gap_as_stored_after"] = gc == stored_gap
                    row["the_bit"]["read_after"] = [at_(got["C"][0]), at_(got["C"][1])]
                    row["the_cell"]["read_after"] = now
                    if t["what"] != R.SENT_BACK:
                        row["kept"] = now != before
                    row["bits_of_the_gap_that_read_other_after"] = {"of_the_frame_written": [k for k in range(len(gap)) if (gb[0] ^ gc[0]) >> k & 1],
                                                                    "of_the_frame_after": [k for k in range(len(gap)) if (gb[1] ^ gc[1]) >> k & 1]}
                    row["reading_c_other_than_reading_b"] = [{"frame": "the one written" if j == 0 else "the one after it", "word": wd, "bit": b_}
                                                             for j in (0, 1) for wd, b_ in bits_between(got["C"][j], got["B"][j])][:LISTED]
                    stands = now != cell["bit_before"]
                    last_c = [list(got["C"][0]), list(got["C"][1])]
                elif w_.get("whole"):
                    bad(f"write {entry}: its readings are not there to be taken")
            elif w_.get("whole"):
                bad(f"write {entry}: its readings are not there to be taken")
            stood_after[entry] = stands
            row["the_cell_then_stands_turned_over"] = stands
            rows.append(row)
    counted = True                                        # section 57.3: a write that turns the cell over is an answer only if it, and every one before it, was asked with the gap as stored
    for row in rows:
        if row["what"] == R.SENT_BACK:
            continue
        counted = counted and row.get("the_gap_as_stored_before") is True and "kept" in row
        row["counted"] = counted

    # ---- the design from its own side: every reading again from the log, beside what the frames say. Before any write a reading
    #      that is otherwise fails the run; after a write it is set down, and fails nothing
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    unlike: list[dict] = []
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    design_said: dict[int, dict] = {}
    if p is not None:
        made = [(k_, a, v, h) for (k_, a, v), h in zip(p["entries"], p["held"]) if k_ != A_MARK]
        counter: list[int] = []
        held_n = stood = moved = 0
        die: dict = {}
        data_bits = known["ram"]["data_bits"]
        bit, b = cell["bit_of_word"], cell["port_b"]
        for at in range(1, min(len(log), len(made) + 1)):
            k_, a, _, h = made[at - 1]
            if (log[at][0] & ~3, bool(log[at][0] & 1)) != (a, k_ == A_WRITE):
                break                                     # the log is not the list from here on: the stage's judge has said so
            if h is None:
                continue
            v, what = log[at][1], h["what"]
            if h["after_write"] is not None and h["after_write"] not in stood_after:
                continue                                  # a reading after a write whose frames are not there: nothing to hold it to
            turned = stood_after[h["after_write"]]         # every reading follows the write it is listed after, and no other write comes before it
            wanted = h["if_turned"] if turned else h["wanted"]
            if wanted is not None:
                held_n += 1
                if v != wanted:
                    unlike.append({"access": at, "state": h["state"], "after_write": h["after_write"], "what": what, "when": h.get("when"), "reads": f"{v:#x}",
                                   "by_the_frames": f"{wanted:#x}", "the_cell_stands_turned_over": turned})
                    if h["state"] == 0:
                        bad(f"PL access {at} (state 0, before any write): {what} reads {v:#x}; with the content it is {wanted:#x}")
            if what == "the counter":
                if counter and v == counter[-1]:
                    stood += 1
                    bad(f"PL access {at}: the counter read {v:#010x} twice running: the design's clock did not go on")
                elif counter and (v - counter[-1]) % 2 ** 32 > bramp_judge.COUNTER_STEP_MAX:
                    bad(f"PL access {at}: the counter read {counter[-1]:#010x} and then {v:#010x}, more than {bramp_judge.COUNTER_STEP_MAX} on: the design began again, or its clock is not the one it had")
                counter.append(v)
            elif what.startswith("the die's number"):
                die["low" if what.endswith("low") else "high"] = v
            elif what.startswith("the state"):
                moved += int(bool(v & bs.MOVED))
            elif h.get("when") == "after a write" and h["after_write"] is not None:
                d = design_said.setdefault(h["after_write"], {})
                if what == "a word" and bit < data_bits:
                    d["A"] = v >> bit & 1
                elif what == "its parity bits" and bit >= data_bits:
                    d["A"] = v >> (bit - data_bits) & 1
                elif b["shows"] and (what, b["register"]) in (("a word of port B", "DATA"), ("its parity bit", "PARITY")):
                    d["B"] = v >> b["bit"] & 1
                elif what == "the words that differ from the content":
                    d["words_unlike_the_content"] = v
        pl.update(readings_held_to_the_frames=held_n, readings_unlike_the_frames=len(unlike), die=f"{die['high'] << 32 | die['low']:#017x}" if len(die) == 2 else None,
                  counter_readings=len(counter), counter_stood=stood, an_output_moved_in=moved)
        for row in rows:
            d = design_said.get(row["write"], {})
            turned_now = row["the_cell_then_stands_turned_over"]
            row["the_design_read"] = {"port_a": d.get("A"), "port_b": d.get("B") if b["shows"] else None, "words_unlike_the_content": d.get("words_unlike_the_content")}
            row["the_design_agrees"] = (d.get("A") == cell["loaded"] ^ int(turned_now) and (not b["shows"] or d.get("B") == cell["loaded"] ^ int(turned_now))
                                        and d.get("words_unlike_the_content") == int(turned_now))
    out["pl"] = pl

    # ---- the five registers, and the words the run was given for three of them
    registers = J.registers_of(c["seen"], bad, whole)
    out["registers"] = registers
    under, in_s4_0 = known.get("registers_under_s2a"), known.get("cor1_in_s4_0")
    if not isinstance(under, dict) or any(not isinstance(under.get(name), str) for name in ("IDCODE", "CTL0", "STAT", "COR0")) or not isinstance(in_s4_0, str):
        bad("what the registers read in S3.0 and S4.0 was not given: the words a write is held to cannot be held to anything")
    else:
        held_to = {"IDCODE": under["IDCODE"], "CTL0": under["CTL0"], "COR1": in_s4_0}
        for name, k_, mask in (("IDCODE", J.P_IDCODE, J.ID_MASK), ("CTL0", J.P_CTL0, 0xFFFFFFFF), ("COR1", J.P_COR1, 0xFFFFFFFF)):
            if par[k_] != int(held_to[name], 16) & mask:
                bad(f"the {name} word the run was given is {par[k_]:08x}; what was read before is {held_to[name]}")
            for value in registers[name]["values"]:
                if int(value, 16) != int(held_to[name], 16):
                    bad(f"{name} reads {value}; it read {held_to[name]} before")
        if int(in_s4_0, 16) >> 8 & 1 or any(int(value, 16) >> 8 & 1 for value in registers["COR1"]["values"]):
            bad("RBCRC_EN IS SET in COR1: the device reads itself back in the background, and no run that writes is made (docs/s4_plan.md, section 5)")
        out["registers_held_to"] = held_to

    # ---- the frames of the three states: before the writes they are the stored ones; in a later state the cell is as the writes left
    #      it, and where anything else is other than stored is the answer
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    said_of: list[dict] = []
    if base is not None and p is not None:
        number = {x: k for k, x in enumerate(gap)}
        first = 0
        last_write = {}                                   # the last write before each state's frames
        for s, n in enumerate(p["parts"]):
            first += n
            last_write[s] = first - 1 if first else None
        for k in sorted(by_state):
            places: dict[tuple[int, int], list[int]] = {}
            for f, frame in sorted(by_state[k].items()):
                if f not in base["frames"]:
                    bad(f"state {k}: the read side did not store {f:#010x}"); continue
                for x in bits_between(frame, base["frames"][f]):
                    places.setdefault(x, []).append(f)
            n_bits = sum(len(v) for v in places.values())
            if k == 0 and places:
                bad(f"state 0: before any write {n_bits} bit(s) read other than the read side stored them, word {min(places)[0]} bit {min(places)[1]} of {min(places[min(places)]):#010x} the first")
            turned_there = far in places.get((cell["word"], cell["bit"]), [])
            if k in last_write and last_write[k] in stood_after and far in by_state[k] and turned_there != stood_after[last_write[k]]:
                bad(f"state {k}: the cell reads {'other than' if turned_there else 'as'} the read side stored it; the writes before the state's frames left it "
                    f"{'turned over' if stood_after[last_write[k]] else 'as stored'}")
            said_of.append({"state": k, "frames_read": len(by_state[k]), "bits_other_than_stored": n_bits, "the_cell_reads_other_than_stored": turned_there,
                            "bits_other_than_stored_beside_the_cell": n_bits - int(turned_there),
                            "places": [{"word": wd, "bit": b_, "of_the_gap": number.get((wd, b_)), "frames": len(v), "which": spans(v)[:LISTED]}
                                       for (wd, b_), v in sorted(places.items()) if (wd, b_) != (cell["word"], cell["bit"]) or v != [far]][:LISTED]})
            if set(by_state[k]) != {f + j for f, m in reads for j in range(m)} and whole:
                bad(f"state {k}: the frames read are not those of the list")
    if whole and len(by_state) != c["n_states"]:
        bad(f"frames were read cleanly in {len(by_state)} state(s); the run has {c['n_states']}")
    out["frames"] = {"states_read": len(by_state), "frames_a_state": sum(m for _, m in reads), "held_to": None if base is None else {"content": base["content"], "from": base["from"]},
                     "by_state": said_of}

    # ---- the status words: an edge of INIT; bit 5, held to what the map of the check bits says of the frames each record read (told, and fails nothing)
    stood_before = c["status_words"][0][2] & J.INIT_EDGES
    edges = [(i, what, sts) for i, what, sts in c["status_words"] if sts & J.INIT_EDGES & ~stood_before]
    out["init_edges"] = [{"record": i, "where": what, "int_sts": f"{sts:08x}"} for i, what, sts in edges[:LISTED]]
    if stood_before:
        bad(f"INT_STS before the run ({c['status_words'][0][2]:08x}) already records an edge of INIT (bits {stood_before:#x}): an edge after a write cannot be seen in it")
    if edges:
        bad(f"an edge of INIT is recorded in INT_STS ({edges[0][2]:08x}, {edges[0][1]}, record {edges[0][0]}) that was not there before the run")
    try:
        check = check_word.Check(known["check_word"])
        shown = out["bit_5"]["shown_after_records"]
        reading = {r["i"] for r in recs if r["kind"] == 0 and r["op"] < 0x100} | {k_ for w_ in writes for k_ in w_["records"][:2] + w_["records"][3:4]}
        by_read = {i: check.raises(recs[i]["frames"]) for i in sorted(reading) if i < len(recs) and recs[i]["own"] == 0 and recs[i]["frames"]}
        out["bit_5"]["by_the_frames_read"] = {"records": len(by_read), "not_as_they_say": [i for i, says in by_read.items() if says is not None and says != (i in shown)][:64],
                                              "nothing_said_of": [i for i, says in by_read.items() if says is None][:64]}
        out["bit_5"]["shown_after_a_record_that_read_no_frame"] = sorted(set(shown) - set(by_read))
    except (ValueError, KeyError, TypeError):
        out["bit_5"]["by_the_frames_read"] = None
    by = out["bit_5"]["by_the_frames_read"]               # as host/bramp_judge.py says it of the search: what the chain holds a passing run to
    out["bit_5"]["as_the_frames_read_say"] = bool(by and by["records"] and not by["not_as_they_say"] and not out["bit_5"]["shown_after_a_record_that_read_no_frame"]
                                                  and not out["bit_5"]["still_set_after_clearing"] and out["bit_5"]["cleared_after_records"] == out["bit_5"]["shown_after_records"])

    # ---- the answer: bit by bit, and together
    asked = {row["bit_of_the_gap"]: row for row in rows if row["what"] == R.ASKED}
    back = {row["bit_of_the_gap"]: row for row in rows if row["what"] == R.SENT_BACK}
    last = next((row for row in rows if row["what"] == R.LAST), None)
    order = p["order"] if p else []
    stored_of = lambda k: [base["frames"][f][p["gap"][k]["word"]] >> p["gap"][k]["bit"] & 1 for f in (far, after)]     # noqa: E731 — a bit of the gap in the two stored frames
    bits: list[dict] = []
    for k in order:
        b_ = p["gap"][k]
        a_, s_ = asked.get(k, {}), back.get(k, {})
        line = {"bit_of_the_gap": k, "word": b_["word"], "bit": b_["bit"], "reads_in_the_stored_frame": b_["reads"]}
        if "the_bit" in a_:
            line["asked"] = {"write": a_["write"], "counted": a_.get("counted"), "kept": a_.get("kept"), "the_cell": a_.get("the_cell"), **a_["the_bit"],
                             "the_gap": a_["the_gap"], "the_design_read": a_.get("the_design_read"), "the_design_agrees": a_.get("the_design_agrees")}
        if "the_bit" in s_:
            line["sent_back"] = {"write": s_["write"], **s_["the_bit"], "the_gap": s_["the_gap"], "the_gap_as_stored_after": s_.get("the_gap_as_stored_after"),
                                 "the_design_read": s_.get("the_design_read"), "the_design_agrees": s_.get("the_design_agrees")}
        r0, r1 = a_.get("the_bit", {}), s_.get("the_bit", {})
        if "read_after" in r0:
            line["keeps_what_it_is_sent"] = r0["read_after"][0] != r0["read_before"][0]
            line["shows_in_the_frame_after"] = r0["read_after"][1] != r0["read_before"][1]
        if "read_after" in r1:
            line["reads_after_it_is_sent_back_as_stored"] = r1["read_after"] == stored_of(k)
        bits.append(line)
    reads_of = lambda k: {"after_it_is_asked": asked.get(k, {}).get("the_bit", {}).get("read_after"),       # noqa: E731
                          "after_it_is_sent_back": back.get(k, {}).get("the_bit", {}).get("read_after")}
    kept_with = sorted(k for k, row in asked.items() if row.get("counted") and row.get("kept"))
    of = {x["state"]: x for x in said_of}
    n_states = len(p["states"]) if p else 0
    first_k, one_k = (order[0], p["the_bit_that_reads_one"]["number"]) if p else (None, None)
    answer = {"kept_with": kept_with, "the_last_write_kept": None if last is None or not last.get("counted") else last.get("kept"),
              "the_cell_stands_turned_over_at_the_end": stands,
              "the_first_bit_of_the_gap": reads_of(first_k), "the_bit_that_reads_one": reads_of(one_k),
              "bits_not_back": [k for k in order if back.get(k, {}).get("the_bit", {}).get("read_after") not in (None, stored_of(k))],
              "bits_whose_write_is_not_counted": [k for k in order if k in asked and not asked[k].get("counted")],
              "every_reading_of_the_design_agrees_with_the_frames": None if p is None or not whole else not unlike,
              "the_cell_reads_other_than_stored_in_each_state": [of[k]["the_cell_reads_other_than_stored"] if k in of else None for k in range(n_states)],
              "bits_other_than_stored_beside_the_cell_in_each_state": [of[k]["bits_other_than_stored_beside_the_cell"] if k in of else None for k in range(n_states)]}
    said = R.said_beforehand(p) if p else None
    every = bool(p) and whole and len(asked) == len(back) == len(p["gap"]) and last is not None
    if whole and p is not None and not every:
        bad(f"{len(asked)} of the {len(p['gap'])} bits of the gap have the readings of their write that asked, {len(back)} of the write that sent back")
    counted_all = every and not answer["bits_whose_write_is_not_counted"] and bool(last.get("counted"))
    ones = [b_["number"] for b_ in p["gap"] if b_["reads"] == 1] if p else []
    out["table"] = rows
    out["bits"] = bits
    out["search"] = dict(answer, name=f"BRAM.{R.STEP}", side=R.SIDES[side], bits_of_the_gap=len(gap), bits_asked=len(asked), bits_sent_back=len(back),
                         writes_with_their_readings=sum(1 for row in rows if "read_after" in row.get("the_bit", {})), writes_planned=p["writes"] if p else None,
                         every_bit_asked_and_counted=counted_all,
                         bits_that_keep_what_they_are_sent=[x["bit_of_the_gap"] for x in bits if x.get("keeps_what_it_is_sent")],
                         bits_that_show_in_the_frame_after=[x["bit_of_the_gap"] for x in bits if x.get("shows_in_the_frame_after")],
                         writes_after_which_the_design_does_not_agree_with_the_frames=[row["write"] for row in rows if row.get("the_design_agrees") is False][:64],
                         the_design_s_readings_unlike_the_frames=unlike[:64], said_beforehand=said, as_said=bool(every and answer == said),
                         # the answer as the step's chain sets a side down in its product (host/bramr_chain.py, close): a place only where every bit was
                         # asked and counted and one alone lets the cell keep its write
                         as_a_side_of_the_search_s_product={"place": kept_with[0] if counted_all and len(kept_with) == 1 else None, "kept_with": kept_with,
                                                            "bits_of_the_gap": len(gap), "bits_of_the_gap_that_read_one": ones,
                                                            "the_cell_stands_turned_over_at_the_end": stands})
    out["run"] = {"step": f"BRAM.{R.STEP}", "kind": R.kind_of(side), "run": side, "side": R.SIDES[side], "content": st.CONTENT[st.SEARCH],
                  "states": [s["name"] for s in p["states"]] if p else None, "went_through": whole,
                  "written": [{"address": f"{far:#010x}", "address_after": f"{after:#010x}"}] if p else [], "writes": p["writes"] if p else None,
                  "what_it_cannot_show": "what any bit of the gap is; how far a bit reaches beyond the frame written and the frame after, but at the three points where the column is read; "
                                         "anything of two bits of the gap sent other together; whether a cell keeps a write, or the design can write a memory, while a bit stands other "
                                         "than it read, but for the one write that asks it; whether the second frame of a stream is written; anything of a frame the run does not read"}
    if status != 1:
        code = status & 0xFF
        bad(f"the run did not complete: status {status:#x}"
            + (f" ({J.WRITE_CODES[code]})" if status & 0xF00 == 0xB00 and code in J.WRITE_CODES else
               f" ({J.MARK_STOP})" if status == 0xB00 | J.C_W_MARK else
               f" ({J.PL_CODES[code]})" if status & 0xF00 == 0xA00 and code in J.PL_CODES else ""))
    if anomalies and status == 1:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge(words: list[int], known: dict | None, planned: list[int], side: int) -> dict:
    if isinstance(known, dict) and isinstance(known.get("census"), dict):       # as host/bramp_judge.py's judge_run has it: the reads are of block type 1
        known = dict(known, census=dict(known["census"], block_type_read=st.BLOCK_TYPE))
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=lambda c: rest(c, side))


class Layout(bramp_judge.Layout):
    """What the run script asks of the judge of a set: the form of a result, and the judging. A set is one run."""

    def __init__(self, side: int) -> None:
        super().__init__(st.SEARCH, side)                 # what a result is held to is what the search's is: its table, the frames stored with its content, the registers
        self.step, self.side, self.KIND = R.STEP, side, R.kind_of(side)
        self.LOG_ACCESSES = LOG_ACCESSES
        self.HDR = 64 + 16 + 2 * LOG_ACCESSES
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // J.REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge(words, known, planned, self.side)


SETS = {name: Layout(side) for name, side in R.SETS.items()}


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[2] not in SETS:
        print(__doc__); return 2
    import s1a_run
    try:
        words = J.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    verdict = SETS[argv[2]].judge(words, s1a_run.known_for(argv[2]), s1a_run.planned_words(s1a_run.set_of(argv[2])))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
