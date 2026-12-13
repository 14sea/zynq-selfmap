#!/usr/bin/env python3
"""Judge the result of the run on the second frame (S4.4e, round 2) on the host — docs/s4_plan.md, sections 68 and 69.

    s4_4es_judge.py <result.bin>       judge the result; prints the verdict as JSON

The run is one of stage 10, and everything the stage's judge holds of a result it holds of this one (host/s4_judge.py,
`judge`): the sizes, the parameters echoed, the gates, every record from its raw words, the log walked against the
list, every write — the stream made again from reading B and the write list, A against B, C against what was sent in
every bit the write does not name, STAT — and what all that implies for the header.

Then the step, which is this file. The run makes four writes under s2a with the RAM as loaded (host/s4_4es_states.py):
writes 0 and 1 send a stream whose **second** frame has one cell of the RAM turned over; writes 2 and 3 turn the same
cell over and back as the **first** frame of their stream, which is what S4.3 did with every cell.

**Held, whatever the run shows at writes 0 and 1:**

  1. The lists and the block are the step's own, made again here from the design's record, the census and what S2.3
     and S2.4 stored.
  2. The base: before any write the design reads every cell of the RAM as loaded; the frames of the first state are
     what S2.3 stored for the RAM all zero; at write 0 the bit at the cell's place, as reading B has it, is what the
     map says a cell that holds zero reads.
  3. The design from the log, as far as nothing is asked of it: the shift registers as loaded, no write of the RAM by
     user logic and no shift, the counter going on.
  4. **Writes 2 and 3 as S4.3 holds a write of a cell**: before write 2 the cell's bit is as loaded; after it the
     design reads that cell otherwise than loaded and no other, and the frames differ from the first state's in that
     bit and in no other; after write 3 all is as in the first state.
  5. The run ends as it began: after the last write every cell reads as loaded and every frame is the first state's.
  6. The five registers before and after, the words the run was given for three of them, the edges of INIT.

**The question, answered from the raw words and held to neither answer** (section 68):

  * `not_written` — at writes 0 and 1 reading C has the second frame as reading B had it: other than sent in the
    one bit turned over and in no other; the design reads every cell as loaded after each; the frames read after
    each are the first state's. **This is what was said beforehand.**
  * `written` — at write 0 reading C is what was sent, the design reads that cell otherwise than loaded and no
    other, and the frames read after it differ from the first state's in that one bit; at write 1 reading C is what
    was sent again, and after it all is as in the first state.
  * anything else is `neither`: what was seen at each of the two writes is set down as it is, and the run does not
    pass — it is a run to be read, not a run that went as either answer has it.

**Bit 5 of the status, by what each record delivered** (section 68; S4.3's rule, section 31): raised after a record
that delivered a frame with places of the shift registers — which are as loaded here, nothing being shifted — or a
frame that is other than the first state read it; quiet after every other. So what is said follows what the run
showed, and the verdict says whether the bit showed so (`bit_5_as_said`); a run in which it did not is not failed
for that.

No database is read and nothing is graded. Nothing here is general knowledge of the device family: that the last
frame of a stream is not written is what section 2 has as such knowledge, it is what was said beforehand, and no
line of this file leans on it."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_4es_states as sts  # noqa: E402
import s4_judge as J  # noqa: E402
from s4_3_judge import bits_between  # noqa: E402
from s4_judge import ERR_MASK, FRAME, PCFG_DONE, REC, STAGE  # noqa: E402,F401
from s2_judge import PL_BASE  # noqa: E402

# How many accesses the log has room for — the prober's own first, then every access of the run's list. Written here
# and not worked out when this module is loaded, as in every judge of a set; a test holds it to the plan for the
# stored maps (tests/test_s4_4es_host.py).
LOG_ACCESSES = 2731
KIND, RUN = "the second frame", 0
HDR = 64 + 16 + 2 * LOG_ACCESSES
MAX_RECORDS = (J.RESULT_MAX_WORDS - HDR) // REC
BITS_LISTED = J.BITS_LISTED
NEVER = "the run on the second frame"
NOT_WRITTEN, WRITTEN, NEITHER = "not_written", "written", "neither"
SAID = NOT_WRITTEN                                     # what was said beforehand (section 68)
# The counter's step between two readings: around a state this run reads the 72 frames of S4.2's list, and the runs of
# S4.2 and S4.3 with that list stepped by 3,482,763 at most on the board; the bound is theirs, 2^24.
COUNTER_STEP_MAX = J.COUNTER_STEP_MAX


def step(c: dict) -> dict:
    """What the run is held to beyond the stage, and what is set down of it."""
    out, known, par, log, recs, todo = c["out"], c["known"], c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["writes"]
    bad = out["problems"].append

    # ---- 1. the lists and the block: the step's own, from the design's record, the census and what S2 stored
    plan = None
    try:
        if known and all(k in known for k in ("registers", "census", "ram_map", "srl_map")):
            plan = sts.plan(known, known["census"], known["ram_map"], known["srl_map"])
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
        bad(f"the plan of the step cannot be made from what was given: {type(e).__name__}: {e}")
    whole = False
    if plan is None:
        if not any("the plan of the step" in p for p in out["problems"]):
            bad("the design's record, the census, or what S2.3 and S2.4 stored was not given: the run cannot be held to the step's plan")
    else:
        if reads != plan["reads"]:
            bad("the list of reads is not the one the step has for this run")
        if entries != [(k_, a - PL_BASE if k_ != st.A_MARK else 0, v) for k_, a, v in plan["entries"]]:
            bad("the list of accesses is not the one the step has for this run")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != plan["wblk"]:
            bad("the write block is not the one the step has for this run: two addresses, the cell's bit in the second frame of the first and in the "
                "first frame of the second, the bit named in the two writes that turn it over in a second frame")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the step writes {plan['may_write']:#010x}")
        if par[J.P_WRITES] != plan["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the step makes {plan['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == plan["records"] and all(r["code"] == 0 for r in recs))
    cell = plan["write"]["cell"] if plan is not None else None
    first, after, third = (plan["write"][k] for k in ("first", "after", "third")) if plan is not None else (None, None, None)
    place = (after, cell["word"], cell["bit"]) if plan is not None else None     # the one bit the run turns over: an address, a word, a bit
    loaded = st9.base()

    # ---- 3. the design from its own side: every reading again from the log. Where in the log a write of the schedule
    #         stands, and where the frames of a state are read, by the schedule — nothing from what the list expects.
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    sets: list[dict] = []                                 # every set of readings of the RAM: where it stands, and what was read
    if plan is not None:
        reg = st9.registers(known)
        srl = st9.srl_words(known)
        events: list[tuple[int, str, int]] = []
        at_ = 1
        for item in todo:
            if item[0] == "pl":
                at_ = item[2]
            elif item[0] == "read" and item[4] == 0:
                events.append((at_, "frames", item[3]))
            elif item[0] == "write":
                events.append((at_, "write", item[1]))
            elif item[0] == "pass":
                events.append((at_, "end", item[1]))
        due = writes_before = ended = stood = 0
        frames_read: set[int] = set()
        ram_addr = srl_addr = None
        counter: list[int] = []
        back: list[int] = []
        now: dict | None = None                           # the set of readings being read

        def come_to(k_: int) -> None:
            nonlocal due, writes_before, ended, now
            while due < len(events) and events[due][0] <= k_:
                _, what, n_ = events[due]
                due += 1
                now = None
                if what == "write":
                    writes_before += 1
                elif what == "end":
                    ended += 1
                else:
                    frames_read.add(n_)

        for k_ in range(1, len(log)):
            word, got = log[k_]
            addr, write = word & ~3, bool(word & 1)
            come_to(k_)
            if addr == reg["RAM_ADDR"] and write:
                ram_addr = got
            elif addr == reg["SRL_ADDR"] and write:
                srl_addr = got
            elif addr == reg["RAM_DATA"] and not write:
                if ram_addr is None or ram_addr >= st9.DEPTH:
                    bad(f"PL access {k_}: the RAM read at an address ({ram_addr}) the log has not set")
                else:
                    if now is None:
                        now = {"first_access": k_, "state": ended, "after_the_frames": len(frames_read) > ended, "writes_before": writes_before, "read": {}}
                        sets.append(now)
                    now["read"][ram_addr] = got
            elif addr == reg["SRL_DATA"] and not write:
                if srl_addr is None or srl_addr >= st9.SRL_DEPTH:
                    bad(f"PL access {k_}: the shift registers read at an address ({srl_addr}) the log has not set")
                elif got != srl[srl_addr]:
                    bad(f"PL access {k_}: the shift registers read {got:#x} at address {srl_addr}; the design loads {srl[srl_addr]:#x}, and {NEVER} shifts nothing")
            elif addr == reg["WRITES"] and not write:
                if got:
                    bad(f"PL access {k_}: the design counted {got & 0xFFFF} write(s) of the RAM and {got >> 16} shift(s); {NEVER} makes none of either")
            elif addr == reg["COUNT"] and not write:
                if counter and got == counter[-1]:
                    stood += 1
                    bad(f"PL access {k_}: the counter read {got:#010x} twice running: the design's clock did not go on")
                elif counter and (got - counter[-1]) % 2 ** 32 > COUNTER_STEP_MAX:
                    back.append(k_)
                    bad(f"PL access {k_}: the counter read {counter[-1]:#010x} and then {got:#010x} — "
                        + ("it went back" if got < counter[-1] else f"it went on by {got - counter[-1]}, more than {COUNTER_STEP_MAX}")
                        + ": the design began again, or its clock is not the one it had" + (f" — after {writes_before} write(s)" if writes_before else ""))
                counter.append(got)
            else:
                bad(f"PL access {k_}: {'a write to' if write else 'a read of'} {addr:#010x}, which {NEVER} does not make")
        pl.update(counter_readings=len(counter), counter_stood=stood, counter_not_a_step_at=back,
                  counter_first=f"{counter[0]:#010x}" if counter else None, counter_last=f"{counter[-1]:#010x}" if counter else None,
                  counter_largest_step=max(((b - a) % 2 ** 32 for a, b in zip(counter, counter[1:])), default=None),
                  sets_of_readings_of_the_ram=len(sets))
    out["pl"] = pl

    # ---- what the design read of the RAM, set by set: as loaded everywhere, or which cells not. A set stands after as
    #      many writes as the schedule has before it.
    by_writes: dict[int, list[list[int]]] = {}            # writes before a set -> for each such set, the cells that read otherwise than loaded
    counts: dict[int, list[int]] = {}
    said_sets: list[dict] = []
    for s in sets:
        n_w = s["writes_before"]
        other = [st9.DEPTH * m + a for a in sorted(s["read"]) for m in range(st9.MEMORIES) if (s["read"][a] ^ loaded[a]) >> m & 1]
        above = sorted(a for a, v in s["read"].items() if v >> st9.MEMORIES)
        by_writes.setdefault(n_w, []).append(other)
        counts.setdefault(n_w, []).append(len(s["read"]))
        said_sets.append({"first_access": s["first_access"], "state": s["state"], "after_the_frames": s["after_the_frames"], "writes_before": n_w,
                          "addresses_read": len(s["read"]), "cells_that_read_otherwise_than_loaded": other[:BITS_LISTED], "how_many_read_otherwise": len(other)})
        if above:
            bad(f"PL access {s['first_access']} on: the RAM reads a word with a bit above its four at address(es) {above[:8]}")
        if n_w == 0 and other:                            # 2. the base, by the log
            bad(f"PL access {s['first_access']} on: before any write {len(other)} cell(s) of the RAM read otherwise than loaded; the first is cell {other[0]}")
    out["the_design_read"] = {"sets_of_readings": len(sets), "sets": said_sets}

    def design_after(n_w: int) -> list[int] | None:
        """The cells that read otherwise than loaded after `n_w` writes and before the next: the same in every set of
        readings there, each of all 64 addresses — or None, where that is not so or nothing was read."""
        found = by_writes.get(n_w, [])
        if not found or any(n != st9.DEPTH for n in counts[n_w]) or any(f != found[0] for f in found):
            return None
        return found[0]

    # ---- 6. the five registers, and the words the run was given for three of them
    registers = J.registers_of(c["seen"], bad, whole)
    out["registers"] = registers
    under = known.get("registers_under_s2a") if isinstance(known, dict) else None
    held: dict = {}
    if not isinstance(under, dict) or any(not isinstance(under.get(name), str) for name in ("IDCODE", "CTL0", "STAT", "COR0")):
        bad("what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given: the registers cannot be held to it")
    else:
        for name in ("IDCODE", "CTL0", "STAT", "COR0"):
            got = registers[name].get("value")
            held[name] = under[name]
            if got is not None and int(got, 16) != int(under[name], 16):
                bad(f"{name} reads {got}; under this design S3.0 read {under[name]}")
        if par[J.P_IDCODE] != int(under["IDCODE"], 16) & J.ID_MASK:
            bad(f"the IDCODE word the run was given is {par[J.P_IDCODE]:08x}; what S3.0 read, without its four highest bits, is {int(under['IDCODE'], 16) & J.ID_MASK:08x}")
        if par[J.P_CTL0] != int(under["CTL0"], 16):
            bad(f"the CTL0 word the run was given is {par[J.P_CTL0]:08x}; S3.0 read {under['CTL0']}")
    in_s4_0 = known.get("cor1_in_s4_0") if isinstance(known, dict) else None
    if not isinstance(in_s4_0, str):
        bad("what COR1 read in S4.0 was not given: a run that writes is held to it")
    else:
        if par[J.P_COR1] != int(in_s4_0, 16):
            bad(f"the COR1 word the run was given is {par[J.P_COR1]:08x}; S4.0 read {in_s4_0}")
        if int(in_s4_0, 16) >> 8 & 1:
            bad("COR1 as S4.0 read it has RBCRC_EN set: no run that writes is made under it (docs/s4_plan.md, section 5)")
        for got in registers["COR1"]["values"]:           # every value this run read, also in a run that never came to a write
            if int(got, 16) != int(in_s4_0, 16):
                bad(f"COR1 reads {got}; S4.0 read {in_s4_0}" + (" — RBCRC_EN IS SET: the device reads itself back in the background, and S4 stops (docs/s4_plan.md, section 5)"
                                                                   if int(got, 16) >> 8 & 1 else ""))
        held["COR1"] = in_s4_0
    out["registers_held_to"] = held

    # ---- the frames: every state against the first, bit for bit; and the first against what S2.3 stored for the RAM
    #      all zero, which is the RAM as loaded
    frames: dict = {"states_read": 0, "frames_a_state": sum(m for _, m in reads), "states": []}
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    frames["states_read"] = len(by_state)
    other_than_first: dict[int, list[tuple[int, int, int]]] = {}
    if 0 in by_state:
        for s in sorted(by_state):
            if set(by_state[s]) != set(by_state[0]):
                bad(f"state {s}: the frames read are not those state 0 read")
                continue
            other_than_first[s] = [(far, w, b) for far in sorted(by_state[s]) for w, b in bits_between(by_state[s][far], by_state[0][far])]
            frames["states"].append({"state": s, "name": sts.STATES[s] if s < len(sts.STATES) else None, "frames": len(by_state[s]),
                                     "bits_other_than_in_the_first_state": len(other_than_first[s]),
                                     "listed": [{"frame": f"{far:#010x}", "word": w, "bit": b, "the_bit_turned_over": (far, w, b) == place}
                                                for far, w, b in other_than_first[s][:BITS_LISTED]]})
    base = known.get("frames_of_s2_3_state_0") if isinstance(known, dict) else None
    if not isinstance(base, dict) or not base:
        bad("the frames S2.3's code run stored for its first state were not given: the frames of the first state cannot be held to the RAM as loaded")
    elif plan is not None and 0 in by_state:
        try:
            against = J.against_the_base({0: by_state[0]}, base, known["ram_map"], loaded, first)
        except (ValueError, KeyError, TypeError, IndexError) as e:
            bad(f"the frames cannot be held to S2.3's map of the RAM: {type(e).__name__}: {e}")
        else:
            frames["the_first_state_against_s2_3_s"] = against["said"]
            for p in against["problems"]:
                bad(p)
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")
    out["frames"] = frames

    # ---- the writes: each the one the write list has in its place; the cell's bit in readings A, B and C; reading C
    #      against reading B and against what was sent, in both frames
    by_entry: dict[int, dict] = {}
    for k, w in enumerate(writes):
        due_far, due_flip = plan["write_list"][w["entry"]] if plan is not None and w["entry"] < len(plan["write_list"]) else (None, None)
        if plan is not None and (due_far is None or int(w["address"], 16) != due_far or w["flip"] != {"word": due_flip >> 8, "bit": due_flip & 0xFF}):
            bad(f"write {w['entry']} is at {w['address']} and turns over {w['flip']}; the step has no such write there")
            continue
        by_entry[w["entry"]] = said = {"records": list(w["records"]), "whole": bool(w.get("whole"))}
        if w["flip"] is None or len(w["records"]) < 2 or "b_is_a" not in w:
            continue
        if len(recs[w["records"][0]]["frames"]) != J.WS_FRAMES or len(recs[w["records"][1]]["frames"]) != J.WS_FRAMES:
            continue                                      # a record that says it read no frame: the stage's judge has said so
        j, word, bit = w["flip"]["word"] // FRAME, w["flip"]["word"] % FRAME, w["flip"]["bit"]   # which frame of the stream, and the word of it
        b_frames = recs[w["records"][1]]["frames"]
        said["in"] = "the second frame" if j else "the first frame"
        said["a"] = recs[w["records"][0]]["frames"][j][word] >> bit & 1
        said["b"] = out["writes"][k]["bit_at_the_place_before"] = b_frames[j][word] >> bit & 1
        if len(w["records"]) >= 4 and "c_is_what_was_sent" in w:
            c_frames = recs[w["records"][3]]["frames"]
            said["c"] = out["writes"][k]["bit_at_the_place_after"] = c_frames[j][word] >> bit & 1
            differ = [(f, wd, b_) for f in range(J.WS_FRAMES) for wd, b_ in bits_between(c_frames[f], b_frames[f])]
            out["writes"][k]["bits_in_which_c_is_not_b"] = len(differ)
            said["c_is_b"] = not differ
            said["c_is_b_but_for_the_bit"] = differ == [(j, word, bit)]
            said["c_is_what_was_sent"] = w["c_is_what_was_sent"]
            said["c_not_as_sent"] = w.get("c_differs", [])
    if plan is not None and whole and (len(writes) != plan["writes"] or any(not w.get("whole") for w in writes)):
        bad(f"the run made {sum(1 for w in writes if w.get('whole'))} whole write(s); the step makes {plan['writes']}")

    def seen_after(n_w: int) -> dict:
        """What the run shows after write `n_w - 1` and before the next: the cells the design read otherwise than
        loaded, and the bits of the frames other than in the first state — each None where it was not read."""
        return {"cells_the_design_read_otherwise": design_after(n_w), "bits_of_the_frames_other_than_in_the_first_state":
                [{"frame": f"{far:#010x}", "word": w, "bit": b} for far, w, b in other_than_first[n_w]][:BITS_LISTED] if n_w in other_than_first else None,
                "how_many_bits_of_the_frames": len(other_than_first[n_w]) if n_w in other_than_first else None}

    turned = {"cells_the_design_read_otherwise": [cell["cell"]] if cell else None, "how_many_bits_of_the_frames": 1}
    as_first = {"cells_the_design_read_otherwise": [], "how_many_bits_of_the_frames": 0}

    def is_(seen: dict, want: dict) -> bool:
        return all(seen[k] == v for k, v in want.items()) and (want["how_many_bits_of_the_frames"] == 0 or other_than_first.get(seen["state"]) == [place])

    # ---- 2. the base at write 0; 4. writes 2 and 3 as S4.3 holds a write of a cell; 5. the run ends as it began
    w0, w1, w2, w3 = (by_entry.get(k, {}) for k in range(sts.WRITES))
    after_ = {k: dict(seen_after(k), state=k) for k in range(1, sts.WRITES + 1)}
    if plan is not None:
        if "b" in w0 and w0["b"] != cell["bit_before"]:
            bad(f"write 0: the bit at the cell's place reads {w0['b']} before it; over a cell that holds zero the map says it reads {cell['bit_before']}")
        if w2.get("whole") or w3.get("whole"):
            if w2.get("b") != cell["bit_before"]:
                bad(f"write 2: the bit at the cell's place reads {w2.get('b')} before it; after writes 0 and 1 it is to read as loaded, {cell['bit_before']}")
            if w2.get("whole") and not is_(after_[3], turned):
                bad(f"after write 2 — the cell turned over as the first frame of its stream — the design and the frames are not as S4.3 had them: the design "
                    f"read cell(s) {after_[3]['cells_the_design_read_otherwise']} otherwise than loaded, and {after_[3]['how_many_bits_of_the_frames']} bit(s) of the "
                    f"frames are other than in the first state; it is cell {cell['cell']} alone, and its one bit")
            if w3.get("whole") and w3.get("b") != 1 - cell["bit_before"]:
                bad(f"write 3: the bit at the cell's place reads {w3.get('b')} before it; after write 2 it is to read {1 - cell['bit_before']}")
            if w3.get("whole") and not is_(after_[4], as_first):
                bad(f"after write 3 the run is not as it began: the design read cell(s) {after_[4]['cells_the_design_read_otherwise']} otherwise than loaded, and "
                    f"{after_[4]['how_many_bits_of_the_frames']} bit(s) of the frames are other than in the first state")

    # ---- the question: what writes 0 and 1 show, named
    def c_said(w: dict) -> str | None:
        """Reading C of a write whose flip is in the second frame: `as sent`, `as before` — other than sent in the bit
        turned over and in no other, which is reading B in every bit — or `other`."""
        if "c_is_what_was_sent" not in w:
            return None
        return "as sent" if w["c_is_what_was_sent"] else "as before" if w["c_is_b"] else "other"

    answer = None
    seen = {"write_0": {"reading_c": c_said(w0), **{k: v for k, v in after_[1].items() if k != "state"}},
            "write_1": {"reading_c": c_said(w1), **{k: v for k, v in after_[2].items() if k != "state"}}}
    if plan is not None and w0.get("whole") and w1.get("whole"):
        if c_said(w0) == "as before" and is_(after_[1], as_first) and c_said(w1) == "as before" and w1.get("b") == cell["bit_before"] and is_(after_[2], as_first):
            answer = NOT_WRITTEN
        elif c_said(w0) == "as sent" and is_(after_[1], turned) and c_said(w1) == "as sent" and w1.get("b") == 1 - cell["bit_before"] and is_(after_[2], as_first):
            answer = WRITTEN
        else:
            answer = NEITHER
            bad("writes 0 and 1 show neither of the two answers (docs/s4_plan.md, section 68): reading C was "
                f"{seen['write_0']['reading_c']} and then {seen['write_1']['reading_c']}; the design read cell(s) "
                f"{seen['write_0']['cells_the_design_read_otherwise']} and then {seen['write_1']['cells_the_design_read_otherwise']} otherwise than loaded; "
                f"{seen['write_0']['how_many_bits_of_the_frames']} and then {seen['write_1']['how_many_bits_of_the_frames']} bit(s) of the frames were other than "
                f"in the first state; before write 1 the bit at the cell's place read {w1.get('b')}, and before write 0 {w0.get('b')}")

    # ---- the status words: an edge of INIT, where the header had none before the run
    edges = [(i, what, sts_) for i, what, sts_ in c["status_words"] if sts_ & J.INIT_EDGES & ~c["status_words"][0][2]]
    out["init_edges"] = [{"record": i, "where": what, "int_sts": f"{sts_:08x}"} for i, what, sts_ in edges[:BITS_LISTED]]
    stood_before = c["status_words"][0][2] & J.INIT_EDGES
    out["init_edges_before_the_run"] = f"{stood_before:#x}"
    if stood_before:
        bad(f"INT_STS before the run ({c['status_words'][0][2]:08x}) already records an edge of INIT (bits {stood_before:#x}): the bit stays, "
            "and an edge of that kind after a write cannot be seen in it")
    if edges:
        first_edge = edges[0]
        sent_before = sum(1 for w in writes if w.get("sent") and len(w["records"]) > 2 and w["records"][2] <= first_edge[0])
        bad(f"an edge of INIT is recorded in INT_STS ({first_edge[2]:08x}, {first_edge[1]}, record {first_edge[0]}) that was not there before the run"
            + (f" — after {sent_before} write(s)" if sent_before else ""))

    # ---- bit 5, by what each record delivered: every read of the list and every reading A, B and C. The frames of a
    #      read of the list are at the addresses from the record's own on; the two of a reading A, B or C are at the
    #      address written and at the address the census has after it.
    try:
        srl_frames = set(st.frames_of(known["srl_map"])) if plan is not None else set()
    except (ValueError, KeyError, TypeError, AttributeError):
        srl_frames = set()
    after_of = {first: after, after: third}
    of_a_write = {w["records"][j]: int(w["address"], 16) for w in writes for j in (0, 1, 3) if j < len(w["records"])}
    said_at: list[int] = []
    quiet_at: list[int] = []
    nothing_said_of: list[int] = []
    for rec in recs:
        if rec["kind"] != 0 or rec["n"] == J.NONE:
            continue                                      # the reference frame, a write, a read of a register: of none of these anything is said
        if rec["own"] != 0 or plan is None or 0 not in by_state:
            nothing_said_of.append(rec["i"])
            continue
        if rec["i"] in of_a_write:
            delivered = list(zip((of_a_write[rec["i"]], after_of.get(of_a_write[rec["i"]])), rec["frames"]))
        else:
            delivered = [(rec["far"] + j, frame) for j, frame in enumerate(rec["frames"])]
        if any(far not in by_state[0] for far, _ in delivered):
            nothing_said_of.append(rec["i"])              # a frame the first state did not read: it cannot be said whether it is other
        elif any(far in srl_frames or frame != by_state[0][far] for far, frame in delivered):
            said_at.append(rec["i"])
        else:
            quiet_at.append(rec["i"])
    shown = out["bit_5"]["shown_after_records"]
    out["bit_5"].update(said_to_show_after_records=said_at, said_quiet_after=len(quiet_at), nothing_said_of_records=nothing_said_of,
                        shown_where_it_was_said_quiet=sorted(set(shown) - set(said_at) - set(nothing_said_of)),
                        not_shown_where_it_was_said=sorted(set(said_at) - set(shown)),
                        shown_where_nothing_was_said=sorted(set(shown) & set(nothing_said_of)),
                        as_said=plan is not None and 0 in by_state and not (set(shown) - set(said_at) - set(nothing_said_of)) and not (set(said_at) - set(shown))
                        and not out["bit_5"]["still_set_after_clearing"] and out["bit_5"]["cleared_after_records"] == shown)

    out["run"] = {"step": "S4.4e", "round": 2, "part": KIND, "states": [s["name"] for s in plan["states"]] if plan else None, "went_through": whole,
                  "address": f"{first:#010x}" if plan else None, "address_after": f"{after:#010x}" if plan else None,
                  "address_after_that": f"{third:#010x}" if plan else None,
                  "cell": {k: cell[k] for k in ("cell", "memory", "ram_address", "word", "bit", "inverted")} if plan else None,
                  "said_beforehand": SAID, "the_second_frame_of_a_stream_is": answer, "as_said": None if answer is None else answer == SAID,
                  "seen": seen, "bit_5_as_said": out["bit_5"]["as_said"], "bit_5_said_of_every_record": not nothing_said_of,
                  "what_it_cannot_show": "a second frame in another column, or at a column's edge; a stream of more than two frames; the frames of the shift "
                                         "registers; why (docs/s4_plan.md, section 68)"}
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


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    """Something that is no record at all — what a file that is JSON and holds `true` gives — is nothing known, and the
    verdict says what is missing."""
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=step)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__); return 2
    import s1a_run
    try:
        words = J.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    try:
        known, planned = s1a_run.known_for(sts.SET), s1a_run.planned_words(s1a_run.set_of(sts.SET))
    except (OSError, ValueError) as e:
        print(f"the run's set and what is known for it cannot be had: {e}"); return 2
    verdict = judge(words, known, planned)
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
