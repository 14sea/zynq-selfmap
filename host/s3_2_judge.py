#!/usr/bin/env python3
"""Judge the result of a run of S3.2 — docs/s3_plan.md, section 26.

    s3_2_judge.py <result.bin> <share>       a run of the search: one share of block type 0 in seven states

A run of S3.2 is a run of stage 9, and everything a run of that stage is held to whatever its states are is judged by
the judge of S2.3 (s2_3_judge.judge, which this one calls): the header, the gates, every record from its raw words,
the streams, the status after every read and the clearing of bit 5, the log of accesses against the list, the
schedule and what it implies for the header, the list of reads against the census.

What is judged here:

  * The design's side, from the log and from nothing else, as in S3.1 (s3_1c_judge.the_log): what the probes hold,
    worked out from what was written; every reading of them held to that; the design's counts of loads and pulses;
    the stopped counter the same across every capture and every pass of frames, and running before the stop and after
    it; every capture made after a write of the probes and after a reading of the counter.
  * Which run of the step it is: the share whose reads these are. Both lists and the word of what the run may write
    are held to the plan of that run (s3_2_states.plan).
  * CTL0 the same before the first state and after the last; the reference frame the same first and last.

The finding: every bit of every frame read, by its seven readings — `L` as loaded, and one after each of six
captures, two at each of three levels of the probes (all zero, all one, all zero). A bit is exactly one of:

    untouched      every reading after a capture is `L`
    changed        the six readings after captures are one value, and it is not `L`
    candidate      the two readings of each level agree, and the levels read as the probes were: zero, one, zero —
                   as it is, or inverted
    restless       the two readings of some level differ
    none of these  it changed between levels, did not go back, and is not restless

A bit of the last class fails the run: by the plan's rule (section 4, point 3) there is none. The other classes are
counted and their places written out — a candidate with what it read as loaded. How many candidates the whole of
block type 0 has is the chain's to say (s3_2_chain), not a run's.

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_3_judge  # noqa: E402
import s3_2_states as st  # noqa: E402
from s2_3_judge import CTL0_BITS, ERR_MASK, FIXED, FRAME, HDR0, PCFG_DONE, PL_BASE, PL_CODES, REC, RESULT_MAX_WORDS, STAGE  # noqa: E402,F401
from s3_1c_judge import the_log  # noqa: E402

SET = "s3_2"                                           # the step's set in the run script
# Where the records begin in a result of this step: the header, the PL block, and a log with room for the
# identification and every access of the run's list — 68, whichever share the run reads. A number here and not worked
# out from the design's record when this is loaded: the run script loads every judge, and a record it cannot read
# must not keep it from running another step's set. tests/test_s3_2_host.py holds it to the plan.
LOG_ACCESSES = 68
HDR = HDR0 + FIXED + 2 * LOG_ACCESSES
MAX_RECORDS = (RESULT_MAX_WORDS - HDR) // REC
PLACES_LISTED = 512                                    # of a class of bits, how many places a run's verdict writes out; all are counted
WORD = 0xFFFFFFFF


def sorted_word(ws: list[int], levels: list[tuple[int, list[int]]]) -> dict[str, int]:
    """The 32 bits of one word of one frame, by class, from its readings over the states. `ws`: the word in every
    state, the first as loaded. `levels`: for each level in order, what the probes held (0 or 1) and the states in
    which it was captured. Returns a mask for each class; every bit is in exactly one."""
    loaded = ws[0]
    firsts = [ws[its[0]] for _, its in levels]
    restless = between = 0
    for _, its in levels:
        for i in its[1:]:
            restless |= ws[its[0]] ^ ws[i]
    for x in firsts[1:]:
        between |= x ^ firsts[0]
    same = ~(restless | between) & WORD
    direct = inverted = ~restless & WORD
    for (level, _), x in zip(levels, firsts):
        direct &= x if level else ~x
        inverted &= ~x if level else x
    return {"untouched": same & ~(firsts[0] ^ loaded) & WORD, "changed": same & (firsts[0] ^ loaded), "candidate": direct & WORD,
            "candidate_inverted": inverted & WORD, "restless": restless, "none": ~(restless | same | direct | inverted) & WORD}


def levels_of(states: list[dict]) -> list[tuple[int, list[int]]]:
    """The levels of a run's states, in order: (what every probe holds, the states it is captured in). The state as
    loaded must be the first and the only one without a capture; both values must be among the levels, or no bit
    could be said to follow."""
    if not states or states[0]["capture"] or any(not s["capture"] for s in states[1:]):
        raise ValueError("the states are not one as loaded and then captures only")
    out: list[tuple[int, list[int]]] = []
    for i, s in enumerate(states[1:], 1):
        if s["which"] == len(out):
            out.append((s["level"], []))
        if s["which"] != len(out) - 1 or s["level"] != out[-1][0]:
            raise ValueError("the captures of a level do not stand together")
        out[-1][1].append(i)
    if {level for level, _ in out} != {0, 1} or any(len(its) < 2 for _, its in out):
        raise ValueError("the levels are not both values of the probes, each captured at least twice")
    return out


def design_side(c: dict) -> dict:
    """The rest of the judging, given what the stage's judge found (s2_3_judge.judge, `rest`)."""
    out, known, par, log, recs = c["out"], c["known"], c["par"], c["log"], c["recs"]
    status, anomalies, plb, reads, entries = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"]
    passes_made, n_states, n_list = c["passes_made"], c["n_states"], c["n_list"]
    bad = out["problems"].append

    # ---- the design's facts
    reg = None
    try:
        if known and "registers" in known and "probes" in known:
            reg, held = st.registers(known), st.initial(known)
    except (ValueError, KeyError, TypeError) as e:
        reg = None
        bad(f"the design's record is not one of a design with eight probes behind these registers: {type(e).__name__}: {e}")
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": PL_CODES.get(plb[2], "unknown"), "states_gone_through": passes_made}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"

    # ---- which run of the step this is: the share whose reads these are; both lists held to its plan
    run: dict = {"kind": None, "share": None, "states": None, "went_through": False}
    plan = None
    if reg is None:
        if not any("the design's record" in p for p in out["problems"]):
            bad("the design's registers and the probes' initial values were not given: what the log says of them cannot be read")
    elif not known or "census" not in known:
        bad("the census was not given: the lists cannot be held to the plan of a run")
    else:
        try:
            every = st.shares(known["census"], known)
            if reads not in every:
                raise ValueError("the list of reads is no share of the census's addresses of block type 0")
            plan = st.plan(st.KIND, every.index(reads), known, known["census"])
        except (ValueError, KeyError, TypeError) as e:   # what is known does not make a plan, or lacks what a plan is made from
            plan = None
            bad(f"no plan can be made for the run: {e}")
    whole = False
    if plan is not None:
        run.update(kind=plan["kind"], share=plan["share"], states=[s["name"] for s in plan["states"]])
        if entries != [(kind, addr - PL_BASE if kind != st.A_MARK else 0, value) for kind, addr, value in plan["entries"]]:
            bad("the list of accesses is not the one the plan makes for this run")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the plan's lists write {plan['may_write']:#010x}")
        whole = (status == 1 and passes_made == n_states == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == 4 + n_states * n_list and all(r["code"] == 0 for r in recs))
        run["went_through"] = whole

    # ---- the design from its own side: the log, access by access
    if reg is not None:
        seen = the_log(log, reg, held, bad)
        pl.update(probes_read=seen["probes_read"], loads=seen["loads"], captures=seen["captures"], counter=seen["counter"])
        if whole:                                        # a run that went through: nothing of what it was to show is missing
            made = [f"{s['probes']:#04x}" for s in plan["states"] if s["capture"]]
            if [x["probes"] for x in seen["captures"]] != made:
                bad(f"the log has {seen['pulses']} capture(s) at {[x['probes'] for x in seen['captures']]}; the step makes {len(made)}, at {made}")
            if seen["counter"]["stood_across_a_capture"] != seen["pulses"]:
                bad(f"the counter was held across {seen['counter']['stood_across_a_capture']} of {seen['pulses']} capture(s)")
            stops = [k for k in range(1, len(log)) if log[k][0] & ~3 == reg["STOP"] and log[k][0] & 1]
            if not stops or not any(at < stops[0] for at in seen["counter"]["ran"]) or not any(at > stops[-1] for at in seen["counter"]["ran"]):
                bad("the counter was not seen to run before the stop and again after it")
    out["pl"] = pl
    out["run"] = run

    # ---- CTL0: the same before the first state and after the last
    ctl0_seen = c["ctl0_seen"]
    ctl0: dict = {"values": {f"{v:#010x}": where for v, where in sorted(ctl0_seen.items())}}
    if len(ctl0_seen) > 1:
        bad("CTL0 does not read the same before and after: " + ", ".join(f"{v:#010x} in record(s) {where}" for v, where in sorted(ctl0_seen.items())))
    if len(ctl0_seen) == 1:
        v = next(iter(ctl0_seen))
        ctl0["value"] = f"{v:#010x}"
        ctl0["bits_set"] = [f"{b} {CTL0_BITS.get(b, 'not in table 5-27')}" for b in range(31, -1, -1) if v >> b & 1]
    if whole and sum(len(where) for where in ctl0_seen.values()) != 2:
        bad("CTL0 was not read cleanly both before the first state and after the last")
    out["registers"] = {"CTL0": ctl0}

    # ---- the reference frame: the same first and last (the image holds the last to the first and stops if it is not)
    frame: dict = {"same_first_and_last": None, "bits_that_differ": None}
    if whole and recs[0]["frames"] and recs[-1]["frames"] and recs[0]["far"] == recs[-1]["far"]:
        differ = sum(bin(a ^ b).count("1") for a, b in zip(recs[0]["frames"][0], recs[-1]["frames"][0]))
        frame.update(same_first_and_last=not differ, bits_that_differ=differ)
        if differ:
            bad(f"the reference frame, read after the last state, differs from its first reading in {differ} bit(s)")
    out["reference_frame"] = frame

    # ---- the finding: every bit of every frame read, by its readings over the states
    finding: dict = {"frames": 0, "bits": {"untouched": 0, "changed": 0, "candidate": 0, "candidate_inverted": 0, "restless": 0, "none": 0},
                     "candidates": [], "changed": [], "restless": [], "none": [], "places_listed_at_most": PLACES_LISTED}
    if whole:
        try:
            levels = levels_of(plan["states"])
        except ValueError as e:
            levels = None
            bad(f"the states of the run do not make levels a bit could follow: {e}")
        readings: dict[int, list[list[int]]] = {}        # address -> one frame for each state
        for s in range(n_states):
            for k, (far, _) in enumerate(reads):
                for j, fr in enumerate(recs[2 + s * n_list + k]["frames"]):
                    readings.setdefault(far + j, []).append(fr)
        for far in sorted(readings) if levels else []:
            frames = readings[far]
            if len(frames) != n_states:
                bad(f"{far:#010x} has {len(frames)} reading(s) for {n_states} state(s)"); continue
            finding["frames"] += 1
            for w in range(FRAME):
                ws = [fr[w] for fr in frames]
                masks = sorted_word(ws, levels)
                for name, mask in masks.items():
                    finding["bits"][name] += bin(mask).count("1")
                if masks["untouched"] == WORD:
                    continue
                for b in range(32):
                    if masks["untouched"] >> b & 1:
                        continue
                    seven = "".join(str(x >> b & 1) for x in ws)
                    place = {"far": f"{far:#010x}", "word": w, "bit": b}
                    if (masks["candidate"] | masks["candidate_inverted"]) >> b & 1:
                        name, place = "candidates", dict(place, inverted=bool(masks["candidate_inverted"] >> b & 1), as_loaded=ws[0] >> b & 1)
                    elif masks["changed"] >> b & 1:
                        name, place = "changed", dict(place, as_loaded=ws[0] >> b & 1)
                    else:
                        name, place = "restless" if masks["restless"] >> b & 1 else "none", dict(place, readings=seven)
                    if len(finding[name]) < PLACES_LISTED:
                        finding[name].append(place)
        if finding["bits"]["none"]:
            bad(f"{finding['bits']['none']} bit(s) changed between the levels, follow nothing and are not restless")
    out["finding"] = finding

    if status != 1:
        bad(f"the run did not complete: status {status:#x}" + (f" ({PL_CODES[status & 0xFF]})" if status & 0xF00 == 0xA00 and status & 0xFF in PL_CODES else ""))
    if anomalies:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    """`planned`: the 32 words of the parameter block, after them the words of the list of reads, after them the words
    of the list of accesses. `known`: the design's record with the census under "census" (s1a_run.known_for);
    something that is no record at all is nothing known."""
    return s2_3_judge.judge(words, known if isinstance(known, dict) else None, planned, rest=design_side)


def main(argv: list[str]) -> int:
    if len(argv) != 3 or not argv[2].isdigit():
        print(__doc__); return 2
    import s1a_run
    try:
        exp = s1a_run.with_plan(SET, json.loads(s1a_run.STAGES[SET]["expected"].read_text()), int(argv[2]))
    except ValueError as e:
        print(f"no plan for that run: {e}"); return 2
    try:
        words = s2_3_judge.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    verdict = judge(words, s1a_run.known_for(SET), s1a_run.planned_words(exp))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
