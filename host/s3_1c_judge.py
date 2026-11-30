#!/usr/bin/env python3
"""Judge the result of the capture run of S3.1 — docs/s3_plan.md, section 17.

    s3_1c_judge.py <result.bin>          judge the result; prints the verdict as JSON

The run is a run of stage 9, and everything a run of that stage is held to whatever its states are is judged by the
judge of S2.3 (s2_3_judge.judge, which this one calls): the header, the gates, every record from its raw words, the
streams, the status after every read and the clearing of bit 5, the log of accesses against the list, the schedule
and what it implies for the header.

What is judged here is the design's side — the design s3a: eight flip-flops, a counter that can be stopped, a
capture made by a write — from the log and from nothing else, and the one frame the run reads:

  * Both lists are the ones the step has for this design (s3_1_states.plan), and the word of what the run may write
    is the three registers it writes.
  * What the probes hold is worked out again from the log: the initial values the design gives them until PROBES is
    written, and after that the value last written. Every reading of PROBES is held to that — the readings after a
    capture among them. It is never taken from the list.
  * The design's counts are held to the log: the loads of the probes and the writes of CAPTURE that the log has.
  * The counter: between two readings with no write of STOP between them it must have gone on if the stop was clear
    and must stand where it stood if the stop was set — across a capture, and across the read of the frame. In a run
    that went through, it ran before the stop, stood across every capture, and ran again at the end.
  * CTL0 reads the same before the first state and after the last.
  * The reference frame: read at the start, once in every state and at the end. Every reading is held to the first;
    where one differs, the bits that differ are listed with the state they were read in, and the run fails. That is
    outcome 8 of section 17: captured state seen in the one frame the run reads.

What the run cannot show, and this judge does not say: that a capture stored anything. The capture primitive has no
output; the design counts the pulses it made.

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_3_judge  # noqa: E402
import s3_1_states as st  # noqa: E402
from s2_3_judge import CTL0_BITS, ERR_MASK, FRAME, PCFG_DONE, PL_BASE, PL_CODES, REC, RESULT_MAX_WORDS, STAGE  # noqa: E402,F401
from s2_2_judge import OP_CTL0  # noqa: E402

# Where the records begin: the header, the PL block, and a log with room for the prober's own access and every access
# of the step's list. The number is written here and not worked out from the plan when this module is loaded: the run
# script loads every judge, and a plan that cannot be made (a design's record that is not this design's) must fail
# what uses the plan, not everything that names a stage. A test holds it to what the plan gives.
LOG_ACCESSES = 50
HDR = 64 + 16 + 2 * LOG_ACCESSES
MAX_RECORDS = (RESULT_MAX_WORDS - HDR) // REC
BITS_LISTED = 64                                       # of a reading of the frame that differs: so many of its bits are written out


def the_log(log: list, reg: dict, held: int, bad) -> dict:
    """The design from its own side: the log, access by access (the first is the prober's own, the identification).
    `held`: what the probes hold before anything is written. What is found wanting is said through `bad`; what the
    log amounts to is returned. Used by the judge of every run under this design (S3.1's capture run, S3.2's).

    Two things are asked of every capture because it takes every flip-flop of the design, not the probes alone
    (docs/s3_plan.md, section 21): that the probes were written since the capture before it, and that the last
    reading before it was of the counter — which, stopped, is one word at every capture of a run."""
    loaded_since = False
    last_read = None
    loads = pulses = stop = 0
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
                if value >> st.PROBES:
                    bad(f"PL access {at}: {value:#010x} written to the probes: more than the eight bits there are")
                held = value & (1 << st.PROBES) - 1
                loads += 1
                loaded_since = True
            else:
                probes_read.append(f"{value:#04x}")
                if value != held:
                    bad(f"PL access {at}: the probes read {value:#04x}; by the log they hold {held:#04x}"
                        + (f" (after {pulses} capture(s))" if pulses else " (before any capture)"))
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
                if not loaded_since:
                    bad(f"PL access {at}: a capture with no write of the probes since the capture before it")
                if last_read != reg["COUNT"]:
                    bad(f"PL access {at}: the last read before the capture was not of the counter")
                loaded_since = False
                captures.append({"access": at, "probes": f"{held:#04x}", "stop": stop})
                if not stop:
                    bad(f"PL access {at}: a capture with the counter not stopped; no run of this step makes one")
            elif value:
                bad(f"PL access {at}: CAPTURE read {value:#x}, not zero")
        elif addr == reg["COUNTS"] and not write:
            if value != (loads | pulses << 16):
                bad(f"PL access {at}: the design counted {value & 0xFFFF} load(s) and {value >> 16} pulse(s); the log has {loads} and {pulses}")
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
    return {"probes_read": probes_read, "loads": loads, "pulses": pulses, "captures": captures, "counter": counter}


def design_side(c: dict) -> dict:
    """The rest of the judging, given what the stage's judge found (s2_3_judge.judge, `rest`)."""
    out, known, par, log, cuts, recs = c["out"], c["known"], c["par"], c["log"], c["cuts"], c["recs"]
    status, anomalies, plb, reads, entries = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"]
    passes_made, n_states = c["passes_made"], c["n_states"]
    bad = out["problems"].append

    # ---- the design's facts, and the plan made from them
    reg = plan = None
    try:
        if known and "registers" in known and "probes" in known:
            reg, plan = st.registers(known), st.plan(known, par[5])
            held = st.initial(known)
    except (ValueError, KeyError, TypeError) as e:
        reg = None
        bad(f"the design's record is not one of a design with eight probes behind these registers: {type(e).__name__}: {e}")
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": PL_CODES.get(plb[2], "unknown"), "states_gone_through": passes_made}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    whole = False
    if reg is None:
        if not any("the design's record" in p for p in out["problems"]):
            bad("the design's registers and the probes' initial values were not given: what the log says of them cannot be read")
    else:
        # ---- both lists and the word of what may be written: the step's own, for this design
        if reads != plan["reads"]:
            bad("the list of reads is not the reference frame alone")
        if entries != [(kind, addr - PL_BASE if kind != st.A_MARK else 0, value) for kind, addr, value in plan["entries"]]:
            bad("the list of accesses is not the one the step has for this design")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the step writes {plan['may_write']:#010x}")
        whole = status == 1 and passes_made == n_states == len(plan["states"]) and len(log) == len(plan["log"]) and all(r["code"] == 0 for r in recs)

        # ---- the design from its own side: the log, access by access
        seen = the_log(log, reg, held, bad)
        loads, pulses, captures, counter, probes_read = seen["loads"], seen["pulses"], seen["captures"], seen["counter"], seen["probes_read"]
        pl.update(probes_read=probes_read, loads=loads, captures=captures, counter=counter)
        if whole:                                        # a run that went through: nothing of what it was to show is missing
            if pulses != len(st.CAPTURED) or [x["probes"] for x in captures] != [f"{p:#04x}" for p in st.CAPTURED]:
                bad(f"the log has {pulses} capture(s) at {[x['probes'] for x in captures]}; the step makes {len(st.CAPTURED)}, at {[f'{p:#04x}' for p in st.CAPTURED]}")
            if counter["stood_across_a_capture"] != pulses:
                bad(f"the counter was held across {counter['stood_across_a_capture']} of {pulses} capture(s)")
            first_stop = next((k for k in range(1, len(log)) if log[k][0] & ~3 == reg["STOP"] and log[k][0] & 1), len(log))
            last_stop = max((k for k in range(1, len(log)) if log[k][0] & ~3 == reg["STOP"] and log[k][0] & 1), default=0)
            if not any(at < first_stop for at in counter["ran"]) or not any(at > last_stop for at in counter["ran"]):
                bad("the counter was not seen to run before the stop and again after it")
    out["pl"] = pl

    # ---- CTL0: the same before the first state and after the last
    ctl0_seen = c["ctl0_seen"]
    ctl0: dict = {"values": {f"{v:#010x}": where for v, where in sorted(ctl0_seen.items())}}
    if len(ctl0_seen) > 1:
        bad("CTL0 does not read the same before and after: " + ", ".join(f"{v:#010x} in record(s) {where}" for v, where in sorted(ctl0_seen.items())))
    if len(ctl0_seen) == 1:
        v = next(iter(ctl0_seen))
        ctl0["value"] = f"{v:#010x}"
        ctl0["bits_set"] = [f"{b} {CTL0_BITS.get(b, 'not in table 5-27')}" for b in range(31, -1, -1) if v >> b & 1]
        ctl0["GLUTMASK_B"] = v >> 8 & 1
    if whole and sum(len(where) for where in ctl0_seen.values()) != 2:
        bad("CTL0 was not read cleanly both before the first state and after the last")
    out["registers"] = {"CTL0": ctl0}

    # ---- the reference frame: every reading held to the first
    frame: dict = {"readings": 0, "same_every_time": None, "differ": []}
    first = recs[0]["frames"][0] if recs and recs[0]["kind"] == 2 and recs[0]["code"] == 0 and recs[0]["frames"] else None
    if first is not None:
        frame["readings"] = 1
        for rec in recs[1:]:
            if rec["kind"] == 0 and rec["op"] == OP_CTL0:
                continue
            if rec["code"] != 0 or len(rec["frames"]) != 1 or rec["far"] != recs[0]["far"]:
                continue                                 # not a clean reading of that frame: the stage's judge has said what it is
            frame["readings"] += 1
            bits = [(w, b, rec["frames"][0][w] >> b & 1) for w in range(FRAME) for b in range(32) if (rec["frames"][0][w] ^ first[w]) >> b & 1]
            if bits:
                where = "at the end, after the last state" if rec["kind"] == 3 else f"in state {rec['repeat']}"
                frame["differ"].append({"record": rec["i"], "read": where, "bits": len(bits),
                                        "listed": [{"word": w, "bit": b, "reads": v} for w, b, v in bits[:BITS_LISTED]]})
                bad(f"record {rec['i']}: the reference frame, read {where}, differs from its first reading in {len(bits)} bit(s)"
                    + (" — with no capture made before it" if rec["kind"] == 0 and rec["repeat"] == 0 else ""))
        frame["same_every_time"] = not frame["differ"]
        if whole and frame["readings"] != 2 + n_states:
            bad(f"the reference frame was read cleanly {frame['readings']} time(s); a run that went through reads it {2 + n_states} times")
    out["reference_frame"] = frame
    out["run"] = {"states": [s["name"] for s in plan["states"]] if plan else None, "went_through": whole}

    if status != 1:
        bad(f"the run did not complete: status {status:#x}" + (f" ({PL_CODES[status & 0xFF]})" if status & 0xF00 == 0xA00 and status & 0xFF in PL_CODES else ""))
    if anomalies:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    """`known`: the design's record with the census under "census" (s1a_run.known_for). Something that is no record at
    all — what a file that is JSON and holds `true` gives — is nothing known, and the verdict says what is missing."""
    return s2_3_judge.judge(words, known if isinstance(known, dict) else None, planned, rest=design_side)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__); return 2
    import s1a_run
    try:
        words = s2_3_judge.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    exp = json.loads(s1a_run.STAGES["s3_1c"]["expected"].read_text())
    verdict = judge(words, s1a_run.known_for("s3_1c"), s1a_run.planned_words(exp))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
