#!/usr/bin/env python3
"""Judge the result of a run of BRAM.6 to BRAM.10 — docs/bram_plan.md, sections 23 to 25.

    bramb_judge.py <result.bin> <set>         a set of host/bramb_states.py: bram_6_0, bram_7_03, ...

host/bram_judge.py made again for the design bram_b. A run of these steps is a run of stage 9 with several states, and
everything a run of that stage is held to whatever its states are is judged by the judge of S2.3 (s2_3_judge.judge,
which this one calls). The census is given to that judge with the block type the run's list reads: 1, and 0 for the one
run of BRAM.9 that reads no column of block RAM.

What is judged here is the design's side, from the log:

  * Every reading of the list is held to what the plan says of it (bramb_states.accesses, `wanted`): before the frames
    of a state and after them, through port A and through port B, the signature of all memories, that no word differs
    from what the state has in them, that the known number differs from another content, the words asked one by one,
    and what the design says of its outputs. The list has no entry the prober compares.
  * **A memory that is not what it was after its frames were read is said as that**, state by state, and the verdict
    is FAIL all the same: nothing is built on such a run.
  * **An output that moved while no memory was enabled is told and fails nothing.** With this design it is told half by
    half and port by port, and the log is told entry by entry: `outputs` of a state has it. What is held is that the
    record agrees with itself — the log holds the first 64 of the events and no more, an entry it does not hold reads
    zero, an entry names a half the design has and a port whose bit of the record is set, the state's one bit says
    what the record says. A record that does not is a fault of the design or of a program, and fails the run.
  * The memories in use (BRAM.9s): what the design's own reads found is recorded and held to nothing but that the sweep
    was going and made a whole pass, and that every word it found unlike is an event.
  * Both lists and the word of what the run may write are held to the plan of the run.

There is no finding of a place in a run. What the frames held is taken from the stored result by `frames`
(host/bram_judge.py: the form of a result is the stage's, not a design's).

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramb_states as st  # noqa: E402
from bram_judge import SEU_ERR, frames  # noqa: E402,F401
import s2_3_judge  # noqa: E402
import s2_3_states as st9  # noqa: E402
from s2_3_judge import CTL0_BITS, ERR_MASK, FRAME, PCFG_DONE, PL_BASE, PL_CODES, REC, STAGE  # noqa: E402,F401


def record_problems(its: dict, raw: dict, state_word: int | None, s: dict, n_halves: int) -> list[str]:
    """Where the record of a state does not agree with itself; and `its["log"]` is filled with the entries the log
    holds, each as it reads. `raw`: the words of every entry asked, by entry and by the word's name."""
    out: list[str] = []
    events, logged = its["events"], its["logged"]
    if events is None or logged is None or len(raw) != st.LOG or any(set(e) != {"count", "what", "value"} for e in raw.values()):
        return ["the record was not read whole"]
    if logged != min(events, st.LOG):
        out.append(f"the log says it holds {logged} entries of {events} events")
    for k in sorted(raw):
        e = raw[k]
        if k >= logged:
            if e["count"] or e["what"] or e["value"]:
                out.append(f"entry {k} of the log, which it does not hold, does not read zero")
            continue
        what, value = e["what"], e["value"]
        entry = {"entry": k, "counter": f"{e['count']:#010x}", "found_by_the_sweep": bool(what >> 31), "port_a": bool(what >> 29 & 1), "port_b": bool(what >> 30 & 1),
                 "half": what >> 10 & 127, "address": what & 1023, "shown_a": f"{value & 0x3FFFF:#07x}", "shown_b": f"{value >> 18 & 0x1FF:#05x}"}
        its["log"].append(entry)
        if what & 0x1FFE0000 or value >> 27 or entry["half"] >= n_halves:
            out.append(f"entry {k} of the log is no entry: {what:#010x}, {value:#010x}")
        elif s["in_use"]:
            if not entry["found_by_the_sweep"] or entry["port_a"] or entry["port_b"] or value >> 18:
                out.append(f"entry {k} of the log is not of a word the sweep found unlike, and the memories were in use")
        elif entry["found_by_the_sweep"] or not (entry["port_a"] or entry["port_b"]) or entry["address"]:
            out.append(f"entry {k} of the log is not of an output that moved, and no memory was in use")
        elif (entry["port_a"] and entry["half"] not in its["moved_a"]) or (entry["port_b"] and entry["half"] not in its["moved_b"]):
            out.append(f"entry {k} of the log is of half {entry['half']}, and the record does not say that it moved")
    if any(h >= n_halves for h in its["moved_a"] + its["moved_b"]):
        out.append("the record names a half the design has not")
    if s["in_use"]:
        if its["moved_a"] or its["moved_b"]:
            out.append("the record says an output moved while the memories were in use")
        if events != s.get("the_sweep_found_unlike"):
            out.append(f"{events} events, and the sweep found {s.get('the_sweep_found_unlike')} words unlike: every such word is an event, and nothing else is")
    else:
        said = bool(its["moved_a"] or its["moved_b"])
        if state_word is not None and bool(state_word & st.MOVED) != said:
            out.append("the state says an output moved and the record names no half, or the record names one and the state does not say so")
        if bool(events) != said:
            out.append(f"{events} events, and the record names {'a' if said else 'no'} half whose output moved")
    return out


