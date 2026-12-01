#!/usr/bin/env python3
"""Judge the result of the run of S3.3 — docs/s3_plan.md, section 33.

    s3_3_judge.py <result.bin>                  judge the result; prints the verdict as JSON
    s3_3_judge.py <result.bin> --map <file>     the same, and if it passes write the description to <file>,
                                                which must not exist yet

The run is a run of stage 9, and everything a run of that stage is held to whatever its states are is judged by the
judge of S2.3 (s2_3_judge.judge, which this one calls): the header, the gates, every record from its raw words, the
streams, the status after every read and the clearing of bit 5, the log of accesses against the list, the schedule
and what it implies for the header, the list of reads against the census.

What is judged here:

  * The design's side, from the log and from nothing else, as in S3.1 and S3.2 (s3_1c_judge.the_log).
  * Both lists and the word of what the run may write, held to the plan (s3_3_states.plan).
  * CTL0 the same before the first state and after the last, and the word it read in the runs of S3.2, in which the
    places read over here were found; the reference frame the same first and last.

The finding: every bit of every frame read, by its readings over the states — `L` as loaded, and one after each
capture, two for every word the probes held. A bit is exactly one of:

    untouched        every reading after a capture is `L`
    changed          the readings after captures are one value, and it is not `L`
    restless         the two readings of some word differ
    follows probe k  it is not restless, and at every capture it reads what probe k held then — or at every capture
                     the opposite (inverted)
    none of these

The criterion (section 33), of a run that went through:

    1. as many bits follow a probe as the design has probes, one for each probe; no bit is of no class;
    2. the places that follow are the places S3.2 found, each in the sense S3.2 found, and each reads as loaded
       what it read as loaded there;
    3. as loaded, each reads — in its own sense — the initial value of the probe it follows, by the design's record.

The classes are made from the raw words of the result and from the states of the plan. What S3.2 found chooses which
frames are read; it chooses no bit: it is held against the classes after they are made.

Read off besides, and no criterion: what each of S3.2's places and each bit that follows says of "which probe" three
times over, each by itself — by the codes, by one alone, by zero alone; whether the frames read as loaded after the
captures at which the probes held their initial values; after the reads of which states bit 5 showed.

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_3_judge  # noqa: E402
import s3_3_states as st  # noqa: E402
from s2_3_judge import CTL0_BITS, ERR_MASK, FIXED, FRAME, HDR0, PCFG_DONE, PL_BASE, PL_CODES, REC, RESULT_MAX_WORDS, STAGE  # noqa: E402,F401
from s3_1c_judge import the_log  # noqa: E402

SET = "s3_3"                                           # the step's set in the run script
# Where the records begin in a result of this step: the header, the PL block, and a log with room for the
# identification and every access of the run's list. A number here and not worked out from the design's record when
# this is loaded: the run script loads every judge, and a record it cannot read must not keep it from running another
# step's set. tests/test_s3_3_host.py holds it to the plan.
LOG_ACCESSES = 482
HDR = HDR0 + FIXED + 2 * LOG_ACCESSES
MAX_RECORDS = (RESULT_MAX_WORDS - HDR) // REC
PLACES_LISTED = 512                                    # of a class of bits, how many places the verdict writes out; all are counted
WORD = 0xFFFFFFFF
MAP_SCHEMA, MAP_VERSION = "ff_map", 1
MAP_NOTE = ("No program that made this reads a database or a number of the part. Its author was shown the database's lines for the "
            "flip-flops of sites of this kind in the grading of S2 (docs/s2_plan.md, section 58) and did not keep them; that is said "
            "here as that section requires.")


def captured_words(states: list[dict]) -> list[tuple[int, list[int]]]:
    """The words of the probes a run's states capture, in order: (what the probes hold, the states it is captured
    in). The state as loaded must be the first and the only one without a capture, there must be a word, and every
    word must be captured at least twice, in states that stand together: a bit is known for restless by nothing else."""
    if not states or states[0]["capture"] or any(not s["capture"] for s in states[1:]):
        raise ValueError("the states are not one as loaded and then captures only")
    out: list[tuple[int, list[int]]] = []
    for i, s in enumerate(states[1:], 1):
        if s["word"] == len(out):
            out.append((s["probes"], []))
        if s["word"] != len(out) - 1 or s["probes"] != out[-1][0]:
            raise ValueError("the captures of a word of the probes do not stand together")
        out[-1][1].append(i)
    if not out:
        raise ValueError("no word of the probes is captured: no bit could follow one")
    if any(len(its) < 2 for _, its in out):
        raise ValueError("a word of the probes is captured once only: no bit could be known for restless in it")
    return out


def sorted_word(ws: list[int], words: list[tuple[int, list[int]]]) -> dict:
    """The 32 bits of one word of one frame, by class, from its readings over the states. `ws`: the word in every
    state, the first as loaded. `words`: what `captured_words` gives. Returns a mask for each of the classes
    untouched, changed, restless and none, and under "follows" a pair of masks for every probe: the bits that
    follow it as it is, and inverted. With states that tell the probes apart (s3_3_states.told_apart) every bit is in
    exactly one mask."""
    loaded = ws[0]
    firsts = [ws[its[0]] for _, its in words]
    restless = between = 0
    for _, its in words:
        for i in its[1:]:
            restless |= ws[its[0]] ^ ws[i]
    for x in firsts[1:]:
        between |= x ^ firsts[0]
    same = ~(restless | between) & WORD
    follows: list[tuple[int, int]] = []
    following = 0
    for k in range(st.PROBES):
        direct = inverted = ~restless & WORD
        for (held, _), x in zip(words, firsts):
            direct &= x if held >> k & 1 else ~x
            inverted &= ~x if held >> k & 1 else x
        follows.append((direct & WORD, inverted & WORD))
        following |= (direct | inverted) & WORD
    return {"untouched": same & ~(firsts[0] ^ loaded) & WORD, "changed": same & (firsts[0] ^ loaded), "restless": restless,
            "none": ~(restless | same | following) & WORD, "follows": follows}


def answers(bits: list[int], states: list[dict]) -> dict:
    """What one bit says of which probe it is, three times over and each by itself, from its reading at the first
    capture of every word. Its sense is taken from the levels — inverted, if it reads one where all probes held zero
    and zero where all held one; a bit that does not tell the levels apart has no sense and gives no answer. By the
    codes: its readings in the codes, in its sense, are the bits of a number, if every code of the number is among
    the states and in every complement it reads the opposite. By one alone: the probe in whose state it read one, in its sense, if there is exactly one such. By
    zero alone: the probe in whose state it read zero, if there is exactly one."""
    first: dict[int, int] = {}
    for i, s in enumerate(states):
        if s["capture"]:
            first.setdefault(s["word"], i)
    at = [(states[i], bits[i]) for i in first.values()]
    zero = {b for s, b in at if s["kind"] == "level" and s["probes"] == 0}
    one = {b for s, b in at if s["kind"] == "level" and s["probes"] != 0}
    out: dict = {"inverted": None, "by_the_codes": None, "by_one_alone": None, "by_zero_alone": None}
    if len(zero) != 1 or len(one) != 1 or zero == one:
        return out
    z = zero.pop()
    out["inverted"] = bool(z)
    digits: dict[int, dict[bool, int]] = {}
    for s, b in at:
        if s["kind"] == "code":
            digits.setdefault(s["bit"], {})[s["complement"]] = b ^ z
    if set(digits) == set(range(st.CODE_BITS)) and all(set(d) == {False, True} and d[False] != d[True] for d in digits.values()):
        out["by_the_codes"] = sum(d[False] << j for j, d in digits.items())
    ones = [s["probe"] for s, b in at if s["kind"] == "one alone" and b ^ z]
    zeroes = [s["probe"] for s, b in at if s["kind"] == "zero alone" and not b ^ z]
    out["by_one_alone"] = ones[0] if len(ones) == 1 else None
    out["by_zero_alone"] = zeroes[0] if len(zeroes) == 1 else None
    return out


def name_of(place: tuple) -> str:
    return f"{place[0]:#010x} word {place[1]} bit {place[2]}"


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

    # ---- both lists held to the plan; what S3.2 found, which the plan's read is made from
    run: dict = {"kind": None, "share": None, "states": None, "went_through": False}
    plan = found = None
    if reg is None:
        if not any("the design's record" in p for p in out["problems"]):
            bad("the design's registers and the probes' initial values were not given: what the log says of them cannot be read")
    elif not known or "census" not in known:
        bad("the census was not given: the lists cannot be held to the plan of the run")
    else:
        try:
            found = st.found_by_s3_2(known.get("candidates"), known)
            plan = st.plan(st.KIND, None, known, known["census"], known["candidates"])
        except (ValueError, KeyError, TypeError) as e:   # what is known does not make a plan, or lacks what a plan is made from
            plan = None
            bad(f"no plan can be made for the run: {e}")
    whole = False
    if plan is not None:
        run.update(kind=plan["kind"], states=[s["name"] for s in plan["states"]])
        if reads != plan["reads"]:
            bad("the list of reads is not the one the plan makes: the reads that deliver the frames in which S3.2 found its places")
        if entries != [(kind, addr - PL_BASE if kind != st.A_MARK else 0, value) for kind, addr, value in plan["entries"]]:
            bad("the list of accesses is not the one the plan makes for this run")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the plan's lists write {plan['may_write']:#010x}")
        whole = (status == 1 and reads == plan["reads"] and passes_made == n_states == len(plan["states"]) and len(log) == len(plan["log"])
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

    # ---- CTL0: the same before the first state and after the last, and the word of S3.2's runs
    ctl0_seen = c["ctl0_seen"]
    ctl0: dict = {"values": {f"{v:#010x}": where for v, where in sorted(ctl0_seen.items())}, "in_s3_2": known.get("ctl0_in_s3_2") if known else None}
    if len(ctl0_seen) > 1:
        bad("CTL0 does not read the same before and after: " + ", ".join(f"{v:#010x} in record(s) {where}" for v, where in sorted(ctl0_seen.items())))
    if len(ctl0_seen) == 1:
        v = next(iter(ctl0_seen))
        ctl0["value"] = f"{v:#010x}"
        ctl0["bits_set"] = [f"{b} {CTL0_BITS.get(b, 'not in table 5-27')}" for b in range(31, -1, -1) if v >> b & 1]
    if whole and sum(len(where) for where in ctl0_seen.values()) != 2:
        bad("CTL0 was not read cleanly both before the first state and after the last")
    if whole:
        if not isinstance(ctl0["in_s3_2"], str):
            bad("what CTL0 read in the runs of S3.2 was not given: the run cannot be held to it")
        elif set(ctl0["values"]) != {ctl0["in_s3_2"]}:
            bad(f"CTL0 reads {sorted(ctl0['values'])}; in the runs of S3.2, in which the places read over here were found, it read {ctl0['in_s3_2']}")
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
    finding: dict = {"frames": 0, "frames_read": [], "bits": {"untouched": 0, "changed": 0, "follows": 0, "follows_inverted": 0, "restless": 0, "none": 0},
                     "follow": [], "changed": [], "restless": [], "none": [], "places_of_s3_2": [], "places_listed_at_most": PLACES_LISTED,
                     "as_loaded_again": None, "bit_5_after_states": None}
    criterion: dict = {"met": False, "follow": None, "probes_followed": None, "places_are_those_of_s3_2": None, "initial_values_as_loaded": None}
    table = None
    if whole:
        try:
            words = captured_words(plan["states"])
        except ValueError as e:
            words = None
            bad(f"the states of the run do not make words a bit could follow: {e}")
        readings: dict[int, list[list[int]]] = {}        # address -> one frame for each state
        for s in range(n_states):
            for k, (far, _) in enumerate(reads):
                for j, fr in enumerate(recs[2 + s * n_list + k]["frames"]):
                    readings.setdefault(far + j, []).append(fr)
        klass: dict[tuple, dict] = {}                    # every bit that is not untouched: what it is
        whole_frames: set[int] = set()
        for far in sorted(readings) if words else []:
            frames = readings[far]
            if len(frames) != n_states:
                bad(f"{far:#010x} has {len(frames)} reading(s) for {n_states} state(s)"); continue
            finding["frames"] += 1
            finding["frames_read"].append(f"{far:#010x}")
            whole_frames.add(far)
            for w in range(FRAME):
                ws = [fr[w] for fr in frames]
                masks = sorted_word(ws, words)
                direct = inverted = 0
                for d, i in masks["follows"]:
                    direct |= d
                    inverted |= i
                for name, mask in (("untouched", masks["untouched"]), ("changed", masks["changed"]), ("follows", direct), ("follows_inverted", inverted),
                                   ("restless", masks["restless"]), ("none", masks["none"])):
                    finding["bits"][name] += bin(mask).count("1")
                if masks["untouched"] == WORD:
                    continue
                for b in range(32):
                    if masks["untouched"] >> b & 1:
                        continue
                    bits = [x >> b & 1 for x in ws]
                    place = {"far": f"{far:#010x}", "word": w, "bit": b}
                    if (direct | inverted) >> b & 1:
                        k = next(k for k, (d, i) in enumerate(masks["follows"]) if (d | i) >> b & 1)
                        name, place = "follow", dict(place, probe=k, inverted=bool(inverted >> b & 1), as_loaded=bits[0], **{"says": answers(bits, plan["states"])})
                    elif masks["changed"] >> b & 1:
                        name, place = "changed", dict(place, as_loaded=bits[0])
                    else:
                        name, place = "restless" if masks["restless"] >> b & 1 else "none", dict(place, readings="".join(str(x) for x in bits))
                    klass[(far, w, b)] = dict(place, **{"class": name if name != "follow" else "follows"})
                    if len(finding[name]) < PLACES_LISTED:
                        finding[name].append(place)

        if words:
            # ---- the criterion, point 1: as many bits follow as there are probes, one for each; no bit of no class
            following = {p: e for p, e in klass.items() if e["class"] == "follows"}
            n_follow = finding["bits"]["follows"] + finding["bits"]["follows_inverted"]
            by_probe = {k: sorted(p for p, e in following.items() if e["probe"] == k) for k in range(st.PROBES)}
            criterion.update(follow=n_follow, probes_followed=[k for k in range(st.PROBES) if by_probe[k]])
            one_each = n_follow == st.PROBES and all(len(by_probe[k]) == 1 for k in range(st.PROBES))
            if n_follow != st.PROBES:
                bad(f"{n_follow} bit(s) follow a probe; the design has {st.PROBES} probes")
            for k in range(st.PROBES):
                if len(by_probe[k]) != 1:
                    bad(f"probe {k} is followed by {len(by_probe[k])} bit(s)" + (": " + ", ".join(name_of(p) for p in by_probe[k][:4]) if by_probe[k] else ""))
            if finding["bits"]["none"]:
                bad(f"{finding['bits']['none']} bit(s) changed between the words of the probes, follow no probe and are not restless")

            # ---- point 2: the places are S3.2's, each in the sense and with the reading as loaded it had there
            agree = True
            for far, w, b, inv, loaded in found:
                here = klass.get((far, w, b), {"class": "untouched"})
                says = None
                if far not in whole_frames or w >= FRAME:
                    here = {"class": "not read"}
                elif len(finding["places_of_s3_2"]) < PLACES_LISTED:   # what the place says by itself, whatever its class
                    says = answers([fr[w] >> b & 1 for fr in readings[far]], plan["states"])
                entry = {"far": f"{far:#010x}", "word": w, "bit": b, "inverted_in_s3_2": inv, "as_loaded_in_s3_2": loaded, "here": here["class"],
                         "probe": here.get("probe"), "says": says}
                if len(finding["places_of_s3_2"]) < PLACES_LISTED:
                    finding["places_of_s3_2"].append(entry)
                if here["class"] != "follows":
                    agree = False
                    bad(f"S3.2's place {name_of((far, w, b))} follows no probe here: it is {here['class']}")
                    continue
                if here["inverted"] != inv:
                    agree = False
                    bad(f"{name_of((far, w, b))} follows probe {here['probe']} {'inverted' if here['inverted'] else 'as it is'} here; S3.2 found it {'inverted' if inv else 'as it is'}")
                if here["as_loaded"] != loaded:
                    agree = False
                    bad(f"{name_of((far, w, b))} read {here['as_loaded']} as loaded here and {loaded} in S3.2")
            for p in sorted(set(following) - {x[:3] for x in found}):
                agree = False
                bad(f"{name_of(p)} follows probe {following[p]['probe']} here and is no place of S3.2's")
            criterion["places_are_those_of_s3_2"] = agree

            # ---- point 3: as loaded each reads, in its sense, the initial value of the probe it follows
            initial = True
            for p, e in sorted(following.items()):
                want = held >> e["probe"] & 1
                if e["as_loaded"] ^ int(e["inverted"]) != want:
                    initial = False
                    bad(f"{name_of(p)} follows probe {e['probe']} and read {e['as_loaded']} as loaded — in its sense {e['as_loaded'] ^ int(e['inverted'])}; "
                        f"the initial value of probe {e['probe']} is {want}")
            criterion["initial_values_as_loaded"] = initial
            criterion["met"] = bool(one_each and not finding["bits"]["none"] and agree and initial)
            if criterion["met"]:
                cells = known["probes"]["cells"]
                table = [{"probe": k, "cell": cells[str(k)].get("cell"), "position": cells[str(k)].get("bel"), "initial_value": held >> k & 1,
                          "far": f"{by_probe[k][0][0]:#010x}", "word": by_probe[k][0][1], "bit": by_probe[k][0][2],
                          "inverted": following[by_probe[k][0]]["inverted"], "as_loaded": following[by_probe[k][0]]["as_loaded"]} for k in range(st.PROBES)]

            # ---- read off, and no criterion
            back = [i for i, s in enumerate(plan["states"]) if s["capture"] and s["probes"] == held]
            finding["as_loaded_again"] = {"states": back, "bits_that_differ": sum(bin(a ^ b).count("1") for far in whole_frames for i in back
                                                                                  for a, b in zip(readings[far][0], readings[far][i]))}
            finding["bit_5_after_states"] = sorted({(i - 2) // n_list for i in out["bit_5"]["shown_after_records"] if 2 <= i < 2 + n_states * n_list})
    out["finding"] = finding
    out["criterion"] = criterion
    out["table"] = table

    if status != 1:
        bad(f"the run did not complete: status {status:#x}" + (f" ({PL_CODES[status & 0xFF]})" if status & 0xF00 == 0xA00 and status & 0xFF in PL_CODES else ""))
    if anomalies:
        bad(f"{anomalies} anomalous read(s)")
    if not criterion["met"] and not out["problems"]:     # the criterion says against a run where it is asked; a run of which it
        bad("the criterion is not met, and nothing above says why: the run shows nothing")   # was not asked has not met it
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    """`planned`: the 32 words of the parameter block, after them the words of the list of reads, after them the words
    of the list of accesses. `known`: the design's record with the census under "census", what S3.2 found under
    "candidates" and what CTL0 read in its runs under "ctl0_in_s3_2" (s1a_run.known_for); something that is no record
    at all is nothing known."""
    return s2_3_judge.judge(words, known if isinstance(known, dict) else None, planned, rest=design_side)


def the_map(verdict: dict, known: dict, result_sha256: str) -> dict:
    """The description (schemas/ff_map_v1.schema.json): for the one site of the design, probe by probe, where its
    captured state reads in configuration memory and in which sense. Written of a run that passed and of no other."""
    if verdict.get("verdict") != "PASS" or not (verdict.get("criterion") or {}).get("met") or not verdict.get("table"):
        raise ValueError("no description is written of a run that did not pass")
    probes = known["probes"]
    return {"schema": MAP_SCHEMA, "schema_version": MAP_VERSION, "label": "closed-book in its programs", "note": MAP_NOTE,
            "what": "where the captured state of each of the eight flip-flops of the probe design's one slice reads in configuration memory, in block "
                    "type 0, through PCAP (docs/s3_plan.md, section 33). A place is an address the device named, a word of the frame read there "
                    "(0 the first), and a bit of that word (0 the least significant). Inverted: the bit reads one where the flip-flop held zero. "
                    "Each place read at every one of the run's captures what its flip-flop held then, in that sense, and as loaded the "
                    "flip-flop's initial value.",
            "design": known["name"],
            "site": {"name": probes["site"], "primitive": probes["primitive"],
                     "named_by": "the design's record; the names of the site and of its positions are Vivado's, and the build fails unless each probe is on its position"},
            "run": {"result_sha256": result_sha256, "states": len(verdict["run"]["states"]), "captures": len(verdict["pl"]["captures"]),
                    "frames_read": verdict["finding"]["frames_read"], "ctl0": verdict["registers"]["CTL0"].get("value")},
            "held_against": "the places S3.2 found (docs/s3_plan.md, section 32): the same places, each in the same sense",
            "says_nothing_of": "any other site, row or column; any other kind of flip-flop; how a position's name relates to where its place lies",
            "entries": [dict(e) for e in verdict["table"]]}


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 4) or (len(argv) == 4 and argv[2] != "--map"):
        print(__doc__); return 2
    import s1a_run
    try:
        known = s1a_run.known_for(SET)
        exp = s1a_run.with_plan(SET, json.loads(s1a_run.STAGES[SET]["expected"].read_text()), None, known)
    except ValueError as e:
        print(f"no plan for the run: {e}"); return 2
    try:
        raw = Path(argv[1]).read_bytes()
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if len(raw) % 4:
        print("the result is not a whole number of words"); return 2
    verdict = judge([int.from_bytes(raw[i:i + 4], "little") for i in range(0, len(raw), 4)], known, s1a_run.planned_words(exp))
    print(json.dumps(verdict, indent=1))
    if verdict["verdict"] != "PASS":
        return 1
    if len(argv) == 4:
        try:
            with open(argv[3], "x") as f:
                f.write(json.dumps(the_map(verdict, known, hashlib.sha256(raw).hexdigest()), indent=1) + "\n")
        except OSError as e:
            print(f"the description cannot be written: {e}"); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
