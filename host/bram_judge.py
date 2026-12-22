#!/usr/bin/env python3
"""Judge the result of a run of BRAM.1 to BRAM.4 — docs/bram_plan.md, sections 3, 4, 5 and 11.

    bram_judge.py <result.bin> <set>          a set of host/bram_states.py: bram_1_0, bram_2_07, ...

A run of these steps is a run of stage 9 with several states, and everything a run of that stage is held to whatever
its states are is judged by the judge of S2.3 (s2_3_judge.judge, which this one calls): the header, the gates, every
record from its raw words, the streams, the status after every read and the clearing of bit 5, the log of accesses
against the list, the schedule and what it implies for the header. The lists read block type 1, and the census is
given to that judge saying so.

What is judged here is the design's side — bram_a, block RAMs the design fills and checks itself — from the log:

  * Every reading of the list is held to what the plan says of it (bram_states.accesses, `wanted`): before the frames
    of a state and after them, the signature of all memories, that no word differs from the state's content, that the
    known number of words differs from another content, the words asked one by one, and what the design says of its
    outputs. The list has no entry the prober compares: a run goes on past a reading that is not the plan's, and
    everything of it is here.
  * **A memory that is not what it was after its frames were read is said as that**, state by state: it would be the
    answer to the first question of the stage, and no fault of a program. The verdict is FAIL all the same — nothing
    is built on such a run — and `memory` says which of the two it was.
  * **An output that moved while no memory was enabled is told and fails nothing** where the plan says which reading
    that is (`moved`: docs/bram_plan.md, sections 15 and 16): the state's `an_output_moved` has it, reading by
    reading. Every check of the cells stands beside it and is held as before; a cell that changed fails the run. The
    plan of BRAM.1 as it was first made has no such word, and a run of it is judged as it was.
  * BRAM.4, the memories in use: what the design's own reads found is recorded and held to nothing but that the sweep
    was going and made a whole pass. Either answer is a result (section 5).
  * Both lists and the word of what the run may write are held to the plan of the run.

There is no finding of a place in a run. What the frames held is taken from the stored result by `frames`, for the
programs that put the states side by side.

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bram_states as st  # noqa: E402
import s2_3_judge  # noqa: E402
import s2_3_states as st9  # noqa: E402
from s2_3_judge import CTL0_BITS, ERR_MASK, FRAME, PCFG_DONE, PL_BASE, PL_CODES, REC, STAGE  # noqa: E402,F401

SEU_ERR = 0x20                                         # bit 5 of the status


def design_side(c: dict) -> dict:
    """The rest of the judging, given what the stage's judge found (s2_3_judge.judge, `rest`)."""
    out, known, par, log, recs = c["out"], c["known"], c["par"], c["log"], c["recs"]
    status, anomalies, plb, reads, entries = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"]
    passes_made, n_states, n_list = c["passes_made"], c["n_states"], c["n_list"]
    bad = out["problems"].append

    # ---- which run this is, and both lists held to what the plan makes for it
    kind = (known or {}).get("bram_run")
    run: dict = {"kind": kind, "step": None, "index": None, "states": []}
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
        states = [{"name": s["name"], "content": s["content"], "in_use": s["in_use"],
                   "before": {"held": True, "unlike": []}, "after": {"held": True, "unlike": []}} for s in p["states"]]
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
            if "moved" in h:                                          # told: whether this reading says that an output moved, and nothing else
                s.setdefault("an_output_moved", {})[what] = value == h["moved"]
                if value == h["moved"]:
                    continue
            if wanted is None or value == wanted:
                continue
            said = (f"state {s['name']}, {side} the frames, PL access {at}: {what}"
                    + (f" (site {h['site']}, address {h['address']})" if "site" in h else "") + f" reads {value:#x}; the plan has {wanted:#x}")
            s[side]["held"] = False
            s[side]["unlike"].append({"access": at, "what": what, "read": f"{value:#x}", "wanted": f"{wanted:#x}", **({"site": h["site"], "address": h["address"]} if "site" in h else {})})
            if s["in_use"] and side == "after":
                continue                                              # BRAM.4: a result, whichever it is; it is in `memory`
            bad(said)
        whole = len(log) == 1 + len(p["held"])
        for s in states:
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
    bram_states), under "census" the census and, for a run over the candidates, under "candidates" what BRAM.1 found."""
    if known and "census" in known:                                   # the lists of these runs read block type 1: said to the judge of the stage
        known = dict(known, census=dict(known["census"], block_type_read=st.BLOCK_TYPE))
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


def frames(words: list[int]) -> list[dict]:
    """What a run that went through delivered, a state an entry, from the raw words of its result: {"frames": by
    address, the 101 words; "bit_5": by the address a read began at, whether the status showed bit 5 after it}. What
    is not the result of a run whose every read is whole is refused."""
    if len(words) < 64:
        raise ValueError("not the result of a run: it has no header and no parameters")
    par = words[32:64]
    hdr, n_list, n_states = s2_3_judge.hdr_words(par), par[16], par[7]
    if words[2] != 1 or words[3] != 4 + n_states * n_list or len(words) != hdr + words[3] * REC:
        raise ValueError("not the result of a run that went through")
    out = []
    for s in range(n_states):
        got: dict[int, list[int]] = {}
        bit5: dict[int, bool] = {}
        for k in range(n_list):
            i = 2 + s * n_list + k
            r = words[hdr + i * REC: hdr + (i + 1) * REC]
            far, n = r[0], r[14]
            if r[1] != 0 or r[2] != 0 or r[12] != s or r[15] != k or not 1 <= n <= s2_3_judge.MAX_READ_FRAMES:
                raise ValueError(f"record {i} is not read {k} of state {s}, whole")
            bit5[far] = bool(r[s2_3_judge.FARBLK + 7] & SEU_ERR)
            for j in range(n):
                if far + j in got:
                    raise ValueError(f"{far + j:#010x} is delivered twice in state {s}")
                at = s2_3_judge.DATA + FRAME * (j + 1)
                got[far + j] = r[at:at + FRAME]
        out.append({"frames": got, "bit_5": bit5})
    return out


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