def design_side(c: dict) -> dict:
    """The rest of the judging, given what the stage's judge found (s2_3_judge.judge, `rest`)."""
    out, known, par, log, recs = c["out"], c["known"], c["par"], c["log"], c["recs"]
    status, anomalies, plb, reads, entries = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"]
    passes_made, n_states, n_list = c["passes_made"], c["n_states"], c["n_list"]
    bad = out["problems"].append

    # ---- which run this is, and both lists held to what the plan makes for it
    kind = (known or {}).get("bram_run")
    run: dict = {"kind": kind, "step": None, "index": None, "part": None, "states": []}
    p = None
    if not known or "census" not in known:
        bad("the census was not given: the lists cannot be held to the plan of the run")
    elif kind not in st.KINDS:
        bad(f"which run of the stage this is, is not said ({kind!r})")
    else:
        of, run["index"] = st.KINDS[kind]
        run["step"] = st.STEP_OF[of]
        try:
            p = st.plan(kind, None, known, known["census"], known.get("candidates"))
        except (ValueError, KeyError, TypeError) as e:
            bad(f"no plan can be made for the run: {e}")
    if p is not None:
        run["states"] = [s["name"] for s in p["states"]]
        run["part"] = p["part"]
        if reads != p["reads"]:
            bad("the list of reads is not the one the plan makes for this run")
        if entries != [(k, addr - PL_BASE if k != st.A_MARK else 0, value) for k, addr, value in p["entries"]]:
            bad("the list of accesses is not the one the plan makes for this run"); p = None
        # With the plan's list the stage's judge has held the rest to it already: how many states the run has is how
        # many the list marks, and what the run may write is what the list writes.
    out["run"] = run

    # ---- what the design said of itself, from the log and only as far as it goes
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": PL_CODES.get(plb[2], "unknown")}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    memory: dict = {"states": [], "left_alone_by_the_reads": None, "in_use": None}
    if p is not None:
        states = [{"name": s["name"], "content": s["content"], "in_use": s["in_use"], "words_written": len(s["puts"]),
                   "before": {"held": True, "unlike": []}, "after": {"held": True, "unlike": []},
                   "outputs": {"events": None, "moved_a": [], "moved_b": [], "logged": None, "log": []}, "_log": {}} for s in p["states"]]
        die: dict = {}
        for at, (h, (where, value)) in enumerate(zip(p["held"], log[1:]), 1):
            if h is None:
                continue                                              # a write: the stage's judge held it to the list
            s, side = states[h["state"]], ("before", "after")[h["side"]]
            what, wanted = h["what"], h["wanted"]
            if what == "the counter":
                s.setdefault("counter", []).append(f"{value:#010x}")
            elif what.startswith("the die's number"):
                die[what.rsplit(", ", 1)[1]] = value
            elif what == "the passes of the sweep":
                s["passes_of_the_sweep"] = value
            elif what == "the words the sweep found unlike":
                s["the_sweep_found_unlike"] = value
            elif what == "the signature of the sweep's last pass":
                s["signature_of_the_last_pass"] = f"{value:#010x}"
                s["the_last_pass_is_the_content"] = value == st.signature(known, s["content"])
            elif what == "the state" and wanted is None:
                s["state_after_the_sweep"] = value
            elif what == "the events" and side == "after":
                s["outputs"]["events"] = value
            elif what.startswith("the halves whose port"):
                s["outputs"]["moved_" + h["port"].lower()] += [h["first"] + b for b in range(32) if value >> b & 1]
            elif what == "the entries of the log":
                s["outputs"]["logged"] = value
            elif what == "an entry of the log":
                s["_log"].setdefault(h["entry"], {})[h["word"]] = value
            if what == "the state" and side == "after" and wanted is not None:
                s["_state"] = value
            if "moved" in h:                                          # told: whether this reading says that an output moved, and nothing else
                s.setdefault("an_output_moved", {})[what] = value == h["moved"]
                if value == h["moved"]:
                    continue
            if wanted is None or value == wanted:
                continue
            said = (f"state {s['name']}, {side} the frames, PL access {at}: {what}"
                    + (f" (half {h['half']}, address {h['address']})" if "half" in h else "") + f" reads {value:#x}; the plan has {wanted:#x}")
            s[side]["held"] = False
            s[side]["unlike"].append({"access": at, "what": what, "read": f"{value:#x}", "wanted": f"{wanted:#x}", **({k: h[k] for k in ("half", "address", "bit") if k in h})})
            if s["in_use"] and side == "after":
                continue                                              # the memories in use: a result, whichever it is; it is in `memory`
            bad(said)
        whole = len(log) == 1 + len(p["held"])
        n_halves = len(known["ram"]["halves"])
        for s in states:
            its, raw, state_word = s["outputs"], s.pop("_log"), s.pop("_state", None)
            if whole:                                                 # the record held to itself: what does not agree is no answer of the device
                for why in record_problems(its, raw, state_word, s, n_halves):
                    bad(f"state {s['name']}: {why}")
            c2 = s.get("counter", [])
            if whole and (len(c2) != 2 or c2[0] == c2[1]):
                bad(f"state {s['name']}: the counter read {c2} before the frames and after them: the design's clock did not go on")
            if whole and s["in_use"]:
                if not s.get("passes_of_the_sweep"):
                    bad(f"state {s['name']}: the sweep made no whole pass while the frames were read: {s.get('passes_of_the_sweep')}")
        if len(die) == 2:
            pl["die"] = f"{die['high'] << 32 | die['low']:#017x}"
        memory["states"] = states
        if whole:
            still = [s for s in states if not s["in_use"]]
            if still:                                                 # a state that held before its frames and not after them says it; else all must have held before
                memory["left_alone_by_the_reads"] = (False if any(s["before"]["held"] and not s["after"]["held"] for s in still)
                                                     else True if all(s["before"]["held"] for s in still) else None)
            if any("an_output_moved" in s for s in states):           # the states in which the design said so, in their order
                memory["an_output_moved_in"] = [s["name"] for s in states if any(s.get("an_output_moved", {}).values())]
            memory["halves_whose_output_moved"] = {s["name"]: {"A": s["outputs"]["moved_a"], "B": s["outputs"]["moved_b"]} for s in states if not s["in_use"]}
            used = [s for s in states if s["in_use"]]
            if used:
                memory["in_use"] = {"passes": sum(s.get("passes_of_the_sweep") or 0 for s in used), "found_unlike": sum(s.get("the_sweep_found_unlike") or 0 for s in used),
                                    "what_the_memories_hold_afterwards_is_the_content": all(s["after"]["held"] for s in used)}
        if memory["left_alone_by_the_reads"] is False:
            bad("a memory is not what it was after its frames were read, and it was before them: that is no fault of a program — it is an answer of the device, "
                "and nothing may be built on this run")
    out["pl"] = pl
    out["memory"] = memory

    # ---- CTL0: the same before and after
    ctl0_seen = c["ctl0_seen"]
    ctl0: dict = {"values": {f"{v:#010x}": where for v, where in sorted(ctl0_seen.items())}}
    if len(ctl0_seen) != 1:
        bad("CTL0 does not have one value before and after: " + (", ".join(f"{v:#010x} in record(s) {where}" for v, where in sorted(ctl0_seen.items())) or "it was not read"))
    else:
        v = next(iter(ctl0_seen))
        ctl0["value"] = f"{v:#010x}"
        ctl0["bits_set"] = [f"{b} {CTL0_BITS.get(b, 'not in table 5-27')}" for b in range(31, -1, -1) if v >> b & 1]
    out["registers"] = {"CTL0": ctl0}

    whole = status == 1 and passes_made == n_states and len(recs) == 4 + n_states * n_list and all(r["code"] == 0 for r in recs)
    out["frames_read"] = n_states * sum(n for _, n in reads) if whole else 0
    if status != 1:
        bad(f"the run did not complete: status {status:#x}" + (f" ({PL_CODES[status & 0xFF]})" if status & 0xF00 == 0xA00 and status & 0xFF in PL_CODES else ""))
    if anomalies:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    """`planned`: the 32 words of the parameter block, after them the words of the list of reads, after them the words
    of the list of accesses. `known`: the design's description, under "bram_run" which run it is (a kind of
    bramb_states), under "census" the census and, for a run over the candidates, under "candidates" what BRAM.6 found —
    for a run of BRAM.10 the file of its words."""
    if known and "census" in known:                                   # which block type the list of this run reads: said to the judge of the stage
        known = dict(known, census=dict(known["census"], block_type_read=st.block_type_of(known.get("bram_run"))))
    return s2_3_judge.judge(words, known, planned, rest=design_side)


