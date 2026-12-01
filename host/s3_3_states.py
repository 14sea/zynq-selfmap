#!/usr/bin/env python3
"""S3.3: which of the eight is which probe — the states of the run and its two lists (docs/s3_plan.md, section 33).

    s3_3_states.py                 prints the states, the list of accesses, the read, and how large the result is

The design is S3.1's (pl/s3a/design.json): eight flip-flops, the probes, behind PROBES; a counter that stands while
STOP is set; a write of CAPTURE is one pulse on the capture primitive; COUNTS counts the loads and the pulses. S3.2
found eight bits of configuration memory that follow the probes when all eight hold the same. Which follows which is
asked here, with the probes holding words in which they differ.

**The run** is one run of stage 9 (prober/sm.h). Its states:

  * State 0, as loaded, no capture: S3.2's, entry for entry.
  * Then the words of the probes, in order (`captured`), **each captured twice, in two states that follow each
    other**: all zero; code j and its complement for j = 0, 1, 2 — in code j probe k holds bit j of k; probe k one
    alone, for every k; probe k zero alone, for every k; all one; the initial values, written back; all zero again.
    The accesses of such a state are S3.2's, entry for entry.
  * At the end of the last state: STOP is written 0, and the counter is read twice.

Fifty-three states with the design as it is: the frames of the list are read as loaded and after each of 52 captures.

**What the list is held to.** The two rules of S3.2's list (`s3_2_states.held_to_the_rules`; section 21): PROBES is
written before every capture, and the last read before a capture is of the stopped counter. And one of this step
(`told_apart`): over the captures the eight probes hold eight different series of values, none the opposite of
another and none the same throughout — so that a bit which reads at every capture what one probe held then, or at
every capture the opposite, does so of that probe and of no other.

**The list of reads** comes from the census and from what S3.2 found, as its chain wrote it (`found_by_s3_2`): the
reads of S3.2's lists that deliver a frame with one of its places (`s2_3_states.candidate_reads`, as S2.3's singles
took theirs from S2.2). On the device that is one read of three frames.

Nothing here says where a flip-flop lies in configuration memory, and nothing is computed from an address but which
column of the census it lies in (s2_2_shares)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s3_1_states as st31  # noqa: E402
import s3_2_states as st32  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES, RESULT_MAX_WORDS  # noqa: E402,F401
from s3_1_states import CAPTURE_WORD, DESIGN, PROBES, initial, registers  # noqa: E402,F401

CANDIDATES = ROOT / "evidence" / "s3_2_17A6_2026-11-30" / "candidates.json"   # what S3.2 found, as its chain wrote it
CHAIN_OF_S3_2 = CANDIDATES.parent / "chain.json"       # that chain's own file, beside them: its closing has what CTL0 read in its runs
FOUND_BY = "s3_2_candidates"                           # the name S3.2's chain gives what it writes
CODE_BITS = 3                                          # a probe's number has three bits
CAPTURES_A_WORD = 2                                    # every word of the probes is captured twice
MAX_STATES = 80                                        # what the stage takes (prober/sm.h)
KIND = "which"                                         # the one kind of run the step has


def code(j: int, complement: bool = False) -> int:
    """Code j: probe k holds bit j of k — or its opposite."""
    return sum((((k >> j) & 1) ^ int(complement)) << k for k in range(PROBES))


def captured(design: dict) -> list[dict]:
    """The words of the probes a run captures, in order, each with what it is."""
    every = (1 << PROBES) - 1
    out = [{"name": "all zero", "kind": "level", "probes": 0}]
    for j in range(CODE_BITS):
        out.append({"name": f"code {j}", "kind": "code", "bit": j, "complement": False, "probes": code(j)})
        out.append({"name": f"code {j} complement", "kind": "code", "bit": j, "complement": True, "probes": code(j, True)})
    out += [{"name": f"probe {k} one alone", "kind": "one alone", "probe": k, "probes": 1 << k} for k in range(PROBES)]
    out += [{"name": f"probe {k} zero alone", "kind": "zero alone", "probe": k, "probes": every ^ 1 << k} for k in range(PROBES)]
    out += [{"name": "all one", "kind": "level", "probes": every},
            {"name": "the initial values", "kind": "initial", "probes": initial(design)},
            {"name": "all zero again", "kind": "level", "probes": 0}]
    return out


def states(design: dict) -> list[dict]:
    """The states of the run: as loaded, and every word of the probes in two states that follow each other, a capture
    in each. `word`: which of the words a state captures."""
    out = [{"name": "as loaded", "kind": "as loaded", "probes": initial(design), "capture": False, "word": None}]
    for w, word in enumerate(captured(design)):
        for n in range(CAPTURES_A_WORD):
            out.append(dict(word, name=f"{word['name']}, capture {n + 1}", capture=True, word=w))
    return out


def told_apart(every: list[dict]) -> None:
    """What the pairing of a bit with a probe rests on, asked of the states themselves and not of how they were made:
    over the captures the probes hold as many different series as there are probes, none the opposite of another and
    none the same throughout. States that do not are refused: a bit could follow two probes in them, or none could
    be told from a bit that stands."""
    held = [s["probes"] for s in every if s["capture"]]
    series = [tuple(p >> k & 1 for p in held) for k in range(PROBES)]
    opposite = {tuple(1 - b for b in s) for s in series}
    if any(len(set(s)) < 2 for s in series):
        raise ValueError("the states do not tell the probes apart: a probe holds the same at every capture")
    if len(set(series)) != PROBES:
        raise ValueError("the states do not tell the probes apart: two probes hold the same at every capture")
    if set(series) & opposite:
        raise ValueError("the states do not tell the probes apart: a probe holds at every capture the opposite of another")


def entries(design: dict) -> list[tuple[int, int, int]]:
    """The list of accesses: (kind, address, value), a mark with address zero. Made here and by nothing else."""
    reg = registers(design)
    every = states(design)
    out: list[tuple[int, int, int]] = []
    for s, state in enumerate(every):
        p = state["probes"]
        if not state["capture"]:
            if s:
                raise ValueError("the state as loaded can only be a run's first: nothing puts the initial values back")
            out += [(A_EXPECT, reg["PROBES"], p), (A_EXPECT, reg["COUNTS"], 0), (A_READ, reg["COUNT"], 0), (A_READ, reg["COUNT"], 0),
                    (A_WRITE, reg["STOP"], 1), (A_EXPECT, reg["STOP"], 1), (A_READ, reg["COUNT"], 0), (A_READ, reg["COUNT"], 0),
                    (A_MARK, 0, MARK_FRAMES),
                    (A_READ, reg["COUNT"], 0), (A_EXPECT, reg["PROBES"], p)]
        else:
            out += [(A_WRITE, reg["PROBES"], p), (A_EXPECT, reg["PROBES"], p), (A_READ, reg["COUNT"], 0),
                    (A_WRITE, reg["CAPTURE"], CAPTURE_WORD),
                    (A_EXPECT, reg["PROBES"], p), (A_READ, reg["COUNT"], 0), (A_EXPECT, reg["COUNTS"], s | s << 16),
                    (A_MARK, 0, MARK_FRAMES),
                    (A_EXPECT, reg["PROBES"], p), (A_READ, reg["COUNT"], 0)]
        if s == len(every) - 1:
            out += [(A_WRITE, reg["STOP"], 0), (A_READ, reg["COUNT"], 0), (A_READ, reg["COUNT"], 0)]
        out.append((A_MARK, 0, MARK_END))
    return out


def found_by_s3_2(candidates, design: dict) -> list[tuple[int, int, int, bool, int]]:
    """The places S3.2 found, as its chain wrote them: (frame address, word, bit, inverted?, what it read as loaded).
    What is no such file, is of another design, or does not agree with itself is refused. How many places it has is
    not asked here: that there are as many as probes is the run's to show, not the file's to say."""
    def no(why: str):
        return ValueError(f"what S3.2 found is not given as its chain writes it: {why}")
    if not isinstance(candidates, dict) or candidates.get("schema") != FOUND_BY:
        raise no("it is no document of that name")
    if not isinstance(design, dict) or not isinstance(design.get("name"), str) or candidates.get("design") != design.get("name"):
        raise no("it is of another design than the run's")
    listed, frames = candidates.get("places"), candidates.get("frames_with_candidates")
    if not isinstance(listed, list) or not listed or not isinstance(frames, dict):
        raise no("it lists no places, or not the frames they lie in")
    out: list[tuple[int, int, int, bool, int]] = []
    for e in listed:
        if (not isinstance(e, dict) or not isinstance(e.get("far"), str) or not re.fullmatch(r"0x[0-9a-f]{8}", e["far"])
                or type(e.get("word")) is not int or type(e.get("bit")) is not int or e["word"] < 0 or not 0 <= e["bit"] < 32
                or type(e.get("inverted")) is not bool or type(e.get("as_loaded")) is not int or e["as_loaded"] not in (0, 1)):
            raise no(f"{e!r} is no place")
        out.append((int(e["far"], 16), e["word"], e["bit"], e["inverted"], e["as_loaded"]))
    if len({p[:3] for p in out}) != len(out):
        raise no("a place is listed twice")
    by_frame: dict[str, int] = {}
    for far, *_ in out:
        by_frame[f"{far:#010x}"] = by_frame.get(f"{far:#010x}", 0) + 1
    if type(candidates.get("candidates")) is not int or any(type(n) is not int for n in frames.values()):
        raise no("its counts are not numbers")           # `true` is equal to one and is no count
    if frames != by_frame or candidates.get("candidates") != len(out):
        raise no("its counts are not those of its places")
    return sorted(out)


def ctl0_in_s3_2(chain) -> str:
    """What CTL0 read in the runs in which S3.2 found its places, as that chain's own file has it: the one value of
    its closing — the whole word as the device gave it; what a bit of it means is asked nowhere. What is no complete
    chain of that step, or whose closing has no value, or more than one, or something that is no word, gives none."""
    closing = chain.get("closing") if isinstance(chain, dict) else None
    values = closing.get("ctl0") if isinstance(closing, dict) else None
    if not isinstance(chain, dict) or chain.get("step") != "s3_2" or chain.get("state") != "complete":
        raise ValueError("the chain of S3.2 is not given as a complete chain of that step: it has no CTL0 to hold the run to")
    if not isinstance(values, list) or len(values) != 1 or not isinstance(values[0], str) or not re.fullmatch(r"0x[0-9a-f]{8}", values[0]):
        raise ValueError(f"the closing of S3.2's chain does not have one value of CTL0: {values!r}")
    return values[0]


def reads(census: dict, candidates, design: dict) -> list[tuple[int, int]]:
    """The list of reads: those reads of the column, as S3.2's lists made them, that deliver a frame with a place."""
    found_by_s3_2(candidates, design)
    return st9.candidate_reads(census, candidates)


