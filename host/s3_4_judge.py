#!/usr/bin/env python3
"""Judge the result of a run of S3.4 — docs/s3_plan.md, sections 41 to 45.

    s3_4_judge.py <result.bin> find <share>      a run of part 1: one share of block type 0 in seven states
    s3_4_judge.py <result.bin> tell <share>      a run of part 2: some of the reads of part 1's places, in 71 states

A run of S3.4 is a run of stage 9, and everything a run of that stage is held to whatever its states are is judged by
the judge of S2.3 (s2_3_judge.judge, which this one calls): the header, the gates, every record from its raw words,
the streams, the status after every read and the clearing of bit 5, the log of accesses against the list, the
schedule and what it implies for the header, the list of reads against the census.

What is judged here, of both parts:

  * The design's side, from the log and from nothing else (`the_log`). The design is s3b: a write of PROBES is one
    operation on all 1,776 probes, and a read of it is no probe's value — by position the OR, the AND and the parity
    over all sites, and two bits that stay once set. So what the sites hold is worked out from the operations written,
    and every reading of PROBES is held to what the sites then make it read; the design's counts of operations and
    pulses; the stopped counter the same across every capture and every pass of frames, and running before the stop
    and after it; every capture made after an operation and after a reading of the counter.
  * Which run of its part it is: the share whose reads these are. Both lists and the word of what the run may write
    are held to the plan of that run (s3_4_states.plan).
  * CTL0 the same before the first state and after the last; the reference frame the same first and last.

**Part 1, where** (`judge_find`): every bit of every frame read, by its seven readings, in S3.2's classes and by
S3.2's rule for them (s3_2_judge.sorted_word) — untouched, changed, candidate (as it is or inverted), restless; a bit
of none of these fails the run. Every candidate's place is written out, with what it read as loaded. How many the
whole of block type 0 has is the chain's to say (s3_4_chain), not a run's.

**Part 2, which** (`judge_which`): every bit of every frame read, by its 71 readings — as loaded, and two for each of
35 words the probes held. A bit is exactly one of:

    untouched        every reading after a capture is as loaded
    changed          the readings after captures are one value, and it is not the one as loaded
    restless         the two readings of some word differ
    follows probe p  it is not restless, and at every capture it reads what probe p held then — or at every capture
                     the opposite (inverted)
    none of these

Among the 35 words is the one after the kinds were driven, at which a probe holds what its site's kind makes it: a
bit that follows a probe through every other word and not through that one is of no class, and the verdict says of it
what it read there (`says`).

The criterion of a run of part 2 (section 41), of a run that went through:

    1. every place part 1 found in the frames read here follows a probe, in the sense part 1 found, and reads as
       loaded what it read there; no other bit follows one; no bit is of no class;
    2. no probe is followed by two bits;
    3. as loaded, each reads — in its own sense — the initial value of the probe it follows, by the design's record.

That every probe has its one place is the chain's to say (s3_4_chain2): a run reads some of the frames.

The classes are made from the raw words of the result and from the states of the plan. What part 1 found chooses
which frames are read; it chooses no bit: it is held against the classes after they are made.

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_3_judge  # noqa: E402
import s3_2_judge  # noqa: E402
import s3_4_states as st  # noqa: E402
from s2_3_judge import CTL0_BITS, ERR_MASK, FIXED, FRAME, HDR0, PCFG_DONE, PL_BASE, PL_CODES, REC, RESULT_MAX_WORDS, STAGE  # noqa: E402,F401

SETS = {st.FIND: "s3_4f", st.WHICH: "s3_4w"}           # the sets of the two parts in the run script
# How many accesses the log of a run has, the prober's own with them: the identification, and every access of the
# run's list — the same for every run of a part, whichever share it reads. Numbers here and not worked out from the
# design's record when this is loaded: the run script loads every judge, and a record it cannot read must not keep it
# from running another step's set. tests/test_s3_4_host.py holds them to the plans.
LOG_ACCESSES = {st.FIND: 68, st.WHICH: 644}
PLACES_LISTED = 512                                    # of a class of bits, how many places a run's verdict writes out; all are counted
SAID_OF_A_KIND = 8                                     # of problems a run may have hundreds of alike, how many are written out; the others are counted
FOLLOW_LISTED = 4096                                   # of the bits that follow, more: the next part and the description are made from them
WORD = 0xFFFFFFFF
OPERATION_OF = {number: name for name, number in st.OPERATIONS.items()}


def layout_hdr(kind: str) -> int:
    """Where the records begin in the result of a run of that kind: the header, the PL block, and the log."""
    return HDR0 + FIXED + 2 * LOG_ACCESSES[kind]


def the_log(log: list, reg: dict, design: dict, bad) -> dict:
    """The design s3b from its own side: the log, access by access (the first is the prober's own, the
    identification). What is found wanting is said through `bad`; what the log amounts to is returned.

    What the sites hold is worked out here from the operations the log has written — a byte a site, the initial
    values before any — and every reading of PROBES is held to what they then make it read, with neither of the two
    bits that stay. Asked of every capture, because it takes every flip-flop of the design and not the probes alone
    (docs/s3_plan.md, section 21): that an operation was written since the capture before it, and that the last
    reading before it was of the counter — which, stopped, is one word at every capture of a run."""
    held = [init for _, init in st.sites(design)]
    written: int | None = None                       # the word of the last operation written
    operated_since = False
    last_read = None
    operations = pulses = stop = 0
    before: int | None = None                        # the counter's last reading, if no write of STOP has come since
    pulse_since = False
    counter = {"ran": [], "stood": [], "stood_across_a_capture": 0}
    probes_read: list[str] = []
    captures: list[dict] = []
    for at in range(1, len(log)):
        word, value = log[at]
        addr, write = word & ~3, bool(word & 1)
        if addr == reg["PROBES"]:
            if write:
                name = OPERATION_OF.get(value >> 8)
                try:
                    if name is None:
                        raise ValueError("no such operation")
                    held = st.held(name, value & 0xFF, design)
                except ValueError:
                    bad(f"PL access {at}: {value:#010x} written to PROBES: no operation of the design")
                else:
                    operations += 1
                    written, operated_since = value, True
            else:
                probes_read.append(f"{value:#010x}")
                want = st.reads_of(held)
                if value != want:
                    said = [what for bit, what in ((st.READ["differed"], "the design says a probe did not hold what an operation named"),
                                                   (st.READ["no_operation"], "the design says a write of PROBES was no operation")) if value >> bit & 1]
                    bad(f"PL access {at}: PROBES read {value:#010x}; by the log the sites make it read {want:#010x}"
                        + (f" (after {pulses} capture(s))" if pulses else " (before any capture)") + "".join(f"; {s}" for s in said))
        elif addr == reg["STOP"]:
            if write:
                if value >> 1:
                    bad(f"PL access {at}: {value:#010x} written to the stop: more than the one bit it is")
                stop, before = value & 1, None
            elif value != stop:
                bad(f"PL access {at}: the stop read {value:#x}; by the log it was last written {stop}")
        elif addr == reg["CAPTURE"]:
            if write:
                pulses += 1
                pulse_since = True
                if not operated_since:
                    bad(f"PL access {at}: a capture with no operation on the probes since the capture before it")
                if last_read != reg["COUNT"]:
                    bad(f"PL access {at}: the last read before the capture was not of the counter")
                operated_since = False
                captures.append({"access": at, "word": None if written is None else f"{written:#06x}", "stop": stop})
                if not stop:
                    bad(f"PL access {at}: a capture with the counter not stopped; no run of this step makes one")
            elif value:
                bad(f"PL access {at}: CAPTURE read {value:#x}, not zero")
        elif addr == reg["COUNTS"] and not write:
            if value != (operations | pulses << 16):
                bad(f"PL access {at}: the design counted {value & 0xFFFF} operation(s) and {value >> 16} pulse(s); the log has {operations} and {pulses}")
        elif addr == reg["COUNT"] and not write:
            if before is not None:
                if stop:
                    counter["stood"].append(at)
                    if value != before:
                        bad(f"PL access {at}: the stopped counter read {before:#010x} and then {value:#010x}" + (", a capture between the two" if pulse_since else ""))
                    elif pulse_since:
                        counter["stood_across_a_capture"] += 1
                else:
                    counter["ran"].append(at)
                    if value == before:
                        bad(f"PL access {at}: the counter read {value:#010x} twice with the stop clear: the design's clock did not go on")
            before, pulse_since = value, False
        else:
            bad(f"PL access {at}: {'a write to' if write else 'a read of'} {addr:#010x}, which no run of this step makes")
        if not write:
            last_read = addr
    return {"probes_read": probes_read, "operations": operations, "pulses": pulses, "captures": captures, "counter": counter}


def begin(c: dict, kind: str) -> dict:
    """What is asked of a run of either part before its finding, given what the stage's judge found (s2_3_judge.judge,
    `rest`): the design's facts, which run of the part it is and its plan, both lists held to that plan, the design
    from its own side, CTL0, the reference frame. Writes "pl", "run", "registers" and "reference_frame" into the
    verdict and gives back the plan (None where none can be made) and whether the run went through whole."""
    out, known, par, log, recs = c["out"], c["known"], c["par"], c["log"], c["recs"]
    status, plb, reads, entries = c["status"], c["plb"], c["reads"], c["entries"]
    passes_made, n_states, n_list = c["passes_made"], c["n_states"], c["n_list"]
    bad = out["problems"].append
    # ---- the design's facts
    reg = None
    try:
        if known and "registers" in known and "probes" in known:
            reg = st.registers(known)
            st.sites(known)
    except (ValueError, KeyError, TypeError) as e:
        reg = None
        bad(f"the design's record is not one of a design with {st.SITES} sites of probes behind these registers: {type(e).__name__}: {e}")
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": PL_CODES.get(plb[2], "unknown"), "states_gone_through": passes_made}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    # ---- which run of the part this is: the share whose reads these are; both lists held to its plan
    run: dict = {"kind": None, "share": None, "states": None, "went_through": False}
    plan = None
    if reg is None:
        if not any("the design's record" in p for p in out["problems"]):
            bad("the design's registers and its sites of probes were not given: what the log says of them cannot be read")
    elif not known or "census" not in known:
        bad("the census was not given: the lists cannot be held to the plan of a run")
    else:
        try:
            every = st.shares(kind, known, known["census"], known.get("candidates"))
            if reads not in every:
                raise ValueError("the list of reads is no share of the census's addresses of block type 0" if kind == st.FIND else
                                 "the list of reads is no share of the reads that deliver the frames in which part 1 found its places")
            plan = st.plan(kind, every.index(reads), known, known["census"], known.get("candidates"))
        except (ValueError, KeyError, TypeError) as e:   # what is known does not make a plan, or lacks what a plan is made from
            plan = None
            bad(f"no plan can be made for the run: {e}")
    whole = False
    if plan is not None:
        run.update(kind=plan["kind"], share=plan["share"], states=[s["name"] for s in plan["states"]])
        if entries != [(k, addr - PL_BASE if k != st.A_MARK else 0, value) for k, addr, value in plan["entries"]]:
            bad("the list of accesses is not the one the plan makes for this run")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the plan's lists write {plan['may_write']:#010x}")
        whole = (status == 1 and passes_made == n_states == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == 4 + n_states * n_list and all(r["code"] == 0 for r in recs))
        run["went_through"] = whole
    # ---- the design from its own side: the log, access by access
    if reg is not None:
        seen = the_log(log, reg, known, bad)
        pl.update(probes_read=seen["probes_read"], operations=seen["operations"], captures=seen["captures"], counter=seen["counter"])
        if whole:                                        # a run that went through: nothing of what it was to show is missing
            made = [f"{s['word']:#06x}" for s in plan["states"] if s["capture"]]
            if [x["word"] for x in seen["captures"]] != made:
                bad(f"the log has {seen['pulses']} capture(s), after the operations {[x['word'] for x in seen['captures']][:8]}...; the run makes {len(made)}, after {made[:8]}...")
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
    return {"plan": plan, "whole": whole}


def readings_of(c: dict, bad) -> dict[int, list[list[int]]]:
    """Every frame a run that went through read: address -> one frame for each state, in the states' order. An
    address without a reading for every state is said and left out."""
    recs, reads, n_states, n_list = c["recs"], c["reads"], c["n_states"], c["n_list"]
    readings: dict[int, list[list[int]]] = {}
    for s in range(n_states):
        for k, (far, _) in enumerate(reads):
            for j, fr in enumerate(recs[2 + s * n_list + k]["frames"]):
                readings.setdefault(far + j, []).append(fr)
    for far in sorted(readings):
        if len(readings[far]) != n_states:
            bad(f"{far:#010x} has {len(readings[far])} reading(s) for {n_states} state(s)")
            del readings[far]
    return readings


def end(c: dict) -> dict:
    out, status, anomalies = c["out"], c["status"], c["anomalies"]
    bad = out["problems"].append
    if status != 1:
        bad(f"the run did not complete: status {status:#x}" + (f" ({PL_CODES[status & 0xFF]})" if status & 0xF00 == 0xA00 and status & 0xFF in PL_CODES else ""))
    if anomalies:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


# ---------------------------------------------------------------------------------------------------- part 1: where

def find_side(c: dict) -> dict:
    """The rest of the judging of a run of part 1."""
    out = c["out"]
    bad = out["problems"].append
    b = begin(c, st.FIND)
    plan, whole = b["plan"], b["whole"]
    finding: dict = {"frames": 0, "bits": {"untouched": 0, "changed": 0, "candidate": 0, "candidate_inverted": 0, "restless": 0, "none": 0},
                     "candidates": [], "changed": [], "restless": [], "none": [],
                     "places_listed_at_most": PLACES_LISTED, "candidates_listed_at_most": FOLLOW_LISTED}
    if whole:
        try:
            levels = s3_2_judge.levels_of(plan["states"])
        except ValueError as e:
            levels = None
            bad(f"the states of the run do not make levels a bit could follow: {e}")
        readings = readings_of(c, bad) if levels else {}
        for far in sorted(readings):
            frames = readings[far]
            finding["frames"] += 1
            for w in range(FRAME):
                ws = [fr[w] for fr in frames]
                masks = s3_2_judge.sorted_word(ws, levels)
                for name, mask in masks.items():
                    finding["bits"][name] += bin(mask).count("1")
                if masks["untouched"] == WORD:
                    continue
                for bit in range(32):
                    if masks["untouched"] >> bit & 1:
                        continue
                    place = {"far": f"{far:#010x}", "word": w, "bit": bit}
                    if (masks["candidate"] | masks["candidate_inverted"]) >> bit & 1:
                        name, place, most = "candidates", dict(place, inverted=bool(masks["candidate_inverted"] >> bit & 1), as_loaded=ws[0] >> bit & 1), FOLLOW_LISTED
                    elif masks["changed"] >> bit & 1:
                        name, place, most = "changed", dict(place, as_loaded=ws[0] >> bit & 1), PLACES_LISTED
                    else:
                        name, most = "restless" if masks["restless"] >> bit & 1 else "none", PLACES_LISTED
                        place = dict(place, readings="".join(str(x >> bit & 1) for x in ws))
                    if len(finding[name]) < most:
                        finding[name].append(place)
        if finding["bits"]["none"]:
            bad(f"{finding['bits']['none']} bit(s) changed between the levels, follow nothing and are not restless")
    out["finding"] = finding
    return end(c)


# ---------------------------------------------------------------------------------------------------- part 2: which

def captured_words(states: list[dict]) -> list[tuple[list[int], list[int]]]:
    """The words a run's states capture, in order: (what every site holds, the states it is captured in). The state
    as loaded must be the first and the only one without a capture, there must be a word, and every word must be
    captured at least twice, in states that stand together: a bit is known for restless by nothing else."""
    if not states or states[0]["capture"] or any(not s["capture"] for s in states[1:]):
        raise ValueError("the states are not one as loaded and then captures only")
    out: list[tuple[list[int], list[int]]] = []
    for i, s in enumerate(states[1:], 1):
        if s["word_of"] == len(out):
            out.append((s["held"], []))
        if s["word_of"] != len(out) - 1 or s["held"] != out[-1][0]:
            raise ValueError("the captures of a word do not stand together")
        out[-1][1].append(i)
    if not out:
        raise ValueError("no word is captured: no bit could follow a probe")
    if any(len(its) < 2 for _, its in out):
        raise ValueError("a word is captured once only: no bit could be known for restless in it")
    return out


def series(words: list[tuple[list[int], list[int]]]) -> dict[int, tuple[int, bool]]:
    """What a bit reads over the words if it follows a probe: for every probe the series of what it holds, word by
    word (bit i for word i), and the opposite of it — each with the probe and whether that is the inverted sense. Made
    from what the states hold and from nothing else; states under which two of these are one series, or under which
    a probe holds the same throughout, are refused: a bit could not be given to one probe."""
    full = (1 << len(words)) - 1
    table: dict[int, tuple[int, bool]] = {}
    for p in range(st.PROBES):
        s, k = divmod(p, st.POSITIONS)
        direct = sum((held[s] >> k & 1) << i for i, (held, _) in enumerate(words))
        for key, inverted in ((direct, False), (direct ^ full, True)):
            if key in (0, full) or key in table:
                raise ValueError("the states do not tell the probes apart")
            table[key] = (p, inverted)
    return table


def sorted_word(ws: list[int], words: list[tuple[list[int], list[int]]], table: dict[int, tuple[int, bool]]) -> dict:
    """The 32 bits of one word of one frame, by class, from its readings over the states. `ws`: the word in every
    state, the first as loaded. Returns a mask for each of the classes untouched, changed, restless and none, and
    under "follows" for every bit that follows a probe: the probe, and whether inverted. Every bit is in exactly one."""
    loaded = ws[0]
    firsts = [ws[its[0]] for _, its in words]
    restless = between = 0
    for _, its in words:
        for i in its[1:]:
            restless |= ws[its[0]] ^ ws[i]
    for x in firsts[1:]:
        between |= x ^ firsts[0]
    same = ~(restless | between) & WORD
    follows: dict[int, tuple[int, bool]] = {}
    none = 0
    moved = ~(restless | same) & WORD                    # the bits that differ between the words and are not restless
    for bit in range(32):
        if moved >> bit & 1:
            its = table.get(sum((x >> bit & 1) << i for i, x in enumerate(firsts)))
            if its is None:
                none |= 1 << bit
            else:
                follows[bit] = its
    return {"untouched": same & ~(firsts[0] ^ loaded) & WORD, "changed": same & (firsts[0] ^ loaded), "restless": restless, "none": none, "follows": follows}


def answers(bits: list[int], states: list[dict], design: dict) -> dict:
    """What one bit says by itself, from its reading at the first capture of every word — for a bit that follows no
    probe, so that it can be seen how far it does. Its sense is taken from the levels — inverted, if it reads one where
    every probe held zero and zero where every probe held one; a bit that does not tell the levels apart has no sense
    and gives no answer. By the codes: its readings in the codes, in its sense, are the bits of a number, if in every
    opposite it reads the opposite. By one alone: the position in whose state it read one, in its sense, if there is
    exactly one. And what it read, in its sense, where the probes held their initial values and where the kinds were
    driven — with what the probe the codes name held there, if the codes name one."""
    first: dict[int, int] = {}
    for i, s in enumerate(states):
        if s["capture"]:
            first.setdefault(s["word_of"], i)
    at = [(states[i], bits[i]) for i in first.values()]
    zero = {b for s, b in at if s["kind"] == "level" and not any(s["held"])}
    one = {b for s, b in at if s["kind"] == "level" and all(h == 0xFF for h in s["held"])}
    out: dict = {"inverted": None, "by_the_codes": None, "by_one_alone": None, "at_the_initial_values": None, "after_the_kinds_were_driven": None}
    if len(zero) != 1 or len(one) != 1 or zero == one:
        return out
    z = zero.pop()
    out["inverted"] = bool(z)
    digits: dict[int, dict[bool, int]] = {}
    for s, b in at:
        if s["kind"] == "code":
            digits.setdefault(s["bit"], {})[s["opposite"]] = b ^ z
    if set(digits) == set(range(st.CODE_BITS)) and all(set(d) == {False, True} and d[False] != d[True] for d in digits.values()):
        out["by_the_codes"] = sum(d[False] << j for j, d in digits.items())
    ones = [s["position"] for s, b in at if s["kind"] == "one alone" and b ^ z]
    out["by_one_alone"] = ones[0] if len(ones) == 1 else None
    p = out["by_the_codes"]
    for name, kind in (("at_the_initial_values", "initial"), ("after_the_kinds_were_driven", "driven")):
        for s, b in at:
            if s["kind"] == kind:
                out[name] = {"read": b ^ z}
                if p is not None and p < st.PROBES:
                    out[name]["the_probe_of_the_codes_held"] = s["held"][p // st.POSITIONS] >> (p % st.POSITIONS) & 1
    if p is not None and p < st.PROBES:
        out["kind_of_the_site_of_the_probe_of_the_codes"] = st.sites(design)[p // st.POSITIONS][0]
    return out


def name_of(place: tuple) -> str:
    return f"{place[0]:#010x} word {place[1]} bit {place[2]}"


def which_side(c: dict) -> dict:
    """The rest of the judging of a run of part 2."""
    out, known, n_states, n_list = c["out"], c["known"], c["n_states"], c["n_list"]
    bad = out["problems"].append
    b = begin(c, st.WHICH)
    plan, whole = b["plan"], b["whole"]
    alike: dict[str, int] = {}

    def few(kind: str, text: str) -> None:
        """A problem of a kind a run may have hundreds of: the first are written out, the others counted."""
        alike[kind] = alike.get(kind, 0) + 1
        if alike[kind] <= SAID_OF_A_KIND:
            bad(text)
    found = None
    if plan is not None:
        try:
            found = st.found_by_part_1(known.get("candidates"), known)
        except (ValueError, KeyError, TypeError) as e:
            whole = False
            bad(f"what part 1 found cannot be read: {e}")
    # ---- CTL0: the word it read in the runs of part 1, in which the places read over here were found
    ctl0 = out["registers"]["CTL0"]
    ctl0["in_part_1"] = known.get("ctl0_in_part_1") if known else None
    if whole:
        if not isinstance(ctl0["in_part_1"], str):
            bad("what CTL0 read in the runs of part 1 was not given: the run cannot be held to it")
        elif set(ctl0["values"]) != {ctl0["in_part_1"]}:
            bad(f"CTL0 reads {sorted(ctl0['values'])}; in the runs of part 1, in which the places read over here were found, it read {ctl0['in_part_1']}")
    finding: dict = {"frames": 0, "frames_read": [], "bits": {"untouched": 0, "changed": 0, "follows": 0, "follows_inverted": 0, "restless": 0, "none": 0},
                     "follow": [], "changed": [], "restless": [], "none": [], "places_of_part_1_that_do_not_follow": [],
                     "places_listed_at_most": PLACES_LISTED, "follow_listed_at_most": FOLLOW_LISTED,
                     "as_loaded_again": None, "bit_5_after_states": None}
    criterion: dict = {"met": False, "places_of_part_1_in_the_frames_read": None, "follow": None, "places_are_those_of_part_1": None,
                       "one_bit_a_probe": None, "initial_values_as_loaded": None}
    if whole:
        try:
            words = captured_words(plan["states"])
            table = series(words)
        except ValueError as e:
            words = table = None
            bad(f"the states of the run do not make words a bit could follow: {e}")
        readings = readings_of(c, bad) if words else {}
        klass: dict[tuple, dict] = {}                    # every bit that is not untouched: what it is
        for far in sorted(readings):
            frames = readings[far]
            finding["frames"] += 1
            finding["frames_read"].append(f"{far:#010x}")
            for w in range(FRAME):
                ws = [fr[w] for fr in frames]
                masks = sorted_word(ws, words, table)
                inverted = sum(1 for _, inv in masks["follows"].values() if inv)
                finding["bits"]["follows"] += len(masks["follows"]) - inverted
                finding["bits"]["follows_inverted"] += inverted
                for name in ("untouched", "changed", "restless", "none"):
                    finding["bits"][name] += bin(masks[name]).count("1")
                if masks["untouched"] == WORD:
                    continue
                for bit in range(32):
                    if masks["untouched"] >> bit & 1:
                        continue
                    bits = [x >> bit & 1 for x in ws]
                    place = {"far": f"{far:#010x}", "word": w, "bit": bit}
                    if bit in masks["follows"]:
                        p, inv = masks["follows"][bit]
                        name, most = "follow", FOLLOW_LISTED
                        place = dict(place, probe=p, site=p // st.POSITIONS, position=p % st.POSITIONS, inverted=inv, as_loaded=bits[0])
                    elif masks["changed"] >> bit & 1:
                        name, place, most = "changed", dict(place, as_loaded=bits[0]), PLACES_LISTED
                    else:
                        name, most = "restless" if masks["restless"] >> bit & 1 else "none", PLACES_LISTED
                        place = dict(place, readings="".join(str(x) for x in bits))
                        if name == "none" and len(finding[name]) < most:
                            place["says"] = answers(bits, plan["states"], known)
                    klass[(far, w, bit)] = dict(place, **{"class": "follows" if name == "follow" else name})
                    if len(finding[name]) < most:
                        finding[name].append(place)
        if words:
            following = {p: e for p, e in klass.items() if e["class"] == "follows"}
            if len(following) > FOLLOW_LISTED:
                bad(f"{len(following)} bits follow a probe in the frames read: more than a verdict writes out ({FOLLOW_LISTED})")
            if finding["bits"]["none"]:
                bad(f"{finding['bits']['none']} bit(s) changed between the words, follow no probe and are not restless")
            # ---- point 1: the places part 1 found in the frames read follow, as it found them; no other bit follows
            here = [x for x in found if x[0] in readings]
            criterion.update(places_of_part_1_in_the_frames_read=len(here), follow=len(following))
            agree = True
            for far, w, bit, inv, loaded in here:
                e = klass.get((far, w, bit), {"class": "untouched"}) if w < FRAME else {"class": "not read"}
                if e["class"] != "follows":
                    agree = False
                    few("place(s) of part 1 follow no probe here", f"part 1's place {name_of((far, w, bit))} follows no probe here: it is {e['class']}")
                    if len(finding["places_of_part_1_that_do_not_follow"]) < PLACES_LISTED:
                        finding["places_of_part_1_that_do_not_follow"].append({
                            "far": f"{far:#010x}", "word": w, "bit": bit, "here": e["class"],
                            "says": answers([fr[w] >> bit & 1 for fr in readings[far]], plan["states"], known) if w < FRAME else None})
                    continue
                if e["inverted"] != inv:
                    agree = False
                    few("place(s) follow in another sense than part 1 found",
                        f"{name_of((far, w, bit))} follows probe {e['probe']} {'inverted' if e['inverted'] else 'as it is'} here; part 1 found it {'inverted' if inv else 'as it is'}")
                if e["as_loaded"] != loaded:
                    agree = False
                    few("place(s) read otherwise as loaded than in part 1", f"{name_of((far, w, bit))} read {e['as_loaded']} as loaded here and {loaded} in part 1")
            for p in sorted(set(following) - {x[:3] for x in here}):
                agree = False
                few("bit(s) follow a probe and are no place of part 1's", f"{name_of(p)} follows probe {following[p]['probe']} here and is no place of part 1's")
            criterion["places_are_those_of_part_1"] = agree
            # ---- point 2: no probe is followed by two bits
            by_probe: dict[int, list[tuple]] = {}
            for p, e in sorted(following.items()):
                by_probe.setdefault(e["probe"], []).append(p)
            one_each = True
            for probe, its in sorted(by_probe.items()):
                if len(its) != 1:
                    one_each = False
                    few("probe(s) are followed by more than one bit", f"probe {probe} is followed by {len(its)} bits: " + ", ".join(name_of(p) for p in its[:4]))
            criterion["one_bit_a_probe"] = one_each
            # ---- point 3: as loaded each reads, in its sense, the initial value of the probe it follows
            every = st.sites(known)
            initial = True
            for p, e in sorted(following.items()):
                want = every[e["site"]][1] >> e["position"] & 1
                if e["as_loaded"] ^ int(e["inverted"]) != want:
                    initial = False
                    few("place(s) did not read as loaded the initial value of the probe they follow",
                        f"{name_of(p)} follows probe {e['probe']} and read {e['as_loaded']} as loaded — in its sense {e['as_loaded'] ^ int(e['inverted'])}; "
                        f"the initial value of probe {e['probe']} is {want}")
            criterion["initial_values_as_loaded"] = initial
            for kind, n in alike.items():
                if n > SAID_OF_A_KIND:
                    bad(f"{n} {kind}: the first {SAID_OF_A_KIND} are written out above")
            criterion["met"] = bool(agree and one_each and initial and not finding["bits"]["none"] and len(following) <= FOLLOW_LISTED)
            # ---- read off, and no criterion
            back = [i for i, s in enumerate(plan["states"]) if s["capture"] and s["kind"] == "initial"]
            finding["as_loaded_again"] = {"states": back, "bits_that_differ": sum(bin(x ^ y).count("1") for far in readings for i in back
                                                                                  for x, y in zip(readings[far][0], readings[far][i]))}
            finding["bit_5_after_states"] = sorted({(i - 2) // n_list for i in out["bit_5"]["shown_after_records"] if 2 <= i < 2 + n_states * n_list})
    out["finding"] = finding
    out["criterion"] = criterion
    end(c)
    if not criterion["met"] and not out["problems"]:     # the criterion says against a run where it is asked; a run of which it
        out["problems"].append("the criterion is not met, and nothing above says why: the run shows nothing")   # was not asked has not met it
        out["verdict"] = "FAIL"
    return out


def judge_find(words: list[int], known: dict | None, planned: list[int]) -> dict:
    """`planned`: the 32 words of the parameter block, after them the words of the list of reads, after them the words
    of the list of accesses. `known`: the design's record with the census under "census" (s1a_run.known_for);
    something that is no record at all is nothing known."""
    return s2_3_judge.judge(words, known if isinstance(known, dict) else None, planned, rest=find_side)


def judge_which(words: list[int], known: dict | None, planned: list[int]) -> dict:
    """As `judge_find`; `known` has besides what part 1 found under "candidates" and what CTL0 read in its runs under
    "ctl0_in_part_1"."""
    return s2_3_judge.judge(words, known if isinstance(known, dict) else None, planned, rest=which_side)


JUDGES = {st.FIND: judge_find, st.WHICH: judge_which}


def main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[2] not in JUDGES or not argv[3].isdigit():
        print(__doc__); return 2
    import s1a_run
    stage = SETS[argv[2]]
    try:
        known = s1a_run.known_for(stage)
        exp = s1a_run.with_plan(stage, json.loads(s1a_run.STAGES[stage]["expected"].read_text()), int(argv[3]), known)
    except (OSError, ValueError) as e:                   # the set is not made, or what the run is held to is not stored or cannot be read
        print(f"no plan for that run: {e}"); return 2
    try:
        words = s2_3_judge.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    verdict = JUDGES[argv[2]](words, known, s1a_run.planned_words(exp))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