class Layout:
    """What the run script asks of the judge of a set: the form of a result, and the judging. A set is one run."""
    STAGE, REC, PCFG_DONE, ERR_MASK = STAGE, REC, PCFG_DONE, ERR_MASK

    def __init__(self, step: int, index: int) -> None:
        self.step, self.index, self.KIND = step, index, st.kind_of(step, index)
        self.HDR, self.MAX_RECORDS = st.HDR[step], 4 + st.STATES_A_RUN[step] * st.READS_A_LIST[step]

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        if known is not None and known.get("bram_run") != self.KIND:
            known = dict(known, bram_run=None)                        # what is known is of another run: no plan is made from it
        return judge(words, known, planned)


SETS = {name: Layout(step, index) for name, (step, index) in st.SETS.items()}


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[2] not in SETS:
        print(__doc__); return 2
    import s1a_run
    stage = argv[2]
    try:
        exp = s1a_run.with_plan(stage, json.loads(s1a_run.STAGES[stage]["expected"].read_text()), None)
    except ValueError as e:
        print(f"no plan for that run: {e}"); return 2
    words = s2_3_judge.load(Path(argv[1]))
    if words is None:
        print("the result is not a whole number of words"); return 2
    verdict = SETS[stage].judge(words, s1a_run.known_for(stage), s1a_run.planned_words(exp))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
