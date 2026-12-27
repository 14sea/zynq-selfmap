#!/usr/bin/env python3
"""BRAM.16, BRAM.17 and BRAM.14, the write side of block RAM made again: the judge of a run — docs/bram_plan.md,
sections 48 and 53.

    bramp_judge.py <result.bin> <set>          judges a stored result as that set (bram_16_0, bram_17_0, bram_14p_00, ...)

A run is stage 10, and what the stage holds a run to is host/s4_judge.py's, with the write block in its third form: a
write's stream is reading B with the planned flip and with the bits its entry names in places of the third kind as the
other value.

**BRAM.17 and BRAM.14** are runs of BRAM.13 and BRAM.14 as BRAM.11 built them, each write with the place of its
memory. They are judged by host/bramw_judge.py, every point of it, against the plan made again with the places
(host/bramp_states.py): the lists the same, the write block the step's own. What the search found is given to the
judge, not worked out here.

**BRAM.16, the search.** A cell that does not keep its write is an answer here, and so the prober compares nothing
after the first write. The judge takes the answer of every write from the frames and holds the design to it:

  1. The lists and the write block are the step's own, made again here from the design's record, the census, the table
     of BRAM.7 and the frames the read side stored.
  2. Before the first write: every reading of the design, and every frame, is what the content and the read side say.
  3. At each write: readings A and B are alike (the stage holds that); reading A is what reading C of the write before
     left — for the first write, what the read side stored — in both frames, every bit. So nothing moved between two
     writes. **The cell kept its write** if its bit in reading C is the other value than in reading B. The bit of the
     gap that was sent other is set down as it reads before and after.
  4. The design, after each write: the cell's word through port A and through port B, and how many words its check of
     every word of every memory counts as unlike the content, are what they must be with the cell as the frames then
     have it — turned over from the content, or not. A reading that says otherwise fails the run.
  5. After the last write: every frame the run reads is what the read side stored, but for the cell where it stands
     turned over and for bits of the gap that read other than they did — those are listed, and fail nothing.
  6. The answer: the numbers of the bits of the gap with which a cell kept its write, and the lowest of them, which is
     the place of a memory on that side. For the low side it is held to what was said beforehand (section 48.2): one
     bit and no other, the one that reads one. A run in which it is otherwise is not failed for it: the chain does
     not go on.
  7. The five registers, the words a write is held to, every status word and the edges of INIT: as
     host/bramw_judge.py. Of bit 5 nothing is said beforehand; it is held to what the map of the check bits says of
     the frames each record read — a read of the list, or one of the three readings of a write — and it is not to
     show after any other record. Where it is otherwise the run is not failed for it: the chain does not go on.

No database is read and nothing is graded."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramb_states as bs  # noqa: E402
import bramp_states as st  # noqa: E402
import bramw_judge  # noqa: E402
import check_word  # noqa: E402
import s4_judge as J  # noqa: E402
from bramw_judge import COUNTER_STEP_MAX, LISTED  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402
from s4_judge import ERR_MASK, PCFG_DONE, REC, STAGE  # noqa: E402
from s5_5_judge import bits_between, with_bits  # noqa: E402

FRAME = J.FRAME
LOG_ACCESSES = {(st.SEARCH, 0): 1081, (st.SEARCH, 1): 1081,          # with the stored table; a test holds them
                **{(st.THERE_AND_BACK, k): bramw_judge.LOG_ACCESSES[13, k] for k in range(st.RUNS[st.THERE_AND_BACK])},
                **{(st.SAMPLE, k): bramw_judge.LOG_ACCESSES[14, k] for k in range(st.RUNS[st.SAMPLE])}}


class Layout:
    """What the run script asks of the judge of a set: the form of a result, and the judging. A set is one run."""
    STAGE, REC, PCFG_DONE, ERR_MASK = STAGE, REC, PCFG_DONE, ERR_MASK

    def __init__(self, step: int, index: int) -> None:
        self.step, self.index, self.KIND, self.RUN = step, index, st.kind_of(step, index), (step, index)
        self.LOG_ACCESSES = LOG_ACCESSES[step, index]
        self.HDR = 64 + 16 + 2 * self.LOG_ACCESSES
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge_run(words, known, planned, self.step, self.index)


SETS = {name: Layout(step, index) for name, (step, index) in st.SETS.items()}


# ---------------------------------------------------------------------------------------------- BRAM.17 and BRAM.14
def with_the_places(c: dict, s: int, index: int) -> dict:
    """A run of BRAM.17 or BRAM.14: judged as the run of BRAM.11 it makes again, against the plan with the places."""
    known = c["known"] or {}

    def replan(plan: dict) -> dict:
        return st.with_places(plan, s, index, known, known["table"], known["places"])

    out = bramw_judge.step(dict(c, replan=replan), st.OF_BRAM_11[s], index)
    out["run"].update(step=f"BRAM.{s}", kind=st.kind_of(s, index), as_built_for=f"run {index} of BRAM.{st.OF_BRAM_11[s]} (host/bramw_states.py)",
                      each_write_with="the place of its memory: the bit of the gap of its stretch that the search made again (BRAM.18) found for its side, sent other than it reads",
                      the_search_found=known.get("places"))
    return out


# ---------------------------------------------------------------------------------------------- BRAM.16
def cell_bit(frame: list[int], cell: dict) -> int:
    return frame[cell["word"]] >> cell["bit"] & 1


def search(c: dict, index: int) -> dict:
    """What a run of the search is held to beyond the stage, and what it found."""
    out, known, par, log, recs, todo = c["out"], c["known"] or {}, c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["writes"]
    bad = out["problems"].append
    s = st.SEARCH

    # ---- 1. the lists and the block: the step's own
    base = known.get("as_stored")
    if not isinstance(base, dict) or not base.get("frames") or base.get("content") != st.CONTENT[s]:
        base = None
        bad(f"the frames the read side stored with the memories holding {st.CONTENT[s]} were not given: neither the plan nor any frame can be held to them")
    plan = None
    if not all(k in known for k in ("registers", "ram", "census", "table")):
        bad("the design's record, the census, or the table of BRAM.7 was not given: the run cannot be held to the step's plan")
    elif base is not None:
        try:
            plan = st.plan_of(s, index, known, known["census"], known["table"], frames=base["frames"])
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
            bad(f"the plan of the step cannot be made from what was given: {type(e).__name__}: {e}")
    check = None
    try:
        check = check_word.Check(known["check_word"])
    except (ValueError, KeyError, TypeError):
        bad("the map of the check bits was not given: nothing can be said of bit 5")
    whole = False
    if plan is not None:
        if reads != plan["reads"]:
            bad("the list of reads is not the one the step has for this run")
        if entries != [(k_, a - PL_BASE if k_ != st.A_MARK else 0, v) for k_, a, v in plan["entries"]]:
            bad("the list of accesses is not the one the step has for this run")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != plan["wblk"]:
            bad("the write block is not the one the step has for this run: its address, the cell, the bits of the gap and no other, the writes in the step's order")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the step has {plan['may_write']:#010x}")
        if par[J.P_WRITES] != plan["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the step makes {plan['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == plan["records"] and all(r["code"] == 0 for r in recs))
    cell = plan["cells"][0] if plan else None
    far = cell["address"] if plan else None
    after = plan["write"][0]["next"] if plan else None

    # ---- 3. the writes, from the frames: what each left
    rows: list[dict] = []
    stands = False                                        # whether the cell stands turned over from what the content loads it with
    stood_after: dict[int | None, bool] = {None: False}   # after each write, by its entry; None: before any
    last_c = [list(base["frames"][f]) if base is not None and f in base["frames"] else None for f in (far, after)] if plan else [None, None]
    if plan is not None:
        if whole and (len(writes) != plan["writes"] or any(not w_.get("whole") for w_ in writes)):
            bad(f"the run made {sum(1 for w_ in writes if w_.get('whole'))} whole write(s); the step makes {plan['writes']}")
        for w_ in writes:
            entry = w_["entry"]
            if entry >= len(plan["search"]) or int(w_["address"], 16) != far or w_["flip"] != {"word": cell["word"], "bit": cell["bit"]}:
                bad(f"write {entry} is at {w_['address']} and turns over {w_['flip']}; the step has no such write there"); continue
            t = plan["search"][entry]
            row = {"write": entry, "bit_of_the_gap": t["number"], "word": t["word"], "bit": t["bit"], "the_last_write": t["last"], "records": list(w_["records"]), "whole": bool(w_.get("whole"))}
            got = {}
            for k_, name in zip(w_["records"][:2] + w_["records"][3:4], "ABC"):
                if recs[k_]["own"] == 0 and len(recs[k_]["frames"]) == J.WS_FRAMES:
                    got[name] = recs[k_]["frames"]
            if "A" in got:
                for j, f in enumerate((far, after)):
                    if last_c[j] is None:
                        bad(f"write {entry}: the read side did not store {f:#010x}, and reading A cannot be held to it"); continue
                    differ = bits_between(got["A"][j], last_c[j])
                    if differ:
                        bad(f"write {entry}: reading A (record {w_['records'][0]}) has {f:#010x} other than "
                            + ("the read side stored it" if not rows else "reading C of the write before left it")
                            + f" in {len(differ)} bit(s), word {differ[0][0]} bit {differ[0][1]} the first")
            if "B" in got and "C" in got:
                before, now = cell_bit(got["B"][0], cell), cell_bit(got["C"][0], cell)
                row["the_cell"] = {"read_before": before, "sent": 1 - before, "read_after": now}
                row["kept"] = now != before
                was, then = got["B"][0][t["word"]] >> t["bit"] & 1, got["C"][0][t["word"]] >> t["bit"] & 1
                row["the_bit"] = {"read_before": was, "sent": 1 - was, "read_after": then, "reads_as_sent": then != was}
                row["bits_of_the_gap_that_read_other_after"] = [b["number"] for b in plan["gap"] if (got["B"][0][b["word"]] ^ got["C"][0][b["word"]]) >> b["bit"] & 1]
                row["the_frame_after_as_before"] = got["C"][1] == got["B"][1]
                if before != cell["bit_before"] ^ int(stands):
                    bad(f"write {entry}: the cell's bit reads {before} before it; by the table, the content and the writes before, it is {cell['bit_before'] ^ int(stands)}")
                stands = now != cell["bit_before"]
                last_c = [list(got["C"][0]), list(got["C"][1])]
            elif w_.get("whole"):
                bad(f"write {entry}: its readings are not there to be taken")
            stood_after[entry] = stands
            row["the_cell_then_stands_turned_over"] = stands
            rows.append(row)

    # ---- 2 and 4. the design from its own side: every reading again from the log, held to the frames
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    design_said: dict[int | None, dict] = {}
    if plan is not None:
        made = [(k_, a, v, h) for (k_, a, v), h in zip(plan["entries"], plan["held"]) if k_ != st.A_MARK]
        counter: list[int] = []
        unlike = held_n = stood = 0
        die: dict = {}
        moved = 0
        data = known["ram"]["data_bits"]
        bit, b = cell["bit_of_word"], cell["port_b"]
        for at in range(1, min(len(log), len(made) + 1)):
            k_, a, _, h = made[at - 1]
            if (log[at][0] & ~3, bool(log[at][0] & 1)) != (a, k_ == st.A_WRITE):
                break                                     # the log is not the list from here on: the stage's judge has said so
            if h is None:
                continue
            v, what = log[at][1], h["what"]
            if h["after_write"] is not None and h["after_write"] not in stood_after:
                continue                                  # a reading after a write whose frames are not there: nothing to hold it to
            turned = stood_after[h["after_write"]]         # every reading follows the write it is listed after, and no other write comes before it
            wanted = h["if_turned"] if turned else h["wanted"]
            where = f"state {h['state']}" + (f", after write {h['after_write']}" if h["after_write"] is not None else "")
            if wanted is not None:
                held_n += 1
                if v != wanted:
                    unlike += 1
                    bad(f"PL access {at} ({where}): {what} reads {v:#x}; with the cell {'turned over' if turned else 'as the content has it'}, as the frames have it, it is {wanted:#x}")
            if what == "the counter":
                if counter and v == counter[-1]:
                    stood += 1
                    bad(f"PL access {at}: the counter read {v:#010x} twice running: the design's clock did not go on")
                elif counter and (v - counter[-1]) % 2 ** 32 > COUNTER_STEP_MAX:
                    bad(f"PL access {at}: the counter read {counter[-1]:#010x} and then {v:#010x}, more than {COUNTER_STEP_MAX} on: the design began again, or its clock is not the one it had")
                counter.append(v)
            elif what.startswith("the die's number"):
                die["low" if what.endswith("low") else "high"] = v
            elif what.startswith("the state"):
                moved += int(bool(v & bs.MOVED))
            elif h.get("when") == "after a write" and h["after_write"] is not None:
                d = design_said.setdefault(h["after_write"], {})
                if what == "a word" and bit < data:
                    d["A"] = v >> bit & 1
                elif what == "its parity bits" and bit >= data:
                    d["A"] = v >> (bit - data) & 1
                elif b["shows"] and (what, b["register"]) in (("a word of port B", "DATA"), ("its parity bit", "PARITY")):
                    d["B"] = v >> b["bit"] & 1
                elif what == "the words that differ from the content":
                    d["words_unlike_the_content"] = v
        pl.update(readings_held=held_n, readings_unlike=unlike, die=f"{die['high'] << 32 | die['low']:#017x}" if len(die) == 2 else None, counter_readings=len(counter),
                  counter_stood=stood, counter_largest_step=max(((b_ - a_) % 2 ** 32 for a_, b_ in zip(counter, counter[1:])), default=None), an_output_moved_in=moved)
        for row in rows:
            d = design_said.get(row["write"], {})
            row["the_design_read"] = {"port_a": d.get("A"), "port_b": d.get("B") if b["shows"] else None, "words_unlike_the_content": d.get("words_unlike_the_content")}
    out["pl"] = pl

    # ---- 7. the five registers, and the words the run was given for three of them
    registers = J.registers_of(c["seen"], bad, whole)
    out["registers"] = registers
    under, in_s4_0 = known.get("registers_under_s2a"), known.get("cor1_in_s4_0")
    if not isinstance(under, dict) or any(not isinstance(under.get(name), str) for name in ("IDCODE", "CTL0", "STAT", "COR0")) or not isinstance(in_s4_0, str):
        bad("what the registers read in S3.0 and S4.0 was not given: the words a write is held to cannot be held to anything")
    else:
        held = {"IDCODE": under["IDCODE"], "CTL0": under["CTL0"], "COR1": in_s4_0}
        for name, p, mask in (("IDCODE", J.P_IDCODE, J.ID_MASK), ("CTL0", J.P_CTL0, 0xFFFFFFFF), ("COR1", J.P_COR1, 0xFFFFFFFF)):
            if par[p] != int(held[name], 16) & mask:
                bad(f"the {name} word the run was given is {par[p]:08x}; what was read before is {held[name]}")
            for value in registers[name]["values"]:
                if int(value, 16) != int(held[name], 16):
                    bad(f"{name} reads {value}; it read {held[name]} before")
        if int(in_s4_0, 16) >> 8 & 1 or any(int(value, 16) >> 8 & 1 for value in registers["COR1"]["values"]):
            bad("RBCRC_EN IS SET in COR1: the device reads itself back in the background, and no run that writes is made (docs/s4_plan.md, section 5)")
        out["registers_held_to"] = held
        out["registers_beside_s2a"] = {name: {"under_s2a": under[name], "here": sorted(registers[name]["values"]),
                                              "alike": all(int(v, 16) == int(under[name], 16) for v in registers[name]["values"])} for name in ("STAT", "COR0")}

    # ---- 2 and 5. the frames of the two states
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    frames: dict = {"states_read": len(by_state), "frames_a_state": sum(m for _, m in reads), "bits_other": 0, "other_than_they_must_be": [], "bits_of_the_gap_that_read_other": []}
    if base is not None and plan is not None:
        frames["held_to"] = {"content": base["content"], "frames_stored": len(base["frames"]), "from": base["from"]}
        gap = {(b_["word"], b_["bit"]): b_["number"] for b_ in plan["gap"]}
        for k in sorted(by_state):
            for f, frame in sorted(by_state[k].items()):
                if f not in base["frames"]:
                    bad(f"state {k}: the read side did not store {f:#010x}"); continue
                want = [(cell["word"], cell["bit"])] if k == 1 and stands and f == far else []
                bits = bits_between(frame, with_bits(base["frames"][f], want))
                of_the_gap = [x for x in bits if k == 1 and f == far and x in gap]
                frames["bits_of_the_gap_that_read_other"] += [gap[x] for x in of_the_gap]
                other = [x for x in bits if x not in of_the_gap]
                if other:
                    frames["bits_other"] += len(other)
                    if len(frames["other_than_they_must_be"]) < LISTED:
                        frames["other_than_they_must_be"].append({"state": k, "frame": f"{f:#010x}", "bits": len(other), "listed": [{"word": w_, "bit": b_} for w_, b_ in other[:8]]})
                    bad(f"state {k}: the frame {f:#010x} differs in {len(other)} bit(s) from what it must be — what the read side stored"
                        + (", the cell as the writes left it, and the bits of the gap aside" if k == 1 else ""))
            if set(by_state[k]) != {f + j for f, m in reads for j in range(m)} and whole:
                bad(f"state {k}: the frames read are not those of the list")
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")
    out["frames"] = frames

    # ---- 4. the design held to the frames, write by write; 6. the answer
    for row in rows:
        d = row.get("the_design_read") or {}
        if "kept" not in row:
            continue
        turned_now = row["the_cell_then_stands_turned_over"]
        row["the_design_agrees"] = (d.get("port_a") == cell["loaded"] ^ int(turned_now) and (d.get("port_b") is None or d["port_b"] == cell["loaded"] ^ int(turned_now))
                                    and d.get("words_unlike_the_content") == int(turned_now))
    searched = [row for row in rows if not row["the_last_write"] and "kept" in row]
    kept_with = sorted(row["bit_of_the_gap"] for row in searched if row["kept"])
    last = next((row for row in rows if row["the_last_write"]), None)
    ones = [b_["number"] for b_ in plan["gap"] if b_["reads"] == 1] if plan else []
    answer: dict = {"side": st.SIDES[index], "bits_of_the_gap": len(plan["gap"]) if plan else None, "writes_that_asked_a_bit": len(searched), "kept_with": kept_with,
                    "place": kept_with[0] if kept_with else None, "bits_of_the_gap_that_read_one": ones,
                    "the_last_write_kept": None if last is None else last.get("kept"), "the_cell_stands_turned_over_at_the_end": stands,
                    "bits_of_the_gap_that_read_other_after_a_write": sorted({k for row in rows for k in row.get("bits_of_the_gap_that_read_other_after", [])}),
                    "every_reading_of_the_design_agrees": bool(rows) and all(row.get("the_design_agrees") for row in rows)}
    complete = bool(plan) and whole and len(searched) == len(plan["gap"])
    if index == 0:                                        # said beforehand (section 48.2): one bit and no other, the one that reads one; and the last write puts the cell back
        answer["said_beforehand"] = {"kept_with": ones if len(ones) == 1 else None, "the_last_write_kept": True, "the_cell_stands_turned_over_at_the_end": False}
        answer["as_said"] = bool(complete and len(ones) == 1 and kept_with == ones and last is not None and last.get("kept") and not stands)
    else:
        answer["said_beforehand"] = None                  # nothing: no cell of such a memory has been written
        answer["as_said"] = None
    if whole and plan is not None and len(searched) != len(plan["gap"]):
        bad(f"{len(searched)} of the {len(plan['gap'])} bits of the gap have their write's readings")
    out["table"] = rows
    out["search"] = answer

    # ---- 7. the status words: an edge of INIT
    stood_before = c["status_words"][0][2] & J.INIT_EDGES
    edges = [(i, what, sts) for i, what, sts in c["status_words"] if sts & J.INIT_EDGES & ~stood_before]
    out["init_edges"] = [{"record": i, "where": what, "int_sts": f"{sts:08x}"} for i, what, sts in edges[:LISTED]]
    out["init_edges_before_the_run"] = f"{stood_before:#x}"
    if stood_before:
        bad(f"INT_STS before the run ({c['status_words'][0][2]:08x}) already records an edge of INIT (bits {stood_before:#x}): an edge after a write cannot be seen in it")
    if edges:
        bad(f"an edge of INIT is recorded in INT_STS ({edges[0][2]:08x}, {edges[0][1]}, record {edges[0][0]}) that was not there before the run")

    # ---- 7. bit 5: nothing said beforehand; held to what the map of the check bits says of the frames each record read
    # — the reads of the list and the three readings of each write. After any other record, the transfer of a write among them, it is not to show
    shown = out["bit_5"]["shown_after_records"]
    reading = {r["i"] for r in recs if r["kind"] == 0 and r["op"] < 0x100} | {k_ for w_ in writes for k_ in w_["records"][:2] + w_["records"][3:4]}
    by_read = {i: check.raises(recs[i]["frames"]) for i in sorted(reading) if i < len(recs) and recs[i]["own"] == 0 and recs[i]["frames"]} if check is not None else {}
    out["bit_5"]["by_the_frames_read"] = {"records": len(by_read), "not_as_they_say": [i for i, says in by_read.items() if says is not None and says != (i in shown)],
                                          "nothing_said_of": [i for i, says in by_read.items() if says is None]}
    out["bit_5"]["shown_after_a_record_that_read_no_frame"] = sorted(set(shown) - set(by_read)) if check is not None else []
    out["bit_5"]["as_the_frames_read_say"] = (bool(by_read) and not out["bit_5"]["by_the_frames_read"]["not_as_they_say"] and not out["bit_5"]["shown_after_a_record_that_read_no_frame"]
                                              and not out["bit_5"]["still_set_after_clearing"] and out["bit_5"]["cleared_after_records"] == shown)

    out["run"] = {"step": "BRAM.16", "kind": st.kind_of(s, index), "run": index, "side": st.SIDES[index], "content": st.CONTENT[s], "states": [x["name"] for x in plan["states"]] if plan else None,
                  "went_through": whole, "written": [{"address": f"{far:#010x}", "address_after": f"{after:#010x}"}] if plan else [], "writes": plan["writes"] if plan else None,
                  "cell": None if cell is None else {"name": cell["name"], "index": cell["index"], "bit_of_word": cell["bit_of_word"], "holds": cell["loaded"],
                                                     "address": f"{cell['address']:#010x}/{cell['word']}/{cell['bit']}", "inverted": cell["inverted"]},
                  "lines": len(rows), "lines_that_hold": sum(1 for row in rows if row.get("the_design_agrees") and row.get("whole")),
                  "what_it_cannot_show": "what any bit of the gap is; anything of two of them sent other than they read together; anything of a cell that was not turned over, "
                                         "but that the design's check of every word found it as the content has it; anything of a frame the run does not read"}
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


def judge_run(words: list[int], known: dict | None, planned: list[int], s: int, index: int) -> dict:
    if isinstance(known, dict) and isinstance(known.get("census"), dict):       # the reads are of block type 1, and the stage's judge holds the list to that
        known = dict(known, census=dict(known["census"], block_type_read=st.BLOCK_TYPE))
    rest = (lambda c: search(c, index)) if s == st.SEARCH else (lambda c: with_the_places(c, s, index))
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=rest)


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