def plan(kind: str, share: int | None, design: dict, census: dict, candidates=None) -> dict:
    """Everything the run is given and held to: its states, the list of accesses, the list of reads."""
    if kind != KIND:
        raise ValueError(f"no run of the kind {kind!r}: the run of S3.3 is one, of the kind {KIND!r}")
    if share is not None:
        raise ValueError("the run of S3.3 is one run: it has no shares")
    its_states = states(design)
    if len(its_states) > MAX_STATES:
        raise ValueError(f"{len(its_states)} states; the stage takes {MAX_STATES}")
    told_apart(its_states)
    its_reads = reads(census, candidates, design)
    if len(its_reads) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(its_reads)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    e = entries(design)
    st32.held_to_the_rules(e, design)
    if st9.may_write(e, design) != st31.may_write(design):
        raise ValueError("the list writes other registers than the three a run of this design writes")
    log = st9.planned_log(e, design)
    words = st9.result_words(len(its_states), len(its_reads), len(log))
    if words > RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {RESULT_MAX_WORDS}")
    return {"kind": kind, "share": None, "states": its_states, "reads": its_reads, "entries": e, "log": log,
            "may_write": st31.may_write(design), "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    p = plan(KIND, None, design, census, json.loads(CANDIDATES.read_text()))
    names = {v: k for k, v in registers(design).items()}
    kinds = {A_READ: "read", A_WRITE: "write", A_EXPECT: "must read", A_MARK: "mark"}
    print(f"{len(p['states'])} states, {len(p['entries'])} entries, {len(p['log'])} accesses with the prober's own, may write {p['may_write']:#010x}; "
          f"{len(p['reads'])} read(s) a state, a result of {p['result_words']} words ({4 * p['result_words']} bytes)")
    for far, n in p["reads"]:
        print(f"  read: {n} frame(s) from {far:#010x}")
    for s in p["states"]:
        print(f"  state: {s['name']:36s} probes {s['probes']:#04x}{'  capture' if s['capture'] else ''}")
    for kind, addr, value in p["entries"]:
        print(f"  {kinds[kind]:9s} {'the frames' if kind == A_MARK and value == MARK_FRAMES else 'end of the state' if kind == A_MARK else names[addr]:16s}"
              + ("" if kind in (A_READ, A_MARK) else f" {value:#010x}"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
