#!/usr/bin/env python3
"""Judge the result of the run of the fours — docs/s4_plan.md, sections 45 and 46.

    s4_b5_judge.py <result.bin>

The run is a run of stage 9, the stage S2.3 was made with, and everything a run of that stage is held to whatever its
states are is judged by the judge of S2.3 (s2_3_judge.judge, which this one calls): the header, the gates, every
record from its raw words, the streams — all of them read-only —, the status after every read and the clearing of
bit 5, the log of accesses against the list, the schedule and what it implies for the header.

What is judged here:

  * **The design's side**, from the log, as S2.3 judged it: in every state the RAM read back at every address before
    the frames and after them, and the same; the counter went on; the design counted the writes the log has and no
    shift; the shift registers read as the design loads them.
  * **Which run it is**: the states the RAM read back as are the plan's, and both lists and the word of what the run
    may write are the plan's (host/s4_b5_states.py).
  * **The frames**: every frame read in a state is the frame read in the first state with exactly those bits turned
    over at which S2.3's map has a cell the state holds otherwise than the first. So what a frame held when bit 5 was
    looked for is what the prediction was made of.
  * **CTL0** read once before the first state and once after the last, the same, and as it read in the runs of S2.2
    in which the places of the RAM were found.

Any of these not so fails the run.

**Bit 5 against the prediction is set down beside the verdict and is no part of it.** For every state and every read
of the list: whether bit 5 showed in the status after it, and whether it was predicted to. A run in which it shows
where it was not predicted, or does not where it was, is a run that went through — that is its answer (section 46).
It is set down of a run that passes and of no other: of a run with anything amiss nothing is said of the prediction.
One thing of bit 5 does fail the run, which the stage's judge only reports: a bit 5 still set after its clearing. What
shows after the reads that follow would then say nothing of them.

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_3_judge  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_b5_states as st  # noqa: E402
from s2_3_judge import CTL0_BITS, ERR_MASK, FIXED, FRAME, HDR0, PCFG_DONE, PL_BASE, PL_CODES, REC, RESULT_MAX_WORDS, STAGE  # noqa: E402,F401

SET_NAME = "s4_b5"                                     # the set in the run script
# Where the records begin in the result of the run: the header, the PL block, and a log with room for the
# identification and every access of the run's list. A number here and not worked out from the stored files when this is
# loaded: the run script loads every judge, and a file it cannot read must not keep it from running another step's set.
# tests/test_s4_b5_host.py holds it to the plan.
LOG_ACCESSES = 13555
HDR = HDR0 + FIXED + 2 * LOG_ACCESSES
MAX_RECORDS = (RESULT_MAX_WORDS - HDR) // REC
LISTED = 40                                            # bits of the frames that are not as the map gives: how many are written out


def against_the_prediction(shown: list[int], said: list[dict], names: list[str], reads: list[tuple[int, int]]) -> dict:
    """Bit 5 after every read of the list, state by state, against what was predicted. `shown`: the records after
    which the status showed it; the read k of state s is record 2 + s x (reads a state) + k."""
    n_list = len(reads)
    seen = set(shown)
    otherwise, by_state = [], []
    for s, (name, p) in enumerate(zip(names, said)):
        got = [2 + s * n_list + k in seen for k in range(n_list)]
        by_state.append({"state": s, "name": name, "predicted": p["reads"], "shown": got})
        for k, (far, n) in enumerate(reads):
            if got[k] != p["reads"][k]:
                otherwise.append({"state": s, "name": name, "read": k, "far": f"{far:#010x}", "frames": n, "record": 2 + s * n_list + k,
                                  "predicted": p["reads"][k], "shown": got[k], "frames_predicted": p["frames"]})
    reads_of_the_list = {2 + s * n_list + k for s in range(len(said)) for k in range(n_list)}
    total = len(said) * n_list
    return {"reads": total, "predicted_to_show": sum(sum(p["reads"]) for p in said), "shown": len(seen & reads_of_the_list),
            "as_predicted": total - len(otherwise), "otherwise": otherwise, "after_records_that_are_no_read_of_the_list": sorted(seen - reads_of_the_list),
            "holds": not otherwise and not seen - reads_of_the_list, "by_state": by_state}


def design_side(c: dict) -> dict:
    """The rest of the judging, given what the stage's judge found (s2_3_judge.judge, `rest`)."""
    out, known, par, log, cuts, recs = c["out"], c["known"], c["par"], c["log"], c["cuts"], c["recs"]
    status, anomalies, plb, reads, entries = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"]
    passes_made, n_states, n_list = c["passes_made"], c["n_states"], c["n_list"]
    bad = out["problems"].append

    # ---- what the design said of itself, from the log and only as far as it goes — as S2.3 judged it
    reg = st9.registers(known) if known and "registers" in known else None
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": PL_CODES.get(plb[2], "unknown"), "passes_the_ram_held_through": passes_made}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    states: list[list[int]] = []                         # for every state whose two stretches were walked whole: the RAM, 64 values
    if reg is None:
        bad("the design's registers were not given: what the log says of the RAM cannot be read")
    else:
        def back(begin: int, end: int, addr_reg: int, data_reg: int, depth: int) -> list[int | None]:
            """What a memory read back as in a stretch: the last reading at each address, by the address written before it."""
            got: list[int | None] = [None] * depth
            a = None
            for word, value in log[begin:end]:
                if word & ~3 == addr_reg and word & 1:
                    a = value
                elif word & ~3 == data_reg and not word & 1 and a is not None and a < depth:
                    got[a] = value
            return got

        loaded = st9.srl_words(known) if "srl" in known else None
        if loaded is None:
            bad("the words the design loads into its shift registers were not given: what they read as cannot be held to anything")
        written = 0
        counters: list[str] = []
        for s in range(min(passes_made, n_states)):
            (b0, e0), (b1, e1) = cuts[2 * s], cuts[2 * s + 1]
            before, after = back(b0, e0, reg["RAM_ADDR"], reg["RAM_DATA"], st9.DEPTH), back(b1, e1, reg["RAM_ADDR"], reg["RAM_DATA"], st9.DEPTH)
            if None in before or None in after:
                bad(f"state {s}: the RAM was not read back at every address before the frames and after them"); break
            if any(v >> st9.MEMORIES for v in before + after):
                bad(f"state {s}: a reading of the RAM has bits set above the four there are"); break
            if before != after:
                bad(f"state {s}: the RAM did not read back after the frames as before them"); break
            states.append(before)
            count = [[v for w, v in log[b:e] if w & ~3 == reg["COUNT"] and not w & 1] for b, e in ((b0, e0), (b1, e1))]
            if not count[0] or not count[1]:
                bad(f"state {s}: the counter was not read before the frames and after them")
            else:
                counters += [f"{count[0][-1]:#010x}", f"{count[1][0]:#010x}"]
                if count[0][-1] == count[1][0]:
                    bad(f"state {s}: the counter read {count[0][-1]:#010x} before the frames and after them: the design's clock did not go on")
            written += sum(1 for w, _ in log[b0:e1] if w & ~3 == reg["RAM_DATA"] and w & 1)
            counted = [v for w, v in log[b1:e1] if w & ~3 == reg["WRITES"] and not w & 1]
            if not counted:
                bad(f"state {s}: the design's count of writes was not read after the frames")
            elif counted[-1] != written:
                bad(f"state {s}: the design counted {counted[-1] & 0xFFFF} write(s) and {counted[-1] >> 16} shift(s); the log has {written} write(s) to the RAM and no shift")
            else:
                pl["writes_counted"] = {"ram": counted[-1] & 0xFFFF, "shifts": counted[-1] >> 16}
            for which, (b, e) in (("before", (b0, e0)), ("after", (b1, e1))):
                srl = back(b, e, reg["SRL_ADDR"], reg["SRL_DATA"], st9.SRL_DEPTH)
                if which == "after" and None in srl:
                    bad(f"state {s}: the shift registers were not read at every address after the frames")
                elif None not in srl and loaded is not None and srl != loaded:
                    bad(f"state {s}: the shift registers do not read as the design loads them ({which} the frames)")
                elif None not in srl:
                    pl["shift_registers_hold"] = [f"{sum((srl[a] >> k & 1) << a for a in range(st9.SRL_DEPTH)):#010x}" for k in range(st9.MEMORIES)]
        pl["counter"] = counters
    out["pl"] = pl

    whole = status == 1 and passes_made == n_states and len(states) == n_states and len(recs) == 4 + n_states * n_list and all(r["code"] == 0 for r in recs)

    # ---- CTL0: read before and after, the same, and as in the runs of S2.2 in which the places of the RAM were found
    ctl0_seen = c["ctl0_seen"]
    ctl0: dict = {"values": {f"{v:#010x}": where for v, where in sorted(ctl0_seen.items())}}
    if len(ctl0_seen) > 1:
        bad("CTL0 does not read the same before and after: " + ", ".join(f"{v:#010x} in record(s) {where}" for v, where in sorted(ctl0_seen.items())))
    if len(ctl0_seen) == 1:
        v = next(iter(ctl0_seen))
        ctl0["value"] = f"{v:#010x}"
        ctl0["bits_set"] = [f"{b} {CTL0_BITS.get(b, 'not in table 5-27')}" for b in range(31, -1, -1) if v >> b & 1]
    ctl0["in_s2_2"] = known.get("ctl0_in_s2_2") if known else None
    if whole and sum(len(where) for where in ctl0_seen.values()) != 2:
        bad("CTL0 was not read cleanly both before the first state and after the last")
    if whole:
        if not isinstance(ctl0["in_s2_2"], str):
            bad("what CTL0 read in the runs of S2.2 was not given: the run cannot be held to it")
        elif set(ctl0["values"]) != {ctl0["in_s2_2"]}:
            bad(f"CTL0 reads {sorted(ctl0['values'])}; in the runs of S2.2, in which the places of the RAM were found, it read {ctl0['in_s2_2']}")
    out["registers"] = {"CTL0": ctl0}

    # ---- which run it is: the plan's states, and both lists held to the plan
    run: dict = {"kind": None, "states": None}
    p = None
    the_plan_s = False                                   # the run's states and both its lists are the plan's
    if whole:
        if not known or "census" not in known or "candidates" not in known:
            bad("the census and what S2.2 found were not given: the lists cannot be held to the plan of the run")
        else:
            try:
                p = st.plan(st.KIND, None, known, known["census"], known["candidates"])
            except (ValueError, KeyError, TypeError) as e:   # what is known does not make a plan, or lacks what a plan is made from
                bad(f"no plan can be made for the run: {e}")
        if p is not None and states != [x["ram"] for x in p["states"]]:
            bad("the states the RAM read back as are not those of the run of the fours")
            p = None
        if p is not None:
            run = {"kind": st.KIND, "states": [x["name"] for x in p["states"]]}
            the_plan_s = True
            if reads != p["reads"]:
                bad("the list of reads is not the one the plan makes for this run"); the_plan_s = False
            if entries != [(kind, addr - PL_BASE if kind != st9.A_MARK else 0, value) for kind, addr, value in p["entries"]]:
                bad("the list of accesses is not the one the plan makes for this run"); the_plan_s = False
            if par[19] != p["may_write"]:
                bad(f"the run's word of what it may write is {par[19]:#010x}; the plan's lists write {p['may_write']:#010x}")
    out["run"] = run

    # ---- the frames: each as the first state's, with the bits turned over that the map has for the cells held otherwise
    finding: dict = {"states_read_whole": len(states), "frames": 0, "frames_as_the_map_gives": 0, "bits_otherwise": 0, "otherwise": []}
    if whole and the_plan_s:                             # only of the plan's own reads: what a frame should hold is said of those
        at = st.places_of(known["ram_map"])
        for s in range(n_states):
            for k, (far, m) in enumerate(reads):
                first, here = recs[2 + k]["frames"], recs[2 + s * n_list + k]["frames"]
                if len(first) != m or len(here) != m:    # a record that does not have the frames its read delivers: said, and not looked into
                    bad(f"record {2 + s * n_list + k}: {len(here)} frame(s), and {len(first)} in the first state's record, where the read delivers {m}")
                    continue
                for j in range(m):
                    want = list(first[j])
                    for (word, bit), cell in at.get(far + j, {}).items():
                        if st9.cell(states[s], cell) != st9.cell(states[0], cell):
                            want[word] ^= 1 << bit
                    finding["frames"] += 1
                    wrong = [(w, b) for w in range(FRAME) for b in range(32) if (here[j][w] ^ want[w]) >> b & 1]
                    if not wrong:
                        finding["frames_as_the_map_gives"] += 1
                    finding["bits_otherwise"] += len(wrong)
                    for w, b in wrong:
                        if len(finding["otherwise"]) < LISTED:
                            finding["otherwise"].append({"state": s, "far": f"{far + j:#010x}", "word": w, "bit": b, "reads": here[j][w] >> b & 1})
        if finding["bits_otherwise"]:
            bad(f"{finding['bits_otherwise']} bit(s) of the frames read are not what the first state's frames and the map give for the state")
    out["finding"] = finding

    # ---- a bit 5 that a clearing left standing, which the stage's judge only reports: here what shows after the reads
    #      that follow would say nothing of them
    if out["bit_5"]["still_set_after_clearing"]:
        bad(f"bit 5 was still set after its clearing (record(s) {out['bit_5']['still_set_after_clearing']}): what shows after the reads that follow says nothing of them")

    if status != 1:
        bad(f"the run did not complete: status {status:#x}" + (f" ({PL_CODES[status & 0xFF]})" if status & 0xF00 == 0xA00 and status & 0xFF in PL_CODES else ""))
    if anomalies:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"

    # ---- bit 5 against the prediction: set down beside the verdict, of a run that passes and of no other
    if out["verdict"] == "PASS" and whole and the_plan_s:
        out["bit_5_against_the_prediction"] = against_the_prediction(out["bit_5"]["shown_after_records"], p["predicted"],
                                                                     [x["name"] for x in p["states"]], reads)
    return out


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    """`planned`: the 32 words of the parameter block, after them the words of the list of reads, after them the words
    of the list of accesses. `known`: the facts of the probe design and, under "census", "candidates", "ram_map" and
    "fours", the census, what S2.2 found, S2.3's map and the file of the sets. Something that is no record at all —
    what a file that is JSON and holds `true` gives — is nothing known, and the verdict says what is missing."""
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
    try:
        known = s1a_run.known_for(SET_NAME)
        exp = s1a_run.with_plan(SET_NAME, json.loads(s1a_run.STAGES[SET_NAME]["expected"].read_text()), None, known)
    except (OSError, ValueError) as e:
        print(f"the run's set and plan cannot be had: {e}"); return 2
    verdict = judge(words, known, s1a_run.planned_words(exp))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
